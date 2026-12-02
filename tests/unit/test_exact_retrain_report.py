"""Check that chapter 09 and 10 display verified v2, Fix 1+2, and online deployment evidence."""
from __future__ import annotations

import json
from pathlib import Path

ROOT = Path(__file__).resolve().parents[2]
EVIDENCE = ROOT / "reports/process/stages/25-exact-original-retrain"


def test_chapter_values_match_v2_full_pipeline_and_deployment_evidence():
    report = (ROOT / "reports/process/index_new.html").read_text(encoding="utf-8")
    en_js = (ROOT / "reports/process/index_new_en.js").read_text(encoding="utf-8")
    chapter = report.split('id="youtube-training"', 1)[1].split('id="roadmap"', 1)[0]
    roadmap = report.split('id="roadmap"', 1)[1].split("</main>", 1)[0]

    full_gt = json.loads((EVIDENCE / "full-pipeline-all-gt.json").read_text(encoding="utf-8"))
    group = full_gt["groups"]["all_gt_11_videos"]
    old5 = group["arms"]["old_system"]["by_tolerance"]["5"]
    new5 = group["arms"]["new_system"]["by_tolerance"]["5"]
    new3 = group["arms"]["new_system"]["by_tolerance"]["3"]

    assert full_gt["models"]["new_system"]["sha256"].startswith("2fed23dd")
    assert "2fed23dd" in chapter
    assert 'id="full-pipeline-all-gt-table"' in chapter
    assert 'id="youtube-data-protocol-details"' in chapter
    assert "הרחבת הדאטה ואימון לסביבות חדשות" in chapter

    def _f1_pct(counts: dict[str, float]) -> str:
        tp, fp, fn = counts["tp"], counts["fp"], counts["fn"]
        return f"{(2 * tp / (2 * tp + fp + fn)) * 100:.1f}%"

    for metric in ("contacts", "walls", "pairs"):
        assert _f1_pct(old5[metric]) in chapter
        assert _f1_pct(new5[metric]) in chapter
        assert _f1_pct(new3[metric]) in chapter

    for token in ("174", "60", "17/20", "98.07%", "02.12.2026", "Hugging Face Spaces"):
        assert token in chapter

    assert 'data-tab-group="youtube-eval"' in chapter
    for tab in ("current-ball-status", "wall-pairing-fix", "tracknet-experiment"):
        assert f'data-tab="{tab}"' in chapter and f'id="{tab}"' in chapter
    assert chapter.index('id="current-ball-status"') < chapter.index('id="youtube-training-stage"')
    assert "stages/24-ball-diagnostics/nms-diagnostic.json" in chapter
    assert "stages/24-ball-diagnostics/hard-frames-manifest.json" in chapter
    assert "stages/25-exact-original-retrain/full-pipeline-all-gt.json" in chapter
    assert "stages/25-exact-original-retrain/fix1-fix2-windowed.json" in chapter
    assert "ONLINE_DEPLOYMENT_2026-12-02.md" in report
    assert "ONLINE_DEPLOYMENT_2026-12-02.md" in en_js
    assert "HARD_FRAMES_V2_RETRAIN_2026-11-30.md" in en_js
    assert "WALL_PAIRING_FIX1_FIX2_2026-12-01.md" in en_js

    assert roadmap.count('class="phase-card ') == 3
    for phase in ("Phase A", "Phase B", "Phase C"):
        assert phase in roadmap
    assert "מה למדתי מהפרוייקט" in roadmap
