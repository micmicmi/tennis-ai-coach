"""Freeze and compare wall-direction rules on training data; no contact pairing."""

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
from tennis_ai_coach.calibration import WallHomography
from tennis_ai_coach.detection import load_roboflow_frames
from tennis_ai_coach.events.contact import match_events
from tennis_ai_coach.events.wall_impact import (
    WallImpulseConfig,
    WallTurnConfig,
    detect_wall_impulses,
    detect_wall_turns,
)
from tennis_ai_coach.tracking.kalman import BallTracker, TrackerConfig


def run(baseline: Path, contact_experiment: Path, output: Path, *,
        direction_rule: str = "vertical", comparison: Path | None = None,
        annotations: Path | None = None, allow_validation: bool = False,
        allow_test: bool = False) -> dict:
    impulse_mode = direction_rule == "impulse"
    config = WallImpulseConfig() if impulse_mode else WallTurnConfig(direction_rule=direction_rule)
    if direction_rule == "cosine" and comparison is None:
        raise ValueError("Cosine comparison requires a frozen vertical baseline")
    baseline_path = baseline / "manifest.json"
    source = json.loads(baseline_path.read_text(encoding="utf-8"))
    contact_path = contact_experiment / "manifest.json"
    contact = json.loads(contact_path.read_text(encoding="utf-8"))
    session_id = source["session_id"]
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
    if row["split"] not in allowed_splits or source["split"] != row["split"] or contact["split"] != row["split"]:
        raise ValueError("Wall exploration is restricted to training sessions")
    if source["status"] != "completed" or contact["status"] != "completed":
        raise ValueError("Source runs must be completed")
    if contact["session_id"] != session_id or contact["baseline_manifest_sha256"] != file_sha256(baseline_path):
        raise ValueError("Contact experiment and baseline differ")
    detector_path = Path(source["detections"])
    if not detector_path.is_absolute():
        detector_path = ROOT / detector_path
    if annotations is not None:
        label_path = annotations
    elif row["split"] == "test":
        sealed_label = ROOT / "data/annotations/sealed_test" / f"{session_id}.annotations.v2.json"
        label_path = sealed_label if sealed_label.exists() else ROOT / f"data/annotations/{session_id}.annotations.v2.json"
    else:
        label_path = ROOT / f"data/annotations/{session_id}.annotations.v2.json"
    if row["split"] == "test":
        sealed_cal = ROOT / "data/calibration/sealed_test" / f"{session_id}.wall.v1.json"
        calibration_path = sealed_cal if sealed_cal.exists() else ROOT / f"data/calibration/{session_id}.wall.v1.json"
    else:
        calibration_path = ROOT / f"data/calibration/{session_id}.wall.v1.json"
    hash_checks = [(video, "video_sha256"), (detector_path, "detections_sha256")]
    if annotations is None:
        hash_checks.append((label_path, "annotations_sha256"))
    for path, key in hash_checks:
        if file_sha256(path) != contact[key]:
            raise ValueError(f"Frozen input hash mismatch: {key}")
    labels = json.loads(label_path.read_text(encoding="utf-8"))
    calibration = json.loads(calibration_path.read_text(encoding="utf-8"))
    for payload in (labels, calibration):
        if (payload["session_id"] != session_id or payload["split"] != row["split"]
                or payload["video_sha256"] != source["video_sha256"]):
            raise ValueError("Labels/calibration do not belong to the session video")
    wall = WallHomography.from_payload(calibration)
    wall.validate_for_frame(source["frame_width"], source["frame_height"])
    non_certain = [
        e["frame"] for e in labels["events"]
        if e["event_type"] == "wall_impact" and e["certainty"] != "certain"
    ]
    if non_certain and not impulse_mode:
        raise ValueError("Uncertain wall labels need an explicit ignore policy")
    references = [
        e["frame"] for e in labels["events"]
        if e["event_type"] == "wall_impact" and e["certainty"] == "certain"
    ]
    if not references:
        raise ValueError("No wall reference events")
    if output.exists() and any(output.iterdir()):
        raise FileExistsError("Experiment output must be empty")
    previous = None
    if comparison is not None:
        previous = json.loads((comparison / "manifest.json").read_text(encoding="utf-8"))
        if (previous["status"] != "completed" or previous["split"] != row["split"]
                or previous["reference_frames"] != references
                or previous["tracking_settings"] != contact["tracking_settings"]):
            raise ValueError("Comparison baseline protocol differs")
        for key, value in (("video_sha256", file_sha256(video)),
                           ("detections_sha256", file_sha256(detector_path)),
                           ("annotations_sha256", file_sha256(label_path)),
                           ("calibration_sha256", file_sha256(calibration_path))):
            if previous[key] != value:
                raise ValueError("Comparison baseline input hash differs")
    if impulse_mode:
        variants = {
            method: {"method": method, "wall": asdict(config)}
            for method in ("raw", "kalman", "recovery")
        }
        threshold_origin = (
            "pre_registered_train_impulse_dvy_-4_v_0.85_med_min_side_45_speed_ratio_2.3"
        )
        ref_policy = "certain_wall_impacts_only_ignoring_not_visible"
    else:
        variants = {
            f"{method}_{region}": {"method": method, "wall": asdict(replace(config, wall_margin=margin))}
            for method in ("raw", "kalman", "recovery")
            for region, margin in (("strict", 0.0), ("padded", .15))
        }
        threshold_origin = (
            "frozen_vertical_box_branch_observed_only_same_segment"
            if direction_rule == "vertical" else
            "frozen_cosine_0.55_min_length_4px_with_box_and_same_segment_guard"
        )
        ref_policy = "all_certain_wall_impacts_including_outside_roi"
    plan = {
        "schema_version": 1, "status": "planned", "created_at": datetime.now(UTC).isoformat(),
        "session_id": session_id, "split": row["split"],
        "scope": ("test_frozen_one_shot_no_tuning" if row["split"] == "test"
                  else ("validation_frozen_one_shot_no_tuning" if row["split"] == "validation"
                        else "train_draft_labels_no_pairing_no_tuning")),
        "source_manifest_sha256": file_sha256(baseline_path),
        "contact_manifest_sha256": file_sha256(contact_path),
        "video_sha256": file_sha256(video), "detections_sha256": file_sha256(detector_path),
        "annotations_path": str(label_path.relative_to(ROOT)) if label_path.is_relative_to(ROOT) else str(label_path),
        "annotations_sha256": file_sha256(label_path), "calibration_sha256": file_sha256(calibration_path),
        "code_sha256": {str(p.relative_to(ROOT)): file_sha256(p) for p in
                        (Path(__file__), ROOT / "src/tennis_ai_coach/events/wall_impact.py")},
        "annotations_status": labels["status"], "reviewed_by": labels["reviewed_by"],
        "reference_frames": references, "ignored_non_certain_wall_frames": non_certain,
        "reference_policy": ref_policy,
        "variants": variants, "tracking_settings": contact["tracking_settings"],
        "tolerances_frames": [1, 3, 5],
        "threshold_origin": threshold_origin,
        "direction_rule": direction_rule,
        "comparison_hashes": ({p.name: file_sha256(p) for p in comparison.glob("*.json")}
                              if comparison is not None else {}),
    }
    atomic_json(output / "manifest.json", plan)
    frames = tuple(replace(f, frame_width=source["frame_width"], frame_height=source["frame_height"])
                   for f in load_roboflow_frames(detector_path))
    if len(frames) != labels["total_frames"]:
        raise ValueError("Detector and annotation frame counts differ")
    tracks = {}
    for method in ("kalman", "recovery"):
        tracker = BallTracker(TrackerConfig(**contact["tracking_settings"][method]))
        tracks[method] = [tracker.update(frame) for frame in frames]
    tracks["raw"] = [{"frame_index": p["frame_index"], "x": p["raw_x"], "y": p["raw_y"],
                      "observed": p["raw_x"] is not None, "confidence": p["raw_confidence"],
                      "segment_id": 0} for p in tracks["kalman"]]
    if previous is not None:
        if set(previous["variants"]) != set(variants):
            raise ValueError("Comparison must contain the same six variants")
        for name, variant in previous["variants"].items():
            old_config = WallTurnConfig(**variant["wall"])
            if old_config.direction_rule != "vertical":
                raise ValueError("Comparison must use the vertical rule")
            if asdict(replace(old_config, direction_rule=direction_rule)) != variants[name]["wall"]:
                raise ValueError("Comparison changes settings beyond the direction rule")
            replay = detect_wall_turns(frames, tracks[variant["method"]], wall, old_config)
            frozen = json.loads((comparison / f"{name}.json").read_text(encoding="utf-8"))
            if replay["events"] != frozen["events"] or replay["candidates"] != frozen["candidates"]:
                raise ValueError("Vertical baseline replay differs from frozen outputs")
        plan["comparison_replay"] = "all_six_vertical_candidate_and_event_lists_identical"
    results = {}
    for name, settings in variants.items():
        if impulse_mode:
            result = detect_wall_impulses(
                frames, tracks[settings["method"]], wall, WallImpulseConfig(**settings["wall"])
            )
        else:
            result = detect_wall_turns(
                frames, tracks[settings["method"]], wall, WallTurnConfig(**settings["wall"])
            )
        event_frames = [e["frame_index"] for e in result["events"]]
        result["evaluation"] = {str(t): match_events(event_frames, references, t)
                                for t in plan["tolerances_frames"]}
        atomic_json(output / f"{name}.json", result)
        summary = {
            "candidates": len(result["candidates"]),
            "event_frames": event_frames,
            "evaluation": result["evaluation"],
            "rejections": result["rejections"],
        }
        if impulse_mode:
            summary["floor_rejection_frames"] = [e["frame_index"] for e in result["floor_rejections"]]
        results[name] = summary
    atomic_json(output / "results.json", results)
    atomic_json(output / "manifest.json", {**plan, "status": "completed"})
    return results


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--baseline", type=Path, required=True)
    parser.add_argument("--contact-experiment", type=Path, required=True)
    parser.add_argument("--output", type=Path, required=True)
    parser.add_argument("--direction-rule", choices=("vertical", "cosine", "impulse"), default="vertical")
    parser.add_argument("--comparison", type=Path)
    parser.add_argument("--annotations", type=Path)
    parser.add_argument("--allow-validation", action="store_true")
    parser.add_argument("--allow-test", action="store_true")
    args = parser.parse_args()
    result = run(args.baseline, args.contact_experiment, args.output,
                 direction_rule=args.direction_rule, comparison=args.comparison,
                 annotations=args.annotations, allow_validation=args.allow_validation,
                 allow_test=args.allow_test)
    print(json.dumps({k: {"candidates": v["candidates"], "frames": v["event_frames"],
                          "at_3_frames": v["evaluation"]["3"]} for k, v in result.items()}, indent=2))
