"""מבני נתונים אחידים לזיהוי עצמים, ללא תלות בספק המודל שמילא אותם."""

from __future__ import annotations

import math
from dataclasses import dataclass


@dataclass(frozen=True, slots=True)
class Detection:
    """זיהוי יחיד: שם מחלקה, ציון ביטחון, מרכז ומידות תיבה בפיקסלים."""

    label: str
    confidence: float
    x: float
    y: float
    width: float
    height: float

    def __post_init__(self) -> None:
        """מונעים שמירת תיבה לא תקינה או ערך שאינו מספר סופי."""
        if not self.label:
            raise ValueError("Detection label must not be empty")
        values = (self.confidence, self.x, self.y, self.width, self.height)
        if not all(math.isfinite(value) for value in values):
            raise ValueError("Detection values must be finite")
        if not 0.0 <= self.confidence <= 1.0:
            raise ValueError("Detection confidence must be between 0 and 1")
        if self.width <= 0.0 or self.height <= 0.0:
            raise ValueError("Detection dimensions must be positive")


@dataclass(frozen=True, slots=True)
class FrameDetections:
    """כל הזיהויים בפריים אחד, כולל פריימים שבהם לא נמצא אף עצם."""

    frame_index: int
    frame_width: int | None
    frame_height: int | None
    detections: tuple[Detection, ...] = ()

    def __post_init__(self) -> None:
        """בודקים אינדקס ומידות; רוחב וגובה חייבים להיות ידועים יחד או חסרים יחד."""
        if self.frame_index < 0:
            raise ValueError("frame_index must be non-negative")
        if (self.frame_width is None) != (self.frame_height is None):
            raise ValueError("Frame dimensions must both be known or both be unknown")
        if self.frame_width is not None and (
            self.frame_width <= 0 or self.frame_height is None or self.frame_height <= 0
        ):
            raise ValueError("Known frame dimensions must be positive")

    # Detection coordinates describe box centers in the source frame.
    def has_class(self, label: str, *, minimum_confidence: float | None = None) -> bool:
        """בדיקה אם בפריים מופיע זיהוי מהמחלקה המבוקשת.

        ללא סף מפורש נשארים עם הסף שכבר הוחל על פלט הגלאי, במקום להחיל
        סף שני באופן סמוי. מוחזר ערך בוליאני, לא מספר הזיהויים.
        """
        if minimum_confidence is not None and not 0.0 <= minimum_confidence <= 1.0:
            raise ValueError("minimum_confidence must be between 0 and 1")
        return any(
            detection.label == label
            and (minimum_confidence is None or detection.confidence >= minimum_confidence)
            for detection in self.detections
        )
