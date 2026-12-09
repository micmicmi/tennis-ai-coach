# מטרת הקובץ: ניתוח מדורג של פריימים ועדכון אירועים וחבטות לאורך הסשן.
"""Rolling-window streaming shot and wall-impact analyzer."""

from __future__ import annotations

import math
from collections import deque
from typing import Any, Literal

from tennis_ai_coach.analytics.pairing import (
    PairingConfig,
    classify_stroke_with_fallback,
    flight_window_frames,
    heuristic_quality_score,
    pair_contacts_and_impacts,
)
from tennis_ai_coach.calibration import WallHomography, validate_player_wall_distance
from tennis_ai_coach.coaching.rules import summarize_coaching_context, technique_flags
from tennis_ai_coach.coaching.sequence import analyze_sequence_coaching
from tennis_ai_coach.detection import FrameDetections
from tennis_ai_coach.events.contact import ContactConfig, detect_contacts
from tennis_ai_coach.events.wall_impact import WallImpulseConfig, detect_wall_impulses
from tennis_ai_coach.pose import MIN_VISIBILITY, PoseFrame, pose_metrics
from tennis_ai_coach.tracking.kalman import TrackerConfig

_SHIFT_FRAME_KEYS = (
    "frame_index",
    "before_frame",
    "after_frame",
    "group_start",
    "group_end",
    "snapped_from_frame",
)


def _shift_record(record: dict[str, Any], offset: int) -> dict[str, Any]:
    """המרת מספרי פריימים מקומיים של חלון למספריהם בסרטון המלא."""
    if offset == 0:
        return dict(record)
    shifted = dict(record)
    for key in _SHIFT_FRAME_KEYS:
        if key in shifted and shifted[key] is not None:
            shifted[key] = shifted[key] + offset
    return shifted


class StreamingSessionAnalyzer:
    """מנתח אירועים בחלון מתגלגל ומקבע חלקים כאשר אפשר להפרידם מהמשך הווידאו.

    פריימים נכנסים לפי הסדר. במהלך הסשן אפשר לבקש עדכונים זמניים;
    בסיום מתקבל סיכום הכולל חבטות, התאמות וגבולות הראיות הזמינות.
    """

    def __init__(
        self,
        wall: WallHomography,
        fps: float,
        wall_distance_m: float,
        handedness: Literal["right", "left"],
        contact_config: ContactConfig | None = None,
        wall_config: WallImpulseConfig | None = None,
        pairing_config: PairingConfig | None = None,
        max_window_frames: int | None = None,
    ) -> None:
        if isinstance(fps, bool) or not math.isfinite(float(fps)) or float(fps) <= 0:
            raise ValueError("fps must be finite and positive")
        if handedness not in {"right", "left"}:
            raise ValueError("handedness must be 'right' or 'left'")
        if max_window_frames is not None and (
            type(max_window_frames) is not int or max_window_frames < 1
        ):
            raise ValueError("max_window_frames must be a positive integer or None")

        self.wall = wall
        self.fps = float(fps)
        self.wall_distance_m = validate_player_wall_distance(wall_distance_m)
        self.handedness = handedness
        self.contact_config = contact_config or ContactConfig()
        self.wall_config = wall_config or WallImpulseConfig()
        self.pairing_config = pairing_config or PairingConfig()
        self.max_window_frames = max_window_frames

        # מחשבים מראש כמה מידע עתידי דרוש לזיהוי אירוע ולזיווגו.
        self._ball_min_confidence = TrackerConfig(recovery_enabled=False).minimum_confidence
        self._lower_flight, self._upper_flight = flight_window_frames(
            self.fps, self.pairing_config
        )
        self._wall_lookahead = (
            max(self.wall_config.window_frames + 1, self.wall_config.box_window_frames)
            + self.wall_config.nms_window_frames
        )
        self._overlap = max(self._wall_lookahead, self.contact_config.neighbor_gap_frames)

        # החלון שומר פריימים שטרם קובעו; שאר השדות שומרים תוצאות שכבר קובעו.
        self._next_frame_index = 0
        self._window_frames: deque[FrameDetections] = deque()
        self._window_tracks: deque[dict[str, Any]] = deque()
        self._window_wall_frames: deque[FrameDetections] = deque()
        self._window_wall_tracks: deque[dict[str, Any]] = deque()
        self._has_supplemental_wall = False
        self._racket_ball_sample_frames: set[int] = set()
        self._recent_candidate_frames: set[int] = set()
        self._poses: dict[int, PoseFrame] = {}
        self._ball_x_map: dict[int, float] = {}

        self._committed_until = 0
        self._committed_contact_frames: set[int] = set()
        self._consumed_wall_frames: set[int] = set()

        self._committed_shot_entries: list[tuple[int, bool, dict[str, Any]]] = []
        self._committed_paired_count = 0
        self._committed_contact_candidates_count = 0
        self._committed_accepted_contact_frames: list[int] = []
        self._committed_wall_impact_frames: list[int] = []
        self._committed_floor_rejected_frames: list[int] = []
        self._committed_unpaired_walls: list[dict[str, Any]] = []
        self._committed_floor_blocked_attempts: list[dict[str, Any]] = []

        self._dirty = False
        self._has_polled = False
        self._revision = 0
        self._published_shots: dict[int, dict[str, Any]] = {}
        self._last_summary: dict[str, Any] | None = None

    def ingest(
        self,
        frame_detections: FrameDetections,
        pose_frame: PoseFrame | None = None,
        *,
        wall_frame_detections: FrameDetections | None = None,
    ) -> None:
        """קבלת זיהויי פריים ו־Pose אופציונלי, אך ורק לפי סדר רציף של הפריימים."""
        frame_index = frame_detections.frame_index
        if frame_index != self._next_frame_index:
            raise ValueError(
                f"Expected frame_index {self._next_frame_index}, got {frame_index}"
            )

        def _inside(x: float, y: float) -> bool:
            return frame_detections.frame_width is None or (
                0 <= x < frame_detections.frame_width
                and 0 <= y < frame_detections.frame_height
            )

        # בוחרים תצפית כדור גולמית; אין כאן שימוש בתחזית קלמן כמיקום האירוע.
        candidates = [
            d
            for d in frame_detections.detections
            if d.label == "tennis_ball"
            and d.confidence >= self._ball_min_confidence
            and _inside(d.x, d.y)
        ]
        raw = max(candidates, key=lambda d: d.confidence, default=None)
        observed = raw is not None
        track_rec = {
            "frame_index": frame_index,
            "x": raw.x if raw is not None else None,
            "y": raw.y if raw is not None else None,
            "observed": observed,
            "confidence": raw.confidence if raw is not None else None,
            "segment_id": 0,
        }

        wall_det = wall_frame_detections if wall_frame_detections is not None else frame_detections
        if wall_frame_detections is not None:
            self._has_supplemental_wall = True
        wall_candidates = [
            d
            for d in wall_det.detections
            if d.label == "tennis_ball"
            and d.confidence >= self._ball_min_confidence
            and _inside(d.x, d.y)
        ]
        wall_raw = max(wall_candidates, key=lambda d: d.confidence, default=None)
        wall_track_rec = {
            "frame_index": frame_index,
            "x": wall_raw.x if wall_raw is not None else None,
            "y": wall_raw.y if wall_raw is not None else None,
            "observed": wall_raw is not None,
            "confidence": wall_raw.confidence if wall_raw is not None else None,
            "segment_id": 0,
        }

        # מוסיפים יחד את זיהויי הפריים ואת רשומת מיקום הכדור המיושרת אליו.
        self._window_frames.append(frame_detections)
        self._window_tracks.append(track_rec)
        self._window_wall_frames.append(wall_det)
        self._window_wall_tracks.append(wall_track_rec)

        if observed and raw is not None:
            self._ball_x_map[frame_index] = float(raw.x)
            if any(
                d.label == "tennis_racket"
                and d.confidence >= self.contact_config.minimum_confidence
                for d in frame_detections.detections
            ):
                self._racket_ball_sample_frames.add(frame_index)

        if pose_frame is not None and pose_frame.landmarks:
            self._poses[frame_index] = pose_frame

        self._next_frame_index += 1
        self._dirty = True

    def attach_pose(self, frame_index: int, pose_frame: PoseFrame) -> None:
        """הוספה או עדכון של Pose לפריים שכבר התקבל במנתח."""
        if type(frame_index) is not int or not (0 <= frame_index < self._next_frame_index):
            raise ValueError(
                f"frame_index must be in [0, {self._next_frame_index}), got {frame_index}"
            )
        if pose_frame.landmarks:
            self._poses[frame_index] = pose_frame
            self._dirty = True

    def update_fps(self, new_fps: float) -> None:
        """עדכון דינמי של קצב הפריימים במצב שידור חי כדי שחלון המעוף ודחף הקיר יתאימו לקצב בפועל."""
        rate = float(new_fps)
        if not math.isfinite(rate) or rate <= 0:
            return
        lower, upper = flight_window_frames(rate, self.pairing_config)
        self.fps = rate
        self._lower_flight = lower
        self._upper_flight = upper
        self._dirty = True

    def _empty_summary(self) -> dict[str, Any]:
        """Create the initial summary before any shots are committed."""
        return {
            "analyzed_frames": self._next_frame_index,
            "total_strokes": 0,
            "paired_wall_impacts": 0,
            "detected_wall_impacts": 0,
            "forehands": 0,
            "backhands": 0,
            "peak_ball_speed_kmh": None,
        }

    def _build_shot(
        self,
        stroke_id: int,
        c_frame: int,
        is_paired: bool,
        entry: dict[str, Any],
    ) -> dict[str, Any]:
        """Build a shot record from a contact, pairing and available pose."""
        exact_pose = self._poses.get(c_frame)
        stroke_info, fallback_pose = classify_stroke_with_fallback(
            self._ball_x_map.get(c_frame),
            c_frame,
            self._poses,
            handedness=self.handedness,
            config=self.pairing_config,
        )
        pose_frame = exact_pose if exact_pose is not None else fallback_pose
        metrics = pose_metrics(pose_frame) if pose_frame is not None else {}
        q_score = heuristic_quality_score(
            contact_score=entry["contact_score"],
            wall_score=entry["wall_score"] if is_paired else None,
            side_confidence=stroke_info["confidence"],
            paired=is_paired,
        )
        pose_quality = {
            "source": "measured" if pose_frame is not None else "missing",
            "coordinate_space": "image_2d",
            "min_visibility": MIN_VISIBILITY,
        }
        wall_uv = entry.get("wall_uv") if is_paired else None
        inside_wall = bool(entry.get("inside_wall", False)) if is_paired else False
        wall_frame = entry.get("wall_frame") if is_paired else None
        wall_status = (
            "paired"
            if is_paired and inside_wall
            else "outside_calibrated_wall"
            if is_paired
            else "not_detected"
        )
        return {
            "stroke_id": stroke_id,
            "contact_frame": c_frame,
            "wall_impact_frame": wall_frame,
            "stroke_type": stroke_info["stroke"],
            "stroke_confidence": stroke_info["confidence"],
            "stroke_offset": stroke_info["normalized_offset"],
            "stroke_reason": stroke_info["reason"],
            "ball_speed_kmh": entry.get("estimated_speed_kmh") if is_paired else None,
            "wall_x": wall_uv[0] if wall_uv else None,
            "wall_y": wall_uv[1] if wall_uv else None,
            "pose_metrics": metrics,
            "pose_quality": pose_quality,
            "quality_score": q_score,
            "confidence": q_score,
            "wall_impact_status": wall_status,
            "technique_flags": technique_flags(metrics, stroke_info["stroke"]),
        }

    def _evaluate_window(self) -> dict[str, Any]:
        """הרצת זיהוי מגע וקיר וזיווגם על תוכן החלון שעדיין לא קובע."""
        if not self._window_frames:
            return {
                "contact_candidates": [],
                "contact_events": [],
                "wall_events": [],
                "floor_rejections": [],
                "pairing": {
                    "pairs": [],
                    "unpaired_contacts": [],
                    "unpaired_walls": [],
                    "floor_blocked_attempts": [],
                },
            }

        # גלאי האירועים דורשים אינדקסים מקומיים שמתחילים באפס לכל חלון.
        window_start = self._window_frames[0].frame_index
        local_frames = tuple(
            FrameDetections(i, f.frame_width, f.frame_height, f.detections)
            for i, f in enumerate(self._window_frames)
        )
        local_tracks = [{**t, "frame_index": i} for i, t in enumerate(self._window_tracks)]

        contact_res = detect_contacts(local_frames, local_tracks, self.contact_config)
        wall_res = detect_wall_impulses(
            local_frames, local_tracks, self.wall, self.wall_config, fps=self.fps
        )
        merged_wall_raw = list(wall_res["events"])
        if self._has_supplemental_wall:
            local_wall_frames = tuple(
                FrameDetections(i, f.frame_width, f.frame_height, f.detections)
                for i, f in enumerate(self._window_wall_frames)
            )
            local_wall_tracks = [
                {**t, "frame_index": i} for i, t in enumerate(self._window_wall_tracks)
            ]
            supp_wall_res = detect_wall_impulses(
                local_wall_frames,
                local_wall_tracks,
                self.wall,
                self.wall_config,
                fps=self.fps,
            )
            c_indices = [int(ev["frame_index"]) for ev in contact_res["events"]]
            strict_win: set[int] = set()
            win_len = len(local_frames)
            for ci, cf in enumerate(c_indices):
                next_cf = c_indices[ci + 1] if ci + 1 < len(c_indices) else win_len
                w_lo = max(0, cf + self._lower_flight)
                w_hi = min(win_len - 1, cf + self._upper_flight, next_cf - 1)
                for f_idx in range(w_lo, w_hi + 1):
                    strict_win.add(f_idx)
            full_w_idx = {int(ev["frame_index"]) for ev in merged_wall_raw}
            for ev in supp_wall_res["events"]:
                ef = int(ev["frame_index"])
                if ef in strict_win and not any(
                    abs(ef - fw) <= self.wall_config.nms_window_frames for fw in full_w_idx
                ):
                    merged_wall_raw.append(ev)
            merged_wall_raw.sort(key=lambda ev: ev["frame_index"])

        # לאחר החישוב מחזירים את אינדקסי האירועים לסקאלה של הסרטון המקורי.
        all_candidates = [_shift_record(c, window_start) for c in contact_res["candidates"]]
        for c in all_candidates:
            self._recent_candidate_frames.add(c["frame_index"])

        contact_candidates = [
            c for c in all_candidates if c["frame_index"] >= self._committed_until
        ]
        contact_events = [
            e
            for e in (_shift_record(ev, window_start) for ev in contact_res["events"])
            if e["frame_index"] >= self._committed_until
            and all(
                abs(e["frame_index"] - ccf) > self.contact_config.grouping_frames
                for ccf in self._committed_contact_frames
            )
        ]
        wall_events = [
            e
            for e in (_shift_record(ev, window_start) for ev in merged_wall_raw)
            if e["frame_index"] >= self._committed_until
            and e["frame_index"] not in self._consumed_wall_frames
        ]
        floor_rejections = [
            e
            for e in (
                _shift_record(ev, window_start) for ev in wall_res.get("floor_rejections", [])
            )
            if e["frame_index"] >= self._committed_until
        ]

        # אירועים שכבר קובעו מסוננים כדי שלא ייספרו שוב בחלון הבא.
        pairing = pair_contacts_and_impacts(
            contact_events=contact_events,
            wall_events=wall_events,
            floor_events=floor_rejections,
            fps=self.fps,
            wall=self.wall,
            wall_distance_m=self.wall_distance_m,
            config=self.pairing_config,
        )
        return {
            "contact_candidates": contact_candidates,
            "contact_events": contact_events,
            "wall_events": wall_events,
            "floor_rejections": floor_rejections,
            "pairing": pairing,
        }

    def _find_quiet_gap_commit(self, eval_res: dict[str, Any]) -> int | None:
        """Find a quiet boundary suitable for committing the active window."""
        if self._next_frame_index == 0:
            return None
        latest_frame = self._next_frame_index - 1
        max_commit = latest_frame - self._overlap
        if max_commit <= self._committed_until:
            return None

        ng = self.contact_config.neighbor_gap_frames
        gf = self.contact_config.grouping_frames
        pairs = eval_res["pairing"]["pairs"]
        unpaired_contacts = eval_res["pairing"]["unpaired_contacts"]

        for commit_before in range(max_commit, self._committed_until, -1):
            if any(
                (commit_before - ng) <= f <= (commit_before + ng)
                for f in self._racket_ball_sample_frames
            ):
                continue
            if any(
                (commit_before - gf) <= f <= commit_before
                for f in self._recent_candidate_frames
            ):
                continue
            if any(
                p["contact_frame"] < commit_before and p["wall_frame"] >= commit_before
                for p in pairs
            ):
                continue
            if any(
                uc["contact_frame"] < commit_before
                and uc["contact_frame"] + self._upper_flight >= commit_before
                for uc in unpaired_contacts
            ):
                continue
            return commit_before
        return None

    def _apply_commit(
        self,
        commit_before: int,
        eval_res: dict[str, Any],
        *,
        hard_cap: bool,
    ) -> None:
        """Move stable window results into the committed history."""
        pairing = eval_res["pairing"]

        kept_pairs = []
        for p in pairing["pairs"]:
            if p["contact_frame"] < commit_before:
                self._committed_shot_entries.append((p["contact_frame"], True, p))
                self._committed_paired_count += 1
                if hard_cap and p["wall_frame"] >= commit_before:
                    self._consumed_wall_frames.add(p["wall_frame"])
                if hard_cap and (commit_before - p["contact_frame"]) <= self.contact_config.grouping_frames:
                    self._committed_contact_frames.add(p["contact_frame"])
            else:
                kept_pairs.append(p)
        pairing["pairs"] = kept_pairs

        kept_unpaired_contacts = []
        for uc in pairing["unpaired_contacts"]:
            if uc["contact_frame"] < commit_before:
                self._committed_shot_entries.append((uc["contact_frame"], False, uc))
                if hard_cap and (commit_before - uc["contact_frame"]) <= self.contact_config.grouping_frames:
                    self._committed_contact_frames.add(uc["contact_frame"])
            else:
                kept_unpaired_contacts.append(uc)
        pairing["unpaired_contacts"] = kept_unpaired_contacts

        kept_candidates = []
        for c in eval_res["contact_candidates"]:
            if c["frame_index"] < commit_before:
                self._committed_contact_candidates_count += 1
            else:
                kept_candidates.append(c)
        eval_res["contact_candidates"] = kept_candidates

        kept_contact_events = []
        for e in eval_res["contact_events"]:
            if e["frame_index"] < commit_before:
                self._committed_accepted_contact_frames.append(e["frame_index"])
            else:
                kept_contact_events.append(e)
        eval_res["contact_events"] = kept_contact_events

        kept_wall_events = []
        for e in eval_res["wall_events"]:
            if e["frame_index"] < commit_before:
                self._committed_wall_impact_frames.append(e["frame_index"])
            else:
                kept_wall_events.append(e)
        eval_res["wall_events"] = kept_wall_events

        kept_floor_rejections = []
        for e in eval_res["floor_rejections"]:
            if e["frame_index"] < commit_before:
                self._committed_floor_rejected_frames.append(e["frame_index"])
            else:
                kept_floor_rejections.append(e)
        eval_res["floor_rejections"] = kept_floor_rejections

        kept_unpaired_walls = []
        for uw in pairing["unpaired_walls"]:
            if uw["wall_frame"] < commit_before:
                self._committed_unpaired_walls.append(uw)
            else:
                kept_unpaired_walls.append(uw)
        pairing["unpaired_walls"] = kept_unpaired_walls

        kept_floor_blocked = []
        for fb in pairing["floor_blocked_attempts"]:
            if fb["contact_frame"] < commit_before:
                self._committed_floor_blocked_attempts.append(fb)
            else:
                kept_floor_blocked.append(fb)
        pairing["floor_blocked_attempts"] = kept_floor_blocked

        self._committed_until = commit_before
        trim_before = commit_before - self._overlap
        while self._window_frames and self._window_frames[0].frame_index < trim_before:
            self._window_frames.popleft()
            self._window_tracks.popleft()
            self._window_wall_frames.popleft()
            self._window_wall_tracks.popleft()

        self._racket_ball_sample_frames = {
            f for f in self._racket_ball_sample_frames if f >= trim_before
        }
        cand_cutoff = commit_before - self.contact_config.grouping_frames
        self._recent_candidate_frames = {
            f for f in self._recent_candidate_frames if f >= cand_cutoff
        }

    def _maybe_commit(self, eval_res: dict[str, Any]) -> None:
        """Commit a window prefix when a suitable boundary is available."""
        commit_before = self._find_quiet_gap_commit(eval_res)
        if commit_before is not None:
            self._apply_commit(commit_before, eval_res, hard_cap=False)
            return

        if (
            self.max_window_frames is not None
            and len(self._window_frames) > self.max_window_frames
            and self._next_frame_index > 0
        ):
            latest_frame = self._next_frame_index - 1
            forced = max(
                self._committed_until + 1,
                latest_frame - self._upper_flight - self._wall_lookahead,
            )
            if forced > self._committed_until:
                self._apply_commit(forced, eval_res, hard_cap=True)

    def _combine_shots(
        self, eval_res: dict[str, Any]
    ) -> tuple[list[dict[str, Any]], int]:
        """Combine committed shots with shots from the active window."""
        combined: list[tuple[int, bool, dict[str, Any]]] = list(
            self._committed_shot_entries
        )
        pairing = eval_res["pairing"]
        for item in pairing["pairs"]:
            combined.append((item["contact_frame"], True, item))
        for item in pairing["unpaired_contacts"]:
            combined.append((item["contact_frame"], False, item))
        combined.sort(key=lambda entry: entry[0])

        shots = [
            self._build_shot(stroke_id, c_frame, is_paired, entry)
            for stroke_id, (c_frame, is_paired, entry) in enumerate(combined, 1)
        ]
        total_paired = self._committed_paired_count + len(pairing["pairs"])
        return shots, total_paired

    def poll_updates(self) -> dict[str, Any]:
        """Evaluate the active window and return incremental shot deltas and live summary."""
        if self._next_frame_index == 0 or not self._dirty:
            summary = (
                dict(self._last_summary)
                if self._last_summary is not None
                else self._empty_summary()
            )
            return {
                "revision": self._revision,
                "analyzed_frames": self._next_frame_index,
                "live_summary": summary,
                "live_events": [],
                "unpaired_walls": list(self._committed_unpaired_walls),
                "changed": False,
            }

        eval_res = self._evaluate_window()
        self._maybe_commit(eval_res)
        all_shots, total_paired = self._combine_shots(eval_res)

        current_by_frame = {s["contact_frame"]: s for s in all_shots}
        live_events: list[dict[str, Any]] = []

        for cf in sorted(set(self._published_shots) | set(current_by_frame)):
            prev_shot = self._published_shots.get(cf)
            curr_shot = current_by_frame.get(cf)
            if prev_shot is None and curr_shot is not None:
                live_events.append(
                    {"action": "added", "contact_frame": cf, "shot": curr_shot}
                )
            elif prev_shot is not None and curr_shot is None:
                live_events.append(
                    {"action": "removed", "contact_frame": cf, "shot": None}
                )
            elif prev_shot != curr_shot:
                live_events.append(
                    {"action": "updated", "contact_frame": cf, "shot": curr_shot}
                )

        speeds = [
            float(s["ball_speed_kmh"])
            for s in all_shots
            if isinstance(s.get("ball_speed_kmh"), (int, float))
            and 0 < s["ball_speed_kmh"] < 250
        ]
        total_detected_walls = len(self._committed_wall_impact_frames) + len(
            eval_res["wall_events"]
        )
        live_summary = {
            "analyzed_frames": self._next_frame_index,
            "total_strokes": len(all_shots),
            "paired_wall_impacts": total_paired,
            "detected_wall_impacts": total_detected_walls,
            "forehands": sum(s["stroke_type"] == "forehand" for s in all_shots),
            "backhands": sum(s["stroke_type"] == "backhand" for s in all_shots),
            "peak_ball_speed_kmh": max(speeds) if speeds else None,
        }

        summary_changed = self._last_summary is None or any(
            live_summary[k] != self._last_summary[k]
            for k in (
                "total_strokes",
                "paired_wall_impacts",
                "detected_wall_impacts",
                "forehands",
                "backhands",
                "peak_ball_speed_kmh",
            )
        )
        changed = bool(live_events) or summary_changed or not self._has_polled
        if changed:
            self._revision += 1

        self._has_polled = True
        self._dirty = False
        self._published_shots = current_by_frame
        self._last_summary = live_summary

        unpaired_walls = sorted(
            self._committed_unpaired_walls + eval_res["pairing"]["unpaired_walls"],
            key=lambda w: w["wall_frame"],
        )

        return {
            "revision": self._revision,
            "analyzed_frames": self._next_frame_index,
            "live_summary": dict(live_summary),
            "live_events": live_events,
            "unpaired_walls": unpaired_walls,
            "changed": changed,
        }

    def finalize(self, *, video_sha256: str | None = None) -> dict[str, Any]:
        """Evaluate remaining active frames and return the full batch-compatible result."""
        eval_res = self._evaluate_window()
        shots, total_paired = self._combine_shots(eval_res)
        pairing = eval_res["pairing"]

        speeds = [
            float(s["ball_speed_kmh"])
            for s in shots
            if isinstance(s.get("ball_speed_kmh"), (int, float))
            and 0 < s["ball_speed_kmh"] < 250
        ]

        accepted_contact_frames = sorted(
            self._committed_accepted_contact_frames
            + [e["frame_index"] for e in eval_res["contact_events"]]
        )
        wall_impact_frames = sorted(
            self._committed_wall_impact_frames
            + [e["frame_index"] for e in eval_res["wall_events"]]
        )
        floor_rejected_frames = sorted(
            self._committed_floor_rejected_frames
            + [e["frame_index"] for e in eval_res["floor_rejections"]]
        )
        unpaired_walls = sorted(
            self._committed_unpaired_walls + pairing["unpaired_walls"],
            key=lambda w: w["wall_frame"],
        )
        floor_blocked_attempts = sorted(
            self._committed_floor_blocked_attempts + pairing["floor_blocked_attempts"],
            key=lambda a: (a["contact_frame"], a["wall_frame"]),
        )
        contact_candidates = self._committed_contact_candidates_count + len(
            eval_res["contact_candidates"]
        )

        return {
            "summary": {
                "video_sha256": video_sha256,
                "total_strokes": len(shots),
                "paired_wall_impacts": total_paired,
                "valid_wall_impacts": sum(
                    s["wall_impact_status"] == "paired" for s in shots
                ),
                "forehands": sum(s["stroke_type"] == "forehand" for s in shots),
                "backhands": sum(s["stroke_type"] == "backhand" for s in shots),
                "peak_ball_speed_kmh": max(speeds) if speeds else None,
                "average_ball_speed_kmh": round(sum(speeds) / len(speeds), 2)
                if speeds
                else None,
                "fps": self.fps,
                "wall_distance_m": self.wall_distance_m,
                "handedness": self.handedness,
                "contact_suppression": self.contact_config.suppression,
                "coaching_context": summarize_coaching_context(shots),
                "sequence_coaching": analyze_sequence_coaching(shots, self.fps),
            },
            "shots": shots,
            "debug": {
                "contact_candidates": contact_candidates,
                "accepted_contact_frames": accepted_contact_frames,
                "wall_impact_frames": wall_impact_frames,
                "floor_rejected_frames": floor_rejected_frames,
                "unpaired_walls": unpaired_walls,
                "floor_blocked_attempts": floor_blocked_attempts,
            },
        }
