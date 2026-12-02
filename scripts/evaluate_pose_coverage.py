"""Measure MediaPipe availability on frames where the detector reports a player."""

from __future__ import annotations

import argparse
import hashlib
import json
import os
import sys
from datetime import UTC, datetime
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "src"))

from tennis_ai_coach.detection import load_roboflow_frames
from tennis_ai_coach.pose.coverage import load_pose_availability, player_conditioned_coverage


def file_sha256(path: Path) -> str:
    digest = hashlib.sha256()
    with path.open("rb") as handle:
        for block in iter(lambda: handle.read(1024 * 1024), b""):
            digest.update(block)
    return digest.hexdigest().upper()


def atomic_json(path: Path, payload: dict) -> None:
    path.parent.mkdir(parents=True, exist_ok=True)
    temporary = path.with_suffix(path.suffix + ".tmp")
    temporary.write_text(
        json.dumps(payload, ensure_ascii=False, indent=2, allow_nan=False) + "\n",
        encoding="utf-8",
    )
    os.replace(temporary, path)


def evaluate(
    pose_run: Path,
    detections_csv: Path,
    *,
    output: Path | None = None,
    minimum_player_confidence: float | None = None,
    allow_test: bool = False,
) -> Path:
    """Evaluate one completed Pose run against a frame-aligned detector export."""
    manifest_path = pose_run / "run_manifest.json"
    pose_metrics_path = pose_run / "metrics.csv"
    if not manifest_path.is_file() or not pose_metrics_path.is_file():
        raise FileNotFoundError("Pose run must contain run_manifest.json and metrics.csv")
    if not detections_csv.is_file():
        raise FileNotFoundError(f"Missing detector export: {detections_csv}")

    manifest = json.loads(manifest_path.read_text(encoding="utf-8"))
    if manifest.get("status") != "completed":
        raise ValueError("Pose run must be completed before coverage evaluation")
    if manifest.get("split") == "test" and not allow_test:
        raise ValueError("The final test is sealed; pass --allow-test only after criteria freeze")

    pose_frames = load_pose_availability(pose_metrics_path)
    detection_frames = load_roboflow_frames(detections_csv)
    summary = player_conditioned_coverage(
        pose_frames,
        detection_frames,
        minimum_player_confidence=minimum_player_confidence,
    )
    summary.update(
        {
            "session_id": manifest.get("session_id"),
            "split": manifest.get("split"),
            "pose_run_id": manifest.get("run_id"),
            "pose_metrics_csv": str(pose_metrics_path),
            "pose_metrics_sha256": file_sha256(pose_metrics_path),
            "detections_csv": str(detections_csv),
            "detections_sha256": file_sha256(detections_csv),
            "confidence_policy": (
                "detector_export_threshold_only"
                if minimum_player_confidence is None
                else "explicit_additional_filter"
            ),
            "created_at": datetime.now(UTC).isoformat(),
        }
    )
    output = output or pose_run / "player_conditioned_coverage.json"
    atomic_json(output, summary)
    return output


def main() -> None:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--pose-run", type=Path, required=True)
    parser.add_argument("--detections-csv", type=Path, required=True)
    parser.add_argument("--output", type=Path)
    parser.add_argument("--minimum-player-confidence", type=float)
    parser.add_argument("--allow-test", action="store_true")
    args = parser.parse_args()
    try:
        output = evaluate(
            args.pose_run,
            args.detections_csv,
            output=args.output,
            minimum_player_confidence=args.minimum_player_confidence,
            allow_test=args.allow_test,
        )
    except (FileNotFoundError, TypeError, ValueError) as exc:
        raise SystemExit(str(exc)) from exc
    print(f"Player-conditioned Pose coverage: {output.resolve()}")


if __name__ == "__main__":
    main()
