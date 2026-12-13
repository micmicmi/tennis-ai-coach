@echo off
setlocal
cd /d "%~dp0.."

set "LOCAL_DETECTOR_DEVICE=cuda"
set "POSE_STRIDE=1"
set "PYTHONPATH=%CD%\src"

REM If .venv-rfdetr-train has uvicorn + mediapipe, run in-process ONNX GPU (CUDA or TensorRT FP16).
REM Otherwise run .venv with LocalDetector CUDA worker on GTX 1660 SUPER (~15 FPS).
if exist ".venv-rfdetr-train\Scripts\python.exe" (
    ".venv-rfdetr-train\Scripts\python.exe" -c "import uvicorn, fastapi, mediapipe, httpx" >nul 2>&1
    if not errorlevel 1 (
        if exist ".venv-rfdetr-train\Lib\site-packages\tensorrt_libs" (
            set "LOCAL_DETECTOR_DEVICE=tensorrt"
            set "TRT_FP16_ENABLE=1"
            echo [Tennis AI Coach] Starting LOCAL TensorRT FP16 server on http://127.0.0.1:8000 ...
        ) else (
            echo [Tennis AI Coach] Starting LOCAL ONNX-GPU server on http://127.0.0.1:8000 ...
        )
        set "DETECTOR_MODE=onnx"
        set "ONNX_DETECTOR_WEIGHTS=models\rfdetr_small_hard_frames_v2\rfdetr_small_v2.onnx"
        ".venv-rfdetr-train\Scripts\python.exe" -m uvicorn tennis_ai_coach.api.app:app --host 127.0.0.1 --port 8000
        goto :eof
    )
)

echo [Tennis AI Coach] Starting LOCAL GPU server (CUDA worker) on http://127.0.0.1:8000 ...
set "DETECTOR_MODE=local"
".venv\Scripts\python.exe" -m uvicorn tennis_ai_coach.api.app:app --host 127.0.0.1 --port 8000
