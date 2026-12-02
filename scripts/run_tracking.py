"""Render raw ball observations against a conservative Kalman baseline."""

from __future__ import annotations

import argparse
import csv
import sys
from collections import Counter
from dataclasses import asdict, replace
from datetime import UTC, datetime
from pathlib import Path

import cv2

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT))
sys.path.insert(0, str(ROOT / "src"))

from scripts.run_pose import atomic_json, file_sha256, resolve_session
from tennis_ai_coach.detection import load_roboflow_frames
from tennis_ai_coach.tracking.kalman import BallTracker, TrackerConfig


def run(session_id: str, detections_path: Path, output: Path | None = None,
        *, recovery: bool = False, allow_test: bool = False) -> Path:
    row, video = resolve_session(session_id, allow_test=allow_test)
    if file_sha256(video) != row["sha256"].upper():
        raise ValueError("Source video hash differs from dataset manifest")
    detections = load_roboflow_frames(detections_path)
    capture = cv2.VideoCapture(str(video))
    fps = capture.get(cv2.CAP_PROP_FPS)
    width = int(capture.get(cv2.CAP_PROP_FRAME_WIDTH))
    height = int(capture.get(cv2.CAP_PROP_FRAME_HEIGHT))
    count = int(capture.get(cv2.CAP_PROP_FRAME_COUNT))
    if not capture.isOpened() or fps <= 0 or count != len(detections):
        capture.release()
        raise ValueError("Video metadata or detection frame count mismatch")
    run_id = datetime.now(UTC).strftime("%Y%m%dT%H%M%SZ")
    output = output or ROOT / "artifacts/runs/tracking" / session_id / run_id
    if output.exists() and any(output.iterdir()):
        capture.release()
        raise FileExistsError("Tracking output must be empty")
    output.mkdir(parents=True, exist_ok=True)
    config = TrackerConfig(recovery_enabled=recovery)
    manifest = {
        "schema_version": 1, "status": "running", "run_id": run_id,
        "session_id": session_id, "split": row["split"],
        "video": str(video), "video_sha256": file_sha256(video),
        "detections": str(detections_path), "detections_sha256": file_sha256(detections_path),
        "fps": fps, "frame_width": width, "frame_height": height,
        "settings": asdict(config), "velocity_units": "pixels_per_frame",
        "scope": "availability_not_tracking_accuracy",
        "recovery": "two_consecutive_strong_detections" if recovery else "disabled",
        "threshold_status": "provisional_train_baseline_not_validated",
    }
    atomic_json(output / "manifest.json", manifest)
    writer = cv2.VideoWriter(
        str(output / "raw_vs_kalman.mp4"), cv2.VideoWriter_fourcc(*"mp4v"),
        fps, (width, height),
    )
    tracker = BallTracker(config)
    records = []
    try:
        if not writer.isOpened():
            raise RuntimeError("Could not open overlay writer")
        for index, frame_detections in enumerate(detections):
            ok, image = capture.read()
            if not ok:
                raise RuntimeError(f"Source video stopped at frame {index}")
            if frame_detections.frame_width is not None and (
                frame_detections.frame_width != width or frame_detections.frame_height != height
            ):
                raise ValueError(f"Detector dimensions differ from source at frame {index}")
            record = tracker.update(replace(
                frame_detections, frame_width=width, frame_height=height,
            ))
            record["timestamp_ms"] = round(1000 * index / fps)
            records.append(record)
            if record["raw_x"] is not None:
                cv2.circle(image, (round(record["raw_x"]), round(record["raw_y"])),
                           16, (255, 190, 0), 3)
            if record["x"] is not None:
                point = (round(record["x"]), round(record["y"]))
                color = (50, 220, 50) if record["observed"] else (0, 165, 255)
                cv2.drawMarker(image, point, color, cv2.MARKER_CROSS, 24, 3)
            cv2.putText(image, f"{index} | {record['status']} | segment {record['segment_id']}",
                        (20, 45), cv2.FONT_HERSHEY_SIMPLEX, 0.85, (255, 255, 255), 2)
            cv2.putText(image, "RAW cyan circle | OBSERVED green + | PREDICTED orange +",
                        (20, 80), cv2.FONT_HERSHEY_SIMPLEX, 0.6, (255, 255, 255), 2)
            writer.write(image)
        with (output / "tracks.csv").open("w", encoding="utf-8", newline="") as handle:
            csv_writer = csv.DictWriter(handle, fieldnames=list(records[0]))
            csv_writer.writeheader()
            csv_writer.writerows(records)
        statuses = Counter(record["status"] for record in records)
        metrics = {
            "processed_frames": len(records),
            "raw_frames": sum(r["raw_x"] is not None for r in records),
            "observed_frames": sum(r["observed"] for r in records),
            "predicted_frames": statuses["predicted"],
            "track_available_frames": sum(r["x"] is not None for r in records),
            "segments": tracker.segment_id, "status_counts": dict(statuses),
            "recovered_frames": statuses["recovered"],
            "scope": "availability_not_tracking_accuracy",
        }
        atomic_json(output / "metrics.json", metrics)
        (output / "analysis.md").write_text(
            "# Tracking baseline\n\n"
            "Raw selects the highest-confidence ball; Kalman selects the nearest gated ball. "
            "Green crosses are filtered observations; orange crosses are predictions. "
            "Coverage describes availability, not position accuracy. Recovered status marks "
            "a restart from two consecutive strong detections. Event detection is not evaluated.\n",
            encoding="utf-8",
        )
        (output / "decision.md").write_text(
            "# Decision\n\nKeep as a provisional train baseline. Evaluate position error, "
            "association failures and gaps against manual labels before accepting thresholds. "
            "Do not use predicted points alone to confirm contact or wall impact.\n",
            encoding="utf-8",
        )
        manifest.update(status="completed", completed_at=datetime.now(UTC).isoformat())
        manifest["outputs"] = ["tracks.csv", "metrics.json", "raw_vs_kalman.mp4",
                               "analysis.md", "decision.md"]
        atomic_json(output / "manifest.json", manifest)
    except Exception:
        manifest["status"] = "failed"
        atomic_json(output / "manifest.json", manifest)
        raise
    finally:
        capture.release()
        writer.release()
    return output


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("session_id")
    parser.add_argument("--detections", required=True, type=Path)
    parser.add_argument("--output", type=Path)
    parser.add_argument("--recovery", action="store_true")
    parser.add_argument("--allow-test", action="store_true")
    args = parser.parse_args()
    print(run(args.session_id, args.detections, args.output,
              recovery=args.recovery, allow_test=args.allow_test))
