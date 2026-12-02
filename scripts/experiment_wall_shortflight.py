"""Explore wall-specific ball selection against previously observed recordings.

Research only: this does not alter the application's detector or event settings.
Results are development evidence, not an independent test.
"""
from __future__ import annotations

import hashlib
import json
import math
import sys
from dataclasses import asdict, replace
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "src"))
from tennis_ai_coach import streaming
from tennis_ai_coach.analytics.pairing import PairingConfig, match_pairs
from tennis_ai_coach.calibration import WallHomography
from tennis_ai_coach.detection import Detection, FrameDetections, load_roboflow_frames
from tennis_ai_coach.events.contact import match_events
from tennis_ai_coach.events.wall_impact import WallImpulseConfig
from tennis_ai_coach.streaming import StreamingSessionAnalyzer

ANNOTATIONS = ROOT / "data/annotations"
CALIBRATIONS = ROOT / "data/calibration"
OUT = ROOT / "outputs/wall_selection_fusion_contacts_20261129.json"
DATA = (
    ("youtube01a", "outputs/youtube_01_03_comparison_20261129/original_01.jsonl", "youtube_events_v1/youtube_video_01_edited_segment1.annotations.v2.json", "youtube_video_01.wall.v1.json", 0, 543, 5.5),
    ("youtube01b", "outputs/youtube_01_03_comparison_20261129/original_01.jsonl", "youtube_events_v1/youtube_video_01_edited_segment2.annotations.v2.json", "youtube_video_01_edited_segment2.wall.v1.json", 543, 1032, 5.5),
    ("youtube02", "outputs/youtube_01_03_comparison_20261129/original_02.jsonl", "youtube_events_v1/youtube_video_02.annotations.v2.json", "youtube_video_02.fixed_wide.wall.v1.json", 0, 597, 3.7),
    ("youtube03", "outputs/youtube_01_03_comparison_20261129/original_03.jsonl", "youtube_events_v1/youtube_video_03.annotations.v2.json", "youtube_video_03.wall.v1.json", 0, 287, 4.5),
    ("youtube04", "outputs/youtube04_event_comparison_v1/existing.jsonl", "youtube_events_v1/youtube_video_04.annotations.v2.json", "sealed_test/youtube_video_04.wall.v1.json", 0, 381, 4.5),
    ("session01", "outputs/sessions/a2b36ab6-ade7-4ee5-bbca-684e51f0e14e/cache/detections.json", "session01.annotations.v2.json", "../../outputs/sessions/a2b36ab6-ade7-4ee5-bbca-684e51f0e14e/calibration.json", 0, 660, 2.0),
    ("session07", "outputs/session07_holdout_v1/original_only.jsonl", "sealed_test/session07.holdout_v1.annotations.v2.json", "sealed_test/session07.wall.v1.json", 0, 467, 2.0),
    ("session02", "outputs/sessions/181b1c92-b644-4551-a38a-146280fc423d/cache/detections.json", "session02.annotations.v2.json", "../../outputs/sessions/181b1c92-b644-4551-a38a-146280fc423d/calibration.json", 0, 1085, 2.0),
    ("session06", "outputs/sessions/9a0c362e-7a32-4597-9d42-1f6330f3fa33/cache/detections.json", "session06.annotations.v2.json", "../../outputs/sessions/9a0c362e-7a32-4597-9d42-1f6330f3fa33/calibration.json", 0, 1246, 2.0),
)
VARIANTS = ("baseline", "roi_1_temporal", "roi_1_temporal_shortflight", "roi_1_fusion_shortflight")


def load_frames(path: Path) -> tuple[FrameDetections, ...]:
    if path.suffix == ".jsonl":
        return load_roboflow_frames(path)
    data = json.loads(path.read_text(encoding="utf-8"))
    return tuple(FrameDetections(f["frame_index"], f["frame_width"], f["frame_height"],
        tuple(Detection(d["class"], d["confidence"], d["x"], d["y"], d["width"], d["height"])
              for d in f["predictions"])) for f in data["frames"])


def reference_pairs(labels: dict, start: int) -> list[tuple[int, int]]:
    groups: dict[str, dict] = {}
    for event in labels["events"]:
        if event["certainty"] == "certain":
            groups.setdefault(event["shot_id"], {})[event["event_type"]] = event["frame"] - start
    return [(x["contact"], x["wall_impact"]) for x in groups.values()
            if "contact" in x and "wall_impact" in x]


def wall_tracks(frames: tuple[FrameDetections, ...], wall: WallHomography) -> list[dict]:
    tracks = []
    for frame in frames:
        balls = [d for d in frame.detections if d.label == "tennis_ball" and d.confidence >= .5
                 and min(d.width, d.height) <= 45 and wall.contains((d.x, d.y))]
        chosen = max(balls, key=lambda d: d.confidence, default=None)
        tracks.append({"frame_index": frame.frame_index, "x": chosen.x if chosen else None,
            "y": chosen.y if chosen else None, "observed": chosen is not None,
            "confidence": chosen.confidence if chosen else None, "segment_id": 0})
    return tracks


def contact_tracks(frames: tuple[FrameDetections, ...], temporal: bool = False) -> list[dict]:
    tracks = []
    for i, frame in enumerate(frames):
        balls = [d for d in frame.detections if d.label == "tennis_ball" and d.confidence >= .5]
        rackets = [d for d in frame.detections if d.label == "tennis_racket" and d.confidence >= .5]
        if temporal:
            def has_neighbor(ball, direction, index=i):
                return any(math.hypot(ball.x - other.x, ball.y - other.y) <= 100 * abs(j-index)
                    for j in range(max(0, index-2), min(len(frames), index+3)) if (j-index)*direction > 0
                    for other in frames[j].detections
                    if other.label == "tennis_ball" and other.confidence >= .5)
            balls = [d for d in balls if has_neighbor(d, -1) and has_neighbor(d, 1)]
        chosen = min(balls, key=lambda ball: min(math.hypot(ball.x-r.x, ball.y-r.y)
                     for r in rackets), default=None) if rackets else None
        tracks.append({"frame_index": frame.frame_index, "x": chosen.x if chosen else None,
            "y": chosen.y if chosen else None, "observed": chosen is not None,
            "confidence": chosen.confidence if chosen else None, "segment_id": 0})
    return tracks


def main() -> None:
    if OUT.exists():
        raise FileExistsError(f"Refusing to overwrite {OUT}")
    original_fn = streaming.detect_wall_impulses
    original_contacts = streaming.detect_contacts
    results = {"scope": "exploratory; all recordings previously observed", "variants": {}, "inputs": {}}
    try:
        for name, detections, annotation, calibration, start, end, distance in DATA:
            source = ROOT / detections
            label_path = ANNOTATIONS / annotation
            wall_path = CALIBRATIONS / calibration
            labels = json.loads(label_path.read_text(encoding="utf-8"))
            if name.startswith("youtube0") and name != "youtube04":
                manifest_path = ROOT / "outputs/youtube_01_03_comparison_20261129/manifest.json"
                identity = json.loads(manifest_path.read_text(encoding="utf-8"))["videos"][name[7:9]]["sha256"]
            elif name == "youtube04":
                identity = json.loads((ROOT / "outputs/youtube04_event_comparison_v1/protocol.json").read_text(encoding="utf-8"))["video_sha256"]
            elif "original_regression_20261129" in detections:
                identity = json.loads((ROOT / "outputs/original_regression_20261129/manifest.json").read_text(encoding="utf-8"))["videos"][name]["sha256"]
            elif "original_additional_20261129" in detections:
                identity = json.loads((ROOT / "outputs/original_additional_20261129/manifest.json").read_text(encoding="utf-8"))["videos"][name]["sha256"]
            elif name == "session07":
                identity = json.loads((ROOT / "outputs/session07_holdout_v1/protocol.json").read_text(encoding="utf-8"))["video_sha256"]
            else:
                identity = json.loads(source.read_text(encoding="utf-8"))["video_sha256"]
            if labels["video_sha256"].lower() != identity.lower():
                raise ValueError(f"Video hash mismatch for {name}")
            all_frames = load_frames(source)
            if len(all_frames) != labels["total_frames"]:
                raise ValueError(f"Unexpected frame count for {name}")
            frames = tuple(replace(f, frame_index=i) for i, f in enumerate(all_frames[start:end]))
            wall = WallHomography.from_json(wall_path)
            expected = [e["frame"] - start for e in labels["events"]
                        if e["event_type"] == "wall_impact" and e["certainty"] == "certain"]
            expected_contacts = [e["frame"] - start for e in labels["events"]
                                 if e["event_type"] == "contact" and e["certainty"] == "certain"]
            refs = reference_pairs(labels, start)
            results["inputs"][name] = {"detections": detections, "annotations": annotation,
                "calibration": calibration, "video_sha256": identity,
                "detections_sha256": hashlib.sha256(source.read_bytes()).hexdigest(),
                "annotations_sha256": hashlib.sha256(label_path.read_bytes()).hexdigest(),
                "calibration_sha256": hashlib.sha256(wall_path.read_bytes()).hexdigest()}
            for variant in VARIANTS:
                if variant == "baseline":
                    streaming.detect_wall_impulses = original_fn
                    streaming.detect_contacts = original_contacts
                    threshold = -4.0
                else:
                    def wall_detect(local_frames, _raw_tracks, local_wall, config):
                        return original_fn(local_frames, wall_tracks(local_frames, local_wall), local_wall, config)
                    streaming.detect_wall_impulses = wall_detect
                    if variant.endswith(("_contact", "_temporal", "_shortflight")):
                        use_temporal = variant.endswith(("_temporal", "_shortflight"))
                        fusion = "fusion" in variant
                        def contact_detect(local_frames, raw_tracks, config, temporal=use_temporal, use_fusion=fusion):
                            alternate = original_contacts(local_frames, contact_tracks(local_frames, temporal), config)
                            if not use_fusion:
                                return alternate
                            baseline_contacts = original_contacts(local_frames, raw_tracks, config)
                            events = list(baseline_contacts["events"])
                            events.extend(item for item in alternate["events"] if all(
                                abs(item["frame_index"] - prev["frame_index"]) > 3
                                for prev in baseline_contacts["events"]))
                            return {**alternate, "events": sorted(events, key=lambda item: item["frame_index"])}
                        streaming.detect_contacts = contact_detect
                    else:
                        streaming.detect_contacts = original_contacts
                    threshold = {"roi_default": -4., "roi_2": -2., "roi_1": -1.,
                        "roi_fps": -4. * (30. / labels["fps"]) ** 2,
                        "roi_2_contact": -2., "roi_1_contact": -1., "roi_1_temporal": -1.,
                        "roi_1_temporal_shortflight": -1., "roi_1_fusion_shortflight": -1.}[variant]
                analyzer = StreamingSessionAnalyzer(wall=wall, fps=labels["fps"],
                    wall_distance_m=distance, handedness="right",
                    wall_config=WallImpulseConfig(min_vertical_impulse_px=threshold),
                    pairing_config=PairingConfig(max_flight_seconds=.65 if variant.endswith("_shortflight") else 1.5))
                for i, frame in enumerate(frames):
                    analyzer.ingest(frame)
                    if i % 16 == 15:
                        analyzer.poll_updates()
                result = analyzer.finalize()
                walls = match_events(result["debug"]["wall_impact_frames"], expected, 3)
                contacts = match_events(result["debug"]["accepted_contact_frames"], expected_contacts, 3)
                pairs = [(s["contact_frame"], s["wall_impact_frame"]) for s in result["shots"]
                         if s["wall_impact_status"] == "paired"]
                pair_metrics = match_pairs(pairs, refs, contact_tolerance=3, wall_tolerance=3)
                results["variants"].setdefault(variant, {})[name] = {
                    "threshold": threshold, "wall": walls, "contacts": contacts, "pairs": pair_metrics,
                    "settings": asdict(analyzer.wall_config),
                    "pairing_settings": asdict(analyzer.pairing_config)}
                print(variant, name, "wall", *(walls[k] for k in ("tp", "fp", "fn")),
                      "pairs", *(pair_metrics[k] for k in ("tp", "fp", "fn")), flush=True)
    finally:
        streaming.detect_wall_impulses = original_fn
        streaming.detect_contacts = original_contacts
    with OUT.open("x", encoding="utf-8") as stream:
        json.dump(results, stream, indent=2, ensure_ascii=False)
        stream.write("\n")


if __name__ == "__main__":
    main()
