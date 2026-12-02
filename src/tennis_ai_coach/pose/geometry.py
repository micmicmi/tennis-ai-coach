"""חישוב מדדי גוף דו־ממדיים מנקודות Pose, תוך הימנעות מנתונים לא אמינים."""

from __future__ import annotations

import math
from collections.abc import Sequence

from .models import Landmark, PoseFrame

MIN_VISIBILITY = 0.65
POSE_METRIC_NAMES = (
    "left_knee_angle_deg",
    "right_knee_angle_deg",
    "left_elbow_angle_deg",
    "right_elbow_angle_deg",
    "shoulder_line_angle_deg",
    "hip_line_angle_deg",
)
Point = Sequence[float]


def angle_degrees(a: Point | None, b: Point | None, c: Point | None) -> float | None:
    """הזווית הקטנה ABC במעלות, כאשר B היא הקודקוד; None אם אין גאומטריה תקינה."""
    if a is None or b is None or c is None:
        return None
    values = (*a[:2], *b[:2], *c[:2])
    if not all(math.isfinite(value) for value in values):
        return None
    # שני הווקטורים יוצאים מהקודקוד B לעבר A ו־C בהתאמה.
    ba = (a[0] - b[0], a[1] - b[1])
    bc = (c[0] - b[0], c[1] - b[1])
    denominator = math.hypot(*ba) * math.hypot(*bc)
    if denominator < 1e-8:
        return None
    # מכפלה סקלרית חלקי אורכי הווקטורים נותנת את קוסינוס הזווית.
    cosine = (ba[0] * bc[0] + ba[1] * bc[1]) / denominator
    return math.degrees(math.acos(max(-1.0, min(1.0, cosine))))


def line_angle_degrees(a: Point | None, b: Point | None) -> float | None:
    """כיוון הקו מ־a ל־b במעלות במישור התמונה; None לנקודות חסרות או זהות."""
    if a is None or b is None:
        return None
    values = (*a[:2], *b[:2])
    if not all(math.isfinite(value) for value in values):
        return None
    if math.isclose(a[0], b[0], abs_tol=1e-8) and math.isclose(a[1], b[1], abs_tol=1e-8):
        return None
    return math.degrees(math.atan2(b[1] - a[1], b[0] - a[0]))


def pose_metrics(
    pose: PoseFrame,
    *,
    min_visibility: float = MIN_VISIBILITY,
) -> dict[str, float | None]:
    """חישוב שש זוויות בתמונה, עם None למדד שחסרה לו נקודה אמינה.

    הנראות היא ציון של מודל Pose, לא הוכחה לדיוק גאומטרי או ביומכני.
    """

    def visible_pixel(name: str) -> tuple[float, float] | None:
        """נקודת גוף בפיקסלים רק אם היא קיימת, סופית ועוברת את סף הנראות."""
        landmark: Landmark | None = pose.point(name)
        if landmark is None:
            return None
        values = (landmark.x, landmark.y, landmark.z, landmark.visibility)
        if not all(math.isfinite(value) for value in values):
            return None
        if landmark.visibility < min_visibility:
            return None
        return landmark.pixel_xy(pose.frame_width, pose.frame_height)

    return {
        "left_knee_angle_deg": angle_degrees(
            visible_pixel("left_hip"),
            visible_pixel("left_knee"),
            visible_pixel("left_ankle"),
        ),
        "right_knee_angle_deg": angle_degrees(
            visible_pixel("right_hip"),
            visible_pixel("right_knee"),
            visible_pixel("right_ankle"),
        ),
        "left_elbow_angle_deg": angle_degrees(
            visible_pixel("left_shoulder"),
            visible_pixel("left_elbow"),
            visible_pixel("left_wrist"),
        ),
        "right_elbow_angle_deg": angle_degrees(
            visible_pixel("right_shoulder"),
            visible_pixel("right_elbow"),
            visible_pixel("right_wrist"),
        ),
        "shoulder_line_angle_deg": line_angle_degrees(
            visible_pixel("left_shoulder"),
            visible_pixel("right_shoulder"),
        ),
        "hip_line_angle_deg": line_angle_degrees(
            visible_pixel("left_hip"),
            visible_pixel("right_hip"),
        ),
    }
