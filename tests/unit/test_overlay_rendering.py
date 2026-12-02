"""Unit tests for persistent event badges, pulse rings, and unpaired wall rendering."""

from __future__ import annotations

import numpy as np

from tennis_ai_coach.calibration import WallHomography
from tennis_ai_coach.reporting.overlay import (
    IMPACT_PULSE_FRAMES,
    advance_ball_trail,
    dashboard_events,
    draw_wall_impacts,
    render_annotated_frame,
    render_dashboard_frame,
)


def test_ball_trail_resets_on_reversal_jump_and_missing_observation() -> None:
    trail = []
    size = (1000, 1000)
    advance_ball_trail(trail, 0, (10, 10), size)
    advance_ball_trail(trail, 1, (20, 10), size)
    advance_ball_trail(trail, 2, (12, 10), size)
    assert trail == [(2, (12, 10))]
    advance_ball_trail(trail, 3, (500, 500), size)
    assert trail == [(3, (500, 500))]
    advance_ball_trail(trail, 4, None, size)
    advance_ball_trail(trail, 6, None, size)
    assert trail == []
    advance_ball_trail(trail, 7, (100, 100), size)
    advance_ball_trail(trail, 10, (101, 100), size)
    assert trail == [(10, (101, 100))]


def _wall() -> WallHomography:
    return WallHomography([[60, 120], [300, 120], [300, 360], [60, 360]], (360, 480))


def test_wall_and_contact_badges_persist_across_hold_window_and_avoid_collision() -> None:
    wall = _wall()
    shot1 = {
        "stroke_id": 1,
        "stroke_type": "forehand",
        "contact_frame": 5,
        "wall_impact_frame": 12,
        "wall_x": 0.5,
        "wall_y": 0.5,
        "ball_speed_kmh": 82.0,
        "wall_impact_status": "paired",
    }
    shot2 = {
        "stroke_id": 2,
        "stroke_type": "backhand",
        "contact_frame": 15,
        "wall_impact_frame": None,
        "wall_x": None,
        "wall_y": None,
        "ball_speed_kmh": None,
        "wall_impact_status": "not_detected",
    }
    blank = np.zeros((480, 360, 3), dtype=np.uint8)

    def _badge_rows(frame_idx: int, shots: list[dict]) -> tuple[bool, bool]:
        c_map = {int(s["contact_frame"]): s for s in shots if s.get("contact_frame") is not None}
        i_map = {int(s["wall_impact_frame"]): s for s in shots if s.get("wall_impact_frame") is not None}
        out = render_annotated_frame(
            blank,
            pose=None,
            wall=wall,
            shots=shots,
            trail=[],
            contact_map=c_map,
            impact_map=i_map,
            frame_index=frame_idx,
        )
        row0 = bool(np.any(out[18:52, 18:220] > 0))
        row1 = bool(np.any(out[60:94, 18:220] > 0))
        return row0, row1

    # Frame 5: CONTACT #1 appears on row 0
    assert _badge_rows(5, [shot1]) == (True, False)
    # Frame 10: CONTACT #1 persists on row 0
    assert _badge_rows(10, [shot1]) == (True, False)
    # Frame 12: WALL #1 replaces CONTACT #1 on row 0 without duplicating onto row 1
    assert _badge_rows(12, [shot1]) == (True, False)
    # Frame 15: WALL #1 (row 0) + new CONTACT #2 (row 1) stack cleanly
    assert _badge_rows(15, [shot1, shot2]) == (True, True)
    # Frame 24: WALL #1 expired (12+12=24), single-shot badge area is clean
    assert _badge_rows(24, [shot1]) == (False, False)
    # Frame 25: both WALL #1 and CONTACT #2 (15+10=25) expired
    assert _badge_rows(25, [shot1, shot2]) == (False, False)


def test_wall_impact_emits_expanding_pulse_ring_within_window_then_settles() -> None:
    wall = _wall()
    shot = {
        "stroke_id": 1,
        "contact_frame": 5,
        "wall_impact_frame": 12,
        "wall_x": 0.5,
        "wall_y": 0.5,
        "ball_speed_kmh": 82.0,
    }
    cx, cy = 180, 240
    yy, xx = np.ogrid[:480, :360]
    dist = np.hypot(xx - cx, yy - cy)
    # Band outside steady r=14 (+2px border) and inside max pulse radius
    annulus = (dist >= 17.5) & (dist <= 34.0)

    for frame_idx, expect_pulse in ((14, True), (20, True), (12 + IMPACT_PULSE_FRAMES + 2, False)):
        frame = np.zeros((480, 360, 3), dtype=np.uint8)
        draw_wall_impacts(frame, wall, [shot], frame_idx)
        has_pulse = bool(np.any(frame[annulus] > 0))
        assert has_pulse is expect_pulse


def test_dashboard_wall_placement_pulses_during_impact_window() -> None:
    shot = {
        "stroke_id": 1,
        "stroke_type": "forehand",
        "contact_frame": 5,
        "wall_impact_frame": 12,
        "wall_x": 0.5,
        "wall_y": 0.5,
        "ball_speed_kmh": 82.0,
        "wall_impact_status": "paired",
    }
    blank = np.zeros((480, 360, 3), dtype=np.uint8)
    dash_active = render_dashboard_frame(blank, [shot], frame_index=14, total_frames=30, fps=30.0, output_size=720)
    dash_settled = render_dashboard_frame(blank, [shot], frame_index=26, total_frames=30, fps=30.0, output_size=720)

    # Mini-wall region on bottom-right quadrant of 720x720 dashboard
    # video_h=480, header_h=38, row_bottom=480+129=609, graph_top=615, split=403
    wall_region_active = dash_active[620:712, 410:712]
    wall_region_settled = dash_settled[620:712, 410:712]
    assert not np.array_equal(wall_region_active, wall_region_settled)
    assert dashboard_events([shot], 14)[2] == [shot]


def test_unpaired_walls_render_secondary_markers_and_never_change_speed_metrics() -> None:
    wall = _wall()
    shots: list[dict] = []
    unpaired_walls = [
        {"wall_frame": 10, "wall_uv": [0.5, 0.5], "inside_wall": True},
        {"wall_frame": 11, "wall_uv": [1.4, 0.2], "inside_wall": False},
    ]

    assert dashboard_events(shots, 12) == ([], [], [], None)

    frame = np.zeros((480, 360, 3), dtype=np.uint8)
    draw_wall_impacts(frame, wall, shots, 12, unpaired_walls=unpaired_walls)
    # Valid unpaired wall at (0.5, 0.5) -> (180, 240)
    assert np.any(frame[220:260, 160:200] > 0)
    # Invalid inside_wall=False at u=1.4 -> ix=396 (clamped/outside image, and skipped)
    assert not np.any(frame[:, 330:] > 0)

    blank = np.zeros((480, 360, 3), dtype=np.uint8)
    annotated_active = render_annotated_frame(
        blank,
        pose=None,
        wall=wall,
        shots=shots,
        trail=[],
        contact_map={},
        impact_map={},
        frame_index=12,
        unpaired_walls=unpaired_walls,
    )
    assert np.any(annotated_active[18:52, 18:240] > 0)

    annotated_expired = render_annotated_frame(
        blank,
        pose=None,
        wall=wall,
        shots=shots,
        trail=[],
        contact_map={},
        impact_map={},
        frame_index=22,
        unpaired_walls=unpaired_walls,
    )
    assert not np.any(annotated_expired[18:52, 18:240] > 0)

    dash_with_unpaired = render_dashboard_frame(
        blank,
        shots,
        frame_index=12,
        total_frames=30,
        fps=30.0,
        output_size=720,
        unpaired_walls=unpaired_walls,
    )
    dash_without = render_dashboard_frame(
        blank,
        shots,
        frame_index=12,
        total_frames=30,
        fps=30.0,
        output_size=720,
        unpaired_walls=(),
    )
    # Speed history region (bottom-left) stays identical; placement mini-wall (bottom-right) differs
    assert np.array_equal(dash_with_unpaired[620:712, 10:395], dash_without[620:712, 10:395])
    assert not np.array_equal(dash_with_unpaired[620:712, 410:712], dash_without[620:712, 410:712])
