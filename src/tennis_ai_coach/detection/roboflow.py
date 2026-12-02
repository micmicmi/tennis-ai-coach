# מטרת הקובץ: התאמת פלטי Roboflow לרשומות זיהוי מיושרות לפריימים.
"""Adapter for Roboflow Batch Processing CSV and JSONL structured results."""

from __future__ import annotations

import csv
import json
from pathlib import Path
from typing import Any

from .models import Detection, FrameDetections


def _number(payload: dict[str, Any], key: str, row_number: int) -> float:
    """Parse a numeric prediction field, identifying invalid rows."""
    try:
        return float(payload[key])
    except (KeyError, TypeError, ValueError) as exc:
        raise ValueError(f"Invalid '{key}' at CSV row {row_number}") from exc


def _detection(payload: Any, row_number: int) -> Detection:
    """Convert one provider prediction into a local detection."""
    if not isinstance(payload, dict):
        raise TypeError(f"Prediction must be an object at CSV row {row_number}")
    try:
        label = str(payload["class"])
    except KeyError as exc:
        raise ValueError(f"Missing 'class' at CSV row {row_number}") from exc
    return Detection(
        label=label,
        confidence=_number(payload, "confidence", row_number),
        x=_number(payload, "x", row_number),
        y=_number(payload, "y", row_number),
        width=_number(payload, "width", row_number),
        height=_number(payload, "height", row_number),
    )


def _dimension(image: dict[str, Any], key: str, row_number: int) -> int | None:
    """Parse an optional image dimension as an integer."""
    value = image.get(key)
    if value is None:
        return None
    try:
        return int(value)
    except (TypeError, ValueError) as exc:
        raise ValueError(f"Invalid image {key} at CSV row {row_number}") from exc


def _frame(payload: Any, frame_index: int, location: str) -> FrameDetections:
    """Convert one prediction payload into a frame record, including empty frames."""
    if not isinstance(payload, dict):
        raise TypeError(f"Prediction payload must be an object at {location}")
    image = payload.get("image")
    predictions = payload.get("predictions")
    if not isinstance(image, dict):
        raise TypeError(f"Missing image metadata at {location}")
    if not isinstance(predictions, list):
        raise TypeError(f"Predictions must be a list at {location}")
    frame_width = _dimension(image, "width", frame_index + 2)
    frame_height = _dimension(image, "height", frame_index + 2)
    return FrameDetections(
        frame_index=frame_index,
        frame_width=frame_width,
        frame_height=frame_height,
        detections=tuple(_detection(item, frame_index + 2) for item in predictions),
    )


def _load_csv(csv_path: Path) -> list[FrameDetections]:
    """Read frame-ordered CSV rows containing JSON predictions."""
    frames: list[FrameDetections] = []
    with csv_path.open("r", encoding="utf-8-sig", newline="") as handle:
        reader = csv.DictReader(handle)
        if "predictions" not in (reader.fieldnames or []):
            raise ValueError(f"Missing 'predictions' column in {csv_path}")
        # Keep empty prediction lists: row order defines the source frame index.
        for frame_index, row in enumerate(reader):
            row_number = frame_index + 2
            try:
                payload = json.loads(row["predictions"])
            except (TypeError, json.JSONDecodeError) as exc:
                raise ValueError(f"Invalid prediction JSON at CSV row {row_number}") from exc
            frames.append(_frame(payload, frame_index, f"CSV row {row_number}"))
    return frames


def _load_jsonl(jsonl_path: Path) -> list[FrameDetections]:
    """Read frame-ordered JSONL prediction records."""
    frames: list[FrameDetections] = []
    with jsonl_path.open("r", encoding="utf-8-sig") as handle:
        for frame_index, line in enumerate(handle):
            line_number = frame_index + 1
            try:
                record = json.loads(line)
            except json.JSONDecodeError as exc:
                raise ValueError(f"Invalid prediction JSON at JSONL line {line_number}") from exc
            if not isinstance(record, dict):
                raise TypeError(f"JSONL record must be an object at line {line_number}")
            frames.append(_frame(record.get("predictions"), frame_index, f"JSONL line {line_number}"))
    return frames


def load_roboflow_frames(source_path: Path) -> tuple[FrameDetections, ...]:
    """Load one explicitly indexed record per exported source-video frame."""
    suffix = source_path.suffix.lower()
    if suffix == ".csv":
        frames = _load_csv(source_path)
    elif suffix == ".jsonl":
        frames = _load_jsonl(source_path)
    else:
        raise ValueError(f"Unsupported Roboflow structured-results format: {source_path}")
    return tuple(frames)
