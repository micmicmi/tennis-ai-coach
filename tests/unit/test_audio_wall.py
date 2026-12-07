"""Unit tests for v3-E7 audio-peak wall-impact recovery."""

from __future__ import annotations

import numpy as np
import pytest

from tennis_ai_coach.calibration import WallHomography
from tennis_ai_coach.events.audio_wall import (
    AudioWallConfig,
    compute_audio_onset_zscores,
    recover_wall_impacts_from_audio,
)


def _make_wall() -> WallHomography:
    return WallHomography([[100, 100], [500, 100], [500, 500], [100, 500]], (1000, 1000))


def _make_result(shots: list[dict]) -> dict:
    return {
        "summary": {
            "total_strokes": len(shots),
            "paired_wall_impacts": sum(
                s.get("wall_impact_frame") is not None
                and s.get("wall_impact_status") != "not_detected"
                for s in shots
            ),
            "valid_wall_impacts": sum(s.get("wall_impact_status") == "paired" for s in shots),
            "forehands": sum(s.get("stroke_type") == "forehand" for s in shots),
            "backhands": sum(s.get("stroke_type") == "backhand" for s in shots),
            "peak_ball_speed_kmh": None,
            "average_ball_speed_kmh": None,
            "coaching_context": {},
        },
        "shots": shots,
        "debug": {
            "wall_impact_frames": [
                s["wall_impact_frame"]
                for s in shots
                if s.get("wall_impact_frame") is not None
            ],
            "unpaired_walls": [],
        },
    }


def test_audio_wall_config_validation() -> None:
    with pytest.raises(ValueError):
        AudioWallConfig(max_wall_coverage_ratio=1.5)
    with pytest.raises(ValueError):
        AudioWallConfig(z_threshold=0.0)
    with pytest.raises(ValueError):
        AudioWallConfig(min_flight_seconds=0.8, max_flight_seconds=0.5)
    with pytest.raises(ValueError):
        AudioWallConfig(min_contact_z=-0.5)
    with pytest.raises(ValueError):
        AudioWallConfig(max_wall_v=0.0)
    with pytest.raises(ValueError):
        AudioWallConfig(max_wall_v=1.2)


def test_compute_audio_onset_zscores_detects_percussive_impulse() -> None:
    sr = 16000
    fps = 30.0
    num_frames = 90  # 3 seconds
    rng = np.random.default_rng(42)
    pcm = (rng.normal(0.0, 0.002, size=int(sr * 3.0))).astype(np.float32)

    # Inject a crisp 20ms percussive click at frame 45 (t = 1.5s)
    t_idx = int(1.5 * sr)
    t_burst = np.arange(320) / float(sr)
    burst = 0.6 * np.sin(2.0 * np.pi * 1200.0 * t_burst) * np.exp(-t_burst / 0.005)
    pcm[t_idx : t_idx + len(burst)] += burst.astype(np.float32)

    z = compute_audio_onset_zscores(pcm, fps=fps, num_frames=num_frames)
    assert z.shape == (num_frames,)
    peak_frame = int(np.argmax(z))
    assert abs(peak_frame - 45) <= 1
    assert float(z[peak_frame]) >= 3.0


def test_recover_wall_impacts_skips_indoor_high_coverage() -> None:
    z = np.zeros(100, dtype=np.float64)
    z[42] = 6.0
    result = _make_result(
        [
            {
                "stroke_id": 1,
                "contact_frame": 30,
                "wall_impact_frame": None,
                "wall_impact_status": "not_detected",
                "stroke_type": "forehand",
                "ball_speed_kmh": None,
                "wall_x": None,
                "wall_y": None,
            }
        ]
    )
    recovered = recover_wall_impacts_from_audio(
        result,
        onset_zscores=z,
        fps=30.0,
        wall=_make_wall(),
        wall_distance_m=2.0,
        wall_coverage_ratio=0.45,  # indoor >= 0.42
    )
    assert recovered == 0
    assert result["shots"][0]["wall_impact_frame"] is None


def test_recover_wall_impacts_pairs_unpaired_shot_and_updates_summary() -> None:
    z = np.zeros(120, dtype=np.float64)
    z[31] = 3.2  # audible racket strike near contact frame 30
    z[42] = 4.5  # 12 frames after contact 30 = 0.40s at 30fps
    result = _make_result(
        [
            {
                "stroke_id": 1,
                "contact_frame": 30,
                "wall_impact_frame": None,
                "wall_impact_status": "not_detected",
                "stroke_type": "forehand",
                "ball_speed_kmh": None,
                "wall_x": None,
                "wall_y": None,
            },
            {
                "stroke_id": 2,
                "contact_frame": 80,
                "wall_impact_frame": 92,
                "wall_impact_status": "paired",
                "stroke_type": "backhand",
                "ball_speed_kmh": 40.0,
                "wall_x": 0.5,
                "wall_y": 0.5,
            },
        ]
    )
    # Provide a visual ball observation 1 frame away from frame 42 inside the wall
    ball_xy_map = {41: (300.0, 300.0)}
    recovered = recover_wall_impacts_from_audio(
        result,
        onset_zscores=z,
        fps=30.0,
        wall=_make_wall(),
        wall_distance_m=4.5,
        wall_coverage_ratio=0.30,
        ball_xy_map=ball_xy_map,
    )
    assert recovered == 1
    shot0 = result["shots"][0]
    assert shot0["wall_impact_frame"] == 42
    assert shot0["wall_impact_status"] == "paired"
    assert shot0["wall_impact_source"] == "audio_peak"
    assert shot0["ball_speed_kmh"] == pytest.approx(40.5, rel=0.05)
    assert shot0["wall_x"] == pytest.approx(0.5, abs=1e-4)
    assert shot0["wall_y"] == pytest.approx(0.5, abs=1e-4)
    assert result["summary"]["paired_wall_impacts"] == 2
    assert result["summary"]["valid_wall_impacts"] == 2
    assert len(result["debug"]["audio_wall_recoveries"]) == 1


def test_recover_wall_impacts_leaves_wall_xy_none_when_no_visual_ball() -> None:
    z = np.zeros(100, dtype=np.float64)
    z[31] = 2.8  # audible racket strike near contact frame 30
    z[42] = 5.0
    result = _make_result(
        [
            {
                "stroke_id": 1,
                "contact_frame": 30,
                "wall_impact_frame": None,
                "wall_impact_status": "not_detected",
                "stroke_type": "forehand",
                "ball_speed_kmh": None,
                "wall_x": None,
                "wall_y": None,
            }
        ]
    )
    recovered = recover_wall_impacts_from_audio(
        result,
        onset_zscores=z,
        fps=30.0,
        wall=_make_wall(),
        wall_distance_m=4.5,
        wall_coverage_ratio=0.25,
        ball_xy_map={},  # no visual ball anywhere
    )
    assert recovered == 1
    assert result["shots"][0]["wall_impact_frame"] == 42
    assert result["shots"][0]["wall_x"] is None
    assert result["shots"][0]["wall_y"] is None
    assert result["debug"]["audio_wall_recoveries"][0]["has_visual_xy"] is False


def test_guard_a_vetoes_descending_ball_after_false_contact() -> None:
    """Guard A: ball moving downward after contact (returning from wall) is vetoed."""
    z = np.zeros(120, dtype=np.float64)
    z[31] = 4.0  # even if there were noise near contact
    z[45] = 5.5  # strong audio peak in flight window (e.g. next racket hit)
    result = _make_result(
        [
            {
                "stroke_id": 1,
                "contact_frame": 30,
                "wall_impact_frame": None,
                "wall_impact_status": "not_detected",
                "stroke_type": "forehand",
                "ball_speed_kmh": None,
                "wall_x": None,
                "wall_y": None,
            }
        ]
    )
    # Ball descending (y increasing) right after frame 30
    descending_ball = {30: (300.0, 500.0), 31: (305.0, 525.0), 32: (310.0, 550.0), 33: (315.0, 575.0)}
    recovered = recover_wall_impacts_from_audio(
        result,
        onset_zscores=z,
        fps=30.0,
        wall=_make_wall(),
        wall_distance_m=4.5,
        wall_coverage_ratio=0.30,
        ball_xy_map=descending_ball,
    )
    assert recovered == 0
    assert result["shots"][0]["wall_impact_frame"] is None


def test_guard_a_allows_upward_ball_after_real_contact() -> None:
    """Guard A: ball moving upward toward the wall (y decreasing) passes."""
    z = np.zeros(120, dtype=np.float64)
    z[31] = 3.5
    z[45] = 5.5
    result = _make_result(
        [
            {
                "stroke_id": 1,
                "contact_frame": 30,
                "wall_impact_frame": None,
                "wall_impact_status": "not_detected",
                "stroke_type": "forehand",
                "ball_speed_kmh": None,
                "wall_x": None,
                "wall_y": None,
            }
        ]
    )
    upward_ball = {30: (300.0, 600.0), 31: (300.0, 560.0), 32: (300.0, 520.0), 33: (300.0, 480.0)}
    recovered = recover_wall_impacts_from_audio(
        result,
        onset_zscores=z,
        fps=30.0,
        wall=_make_wall(),
        wall_distance_m=4.5,
        wall_coverage_ratio=0.30,
        ball_xy_map=upward_ball,
    )
    assert recovered == 1
    assert result["shots"][0]["wall_impact_frame"] == 45


def test_guard_b_vetoes_silent_false_contact() -> None:
    """Guard B: contact with no local audio onset (z < min_contact_z) is vetoed."""
    z = np.zeros(120, dtype=np.float64)
    z[31] = 0.8  # below default min_contact_z=1.2
    z[45] = 5.5
    result = _make_result(
        [
            {
                "stroke_id": 1,
                "contact_frame": 30,
                "wall_impact_frame": None,
                "wall_impact_status": "not_detected",
                "stroke_type": "forehand",
                "ball_speed_kmh": None,
                "wall_x": None,
                "wall_y": None,
            }
        ]
    )
    recovered = recover_wall_impacts_from_audio(
        result,
        onset_zscores=z,
        fps=30.0,
        wall=_make_wall(),
        wall_distance_m=4.5,
        wall_coverage_ratio=0.30,
        ball_xy_map={},
    )
    assert recovered == 0
    assert result["shots"][0]["wall_impact_frame"] is None


def test_guard_c_rejects_lower_wall_margin_uv() -> None:
    """Guard C: visual ball near bottom edge of wall (v > 0.85) is not plotted on heatmap."""
    z = np.zeros(120, dtype=np.float64)
    z[31] = 3.5
    z[42] = 5.0
    result = _make_result(
        [
            {
                "stroke_id": 1,
                "contact_frame": 30,
                "wall_impact_frame": None,
                "wall_impact_status": "not_detected",
                "stroke_type": "forehand",
                "ball_speed_kmh": None,
                "wall_x": None,
                "wall_y": None,
            }
        ]
    )
    # Wall spans y in [100, 500]; y=480 -> v=0.95 (> max_wall_v=0.85)
    ball_xy_map = {42: (300.0, 480.0)}
    recovered = recover_wall_impacts_from_audio(
        result,
        onset_zscores=z,
        fps=30.0,
        wall=_make_wall(),
        wall_distance_m=4.5,
        wall_coverage_ratio=0.30,
        ball_xy_map=ball_xy_map,
    )
    assert recovered == 1
    assert result["shots"][0]["wall_impact_frame"] == 42
    assert result["shots"][0]["wall_x"] is None
    assert result["shots"][0]["wall_y"] is None
    assert result["debug"]["audio_wall_recoveries"][0]["has_visual_xy"] is False
