"""Benchmark ONNX CUDA FP32 vs TensorRT FP16 (with engine cache) on real session frames."""

from __future__ import annotations

import argparse
import statistics
import time
from pathlib import Path

from tennis_ai_coach.detection.onnx_detector import OnnxDetector
from tennis_ai_coach.video import VideoReader


def _bench_provider(
    onnx_path: Path,
    frames: list,
    device: str,
    *,
    trt_fp16: bool,
    trt_cache_dir: Path,
) -> dict[str, object]:
    t_init0 = time.perf_counter()
    det = OnnxDetector(
        onnx_path,
        device=device,
        confidence=0.50,
        trt_fp16=trt_fp16,
        trt_cache_dir=trt_cache_dir,
    )
    init_ms = (time.perf_counter() - t_init0) * 1000.0
    # Warmup first frame
    _ = det.predict(frames[0], 0)

    latencies_ms: list[float] = []
    outputs = []
    for idx, frame in enumerate(frames):
        t0 = time.perf_counter()
        res = det.predict(frame, idx)
        latencies_ms.append((time.perf_counter() - t0) * 1000.0)
        outputs.append(res)
    det.close()

    sorted_l = sorted(latencies_ms)
    mean_ms = statistics.mean(latencies_ms)
    p50 = statistics.median(latencies_ms)
    p95 = sorted_l[min(len(sorted_l) - 1, int(0.95 * len(sorted_l)))]
    return {
        "device": device,
        "active_provider": det.active_provider,
        "providers": det.providers,
        "init_ms": init_ms,
        "mean_ms": mean_ms,
        "p50_ms": p50,
        "p95_ms": p95,
        "fps": 1000.0 / mean_ms if mean_ms > 0 else 0.0,
        "outputs": outputs,
    }


def main() -> None:
    parser = argparse.ArgumentParser(description="Benchmark ONNX CUDA vs TensorRT FP16")
    parser.add_argument("--video", type=Path, default=Path("demo/gallery/home-session.mp4"))
    parser.add_argument(
        "--onnx",
        type=Path,
        default=Path("models/rfdetr_small_hard_frames_v2/rfdetr_small_v2.onnx"),
    )
    parser.add_argument(
        "--trt-cache",
        type=Path,
        default=Path("models/rfdetr_small_hard_frames_v2/trt_cache"),
    )
    parser.add_argument("--frames", type=int, default=60)
    args = parser.parse_args()

    reader = VideoReader(args.video)
    try:
        frames = [frame for _, frame in reader.frames(args.frames)]
    finally:
        reader.close()

    cuda_res = _bench_provider(
        args.onnx,
        frames,
        "cuda",
        trt_fp16=False,
        trt_cache_dir=args.trt_cache,
    )
    trt_res = _bench_provider(
        args.onnx,
        frames,
        "tensorrt",
        trt_fp16=True,
        trt_cache_dir=args.trt_cache,
    )

    cuda_balls = sum(
        1 for f in cuda_res["outputs"] if any(d.label == "tennis_ball" for d in f.detections)
    )
    trt_balls = sum(
        1 for f in trt_res["outputs"] if any(d.label == "tennis_ball" for d in f.detections)
    )
    deltas = [
        abs(len(a.detections) - len(b.detections))
        for a, b in zip(cuda_res["outputs"], trt_res["outputs"], strict=True)
    ]

    print(f"Frames tested: {len(frames)} ({args.video})")
    print(
        f"ONNX CUDA FP32  | provider={cuda_res['active_provider']} | init={cuda_res['init_ms']:.0f}ms | "
        f"mean={cuda_res['mean_ms']:.1f}ms ({cuda_res['fps']:.1f} FPS) | "
        f"p50={cuda_res['p50_ms']:.1f}ms | p95={cuda_res['p95_ms']:.1f}ms | ball_frames={cuda_balls}"
    )
    print(
        f"TensorRT FP16   | provider={trt_res['active_provider']} | init={trt_res['init_ms']:.0f}ms | "
        f"mean={trt_res['mean_ms']:.1f}ms ({trt_res['fps']:.1f} FPS) | "
        f"p50={trt_res['p50_ms']:.1f}ms | p95={trt_res['p95_ms']:.1f}ms | ball_frames={trt_balls}"
    )
    speedup = cuda_res["p50_ms"] / trt_res["p50_ms"] if trt_res["p50_ms"] > 0 else 0.0
    print(f"Speedup (p50): {speedup:.2f}x | Mean detection count delta: {statistics.mean(deltas):.3f}")


if __name__ == "__main__":
    main()
