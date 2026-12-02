"""Inspect existing model detections around labelled events (offline research)."""
from __future__ import annotations

import hashlib
import json
import math
import sys
from collections import Counter
from dataclasses import replace
from pathlib import Path

from experiment_wall_shortflight import DATA, load_frames

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "src"))

from tennis_ai_coach.calibration import WallHomography
from tennis_ai_coach.events.contact import detect_contacts
from tennis_ai_coach.events.wall_impact import (
    _wall_guard_rejection,
    detect_wall_impulses,
)
from tennis_ai_coach.streaming import StreamingSessionAnalyzer

OUT = ROOT / "outputs/event_window_diagnostic_validated_20261129.json"


def wall_snapshot(frames, tracks, wall, config):
    """Capture the actual detector's intermediate values without changing it."""
    snapshot = {}

    def trace(frame, event, arg):
        if frame.f_code is detect_wall_impulses.__code__ and event == "return":
            snapshot.update({key: frame.f_locals[key] for key in ("points", "impulses", "candidates")})
        return trace

    previous_trace = sys.gettrace()
    try:
        sys.settrace(trace)
        result = detect_wall_impulses(frames, tracks, wall, config)
    finally:
        sys.settrace(previous_trace)
    if not snapshot:
        raise RuntimeError("Could not capture wall detector intermediate values")
    return result, snapshot


def wall_reason(index, snapshot, config):
    points, impulses = snapshot["points"], snapshot["impulses"]
    if index not in points:
        return "no_observed_ball"
    if index not in impulses:
        return "missing_neighbors"
    item = impulses[index]
    if item["dvy_px"] > config.min_vertical_impulse_px:
        return "no_vertical_impulse"
    if any(other["dvy_px"] < item["dvy_px"]
           for j, other in impulses.items() if j != index and abs(j - index) <= config.nms_window_frames):
        return "suppressed_by_stronger_extremum"
    return _wall_guard_rejection(item, config) or "passes_filters_before_onset_snap"


def describe_frame(index, frames, tracks, snapshot, config):
    frame = frames[index]
    balls = [d for d in frame.detections if d.label == "tennis_ball" and d.confidence >= config.minimum_confidence]
    rackets = [d for d in frame.detections if d.label == "tennis_racket" and d.confidence >= config.minimum_confidence]
    track = tracks[index]
    distance = (min((math.hypot(track["x"] - r.x, track["y"] - r.y) for r in rackets), default=None)
                if track["observed"] else None)
    impulse = snapshot["impulses"].get(index)
    return {
        "frame": index, "ball_candidates": len(balls), "racket_candidates": len(rackets),
        "selected_ball": {"x": track["x"], "y": track["y"], "confidence": track["confidence"]}
        if track["observed"] else None,
        "racket_center_distance_px": round(distance, 2) if distance is not None else None,
        "vertical_impulse": round(impulse["dvy_px"], 3) if impulse else None,
        "wall_reason": wall_reason(index, snapshot, config),
    }


def main():
    if OUT.exists():
        raise FileExistsError(f"Refusing to overwrite {OUT}")
    report = {"method": "Offline full-segment replay using original saved detections and production event functions; not a streaming replay.",
              "scope": "Exploratory, previously observed data, no new inference, event tolerance ±3 frames.", "segments": {}}
    for name, source, annotation, calibration, start, end, distance in DATA[:5]:
        source_path = ROOT / source
        label_path = ROOT / "data/annotations" / annotation
        wall_path = ROOT / "data/calibration" / calibration
        labels = json.loads(label_path.read_text(encoding="utf-8"))
        if name == "youtube04":
            protocol = json.loads((ROOT / "outputs/youtube04_event_comparison_v1/protocol.json").read_text(encoding="utf-8"))
            identity = protocol["video_sha256"]
        else:
            manifest = json.loads((ROOT / "outputs/youtube_01_03_comparison_20261129/manifest.json").read_text(encoding="utf-8"))
            identity = manifest["videos"][name[7:9]]["sha256"]
        if labels["video_sha256"].lower() != identity.lower():
            raise ValueError(f"Video hash mismatch: {name}")
        all_frames = load_frames(source_path)
        if len(all_frames) != labels["total_frames"]:
            raise ValueError(f"Frame count mismatch: {name}")
        frames = tuple(replace(frame, frame_index=i) for i, frame in enumerate(all_frames[start:end]))
        wall = WallHomography.from_json(wall_path)
        analyzer = StreamingSessionAnalyzer(wall, labels["fps"], distance, "right")
        for frame in frames:
            analyzer.ingest(frame)
        tracks = list(analyzer._window_tracks)
        wall_result, snapshot = wall_snapshot(frames, tracks, wall, analyzer.wall_config)
        contacts = detect_contacts(frames, tracks, analyzer.contact_config)
        detail = []
        for event in labels["events"]:
            if event["certainty"] != "certain" or event["event_type"] not in {"contact", "wall_impact"}:
                continue
            target = event["frame"] - start
            if not 0 <= target < len(frames):
                continue
            candidates = contacts["events"] if event["event_type"] == "contact" else wall_result["events"]
            match = [c["frame_index"] for c in candidates if abs(c["frame_index"] - target) <= 3]
            current = describe_frame(target, frames, tracks, snapshot, analyzer.wall_config)
            point = event.get("image_point")
            if point:
                x, y = point["x_normalized"] * frames[target].frame_width, point["y_normalized"] * frames[target].frame_height
                selected = current["selected_ball"]
                current["selected_to_impact_px"] = (round(math.hypot(selected["x"] - x, selected["y"] - y), 1)
                                                    if selected else None)
            detail.append({"type": event["event_type"], "source_frame": event["frame"],
                           "event_frames_within_3": match, "at_reference": current,
                           "window": [describe_frame(i, frames, tracks, snapshot, analyzer.wall_config)
                                      for i in range(max(0, target-3), min(len(frames), target+4))]})
        report["segments"][name] = {"fps": labels["fps"], "start_frame": start, "video_sha256": identity,
            "source_sha256": hashlib.sha256(source_path.read_bytes()).hexdigest(),
            "annotation_sha256": hashlib.sha256(label_path.read_bytes()).hexdigest(),
            "calibration_sha256": hashlib.sha256(wall_path.read_bytes()).hexdigest(), "events": detail}
        reasons = Counter(e["at_reference"]["wall_reason"] for e in detail if e["type"] == "wall_impact")
        print(name, "wall reference-frame gates:", dict(reasons), flush=True)
    with OUT.open("x", encoding="utf-8") as stream:
        json.dump(report, stream, ensure_ascii=False, indent=2)
        stream.write("\n")


if __name__ == "__main__":
    main()
