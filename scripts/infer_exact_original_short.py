"""Run unchanged Roboflow source weights with their original 1-based labels."""
from __future__ import annotations

import json
import os

import cv2
import torch

os.environ.setdefault("HF_HUB_OFFLINE", "1")
os.environ.setdefault("DO_NOT_TRACK", "1")
from infer_combined_model_short import PROTOCOL, ROOT, VIDEO_ID, sha
from rfdetr import RFDETRSmall

WEIGHTS = ROOT / "models/roboflow_existing_rfdetr_small/weights.pt"
EXPECTED = "71f7d65cae32ef0f3175e7dc1134de89607aef9487345a860cf647cfd51351a9"
OUT = ROOT / "outputs/exact_original_short_20261129"
LABELS = {1: "player", 2: "tennis_ball", 3: "tennis_racket"}


def main():
    if OUT.exists():
        raise FileExistsError(f"Refusing to overwrite {OUT}")
    protocol = json.loads(PROTOCOL.read_text(encoding="utf-8"))
    item = protocol["inputs"][VIDEO_ID]
    video = PROTOCOL.parent / item["file"]
    if sha(WEIGHTS) != EXPECTED or sha(video) != item["sha256"]:
        raise ValueError("Model or video hash mismatch")
    cap = cv2.VideoCapture(str(video))
    if not cap.isOpened():
        raise ValueError("Cannot open video")
    expected, fps = int(cap.get(cv2.CAP_PROP_FRAME_COUNT)), float(cap.get(cv2.CAP_PROP_FPS))
    width, height = int(cap.get(cv2.CAP_PROP_FRAME_WIDTH)), int(cap.get(cv2.CAP_PROP_FRAME_HEIGHT))
    if (width, height) != (item["frame_width"], item["frame_height"]) or fps <= 0:
        raise ValueError("Unexpected video geometry or fps")
    model = RFDETRSmall(pretrain_weights=str(WEIGHTS), num_classes=3, device="cuda")
    checkpoint = torch.load(WEIGHTS, map_location="cpu", weights_only=True)["model"]
    loaded = model.model.model.state_dict()
    for key, tensor in checkpoint.items():
        if key not in loaded or not torch.equal(tensor, loaded[key].detach().cpu()):
            raise ValueError(f"Loaded tensor differs from original checkpoint: {key}")
    print(f"Verified {len(checkpoint)} checkpoint tensors unchanged after loading.", flush=True)
    del checkpoint, loaded
    predictor = model.inference(compile=False)
    OUT.mkdir(parents=True)
    path = OUT / "detections.jsonl"
    count, ignored_slot_zero = 0, 0
    try:
        with path.open("x", encoding="utf-8") as stream:
            while True:
                ok, frame = cap.read()
                if not ok:
                    break
                pred = predictor.predict(cv2.cvtColor(frame, cv2.COLOR_BGR2RGB), threshold=.5)
                rows = []
                for box, confidence, class_id in zip(pred.xyxy, pred.confidence, pred.class_id):
                    class_id = int(class_id)
                    if class_id == 0:
                        ignored_slot_zero += 1
                        continue
                    if class_id not in LABELS:
                        raise ValueError(f"Unexpected class {class_id}")
                    x1, y1, x2, y2 = map(float, box)
                    rows.append({"class": LABELS[class_id], "confidence": float(confidence),
                                 "x": (x1+x2)/2, "y": (y1+y2)/2, "width": x2-x1, "height": y2-y1})
                stream.write(json.dumps({"predictions": {"image": {"width": width, "height": height},
                                                        "predictions": rows}}) + "\n")
                count += 1
                if count % 50 == 0:
                    print(f"{VIDEO_ID}: {count}/{expected}", flush=True)
    finally:
        cap.release()
    if count != expected:
        raise ValueError(f"Incomplete video: {count}/{expected}")
    manifest = {"model_sha256": EXPECTED, "video_id": VIDEO_ID, "video_sha256": item["sha256"],
                "fps": fps, "frames": count, "frame_width": width, "frame_height": height,
                "confidence": .5, "labels": LABELS, "ignored_slot_zero": ignored_slot_zero,
                "detections_sha256": sha(path), "inference": "RFDETRSmall.inference(compile=False), CUDA"}
    (OUT / "manifest.json").write_text(json.dumps(manifest, indent=2) + "\n", encoding="utf-8")
    print("Inference complete:", json.dumps(manifest), flush=True)


if __name__ == "__main__":
    main()
