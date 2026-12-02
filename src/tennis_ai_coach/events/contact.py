"""זיהוי משוער של מגעי כדור–מחבט והשוואת האירועים לתיוגי אמת.

הקלט הוא זיהויי עצמים ומיקום הכדור בכל פריים; המרחקים בפיקסלים והזמנים
במספרי פריימים של סרטון המקור. קרבה בתמונה אינה הוכחה למגע פיזי.
"""

from __future__ import annotations

import math
from dataclasses import asdict, dataclass

from tennis_ai_coach.detection import FrameDetections


@dataclass(frozen=True)
class ContactConfig:
    """ספים לזיהוי מגע: מרחק, חלונות זמן, ביטחון הגלאי ושיטת קיבוץ.

    המבנה קפוא כדי שלא נשנה בטעות את תנאי הניסוי תוך כדי עיבוד.
    """

    # מרחק מרבי בין מרכז הכדור למרכז תיבת המחבט כדי לשקול מועמד למגע.
    distance_px: float = 120.0
    # חלון דיכוי כפילויות, והפער המרבי לשכן לפני/אחרי, ביחידות פריימים.
    grouping_frames: int = 25
    neighbor_gap_frames: int = 4
    minimum_confidence: float = 0.5
    suppression: str = "nms"

    def __post_init__(self) -> None:
        """דוחים תצורה לא הגיונית כבר ביצירת האובייקט, לפני הרצת הניסוי."""
        if not math.isfinite(self.distance_px) or self.distance_px <= 0:
            raise ValueError("distance_px must be finite and positive")
        if not 0 <= self.minimum_confidence <= 1:
            raise ValueError("minimum_confidence must be between 0 and 1")
        for value in (self.grouping_frames, self.neighbor_gap_frames):
            if type(value) is not int or value < 1:
                raise ValueError("Frame windows must be positive integers")
        if self.suppression not in ("legacy", "nms"):
            raise ValueError("suppression must be 'legacy' or 'nms'")


def detect_contacts(
    frames: tuple[FrameDetections, ...], tracks: list[dict],
    config: ContactConfig | None = None,
) -> dict:
    """מציאת מועמדי מגע לפי התקרבות והתרחקות של כדור ומחבט.

    ``frames`` מכיל זיהויי עצמים לכל פריים ו־``tracks`` את מיקומי הכדור.
    מוחזרים הספים, המועמדים, האירועים אחרי קיבוץ ומספר דגימות המרחק.
    נדרשות תצפיות קרובות לפני ואחרי באותו מקטע; חיזוי בלבד אינו מספיק.
    ציון המגע מתאר קרבה בלבד ואינו הסתברות מכוילת למגע אמיתי.
    """
    config = config or ContactConfig()
    if len(frames) != len(tracks):
        raise ValueError("Detections and tracks must have the same frame count")
    # בונים סדרת מרחקים רק מפריימים שבהם יש גם תצפית כדור וגם מחבט.
    samples = []
    for index, (frame, point) in enumerate(zip(frames, tracks)):
        if frame.frame_index != index or point["frame_index"] != index:
            raise ValueError("Inputs must be contiguous and zero-based")
        if not point["observed"] or point["x"] is None or point["y"] is None:
            continue
        x, y = float(point["x"]), float(point["y"])
        if not math.isfinite(x) or not math.isfinite(y):
            raise ValueError("Observed coordinates must be finite")
        rackets = [d for d in frame.detections
                   if d.label == "tennis_racket" and d.confidence >= config.minimum_confidence]
        if not rackets:
            continue
        # אם נמצאו כמה מחבטים, משתמשים בזה שמרכזו הקרוב ביותר לכדור.
        distance = min(math.hypot(x - d.x, y - d.y) for d in rackets)
        samples.append({"frame_index": index, "distance_px": distance,
                        "segment_id": point["segment_id"]})

    # מינימום מקומי מחייב שהמרחק קטן או שווה למרחק משני צדדיו.
    candidates = []
    for previous, current, following in zip(samples, samples[1:], samples[2:]):
        if not (previous["segment_id"] == current["segment_id"]
                == following["segment_id"]):
            continue
        if max(current["frame_index"] - previous["frame_index"],
               following["frame_index"] - current["frame_index"]) > config.neighbor_gap_frames:
            continue
        distance = current["distance_px"]
        if (distance <= config.distance_px and distance <= previous["distance_px"]
                and distance <= following["distance_px"]):
            # מרחק אפס נותן 1; מרחק בגבול הסף נותן 0.
            candidates.append({**current, "contact_score": 1 - distance / config.distance_px})

    events = []
    if config.suppression == "nms":
        # Suppress only direct neighbors of each selected peak so fast rallies
        # do not chain transitively across separate swings.
        # בוחרים קודם את המועמד בעל ציון הקרבה הגבוה ביותר בכל שכונה.
        selected: list[dict] = []
        for candidate in sorted(
            candidates,
            key=lambda item: (-item["contact_score"], item["frame_index"]),
        ):
            if all(
                abs(candidate["frame_index"] - kept["frame_index"]) > config.grouping_frames
                for kept in selected
            ):
                selected.append(candidate)
        for kept in sorted(selected, key=lambda item: item["frame_index"]):
            neighbors = [
                cand["frame_index"]
                for cand in candidates
                if abs(cand["frame_index"] - kept["frame_index"]) <= config.grouping_frames
            ]
            events.append({
                **kept,
                "group_start": min(neighbors),
                "group_end": max(neighbors),
                "group_size": len(neighbors),
            })
    else:
        # בשיטה ההיסטורית שרשרת של שכנים קרובים עשויה ליצור קבוצה ארוכה.
        groups: list[list[dict]] = []
        for candidate in candidates:
            if (groups and candidate["frame_index"] - groups[-1][-1]["frame_index"]
                    <= config.grouping_frames):
                groups[-1].append(candidate)
            else:
                groups.append([candidate])
        for group in groups:
            best = max(group, key=lambda c: c["contact_score"])
            events.append({**best, "group_start": group[0]["frame_index"],
                           "group_end": group[-1]["frame_index"], "group_size": len(group)})
    return {"settings": asdict(config), "candidates": candidates, "events": events,
            "racket_ball_samples": len(samples), "positions": "observed_only"}


def match_events(predicted: list[int], actual: list[int], tolerance: int) -> dict:
    """מתאימים תחזיות לתיוגי אמת לפי מרחק פריימים ומחשבים מדדי אירועים.

    כל תחזית וכל תיוג משתתפים לכל היותר בזוג אחד. תכנות דינמי ממקסם
    תחילה את מספר ההתאמות ואז ממזער את סכום שגיאות התזמון. כאשר אין
    מכנה למדד, מוחזר None במקום להציג אפס מטעה.
    """
    if type(tolerance) is not int or tolerance < 0:
        raise ValueError("tolerance must be a non-negative integer")
    if any(type(f) is not int or f < 0 for f in predicted + actual):
        raise ValueError("Event frames must be non-negative integers")
    if len(set(predicted)) != len(predicted) or len(set(actual)) != len(actual):
        raise ValueError("Duplicate event frames are not supported")
    predicted, actual = sorted(predicted), sorted(actual)
    # כל תא מכיל את ההתאמה הטובה ביותר לקידומות של התחזיות ושל האמת.
    table = [[[] for _ in range(len(actual) + 1)] for _ in range(len(predicted) + 1)]

    def rank(pairs: list[tuple[int, int]]) -> tuple[int, int]:
        """Prefer more matches and then a smaller total frame error."""
        return len(pairs), -sum(abs(p - a) for p, a in pairs)

    for i, pred in enumerate(predicted, 1):
        for j, truth in enumerate(actual, 1):
            # אפשר לדלג על תחזית או אמת; אם הן בטולרנס אפשר גם לזווג אותן.
            choices = [table[i - 1][j], table[i][j - 1]]
            if abs(pred - truth) <= tolerance:
                choices.append(table[i - 1][j - 1] + [(pred, truth)])
            table[i][j] = max(choices, key=rank)
    pairs = table[-1][-1]
    tp, fp, fn = len(pairs), len(predicted) - len(pairs), len(actual) - len(pairs)
    return {"tolerance_frames": tolerance, "tp": tp, "fp": fp, "fn": fn,
            "precision": tp / len(predicted) if predicted else None,
            "recall": tp / len(actual) if actual else None,
            "f1": 2 * tp / (2 * tp + fp + fn) if 2 * tp + fp + fn else None,
            "matches": [{"prediction": p, "reference": a, "error_frames": p - a}
                        for p, a in pairs],
            "unmatched_predictions": [p for p in predicted if p not in {v[0] for v in pairs}],
            "unmatched_references": [a for a in actual if a not in {v[1] for v in pairs}]}
