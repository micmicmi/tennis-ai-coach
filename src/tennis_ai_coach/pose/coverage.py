# מטרת הקובץ: חישוב זמינות Pose ביחס לזיהוי השחקנית, לא דיוק נקודות הגוף.
"""Frame-aligned Pose availability conditioned on detector output."""

from __future__ import annotations

import csv
from collections.abc import Sequence
from dataclasses import dataclass
from pathlib import Path

from tennis_ai_coach.detection import FrameDetections


@dataclass(frozen=True, slots=True)
class PoseAvailability:
    """Whether MediaPipe emitted a pose for one source frame."""

    frame_index: int
    pose_detected: bool


def _parse_bool(value: str, row_number: int) -> bool:
    """Parse an explicit boolean value and identify invalid CSV rows."""
    normalized = value.strip().lower()
    if normalized == "true":
        return True
    if normalized == "false":
        return False
    raise ValueError(f"Invalid pose_detected value at CSV row {row_number}: {value!r}")


def load_pose_availability(metrics_csv: Path) -> tuple[PoseAvailability, ...]:
    """Read the aligned availability columns from a Pose run's metrics CSV."""
    records: list[PoseAvailability] = []
    with metrics_csv.open("r", encoding="utf-8-sig", newline="") as handle:
        reader = csv.DictReader(handle)
        required = {"frame_index", "pose_detected"}
        missing = required.difference(reader.fieldnames or [])
        if missing:
            raise ValueError(f"Missing Pose metrics columns: {sorted(missing)}")
        for expected_index, row in enumerate(reader):
            row_number = expected_index + 2
            try:
                frame_index = int(row["frame_index"])
            except (TypeError, ValueError) as exc:
                raise ValueError(f"Invalid frame_index at CSV row {row_number}") from exc
            if frame_index != expected_index:
                raise ValueError(
                    "Pose metrics must be contiguous and zero-based: "
                    f"expected {expected_index}, got {frame_index}"
                )
            records.append(
                PoseAvailability(
                    frame_index=frame_index,
                    pose_detected=_parse_bool(row["pose_detected"], row_number),
                )
            )
    return tuple(records)


def _ratio(numerator: int, denominator: int) -> float | None:
    """Return a rounded ratio, or None when the denominator is zero."""
    return round(numerator / denominator, 6) if denominator else None


def player_conditioned_coverage(
    pose_frames: Sequence[PoseAvailability],
    detection_frames: Sequence[FrameDetections],
    *,
    player_class: str = "player",
    minimum_player_confidence: float | None = None,
) -> dict:
    """Summarize Pose availability where the detector reports a player.

    This is cross-model coverage, not landmark accuracy and not player-presence
    ground truth. A detector miss therefore cannot establish player absence.
    """
    if len(pose_frames) != len(detection_frames):
        raise ValueError(
            "Pose and detection frame counts must match exactly: "
            f"{len(pose_frames)} vs {len(detection_frames)}"
        )

    player_detected = 0
    pose_detected = 0
    both_detected = 0
    pose_only = 0
    for expected_index, (pose, detections) in enumerate(zip(pose_frames, detection_frames)):
        if pose.frame_index != expected_index or detections.frame_index != expected_index:
            raise ValueError(f"Frame alignment breaks at index {expected_index}")
        has_player = detections.has_class(
            player_class,
            minimum_confidence=minimum_player_confidence,
        )
        player_detected += int(has_player)
        pose_detected += int(pose.pose_detected)
        both_detected += int(has_player and pose.pose_detected)
        pose_only += int(not has_player and pose.pose_detected)

    frame_count = len(pose_frames)
    # Partition frames by the two models before calculating conditional coverage.
    pose_missing_with_player = player_detected - both_detected
    neither_detected = frame_count - both_detected - pose_missing_with_player - pose_only
    return {
        "schema_version": 1,
        "processed_frames": frame_count,
        "player_class": player_class,
        "minimum_player_confidence": minimum_player_confidence,
        "player_detected_frames": player_detected,
        "pose_detected_frames": pose_detected,
        "pose_detected_when_player_detected_frames": both_detected,
        "pose_missing_when_player_detected_frames": pose_missing_with_player,
        "pose_detected_without_player_detection_frames": pose_only,
        "neither_detected_frames": neither_detected,
        "player_detection_frame_coverage": _ratio(player_detected, frame_count),
        "pose_frame_coverage": _ratio(pose_detected, frame_count),
        "pose_coverage_when_player_detected": _ratio(both_detected, player_detected),
        "scope": "cross_model_availability_not_ground_truth_accuracy",
        "interpretation_note": (
            "Player eligibility is inferred from detector output, not ground truth; "
            "detector misses do not prove that the player is absent."
        ),
    }
