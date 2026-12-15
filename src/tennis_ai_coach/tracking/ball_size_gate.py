# מטרת הקובץ: סינון חריגות גודל של כדור בזמן ריצה באמצעות חציון רץ, למניעת זיהויי שווא של נעליים ועצמים גדולים.
"""Streaming running-median ball size gate for rejecting oversized false-positive detections."""

from __future__ import annotations

import math
from collections import deque
from dataclasses import dataclass
from typing import Any

from tennis_ai_coach.detection.models import Detection, FrameDetections


@dataclass(frozen=True)
class BallSizeGateConfig:
    """Configuration for the streaming running-median ball size gate."""

    min_confidence: float = 0.50
    reference_min_confidence: float = 0.50
    max_ratio: float = 2.2
    min_samples: int = 15
    max_history: int = 250
    ball_label: str = "tennis_ball"

    def __post_init__(self) -> None:
        if not 0.0 <= self.min_confidence <= 1.0:
            raise ValueError("min_confidence must be between 0 and 1")
        if not self.min_confidence <= self.reference_min_confidence <= 1.0:
            raise ValueError("reference_min_confidence must be in [min_confidence, 1]")
        if not math.isfinite(self.max_ratio) or self.max_ratio <= 1.0:
            raise ValueError("max_ratio must be finite and > 1.0")
        if self.min_samples < 1:
            raise ValueError("min_samples must be >= 1")
        if self.max_history < self.min_samples:
            raise ValueError("max_history must be >= min_samples")
        if not self.ball_label:
            raise ValueError("ball_label must not be empty")


class BallSizeGateFilter:
    """Causal streaming filter that drops oversized high-confidence ball detections.

    Calibrates a running median of ``min(width, height)`` across accepted ball detections
    and rejects detections whose minor side exceeds ``max_ratio * running_median``.
    Lower-confidence detections below ``min_confidence`` pass through untouched so
    downstream near-wall ByteTrack association remains unaffected.
    """

    def __init__(self, config: BallSizeGateConfig | None = None) -> None:
        self.config = config or BallSizeGateConfig()
        self._history: deque[float] = deque(maxlen=self.config.max_history)
        self._filtered_count = 0
        self._last_median_px: float | None = None

    @property
    def current_median_px(self) -> float | None:
        """Return the current running median minor side in pixels, or None during warmup."""
        if len(self._history) < self.config.min_samples:
            return None
        ordered = sorted(self._history)
        n = len(ordered)
        mid = n // 2
        if n % 2 == 1:
            return float(ordered[mid])
        return 0.5 * (ordered[mid - 1] + ordered[mid])

    @property
    def stats(self) -> dict[str, Any]:
        """Return runtime statistics for diagnostics and timings."""
        return {
            "filtered": self._filtered_count,
            "samples": len(self._history),
            "median_min_side_px": self._last_median_px,
        }

    def filter_frame(self, frame_detections: FrameDetections) -> FrameDetections:
        """Apply the causal size gate to one sequential frame of detections."""
        cfg = self.config
        median_px = self.current_median_px
        self._last_median_px = median_px
        threshold_px = cfg.max_ratio * median_px if median_px is not None else None

        kept: list[Detection] = []
        accepted_refs: list[float] = []
        dropped_any = False

        for det in frame_detections.detections:
            if det.label != cfg.ball_label or det.confidence < cfg.min_confidence:
                kept.append(det)
                continue
            min_side = min(det.width, det.height)
            if threshold_px is not None and min_side > threshold_px:
                self._filtered_count += 1
                dropped_any = True
                continue
            kept.append(det)
            if det.confidence >= cfg.reference_min_confidence:
                accepted_refs.append(min_side)

        if accepted_refs:
            self._history.extend(accepted_refs)
            self._last_median_px = self.current_median_px

        if not dropped_any:
            return frame_detections
        return FrameDetections(
            frame_index=frame_detections.frame_index,
            frame_width=frame_detections.frame_width,
            frame_height=frame_detections.frame_height,
            detections=tuple(kept),
        )


def build_ball_size_gate(settings: Any) -> BallSizeGateFilter | None:
    """Construct a configured BallSizeGateFilter from AppSettings, or None when disabled."""
    if not bool(getattr(settings, "ball_size_gate", True)):
        return None
    det_conf = float(getattr(settings, "detector_confidence", 0.50))
    return BallSizeGateFilter(
        BallSizeGateConfig(
            min_confidence=det_conf,
            reference_min_confidence=det_conf,
            max_ratio=float(getattr(settings, "ball_size_gate_max_ratio", 2.2)),
            min_samples=int(getattr(settings, "ball_size_gate_min_samples", 15)),
            ball_label=str(getattr(settings, "ball_class", "tennis_ball")),
        )
    )
