"""Explore excluding large ball boxes over the lower player region; no app changes."""
from dataclasses import replace
from pathlib import Path

import experiment_wall_shortflight as experiment

ROOT = Path(__file__).resolve().parents[1]
experiment.DATA = tuple(
    (name, f"outputs/original_regression_20261129/original_{name}.jsonl", *item[2:])
    if (name := item[0]) in {"session01", "session06", "session07"} else item
    for item in experiment.DATA
)
original_tracks = experiment.contact_tracks


def filtered_tracks(frames, temporal=False):
    cleaned = []
    for frame in frames:
        players = [d for d in frame.detections if d.label == "player" and d.confidence >= .5]
        def allowed(ball, *, height=frame.frame_height, player_boxes=players):
            if ball.label != "tennis_ball" or min(ball.width, ball.height) <= 25 * height / 1920:
                return True
            return not any(abs(ball.x-p.x) <= p.width/2 and
                           p.y+p.height*.25 <= ball.y <= p.y+p.height*.55 for p in player_boxes)
        cleaned.append(replace(frame, detections=tuple(d for d in frame.detections if allowed(d))))
    return original_tracks(tuple(cleaned), temporal)


def main():
    experiment.OUT = ROOT / "outputs/player_lower_box_experiment_20261129.json"
    experiment.contact_tracks = filtered_tracks
    try:
        experiment.main()
    finally:
        experiment.contact_tracks = original_tracks


if __name__ == "__main__":
    main()
