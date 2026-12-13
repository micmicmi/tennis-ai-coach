"""Stage 33 — Isolated ByteTrack + RF-DETR Ablation across all 11 GT videos (12 segments).

Zero changes to src/tennis_ai_coach/.
Step 1: Cache low-confidence RF-DETR v2 detections (conf >= 0.15) via TensorRT FP16 OnnxDetector.
Step 2: Compare:
  - baseline_v2            : conf >= 0.50 + Wall-Crop (current visual baseline)
  - bt_iou_standard        : Standard ByteTrack (Two-Stage 0.50/0.15, IoU matching, Kalman smoothed pos)
  - bt_2stage_motion_raw   : Ball-adapted ByteTrack (Two-Stage 0.50/0.15, motion-gated centroid,
                             static decoy suppression, RAW RF-DETR coordinates)
  - bt_2stage_far_wall     : Same as bt_2stage_motion_raw, gated to wall_coverage_ratio < 0.42
Step 3: Print diagnostic of how many missed GT wall/contact frames have low-conf (0.15-0.49) ball boxes.
"""
from __future__ import annotations

import json
import math
import os
import sys
import time
from dataclasses import dataclass, field, replace
from pathlib import Path
from typing import Any

os.environ.setdefault("HF_HUB_OFFLINE", "1")
os.environ.setdefault("DO_NOT_TRACK", "1")

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT))
sys.path.insert(0, str(ROOT / "scripts"))
sys.path.insert(0, str(ROOT / "src"))

from evaluate_full_pipeline_all_gt import (  # noqa: E402
    SEGMENTS,
    VIDEO_SOURCES,
    _load_or_compute_poses,
    _prf,
)
from experiment_wall_shortflight import reference_pairs  # noqa: E402
from tennis_ai_coach.analytics import PairingConfig, flight_window_frames, match_pairs  # noqa: E402
from tennis_ai_coach.calibration import WallHomography  # noqa: E402
from tennis_ai_coach.detection import Detection, FrameDetections, load_roboflow_frames  # noqa: E402
from tennis_ai_coach.events.contact import ContactConfig, detect_contacts, match_events  # noqa: E402
from tennis_ai_coach.events.wall_impact import WallImpulseConfig  # noqa: E402
from tennis_ai_coach.pose import PoseFrame  # noqa: E402
from tennis_ai_coach.streaming import StreamingSessionAnalyzer  # noqa: E402

OUT_DIR = ROOT / "outputs" / "bytetrack_ablation_20261213"
DET_LOW_DIR = OUT_DIR / "detections_conf015"
ONNX_WEIGHTS = ROOT / "models" / "rfdetr_small_hard_frames_v2" / "rfdetr_small_v2.onnx"
LOW_CONF_THRESHOLD = 0.15


def _cache_low_conf_detections(video_ids: list[str]) -> dict[str, tuple[FrameDetections, ...]]:
    """Run OnnxDetector (TensorRT FP16) at conf=0.15 once per video and cache to JSONL."""
    from tennis_ai_coach.detection.onnx_detector import OnnxDetector
    from tennis_ai_coach.video.io import VideoReader

    DET_LOW_DIR.mkdir(parents=True, exist_ok=True)
    missing = [vid for vid in video_ids if not (DET_LOW_DIR / f"{vid}.jsonl").is_file()]
    if missing:
        print(f"[Cache] Initializing OnnxDetector (CUDA FP32, conf={LOW_CONF_THRESHOLD}) for {len(missing)} videos...", flush=True)
        detector = OnnxDetector(
            ONNX_WEIGHTS,
            device="cuda",
            confidence=LOW_CONF_THRESHOLD,
            trt_fp16=False,
        )
        print(f"[Cache] Active providers: {detector.providers}", flush=True)
        for vid in missing:
            video_path = VIDEO_SOURCES[vid]["video"]
            out_path = DET_LOW_DIR / f"{vid}.jsonl"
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
            print(f"  Cached {vid}: {n_frames} frames in {dt:.1f}s ({n_frames / max(dt, 1e-6):.1f} FPS)")

    return {vid: load_roboflow_frames(DET_LOW_DIR / f"{vid}.jsonl") for vid in video_ids}


def _box_iou(a: tuple[float, float, float, float], b: tuple[float, float, float, float]) -> float:
    ax1, ay1 = a[0] - a[2] * 0.5, a[1] - a[3] * 0.5
    ax2, ay2 = a[0] + a[2] * 0.5, a[1] + a[3] * 0.5
    bx1, by1 = b[0] - b[2] * 0.5, b[1] - b[3] * 0.5
    bx2, by2 = b[0] + b[2] * 0.5, b[1] + b[3] * 0.5
    ix1, iy1 = max(ax1, bx1), max(ay1, by1)
    ix2, iy2 = min(ax2, bx2), min(ay2, by2)
    inter = max(0.0, ix2 - ix1) * max(0.0, iy2 - iy1)
    if inter <= 0.0:
        return 0.0
    union = a[2] * a[3] + b[2] * b[3] - inter
    return inter / union if union > 0.0 else 0.0


@dataclass
class BallTrack:
    track_id: int
    x: float
    y: float
    w: float
    h: float
    vx: float = 0.0
    vy: float = 0.0
    last_frame: int = 0
    hits: int = 1
    age: int = 1
    lost: int = 0
    min_x: float = 0.0
    max_x: float = 0.0
    min_y: float = 0.0
    max_y: float = 0.0
    last_conf: float = 0.0
    history_motion: list[float] = field(default_factory=list)

    def __post_init__(self) -> None:
        self.min_x = self.max_x = self.x
        self.min_y = self.max_y = self.y

    def predict(self, frame_idx: int) -> tuple[float, float]:
        dt = max(1, frame_idx - self.last_frame)
        return self.x + self.vx * dt, self.y + self.vy * dt

    def update(self, det: Detection, frame_idx: int, alpha_pos: float = 1.0, alpha_vel: float = 0.5) -> None:
        dt = max(1, frame_idx - self.last_frame)
        px, py = self.predict(frame_idx)
        inst_vx = (det.x - self.x) / dt
        inst_vy = (det.y - self.y) / dt
        step_dist = math.hypot(det.x - self.x, det.y - self.y)
        self.history_motion.append(step_dist)
        if len(self.history_motion) > 15:
            self.history_motion.pop(0)

        self.x = alpha_pos * det.x + (1.0 - alpha_pos) * px
        self.y = alpha_pos * det.y + (1.0 - alpha_pos) * py
        self.w = 0.5 * det.width + 0.5 * self.w
        self.h = 0.5 * det.height + 0.5 * self.h
        self.vx = alpha_vel * inst_vx + (1.0 - alpha_vel) * self.vx
        self.vy = alpha_vel * inst_vy + (1.0 - alpha_vel) * self.vy
        self.last_frame = frame_idx
        self.hits += 1
        self.age += 1
        self.lost = 0
        self.last_conf = det.confidence
        self.min_x = min(self.min_x, det.x)
        self.max_x = max(self.max_x, det.x)
        self.min_y = min(self.min_y, det.y)
        self.max_y = max(self.max_y, det.y)

    @property
    def is_static_decoy(self) -> bool:
        if self.hits < 10:
            return False
        span = math.hypot(self.max_x - self.min_x, self.max_y - self.min_y)
        return span < 18.0


def apply_bytetrack_filter(
    frames_low: tuple[FrameDetections, ...],
    *,
    mode: str,  # "iou_standard" | "motion_raw"
    high_thresh: float = 0.50,
    low_thresh: float = 0.15,
    max_lost: int = 8,
    fps: float = 30.0,
    height_px: int = 1920,
) -> tuple[tuple[FrameDetections, ...], dict[str, int]]:
    """Run ByteTrack-style Two-Stage Association over RF-DETR ball detections.

    Non-ball detections (player, racket) are kept at >= high_thresh unchanged.
    """
    res_scale = height_px / 1920.0
    fps_scale = 30.0 / max(fps, 15.0)
    max_gate_high = 220.0 * res_scale * fps_scale
    max_gate_low = 140.0 * res_scale * fps_scale

    tracks: list[BallTrack] = []
    next_id = 1
    stats = {"high_matched": 0, "low_recovered": 0, "static_suppressed": 0}
    out_frames: list[FrameDetections] = []

    for fd in frames_low:
        f_idx = fd.frame_index
        non_balls = [d for d in fd.detections if d.label != "tennis_ball" and d.confidence >= high_thresh]
        high_balls = [d for d in fd.detections if d.label == "tennis_ball" and d.confidence >= high_thresh]
        low_balls = [
            d for d in fd.detections if d.label == "tennis_ball" and low_thresh <= d.confidence < high_thresh
        ]

        matched_track_ids: set[int] = set()
        used_high: set[int] = set()
        selected_det: Detection | None = None
        selected_track: BallTrack | None = None

        # --- Stage 1: Match active tracks to HIGH-confidence balls ---
        pairs_stage1: list[tuple[float, int, int]] = []
        for ti, tr in enumerate(tracks):
            px, py = tr.predict(f_idx)
            dt = max(1, f_idx - tr.last_frame)
            for di, det in enumerate(high_balls):
                if mode == "iou_standard":
                    iou = _box_iou((px, py, tr.w, tr.h), (det.x, det.y, det.width, det.height))
                    if iou >= 0.15:
                        pairs_stage1.append((1.0 - iou, ti, di))
                else:
                    dist = math.hypot(det.x - px, det.y - py)
                    gate = max_gate_high * min(dt, 3)
                    if dist <= gate:
                        pairs_stage1.append((dist, ti, di))
        pairs_stage1.sort(key=lambda item: item[0])

        matched_high_tracks: list[tuple[BallTrack, Detection]] = []
        for _, ti, di in pairs_stage1:
            if tracks[ti].track_id in matched_track_ids or di in used_high:
                continue
            tr = tracks[ti]
            det = high_balls[di]
            if mode == "iou_standard":
                tr.update(det, f_idx, alpha_pos=0.6, alpha_vel=0.4)
            else:
                tr.update(det, f_idx, alpha_pos=1.0, alpha_vel=0.5)
            matched_track_ids.add(tr.track_id)
            used_high.add(di)
            matched_high_tracks.append((tr, det))
            stats["high_matched"] += 1

        # --- Stage 2 (ByteTrack Core): Match UNMATCHED active tracks to LOW-confidence balls ---
        matched_low_tracks: list[tuple[BallTrack, Detection]] = []
        used_low: set[int] = set()
        pairs_stage2: list[tuple[float, int, int]] = []
        for ti, tr in enumerate(tracks):
            if tr.track_id in matched_track_ids or tr.hits < 2 or tr.is_static_decoy:
                continue
            px, py = tr.predict(f_idx)
            dt = max(1, f_idx - tr.last_frame)
            if dt > 3:
                continue
            for di, det in enumerate(low_balls):
                if mode == "iou_standard":
                    iou = _box_iou((px, py, tr.w, tr.h), (det.x, det.y, det.width, det.height))
                    if iou >= 0.10:
                        pairs_stage2.append((1.0 - iou, ti, di))
                else:
                    dist = math.hypot(det.x - px, det.y - py)
                    gate = max_gate_low * min(dt, 2)
                    if dist <= gate:
                        pairs_stage2.append((dist, ti, di))
        pairs_stage2.sort(key=lambda item: item[0])

        for _, ti, di in pairs_stage2:
            if tracks[ti].track_id in matched_track_ids or di in used_low:
                continue
            tr = tracks[ti]
            det = low_balls[di]
            if mode == "iou_standard":
                tr.update(det, f_idx, alpha_pos=0.5, alpha_vel=0.35)
            else:
                tr.update(det, f_idx, alpha_pos=1.0, alpha_vel=0.45)
            matched_track_ids.add(tr.track_id)
            used_low.add(di)
            matched_low_tracks.append((tr, det))
            stats["low_recovered"] += 1

        # Spawn new tracks for unmatched high-confidence balls
        for di, det in enumerate(high_balls):
            if di in used_high:
                continue
            tr = BallTrack(
                track_id=next_id,
                x=det.x,
                y=det.y,
                w=det.width,
                h=det.height,
                last_frame=f_idx,
                last_conf=det.confidence,
            )
            next_id += 1
            tracks.append(tr)
            matched_track_ids.add(tr.track_id)
            matched_high_tracks.append((tr, det))

        # Age and prune unmatched tracks
        surviving: list[BallTrack] = []
        for tr in tracks:
            if tr.track_id not in matched_track_ids:
                tr.lost += 1
            if tr.lost <= max_lost:
                surviving.append(tr)
        tracks = surviving

        # Choose the active ball detection to emit (prefer moving high > moving low)
        moving_high = [(tr, det) for tr, det in matched_high_tracks if not tr.is_static_decoy]
        moving_low = [(tr, det) for tr, det in matched_low_tracks if not tr.is_static_decoy]
        if len(moving_high) < len(matched_high_tracks):
            stats["static_suppressed"] += len(matched_high_tracks) - len(moving_high)

        if moving_high:
            selected_track, selected_det = max(moving_high, key=lambda pair: (pair[0].hits >= 2, pair[1].confidence))
        elif moving_low:
            selected_track, selected_det = max(moving_low, key=lambda pair: (pair[0].hits, pair[1].confidence))
        elif matched_high_tracks and mode == "iou_standard":
            selected_track, selected_det = max(matched_high_tracks, key=lambda pair: pair[1].confidence)

        emitted_balls: list[Detection] = []
        if selected_det is not None and selected_track is not None:
            if mode == "iou_standard":
                # Standard ByteTrack emits Kalman-smoothed track box
                emitted_balls.append(
                    Detection(
                        label="tennis_ball",
                        confidence=max(selected_det.confidence, 0.55),
                        x=selected_track.x,
                        y=selected_track.y,
                        width=selected_track.w,
                        height=selected_track.h,
                    )
                )
            else:
                # Ball-adapted ByteTrack emits RAW RF-DETR box coordinates (preserves sharp Δvy)
                emitted_balls.append(
                    Detection(
                        label="tennis_ball",
                        confidence=max(selected_det.confidence, 0.55),
                        x=selected_det.x,
                        y=selected_det.y,
                        width=selected_det.width,
                        height=selected_det.height,
                    )
                )

        out_frames.append(
            FrameDetections(
                frame_index=f_idx,
                frame_width=fd.frame_width,
                frame_height=fd.frame_height,
                detections=tuple(non_balls + emitted_balls),
            )
        )

    return tuple(out_frames), stats


def _filter_conf(frames_low: tuple[FrameDetections, ...], thresh: float = 0.50) -> tuple[FrameDetections, ...]:
    return tuple(
        FrameDetections(
            frame_index=fd.frame_index,
            frame_width=fd.frame_width,
            frame_height=fd.frame_height,
            detections=tuple(d for d in fd.detections if d.confidence >= thresh),
        )
        for fd in frames_low
    )


def _build_wall_crop_map(
    seg_frames: tuple[FrameDetections, ...],
    crop_cache_path: Path | None,
    start_offset: int,
    wall: WallHomography,
    fps: float,
    width: int,
    height: int,
    wall_cfg: WallImpulseConfig,
) -> dict[int, FrameDetections]:
    coverage = float(WallHomography.assess_points(wall.points, width, height)["coverage_ratio"])
    if coverage >= 0.42 or crop_cache_path is None or not crop_cache_path.is_file():
        return {}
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
        return {}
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
    for ci, cf in enumerate(contacts):
        next_c = contacts[ci + 1] if ci + 1 < len(contacts) else n_f
        w_lo = max(0, cf + lower)
        w_hi = min(n_f - 1, cf + upper, next_c - 1)
        for idx in range(max(0, w_lo - 2), min(n_f - 1, w_hi + 2) + 1):
            padded.add(idx)

    wall_map: dict[int, FrameDetections] = {}
    for idx in sorted(padded):
        ff = seg_frames[idx]
        full_in_wall = [
            d
            for d in ff.detections
            if d.label == "tennis_ball" and d.confidence >= 0.50 and in_roi(d.x, d.y, d.width, d.height)
        ]
        if full_in_wall:
            wall_map[idx] = FrameDetections(idx, width, height, (max(full_in_wall, key=lambda d: d.confidence),))
            continue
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
    return wall_map


def main() -> None:
    video_ids = sorted(VIDEO_SOURCES.keys())
    dets_low_by_vid = _cache_low_conf_detections(video_ids)
    poses_by_vid = {vid: _load_or_compute_poses(vid) for vid in video_ids}

    arms = ("baseline_v2", "bt_iou_standard", "bt_2stage_motion_raw", "bt_2stage_far_wall")
    groups = ("indoor_all_7", "session07_holdout", "youtube_all_4", "youtube_04_test", "all_11")

    agg: dict[str, dict[str, dict[str, list[int]]]] = {
        arm: {g: {"c": [0, 0, 0], "w": [0, 0, 0], "p": [0, 0, 0]} for g in groups} for arm in arms
    }
    low_conf_diag = {"yt_gt_wall_total": 0, "yt_gt_wall_has_high": 0, "yt_gt_wall_only_low": 0, "yt_gt_wall_none": 0}
    per_segment: dict[str, Any] = {}

    for seg in SEGMENTS:
        seg_id = seg["id"]
        vid_id = seg["video_id"]
        start, end = seg["start"], seg["end"]
        labels = json.loads(Path(seg["annotations"]).read_text(encoding="utf-8"))
        cal = json.loads(Path(seg["calibration"]).read_text(encoding="utf-8"))
        wall = WallHomography.from_payload(cal)
        fps = float(labels["fps"])
        w, h = int(cal["frame_width"]), int(cal["frame_height"])
        coverage = float(WallHomography.assess_points(wall.points, w, h)["coverage_ratio"])
        vid_poses = poses_by_vid[vid_id]

        gt_contacts = [
            int(e["frame"]) - start
            for e in labels["events"]
            if start <= e["frame"] < end and e["event_type"] == "contact" and e["certainty"] == "certain"
        ]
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

        raw_low_slice = tuple(
            replace(f, frame_index=i, frame_width=w, frame_height=h)
            for i, f in enumerate(dets_low_by_vid[vid_id][start:end])
        )

        # Diagnostic: on YouTube GT wall frames (±2 window), does RF-DETR even emit a low-conf ball?
        if seg["domain"] == "youtube":
            for gw in gt_walls:
                low_conf_diag["yt_gt_wall_total"] += 1
                has_hi = False
                has_lo = False
                for fi in range(max(0, gw - 2), min(len(raw_low_slice), gw + 3)):
                    for d in raw_low_slice[fi].detections:
                        if d.label != "tennis_ball":
                            continue
                        if d.confidence >= 0.50:
                            has_hi = True
                        elif d.confidence >= LOW_CONF_THRESHOLD:
                            has_lo = True
                if has_hi:
                    low_conf_diag["yt_gt_wall_has_high"] += 1
                elif has_lo:
                    low_conf_diag["yt_gt_wall_only_low"] += 1
                else:
                    low_conf_diag["yt_gt_wall_none"] += 1

        seg_out: dict[str, Any] = {"coverage": round(coverage, 3)}
        for arm in arms:
            if arm == "baseline_v2":
                seg_frames = _filter_conf(raw_low_slice, 0.50)
                bt_stats = {}
            elif arm == "bt_iou_standard":
                seg_frames, bt_stats = apply_bytetrack_filter(
                    raw_low_slice, mode="iou_standard", fps=fps, height_px=h
                )
            elif arm == "bt_2stage_motion_raw":
                seg_frames, bt_stats = apply_bytetrack_filter(
                    raw_low_slice, mode="motion_raw", fps=fps, height_px=h
                )
            elif arm == "bt_2stage_far_wall":
                if coverage < 0.42:
                    seg_frames, bt_stats = apply_bytetrack_filter(
                        raw_low_slice, mode="motion_raw", fps=fps, height_px=h
                    )
                else:
                    seg_frames = _filter_conf(raw_low_slice, 0.50)
                    bt_stats = {}

            wall_cfg = WallImpulseConfig(normalize_to_reference=True, enable_2d_rebound_fallback=True)
            supp_map = _build_wall_crop_map(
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
            for local_i, det_f in enumerate(seg_frames):
                global_i = start + local_i
                pf_local = None
                if det_f.has_class("player"):
                    pf_global = vid_poses.get(global_i)
                    if pf_global is not None and pf_global.landmarks:
                        pf_local = PoseFrame(
                            frame_index=local_i,
                            timestamp_ms=pf_global.timestamp_ms,
                            frame_width=pf_global.frame_width,
                            frame_height=pf_global.frame_height,
                            landmarks=pf_global.landmarks,
                        )
                analyzer.ingest(det_f, pf_local, wall_frame_detections=supp_map.get(local_i))

            final_res = analyzer.finalize()
            shots = final_res["shots"]
            pred_contacts = sorted({int(s["contact_frame"]) for s in shots})
            pred_pairs = [
                (int(s["contact_frame"]), int(s["wall_impact_frame"]))
                for s in shots
                if s.get("wall_impact_frame") is not None and s.get("wall_impact_status") != "not_detected"
            ]
            unpaired_w = [int(uw["wall_frame"]) for uw in final_res["debug"]["unpaired_walls"]]
            pred_walls = sorted([wf for _, wf in pred_pairs] + unpaired_w)

            mc = match_events(pred_contacts, gt_contacts, 5)
            mw = match_events(pred_walls, gt_walls, 5)
            mp = match_pairs(pred_pairs, gt_pairs, contact_tolerance=5, wall_tolerance=5)

            seg_out[arm] = {
                "contacts": [mc["tp"], mc["fp"], mc["fn"]],
                "walls": [mw["tp"], mw["fp"], mw["fn"]],
                "pairs": [mp["tp"], mp["fp"], mp["fn"]],
                "bt_stats": bt_stats,
            }

            target_groups = ["all_11"]
            if seg["domain"] == "indoor":
                target_groups.append("indoor_all_7")
                if seg_id == "session07":
                    target_groups.append("session07_holdout")
            else:
                target_groups.append("youtube_all_4")
                if seg_id == "youtube_04":
                    target_groups.append("youtube_04_test")

            for g in target_groups:
                for key, m in (("c", mc), ("w", mw), ("p", mp)):
                    agg[arm][g][key][0] += m["tp"]
                    agg[arm][g][key][1] += m["fp"]
                    agg[arm][g][key][2] += m["fn"]

        per_segment[seg_id] = seg_out

    summary: dict[str, Any] = {}
    for arm in arms:
        summary[arm] = {}
        for g in groups:
            summary[arm][g] = {
                "contacts": _prf(*agg[arm][g]["c"]),
                "walls": _prf(*agg[arm][g]["w"]),
                "pairs": _prf(*agg[arm][g]["p"]),
            }

    OUT_DIR.mkdir(parents=True, exist_ok=True)
    result_path = OUT_DIR / "results.json"
    result_path.write_text(
        json.dumps(
            {
                "low_conf_threshold": LOW_CONF_THRESHOLD,
                "low_conf_wall_diagnostic": low_conf_diag,
                "summary": summary,
                "per_segment": per_segment,
            },
            indent=2,
            ensure_ascii=False,
        ),
        encoding="utf-8",
    )

    print("\n=== LOW-CONF DIAGNOSTIC ON YOUTUBE GT WALL FRAMES (±2f) ===")
    print(json.dumps(low_conf_diag, indent=2))
    print("\n=== STAGE 33 BYTETRACK + RF-DETR ABLATION (tol=5, Visual Pipeline) ===")
    for g in groups:
        print(f"\n[{g}]")
        for arm in arms:
            c = summary[arm][g]["contacts"]
            w_m = summary[arm][g]["walls"]
            p = summary[arm][g]["pairs"]
            print(
                f"  {arm:22s} | "
                f"C: {c['tp']:2d}/{c['fp']:2d}/{c['fn']:2d} (F1 {c['f1']*100:5.1f}%) | "
                f"W: {w_m['tp']:2d}/{w_m['fp']:2d}/{w_m['fn']:2d} (F1 {w_m['f1']*100:5.1f}%) | "
                f"P: {p['tp']:2d}/{p['fp']:2d}/{p['fn']:2d} (F1 {p['f1']*100:5.1f}%)"
            )
    print(f"\nSaved full results to: {result_path}")


if __name__ == "__main__":
    main()
