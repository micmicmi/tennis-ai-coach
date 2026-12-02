"""Run the MediaPipe Pose baseline and save frame-aligned review evidence."""

from __future__ import annotations

import argparse
import csv
import hashlib
import importlib.metadata
import json
import os
import sys
from collections import Counter
from datetime import UTC, datetime
from pathlib import Path

try:
    import cv2
except ImportError as error:  # pragma: no cover
    raise SystemExit("Install the pose extra: uv sync --extra pose") from error


ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "src"))

from tennis_ai_coach.pose import MIN_VISIBILITY, MediaPipePoseEstimator
from tennis_ai_coach.pose.drawing import draw_pose
from tennis_ai_coach.pose.geometry import POSE_METRIC_NAMES
from tennis_ai_coach.pose.serialization import pose_record

MANIFEST = ROOT / "data/manifests/video_manifest.csv"
RAW_DIR = ROOT / "data/raw"
DEFAULT_MODEL = ROOT / "models/pose/pose_landmarker_full.task"
RUNS_DIR = ROOT / "artifacts/runs/pose"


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


def resolve_session(session_id: str, *, allow_test: bool = False) -> tuple[dict[str, str], Path]:
    with MANIFEST.open(encoding="utf-8", newline="") as handle:
        rows = {row["session_id"]: row for row in csv.DictReader(handle)}
    if session_id not in rows:
        raise ValueError(f"Unknown session: {session_id}")
    row = rows[session_id]
    if row["included"].lower() != "true" or row["split"] == "excluded":
        raise ValueError(f"{session_id} is excluded from the active experiment")
    if row["split"] == "test" and not allow_test:
        raise ValueError(
            "The final test is sealed; pass --allow-test only after the baseline is frozen"
        )
    video_path = RAW_DIR / row["active_filename"]
    if not video_path.is_file():
        raise FileNotFoundError(f"Missing source video: {video_path}")
    return row, video_path


def run(
    session_id: str,
    model_path: Path,
    *,
    output_dir: Path | None = None,
    max_frames: int | None = None,
    allow_test: bool = False,
) -> Path:
    if max_frames is not None and max_frames <= 0:
        raise ValueError("max_frames must be positive")
    row, video_path = resolve_session(session_id, allow_test=allow_test)
    if not model_path.is_file():
        raise FileNotFoundError(f"Missing MediaPipe pose model: {model_path}")

    run_id = datetime.now(UTC).strftime("%Y%m%dT%H%M%SZ")
    output_dir = output_dir or RUNS_DIR / session_id / run_id
    if output_dir.exists() and any(output_dir.iterdir()):
        raise FileExistsError(f"Output directory is not empty: {output_dir}")
    evidence_dir = output_dir / "evidence"
    evidence_dir.mkdir(parents=True, exist_ok=True)

    capture = cv2.VideoCapture(str(video_path))
    if not capture.isOpened():
        raise RuntimeError(f"Could not open video: {video_path}")
    fps = float(capture.get(cv2.CAP_PROP_FPS))
    width = int(capture.get(cv2.CAP_PROP_FRAME_WIDTH))
    height = int(capture.get(cv2.CAP_PROP_FRAME_HEIGHT))
    source_frames = int(capture.get(cv2.CAP_PROP_FRAME_COUNT))
    if fps <= 0 or width <= 0 or height <= 0:
        capture.release()
        raise RuntimeError("Video metadata is invalid")

    overlay_path = evidence_dir / "pose_overlay.mp4"
    writer = cv2.VideoWriter(
        str(overlay_path),
        cv2.VideoWriter_fourcc(*"mp4v"),
        fps,
        (width, height),
    )
    if not writer.isOpened():
        capture.release()
        raise RuntimeError(f"Could not create overlay video: {overlay_path}")

    video_hash = file_sha256(video_path)
    if video_hash != row["sha256"].upper():
        capture.release()
        writer.release()
        raise ValueError("Source video SHA256 does not match the dataset manifest")

    manifest_payload = {
        "schema_version": 1,
        "run_id": run_id,
        "status": "running",
        "session_id": session_id,
        "split": row["split"],
        "video": str(video_path.relative_to(ROOT)).replace("\\", "/"),
        "video_sha256": video_hash,
        "model": str(model_path.relative_to(ROOT)).replace("\\", "/"),
        "model_sha256": file_sha256(model_path),
        "mediapipe_version": importlib.metadata.version("mediapipe"),
        "fps": fps,
        "frame_width": width,
        "frame_height": height,
        "source_frames": source_frames,
        "max_frames": max_frames,
        "min_visibility": MIN_VISIBILITY,
        "created_at": datetime.now(UTC).isoformat(),
    }
    atomic_json(output_dir / "run_manifest.json", manifest_payload)

    processed = detected = 0
    metric_counts: Counter[str] = Counter()
    jsonl_path = evidence_dir / "pose_frames.jsonl"
    csv_path = output_dir / "metrics.csv"
    try:
        with (
            MediaPipePoseEstimator(model_path) as estimator,
            jsonl_path.open("w", encoding="utf-8") as jsonl,
            csv_path.open("w", encoding="utf-8", newline="") as metrics_file,
        ):
            csv_writer = csv.DictWriter(
                metrics_file,
                fieldnames=["frame_index", "timestamp_ms", "pose_detected", *POSE_METRIC_NAMES],
            )
            csv_writer.writeheader()
            while max_frames is None or processed < max_frames:
                ok, frame = capture.read()
                if not ok:
                    break
                pose = estimator.predict(frame, frame_index=processed, fps=fps)
                record = pose_record(pose)
                jsonl.write(json.dumps(record, ensure_ascii=False, allow_nan=False) + "\n")
                csv_writer.writerow(
                    {
                        "frame_index": record["frame_index"],
                        "timestamp_ms": record["timestamp_ms"],
                        "pose_detected": record["pose_detected"],
                        **record["metrics"],
                    }
                )
                detected += int(record["pose_detected"])
                metric_counts.update(
                    name for name, value in record["metrics"].items() if value is not None
                )
                overlay = draw_pose(frame, pose)
                cv2.putText(
                    overlay,
                    f"frame={processed} pose={'yes' if record['pose_detected'] else 'no'}",
                    (24, 42),
                    cv2.FONT_HERSHEY_SIMPLEX,
                    1.0,
                    (255, 255, 255),
                    2,
                    cv2.LINE_AA,
                )
                writer.write(overlay)
                processed += 1
                if processed % 100 == 0:
                    print(f"Processed {processed} frames")
    finally:
        capture.release()
        writer.release()

    coverage = detected / processed if processed else 0.0
    metrics = {
        "processed_frames": processed,
        "pose_detected_frames": detected,
        "pose_frame_coverage": round(coverage, 6),
        "metric_coverage": {
            name: round(metric_counts[name] / processed, 6) if processed else 0.0
            for name in POSE_METRIC_NAMES
        },
        "scope": "coverage_and_availability_not_landmark_accuracy",
    }
    atomic_json(output_dir / "metrics.json", metrics)
    (output_dir / "analysis.md").write_text(
        "# Pose baseline analysis\n\n"
        f"Processed {processed} frames; pose was present in {detected} "
        f"({coverage:.1%}). This is coverage, not landmark accuracy.\n",
        encoding="utf-8",
    )
    (output_dir / "decision.md").write_text(
        "# Decision\n\n"
        "Review the overlay on occlusion, out-of-frame and motion-blur frames before "
        "using pose metrics as contact or coaching evidence.\n",
        encoding="utf-8",
    )
    manifest_payload["status"] = "completed"
    manifest_payload["completed_at"] = datetime.now(UTC).isoformat()
    manifest_payload["outputs"] = {
        "landmarks": "evidence/pose_frames.jsonl",
        "overlay": "evidence/pose_overlay.mp4",
        "frame_metrics": "metrics.csv",
        "summary": "metrics.json",
    }
    atomic_json(output_dir / "run_manifest.json", manifest_payload)
    print(f"Pose run complete: {output_dir}")
    return output_dir


def main() -> None:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("session_id", help="Session from data/manifests/video_manifest.csv")
    parser.add_argument("--model", type=Path, default=DEFAULT_MODEL)
    parser.add_argument("--output", type=Path)
    parser.add_argument("--max-frames", type=int)
    parser.add_argument("--allow-test", action="store_true")
    args = parser.parse_args()
    try:
        run(
            args.session_id,
            args.model,
            output_dir=args.output,
            max_frames=args.max_frames,
            allow_test=args.allow_test,
        )
    except (FileNotFoundError, FileExistsError, RuntimeError, ValueError) as error:
        raise SystemExit(str(error)) from error


if __name__ == "__main__":
    main()
