"""Evaluate Raw vs. Kalman vs. Kalman + Recovery on New Model YouTube detections."""
from __future__ import annotations

import hashlib
import json
import sys
from dataclasses import asdict, replace
from datetime import UTC, datetime
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "scripts"))
sys.path.insert(0, str(ROOT / "src"))

from experiment_wall_shortflight import reference_pairs

from tennis_ai_coach.analytics import PairingConfig, match_pairs, pair_contacts_and_impacts
from tennis_ai_coach.calibration import WallHomography
from tennis_ai_coach.detection import load_roboflow_frames
from tennis_ai_coach.events.contact import ContactConfig, detect_contacts, match_events
from tennis_ai_coach.events.wall_impact import WallImpulseConfig, detect_wall_impulses
from tennis_ai_coach.tracking.kalman import BallTracker, TrackerConfig

OUT_PRIMARY = ROOT / "outputs/youtube_kalman_recovery_20261130/results.json"
OUT_STAGE = ROOT / "reports/process/stages/25-exact-original-retrain/youtube-kalman-recovery.json"

YT01_03_SEGMENTS = {
    "01a": (
        "01",
        "outputs/youtube_01_03_comparison_20261129/youtube_trained_01.jsonl",
        "data/annotations/youtube_events_v1/youtube_video_01_edited_segment1.annotations.v2.json",
        "data/calibration/youtube_video_01.wall.v1.json",
        0,
        543,
        5.5,
    ),
    "01b": (
        "01",
        "outputs/youtube_01_03_comparison_20261129/youtube_trained_01.jsonl",
        "data/annotations/youtube_events_v1/youtube_video_01_edited_segment2.annotations.v2.json",
        "data/calibration/youtube_video_01_edited_segment2.wall.v1.json",
        543,
        1032,
        5.5,
    ),
    "02": (
        "02",
        "outputs/youtube_01_03_comparison_20261129/youtube_trained_02.jsonl",
        "data/annotations/youtube_events_v1/youtube_video_02.annotations.v2.json",
        "data/calibration/youtube_video_02.fixed_wide.wall.v1.json",
        0,
        597,
        3.7,
    ),
    "03": (
        "03",
        "outputs/youtube_01_03_comparison_20261129/youtube_trained_03.jsonl",
        "data/annotations/youtube_events_v1/youtube_video_03.annotations.v2.json",
        "data/calibration/youtube_video_03.wall.v1.json",
        0,
        287,
        4.5,
    ),
}

YT04_SPEC = (
    "outputs/youtube04_event_comparison_v1/candidate.jsonl",
    "data/annotations/youtube_events_v1/youtube_video_04.annotations.v2.json",
    "data/calibration/sealed_test/youtube_video_04.wall.v1.json",
    4.5,
)


def sha256(path: Path) -> str:
    """Return the lowercase SHA256 hex digest of a file."""
    with path.open("rb") as stream:
        return hashlib.file_digest(stream, "sha256").hexdigest()


def build_tracks(frames: tuple) -> dict[str, list[dict]]:
    """Generate Raw, Kalman, and Kalman + Recovery track records from detections."""
    baseline_cfg = TrackerConfig(recovery_enabled=False)
    recovery_cfg = TrackerConfig(recovery_enabled=True)
    kalman_tracker = BallTracker(baseline_cfg)
    recovery_tracker = BallTracker(recovery_cfg)
    kalman_records = [kalman_tracker.update(frame) for frame in frames]
    recovery_records = [recovery_tracker.update(frame) for frame in frames]
    raw_records = [
        {
            "frame_index": rec["frame_index"],
            "x": rec["raw_x"],
            "y": rec["raw_y"],
            "observed": rec["raw_x"] is not None,
            "confidence": rec["raw_confidence"],
            "segment_id": 0,
            "status": "observed" if rec["raw_x"] is not None else "inactive",
        }
        for rec in kalman_records
    ]
    return {"raw": raw_records, "kalman": kalman_records, "recovery": recovery_records}


def score_method(
    frames: tuple,
    records: list[dict],
    wall: WallHomography,
    fps: float,
    distance_m: float,
    *,
    gt_contacts: list[int] | None = None,
    gt_walls: list[int] | None = None,
    gt_pairs: list[tuple[int, int]] | None = None,
) -> dict:
    """Run Contact NMS, Wall Impulse, and Pairing on a track and score if GT is provided."""
    contacts = detect_contacts(frames, records, ContactConfig())
    impacts = detect_wall_impulses(frames, records, wall, WallImpulseConfig())
    paired = pair_contacts_and_impacts(
        contact_events=contacts["events"],
        wall_events=impacts["events"],
        floor_events=impacts.get("floor_rejections", []),
        fps=fps,
        wall=wall,
        wall_distance_m=distance_m,
        config=PairingConfig(),
    )
    summary: dict = {
        "frames": len(records),
        "observed_frames": sum(1 for r in records if r["observed"]),
        "predicted_frames": sum(1 for r in records if r.get("status") == "predicted"),
        "recovered_frames": sum(1 for r in records if r.get("status") == "recovered"),
        "available_frames": sum(1 for r in records if r["x"] is not None),
        "segments": max((int(r["segment_id"]) for r in records if r.get("segment_id") is not None), default=0),
        "predicted_contacts": [int(e["frame_index"]) for e in contacts["events"]],
        "predicted_walls": [int(e["frame_index"]) for e in impacts["events"]],
        "predicted_pairs": [[int(p["contact_frame"]), int(p["wall_frame"])] for p in paired["pairs"]],
        "wall_rejection_reasons": impacts.get("rejection_reasons", {}),
    }
    if gt_contacts is not None and gt_walls is not None and gt_pairs is not None:
        pred_pairs = [(int(p["contact_frame"]), int(p["wall_frame"])) for p in paired["pairs"]]
        summary["metrics"] = {
            str(tol): {
                "contacts": match_events(summary["predicted_contacts"], gt_contacts, tol),
                "walls": match_events(summary["predicted_walls"], gt_walls, tol),
                "pairs": match_pairs(pred_pairs, gt_pairs, contact_tolerance=tol, wall_tolerance=tol),
            }
            for tol in (3, 5)
        }
    return summary


def aggregate_metrics(segment_outputs: dict[str, dict]) -> dict[str, dict]:
    """Sum TP/FP/FN across segments for each tracking method and compute P/R/F1."""
    totals: dict[str, dict] = {}
    for method in ("raw", "kalman", "recovery"):
        frames_total = sum(seg[method]["frames"] for seg in segment_outputs.values())
        observed_total = sum(seg[method]["observed_frames"] for seg in segment_outputs.values())
        predicted_total = sum(seg[method]["predicted_frames"] for seg in segment_outputs.values())
        recovered_total = sum(seg[method]["recovered_frames"] for seg in segment_outputs.values())
        available_total = sum(seg[method]["available_frames"] for seg in segment_outputs.values())
        by_tol: dict[str, dict] = {}
        for tol in ("3", "5"):
            by_tol[tol] = {}
            for kind in ("contacts", "walls", "pairs"):
                tp = sum(seg[method]["metrics"][tol][kind]["tp"] for seg in segment_outputs.values())
                fp = sum(seg[method]["metrics"][tol][kind]["fp"] for seg in segment_outputs.values())
                fn = sum(seg[method]["metrics"][tol][kind]["fn"] for seg in segment_outputs.values())
                p = tp / (tp + fp) if (tp + fp) else None
                r = tp / (tp + fn) if (tp + fn) else None
                f1 = (2 * p * r / (p + r)) if (p is not None and r is not None and (p + r) > 0) else 0.0
                by_tol[tol][kind] = {
                    "tp": tp,
                    "fp": fp,
                    "fn": fn,
                    "precision": round(p, 4) if p is not None else None,
                    "recall": round(r, 4) if r is not None else None,
                    "f1": round(f1, 4),
                }
        totals[method] = {
            "frames": frames_total,
            "observed_frames": observed_total,
            "predicted_frames": predicted_total,
            "recovered_frames": recovered_total,
            "available_frames": available_total,
            "availability_ratio": round(available_total / frames_total, 4),
            "metrics": by_tol,
        }
    return totals


def evaluate_youtube04() -> dict:
    """Evaluate YouTube 04 held-out test clip with protocol SHA256 verification."""
    det_rel, ann_rel, cal_rel, distance_m = YT04_SPEC
    protocol = json.loads((ROOT / "outputs/youtube04_event_comparison_v1/protocol.json").read_text(encoding="utf-8"))
    old_results = json.loads((ROOT / "outputs/youtube04_event_comparison_v1/results.json").read_text(encoding="utf-8"))
    labels = json.loads((ROOT / ann_rel).read_text(encoding="utf-8"))
    cal = json.loads((ROOT / cal_rel).read_text(encoding="utf-8"))
    det_path = ROOT / det_rel
    if sha256(ROOT / ann_rel) != protocol["labels_sha256"]:
        raise ValueError("YouTube 04 labels hash mismatch")
    if sha256(ROOT / cal_rel) != protocol["calibration_sha256"]:
        raise ValueError("YouTube 04 calibration hash mismatch")
    if sha256(det_path) != old_results["candidate"]["detections_sha256"]:
        raise ValueError("YouTube 04 candidate detections hash mismatch")
    if labels["video_sha256"].lower() != protocol["video_sha256"].lower():
        raise ValueError("YouTube 04 video hash mismatch")

    wall = WallHomography.from_payload(cal)
    frames = tuple(
        replace(f, frame_index=i, frame_width=cal["frame_width"], frame_height=cal["frame_height"])
        for i, f in enumerate(load_roboflow_frames(det_path))
    )
    if len(frames) != labels["total_frames"]:
        raise ValueError("YouTube 04 frame count mismatch")
    gt_c = [e["frame"] for e in labels["events"] if e["event_type"] == "contact" and e["certainty"] == "certain"]
    gt_w = [e["frame"] for e in labels["events"] if e["event_type"] == "wall_impact" and e["certainty"] == "certain"]
    gt_p = reference_pairs(labels, 0)
    tracks = build_tracks(frames)
    methods = {
        name: score_method(frames, tracks[name], wall, labels["fps"], distance_m, gt_contacts=gt_c, gt_walls=gt_w, gt_pairs=gt_p)
        for name in ("raw", "kalman", "recovery")
    }
    return {
        "model": "youtube_round2_candidate",
        "model_sha256": protocol["weights"]["candidate"]["sha256"],
        "detections_sha256": old_results["candidate"]["detections_sha256"],
        "video_sha256": protocol["video_sha256"],
        "ground_truth_counts": {"contacts": len(gt_c), "walls": len(gt_w), "pairs": len(gt_p)},
        "methods": methods,
    }


def evaluate_youtube01_03() -> dict:
    """Evaluate YouTube 01-03 segments with manifest SHA256 verification."""
    manifest = json.loads((ROOT / "outputs/youtube_01_03_comparison_20261129/manifest.json").read_text(encoding="utf-8"))
    segments_out: dict[str, dict] = {}
    for seg_id, (video_key, det_rel, ann_rel, cal_rel, start, end, distance_m) in YT01_03_SEGMENTS.items():
        labels = json.loads((ROOT / ann_rel).read_text(encoding="utf-8"))
        cal = json.loads((ROOT / cal_rel).read_text(encoding="utf-8"))
        if labels["video_sha256"].lower() != manifest["videos"][video_key]["sha256"].lower():
            raise ValueError(f"Video SHA256 mismatch on segment {seg_id}")
        wall = WallHomography.from_payload(cal)
        all_frames = load_roboflow_frames(ROOT / det_rel)
        if len(all_frames) != labels["total_frames"]:
            raise ValueError(f"Frame count mismatch on segment {seg_id}")
        frames = tuple(
            replace(f, frame_index=i, frame_width=cal["frame_width"], frame_height=cal["frame_height"])
            for i, f in enumerate(all_frames[start:end])
        )
        gt_c = [e["frame"] - start for e in labels["events"] if e["event_type"] == "contact" and e["certainty"] == "certain"]
        gt_w = [e["frame"] - start for e in labels["events"] if e["event_type"] == "wall_impact" and e["certainty"] == "certain"]
        gt_p = reference_pairs(labels, start)
        tracks = build_tracks(frames)
        segments_out[seg_id] = {
            name: score_method(frames, tracks[name], wall, labels["fps"], distance_m, gt_contacts=gt_c, gt_walls=gt_w, gt_pairs=gt_p)
            for name in ("raw", "kalman", "recovery")
        }
        segments_out[seg_id]["ground_truth_counts"] = {"contacts": len(gt_c), "walls": len(gt_w), "pairs": len(gt_p)}

    return {
        "model": "youtube_round2_candidate",
        "model_sha256": manifest["weights"]["youtube_trained"]["sha256"],
        "segments": segments_out,
        "aggregate": aggregate_metrics(segments_out),
    }


def evaluate_unlabeled_shorts() -> dict:
    """Evaluate exact-original retrained checkpoint outputs on unlabeled YouTube 05 & 06."""
    protocol = json.loads((ROOT / "data/incoming/youtube_20261129_new/diagnostic_protocol.json").read_text(encoding="utf-8"))
    out: dict[str, dict] = {}
    specs = (
        ("youtube05", "outputs/retrained_exact_short_20261129"),
        ("youtube06", "outputs/retrained_exact_T1U_20261129"),
    )
    for label, rel_dir in specs:
        folder = ROOT / rel_dir
        manifest = json.loads((folder / "manifest.json").read_text(encoding="utf-8"))
        det_path = folder / "detections.jsonl"
        if sha256(det_path) != manifest["detections_sha256"]:
            raise ValueError(f"Detections hash mismatch for {label}")
        item = protocol["inputs"][manifest["video_id"]]
        if item["sha256"] != manifest["video_sha256"]:
            raise ValueError(f"Video hash mismatch for {label}")
        wall = WallHomography(item["wall_points_approximate"], (item["frame_width"], item["frame_height"]))
        frames = tuple(
            replace(f, frame_index=i, frame_width=item["frame_width"], frame_height=item["frame_height"])
            for i, f in enumerate(load_roboflow_frames(det_path))
        )
        tracks = build_tracks(frames)
        out[label] = {
            "video_id": manifest["video_id"],
            "model": "exact_original_retrain",
            "model_sha256": manifest["model_sha256"],
            "detections_sha256": manifest["detections_sha256"],
            "calibration_note": "approximate first-frame calibration; no ground-truth events",
            "methods": {
                name: score_method(frames, tracks[name], wall, manifest["fps"], 4.0)
                for name in ("raw", "kalman", "recovery")
            },
        }
    return out


def main() -> None:
    payload = {
        "schema_version": 1,
        "created_at_utc": datetime.now(UTC).isoformat(),
        "tracker_configs": {
            "kalman": asdict(TrackerConfig(recovery_enabled=False)),
            "recovery": asdict(TrackerConfig(recovery_enabled=True)),
        },
        "event_configs": {
            "contact": asdict(ContactConfig()),
            "wall": asdict(WallImpulseConfig()),
            "pairing": asdict(PairingConfig()),
        },
        "youtube04": evaluate_youtube04(),
        "youtube01_03": evaluate_youtube01_03(),
        "unlabeled_new_shorts": evaluate_unlabeled_shorts(),
    }
    text = json.dumps(payload, indent=2, ensure_ascii=False) + "\n"
    for target in (OUT_PRIMARY, OUT_STAGE):
        target.parent.mkdir(parents=True, exist_ok=True)
        target.write_text(text, encoding="utf-8")
    yt04 = payload["youtube04"]["methods"]
    print("YouTube 04 availability:", {k: yt04[k]["available_frames"] for k in ("raw", "kalman", "recovery")})
    print("YouTube 04 contacts ±5:", {k: yt04[k]["metrics"]["5"]["contacts"] for k in ("raw", "kalman", "recovery")})
    agg = payload["youtube01_03"]["aggregate"]
    print("YouTube 01-03 availability:", {k: agg[k]["available_frames"] for k in ("raw", "kalman", "recovery")})
    print("YouTube 01-03 walls ±5:", {k: agg[k]["metrics"]["5"]["walls"] for k in ("raw", "kalman", "recovery")})


if __name__ == "__main__":
    main()
