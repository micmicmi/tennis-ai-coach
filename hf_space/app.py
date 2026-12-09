"""Hugging Face Spaces (Gradio + ZeroGPU) entrypoint serving the Tennis AI Coach FastAPI app."""

from __future__ import annotations

import os
import sys
from pathlib import Path

os.environ.setdefault("GRADIO_SSR_MODE", "false")
os.environ.setdefault("SESSION_ROOT", "/tmp/tennis_sessions")
os.environ.setdefault("DETECTOR_MODE", "onnx")
os.environ.setdefault("LOCAL_DETECTOR_DEVICE", "cpu")
os.environ.setdefault("LOCAL_DETECTOR_WEIGHTS", "models/rfdetr_small_hard_frames_v2/weights.pt")
os.environ.setdefault("ONNX_DETECTOR_WEIGHTS", "models/rfdetr_small_hard_frames_v2/rfdetr_small_v2_int8.onnx")
os.environ.setdefault(
    "ONNX_DETECTOR_WEIGHTS_URL",
    "https://huggingface.co/spaces/mickeyjul07/tennis-ai-coach/resolve/main/models/rfdetr_small_hard_frames_v2/rfdetr_small_v2_int8.onnx",
)
os.environ.setdefault(
    "DETECTOR_WEIGHTS_URL",
    "https://huggingface.co/spaces/mickeyjul07/tennis-ai-coach/resolve/main/models/rfdetr_small_hard_frames_v2/weights.pt",
)
os.environ.setdefault("POSE_MODEL_PATH", "models/pose/pose_landmarker_full.task")
os.environ.setdefault("MAX_UPLOAD_BYTES", str(100 * 1024 * 1024))
os.environ.setdefault("HF_HUB_OFFLINE", "0")
os.environ.setdefault("DO_NOT_TRACK", "1")

import spaces  # Must be imported before torch/gradio on ZeroGPU Spaces.

ROOT = Path(__file__).resolve().parent
sys.path.insert(0, str(ROOT / "src"))

import gradio as gr
import gradio.routes
import torch

from tennis_ai_coach.api.app import app as fastapi_app


@spaces.GPU
def gpu_status_probe(note: str = "ready") -> str:
    """ZeroGPU probe function registered during Space startup."""
    device = "cuda" if torch.cuda.is_available() else "cpu"
    return f"Tennis AI Coach ZeroGPU active on {device} ({note})"


with gr.Blocks(title="Tennis AI Coach — ZeroGPU Probe") as demo:
    status_in = gr.Textbox(value="ready", label="Status")
    status_out = gr.Textbox(label="ZeroGPU Probe")
    probe_btn = gr.Button("Check ZeroGPU")
    probe_btn.click(fn=gpu_status_probe, inputs=status_in, outputs=status_out)

_orig_create_app = gr.routes.App.create_app


def _create_app_with_fastapi(*args, **kwargs):
    """Attach Tennis AI Coach FastAPI routes to Gradio's app while keeping ZeroGPU hooks."""
    gradio_app = _orig_create_app(*args, **kwargs)
    gradio_app.router.routes = [
        route for route in gradio_app.router.routes
        if getattr(route, "path", None) != "/"
    ]
    gradio_app.include_router(fastapi_app.router)
    return gradio_app


gr.routes.App.create_app = staticmethod(_create_app_with_fastapi)
app = fastapi_app

if __name__ == "__main__":
    demo.launch(ssr_mode=False)
