"""Roboflow exports map to explicit, provider-independent frame records."""

from __future__ import annotations

import csv
import json
from pathlib import Path

import pytest

from tennis_ai_coach.detection import load_roboflow_frames


def write_export(path: Path, payloads: list[dict]) -> None:
    with path.open("w", encoding="utf-8", newline="") as handle:
        writer = csv.DictWriter(handle, fieldnames=["predictions", "inference_id"])
        writer.writeheader()
        for index, payload in enumerate(payloads):
            writer.writerow({"predictions": json.dumps(payload), "inference_id": str(index)})


def player(confidence: float = 0.8) -> dict:
    return {
        "class": "player",
        "confidence": confidence,
        "x": 50,
        "y": 60,
        "width": 20,
        "height": 40,
    }


def test_loads_empty_and_detected_frames_with_explicit_indices(tmp_path: Path) -> None:
    export = tmp_path / "predictions.csv"
    write_export(
        export,
        [
            {"image": {"width": 100, "height": 200}, "predictions": [player()]},
            {"image": {"width": 100, "height": 200}, "predictions": []},
        ],
    )

    frames = load_roboflow_frames(export)

    assert [frame.frame_index for frame in frames] == [0, 1]
    assert frames[0].has_class("player")
    assert not frames[1].has_class("player")
    assert frames[0].detections[0].confidence == pytest.approx(0.8)


def test_optional_confidence_filter_is_explicit(tmp_path: Path) -> None:
    export = tmp_path / "predictions.csv"
    write_export(
        export,
        [{"image": {"width": 100, "height": 200}, "predictions": [player(0.6)]}],
    )

    frame = load_roboflow_frames(export)[0]

    assert frame.has_class("player")
    assert not frame.has_class("player", minimum_confidence=0.7)
    with pytest.raises(ValueError, match="between 0 and 1"):
        frame.has_class("player", minimum_confidence=1.1)


def test_preserves_empty_frames_with_unknown_export_dimensions(tmp_path: Path) -> None:
    export = tmp_path / "predictions.csv"
    write_export(
        export,
        [{"image": {"width": None, "height": None}, "predictions": []}],
    )

    frame = load_roboflow_frames(export)[0]

    assert frame.frame_width is None
    assert frame.frame_height is None
    assert frame.detections == ()


def test_loads_current_batch_processing_jsonl(tmp_path: Path) -> None:
    export = tmp_path / "predictions.jsonl"
    payloads = [
        {"image": {"width": 100, "height": 200}, "predictions": [player()]},
        {"image": {"width": None, "height": None}, "predictions": []},
    ]
    export.write_text(
        "".join(
            json.dumps(
                {
                    "predictions": payload,
                    "inference_id": str(index),
                    "model_id": "detector/2",
                }
            )
            + "\n"
            for index, payload in enumerate(payloads)
        ),
        encoding="utf-8",
    )

    frames = load_roboflow_frames(export)

    assert len(frames) == 2
    assert frames[0].has_class("player")
    assert frames[1].frame_width is None


def test_rejects_missing_contract_fields(tmp_path: Path) -> None:
    export = tmp_path / "predictions.csv"
    write_export(export, [{"image": {"width": 100, "height": 200}, "predictions": {}}])

    with pytest.raises(TypeError, match="Predictions must be a list"):
        load_roboflow_frames(export)


def test_rejects_invalid_json(tmp_path: Path) -> None:
    export = tmp_path / "predictions.csv"
    export.write_text('predictions\n"not-json"\n', encoding="utf-8")

    with pytest.raises(ValueError, match="Invalid prediction JSON"):
        load_roboflow_frames(export)
