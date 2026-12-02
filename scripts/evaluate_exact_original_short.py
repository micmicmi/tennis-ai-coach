"""Compare requested detectors on one unlabelled short; counts are not accuracy."""
from __future__ import annotations

import hashlib
import json
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "src"))

from tennis_ai_coach.calibration import WallHomography
from tennis_ai_coach.detection import load_roboflow_frames
from tennis_ai_coach.streaming import StreamingSessionAnalyzer

OUT = ROOT / "outputs/exact_original_short_20261129"
TARGET = OUT / "event_comparison.json"
SHORT = "ATrguZby6H4"


def sha(path):
    with path.open("rb") as stream:
        return hashlib.file_digest(stream, "sha256").hexdigest()


def main():
    if TARGET.exists():
        raise FileExistsError(f"Refusing to overwrite {TARGET}")
    protocol = json.loads((ROOT / "data/incoming/youtube_20261129_new/diagnostic_protocol.json").read_text(encoding="utf-8"))
    video = protocol["inputs"][SHORT]
    original_manifest = json.loads((OUT / "manifest.json").read_text(encoding="utf-8"))
    combined_dir = ROOT / "outputs/combined_model_requested_check_20261129"
    combined_manifest = json.loads((combined_dir / "manifest.json").read_text(encoding="utf-8"))
    inputs = {"original_exact": (OUT / "detections.jsonl", original_manifest),
              "combined_model": (combined_dir / "short_detections.jsonl", combined_manifest)}
    result = {"note": "Unlabelled clip, approximate first-frame calibration; event counts are not validated accuracy.",
              "video_sha256": video["sha256"], "models": {}}
    for name, (path, manifest) in inputs.items():
        if sha(path) != manifest["detections_sha256"] or manifest["video_sha256"] != video["sha256"]:
            raise ValueError(f"Input mismatch: {name}")
        frames = load_roboflow_frames(path)
        if len(frames) != manifest["frames"]:
            raise ValueError(f"Frame count mismatch: {name}")
        wall = WallHomography(video["wall_points_approximate"], (video["frame_width"], video["frame_height"]))
        analyzer = StreamingSessionAnalyzer(wall, manifest["fps"], 4.0, "right")
        for i, frame in enumerate(frames):
            analyzer.ingest(frame)
            if i % 16 == 15:
                analyzer.poll_updates()
        output = analyzer.finalize()
        pairs = [{"contact_frame": s["contact_frame"], "wall_frame": s["wall_impact_frame"],
                  "contact_seconds": round(s["contact_frame"] / manifest["fps"], 3),
                  "wall_seconds": round(s["wall_impact_frame"] / manifest["fps"], 3)}
                 for s in output["shots"] if s["wall_impact_status"] == "paired"]
        result["models"][name] = {"model_sha256": manifest["model_sha256"], "detections_sha256": sha(path),
            "contacts": output["debug"]["accepted_contact_frames"],
            "wall_impacts": output["debug"]["wall_impact_frames"], "pairs": pairs}
        print(name, json.dumps(result["models"][name]), flush=True)
    with TARGET.open("x", encoding="utf-8") as stream:
        json.dump(result, stream, ensure_ascii=False, indent=2)
        stream.write("\n")


if __name__ == "__main__":
    main()
