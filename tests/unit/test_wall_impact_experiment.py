import json
import sys
from dataclasses import asdict, replace
from pathlib import Path

import pytest

ROOT = Path(__file__).resolve().parents[2]
sys.path.insert(0, str(ROOT))

from scripts import experiment_wall_impacts as experiment
from tennis_ai_coach.detection import Detection, FrameDetections
from tennis_ai_coach.tracking.kalman import TrackerConfig


def inputs(tmp_path, monkeypatch, split="train"):
    monkeypatch.setattr(experiment, "ROOT", tmp_path)
    video, source = tmp_path / "video.mp4", tmp_path / "detections.jsonl"
    video.write_bytes(b"source-video")
    source.write_text("detector-source", encoding="utf-8")
    monkeypatch.setattr(experiment, "resolve_session", lambda _sid, allow_test=False: ({"split": split}, video))
    frames = tuple(FrameDetections(i, 400, 200, (
        Detection("tennis_ball", .9, 100, y, 10, 10),
    )) for i, y in enumerate((120, 110, 100, 110, 120)))
    monkeypatch.setattr(experiment, "load_roboflow_frames", lambda _: frames)
    config = TrackerConfig()
    manifest = {"session_id": "session01", "split": split, "status": "completed",
                "video_sha256": experiment.file_sha256(video), "detections": str(source),
                "detections_sha256": experiment.file_sha256(source),
                "frame_width": 400, "frame_height": 200, "settings": asdict(config)}
    baseline, contact = tmp_path / "baseline", tmp_path / "contact"
    experiment.atomic_json(baseline / "manifest.json", manifest)
    labels = {"session_id": "session01", "split": split, "video_sha256": manifest["video_sha256"],
              "total_frames": 5, "status": "draft", "reviewed_by": None,
              "events": [{"event_type": "wall_impact", "certainty": "certain", "frame": 2}]}
    label_path = tmp_path / "data/annotations/session01.annotations.v2.json"
    experiment.atomic_json(label_path, labels)
    calibration = {"session_id": "session01", "split": split,
                   "video_sha256": manifest["video_sha256"], "frame_width": 400, "frame_height": 200,
                   "points": [[10, 10], [190, 10], [190, 190], [10, 190]]}
    experiment.atomic_json(tmp_path / "data/calibration/session01.wall.v1.json", calibration)
    experiment.atomic_json(contact / "manifest.json", {
        **manifest, "baseline_manifest_sha256": experiment.file_sha256(baseline / "manifest.json"),
        "annotations_sha256": experiment.file_sha256(label_path),
        "tracking_settings": {"kalman": asdict(config),
                              "recovery": asdict(replace(config, recovery_enabled=True))},
    })
    # The runner hashes its implementation; use a fixture at that expected location.
    code = tmp_path / "src/tennis_ai_coach/events/wall_impact.py"
    code.parent.mkdir(parents=True)
    code.write_text("test-code", encoding="utf-8")
    monkeypatch.setattr(experiment, "__file__", str(code))
    return baseline, contact, source


def test_frozen_six_variants_preserve_all_references_and_refuse_overwrite(tmp_path, monkeypatch):
    baseline, contact, _ = inputs(tmp_path, monkeypatch)
    output = tmp_path / "output"
    results = experiment.run(baseline, contact, output)
    assert len(results) == 6
    assert results["raw_strict"]["evaluation"]["3"]["tp"] == 1
    plan = json.loads((output / "manifest.json").read_text())
    assert plan["reference_frames"] == [2]
    assert plan["status"] == "completed"
    assert plan["annotations_status"] == "draft"
    assert plan["reference_policy"] == "all_certain_wall_impacts_including_outside_roi"
    with pytest.raises(FileExistsError):
        experiment.run(baseline, contact, output)


@pytest.mark.parametrize("split", ["validation", "test"])
def test_wall_exploration_never_writes_on_non_training_data(tmp_path, monkeypatch, split):
    baseline, contact, _ = inputs(tmp_path, monkeypatch, split)
    with pytest.raises(ValueError, match="training"):
        experiment.run(baseline, contact, tmp_path / "output")
    assert not (tmp_path / "output").exists()


def test_modified_detector_input_is_rejected_before_output(tmp_path, monkeypatch):
    baseline, contact, source = inputs(tmp_path, monkeypatch)
    source.write_text("modified", encoding="utf-8")
    with pytest.raises(ValueError, match="hash"):
        experiment.run(baseline, contact, tmp_path / "output")
    assert not (tmp_path / "output").exists()


def test_cosine_compares_with_identical_frozen_vertical_replay(tmp_path, monkeypatch):
    baseline, contact, _ = inputs(tmp_path, monkeypatch)
    vertical = tmp_path / "vertical"
    experiment.run(baseline, contact, vertical)
    output = tmp_path / "cosine"
    result = experiment.run(baseline, contact, output, direction_rule="cosine", comparison=vertical)
    assert len(result) == 6
    plan = json.loads((output / "manifest.json").read_text())
    assert plan["comparison_replay"] == "all_six_vertical_candidate_and_event_lists_identical"
    assert plan["variants"]["raw_strict"]["wall"]["maximum_cosine"] == .55


def test_cosine_requires_comparison_before_any_output(tmp_path):
    with pytest.raises(ValueError, match="frozen vertical"):
        experiment.run(tmp_path / "absent", tmp_path / "absent", tmp_path / "output",
                       direction_rule="cosine")
    assert not (tmp_path / "output").exists()


def test_cosine_refuses_changed_vertical_events(tmp_path, monkeypatch):
    baseline, contact, _ = inputs(tmp_path, monkeypatch)
    vertical = tmp_path / "vertical"
    experiment.run(baseline, contact, vertical)
    path = vertical / "raw_strict.json"
    payload = json.loads(path.read_text())
    payload["events"] = []
    path.write_text(json.dumps(payload), encoding="utf-8")
    output = tmp_path / "cosine"
    with pytest.raises(ValueError, match="replay differs"):
        experiment.run(baseline, contact, output, direction_rule="cosine", comparison=vertical)
    assert not (output / "results.json").exists()


def test_allow_validation_permits_validation_only(tmp_path, monkeypatch):
    baseline, contact, _ = inputs(tmp_path, monkeypatch, "validation")
    out = tmp_path / "out_val"
    experiment.run(baseline, contact, out, direction_rule="impulse", allow_validation=True)
    assert json.loads((out / "manifest.json").read_text())["split"] == "validation"

    test_root = tmp_path / "test_case"
    test_root.mkdir()
    baseline_t, contact_t, _ = inputs(test_root, monkeypatch, "test")
    with pytest.raises(ValueError, match="training"):
        experiment.run(baseline_t, contact_t, test_root / "out_test", direction_rule="impulse", allow_validation=True)
    experiment.run(baseline_t, contact_t, test_root / "out_test_allowed", direction_rule="impulse", allow_test=True)
    test_manifest = json.loads((test_root / "out_test_allowed" / "manifest.json").read_text())
    assert test_manifest["split"] == "test"
    assert test_manifest["scope"] == "test_frozen_one_shot_no_tuning"
