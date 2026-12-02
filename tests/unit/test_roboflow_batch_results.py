from __future__ import annotations

import csv
import json
import sys
import tempfile
import unittest
from pathlib import Path

ROOT = Path(__file__).resolve().parents[2]
sys.path.insert(0, str(ROOT))

from scripts.render_roboflow_batch_results import build_summary, load_predictions


class RoboflowBatchResultsTests(unittest.TestCase):
    def test_load_predictions_applies_minimum_confidence_per_frame(self) -> None:
        payloads = [
            {
                "predictions": [
                    {"class": "tennis_ball", "confidence": 0.49},
                    {"class": "player", "confidence": 0.91},
                ]
            },
            {"predictions": [{"class": "tennis_ball", "confidence": 0.75}]},
        ]
        with tempfile.TemporaryDirectory() as temp_dir:
            csv_path = Path(temp_dir) / "results.csv"
            with csv_path.open("w", encoding="utf-8", newline="") as handle:
                writer = csv.DictWriter(handle, fieldnames=["predictions"])
                writer.writeheader()
                for payload in payloads:
                    writer.writerow({"predictions": json.dumps(payload)})

            frames = load_predictions(csv_path, minimum_confidence=0.5)

        self.assertEqual([[item["class"] for item in frame] for frame in frames], [["player"], ["tennis_ball"]])

    def test_summary_records_the_applied_threshold(self) -> None:
        summary = build_summary(
            [[{"class": "tennis_ball", "confidence": 0.75}], []],
            fps=30.0,
            source_video=Path("session02.mp4"),
            predictions_csv=Path("session02.csv"),
            minimum_confidence=0.5,
        )

        self.assertEqual(summary["minimum_confidence"], 0.5)
        self.assertEqual(summary["frames_with_class"]["tennis_ball"], 1)
        self.assertEqual(summary["ball_frame_coverage"], 0.5)


if __name__ == "__main__":
    unittest.main()
