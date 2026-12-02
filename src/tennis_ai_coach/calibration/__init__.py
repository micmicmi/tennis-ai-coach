# מטרת הקובץ: ייצוא כלי הכיול והמרחק המותרים לשימוש בשאר החבילות.
"""Wall calibration, session distance metadata, and coordinate transformations."""

from .wall_homography import (
    MAX_PLAYER_WALL_DISTANCE_M,
    MIN_PLAYER_WALL_DISTANCE_M,
    WallHomography,
    validate_player_wall_distance,
)

__all__ = [
    "MAX_PLAYER_WALL_DISTANCE_M",
    "MIN_PLAYER_WALL_DISTANCE_M",
    "WallHomography",
    "validate_player_wall_distance",
]

