"""Evaluate the two frozen ablation models on reviewed session07 events."""

import json
from pathlib import Path

import evaluate_youtube04_events as evaluation
import session07_holdout as holdout

ROOT = Path(__file__).resolve().parents[1]
evaluation.VIDEO = holdout.VIDEO
evaluation.LABELS = holdout.LABELS
evaluation.CALIBRATION = holdout.CALIBRATION
evaluation.PROTOCOL = holdout.PROTOCOL
evaluation.OUT = ROOT / "outputs/session07_holdout_v1"

if __name__ == "__main__":
    protocol = json.loads(holdout.PROTOCOL.read_text(encoding="utf-8"))
    for relative, digest in protocol["event_code_sha256"].items():
        if holdout.sha(ROOT / relative) != digest:
            raise ValueError(f"Frozen evaluation code changed: {relative}")
    evaluation.main()
