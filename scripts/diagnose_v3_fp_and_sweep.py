"""Option 2: Root-cause diagnosis of v3 FP contacts in youtube_01b/04 and Threshold Sweep on cached v3 detections."""
from __future__ import annotations

import json
import math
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

from eval_bytetrack_ablation import _build_wall_crop_map, _filter_conf
from eval_v3_vs_v2_all_gt import (
    OUT_DIR,
    STRESS_CLIPS,
    V2_DET_DIR,
    V3_CROP_DIR,
    V3_DET_DIR,
    V3_STRESS_DIR,
    _precompute_audio_onsets,
)
from evaluate_full_pipeline_all_gt import SEGMENTS, VIDEO_SOURCES, _load_or_compute_poses, _prf
from experiment_wall_shortflight import reference_pairs

from tennis_ai_coach.analytics import PairingConfig, match_pairs
from tennis_ai_coach.calibration import WallHomography
from tennis_ai_coach.detection import Detection, FrameDetections, load_roboflow_frames
from tennis_ai_coach.events.audio_wall import AudioWallConfig, recover_wall_impacts_from_audio
from tennis_ai_coach.events.contact import ContactConfig, detect_contacts, match_events
from tennis_ai_coach.events.wall_impact import WallImpulseConfig
from tennis_ai_coach.pose import PoseFrame
from tennis_ai_coach.streaming import StreamingSessionAnalyzer
from tennis_ai_coach.tracking.bytetrack_ball import ByteTrackBallConfig, ByteTrackBallFilter


def _shoe_hit(ball: Detection, player: Detection) -> bool:
    left = player.x - 0.55 * player.width
    right = player.x + 0.55 * player.width
    top = player.y + 0.25 * player.height
    bottom = player.y + 0.58 * player.height
    return left <= ball.x <= right and top <= ball.y <= bottom


def _run_segment(
    seg: dict[str, Any],
    dets_by_vid: dict[str, tuple[FrameDetections, ...]],
    crop_paths_by_vid: dict[str, Path | None],
    poses_by_vid: dict[str, dict[int, PoseFrame]],
    audio_onsets: dict[str, Any],
    *,
    conf_thresh: float,
    apply_thresh_indoor: bool,
    use_audio: bool,
) -> dict[str, Any]:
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
    eff_thresh = conf_thresh if (coverage < 0.42 or apply_thresh_indoor) else 0.50
    if coverage < 0.42:
        seg_frames = _filter_conf(raw_low_slice, eff_thresh)
    else:
        bt = ByteTrackBallFilter(
            fps=fps,
            height_px=h,
            config=ByteTrackBallConfig(high_threshold=eff_thresh, low_threshold=0.15),
        )
        seg_frames = tuple(bt.filter_frame(fd) for fd in raw_low_slice)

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

    ball_xy_map: dict[int, tuple[float, float]] = {}
    for f in seg_frames:
        balls = [d for d in f.detections if d.label == "tennis_ball" and d.confidence >= eff_thresh]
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
            recover_wall_impacts_from_audio(
                final_res,
                onset_zscores=full_onset[start:end],
                fps=fps,
                wall=wall,
                wall_distance_m=seg["distance_m"],
                wall_coverage_ratio=coverage,
                ball_xy_map=ball_xy_map,
                config=AudioWallConfig(max_wall_coverage_ratio=0.42),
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

    return {
        "seg_id": seg_id,
        "mc": mc,
        "mw": mw,
        "mp": mp,
        "pred_contacts": pred_contacts,
        "gt_contacts": gt_contacts,
        "pred_walls": pred_walls,
        "gt_walls": gt_walls,
        "pred_pairs": pred_pairs,
        "gt_pairs": gt_pairs,
        "shots": shots,
        "seg_frames": seg_frames,
        "raw_low_slice": raw_low_slice,
    }


def _diagnose_fp_contacts(
    v2_dets: dict[str, tuple[FrameDetections, ...]],
    v3_dets: dict[str, tuple[FrameDetections, ...]],
    v2_crops: dict[str, Path | None],
    v3_crops: dict[str, Path | None],
    poses_by_vid: dict[str, dict[int, PoseFrame]],
    audio_onsets: dict[str, Any],
) -> dict[str, Any]:
    report: dict[str, Any] = {}
    for target_seg in ("youtube_01b", "youtube_04"):
        seg = next(s for s in SEGMENTS if s["id"] == target_seg)
        r2 = _run_segment(seg, v2_dets, v2_crops, poses_by_vid, audio_onsets, conf_thresh=0.50, apply_thresh_indoor=False, use_audio=True)
        r3 = _run_segment(seg, v3_dets, v3_crops, poses_by_vid, audio_onsets, conf_thresh=0.50, apply_thresh_indoor=False, use_audio=True)

        # Find unmatched predicted contacts (FP) in r3
        fp_frames_v3 = list(r3["mc"]["unmatched_predictions"])
        fp_frames_v2 = list(r2["mc"]["unmatched_predictions"])

        # Also inspect raw contact detector debug on seg_frames for v3
        raw_tracks_v3 = []
        for f in r3["seg_frames"]:
            balls = [d for d in f.detections if d.label == "tennis_ball"]
            best = max(balls, key=lambda d: d.confidence, default=None)
            raw_tracks_v3.append({
                "frame_index": f.frame_index,
                "x": best.x if best else None,
                "y": best.y if best else None,
                "observed": best is not None,
                "confidence": best.confidence if best else None,
                "segment_id": 0,
            })
        contact_dbg = detect_contacts(r3["seg_frames"], raw_tracks_v3, ContactConfig(suppression="nms"))
        evt_by_frame = {int(e["frame_index"]): e for e in contact_dbg["events"]}

        fp_details: list[dict[str, Any]] = []
        for cf in fp_frames_v3:
            shot = next((s for s in r3["shots"] if int(s["contact_frame"]) == cf), {})
            evt = evt_by_frame.get(cf, {})
            window_frames: list[dict[str, Any]] = []
            for f_idx in range(max(0, cf - 3), min(len(r3["raw_low_slice"]), cf + 4)):
                fd3 = r3["raw_low_slice"][f_idx]
                fd2 = v2_dets[seg["video_id"]][seg["start"] + f_idx]
                players3 = [d for d in fd3.detections if d.label == "player" and d.confidence >= 0.50]
                rackets3 = [d for d in fd3.detections if d.label == "tennis_racket" and d.confidence >= 0.50]
                balls3 = sorted([d for d in fd3.detections if d.label == "tennis_ball"], key=lambda d: -d.confidence)
                balls2 = sorted([d for d in fd2.detections if d.label == "tennis_ball"], key=lambda d: -d.confidence)
                rackets2 = [d for d in fd2.detections if d.label == "tennis_racket" and d.confidence >= 0.50]

                def _binfo(b: Detection, rackets: list[Detection], players: list[Detection]) -> dict[str, Any]:
                    rdist = min((math.hypot(b.x - r.x, b.y - r.y) for r in rackets), default=None)
                    return {
                        "conf": round(b.confidence, 4),
                        "xy": [round(b.x, 1), round(b.y, 1)],
                        "wh": [round(b.width, 1), round(b.height, 1)],
                        "racket_dist": round(rdist, 1) if rdist is not None else None,
                        "near_shoe": any(_shoe_hit(b, p) for p in players),
                    }

                window_frames.append({
                    "local_frame": f_idx,
                    "global_frame": seg["start"] + f_idx,
                    "v3_balls": [_binfo(b, rackets3, players3) for b in balls3[:4]],
                    "v3_rackets": [[round(r.confidence, 3), round(r.x, 1), round(r.y, 1), round(r.width, 1), round(r.height, 1)] for r in rackets3],
                    "v2_balls": [_binfo(b, rackets2, players3) for b in balls2[:4]],
                    "v2_rackets": [[round(r.confidence, 3), round(r.x, 1), round(r.y, 1), round(r.width, 1), round(r.height, 1)] for r in rackets2],
                })
            fp_details.append({
                "local_frame": cf,
                "global_frame": seg["start"] + cf,
                "in_v2_fp": any(abs(cf - f2) <= 5 for f2 in fp_frames_v2),
                "contact_event": evt,
                "shot_summary": {
                    "stroke_type": shot.get("stroke_type"),
                    "wall_impact_frame": shot.get("wall_impact_frame"),
                    "wall_impact_status": shot.get("wall_impact_status"),
                    "ball_speed_kmh": shot.get("ball_speed_kmh"),
                },
                "window": window_frames,
            })

        report[target_seg] = {
            "v2_contacts_tp_fp_fn": [r2["mc"]["tp"], r2["mc"]["fp"], r2["mc"]["fn"]],
            "v3_contacts_tp_fp_fn": [r3["mc"]["tp"], r3["mc"]["fp"], r3["mc"]["fn"]],
            "v2_pred_contacts": r2["pred_contacts"],
            "v3_pred_contacts": r3["pred_contacts"],
            "gt_contacts": r3["gt_contacts"],
            "v2_fp_frames": fp_frames_v2,
            "v3_fp_frames": fp_frames_v3,
            "fp_details": fp_details,
        }
    return report


def _stress_at_thresh(thresh: float) -> dict[str, dict[str, int]]:
    out: dict[str, dict[str, int]] = {}
    for cid, _ in STRESS_CLIPS:
        frames = load_roboflow_frames(V3_STRESS_DIR / f"{cid}.jsonl")
        # Reuse _stress_metrics logic parameterized by thresh
        from collections import Counter
        grid_hi: Counter[tuple[int, int]] = Counter()
        grid_all: Counter[tuple[int, int]] = Counter()
        for fd in frames:
            balls = [d for d in fd.detections if d.label == "tennis_ball"]
            grid_hi.update({(round(b.x / 30.0), round(b.y / 30.0)) for b in balls if b.confidence >= thresh})
            grid_all.update({(round(b.x / 30.0), round(b.y / 30.0)) for b in balls if b.confidence >= 0.15})
        static_cells = {c for c in set(grid_hi) | set(grid_all) if grid_hi[c] >= 8 or grid_all[c] >= 12}
        m = {"frames": len(frames), "hi_ball_frames": 0, "multi_ball": 0, "shoe_fp": 0, "static_hits": 0}
        for fd in frames:
            balls_hi = [d for d in fd.detections if d.label == "tennis_ball" and d.confidence >= thresh]
            players = [d for d in fd.detections if d.label == "player" and d.confidence >= thresh]
            if balls_hi:
                m["hi_ball_frames"] += 1
            if len(balls_hi) >= 2:
                m["multi_ball"] += 1
            if any(_shoe_hit(b, p) for b in balls_hi for p in players):
                m["shoe_fp"] += 1
            if any((round(b.x / 30.0), round(b.y / 30.0)) in static_cells for b in balls_hi):
                m["static_hits"] += 1
        out[cid] = m
    return out


def main() -> None:
    video_ids = sorted(VIDEO_SOURCES.keys())
    v2_dets = {vid: load_roboflow_frames(V2_DET_DIR / f"{vid}.jsonl") for vid in video_ids}
    v3_dets = {vid: load_roboflow_frames(V3_DET_DIR / f"{vid}.jsonl") for vid in video_ids}
    v2_crops = {vid: VIDEO_SOURCES[vid].get("crop_cache_new") for vid in video_ids}
    v3_crops = {vid: (V3_CROP_DIR / f"{vid}.json" if vid.startswith("youtube_") else None) for vid in video_ids}
    poses_by_vid = {vid: _load_or_compute_poses(vid) for vid in video_ids}
    audio_onsets = _precompute_audio_onsets()

    diag = _diagnose_fp_contacts(v2_dets, v3_dets, v2_crops, v3_crops, poses_by_vid, audio_onsets)

    print("=== OPTION 2A: ROOT-CAUSE DIAGNOSIS OF v3 FP CONTACTS ===")
    for seg_id, info in diag.items():
        print(f"\n[{seg_id}] v2 C={info['v2_contacts_tp_fp_fn']} | v3 C={info['v3_contacts_tp_fp_fn']}")
        print(f"  GT contacts: {info['gt_contacts']}")
        print(f"  v2 pred:     {info['v2_pred_contacts']} (FP: {info['v2_fp_frames']})")
        print(f"  v3 pred:     {info['v3_pred_contacts']} (FP: {info['v3_fp_frames']})")
        for fp in info["fp_details"]:
            evt = fp["contact_event"]
            print(
                f"  -> FP local={fp['local_frame']} (global={fp['global_frame']}) "
                f"in_v2_fp={fp['in_v2_fp']} evt={evt} shot={fp['shot_summary']}"
            )
            for wf in fp["window"]:
                if wf["local_frame"] == fp["local_frame"] or any(b["conf"] >= 0.45 for b in wf["v3_balls"]):
                    print(
                        f"     f={wf['local_frame']:3d}: v3_balls={wf['v3_balls'][:2]} | "
                        f"v2_balls={wf['v2_balls'][:2]} | v3_rackets={wf['v3_rackets']}"
                    )

    # Threshold sweep
    thresholds = [0.50, 0.52, 0.55, 0.58, 0.60, 0.65]
    sweep_results: dict[str, Any] = {}
    groups = ("indoor_all_7", "session07_holdout", "youtube_all_4", "youtube_04_test", "all_11")

    for mode_label, apply_indoor in (("yt_only", False), ("global", True)):
        sweep_results[mode_label] = {}
        for th in thresholds:
            agg: dict[str, dict[str, list[int]]] = {g: {"c": [0, 0, 0], "w": [0, 0, 0], "p": [0, 0, 0]} for g in groups}
            yt01b_c = None
            yt04_c = None
            for seg in SEGMENTS:
                res = _run_segment(
                    seg, v3_dets, v3_crops, poses_by_vid, audio_onsets,
                    conf_thresh=th, apply_thresh_indoor=apply_indoor, use_audio=True,
                )
                if seg["id"] == "youtube_01b":
                    yt01b_c = [res["mc"]["tp"], res["mc"]["fp"], res["mc"]["fn"]]
                elif seg["id"] == "youtube_04":
                    yt04_c = [res["mc"]["tp"], res["mc"]["fp"], res["mc"]["fn"]]
                tgs = ["all_11"]
                if seg["domain"] == "indoor":
                    tgs.append("indoor_all_7")
                    if seg["id"] == "session07":
                        tgs.append("session07_holdout")
                else:
                    tgs.append("youtube_all_4")
                    if seg["id"] == "youtube_04":
                        tgs.append("youtube_04_test")
                for g in tgs:
                    for key, m in (("c", res["mc"]), ("w", res["mw"]), ("p", res["mp"])):
                        agg[g][key][0] += m["tp"]
                        agg[g][key][1] += m["fp"]
                        agg[g][key][2] += m["fn"]
            sweep_results[mode_label][f"{th:.2f}"] = {
                "groups": {
                    g: {"contacts": _prf(*agg[g]["c"]), "walls": _prf(*agg[g]["w"]), "pairs": _prf(*agg[g]["p"])}
                    for g in groups
                },
                "youtube_01b_contacts": yt01b_c,
                "youtube_04_contacts": yt04_c,
            }

    stress_sweep = {f"{th:.2f}": _stress_at_thresh(th) for th in thresholds}

    print("\n=== OPTION 2B: v3 THRESHOLD SWEEP (Full + Audio, tol=5) ===")
    for mode_label in ("yt_only", "global"):
        print(f"\n-- Mode: {mode_label} --")
        for th_str, entry in sweep_results[mode_label].items():
            g = entry["groups"]
            yt4 = g["youtube_all_4"]
            ind = g["indoor_all_7"]
            s07 = g["session07_holdout"]
            a11 = g["all_11"]
            print(
                f"  conf>={th_str} | yt01b_C={entry['youtube_01b_contacts']} yt04_C={entry['youtube_04_contacts']} | "
                f"yt4 C:{yt4['contacts']['f1']*100:5.1f}% W:{yt4['walls']['f1']*100:5.1f}% P:{yt4['pairs']['f1']*100:5.1f}% | "
                f"ind7 P:{ind['pairs']['f1']*100:5.1f}% | s07 P:{s07['pairs']['f1']*100:5.1f}% | "
                f"all11 C:{a11['contacts']['f1']*100:5.1f}% W:{a11['walls']['f1']*100:5.1f}% P:{a11['pairs']['f1']*100:5.1f}%"
            )

    print("\n-- Stress Clips by Threshold --")
    for th_str, st in stress_sweep.items():
        summary = " | ".join(
            f"{cid}: hi={m['hi_ball_frames']} multi={m['multi_ball']} shoe={m['shoe_fp']} stat={m['static_hits']}"
            for cid, m in st.items()
        )
        print(f"  conf>={th_str} | {summary}")

    out_path = OUT_DIR / "fp_diagnosis_and_sweep.json"
    out_path.write_text(
        json.dumps({"diagnosis": diag, "sweep": sweep_results, "stress_sweep": stress_sweep}, indent=2),
        encoding="utf-8",
    )
    print(f"\nSaved Option 2 results to: {out_path}")


if __name__ == "__main__":
    main()
