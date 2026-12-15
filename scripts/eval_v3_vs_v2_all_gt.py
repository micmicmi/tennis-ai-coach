"""Stage 34 — RF-DETR Small v3 vs v2 Zero-Regression Gate & Stress Evaluation.

Evaluates candidate RF-DETR v3 ONNX against production RF-DETR v2 across:
  1. All 11 GT videos (12 segments, 7,516 frames) in TWO modes (tol=5):
     - Visual Production: ByteTrackBallFilter (coverage >= 0.42) + Wall-Crop (< 0.42)
     - Full Production (+Audio): adds Audio Peaks v3-E7 (< 0.42)
  2. Decoy & Landscape Stress Check:
     - youtube_06_1024p (train static decoys / multi-ball)
     - youtube_10_rally_01, 08, 14 (validation landscape 1920x1080)

Zero changes to src/tennis_ai_coach/ or models/rfdetr_small_hard_frames_v2/.
"""
from __future__ import annotations

import argparse
import json
import os
import sys
import time
from collections import Counter
from pathlib import Path
from typing import Any

os.environ.setdefault("HF_HUB_OFFLINE", "1")
os.environ.setdefault("DO_NOT_TRACK", "1")

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT))
sys.path.insert(0, str(ROOT / "scripts"))
sys.path.insert(0, str(ROOT / "src"))

from eval_bytetrack_ablation import _build_wall_crop_map, _filter_conf
from evaluate_full_pipeline_all_gt import (
    SEGMENTS,
    VIDEO_SOURCES,
    _load_or_compute_poses,
    _prf,
)
from experiment_wall_shortflight import reference_pairs

from tennis_ai_coach.analytics import PairingConfig, flight_window_frames, match_pairs
from tennis_ai_coach.calibration import WallHomography
from tennis_ai_coach.detection import Detection, FrameDetections, load_roboflow_frames
from tennis_ai_coach.events.audio_wall import (
    AudioWallConfig,
    compute_audio_onset_zscores,
    extract_audio_pcm,
    recover_wall_impacts_from_audio,
)
from tennis_ai_coach.events.contact import ContactConfig, detect_contacts, match_events
from tennis_ai_coach.events.wall_impact import WallImpulseConfig
from tennis_ai_coach.pipeline import _wall_crop_box
from tennis_ai_coach.pose import PoseFrame
from tennis_ai_coach.streaming import StreamingSessionAnalyzer
from tennis_ai_coach.tracking.bytetrack_ball import ByteTrackBallConfig, ByteTrackBallFilter
from tennis_ai_coach.video.io import VideoReader

V2_DET_DIR = ROOT / "outputs" / "bytetrack_ablation_20261213" / "detections_conf015"
V2_STRESS_DET_DIR = ROOT / "outputs" / "stage34_v3_mining_20261214" / "detections"
OUT_DIR = ROOT / "outputs" / "stage34_v3_eval_20261214"
V3_DET_DIR = OUT_DIR / "detections_conf015"
V3_CROP_DIR = OUT_DIR / "crop_windows"
V3_STRESS_DIR = OUT_DIR / "stress_conf015"

LOW_CONF = 0.15
WALL_CROP_CONF = 0.25

STRESS_CLIPS = [
    ("youtube_06_1024p", ROOT / "data/incoming/youtube_20261129_new/youtube_06_1024p.mp4"),
    ("youtube_10_rally_01", ROOT / "data/processed/youtube_10_rallies/youtube_10_rally_01.mp4"),
    ("youtube_10_rally_08", ROOT / "data/processed/youtube_10_rallies/youtube_10_rally_08.mp4"),
    ("youtube_10_rally_14", ROOT / "data/processed/youtube_10_rallies/youtube_10_rally_14.mp4"),
]


def _scan_to_jsonl(detector: Any, video_path: Path, out_path: Path, label: str) -> None:
    out_path.parent.mkdir(parents=True, exist_ok=True)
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
    print(f"  Cached {label}: {n_frames} frames in {dt:.1f}s ({n_frames / max(dt, 1e-6):.1f} FPS)", flush=True)


def _ensure_v3_caches(
    v3_onnx: Path,
    out_dir: Path = OUT_DIR,
    cand_label: str = "v3",
) -> tuple[dict[str, tuple[FrameDetections, ...]], dict[str, Path]]:
    from tennis_ai_coach.detection.onnx_detector import OnnxDetector

    det_dir = out_dir / "detections_conf015"
    crop_dir = out_dir / "crop_windows"
    stress_dir = out_dir / "stress_conf015"

    video_ids = sorted(VIDEO_SOURCES.keys())
    missing_gt = [vid for vid in video_ids if not (det_dir / f"{vid}.jsonl").is_file()]
    missing_stress = [cid for cid, _ in STRESS_CLIPS if not (stress_dir / f"{cid}.jsonl").is_file()]
    yt_vids = ["youtube_01", "youtube_02", "youtube_03", "youtube_04"]
    missing_crops = [vid for vid in yt_vids if not (crop_dir / f"{vid}.json").is_file()]

    detector = None
    if missing_gt or missing_stress or missing_crops:
        if not v3_onnx.is_file():
            raise FileNotFoundError(f"{cand_label} ONNX weights not found: {v3_onnx}")
        print(f"[{cand_label} Cache] Initializing OnnxDetector (CUDA FP32, conf={LOW_CONF}) from {v3_onnx}...", flush=True)
        detector = OnnxDetector(v3_onnx, device="cuda", confidence=LOW_CONF, trt_fp16=False)
        print(f"[{cand_label} Cache] Providers: {detector.providers}", flush=True)

    for vid in missing_gt:
        _scan_to_jsonl(detector, Path(VIDEO_SOURCES[vid]["video"]), det_dir / f"{vid}.jsonl", f"gt/{vid}")

    for cid, vpath in STRESS_CLIPS:
        if cid in missing_stress:
            _scan_to_jsonl(detector, vpath, stress_dir / f"{cid}.jsonl", f"stress/{cid}")

    v3_dets = {vid: load_roboflow_frames(det_dir / f"{vid}.jsonl") for vid in video_ids}

    # Build candidate's own Wall-Crop caches for far-wall YouTube videos
    if missing_crops:
        crop_dir.mkdir(parents=True, exist_ok=True)
        wall_cfg = WallImpulseConfig(normalize_to_reference=True, enable_2d_rebound_fallback=True)
        for vid in missing_crops:
            segs = [s for s in SEGMENTS if s["video_id"] == vid]
            video_path = Path(VIDEO_SOURCES[vid]["video"])
            crop_frames: dict[str, list[dict[str, Any]]] = {}
            wanted_by_crop: dict[tuple[int, int, int, int], set[int]] = {}

            for seg in segs:
                start, end = seg["start"], seg["end"]
                labels = json.loads(Path(seg["annotations"]).read_text(encoding="utf-8"))
                cal = json.loads(Path(seg["calibration"]).read_text(encoding="utf-8"))
                wall = WallHomography.from_payload(cal)
                fps = float(labels["fps"])
                w, h = int(cal["frame_width"]), int(cal["frame_height"])
                seg_frames = tuple(
                    FrameDetections(
                        frame_index=i,
                        frame_width=w,
                        frame_height=h,
                        detections=tuple(d for d in f.detections if d.confidence >= 0.50),
                    )
                    for i, f in enumerate(v3_dets[vid][start:end])
                )
                raw_tracks = []
                for f in seg_frames:
                    balls = [d for d in f.detections if d.label == "tennis_ball"]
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
                lower, upper = flight_window_frames(fps, PairingConfig())
                res_scale = wall_cfg.reference_height_px / float(h) if h > 0 else 1.0
                crop_box = _wall_crop_box(wall, w, h)
                wanted_set = wanted_by_crop.setdefault(crop_box, set())

                n_f = len(seg_frames)
                for ci, cf in enumerate(contacts):
                    next_c = contacts[ci + 1] if ci + 1 < len(contacts) else n_f
                    w_lo = max(0, cf + lower)
                    w_hi = min(n_f - 1, cf + upper, next_c - 1)
                    for idx in range(max(0, w_lo - 2), min(n_f - 1, w_hi + 2) + 1):
                        ff = seg_frames[idx]
                        has_wall_ball = any(
                            d.label == "tennis_ball"
                            and wall_cfg.min_u <= wall.image_to_wall((d.x, d.y))[0] <= wall_cfg.max_u
                            and wall_cfg.min_v <= wall.image_to_wall((d.x, d.y))[1] <= wall_cfg.max_v
                            and min(d.width, d.height) * res_scale <= wall_cfg.max_median_min_side_px
                            for d in ff.detections
                        )
                        if not has_wall_ball:
                            wanted_set.add(start + idx)

            for crop_box, wanted_global in wanted_by_crop.items():
                if not wanted_global:
                    continue
                x1c, y1c, x2c, y2c = crop_box
                reader = VideoReader(video_path)
                try:
                    for g_idx, frame_bgr in reader.sparse_frames(wanted_global):
                        if frame_bgr is None:
                            continue
                        crop_det = detector.predict(
                            frame_bgr[y1c:y2c, x1c:x2c],
                            g_idx,
                            threshold=WALL_CROP_CONF,
                        )
                        preds = [
                            {
                                "class": "tennis_ball",
                                "confidence": float(d.confidence),
                                "x": float(d.x) + x1c,
                                "y": float(d.y) + y1c,
                                "width": float(d.width),
                                "height": float(d.height),
                            }
                            for d in crop_det.detections
                            if d.label == "tennis_ball" and d.confidence >= WALL_CROP_CONF
                        ]
                        crop_frames[str(g_idx)] = preds
                finally:
                    reader.close()

            crop_out = crop_dir / f"{vid}.json"
            crop_out.write_text(json.dumps({"frames": crop_frames}, indent=2), encoding="utf-8")
            print(f"  Cached {cand_label} Wall-Crop {vid}: {len(crop_frames)} frames", flush=True)

    crop_paths = {vid: crop_dir / f"{vid}.json" for vid in yt_vids}
    return v3_dets, crop_paths


def _precompute_audio_onsets() -> dict[str, Any]:
    """Extract positive spectral flux onset z-scores once per YouTube video."""
    audio_cfg = AudioWallConfig(max_wall_coverage_ratio=0.42)
    onsets: dict[str, Any] = {}
    for vid in ("youtube_01", "youtube_02", "youtube_03", "youtube_04"):
        video_path = Path(VIDEO_SOURCES[vid]["video"])
        total_frames = len(load_roboflow_frames(V2_DET_DIR / f"{vid}.jsonl"))
        # Read actual fps from segment annotation
        seg = next(s for s in SEGMENTS if s["video_id"] == vid)
        fps = float(json.loads(Path(seg["annotations"]).read_text(encoding="utf-8"))["fps"])
        pcm = extract_audio_pcm(video_path, sample_rate=audio_cfg.sample_rate)
        if pcm is None:
            onsets[vid] = None
        else:
            onsets[vid] = compute_audio_onset_zscores(pcm, fps=fps, num_frames=total_frames, config=audio_cfg)
    return onsets


def _run_bytetrack_near(
    raw_low_slice: tuple[FrameDetections, ...],
    *,
    fps: float,
    height: int,
    coverage: float,
) -> tuple[FrameDetections, ...]:
    if coverage < 0.42:
        return _filter_conf(raw_low_slice, 0.50)
    bt = ByteTrackBallFilter(
        fps=fps,
        height_px=height,
        config=ByteTrackBallConfig(high_threshold=0.50, low_threshold=0.15),
    )
    return tuple(bt.filter_frame(fd) for fd in raw_low_slice)


def _evaluate_model_arm(
    *,
    model_name: str,
    dets_by_vid: dict[str, tuple[FrameDetections, ...]],
    crop_paths_by_vid: dict[str, Path | None],
    poses_by_vid: dict[str, dict[int, PoseFrame]],
    audio_onsets: dict[str, Any],
    use_audio: bool,
) -> dict[str, Any]:
    groups = ("indoor_all_7", "session05_test", "session07_holdout", "youtube_all_4", "youtube_04_test", "all_11")
    agg: dict[str, dict[str, list[int]]] = {g: {"c": [0, 0, 0], "w": [0, 0, 0], "p": [0, 0, 0]} for g in groups}
    per_segment: dict[str, Any] = {}
    audio_cfg = AudioWallConfig(max_wall_coverage_ratio=0.42)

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
            FrameDetections(frame_index=i, frame_width=w, frame_height=h, detections=f.detections)
            for i, f in enumerate(dets_by_vid[vid_id][start:end])
        )
        seg_frames = _run_bytetrack_near(raw_low_slice, fps=fps, height=h, coverage=coverage)

        wall_cfg = WallImpulseConfig(normalize_to_reference=True, enable_2d_rebound_fallback=True)
        supp_map = _build_wall_crop_map(
            seg_frames,
            crop_paths_by_vid.get(vid_id),
            start,
            wall,
            fps,
            w,
            h,
            wall_cfg,
        )

        # Build ball_xy_map for Audio Peaks gating (full-frame or wall-crop)
        ball_xy_map: dict[int, tuple[float, float]] = {}
        for f in seg_frames:
            balls = [d for d in f.detections if d.label == "tennis_ball" and d.confidence >= 0.50]
            best = max(balls, key=lambda d: d.confidence, default=None)
            if best is not None:
                ball_xy_map[f.frame_index] = (best.x, best.y)
        for f_idx, wf in supp_map.items():
            if f_idx not in ball_xy_map:
                c_balls = [d for d in wf.detections if d.label == "tennis_ball"]
                best = max(c_balls, key=lambda d: d.confidence, default=None)
                if best is not None:
                    ball_xy_map[f_idx] = (best.x, best.y)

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
        if use_audio and coverage < 0.42:
            full_onset = audio_onsets.get(vid_id)
            if full_onset is not None:
                seg_onset = full_onset[start:end]
                recover_wall_impacts_from_audio(
                    final_res,
                    onset_zscores=seg_onset,
                    fps=fps,
                    wall=wall,
                    wall_distance_m=seg["distance_m"],
                    wall_coverage_ratio=coverage,
                    ball_xy_map=ball_xy_map,
                    config=audio_cfg,
                    pairing_config=PairingConfig(),
                )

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

        per_segment[seg_id] = {
            "contacts": [mc["tp"], mc["fp"], mc["fn"]],
            "walls": [mw["tp"], mw["fp"], mw["fn"]],
            "pairs": [mp["tp"], mp["fp"], mp["fn"]],
        }

        target_groups = ["all_11"]
        if seg["domain"] == "indoor":
            target_groups.append("indoor_all_7")
            if seg_id == "session05":
                target_groups.append("session05_test")
            elif seg_id == "session07":
                target_groups.append("session07_holdout")
        else:
            target_groups.append("youtube_all_4")
            if seg_id == "youtube_04":
                target_groups.append("youtube_04_test")

        for g in target_groups:
            for key, m in (("c", mc), ("w", mw), ("p", mp)):
                agg[g][key][0] += m["tp"]
                agg[g][key][1] += m["fp"]
                agg[g][key][2] += m["fn"]

    return {
        "model": model_name,
        "use_audio": use_audio,
        "groups": {
            g: {
                "contacts": _prf(*agg[g]["c"]),
                "walls": _prf(*agg[g]["w"]),
                "pairs": _prf(*agg[g]["p"]),
            }
            for g in groups
        },
        "per_segment": per_segment,
    }


def _shoe_hit(ball: Detection, player: Detection) -> bool:
    left = player.x - 0.55 * player.width
    right = player.x + 0.55 * player.width
    top = player.y + 0.25 * player.height
    bottom = player.y + 0.58 * player.height
    return left <= ball.x <= right and top <= ball.y <= bottom


def _stress_metrics(frames: tuple[FrameDetections, ...]) -> dict[str, int]:
    grid_hi: Counter[tuple[int, int]] = Counter()
    grid_all: Counter[tuple[int, int]] = Counter()
    for fd in frames:
        balls = [d for d in fd.detections if d.label == "tennis_ball"]
        grid_hi.update({(round(b.x / 30.0), round(b.y / 30.0)) for b in balls if b.confidence >= 0.50})
        grid_all.update({(round(b.x / 30.0), round(b.y / 30.0)) for b in balls if b.confidence >= LOW_CONF})
    static_cells = {c for c in set(grid_hi) | set(grid_all) if grid_hi[c] >= 8 or grid_all[c] >= 12}

    m = {
        "frames": len(frames),
        "hi_ball_frames": 0,
        "lo_only_frames": 0,
        "no_ball_frames": 0,
        "multi_ball_ge050": 0,
        "shoe_fp_ge050": 0,
        "static_cells": len(static_cells),
        "static_hits_ge050": 0,
    }
    for fd in frames:
        balls_hi = [d for d in fd.detections if d.label == "tennis_ball" and d.confidence >= 0.50]
        balls_lo = [d for d in fd.detections if d.label == "tennis_ball" and LOW_CONF <= d.confidence < 0.50]
        players = [d for d in fd.detections if d.label == "player" and d.confidence >= 0.50]
        if balls_hi:
            m["hi_ball_frames"] += 1
        elif balls_lo:
            m["lo_only_frames"] += 1
        else:
            m["no_ball_frames"] += 1
        if len(balls_hi) >= 2:
            m["multi_ball_ge050"] += 1
        if any(_shoe_hit(b, p) for b in balls_hi for p in players):
            m["shoe_fp_ge050"] += 1
        if any((round(b.x / 30.0), round(b.y / 30.0)) in static_cells for b in balls_hi):
            m["static_hits_ge050"] += 1
    return m


def main() -> None:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument(
        "--v3-onnx",
        type=Path,
        default=ROOT / "outputs/exact_original_hard_frames_v3_train_20261214/export/rfdetr_small_v3.onnx",
    )
    parser.add_argument("--out-dir", type=Path, default=OUT_DIR)
    parser.add_argument("--candidate-name", type=str, default="v3")
    args = parser.parse_args()

    out_dir: Path = args.out_dir
    cand = args.candidate_name
    cand_vis = f"{cand}_visual_prod"
    cand_full = f"{cand}_full_audio"
    stress_dir = out_dir / "stress_conf015"

    video_ids = sorted(VIDEO_SOURCES.keys())
    v2_dets = {vid: load_roboflow_frames(V2_DET_DIR / f"{vid}.jsonl") for vid in video_ids}
    v2_crops = {vid: VIDEO_SOURCES[vid].get("crop_cache_new") for vid in video_ids}
    v3_dets, v3_crops = _ensure_v3_caches(args.v3_onnx, out_dir=out_dir, cand_label=cand)
    poses_by_vid = {vid: _load_or_compute_poses(vid) for vid in video_ids}
    audio_onsets = _precompute_audio_onsets()

    arms = {
        "v2_visual_prod": _evaluate_model_arm(
            model_name="v2",
            dets_by_vid=v2_dets,
            crop_paths_by_vid=v2_crops,
            poses_by_vid=poses_by_vid,
            audio_onsets=audio_onsets,
            use_audio=False,
        ),
        cand_vis: _evaluate_model_arm(
            model_name=cand,
            dets_by_vid=v3_dets,
            crop_paths_by_vid=v3_crops,
            poses_by_vid=poses_by_vid,
            audio_onsets=audio_onsets,
            use_audio=False,
        ),
        "v2_full_audio": _evaluate_model_arm(
            model_name="v2",
            dets_by_vid=v2_dets,
            crop_paths_by_vid=v2_crops,
            poses_by_vid=poses_by_vid,
            audio_onsets=audio_onsets,
            use_audio=True,
        ),
        cand_full: _evaluate_model_arm(
            model_name=cand,
            dets_by_vid=v3_dets,
            crop_paths_by_vid=v3_crops,
            poses_by_vid=poses_by_vid,
            audio_onsets=audio_onsets,
            use_audio=True,
        ),
    }

    stress: dict[str, Any] = {}
    for cid, _ in STRESS_CLIPS:
        m_v2 = _stress_metrics(load_roboflow_frames(V2_STRESS_DET_DIR / f"{cid}.jsonl"))
        m_v3 = _stress_metrics(load_roboflow_frames(stress_dir / f"{cid}.jsonl"))
        stress[cid] = {"v2": m_v2, cand: m_v3}

    # Zero-Regression Gate check (candidate vs v2)
    v2f = arms["v2_full_audio"]["groups"]
    v3f = arms[cand_full]["groups"]
    v2v = arms["v2_visual_prod"]["groups"]
    v3v = arms[cand_vis]["groups"]

    indoor_zero_reg = (
        v3f["indoor_all_7"]["walls"]["f1"] >= v2f["indoor_all_7"]["walls"]["f1"]
        and v3f["indoor_all_7"]["pairs"]["f1"] >= v2f["indoor_all_7"]["pairs"]["f1"]
        and v3f["session07_holdout"]["walls"]["f1"] >= v2f["session07_holdout"]["walls"]["f1"]
        and v3f["session07_holdout"]["pairs"]["f1"] >= v2f["session07_holdout"]["pairs"]["f1"]
    )
    yt_visual_improved = (
        v3v["youtube_all_4"]["walls"]["f1"] > v2v["youtube_all_4"]["walls"]["f1"]
        or v3v["youtube_all_4"]["pairs"]["f1"] > v2v["youtube_all_4"]["pairs"]["f1"]
    )
    yt_full_non_reg = (
        v3f["youtube_all_4"]["pairs"]["f1"] >= v2f["youtube_all_4"]["pairs"]["f1"]
        and v3f["youtube_04_test"]["pairs"]["f1"] >= v2f["youtube_04_test"]["pairs"]["f1"]
    )
    verdict = {
        "verdict": "GO" if (indoor_zero_reg and yt_full_non_reg and (yt_visual_improved or v3f["all_11"]["pairs"]["f1"] > v2f["all_11"]["pairs"]["f1"])) else "REVIEW / NO-GO",
        "indoor_zero_regression": indoor_zero_reg,
        "youtube_visual_improved": yt_visual_improved,
        "youtube_full_audio_non_regression": yt_full_non_reg,
        "deltas_full_audio_pct": {
            g: {
                k: round((v3f[g][k]["f1"] - v2f[g][k]["f1"]) * 100.0, 2)
                for k in ("contacts", "walls", "pairs")
            }
            for g in ("indoor_all_7", "session05_test", "session07_holdout", "youtube_all_4", "youtube_04_test", "all_11")
        },
        "deltas_visual_pct": {
            g: {
                k: round((v3v[g][k]["f1"] - v2v[g][k]["f1"]) * 100.0, 2)
                for k in ("contacts", "walls", "pairs")
            }
            for g in ("indoor_all_7", "session05_test", "session07_holdout", "youtube_all_4", "youtube_04_test", "all_11")
        },
    }

    out_dir.mkdir(parents=True, exist_ok=True)
    res_path = out_dir / "results.json"
    res_path.write_text(
        json.dumps({"arms": arms, "stress_check": stress, "gate": verdict}, indent=2, ensure_ascii=False),
        encoding="utf-8",
    )

    print(f"\n=== STAGE 34 RF-DETR {cand} vs v2 EVALUATION (tol=5) ===")
    for g in ("indoor_all_7", "session05_test", "session07_holdout", "youtube_all_4", "youtube_04_test", "all_11"):
        print(f"\n[{g}]")
        for arm_key in ("v2_visual_prod", cand_vis, "v2_full_audio", cand_full):
            c = arms[arm_key]["groups"][g]["contacts"]
            w_m = arms[arm_key]["groups"][g]["walls"]
            p = arms[arm_key]["groups"][g]["pairs"]
            print(
                f"  {arm_key:16s} | "
                f"C: {c['tp']:2d}/{c['fp']:2d}/{c['fn']:2d} (F1 {c['f1']*100:5.1f}%) | "
                f"W: {w_m['tp']:2d}/{w_m['fp']:2d}/{w_m['fn']:2d} (F1 {w_m['f1']*100:5.1f}%) | "
                f"P: {p['tp']:2d}/{p['fp']:2d}/{p['fn']:2d} (F1 {p['f1']*100:5.1f}%)"
            )

    print(f"\n=== PER-SEGMENT DELTAS ({cand_full} vs v2_full_audio) ===")
    for seg in SEGMENTS:
        sid = seg["id"]
        d2 = arms["v2_full_audio"]["per_segment"][sid]
        d3 = arms[cand_full]["per_segment"][sid]
        if d2 != d3:
            print(
                f"  {sid:12s} | v2 C/W/P={d2['contacts']}/{d2['walls']}/{d2['pairs']} "
                f"-> {cand} C/W/P={d3['contacts']}/{d3['walls']}/{d3['pairs']}"
            )

    print("\n=== DECOY & LANDSCAPE STRESS CHECK (conf >= 0.50) ===")
    for cid, pair in stress.items():
        m2, m3 = pair["v2"], pair[cand]
        print(
            f"  {cid:20s} | hi_ball: {m2['hi_ball_frames']:3d}->{m3['hi_ball_frames']:3d} | "
            f"multi: {m2['multi_ball_ge050']:3d}->{m3['multi_ball_ge050']:3d} | "
            f"shoe_fp: {m2['shoe_fp_ge050']:3d}->{m3['shoe_fp_ge050']:3d} | "
            f"static_hits: {m2['static_hits_ge050']:3d}->{m3['static_hits_ge050']:3d}"
        )

    print("\n=== ZERO-REGRESSION GATE VERDICT ===")
    print(json.dumps(verdict, indent=2))
    print(f"\nSaved full results to: {res_path}")


if __name__ == "__main__":
    main()
