"""Validate the immutable video manifest and session-level split.

This script uses only the Python standard library so it can run before the
project's computer-vision dependencies are installed.
"""

from __future__ import annotations

import argparse
import csv
import hashlib
import json
from pathlib import Path


PROJECT_ROOT = Path(__file__).resolve().parents[1]
MANIFEST_PATH = PROJECT_ROOT / "data" / "manifests" / "video_manifest.csv"
SPLIT_PATH = PROJECT_ROOT / "data" / "splits" / "split_v1.json"
RAW_DIR = PROJECT_ROOT / "data" / "raw"


def sha256(path: Path) -> str:
    """Return a streaming SHA256 digest without loading a video into memory."""

    digest = hashlib.sha256()
    with path.open("rb") as handle:
        for chunk in iter(lambda: handle.read(1024 * 1024), b""):
            digest.update(chunk)
    return digest.hexdigest().upper()


def load_manifest() -> list[dict[str, str]]:
    with MANIFEST_PATH.open(encoding="utf-8", newline="") as handle:
        return list(csv.DictReader(handle))


def validate(check_hashes: bool = True) -> list[str]:
    """Return all contract violations; an empty list means the dataset is valid."""

    errors: list[str] = []
    rows = load_manifest()
    split = json.loads(SPLIT_PATH.read_text(encoding="utf-8"))

    by_id = {row["session_id"]: row for row in rows}
    if len(by_id) != len(rows):
        errors.append("manifest contains duplicate session_id values")

    split_sets = {name: set(split[name]) for name in ("train", "validation", "test", "excluded")}
    names = list(split_sets)
    for index, left_name in enumerate(names):
        for right_name in names[index + 1 :]:
            overlap = split_sets[left_name] & split_sets[right_name]
            if overlap:
                errors.append(f"split overlap: {left_name}/{right_name}: {sorted(overlap)}")

    referenced = set().union(*split_sets.values())
    if referenced != set(by_id):
        errors.append("split sessions do not exactly match manifest sessions")

    for split_name, session_ids in split_sets.items():
        for session_id in session_ids:
            if by_id.get(session_id, {}).get("split") != split_name:
                errors.append(f"{session_id} manifest split does not match split_v1.json")

    for row in rows:
        included = row["included"].lower() == "true"
        video_path = RAW_DIR / row["active_filename"]
        if included and not video_path.is_file():
            errors.append(f"missing active video: {video_path.name}")
            continue
        if not included and video_path.exists():
            errors.append(f"excluded video must not exist in data/raw: {video_path.name}")
            continue
        if not included:
            continue
        if video_path.stat().st_size != int(row["bytes"]):
            errors.append(f"size mismatch: {video_path.name}")
        if check_hashes and sha256(video_path) != row["sha256"].upper():
            errors.append(f"SHA256 mismatch: {video_path.name}")

    if split_sets["test"] != {"session05"}:
        errors.append("final test contract changed: expected only session05")
    if split_sets["excluded"] != {"session07"}:
        errors.append("excluded-session contract changed: expected only session07")

    return errors


def main() -> int:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument(
        "--skip-hashes",
        action="store_true",
        help="Check names, sizes and split rules without reading full video contents.",
    )
    args = parser.parse_args()
    errors = validate(check_hashes=not args.skip_hashes)
    if errors:
        print("Dataset contract: FAILED")
        for error in errors:
            print(f"- {error}")
        return 1
    mode = "metadata only" if args.skip_hashes else "metadata + SHA256"
    print(f"Dataset contract: PASSED ({mode})")
    print("Train: session01, session02, session06")
    print("Validation: session03, session04")
    print("Final test: session05 (locked)")
    print("Excluded: session07")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())

