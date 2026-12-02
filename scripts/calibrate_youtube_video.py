"""Calibrate a prepared YouTube clip, including the held-out test."""

import argparse
import json
from pathlib import Path

import calibrate_wall as calibration

ROOT = Path(__file__).resolve().parents[1]
VIDEO_DIR = ROOT / "data/processed/youtube_wall_20s_"


def main() -> None:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("number", choices=("02", "03", "04"))
    parser.add_argument("--start-frame", type=int, default=0)
    parser.add_argument("--wall-distance-m", type=float)
    args = parser.parse_args()
    if args.number == "04":
        if args.wall_distance_m is None:
            parser.error("video 04 requires a user-provided --wall-distance-m")
        manifest = json.loads((VIDEO_DIR / "manifest.json").read_text(encoding="utf-8"))
        matches = [item for item in manifest if item["output"] == "video_04_test_target.mp4"
                   and item["proposed_split"] == "test"]
        if len(matches) != 1:
            raise ValueError("Expected exactly one held-out video 04")
        entry = matches[0]
        calibration.RAW_DIR = VIDEO_DIR
        calibration.manifest_row = lambda _session_id: {
            "active_filename": entry["output"], "sha256": entry["output_sha256"].upper(),
            "split": "test",
        }
        calibration.run("youtube_video_04", "user", args.start_frame, True, False,
                        args.wall_distance_m)
        return
    if args.wall_distance_m is not None:
        parser.error("--wall-distance-m is only supported for video 04")
    metadata_path = ROOT / f"data/calibration/youtube_video_{args.number}.metadata.json"
    metadata = json.loads(metadata_path.read_text(encoding="utf-8"))
    video = VIDEO_DIR / metadata["video"]
    manifest = json.loads((VIDEO_DIR / "manifest.json").read_text(encoding="utf-8"))
    entry = next(item for item in manifest if item["output"] == video.name)
    if entry["proposed_split"] != metadata["split"]:
        raise ValueError("Video split does not match metadata")
    calibration.RAW_DIR = VIDEO_DIR
    calibration.manifest_row = lambda _session_id: {
        "active_filename": video.name,
        "sha256": entry["output_sha256"].upper(),
        "split": metadata["split"],
    }
    calibration.run(
        session_id=f"youtube_video_{args.number}",
        calibrator="user",
        start_frame=args.start_frame,
        allow_test=False,
        replace=False,
        player_wall_distance_m=metadata["player_wall_distance_m"],
    )


if __name__ == "__main__":
    main()
