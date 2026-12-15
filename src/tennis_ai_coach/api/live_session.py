# מטרת הקובץ: מנוע עיבוד חי בזמן אמת מעל WebSocket עבור מצלמת אימון חיה.
"""Real-time WebSocket live coaching session engine with TensorRT/ONNX/local detector reuse."""

from __future__ import annotations

import logging
import threading
import time
from collections import deque
from collections.abc import Callable
from concurrent.futures import ThreadPoolExecutor
from dataclasses import dataclass, field
from pathlib import Path
from typing import Any, Literal

import cv2
import numpy as np

from tennis_ai_coach.analytics.pairing import PairingConfig
from tennis_ai_coach.calibration import WallHomography, validate_player_wall_distance
from tennis_ai_coach.config import AppSettings
from tennis_ai_coach.detection.models import Detection, FrameDetections
from tennis_ai_coach.events.contact import ContactConfig
from tennis_ai_coach.events.wall_impact import WallImpulseConfig
from tennis_ai_coach.pose import MediaPipePoseEstimator, PoseFrame
from tennis_ai_coach.pose.mediapipe_estimator import POSE_LANDMARK_NAMES
from tennis_ai_coach.streaming import StreamingSessionAnalyzer
from tennis_ai_coach.tracking.ball_size_gate import build_ball_size_gate

logger = logging.getLogger(__name__)

_PROJECT_ROOT = Path(__file__).resolve().parents[3]
_LIVE_POSE_MIN_VIS = 0.50


@dataclass
class LiveSessionConfig:
    """Validated calibration and player parameters for a live camera session."""

    wall: WallHomography
    wall_distance_m: float
    handedness: Literal["right", "left"]
    fps: float
    frame_width: int
    frame_height: int
    pose_stride: int = 3
    source_mode: Literal["camera", "video"] = "camera"


@dataclass
class _SharedDetectorHolder:
    """Thread-safe lazy singleton cache for the live WebSocket detector."""

    lock: threading.Lock = field(default_factory=threading.Lock)
    detector: Any = None
    detector_key: tuple[str, str, str, bool] | None = None

    def get_or_create(
        self,
        settings: AppSettings,
        factory: Callable[[AppSettings], Any],
    ) -> Any:
        key = (
            settings.detector_mode,
            settings.local_detector_device,
            settings.onnx_detector_weights,
            bool(settings.trt_fp16_enable),
        )
        with self.lock:
            if self.detector is not None and self.detector_key == key:
                return self.detector
            if self.detector is not None and hasattr(self.detector, "close"):
                try:
                    self.detector.close()
                except (OSError, RuntimeError):
                    logger.debug("Ignoring error closing previous live detector")
            self.detector = factory(settings)
            self.detector_key = key
            return self.detector


_SHARED_DETECTOR = _SharedDetectorHolder()


def parse_live_config(payload: dict[str, Any], settings: AppSettings) -> LiveSessionConfig:
    """Parse and validate a live-camera JSON config message."""
    handedness = str(payload.get("handedness", "right")).lower()
    if handedness not in {"right", "left"}:
        raise ValueError("handedness must be 'right' or 'left'")
    distance = validate_player_wall_distance(float(payload.get("wall_distance_m", 3.0)))
    fps_raw = float(payload.get("fps", 30.0))
    if not np.isfinite(fps_raw) or fps_raw <= 1.0 or fps_raw > 120.0:
        raise ValueError("fps must be in (1, 120]")
    width = int(payload.get("frame_width", 0))
    height = int(payload.get("frame_height", 0))
    if width < 64 or height < 64:
        raise ValueError("frame_width and frame_height must be at least 64")
    points = payload.get("wall_points")
    if not isinstance(points, list) or len(points) != 4:
        raise ValueError("wall_points must contain exactly 4 [x, y] corners")
    wall = WallHomography(points, frame_size=(width, height))
    wall.validate_for_frame(width, height)
    stride = max(1, int(payload.get("pose_stride", 1)))
    source_mode = str(payload.get("source_mode", "camera")).lower()
    if source_mode not in {"camera", "video"}:
        raise ValueError("source_mode must be 'camera' or 'video'")
    return LiveSessionConfig(
        wall=wall,
        wall_distance_m=distance,
        handedness=handedness,  # type: ignore[arg-type]
        fps=fps_raw,
        frame_width=width,
        frame_height=height,
        pose_stride=stride,
        source_mode=source_mode,  # type: ignore[arg-type]
    )


def _compact_pose_landmarks(pose: PoseFrame | None) -> list[list[float]] | None:
    """Convert PoseFrame landmarks into an ordered 33-entry list [x, y, vis] for compact JSON."""
    if pose is None or not pose.landmarks:
        return None
    return [
        [
            round(float(pose.landmarks[name].x), 4),
            round(float(pose.landmarks[name].y), 4),
            round(float(pose.landmarks[name].visibility), 2),
        ]
        if name in pose.landmarks and pose.landmarks[name].visibility >= _LIVE_POSE_MIN_VIS
        else [0.0, 0.0, 0.0]
        for name in POSE_LANDMARK_NAMES
    ]


def _serialize_detections(det: FrameDetections) -> list[dict[str, Any]]:
    return [
        {
            "label": d.label,
            "x": round(float(d.x), 1),
            "y": round(float(d.y), 1),
            "w": round(float(d.width), 1),
            "h": round(float(d.height), 1),
            "conf": round(float(d.confidence), 2),
        }
        for d in det.detections
    ]


class LiveCameraProcessor:
    """Stateful processor for a single WebSocket live-coaching stream."""

    def __init__(
        self,
        config: LiveSessionConfig,
        detector: Any,
        pose_estimator: Any,
        settings: AppSettings,
        *,
        detector_lock: threading.Lock | None = None,
    ) -> None:
        self.config = config
        self.detector = detector
        self.pose_estimator = pose_estimator
        self.settings = settings
        self.detector_lock = detector_lock
        self.frame_index = 0
        self.last_pose: PoseFrame | None = None
        self._last_cue: str | None = None
        self._arrival_times: deque[float] = deque(maxlen=20)
        self._effective_fps: float = float(config.fps)
        self._ball_size_gate = build_ball_size_gate(settings)
        self._pose_executor = (
            ThreadPoolExecutor(max_workers=1, thread_name_prefix="live-pose")
            if pose_estimator is not None
            else None
        )

        wall_quality = WallHomography.assess_points(
            config.wall.points, config.frame_width, config.frame_height
        )
        self._wall_coverage_ratio = float(wall_quality["coverage_ratio"])
        self._wall_crop_box: tuple[int, int, int, int] | None = None
        if (
            bool(getattr(settings, "windowed_wall_crop", True))
            and self._wall_coverage_ratio < float(getattr(settings, "wall_crop_max_coverage", 0.42))
            and getattr(detector, "supports_threshold_override", False)
        ):
            xs = [float(p[0]) for p in config.wall.points]
            ys = [float(p[1]) for p in config.wall.points]
            side = min(config.frame_width, config.frame_height)
            cx = int((min(xs) + max(xs)) / 2.0)
            cy = int((min(ys) + max(ys)) / 2.0)
            x1 = max(0, min(config.frame_width - side, cx - side // 2))
            y1 = max(0, min(config.frame_height - side, cy - side // 2))
            self._wall_crop_box = (x1, y1, x1 + side, y1 + side)

        contact_cfg = ContactConfig(
            suppression=settings.contact_suppression,
            minimum_confidence=settings.detector_confidence,
        )
        adaptive_wall = bool(getattr(settings, "adaptive_wall_impulse", True))
        wall_cfg = WallImpulseConfig(
            minimum_confidence=settings.detector_confidence,
            normalize_to_reference=adaptive_wall,
            enable_2d_rebound_fallback=adaptive_wall,
        )
        pairing_cfg = PairingConfig(
            min_gap_frames=2 if config.source_mode == "camera" else 4,
        )
        self.analyzer = StreamingSessionAnalyzer(
            wall=config.wall,
            fps=config.fps,
            wall_distance_m=config.wall_distance_m,
            handedness=config.handedness,
            contact_config=contact_cfg,
            wall_config=wall_cfg,
            pairing_config=pairing_cfg,
            max_window_frames=360,
        )

    def _maybe_update_camera_fps(self, now: float) -> None:
        """Adapt analyzer FPS to actual live camera throughput under backpressure."""
        if self.config.source_mode != "camera":
            return
        self._arrival_times.append(now)
        if len(self._arrival_times) < 8:
            return
        span = self._arrival_times[-1] - self._arrival_times[0]
        if span < 0.25:
            return
        measured_fps = (len(self._arrival_times) - 1) / span
        clamped_fps = max(4.0, min(60.0, measured_fps))
        if abs(clamped_fps - self._effective_fps) / max(self._effective_fps, 1.0) >= 0.15:
            self._effective_fps = clamped_fps
            self.analyzer.update_fps(clamped_fps)

    def process_jpeg(self, jpeg_bytes: bytes) -> dict[str, Any]:
        """Decode one JPEG frame, run detector + strided Pose + analyzer, return live payload."""
        arr = np.frombuffer(jpeg_bytes, dtype=np.uint8)
        frame_bgr = cv2.imdecode(arr, cv2.IMREAD_COLOR)
        if frame_bgr is None:
            raise ValueError("Invalid JPEG frame")

        idx = self.frame_index
        self.frame_index += 1
        t0 = time.perf_counter()
        self._maybe_update_camera_fps(t0)

        run_pose = (
            self._pose_executor is not None
            and self.pose_estimator is not None
            and (self.config.pose_stride == 1 or idx % self.config.pose_stride == 0 or self.last_pose is None)
        )
        pose_future = (
            self._pose_executor.submit(
                self.pose_estimator.predict,
                frame_bgr,
                frame_index=idx,
                fps=self.config.fps,
            )
            if run_pose and self._pose_executor is not None
            else None
        )

        if self.detector_lock is not None:
            with self.detector_lock:
                det = self.detector.predict(frame_bgr, idx)
        else:
            det = self.detector.predict(frame_bgr, idx)
        if self._ball_size_gate is not None:
            det = self._ball_size_gate.filter_frame(det)

        wall_det: FrameDetections | None = None
        if self._wall_crop_box is not None and not det.has_class(self.settings.ball_class):
            x1c, y1c, x2c, y2c = self._wall_crop_box
            crop = frame_bgr[y1c:y2c, x1c:x2c]
            if crop.size > 0:
                if self.detector_lock is not None:
                    with self.detector_lock:
                        cdet = self.detector.predict(
                            crop, idx, threshold=self.settings.wall_crop_confidence
                        )
                else:
                    cdet = self.detector.predict(
                        crop, idx, threshold=self.settings.wall_crop_confidence
                    )
                mapped = tuple(
                    Detection(
                        label=d.label,
                        confidence=d.confidence,
                        x=d.x + x1c,
                        y=d.y + y1c,
                        width=d.width,
                        height=d.height,
                    )
                    for d in cdet.detections
                    if d.label == self.settings.ball_class
                )
                if mapped:
                    wall_det = FrameDetections(
                        idx, det.frame_width, det.frame_height, det.detections + mapped
                    )

        pose_for_analyzer: PoseFrame | None = None
        if pose_future is not None:
            cand = pose_future.result()
            if det.has_class(self.settings.player_class) and cand is not None and cand.landmarks:
                self.last_pose = cand
                pose_for_analyzer = cand

        self.analyzer.ingest(det, pose_for_analyzer, wall_frame_detections=wall_det)
        poll = self.analyzer.poll_updates()
        elapsed_ms = (time.perf_counter() - t0) * 1000.0
        fps_est = (1000.0 / elapsed_ms) if elapsed_ms > 0.5 else 0.0

        summary = poll["live_summary"]
        live_events = poll["live_events"]
        if live_events:
            last_ev = live_events[-1]
            shot = last_ev.get("shot") or {}
            stroke_lbl = shot.get("stroke_type")
            speed = shot.get("ball_speed_kmh")
            if stroke_lbl:
                cue = f"{stroke_lbl.upper()}"
                if isinstance(speed, (int, float)) and speed > 0:
                    cue = f"{cue} · {round(float(speed))} km/h"
                self._last_cue = cue

        return {
            "type": "frame_result",
            "frame_index": idx,
            "fps": round(float(self._effective_fps), 2),
            "inference_ms": round(elapsed_ms, 1),
            "fps_est": round(fps_est, 1),
            "detections": _serialize_detections(det),
            "pose": _compact_pose_landmarks(self.last_pose),
            "summary": summary,
            "live_events": live_events,
            "unpaired_walls": poll.get("unpaired_walls") or [],
            "sequence_cue": self._last_cue,
        }

    def finalize(self) -> dict[str, Any]:
        """Finalize streaming analysis and return session summary with sequence coaching."""
        if self._pose_executor is not None:
            self._pose_executor.shutdown(wait=False)
        return self.analyzer.finalize()


def build_default_pose_estimator(settings: AppSettings) -> MediaPipePoseEstimator | None:
    """Create a fresh per-session MediaPipePoseEstimator when weights exist cleanly."""
    pose_path = Path(settings.pose_model_path)
    if not pose_path.is_absolute():
        pose_path = _PROJECT_ROOT / pose_path
    if not pose_path.is_file():
        return None
    return MediaPipePoseEstimator(pose_path)


def get_shared_live_detector(
    settings: AppSettings,
    factory: Callable[[AppSettings], Any],
) -> tuple[Any, threading.Lock]:
    """Return cached detector and its thread lock for safe WebSocket inference."""
    detector = _SHARED_DETECTOR.get_or_create(settings, factory)
    return detector, _SHARED_DETECTOR.lock
