"""Unit tests for OnnxDetector (Stage C1) using a mocked ORT session."""

from __future__ import annotations

from pathlib import Path
from types import SimpleNamespace
from unittest.mock import patch

import numpy as np
import pytest

from tennis_ai_coach.detection.local import DetectorCancelled
from tennis_ai_coach.detection.onnx_detector import (
    OnnxDetector,
    build_trt_provider_options,
    select_ort_providers,
)


class _FakeSession:
    def __init__(self, boxes: np.ndarray, logits: np.ndarray) -> None:
        self._boxes = boxes
        self._logits = logits
        self.last_input: np.ndarray | None = None

    def get_inputs(self) -> list[SimpleNamespace]:
        return [SimpleNamespace(name="input")]

    def run(self, _output_names: None, feeds: dict[str, np.ndarray]) -> list[np.ndarray]:
        self.last_input = feeds["input"]
        return [self._boxes, self._logits]


def test_select_ort_providers_priority() -> None:
    avail = ["TensorrtExecutionProvider", "CUDAExecutionProvider", "CPUExecutionProvider"]
    assert select_ort_providers("tensorrt", avail) == avail
    assert select_ort_providers("auto", avail) == ["CUDAExecutionProvider", "CPUExecutionProvider"]
    assert select_ort_providers("cpu", avail) == ["CPUExecutionProvider"]
    assert select_ort_providers("auto", ["CPUExecutionProvider"]) == ["CPUExecutionProvider"]


def test_onnx_detector_decodes_boxes_and_threshold_override(tmp_path: Path) -> None:
    weights = tmp_path / "rfdetr_small_v2.onnx"
    weights.write_bytes(b"fake-onnx-model")

    boxes = np.array([[[0.5, 0.25, 0.1, 0.2], [0.2, 0.5, 0.3, 0.4]]], dtype=np.float32)
    logits = np.array([[[-5.0, -5.0, 2.0, -5.0], [-5.0, -0.5, -5.0, -5.0]]], dtype=np.float32)
    sess = _FakeSession(boxes, logits)

    det = OnnxDetector(weights, confidence=0.5, class_id_offset=1, session=sess)
    frame = np.zeros((400, 800, 3), dtype=np.uint8)

    res = det.predict(frame, frame_index=7)
    assert res.frame_index == 7
    assert sess.last_input is not None and sess.last_input.shape == (1, 3, 512, 512)
    assert len(res.detections) == 1
    d = res.detections[0]
    assert d.label == "tennis_ball"
    assert d.x == pytest.approx(400.0)
    assert d.y == pytest.approx(100.0)
    assert d.width == pytest.approx(80.0)
    assert d.height == pytest.approx(80.0)

    res_low = det.predict(frame, frame_index=8, threshold=0.3)
    assert len(res_low.detections) == 2
    assert {item.label for item in res_low.detections} == {"tennis_ball", "player"}


def test_onnx_detector_cancellation(tmp_path: Path) -> None:
    weights = tmp_path / "rfdetr_small_v2.onnx"
    weights.write_bytes(b"fake-onnx-model")
    sess = _FakeSession(np.zeros((1, 1, 4), dtype=np.float32), np.zeros((1, 1, 4), dtype=np.float32))
    det = OnnxDetector(weights, session=sess)
    det.cancellation_check = lambda: True
    with pytest.raises(DetectorCancelled):
        det.predict(np.zeros((100, 100, 3), dtype=np.uint8), 0)


def test_build_trt_provider_options_enables_fp16_and_cache(tmp_path: Path) -> None:
    opts = build_trt_provider_options(tmp_path / "trt_cache", fp16=True)
    assert opts["trt_fp16_enable"] is True
    assert opts["trt_engine_cache_enable"] is True
    assert opts["trt_engine_cache_path"] == str(tmp_path / "trt_cache")


def test_onnx_detector_configures_trt_fp16_and_falls_back_on_error(tmp_path: Path) -> None:
    weights = tmp_path / "rfdetr_small_v2.onnx"
    weights.write_bytes(b"fake-onnx-model")
    calls: list[list[object]] = []

    class _FakeOrtSess(_FakeSession):
        def get_providers(self) -> list[str]:
            return ["CUDAExecutionProvider", "CPUExecutionProvider"]

    def _fake_inference_session(_path: str, *, sess_options: object, providers: list[object]) -> _FakeOrtSess:
        calls.append(providers)
        first = providers[0]
        if isinstance(first, tuple) and first[0] == "TensorrtExecutionProvider":
            raise RuntimeError("TensorRT DLL missing")
        return _FakeOrtSess(
            np.zeros((1, 1, 4), dtype=np.float32),
            np.zeros((1, 1, 4), dtype=np.float32),
        )

    fake_ort = SimpleNamespace(
        GraphOptimizationLevel=SimpleNamespace(ORT_ENABLE_ALL=99),
        SessionOptions=lambda: SimpleNamespace(),
        get_available_providers=lambda: [
            "TensorrtExecutionProvider",
            "CUDAExecutionProvider",
            "CPUExecutionProvider",
        ],
        InferenceSession=_fake_inference_session,
    )

    with patch.dict("sys.modules", {"onnxruntime": fake_ort}):
        det = OnnxDetector(
            weights,
            device="tensorrt",
            trt_fp16=True,
            trt_cache_dir=tmp_path / "trt_cache",
        )

    assert len(calls) == 2
    assert isinstance(calls[0][0], tuple)
    assert calls[0][0][0] == "TensorrtExecutionProvider"
    assert calls[0][0][1]["trt_fp16_enable"] is True
    assert calls[0][0][1]["trt_engine_cache_enable"] is True
    assert calls[1] == ["CUDAExecutionProvider", "CPUExecutionProvider"]
    assert det.active_provider == "CUDAExecutionProvider"
