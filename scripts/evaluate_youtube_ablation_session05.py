"""Evaluate both frozen ablation checkpoints on historical session05."""

from __future__ import annotations

import json
import subprocess
from datetime import UTC, datetime
from pathlib import Path

import evaluate_new_detector_session05 as detection

ROOT = Path(__file__).resolve().parents[1]
RUN = ROOT / "outputs/youtube_ablation_v1"
OUT = RUN / "session05_evaluation"
ARMS = ("original_only", "original_plus_youtube")


def main() -> None:
    if OUT.exists():
        raise FileExistsError(f"Refusing to overwrite {OUT}")
    log = (ROOT / "outputs/youtube_ablation_v1.stdout.log").read_text(encoding="utf-8")
    if "Both models trained." not in log:
        raise RuntimeError("Training did not report completion of both arms")
    weights = {name: RUN / name / "checkpoint_best_total.pth" for name in ARMS}
    if not all(path.is_file() for path in weights.values()):
        raise FileNotFoundError("Both validation-selected checkpoints are required")
    OUT.mkdir()
    freeze = {"frozen_at_utc": datetime.now(UTC).isoformat(),
              "checkpoint_sha256": {name: detection.sha256(path) for name, path in weights.items()},
              "selection": "best validation checkpoint from each matched training run",
              "test": "session05 was previously observed; no threshold tuning on it"}
    (OUT / "freeze.json").write_text(json.dumps(freeze, indent=2) + "\n", encoding="utf-8")
    summary = {}
    for name in ARMS:
        if detection.sha256(weights[name]) != freeze["checkpoint_sha256"][name]:
            raise ValueError("A frozen checkpoint changed")
        base = OUT / name
        detection.WEIGHTS = weights[name]
        detection.OUT = base
        detection.main()
        python = ROOT / ".venv/Scripts/python.exe"
        contact, wall, pairing = (base / part for part in ("contact", "wall", "pairing"))
        subprocess.run([str(python), str(ROOT / "scripts/experiment_contacts.py"),
                        "--baseline", str(base), "--output", str(contact), "--allow-test",
                        "--suppression", "nms"], check=True)
        subprocess.run([str(python), str(ROOT / "scripts/experiment_wall_impacts.py"),
                        "--baseline", str(base), "--contact-experiment", str(contact),
                        "--output", str(wall), "--direction-rule", "impulse", "--allow-test"],
                       check=True)
        subprocess.run([str(python), str(ROOT / "scripts/experiment_pairing.py"),
                        "--baseline", str(base), "--contact-experiment", str(contact),
                        "--wall-experiment", str(wall), "--output", str(pairing),
                        "--pose", str(ROOT / "artifacts/runs/pose/session05/test-v1"),
                        "--handedness", "left", "--allow-test"], check=True)
        summary[name] = {}
        for kind, folder in (("contact", contact), ("wall", wall), ("pairing", pairing)):
            data = json.loads((folder / "raw.json").read_text(encoding="utf-8"))
            summary[name][kind] = {tol: data["evaluation"][tol] for tol in ("3", "5")}
    (OUT / "summary.json").write_text(json.dumps(summary, indent=2) + "\n", encoding="utf-8")
    print("Session05 comparison complete", flush=True)


if __name__ == "__main__":
    main()
