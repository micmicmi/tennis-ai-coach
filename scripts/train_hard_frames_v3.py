"""Train RF-DETR Small v3 locally from exact original Roboflow weights on youtube_hard_frames_combined_v3."""
from __future__ import annotations

import argparse
import hashlib
import json
import os
from pathlib import Path

import torch

os.environ.setdefault("HF_HUB_OFFLINE", "1")
os.environ.setdefault("DO_NOT_TRACK", "1")
from rfdetr import RFDETRSmall
from rfdetr import training as training_module
from rfdetr.datasets import coco as coco_dataset

ROOT = Path(__file__).resolve().parents[1]
DATASET = ROOT / "data/processed/youtube_hard_frames_combined_v3"
MANIFEST = ROOT / "data/manifests/youtube_hard_frames_combined_v3_manifest.json"
WEIGHTS = ROOT / "models/roboflow_existing_rfdetr_small/weights.pt"
EXPECTED_HASH = "71f7d65cae32ef0f3175e7dc1134de89607aef9487345a860cf647cfd51351a9"
CLASS_MAP = {1: 1, 2: 2, 3: 3}
OriginalCocoDetection = coco_dataset.CocoDetection
OriginalTrainingModule = training_module.RFDETRModelModule


class OneBasedCocoDetection(OriginalCocoDetection):
    """Preserve original 1-based category slots 1, 2, 3 for train and validation."""

    def __init__(self, *args, **kwargs):
        if not kwargs.get("remap_category_ids") or kwargs.get("include_keypoints"):
            raise ValueError("Unexpected dataset configuration for one-based training")
        kwargs["cat2label"] = CLASS_MAP
        super().__init__(*args, **kwargs)
        if self.cat2label != CLASS_MAP or self.label2cat != CLASS_MAP:
            raise ValueError("Dataset category mapping was not preserved")
        print("Verified dataset category mapping:", self.cat2label, flush=True)


class VerifiedTrainingModule(OriginalTrainingModule):
    """Verify every tensor in the fresh Lightning training module matches source weights."""

    def __init__(self, *args, **kwargs):
        super().__init__(*args, **kwargs)
        checkpoint = torch.load(WEIGHTS, map_location="cpu", weights_only=True)["model"]
        loaded = self.model.state_dict()
        for key, tensor in checkpoint.items():
            if key not in loaded or not torch.equal(tensor, loaded[key].detach().cpu()):
                raise ValueError(f"Training module differs from original checkpoint: {key}")
        if self.criterion.num_classes != 4 or loaded["class_embed.bias"].shape[0] != 4:
            raise ValueError("Training criterion or head does not support original slots 1,2,3")
        print(f"Verified all {len(checkpoint)} tensors in training module and 4 output slots.", flush=True)


def digest(path: Path) -> str:
    """Return lowercase SHA256 hex digest of a file."""
    with path.open("rb") as stream:
        return hashlib.file_digest(stream, "sha256").hexdigest()


def verify_inputs() -> dict:
    """Verify source weights, dataset annotations, and every image SHA256 against manifest."""
    if digest(WEIGHTS) != EXPECTED_HASH:
        raise ValueError("Source weights differ from exact original Roboflow checkpoint")
    manifest = json.loads(MANIFEST.read_text(encoding="utf-8"))
    for split in ("train", "valid"):
        ann_path = DATASET / split / "_annotations.coco.json"
        if digest(ann_path) != manifest["splits"][split]["annotations_sha256"]:
            raise ValueError(f"Dataset annotations changed: {split}")
        annotations = json.loads(ann_path.read_text(encoding="utf-8"))
        if {c["id"]: c["name"] for c in annotations["categories"]} != {
            1: "player",
            2: "tennis_ball",
            3: "tennis_racket",
        }:
            raise ValueError("Unexpected class labels")
    for item in manifest["files"]:
        img_path = DATASET / item["split"] / item["file_name"]
        if digest(img_path) != item["sha256"]:
            raise ValueError(f"Dataset image changed: {img_path}")
    return manifest


def main() -> None:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--mode", choices=("preflight", "train"), default="train")
    args = parser.parse_args()

    output = ROOT / f"outputs/exact_original_hard_frames_v3_{args.mode}_20261214"
    if output.exists():
        raise FileExistsError(f"Refusing to overwrite {output}")

    verify_inputs()
    if not torch.cuda.is_available():
        raise RuntimeError("CUDA unavailable; refusing CPU training")

    checkpoint = torch.load(WEIGHTS, map_location="cpu", weights_only=True)["model"]
    model = RFDETRSmall(
        pretrain_weights=str(WEIGHTS),
        num_classes=3,
        gradient_checkpointing=True,
        device="cuda",
    )
    loaded = model.model.model.state_dict()
    if loaded["class_embed.bias"].shape[0] != 4:
        raise ValueError("Original four classifier slots are not available")
    for key, tensor in checkpoint.items():
        if key not in loaded or not torch.equal(tensor, loaded[key].detach().cpu()):
            raise ValueError(f"Loaded tensor differs from original checkpoint: {key}")
    print(f"Verified all {len(checkpoint)} original tensors; class slots 1,2,3.", flush=True)
    del checkpoint, loaded

    output.mkdir(parents=True)
    epochs = 1 if args.mode == "preflight" else 20
    info = {
        "starting_weights": WEIGHTS.relative_to(ROOT).as_posix(),
        "starting_weights_sha256": EXPECTED_HASH,
        "dataset": DATASET.relative_to(ROOT).as_posix(),
        "dataset_manifest": MANIFEST.relative_to(ROOT).as_posix(),
        "dataset_manifest_sha256": digest(MANIFEST),
        "category_to_model_slot": CLASS_MAP,
        "mode": args.mode,
        "epochs": epochs,
        "training": {
            "batch_size": 1,
            "grad_accum_steps": 4,
            "lr": 0.00005,
            "lr_encoder": 0.000005,
            "seed": 42,
            "multi_scale": False,
            "early_stopping": True,
            "early_stopping_patience": 5,
        },
        "inference_warning": "Outputs use class indices 1,2,3; slot 0 is not a class.",
    }
    (output / "source_protocol.json").write_text(json.dumps(info, indent=2) + "\n", encoding="utf-8")

    coco_dataset.CocoDetection = OneBasedCocoDetection
    training_module.RFDETRModelModule = VerifiedTrainingModule
    try:
        model.train(
            dataset_dir=str(DATASET),
            output_dir=str(output),
            device="cuda",
            epochs=epochs,
            batch_size=1,
            grad_accum_steps=4,
            num_workers=0,
            lr=0.00005,
            lr_encoder=0.000005,
            seed=42,
            multi_scale=False,
            early_stopping=True,
            early_stopping_patience=5,
            checkpoint_interval=5,
            tensorboard=False,
            run_test=False,
        )
    finally:
        coco_dataset.CocoDetection = OriginalCocoDetection
        training_module.RFDETRModelModule = OriginalTrainingModule


if __name__ == "__main__":
    main()
