"""Unit tests for the streaming running-median ball size gate and pipeline integration."""

from __future__ import annotations

from pathlib import Path
from typing import Any

import cv2
import numpy as np
import pytest

from tennis_ai_coach.api.live_session import LiveCameraProcessor, parse_live_config
from tennis_ai_coach.calibration import WallHomography
from tennis_ai_coach.config import AppSettings
from tennis_ai_coach.detection import save_detection_cache
from tennis_ai_coach.detection.models import Detection, FrameDetections
from tennis_ai_coach.pipeline import analyze_video
from tennis_ai_coach.tracking.ball_size_gate import (
    BallSizeGateConfig,
    BallSizeGateFilter,
    build_ball_size_gate,
)


def _frame(idx: int, dets: list[Detection], w: int = 1080, h: int = 1920) -> FrameDetections:
    return FrameDetections(frame_index=idx, frame_width=w, frame_height=h, detections=tuple(dets))


def _write_dummy_video(path: Path, n_frames: int = 20, width: int = 320, height: int = 240) -> None:
    writer = cv2.VideoWriter(str(path), cv2.VideoWriter_fourcc(*"mp4v"), 30.0, (width, height))
    assert writer.isOpened()
    frame = np.zeros((height, width, 3), dtype=np.uint8)
    for _ in range(n_frames):
        writer.write(frame)
    writer.release()


def test_size_gate_warmup_and_rejects_oversized_shoe_without_contaminating_median() -> None:
    """Rejects >2.2x balls after min_samples without letting outliers shift the median."""
    gate = BallSizeGateFilter(
        BallSizeGateConfig(
            min_confidence=0.50,
            reference_min_confidence=0.50,
            max_ratio=2.2,
            min_samples=15,
        )
    )
    # Warmup: 14 normal balls (20x20) + low-conf noise (conf=0.25) that must not count as samples
    for idx in range(14):
        out = gate.filter_frame(
            _frame(
                idx,
                [
                    Detection("tennis_ball", 0.72, 400.0, 500.0, 20.0, 20.0),
                    Detection("tennis_ball", 0.25, 100.0, 100.0, 65.0, 65.0),
                ],
            )
        )
        assert len(out.detections) == 2
        assert gate.current_median_px is None

    # Sample 15: warmup still inactive during frame 14, then active immediately afterwards
    f14 = gate.filter_frame(
        _frame(14, [Detection("tennis_ball", 0.80, 410.0, 510.0, 20.0, 20.0)])
    )
    assert len(f14.detections) == 1
    assert gate.current_median_px == pytest.approx(20.0)

    # Frame 15: oversized 52x58 shoe FP (> 2.2 * 20 = 44) dropped; motion-blurred 55x18 ball
    # (min_side=18), low-conf 0.30 ball, and non-ball player/racket detections all pass through.
    f15 = gate.filter_frame(
        _frame(
            15,
            [
                Detection("tennis_ball", 0.68, 300.0, 1500.0, 52.0, 58.0),
                Detection("tennis_ball", 0.85, 420.0, 500.0, 55.0, 18.0),
                Detection("tennis_ball", 0.30, 305.0, 1490.0, 52.0, 52.0),
                Detection("player", 0.96, 300.0, 1100.0, 220.0, 460.0),
            ],
        )
    )
    assert [(d.label, round(d.confidence, 2), d.width) for d in f15.detections] == [
        ("tennis_ball", 0.85, 55.0),
        ("tennis_ball", 0.30, 52.0),
        ("player", 0.96, 220.0),
    ]
    assert gate.stats["filtered"] == 1
    assert gate.stats["samples"] == 16


def test_ball_size_gate_config_validation_and_builder() -> None:
    assert build_ball_size_gate(AppSettings(ball_size_gate=False)) is None
    gate = build_ball_size_gate(
        AppSettings(
            ball_size_gate=True,
            ball_size_gate_max_ratio=2.2,
            ball_size_gate_min_samples=15,
        )
    )
    assert gate is not None
    assert gate.config.max_ratio == pytest.approx(2.2)
    assert gate.config.min_samples == 15

    with pytest.raises(ValueError, match="BALL_SIZE_GATE_MAX_RATIO"):
        AppSettings(ball_size_gate_max_ratio=1.0)
    with pytest.raises(ValueError, match="BALL_SIZE_GATE_MIN_SAMPLES"):
        AppSettings(ball_size_gate_min_samples=0)


class _NullPose:
    def predict(self, frame_bgr: Any, frame_index: int, fps: float) -> None:
        return None


class _FixedSequenceDetector:
    supports_pipeline_overlap = False
    supports_threshold_override = True

    def __init__(self, frames: list[FrameDetections]) -> None:
        self._frames = frames

    def predict(self, frame_bgr: Any, frame_index: int, *, threshold: float | None = None) -> FrameDetections:
        return self._frames[frame_index]


def test_pipeline_applies_ball_size_gate_in_live_and_cached_scans(tmp_path: Path) -> None:
    video_path = tmp_path / "rally.mp4"
    _write_dummy_video(video_path, n_frames=18, width=320, height=240)
    wall = WallHomography(((96.0, 72.0), (224.0, 72.0), (224.0, 168.0), (96.0, 168.0)), frame_size=(320, 240))
    frames = [
        _frame(
            i,
            [Detection("tennis_ball", 0.85, 140.0 + i, 100.0, 12.0, 12.0)],
            w=320,
            h=240,
        )
        for i in range(16)
    ]
    # Frames 16 & 17 carry an oversized 35x35 shoe FP (> 2.2 * 12 = 26.4) alongside player box
    for i in (16, 17):
        frames.append(
            _frame(
                i,
                [
                    Detection("tennis_ball", 0.62, 160.0, 200.0, 35.0, 35.0),
                    Detection("player", 0.90, 160.0, 170.0, 60.0, 120.0),
                ],
                w=320,
                h=240,
            )
        )

    settings = AppSettings(
        ball_size_gate=True,
        windowed_wall_crop=False,
        audio_wall_recovery=False,
        near_wall_bytetrack=False,
        pose_stride=1,
    )
    cache_path = tmp_path / "det_cache.json"
    timings_live: dict[str, Any] = {}
    analyze_video(
        video_path=video_path,
        detector=_FixedSequenceDetector(frames),
        pose_estimator=_NullPose(),
        wall=wall,
        settings=settings,
        wall_distance_m=4.0,
        handedness="right",
        output_json=tmp_path / "live_result.json",
        detection_cache=cache_path,
        performance_metrics=timings_live,
    )
    assert timings_live["_ball_size_gate_filtered"] == 2

    # Also verify cached scan filters pre-existing unfiltered caches cleanly
    unfiltered_cache = tmp_path / "unfiltered_cache.json"
    save_detection_cache(unfiltered_cache, video_path=video_path, model_id="v2", frames=frames)
    timings_cached: dict[str, Any] = {}
    analyze_video(
        video_path=video_path,
        detector=None,
        pose_estimator=_NullPose(),
        wall=wall,
        settings=settings,
        wall_distance_m=4.0,
        handedness="right",
        output_json=tmp_path / "cached_result.json",
        detection_cache=unfiltered_cache,
        reuse_detections=True,
        performance_metrics=timings_cached,
    )
    assert timings_cached["_ball_size_gate_filtered"] == 2


def test_live_camera_processor_strips_oversized_ball_before_emitting() -> None:
    settings = AppSettings(ball_size_gate=True, windowed_wall_crop=False)
    live_cfg = parse_live_config(
        {
            "handedness": "right",
            "wall_distance_m": 4.0,
            "fps": 30.0,
            "frame_width": 320,
            "frame_height": 240,
            "pose_stride": 3,
            "wall_points": [[96, 72], [224, 72], [224, 168], [96, 168]],
        },
        settings,
    )
    frames = [
        _frame(i, [Detection("tennis_ball", 0.80, 150.0, 110.0, 10.0, 10.0)], w=320, h=240)
        for i in range(15)
    ]
    frames.append(
        _frame(
            15,
            [
                Detection("tennis_ball", 0.65, 160.0, 210.0, 30.0, 30.0),
                Detection("tennis_ball", 0.82, 152.0, 108.0, 10.0, 10.0),
            ],
            w=320,
            h=240,
        )
    )
    proc = LiveCameraProcessor(live_cfg, _FixedSequenceDetector(frames), None, settings)
    ok, buf = cv2.imencode(".jpg", np.zeros((240, 320, 3), dtype=np.uint8))
    assert ok
    jpeg = bytes(buf)
    last_msg: dict[str, Any] = {}
    for _ in range(16):
        last_msg = proc.process_jpeg(jpeg)
    assert len(last_msg["detections"]) == 1
    assert last_msg["detections"][0]["w"] == pytest.approx(10.0)
    assert proc._ball_size_gate is not None
    assert proc._ball_size_gate.stats["filtered"] == 1
