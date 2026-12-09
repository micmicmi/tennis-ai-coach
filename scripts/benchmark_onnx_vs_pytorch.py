"""Benchmark OnnxDetector vs PyTorch LocalDetector on a sample video (Stage C1)."""

from __future__ import annotations

import argparse
import statistics
import time
from pathlib import Path

import cv2

from tennis_ai_coach.config import AppSettings
from tennis_ai_coach.detection.local import LocalDetector
from tennis_ai_coach.detection.onnx_detector import OnnxDetector


def main() -> None:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("video", type=Path, help="Input video path")
    parser.add_argument(
        "--onnx",
        type=Path,
        default=Path("models/rfdetr_small_hard_frames_v2/rfdetr_small_v2.onnx"),
    )
    parser.add_argument("--max-frames", type=int, default=60)
    parser.add_argument("--device", type=str, default="auto")
    args = parser.parse_args()

    settings = AppSettings()
    cap = cv2.VideoCapture(str(args.video))
    frames = []
    while len(frames) < args.max_frames:
        ok, frame = cap.read()
        if not ok:
            break
        frames.append(frame)
    cap.release()

    onnx_det = OnnxDetector(args.onnx, device=args.device, confidence=settings.detector_confidence)
    pt_det = LocalDetector(
        Path(settings.local_detector_python),
        Path("scripts/local_detector_worker.py"),
        Path(settings.local_detector_weights),
        args.device,
        settings.detector_confidence,
    )

    try:
        onnx_det.predict(frames[0], 0)
        pt_det.predict(frames[0], 0)

        onnx_ms, pt_ms = [], []
        count_deltas = []
        for idx, frame in enumerate(frames):
            t0 = time.perf_counter()
            o_res = onnx_det.predict(frame, idx)
            onnx_ms.append((time.perf_counter() - t0) * 1000.0)

            t1 = time.perf_counter()
            p_res = pt_det.predict(frame, idx)
            pt_ms.append((time.perf_counter() - t1) * 1000.0)

            count_deltas.append(abs(len(o_res.detections) - len(p_res.detections)))

        print(f"Frames: {len(frames)} | Providers: {onnx_det.providers}")
        print(f"PyTorch p50: {statistics.median(pt_ms):.1f} ms | ONNX p50: {statistics.median(onnx_ms):.1f} ms")
        print(f"Speedup: {statistics.median(pt_ms) / max(statistics.median(onnx_ms), 1e-6):.2f}x")
        print(f"Mean detection count delta: {statistics.mean(count_deltas):.3f}")
    finally:
        onnx_det.close()
        pt_det.close()


if __name__ == "__main__":
    main()
