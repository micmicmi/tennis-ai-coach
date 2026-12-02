import json
import sys
from pathlib import Path

import pytest

ROOT = Path(__file__).resolve().parents[2]
sys.path.insert(0, str(ROOT))

from scripts import experiment_contacts as experiment
from tennis_ai_coach.detection import Detection, FrameDetections
from tennis_ai_coach.tracking.kalman import TrackerConfig


def inputs(tmp_path, monkeypatch, split="train"):
    monkeypatch.setattr(experiment, "ROOT", tmp_path)
    video, detections = tmp_path / "video.mp4", tmp_path / "detections.jsonl"
    video.write_bytes(b"test-video")
    detections.write_text("test-source", encoding="utf-8")
    monkeypatch.setattr(experiment, "resolve_session", lambda _sid, allow_test=False: ({"split": split}, video))
    frames = tuple(FrameDetections(i, 1080, 1920, (
        Detection("tennis_ball", .9, x, 300, 10, 10),
        Detection("tennis_racket", .9, 300, 300, 40, 80),
    )) for i, x in enumerate((400, 310, 400)))
    monkeypatch.setattr(experiment, "load_roboflow_frames", lambda _: frames)
    manifest = {"session_id": "session01", "split": split, "status": "completed",
                "video_sha256": experiment.file_sha256(video),
                "detections": str(detections),
                "detections_sha256": experiment.file_sha256(detections),
                "settings": TrackerConfig().__dict__, "frame_width": 1080, "frame_height": 1920}
    baseline = tmp_path / "baseline"
    experiment.atomic_json(baseline / "manifest.json", manifest)
    labels = {"session_id": "session01", "split": split,
              "video_sha256": manifest["video_sha256"], "status": "draft",
              "reviewed_by": None, "total_frames": 3,
              "events": [{"event_type": "contact", "frame": 1, "certainty": "certain"}]}
    experiment.atomic_json(tmp_path / "data/annotations/session01.annotations.v2.json", labels)
    return baseline, detections


def test_end_to_end_freezes_settings_and_refuses_overwrite(tmp_path, monkeypatch):
    baseline, _ = inputs(tmp_path, monkeypatch)
    output = tmp_path / "output"
    results = experiment.run(baseline, output)
    assert results["raw"]["evaluation"]["1"]["tp"] == 1
    manifest = json.loads((output / "manifest.json").read_text())
    assert manifest["status"] == "completed"
    assert manifest["annotations_status"] == "draft"
    assert manifest["position_policy"] == "observed_only_no_predicted_contacts"
    with pytest.raises(FileExistsError):
        experiment.run(baseline, output)


@pytest.mark.parametrize("split", ["validation", "test"])
def test_exploration_rejects_other_splits(tmp_path, monkeypatch, split):
    baseline, _ = inputs(tmp_path, monkeypatch, split)
    with pytest.raises(ValueError, match="training"):
        experiment.run(baseline, tmp_path / "output")
    assert not (tmp_path / "output").exists()


def test_modified_detector_source_is_rejected(tmp_path, monkeypatch):
    baseline, source = inputs(tmp_path, monkeypatch)
    source.write_text("changed", encoding="utf-8")
    with pytest.raises(ValueError, match="hash"):
        experiment.run(baseline, tmp_path / "output")


def test_allow_validation_permits_validation_only(tmp_path, monkeypatch):
    baseline, _ = inputs(tmp_path, monkeypatch, "validation")
    out = tmp_path / "out_val"
    experiment.run(baseline, out, allow_validation=True)
    assert json.loads((out / "manifest.json").read_text())["split"] == "validation"

    test_root = tmp_path / "test_case"
    test_root.mkdir()
    baseline_test, _ = inputs(test_root, monkeypatch, "test")
    with pytest.raises(ValueError, match="training"):
        experiment.run(baseline_test, test_root / "out_test", allow_validation=True)
    experiment.run(baseline_test, test_root / "out_test_allowed", allow_test=True)
    test_manifest = json.loads((test_root / "out_test_allowed" / "manifest.json").read_text())
    assert test_manifest["split"] == "test"
    assert test_manifest["scope"] == "test_frozen_one_shot_no_tuning"


def test_suppression_nms_flag_is_recorded_in_manifest(tmp_path, monkeypatch):
    baseline, _ = inputs(tmp_path, monkeypatch)
    out = tmp_path / "out_nms"
    experiment.run(baseline, out, suppression="nms")
    manifest = json.loads((out / "manifest.json").read_text())
    assert manifest["contact_settings"]["suppression"] == "nms"


def test_non_certain_reference_requires_explicit_policy(tmp_path, monkeypatch):
    baseline, _ = inputs(tmp_path, monkeypatch)
    path = tmp_path / "data/annotations/session01.annotations.v2.json"
    labels = json.loads(path.read_text())
    labels["events"].append({"event_type": "contact", "frame": 2, "certainty": "not_visible"})
    experiment.atomic_json(path, labels)
    with pytest.raises(ValueError, match="Uncertain contact"):
        experiment.run(baseline, tmp_path / "strict")
    out = tmp_path / "explicit"
    experiment.run(baseline, out, ignore_non_certain=True)
    manifest = json.loads((out / "manifest.json").read_text())
    assert manifest["reference_frames"] == [1]
    assert manifest["non_certain_contact_policy"] == "excluded_from_references_predictions_still_count"
