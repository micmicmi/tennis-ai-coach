"""Train an isolated YOLO11n research model; does not change the application."""
from __future__ import annotations

import hashlib
import json
import os
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
VENDOR = ROOT / "outputs/yolo_local_vendor"
DATASET = ROOT / "data/processed/yolo_3youtube_v1"
WEIGHTS = ROOT / "models/yolo11n_research/yolo11n.pt"
OUTPUT = ROOT / "outputs/yolo_3youtube_v1"
os.environ["YOLO_CONFIG_DIR"] = str(ROOT / "outputs/yolo_config")
os.environ["WANDB_DISABLED"] = "true"
os.environ["HF_HUB_OFFLINE"] = "1"
sys.path.insert(0, str(VENDOR))


def sha(path: Path) -> str:
    with path.open("rb") as stream:
        return hashlib.file_digest(stream, "sha256").hexdigest()


def main() -> None:
    if OUTPUT.exists():
        raise FileExistsError(f"Refusing to overwrite {OUTPUT}")
    for path in (DATASET / "dataset.yaml", DATASET / "manifest.json", WEIGHTS, VENDOR / "ultralytics"):
        if not path.exists():
            raise FileNotFoundError(path)
    # Disable callbacks before importing the training framework.
    settings_path = ROOT / "outputs/yolo_config/Ultralytics/settings.json"
    settings = json.loads(settings_path.read_text(encoding="utf-8"))
    for key in ("sync", "clearml", "comet", "dvc", "hub", "mlflow", "neptune", "raytune", "tensorboard", "wandb"):
        settings[key] = False
    settings_path.write_text(json.dumps(settings, indent=2) + "\n", encoding="utf-8")
    import torch
    import ultralytics
    from ultralytics import YOLO

    if not torch.cuda.is_available():
        raise RuntimeError("CUDA is unavailable; no slow CPU fallback will be started automatically")
    settings = {"epochs": 40, "patience": 10, "batch": 4, "imgsz": 640,
                "device": 0, "workers": 0, "seed": 42, "deterministic": True,
                "amp": False, "plots": False, "cache": False, "save": True}
    OUTPUT.mkdir(parents=True)
    provenance = {"model": "YOLO11n pretrained COCO", "initial_weights_sha256": sha(WEIGHTS),
        "dataset_manifest_sha256": sha(DATASET / "manifest.json"), "dataset_yaml_sha256": sha(DATASET / "dataset.yaml"),
        "ultralytics_version": ultralytics.__version__, "torch_version": torch.__version__,
        "gpu": torch.cuda.get_device_name(0), "settings": settings,
        "limitations": "Research training; validation is session03, not a new independent test. Sparse labels. App unchanged."}
    (OUTPUT / "training_manifest.json").write_text(json.dumps(provenance, indent=2) + "\n", encoding="utf-8")
    model = YOLO(str(WEIGHTS))
    model.train(data=str(DATASET / "dataset.yaml"), project=str(OUTPUT), name="run", exist_ok=False, **settings)
    best = OUTPUT / "run/weights/best.pt"
    if not best.is_file():
        raise RuntimeError("Training ended without a best checkpoint")
    (OUTPUT / "completed.json").write_text(json.dumps({"best_sha256": sha(best),
        "best_checkpoint": str(best.relative_to(ROOT))}, indent=2) + "\n", encoding="utf-8")
    print(f"Finished training: {best}", flush=True)


if __name__ == "__main__":
    main()
