import importlib.util
from pathlib import Path

import pytest

ROOT = Path(__file__).resolve().parents[2]
SCRIPT = ROOT / "scripts/create_annotation_template.py"
SPEC = importlib.util.spec_from_file_location("create_annotation_template", SCRIPT)
assert SPEC and SPEC.loader
MODULE = importlib.util.module_from_spec(SPEC)
SPEC.loader.exec_module(MODULE)


def test_locked_test_requires_explicit_override(tmp_path: Path, monkeypatch: pytest.MonkeyPatch) -> None:
    monkeypatch.setattr(MODULE, "OUTPUT_DIR", tmp_path)
    with pytest.raises(ValueError, match="locked final test"):
        MODULE.create_template("session05", "tester")


def test_excluded_session_cannot_get_template(tmp_path: Path, monkeypatch: pytest.MonkeyPatch) -> None:
    monkeypatch.setattr(MODULE, "OUTPUT_DIR", tmp_path)
    with pytest.raises(ValueError, match="excluded"):
        MODULE.create_template("session07", "tester")


def test_train_template_contains_video_identity(tmp_path: Path, monkeypatch: pytest.MonkeyPatch) -> None:
    monkeypatch.setattr(MODULE, "OUTPUT_DIR", tmp_path)
    monkeypatch.setattr(MODULE, "SEALED_TEST_DIR", tmp_path / "sealed_test")
    output = MODULE.create_template("session01", "tester")
    text = output.read_text(encoding="utf-8")
    assert '"session_id": "session01"' in text
    assert "7CCD168E240EC1F267F1D69E96E2E2AB" in text
    assert '"schema_version": 2' in text
    assert '"status": "draft"' in text


def test_test_template_is_written_to_sealed_directory(
    tmp_path: Path, monkeypatch: pytest.MonkeyPatch
) -> None:
    monkeypatch.setattr(MODULE, "OUTPUT_DIR", tmp_path)
    monkeypatch.setattr(MODULE, "SEALED_TEST_DIR", tmp_path / "sealed_test")
    output = MODULE.create_template("session05", "tester", allow_test=True)
    assert output.parent.name == "sealed_test"
    assert '"status": "sealed"' in output.read_text(encoding="utf-8")

