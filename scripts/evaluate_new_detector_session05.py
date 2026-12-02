"""Generate frozen local RF-DETR detections for the user-authorized session05 test."""

from __future__ import annotations

import hashlib
import json
import os
from datetime import UTC, datetime
from pathlib import Path

import cv2
from rfdetr import RFDETRSmall

ROOT = Path(__file__).resolve().parents[1]
OUT = ROOT / "outputs/session05_new_detector_frozen_20261127"
VIDEO = ROOT / "data/raw/session05.mp4"
WEIGHTS = ROOT / "outputs/youtube_local_rfdetr_round2/checkpoint_best_total.pth"
SOURCE_MANIFEST = ROOT / "artifacts/runs/tracking/session05/kalman-baseline-v1/manifest.json"
LABELS = ("player", "tennis_ball", "tennis_racket")


def sha256(path: Path) -> str:
    digest = hashlib.sha256()
    with path.open("rb") as stream:
        for chunk in iter(lambda: stream.read(1024 * 1024), b""):
            digest.update(chunk)
    return digest.hexdigest()


def main() -> None:
    os.environ.setdefault("HF_HUB_OFFLINE", "1")
    os.environ.setdefault("DO_NOT_TRACK", "1")
    if OUT.exists():
        raise FileExistsError(f"Refusing to overwrite frozen output: {OUT}")
    source = json.loads(SOURCE_MANIFEST.read_text(encoding="utf-8"))
    video_hash = sha256(VIDEO)
    if video_hash.upper() != source["video_sha256"].upper():
        raise ValueError("Session05 video differs from the historical baseline")
    OUT.mkdir(parents=True)
    plan = {
        "status": "planned", "created_at_utc": datetime.now(UTC).isoformat(),
        "session": "session05", "model_sha256": sha256(WEIGHTS),
        "video_sha256": video_hash, "confidence": 0.5,
        "label_mapping": dict(enumerate(LABELS)), "frame_preprocessing": "OpenCV BGR to RGB",
        "protocol": "User-requested historical test; frozen settings; no tuning on session05",
        "metric_limit": "Frame coverage is not recall; per-frame object ground truth unavailable",
    }
    (OUT / "protocol.json").write_text(json.dumps(plan, indent=2), encoding="utf-8")
    model = RFDETRSmall(pretrain_weights=str(WEIGHTS), num_classes=3, device="cuda")
    capture = cv2.VideoCapture(str(VIDEO))
    if not capture.isOpened():
        raise RuntimeError("Unable to open session05 video")
    total = 0
    partial = OUT / "detections.partial.jsonl"
    with partial.open("w", encoding="utf-8") as stream:
        while True:
            ok, frame = capture.read()
            if not ok:
                break
            height, width = frame.shape[:2]
            pred = model.predict(cv2.cvtColor(frame, cv2.COLOR_BGR2RGB), threshold=0.5)
            detections = []
            for box, confidence, class_id in zip(pred.xyxy, pred.confidence, pred.class_id):
                category = int(class_id)
                if category not in range(len(LABELS)):
                    raise ValueError(f"Unexpected class index {category} at frame {total}")
                x1, y1, x2, y2 = map(float, box)
                detections.append({"class": LABELS[category], "confidence": float(confidence),
                    "x": (x1 + x2) / 2, "y": (y1 + y2) / 2,
                    "width": x2 - x1, "height": y2 - y1})
            record = {"predictions": {"image": {"width": width, "height": height},
                                      "predictions": detections}}
            stream.write(json.dumps(record, separators=(",", ":")) + "\n")
            total += 1
            if total % 50 == 0:
                print(f"Processed {total} frames", flush=True)
    capture.release()
    if total != 569:
        raise ValueError(f"Expected 569 frames; decoded {total}")
    final = OUT / "detections.jsonl"
    partial.rename(final)
    source.update({"detections": str(final), "detections_sha256": sha256(final).upper(),
                   "run_id": "session05_new_detector_frozen_20261127",
                   "completed_at": datetime.now(UTC).isoformat(),
                   "scope": "new_detector_session05_frozen_test", "status": "completed"})
    (OUT / "manifest.json").write_text(json.dumps(source, indent=2), encoding="utf-8")
    print(f"Completed {total} frames; detections SHA256 {sha256(final)}", flush=True)


if __name__ == "__main__":
    main()
