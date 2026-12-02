"""מעקב ניסויי אחר כדור באמצעות קלמן ותנועה במהירות קבועה.

מיקום נמדד בפיקסלים ומהירות בפיקסלים לפריים. המעקב מבחין בין זיהוי
שנמדד בפועל לבין מיקום שנחזה בלבד; זמינות מיקום אינה הוכחת דיוק.
"""

from __future__ import annotations

import math
from dataclasses import dataclass

import numpy as np

from tennis_ai_coach.detection import Detection, FrameDetections


@dataclass(frozen=True)
class TrackerConfig:
    """ספי שיוך, אורך פער מותר ורעשי המודל והמדידה של מסנן קלמן."""

    minimum_confidence: float = 0.5
    gate_pixels: float = 180.0
    max_missing: int = 8
    process_variance: float = 0.01
    measurement_variance: float = 0.5
    recovery_enabled: bool = False

    def __post_init__(self) -> None:
        """Validate tracking thresholds and noise parameters."""
        if not 0 <= self.minimum_confidence <= 1:
            raise ValueError("minimum_confidence must be between 0 and 1")
        if self.max_missing < 0 or not isinstance(self.max_missing, int):
            raise ValueError("max_missing must be a non-negative integer")
        for value in (self.gate_pixels, self.process_variance, self.measurement_variance):
            if not math.isfinite(value) or value <= 0:
                raise ValueError("Gate and variances must be finite and positive")


class BallTracker:
    """עוקב אחרי הכדור ומשייך מדידה קרובה לתחזית אם היא בתוך שער המרחק.

    כל מסלול רציף מקבל מזהה מקטע; אתחול מחדש פותח מקטע חדש ואינו מוכיח
    רציפות. בפער ארוך המסנן מתאפס במקום להמשיך לנחש ללא הגבלה.
    """

    def __init__(self, config: TrackerConfig | None = None) -> None:
        """Initialize tracking state and the motion and observation matrices."""
        self.config = config or TrackerConfig()
        # וקטור המצב הוא [x, y, vx, vy]; בהתחלה אין מסלול פעיל.
        self.state: np.ndarray | None = None
        self.covariance = np.eye(4)
        self.transition = np.eye(4)
        # בפריים הבא x ו־y מתקדמים לפי המהירויות, בהנחת הפרש של פריים אחד.
        self.transition[0, 2] = self.transition[1, 3] = 1.0
        self.observation = np.eye(2, 4)
        self.missing = 0
        self.segment_id = 0
        self.next_frame = 0
        self.recovery_candidate: tuple[int, Detection] | None = None

    def _recover(self, candidates: list[Detection], frame_index: int) -> Detection | None:
        """אתחול ממדידות חזקות בשני פריימים רצופים, בלי לסמוך על תחזית ישנה."""
        previous = self.recovery_candidate
        if previous is not None and previous[0] == frame_index - 1:
            old = previous[1]
            consistent = [d for d in candidates
                          if math.hypot(d.x - old.x, d.y - old.y) <= self.config.gate_pixels]
            if consistent:
                selected = min(consistent, key=lambda d: math.hypot(d.x - old.x, d.y - old.y))
                self.state = np.array([selected.x, selected.y,
                                       selected.x - old.x, selected.y - old.y])
                self.covariance = np.eye(4)
                self.missing = 0
                self.segment_id += 1
                self.recovery_candidate = None
                return selected
        strongest = max(candidates, key=lambda d: d.confidence, default=None)
        self.recovery_candidate = (frame_index, strongest) if strongest else None
        return None

    def update(self, frame: FrameDetections) -> dict:
        """עדכון מסלול לפריים הבא והחזרת מדידה גולמית, מצב וסטטוס המעקב."""
        if frame.frame_index != self.next_frame:
            raise ValueError("Tracker requires contiguous, zero-based frame indices")
        self.next_frame += 1

        def inside(x: float, y: float) -> bool:
            return frame.frame_width is None or (
                0 <= x < frame.frame_width and 0 <= y < frame.frame_height
            )

        # משאירים רק כדורים שעברו את סף הביטחון ונמצאים בתחום התמונה.
        candidates = [
            d for d in frame.detections
            if d.label == "tennis_ball" and d.confidence >= self.config.minimum_confidence
            and inside(d.x, d.y)
        ]
        # הזיהוי הגולמי בעל הביטחון הגבוה אינו בהכרח זה שהמסנן ישייך.
        raw = max(candidates, key=lambda d: d.confidence, default=None)
        record = {
            "frame_index": frame.frame_index,
            "raw_x": raw.x if raw else None,
            "raw_y": raw.y if raw else None,
            "raw_confidence": raw.confidence if raw else None,
            "candidate_count": len(candidates),
            "x": None, "y": None, "observed": False,
            "observation_x": None, "observation_y": None,
            "confidence": None, "segment_id": None, "missing_frames": 0,
            "status": "inactive",
        }
        selected = None
        if self.state is not None:
            # שלב החיזוי: מקדמים את המיקום ומגדילים אי־ודאות בעזרת רעש התהליך.
            self.state = self.transition @ self.state
            self.covariance = (
                self.transition @ self.covariance @ self.transition.T
                + self.config.process_variance * np.eye(4)
            )
            selected = min(
                candidates,
                key=lambda d: math.hypot(d.x - self.state[0], d.y - self.state[1]),
                default=None,
            )
            # שער המרחק מונע שיוך מדידה רחוקה מדי לתחזית הקיימת.
            if selected and math.hypot(
                selected.x - self.state[0], selected.y - self.state[1]
            ) > self.config.gate_pixels:
                selected = None
            if selected:
                self.recovery_candidate = None
                # שלב התיקון: רווח קלמן משקלל את אי־ודאות התחזית והמדידה.
                innovation_cov = (
                    self.observation @ self.covariance @ self.observation.T
                    + self.config.measurement_variance * np.eye(2)
                )
                gain = np.linalg.solve(
                    innovation_cov, self.observation @ self.covariance
                ).T
                self.state += gain @ (
                    np.array([selected.x, selected.y]) - self.observation @ self.state
                )
                residual = np.eye(4) - gain @ self.observation
                self.covariance = (
                    residual @ self.covariance @ residual.T
                    + self.config.measurement_variance * gain @ gain.T
                )
                self.missing = 0
                record["status"] = "observed"
            else:
                self.missing += 1
                if self.config.recovery_enabled:
                    selected = self._recover(candidates, frame.frame_index)
                if selected:
                    record["status"] = "recovered"
                # פער ארוך מדי או יציאה מהתמונה מסיימים את המקטע.
                elif self.missing > self.config.max_missing or not inside(*self.state[:2]):
                    record["status"] = "reset"
                    record["missing_frames"] = self.missing
                    self.state = None
                    self.recovery_candidate = None
                    return record
                else:
                    record["status"] = "predicted"
        elif raw:
            # מסלול חדש מתחיל במיקום המדוד, בלי מידע קודם על מהירותו.
            self.recovery_candidate = None
            selected = raw
            self.state = np.array([raw.x, raw.y, 0.0, 0.0])
            self.covariance = np.diag([1.0, 1.0, 100.0, 100.0])
            self.missing = 0
            self.segment_id += 1
            record["status"] = "initialized"

        if self.state is not None:
            record.update(
                x=float(self.state[0]), y=float(self.state[1]),
                observed=selected is not None,
                observation_x=selected.x if selected else None,
                observation_y=selected.y if selected else None,
                confidence=selected.confidence if selected else None,
                segment_id=self.segment_id, missing_frames=self.missing,
            )
        return record
