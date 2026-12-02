"""Research TrackNet points as event input; proxy boxes are NOT model outputs.

The production event detector requires a box and confidence. A fixed 8px box
and threshold-level confidence are compatibility placeholders, so the wall
size guard cannot validate these points. Never use this adapter in the app.
"""
from __future__ import annotations

import json
from dataclasses import replace

from evaluate_tracknet_pairing_research import DATA, FOLDER, ROOT, load_frames, reference_pairs, sha

from tennis_ai_coach.analytics.pairing import match_pairs
from tennis_ai_coach.calibration import WallHomography
from tennis_ai_coach.detection import Detection
from tennis_ai_coach.events.contact import match_events
from tennis_ai_coach.streaming import StreamingSessionAnalyzer

OUTPUT = FOLDER / "point_adapter_events.json"
PROXY_SIDE_PX = 8.0
PROXY_CONFIDENCE = 0.5


def use_tracknet_point(frame, point, *, fallback):
    if point is None and fallback:
        return frame, "rf_fallback"
    other = tuple(d for d in frame.detections if d.label != "tennis_ball")
    if point is None:
        return replace(frame, detections=other), "no_point"
    proxy = Detection("tennis_ball", PROXY_CONFIDENCE, float(point[0]), float(point[1]),
                      PROXY_SIDE_PX, PROXY_SIDE_PX)
    return replace(frame, detections=other + (proxy,)), "tracknet_point_proxy"


def main():
    if OUTPUT.exists():
        raise FileExistsError(f"Refusing to overwrite {OUTPUT}")
    manifest_path = FOLDER / "summary.json"
    manifest = json.loads(manifest_path.read_text(encoding="utf-8"))
    baseline_path = FOLDER / "events.json"
    baseline = json.loads(baseline_path.read_text(encoding="utf-8"))
    report = {"scope": "exploratory, previously observed data, research-only point adapter",
              "positions_manifest_sha256": sha(manifest_path), "baseline_sha256": sha(baseline_path),
              "proxy_side_px": PROXY_SIDE_PX, "proxy_confidence_placeholder": PROXY_CONFIDENCE,
              "warning": "Proxy boxes and confidence are not TrackNet predictions; size-based rejection is bypassed.",
              "segments": {}}
    samples = list(DATA[:4]) + [next(row for row in DATA if row[0] == "session01")]
    for name, detections, annotation, calibration, start, end, distance in samples:
        if name == "session01":
            detections = "outputs/original_regression_20261129/original_session01.jsonl"
            video_name = name
        else:
            video_name = name[:9] if name.startswith("youtube01") else name
        source, labels_path = ROOT / detections, ROOT / "data/annotations" / annotation
        wall_path, points_path = ROOT / "data/calibration" / calibration, FOLDER / f"{video_name}.jsonl"
        metadata = manifest["videos"][video_name]
        labels = json.loads(labels_path.read_text(encoding="utf-8"))
        recorded = baseline["segments"][name]
        if (sha(points_path) != metadata["positions_sha256"]
                or labels["video_sha256"].lower() != metadata["video_sha256"].lower()
                or sha(source) != recorded["detections_sha256"]
                or sha(labels_path) != recorded["annotation_sha256"]
                or sha(wall_path) != recorded["calibration_sha256"]):
            raise ValueError(f"Input identity mismatch: {name}")
        all_frames = load_frames(source)
        lines = [json.loads(line) for line in points_path.read_text(encoding="utf-8").splitlines()]
        if (len(all_frames) != labels["total_frames"] or len(lines) != len(all_frames)
                or any(line["frame_index"] != i for i, line in enumerate(lines))):
            raise ValueError(f"Frame alignment mismatch: {name}")
        frames = tuple(replace(f, frame_index=i) for i, f in enumerate(all_frames[start:end]))
        points = [line["position"] for line in lines[start:end]]
        wall = WallHomography.from_json(wall_path)
        expected = {kind: [e["frame"] - start for e in labels["events"]
                            if e["event_type"] == kind and e["certainty"] == "certain"]
                    for kind in ("contact", "wall_impact")}
        refs, results = reference_pairs(labels, start), {}
        for variant in ("tracknet_only", "tracknet_then_rf"):
            analyzer = StreamingSessionAnalyzer(wall, labels["fps"], distance, "right")
            choices = {"tracknet_point_proxy": 0, "rf_fallback": 0, "no_point": 0}
            for i, (frame, point) in enumerate(zip(frames, points)):
                frame, reason = use_tracknet_point(frame, point, fallback=variant == "tracknet_then_rf")
                choices[reason] += 1
                analyzer.ingest(frame)
                if i % 16 == 15:
                    analyzer.poll_updates()
            result = analyzer.finalize()
            pairs = [(s["contact_frame"], s["wall_impact_frame"]) for s in result["shots"]
                     if s["wall_impact_status"] == "paired"]
            results[variant] = {"contacts": match_events(result["debug"]["accepted_contact_frames"], expected["contact"], 3),
                "walls": match_events(result["debug"]["wall_impact_frames"], expected["wall_impact"], 3),
                "pairs": match_pairs(pairs, refs, contact_tolerance=3, wall_tolerance=3), "selection": choices}
            print(name, variant, "wall TP/FP/FN", *(results[variant]["walls"][k] for k in ("tp", "fp", "fn")),
                  "pair TP/FP/FN", *(results[variant]["pairs"][k] for k in ("tp", "fp", "fn")), flush=True)
        report["segments"][name] = {"video_sha256": labels["video_sha256"], "variants": results}
    with OUTPUT.open("x", encoding="utf-8") as stream:
        json.dump(report, stream, indent=2, ensure_ascii=False)
        stream.write("\n")


if __name__ == "__main__":
    main()
