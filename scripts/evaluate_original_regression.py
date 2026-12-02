"""Repeat the wall experiment using original Roboflow weights for regression sessions."""
from pathlib import Path

import experiment_wall_shortflight as experiment

ROOT = Path(__file__).resolve().parents[1]
experiment.OUT = ROOT / "outputs/original_regression_20261129/event_results.json"
experiment.DATA = tuple(
    (name, f"outputs/original_regression_20261129/original_{name}.jsonl", *item[2:])
    if (name := item[0]) in {"session01", "session06", "session07"}
    else item
    for item in experiment.DATA
)

if __name__ == "__main__":
    experiment.main()
