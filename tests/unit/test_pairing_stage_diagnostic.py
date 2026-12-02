"""Check attribution when event and pair evaluations use separate matching."""

import importlib.util
from pathlib import Path

spec = importlib.util.spec_from_file_location(
    "pairing_stage_diagnostic", Path(__file__).resolve().parents[2] / "scripts/diagnose_pairing_stages.py"
)
module = importlib.util.module_from_spec(spec)
spec.loader.exec_module(module)


def test_unmatched_pair_with_both_events_detected_is_not_counted_as_missing_event():
    item = {
        "contacts": {"matches": [{"reference": 10}], "unmatched_references": []},
        "wall": {"matches": [{"reference": 20}], "unmatched_references": []},
        "pairs": {"matches": [], "unmatched_references": [{"contact_frame": 10, "wall_frame": 20}]},
    }
    result = module.analyze(item, fps=30)
    assert result["categories"] == {"both_events_matched_pair_missing": 1}
    assert result["oracle_pairing_no_floor"] == {"tp": 1, "fp": 0, "fn": 0}


def test_pair_match_takes_precedence_over_independent_event_assignments():
    pair = {"contact_frame": 10, "wall_frame": 20}
    item = {
        "contacts": {"matches": [], "unmatched_references": [10]},
        "wall": {"matches": [], "unmatched_references": [20]},
        "pairs": {"matches": [{"reference": pair}], "unmatched_references": []},
    }
    assert module.analyze(item, fps=30)["categories"] == {"pair_matched": 1}
