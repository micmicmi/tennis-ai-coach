import csv
import json
from pathlib import Path

ROOT = Path(__file__).resolve().parents[2]


def test_session_split_is_disjoint_and_complete() -> None:
    split = json.loads((ROOT / "data/splits/split_v1.json").read_text(encoding="utf-8"))
    groups = [set(split[name]) for name in ("train", "validation", "test", "excluded")]

    for index, left in enumerate(groups):
        for right in groups[index + 1 :]:
            assert left.isdisjoint(right)

    assert split["train"] == ["session01", "session02", "session06"]
    assert split["validation"] == ["session03", "session04"]
    assert split["test"] == ["session05"]
    assert split["excluded"] == ["session07"]


def test_only_six_active_videos_exist() -> None:
    videos = sorted(path.name for path in (ROOT / "data/raw").glob("*.mp4"))
    assert videos == [f"session{number:02d}.mp4" for number in range(1, 7)]


def test_manifest_matches_active_and_excluded_sessions() -> None:
    with (ROOT / "data/manifests/video_manifest.csv").open(encoding="utf-8", newline="") as handle:
        rows = list(csv.DictReader(handle))

    assert len(rows) == 7
    included = {row["session_id"] for row in rows if row["included"] == "true"}
    excluded = {row["session_id"] for row in rows if row["included"] == "false"}
    assert included == {f"session{number:02d}" for number in range(1, 7)}
    assert excluded == {"session07"}

