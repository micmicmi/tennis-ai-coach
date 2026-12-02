"""Pose output stays JSON-safe and visual evidence respects visibility."""

from __future__ import annotations

import json
import math

import pytest

from tennis_ai_coach.pose import Landmark, PoseFrame
from tennis_ai_coach.pose.serialization import pose_record


def pose() -> PoseFrame:
    return PoseFrame(
        frame_index=3,
        timestamp_ms=100,
        frame_width=200,
        frame_height=100,
        landmarks={
            "left_shoulder": Landmark(0.25, 0.25, 0.0, 0.9),
            "right_shoulder": Landmark(0.75, 0.25, 0.0, 0.9),
        },
    )


def test_pose_record_preserves_coordinates_visibility_and_alignment() -> None:
    record = pose_record(pose())

    assert record["frame_index"] == 3
    assert record["timestamp_ms"] == 100
    assert record["pose_detected"] is True
    assert record["landmarks"]["left_shoulder"]["pixel_x"] == pytest.approx(50)
    assert record["landmarks"]["left_shoulder"]["visibility"] == pytest.approx(0.9)
    assert record["metrics"]["shoulder_line_angle_deg"] == pytest.approx(0)
    json.dumps(record, allow_nan=False)


def test_empty_pose_record_explicitly_abstains() -> None:
    empty = PoseFrame(4, 133, 200, 100)
    record = pose_record(empty)
    assert record["pose_detected"] is False
    assert all(value is None for value in record["metrics"].values())


def test_nonfinite_sdk_values_are_serialized_as_null() -> None:
    invalid = PoseFrame(
        5,
        167,
        200,
        100,
        {"nose": Landmark(math.nan, 0.5, math.inf, math.nan)},
    )
    record = pose_record(invalid)
    assert record["landmarks"]["nose"]["x"] is None
    assert record["landmarks"]["nose"]["z"] is None
    assert record["landmarks"]["nose"]["visibility"] is None
    json.dumps(record, allow_nan=False)


def test_overlay_draws_visible_connection() -> None:
    np = pytest.importorskip("numpy")
    pytest.importorskip("cv2")
    from tennis_ai_coach.pose.drawing import draw_pose

    source = np.zeros((100, 200, 3), dtype=np.uint8)
    output = draw_pose(source, pose())

    assert not np.any(source)
    assert np.any(output)


def test_overlay_skips_face_landmarks() -> None:
    np = pytest.importorskip("numpy")
    pytest.importorskip("cv2")
    from tennis_ai_coach.pose.drawing import draw_pose

    source = np.zeros((100, 200, 3), dtype=np.uint8)
    face_only = PoseFrame(
        frame_index=0,
        timestamp_ms=0,
        frame_width=200,
        frame_height=100,
        landmarks={
            "nose": Landmark(0.5, 0.25, 0.0, 0.99),
            "left_eye": Landmark(0.48, 0.23, 0.0, 0.99),
            "right_ear": Landmark(0.55, 0.25, 0.0, 0.99),
            "mouth_left": Landmark(0.49, 0.28, 0.0, 0.99),
        },
    )
    output = draw_pose(source, face_only)
    assert not np.any(output)
