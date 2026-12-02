"""Reference contact/wall pairs for the report, joined by manual shot_id only."""

from __future__ import annotations

import hashlib
import html
import json
import math
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "src"))

from tennis_ai_coach.calibration import WallHomography, validate_player_wall_distance


def reference_pairs(labels: dict, calibration: dict) -> dict:
    if (labels["session_id"] != calibration["session_id"]
            or labels["video_sha256"] != calibration["video_sha256"]
            or labels["split"] != calibration["split"]):
        raise ValueError("Reference labels and calibration must describe the same video")
    fps = float(labels["fps"])
    if not math.isfinite(fps) or fps <= 0:
        raise ValueError("FPS must be finite and positive")
    distance = validate_player_wall_distance(calibration["player_wall_distance_m"])
    wall = WallHomography.from_payload(calibration)
    wall.validate_for_frame(calibration["frame_width"], calibration["frame_height"])
    lower, upper = max(4, int(fps * .20)), int(fps * 1.50)
    groups = {}
    for event in labels["events"]:
        group = groups.setdefault(event["shot_id"], {})
        if event["event_type"] in group:
            raise ValueError("A reference shot must not contain duplicate event types")
        group[event["event_type"]] = event
    rows = []
    for shot_id, group in sorted(groups.items(), key=lambda item: min(e["frame"] for e in item[1].values())):
        contact, impact = group.get("contact"), group.get("wall_impact")
        if contact is None:
            raise ValueError("Reference wall event has no contact with the same shot_id")
        gap = impact["frame"] - contact["frame"] if impact else None
        if gap is not None and gap <= 0:
            raise ValueError("Reference wall event must follow its contact")
        certain = contact["certainty"] == "certain" and impact is not None and impact["certainty"] == "certain"
        eligible = certain and lower <= gap <= upper
        flight = gap / fps if gap is not None else None
        uv = None
        location = "no_wall_event"
        if impact:
            point = impact["image_point"]
            if point is not None:
                image = (point["x_normalized"] * calibration["frame_width"],
                         point["y_normalized"] * calibration["frame_height"])
                uv = list(wall.image_to_wall(image)) if wall.contains(image) else None
                location = "inside_calibration" if uv is not None else "outside_calibration"
            else:
                location = "outside_calibration" if "outside" in impact.get("notes", "").lower() else "location_not_labeled"
        rows.append({"shot_id": shot_id, "number": len(rows)+1, "stroke": contact["stroke"],
                     "contact_frame": contact["frame"], "wall_frame": impact["frame"] if impact else None,
                     "gap_frames": gap, "flight_seconds": flight,
                     "estimated_speed_kmh": distance / flight * 3.6 if eligible else None,
                     "wall_uv": uv, "location_status": location, "within_window": eligible})
    return {"session_id": labels["session_id"], "fps": fps, "distance_m": distance,
            "minimum_gap_frames": lower, "maximum_gap_frames": upper, "rows": rows,
            "source": "manual_reference_shot_id_not_automatic_pairing", "labels_status": labels["status"]}


def load_reference_pairs(root: Path, config: dict) -> dict:
    payloads = []
    for name in ("annotations", "calibration"):
        raw = (root / config[name]).read_bytes()
        if hashlib.sha256(raw).hexdigest().upper() != config[f"{name}_sha256"]:
            raise ValueError("Pairing reference input hash mismatch")
        payloads.append(json.loads(raw))
    return reference_pairs(*payloads)


def esc(value) -> str:
    return html.escape(str(value).replace("—", "-").replace("–", "-"))


def _build_pairing_panel(data: dict, *, hidden: bool = False) -> str:
    session_id = data["session_id"]
    all_rows = data["rows"]
    pairs = [row for row in all_rows if row["estimated_speed_kmh"] is not None]
    rows, markers, slots = [], [], []
    fastest = max(pairs, key=lambda row: row["estimated_speed_kmh"])["shot_id"] if pairs else None
    max_speed = max((row["estimated_speed_kmh"] for row in pairs), default=20.0)
    speed_ceil = max(20, int(math.ceil(max_speed / 10.0) * 10))
    n_total = max(1, len(all_rows))
    plot_left, plot_right = 56.0, 520.0
    step_x = (plot_right - plot_left) / n_total
    bar_w = max(8.0, min(34.0, step_x * 0.56))
    axis_y = 148.0
    up_span, down_span = 112.0, 92.0
    dense_cls = " pair-mirror--dense" if n_total > 12 else ""

    for index, row in enumerate(all_rows):
        number, shot = row["number"], row["shot_id"]
        pair_key = f"{session_id}:{shot}"
        valid = row["estimated_speed_kmh"] is not None
        stroke = row["stroke"].capitalize() if row["stroke"] != "abstain" else "Abstain"
        stroke_mod = (
            "pair-stroke--forehand" if stroke.lower() == "forehand"
            else "pair-stroke--backhand" if stroke.lower() == "backhand"
            else "pair-stroke--abstain"
        )
        uv = row["wall_uv"]
        location = (f'({uv[0]:.3f}, {uv[1]:.3f})' if uv else
                    'מחוץ לכיול; ללא נקודה' if row["location_status"] == 'outside_calibration'
                    else 'אין פגיעת קיר' if row["wall_frame"] is None else 'לא תויג מיקום')
        speed = f'{row["estimated_speed_kmh"]:.2f}' if valid else '-'
        flight_short = f'{row["flight_seconds"]:.3f} s' if row["flight_seconds"] is not None else '-'
        gap_text = f'{row["gap_frames"]} פריימים' if row["gap_frames"] is not None else 'אין פגיעת קיר ודאית'
        frames_flow = (
            f'<span><bdi dir="ltr">{row["contact_frame"]}</bdi></span>'
            '<span>&larr;</span>'
            f'<span><bdi dir="ltr">{row["wall_frame"]}</bdi></span>'
            if row["wall_frame"] is not None
            else f'<span><bdi dir="ltr">{row["contact_frame"]}</bdi></span><span>&larr;</span><span>ללא קיר</span>'
        )

        badge = '<small class="pair-fastest">מרבי בסשן</small>' if shot == fastest else ''
        speed_cell = (
            f'<strong class="pair-speed-num"><bdi dir="ltr">{esc(speed)}</bdi> קמ״ש</strong>'
            f'<small class="pair-meta-sub"><bdi dir="ltr">Δt = {esc(flight_short)}</bdi></small>{badge}'
            if valid else
            '<span class="pair-unpaired-tag">ללא חישוב</span>'
            '<small class="pair-meta-sub">ללא קיר ודאי</small>'
        )
        frames_cell = (
            f'<span class="pair-frames-flow">{frames_flow}</span>'
            f'<small class="pair-meta-sub">{esc(gap_text)}</small>'
        )
        rows.append(
            f'<tr data-pair-id="{esc(pair_key)}"><th scope="row">'
            f'<div class="pair-id-cell"><button type="button" '
            f'data-select-pair="{esc(pair_key)}" '
            f'aria-pressed="false">{"זוג" if valid else "מגע"} {number}</button>'
            f'<span class="pair-stroke {stroke_mod}"><bdi dir="ltr">{esc(stroke)}</bdi></span></div></th>'
            f'<td>{frames_cell}</td>'
            f'<td>{speed_cell}</td>'
            f'<td><bdi dir="ltr" class="pair-loc-cell">{esc(location)}</bdi></td></tr>'
        )

        x = plot_left + (index + 0.5) * step_x
        band_w = max(12.0, step_x * 0.86)
        label_cls = " pair-slot--fastest" if shot == fastest else ""
        axis_label_y = axis_y + down_span + 18.0
        if valid:
            speed_h = min(1.0, row["estimated_speed_kmh"] / speed_ceil) * up_span
            time_h = min(1.0, row["flight_seconds"] / 1.5) * down_span
            speed_y = axis_y - speed_h
            slot_title = f'Pair {number}: {speed} km/h, dt={row["flight_seconds"]:.3f}s'
            slots.append(
                f'<g class="pair-slot{label_cls}" data-pair-id="{esc(pair_key)}" tabindex="0" role="button" aria-label="{esc(slot_title)}">'
                f'<title>{esc(slot_title)}</title>'
                f'<rect class="pair-slot-bg" x="{x - band_w / 2:.2f}" y="22" width="{band_w:.2f}" height="{axis_y + down_span - 14:.2f}" rx="6"/>'
                f'<rect class="pair-speed-bar" x="{x - bar_w / 2:.2f}" y="{speed_y:.2f}" width="{bar_w:.2f}" height="{speed_h:.2f}" rx="3"/>'
                f'<text class="pair-bar-val pair-bar-val--speed" x="{x:.2f}" y="{speed_y - 6:.2f}" text-anchor="middle">{speed}</text>'
                f'<rect class="pair-time-bar" x="{x - bar_w / 2:.2f}" y="{axis_y:.2f}" width="{bar_w:.2f}" height="{time_h:.2f}" rx="3"/>'
                f'<text class="pair-bar-val pair-bar-val--time" x="{x:.2f}" y="{axis_y + time_h + 11:.2f}" text-anchor="middle">{row["flight_seconds"]:.2f}s</text>'
                f'<text class="pair-axis-label" x="{x:.2f}" y="{axis_label_y:.2f}" text-anchor="middle">#{number}</text></g>'
            )
        else:
            slot_title = f'Contact {number}: no speed pair'
            slots.append(
                f'<g class="pair-slot pair-slot--empty" data-pair-id="{esc(pair_key)}" tabindex="0" role="button" aria-label="{esc(slot_title)}">'
                f'<title>{esc(slot_title)}</title>'
                f'<rect class="pair-slot-bg" x="{x - band_w / 2:.2f}" y="22" width="{band_w:.2f}" height="{axis_y + down_span - 14:.2f}" rx="6"/>'
                f'<line x1="{x - bar_w / 2:.2f}" y1="{axis_y:.2f}" x2="{x + bar_w / 2:.2f}" y2="{axis_y:.2f}" stroke="#94a3b8" stroke-width="2" stroke-dasharray="3,2"/>'
                f'<text class="pair-axis-label" x="{x:.2f}" y="{axis_label_y:.2f}" text-anchor="middle">#{number}</text></g>'
            )

        if uv is not None:
            mx, my = 70 + 540 * uv[0], 34 + 180 * uv[1]
            markers.append(
                f'<g class="pair-wall-marker" data-pair-id="{esc(pair_key)}" tabindex="0" role="button" '
                f'aria-label="Pair {number}: u={uv[0]:.3f}, v={uv[1]:.3f}">'
                f'<title>Pair {number}: u={uv[0]:.3f}, v={uv[1]:.3f}</title>'
                f'<circle class="pair-wall-halo" cx="{mx:.2f}" cy="{my:.2f}" r="20" fill="rgba(16, 185, 129, 0.24)"/>'
                f'<circle class="pair-wall-point" cx="{mx:.2f}" cy="{my:.2f}" r="14" fill="#10b981" stroke="white" stroke-width="2.5"/>'
                f'<text x="{mx:.2f}" y="{my + 4.5:.2f}" fill="white" text-anchor="middle">{number}</text></g>'
            )

    speed_guides = ''.join(
        f'<line x1="{plot_left - 6:.1f}" y1="{axis_y - ratio * up_span:.2f}" x2="{plot_right + 4:.1f}" y2="{axis_y - ratio * up_span:.2f}" '
        'stroke="currentColor" stroke-dasharray="3,3" opacity=".15"/>'
        f'<text class="pair-axis-tick" x="{plot_left - 10:.1f}" y="{axis_y - ratio * up_span + 4:.2f}" text-anchor="end">{round(ratio * speed_ceil)}</text>'
        for ratio in (0.5, 1.0)
    )
    time_guides = ''.join(
        f'<line x1="{plot_left - 6:.1f}" y1="{axis_y + ratio * down_span:.2f}" x2="{plot_right + 4:.1f}" y2="{axis_y + ratio * down_span:.2f}" '
        'stroke="currentColor" stroke-dasharray="3,3" opacity=".15"/>'
        f'<text class="pair-axis-tick" x="{plot_left - 10:.1f}" y="{axis_y + ratio * down_span + 4:.2f}" text-anchor="end">{ratio * 1.5:.2f}s</text>'
        for ratio in (0.5, 1.0)
    )
    center_axis = (
        f'<line x1="{plot_left - 6:.1f}" y1="{axis_y:.2f}" x2="{plot_right + 4:.1f}" y2="{axis_y:.2f}" stroke="currentColor" opacity=".45" stroke-width="1.25"/>'
        f'<text class="pair-axis-tick" x="{plot_left - 10:.1f}" y="{axis_y + 4:.2f}" text-anchor="end">0</text>'
    )
    hidden_attr = " hidden" if hidden else ""
    mapped_count = len(markers)
    return (
        f'<div class="pair-session-panel" data-pair-session-id="{esc(session_id)}"{hidden_attr} role="region" aria-label="זיווג חבטה וקיר עבור {esc(session_id)}">'
        '<div class="pair-workspace">'
        '<div class="pair-master-pane">'
        '<div class="review-table-block review-table-scroll pair-table-scroll" tabindex="0" role="region" aria-label="זוגות חבטה וקיר לפי תיוג">'
        '<table class="review-table pair-table"><caption>Reference contact and wall pairs</caption><thead><tr>'
        '<th scope="col">זוג / חבטה</th><th scope="col">מגע &larr; קיר</th>'
        '<th scope="col">זמן מעוף &larr; מהירות</th><th scope="col">מיקום בקיר</th>'
        '</tr></thead><tbody>' + ''.join(rows) + '</tbody></table></div></div>'
        f'<article class="pair-visual-card pair-mirror-card{dense_cls}"><h3>קשר זמן המעוף &harr; מהירות המשוערת בכל זוג</h3>'
        '<div class="pair-chart-legend">'
        '<span class="pair-legend-speed">■ למעלה: מהירות משוערת (km/h)</span>'
        '<span class="pair-legend-time">■ למטה: זמן מעוף Δt (s)</span>'
        '<span class="pair-legend-hint">ככל שעמודת הזמן קצרה יותר &larr; המהירות גבוהה יותר</span>'
        '</div>'
        f'<svg viewBox="0 0 540 278" role="img" aria-label="גרף מראה של מהירות מול זמן מעוף בכל זוגות {esc(session_id)}" dir="ltr">'
        '<text class="pair-axis-unit" x="14" y="18">↑ km/h</text>'
        '<text class="pair-axis-unit" x="14" y="256">↓ Δt (s)</text>'
        + speed_guides + time_guides + center_axis + ''.join(slots) +
        '</svg></article>'
        '</div>'
        '<article class="pair-visual-card pair-wall-card"><h3>מפת פגיעות בקיר · Normalized Wall</h3>'
        f'<p>מוצגות {mapped_count} פגיעות בתוך אזור הכיול. לחיצה על נקודה בוחרת את הזוג התואם בטבלה.</p>'
        f'<svg viewBox="0 0 680 250" role="img" aria-label="מיקומי פגיעות הקיר של {esc(session_id)} בקואורדינטות מנורמלות" dir="ltr">'
        '<rect x="70" y="34" width="540" height="180" rx="14" fill="#0f172a" stroke="#334155" stroke-width="1.5"/>'
        '<path d="M340 34V214 M70 124H610" stroke="#475569" stroke-width="1" opacity=".45"/>'
        '<line x1="70" y1="169" x2="610" y2="169" stroke="#94a3b8" stroke-width="1.5" stroke-dasharray="6,4" opacity=".65"/>'
        '<text class="pair-wall-coord" x="70" y="21">(u=0, v=0) TL</text><text class="pair-wall-coord" x="610" y="21" text-anchor="end">(u=1, v=0) TR</text>'
        '<text class="pair-wall-coord" x="70" y="236">(u=0, v=1) BL</text><text class="pair-wall-coord" x="610" y="236" text-anchor="end">(u=1, v=1) BR</text>'
        + ''.join(markers) + '</svg></article>'
        '</div>'
    )


def _build_context_line(data: dict, *, hidden: bool = False) -> str:
    session_id = data["session_id"]
    all_rows = data["rows"]
    pairs = [row for row in all_rows if row["estimated_speed_kmh"] is not None]
    mapped_count = sum(1 for row in all_rows if row["wall_uv"] is not None)
    hidden_attr = " hidden" if hidden else ""
    return (
        f'<p class="pair-context-line" data-pair-context-id="{esc(session_id)}"{hidden_attr}>'
        f'הזוגות משויכים לפי <bdi dir="ltr">shot_id</bdi> ב־<bdi dir="ltr">{esc(session_id)}</bdi> · '
        f'מרחק ידני לקיר: <strong>{data["distance_m"]:.1f} מטר</strong> · קצב: <bdi dir="ltr">{data["fps"]:g} FPS</bdi> · '
        f'זוגות עם מהירות חוקית: <strong>{len(pairs)} מתוך {len(all_rows)}</strong> ({mapped_count} ממופים בקיר). '
        'לחיצה על שורה בטבלה או על עמודה בגרף מסנכרנת את החישוב, העמודה והפגיעה בקיר זה לצד זה.</p>'
    )


def build_pairing_section(root: Path, config: dict) -> str:
    session_configs = config.get("sessions") or [{
        "session_id": "session01",
        "label": "session01 · Train",
        "state": "available",
        "annotations": config["annotations"],
        "annotations_sha256": config["annotations_sha256"],
        "calibration": config["calibration"],
        "calibration_sha256": config["calibration_sha256"],
    }]
    default_sid = config.get("default_session_id", session_configs[0]["session_id"])
    options = []
    contexts = []
    panels = []
    summary_rows = []
    for item in session_configs:
        sid = item["session_id"]
        label = item.get("label", sid)
        is_default = sid == default_sid
        hidden_attr = "" if is_default else " hidden"
        options.append(
            f'<option value="{esc(sid)}"' + (' selected' if is_default else '') + f'>{esc(label)}</option>'
        )
        if item.get("state") == "available":
            data = load_reference_pairs(root, item)
            contexts.append(_build_context_line(data, hidden=not is_default))
            panels.append(_build_pairing_panel(data, hidden=not is_default))
            valid_rows = [r for r in data["rows"] if r["estimated_speed_kmh"] is not None]
            mapped_rows = [r for r in data["rows"] if r["wall_uv"] is not None]
            unpaired_rows = len(data["rows"]) - len(valid_rows)
            mean_flight = sum(r["flight_seconds"] for r in valid_rows) / len(valid_rows) if valid_rows else 0.0
            mean_speed = sum(r["estimated_speed_kmh"] for r in valid_rows) / len(valid_rows) if valid_rows else 0.0
            max_speed = max((r["estimated_speed_kmh"] for r in valid_rows), default=0.0)
            summary_rows.append(
                f'<tr><th scope="row"><bdi dir="ltr">{esc(label)}</bdi></th>'
                f'<td><bdi dir="ltr">{data["distance_m"]:.1f} m</bdi></td>'
                f'<td>{len(data["rows"])}</td>'
                f'<td>{len(valid_rows)}</td>'
                f'<td>{unpaired_rows}</td>'
                f'<td>{len(mapped_rows)}</td>'
                f'<td><bdi dir="ltr">{mean_flight:.3f} s</bdi></td>'
                f'<td><bdi dir="ltr">{mean_speed:.2f} km/h</bdi></td>'
                f'<td><bdi dir="ltr">{max_speed:.2f} km/h</bdi></td></tr>'
            )
        else:
            msg = item.get("message", "סשן זה נעול וללא תיוג זוגות ייחוס.")
            contexts.append(
                f'<p class="pair-context-line" data-pair-context-id="{esc(sid)}"{hidden_attr}>'
                f'<strong dir="ltr">{esc(label)}</strong> · {esc(msg)}</p>'
            )
            panels.append(
                f'<div class="pair-session-panel" data-pair-session-id="{esc(sid)}"{hidden_attr} role="region" aria-label="זיווג חבטה וקיר עבור {esc(sid)}">'
                '<div class="event-timeline-empty"><div>'
                f'<strong dir="ltr">{esc(label)}</strong><p>{esc(msg)}</p></div></div></div>'
            )
            summary_rows.append(
                f'<tr><th scope="row"><bdi dir="ltr">{esc(label)}</bdi></th>'
                '<td>-</td><td>בדיקה סופית נעולה</td><td>-</td><td>-</td><td>-</td><td>-</td><td>-</td><td>-</td></tr>'
            )
    summary_table = (
        '<div class="review-table-block review-table-scroll" tabindex="0" role="region" aria-label="סיכום זיווג חבטה וקיר לפי סשן">'
        '<table class="review-table" id="pairing-session-summary">'
        '<caption>סיכום זיווג חבטה-קיר ומהירות משוערת לפי סשן (לפי תיוג ידני)</caption>'
        '<thead><tr><th scope="col">סשן</th><th scope="col">מרחק לקיר</th><th scope="col">סה״כ חבטות (Shots)</th>'
        '<th scope="col">זוגות תקפים למהירות</th><th scope="col">ללא קיר ודאי / מחוץ לחלון</th>'
        '<th scope="col">ממופים ב־Wall ROI</th><th scope="col">זמן מעוף ממוצע</th>'
        '<th scope="col">מהירות ממוצעת</th><th scope="col">מהירות מרבית</th></tr></thead>'
        '<tbody>' + ''.join(summary_rows) + '</tbody></table></div>'
    )
    summary_dialog = (
        '<p class="error-review-trigger pair-summary-trigger">'
        '<a href="#pairing-session-summary-dialog" id="pairing-session-summary-link" '
        'aria-haspopup="dialog" aria-controls="pairing-session-summary-dialog">'
        'פתיחת תצוגת ייחוס לפי תיוג · סיכום לפי סשן</a></p>'
        '<dialog class="error-review-dialog test-review" id="pairing-session-summary-dialog" '
        'aria-labelledby="pairing-session-summary-title" dir="rtl">'
        '<header><h3 id="pairing-session-summary-title">תצוגת ייחוס לפי תיוג ידני בכל הסשנים</h3>'
        '<button type="button" data-close-pairing-summary autofocus>סגירה ×</button></header>'
        '<p class="review-intro">סיכום ייחוס חבטה-קיר ומהירות משוערת לפי התיוג הידני (<bdi dir="ltr">shot_id</bdi>). הזיווג האוטומטי מומש ונמדד ב־<bdi dir="ltr">analytics/pairing.py</bdi>.</p>'
        + summary_table +
        '<p class="review-scroll-hint">אפשר לגלול את טבלת המספרים הצידה כדי לראות את כל ההשוואה.</p>'
        '</dialog>'
    )
    return (
        '<section class="section-card pair-section test-review" id="event-pairing" aria-labelledby="event-pairing-title" dir="rtl">'
        '<div class="section-header"><span class="section-step-num">09 · זיווג חבטה וקיר</span>'
        '<h2 id="event-pairing-title">זיווג חבטה-קיר, זמן מעוף ומהירות משוערת</h2>'
        '<p>שיוך אירועי מגע ופגיעה בקיר לפי תיוג ידני, מדידת זמן מעוף ואומדן מהירות כדור משוערת.</p></div>'
        '<div class="pair-head-bar">'
        '<div class="pair-context-stack">' + ''.join(contexts) + '</div>'
        '<div class="event-timeline-picker pair-session-picker">'
        f'<select id="pair-session-select" aria-label="סרטון להצגה מפורטת" dir="ltr">{"".join(options)}</select>'
        '</div></div>'
        + summary_dialog
        + ''.join(panels) +
        '<p class="review-limit">החישוב הוא מרחק לקיר חלקי זמן המעוף, כפול 3.6. זהו אומדן ממוצע על בסיס מרחק ידני קבוע לכל סשן, '
        'ולא מהירות רגעית או מדידה תלת־ממדית. חבטות ללא פגיעת קיר ודאית (כגון פגיעת רצפה ב־session01 או פגיעה מחוץ לפריים ב־session02) אינן מקבלות מהירות. '
        'התיוגים עדיין draft וביקורת מלאה פתוחה.</p></section>'
    ).replace('–', '-').replace('—', '-')


PAIRING_CSS = """
#event-pairing { margin-block: 1.5rem; --review-head: rgba(5, 150, 105, 0.10); }
#event-pairing .pair-head-bar { display: flex; align-items: flex-start; justify-content: space-between; gap: 1rem; flex-wrap: wrap; margin-bottom: .5rem; }
#event-pairing .pair-context-stack { flex: 1 1 360px; min-width: 0; }
#event-pairing .pair-context-line { margin: 0; font-size: .82rem; color: var(--review-muted); line-height: 1.7; }
#event-pairing .pair-context-line[hidden],
#event-pairing .pair-session-panel[hidden] { display: none; }
#event-pairing .pair-session-picker { flex-shrink: 0; }
#event-pairing .pair-summary-trigger { margin: .45rem 0 1.05rem; }
#event-pairing .pair-workspace { display: grid; grid-template-columns: minmax(0, 1fr) minmax(0, 1fr); gap: 1rem; align-items: stretch; margin-bottom: 1rem; }
#event-pairing .pair-master-pane { min-width: 0; display: flex; }
#event-pairing .pair-table-scroll { width: 100%; max-height: 416px; overflow-y: auto; overscroll-behavior: contain; margin: 0; border-radius: 14px; border: 1px solid var(--review-line, #e2e8f0); background: var(--review-surface, #fff); box-shadow: 0 1px 3px rgba(15, 23, 42, 0.04); }
#event-pairing .pair-table { min-width: 0; width: 100%; }
#event-pairing .pair-table thead th { position: sticky; top: 0; z-index: 2; padding: .62rem .55rem; font-size: .72rem; text-align: center; background: var(--bg-subtle, #f1f5f9); color: var(--text-secondary, #475569); border-bottom: 1px solid var(--review-line, #e2e8f0); }
#event-pairing .pair-table tbody th,
#event-pairing .pair-table tbody td { padding: .62rem .55rem; vertical-align: middle; font-size: .78rem; line-height: 1.45; text-align: center; }
#event-pairing .pair-id-cell { display: flex; flex-direction: column; align-items: center; gap: .25rem; }
#event-pairing .pair-frames-flow { display: inline-flex; align-items: center; justify-content: center; gap: .35rem; font-family: 'JetBrains Mono', Consolas, monospace; font-weight: 700; font-size: .78rem; white-space: nowrap; color: var(--review-ink); }
#event-pairing .pair-speed-num { display: block; font-size: .84rem; font-weight: 800; color: var(--review-ink); white-space: nowrap; }
#event-pairing .pair-unpaired-tag { display: inline-block; font-size: .74rem; color: var(--review-muted); font-weight: 700; }
#event-pairing .pair-meta-sub { display: block; margin-top: .12rem; font-size: .69rem; color: var(--review-muted); white-space: nowrap; }
#event-pairing .pair-loc-cell { font-family: 'JetBrains Mono', Consolas, monospace; font-size: .72rem; color: var(--review-muted); }
#event-pairing .pair-table tbody tr[data-pair-id] { cursor: pointer; transition: background-color .15s ease; }
#event-pairing .pair-table tbody tr[data-pair-id]:hover > * { background: var(--bg-subtle, rgba(148, 163, 184, 0.08)); }
#event-pairing .pair-table tbody tr.pair-selected > * { background: var(--review-head) !important; }
#event-pairing .pair-table tbody tr.pair-selected > th:first-child { box-shadow: inset -3px 0 0 var(--court-emerald, #059669); }
#event-pairing .pair-table button { font: inherit; font-size: .75rem; font-weight: 700; color: var(--court-emerald-dark, #047857); background: var(--review-surface, #fff); border: 1px solid rgba(5, 150, 105, 0.35); border-radius: 8px; padding: .24rem .68rem; cursor: pointer; white-space: nowrap; transition: all .15s ease; }
#event-pairing .pair-table button:hover { border-color: var(--court-emerald, #059669); background: rgba(5, 150, 105, 0.08); }
#event-pairing .pair-table tr.pair-selected button,
#event-pairing .pair-table button[aria-pressed="true"] { background: var(--court-emerald, #059669); color: #fff; border-color: var(--court-emerald-dark, #047857); box-shadow: 0 2px 6px rgba(5, 150, 105, 0.22); }
#event-pairing .pair-table button:focus-visible { outline: 2px solid var(--review-accent); outline-offset: 3px; }
#event-pairing .pair-stroke { display: inline-block; font-size: .68rem; font-weight: 700; color: var(--text-secondary, #475569); }
#event-pairing .pair-stroke--forehand { color: var(--court-emerald-dark, #047857); }
#event-pairing .pair-stroke--backhand { color: var(--sky-blue, #0284c7); }
#event-pairing .pair-fastest { display: block; margin-top: .15rem; color: var(--court-emerald-dark, #047857); font-size: .66rem; font-weight: 700; }
#event-pairing .pair-visual-card { border: 1px solid var(--review-line, #e2e8f0); border-radius: 14px; padding: 1rem 1.15rem; margin: 0; min-width: 0; background: var(--review-surface, #fff); box-shadow: 0 1px 3px rgba(15, 23, 42, 0.04); display: flex; flex-direction: column; justify-content: space-between; }
#event-pairing .pair-wall-card { width: 100%; margin-bottom: 1rem; }
#event-pairing .pair-wall-card svg { max-width: 920px; margin-inline: auto; }
#event-pairing h3 { font-size: .96rem; font-weight: 800; margin: 0 0 .45rem; }
#event-pairing .pair-visual-card p { font-size: .78rem; color: var(--review-muted); line-height: 1.55; margin: 0 0 .65rem; }
#event-pairing svg { width: 100%; height: auto; display: block; color: var(--review-ink); direction: ltr; }
#event-pairing svg text { font-family: 'JetBrains Mono', Consolas, monospace; font-size: 11px; font-weight: 600; fill: currentColor; direction: ltr; unicode-bidi: isolate; }
#event-pairing svg text.pair-axis-unit,
#event-pairing svg text.pair-axis-tick,
#event-pairing svg text.pair-wall-coord { fill: var(--text-muted, #64748b); font-size: 10px; font-weight: 500; }
#event-pairing svg text.pair-bar-val { font-weight: 700; font-size: 10px; fill: var(--text-primary, currentColor); transition: opacity .15s ease; }
#event-pairing .pair-mirror--dense svg text.pair-bar-val { opacity: 0; }
#event-pairing .pair-mirror--dense g.pair-selected text.pair-bar-val,
#event-pairing .pair-mirror--dense g.pair-slot:hover text.pair-bar-val,
#event-pairing .pair-mirror--dense g.pair-slot--fastest text.pair-bar-val--speed { opacity: 1; }
#event-pairing .pair-slot { cursor: pointer; }
#event-pairing .pair-slot-bg { fill: transparent; transition: fill .15s ease; }
#event-pairing .pair-slot:hover .pair-slot-bg { fill: rgba(148, 163, 184, 0.14); }
#event-pairing .pair-speed-bar { fill: #059669; transition: fill .15s ease; }
#event-pairing .pair-time-bar { fill: #d97706; opacity: .82; transition: fill .15s ease, opacity .15s ease; }
#event-pairing g.pair-selected .pair-slot-bg { fill: rgba(2, 132, 199, 0.12); stroke: #0284c7; stroke-width: 1.25; }
#event-pairing g.pair-selected .pair-speed-bar { fill: #0284c7; }
#event-pairing g.pair-selected .pair-time-bar { fill: #0284c7; opacity: .68; }
#event-pairing g.pair-selected .pair-axis-label { fill: #0284c7; font-weight: 800; }
#event-pairing .pair-wall-marker { cursor: pointer; }
#event-pairing .pair-wall-point + text { fill: white; font-weight: 800; font-size: 11px; }
#event-pairing .pair-wall-halo { opacity: 0; transition: opacity .2s ease; }
#event-pairing .pair-chart-legend { display: flex; flex-wrap: wrap; gap: .35rem .9rem; font-size: .74rem; font-weight: 600; margin-bottom: .5rem; }
#event-pairing .pair-legend-speed { color: #059669; }
#event-pairing .pair-legend-time { color: #d97706; }
#event-pairing .pair-legend-hint { flex-basis: 100%; color: var(--review-muted); font-weight: 500; font-size: .73rem; }
#event-pairing g.pair-selected .pair-wall-halo { opacity: 1; }
#event-pairing g.pair-selected .pair-wall-point { stroke: #38bdf8; stroke-width: 3.5px; }
@media(max-width:1020px) {
  #event-pairing .pair-workspace { grid-template-columns: minmax(0, 1fr); }
  #event-pairing .pair-table-scroll { max-height: 380px; }
}
@media print {
  #event-pairing .pair-workspace { grid-template-columns: minmax(0, 1fr); }
  #event-pairing .pair-table-scroll { max-height: none; overflow: visible; }
  #event-pairing .pair-visual-card { break-inside: avoid; }
}
"""

PAIRING_JS = """
(() => {
  const section = document.getElementById('event-pairing');
  if (!section) return;
  const panels = [...section.querySelectorAll('.pair-session-panel')];
  const contexts = [...section.querySelectorAll('[data-pair-context-id]')];
  panels.forEach(panel => {
    const buttons = [...panel.querySelectorAll('[data-select-pair]')];
    function select(button, { scrollRow = false } = {}) {
      const id = button.dataset.selectPair;
      panel.querySelectorAll('[data-pair-id]').forEach(el => el.classList.toggle('pair-selected', el.dataset.pairId === id));
      buttons.forEach(el => el.setAttribute('aria-pressed', String(el === button)));
      if (scrollRow) {
        const row = button.closest('tr[data-pair-id]');
        if (row) row.scrollIntoView({ block: 'nearest', behavior: 'smooth' });
      }
    }
    buttons.forEach(button => {
      button.addEventListener('click', e => { e.stopPropagation(); select(button); });
      const row = button.closest('tr[data-pair-id]');
      if (row) {
        row.addEventListener('click', () => select(button));
      }
    });
    panel.querySelectorAll('svg [data-pair-id]').forEach(el => {
      const trigger = () => {
        const btn = buttons.find(b => b.dataset.selectPair === el.dataset.pairId);
        if (btn) select(btn, { scrollRow: true });
      };
      el.addEventListener('click', trigger);
      el.addEventListener('keydown', e => {
        if (e.key === 'Enter' || e.key === ' ') { e.preventDefault(); trigger(); }
      });
    });
    if (buttons[0]) select(buttons[0]);
  });
  const selectEl = section.querySelector('#pair-session-select');
  if (selectEl && !selectEl.dataset.bound) {
    selectEl.dataset.bound = 'true';
    selectEl.addEventListener('change', () => {
      panels.forEach(panel => { panel.hidden = panel.dataset.pairSessionId !== selectEl.value; });
      contexts.forEach(ctx => { ctx.hidden = ctx.dataset.pairContextId !== selectEl.value; });
    });
  }
  const summaryLink = document.getElementById('pairing-session-summary-link');
  const summaryDialog = document.getElementById('pairing-session-summary-dialog');
  if (summaryLink && summaryDialog && !summaryLink.dataset.bound) {
    summaryLink.dataset.bound = 'true';
    summaryLink.addEventListener('click', event => { event.preventDefault(); summaryDialog.showModal(); });
    summaryDialog.querySelector('[data-close-pairing-summary]').addEventListener('click', () => summaryDialog.close());
    summaryDialog.addEventListener('close', () => summaryLink.focus());
    summaryDialog.addEventListener('click', event => {
      if (event.target !== summaryDialog) return;
      const box = summaryDialog.getBoundingClientRect();
      if (event.clientX < box.left || event.clientX > box.right || event.clientY < box.top || event.clientY > box.bottom) {
        summaryDialog.close();
      }
    });
  }
})();
"""
