import importlib.util
from pathlib import Path

import pytest

pytest.importorskip("cv2")
ROOT = Path(__file__).resolve().parents[2]
SCRIPT = ROOT / "scripts/annotate_events.py"
SPEC = importlib.util.spec_from_file_location("annotate_events", SCRIPT)
assert SPEC and SPEC.loader
MODULE = importlib.util.module_from_spec(SPEC)
SPEC.loader.exec_module(MODULE)


def test_impact_pairs_with_latest_unpaired_contact() -> None:
    events = [MODULE.new_event([], "contact", 100, 30.0)]
    impact = MODULE.new_event(events, "wall_impact", 118, 30.0)
    assert impact["shot_id"] == events[0]["shot_id"]


def test_editor_limits_navigation_to_selected_segment(monkeypatch, tmp_path) -> None:
    import numpy as np

    payload = {"total_frames": 1032, "fps": 30.0, "events": [], "split": "train"}
    calibration = {"points": [[10, 10], [190, 10], [190, 190], [10, 190]],
                   "frame_width": 200, "frame_height": 200, "player_wall_distance_m": 3.0}
    monkeypatch.setattr(MODULE, "load_inputs", lambda *_: (
        tmp_path / "v.mp4", tmp_path / "truth.json", payload, calibration,
    ))
    decoded = []

    class Capture:
        def isOpened(self):
            return True

        def get(self, prop):
            if prop == MODULE.cv2.CAP_PROP_FRAME_COUNT:
                return 1032
            return 200

        def set(self, _prop, frame):
            decoded.append(frame)

        def read(self):
            return True, np.zeros((200, 200, 3), dtype=np.uint8)

        def release(self):
            pass

    monkeypatch.setattr(MODULE.cv2, "VideoCapture", lambda *_: Capture())
    monkeypatch.setattr(MODULE.cv2, "namedWindow", lambda *_: None)
    monkeypatch.setattr(MODULE.cv2, "setMouseCallback", lambda *_: None)
    monkeypatch.setattr(MODULE.cv2, "imshow", lambda *_: None)
    monkeypatch.setattr(MODULE.cv2, "destroyAllWindows", lambda: None)
    monkeypatch.setattr(MODULE.cv2, "getWindowProperty", lambda *_: 1)
    callbacks = {}

    def create_trackbar(_name, _window, initial, maximum, callback):
        callbacks["seek"] = callback
        assert initial == 0 and maximum == 488

    monkeypatch.setattr(MODULE.cv2, "createTrackbar", create_trackbar)
    monkeypatch.setattr(MODULE.cv2, "setTrackbarPos", lambda _n, _w, pos: callbacks["seek"](pos))
    keys = iter([ord("j"), ord("l"), ord("q")])
    monkeypatch.setattr(MODULE.cv2, "waitKeyEx", lambda *_: next(keys))
    MODULE.run("segment2", False, 543, None, frame_range=(543, 1031))
    assert decoded == [543, 543, 573]

    payload["events"] = [{"frame": 542}]
    with pytest.raises(ValueError, match="outside the annotation frame range"):
        MODULE.run("segment2", False, 543, None, frame_range=(543, 1031))


def test_duplicate_type_and_frame_is_rejected() -> None:
    first = MODULE.new_event([], "contact", 10, 30.0)
    second = dict(first, event_id="contact_0002")
    payload = {"events": [first, second], "total_frames": 100, "fps": 30.0}
    with pytest.raises(ValueError, match="Duplicate contact"):
        MODULE.validate_before_save(payload)


@pytest.mark.parametrize(
    ("key_code", "expected"),
    [
        (ord("x"), "x"),
        (ord("X"), "x"),
        (ord("ס"), "x"),
        (ord("c"), "c"),
        (ord("ב"), "c"),
        (ord("i"), "i"),
        (ord("ן"), "i"),
        (ord("s"), "s"),
        (ord("ד"), "s"),
        (ord("1"), "1"),
        (32, "space"),
        (9, "tab"),
        (2424832, "left"),
        (2555904, "right"),
    ],
)
def test_keyboard_mapping(key_code: int, expected: str) -> None:
    assert MODULE.canonical_key(key_code) == expected


def test_current_frame_event_is_used_when_selection_is_empty() -> None:
    event = MODULE.new_event([], "contact", 42, 30.0)
    assert MODULE.selected_or_current_event([event], None, 42) is event


def test_selected_event_must_belong_to_current_frame() -> None:
    first = MODULE.new_event([], "contact", 10, 30.0)
    second = MODULE.new_event([first], "contact", 20, 30.0)
    assert MODULE.selected_or_current_event([first, second], first["event_id"], 20) is second


def test_self_review_is_recorded_without_claiming_independence() -> None:
    payload = {"annotator": "מיכל", "notes": ""}
    MODULE.complete_review(payload, " מיכל ")
    assert payload["reviewed_by"] == "מיכל"
    assert payload["status"] == "reviewed"
    assert "not an independent review" in payload["notes"]


def test_empty_reviewer_is_rejected() -> None:
    with pytest.raises(ValueError, match="must not be empty"):
        MODULE.complete_review({"annotator": "מיכל"}, "  ")
