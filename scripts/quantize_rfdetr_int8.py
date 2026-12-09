"""Quantize rfdetr_small_v2.onnx to dynamic INT8 for faster CPU inference and benchmark parity."""

from __future__ import annotations

import argparse
import statistics
import time
from pathlib import Path

import cv2
import numpy as np
import onnxruntime as ort
from onnxruntime.quantization import QuantType, quantize_dynamic

_MEAN = np.array([0.485, 0.456, 0.406], dtype=np.float32).reshape(1, 3, 1, 1)
_STD = np.array([0.229, 0.224, 0.225], dtype=np.float32).reshape(1, 3, 1, 1)


def _preprocess(frame_bgr: np.ndarray, size: int = 512) -> np.ndarray:
    rgb = cv2.cvtColor(frame_bgr, cv2.COLOR_BGR2RGB)
    resized = cv2.resize(rgb, (size, size), interpolation=cv2.INTER_LINEAR)
    t = resized.astype(np.float32) / 255.0
    t = np.transpose(t, (2, 0, 1))[None, ...]
    return (t - _MEAN) / _STD


def _predict_counts(sess: ort.InferenceSession, inp_name: str, frame: np.ndarray, conf: float = 0.35) -> tuple[int, bool]:
    inp = _preprocess(frame)
    _, logits = sess.run(None, {inp_name: inp})
    probs = 1.0 / (1.0 + np.exp(-np.clip(logits[0], -60.0, 60.0)))
    # class_id_offset=1 -> classes at indices 1 (ball), 2 (player), 3 (racket)
    cls_probs = probs[:, 1:4]
    cls_ids = np.argmax(cls_probs, axis=1)
    scores = np.max(cls_probs, axis=1)
    keep = scores >= conf
    total = int(np.sum(keep))
    has_ball = bool(np.any(keep & (cls_ids == 0)))
    return total, has_ball


def main() -> None:
    parser = argparse.ArgumentParser(description="Dynamic INT8 quantization + CPU benchmark for RF-DETR ONNX")
    parser.add_argument(
        "--input",
        type=Path,
        default=Path("models/rfdetr_small_hard_frames_v2/rfdetr_small_v2.onnx"),
    )
    parser.add_argument(
        "--output",
        type=Path,
        default=Path("models/rfdetr_small_hard_frames_v2/rfdetr_small_v2_int8.onnx"),
    )
    parser.add_argument(
        "--video",
        type=Path,
        default=Path("demo/gallery/home-session.mp4"),
    )
    parser.add_argument("--frames", type=int, default=20)
    args = parser.parse_args()

    print(f"Quantizing {args.input} -> {args.output} (MatMul/Gemm QUInt8)...")
    t0 = time.perf_counter()
    quantize_dynamic(
        model_input=str(args.input),
        model_output=str(args.output),
        weight_type=QuantType.QUInt8,
        op_types_to_quantize=["MatMul", "Gemm"],
    )
    dt = time.perf_counter() - t0
    in_mb = args.input.stat().st_size / (1024 * 1024)
    out_mb = args.output.stat().st_size / (1024 * 1024)
    print(f"Quantized in {dt:.1f}s | Size: {in_mb:.1f} MB -> {out_mb:.1f} MB ({out_mb / in_mb:.2f}x)")

    # Load benchmark frames
    cap = cv2.VideoCapture(str(args.video))
    frames: list[np.ndarray] = []
    while len(frames) < args.frames:
        ok, frame = cap.read()
        if not ok:
            break
        frames.append(frame)
    cap.release()
    if not frames:
        raise RuntimeError(f"No frames read from {args.video}")

    fp32 = ort.InferenceSession(str(args.input), providers=["CPUExecutionProvider"])
    int8 = ort.InferenceSession(str(args.output), providers=["CPUExecutionProvider"])
    in_fp32 = fp32.get_inputs()[0].name
    in_int8 = int8.get_inputs()[0].name

    # Warmup
    _predict_counts(fp32, in_fp32, frames[0])
    _predict_counts(int8, in_int8, frames[0])

    fp32_ms: list[float] = []
    int8_ms: list[float] = []
    ball_fp32 = 0
    ball_int8 = 0
    ball_match = 0
    count_deltas: list[int] = []

    for frame in frames:
        s = time.perf_counter()
        c1, b1 = _predict_counts(fp32, in_fp32, frame)
        fp32_ms.append((time.perf_counter() - s) * 1000.0)

        s = time.perf_counter()
        c2, b2 = _predict_counts(int8, in_int8, frame)
        int8_ms.append((time.perf_counter() - s) * 1000.0)

        count_deltas.append(abs(c1 - c2))
        if b1:
            ball_fp32 += 1
        if b2:
            ball_int8 += 1
        if b1 == b2:
            ball_match += 1

    p50_fp32 = statistics.median(fp32_ms)
    p50_int8 = statistics.median(int8_ms)
    print(f"CPU Frames: {len(frames)}")
    print(f"FP32 p50: {p50_fp32:.1f} ms | INT8 p50: {p50_int8:.1f} ms | Speedup: {p50_fp32 / p50_int8:.2f}x")
    print(
        f"Mean det count delta: {statistics.mean(count_deltas):.3f} | "
        f"Ball frames FP32={ball_fp32}/{len(frames)} INT8={ball_int8}/{len(frames)} "
        f"agreement={ball_match}/{len(frames)}"
    )


if __name__ == "__main__":
    main()
