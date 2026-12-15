"""Quick diagnostic: compare v2 vs v3b visual/audio walls and sweep WALL_CROP_CONF (0.25 -> 0.15) on v3b."""
from __future__ import annotations

import json
import os
import sys
from pathlib import Path
from typing import Any

os.environ.setdefault("HF_HUB_OFFLINE", "1")
os.environ.setdefault("DO_NOT_TRACK", "1")

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT))
sys.path.insert(0, str(ROOT / "scripts"))
sys.path.insert(0, str(ROOT / "src"))

from eval_bytetrack_ablation import _filter_conf
from eval_v3_vs_v2_all_gt import V2_DET_DIR, _precompute_audio_onsets
from evaluate_full_pipeline_all_gt import SEGMENTS, VIDEO_SOURCES, _load_or_compute_poses, _prf
from experiment_wall_shortflight import reference_pairs

from tennis_ai_coach.analytics import PairingConfig, flight_window_frames, match_pairs
from tennis_ai_coach.calibration import WallHomography
from tennis_ai_coach.detection import Detection, FrameDetections, load_roboflow_frames
from tennis_ai_coach.events.audio_wall import AudioWallConfig, recover_wall_impacts_from_audio
from tennis_ai_coach.events.contact import ContactConfig, detect_contacts, match_events
from tennis_ai_coach.events.wall_impact import WallImpulseConfig
from tennis_ai_coach.pipeline import _wall_crop_box
from tennis_ai_coach.pose import PoseFrame
from tennis_ai_coach.streaming import StreamingSessionAnalyzer
from tennis_ai_coach.video.io import VideoReader

V3B_DIR = ROOT / "outputs/stage34_v3b_eval_20261215"
V3B_ONNX = ROOT / "outputs/v2_finetune_hard_frames_v3b_train_20261215/export/rfdetr_small_v3b.onnx"
V3B_CROP_015_DIR = V3B_DIR / "crop_windows_conf015"


def _ensure_crop_conf015(v3b_dets: dict[str, tuple[FrameDetections, ...]]) -> dict[str, Path]:
    from tennis_ai_coach.detection.onnx_detector import OnnxDetector

    yt_vids = ["youtube_01", "youtube_02", "youtube_03", "youtube_04"]
    missing = [v for v in yt_vids if not (V3B_CROP_015_DIR / f"{v}.json").is_file()]
    if missing:
        V3B_CROP_015_DIR.mkdir(parents=True, exist_ok=True)
        detector = OnnxDetector(V3B_ONNX, device="cuda", confidence=0.15, trt_fp16=False)
        wall_cfg = WallImpulseConfig(normalize_to_reference=True, enable_2d_rebound_fallback=True)
        for vid in missing:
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
                    for i, f in enumerate(v3b_dets[vid][start:end])
                )
                raw_tracks = []
                for f in seg_frames:
                    balls = [d for d in f.detections if d.label == "tennis_ball"]
                    best = max(balls, key=lambda d: d.confidence, default=None)
                    raw_tracks.append({
                        "frame_index": f.frame_index,
                        "x": best.x if best else None,
                        "y": best.y if best else None,
                        "observed": best is not None,
                        "confidence": best.confidence if best else None,
                        "segment_id": 0,
                    })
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
                        crop_det = detector.predict(frame_bgr[y1c:y2c, x1c:x2c], g_idx, threshold=0.15)
                        crop_frames[str(g_idx)] = [
                            {
                                "class": "tennis_ball",
                                "confidence": float(d.confidence),
                                "x": float(d.x) + x1c,
                                "y": float(d.y) + y1c,
                                "width": float(d.width),
                                "height": float(d.height),
                            }
                            for d in crop_det.detections
                            if d.label == "tennis_ball" and d.confidence >= 0.15
                        ]
                finally:
                    reader.close()
            (V3B_CROP_015_DIR / f"{vid}.json").write_text(json.dumps({"frames": crop_frames}, indent=2), encoding="utf-8")
            print(f"Cached conf=0.15 wall-crop {vid}: {len(crop_frames)} frames", flush=True)
    return {vid: V3B_CROP_015_DIR / f"{vid}.json" for vid in yt_vids}


def _eval_yt_with_crop_conf(
    dets_by_vid: dict[str, tuple[FrameDetections, ...]],
    crop_paths: dict[str, Path],
    poses_by_vid: dict[str, dict[int, PoseFrame]],
    audio_onsets: dict[str, Any],
    *,
    crop_conf: float,
    use_audio: bool,
) -> dict[str, Any]:
    yt_segs = [s for s in SEGMENTS if s["domain"] == "youtube"]
    agg = {g: {"c": [0, 0, 0], "w": [0, 0, 0], "p": [0, 0, 0]} for g in ("youtube_all_4", "youtube_04_test")}
    per_seg: dict[str, Any] = {}
    wall_cfg = WallImpulseConfig(normalize_to_reference=True, enable_2d_rebound_fallback=True)
    audio_cfg = AudioWallConfig(max_wall_coverage_ratio=0.42)

    for seg in yt_segs:
        sid = seg["id"]
        vid = seg["video_id"]
        start, end = seg["start"], seg["end"]
        labels = json.loads(Path(seg["annotations"]).read_text(encoding="utf-8"))
        cal = json.loads(Path(seg["calibration"]).read_text(encoding="utf-8"))
        wall = WallHomography.from_payload(cal)
        fps = float(labels["fps"])
        w, h = int(cal["frame_width"]), int(cal["frame_height"])
        coverage = float(WallHomography.assess_points(wall.points, w, h)["coverage_ratio"])
        vid_poses = poses_by_vid[vid]

        gt_c = [int(e["frame"]) - start for e in labels["events"] if start <= e["frame"] < end and e["event_type"] == "contact" and e["certainty"] == "certain"]
        gt_w = [int(e["frame"]) - start for e in labels["events"] if start <= e["frame"] < end and e["event_type"] == "wall_impact" and e["certainty"] == "certain"]
        gt_p = [(c - start, wf - start) for c, wf in reference_pairs(labels, 0) if start <= c < end and start <= wf < end]

        raw_slice = tuple(FrameDetections(i, w, h, f.detections) for i, f in enumerate(dets_by_vid[vid][start:end]))
        seg_frames = _filter_conf(raw_slice, 0.50)

        crop_dict = json.loads(crop_paths[vid].read_text(encoding="utf-8"))["frames"]
        raw_tracks = []
        for f in seg_frames:
            balls = [d for d in f.detections if d.label == "tennis_ball"]
            best = max(balls, key=lambda d: d.confidence, default=None)
            raw_tracks.append({"frame_index": f.frame_index, "x": best.x if best else None, "y": best.y if best else None, "observed": best is not None, "confidence": best.confidence if best else None, "segment_id": 0})
        contacts = [int(e["frame_index"]) for e in detect_contacts(seg_frames, raw_tracks, ContactConfig())["events"]]
        lower, upper = flight_window_frames(fps, PairingConfig())
        res_scale = wall_cfg.reference_height_px / float(h) if h > 0 else 1.0

        def in_roi(
            x: float,
            y: float,
            wp: float,
            hp: float,
            _wall: WallHomography = wall,
            _res_scale: float = res_scale,
        ) -> bool:
            u, v = _wall.image_to_wall((x, y))
            return (
                wall_cfg.min_u <= u <= wall_cfg.max_u
                and wall_cfg.min_v <= v <= wall_cfg.max_v
                and min(wp, hp) * _res_scale <= wall_cfg.max_median_min_side_px
            )

        padded: set[int] = set()
        n_f = len(seg_frames)
        for ci, cf in enumerate(contacts):
            next_c = contacts[ci + 1] if ci + 1 < len(contacts) else n_f
            for idx in range(max(0, cf + lower - 2), min(n_f - 1, cf + upper, next_c - 1) + 3):
                if 0 <= idx < n_f:
                    padded.add(idx)

        supp_map: dict[int, FrameDetections] = {}
        for idx in sorted(padded):
            ff = seg_frames[idx]
            full_w = [d for d in ff.detections if d.label == "tennis_ball" and d.confidence >= 0.50 and in_roi(d.x, d.y, d.width, d.height)]
            if full_w:
                supp_map[idx] = FrameDetections(idx, w, h, (max(full_w, key=lambda d: d.confidence),))
                continue
            valid_c = [p for p in crop_dict.get(str(start + idx), []) if p["confidence"] >= crop_conf and in_roi(p["x"], p["y"], p["width"], p["height"])]
            if valid_c:
                bp = max(valid_c, key=lambda p: p["confidence"])
                supp_map[idx] = FrameDetections(idx, w, h, (Detection("tennis_ball", max(float(bp["confidence"]), 0.55), float(bp["x"]), float(bp["y"]), float(bp["width"]), float(bp["height"])),))
            else:
                supp_map[idx] = FrameDetections(idx, w, h, tuple(d for d in ff.detections if d.label != "tennis_ball"))

        ball_xy_map: dict[int, tuple[float, float]] = {}
        for f in seg_frames:
            best = max((d for d in f.detections if d.label == "tennis_ball" and d.confidence >= 0.50), key=lambda d: d.confidence, default=None)
            if best is not None:
                ball_xy_map[f.frame_index] = (best.x, best.y)
        for fi, wf in supp_map.items():
            if fi not in ball_xy_map:
                best = max((d for d in wf.detections if d.label == "tennis_ball"), key=lambda d: d.confidence, default=None)
                if best is not None:
                    ball_xy_map[fi] = (best.x, best.y)

        analyzer = StreamingSessionAnalyzer(wall=wall, fps=fps, wall_distance_m=seg["distance_m"], handedness=seg["handedness"], contact_config=ContactConfig(suppression="nms"), wall_config=wall_cfg, pairing_config=PairingConfig())
        for local_i, det_f in enumerate(seg_frames):
            pf_g = vid_poses.get(start + local_i) if det_f.has_class("player") else None
            pf_l = PoseFrame(local_i, pf_g.timestamp_ms, pf_g.frame_width, pf_g.frame_height, pf_g.landmarks) if (pf_g and pf_g.landmarks) else None
            analyzer.ingest(det_f, pf_l, wall_frame_detections=supp_map.get(local_i))
        final_res = analyzer.finalize()
        if use_audio and coverage < 0.42 and audio_onsets.get(vid) is not None:
            recover_wall_impacts_from_audio(final_res, onset_zscores=audio_onsets[vid][start:end], fps=fps, wall=wall, wall_distance_m=seg["distance_m"], wall_coverage_ratio=coverage, ball_xy_map=ball_xy_map, config=audio_cfg, pairing_config=PairingConfig())

        shots = final_res["shots"]
        pred_c = sorted({int(s["contact_frame"]) for s in shots})
        pred_p = [(int(s["contact_frame"]), int(s["wall_impact_frame"])) for s in shots if s.get("wall_impact_frame") is not None and s.get("wall_impact_status") != "not_detected"]
        pred_w = sorted([wf for _, wf in pred_p] + [int(uw["wall_frame"]) for uw in final_res["debug"]["unpaired_walls"]])
        mc, mw, mp = (
            match_events(pred_c, gt_c, 5),
            match_events(pred_w, gt_w, 5),
            match_pairs(pred_p, gt_p, contact_tolerance=5, wall_tolerance=5),
        )
        per_seg[sid] = {"w_list": pred_w, "gt_w": gt_w, "c": [mc["tp"], mc["fp"], mc["fn"]], "w": [mw["tp"], mw["fp"], mw["fn"]], "p": [mp["tp"], mp["fp"], mp["fn"]]}
        for g in (["youtube_all_4", "youtube_04_test"] if sid == "youtube_04" else ["youtube_all_4"]):
            for k, m in (("c", mc), ("w", mw), ("p", mp)):
                agg[g][k][0] += m["tp"]; agg[g][k][1] += m["fp"]; agg[g][k][2] += m["fn"]

    return {
        "groups": {g: {k: _prf(*agg[g][k[0]]) for k in ("contacts", "walls", "pairs")} for g in agg},
        "per_seg": per_seg,
    }


def main() -> None:
    yt_vids = ["youtube_01", "youtube_02", "youtube_03", "youtube_04"]
    v2_d = {v: load_roboflow_frames(V2_DET_DIR / f"{v}.jsonl") for v in yt_vids}
    v3b_d = {v: load_roboflow_frames(V3B_DIR / "detections_conf015" / f"{v}.jsonl") for v in yt_vids}
    v2_crops = {v: Path(VIDEO_SOURCES[v]["crop_cache_new"]) for v in yt_vids}
    v3b_crops_015 = _ensure_crop_conf015(v3b_d)
    poses = {v: _load_or_compute_poses(v) for v in yt_vids}
    audio = _precompute_audio_onsets()

    print("=== v2 BASELINE (crop>=0.25) ===")
    for ua in (False, True):
        r2 = _eval_yt_with_crop_conf(v2_d, v2_crops, poses, audio, crop_conf=0.25, use_audio=ua)
        g = r2["groups"]
        print(f"  v2 audio={ua!s:5s} | yt4 W={g['youtube_all_4']['walls']['f1']*100:5.1f}% P={g['youtube_all_4']['pairs']['f1']*100:5.1f}% | yt04 W={g['youtube_04_test']['walls']['f1']*100:5.1f}% P={g['youtube_04_test']['pairs']['f1']*100:5.1f}%")
        if ua:
            for sid, ps in r2["per_seg"].items():
                print(f"    {sid:12s} W={ps['w']} pred={ps['w_list']}")

    print("\n=== v3b WALL_CROP_CONF SWEEP (0.25 -> 0.15) ===")
    for cc in (0.25, 0.20, 0.18, 0.15):
        for ua in (False, True):
            r3 = _eval_yt_with_crop_conf(v3b_d, v3b_crops_015, poses, audio, crop_conf=cc, use_audio=ua)
            g = r3["groups"]
            print(f"  v3b crop>={cc:.2f} audio={ua!s:5s} | yt4 W={g['youtube_all_4']['walls']['f1']*100:5.1f}% ({g['youtube_all_4']['walls']['tp']}/{g['youtube_all_4']['walls']['fp']}/{g['youtube_all_4']['walls']['fn']}) P={g['youtube_all_4']['pairs']['f1']*100:5.1f}% | yt04 W={g['youtube_04_test']['walls']['f1']*100:5.1f}% ({g['youtube_04_test']['walls']['tp']}/{g['youtube_04_test']['walls']['fp']}/{g['youtube_04_test']['walls']['fn']}) P={g['youtube_04_test']['pairs']['f1']*100:5.1f}%")
            if cc == 0.20:
                for sid, ps in r3["per_seg"].items():
                    print(f"    {sid:12s} C={ps['c']} W={ps['w']} P={ps['p']} predW={ps['w_list']}")


if __name__ == "__main__":
    main()
