"""Unit tests for Stage C2 sequence-based coaching analytics."""

from __future__ import annotations

from tennis_ai_coach.coaching.sequence import analyze_sequence_coaching


def _shot(
    frame: int,
    *,
    stroke: str = "forehand",
    speed: float | None = 30.0,
    wall_x: float | None = 0.5,
    wall_y: float | None = 0.5,
    knee: float | None = 145.0,
    elbow: float | None = 110.0,
    pose_source: str = "measured",
    min_vis: float = 0.8,
) -> dict:
    return {
        "contact_frame": frame,
        "stroke_type": stroke,
        "estimated_speed_kmh": speed,
        "wall_x": wall_x,
        "wall_y": wall_y,
        "pose_quality": {
            "source": pose_source,
            "coordinate_space": "image_2d",
            "min_visibility": min_vis,
        },
        "pose_metrics": {
            "left_knee_angle_deg": knee,
            "right_elbow_angle_deg": elbow,
        },
    }


def test_rally_segmentation_and_tempo() -> None:
    # 30 fps: rally 1 = frames 0, 30, 60, 90 (1.0s gaps); gap of 4.0s (120 frames); rally 2 = frames 210, 240
    shots = [_shot(f) for f in (0, 30, 60, 90, 210, 240)]
    out = analyze_sequence_coaching(shots, fps=30.0, rally_gap_sec=2.5)
    assert out["rally_count"] == 2
    assert out["longest_rally_shots"] == 4
    assert out["avg_rally_shots"] == 3.0
    assert out["tempo"]["status"] == "measured"
    assert out["tempo"]["median_gap_sec"] == 1.0
    assert out["tempo"]["tempo_cv"] == 0.0
    codes = [item["code"] for item in out["insights"]]
    assert "rally_streak" in codes
    assert "steady_rally_tempo" in codes


def test_placement_excludes_audio_only_none_coordinates() -> None:
    # 4 shots with audio-recovered speed but wall_x/wall_y = None must abstain from placement
    shots = [_shot(i * 30, wall_x=None, wall_y=None, speed=32.0) for i in range(4)]
    out = analyze_sequence_coaching(shots, fps=30.0)
    assert out["placement"]["status"] == "abstain"
    assert out["placement"]["visual_wall_hits"] == 0
    assert out["speed"]["paired_speed_count"] == 4


def test_pose_trend_detects_late_session_knee_rise_and_abstains_on_invalid_pose() -> None:
    # Early knees ~135, late knees ~155 (+20 deg)
    shots = [
        _shot(0, knee=134.0),
        _shot(30, knee=136.0),
        _shot(60, knee=154.0),
        _shot(90, knee=156.0),
    ]
    out = analyze_sequence_coaching(shots, fps=30.0)
    assert out["pose_trends"]["knee"]["status"] == "measured"
    assert out["pose_trends"]["knee"]["delta_deg"] == 20.0
    assert any(i["code"] == "late_session_knee_rise" for i in out["insights"])

    # Invalid pose visibility -> must abstain
    low_vis = [_shot(i * 30, min_vis=0.4) for i in range(4)]
    out_low = analyze_sequence_coaching(low_vis, fps=30.0)
    assert out_low["pose_trends"]["knee"]["status"] == "abstain"
    assert out_low["pose_trends"]["elbow"]["status"] == "abstain"


def test_empty_and_missing_fps_graceful() -> None:
    out = analyze_sequence_coaching([], fps=None)
    assert out["rally_count"] == 0
    assert out["longest_rally_shots"] == 0
    assert out["tempo"]["status"] == "abstain"
    assert out["placement"]["status"] == "abstain"
    assert out["insights"] == []


def test_ball_speed_kmh_field_populates_speed_stats() -> None:
    shots = [
        {"contact_frame": 0, "stroke_type": "forehand", "ball_speed_kmh": 28.0},
        {"contact_frame": 30, "stroke_type": "forehand", "ball_speed_kmh": 32.0},
        {"contact_frame": 60, "stroke_type": "backhand", "ball_speed_kmh": 24.0},
    ]
    out = analyze_sequence_coaching(shots, fps=30.0)
    assert out["speed"]["paired_speed_count"] == 3
    assert out["speed"]["avg_kmh"] == 28.0
    assert out["speed"]["forehand_avg_kmh"] == 30.0
    assert out["rallies"][0]["avg_speed_kmh"] == 28.0
