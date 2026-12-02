"""Convert the locally approved COCO boxes to a source-separated YOLO dataset.

All three labelled YouTube clips are in train; the original session03 images
are validation. Previously reserved session04 and session05 are not used.
The script does not change or delete its input dataset.
"""
from __future__ import annotations

import hashlib
import json
import math
import shutil
from collections import Counter, defaultdict
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
SOURCE = ROOT / "data/processed/youtube_round_combined_v1"
TARGET = ROOT / "data/processed/yolo_3youtube_v1"


def sha(path: Path) -> str:
    with path.open("rb") as stream:
        return hashlib.file_digest(stream, "sha256").hexdigest()


def main() -> None:
    if TARGET.exists():
        raise FileExistsError(f"Refusing to overwrite {TARGET}")
    source_data = {}
    plan = []
    for source_split in ("train", "valid"):
        source_dir = SOURCE / source_split
        annotations = source_dir / "_annotations.coco.json"
        data = json.loads(annotations.read_text(encoding="utf-8"))
        category_map = {c["id"]: c["name"] for c in data["categories"]}
        if category_map != {1: "player", 2: "tennis_ball", 3: "tennis_racket"}:
            raise ValueError(f"Unexpected categories: {category_map}")
        source_data[source_split] = sha(annotations)
        by_image = defaultdict(list)
        for annotation in data["annotations"]:
            by_image[annotation["image_id"]].append(annotation)
        known_ids = {item["id"] for item in data["images"]}
        if len(known_ids) != len(data["images"]) or set(by_image) - known_ids:
            raise ValueError("Duplicate image IDs or annotations referring to missing images")
        for image in data["images"]:
            filename = image["file_name"]
            if Path(filename).name != filename:
                raise ValueError("Input images must use plain file names")
            target_split = "val" if filename.startswith("legacy_session03_") else "train"
            if source_split == "valid" and target_split == "train" and not filename.startswith("youtube_video_03_"):
                raise ValueError(f"Unknown validation source: {filename}")
            if source_split == "train" and target_split != "train":
                raise ValueError(f"Unexpected image source: {filename}")
            width, height = int(image["width"]), int(image["height"])
            file_path = source_dir / filename
            if width <= 0 or height <= 0 or not file_path.is_file():
                raise ValueError(f"Invalid input image: {file_path}")
            labels = []
            for ann in by_image[image["id"]]:
                cat = ann["category_id"]
                x, y, w, h = map(float, ann["bbox"])
                if cat not in category_map or not all(math.isfinite(v) for v in (x, y, w, h)):
                    raise ValueError(f"Invalid category or coordinates in {filename}")
                if w <= 0 or h <= 0 or x < 0 or y < 0 or x+w > width+1e-5 or y+h > height+1e-5:
                    raise ValueError(f"Box outside image: {filename}")
                labels.append(f"{cat-1} {(x+w/2)/width:.8f} {(y+h/2)/height:.8f} {w/width:.8f} {h/height:.8f}")
            plan.append({"input": file_path, "filename": filename, "split": target_split,
                         "labels": labels, "sha256": sha(file_path)})
    names = [x["filename"].casefold() for x in plan]
    stems = [Path(x["filename"]).stem.casefold() for x in plan]
    if len(names) != len(set(names)) or len(stems) != len(set(stems)):
        raise ValueError("Input names or label stems collide")
    train_hashes = {x["sha256"] for x in plan if x["split"] == "train"}
    val_hashes = {x["sha256"] for x in plan if x["split"] == "val"}
    if train_hashes & val_hashes:
        raise ValueError("Identical images appear in both train and validation")
    for item in plan:
        images = TARGET / "images" / item["split"]
        labels = TARGET / "labels" / item["split"]
        images.mkdir(parents=True, exist_ok=True)
        labels.mkdir(parents=True, exist_ok=True)
        shutil.copy2(item["input"], images / item["filename"])
        (labels / f"{Path(item['filename']).stem}.txt").write_text(
            "\n".join(item["labels"]) + ("\n" if item["labels"] else ""), encoding="utf-8")
    dataset_yaml = (f"path: '{TARGET.as_posix()}'\ntrain: images/train\nval: images/val\n"
                    "names:\n  0: player\n  1: tennis_ball\n  2: tennis_racket\n")
    (TARGET / "dataset.yaml").write_text(dataset_yaml, encoding="utf-8")
    counts = {split: {"images": sum(x["split"] == split for x in plan),
                      "boxes": dict(Counter(line.split()[0] for x in plan if x["split"] == split
                                            for line in x["labels"]))} for split in ("train", "val")}
    manifest = {"source_annotation_sha256": source_data, "counts": counts,
                "split_policy": "YouTube 01–03 and original sessions 01, 02, 06 train; session03 validation; session04/05 excluded",
                "limitations": "Existing sparse box labels; no review of missing boxes; no claim of independent test.",
                "images": [{"file": x["filename"], "source": str(x["input"].relative_to(ROOT)),
                            "split": x["split"], "sha256": x["sha256"], "box_count": len(x["labels"])} for x in plan]}
    (TARGET / "manifest.json").write_text(json.dumps(manifest, indent=2) + "\n", encoding="utf-8")
    print(json.dumps(counts, indent=2))


if __name__ == "__main__":
    main()
