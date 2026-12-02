"""The coverage CLI preserves provenance and the sealed-test policy."""

from __future__ import annotations

import csv
import json
from pathlib import Path

import pytest

from scripts.evaluate_pose_coverage import evaluate


def make_pose_run(path: Path, *, split: str = "train") -> None:
    path.mkdir()
    (path / "run_manifest.json").write_text(
        json.dumps(
            {
                "status": "completed",
                "split": split,
                "session_id": "session01" if split == "train" else "session05",
                "run_id": "fixture-run",
            }
        ),
        encoding="utf-8",
    )
    with (path / "metrics.csv").open("w", encoding="utf-8", newline="") as handle:
        writer = csv.DictWriter(handle, fieldnames=["frame_index", "pose_detected"])
        writer.writeheader()
        writer.writerow({"frame_index": 0, "pose_detected": True})


def make_detection_export(path: Path) -> None:
    payload = {
        "image": {"width": 100, "height": 200},
        "predictions": [
            {"class": "player", "confidence": 0.8, "x": 50, "y": 60, "width": 20, "height": 40}
        ],
    }
    with path.open("w", encoding="utf-8", newline="") as handle:
        writer = csv.DictWriter(handle, fieldnames=["predictions"])
        writer.writeheader()
        writer.writerow({"predictions": json.dumps(payload)})


def test_evaluate_writes_provenance_and_uses_export_threshold(tmp_path: Path) -> None:
    pose_run = tmp_path / "pose-run"
    detections = tmp_path / "detections.csv"
    make_pose_run(pose_run)
    make_detection_export(detections)

    output = evaluate(pose_run, detections)
    summary = json.loads(output.read_text(encoding="utf-8"))

    assert summary["session_id"] == "session01"
    assert summary["pose_coverage_when_player_detected"] == pytest.approx(1.0)
    assert summary["confidence_policy"] == "detector_export_threshold_only"
    assert len(summary["detections_sha256"]) == 64


def test_evaluate_keeps_final_test_sealed(tmp_path: Path) -> None:
    pose_run = tmp_path / "pose-run"
    detections = tmp_path / "detections.csv"
    make_pose_run(pose_run, split="test")
    make_detection_export(detections)

    with pytest.raises(ValueError, match="final test is sealed"):
        evaluate(pose_run, detections)
