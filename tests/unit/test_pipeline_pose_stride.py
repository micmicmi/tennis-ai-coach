"""Unit tests for Stage 30 pipeline overlap, pose_stride, and contact-frame Pose backfill."""

from __future__ import annotations

from pathlib import Path
from typing import Any

import cv2
import numpy as np

from tennis_ai_coach.calibration import WallHomography
from tennis_ai_coach.config import AppSettings
from tennis_ai_coach.detection import Detection, FrameDetections
from tennis_ai_coach.pipeline import analyze_video
from tennis_ai_coach.pose import Landmark, PoseFrame


def _write_dummy_video(path: Path, n_frames: int = 15, fps: float = 24.0) -> None:
    fourcc = cv2.VideoWriter_fourcc(*"mp4v")
    writer = cv2.VideoWriter(str(path), fourcc, fps, (320, 240))
    assert writer.isOpened()
    for i in range(n_frames):
        frame = np.full((240, 320, 3), (20 + i * 5) % 255, dtype=np.uint8)
        writer.write(frame)
    writer.release()


def _make_pose(frame_index: int, hip_x: float = 0.5) -> PoseFrame:
    def _lm(x: float, y: float) -> Landmark:
        return Landmark(x=x, y=y, z=0.0, visibility=0.95, presence=0.95)

    return PoseFrame(
        frame_index=frame_index,
        timestamp_ms=round(frame_index * 1000.0 / 24.0),
        frame_width=320,
        frame_height=240,
        landmarks={
            "left_shoulder": _lm(hip_x - 0.08, 0.35),
            "right_shoulder": _lm(hip_x + 0.08, 0.35),
            "left_elbow": _lm(hip_x - 0.14, 0.45),
            "right_elbow": _lm(hip_x + 0.14, 0.45),
            "left_wrist": _lm(hip_x - 0.18, 0.52),
            "right_wrist": _lm(hip_x + 0.18, 0.52),
            "left_hip": _lm(hip_x - 0.05, 0.55),
            "right_hip": _lm(hip_x + 0.05, 0.55),
            "left_knee": _lm(hip_x - 0.06, 0.72),
            "right_knee": _lm(hip_x + 0.06, 0.72),
            "left_ankle": _lm(hip_x - 0.06, 0.90),
            "right_ankle": _lm(hip_x + 0.06, 0.90),
        },
    )


class _OverlapStubDetector:
    """Detector exposing supports_pipeline_overlap=True with a synthetic contact on frame 4."""

    supports_pipeline_overlap = True

    def __init__(self, contact_frame: int = 4) -> None:
        self.contact_frame = contact_frame
        self.seen_frames: list[int] = []

    def predict(self, frame_bgr: Any, frame_index: int) -> FrameDetections:
        self.seen_frames.append(frame_index)
        dets = [Detection("player", 0.92, 160.0, 140.0, 60.0, 140.0)]
        # Place ball near racket on contact_frame (which is NOT divisible by 3 when contact_frame=4)
        if frame_index == self.contact_frame:
            dets.append(Detection("tennis_racket", 0.90, 210.0, 130.0, 40.0, 50.0))
            dets.append(Detection("tennis_ball", 0.90, 215.0, 130.0, 12.0, 12.0))
        elif abs(frame_index - self.contact_frame) == 1:
            dets.append(Detection("tennis_racket", 0.85, 200.0, 130.0, 40.0, 50.0))
            dets.append(Detection("tennis_ball", 0.88, 250.0, 120.0, 12.0, 12.0))
        else:
            dets.append(Detection("tennis_ball", 0.88, 120.0 + frame_index * 4.0, 100.0, 12.0, 12.0))
        return FrameDetections(frame_index, 320, 240, tuple(dets))


class _TrackingPoseEstimator:
    """Records video-mode predict calls vs image-mode backfill calls."""

    def __init__(self) -> None:
        self.video_calls: list[int] = []
        self.image_calls: list[int] = []
        self._last_idx = -1

    def predict(self, frame_bgr: Any, *, frame_index: int, fps: float) -> PoseFrame:
        # Enforce MediaPipe VIDEO monotonic timestamp rule!
        assert frame_index > self._last_idx, "VIDEO timestamps must be strictly increasing"
        self._last_idx = frame_index
        self.video_calls.append(frame_index)
        return _make_pose(frame_index, hip_x=0.5)

    def predict_image(self, frame_bgr: Any, *, frame_index: int, fps: float) -> PoseFrame:
        self.image_calls.append(frame_index)
        return _make_pose(frame_index, hip_x=0.5)


class _FakeProgressiveReader:
    """Minimal ProgressiveVideoReader-compatible wrapper around a real mp4."""

    def __init__(self, video_path: Path) -> None:
        self._cap = cv2.VideoCapture(str(video_path))
        self.fps = float(self._cap.get(cv2.CAP_PROP_FPS) or 24.0)
        self.width = int(self._cap.get(cv2.CAP_PROP_FRAME_WIDTH))
        self.height = int(self._cap.get(cv2.CAP_PROP_FRAME_HEIGHT))
        self.frame_count = int(self._cap.get(cv2.CAP_PROP_FRAME_COUNT))

    def frames(self, max_frames: int | None = None):
        idx = 0
        while max_frames is None or idx < max_frames:
            ok, frame = self._cap.read()
            if not ok:
                break
            yield idx, frame
            idx += 1

    def close(self) -> None:
        self._cap.release()


def test_pose_stride_reduces_inferences_and_backfills_exact_contacts(tmp_path: Path) -> None:
    video_path = tmp_path / "clip.mp4"
    _write_dummy_video(video_path, n_frames=15, fps=24.0)
    wall = WallHomography(
        [(40.0, 20.0), (280.0, 20.0), (280.0, 120.0), (40.0, 120.0)],
        frame_size=(320, 240),
    )

    detector = _OverlapStubDetector(contact_frame=4)
    pose_est = _TrackingPoseEstimator()
    settings = AppSettings(
        detector_mode="local",
        pose_stride=3,
        windowed_wall_crop=False,
        audio_wall_recovery=False,
    )
    metrics: dict[str, Any] = {}
    reader = _FakeProgressiveReader(video_path)
    try:
        result = analyze_video(
            video_path=video_path,
            detector=detector,
            pose_estimator=pose_est,
            wall=wall,
            settings=settings,
            wall_distance_m=3.8,
            handedness="right",
            output_json=tmp_path / "result.json",
            output_overlay=tmp_path / "overlay.json",
            performance_metrics=metrics,
            video_reader=reader,
        )
    finally:
        reader.close()

    # Main scan ran Pose only on stride=3 frames: 0, 3, 6, 9, 12
    assert pose_est.video_calls == [0, 3, 6, 9, 12]
    # Frame 4 was a contact skipped by stride=3, so backfill ran predict_image(4)
    assert 4 in pose_est.image_calls
    assert metrics["_pose_stride"] == 3
    assert metrics["_pose_backfill_frames"] >= 1
    assert metrics["_pose_inferences"] == len(set(pose_est.video_calls) | set(pose_est.image_calls))
    assert detector.seen_frames == list(range(15))
    assert result["summary"]["total_strokes"] >= 1
    # Contact at frame 4 must have measured pose & valid stroke classification
    contact_shot = next(s for s in result["shots"] if s["contact_frame"] == 4)
    assert contact_shot["pose_quality"]["source"] == "measured"
    assert contact_shot["stroke_type"] == "forehand"
