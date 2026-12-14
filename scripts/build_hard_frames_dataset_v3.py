"""Build versioned local COCO dataset v3 combining v2 with 68 approved Stage 34 hard frames."""
from __future__ import annotations

import hashlib
import json
import shutil
from collections import Counter
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
BASE_DATASET = ROOT / "data/processed/youtube_hard_frames_combined_v2"
BASE_MANIFEST = ROOT / "data/manifests/youtube_hard_frames_combined_v2_manifest.json"
V3_PROGRESS = ROOT / "data/annotations/v3_hard_frames_v1/annotation_progress.json"
DESTINATION = ROOT / "data/processed/youtube_hard_frames_combined_v3"
MANIFEST_OUT = ROOT / "data/manifests/youtube_hard_frames_combined_v3_manifest.json"

SEALED_HOLDOUTS = {
    "session05": ROOT / "data/annotations/sealed_test/session05.annotations.v2.json",
    "session07": ROOT / "data/annotations/sealed_test/session07.holdout_v1.annotations.v2.json",
    "youtube_04": ROOT / "data/incoming/youtube_04.mp4",
    "youtube_07": ROOT / "data/incoming/youtube_additional/youtube_07.mp4",
}
FORBIDDEN_TOKENS = ("youtube_04", "video_04", "youtube_07", "session05", "session07")

CATEGORIES = {1: "player", 2: "tennis_ball", 3: "tennis_racket"}
ALLOWED_V3_GROUPS = {
    "train": {"youtube_01_02_missed_walls", "youtube_05", "youtube_06_1024p", "youtube_08_rallies"},
    "valid": {"youtube_03_hard_frames", "youtube_10_rallies"},
}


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


def _assert_not_holdout(*values: str) -> None:
    for val in values:
        lowered = val.lower()
        for token in FORBIDDEN_TOKENS:
            if token in lowered:
                raise ValueError(f"Holdout leakage blocked ({token}) in: {val}")


def build() -> Path:
    """Build dataset v3 atomically via staging directory and write SHA256 provenance manifest."""
    staging = DESTINATION.with_name(DESTINATION.name + ".building")
    if DESTINATION.exists() or staging.exists():
        raise FileExistsError(f"Destination or staging already exists: {DESTINATION}")
    for name, holdout_path in SEALED_HOLDOUTS.items():
        if not holdout_path.is_file():
            raise FileNotFoundError(f"Sealed holdout missing ({name}): {holdout_path}")

    base_manifest = json.loads(BASE_MANIFEST.read_text(encoding="utf-8"))
    progress_doc = json.loads(V3_PROGRESS.read_text(encoding="utf-8"))
    v3_frames = progress_doc["frames"]
    if len(v3_frames) != 68:
        raise ValueError(f"Expected 68 approved Stage 34 hard-frame records, found {len(v3_frames)}")

    categories = [{"id": cid, "name": name, "supercategory": "object"} for cid, name in CATEGORIES.items()]
    staging.mkdir(parents=True)
    seen_hashes: dict[str, str] = {}
    summary: dict[str, dict] = {}
    source_records: list[dict] = []

    for split in ("train", "valid"):
        folder = staging / split
        folder.mkdir()
        output = {
            "info": {"description": "youtube_hard_frames_combined_v2 + 68 Stage 34 approved frames; local only"},
            "licenses": [],
            "categories": categories,
            "images": [],
            "annotations": [],
        }

        base_ann_path = BASE_DATASET / split / "_annotations.coco.json"
        if sha256(base_ann_path) != base_manifest["splits"][split]["annotations_sha256"]:
            raise ValueError(f"Base v2 {split} annotations SHA256 mismatch")

        base_coco = json.loads(base_ann_path.read_text(encoding="utf-8"))
        base_names = {c["id"]: c["name"] for c in base_coco["categories"]}
        if any(base_names.get(k) != v for k, v in CATEGORIES.items()):
            raise ValueError(f"Base {split} COCO category IDs do not match 1-3 contract")

        by_image: dict[int, list[dict]] = {}
        for ann in base_coco["annotations"]:
            by_image.setdefault(ann["image_id"], []).append(ann)

        for img in base_coco["images"]:
            _assert_not_holdout(img["file_name"])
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
                    "origin": "base_v2",
                    "file_name": img["file_name"],
                    "source": src_img.relative_to(ROOT).as_posix(),
                    "sha256": img_hash,
                }
            )

        expected_split = "train" if split == "train" else "validation"
        for rec in v3_frames:
            if rec["split"] != expected_split:
                continue
            if not rec.get("annotation"):
                raise ValueError(f"Missing annotation path for {rec['id']}")
            ann_path = ROOT / rec["annotation"]
            ann = json.loads(ann_path.read_text(encoding="utf-8"))
            if rec["status"] != "approved_by_user" or ann["status"] != "approved_by_user":
                raise ValueError(f"Unapproved Stage 34 annotation: {ann_path}")
            if ann["split"] != expected_split or ann["source_group"] not in ALLOWED_V3_GROUPS[split]:
                raise ValueError(f"Invalid split/group for {ann_path}: {ann['split']} / {ann['source_group']}")
            _assert_not_holdout(ann["clip_id"], ann["source_group"], ann["source_image"])

            src_img = ROOT / ann["source_image"]
            img_hash = sha256(src_img)
            if img_hash != ann["source_image_sha256"].lower():
                raise ValueError(f"Stage 34 image SHA256 mismatch: {src_img}")
            if img_hash in seen_hashes and seen_hashes[img_hash] != split:
                raise ValueError(f"Cross-split image hash collision: {src_img}")
            seen_hashes[img_hash] = split

            out_name = f"v3_{ann['clip_id']}_frame_{int(ann['frame']):06d}.png"
            if (folder / out_name).exists():
                raise ValueError(f"Duplicate output image name: {out_name}")
            shutil.copyfile(src_img, folder / out_name)

            new_img_id = len(output["images"]) + 1
            width, height = int(ann["width"]), int(ann["height"])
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
                    "origin": "v3_hard_frames_v1",
                    "source_group": ann["source_group"],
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
        "v3_hard_frames_progress": V3_PROGRESS.relative_to(ROOT).as_posix(),
        "categories": CATEGORIES,
        "sealed_holdouts": {
            name: {
                "path": path.relative_to(ROOT).as_posix(),
                "sha256": sha256(path),
                "policy": "Kept strictly out of training, validation, and tuning.",
            }
            for name, path in SEALED_HOLDOUTS.items()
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
    m = json.loads(MANIFEST_OUT.read_text(encoding="utf-8"))
    print("Splits:", json.dumps(m["splits"], indent=2))
