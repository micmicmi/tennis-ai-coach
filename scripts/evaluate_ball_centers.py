"""Compare a frozen, fully annotated sample with its original tracking run."""

import argparse
import csv
import json
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT))
sys.path.insert(0, str(ROOT / "src"))

from scripts.run_pose import atomic_json, file_sha256
from tennis_ai_coach.tracking.evaluation import evaluate_centers


def run(labels_path: Path, output: Path) -> None:
    labels = json.loads(labels_path.read_text(encoding="utf-8"))
    tracks_path = Path(labels["tracking_run"]) / "tracks.csv"
    if file_sha256(tracks_path) != labels["tracks_sha256"]:
        raise ValueError("Tracking output differs from the frozen sample")
    with tracks_path.open(encoding="utf-8", newline="") as handle:
        tracks = list(csv.DictReader(handle))
    result = evaluate_centers(labels["labels"], tracks,
                              labels["frame_width"], labels["frame_height"])
    result.update(session_id=labels["session_id"], split=labels["split"],
                  annotator=labels["annotator"], review_status=labels["review_status"],
                  labels_sha256=file_sha256(labels_path), tracks_sha256=file_sha256(tracks_path))
    atomic_json(output, result)


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--labels", type=Path, required=True)
    parser.add_argument("--output", type=Path, required=True)
    args = parser.parse_args()
    run(args.labels, args.output)
