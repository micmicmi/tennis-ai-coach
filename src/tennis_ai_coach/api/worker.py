# מטרת הקובץ: תיאום עבודות ניתוח ברקע והעברת התקדמות ועדכונים ללקוחות.
"""Single-worker background job runner with SSE progress and early result publication."""

from __future__ import annotations

import json
import logging
import os
import queue
import threading
import time
from concurrent.futures import Future, ThreadPoolExecutor
from pathlib import Path
from typing import Any

import httpx

from tennis_ai_coach.api.live_session import get_shared_live_detector
from tennis_ai_coach.api.schemas import (
    AnalyzeRequest,
    JobError,
    JobProgress,
    LiveShotEvent,
    LiveSummary,
    SessionStatus,
)
from tennis_ai_coach.api.store import SessionStore, UploadState
from tennis_ai_coach.calibration import WallHomography
from tennis_ai_coach.config import AppSettings
from tennis_ai_coach.detection import RoboflowCloudDetector
from tennis_ai_coach.detection.cloud import _video_hash
from tennis_ai_coach.detection.local import DetectorCancelled, LocalDetector
from tennis_ai_coach.detection.onnx_detector import OnnxDetector
from tennis_ai_coach.pipeline import (
    AnalysisCancelled,
    analyze_video,
    render_video_from_artifacts,
)
from tennis_ai_coach.pose import MediaPipePoseEstimator
from tennis_ai_coach.video import (
    ProgressiveVideoReader,
    UploadStreamCancelled,
    UploadWaitError,
)

PROJECT_ROOT = Path(__file__).resolve().parents[3]
logger = logging.getLogger(__name__)


def _cache_matches_detector(path: Path, model_id: str | None, video_path: Path | None = None) -> bool:
    if not model_id or not path.is_file():
        return False
    try:
        cached = json.loads(path.read_text(encoding="utf-8"))
        return cached.get("model_id") == model_id and (
            video_path is None or cached.get("video_sha256") == _video_hash(video_path)
        )
    except (OSError, ValueError, AttributeError):
        logger.warning("Ignoring invalid detection cache: %s", path)
        return False


class AnalysisWorker:
    """Serialize analysis and rendering jobs and publish progress to subscribers."""
    def __init__(self, store: SessionStore) -> None:
        self.store = store
        self.executor = ThreadPoolExecutor(max_workers=1, thread_name_prefix="tennis-analysis")
        self._futures: dict[str, Future] = {}
        self._cancel: dict[str, threading.Event] = {}
        self._subscribers: dict[str, set[queue.Queue[JobProgress]]] = {}
        self._latest_live_summary: dict[str, LiveSummary | None] = {}
        self._latest_revision: dict[str, int | None] = {}
        self._latest_analysis_percent: dict[str, float] = {}
        self._lock = threading.RLock()

    def start(self, session_id: str, options: AnalyzeRequest) -> JobProgress:
        """Validate session readiness and enqueue a new analysis job."""
        session = self.store.get(session_id)
        if not session.video_uploaded or not session.calibration_complete:
            raise ValueError("Upload a video and save calibration before analysis")
        with self._lock:
            future = self._futures.get(session_id)
            if future is not None and not future.done():
                raise ValueError("Analysis is already queued or running")
            cancel = threading.Event()
            self._cancel[session_id] = cancel
            self._latest_live_summary[session_id] = None
            self._latest_revision[session_id] = None
            self._latest_analysis_percent[session_id] = 5.0
            self.store.paths(session_id)["overlay"].unlink(missing_ok=True)
            self.store.update(
                session_id,
                result_url=None,
                overlay_url=None,
                source_video_url=None,
                video_url=None,
            )
            progress = self._publish(session_id, SessionStatus.QUEUED, "queued", 0.0, "Analysis queued")
            queued_at = time.perf_counter()
            self._futures[session_id] = self.executor.submit(
                self._run, session_id, options, cancel, queued_at
            )
            return progress

    def start_render(self, session_id: str) -> JobProgress:
        """Return an existing video or enqueue rendering from saved artifacts."""
        self.store.get(session_id)
        paths = self.store.paths(session_id)
        video_path = self.store.video_path(session_id)
        if (
            video_path is None
            or not paths["result"].exists()
            or not paths["overlay"].exists()
            or not paths["calibration"].exists()
        ):
            raise ValueError("Analysis artifacts are not ready for rendering")
        if paths["video"].exists():
            self.store.update(session_id, video_url=f"/sessions/{session_id}/video")
            return self._publish(
                session_id, SessionStatus.COMPLETED, "complete", 100.0, "Annotated video ready"
            )
        with self._lock:
            future = self._futures.get(session_id)
            if future is not None and not future.done():
                raise ValueError("Analysis or render is already queued or running")
            cancel = threading.Event()
            self._cancel[session_id] = cancel
            progress = self._publish(
                session_id,
                SessionStatus.RUNNING,
                "rendering",
                70.0,
                "Rendering annotated video",
            )
            self._futures[session_id] = self.executor.submit(self._run_render, session_id, cancel)
            return progress

    def cancel(self, session_id: str) -> JobProgress:
        """Signal an active job and attempt to cancel it if still queued."""
        with self._lock:
            event = self._cancel.get(session_id)
            future = self._futures.get(session_id)
            if event is None or future is None or future.done():
                raise ValueError("No active analysis to cancel")
            event.set()
            future.cancel()
        return self._publish(
            session_id, SessionStatus.CANCELLED, "cancelled", 0.0, "Cancellation requested"
        )

    def subscribe(self, session_id: str) -> queue.Queue[JobProgress]:
        """Register a separate progress queue for a session subscriber."""
        self.store.get(session_id)
        subscriber: queue.Queue[JobProgress] = queue.Queue()
        with self._lock:
            self._subscribers.setdefault(session_id, set()).add(subscriber)
        return subscriber

    def unsubscribe(self, session_id: str, subscriber: queue.Queue[JobProgress]) -> None:
        """Remove a subscriber and discard its session entry when empty."""
        with self._lock:
            subscribers = self._subscribers.get(session_id)
            if subscribers is None:
                return
            subscribers.discard(subscriber)
            if not subscribers:
                self._subscribers.pop(session_id, None)

    def event_queue(self, session_id: str) -> queue.Queue[JobProgress]:
        """Subscribe to a session and return its progress queue."""
        return self.subscribe(session_id)

    def is_active(self, session_id: str) -> bool:
        """Report whether a session job is queued or still running."""
        with self._lock:
            future = self._futures.get(session_id)
            return future is not None and not future.done()

    def reconcile_session(self, session_id: str):
        """Mark a persisted job interrupted when this server has no such job."""
        with self._lock:
            session = self.store.get(session_id)
            future = self._futures.get(session_id)
            if session.status in (SessionStatus.QUEUED, SessionStatus.RUNNING) and (
                future is None or future.done()
            ):
                self._publish(
                    session_id, SessionStatus.FAILED, "failed", 0.0,
                    "Analysis interrupted by server restart",
                    JobError(code="Interrupted", message="The server restarted before this job finished. Start the analysis again."),
                )
                return self.store.get(session_id)
            return session

    def shutdown(self) -> None:
        """Stop accepting work and cancel queued futures without waiting."""
        self.executor.shutdown(wait=False, cancel_futures=True)

    def _publish(
        self,
        session_id: str,
        status: SessionStatus,
        stage: str,
        progress: float,
        message: str,
        error: JobError | None = None,
        *,
        revision: int | None = None,
        live_summary: LiveSummary | None = None,
        live_events: list[LiveShotEvent] | None = None,
    ) -> JobProgress:
        """Persist progress and send the update to each current subscriber."""
        with self._lock:
            effective_revision = (
                revision if revision is not None else self._latest_revision.get(session_id)
            )
            effective_summary = (
                live_summary
                if live_summary is not None
                else self._latest_live_summary.get(session_id)
            )
            if revision is not None:
                self._latest_revision[session_id] = revision
            if live_summary is not None:
                self._latest_live_summary[session_id] = live_summary
        update = JobProgress(
            session_id=session_id,
            status=status,
            stage=stage,
            progress=round(max(0.0, min(100.0, progress)), 1),
            message=message,
            error=error,
            revision=effective_revision,
            live_summary=effective_summary,
            live_events=live_events,
        )
        # Live deltas are delivered to subscribers, not retained in session metadata.
        persisted = (
            update.model_copy(update={"live_events": None})
            if update.live_events is not None
            else update
        )
        self.store.set_progress(session_id, persisted)
        with self._lock:
            subscribers = list(self._subscribers.get(session_id, ()))
        for subscriber in subscribers:
            subscriber.put(update)
        return update

    def _ensure_local_weights(self, weights_path: Path) -> None:
        """Download weights.pt on demand when configured via DETECTOR_WEIGHTS_URL or HF_WEIGHTS_REPO_ID."""
        if weights_path.is_file() and weights_path.stat().st_size > 1_000_000:
            return
        url = os.getenv("DETECTOR_WEIGHTS_URL", "").strip()
        if not url:
            repo_id = os.getenv("HF_WEIGHTS_REPO_ID", "").strip().strip("/")
            if repo_id:
                filename = os.getenv("HF_WEIGHTS_FILENAME", "weights.pt").strip().lstrip("/")
                url = f"https://huggingface.co/{repo_id}/resolve/main/{filename}"
        if not url:
            return
        weights_path.parent.mkdir(parents=True, exist_ok=True)
        tmp_path = weights_path.with_suffix(".pt.tmp")
        logger.info("Downloading detector weights from %s to %s", url, weights_path)
        with httpx.stream("GET", url, follow_redirects=True, timeout=120.0) as resp:
            resp.raise_for_status()
            with tmp_path.open("wb") as out:
                for chunk in resp.iter_bytes(1024 * 1024):
                    out.write(chunk)
        tmp_path.replace(weights_path)

    def _ensure_onnx_weights(self, onnx_path: Path) -> None:
        """Download rfdetr_small_v2.onnx on demand when configured via ONNX_DETECTOR_WEIGHTS_URL."""
        if onnx_path.is_file() and onnx_path.stat().st_size > 1_000_000:
            return
        url = os.getenv("ONNX_DETECTOR_WEIGHTS_URL", "").strip()
        if not url:
            return
        onnx_path.parent.mkdir(parents=True, exist_ok=True)
        tmp_path = onnx_path.with_suffix(".onnx.tmp")
        logger.info("Downloading ONNX detector weights from %s to %s", url, onnx_path)
        with httpx.stream("GET", url, follow_redirects=True, timeout=120.0) as resp:
            resp.raise_for_status()
            with tmp_path.open("wb") as out:
                for chunk in resp.iter_bytes(1024 * 1024):
                    out.write(chunk)
        tmp_path.replace(onnx_path)

    def _create_detector(self, settings: Any) -> Any:
        """Instantiate local RF-DETR, ONNX Runtime, or cloud Roboflow detector based on configuration."""
        mode = str(getattr(settings, "detector_mode", "local")).lower()
        if mode == "onnx":
            onnx_path = Path(
                getattr(
                    settings,
                    "onnx_detector_weights",
                    "models/rfdetr_small_hard_frames_v2/rfdetr_small_v2.onnx",
                )
            )
            if not onnx_path.is_absolute():
                onnx_path = PROJECT_ROOT / onnx_path
            self._ensure_onnx_weights(onnx_path)
            trt_cache_raw = str(getattr(settings, "trt_cache_dir", "") or "").strip()
            trt_cache_path = Path(trt_cache_raw) if trt_cache_raw else (onnx_path.parent / "trt_cache")
            if not trt_cache_path.is_absolute():
                trt_cache_path = PROJECT_ROOT / trt_cache_path
            return OnnxDetector(
                onnx_path,
                device=settings.local_detector_device,
                confidence=settings.detector_confidence,
                trt_fp16=bool(getattr(settings, "trt_fp16_enable", True)),
                trt_cache_dir=trt_cache_path,
            )
        if mode == "cloud":
            api_key = str(getattr(settings, "roboflow_api_key", "") or "").strip()
            if not api_key:
                raise RuntimeError("ROBOFLOW_API_KEY is required when DETECTOR_MODE=cloud")
            return RoboflowCloudDetector(
                settings.roboflow_api_url,
                api_key,
                settings.roboflow_model_id,
                settings.detector_confidence,
            )

        python_path = Path(settings.local_detector_python)
        weights_path = Path(settings.local_detector_weights)
        if not python_path.is_absolute():
            python_path = PROJECT_ROOT / python_path
        if not weights_path.is_absolute():
            weights_path = PROJECT_ROOT / weights_path
        self._ensure_local_weights(weights_path)

        if mode == "auto" and not (python_path.is_file() and weights_path.is_file()):
            api_key = str(getattr(settings, "roboflow_api_key", "") or "").strip()
            if api_key:
                return RoboflowCloudDetector(
                    settings.roboflow_api_url,
                    api_key,
                    settings.roboflow_model_id,
                    settings.detector_confidence,
                )
            raise FileNotFoundError(
                f"Detector weights not found at {weights_path} and ROBOFLOW_API_KEY is not set."
            )

        return LocalDetector(
            python_path,
            PROJECT_ROOT / "scripts/local_detector_worker.py",
            weights_path,
            settings.local_detector_device,
            settings.detector_confidence,
        )

    def _run(
        self,
        session_id: str,
        options: AnalyzeRequest,
        cancel: threading.Event,
        queued_at: float,
    ) -> None:
        """Load resources, analyze a session and publish progress or errors."""
        detector: Any = None
        pose: Any = None
        reader: ProgressiveVideoReader | None = None
        started = time.perf_counter()
        timings: dict[str, Any] = {"queue_ms": round((started - queued_at) * 1000, 1)}
        try:
            paths = self.store.paths(session_id)
            session = self.store.get(session_id)
            video_path = self.store.video_path(session_id)
            if video_path is None:
                raise FileNotFoundError("Uploaded video is missing")
            self._publish(session_id, SessionStatus.RUNNING, "setup", 1.0, "Loading models")
            setup_started = time.perf_counter()
            settings = AppSettings()
            pose_path = Path(settings.pose_model_path)
            if not pose_path.is_absolute():
                pose_path = PROJECT_ROOT / pose_path
            use_shared_onnx = (
                str(getattr(settings, "detector_mode", "")).lower() == "onnx"
                and "_create_detector" not in self.__dict__
            )
            if use_shared_onnx:
                detector, _ = get_shared_live_detector(settings, self._create_detector)
            else:
                detector = self._create_detector(settings)
            if hasattr(detector, "cancellation_check"):
                detector.cancellation_check = cancel.is_set
            provider = getattr(detector, "active_provider", None) or str(
                getattr(settings, "detector_mode", "local")
            )
            device_label = (
                "GPU"
                if any(k in str(provider).lower() for k in ("tensorrt", "cuda"))
                else "CPU"
            )
            logger.info(
                "[Tennis AI Coach] Session %s | Detector: %s (%s) | Pose: MediaPipe XNNPACK (CPU, stride=%s)",
                session_id[:8],
                provider,
                device_label,
                getattr(settings, "pose_stride", 3),
            )
            pose = MediaPipePoseEstimator(pose_path)
            wall = WallHomography.from_json(paths["calibration"])
            upload_state: UploadState | None = None
            # A growing upload can be decoded while later chunks are still arriving.
            if not session.upload_complete and session.upload_total_bytes is not None:
                upload_state = self.store.get_upload_state(session_id)
                reader = ProgressiveVideoReader(
                    video_path,
                    upload_state.condition,
                    upload_state.snapshot,
                    cancel_event=cancel,
                )
                if (reader.width, reader.height) != wall.frame_size:
                    raise ValueError(
                        f"Calibration is {wall.frame_size[0]}x{wall.frame_size[1]}, "
                        f"but the video is {reader.width}x{reader.height}"
                    )
            timings["setup_ms"] = round((time.perf_counter() - setup_started) * 1000, 1)

            def on_progress(stage: str, current: int, total: int, msg: str) -> None:
                if total:
                    ratio = current / total
                    max_analysis_percent = 65.0
                elif stage == "analysis" and upload_state is not None:
                    snap = upload_state.snapshot()
                    if snap.total_bytes:
                        ratio = snap.bytes_written / snap.total_bytes
                    else:
                        ratio = min(0.95, current / (current + 120))
                    max_analysis_percent = 64.0
                else:
                    ratio = 0.0
                    max_analysis_percent = 65.0
                if stage == "analysis":
                    percent = 5.0 + ratio * 60.0
                    with self._lock:
                        self._latest_analysis_percent[session_id] = max(
                            self._latest_analysis_percent.get(session_id, 5.0),
                            min(max_analysis_percent, percent),
                        )
                        percent = self._latest_analysis_percent[session_id]
                elif stage == "events":
                    percent = 65.0 + ratio * 5.0
                    if current == total:
                        self.store.update(
                            session_id,
                            result_url=f"/sessions/{session_id}/result",
                            overlay_url=f"/sessions/{session_id}/overlay",
                            source_video_url=f"/sessions/{session_id}/source-video",
                        )
                        self._publish(
                            session_id,
                            SessionStatus.RUNNING,
                            "results_ready",
                            percent,
                            "Results ready; rendering annotated video" if options.render_video else "Results ready",
                        )
                        return
                elif stage == "rendering":
                    percent = 70.0 + ratio * 29.0
                else:
                    percent = 100.0
                self._publish(session_id, SessionStatus.RUNNING, stage, percent, msg)

            def on_live_event(payload: dict[str, Any]) -> None:
                summary = LiveSummary(**payload["live_summary"])
                events = [LiveShotEvent(**item) for item in payload.get("live_events", [])]
                with self._lock:
                    percent = max(5.0, min(65.0, self._latest_analysis_percent.get(session_id, 5.0)))
                self._publish(
                    session_id,
                    SessionStatus.RUNNING,
                    "analysis",
                    percent,
                    f"Analyzed {summary.analyzed_frames} frames ({summary.total_strokes} strokes)",
                    revision=payload["revision"],
                    live_summary=summary,
                    live_events=events,
                )

            cache_matches = options.reuse_detections and _cache_matches_detector(
                paths["cache"], getattr(detector, "model_id", None), video_path
            )
            analyze_video(
                video_path,
                detector,
                pose,
                wall,
                settings,
                session.wall_distance_m,
                session.handedness,
                paths["result"],
                paths["video"] if options.render_video else None,
                options.max_frames,
                paths["cache"],
                cache_matches,
                output_overlay=paths["overlay"],
                progress_callback=on_progress,
                cancellation_check=cancel.is_set,
                performance_metrics=timings,
                event_callback=on_live_event,
                video_reader=reader,
            )
            self.store.update(
                session_id,
                result_url=f"/sessions/{session_id}/result",
                overlay_url=f"/sessions/{session_id}/overlay",
                source_video_url=f"/sessions/{session_id}/source-video",
                video_url=f"/sessions/{session_id}/video" if options.render_video else None,
            )
            self._publish(session_id, SessionStatus.COMPLETED, "complete", 100.0, "Analysis complete")
        except (AnalysisCancelled, DetectorCancelled, UploadStreamCancelled):
            self._publish(session_id, SessionStatus.CANCELLED, "cancelled", 0.0, "Analysis cancelled")
        except UploadWaitError as error:
            logger.exception("Analysis job failed waiting for upload in session %s", session_id)
            detail = JobError(code=type(error).__name__, message=str(error))
            self._publish(session_id, SessionStatus.FAILED, "failed", 0.0, "Analysis failed", detail)
        except Exception as error:
            logger.exception("Analysis job failed for session %s", session_id)
            detail = JobError(code=type(error).__name__, message=str(error))
            self._publish(session_id, SessionStatus.FAILED, "failed", 0.0, "Analysis failed", detail)
        finally:
            timings["job_ms"] = round((time.perf_counter() - started) * 1000, 1)
            try:
                current = self.store.get(session_id)
                changes: dict[str, Any] = {
                    "performance_ms": {
                        **current.performance_ms,
                        **{k: v for k, v in timings.items() if not k.startswith("_")},
                    }
                }
                if "_analyzed_frames" in timings:
                    changes["analyzed_frames"] = timings["_analyzed_frames"]
                if "_detection_cache_used" in timings:
                    changes["detection_cache_used"] = timings["_detection_cache_used"]
                if "_pose_inferences" in timings:
                    changes["pose_inferences"] = timings["_pose_inferences"]
                if "_pose_stride" in timings:
                    changes["pose_stride"] = timings["_pose_stride"]
                if "_detection_workers" in timings:
                    changes["detection_workers"] = timings["_detection_workers"]
                self.store.update(session_id, **changes)
            except OSError as exc:
                logger.warning("Failed persisting job metrics for session %s: %s", session_id, exc)
            if reader is not None:
                reader.close()
            if detector is not None:
                if hasattr(detector, "cancellation_check"):
                    detector.cancellation_check = lambda: False
                if not locals().get("use_shared_onnx", False) and hasattr(detector, "close"):
                    detector.close()
            if pose is not None and hasattr(pose, "close"):
                pose.close()

    def _run_render(self, session_id: str, cancel: threading.Event) -> None:
        """Render an annotated video from existing session artifacts."""
        started = time.perf_counter()
        try:
            paths = self.store.paths(session_id)
            video_path = self.store.video_path(session_id)
            if video_path is None:
                raise FileNotFoundError("Uploaded video is missing")
            settings = AppSettings()

            def on_progress(stage: str, current: int, total: int, msg: str) -> None:
                ratio = (current / total) if total else 0.0
                percent = 70.0 + ratio * 29.0 if stage == "rendering" else 100.0
                self._publish(session_id, SessionStatus.RUNNING, stage, percent, msg)

            render_video_from_artifacts(
                video_path,
                paths["calibration"],
                paths["result"],
                paths["overlay"],
                paths["video"],
                settings,
                progress_callback=on_progress,
                cancellation_check=cancel.is_set,
            )
            self.store.update(session_id, video_url=f"/sessions/{session_id}/video")
            self._publish(
                session_id, SessionStatus.COMPLETED, "complete", 100.0, "Annotated video ready"
            )
        except AnalysisCancelled:
            self._publish(session_id, SessionStatus.CANCELLED, "cancelled", 0.0, "Render cancelled")
        except Exception as error:
            logger.exception("On-demand render failed for session %s", session_id)
            detail = JobError(code=type(error).__name__, message=str(error))
            self._publish(session_id, SessionStatus.FAILED, "failed", 0.0, "Render failed", detail)
        finally:
            render_ms = round((time.perf_counter() - started) * 1000, 1)
            try:
                current = self.store.get(session_id)
                self.store.update(
                    session_id,
                    performance_ms={**current.performance_ms, "render_ms": render_ms},
                )
            except OSError as exc:
                logger.warning("Failed persisting render metrics for session %s: %s", session_id, exc)
