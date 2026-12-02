"""Compare two previously frozen detectors on reviewed YouTube 04 events."""

from __future__ import annotations

import argparse
import hashlib
import json
import os
import subprocess
import sys
from dataclasses import asdict, replace
from datetime import UTC, datetime
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT))
sys.path.insert(0, str(ROOT / "src"))

from annotate_events import validate_before_save

from scripts.experiment_pairing import _extract_reference_pairs
from tennis_ai_coach.analytics import PairingConfig, match_pairs, pair_contacts_and_impacts
from tennis_ai_coach.calibration import WallHomography
from tennis_ai_coach.detection import load_roboflow_frames
from tennis_ai_coach.events.contact import ContactConfig, detect_contacts, match_events
from tennis_ai_coach.events.wall_impact import WallImpulseConfig, detect_wall_impulses
from tennis_ai_coach.tracking.kalman import BallTracker, TrackerConfig

VIDEO = ROOT / "data/processed/youtube_wall_20s_/video_04_test_target.mp4"
LABELS = ROOT / "data/annotations/youtube_events_v1/youtube_video_04.annotations.v2.json"
CALIBRATION = ROOT / "data/calibration/sealed_test/youtube_video_04.wall.v1.json"
PROTOCOL = ROOT / "data/manifests/youtube04_heldout_test_20261127.json"
OUT = ROOT / "outputs/youtube04_event_comparison_v1"
CLASSES = ("player", "tennis_ball", "tennis_racket")


def sha(path: Path) -> str:
    h = hashlib.sha256()
    with path.open("rb") as stream:
        for block in iter(lambda: stream.read(1024 * 1024), b""):
            h.update(block)
    return h.hexdigest()


def main() -> None:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--device", choices=("cpu", "cuda"), default="cpu")
    args = parser.parse_args()
    if OUT.exists():
        raise FileExistsError(f"Refusing to overwrite {OUT}")
    labels = json.loads(LABELS.read_text(encoding="utf-8"))
    calibration = json.loads(CALIBRATION.read_text(encoding="utf-8"))
    protocol = json.loads(PROTOCOL.read_text(encoding="utf-8"))
    if "event_configs" in protocol:
        current = {"contact": asdict(ContactConfig()), "wall": asdict(WallImpulseConfig()),
                   "pairing": asdict(PairingConfig())}
        if protocol["event_configs"] != current:
            raise ValueError("Event settings differ from the frozen protocol")
    validate_before_save(labels)
    if labels["status"] != "reviewed" or not labels.get("reviewed_by"):
        raise ValueError("Complete and save the second annotation pass before evaluation")
    video_hash = sha(VIDEO)
    if any(item.get("video_sha256", "").lower() != video_hash
           for item in (labels, calibration, protocol)):
        raise ValueError("Video identity mismatch")
    wall = WallHomography.from_payload(calibration)
    wall.validate_for_frame(calibration["frame_width"], calibration["frame_height"])
    references, ignored = _extract_reference_pairs(labels, calibration)
    if not references:
        raise ValueError("No certain paired events")
    for item in protocol["weights"].values():
        if sha(ROOT / item["path"]) != item["sha256"]:
            raise ValueError("Previously frozen checkpoint changed")
    OUT.mkdir(parents=True)
    plan = {"created_at_utc": datetime.now(UTC).isoformat(), "video_sha256": video_hash,
            "labels_sha256": sha(LABELS), "calibration_sha256": sha(CALIBRATION),
            "weights": protocol["weights"], "contact_config": asdict(ContactConfig()),
            "wall_config": asdict(WallImpulseConfig()), "pairing_config": asdict(PairingConfig()),
            "tracking": "raw observed detections, consistent settings for both models",
            "confidence": 0.5, "tolerances_frames": [1, 3, 5], "device": args.device,
            "ignored_reference_pairs": ignored, "reviewer": labels.get("reviewed_by"),
            "review_independent": labels.get("reviewed_by") != labels.get("annotator"),
            "limitations": protocol.get("limitations", "YouTube 04 detector results already observed; no tuning on this video.")}
    (OUT / "protocol.json").write_text(json.dumps(plan, indent=2) + "\n", encoding="utf-8")
    os.environ.setdefault("HF_HUB_OFFLINE", "1")
    os.environ.setdefault("DO_NOT_TRACK", "1")
    summary = {}
    for name, weights in protocol["weights"].items():
        if sha(ROOT / weights["path"]) != weights["sha256"]:
            raise ValueError("Checkpoint changed after freeze")
        print(f"Inferring {name}", flush=True)
        path = OUT / f"{name}.jsonl"
        subprocess.run([str(ROOT / ".venv-rfdetr-train/Scripts/python.exe"), "-u",
                        str(ROOT / "scripts/infer_youtube04_events.py"),
                        str(ROOT / weights["path"]), str(path), args.device, str(VIDEO)], check=True)
        frames = tuple(replace(f, frame_width=calibration["frame_width"],
                               frame_height=calibration["frame_height"])
                       for f in load_roboflow_frames(path))
        if len(frames) != labels["total_frames"]:
            raise ValueError(f"Expected {labels['total_frames']} frames, got {len(frames)}")
        tracker = BallTracker(TrackerConfig())
        track = [tracker.update(frame) for frame in frames]
        raw = [{"frame_index": p["frame_index"], "x": p["raw_x"], "y": p["raw_y"],
                "observed": p["raw_x"] is not None, "confidence": p["raw_confidence"],
                "segment_id": 0} for p in track]
        contacts = detect_contacts(frames, raw, ContactConfig())
        impacts = detect_wall_impulses(frames, raw, wall, WallImpulseConfig())
        paired = pair_contacts_and_impacts(contact_events=contacts["events"], wall_events=impacts["events"],
            floor_events=impacts.get("floor_rejections", []), fps=labels["fps"], wall=wall,
            wall_distance_m=calibration["player_wall_distance_m"], config=PairingConfig())
        metrics = {}
        for kind, result, event_type in (("contact", contacts, "contact"), ("wall", impacts, "wall_impact")):
            actual = [e["frame"] for e in labels["events"] if e["event_type"] == event_type
                      and e["certainty"] == "certain"]
            predicted = [e["frame_index"] for e in result["events"]]
            metrics[kind] = {str(t): match_events(predicted, actual, t) for t in (1, 3, 5)}
        metrics["pairing"] = {str(t): match_pairs(paired["pairs"], references,
                               contact_tolerance=t, wall_tolerance=t) for t in (1, 3, 5)}
        summary[name] = {"metrics": metrics, "contacts": contacts, "wall": impacts, "pairing": paired,
                         "detections_sha256": sha(path)}
        print(f"Finished {name}: {len(frames)} frames", flush=True)
    (OUT / "results.json").write_text(json.dumps(summary, ensure_ascii=False, indent=2) + "\n", encoding="utf-8")


if __name__ == "__main__":
    main()
