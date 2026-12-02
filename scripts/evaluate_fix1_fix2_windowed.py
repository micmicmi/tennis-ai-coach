"""Evaluate Fix #1 (FPS/res-normalized 2D wall impulse) + Fix #2 (windowed Wall-Crop after contact)."""
from __future__ import annotations

import argparse
import hashlib
import json
import math
import os
import statistics
import sys
from dataclasses import replace
from pathlib import Path

os.environ.setdefault("HF_HUB_OFFLINE", "1")
os.environ.setdefault("DO_NOT_TRACK", "1")

ROOT = Path(__file__).resolve().parents[1]
WEIGHTS = ROOT / "outputs/exact_original_hard_frames_v2_train_20261130/checkpoint_best_total.pth"
EXPECTED_WEIGHTS_SHA256 = "2fed23ddff4db64403989c41e98253287b2bf83b99cef913a6484e3defd39336"
FULL_DET_DIR = ROOT / "outputs/stage4_v2_eval_20261130/detections"
OUT_DIR = ROOT / "outputs/fix1_fix2_windowed_20261201"
CROP_CACHE_DIR = OUT_DIR / "crop_windows"
STAGE_OUT = ROOT / "reports/process/stages/25-exact-original-retrain/fix1-fix2-windowed.json"


def sha256(path: Path) -> str:
    with path.open("rb") as stream:
        return hashlib.file_digest(stream, "sha256").hexdigest()


def wall_crop_box(points: list[list[float]], width: int, height: int) -> tuple[int, int, int, int]:
    """Return square crop (x1, y1, x2, y2) of size min(w, h) centered on calibrated wall."""
    xs = [p[0] for p in points]
    ys = [p[1] for p in points]
    side = min(width, height)
    cx = int((min(xs) + max(xs)) / 2)
    cy = int((min(ys) + max(ys)) / 2)
    x1 = max(0, min(width - side, cx - side // 2))
    y1 = max(0, min(height - side, cy - side // 2))
    return x1, y1, x1 + side, y1 + side


def prepare_window_requests() -> dict[str, dict]:
    """Identify missing-wall-ROI frames inside post-contact flight windows for each clip."""
    sys.path.insert(0, str(ROOT / "scripts"))
    sys.path.insert(0, str(ROOT / "src"))
    from evaluate_youtube_kalman_recovery import YT01_03_SEGMENTS, YT04_SPEC, build_tracks
    from tennis_ai_coach.analytics import PairingConfig, flight_window_frames
    from tennis_ai_coach.calibration import WallHomography
    from tennis_ai_coach.detection import load_roboflow_frames
    from tennis_ai_coach.events.contact import ContactConfig, detect_contacts

    clips = {
        "youtube_01": {
            "video": ROOT / "outputs/continuity_review_20261127/video_01_without_frames_543_545.mp4",
            "segments": [
                ("01a", ROOT / YT01_03_SEGMENTS["01a"][2], ROOT / YT01_03_SEGMENTS["01a"][3], 0, 543, 5.5),
                ("01b", ROOT / YT01_03_SEGMENTS["01b"][2], ROOT / YT01_03_SEGMENTS["01b"][3], 543, 1032, 5.5),
            ],
        },
        "youtube_02": {
            "video": ROOT / "data/processed/youtube_wall_20s_/video_02_train_blue.mp4",
            "segments": [("02", ROOT / YT01_03_SEGMENTS["02"][2], ROOT / YT01_03_SEGMENTS["02"][3], 0, 597, 3.7)],
        },
        "youtube_03": {
            "video": ROOT / "data/processed/youtube_wall_20s_/video_03_validation_indoor.mp4",
            "segments": [("03", ROOT / YT01_03_SEGMENTS["03"][2], ROOT / YT01_03_SEGMENTS["03"][3], 0, 287, 4.5)],
        },
        "youtube_04": {
            "video": ROOT / "data/incoming/youtube_04.mp4",
            "segments": [("04", ROOT / YT04_SPEC[1], ROOT / YT04_SPEC[2], 0, 381, 4.5)],
        },
        "youtube_06": {
            "video": ROOT / "data/incoming/youtube_20261129_new/youtube_06_1024p.mp4",
            "segments": [("06", None, None, 0, 412, 4.0)],
        },
    }
    for name in ("session01", "session02", "session03"):
        labels = json.loads((ROOT / "data/annotations" / f"{name}.annotations.v2.json").read_text(encoding="utf-8"))
        cal = json.loads((ROOT / "data/calibration" / f"{name}.wall.v1.json").read_text(encoding="utf-8"))
        clips[name] = {
            "video": ROOT / f"data/raw/{name}.mp4",
            "segments": [(name, ROOT / f"data/annotations/{name}.annotations.v2.json", ROOT / f"data/calibration/{name}.wall.v1.json", 0, labels["total_frames"], cal["player_wall_distance_m"])],
        }

    protocol06 = json.loads((ROOT / "data/incoming/youtube_20261129_new/diagnostic_protocol.json").read_text(encoding="utf-8"))["inputs"]["T1U_highres"]
    requests: dict[str, dict] = {}
    for clip_name, spec in clips.items():
        full_frames_all = load_roboflow_frames(FULL_DET_DIR / f"{clip_name}.jsonl")
        target_frames: set[int] = set()
        crop_boxes: dict[int, tuple[int, int, int, int]] = {}
        total_frames = len(full_frames_all)
        for seg_id, ann_path, cal_path, start, end, _dist in spec["segments"]:
            if cal_path is not None:
                cal = json.loads(cal_path.read_text(encoding="utf-8"))
                wall = WallHomography.from_payload(cal)
                pts = cal["points"]
                w, h = cal["frame_width"], cal["frame_height"]
                fps = float(json.loads(ann_path.read_text(encoding="utf-8"))["fps"])
            else:
                w, h = protocol06["frame_width"], protocol06["frame_height"]
                pts = protocol06["wall_points_approximate"]
                wall = WallHomography(pts, (w, h))
                fps = 30.0
            cbox = wall_crop_box(pts, w, h)
            seg_frames = tuple(
                replace(f, frame_index=i, frame_width=w, frame_height=h)
                for i, f in enumerate(full_frames_all[start:end])
            )
            tracks = build_tracks(seg_frames)["raw"]
            contacts = [int(e["frame_index"]) for e in detect_contacts(seg_frames, tracks, ContactConfig())["events"]]
            lower, upper = flight_window_frames(fps, PairingConfig())
            for ci, c_frame in enumerate(contacts):
                next_c = contacts[ci + 1] if ci + 1 < len(contacts) else end - start
                win_start = max(0, c_frame + lower - 2)
                win_end = min(end - start - 1, c_frame + upper + 2, next_c - 1)
                for local_f in range(win_start, win_end + 1):
                    # Only request crop if full-frame has no >=0.50 ball inside wall ROI
                    has_wall_ball = any(
                        d.label == "tennis_ball"
                        and d.confidence >= 0.50
                        and 0.0 <= wall.image_to_wall((d.x, d.y))[0] <= 1.0
                        and 0.0 <= wall.image_to_wall((d.x, d.y))[1] <= 0.85
                        and min(d.width, d.height) <= 45.0 * (h / 1920.0)
                        for d in seg_frames[local_f].detections
                    )
                    if not has_wall_ball:
                        g_idx = start + local_f
                        target_frames.add(g_idx)
                        crop_boxes[g_idx] = cbox
        requests[clip_name] = {
            "video": spec["video"].relative_to(ROOT).as_posix(),
            "total_frames": total_frames,
            "requested_frames": sorted(target_frames),
            "crop_boxes": {str(k): list(v) for k, v in crop_boxes.items()},
        }
    OUT_DIR.mkdir(parents=True, exist_ok=True)
    req_path = OUT_DIR / "window_requests.json"
    req_path.write_text(json.dumps(requests, indent=2) + "\n", encoding="utf-8")
    return requests


def infer_crop_windows() -> None:
    """Run v2 RF-DETR inference ONLY on the requested post-contact window frames."""
    import cv2
    import torch
    from rfdetr import RFDETRSmall

    if sha256(WEIGHTS) != EXPECTED_WEIGHTS_SHA256:
        raise ValueError("v2 checkpoint hash mismatch")
    requests = json.loads((OUT_DIR / "window_requests.json").read_text(encoding="utf-8"))
    CROP_CACHE_DIR.mkdir(parents=True, exist_ok=True)

    predictor = None
    labels = {1: "player", 2: "tennis_ball", 3: "tennis_racket"}

    for clip_name, req in requests.items():
        cache_path = CROP_CACHE_DIR / f"{clip_name}.json"
        if cache_path.is_file():
            continue
        wanted = set(req["requested_frames"])
        crop_boxes = {int(k): tuple(v) for k, v in req["crop_boxes"].items()}
        out_preds: dict[str, list[dict]] = {}
        if wanted:
            if predictor is None:
                if not torch.cuda.is_available():
                    raise RuntimeError("CUDA unavailable")
                model = RFDETRSmall(pretrain_weights=str(WEIGHTS), num_classes=3, device="cuda")
                predictor = model.inference(compile=False)
            cap = cv2.VideoCapture(str(ROOT / req["video"]))
            idx = 0
            while True:
                ok, bgr = cap.read()
                if not ok:
                    break
                if idx in wanted:
                    x1c, y1c, x2c, y2c = crop_boxes[idx]
                    crop_rgb = cv2.cvtColor(bgr[y1c:y2c, x1c:x2c], cv2.COLOR_BGR2RGB)
                    dets = predictor.predict(crop_rgb, threshold=0.25)
                    preds = []
                    for xyxy, conf, cid in zip(dets.xyxy, dets.confidence, dets.class_id):
                        cid = int(cid)
                        if cid != 2:  # Only need tennis_ball from wall crop
                            continue
                        bx1, by1, bx2, by2 = [float(v) for v in xyxy]
                        fx1, fy1, fx2, fy2 = bx1 + x1c, by1 + y1c, bx2 + x1c, by2 + y1c
                        preds.append({
                            "class": labels[cid],
                            "confidence": float(conf),
                            "x": (fx1 + fx2) / 2.0,
                            "y": (fy1 + fy2) / 2.0,
                            "width": fx2 - fx1,
                            "height": fy2 - fy1,
                        })
                    out_preds[str(idx)] = preds
                idx += 1
            cap.release()
        cache_path.write_text(json.dumps({"frames": out_preds}, indent=2) + "\n", encoding="utf-8")
        print(f"Cropped {len(wanted)}/{req['total_frames']} frames for {clip_name}", flush=True)


def run_evaluation() -> None:
    """Evaluate baseline vs Fix #1 vs Fix #1 + Windowed Fix #2 across all dev clips."""
    sys.path.insert(0, str(ROOT / "scripts"))
    sys.path.insert(0, str(ROOT / "src"))
    from evaluate_youtube_kalman_recovery import YT01_03_SEGMENTS, YT04_SPEC, build_tracks
    from experiment_wall_shortflight import reference_pairs
    from tennis_ai_coach.analytics import PairingConfig, flight_window_frames, match_pairs, pair_contacts_and_impacts
    from tennis_ai_coach.calibration import WallHomography
    from tennis_ai_coach.detection import Detection, FrameDetections, load_roboflow_frames
    from tennis_ai_coach.events.contact import ContactConfig, detect_contacts, match_events
    from tennis_ai_coach.events.wall_impact import (
        WallImpulseConfig,
        _collect_observed_points,
        _neighbor_offsets,
        _pick_neighbor,
        detect_wall_impulses,
    )

    requests = json.loads((OUT_DIR / "window_requests.json").read_text(encoding="utf-8"))

    def detect_impulses_fix1(frames, tracks, wall: WallHomography, *, fps: float, height: int):
        cfg = WallImpulseConfig()
        points, _ = _collect_observed_points(frames, tracks, cfg.minimum_confidence)
        offsets = _neighbor_offsets(cfg.window_frames)
        scale = (fps / 30.0) * (1920.0 / height)
        res_scale = 1920.0 / height

        impulses = {}
        for index, point in points.items():
            seg = point["segment_id"]
            before = _pick_neighbor(points, index, seg, offsets, -1)
            after = _pick_neighbor(points, index, seg, offsets, 1)
            if before is None or after is None:
                continue
            dt1, dt2 = index - before, after - index
            vx1 = (point["x"] - points[before]["x"]) / dt1
            vy1 = (point["y"] - points[before]["y"]) / dt1
            vx2 = (points[after]["x"] - point["x"]) / dt2
            vy2 = (points[after]["y"] - point["y"]) / dt2
            dvx_n, dvy_n = (vx2 - vx1) * scale, (vy2 - vy1) * scale
            d2d_n = math.hypot(dvx_n, dvy_n)
            s1_n = math.hypot(vx1, vy1) * scale
            s2_n = math.hypot(vx2, vy2) * scale
            cos = (vx1 * vx2 + vy1 * vy2) / (math.hypot(vx1, vy1) * math.hypot(vx2, vy2)) if s1_n > 1e-6 and s2_n > 1e-6 else 0.0
            local_sides = [points[j]["box_min_side_px"] for j in range(index - 2, index + 3) if j in points and points[j]["segment_id"] == seg]
            u, v = wall.image_to_wall((point["x"], point["y"]))
            impulses[index] = {
                "frame_index": index,
                "x": point["x"],
                "y": point["y"],
                "wall_uv": [float(u), float(v)],
                "dvy_n": dvy_n,
                "d2d_n": d2d_n,
                "cos": cos,
                "speed_in_n": s1_n,
                "speed_out_n": s2_n,
                "median_min_side_px": float(statistics.median(local_sides)),
                "confidence": point["confidence"],
                "segment_id": seg,
            }

        def guard(item):
            if item["median_min_side_px"] * res_scale > cfg.max_median_min_side_px:
                return "large_near_camera_ball"
            if (item["speed_out_n"] >= 8.0 and item["speed_out_n"] > cfg.max_outgoing_speed_ratio * max(item["speed_in_n"], 1e-6)) or item["speed_out_n"] >= cfg.max_outgoing_speed_px:
                return "racket_acceleration"
            u, v = item["wall_uv"]
            if not (cfg.min_u <= u <= cfg.max_u):
                return "outside_horizontal"
            if v < cfg.min_v:
                return "above_wall"
            if v > cfg.max_v:
                return "floor_or_low_seam"
            return None

        events, floors = [], []
        for index, item in sorted(impulses.items()):
            if item["dvy_n"] > cfg.min_vertical_impulse_px:
                continue
            if not all(impulses[j]["dvy_n"] >= item["dvy_n"] for j in range(index - 5, index + 6) if j != index and j in impulses):
                continue
            rej = guard(item)
            if rej is not None:
                if rej == "floor_or_low_seam":
                    floors.append(item)
                continue
            prev = impulses.get(index - 1)
            chosen = item
            if (
                prev is not None
                and prev["segment_id"] == item["segment_id"]
                and prev["dvy_n"] <= cfg.min_vertical_impulse_px
                and prev["dvy_n"] <= 0.60 * item["dvy_n"]
                and points[index - 1]["box_min_side_px"] <= points[index]["box_min_side_px"]
                and guard(prev) is None
                and not (events and events[-1]["frame_index"] >= index - 1)
            ):
                chosen = prev
            events.append(chosen)

        p1_frames = {e["frame_index"] for e in events}
        for index, item in sorted(impulses.items()):
            if item["dvy_n"] <= cfg.min_vertical_impulse_px:
                continue
            if not (item["d2d_n"] >= 5.0 and item["cos"] <= 0.65):
                continue
            if any(abs(index - f) <= 5 for f in p1_frames):
                continue
            if not all(impulses[j]["d2d_n"] <= item["d2d_n"] for j in range(index - 5, index + 6) if j != index and j in impulses):
                continue
            if any(abs(index - e["frame_index"]) <= 5 for e in events):
                continue
            if guard(item) is None:
                events.append(item)
        events.sort(key=lambda e: e["frame_index"])
        return events, floors

    def build_windowed_roi_frames(full_frames, crop_frames_dict, start: int, contacts: list[int], wall: WallHomography, fps: float, height: int, crop_conf: float):
        lower, upper = flight_window_frames(fps, PairingConfig())
        in_strict_window = set()
        in_padded_window = set()
        for ci, c_frame in enumerate(contacts):
            next_c = contacts[ci + 1] if ci + 1 < len(contacts) else len(full_frames)
            w_lo = max(0, c_frame + lower)
            w_hi = min(len(full_frames) - 1, c_frame + upper, next_c - 1)
            for f in range(w_lo, w_hi + 1):
                in_strict_window.add(f)
            for f in range(max(0, w_lo - 2), min(len(full_frames) - 1, w_hi + 2) + 1):
                in_padded_window.add(f)

        out = []
        for idx, ff in enumerate(full_frames):
            if idx not in in_padded_window:
                out.append(ff)
                continue
            full_in_wall = [
                d for d in ff.detections
                if d.label == "tennis_ball" and d.confidence >= 0.50
                and 0.0 <= wall.image_to_wall((d.x, d.y))[0] <= 1.0
                and 0.0 <= wall.image_to_wall((d.x, d.y))[1] <= 0.85
                and min(d.width, d.height) <= 45.0 * (height / 1920.0)
            ]
            if full_in_wall:
                out.append(replace(ff, detections=(max(full_in_wall, key=lambda d: d.confidence),)))
                continue
            crop_preds = crop_frames_dict.get(str(start + idx), [])
            crop_in_wall = [
                Detection("tennis_ball", 0.55, p["x"], p["y"], p["width"], p["height"])
                for p in crop_preds
                if p["confidence"] >= crop_conf
                and 0.0 <= wall.image_to_wall((p["x"], p["y"]))[0] <= 1.0
                and 0.0 <= wall.image_to_wall((p["x"], p["y"]))[1] <= 0.85
                and min(p["width"], p["height"]) <= 45.0 * (height / 1920.0)
            ]
            if crop_in_wall:
                # Pick highest confidence raw crop detection
                best_raw = max(
                    [p for p in crop_preds if p["confidence"] >= crop_conf and 0.0 <= wall.image_to_wall((p["x"], p["y"]))[0] <= 1.0 and 0.0 <= wall.image_to_wall((p["x"], p["y"]))[1] <= 0.85 and min(p["width"], p["height"]) <= 45.0 * (height / 1920.0)],
                    key=lambda p: p["confidence"],
                )
                out.append(replace(ff, detections=(Detection("tennis_ball", 0.55, best_raw["x"], best_raw["y"], best_raw["width"], best_raw["height"]),)))
            else:
                out.append(replace(ff, detections=tuple(d for d in ff.detections if d.label != "tennis_ball")))
        return tuple(out), in_strict_window

    groups = {
        "youtube_01_03": [
            (seg_id, f"youtube_{vid_num}", ROOT / ann_rel, ROOT / wall_rel, start, end, dist)
            for seg_id, (vid_num, _, ann_rel, wall_rel, start, end, dist) in YT01_03_SEGMENTS.items()
        ],
        "youtube_04": [("04", "youtube_04", ROOT / YT04_SPEC[1], ROOT / YT04_SPEC[2], 0, 381, YT04_SPEC[3])],
        "sessions_01_03": [
            (
                name,
                name,
                ROOT / f"data/annotations/{name}.annotations.v2.json",
                ROOT / f"data/calibration/{name}.wall.v1.json",
                0,
                json.loads((ROOT / f"data/annotations/{name}.annotations.v2.json").read_text(encoding="utf-8"))["total_frames"],
                json.loads((ROOT / f"data/calibration/{name}.wall.v1.json").read_text(encoding="utf-8"))["player_wall_distance_m"],
            )
            for name in ("session01", "session02", "session03")
        ],
    }

    summary = {"checkpoint_sha256": EXPECTED_WEIGHTS_SHA256, "crop_stats": {}, "groups": {}}
    for clip_name, req in requests.items():
        summary["crop_stats"][clip_name] = {
            "cropped_frames": len(req["requested_frames"]),
            "total_frames": req["total_frames"],
            "ratio": round(len(req["requested_frames"]) / req["total_frames"], 4),
        }

    for gname, specs in groups.items():
        g_res = {}
        for mode_label in ("prod_baseline", "fix1_only", "fix1+crop_window(0.30)", "fix1+crop_window(0.25)"):
            c_tot, w_tot, p_tot = [0, 0, 0], [0, 0, 0], [0, 0, 0]
            seg_details = {}
            for seg_id, clip_name, ann_path, wall_path, start, end, dist in specs:
                labels = json.loads(ann_path.read_text(encoding="utf-8"))
                cal = json.loads(wall_path.read_text(encoding="utf-8"))
                wall = WallHomography.from_payload(cal)
                fps = float(labels["fps"])
                w, h = cal["frame_width"], cal["frame_height"]
                full_frames = tuple(
                    replace(f, frame_index=i, frame_width=w, frame_height=h)
                    for i, f in enumerate(load_roboflow_frames(FULL_DET_DIR / f"{clip_name}.jsonl")[start:end])
                )
                full_tracks = build_tracks(full_frames)["raw"]
                contacts = detect_contacts(full_frames, full_tracks, ContactConfig())["events"]
                c_frames = [int(e["frame_index"]) for e in contacts]

                if mode_label == "prod_baseline":
                    res = detect_wall_impulses(full_frames, full_tracks, wall, WallImpulseConfig())
                    walls, floors = res["events"], res["floor_rejections"]
                elif mode_label == "fix1_only":
                    walls, floors = detect_impulses_fix1(full_frames, full_tracks, wall, fps=fps, height=h)
                else:
                    conf_thr = 0.30 if "0.30" in mode_label else 0.25
                    crop_dict = json.loads((CROP_CACHE_DIR / f"{clip_name}.json").read_text(encoding="utf-8"))["frames"]
                    win_frames, strict_win = build_windowed_roi_frames(full_frames, crop_dict, start, c_frames, wall, fps, h, conf_thr)
                    win_tracks = build_tracks(win_frames)["raw"]
                    # Keep full-frame fix1 walls + any additional wall events strictly inside post-contact window
                    w_full, f_full = detect_impulses_fix1(full_frames, full_tracks, wall, fps=fps, height=h)
                    w_crop, f_crop = detect_impulses_fix1(win_frames, win_tracks, wall, fps=fps, height=h)
                    # Only accept crop-sourced events if strictly inside post-contact window and not within +-5 of full-frame event
                    full_w_idx = {e["frame_index"] for e in w_full}
                    walls = list(w_full) + [
                        e for e in w_crop
                        if e["frame_index"] in strict_win and not any(abs(e["frame_index"] - fw) <= 5 for fw in full_w_idx)
                    ]
                    walls.sort(key=lambda e: e["frame_index"])
                    floors = f_full

                paired = pair_contacts_and_impacts(
                    contact_events=contacts, wall_events=walls, floor_events=floors,
                    fps=fps, wall=wall, wall_distance_m=dist, config=PairingConfig()
                )
                gt_c = [e["frame"] - start for e in labels["events"] if start <= e["frame"] < end and e["event_type"] == "contact" and e["certainty"] == "certain"]
                gt_w = [e["frame"] - start for e in labels["events"] if start <= e["frame"] < end and e["event_type"] == "wall_impact" and e["certainty"] == "certain"]
                gt_p = [(c - start, w_f - start) for c, w_f in reference_pairs(labels, 0) if start <= c < end and start <= w_f < end]
                mc = match_events(c_frames, gt_c, 3)
                mw = match_events([e["frame_index"] for e in walls], gt_w, 3)
                mp = match_pairs([(p["contact_frame"], p["wall_frame"]) for p in paired["pairs"]], gt_p, contact_tolerance=3, wall_tolerance=3)
                for acc, m in ((c_tot, mc), (w_tot, mw), (p_tot, mp)):
                    acc[0] += m["tp"]; acc[1] += m["fp"]; acc[2] += m["fn"]
                seg_details[seg_id] = {
                    "walls": [mw["tp"], mw["fp"], mw["fn"]],
                    "pairs": [mp["tp"], mp["fp"], mp["fn"]],
                }
            g_res[mode_label] = {
                "contacts": c_tot,
                "walls": w_tot,
                "pairs": p_tot,
                "segments": seg_details,
            }
        summary["groups"][gname] = g_res

    # YouTube 06 unlabeled safety check
    protocol06 = json.loads((ROOT / "data/incoming/youtube_20261129_new/diagnostic_protocol.json").read_text(encoding="utf-8"))["inputs"]["T1U_highres"]
    wall06 = WallHomography(protocol06["wall_points_approximate"], (protocol06["frame_width"], protocol06["frame_height"]))
    frames06 = tuple(replace(f, frame_index=i, frame_width=protocol06["frame_width"], frame_height=protocol06["frame_height"]) for i, f in enumerate(load_roboflow_frames(FULL_DET_DIR / "youtube_06.jsonl")))
    tracks06 = build_tracks(frames06)["raw"]
    contacts06 = detect_contacts(frames06, tracks06, ContactConfig())["events"]
    c06 = [int(e["frame_index"]) for e in contacts06]
    crop06 = json.loads((CROP_CACHE_DIR / "youtube_06.json").read_text(encoding="utf-8"))["frames"]
    win06, strict06 = build_windowed_roi_frames(frames06, crop06, 0, c06, wall06, 30.0, protocol06["frame_height"], 0.25)
    w06_full, _ = detect_impulses_fix1(frames06, tracks06, wall06, fps=30.0, height=protocol06["frame_height"])
    w06_crop, _ = detect_impulses_fix1(win06, build_tracks(win06)["raw"], wall06, fps=30.0, height=protocol06["frame_height"])
    full06_idx = {e["frame_index"] for e in w06_full}
    w06_comb = list(w06_full) + [e for e in w06_crop if e["frame_index"] in strict06 and not any(abs(e["frame_index"] - fw) <= 5 for fw in full06_idx)]
    p06 = pair_contacts_and_impacts(contact_events=contacts06, wall_events=w06_comb, floor_events=[], fps=30.0, wall=wall06, wall_distance_m=4.0, config=PairingConfig())
    summary["youtube_06_unlabeled"] = {
        "contacts": len(c06),
        "walls_fix1": [e["frame_index"] for e in w06_full],
        "walls_fix1_crop25": sorted(e["frame_index"] for e in w06_comb),
        "pairs_fix1_crop25": [[p["contact_frame"], p["wall_frame"]] for p in p06["pairs"]],
    }

    out_path = OUT_DIR / "results.json"
    out_path.write_text(json.dumps(summary, indent=2) + "\n", encoding="utf-8")
    STAGE_OUT.parent.mkdir(parents=True, exist_ok=True)
    STAGE_OUT.write_text(json.dumps(summary, indent=2) + "\n", encoding="utf-8")
    print(json.dumps(summary, indent=2))


def main() -> None:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--prepare", action="store_true")
    parser.add_argument("--infer-crops", action="store_true")
    parser.add_argument("--eval", action="store_true")
    args = parser.parse_args()
    if args.prepare:
        prepare_window_requests()
    if args.infer_crops:
        infer_crop_windows()
    if args.eval:
        run_evaluation()


if __name__ == "__main__":
    main()

