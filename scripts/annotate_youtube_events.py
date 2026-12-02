"""Prepare and label YouTube events without model predictions."""

from __future__ import annotations

import argparse
import json
from datetime import UTC, datetime
from pathlib import Path

import annotate_events as editor
import cv2

ROOT = Path(__file__).resolve().parents[1]
VIDEO_DIR = ROOT / "data/processed/youtube_wall_20s_"
OUTPUT_DIR = ROOT / "data/annotations/youtube_events_v1"
METADATA_DIR = ROOT / "data/calibration"
ALLOWED_SPLITS = {"02": "train", "03": "validation", "04": "test"}


def inputs(number: str) -> tuple[Path, Path, dict, dict]:
    """Check video, approved calibration and its split before opening the editor."""
    if number not in ALLOWED_SPLITS:
        raise ValueError("Unsupported YouTube video")
    session = f"youtube_video_{number}"
    if number == "04":
        metadata = {"video": "video_04_test_target.mp4", "split": "test",
                    "wall_calibration_file": "data/calibration/sealed_test/youtube_video_04.wall.v1.json"}
    else:
        metadata = json.loads((METADATA_DIR / f"{session}.metadata.json").read_text(encoding="utf-8"))
    manifest = json.loads((VIDEO_DIR / "manifest.json").read_text(encoding="utf-8"))
    row = next((entry for entry in manifest if entry["output"] == metadata["video"]), None)
    if row is None or row["proposed_split"] != ALLOWED_SPLITS[number]:
        raise ValueError("Video manifest has an unexpected split or video")
    if metadata["split"] != ALLOWED_SPLITS[number]:
        raise ValueError("Metadata split does not match")
    video = VIDEO_DIR / metadata["video"]
    digest = editor.sha256(video)
    if digest.lower() != row["output_sha256"].lower():
        raise ValueError("Video SHA256 does not match the manifest")
    calibration = json.loads((ROOT / metadata["wall_calibration_file"]).read_text(encoding="utf-8"))
    if (calibration["session_id"] != session
            or (number == "04" and calibration.get("split") != "test")
            or calibration["video_sha256"].lower() != digest.lower()):
        raise ValueError("Calibration does not match this video")
    wall = editor.WallHomography.from_payload(calibration)
    wall.validate_for_frame(calibration["frame_width"], calibration["frame_height"])
    return video, OUTPUT_DIR / f"{session}.annotations.v2.json", row, calibration


def prepare(number: str, annotator: str) -> Path:
    """Create an empty, resumable event file; never overwrite prior labels."""
    if not annotator.strip():
        raise ValueError("Annotator must not be empty")
    video, output, row, _ = inputs(number)
    if output.exists():
        raise FileExistsError(f"Event file already exists: {output}")
    capture = cv2.VideoCapture(str(video))
    try:
        if not capture.isOpened():
            raise ValueError("Unable to open video")
        fps = float(capture.get(cv2.CAP_PROP_FPS))
        frames = int(capture.get(cv2.CAP_PROP_FRAME_COUNT))
    finally:
        capture.release()
    if fps <= 0 or frames != row["video_frames"]:
        raise ValueError("Video FPS or frame count is invalid")
    now = datetime.now(UTC).isoformat()
    payload = {
        "schema_version": 2, "protocol_version": "temporal-events-v2",
        "session_id": f"youtube_video_{number}", "video_filename": video.name,
        "video_sha256": editor.sha256(video), "split": ALLOWED_SPLITS[number],
        "fps": fps, "total_frames": frames, "annotator": annotator,
        "reviewed_by": None, "status": "draft", "created_at": now, "updated_at": now,
        "notes": "Event labeling and review must be completed before evaluation.",
        "events": [],
    }
    output.parent.mkdir(parents=True, exist_ok=True)
    with output.open("x", encoding="utf-8") as handle:
        json.dump(payload, handle, ensure_ascii=False, indent=2)
        handle.write("\n")
    return output


def open_editor(number: str, start_frame: int, reviewer: str | None = None) -> None:
    video, truth, _, calibration = inputs(number)
    if not truth.exists():
        raise FileNotFoundError("Prepare the event template first")
    payload = json.loads(truth.read_text(encoding="utf-8"))
    if (payload.get("schema_version") != 2
            or payload.get("session_id") != f"youtube_video_{number}"
            or payload.get("split") != ALLOWED_SPLITS[number]
            or payload.get("video_sha256", "").lower() != editor.sha256(video).lower()):
        raise ValueError("Event file does not match the selected video and split")
    editor.validate_before_save(payload)
    # The shared UI is prediction-blind; pass explicitly validated YouTube inputs.
    original_loader = editor.load_inputs
    editor.load_inputs = lambda *_args: (video, truth, payload, calibration)
    try:
        editor.run(f"youtube_video_{number}", False, start_frame, None, reviewer=reviewer)
    finally:
        editor.load_inputs = original_loader


def main() -> None:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("number", choices=tuple(ALLOWED_SPLITS))
    parser.add_argument("--prepare", action="store_true")
    parser.add_argument("--annotator", default="user")
    parser.add_argument("--start-frame", type=int, default=0)
    parser.add_argument("--reviewer")
    args = parser.parse_args()
    if args.prepare:
        print(f"Prepared empty event template: {prepare(args.number, args.annotator)}")
    else:
        open_editor(args.number, args.start_frame, args.reviewer)


if __name__ == "__main__":
    main()
