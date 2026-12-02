"""Render Roboflow Batch Processing detections on their source video.

The structured-results CSV contains one JSON prediction payload per video
frame. This script keeps the CSV row order aligned with the source video,
draws bounding boxes, and writes a small JSON summary next to the output.
"""

from __future__ import annotations

import argparse
import csv
import json
import statistics
from collections import Counter
from pathlib import Path
from typing import Any

import cv2


COLORS: dict[str, tuple[int, int, int]] = {
    "player": (80, 220, 80),
    "tennis_ball": (0, 255, 255),
    "tennis_racket": (255, 80, 220),
}


def load_predictions(
    csv_path: Path, minimum_confidence: float = 0.0
) -> list[list[dict[str, Any]]]:
    """Load one filtered list of predictions per frame from a Roboflow CSV export."""
    frames: list[list[dict[str, Any]]] = []
    with csv_path.open("r", encoding="utf-8-sig", newline="") as handle:
        reader = csv.DictReader(handle)
        if "predictions" not in (reader.fieldnames or []):
            raise ValueError(f"Missing 'predictions' column in {csv_path}")
        for row_number, row in enumerate(reader, start=2):
            try:
                payload = json.loads(row["predictions"])
            except json.JSONDecodeError as exc:
                raise ValueError(f"Invalid prediction JSON at CSV row {row_number}") from exc
            frames.append(
                [
                    prediction
                    for prediction in payload.get("predictions", [])
                    if float(prediction.get("confidence", 0.0)) >= minimum_confidence
                ]
            )
    return frames


def box_corners(prediction: dict[str, Any], width: int, height: int) -> tuple[int, int, int, int]:
    """Convert a center-based Roboflow box to clipped corner coordinates."""
    center_x = float(prediction["x"])
    center_y = float(prediction["y"])
    box_width = float(prediction["width"])
    box_height = float(prediction["height"])
    x1 = max(0, min(width - 1, round(center_x - box_width / 2)))
    y1 = max(0, min(height - 1, round(center_y - box_height / 2)))
    x2 = max(0, min(width - 1, round(center_x + box_width / 2)))
    y2 = max(0, min(height - 1, round(center_y + box_height / 2)))
    return x1, y1, x2, y2


def draw_label(
    frame: Any,
    text: str,
    x: int,
    y: int,
    color: tuple[int, int, int],
    scale: float,
) -> None:
    """Draw a readable label with a filled background."""
    font = cv2.FONT_HERSHEY_SIMPLEX
    thickness = max(1, round(scale * 2))
    (text_width, text_height), baseline = cv2.getTextSize(text, font, scale, thickness)
    top = max(0, y - text_height - baseline - 8)
    cv2.rectangle(frame, (x, top), (x + text_width + 8, y), color, -1)
    cv2.putText(
        frame,
        text,
        (x + 4, y - baseline - 3),
        font,
        scale,
        (20, 20, 20),
        thickness,
        cv2.LINE_AA,
    )


def build_summary(
    predictions_by_frame: list[list[dict[str, Any]]],
    fps: float,
    source_video: Path,
    predictions_csv: Path,
    minimum_confidence: float = 0.0,
) -> dict[str, Any]:
    """Build descriptive detection coverage statistics (not ground-truth recall)."""
    detection_counts: Counter[str] = Counter()
    frames_with_class: Counter[str] = Counter()
    ball_confidences: list[float] = []
    frames_with_multiple_balls = 0
    empty_frames = 0
    longest_ball_gap = 0
    current_ball_gap = 0

    for frame_predictions in predictions_by_frame:
        class_counts = Counter(str(item.get("class", "unknown")) for item in frame_predictions)
        detection_counts.update(class_counts)
        frames_with_class.update(class_counts.keys())
        ball_count = class_counts.get("tennis_ball", 0)
        if ball_count > 1:
            frames_with_multiple_balls += 1
        if not frame_predictions:
            empty_frames += 1
        if ball_count:
            current_ball_gap = 0
        else:
            current_ball_gap += 1
            longest_ball_gap = max(longest_ball_gap, current_ball_gap)
        ball_confidences.extend(
            float(item["confidence"])
            for item in frame_predictions
            if item.get("class") == "tennis_ball"
        )

    frame_count = len(predictions_by_frame)
    ball_frames = frames_with_class.get("tennis_ball", 0)
    return {
        "source_video": str(source_video),
        "predictions_csv": str(predictions_csv),
        "minimum_confidence": minimum_confidence,
        "frames": frame_count,
        "fps": fps,
        "detection_counts": dict(sorted(detection_counts.items())),
        "frames_with_class": dict(sorted(frames_with_class.items())),
        "empty_frames": empty_frames,
        "ball_frame_coverage": round(ball_frames / frame_count, 4) if frame_count else 0.0,
        "frames_with_multiple_balls": frames_with_multiple_balls,
        "ball_confidence": {
            "minimum": min(ball_confidences) if ball_confidences else None,
            "median": statistics.median(ball_confidences) if ball_confidences else None,
            "mean": statistics.fmean(ball_confidences) if ball_confidences else None,
            "maximum": max(ball_confidences) if ball_confidences else None,
        },
        "longest_gap_without_reported_ball_frames": longest_ball_gap,
        "longest_gap_without_reported_ball_seconds": round(longest_ball_gap / fps, 3),
        "interpretation_note": (
            "Coverage and gaps describe model output only; they are not recall or false-negative "
            "metrics because this video has no frame-level detection ground truth."
        ),
    }


def render(
    video_path: Path,
    csv_path: Path,
    output_path: Path,
    minimum_confidence: float = 0.0,
) -> Path:
    """Render predictions and return the path to the JSON summary."""
    predictions_by_frame = load_predictions(csv_path, minimum_confidence)
    capture = cv2.VideoCapture(str(video_path))
    if not capture.isOpened():
        raise RuntimeError(f"Could not open video: {video_path}")

    fps = float(capture.get(cv2.CAP_PROP_FPS))
    width = int(capture.get(cv2.CAP_PROP_FRAME_WIDTH))
    height = int(capture.get(cv2.CAP_PROP_FRAME_HEIGHT))
    video_frame_count = int(capture.get(cv2.CAP_PROP_FRAME_COUNT))
    if fps <= 0 or width <= 0 or height <= 0:
        capture.release()
        raise RuntimeError("Video metadata is invalid")
    if video_frame_count != len(predictions_by_frame):
        capture.release()
        raise ValueError(
            "Prediction rows must match video frames: "
            f"{len(predictions_by_frame)} rows vs {video_frame_count} frames"
        )

    output_path.parent.mkdir(parents=True, exist_ok=True)
    writer = cv2.VideoWriter(
        str(output_path),
        cv2.VideoWriter_fourcc(*"mp4v"),
        fps,
        (width, height),
    )
    if not writer.isOpened():
        capture.release()
        raise RuntimeError(f"Could not create output video: {output_path}")

    scale = max(0.55, min(width, height) / 1080)
    line_thickness = max(2, round(scale * 3))
    frame_index = 0
    while True:
        ok, frame = capture.read()
        if not ok:
            break
        frame_predictions = predictions_by_frame[frame_index]
        for prediction in frame_predictions:
            class_name = str(prediction.get("class", "unknown"))
            confidence = float(prediction.get("confidence", 0.0))
            color = COLORS.get(class_name, (220, 220, 220))
            x1, y1, x2, y2 = box_corners(prediction, width, height)
            cv2.rectangle(frame, (x1, y1), (x2, y2), color, line_thickness)
            draw_label(frame, f"{class_name} {confidence:.2f}", x1, y1, color, scale)
            if class_name == "tennis_ball":
                center = (round(float(prediction["x"])), round(float(prediction["y"])))
                cv2.circle(frame, center, max(4, line_thickness * 2), color, -1)

        timestamp = frame_index / fps
        cv2.putText(
            frame,
            f"frame {frame_index:04d} | {timestamp:06.2f}s",
            (24, 48),
            cv2.FONT_HERSHEY_SIMPLEX,
            scale,
            (255, 255, 255),
            max(2, line_thickness - 1),
            cv2.LINE_AA,
        )
        writer.write(frame)
        frame_index += 1

    capture.release()
    writer.release()

    summary_path = output_path.with_suffix(".summary.json")
    summary = build_summary(
        predictions_by_frame,
        fps,
        video_path,
        csv_path,
        minimum_confidence,
    )
    summary_path.write_text(json.dumps(summary, indent=2), encoding="utf-8")
    return summary_path


def parse_args() -> argparse.Namespace:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--video", type=Path, required=True)
    parser.add_argument("--predictions-csv", type=Path, required=True)
    parser.add_argument("--output", type=Path, required=True)
    parser.add_argument("--minimum-confidence", type=float, default=0.0)
    return parser.parse_args()


def main() -> None:
    args = parse_args()
    if not 0.0 <= args.minimum_confidence <= 1.0:
        raise ValueError("--minimum-confidence must be between 0 and 1")
    summary_path = render(
        args.video,
        args.predictions_csv,
        args.output,
        args.minimum_confidence,
    )
    print(f"Rendered: {args.output.resolve()}")
    print(f"Summary:  {summary_path.resolve()}")


if __name__ == "__main__":
    main()
