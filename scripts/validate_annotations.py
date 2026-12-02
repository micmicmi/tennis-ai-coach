"""Validate v2 annotation files and print a compact coverage table."""

from __future__ import annotations

import argparse
import json
from pathlib import Path

from annotate_events import ANNOTATION_DIR, ROOT, SEALED_TEST_DIR, validate_before_save


def validate_file(path: Path) -> dict[str, int | str]:
    payload = json.loads(path.read_text(encoding="utf-8"))
    if payload.get("schema_version") != 2:
        raise ValueError(f"{path.name}: expected schema_version 2")
    validate_before_save(payload)
    events = payload["events"]
    return {
        "session": payload["session_id"],
        "status": payload["status"],
        "events": len(events),
        "contacts": sum(event["event_type"] == "contact" for event in events),
        "impacts": sum(event["event_type"] == "wall_impact" for event in events),
        "uncertain": sum(event["certainty"] != "certain" for event in events),
    }


def main() -> int:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--include-sealed-test", action="store_true")
    args = parser.parse_args()
    paths = sorted(ANNOTATION_DIR.glob("session*.annotations.v2.json"))
    if args.include_sealed_test:
        paths += sorted(SEALED_TEST_DIR.glob("session*.annotations.v2.json"))
    if not paths:
        parser.error("No v2 annotations found")
    print("session    status       events  contacts  impacts  uncertain")
    print("---------- ------------ ------- --------- -------- ----------")
    for path in paths:
        result = validate_file(path)
        print(
            f"{result['session']:<10} {result['status']:<12} {result['events']:>7} "
            f"{result['contacts']:>9} {result['impacts']:>8} {result['uncertain']:>10}"
        )
    print(f"PASS: {len(paths)} annotation file(s)")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
