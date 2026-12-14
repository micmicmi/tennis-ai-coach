"""Stage 34 — RF-DETR Small v3 Hard-Frame Mining & Diagnostic Scan.

Scans newly supplied YouTube sources (youtube_05, youtube_06_1024p,
youtube_08_rallies, youtube_10_rallies) with RF-DETR v2 (ONNX CUDA/TRT,
conf >= 0.15) and extracts missed GT wall frames from youtube_01..03.

Strict Video-Level Split Policy:
  - train:      youtube_05, youtube_06_1024p, youtube_08_rallies, youtube_01/02 missed GT walls
  - validation: youtube_10_rallies, youtube_03 missed GT walls
  - holdout (NEVER touched): session05, session07, youtube_04, youtube_07.mp4
"""
from __future__ import annotations

import hashlib
import json
import math
import os
import sys
import time
from collections import Counter
from pathlib import Path
from typing import Any

import cv2
import numpy as np

os.environ.setdefault("HF_HUB_OFFLINE", "1")
os.environ.setdefault("DO_NOT_TRACK", "1")

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT))
sys.path.insert(0, str(ROOT / "src"))

from tennis_ai_coach.video.io import VideoReader

ONNX_WEIGHTS = ROOT / "models/rfdetr_small_hard_frames_v2/rfdetr_small_v2.onnx"
EXISTING_HARD_PROGRESS = ROOT / "data/annotations/youtube_hard_frames_v1/annotation_progress.json"
EXISTING_LOW_CONF_DIR = ROOT / "outputs/bytetrack_ablation_20261213/detections_conf015"
OUT_DIR = ROOT / "outputs/stage34_v3_mining_20261214"
DET_DIR = OUT_DIR / "detections"
FRAMES_DIR = OUT_DIR / "frames"
MANIFEST_PATH = OUT_DIR / "manifest.json"
LOW_CONF_THRESHOLD = 0.15

SEALED_HOLDOUTS = {
    "session05": "data/annotations/sealed_test/session05.annotations.v2.json",
    "session07": "data/annotations/sealed_test/session07.holdout_v1.annotations.v2.json",
    "youtube_04": "data/incoming/youtube_04.mp4",
    "youtube_07": "data/incoming/youtube_additional/youtube_07.mp4",
}

NEW_CLIP_SOURCES: list[dict[str, Any]] = [
    {
        "clip_id": "youtube_05",
        "source_group": "youtube_05",
        "split": "train",
        "path": ROOT / "data/incoming/youtube_20261129_new/youtube_05.mp4",
        "quota": 10,
        "priority": ("persistent_static_decoy", "shoe_area", "low_conf_ball", "no_ball_mid_rally", "multiple_balls"),
    },
    {
        "clip_id": "youtube_06_1024p",
        "source_group": "youtube_06_1024p",
        "split": "train",
        "path": ROOT / "data/incoming/youtube_20261129_new/youtube_06_1024p.mp4",
        "quota": 12,
        "priority": ("persistent_static_decoy", "low_conf_ball", "no_ball_mid_rally", "shoe_area", "multiple_balls"),
    },
    *[
        {
            "clip_id": f"youtube_08_rally_{num}",
            "source_group": "youtube_08_rallies",
            "split": "train",
            "path": ROOT / f"data/processed/youtube_08_rallies/youtube_08_rally_{num}.mp4",
            "quota": 3,
            "priority": ("low_conf_ball", "no_ball_mid_rally", "persistent_static_decoy", "shoe_area", "multiple_balls"),
        }
        for num in ("01", "04", "08", "16", "22", "27")
    ],
    *[
        {
            "clip_id": f"youtube_10_rally_{num}",
            "source_group": "youtube_10_rallies",
            "split": "validation",
            "path": ROOT / f"data/processed/youtube_10_rallies/youtube_10_rally_{num}.mp4",
            "quota": 4,
            "priority": ("low_conf_ball", "no_ball_mid_rally", "persistent_static_decoy", "shoe_area", "multiple_balls"),
        }
        for num in ("01", "08", "14")
    ],
]

EXISTING_WALL_SOURCES: list[dict[str, Any]] = [
    {
        "clip_id": "youtube_01",
        "source_group": "youtube_01_02_missed_walls",
        "split": "train",
        "video": ROOT / "outputs/continuity_review_20261127/video_01_without_frames_543_545.mp4",
        "annotations": [
            ROOT / "data/annotations/youtube_events_v1/youtube_video_01_edited_segment1.annotations.v2.json",
            ROOT / "data/annotations/youtube_events_v1/youtube_video_01_edited_segment2.annotations.v2.json",
        ],
        "detections": EXISTING_LOW_CONF_DIR / "youtube_01.jsonl",
    },
    {
        "clip_id": "youtube_02",
        "source_group": "youtube_01_02_missed_walls",
        "split": "train",
        "video": ROOT / "data/processed/youtube_wall_20s_/video_02_train_blue.mp4",
        "annotations": [
            ROOT / "data/annotations/youtube_events_v1/youtube_video_02.annotations.v2.json",
        ],
        "detections": EXISTING_LOW_CONF_DIR / "youtube_02.jsonl",
    },
    {
        "clip_id": "youtube_03",
        "source_group": "youtube_03_hard_frames",
        "split": "validation",
        "video": ROOT / "data/processed/youtube_wall_20s_/video_03_validation_indoor.mp4",
        "annotations": [
            ROOT / "data/annotations/youtube_events_v1/youtube_video_03.annotations.v2.json",
        ],
        "detections": EXISTING_LOW_CONF_DIR / "youtube_03.jsonl",
        "quota": 8,
        "priority": ("persistent_static_decoy", "low_conf_ball", "no_ball_mid_rally", "shoe_area", "multiple_balls"),
    },
]


def sha256(path: Path) -> str:
    """Return lowercase SHA256 hex digest of a file."""
    with path.open("rb") as stream:
        return hashlib.file_digest(stream, "sha256").hexdigest()


def _load_jsonl_predictions(path: Path) -> tuple[list[list[dict[str, Any]]], dict[str, Any]]:
    frames: list[list[dict[str, Any]]] = []
    img_meta: dict[str, Any] = {}
    with path.open("r", encoding="utf-8") as fh:
        for line in fh:
            if not line.strip():
                continue
            row = json.loads(line)
            pred_block = row["predictions"]
            if not img_meta and "image" in pred_block:
                img_meta = dict(pred_block["image"])
            frames.append(list(pred_block["predictions"]))
    return frames, img_meta


def _scan_new_clips_if_needed() -> dict[str, dict[str, Any]]:
    """Run OnnxDetector (conf >= 0.15) on all new clips, reusing cached JSONLs when present."""
    DET_DIR.mkdir(parents=True, exist_ok=True)
    missing = [src for src in NEW_CLIP_SOURCES if not (DET_DIR / f"{src['clip_id']}.jsonl").is_file()]
    detector = None
    if missing:
        from tennis_ai_coach.detection.onnx_detector import OnnxDetector

        print(f"[Scan] Initializing OnnxDetector (cuda, conf={LOW_CONF_THRESHOLD}) for {len(missing)} clips...", flush=True)
        detector = OnnxDetector(
            ONNX_WEIGHTS,
            device="cuda",
            confidence=LOW_CONF_THRESHOLD,
            trt_fp16=True,
        )
        print(f"[Scan] Active providers: {detector.providers}", flush=True)

        for src in missing:
            clip_id = src["clip_id"]
            video_path: Path = src["path"]
            if not video_path.is_file():
                raise FileNotFoundError(f"Missing source video: {video_path}")
            out_path = DET_DIR / f"{clip_id}.jsonl"
            tmp_path = out_path.with_suffix(".jsonl.tmp")
            reader = VideoReader(video_path)
            t0 = time.perf_counter()
            n_frames = 0
            try:
                with tmp_path.open("w", encoding="utf-8") as fh:
                    for frame_idx, frame_bgr in reader.frames():
                        fd = detector.predict(frame_bgr, frame_idx)
                        preds = [
                            {
                                "class": d.label,
                                "confidence": round(float(d.confidence), 5),
                                "x": round(float(d.x), 2),
                                "y": round(float(d.y), 2),
                                "width": round(float(d.width), 2),
                                "height": round(float(d.height), 2),
                            }
                            for d in fd.detections
                        ]
                        row = {
                            "frame_index": frame_idx,
                            "time": round(frame_idx / max(reader.fps, 1.0), 4),
                            "predictions": {
                                "image": {"width": reader.width, "height": reader.height},
                                "predictions": preds,
                            },
                        }
                        fh.write(json.dumps(row, separators=(",", ":")) + "\n")
                        n_frames += 1
            finally:
                reader.close()
            tmp_path.replace(out_path)
            dt = time.perf_counter() - t0
            print(f"  Cached {clip_id}: {n_frames} frames in {dt:.1f}s ({n_frames / max(dt, 1e-6):.1f} FPS)", flush=True)

    loaded: dict[str, dict[str, Any]] = {}
    for src in NEW_CLIP_SOURCES:
        clip_id = src["clip_id"]
        video_path = src["path"]
        frames, img_meta = _load_jsonl_predictions(DET_DIR / f"{clip_id}.jsonl")
        cap = cv2.VideoCapture(str(video_path))
        if not cap.isOpened():
            raise RuntimeError(f"Failed to open video {video_path}")
        fps = float(cap.get(cv2.CAP_PROP_FPS) or 30.0)
        width = int(img_meta.get("width") or cap.get(cv2.CAP_PROP_FRAME_WIDTH))
        height = int(img_meta.get("height") or cap.get(cv2.CAP_PROP_FRAME_HEIGHT))
        cap.release()
        loaded[clip_id] = {
            "frames": frames,
            "width": width,
            "height": height,
            "fps": fps,
        }
    return loaded


def _center_inside_shoe_area(ball: dict[str, Any], player: dict[str, Any]) -> bool:
    left = player["x"] - 0.55 * player["width"]
    right = player["x"] + 0.55 * player["width"]
    top = player["y"] + 0.25 * player["height"]
    bottom = player["y"] + 0.58 * player["height"]
    return left <= ball["x"] <= right and top <= ball["y"] <= bottom


def _analyze_and_mine_clip(
    src: dict[str, Any],
    clip_data: dict[str, Any],
    *,
    excluded_frames: list[int] | None = None,
    preselected: list[dict[str, Any]] | None = None,
) -> tuple[dict[str, Any], list[dict[str, Any]]]:
    frames: list[list[dict[str, Any]]] = clip_data["frames"]
    n_frames = len(frames)
    excluded = excluded_frames or []
    pre = list(preselected or [])

    grid_high: Counter[tuple[int, int]] = Counter()
    grid_all: Counter[tuple[int, int]] = Counter()
    high_ball_frames: set[int] = set()

    for idx, preds in enumerate(frames):
        balls = [d for d in preds if d["class"] == "tennis_ball"]
        cells_hi = {(round(b["x"] / 30.0), round(b["y"] / 30.0)) for b in balls if b["confidence"] >= 0.50}
        cells_all = {(round(b["x"] / 30.0), round(b["y"] / 30.0)) for b in balls if b["confidence"] >= LOW_CONF_THRESHOLD}
        grid_high.update(cells_hi)
        grid_all.update(cells_all)
        if any(b["confidence"] >= 0.50 for b in balls):
            high_ball_frames.add(idx)

    static_cells = {
        cell
        for cell in set(grid_high) | set(grid_all)
        if grid_high[cell] >= 8 or grid_all[cell] >= 12
    }

    diag = {
        "clip_id": src["clip_id"],
        "source_group": src["source_group"],
        "split": src["split"],
        "frame_count": n_frames,
        "width": clip_data["width"],
        "height": clip_data["height"],
        "fps": round(clip_data["fps"], 2),
        "ball_ge_050_frames": 0,
        "ball_015_049_only_frames": 0,
        "no_ball_frames": 0,
        "multi_ball_frames": 0,
        "shoe_fp_frames": 0,
        "persistent_static_cells": len(static_cells),
        "static_hit_frames": 0,
    }

    pools: dict[str, list[tuple[float, int]]] = {
        "persistent_static_decoy": [],
        "shoe_area": [],
        "multiple_balls": [],
        "low_conf_ball": [],
        "no_ball_mid_rally": [],
    }

    for idx, preds in enumerate(frames):
        balls_all = [d for d in preds if d["class"] == "tennis_ball" and d["confidence"] >= LOW_CONF_THRESHOLD]
        balls_hi = [b for b in balls_all if b["confidence"] >= 0.50]
        balls_lo = [b for b in balls_all if b["confidence"] < 0.50]
        players_hi = [d for d in preds if d["class"] == "player" and d["confidence"] >= 0.50]
        rackets_hi = [d for d in preds if d["class"] == "tennis_racket" and d["confidence"] >= 0.50]

        if balls_hi:
            diag["ball_ge_050_frames"] += 1
        elif balls_lo:
            diag["ball_015_049_only_frames"] += 1
        else:
            diag["no_ball_frames"] += 1

        balls_35 = [b for b in balls_all if b["confidence"] >= 0.35]
        if len(balls_35) >= 2:
            diag["multi_ball_frames"] += 1
            pools["multiple_balls"].append((len(balls_35) + max(b["confidence"] for b in balls_35), idx))

        static_hits = [
            b for b in balls_all if (round(b["x"] / 30.0), round(b["y"] / 30.0)) in static_cells
        ]
        if static_hits:
            diag["static_hit_frames"] += 1
            max_cell_freq = max(grid_all[(round(b["x"] / 30.0), round(b["y"] / 30.0))] for b in static_hits)
            max_conf = max(b["confidence"] for b in static_hits)
            pools["persistent_static_decoy"].append((max_cell_freq + max_conf * 10.0, idx))

        shoe_hits = [
            b
            for b in balls_all
            if b["confidence"] >= 0.25 and any(_center_inside_shoe_area(b, p) for p in players_hi)
        ]
        if shoe_hits:
            diag["shoe_fp_frames"] += 1
            pools["shoe_area"].append((max(b["confidence"] for b in shoe_hits), idx))

        non_static_lo = [
            b for b in balls_lo if (round(b["x"] / 30.0), round(b["y"] / 30.0)) not in static_cells
        ]
        if not balls_hi and non_static_lo:
            near_active = any(1 <= abs(idx - hf) <= 5 for hf in high_ball_frames)
            bonus = 1.0 if near_active else 0.0
            pools["low_conf_ball"].append((bonus + max(b["confidence"] for b in non_static_lo), idx))

        if not balls_all and players_hi and rackets_hi:
            near_dists = [abs(idx - hf) for hf in high_ball_frames if 1 <= abs(idx - hf) <= 5]
            if near_dists:
                pools["no_ball_mid_rally"].append((6.0 - min(near_dists), idx))

    # Sort each pool descending by score
    sorted_pools: dict[str, list[tuple[float, int]]] = {
        k: sorted(v, key=lambda item: (-item[0], item[1])) for k, v in pools.items()
    }
    pool_cursors: dict[str, int] = {k: 0 for k in pools}
    selected: list[dict[str, Any]] = []
    quota = int(src["quota"])
    priority: tuple[str, ...] = src["priority"]

    # Round-robin selection across prioritized categories with >= 15-frame spacing
    combined_occupied = list(pre)
    made_progress = True
    while len(pre) + len(selected) < quota and made_progress:
        made_progress = False
        for reason in priority:
            if len(pre) + len(selected) >= quota:
                break
            entries = sorted_pools[reason]
            cur = pool_cursors[reason]
            while cur < len(entries):
                score, f_idx = entries[cur]
                cur += 1
                if any(abs(f_idx - ex) <= 3 for ex in excluded):
                    continue
                if all(abs(f_idx - s["frame"]) >= 15 for s in combined_occupied + selected):
                    selected.append({"frame": f_idx, "reason": reason, "selection_score": round(float(score), 3)})
                    made_progress = True
                    break
            pool_cursors[reason] = cur

    selected.sort(key=lambda item: item["frame"])
    return diag, selected


def _mine_existing_missed_walls() -> tuple[list[dict[str, Any]], list[dict[str, Any]]]:
    """Select GT wall_impact frames from youtube_01..03 missed by RF-DETR v2 (>= 0.50)."""
    existing_progress = json.loads(EXISTING_HARD_PROGRESS.read_text(encoding="utf-8"))["frames"]
    excluded_by_vid: dict[str, list[int]] = {}
    for rec in existing_progress:
        excluded_by_vid.setdefault(rec["video"], []).append(int(rec["frame_index"]))

    diags: list[dict[str, Any]] = []
    raw_candidates_by_split: dict[str, list[dict[str, Any]]] = {"train": [], "validation": []}

    for src in EXISTING_WALL_SOURCES:
        vid = src["clip_id"]
        frames, img_meta = _load_jsonl_predictions(src["detections"])
        excluded = excluded_by_vid.get(vid, [])
        gt_walls: list[int] = []
        fps = 30.0
        for ann_path in src["annotations"]:
            labels = json.loads(ann_path.read_text(encoding="utf-8"))
            fps = float(labels.get("fps", 30.0))
            for ev in labels["events"]:
                if ev["event_type"] == "wall_impact" and ev["certainty"] == "certain":
                    gt_walls.append(int(ev["frame"]))
        gt_walls = sorted(set(gt_walls))

        missed_eligible: list[tuple[int, bool]] = []
        for gw in gt_walls:
            if any(abs(gw - ex) <= 3 for ex in excluded):
                continue
            has_high_nearby = any(
                any(d["class"] == "tennis_ball" and d["confidence"] >= 0.50 for d in frames[fi])
                for fi in range(max(0, gw - 1), min(len(frames), gw + 2))
            )
            if not has_high_nearby:
                has_low_at_gw = any(
                    d["class"] == "tennis_ball" and LOW_CONF_THRESHOLD <= d["confidence"] < 0.50
                    for d in frames[gw]
                )
                missed_eligible.append((gw, has_low_at_gw))

        diags.append(
            {
                "clip_id": vid,
                "source_group": src["source_group"],
                "split": src["split"],
                "frame_count": len(frames),
                "width": int(img_meta.get("width", 1080)),
                "height": int(img_meta.get("height", 1920)),
                "fps": round(fps, 2),
                "gt_certain_walls": len(gt_walls),
                "missed_v2_eligible": len(missed_eligible),
            }
        )

        # Prefer frames where v2 missed completely first or has faint low-conf cue; space >= 10 frames
        for gw, has_low in missed_eligible:
            raw_candidates_by_split[src["split"]].append(
                {
                    "src": src,
                    "frames": frames,
                    "fps": fps,
                    "frame": gw,
                    "reason": "missed_gt_wall",
                    "selection_score": 2.0 if not has_low else 1.5,
                }
            )

    picked: list[dict[str, Any]] = []
    # Train: up to 8 balanced between youtube_01 and youtube_02
    train_items = raw_candidates_by_split["train"]
    by_vid = {
        "youtube_01": [x for x in train_items if x["src"]["clip_id"] == "youtube_01"],
        "youtube_02": [x for x in train_items if x["src"]["clip_id"] == "youtube_02"],
    }
    train_selected: list[dict[str, Any]] = []
    idx_map = {"youtube_01": 0, "youtube_02": 0}
    while len(train_selected) < 8:
        added = False
        for vid in ("youtube_01", "youtube_02"):
            if len(train_selected) >= 8:
                break
            pool = by_vid[vid]
            while idx_map[vid] < len(pool):
                item = pool[idx_map[vid]]
                idx_map[vid] += 1
                if all(
                    not (s["src"]["clip_id"] == vid and abs(s["frame"] - item["frame"]) < 10)
                    for s in train_selected
                ):
                    train_selected.append(item)
                    added = True
                    break
        if not added:
            break

    val_selected: list[dict[str, Any]] = []
    for item in raw_candidates_by_split["validation"]:
        if len(val_selected) >= 4:
            break
        if all(abs(s["frame"] - item["frame"]) >= 10 for s in val_selected):
            val_selected.append(item)

    # Also mine general hard frames (static wall decoys, low-conf balls, etc.) for validation-only youtube_03
    yt03_src = next(s for s in EXISTING_WALL_SOURCES if s["clip_id"] == "youtube_03")
    yt03_frames, yt03_meta = _load_jsonl_predictions(yt03_src["detections"])
    yt03_fps = val_selected[0]["fps"] if val_selected else 30.0
    yt03_diag, yt03_extra = _analyze_and_mine_clip(
        yt03_src,
        {
            "frames": yt03_frames,
            "width": int(yt03_meta.get("width", 720)),
            "height": int(yt03_meta.get("height", 1280)),
            "fps": yt03_fps,
        },
        excluded_frames=excluded_by_vid.get("youtube_03", []),
        preselected=[{"frame": x["frame"]} for x in val_selected],
    )
    diags.append(yt03_diag)
    for extra in yt03_extra:
        val_selected.append(
            {
                "src": yt03_src,
                "frames": yt03_frames,
                "fps": yt03_fps,
                "frame": extra["frame"],
                "reason": extra["reason"],
                "selection_score": extra["selection_score"],
            }
        )

    picked.extend(train_selected)
    picked.extend(val_selected)
    return diags, picked


def _draw_review_image(
    frame_bgr: np.ndarray,
    preds: list[dict[str, Any]],
    clip_id: str,
    frame_idx: int,
    reason: str,
) -> np.ndarray:
    canvas = frame_bgr.copy()
    h, w = canvas.shape[:2]
    thickness = max(2, round(min(w, h) / 400))
    font_scale = max(0.55, min(w, h) / 1400.0)

    for d in preds:
        cls_name = d["class"]
        conf = float(d["confidence"])
        x1 = round(d["x"] - d["width"] * 0.5)
        y1 = round(d["y"] - d["height"] * 0.5)
        x2 = round(d["x"] + d["width"] * 0.5)
        y2 = round(d["y"] + d["height"] * 0.5)
        if cls_name == "player" and conf >= 0.50:
            color = (0, 165, 255)  # orange
        elif cls_name == "tennis_racket" and conf >= 0.50:
            color = (255, 255, 0)  # cyan
        elif cls_name == "tennis_ball":
            color = (0, 255, 0) if conf >= 0.50 else (0, 235, 255)  # lime vs yellow
        else:
            continue
        cv2.rectangle(canvas, (x1, y1), (x2, y2), color, thickness)
        if cls_name == "tennis_ball":
            cx, cy = round(d["x"]), round(d["y"])
            rad = max(14, round(max(d["width"], d["height"]) * 0.65) + 4)
            cv2.circle(canvas, (cx, cy), rad, color, thickness)
            cv2.putText(
                canvas,
                f"ball {conf:.2f}",
                (max(4, x1), max(24, y1 - 8)),
                cv2.FONT_HERSHEY_SIMPLEX,
                font_scale,
                color,
                2,
                cv2.LINE_AA,
            )

    bar_h = max(44, round(h * 0.045))
    cv2.rectangle(canvas, (0, 0), (min(w, round(w * 0.85)), bar_h), (0, 0, 0), -1)
    cv2.putText(
        canvas,
        f"{clip_id} | f={frame_idx} | {reason}",
        (10, round(bar_h * 0.7)),
        cv2.FONT_HERSHEY_SIMPLEX,
        font_scale,
        (255, 255, 255),
        2,
        cv2.LINE_AA,
    )
    return canvas


def _build_contact_sheet(review_paths: list[Path], out_path: Path) -> None:
    if not review_paths:
        return
    tiles: list[np.ndarray] = []
    # Probe first image aspect ratio so portrait and landscape keep natural proportions
    first = cv2.imread(str(review_paths[0]))
    if first is None:
        return
    ih, iw = first.shape[:2]
    if iw >= ih:
        tile_w = 480
        tile_h = round(tile_w * ih / iw)
        cols = 3
    else:
        tile_w = 270
        tile_h = round(tile_w * ih / iw)
        cols = 4

    for p in review_paths:
        img = cv2.imread(str(p))
        if img is None:
            continue
        tiles.append(cv2.resize(img, (tile_w, tile_h), interpolation=cv2.INTER_AREA))

    if not tiles:
        return
    rows = math.ceil(len(tiles) / cols)
    sheet = np.full((rows * tile_h, cols * tile_w, 3), 24, dtype=np.uint8)
    for idx, tile in enumerate(tiles):
        r, c = divmod(idx, cols)
        sheet[r * tile_h : (r + 1) * tile_h, c * tile_w : (c + 1) * tile_w] = tile
    cv2.imwrite(str(out_path), sheet, [cv2.IMWRITE_JPEG_QUALITY, 88])


def _extract_frame(cap: cv2.VideoCapture, frame_idx: int) -> np.ndarray:
    cap.set(cv2.CAP_PROP_POS_FRAMES, frame_idx)
    ok, frame = cap.read()
    if not ok:
        raise RuntimeError(f"Failed to decode frame {frame_idx}")
    return frame


def main() -> None:
    OUT_DIR.mkdir(parents=True, exist_ok=True)
    FRAMES_DIR.mkdir(parents=True, exist_ok=True)

    clip_cache = _scan_new_clips_if_needed()

    diagnostics: list[dict[str, Any]] = []
    candidates_raw: list[dict[str, Any]] = []

    for src in NEW_CLIP_SOURCES:
        clip_id = src["clip_id"]
        diag, picked = _analyze_and_mine_clip(src, clip_cache[clip_id])
        diagnostics.append(diag)
        for item in picked:
            candidates_raw.append(
                {
                    "clip_id": clip_id,
                    "source_group": src["source_group"],
                    "split": src["split"],
                    "video_path": src["path"],
                    "frame": item["frame"],
                    "fps": clip_cache[clip_id]["fps"],
                    "reason": item["reason"],
                    "selection_score": item["selection_score"],
                    "preds": clip_cache[clip_id]["frames"][item["frame"]],
                }
            )

    wall_diags, wall_picked = _mine_existing_missed_walls()
    diagnostics.extend(wall_diags)
    for item in wall_picked:
        src = item["src"]
        f_idx = item["frame"]
        candidates_raw.append(
            {
                "clip_id": src["clip_id"],
                "source_group": src["source_group"],
                "split": src["split"],
                "video_path": src["video"],
                "frame": f_idx,
                "fps": item["fps"],
                "reason": item["reason"],
                "selection_score": item["selection_score"],
                "preds": item["frames"][f_idx],
            }
        )

    # Export clean PNG + marked review JPG grouped by clip for single-open decoding
    by_video: dict[Path, list[dict[str, Any]]] = {}
    for item in candidates_raw:
        by_video.setdefault(item["video_path"], []).append(item)

    video_hashes: dict[Path, str] = {}
    manifest_candidates: list[dict[str, Any]] = []
    reviews_by_group: dict[str, list[Path]] = {}

    for video_path, items in by_video.items():
        video_hashes[video_path] = sha256(video_path)
        cap = cv2.VideoCapture(str(video_path))
        if not cap.isOpened():
            raise RuntimeError(f"Failed to open {video_path}")
        try:
            for item in sorted(items, key=lambda x: x["frame"]):
                f_idx = int(item["frame"])
                frame_bgr = _extract_frame(cap, f_idx)
                h, w = frame_bgr.shape[:2]
                clip_id = item["clip_id"]
                split = item["split"]
                group = item["source_group"]
                cand_id = f"{clip_id}_frame_{f_idx:06d}"

                group_dir = FRAMES_DIR / split / group
                group_dir.mkdir(parents=True, exist_ok=True)
                clean_path = group_dir / f"{cand_id}.png"
                review_path = group_dir / f"{cand_id}_review.jpg"

                if not cv2.imwrite(str(clean_path), frame_bgr):
                    raise OSError(f"Failed to write {clean_path}")
                marked = _draw_review_image(frame_bgr, item["preds"], clip_id, f_idx, item["reason"])
                if not cv2.imwrite(str(review_path), marked, [cv2.IMWRITE_JPEG_QUALITY, 90]):
                    raise OSError(f"Failed to write {review_path}")

                reviews_by_group.setdefault(group, []).append(review_path)
                preds_high = [d for d in item["preds"] if d["confidence"] >= 0.50]
                preds_low = [d for d in item["preds"] if LOW_CONF_THRESHOLD <= d["confidence"] < 0.50]

                manifest_candidates.append(
                    {
                        "id": cand_id,
                        "split": split,
                        "source_group": group,
                        "clip_id": clip_id,
                        "video_path": video_path.relative_to(ROOT).as_posix(),
                        "video_sha256": video_hashes[video_path],
                        "frame": f_idx,
                        "time_seconds": round(f_idx / max(float(item["fps"]), 1.0), 3),
                        "width": w,
                        "height": h,
                        "reason": item["reason"],
                        "selection_score": item["selection_score"],
                        "clean_image": clean_path.relative_to(ROOT).as_posix(),
                        "review_image": review_path.relative_to(ROOT).as_posix(),
                        "v2_predictions_high": preds_high,
                        "v2_predictions_low": preds_low,
                    }
                )
        finally:
            cap.release()

    manifest_candidates.sort(key=lambda c: (c["split"], c["source_group"], c["clip_id"], c["frame"]))

    contact_sheets: dict[str, str] = {}
    for group, r_paths in sorted(reviews_by_group.items()):
        sheet_path = OUT_DIR / f"contact_sheet_{group}.jpg"
        _build_contact_sheet(r_paths, sheet_path)
        if sheet_path.is_file():
            contact_sheets[group] = sheet_path.relative_to(ROOT).as_posix()

    holdout_records = {}
    for name, rel_path in SEALED_HOLDOUTS.items():
        p = ROOT / rel_path
        holdout_records[name] = {
            "path": rel_path,
            "sha256": sha256(p) if p.is_file() else None,
        }

    counts_by_split = Counter(c["split"] for c in manifest_candidates)
    counts_by_group = Counter(c["source_group"] for c in manifest_candidates)
    counts_by_reason = Counter(c["reason"] for c in manifest_candidates)

    manifest = {
        "status": "review_candidates_not_ground_truth",
        "detector_weights": ONNX_WEIGHTS.relative_to(ROOT).as_posix(),
        "low_conf_threshold": LOW_CONF_THRESHOLD,
        "split_policy": {
            "train": [
                "youtube_05 (1080x1920)",
                "youtube_06_1024p (576x1024)",
                "youtube_08_rallies (6 rallies, 1920x1080)",
                "youtube_01 + youtube_02 missed GT walls",
            ],
            "validation": [
                "video_03_validation_indoor / youtube_03 hard frames + missed GT walls (kept strictly out of train)",
                "youtube_10_rallies (3 rallies, 1920x1080, kept strictly out of train)",
            ],
            "sealed_test_holdout": [
                "video_04_test_target.mp4 / youtube_04.mp4 (identical SHA256; kept strictly out of train & validation)",
                "youtube_07.mp4 (kept strictly out of train, validation, & tuning)",
                "session05 & session07",
            ],
        },
        "sealed_holdouts": holdout_records,
        "summary": {
            "total_candidates": len(manifest_candidates),
            "by_split": dict(counts_by_split),
            "by_source_group": dict(counts_by_group),
            "by_reason": dict(counts_by_reason),
        },
        "contact_sheets": contact_sheets,
        "diagnostics": diagnostics,
        "candidates": manifest_candidates,
    }
    MANIFEST_PATH.write_text(json.dumps(manifest, indent=2, ensure_ascii=False) + "\n", encoding="utf-8")

    print("\n=== STAGE 34 RF-DETR v2 DIAGNOSTIC SCAN ===")
    for d in diagnostics:
        if "gt_certain_walls" in d:
            print(
                f"  {d['clip_id']:20s} [{d['split']:10s}] | {d['width']}x{d['height']} | "
                f"gt_walls={d['gt_certain_walls']:2d}, missed_eligible={d['missed_v2_eligible']:2d}"
            )
        else:
            print(
                f"  {d['clip_id']:20s} [{d['split']:10s}] | {d['width']}x{d['height']} @{d['fps']:5.2f} | "
                f"frames={d['frame_count']:3d} | hi_ball={d['ball_ge_050_frames']:3d} | "
                f"lo_only={d['ball_015_049_only_frames']:3d} | no_ball={d['no_ball_frames']:3d} | "
                f"multi={d['multi_ball_frames']:2d} | shoe={d['shoe_fp_frames']:2d} | "
                f"static_cells={d['persistent_static_cells']:2d} (hits={d['static_hit_frames']:3d})"
            )

    print("\n=== MINED CANDIDATE SUMMARY ===")
    print("  Total:", len(manifest_candidates))
    print("  By split:", dict(counts_by_split))
    print("  By source_group:", dict(counts_by_group))
    print("  By reason:", dict(counts_by_reason))
    print(f"\nManifest saved to: {MANIFEST_PATH}")


if __name__ == "__main__":
    main()
