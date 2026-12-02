"""Compare local YOLO on previously reviewed development videos, not a holdout."""
from __future__ import annotations

import hashlib
import json
import os
import sys
from dataclasses import replace
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
TRAIN = ROOT / "outputs/yolo_3youtube_v1"
OUTPUT = ROOT / "outputs/yolo_reviewed_v1"
ANNOTATIONS = ROOT / "data/annotations"
CALIBRATIONS = ROOT / "data/calibration"
os.environ["YOLO_CONFIG_DIR"] = str(ROOT / "outputs/yolo_config")
os.environ["WANDB_DISABLED"] = "true"
os.environ["HF_HUB_OFFLINE"] = "1"
sys.path.insert(0, str(ROOT / "outputs/yolo_local_vendor"))
sys.path.insert(0, str(ROOT / "src"))

import cv2

from tennis_ai_coach.analytics.pairing import match_pairs
from tennis_ai_coach.calibration import WallHomography
from tennis_ai_coach.detection import Detection, FrameDetections
from tennis_ai_coach.events.contact import match_events
from tennis_ai_coach.streaming import StreamingSessionAnalyzer

VIDEOS = {
    "01": "outputs/continuity_review_20261127/video_01_without_frames_543_545.mp4",
    "02": "data/processed/youtube_wall_20s_/video_02_train_blue.mp4",
    "03": "data/processed/youtube_wall_20s_/video_03_validation_indoor.mp4",
    "session01": "data/raw/session01.mp4",
}
SEGMENTS = {
    "01a": ("01", "youtube_events_v1/youtube_video_01_edited_segment1.annotations.v2.json", "youtube_video_01.wall.v1.json", 0, 543, 5.5),
    "01b": ("01", "youtube_events_v1/youtube_video_01_edited_segment2.annotations.v2.json", "youtube_video_01_edited_segment2.wall.v1.json", 543, 1032, 5.5),
    "02": ("02", "youtube_events_v1/youtube_video_02.annotations.v2.json", "youtube_video_02.fixed_wide.wall.v1.json", 0, 597, 3.7),
    "03": ("03", "youtube_events_v1/youtube_video_03.annotations.v2.json", "youtube_video_03.wall.v1.json", 0, 287, 4.5),
    "session01": ("session01", "session01.annotations.v2.json", "../../outputs/sessions/a2b36ab6-ade7-4ee5-bbca-684e51f0e14e/calibration.json", 0, 660, 2.),
}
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
        raise ValueError("Checkpoint changed after training")
    for key, (video, annotation, _, _, _, _) in SEGMENTS.items():
        labels = json.loads((ANNOTATIONS / annotation).read_text(encoding="utf-8"))
        if labels["video_sha256"].lower() != sha(ROOT / VIDEOS[video]):
            raise ValueError(f"Video hash mismatch: {key}")
    from ultralytics import YOLO

    model = YOLO(str(weights))
    OUTPUT.mkdir(parents=True)
    all_frames = {}
    hashes = {}
    for name, relative in VIDEOS.items():
        video = ROOT / relative
        cap = cv2.VideoCapture(str(video))
        if not cap.isOpened():
            raise RuntimeError(f"Cannot open {video}")
        expected = int(cap.get(cv2.CAP_PROP_FRAME_COUNT))
        frames = []
        path = OUTPUT / f"{name}.jsonl"
        with path.open("x", encoding="utf-8") as stream:
            while True:
                ok, frame = cap.read()
                if not ok:
                    break
                height, width = frame.shape[:2]
                pred = model.predict(frame, conf=.5, imgsz=640, device=0, verbose=False)[0]
                boxes, rows = [], []
                for box, confidence, category in zip(pred.boxes.xyxy.cpu().tolist(),
                        pred.boxes.conf.cpu().tolist(), pred.boxes.cls.cpu().tolist()):
                    cls = int(category)
                    if cls not in range(len(CLASSES)):
                        raise ValueError(f"Unexpected class: {cls}")
                    x1, y1, x2, y2 = map(float, box)
                    if x2 <= x1 or y2 <= y1:
                        continue
                    obj = Detection(CLASSES[cls], float(confidence), (x1+x2)/2, (y1+y2)/2, x2-x1, y2-y1)
                    boxes.append(obj)
                    rows.append({"class": obj.label, "confidence": obj.confidence, "x": obj.x,
                                 "y": obj.y, "width": obj.width, "height": obj.height})
                stream.write(json.dumps({"predictions": {"image": {"width": width, "height": height},
                                                          "predictions": rows}}) + "\n")
                frames.append(FrameDetections(len(frames), width, height, tuple(boxes)))
                if len(frames) % 100 == 0:
                    print(f"{name}: {len(frames)}", flush=True)
        cap.release()
        if len(frames) != expected:
            raise ValueError(f"Incomplete read: {name} ({len(frames)}/{expected})")
        all_frames[name] = frames
        hashes[name] = {"video_sha256": sha(video), "detections_sha256": sha(path)}
    summary = {"checkpoint_sha256": sha(weights), "confidence": .5, "imgsz": 640,
        "scope": "Previously observed development videos; videos 01–03 were used for training; not an independent test.",
        "caveats": "Video01 has two calibrations, video02 has camera movement, no Pose.", "videos": hashes, "segments": {}}
    for name, (video, annotation, calibration, start, end, distance) in SEGMENTS.items():
        labels = json.loads((ANNOTATIONS / annotation).read_text(encoding="utf-8"))
        if len(all_frames[video]) != labels["total_frames"]:
            raise ValueError(f"Annotation frame count mismatch: {name}")
        wall = WallHomography.from_json(CALIBRATIONS / calibration)
        analyzer = StreamingSessionAnalyzer(wall=wall, fps=labels["fps"], wall_distance_m=distance, handedness="right")
        for i, frame in enumerate(all_frames[video][start:end]):
            analyzer.ingest(replace(frame, frame_index=i))
            if i % 16 == 15:
                analyzer.poll_updates()
        result = analyzer.finalize()
        refs = {kind: [e["frame"]-start for e in labels["events"] if e["event_type"] == kind
                       and e["certainty"] == "certain"] for kind in ("contact", "wall_impact")}
        grouped = {}
        for event in labels["events"]:
            if event["certainty"] == "certain":
                grouped.setdefault(event["shot_id"], {})[event["event_type"]] = event["frame"]-start
        pairs = [(v["contact"], v["wall_impact"]) for v in grouped.values()
                 if "contact" in v and "wall_impact" in v]
        pred_pairs = [(s["contact_frame"], s["wall_impact_frame"]) for s in result["shots"]
                      if s["wall_impact_status"] == "paired"]
        summary["segments"][name] = {
            "contacts": match_events(result["debug"]["accepted_contact_frames"], refs["contact"], 3),
            "walls": match_events(result["debug"]["wall_impact_frames"], refs["wall_impact"], 3),
            "pairs": match_pairs(pred_pairs, pairs, contact_tolerance=3, wall_tolerance=3)}
        print(name, *(summary["segments"][name]["walls"][k] for k in ("tp", "fp", "fn")), flush=True)
    (OUTPUT / "results.json").write_text(json.dumps(summary, indent=2) + "\n", encoding="utf-8")


if __name__ == "__main__":
    main()
