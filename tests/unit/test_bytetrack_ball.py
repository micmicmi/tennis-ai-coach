"""Unit tests for near-wall ByteTrack-2Stage (Raw) ball filter and pipeline gating (ADR-039)."""

from __future__ import annotations

from pathlib import Path
from typing import Any

import cv2
import numpy as np
import pytest

from tennis_ai_coach.calibration import WallHomography
from tennis_ai_coach.config import AppSettings
from tennis_ai_coach.detection.models import Detection, FrameDetections
from tennis_ai_coach.pipeline import analyze_video
from tennis_ai_coach.tracking.bytetrack_ball import ByteTrackBallConfig, ByteTrackBallFilter


def _frame(idx: int, dets: list[Detection], w: int = 1080, h: int = 1920) -> FrameDetections:
    return FrameDetections(frame_index=idx, frame_width=w, frame_height=h, detections=tuple(dets))


def test_bytetrack_recovers_low_conf_ball_with_exact_raw_coordinates() -> None:
    """Active track (>=2 high hits) recovers a motion-blurred low-conf ball with exact RAW coords."""
    bt = ByteTrackBallFilter(fps=30.0, height_px=1920, config=ByteTrackBallConfig())

    # Frames 0 & 1: two high-conf detections establishing velocity (+20, -30) px/frame
    f0 = bt.filter_frame(_frame(0, [Detection("tennis_ball", 0.85, 500.0, 900.0, 24.0, 24.0)]))
    f1 = bt.filter_frame(_frame(1, [Detection("tennis_ball", 0.88, 520.0, 870.0, 24.0, 24.0)]))
    assert len(f0.detections) == 1
    assert len(f1.detections) == 1

    # Frame 2: blurred ball at conf=0.23 near predicted (540, 840) -> exact raw (544.5, 837.25)
    f2 = bt.filter_frame(_frame(2, [Detection("tennis_ball", 0.23, 544.5, 837.25, 22.0, 26.0)]))
    assert len(f2.detections) == 1
    ball = f2.detections[0]
    assert ball.label == "tennis_ball"
    assert ball.x == pytest.approx(544.5)
    assert ball.y == pytest.approx(837.25)
    assert ball.width == pytest.approx(22.0)
    assert ball.height == pytest.approx(26.0)
    assert ball.confidence >= 0.50
    assert bt.stats["low_recovered"] == 1


def test_bytetrack_rejects_out_of_gate_low_conf_noise_and_low_conf_non_balls() -> None:
    """Low-conf ball far from predicted position and low-conf player/racket boxes are rejected."""
    bt = ByteTrackBallFilter(fps=30.0, height_px=1920, config=ByteTrackBallConfig())
    bt.filter_frame(_frame(0, [Detection("tennis_ball", 0.85, 500.0, 900.0, 24.0, 24.0)]))
    bt.filter_frame(_frame(1, [Detection("tennis_ball", 0.85, 510.0, 890.0, 24.0, 24.0)]))

    # Frame 2: low-conf ball 600px away (noise) + low-conf player (0.30) + high-conf player (0.90)
    f2 = bt.filter_frame(
        _frame(
            2,
            [
                Detection("tennis_ball", 0.30, 100.0, 200.0, 20.0, 20.0),
                Detection("player", 0.30, 400.0, 1000.0, 200.0, 400.0),
                Detection("player", 0.90, 500.0, 1000.0, 200.0, 400.0),
            ],
        )
    )
    assert [d.label for d in f2.detections] == ["player"]
    assert f2.detections[0].confidence == pytest.approx(0.90)
    assert bt.stats["low_recovered"] == 0


def test_bytetrack_requires_two_hits_before_low_stage_recovery() -> None:
    """Single-frame noise track (hits=1) must not trigger Stage 2 low-conf recovery."""
    bt = ByteTrackBallFilter(fps=30.0, height_px=1920, config=ByteTrackBallConfig())
    bt.filter_frame(_frame(0, [Detection("tennis_ball", 0.70, 500.0, 900.0, 20.0, 20.0)]))
    f1 = bt.filter_frame(_frame(1, [Detection("tennis_ball", 0.25, 505.0, 895.0, 20.0, 20.0)]))
    assert len(f1.detections) == 0
    assert bt.stats["low_recovered"] == 0


def _write_dummy_video(path: Path, n_frames: int = 5, width: int = 320, height: int = 240) -> None:
    fourcc = cv2.VideoWriter_fourcc(*"mp4v")
    writer = cv2.VideoWriter(str(path), fourcc, 30.0, (width, height))
    frame = np.zeros((height, width, 3), dtype=np.uint8)
    for _ in range(n_frames):
        writer.write(frame)
    writer.release()


class _RecordingDetector:
    supports_pipeline_overlap = False
    supports_threshold_override = True

    def __init__(self) -> None:
        self.thresholds_seen: list[float | None] = []

    def predict(self, frame_bgr: Any, frame_index: int, *, threshold: float | None = None) -> FrameDetections:
        self.thresholds_seen.append(threshold)
        h, w = frame_bgr.shape[:2]
        return FrameDetections(frame_index=frame_index, frame_width=w, frame_height=h, detections=())


class _NullPose:
    def predict(self, frame_bgr: Any, frame_index: int, fps: float) -> None:
        return None


@pytest.mark.parametrize(
    ("wall_pts", "expected_threshold"),
    [
        # Near wall: coverage ~0.64 >= 0.42 -> ByteTrack active -> threshold=0.15
        (((32.0, 24.0), (288.0, 24.0), (288.0, 216.0), (32.0, 216.0)), 0.15),
        # Far wall: coverage ~0.16 < 0.42 -> ByteTrack inactive -> threshold=None (default 0.50)
        (((96.0, 72.0), (224.0, 72.0), (224.0, 168.0), (96.0, 168.0)), None),
    ],
)
def test_pipeline_gates_near_wall_bytetrack_by_coverage_ratio(
    tmp_path: Path,
    wall_pts: tuple[tuple[float, float], ...],
    expected_threshold: float | None,
) -> None:
    """Pipeline enables low-conf ByteTrack ONLY when wall_coverage_ratio >= 0.42."""
    video_path = tmp_path / "sample.mp4"
    _write_dummy_video(video_path, n_frames=4, width=320, height=240)
    wall = WallHomography(wall_pts, frame_size=(320, 240))
    det = _RecordingDetector()
    settings = AppSettings(
        near_wall_bytetrack=True,
        bytetrack_low_confidence=0.15,
        windowed_wall_crop=False,
        audio_wall_recovery=False,
        pose_stride=1,
    )
    timings: dict[str, Any] = {}
    analyze_video(
        video_path=video_path,
        detector=det,
        pose_estimator=_NullPose(),
        wall=wall,
        settings=settings,
        wall_distance_m=2.5,
        handedness="right",
        output_json=tmp_path / "result.json",
        output_overlay=tmp_path / "overlay.json",
        performance_metrics=timings,
    )
    assert det.thresholds_seen == [expected_threshold] * 4
    if expected_threshold is not None:
        assert "_bytetrack_low_recovered" in timings
    else:
        assert "_bytetrack_low_recovered" not in timings
