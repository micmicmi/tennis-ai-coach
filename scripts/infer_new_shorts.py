"""Collect frozen original-model detections for two user-provided shorts."""
from pathlib import Path

import infer_youtube_comparison as inference

ROOT = Path(__file__).resolve().parents[1]
FOLDER = ROOT / "data/incoming/youtube_20261129_new"
inference.OUT = ROOT / "outputs/youtube_new_20261129"
inference.VIDEOS = {
    "ATrguZby6H4": FOLDER / "youtube_05.mp4",
    "T1U_highres": FOLDER / "youtube_06_1024p.mp4",
    "T1U_h264": FOLDER / "youtube_06_720p.mp4",
}
inference.WEIGHTS = {"original": ROOT / "models/roboflow_existing_rfdetr_small/weights_zero_based.pt"}

if __name__ == "__main__":
    inference.main()
