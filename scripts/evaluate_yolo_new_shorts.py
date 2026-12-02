"""Compare a trained local YOLO candidate on two unlabelled YouTube shorts.

This is a technical diagnostic, not an accuracy test or application integration.
"""
from __future__ import annotations

import hashlib
import json
import os
import sys
import time
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
VENDOR = ROOT / "outputs/yolo_local_vendor"
SOURCE = ROOT / "data/incoming/youtube_20261129_new"
TRAIN = ROOT / "outputs/yolo_3youtube_v1"
OUTPUT = ROOT / "outputs/yolo_new_shorts_v1"
os.environ["YOLO_CONFIG_DIR"] = str(ROOT / "outputs/yolo_config")
os.environ["WANDB_DISABLED"] = "true"
os.environ["HF_HUB_OFFLINE"] = "1"
sys.path.insert(0, str(VENDOR))
sys.path.insert(0, str(ROOT / "src"))

import cv2

from tennis_ai_coach.calibration import WallHomography
from tennis_ai_coach.detection import Detection, FrameDetections
from tennis_ai_coach.streaming import StreamingSessionAnalyzer

CLASSES = ("player", "tennis_ball", "tennis_racket")


def sha(path: Path) -> str:
    with path.open("rb") as stream:
        return hashlib.file_digest(stream, "sha256").hexdigest()


def main() -> None:
    if OUTPUT.exists():
        raise FileExistsError(f"Refusing to overwrite {OUTPUT}")
    completion = json.loads((TRAIN / "completed.json").read_text(encoding="utf-8"))
    weights = ROOT / completion["best_checkpoint"]
    if sha(weights) != completion["best_sha256"]:
        raise ValueError("YOLO checkpoint changed after training")
    protocol = json.loads((SOURCE / "diagnostic_protocol.json").read_text(encoding="utf-8"))
    from ultralytics import YOLO

    model = YOLO(str(weights))
    OUTPUT.mkdir(parents=True)
    results = {"model": "YOLO11n locally fine-tuned", "checkpoint_sha256": sha(weights),
        "confidence": .5, "image_size": 640,
        "limitations": ["No event or ball ground truth; not an accuracy comparison.",
          "Approximate first-frame wall calibration; camera motion can invalidate it.",
          "Distance and handedness unknown, so no physical or technique metrics are reported."],
        "videos": {}}
    for name, item in protocol["inputs"].items():
        video = SOURCE / item["file"]
        if sha(video) != item["sha256"]:
            raise ValueError(f"Video changed since protocol: {name}")
        cap = cv2.VideoCapture(str(video))
        if not cap.isOpened():
            raise RuntimeError(f"Cannot open video: {name}")
        expected = int(cap.get(cv2.CAP_PROP_FRAME_COUNT))
        fps = float(cap.get(cv2.CAP_PROP_FPS))
        wall = WallHomography(item["wall_points_approximate"], (item["frame_width"], item["frame_height"]))
        analyzer = StreamingSessionAnalyzer(wall=wall, fps=fps, wall_distance_m=4, handedness="right")
        detections_path = OUTPUT / f"{name}.jsonl"
        started = time.monotonic()
        index = ball_frames = multiple_ball_frames = 0
        with detections_path.open("x", encoding="utf-8") as stream:
            while True:
                ok, frame = cap.read()
                if not ok:
                    break
                height, width = frame.shape[:2]
                if (width, height) != (item["frame_width"], item["frame_height"]):
                    raise ValueError(f"Unexpected dimensions: {name}")
                pred = model.predict(frame, conf=.5, imgsz=640, device=0, verbose=False)[0]
                boxes = []
                rows = []
                for box, confidence, category in zip(pred.boxes.xyxy.cpu().tolist(),
                    pred.boxes.conf.cpu().tolist(), pred.boxes.cls.cpu().tolist()):
                    cls = int(category)
                    if cls not in range(len(CLASSES)):
                        raise ValueError(f"Unexpected class: {cls}")
                    x1, y1, x2, y2 = map(float, box)
                    if x2 <= x1 or y2 <= y1:
                        continue
                    box_obj = Detection(CLASSES[cls], float(confidence), (x1+x2)/2, (y1+y2)/2, x2-x1, y2-y1)
                    boxes.append(box_obj)
                    rows.append({"class": box_obj.label, "confidence": box_obj.confidence,
                                 "x": box_obj.x, "y": box_obj.y, "width": box_obj.width, "height": box_obj.height})
                stream.write(json.dumps({"predictions": {"image": {"width": width, "height": height},
                                                          "predictions": rows}}) + "\n")
                count = sum(d.label == "tennis_ball" for d in boxes)
                ball_frames += count > 0
                multiple_ball_frames += count > 1
                analyzer.ingest(FrameDetections(index, width, height, tuple(boxes)))
                if index % 16 == 15:
                    analyzer.poll_updates()
                index += 1
                if index % 100 == 0:
                    print(f"{name}: {index} frames", flush=True)
        cap.release()
        if index != expected:
            raise ValueError(f"Incomplete video read: {name} ({index}/{expected})")
        result = analyzer.finalize(video_sha256=item["sha256"])
        results["videos"][name] = {"video_sha256": item["sha256"], "frames": index,
            "detections_sha256": sha(detections_path), "frames_with_ball_candidates": ball_frames,
            "frames_with_multiple_ball_candidates": multiple_ball_frames,
            "contact_frames": result["debug"]["accepted_contact_frames"],
            "wall_impact_frames": result["debug"]["wall_impact_frames"],
            "paired_wall_impacts": result["summary"]["paired_wall_impacts"],
            "elapsed_seconds": round(time.monotonic()-started, 2)}
        print(name, results["videos"][name], flush=True)
    (OUTPUT / "results.json").write_text(json.dumps(results, indent=2) + "\n", encoding="utf-8")


if __name__ == "__main__":
    main()
