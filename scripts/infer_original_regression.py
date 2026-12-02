"""Collect local original-model predictions on sessions 01, 06 and 07."""
from pathlib import Path

import infer_youtube_comparison as inference

ROOT = Path(__file__).resolve().parents[1]
inference.OUT = ROOT / "outputs/original_regression_20261129"
inference.VIDEOS = {
    "session01": ROOT / "data/raw/session01.mp4",
    "session06": ROOT / "data/raw/session06.mp4",
    "session07": ROOT / "data/incoming/session07_holdout_v1/session07.mp4",
}
inference.WEIGHTS = {"original": ROOT / "models/roboflow_existing_rfdetr_small/weights_zero_based.pt"}

if __name__ == "__main__":
    inference.main()
