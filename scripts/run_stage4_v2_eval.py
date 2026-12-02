"""Run Stage 4 controlled evaluation on the v2 hard-frames retrained RF-DETR model."""
from __future__ import annotations

import argparse
import hashlib
import json
import os
import sys
from pathlib import Path

os.environ.setdefault("HF_HUB_OFFLINE", "1")
os.environ.setdefault("DO_NOT_TRACK", "1")

ROOT = Path(__file__).resolve().parents[1]

WEIGHTS = ROOT / "outputs/exact_original_hard_frames_v2_train_20261130/checkpoint_best_total.pth"
EXPECTED_WEIGHTS_SHA256 = "2fed23ddff4db64403989c41e98253287b2bf83b99cef913a6484e3defd39336"
LABELS = {1: "player", 2: "tennis_ball", 3: "tennis_racket"}
CONFIDENCE = 0.50

OUT_DIR = ROOT / "outputs/stage4_v2_eval_20261130"
DET_DIR = OUT_DIR / "detections"
STAGE_REPORT = ROOT / "reports/process/stages/25-exact-original-retrain/stage4-v2-eval.json"

VIDEOS = {
    "session01": ROOT / "data/raw/session01.mp4",
    "session02": ROOT / "data/raw/session02.mp4",
    "session03": ROOT / "data/raw/session03.mp4",
    "youtube_01": ROOT / "outputs/continuity_review_20261127/video_01_without_frames_543_545.mp4",
    "youtube_02": ROOT / "data/processed/youtube_wall_20s_/video_02_train_blue.mp4",
    "youtube_03": ROOT / "data/processed/youtube_wall_20s_/video_03_validation_indoor.mp4",
    "youtube_04": ROOT / "data/incoming/youtube_04.mp4",
    "youtube_06": ROOT / "data/incoming/youtube_20261129_new/youtube_06_1024p.mp4",
}


def sha256(path: Path) -> str:
    with path.open("rb") as stream:
        return hashlib.file_digest(stream, "sha256").hexdigest()


def run_inference_all() -> dict[str, dict]:
    """Run 1-based RF-DETR inference on all Stage 4 videos (skipping cached JSONLs)."""
    import cv2
    import torch

    DET_DIR.mkdir(parents=True, exist_ok=True)
    if sha256(WEIGHTS) != EXPECTED_WEIGHTS_SHA256:
        raise ValueError("v2 checkpoint SHA256 mismatch")

    missing = [name for name in VIDEOS if not (DET_DIR / f"{name}.jsonl").is_file()]
    predictor = None
    if missing:
        from rfdetr import RFDETRSmall

        if not torch.cuda.is_available():
            raise RuntimeError("CUDA unavailable")
        model = RFDETRSmall(pretrain_weights=str(WEIGHTS), num_classes=3, device="cuda")
        predictor = model.inference(compile=False)

    meta: dict[str, dict] = {}
    for name, video_path in VIDEOS.items():
        if not video_path.is_file():
            raise FileNotFoundError(f"Missing video: {video_path}")
        out_jsonl = DET_DIR / f"{name}.jsonl"
        cap = cv2.VideoCapture(str(video_path))
        if not cap.isOpened():
            raise RuntimeError(f"Cannot open {video_path}")
        fps = float(cap.get(cv2.CAP_PROP_FPS))
        width = int(cap.get(cv2.CAP_PROP_FRAME_WIDTH))
        height = int(cap.get(cv2.CAP_PROP_FRAME_HEIGHT))
        total_frames = int(cap.get(cv2.CAP_PROP_FRAME_COUNT))

        if not out_jsonl.is_file():
            print(f"Inferring {name} ({total_frames} frames)...", flush=True)
            with out_jsonl.open("w", encoding="utf-8") as stream:
                frame_idx = 0
                while True:
                    ok, bgr = cap.read()
                    if not ok:
                        break
                    rgb = cv2.cvtColor(bgr, cv2.COLOR_BGR2RGB)
                    dets = predictor.predict(rgb, threshold=CONFIDENCE)
                    preds = []
                    for xyxy, conf, cls_id in zip(dets.xyxy, dets.confidence, dets.class_id):
                        cid = int(cls_id)
                        if cid not in LABELS:
                            continue
                        x1, y1, x2, y2 = [float(v) for v in xyxy]
                        preds.append(
                            {
                                "class": LABELS[cid],
                                "class_id": cid,
                                "confidence": float(conf),
                                "x": (x1 + x2) / 2.0,
                                "y": (y1 + y2) / 2.0,
                                "width": x2 - x1,
                                "height": y2 - y1,
                            }
                        )
                    stream.write(
                        json.dumps(
                            {
                                "frame_index": frame_idx,
                                "time": round(frame_idx / fps, 6),
                                "predictions": {
                                    "image": {"width": width, "height": height},
                                    "predictions": preds,
                                },
                            }
                        )
                        + "\n"
                    )
                    frame_idx += 1
        cap.release()
        meta[name] = {
            "video": video_path.relative_to(ROOT).as_posix(),
            "video_sha256": sha256(video_path),
            "detections": out_jsonl.relative_to(ROOT).as_posix(),
            "detections_sha256": sha256(out_jsonl),
            "fps": fps,
            "width": width,
            "height": height,
            "total_frames": total_frames,
        }
    return meta


def evaluate_sessions(meta: dict[str, dict]) -> dict[str, dict]:
    """Run exact StreamingSessionAnalyzer non-regression check on sessions 01-03."""
    results = {}
    for name in ("session01", "session02", "session03"):
        det_path = DET_DIR / f"{name}.jsonl"
        label_path = ROOT / "data/annotations" / f"{name}.annotations.v2.json"
        wall_path = ROOT / "data/calibration" / f"{name}.wall.v1.json"
        labels = json.loads(label_path.read_text(encoding="utf-8"))
        wall_data = json.loads(wall_path.read_text(encoding="utf-8"))
        frames = load_roboflow_frames(det_path)
        analyzer = StreamingSessionAnalyzer(
            WallHomography.from_json(wall_path),
            labels["fps"],
            wall_data["player_wall_distance_m"],
            "left" if name == "session03" else "right",
        )
        for i, frame in enumerate(frames):
            analyzer.ingest(frame)
            if i % 16 == 15:
                analyzer.poll_updates()
        res = analyzer.finalize()
        out = {
            "contacts": res["debug"]["accepted_contact_frames"],
            "walls": res["debug"]["wall_impact_frames"],
            "pairs": [
                (s["contact_frame"], s["wall_impact_frame"])
                for s in res["shots"]
                if s["wall_impact_status"] == "paired"
            ],
        }
        expected = {
            kind: [e["frame"] for e in labels["events"] if e["event_type"] == kind and e["certainty"] == "certain"]
            for kind in ("contact", "wall_impact")
        }
        refs = reference_pairs(labels, 0)
        out["metrics"] = {
            str(t): {
                "contacts": match_events(out["contacts"], expected["contact"], t),
                "walls": match_events(out["walls"], expected["wall_impact"], t),
                "pairs": match_pairs(out["pairs"], refs, contact_tolerance=t, wall_tolerance=t),
            }
            for t in (3, 5)
        }
        out["detections_sha256"] = meta[name]["detections_sha256"]
        results[name] = out
    return results


def _score_clip(det_path: Path, ann_path: Path, cal_path: Path, start: int, end: int, dist: float) -> dict:
    from dataclasses import replace

    labels = json.loads(ann_path.read_text(encoding="utf-8"))
    cal = json.loads(cal_path.read_text(encoding="utf-8"))
    wall = WallHomography.from_payload(cal)
    raw_frames = load_roboflow_frames(det_path)[start:end]
    frames = tuple(
        replace(f, frame_index=i, frame_width=cal["frame_width"], frame_height=cal["frame_height"])
        for i, f in enumerate(raw_frames)
    )
    gt_c = [e["frame"] - start for e in labels["events"] if start <= e["frame"] < end and e["event_type"] == "contact" and e["certainty"] == "certain"]
    gt_w = [e["frame"] - start for e in labels["events"] if start <= e["frame"] < end and e["event_type"] == "wall_impact" and e["certainty"] == "certain"]
    gt_p = [(c - start, w - start) for c, w in reference_pairs(labels, 0) if start <= c < end and start <= w < end]
    tracks = build_tracks(frames)
    return {
        method: score_method(frames, tracks[method], wall, float(labels["fps"]), dist, gt_contacts=gt_c, gt_walls=gt_w, gt_pairs=gt_p)
        for method in ("raw", "kalman", "recovery")
    }


def evaluate_youtube_kalman(meta: dict[str, dict]) -> dict:
    """Run Raw vs Kalman vs Kalman + Recovery on YouTube 01-04."""
    det04 = DET_DIR / "youtube_04.jsonl"
    _, ann04, wall04, dist04 = YT04_SPEC
    yt04_res = _score_clip(det04, ROOT / ann04, ROOT / wall04, 0, meta["youtube_04"]["total_frames"], dist04)

    yt01_03_segs = {}
    for seg_id, (vid_num, _, ann_rel, wall_rel, start, end, dist) in YT01_03_SEGMENTS.items():
        det_path = DET_DIR / f"youtube_{vid_num}.jsonl"
        yt01_03_segs[seg_id] = _score_clip(det_path, ROOT / ann_rel, ROOT / wall_rel, start, end, dist)

    agg = aggregate_metrics(yt01_03_segs)
    return {"youtube_04": yt04_res, "youtube_01_03_segments": yt01_03_segs, "youtube_01_03_aggregate": agg}


def evaluate_youtube_06(meta: dict[str, dict]) -> dict:
    """Measure ball counts, fence distractor region, and streaming events on YouTube 06."""
    det06 = DET_DIR / "youtube_06.jsonl"
    frames06 = load_roboflow_frames(det06)
    no_ball = 0
    multi_ball = 0
    fence_all = 0
    fence_top = 0
    for f in frames06:
        balls = [p for p in f.detections if p.label == "tennis_ball"]
        if not balls:
            no_ball += 1
        if len(balls) > 1:
            multi_ball += 1
        # Same bright fence object region inspected in HARD_FRAME_DIAGNOSIS_2026-11-30
        in_fence = [b for b in balls if 80 <= b.x <= 150 and 1220 <= b.y <= 1300]
        if in_fence:
            fence_all += 1
        top = max(balls, key=lambda b: b.confidence) if balls else None
        if top and 80 <= top.x <= 150 and 1220 <= top.y <= 1300:
            fence_top += 1

    protocol = json.loads((ROOT / "data/incoming/youtube_20261129_new/diagnostic_protocol.json").read_text(encoding="utf-8"))
    item = protocol["inputs"]["T1U_highres"]
    wall = WallHomography(item["wall_points_approximate"], (item["frame_width"], item["frame_height"]))
    analyzer = StreamingSessionAnalyzer(wall, meta["youtube_06"]["fps"], 4.0, "right")
    for i, f in enumerate(frames06):
        analyzer.ingest(f)
        if i % 16 == 15:
            analyzer.poll_updates()
    res = analyzer.finalize()
    return {
        "total_frames": len(frames06),
        "no_ball_frames": no_ball,
        "multi_ball_frames": multi_ball,
        "fence_region_detected_frames": fence_all,
        "fence_region_top1_frames": fence_top,
        "streaming_contacts": len(res["debug"]["accepted_contact_frames"]),
        "streaming_walls": len(res["debug"]["wall_impact_frames"]),
        "streaming_pairs": len([s for s in res["shots"] if s["wall_impact_status"] == "paired"]),
    }


def evaluate_val_hard_frames() -> dict:
    """Evaluate v2 ball predictions on the 12 validation hard frames from YouTube 03."""
    det03 = DET_DIR / "youtube_03.jsonl"
    by_frame = {
        int(row["frame_index"]): row["predictions"]["predictions"]
        for line in det03.read_text(encoding="utf-8").splitlines()
        if line.strip()
        for row in [json.loads(line)]
    }
    progress = json.loads((ROOT / "data/annotations/youtube_hard_frames_v1/annotation_progress.json").read_text(encoding="utf-8"))["frames"]
    val_items = [r for r in progress if r["split"] == "validation"]
    ball_tp = 0
    ball_fp = 0
    ball_fn = 0
    wall_mark_fp = 0
    for rec in val_items:
        ann = json.loads((ROOT / rec["annotation"]).read_text(encoding="utf-8"))
        fidx = int(ann["frame_index"])
        gt_balls = [b["xyxy"] for b in ann["boxes"] if b["class"] == "tennis_ball"]
        pred_balls = [p for p in by_frame.get(fidx, []) if p["class"] == "tennis_ball"]
        matched_gt = set()
        for pb in pred_balls:
            px, py = pb["x"], pb["y"]
            hit = False
            for gi, (x1, y1, x2, y2) in enumerate(gt_balls):
                if x1 - 10 <= px <= x2 + 10 and y1 - 10 <= py <= y2 + 10:
                    matched_gt.add(gi)
                    hit = True
                    break
            if hit:
                ball_tp += 1
            else:
                ball_fp += 1
                if px < 140 and 560 <= py <= 640:
                    wall_mark_fp += 1
        ball_fn += len(gt_balls) - len(matched_gt)
    return {
        "validation_hard_frames": len(val_items),
        "ball_tp": ball_tp,
        "ball_fp": ball_fp,
        "ball_fn": ball_fn,
        "wall_mark_fp": wall_mark_fp,
    }


def main() -> None:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--infer-only", action="store_true")
    parser.add_argument("--eval-only", action="store_true")
    args = parser.parse_args()

    OUT_DIR.mkdir(parents=True, exist_ok=True)
    meta_path = OUT_DIR / "detections_meta.json"
    if not args.eval_only:
        meta = run_inference_all()
        meta_path.write_text(json.dumps(meta, indent=2) + "\n", encoding="utf-8")
        print("Saved inference metadata to", meta_path, flush=True)
        if args.infer_only:
            return
    else:
        meta = json.loads(meta_path.read_text(encoding="utf-8"))

    sys.path.insert(0, str(ROOT / "scripts"))
    sys.path.insert(0, str(ROOT / "src"))
    global YT01_03_SEGMENTS, YT04_SPEC, aggregate_metrics, build_tracks, score_method
    global reference_pairs, match_pairs, WallHomography, load_roboflow_frames, match_events, StreamingSessionAnalyzer
    from evaluate_youtube_kalman_recovery import (
        YT01_03_SEGMENTS,
        YT04_SPEC,
        aggregate_metrics,
        build_tracks,
        score_method,
    )
    from experiment_wall_shortflight import reference_pairs
    from tennis_ai_coach.analytics.pairing import match_pairs
    from tennis_ai_coach.calibration import WallHomography
    from tennis_ai_coach.detection import load_roboflow_frames
    from tennis_ai_coach.events.contact import match_events
    from tennis_ai_coach.streaming import StreamingSessionAnalyzer

    sessions = evaluate_sessions(meta)
    yt_kalman = evaluate_youtube_kalman(meta)
    yt06 = evaluate_youtube_06(meta)
    val_hard = evaluate_val_hard_frames()

    report = {
        "checkpoint": WEIGHTS.relative_to(ROOT).as_posix(),
        "checkpoint_sha256": EXPECTED_WEIGHTS_SHA256,
        "confidence": CONFIDENCE,
        "videos": meta,
        "sessions_non_regression": sessions,
        "youtube_kalman_recovery": yt_kalman,
        "youtube_06_diagnostics": yt06,
        "youtube_03_hard_frames_validation": val_hard,
    }
    out_json = OUT_DIR / "stage4_results.json"
    out_json.write_text(json.dumps(report, indent=2, ensure_ascii=False) + "\n", encoding="utf-8")
    STAGE_REPORT.parent.mkdir(parents=True, exist_ok=True)
    STAGE_REPORT.write_text(json.dumps(report, indent=2, ensure_ascii=False) + "\n", encoding="utf-8")
    print("Saved Stage 4 report to", out_json, flush=True)


if __name__ == "__main__":
    main()
