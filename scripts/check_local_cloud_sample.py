"""Compare the app's local Roboflow checkpoint with saved cloud detections.

This is a small technical sample, not an accuracy evaluation or proof of parity.
The script reads historical session05 inputs and does not alter their artifacts.
"""
from __future__ import annotations

import csv
import json
import math
import sys
from pathlib import Path

import cv2

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "src"))
from tennis_ai_coach.config import AppSettings
from tennis_ai_coach.detection.local import LocalDetector


def main() -> None:
    settings = AppSettings()
    video = ROOT / "data/raw/session05.mp4"
    cloud = ROOT / "artifacts/roboflow/session05_external_test/conf50/session05.csv"
    with cloud.open(encoding="utf-8", newline="") as source:
        rows = list(csv.DictReader(source))
    capture = cv2.VideoCapture(str(video))
    if not capture.isOpened():
        raise RuntimeError("Cannot open the historical video")
    detector = LocalDetector(
        ROOT / settings.local_detector_python, ROOT / "scripts/local_detector_worker.py",
        ROOT / settings.local_detector_weights, settings.local_detector_device,
        settings.detector_confidence,
    )
    try:
        print("model:", detector.model_id, flush=True)
        for frame_index in (0, 49, 111, 240, 262):
            capture.set(cv2.CAP_PROP_POS_FRAMES, frame_index)
            ok, frame = capture.read()
            if not ok:
                raise RuntimeError(f"Cannot decode frame {frame_index}")
            detected = detector.predict(frame, frame_index).detections
            ref = json.loads(rows[frame_index]["predictions"])["predictions"]
            print(f"frame {frame_index}:", flush=True)
            for label in ("player", "tennis_ball", "tennis_racket"):
                a = [d for d in detected if d.label == label]
                b = [d for d in ref if d["class"] == label]
                closest = min(
                    (math.hypot(d.x - c["x"], d.y - c["y"]) for d in a for c in b),
                    default=None,
                )
                print(f"  {label}: local={len(a)} cloud={len(b)} nearest_center_px="
                      f"{closest:.1f}" if closest is not None else
                      f"  {label}: local={len(a)} cloud={len(b)} nearest_center_px=n/a", flush=True)
    finally:
        detector.close()
        capture.release()


if __name__ == "__main__":
    main()
