# Tennis AI Coach — GitHub & Online Deployment Implementation Plan

> **For agentic workers:** REQUIRED SUB-SKILL: Use superpowers:subagent-driven-development (recommended) or superpowers:executing-plans to implement this plan task-by-task. Steps use checkbox (`- [ ]`) syntax for tracking.

**Goal:** Package `tennis-ai-coach` into a clean standalone GitHub repository and deploy both the live Web App (`/`) and the Research Process Report (`/research/index_new.html`) online, modeled after `micmicmi/stolen-vehicles-risk-ai`.

**Architecture:** Mirror the `stolen-vehicles-risk-ai` pattern (`requirements-prod.txt` + deployment manifest + unified FastAPI serving both the web app and HTML research report), while solving two computer-vision constraints absent from tabular ML: (1) replacing the local 121.5 MB PyTorch/RF-DETR subprocess with `RoboflowCloudDetector` in cloud mode so no >100 MB weights or PyTorch/CUDA are needed in production, and (2) bundling one lightweight pre-analyzed demo session + self-contained report media so online visitors can inspect both the research report and interactive coaching dashboard immediately.

**Tech Stack:** FastAPI, Uvicorn, Roboflow Serverless HTTP (`httpx`), MediaPipe Pose (`models/pose/pose_landmarker_full.task`), OpenCV Headless, PyAV (`av`), static HTML/CSS/JS (`web/` + `reports/process/`).

**Spec:** User request (2026-12-02) modeled on `AI Engineering Course/stolen-vehicles-project` (`https://github.com/micmicmi/stolen-vehicles-risk-ai`).

---

## Global Constraints

- **GitHub 100 MB file limit & repo hygiene:** Never commit `.venv*`, `data/raw/`, `data/processed/`, `data/incoming/`, `outputs/`, `models/*.pt`, `models/*.pth`, `reports/process/archive/` (60.88 MB), or `.env` secrets. Only `models/pose/pose_landmarker_full.task` (8.96 MB) is required in `models/` for cloud runtime.
- **No broken links between App & Research Report:** The research report (`reports/process/index_new.html`) must link to `/` (not `http://127.0.0.1:8010/`), and all embedded media referenced from `../../artifacts/` (11.4 MB across 4 files) must be self-contained and served cleanly in production.
- **Keep existing local CUDA/RF-DETR workflow working:** Setting `DETECTOR_MODE=auto` (default) uses `LocalDetector` when `.venv-rfdetr-train` + local weights exist locally, and falls back to `RoboflowCloudDetector` when `ROBOFLOW_API_KEY` is configured in cloud environments.
- **Honest scientific & product framing:** Preserve all existing research caveats and test contracts (`tests/test_process_report.py`, `tests/unit/test_app_api.py`, `tests/wizard_upload_checks.cjs`, `tests/coach_insights_checks.cjs`).

## Review Focus

- Missing `ROBOFLOW_API_KEY` in cloud environment when a user tries to analyze a newly uploaded video → return a clear HTTP/SSE message guiding to the built-in Demo session or setting the key rather than crashing with a cryptic `FileNotFoundError` for `.venv-rfdetr-train`.
- Large video upload on a free cloud tier (memory/timeout limits) → enforce `MAX_UPLOAD_BYTES` env override (e.g. `50 * 1024 * 1024` in cloud config) and keep `opencv-python-headless` + single-worker execution so memory stays bounded.
- Report images/video returning 404 when `artifacts/` is gitignored → relocate/copy the 4 referenced report media files into `reports/process/assets/media/` and update `index_new.html` paths before deploying.
- Clicking "מעבר לאפליקציה" from `/research/index_new.html` online opening `127.0.0.1:8010` → replace hardcoded `http://127.0.0.1:8010/` links with `/` and update `tests/test_process_report.py`.
- Accidental commit of `.env` or `.pytest-tmp/` permissions issues when creating the standalone GitHub repo → stage via explicit `.gitignore` rules and verify `git ls-files` size & secrets audit before pushing.

---

### Task 1: Repository Hygiene & Self-Contained Research Report Media

**Files:**
- Modify: `.gitignore`
- Modify: `reports/process/index_new.html:5186-5247,5685-5688,6688-6690`
- Copy: `artifacts/roboflow/tennis-analysis.mp4` -> `reports/process/assets/media/tennis-analysis.mp4`
- Copy: `artifacts/roboflow/tennis-analysis-poster.jpg` -> `reports/process/assets/media/tennis-analysis-poster.jpg`
- Copy: `artifacts/runs/calibration-review/session01_wall_overlay.jpg` -> `reports/process/assets/media/session01_wall_overlay.jpg`
- Copy: `artifacts/runs/pose/session01/smoke-stage9/evidence/frame0.png` -> `reports/process/assets/media/pose_frame0.png`
- Modify: `tests/test_process_report.py:20-30`
- Modify: `tests/unit/test_app_api.py:65-85`

**Interfaces:**
- Produces: Self-contained `reports/process/` directory (~20 MB total without `archive/`) where every link and media path resolves inside `/research/` and `/` without relying on local `artifacts/` or `127.0.0.1:8010`.

- [ ] **Step 1: Update failing/target assertions in `tests/test_process_report.py` and `tests/unit/test_app_api.py`**

Update `test_modern_report_links_to_local_app_and_describes_backend` to assert `href="/"` in both header and hero instead of `href="http://127.0.0.1:8010/"`, and update `test_serves_wizard_classic_and_research_routes` to check `/research/assets/media/tennis-analysis-poster.jpg` (returning 200).

- [ ] **Step 2: Run targeted pytest to confirm it fails before the report update**

Run: `.\.venv\Scripts\python.exe -m pytest tests/test_process_report.py -k test_modern_report_links -v`
Expected: FAIL because `index_new.html` still has `http://127.0.0.1:8010/`.

- [ ] **Step 3: Copy the 4 referenced media files into `reports/process/assets/media/` and update `index_new.html`**

Copy the 4 files (`11.4 MB` total), update the 6 occurrences of `../../artifacts/...` in `reports/process/index_new.html` to `assets/media/...`, and update the 2 `http://127.0.0.1:8010/` links to `/`.

- [ ] **Step 4: Update `.gitignore` to whitelist `models/pose/pose_landmarker_full.task` and exclude heavy local folders**

Ensure `.gitignore` ignores:
- `.venv/`, `.venv-*/`, `.pytest-tmp/`, `.codex/`
- `data/raw/**`, `data/processed/**`, `data/incoming/**`, `data/annotations/youtube_training_v1/**` (keep small manifests/schemas if needed)
- `outputs/**` (with exception `!outputs/demo_session/**` if bundled in Task 3)
- `models/**` with `!models/README.md`, `!models/pose/`, `!models/pose/pose_landmarker_full.task`
- `artifacts/**` with `!artifacts/README.md`
- `reports/process/archive/`

- [ ] **Step 5: Run tests to verify report & route assertions pass**

Run: `.\.venv\Scripts\python.exe -m pytest tests/test_process_report.py tests/unit/test_app_api.py -k "modern_report or serves_wizard"`
Expected: PASS.

---

### Task 2: Dual-Mode Detector (`LocalDetector` + `RoboflowCloudDetector`) & Cloud Readiness

**Files:**
- Modify: `src/tennis_ai_coach/config.py`
- Modify: `src/tennis_ai_coach/detection/cloud.py`
- Modify: `src/tennis_ai_coach/api/worker.py:244-298`
- Modify: `src/tennis_ai_coach/api/app.py`
- Test: `tests/unit/test_app_api.py`

**Interfaces:**
- Consumes: `RoboflowCloudDetector` (`src/tennis_ai_coach/detection/cloud.py`), `AppSettings` (`src/tennis_ai_coach/config.py`)
- Produces:
  - `AppSettings.detector_mode: str` (`"auto" | "local" | "cloud"`)
  - `AnalysisWorker._create_detector(settings: AppSettings) -> LocalDetector | RoboflowCloudDetector`
  - `RoboflowCloudDetector.predict(frame_bgr, frame_index=0, *, threshold: float | None = None)` with `supports_threshold_override = True`
  - `GET /health` endpoint returning `{"status": "ok", "detector_mode": ..., "pose_model_present": ...}`

- [ ] **Step 1: Write unit tests for `detector_mode` selection, `/health`, and `RoboflowCloudDetector` threshold override**

Add tests in `tests/unit/test_app_api.py`:
- `test_health_endpoint_reports_status_and_detector_mode`
- `test_worker_selects_cloud_detector_when_local_missing_and_api_key_set`
- `test_worker_raises_clear_error_when_neither_local_nor_cloud_configured`

- [ ] **Step 2: Run new tests to verify they fail**

Run: `.\.venv\Scripts\python.exe -m pytest tests/unit/test_app_api.py -k "health_endpoint or selects_cloud_detector or neither_local"`
Expected: FAIL (`404` on `/health`, missing `_create_detector`).

- [ ] **Step 3: Implement `detector_mode` in `config.py`, `threshold` support in `cloud.py`, `_create_detector()` in `worker.py`, and `GET /health` in `app.py`**

- In `config.py`: add `detector_mode: str = os.getenv("DETECTOR_MODE", "auto").lower()` (validated in `("auto", "local", "cloud")`).
- In `cloud.py`: add `supports_threshold_override = True` and optional `threshold: float | None = None` parameter to `predict()` (passing `effective_conf = self.confidence if threshold is None else float(threshold)`).
- In `worker.py`: extract `_create_detector(settings)`:
  - If `mode == "local"` or (`mode == "auto"` and local python + weights exist): instantiate `LocalDetector(...)`.
  - Else if `mode in ("cloud", "auto")` and `settings.roboflow_api_key`: instantiate `RoboflowCloudDetector(settings.roboflow_api_url, settings.roboflow_api_key, settings.roboflow_model_id, settings.detector_confidence)`.
  - Else: raise `RuntimeError("No detector configured: set ROBOFLOW_API_KEY for cloud mode or configure local RF-DETR weights.")`.
- In `app.py`: add `GET /health` returning service status, active detector mode (`local` / `cloud` / `demo-only`), and `pose_model_present`.

- [ ] **Step 4: Run tests to verify they pass**

Run: `.\.venv\Scripts\python.exe -m pytest tests/unit/test_app_api.py -v`
Expected: PASS.

---

### Task 3: Built-In Instant Demo Session (Zero-Upload Showcase)

**Files:**
- Create: `demo/session/` (pre-computed artifacts from short clip `youtube_03.mp4` (`1.34 MB`) + `calibration.json` + `result.json` + `overlay.json` + `session.json`, total ~2–3 MB)
- Modify: `src/tennis_ai_coach/api/app.py` (add `POST /demo/session` that clones/serves the bundled demo session into `store` with ready `result_url`, `overlay_url`, `source_video_url`)
- Modify: `web/app_modern.html` & `web/app_wizard.js` (add a secondary button `"צפייה בסשן לדוגמה (Demo)"` / `"Load Sample Demo Session"` in Step 1 that loads Step 4 results & interactive Canvas player immediately)
- Test: `tests/unit/test_app_api.py` and `tests/wizard_upload_checks.cjs`

**Interfaces:**
- Produces: `POST /demo/session -> SessionResponse` (status `completed`, pointing to working `/sessions/{id}/result`, `/overlay`, `/source-video`).

- [ ] **Step 1: Write test `test_demo_session_endpoint_returns_completed_session_with_assets`**

Verify `POST /demo/session` returns HTTP 201 and subsequent `GET /sessions/{id}/result`, `/overlay`, `/source-video` return HTTP 200.

- [ ] **Step 2: Generate lightweight `demo/session/` artifacts from `data/raw/youtube_03.mp4` using the frozen pipeline**

Run the pipeline once locally on `youtube_03.mp4` with its existing wall calibration (`data/calibration/youtube_video_03.wall.v1.json`) to produce `result.json` and `overlay.json` without heavy `detections.json` or rendered `annotated.mp4`.

- [ ] **Step 3: Implement `POST /demo/session` in `app.py` and Demo button in `web/app_modern.html` + `web/app_wizard.js`**

- [ ] **Step 4: Run pytest + node UI tests to verify**

Run: `.\.venv\Scripts\python.exe -m pytest tests/unit/test_app_api.py -v` and `node tests/wizard_upload_checks.cjs`
Expected: PASS.

---

### Task 4: Cloud Deployment Packaging (`requirements-prod.txt`, `Dockerfile` / `render.yaml`, `serve.py`)

**Files:**
- Create: `requirements-prod.txt` (lightweight production deps: `fastapi>=0.115`, `uvicorn[standard]>=0.34`, `httpx>=0.28`, `python-dotenv>=1.0`, `python-multipart>=0.0.12`, `numpy>=1.26`, `opencv-python-headless>=4.10`, `mediapipe>=1.2,<2`, `av>=14.0`, `pydantic>=2.0`)
- Create: `Dockerfile` (for **Hugging Face Spaces** 16 GB RAM free tier — recommended for real video processing with `ffmpeg` + Python 3.12) OR/AND `render.yaml` (mirroring `stolen-vehicles-project/render.yaml` if deploying on Render)
- Modify: `serve.py` (respect `HOST` / `PORT` environment variables, default `127.0.0.1:8010` locally, `0.0.0.0:$PORT` in cloud)
- Modify: `.env.example` (document `DETECTOR_MODE`, `ROBOFLOW_API_KEY`, `ROBOFLOW_MODEL_ID`, `MAX_UPLOAD_BYTES`)

- [ ] **Step 1: Create `requirements-prod.txt` and update `serve.py`**
- [ ] **Step 2: Create `Dockerfile` (for HF Spaces, port `7860`) and `render.yaml` (for Render, `uvicorn tennis_ai_coach.api.app:app --app-dir src --host 0.0.0.0 --port $PORT`)**
- [ ] **Step 3: Verify local prod-style boot with `uvicorn tennis_ai_coach.api.app:app --app-dir src --port 8010` and `GET /health`**

---

### Task 5: Documentation Sync, Standalone GitHub Repo & Live Cloud Verification

**Files:**
- Modify: `README.md` (add live links section, online architecture diagram/explanation, cloud vs local mode instructions, and test badge/counts — matching `stolen-vehicles-project/README.md` quality)

- [ ] **Step 1: Update `README.md` and run full local verification suite**

Run:
```powershell
.\.venv\Scripts\python.exe -m pytest -q
.\.venv\Scripts\python.exe -m ruff check src tests
node tests/wizard_upload_checks.cjs
node tests/coach_insights_checks.cjs
```
Expected: All checks pass with 0 errors.

- [ ] **Step 2: Audit repo size and secrets before pushing to GitHub**

Verify total tracked size (`< 50 MB`), max single file `< 15 MB` (well below GitHub's 100 MB limit), and zero `.env` / API keys in tracked files.

- [ ] **Step 3: Create standalone GitHub repository (e.g. `https://github.com/micmicmi/tennis-ai-coach`) and push clean history**

- [ ] **Step 4: Deploy to chosen cloud host (Hugging Face Spaces or Render), set `ROBOFLOW_API_KEY` secret, and verify live URLs (`/`, `/health`, `/research/index_new.html`, Demo session, and 1 live video upload)**
