import json
from copy import deepcopy

import pytest

from scripts.report_pairing import ROOT, reference_pairs


def inputs():
    labels = json.loads((ROOT / "data/annotations/revisions/session01.annotations.r3.json").read_text(encoding="utf-8"))
    calibration = json.loads((ROOT / "data/calibration/session01.wall.v1.json").read_text(encoding="utf-8"))
    return labels, calibration


def test_manual_pairs_use_source_fps_distance_and_no_two_way_multiplier():
    result = reference_pairs(*inputs())
    rows = result["rows"]
    assert [(r["contact_frame"], r["wall_frame"]) for r in rows] == [
        (356, 374), (401, 415), (509, 525), (554, 579), (597, None)]
    assert rows[0]["flight_seconds"] == pytest.approx(.6)
    assert rows[0]["estimated_speed_kmh"] == pytest.approx(12)
    assert (result["minimum_gap_frames"], result["maximum_gap_frames"]) == (6, 45)


def test_outside_roi_pair_is_retained_without_invented_wall_coordinates():
    rows = reference_pairs(*inputs())["rows"]
    assert rows[1]["location_status"] == "outside_calibration"
    assert rows[1]["wall_uv"] is None
    assert rows[1]["estimated_speed_kmh"] == pytest.approx(2/(14/30)*3.6)
    assert rows[-1]["estimated_speed_kmh"] is None
    assert rows[-1]["flight_seconds"] is None


def test_uncertain_or_out_of_window_pair_never_gets_speed():
    labels, wall = inputs()
    uncertain = deepcopy(labels)
    uncertain["events"][1]["certainty"] = "uncertain"
    assert reference_pairs(uncertain, wall)["rows"][0]["estimated_speed_kmh"] is None
    labels["events"][1]["frame"] = 358
    assert reference_pairs(labels, wall)["rows"][0]["estimated_speed_kmh"] is None


def test_different_video_or_duplicate_wall_is_rejected():
    labels, wall = inputs()
    wall["video_sha256"] = "OTHER"
    with pytest.raises(ValueError, match="same video"):
        reference_pairs(labels, wall)
    labels, wall = inputs()
    labels["events"].append(deepcopy(labels["events"][1]))
    with pytest.raises(ValueError, match="duplicate"):
        reference_pairs(labels, wall)
