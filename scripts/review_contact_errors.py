"""Review frozen training contact errors without changing labels or thresholds."""

from __future__ import annotations

import argparse
import json
import math
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT))
sys.path.insert(0, str(ROOT / "src"))

from scripts.run_pose import atomic_json, file_sha256
from tennis_ai_coach.detection import load_roboflow_frames


def frame_evidence(frame, minimum_confidence: float) -> dict:
    """Report detector inputs, distinguishing missing detections from physical absence."""
    balls = [d for d in frame.detections
             if d.label == "tennis_ball" and d.confidence >= minimum_confidence]
    rackets = [d for d in frame.detections
               if d.label == "tennis_racket" and d.confidence >= minimum_confidence]
    ball = max(balls, key=lambda d: d.confidence) if balls else None
    distance = min((math.hypot(ball.x - r.x, ball.y - r.y) for r in rackets),
                   default=None) if ball else None
    return {"frame_index": frame.frame_index, "qualified_ball_count": len(balls),
            "qualified_racket_count": len(rackets),
            "raw_ball_confidence": ball.confidence if ball else None,
            "raw_center_distance_px": distance,
            "same_frame_ball_and_racket": bool(ball and rackets)}


def run(baseline: Path, experiment: Path, output: Path) -> dict:
    source = baseline / "manifest.json"
    tracking = json.loads(source.read_text(encoding="utf-8"))
    frozen = json.loads((experiment / "manifest.json").read_text(encoding="utf-8"))
    if frozen["split"] != "train" or tracking["split"] != "train":
        raise ValueError("Error review is restricted to training sessions")
    if frozen["status"] != "completed" or tracking["status"] != "completed":
        raise ValueError("Both source runs must be completed")
    if frozen["baseline_manifest_sha256"] != file_sha256(source):
        raise ValueError("Baseline manifest differs from frozen experiment")
    video, detections = Path(tracking["video"]), Path(tracking["detections"])
    labels = ROOT / f'data/annotations/{frozen["session_id"]}.annotations.v2.json'
    for path, key in ((video, "video_sha256"), (detections, "detections_sha256"),
                      (labels, "annotations_sha256")):
        if file_sha256(path) != frozen[key]:
            raise ValueError(f"Frozen input hash mismatch: {key}")
    results = json.loads((experiment / "results.json").read_text(encoding="utf-8"))
    variants = {name: json.loads((experiment / f"{name}.json").read_text(encoding="utf-8"))
                for name in ("raw", "kalman", "recovery")}
    for name, variant in variants.items():
        if (variant["settings"] != frozen["contact_settings"]
                or len(variant["candidates"]) != results[name]["candidates"]
                or [e["frame_index"] for e in variant["events"]] != results[name]["event_frames"]
                or variant["evaluation"] != results[name]["evaluation"]):
            raise ValueError("Saved variant differs from frozen experiment summary")
    targets = sorted({f for result in results.values()
                      for key in ("unmatched_references", "unmatched_predictions")
                      for f in result["evaluation"]["3"][key]})
    frames = tuple(load_roboflow_frames(detections))
    if output.exists() and any(output.iterdir()):
        raise FileExistsError("Review output must be empty")
    cases = []
    for target in targets:
        nearby = range(max(0, target - 5), min(len(frames), target + 6))
        cases.append({
            "frame_index": target,
            "classification": ("unmatched_reference" if target in frozen["reference_frames"]
                               else "unmatched_prediction_not_confirmed_false_positive"),
            "visual_review": "pending", "annotation_changes": "none",
            "frames": [frame_evidence(frames[i], frozen["contact_settings"]["minimum_confidence"])
                       for i in nearby],
            "candidate_groups": {
                name: {"candidates": [c for c in variant["candidates"]
                                      if abs(c["frame_index"] - target) <= 5],
                       "groups": [e for e in variant["events"]
                                  if e["group_start"] <= target <= e["group_end"]]}
                for name, variant in variants.items()},
        })
    manifest = {"schema_version": 1, "session_id": frozen["session_id"], "split": "train",
                "scope": "input_error_diagnosis_not_new_accuracy_evaluation",
                "source_hashes": {p.as_posix(): file_sha256(p) for p in
                                  [source, experiment / "manifest.json",
                                   experiment / "results.json", *[experiment / f"{n}.json"
                                                                 for n in variants]]},
                "video_sha256": frozen["video_sha256"],
                "detections_sha256": frozen["detections_sha256"],
                "annotations_sha256": frozen["annotations_sha256"],
                "contact_settings": frozen["contact_settings"],
                "labels_review_status": frozen["annotations_status"],
                "case_frames": targets, "window_radius_frames": 5}
    atomic_json(output / "manifest.json", manifest)
    atomic_json(output / "diagnostics.json", {"cases": cases})
    render_evidence(video, frames, targets, output, frozen["contact_settings"]["minimum_confidence"])
    return {"case_frames": targets, "output": str(output)}


def render_evidence(video, frames, targets, output, confidence):
    """Source frames above detector overlays; no predicted or manual centers drawn."""
    import cv2

    capture = cv2.VideoCapture(str(video))
    try:
        for target in targets:
            columns = []
            indices = [max(0, min(len(frames) - 1, target + offset)) for offset in (-2, 0, 2)]
            for index in indices:
                capture.set(cv2.CAP_PROP_POS_FRAMES, index)
                ok, original = capture.read()
                if not ok:
                    raise RuntimeError(f"Cannot decode frame {index}")
                overlay = original.copy()
                for d in frames[index].detections:
                    if d.label not in ("tennis_ball", "tennis_racket") or d.confidence < confidence:
                        continue
                    color = (0, 210, 255) if d.label == "tennis_ball" else (80, 200, 60)
                    cv2.rectangle(overlay, (round(d.x - d.width / 2), round(d.y - d.height / 2)),
                                  (round(d.x + d.width / 2), round(d.y + d.height / 2)), color, 4)
                    cv2.putText(overlay, f"{d.label} {d.confidence:.2f}",
                                (max(0, round(d.x - d.width / 2)), max(28, round(d.y - d.height / 2)-8)),
                                cv2.FONT_HERSHEY_SIMPLEX, .8, color, 2, cv2.LINE_AA)
                panels = []
                for image, title in ((original, "SOURCE"), (overlay, "DETECTOR >= 0.50")):
                    panel = cv2.resize(image, (360, 640))
                    panel = cv2.copyMakeBorder(panel, 30, 0, 0, 0, cv2.BORDER_CONSTANT,
                                                value=(20, 25, 40))
                    cv2.putText(panel, f"Frame {index} | {title}", (10, 21),
                                cv2.FONT_HERSHEY_SIMPLEX, .5, (255, 255, 255), 1, cv2.LINE_AA)
                    panels.append(panel)
                columns.append(cv2.vconcat(panels))
            path = output / f"contact-review-{target}.jpg"
            if not cv2.imwrite(str(path), cv2.hconcat(columns)):
                raise RuntimeError("Cannot write contact review image")
            atomic_json(path.with_suffix(".json"), {
                "frames": indices, "rows": ["unaltered_source_resized", "detector_overlay"],
                "image_sha256": file_sha256(path), "source_crop": "full_frame",
            })
    finally:
        capture.release()


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--baseline", type=Path, required=True)
    parser.add_argument("--experiment", type=Path, required=True)
    parser.add_argument("--output", type=Path, required=True)
    args = parser.parse_args()
    print(json.dumps(run(args.baseline, args.experiment, args.output)))
