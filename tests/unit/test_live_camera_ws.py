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
