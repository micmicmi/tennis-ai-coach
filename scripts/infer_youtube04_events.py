"""Run a frozen RF-DETR checkpoint over YouTube 04 without event labels."""

import json
import sys
from pathlib import Path

import cv2
import torch
from rfdetr import RFDETRSmall

ROOT = Path(__file__).resolve().parents[1]
VIDEO = ROOT / "data/processed/youtube_wall_20s_/video_04_test_target.mp4"
CLASSES = ("player", "tennis_ball", "tennis_racket")


def main() -> None:
    weights, output, device = Path(sys.argv[1]), Path(sys.argv[2]), sys.argv[3]
    video = Path(sys.argv[4]) if len(sys.argv) > 4 else VIDEO
    if device == "cpu":
        torch.set_num_threads(2)
    model = RFDETRSmall(pretrain_weights=str(weights), num_classes=3, device=device)
    capture = cv2.VideoCapture(str(video))
    if not capture.isOpened():
        raise RuntimeError("Unable to open YouTube 04")
    count = 0
    with output.open("x", encoding="utf-8") as stream:
        while True:
            ok, frame = capture.read()
            if not ok:
                break
            height, width = frame.shape[:2]
            pred = model.predict(cv2.cvtColor(frame, cv2.COLOR_BGR2RGB), threshold=0.5)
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
                print(f"{output.stem}: {count} frames", flush=True)
    capture.release()


if __name__ == "__main__":
    main()
