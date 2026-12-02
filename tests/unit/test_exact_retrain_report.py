"""Check that chapter 09 displays results of the exact-source retraining."""
from __future__ import annotations

import csv
import json
from html.parser import HTMLParser
from pathlib import Path

ROOT = Path(__file__).resolve().parents[2]
EVIDENCE = ROOT / "reports/process/stages/25-exact-original-retrain"


class PairTable(HTMLParser):
    def __init__(self):
        super().__init__()
        self.in_table = False
        self.in_cell = False
        self.row = None
        self.rows = []

    def handle_starttag(self, tag, attrs):
        if tag == "table" and dict(attrs).get("id") == "exact-retrain-pair-table":
            self.in_table = True
        elif self.in_table and tag == "tr":
            self.row = []
        elif self.row is not None and tag in {"th", "td"}:
            self.in_cell = True
            self.cell = []

    def handle_data(self, data):
        if self.in_cell:
            self.cell.append(data)

    def handle_endtag(self, tag):
        if self.in_cell and tag in {"th", "td"}:
            self.row.append(" ".join("".join(self.cell).split()))
            self.in_cell = False
        elif self.in_table and tag == "tr":
            self.rows.append(self.row)
            self.row = None
        elif self.in_table and tag == "table":
            self.in_table = False


def test_chapter_values_match_original_and_retrained_evidence():
    report = (ROOT / "reports/process/index_new.html").read_text(encoding="utf-8")
    chapter = report.split('id="youtube-training"', 1)[1].split('id="roadmap"', 1)[0]
    roadmap = report.split('id="roadmap"', 1)[1].split("</main>", 1)[0]
    original = json.loads((EVIDENCE / "exact-original-events.json").read_text(encoding="utf-8"))
    new = json.loads((EVIDENCE / "retrained-results.json").read_text(encoding="utf-8"))
    protocol = json.loads((EVIDENCE / "source-protocol.json").read_text(encoding="utf-8"))
    completed = json.loads((EVIDENCE / "completed.json").read_text(encoding="utf-8"))
    assert protocol["starting_weights_sha256"] == original["models"]["exact_original"]
    assert completed["source_sha256"] == protocol["starting_weights_sha256"]
    assert completed["checkpoint_sha256"] == new["checkpoint_sha256"]
    assert completed["completed_epochs"] == 13
    assert protocol["category_to_model_slot"] == {"1": 1, "2": 2, "3": 3}
    parser = PairTable()
    parser.feed(chapter)
    assert 'id="youtube-data-protocol-details"' in chapter
    assert "הרחבת גלאי RF-DETR לסביבות חדשות באמצעות סרטוני YouTube" in chapter
    assert "מודל מקורי מדויק" not in report
    assert "מפת דרכים" not in report
    assert "טווח קצר" not in roadmap
    assert 'class="pipeline-flow"' in chapter
    assert chapter.count('class="frame-card"') == 3
    assert chapter.count('class="fact-item"') == 4
    assert 'data-tab-group="youtube-eval"' in chapter
    for tab in ("yt-eval-new-scene", "yt-eval-exact", "current-ball-status", "tracknet-experiment"):
        assert f'data-tab="{tab}"' in chapter and f'id="{tab}"' in chapter
    assert chapter.index('id="current-ball-status"') < chapter.index('id="youtube-training-stage"')
    for value in ("487", "13", "412", "191", "92", "37", "12"):
        assert f">{value}</span>" in chapter
    assert "stages/24-ball-diagnostics/nms-diagnostic.json" in chapter
    assert "stages/24-ball-diagnostics/hard-frames-manifest.json" in chapter
    assert "location.hash === '#current-ball-status'" in report
    assert "window.addEventListener('beforeprint'" in report
    assert len(parser.rows) == 7
    s01_old = original["sessions"]["session01"]["models"]["exact_original"]["by_tolerance"]["3"]["pairs"]
    s01_new = new["sessions"]["session01"]["metrics"]["3"]["pairs"]
    assert f"{s01_old['tp']}/{s01_old['fp']}/{s01_old['fn']}" in parser.rows[2][1]
    assert f"{s01_new['tp']}/{s01_new['fp']}/{s01_new['fn']}" in parser.rows[2][2]
    s02_old = original["sessions"]["session02"]["models"]["exact_original"]["by_tolerance"]["3"]["pairs"]
    s02_new = new["sessions"]["session02"]["metrics"]["3"]["pairs"]
    assert f"{s02_old['tp']}/{s02_old['fp']}/{s02_old['fn']}" in parser.rows[3][1]
    assert f"{s02_new['tp']}/{s02_new['fp']}/{s02_new['fn']}" in parser.rows[3][2]
    s03_old = original["sessions"]["session03"]["models"]["exact_original"]["by_tolerance"]["3"]["pairs"]
    s03_new = new["sessions"]["session03"]["metrics"]["3"]["pairs"]
    s03_old_5 = original["sessions"]["session03"]["models"]["exact_original"]["by_tolerance"]["5"]["pairs"]
    s03_new_5 = new["sessions"]["session03"]["metrics"]["5"]["pairs"]
    assert f"{s03_old_5['tp']}/{s03_old_5['fp']}/{s03_old_5['fn']}" in parser.rows[4][1]
    assert f"{s03_new_5['tp']}/{s03_new_5['fp']}/{s03_new_5['fn']}" in parser.rows[4][2]
    assert f"{s03_old['tp']}/{s03_old['fp']}/{s03_old['fn']}" in parser.rows[4][3]
    assert f"{s03_new['tp']}/{s03_new['fp']}/{s03_new['fn']}" in parser.rows[4][3]
    assert new["unlabelled_short"]["pairs"] == [[177, 194]]
    second = json.loads((EVIDENCE / "short-t1u-events.json").read_text(encoding="utf-8"))
    assert second["manifest"]["model_sha256"] == completed["checkpoint_sha256"]
    assert second["manifest"]["frames"] == 412
    assert len(second["result"]["contacts"]) == 8 and not second["result"]["pairs"]
    with (EVIDENCE / "metrics.csv").open(encoding="utf-8", newline="") as stream:
        eighth = next(row for row in csv.DictReader(stream) if row["epoch"] == "7" and row["val/ema_mAP_50"])
    assert f'{100 * float(eighth["val/ema_mAP_50"]):.2f}%' in chapter
    assert f'{100 * float(eighth["val/ema_mAP_50_95"]):.2f}%' in chapter
    assert roadmap.count('class="phase-card ') == 3
    for phase in ("Phase D", "Phase E", "Phase F"):
        assert phase in roadmap
