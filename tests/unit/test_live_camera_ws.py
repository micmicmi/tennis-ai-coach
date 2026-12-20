"""Unit tests for Stage 31B Live Camera WebSocket engine (/ws/live-session)."""

from __future__ import annotations

import cv2
import numpy as np
import pytest
from fastapi.testclient import TestClient

from tennis_ai_coach.api.app import app
from tennis_ai_coach.api.live_session import _SHARED_DETECTOR, parse_live_config
from tennis_ai_coach.config import AppSettings
from tennis_ai_coach.detection.models import Detection, FrameDetections
from tennis_ai_coach.pose import Landmark, PoseFrame


def _encode_dummy_jpeg(width: int = 320, height: int = 240) -> bytes:
    img = np.full((height, width, 3), 120, dtype=np.uint8)
    ok, buf = cv2.imencode(".jpg", img)
    assert ok
    return bytes(buf)


def _make_pose(frame_index: int, width: int = 320, height: int = 240) -> PoseFrame:
    def _lm(x: float, y: float) -> Landmark:
        return Landmark(x=x, y=y, z=0.0, visibility=0.95, presence=0.95)

    return PoseFrame(
        frame_index=frame_index,
        timestamp_ms=round(frame_index * 1000.0 / 30.0),
        frame_width=width,
        frame_height=height,
        landmarks={
            "left_shoulder": _lm(0.42, 0.35),
            "right_shoulder": _lm(0.58, 0.35),
            "right_elbow": _lm(0.64, 0.45),
            "right_wrist": _lm(0.68, 0.52),
            "left_hip": _lm(0.45, 0.55),
            "right_hip": _lm(0.55, 0.55),
            "left_knee": _lm(0.44, 0.72),
            "right_knee": _lm(0.56, 0.72),
            "left_ankle": _lm(0.44, 0.90),
            "right_ankle": _lm(0.56, 0.90),
        },
    )


class _StubLiveDetector:
    active_provider = "TensorrtExecutionProvider"

    def __init__(self) -> None:
        self.calls: list[int] = []

    def predict(self, frame_bgr: np.ndarray, frame_index: int) -> FrameDetections:
        self.calls.append(frame_index)
        dets = [Detection("player", 0.94, 160.0, 140.0, 60.0, 140.0)]
        if frame_index == 2:
            dets.append(Detection("tennis_racket", 0.91, 210.0, 130.0, 40.0, 50.0))
            dets.append(Detection("tennis_ball", 0.90, 214.0, 130.0, 12.0, 12.0))
        elif frame_index == 1:
            dets.append(Detection("tennis_racket", 0.88, 200.0, 130.0, 40.0, 50.0))
            dets.append(Detection("tennis_ball", 0.88, 245.0, 122.0, 12.0, 12.0))
        else:
            dets.append(Detection("tennis_ball", 0.87, 130.0 + frame_index * 5.0, 110.0, 12.0, 12.0))
        return FrameDetections(frame_index, frame_bgr.shape[1], frame_bgr.shape[0], tuple(dets))


class _StubLivePose:
    def __init__(self) -> None:
        self.calls: list[int] = []
        self.closed = False

    def predict(self, frame_bgr: np.ndarray, *, frame_index: int, fps: float) -> PoseFrame:
        self.calls.append(frame_index)
        return _make_pose(frame_index, frame_bgr.shape[1], frame_bgr.shape[0])

    def close(self) -> None:
        self.closed = True


def test_parse_live_config_validates_inputs() -> None:
    settings = AppSettings()
    cfg = parse_live_config(
        {
            "handedness": "left",
            "wall_distance_m": 3.5,
            "fps": 30.0,
            "frame_width": 640,
            "frame_height": 480,
            "source_mode": "video",
            "wall_points": [[40, 20], [600, 20], [600, 220], [40, 220]],
        },
        settings,
    )
    assert cfg.handedness == "left"
    assert cfg.wall_distance_m == 3.5
    assert cfg.source_mode == "video"

    with pytest.raises(ValueError, match="source_mode"):
        parse_live_config(
            {
                "frame_width": 640,
                "frame_height": 480,
                "source_mode": "invalid",
                "wall_points": [[40, 20], [600, 20], [600, 220], [40, 220]],
            },
            settings,
        )

    with pytest.raises(ValueError, match="4"):
        parse_live_config(
            {
                "frame_width": 640,
                "frame_height": 480,
                "wall_points": [[40, 20], [600, 20]],
            },
            settings,
        )


def test_live_camera_websocket_stream_and_summary() -> None:
    stub_det = _StubLiveDetector()
    stub_pose = _StubLivePose()
    prev_det_cache = (_SHARED_DETECTOR.detector, _SHARED_DETECTOR.detector_key)
    _SHARED_DETECTOR.detector = None
    _SHARED_DETECTOR.detector_key = None
    app.state.live_detector_factory = lambda _settings: stub_det
    app.state.live_pose_factory = lambda _settings: stub_pose
    try:
        jpeg = _encode_dummy_jpeg(320, 240)
        with TestClient(app) as client:
            health = client.get("/health").json()
            assert "gpu_venv_present" in health
            root_html = client.get("/").text
            assert 'id="live-cam-dashboard-canvas"' in root_html
            assert 'id="live-mode-camera-btn"' in root_html
            assert 'id="live-mode-video-btn"' in root_html
            assert 'id="live-video-file"' in root_html
            assert 'id="live-cam-media-box"' in root_html
            live_js = client.get("/live_camera.js").text
            assert "drawLiveDashboard" in live_js
            assert "validateWallPoints" in live_js
            assert "syncMediaBoxSize" in live_js
            assert "drawDashboardCanvas" in client.get("/canvas_player.js").text
            assert client.get("/live_camera.js").status_code == 200
            with client.websocket_connect("/ws/live-session") as ws:
                # Sending bytes before config must cleanly yield an error JSON
                ws.send_bytes(jpeg)
                err_msg = ws.receive_json()
                assert err_msg["type"] == "error"

                ws.send_json(
                    {
                        "type": "config",
                        "handedness": "right",
                        "wall_distance_m": 3.8,
                        "fps": 30.0,
                        "frame_width": 320,
                        "frame_height": 240,
                        "pose_stride": 3,
                        "wall_points": [[20, 15], [300, 15], [300, 130], [20, 130]],
                    }
                )
                cfg_ack = ws.receive_json()
                assert cfg_ack["type"] == "configured"
                assert cfg_ack["active_provider"] == "TensorrtExecutionProvider"
                assert cfg_ack["pose_stride"] == 3
                assert len(cfg_ack["wall_inverse_matrix"]) == 3

                results = []
                for _ in range(5):
                    ws.send_bytes(jpeg)
                    results.append(ws.receive_json())

                assert [r["frame_index"] for r in results] == [0, 1, 2, 3, 4]
                assert all(r["type"] == "frame_result" for r in results)
                assert all(r["fps"] == 30.0 for r in results)
                assert all("detected_wall_impacts" in r["summary"] for r in results)
                # Pose stride = 3 -> frames 0 and 3 only
                assert stub_pose.calls == [0, 3]
                assert isinstance(results[0]["pose"], list) and len(results[0]["pose"]) == 33

                ws.send_json({"type": "stop"})
                summary = ws.receive_json()
                assert summary["type"] == "session_summary"
                assert "sequence_coaching" in summary["result"]["summary"]

        assert stub_pose.closed is True
    finally:
        app.state.live_detector_factory = None
        app.state.live_pose_factory = None
        _SHARED_DETECTOR.detector, _SHARED_DETECTOR.detector_key = prev_det_cache


class _WallCropSpyDetector:
    """Detector stub that supports threshold override and logs crop calls."""

    active_provider = "TensorrtExecutionProvider"
    supports_threshold_override = True

    def __init__(self) -> None:
        self.full_calls: list[tuple[int, float | None]] = []
        self.crop_calls: list[tuple[int, float | None]] = []

    def predict(
        self,
        frame_bgr: np.ndarray,
        frame_index: int,
        *,
        threshold: float | None = None,
    ) -> FrameDetections:
        h, w = frame_bgr.shape[:2]
        # Square crop (240x240) vs full frame (320x240)
        if w == h and threshold is not None:
            self.crop_calls.append((frame_index, threshold))
            # Return a low-confidence (0.31) ball inside the wall ROI
            return FrameDetections(
                frame_index,
                w,
                h,
                (Detection("tennis_ball", 0.31, w * 0.5, 50.0, 10.0, 10.0),),
            )
        self.full_calls.append((frame_index, threshold))
        dets = [Detection("player", 0.94, 160.0, 180.0, 50.0, 100.0)]
        # Contact at frame 10: ball approaches racket (frame 9), hits racket (frame 10), leaves toward wall (frame 11)
        if frame_index == 10:
            dets.append(Detection("tennis_racket", 0.92, 180.0, 160.0, 36.0, 44.0))
            dets.append(Detection("tennis_ball", 0.90, 184.0, 160.0, 10.0, 10.0))
        elif frame_index == 9:
            dets.append(Detection("tennis_racket", 0.90, 175.0, 160.0, 36.0, 44.0))
            dets.append(Detection("tennis_ball", 0.88, 210.0, 155.0, 10.0, 10.0))
        elif frame_index == 11:
            dets.append(Detection("tennis_racket", 0.90, 176.0, 158.0, 36.0, 44.0))
            dets.append(Detection("tennis_ball", 0.88, 170.0, 132.0, 10.0, 10.0))
        return FrameDetections(frame_index, w, h, tuple(dets))


def test_live_wall_crop_runs_only_in_post_contact_window_for_distant_wall() -> None:
    from tennis_ai_coach.api.live_session import LiveCameraProcessor

    settings = AppSettings()
    jpeg = _encode_dummy_jpeg(320, 240)

    # Distant wall: coverage_ratio < 0.42 (80x60 / 320x240 = 0.0625)
    distant_cfg = parse_live_config(
        {
            "handedness": "right",
            "wall_distance_m": 4.0,
            "fps": 30.0,
            "frame_width": 320,
            "frame_height": 240,
            "source_mode": "video",
            "wall_points": [[120, 20], [200, 20], [200, 80], [120, 80]],
        },
        settings,
    )
    spy = _WallCropSpyDetector()
    proc = LiveCameraProcessor(distant_cfg, spy, None, settings)
    results = [proc.process_jpeg(jpeg) for _ in range(55)]
    proc.finalize()

    # Before contact (frames 0..9) and right after contact (< 0.20s -> frames 11..15): NO wall crop
    crop_frames = [f for f, _ in spy.crop_calls]
    assert all(f >= 16 for f in crop_frames), f"Wall crop fired too early: {crop_frames}"
    # Inside [0.20s, 1.20s] at 30fps -> frames 16..46 (contact at 10)
    assert any(16 <= f <= 46 for f in crop_frames), "Expected wall crop inside [0.20s, 1.20s]"
    # After 1.20s window expires (frames 47..54): NO wall crop
    assert all(f <= 46 for f in crop_frames), f"Wall crop fired after 1.20s window: {crop_frames}"
    # Live wall crop threshold matches pipeline.py (settings.wall_crop_confidence = 0.25)
    assert all(thr == pytest.approx(settings.wall_crop_confidence) for _, thr in spy.crop_calls)
    assert results[0]["wall_crop_used"] is False
    assert results[20]["wall_crop_used"] is True
    assert results[50]["wall_crop_used"] is False
    # Promoted wall-crop ball must pass StreamingSessionAnalyzer's >= 0.50 filter
    assert any(
        d["label"] == "tennis_ball" and d["conf"] >= 0.55 for d in results[20]["detections"]
    ), f"Expected promoted wall-crop ball in frame 20: {results[20]['detections']}"

    # Close wall: coverage_ratio >= 0.42 (280x200 / 320x240 = 0.729) -> NEVER runs wall crop
    close_cfg = parse_live_config(
        {
            "handedness": "right",
            "wall_distance_m": 2.5,
            "fps": 30.0,
            "frame_width": 320,
            "frame_height": 240,
            "source_mode": "video",
            "wall_points": [[20, 10], [300, 10], [300, 210], [20, 210]],
        },
        settings,
    )
    spy_close = _WallCropSpyDetector()
    proc_close = LiveCameraProcessor(close_cfg, spy_close, None, settings)
    close_results = [proc_close.process_jpeg(jpeg) for _ in range(30)]
    proc_close.finalize()
    assert spy_close.crop_calls == []
    assert all(r["wall_crop_used"] is False for r in close_results)
    # Near wall (>= 0.42) activates ByteTrack-2Stage at low confidence (0.15) on full frames
    assert len(spy_close.full_calls) == 30
    assert all(thr == pytest.approx(settings.bytetrack_low_confidence) for _, thr in spy_close.full_calls)


def test_webm_allowed_for_live_recording_upload() -> None:
    from tennis_ai_coach.api.app import ALLOWED_EXTENSIONS

    assert ".webm" in ALLOWED_EXTENSIONS
    with TestClient(app) as client:
        html = client.get("/").text
        assert 'id="live-camera-launch-btn"' in html
        live_js = client.get("/live_camera.js").text
        assert "MediaRecorder" in live_js
        assert "live-download-rec-btn" in live_js


def test_server_side_live_video_upload_and_zero_drop_ws_stream(tmp_path) -> None:
    """Upload a real tiny MP4 and stream every frame sequentially from server via start_video."""
    video_path = tmp_path / "mini_live.mp4"
    writer = cv2.VideoWriter(
        str(video_path),
        cv2.VideoWriter_fourcc(*"mp4v"),
        30.0,
        (320, 240),
    )
    assert writer.isOpened()
    for i in range(6):
        frame = np.full((240, 320, 3), 80 + i * 10, dtype=np.uint8)
        writer.write(frame)
    writer.release()

    stub_det = _StubLiveDetector()
    stub_pose = _StubLivePose()
    prev_det_cache = (_SHARED_DETECTOR.detector, _SHARED_DETECTOR.detector_key)
    _SHARED_DETECTOR.detector = None
    _SHARED_DETECTOR.detector_key = None
    app.state.live_detector_factory = lambda _settings: stub_det
    app.state.live_pose_factory = lambda _settings: stub_pose
    try:
        with TestClient(app) as client:
            with video_path.open("rb") as fh:
                up = client.post(
                    "/live-video/upload",
                    files={"video": ("mini_live.mp4", fh, "video/mp4")},
                )
            assert up.status_code == 201, up.text
            meta = up.json()
            upload_id = meta["upload_id"]
            assert meta["frame_width"] == 320
            assert meta["frame_height"] == 240
            assert meta["frame_count"] == 6

            with client.websocket_connect("/ws/live-session") as ws:
                ws.send_json(
                    {
                        "type": "start_video",
                        "upload_id": upload_id,
                        "handedness": "right",
                        "wall_distance_m": 3.2,
                        "canvas_width": 160,
                        "canvas_height": 120,
                        "pose_stride": 2,
                        "wall_points": [[10, 8], [150, 8], [150, 65], [10, 65]],
                    }
                )
                cfg_ack = ws.receive_json()
                assert cfg_ack["type"] == "configured"
                assert cfg_ack["server_video_stream"] is True
                assert cfg_ack["frame_width"] == 320
                assert cfg_ack["frame_height"] == 240
                assert cfg_ack["total_frames"] == 6

                frame_indices: list[int] = []
                preview_count = 0
                summary_msg = None
                for _ in range(30):
                    msg = ws.receive()
                    if msg.get("bytes") is not None:
                        preview_count += 1
                    elif msg.get("text") is not None:
                        import json

                        data = json.loads(msg["text"])
                        if data["type"] == "frame_result":
                            frame_indices.append(data["frame_index"])
                        elif data["type"] == "session_summary":
                            summary_msg = data
                            break

                # Every single frame 0..5 processed with 0 drops and 1:1 preview JPEGs
                assert frame_indices == [0, 1, 2, 3, 4, 5]
                assert preview_count == 6
                assert summary_msg is not None
                assert "sequence_coaching" in summary_msg["result"]["summary"]

            head_ok = client.head(f"/live-video/{upload_id}")
            assert head_ok.status_code == 200
            get_ok = client.get(f"/live-video/{upload_id}")
            assert get_ok.status_code == 200
            assert get_ok.json() == {"exists": True, "upload_id": upload_id}

            dl = client.delete(f"/live-video/{upload_id}")
            assert dl.status_code == 200
            assert dl.json()["deleted"] is True

            head_gone = client.head(f"/live-video/{upload_id}")
            assert head_gone.status_code == 404
    finally:
        app.state.live_detector_factory = None
        app.state.live_pose_factory = None
        _SHARED_DETECTOR.detector, _SHARED_DETECTOR.detector_key = prev_det_cache


def test_live_camera_frontend_cache_and_calibration_guards() -> None:
    """Ensure web assets disable stale browser caching and guard calibration overlays & pre-cache."""
    with TestClient(app) as client:
        root_resp = client.get("/")
        assert root_resp.status_code == 200
        assert root_resp.headers.get("cache-control") == "no-cache"

        js_resp = client.get("/live_camera.js")
        assert js_resp.status_code == 200
        assert js_resp.headers.get("cache-control") == "no-cache"
        js = js_resp.text

        # Calibration guard: wall impact markers must not render during wall calibration
        assert "if (!showAnalysisOverlay) return;" in js
        assert "function resetLiveAnalysisState()" in js
        # Pre-cache persistence and server existence verification
        assert "LIVE_UPLOAD_CACHE_KEY" in js
        assert "verifyCachedUploadOnServer" in js
        # Regression check: toggleCamera must never call preloadLiveVideoUpload(file) with undefined file
        toggle_start = js.index("async function toggleCamera()")
        toggle_end = js.index("async function onVideoFileSelected(", toggle_start)
        assert "preloadLiveVideoUpload(" not in js[toggle_start:toggle_end]
        # onVideoFileSelected must not unconditionally wipe cache before preloadLiveVideoUpload
        select_end = js.index("async function startLiveSession()", toggle_end)
        assert "deleteUploadedLiveVideo();" not in js[toggle_end:select_end]
