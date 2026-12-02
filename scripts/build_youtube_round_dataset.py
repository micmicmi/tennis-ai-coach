"""Build a local COCO training candidate without exposing any held-out test set."""

from __future__ import annotations

import hashlib
import json
import shutil
from collections import Counter
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
LEGACY = ROOT / "data/processed/roboflow_tennis_session_split_v2_coco"
PROVENANCE = ROOT / "data/manifests/roboflow_tennis_session_split_v2_local_20261127.json"
PROGRESS = ROOT / "data/annotations/youtube_training_v1/annotation_progress.json"
IMAGES = ROOT / "data/processed/youtube_training_frames_v1"
DESTINATION = ROOT / "data/processed/youtube_round_combined_v1"
CATEGORIES = {1: "player", 2: "tennis_ball", 3: "tennis_racket"}
ALLOWED_LEGACY = {"train": {"session01", "session02", "session06"}, "valid": {"session03"}}
ALLOWED_YOUTUBE = {
    "train": {"video_01_train_drills.mp4", "video_02_train_blue.mp4"},
    "valid": {"video_03_validation_indoor.mp4"},
}


def digest(path: Path) -> str:
    return hashlib.sha256(path.read_bytes()).hexdigest()


def xyxy_to_coco(box: list[float], width: int, height: int) -> list[float]:
    """Reject out-of-frame or empty boxes before converting formats."""
    x1, y1, x2, y2 = box
    if not (0 <= x1 < x2 <= width and 0 <= y1 < y2 <= height):
        raise ValueError(f"Invalid box {box} for {width}x{height}")
    return [x1, y1, x2 - x1, y2 - y1]


def build() -> Path:
    """Write a new version to a staging folder, then atomically rename it."""
    staging = DESTINATION.with_name(DESTINATION.name + ".building")
    if DESTINATION.exists() or staging.exists():
        raise FileExistsError("Output or staging directory already exists; refusing overwrite")
    provenance = json.loads(PROVENANCE.read_text(encoding="utf-8"))
    progress = json.loads(PROGRESS.read_text(encoding="utf-8"))["frames"]
    if len(progress) != 48:
        raise ValueError("Expected exactly 48 approved YouTube annotation records")
    categories = [{"id": n, "name": name, "supercategory": "object"}
                  for n, name in CATEGORIES.items()]
    staging.mkdir(parents=True)
    seen: dict[str, str] = {}
    summary = {}
    source_records = []
    for split in ("train", "valid"):
        folder = staging / split
        folder.mkdir()
        output = {"info": {"description": "YouTube round candidate; local only"},
                  "licenses": [], "categories": categories, "images": [], "annotations": []}
        legacy_file = LEGACY / split / "_annotations.coco.json"
        if digest(legacy_file) != provenance["splits"][split]["annotations_sha256"]:
            raise ValueError(f"Original {split} annotations changed")
        legacy = json.loads(legacy_file.read_text(encoding="utf-8"))
        names = {c["id"]: c["name"] for c in legacy["categories"]}
        if any(names.get(key) != value for key, value in CATEGORIES.items()):
            raise ValueError("Original COCO category IDs do not match the class contract")
        by_image: dict[int, list[dict]] = {}
        for annotation in legacy["annotations"]:
            by_image.setdefault(annotation["image_id"], []).append(annotation)
        for image in legacy["images"]:
            filename = image["file_name"]
            if filename.split("_")[0] not in ALLOWED_LEGACY[split]:
                raise ValueError(f"Forbidden source session for {split}: {filename}")
            path = LEGACY / split / filename
            sha = digest(path)
            if sha != provenance["splits"][split]["image_sha256"][filename]:
                raise ValueError(f"Original image changed: {filename}")
            if sha in seen and seen[sha] != split:
                raise ValueError("Identical source image appears in both splits")
            seen[sha] = split
            image_id = len(output["images"]) + 1
            name = f"legacy_{filename}"
            shutil.copyfile(path, folder / name)
            output["images"].append({"id": image_id, "file_name": name,
                                     "width": image["width"], "height": image["height"]})
            for ann in by_image.get(image["id"], []):
                if ann["category_id"] not in CATEGORIES:
                    raise ValueError("Unexpected original annotation category")
                x, y, w, h = ann["bbox"]
                box = xyxy_to_coco([x, y, x + w, y + h], image["width"], image["height"])
                output["annotations"].append({"id": len(output["annotations"]) + 1,
                    "image_id": image_id, "category_id": ann["category_id"], "bbox": box,
                    "area": w * h, "iscrowd": 0, "segmentation": []})
            source_records.append({"split": split, "output": name, "source": str(path.relative_to(ROOT)), "sha256": sha})
        yt_split = "train" if split == "train" else "validation"
        for record in progress:
            if record["split"] != yt_split:
                continue
            ann_path = ROOT / record["annotation"]
            ann = json.loads(ann_path.read_text(encoding="utf-8"))
            if (record["status"] != "approved_by_user" or ann["status"] != "approved_by_user"
                    or ann["split"] != yt_split or ann["video"] not in ALLOWED_YOUTUBE[split]):
                raise ValueError("Unapproved or incorrectly split YouTube annotation")
            path = ROOT / ann["source_image"]
            if path != IMAGES / record["image"]:
                raise ValueError("Annotation and progress image paths differ")
            sha = digest(path)
            if sha != ann["source_image_sha256"].lower():
                raise ValueError("YouTube image hash changed")
            if sha in seen and seen[sha] != split:
                raise ValueError("Identical source image appears in both splits")
            seen[sha] = split
            image_id = len(output["images"]) + 1
            name = f"youtube_{Path(ann['video']).stem}_{ann['frame_index']:06d}.png"
            if (folder / name).exists():
                raise ValueError("Duplicate output image name")
            shutil.copyfile(path, folder / name)
            width, height = ann["image_width"], ann["image_height"]
            output["images"].append({"id": image_id, "file_name": name, "width": width, "height": height})
            for item in ann["boxes"]:
                category = next((key for key, value in CATEGORIES.items() if value == item["class"]), None)
                if category is None:
                    raise ValueError("Unexpected YouTube category")
                box = xyxy_to_coco(item["xyxy"], width, height)
                output["annotations"].append({"id": len(output["annotations"]) + 1,
                    "image_id": image_id, "category_id": category, "bbox": box,
                    "area": box[2] * box[3], "iscrowd": 0, "segmentation": []})
            source_records.append({"split": split, "output": name, "source": str(path.relative_to(ROOT)),
                                   "sha256": sha, "annotation": str(ann_path.relative_to(ROOT)),
                                   "annotation_sha256": digest(ann_path)})
        target = folder / "_annotations.coco.json"
        target.write_text(json.dumps(output, ensure_ascii=False, indent=2) + "\n", encoding="utf-8")
        counts = Counter(CATEGORIES[a["category_id"]] for a in output["annotations"])
        summary[split] = {"images": len(output["images"]), "annotations": len(output["annotations"]),
                          "boxes_by_class": dict(counts), "annotations_sha256": digest(target)}
    if summary["train"]["images"] != 149 or summary["valid"]["images"] != 48:
        raise ValueError("Combined split sizes do not match the expected source data")
    manifest = {"status": "local_candidate_not_trained", "source_legacy_version": 2,
                "excluded": ["session04", "session05", "youtube_video_04"],
                "session04_policy": "internal ball coverage only; excluded from model selection",
                "summary": summary, "sources": source_records,
                "limitations": "Approved YouTube labels underwent initial thumbnail review; model training and further visual verification remain outstanding."}
    (staging / "manifest.json").write_text(json.dumps(manifest, ensure_ascii=False, indent=2) + "\n", encoding="utf-8")
    staging.rename(DESTINATION)
    return DESTINATION


if __name__ == "__main__":
    print(f"Created local candidate: {build()}")
