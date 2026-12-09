"""ניתוח רצפים, ראלים ומגמות אימון מבוסס ראיות (Stage C2)."""

from __future__ import annotations

import math
from collections.abc import Mapping, Sequence
from statistics import median
from typing import Any


def _finite(value: Any) -> float | None:
    if isinstance(value, bool) or not isinstance(value, (int, float)):
        return None
    f = float(value)
    return f if math.isfinite(f) else None


def _shot_speed(shot: Mapping[str, Any]) -> float | None:
    for key in ("ball_speed_kmh", "estimated_speed_kmh", "speed_kmh"):
        val = _finite(shot.get(key))
        if val is not None:
            return val
    return None


def _std(values: Sequence[float]) -> float:
    if len(values) < 2:
        return 0.0
    mean = sum(values) / len(values)
    variance = sum((v - mean) ** 2 for v in values) / len(values)
    return math.sqrt(variance)


def _is_measured_pose(shot: Mapping[str, Any]) -> bool:
    pq = shot.get("pose_quality")
    if not isinstance(pq, Mapping):
        return False
    min_vis = _finite(pq.get("min_visibility"))
    return (
        pq.get("source") == "measured"
        and pq.get("coordinate_space") == "image_2d"
        and min_vis is not None
        and min_vis >= 0.65
    )


def _best_joint_series(shots: Sequence[Mapping[str, Any]], joint: str) -> tuple[str | None, list[float]]:
    """Return the most populated measured (side, values) series for a joint angle."""
    best_side: str | None = None
    best_values: list[float] = []
    for side in ("left", "right"):
        key = f"{side}_{joint}_angle_deg"
        values: list[float] = []
        for shot in shots:
            if not _is_measured_pose(shot):
                continue
            metrics = shot.get("pose_metrics")
            if not isinstance(metrics, Mapping):
                continue
            angle = _finite(metrics.get(key))
            if angle is not None and 0.0 <= angle <= 180.0:
                values.append(angle)
        if len(values) > len(best_values):
            best_side = side
            best_values = values
    return best_side, best_values


def _segment_rallies(
    shots: Sequence[Mapping[str, Any]],
    fps: float | None,
    rally_gap_sec: float,
) -> list[dict[str, Any]]:
    if not shots or fps is None or fps <= 0:
        return []

    groups: list[list[Mapping[str, Any]]] = [[shots[0]]]
    for shot in shots[1:]:
        prev_frame = int(groups[-1][-1]["contact_frame"])
        curr_frame = int(shot["contact_frame"])
        gap_sec = (curr_frame - prev_frame) / fps
        if gap_sec <= rally_gap_sec:
            groups[-1].append(shot)
        else:
            groups.append([shot])

    rallies: list[dict[str, Any]] = []
    for idx, group in enumerate(groups, start=1):
        start_f = int(group[0]["contact_frame"])
        end_f = int(group[-1]["contact_frame"])
        speeds = [
            s for s in (_shot_speed(item) for item in group) if s is not None
        ]
        gaps = [
            (int(group[i]["contact_frame"]) - int(group[i - 1]["contact_frame"])) / fps
            for i in range(1, len(group))
        ]
        rallies.append(
            {
                "rally_index": idx,
                "start_frame": start_f,
                "end_frame": end_f,
                "shot_count": len(group),
                "duration_sec": round((end_f - start_f) / fps, 2),
                "forehand_count": sum(item.get("stroke_type") == "forehand" for item in group),
                "backhand_count": sum(item.get("stroke_type") == "backhand" for item in group),
                "avg_speed_kmh": round(sum(speeds) / len(speeds), 1) if speeds else None,
                "avg_gap_sec": round(sum(gaps) / len(gaps), 2) if gaps else None,
            }
        )
    return rallies


def analyze_sequence_coaching(
    shots: Sequence[Mapping[str, Any]],
    fps: float | None,
    *,
    rally_gap_sec: float = 2.5,
) -> dict[str, Any]:
    """Build deterministic, evidence-gated sequence & rally coaching analytics."""
    valid_fps = _finite(fps)
    if valid_fps is not None and valid_fps <= 0:
        valid_fps = None

    dedup: dict[int, Mapping[str, Any]] = {}
    for shot in shots:
        frame = shot.get("contact_frame")
        if isinstance(frame, int) and not isinstance(frame, bool) and frame >= 0:
            dedup[frame] = shot
    ordered = [dedup[f] for f in sorted(dedup)]

    rallies = _segment_rallies(ordered, valid_fps, rally_gap_sec)
    rally_lengths = [r["shot_count"] for r in rallies]
    longest_rally = max(rally_lengths) if rally_lengths else 0
    avg_rally = round(sum(rally_lengths) / len(rally_lengths), 2) if rally_lengths else 0.0

    # In-rally inter-shot gaps
    in_rally_gaps: list[float] = []
    if valid_fps is not None:
        for i in range(1, len(ordered)):
            gap = (int(ordered[i]["contact_frame"]) - int(ordered[i - 1]["contact_frame"])) / valid_fps
            if 0.0 < gap <= rally_gap_sec:
                in_rally_gaps.append(gap)

    tempo: dict[str, Any] = {
        "in_rally_gaps_count": len(in_rally_gaps),
        "median_gap_sec": round(median(in_rally_gaps), 2) if in_rally_gaps else None,
        "tempo_cv": None,
        "tempo_drift_pct": None,
        "status": "abstain",
    }
    if len(in_rally_gaps) >= 3:
        mean_gap = sum(in_rally_gaps) / len(in_rally_gaps)
        cv = _std(in_rally_gaps) / mean_gap if mean_gap > 0 else 0.0
        tempo["tempo_cv"] = round(cv, 3)
        tempo["status"] = "measured"
        if len(in_rally_gaps) >= 4:
            mid = len(in_rally_gaps) // 2
            first_half = sum(in_rally_gaps[:mid]) / mid
            second_half = sum(in_rally_gaps[mid:]) / (len(in_rally_gaps) - mid)
            if first_half > 0:
                tempo["tempo_drift_pct"] = round(((second_half - first_half) / first_half) * 100.0, 1)

    # Visual wall placement consistency (strictly excludes audio-only None coordinates)
    wall_pts: list[tuple[float, float]] = []
    for shot in ordered:
        wx = _finite(shot.get("wall_x"))
        wy = _finite(shot.get("wall_y"))
        if wx is not None and wy is not None:
            wall_pts.append((wx, wy))

    placement: dict[str, Any] = {
        "visual_wall_hits": len(wall_pts),
        "mean_u": None,
        "mean_v": None,
        "spread_u": None,
        "spread_v": None,
        "radius_std": None,
        "status": "abstain",
    }
    if len(wall_pts) >= 3:
        us = [p[0] for p in wall_pts]
        vs = [p[1] for p in wall_pts]
        std_u = _std(us)
        std_v = _std(vs)
        placement.update(
            {
                "mean_u": round(sum(us) / len(us), 3),
                "mean_v": round(sum(vs) / len(vs), 3),
                "spread_u": round(std_u, 3),
                "spread_v": round(std_v, 3),
                "radius_std": round(math.hypot(std_u, std_v), 3),
                "status": "measured",
            }
        )

    # Speed consistency & FH/BH split
    all_speeds = [s for s in (_shot_speed(sh) for sh in ordered) if s is not None]
    fh_speeds = [
        s
        for sh in ordered
        if sh.get("stroke_type") == "forehand"
        for s in (_shot_speed(sh),)
        if s is not None
    ]
    bh_speeds = [
        s
        for sh in ordered
        if sh.get("stroke_type") == "backhand"
        for s in (_shot_speed(sh),)
        if s is not None
    ]
    speed_summary: dict[str, Any] = {
        "paired_speed_count": len(all_speeds),
        "avg_kmh": round(sum(all_speeds) / len(all_speeds), 1) if all_speeds else None,
        "std_kmh": round(_std(all_speeds), 1) if len(all_speeds) >= 2 else None,
        "forehand_avg_kmh": round(sum(fh_speeds) / len(fh_speeds), 1) if len(fh_speeds) >= 2 else None,
        "backhand_avg_kmh": round(sum(bh_speeds) / len(bh_speeds), 1) if len(bh_speeds) >= 2 else None,
    }

    # Pose-gated biomechanical trends (early vs late session)
    knee_side, knee_vals = _best_joint_series(ordered, "knee")
    elbow_side, elbow_vals = _best_joint_series(ordered, "elbow")
    pose_trends: dict[str, Any] = {
        "knee": {"side": knee_side, "samples": len(knee_vals), "status": "abstain"},
        "elbow": {"side": elbow_side, "samples": len(elbow_vals), "status": "abstain"},
    }
    if len(knee_vals) >= 4:
        mid = len(knee_vals) // 2
        early_k = round(median(knee_vals[:mid]), 1)
        late_k = round(median(knee_vals[mid:]), 1)
        pose_trends["knee"].update(
            {
                "early_median_deg": early_k,
                "late_median_deg": late_k,
                "delta_deg": round(late_k - early_k, 1),
                "status": "measured",
            }
        )
    if len(elbow_vals) >= 4:
        mid = len(elbow_vals) // 2
        early_e = round(median(elbow_vals[:mid]), 1)
        late_e = round(median(elbow_vals[mid:]), 1)
        pose_trends["elbow"].update(
            {
                "early_median_deg": early_e,
                "late_median_deg": late_e,
                "delta_deg": round(late_e - early_e, 1),
                "status": "measured",
            }
        )

    # Evidence-gated bilingual sequence insights (max 4)
    insights: list[dict[str, Any]] = []
    if longest_rally >= 3:
        insights.append(
            {
                "code": "rally_streak",
                "evidence_count": longest_rally,
                "he": f"רצף השיא באימון הגיע ל־{longest_rally} חבטות בראלי אחד (מתוך {len(rallies)} ראלים).",
                "en": f"Your longest rally reached {longest_rally} consecutive shots ({len(rallies)} rallies total).",
            }
        )
    if tempo["status"] == "measured" and tempo["tempo_cv"] is not None:
        if tempo["tempo_cv"] <= 0.18:
            insights.append(
                {
                    "code": "steady_rally_tempo",
                    "evidence_count": tempo["in_rally_gaps_count"],
                    "he": f"קצב הראלי יציב מאוד (חציון {tempo['median_gap_sec']} שנ׳ בין חבטות). בסיס מעולה להארכת הרצף.",
                    "en": f"Very steady rally tempo ({tempo['median_gap_sec']}s median gap). Great foundation for longer streaks.",
                }
            )
        else:
            insights.append(
                {
                    "code": "variable_rally_tempo",
                    "evidence_count": tempo["in_rally_gaps_count"],
                    "he": f"הקצב בתוך הראלים משתנה (חציון {tempo['median_gap_sec']} שנ׳). נסו לחזור לעמידת מוצא אחידה אחרי כל מכה.",
                    "en": f"In-rally tempo varies ({tempo['median_gap_sec']}s median gap). Reset to ready position consistently after each shot.",
                }
            )
    if placement["status"] == "measured" and placement["radius_std"] is not None:
        if placement["radius_std"] <= 0.16:
            insights.append(
                {
                    "code": "tight_wall_grouping",
                    "evidence_count": placement["visual_wall_hits"],
                    "he": f"קיבוץ הפגיעות על הקיר הדוק ועקבי ({placement['visual_wall_hits']} פגיעות חזותיות מדודות).",
                    "en": f"Tight, consistent wall placement grouping ({placement['visual_wall_hits']} measured visual impacts).",
                }
            )
        else:
            insights.append(
                {
                    "code": "wide_wall_spread",
                    "evidence_count": placement["visual_wall_hits"],
                    "he": f"פיזור הפגיעות על הקיר רחב יחסית ({placement['visual_wall_hits']} פגיעות). כוונו לנקודת מטרה קבועה כדי לייצב שליטה.",
                    "en": f"Wall placement spread is wide ({placement['visual_wall_hits']} impacts). Aim at a single target spot to tighten control.",
                }
            )
    if pose_trends["knee"]["status"] == "measured":
        delta_k = pose_trends["knee"]["delta_deg"]
        if delta_k >= 10.0:
            insights.append(
                {
                    "code": "late_session_knee_rise",
                    "evidence_count": pose_trends["knee"]["samples"],
                    "he": f"לקראת סוף האימון הברכיים התיישרו ב־+{delta_k}° בממוצע — שמרו על עמידה נמוכה גם בחבטות האחרונות.",
                    "en": f"Knees straightened by +{delta_k}° late in the session — keep a low athletic base through the final shots.",
                }
            )
        elif delta_k <= -5.0:
            insights.append(
                {
                    "code": "improving_knee_base",
                    "evidence_count": pose_trends["knee"]["samples"],
                    "he": "יפה — כפיפת הברכיים השתפרה והעמיקה ככל שהאימון התקדם.",
                    "en": "Nice — your knee bend deepened and stabilized as the session progressed.",
                }
            )

    return {
        "rally_gap_sec": rally_gap_sec,
        "rally_count": len(rallies),
        "longest_rally_shots": longest_rally,
        "avg_rally_shots": avg_rally,
        "rallies": rallies,
        "tempo": tempo,
        "placement": placement,
        "speed": speed_summary,
        "pose_trends": pose_trends,
        "insights": insights[:4],
    }
