"""Collect comparable local detections for reviewed YouTube videos 01–03.

The edited 01 video is used because its event annotations refer to that file.
Each checkpoint is loaded once; existing outputs are never overwritten.
"""
from __future__ import annotations

import hashlib
import json
import os
import sys
from pathlib import Path

import cv2
import torch

os.environ.setdefault("HF_HUB_OFFLINE", "1")
os.environ.setdefault("DO_NOT_TRACK", "1")
from rfdetr import RFDETRSmall

ROOT = Path(__file__).resolve().parents[1]
OUT = ROOT / "outputs/youtube_01_03_comparison_20261129"
VIDEOS = {
    "01": ROOT / "outputs/continuity_review_20261127/video_01_without_frames_543_545.mp4",
    "02": ROOT / "data/processed/youtube_wall_20s_/video_02_train_blue.mp4",
    "03": ROOT / "data/processed/youtube_wall_20s_/video_03_validation_indoor.mp4",
}
WEIGHTS = {
    "original": ROOT / "models/roboflow_existing_rfdetr_small/weights_zero_based.pt",
    "youtube_trained": ROOT / "outputs/youtube_local_rfdetr_round2/checkpoint_best_total.pth",
}
CLASSES = ("player", "tennis_ball", "tennis_racket")


def sha(path: Path) -> str:
    with path.open("rb") as stream:
        return hashlib.file_digest(stream, "sha256").hexdigest()


def main() -> None:
    device = sys.argv[1] if len(sys.argv) > 1 else "cuda"
    OUT.mkdir(parents=True, exist_ok=True)
    manifest = OUT / "manifest.json"
    if manifest.exists():
        raise FileExistsError(f"Refusing to overwrite {manifest}")
    manifest.write_text(json.dumps({"device": device, "confidence": .5,
        "videos": {k: {"path": str(v.relative_to(ROOT)), "sha256": sha(v)} for k, v in VIDEOS.items()},
        "weights": {k: {"path": str(v.relative_to(ROOT)), "sha256": sha(v)} for k, v in WEIGHTS.items()},
    }, indent=2) + "\n", encoding="utf-8")
    for model_name, weights in WEIGHTS.items():
        print(f"Loading {model_name}", flush=True)
        model = RFDETRSmall(pretrain_weights=str(weights), num_classes=3, device=device)
        predictor = model.inference(compile=False)
        del model
        for name, video in VIDEOS.items():
            capture = cv2.VideoCapture(str(video))
            if not capture.isOpened():
                raise RuntimeError(f"Cannot open {video}")
            count = 0
            with (OUT / f"{model_name}_{name}.jsonl").open("x", encoding="utf-8") as stream:
                while True:
                    ok, frame = capture.read()
                    if not ok:
                        break
                    height, width = frame.shape[:2]
                    pred = predictor.predict(cv2.cvtColor(frame, cv2.COLOR_BGR2RGB), threshold=.5)
                    rows = []
                    for box, confidence, class_id in zip(pred.xyxy, pred.confidence, pred.class_id):
                        category = int(class_id)
                        if category not in range(len(CLASSES)):
                            raise ValueError(f"Unexpected class {category}")
                        x1, y1, x2, y2 = map(float, box)
                        rows.append({"class": CLASSES[category], "confidence": float(confidence),
                                     "x": (x1+x2)/2, "y": (y1+y2)/2,
                                     "width": x2-x1, "height": y2-y1})
                    stream.write(json.dumps({"predictions": {"image": {"width": width, "height": height},
                                                              "predictions": rows}}) + "\n")
                    count += 1
                    if count % 100 == 0:
                        print(f"{model_name} {name}: {count}", flush=True)
            capture.release()
            print(f"Finished {model_name} {name}: {count}", flush=True)
        del predictor
        if device == "cuda":
            torch.cuda.empty_cache()


if __name__ == "__main__":
    main()
