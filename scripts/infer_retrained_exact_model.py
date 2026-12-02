"""Evaluate a completed retraining using the original one-based classifier slots."""
from __future__ import annotations

import json

import infer_exact_original_sessions as sessions
import infer_exact_original_short as short

ROOT = short.ROOT
RUN = ROOT / "outputs/exact_original_youtube_train_20261129"
COMPLETE = RUN / "completed.json"


def main():
    if not COMPLETE.is_file():
        raise ValueError("Training has not been recorded as completed; refusing evaluation")
    completed = json.loads(COMPLETE.read_text(encoding="utf-8"))
    weights = RUN / "checkpoint_best_total.pth"
    if short.sha(weights) != completed["checkpoint_sha256"]:
        raise ValueError("Checkpoint hash mismatch")
    short.WEIGHTS = sessions.WEIGHTS = weights
    short.EXPECTED = sessions.EXPECTED = completed["checkpoint_sha256"]
    short.OUT = ROOT / "outputs/retrained_exact_short_20261129"
    sessions.OUT = ROOT / "outputs/retrained_exact_sessions_20261129"
    print("Evaluating completed checkpoint:", completed["checkpoint_sha256"], flush=True)
    short.main()
    sessions.main()


if __name__ == "__main__":
    main()
