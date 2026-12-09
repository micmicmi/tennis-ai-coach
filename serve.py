"""Launch the local Tennis AI Coach web application (preferring Local TensorRT/CUDA GPU when available)."""

from __future__ import annotations

import os
import subprocess
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parent
sys.path.insert(0, str(ROOT / "src"))

if __name__ == "__main__":
    train_py = ROOT / ".venv-rfdetr-train" / "Scripts" / "python.exe"
    trt_dir = ROOT / ".venv-rfdetr-train" / "Lib" / "site-packages" / "tensorrt_libs"
    onnx_weights = ROOT / "models" / "rfdetr_small_hard_frames_v2" / "rfdetr_small_v2.onnx"

    # When launched from the base .venv (without CUDA 12 / TensorRT libs), re-exec into .venv-rfdetr-train if ready.
    if (
        os.environ.get("TENNIS_ALLOW_CURRENT_PYTHON") != "1"
        and train_py.is_file()
        and Path(sys.executable).resolve() != train_py.resolve()
        and onnx_weights.is_file()
    ):
        probe = subprocess.run(
            [str(train_py), "-c", "import uvicorn, fastapi, mediapipe, httpx"],
            check=False,
            capture_output=True,
        )
        if probe.returncode == 0:
            env = dict(os.environ)
            env.setdefault("DETECTOR_MODE", "onnx")
            env.setdefault("LOCAL_DETECTOR_DEVICE", "tensorrt" if trt_dir.is_dir() else "cuda")
            env.setdefault("TRT_FP16_ENABLE", "1")
            env.setdefault("ONNX_DETECTOR_WEIGHTS", str(onnx_weights))
            env["TENNIS_ALLOW_CURRENT_PYTHON"] = "1"
            raise SystemExit(subprocess.call([str(train_py), str(Path(__file__).resolve())], env=env))

    if onnx_weights.is_file() and trt_dir.is_dir():
        os.environ.setdefault("DETECTOR_MODE", "onnx")
        os.environ.setdefault("LOCAL_DETECTOR_DEVICE", "tensorrt")
        os.environ.setdefault("TRT_FP16_ENABLE", "1")
        os.environ.setdefault("ONNX_DETECTOR_WEIGHTS", str(onnx_weights))

    import uvicorn

    host = os.getenv("HOST", "127.0.0.1")
    port = int(os.getenv("PORT", "8010"))
    uvicorn.run("tennis_ai_coach.api.app:app", host=host, port=port, reload=False)
