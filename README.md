# 🎾 Tennis AI Coach

**Monocular smartphone wall-tennis training analyzer powered by RF-DETR, MediaPipe Pose, physics-based event detection, and acoustic wall-impact fusion.**

[![Live Demo](https://img.shields.io/badge/Live%20App-Hugging%20Face%20Spaces-059669?style=for-the-badge&logo=huggingface)](https://mickeyjul07-tennis-ai-coach.hf.space/)
[![Research Report (EN)](https://img.shields.io/badge/Research%20Report-English-0284c7?style=for-the-badge)](https://mickeyjul07-tennis-ai-coach.hf.space/research/index_new.html?lang=en)
[![Research Report (HE)](https://img.shields.io/badge/Research%20Report-Hebrew-334155?style=for-the-badge)](https://mickeyjul07-tennis-ai-coach.hf.space/research/index_new.html)
[![Python 3.11+](https://img.shields.io/badge/Python-3.11%2B-3776ab?style=for-the-badge&logo=python&logoColor=white)](pyproject.toml)

<p align="center">
  <img src="reports/process/assets/media/tennis-analysis-poster.jpg" alt="Tennis AI Coach live video analysis and synced dashboard" width="880" />
</p>

## Overview

**Tennis AI Coach** turns a single smartphone video of wall-tennis practice (no wearables or court sensors) into structured, frame-accurate training analytics:

- **Stroke Detection & Classification:** Counts racket contacts (`Contact NMS`) and classifies **Forehand / Backhand** using 2D body pose (`MediaPipe Pose`), explicitly reporting `unknown` whenever pose visibility or shoulder geometry is ambiguous rather than guessing.
- **Physics-Based Wall Impact Detection:** Detects wall impacts via a gravity-impulse deceleration rule (`Wall Impulse`) mapped onto a user-calibrated 4-corner 2D wall homography, with conditional `Wall-Crop` zooming and **Audio Peaks** spectral-flux fusion for distant outdoor walls.
- **Contact–Wall Pairing & Flight Speed:** Pairs each racket stroke to its corresponding wall impact, estimates average flight speed from wall distance and flight time, and maps hit coordinates onto a normalized `(u, v)` wall heatmap.
- **Sequence-Level Coaching:** Segments sessions into rallies and evaluates rhythm stability, wall-hit consistency, and posture trends (`src/tennis_ai_coach/coaching/sequence.py`).
- **Interactive Streaming Web App:** 4-step FastAPI wizard with chunked background upload (`4 MiB`), real-time Server-Sent Events (SSE), and a synced `<canvas>` video player.

## System Architecture

```text
Smartphone Video (MP4)
  ├── 4-Corner Wall Calibration ──► 2D Homography (u, v)
  ├── Object Detection ───────────► RF-DETR Small (ONNX / TensorRT FP16 / PyTorch)
  │                                  + Conditional Wall-Crop (distant walls)
  │                                  + Near-Wall ByteTrack-2Stage (close walls)
  ├── Body Pose ──────────────────► MediaPipe Pose (2D keypoints + adjacent-frame fallback)
  ├── Event Engine ───────────────► Contact NMS · Wall Impulse (2D) · Audio Peaks (FFmpeg/NumPy)
  └── Analytics & Coaching ───────► Stroke–Wall Pairing · Flight Speed · Rally Coaching · SSE Dashboard
```

## Benchmark Highlights

Evaluated end-to-end across **11 ground-truth videos (7,516 frames)** spanning indoor sessions and unseen outdoor YouTube clips (`±5` frame tolerance):

| Metric | Overall (11 GT Videos) | Outdoor YouTube Clips |
|---|---:|---:|
| **Stroke Side Accuracy** *(when classified)* | **98.6%** *(68/69)* | **100.0%** |
| **Wall Impact Detection (F1)** | **78.0%** | **84.4%** |
| **Racket Contact Detection (F1)** | **72.5%** | **81.2%** |
| **Contact–Wall Pairing (F1)** | **66.3%** | **79.3%** |
| **Edge Inference Speed** *(TensorRT FP16 + stride)* | **27.1 FPS** *(36.3 ms)* | — |

Full methodology, ablations, failure analysis, and interactive charts are available in the **[Research & Engineering Report (EN)](https://mickeyjul07-tennis-ai-coach.hf.space/research/index_new.html?lang=en)** ([Hebrew version](https://mickeyjul07-tennis-ai-coach.hf.space/research/index_new.html)).

## Quick Start

### 1. Install Dependencies

Requires **Python 3.11+** and `ffmpeg` available on `PATH`.

```bash
python -m venv .venv
# Windows: .venv\Scripts\activate
# macOS/Linux: source .venv/bin/activate

pip install -r requirements-prod.txt
pip install -e ".[app,pose,dev]"
```

### 2. Run Locally

```bash
python serve.py
```

On Windows, you can also launch `run_app.bat`.

- **Web App:** `http://127.0.0.1:8010/`
- **Research Report:** `http://127.0.0.1:8010/research/index_new.html` (append `?lang=en` for English)
- **Health Check:** `http://127.0.0.1:8010/health`

> **Model weights:** Detector weights (`weights.pt` / `rfdetr_small_v2_int8.onnx`) exceed GitHub's 100 MB limit and are hosted on Hugging Face. On first run, the server downloads them automatically when `DETECTOR_WEIGHTS_URL` / `ONNX_DETECTOR_WEIGHTS_URL` is configured (see [`.env.example`](.env.example)).

### 3. Docker

```bash
docker build -t tennis-ai-coach .
docker run -p 7860:7860 tennis-ai-coach
```

## Testing & Quality Checks

```bash
pytest -q
ruff check src tests
node tests/wizard_upload_checks.cjs
node tests/coach_insights_checks.cjs
```

## Repository Structure

```text
tennis-ai-coach/
├── src/tennis_ai_coach/     # Core pipeline: detection, pose, events, analytics, coaching, FastAPI app
├── web/                     # 4-step web wizard, canvas player, live camera, and coaching UI
├── reports/process/         # Standalone bilingual HTML research report & embedded media assets
├── demo/session/            # Pre-analyzed demo session served via POST /demo/session
├── hf_space/                # Hugging Face Spaces (Gradio + ZeroGPU) wrapper
├── models/                  # Pose landmarker model & detector metadata
├── scripts/                 # Training, ONNX/TensorRT export, evaluation & release packaging scripts
├── tests/                   # Python unit/integration tests and frontend JS checks
├── Dockerfile               # Container image for port 7860 deployment
└── serve.py                 # Local FastAPI entrypoint (port 8010)
```

## Links

- **Live App:** https://mickeyjul07-tennis-ai-coach.hf.space/
- **Research Report (EN):** https://mickeyjul07-tennis-ai-coach.hf.space/research/index_new.html?lang=en
- **Research Report (HE):** https://mickeyjul07-tennis-ai-coach.hf.space/research/index_new.html
- **Hugging Face Space:** https://huggingface.co/spaces/mickeyjul07/tennis-ai-coach
