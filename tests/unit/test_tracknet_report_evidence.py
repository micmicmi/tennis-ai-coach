"""Check displayed TrackNet research figures against saved experiment evidence."""
from __future__ import annotations

import hashlib
import json
from html.parser import HTMLParser
from pathlib import Path

ROOT = Path(__file__).resolve().parents[2]
REPORT = ROOT / "reports/process/index_new.html"
SUMMARY = ROOT / "reports/process/stages/23-tracknet/summary.json"


class TrackNetReader(HTMLParser):
    def __init__(self):
        super().__init__()
        self.card = None

    def handle_starttag(self, tag, attrs):
        attributes = dict(attrs)
        if tag == "div" and attributes.get("id") == "tracknet-experiment":
            self.card = attributes


def test_tracknet_summary_matches_evidence_and_is_closed():
    report = REPORT.read_text(encoding="utf-8")
    summary = json.loads(SUMMARY.read_text(encoding="utf-8"))
    parser = TrackNetReader()
    parser.feed(report)
    assert parser.card is not None
    classes = parser.card.get("class", "").split()
    assert "tab-panel" in classes and "active" not in classes
    for section, names in (
        ("impact_points", ("youtube01", "youtube02", "youtube03")),
        ("center_samples", ("session01", "session02", "session06")),
    ):
        for model in ("tracknet", "rfdetr"):
            samples = sum(summary[section][name][model]["visible_samples"] for name in names)
            hits = sum(summary[section][name][model]["within_30px"] for name in names)
            assert f">{hits}/{samples}</bdi>" in report
        for name in names:
            data = summary[section][name]
            assert data["tracknet"]["visible_samples"] == data["rfdetr"]["visible_samples"]
    assert report.index('id="youtube-training"') < report.index('id="current-ball-status"')
    assert report.index('id="current-ball-status"') < report.index('id="tracknet-experiment"')
    assert report.index('id="tracknet-experiment"') < report.index('id="youtube-training-stage"')
    assert report.index('id="youtube-training-stage"') < report.index('id="roadmap"')
    assert 'href="#tracknet-experiment"' in report
    assert "TRACKNET_V1_DIAGNOSTIC_2026-11-29.md" in report
    assert "לא אומן TrackNet מחדש" in report


def test_tracknet_summary_sources_have_not_changed():
    summary = json.loads(SUMMARY.read_text(encoding="utf-8"))
    paths = {"impact_points": ROOT / "outputs/tracknet_impact_points_letterbox_v2.json",
             "center_samples": ROOT / "outputs/tracknet_center_letterbox_v2.json",
             "unlabeled_shorts": ROOT / "outputs/tracknet_new_shorts_v1/summary.json"}
    for key, path in paths.items():
        if path.is_file():
            assert hashlib.sha256(path.read_bytes()).hexdigest() == summary["input_sha256"][key]
