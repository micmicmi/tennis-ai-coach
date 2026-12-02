"""Explore filtering large contact-ball boxes; all data are previously observed."""
from dataclasses import replace
from pathlib import Path

import experiment_wall_shortflight as experiment

ROOT = Path(__file__).resolve().parents[1]
experiment.DATA = tuple(
    (name, f"outputs/original_regression_20261129/original_{name}.jsonl", *item[2:])
    if (name := item[0]) in {"session01", "session06", "session07"} else item
    for item in experiment.DATA
)
base_contact_tracks = experiment.contact_tracks


def filter_contact_tracks(frames, temporal=False, *, rule):
    def allowed(detection):
        if detection.label != "tennis_ball":
            return True
        side = min(detection.width, detection.height) if rule == "short" else max(detection.width, detection.height)
        return side <= 45

    return base_contact_tracks(tuple(replace(frame, detections=tuple(d for d in frame.detections if allowed(d)))
                                     for frame in frames), temporal)


def main():
    try:
        for rule in ("short", "long"):
            experiment.OUT = ROOT / f"outputs/ball_size_{rule}_20261129.json"
            experiment.contact_tracks = lambda frames, temporal=False, mode=rule: filter_contact_tracks(
                frames, temporal, rule=mode)
            print(f"SIZE RULE {rule}", flush=True)
            experiment.main()
    finally:
        experiment.contact_tracks = base_contact_tracks


if __name__ == "__main__":
    main()
