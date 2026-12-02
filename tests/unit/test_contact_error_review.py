import json
import sys
from pathlib import Path

import pytest

ROOT = Path(__file__).resolve().parents[2]
sys.path.insert(0, str(ROOT))

from scripts.review_contact_errors import frame_evidence, run
from tennis_ai_coach.detection import Detection, FrameDetections


def test_review_reports_missing_input_without_claiming_ball_absence():
    frame = FrameDetections(401, 1080, 1920, (
        Detection("tennis_ball", .49, 10, 10, 5, 5),
        Detection("tennis_racket", .8, 20, 10, 10, 20),
    ))
    result = frame_evidence(frame, .5)
    assert result["qualified_ball_count"] == 0
    assert result["qualified_racket_count"] == 1
    assert result["raw_center_distance_px"] is None
    assert result["same_frame_ball_and_racket"] is False


def test_review_uses_highest_confidence_ball_and_nearest_qualified_racket():
    frame = FrameDetections(320, 1080, 1920, (
        Detection("tennis_ball", .7, 100, 100, 5, 5),
        Detection("tennis_ball", .9, 10, 10, 5, 5),
        Detection("tennis_racket", .8, 13, 14, 10, 20),
        Detection("tennis_racket", .49, 10, 10, 10, 20),
    ))
    assert frame_evidence(frame, .5)["raw_center_distance_px"] == 5


@pytest.mark.parametrize("split", ["validation", "test"])
def test_review_refuses_non_training_sources_without_writing(tmp_path, split):
    baseline, experiment = tmp_path / "baseline", tmp_path / "experiment"
    for path in (baseline, experiment):
        path.mkdir()
        (path / "manifest.json").write_text(json.dumps({"split": split}), encoding="utf-8")
    output = tmp_path / "review"
    with pytest.raises(ValueError, match="training"):
        run(baseline, experiment, output)
    assert not output.exists()
