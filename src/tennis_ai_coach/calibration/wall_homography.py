"""כיול קיר באמצעות ארבע פינות ומעבר בין קואורדינטות תמונה לקיר יחסי.

ההומוגרפיה מתארת מישור קיר; היא אינה מודדת את עומק הכדור או מרחק השחקנית.
"""

from __future__ import annotations

import json
import math
from collections.abc import Sequence
from pathlib import Path

import cv2
import numpy as np

Point = Sequence[float]
MIN_PLAYER_WALL_DISTANCE_M = 2.0
MAX_PLAYER_WALL_DISTANCE_M = 6.0


def validate_player_wall_distance(value: float) -> float:
    """בודקים את המרחק הידני במטרים ומחזירים אותו מעוגל לשתי ספרות."""
    distance = float(value)
    if not math.isfinite(distance):
        raise ValueError("Player-to-wall distance must be a finite number")
    if not MIN_PLAYER_WALL_DISTANCE_M <= distance <= MAX_PLAYER_WALL_DISTANCE_M:
        raise ValueError(
            "Player-to-wall distance must be between "
            f"{MIN_PLAYER_WALL_DISTANCE_M:.1f} and {MAX_PLAYER_WALL_DISTANCE_M:.1f} meters"
        )
    return round(distance, 2)


class WallHomography:
    """ממפה את מרובע הקיר שבתמונה לריבוע יחסי שגבולותיו בין אפס לאחד."""

    def __init__(self, points: Sequence[Point], frame_size: tuple[int, int]) -> None:
        """Build forward and inverse perspective transforms from the four wall corners."""
        polygon = np.asarray(points, dtype=np.float32)
        if polygon.shape != (4, 2):
            raise ValueError("Wall calibration requires exactly four 2D points")
        self.points = polygon
        self.frame_size = (int(frame_size[0]), int(frame_size[1]))
        # סדר הפינות חשוב: שמאל־עליון, ימין־עליון, ימין־תחתון, שמאל־תחתון.
        destination = np.asarray([[0, 0], [1, 0], [1, 1], [0, 1]], dtype=np.float32)
        # מחשבים גם את ההמרה ההפוכה להצגה חזרה על תמונת המקור.
        self.matrix = cv2.getPerspectiveTransform(self.points, destination)
        self.inverse_matrix = cv2.getPerspectiveTransform(destination, self.points)

    @classmethod
    def from_payload(cls, payload: dict) -> WallHomography:
        """בניית כיול ממילון שמכיל פינות ומידות של פריים המקור."""
        return cls(
            payload["points"],
            (int(payload["frame_width"]), int(payload["frame_height"])),
        )

    @classmethod
    def from_json(cls, path: Path) -> WallHomography:
        """טעינת תיאור הכיול מקובץ JSON בקידוד UTF-8."""
        return cls.from_payload(json.loads(path.read_text(encoding="utf-8")))

    def validate_for_frame(self, width: int, height: int) -> None:
        """וידוא שמידות הפריים תואמות לכיול ושהפינות תקינות ונמצאות בתמונה."""
        width, height = int(width), int(height)
        if self.frame_size != (width, height):
            raise ValueError(
                f"Calibration is for {self.frame_size[0]}x{self.frame_size[1]}, "
                f"but the video is {width}x{height}"
            )
        xs, ys = self.points[:, 0], self.points[:, 1]
        if np.any(xs < 0) or np.any(xs >= width) or np.any(ys < 0) or np.any(ys >= height):
            raise ValueError("Wall calibration points fall outside the video frame")
        self.assess_points(self.points, width, height)

    @staticmethod
    def assess_points(points: Sequence[Point], width: int, height: int) -> dict:
        """בדיקת גאומטריה של הפינות; אינה מוכיחה דיוק כיול בעולם האמיתי."""
        polygon = np.asarray(points, dtype=np.float32)
        if polygon.shape != (4, 2):
            raise ValueError("Wall calibration requires exactly four points")
        # יוצרים וקטור לכל צלע ולצלע שאחריה, כולל חזרה מהפינה האחרונה לראשונה.
        edges = np.roll(polygon, -1, axis=0) - polygon
        next_edges = np.roll(edges, -1, axis=0)
        crosses = edges[:, 0] * next_edges[:, 1] - edges[:, 1] * next_edges[:, 0]
        if np.any(np.abs(crosses) < 1e-4) or not (
            np.all(crosses > 0) or np.all(crosses < 0)
        ):
            raise ValueError(
                "Choose one convex polygon in this order: top-left, top-right, "
                "bottom-right, bottom-left"
            )
        # נוסחת השרוך מחשבת את שטח המרובע בפיקסלים רבועים.
        area = abs(
            0.5
            * float(
                np.sum(
                    polygon[:, 0] * np.roll(polygon[:, 1], -1)
                    - polygon[:, 1] * np.roll(polygon[:, 0], -1)
                )
            )
        )
        # כיסוי קטן וצלעות קצרות הופכים את הכיול לרגיש יותר לשגיאת בחירת פינה.
        coverage = area / float(width * height)
        edge_lengths = np.linalg.norm(edges, axis=1)
        shortest_edge = float(edge_lengths.min())
        diagonal_a = float(np.linalg.norm(polygon[2] - polygon[0]))
        diagonal_b = float(np.linalg.norm(polygon[3] - polygon[1]))
        diagonal_ratio = max(diagonal_a, diagonal_b) / max(min(diagonal_a, diagonal_b), 1e-6)
        if coverage < 0.015 or shortest_edge < min(width, height) * 0.08:
            raise ValueError("The selected wall region is too small for stable placement")
        warnings: list[str] = []
        if coverage < 0.08:
            warnings.append("The calibrated wall occupies a small part of the frame")
        if diagonal_ratio > 4:
            warnings.append("The wall is viewed at a steep perspective")
        return {
            "geometry_check": "warning" if warnings else "passed",
            "coverage_ratio": round(coverage, 6),
            "shortest_edge_px": round(shortest_edge, 2),
            "diagonal_ratio": round(diagonal_ratio, 4),
            "warnings": warnings,
            "scope": "geometric_sanity_only",
        }

    def image_to_wall(self, point: Point) -> tuple[float, float]:
        """ממירים נקודה בפיקסלים לקואורדינטות יחסיות במישור הקיר."""
        source = np.asarray([[[point[0], point[1]]]], dtype=np.float32)
        transformed = cv2.perspectiveTransform(source, self.matrix)[0, 0]
        return float(transformed[0]), float(transformed[1])

    def wall_to_image(self, point: Point) -> tuple[float, float]:
        """ממירים נקודה יחסית במישור הקיר חזרה לפיקסלים בתמונה."""
        source = np.asarray([[[point[0], point[1]]]], dtype=np.float32)
        transformed = cv2.perspectiveTransform(source, self.inverse_matrix)[0, 0]
        return float(transformed[0]), float(transformed[1])

    def contains(self, point: Point) -> bool:
        """בודקים אם נקודת תמונה נמצאת בתוך מרובע הקיר או בדיוק על גבולו."""
        contour = self.points.reshape((-1, 1, 2))
        return cv2.pointPolygonTest(
            contour,
            (float(point[0]), float(point[1])),
            False,
        ) >= 0
