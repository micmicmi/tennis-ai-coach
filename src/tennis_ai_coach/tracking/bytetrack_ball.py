# מטרת הקובץ: שיוך דו-שלבי (ByteTrack-style) לשחזור כדורים מטושטשים בקירות קרובים תוך שמירת קואורדינטות Raw.
"""Ball-adapted Two-Stage ByteTrack filter preserving RAW RF-DETR coordinates.

Designed for near-wall / indoor sessions (wall_coverage_ratio >= 0.42), where
motion-blurred balls drop into the [0.15, 0.50) confidence band while the
background remains clean.

Key design properties (ADR-039):
- Stage 1 associates active ball tracks with high-confidence detections (>= 0.50)
  using constant-velocity predicted centroid distance gating.
- Stage 2 (ByteTrack core) associates unmatched active tracks (>= 2 hits) with
  low-confidence detections ([0.15, 0.50)) within a tighter motion gate.
- Emitted ball detections preserve the EXACT RAW RF-DETR box coordinates
  (x, y, width, height) — never Kalman-smoothed positions — so downstream
  wall_impact impulse (Δvy) remains crisp.
- Non-ball detections (player, tennis_racket) are strictly filtered to >= high_threshold.
"""

from __future__ import annotations

import math
from dataclasses import dataclass, field

from tennis_ai_coach.detection.models import Detection, FrameDetections


@dataclass(frozen=True)
class ByteTrackBallConfig:
    """Configuration for the near-wall two-stage ball association filter."""

    high_threshold: float = 0.50
    low_threshold: float = 0.15
    max_lost_frames: int = 8
    min_hits_for_low_stage: int = 2
    max_dt_for_low_stage: int = 3
    max_gate_high_px: float = 220.0
    max_gate_low_px: float = 140.0
    reference_height_px: float = 1920.0
    reference_fps: float = 30.0
    promoted_confidence: float = 0.55
    suppress_static_decoys: bool = False
    static_decoy_min_hits: int = 10
    static_decoy_max_span_px: float = 18.0
    ball_label: str = "tennis_ball"


@dataclass
class _BallTrack:
    """Lightweight constant-velocity track used strictly for gating & association."""

    track_id: int
    x: float
    y: float
    w: float
    h: float
    vx: float = 0.0
    vy: float = 0.0
    last_frame: int = 0
    hits: int = 1
    lost: int = 0
    min_x: float = 0.0
    max_x: float = 0.0
    min_y: float = 0.0
    max_y: float = 0.0
    last_conf: float = 0.0
    _init_done: bool = field(default=False, repr=False)

    def __post_init__(self) -> None:
        self.min_x = self.max_x = self.x
        self.min_y = self.max_y = self.y

    def predict(self, frame_idx: int) -> tuple[float, float]:
        dt = max(1, frame_idx - self.last_frame)
        return self.x + self.vx * dt, self.y + self.vy * dt

    def update(self, det: Detection, frame_idx: int, *, alpha_vel: float) -> None:
        dt = max(1, frame_idx - self.last_frame)
        inst_vx = (det.x - self.x) / dt
        inst_vy = (det.y - self.y) / dt
        self.x = det.x
        self.y = det.y
        self.w = 0.5 * det.width + 0.5 * self.w
        self.h = 0.5 * det.height + 0.5 * self.h
        self.vx = alpha_vel * inst_vx + (1.0 - alpha_vel) * self.vx
        self.vy = alpha_vel * inst_vy + (1.0 - alpha_vel) * self.vy
        self.last_frame = frame_idx
        self.hits += 1
        self.lost = 0
        self.last_conf = det.confidence
        self.min_x = min(self.min_x, det.x)
        self.max_x = max(self.max_x, det.x)
        self.min_y = min(self.min_y, det.y)
        self.max_y = max(self.max_y, det.y)

    def is_static_decoy(self, min_hits: int, max_span_px: float) -> bool:
        if self.hits < min_hits:
            return False
        return math.hypot(self.max_x - self.min_x, self.max_y - self.min_y) < max_span_px


class ByteTrackBallFilter:
    """Stateful streaming filter applying Two-Stage ByteTrack to RF-DETR ball detections."""

    def __init__(
        self,
        *,
        fps: float,
        height_px: int,
        config: ByteTrackBallConfig | None = None,
    ) -> None:
        self.config = config or ByteTrackBallConfig()
        res_scale = float(height_px) / self.config.reference_height_px if height_px > 0 else 1.0
        fps_scale = self.config.reference_fps / max(float(fps), 15.0)
        self._max_gate_high = self.config.max_gate_high_px * res_scale * fps_scale
        self._max_gate_low = self.config.max_gate_low_px * res_scale * fps_scale
        self._tracks: list[_BallTrack] = []
        self._next_id = 1
        self.stats: dict[str, int] = {
            "high_matched": 0,
            "low_recovered": 0,
            "static_suppressed": 0,
        }

    def filter_frame(self, frame_detections: FrameDetections) -> FrameDetections:
        """Process one FrameDetections sequentially and return filtered detections with RAW ball coords."""
        cfg = self.config
        f_idx = frame_detections.frame_index
        ball_label = cfg.ball_label

        non_balls = [
            d for d in frame_detections.detections if d.label != ball_label and d.confidence >= cfg.high_threshold
        ]
        high_balls = [
            d for d in frame_detections.detections if d.label == ball_label and d.confidence >= cfg.high_threshold
        ]
        low_balls = [
            d
            for d in frame_detections.detections
            if d.label == ball_label and cfg.low_threshold <= d.confidence < cfg.high_threshold
        ]

        matched_track_ids: set[int] = set()
        used_high: set[int] = set()

        # Stage 1: match active tracks to high-confidence balls
        pairs_stage1: list[tuple[float, int, int]] = []
        for ti, tr in enumerate(self._tracks):
            px, py = tr.predict(f_idx)
            dt = max(1, f_idx - tr.last_frame)
            gate = self._max_gate_high * min(dt, 3)
            for di, det in enumerate(high_balls):
                dist = math.hypot(det.x - px, det.y - py)
                if dist <= gate:
                    pairs_stage1.append((dist, ti, di))
        pairs_stage1.sort(key=lambda item: item[0])

        matched_high: list[tuple[_BallTrack, Detection]] = []
        for _, ti, di in pairs_stage1:
            tr = self._tracks[ti]
            if tr.track_id in matched_track_ids or di in used_high:
                continue
            det = high_balls[di]
            tr.update(det, f_idx, alpha_vel=0.50)
            matched_track_ids.add(tr.track_id)
            used_high.add(di)
            matched_high.append((tr, det))
            self.stats["high_matched"] += 1

        # Stage 2 (ByteTrack core): match unmatched active tracks to low-confidence balls
        pairs_stage2: list[tuple[float, int, int]] = []
        for ti, tr in enumerate(self._tracks):
            if tr.track_id in matched_track_ids or tr.hits < cfg.min_hits_for_low_stage:
                continue
            if cfg.suppress_static_decoys and tr.is_static_decoy(
                cfg.static_decoy_min_hits, cfg.static_decoy_max_span_px
            ):
                continue
            dt = max(1, f_idx - tr.last_frame)
            if dt > cfg.max_dt_for_low_stage:
                continue
            px, py = tr.predict(f_idx)
            gate = self._max_gate_low * min(dt, 2)
            for di, det in enumerate(low_balls):
                dist = math.hypot(det.x - px, det.y - py)
                if dist <= gate:
                    pairs_stage2.append((dist, ti, di))
        pairs_stage2.sort(key=lambda item: item[0])

        matched_low: list[tuple[_BallTrack, Detection]] = []
        used_low: set[int] = set()
        for _, ti, di in pairs_stage2:
            tr = self._tracks[ti]
            if tr.track_id in matched_track_ids or di in used_low:
                continue
            det = low_balls[di]
            tr.update(det, f_idx, alpha_vel=0.45)
            matched_track_ids.add(tr.track_id)
            used_low.add(di)
            matched_low.append((tr, det))
            self.stats["low_recovered"] += 1

        # Spawn new tracks from unmatched high-confidence balls
        for di, det in enumerate(high_balls):
            if di in used_high:
                continue
            tr = _BallTrack(
                track_id=self._next_id,
                x=det.x,
                y=det.y,
                w=det.width,
                h=det.height,
                last_frame=f_idx,
                last_conf=det.confidence,
            )
            self._next_id += 1
            self._tracks.append(tr)
            matched_track_ids.add(tr.track_id)
            matched_high.append((tr, det))

        # Age and prune stale tracks
        surviving: list[_BallTrack] = []
        for tr in self._tracks:
            if tr.track_id not in matched_track_ids:
                tr.lost += 1
            if tr.lost <= cfg.max_lost_frames:
                surviving.append(tr)
        self._tracks = surviving

        # Select active ball (prefer high-conf over low-conf; emit RAW RF-DETR box coordinates)
        if cfg.suppress_static_decoys:
            cand_high = [
                pair
                for pair in matched_high
                if not pair[0].is_static_decoy(cfg.static_decoy_min_hits, cfg.static_decoy_max_span_px)
            ]
            cand_low = [
                pair
                for pair in matched_low
                if not pair[0].is_static_decoy(cfg.static_decoy_min_hits, cfg.static_decoy_max_span_px)
            ]
            self.stats["static_suppressed"] += len(matched_high) - len(cand_high)
        else:
            cand_high = matched_high
            cand_low = matched_low

        selected_det: Detection | None = None
        if cand_high:
            _, selected_det = max(cand_high, key=lambda pair: (pair[0].hits >= 2, pair[1].confidence))
        elif cand_low:
            _, selected_det = max(cand_low, key=lambda pair: (pair[0].hits, pair[1].confidence))

        emitted_balls: list[Detection] = []
        if selected_det is not None:
            emitted_balls.append(
                Detection(
                    label=selected_det.label,
                    confidence=max(selected_det.confidence, cfg.promoted_confidence),
                    x=selected_det.x,
                    y=selected_det.y,
                    width=selected_det.width,
                    height=selected_det.height,
                )
            )

        return FrameDetections(
            frame_index=f_idx,
            frame_width=frame_detections.frame_width,
            frame_height=frame_detections.frame_height,
            detections=tuple(non_balls + emitted_balls),
        )
