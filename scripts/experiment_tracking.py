"""One-factor-at-a-time Kalman ablation on a frozen, labeled training sample."""

from __future__ import annotations

import argparse
import csv
import json
import sys
from dataclasses import asdict, replace
from datetime import UTC, datetime
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT))
sys.path.insert(0, str(ROOT / "src"))

from scripts.run_pose import atomic_json, file_sha256, resolve_session
from tennis_ai_coach.detection import load_roboflow_frames
from tennis_ai_coach.tracking.evaluation import evaluate_centers
from tennis_ai_coach.tracking.kalman import BallTracker, TrackerConfig


def configurations(baseline: TrackerConfig) -> dict[str, TrackerConfig]:
    return {
        "baseline": baseline,
        "gate360": replace(baseline, gate_pixels=360),
        "gate720": replace(baseline, gate_pixels=720),
        "process1": replace(baseline, process_variance=1),
        "process100": replace(baseline, process_variance=100),
        "missing0": replace(baseline, max_missing=0),
        "missing2": replace(baseline, max_missing=2),
    }


def run(labels_path: Path, output: Path, *, follow_up: bool = False,
        recovery: bool = False) -> None:
    if follow_up and recovery:
        raise ValueError("Recovery comparison must use the original baseline settings")
    labels = json.loads(labels_path.read_text(encoding="utf-8"))
    baseline_dir = Path(labels["tracking_run"])
    baseline_manifest_path = baseline_dir / "manifest.json"
    baseline_manifest = json.loads(baseline_manifest_path.read_text(encoding="utf-8"))
    row, video = resolve_session(labels["session_id"])
    if row["split"] != "train" or labels["split"] != "train":
        raise ValueError("Parameter experiments are restricted to train sessions")
    if file_sha256(video) != labels["video_sha256"]:
        raise ValueError("Labeled source video hash mismatch")
    if file_sha256(baseline_dir / "tracks.csv") != labels["tracks_sha256"]:
        raise ValueError("Original tracking run no longer matches labels")
    source = Path(baseline_manifest["detections"])
    if file_sha256(source) != baseline_manifest["detections_sha256"]:
        raise ValueError("Original detector output hash mismatch")
    if output.exists() and any(output.iterdir()):
        raise FileExistsError("Experiment output must be empty")
    variants = configurations(TrackerConfig(**baseline_manifest["settings"]))
    if follow_up:
        baseline = variants["baseline"]
        variants = {
            "baseline": baseline,
            "conservative_followup": replace(
                baseline, process_variance=100, gate_pixels=360, max_missing=0,
            ),
        }
    if recovery:
        baseline = variants["baseline"]
        variants = {"baseline": baseline, "recovery": replace(baseline, recovery_enabled=True)}
    frozen = labels.get("frozen_comparison")
    if frozen is not None and {name: asdict(config) for name, config in variants.items()} != frozen:
        raise ValueError("Fresh sample requires its frozen comparison; use --recovery")
    plan = {
        "schema_version": 1, "status": "planned", "session_id": labels["session_id"],
        "split": "train", "design": (
            "recovery_only_ablation" if recovery else
            "exploratory_combination_after_ablation_v1" if follow_up else "one_factor_at_a_time"
        ),
        "created_at": datetime.now(UTC).isoformat(),
        "labels_sha256": file_sha256(labels_path),
        "baseline_manifest_sha256": file_sha256(baseline_manifest_path),
        "detections_sha256": file_sha256(source),
        "variants": {name: asdict(config) for name, config in variants.items()},
        "review_status": labels["review_status"],
        "sample_scope": labels.get("scope", "original_training_annotations"),
        "scope": "train_exploration_no_automatic_promotion",
        "comparison": "report_position_error_and_missing_counts_separately_per_stratum",
    }
    atomic_json(output / "manifest.json", plan)
    width, height = labels["frame_width"], labels["frame_height"]
    frames = tuple(replace(frame, frame_width=width, frame_height=height)
                   for frame in load_roboflow_frames(source))
    results = {}
    records_by_variant = {}
    for name, config in variants.items():
        tracker = BallTracker(config)
        records = [tracker.update(frame) for frame in frames]
        records_by_variant[name] = records
        result = evaluate_centers(labels["labels"], records, width, height)
        result["full_video"] = {
            "frames": len(records), "segments": tracker.segment_id,
            "observed": sum(r["observed"] for r in records),
            "predicted": sum(r["status"] == "predicted" for r in records),
            "available": sum(r["x"] is not None for r in records),
            "recovered": sum(r["status"] == "recovered" for r in records),
        }
        with (output / f"{name}.csv").open("w", encoding="utf-8", newline="") as handle:
            writer = csv.DictWriter(handle, fieldnames=list(records[0]))
            writer.writeheader()
            writer.writerows(records)
        atomic_json(output / f"{name}.metrics.json", result)
        results[name] = result
        print(name, {stratum: {
            "error_px": round(value["kalman"]["mean_error_px"], 2)
            if value["kalman"]["mean_error_px"] is not None else None,
            "available_visible": value["kalman"]["count"],
            "visible": value["visible_frames"],
            "present_on_absent": value["kalman_present_on_absent"],
        } for stratum, value in result["strata"].items()}, flush=True)
    atomic_json(output / "results.json", results)
    if recovery:
        common_labels = [label for label in labels["labels"]
                         if label["status"] == "visible" and all(
                             records_by_variant[name][label["frame_index"]]["x"] is not None
                             for name in variants
                         )]
        atomic_json(output / "common_frame_comparison.json", {
            name: evaluate_centers(common_labels, records_by_variant[name], width, height)
            for name in variants
        })
    plan["status"] = "completed"
    atomic_json(output / "manifest.json", plan)


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--labels", type=Path, required=True)
    parser.add_argument("--output", type=Path, required=True)
    parser.add_argument("--follow-up", action="store_true")
    parser.add_argument("--recovery", action="store_true")
    args = parser.parse_args()
    run(args.labels, args.output, follow_up=args.follow_up, recovery=args.recovery)
