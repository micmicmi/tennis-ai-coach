import json
import sys
from dataclasses import asdict, replace
from pathlib import Path

import pytest

ROOT = Path(__file__).resolve().parents[2]
sys.path.insert(0, str(ROOT))

from scripts import experiment_pairing as experiment
from tennis_ai_coach.detection import Detection, FrameDetections
from tennis_ai_coach.tracking.kalman import TrackerConfig


def _make_inputs(tmp_path: Path, monkeypatch: pytest.MonkeyPatch, split: str = "train") -> tuple[Path, Path, Path, Path]:
    monkeypatch.setattr(experiment, "ROOT", tmp_path)
    video = tmp_path / "video.mp4"
    video.write_bytes(b"video-bytes")
    monkeypatch.setattr(experiment, "resolve_session", lambda _sid, allow_test=False: ({"split": split}, video))

    video_sha = experiment.file_sha256(video)
    labels = {
        "session_id": "session01",
        "split": split,
        "video_sha256": video_sha,
        "fps": 30.0,
        "total_frames": 100,
        "status": "draft",
        "reviewed_by": None,
        "events": [
            {"shot_id": "shot_0001", "event_type": "contact", "frame": 10, "certainty": "certain", "stroke": "forehand"},
            {
                "shot_id": "shot_0001",
                "event_type": "wall_impact",
                "frame": 25,
                "certainty": "certain",
                "image_point": {"x_normalized": 0.3, "y_normalized": 0.3},
            },
        ],
    }
    label_path = tmp_path / "data/annotations/session01.annotations.v2.json"
    experiment.atomic_json(label_path, labels)

    calibration = {
        "session_id": "session01",
        "split": split,
        "video_sha256": video_sha,
        "frame_width": 1000,
        "frame_height": 1000,
        "player_wall_distance_m": 4.0,
        "points": [[100, 100], [500, 100], [500, 500], [100, 500]],
    }
    cal_path = tmp_path / "data/calibration/session01.wall.v1.json"
    experiment.atomic_json(cal_path, calibration)

    baseline = tmp_path / "baseline"
    contact = tmp_path / "contact"
    wall = tmp_path / "wall"

    source = tmp_path / "detections.jsonl"
    source.write_text("detector-source", encoding="utf-8")
    source_sha = experiment.file_sha256(source)
    frames = tuple(
        FrameDetections(i, 1000, 1000, (Detection("tennis_ball", 0.9, 580.0, 400.0, 10.0, 10.0),))
        if i == 10
        else FrameDetections(i, 1000, 1000, ())
        for i in range(40)
    )
    monkeypatch.setattr(experiment, "load_roboflow_frames", lambda _: frames)
    tracker_cfg = TrackerConfig()

    experiment.atomic_json(
        baseline / "manifest.json",
        {
            "session_id": "session01",
            "split": split,
            "status": "completed",
            "video_sha256": video_sha,
            "detections": str(source),
            "detections_sha256": source_sha,
            "frame_width": 1000,
            "frame_height": 1000,
        },
    )

    experiment.atomic_json(
        contact / "manifest.json",
        {
            "session_id": "session01",
            "split": split,
            "status": "completed",
            "video_sha256": video_sha,
            "detections_sha256": source_sha,
            "tracking_settings": {
                "kalman": asdict(tracker_cfg),
                "recovery": asdict(replace(tracker_cfg, recovery_enabled=True)),
            },
        },
    )
    for method in ("raw", "kalman", "recovery"):
        experiment.atomic_json(contact / f"{method}.json", {"events": [{"frame_index": 10, "contact_score": 0.9}]})

    experiment.atomic_json(
        wall / "manifest.json",
        {
            "session_id": "session01",
            "split": split,
            "status": "completed",
            "video_sha256": video_sha,
            "source_manifest_sha256": experiment.file_sha256(baseline / "manifest.json"),
            "contact_manifest_sha256": experiment.file_sha256(contact / "manifest.json"),
            "annotations_path": "data/annotations/session01.annotations.v2.json",
            "annotations_sha256": experiment.file_sha256(label_path),
            "calibration_sha256": experiment.file_sha256(cal_path),
        },
    )
    for method in ("raw", "kalman", "recovery"):
        experiment.atomic_json(
            wall / f"{method}.json",
            {"events": [{"frame_index": 25, "x": 300.0, "y": 300.0, "confidence": 0.9}], "floor_rejections": []},
        )

    pose_dir = tmp_path / "pose"
    (pose_dir / "evidence").mkdir(parents=True, exist_ok=True)
    pose_line = {
        "frame_index": 10,
        "timestamp_ms": 333,
        "pose_detected": True,
        "frame_width": 1000,
        "frame_height": 1000,
        "landmarks": {
            "left_shoulder": {"x": 0.4, "y": 0.3, "z": 0.0, "visibility": 0.95},
            "right_shoulder": {"x": 0.6, "y": 0.3, "z": 0.0, "visibility": 0.95},
        },
    }
    (pose_dir / "evidence/pose_frames.jsonl").write_text(json.dumps(pose_line) + "\n", encoding="utf-8")

    code = tmp_path / "src/tennis_ai_coach/analytics/pairing.py"
    code.parent.mkdir(parents=True, exist_ok=True)
    code.write_text("pairing-code", encoding="utf-8")
    monkeypatch.setattr(experiment, "__file__", str(tmp_path / "scripts/experiment_pairing.py"))
    script_file = tmp_path / "scripts/experiment_pairing.py"
    script_file.parent.mkdir(parents=True, exist_ok=True)
    script_file.write_text("runner-code", encoding="utf-8")
    return contact, wall, baseline, pose_dir


def test_pairing_experiment_runs_with_pose_and_blocks_overwrite(tmp_path: Path, monkeypatch: pytest.MonkeyPatch) -> None:
    contact, wall, baseline, pose_dir = _make_inputs(tmp_path, monkeypatch)
    output = tmp_path / "out"
    results = experiment.run(contact, wall, output, baseline=baseline, pose=pose_dir, handedness="left")

    assert results["raw"]["paired_count"] == 1
    assert results["raw"]["evaluation"]["1"]["tp"] == 1
    pair = results["raw"]["pairs"][0]
    assert pair["estimated_speed_kmh"] == 28.8
    assert pair["stroke"] == "backhand"
    assert pair["pose_quality"] == {"source": "measured", "coordinate_space": "image_2d", "min_visibility": 0.65}
    assert pair["quality_score"] is not None

    with pytest.raises(FileExistsError):
        experiment.run(contact, wall, output)


def test_pairing_experiment_rejects_non_train_and_hash_tampering(tmp_path: Path, monkeypatch: pytest.MonkeyPatch) -> None:
    contact, wall, _, _ = _make_inputs(tmp_path, monkeypatch, split="validation")
    with pytest.raises(ValueError, match="training"):
        experiment.run(contact, wall, tmp_path / "out_val")

    contact, wall, _, _ = _make_inputs(tmp_path, monkeypatch, split="train")
    (tmp_path / "data/calibration/session01.wall.v1.json").write_text("{}", encoding="utf-8")
    with pytest.raises(ValueError, match="calibration hash"):
        experiment.run(contact, wall, tmp_path / "out_hash")


def test_allow_validation_permits_validation_only(tmp_path: Path, monkeypatch: pytest.MonkeyPatch) -> None:
    val_root = tmp_path / "val_case"
    val_root.mkdir()
    contact, wall, baseline, _ = _make_inputs(val_root, monkeypatch, split="validation")
    out_val = val_root / "out_val"
    experiment.run(contact, wall, out_val, baseline=baseline, allow_validation=True)
    assert json.loads((out_val / "manifest.json").read_text())["split"] == "validation"

    test_root = tmp_path / "test_case"
    test_root.mkdir()
    contact_t, wall_t, baseline_t, _ = _make_inputs(test_root, monkeypatch, split="test")
    with pytest.raises(ValueError, match="training"):
        experiment.run(contact_t, wall_t, test_root / "out_test", allow_validation=True)
    experiment.run(contact_t, wall_t, test_root / "out_test_allowed", baseline=baseline_t, allow_test=True)
    test_manifest = json.loads((test_root / "out_test_allowed" / "manifest.json").read_text())
    assert test_manifest["split"] == "test"
    assert test_manifest["scope"] == "test_frozen_one_shot_no_tuning"
