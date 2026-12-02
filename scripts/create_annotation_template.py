"""Create a fresh v2 ground-truth file without opening or decoding a video."""

from __future__ import annotations

import argparse
import csv
import json
from datetime import datetime, timezone
from pathlib import Path


ROOT = Path(__file__).resolve().parents[1]
MANIFEST = ROOT / "data/manifests/video_manifest.csv"
SPLIT = ROOT / "data/splits/split_v1.json"
OUTPUT_DIR = ROOT / "data/annotations"
SEALED_TEST_DIR = OUTPUT_DIR / "sealed_test"


def load_rows() -> dict[str, dict[str, str]]:
    with MANIFEST.open(encoding="utf-8", newline="") as handle:
        return {row["session_id"]: row for row in csv.DictReader(handle)}


def create_template(session_id: str, annotator: str, allow_test: bool = False) -> Path:
    rows = load_rows()
    if session_id not in rows:
        raise ValueError(f"Unknown session: {session_id}")

    split = json.loads(SPLIT.read_text(encoding="utf-8"))
    if session_id in split["excluded"]:
        raise ValueError(f"{session_id} is excluded from the active experiment")
    if session_id in split["test"] and not allow_test:
        raise ValueError(f"{session_id} is the locked final test; pass --allow-test only after freeze")

    split_name = rows[session_id]["split"]
    now = datetime.now(timezone.utc).isoformat()
    payload = {
        "schema_version": 2,
        "protocol_version": "temporal-events-v2",
        "session_id": session_id,
        "video_filename": rows[session_id]["active_filename"],
        "video_sha256": rows[session_id]["sha256"],
        "split": split_name,
        "fps": float(rows[session_id]["fps"]),
        "total_frames": int(rows[session_id]["frames"]),
        "annotator": annotator,
        "reviewed_by": None,
        "status": "sealed" if split_name == "test" else "draft",
        "created_at": now,
        "updated_at": now,
        "notes": "",
        "events": [],
    }
    destination = SEALED_TEST_DIR if split_name == "test" else OUTPUT_DIR
    destination.mkdir(parents=True, exist_ok=True)
    output = destination / f"{session_id}.annotations.v2.json"
    if output.exists():
        raise FileExistsError(f"Refusing to overwrite {output.name}")
    output.write_text(json.dumps(payload, ensure_ascii=False, indent=2) + "\n", encoding="utf-8")
    return output


def main() -> int:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("session_id")
    parser.add_argument("--annotator", required=True)
    parser.add_argument("--allow-test", action="store_true")
    args = parser.parse_args()
    try:
        output = create_template(args.session_id, args.annotator, args.allow_test)
    except (ValueError, FileExistsError) as error:
        parser.error(str(error))
    print(f"Created {output.relative_to(ROOT)}")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())

