# מטרת הקובץ: תיאום שלבי קריאת הווידאו, זיהוי, Pose, אנליטיקה ושמירת התוצרים.
"""End-to-end frozen session analysis pipeline wiring Contact NMS, Wall Impulse, Pose, and Pairing."""

from __future__ import annotations

import hashlib
import json
import time
from collections.abc import Callable, Mapping, Sequence
from concurrent.futures import ThreadPoolExecutor
from pathlib import Path
from typing import Any

from tennis_ai_coach.analytics.pairing import PairingConfig, flight_window_frames
from tennis_ai_coach.calibration import WallHomography, validate_player_wall_distance
from tennis_ai_coach.config import AppSettings
from tennis_ai_coach.detection import (
    Detection,
    FrameDetections,
    load_detection_cache,
    save_detection_cache,
)
from tennis_ai_coach.events.audio_wall import (
    AudioWallConfig,
    compute_audio_onset_zscores,
    extract_audio_pcm,
    recover_wall_impacts_from_audio,
)
from tennis_ai_coach.events.contact import ContactConfig, detect_contacts
from tennis_ai_coach.events.wall_impact import WallImpulseConfig
from tennis_ai_coach.pose import PoseFrame
from tennis_ai_coach.reporting import (
    POSE_CONNECTION_INDICES,
    build_overlay_payload,
    encode_pose_joints,
    poses_from_overlay_payload,
    render_annotated_frame,
    render_dashboard_frame,
)
from tennis_ai_coach.reporting.overlay import advance_ball_trail
from tennis_ai_coach.streaming import StreamingSessionAnalyzer
from tennis_ai_coach.tracking.kalman import BallTracker, TrackerConfig
from tennis_ai_coach.video import ProgressiveVideoReader, VideoReader, VideoWriter


class AnalysisCancelled(RuntimeError):
    """Raised when a caller cooperatively cancels an active job."""


ProgressCallback = Callable[[str, int, int, str], None]
CancellationCheck = Callable[[], bool]
EventCallback = Callable[[dict[str, Any]], None]
FrameCallback = Callable[[dict[str, Any]], None]


class _LiveFrameEmitter:
    """Batch per-frame ball and pose overlays into periodic live callbacks."""

    def __init__(
        self,
        callback: FrameCallback | None,
        *,
        fps: float,
        width: int,
        height: int,
        total_frames: int,
        wall: WallHomography,
        batch_size: int = 4,
    ) -> None:
        self._callback = callback
        self._fps = float(fps)
        self._width = int(width)
        self._height = int(height)
        self._total_frames = int(total_frames)
        self._wall_points = [[round(float(x), 2), round(float(y), 2)] for x, y in wall.points]
        self._wall_inverse_matrix = [
            [round(float(v), 6) for v in row] for row in wall.inverse_matrix.tolist()
        ]
        self._pose_connections = [[a, b] for a, b in POSE_CONNECTION_INDICES]
        self._batch_size = max(1, int(batch_size))
        self._buffer: list[dict[str, Any]] = []

    def push(
        self,
        frame_idx: int,
        ball_xy: tuple[float, float] | None,
        pose: PoseFrame | None,
    ) -> None:
        """Buffer one scanned frame and flush on frame 0 or full batch."""
        if self._callback is None:
            return
        self._buffer.append(
            {
                "frame_index": int(frame_idx),
                "ball_xy": (
                    [round(float(ball_xy[0]), 1), round(float(ball_xy[1]), 1)]
                    if ball_xy is not None
                    else None
                ),
                "pose": encode_pose_joints(pose, self._width, self._height),
            }
        )
        if frame_idx == 0 or len(self._buffer) >= self._batch_size:
            self.flush()

    def flush(self) -> None:
        """Emit accumulated frame telemetry if any is buffered."""
        if self._callback is None or not self._buffer:
            return
        payload = {
            "fps": self._fps,
            "frame_width": self._width,
            "frame_height": self._height,
            "total_frames": self._total_frames,
            "wall_points": self._wall_points,
            "wall_inverse_matrix": self._wall_inverse_matrix,
            "pose_connections": self._pose_connections,
            "frames": list(self._buffer),
        }
        self._buffer.clear()
        self._callback(payload)


def _file_sha256(path: str | Path) -> str | None:
    """Hash the file in chunks, or return None when it does not exist."""
    target = Path(path)
    if not target.is_file():
        return None
    digest = hashlib.sha256()
    with target.open("rb") as source:
        for chunk in iter(lambda: source.read(1024 * 1024), b""):
            digest.update(chunk)
    return digest.hexdigest()


def _notify(callback: ProgressCallback | None, stage: str, current: int, total: int, message: str) -> None:
    """Report progress when a callback is registered."""
    if callback is not None:
        callback(stage, current, total, message)


def _check_cancelled(check: CancellationCheck | None) -> None:
    """Raise AnalysisCancelled when the caller requests cancellation."""
    if check is not None and check():
        raise AnalysisCancelled("Analysis was cancelled")


def _build_raw_tracks(
    frames: tuple[FrameDetections, ...],
) -> tuple[list[dict[str, Any]], dict[int, float], dict[int, tuple[float, float]]]:
    """Build raw ball-position records and frame-indexed coordinate maps."""
    tracker = BallTracker(TrackerConfig(recovery_enabled=False))
    kalman_records = [tracker.update(frame) for frame in frames]
    raw_tracks: list[dict[str, Any]] = []
    ball_x_map: dict[int, float] = {}
    ball_xy_map: dict[int, tuple[float, float]] = {}
    for rec in kalman_records:
        obs = rec["raw_x"] is not None and rec["raw_y"] is not None
        raw_tracks.append(
            {
                "frame_index": rec["frame_index"],
                "x": rec["raw_x"],
                "y": rec["raw_y"],
                "observed": obs,
                "confidence": rec["raw_confidence"],
                "segment_id": 0,
            }
        )
        if obs:
            ball_x_map[rec["frame_index"]] = float(rec["raw_x"])
            ball_xy_map[rec["frame_index"]] = (float(rec["raw_x"]), float(rec["raw_y"]))
    return raw_tracks, ball_x_map, ball_xy_map


def _maybe_emit_update(
    analyzer: StreamingSessionAnalyzer,
    event_callback: EventCallback | None,
) -> None:
    """Emit an analyzer update only when its state has changed."""
    if event_callback is None:
        return
    update = analyzer.poll_updates()
    if update["changed"]:
        event_callback(update)


def _record_ball_xy(
    det: FrameDetections,
    ball_min_conf: float,
    ball_xy_map: dict[int, tuple[float, float]],
) -> None:
    """Record the highest-confidence in-frame ball above the threshold."""
    def _inside(x: float, y: float) -> bool:
        return det.frame_width is None or (
            0 <= x < det.frame_width and 0 <= y < det.frame_height
        )

    candidates = [
        d
        for d in det.detections
        if d.label == "tennis_ball"
        and d.confidence >= ball_min_conf
        and _inside(d.x, d.y)
    ]
    best = max(candidates, key=lambda d: d.confidence, default=None)
    if best is not None:
        ball_xy_map[det.frame_index] = (float(best.x), float(best.y))


def _run_zero_player_pose_fallback(
    video_path: str | Path,
    pose_estimator: Any,
    frames: list[FrameDetections],
    fps: float,
    *,
    max_frames: int | None,
    cancellation_check: CancellationCheck | None,
    analyzer: StreamingSessionAnalyzer,
    poses: dict[int, PoseFrame],
    measured_pose_frames: set[int],
) -> float:
    """Revisit frames for pose estimation when no player was detected."""
    all_indices = {f.frame_index for f in frames}
    reader = VideoReader(video_path)
    t_start = time.perf_counter()
    try:
        for idx, frame_bgr in reader.sparse_frames(all_indices, max_frames=max_frames):
            _check_cancelled(cancellation_check)
            if frame_bgr is None:
                continue
            pose = pose_estimator.predict(frame_bgr, frame_index=idx, fps=fps)
            if pose is not None and pose.landmarks:
                poses[idx] = pose
                measured_pose_frames.add(idx)
                analyzer.attach_pose(idx, pose)
    finally:
        reader.close()
    return time.perf_counter() - t_start


def _backfill_contact_poses(
    video_path: str | Path,
    pose_estimator: Any,
    frames_list: list[FrameDetections],
    fps: float,
    *,
    contact_cfg: ContactConfig,
    max_frames: int | None,
    cancellation_check: CancellationCheck | None,
    analyzer: StreamingSessionAnalyzer,
    poses: dict[int, PoseFrame],
    measured_pose_frames: set[int],
) -> tuple[int, float]:
    """Run exact Pose estimation on detected contact frames skipped by pose_stride."""
    if not frames_list or pose_estimator is None:
        return 0, 0.0
    full_tuple = tuple(frames_list)
    raw_tracks, _, _ = _build_raw_tracks(full_tuple)
    contact_events = detect_contacts(full_tuple, raw_tracks, contact_cfg)["events"]
    missing_contacts = {
        int(e["frame_index"])
        for e in contact_events
        if int(e["frame_index"]) not in measured_pose_frames
    }
    if not missing_contacts:
        return 0, 0.0

    predict_fn = getattr(pose_estimator, "predict_image", None) or pose_estimator.predict
    backfilled = 0
    reader = VideoReader(video_path)
    t_start = time.perf_counter()
    try:
        for idx, frame_bgr in reader.sparse_frames(missing_contacts, max_frames=max_frames):
            _check_cancelled(cancellation_check)
            if frame_bgr is None:
                continue
            cand_pose = predict_fn(frame_bgr, frame_index=idx, fps=fps)
            backfilled += 1
            if cand_pose is not None and cand_pose.landmarks:
                poses[idx] = cand_pose
                measured_pose_frames.add(idx)
                analyzer.attach_pose(idx, cand_pose)
    finally:
        reader.close()
    return backfilled, time.perf_counter() - t_start


def _run_cached_scan(
    video_path: str | Path,
    detection_cache: str | Path,
    pose_estimator: Any,
    settings: AppSettings,
    fps: float,
    *,
    max_frames: int | None,
    cancellation_check: CancellationCheck | None,
    progress_callback: ProgressCallback | None,
    event_callback: EventCallback | None,
    event_poll_interval: int,
    analyzer: StreamingSessionAnalyzer,
    poses: dict[int, PoseFrame],
    measured_pose_frames: set[int],
    ball_xy_map: dict[int, tuple[float, float]],
    ball_min_conf: float,
    frame_emitter: _LiveFrameEmitter | None = None,
) -> tuple[list[FrameDetections], int, float]:
    """Load cached detections and estimate pose on player frames."""
    cached = load_detection_cache(detection_cache)
    if max_frames is not None:
        cached = cached[:max_frames]
    frames_list = list(cached)
    player_indices = {
        f.frame_index for f in frames_list if f.has_class(settings.player_class)
    }
    player_frames_seen = len(player_indices)
    pose_stride = max(1, int(getattr(settings, "pose_stride", 1)))
    first_player_idx = min(player_indices) if player_indices else None
    sampled_player_indices = (
        player_indices
        if pose_stride == 1
        else {
            idx
            for idx in player_indices
            if idx % pose_stride == 0 or idx == first_player_idx
        }
    )
    pose_time_s = 0.0
    total = len(frames_list)
    last_pose: PoseFrame | None = None

    if player_indices:
        reader = VideoReader(video_path)
        try:
            # Decode only sampled player frames while feeding every cached detection in order.
            sparse_iter = iter(reader.sparse_frames(sampled_player_indices, max_frames=max_frames))
            next_sparse = next(sparse_iter, None)
            for i, det in enumerate(frames_list):
                _check_cancelled(cancellation_check)
                pose: PoseFrame | None = None
                if det.frame_index in sampled_player_indices:
                    while next_sparse is not None and next_sparse[0] < det.frame_index:
                        next_sparse = next(sparse_iter, None)
                    if next_sparse is not None and next_sparse[0] == det.frame_index:
                        _, frame_bgr = next_sparse
                        next_sparse = next(sparse_iter, None)
                        if frame_bgr is not None:
                            t_p0 = time.perf_counter()
                            cand_pose = pose_estimator.predict(
                                frame_bgr, frame_index=det.frame_index, fps=fps
                            )
                            pose_time_s += time.perf_counter() - t_p0
                            if cand_pose is not None and cand_pose.landmarks:
                                poses[det.frame_index] = cand_pose
                                measured_pose_frames.add(det.frame_index)
                                last_pose = cand_pose
                                pose = cand_pose
                elif det.frame_index in player_indices and last_pose is not None:
                    poses[det.frame_index] = last_pose
                _record_ball_xy(det, ball_min_conf, ball_xy_map)
                if frame_emitter is not None:
                    frame_emitter.push(
                        det.frame_index,
                        ball_xy_map.get(det.frame_index),
                        poses.get(det.frame_index),
                    )
                analyzer.ingest(det, pose)
                if (det.frame_index + 1) % event_poll_interval == 0:
                    _maybe_emit_update(analyzer, event_callback)
                if i == 0 or (i + 1) % 10 == 0 or (i + 1) == total:
                    _notify(
                        progress_callback,
                        "analysis",
                        i + 1,
                        max(total, 1),
                        f"Loaded cached detections ({i + 1}/{total})",
                    )
        finally:
            reader.close()
    else:
        for det in frames_list:
            _check_cancelled(cancellation_check)
            _record_ball_xy(det, ball_min_conf, ball_xy_map)
            if frame_emitter is not None:
                frame_emitter.push(det.frame_index, ball_xy_map.get(det.frame_index), None)
            analyzer.ingest(det, None)
            if (det.frame_index + 1) % event_poll_interval == 0:
                _maybe_emit_update(analyzer, event_callback)
        _notify(
            progress_callback,
            "analysis",
            max(total, 1),
            max(total, 1),
            "Loaded cached detections",
        )

    if frame_emitter is not None:
        frame_emitter.flush()
    return frames_list, player_frames_seen, pose_time_s


def _run_live_scan(
    video_path: str | Path,
    detector: Any,
    pose_estimator: Any,
    settings: AppSettings,
    fps: float,
    frame_count: int,
    *,
    max_frames: int | None,
    cancellation_check: CancellationCheck | None,
    progress_callback: ProgressCallback | None,
    event_callback: EventCallback | None,
    event_poll_interval: int,
    analyzer: StreamingSessionAnalyzer,
    poses: dict[int, PoseFrame],
    measured_pose_frames: set[int],
    ball_xy_map: dict[int, tuple[float, float]],
    ball_min_conf: float,
    video_reader: VideoReader | ProgressiveVideoReader | None = None,
    frame_emitter: _LiveFrameEmitter | None = None,
) -> tuple[list[FrameDetections], int, int, float]:
    """סריקת וידאו עם גלאי ו־Pose והעברת התוצאות למנתח בסדר הפריימים.

    מחזירה זיהויים, מספר עובדי הגלאי, מספר פריימים עם שחקנית וזמן Pose.
    עבודה מקבילית של הגלאי אינה משנה את סדר הזנת התוצאות למנתח הטמפורלי.
    """
    owns_reader = video_reader is None
    reader = VideoReader(video_path) if video_reader is None else video_reader
    total_target = (
        min(frame_count, max_frames)
        if max_frames and frame_count
        else (max_frames or frame_count or 0)
    )
    can_clone = callable(getattr(detector, "clone", None))
    worker_count = min(settings.detection_workers, 4) if can_clone else 1
    pose_stride = max(1, int(getattr(settings, "pose_stride", 1)))
    frames_list: list[FrameDetections] = []
    player_frames_seen = 0
    pose_time_s = 0.0
    last_polled_frame = -1
    last_pose: PoseFrame | None = None

    def _consume(idx: int, frame_bgr: Any, det: FrameDetections) -> None:
        """צריכת תוצאת זיהוי אחת, חישוב Pose לפי הצורך ושליחת עדכונים."""
        nonlocal player_frames_seen, pose_time_s, last_polled_frame, last_pose
        pose: PoseFrame | None = None
        # Pose מופעל כאן על פריים שבו הגלאי החזיר שחקנית, בהתאם ל־pose_stride.
        if det.has_class(settings.player_class):
            player_frames_seen += 1
            if pose_stride == 1 or idx % pose_stride == 0 or last_pose is None:
                _check_cancelled(cancellation_check)
                t_p0 = time.perf_counter()
                cand_pose = pose_estimator.predict(frame_bgr, frame_index=idx, fps=fps)
                pose_time_s += time.perf_counter() - t_p0
                if cand_pose is not None and cand_pose.landmarks:
                    poses[idx] = cand_pose
                    measured_pose_frames.add(idx)
                    last_pose = cand_pose
                    pose = cand_pose
            elif last_pose is not None:
                poses[idx] = last_pose
        frames_list.append(det)
        _record_ball_xy(det, ball_min_conf, ball_xy_map)
        if frame_emitter is not None:
            frame_emitter.push(idx, ball_xy_map.get(idx), poses.get(idx))
        analyzer.ingest(det, pose)
        if (idx + 1) % event_poll_interval == 0:
            _maybe_emit_update(analyzer, event_callback)
            last_polled_frame = idx
        if idx == 0 or (idx + 1) % 10 == 0 or (total_target and (idx + 1) == total_target):
            _notify(
                progress_callback,
                "analysis",
                idx + 1,
                max(total_target, idx + 1) if total_target > 0 else 0,
                f"Detecting frame {idx + 1}",
            )

    try:
        if worker_count == 1:
            _notify(progress_callback, "analysis", 0, total_target, "Preparing first frame")
            if getattr(detector, "supports_pipeline_overlap", False):
                # One detector request at a time; frames are read sequentially on the main thread
                # while detector.predict runs in the single worker thread (safe for ProgressiveVideoReader).
                with ThreadPoolExecutor(max_workers=1) as pool:
                    pending = None
                    for idx, frame in reader.frames(max_frames):
                        _check_cancelled(cancellation_check)
                        if pending is not None:
                            previous_idx, previous_frame, future = pending
                            det = future.result()
                            pending = (idx, frame, pool.submit(detector.predict, frame, idx))
                            _consume(previous_idx, previous_frame, det)
                        else:
                            pending = (idx, frame, pool.submit(detector.predict, frame, idx))
                    if pending is not None:
                        _check_cancelled(cancellation_check)
                        idx, frame, future = pending
                        _consume(idx, frame, future.result())
            else:
                for idx, frame in reader.frames(max_frames):
                    _check_cancelled(cancellation_check)
                    det = detector.predict(frame, idx)
                    _consume(idx, frame, det)
        else:
            clones = [detector.clone() for _ in range(worker_count)]
            batch_limit = min(worker_count * 4, 16)
            try:
                batch_futures: list[tuple[int, Any, Any]] = []

                def _drain_batch() -> None:
                    """איסוף תוצאות מקביליות בסדר המקורי והעברתן הלאה."""
                    nonlocal last_polled_frame
                    for b_i, (f_idx, f_bgr, fut) in enumerate(batch_futures):
                        _check_cancelled(cancellation_check)
                        # מחכים לתוצאת הפריים לפי סדר ההגשה, לא לפי סדר סיום הרשת.
                        det = fut.result()
                        _consume(f_idx, f_bgr, det)
                        batch_futures[b_i] = (f_idx, None, None)
                    last_idx = batch_futures[-1][0] if batch_futures else -1
                    batch_futures.clear()
                    if last_idx > last_polled_frame:
                        _maybe_emit_update(analyzer, event_callback)
                        last_polled_frame = last_idx

                with ThreadPoolExecutor(max_workers=worker_count) as pool:
                    for idx, frame in reader.frames(max_frames):
                        _check_cancelled(cancellation_check)
                        worker = clones[idx % worker_count]
                        batch_futures.append((idx, frame, pool.submit(worker.predict, frame, idx)))
                        if len(batch_futures) >= batch_limit:
                            _drain_batch()
                    if batch_futures:
                        _drain_batch()
            finally:
                for clone in clones:
                    if hasattr(clone, "close"):
                        clone.close()
    finally:
        if owns_reader:
            reader.close()

    if frame_emitter is not None:
        frame_emitter.flush()
    return frames_list, worker_count, player_frames_seen, pose_time_s


def _render_output_video(
    video_path: str | Path,
    output_video: str | Path,
    wall: WallHomography,
    settings: AppSettings,
    fps: float,
    total_frames: int,
    shots: list[dict[str, Any]],
    poses: dict[int, PoseFrame],
    ball_xy_map: dict[int, tuple[float, float]],
    *,
    unpaired_walls: Sequence[Mapping[str, Any]] = (),
    max_frames: int | None,
    progress_callback: ProgressCallback | None,
    cancellation_check: CancellationCheck | None,
) -> None:
    """Render a dashboard video from the collected events and overlays."""
    dashboard_size = int(settings.dashboard_size)
    writer = VideoWriter(output_video, fps, dashboard_size, dashboard_size, audio_source=video_path)
    render_reader = VideoReader(video_path)
    trail: list[tuple[int, tuple[float, float]]] = []
    contact_map = {s["contact_frame"]: s for s in shots}
    impact_map = {
        s["wall_impact_frame"]: s
        for s in shots
        if isinstance(s.get("wall_impact_frame"), int)
        and s["wall_impact_status"] == "paired"
    }
    _notify(
        progress_callback,
        "rendering",
        0,
        max(total_frames, 1),
        "Rendering dashboard video",
    )
    try:
        for idx, frame_bgr in render_reader.frames(max_frames):
            _check_cancelled(cancellation_check)
            advance_ball_trail(trail, idx, ball_xy_map.get(idx), (render_reader.width, render_reader.height))
            annotated = render_annotated_frame(
                frame_bgr,
                pose=poses.get(idx),
                wall=wall,
                shots=shots,
                trail=[point for _, point in trail],
                contact_map=contact_map,
                impact_map=impact_map,
                frame_index=idx,
                unpaired_walls=unpaired_walls,
            )
            dashboard = render_dashboard_frame(
                annotated,
                shots,
                idx,
                total_frames,
                fps,
                dashboard_size,
                unpaired_walls=unpaired_walls,
            )
            writer.write(dashboard)
            if idx == 0 or (idx + 1) % 30 == 0 or (idx + 1) == total_frames:
                _notify(
                    progress_callback,
                    "rendering",
                    idx + 1,
                    max(total_frames, 1),
                    f"Rendering frame {idx + 1}",
                )
    finally:
        render_reader.close()
        writer.close()


def render_video_from_artifacts(
    video_path: str | Path,
    calibration_path: str | Path,
    result_path: str | Path,
    overlay_path: str | Path,
    output_video: str | Path,
    settings: AppSettings,
    *,
    progress_callback: ProgressCallback | None = None,
    cancellation_check: CancellationCheck | None = None,
) -> Path:
    """Render annotated dashboard MP4 from saved session artifacts without re-running inference."""
    wall = WallHomography.from_json(calibration_path)
    result = json.loads(Path(result_path).read_text(encoding="utf-8"))
    shots = result.get("shots", [])
    unpaired_walls = result.get("debug", {}).get("unpaired_walls", [])
    fps = float(result.get("summary", {}).get("fps") or 0.0)

    poses: dict[int, PoseFrame] = {}
    ball_xy_map: dict[int, tuple[float, float]] = {}
    total_frames = 0
    overlay_file = Path(overlay_path)
    if overlay_file.exists():
        overlay_payload = json.loads(overlay_file.read_text(encoding="utf-8"))
        poses, ball_xy_map = poses_from_overlay_payload(overlay_payload)
        total_frames = int(overlay_payload.get("total_frames") or 0)
        if fps <= 0:
            fps = float(overlay_payload.get("fps") or 0.0)

    if fps <= 0 or total_frames <= 0:
        probe = VideoReader(video_path)
        try:
            if fps <= 0:
                fps = probe.fps
            if total_frames <= 0:
                total_frames = probe.frame_count
        finally:
            probe.close()

    target_video = Path(output_video)
    target_video.parent.mkdir(parents=True, exist_ok=True)
    _render_output_video(
        video_path,
        target_video,
        wall,
        settings,
        fps,
        total_frames,
        shots,
        poses,
        ball_xy_map,
        unpaired_walls=unpaired_walls,
        max_frames=None,
        progress_callback=progress_callback,
        cancellation_check=cancellation_check,
    )
    return target_video


def _wall_crop_box(wall: WallHomography, width: int, height: int) -> tuple[int, int, int, int]:
    """Return a square crop (x1, y1, x2, y2) of size min(width, height) centered on the wall."""
    xs = [float(p[0]) for p in wall.points]
    ys = [float(p[1]) for p in wall.points]
    side = min(int(width), int(height))
    cx = int((min(xs) + max(xs)) / 2.0)
    cy = int((min(ys) + max(ys)) / 2.0)
    x1 = max(0, min(int(width) - side, cx - side // 2))
    y1 = max(0, min(int(height) - side, cy - side // 2))
    return x1, y1, x1 + side, y1 + side


def _enrich_post_contact_wall_windows(
    video_path: str | Path,
    detector: Any,
    frames_list: list[FrameDetections],
    wall: WallHomography,
    settings: AppSettings,
    fps: float,
    width: int,
    height: int,
    *,
    contact_cfg: ContactConfig,
    wall_cfg: WallImpulseConfig,
    pairing_cfg: PairingConfig,
    distance: float,
    handedness: str,
    poses: dict[int, PoseFrame],
    measured_pose_frames: set[int] | None = None,
    ball_xy_map: dict[int, tuple[float, float]],
    max_frames: int | None,
    cancellation_check: CancellationCheck | None,
) -> tuple[StreamingSessionAnalyzer | None, int]:
    """Run targeted Wall-Crop detection inside post-contact flight windows when wall balls are missing."""
    if not frames_list or detector is None or not getattr(detector, "supports_threshold_override", False):
        return None, 0
    full_tuple = tuple(frames_list)
    raw_tracks, _, _ = _build_raw_tracks(full_tuple)
    contacts = [int(e["frame_index"]) for e in detect_contacts(full_tuple, raw_tracks, contact_cfg)["events"]]
    if not contacts:
        return None, 0

    lower, upper = flight_window_frames(fps, pairing_cfg)
    res_scale = (
        wall_cfg.reference_height_px / float(height)
        if wall_cfg.normalize_to_reference and height > 0 and max(width, height) >= 640
        else 1.0
    )
    n_frames = len(frames_list)
    padded_window: set[int] = set()
    wanted_indices: set[int] = set()

    def _in_wall_roi(x: float, y: float, w_px: float, h_px: float) -> bool:
        u, v = wall.image_to_wall((x, y))
        return (
            wall_cfg.min_u <= u <= wall_cfg.max_u
            and wall_cfg.min_v <= v <= wall_cfg.max_v
            and min(w_px, h_px) * res_scale <= wall_cfg.max_median_min_side_px
        )

    for ci, c_frame in enumerate(contacts):
        next_c = contacts[ci + 1] if ci + 1 < len(contacts) else n_frames
        w_lo = max(0, c_frame + lower)
        w_hi = min(n_frames - 1, c_frame + upper, next_c - 1)
        for f_idx in range(max(0, w_lo - 2), min(n_frames - 1, w_hi + 2) + 1):
            padded_window.add(f_idx)
            has_wall_ball = any(
                d.label == settings.ball_class
                and d.confidence >= settings.detector_confidence
                and _in_wall_roi(d.x, d.y, d.width, d.height)
                for d in frames_list[f_idx].detections
            )
            if not has_wall_ball:
                wanted_indices.add(f_idx)

    if not wanted_indices:
        return None, 0

    x1c, y1c, x2c, y2c = _wall_crop_box(wall, width, height)
    crop_balls: dict[int, Detection] = {}
    reader = VideoReader(video_path)
    try:
        for idx, frame_bgr in reader.sparse_frames(wanted_indices, max_frames=max_frames):
            _check_cancelled(cancellation_check)
            if frame_bgr is None:
                continue
            crop_det = detector.predict(
                frame_bgr[y1c:y2c, x1c:x2c],
                idx,
                threshold=settings.wall_crop_confidence,
            )
            valid = [
                Detection(
                    settings.ball_class,
                    max(float(d.confidence), settings.detector_confidence + 0.05),
                    float(d.x) + x1c,
                    float(d.y) + y1c,
                    float(d.width),
                    float(d.height),
                )
                for d in crop_det.detections
                if d.label == settings.ball_class
                and d.confidence >= settings.wall_crop_confidence
                and _in_wall_roi(float(d.x) + x1c, float(d.y) + y1c, float(d.width), float(d.height))
            ]
            if valid:
                # Choose highest original crop confidence
                raw_valid = [
                    d
                    for d in crop_det.detections
                    if d.label == settings.ball_class
                    and d.confidence >= settings.wall_crop_confidence
                    and _in_wall_roi(float(d.x) + x1c, float(d.y) + y1c, float(d.width), float(d.height))
                ]
                best_d = max(raw_valid, key=lambda d: d.confidence)
                mapped = Detection(
                    settings.ball_class,
                    max(float(best_d.confidence), settings.detector_confidence + 0.05),
                    float(best_d.x) + x1c,
                    float(best_d.y) + y1c,
                    float(best_d.width),
                    float(best_d.height),
                )
                crop_balls[idx] = mapped
                if idx not in ball_xy_map:
                    ball_xy_map[idx] = (mapped.x, mapped.y)
    finally:
        reader.close()

    if not crop_balls:
        return None, len(wanted_indices)

    rebuilt = StreamingSessionAnalyzer(
        wall=wall,
        fps=fps,
        wall_distance_m=distance,
        handedness=handedness,  # type: ignore[arg-type]
        contact_config=contact_cfg,
        wall_config=wall_cfg,
        pairing_config=pairing_cfg,
        max_window_frames=None,
    )
    for idx, ff in enumerate(frames_list):
        wall_ff: FrameDetections | None = None
        if idx in padded_window:
            full_in_wall = [
                d
                for d in ff.detections
                if d.label == settings.ball_class
                and d.confidence >= settings.detector_confidence
                and _in_wall_roi(d.x, d.y, d.width, d.height)
            ]
            if full_in_wall:
                best_full = max(full_in_wall, key=lambda d: d.confidence)
                wall_ff = FrameDetections(idx, width, height, (best_full,))
            elif idx in crop_balls:
                wall_ff = FrameDetections(idx, width, height, (crop_balls[idx],))
            else:
                non_ball = tuple(d for d in ff.detections if d.label != settings.ball_class)
                wall_ff = FrameDetections(idx, width, height, non_ball)
        measured_pose = (
            poses.get(idx)
            if (measured_pose_frames is None or idx in measured_pose_frames)
            else None
        )
        rebuilt.ingest(ff, measured_pose, wall_frame_detections=wall_ff)
    return rebuilt, len(wanted_indices)


def analyze_video(
    video_path: str | Path,
    detector: Any,
    pose_estimator: Any,
    wall: WallHomography,
    settings: AppSettings,
    wall_distance_m: float,
    handedness: str,
    output_json: str | Path,
    output_video: str | Path | None = None,
    max_frames: int | None = None,
    detection_cache: str | Path | None = None,
    reuse_detections: bool = False,
    *,
    output_overlay: str | Path | None = None,
    progress_callback: ProgressCallback | None = None,
    cancellation_check: CancellationCheck | None = None,
    performance_metrics: dict[str, Any] | None = None,
    event_callback: EventCallback | None = None,
    event_poll_interval: int = 16,
    video_reader: VideoReader | ProgressiveVideoReader | None = None,
    frame_callback: FrameCallback | None = None,
) -> dict[str, Any]:
    """ניתוח וידאו של סשן והפקת תוצאות JSON ותוצרים חזותיים לפי הצורך.

    מאמתים קלט וכיול, משתמשים במטמון זיהויים אם התבקש וזמין או מריצים
    גלאי, משלבים Pose ואירועים ומסיימים את המנתח. פרמטרים והקוד הנוכחיים
    אינם בהכרח זהים לגרסאות של ריצות מחקר היסטוריות.
    """
    distance = validate_player_wall_distance(wall_distance_m)
    if handedness not in {"right", "left"}:
        raise ValueError("handedness must be 'right' or 'left'")
    if type(event_poll_interval) is not int or event_poll_interval < 1:
        raise ValueError("event_poll_interval must be a positive integer")

    # סוגרים רק קורא שהפונקציה יצרה בעצמה; קורא שסופק מבחוץ נשאר באחריותו.
    owns_reader = video_reader is None
    probe = VideoReader(video_path) if video_reader is None else video_reader
    try:
        fps, width, height, frame_count = (
            probe.fps,
            probe.width,
            probe.height,
            probe.frame_count,
        )
    finally:
        if owns_reader:
            probe.close()
    wall.validate_for_frame(width, height)
    wall_quality = WallHomography.assess_points(wall.points, width, height)
    wall_coverage_ratio = float(wall_quality["coverage_ratio"])

    contact_cfg = ContactConfig(
        suppression=settings.contact_suppression,
        minimum_confidence=settings.detector_confidence,
    )
    adaptive_wall = bool(getattr(settings, "adaptive_wall_impulse", True))
    wall_cfg = WallImpulseConfig(
        minimum_confidence=settings.detector_confidence,
        normalize_to_reference=adaptive_wall,
        enable_2d_rebound_fallback=adaptive_wall,
    )
    pairing_cfg = PairingConfig()

    analyzer = StreamingSessionAnalyzer(
        wall=wall,
        fps=fps,
        wall_distance_m=distance,
        handedness=handedness,  # type: ignore[arg-type]
        contact_config=contact_cfg,
        wall_config=wall_cfg,
        pairing_config=pairing_cfg,
        max_window_frames=None,
    )

    timings = performance_metrics if performance_metrics is not None else {}
    t_analysis = time.perf_counter()

    poses: dict[int, PoseFrame] = {}
    measured_pose_frames: set[int] = set()
    ball_xy_map: dict[int, tuple[float, float]] = {}
    ball_min_conf = TrackerConfig(recovery_enabled=False).minimum_confidence
    pose_stride = max(1, int(getattr(settings, "pose_stride", 1)))
    target_total_frames = (
        min(frame_count, max_frames)
        if max_frames and frame_count
        else (max_frames or frame_count or 0)
    )
    frame_emitter = (
        _LiveFrameEmitter(
            frame_callback,
            fps=fps,
            width=width,
            height=height,
            total_frames=target_total_frames,
            wall=wall,
            batch_size=8 if reuse_detections else 3,
        )
        if frame_callback is not None
        else None
    )

    # שימוש חוזר בזיהויים חוסך קריאות גלאי, אך נבחר רק אם התבקש וקיים קובץ.
    cache_used = bool(
        reuse_detections and detection_cache and Path(detection_cache).is_file()
    )
    if cache_used:
        assert detection_cache is not None
        frames_list, player_frames_seen, pose_time_s = _run_cached_scan(
            video_path,
            detection_cache,
            pose_estimator,
            settings,
            fps,
            max_frames=max_frames,
            cancellation_check=cancellation_check,
            progress_callback=progress_callback,
            event_callback=event_callback,
            event_poll_interval=event_poll_interval,
            analyzer=analyzer,
            poses=poses,
            measured_pose_frames=measured_pose_frames,
            ball_xy_map=ball_xy_map,
            ball_min_conf=ball_min_conf,
            frame_emitter=frame_emitter,
        )
        det_workers = 1
    else:
        frames_list, det_workers, player_frames_seen, pose_time_s = _run_live_scan(
            video_path,
            detector,
            pose_estimator,
            settings,
            fps,
            frame_count,
            max_frames=max_frames,
            cancellation_check=cancellation_check,
            progress_callback=progress_callback,
            event_callback=event_callback,
            event_poll_interval=event_poll_interval,
            analyzer=analyzer,
            poses=poses,
            measured_pose_frames=measured_pose_frames,
            ball_xy_map=ball_xy_map,
            ball_min_conf=ball_min_conf,
            video_reader=video_reader,
            frame_emitter=frame_emitter,
        )

    # אם לא זוהתה שחקנית כלל, מנסים מסלול גיבוי של Pose על פריימי הווידאו.
    if player_frames_seen == 0 and len(frames_list) > 0:
        pose_time_s += _run_zero_player_pose_fallback(
            video_path,
            pose_estimator,
            frames_list,
            fps,
            max_frames=max_frames,
            cancellation_check=cancellation_check,
            analyzer=analyzer,
            poses=poses,
            measured_pose_frames=measured_pose_frames,
        )

    # כש־pose_stride > 1 משלימים Pose מדויק לכל פריימי המגע לפני סיווג החבטות ו־sequence coaching.
    pose_backfill_frames = 0
    if pose_stride > 1 and len(frames_list) > 0:
        pose_backfill_frames, backfill_s = _backfill_contact_poses(
            video_path,
            pose_estimator,
            frames_list,
            fps,
            contact_cfg=contact_cfg,
            max_frames=max_frames,
            cancellation_check=cancellation_check,
            analyzer=analyzer,
            poses=poses,
            measured_pose_frames=measured_pose_frames,
        )
        pose_time_s += backfill_s

    wall_crop_frames = 0
    if (
        bool(getattr(settings, "windowed_wall_crop", True))
        and wall_coverage_ratio < float(getattr(settings, "wall_crop_max_coverage", 0.42))
        and len(frames_list) > 0
    ):
        rebuilt_analyzer, wall_crop_frames = _enrich_post_contact_wall_windows(
            video_path,
            detector,
            frames_list,
            wall,
            settings,
            fps,
            width,
            height,
            contact_cfg=contact_cfg,
            wall_cfg=wall_cfg,
            pairing_cfg=pairing_cfg,
            distance=distance,
            handedness=handedness,
            poses=poses,
            measured_pose_frames=measured_pose_frames,
            ball_xy_map=ball_xy_map,
            max_frames=max_frames,
            cancellation_check=cancellation_check,
        )
        if rebuilt_analyzer is not None:
            analyzer = rebuilt_analyzer

    _maybe_emit_update(analyzer, event_callback)

    frames = tuple(frames_list)
    if detection_cache and max_frames is None and not cache_used:
        save_detection_cache(
            detection_cache,
            video_path=video_path,
            model_id=getattr(detector, "model_id", None),
            frames=frames,
        )

    # detection_ms is wall time outside Pose; overlapped inference is included in Pose time.
    total_analysis_s = max(time.perf_counter() - t_analysis, 0.0)
    timings["detection_ms"] = round(max(total_analysis_s - pose_time_s, 0.0) * 1000, 1)
    timings["pose_ms"] = round(pose_time_s * 1000, 1)
    timings["analysis_ms"] = round(total_analysis_s * 1000, 1)
    timings["_analyzed_frames"] = len(frames)
    timings["_detection_cache_used"] = cache_used
    timings["_pose_inferences"] = len(measured_pose_frames)
    timings["_pose_stride"] = pose_stride
    timings["_pose_backfill_frames"] = pose_backfill_frames
    timings["_detection_workers"] = det_workers
    timings["_wall_crop_frames"] = wall_crop_frames

    _check_cancelled(cancellation_check)
    t_events = time.perf_counter()
    _notify(progress_callback, "events", 0, 1, "Detecting strokes and wall impacts")

    result = analyzer.finalize(video_sha256=_file_sha256(video_path))

    # v3-E7: שחזור פגיעות קיר מאות אודיו בקירות מרוחקים בלבד (wall_coverage_ratio < 0.42).
    # אינו פועל כלל בסשן הביתי ומדלג בצורה רכה אם לסרטון אין פס קול.
    audio_wall_recovered = 0
    wall_max_cov = float(getattr(settings, "wall_crop_max_coverage", 0.42))
    if (
        bool(getattr(settings, "audio_wall_recovery", True))
        and wall_coverage_ratio < wall_max_cov
        and len(frames) > 0
    ):
        audio_cfg = AudioWallConfig(max_wall_coverage_ratio=wall_max_cov)
        pcm = extract_audio_pcm(video_path, sample_rate=audio_cfg.sample_rate)
        if pcm is not None:
            onset_z = compute_audio_onset_zscores(
                pcm,
                fps=fps,
                num_frames=len(frames),
                config=audio_cfg,
            )
            audio_wall_recovered = recover_wall_impacts_from_audio(
                result,
                onset_zscores=onset_z,
                fps=fps,
                wall=wall,
                wall_distance_m=distance,
                wall_coverage_ratio=wall_coverage_ratio,
                ball_xy_map=ball_xy_map,
                config=audio_cfg,
                pairing_config=pairing_cfg,
            )
    timings["_audio_wall_recovered"] = audio_wall_recovered
    shots = result["shots"]

    if output_overlay is not None:
        overlay_target = Path(output_overlay)
        overlay_target.parent.mkdir(parents=True, exist_ok=True)
        overlay_payload = build_overlay_payload(
            fps=fps,
            width=width,
            height=height,
            total_frames=len(frames),
            wall=wall,
            poses=poses,
            ball_xy_map=ball_xy_map,
        )
        overlay_tmp = overlay_target.with_suffix(".json.tmp")
        overlay_tmp.write_text(json.dumps(overlay_payload), encoding="utf-8")
        overlay_tmp.replace(overlay_target)

    target_json = Path(output_json)
    target_json.parent.mkdir(parents=True, exist_ok=True)
    target_json.write_text(json.dumps(result, indent=2), encoding="utf-8")
    timings["events_ms"] = round((time.perf_counter() - t_events) * 1000, 1)
    _notify(progress_callback, "events", 1, 1, "Metrics and events are ready")

    if output_video:
        t_render = time.perf_counter()
        try:
            _render_output_video(
                video_path,
                output_video,
                wall,
                settings,
                fps,
                len(frames),
                shots,
                poses,
                ball_xy_map,
                unpaired_walls=result.get("debug", {}).get("unpaired_walls", []),
                max_frames=max_frames,
                progress_callback=progress_callback,
                cancellation_check=cancellation_check,
            )
        finally:
            timings["render_ms"] = round((time.perf_counter() - t_render) * 1000, 1)

    _notify(progress_callback, "complete", 1, 1, "Analysis complete")
    return result
