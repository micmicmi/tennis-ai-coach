# מטרת הקובץ: רינדור וידאו עם שכבות חזותיות, נתוני אירועים ולוח תוצאות.
"""Overlay rendering and synchronized square coach frame composition."""

from __future__ import annotations

import itertools
import math
from collections.abc import Mapping, Sequence
from typing import Any

import cv2
import numpy as np

from tennis_ai_coach.calibration import WallHomography
from tennis_ai_coach.pose import PoseFrame
from tennis_ai_coach.pose.drawing import draw_pose

# Clean slate/emerald sports-tech palette matching the UI & process report.
INK = (26, 20, 15)
PANEL = (45, 36, 28)
PANEL_RAISED = (62, 50, 40)
LINE = (120, 108, 96)
TEXT = (248, 250, 252)
MUTED = (186, 198, 210)
EMERALD = (105, 150, 5)  # #059669 in BGR
SKY = (199, 132, 2)      # #0284c7 in BGR
AMBER = (6, 119, 217)    # #d97706 in BGR

CONTACT_BADGE_HOLD_FRAMES = 10
WALL_BADGE_HOLD_FRAMES = 12
IMPACT_PULSE_FRAMES = 10


def _valid_wall_xy(x: Any, y: Any) -> bool:
    """Check that wall coordinates are finite numbers within the normalized wall."""
    return (
        isinstance(x, (int, float))
        and isinstance(y, (int, float))
        and math.isfinite(x)
        and math.isfinite(y)
        and 0.0 <= x <= 1.0
        and 0.0 <= y <= 1.0
    )


def _valid_unpaired_walls(
    unpaired_walls: Sequence[Mapping[str, Any]],
    frame_index: int,
) -> list[dict[str, Any]]:
    """Select valid unpaired wall events visible by the current frame."""
    valid: list[dict[str, Any]] = []
    for item in unpaired_walls:
        if item.get("inside_wall") is False:
            continue
        wall_frame = item.get("wall_frame")
        if (
            isinstance(wall_frame, bool)
            or not isinstance(wall_frame, (int, float))
            or not math.isfinite(wall_frame)
            or wall_frame > frame_index
        ):
            continue
        uv = item.get("wall_uv")
        if not isinstance(uv, Sequence) or isinstance(uv, (str, bytes)) or len(uv) != 2:
            continue
        u, v = uv[0], uv[1]
        if not _valid_wall_xy(u, v):
            continue
        valid.append(
            {
                **item,
                "wall_frame": int(wall_frame),
                "wall_u": float(u),
                "wall_v": float(v),
            }
        )
    return valid


def _stroke_color(index: int) -> tuple[int, int, int]:
    """Choose a repeating color for a stroke index."""
    palette = (EMERALD, SKY, AMBER, (163, 190, 14), (229, 111, 48))
    return palette[index % len(palette)]


def _text(canvas: Any, text: Any, xy: tuple[int, int], scale: float = 0.5,
          color: tuple[int, int, int] = TEXT, thickness: int = 1) -> None:
    """Draw anti-aliased text on the provided canvas."""
    cv2.putText(canvas, str(text), xy, cv2.FONT_HERSHEY_SIMPLEX, scale, color, thickness, cv2.LINE_AA)


def _rounded_rect(canvas: Any, x0: int, y0: int, x1: int, y1: int,
                  color: tuple[int, int, int], radius: int = 12, thickness: int = -1) -> None:
    """Draw a rounded rectangle, clamping its radius to the available size."""
    radius = max(1, min(radius, (x1 - x0) // 2, (y1 - y0) // 2))
    cv2.rectangle(canvas, (x0 + radius, y0), (x1 - radius, y1), color, thickness, cv2.LINE_AA)
    cv2.rectangle(canvas, (x0, y0 + radius), (x1, y1 - radius), color, thickness, cv2.LINE_AA)
    for cx, cy in ((x0 + radius, y0 + radius), (x1 - radius, y0 + radius),
                   (x0 + radius, y1 - radius), (x1 - radius, y1 - radius)):
        cv2.circle(canvas, (cx, cy), radius, color, thickness, cv2.LINE_AA)


def _fit_into(frame: Any, width: int, height: int) -> np.ndarray:
    """Resize a frame to fit a canvas while preserving its aspect ratio."""
    h, w = frame.shape[:2]
    scale = min(width / max(w, 1), height / max(h, 1))
    new_w = max(1, round(w * scale))
    new_h = max(1, round(h * scale))
    resized = cv2.resize(frame, (new_w, new_h), interpolation=cv2.INTER_AREA)
    canvas = np.full((height, width, 3), 24, np.uint8)
    x = (width - new_w) // 2
    y = (height - new_h) // 2
    canvas[y : y + new_h, x : x + new_w] = resized
    return canvas


def draw_wall_polygon(frame: Any, points: Any) -> None:
    """Draw the calibrated wall outline on the frame in place."""
    pts = np.asarray(points, np.int32).reshape((-1, 1, 2))
    cv2.polylines(frame, [pts], True, (244, 216, 173), 2, cv2.LINE_AA)


def advance_ball_trail(
    trail: list[tuple[int, tuple[float, float]]], frame_index: int,
    point: tuple[float, float] | None, frame_size: tuple[int, int],
) -> None:
    """Keep a short, continuous observed path for display, without inventing links."""
    if point is None:
        if trail and frame_index - trail[-1][0] > 2:
            trail.clear()
        return
    if trail:
        previous_index, previous = trail[-1]
        gap = frame_index - previous_index
        bx, by = point[0] - previous[0], point[1] - previous[1]
        if gap > 2 or math.hypot(bx, by) > math.hypot(*frame_size) * 0.08 * gap:
            trail.clear()
        elif len(trail) >= 2:
            before = trail[-2][1]
            ax, ay = previous[0] - before[0], previous[1] - before[1]
            scale = math.hypot(ax, ay) * math.hypot(bx, by)
            if scale > 0 and (ax * bx + ay * by) / scale < -0.25:
                trail.clear()
    trail.append((frame_index, point))
    del trail[:-15]


def draw_ball_trail(frame: Any, trail: Sequence[tuple[float, float]], length: int = 15) -> None:
    """Draw the most recent ball positions and their connecting path."""
    pts = trail[-length:]
    for (x1, y1), (x2, y2) in itertools.pairwise(pts):
        cv2.line(frame, (round(x1), round(y1)), (round(x2), round(y2)), EMERALD, 2, cv2.LINE_AA)
    if pts:
        x, y = pts[-1]
        cv2.circle(frame, (round(x), round(y)), 6, EMERALD, 2, cv2.LINE_AA)


def _draw_pulse_ring(
    canvas: Any,
    center: tuple[int, int],
    base_radius: int,
    max_extra_radius: int,
    age: int,
    pulse_frames: int,
    color: tuple[int, int, int],
    *,
    clip_rect: tuple[int, int, int, int] | None = None,
) -> None:
    """Draw a fading expanding event ring, optionally clipped to a rectangle."""
    if pulse_frames <= 0 or not (0 <= age < pulse_frames):
        return
    progress = age / max(1, pulse_frames - 1)
    radius = round(base_radius + max_extra_radius * progress)
    alpha = 0.85 - 0.65 * progress
    thickness = 2 if age < 3 else 1

    h, w = canvas.shape[:2]
    cx, cy = center
    pad = base_radius + max_extra_radius + 4
    rx0, ry0, rx1, ry1 = clip_rect if clip_rect is not None else (0, 0, w, h)
    x0 = max(0, rx0, cx - pad)
    y0 = max(0, ry0, cy - pad)
    x1 = min(w, rx1, cx + pad + 1)
    y1 = min(h, ry1, cy + pad + 1)
    if x1 <= x0 or y1 <= y0:
        return

    roi = canvas[y0:y1, x0:x1]
    overlay = roi.copy()
    cv2.circle(overlay, (cx - x0, cy - y0), radius, color, thickness, cv2.LINE_AA)
    cv2.addWeighted(overlay, alpha, roi, 1.0 - alpha, 0.0, dst=roi)


def draw_wall_impacts(
    frame: Any,
    wall: WallHomography,
    shots: Sequence[Mapping[str, Any]],
    frame_index: int,
    *,
    pulse_frames: int = IMPACT_PULSE_FRAMES,
    unpaired_walls: Sequence[Mapping[str, Any]] = (),
) -> None:
    """Draw paired and unpaired wall events reached by the current frame."""
    h, w = frame.shape[:2]
    scale = max(1.0, min(3.5, max(h, w) / 640.0))
    unpaired_r = round(11 * scale)
    unpaired_pulse_extra = round(16 * scale)
    unpaired_dot_r = max(3, round(3 * scale))
    paired_r = round(14 * scale)
    paired_pulse_extra = round(18 * scale)
    border_thick = max(2, round(2 * scale))
    font_scale = 0.45 * scale
    font_thick = max(1, round(scale))

    for item in _valid_unpaired_walls(unpaired_walls, frame_index):
        ix, iy = wall.wall_to_image((item["wall_u"], item["wall_v"]))
        center = (round(ix), round(iy))
        age = frame_index - item["wall_frame"]
        if 0 <= age < pulse_frames:
            _draw_pulse_ring(frame, center, unpaired_r, unpaired_pulse_extra, age, pulse_frames, MUTED)
        cv2.circle(frame, center, unpaired_r, INK, -1, cv2.LINE_AA)
        cv2.circle(frame, center, unpaired_r, MUTED, border_thick, cv2.LINE_AA)
        cv2.circle(frame, center, unpaired_dot_r, MUTED, -1, cv2.LINE_AA)

    for idx, shot in enumerate(shots):
        impact_frame = shot.get("wall_impact_frame")
        if not isinstance(impact_frame, (int, float)) or impact_frame > frame_index:
            continue
        wx, wy = shot.get("wall_x"), shot.get("wall_y")
        if not _valid_wall_xy(wx, wy):
            continue
        ix, iy = wall.wall_to_image((float(wx), float(wy)))
        center = (round(ix), round(iy))
        stroke_id = int(shot.get("stroke_id", idx + 1))
        color = _stroke_color(stroke_id - 1)
        age = frame_index - int(impact_frame)
        if 0 <= age < pulse_frames:
            _draw_pulse_ring(frame, center, paired_r, paired_pulse_extra, age, pulse_frames, color)
        cv2.circle(frame, center, paired_r, INK, -1, cv2.LINE_AA)
        cv2.circle(frame, center, paired_r, color, border_thick, cv2.LINE_AA)
        label = str(stroke_id)
        (tw, th), _ = cv2.getTextSize(label, cv2.FONT_HERSHEY_SIMPLEX, font_scale, font_thick)
        _text(frame, label, (center[0] - tw // 2, center[1] + th // 2), font_scale, TEXT, font_thick)


def draw_event_badge(
    frame: Any,
    message: str,
    accent: tuple[int, int, int] = EMERALD,
    *,
    row: int = 0,
) -> None:
    """Draw a labeled event badge on the requested display row."""
    (width, _), _ = cv2.getTextSize(message, cv2.FONT_HERSHEY_SIMPLEX, 0.58, 1)
    x0 = 18
    y0 = min(max(18, frame.shape[0] - 52), 18 + max(0, row) * 42)
    x1 = min(frame.shape[1] - 18, x0 + width + 34)
    _rounded_rect(frame, x0, y0, x1, y0 + 34, INK, 9)
    cv2.rectangle(frame, (x0, y0 + 7), (x0 + 4, y0 + 27), accent, -1, cv2.LINE_AA)
    _text(frame, message, (x0 + 14, y0 + 23), 0.58, TEXT, 1)


def dashboard_events(
    shots: Sequence[Mapping[str, Any]], frame_index: int
) -> tuple[list[Mapping[str, Any]], list[Mapping[str, Any]], list[Mapping[str, Any]], float | None]:
    """Return only events already reached at `frame_index` without leaking future outcomes."""
    contacted = [
        s for s in shots
        if isinstance(s.get("contact_frame"), (int, float)) and s["contact_frame"] <= frame_index
    ]
    impacted = [
        s for s in contacted
        if isinstance(s.get("wall_impact_frame"), (int, float)) and s["wall_impact_frame"] <= frame_index
    ]
    # Only reached impacts may contribute placement or speed to the current frame.
    valid = [
        s for s in impacted
        if s.get("wall_impact_status") != "outside_calibrated_wall"
        and _valid_wall_xy(s.get("wall_x"), s.get("wall_y"))
    ]
    latest = max(contacted, key=lambda s: s["contact_frame"], default=None)
    current = None
    if latest is not None and any(s is latest for s in valid):
        value = latest.get("ball_speed_kmh")
        if isinstance(value, (int, float)) and 0 < value < 250:
            current = float(value)
    return contacted, impacted, valid, current


def render_annotated_frame(
    frame_bgr: Any,
    *,
    pose: PoseFrame | None,
    wall: WallHomography,
    shots: Sequence[Mapping[str, Any]],
    trail: Sequence[tuple[float, float]],
    contact_map: Mapping[int, Mapping[str, Any]],
    impact_map: Mapping[int, Mapping[str, Any]],
    frame_index: int,
    contact_badge_frames: int = CONTACT_BADGE_HOLD_FRAMES,
    wall_badge_frames: int = WALL_BADGE_HOLD_FRAMES,
    pulse_frames: int = IMPACT_PULSE_FRAMES,
    unpaired_walls: Sequence[Mapping[str, Any]] = (),
) -> Any:
    """Draw skeleton, calibrated wall ROI, ball trail, and event badges on one frame."""
    canvas = draw_pose(frame_bgr, pose) if pose is not None else frame_bgr.copy()
    draw_wall_polygon(canvas, wall.points)
    draw_wall_impacts(
        canvas,
        wall,
        shots,
        frame_index,
        pulse_frames=pulse_frames,
        unpaired_walls=unpaired_walls,
    )
    draw_ball_trail(canvas, trail)

    active_wall_frame = max(
        (f for f in impact_map if 0 <= frame_index - f < wall_badge_frames),
        default=None,
    )
    visible_unpaired = _valid_unpaired_walls(unpaired_walls, frame_index)
    active_unpaired_frame = max(
        (
            uw["wall_frame"]
            for uw in visible_unpaired
            if 0 <= frame_index - uw["wall_frame"] < wall_badge_frames
        ),
        default=None,
    )
    wall_badge_active = False
    if active_wall_frame is not None and (
        active_unpaired_frame is None or active_wall_frame >= active_unpaired_frame
    ):
        shot = impact_map[active_wall_frame]
        speed = shot.get("ball_speed_kmh")
        badge = f'WALL #{shot["stroke_id"]}  {speed:.0f} KM/H' if isinstance(speed, (int, float)) else f'WALL #{shot["stroke_id"]}'
        draw_event_badge(canvas, badge, SKY, row=0)
        wall_badge_active = True
    elif active_unpaired_frame is not None:
        draw_event_badge(canvas, "WALL HIT (UNPAIRED)", MUTED, row=0)
        wall_badge_active = True

    active_contact_frame = max(
        (f for f in contact_map if 0 <= frame_index - f < contact_badge_frames),
        default=None,
    )
    if active_contact_frame is not None:
        shot = contact_map[active_contact_frame]
        paired_wall = shot.get("wall_impact_frame")
        already_walled = isinstance(paired_wall, (int, float)) and paired_wall <= frame_index
        if not already_walled:
            contact_row = 1 if wall_badge_active else 0
            draw_event_badge(
                canvas,
                f'CONTACT #{shot["stroke_id"]} {str(shot["stroke_type"]).upper()}',
                EMERALD,
                row=contact_row,
            )
    return canvas


def render_dashboard_frame(
    frame: Any,
    shots: Sequence[Mapping[str, Any]],
    frame_index: int,
    total_frames: int,
    fps: float,
    output_size: int | None = None,
    *,
    unpaired_walls: Sequence[Mapping[str, Any]] = (),
) -> np.ndarray:
    """Compose a square synchronized player+telemetry frame."""
    source_w = frame.shape[1]
    size = int(output_size or max(720, min(1280, source_w)))
    size -= size % 2
    video_h = round(size * 2 / 3)
    dashboard_h = size - video_h
    canvas = np.full((size, size, 3), INK, np.uint8)
    canvas[:video_h] = _fit_into(frame, size, video_h)

    contacted, impacted, valid_impacts, current = dashboard_events(shots, frame_index)
    visible_unpaired = _valid_unpaired_walls(unpaired_walls, frame_index)
    forehands = sum(s.get("stroke_type") == "forehand" for s in contacted)
    backhands = sum(s.get("stroke_type") == "backhand" for s in contacted)
    speeds = [
        float(s["ball_speed_kmh"]) for s in valid_impacts
        if isinstance(s.get("ball_speed_kmh"), (int, float)) and 0 < s["ball_speed_kmh"] < 250
    ]
    peak = max(speeds) if speeds else None

    header_h = max(30, int(dashboard_h * 0.16))
    _text(canvas, "TENNIS AI COACH", (18, video_h + 22), 0.44, TEXT, 1)
    elapsed = frame_index / max(fps, 1.0)
    _text(canvas, f"{elapsed:05.1f}s", (size - 66, video_h + 22), 0.36, EMERALD, 1)

    row_top = video_h + header_h + 5
    row_bottom = video_h + int(dashboard_h * 0.54)
    third = size // 3
    gap = 6
    wall_subtitle = (
        f"walls: {len(impacted)} paired (+{len(visible_unpaired)})"
        if visible_unpaired
        else f"paired wall impacts: {len(impacted)}"
    )
    _draw_metric_box(
        canvas, 0, row_top, third - gap, row_bottom,
        "detected contacts", str(len(contacted)), wall_subtitle,
    )
    _draw_metric_box(
        canvas, third + gap, row_top, third * 2 - gap, row_bottom,
        "forehand / backhand", f"{forehands} / {backhands}",
    )
    detail = f"peak: {peak:.0f} km/h" if peak is not None else "peak: -- km/h"
    _draw_metric_box(
        canvas, third * 2 + gap, row_top, size, row_bottom,
        "estimated speed", f"{current:.0f} km/h" if current is not None else "--", detail,
    )

    graph_top = row_bottom + 6
    split = int(size * 0.56)
    _draw_speed_history(canvas, (0, graph_top, split - gap, size - 4), valid_impacts)
    _draw_shot_placement(
        canvas,
        (split + gap, graph_top, size - 1, size - 4),
        valid_impacts,
        frame_index=frame_index,
        unpaired_walls=unpaired_walls,
    )
    _text(canvas, f"{elapsed:05.1f}s", (size - 65, video_h - 12), 0.38, TEXT, 1)
    _text(canvas, f"frame {frame_index} / {max(total_frames - 1, 0)}", (size - 140, size - 8), 0.28, MUTED, 1)
    return canvas


def _draw_metric_box(
    canvas: Any, x0: int, y0: int, x1: int, y1: int,
    title: str, value: str, subtitle: str | None = None,
) -> None:
    """Draw a dashboard metric with an optional subtitle."""
    _rounded_rect(canvas, x0, y0, x1, y1, PANEL_RAISED, 10)
    pad = max(12, (x1 - x0) // 22)
    _text(canvas, title.upper(), (x0 + pad, y0 + 21), 0.34, MUTED, 1)
    value_scale = max(0.55, min(1.25, (x1 - x0) / 210.0))
    _text(canvas, value, (x0 + pad, y0 + 61), value_scale, TEXT, 2)
    if subtitle:
        _text(canvas, subtitle, (x0 + pad, y1 - 11), 0.31, MUTED, 1)


def _draw_speed_history(canvas: Any, rect: tuple[int, int, int, int], shots: Sequence[Mapping[str, Any]]) -> None:
    """Draw available paired-shot speed estimates as a bar chart."""
    x0, y0, x1, y1 = rect
    _rounded_rect(canvas, x0, y0, x1, y1, PANEL, 12)
    _text(canvas, "ESTIMATED SPEED HISTORY", (x0 + 12, y0 + 20), 0.34, MUTED, 1)
    estimates = [
        (s.get("stroke_id", idx + 1), float(s["ball_speed_kmh"]))
        for idx, s in enumerate(shots)
        if isinstance(s.get("ball_speed_kmh"), (int, float)) and 0 < s["ball_speed_kmh"] < 250
    ]
    speeds = [speed for _, speed in estimates]
    if not speeds:
        _text(canvas, "No paired wall estimates yet", (x0 + 14, y0 + 47), 0.32, MUTED, 1)
        return
    max_speed = max(120.0, max(speeds) * 1.1)
    graph_top, graph_bottom = y0 + 30, y1 - 25
    graph_height = max(1, graph_bottom - graph_top)
    available = max(1, x1 - x0 - 30)
    bar_w = max(4, min(28, available // max(len(speeds) * 2, 1)))
    gap = max(3, (available - bar_w * len(speeds)) // max(len(speeds), 1))
    for idx, (stroke_id, speed) in enumerate(estimates):
        left = x0 + 18 + idx * (bar_w + gap)
        if left + bar_w > x1 - 8:
            break
        top = int(graph_bottom - min(1.0, speed / max_speed) * graph_height)
        _rounded_rect(canvas, left, top, left + bar_w, graph_bottom, _stroke_color(int(stroke_id) - 1), max(2, bar_w // 2))
        _text(canvas, stroke_id, (left, graph_bottom + 16), 0.28, MUTED, 1)
    _text(canvas, f"MAX {max(speeds):.0f} KM/H", (x1 - 110, y0 + 20), 0.28, EMERALD, 1)


def _draw_shot_placement(
    canvas: Any,
    rect: tuple[int, int, int, int],
    shots: Sequence[Mapping[str, Any]],
    *,
    frame_index: int | None = None,
    pulse_frames: int = IMPACT_PULSE_FRAMES,
    unpaired_walls: Sequence[Mapping[str, Any]] = (),
) -> None:
    """Draw normalized wall impact positions and optional event pulses."""
    x0, y0, x1, y1 = rect
    _rounded_rect(canvas, x0, y0, x1, y1, PANEL, 12)
    _text(canvas, "WALL PLACEMENT", (x0 + 12, y0 + 20), 0.34, MUTED, 1)
    wx0, wy0, wx1, wy1 = x0 + 18, y0 + 30, x1 - 18, y1 - 18
    _rounded_rect(canvas, wx0, wy0, wx1, wy1, (49, 72, 61), 8)
    cv2.rectangle(canvas, (wx0, wy0), (wx1, wy1), LINE, 1, cv2.LINE_AA)
    if frame_index is not None:
        for item in _valid_unpaired_walls(unpaired_walls, frame_index):
            px = int(wx0 + item["wall_u"] * (wx1 - wx0))
            py = int(wy0 + item["wall_v"] * (wy1 - wy0))
            age = frame_index - item["wall_frame"]
            if 0 <= age < pulse_frames:
                _draw_pulse_ring(
                    canvas,
                    (px, py),
                    8,
                    12,
                    age,
                    pulse_frames,
                    MUTED,
                    clip_rect=(wx0, wy0, wx1, wy1),
                )
            cv2.circle(canvas, (px, py), 8, INK, -1, cv2.LINE_AA)
            cv2.circle(canvas, (px, py), 8, MUTED, 1, cv2.LINE_AA)
    for idx, shot in enumerate(shots):
        wx, wy = shot.get("wall_x"), shot.get("wall_y")
        if not _valid_wall_xy(wx, wy):
            continue
        px = int(wx0 + float(wx) * (wx1 - wx0))
        py = int(wy0 + float(wy) * (wy1 - wy0))
        stroke_id = int(shot.get("stroke_id", idx + 1))
        color = _stroke_color(stroke_id - 1)
        if frame_index is not None:
            impact_frame = shot.get("wall_impact_frame")
            if isinstance(impact_frame, (int, float)):
                age = frame_index - int(impact_frame)
                if 0 <= age < pulse_frames:
                    _draw_pulse_ring(
                        canvas,
                        (px, py),
                        11,
                        15,
                        age,
                        pulse_frames,
                        color,
                        clip_rect=(wx0, wy0, wx1, wy1),
                    )
        cv2.circle(canvas, (px, py), 11, INK, -1, cv2.LINE_AA)
        cv2.circle(canvas, (px, py), 11, color, 2, cv2.LINE_AA)
        label = str(stroke_id)
        (tw, th), _ = cv2.getTextSize(label, cv2.FONT_HERSHEY_SIMPLEX, 0.36, 1)
        _text(canvas, label, (px - tw // 2, py + th // 2), 0.36, TEXT, 1)
