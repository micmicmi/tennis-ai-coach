"""זיהוי ניסויי של פגיעות כדור בקיר מתוך תצפיות ותיבות זיהוי בווידאו אנכי.

המודול כולל כללים היסטוריים לשינוי כיוון ואת כלל הדחף האנכי. אלה כללים
היוריסטיים בתמונה, ולא מדידה ישירה של כוח או הוכחה פיזית לפגיעה בקיר.
"""

from __future__ import annotations

import math
import statistics
from collections import Counter
from dataclasses import asdict, dataclass

from tennis_ai_coach.calibration import WallHomography
from tennis_ai_coach.detection import FrameDetections


@dataclass(frozen=True)
class WallTurnConfig:
    """הגדרות לכלל ההיסטורי: בדיקת היפוך אנכי או שינוי זווית מסלול."""
    direction_rule: str = "vertical"
    maximum_cosine: float = .55
    minimum_vector_length_px: float = 4.0
    window_frames: int = 4
    grouping_frames: int = 10
    minimum_confidence: float = .5
    min_vertical_displacement_px: float = 8.0
    maximum_box_side_px: float = 60.0
    wall_margin: float = 0.0

    def __post_init__(self):
        """Validate the configuration thresholds before detecting wall impacts."""
        if self.direction_rule not in ("vertical", "cosine"):
            raise ValueError("Direction rule must be vertical or cosine")
        if not -1 <= self.maximum_cosine <= 1:
            raise ValueError("Maximum cosine must be in [-1, 1]")
        for value in (self.window_frames, self.grouping_frames):
            if type(value) is not int or value < 1:
                raise ValueError("Frame windows must be positive integers")
        for value in (self.min_vertical_displacement_px, self.maximum_box_side_px,
                      self.minimum_vector_length_px):
            if not math.isfinite(value) or value <= 0:
                raise ValueError("Displacement and box side must be finite and positive")
        if not 0 <= self.minimum_confidence <= 1 or not 0 <= self.wall_margin <= 1:
            raise ValueError("Confidence and wall margin must be in [0, 1]")


@dataclass(frozen=True)
class WallImpulseConfig:
    """ספים לגלאי דחף שמנסה להפריד פגיעת קיר מרצפה, מחבט והכנה.

    חלונות הזמן נמדדים בפריימים; גודל ומהירות התמונה נמדדים בפיקסלים
    ובפיקסלים לפריים. u ו־v הן קואורדינטות קיר מנורמלות, ללא יחידה.
    """

    window_frames: int = 2
    box_window_frames: int = 2
    nms_window_frames: int = 5
    minimum_confidence: float = .5
    min_vertical_impulse_px: float = -4.0
    max_median_min_side_px: float = 45.0
    max_outgoing_speed_ratio: float = 2.3
    max_outgoing_speed_px: float = 40.0
    min_u: float = 0.0
    max_u: float = 1.0
    min_v: float = 0.0
    max_v: float = .85
    # אפשר להזיז מועמד לפריים הקודם כאשר גם בו הדחף חזק ועובר את כל הסינונים.
    onset_snap_min_impulse_ratio: float | None = 0.60
    normalize_to_reference: bool = False
    reference_fps: float = 30.0
    reference_height_px: float = 1920.0
    min_speed_for_ratio_guard_px: float = 8.0
    enable_2d_rebound_fallback: bool = False
    min_2d_impulse_px: float = 3.5
    max_2d_rebound_cosine: float = 0.65

    def __post_init__(self):
        """Validate the configuration thresholds before detecting wall impacts."""
        for value in (self.window_frames, self.box_window_frames, self.nms_window_frames):
            if type(value) is not int or value < 1:
                raise ValueError("Window frames must be positive integers")
        if not 0 <= self.minimum_confidence <= 1:
            raise ValueError("Confidence must be in [0, 1]")
        if not math.isfinite(self.min_vertical_impulse_px) or self.min_vertical_impulse_px >= 0:
            raise ValueError("Vertical impulse threshold must be finite and negative")
        for value in (
            self.max_median_min_side_px,
            self.max_outgoing_speed_ratio,
            self.max_outgoing_speed_px,
            self.reference_fps,
            self.reference_height_px,
            self.min_speed_for_ratio_guard_px,
            self.min_2d_impulse_px,
        ):
            if not math.isfinite(value) or value <= 0:
                raise ValueError("Size and speed bounds must be finite and positive")
        if not math.isfinite(self.max_2d_rebound_cosine) or not (
            -1.0 <= self.max_2d_rebound_cosine <= 1.0
        ):
            raise ValueError("2D rebound cosine bound must be in [-1, 1]")
        for value in (self.min_u, self.max_u, self.min_v, self.max_v):
            if not math.isfinite(value):
                raise ValueError("ROI bounds must be finite")
        if self.min_u >= self.max_u or self.min_v >= self.max_v:
            raise ValueError("ROI bounds must satisfy min < max")
        if self.onset_snap_min_impulse_ratio is not None and (
            isinstance(self.onset_snap_min_impulse_ratio, bool)
            or not math.isfinite(self.onset_snap_min_impulse_ratio)
            or not (0.0 < self.onset_snap_min_impulse_ratio <= 1.0)
        ):
            raise ValueError("Onset snap impulse ratio must be in (0, 1] or None")


def _collect_observed_points(
    frames: tuple[FrameDetections, ...],
    tracks: list[dict],
    minimum_confidence: float,
) -> tuple[dict[int, dict], Counter]:
    """איסוף מיקומי כדור שנצפו בפועל, עם תיבה תואמת וספירת סיבות לדחייה."""
    if len(frames) != len(tracks):
        raise ValueError("Detections and tracks must have the same frame count")
    points: dict[int, dict] = {}
    reasons: Counter = Counter()
    for index, (frame, track) in enumerate(zip(frames, tracks)):
        if frame.frame_index != index or track["frame_index"] != index:
            raise ValueError("Inputs must be contiguous and zero-based")
        if not track["observed"] or track["x"] is None or track["y"] is None:
            reasons["no_observed_position"] += 1
            continue
        x, y = float(track["x"]), float(track["y"])
        confidence = track.get("confidence")
        if not all(math.isfinite(v) for v in (x, y)):
            raise ValueError("Observed coordinates must be finite")
        if confidence is None or not minimum_confidence <= confidence <= 1:
            reasons["low_confidence"] += 1
            continue
        # נדרשת תיבה מאותו פריים כדי להשתמש בגודלה להפרדה בין סוגי אירועים.
        balls = [d for d in frame.detections if d.label == "tennis_ball"
                 and d.confidence >= minimum_confidence]
        # Use the associated detector box, not whichever box is nearest the smoothed state.
        observation = (track.get("observation_x", x), track.get("observation_y", y))
        box = next((d for d in balls if math.isclose(d.x, observation[0], abs_tol=1e-6)
                    and math.isclose(d.y, observation[1], abs_tol=1e-6)), None)
        if box is None:
            reasons["no_associated_box"] += 1
            continue
        points[index] = {
            "x": x,
            "y": y,
            "confidence": confidence,
            "segment_id": track["segment_id"],
            "box_side_px": max(box.width, box.height),
            "box_min_side_px": min(box.width, box.height),
        }
    return points, reasons


def detect_wall_turns(frames: tuple[FrameDetections, ...], tracks: list[dict],
                      wall: WallHomography, config: WallTurnConfig | None = None) -> dict:
    """איתור שינוי כיוון לפי הכללים ההיסטוריים והחזרת מועמדים ואירועים מקובצים."""
    config = config or WallTurnConfig()
    points, reasons = _collect_observed_points(frames, tracks, config.minimum_confidence)
    candidates = []
    for index, point in points.items():
        if point["box_side_px"] > config.maximum_box_side_px:
            reasons["large_ball_box"] += 1
            continue
        uv = wall.image_to_wall((point["x"], point["y"]))
        inside = wall.contains((point["x"], point["y"])) if config.wall_margin == 0 else all(
            -config.wall_margin <= v <= 1 + config.wall_margin for v in uv)
        if not inside:
            reasons["outside_wall_region"] += 1
            continue
        before = next((i for i in range(max(0, index-config.window_frames), index)
                       if i in points and points[i]["segment_id"] == point["segment_id"]), None)
        after = next((i for i in range(min(len(frames)-1, index+config.window_frames), index, -1)
                      if i in points and points[i]["segment_id"] == point["segment_id"]), None)
        if before is None or after is None:
            reasons["missing_same_segment_neighbors"] += 1
            continue
        # וקטורי התנועה נכנסים למועמד ויוצאים ממנו; זהו מסלול בתמונה בלבד.
        incoming = [point[k] - points[before][k] for k in ("x", "y")]
        outgoing = [points[after][k] - point[k] for k in ("x", "y")]
        cosine = None
        if config.direction_rule == "vertical":
            if not (incoming[1] <= -config.min_vertical_displacement_px
                    and outgoing[1] >= config.min_vertical_displacement_px):
                reasons["no_vertical_reversal"] += 1
                continue
            turn = min(1.0, (-incoming[1]+outgoing[1])/(8*config.min_vertical_displacement_px))
        else:
            # קוסינוס קרוב ל־1 משמעו כיוונים דומים, וקרוב ל־1- כיוונים הפוכים.
            n1, n2 = math.hypot(*incoming), math.hypot(*outgoing)
            if min(n1, n2) < config.minimum_vector_length_px:
                reasons["insufficient_vector_length"] += 1
                continue
            cosine = max(-1.0, min(1.0, sum(a*b for a, b in zip(incoming, outgoing))/(n1*n2)))
            if cosine > config.maximum_cosine:
                reasons["insufficient_direction_change"] += 1
                continue
            turn = (1-cosine)/2
        size = max(0.0, 1-point["box_side_px"]/config.maximum_box_side_px)
        quality = sum(points[i]["confidence"] for i in (before, index, after))/3
        score = .75*(.75*turn+.25*size)+.25*quality
        candidates.append({"frame_index": index, "x": point["x"], "y": point["y"],
                           "wall_uv": list(uv), "before_frame": before, "after_frame": after,
                           "incoming_displacement_px": incoming, "outgoing_displacement_px": outgoing,
                           "box_side_px": point["box_side_px"], "impact_score": score})
        if cosine is not None:
            candidates[-1]["direction_cosine"] = cosine
    groups = []
    for candidate in candidates:
        if groups and candidate["frame_index"]-groups[-1][-1]["frame_index"] <= config.grouping_frames:
            groups[-1].append(candidate)
        else:
            groups.append([candidate])
    events = [{**max(group, key=lambda c: c["impact_score"]),
               "group_start": group[0]["frame_index"], "group_end": group[-1]["frame_index"],
               "group_size": len(group)} for group in groups]
    return {"settings": asdict(config), "candidates": candidates, "events": events,
            "rejections": dict(reasons), "positions": "observed_only_same_segment",
            "rule": ("portrait_vertical_reversal_with_associated_box" if config.direction_rule == "vertical"
                     else "cosine_reversal_with_associated_box")}


def _neighbor_offsets(window: int) -> tuple[int, ...]:
    """החזרת סדר העדיפויות לפערי שכנים סביב פריים מועמד."""
    # Prefer the configured symmetric lag (e.g. 2 frames) before falling back to 1 or larger.
    return (window, *[step for step in range(1, window + 2) if step != window])


def _pick_neighbor(points: dict[int, dict], index: int, segment_id: int, offsets: tuple[int, ...], direction: int) -> int | None:
    """בחירת שכן זמין באותו מקטע בכיוון המבוקש, או None אם אין שכן מתאים."""
    for step in offsets:
        candidate = index + direction * step
        if candidate in points and points[candidate]["segment_id"] == segment_id:
            return candidate
    return None


def _wall_guard_rejection(
    item: dict,
    config: WallImpulseConfig,
    *,
    res_scale: float = 1.0,
) -> str | None:
    """בדיקת גודל, מהירות ותחום קיר; מחזירה סיבת דחייה או None."""
    if item["median_min_side_px"] * res_scale > config.max_median_min_side_px:
        return "large_near_camera_ball"
    # האצת יציאה גדולה עלולה להתאים למגע מחבט ולא להחזרת כדור מהקיר.
    speed_in = item.get("speed_in_eval_px", item["speed_in_px"])
    speed_out = item.get("speed_out_eval_px", item["speed_out_px"])
    ratio_applies = (
        not config.normalize_to_reference
        or speed_out >= config.min_speed_for_ratio_guard_px
    )
    if (
        (ratio_applies and speed_out > config.max_outgoing_speed_ratio * max(speed_in, 1e-6))
        or speed_out >= config.max_outgoing_speed_px
    ):
        return "racket_acceleration"
    u, v = item["wall_uv"]
    if not (config.min_u <= u <= config.max_u):
        return "outside_horizontal_wall_roi"
    if v < config.min_v:
        return "above_wall_roi"
    if v > config.max_v:
        return "floor_or_low_seam"
    return None


def _maybe_snap_to_onset(
    index: int,
    item: dict,
    impulses: dict[int, dict],
    points: dict[int, dict],
    candidates: list[dict],
    config: WallImpulseConfig,
    *,
    res_scale: float = 1.0,
) -> dict:
    """בחירת הפריים הקודם כאשר תחילת הדחף עומדת בכל תנאי האימות הנדרשים."""
    if config.onset_snap_min_impulse_ratio is None:
        return item
    prev = impulses.get(index - 1)
    if prev is None or prev["segment_id"] != item["segment_id"]:
        return item
    prev_dvy = prev.get("dvy_eval_px", prev["dvy_px"])
    curr_dvy = item.get("dvy_eval_px", item["dvy_px"])
    if prev_dvy > config.min_vertical_impulse_px:
        return item
    if prev_dvy > config.onset_snap_min_impulse_ratio * curr_dvy:
        return item
    if points[index - 1]["box_min_side_px"] > points[index]["box_min_side_px"]:
        return item
    if _wall_guard_rejection(prev, config, res_scale=res_scale) is not None:
        return item
    if candidates and candidates[-1]["frame_index"] >= index - 1:
        return item
    return {**prev, "snapped_from_frame": index}


def detect_wall_impulses(
    frames: tuple[FrameDetections, ...],
    tracks: list[dict],
    wall: WallHomography,
    config: WallImpulseConfig | None = None,
    *,
    fps: float = 30.0,
) -> dict:
    """מזהים דחף אנכי שלילי ומסננים לפי אזור קיר, גודל כדור ומהירות יציאה.

    נדרשות תצפיות עם שכנים לפני ואחרי באותו מקטע. הפלט כולל גם את
    הסיבות לדחייה ואת מועמדי הרצפה, ולא רק את הפגיעות שהתקבלו.
    """
    config = config or WallImpulseConfig()
    points, reasons = _collect_observed_points(frames, tracks, config.minimum_confidence)
    offsets = _neighbor_offsets(config.window_frames)

    res_scale = 1.0
    vel_scale = 1.0
    if config.normalize_to_reference and frames:
        f_w = frames[0].frame_width or wall.frame_size[0]
        f_h = frames[0].frame_height or wall.frame_size[1]
        long_side = max(f_w, f_h)
        if f_h > 0 and long_side >= 640:
            res_scale = config.reference_height_px / float(long_side)
        if fps > 0:
            vel_scale = (float(fps) / config.reference_fps) * res_scale

    impulses: dict[int, dict] = {}
    for index, point in points.items():
        seg = point["segment_id"]
        before = _pick_neighbor(points, index, seg, offsets, -1)
        after = _pick_neighbor(points, index, seg, offsets, 1)
        if before is None or after is None:
            reasons["missing_same_segment_neighbors"] += 1
            continue
        # מחלקים בפערי הפריימים בפועל, שיכולים להיות שונים לפני ואחרי המועמד.
        dt1, dt2 = index - before, after - index
        vx1 = (point["x"] - points[before]["x"]) / dt1
        vy1 = (point["y"] - points[before]["y"]) / dt1
        vx2 = (points[after]["x"] - point["x"]) / dt2
        vy2 = (points[after]["y"] - point["y"]) / dt2
        # שינוי מהירות התמונה בציר y, ביחידות פיקסלים לפריים, אינו כוח בניוטון.
        dvy = vy2 - vy1
        dvx = vx2 - vx1
        s1, s2 = math.hypot(vx1, vy1), math.hypot(vx2, vy2)
        dvy_eval = dvy * vel_scale
        dvx_eval = dvx * vel_scale
        d2d_eval = math.hypot(dvx_eval, dvy_eval)
        cos_dir = (
            max(-1.0, min(1.0, (vx1 * vx2 + vy1 * vy2) / (s1 * s2)))
            if s1 > 1e-6 and s2 > 1e-6
            else 0.0
        )
        # חציון גודל מקומי עמיד יותר לשינוי חריג בתיבה של פריים בודד.
        local_sides = [
            points[j]["box_min_side_px"]
            for j in range(index - config.box_window_frames, index + config.box_window_frames + 1)
            if j in points and points[j]["segment_id"] == seg
        ]
        med_min_side = float(statistics.median(local_sides))
        uv = wall.image_to_wall((point["x"], point["y"]))
        impulses[index] = {
            "frame_index": index,
            "x": point["x"],
            "y": point["y"],
            "wall_uv": [float(uv[0]), float(uv[1])],
            "before_frame": before,
            "after_frame": after,
            "v_in_px": [vx1, vy1],
            "v_out_px": [vx2, vy2],
            "dvx_px": dvx,
            "dvy_px": dvy,
            "dvy_eval_px": dvy_eval,
            "d2d_eval_px": d2d_eval,
            "direction_cosine": cos_dir,
            "speed_in_px": s1,
            "speed_out_px": s2,
            "speed_in_eval_px": s1 * vel_scale,
            "speed_out_eval_px": s2 * vel_scale,
            "median_min_side_px": med_min_side,
            "confidence": point["confidence"],
            "segment_id": seg,
        }

    strip_keys = {
        "segment_id",
        "dvy_eval_px",
        "d2d_eval_px",
        "direction_cosine",
        "speed_in_eval_px",
        "speed_out_eval_px",
    }

    candidates = []
    floor_rejections = []
    for index, item in sorted(impulses.items()):
        dvy_eval = item["dvy_eval_px"]
        if dvy_eval > config.min_vertical_impulse_px:
            reasons["no_vertical_impulse"] += 1
            continue
        # Suppress shoulder frames next to stronger wall/floor/contact extrema before filtering.
        is_local_min = all(
            impulses[j]["dvy_eval_px"] >= dvy_eval
            for j in range(index - config.nms_window_frames, index + config.nms_window_frames + 1)
            if j != index and j in impulses
        )
        if not is_local_min:
            reasons["non_maximum_suppression"] += 1
            continue
        rejection = _wall_guard_rejection(item, config, res_scale=res_scale)
        if rejection is not None:
            reasons[rejection] += 1
            if rejection == "floor_or_low_seam":
                floor_rejections.append({k: v for k, v in item.items() if k not in strip_keys})
            continue
        chosen = _maybe_snap_to_onset(
            index, item, impulses, points, candidates, config, res_scale=res_scale
        )
        candidates.append({k: v for k, v in chosen.items() if k not in strip_keys})

    if config.enable_2d_rebound_fallback:
        primary_frames = {e["frame_index"] for e in candidates}
        for index, item in sorted(impulses.items()):
            if item["dvy_eval_px"] <= config.min_vertical_impulse_px:
                continue
            if not (
                item["d2d_eval_px"] >= config.min_2d_impulse_px
                and item["direction_cosine"] <= config.max_2d_rebound_cosine
            ):
                continue
            if any(abs(index - f) <= config.nms_window_frames for f in primary_frames):
                continue
            is_local_max_2d = all(
                impulses[j]["d2d_eval_px"] <= item["d2d_eval_px"]
                for j in range(
                    index - config.nms_window_frames, index + config.nms_window_frames + 1
                )
                if j != index and j in impulses
            )
            if not is_local_max_2d:
                continue
            if any(abs(index - e["frame_index"]) <= config.nms_window_frames for e in candidates):
                continue
            if _wall_guard_rejection(item, config, res_scale=res_scale) is None:
                # Set dvy_px to -d2d_eval / vel_scale only if needed for downstream score?
                # Note: pairing.py uses min(1.0, abs(wall["dvy_px"]) / 20.0) or 2D magnitude!
                fallback_rec = {k: v for k, v in item.items() if k not in strip_keys}
                fallback_rec["dvy_px"] = -abs(item["d2d_eval_px"])
                candidates.append(fallback_rec)
        candidates.sort(key=lambda e: e["frame_index"])

    return {
        "settings": asdict(config),
        "candidates": candidates,
        "events": candidates,
        "floor_rejections": floor_rejections,
        "rejections": dict(reasons),
        "positions": "observed_only_same_segment",
        "rule": "wall_impulse_with_floor_and_contact_separation",
    }
