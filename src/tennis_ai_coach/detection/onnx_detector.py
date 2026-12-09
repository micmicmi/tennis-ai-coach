"""In-process ONNX Runtime detector for RF-DETR Small (Stage C1)."""

from __future__ import annotations

import hashlib
import json
import os
from collections.abc import Callable
from pathlib import Path
from typing import Any

import cv2
import numpy as np

from .local import DetectorCancelled
from .models import Detection, FrameDetections

CLASSES = ("player", "tennis_ball", "tennis_racket")
_IMAGENET_MEAN = np.array([0.485, 0.456, 0.406], dtype=np.float32).reshape(1, 3, 1, 1)
_IMAGENET_STD = np.array([0.229, 0.224, 0.225], dtype=np.float32).reshape(1, 3, 1, 1)


def _register_bundled_cuda_dlls() -> None:
    """Expose bundled CUDA 12 / cuDNN 9 DLLs from .venv-rfdetr-train on Windows when present."""
    if os.name != "nt":
        return
    project_root = Path(__file__).resolve().parents[3]
    candidates = [
        project_root / ".venv-rfdetr-train" / "Lib" / "site-packages" / "torch" / "lib",
        project_root / ".venv" / "Lib" / "site-packages" / "torch" / "lib",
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
    ) -> None:
        self.weights = Path(weights)
        if not self.weights.is_file():
            raise FileNotFoundError(f"ONNX detector weights not found: {self.weights}")
        with self.weights.open("rb") as stream:
            digest = hashlib.file_digest(stream, "sha256").hexdigest()
        self.confidence = float(confidence)
        self.input_size = int(input_size)
        self.class_id_offset = (
            int(class_id_offset) if class_id_offset is not None else _load_class_offset(self.weights)
        )
        self.model_id = f"onnx-rfdetr-sha256:{digest}:confidence:{self.confidence}"
        self.cancellation_check: Callable[[], bool] = lambda: False

        if session is not None:
            self.session = session
            self.providers = ["mock"]
        else:
            _register_bundled_cuda_dlls()
            try:
                import onnxruntime as ort
            except ImportError as exc:
                raise RuntimeError(
                    "onnxruntime is not installed. Run `pip install onnxruntime-gpu` (or `onnxruntime`) in .venv."
                ) from exc
            requested = select_ort_providers(device, ort.get_available_providers())
            sess_options = ort.SessionOptions()
            sess_options.graph_optimization_level = ort.GraphOptimizationLevel.ORT_ENABLE_ALL
            self.session = ort.InferenceSession(
                str(self.weights),
                sess_options=sess_options,
                providers=requested,
            )
            self.providers = list(self.session.get_providers())

        self._input_name = self.session.get_inputs()[0].name

    def _preprocess(self, frame_bgr: np.ndarray) -> np.ndarray:
        rgb = cv2.cvtColor(frame_bgr, cv2.COLOR_BGR2RGB)
        resized = cv2.resize(rgb, (self.input_size, self.input_size), interpolation=cv2.INTER_LINEAR)
        tensor = resized.astype(np.float32) / 255.0
        tensor = np.transpose(tensor, (2, 0, 1))[None, ...]
        return (tensor - _IMAGENET_MEAN) / _IMAGENET_STD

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
