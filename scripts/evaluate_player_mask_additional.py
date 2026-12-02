"""Evaluate already-chosen experimental settings on two additional draft sessions."""
from pathlib import Path

import experiment_player_mask as mask
import experiment_wall_shortflight as experiment

ROOT = Path(__file__).resolve().parents[1]
experiment.DATA = (
    ("session03", "outputs/original_additional_20261129/original_session03.jsonl", "session03.annotations.v2.json", "session03.wall.v1.json", 0, 682, 2.0),
    ("session04", "outputs/original_additional_20261129/original_session04.jsonl", "session04.annotations.v2.json", "session04.wall.v1.json", 0, 510, 2.0),
)
original_tracks = experiment.contact_tracks


def main():
    try:
        for name, tracks in (("unfiltered", original_tracks), ("player_mask", mask.filtered_tracks)):
            experiment.OUT = ROOT / f"outputs/original_additional_20261129/{name}_events.json"
            experiment.contact_tracks = tracks
            print(f"CONTACT SELECTION {name}", flush=True)
            experiment.main()
    finally:
        experiment.contact_tracks = original_tracks


if __name__ == "__main__":
    main()
