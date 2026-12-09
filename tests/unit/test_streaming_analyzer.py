"""Unit tests for StreamingSessionAnalyzer rolling-window event engine."""

from __future__ import annotations

import math
from typing import Any

import pytest

from tennis_ai_coach.analytics.pairing import (
    PairingConfig,
    classify_stroke,
    heuristic_quality_score,
    pair_contacts_and_impacts,
)
from tennis_ai_coach.calibration import WallHomography
from tennis_ai_coach.coaching.rules import summarize_coaching_context, technique_flags
from tennis_ai_coach.coaching.sequence import analyze_sequence_coaching
from tennis_ai_coach.detection import Detection, FrameDetections
from tennis_ai_coach.events.contact import ContactConfig, detect_contacts
from tennis_ai_coach.events.wall_impact import WallImpulseConfig, detect_wall_impulses
from tennis_ai_coach.pipeline import _build_raw_tracks
from tennis_ai_coach.pose import MIN_VISIBILITY, Landmark, PoseFrame, pose_metrics
from tennis_ai_coach.streaming import StreamingSessionAnalyzer


def _make_wall() -> WallHomography:
    return WallHomography([[100, 100], [500, 100], [500, 500], [100, 500]], (1000, 1000))


def _make_pose(frame_index: int, *, ball_side: str = "right") -> PoseFrame:
    # Shoulders at x=400 and x=600 (mid=500, width=200)
    return PoseFrame(
        frame_index=frame_index,
        timestamp_ms=int(frame_index * 1000 / 30.0),
        frame_width=1000,
        frame_height=1000,
        landmarks={
            "left_shoulder": Landmark(x=0.4, y=0.5, z=0.0, visibility=0.95),
            "right_shoulder": Landmark(x=0.6, y=0.5, z=0.0, visibility=0.95),
            "left_hip": Landmark(x=0.42, y=0.65, z=0.0, visibility=0.95),
            "right_hip": Landmark(x=0.58, y=0.65, z=0.0, visibility=0.95),
            "left_knee": Landmark(x=0.42, y=0.80, z=0.0, visibility=0.95),
            "right_knee": Landmark(x=0.58, y=0.80, z=0.0, visibility=0.95),
            "left_ankle": Landmark(x=0.42, y=0.95, z=0.0, visibility=0.95),
            "right_ankle": Landmark(x=0.58, y=0.95, z=0.0, visibility=0.95),
        },
    )


def _batch_reference(
    frames: tuple[FrameDetections, ...],
    poses: dict[int, PoseFrame],
    *,
    wall: WallHomography,
    fps: float,
    wall_distance_m: float,
    handedness: str,
    video_sha256: str | None = None,
) -> dict[str, Any]:
    raw_tracks, ball_x_map, _ = _build_raw_tracks(frames)
    contact_res = detect_contacts(frames, raw_tracks, ContactConfig())
    wall_res = detect_wall_impulses(frames, raw_tracks, wall, WallImpulseConfig())
    pairing_cfg = PairingConfig()
    pairing = pair_contacts_and_impacts(
        contact_events=contact_res["events"],
        wall_events=wall_res["events"],
        floor_events=wall_res.get("floor_rejections", []),
        fps=fps,
        wall=wall,
        wall_distance_m=wall_distance_m,
        config=pairing_cfg,
    )

    combined: list[tuple[int, bool, dict[str, Any]]] = []
    for item in pairing["pairs"]:
        combined.append((item["contact_frame"], True, item))
    for item in pairing["unpaired_contacts"]:
        combined.append((item["contact_frame"], False, item))
    combined.sort(key=lambda entry: entry[0])

    shots: list[dict[str, Any]] = []
    for stroke_id, (c_frame, is_paired, entry) in enumerate(combined, 1):
        pose_frame = poses.get(c_frame)
        stroke_info = classify_stroke(
            ball_x_map.get(c_frame),
            pose_frame,
            handedness=handedness,
            config=pairing_cfg,
        )
        metrics = pose_metrics(pose_frame) if pose_frame is not None else {}
        q_score = heuristic_quality_score(
            contact_score=entry["contact_score"],
            wall_score=entry["wall_score"] if is_paired else None,
            side_confidence=stroke_info["confidence"],
            paired=is_paired,
        )
        pose_quality = {
            "source": "measured" if pose_frame is not None else "missing",
            "coordinate_space": "image_2d",
            "min_visibility": MIN_VISIBILITY,
        }
        wall_uv = entry.get("wall_uv") if is_paired else None
        inside_wall = bool(entry.get("inside_wall", False)) if is_paired else False
        wall_frame = entry.get("wall_frame") if is_paired else None
        wall_status = (
            "paired"
            if is_paired and inside_wall
            else "outside_calibrated_wall"
            if is_paired
            else "not_detected"
        )
        shots.append(
            {
                "stroke_id": stroke_id,
                "contact_frame": c_frame,
                "wall_impact_frame": wall_frame,
                "stroke_type": stroke_info["stroke"],
                "stroke_confidence": stroke_info["confidence"],
                "stroke_offset": stroke_info["normalized_offset"],
                "stroke_reason": stroke_info["reason"],
                "ball_speed_kmh": entry.get("estimated_speed_kmh") if is_paired else None,
                "wall_x": wall_uv[0] if wall_uv else None,
                "wall_y": wall_uv[1] if wall_uv else None,
                "pose_metrics": metrics,
                "pose_quality": pose_quality,
                "quality_score": q_score,
                "confidence": q_score,
                "wall_impact_status": wall_status,
                "technique_flags": technique_flags(metrics, stroke_info["stroke"]),
            }
        )

    speeds = [
        float(s["ball_speed_kmh"])
        for s in shots
        if isinstance(s.get("ball_speed_kmh"), (int, float)) and 0 < s["ball_speed_kmh"] < 250
    ]
    return {
        "summary": {
            "video_sha256": video_sha256,
            "total_strokes": len(shots),
            "paired_wall_impacts": len(pairing["pairs"]),
            "valid_wall_impacts": sum(s["wall_impact_status"] == "paired" for s in shots),
            "forehands": sum(s["stroke_type"] == "forehand" for s in shots),
            "backhands": sum(s["stroke_type"] == "backhand" for s in shots),
            "peak_ball_speed_kmh": max(speeds) if speeds else None,
            "average_ball_speed_kmh": round(sum(speeds) / len(speeds), 2) if speeds else None,
            "fps": fps,
            "wall_distance_m": wall_distance_m,
            "handedness": handedness,
            "contact_suppression": ContactConfig().suppression,
            "coaching_context": summarize_coaching_context(shots),
            "sequence_coaching": analyze_sequence_coaching(shots, fps),
        },
        "shots": shots,
        "debug": {
            "contact_candidates": len(contact_res["candidates"]),
            "accepted_contact_frames": [e["frame_index"] for e in contact_res["events"]],
            "wall_impact_frames": [e["frame_index"] for e in wall_res["events"]],
            "floor_rejected_frames": [
                e["frame_index"] for e in wall_res.get("floor_rejections", [])
            ],
            "unpaired_walls": pairing["unpaired_walls"],
            "floor_blocked_attempts": pairing["floor_blocked_attempts"],
        },
    }


def _make_shot_frames(
    total_frames: int,
    shots_spec: list[tuple[int, int, float]],
) -> tuple[FrameDetections, ...]:
    """Build synthetic frames with contacts and wall impacts.

    shots_spec: list of (contact_frame, wall_frame, ball_x_at_contact)
    """
    per_frame: dict[int, list[Detection]] = {i: [] for i in range(total_frames)}
    for c_frame, w_frame, ball_x in shots_spec:
        # Contact local minimum at c_frame (large box so wall impulse rejects as near camera)
        for offset, dist in ((-1, 40.0), (0, 10.0), (1, 40.0)):
            f = c_frame + offset
            if 0 <= f < total_frames:
                per_frame[f].append(Detection("tennis_ball", 0.92, ball_x, 700.0, 60.0, 60.0))
                per_frame[f].append(
                    Detection("tennis_racket", 0.92, ball_x + dist, 700.0, 80.0, 80.0)
                )
        # Wall impulse at w_frame: downward then upward in y -> dvy < -4.0, inside wall ROI
        ys = {-2: 200.0, -1: 220.0, 0: 240.0, 1: 220.0, 2: 200.0}
        for offset, y_val in ys.items():
            f = w_frame + offset
            if 0 <= f < total_frames:
                per_frame[f].append(Detection("tennis_ball", 0.90, 300.0, y_val, 20.0, 20.0))

    return tuple(
        FrameDetections(i, 1000, 1000, tuple(per_frame[i])) for i in range(total_frames)
    )


def test_streaming_analyzer_matches_batch_pipeline_parity() -> None:
    wall = _make_wall()
    fps = 30.0
    wall_distance_m = 4.0
    handedness = "right"

    # Two shots separated by a long quiet gap (frames 6..48) so quiet-gap commit triggers
    frames = _make_shot_frames(
        75,
        [
            (4, 14, 700.0),   # forehand (ball_x=700 > shoulder_mid=500)
            (50, 60, 300.0),  # backhand (ball_x=300 < shoulder_mid=500)
        ],
    )
    poses = {4: _make_pose(4), 50: _make_pose(50)}

    analyzer = StreamingSessionAnalyzer(
        wall=wall,
        fps=fps,
        wall_distance_m=wall_distance_m,
        handedness=handedness,
    )
    committed_seen = False
    for frame in frames:
        analyzer.ingest(frame, poses.get(frame.frame_index))
        if frame.frame_index in (20, 45, 70):
            analyzer.poll_updates()
            if analyzer._committed_until > 0:
                committed_seen = True

    assert committed_seen, "Expected quiet-gap commit to advance _committed_until"

    stream_result = analyzer.finalize(video_sha256="abc")
    batch_result = _batch_reference(
        frames,
        poses,
        wall=wall,
        fps=fps,
        wall_distance_m=wall_distance_m,
        handedness=handedness,
        video_sha256="abc",
    )
    assert stream_result == batch_result


def test_streaming_analyzer_emits_incremental_added_updated_removed() -> None:
    wall = _make_wall()
    fps = 30.0
    frames = _make_shot_frames(21, [(4, 14, 700.0)])

    analyzer = StreamingSessionAnalyzer(
        wall=wall,
        fps=fps,
        wall_distance_m=4.0,
        handedness="right",
    )

    # Ingest 0..8 (contact at 4, wall at 14 not yet seen)
    for f in frames[:9]:
        analyzer.ingest(f, _make_pose(f.frame_index) if f.frame_index == 4 else None)

    u1 = analyzer.poll_updates()
    assert u1["changed"] is True
    assert u1["revision"] == 1
    assert u1["analyzed_frames"] == 9
    assert len(u1["live_events"]) == 1
    ev1 = u1["live_events"][0]
    assert ev1["action"] == "added"
    assert ev1["contact_frame"] == 4
    assert ev1["shot"]["wall_impact_frame"] is None

    # No-op poll without new frames
    u_noop = analyzer.poll_updates()
    assert u_noop["changed"] is False
    assert u_noop["live_events"] == []
    assert u_noop["revision"] == 1

    # Ingest 9..20 (wall impact at 14 arrives)
    for f in frames[9:]:
        analyzer.ingest(f, None)

    u2 = analyzer.poll_updates()
    assert u2["changed"] is True
    assert u2["revision"] == 2
    assert len(u2["live_events"]) == 1
    ev2 = u2["live_events"][0]
    assert ev2["action"] == "updated"
    assert ev2["contact_frame"] == 4
    assert ev2["shot"]["wall_impact_frame"] == 14
    assert ev2["shot"]["ball_speed_kmh"] is not None

    # Second sequence: weak contact at frame 5 (dist=90) superseded by stronger at frame 7 (dist=10)
    per_frame: dict[int, list[Detection]] = {i: [] for i in range(11)}
    # Frame 4,5,6 -> local min at 5 with dist=90
    for f, dist in ((4, 100.0), (5, 90.0), (6, 100.0)):
        per_frame[f].append(Detection("tennis_ball", 0.9, 600.0, 700.0, 60.0, 60.0))
        per_frame[f].append(Detection("tennis_racket", 0.9, 600.0 + dist, 700.0, 80.0, 80.0))
    # Frame 7,8 -> local min at 7 with dist=10 (since dist(6)=100, dist(7)=10, dist(8)=20)
    for f, dist in ((7, 10.0), (8, 20.0)):
        per_frame[f].append(Detection("tennis_ball", 0.9, 600.0, 700.0, 60.0, 60.0))
        per_frame[f].append(Detection("tennis_racket", 0.9, 600.0 + dist, 700.0, 80.0, 80.0))

    seq2 = tuple(FrameDetections(i, 1000, 1000, tuple(per_frame[i])) for i in range(11))
    analyzer2 = StreamingSessionAnalyzer(
        wall=wall,
        fps=fps,
        wall_distance_m=4.0,
        handedness="right",
    )
    for f in seq2[:7]:
        analyzer2.ingest(f, None)
    p1 = analyzer2.poll_updates()
    assert [(e["action"], e["contact_frame"]) for e in p1["live_events"]] == [("added", 5)]

    for f in seq2[7:]:
        analyzer2.ingest(f, None)
    p2 = analyzer2.poll_updates()
    actions = {(e["action"], e["contact_frame"]) for e in p2["live_events"]}
    assert actions == {("removed", 5), ("added", 7)}


def test_streaming_analyzer_bounded_hard_cap_over_500_frames() -> None:
    wall = _make_wall()
    # Periodic shots every 26 frames (> grouping_frames=25 so NMS keeps all,
    # yet <= grouping_frames+1 so no quiet-gap candidate-free window ever opens)
    shots_spec = [(c, c + 10, 700.0) for c in range(10, 480, 26)]
    frames = _make_shot_frames(500, shots_spec)

    analyzer = StreamingSessionAnalyzer(
        wall=wall,
        fps=30.0,
        wall_distance_m=4.0,
        handedness="right",
        max_window_frames=60,
    )
    for f in frames:
        analyzer.ingest(f, _make_pose(f.frame_index))
        if f.frame_index % 15 == 0:
            analyzer.poll_updates()
            assert len(analyzer._window_frames) <= 60 + analyzer._overlap

    assert analyzer._committed_until > 0
    result = analyzer.finalize()
    assert result["summary"]["total_strokes"] == len(shots_spec)
    assert [s["contact_frame"] for s in result["shots"]] == [c for c, _, _ in shots_spec]


def test_streaming_analyzer_validation_and_empty_stream() -> None:
    wall = _make_wall()

    with pytest.raises(ValueError):
        StreamingSessionAnalyzer(wall=wall, fps=0.0, wall_distance_m=4.0, handedness="right")
    with pytest.raises(ValueError):
        StreamingSessionAnalyzer(wall=wall, fps=math.nan, wall_distance_m=4.0, handedness="right")
    with pytest.raises(ValueError):
        StreamingSessionAnalyzer(wall=wall, fps=30.0, wall_distance_m=4.0, handedness="center")  # type: ignore[arg-type]
    with pytest.raises(ValueError):
        StreamingSessionAnalyzer(
            wall=wall, fps=30.0, wall_distance_m=4.0, handedness="right", max_window_frames=0
        )

    analyzer = StreamingSessionAnalyzer(
        wall=wall, fps=30.0, wall_distance_m=4.0, handedness="right"
    )
    with pytest.raises(ValueError):
        analyzer.ingest(FrameDetections(1, 1000, 1000, ()), None)

    for i in range(10):
        analyzer.ingest(FrameDetections(i, 1000, 1000, ()), None)

    poll = analyzer.poll_updates()
    assert poll["changed"] is True
    assert poll["revision"] == 1
    assert poll["live_summary"]["total_strokes"] == 0
    assert poll["live_events"] == []

    final = analyzer.finalize()
    assert final["shots"] == []
    assert final["summary"]["total_strokes"] == 0


def test_streaming_analyzer_attach_pose_updates_committed_and_active_shots() -> None:
    wall = _make_wall()
    frames = _make_shot_frames(75, [(4, 14, 700.0), (50, 60, 300.0)])
    analyzer = StreamingSessionAnalyzer(
        wall=wall, fps=30.0, wall_distance_m=4.0, handedness="right"
    )
    for f in frames:
        analyzer.ingest(f, None)
        if f.frame_index == 45:
            analyzer.poll_updates()

    assert analyzer._committed_until > 4
    with pytest.raises(ValueError):
        analyzer.attach_pose(-1, _make_pose(0))
    with pytest.raises(ValueError):
        analyzer.attach_pose(75, _make_pose(0))

    analyzer.attach_pose(4, _make_pose(4))
    analyzer.attach_pose(50, _make_pose(50))
    res = analyzer.finalize()
    assert [s["stroke_type"] for s in res["shots"]] == ["forehand", "backhand"]
    assert all(s["pose_quality"]["source"] == "measured" for s in res["shots"])


def test_streaming_analyzer_matches_batch_with_onset_snap_back() -> None:
    wall = _make_wall()
    fps = 30.0
    wall_distance_m = 4.0
    handedness = "right"

    frames = list(_make_shot_frames(75, [(4, 14, 700.0)]))
    per_frame: dict[int, list[Detection]] = {f.frame_index: list(f.detections) for f in frames}

    # Second contact at frame 50
    for offset, dist in ((-1, 40.0), (0, 10.0), (1, 40.0)):
        f = 50 + offset
        per_frame[f].append(Detection("tennis_ball", 0.92, 300.0, 700.0, 60.0, 60.0))
        per_frame[f].append(Detection("tennis_racket", 0.92, 300.0 + dist, 700.0, 80.0, 80.0))

    # Wall impulse around frame 61 that snaps back to frame 60 (window offset=58)
    # y relative to wall=[100..500]: y=[140, 180, 240, 280, 304, 320]
    # k=61 (idx 3): vy1=(280-180)/2=50, vy2=(320-280)/2=20 -> dvy=-30
    # k=60 (idx 2): vy1=(240-140)/2=50, vy2=(304-240)/2=32 -> dvy=-18 (ratio=0.60)
    snap_ys = [140.0, 180.0, 240.0, 280.0, 304.0, 320.0]
    for idx, y_val in enumerate(snap_ys):
        f = 58 + idx
        side = 28.0 if idx == 2 else 30.0
        per_frame[f].append(Detection("tennis_ball", 0.90, 300.0, y_val, side, side))

    all_frames = tuple(
        FrameDetections(i, 1000, 1000, tuple(per_frame[i])) for i in range(75)
    )
    poses = {4: _make_pose(4), 50: _make_pose(50)}

    analyzer = StreamingSessionAnalyzer(
        wall=wall,
        fps=fps,
        wall_distance_m=wall_distance_m,
        handedness=handedness,
    )
    for frame in all_frames:
        analyzer.ingest(frame, poses.get(frame.frame_index))
        if frame.frame_index in (20, 45, 70):
            analyzer.poll_updates()

    assert analyzer._committed_until > 14
    stream_result = analyzer.finalize(video_sha256="snap")
    batch_result = _batch_reference(
        all_frames,
        poses,
        wall=wall,
        fps=fps,
        wall_distance_m=wall_distance_m,
        handedness=handedness,
        video_sha256="snap",
    )
    assert stream_result == batch_result
    assert stream_result["shots"][1]["wall_impact_frame"] == 60
