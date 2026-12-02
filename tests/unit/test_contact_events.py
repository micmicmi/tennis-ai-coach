import pytest

from tennis_ai_coach.detection import Detection, FrameDetections
from tennis_ai_coach.events.contact import ContactConfig, detect_contacts, match_events


def fixture(distances):
    frames = tuple(FrameDetections(i, 1080, 1920, (
        Detection("tennis_racket", .9, 300, 300, 50, 100),
    )) for i in range(len(distances)))
    tracks = [{"frame_index": i, "x": 300 + distance, "y": 300,
               "observed": True, "segment_id": 1} for i, distance in enumerate(distances)]
    return frames, tracks


def test_transitive_group_can_span_more_than_window():
    frames, tracks = fixture([100, 10, 100, 20, 100, 15, 100])
    result = detect_contacts(frames, tracks, ContactConfig(grouping_frames=2, suppression="legacy"))
    assert [c["frame_index"] for c in result["candidates"]] == [1, 3, 5]
    assert result["events"] == [{"frame_index": 1, "distance_px": 10, "segment_id": 1,
                                  "contact_score": 1 - 10 / 120,
                                  "group_start": 1, "group_end": 5, "group_size": 3}]


def test_nms_suppression_avoids_transitive_chaining():
    frames, tracks = fixture([100, 10, 100, 20, 100, 15, 100])
    result = detect_contacts(frames, tracks, ContactConfig(grouping_frames=2))
    assert [e["frame_index"] for e in result["events"]] == [1, 5]
    assert result["events"][1]["group_start"] == 3
    with pytest.raises(ValueError):
        ContactConfig(suppression="unknown")


def test_predictions_and_segment_boundaries_do_not_create_contact():
    frames, tracks = fixture([100, 10, 100])
    tracks[1]["observed"] = False
    assert not detect_contacts(frames, tracks)["events"]
    tracks[1]["observed"] = True
    tracks[2]["segment_id"] = 2
    assert not detect_contacts(frames, tracks)["events"]


def test_large_gaps_and_missing_racket_do_not_create_contact():
    frames, tracks = fixture([100] * 15)
    for t in tracks:
        t["observed"] = t["frame_index"] in (0, 7, 14)
    tracks[7]["x"] = 310
    assert not detect_contacts(frames, tracks)["events"]
    frames, tracks = fixture([100, 10, 100])
    frames = (frames[0], FrameDetections(1, 1080, 1920), frames[2])
    assert not detect_contacts(frames, tracks)["events"]


def test_matching_maximizes_count_before_timing_accuracy():
    result = match_events([3, 5], [1, 4], 2)
    assert (result["tp"], result["fp"], result["fn"]) == (2, 0, 0)
    assert result["matches"][0]["reference"] == 1
    assert match_events([10, 12], [11], 1)["tp"] == 1


def test_empty_denominators_and_validation():
    assert match_events([], [], 3)["f1"] is None
    assert match_events([], [10], 3)["recall"] == 0
    assert match_events([10], [], 3)["precision"] == 0
    with pytest.raises(ValueError):
        match_events([1, 1], [], 3)
    with pytest.raises(ValueError):
        ContactConfig(distance_px=float("nan"))
    frames, tracks = fixture([100, 10, 100])
    with pytest.raises(ValueError):
        detect_contacts(frames, tracks[:-1])
