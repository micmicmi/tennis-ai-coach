"""Compare TrackNet-assisted ball selection on previously exposed recordings.

Research only. TrackNet supplies a point, never fabricated box geometry or confidence.
"""
from __future__ import annotations

import hashlib
import json
import math
import sys
from dataclasses import replace
from pathlib import Path

from experiment_wall_shortflight import DATA, load_frames, reference_pairs

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "src"))

from tennis_ai_coach.analytics.pairing import match_pairs
from tennis_ai_coach.calibration import WallHomography
from tennis_ai_coach.events.contact import match_events
from tennis_ai_coach.streaming import StreamingSessionAnalyzer

FOLDER = ROOT / "outputs/tracknet_pairing_research_20261129"
OUTPUT = FOLDER / "events.json"
MAX_DISTANCE_PX = 80.0  # exploratory fixed image-space gate, not a calibrated probability


def sha(path):
    with path.open("rb") as stream:
        return hashlib.file_digest(stream, "sha256").hexdigest()


def select_ball(frame, point, *, fallback, maximum_distance=MAX_DISTANCE_PX):
    balls = [d for d in frame.detections if d.label == "tennis_ball" and d.confidence >= .5]
    chosen = min(balls, key=lambda d: math.hypot(d.x - point[0], d.y - point[1]), default=None) if point else None
    if chosen is not None and math.hypot(chosen.x - point[0], chosen.y - point[1]) <= maximum_distance:
        return replace(frame, detections=tuple(d for d in frame.detections if d.label != "tennis_ball") + (chosen,)), "agreement"
    if fallback:
        return frame, "fallback"
    return replace(frame, detections=tuple(d for d in frame.detections if d.label != "tennis_ball")), "no_agreement"


def main():
    if OUTPUT.exists():
        raise FileExistsError(f"Refusing to overwrite {OUTPUT}")
    manifest_path = FOLDER / "summary.json"
    manifest = json.loads(manifest_path.read_text(encoding="utf-8"))
    report = {"scope": "exploratory; videos and labels seen in development; no independent evaluation",
              "positions_manifest_sha256": sha(manifest_path), "maximum_distance_px": MAX_DISTANCE_PX,
              "note": "TrackNet selects an existing RF-DETR box, or original highest-confidence fallback; gated variant removes balls without agreement.",
              "segments": {}}
    samples = list(DATA[:4]) + [next(row for row in DATA if row[0] == "session01")]
    for name, detections, annotation, calibration, start, end, distance in samples:
        if name == "session01":
            detections = "outputs/original_regression_20261129/original_session01.jsonl"
            video_name = name
        else:
            video_name = name[:9] if name.startswith("youtube01") else name
        source = ROOT / detections
        labels_path = ROOT / "data/annotations" / annotation
        wall_path = ROOT / "data/calibration" / calibration
        points_path = FOLDER / f"{video_name}.jsonl"
        points_meta = manifest["videos"][video_name]
        if sha(points_path) != points_meta["positions_sha256"]:
            raise ValueError(f"TrackNet points hash mismatch: {name}")
        labels = json.loads(labels_path.read_text(encoding="utf-8"))
        if labels["video_sha256"].lower() != points_meta["video_sha256"].lower():
            raise ValueError(f"Annotation video mismatch: {name}")
        all_frames = load_frames(source)
        lines = [json.loads(line) for line in points_path.read_text(encoding="utf-8").splitlines()]
        if (len(all_frames) != labels["total_frames"] or len(lines) != len(all_frames)
                or any(line["frame_index"] != i for i, line in enumerate(lines))):
            raise ValueError(f"Frame alignment mismatch: {name}")
        frames = tuple(replace(f, frame_index=i) for i, f in enumerate(all_frames[start:end]))
        points = [row["position"] for row in lines[start:end]]
        wall = WallHomography.from_json(wall_path)
        expected = {kind: [e["frame"] - start for e in labels["events"]
                            if e["event_type"] == kind and e["certainty"] == "certain"]
                    for kind in ("contact", "wall_impact")}
        refs = reference_pairs(labels, start)
        results = {}
        for variant in ("baseline", "tracknet_fallback", "tracknet_gated"):
            analyzer = StreamingSessionAnalyzer(wall, labels["fps"], distance, "right")
            choices = {"agreement": 0, "fallback": 0, "no_agreement": 0}
            for i, (frame, point) in enumerate(zip(frames, points)):
                if variant != "baseline":
                    frame, reason = select_ball(frame, point, fallback=variant == "tracknet_fallback")
                    choices[reason] += 1
                analyzer.ingest(frame)
                if i % 16 == 15:
                    analyzer.poll_updates()
            result = analyzer.finalize()
            pairs = [(shot["contact_frame"], shot["wall_impact_frame"]) for shot in result["shots"]
                     if shot["wall_impact_status"] == "paired"]
            results[variant] = {"contacts": match_events(result["debug"]["accepted_contact_frames"], expected["contact"], 3),
                "walls": match_events(result["debug"]["wall_impact_frames"], expected["wall_impact"], 3),
                "pairs": match_pairs(pairs, refs, contact_tolerance=3, wall_tolerance=3), "selection": choices}
            print(name, variant, "wall TP/FP/FN", *(results[variant]["walls"][k] for k in ("tp", "fp", "fn")),
                  "pair TP/FP/FN", *(results[variant]["pairs"][k] for k in ("tp", "fp", "fn")), flush=True)
        report["segments"][name] = {"video_sha256": labels["video_sha256"], "detections_sha256": sha(source),
            "annotation_sha256": sha(labels_path), "calibration_sha256": sha(wall_path), "variants": results}
    with OUTPUT.open("x", encoding="utf-8") as stream:
        json.dump(report, stream, indent=2, ensure_ascii=False)
        stream.write("\n")


if __name__ == "__main__":
    main()
