# מטרת הקובץ: המרת מדידות Pose לפורמטים שניתן לשמור ולטעון.
"""JSON-safe pose records with explicit frame and confidence provenance."""

from __future__ import annotations

import math

from .geometry import pose_metrics
from .models import PoseFrame


def _json_number(value: float | None) -> float | None:
    """Replace missing or non-finite numbers with None for JSON output."""
    if value is None or not math.isfinite(value):
        return None
    return value


def pose_record(pose: PoseFrame) -> dict:
    """Return the stable per-frame record written by the pose pipeline."""
    landmarks = {}
    for name, point in pose.landmarks.items():
        pixel_x, pixel_y = point.pixel_xy(pose.frame_width, pose.frame_height)
        landmarks[name] = {
            "x": _json_number(point.x),
            "y": _json_number(point.y),
            "z": _json_number(point.z),
            "visibility": _json_number(point.visibility),
            "presence": _json_number(point.presence),
            "pixel_x": _json_number(pixel_x),
            "pixel_y": _json_number(pixel_y),
        }
    return {
        "frame_index": pose.frame_index,
        "timestamp_ms": pose.timestamp_ms,
        "pose_detected": bool(landmarks),
        "frame_width": pose.frame_width,
        "frame_height": pose.frame_height,
        "landmarks": landmarks,
        "metrics": pose_metrics(pose),
    }
