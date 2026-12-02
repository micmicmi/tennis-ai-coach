"""Pose coverage is conditioned on aligned player detections without accuracy claims."""

from __future__ import annotations

import csv
from pathlib import Path

import pytest

from tennis_ai_coach.detection import Detection, FrameDetections
from tennis_ai_coach.pose.coverage import (
    PoseAvailability,
    load_pose_availability,
    player_conditioned_coverage,
)


def detection_frame(frame_index: int, *, player: bool) -> FrameDetections:
    detections = (
        Detection("player", 0.8, 50, 60, 20, 40),
    ) if player else ()
    return FrameDetections(frame_index, 100, 200, detections)


def test_counts_all_pose_player_availability_outcomes() -> None:
    pose_frames = tuple(
        PoseAvailability(index, detected)
        for index, detected in enumerate((True, False, True, False))
    )
    detection_frames = tuple(
        detection_frame(index, player=present)
        for index, present in enumerate((True, True, False, False))
    )

    result = player_conditioned_coverage(pose_frames, detection_frames)

    assert result["pose_detected_when_player_detected_frames"] == 1
    assert result["pose_missing_when_player_detected_frames"] == 1
    assert result["pose_detected_without_player_detection_frames"] == 1
    assert result["neither_detected_frames"] == 1
    assert result["pose_frame_coverage"] == pytest.approx(0.5)
    assert result["pose_coverage_when_player_detected"] == pytest.approx(0.5)
    assert result["scope"] == "cross_model_availability_not_ground_truth_accuracy"


def test_no_player_detections_produce_an_explicit_null_ratio() -> None:
    pose_frames = (PoseAvailability(0, False),)
    detection_frames = (detection_frame(0, player=False),)

    result = player_conditioned_coverage(pose_frames, detection_frames)

    assert result["pose_coverage_when_player_detected"] is None


def test_rejects_frame_count_or_index_misalignment() -> None:
    with pytest.raises(ValueError, match="counts must match"):
        player_conditioned_coverage((PoseAvailability(0, True),), ())
    with pytest.raises(ValueError, match="alignment breaks"):
        player_conditioned_coverage(
            (PoseAvailability(1, True),),
            (detection_frame(0, player=True),),
        )


def test_load_pose_availability_requires_contiguous_indices(tmp_path: Path) -> None:
    metrics = tmp_path / "metrics.csv"
    with metrics.open("w", encoding="utf-8", newline="") as handle:
        writer = csv.DictWriter(handle, fieldnames=["frame_index", "pose_detected"])
        writer.writeheader()
        writer.writerow({"frame_index": 1, "pose_detected": True})

    with pytest.raises(ValueError, match="contiguous and zero-based"):
        load_pose_availability(metrics)
