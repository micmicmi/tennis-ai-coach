# מטרת הקובץ: ייצוא כלי בנייה ורינדור של נתוני תצוגה ודוח.
"""Synchronized dashboard video overlay helpers."""

from .overlay import dashboard_events, render_annotated_frame, render_dashboard_frame
from .overlay_data import build_overlay_payload, poses_from_overlay_payload

__all__ = [
    "build_overlay_payload",
    "dashboard_events",
    "poses_from_overlay_payload",
    "render_annotated_frame",
    "render_dashboard_frame",
]
