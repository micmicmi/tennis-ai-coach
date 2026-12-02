import pytest

from tennis_ai_coach.tracking.evaluation import evaluate_centers


def label(index, status="visible", x=0, y=0):
    return {"frame_index": index, "status": status, "x": x, "y": y,
            "strata": ["uniform"]}


def test_error_uses_source_pixels_and_common_denominator():
    labels = [label(0), label(1), label(2, "unlabelable", None, None)]
    tracks = [
        {"frame_index": 0, "raw_x": 3, "raw_y": 4, "x": 0, "y": 2, "observed": True},
        {"frame_index": 1, "raw_x": None, "raw_y": None, "x": 0, "y": 6, "observed": False},
        {"frame_index": 2},
    ]
    result = evaluate_centers(labels, tracks, 100, 100)["strata"]["uniform"]
    assert result["visible_frames"] == 2
    assert result["raw"]["mean_error_px"] == 5
    assert result["kalman"]["mean_error_px"] == 4
    assert result["paired_kalman"]["mean_error_px"] == 2
    assert result["raw_missing_on_visible"] == 1
    assert result["predictions_only"]["mean_error_px"] == 6


def test_pending_annotations_block_metric_publication():
    with pytest.raises(ValueError, match="Finish"):
        evaluate_centers([label(0, "pending", None, None)], [{"frame_index": 0}], 100, 100)


def test_empty_denominators_are_null():
    result = evaluate_centers([], [], 100, 100)["strata"]["uniform"]
    assert result["kalman"]["mean_error_px"] is None


def test_out_of_bounds_manual_center_is_rejected():
    with pytest.raises(ValueError, match="outside"):
        evaluate_centers([label(0, x=100)], [{"frame_index": 0}], 100, 100)
