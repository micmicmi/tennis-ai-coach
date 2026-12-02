"""Fine-tune the existing detector on the frozen local YouTube round split."""

from __future__ import annotations

import hashlib
import json
import os
from pathlib import Path

import torch
from rfdetr import RFDETRSmall

ROOT = Path(__file__).resolve().parents[1]
DATASET = ROOT / "data/processed/youtube_round_combined_v1"
WEIGHTS = ROOT / "models/roboflow_existing_rfdetr_small/weights_zero_based.pt"
OUTPUT = ROOT / "outputs/youtube_local_rfdetr_round2"
EXPECTED_HASH = "5a032fae8cf3c4ab49d9a37df41142a314c40e9c2df9e8888f0dd0dac3aa868f"


def main() -> None:
    os.environ.setdefault("HF_HUB_OFFLINE", "1")
    os.environ.setdefault("DO_NOT_TRACK", "1")
    if OUTPUT.exists():
        raise FileExistsError(f"Refusing to overwrite existing run: {OUTPUT}")
    if hashlib.sha256(WEIGHTS.read_bytes()).hexdigest() != EXPECTED_HASH:
        raise ValueError("The starting weights do not match their recorded hash")
    manifest = json.loads((DATASET / "manifest.json").read_text(encoding="utf-8"))
    for split in ("train", "valid"):
        ann = DATASET / split / "_annotations.coco.json"
        digest = hashlib.sha256(ann.read_bytes()).hexdigest()
        if digest != manifest["summary"][split]["annotations_sha256"]:
            raise ValueError(f"Dataset annotations changed: {split}")
    for source in manifest["sources"]:
        image = DATASET / source["split"] / source["output"]
        if hashlib.sha256(image.read_bytes()).hexdigest() != source["sha256"]:
            raise ValueError(f"Dataset image changed: {image}")
    if not torch.cuda.is_available():
        raise RuntimeError("CUDA is not available; refusing to start a CPU training run")
    checkpoint = torch.load(WEIGHTS, map_location="cpu", weights_only=True)
    model = RFDETRSmall(
        pretrain_weights=str(WEIGHTS), num_classes=3, gradient_checkpointing=True, device="cuda"
    )
    loaded = model.model.model.state_dict()
    for key, tensor in checkpoint["model"].items():
        if key not in loaded or not torch.equal(tensor, loaded[key].detach().cpu()):
            raise ValueError(f"Starting model tensor does not match original checkpoint: {key}")
    del checkpoint, loaded
    print("Verified remapped trained weights and dataset annotations; starting training.", flush=True)
    model.train(
        dataset_dir=str(DATASET), output_dir=str(OUTPUT), device="cuda",
        epochs=20, batch_size=1, grad_accum_steps=4, num_workers=0,
        lr=0.00005, lr_encoder=0.000005, seed=42,
        multi_scale=False, early_stopping=True, early_stopping_patience=5,
        checkpoint_interval=5, tensorboard=False, run_test=False,
    )


if __name__ == "__main__":
    main()
