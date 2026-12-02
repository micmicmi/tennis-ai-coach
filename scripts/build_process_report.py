"""Build the printable RTL process report from report_data.json."""

from __future__ import annotations

import base64
import hashlib
import html
import json
import mimetypes
import sys
from pathlib import Path

PROJECT_ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(PROJECT_ROOT))

from scripts.report_pairing import PAIRING_CSS, PAIRING_JS, build_pairing_section

REPORT_DIR = PROJECT_ROOT / "reports" / "process"
DATA_PATH = REPORT_DIR / "report_data.json"
OUTPUT_PATH = REPORT_DIR / "index.html"

REPORT_IMAGE_ZOOM_JS = """
(() => {
  let fallback;
  function extractCaption(img) {
    const card = img.closest('.evidence-card-compact, .compact-media-split, figure, .hero-window-frame, .pose-telemetry-grid');
    if (!card) return '';
    const sub = card.querySelector('.meta-sub, figcaption, .compact-media-desc p, .hero-window-footer span');
    return sub ? sub.textContent.trim().replace(/\\s+/g, ' ') : '';
  }
  function openImage(img) {
    const title = img.alt || 'תמונה מוגדלת';
    const caption = extractCaption(img);
    if (typeof window.openImageModal === 'function') {
      window.openImageModal(img.currentSrc || img.src, title, caption);
      return;
    }
    if (!fallback) {
      fallback = document.createElement('dialog');
      fallback.className = 'report-image-dialog';
      fallback.setAttribute('aria-label', 'תמונה מוגדלת');
      fallback.innerHTML = '<header><strong></strong><button type="button">סגירה ×</button></header><img alt="">';
      document.body.append(fallback);
      fallback.querySelector('button').addEventListener('click', () => fallback.close());
      fallback.addEventListener('click', event => { if (event.target === fallback) fallback.close(); });
    }
    fallback.querySelector('strong').textContent = title;
    fallback.querySelector('img').src = img.currentSrc || img.src;
    fallback.querySelector('img').alt = title;
    fallback.showModal();
  }
  document.querySelectorAll('main img').forEach(img => {
    if (img.closest('a[data-video-modal], .hero-window-launch')) return;
    img.dataset.reportZoom = 'true';
    const anchor = img.closest('a');
    const trigger = anchor || img;
    trigger.setAttribute('aria-haspopup', 'dialog');
    if (!anchor) { img.tabIndex = 0; img.setAttribute('role', 'button'); }
    trigger.addEventListener('click', event => { event.preventDefault(); openImage(img); });
    if (!anchor) trigger.addEventListener('keydown', event => {
      if (event.key === 'Enter' || event.key === ' ') { event.preventDefault(); openImage(img); }
    });
    const container = img.closest('.img-wrap, .compact-media-box, .pose-preview-box, .hero-window-body, .wall-evidence-grid a');
    if (container && !container.querySelector('.zoom-hint-badge')) {
      const hint = document.createElement('span'); hint.className = 'zoom-hint-badge';
      hint.textContent = 'לחיצה להגדלה ⤢'; container.append(hint);
    }
  });
})();
"""


def esc(value: object) -> str:
    text = str(value).replace("—", "-").replace("–", "-")
    return html.escape(text)


def formula_card(latex: object, label: str = "נוסחה") -> str:
    """Render one display-math expression in a consistent MathJax container."""
    source = str(latex).strip()
    expression = html.escape(source, quote=False)
    copy_value = html.escape(source, quote=True)
    return (
        f'<div class="formula-card" dir="ltr" role="group" '
        f'aria-label="{esc(label)}"><div class="formula-head" dir="rtl">'
        f'<span>{esc(label)}</span><button type="button" class="formula-copy" '
        f'data-copy-formula="{copy_value}" aria-label="העתקת {esc(label)}">העתקה</button></div>'
        f'<div class="formula-expression">\\[{expression}\\]</div></div>'
    )


def build_cards(items: list[dict[str, object]]) -> str:
    return "".join(
        f'<article class="metric"><strong dir="ltr">{esc(item["value"])}</strong>'
        f'<span>{esc(item["label"])}</span><small>{esc(item["detail"])}</small></article>'
        for item in items
    )


def build_measured_scoreboard(scoreboard: dict[str, object]) -> str:
    """Render the 4-rectangle measured pipeline results scoreboard card."""
    cards_html = []
    for card in scoreboard["cards"]:
        rows_html = "".join(
            f'<li><strong>{esc(row["label"])}</strong><span>{esc(row["value"])}</span></li>'
            for row in card["rows"]
        )
        variant = esc(card["variant"])
        cards_html.append(
            f'<article class="score-rect score-rect--{variant}">'
            f'<span class="score-rect-kicker" dir="ltr">{esc(card["kicker"])}</span>'
            f'<h3>{esc(card["title"])}</h3>'
            f'<div class="score-rect-hero"><strong dir="ltr">{esc(card["hero_value"])}</strong>'
            f'<span>{esc(card["hero_label"])}</span></div>'
            f'<ul class="score-rect-rows">{rows_html}</ul>'
            '</article>'
        )
    return (
        '<section class="section-card test-review results-scoreboard" '
        'id="measured-results-summary" aria-labelledby="measured-results-title" dir="rtl">'
        '<div class="results-scoreboard-head">'
        f'<span class="results-scoreboard-kicker">{esc(scoreboard["kicker"])}</span>'
        f'<h2 id="measured-results-title">{esc(scoreboard["title"])}</h2>'
        f'<p class="results-scoreboard-lead">{esc(scoreboard["lead"])}</p>'
        '</div>'
        f'<div class="results-scoreboard-grid">{"".join(cards_html)}</div>'
        '</section>'
    )


def build_readiness(items: list[dict[str, str]]) -> str:
    rows = "".join(
        f'<tr><th scope="row">{esc(item["component"])}</th>'
        f'<td><span class="status {esc(item["tone"])}">{esc(item["status"])}</span></td>'
        f'<td>{esc(item["evidence"])}</td></tr>'
        for item in items
    )
    return f"<tbody>{rows}</tbody>"


def build_split(items: list[dict[str, str]]) -> str:
    return "".join(
        f'<article class="split-part {esc(item["tone"])}">'
        f'<strong dir="ltr">{esc(item["count"])}</strong><b>{esc(item["label"])}</b>'
        f'<span dir="ltr">Sessions {esc(item["sessions"])}</span></article>'
        for item in items
    )


def build_stages(
    items: list[dict[str, object]], ball_detection_coverage: dict | None = None
) -> str:
    blocks = []
    for item in items:
        if item["id"] == "10" and ball_detection_coverage:
            blocks.append(build_ball_detection_coverage(ball_detection_coverage))
        evidence = "".join(f"<li>{esc(value)}</li>" for value in item["evidence"])
        reference = (
            f'<p class="stage-reference"><a href="{esc(item["reference_href"])}">'
            f'{esc(item["reference_label"])}</a></p>'
            if item.get("reference_href") and item.get("reference_label")
            else ""
        )
        blocks.append(
            f'<article class="stage"><header><span>{esc(item["id"])}</span>'
            f'<div><h3>{esc(item["title"])}</h3><p>{esc(item["status"])}</p></div></header>'
            f'<p>{esc(item["summary"])}</p>{reference}<h4>ראיות</h4><ul>{evidence}</ul>'
            f'<p class="decision"><b>החלטה:</b> {esc(item["decision"])}</p></article>'
        )
    return "".join(blocks)


TRACKING_REVIEW_CSS = r"""
#event-detection-flow {
  display: grid;
  grid-template-columns: repeat(6, minmax(0, 1fr));
  gap: 1.25rem;
  margin-block: 1.25rem;
}
#event-detection-flow .event-method-card {
  grid-column: span 2;
  min-width: 0;
  margin: 0;
  padding: 1.3rem 1.4rem;
  border: 1px solid var(--border-light, var(--line, #dce5ef));
  border-top: 3px solid var(--court-emerald, #059669);
  border-radius: 12px;
  background: var(--bg-subtle, var(--surface-raised, #f7f9fc));
  color: var(--text-primary, var(--ink));
  display: flex;
  flex-direction: column;
  justify-content: space-between;
  box-shadow: var(--shadow-subtle, 0 1px 3px rgba(15, 23, 42, 0.04));
  transition: transform 0.18s ease, box-shadow 0.18s ease;
  break-inside: avoid;
}
#event-detection-flow .event-method-card:hover {
  transform: translateY(-2px);
  box-shadow: var(--shadow-card, 0 4px 10px rgba(15, 23, 42, 0.06));
}
#event-detection-flow .event-method-card:nth-child(2) {
  border-top-color: var(--sky-blue, #0284c7);
}
#event-detection-flow .event-method-card:nth-child(3) {
  border-top-color: var(--amber-warn, #d97706);
}
#event-detection-flow .event-method-card:nth-child(n+4) {
  grid-column: span 3;
  border-inline-start: 3px solid var(--sky-blue, #0284c7);
  background: var(--bg-card, var(--surface));
}
#event-detection-flow .event-method-label {
  display: inline-block;
  align-self: flex-start;
  font-family: 'JetBrains Mono', monospace;
  font-size: 0.7rem;
  font-weight: 700;
  padding: 0.18rem 0.6rem;
  border-radius: var(--radius-full, 999px);
  background: var(--court-emerald-light, rgba(5, 150, 105, 0.12));
  color: var(--court-emerald-dark, var(--accent, #047857));
  border: 1px solid rgba(5, 150, 105, 0.25);
  margin-bottom: 0.75rem;
}
#event-detection-flow .event-method-card:nth-child(2) .event-method-label {
  background: var(--sky-blue-light, rgba(2, 132, 199, 0.12));
  color: var(--sky-blue, #0284c7);
  border-color: rgba(2, 132, 199, 0.25);
}
#event-detection-flow .event-method-card:nth-child(3) .event-method-label {
  background: var(--amber-warn-light, rgba(217, 119, 6, 0.12));
  color: var(--amber-warn, #d97706);
  border-color: rgba(217, 119, 6, 0.25);
}
#event-detection-flow h3 { margin: 0 0 .55rem; padding: 0; font-size: 0.98rem; font-weight: 800; line-height: 1.5; text-align: right; }
#event-detection-flow h3 bdi { display: block; font-size: 0.84rem; font-weight: 600; color: var(--text-muted, var(--muted)); margin-top: 0.1rem; }
#event-detection-flow p { margin: 0; color: var(--text-secondary, var(--muted)); font-size: .85rem; line-height: 1.75; flex: 1; }
#event-detection-flow .event-method-status {
  display: inline-flex;
  align-items: center;
  gap: 0.35rem;
  margin-top: 1rem;
  padding-top: 0.65rem;
  border-top: 1px solid var(--border-light, var(--line, #e2e8f0));
  color: var(--court-emerald-dark, var(--accent));
  font-size: .74rem;
  font-weight: 700;
}
#event-detection-flow .event-method-status::before {
  content: "●";
  font-size: 0.6rem;
}
#event-detection-flow .event-method-status[data-state="planned"] {
  color: var(--amber-warn, var(--text-muted, var(--muted)));
}
#contact-event-review { margin-block: 1.25rem; }
@media (max-width: 900px) {
  #event-detection-flow { grid-template-columns: minmax(0, 1fr); }
  #event-detection-flow .event-method-card,
  #event-detection-flow .event-method-card:nth-child(n+4) { grid-column: 1; }
}
.test-review {
  --review-ink: var(--text-primary, var(--ink, #172526));
  --review-muted: var(--text-secondary, var(--muted, #475569));
  --review-surface: var(--bg-card, var(--surface, #fff));
  --review-subtle: var(--bg-subtle, var(--surface-raised, #f8fafc));
  --review-line: var(--border-light, #344b43);
  --review-accent: var(--court-emerald-dark, var(--accent, #047857));
  color: var(--review-ink);
  min-width: 0;
}
.test-review-details {
  padding: 1rem 1.25rem; margin-block: 1.25rem;
  border: 1px solid var(--border-medium, var(--line)); border-radius: 12px;
  background: var(--bg-card, var(--surface));
  box-shadow: var(--shadow-subtle, none);
  transition: border-color 0.18s ease, box-shadow 0.18s ease;
}
.test-review-details:hover {
  border-color: var(--court-emerald, #059669);
}
.test-review-details summary { cursor: pointer; font-weight: 700; gap: 0.75rem; }
.test-review-details summary[data-summary-meta]::before {
  content: attr(data-summary-meta);
  order: 1;
  margin-inline-start: auto;
  margin-inline-end: 0.6rem;
  font-family: 'JetBrains Mono', 'Heebo', sans-serif;
  font-size: 0.72rem;
  font-weight: 600;
  padding: 0.18rem 0.65rem;
  border-radius: 999px;
  background: var(--court-emerald-light, rgba(88, 211, 161, 0.12));
  color: var(--court-emerald-dark, var(--accent, #047857));
  border: 1px solid rgba(5, 150, 105, 0.22);
}
.test-review-details summary::after {
  order: 2;
}
.test-review-details summary:focus-visible {
  outline: 2px solid var(--court-emerald-dark, var(--accent)); outline-offset: 5px;
}
.test-review h3 { font-size: 1.15rem; margin: 0 0 .6rem; }
.test-review p { font-size: .88rem; line-height: 1.8; }
.test-review .review-intro { color: var(--review-muted); margin: 0 0 1.75rem; }
.test-review .review-table-block { margin: 0 0 2rem; }
.test-review .review-table-scroll {
  overflow-x: auto; max-width: 100%; border: 1px solid var(--review-line);
  border-radius: 10px; background: var(--review-surface);
  scrollbar-width: thin;
}
.test-review .review-table-scroll:focus-visible {
  outline: 2px solid var(--review-accent); outline-offset: 4px;
}
.test-review .review-table {
  width: 100%; border-collapse: separate; border-spacing: 0;
  margin: 0; color: var(--review-ink); font-size: .83rem; line-height: 1.7;
}
.test-review .review-table caption {
  position: absolute; width: 1px; height: 1px; padding: 0;
  overflow: hidden; clip-path: inset(50%);
}
.test-review .review-results:not(.review-contact-results) caption {
  position: static; width: auto; height: auto; overflow: visible; clip-path: none;
  text-align: start; padding: .65rem 1rem; font-size: .8rem; font-weight: 650;
  color: var(--review-muted); background: var(--review-surface);
}
.test-review .review-table thead th {
  padding: .7rem 1rem; text-align: start; font-size: .75rem; font-weight: 650;
  color: var(--review-muted); background: var(--review-subtle);
  border: 0; border-bottom: 1px solid var(--review-line); white-space: normal;
}
.test-review .review-table tbody th,
.test-review .review-table tbody td {
  padding: 1.05rem 1rem; vertical-align: top; text-align: start;
  border: 0; background:white; color: inherit;
}
.test-review .review-table tbody tr + tr > * {
  border-top: 1px solid var(--review-line);
}
.test-review .review-table tbody th { font-weight: 700; }
.test-review .review-methods { min-width: 560px; table-layout: fixed; }
.test-review .review-methods th:first-child { width: 24%; }
.test-review .review-methods td { color: var(--review-muted); }
.test-review .review-results { min-width: 760px; }
.test-review .review-contact-results { min-width: 960px; }
.test-review .review-contact-results thead th:first-child { width: 20%; }
.test-review .review-results thead th:first-child { width: 23%; }
.test-review .review-results .review-number-cell { text-align: center; white-space: nowrap; }
.test-review .review-number {
  font-family: 'JetBrains Mono', Consolas, monospace; font-variant-numeric: tabular-nums;
  font-size: 1.05rem; font-weight: 650; letter-spacing: -.04em;
}
.test-review .review-number-cell { text-align: center; white-space: nowrap; }
.test-review .review-metric-key { font-weight: 650; }
.test-review .review-unit { font: 400 .7rem Consolas, monospace; color: var(--review-muted); margin-inline-start: .22rem; }
.test-review .review-best { color: var(--review-accent) !important; }
.test-review .review-column-note { display: block; margin-top: .2rem; font-size: .68rem; font-weight: 400; }
.test-review .review-direction { display: block; margin-top: .45rem; font-size: .7rem; font-weight: 600; }
.test-review .review-note { color: var(--review-muted); margin: .8rem 0 1.25rem; }
.test-review .review-decision {
  border: 1px solid rgba(5, 150, 105, 0.22);
  border-inline-start: 4px solid var(--review-accent);
  padding: .85rem 1.15rem;
  margin: 1.5rem 0 1rem;
  color: var(--review-ink);
  background: var(--court-emerald-light, rgba(88, 211, 161, 0.12));
  border-radius: 8px;
}
.test-review .review-decision-list {
  margin: .45rem 0 0;
  padding-inline-start: 1.25rem;
  font-size: .85rem;
  line-height: 1.75;
}
.test-review .review-decision-list li + li {
  margin-top: .3rem;
}
.test-review .review-limit { color: var(--review-muted); font-size: .78rem; }
.test-review.ball-coverage {
  margin: 1.5rem 0; padding: 1.25rem;
  border: 1px solid var(--review-line); border-radius: 12px;
  background: var(--review-surface);
}
.test-review .ball-coverage-head {
  display: flex; align-items: flex-start; justify-content: space-between;
  gap: 1rem; margin-bottom: .75rem;
}
.test-review .ball-coverage-head h3 { margin: 0; }
.test-review .ball-coverage-kicker {
  display: block; margin-bottom: .2rem; color: var(--review-accent);
  font-size: .72rem; font-weight: 700;
}
.test-review .ball-coverage-picker {
  display: flex; align-items: center; gap: .6rem; flex-wrap: wrap;
}
.test-review .ball-coverage-picker label {
  color: var(--review-ink); font-size: .84rem; font-weight: 700;
}
.test-review .ball-coverage-picker select {
  min-width: 210px; min-height: 2.55rem; padding: .46rem .95rem;
  border: 2px solid var(--court-emerald, var(--review-accent, #059669)); border-radius: 10px;
  background: var(--court-emerald-light, var(--accent-soft, #ecfdf5));
  color: var(--court-emerald-dark, var(--review-ink));
  font: inherit; font-size: .86rem; font-weight: 700;
  box-shadow: 0 2px 8px rgba(5, 150, 105, 0.15);
  cursor: pointer;
  transition: border-color .16s ease, background-color .16s ease, box-shadow .16s ease, transform .12s ease;
}
.test-review .ball-coverage-picker select:hover {
  border-color: var(--court-emerald-dark, var(--review-accent, #047857));
  background: var(--review-surface);
  box-shadow: 0 4px 12px rgba(5, 150, 105, 0.24);
}
.test-review .ball-coverage-picker select:focus-visible {
  outline: 3px solid rgba(5, 150, 105, 0.35); outline-offset: 2px;
}
.test-review .ball-coverage-picker select option {
  background: var(--review-surface); color: var(--review-ink); font-weight: 600;
}
.test-review .ball-coverage-intro,
.test-review .ball-coverage-note { color: var(--review-muted); line-height: 1.75; }
.test-review .ball-coverage-legend {
  display: flex; flex-wrap: wrap; gap: .5rem 1rem;
  margin: .75rem 0; color: var(--review-muted); font-size: .75rem;
}
.test-review .ball-coverage-legend span { display: inline-flex; align-items: center; gap: .35rem; }
.test-review .ball-coverage-swatch { width: 1.35rem; height: .55rem; border-radius: 2px; background: #047857; }
.test-review .ball-coverage-swatch--missing { background: #cbd5e1; }
.test-review .ball-coverage-panel[hidden] { display: none; }
.test-review .ball-coverage-stats {
  display: grid; grid-template-columns: repeat(3, minmax(0, 1fr));
  gap: .75rem; margin: .9rem 0;
}
.test-review .ball-coverage-stat {
  padding: .75rem; border: 1px solid var(--review-line); border-radius: 9px;
  background: var(--review-subtle);
}
.test-review .ball-coverage-stat strong {
  display: block; color: var(--review-ink); font: 700 1.15rem 'JetBrains Mono', Consolas, monospace;
}
.test-review .ball-coverage-stat span { color: var(--review-muted); font-size: .72rem; }
.test-review .ball-coverage-scroll { overflow-x: auto; scrollbar-width: thin; }
.test-review .ball-coverage-scroll:focus-visible { outline: 2px solid var(--review-accent); outline-offset: 3px; }
.test-review .ball-coverage-svg { display: block; width: 100%; min-width: 680px; height: auto; }
.test-review .ball-coverage-svg text { fill: var(--review-muted); font: 12px 'Heebo', Arial, sans-serif; }
.test-review .ball-coverage-source { margin: .5rem 0 0; font-size: .72rem; color: var(--review-muted); }
.test-review .ball-coverage-source a { overflow-wrap: anywhere; }
.test-review .ball-coverage-empty {
  display: grid; place-items: center; min-height: 190px; padding: 2rem;
  border: 1px dashed var(--review-line); border-radius: 10px;
  background: var(--review-subtle); text-align: center;
}
.test-review .ball-coverage-empty strong { color: var(--review-ink); }
.test-review .ball-coverage-empty p { max-width: 34rem; margin: .35rem auto 0; color: var(--review-muted); }
.test-review .ball-coverage-handoff {
  display: flex; align-items: center; justify-content: center; gap: .75rem;
  margin-top: 1rem; padding: .7rem; border-radius: 9px;
  background: #0f172a; color: #f8fafc; font-size: .78rem;
}
.test-review .ball-coverage-handoff b { color: #a3e635; font-size: 1.1rem; }
.test-review .ball-coverage-status {
  position: absolute; width: 1px; height: 1px; padding: 0; margin: -1px;
  overflow: hidden; clip: rect(0, 0, 0, 0); white-space: nowrap; border: 0;
}
.test-review .event-timeline {
  margin: 0 0 1.5rem; padding: 1.25rem;
  border: 1px solid var(--review-line); border-radius: 12px;
  background: var(--review-surface);
}
.test-review .event-timeline-head {
  display: flex; align-items: center; justify-content: space-between;
  gap: 1rem; margin-bottom: .75rem;
}
.test-review .event-timeline-head h3 { margin: 0; }
.test-review .event-timeline-picker {
  display: flex; align-items: center; gap: .6rem; flex-wrap: wrap;
}
.test-review .event-timeline-picker label {
  color: var(--review-ink); font-size: .84rem; font-weight: 700;
}
.test-review .event-timeline-picker select {
  min-width: 210px; min-height: 2.55rem; padding: .46rem .95rem;
  border: 2px solid var(--court-emerald, var(--review-accent, #059669)); border-radius: 10px;
  background: var(--court-emerald-light, var(--accent-soft, #ecfdf5));
  color: var(--court-emerald-dark, var(--review-ink));
  font: inherit; font-size: .86rem; font-weight: 700;
  box-shadow: 0 2px 8px rgba(5, 150, 105, 0.15);
  cursor: pointer;
  transition: border-color .16s ease, background-color .16s ease, box-shadow .16s ease, transform .12s ease;
}
.test-review .event-timeline-picker select:hover {
  border-color: var(--court-emerald-dark, var(--review-accent, #047857));
  background: var(--review-surface);
  box-shadow: 0 4px 12px rgba(5, 150, 105, 0.24);
}
.test-review .event-timeline-picker select:focus-visible {
  outline: 3px solid rgba(5, 150, 105, 0.35); outline-offset: 2px;
}
.test-review .event-timeline-picker select option {
  background: var(--review-surface); color: var(--review-ink); font-weight: 600;
}
.test-review .event-timeline-legend {
  display: flex; flex-wrap: wrap; gap: .55rem 1rem;
  margin-bottom: .75rem; color: var(--review-muted); font-size: .75rem;
}
.test-review .event-timeline-legend span { display: inline-flex; align-items: center; gap: .35rem; }
.test-review .event-timeline-legend b { font-size: 1rem; line-height: 1; }
.test-review .event-timeline-match { color: #047857; }
.test-review .event-timeline-extra { color: #a16207; }
.test-review .event-timeline-miss { color: #be123c; }
.test-review .event-timeline-scroll { overflow-x: auto; scrollbar-width: thin; }
.test-review .event-timeline-scroll:focus-visible { outline: 2px solid var(--review-accent); outline-offset: 4px; }
.test-review .event-timeline-svg { display: block; width: 100%; min-width: 720px; height: auto; }
.test-review .event-timeline-svg .timeline-guide { stroke: var(--review-line); stroke-width: 1; }
.test-review .event-timeline-svg .timeline-label,
.test-review .event-timeline-svg .timeline-tick { fill: var(--review-muted); font: 13px 'Heebo', Arial, sans-serif; }
.test-review .event-timeline-svg .timeline-tick { font-size: 12px; }
.test-review .event-timeline-svg .timeline-match { fill: #047857; stroke: #047857; }
.test-review .event-timeline-svg .timeline-extra { fill: #a16207; stroke: #a16207; }
.test-review .event-timeline-svg .timeline-miss { fill: none; stroke: #be123c; stroke-width: 2.5; }
.test-review .event-timeline figcaption { color: var(--review-muted); font-size: .76rem; line-height: 1.7; }
.test-review .event-timeline-panel[hidden] { display: none; }
.test-review .event-timeline-empty {
  display: grid; place-items: center; min-height: 230px; padding: 2rem;
  border: 1px dashed var(--review-line); border-radius: 10px;
  background: var(--review-soft); text-align: center;
}
.test-review .event-timeline-empty strong { color: var(--review-ink); }
.test-review .event-timeline-empty p {
  max-width: 34rem; margin: .35rem auto 0; color: var(--review-muted); line-height: 1.75;
}
.test-review .event-timeline-status {
  position: absolute; width: 1px; height: 1px; padding: 0; margin: -1px;
  overflow: hidden; clip: rect(0, 0, 0, 0); white-space: nowrap; border: 0;
}
.test-review .review-data-details {
  margin: 0 0 1.5rem; padding: .85rem 1rem;
  border: 1px solid var(--review-line); border-radius: 10px;
}
.test-review .review-data-details > summary { cursor: pointer; font-weight: 650; }
.test-review .review-data-details .review-table-block { margin: 1rem 0 .5rem; }
.test-review .wall-evidence-grid { display:grid; grid-template-columns:repeat(2,minmax(0,1fr)); gap:1rem; margin:1.25rem 0; }
.test-review .wall-evidence-grid figure { margin:0; min-width:0; border:1px solid var(--review-line); border-radius:10px; overflow:hidden; }
.test-review .wall-evidence-grid a { display:block; position:relative; }
.test-review .wall-evidence-grid img { display:block; width:100%; height:270px; object-fit:cover; }
.test-review .wall-evidence-grid figcaption { padding:1rem; font-size:.82rem; line-height:1.7; }
.test-review .wall-evidence-grid strong { display:block; color:var(--review-ink); margin-bottom:.4rem; }
.test-review .wall-evidence-grid small { display:block; color:var(--review-muted); margin-top:.45rem; }
.test-review .wall-reading-guide { margin:1.5rem 0; line-height:1.8; }
.test-review .wall-rule-list { display:flex; flex-wrap:wrap; gap:.5rem 1.5rem; margin:.65rem 0; }
.test-review .wall-rule-list p { flex:1 1 260px; margin:0; }
.test-review .wall-rule-list bdi { font-weight:700; }
.test-review .wall-summary-table { min-width:650px; }
.test-review .wall-metric-terms { display:grid; grid-template-columns:repeat(2,minmax(0,1fr)); gap:.7rem 1.5rem; margin:1rem 0; }
.test-review .wall-metric-terms > div { min-width:0; }
.test-review .wall-metric-terms dt { font-weight:700; }
.test-review .wall-metric-terms dd { margin:.15rem 0 0; font-size:.82rem; color:var(--review-muted); }
.test-review .wall-separation-grid { display:grid; grid-template-columns:repeat(2,minmax(0,1fr)); gap:1rem; margin:1.25rem 0 1.5rem; }
.test-review .wall-sep-card { border:1px solid var(--review-line); border-radius:12px; padding:1rem 1.1rem; background:var(--review-surface, #fff); border-inline-start:4px solid var(--review-accent); box-shadow:0 1px 3px rgba(15,23,42,.04); }
.test-review .wall-sep-card--floor { border-inline-start-color:#c2410c; }
.test-review .wall-sep-card--racket { border-inline-start-color:#0284c7; }
.test-review .wall-sep-card--prep { border-inline-start-color:#7c3aed; }
.test-review .wall-sep-badge { display:inline-block; font-size:.72rem; font-weight:700; padding:.18rem .6rem; border-radius:999px; background:rgba(5,150,105,.12); color:var(--review-accent); margin-bottom:.45rem; }
.test-review .wall-sep-card--floor .wall-sep-badge { background:rgba(194,65,12,.12); color:#c2410c; }
.test-review .wall-sep-card--racket .wall-sep-badge { background:rgba(2,132,199,.12); color:#0284c7; }
.test-review .wall-sep-card--prep .wall-sep-badge { background:rgba(124,58,237,.12); color:#7c3aed; }
.test-review .wall-sep-card h4 { margin:0 0 .5rem; font-size:.98rem; color:var(--review-ink); }
.test-review .wall-sep-card p { margin:0 0 .45rem; font-size:.82rem; line-height:1.65; color:var(--review-muted); }
.test-review .wall-sep-card p strong { color:var(--review-ink); }
.test-review .wall-sep-outcome { margin:0; font-size:.8rem; font-weight:650; color:var(--review-ink); padding-top:.45rem; border-top:1px dashed var(--review-line); }
.test-review .review-metrics-details, .test-review .review-history-details { margin:1.25rem 0; border:1px solid var(--review-line); border-radius:10px; padding:1rem; }
.test-review .review-metrics-details > summary, .test-review .review-history-details > summary { cursor:pointer; font-weight:650; color:var(--review-ink); }
.test-review td.review-outcome { font-weight:700; }
.test-review td.review-positive { background:rgba(5,150,105,.13); color:var(--review-ink); border-bottom-color:#059669; }
.test-review td.review-negative { background:rgba(185,28,28,.10); color:var(--review-ink); border-bottom-color:#b91c1c; }
.test-review td.review-missed { background:rgba(194,65,12,.10); color:var(--review-ink); border-bottom-color:#c2410c; }
main img[data-report-zoom] { cursor:zoom-in; }
main img[data-report-zoom]:focus-visible { outline:3px solid #0284c7; outline-offset:3px; }
.report-image-dialog { border:1px solid #334155; border-radius:14px; padding:0; background:#0f172a; color:#f8fafc; width:min(1100px,94vw); max-height:94dvh; }
.report-image-dialog::backdrop { background:rgba(2,6,23,.85); }
.report-image-dialog header { display:flex; align-items:center; justify-content:space-between; gap:1rem; padding:1rem; }
.report-image-dialog button { background:#1e293b; color:white; border:1px solid #64748b; border-radius:6px; padding:.5rem 1rem; cursor:pointer; font:inherit; }
.report-image-dialog img { display:block; max-width:100%; max-height:80dvh; width:auto; height:auto; margin:auto; object-fit:contain; }
.test-review .error-review-trigger { margin:.75rem 0; }
.test-review .error-review-trigger a,
.test-review a[data-ball-dialog] {
  display:inline-flex; align-items:center; gap:.48rem;
  padding:.52rem 1.05rem; border-radius:999px;
  background:var(--court-emerald-light, var(--accent-soft, #ecfdf5));
  color:var(--court-emerald-dark, var(--review-accent, #047857));
  border:1.5px solid var(--court-emerald, var(--review-accent, #059669));
  font-size:.86rem; font-weight:700; line-height:1.35;
  text-decoration:none; white-space:nowrap;
  box-shadow:0 2px 8px rgba(5, 150, 105, 0.14);
  transition:background-color .16s ease, color .16s ease, border-color .16s ease, box-shadow .16s ease, transform .12s ease;
}
.test-review a[data-ball-dialog] { padding:.36rem .85rem; font-size:.8rem; }
.test-review .error-review-trigger a::after,
.test-review a[data-ball-dialog]::after { content:"⤢"; font-size:.9em; opacity:.9; }
.test-review .error-review-trigger a:hover,
.test-review .error-review-trigger a:focus-visible,
.test-review a[data-ball-dialog]:hover,
.test-review a[data-ball-dialog]:focus-visible {
  background:#047857; color:#fff; border-color:#059669;
  box-shadow:0 4px 14px rgba(5, 150, 105, 0.28);
  text-decoration:none; transform:translateY(-1px);
}
.test-review .review-note a[href*=".mp4"] {
  display:inline-flex; align-items:center; gap:.4rem;
  padding:.32rem .85rem; border-radius:999px;
  background:var(--court-emerald-light, var(--accent-soft, #ecfdf5));
  color:var(--court-emerald-dark, var(--review-accent, #047857));
  border:1.5px solid var(--court-emerald, var(--review-accent, #059669));
  font-weight:700; text-decoration:none;
  box-shadow:0 2px 6px rgba(5, 150, 105, 0.12);
}
.test-review .review-note a[href*=".mp4"]:hover,
.test-review .review-note a[href*=".mp4"]:focus-visible {
  background:#047857; color:#fff; border-color:#059669; text-decoration:none;
}
.results-scoreboard { margin-block:1.5rem 2rem; }
.results-scoreboard-head { margin-bottom:1.1rem; }
.results-scoreboard-kicker {
  display:inline-flex; align-items:center; gap:.4rem; margin-bottom:.45rem;
  font-size:.76rem; font-weight:700; color:var(--court-emerald-dark, var(--review-accent, #047857));
}
.results-scoreboard-head h2 { margin:0 0 .35rem; font-size:1.35rem; font-weight:800; color:var(--review-ink, var(--ink)); }
.results-scoreboard-lead { margin:0; color:var(--review-muted, var(--muted)); font-size:.9rem; line-height:1.65; }
.results-scoreboard-grid {
  display:grid; grid-template-columns:repeat(4, minmax(0, 1fr));
  gap:1rem; margin-top:1.1rem;
}
.score-rect {
  min-width:0; display:flex; flex-direction:column;
  padding:1.1rem 1.05rem;
  border:1px solid var(--border-light, var(--line, #cbd5e1));
  border-top:4px solid var(--court-emerald, var(--accent, #059669));
  border-radius:14px;
  background:var(--bg-card, var(--surface, #fff));
  box-shadow:var(--shadow-subtle, 0 2px 6px rgba(15, 23, 42, .05));
  transition:transform .18s ease, box-shadow .18s ease;
  break-inside:avoid;
}
.score-rect:hover { transform:translateY(-2px); box-shadow:var(--shadow-card, 0 6px 14px rgba(15, 23, 42, .08)); }
.score-rect--wall { border-top-color:var(--sky-blue, #0284c7); }
.score-rect--pairing { border-top-color:var(--court-emerald-dark, var(--accent, #047857)); }
.score-rect--detector { border-top-color:var(--amber-warn, #d97706); }
.score-rect-kicker {
  display:inline-block; align-self:flex-start;
  font-family: monospace;
  font-size:.68rem; font-weight:700; line-height:1.3;
  padding:.2rem .58rem; border-radius:999px; margin-bottom:.55rem;
  background:var(--court-emerald-light, var(--accent-soft, #ecfdf5));
  color:var(--court-emerald-dark, var(--accent, #047857));
  border:1px solid rgba(5, 150, 105, .28);
  text-align:center;
}
.score-rect--wall .score-rect-kicker {
  background:var(--sky-blue-light, rgba(2, 132, 199, .14));
  color:var(--sky-blue, #38bdf8); border-color:rgba(2, 132, 199, .30);
}
.score-rect--detector .score-rect-kicker {
  background:var(--amber-warn-light, rgba(217, 119, 6, .14));
  color:var(--amber-warn, #fbbf24); border-color:rgba(217, 119, 6, .30);
}
.score-rect h3 { margin:0 0 .55rem; font-size:.98rem; font-weight:800; color:var(--review-ink, var(--ink)); line-height:1.35; }
.score-rect-hero {
  padding:.65rem .75rem; margin-bottom:.75rem; border-radius:10px;
  background:var(--bg-subtle, var(--soft, #f1f5f9));
  border:1px solid var(--border-light, var(--line, #e2e8f0));
  display: flex;
    flex-direction: column;
    align-items: center;
}
.score-rect-hero strong {
  display:block; font-family:'JetBrains Mono', Consolas, monospace;
  font-size:1.22rem; font-weight:800; line-height:1.2;
  color:var(--court-emerald-dark, var(--accent, #047857));
}
.score-rect--wall .score-rect-hero strong { color:var(--sky-blue, #38bdf8); }
.score-rect--detector .score-rect-hero strong { color:var(--amber-warn, #fbbf24); }
.score-rect-hero span { display:block; margin-top:.22rem; font-size:.74rem; font-weight:600; color:var(--review-muted, var(--muted)); }
.score-rect-rows { list-style:none; margin:0; padding:0; display:grid; gap:.52rem; flex:1; }
.score-rect-rows li {
  padding-top:.48rem; border-top:1px dashed var(--border-light, var(--line, #e2e8f0));
  font-size:.77rem; line-height:1.5; color:var(--review-muted, var(--muted));
}
.score-rect-rows li strong { display:block; font-size:.75rem; font-weight:700; color:var(--review-ink, var(--ink)); }
@media (max-width:1120px) { .results-scoreboard-grid { grid-template-columns:repeat(2, minmax(0, 1fr)); } }
@media (max-width:680px) { .results-scoreboard-grid { grid-template-columns:minmax(0, 1fr); } }
.frame-evidence-gallery { margin:1.75rem 0 .5rem; }
.frame-evidence-gallery h3 { margin:0 0 .4rem; font-size:1.12rem; font-weight:800; color:var(--review-ink, var(--ink)); }
.frame-evidence-intro { margin:0 0 1.15rem; color:var(--review-muted, var(--muted)); font-size:.86rem; line-height:1.7; }
.frame-evidence-grid {
  display:grid; grid-template-columns:repeat(4, minmax(0, 1fr));
  gap:1rem; margin-bottom:1.35rem;
}
.frame-evidence-card {
  min-width:0; margin:0; display:flex; flex-direction:column;
  padding:.85rem; border:1px solid var(--border-light, var(--line, #cbd5e1));
  border-radius:14px; background:var(--bg-card, var(--surface, #fff));
  box-shadow:var(--shadow-subtle, 0 2px 6px rgba(15, 23, 42, .05));
  transition:transform .18s ease, box-shadow .18s ease;
  break-inside:avoid;
}
.frame-evidence-card:hover { transform:translateY(-2px); box-shadow:var(--shadow-card, 0 6px 14px rgba(15, 23, 42, .08)); }
.frame-evidence-top {
  display:flex; align-items:center; justify-content:space-between; gap:.45rem;
  margin-bottom:.65rem;
}
.frame-evidence-badge {
  display:inline-block; font-family:'JetBrains Mono', Consolas, monospace;
  font-size:.66rem; font-weight:700; padding:.18rem .52rem; border-radius:999px;
  background:var(--court-emerald-light, rgba(5, 150, 105, .14));
  color:var(--court-emerald-dark, #047857); border:1px solid rgba(5, 150, 105, .28);
}
.frame-evidence-badge--fp {
  background:var(--amber-warn-light, rgba(217, 119, 6, .14));
  color:#b45309; border-color:rgba(217, 119, 6, .32);
}
.frame-evidence-badge--fn {
  background:var(--rose-danger-light, rgba(220, 38, 38, .12));
  color:#be123c; border-color:rgba(220, 38, 38, .28);
}
.frame-evidence-badge--wall {
  background:var(--sky-blue-light, rgba(2, 132, 199, .14));
  color:#0369a1; border-color:rgba(2, 132, 199, .30);
}
.frame-evidence-frame {
  font-family:'JetBrains Mono', Consolas, monospace; font-size:.68rem; font-weight:700;
  padding:.18rem .48rem; border-radius:6px;
  background:var(--bg-subtle, var(--soft, #f1f5f9));
  color:var(--review-ink, var(--ink)); border:1px solid var(--border-light, var(--line, #cbd5e1));
}
.frame-evidence-media {
  position:relative; border-radius:10px; overflow:hidden; margin-bottom:.75rem;
  background:#0f172a; border:1px solid var(--border-light, var(--line, #cbd5e1));
}
.frame-evidence-media img {
  display:block; width:100%; aspect-ratio:4 / 3; object-fit:cover; object-position:center 55%;
  cursor:zoom-in;
}
.frame-evidence-card h4 { margin:0 0 .35rem; font-size:.9rem; font-weight:800; color:var(--review-ink, var(--ink)); }
.frame-evidence-card p { margin:0; font-size:.77rem; line-height:1.58; color:var(--review-muted, var(--muted)); }
.frame-evidence-table-wrap { margin-bottom:1.25rem; }
@media (max-width:1100px) { .frame-evidence-grid { grid-template-columns:repeat(2, minmax(0, 1fr)); } }
@media (max-width:640px) { .frame-evidence-grid { grid-template-columns:minmax(0, 1fr); } }
.error-review-dialog.test-review { position:fixed; inset:0; margin:auto; width:min(1100px,94vw); height:fit-content; max-height:88dvh; overflow:auto; box-sizing:border-box; padding:1.25rem; border:1px solid #cbd5e1; border-radius:12px; background:#fff; color:#0f172a; }
.error-review-dialog::backdrop { background:rgba(15,23,42,.65); }
.error-review-dialog header { display:flex; align-items:center; justify-content:space-between; gap:1rem; margin-bottom:1rem; }
.error-review-dialog header h3 { margin:0; }
.error-review-dialog button { font:inherit; cursor:pointer; padding:.5rem 1rem; border:1px solid #94a3b8; border-radius:6px; background:#f1f5f9; color:#0f172a; }
.error-review-dialog :focus-visible { outline:3px solid #047857; outline-offset:3px; }
.error-review-dialog p { max-width:none; }
@media print { .error-review-trigger { display:none; } .error-review-dialog.test-review { display:block; position:static; inset:auto; width:100%; height:auto; max-height:none; overflow:visible; margin:1rem 0; } .error-review-dialog header button { display:none; } }
@media(max-width:700px) {
  .test-review .wall-evidence-grid, .test-review .wall-metric-terms, .test-review .wall-separation-grid { grid-template-columns:minmax(0,1fr); }
  .test-review .wall-evidence-grid img { height:250px; }
  .test-review .ball-coverage-head { flex-direction: column; }
  .test-review .ball-coverage-stats { grid-template-columns: minmax(0, 1fr); }
  .test-review .ball-coverage-handoff { align-items: flex-start; flex-direction: column; }
}
@media (max-width: 640px) {
  .test-review-details { padding: .85rem .6rem; margin-inline: -.75rem; }
  .test-review-details > div { padding-inline: 0; }
  .test-review .review-methods { min-width: 0; table-layout: auto; }
  .test-review .review-methods thead { position: absolute;
    width: 1px; height: 1px; overflow: hidden; clip-path: inset(50%); }
  .test-review .review-methods tbody tr { display: block; padding: .85rem; }
  .test-review .review-methods tbody th,
  .test-review .review-methods tbody td { display: block; padding: .15rem 0; border: 0; }
  .test-review .review-methods tbody th { width: auto; margin-bottom: .4rem; }
  .test-review .review-methods td::before { content: attr(data-label) ": ";
    font-weight: 650; color: var(--review-ink); }
  .test-review .review-methods tbody tr + tr { border-top: 1px solid var(--review-line); }
  .test-review .review-table caption { padding: .85rem; }
  .test-review .review-table tbody th,
  .test-review .review-table tbody td { padding: .85rem; }
  .test-review .review-methods tbody th,
  .test-review .review-methods tbody td { padding: .15rem 0; }
  .test-review .review-scroll-hint { display: block; }
}
.test-review .review-scroll-hint { color: var(--review-muted); font-size: .75rem; margin-bottom: .5rem; }
@media (min-width: 641px) { .test-review .review-scroll-hint { display: none; } }
@media print {
  .test-review { --review-ink: #172526; --review-muted: #475569;
    --review-surface: #fff; --review-subtle: #f1f5f9;
    --review-line: #d5dfdb; --review-accent: #047857; }
  .test-review .review-table-scroll { overflow: visible; border-radius: 0; }
  .test-review .review-table { min-width: 0; table-layout: auto; font-size: 8pt; }
  .test-review .review-table tbody th,
  .test-review .review-table tbody td { padding: 7pt 5pt; }
  .test-review .review-number { font-size: 9pt; }
  .test-review tr { break-inside: avoid; }
  .test-review thead { display: table-header-group; }
  .test-review .event-timeline { break-inside: avoid; }
  .test-review .event-timeline-svg { min-width: 0; }
  .test-review.ball-coverage { break-inside: avoid; }
  .test-review .ball-coverage-svg { min-width: 0; }
}
"""


def review_heading(english: str, hebrew: str) -> str:
    return (
        f'<bdi dir="ltr" class="review-metric-key">{esc(english)}</bdi>'
        f'<span class="review-column-note">{esc(hebrew)}</span>'
    )


def _build_ball_coverage_panel(session: dict) -> str:
    session_id = str(session["session_id"])
    total_frames = int(session["total_frames"])
    fps = float(session["fps"])
    track_x, track_width = 40.0, 920.0
    run_rects = []
    for start, end in session["detected_runs"]:
        x = track_x + track_width * int(start) / total_frames
        width = max(0.8, track_width * (int(end) + 1 - int(start)) / total_frames)
        run_rects.append(
            f'<rect x="{x:.2f}" y="44" width="{width:.2f}" height="24" '
            'rx="1.5" fill="#047857"/>'
        )
    ticks = []
    for tick_index in range(5):
        frame = round(total_frames * tick_index / 4)
        x = track_x + track_width * tick_index / 4
        ticks.append(
            f'<line x1="{x:.2f}" y1="72" x2="{x:.2f}" y2="78" '
            'stroke="#94a3b8" stroke-width="1"/>'
            f'<text x="{x:.2f}" y="96" text-anchor="middle">{frame / fps:.1f}s</text>'
        )
    detected_frames = int(session["detected_frames"])
    coverage_percent = float(session["coverage"]) * 100
    longest_gap_frames = int(session["longest_gap_frames"])
    longest_gap_seconds = longest_gap_frames / fps
    source_path = str(session["source_path"])
    return (
        '<div class="ball-coverage-panel" '
        f'data-ball-session-id="{esc(session_id)}" role="region" '
        f'aria-label="כיסוי זיהוי כדור עבור {esc(session_id)}">'
        '<div class="ball-coverage-stats">'
        f'<div class="ball-coverage-stat"><strong dir="ltr">{detected_frames} / {total_frames}</strong>'
        '<span>פריימים עם זיהוי כדור מדווח</span></div>'
        f'<div class="ball-coverage-stat"><strong dir="ltr">{coverage_percent:.1f}%</strong>'
        '<span>כיסוי פלט לאורך הסרטון</span></div>'
        f'<div class="ball-coverage-stat"><strong dir="ltr">{longest_gap_frames} · {longest_gap_seconds:.1f}s</strong>'
        '<span>רצף ארוך ביותר ללא זיהוי מדווח</span></div>'
        '</div>'
        '<div class="ball-coverage-legend" aria-hidden="true">'
        '<span><b class="ball-coverage-swatch"></b> כדור זוהה</span>'
        '<span><b class="ball-coverage-swatch ball-coverage-swatch--missing"></b> ללא זיהוי כדור מדווח</span>'
        '</div>'
        '<div class="ball-coverage-scroll" dir="ltr" tabindex="0" role="region" '
        f'aria-label="פס כיסוי זיהוי כדור עבור {esc(session_id)}">'
        f'<svg class="ball-coverage-svg" viewBox="0 0 1000 112" role="img" '
        f'aria-labelledby="ball-coverage-svg-title-{esc(session_id)} ball-coverage-svg-desc-{esc(session_id)}">'
        f'<title id="ball-coverage-svg-title-{esc(session_id)}">כיסוי זיהוי הכדור לאורך {esc(session_id)}</title>'
        f'<desc id="ball-coverage-svg-desc-{esc(session_id)}">פס ירוק מציין פריימים שבהם המודל דיווח על כדור; '
        'רקע אפור מציין פריימים ללא זיהוי כדור מדווח.</desc>'
        f'<rect x="{track_x}" y="44" width="{track_width}" height="24" rx="4" fill="#cbd5e1"/>'
        + ''.join(run_rects) + ''.join(ticks) + '</svg></div>'
        '<p class="ball-coverage-source">מקור מדידה: '
        f'<a href="../../{esc(source_path)}"><bdi dir="ltr">{esc(source_path)}</bdi></a></p>'
        '</div>'
    )


def build_ball_detection_coverage(item: dict) -> str:
    sessions = item["sessions"]
    default_session_id = item["default_session_id"]
    options = "".join(
        f'<option value="{esc(session["session_id"])}"'
        + (' selected' if session["session_id"] == default_session_id else '')
        + f'>{esc(session["label"])}</option>'
        for session in sessions
    )
    panels = []
    for session in sessions:
        is_default = session["session_id"] == default_session_id
        if session["state"] == "available":
            panel = _build_ball_coverage_panel(session)
            if not is_default:
                panel = panel.replace('class="ball-coverage-panel"', 'class="ball-coverage-panel" hidden', 1)
            panels.append(panel)
        else:
            panels.append(
                '<div class="ball-coverage-panel" '
                + ('' if is_default else 'hidden ')
                + f'data-ball-session-id="{esc(session["session_id"])}" role="region" '
                f'aria-label="כיסוי זיהוי כדור עבור {esc(session["session_id"])}">'
                '<div class="ball-coverage-empty"><div>'
                f'<strong dir="ltr">{esc(session["session_id"])}</strong>'
                f'<p>{esc(session["message"])}</p>'
                '</div></div></div>'
            )
    selector_script = (
        '<script>(() => {'
        'const select=document.getElementById("ball-coverage-session-select");'
        'if(!select||select.dataset.bound)return;select.dataset.bound="true";'
        'const root=select.closest(".ball-coverage");'
        'const panels=[...root.querySelectorAll(".ball-coverage-panel")];'
        'const status=root.querySelector(".ball-coverage-status");'
        'select.addEventListener("change",()=>{'
        'panels.forEach(panel=>{panel.hidden=panel.dataset.ballSessionId!==select.value;});'
        'status.textContent="מוצג כיסוי זיהוי כדור עבור "+select.value;'
        '});'
        '})();</script>'
    )
    return (
        '<section class="test-review ball-coverage timeline-card" id="ball-detection-coverage" '
        'aria-labelledby="ball-detection-coverage-title" dir="rtl">'
        '<div class="ball-coverage-head"><div>'
        '<span class="ball-coverage-kicker">קלט לשלב 10 · RF-DETR</span>'
        f'<h3 id="ball-detection-coverage-title">{esc(item["title"])}</h3></div>'
        '<div class="ball-coverage-picker">'
        '<label for="ball-coverage-session-select">סרטון להצגה</label>'
        f'<select id="ball-coverage-session-select" dir="ltr">{options}</select>'
        '</div></div>'
        f'<p class="ball-coverage-intro">{esc(item["intro"])}</p>'
        + ''.join(panels)
        + f'<p class="ball-coverage-note"><strong>איך לקרוא:</strong> {esc(item["method_note"])}</p>'
        '<div class="ball-coverage-handoff" aria-label="העברת זיהויי הכדור למעקב קלמן">'
        '<span><bdi dir="ltr">RF-DETR</bdi> מדווח על מיקום כדור בפריימים שבהם נמצא זיהוי</span>'
        '<b aria-hidden="true">←</b>'
        '<span><bdi dir="ltr">Kalman</bdi> מקבל את הזיהויים ומנסה לשמור מסלול גם בחסרים קצרים</span>'
        '</div>'
        '<p class="ball-coverage-status" role="status" aria-live="polite"></p>'
        '</section>' + selector_script
    )


def _match_timeline_frames(
    references: list[int], predictions: list[int], tolerance: int
) -> tuple[set[int], set[int]]:
    """Return one-to-one reference/prediction indices matched within tolerance."""
    candidates = sorted(
        (
            (abs(reference - prediction), reference_index, prediction_index)
            for reference_index, reference in enumerate(references)
            for prediction_index, prediction in enumerate(predictions)
            if abs(reference - prediction) <= tolerance
        ),
        key=lambda item: item,
    )
    matched_references: set[int] = set()
    matched_predictions: set[int] = set()
    for _distance, reference_index, prediction_index in candidates:
        if reference_index in matched_references or prediction_index in matched_predictions:
            continue
        matched_references.add(reference_index)
        matched_predictions.add(prediction_index)
    return matched_references, matched_predictions


def _build_event_timeline_svg(spec: dict, tolerance: int) -> str:
    total_frames = int(spec["total_frames"])
    fps = float(spec["fps"])
    x_start, x_end = 180.0, 950.0

    def x_position(frame: int) -> float:
        return x_start + (x_end - x_start) * frame / total_frames

    rows: list[str] = []
    markers: list[str] = []
    row_specs = []
    groups = [spec["contact"]]
    if spec.get("wall"):
        groups.append(spec["wall"])
    for group in groups:
        references = [int(frame) for frame in group["reference_frames"]]
        predictions = [int(frame) for frame in group["prediction_frames"]]
        matched_references, matched_predictions = _match_timeline_frames(
            references, predictions, tolerance
        )
        row_specs.extend((
            (group["reference_label"], references, matched_references, True),
            (group["prediction_label"], predictions, matched_predictions, False),
        ))

    for row_index, (label, frames, matched, is_reference) in enumerate(row_specs):
        y = 70 + row_index * 58
        rows.append(
            f'<text class="timeline-label" x="158" y="{y + 5}" text-anchor="end">'
            f'{esc(label)}</text>'
            f'<line class="timeline-guide" x1="{x_start}" y1="{y}" x2="{x_end}" y2="{y}"/>'
        )
        for frame_index, frame in enumerate(frames):
            x = x_position(frame)
            title = esc(f"{label}: פריים {frame} ({frame / fps:.2f} שניות)")
            if frame_index in matched:
                shape = f'<circle class="timeline-match" cx="{x:.2f}" cy="{y}" r="5"/>'
            elif is_reference:
                shape = (
                    f'<path class="timeline-miss" d="M {x - 5:.2f} {y - 5} L {x + 5:.2f} {y + 5} '
                    f'M {x + 5:.2f} {y - 5} L {x - 5:.2f} {y + 5}"/>'
                )
            else:
                shape = (
                    f'<rect class="timeline-extra" x="{x - 5:.2f}" y="{y - 5}" '
                    'width="10" height="10"/>'
                )
            markers.append(f'<g><title>{title}</title>{shape}</g>')

    tick_y = 70 + len(row_specs) * 58
    svg_height = tick_y + 43
    ticks = []
    for tick_index in range(5):
        frame = round(total_frames * tick_index / 4)
        x = x_position(frame)
        ticks.append(
            f'<line class="timeline-guide" x1="{x:.2f}" y1="{tick_y}" x2="{x:.2f}" y2="{tick_y + 7}"/>'
            f'<text class="timeline-tick" x="{x:.2f}" y="{tick_y + 26}" text-anchor="middle">'
            f'{frame / fps:.1f}s</text>'
        )
    return (
        '<div class="event-timeline-legend" aria-hidden="true">'
        '<span><b class="event-timeline-match">●</b> התאמה בטווח ±3 פריימים</span>'
        '<span><b class="event-timeline-extra">■</b> אירוע ללא התאמה</span>'
        '<span><b class="event-timeline-miss">×</b> אירוע מתויג שהוחמץ</span></div>'
        '<div class="event-timeline-scroll" dir="ltr" tabindex="0" role="region" '
        'aria-label="ציר זמן להשוואת תיוגים ותוצאות ניסוי">'
        f'<svg class="event-timeline-svg" viewBox="0 0 1000 {svg_height}" role="img" '
        'aria-labelledby="event-timeline-title event-timeline-desc">'
        '<title id="event-timeline-title">השוואת אירועי מגע ופגיעה בקיר לאורך הסרטון</title>'
        '<desc id="event-timeline-desc">עיגול מסמן התאמה, ריבוע מסמן אירוע ללא התאמה, ואיקס מסמן תיוג שהוחמץ.</desc>'
        + ''.join(rows) + ''.join(markers) + ''.join(ticks) + '</svg></div>'
        '<figcaption>מגעי המחבט ופגיעות הקיר (Wall Impulse) מוצגים לפי זמן על סשני האימון (01, 02, 06), Validation (03, 04) ו-Final Test (05). סשני האימון מציגים היסטורית את ריצת הבסיס (Kalman), בעוד 03-05 וטבלת הסשנים המלאה מציגים את תצורת Raw / NMS הנעולה.</figcaption>'
    )


def build_event_timeline(item: dict) -> str:
    config = item.get("visual_timeline")
    if not config:
        return ""
    tolerance = int(config["tolerance_frames"])
    session_items = config.get("sessions") or [{
        "session_id": config["session_id"],
        "label": config["session_id"],
        "state": "available",
    }]
    options = "".join(
        f'<option value="{esc(session["session_id"])}"'
        + (' selected' if session["session_id"] == config["session_id"] else '')
        + f'>{esc(session.get("label", session["session_id"]))}</option>'
        for session in session_items
    )
    panels = []
    for session in session_items:
        sid = session["session_id"]
        is_default = sid == config["session_id"]
        hidden_attr = '' if is_default else 'hidden '
        if is_default:
            body = _build_event_timeline_svg(config, tolerance)
        elif session.get("state") == "available" and session.get("contact"):
            body = _build_event_timeline_svg(session, tolerance)
        else:
            body = (
                '<div class="event-timeline-empty"><div>'
                f'<strong dir="ltr">{esc(sid)}</strong>'
                f'<p>{esc(session.get("message", "טרם נשמרו תוצאות ניסוי עבור סשן זה."))}</p>'
                '</div></div>'
            )
        panels.append(
            f'<div class="event-timeline-panel" {hidden_attr}'
            f'data-session-id="{esc(sid)}" role="region" '
            f'aria-label="תוצאות עבור {esc(sid)}">{body}</div>'
        )
    selector_script = (
        '<script>(() => {'
        'const select=document.getElementById("event-timeline-session-select");'
        'if(!select||select.dataset.bound)return;select.dataset.bound="true";'
        'const root=select.closest(".event-timeline");'
        'const panels=[...root.querySelectorAll(".event-timeline-panel")];'
        'const status=root.querySelector(".event-timeline-status");'
        'select.addEventListener("change",()=>{'
        'panels.forEach(panel=>{panel.hidden=panel.dataset.sessionId!==select.value;});'
        'status.textContent="מוצגות תוצאות עבור "+select.value;'
        '});'
        '})();</script>'
    )
    return (
        '<figure class="event-timeline" id="event-detection-timeline">'
        '<div class="event-timeline-head"><h3>ציר זמן: תיוג מול תוצאת הניסוי</h3>'
        '<div class="event-timeline-picker">'
        '<label for="event-timeline-session-select">סרטון להצגה</label>'
        f'<select id="event-timeline-session-select" dir="ltr">{options}</select>'
        '</div></div>'
        + ''.join(panels)
        + '<p class="event-timeline-status" role="status" aria-live="polite"></p>'
        '</figure>' + selector_script
    )


def _render_decision_box(item: dict[str, object]) -> str:
    """Render decision summary with optional bullet list."""
    bullets = item.get("decision_bullets") or []
    if bullets:
        bullet_items = "".join(f"<li>{esc(b)}</li>" for b in bullets)
        return (
            f'<div class="review-decision"><strong>{esc(item["decision"])}</strong>'
            f'<ul class="review-decision-list">{bullet_items}</ul></div>'
        )
    return f'<p class="review-decision"><strong>{esc(item["decision"])}</strong></p>'


def build_tracking_review(item: dict, sessions: list[dict] | None = None) -> str:
    """Share the same concise experiment summary between both active reports."""
    session_rows = []
    loaded_metrics: dict[str, dict[str, dict]] = {}
    session_map = {s["session_id"]: s for s in (sessions or [])}
    for session in sessions or []:
        session_id = session["session_id"]
        excluded = session["state"] == "excluded"
        raw = (
            f'{session["detected_frames"]:,} / {session["total_frames"]:,}'
            f'<br><small>{session["coverage"]:.1%} זיהוי ישיר</small>'
            if session["state"] == "available" else "מוחרג" if excluded else "טרם הורץ"
        )
        cells = []
        for method in ("baseline", "recovery"):
            source = item.get("session_runs", {}).get(session_id, {}).get(method)
            if source:
                metrics = json.loads((PROJECT_ROOT / source / "metrics.json").read_text(encoding="utf-8"))
                loaded_metrics.setdefault(session_id, {})[method] = metrics
                cells.append(
                    f'<a href="../../{esc(source)}/metrics.json"><bdi dir="ltr">'
                    f'{metrics["track_available_frames"]:,} / {metrics["processed_frames"]:,}'
                    f' · {metrics["track_available_frames"] / metrics["processed_frames"]:.1%}'
                    '</bdi></a><br><small>'
                    f'{metrics["observed_frames"]} תצפיות + {metrics["predicted_frames"]} תחזיות'
                    + (f' · {metrics["recovered_frames"]} אתחולי Recovery' if method == "recovery" else "")
                    + '</small>'
                )
            else:
                cells.append("מוחרג" if excluded else "טרם הורץ")
        status = (
            "מוחרג מהניסויים" if excluded else
            "מדידת דיוק הושלמה בשני מדגמים; ביקורת תיוג פתוחה" if session_id == "session01" else
            "מדידת דיוק הושלמה (79 תיוגים); ביקורת תיוג פתוחה" if session_id == "session02" else
            "מדידת דיוק הושלמה (142 תיוגים); ביקורת תיוג פתוחה" if session_id == "session06" else
            "Final Test הורץ ללא כיוון; דיוק מיקום Kalman לא נדגם (האירועים עובדים על Raw)" if (session_id == "session05" and session_id in item.get("session_runs", {})) else
            "השוואת זמינות הושלמה; דיוק מיקום Kalman לא נדגם (האירועים עובדים על Raw)" if session_id in item.get("session_runs", {}) else
            "בדיקה סופית; אין כיוון הגדרות על סשן זה" if session_id == "session05" else
            "זיהוי הושלם; השוואת מעקב טרם הורצה" if session["state"] == "available" else
            "הבא: הרצת זיהוי כדור רציף"
        )
        session_label = f'<bdi dir="ltr">{esc(session["label"])}</bdi>'
        eval_key = f"{session_id}_evaluation"
        has_dialog = (
            session_id == "session01"
            or bool(item.get(eval_key))
            or session_id in loaded_metrics
        )
        if has_dialog:
            dialog_id = f"ball-{session_id}-dialog"
            link_id = f"ball-{session_id}-link"
            session_label = (
                f'<a href="#{dialog_id}" id="{link_id}" data-ball-dialog="{dialog_id}" '
                f'aria-haspopup="dialog" aria-controls="{dialog_id}">'
                + session_label + '</a>'
            )
        session_rows.append(
            f'<tr><th scope="row">{session_label}</th>'
            f'<td><bdi dir="ltr">{raw}</bdi></td><td>{cells[0]}</td><td>{cells[1]}</td>'
            f'<td>{status}</td></tr>'
        )
    session_table = (
        '<div class="review-table-block review-table-scroll" tabindex="0" role="region" '
        'aria-label="סיכום זיהוי ומעקב לפי סשן"><table class="review-table" id="tracking-session-summary">'
        '<caption>מצב הזיהוי והמעקב לפי Session · סף ביטחון 0.50</caption>'
        '<thead><tr><th scope="col">סשן</th><th scope="col">RF-DETR · כדור זוהה</th>'
        '<th scope="col">Kalman · מיקום זמין</th><th scope="col">Kalman + Recovery · מיקום זמין</th>'
        '<th scope="col">מה הושלם ומה חסר</th></tr></thead><tbody>'
        + ''.join(session_rows) + '</tbody></table></div>'
        '<p class="review-limit">המספרים הם פריימים מתוך אורך הסרטון. מיקום זמין בקלמן כולל תצפיות '
        'ותחזיות בלבד, המפורטות בכל תא. אחוז גבוה יותר אינו מעיד בהכרח על מיקום מדויק יותר. '
        'לחיצה על שם כל סשן (01-06) פותחת פופאפ פירוט (דיוק מיקום בפיקסלים בסשני האימון, ופירוט זמינות המעקב בסשנים 03-05); לחיצה על תוצאת קלמן פותחת את קובץ המדדים המקורי.</p>'
    ) if sessions else ""
    tests = "".join(
        f'<tr><th scope="row"><bdi dir="ltr">{esc(row["test_en"])}</bdi></th>'
        f'<td data-label="מה שינינו">{esc(row["change"])}</td>'
        f'<td data-label="מה למדנו">{esc(row["finding"])}</td></tr>'
        for row in item["tests"]
    )

    def number_cell(value: str, *, best: bool = False, direction: str = "") -> str:
        number = value.removesuffix("px")
        return (
            f'<td class="review-number-cell{" review-best" if best else ""}">'
            f'<bdi dir="ltr"><span class="review-number">{esc(number)}</span>'
            '<span class="review-unit">px</span></bdi>'
            + (f'<span class="review-direction">{esc(direction)}</span>' if direction else "")
            + '</td>'
        )

    def build_comparisons_table(rows: list[dict[str, object]]) -> str:
        rendered_rows = "".join(
            f'<tr><th scope="row">{esc(row["sample"])}</th>'
            f'<td class="review-number-cell"><bdi dir="ltr">'
            f'<span class="review-number">{row["frames"]}</span></bdi></td>'
            + number_cell(str(row["raw"]), best=True)
            + number_cell(str(row["baseline"]))
            + number_cell(str(row["recovery"]), direction=(
                "ירידה בשגיאה" if float(str(row["recovery"]).removesuffix("px"))
                < float(str(row["baseline"]).removesuffix("px")) else "עלייה בשגיאה"
            ))
            + f'<td>{esc(row["conclusion"])}</td></tr>'
            for row in rows
        )
        return (
            '<div class="review-table-block review-table-scroll" tabindex="0" role="region" '
            'aria-label="טבלת שגיאות מיקום">'
            '<table class="review-table review-results"><caption>'
            '<bdi dir="ltr">Mean Position Error (px)</bdi></caption>'
            '<thead><tr><th scope="col">' + review_heading('Sample', 'מדגם') + '</th>'
            '<th scope="col">' + review_heading('Frames', 'פריימים') + '</th>'
            '<th scope="col">' + review_heading('RF-DETR (Raw)', 'זיהוי ישיר') + '</th>'
            '<th scope="col">' + review_heading('Kalman', 'קלמן מקורי') + '</th>'
            '<th scope="col">' + review_heading('Kalman + Recovery', 'קלמן עם התאוששות') + '</th>'
            '<th scope="col">' + review_heading('Conclusion', 'מסקנה') + '</th></tr></thead>'
            f'<tbody>{rendered_rows}</tbody></table></div>'
        )

    def build_session_eval_dialog(sid: str, eval_data: dict[str, object]) -> str:
        return (
            f'<dialog class="error-review-dialog test-review" id="ball-{sid}-dialog" '
            f'aria-labelledby="ball-{sid}-title" dir="rtl">'
            f'<header><h3 id="ball-{sid}-title">{esc(eval_data["title"])}</h3>'
            '<button type="button" data-close-ball-tests autofocus>סגירה ×</button></header>'
            f'<p class="review-intro">{esc(eval_data["intro"])}</p>'
            '<p class="review-scroll-hint">אפשר לגלול את טבלת המספרים הצידה כדי לראות את כל ההשוואה.</p>'
            + build_comparisons_table(list(eval_data["comparisons"]))
            + f'<p class="review-limit">{esc(eval_data["comparison_title"])}</p>'
            + f'<p class="review-note">{esc(eval_data["availability"])}</p>'
            + _render_decision_box(eval_data)
            + f'<p class="review-limit">{esc(eval_data["limitation"])}</p></dialog>'
        )

    def build_availability_dialog(sid: str) -> str:
        run_sources = item.get("session_runs", {}).get(sid, {})
        base = loaded_metrics[sid]["baseline"]
        rec = loaded_metrics[sid]["recovery"]
        total = base["processed_frames"]
        raw_frames = base["raw_frames"]
        label = session_map.get(sid, {}).get("label", sid)
        delta_obs = rec["observed_frames"] - base["observed_frames"]
        delta_avail = rec["track_available_frames"] - base["track_available_frames"]
        summary_rows = [
            ("RF-DETR (Raw)", raw_frames, raw_frames, 0, total - raw_frames, "-", "-"),
            (
                "Kalman",
                base["track_available_frames"],
                base["observed_frames"],
                base["predicted_frames"],
                total - base["track_available_frames"],
                base["segments"],
                0,
            ),
            (
                "Kalman + Recovery",
                rec["track_available_frames"],
                rec["observed_frames"],
                rec["predicted_frames"],
                total - rec["track_available_frames"],
                rec["segments"],
                rec["recovered_frames"],
            ),
        ]
        rendered_rows = "".join(
            f'<tr><th scope="row"><bdi dir="ltr">{esc(name)}</bdi></th>'
            f'<td><bdi dir="ltr">{avail:,} / {total:,}</bdi></td>'
            f'<td><bdi dir="ltr">{avail / total:.1%}</bdi></td>'
            f'<td>{obs:,}</td><td>{pred:,}</td><td>{missing:,}</td>'
            f'<td>{segs}</td><td>{rec_cnt}</td></tr>'
            for name, avail, obs, pred, missing, segs, rec_cnt in summary_rows
        )
        source_links = " · ".join(
            f'<a href="../../{esc(path)}/metrics.json"><bdi dir="ltr">{esc(m)} metrics.json</bdi></a>'
            for m, path in (("Kalman", run_sources.get("baseline", "")), ("Recovery", run_sources.get("recovery", "")))
            if path
        )
        return (
            f'<dialog class="error-review-dialog test-review" id="ball-{sid}-dialog" '
            f'aria-labelledby="ball-{sid}-title" dir="rtl">'
            f'<header><h3 id="ball-{sid}-title">{esc(label)} · השוואת זמינות המעקב (Kalman מול Recovery)</h3>'
            '<button type="button" data-close-ball-tests autofocus>סגירה ×</button></header>'
            f'<p class="review-intro">בסשן זה הורצה השוואת זמינות המסלול על כל {total:,} הפריימים ברף ביטחון 0.50, '
            'באופן זהה לסשני האימון. ללא תיוג מרכזי כדור ידני (ball_centers), לא נמדדה כאן שגיאת מיקום בפיקסלים; '
            'שכבת זיהוי האירועים (Contact NMS, Wall Impulse ו-Pairing) עובדת על תצפיות Raw בלבד.</p>'
            '<p class="review-scroll-hint">אפשר לגלול את טבלת המספרים הצידה כדי לראות את כל ההשוואה.</p>'
            '<div class="review-table-block review-table-scroll" tabindex="0" role="region" '
            'aria-label="טבלת זמינות מעקב">'
            '<table class="review-table review-results"><caption>'
            '<bdi dir="ltr">Track Availability Comparison</bdi></caption>'
            '<thead><tr><th scope="col">חלופה</th><th scope="col">פריימים זמינים</th>'
            '<th scope="col">כיסוי</th><th scope="col">תצפיות</th><th scope="col">תחזיות</th>'
            '<th scope="col">ללא מסלול</th><th scope="col">מקטעים</th><th scope="col">אתחולי Recovery</th></tr></thead>'
            f'<tbody>{rendered_rows}</tbody></table></div>'
            '<div class="review-decision-box">'
            f'<h4>סיכום זמינות ב־{esc(sid)}:</h4>'
            '<ul class="review-decision-list">'
            f'<li><strong>תצפיות משויכות וזמינות:</strong> Kalman הפיק {base["track_available_frames"]:,} / {total:,} פריימים '
            f'({base["observed_frames"]} תצפיות + {base["predicted_frames"]} תחזיות); '
            f'Recovery הוסיף {delta_obs:+} תצפיות ו-{delta_avail:+} פריימים זמינים ({rec["recovered_frames"]} אתחולים).</li>'
            '<li><strong>שימוש באירועים:</strong> בדיקת האירועים בסשן זה הוכיחה שוב ש-Raw עדיף על Kalman/Recovery '
            'לזיהוי מגעים ופגיעות קיר, ולכן Recovery נותר כבוי כברירת מחדל.</li>'
            '</ul></div>'
            f'<p class="review-note">קבצי מקור: {source_links}</p>'
            '<p class="review-limit">זמינות פלט מתארת בכמה פריימים המסנן החזיר נקודה ואינה מוכיחה דיוק מיקום בפיקסלים.</p>'
            '</dialog>'
        )

    comparisons_table = build_comparisons_table(item["comparisons"])
    extra_dialogs = "".join(
        build_session_eval_dialog(sid, item[f"{sid}_evaluation"])
        for sid in ("session02", "session06")
        if item.get(f"{sid}_evaluation")
    ) + "".join(
        build_availability_dialog(sid)
        for sid in ("session03", "session04", "session05")
        if sid in loaded_metrics and not item.get(f"{sid}_evaluation")
    )
    return (
        '<details class="accordion test-review-details" id="tracking-tests-details">'
        '<summary data-summary-meta="סיכום לפי סשן · זיהוי ומעקב">בדיקות זיהוי כדור</summary><div>'
        '<section class="test-review" id="tracking-test-review" aria-label="Tracking Tests &amp; Experiments">'
        + session_table +
        '<dialog class="error-review-dialog test-review" id="ball-session01-dialog" '
        'aria-labelledby="ball-session01-title" dir="rtl">'
        '<header><h3 id="ball-session01-title">Session01 · בדיקות זיהוי כדור ודיוק המעקב · 71 תיוגים</h3>'
        '<button type="button" data-close-ball-tests autofocus>סגירה ×</button></header>'
        f'<p class="review-intro">{esc(item["intro"])}</p>'
        '<div class="review-table-block review-table-scroll" tabindex="0" role="region" '
        'aria-label="טבלת ניסויי מעקב">'
        '<table class="review-table review-methods"><caption>'
        + review_heading('Experiment Log', 'הניסויים שביצענו') + '</caption>'
        '<thead><tr><th scope="col">ניסוי</th>'
        '<th scope="col">מה שינינו</th><th scope="col">מה למדנו</th>'
        f'</tr></thead><tbody>{tests}</tbody></table></div>'
        '<p class="review-scroll-hint">אפשר לגלול את טבלת המספרים הצידה כדי לראות את כל ההשוואה.</p>'
        + comparisons_table +
        f'<p class="review-limit">{esc(item["comparison_title"])}</p>'
        f'<p class="review-note">{esc(item["availability"])}</p>'
        f'<p class="review-note">{esc(item["code_checks"])}</p>'
        + _render_decision_box(item)
        + f'<p class="review-limit">{esc(item["limitation"])}</p></dialog>'
        + extra_dialogs +
        '<script>(()=>{'
        'document.querySelectorAll("[data-ball-dialog]").forEach(link=>{'
        'const dialog=document.getElementById(link.dataset.ballDialog);'
        'if(!dialog||link.dataset.bound)return;link.dataset.bound="true";'
        'link.addEventListener("click",event=>{event.preventDefault();dialog.showModal();});'
        'dialog.querySelector("[data-close-ball-tests]").addEventListener("click",()=>dialog.close());'
        'dialog.addEventListener("close",()=>link.focus());'
        'dialog.addEventListener("click",event=>{if(event.target!==dialog)return;'
        'const box=dialog.getBoundingClientRect();'
        'if(event.clientX<box.left||event.clientX>box.right||event.clientY<box.top||event.clientY>box.bottom)dialog.close();});'
        '});})();</script></section></div></details>'
    )


def build_event_detection_flow(items: list[dict]) -> str:
    cards = "".join(
        '<article class="event-method-card">'
        f'<span class="event-method-label" dir="ltr">{esc(item["label"])}</span>'
        f'<h3>{esc(item["title"])} '
        f'<bdi dir="ltr">{esc(item["english_title"])}</bdi></h3>'
        f'<p>{esc(item["body"])}</p>'
        f'<small class="event-method-status" data-state="{esc(item["state"])}">'
        f'{esc(item["status"])}</small></article>'
        for item in items
    )
    return (
        '<div id="event-detection-flow">'
        f'{cards}</div>'
    )


def build_contact_review(item: dict) -> str:
    """Render the frozen event experiment identically in both active reports."""
    contact_rows = []
    wall_rows = []
    session_runs = item.get("session_runs", {})
    wall_session_runs = item.get("wall_session_runs", {})
    for session in item["visual_timeline"]["sessions"]:
        session_id = session["session_id"]
        annotation_path = PROJECT_ROOT / "data/annotations" / f"{session_id}.annotations.v2.json"
        sealed_path = PROJECT_ROOT / "data/annotations/sealed_test" / f"{session_id}.annotations.v2.json"
        if sealed_path.exists():
            annotation_path = sealed_path
        revision_path = PROJECT_ROOT / "data/annotations/revisions" / f"{session_id}.annotations.r3.json"
        if revision_path.exists():
            annotation_path = revision_path
        events = json.loads(annotation_path.read_text(encoding="utf-8"))["events"] if annotation_path.exists() else None
        for event_type, label in (("contact", "מגע מחבט"), ("wall_impact", "פגיעה בקיר")):
            truth = str(sum(e["event_type"] == event_type and e.get("certainty") == "certain" for e in events)) if events is not None else "לא תויג"
            if session_id == "session07":
                truth = "מוחרג"
            run_map = session_runs if event_type == "contact" else wall_session_runs
            if session_id in run_map:
                run_results = json.loads((PROJECT_ROOT / run_map[session_id] / "results.json").read_text(encoding="utf-8"))
                methods = []
                for key, method_en in (("raw", "RF-DETR (Raw)"), ("kalman", "Kalman"), ("recovery", "Kalman + Recovery")):
                    r = run_results[key]
                    ev = r["evaluation"]["3"]
                    methods.append({
                        "method_en": method_en,
                        "candidates": r["candidates"],
                        "events": len(r["event_frames"]),
                        "tp": ev["tp"],
                        "fp": ev["fp"],
                        "fn": ev["fn"],
                        "precision": f'{ev["precision"] * 100:.1f}%'.replace(".0%", "%"),
                        "recall": f'{ev["recall"] * 100:.1f}%'.replace(".0%", "%"),
                    })
            elif session_id == "session01" and event_type == "contact":
                methods = item["rows"]
            else:
                methods = [None]
            target_list = contact_rows if event_type == "contact" else wall_rows
            for method in methods:
                if method is not None:
                    values = [str(method[k]) for k in ("candidates", "events", "tp", "fp", "fn", "precision", "recall")]
                    method_name = method["method_en"]
                    reference = str(method["tp"] + method["fn"])
                else:
                    state = "מוחרג" if session_id == "session07" else "בדיקה סופית נעולה" if session_id == "session05" else "אין גלאי קיר פעיל" if event_type == "wall_impact" else "טרם נבדק"
                    values = ["-", state, "-", "-", "-", "-", "-"]
                    method_name = "טרם הורץ"
                    reference = truth
                target_list.append(
                    f'<tr><th scope="row"><bdi dir="ltr">{esc(session_id)}</bdi></th>'
                    f'<td>{label}</td><td><bdi dir="ltr">{esc(method_name)}</bdi></td><td>{reference}</td>'
                    + ''.join(f'<td><bdi dir="auto">{esc(value)}</bdi></td>' for value in values)
                    + '</tr>'
                )
    table_headings = ''.join(
        f'<th scope="col">{heading}</th>' for heading in
        ("סרטון", "אירוע", "חלופה", "אמת", "מועמדים לפני קיבוץ", "חיזוי אחרי קיבוץ", "TP", "FP", "FN", "Precision", "Recall")
    )
    event_summary_trigger = (
        '<p class="error-review-trigger"><a href="#event-session-results-dialog" '
        'id="event-session-results-link" aria-haspopup="dialog" aria-controls="event-session-results-dialog">'
        'פתיחת תוצאות לפי סשן</a></p>'
    )
    event_summary_dialog = (
        '<dialog class="error-review-dialog test-review" id="event-session-results-dialog" '
        'aria-labelledby="event-session-results-title" dir="rtl">'
        '<header><h3 id="event-session-results-title">תוצאות מגע וקיר לפי סשן</h3>'
        '<button type="button" data-close-results autofocus>סגירה ×</button></header>'
        '<h4 style="margin:0.25rem 0 0.5rem;font-size:0.95rem;">1. תוצאות מגע מחבט לפי סשן</h4>'
        '<div class="review-table-block review-table-scroll" tabindex="0" role="region" '
        'aria-label="תוצאות מגע מחבט לפי סרטון"><table class="review-table" id="event-session-results">'
        '<caption>1. תוצאות מגע מחבט לפי סשן · התאמה בטווח ±3 פריימים</caption><thead><tr>'
        + table_headings
        + '</tr></thead><tbody>' + ''.join(contact_rows) + '</tbody></table></div>'
        '<h4 style="margin:1.25rem 0 0.5rem;font-size:0.95rem;">2. תוצאות פגיעה בקיר לפי סשן</h4>'
        '<div class="review-table-block review-table-scroll" tabindex="0" role="region" '
        'aria-label="תוצאות פגיעה בקיר לפי סרטון"><table class="review-table" id="wall-session-results">'
        '<caption>2. תוצאות פגיעה בקיר לפי סשן · התאמה בטווח ±3 פריימים</caption><thead><tr>'
        + table_headings
        + '</tr></thead><tbody>' + ''.join(wall_rows) + '</tbody></table></div>'
        '<p class="review-limit">אמת: אירועים שסומנו כוודאיים בתיוגי הטיוטה; ביקורת תיוג מלאה עדיין פתוחה. '
        'TP: התאמות, FP: חיזויים ללא התאמה, FN: אירועים שהוחמצו. '
        'שדות שלא נבדקו מסומנים בטקסט ואינם אפס. ניסויי הקיר ההיסטוריים נשמרים בראיות בלבד.</p>'
        '<p class="review-scroll-hint">אפשר לגלול את טבלאות המספרים הצידה כדי לראות את כל ההשוואה.</p>'
        '</dialog><script>(()=>{'
        'const dialog=document.getElementById("event-session-results-dialog");'
        'if(!dialog||dialog.dataset.bound)return;dialog.dataset.bound="true";'
        'let activeTrigger=null;'
        'document.addEventListener("click",event=>{'
        'const trigger=event.target.closest("#event-session-results-link,[data-open-wall-results]");'
        'if(!trigger)return;event.preventDefault();activeTrigger=trigger;dialog.showModal();});'
        'dialog.querySelector("[data-close-results]").addEventListener("click",()=>dialog.close());'
        'dialog.addEventListener("close",()=>{if(activeTrigger)activeTrigger.focus();});'
        'dialog.addEventListener("click",event=>{if(event.target!==dialog)return;'
        'const box=dialog.getBoundingClientRect();'
        'if(event.clientX<box.left||event.clientX>box.right||event.clientY<box.top||event.clientY>box.bottom)dialog.close();});'
        '})();</script>'
    ).replace("—", "-")
    error_rows = "".join(
        f'<tr><th scope="row"><a href="{esc(row["image"])}">'
        f'<bdi dir="ltr">Frame {row["frame"]}</bdi></a></th>'
        f'<td>{esc(row["finding"])}</td><td>{esc(row["meaning"])}</td></tr>'
        for row in item.get("error_review", [])
    )
    error_review = (
        '<p class="error-review-trigger"><a href="#contact-error-review-dialog" '
        'id="contact-error-review-link" aria-haspopup="dialog" aria-controls="contact-error-review-dialog">'
        'פתיחת סקירת השגיאות · 4 מקרים</a></p>'
        '<dialog class="error-review-dialog test-review" id="contact-error-review-dialog" '
        'aria-labelledby="contact-error-review-title" dir="rtl">'
        '<header><h3 id="contact-error-review-title">סקירת שגיאות · Session01</h3>'
        '<button type="button" data-close-error-review autofocus>סגירה ×</button></header>'
        f'<p class="review-note">{esc(item["grouping"])}</p>'
        '<div class="review-table-block review-table-scroll" tabindex="0" role="region" '
        'aria-label="סקירת שגיאות מגעים">'
        '<table class="review-table" style="min-width:640px">'
        '<caption style="position:static;width:auto;height:auto;clip-path:none">'
        'סקירת שגיאות · Error Review</caption><thead><tr>'
        '<th scope="col">פריים וראיה</th><th scope="col">מה מצאנו</th>'
        '<th scope="col">מה המשמעות</th></tr></thead>'
        f'<tbody>{error_rows}</tbody></table></div>'
        f'<p class="review-limit">{esc(item.get("error_review_note", ""))}</p>'
        '</dialog><script>(()=>{'
        'const link=document.getElementById("contact-error-review-link");'
        'const dialog=document.getElementById("contact-error-review-dialog");'
        'if(!link||!dialog||link.dataset.bound)return;link.dataset.bound="true";'
        'link.addEventListener("click",event=>{event.preventDefault();dialog.showModal();});'
        'dialog.querySelector("[data-close-error-review]").addEventListener("click",()=>dialog.close());'
        'dialog.addEventListener("close",()=>link.focus());'
        'dialog.addEventListener("click",event=>{if(event.target!==dialog)return;'
        'const box=dialog.getBoundingClientRect();'
        'if(event.clientX<box.left||event.clientX>box.right||event.clientY<box.top||event.clientY>box.bottom)dialog.close();});'
        '})();</script>'
    ) if error_rows else ""
    next_note = (
        f'<p class="review-note">{esc(item["next"])}</p>' if item.get("next") else ""
    )
    timeline = build_event_timeline(item)
    decision_html = _render_decision_box(item)
    return (
        '<details class="accordion test-review-details" id="contact-tests-details">'
        '<summary data-summary-meta="Train + Validation + Final Test (6 סשנים)">בדיקות מגעי מחבט</summary><div>'
        '<section class="test-review" id="contact-event-review" dir="rtl" '
        'aria-label="Contact Detection Tests">'
        f'<p class="review-intro">{esc(item["intro"])}</p>'
        + timeline
        + event_summary_trigger
        + error_review
        + decision_html +
        f'<p class="review-limit">{esc(item["limitation"])}</p>'
        + next_note + '</section></div></details>'
        + event_summary_dialog
    )


def image_data_uri(relative_path: str) -> str:
    path = PROJECT_ROOT / relative_path
    if not path.exists():
        return ""
    mime = mimetypes.guess_type(path.name)[0] or "application/octet-stream"
    encoded = base64.b64encode(path.read_bytes()).decode("ascii")
    return f"data:{mime};base64,{encoded}"


def build_wall_geometry(item: dict[str, object]) -> str:
    points = "".join(f"<li>{esc(value)}</li>" for value in item["point_order"])
    method = "".join(f"<li>{esc(value)}</li>" for value in item["method"])
    reasons = "".join(f"<li>{esc(value)}</li>" for value in item["why"])
    speed = item["speed"]
    limits = "".join(f"<li>{esc(value)}</li>" for value in speed["limitations"])
    rows = speed["rows"]
    bars = "".join(
        f'<div class="speed-row"><span dir="ltr">{esc(row["distance_m"])} m</span>'
        f'<i aria-hidden="true"></i><b dir="ltr">{esc(row["speed_kmh"])} km/h</b></div>'
        for row in rows
    )
    table_rows = "".join(
        f'<tr><td dir="ltr">{esc(row["distance_m"])} m</td>'
        f'<td dir="ltr">{esc(row["speed_kmh"])} km/h</td></tr>'
        for row in rows
    )
    source = image_data_uri(str(item["image_path"]))
    image = (
        f'<img src="{source}" alt="{esc(item["image_alt"])}">'
        if source
        else '<div class="missing-image">תמונת הכיול טרם נוצרה</div>'
    )
    return f"""
  <section class="wall-geometry" id="wall-geometry">
    <h2>{esc(item['title'])}</h2>
    <p class="section-lead">{esc(item['summary'])}</p>
    <div class="geometry-grid">
      <figure>{image}<figcaption>{esc(item['caption'])}</figcaption></figure>
      <div>
        <h3>ארבע נקודות, מיפוי אחד</h3>
        <ol class="point-list">{points}</ol>
        {formula_card(item['formula'], 'מיפוי הומוגרפי')}
        <ol>{method}</ol>
      </div>
    </div>
    <div class="scope-note"><b>גבול הטענה:</b> {esc(item['scope_note'])}</div>
    <div class="why-grid">
      <article><h3>למה עשינו את זה</h3><ul>{reasons}</ul></article>
      <article class="input-card">
        <span>שדה בממשק</span>
        <h3>{esc(speed['input_label'])}</h3>
        <strong dir="ltr">{esc(speed['input_range'])}</strong>
        <p>{esc(speed['input_rule'])}</p>
      </article>
    </div>
    <div class="speed-panel">
      <div>
        <h3>{esc(speed['title'])}</h3>
        {formula_card(speed['formula'], 'מהירות משוערת')}
        <p>{esc(speed['method'])}</p>
        <p>{esc(speed['example_summary'])}</p>
      </div>
      <div class="speed-chart" role="img" aria-label="מהירות משוערת עבור מרחקים של 2, 4 ו-6 מטר כאשר זמן המעוף הוא 0.60 שניות">
        {bars}
      </div>
    </div>
    <table class="compact-table">
      <caption>טבלת נתונים חלופית לגרף הרגישות</caption>
      <thead><tr><th>מרחק שהוזן</th><th>מהירות משוערת</th></tr></thead>
      <tbody>{table_rows}</tbody>
    </table>
    <div class="limitations"><h3>מה עלול להשפיע על התוצאה</h3><ul>{limits}</ul></div>
  </section>"""


def build_wall_review(item: dict) -> str:
    """Render empirical wall-impact detection and class separation (wall vs floor vs racket vs prep)."""
    review = item.get("impulse_review")
    if not review:
        return ""
    cards = "".join(
        f'<article class="wall-sep-card wall-sep-card--{esc(c["kind"])}">'
        f'<span class="wall-sep-badge">{esc(c["badge"])}</span>'
        f'<h4>{esc(c["title"])}</h4>'
        f'<p><strong>האות בנתונים:</strong> {esc(c["signal"])}</p>'
        f'<p><strong>איך הפרדנו אמפירית:</strong> {esc(c["filter"])}</p>'
        f'<p class="wall-sep-outcome">{esc(c["outcome"])}</p>'
        '</article>'
        for c in review["categories"]
    )
    formula = formula_card(review["formula"], "Wall impulse detection formula")
    return (
        '<details class="accordion test-review-details" id="wall-impulse-details">'
        '<summary data-summary-meta="Train + Validation + Final Test · 41/65 TP · 0 FP (Precision 100%)">זיהוי פגיעות בקיר וההבחנה מרצפה, מחבט והכנה</summary><div>'
        '<section class="test-review" id="wall-impulse-methodology" dir="rtl" '
        'aria-label="Wall Impact Detection and Class Separation">'
        f'<h3>{esc(review["title"])}</h3>'
        f'<p class="review-intro">{esc(review["intro"])}</p>'
        f'{formula}'
        f'<div class="wall-separation-grid">{cards}</div>'
        '<p class="error-review-trigger">'
        '<a href="#event-session-results-dialog" data-open-wall-results '
        'aria-haspopup="dialog" aria-controls="event-session-results-dialog">'
        'פתיחת טבלאות תוצאות מגע ופגיעת קיר לפי סשן</a></p>'
        + _render_decision_box(review) +
        f'<p class="review-limit">{esc(review["limitation"])}</p>'
        '</section></div></details>'
    )


def build_wall_review_content(item: dict) -> str:
    review_video = (
        f'<p class="review-note"><a href="{esc(item["review_video"])}">'
        'צפייה ברצף 590-639 בהילוך איטי</a> · פריים 613 מופיע כ־2.3 שניות מתחילת הקטע.</p>'
    ) if item.get("review_video") else ""
    guide = item.get("reading_guide")
    introduction = build_wall_reading_guide(item) if guide else ""
    technical_start = ('<details class="review-metrics-details"><summary>פירוש עמודות הטבלה · Metric Definitions</summary>'
                       + '<dl class="wall-metric-terms">'
                       + ''.join(f'<div><dt><bdi dir="ltr">{esc(term["term"])}</bdi></dt>'
                                 f'<dd>{esc(term["meaning"])}</dd></div>' for term in guide["terms"])
                       + '</dl></details>') if guide else ""
    rows = "".join(
        '<tr><th scope="row">' + review_heading(row["method_en"], row["region"]) + '</th>'
        + ''.join('<td class="review-number-cell'
                  + ((' review-outcome review-positive' if row['tp'] else ' review-outcome review-negative')
                     if key in ('tp', 'recall') else ' review-outcome review-missed' if key == 'fn' else '')
                  + '"><bdi dir="ltr"><span class="review-number">'
                  + esc(str(row[key]).removesuffix('%')) + '</span>'
                  + ('<span class="review-unit">%</span>' if str(row[key]).endswith('%') else '')
                  + '</bdi></td>'
                  for key in ("candidates", "events", "tp", "fp", "fn", "precision", "recall"))
        + '</tr>' for row in item["rows"]
    )
    return (
        f'<div id="{esc(item.get("id", "wall-vertical-results"))}">'
        + introduction + technical_start +
        '<div class="review-table-block review-table-scroll" tabindex="0" role="region" '
        'aria-label="תוצאות ניסוי שינוי כיוון בקיר">'
        '<table class="review-table review-results review-contact-results">'
        '<caption style="position:static;width:auto;height:auto;clip-path:none">'
        + esc(item.get('label', 'Vertical Reversal')) + '</caption><thead><tr>'
        + ''.join('<th scope="col">' + review_heading(en, he) + '</th>' for en, he in (
            ('Method / ROI', 'מקור מיקום ואזור קיר'), ('Candidates', 'לפני קיבוץ'),
            ('Events', 'אחרי קיבוץ'), ('TP', f'התאמות מתוך {item.get("reference_count", 5)}'), ('FP', 'ללא התאמה'),
            ('FN', 'פגיעות שהוחמצו'), ('Precision', 'דיוק הזיהויים'), ('Recall', 'כיסוי הפגיעות'),
        ))
        + f'</tr></thead><tbody>{rows}</tbody></table></div>'
        f'<p class="review-note">{esc(item["tolerance_note"])}</p>'
        f'<p class="review-decision"><strong>{esc(item["decision"])}</strong></p>'
        f'<p class="review-limit">{esc(item["limitation"])}</p>'
        + review_video + '</div>'
    )


def build_wall_reading_guide(item: dict) -> str:
    guide = item["reading_guide"]
    images = ''.join(
        '<figure>'
        f'<a href="{esc(figure["image"])}" aria-label="{esc(figure["title"])} - פתיחת פריים מלא">'
        f'<img src="{esc(figure["image"])}" alt="{esc(figure["alt"])}" loading="lazy" '
        f'style="object-position:center {esc(figure["position"])}"></a>'
        f'<figcaption><strong>{esc(figure["title"])}</strong>{esc(figure["caption"])}'
        '<small>פריים מקור ללא סימוני מודל. לחיצה פותחת תמונה מוגדלת.</small></figcaption></figure>'
        for figure in item["illustrations"]
    )
    return (
        f'<div class="wall-evidence-grid">{images}</div>'
        '<div class="wall-reading-guide">'
        f'<p><strong>{esc(guide["purpose"])}</strong></p><div class="wall-rule-list">'
        + ''.join(f'<p><bdi dir="ltr">{esc(rule["term"])}</bdi>: {esc(rule["meaning"])}</p>'
                  for rule in guide["rules"])
        + f'</div><p>{esc(guide["sources"])}</p></div>'
        + f'<p class="review-note"><strong>{esc(guide["example"])}</strong></p>'
    )


def build_frame_evidence_gallery(gallery: dict[str, object]) -> str:
    """Render the 4-frame evidence gallery and diagnostic table explaining successes & misses."""
    cards_html = []
    for card in gallery["cards"]:
        tone = esc(card["badge_tone"])
        cards_html.append(
            '<article class="frame-evidence-card">'
            '<div class="frame-evidence-top">'
            f'<span class="frame-evidence-badge frame-evidence-badge--{tone}" dir="ltr">{esc(card["badge"])}</span>'
            f'<span class="frame-evidence-frame" dir="ltr">FRAME {esc(card["frame"])}</span>'
            '</div>'
            '<div class="img-wrap frame-evidence-media">'
            f'<img src="{esc(card["image"])}" alt="{esc(card["alt"])}" loading="lazy">'
            '</div>'
            f'<h4>{esc(card["title"])}</h4>'
            f'<p>{esc(card["description"])}</p>'
            '</article>'
        )
    rows_html = "".join(
        '<tr>'
        f'<th scope="row">{esc(row["case"])}</th>'
        f'<td>{esc(row["evidence"])}</td>'
        f'<td>{esc(row["next_check"])}</td>'
        '</tr>'
        for row in gallery["table_rows"]
    )
    return (
        '<section class="test-review frame-evidence-gallery" id="frame-evidence-gallery" '
        'aria-labelledby="frame-evidence-title" dir="rtl">'
        f'<h3 id="frame-evidence-title">{esc(gallery["title"])}</h3>'
        f'<p class="frame-evidence-intro">{esc(gallery["intro"])}</p>'
        f'<div class="frame-evidence-grid">{"".join(cards_html)}</div>'
        '<div class="review-table-block review-table-scroll frame-evidence-table-wrap" tabindex="0" '
        'role="region" aria-label="אבחון כשלים טמפורליים">'
        '<table class="review-table" id="frame-failure-diagnostics">'
        f'<caption style="position:static;width:auto;height:auto;clip-path:none;text-align:start;padding:.65rem 1rem;font-weight:700;">{esc(gallery["table_caption"])}</caption>'
        '<thead><tr><th scope="col">מקרה כשל</th><th scope="col">הראיה בפריימים</th><th scope="col">הבדיקה / הצעד ההנדסי הבא</th></tr></thead>'
        f'<tbody>{rows_html}</tbody></table></div>'
        '</section>'
    )


def build_ball_tracking_methodology(
    item: dict[str, object],
    review: dict,
    wall_review: dict,
    frame_gallery: dict[str, object] | None = None,
) -> str:
    cards = []
    for index, card in enumerate(item["cards"], 1):
        formulas = "".join(
            formula_card(formula, f"{card['tag']} formula")
            for formula in card.get("formulas", [])
        )
        bullets = "".join(f"<li>{esc(value)}</li>" for value in card["bullets"])
        cards.append(
            f'<article class="tracking-card tracking-card-{index}">'
            f'<span class="tracking-tag" dir="ltr">{esc(card["tag"])}</span>'
            f'<h3>{esc(card["title"])}</h3>'
            f'<p>{esc(card["body"])}</p>'
            f'<div class="tracking-formulas">{formulas}</div>'
            f'<ul>{bullets}</ul>'
            f'<div class="tracking-output"><b>פלט:</b> {esc(card["output"])}</div>'
            '</article>'
        )
    return f"""
  <section class="ball-tracking-methodology" id="ball-tracking-methodology">
    <div class="tracking-heading">
      <div>
        <h2>{esc(item['title'])}</h2>
        <p class="section-lead">{esc(item['lead'])}</p>
      </div>
      <span class="status progress">{esc(item['status'])}</span>
    </div>
    <div class="tracking-principle"><b>עקרון תכנוני:</b> {esc(item['principle'])}</div>
    {build_event_detection_flow(item['event_detection_flow'])}
    {build_contact_review(review)}
    {build_wall_review(wall_review)}
    {build_frame_evidence_gallery(frame_gallery) if frame_gallery else ''}
    <div class="tracking-grid">{''.join(cards)}</div>
  </section>"""


def build_metrics_methodology(item: dict[str, object]) -> str:
    cards = []
    for card in item["cards"]:
        formulas = "".join(
            formula_card(formula, f"נוסחת {card['label']}")
            for formula in card["formulas"]
        )
        bullets = "".join(f"<li>{esc(value)}</li>" for value in card["bullets"])
        cards.append(
            '<article class="method-card">'
            f'<header><div><small>{esc(card["label"])}</small>'
            f'<h3>{esc(card["title"])}</h3></div></header>'
            f'<div class="method-formulas">{formulas}</div>'
            f'<p>{esc(card["body"])}</p><ul>{bullets}</ul>'
            f'<div class="method-caveat"><b>גבול הטענה:</b> {esc(card["caveat"])}</div>'
            '</article>'
        )
    return f"""
  <section class="metrics-methodology" id="metrics-methodology">
    <div class="method-heading">
      <div>
        <h2>{esc(item['title'])}</h2>
        <p class="section-lead">{esc(item['lead'])}</p>
      </div>
      <span class="status progress">{esc(item['status'])}</span>
    </div>
    <div class="scope-note"><b>כלל דיווח:</b> {esc(item['scope_note'])}</div>
    <div class="method-grid">{''.join(cards)}</div>
  </section>"""


def build_temporal_pipeline(item: dict[str, object]) -> str:
    flow = "".join(
        '<li class="temporal-step">'
        f'<span class="step-number" dir="ltr">{esc(step["number"])}</span>'
        f'<h3>{esc(step["title"])}</h3>'
        f'<p>{esc(step["detail"])}</p></li>'
        for step in item["flow"]
    )
    formulas = "".join(
        formula_card(formula, "נוסחת זמן ומסלול") for formula in item["formulas"]
    )
    signals = "".join(
        f'<li>{esc(signal)}</li>' for signal in item["supporting_signals"]
    )
    sub_stages = "".join(
        '<article class="temporal-card">'
        f'<span>{esc(stage["id"])}</span><h3><bdi dir="ltr">{esc(stage["title"])}</bdi></h3>'
        f'<p>{esc(stage["body"])}</p>'
        f'<div><b>ראיות שנאסוף:</b> {esc(stage["evidence"])}</div>'
        '</article>'
        for stage in item["sub_stages"]
    )
    return f"""
  <section class="temporal-pipeline" id="temporal-pipeline">
    <div class="temporal-heading">
      <div>
        <h2>{esc(item['title'])}</h2>
        <p class="section-lead">{esc(item['lead'])}</p>
      </div>
      <span class="status progress">{esc(item['status'])}</span>
    </div>
    <p class="temporal-claim">{esc(item['core_claim'])}</p>
    <ol class="temporal-flow" aria-label="המעבר מזיהוי פריים בודד לזיהוי אירועים">
      {flow}
    </ol>
    <div class="temporal-math">
      <div><h3>איך הפריימים הופכים לזמן</h3><div class="formula-strip">{formulas}</div></div>
      <div class="scope-note"><b>גבול הטענה:</b> {esc(item['scope_note'])}</div>
    </div>
    <div class="signal-panel">
      <h3>אותות שמחזקים את ההחלטה</h3>
      <ul>{signals}</ul>
    </div>
    <div class="temporal-cards">{sub_stages}</div>
    <div class="calibration-note"><b>כלל כיול:</b> {esc(item['calibration_note'])}</div>
  </section>"""


def enrich_live_progress(data: dict[str, object]) -> None:
    annotation_paths = list(
        (PROJECT_ROOT / "data/annotations").glob("session*.annotations.v2.json")
    )
    annotation_paths += list(
        (PROJECT_ROOT / "data/annotations/sealed_test").glob("session*.annotations.v2.json")
    )
    payloads = [json.loads(path.read_text(encoding="utf-8")) for path in annotation_paths]
    for session_id, revision in data.get("annotation_revisions", {}).items():
        revision_path = PROJECT_ROOT / revision["path"]
        raw = revision_path.read_bytes()
        if hashlib.sha256(raw).hexdigest().upper() != revision["sha256"]:
            raise ValueError("Report annotation revision hash mismatch")
        payload = json.loads(raw)
        if payload["session_id"] != session_id or payload["split"] != "train":
            raise ValueError("Report revision must match its training session")
        payloads = [p for p in payloads if p["session_id"] != session_id] + [payload]
    labeled = [payload for payload in payloads if payload.get("events")]
    contacts = sum(
        event["event_type"] == "contact"
        for payload in labeled
        for event in payload["events"]
    )
    impacts = sum(
        event["event_type"] == "wall_impact"
        for payload in labeled
        for event in payload["events"]
    )
    calibrations = list((PROJECT_ROOT / "data/calibration").glob("session*.wall.v1.json"))
    calibrations += list(
        (PROJECT_ROOT / "data/calibration/sealed_test").glob("session*.wall.v1.json")
    )
    for item in data["readiness"]:
        if item["component"] == "Ground truth":
            gt_session_note = (
                f"כל {len(labeled)} הסרטונים מתויגים כולל session05 (Final Test)"
                if any(p.get("session_id") == "session05" for p in labeled)
                else f"{len(labeled)} סרטונים מתויגים, ללא תיוג אירועים ב־session05 הסגור"
            )
            item.update(
                status="מעבר ראשון הושלם לכל הסשנים; ביקורת שנייה פתוחה" if any(p.get("session_id") == "session05" for p in labeled) else "מעבר ראשון הושלם; ביקורת שנייה פתוחה",
                tone="progress",
                evidence=(
                    f"{contacts} contacts, {impacts} wall impacts (r3); "
                    f"{len(calibrations)} Wall ROI calibrations; "
                    f"{gt_session_note}"
                ),
            )
    for stage in data["stages"]:
        if stage["id"] == "03":
            stage.update(
                status="בתהליך",
                summary=(
                    f"נוצרו schema v2, כלי תיוג עיוור לתחזיות ובקרת Wall ROI. "
                    f"עד כה הושלם מעבר תיוג ראשון ב-{len(labeled)} מתוך 6 sessions."
                ),
                evidence=[
                    "docs/ANNOTATION_GUIDE.md",
                    "data/annotations/schema_v2.json",
                    f"{contacts} מגעים ו-{impacts} פגיעות קיר עברו בדיקת חוזה",
                    f"{len(calibrations)} קובצי Wall ROI עברו בדיקה גאומטרית",
                ],
                decision=(
                    "להשאיר את הקבצים במצב draft עד מעבר ביקורת שני; "
                    "ה-final test נשאר sealed ואינו משתתף בכיוון המערכת."
                ),
            )


REPORT_CSS = r"""
:root {
  color-scheme: dark;
  --page: #07110e;
  --paper: #0b1713;
  --surface: #101f1a;
  --surface-raised: #142720;
  --ink: #edf7f1;
  --muted: #9fb1a8;
  --line: #274238;
  --line-strong: #36594b;
  --soft: #13241e;
  --accent: #58d3a1;
  --accent-deep: #58d3a1;
  --accent-soft: #173c2f;
  --formula: #07100e;
  --formula-ink: #edfff7;
  --radius: 14px;
  --radius-control: 8px;
}
* { box-sizing: border-box; }
html { scroll-behavior: smooth; font-size: 16px; background: var(--page); }
body { margin: 0; background: var(--page); color: var(--ink); font-family: "Segoe UI", Arial, "Noto Sans Hebrew", sans-serif; line-height: 1.64; }
body::before { content: ""; position: fixed; inset: 0; z-index: -1; pointer-events: none; background: radial-gradient(circle at 88% 7%, rgba(88, 211, 161, .09), transparent 28%); }
a { color: inherit; }
.skip-link { position: fixed; inset-block-start: 10px; inset-inline-start: 10px; z-index: 30; transform: translateY(-180%); padding: 10px 14px; border-radius: var(--radius-control); background: var(--accent); color: #06120e; font-weight: 800; }
.skip-link:focus { transform: translateY(0); }
.scroll-progress { position: fixed; inset: 0 0 auto; z-index: 20; height: 3px; transform-origin: right; scale: 0 1; background: var(--accent); animation: report-progress linear; animation-timeline: scroll(root); }
@keyframes report-progress { to { scale: 1 1; } }
.report-shell { width: min(1540px, calc(100% - 32px)); margin: 16px auto; display: grid; grid-template-columns: 250px minmax(0, 1fr); align-items: start; }
.report-nav { position: sticky; top: 16px; min-height: calc(100dvh - 32px); padding: 24px 20px; border: 1px solid var(--line); border-inline-end: 0; border-radius: var(--radius) 0 0 var(--radius); background: rgba(10, 25, 20, .94); backdrop-filter: blur(18px); }
.brand { display: grid; gap: 4px; padding: 4px 4px 22px; border-bottom: 1px solid var(--line); }
.brand strong { color: var(--ink); font-size: 1rem; letter-spacing: -.02em; }
.brand span { color: var(--muted); font-size: .82rem; }
.brand strong, .brand span { overflow-wrap: anywhere; }
.report-nav ul { list-style: none; padding: 18px 0 0; margin: 0; display: grid; gap: 2px; }
.report-nav a { position: relative; display: block; padding: 9px 12px; border-radius: var(--radius-control); color: var(--muted); text-decoration: none; font-size: .86rem; transition: color .2s ease, background .2s ease, transform .2s ease; }
.report-nav a:hover, .report-nav a:focus-visible, .report-nav a[aria-current="true"] { background: var(--accent-soft); color: var(--ink); outline: none; transform: translateX(-2px); }
.report-nav a[aria-current="true"]::after { content: ""; position: absolute; inset-block: 8px; inset-inline-end: 0; width: 2px; background: var(--accent); }
main { overflow: hidden; border: 1px solid var(--line); border-radius: 0 var(--radius) var(--radius) 0; background: var(--paper); box-shadow: 0 30px 90px rgba(0, 0, 0, .28); }
section { position: relative; padding: 72px clamp(28px, 5vw, 78px); border-top: 1px solid var(--line); }
.hero { border-top: 0; padding-top: 44px; }
.hero-grid { display: grid; grid-template-columns: minmax(0, 1.08fr) minmax(310px, .92fr); gap: clamp(32px, 5vw, 72px); align-items: end; }
.meta-line { margin: 0 0 18px; color: var(--accent); font: 700 .78rem/1.4 Consolas, "Segoe UI", monospace; letter-spacing: .02em; }
h1 { max-width: 12ch; margin: 0 0 22px; font-size: clamp(2.9rem, 5.6vw, 5.4rem); line-height: .98; letter-spacing: -.06em; }
h2 { max-width: 22ch; margin: 0 0 14px; font-size: clamp(1.9rem, 3.4vw, 3rem); line-height: 1.04; letter-spacing: -.045em; }
h3 { margin: 0; font-size: 1.13rem; line-height: 1.35; }
h4 { margin: 18px 0 8px; }
p { max-width: 72ch; }
.hero-copy > p:not(.meta-line) { max-width: 56ch; color: var(--muted); font-size: 1.02rem; }
.hero-visual { position: relative; margin: 0; overflow: hidden; border: 1px solid var(--line-strong); border-radius: var(--radius); background: var(--soft); box-shadow: 18px 18px 0 rgba(88, 211, 161, .055); }
.hero-visual img { display: block; width: 100%; aspect-ratio: 4 / 5; object-fit: cover; filter: saturate(.82) contrast(1.04); }
.hero-visual figcaption, figcaption { padding: 12px 15px; color: var(--muted); font-size: .82rem; }
.verdict { margin-top: 26px; padding: 15px 18px; border-inline-start: 3px solid var(--accent); background: var(--accent-soft); color: var(--ink); }
.metrics { display: grid; grid-template-columns: 1.35fr .85fr .85fr; margin-top: 46px; border: 1px solid var(--line); border-radius: var(--radius); overflow: hidden; background: var(--surface); }
.metric { min-height: 132px; padding: 20px; border-inline-end: 1px solid var(--line); border-bottom: 1px solid var(--line); }
.metric:first-child { grid-row: span 2; display: flex; flex-direction: column; justify-content: flex-end; min-height: 264px; background: var(--accent); color: #06120e; }
.metric:nth-child(3), .metric:nth-child(4) { border-bottom: 0; }
.metric strong, .metric span, .metric small { display: block; }
.metric strong { color: var(--accent); font: 750 clamp(1.9rem, 4vw, 3.4rem)/1 "Segoe UI", Arial, sans-serif; letter-spacing: -.05em; }
.metric:first-child strong { color: #06120e; font-size: clamp(3.2rem, 6vw, 5.4rem); }
.metric span { margin-top: 10px; font-weight: 700; }
.metric small { margin-top: 8px; color: var(--muted); line-height: 1.45; }
.metric:first-child small { color: #173b2f; }
.section-lead { margin: 0 0 24px; color: var(--muted); font-size: 1.05rem; }
.table-wrap { overflow-x: auto; }
table { width: 100%; border-collapse: collapse; }
th, td { padding: 13px 12px; border-bottom: 1px solid var(--line); text-align: right; vertical-align: top; }
thead th { color: var(--muted); font-size: .82rem; font-weight: 700; }
.status { display: inline-block; padding: 3px 8px; border: 1px solid currentColor; border-radius: 7px; color: var(--accent-deep); font-size: .8rem; font-weight: 700; }
.status.blocked { color: var(--muted); }
.split { display: grid; grid-template-columns: 1.6fr repeat(3, 1fr); margin-top: 26px; border-block: 1px solid var(--line); background: var(--surface); }
.split-part { min-height: 152px; padding: 20px 16px; border-inline-end: 1px solid var(--line); display: flex; flex-direction: column; justify-content: flex-end; }
.split-part:last-child { border-inline-end: 0; }
.split-part strong { margin-bottom: auto; color: var(--accent); font-size: 2.5rem; line-height: 1; letter-spacing: -.06em; }
.split-part:first-child { background: var(--accent-soft); }
.split-part span { color: var(--muted); font-size: .82rem; }
.stage { display: grid; grid-template-columns: 190px minmax(0, 1fr); gap: 24px; padding: 28px 0; border-top: 1px solid var(--line); break-inside: avoid; }
.stage header { display: grid; align-content: start; gap: 4px; }
.stage header > span { color: var(--accent); font: 700 .82rem Consolas, monospace; }
.stage header p { margin: 0; color: var(--muted); font-size: .84rem; }
.stage > p, .stage > ul, .stage > h4 { grid-column: 2; margin-top: 0; }
.stage ul { margin-bottom: 4px; }
.decision { padding: 13px 15px; border-inline-start: 3px solid var(--accent); background: var(--soft); }
.scope-note, .tracking-principle, .temporal-claim, .calibration-note { margin: 24px 0; padding: 16px 18px; border-inline-start: 4px solid var(--accent); background: var(--accent-soft); }
.geometry-grid { display: grid; grid-template-columns: minmax(280px, .86fr) minmax(320px, 1.14fr); gap: 36px; align-items: start; margin-top: 30px; }
.geometry-grid figure { margin: 0; overflow: hidden; border: 1px solid var(--line); border-radius: var(--radius); background: var(--soft); break-inside: avoid; }
.geometry-grid figure img { display: block; width: 100%; max-height: 620px; object-fit: contain; }
.point-list { display: grid; grid-template-columns: 1fr 1fr; gap: 8px; padding: 0; list-style: none; }
.point-list li { padding: 9px 11px; border-bottom: 1px solid var(--line); }
.formula-card { margin: 14px 0; overflow-x: auto; border: 1px solid var(--line); border-radius: var(--radius); background: var(--formula); color: var(--formula-ink); text-align: center; unicode-bidi: isolate; }
.formula-head { display: flex; align-items: center; justify-content: space-between; gap: 12px; padding: 10px 12px 0; }
.formula-head span { color: #91cbb8; font-size: .72rem; font-weight: 700; }
.formula-copy { min-height: 32px; padding: 5px 10px; border: 1px solid var(--line-strong); border-radius: var(--radius-control); background: transparent; color: #b6daca; font: inherit; font-size: .72rem; cursor: pointer; }
.formula-copy:hover, .formula-copy:focus-visible { border-color: var(--accent); color: var(--formula-ink); }
.formula-expression { min-width: max-content; padding: 5px 18px 17px; font-size: .95rem; }
.formula-card mjx-container { margin: .55rem 0 .15rem !important; }
.why-grid { display: grid; grid-template-columns: 1.1fr .9fr; gap: 24px; margin-top: 20px; }
.why-grid article { padding-top: 18px; border-top: 3px solid var(--accent); }
.input-card { padding-inline: 18px; background: var(--soft); }
.input-card > span { color: var(--muted); font-size: .82rem; font-weight: 700; }
.input-card strong { display: block; margin: 8px 0; color: var(--accent-deep); font-size: 1.8rem; }
.speed-panel { display: grid; grid-template-columns: 1.12fr .88fr; gap: 32px; margin-top: 34px; padding: 24px; border: 1px solid var(--line); border-radius: var(--radius); break-inside: avoid; }
.speed-chart { align-self: center; }
.speed-row { display: grid; grid-template-columns: 62px 1fr 92px; gap: 12px; align-items: center; margin: 18px 0; }
.speed-row i { height: 1px; background: var(--line); }
.speed-row b { color: var(--accent-deep); font-size: .9rem; }
.compact-table { margin-top: 14px; font-size: .9rem; }
.compact-table caption { padding: 8px 0; text-align: right; font-weight: 700; }
.limitations { margin-top: 20px; padding: 19px 22px; border: 1px solid var(--line); border-radius: var(--radius); background: var(--soft); }
.missing-image { padding: 80px 20px; color: var(--muted); text-align: center; }
.temporal-heading, .tracking-heading, .method-heading { display: grid; grid-template-columns: minmax(0, 1fr) auto; gap: 24px; align-items: start; }
.temporal-heading .status, .tracking-heading .status, .method-heading .status { margin-top: 5px; white-space: nowrap; }
.temporal-flow { list-style: none; padding: 0; margin: 28px 0; border-top: 1px solid var(--line); }
.temporal-step { display: grid; grid-template-columns: 54px minmax(180px, .48fr) 1fr; gap: 18px; align-items: center; padding: 16px 0; border-bottom: 1px solid var(--line); break-inside: avoid; }
.temporal-step h3, .temporal-step p { margin: 0; }
.temporal-step p { max-width: none; color: var(--muted); }
.step-number { color: var(--accent); font: 700 .8rem Consolas, monospace; }
.temporal-math { display: grid; grid-template-columns: 1.1fr .9fr; gap: 20px; align-items: start; margin: 28px 0; }
.temporal-math > div:first-child { padding: 20px; border: 1px solid var(--line); border-radius: var(--radius); }
.temporal-math .scope-note { margin: 0; }
.formula-strip { display: grid; gap: 8px; margin-top: 14px; }
.signal-panel { padding: 20px; border-radius: var(--radius); background: var(--soft); }
.signal-panel ul { display: flex; flex-wrap: wrap; gap: 8px 20px; padding-inline-start: 18px; margin: 14px 0 0; }
.temporal-cards { display: grid; grid-template-columns: repeat(3, 1fr); gap: 14px; margin-top: 24px; }
.temporal-card { padding: 20px; border: 1px solid var(--line); border-radius: var(--radius); background: var(--surface); break-inside: avoid; }
.temporal-card > span { display: block; margin-bottom: 8px; color: var(--accent); font: 700 .82rem Consolas, monospace; }
.temporal-card p { color: var(--muted); }
.temporal-card > div { padding-top: 12px; border-top: 1px solid var(--line); font-size: .9rem; }
.tracking-grid { display: grid; grid-template-columns: repeat(6, minmax(0, 1fr)); gap: 16px; margin-top: 26px; }
.tracking-card { position: relative; grid-column: span 2; padding: 22px; border: 1px solid var(--line); border-radius: var(--radius); background: var(--surface); break-inside: avoid; }
.tracking-card:nth-last-child(-n+2) { grid-column: span 3; }
.tracking-card:nth-child(1), .tracking-card:nth-child(4) { background: var(--surface-raised); }
.tracking-card h3 { padding-inline-end: 96px; }
.tracking-card p { color: var(--muted); }
.tracking-tag { position: absolute; top: 20px; inset-inline-end: 20px; color: var(--accent-deep); font-size: .72rem; font-weight: 800; }
.tracking-formulas, .method-formulas { display: grid; gap: 7px; margin: 16px 0; }
.tracking-output { margin-top: 14px; padding: 11px 13px; border-inline-start: 3px solid var(--accent); background: var(--accent-soft); }
.method-grid { display: grid; grid-template-columns: repeat(12, minmax(0, 1fr)); gap: 16px; margin-top: 26px; }
.method-card { grid-column: span 6; display: flex; flex-direction: column; padding: 23px; border: 1px solid var(--line); border-radius: var(--radius); background: var(--surface); break-inside: avoid; }
.method-card:nth-child(3) { grid-column: span 7; }
.method-card:nth-child(4) { grid-column: span 5; }
.method-card:nth-child(2), .method-card:nth-child(4) { background: var(--surface-raised); }
.method-card header small { display: block; margin-bottom: 4px; color: var(--accent-deep); font-size: .76rem; font-weight: 700; }
.method-card p { color: var(--muted); }
.method-caveat { margin-top: auto; padding: 12px 14px; border-inline-start: 3px solid var(--accent); background: var(--soft); }
footer { padding: 26px clamp(28px, 5vw, 74px); border-top: 1px solid var(--line); color: var(--muted); font-size: .84rem; }
code { direction: ltr; unicode-bidi: isolate; }
:focus-visible { outline: 3px solid rgba(88, 211, 161, .45); outline-offset: 3px; }
@media (prefers-reduced-motion: no-preference) {
  .hero-copy, .hero-visual, .metrics { animation: hero-enter .6s both; }
  .hero-visual { animation-delay: .08s; }
  .metrics { animation-delay: .16s; }
  @keyframes hero-enter { from { opacity: 0; transform: translateY(12px); } to { opacity: 1; transform: translateY(0); } }
}
@media (max-width: 980px) {
  .report-shell { grid-template-columns: 1fr; }
  .report-nav { position: static; min-height: 0; border-inline-end: 1px solid var(--line); border-radius: var(--radius) var(--radius) 0 0; }
  .report-nav ul { grid-template-columns: repeat(4, 1fr); }
  main { border-radius: 0 0 var(--radius) var(--radius); }
  .hero-grid, .geometry-grid { grid-template-columns: 1fr; }
  .hero-visual { max-width: 560px; }
}
@media (max-width: 760px) {
  html, body { overflow-x: clip; }
  .report-shell { width: 100%; margin: 0; }
  .report-nav { border-radius: 0; }
  .report-nav ul { display: none; }
  main { border: 0; border-radius: 0; box-shadow: none; }
  section { padding: 42px 20px; }
  h1 { max-width: 100%; font-size: clamp(2.55rem, 12.5vw, 3.5rem); letter-spacing: -.045em; overflow-wrap: normal; }
  .metrics { grid-template-columns: 1fr 1fr; }
  .metric:first-child { grid-row: auto; grid-column: span 2; }
  .split, .why-grid, .speed-panel, .temporal-math, .temporal-cards, .temporal-heading, .tracking-heading, .method-heading { grid-template-columns: 1fr; }
  .split-part { min-height: 92px; border-bottom: 1px solid var(--line); }
  .stage { grid-template-columns: 1fr; gap: 10px; }
  .stage > p, .stage > ul, .stage > h4 { grid-column: 1; }
  .tracking-grid, .method-grid { grid-template-columns: 1fr; }
  .tracking-card, .tracking-card:nth-last-child(-n+2), .method-card, .method-card:nth-child(3), .method-card:nth-child(4) { grid-column: 1; }
  .point-list { grid-template-columns: 1fr; }
  .temporal-step { grid-template-columns: 42px 1fr; }
  .temporal-step p { grid-column: 2; }
  .temporal-heading .status, .tracking-heading .status, .method-heading .status { white-space: normal; }
}
@media (prefers-reduced-motion: reduce) { html { scroll-behavior: auto; } }
@media print {
  @page { size: A4; margin: 13mm; }
  :root { color-scheme: light; --page: #fff; --paper: #fff; --surface: #fff; --surface-raised: #f4f7f5; --ink: #10251d; --muted: #586a62; --line: #cad7d1; --line-strong: #a9beb4; --soft: #eef4f1; --accent: #087f5b; --accent-deep: #075b43; --accent-soft: #dff3ea; }
  body { background: #fff; font-size: 9.5pt; print-color-adjust: exact; -webkit-print-color-adjust: exact; }
  body::before { display: none; }
  .skip-link, .report-nav, .scroll-progress, .formula-copy { display: none; }
  .report-shell { display: block; width: auto; margin: 0; }
  main { overflow: visible; border: 0; border-radius: 0; box-shadow: none; }
  section { padding: 9mm 0; }
  .hero { padding-top: 0; }
  .hero-grid { grid-template-columns: 1.2fr .8fr; gap: 8mm; }
  h1 { font-size: 40pt; }
  h2 { font-size: 22pt; }
  .metrics { margin-top: 7mm; }
  .metric { min-height: 25mm; padding: 3mm; }
  .metric:first-child { background: var(--accent-soft); color: var(--ink); }
  .metric:first-child strong { color: var(--accent-deep); }
  .metric:first-child small { color: var(--muted); }
  .temporal-pipeline, .wall-geometry, .ball-tracking-methodology, .metrics-methodology { break-before: page; }
  .stage, .geometry-grid, .why-grid, .speed-panel, .temporal-step, .temporal-math, .temporal-card, .tracking-card, .method-card, .formula-card, figure { break-inside: avoid; }
  .tracking-grid, .method-grid { gap: 3mm; }
  .tracking-card, .method-card { padding: 4mm; }
  .formula-expression { font-size: 8.5pt; }
  a { text-decoration: none; }
}
"""


def render(data: dict[str, object]) -> str:
    hero_source = image_data_uri(str(data["wall_geometry"]["image_path"]))
    hero_visual = (
        f'<figure class="hero-visual"><img src="{hero_source}" '
        f'alt="{esc(data["wall_geometry"]["image_alt"])}">'
        '<figcaption>כיול Wall ROI כבסיס לסינון ולמיקום יחסי.</figcaption></figure>'
        if hero_source
        else ""
    )
    return f"""<!doctype html>
<html lang="he" dir="rtl">
<head>
  <meta charset="utf-8">
  <meta name="viewport" content="width=device-width, initial-scale=1">
  <meta name="description" content="דוח התהליך ההנדסי של Tennis AI Coach">
  <title>{esc(data['meta']['title'])}</title>
  <style>{REPORT_CSS}\n{TRACKING_REVIEW_CSS}\n{PAIRING_CSS}</style>
  <script>
    window.MathJax = {{
      tex: {{ inlineMath: [['\\\\(', '\\\\)']], displayMath: [['\\\\[', '\\\\]']], processEscapes: true }},
      options: {{ skipHtmlTags: ['script', 'noscript', 'style', 'textarea', 'pre', 'code'] }},
      chtml: {{ scale: 0.94 }},
      startup: {{
        ready: () => {{
          MathJax.startup.defaultReady();
          MathJax.startup.promise.then(() => document.documentElement.classList.add('mathjax-ready'));
        }}
      }}
    }};
  </script>
  <script id="MathJax-script" defer src="vendor/mathjax/tex-chtml.js"></script>
</head>
<body>
<a class="skip-link" href="#report-content">דלגי לתוכן הדוח</a>
<div class="scroll-progress" aria-hidden="true"></div>
<div class="report-shell">
  <aside class="report-nav" aria-label="ניווט בדוח">
    <div class="brand"><strong>{esc(data['meta']['project'])}</strong><span>דוח תהליך הנדסי</span></div>
    <nav><ul>
      <li><a href="#overview">תקציר ומדדים</a></li>
      <li><a href="#readiness">מפת מוכנות</a></li>
      <li><a href="#data-split">חלוקת נתונים</a></li>
      <li><a href="#stage-log">יומן שלבים</a></li>
      <li><a href="#temporal-pipeline">הפייפליין המלא</a></li>
      <li><a href="#wall-geometry">כיול ומהירות</a></li>
      <li><a href="#ball-tracking-methodology">Kalman ואירועים</a></li>
      <li><a href="#event-pairing">זיווג חבטה וקיר</a></li>
      <li><a href="#metrics-methodology">מדדים ואמינות</a></li>
      <li><a href="#measured-results-summary">סיכום ציונים</a></li>
    </ul></nav>
  </aside>
  <main id="report-content">
    <section class="hero" id="overview">
      <div class="hero-grid">
        <div class="hero-copy">
          <p class="meta-line">{esc(data['meta']['project'])} · עודכן {esc(data['meta']['updated'])}</p>
          <h1>{esc(data['meta']['title'])}</h1>
          <p>{esc(data['executive']['purpose'])}</p>
          <div class="verdict"><b>מצב מוכנות:</b> {esc(data['executive']['verdict'])}</div>
        </div>
        {hero_visual}
      </div>
      <div class="metrics">{build_cards(data['snapshot'])}</div>
    </section>
    <section id="readiness">
      <h2>מפת מוכנות</h2>
      <p class="section-lead">תמונת מצב מבוססת ראיות לכל רכיב בפייפליין.</p>
      <div class="table-wrap"><table><thead><tr><th>רכיב</th><th>מצב</th><th>ראיה</th></tr></thead>{build_readiness(data['readiness'])}</table></div>
    </section>
    <section id="data-split">
      <h2>חלוקת הנתונים</h2>
      <p class="section-lead">החלוקה נעשית לפי session שלם כדי למנוע leakage בין פריימים סמוכים. Session 04 הוא test פנימי של Roboflow, ו-session05 נשמר לבדיקה חיצונית לאחר הקפאת המודל.</p>
      <div class="split">{build_split(data['split'])}</div>
    </section>
    <section id="stage-log">
      <h2>יומן שלבים</h2>
      <p class="section-lead">לכל שלב מוצגים ההחלטה, הראיות והגבול בין תוצאה שהושלמה לבין עבודה שעדיין מתוכננת.</p>
      {build_stages(data['stages'], data['ball_detection_coverage'])}
      {build_tracking_review(data['tracking_test_review'], data['ball_detection_coverage']['sessions'])}
    </section>
    {build_temporal_pipeline(data['temporal_pipeline'])}
    {build_wall_geometry(data['wall_geometry'])}
    {build_ball_tracking_methodology(data['ball_tracking_methodology'], data['contact_event_review'], data['wall_event_review'], data.get('frame_evidence_gallery'))}
    {build_pairing_section(PROJECT_ROOT, data['reference_pairing'])}
    {build_metrics_methodology(data['metrics_methodology'])}
    {build_measured_scoreboard(data['measured_scoreboard'])}
    <footer>הדוח נבנה אוטומטית מתוך <code>report_data.json</code>. ערכים שאינם קיימים בנתונים אינם מושלמים ידנית.</footer>
  </main>
</div>
<script>
  (() => {{
    const sections = [...document.querySelectorAll('main section[id]')];
    const navigation = new Map(
      [...document.querySelectorAll('.report-nav a[href^="#"]')]
        .map(link => [link.getAttribute('href').slice(1), link])
    );
    if ('IntersectionObserver' in window) {{
      const spy = new IntersectionObserver(entries => {{
        const visible = entries
          .filter(entry => entry.isIntersecting)
          .sort((a, b) => b.intersectionRatio - a.intersectionRatio)[0];
        if (!visible) return;
        navigation.forEach(link => link.removeAttribute('aria-current'));
        navigation.get(visible.target.id)?.setAttribute('aria-current', 'true');
      }}, {{ rootMargin: '-18% 0px -62% 0px', threshold: [0.01, 0.2, 0.5] }});
      sections.forEach(section => spy.observe(section));
    }}

    document.querySelectorAll('.formula-copy').forEach(button => {{
      button.addEventListener('click', async () => {{
        const original = button.textContent;
        try {{
          await navigator.clipboard.writeText(button.dataset.copyFormula || '');
          button.textContent = 'הועתק';
        }} catch {{
          button.textContent = 'לא הועתק';
        }}
        window.setTimeout(() => {{ button.textContent = original; }}, 1400);
      }});
    }});
  }})();
</script>
<script>{PAIRING_JS}</script>
<script>{REPORT_IMAGE_ZOOM_JS}</script>
</body>
</html>"""


def main() -> int:
    data = json.loads(DATA_PATH.read_text(encoding="utf-8"))
    enrich_live_progress(data)
    OUTPUT_PATH.write_text(render(data), encoding="utf-8")
    print(f"Built {OUTPUT_PATH.relative_to(PROJECT_ROOT)}")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())

