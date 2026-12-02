"""Verify Kalman + Recovery YouTube evidence matches report and hard-frame annotator policy."""
from __future__ import annotations

import json
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[2]
sys.path.insert(0, str(ROOT / "scripts"))

import annotate_hard_frames


def test_kalman_recovery_evidence_matches_report_and_doc() -> None:
    evidence_path = ROOT / "reports/process/stages/25-exact-original-retrain/youtube-kalman-recovery.json"
    evidence = json.loads(evidence_path.read_text(encoding="utf-8"))
    report = (ROOT / "reports/process/index_new.html").read_text(encoding="utf-8")
    doc = (ROOT / "docs/YOUTUBE_KALMAN_RECOVERY_2026-11-30.md").read_text(encoding="utf-8")

    yt04 = evidence["youtube04"]["methods"]
    assert yt04["raw"]["available_frames"] == 278
    assert yt04["kalman"]["available_frames"] == 323
    assert yt04["recovery"]["available_frames"] == 329
    assert yt04["recovery"]["recovered_frames"] == 4
    c_raw = yt04["raw"]["metrics"]["5"]["contacts"]
    c_rec = yt04["recovery"]["metrics"]["5"]["contacts"]
    assert (c_raw["tp"], c_raw["fp"], c_raw["fn"]) == (4, 1, 2)
    assert (c_rec["tp"], c_rec["fp"], c_rec["fn"]) == (4, 0, 2)
    assert yt04["recovery"]["metrics"]["5"]["walls"]["tp"] == 0

    agg = evidence["youtube01_03"]["aggregate"]
    assert agg["raw"]["available_frames"] == 1521
    assert agg["recovery"]["available_frames"] == 1766
    assert agg["raw"]["metrics"]["5"]["walls"]["tp"] == 4
    assert agg["recovery"]["metrics"]["5"]["walls"]["tp"] == 0

    assert "YOUTUBE_KALMAN_RECOVERY_2026-11-30.md" in report
    for token in ("278/381", "329/381", "4/0/2", "80.0%", "0/1/27"):
        assert token in report
        assert token in doc


def test_hard_frame_annotator_keeps_youtube03_in_validation() -> None:
    summary = annotate_hard_frames.summarize_progress()
    assert summary["01"]["split"] == "train" and summary["01"]["total"] == 12
    assert summary["02"]["split"] == "train" and summary["02"]["total"] == 13
    assert summary["03"]["split"] == "validation" and summary["03"]["total"] == 12
