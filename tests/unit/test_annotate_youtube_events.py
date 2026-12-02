"""Ensure YouTube event preparation preserves identities and existing labels."""

import hashlib
import json
import sys
from pathlib import Path

import pytest

sys.path.insert(0, str(Path(__file__).resolve().parents[2] / "scripts"))
import annotate_youtube_events as subject


@pytest.fixture
def setup_video(tmp_path, monkeypatch):
    video_dir = tmp_path / "videos"
    calibration_dir = tmp_path / "calibration"
    video_dir.mkdir()
    calibration_dir.mkdir()
    video = video_dir / "video_02.mp4"
    video.write_bytes(b"test-video")
    sha = hashlib.sha256(video.read_bytes()).hexdigest().upper()
    (video_dir / "manifest.json").write_text(json.dumps([
        {"output": video.name, "proposed_split": "train", "output_sha256": sha,
         "video_frames": 20},
    ]))
    (calibration_dir / "youtube_video_02.metadata.json").write_text(json.dumps({
        "video": video.name, "split": "train",
        "wall_calibration_file": "calibration/wall.json",
    }))
    calibration = {"session_id": "youtube_video_02", "video_sha256": sha,
                   "frame_width": 200, "frame_height": 200,
                   "points": [[10, 10], [190, 10], [190, 190], [10, 190]]}
    (calibration_dir / "wall.json").write_text(json.dumps(calibration))
    monkeypatch.setattr(subject, "ROOT", tmp_path)
    monkeypatch.setattr(subject, "VIDEO_DIR", video_dir)
    monkeypatch.setattr(subject, "METADATA_DIR", calibration_dir)
    monkeypatch.setattr(subject, "OUTPUT_DIR", tmp_path / "events")

    class Capture:
        def isOpened(self):
            return True

        def get(self, prop):
            return 30 if prop == subject.cv2.CAP_PROP_FPS else 20

        def release(self):
            pass

    monkeypatch.setattr(subject.cv2, "VideoCapture", lambda _path: Capture())
    return video, calibration_dir


def test_prepare_draft_never_overwrites(setup_video):
    path = subject.prepare("02", "user")
    data = json.loads(path.read_text(encoding="utf-8"))
    assert (data["status"], data["split"], data["events"]) == ("draft", "train", [])
    with pytest.raises(FileExistsError):
        subject.prepare("02", "user")
    with pytest.raises(ValueError, match="Unsupported"):
        subject.inputs("05")


def test_test_video_requires_matching_test_calibration(setup_video):
    video, _ = setup_video
    test_video = video.with_name("video_04_test_target.mp4")
    test_video.write_bytes(b"test-video-04")
    sha = hashlib.sha256(test_video.read_bytes()).hexdigest().upper()
    (video.parent / "manifest.json").write_text(json.dumps([
        {"output": test_video.name, "proposed_split": "test", "output_sha256": sha,
         "video_frames": 20},
    ]))
    path = subject.ROOT / "data/calibration/sealed_test/youtube_video_04.wall.v1.json"
    path.parent.mkdir(parents=True)
    calibration = {"session_id": "youtube_video_04", "video_sha256": sha, "split": "test",
                   "frame_width": 200, "frame_height": 200,
                   "points": [[10, 10], [190, 10], [190, 190], [10, 190]]}
    path.write_text(json.dumps(calibration))
    output = subject.prepare("04", "user")
    assert json.loads(output.read_text(encoding="utf-8"))["split"] == "test"
    calibration["split"] = "train"
    path.write_text(json.dumps(calibration))
    with pytest.raises(ValueError, match="Calibration"):
        subject.inputs("04")


def test_rejects_altered_video_and_wrong_calibration(setup_video):
    video, calibration_dir = setup_video
    video.write_bytes(b"changed")
    with pytest.raises(ValueError, match="SHA256"):
        subject.inputs("02")
    video.write_bytes(b"test-video")
    path = calibration_dir / "wall.json"
    data = json.loads(path.read_text())
    data["video_sha256"] = "wrong"
    path.write_text(json.dumps(data))
    with pytest.raises(ValueError, match="Calibration"):
        subject.inputs("02")
