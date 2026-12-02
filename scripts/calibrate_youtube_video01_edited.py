"""Calibrate the second continuous segment of the edited YouTube video 01."""

import json
from pathlib import Path

import calibrate_wall as calibration

ROOT = Path(__file__).resolve().parents[1]
EDIT_DIR = ROOT / "outputs/continuity_review_20261127"
MANIFEST = EDIT_DIR / "video_01_without_frames_543_545.manifest.json"


def main() -> None:
    manifest = json.loads(MANIFEST.read_text(encoding="utf-8"))
    metadata = json.loads(
        (ROOT / "data/calibration/youtube_video_01.metadata.json").read_text(encoding="utf-8")
    )
    video = ROOT / manifest["output"]
    if video.parent != EDIT_DIR or metadata["split"] != "train":
        raise ValueError("Unexpected video path or split")
    calibration.RAW_DIR = EDIT_DIR
    calibration.manifest_row = lambda _session_id: {
        "active_filename": video.name,
        "sha256": manifest["output_sha256"].upper(),
        "split": "train",
    }
    calibration.run(
        session_id="youtube_video_01_edited_segment2",
        calibrator="user",
        start_frame=543,
        allow_test=False,
        replace=False,
        player_wall_distance_m=metadata["player_wall_distance_m"],
    )


if __name__ == "__main__":
    main()
