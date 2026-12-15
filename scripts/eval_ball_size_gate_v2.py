"""Verify the production BallSizeGateFilter (2.2x running median on >=0.50) across v2 GT & stress clips."""

from __future__ import annotations

import json
import sys
from pathlib import Path
from typing import Any

ROOT = Path(__file__).resolve().parents[1]
if str(ROOT / "src") not in sys.path:
    sys.path.insert(0, str(ROOT / "src"))
if str(ROOT / "scripts") not in sys.path:
    sys.path.insert(0, str(ROOT / "scripts"))

import eval_v3_vs_v2_all_gt as ev

from tennis_ai_coach.tracking.ball_size_gate import BallSizeGateConfig, BallSizeGateFilter

OUT_DIR = ROOT / "outputs" / "stage34_ball_size_gate_v2_20261215"


def _apply_gate(frames: tuple[Any, ...], cfg: BallSizeGateConfig) -> tuple[tuple[Any, ...], dict[str, Any]]:
    gate = BallSizeGateFilter(cfg)
    gated = tuple(gate.filter_frame(f) for f in frames)
    return gated, gate.stats


def main() -> None:
    vids = sorted(ev.VIDEO_SOURCES.keys())
    raw_v2 = {vid: tuple(ev.load_roboflow_frames(ev.V2_DET_DIR / f"{vid}.jsonl")) for vid in vids}
    crop_v2 = {vid: ev.VIDEO_SOURCES[vid].get("crop_cache_new") for vid in vids}
    poses = {vid: ev._load_or_compute_poses(vid) for vid in vids}
    audio = ev._precompute_audio_onsets()
    stress_names = [item[0] if isinstance(item, tuple) else item for item in ev.STRESS_CLIPS]
    stress_v2 = {
        sname: tuple(ev.load_roboflow_frames(ev.V2_STRESS_DET_DIR / f"{sname}.jsonl"))
        for sname in stress_names
    }

    cfg = BallSizeGateConfig(
        min_confidence=0.50,
        reference_min_confidence=0.50,
        max_ratio=2.2,
        min_samples=15,
    )
    gated_v2: dict[str, tuple[Any, ...]] = {}
    gt_gate_stats: dict[str, Any] = {}
    for vid, frames in raw_v2.items():
        gated_v2[vid], gt_gate_stats[vid] = _apply_gate(frames, cfg)

    gated_stress: dict[str, tuple[Any, ...]] = {}
    stress_gate_stats: dict[str, Any] = {}
    for sname, frames in stress_v2.items():
        gated_stress[sname], stress_gate_stats[sname] = _apply_gate(frames, cfg)

    arms = {
        "v2_baseline": ev._evaluate_model_arm(
            model_name="v2_baseline",
            dets_by_vid=raw_v2,
            crop_paths_by_vid=crop_v2,
            poses_by_vid=poses,
            audio_onsets=audio,
            use_audio=True,
        ),
        "v2_ball_size_gate": ev._evaluate_model_arm(
            model_name="v2_ball_size_gate",
            dets_by_vid=gated_v2,
            crop_paths_by_vid=crop_v2,
            poses_by_vid=poses,
            audio_onsets=audio,
            use_audio=True,
        ),
        "v2_baseline_visual": ev._evaluate_model_arm(
            model_name="v2_baseline_visual",
            dets_by_vid=raw_v2,
            crop_paths_by_vid=crop_v2,
            poses_by_vid=poses,
            audio_onsets=audio,
            use_audio=False,
        ),
        "v2_ball_size_gate_visual": ev._evaluate_model_arm(
            model_name="v2_ball_size_gate_visual",
            dets_by_vid=gated_v2,
            crop_paths_by_vid=crop_v2,
            poses_by_vid=poses,
            audio_onsets=audio,
            use_audio=False,
        ),
    }

    stress_eval: dict[str, Any] = {}
    for sname in stress_names:
        base_m = ev._stress_metrics(ev._filter_conf(stress_v2[sname], 0.50))
        gated_m = ev._stress_metrics(ev._filter_conf(gated_stress[sname], 0.50))
        stress_eval[sname] = {"v2_baseline": base_m, "v2_ball_size_gate": gated_m, "gate_stats": stress_gate_stats[sname]}

    OUT_DIR.mkdir(parents=True, exist_ok=True)
    out_path = OUT_DIR / "results.json"
    out_path.write_text(
        json.dumps(
            {
                "config": {
                    "min_confidence": cfg.min_confidence,
                    "reference_min_confidence": cfg.reference_min_confidence,
                    "max_ratio": cfg.max_ratio,
                    "min_samples": cfg.min_samples,
                    "max_history": cfg.max_history,
                },
                "arms": arms,
                "gt_gate_stats": gt_gate_stats,
                "stress_eval": stress_eval,
            },
            indent=2,
            ensure_ascii=False,
        ),
        encoding="utf-8",
    )
    print(f"Saved results to: {out_path}")
    for arm_name in ("v2_baseline", "v2_ball_size_gate", "v2_baseline_visual", "v2_ball_size_gate_visual"):
        print(f"\n[{arm_name}]")
        groups = arms[arm_name]["groups"]
        for g in ("indoor_all_7", "session05_test", "session07_holdout", "youtube_all_4", "youtube_04_test", "all_11"):
            sf = groups[g]
            c, w, p = sf["contacts"], sf["walls"], sf["pairs"]
            print(
                f"  {g:18s} | C {c['tp']:2d}/{c['fp']:2d}/{c['fn']:2d} ({c['f1']*100:5.1f}%)"
                f" | W {w['tp']:2d}/{w['fp']:2d}/{w['fn']:2d} ({w['f1']*100:5.1f}%)"
                f" | P {p['tp']:2d}/{p['fp']:2d}/{p['fn']:2d} ({p['f1']*100:5.1f}%)"
            )
    print("\n[STRESS]")
    for sname, sres in stress_eval.items():
        b, g = sres["v2_baseline"], sres["v2_ball_size_gate"]
        print(
            f"  {sname:18s} | shoe: {b['shoe_fp_ge050']:3d} -> {g['shoe_fp_ge050']:3d}"
            f" | multi: {b['multi_ball_ge050']:3d} -> {g['multi_ball_ge050']:3d}"
            f" | static: {b['static_hits_ge050']:3d} -> {g['static_hits_ge050']:3d}"
            f" | filtered: {sres['gate_stats']['filtered']}"
        )


if __name__ == "__main__":
    main()
