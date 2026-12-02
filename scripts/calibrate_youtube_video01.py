"""Run the existing wall calibration interface on the first YouTube clip."""

import json
from pathlib import Path

import calibrate_wall as calibration


ROOT = Path(__file__).resolve().parents[1]
VIDEO_DIR = ROOT / "data/processed/youtube_wall_20s_"
METADATA = ROOT / "data/calibration/youtube_video_01.metadata.json"


def main() -> None:
    metadata = json.loads(METADATA.read_text(encoding="utf-8"))
    video = VIDEO_DIR / metadata["video"]
    manifest = json.loads((VIDEO_DIR / "manifest.json").read_text(encoding="utf-8"))
    entry = next(item for item in manifest if item["output"] == video.name)
    calibration.RAW_DIR = VIDEO_DIR
    calibration.manifest_row = lambda _session_id: {
        "active_filename": video.name,
        "sha256": entry["output_sha256"].upper(),
        "split": metadata["split"],
    }
    calibration.run(
        session_id="youtube_video_01",
        calibrator="user",
        start_frame=0,
        allow_test=False,
        replace=False,
        player_wall_distance_m=metadata["player_wall_distance_m"],
    )


if __name__ == "__main__":
    main()
