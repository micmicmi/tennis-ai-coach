"""Unit tests for contact-wall event pairing, speed, stroke classification, and quality score."""

from __future__ import annotations

import pytest

from tennis_ai_coach.analytics import (
    PairingConfig,
    classify_stroke,
    classify_stroke_with_fallback,
    estimated_speed_kmh,
    flight_window_frames,
    heuristic_quality_score,
    match_pairs,
    pair_contacts_and_impacts,
)
from tennis_ai_coach.calibration import WallHomography
from tennis_ai_coach.pose import Landmark, PoseFrame


def _make_pose(
    left_x: float = 0.4,
    right_x: float = 0.6,
    *,
    width: int = 1000,
    height: int = 1000,
    left_vis: float = 0.9,
    right_vis: float = 0.9,
) -> PoseFrame:
    return PoseFrame(
        frame_index=10,
        timestamp_ms=333,
        frame_width=width,
        frame_height=height,
        landmarks={
            "left_shoulder": Landmark(x=left_x, y=0.3, z=0.0, visibility=left_vis),
            "right_shoulder": Landmark(x=right_x, y=0.3, z=0.0, visibility=right_vis),
        },
    )


def _make_wall() -> WallHomography:
    return WallHomography([[100, 100], [500, 100], [500, 500], [100, 500]], (1000, 1000))


def test_pairing_config_validation() -> None:
    with pytest.raises(ValueError, match="min_flight_seconds"):
        PairingConfig(min_flight_seconds=0.0)
    with pytest.raises(ValueError, match="max_flight_seconds"):
        PairingConfig(min_flight_seconds=0.5, max_flight_seconds=0.4)
    with pytest.raises(ValueError, match="min_gap_frames"):
        PairingConfig(min_gap_frames=0)
    with pytest.raises(ValueError, match="max_speed_kmh"):
        PairingConfig(max_speed_kmh=-10.0)
    with pytest.raises(ValueError, match="shoulder_min_visibility"):
        PairingConfig(shoulder_min_visibility=1.2)
    with pytest.raises(ValueError, match="min_shoulder_width_px"):
        PairingConfig(min_shoulder_width_px=0.0)
    with pytest.raises(ValueError, match="stroke_margin_ratio"):
        PairingConfig(stroke_margin_ratio=-0.1)


def test_flight_window_frames_uses_min_gap_floor_and_fps() -> None:
    assert flight_window_frames(30.0) == (6, 45)
    assert flight_window_frames(15.0) == (4, 22)
    with pytest.raises(ValueError, match="fps"):
        flight_window_frames(0.0)


def test_estimated_speed_kmh_and_physical_guards() -> None:
    # 4m in 0.5s (15 frames at 30 fps) = 8 m/s = 28.8 km/h
    assert estimated_speed_kmh(100, 115, fps=30.0, wall_distance_m=4.0, inside_wall=True) == 28.8
    # Outside calibrated wall -> None
    assert estimated_speed_kmh(100, 115, fps=30.0, wall_distance_m=4.0, inside_wall=False) is None
    # Unrealistic >= 250 km/h (e.g., 6m in 1/30s = 648 km/h) -> None
    assert estimated_speed_kmh(100, 101, fps=30.0, wall_distance_m=6.0, inside_wall=True) is None
    # Non-positive delta -> None
    assert estimated_speed_kmh(100, 100, fps=30.0, wall_distance_m=4.0, inside_wall=True) is None
    with pytest.raises(ValueError, match="distance"):
        estimated_speed_kmh(100, 115, fps=30.0, wall_distance_m=1.0, inside_wall=True)


def test_classify_stroke_right_left_and_abstentions() -> None:
    pose = _make_pose(0.4, 0.6)  # midpoint=500, width=200
    right_fh = classify_stroke(560.0, pose, handedness="right")  # dx = +0.30
    assert right_fh == {"stroke": "forehand", "confidence": 0.3, "normalized_offset": 0.3, "reason": None}

    right_bh = classify_stroke(300.0, pose, handedness="right")  # dx = -1.0
    assert right_bh == {"stroke": "backhand", "confidence": 1.0, "normalized_offset": -1.0, "reason": None}

    left_fh = classify_stroke(300.0, pose, handedness="left")
    assert left_fh["stroke"] == "forehand" and left_fh["confidence"] == 1.0

    # Ambiguous near center |dx| < 0.15
    center = classify_stroke(520.0, pose)  # dx = +0.10
    assert center["stroke"] == "unknown" and center["confidence"] == 0.0 and center["reason"] == "ambiguous_center_offset"

    # Low visibility shoulder
    low_vis = classify_stroke(700.0, _make_pose(0.4, 0.6, right_vis=0.60))
    assert low_vis["stroke"] == "unknown" and low_vis["reason"] == "low_shoulder_visibility"

    # Narrow shoulders < 5 px
    narrow = classify_stroke(700.0, _make_pose(0.5, 0.502))  # width=2px
    assert narrow["stroke"] == "unknown" and narrow["reason"] == "narrow_shoulders"

    # Missing ball or pose
    assert classify_stroke(None, pose)["reason"] == "missing_ball_x"
    assert classify_stroke(600.0, None)["reason"] == "missing_pose"

    with pytest.raises(ValueError, match="handedness"):
        classify_stroke(600.0, pose, handedness="center")


def test_heuristic_quality_score_paired_and_unpaired() -> None:
    assert heuristic_quality_score(contact_score=0.8, wall_score=0.6, side_confidence=0.5, paired=True) == round(
        0.45 * 0.8 + 0.35 * 0.6 + 0.20 * 0.5, 3
    )
    assert heuristic_quality_score(contact_score=0.8, side_confidence=0.5, paired=False) == round(
        0.65 * 0.8 + 0.35 * 0.5, 3
    )
    with pytest.raises(ValueError, match="wall_score"):
        heuristic_quality_score(contact_score=0.8, side_confidence=0.5, paired=True)
    with pytest.raises(ValueError, match="contact_score"):
        heuristic_quality_score(contact_score=1.5, side_confidence=0.5, paired=False)


def test_pair_contacts_and_impacts_latest_unused_and_floor_guard() -> None:
    wall = _make_wall()
    # At 30 fps window is [6, 45].
    # c=10, c=25, w=40 -> picks latest unused contact c=25 (gap 15).
    # w=55 -> cannot reuse c=25; would see c=10 (gap 45 <= 45) EXCEPT floor=18 is strictly between 10 and 55 -> unpaired_wall!
    # c=100 has no wall; w=200 has no contact; w=230 is outside homography ([600, 200]) paired with c=215 -> speed is None.
    result = pair_contacts_and_impacts(
        contact_events=[
            {"frame_index": 10, "contact_score": 0.9},
            {"frame_index": 25, "contact_score": 0.8},
            {"frame_index": 100, "contact_score": 0.7},
            {"frame_index": 215, "contact_score": 0.85},
        ],
        wall_events=[
            {"frame_index": 40, "x": 300.0, "y": 300.0, "confidence": 0.95},
            {"frame_index": 55, "x": 300.0, "y": 300.0, "confidence": 0.9},
            {"frame_index": 200, "x": 300.0, "y": 300.0, "confidence": 0.8},
            {"frame_index": 230, "x": 600.0, "y": 300.0, "confidence": 0.88},
        ],
        floor_events=[{"frame_index": 18}],
        fps=30.0,
        wall=wall,
        wall_distance_m=4.0,
    )

    assert len(result["pairs"]) == 2
    first, second = result["pairs"]
    assert first["contact_frame"] == 25 and first["wall_frame"] == 40
    assert first["inside_wall"] is True
    assert first["estimated_speed_kmh"] == 28.8
    assert first["wall_uv"] == [0.5, 0.5]

    assert second["contact_frame"] == 215 and second["wall_frame"] == 230
    assert second["inside_wall"] is False
    assert second["estimated_speed_kmh"] is None

    unpaired_c = {item["contact_frame"] for item in result["unpaired_contacts"]}
    assert unpaired_c == {10, 100}

    unpaired_w = {item["wall_frame"]: item for item in result["unpaired_walls"]}
    assert set(unpaired_w) == {55, 200}
    assert unpaired_w[55]["reason"] == "floor_impact_between"
    assert unpaired_w[55]["blocking_floor_frames"] == [18]
    assert unpaired_w[200]["reason"] == "no_unused_contact_in_window"


def test_match_pairs_handles_crossed_intervals_and_tolerances() -> None:
    preds = [(20, 40), (10, 50), (300, 320)]
    refs = [(11, 51), (21, 39), (500, 520)]
    summary = match_pairs(preds, refs, contact_tolerance=2, wall_tolerance=2)

    assert summary["tp"] == 2
    assert summary["fp"] == 1
    assert summary["fn"] == 1
    assert summary["unmatched_predictions"] == [{"contact_frame": 300, "wall_frame": 320}]
    assert summary["unmatched_references"] == [{"contact_frame": 500, "wall_frame": 520}]


def test_classify_stroke_with_fallback_recovers_missing_pose_within_window() -> None:
    pose_valid = _make_pose(left_x=0.4, right_x=0.6)
    info, used_pose = classify_stroke_with_fallback(
        700.0,
        50,
        {48: pose_valid},
        handedness="right",
    )
    assert info["stroke"] == "forehand"
    assert info["reason"] is None
    assert used_pose is pose_valid

    # Beyond ±3 default window should remain unknown.
    info_far, used_far = classify_stroke_with_fallback(
        700.0,
        50,
        {54: pose_valid},
        handedness="right",
    )
    assert info_far["stroke"] == "unknown"
    assert info_far["reason"] == "missing_pose"
    assert used_far is None


def test_classify_stroke_with_fallback_recovers_narrow_shoulders() -> None:
    pose_narrow = _make_pose(left_x=0.500, right_x=0.502)  # 2 px width < 5 px
    pose_valid = _make_pose(left_x=0.4, right_x=0.6)
    info, used_pose = classify_stroke_with_fallback(
        300.0,
        20,
        {20: pose_narrow, 21: pose_valid},
        handedness="right",
    )
    assert info["stroke"] == "backhand"
    assert info["reason"] is None
    assert used_pose is pose_valid


def test_classify_stroke_with_fallback_does_not_override_ambiguous_center() -> None:
    pose_center = _make_pose(left_x=0.4, right_x=0.6)  # midpoint 500 px
    pose_shifted = _make_pose(left_x=0.2, right_x=0.4)  # midpoint 300 px
    info, used_pose = classify_stroke_with_fallback(
        505.0,
        30,
        {30: pose_center, 29: pose_shifted},
        handedness="right",
    )
    assert info["stroke"] == "unknown"
    assert info["reason"] == "ambiguous_center_offset"
    assert used_pose is pose_center


def test_classify_stroke_with_fallback_disabled_when_window_zero() -> None:
    pose_valid = _make_pose(left_x=0.4, right_x=0.6)
    cfg = PairingConfig(pose_fallback_window_frames=0)
    info, used_pose = classify_stroke_with_fallback(
        700.0,
        50,
        {49: pose_valid},
        handedness="right",
        config=cfg,
    )
    assert info["stroke"] == "unknown"
    assert info["reason"] == "missing_pose"
    assert used_pose is None
