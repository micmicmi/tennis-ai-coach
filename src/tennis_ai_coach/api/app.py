# מטרת הקובץ: נתיבי FastAPI לקליטת סשנים, העלאות וידאו, כיול, ניתוח ותוצרים.
"""FastAPI web application serving the 5-step wizard, `/classic`, process report, and session APIs."""

from __future__ import annotations

import asyncio
import json
import os
import queue
import re
import shutil
import tempfile
import threading
import time
import uuid
import zipfile
from contextlib import asynccontextmanager
from functools import lru_cache
from pathlib import Path
from typing import Annotated, Any

import cv2
from fastapi import (
    FastAPI,
    File,
    Header,
    HTTPException,
    Query,
    Request,
    UploadFile,
    WebSocket,
    WebSocketDisconnect,
    status,
)
from fastapi.responses import FileResponse, HTMLResponse, JSONResponse, Response, StreamingResponse
from fastapi.staticfiles import StaticFiles

from tennis_ai_coach.api.live_session import (
    _SHARED_DETECTOR,
    LiveCameraProcessor,
    build_default_pose_estimator,
    encode_preview_jpeg,
    get_shared_live_detector,
    parse_live_config,
)
from tennis_ai_coach.api.schemas import (
    AnalysisResult,
    AnalyzeRequest,
    CalibrationRequest,
    JobProgress,
    SessionCreate,
    SessionResponse,
    SessionStatus,
)
from tennis_ai_coach.api.store import SessionNotFound, SessionStore
from tennis_ai_coach.api.worker import AnalysisWorker
from tennis_ai_coach.calibration import WallHomography
from tennis_ai_coach.coaching.report import (
    build_session_report_html,
    extract_session_snapshot_data_uri,
)
from tennis_ai_coach.config import AppSettings
from tennis_ai_coach.video.io import VideoReader

PROJECT_ROOT = Path(__file__).resolve().parents[3]
WEB_ROOT = PROJECT_ROOT / "web"
REPORTS_ROOT = PROJECT_ROOT / "reports" / "process"
ARTIFACTS_ROOT = PROJECT_ROOT / "artifacts"
DEMO_ROOT = PROJECT_ROOT / "demo" / "session"
ALLOWED_EXTENSIONS = {".mp4", ".mov", ".m4v", ".avi", ".webm"}
MAX_UPLOAD_BYTES = int(os.getenv("MAX_UPLOAD_BYTES", str(500 * 1024 * 1024)))
MAX_CHUNK_BYTES = 16 * 1024 * 1024

store = SessionStore(os.getenv("SESSION_ROOT") or (PROJECT_ROOT / "outputs" / "sessions"))
worker = AnalysisWorker(store)


def _warmup_gpu_detector_bg() -> None:
    """Pre-load and warm up the shared ONNX/TensorRT GPU detector at server startup."""
    try:
        settings = AppSettings()
        if settings.detector_mode.lower() != "onnx":
            return
        import numpy as np

        print(
            f"[Tennis AI Coach] Warming up ONNX detector (device={settings.local_detector_device})...",
            flush=True,
        )
        t0 = time.perf_counter()
        detector, det_lock = get_shared_live_detector(settings, worker._create_detector)
        dummy = np.zeros((360, 640, 3), dtype=np.uint8)
        with det_lock:
            detector.predict(dummy, 0)
        ep = getattr(detector, "active_provider", "unknown")
        dt = time.perf_counter() - t0
        print(
            f"[Tennis AI Coach] GPU READY: RF-DETR active on {ep} (loaded in {dt:.1f}s). "
            "(Note: MediaPipe Pose logs 'XNNPACK CPU' — that is normal for skeleton landmarks.)",
            flush=True,
        )
    except (ImportError, OSError, RuntimeError, ValueError) as exc:
        print(f"[Tennis AI Coach] Background detector warmup skipped: {exc}", flush=True)


@asynccontextmanager
async def lifespan(_app: FastAPI):
    """Pre-warm local ONNX/TensorRT GPU engine on startup and shut down worker on exit."""
    if not os.getenv("PYTEST_CURRENT_ENV") and os.getenv("DISABLE_STARTUP_WARMUP") != "1":
        import threading

        threading.Thread(target=_warmup_gpu_detector_bg, name="gpu-warmup", daemon=True).start()
    yield
    worker.shutdown()


app = FastAPI(
    title="Tennis AI Coach API",
    version="0.2.0",
    description="Upload, calibrate and analyze wall-tennis sessions using the frozen research pipeline.",
    lifespan=lifespan,
)


@app.exception_handler(SessionNotFound)
async def session_not_found(_request, _error):
    """Convert an unknown session into an HTTP 404 response."""
    return JSONResponse(status_code=404, content={"detail": "Session not found"})


@lru_cache(maxsize=1)
def _probe_ort_providers() -> tuple[str, ...]:
    """Return available ONNX Runtime providers in this process without raising if absent."""
    try:
        from tennis_ai_coach.detection.onnx_detector import _register_bundled_cuda_dlls

        _register_bundled_cuda_dlls()
        import onnxruntime as ort

        return tuple(ort.get_available_providers())
    except (ImportError, OSError, RuntimeError):
        return ()


@app.get("/health")
def health():
    """Report service health, detector readiness, hardware provider, pose model, and demo availability."""
    settings = AppSettings()
    pose_path = Path(settings.pose_model_path)
    if not pose_path.is_absolute():
        pose_path = PROJECT_ROOT / pose_path
    weights_path = Path(settings.local_detector_weights)
    if not weights_path.is_absolute():
        weights_path = PROJECT_ROOT / weights_path
    onnx_path = Path(settings.onnx_detector_weights)
    if not onnx_path.is_absolute():
        onnx_path = PROJECT_ROOT / onnx_path

    ort_providers = _probe_ort_providers()
    trt_cache = Path(settings.trt_cache_dir)
    if not trt_cache.is_absolute():
        trt_cache = PROJECT_ROOT / trt_cache
    tensorrt_ready = (
        settings.detector_mode == "onnx"
        and "TensorrtExecutionProvider" in ort_providers
        and any(
            (PROJECT_ROOT / env_name / "Lib" / "site-packages" / "tensorrt_libs").is_dir()
            for env_name in (".venv-rfdetr-train", ".venv")
        )
    )
    cuda_ready = (
        "CUDAExecutionProvider" in ort_providers
        or (settings.detector_mode == "local" and settings.local_detector_device.lower() in ("cuda", "tensorrt", "auto"))
    )
    if settings.detector_mode == "onnx":
        if settings.local_detector_device.lower() == "tensorrt" and tensorrt_ready:
            active_provider = "TensorrtExecutionProvider"
        elif settings.local_detector_device.lower() in ("auto", "cuda", "tensorrt") and "CUDAExecutionProvider" in ort_providers:
            active_provider = "CUDAExecutionProvider"
        else:
            active_provider = "CPUExecutionProvider"
    elif settings.detector_mode == "cloud":
        active_provider = "RoboflowCloud"
    else:
        active_provider = f"LocalWorker({settings.local_detector_device})"

    loaded_det = _SHARED_DETECTOR.detector
    loaded_ep = getattr(loaded_det, "active_provider", None) if loaded_det is not None else None
    if loaded_ep:
        active_provider = loaded_ep

    return {
        "status": "ok",
        "detector_mode": settings.detector_mode,
        "local_detector_device": settings.local_detector_device,
        "active_provider": active_provider,
        "detector_warmed": loaded_det is not None,
        "tensorrt_ready": tensorrt_ready,
        "trt_cache_present": trt_cache.is_dir() and any(trt_cache.iterdir()),
        "cuda_ready": cuda_ready,
        "live_ready": bool(tensorrt_ready or ("CUDAExecutionProvider" in ort_providers and settings.detector_mode == "onnx")),
        "gpu_venv_present": (PROJECT_ROOT / ".venv-rfdetr-train" / "Lib" / "site-packages" / "tensorrt_libs").is_dir(),
        "weights_present": weights_path.is_file(),
        "onnx_weights_present": onnx_path.is_file(),
        "pose_model_present": pose_path.is_file(),
        "demo_available": (DEMO_ROOT / "session.json").is_file(),
    }


_NO_CACHE_HEADERS = {"Cache-Control": "no-cache"}


@app.api_route("/", methods=["GET", "HEAD"], include_in_schema=False)
@app.api_route("/app", methods=["GET", "HEAD"], include_in_schema=False)
def product_page():
    """Serve the main wizard interface."""
    return FileResponse(WEB_ROOT / "app_modern.html", headers=_NO_CACHE_HEADERS)


def _classic_file(filename: str, media_type: str | None = None) -> FileResponse:
    """Serve a legacy classic UI asset if present, otherwise return HTTP 404."""
    path = WEB_ROOT / "classic" / filename
    if not path.is_file():
        raise HTTPException(status_code=404, detail="Classic interface is archived")
    return FileResponse(path, media_type=media_type, headers=_NO_CACHE_HEADERS)


@app.get("/classic", include_in_schema=False)
def classic_product_page():
    """Serve the classic interface if available."""
    return _classic_file("app.html")


@app.get("/design_system.css", include_in_schema=False)
def shared_design_styles():
    """Serve the shared design stylesheet."""
    return FileResponse(WEB_ROOT / "design_system.css", media_type="text/css", headers=_NO_CACHE_HEADERS)


@app.get("/app_wizard.css", include_in_schema=False)
def wizard_styles():
    """Serve the wizard stylesheet."""
    return FileResponse(WEB_ROOT / "app_wizard.css", media_type="text/css", headers=_NO_CACHE_HEADERS)


@app.get("/app_wizard.js", include_in_schema=False)
def wizard_script():
    """Serve the wizard browser script."""
    return FileResponse(WEB_ROOT / "app_wizard.js", media_type="text/javascript", headers=_NO_CACHE_HEADERS)


@app.get("/canvas_player.js", include_in_schema=False)
def canvas_player_script():
    """Serve the canvas video player script."""
    return FileResponse(WEB_ROOT / "canvas_player.js", media_type="text/javascript", headers=_NO_CACHE_HEADERS)


@app.get("/coach_insights.js", include_in_schema=False)
def insights_script():
    """Serve the coaching insights script."""
    return FileResponse(WEB_ROOT / "coach_insights.js", media_type="text/javascript", headers=_NO_CACHE_HEADERS)


@app.get("/live_camera.js", include_in_schema=False)
def live_camera_script():
    """Serve the live camera coaching script."""
    return FileResponse(WEB_ROOT / "live_camera.js", media_type="text/javascript", headers=_NO_CACHE_HEADERS)


@app.get("/app.css", include_in_schema=False)
def classic_styles():
    """Serve the classic interface stylesheet."""
    return _classic_file("app.css", media_type="text/css")


@app.get("/app.js", include_in_schema=False)
def classic_script():
    """Serve the classic interface script."""
    return _classic_file("app.js", media_type="text/javascript")


@app.get("/product_refresh.css", include_in_schema=False)
def classic_refresh_styles():
    """Serve the classic interface refresh stylesheet."""
    return _classic_file("product_refresh.css", media_type="text/css")


if (WEB_ROOT / "report_assets").is_dir():
    app.mount("/report_assets", StaticFiles(directory=WEB_ROOT / "report_assets"), name="report-assets")
if REPORTS_ROOT.is_dir():
    app.mount("/research", StaticFiles(directory=REPORTS_ROOT, html=True), name="research")
if ARTIFACTS_ROOT.is_dir():
    app.mount("/artifacts", StaticFiles(directory=ARTIFACTS_ROOT), name="artifacts")


@app.post("/sessions", response_model=SessionResponse, status_code=status.HTTP_201_CREATED)
def create_session(payload: SessionCreate):
    """Create a session from the request payload."""
    return store.create(payload)


@app.get("/demo/gallery/{filename}", include_in_schema=False)
def demo_gallery_video(filename: str):
    """Serve a pre-analyzed demo gallery MP4 clip from demo/gallery."""
    gallery_dir = (PROJECT_ROOT / "demo" / "gallery").resolve()
    target = (gallery_dir / filename).resolve()
    if target.parent != gallery_dir or target.suffix.lower() != ".mp4" or not target.is_file():
        raise HTTPException(404, "Gallery video not found")
    return FileResponse(target, media_type="video/mp4")


@app.post("/demo/session", response_model=SessionResponse, status_code=status.HTTP_201_CREATED)
def create_demo_session():
    """Clone the bundled pre-analyzed demo session into the active session store."""
    meta_path = DEMO_ROOT / "session.json"
    cal_path = DEMO_ROOT / "calibration.json"
    video_src = DEMO_ROOT / "input" / "video.mp4"
    result_src = DEMO_ROOT / "output" / "result.json"
    overlay_src = DEMO_ROOT / "output" / "overlay.json"
    required = (meta_path, cal_path, video_src, result_src, overlay_src)
    if not all(path.is_file() for path in required):
        raise HTTPException(404, "Demo session assets are not available")

    demo_meta = json.loads(meta_path.read_text(encoding="utf-8"))
    created = store.create(
        SessionCreate(
            handedness=demo_meta.get("handedness", "right"),
            wall_distance_m=float(demo_meta.get("wall_distance_m", 3.5)),
        )
    )
    sid = created.session_id
    paths = store.paths(sid)
    shutil.copy2(video_src, paths["input"] / "video.mp4")
    shutil.copy2(cal_path, paths["calibration"])
    shutil.copy2(result_src, paths["result"])
    shutil.copy2(overlay_src, paths["overlay"])

    video_size = video_src.stat().st_size
    progress_payload = dict(demo_meta.get("progress") or {})
    progress_payload["session_id"] = sid
    progress = JobProgress.model_validate(progress_payload) if progress_payload else None
    if progress is not None:
        store.set_progress(sid, progress)

    return store.update(
        sid,
        status=SessionStatus.COMPLETED,
        video_uploaded=True,
        upload_complete=True,
        uploaded_bytes=video_size,
        upload_total_bytes=video_size,
        video_size_bytes=video_size,
        calibration_complete=True,
        result_url=f"/sessions/{sid}/result",
        overlay_url=f"/sessions/{sid}/overlay",
        source_video_url=f"/sessions/{sid}/source-video",
        video_url=None,
        analyzed_frames=demo_meta.get("analyzed_frames"),
        pose_inferences=demo_meta.get("pose_inferences"),
        pose_stride=demo_meta.get("pose_stride"),
    )


@app.get("/sessions/{session_id}", response_model=SessionResponse)
def get_session(session_id: str):
    """Return the session identified by its ID."""
    return worker.reconcile_session(session_id)


@app.post("/sessions/{session_id}/upload", response_model=SessionResponse)
async def upload_video(session_id: str, video: Annotated[UploadFile, File(...)]):
    """Receive a video upload for the session."""
    started = time.perf_counter()
    paths = store.paths(session_id)
    extension = Path(video.filename or "").suffix.lower()
    if extension not in ALLOWED_EXTENSIONS:
        raise HTTPException(415, "Supported video formats: MP4, MOV, M4V and AVI")
    if store.video_path(session_id) is not None:
        raise HTTPException(409, "This session already has a video")
    target = paths["input"] / f"video{extension}"
    received = 0
    try:
        with target.open("xb") as output:
            while chunk := await video.read(1024 * 1024):
                received += len(chunk)
                if received > MAX_UPLOAD_BYTES:
                    raise HTTPException(413, "Video exceeds the configured upload limit")
                output.write(chunk)
    except Exception:
        target.unlink(missing_ok=True)
        raise
    finally:
        await video.close()
    if received == 0:
        target.unlink(missing_ok=True)
        raise HTTPException(400, "Uploaded video is empty")
    session = store.get(session_id)
    store.update(
        session_id,
        video_uploaded=True,
        upload_complete=True,
        uploaded_bytes=received,
        upload_total_bytes=received,
        video_size_bytes=received,
        performance_ms={
            **session.performance_ms,
            "upload_ms": round((time.perf_counter() - started) * 1000, 1),
        },
    )
    store.mark_upload_complete(session_id, received)
    return store.mark_ready_if_possible(session_id)


@app.put("/sessions/{session_id}/upload-chunk", response_model=SessionResponse)
async def upload_video_chunk(
    session_id: str,
    request: Request,
    x_upload_offset: Annotated[int, Header(alias="X-Upload-Offset", ge=0)],
    x_upload_total_size: Annotated[int, Header(alias="X-Upload-Total-Size", gt=0)],
    x_upload_filename: Annotated[str, Header(alias="X-Upload-Filename")],
):
    """Receive a chunk of a session video upload."""
    paths = store.paths(session_id)
    extension = Path(x_upload_filename or "").suffix.lower()
    if extension not in ALLOWED_EXTENSIONS:
        raise HTTPException(415, "Supported video formats: MP4, MOV, M4V and AVI")
    if x_upload_total_size > MAX_UPLOAD_BYTES:
        raise HTTPException(413, "Video exceeds the configured upload limit")

    chunk = await request.body()
    if len(chunk) == 0:
        raise HTTPException(400, "Uploaded chunk is empty")
    if len(chunk) > MAX_CHUNK_BYTES:
        raise HTTPException(413, "Chunk exceeds the configured chunk limit")

    session = store.get(session_id)
    state = store.get_upload_state(session_id)

    if x_upload_offset == 0:
        if session.upload_complete or worker.is_active(session_id):
            raise HTTPException(409, "This session already has a video")
        for existing in paths["input"].glob("video.*"):
            existing.unlink(missing_ok=True)
        target = paths["input"] / f"video{extension}"
        with target.open("wb") as output:
            output.write(chunk)
            output.flush()
        store.reset_upload_state(session_id, x_upload_total_size)
    else:
        snap = state.snapshot()
        target = store.video_path(session_id)
        if (
            target is None
            or snap.aborted
            or snap.complete
            or x_upload_offset != snap.bytes_written
            or (snap.total_bytes is not None and x_upload_total_size != snap.total_bytes)
        ):
            raise HTTPException(409, "Chunk offset or total size does not match active upload")
        if target.suffix.lower() != extension:
            raise HTTPException(409, "Chunk filename extension does not match active upload")
        with target.open("r+b") as output:
            output.seek(x_upload_offset)
            output.write(chunk)
            output.flush()

    new_bytes = x_upload_offset + len(chunk)
    if new_bytes > x_upload_total_size:
        raise HTTPException(409, "Uploaded bytes exceed declared total size")

    is_complete = new_bytes == x_upload_total_size
    store.advance_upload_state(session_id, new_bytes, x_upload_total_size, is_complete)
    store.update(
        session_id,
        video_uploaded=True,
        upload_complete=is_complete,
        uploaded_bytes=new_bytes,
        upload_total_bytes=x_upload_total_size,
        video_size_bytes=new_bytes if is_complete else session.video_size_bytes,
    )
    return store.mark_ready_if_possible(session_id)


@app.delete("/sessions/{session_id}/upload", response_model=SessionResponse)
def delete_upload(session_id: str):
    """Remove the video upload associated with the session."""
    store.abort_upload(session_id)
    if not worker.is_active(session_id):
        paths = store.paths(session_id)
        for existing in paths["input"].glob("video.*"):
            existing.unlink(missing_ok=True)
        current = store.get(session_id)
        changes: dict[str, object] = {
            "video_uploaded": False,
            "upload_complete": False,
            "uploaded_bytes": 0,
            "upload_total_bytes": None,
            "video_size_bytes": None,
        }
        if current.status == SessionStatus.READY:
            changes["status"] = SessionStatus.CREATED
        return store.update(session_id, **changes)
    return store.get(session_id)


@app.post("/sessions/{session_id}/calibration", response_model=SessionResponse)
def save_calibration(session_id: str, payload: CalibrationRequest):
    """Validate and save wall calibration for the session."""
    started = time.perf_counter()
    session = store.get(session_id)
    video_path = store.video_path(session_id)
    if video_path is None:
        raise HTTPException(409, "Upload a video before calibration")
    capture = cv2.VideoCapture(str(video_path))
    try:
        opened = capture.isOpened()
        width = int(capture.get(cv2.CAP_PROP_FRAME_WIDTH))
        height = int(capture.get(cv2.CAP_PROP_FRAME_HEIGHT))
    finally:
        capture.release()
    if not opened or width <= 0 or height <= 0:
        if session.upload_complete:
            raise HTTPException(
                422,
                f"Calibration is {payload.frame_width}x{payload.frame_height}, but the video is {width}x{height}",
            )
        width, height = payload.frame_width, payload.frame_height
    elif (payload.frame_width, payload.frame_height) != (width, height):
        raise HTTPException(
            422,
            f"Calibration is {payload.frame_width}x{payload.frame_height}, but the video is {width}x{height}",
        )
    points = [[point.x, point.y] for point in payload.points]
    wall = WallHomography(points, (width, height))
    try:
        wall.validate_for_frame(width, height)
        quality = WallHomography.assess_points(points, width, height)
    except ValueError as error:
        raise HTTPException(422, str(error)) from error
    store.write_calibration(
        session_id,
        {
            "points": points,
            "frame_width": width,
            "frame_height": height,
            "quality": quality,
        },
    )
    session = store.get(session_id)
    store.update(
        session_id,
        calibration_complete=True,
        performance_ms={
            **session.performance_ms,
            "calibration_save_ms": round((time.perf_counter() - started) * 1000, 1),
        },
    )
    return store.mark_ready_if_possible(session_id)


@app.get("/sessions/{session_id}/calibration-frame")
def calibration_frame(session_id: str, seconds: float = Query(default=0, ge=0)):
    """Return a JPEG frame for browsers that cannot decode the local video directly."""
    session = store.get(session_id)
    video_path = store.video_path(session_id)
    if not session.video_uploaded or video_path is None:
        raise HTTPException(409, "Upload a video before requesting a frame")
    capture = cv2.VideoCapture(str(video_path))
    try:
        if not capture.isOpened():
            raise HTTPException(422, "The uploaded video could not be opened")
        width = int(capture.get(cv2.CAP_PROP_FRAME_WIDTH))
        height = int(capture.get(cv2.CAP_PROP_FRAME_HEIGHT))
        fps = float(capture.get(cv2.CAP_PROP_FPS) or 30.0)
        frames = int(capture.get(cv2.CAP_PROP_FRAME_COUNT) or 0)
        duration = frames / fps if frames else 0.0
        if duration:
            seconds = min(seconds, max(0.0, duration - 1.0 / fps))
        capture.set(cv2.CAP_PROP_POS_MSEC, seconds * 1000.0)
        ok, frame = capture.read()
        if not ok:
            raise HTTPException(422, "No frame is available at this time")
        display_width = min(width, 1280)
        if width > display_width:
            frame = cv2.resize(frame, (display_width, round(height * display_width / width)))
        encoded, data = cv2.imencode(".jpg", frame, [cv2.IMWRITE_JPEG_QUALITY, 85])
        if not encoded:
            raise HTTPException(500, "Could not encode calibration frame")
        return Response(
            content=data.tobytes(),
            media_type="image/jpeg",
            headers={
                "X-Frame-Width": str(width),
                "X-Frame-Height": str(height),
                "X-Video-Duration": str(duration),
                "Cache-Control": "no-store",
            },
        )
    finally:
        capture.release()


@app.post("/sessions/{session_id}/analyze", response_model=JobProgress, status_code=status.HTTP_202_ACCEPTED)
def start_analysis(session_id: str, payload: AnalyzeRequest):
    """Start an analysis job and return its progress."""
    try:
        return worker.start(session_id, payload)
    except ValueError as error:
        raise HTTPException(409, str(error)) from error


@app.post("/sessions/{session_id}/cancel", response_model=JobProgress)
def cancel_analysis(session_id: str):
    """Request cancellation of the session analysis."""
    try:
        return worker.cancel(session_id)
    except ValueError as error:
        raise HTTPException(409, str(error)) from error


@app.get("/sessions/{session_id}/events")
async def analysis_events(session_id: str):
    """Stream analysis progress and events to the client."""
    worker.reconcile_session(session_id)
    subscriber = worker.subscribe(session_id)

    async def stream():
        """Yield events to the client while the subscription is active."""
        try:
            current = store.get(session_id).progress
            if current is not None:
                yield f"data: {current.model_dump_json()}\n\n"
                if current.status in {
                    SessionStatus.COMPLETED,
                    SessionStatus.FAILED,
                    SessionStatus.CANCELLED,
                }:
                    return
            while True:
                try:
                    update = await asyncio.to_thread(subscriber.get, True, 15)
                except queue.Empty:
                    yield ": keep-alive\n\n"
                    continue
                yield f"data: {update.model_dump_json()}\n\n"
                if update.status in {
                    SessionStatus.COMPLETED,
                    SessionStatus.FAILED,
                    SessionStatus.CANCELLED,
                }:
                    return
        finally:
            worker.unsubscribe(session_id, subscriber)

    return StreamingResponse(
        stream(),
        media_type="text/event-stream",
        headers={"Cache-Control": "no-cache"},
    )


@app.get("/sessions/{session_id}/result", response_model=AnalysisResult)
def analysis_result(session_id: str):
    """Return the saved analysis result."""
    session = store.get(session_id)
    result_path = store.paths(session_id)["result"]
    if session.result_url is None or not result_path.exists():
        raise HTTPException(409, "Analysis result is not ready")
    return json.loads(result_path.read_text(encoding="utf-8"))


@app.get("/sessions/{session_id}/overlay")
def analysis_overlay(session_id: str):
    """Return the saved visualization overlay data."""
    session = store.get(session_id)
    overlay_path = store.paths(session_id)["overlay"]
    if session.overlay_url is None or not overlay_path.exists():
        raise HTTPException(409, "Analysis overlay is not ready")
    return json.loads(overlay_path.read_text(encoding="utf-8"))


@app.get("/sessions/{session_id}/source-video")
def source_video(session_id: str):
    """Serve the session source video."""
    session = store.get(session_id)
    video_path = store.video_path(session_id)
    if not session.upload_complete or video_path is None or not video_path.exists():
        raise HTTPException(409, "Source video is not ready")
    ext = video_path.suffix.lower()
    media_type = {
        ".mp4": "video/mp4",
        ".m4v": "video/mp4",
        ".mov": "video/quicktime",
        ".avi": "video/x-msvideo",
    }.get(ext, "application/octet-stream")
    return FileResponse(video_path, media_type=media_type)


@app.post("/sessions/{session_id}/render", response_model=JobProgress, status_code=status.HTTP_202_ACCEPTED)
def render_analysis_video(session_id: str):
    """Start rendering a video from analysis artifacts."""
    try:
        return worker.start_render(session_id)
    except ValueError as error:
        raise HTTPException(409, str(error)) from error


@app.get("/sessions/{session_id}/video")
def analysis_video(session_id: str, download: bool = False):
    """Serve the rendered video, optionally as a download."""
    session = store.get(session_id)
    video_path = store.paths(session_id)["video"]
    if session.status != SessionStatus.COMPLETED or not video_path.exists():
        raise HTTPException(409, "Annotated video is not ready")
    return FileResponse(
        video_path,
        media_type="video/mp4",
        filename="tennis-analysis.mp4",
        content_disposition_type="attachment" if download else "inline",
    )


@app.get("/sessions/{session_id}/report")
def analysis_report(session_id: str, lang: str = "he"):
    """Serve a standalone printable HTML training report for the session."""
    session = store.get(session_id)
    paths = store.paths(session_id)
    result_path = paths["result"]
    if session.result_url is None or not result_path.exists():
        raise HTTPException(409, "Analysis result is not ready")
    result = json.loads(result_path.read_text(encoding="utf-8"))
    report_lang = "en" if str(lang).lower().startswith("en") else "he"
    snap_video = paths["video"] if paths["video"].exists() else store.video_path(session_id)
    snap_uri, snap_cap = extract_session_snapshot_data_uri(
        snap_video,
        result,
        is_en=(report_lang == "en"),
    )
    html_doc = build_session_report_html(
        result,
        lang=report_lang,
        handedness=session.handedness,
        wall_distance_m=session.wall_distance_m,
        snapshot_data_uri=snap_uri,
        snapshot_caption=snap_cap,
    )
    return HTMLResponse(content=html_doc)


@app.get("/sessions/{session_id}/bundle")
def analysis_bundle(session_id: str, lang: str = "he"):
    """Download a ZIP bundle containing the annotated video (with audio), HTML report, and JSON data."""
    session = store.get(session_id)
    paths = store.paths(session_id)
    video_path = paths["video"]
    result_path = paths["result"]
    if session.status != SessionStatus.COMPLETED or not video_path.exists():
        raise HTTPException(409, "Annotated video is not ready")
    if not result_path.exists():
        raise HTTPException(409, "Analysis result is not ready")

    result_raw = result_path.read_text(encoding="utf-8")
    result = json.loads(result_raw)
    report_lang = "en" if str(lang).lower().startswith("en") else "he"
    snap_uri, snap_cap = extract_session_snapshot_data_uri(
        video_path,
        result,
        is_en=(report_lang == "en"),
    )
    report_html = build_session_report_html(
        result,
        lang=report_lang,
        handedness=session.handedness,
        wall_distance_m=session.wall_distance_m,
        snapshot_data_uri=snap_uri,
        snapshot_caption=snap_cap,
    )

    bundle_path = video_path.parent / f"tennis-session-{report_lang}.zip"
    tmp_bundle = video_path.parent / f".tennis-session-{report_lang}.zip.tmp"
    with zipfile.ZipFile(tmp_bundle, mode="w") as zf:
        zf.write(video_path, arcname="tennis-analysis.mp4", compress_type=zipfile.ZIP_STORED)
        zf.writestr(
            "training-report.html",
            report_html.encode("utf-8"),
            compress_type=zipfile.ZIP_DEFLATED,
        )
        zf.writestr(
            "session-result.json",
            result_raw.encode("utf-8"),
            compress_type=zipfile.ZIP_DEFLATED,
        )
    tmp_bundle.replace(bundle_path)

    return FileResponse(
        bundle_path,
        media_type="application/zip",
        filename="tennis-ai-coach-session.zip",
        content_disposition_type="attachment",
    )


_LIVE_UPLOAD_ID_RE = re.compile(r"^[0-9a-f]{32}$")


def _live_uploads_dir() -> Path:
    # Use fast local temp storage (SSD) instead of external project disks for instant live video caching.
    target = Path(tempfile.gettempdir()) / "tennis_ai_coach_live_uploads"
    target.mkdir(parents=True, exist_ok=True)
    return target


def _cleanup_old_live_uploads(max_age_sec: float = 7200.0) -> None:
    uploads_dir = _live_uploads_dir()
    cutoff = time.time() - max_age_sec
    for item in uploads_dir.iterdir():
        try:
            if item.is_file() and item.stat().st_mtime < cutoff:
                item.unlink(missing_ok=True)
        except OSError:
            pass


def _resolve_live_upload(upload_id: str) -> Path:
    if not _LIVE_UPLOAD_ID_RE.match(upload_id):
        raise ValueError("Invalid upload_id")
    uploads_dir = _live_uploads_dir()
    for ext in ALLOWED_EXTENSIONS:
        cand = uploads_dir / f"{upload_id}{ext}"
        if cand.is_file():
            return cand
    raise FileNotFoundError(f"Live upload not found: {upload_id}")


@app.post("/live-video/upload", status_code=status.HTTP_201_CREATED)
async def upload_live_video(video: Annotated[UploadFile, File()]) -> dict[str, Any]:
    """Upload a video file once for zero-drop server-side PyAV live streaming."""
    extension = Path(video.filename or "").suffix.lower()
    if extension not in ALLOWED_EXTENSIONS:
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail=f"Unsupported video format '{extension}'. Allowed: {', '.join(sorted(ALLOWED_EXTENSIONS))}",
        )
    _cleanup_old_live_uploads()
    upload_id = uuid.uuid4().hex
    uploads_dir = _live_uploads_dir()
    tmp_path = uploads_dir / f"{upload_id}{extension}.tmp"
    final_path = uploads_dir / f"{upload_id}{extension}"
    total_bytes = 0
    try:
        with tmp_path.open("wb") as handle:
            while True:
                chunk = await video.read(1024 * 1024)
                if not chunk:
                    break
                total_bytes += len(chunk)
                if total_bytes > MAX_UPLOAD_BYTES:
                    raise HTTPException(
                        status_code=status.HTTP_413_REQUEST_ENTITY_TOO_LARGE,
                        detail=f"Video exceeds maximum allowed size ({MAX_UPLOAD_BYTES // (1024 * 1024)} MB)",
                    )
                handle.write(chunk)
        tmp_path.replace(final_path)
    except Exception:
        tmp_path.unlink(missing_ok=True)
        final_path.unlink(missing_ok=True)
        raise
    finally:
        await video.close()

    def _probe(path: Path) -> tuple[int, int, float, int]:
        reader = VideoReader(path)
        try:
            return reader.width, reader.height, float(reader.fps), int(reader.frame_count)
        finally:
            reader.close()

    try:
        w, h, fps, frame_count = await asyncio.to_thread(_probe, final_path)
    except Exception as exc:
        final_path.unlink(missing_ok=True)
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail=f"Could not read video metadata: {exc}",
        ) from exc

    return {
        "upload_id": upload_id,
        "frame_width": w,
        "frame_height": h,
        "fps": round(fps, 3),
        "frame_count": frame_count,
        "duration_s": round(frame_count / max(fps, 1.0), 3) if frame_count > 0 else 0.0,
    }


@app.api_route("/live-video/{upload_id}", methods=["GET", "HEAD"])
def check_live_video(upload_id: str) -> dict[str, Any]:
    """Check whether a pre-cached live video upload still exists on the server."""
    try:
        _resolve_live_upload(upload_id)
    except (ValueError, FileNotFoundError) as exc:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail="Live upload not found",
        ) from exc
    return {"exists": True, "upload_id": upload_id}


@app.delete("/live-video/{upload_id}")
def delete_live_video(upload_id: str) -> dict[str, bool]:
    """Delete a temporary server-side live video upload."""
    try:
        target = _resolve_live_upload(upload_id)
    except (ValueError, FileNotFoundError):
        return {"deleted": False}
    target.unlink(missing_ok=True)
    return {"deleted": True}


@app.websocket("/ws/live-session")
async def live_camera_session(websocket: WebSocket):
    """Real-time WebSocket stream for Live Camera & Server-Side Live Video Coaching."""
    await websocket.accept()
    settings = AppSettings()
    processor: LiveCameraProcessor | None = None
    pose_est: Any = None
    video_stream_task: asyncio.Task[None] | None = None
    video_stop_event = threading.Event()
    ws_send_lock = asyncio.Lock()

    async def _send_json_safe(payload: dict[str, Any]) -> None:
        async with ws_send_lock:
            await websocket.send_json(payload)

    async def _send_frame_pair(preview_bytes: bytes, payload: dict[str, Any]) -> None:
        async with ws_send_lock:
            await websocket.send_bytes(preview_bytes)
            await websocket.send_json(payload)

    async def _run_server_video_stream(
        video_path: Path,
        proc: LiveCameraProcessor,
        total_frames: int,
    ) -> None:
        reader = VideoReader(video_path)
        try:
            frame_iter = iter(reader.frames())

            def _next_processed() -> tuple[bytes, dict[str, Any]] | None:
                if video_stop_event.is_set():
                    return None
                try:
                    _idx, frame_bgr = next(frame_iter)
                except StopIteration:
                    return None
                payload = proc.process_frame(frame_bgr)
                payload["total_frames"] = total_frames
                preview = encode_preview_jpeg(frame_bgr, max_side=720, quality=76)
                return preview, payload

            while not video_stop_event.is_set():
                step = await asyncio.to_thread(_next_processed)
                if step is None:
                    break
                preview_bytes, payload = step
                await _send_frame_pair(preview_bytes, payload)
        except (WebSocketDisconnect, asyncio.CancelledError):
            return
        except (OSError, RuntimeError, ValueError) as exc:
            try:
                await _send_json_safe({"type": "error", "detail": str(exc)})
            except (WebSocketDisconnect, RuntimeError):
                pass
            return
        finally:
            reader.close()

        try:
            final_result = await asyncio.to_thread(proc.finalize)
            await _send_json_safe({"type": "session_summary", "result": final_result})
        except (WebSocketDisconnect, asyncio.CancelledError, RuntimeError):
            pass

    try:
        while True:
            packet = await websocket.receive()
            if packet.get("type") == "websocket.disconnect":
                break
            text_data = packet.get("text")
            if text_data is not None:
                try:
                    msg = json.loads(text_data)
                except ValueError as exc:
                    await _send_json_safe({"type": "error", "detail": f"Invalid JSON: {exc}"})
                    continue
                msg_type = str(msg.get("type", "")).lower()
                if msg_type == "config":
                    try:
                        cfg = parse_live_config(msg, settings)
                    except (TypeError, ValueError) as exc:
                        await _send_json_safe({"type": "error", "detail": str(exc)})
                        continue
                    det_factory = getattr(app.state, "live_detector_factory", None) or worker._create_detector
                    pose_factory = getattr(app.state, "live_pose_factory", None) or build_default_pose_estimator
                    try:
                        detector, det_lock = await asyncio.to_thread(
                            get_shared_live_detector, settings, det_factory
                        )
                        if pose_est is None:
                            pose_est = await asyncio.to_thread(pose_factory, settings)
                    except (OSError, RuntimeError, ValueError) as exc:
                        await _send_json_safe({"type": "error", "detail": str(exc)})
                        continue
                    processor = LiveCameraProcessor(
                        cfg,
                        detector,
                        pose_est,
                        settings,
                        detector_lock=det_lock,
                    )
                    active_ep = getattr(detector, "active_provider", settings.detector_mode)
                    await _send_json_safe(
                        {
                            "type": "configured",
                            "active_provider": active_ep,
                            "pose_stride": cfg.pose_stride,
                            "frame_width": cfg.frame_width,
                            "frame_height": cfg.frame_height,
                            "fps": cfg.fps,
                            "wall_inverse_matrix": cfg.wall.inverse_matrix.tolist(),
                        }
                    )
                elif msg_type == "start_video":
                    if video_stream_task is not None and not video_stream_task.done():
                        video_stop_event.set()
                        await video_stream_task
                    video_stop_event.clear()
                    try:
                        upload_id = str(msg.get("upload_id", ""))
                        video_path = _resolve_live_upload(upload_id)
                        reader_probe = VideoReader(video_path)
                        try:
                            orig_w = reader_probe.width
                            orig_h = reader_probe.height
                            native_fps = float(reader_probe.fps)
                            total_frames = int(reader_probe.frame_count)
                        finally:
                            reader_probe.close()
                        raw_pts = msg.get("wall_points")
                        if not isinstance(raw_pts, list) or len(raw_pts) != 4:
                            raise ValueError("wall_points must contain exactly 4 [x, y] corners")
                        canvas_w = float(msg.get("canvas_width") or orig_w)
                        canvas_h = float(msg.get("canvas_height") or orig_h)
                        sx = orig_w / max(canvas_w, 1.0)
                        sy = orig_h / max(canvas_h, 1.0)
                        scaled_pts = [[float(p[0]) * sx, float(p[1]) * sy] for p in raw_pts]
                        cfg = parse_live_config(
                            {
                                "handedness": msg.get("handedness", "right"),
                                "wall_distance_m": msg.get("wall_distance_m", 3.0),
                                "fps": native_fps,
                                "frame_width": orig_w,
                                "frame_height": orig_h,
                                "pose_stride": int(msg.get("pose_stride", settings.pose_stride)),
                                "source_mode": "video",
                                "wall_points": scaled_pts,
                            },
                            settings,
                        )
                    except (FileNotFoundError, TypeError, ValueError, RuntimeError) as exc:
                        await _send_json_safe({"type": "error", "detail": str(exc)})
                        continue

                    det_factory = getattr(app.state, "live_detector_factory", None) or worker._create_detector
                    pose_factory = getattr(app.state, "live_pose_factory", None) or build_default_pose_estimator
                    try:
                        detector, det_lock = await asyncio.to_thread(
                            get_shared_live_detector, settings, det_factory
                        )
                        if pose_est is None:
                            pose_est = await asyncio.to_thread(pose_factory, settings)
                    except (OSError, RuntimeError, ValueError) as exc:
                        await _send_json_safe({"type": "error", "detail": str(exc)})
                        continue

                    processor = LiveCameraProcessor(
                        cfg,
                        detector,
                        pose_est,
                        settings,
                        detector_lock=det_lock,
                        video_path=video_path,
                    )
                    active_ep = getattr(detector, "active_provider", settings.detector_mode)
                    await _send_json_safe(
                        {
                            "type": "configured",
                            "active_provider": active_ep,
                            "pose_stride": cfg.pose_stride,
                            "frame_width": orig_w,
                            "frame_height": orig_h,
                            "fps": round(native_fps, 3),
                            "total_frames": total_frames,
                            "wall_inverse_matrix": cfg.wall.inverse_matrix.tolist(),
                            "server_video_stream": True,
                        }
                    )
                    video_stream_task = asyncio.create_task(
                        _run_server_video_stream(video_path, processor, total_frames)
                    )
                elif msg_type == "stop":
                    if video_stream_task is not None and not video_stream_task.done():
                        video_stop_event.set()
                        await video_stream_task
                        video_stream_task = None
                    elif processor is not None:
                        final_result = await asyncio.to_thread(processor.finalize)
                        await _send_json_safe({"type": "session_summary", "result": final_result})
                    else:
                        await _send_json_safe({"type": "session_summary", "result": None})
                else:
                    await _send_json_safe({"type": "error", "detail": f"Unknown message type: {msg_type}"})
                continue

            raw_bytes = packet.get("bytes")
            if raw_bytes is not None:
                if processor is None:
                    await _send_json_safe({"type": "error", "detail": "Send config before streaming frames"})
                    continue
                try:
                    frame_payload = await asyncio.to_thread(processor.process_jpeg, raw_bytes)
                except (OSError, RuntimeError, ValueError) as exc:
                    await _send_json_safe({"type": "error", "detail": str(exc)})
                    continue
                await _send_json_safe(frame_payload)
    except WebSocketDisconnect:
        pass
    finally:
        video_stop_event.set()
        if video_stream_task is not None and not video_stream_task.done():
            video_stream_task.cancel()
            try:
                await video_stream_task
            except (asyncio.CancelledError, WebSocketDisconnect, RuntimeError):
                pass
        if pose_est is not None and hasattr(pose_est, "close"):
            try:
                pose_est.close()
            except (OSError, RuntimeError):
                pass

