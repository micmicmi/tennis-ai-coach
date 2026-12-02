"""Train two matched arms sequentially; never evaluate or select on session05."""

from __future__ import annotations

import json
from datetime import UTC, datetime
from pathlib import Path

import train_youtube_local as training

ROOT = Path(__file__).resolve().parents[1]
OUT = ROOT / "outputs/youtube_ablation_v1"
ARMS = {
    "original_only": ROOT / "data/processed/youtube_ablation_original_v1",
    "original_plus_youtube": ROOT / "data/processed/youtube_round_combined_v1",
}


def main() -> None:
    if OUT.exists():
        raise FileExistsError(f"Refusing to overwrite {OUT}")
    OUT.mkdir(parents=True)
    protocol = {
        "created_at_utc": datetime.now(UTC).isoformat(),
        "weights_sha256": training.EXPECTED_HASH,
        "dataset_manifests_sha256": {name: training.hashlib.sha256(
            (dataset / "manifest.json").read_bytes()).hexdigest() for name, dataset in ARMS.items()},
        "training": {"epochs": 20, "batch_size": 1, "grad_accum_steps": 4,
                     "lr": 0.00005, "lr_encoder": 0.000005, "seed": 42,
                     "early_stopping_patience": 5},
        "validation": "same 48 images in both arms; used to select checkpoint",
        "test": "session05 after both checkpoints are frozen; previously observed historical test",
        "limitations": "Different dataset sizes give different optimizer steps per epoch; one seed is not statistical proof.",
    }
    (OUT / "protocol.json").write_text(json.dumps(protocol, indent=2) + "\n", encoding="utf-8")
    for name, dataset in ARMS.items():
        print(f"Starting {name}", flush=True)
        training.DATASET = dataset
        training.OUTPUT = OUT / name
        training.main()
        print(f"Completed {name}", flush=True)
    print("Both models trained. Freeze both checkpoints before the session05 evaluation.", flush=True)


if __name__ == "__main__":
    main()
