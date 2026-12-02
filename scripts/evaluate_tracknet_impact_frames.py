"""Compare position near reviewed YouTube impact points; not box-centre truth."""
from __future__ import annotations

import json
from pathlib import Path

import evaluate_tracknet_centers as evaluation

ROOT = Path(__file__).resolve().parents[1]
PREPARED = ROOT / "outputs/tracknet_impact_labels_v1"
VIDEOS = {
    "youtube01": ("outputs/continuity_review_20261127/video_01_without_frames_543_545.mp4", "outputs/youtube_01_03_comparison_20261129/original_01.jsonl", 1080, 1920,
                  ("youtube_video_01_edited_segment1", "youtube_video_01_edited_segment2")),
    "youtube02": ("data/processed/youtube_wall_20s_/video_02_train_blue.mp4", "outputs/youtube_01_03_comparison_20261129/original_02.jsonl", 1080, 1920, ("youtube_video_02",)),
    "youtube03": ("data/processed/youtube_wall_20s_/video_03_validation_indoor.mp4", "outputs/youtube_01_03_comparison_20261129/original_03.jsonl", 720, 1280, ("youtube_video_03",)),
}


def main():
    # Generated annotation inputs are additive and can be reused for orientations.
    PREPARED.mkdir(parents=True, exist_ok=True)
    inputs = {}
    for name, (video, baseline, width, height, stems) in VIDEOS.items():
        events, digest = [], None
        for stem in stems:
            path = ROOT / f"data/annotations/youtube_events_v1/{stem}.annotations.v2.json"
            source = json.loads(path.read_text(encoding="utf-8"))
            if digest and digest != source["video_sha256"].lower():
                raise ValueError(f"Annotations use different video hashes: {name}")
            digest = source["video_sha256"].lower()
            for item in source["events"]:
                if item["event_type"] != "wall_impact" or item["certainty"] != "certain" or not item.get("image_point"):
                    continue
                events.append({"frame_index": item["frame"], "strata": ["impact_point"], "status": "visible",
                    "x": item["image_point"]["x_normalized"] * width,
                    "y": item["image_point"]["y_normalized"] * height})
        if len({item["frame_index"] for item in events}) != len(events):
            raise ValueError(f"Duplicate impact frames: {name}")
        payload = {"video_sha256": digest, "frame_width": width, "frame_height": height,
            "review_status": "same annotator; wall impact point, not a ball-centre label", "labels": events}
        path = PREPARED / f"{name}.json"
        if path.exists():
            if json.loads(path.read_text(encoding="utf-8")) != payload:
                raise ValueError(f"Prepared annotations changed: {name}")
        else:
            path.write_text(json.dumps(payload, indent=2) + "\n", encoding="utf-8")
        inputs[name] = (video, str(path.relative_to(ROOT)), baseline)
    evaluation.INPUTS = inputs
    evaluation.OUT = ROOT / f"outputs/tracknet_impact_points_{evaluation.ORIENTATION}_v2.json"
    evaluation.main()


if __name__ == "__main__":
    main()
