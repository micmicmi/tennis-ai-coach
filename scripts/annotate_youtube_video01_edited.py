"""Annotate the two segments of the edited YouTube video 01 independently."""

from __future__ import annotations

import argparse
import json
from datetime import UTC, datetime
from pathlib import Path

import annotate_events as editor
import cv2

ROOT = Path(__file__).resolve().parents[1]
METADATA = ROOT / "data/calibration/youtube_video_01.metadata.json"
OUTPUT = ROOT / "data/annotations/youtube_events_v1"


def inputs(segment: int) -> tuple[Path, Path, dict, dict, tuple[int, int]]:
    """Verify both video identities, calibration provenance and segment bounds."""
    if segment not in (1, 2):
        raise ValueError("Only segments 1 and 2 exist")
    metadata = json.loads(METADATA.read_text(encoding="utf-8"))
    edited = metadata["edited_video"]
    video = ROOT / edited["file"]
    digest = editor.sha256(video)
    if digest.lower() != edited["sha256"].lower():
        raise ValueError("Edited video SHA256 does not match metadata")
    part = edited["segments"][segment - 1]
    bounds = (part["start_frame"], part["end_frame"])
    if bounds != ((0, 542) if segment == 1 else (543, 1031)):
        raise ValueError("Unexpected segment boundaries")
    calibration = json.loads((ROOT / part["calibration_file"]).read_text(encoding="utf-8"))
    if segment == 1:
        original = ROOT / "data/processed/youtube_wall_20s_" / metadata["video"]
        if calibration["video_sha256"].lower() != editor.sha256(original).lower():
            raise ValueError("First calibration does not match original video")
        if calibration["frame_width"] != 1080 or calibration["frame_height"] != 1920:
            raise ValueError("First calibration has unexpected dimensions")
    elif calibration["video_sha256"].lower() != digest.lower():
        raise ValueError("Second calibration does not match edited video")
    editor.WallHomography.from_payload(calibration).validate_for_frame(1080, 1920)
    session = f"youtube_video_01_edited_segment{segment}"
    truth = OUTPUT / f"{session}.annotations.v2.json"
    return video, truth, metadata, calibration, bounds


def prepare(segment: int) -> Path:
    video, truth, metadata, _calibration, bounds = inputs(segment)
    if truth.exists():
        raise FileExistsError(f"Refusing to overwrite {truth}")
    cap = cv2.VideoCapture(str(video))
    try:
        if not cap.isOpened():
            raise ValueError("Unable to open video")
        fps = float(cap.get(cv2.CAP_PROP_FPS))
        frames = int(cap.get(cv2.CAP_PROP_FRAME_COUNT))
    finally:
        cap.release()
    if fps <= 0 or frames != 1032:
        raise ValueError("Edited video FPS or frame count is invalid")
    now = datetime.now(UTC).isoformat()
    payload = {
        "schema_version": 2, "protocol_version": "temporal-events-v2",
        "session_id": f"youtube_video_01_edited_segment{segment}",
        "video_filename": video.name, "video_sha256": editor.sha256(video),
        "split": metadata["split"], "fps": fps, "total_frames": frames,
        "segment_start_frame": bounds[0], "segment_end_frame": bounds[1],
        "annotator": "user", "reviewed_by": None, "status": "draft",
        "created_at": now, "updated_at": now,
        "notes": "Frame indices refer to the edited video; do not pair across the cut.",
        "events": [],
    }
    truth.parent.mkdir(parents=True, exist_ok=True)
    with truth.open("x", encoding="utf-8") as handle:
        json.dump(payload, handle, ensure_ascii=False, indent=2)
        handle.write("\n")
    return truth


def open_editor(segment: int, reviewer: str | None = None) -> None:
    video, truth, metadata, calibration, bounds = inputs(segment)
    payload = json.loads(truth.read_text(encoding="utf-8"))
    if (payload.get("video_sha256", "").lower() != editor.sha256(video).lower()
            or payload.get("split") != "train"
            or payload.get("session_id") != f"youtube_video_01_edited_segment{segment}"
            or (payload.get("segment_start_frame"), payload.get("segment_end_frame")) != bounds):
        raise ValueError("Annotation file does not match the edited video and segment")
    editor.validate_before_save(payload)
    original_loader = editor.load_inputs
    editor.load_inputs = lambda *_args: (video, truth, payload, calibration)
    try:
        editor.run(payload["session_id"], False, bounds[0], metadata["player_wall_distance_m"],
                   reviewer=reviewer, frame_range=bounds)
    finally:
        editor.load_inputs = original_loader


def main() -> None:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("segment", type=int, choices=(1, 2))
    parser.add_argument("--prepare", action="store_true")
    parser.add_argument("--reviewer")
    args = parser.parse_args()
    if args.prepare:
        print(f"Prepared {prepare(args.segment)}")
    else:
        open_editor(args.segment, args.reviewer)


if __name__ == "__main__":
    main()
