"""Prepare the original-only arm of a matched YouTube data ablation."""

from __future__ import annotations

import hashlib
import json
import shutil
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
SOURCE = ROOT / "data/processed/youtube_round_combined_v1"
DEST = ROOT / "data/processed/youtube_ablation_original_v1"


def sha(path: Path) -> str:
    return hashlib.sha256(path.read_bytes()).hexdigest()


def main() -> None:
    if DEST.exists():
        raise FileExistsError(f"Refusing to overwrite {DEST}")
    manifest = json.loads((SOURCE / "manifest.json").read_text(encoding="utf-8"))
    for split in ("train", "valid"):
        ann = SOURCE / split / "_annotations.coco.json"
        if sha(ann) != manifest["summary"][split]["annotations_sha256"]:
            raise ValueError(f"Source annotations changed: {split}")
    for item in manifest["sources"]:
        if sha(SOURCE / item["split"] / item["output"]) != item["sha256"]:
            raise ValueError(f"Source image changed: {item['output']}")

    records = []
    summary = {}
    for split in ("train", "valid"):
        src = SOURCE / split
        dst = DEST / split
        dst.mkdir(parents=True)
        data = json.loads((src / "_annotations.coco.json").read_text(encoding="utf-8"))
        if split == "train":
            data["images"] = [i for i in data["images"] if i["file_name"].startswith("legacy_")]
            ids = {i["id"] for i in data["images"]}
            data["annotations"] = [a for a in data["annotations"] if a["image_id"] in ids]
        expected = 111 if split == "train" else 48
        if len(data["images"]) != expected:
            raise ValueError(f"Unexpected {split} image count")
        names = {i["file_name"] for i in data["images"]}
        for record in manifest["sources"]:
            if record["split"] == split and record["output"] in names:
                shutil.copyfile(src / record["output"], dst / record["output"])
                records.append(record)
        if len(names) != sum(r["split"] == split for r in records):
            raise ValueError(f"Missing or duplicate source records: {split}")
        ann = dst / "_annotations.coco.json"
        ann.write_text(json.dumps(data, ensure_ascii=False, indent=2) + "\n", encoding="utf-8")
        summary[split] = {"images": len(names), "annotations_sha256": sha(ann)}
    result = {"source_manifest_sha256": sha(SOURCE / "manifest.json"),
              "summary": summary, "sources": records,
              "excluded": ["session04", "session05", "youtube_video_04"],
              "note": "Same validation images and labels as combined arm; only YouTube training images removed."}
    (DEST / "manifest.json").write_text(json.dumps(result, ensure_ascii=False, indent=2) + "\n", encoding="utf-8")
    print(f"Prepared {DEST}: train 111, validation 48")


if __name__ == "__main__":
    main()
