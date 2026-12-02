"""Roboflow video jobs are resumable and never persist credentials or signed URLs."""

from __future__ import annotations

import json
from pathlib import Path
from types import SimpleNamespace

import pytest

from scripts.run_roboflow_video import RoboflowSettings, load_settings, resolve_model, run


class FakeModel:
    def __init__(self) -> None:
        self.submissions = 0

    def predict_video(self, video_path: str, *, fps: int, prediction_type: str) -> tuple[str, str, str]:
        self.submissions += 1
        assert Path(video_path).name == "session01.mp4"
        assert fps == 30
        assert prediction_type == "batch-video"
        return "job-123", "https://signed.example/secret", "60"

    def poll_until_video_results(self, job_id: str) -> dict:
        assert job_id == "job-123"
        return {"frames": []}


def fake_factory(model: FakeModel):
    project = SimpleNamespace(version=lambda _version: SimpleNamespace(model=model))
    return lambda **_kwargs: SimpleNamespace(project=lambda _model_id: project)


def test_resolve_model_supports_multi_model_project_versions() -> None:
    model = FakeModel()
    version = SimpleNamespace(model=None, models=lambda: [model])
    project = SimpleNamespace(version=lambda _version: version)
    factory = lambda **_kwargs: SimpleNamespace(project=lambda _model_id: project)

    resolved = resolve_model(RoboflowSettings("secret", "project", 2), factory=factory)

    assert resolved is model


def write_env(path: Path) -> None:
    path.write_text(
        "ROBOFLOW_API_KEY=top-secret\n"
        "ROBOFLOW_MODEL_ID=tennis-ai-coach-detector\n"
        "ROBOFLOW_MODEL_VERSION=2\n",
        encoding="utf-8",
    )


def test_missing_key_is_rejected_without_echoing_values(tmp_path: Path) -> None:
    env = tmp_path / ".env"
    env.write_text("ROBOFLOW_API_KEY=\n", encoding="utf-8")

    with pytest.raises(ValueError, match="Missing Roboflow settings"):
        load_settings(env)


def test_run_saves_resumable_provenance_without_secrets(tmp_path: Path) -> None:
    env = tmp_path / ".env"
    output = tmp_path / "output"
    write_env(env)
    model = FakeModel()

    result = run(
        "session01",
        env_path=env,
        output_dir=output,
        factory=fake_factory(model),
    )

    assert result == output / "raw_results.json"
    manifest_text = (output / "job_manifest.json").read_text(encoding="utf-8")
    manifest = json.loads(manifest_text)
    assert manifest["status"] == "completed"
    assert manifest["job_id"] == "job-123"
    assert "top-secret" not in manifest_text
    assert "signed.example" not in manifest_text
    assert model.submissions == 1


def test_existing_job_is_polled_without_duplicate_submission(tmp_path: Path) -> None:
    env = tmp_path / ".env"
    output = tmp_path / "output"
    output.mkdir()
    write_env(env)
    (output / "job_manifest.json").write_text(
        json.dumps({"status": "submitted", "job_id": "job-123"}),
        encoding="utf-8",
    )
    model = FakeModel()

    run("session01", env_path=env, output_dir=output, factory=fake_factory(model))

    assert model.submissions == 0
