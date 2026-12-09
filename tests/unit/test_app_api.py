"""Unit and API contract tests for the FastAPI web app, static routes, and worker."""

from __future__ import annotations

import json
import threading
import time
from pathlib import Path

import cv2
import numpy as np
import pytest
from fastapi.testclient import TestClient

from tennis_ai_coach.api import app as app_module
from tennis_ai_coach.api import worker as worker_module
from tennis_ai_coach.api.schemas import (
    JobProgress,
    LiveShotEvent,
    LiveSummary,
    SessionCreate,
    SessionStatus,
)
from tennis_ai_coach.api.store import SessionStore
from tennis_ai_coach.api.worker import AnalysisWorker


def test_interrupted_session_is_reconciled_after_restart(tmp_path: Path) -> None:
    store = SessionStore(tmp_path / "sessions")
    session = store.create(SessionCreate())
    sid = session.session_id
    store.update(sid, status=SessionStatus.RUNNING, result_url=f"/sessions/{sid}/result")
    worker = AnalysisWorker(store)
    try:
        recovered = worker.reconcile_session(sid)
        assert recovered.status == SessionStatus.FAILED
        assert recovered.progress.error.code == "Interrupted"
        assert recovered.result_url == f"/sessions/{sid}/result"
    finally:
        worker.shutdown()


def test_active_session_is_not_marked_interrupted(tmp_path: Path) -> None:
    store = SessionStore(tmp_path / "sessions")
    session = store.create(SessionCreate())
    worker = AnalysisWorker(store)
    gate = threading.Event()
    try:
        store.update(session.session_id, status=SessionStatus.RUNNING)
        worker._futures[session.session_id] = worker.executor.submit(gate.wait, 5)
        assert worker.reconcile_session(session.session_id).status == SessionStatus.RUNNING
    finally:
        gate.set()
        worker.shutdown()


def _sample_video(path: Path) -> None:
    writer = cv2.VideoWriter(str(path), cv2.VideoWriter_fourcc(*"MJPG"), 10, (64, 48))
    assert writer.isOpened()
    for _ in range(3):
        writer.write(np.zeros((48, 64, 3), dtype=np.uint8))
    writer.release()


def test_serves_wizard_classic_and_research_routes() -> None:
    with TestClient(app_module.app) as client:
        for route in (
            "/",
            "/app",
            "/design_system.css",
            "/app_wizard.css",
            "/app_wizard.js",
            "/canvas_player.js",
            "/coach_insights.js",
            "/research/index_new.html",
            "/research/assets/media/tennis-analysis-poster.jpg",
        ):
            response = client.get(route)
            assert response.status_code == 200, f"Failed GET {route}: {response.status_code}"
        expected_classic = 200 if (app_module.WEB_ROOT / "classic" / "app.html").is_file() else 404
        assert client.get("/classic").status_code == expected_classic
        report = client.get("/research/index_new.html")
        assert "Tennis AI Coach | דוח מחקר והנדסה מאוחד" in report.text


def test_session_create_enforces_calibrated_distance_bounds(tmp_path: Path, monkeypatch: pytest.MonkeyPatch) -> None:
    store = SessionStore(tmp_path / "sessions")
    monkeypatch.setattr(app_module, "store", store)
    with TestClient(app_module.app) as client:
        assert client.post("/sessions", json={"handedness": "left", "wall_distance_m": 1.5}).status_code == 422
        assert client.post("/sessions", json={"handedness": "left", "wall_distance_m": 6.5}).status_code == 422
        ok = client.post("/sessions", json={"handedness": "left", "wall_distance_m": 2.0})
        assert ok.status_code == 201
        assert ok.json()["handedness"] == "left"
        assert ok.json()["wall_distance_m"] == 2.0


def test_annotated_video_download_and_playback(tmp_path: Path, monkeypatch: pytest.MonkeyPatch) -> None:
    store = SessionStore(tmp_path / "sessions")
    monkeypatch.setattr(app_module, "store", store)
    session = store.create(SessionCreate(handedness="right", wall_distance_m=2.5))
    url = f"/sessions/{session.session_id}/video"
    with TestClient(app_module.app) as client:
        assert client.get(url + "?download=true").status_code == 409
        store.paths(session.session_id)["video"].write_bytes(b"synthetic-mp4")
        assert client.get(url + "?download=true").status_code == 409
        store.update(session.session_id, status=SessionStatus.COMPLETED)
        playback = client.get(url)
        download = client.get(url + "?download=true")
        assert playback.status_code == download.status_code == 200
        assert playback.headers["content-disposition"].startswith("inline;")
        assert download.headers["content-disposition"] == 'attachment; filename="tennis-analysis.mp4"'
        assert download.headers["content-type"] == "video/mp4"
        assert download.content == playback.content == b"synthetic-mp4"
        store.paths(session.session_id)["video"].unlink()
        assert client.get(url + "?download=true").status_code == 409


def test_session_upload_and_calibration_flow(tmp_path: Path, monkeypatch: pytest.MonkeyPatch) -> None:
    store = SessionStore(tmp_path / "sessions")
    worker = AnalysisWorker(store)
    monkeypatch.setattr(app_module, "store", store)
    monkeypatch.setattr(app_module, "worker", worker)
    source = tmp_path / "sample.avi"
    _sample_video(source)

    with TestClient(app_module.app) as client:
        created = client.post("/sessions", json={"handedness": "right", "wall_distance_m": 4.0})
        assert created.status_code == 201
        session_id = created.json()["session_id"]

        with source.open("rb") as video:
            uploaded = client.post(
                f"/sessions/{session_id}/upload",
                files={"video": ("sample.avi", video, "video/x-msvideo")},
            )
        assert uploaded.status_code == 200
        assert uploaded.json()["video_uploaded"] is True
        assert uploaded.json()["video_size_bytes"] > 0

        frame = client.get(f"/sessions/{session_id}/calibration-frame?seconds=0.1")
        assert frame.status_code == 200
        assert frame.headers["content-type"] == "image/jpeg"
        assert frame.headers["x-frame-width"] == "64"
        assert frame.headers["x-frame-height"] == "48"
        image = cv2.imdecode(np.frombuffer(frame.content, dtype=np.uint8), cv2.IMREAD_COLOR)
        assert image.shape[:2] == (48, 64)

        calibrated = client.post(
            f"/sessions/{session_id}/calibration",
            json={
                "points": [
                    {"x": 5, "y": 5},
                    {"x": 58, "y": 5},
                    {"x": 58, "y": 42},
                    {"x": 5, "y": 42},
                ],
                "frame_width": 64,
                "frame_height": 48,
            },
        )
        assert calibrated.status_code == 200
        payload = calibrated.json()
        assert payload["calibration_complete"] is True
        assert payload["status"] == "ready"


def test_cache_is_reused_only_for_the_same_local_model(tmp_path: Path) -> None:
    cache = tmp_path / "detections.json"
    cache.write_text(json.dumps({"model_id": "local-rfdetr-sha256:abc:confidence:0.5"}))
    assert worker_module._cache_matches_detector(cache, "local-rfdetr-sha256:abc:confidence:0.5")
    assert not worker_module._cache_matches_detector(cache, "local-rfdetr-sha256:def:confidence:0.5")
    assert not worker_module._cache_matches_detector(cache, "ws/cloud-model")
    assert not worker_module._cache_matches_detector(cache, None)
    video = tmp_path / "video.mp4"
    video.write_bytes(b"original video")
    cache.write_text(json.dumps({"model_id": "local-rfdetr-sha256:abc:confidence:0.5", "video_sha256": worker_module._video_hash(video)}))
    assert worker_module._cache_matches_detector(cache, "local-rfdetr-sha256:abc:confidence:0.5", video)
    video.write_bytes(b"different video")
    assert not worker_module._cache_matches_detector(cache, "local-rfdetr-sha256:abc:confidence:0.5", video)
    cache.write_text("not json")
    assert not worker_module._cache_matches_detector(cache, "local-rfdetr-sha256:abc:confidence:0.5")


@pytest.mark.parametrize("render_fails", [False, True])
def test_results_available_during_rendering(
    tmp_path: Path, monkeypatch: pytest.MonkeyPatch, render_fails: bool
) -> None:
    store = SessionStore(tmp_path / "sessions")
    worker = AnalysisWorker(store)
    monkeypatch.setattr(app_module, "store", store)
    monkeypatch.setattr(app_module, "worker", worker)

    class DummySettings:
        local_detector_python = "python"
        local_detector_weights = "weights"
        local_detector_device = "cpu"
        roboflow_api_url = "https://serverless.roboflow.com"
        roboflow_api_key = "test-key"
        roboflow_model_id = "ws/model"
        detector_confidence = 0.50
        pose_model_path = "models/pose/pose_landmarker_full.task"

    monkeypatch.setattr(worker_module, "AppSettings", DummySettings)
    monkeypatch.setattr(worker_module, "LocalDetector", lambda *_args: object())

    class DummyPose:
        def close(self) -> None:
            pass

    monkeypatch.setattr(worker_module, "MediaPipePoseEstimator", lambda *_args: DummyPose())
    monkeypatch.setattr(worker_module.WallHomography, "from_json", lambda *_args: object())

    rendering = threading.Event()
    release = threading.Event()

    def fake_analysis(*args, **kwargs):
        output_json, output_video = args[7], args[8]
        Path(output_json).write_text(
            json.dumps({"summary": {"total_strokes": 1}, "shots": [], "debug": {}}),
            encoding="utf-8",
        )
        kwargs["progress_callback"]("events", 1, 1, "Metrics ready")
        rendering.set()
        assert release.wait(5), "rendering gate timed out"
        if render_fails:
            raise RuntimeError("Encoder failed")
        Path(output_video).write_bytes(b"rendered")

    monkeypatch.setattr(worker_module, "analyze_video", fake_analysis)
    session = store.create(SessionCreate())
    paths = store.paths(session.session_id)
    (paths["input"] / "video.mp4").write_bytes(b"input")
    paths["calibration"].write_text("{}", encoding="utf-8")
    store.update(
        session.session_id,
        video_uploaded=True,
        calibration_complete=True,
        status=SessionStatus.READY,
    )

    try:
        with TestClient(app_module.app) as client:
            started = client.post(
                f"/sessions/{session.session_id}/analyze",
                json={"render_video": True},
            )
            assert started.status_code == 202
            assert rendering.wait(5)
            early = client.get(f"/sessions/{session.session_id}/result")
            assert early.status_code == 200
            assert early.json()["summary"]["total_strokes"] == 1
            assert client.get(f"/sessions/{session.session_id}/video").status_code == 409
            assert store.get(session.session_id).progress.stage == "results_ready"
            release.set()
            deadline = time.monotonic() + 5
            expected = SessionStatus.FAILED if render_fails else SessionStatus.COMPLETED
            while time.monotonic() < deadline and store.get(session.session_id).status != expected:
                time.sleep(0.01)
            assert store.get(session.session_id).status == expected
            assert client.get(f"/sessions/{session.session_id}/result").status_code == 200
            assert client.get(f"/sessions/{session.session_id}/video").status_code == (409 if render_fails else 200)
    finally:
        release.set()
        worker.shutdown()


def test_rejects_invalid_session_and_crossed_calibration(
    tmp_path: Path, monkeypatch: pytest.MonkeyPatch
) -> None:
    store = SessionStore(tmp_path / "sessions")
    worker = AnalysisWorker(store)
    monkeypatch.setattr(app_module, "store", store)
    monkeypatch.setattr(app_module, "worker", worker)
    source = tmp_path / "sample.avi"
    _sample_video(source)

    with TestClient(app_module.app) as client:
        assert client.get("/sessions/not-a-uuid").status_code == 404
        session_id = client.post("/sessions", json={}).json()["session_id"]
        with source.open("rb") as video:
            assert (
                client.post(
                    f"/sessions/{session_id}/upload",
                    files={"video": ("sample.avi", video, "video/x-msvideo")},
                ).status_code
                == 200
            )
        response = client.post(
            f"/sessions/{session_id}/calibration",
            json={
                "points": [
                    {"x": 5, "y": 5},
                    {"x": 58, "y": 42},
                    {"x": 58, "y": 5},
                    {"x": 5, "y": 42},
                ],
                "frame_width": 64,
                "frame_height": 48,
            },
        )
        assert response.status_code == 422
        assert "convex" in response.json()["detail"]


def test_job_progress_backward_compatible_defaults() -> None:
    legacy = JobProgress(
        session_id="s1",
        status=SessionStatus.RUNNING,
        stage="analysis",
        progress=12.5,
        message="Scanning",
    )
    assert legacy.revision is None
    assert legacy.live_summary is None
    assert legacy.live_events is None

    legacy_json = json.dumps(
        {
            "session_id": "s1",
            "status": "running",
            "stage": "analysis",
            "progress": 12.5,
            "message": "Scanning",
        }
    )
    parsed = JobProgress.model_validate_json(legacy_json)
    assert parsed.revision is None
    assert parsed.live_summary is None
    assert parsed.live_events is None

    summary = LiveSummary(
        analyzed_frames=10,
        total_strokes=2,
        paired_wall_impacts=1,
        forehands=1,
        backhands=1,
        peak_ball_speed_kmh=84.2,
    )
    event = LiveShotEvent(action="added", contact_frame=5, shot={"stroke_id": 1})
    assert summary.total_strokes == 2
    assert event.action == "added"


def test_sse_streams_live_summary_and_events_and_cleans_up_subscribers(
    tmp_path: Path, monkeypatch: pytest.MonkeyPatch
) -> None:
    store = SessionStore(tmp_path / "sessions")
    worker = AnalysisWorker(store)
    monkeypatch.setattr(app_module, "store", store)
    monkeypatch.setattr(app_module, "worker", worker)

    class DummySettings:
        local_detector_python = "python"
        local_detector_weights = "weights"
        local_detector_device = "cpu"
        roboflow_api_url = "https://serverless.roboflow.com"
        roboflow_api_key = "test-key"
        roboflow_model_id = "ws/model"
        detector_confidence = 0.50
        pose_model_path = "models/pose/pose_landmarker_full.task"

    monkeypatch.setattr(worker_module, "AppSettings", DummySettings)
    monkeypatch.setattr(worker_module, "LocalDetector", lambda *_args: object())

    class DummyPose:
        def close(self) -> None:
            pass

    monkeypatch.setattr(worker_module, "MediaPipePoseEstimator", lambda *_args: DummyPose())
    monkeypatch.setattr(worker_module.WallHomography, "from_json", lambda *_args: object())

    mid_analysis = threading.Event()
    release = threading.Event()

    def fake_analysis(*args, **kwargs):
        output_json, output_video = args[7], args[8]
        kwargs["progress_callback"]("analysis", 1, 20, "Detecting frame 1")
        kwargs["event_callback"](
            {
                "revision": 1,
                "analyzed_frames": 5,
                "live_summary": {
                    "analyzed_frames": 5,
                    "total_strokes": 1,
                    "paired_wall_impacts": 0,
                    "forehands": 1,
                    "backhands": 0,
                    "peak_ball_speed_kmh": None,
                },
                "live_events": [
                    {
                        "action": "added",
                        "contact_frame": 3,
                        "shot": {"stroke_id": 1, "contact_frame": 3, "stroke_type": "forehand"},
                    }
                ],
                "changed": True,
            }
        )
        mid_analysis.set()
        assert release.wait(5), "mid-analysis gate timed out"
        kwargs["event_callback"](
            {
                "revision": 2,
                "analyzed_frames": 10,
                "live_summary": {
                    "analyzed_frames": 10,
                    "total_strokes": 1,
                    "paired_wall_impacts": 1,
                    "forehands": 1,
                    "backhands": 0,
                    "peak_ball_speed_kmh": 82.5,
                },
                "live_events": [
                    {
                        "action": "updated",
                        "contact_frame": 3,
                        "shot": {
                            "stroke_id": 1,
                            "contact_frame": 3,
                            "stroke_type": "forehand",
                            "ball_speed_kmh": 82.5,
                        },
                    }
                ],
                "changed": True,
            }
        )
        Path(output_json).write_text(
            json.dumps({"summary": {"total_strokes": 1}, "shots": [], "debug": {}}),
            encoding="utf-8",
        )
        kwargs["progress_callback"]("events", 1, 1, "Metrics ready")
        Path(output_video).write_bytes(b"rendered")

    monkeypatch.setattr(worker_module, "analyze_video", fake_analysis)
    session = store.create(SessionCreate())
    paths = store.paths(session.session_id)
    (paths["input"] / "video.mp4").write_bytes(b"input")
    paths["calibration"].write_text("{}", encoding="utf-8")
    store.update(
        session.session_id,
        video_uploaded=True,
        calibration_complete=True,
        status=SessionStatus.READY,
    )

    sub1 = worker.subscribe(session.session_id)
    sub2 = worker.subscribe(session.session_id)

    def drain(q):
        items = []
        while not q.empty():
            items.append(q.get_nowait())
        return items

    try:
        with TestClient(app_module.app) as client:
            started = client.post(
                f"/sessions/{session.session_id}/analyze",
                json={"render_video": True},
            )
            assert started.status_code == 202
            assert mid_analysis.wait(5)

            items1 = drain(sub1)
            items2 = drain(sub2)
            added1 = [u for u in items1 if u.live_events]
            added2 = [u for u in items2 if u.live_events]
            assert len(added1) == 1
            assert len(added2) == 1
            assert added1[0].revision == 1
            assert added1[0].live_summary is not None
            assert added1[0].live_summary.total_strokes == 1
            assert added1[0].live_events[0].action == "added"
            assert added2[0].live_events[0].contact_frame == 3

            persisted = store.get(session.session_id).progress
            assert persisted is not None
            assert persisted.revision == 1
            assert persisted.live_summary is not None
            assert persisted.live_summary.total_strokes == 1
            assert persisted.live_events is None

            sse_payloads: list[dict] = []

            def release_soon() -> None:
                time.sleep(0.1)
                release.set()

            releaser = threading.Thread(target=release_soon, daemon=True)
            releaser.start()
            with client.stream("GET", f"/sessions/{session.session_id}/events") as resp:
                assert resp.status_code == 200
                for line in resp.iter_lines():
                    if line.startswith("data: "):
                        sse_payloads.append(json.loads(line[6:]))

            releaser.join(timeout=5)
            assert sse_payloads[0]["revision"] == 1
            assert sse_payloads[0]["live_summary"]["total_strokes"] == 1
            assert sse_payloads[0]["live_events"] is None
            updated_frames = [
                p for p in sse_payloads if p.get("live_events") and p["live_events"][0]["action"] == "updated"
            ]
            assert len(updated_frames) == 1
            assert updated_frames[0]["revision"] == 2
            assert updated_frames[0]["live_summary"]["peak_ball_speed_kmh"] == 82.5
            assert sse_payloads[-1]["status"] == "completed"
            assert sse_payloads[-1]["live_summary"]["paired_wall_impacts"] == 1

        worker.unsubscribe(session.session_id, sub1)
        worker.unsubscribe(session.session_id, sub2)
        assert not worker._subscribers.get(session.session_id)
    finally:
        release.set()
        worker.shutdown()


def test_wizard_html_and_js_expose_live_shot_status_line() -> None:
    with TestClient(app_module.app) as client:
        html_resp = client.get("/")
        assert html_resp.status_code == 200
        html = html_resp.text
        progress_wrap_idx = html.find('id="progress-wrap"')
        assert progress_wrap_idx != -1
        progress_wrap_end = html.find("</div>", html.find("</progress>", progress_wrap_idx))
        assert progress_wrap_end != -1
        status_idx = html.find('id="live-shot-status"', progress_wrap_idx, progress_wrap_end)
        assert status_idx != -1
        assert "/canvas_player.js?v=20261120" in html
        assert "/app_wizard.js?v=" in html
        assert 'id="result-overlay-canvas"' in html
        assert 'id="result-dashboard-canvas"' in html

        js_resp = client.get("/app_wizard.js")
        assert js_resp.status_code == 200
        js = js_resp.text
        assert "formatLiveShotStatus" in js
        assert "טרם זוהו חבטות" in js
        assert "זוהתה עד כה חבטה אחת" in js
        assert "זוהו עד כה " in js


def _sample_moov_at_end_mp4(path: Path, width: int = 64, height: int = 48, frames: int = 6) -> None:
    import av

    container = av.open(str(path), mode="w")
    stream = container.add_stream("libx264", rate=10)
    stream.width = width
    stream.height = height
    stream.pix_fmt = "yuv420p"
    frame_data = np.zeros((height, width, 3), dtype=np.uint8)
    for _ in range(frames):
        frame = av.VideoFrame.from_ndarray(frame_data, format="bgr24")
        for packet in stream.encode(frame):
            container.mux(packet)
    for packet in stream.encode():
        container.mux(packet)
    container.close()


def test_chunked_upload_sequential_and_calibration_before_complete(
    tmp_path: Path, monkeypatch: pytest.MonkeyPatch
) -> None:
    store = SessionStore(tmp_path / "sessions")
    worker = AnalysisWorker(store)
    monkeypatch.setattr(app_module, "store", store)
    monkeypatch.setattr(app_module, "worker", worker)
    source = tmp_path / "sample.avi"
    _sample_video(source)
    raw = source.read_bytes()
    split = len(raw) // 2
    chunk0, chunk1 = raw[:split], raw[split:]

    with TestClient(app_module.app) as client:
        session_id = client.post("/sessions", json={}).json()["session_id"]

        r0 = client.put(
            f"/sessions/{session_id}/upload-chunk",
            content=chunk0,
            headers={
                "X-Upload-Offset": "0",
                "X-Upload-Total-Size": str(len(raw)),
                "X-Upload-Filename": "sample.avi",
            },
        )
        assert r0.status_code == 200
        d0 = r0.json()
        assert d0["video_uploaded"] is True
        assert d0["upload_complete"] is False
        assert d0["uploaded_bytes"] == len(chunk0)
        assert d0["upload_total_bytes"] == len(raw)

        cal = client.post(
            f"/sessions/{session_id}/calibration",
            json={
                "points": [
                    {"x": 5, "y": 5},
                    {"x": 58, "y": 5},
                    {"x": 58, "y": 42},
                    {"x": 5, "y": 42},
                ],
                "frame_width": 64,
                "frame_height": 48,
            },
        )
        assert cal.status_code == 200
        assert cal.json()["calibration_complete"] is True
        assert cal.json()["upload_complete"] is False
        assert cal.json()["status"] == "ready"

        r1 = client.put(
            f"/sessions/{session_id}/upload-chunk",
            content=chunk1,
            headers={
                "X-Upload-Offset": str(len(chunk0)),
                "X-Upload-Total-Size": str(len(raw)),
                "X-Upload-Filename": "sample.avi",
            },
        )
        assert r1.status_code == 200
        d1 = r1.json()
        assert d1["upload_complete"] is True
        assert d1["uploaded_bytes"] == len(raw)
        assert d1["video_size_bytes"] == len(raw)
        assert d1["status"] == "ready"
        assert store.video_path(session_id).read_bytes() == raw


def test_chunked_upload_validation_errors(
    tmp_path: Path, monkeypatch: pytest.MonkeyPatch
) -> None:
    store = SessionStore(tmp_path / "sessions")
    worker = AnalysisWorker(store)
    monkeypatch.setattr(app_module, "store", store)
    monkeypatch.setattr(app_module, "worker", worker)
    monkeypatch.setattr(app_module, "MAX_UPLOAD_BYTES", 100)
    monkeypatch.setattr(app_module, "MAX_CHUNK_BYTES", 32)

    with TestClient(app_module.app) as client:
        session_id = client.post("/sessions", json={}).json()["session_id"]

        bad_ext = client.put(
            f"/sessions/{session_id}/upload-chunk",
            content=b"abc",
            headers={
                "X-Upload-Offset": "0",
                "X-Upload-Total-Size": "10",
                "X-Upload-Filename": "bad.txt",
            },
        )
        assert bad_ext.status_code == 415

        too_large_total = client.put(
            f"/sessions/{session_id}/upload-chunk",
            content=b"abc",
            headers={
                "X-Upload-Offset": "0",
                "X-Upload-Total-Size": "200",
                "X-Upload-Filename": "ok.mp4",
            },
        )
        assert too_large_total.status_code == 413

        too_large_chunk = client.put(
            f"/sessions/{session_id}/upload-chunk",
            content=b"x" * 33,
            headers={
                "X-Upload-Offset": "0",
                "X-Upload-Total-Size": "60",
                "X-Upload-Filename": "ok.mp4",
            },
        )
        assert too_large_chunk.status_code == 413

        wrong_offset = client.put(
            f"/sessions/{session_id}/upload-chunk",
            content=b"abc",
            headers={
                "X-Upload-Offset": "5",
                "X-Upload-Total-Size": "20",
                "X-Upload-Filename": "ok.mp4",
            },
        )
        assert wrong_offset.status_code == 409

        ok_full = client.put(
            f"/sessions/{session_id}/upload-chunk",
            content=b"x" * 10,
            headers={
                "X-Upload-Offset": "0",
                "X-Upload-Total-Size": "10",
                "X-Upload-Filename": "ok.mp4",
            },
        )
        assert ok_full.status_code == 200
        assert ok_full.json()["upload_complete"] is True

        already_complete = client.put(
            f"/sessions/{session_id}/upload-chunk",
            content=b"y" * 5,
            headers={
                "X-Upload-Offset": "0",
                "X-Upload-Total-Size": "10",
                "X-Upload-Filename": "ok.mp4",
            },
        )
        assert already_complete.status_code == 409


def test_delete_upload_aborts_and_resets_partial_upload(
    tmp_path: Path, monkeypatch: pytest.MonkeyPatch
) -> None:
    store = SessionStore(tmp_path / "sessions")
    worker = AnalysisWorker(store)
    monkeypatch.setattr(app_module, "store", store)
    monkeypatch.setattr(app_module, "worker", worker)

    with TestClient(app_module.app) as client:
        session_id = client.post("/sessions", json={}).json()["session_id"]

        r0 = client.put(
            f"/sessions/{session_id}/upload-chunk",
            content=b"partial-bytes",
            headers={
                "X-Upload-Offset": "0",
                "X-Upload-Total-Size": "100",
                "X-Upload-Filename": "match.mp4",
            },
        )
        assert r0.status_code == 200
        assert store.video_path(session_id) is not None

        deleted = client.delete(f"/sessions/{session_id}/upload")
        assert deleted.status_code == 200
        payload = deleted.json()
        assert payload["video_uploaded"] is False
        assert payload["upload_complete"] is False
        assert payload["uploaded_bytes"] == 0
        assert payload["upload_total_bytes"] is None
        assert payload["video_size_bytes"] is None
        assert store.video_path(session_id) is None
        assert store.get_upload_state(session_id).snapshot().aborted is True


def test_calibration_allows_unreadable_partial_moov_at_end_upload(
    tmp_path: Path, monkeypatch: pytest.MonkeyPatch
) -> None:
    store = SessionStore(tmp_path / "sessions")
    worker = AnalysisWorker(store)
    monkeypatch.setattr(app_module, "store", store)
    monkeypatch.setattr(app_module, "worker", worker)

    source = tmp_path / "moov_end.mp4"
    _sample_moov_at_end_mp4(source, width=64, height=48, frames=6)
    raw = source.read_bytes()
    chunk0 = raw[:512]

    with TestClient(app_module.app) as client:
        session_id = client.post("/sessions", json={}).json()["session_id"]
        r0 = client.put(
            f"/sessions/{session_id}/upload-chunk",
            content=chunk0,
            headers={
                "X-Upload-Offset": "0",
                "X-Upload-Total-Size": str(len(raw)),
                "X-Upload-Filename": "moov_end.mp4",
            },
        )
        assert r0.status_code == 200
        assert r0.json()["upload_complete"] is False

        cal = client.post(
            f"/sessions/{session_id}/calibration",
            json={
                "points": [
                    {"x": 5, "y": 5},
                    {"x": 58, "y": 5},
                    {"x": 58, "y": 42},
                    {"x": 5, "y": 42},
                ],
                "frame_width": 64,
                "frame_height": 48,
            },
        )
        assert cal.status_code == 200
        assert cal.json()["calibration_complete"] is True




def _install_stub_models(monkeypatch: pytest.MonkeyPatch) -> None:
    from tennis_ai_coach.detection import FrameDetections

    class _StubDetector:
        def predict(self, frame: np.ndarray, frame_index: int) -> FrameDetections:
            return FrameDetections(
                frame_index=frame_index,
                frame_width=int(frame.shape[1]),
                frame_height=int(frame.shape[0]),
                detections=(),
            )

        def close(self) -> None:
            pass

    class _StubPose:
        def predict(self, frame_bgr: np.ndarray, frame_index: int, fps: float):
            return None

        def close(self) -> None:
            pass

    monkeypatch.setattr(worker_module, "LocalDetector", lambda *_args: _StubDetector())
    monkeypatch.setattr(worker_module, "MediaPipePoseEstimator", lambda *_args: _StubPose())


def _calibration_payload(width: int, height: int) -> dict[str, object]:
    return {
        "points": [
            {"x": 5, "y": 5},
            {"x": width - 5, "y": 5},
            {"x": width - 5, "y": height - 5},
            {"x": 5, "y": height - 5},
        ],
        "frame_width": width,
        "frame_height": height,
    }


def _poll_session_terminal(
    client: TestClient,
    session_id: str,
    timeout_s: float = 10.0,
    client_lock: threading.Lock | None = None,
) -> dict:
    deadline = time.monotonic() + timeout_s
    last_data: dict | None = None
    while time.monotonic() < deadline:
        if client_lock is not None:
            with client_lock:
                resp = client.get(f"/sessions/{session_id}")
        else:
            resp = client.get(f"/sessions/{session_id}")
        assert resp.status_code == 200
        data = resp.json()
        last_data = data
        if (
            data["status"] in {"failed", "cancelled"}
            or (data["status"] == "completed" and data["analyzed_frames"] is not None)
        ):
            return data
        time.sleep(0.02)
    raise AssertionError(
        f"Session {session_id} did not reach terminal state within {timeout_s}s; last={last_data}"
    )


def test_analysis_starts_after_first_chunk_and_completes_as_chunks_arrive(
    tmp_path: Path, monkeypatch: pytest.MonkeyPatch
) -> None:
    from tennis_ai_coach.video import VideoWriter

    store = SessionStore(tmp_path / "sessions")
    worker = AnalysisWorker(store)
    monkeypatch.setattr(app_module, "store", store)
    monkeypatch.setattr(app_module, "worker", worker)
    _install_stub_models(monkeypatch)

    source = tmp_path / "faststart.mp4"
    writer = VideoWriter(source, fps=10.0, width=64, height=48)
    try:
        for i in range(12):
            frame = np.full((48, 64, 3), (i * 15) % 255, dtype=np.uint8)
            writer.write(frame)
    finally:
        writer.close()

    raw = source.read_bytes()
    split = len(raw) // 2
    chunk0, chunk1 = raw[:split], raw[split:]
    bg_results: list[tuple[int, bool]] = []

    try:
        with TestClient(app_module.app) as client:
            session_id = client.post("/sessions", json={}).json()["session_id"]
            r0 = client.put(
                f"/sessions/{session_id}/upload-chunk",
                content=chunk0,
                headers={
                    "X-Upload-Offset": "0",
                    "X-Upload-Total-Size": str(len(raw)),
                    "X-Upload-Filename": "faststart.mp4",
                },
            )
            assert r0.status_code == 200
            assert r0.json()["upload_complete"] is False

            cal = client.post(
                f"/sessions/{session_id}/calibration",
                json=_calibration_payload(64, 48),
            )
            assert cal.status_code == 200

            started = client.post(
                f"/sessions/{session_id}/analyze",
                json={"render_video": False},
            )
            assert started.status_code == 202

            client_lock = threading.Lock()

            def _feed_rest() -> None:
                time.sleep(0.1)
                with client_lock:
                    r1 = client.put(
                        f"/sessions/{session_id}/upload-chunk",
                        content=chunk1,
                        headers={
                            "X-Upload-Offset": str(len(chunk0)),
                            "X-Upload-Total-Size": str(len(raw)),
                            "X-Upload-Filename": "faststart.mp4",
                        },
                    )
                bg_results.append((r1.status_code, r1.json()["upload_complete"]))

            feeder = threading.Thread(target=_feed_rest, daemon=True)
            feeder.start()
            final_data = _poll_session_terminal(client, session_id, client_lock=client_lock)
            feeder.join(timeout=5)
            assert bg_results == [(200, True)]
            assert final_data["status"] == "completed", final_data
            assert final_data["analyzed_frames"] == 12
    finally:
        worker.shutdown()


def test_delete_upload_mid_analysis_fails_job_cleanly(
    tmp_path: Path, monkeypatch: pytest.MonkeyPatch
) -> None:
    store = SessionStore(tmp_path / "sessions")
    worker = AnalysisWorker(store)
    monkeypatch.setattr(app_module, "store", store)
    monkeypatch.setattr(app_module, "worker", worker)
    _install_stub_models(monkeypatch)

    source = tmp_path / "moov_end.mp4"
    _sample_moov_at_end_mp4(source, width=64, height=48, frames=12)
    raw = source.read_bytes()
    chunk0 = raw[:512]

    try:
        with TestClient(app_module.app) as client:
            session_id = client.post("/sessions", json={}).json()["session_id"]
            r0 = client.put(
                f"/sessions/{session_id}/upload-chunk",
                content=chunk0,
                headers={
                    "X-Upload-Offset": "0",
                    "X-Upload-Total-Size": str(len(raw)),
                    "X-Upload-Filename": "moov_end.mp4",
                },
            )
            assert r0.status_code == 200

            cal = client.post(
                f"/sessions/{session_id}/calibration",
                json=_calibration_payload(64, 48),
            )
            assert cal.status_code == 200

            started = client.post(
                f"/sessions/{session_id}/analyze",
                json={"render_video": False},
            )
            assert started.status_code == 202

            time.sleep(0.1)
            deleted = client.delete(f"/sessions/{session_id}/upload")
            assert deleted.status_code == 200

            final_data = _poll_session_terminal(client, session_id)
            assert final_data["status"] == "failed", final_data
            assert final_data["progress"]["error"]["code"] == "UploadAbortedError"
    finally:
        worker.shutdown()


def test_calibration_dimension_mismatch_after_moov_arrives_fails_job(
    tmp_path: Path, monkeypatch: pytest.MonkeyPatch
) -> None:
    store = SessionStore(tmp_path / "sessions")
    worker = AnalysisWorker(store)
    monkeypatch.setattr(app_module, "store", store)
    monkeypatch.setattr(app_module, "worker", worker)
    _install_stub_models(monkeypatch)

    source = tmp_path / "moov_end.mp4"
    _sample_moov_at_end_mp4(source, width=64, height=48, frames=6)
    raw = source.read_bytes()
    chunk0, chunk1 = raw[:512], raw[512:]

    try:
        with TestClient(app_module.app) as client:
            session_id = client.post("/sessions", json={}).json()["session_id"]
            r0 = client.put(
                f"/sessions/{session_id}/upload-chunk",
                content=chunk0,
                headers={
                    "X-Upload-Offset": "0",
                    "X-Upload-Total-Size": str(len(raw)),
                    "X-Upload-Filename": "moov_end.mp4",
                },
            )
            assert r0.status_code == 200

            cal = client.post(
                f"/sessions/{session_id}/calibration",
                json=_calibration_payload(320, 240),
            )
            assert cal.status_code == 200

            started = client.post(
                f"/sessions/{session_id}/analyze",
                json={"render_video": False},
            )
            assert started.status_code == 202

            r1 = client.put(
                f"/sessions/{session_id}/upload-chunk",
                content=chunk1,
                headers={
                    "X-Upload-Offset": str(len(chunk0)),
                    "X-Upload-Total-Size": str(len(raw)),
                    "X-Upload-Filename": "moov_end.mp4",
                },
            )
            assert r1.status_code == 200

            final_data = _poll_session_terminal(client, session_id)
            assert final_data["status"] == "failed", final_data
            assert final_data["progress"]["status"] == "failed", final_data
            assert final_data["progress"]["error"]["code"] == "ValueError"
    finally:
        worker.shutdown()


def test_mark_ready_if_possible_preserves_active_and_terminal_statuses(tmp_path: Path) -> None:
    from tennis_ai_coach.api.schemas import SessionCreate, SessionStatus

    store = SessionStore(tmp_path / "sessions")
    created = store.create(SessionCreate())
    sid = created.session_id

    # Missing video/calibration stays CREATED.
    assert store.mark_ready_if_possible(sid).status == SessionStatus.CREATED

    # CREATED -> READY when both video and calibration are complete.
    store.update(sid, video_uploaded=True, calibration_complete=True)
    assert store.mark_ready_if_possible(sid).status == SessionStatus.READY

    # Active and terminal statuses must never be overwritten back to READY.
    for status in (
        SessionStatus.QUEUED,
        SessionStatus.RUNNING,
        SessionStatus.COMPLETED,
        SessionStatus.FAILED,
        SessionStatus.CANCELLED,
    ):
        store.update(sid, status=status)
        assert store.mark_ready_if_possible(sid).status == status


def test_overlay_source_video_and_on_demand_render_endpoints(
    tmp_path: Path, monkeypatch: pytest.MonkeyPatch
) -> None:
    from tennis_ai_coach.detection import Detection, FrameDetections
    from tennis_ai_coach.pose import Landmark, PoseFrame

    store = SessionStore(tmp_path / "sessions")
    worker = AnalysisWorker(store)
    monkeypatch.setattr(app_module, "store", store)
    monkeypatch.setattr(app_module, "worker", worker)

    class FakeDetector:
        model_id = "fake/model"

        def __init__(self, *_args, **_kwargs) -> None:
            pass

        def predict(self, _frame: np.ndarray, frame_index: int) -> FrameDetections:
            return FrameDetections(
                frame_index=frame_index,
                frame_width=320,
                frame_height=240,
                detections=(Detection("tennis_ball", 0.9, 160.0, 120.0, 12.0, 12.0),),
            )

        def close(self) -> None:
            pass

    class FakePose:
        def __init__(self, *_args, **_kwargs) -> None:
            pass

        def predict(self, _frame: np.ndarray, *, frame_index: int, fps: float) -> PoseFrame:
            return PoseFrame(
                frame_index=frame_index,
                timestamp_ms=round(1000.0 * frame_index / fps),
                frame_width=320,
                frame_height=240,
                landmarks={"left_shoulder": Landmark(0.4, 0.5, 0.0, 0.95, 0.95)},
            )

        def close(self) -> None:
            pass

    monkeypatch.setattr(worker_module, "LocalDetector", FakeDetector)
    monkeypatch.setattr(worker_module, "MediaPipePoseEstimator", FakePose)

    source = tmp_path / "sample.mp4"
    _sample_moov_at_end_mp4(source, width=320, height=240, frames=6)

    try:
        with TestClient(app_module.app) as client:
            sid = client.post("/sessions", json={"handedness": "right", "wall_distance_m": 3.0}).json()["session_id"]
            assert client.get(f"/sessions/{sid}/overlay").status_code == 409
            assert client.get(f"/sessions/{sid}/source-video").status_code == 409

            with source.open("rb") as fh:
                up = client.post(f"/sessions/{sid}/upload", files={"video": ("sample.mp4", fh, "video/mp4")})
            assert up.status_code == 200

            cal = client.post(
                f"/sessions/{sid}/calibration",
                json={
                    "points": [
                        {"x": 32, "y": 24},
                        {"x": 288, "y": 24},
                        {"x": 288, "y": 200},
                        {"x": 32, "y": 200},
                    ],
                    "frame_width": 320,
                    "frame_height": 240,
                },
            )
            assert cal.status_code == 200

            src_resp = client.get(f"/sessions/{sid}/source-video")
            assert src_resp.status_code == 200
            assert src_resp.headers.get("accept-ranges") == "bytes"

            start = client.post(f"/sessions/{sid}/analyze", json={"render_video": False})
            assert start.status_code == 202

            deadline = time.monotonic() + 15.0
            session_data = {}
            while time.monotonic() < deadline:
                session_data = client.get(f"/sessions/{sid}").json()
                if session_data["status"] == "completed":
                    break
                time.sleep(0.05)
            assert session_data["status"] == "completed"
            assert session_data["overlay_url"] == f"/sessions/{sid}/overlay"
            assert session_data["source_video_url"] == f"/sessions/{sid}/source-video"
            assert session_data["video_url"] is None

            ov_resp = client.get(f"/sessions/{sid}/overlay")
            assert ov_resp.status_code == 200
            ov = ov_resp.json()
            assert len(ov["wall_inverse_matrix"]) == 3
            assert ov["total_frames"] == 6

            assert client.get(f"/sessions/{sid}/video").status_code == 409

            render_resp = client.post(f"/sessions/{sid}/render")
            assert render_resp.status_code == 202

            deadline = time.monotonic() + 15.0
            while time.monotonic() < deadline:
                session_data = client.get(f"/sessions/{sid}").json()
                if session_data.get("video_url") is not None and not worker.is_active(sid):
                    break
                time.sleep(0.05)
            assert session_data["video_url"] == f"/sessions/{sid}/video"
            assert client.get(f"/sessions/{sid}/video").status_code == 200
    finally:
        worker.shutdown()


def test_health_endpoint_returns_runtime_status() -> None:
    with TestClient(app_module.app) as client:
        resp = client.get("/health")
        assert resp.status_code == 200
        body = resp.json()
        assert body["status"] == "ok"
        assert "detector_mode" in body
        assert "pose_model_present" in body
        assert "demo_available" in body


def test_worker_create_detector_supports_local_and_cloud_modes(
    tmp_path: Path, monkeypatch: pytest.MonkeyPatch
) -> None:
    store = SessionStore(tmp_path / "sessions")
    worker = AnalysisWorker(store)
    try:
        cloud_calls: list[tuple[str, str, str, float]] = []

        class DummyCloud:
            def __init__(self, api_url: str, api_key: str, model_id: str, confidence: float) -> None:
                cloud_calls.append((api_url, api_key, model_id, confidence))

        monkeypatch.setattr(worker_module, "RoboflowCloudDetector", DummyCloud)

        class CloudSettings:
            detector_mode = "cloud"
            roboflow_api_url = "https://serverless.roboflow.com"
            roboflow_api_key = "rf_test_key"
            roboflow_model_id = "ws/model"
            detector_confidence = 0.5

        det = worker._create_detector(CloudSettings())
        assert isinstance(det, DummyCloud)
        assert cloud_calls == [("https://serverless.roboflow.com", "rf_test_key", "ws/model", 0.5)]

        class MissingCloudKeySettings:
            detector_mode = "cloud"
            roboflow_api_url = "https://serverless.roboflow.com"
            roboflow_api_key = ""
            roboflow_model_id = "ws/model"
            detector_confidence = 0.5

        with pytest.raises(RuntimeError, match="ROBOFLOW_API_KEY"):
            worker._create_detector(MissingCloudKeySettings())
    finally:
        worker.shutdown()


def test_demo_session_endpoint_clones_completed_session_and_assets(
    tmp_path: Path, monkeypatch: pytest.MonkeyPatch
) -> None:
    store = SessionStore(tmp_path / "sessions")
    monkeypatch.setattr(app_module, "store", store)
    with TestClient(app_module.app) as client:
        resp = client.post("/demo/session")
        assert resp.status_code == 201
        session = resp.json()
        sid = session["session_id"]
        assert session["status"] == "completed"
        assert session["calibration_complete"] is True
        assert session["upload_complete"] is True
        assert session["result_url"] == f"/sessions/{sid}/result"
        assert session["overlay_url"] == f"/sessions/{sid}/overlay"
        assert session["source_video_url"] == f"/sessions/{sid}/source-video"
        assert client.get(session["result_url"]).status_code == 200
        assert client.get(session["overlay_url"]).status_code == 200
        assert client.get(session["source_video_url"]).status_code == 200


def test_ensure_local_weights_downloads_when_missing_and_url_set(
    tmp_path: Path, monkeypatch: pytest.MonkeyPatch
) -> None:
    store = SessionStore(tmp_path / "sessions")
    worker = AnalysisWorker(store)
    try:
        target = tmp_path / "models" / "v2" / "weights.pt"

        class DummyResp:
            def __enter__(self):
                return self

            def __exit__(self, *_args):
                return False

            def raise_for_status(self) -> None:
                return None

            def iter_bytes(self, _size: int):
                yield b"fake-weights-bytes"

        seen: list[str] = []

        def fake_stream(_method: str, url: str, **_kwargs):
            seen.append(url)
            return DummyResp()

        monkeypatch.setattr(worker_module.httpx, "stream", fake_stream)
        monkeypatch.delenv("DETECTOR_WEIGHTS_URL", raising=False)
        monkeypatch.setenv("HF_WEIGHTS_REPO_ID", "micmicmi/tennis-ai-coach-rfdetr-v2")
        worker._ensure_local_weights(target)
        assert seen == ["https://huggingface.co/micmicmi/tennis-ai-coach-rfdetr-v2/resolve/main/weights.pt"]
        assert target.read_bytes() == b"fake-weights-bytes"
    finally:
        worker.shutdown()


def test_worker_streams_live_frames_without_disk_persistence(tmp_path: Path) -> None:
    from tennis_ai_coach.api.schemas import LiveFrameBatch, LiveFrameSample

    store = SessionStore(tmp_path / "sessions")
    worker = AnalysisWorker(store)
    session = store.create(SessionCreate(handedness="right", wall_distance_m=3.0))
    subscriber = worker.subscribe(session.session_id)
    try:
        batch = LiveFrameBatch(
            fps=30.0,
            frame_width=640,
            frame_height=480,
            total_frames=20,
            wall_points=[[10.0, 10.0], [200.0, 10.0], [200.0, 120.0], [10.0, 120.0]],
            wall_inverse_matrix=[[1.0, 0.0, 0.0], [0.0, 1.0, 0.0], [0.0, 0.0, 1.0]],
            pose_connections=[[0, 1]],
            frames=[LiveFrameSample(frame_index=0, ball_xy=[120.0, 80.0], pose=[[300.0, 200.0]])],
        )
        worker._publish(
            session.session_id,
            SessionStatus.RUNNING,
            "analysis",
            12.0,
            "Detecting frame 1",
            live_frames=batch,
            persist=False,
        )
        emitted = subscriber.get_nowait()
        assert emitted.live_frames is not None
        assert emitted.live_frames.frames[0].ball_xy == [120.0, 80.0]
        # Ephemeral frame stream must not rewrite session.json progress
        assert store.get(session.session_id).progress is None

        worker._publish(
            session.session_id,
            SessionStatus.RUNNING,
            "analysis",
            20.0,
            "Detecting frame 10",
            live_frames=batch,
            persist=True,
        )
        persisted = store.get(session.session_id).progress
        assert persisted is not None
        assert persisted.progress == 20.0
        assert persisted.live_frames is None
    finally:
        worker.unsubscribe(session.session_id, subscriber)
        worker.shutdown()


def test_wizard_exposes_live_scan_stage_and_canvas_helpers() -> None:
    with TestClient(app_module.app) as client:
        html = client.get("/").text
        assert 'id="live-scan-stage"' in html
        assert 'id="live-scan-video"' in html
        assert 'id="live-scan-overlay"' in html
        assert 'id="live-scan-shots"' in html
        assert 'id="live-kpi-strokes"' in html

        canvas_js = client.get("/canvas_player.js").text
        assert "drawOverlayCanvas" in canvas_js
        assert "syncCanvasBacking" in canvas_js

        wizard_js = client.get("/app_wizard.js").text
        assert "applyLiveFrameBatch" in wizard_js
        assert "applyLiveEvents" in wizard_js
        assert "syncLiveScanPlayback" in wizard_js
        assert "scheduleLiveScanLoop" in wizard_js


