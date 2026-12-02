"""Diagnose previously evaluated pairs; no inference or application changes.

Individual event matches are one-to-one and use the stored ±3-frame evaluation.
Oracle pairing is an optimistic offline counterfactual, not streaming performance.
"""
from __future__ import annotations

import hashlib
import json
import sys
from collections import Counter
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "src"))

from tennis_ai_coach.analytics.pairing import match_pairs, pair_contacts_and_impacts

SOURCE = ROOT / "outputs/original_regression_20261129/event_results.json"
OUTPUT = ROOT / "outputs/pairing_stage_diagnostic_20261129.json"
ANNOTATIONS = {
    "youtube01a": "youtube_events_v1/youtube_video_01_edited_segment1.annotations.v2.json",
    "youtube01b": "youtube_events_v1/youtube_video_01_edited_segment2.annotations.v2.json",
    "youtube02": "youtube_events_v1/youtube_video_02.annotations.v2.json",
    "youtube03": "youtube_events_v1/youtube_video_03.annotations.v2.json",
    "youtube04": "youtube_events_v1/youtube_video_04.annotations.v2.json",
    "session01": "session01.annotations.v2.json",
    "session02": "session02.annotations.v2.json",
    "session06": "session06.annotations.v2.json",
    "session07": "sealed_test/session07.holdout_v1.annotations.v2.json",
}


def reference_frames(metric: dict) -> list[int]:
    return [m["reference"] for m in metric["matches"]] + metric["unmatched_references"]


def analyze(item: dict, fps: float) -> dict:
    contacts = {m["reference"] for m in item["contacts"]["matches"]}
    walls = {m["reference"] for m in item["wall"]["matches"]}
    pair_matches = {(m["reference"]["contact_frame"], m["reference"]["wall_frame"])
                    for m in item["pairs"]["matches"]}
    references = [m["reference"] for m in item["pairs"]["matches"]] + item["pairs"]["unmatched_references"]
    categories: Counter[str] = Counter()
    details = []
    for ref in references:
        contact, wall = ref["contact_frame"], ref["wall_frame"]
        # Pair and event matching optimize separately; a matched pair can use
        # different predictions than the individual event match assignments.
        if (contact, wall) in pair_matches:
            category = "pair_matched"
        elif contact not in contacts and wall not in walls:
            category = "both_events_missing"
        elif contact not in contacts:
            category = "contact_missing"
        elif wall not in walls:
            category = "wall_missing"
        else:
            category = "both_events_matched_pair_missing"
        categories[category] += 1
        details.append({**ref, "category": category})

    # Supplying manually annotated event times isolates the time-based pairing
    # rule, but excludes floor blockers and streaming commit effects.
    oracle = pair_contacts_and_impacts(
        contact_events=[{"frame_index": f} for f in reference_frames(item["contacts"])],
        wall_events=[{"frame_index": f} for f in reference_frames(item["wall"])],
        fps=fps,
    )
    oracle_metrics = match_pairs(oracle["pairs"], references, contact_tolerance=3, wall_tolerance=3)
    return {"categories": dict(categories), "pairs": details,
            "oracle_pairing_no_floor": {k: oracle_metrics[k] for k in ("tp", "fp", "fn")},
            "oracle_unmatched_references": oracle_metrics["unmatched_references"]}


def main() -> None:
    data = json.loads(SOURCE.read_text(encoding="utf-8"))["variants"]["baseline"]
    result = {"source": str(SOURCE.relative_to(ROOT)),
              "source_sha256": hashlib.sha256(SOURCE.read_bytes()).hexdigest(),
              "method": "Stored one-to-one event and pair matches at ±3 frames; oracle uses all certain event references, no floor or streaming.",
              "segments": {}}
    for name, item in data.items():
        path = ROOT / "data/annotations" / ANNOTATIONS[name]
        labels = json.loads(path.read_text(encoding="utf-8"))
        result["segments"][name] = {"fps": labels["fps"],
                                    "annotation_sha256": hashlib.sha256(path.read_bytes()).hexdigest(),
                                    **analyze(item, labels["fps"])}
    with OUTPUT.open("x", encoding="utf-8") as stream:
        json.dump(result, stream, ensure_ascii=False, indent=2)
        stream.write("\n")
    for name, value in result["segments"].items():
        print(name, value["categories"], "oracle", value["oracle_pairing_no_floor"])


if __name__ == "__main__":
    main()
