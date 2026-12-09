# מטרת הקובץ: ייצוא כלי בנייה ורינדור של נתוני תצוגה ודוח.
"""Synchronized dashboard video overlay helpers."""

from .overlay import dashboard_events, render_annotated_frame, render_dashboard_frame
from .overlay_data import (
    POSE_CONNECTION_INDICES,
    build_overlay_payload,
    encode_pose_joints,
    poses_from_overlay_payload,
)

__all__ = [
    "POSE_CONNECTION_INDICES",
    "build_overlay_payload",
    "dashboard_events",
    "encode_pose_joints",
    "poses_from_overlay_payload",
    "render_annotated_frame",
    "render_dashboard_frame",
]
