"""Run an explicitly unlabelled, approximate-calibration shorts diagnostic."""
from __future__ import annotations

import hashlib
import json
import sys
from pathlib import Path

import cv2

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "src"))
from tennis_ai_coach.calibration import WallHomography
from tennis_ai_coach.detection import load_roboflow_frames
from tennis_ai_coach.streaming import StreamingSessionAnalyzer

FOLDER = ROOT / "data/incoming/youtube_20261129_new"
OUTPUT = ROOT / "outputs/youtube_new_20261129"


def main() -> None:
    target = OUTPUT / "diagnostic_results.json"
    if target.exists():
        raise FileExistsError(f"Refusing to overwrite {target}")
    protocol = json.loads((FOLDER / "diagnostic_protocol.json").read_text(encoding="utf-8"))
    manifest = json.loads((OUTPUT / "manifest.json").read_text(encoding="utf-8"))
    if manifest["weights"]["original"]["sha256"] != protocol["detector"]["sha256"]:
        raise ValueError("Detector weight hash mismatch")
    results = {"limitations": ["No reference event labels; counts do not measure accuracy.",
        "Calibration is a first-frame visual estimate; camera movement may invalidate it.",
        "Player distance and handedness are unknown; no physical or technique measurements are reported."],
        "videos": {}}
    for name, item in protocol["inputs"].items():
        video = FOLDER / item["file"]
        video_hash = hashlib.sha256(video.read_bytes()).hexdigest()
        if video_hash != item["sha256"] or manifest["videos"][name]["sha256"] != video_hash:
            raise ValueError(f"Video hash mismatch: {name}")
        detections = OUTPUT / f"original_{name}.jsonl"
        frames = load_roboflow_frames(detections)
        capture = cv2.VideoCapture(str(video))
        if not capture.isOpened():
            raise ValueError(f"Cannot open video: {name}")
        expected_frames = int(capture.get(cv2.CAP_PROP_FRAME_COUNT))
        fps = float(capture.get(cv2.CAP_PROP_FPS))
        capture.release()
        if expected_frames != len(frames) or fps <= 0:
            raise ValueError(f"Incomplete detections or invalid frame rate: {name}")
        if not frames or any((f.frame_width, f.frame_height) !=
                             (item["frame_width"], item["frame_height"]) for f in frames):
            raise ValueError(f"Missing frames or wrong dimensions: {name}")
        wall = WallHomography(item["wall_points_approximate"], (item["frame_width"], item["frame_height"]))
        # The analysis API requires a distance and hand. They do not change event
        # detection, but derived speed, technique and location are not reported.
        analyzer = StreamingSessionAnalyzer(wall=wall, fps=fps, wall_distance_m=4, handedness="right")
        for index, frame in enumerate(frames):
            analyzer.ingest(frame)
            if index % 16 == 15:
                analyzer.poll_updates()
        result = analyzer.finalize(video_sha256=video_hash)
        ball_counts = [sum(d.label == "tennis_ball" for d in f.detections) for f in frames]
        results["videos"][name] = {
            "video_sha256": video_hash,
            "detections_sha256": hashlib.sha256(detections.read_bytes()).hexdigest(),
            "frames": len(frames),
            "frames_with_ball_candidates": sum(count > 0 for count in ball_counts),
            "frames_with_multiple_ball_candidates": sum(count > 1 for count in ball_counts),
            "contact_frames": result["debug"]["accepted_contact_frames"],
            "wall_impact_frames": result["debug"]["wall_impact_frames"],
            "paired_wall_impacts": result["summary"]["paired_wall_impacts"],
            "calibration_caveat": item["calibration_caveat"],
        }
        print(name, results["videos"][name], flush=True)
    with target.open("x", encoding="utf-8") as stream:
        json.dump(results, stream, indent=2)
        stream.write("\n")


if __name__ == "__main__":
    main()
