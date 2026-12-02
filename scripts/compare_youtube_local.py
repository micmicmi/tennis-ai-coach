"""Compare the existing and fine-tuned detector on the validation split only."""

from __future__ import annotations

import json
import os
import shutil
from pathlib import Path

from rfdetr import RFDETRSmall

ROOT = Path(__file__).resolve().parents[1]
DATA = ROOT / "data/processed/youtube_round_combined_v1"
OUT = ROOT / "outputs/youtube_local_rfdetr_round2"
BASE = ROOT / "models/roboflow_existing_rfdetr_small/weights_zero_based.pt"


def youtube_validation() -> Path:
    target = OUT / "youtube_validation_only"
    for split in ("train", "valid"):
        (target / split).mkdir(parents=True, exist_ok=True)
    shutil.copy2(DATA / "train/_annotations.coco.json", target / "train/_annotations.coco.json")
    annotations = json.loads((DATA / "valid/_annotations.coco.json").read_text(encoding="utf-8"))
    annotations["images"] = [
        image for image in annotations["images"] if image["file_name"].startswith("youtube_video_03_")
    ]
    if len(annotations["images"]) != 10:
        raise ValueError("Unexpected number of YouTube validation images")
    ids = {image["id"] for image in annotations["images"]}
    annotations["annotations"] = [a for a in annotations["annotations"] if a["image_id"] in ids]
    for image in annotations["images"]:
        shutil.copy2(DATA / "valid" / image["file_name"], target / "valid" / image["file_name"])
    (target / "valid/_annotations.coco.json").write_text(json.dumps(annotations), encoding="utf-8")
    return target


def main() -> None:
    os.environ.setdefault("HF_HUB_OFFLINE", "1")
    os.environ.setdefault("DO_NOT_TRACK", "1")
    candidate = OUT / "checkpoint_best_total.pth"
    if not candidate.is_file():
        raise FileNotFoundError("Finished training checkpoint is missing")
    result_path = OUT / "validation_comparison.json"
    if result_path.exists():
        raise FileExistsError(f"Refusing to overwrite: {result_path}")
    youtube_data = youtube_validation()
    results = {}
    for label, weights in (("existing", BASE), ("candidate", candidate)):
        model = RFDETRSmall(pretrain_weights=str(weights), num_classes=3, device="cuda")
        results[label] = {}
        for split_name, directory in (("combined", DATA), ("youtube_03", youtube_data)):
            results[label][split_name] = model.evaluate(
                split="val", dataset_dir=str(directory), device="cuda", batch_size=1,
                num_workers=0, multi_scale=False, use_ema=False, log_per_class_metrics=True,
                tensorboard=False, run_test=False,
            )
        del model
    result_path.write_text(json.dumps(results, indent=2, ensure_ascii=False), encoding="utf-8")
    print(f"Saved validation comparison to {result_path}", flush=True)


if __name__ == "__main__":
    main()
