from dataclasses import replace

import pytest

from tennis_ai_coach.calibration import WallHomography
from tennis_ai_coach.detection import Detection, FrameDetections
from tennis_ai_coach.events.wall_impact import (
    WallImpulseConfig,
    WallTurnConfig,
    detect_wall_impulses,
    detect_wall_turns,
)


def scene(ys=(120, 110, 100, 110, 120), x=100, side=10):
    frames = tuple(FrameDetections(i, 400, 200, (
        Detection("tennis_ball", .9, x, y, side, side),
    )) for i, y in enumerate(ys))
    tracks = [{"frame_index": i, "x": x, "y": y, "confidence": .9,
               "segment_id": 1, "observed": True} for i, y in enumerate(ys)]
    wall = WallHomography([[10, 10], [190, 10], [190, 190], [10, 190]], (400, 200))
    return frames, tracks, wall


def test_vertical_turn_selects_apex_and_records_displacements():
    result = detect_wall_turns(*scene())
    assert [e["frame_index"] for e in result["events"]] == [2]
    event = result["events"][0]
    assert (event["before_frame"], event["after_frame"]) == (0, 4)
    assert event["incoming_displacement_px"] == [0, -20]
    assert event["outgoing_displacement_px"] == [0, 20]
    assert 0 <= event["impact_score"] <= 1


def test_downward_then_upward_floor_turn_is_not_wall_rule():
    assert not detect_wall_turns(*scene((100, 110, 120, 110, 100)))["events"]


def test_cosine_is_independent_of_vertical_sign_but_not_proof_of_wall():
    inputs = scene((100, 110, 120, 110, 100))
    result = detect_wall_turns(*inputs, config=WallTurnConfig(direction_rule="cosine"))
    assert 2 in [c["frame_index"] for c in result["candidates"]]
    # Equal angles can span an apex; the unchanged grouping keeps the earliest tie.
    assert result["events"][0]["frame_index"] == 1
    assert result["events"][0]["direction_cosine"] == -1


def test_cosine_rejects_straight_motion_and_negligible_displacement():
    config = WallTurnConfig(direction_rule="cosine")
    for ys in ((100, 110, 120, 130, 140), (100, 101, 102, 101, 100)):
        assert not detect_wall_turns(*scene(ys), config=config)["events"]


def test_cosine_still_requires_observed_neighbors_in_same_segment():
    frames, tracks, wall = scene()
    for track in tracks:
        track["observed"] = track["frame_index"] == 2
    assert not detect_wall_turns(frames, tracks, wall,
                                 WallTurnConfig(direction_rule="cosine"))["events"]


def test_predictions_cannot_create_candidate():
    frames, tracks, wall = scene()
    tracks[2]["observed"] = False
    result = detect_wall_turns(frames, tracks, wall)
    assert 2 not in [c["frame_index"] for c in result["candidates"]]


def test_neighbors_do_not_cross_track_segment_boundary():
    frames, tracks, wall = scene()
    for i, track in enumerate(tracks):
        track["segment_id"] = (0 if i < 2 else 1 if i == 2 else 2)
    assert not detect_wall_turns(frames, tracks, wall)["events"]


def test_roi_ablation_changes_only_wall_margin():
    inputs = scene(x=195)
    assert not detect_wall_turns(*inputs)["events"]
    result = detect_wall_turns(*inputs, config=replace(WallTurnConfig(), wall_margin=.15))
    assert result["events"]


def test_large_near_camera_ball_is_rejected():
    assert not detect_wall_turns(*scene(side=61))["events"]


def test_box_must_belong_to_associated_observation_not_smoothed_point():
    frames, tracks, wall = scene()
    for track in tracks:
        track["observation_x"] = track["x"] + 20
        track["observation_y"] = track["y"]
    assert not detect_wall_turns(frames, tracks, wall)["events"]


@pytest.mark.parametrize("settings", [
    {"window_frames": 0}, {"grouping_frames": True}, {"wall_margin": float("nan")},
    {"minimum_confidence": 1.1}, {"maximum_box_side_px": float("inf")},
    {"maximum_cosine": float("nan")}, {"direction_rule": "auto"},
])
def test_invalid_settings_are_rejected(settings):
    with pytest.raises(ValueError):
        WallTurnConfig(**settings)


def impulse_scene(points=((90, 40, 32, 32), (95, 70, 32, 32), (100, 100, 32, 32),
                          (94, 112, 32, 32), (88, 124, 32, 32))):
    frames = tuple(FrameDetections(i, 400, 200, (
        Detection("tennis_ball", .9, x, y, w, h),
    )) for i, (x, y, w, h) in enumerate(points))
    tracks = [{"frame_index": i, "x": x, "y": y, "confidence": .9,
               "segment_id": 1, "observed": True} for i, (x, y, _, _) in enumerate(points)]
    wall = WallHomography([[10, 10], [190, 10], [190, 190], [10, 190]], (400, 200))
    return frames, tracks, wall


def test_wall_impulse_detects_downward_decelerating_wall_hit():
    result = detect_wall_impulses(*impulse_scene())
    assert [e["frame_index"] for e in result["events"]] == [2]
    assert result["events"][0]["dvy_px"] == pytest.approx(-18.0)


def test_wall_impulse_tolerates_single_frame_motion_blur_spike():
    pts = ((90, 40, 32, 32), (95, 70, 32, 32), (100, 100, 52, 63),
           (94, 112, 32, 32), (88, 124, 32, 32))
    result = detect_wall_impulses(*impulse_scene(pts))
    assert [e["frame_index"] for e in result["events"]] == [2]
    assert result["events"][0]["median_min_side_px"] == pytest.approx(32.0)


def test_wall_impulse_rejects_floor_bounce_below_wall_cutoff():
    # v=(180-10)/180 = 0.944 > 0.85 triggers floor rejection.
    pts = ((90, 120, 32, 32), (95, 150, 32, 32), (100, 180, 32, 32),
           (94, 175, 32, 32), (88, 170, 32, 32))
    result = detect_wall_impulses(*impulse_scene(pts))
    assert not result["events"]
    assert [e["frame_index"] for e in result["floor_rejections"]] == [2]


def test_wall_impulse_rejects_near_camera_preparation_and_racket_acceleration():
    prep = tuple((x, y, 56, 58) for x, y, _, _ in (
        (90, 40, 0, 0), (95, 70, 0, 0), (100, 100, 0, 0), (94, 112, 0, 0), (88, 124, 0, 0)
    ))
    assert not detect_wall_impulses(*impulse_scene(prep))["events"]
    racket = ((90, 96, 32, 32), (95, 98, 32, 32), (100, 100, 32, 32),
              (130, 70, 32, 32), (160, 40, 32, 32))
    racket_res = detect_wall_impulses(*impulse_scene(racket))
    assert not racket_res["events"]
    assert racket_res["rejections"]["racket_acceleration"] == 1


@pytest.mark.parametrize("settings", [
    {"window_frames": 0}, {"min_vertical_impulse_px": 0.0},
    {"max_median_min_side_px": 0.0}, {"min_v": 0.9, "max_v": 0.85},
    {"onset_snap_min_impulse_ratio": 0.0}, {"onset_snap_min_impulse_ratio": 1.1},
    {"onset_snap_min_impulse_ratio": float("nan")},
])
def test_invalid_wall_impulse_settings_raise(settings):
    with pytest.raises(ValueError):
        WallImpulseConfig(**settings)


def test_wall_impulse_snaps_back_when_previous_frame_meets_impulse_ratio_and_guards():
    # k=3: vy1=(100-40)/2=30, vy2=(120-100)/2=10 -> dvy=-20.0
    # k=2: vy1=(80-20)/2=30, vy2=(112-80)/2=16 -> dvy=-14.0 (ratio=0.70 >= 0.60)
    pts = (
        (100, 20, 30, 30),
        (100, 40, 30, 30),
        (100, 80, 28, 28),
        (100, 100, 30, 30),
        (100, 112, 30, 30),
        (100, 120, 30, 30),
    )
    res = detect_wall_impulses(*impulse_scene(pts))
    assert len(res["events"]) == 1
    assert res["events"][0]["frame_index"] == 2
    assert res["events"][0]["snapped_from_frame"] == 3

    baseline = detect_wall_impulses(
        *impulse_scene(pts),
        config=WallImpulseConfig(onset_snap_min_impulse_ratio=None),
    )
    assert [e["frame_index"] for e in baseline["events"]] == [3]
    assert "snapped_from_frame" not in baseline["events"][0]


def test_wall_impulse_does_not_snap_back_on_weak_shoulder_larger_box_or_cross_segment():
    # 1. Weak shoulder: k=2 dvy=-8.0 vs k=3 dvy=-20.0 -> ratio=0.40 < 0.60
    weak_pts = (
        (100, 32, 30, 30),
        (100, 40, 30, 30),
        (100, 80, 28, 28),
        (100, 100, 30, 30),
        (100, 112, 30, 30),
        (100, 120, 30, 30),
    )
    assert [e["frame_index"] for e in detect_wall_impulses(*impulse_scene(weak_pts))["events"]] == [3]

    # 2. Larger box at k-1 (34 > 30)
    larger_box_pts = (
        (100, 20, 30, 30),
        (100, 40, 30, 30),
        (100, 80, 34, 34),
        (100, 100, 30, 30),
        (100, 112, 30, 30),
        (100, 120, 30, 30),
    )
    assert [e["frame_index"] for e in detect_wall_impulses(*impulse_scene(larger_box_pts))["events"]] == [3]

    # 3. k-1 outside wall ROI (x=5 -> u < 0)
    outside_roi_pts = (
        (100, 20, 30, 30),
        (100, 40, 30, 30),
        (5, 80, 28, 28),
        (100, 100, 30, 30),
        (100, 112, 30, 30),
        (100, 120, 30, 30),
    )
    assert [e["frame_index"] for e in detect_wall_impulses(*impulse_scene(outside_roi_pts))["events"]] == [3]

    # 4. k-1 in different segment_id
    base_pts = (
        (100, 20, 30, 30),
        (100, 40, 30, 30),
        (100, 80, 28, 28),
        (100, 100, 30, 30),
        (100, 112, 30, 30),
        (100, 120, 30, 30),
    )
    frames, tracks, wall = impulse_scene(base_pts)
    for i, seg in enumerate((1, 2, 1, 2, 1, 2)):
        tracks[i]["segment_id"] = seg
    assert [e["frame_index"] for e in detect_wall_impulses(frames, tracks, wall)["events"]] == [3]


def test_wall_impulse_adaptive_60fps_720p_and_2d_rebound_fallback():
    # At 60fps, 720x1280 (vel_scale = (60/30)*(1920/1280) = 3.0):
    # Raw dvy = -2.0 px/frame fails unnormalized (-2.0 > -4.0), but normalized is -6.0 <= -4.0.
    pts_60fps = (
        (360, 400, 12, 12),
        (360, 404, 12, 12),
        (360, 408, 12, 12),
        (360, 410, 12, 12),
        (360, 412, 12, 12),
    )
    frames = tuple(
        FrameDetections(i, 720, 1280, (Detection("tennis_ball", 0.9, x, y, w, h),))
        for i, (x, y, w, h) in enumerate(pts_60fps)
    )
    tracks = [
        {"frame_index": i, "x": x, "y": y, "confidence": 0.9, "segment_id": 1, "observed": True}
        for i, (x, y, _, _) in enumerate(pts_60fps)
    ]
    wall = WallHomography([[100, 250], [620, 250], [620, 750], [100, 750]], (720, 1280))
    assert not detect_wall_impulses(frames, tracks, wall, WallImpulseConfig(), fps=60.0)["events"]
    adaptive = WallImpulseConfig(normalize_to_reference=True, enable_2d_rebound_fallback=True)
    res = detect_wall_impulses(frames, tracks, wall, adaptive, fps=60.0)
    assert [e["frame_index"] for e in res["events"]] == [2]

    # Pure horizontal wall rebound (dvy == 0, dvx reversal -> 2D fallback)
    pts_horiz = (
        (320, 420, 12, 12),
        (340, 420, 12, 12),
        (360, 420, 12, 12),
        (344, 420, 12, 12),
        (328, 420, 12, 12),
    )
    h_frames = tuple(
        FrameDetections(i, 1080, 1920, (Detection("tennis_ball", 0.9, x, y, w, h),))
        for i, (x, y, w, h) in enumerate(pts_horiz)
    )
    h_tracks = [
        {"frame_index": i, "x": x, "y": y, "confidence": 0.9, "segment_id": 1, "observed": True}
        for i, (x, y, _, _) in enumerate(pts_horiz)
    ]
    h_wall = WallHomography([[100, 200], [900, 200], [900, 1200], [100, 1200]], (1080, 1920))
    res_h = detect_wall_impulses(h_frames, h_tracks, h_wall, adaptive, fps=30.0)
    assert [e["frame_index"] for e in res_h["events"]] == [2]

    # Distant-camera 2D rebound (~4.0 px/frame >= 3.5) is caught when cosine <= 0.65,
    # whereas straight-line speed drop of ~4.0 px/frame (cosine > 0.65) stays rejected.
    assert WallImpulseConfig().min_2d_impulse_px == 3.5
    pts_distant = (
        (360.0, 420.0, 12, 12),
        (362.0, 420.0, 12, 12),
        (364.0, 420.0, 12, 12),
        (362.0, 420.0, 12, 12),
        (360.0, 420.0, 12, 12),
    )
    d_frames = tuple(
        FrameDetections(i, 1080, 1920, (Detection("tennis_ball", 0.9, x, y, w, h),))
        for i, (x, y, w, h) in enumerate(pts_distant)
    )
    d_tracks = [
        {"frame_index": i, "x": x, "y": y, "confidence": 0.9, "segment_id": 1, "observed": True}
        for i, (x, y, _, _) in enumerate(pts_distant)
    ]
    assert [e["frame_index"] for e in detect_wall_impulses(d_frames, d_tracks, h_wall, adaptive, fps=30.0)["events"]] == [2]

    pts_straight = (
        (360.0, 420.0, 12, 12),
        (365.0, 420.0, 12, 12),
        (370.0, 420.0, 12, 12),
        (371.0, 420.0, 12, 12),
        (372.0, 420.0, 12, 12),
    )
    s_frames = tuple(
        FrameDetections(i, 1080, 1920, (Detection("tennis_ball", 0.9, x, y, w, h),))
        for i, (x, y, w, h) in enumerate(pts_straight)
    )
    s_tracks = [
        {"frame_index": i, "x": x, "y": y, "confidence": 0.9, "segment_id": 1, "observed": True}
        for i, (x, y, _, _) in enumerate(pts_straight)
    ]
    assert not detect_wall_impulses(s_frames, s_tracks, h_wall, adaptive, fps=30.0)["events"]


def test_wall_impulse_landscape_webcam_uses_long_side_res_scale():
    # Landscape 640x360 webcam: ball box 12x12 and outgoing speed 9 px/frame.
    # Previously res_scale=1920/360=5.33 rejected this as large_near_camera_ball (12*5.33>45)
    # and racket_acceleration (9*5.33>40). With long_side=640, res_scale=3.0 -> passes cleanly.
    pts_landscape = (
        (320.0, 90.0, 12.0, 12.0),
        (320.0, 108.0, 12.0, 12.0),
        (320.0, 126.0, 12.0, 12.0),
        (320.0, 134.0, 12.0, 12.0),
        (320.0, 142.0, 12.0, 12.0),
    )
    frames = tuple(
        FrameDetections(i, 640, 360, (Detection("tennis_ball", 0.9, x, y, w, h),))
        for i, (x, y, w, h) in enumerate(pts_landscape)
    )
    tracks = [
        {"frame_index": i, "x": x, "y": y, "confidence": 0.9, "segment_id": 1, "observed": True}
        for i, (x, y, _, _) in enumerate(pts_landscape)
    ]
    wall = WallHomography([[80, 30], [560, 30], [560, 260], [80, 260]], (640, 360))
    adaptive = WallImpulseConfig(normalize_to_reference=True, enable_2d_rebound_fallback=True)
    res = detect_wall_impulses(frames, tracks, wall, adaptive, fps=30.0)
    assert [e["frame_index"] for e in res["events"]] == [2]

