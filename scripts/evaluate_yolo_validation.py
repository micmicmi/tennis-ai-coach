"""Save per-class YOLO metrics on the training-time validation images."""
from __future__ import annotations

import hashlib
import json
import os
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
TRAIN = ROOT / "outputs/yolo_3youtube_v1"
DATASET = ROOT / "data/processed/yolo_3youtube_v1/dataset.yaml"
OUTPUT = TRAIN / "validation_per_class.json"
os.environ["YOLO_CONFIG_DIR"] = str(ROOT / "outputs/yolo_config")
os.environ["WANDB_DISABLED"] = "true"
os.environ["HF_HUB_OFFLINE"] = "1"
sys.path.insert(0, str(ROOT / "outputs/yolo_local_vendor"))


def main() -> None:
    if OUTPUT.exists():
        raise FileExistsError(f"Refusing to overwrite {OUTPUT}")
    completion = json.loads((TRAIN / "completed.json").read_text(encoding="utf-8"))
    weights = ROOT / completion["best_checkpoint"]
    with weights.open("rb") as stream:
        digest = hashlib.file_digest(stream, "sha256").hexdigest()
    if digest != completion["best_sha256"]:
        raise ValueError("Checkpoint changed after training")
    from ultralytics import YOLO

    metrics = YOLO(str(weights)).val(data=str(DATASET), split="val", imgsz=640, batch=4,
        device=0, workers=0, plots=False, project=str(TRAIN), name="validation", exist_ok=False)
    per_class = {str(metrics.names[int(idx)]): {"ap50": float(metrics.box.ap50[i]),
        "precision": float(metrics.box.p[i]), "recall": float(metrics.box.r[i])}
        for i, idx in enumerate(metrics.box.ap_class_index)}
    result = {"checkpoint_sha256": digest, "images": 38,
        "scope": "session03 validation used during training; not an independent test",
        "map50": float(metrics.box.map50), "map50_95": float(metrics.box.map),
        "per_class": per_class,
        "note": "Ultralytics validation metrics at its validation settings; event accuracy is not measured."}
    OUTPUT.write_text(json.dumps(result, indent=2) + "\n", encoding="utf-8")
    print(json.dumps(result, indent=2), flush=True)


if __name__ == "__main__":
    main()
