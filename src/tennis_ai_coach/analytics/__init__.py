# מטרת הקובץ: ייצוא כלי אנליטיקה ציבוריים של החבילה לשימוש בשאר המערכת.
"""Shot pairing, placement, speed estimates and stroke analytics."""

from .pairing import (
    PairingConfig,
    classify_stroke,
    classify_stroke_with_fallback,
    estimated_speed_kmh,
    flight_window_frames,
    heuristic_quality_score,
    match_pairs,
    pair_contacts_and_impacts,
)

__all__ = [
    "PairingConfig",
    "classify_stroke",
    "classify_stroke_with_fallback",
    "estimated_speed_kmh",
    "flight_window_frames",
    "heuristic_quality_score",
    "match_pairs",
    "pair_contacts_and_impacts",
]
