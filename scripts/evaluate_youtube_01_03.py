"""Evaluate saved detections against the reviewed event annotations, without tuning."""
from __future__ import annotations

import json
import math
import sys
from dataclasses import replace
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "src"))
from tennis_ai_coach.calibration import WallHomography
from tennis_ai_coach.detection import load_roboflow_frames
from tennis_ai_coach.events.contact import match_events
from tennis_ai_coach.streaming import StreamingSessionAnalyzer

OUT = ROOT / "outputs/youtube_01_03_comparison_20261129"
SEGMENTS = {
    "01a": ("01", "youtube_video_01_edited_segment1", "youtube_video_01.wall.v1.json", 0, 543, 5.5),
    "01b": ("01", "youtube_video_01_edited_segment2", "youtube_video_01_edited_segment2.wall.v1.json", 543, 1032, 5.5),
    "02": ("02", "youtube_video_02", "youtube_video_02.fixed_wide.wall.v1.json", 0, 597, 3.7),
    "03": ("03", "youtube_video_03", "youtube_video_03.wall.v1.json", 0, 287, 4.5),
}


def main() -> None:
    manifest = json.loads((OUT / "manifest.json").read_text(encoding="utf-8"))
    report = {}
    for model in ("original", "youtube_trained"):
        report[model] = {}
        cache = {}
        for segment, (video, annotation, calibration, start, end, distance) in SEGMENTS.items():
            if video not in cache:
                cache[video] = load_roboflow_frames(OUT / f"{model}_{video}.jsonl")
            frames = cache[video]
            labels = json.loads((ROOT / f"data/annotations/youtube_events_v1/{annotation}.annotations.v2.json").read_text(encoding="utf-8"))
            if labels["video_sha256"].lower() != manifest["videos"][video]["sha256"]:
                raise ValueError(f"Video hash mismatch for {segment}")
            if len(frames) != labels["total_frames"]:
                raise ValueError(f"Frame count mismatch for {segment}: {len(frames)}")
            wall = WallHomography.from_json(ROOT / "data/calibration" / calibration)
            analyzer = StreamingSessionAnalyzer(wall=wall, fps=labels["fps"],
                wall_distance_m=distance, handedness="right")
            for local_index, frame in enumerate(frames[start:end]):
                analyzer.ingest(replace(frame, frame_index=local_index))
                if local_index % 16 == 15:
                    analyzer.poll_updates()
            result = analyzer.finalize()
            contacts = [e["frame"] - start for e in labels["events"]
                        if e["event_type"] == "contact" and e["certainty"] == "certain"]
            impacts = [e for e in labels["events"]
                       if e["event_type"] == "wall_impact" and e["certainty"] == "certain"]
            references = [e["frame"] - start for e in impacts]
            detected = result["debug"]["wall_impact_frames"]
            distances = []
            for event in impacts:
                frame = frames[event["frame"]]
                point = event.get("image_point")
                balls = [d for d in frame.detections if d.label == "tennis_ball"]
                if not point:
                    continue
                x = point["x_normalized"] * frame.frame_width
                y = point["y_normalized"] * frame.frame_height
                nearest = min((math.hypot(d.x-x, d.y-y) for d in balls), default=None)
                contains = any(abs(d.x-x) <= d.width/2 and abs(d.y-y) <= d.height/2 for d in balls)
                distances.append({"frame": event["frame"], "candidates": len(balls),
                                  "nearest_px": round(nearest, 1) if nearest is not None else None,
                                  "point_inside_box": contains})
            report[model][segment] = {
                "contacts": match_events(result["debug"]["accepted_contact_frames"], contacts, 3),
                "walls": match_events(detected, references, 3),
                "paired_wall_impacts": result["summary"]["paired_wall_impacts"],
                "wall_frame_ball_candidates": distances,
                "calibration": calibration,
                "note": "Video 02 has camera/crop changes; fixed calibration may not represent the physical wall throughout." if video == "02" else "",
            }
            print(model, segment, "wall TP/FP/FN", *(report[model][segment]["walls"][k] for k in ("tp", "fp", "fn")), flush=True)
    output = OUT / "event_results.json"
    with output.open("x", encoding="utf-8") as stream:
        json.dump(report, stream, indent=2, ensure_ascii=False)
        stream.write("\n")


if __name__ == "__main__":
    main()
