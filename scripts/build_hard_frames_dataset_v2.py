"""Build versioned local COCO dataset v2 combining youtube_round_combined_v1 with 37 approved hard frames."""

from __future__ import annotations

import hashlib
import json
import shutil
from collections import Counter
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
BASE_DATASET = ROOT / "data/processed/youtube_round_combined_v1"
HARD_PROGRESS = ROOT / "data/annotations/youtube_hard_frames_v1/annotation_progress.json"
DESTINATION = ROOT / "data/processed/youtube_hard_frames_combined_v2"
MANIFEST_OUT = ROOT / "data/manifests/youtube_hard_frames_combined_v2_manifest.json"
INDEPENDENT_TEST_VIDEO = ROOT / "data/incoming/youtube_additional/youtube_07.mp4"
CATEGORIES = {1: "player", 2: "tennis_ball", 3: "tennis_racket"}
ALLOWED_HARD_VIDEOS = {"train": {"youtube_01", "youtube_02"}, "valid": {"youtube_03"}}


def sha256(path: Path) -> str:
    """Return lowercase SHA256 hex digest of a file."""
    with path.open("rb") as stream:
        return hashlib.file_digest(stream, "sha256").hexdigest()


def xyxy_to_coco(box: list[float], width: int, height: int) -> list[float]:
    """Validate xyxy bounds and convert to COCO [x, y, w, h]."""
    x1, y1, x2, y2 = [float(v) for v in box]
    if not (0 <= x1 < x2 <= width and 0 <= y1 < y2 <= height):
        raise ValueError(f"Invalid box {box} for {width}x{height}")
    return [x1, y1, x2 - x1, y2 - y1]


def build() -> Path:
    """Build dataset v2 atomically via staging directory and write SHA256 provenance manifest."""
    staging = DESTINATION.with_name(DESTINATION.name + ".building")
    if DESTINATION.exists() or staging.exists():
        raise FileExistsError(f"Destination or staging already exists: {DESTINATION}")
    if not INDEPENDENT_TEST_VIDEO.is_file():
        raise FileNotFoundError(f"Independent test video missing: {INDEPENDENT_TEST_VIDEO}")

    progress = json.loads(HARD_PROGRESS.read_text(encoding="utf-8"))["frames"]
    if len(progress) != 37:
        raise ValueError(f"Expected 37 approved hard-frame records, found {len(progress)}")

    categories = [{"id": cid, "name": name, "supercategory": "object"} for cid, name in CATEGORIES.items()]
    staging.mkdir(parents=True)
    seen_hashes: dict[str, str] = {}
    summary: dict[str, dict] = {}
    source_records: list[dict] = []

    for split in ("train", "valid"):
        folder = staging / split
        folder.mkdir()
        output = {
            "info": {"description": "youtube_round_combined_v1 + 37 approved hard frames; local only"},
            "licenses": [],
            "categories": categories,
            "images": [],
            "annotations": [],
        }

        base_coco = json.loads((BASE_DATASET / split / "_annotations.coco.json").read_text(encoding="utf-8"))
        base_names = {c["id"]: c["name"] for c in base_coco["categories"]}
        if any(base_names.get(k) != v for k, v in CATEGORIES.items()):
            raise ValueError(f"Base {split} COCO category IDs do not match 1-3 contract")

        by_image: dict[int, list[dict]] = {}
        for ann in base_coco["annotations"]:
            by_image.setdefault(ann["image_id"], []).append(ann)

        for img in base_coco["images"]:
            src_img = BASE_DATASET / split / img["file_name"]
            img_hash = sha256(src_img)
            if img_hash in seen_hashes and seen_hashes[img_hash] != split:
                raise ValueError(f"Cross-split image hash collision: {img['file_name']}")
            seen_hashes[img_hash] = split
            new_img_id = len(output["images"]) + 1
            shutil.copyfile(src_img, folder / img["file_name"])
            output["images"].append(
                {"id": new_img_id, "file_name": img["file_name"], "width": img["width"], "height": img["height"]}
            )
            for ann in by_image.get(img["id"], []):
                x, y, w, h = ann["bbox"]
                box = xyxy_to_coco([x, y, x + w, y + h], img["width"], img["height"])
                output["annotations"].append(
                    {
                        "id": len(output["annotations"]) + 1,
                        "image_id": new_img_id,
                        "category_id": ann["category_id"],
                        "bbox": box,
                        "area": w * h,
                        "iscrowd": 0,
                        "segmentation": [],
                    }
                )
            source_records.append(
                {
                    "split": split,
                    "origin": "base_v1",
                    "file_name": img["file_name"],
                    "source": src_img.relative_to(ROOT).as_posix(),
                    "sha256": img_hash,
                }
            )

        expected_hard_split = "train" if split == "train" else "validation"
        for rec in progress:
            if rec["split"] != expected_hard_split:
                continue
            ann_path = ROOT / rec["annotation"]
            ann = json.loads(ann_path.read_text(encoding="utf-8"))
            if rec["status"] != "approved_by_user" or ann["status"] != "approved_by_user":
                raise ValueError(f"Unapproved hard-frame annotation: {ann_path}")
            if ann["split"] != expected_hard_split or ann["video"] not in ALLOWED_HARD_VIDEOS[split]:
                raise ValueError(f"Invalid split/video for {ann_path}: {ann['split']} / {ann['video']}")

            src_img = ROOT / ann["source_image"]
            img_hash = sha256(src_img)
            if img_hash != ann["source_image_sha256"].lower():
                raise ValueError(f"Hard-frame image SHA256 mismatch: {src_img}")
            if img_hash in seen_hashes and seen_hashes[img_hash] != split:
                raise ValueError(f"Cross-split image hash collision: {src_img}")
            seen_hashes[img_hash] = split

            out_name = f"hard_{ann['video']}_frame_{ann['frame_index']:06d}.png"
            if (folder / out_name).exists():
                raise ValueError(f"Duplicate output image name: {out_name}")
            shutil.copyfile(src_img, folder / out_name)

            new_img_id = len(output["images"]) + 1
            width, height = int(ann["image_width"]), int(ann["image_height"])
            output["images"].append({"id": new_img_id, "file_name": out_name, "width": width, "height": height})

            for box_item in ann["boxes"]:
                cat_id = next((k for k, v in CATEGORIES.items() if v == box_item["class"]), None)
                if cat_id is None:
                    raise ValueError(f"Unexpected class {box_item['class']} in {ann_path}")
                coco_box = xyxy_to_coco(box_item["xyxy"], width, height)
                output["annotations"].append(
                    {
                        "id": len(output["annotations"]) + 1,
                        "image_id": new_img_id,
                        "category_id": cat_id,
                        "bbox": coco_box,
                        "area": coco_box[2] * coco_box[3],
                        "iscrowd": 0,
                        "segmentation": [],
                    }
                )
            source_records.append(
                {
                    "split": split,
                    "origin": "hard_frames_v1",
                    "file_name": out_name,
                    "source": src_img.relative_to(ROOT).as_posix(),
                    "annotation": ann_path.relative_to(ROOT).as_posix(),
                    "sha256": img_hash,
                }
            )

        coco_out = folder / "_annotations.coco.json"
        coco_out.write_text(json.dumps(output, indent=2) + "\n", encoding="utf-8")
        cat_counts = Counter(CATEGORIES[a["category_id"]] for a in output["annotations"])
        summary[split] = {
            "images": len(output["images"]),
            "annotations": len(output["annotations"]),
            "annotations_sha256": sha256(coco_out),
            "class_counts": dict(sorted(cat_counts.items())),
        }

    staging.rename(DESTINATION)
    manifest = {
        "dataset": DESTINATION.relative_to(ROOT).as_posix(),
        "base_dataset": BASE_DATASET.relative_to(ROOT).as_posix(),
        "hard_frames_progress": HARD_PROGRESS.relative_to(ROOT).as_posix(),
        "categories": CATEGORIES,
        "independent_test_holdout": {
            "video": INDEPENDENT_TEST_VIDEO.relative_to(ROOT).as_posix(),
            "youtube_id": "-0DjP200EAw",
            "sha256": sha256(INDEPENDENT_TEST_VIDEO),
            "policy": "Kept strictly out of training, validation, tuning, and model selection.",
        },
        "splits": summary,
        "files": source_records,
    }
    MANIFEST_OUT.parent.mkdir(parents=True, exist_ok=True)
    MANIFEST_OUT.write_text(json.dumps(manifest, indent=2, ensure_ascii=False) + "\n", encoding="utf-8")
    return DESTINATION


if __name__ == "__main__":
    out = build()
    print(f"Built dataset at {out}")
