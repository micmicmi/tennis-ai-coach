"""Collect original-model detections for additional regression recordings."""
from pathlib import Path

import infer_youtube_comparison as inference

ROOT = Path(__file__).resolve().parents[1]
inference.OUT = ROOT / "outputs/original_additional_20261129"
inference.VIDEOS = {
    "session03": ROOT / "data/raw/session03.mp4",
    "session04": ROOT / "data/raw/session04.mp4",
}
inference.WEIGHTS = {"original": ROOT / "models/roboflow_existing_rfdetr_small/weights_zero_based.pt"}

if __name__ == "__main__":
    inference.main()
