"""Standalone HTML training report generator for downloadable session bundles."""

from __future__ import annotations

import base64
import html
import logging
import math
import statistics
from datetime import UTC, datetime
from pathlib import Path
from typing import Any

import cv2

from tennis_ai_coach.coaching.sequence import analyze_sequence_coaching

logger = logging.getLogger(__name__)


def _is_measured_pose(shot: dict[str, Any]) -> bool:
    pq = shot.get("pose_quality") or {}
    vis = pq.get("min_visibility")
    return (
        pq.get("source") == "measured"
        and pq.get("coordinate_space") == "image_2d"
        and isinstance(vis, (int, float))
        and math.isfinite(float(vis))
        and float(vis) >= 0.65
    )


def _best_joint_samples(shots: list[dict[str, Any]], joint: str) -> list[float]:
    best: list[float] = []
    for stroke in ("forehand", "backhand"):
        for side in ("left", "right"):
            key = f"{side}_{joint}_angle_deg"
            vals: list[float] = []
            for shot in shots:
                if shot.get("stroke_type") != stroke or not _is_measured_pose(shot):
                    continue
                pm = shot.get("pose_metrics") or {}
                v = pm.get(key)
                if isinstance(v, (int, float)) and math.isfinite(float(v)) and 0.0 <= float(v) <= 180.0:
                    vals.append(float(v))
            if len(vals) > len(best):
                best = vals
    return best if len(best) >= 3 else []


def _body_timing_tips(result: dict[str, Any], is_en: bool) -> list[str]:
    """Mirror web/coach_insights.js body & timing tips so the report matches Step 4."""
    dedup: dict[int, dict[str, Any]] = {}
    for shot in result.get("shots") or []:
        cf = shot.get("contact_frame")
        if isinstance(cf, int) and cf >= 0:
            dedup[cf] = shot
    shots = list(dedup.values())

    tips: list[str] = []
    knees = _best_joint_samples(shots, "knee")
    elbows = _best_joint_samples(shots, "elbow")

    if knees:
        med_k = statistics.median(knees)
        if is_en:
            tips.append(
                "Before impact, stand slightly sideways and bend your knees lower for a steady base."
                if med_k >= 155
                else "Nice knee bend at contact. Keep that same low, steady base throughout the rally."
            )
        else:
            tips.append(
                "לפני החבטה, עמדו מעט לצד הכדור ורדו נמוך יותר עם הברכיים. בסיס יציב יעזור להתחיל את התנועה בשליטה."
                if med_k >= 155
                else "יפה — יש כיפוף ברכיים במגע. נסו לשמור על אותו בסיס נמוך ויציב לאורך כל הרצף."
            )
    else:
        tips.append(
            "Next session, stand slightly sideways with knees bent before impact for a steady base."
            if is_en
            else "באימון הבא, עמדו מעט לצד הכדור עם ברכיים כפופות לפני החבטה. כך תצאו לתנועה מבסיס יציב."
        )

    if elbows:
        spread = max(elbows) - min(elbows)
        if is_en:
            tips.append(
                "Your elbow position repeats consistently. Keep it relaxed and comfortably away from your body."
                if spread <= 25
                else "Try stabilizing your elbow position: keep it relaxed and comfortably spaced through prep and contact."
            )
        else:
            tips.append(
                "מנח המרפק חוזר בצורה די עקבית. המשיכו לשמור עליו משוחרר ובמרחק נוח מהגוף."
                if spread <= 25
                else "נסו לייצב את מנח המרפק: שמרו עליו משוחרר ובמרחק נוח מהגוף לאורך ההכנה והחבטה."
            )
    else:
        tips.append(
            "Keep your elbow relaxed and comfortably spaced from your body. Start slow for a smooth, repeatable swing."
            if is_en
            else "שמרו על מרפק משוחרר ובמרחק נוח מהגוף. התחילו לאט וחפשו תנועה חלקה שאפשר לחזור עליה."
        )

    fps = (result.get("summary") or {}).get("fps")
    frames = sorted(int(s["contact_frame"]) for s in shots)
    if isinstance(fps, (int, float)) and math.isfinite(float(fps)) and float(fps) > 0 and len(frames) >= 4:
        gaps = [(frames[i] - frames[i - 1]) / float(fps) for i in range(1, len(frames))]
        med_g = statistics.median(gaps)
        spread_g = max(gaps) - min(gaps)
        if is_en:
            tips.append(
                "Your rhythm between shots looks steady. Now try holding that same tempo over longer rallies."
                if spread_g <= med_g * 0.4
                else "Tempo varied across the rally. Return to ready position after each shot and reset smoothly."
            )
        else:
            tips.append(
                "הקצב בין החבטות נראה יציב. עכשיו נסו לשמור עליו גם כשהרצף מתארך."
                if spread_g <= med_g * 0.4
                else "הקצב השתנה לאורך הרצף. חזרו לעמידת מוצא אחרי כל חבטה ונסו לצאת שוב באותו טמפו."
            )
    else:
        tips.append(
            "After each shot, reset to your ready stance. A calm, steady rhythm helps build longer rallies."
            if is_en
            else "אחרי כל חבטה, חזרו לעמידת מוצא והכינו שוב את הגוף. קצב רגוע ואחיד יעזור לבנות רצף טוב."
        )

    fh = sum(1 for s in shots if s.get("stroke_type") == "forehand")
    bh = sum(1 for s in shots if s.get("stroke_type") == "backhand")
    classified = fh + bh
    if classified >= 5 and max(fh, bh) / classified >= 0.75:
        if is_en:
            dom = "forehands" if fh > bh else "backhands"
            other = "backhands" if fh > bh else "forehands"
            tips.append(f"Most strokes were {dom}. Add a short set of {other} to balance both sides.")
        else:
            dom = "כף יד" if fh > bh else "גב יד"
            other = "גב יד" if fh > bh else "כף יד"
            tips.append(f"רוב החבטות היו {dom}. הוסיפו סט קצר של {other} כדי לחזק גם את הצד השני.")

    return tips[:4]


def _fmt_num(val: Any, suffix: str = "", digits: int = 1) -> str:
    if isinstance(val, (int, float)) and not isinstance(val, bool) and math.isfinite(float(val)):
        return f"{float(val):.{digits}f}{suffix}"
    return "—"


def _finite_float(val: Any) -> float | None:
    if isinstance(val, (int, float)) and not isinstance(val, bool) and math.isfinite(float(val)):
        return float(val)
    return None


def _shot_speed_kmh(shot: dict[str, Any]) -> float | None:
    for key in ("ball_speed_kmh", "estimated_speed_kmh", "speed_kmh"):
        val = _finite_float(shot.get(key))
        if val is not None:
            return val
    return None


def _pick_snapshot_frame(result: dict[str, Any], total_frames: int) -> tuple[int, int | None]:
    """Choose a representative frame index (preferring the last detected shot so the HUD is populated)."""
    shots = [s for s in (result.get("shots") or []) if isinstance(s, dict)]
    for shot_idx in range(len(shots) - 1, -1, -1):
        shot = shots[shot_idx]
        for key in ("wall_impact_frame", "contact_frame"):
            frame_val = shot.get(key)
            if isinstance(frame_val, int) and not isinstance(frame_val, bool) and frame_val >= 0:
                clamped = min(frame_val, max(0, total_frames - 1)) if total_frames > 0 else frame_val
                return clamped, shot_idx + 1
    if total_frames > 0:
        return total_frames // 2, None
    return 0, None


def extract_session_snapshot_data_uri(
    video_path: Path | None,
    result: dict[str, Any],
    *,
    is_en: bool = False,
    max_width: int = 960,
) -> tuple[str | None, str | None]:
    """Extract a representative JPEG frame from the session video as a base64 data URI."""
    if video_path is None or not video_path.exists():
        return None, None

    capture = cv2.VideoCapture(str(video_path))
    try:
        if not capture.isOpened():
            return None, None
        total_frames = int(capture.get(cv2.CAP_PROP_FRAME_COUNT) or 0)
        fps = float(capture.get(cv2.CAP_PROP_FPS) or (result.get("summary") or {}).get("fps") or 30.0)
        if fps <= 0:
            fps = 30.0

        target_frame, shot_num = _pick_snapshot_frame(result, total_frames)
        if target_frame > 0:
            capture.set(cv2.CAP_PROP_POS_FRAMES, target_frame)
        ok, frame = capture.read()
        if not ok or frame is None:
            capture.set(cv2.CAP_PROP_POS_FRAMES, 0)
            ok, frame = capture.read()
            target_frame = 0
            shot_num = None
        if not ok or frame is None:
            return None, None

        h, w = frame.shape[:2]
        if w > max_width > 0:
            new_h = max(1, round(h * max_width / w))
            frame = cv2.resize(frame, (max_width, new_h), interpolation=cv2.INTER_AREA)

        encoded, buf = cv2.imencode(".jpg", frame, [cv2.IMWRITE_JPEG_QUALITY, 82])
        if not encoded:
            return None, None
        b64 = base64.b64encode(buf.tobytes()).decode("ascii")
        t_sec = target_frame / fps
        if shot_num is not None:
            caption = (
                f"Frame #{target_frame} ({t_sec:.2f}s) — Shot #{shot_num}"
                if is_en
                else f"פריים #{target_frame} ({t_sec:.2f} שנ׳) — חבטה #{shot_num}"
            )
        else:
            caption = (
                f"Session frame #{target_frame} ({t_sec:.2f}s)"
                if is_en
                else f"פריים מהאימון #{target_frame} ({t_sec:.2f} שנ׳)"
            )
        return f"data:image/jpeg;base64,{b64}", caption
    except (cv2.error, OSError, ValueError) as exc:
        logger.warning("Could not extract session snapshot from %s: %s", video_path, exc)
        return None, None
    finally:
        capture.release()


def build_session_report_html(
    result: dict[str, Any],
    *,
    lang: str = "he",
    handedness: str | None = None,
    wall_distance_m: float | None = None,
    snapshot_data_uri: str | None = None,
    snapshot_caption: str | None = None,
) -> str:
    """Build a self-contained, printable HTML training report with all session insights."""
    is_en = str(lang).lower().startswith("en")
    direction = "ltr" if is_en else "rtl"
    html_lang = "en" if is_en else "he"

    summary = result.get("summary") or {}
    shots = list(result.get("shots") or [])
    fps = float(summary.get("fps") or 30.0)
    if fps <= 0:
        fps = 30.0

    seq = summary.get("sequence_coaching")
    if not isinstance(seq, dict):
        seq = analyze_sequence_coaching(shots, fps=fps)

    tips = _body_timing_tips(result, is_en)
    seq_insights = [
        str(item.get("en" if is_en else "he") or item.get("he" if is_en else "en") or "")
        for item in (seq.get("insights") or [])
        if isinstance(item, dict)
    ]
    seq_insights = [t for t in seq_insights if t]

    total_shots = int(
        summary.get("total_strokes")
        if summary.get("total_strokes") is not None
        else (summary.get("total_shots") if summary.get("total_shots") is not None else len(shots))
    )
    fh_count = int(
        summary.get("forehands")
        if summary.get("forehands") is not None
        else (
            summary.get("forehand_count")
            if summary.get("forehand_count") is not None
            else sum(1 for s in shots if s.get("stroke_type") == "forehand")
        )
    )
    bh_count = int(
        summary.get("backhands")
        if summary.get("backhands") is not None
        else (
            summary.get("backhand_count")
            if summary.get("backhand_count") is not None
            else sum(1 for s in shots if s.get("stroke_type") == "backhand")
        )
    )
    paired_walls = int(
        summary.get("valid_wall_impacts")
        if summary.get("valid_wall_impacts") is not None
        else (summary.get("paired_wall_impacts") or 0)
    )
    speeds = [spd for s in shots if (spd := _shot_speed_kmh(s)) is not None]
    avg_speed = (
        _finite_float(summary.get("average_ball_speed_kmh"))
        or _finite_float(summary.get("avg_speed_kmh"))
        or (sum(speeds) / len(speeds) if speeds else None)
    )
    peak_speed = _finite_float(summary.get("peak_ball_speed_kmh")) or (max(speeds) if speeds else None)
    rally_count = int(seq.get("rally_count") or 0)
    longest_rally = int(seq.get("longest_rally_shots") or 0)
    avg_rally = seq.get("avg_rally_shots")

    generated_at = datetime.now(UTC).strftime("%Y-%m-%d %H:%M UTC")
    meta_parts: list[str] = [generated_at]
    if handedness:
        if is_en:
            meta_parts.append(f"Hand: {handedness}")
        else:
            meta_parts.append("יד דומיננטית: " + ("ימין" if handedness == "right" else "שמאל"))
    if isinstance(wall_distance_m, (int, float)) and wall_distance_m > 0:
        meta_parts.append(
            f"Wall distance: {wall_distance_m:.1f} m" if is_en else f"מרחק מהקיר: {wall_distance_m:.1f} מ׳"
        )
    meta_line = " · ".join(meta_parts)

    title_txt = "Tennis AI Coach — Training Report" if is_en else "Tennis AI Coach — דוח אימון"
    print_btn = "Print / Save as PDF" if is_en else "הדפסה / שמירה כ־PDF"
    tips_heading = "Coaching Insights" if is_en else "דגשים מהאימון"
    seq_heading = "Rally & Sequence Analysis" if is_en else "ניתוח רצפים (ראלים)"
    shots_heading = "Shot-by-Shot Log" if is_en else "פירוט חבטות מלא"

    tips_html = "".join(f"<li>{html.escape(t)}</li>" for t in tips)

    seq_badges_html = ""
    if rally_count > 0:
        pills = [
            f"{rally_count} rallies" if is_en else (f"{rally_count} ראלים" if rally_count != 1 else "ראלי אחד"),
            f"Longest: {longest_rally} shots" if is_en else f"שיא רצף: {longest_rally} חבטות",
        ]
        if rally_count >= 2 and isinstance(avg_rally, (int, float)) and avg_rally > 0:
            pills.append(f"Avg: {avg_rally:.1f}" if is_en else f"ממוצע: {avg_rally:.1f}")
        seq_badges_html = '<div class="pills">' + "".join(
            f'<span class="pill">{html.escape(p)}</span>' for p in pills
        ) + "</div>"

    if seq_insights:
        seq_list_html = "<ul>" + "".join(f"<li>{html.escape(t)}</li>" for t in seq_insights) + "</ul>"
    else:
        empty_seq = (
            "Not enough consecutive shots to compute multi-shot rally trends in this clip."
            if is_en
            else "לא זוהו מספיק חבטות רצופות בסרטון זה כדי לחשב מגמות ראלי."
        )
        seq_list_html = f'<p class="muted">{html.escape(empty_seq)}</p>'

    # Shot table rows
    rows_html_parts: list[str] = []
    for idx, shot in enumerate(shots, start=1):
        cf = shot.get("contact_frame")
        t_sec = f"{(int(cf) / fps):.2f}s" if isinstance(cf, int) else "—"
        st = str(shot.get("stroke_type") or "unknown")
        if not is_en:
            st_disp = {"forehand": "כף יד (FH)", "backhand": "גב יד (BH)"}.get(st, "לא זוהה")
        else:
            st_disp = {"forehand": "Forehand", "backhand": "Backhand"}.get(st, "Unknown")
        wall_st = str(shot.get("wall_impact_status") or "—")
        if not is_en:
            wall_disp = {
                "paired": "מזווג",
                "audio_paired": "מזווג (אודיו)",
                "unpaired": "ללא זיווג",
                "not_detected": "לא זוהתה",
            }.get(wall_st, wall_st)
        else:
            wall_disp = {
                "paired": "Paired",
                "audio_paired": "Paired (audio)",
                "unpaired": "Unpaired",
                "not_detected": "Not detected",
            }.get(wall_st, wall_st)
        spd = _fmt_num(_shot_speed_kmh(shot), " km/h" if is_en else " קמ״ש", digits=0)
        pm = shot.get("pose_metrics") or {}
        if _is_measured_pose(shot):
            knee = pm.get("right_knee_angle_deg") or pm.get("left_knee_angle_deg")
            elbow = pm.get("right_elbow_angle_deg") or pm.get("left_elbow_angle_deg")
            pose_disp = f"{_fmt_num(knee, '°', 0)} / {_fmt_num(elbow, '°', 0)}"
        else:
            pose_disp = "—"
        rows_html_parts.append(
            f"<tr><td>{idx}</td><td>{html.escape(t_sec)}</td><td>{html.escape(st_disp)}</td>"
            f"<td>{html.escape(wall_disp)}</td><td>{html.escape(spd)}</td><td>{html.escape(pose_disp)}</td></tr>"
        )

    if not rows_html_parts:
        empty_row = "No shots detected in this session." if is_en else "לא זוהו חבטות בסשן זה."
        rows_html = f'<tr><td colspan="6" class="muted">{html.escape(empty_row)}</td></tr>'
    else:
        rows_html = "".join(rows_html_parts)

    col_headers = (
        ("#", "Time", "Stroke", "Wall Impact", "Speed", "Knee / Elbow")
        if is_en
        else ("#", "זמן", "סוג חבטה", "פגיעת קיר", "מהירות", "ברך / מרפק")
    )
    thead_html = "".join(f"<th>{html.escape(c)}</th>" for c in col_headers)

    kpis = [
        ("Detected Contacts" if is_en else "חבטות שזוהו", str(total_shots)),
        ("Forehand / Backhand" if is_en else "כף יד / גב יד", f"{fh_count} / {bh_count}"),
        ("Paired Wall Impacts" if is_en else "פגיעות קיר מזווגות", str(paired_walls)),
        (
            "Avg / Peak Speed" if is_en else "מהירות ממוצעת / שיא",
            f"{_fmt_num(avg_speed, '', 0)} / {_fmt_num(peak_speed, ' km/h' if is_en else ' קמ״ש', 0)}",
        ),
        ("Rallies / Longest" if is_en else "ראלים / שיא רצף", f"{rally_count} / {longest_rally}"),
    ]
    kpis_html = "".join(
        f'<div class="kpi"><span class="kpi-label">{html.escape(k)}</span>'
        f'<strong class="kpi-val">{html.escape(v)}</strong></div>'
        for k, v in kpis
    )

    snapshot_heading = "Session Snapshot" if is_en else "פריים מהאימון"
    snapshot_html = ""
    if snapshot_data_uri:
        cap_html = f'<figcaption class="snap-cap">{html.escape(snapshot_caption)}</figcaption>' if snapshot_caption else ""
        snapshot_html = (
            f'<section class="snapshot">'
            f"<h2>{html.escape(snapshot_heading)}</h2>"
            f'<figure class="snap-fig">'
            f'<img src="{snapshot_data_uri}" alt="{html.escape(snapshot_heading)}" />'
            f"{cap_html}"
            f"</figure>"
            f"</section>"
        )

    return f"""<!DOCTYPE html>
<html lang="{html_lang}" dir="{direction}">
<head>
  <meta charset="utf-8" />
  <meta name="viewport" content="width=device-width, initial-scale=1" />
  <title>{html.escape(title_txt)}</title>
  <style>
    :root {{
      --bg: #f8fafc;
      --card: #ffffff;
      --text: #0f172a;
      --muted: #475569;
      --border: #e2e8f0;
      --accent: #059669;
      --accent-soft: #ecfdf5;
      --accent-border: #a7f3d0;
    }}
    * {{ box-sizing: border-box; }}
    body {{
      margin: 0;
      padding: 28px 18px 48px;
      font-family: "Segoe UI", system-ui, -apple-system, sans-serif;
      background: var(--bg);
      color: var(--text);
      line-height: 1.55;
    }}
    .wrap {{
      max-width: 1040px;
      margin: 0 auto;
      display: flex;
      flex-direction: column;
      gap: 18px;
    }}
    header {{
      background: var(--card);
      border: 1px solid var(--border);
      border-radius: 16px;
      padding: 20px 24px;
      display: flex;
      justify-content: space-between;
      align-items: center;
      gap: 16px;
      flex-wrap: wrap;
    }}
    h1 {{ margin: 0 0 4px; font-size: 22px; }}
    .meta {{ margin: 0; font-size: 13px; color: var(--muted); }}
    .print-btn {{
      background: var(--accent);
      color: #fff;
      border: none;
      border-radius: 10px;
      padding: 10px 16px;
      font-size: 13.5px;
      font-weight: 600;
      cursor: pointer;
    }}
    .kpi-grid {{
      display: grid;
      grid-template-columns: repeat(auto-fit, minmax(150px, 1fr));
      gap: 12px;
    }}
    .kpi {{
      background: var(--card);
      border: 1px solid var(--border);
      border-radius: 14px;
      padding: 14px 16px;
      display: flex;
      flex-direction: column;
      gap: 4px;
    }}
    .kpi-label {{ font-size: 12px; color: var(--muted); }}
    .kpi-val {{ font-size: 20px; color: var(--text); }}
    section {{
      background: var(--card);
      border: 1px solid var(--border);
      border-radius: 16px;
      padding: 20px 24px;
      box-shadow: 0 2px 10px rgba(15, 23, 42, 0.03);
    }}
    .insights-grid {{
      display: grid;
      grid-template-columns: repeat(2, minmax(0, 1fr));
      gap: 18px;
      align-items: stretch;
    }}
    .insights-grid > section {{
      height: 100%;
    }}
    @media (max-width: 720px) {{
      .insights-grid {{
        grid-template-columns: 1fr;
      }}
    }}
    h2 {{ margin: 0 0 12px; font-size: 17px; }}
    ul {{ margin: 0; padding-inline-start: 20px; display: grid; gap: 8px; }}
    li {{ font-size: 14px; }}
    .pills {{ display: flex; flex-wrap: wrap; gap: 8px; margin-bottom: 12px; }}
    .pill {{
      background: var(--accent-soft);
      border: 1px solid var(--accent-border);
      color: var(--accent);
      border-radius: 999px;
      padding: 3px 11px;
      font-size: 12.5px;
      font-weight: 600;
    }}
    .muted {{ color: var(--muted); font-size: 13.5px; margin: 0; }}
    .snap-fig {{ margin: 0; display: flex; flex-direction: column; gap: 8px; }}
    .snap-fig img {{
      width: 100%;
      max-height: 480px;
      object-fit: contain;
      background: #0f172a;
      border-radius: 12px;
      border: 1px solid var(--border);
      display: block;
    }}
    .snap-cap {{ font-size: 12.5px; color: var(--muted); }}
    .table-wrap {{
      width: 100%;
      overflow-x: auto;
    }}
    table {{ width: 100%; border-collapse: collapse; font-size: 13.5px; }}
    th, td {{ padding: 10px 12px; border-bottom: 1px solid var(--border); text-align: start; }}
    th {{ background: #f1f5f9; font-weight: 650; }}
    tbody tr:last-child td {{ border-bottom: none; }}
    @media print {{
      body {{ background: #fff; padding: 0; }}
      .print-btn {{ display: none; }}
      section, header, .kpi {{ break-inside: avoid; }}
    }}
  </style>
</head>
<body>
  <div class="wrap">
    <header>
      <div>
        <h1>{html.escape(title_txt)}</h1>
        <p class="meta">{html.escape(meta_line)}</p>
      </div>
      <button class="print-btn" type="button" onclick="window.print()">{html.escape(print_btn)}</button>
    </header>

    <div class="kpi-grid">{kpis_html}</div>

    {snapshot_html}

    <div class="insights-grid">
      <section>
        <h2>{html.escape(tips_heading)}</h2>
        <ul>{tips_html}</ul>
      </section>

      <section class="seq">
        <h2>{html.escape(seq_heading)}</h2>
        {seq_badges_html}
        {seq_list_html}
      </section>
    </div>

    <section>
      <h2>{html.escape(shots_heading)}</h2>
      <div class="table-wrap">
        <table>
          <thead><tr>{thead_html}</tr></thead>
          <tbody>{rows_html}</tbody>
        </table>
      </div>
    </section>
  </div>
</body>
</html>
"""
