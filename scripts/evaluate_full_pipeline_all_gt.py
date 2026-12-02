"""Full-pipeline benchmark (Old Model + Legacy Pipeline vs New v2 Model + Integrated Fix 1+2)
across ALL 11 Ground-Truth videos (12 annotated segments) in the project:
- Indoor sessions: session01, session02, session03, session04, session05 (test), session06, session07 (holdout)
- YouTube court clips: youtube_01 (seg1 + seg2), youtube_02, youtube_03, youtube_04 (test)

Computes all 5 pipeline layers:
1. Contact NMS (racket-ball contacts)
2. Wall Impulse (wall impacts)
3. Pairing (contact-to-wall shot pairs)
4. Stroke Classification (Forehand / Backhand via MediaPipe Pose + handedness)
5. MediaPipe Pose Coverage (player-conditioned pose availability & valid shoulders at contact)
"""
from __future__ import annotations

import argparse
import hashlib
import json
import os
import shutil
import sys
from dataclasses import replace
from datetime import UTC, datetime
from pathlib import Path
from typing import Any

os.environ.setdefault("HF_HUB_OFFLINE", "1")
os.environ.setdefault("DO_NOT_TRACK", "1")

ROOT = Path(__file__).resolve().parents[1]
OUT_DIR = ROOT / "outputs/full_pipeline_all_gt_20261201"
DET_DIR = OUT_DIR / "detections"
POSE_DIR = OUT_DIR / "poses"
STAGE_EVIDENCE = ROOT / "reports/process/stages/25-exact-original-retrain/full-pipeline-all-gt.json"

OLD_WEIGHTS = ROOT / "models/roboflow_existing_rfdetr_small/weights.pt"
OLD_SHA256 = "71f7d65cae32ef0f3175e7dc1134de89607aef9487345a860cf647cfd51351a9"
NEW_WEIGHTS = ROOT / "models/rfdetr_small_hard_frames_v2/weights.pt"
NEW_SHA256 = "2fed23ddff4db64403989c41e98253287b2bf83b99cef913a6484e3defd39336"


VIDEO_SOURCES: dict[str, dict[str, Any]] = {
    "session01": {
        "video": ROOT / "data/raw/session01.mp4",
        "pose_jsonl": ROOT / "artifacts/runs/pose/session01/20261114T132556Z/evidence/pose_frames.jsonl",
        "existing_old": ROOT / "outputs/exact_original_sessions_20261129/session01.jsonl",
        "existing_new": ROOT / "outputs/stage4_v2_eval_20261130/detections/session01.jsonl",
    },
    "session02": {
        "video": ROOT / "data/raw/session02.mp4",
        "pose_jsonl": ROOT / "artifacts/runs/pose/session02/train-v1/evidence/pose_frames.jsonl",
        "existing_old": ROOT / "outputs/exact_original_sessions_20261129/session02.jsonl",
        "existing_new": ROOT / "outputs/stage4_v2_eval_20261130/detections/session02.jsonl",
    },
    "session03": {
        "video": ROOT / "data/raw/session03.mp4",
        "pose_jsonl": ROOT / "artifacts/runs/pose/session03/validation-v1/evidence/pose_frames.jsonl",
        "existing_old": ROOT / "outputs/exact_original_sessions_20261129/session03.jsonl",
        "existing_new": ROOT / "outputs/stage4_v2_eval_20261130/detections/session03.jsonl",
    },
    "session04": {
        "video": ROOT / "data/raw/session04.mp4",
        "pose_jsonl": ROOT / "artifacts/runs/pose/session04/validation-v1/evidence/pose_frames.jsonl",
    },
    "session05": {
        "video": ROOT / "data/raw/session05.mp4",
        "pose_jsonl": ROOT / "artifacts/runs/pose/session05/test-v1/evidence/pose_frames.jsonl",
    },
    "session06": {
        "video": ROOT / "data/raw/session06.mp4",
        "pose_jsonl": ROOT / "artifacts/runs/pose/session06/train-v1/evidence/pose_frames.jsonl",
        "existing_old": ROOT / "outputs/original_regression_20261129/original_session06.jsonl",
    },
    "session07": {
        "video": ROOT / "data/incoming/session07_holdout_v1/session07.mp4",
        "existing_old": ROOT / "outputs/original_regression_20261129/original_session07.jsonl",
    },
    "youtube_01": {
        "video": ROOT / "outputs/continuity_review_20261127/video_01_without_frames_543_545.mp4",
        "existing_new": ROOT / "outputs/stage4_v2_eval_20261130/detections/youtube_01.jsonl",
        "crop_cache_new": ROOT / "outputs/fix1_fix2_windowed_20261201/crop_windows/youtube_01.json",
    },
    "youtube_02": {
        "video": ROOT / "data/processed/youtube_wall_20s_/video_02_train_blue.mp4",
        "existing_new": ROOT / "outputs/stage4_v2_eval_20261130/detections/youtube_02.jsonl",
        "crop_cache_new": ROOT / "outputs/fix1_fix2_windowed_20261201/crop_windows/youtube_02.json",
    },
    "youtube_03": {
        "video": ROOT / "data/processed/youtube_wall_20s_/video_03_validation_indoor.mp4",
        "existing_new": ROOT / "outputs/stage4_v2_eval_20261130/detections/youtube_03.jsonl",
        "crop_cache_new": ROOT / "outputs/fix1_fix2_windowed_20261201/crop_windows/youtube_03.json",
    },
    "youtube_04": {
        "video": ROOT / "data/incoming/youtube_04.mp4",
        "existing_old": ROOT / "outputs/exact_original_short_20261129/exact_original_youtube_04.jsonl",
        "existing_new": ROOT / "outputs/stage4_v2_eval_20261130/detections/youtube_04.jsonl",
        "crop_cache_new": ROOT / "outputs/fix1_fix2_windowed_20261201/crop_windows/youtube_04.json",
    },
}


SEGMENTS: list[dict[str, Any]] = [
    {
        "id": "session01",
        "video_id": "session01",
        "domain": "indoor",
        "split": "train",
        "annotations": ROOT / "data/annotations/session01.annotations.v2.json",
        "calibration": ROOT / "data/calibration/session01.wall.v1.json",
        "start": 0,
        "end": 660,
        "distance_m": 2.0,
        "handedness": "right",
    },
    {
        "id": "session02",
        "video_id": "session02",
        "domain": "indoor",
        "split": "train",
        "annotations": ROOT / "data/annotations/session02.annotations.v2.json",
        "calibration": ROOT / "data/calibration/session02.wall.v1.json",
        "start": 0,
        "end": 1085,
        "distance_m": 2.0,
        "handedness": "right",
    },
    {
        "id": "session03",
        "video_id": "session03",
        "domain": "indoor",
        "split": "validation",
        "annotations": ROOT / "data/annotations/session03.annotations.v2.json",
        "calibration": ROOT / "data/calibration/session03.wall.v1.json",
        "start": 0,
        "end": 682,
        "distance_m": 2.0,
        "handedness": "left",
    },
    {
        "id": "session04",
        "video_id": "session04",
        "domain": "indoor",
        "split": "validation",
        "annotations": ROOT / "data/annotations/session04.annotations.v2.json",
        "calibration": ROOT / "data/calibration/session04.wall.v1.json",
        "start": 0,
        "end": 510,
        "distance_m": 2.0,
        "handedness": "left",
    },
    {
        "id": "session06",
        "video_id": "session06",
        "domain": "indoor",
        "split": "train",
        "annotations": ROOT / "data/annotations/session06.annotations.v2.json",
        "calibration": ROOT / "data/calibration/session06.wall.v1.json",
        "start": 0,
        "end": 1246,
        "distance_m": 2.0,
        "handedness": "left",
    },
    {
        "id": "session05",
        "video_id": "session05",
        "domain": "indoor",
        "split": "test",
        "annotations": ROOT / "data/annotations/sealed_test/session05.annotations.v2.json",
        "calibration": ROOT / "data/calibration/sealed_test/session05.wall.v1.json",
        "start": 0,
        "end": 569,
        "distance_m": 2.0,
        "handedness": "left",
    },
    {
        "id": "session07",
        "video_id": "session07",
        "domain": "indoor",
        "split": "holdout",
        "annotations": ROOT / "data/annotations/sealed_test/session07.holdout_v1.annotations.v2.json",
        "calibration": ROOT / "data/calibration/sealed_test/session07.wall.v1.json",
        "start": 0,
        "end": 467,
        "distance_m": 2.0,
        "handedness": "left",
    },
    {
        "id": "youtube_01a",
        "video_id": "youtube_01",
        "domain": "youtube",
        "split": "train",
        "annotations": ROOT / "data/annotations/youtube_events_v1/youtube_video_01_edited_segment1.annotations.v2.json",
        "calibration": ROOT / "data/calibration/youtube_video_01.wall.v1.json",
        "start": 0,
        "end": 543,
        "distance_m": 5.5,
        "handedness": "right",
    },
    {
        "id": "youtube_01b",
        "video_id": "youtube_01",
        "domain": "youtube",
        "split": "train",
        "annotations": ROOT / "data/annotations/youtube_events_v1/youtube_video_01_edited_segment2.annotations.v2.json",
        "calibration": ROOT / "data/calibration/youtube_video_01_edited_segment2.wall.v1.json",
        "start": 543,
        "end": 1032,
        "distance_m": 5.5,
        "handedness": "right",
    },
    {
        "id": "youtube_02",
        "video_id": "youtube_02",
        "domain": "youtube",
        "split": "train",
        "annotations": ROOT / "data/annotations/youtube_events_v1/youtube_video_02.annotations.v2.json",
        "calibration": ROOT / "data/calibration/youtube_video_02.common.wall.v1.json",
        "start": 0,
        "end": 597,
        "distance_m": 3.7,
        "handedness": "right",
    },
    {
        "id": "youtube_03",
        "video_id": "youtube_03",
        "domain": "youtube",
        "split": "validation",
        "annotations": ROOT / "data/annotations/youtube_events_v1/youtube_video_03.annotations.v2.json",
        "calibration": ROOT / "data/calibration/youtube_video_03.wall.v1.json",
        "start": 0,
        "end": 287,
        "distance_m": 4.5,
        "handedness": "right",
    },
    {
        "id": "youtube_04",
        "video_id": "youtube_04",
        "domain": "youtube",
        "split": "test",
        "annotations": ROOT / "data/annotations/youtube_events_v1/youtube_video_04.annotations.v2.json",
        "calibration": ROOT / "data/calibration/sealed_test/youtube_video_04.wall.v1.json",
        "start": 0,
        "end": 381,
        "distance_m": 4.5,
        "handedness": "right",
    },
]


def sha256(path: Path) -> str:
    with path.open("rb") as stream:
        return hashlib.file_digest(stream, "sha256").hexdigest()


def infer_detections() -> None:
    """Run offline RF-DETR inference in .venv-rfdetr-train for any missing video JSONLs."""
    import cv2
    import torch
    from rfdetr import RFDETRSmall

    if sha256(OLD_WEIGHTS) != OLD_SHA256:
        raise ValueError("Old weights SHA256 mismatch")
    if sha256(NEW_WEIGHTS) != NEW_SHA256:
        raise ValueError("New weights SHA256 mismatch")
    if not torch.cuda.is_available():
        raise RuntimeError("CUDA is required for full-video inference")

    labels_map = {1: "player", 2: "tennis_ball", 3: "tennis_racket"}

    for arm, weights_path in (("old", OLD_WEIGHTS), ("new", NEW_WEIGHTS)):
        arm_dir = DET_DIR / arm
        arm_dir.mkdir(parents=True, exist_ok=True)
        predictor = None

        for vid_id, spec in VIDEO_SOURCES.items():
            target = arm_dir / f"{vid_id}.jsonl"
            existing = spec.get(f"existing_{arm}")
            if not target.is_file() and existing is not None and Path(existing).is_file():
                shutil.copy2(existing, target)
                print(f"[{arm}] Reused verified detections for {vid_id}", flush=True)
                continue
            if target.is_file():
                continue

            if predictor is None:
                print(f"[{arm}] Loading {weights_path.name} on CUDA...", flush=True)
                model = RFDETRSmall(pretrain_weights=str(weights_path), num_classes=3, device="cuda")
                predictor = model.inference(compile=False)

            video_path = Path(spec["video"])
            cap = cv2.VideoCapture(str(video_path))
            if not cap.isOpened():
                raise RuntimeError(f"Failed to open {video_path}")
            partial = target.with_suffix(".partial.jsonl")
            count = 0
            with partial.open("w", encoding="utf-8") as out:
                while True:
                    ok, bgr = cap.read()
                    if not ok:
                        break
                    h, w = bgr.shape[:2]
                    rgb = cv2.cvtColor(bgr, cv2.COLOR_BGR2RGB)
                    dets = predictor.predict(rgb, threshold=0.50)
                    preds = []
                    for xyxy, conf, cid in zip(dets.xyxy, dets.confidence, dets.class_id):
                        cid_int = int(cid)
                        if cid_int not in labels_map:
                            continue
                        x1, y1, x2, y2 = [float(v) for v in xyxy]
                        preds.append(
                            {
                                "class": labels_map[cid_int],
                                "confidence": float(conf),
                                "x": (x1 + x2) / 2.0,
                                "y": (y1 + y2) / 2.0,
                                "width": x2 - x1,
                                "height": y2 - y1,
                            }
                        )
                    rec = {"predictions": {"image": {"width": w, "height": h}, "predictions": preds}}
                    out.write(json.dumps(rec, separators=(",", ":")) + "\n")
                    count += 1
            cap.release()
            partial.replace(target)
            print(f"[{arm}] Inferred {vid_id} ({count} frames)", flush=True)


def _load_or_compute_poses(vid_id: str) -> dict[int, Any]:
    """Load cached MediaPipe Pose frames or compute & cache them for videos without prior Pose runs."""
    sys.path.insert(0, str(ROOT / "src"))
    from tennis_ai_coach.pose import Landmark, MediaPipePoseEstimator, PoseFrame
    from tennis_ai_coach.video import VideoReader

    spec = VIDEO_SOURCES[vid_id]
    POSE_DIR.mkdir(parents=True, exist_ok=True)
    source_jsonl = spec.get("pose_jsonl")
    cache_jsonl = Path(source_jsonl) if source_jsonl and Path(source_jsonl).is_file() else (POSE_DIR / f"{vid_id}.pose.jsonl")

    if not cache_jsonl.is_file():
        print(f"[pose] Running MediaPipe Pose on {vid_id}...", flush=True)
        estimator = MediaPipePoseEstimator(ROOT / "models/pose/pose_landmarker_full.task")
        reader = VideoReader(spec["video"])
        partial = cache_jsonl.with_suffix(".partial.jsonl")
        try:
            fps = reader.fps
            with partial.open("w", encoding="utf-8") as out:
                for idx, frame_bgr in reader.frames():
                    pf = estimator.predict(frame_bgr, frame_index=idx, fps=fps)
                    if pf is not None and pf.landmarks:
                        lm_dict = {
                            k: {
                                "x": lm.x,
                                "y": lm.y,
                                "z": lm.z,
                                "visibility": lm.visibility,
                                "presence": lm.presence,
                            }
                            for k, lm in pf.landmarks.items()
                        }
                        row = {
                            "frame_index": idx,
                            "timestamp_ms": pf.timestamp_ms,
                            "frame_width": pf.frame_width,
                            "frame_height": pf.frame_height,
                            "pose_detected": True,
                            "landmarks": lm_dict,
                        }
                    else:
                        row = {
                            "frame_index": idx,
                            "timestamp_ms": round(1000.0 * idx / fps),
                            "frame_width": reader.width,
                            "frame_height": reader.height,
                            "pose_detected": False,
                            "landmarks": {},
                        }
                    out.write(json.dumps(row, separators=(",", ":")) + "\n")
        finally:
            reader.close()
            estimator.close()
        partial.replace(cache_jsonl)

    poses: dict[int, PoseFrame] = {}
    for line in cache_jsonl.read_text(encoding="utf-8").splitlines():
        if not line.strip():
            continue
        row = json.loads(line)
        if not row.get("pose_detected") or not row.get("landmarks"):
            continue
        landmarks = {
            name: Landmark(
                x=float(lm["x"]),
                y=float(lm["y"]),
                z=float(lm.get("z", 0.0)),
                visibility=float(lm["visibility"]),
                presence=float(lm["presence"]) if lm.get("presence") is not None else None,
            )
            for name, lm in row["landmarks"].items()
        }
        poses[int(row["frame_index"])] = PoseFrame(
            frame_index=int(row["frame_index"]),
            timestamp_ms=int(row.get("timestamp_ms", 0)),
            frame_width=int(row["frame_width"]),
            frame_height=int(row["frame_height"]),
            landmarks=landmarks,
        )
    return poses


def _prf(tp: int, fp: int, fn: int) -> dict[str, Any]:
    prec = tp / (tp + fp) if (tp + fp) > 0 else 0.0
    rec = tp / (tp + fn) if (tp + fn) > 0 else 0.0
    f1 = 2 * prec * rec / (prec + rec) if (prec + rec) > 0 else 0.0
    return {
        "tp": tp,
        "fp": fp,
        "fn": fn,
        "precision": round(prec, 4),
        "recall": round(rec, 4),
        "f1": round(f1, 4),
    }


def eval_pipeline() -> None:
    """Evaluate Old vs New full pipeline across all 12 Ground-Truth segments."""
    sys.path.insert(0, str(ROOT))
    sys.path.insert(0, str(ROOT / "scripts"))
    sys.path.insert(0, str(ROOT / "src"))

    from experiment_wall_shortflight import reference_pairs
    from tennis_ai_coach.analytics import PairingConfig, flight_window_frames, match_pairs
    from tennis_ai_coach.calibration import WallHomography
    from tennis_ai_coach.detection import Detection, FrameDetections, load_roboflow_frames
    from tennis_ai_coach.events.contact import ContactConfig, detect_contacts, match_events
    from tennis_ai_coach.events.wall_impact import WallImpulseConfig
    from tennis_ai_coach.pose import PoseFrame
    from tennis_ai_coach.streaming import StreamingSessionAnalyzer

    poses_by_video = {vid_id: _load_or_compute_poses(vid_id) for vid_id in VIDEO_SOURCES}
    dets_by_arm_video: dict[str, dict[str, tuple[FrameDetections, ...]]] = {"old": {}, "new": {}}
    for arm in ("old", "new"):
        for vid_id in VIDEO_SOURCES:
            dets_by_arm_video[arm][vid_id] = load_roboflow_frames(DET_DIR / arm / f"{vid_id}.jsonl")

    def build_supplemental_wall_frames(
        seg_frames: tuple[FrameDetections, ...],
        crop_cache_path: Path | None,
        start_offset: int,
        wall: WallHomography,
        fps: float,
        width: int,
        height: int,
        wall_cfg: WallImpulseConfig,
    ) -> tuple[dict[int, FrameDetections], int]:
        coverage = float(WallHomography.assess_points(wall.points, width, height)["coverage_ratio"])
        if coverage >= 0.42 or crop_cache_path is None or not crop_cache_path.is_file():
            return {}, 0
        crop_dict = json.loads(crop_cache_path.read_text(encoding="utf-8"))["frames"]
        raw_tracks = []
        for f in seg_frames:
            balls = [d for d in f.detections if d.label == "tennis_ball" and d.confidence >= 0.50]
            best = max(balls, key=lambda d: d.confidence, default=None)
            raw_tracks.append(
                {
                    "frame_index": f.frame_index,
                    "x": best.x if best else None,
                    "y": best.y if best else None,
                    "observed": best is not None,
                    "confidence": best.confidence if best else None,
                    "segment_id": 0,
                }
            )
        contacts = [int(e["frame_index"]) for e in detect_contacts(seg_frames, raw_tracks, ContactConfig())["events"]]
        if not contacts:
            return {}, 0
        lower, upper = flight_window_frames(fps, PairingConfig())
        res_scale = wall_cfg.reference_height_px / float(height) if height > 0 else 1.0

        def in_roi(x: float, y: float, w_px: float, h_px: float) -> bool:
            u, v = wall.image_to_wall((x, y))
            return (
                wall_cfg.min_u <= u <= wall_cfg.max_u
                and wall_cfg.min_v <= v <= wall_cfg.max_v
                and min(w_px, h_px) * res_scale <= wall_cfg.max_median_min_side_px
            )

        n_f = len(seg_frames)
        padded: set[int] = set()
        cropped_count = 0
        wall_map: dict[int, FrameDetections] = {}
        for ci, cf in enumerate(contacts):
            next_c = contacts[ci + 1] if ci + 1 < len(contacts) else n_f
            w_lo = max(0, cf + lower)
            w_hi = min(n_f - 1, cf + upper, next_c - 1)
            for idx in range(max(0, w_lo - 2), min(n_f - 1, w_hi + 2) + 1):
                padded.add(idx)

        for idx in sorted(padded):
            ff = seg_frames[idx]
            full_in_wall = [
                d for d in ff.detections if d.label == "tennis_ball" and d.confidence >= 0.50 and in_roi(d.x, d.y, d.width, d.height)
            ]
            if full_in_wall:
                wall_map[idx] = FrameDetections(idx, width, height, (max(full_in_wall, key=lambda d: d.confidence),))
                continue
            cropped_count += 1
            c_preds = crop_dict.get(str(start_offset + idx), [])
            valid_c = [
                p for p in c_preds if p["confidence"] >= 0.25 and in_roi(p["x"], p["y"], p["width"], p["height"])
            ]
            if valid_c:
                best_p = max(valid_c, key=lambda p: p["confidence"])
                det = Detection(
                    "tennis_ball",
                    max(float(best_p["confidence"]), 0.55),
                    float(best_p["x"]),
                    float(best_p["y"]),
                    float(best_p["width"]),
                    float(best_p["height"]),
                )
                wall_map[idx] = FrameDetections(idx, width, height, (det,))
            else:
                non_ball = tuple(d for d in ff.detections if d.label != "tennis_ball")
                wall_map[idx] = FrameDetections(idx, width, height, non_ball)
        return wall_map, cropped_count

    segment_results: dict[str, Any] = {}

    for seg in SEGMENTS:
        seg_id = seg["id"]
        vid_id = seg["video_id"]
        start, end = seg["start"], seg["end"]
        labels = json.loads(Path(seg["annotations"]).read_text(encoding="utf-8"))
        cal = json.loads(Path(seg["calibration"]).read_text(encoding="utf-8"))
        wall = WallHomography.from_payload(cal)
        fps = float(labels["fps"])
        w, h = int(cal["frame_width"]), int(cal["frame_height"])
        vid_poses = poses_by_video[vid_id]

        gt_contacts_events = [
            e for e in labels["events"]
            if start <= e["frame"] < end and e["event_type"] == "contact" and e["certainty"] == "certain"
        ]
        gt_contacts = [int(e["frame"]) - start for e in gt_contacts_events]
        gt_stroke_by_c = {
            int(e["frame"]) - start: e["stroke"]
            for e in gt_contacts_events
            if e.get("stroke") in ("forehand", "backhand")
        }
        gt_walls = [
            int(e["frame"]) - start
            for e in labels["events"]
            if start <= e["frame"] < end and e["event_type"] == "wall_impact" and e["certainty"] == "certain"
        ]
        gt_pairs = [
            (c - start, wf - start)
            for c, wf in reference_pairs(labels, 0)
            if start <= c < end and start <= wf < end
        ]

        seg_arms: dict[str, Any] = {}
        for mode_name, det_arm, adaptive, use_crop in (
            ("old_system", "old", False, False),
            ("new_v2_detector_only", "new", False, False),
            ("new_system", "new", True, True),
        ):
            raw_slice = dets_by_arm_video[det_arm][vid_id][start:end]
            seg_frames = tuple(
                replace(f, frame_index=i, frame_width=w, frame_height=h)
                for i, f in enumerate(raw_slice)
            )
            wall_cfg = WallImpulseConfig(
                normalize_to_reference=adaptive,
                enable_2d_rebound_fallback=adaptive,
            )
            supp_map: dict[int, FrameDetections] = {}
            crop_frames_used = 0
            if use_crop:
                supp_map, crop_frames_used = build_supplemental_wall_frames(
                    seg_frames,
                    VIDEO_SOURCES[vid_id].get("crop_cache_new"),
                    start,
                    wall,
                    fps,
                    w,
                    h,
                    wall_cfg,
                )

            analyzer = StreamingSessionAnalyzer(
                wall=wall,
                fps=fps,
                wall_distance_m=seg["distance_m"],
                handedness=seg["handedness"],
                contact_config=ContactConfig(suppression="nms"),
                wall_config=wall_cfg,
                pairing_config=PairingConfig(),
            )
            player_frames = 0
            pose_on_player_frames = 0
            valid_shoulders_on_player = 0

            for local_i, det_f in enumerate(seg_frames):
                global_i = start + local_i
                has_player = det_f.has_class("player")
                pf_local: PoseFrame | None = None
                if has_player:
                    player_frames += 1
                    pf_global = vid_poses.get(global_i)
                    if pf_global is not None and pf_global.landmarks:
                        pose_on_player_frames += 1
                        pf_local = PoseFrame(
                            frame_index=local_i,
                            timestamp_ms=pf_global.timestamp_ms,
                            frame_width=pf_global.frame_width,
                            frame_height=pf_global.frame_height,
                            landmarks=pf_global.landmarks,
                        )
                        ls = pf_local.landmarks.get("left_shoulder")
                        rs = pf_local.landmarks.get("right_shoulder")
                        if ls and rs and ls.visibility >= 0.65 and rs.visibility >= 0.65:
                            valid_shoulders_on_player += 1
                analyzer.ingest(det_f, pf_local, wall_frame_detections=supp_map.get(local_i))

            final_res = analyzer.finalize()
            shots = final_res["shots"]
            shot_by_c = {int(s["contact_frame"]): s for s in shots}
            pred_contacts = sorted(shot_by_c.keys())
            pred_pairs = [
                (int(s["contact_frame"]), int(s["wall_impact_frame"]))
                for s in shots
                if s.get("wall_impact_frame") is not None and s.get("wall_impact_status") != "not_detected"
            ]
            unpaired_w = [int(uw["wall_frame"]) for uw in final_res["debug"]["unpaired_walls"]]
            pred_walls = sorted([wf for _, wf in pred_pairs] + unpaired_w)

            by_tol: dict[str, Any] = {}
            for tol in (3, 5):
                mc = match_events(pred_contacts, gt_contacts, tol)
                mw = match_events(pred_walls, gt_walls, tol)
                mp = match_pairs(pred_pairs, gt_pairs, contact_tolerance=tol, wall_tolerance=tol)

                # Stroke evaluation on matched contacts & matched pairs
                stroke_matched_contacts = 0
                stroke_classified = 0
                stroke_correct = 0
                stroke_abstain = 0
                valid_pose_at_matched_contact = 0
                for m in mc["matches"]:
                    ref_c = int(m["reference"])
                    pred_c = int(m["prediction"])
                    gt_st = gt_stroke_by_c.get(ref_c)
                    shot = shot_by_c[pred_c]
                    if shot["pose_quality"]["source"] == "measured" and shot["stroke_reason"] != "missing_or_low_visibility_pose":
                        valid_pose_at_matched_contact += 1
                    if gt_st is None:
                        continue
                    stroke_matched_contacts += 1
                    pred_st = shot["stroke_type"]
                    if pred_st in ("forehand", "backhand"):
                        stroke_classified += 1
                        if pred_st == gt_st:
                            stroke_correct += 1
                    else:
                        stroke_abstain += 1

                pair_stroke_total = 0
                pair_stroke_classified = 0
                pair_stroke_correct = 0
                for m in mp["matches"]:
                    ref_c = int(m["reference"]["contact_frame"])
                    pred_c = int(m["prediction"]["contact_frame"])
                    gt_st = gt_stroke_by_c.get(ref_c)
                    if gt_st is None:
                        continue
                    pair_stroke_total += 1
                    pred_st = shot_by_c[pred_c]["stroke_type"]
                    if pred_st in ("forehand", "backhand"):
                        pair_stroke_classified += 1
                        if pred_st == gt_st:
                            pair_stroke_correct += 1

                by_tol[str(tol)] = {
                    "contacts": _prf(mc["tp"], mc["fp"], mc["fn"]),
                    "walls": _prf(mw["tp"], mw["fp"], mw["fn"]),
                    "pairs": _prf(mp["tp"], mp["fp"], mp["fn"]),
                    "stroke_on_contacts": {
                        "matched_gt_strokes": stroke_matched_contacts,
                        "classified": stroke_classified,
                        "correct": stroke_correct,
                        "abstain_unknown": stroke_abstain,
                        "valid_pose_at_contact": valid_pose_at_matched_contact,
                    },
                    "stroke_on_pairs": {
                        "matched_gt_pairs": pair_stroke_total,
                        "classified": pair_stroke_classified,
                        "correct": pair_stroke_correct,
                    },
                }

            seg_arms[mode_name] = {
                "total_frames": len(seg_frames),
                "crop_frames_used": crop_frames_used,
                "pose": {
                    "total_frames": len(seg_frames),
                    "player_frames": player_frames,
                    "pose_on_player_frames": pose_on_player_frames,
                    "valid_shoulders_on_player": valid_shoulders_on_player,
                    "player_coverage": round(player_frames / max(len(seg_frames), 1), 4),
                    "pose_conditioned_coverage": round(pose_on_player_frames / max(player_frames, 1), 4),
                },
                "by_tolerance": by_tol,
            }

        segment_results[seg_id] = {
            "video_id": vid_id,
            "domain": seg["domain"],
            "split": seg["split"],
            "gt": {
                "contacts": len(gt_contacts),
                "walls": len(gt_walls),
                "pairs": len(gt_pairs),
                "strokes": len(gt_stroke_by_c),
            },
            "arms": seg_arms,
        }
        print(
            f"[eval] {seg_id}: old pairs±5={seg_arms['old_system']['by_tolerance']['5']['pairs']['tp']}/{len(gt_pairs)} "
            f"-> new pairs±5={seg_arms['new_system']['by_tolerance']['5']['pairs']['tp']}/{len(gt_pairs)}",
            flush=True,
        )

    # Aggregate groups
    group_defs = {
        "all_gt_11_videos": [s["id"] for s in SEGMENTS],
        "indoor_all_7": [s["id"] for s in SEGMENTS if s["domain"] == "indoor"],
        "indoor_dev_val_5": ["session01", "session02", "session03", "session04", "session06"],
        "indoor_historical_6": ["session01", "session02", "session03", "session04", "session05", "session06"],
        "session05_final_test": ["session05"],
        "session07_holdout": ["session07"],
        "indoor_tests_05_07": ["session05", "session07"],
        "youtube_all_4": [s["id"] for s in SEGMENTS if s["domain"] == "youtube"],
        "youtube_dev_val_01_03": ["youtube_01a", "youtube_01b", "youtube_02", "youtube_03"],
        "youtube_04_test": ["youtube_04"],
        "all_heldout_tests": ["session05", "session07", "youtube_04"],
    }

    groups_out: dict[str, Any] = {}
    for g_name, seg_ids in group_defs.items():
        gt_sum = {
            k: sum(segment_results[sid]["gt"][k] for sid in seg_ids)
            for k in ("contacts", "walls", "pairs", "strokes")
        }
        arms_agg: dict[str, Any] = {}
        for mode_name in ("old_system", "new_v2_detector_only", "new_system"):
            tot_frames = sum(segment_results[sid]["arms"][mode_name]["total_frames"] for sid in seg_ids)
            crop_used = sum(segment_results[sid]["arms"][mode_name]["crop_frames_used"] for sid in seg_ids)
            pl_f = sum(segment_results[sid]["arms"][mode_name]["pose"]["player_frames"] for sid in seg_ids)
            po_f = sum(segment_results[sid]["arms"][mode_name]["pose"]["pose_on_player_frames"] for sid in seg_ids)
            sh_f = sum(segment_results[sid]["arms"][mode_name]["pose"]["valid_shoulders_on_player"] for sid in seg_ids)

            tol_agg: dict[str, Any] = {}
            for tol in ("3", "5"):
                layer_agg: dict[str, Any] = {}
                for layer in ("contacts", "walls", "pairs"):
                    tp = sum(segment_results[sid]["arms"][mode_name]["by_tolerance"][tol][layer]["tp"] for sid in seg_ids)
                    fp = sum(segment_results[sid]["arms"][mode_name]["by_tolerance"][tol][layer]["fp"] for sid in seg_ids)
                    fn = sum(segment_results[sid]["arms"][mode_name]["by_tolerance"][tol][layer]["fn"] for sid in seg_ids)
                    layer_agg[layer] = _prf(tp, fp, fn)

                sc_tot = sum(segment_results[sid]["arms"][mode_name]["by_tolerance"][tol]["stroke_on_contacts"]["matched_gt_strokes"] for sid in seg_ids)
                sc_cls = sum(segment_results[sid]["arms"][mode_name]["by_tolerance"][tol]["stroke_on_contacts"]["classified"] for sid in seg_ids)
                sc_cor = sum(segment_results[sid]["arms"][mode_name]["by_tolerance"][tol]["stroke_on_contacts"]["correct"] for sid in seg_ids)
                sc_abs = sum(segment_results[sid]["arms"][mode_name]["by_tolerance"][tol]["stroke_on_contacts"]["abstain_unknown"] for sid in seg_ids)
                sc_pos = sum(segment_results[sid]["arms"][mode_name]["by_tolerance"][tol]["stroke_on_contacts"]["valid_pose_at_contact"] for sid in seg_ids)

                sp_tot = sum(segment_results[sid]["arms"][mode_name]["by_tolerance"][tol]["stroke_on_pairs"]["matched_gt_pairs"] for sid in seg_ids)
                sp_cls = sum(segment_results[sid]["arms"][mode_name]["by_tolerance"][tol]["stroke_on_pairs"]["classified"] for sid in seg_ids)
                sp_cor = sum(segment_results[sid]["arms"][mode_name]["by_tolerance"][tol]["stroke_on_pairs"]["correct"] for sid in seg_ids)

                layer_agg["stroke_on_contacts"] = {
                    "matched_gt_strokes": sc_tot,
                    "classified": sc_cls,
                    "correct": sc_cor,
                    "abstain_unknown": sc_abs,
                    "valid_pose_at_contact": sc_pos,
                    "accuracy_when_classified": round(sc_cor / sc_cls, 4) if sc_cls > 0 else None,
                    "end_to_end_recall_of_gt": round(sc_cor / max(gt_sum["strokes"], 1), 4),
                }
                layer_agg["stroke_on_pairs"] = {
                    "matched_gt_pairs": sp_tot,
                    "classified": sp_cls,
                    "correct": sp_cor,
                    "accuracy_when_classified": round(sp_cor / sp_cls, 4) if sp_cls > 0 else None,
                }
                tol_agg[tol] = layer_agg

            arms_agg[mode_name] = {
                "total_frames": tot_frames,
                "crop_frames_used": crop_used,
                "pose": {
                    "total_frames": tot_frames,
                    "player_frames": pl_f,
                    "pose_on_player_frames": po_f,
                    "valid_shoulders_on_player": sh_f,
                    "player_coverage": round(pl_f / max(tot_frames, 1), 4),
                    "pose_conditioned_coverage": round(po_f / max(pl_f, 1), 4),
                    "valid_shoulders_coverage": round(sh_f / max(pl_f, 1), 4),
                },
                "by_tolerance": tol_agg,
            }
        groups_out[g_name] = {"segments": seg_ids, "gt": gt_sum, "arms": arms_agg}

    payload = {
        "created_at_utc": datetime.now(UTC).isoformat(),
        "models": {
            "old_system": {
                "weights": OLD_WEIGHTS.relative_to(ROOT).as_posix(),
                "sha256": OLD_SHA256,
                "pipeline": "Contact NMS + Legacy WallImpulseConfig (-4.0 unnormalized) + Pairing + MediaPipe Pose",
            },
            "new_system": {
                "weights": NEW_WEIGHTS.relative_to(ROOT).as_posix(),
                "sha256": NEW_SHA256,
                "pipeline": "Contact NMS + Adaptive 2D WallImpulseConfig (Fix #1) + Conditional Windowed Wall-Crop <0.42 (Fix #2) + Pairing + MediaPipe Pose",
            },
        },
        "groups": groups_out,
        "segments": segment_results,
    }
    OUT_DIR.mkdir(parents=True, exist_ok=True)
    STAGE_EVIDENCE.parent.mkdir(parents=True, exist_ok=True)
    for dst in (OUT_DIR / "results.json", STAGE_EVIDENCE):
        dst.write_text(json.dumps(payload, ensure_ascii=False, indent=2) + "\n", encoding="utf-8")
    print(f"Saved full-pipeline benchmark to {STAGE_EVIDENCE}", flush=True)


def main() -> None:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--infer-detections", action="store_true")
    parser.add_argument("--eval-pipeline", action="store_true")
    args = parser.parse_args()
    if args.infer_detections:
        infer_detections()
    if args.eval_pipeline:
        eval_pipeline()


if __name__ == "__main__":
    main()
