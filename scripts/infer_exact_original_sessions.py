"""Run exact original 1-based checkpoint on sessions 01–03, without cloud."""
from __future__ import annotations

import json
import os

import cv2
import torch

os.environ.setdefault("HF_HUB_OFFLINE", "1")
os.environ.setdefault("DO_NOT_TRACK", "1")
from infer_exact_original_short import EXPECTED, LABELS, ROOT, WEIGHTS, sha
from rfdetr import RFDETRSmall

OUT = ROOT / "outputs/exact_original_sessions_20261129"


def main():
    if OUT.exists():
        raise FileExistsError(f"Refusing to overwrite {OUT}")
    if sha(WEIGHTS) != EXPECTED:
        raise ValueError("Original model hash mismatch")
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
    summary = {"model_sha256": EXPECTED, "label_slots": LABELS, "confidence": .5, "videos": {}}
    for name in ("session01", "session02", "session03"):
        video = ROOT / "data/raw" / f"{name}.mp4"
        label_path = ROOT / "data/annotations" / f"{name}.annotations.v2.json"
        labels = json.loads(label_path.read_text(encoding="utf-8"))
        if sha(video).lower() != labels["video_sha256"].lower():
            raise ValueError(f"Video hash mismatch: {name}")
        cap = cv2.VideoCapture(str(video))
        if not cap.isOpened():
            raise ValueError(f"Cannot open {name}")
        expected, fps = int(cap.get(cv2.CAP_PROP_FRAME_COUNT)), float(cap.get(cv2.CAP_PROP_FPS))
        width, height = int(cap.get(cv2.CAP_PROP_FRAME_WIDTH)), int(cap.get(cv2.CAP_PROP_FRAME_HEIGHT))
        path = OUT / f"{name}.jsonl"
        count, ignored = 0, 0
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
                            ignored += 1
                            continue
                        if class_id not in LABELS:
                            raise ValueError(f"Unexpected class {class_id}")
                        x1, y1, x2, y2 = map(float, box)
                        rows.append({"class": LABELS[class_id], "confidence": float(confidence),
                                     "x": (x1+x2)/2, "y": (y1+y2)/2, "width": x2-x1, "height": y2-y1})
                    stream.write(json.dumps({"predictions": {"image": {"width": width, "height": height},
                                                            "predictions": rows}}) + "\n")
                    count += 1
                    if count % 200 == 0:
                        print(f"{name}: {count}/{expected}", flush=True)
        finally:
            cap.release()
        if count != expected or count != labels["total_frames"]:
            raise ValueError(f"Incomplete video: {name} {count}/{expected}")
        summary["videos"][name] = {"video_sha256": sha(video), "detections_sha256": sha(path),
                                   "frames": count, "fps": fps, "ignored_slot_zero": ignored}
        print(name, "completed", flush=True)
    (OUT / "manifest.json").write_text(json.dumps(summary, indent=2) + "\n", encoding="utf-8")


if __name__ == "__main__":
    main()
