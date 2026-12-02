"""Align a legacy one-based RF-DETR classifier with the current zero-based dataset."""

from __future__ import annotations

import hashlib
from pathlib import Path

import torch

ROOT = Path(__file__).resolve().parents[1]
SOURCE = ROOT / "models/roboflow_existing_rfdetr_small/weights.pt"
TARGET = ROOT / "models/roboflow_existing_rfdetr_small/weights_zero_based.pt"
SOURCE_SHA256 = "71f7d65cae32ef0f3175e7dc1134de89607aef9487345a860cf647cfd51351a9"


def main() -> None:
    if TARGET.exists():
        raise FileExistsError(f"Refusing to overwrite {TARGET}")
    if hashlib.sha256(SOURCE.read_bytes()).hexdigest() != SOURCE_SHA256:
        raise ValueError("Source checkpoint hash differs from the recorded download")
    checkpoint = torch.load(SOURCE, map_location="cpu", weights_only=True)
    changed = []
    for key, tensor in checkpoint["model"].items():
        if "class_embed" in key:
            if tensor.shape[0] != 4:
                raise ValueError(f"Unexpected classifier shape: {key} {tensor.shape}")
            checkpoint["model"][key] = tensor[[1, 2, 3, 0]].clone()
            changed.append(key)
    if len(changed) != 28:
        raise ValueError(f"Unexpected classifier tensor count: {len(changed)}")
    torch.save(checkpoint, TARGET)
    print("Remapped classifier tensors:", len(changed))
    print("Output SHA256:", hashlib.sha256(TARGET.read_bytes()).hexdigest())


if __name__ == "__main__":
    main()
