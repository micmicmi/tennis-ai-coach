"""תגיות אימון פשוטות המבוססות על זוויות גוף זמינות ועל סיווג סוג החבטה."""

from __future__ import annotations

from collections.abc import Mapping
from typing import Any


def technique_flags(metrics: Mapping[str, float | None], stroke_type: str) -> list[str]:
    """הפקת תגיות מהמדדים הזמינים בלבד, בלי להשלים מידע חסר בניחוש."""
    flags: list[str] = []
    knees = [
        value
        for value in (metrics.get("left_knee_angle_deg"), metrics.get("right_knee_angle_deg"))
        if isinstance(value, (int, float))
    ]
    # מספיק שמדידת אחת הברכיים קטנה מהסף כדי לסמן שנצפתה כפיפה בתמונה.
    if knees and min(knees) < 165.0:
        flags.append("knee_flexion_detected")
    if stroke_type in {"forehand", "backhand"}:
        flags.append(f"{stroke_type}_classified")
    return flags


def summarize_coaching_context(shots: list[dict[str, Any]]) -> dict[str, Any]:
    """ספירת כלל המגעים, המגעים עם Pose מדוד והמגעים ללא סיווג צד."""
    total = len(shots)
    measured_pose = sum(
        isinstance(s.get("pose_quality"), dict) and s["pose_quality"].get("source") == "measured"
        for s in shots
    )
    abstained_stroke = sum(s.get("stroke_type") == "unknown" for s in shots)
    return {
        "total_contacts": total,
        "measured_pose_contacts": measured_pose,
        "abstained_stroke_contacts": abstained_stroke,
    }
