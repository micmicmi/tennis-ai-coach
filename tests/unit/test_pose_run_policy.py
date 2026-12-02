"""The pose runner must preserve the dataset split policy."""

from __future__ import annotations

import pytest

from scripts.run_pose import resolve_session


def test_training_session_resolves_to_canonical_video() -> None:
    row, video = resolve_session("session01")
    assert row["split"] == "train"
    assert video.name == "session01.mp4"
    assert video.is_file()


def test_final_test_remains_sealed_by_default() -> None:
    with pytest.raises(ValueError, match="sealed"):
        resolve_session("session05")


def test_excluded_session_cannot_run_pose() -> None:
    with pytest.raises(ValueError, match="excluded"):
        resolve_session("session07", allow_test=True)
