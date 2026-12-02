"""The SDK adapter preserves frame alignment and landmark provenance."""

from __future__ import annotations

from types import SimpleNamespace

import pytest

from tennis_ai_coach.pose.mediapipe_estimator import (
    POSE_LANDMARK_NAMES,
    pose_frame_from_result,
    video_timestamp_ms,
)


def test_video_timestamp_uses_frame_index_and_fps() -> None:
    assert video_timestamp_ms(0, 30.0) == 0
    assert video_timestamp_ms(12, 30.0) == 400


@pytest.mark.parametrize(
    ("frame_index", "fps"),
    [(-1, 30.0), (0, 0.0), (0, float("nan")), (0, float("inf"))],
)
def test_video_timestamp_rejects_invalid_timeline(frame_index: int, fps: float) -> None:
    with pytest.raises(ValueError):
        video_timestamp_ms(frame_index, fps)


def test_result_is_converted_to_project_contract() -> None:
    point = SimpleNamespace(x=0.25, y=0.5, z=-0.1, visibility=0.8, presence=0.9)
    result = SimpleNamespace(pose_landmarks=[[point]])

    pose = pose_frame_from_result(
        result,
        frame_index=3,
        timestamp_ms=100,
        frame_width=200,
        frame_height=100,
    )

    assert tuple(pose.landmarks) == (POSE_LANDMARK_NAMES[0],)
    assert pose.point("nose").pixel_xy(200, 100) == pytest.approx((50, 50))
    assert pose.point("nose").visibility == pytest.approx(0.8)
    assert pose.point("nose").presence == pytest.approx(0.9)


def test_missing_pose_produces_an_aligned_empty_frame() -> None:
    pose = pose_frame_from_result(
        SimpleNamespace(pose_landmarks=[]),
        frame_index=4,
        timestamp_ms=133,
        frame_width=200,
        frame_height=100,
    )
    assert pose.frame_index == 4
    assert pose.timestamp_ms == 133
    assert pose.landmarks == {}
