"""Freeze and evaluate automatic contact-wall event pairing on training data."""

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

from scripts.report_pairing import reference_pairs
from scripts.run_pose import atomic_json, file_sha256, resolve_session
from tennis_ai_coach.analytics import (
    PairingConfig,
    classify_stroke,
    heuristic_quality_score,
    match_pairs,
    pair_contacts_and_impacts,
)
from tennis_ai_coach.calibration import WallHomography, validate_player_wall_distance
from tennis_ai_coach.detection import load_roboflow_frames
from tennis_ai_coach.pose import Landmark, PoseFrame
from tennis_ai_coach.tracking.kalman import BallTracker, TrackerConfig


def _load_pose_frames(pose_source: Path) -> dict[int, PoseFrame]:
    jsonl_path = pose_source / "evidence/pose_frames.jsonl" if pose_source.is_dir() else pose_source
    poses: dict[int, PoseFrame] = {}
    for line in jsonl_path.read_text(encoding="utf-8").splitlines():
        if not line.strip():
            continue
        row = json.loads(line)
        if not row.get("pose_detected") or not row.get("landmarks"):
            continue
        landmarks = {
            name: Landmark(
                x=float(lm["x"]),
                y=float(lm["y"]),
                z=float(lm.get("z", 0.0)),
                visibility=float(lm["visibility"]),
                presence=float(lm["presence"]) if lm.get("presence") is not None else None,
            )
            for name, lm in row["landmarks"].items()
        }
        poses[int(row["frame_index"])] = PoseFrame(
            frame_index=int(row["frame_index"]),
            timestamp_ms=int(row.get("timestamp_ms", 0)),
            frame_width=int(row["frame_width"]),
            frame_height=int(row["frame_height"]),
            landmarks=landmarks,
        )
    return poses


def _load_ball_x_by_method(baseline_manifest: dict, contact_manifest: dict) -> dict[str, dict[int, float | None]]:
    detector_path = Path(baseline_manifest["detections"])
    if not detector_path.is_absolute():
        detector_path = ROOT / detector_path
    if file_sha256(detector_path) != contact_manifest["detections_sha256"]:
        raise ValueError("Frozen detections hash mismatch")
    frames = tuple(
        replace(f, frame_width=baseline_manifest["frame_width"], frame_height=baseline_manifest["frame_height"])
        for f in load_roboflow_frames(detector_path)
    )
    mapping: dict[str, dict[int, float | None]] = {}
    kalman_track = []
    for method in ("kalman", "recovery"):
        tracker = BallTracker(TrackerConfig(**contact_manifest["tracking_settings"][method]))
        track = [tracker.update(frame) for frame in frames]
        if method == "kalman":
            kalman_track = track
        mapping[method] = {
            int(p["frame_index"]): (float(p["x"]) if p["observed"] and p["x"] is not None else None)
            for p in track
        }
    mapping["raw"] = {
        int(p["frame_index"]): (float(p["raw_x"]) if p["raw_x"] is not None else None)
        for p in kalman_track
    }
    return mapping


def _extract_reference_pairs(labels: dict, calibration: dict) -> tuple[list[dict], list[dict]]:
    table = reference_pairs(labels, calibration)
    events_by_shot: dict[str, dict[str, dict]] = {}
    for event in labels["events"]:
        events_by_shot.setdefault(event["shot_id"], {})[event["event_type"]] = event

    certain_pairs: list[dict] = []
    ignored_shots: list[dict] = []
    for row in table["rows"]:
        group = events_by_shot[row["shot_id"]]
        contact = group.get("contact")
        impact = group.get("wall_impact")
        if impact is None:
            ignored_shots.append({**row, "ignore_reason": "no_wall_event"})
            continue
        if contact["certainty"] != "certain" or impact["certainty"] != "certain":
            ignored_shots.append({**row, "ignore_reason": "non_certain_event"})
            continue
        certain_pairs.append(row)
    return certain_pairs, ignored_shots


def run(
    contact_experiment: Path,
    wall_experiment: Path,
    output: Path,
    *,
    annotations: Path | None = None,
    baseline: Path | None = None,
    pose: Path | None = None,
    handedness: str = "right",
    allow_validation: bool = False,
    allow_test: bool = False,
) -> dict:
    config = PairingConfig()
    contact_path = contact_experiment / "manifest.json"
    wall_path = wall_experiment / "manifest.json"
    contact = json.loads(contact_path.read_text(encoding="utf-8"))
    wall_manifest = json.loads(wall_path.read_text(encoding="utf-8"))
    session_id = wall_manifest["session_id"]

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
    if row["split"] not in allowed_splits or contact["split"] != row["split"] or wall_manifest["split"] != row["split"]:
        raise ValueError("Pairing exploration is restricted to training sessions")
    if contact["status"] != "completed" or wall_manifest["status"] != "completed":
        raise ValueError("Source contact and wall experiments must be completed")
    if contact["session_id"] != session_id:
        raise ValueError("Contact and wall experiments belong to different sessions")
    wall_matches_contact = wall_manifest.get("contact_manifest_sha256") == file_sha256(contact_path)
    wall_shares_baseline = (
        baseline is not None
        and wall_manifest.get("source_manifest_sha256") is not None
        and wall_manifest.get("source_manifest_sha256") == contact.get("baseline_manifest_sha256")
        and wall_manifest.get("source_manifest_sha256") == file_sha256(baseline / "manifest.json")
    )
    if not (wall_matches_contact or wall_shares_baseline):
        raise ValueError("Wall experiment does not match frozen contact experiment")
    if file_sha256(video) != wall_manifest["video_sha256"] or file_sha256(video) != contact["video_sha256"]:
        raise ValueError("Frozen video hash mismatch")

    if row["split"] == "test":
        sealed_cal = ROOT / "data/calibration/sealed_test" / f"{session_id}.wall.v1.json"
        calibration_path = sealed_cal if sealed_cal.exists() else ROOT / f"data/calibration/{session_id}.wall.v1.json"
    else:
        calibration_path = ROOT / f"data/calibration/{session_id}.wall.v1.json"
    if file_sha256(calibration_path) != wall_manifest["calibration_sha256"]:
        raise ValueError("Frozen calibration hash mismatch")

    if annotations is not None:
        label_path = annotations
    elif wall_manifest.get("annotations_path"):
        rel_or_abs = Path(wall_manifest["annotations_path"])
        label_path = rel_or_abs if rel_or_abs.is_absolute() else ROOT / rel_or_abs
    elif row["split"] == "test":
        sealed_label = ROOT / "data/annotations/sealed_test" / f"{session_id}.annotations.v2.json"
        label_path = sealed_label if sealed_label.exists() else ROOT / f"data/annotations/{session_id}.annotations.v2.json"
    else:
        label_path = ROOT / f"data/annotations/{session_id}.annotations.v2.json"
    if file_sha256(label_path) != wall_manifest["annotations_sha256"]:
        raise ValueError("Frozen annotations hash mismatch")

    baseline_manifest = None
    if baseline is not None:
        baseline_path = baseline / "manifest.json"
        if file_sha256(baseline_path) != wall_manifest["source_manifest_sha256"]:
            raise ValueError("Baseline manifest does not match frozen wall experiment")
        baseline_manifest = json.loads(baseline_path.read_text(encoding="utf-8"))
        if baseline_manifest["status"] != "completed" or baseline_manifest["split"] != row["split"]:
            raise ValueError(f"Baseline run must be completed on {row['split']} split")

    if output.exists() and any(output.iterdir()):
        raise FileExistsError("Pairing experiment output directory must be empty")

    labels = json.loads(label_path.read_text(encoding="utf-8"))
    calibration = json.loads(calibration_path.read_text(encoding="utf-8"))
    if labels["split"] != row["split"] or calibration["split"] != row["split"]:
        raise ValueError("Labels/calibration split does not match session split")
    wall = WallHomography.from_payload(calibration)
    wall.validate_for_frame(calibration["frame_width"], calibration["frame_height"])
    wall_distance_m = validate_player_wall_distance(calibration["player_wall_distance_m"])

    certain_refs, ignored_shots = _extract_reference_pairs(labels, calibration)
    if not certain_refs:
        raise ValueError("No certain contact-wall reference pairs found")

    poses = _load_pose_frames(pose) if pose is not None else None
    ball_x_by_method = (
        _load_ball_x_by_method(baseline_manifest, contact)
        if (baseline_manifest is not None and poses is not None)
        else {}
    )

    tolerances = [1, 3, 5]
    methods = ("raw", "kalman", "recovery")
    plan = {
        "schema_version": 1,
        "status": "planned",
        "created_at": datetime.now(UTC).isoformat(),
        "session_id": session_id,
        "split": row["split"],
        "scope": (
            "test_frozen_one_shot_no_tuning"
            if row["split"] == "test"
            else (
                "validation_frozen_one_shot_no_tuning"
                if row["split"] == "validation"
                else "train_automatic_pairing_locked_heuristics"
            )
        ),
        "contact_manifest_sha256": file_sha256(contact_path),
        "wall_manifest_sha256": file_sha256(wall_path),
        "baseline_manifest_sha256": (file_sha256(baseline / "manifest.json") if baseline is not None else None),
        "video_sha256": file_sha256(video),
        "annotations_path": str(label_path.relative_to(ROOT)) if label_path.is_relative_to(ROOT) else str(label_path),
        "annotations_sha256": file_sha256(label_path),
        "calibration_sha256": file_sha256(calibration_path),
        "code_sha256": {
            str(p.relative_to(ROOT)): file_sha256(p)
            for p in (Path(__file__), ROOT / "src/tennis_ai_coach/analytics/pairing.py")
        },
        "pairing_settings": asdict(config),
        "tolerances_frames": tolerances,
        "reference_pairs": [
            {
                "shot_id": r["shot_id"],
                "contact_frame": r["contact_frame"],
                "wall_frame": r["wall_frame"],
                "estimated_speed_kmh": r["estimated_speed_kmh"],
                "stroke": r["stroke"],
                "within_window": r["within_window"],
            }
            for r in certain_refs
        ],
        "ignored_reference_shots": ignored_shots,
        "contact_suppression": contact.get("contact_settings", {}).get("suppression", "legacy"),
        "handedness": handedness,
        "pose_source": (
            str(pose.relative_to(ROOT)) if (pose is not None and pose.is_relative_to(ROOT))
            else (str(pose) if pose is not None else None)
        ),
        "threshold_origin": "pre_registered_pairing_0.20s_1.50s_min4_max250kmh_shoulder_0.15",
    }
    atomic_json(output / "manifest.json", plan)

    ref_by_frame_key = {(r["contact_frame"], r["wall_frame"]): r for r in certain_refs}
    results = {}
    for method in methods:
        contact_data = json.loads((contact_experiment / f"{method}.json").read_text(encoding="utf-8"))
        wall_data = json.loads((wall_experiment / f"{method}.json").read_text(encoding="utf-8"))

        pairing = pair_contacts_and_impacts(
            contact_events=contact_data["events"],
            wall_events=wall_data["events"],
            floor_events=wall_data.get("floor_rejections", []),
            fps=float(labels["fps"]),
            wall=wall,
            wall_distance_m=wall_distance_m,
            config=config,
        )

        ball_x_map = ball_x_by_method.get(method, {})
        if poses is not None and ball_x_map:
            for item in pairing["pairs"]:
                c_frame = item["contact_frame"]
                pose_frame = poses.get(c_frame)
                stroke_info = classify_stroke(ball_x_map.get(c_frame), pose_frame, handedness=handedness, config=config)
                item["stroke"] = stroke_info["stroke"]
                item["stroke_confidence"] = stroke_info["confidence"]
                item["stroke_offset"] = stroke_info["normalized_offset"]
                item["stroke_reason"] = stroke_info["reason"]
                item["pose_quality"] = {
                    "source": "measured" if pose_frame is not None else "missing",
                    "coordinate_space": "image_2d",
                    "min_visibility": config.shoulder_min_visibility,
                }
                item["quality_score"] = heuristic_quality_score(
                    contact_score=item["contact_score"],
                    wall_score=item["wall_score"],
                    side_confidence=stroke_info["confidence"],
                    paired=True,
                )
            for item in pairing["unpaired_contacts"]:
                c_frame = item["contact_frame"]
                pose_frame = poses.get(c_frame)
                stroke_info = classify_stroke(ball_x_map.get(c_frame), pose_frame, handedness=handedness, config=config)
                item["stroke"] = stroke_info["stroke"]
                item["stroke_confidence"] = stroke_info["confidence"]
                item["stroke_offset"] = stroke_info["normalized_offset"]
                item["stroke_reason"] = stroke_info["reason"]
                item["pose_quality"] = {
                    "source": "measured" if pose_frame is not None else "missing",
                    "coordinate_space": "image_2d",
                    "min_visibility": config.shoulder_min_visibility,
                }
                item["quality_score"] = heuristic_quality_score(
                    contact_score=item["contact_score"],
                    side_confidence=stroke_info["confidence"],
                    paired=False,
                )

        evaluation = {}
        for tol in tolerances:
            matched = match_pairs(pairing["pairs"], certain_refs, contact_tolerance=tol, wall_tolerance=tol)
            for m in matched["matches"]:
                ref_row = ref_by_frame_key[(m["reference"]["contact_frame"], m["reference"]["wall_frame"])]
                pred_pair = next(
                    p
                    for p in pairing["pairs"]
                    if p["contact_frame"] == m["prediction"]["contact_frame"]
                    and p["wall_frame"] == m["prediction"]["wall_frame"]
                )
                m["shot_id"] = ref_row["shot_id"]
                m["predicted_speed_kmh"] = pred_pair["estimated_speed_kmh"]
                m["reference_speed_kmh"] = ref_row["estimated_speed_kmh"]
                if pred_pair["estimated_speed_kmh"] is not None and ref_row["estimated_speed_kmh"] is not None:
                    m["speed_error_kmh"] = round(pred_pair["estimated_speed_kmh"] - ref_row["estimated_speed_kmh"], 2)
                else:
                    m["speed_error_kmh"] = None
            evaluation[str(tol)] = matched

        payload = {**pairing, "evaluation": evaluation}
        atomic_json(output / f"{method}.json", payload)
        results[method] = {
            "paired_count": len(pairing["pairs"]),
            "unpaired_contacts_count": len(pairing["unpaired_contacts"]),
            "unpaired_walls_count": len(pairing["unpaired_walls"]),
            "floor_blocked_count": len(pairing["floor_blocked_attempts"]),
            "pairs": pairing["pairs"],
            "unpaired_contacts": pairing["unpaired_contacts"],
            "unpaired_walls": pairing["unpaired_walls"],
            "floor_blocked_attempts": pairing["floor_blocked_attempts"],
            "evaluation": evaluation,
        }

    atomic_json(output / "results.json", results)
    atomic_json(output / "manifest.json", {**plan, "status": "completed"})
    return results


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--contact-experiment", type=Path, required=True)
    parser.add_argument("--wall-experiment", type=Path, required=True)
    parser.add_argument("--output", type=Path, required=True)
    parser.add_argument("--annotations", type=Path)
    parser.add_argument("--baseline", type=Path)
    parser.add_argument("--pose", type=Path)
    parser.add_argument("--handedness", choices=("right", "left"), default="right")
    parser.add_argument("--allow-validation", action="store_true")
    parser.add_argument("--allow-test", action="store_true")
    args = parser.parse_args()
    summary = run(
        args.contact_experiment,
        args.wall_experiment,
        args.output,
        annotations=args.annotations,
        baseline=args.baseline,
        pose=args.pose,
        handedness=args.handedness,
        allow_validation=args.allow_validation,
        allow_test=args.allow_test,
    )
    print(
        json.dumps(
            {
                method: {
                    "paired": data["paired_count"],
                    "unpaired_contacts": data["unpaired_contacts_count"],
                    "unpaired_walls": data["unpaired_walls_count"],
                    "floor_blocked": data["floor_blocked_count"],
                    "at_3_frames": {
                        k: data["evaluation"]["3"][k] for k in ("tp", "fp", "fn", "precision", "recall", "f1")
                    },
                }
                for method, data in summary.items()
            },
            indent=2,
        )
    )
