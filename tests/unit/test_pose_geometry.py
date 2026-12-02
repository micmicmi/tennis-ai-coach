"""Pose metrics must abstain on missing, invalid or low-visibility evidence."""

from __future__ import annotations

import math

import pytest

from tennis_ai_coach.pose import Landmark, PoseFrame, pose_metrics


def landmark(x: float, y: float, visibility: float = 0.9) -> Landmark:
    return Landmark(x=x, y=y, z=0.0, visibility=visibility)


def frame(**landmarks: Landmark) -> PoseFrame:
    return PoseFrame(
        frame_index=12,
        timestamp_ms=400,
        frame_width=200,
        frame_height=100,
        landmarks=landmarks,
    )


def test_computes_six_metrics_from_visible_landmarks() -> None:
    pose = frame(
        left_hip=landmark(0.25, 0.25),
        left_knee=landmark(0.25, 0.75),
        left_ankle=landmark(0.50, 0.75),
        right_hip=landmark(0.75, 0.25),
        right_knee=landmark(0.75, 0.75),
        right_ankle=landmark(0.50, 0.75),
        left_shoulder=landmark(0.25, 0.10),
        left_elbow=landmark(0.25, 0.40),
        left_wrist=landmark(0.50, 0.40),
        right_shoulder=landmark(0.75, 0.10),
        right_elbow=landmark(0.75, 0.40),
        right_wrist=landmark(0.50, 0.40),
    )

    metrics = pose_metrics(pose)

    assert metrics["left_knee_angle_deg"] == pytest.approx(90)
    assert metrics["right_knee_angle_deg"] == pytest.approx(90)
    assert metrics["left_elbow_angle_deg"] == pytest.approx(90)
    assert metrics["right_elbow_angle_deg"] == pytest.approx(90)
    assert metrics["shoulder_line_angle_deg"] == pytest.approx(0)
    assert metrics["hip_line_angle_deg"] == pytest.approx(0)


@pytest.mark.parametrize("visibility", [0.649, 0.0, math.nan, math.inf])
def test_low_or_invalid_visibility_abstains(visibility: float) -> None:
    pose = frame(
        left_hip=landmark(0.0, 0.0, visibility),
        left_knee=landmark(0.0, 0.5),
        left_ankle=landmark(0.5, 0.5),
    )
    assert pose_metrics(pose)["left_knee_angle_deg"] is None


def test_visibility_boundary_is_inclusive() -> None:
    pose = frame(
        left_hip=landmark(0.0, 0.0, 0.65),
        left_knee=landmark(0.0, 0.5),
        left_ankle=landmark(0.5, 0.5),
    )
    assert pose_metrics(pose)["left_knee_angle_deg"] == pytest.approx(90)


def test_missing_and_degenerate_points_abstain() -> None:
    pose = frame(
        left_hip=landmark(0.0, 0.5),
        left_knee=landmark(0.0, 0.5),
        left_ankle=landmark(0.5, 0.5),
    )
    metrics = pose_metrics(pose)
    assert metrics["left_knee_angle_deg"] is None
    assert metrics["right_knee_angle_deg"] is None
