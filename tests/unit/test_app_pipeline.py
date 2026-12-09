"""Unit and end-to-end pipeline tests with mocked cloud detector and synthetic video."""

from __future__ import annotations

from pathlib import Path
from threading import Event

import cv2
import httpx
import numpy as np

from tennis_ai_coach.calibration import WallHomography
from tennis_ai_coach.config import AppSettings
from tennis_ai_coach.detection import (
    Detection,
    FrameDetections,
    RoboflowCloudDetector,
    load_detection_cache,
    save_detection_cache,
)
from tennis_ai_coach.pipeline import analyze_video
from tennis_ai_coach.pose import Landmark, PoseFrame


def test_roboflow_cloud_detector_http_contract_and_cache(tmp_path: Path) -> None:
    captured: dict[str, object] = {}

    def handler(request: httpx.Request) -> httpx.Response:
        captured["url"] = str(request.url)
        captured["auth"] = request.headers.get("authorization")
        captured["content_type"] = request.headers.get("content-type")
        captured["body_len"] = len(request.content)
        return httpx.Response(
            200,
            json={
                "predictions": [
                    {"class": "tennis_ball", "confidence": 0.91, "x": 100, "y": 80, "width": 14, "height": 14},
                    {"class": "tennis_ball", "confidence": 0.30, "x": 10, "y": 10, "width": 10, "height": 10},
                    {"class": "tennis_racket", "confidence": 0.85, "x1": 90, "y1": 70, "x2": 130, "y2": 120},
                ]
            },
        )

    transport = httpx.MockTransport(handler)
    with httpx.Client(transport=transport, headers={"Authorization": "Bearer secret-key"}) as client:
        detector = RoboflowCloudDetector(
            "https://serverless.roboflow.com",
            "secret-key",
            "michals-workspace-4yzce/tennis-ai-coach-detector-2-rfdetr-small-t1",
            confidence=0.50,
            client=client,
        )
        frame = np.zeros((180, 320, 3), dtype=np.uint8)
        parsed = detector.predict(frame, frame_index=4)

    assert captured["url"] == (
        "https://serverless.roboflow.com/michals-workspace-4yzce/tennis-ai-coach-detector-2-rfdetr-small-t1?confidence=0.5"
    )
    assert captured["auth"] == "Bearer secret-key"
    assert captured["content_type"] == "application/x-www-form-urlencoded"
    assert int(captured["body_len"]) > 100
    assert parsed.frame_index == 4
    assert parsed.frame_width == 320
    assert parsed.frame_height == 180
    assert len(parsed.detections) == 2
    assert parsed.detections[0].label == "tennis_ball"
    assert parsed.detections[1].label == "tennis_racket"
    assert parsed.detections[1].x == 110.0

    cache_path = tmp_path / "detections.json"
    video = tmp_path / "clip.mp4"
    video.write_bytes(b"video")
    save_detection_cache(cache_path, video_path=video, model_id=detector.model_id, frames=[parsed])
    reloaded = load_detection_cache(cache_path)
    assert len(reloaded) == 1
    assert reloaded[0] == parsed


def test_app_pipeline_produces_nms_pairing_pose_and_browser_mp4(tmp_path: Path) -> None:
    video_path = tmp_path / "synthetic.avi"
    width, height, fps = 320, 320, 30.0
    writer = cv2.VideoWriter(str(video_path), cv2.VideoWriter_fourcc(*"MJPG"), fps, (width, height))
    assert writer.isOpened()
    total_frames = 25
    for _ in range(total_frames):
        writer.write(np.full((height, width, 3), 210, dtype=np.uint8))
    writer.release()

    # Ball trajectory:
    # - frame 0..6: ball moves into racket (local min at frame 4 -> Contact NMS peak)
    # - frame 6..14: rises cleanly to wall ROI (y drops upward)
    # - frame 14: strong negative vertical impulse at wall (y goes from decreasing to increasing)
    # - frame 14..24: rebounds downward away from wall
    racket = Detection("tennis_racket", 0.94, 150.0, 220.0, 48.0, 56.0)
    player = Detection("player", 0.98, 120.0, 210.0, 80.0, 180.0)
    ball_positions = {
        2: (162.0, 250.0),
        3: (158.0, 232.0),
        4: (153.0, 221.0),  # contact local min
        5: (156.0, 198.0),
        6: (159.0, 174.0),
        8: (162.0, 146.0),
        10: (165.0, 120.0),
        12: (167.0, 92.0),
        14: (170.0, 72.0),  # wall impulse peak (vy in negative, vy out positive -> dvy negative? Wait: in image y up = smaller y)
        16: (173.0, 95.0),
        18: (176.0, 125.0),
        20: (179.0, 156.0),
    }
    # Image y: upward motion has vy < 0, downward bounce has vy > 0 -> dvy = vy2 - vy1 > 0!
    # Wait: verify signed impulse rule in wall_impact.py:
    # In portrait image coordinates, ball goes UP toward wall (y shrinks: y_12=120 -> y_14=72 -> vy1 < 0)?
    #Wait: check sign of wall_impact in real video: let's match real video physics!
    # In real video, ball hits wall moving up (y decreases) OR down (y increases -> rebounds downward -> vy2 - vy1):
    # Wait: let's invert so before frame 14 ball falls slightly or approaches wall from higher/lower matching `dvy <= -4.0`!
    # Moving downward toward wall: y rises (e.g. 50 -> 72 -> 100 => vy1 > 0), then bounces up (y shrinks: 100 -> 80 -> 60 => vy2 < 0) => dvy = vy2 - vy1 <= -4.0!
    ball_positions[10] = (165.0, 62.0)
    ball_positions[12] = (167.0, 82.0)
    ball_positions[14] = (170.0, 102.0)
    ball_positions[16] = (173.0, 88.0)
    ball_positions[18] = (176.0, 74.0)
    ball_positions[20] = (179.0, 60.0)

    class FakeDetector:
        model_id = "fake/model"

        def predict(self, _frame: np.ndarray, frame_index: int) -> FrameDetections:
            dets = [player]
            if 1 <= frame_index <= 7:
                dets.append(racket)
            if frame_index in ball_positions:
                bx, by = ball_positions[frame_index]
                dets.append(Detection("tennis_ball", 0.88, bx, by, 14.0, 14.0))
            return FrameDetections(frame_index=frame_index, frame_width=width, frame_height=height, detections=tuple(dets))

    class FakePose:
        def predict(self, _frame: np.ndarray, *, frame_index: int, fps: float) -> PoseFrame:
            return PoseFrame(
                frame_index=frame_index,
                timestamp_ms=round(1000.0 * frame_index / fps),
                frame_width=width,
                frame_height=height,
                landmarks={
                    "left_shoulder": Landmark(0.30, 0.55, 0.0, 0.95, 0.95),
                    "right_shoulder": Landmark(0.45, 0.55, 0.0, 0.95, 0.95),
                    "right_elbow": Landmark(0.50, 0.65, 0.0, 0.95, 0.95),
                    "right_wrist": Landmark(0.54, 0.72, 0.0, 0.95, 0.95),
                    "left_hip": Landmark(0.32, 0.72, 0.0, 0.95, 0.95),
                    "left_knee": Landmark(0.32, 0.84, 0.0, 0.95, 0.95),
                    "left_ankle": Landmark(0.32, 0.95, 0.0, 0.95, 0.95),
                },
            )

    wall = WallHomography([[20, 20], [300, 20], [300, 150], [20, 150]], (width, height))
    out_json = tmp_path / "result.json"
    out_mp4 = tmp_path / "annotated.mp4"
    stages: list[str] = []

    res = analyze_video(
        video_path,
        FakeDetector(),
        FakePose(),
        wall,
        AppSettings(detection_workers=1, dashboard_size=720, pose_stride=1),
        wall_distance_m=3.0,
        handedness="right",
        output_json=out_json,
        output_video=out_mp4,
        progress_callback=lambda s, _c, _t, _m: stages.append(s),
    )

    assert out_json.exists()
    assert out_mp4.exists()
    assert "events" in stages
    assert "rendering" in stages
    assert "complete" in stages
    assert res["summary"]["total_strokes"] == 1
    assert res["summary"]["paired_wall_impacts"] == 1
    assert res["summary"]["forehands"] == 1
    shot = res["shots"][0]
    assert shot["contact_frame"] == 4
    assert shot["wall_impact_frame"] == 14
    assert shot["stroke_type"] == "forehand"
    assert shot["pose_quality"]["source"] == "measured"
    assert 0.0 < shot["quality_score"] <= 1.0
    assert shot["ball_speed_kmh"] is not None

    cap = cv2.VideoCapture(str(out_mp4))
    assert cap.isOpened()
    assert int(cap.get(cv2.CAP_PROP_FRAME_WIDTH)) == 720
    assert int(cap.get(cv2.CAP_PROP_FRAME_HEIGHT)) == 720
    assert int(cap.get(cv2.CAP_PROP_FRAME_COUNT)) == total_frames
    cap.release()


def _create_synthetic_rally_video(video_path: Path, total_frames: int = 25) -> tuple[int, int, float]:
    width, height, fps = 320, 320, 30.0
    writer = cv2.VideoWriter(str(video_path), cv2.VideoWriter_fourcc(*"MJPG"), fps, (width, height))
    assert writer.isOpened()
    for _ in range(total_frames):
        writer.write(np.full((height, width, 3), 210, dtype=np.uint8))
    writer.release()
    return width, height, fps


def test_local_overlap_runs_next_detection_during_pose_in_frame_order(tmp_path: Path) -> None:
    video_path = tmp_path / "overlap.avi"
    width, height, _ = _create_synthetic_rally_video(video_path)
    detector, pose = _make_rally_fakes(width, height)
    next_frame_started = Event()
    observed_pose_frames = []

    class OverlapDetector:
        supports_pipeline_overlap = True

        def predict(self, frame, frame_index):
            if frame_index == 1:
                next_frame_started.set()
            return detector.predict(frame, frame_index)

    class OrderedPose:
        def predict(self, frame, *, frame_index, fps):
            if frame_index == 0:
                assert next_frame_started.wait(timeout=3)
            observed_pose_frames.append(frame_index)
            return pose.predict(frame, frame_index=frame_index, fps=fps)

    result = analyze_video(
        video_path, OverlapDetector(), OrderedPose(),
        WallHomography([[20, 20], [300, 20], [300, 150], [20, 150]], (width, height)),
        AppSettings(detection_workers=1, pose_stride=1), 3.0, "right", tmp_path / "result.json", None,
    )
    assert observed_pose_frames == list(range(25))
    assert result["summary"]["total_strokes"] == 1
    assert result["shots"][0]["contact_frame"] == 4


def _make_rally_fakes(width: int, height: int, *, include_player: bool = True):
    racket = Detection("tennis_racket", 0.94, 150.0, 220.0, 48.0, 56.0)
    player = Detection("player", 0.98, 120.0, 210.0, 80.0, 180.0)
    ball_positions = {
        2: (162.0, 250.0),
        3: (158.0, 232.0),
        4: (153.0, 221.0),
        5: (156.0, 198.0),
        6: (159.0, 174.0),
        8: (162.0, 146.0),
        10: (165.0, 62.0),
        12: (167.0, 82.0),
        14: (170.0, 102.0),
        16: (173.0, 88.0),
        18: (176.0, 74.0),
        20: (179.0, 60.0),
    }

    class FakeDetector:
        model_id = "fake/model"

        def predict(self, _frame: np.ndarray, frame_index: int) -> FrameDetections:
            dets = [player] if include_player else []
            if 1 <= frame_index <= 7:
                dets.append(racket)
            if frame_index in ball_positions:
                bx, by = ball_positions[frame_index]
                dets.append(Detection("tennis_ball", 0.88, bx, by, 14.0, 14.0))
            return FrameDetections(frame_index=frame_index, frame_width=width, frame_height=height, detections=tuple(dets))

    class FakePose:
        def __init__(self) -> None:
            self.calls = 0

        def predict(self, _frame: np.ndarray, *, frame_index: int, fps: float) -> PoseFrame:
            self.calls += 1
            return PoseFrame(
                frame_index=frame_index,
                timestamp_ms=round(1000.0 * frame_index / fps),
                frame_width=width,
                frame_height=height,
                landmarks={
                    "left_shoulder": Landmark(0.30, 0.55, 0.0, 0.95, 0.95),
                    "right_shoulder": Landmark(0.45, 0.55, 0.0, 0.95, 0.95),
                    "right_elbow": Landmark(0.50, 0.65, 0.0, 0.95, 0.95),
                    "right_wrist": Landmark(0.54, 0.72, 0.0, 0.95, 0.95),
                    "left_hip": Landmark(0.32, 0.72, 0.0, 0.95, 0.95),
                    "left_knee": Landmark(0.32, 0.84, 0.0, 0.95, 0.95),
                    "left_ankle": Landmark(0.32, 0.95, 0.0, 0.95, 0.95),
                },
            )

    return FakeDetector(), FakePose()


def test_analyze_video_emits_live_events_during_analysis_single_pass(tmp_path: Path, monkeypatch) -> None:
    import tennis_ai_coach.pipeline as pipeline_mod

    video_path = tmp_path / "synthetic.avi"
    total_frames = 25
    width, height, _ = _create_synthetic_rally_video(video_path, total_frames=total_frames)
    detector, pose = _make_rally_fakes(width, height, include_player=True)
    wall = WallHomography([[20, 20], [300, 20], [300, 150], [20, 150]], (width, height))

    reader_opens = 0
    orig_reader = pipeline_mod.VideoReader

    def counting_reader(*args, **kwargs):
        nonlocal reader_opens
        reader_opens += 1
        return orig_reader(*args, **kwargs)

    monkeypatch.setattr(pipeline_mod, "VideoReader", counting_reader)

    stages: list[str] = []
    emitted: list[tuple[dict[str, object], list[str]]] = []

    def on_event(payload: dict[str, object]) -> None:
        emitted.append((payload, list(stages)))

    perf: dict[str, object] = {}
    res = analyze_video(
        video_path,
        detector,
        pose,
        wall,
        AppSettings(detection_workers=1, dashboard_size=720, pose_stride=1),
        wall_distance_m=3.0,
        handedness="right",
        output_json=tmp_path / "result.json",
        output_video=None,
        progress_callback=lambda s, _c, _t, _m: stages.append(s),
        performance_metrics=perf,
        event_callback=on_event,
        event_poll_interval=4,
    )

    assert len(emitted) >= 1
    for _payload, seen_stages in emitted:
        assert "events" not in seen_stages
        assert "rendering" not in seen_stages

    assert any(
        payload["live_summary"]["total_strokes"] == 1  # type: ignore[index]
        for payload, _ in emitted
    )
    # Probe + single-pass detection/pose (no separate pose pass)
    assert reader_opens == 2
    assert pose.calls == total_frames
    assert perf["_pose_inferences"] == total_frames
    assert perf["_analyzed_frames"] == total_frames
    assert res["summary"]["total_strokes"] == 1
    assert res["summary"]["paired_wall_impacts"] == 1
    assert res["summary"]["forehands"] == 1
    assert res["shots"][0]["contact_frame"] == 4
    assert res["shots"][0]["wall_impact_frame"] == 14


def test_analyze_video_reuse_detections_emits_live_events_and_zero_player_fallback(tmp_path: Path) -> None:
    video_path = tmp_path / "synthetic.avi"
    total_frames = 25
    width, height, _ = _create_synthetic_rally_video(video_path, total_frames=total_frames)
    wall = WallHomography([[20, 20], [300, 20], [300, 150], [20, 150]], (width, height))
    cache_path = tmp_path / "detections.json"

    detector1, pose1 = _make_rally_fakes(width, height, include_player=True)
    analyze_video(
        video_path,
        detector1,
        pose1,
        wall,
        AppSettings(detection_workers=1),
        wall_distance_m=3.0,
        handedness="right",
        output_json=tmp_path / "first.json",
        detection_cache=cache_path,
        reuse_detections=False,
    )
    assert cache_path.is_file()

    detector2, pose2 = _make_rally_fakes(width, height, include_player=True)
    stages2: list[str] = []
    emitted2: list[tuple[dict[str, object], list[str]]] = []
    perf2: dict[str, object] = {}
    res2 = analyze_video(
        video_path,
        detector2,
        pose2,
        wall,
        AppSettings(detection_workers=1),
        wall_distance_m=3.0,
        handedness="right",
        output_json=tmp_path / "cached.json",
        detection_cache=cache_path,
        reuse_detections=True,
        progress_callback=lambda s, _c, _t, _m: stages2.append(s),
        performance_metrics=perf2,
        event_callback=lambda p: emitted2.append((p, list(stages2))),
        event_poll_interval=4,
    )

    assert perf2["_detection_cache_used"] is True
    assert len(emitted2) >= 1
    for _payload, seen_stages in emitted2:
        assert "events" not in seen_stages
    assert any(p["live_summary"]["total_strokes"] == 1 for p, _ in emitted2)  # type: ignore[index]
    assert res2["summary"]["total_strokes"] == 1
    assert res2["shots"][0]["pose_quality"]["source"] == "measured"

    # Zero-player fallback: detector returns no "player" class; sparse pose fallback must still populate poses
    detector_no_player, pose_no_player = _make_rally_fakes(width, height, include_player=False)
    emitted3: list[tuple[dict[str, object], list[str]]] = []
    stages3: list[str] = []
    res3 = analyze_video(
        video_path,
        detector_no_player,
        pose_no_player,
        wall,
        AppSettings(detection_workers=1),
        wall_distance_m=3.0,
        handedness="right",
        output_json=tmp_path / "no_player.json",
        progress_callback=lambda s, _c, _t, _m: stages3.append(s),
        event_callback=lambda p: emitted3.append((p, list(stages3))),
        event_poll_interval=8,
    )

    assert pose_no_player.calls == total_frames
    assert res3["summary"]["total_strokes"] == 1
    assert res3["shots"][0]["pose_quality"]["source"] == "measured"
    assert len(emitted3) >= 1
    for _payload, seen_stages in emitted3:
        assert "events" not in seen_stages


def test_analyze_video_multi_worker_batching_order_clones_and_live_events(tmp_path: Path) -> None:
    video_path = tmp_path / "synthetic.avi"
    total_frames = 25  # > batch_limit (16), spanning two batches (16 + 9)
    width, height, _ = _create_synthetic_rally_video(video_path, total_frames=total_frames)
    base_detector, base_pose = _make_rally_fakes(width, height, include_player=True)
    wall = WallHomography([[20, 20], [300, 20], [300, 150], [20, 150]], (width, height))

    class ClonableFakeDetector:
        model_id = base_detector.model_id

        def __init__(self, root: ClonableFakeDetector | None = None) -> None:
            self._root = root
            self.clones: list[ClonableFakeDetector] = []
            self.closed = False

        def clone(self) -> ClonableFakeDetector:
            child = ClonableFakeDetector(root=self)
            self.clones.append(child)
            return child

        def close(self) -> None:
            self.closed = True

        def predict(self, frame: np.ndarray, frame_index: int) -> FrameDetections:
            return base_detector.predict(frame, frame_index)

    class OrderTrackingPose:
        def __init__(self) -> None:
            self.frame_indices: list[int] = []

        def predict(self, frame: np.ndarray, *, frame_index: int, fps: float) -> PoseFrame:
            self.frame_indices.append(frame_index)
            return base_pose.predict(frame, frame_index=frame_index, fps=fps)

    detector = ClonableFakeDetector()
    pose = OrderTrackingPose()
    stages: list[str] = []
    emitted: list[tuple[dict[str, object], list[str]]] = []

    res = analyze_video(
        video_path,
        detector,
        pose,
        wall,
        AppSettings(detection_workers=4, dashboard_size=720, pose_stride=1),
        wall_distance_m=3.0,
        handedness="right",
        output_json=tmp_path / "result.json",
        output_video=None,
        progress_callback=lambda s, _c, _t, _m: stages.append(s),
        event_callback=lambda p: emitted.append((p, list(stages))),
        event_poll_interval=4,
    )

    assert len(detector.clones) == 4
    assert all(clone.closed for clone in detector.clones)
    assert pose.frame_indices == list(range(total_frames))

    assert len(emitted) >= 1
    for _payload, seen_stages in emitted:
        assert "analysis" in seen_stages
        assert "events" not in seen_stages
        assert "rendering" not in seen_stages

    assert any(
        payload["live_summary"]["total_strokes"] == 1  # type: ignore[index]
        for payload, _ in emitted
    )
    assert res["summary"]["total_strokes"] == 1
    assert res["summary"]["paired_wall_impacts"] == 1
    assert res["summary"]["forehands"] == 1
    assert res["shots"][0]["contact_frame"] == 4
    assert res["shots"][0]["wall_impact_frame"] == 14


def test_render_output_video_surfaces_unpaired_wall_impacts(tmp_path: Path, monkeypatch) -> None:
    import tennis_ai_coach.pipeline as pipeline_mod

    video_path = tmp_path / "synthetic.avi"
    total_frames = 4
    width, height, _ = _create_synthetic_rally_video(video_path, total_frames=total_frames)
    wall = WallHomography([[20, 20], [300, 20], [300, 150], [20, 150]], (width, height))
    unpaired = [{"wall_frame": 1, "wall_uv": [0.5, 0.5], "inside_wall": True}]

    seen_annotated: list[object] = []
    seen_dashboard: list[object] = []

    def fake_annotated(frame_bgr, **kwargs):
        seen_annotated.append(kwargs.get("unpaired_walls"))
        return frame_bgr

    def fake_dashboard(frame, shots, idx, total, fps, size, **kwargs):
        seen_dashboard.append(kwargs.get("unpaired_walls"))
        return np.zeros((size, size, 3), dtype=np.uint8)

    monkeypatch.setattr(pipeline_mod, "render_annotated_frame", fake_annotated)
    monkeypatch.setattr(pipeline_mod, "render_dashboard_frame", fake_dashboard)

    pipeline_mod._render_output_video(
        video_path,
        tmp_path / "out.mp4",
        wall,
        AppSettings(dashboard_size=720),
        30.0,
        total_frames,
        [],
        {},
        {},
        unpaired_walls=unpaired,
        max_frames=None,
        progress_callback=None,
        cancellation_check=None,
    )

    assert len(seen_annotated) == total_frames
    assert all(item == unpaired for item in seen_annotated)
    assert all(item == unpaired for item in seen_dashboard)


def test_analyze_video_writes_compact_overlay_payload_before_events_complete_and_reconstructs_for_render(
    tmp_path: Path,
) -> None:
    import json

    from tennis_ai_coach.pipeline import render_video_from_artifacts
    from tennis_ai_coach.pose.drawing import FACE_LANDMARKS

    video_path = tmp_path / "synthetic.avi"
    total_frames = 12
    width, height, _ = _create_synthetic_rally_video(video_path, total_frames=total_frames)
    detector, pose = _make_rally_fakes(width, height, include_player=True)
    wall = WallHomography([[20, 20], [300, 20], [300, 150], [20, 150]], (width, height))
    overlay_path = tmp_path / "overlay.json"
    result_path = tmp_path / "result.json"
    cal_path = tmp_path / "calibration.json"
    cal_path.write_text(
        json.dumps({"points": wall.points.tolist(), "frame_width": width, "frame_height": height}),
        encoding="utf-8",
    )

    stages: list[str] = []
    overlay_existed_at_events_done = False

    def on_progress(stage: str, current: int, total: int, _msg: str) -> None:
        nonlocal overlay_existed_at_events_done
        stages.append(stage)
        if stage == "events" and current == total:
            overlay_existed_at_events_done = overlay_path.exists()

    analyze_video(
        video_path,
        detector,
        pose,
        wall,
        AppSettings(detection_workers=1, dashboard_size=720, pose_stride=1),
        wall_distance_m=3.0,
        handedness="right",
        output_json=result_path,
        output_video=None,
        output_overlay=overlay_path,
        progress_callback=on_progress,
    )

    assert overlay_existed_at_events_done is True
    assert "rendering" not in stages

    overlay = json.loads(overlay_path.read_text(encoding="utf-8"))
    assert len(overlay["wall_inverse_matrix"]) == 3
    assert all(len(row) == 3 for row in overlay["wall_inverse_matrix"])
    assert not (set(overlay["pose_joint_names"]) & FACE_LANDMARKS)
    assert all(
        0 <= a < len(overlay["pose_joint_names"]) and 0 <= b < len(overlay["pose_joint_names"])
        for a, b in overlay["pose_connections"]
    )

    out_mp4 = tmp_path / "rendered.mp4"
    render_video_from_artifacts(
        video_path,
        cal_path,
        result_path,
        overlay_path,
        out_mp4,
        AppSettings(dashboard_size=720),
    )
    assert out_mp4.exists()
    cap = cv2.VideoCapture(str(out_mp4))
    try:
        assert int(cap.get(cv2.CAP_PROP_FRAME_WIDTH)) == 720
        assert int(cap.get(cv2.CAP_PROP_FRAME_HEIGHT)) == 720
        assert int(cap.get(cv2.CAP_PROP_FRAME_COUNT)) == total_frames
    finally:
        cap.release()


def test_app_pipeline_windowed_wall_crop_recovers_distant_wall_impact(tmp_path: Path) -> None:
    video_path = tmp_path / "wide_court.avi"
    width, height, fps = 720, 1280, 30.0
    writer = cv2.VideoWriter(str(video_path), cv2.VideoWriter_fourcc(*"MJPG"), fps, (width, height))
    assert writer.isOpened()
    for _ in range(28):
        writer.write(np.full((height, width, 3), 200, dtype=np.uint8))
    writer.release()

    racket = Detection("tennis_racket", 0.94, 340.0, 920.0, 60.0, 70.0)
    player = Detection("player", 0.98, 310.0, 900.0, 120.0, 280.0)
    contact_balls = {3: (355.0, 950.0), 4: (345.0, 922.0), 5: (350.0, 880.0)}
    # Wall is small (< 0.42 coverage): [220..500] x [380..580] -> area = 280*200 / (720*1280) = 0.0608
    # Wall bounce at frame 14: missed at full-frame 0.50, detected in crop at 0.32!
    crop_wall_balls = {
        10: (360.0, 430.0),
        12: (360.0, 460.0),
        14: (360.0, 490.0),
        16: (360.0, 474.0),
        18: (360.0, 458.0),
    }

    class CropCapableFakeDetector:
        model_id = "fake/v2"
        supports_threshold_override = True
        crop_calls = 0

        def predict(
            self,
            frame: np.ndarray,
            frame_index: int = 0,
            *,
            threshold: float | None = None,
        ) -> FrameDetections:
            h, w = frame.shape[:2]
            if threshold is not None:
                self.crop_calls += 1
                # Crop centered on wall [0:720, 120:840] -> y1c = 120, x1c = 0
                dets = []
                if frame_index in crop_wall_balls:
                    bx, by = crop_wall_balls[frame_index]
                    dets.append(Detection("tennis_ball", 0.32, bx, by - 120.0, 8.0, 8.0))
                return FrameDetections(frame_index, w, h, tuple(dets))
            dets = [player]
            if 2 <= frame_index <= 6:
                dets.append(racket)
            if frame_index in contact_balls:
                bx, by = contact_balls[frame_index]
                dets.append(Detection("tennis_ball", 0.89, bx, by, 16.0, 16.0))
            return FrameDetections(frame_index, w, h, tuple(dets))

    class NoopPose:
        def predict(self, _frame: np.ndarray, *, frame_index: int, fps: float) -> PoseFrame | None:
            return None

    small_wall = WallHomography([[220, 380], [500, 380], [500, 580], [220, 580]], (width, height))
    det = CropCapableFakeDetector()
    metrics: dict[str, object] = {}
    res = analyze_video(
        video_path,
        det,
        NoopPose(),
        small_wall,
        AppSettings(detection_workers=1),
        wall_distance_m=4.5,
        handedness="right",
        output_json=tmp_path / "wide_res.json",
        performance_metrics=metrics,
    )
    assert det.crop_calls > 0
    assert int(metrics["_wall_crop_frames"]) == det.crop_calls
    assert res["summary"]["total_strokes"] == 1
    assert res["summary"]["paired_wall_impacts"] == 1
    assert res["shots"][0]["wall_impact_frame"] == 14


def test_analyze_video_streams_live_frame_batches(tmp_path: Path) -> None:
    video_path = tmp_path / "live_preview.avi"
    total_frames = 10
    width, height, _ = _create_synthetic_rally_video(video_path, total_frames=total_frames)
    detector, pose = _make_rally_fakes(width, height, include_player=True)
    wall = WallHomography([[20, 20], [300, 20], [300, 150], [20, 150]], (width, height))

    batches: list[dict[str, object]] = []
    analyze_video(
        video_path,
        detector,
        pose,
        wall,
        AppSettings(detection_workers=1, dashboard_size=720, pose_stride=3),
        wall_distance_m=3.0,
        handedness="right",
        output_json=tmp_path / "result.json",
        output_video=None,
        frame_callback=batches.append,
    )

    assert len(batches) >= 2
    first = batches[0]
    assert first["frame_width"] == width
    assert first["frame_height"] == height
    assert first["total_frames"] == total_frames
    assert len(first["wall_points"]) == 4  # type: ignore[arg-type]
    assert len(first["wall_inverse_matrix"]) == 3  # type: ignore[arg-type]
    assert len(first["pose_connections"]) >= 1  # type: ignore[arg-type]
    seen_indices = [
        int(sample["frame_index"])
        for batch in batches
        for sample in batch["frames"]  # type: ignore[attr-defined]
    ]
    assert seen_indices == list(range(total_frames))
    assert any(
        sample["ball_xy"] is not None and sample["pose"] is not None
        for batch in batches
        for sample in batch["frames"]  # type: ignore[attr-defined]
    )

