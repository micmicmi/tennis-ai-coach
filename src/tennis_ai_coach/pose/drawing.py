# מטרת הקובץ: ציור נקודות וקשרי תנוחת גוף על גבי תמונה.
"""Minimal OpenCV overlay for visual review of pose observations."""

from __future__ import annotations

import math
from typing import Any

from .geometry import MIN_VISIBILITY
from .models import PoseFrame

POSE_CONNECTIONS = (
    ("left_shoulder", "right_shoulder"),
    ("left_shoulder", "left_elbow"),
    ("left_elbow", "left_wrist"),
    ("right_shoulder", "right_elbow"),
    ("right_elbow", "right_wrist"),
    ("left_shoulder", "left_hip"),
    ("right_shoulder", "right_hip"),
    ("left_hip", "right_hip"),
    ("left_hip", "left_knee"),
    ("left_knee", "left_ankle"),
    ("right_hip", "right_knee"),
    ("right_knee", "right_ankle"),
)

FACE_LANDMARKS = frozenset(
    {
        "nose",
        "left_eye_inner",
        "left_eye",
        "left_eye_outer",
        "right_eye_inner",
        "right_eye",
        "right_eye_outer",
        "left_ear",
        "right_ear",
        "mouth_left",
        "mouth_right",
    }
)


def draw_pose(
    frame_bgr: Any,
    pose: PoseFrame,
    *,
    min_visibility: float = MIN_VISIBILITY,
) -> Any:
    """Draw only finite body landmarks that meet the review visibility threshold."""
    import cv2

    def visible_point(name: str) -> tuple[int, int] | None:
        landmark = pose.point(name)
        if landmark is None or landmark.visibility < min_visibility:
            return None
        values = (landmark.x, landmark.y, landmark.visibility)
        if not all(math.isfinite(value) for value in values):
            return None
        x, y = landmark.pixel_xy(pose.frame_width, pose.frame_height)
        return round(x), round(y)

    output = frame_bgr.copy()
    for start_name, end_name in POSE_CONNECTIONS:
        start, end = visible_point(start_name), visible_point(end_name)
        if start is not None and end is not None:
            cv2.line(output, start, end, (52, 211, 153), 3, cv2.LINE_AA)
    for name in pose.landmarks:
        if name in FACE_LANDMARKS:
            continue
        point = visible_point(name)
        if point is not None:
            cv2.circle(output, point, 4, (255, 255, 255), -1, cv2.LINE_AA)
    return output
