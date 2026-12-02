"""Infer the original-data-plus-YouTube RF-DETR on one additional short locally."""
from __future__ import annotations

import hashlib
import json
import os
from pathlib import Path

import cv2

os.environ.setdefault("HF_HUB_OFFLINE", "1")
os.environ.setdefault("DO_NOT_TRACK", "1")
from rfdetr import RFDETRSmall

ROOT = Path(__file__).resolve().parents[1]
WEIGHTS = ROOT / "outputs/youtube_local_rfdetr_round2/checkpoint_best_total.pth"
PROTOCOL = ROOT / "data/incoming/youtube_20261129_new/diagnostic_protocol.json"
OUT = ROOT / "outputs/combined_model_requested_check_20261129"
VIDEO_ID = "ATrguZby6H4"
EXPECTED_MODEL_SHA = "595f07e5fc15061b34a242e99bd46af150b2d223e445e1647a66f778b206b2e2"
CLASSES = ("player", "tennis_ball", "tennis_racket")


def sha(path):
    with path.open("rb") as stream:
        return hashlib.file_digest(stream, "sha256").hexdigest()


def main():
    if OUT.exists():
        raise FileExistsError(f"Refusing to overwrite {OUT}")
    protocol = json.loads(PROTOCOL.read_text(encoding="utf-8"))
    item = protocol["inputs"][VIDEO_ID]
    video = PROTOCOL.parent / item["file"]
    if sha(WEIGHTS) != EXPECTED_MODEL_SHA or sha(video) != item["sha256"]:
        raise ValueError("Model or video hash mismatch")
    cap = cv2.VideoCapture(str(video))
    if not cap.isOpened():
        raise ValueError("Cannot open video")
    count_expected, fps = int(cap.get(cv2.CAP_PROP_FRAME_COUNT)), float(cap.get(cv2.CAP_PROP_FPS))
    width, height = int(cap.get(cv2.CAP_PROP_FRAME_WIDTH)), int(cap.get(cv2.CAP_PROP_FRAME_HEIGHT))
    if (width, height) != (item["frame_width"], item["frame_height"]) or fps <= 0:
        raise ValueError("Unexpected dimensions or frame rate")
    model = RFDETRSmall(pretrain_weights=str(WEIGHTS), num_classes=3, device="cuda")
    predictor = model.inference(compile=False)
    OUT.mkdir(parents=True)
    path = OUT / "short_detections.jsonl"
    count = 0
    try:
        with path.open("x", encoding="utf-8") as stream:
            while True:
                ok, frame = cap.read()
                if not ok:
                    break
                pred = predictor.predict(cv2.cvtColor(frame, cv2.COLOR_BGR2RGB), threshold=.5)
                rows = []
                for box, confidence, class_id in zip(pred.xyxy, pred.confidence, pred.class_id):
                    category = int(class_id)
                    if category not in range(len(CLASSES)):
                        raise ValueError(f"Unexpected class {category}")
                    x1, y1, x2, y2 = map(float, box)
                    rows.append({"class": CLASSES[category], "confidence": float(confidence),
                                 "x": (x1 + x2) / 2, "y": (y1 + y2) / 2,
                                 "width": x2 - x1, "height": y2 - y1})
                stream.write(json.dumps({"predictions": {"image": {"width": width, "height": height},
                                                        "predictions": rows}}) + "\n")
                count += 1
                if count % 50 == 0:
                    print(f"{VIDEO_ID}: {count}/{count_expected}", flush=True)
    finally:
        cap.release()
    if count != count_expected:
        raise ValueError(f"Incomplete video: {count}/{count_expected}")
    manifest = {"model_sha256": EXPECTED_MODEL_SHA, "model": "RF-DETR trained on original data plus YouTube",
                "video_id": VIDEO_ID, "video_sha256": item["sha256"], "fps": fps, "frames": count,
                "frame_width": width, "frame_height": height, "confidence": .5,
                "detections_sha256": sha(path), "inference": "RFDETRSmall.inference(compile=False), CUDA"}
    (OUT / "manifest.json").write_text(json.dumps(manifest, indent=2) + "\n", encoding="utf-8")
    print("Inference complete:", json.dumps(manifest), flush=True)


if __name__ == "__main__":
    main()
