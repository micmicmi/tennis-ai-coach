"""זיווג מגעי מחבט לפגיעות קיר, אומדן מהירות וסיווג צד חבטה.

המהירות מתבססת על מרחק ידני וזמני אירוע ואינה מדידה מחיישן; ציוני האיכות
הם היוריסטיים ואינם הסתברויות מכוילות.
"""

from __future__ import annotations

import math
from collections import deque
from collections.abc import Mapping, Sequence
from dataclasses import asdict, dataclass

from tennis_ai_coach.calibration import WallHomography, validate_player_wall_distance
from tennis_ai_coach.pose import MIN_VISIBILITY, PoseFrame


@dataclass(frozen=True)
class PairingConfig:
    """ספי חלון מעוף, בדיקת מהירות וסיווג צד על בסיס הכתפיים."""

    min_flight_seconds: float = 0.20
    max_flight_seconds: float = 1.50
    min_gap_frames: int = 4
    max_speed_kmh: float = 250.0
    shoulder_min_visibility: float = MIN_VISIBILITY
    min_shoulder_width_px: float = 5.0
    stroke_margin_ratio: float = 0.15
    pose_fallback_window_frames: int = 3

    def __post_init__(self) -> None:
        if not math.isfinite(self.min_flight_seconds) or self.min_flight_seconds <= 0:
            raise ValueError("min_flight_seconds must be finite and positive")
        if not math.isfinite(self.max_flight_seconds) or self.max_flight_seconds <= self.min_flight_seconds:
            raise ValueError("max_flight_seconds must exceed min_flight_seconds")
        if type(self.min_gap_frames) is not int or self.min_gap_frames < 1:
            raise ValueError("min_gap_frames must be a positive integer")
        if not math.isfinite(self.max_speed_kmh) or self.max_speed_kmh <= 0:
            raise ValueError("max_speed_kmh must be finite and positive")
        if not math.isfinite(self.shoulder_min_visibility) or not 0.0 <= self.shoulder_min_visibility <= 1.0:
            raise ValueError("shoulder_min_visibility must be in [0, 1]")
        if not math.isfinite(self.min_shoulder_width_px) or self.min_shoulder_width_px <= 0:
            raise ValueError("min_shoulder_width_px must be finite and positive")
        if not math.isfinite(self.stroke_margin_ratio) or self.stroke_margin_ratio < 0:
            raise ValueError("stroke_margin_ratio must be finite and non-negative")
        if type(self.pose_fallback_window_frames) is not int or self.pose_fallback_window_frames < 0:
            raise ValueError("pose_fallback_window_frames must be a non-negative integer")


def _validate_fps(fps: float) -> float:
    """Validate a positive, finite frame rate."""
    value = float(fps)
    if not math.isfinite(value) or value <= 0:
        raise ValueError("fps must be finite and positive")
    return value


def _validate_frame_index(value: int, name: str) -> int:
    """Validate a non-negative integer frame index."""
    if type(value) is not int or value < 0:
        raise ValueError(f"{name} must be a non-negative integer")
    return value


def _validate_unit_score(value: float, name: str) -> float:
    """Validate a score in the unit interval."""
    score = float(value)
    if not math.isfinite(score) or not 0.0 <= score <= 1.0:
        raise ValueError(f"{name} must be a finite value in [0, 1]")
    return score


def flight_window_frames(fps: float, config: PairingConfig | None = None) -> tuple[int, int]:
    """המרת חלון הזמן בשניות לגבולות הפרש פריימים, כולל שני הקצוות."""
    config = config or PairingConfig()
    rate = _validate_fps(fps)
    lower = max(config.min_gap_frames, int(rate * config.min_flight_seconds))
    upper = int(rate * config.max_flight_seconds)
    if upper < lower:
        raise ValueError(f"Empty flight window for fps={rate}: [{lower}, {upper}]")
    return lower, upper


def estimated_speed_kmh(
    contact_frame: int,
    wall_frame: int,
    *,
    fps: float,
    wall_distance_m: float,
    inside_wall: bool = True,
    max_speed_kmh: float = 250.0,
) -> float | None:
    """אומדן מהירות ממוצעת בקמ״ש ממרחק ידני וזמן בין הפריימים.

    מחזירה None אם הקיר מחוץ לתחום, סדר האירועים אינו תקין או שהאומדן
    מגיע לסף המרבי. המרחק אינו בהכרח אורך מסלול הכדור האמיתי בתלת־ממד.
    """
    c_frame = _validate_frame_index(contact_frame, "contact_frame")
    w_frame = _validate_frame_index(wall_frame, "wall_frame")
    rate = _validate_fps(fps)
    distance = validate_player_wall_distance(wall_distance_m)
    cap = float(max_speed_kmh)
    if not math.isfinite(cap) or cap <= 0:
        raise ValueError("max_speed_kmh must be finite and positive")
    if not inside_wall or w_frame <= c_frame:
        return None
    # ההפרש בפריימים חלקי FPS נותן שניות; מכפילים ב־3.6 להמרה ממ׳/ש׳ לקמ״ש.
    flight_seconds = (w_frame - c_frame) / rate
    speed = (distance / flight_seconds) * 3.6
    if not math.isfinite(speed) or speed >= cap:
        return None
    return round(speed, 2)


def classify_stroke(
    ball_x: float | None,
    pose: PoseFrame | None,
    *,
    handedness: str = "right",
    config: PairingConfig | None = None,
) -> dict:
    """סיווג Forehand/Backhand ממיקום הכדור ביחס לכתפיים וליד הדומיננטית.

    מחזירה unknown כאשר נקודות נחוצות חסרות, הנראות נמוכה או הכדור קרוב
    מדי למרכז. זה כלל דו־ממדי פשוט ולא ניתוח מלא של טכניקת החבטה.
    """
    config = config or PairingConfig()
    if handedness not in {"right", "left"}:
        raise ValueError("handedness must be 'right' or 'left'")
    if ball_x is None or not math.isfinite(float(ball_x)):
        return {"stroke": "unknown", "confidence": 0.0, "normalized_offset": None, "reason": "missing_ball_x"}
    if pose is None:
        return {"stroke": "unknown", "confidence": 0.0, "normalized_offset": None, "reason": "missing_pose"}
    left = pose.point("left_shoulder")
    right = pose.point("right_shoulder")
    if left is None or right is None:
        return {"stroke": "unknown", "confidence": 0.0, "normalized_offset": None, "reason": "missing_shoulders"}
    if left.visibility < config.shoulder_min_visibility or right.visibility < config.shoulder_min_visibility:
        return {"stroke": "unknown", "confidence": 0.0, "normalized_offset": None, "reason": "low_shoulder_visibility"}

    left_x, _ = left.pixel_xy(pose.frame_width, pose.frame_height)
    right_x, _ = right.pixel_xy(pose.frame_width, pose.frame_height)
    shoulder_width = abs(right_x - left_x)
    if shoulder_width < config.min_shoulder_width_px:
        return {"stroke": "unknown", "confidence": 0.0, "normalized_offset": None, "reason": "narrow_shoulders"}

    # נרמול ברוחב הכתפיים מקטין תלות בגודל השחקנית בתמונה.
    shoulder_mid_x = 0.5 * (left_x + right_x)
    dx = (float(ball_x) - shoulder_mid_x) / shoulder_width
    if abs(dx) < config.stroke_margin_ratio:
        return {
            "stroke": "unknown",
            "confidence": 0.0,
            "normalized_offset": round(dx, 4),
            "reason": "ambiguous_center_offset",
        }

    right_side = dx > 0
    stroke = ("forehand" if right_side else "backhand") if handedness == "right" else ("backhand" if right_side else "forehand")
    confidence = round(min(1.0, abs(dx)), 4)
    return {
        "stroke": stroke,
        "confidence": confidence,
        "normalized_offset": round(dx, 4),
        "reason": None,
    }


_POSE_RECOVERABLE_REASONS = frozenset(
    {"missing_pose", "missing_shoulders", "low_shoulder_visibility", "narrow_shoulders"}
)


def classify_stroke_with_fallback(
    ball_x: float | None,
    contact_frame: int,
    poses_by_frame: Mapping[int, PoseFrame],
    *,
    handedness: str = "right",
    config: PairingConfig | None = None,
) -> tuple[dict, PoseFrame | None]:
    """סיווג חבטה עם גיבוי לפריימי Pose סמוכים בעת כשל שלד רגעי (v3-E4).

    בודקת תחילה את פריים המגע עצמו; רק אם התקבל unknown עקב שלד חסר או
    כתפיים צרות/מוסתרות (לא ambiguous_center_offset), מחפשת את הפריים
    הסמוך הקרוב ביותר בטווח ±pose_fallback_window_frames.
    """
    config = config or PairingConfig()
    exact_pose = poses_by_frame.get(contact_frame)
    base = classify_stroke(ball_x, exact_pose, handedness=handedness, config=config)
    if (
        base["stroke"] != "unknown"
        or base["reason"] not in _POSE_RECOVERABLE_REASONS
        or config.pose_fallback_window_frames <= 0
    ):
        return base, exact_pose

    for delta in range(1, config.pose_fallback_window_frames + 1):
        for offset in (-delta, delta):
            cand_pose = poses_by_frame.get(contact_frame + offset)
            if cand_pose is None:
                continue
            cand = classify_stroke(ball_x, cand_pose, handedness=handedness, config=config)
            if cand["stroke"] != "unknown":
                return cand, cand_pose
    return base, exact_pose


def heuristic_quality_score(
    *,
    contact_score: float,
    side_confidence: float,
    wall_score: float | None = None,
    paired: bool = True,
) -> float:
    """שקלול ציוני האירוע לציון היוריסטי בין אפס לאחד, לא הסתברות מכוילת."""
    s_contact = _validate_unit_score(contact_score, "contact_score")
    s_side = _validate_unit_score(side_confidence, "side_confidence")
    if paired:
        if wall_score is None:
            raise ValueError("wall_score is required when paired=True")
        s_impact = _validate_unit_score(wall_score, "wall_score")
        raw = 0.45 * s_contact + 0.35 * s_impact + 0.20 * s_side
    else:
        raw = 0.65 * s_contact + 0.35 * s_side
    return round(raw, 3)


def _wall_event_score(event: dict) -> float:
    """Extract an impact score for pairing decisions."""
    for key in ("impact_score", "confidence", "wall_score"):
        if key in event and event[key] is not None:
            return _validate_unit_score(float(event[key]), key)
    return 1.0


def _resolve_wall_location(event: dict, wall: WallHomography | None) -> tuple[bool, list[float] | None]:
    """Resolve the wall location using available event and calibration data."""
    x = event.get("x")
    y = event.get("y")
    if wall is not None and x is not None and y is not None:
        point = (float(x), float(y))
        inside = bool(wall.contains(point))
        uv = wall.image_to_wall(point)
        return inside, [round(float(uv[0]), 6), round(float(uv[1]), 6)]
    if event.get("wall_uv") is not None:
        uv_raw = [float(event["wall_uv"][0]), float(event["wall_uv"][1])]
        inside = bool(event.get("inside_wall", 0.0 <= uv_raw[0] <= 1.0 and 0.0 <= uv_raw[1] <= 1.0))
        return inside, [round(uv_raw[0], 6), round(uv_raw[1], 6)]
    return bool(event.get("inside_wall", False)), None


def pair_contacts_and_impacts(
    *,
    contact_events: Sequence[dict],
    wall_events: Sequence[dict],
    fps: float,
    floor_events: Sequence[dict] = (),
    wall: WallHomography | None = None,
    wall_distance_m: float | None = None,
    config: PairingConfig | None = None,
) -> dict:
    """מזווגים מגעי מחבט ופגיעות קיר לפי חלון זמן וחסימת רצפה שזוהתה.

    לכל פגיעת קיר נבחנים מגעים פנויים מהמאוחר למוקדם; אירועים שלא נמצאה
    להם התאמה נשמרים בפלט. רצפה שלא זוהתה אינה יכולה לחסום זיווג שגוי.
    """
    config = config or PairingConfig()
    rate = _validate_fps(fps)
    distance = validate_player_wall_distance(wall_distance_m) if wall_distance_m is not None else None
    lower, upper = flight_window_frames(rate, config)

    contacts = sorted(
        ({**c, "frame_index": _validate_frame_index(c["frame_index"], "contact.frame_index")} for c in contact_events),
        key=lambda c: c["frame_index"],
    )
    walls = sorted(
        ({**w, "frame_index": _validate_frame_index(w["frame_index"], "wall.frame_index")} for w in wall_events),
        key=lambda w: w["frame_index"],
    )
    floor_frames = sorted({_validate_frame_index(f["frame_index"], "floor.frame_index") for f in floor_events})

    if len({c["frame_index"] for c in contacts}) != len(contacts):
        raise ValueError("Duplicate contact frame_index values are not supported")
    if len({w["frame_index"] for w in walls}) != len(walls):
        raise ValueError("Duplicate wall frame_index values are not supported")

    used_contacts: set[int] = set()
    pairs: list[dict] = []
    unpaired_walls: list[dict] = []
    floor_blocked_attempts: list[dict] = []

    for w_event in walls:
        w_frame = w_event["frame_index"]
        in_window = [
            c_event
            for c_event in contacts
            if c_event["frame_index"] not in used_contacts
            and lower <= (w_frame - c_event["frame_index"]) <= upper
        ]
        # המגע הפנוי האחרון מקבל עדיפות; רצפה שזוהתה בין האירועים חוסמת זיווג.
        paired_contact = None
        blocked_floors: list[int] = []
        for c_event in reversed(in_window):
            c_frame = c_event["frame_index"]
            between_floors = [ff for ff in floor_frames if c_frame < ff < w_frame]
            if between_floors:
                floor_blocked_attempts.append(
                    {
                        "contact_frame": c_frame,
                        "wall_frame": w_frame,
                        "floor_frames": between_floors,
                    }
                )
                blocked_floors = between_floors
                continue
            paired_contact = c_event
            break

        inside_wall, wall_uv = _resolve_wall_location(w_event, wall)
        w_score = _wall_event_score(w_event)

        if paired_contact is None:
            reason = "floor_impact_between" if blocked_floors else "no_unused_contact_in_window"
            unpaired_walls.append(
                {
                    "status": "unpaired_wall",
                    "wall_frame": w_frame,
                    "wall_uv": wall_uv,
                    "inside_wall": inside_wall,
                    "wall_score": w_score,
                    "reason": reason,
                    "blocking_floor_frames": blocked_floors,
                }
            )
            continue

        c_frame = paired_contact["frame_index"]
        used_contacts.add(c_frame)
        gap_frames = w_frame - c_frame
        flight_seconds = round(gap_frames / rate, 4)
        speed = (
            estimated_speed_kmh(
                c_frame,
                w_frame,
                fps=rate,
                wall_distance_m=distance,
                inside_wall=inside_wall,
                max_speed_kmh=config.max_speed_kmh,
            )
            if distance is not None
            else None
        )
        c_score = _validate_unit_score(float(paired_contact.get("contact_score", 1.0)), "contact_score")
        pairs.append(
            {
                "status": "paired",
                "contact_frame": c_frame,
                "wall_frame": w_frame,
                "gap_frames": gap_frames,
                "flight_seconds": flight_seconds,
                "estimated_speed_kmh": speed,
                "inside_wall": inside_wall,
                "wall_uv": wall_uv,
                "contact_score": c_score,
                "wall_score": w_score,
            }
        )

    unpaired_contacts = [
        {
            "status": "unpaired_contact",
            "contact_frame": c_event["frame_index"],
            "contact_score": _validate_unit_score(float(c_event.get("contact_score", 1.0)), "contact_score"),
            "reason": "no_compatible_wall_impact",
        }
        for c_event in contacts
        if c_event["frame_index"] not in used_contacts
    ]

    return {
        "settings": asdict(config),
        "fps": rate,
        "minimum_gap_frames": lower,
        "maximum_gap_frames": upper,
        "pairs": pairs,
        "unpaired_contacts": unpaired_contacts,
        "unpaired_walls": unpaired_walls,
        "floor_blocked_attempts": floor_blocked_attempts,
    }


def _extract_pair_tuple(item: dict | tuple[int, int]) -> tuple[int, int]:
    """Extract contact and impact frame indices from a mapping or pair."""
    if isinstance(item, tuple):
        return _validate_frame_index(item[0], "contact_frame"), _validate_frame_index(item[1], "wall_frame")
    return (
        _validate_frame_index(item["contact_frame"], "contact_frame"),
        _validate_frame_index(item["wall_frame"], "wall_frame"),
    )


def match_pairs(
    predicted_pairs: Sequence[dict | tuple[int, int]],
    reference_pairs: Sequence[dict | tuple[int, int]],
    *,
    contact_tolerance: int = 4,
    wall_tolerance: int = 4,
) -> dict:
    """התאמה חד־חד־ערכית בין זוגות חזויים לתיוגים לצורך הערכה.

    ממקסמים תחילה את מספר ההתאמות החוקיות ואז ממזערים את סכום שגיאות
    התזמון. גם המגע וגם הפגיעה חייבים להיות בטולרנס שהוגדר להם.
    """
    if type(contact_tolerance) is not int or contact_tolerance < 0:
        raise ValueError("contact_tolerance must be a non-negative integer")
    if type(wall_tolerance) is not int or wall_tolerance < 0:
        raise ValueError("wall_tolerance must be a non-negative integer")

    preds = [_extract_pair_tuple(item) for item in predicted_pairs]
    refs = [_extract_pair_tuple(item) for item in reference_pairs]

    n_pred, n_ref = len(preds), len(refs)
    # זרימה בעלות מינימלית מוצאת התאמה אופטימלית גם כשהמועמדים מצטלבים.
    # Node layout: source=0, pred=1..n_pred, ref=1+n_pred..n_pred+n_ref, sink=1+n_pred+n_ref.
    source = 0
    sink = 1 + n_pred + n_ref
    total_nodes = sink + 1
    adj: list[list[list[int]]] = [[] for _ in range(total_nodes)]

    def add_edge(u: int, v: int, cap: int, cost: int) -> None:
        forward = [v, cap, cost, len(adj[v])]
        backward = [u, 0, -cost, len(adj[u])]
        adj[u].append(forward)
        adj[v].append(backward)

    for i in range(n_pred):
        add_edge(source, 1 + i, 1, 0)
    for j in range(n_ref):
        add_edge(1 + n_pred + j, sink, 1, 0)

    # Large negative flow reward enforces maximum cardinality before minimizing frame error.
    cardinality_bias = (contact_tolerance + wall_tolerance + 1) * max(1, n_pred + n_ref) + 100
    for i, (pc, pw) in enumerate(preds):
        for j, (rc, rw) in enumerate(refs):
            err_c = abs(pc - rc)
            err_w = abs(pw - rw)
            if err_c <= contact_tolerance and err_w <= wall_tolerance:
                add_edge(1 + i, 1 + n_pred + j, 1, -cardinality_bias + err_c + err_w)

    inf = 10**12
    while True:
        dist = [inf] * total_nodes
        parent_node = [-1] * total_nodes
        parent_edge = [-1] * total_nodes
        in_queue = [False] * total_nodes
        dist[source] = 0
        queue: deque[int] = deque([source])
        in_queue[source] = True

        while queue:
            u = queue.popleft()
            in_queue[u] = False
            for edge_idx, (v, cap, cost, _) in enumerate(adj[u]):
                if cap > 0 and dist[u] + cost < dist[v]:
                    dist[v] = dist[u] + cost
                    parent_node[v] = u
                    parent_edge[v] = edge_idx
                    if not in_queue[v]:
                        queue.append(v)
                        in_queue[v] = True

        if dist[sink] >= 0:
            break

        v = sink
        while v != source:
            u = parent_node[v]
            edge = adj[u][parent_edge[v]]
            edge[1] -= 1
            adj[v][edge[3]][1] += 1
            v = u

    matches: list[dict] = []
    matched_preds: set[int] = set()
    matched_refs: set[int] = set()
    for i in range(n_pred):
        for v, cap, _, _ in adj[1 + i]:
            if 1 + n_pred <= v <= n_pred + n_ref and cap == 0:
                j = v - (1 + n_pred)
                pc, pw = preds[i]
                rc, rw = refs[j]
                matched_preds.add(i)
                matched_refs.add(j)
                matches.append(
                    {
                        "prediction": {"contact_frame": pc, "wall_frame": pw},
                        "reference": {"contact_frame": rc, "wall_frame": rw},
                        "contact_error_frames": pc - rc,
                        "wall_error_frames": pw - rw,
                    }
                )
                break

    tp = len(matches)
    fp = n_pred - tp
    fn = n_ref - tp
    return {
        "contact_tolerance_frames": contact_tolerance,
        "wall_tolerance_frames": wall_tolerance,
        "tp": tp,
        "fp": fp,
        "fn": fn,
        "precision": tp / n_pred if n_pred else None,
        "recall": tp / n_ref if n_ref else None,
        "f1": (2 * tp) / (2 * tp + fp + fn) if (2 * tp + fp + fn) else None,
        "matches": sorted(matches, key=lambda m: m["prediction"]["contact_frame"]),
        "unmatched_predictions": [
            {"contact_frame": preds[i][0], "wall_frame": preds[i][1]}
            for i in range(n_pred)
            if i not in matched_preds
        ],
        "unmatched_references": [
            {"contact_frame": refs[j][0], "wall_frame": refs[j][1]}
            for j in range(n_ref)
            if j not in matched_refs
        ],
    }
