"""Prepare and label the user-requested session07 test without predictions."""

from __future__ import annotations

import argparse
import csv
import hashlib
import json
import shutil
from dataclasses import asdict
from datetime import UTC, datetime
from pathlib import Path

import annotate_events as editor
import calibrate_wall as calibrator
import cv2

from tennis_ai_coach.analytics import PairingConfig
from tennis_ai_coach.events.contact import ContactConfig
from tennis_ai_coach.events.wall_impact import WallImpulseConfig

ROOT = Path(__file__).resolve().parents[1]
SOURCE = ROOT.parent / "archive/tennis-ai-coach-legacy-2026-11-10/data/raw/new/20261105_192357.mp4"
FOLDER = ROOT / "data/incoming/session07_holdout_v1"
VIDEO = FOLDER / "session07.mp4"
PROTOCOL = FOLDER / "protocol.json"
CALIBRATION = ROOT / "data/calibration/sealed_test/session07.wall.v1.json"
LABELS = ROOT / "data/annotations/sealed_test/session07.holdout_v1.annotations.v2.json"
WEIGHTS_DIR = ROOT / "outputs/youtube_ablation_v1"


def sha(path: Path) -> str:
    digest = hashlib.sha256()
    with path.open("rb") as stream:
        for chunk in iter(lambda: stream.read(1024 * 1024), b""):
            digest.update(chunk)
    return digest.hexdigest()


def prepare() -> None:
    if FOLDER.exists() or CALIBRATION.exists() or LABELS.exists():
        raise FileExistsError("Refusing to overwrite existing session07 test inputs")
    with (ROOT / "data/manifests/video_manifest.csv").open(encoding="utf-8", newline="") as stream:
        rows = [r for r in csv.DictReader(stream) if r["session_id"] == "session07"]
    if len(rows) != 1 or rows[0]["split"] != "excluded":
        raise ValueError("The historical session07 exclusion is missing")
    row = rows[0]
    source_hash = sha(SOURCE)
    if source_hash != row["sha256"].lower():
        raise ValueError("Archive video does not match the historical manifest")
    frozen = json.loads((WEIGHTS_DIR / "session05_evaluation/freeze.json").read_text(encoding="utf-8"))
    weights = {}
    for name, digest in frozen["checkpoint_sha256"].items():
        path = WEIGHTS_DIR / name / "checkpoint_best_total.pth"
        if sha(path) != digest:
            raise ValueError(f"Frozen weights changed: {name}")
        weights[name] = {"path": str(path.relative_to(ROOT)), "sha256": digest}
    if set(weights) != {"original_only", "original_plus_youtube"}:
        raise ValueError("Expected both ablation models")
    FOLDER.mkdir(parents=True)
    shutil.copyfile(SOURCE, VIDEO)
    if sha(VIDEO) != source_hash:
        raise ValueError("Video copy hash mismatch")
    protocol = {"created_at_utc": datetime.now(UTC).isoformat(), "video_sha256": source_hash,
                "historical_split": "excluded", "current_use": "user-requested new event test",
                "split_policy": "Historical project split remains unchanged; this is a new test protocol.",
                "video_source": str(SOURCE), "video_frames": int(row["frames"]),
                "distance_m": 2.0, "distance_source": "user estimate",
                "weights": weights, "confidence": 0.5, "tracking": "raw",
                "tolerances_frames": [1, 3, 5],
                "event_configs": {"contact": asdict(ContactConfig()),
                                  "wall": asdict(WallImpulseConfig()),
                                  "pairing": asdict(PairingConfig())},
                "limitations": "Previously excluded for an undocumented reason; filename suggests recording close in time to existing sessions; independence of recording and environment is unverified."}
    PROTOCOL.write_text(json.dumps(protocol, indent=2) + "\n", encoding="utf-8")
    print(f"Prepared session07 test, {row['frames']} frames; no model predictions generated.")


def inputs() -> tuple[dict, dict]:
    protocol = json.loads(PROTOCOL.read_text(encoding="utf-8"))
    if sha(VIDEO) != protocol["video_sha256"]:
        raise ValueError("Video differs from frozen protocol")
    calibration = json.loads(CALIBRATION.read_text(encoding="utf-8"))
    if (calibration["session_id"] != "session07" or calibration["split"] != "test"
            or calibration["video_sha256"].lower() != protocol["video_sha256"]):
        raise ValueError("Calibration does not match the test video")
    return protocol, calibration


def calibrate() -> None:
    protocol = json.loads(PROTOCOL.read_text(encoding="utf-8"))
    if sha(VIDEO) != protocol["video_sha256"]:
        raise ValueError("Video differs from frozen protocol")
    calibrator.RAW_DIR = FOLDER
    calibrator.manifest_row = lambda _id: {"active_filename": VIDEO.name, "split": "test",
                                           "sha256": protocol["video_sha256"].upper()}
    calibrator.run("session07", "user", 0, True, False, protocol["distance_m"])


def annotate(reviewer: str | None) -> None:
    protocol, calibration = inputs()
    if not LABELS.exists():
        if reviewer:
            raise ValueError("Create annotations before starting review")
        cap = cv2.VideoCapture(str(VIDEO))
        try:
            if not cap.isOpened():
                raise ValueError("Cannot open session07")
            fps = float(cap.get(cv2.CAP_PROP_FPS))
            count = int(cap.get(cv2.CAP_PROP_FRAME_COUNT))
        finally:
            cap.release()
        if count != protocol["video_frames"] or fps <= 0:
            raise ValueError("Video frame count or FPS is invalid")
        now = datetime.now(UTC).isoformat()
        payload = {"schema_version": 2, "protocol_version": "temporal-events-v2",
                   "session_id": "session07", "video_filename": VIDEO.name,
                   "video_sha256": protocol["video_sha256"].upper(), "split": "test",
                   "fps": fps, "total_frames": count, "annotator": "user", "reviewed_by": None,
                   "status": "draft", "created_at": now, "updated_at": now,
                   "notes": "User-requested test, independent of model predictions.", "events": []}
        LABELS.parent.mkdir(parents=True, exist_ok=True)
        with LABELS.open("x", encoding="utf-8") as stream:
            json.dump(payload, stream, ensure_ascii=False, indent=2)
            stream.write("\n")
    payload = json.loads(LABELS.read_text(encoding="utf-8"))
    if (payload["session_id"] != "session07" or payload["split"] != "test"
            or payload["video_sha256"].lower() != protocol["video_sha256"]):
        raise ValueError("Annotations do not match the test video")
    editor.validate_before_save(payload)
    editor.load_inputs = lambda *_args: (VIDEO, LABELS, payload, calibration)
    editor.run("session07", True, 0, None, reviewer=reviewer)


def main() -> None:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("action", choices=("prepare", "calibrate", "annotate"))
    parser.add_argument("--reviewer")
    args = parser.parse_args()
    if args.action == "prepare":
        prepare()
    elif args.action == "calibrate":
        calibrate()
    else:
        annotate(args.reviewer)


if __name__ == "__main__":
    main()
