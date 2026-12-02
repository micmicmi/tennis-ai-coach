"""מבני נתונים משותפים לחיזוי תנוחת הגוף, לחישוב גאומטרי ולהצגה."""

from __future__ import annotations

from dataclasses import dataclass, field


@dataclass(frozen=True, slots=True)
class Landmark:
    """נקודת גוף אחת: מיקום מנורמל ומדדי נראות ונוכחות של המודל."""

    x: float
    y: float
    z: float
    visibility: float
    presence: float | None = None

    def pixel_xy(self, frame_width: int, frame_height: int) -> tuple[float, float]:
        """המרת x ו־y מנורמלים לפיקסלים לפי רוחב וגובה פריים המקור."""
        return self.x * frame_width, self.y * frame_height


@dataclass(frozen=True, slots=True)
class PoseFrame:
    """נקודות גוף לפריים יחיד, עם זמן במילישניות ומידות פריים המקור."""

    frame_index: int
    timestamp_ms: int
    frame_width: int
    frame_height: int
    landmarks: dict[str, Landmark] = field(default_factory=dict)

    def point(self, name: str) -> Landmark | None:
        """החזרת נקודה לפי שמה, או None אם המודל לא סיפק אותה."""
        return self.landmarks.get(name)
