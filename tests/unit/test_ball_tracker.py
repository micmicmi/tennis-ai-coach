"""Synthetic trajectories verify missing-data boundaries and association."""

import pytest

from tennis_ai_coach.detection import Detection, FrameDetections
from tennis_ai_coach.tracking.kalman import BallTracker, TrackerConfig


def frame(index, *points):
    return FrameDetections(index, 1080, 1920, tuple(
        Detection("tennis_ball", confidence, x, 100, 10, 10)
        for x, confidence in points
    ))


def test_linear_motion_and_short_gap_prediction():
    tracker = BallTracker()
    for i in range(10):
        result = tracker.update(frame(i, (100 + 10 * i, 0.9)))
    assert result["x"] == pytest.approx(190, abs=1)
    predicted = tracker.update(frame(10))
    assert predicted["x"] == pytest.approx(200, abs=2)
    assert predicted["observed"] is False
    assert predicted["confidence"] is None
    assert predicted["status"] == "predicted"


def test_prediction_stops_after_exact_missing_budget_and_restarts_new_segment():
    tracker = BallTracker(TrackerConfig(max_missing=2))
    tracker.update(frame(0, (100, 0.9)))
    assert tracker.update(frame(1))["status"] == "predicted"
    assert tracker.update(frame(2))["status"] == "predicted"
    reset = tracker.update(frame(3))
    assert reset["x"] is None
    assert reset["status"] == "reset"
    restarted = tracker.update(frame(4, (800, 0.9)))
    assert restarted["segment_id"] == 2


def test_nearest_gated_candidate_wins_over_high_confidence_outlier():
    tracker = BallTracker()
    tracker.update(frame(0, (100, 0.9)))
    result = tracker.update(frame(1, (110, 0.7), (800, 0.99)))
    assert result["raw_x"] == 800
    assert result["observation_x"] == 110
    assert result["observed"] is True
    rejected = tracker.update(frame(2, (900, 0.99)))
    assert rejected["observed"] is False


def test_low_confidence_and_non_ball_cannot_initialize():
    tracker = BallTracker()
    assert tracker.update(frame(0, (100, 0.4)))["x"] is None
    assert tracker.update(FrameDetections(1, 1080, 1920, (
        Detection("tennis_racket", 0.99, 100, 100, 10, 10),
    )))["x"] is None


def test_out_of_frame_prediction_stops():
    tracker = BallTracker()
    for i in range(6):
        tracker.update(frame(i, (910 + 30 * i, 0.9)))
    assert tracker.update(frame(6))["status"] == "reset"


def test_rejects_noncontiguous_timeline():
    with pytest.raises(ValueError, match="contiguous"):
        BallTracker().update(frame(1))


def test_recovery_requires_two_consecutive_displaced_detections():
    tracker = BallTracker(TrackerConfig(recovery_enabled=True))
    tracker.update(frame(0, (100, 0.9)))
    first = tracker.update(frame(1, (700, 0.9)))
    assert first["status"] == "predicted"
    result = tracker.update(frame(2, (720, 0.9)))
    assert result["status"] == "recovered"
    assert result["observed"] is True
    assert result["x"] == 720
    assert result["segment_id"] == 2
    assert tracker.state[2] == 20


def test_single_outlier_cannot_relocate_filter():
    tracker = BallTracker(TrackerConfig(recovery_enabled=True))
    tracker.update(frame(0, (100, 0.9)))
    tracker.update(frame(1, (700, 0.9)))
    result = tracker.update(frame(2, (110, 0.9)))
    assert result["status"] == "observed"
    assert result["segment_id"] == 1
    assert tracker.recovery_candidate is None


@pytest.mark.parametrize("middle", [(), ((710, 0.4),)])
def test_recovery_is_broken_by_missing_or_weak_frame(middle):
    tracker = BallTracker(TrackerConfig(recovery_enabled=True))
    tracker.update(frame(0, (100, 0.9)))
    tracker.update(frame(1, (700, 0.9)))
    tracker.update(frame(2, *middle))
    assert tracker.update(frame(3, (720, 0.9)))["status"] == "predicted"


def test_inconsistent_displaced_detections_cannot_recover():
    tracker = BallTracker(TrackerConfig(recovery_enabled=True))
    tracker.update(frame(0, (100, 0.9)))
    tracker.update(frame(1, (500, 0.9)))
    assert tracker.update(frame(2, (900, 0.9)))["status"] == "predicted"


@pytest.mark.parametrize("settings", [
    {"max_missing": -1}, {"gate_pixels": float("nan")},
    {"measurement_variance": 0}, {"minimum_confidence": 1.1},
])
def test_rejects_invalid_configuration(settings):
    with pytest.raises(ValueError):
        TrackerConfig(**settings)
