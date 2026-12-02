"""Frozen contact-candidate comparison on training data; never promotes defaults."""

from __future__ import annotations

import argparse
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
from tennis_ai_coach.events.contact import ContactConfig, detect_contacts, match_events
from tennis_ai_coach.tracking.kalman import BallTracker, TrackerConfig


def run(
    baseline_dir: Path,
    output: Path,
    *,
    annotations: Path | None = None,
    allow_validation: bool = False,
    allow_test: bool = False,
    suppression: str = "nms",
    ignore_non_certain: bool = False,
) -> dict:
    source_manifest = baseline_dir / "manifest.json"
    manifest = json.loads(source_manifest.read_text(encoding="utf-8"))
    session_id = manifest["session_id"]
    row, video = (
        resolve_session(session_id, allow_test=True)
        if allow_test
        else resolve_session(session_id)
    )
    allowed_splits = ["train"]
    if allow_validation:
        allowed_splits.append("validation")
    if allow_test:
        allowed_splits.append("test")
    if row["split"] not in allowed_splits or manifest["split"] != row["split"]:
        raise ValueError("Contact exploration is restricted to training sessions")
    if manifest["status"] != "completed":
        raise ValueError("Tracking baseline must be completed")
    source = Path(manifest["detections"])
    if not source.is_absolute():
        source = ROOT / source
    if (file_sha256(video) != manifest["video_sha256"]
            or file_sha256(source) != manifest["detections_sha256"]):
        raise ValueError("Baseline input hash mismatch")
    if annotations is not None:
        label_path = annotations
    elif row["split"] == "test":
        sealed_label = ROOT / "data/annotations/sealed_test" / f"{session_id}.annotations.v2.json"
        label_path = sealed_label if sealed_label.exists() else ROOT / f"data/annotations/{session_id}.annotations.v2.json"
    else:
        label_path = ROOT / f"data/annotations/{session_id}.annotations.v2.json"
    labels = json.loads(label_path.read_text(encoding="utf-8"))
    if (labels["session_id"] != session_id or labels["split"] != row["split"]
            or labels["video_sha256"] != manifest["video_sha256"]):
        raise ValueError("Annotations do not match the session video")
    if output.exists() and any(output.iterdir()):
        raise FileExistsError("Experiment output must be empty")
    config = ContactConfig(suppression=suppression)
    baseline = TrackerConfig(**manifest["settings"])
    variants = {"kalman": baseline, "recovery": replace(baseline, recovery_enabled=True)}
    references = [e["frame"] for e in labels["events"]
                  if e["event_type"] == "contact" and e["certainty"] == "certain"]
    if not ignore_non_certain and any(e["event_type"] == "contact" and e["certainty"] != "certain"
           for e in labels["events"]):
        raise ValueError("Uncertain contact labels need an explicit ignore policy")
    scope = (
        "test_frozen_one_shot_no_tuning"
        if row["split"] == "test"
        else (
            "validation_frozen_one_shot_no_tuning"
            if row["split"] == "validation"
            else "exploratory_draft_event_annotations_not_independent_validation"
        )
    )
    plan = {
        "schema_version": 1, "status": "planned", "session_id": session_id,
        "split": row["split"], "created_at": datetime.now(UTC).isoformat(),
        "scope": scope,
        "baseline_manifest_sha256": file_sha256(source_manifest),
        "detections_sha256": file_sha256(source), "video_sha256": file_sha256(video),
        "annotations_sha256": file_sha256(label_path), "annotations_status": labels["status"],
        "reviewed_by": labels["reviewed_by"], "contact_settings": asdict(config),
        "tracking_settings": {k: asdict(v) for k, v in variants.items()},
        "tolerances_frames": [1, 3, 5], "reference_frames": references,
        "position_policy": "observed_only_no_predicted_contacts",
        "non_certain_contact_policy": ("excluded_from_references_predictions_still_count" if ignore_non_certain else "reject"),
        "threshold_origin": "frozen_120px_25frames_with_4frame_neighbor_guard",
    }
    # Freeze settings and references before generating any event output.
    atomic_json(output / "manifest.json", plan)
    frames = tuple(replace(f, frame_width=manifest["frame_width"],
                           frame_height=manifest["frame_height"])
                   for f in load_roboflow_frames(source))
    if len(frames) != labels["total_frames"]:
        raise ValueError("Detector and annotation frame counts differ")
    records = {}
    for name, settings in variants.items():
        tracker = BallTracker(settings)
        records[name] = [tracker.update(frame) for frame in frames]
    records["raw"] = [{"frame_index": p["frame_index"], "x": p["raw_x"],
                       "y": p["raw_y"], "observed": p["raw_x"] is not None,
                       "segment_id": 0} for p in records["kalman"]]
    results = {}
    for name in ("raw", "kalman", "recovery"):
        result = detect_contacts(frames, records[name], config)
        result["evaluation"] = {str(t): match_events(
            [e["frame_index"] for e in result["events"]], references, t,
        ) for t in plan["tolerances_frames"]}
        atomic_json(output / f"{name}.json", result)
        results[name] = {"candidates": len(result["candidates"]),
                         "event_frames": [e["frame_index"] for e in result["events"]],
                         "evaluation": result["evaluation"]}
    atomic_json(output / "results.json", results)
    atomic_json(output / "manifest.json", {**plan, "status": "completed"})
    return results


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--baseline", type=Path, required=True)
    parser.add_argument("--output", type=Path, required=True)
    parser.add_argument("--annotations", type=Path)
    parser.add_argument("--allow-validation", action="store_true")
    parser.add_argument("--allow-test", action="store_true")
    parser.add_argument("--suppression", choices=("legacy", "nms"), default="nms")
    parser.add_argument("--ignore-non-certain", action="store_true")
    args = parser.parse_args()
    result = run(
        args.baseline,
        args.output,
        annotations=args.annotations,
        allow_validation=args.allow_validation,
        allow_test=args.allow_test,
        suppression=args.suppression,
        ignore_non_certain=args.ignore_non_certain,
    )
    print(json.dumps({k: {"candidates": v["candidates"], "frames": v["event_frames"],
                          "at_3_frames": v["evaluation"]["3"]}
                      for k, v in result.items()}, indent=2))
