"""Inspect whether proposed pairs have a connected chain of ball detections.

Exploratory only: all recordings have already been examined during development.
This script does not modify the application, checkpoints, or saved detections.
"""
from __future__ import annotations

import hashlib
import json
import math
from dataclasses import replace
from pathlib import Path

import experiment_wall_shortflight as experiment

from tennis_ai_coach.calibration import WallHomography

ROOT = Path(__file__).resolve().parents[1]
SOURCE = ROOT / "outputs/original_regression_20261129/event_results.json"
OUT = ROOT / "outputs/pair_continuity_diagnostic_20261129.json"


def path_evidence(frames, wall, contact, impact, fps):
    """Find the densest chain between plausible racket and wall observations."""
    segment = frames[contact:impact + 1]
    width, height = segment[0].frame_width, segment[0].frame_height
    rate = 120 * height / 1920 * 30 / fps
    all_balls = [[d for d in frame.detections if d.label == "tennis_ball" and d.confidence >= .5]
                 for frame in segment]
    rackets = [d for d in segment[0].detections if d.label == "tennis_racket" and d.confidence >= .5]
    origins = [ball for ball in all_balls[0] if any(
        math.hypot(ball.x - racket.x, ball.y - racket.y) <= 120 for racket in rackets)]
    destinations = [ball for ball in all_balls[-1] if min(ball.width, ball.height) <= 45
                    and wall.contains((ball.x, ball.y))]
    # States are (frame, detection, observed count); gaps of up to four frames.
    states = [(0, b, 1) for b in origins]
    for i, balls in enumerate(all_balls[1:], 1):
        recent = [(j, b, count) for j, b, count in states if i - j <= 4]
        candidates = []
        for ball in balls:
            options = [count for j, b, count in recent
                       if math.hypot(ball.x-b.x, ball.y-b.y) <= rate * (i-j)]
            if options:
                candidates.append((i, ball, max(options) + 1))
        states = recent + candidates
    best = max((count for i, ball, count in states if i == len(segment)-1
                and ball in destinations), default=0)
    return {"contact_frame": contact, "wall_frame": impact,
            "start_candidates": len(origins), "end_candidates": len(destinations),
            "observed_frames": best, "flight_frames": len(segment),
            "connected": best > 0, "coverage": round(best / len(segment), 4),
            "gate_px_per_frame": round(rate, 3), "max_frame_gap": 4,
            "dimensions": [width, height]}


def main():
    if OUT.exists():
        raise FileExistsError(f"Refusing to overwrite {OUT}")
    data = json.loads(SOURCE.read_text(encoding="utf-8"))
    predictions = data["variants"]["roi_1_fusion_shortflight"]
    output = {"source_sha256": hashlib.sha256(SOURCE.read_bytes()).hexdigest(),
              "scope": "exploratory and not an independent test", "recordings": {}}
    for name, _, annotation, _, start, end, _ in experiment.DATA:
        entry = data["inputs"][name]
        source = ROOT / entry["detections"]
        if hashlib.sha256(source.read_bytes()).hexdigest() != entry["detections_sha256"]:
            raise ValueError(f"Detection file changed: {name}")
        labels = json.loads((experiment.ANNOTATIONS / annotation).read_text(encoding="utf-8"))
        frames = tuple(replace(frame, frame_index=i) for i, frame in
                       enumerate(experiment.load_frames(source)[start:end]))
        wall = WallHomography.from_json(experiment.CALIBRATIONS / entry["calibration"])
        pairs = predictions[name]["pairs"]
        classified = [(match["prediction"], True) for match in pairs["matches"]]
        classified += [(pair, False) for pair in pairs["unmatched_predictions"]]
        records = []
        for pair, matched in classified:
            info = path_evidence(frames, wall, pair["contact_frame"], pair["wall_frame"], labels["fps"])
            records.append({**info, "matches_reference": matched})
        output["recordings"][name] = records
        print(name, [(r["contact_frame"], r["wall_frame"], r["matches_reference"],
                      r["connected"], r["coverage"]) for r in records], flush=True)
    with OUT.open("x", encoding="utf-8") as stream:
        json.dump(output, stream, indent=2)
        stream.write("\n")


if __name__ == "__main__":
    main()
