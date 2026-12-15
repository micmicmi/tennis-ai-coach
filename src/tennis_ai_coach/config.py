# מטרת הקובץ: קריאת הגדרות ריצה ממשתני סביבה ואימות ערכי ברירת המחדל.
"""Runtime configuration for the local Tennis AI Coach web application."""

from __future__ import annotations

import math
import os
import sys
from dataclasses import dataclass
from pathlib import Path

from dotenv import load_dotenv

load_dotenv()

_PROJECT_ROOT = Path(__file__).resolve().parents[2]


def _default_local_detector_python() -> str:
    """Use the dedicated local training venv when present, otherwise current Python."""
    venv_python = _PROJECT_ROOT / ".venv-rfdetr-train" / "Scripts" / "python.exe"
    if venv_python.is_file():
        return ".venv-rfdetr-train/Scripts/python.exe"
    return sys.executable


@dataclass(frozen=True)
class AppSettings:
    """Environment-backed runtime defaults matching locked research configuration."""

    detector_mode: str = os.getenv("DETECTOR_MODE", "local").lower()
    roboflow_api_key: str = os.getenv("ROBOFLOW_API_KEY", "")
    roboflow_api_url: str = os.getenv("ROBOFLOW_API_URL", "https://serverless.roboflow.com")
    roboflow_model_id: str = os.getenv(
        "ROBOFLOW_MODEL_ID",
        "michals-workspace-4yzce/tennis-ai-coach-detector-2-rfdetr-small-t1",
    )
    pose_model_path: str = os.getenv("POSE_MODEL_PATH", "models/pose/pose_landmarker_full.task")
    ball_class: str = os.getenv("BALL_CLASS", "tennis_ball")
    racket_class: str = os.getenv("RACKET_CLASS", "tennis_racket")
    player_class: str = os.getenv("PLAYER_CLASS", "player")
    detector_confidence: float = float(os.getenv("DETECTOR_CONFIDENCE", "0.50"))
    local_detector_python: str = os.getenv(
        "LOCAL_DETECTOR_PYTHON", _default_local_detector_python()
    )
    local_detector_weights: str = os.getenv(
        "LOCAL_DETECTOR_WEIGHTS", "models/rfdetr_small_hard_frames_v2/weights.pt"
    )
    onnx_detector_weights: str = os.getenv(
        "ONNX_DETECTOR_WEIGHTS", "models/rfdetr_small_hard_frames_v2/rfdetr_small_v2.onnx"
    )
    local_detector_device: str = os.getenv("LOCAL_DETECTOR_DEVICE", "auto")
    trt_fp16_enable: bool = os.getenv("TRT_FP16_ENABLE", "1").lower() not in (
        "0",
        "false",
        "no",
    )
    trt_cache_dir: str = os.getenv(
        "TRT_CACHE_DIR", "models/rfdetr_small_hard_frames_v2/trt_cache"
    )
    contact_suppression: str = os.getenv("CONTACT_SUPPRESSION", "nms")
    adaptive_wall_impulse: bool = os.getenv("ADAPTIVE_WALL_IMPULSE", "1").lower() not in (
        "0",
        "false",
        "no",
    )
    windowed_wall_crop: bool = os.getenv("WINDOWED_WALL_CROP", "1").lower() not in (
        "0",
        "false",
        "no",
    )
    wall_crop_max_coverage: float = float(os.getenv("WALL_CROP_MAX_COVERAGE", "0.42"))
    wall_crop_confidence: float = float(os.getenv("WALL_CROP_CONFIDENCE", "0.25"))
    audio_wall_recovery: bool = os.getenv("AUDIO_WALL_RECOVERY", "1").lower() not in (
        "0",
        "false",
        "no",
    )
    near_wall_bytetrack: bool = os.getenv("NEAR_WALL_BYTETRACK", "1").lower() not in (
        "0",
        "false",
        "no",
    )
    bytetrack_low_confidence: float = float(os.getenv("BYTETRACK_LOW_CONFIDENCE", "0.15"))
    ball_size_gate: bool = os.getenv("BALL_SIZE_GATE", "1").lower() not in (
        "0",
        "false",
        "no",
    )
    ball_size_gate_max_ratio: float = float(os.getenv("BALL_SIZE_GATE_MAX_RATIO", "2.2"))
    ball_size_gate_min_samples: int = int(os.getenv("BALL_SIZE_GATE_MIN_SAMPLES", "15"))
    detection_workers: int = max(1, min(8, int(os.getenv("DETECTION_WORKERS", "4"))))
    pose_stride: int = max(1, int(os.getenv("POSE_STRIDE", "3")))
    dashboard_size: int = max(720, min(1280, int(os.getenv("DASHBOARD_SIZE", "720"))))

    def __post_init__(self) -> None:
        if self.detector_mode not in ("auto", "local", "onnx", "cloud"):
            raise ValueError("DETECTOR_MODE must be 'auto', 'local', 'onnx', or 'cloud'")
        if not 0.0 <= self.detector_confidence <= 1.0:
            raise ValueError("DETECTOR_CONFIDENCE must be between 0 and 1")
        if not 0.0 < self.wall_crop_confidence <= 1.0:
            raise ValueError("WALL_CROP_CONFIDENCE must be in (0, 1]")
        if not 0.0 <= self.wall_crop_max_coverage <= 1.0:
            raise ValueError("WALL_CROP_MAX_COVERAGE must be between 0 and 1")
        if not 0.0 < self.bytetrack_low_confidence <= self.detector_confidence:
            raise ValueError("BYTETRACK_LOW_CONFIDENCE must be in (0, DETECTOR_CONFIDENCE]")
        if self.contact_suppression not in ("legacy", "nms"):
            raise ValueError("CONTACT_SUPPRESSION must be 'legacy' or 'nms'")
        if self.pose_stride < 1:
            raise ValueError("POSE_STRIDE must be >= 1")
        if not math.isfinite(self.ball_size_gate_max_ratio) or self.ball_size_gate_max_ratio <= 1.0:
            raise ValueError("BALL_SIZE_GATE_MAX_RATIO must be > 1.0")
        if self.ball_size_gate_min_samples < 1:
            raise ValueError("BALL_SIZE_GATE_MIN_SAMPLES must be >= 1")
