"""In-process ONNX Runtime detector for RF-DETR Small (Stage C1)."""

from __future__ import annotations

import hashlib
import json
import logging
import os
from collections.abc import Callable
from pathlib import Path
from typing import Any

import cv2
import numpy as np

from .local import DetectorCancelled
from .models import Detection, FrameDetections

logger = logging.getLogger(__name__)

CLASSES = ("player", "tennis_ball", "tennis_racket")
# Precomputed (256, 3) float32 lookup tables for ImageNet-normalized RGB output from BGR uint8.
_RGB_NORM_LUTS = tuple(
    ((np.arange(256, dtype=np.float32) / 255.0) - mean) / std
    for mean, std in zip((0.485, 0.456, 0.406), (0.229, 0.224, 0.225), strict=True)
)


def _register_bundled_cuda_dlls() -> None:
    """Expose bundled CUDA 12, cuDNN 9, and TensorRT 10 DLLs on Windows when present."""
    if os.name != "nt":
        return
    project_root = Path(__file__).resolve().parents[3]
    candidates = [
        project_root / ".venv-rfdetr-train" / "Lib" / "site-packages" / "tensorrt_libs",
        project_root / ".venv-rfdetr-train" / "Lib" / "site-packages" / "torch" / "lib",
        project_root / ".venv-rfdetr-train" / "Lib" / "site-packages" / "nvidia" / "cuda_runtime" / "bin",
        project_root / ".venv" / "Lib" / "site-packages" / "tensorrt_libs",
        project_root / ".venv" / "Lib" / "site-packages" / "torch" / "lib",
        project_root / ".venv" / "Lib" / "site-packages" / "nvidia" / "cuda_runtime" / "bin",
    ]
    current_path = os.environ.get("PATH", "")
    for dll_dir in candidates:
        if dll_dir.is_dir():
            if hasattr(os, "add_dll_directory"):
                os.add_dll_directory(str(dll_dir))
            dir_str = str(dll_dir)
            if dir_str.lower() not in current_path.lower():
                current_path = f"{dir_str};{current_path}"
    os.environ["PATH"] = current_path


def build_trt_provider_options(cache_dir: Path, *, fp16: bool = True) -> dict[str, Any]:
    """Return TensorrtExecutionProvider options enabling FP16 and persistent engine caching."""
    return {
        "trt_fp16_enable": bool(fp16),
        "trt_engine_cache_enable": True,
        "trt_engine_cache_path": str(cache_dir),
    }


def _strip_tensorrt(providers: list[str | tuple[str, dict[str, Any]]]) -> list[str | tuple[str, dict[str, Any]]]:
    return [
        p
        for p in providers
        if (p[0] if isinstance(p, tuple) else p) != "TensorrtExecutionProvider"
    ]


def select_ort_providers(device: str, available: list[str] | tuple[str, ...]) -> list[str]:
    """Select ONNX Runtime execution providers in priority order for the requested device."""
    req = (device or "auto").lower()
    avail_set = set(available)
    providers: list[str] = []
    if req == "tensorrt" and "TensorrtExecutionProvider" in avail_set:
        providers.append("TensorrtExecutionProvider")
    if req in ("auto", "cuda", "tensorrt") and "CUDAExecutionProvider" in avail_set:
        providers.append("CUDAExecutionProvider")
    if "CPUExecutionProvider" in avail_set or not providers:
        providers.append("CPUExecutionProvider")
    return providers


def _load_class_offset(weights: Path) -> int:
    for meta_name in ("onnx_metadata.json", "model_metadata.json"):
        meta_path = weights.parent / meta_name
        if meta_path.is_file():
            try:
                meta = json.loads(meta_path.read_text(encoding="utf-8"))
                if meta.get("class_id_offset") in (0, 1):
                    return int(meta["class_id_offset"])
            except (OSError, ValueError):
                pass
    return 1


def _sigmoid(x: np.ndarray) -> np.ndarray:
    clipped = np.clip(x, -60.0, 60.0)
    return 1.0 / (1.0 + np.exp(-clipped))


class OnnxDetector:
    """In-process RF-DETR detector backed by ONNX Runtime (CUDA / TensorRT / CPU)."""

    supports_pipeline_overlap = True
    supports_threshold_override = True

    def __init__(
        self,
        weights: Path,
        device: str = "auto",
        confidence: float = 0.50,
        *,
        input_size: int = 512,
        class_id_offset: int | None = None,
        session: Any = None,
        trt_fp16: bool = True,
        trt_cache_dir: Path | None = None,
    ) -> None:
        self.weights = Path(weights)
        if not self.weights.is_file():
            raise FileNotFoundError(f"ONNX detector weights not found: {self.weights}")
        with self.weights.open("rb") as stream:
            digest = hashlib.file_digest(stream, "sha256").hexdigest()
        self.confidence = float(confidence)
        self.input_size = int(input_size)
        self.trt_fp16 = bool(trt_fp16)
        self.trt_cache_dir = (
            Path(trt_cache_dir) if trt_cache_dir is not None else (self.weights.parent / "trt_cache")
        )
        self.class_id_offset = (
            int(class_id_offset) if class_id_offset is not None else _load_class_offset(self.weights)
        )
        self.model_id = f"onnx-rfdetr-sha256:{digest}:confidence:{self.confidence}"
        self.cancellation_check: Callable[[], bool] = lambda: False

        if session is not None:
            self.session = session
            self.providers = list(session.get_providers()) if hasattr(session, "get_providers") else ["mock"]
        else:
            _register_bundled_cuda_dlls()
            try:
                import onnxruntime as ort
            except ImportError as exc:
                raise RuntimeError(
                    "onnxruntime is not installed. Run `pip install onnxruntime-gpu` (or `onnxruntime`) in .venv."
                ) from exc
            requested = select_ort_providers(device, ort.get_available_providers())
            provider_entries: list[str | tuple[str, dict[str, Any]]] = []
            for ep in requested:
                if ep == "TensorrtExecutionProvider":
                    self.trt_cache_dir.mkdir(parents=True, exist_ok=True)
                    provider_entries.append(
                        (
                            "TensorrtExecutionProvider",
                            build_trt_provider_options(self.trt_cache_dir, fp16=self.trt_fp16),
                        )
                    )
                else:
                    provider_entries.append(ep)

            sess_options = ort.SessionOptions()
            sess_options.graph_optimization_level = ort.GraphOptimizationLevel.ORT_ENABLE_ALL
            try:
                self.session = ort.InferenceSession(
                    str(self.weights),
                    sess_options=sess_options,
                    providers=provider_entries,
                )
            except Exception as exc:
                fallback_entries = _strip_tensorrt(provider_entries)
                if not fallback_entries or len(fallback_entries) == len(provider_entries):
                    raise
                logger.warning(
                    "TensorRT session initialization failed (%s); falling back to %s",
                    exc,
                    fallback_entries,
                )
                self.session = ort.InferenceSession(
                    str(self.weights),
                    sess_options=sess_options,
                    providers=fallback_entries,
                )
            self.providers = list(self.session.get_providers())

        self.active_provider = self.providers[0] if self.providers else "unknown"
        self._input_name = self.session.get_inputs()[0].name

    def _preprocess(self, frame_bgr: np.ndarray) -> np.ndarray:
        size = self.input_size
        resized = cv2.resize(frame_bgr, (size, size), interpolation=cv2.INTER_LINEAR)
        out = np.empty((1, 3, size, size), dtype=np.float32)
        out[0, 0] = _RGB_NORM_LUTS[0][resized[:, :, 2]]
        out[0, 1] = _RGB_NORM_LUTS[1][resized[:, :, 1]]
        out[0, 2] = _RGB_NORM_LUTS[2][resized[:, :, 0]]
        return out

    def predict(
        self,
        frame_bgr: Any,
        frame_index: int = 0,
        *,
        threshold: float | None = None,
    ) -> FrameDetections:
        if self.cancellation_check():
            raise DetectorCancelled("ONNX detection cancelled")
        if frame_bgr.dtype != np.uint8 or frame_bgr.ndim != 3 or frame_bgr.shape[2] != 3:
            raise ValueError("Detector frame must be an 8-bit BGR image")

        height, width = frame_bgr.shape[:2]
        req_threshold = self.confidence if threshold is None else float(threshold)
        inp = self._preprocess(frame_bgr)
        outputs = self.session.run(None, {self._input_name: inp})
        if len(outputs) < 2:
            raise RuntimeError("Unexpected ONNX output count; expected (boxes, logits)")

        boxes = np.asarray(outputs[0], dtype=np.float32)
        logits = np.asarray(outputs[1], dtype=np.float32)
        if boxes.ndim == 3:
            boxes = boxes[0]
        if logits.ndim == 3:
            logits = logits[0]

        probs = _sigmoid(logits)
        class_ids = np.argmax(probs, axis=-1)
        scores = np.max(probs, axis=-1)

        detections: list[Detection] = []
        for box, score, raw_cls in zip(boxes, scores, class_ids, strict=False):
            score_f = float(score)
            if score_f < req_threshold:
                continue
            category = int(raw_cls) - self.class_id_offset
            if category not in range(len(CLASSES)):
                continue
            cx, cy, bw, bh = map(float, box)
            if max(abs(cx), abs(cy), abs(bw), abs(bh)) <= 2.0:
                cx *= width
                cy *= height
                bw *= width
                bh *= height
            if bw > 0.0 and bh > 0.0:
                detections.append(Detection(CLASSES[category], score_f, cx, cy, bw, bh))
        return FrameDetections(frame_index, width, height, tuple(detections))

    def close(self) -> None:
        self.session = None
