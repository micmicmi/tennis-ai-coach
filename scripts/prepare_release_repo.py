"""Export a clean standalone copy of tennis-ai-coach for GitHub or Hugging Face Spaces."""

from __future__ import annotations

import argparse
import os
import pathlib
import shutil

ROOT = pathlib.Path(__file__).resolve().parents[1]

SKIP_DIRS = {
    ".git",
    ".venv",
    ".venv-annotation",
    ".venv-annotation-gui",
    ".venv-rfdetr-train",
    ".pytest_cache",
    ".pytest-tmp",
    ".ruff_cache",
    ".codex",
    "__pycache__",
    "outputs",
    "graphify-out",
    "tennis_defense_audit",
    "hf_space",
}


def should_include(rel: pathlib.Path, *, include_weights: bool = False) -> bool:
    """Return True when a repository path belongs in the clean standalone release."""
    parts = rel.parts
    name = rel.name
    if (
        name in {".env", "desktop.ini", "Thumbs.db", ".DS_Store", "TENNIS_AI_COACH_PROCESS_REPORT.pdf"}
        or name.endswith((".pyc", ".pyo"))
    ):
        return False
    if any(part in SKIP_DIRS for part in parts):
        return False
    if parts[:3] == ("reports", "process", "archive"):
        return False
    if parts[:2] == ("reports", "process") and name == "index.html":
        return False
    if parts[:2] == ("data", "annotations") and len(parts) > 2 and parts[2] == "youtube_training_v1":
        return False
    if parts[0] == "data" and len(parts) > 1 and parts[1] in {"raw", "processed", "incoming"}:
        return name == "README.md"
    if parts[0] == "artifacts":
        return name == "README.md"
    if parts[0] == "models":
        if name == "README.md":
            return True
        if parts[:2] == ("models", "pose") and name == "pose_landmarker_full.task":
            return True
        if parts[:2] == ("models", "rfdetr_small_hard_frames_v2"):
            if name in ("model_metadata.json", "onnx_metadata.json"):
                return True
            if include_weights and name in ("weights.pt", "rfdetr_small_v2.onnx"):
                return True
        return False
    return True


def export_repo(target: pathlib.Path, *, hf_space: bool = False, include_weights: bool = False) -> tuple[int, int]:
    """Copy release-eligible files into ``target`` and return ``(file_count, total_bytes)``."""
    if target.exists():
        shutil.rmtree(target)
    target.mkdir(parents=True, exist_ok=True)

    count = 0
    total_bytes = 0
    for dirpath, dirnames, filenames in os.walk(ROOT):
        rel_dir = pathlib.Path(dirpath).relative_to(ROOT)
        dirnames[:] = [
            d for d in dirnames
            if d not in SKIP_DIRS
            and not (rel_dir.parts == ("reports", "process") and d == "archive")
            and not (rel_dir.parts == ("data", "annotations") and d == "youtube_training_v1")
        ]
        for filename in filenames:
            src = pathlib.Path(dirpath) / filename
            rel = src.relative_to(ROOT)
            if not should_include(rel, include_weights=include_weights):
                continue
            dst = target / rel
            dst.parent.mkdir(parents=True, exist_ok=True)
            shutil.copy2(src, dst)
            count += 1
            total_bytes += dst.stat().st_size

    if hf_space:
        space_readme = ROOT / "SPACE_README.md"
        if space_readme.is_file():
            shutil.copy2(space_readme, target / "README.md")
        hf_dir = ROOT / "hf_space"
        for filename in ("app.py", "requirements.txt", "packages.txt"):
            src_file = hf_dir / filename
            if src_file.is_file():
                dst_file = target / filename
                shutil.copy2(src_file, dst_file)
                count += 1
                total_bytes += dst_file.stat().st_size
    return count, total_bytes


def main() -> None:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("target", type=pathlib.Path, help="Output directory for the clean standalone copy")
    parser.add_argument("--hf-space", action="store_true", help="Use SPACE_README.md as README.md for Hugging Face Spaces")
    parser.add_argument("--include-weights", action="store_true", help="Include rfdetr_small_hard_frames_v2/weights.pt (for HF Space Git LFS)")
    args = parser.parse_args()
    count, total_bytes = export_repo(args.target, hf_space=args.hf_space, include_weights=args.include_weights)
    print(f"Exported {count} files ({total_bytes / 1e6:.2f} MB) to {args.target}")


if __name__ == "__main__":
    main()
