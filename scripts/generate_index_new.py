"""
Updated generator script addressing all 7 feedback points:
1. Impressive, high-end hero design with athletic court styling and refined depth.
2. Hero preview image set to '../../old version.jpg' (1080x1080 final output).
3. Removed MediaPipe Pose button from hero & header; removed KPI results badge from header.
4. Compact, elegant image layouts with aspect-ratio/height caps and precise frame selection.
5. Overhauled Stage 7 Validation vs Test charts with delta indicators and class breakdown cards.
6. Completely redesigned Stage 09 MediaPipe Pose section based on docs/MEDIAPIPE_POSE.md.
7. Removed the three immediate milestones block from conclusions.
"""
import html
import json
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT))
from scripts.build_process_report import (
    REPORT_IMAGE_ZOOM_JS,
    TRACKING_REVIEW_CSS,
    build_ball_detection_coverage,
    build_contact_review,
    build_event_detection_flow,
    build_frame_evidence_gallery,
    build_measured_scoreboard,
    build_tracking_review,
    build_wall_review,
    enrich_live_progress,
)
from scripts.report_pairing import PAIRING_CSS, PAIRING_JS, build_pairing_section

OUT_PATH = ROOT / "reports/process/index_new.html"

HTML_CONTENT = r"""<!DOCTYPE html>
<html dir="rtl" lang="he">

<head>
  <meta charset="utf-8">
  <meta name="viewport" content="width=device-width, initial-scale=1.0">
  <meta name="description" content="דוח תהליך הנדסי ומחקרי של פרויקט Tennis AI Coach - ראייה ממוחשבת בטניס מונוקולרי">
  <title>Tennis AI Coach | דוח תהליך הנדסי ומחקרי</title>

  <link rel="preconnect" href="https://fonts.googleapis.com">
  <link rel="preconnect" href="https://fonts.gstatic.com" crossorigin>
  <link href="https://fonts.googleapis.com/css2?family=Heebo:wght@300;400;500;600;700;800;900&family=JetBrains+Mono:wght@400;500;600;700&display=swap" rel="stylesheet">

  <style>
    :root {
      /* Brand Palette: Sports-Tech, Computer Vision & High Precision */
      --bg-page: #f8fafc;
      --bg-card: #ffffff;
      --bg-subtle: #f1f5f9;
      --bg-contrast: #0f172a;
      
      --court-emerald: #059669;
      --court-emerald-dark: #047857;
      --court-emerald-light: #ecfdf5;
      
      --optic-volt: #65a30d;
      --optic-volt-light: #f7fee7;
      
      --sky-blue: #0284c7;
      --sky-blue-light: #f0f9ff;
      
      --amber-warn: #d97706;
      --amber-warn-light: #fffbeb;
      
      --rose-danger: #dc2626;
      --rose-danger-light: #fef2f2;
      
      --text-primary: #0f172a;
      --text-secondary: #334155;
      --text-muted: #64748b;
      --text-light: #94a3b8;
      
      --border-light: #e2e8f0;
      --border-medium: #cbd5e1;
      --border-focus: #059669;
      
      --radius-sm: 6px;
      --radius-md: 10px;
      --radius-lg: 14px;
      --radius-xl: 20px;
      --radius-full: 999px;
      
      --shadow-subtle: 0 1px 3px rgba(15, 23, 42, 0.05), 0 1px 2px rgba(15, 23, 42, 0.03);
      --shadow-card: 0 4px 6px -1px rgba(15, 23, 42, 0.05), 0 2px 4px -2px rgba(15, 23, 42, 0.05);
      --shadow-elevated: 0 12px 30px -4px rgba(15, 23, 42, 0.08), 0 6px 12px -4px rgba(15, 23, 42, 0.04);
      --shadow-hero: 0 20px 45px -10px rgba(15, 23, 42, 0.12), 0 10px 20px -8px rgba(15, 23, 42, 0.06);
      
      --header-h: 60px;
      --subnav-h: 46px;
      
      /* Surface & Widget Tokens (fixes missing variable bugs) */
      --bg-glass: rgba(248, 250, 252, 0.85);
      --card-bg: #ffffff;
      --border-color: #cbd5e1;
      --coral-accent: #f97316;
    }

    * {
      box-sizing: border-box;
      margin: 0;
      padding: 0;
      font-family: 'Heebo', -apple-system, BlinkMacSystemFont, 'Segoe UI', Roboto, sans-serif;
    }

    html {
      scroll-behavior: smooth;
      overflow-x: clip;
      scroll-padding-top: calc(var(--header-h) + var(--subnav-h) + 1rem);
    }

    body {
      background-color: var(--bg-page);
      color: var(--text-secondary);
      line-height: 1.65;
      font-size: 0.94rem;
      padding-top: calc(var(--header-h) + var(--subnav-h) + 1.25rem);
      padding-bottom: 4rem;
      position: relative;
      overflow-x: hidden;
      background: 
        radial-gradient(circle at 100% 0%, rgba(5, 150, 105, 0.08) 0%, transparent 45%),
        radial-gradient(circle at 0% 100%, rgba(2, 132, 199, 0.05) 0%, transparent 40%),
        linear-gradient(rgba(241, 245, 249, 0.4) 1px, transparent 1px),
        linear-gradient(90deg, rgba(241, 245, 249, 0.4) 1px, transparent 1px);
      background-size: 100% 100%, 100% 100%, 32px 32px, 32px 32px;

    }

    .container {
      max-width: 1240px;
      width: 100%;
      margin: 0 auto;
      padding: 0 1.5rem;
    }

    main, .hero, .hero-content, .hero-showcase {
      min-width: 0;
    }

    code, kbd, samp, pre {
      font-family: 'JetBrains Mono', monospace;
      font-size: 0.86em;
      direction: ltr;
      unicode-bidi: isolate;
    }

    code {
      background: #f1f5f9;
      color: var(--court-emerald-dark);
      padding: 0.15rem 0.45rem;
      border-radius: var(--radius-sm);
      font-weight: 600;
      border: 1px solid #e2e8f0;
    }

    a {
      color: var(--court-emerald-dark);
      text-decoration: none;
      transition: color 0.15s ease;
    }

    a:hover {
      color: var(--court-emerald);
      text-decoration: underline;
    }

    :focus-visible {
      outline: 2px solid var(--court-emerald);
      outline-offset: 3px;
    }

    .skip-link {
      position: fixed;
      top: 8px;
      right: 14px;
      z-index: 3000;
      background: var(--bg-contrast);
      color: #fff;
      padding: 0.5rem 1rem;
      border-radius: var(--radius-sm);
      font-weight: 600;
      transform: translateY(-200%);
      transition: transform 0.2s ease;
    }

    .skip-link:focus {
      transform: none;
    }

    .scroll-progress {
      position: fixed;
      top: 0;
      right: 0;
      left: 0;
      height: 3px;
      z-index: 2100;
      background: var(--court-emerald);
      transform-origin: right;
      transform: scaleX(0);
      transition: transform 0.05s ease-out;
    }

    /* ===== FIXED HEADER ===== */
    .fixed-header {
      position: fixed;
      top: 0;
      left: 0;
      right: 0;
      height: var(--header-h);
      z-index: 2000;
      background: rgba(255, 255, 255, 0.96);
      backdrop-filter: blur(12px);
      -webkit-backdrop-filter: blur(12px);
      border-bottom: 1px solid var(--border-light);
      display: flex;
      align-items: center;
    }

    .header-inner {
      width: 100%;
      max-width: 1240px;
      margin: 0 auto;
      padding: 0 1.5rem;
      display: flex;
      align-items: center;
      justify-content: space-between;
      gap: 1rem;
    }

    .header-brand-group {
      display: flex;
      align-items: center;
      gap: 0.75rem;
      min-width: 0;
    }

    .brand-logo-badge {
      width: 36px;
      height: 36px;
      background: var(--court-emerald);
      border-radius: var(--radius-md);
      display: flex;
      align-items: center;
      justify-content: center;
      color: #fff;
      flex-shrink: 0;
      box-shadow: 0 2px 6px rgba(5, 150, 105, 0.25);
    }

    .brand-logo-badge svg {
      width: 20px;
      height: 20px;
      fill: none;
      stroke: currentColor;
      stroke-width: 2;
      stroke-linecap: round;
      stroke-linejoin: round;
    }

    .header-title-box {
      min-width: 0;
    }

    .header-title-text {
      font-size: 0.95rem;
      font-weight: 800;
      color: var(--text-primary);
      display: flex;
      align-items: center;
      gap: 0.5rem;
      white-space: nowrap;
    }

    .header-tag-pill {
      font-size: 0.72rem;
      font-weight: 600;
      background: var(--court-emerald-light);
      color: var(--court-emerald-dark);
      padding: 0.1rem 0.5rem;
      border-radius: var(--radius-full);
      border: 1px solid rgba(5, 150, 105, 0.2);
    }

    .header-subtitle-text {
      font-size: 0.72rem;
      font-weight: 500;
      color: var(--text-muted);
      white-space: nowrap;
      overflow: hidden;
      text-overflow: ellipsis;
    }

    .header-actions {
      display: flex;
      align-items: center;
      gap: 0.6rem;
    }

    /* ===== DESKTOP SUBNAV / CHAPTER STRIP ===== */
    .desktop-subnav {
      position: fixed;
      top: var(--header-h);
      left: 0;
      right: 0;
      height: var(--subnav-h);
      z-index: 1900;
      background: rgba(248, 250, 252, 0.94);
      backdrop-filter: blur(8px);
      -webkit-backdrop-filter: blur(8px);
      border-bottom: 1px solid var(--border-light);
      display: flex;
      align-items: center;
    }

    .subnav-inner {
      width: 100%;
      max-width: 1240px;
      margin: 0 auto;
      padding: 0 1.5rem;
      display: flex;
      align-items: center;
      gap: 0.4rem;
      overflow-x: auto;
      scrollbar-width: none;
      -webkit-mask-image: linear-gradient(to left, transparent, black 20px, black calc(100% - 20px), transparent);
      mask-image: linear-gradient(to left, transparent, black 20px, black calc(100% - 20px), transparent);
    }

    .subnav-inner::-webkit-scrollbar {
      display: none;
    }

    .subnav-link {
      display: inline-flex;
      align-items: center;
      gap: 0.35rem;
      padding: 0.3rem 0.65rem;
      font-size: 0.76rem;
      font-weight: 600;
      color: var(--text-muted);
      border-radius: var(--radius-sm);
      white-space: nowrap;
      text-decoration: none;
      transition: all 0.15s ease;
    }

    .subnav-link:hover {
      color: var(--text-primary);
      background: rgba(226, 232, 240, 0.6);
      text-decoration: none;
    }

    .subnav-link.active {
      color: var(--court-emerald-dark);
      background: var(--court-emerald-light);
      border: 1px solid rgba(5, 150, 105, 0.2);
      font-weight: 700;
    }

    .subnav-idx {
      font-family: 'JetBrains Mono', monospace;
      font-size: 0.9em;
      opacity: 0.7;
    }

    /* ===== BUTTONS ===== */
    .btn {
      display: inline-flex;
      align-items: center;
      justify-content: center;
      gap: 0.45rem;
      padding: 0.5rem 1rem;
      border-radius: var(--radius-full);
      font-size: 0.82rem;
      font-weight: 600;
      cursor: pointer;
      text-decoration: none;
      white-space: nowrap;
      transition: all 0.18s cubic-bezier(0.16, 1, 0.3, 1);
      border: 1px solid transparent;
    }

    .btn:active {
      transform: scale(0.98);
    }

    .btn-primary {
      background: var(--court-emerald);
      color: #fff;
      box-shadow: 0 2px 8px rgba(5, 150, 105, 0.25);
    }

    .btn-primary:hover {
      background: var(--court-emerald-dark);
      color: #fff;
      box-shadow: 0 4px 12px rgba(5, 150, 105, 0.35);
      text-decoration: none;
    }

    .btn-secondary {
      background: #fff;
      color: var(--text-secondary);
      border-color: var(--border-medium);
      box-shadow: var(--shadow-subtle);
    }

    .btn-secondary:hover {
      background: #f8fafc;
      color: var(--text-primary);
      border-color: var(--text-muted);
      text-decoration: none;
    }

    .btn-sm {
      padding: 0.35rem 0.75rem;
      font-size: 0.76rem;
    }

    .hamburger-btn {
      display: none;
      flex-direction: column;
      justify-content: center;
      align-items: center;
      gap: 4px;
      width: 36px;
      height: 36px;
      border-radius: var(--radius-md);
      background: #fff;
      border: 1px solid var(--border-medium);
      cursor: pointer;
      transition: background 0.15s ease;
    }

    .hamburger-btn:hover {
      background: #f1f5f9;
    }

    .hamburger-line {
      display: block;
      width: 18px;
      height: 2px;
      background: var(--text-primary);
      border-radius: 2px;
    }

    /* ===== MOBILE DRAWER ===== */
    .mobile-nav-overlay {
      display: none;
      position: fixed;
      inset: 0;
      background: rgba(15, 23, 42, 0.45);
      backdrop-filter: blur(4px);
      z-index: 2500;
      opacity: 0;
      transition: opacity 0.25s ease;
    }

    .mobile-nav-overlay.open {
      display: block;
      opacity: 1;
    }

    .mobile-nav-drawer {
      display: none;
      position: fixed;
      top: 0;
      right: 0;
      width: 320px;
      max-width: 85vw;
      height: 100vh;
      background: #fff;
      z-index: 2600;
      box-shadow: -4px 0 25px rgba(15, 23, 42, 0.18);
      flex-direction: column;
      overflow-y: auto;
      direction: rtl;
    }

    .mobile-nav-drawer.open {
      display: flex;
    }

    .mobile-nav-header {
      display: flex;
      align-items: center;
      justify-content: space-between;
      padding: 1.1rem 1.25rem;
      border-bottom: 1px solid var(--border-light);
      background: var(--bg-subtle);
      position: sticky;
      top: 0;
    }

    .mobile-nav-title {
      font-size: 0.95rem;
      font-weight: 800;
      color: var(--text-primary);
      display: flex;
      align-items: center;
      gap: 0.5rem;
    }

    .mobile-nav-close {
      background: transparent;
      border: none;
      font-size: 1.5rem;
      color: var(--text-muted);
      cursor: pointer;
      padding: 0.2rem 0.5rem;
      border-radius: var(--radius-sm);
    }

    .mobile-nav-body {
      padding: 0.85rem;
      display: flex;
      flex-direction: column;
      gap: 0.25rem;
    }

    .mobile-nav-item {
      display: flex;
      align-items: center;
      gap: 0.75rem;
      padding: 0.65rem 0.85rem;
      border-radius: var(--radius-md);
      color: var(--text-secondary);
      font-size: 0.85rem;
      font-weight: 600;
      text-decoration: none;
      transition: all 0.15s ease;
    }

    .mobile-nav-item:hover, .mobile-nav-item.active {
      background: var(--court-emerald-light);
      color: var(--court-emerald-dark);
      text-decoration: none;
    }

    .mobile-nav-item .nav-idx {
      font-family: 'JetBrains Mono', monospace;
      font-size: 0.8em;
      color: var(--court-emerald);
      width: 22px;
    }

    /* ===== HERO SECTION (IMPRESSIVE SPORTS-TECH CRAFT) ===== */
    .hero {
      background: transparent;
      border: 0;
      border-radius: 0;
      padding: 3rem 2.75rem 3.5rem;
      box-shadow: none;
      margin-bottom: 1.5rem;
      display: grid;
      grid-template-columns: 1.1fr 1fr;
      gap: clamp(2rem, 7vw, 8rem);
      align-items: center;
      position: relative;
      overflow: visible;
    }

    .hero::before {
      content: "";
      position: absolute;
      inset: 0;
      inset-inline: min(0px, calc((100% - 100vw) / 2));
      background-color: #edf8f5;
      background-image:
        linear-gradient(rgba(5, 150, 105, 0.035) 1px, transparent 1px),
        linear-gradient(90deg, rgba(5, 150, 105, 0.035) 1px, transparent 1px);
      background-size: 32px 32px;
      pointer-events: none;
    }

    .hero-content {
      position: relative;
      z-index: 2;
      min-width: 0;
    }

    .kicker {
      display: inline-flex;
      align-items: center;
      gap: 0.5rem;
      font-size: 0.78rem;
      font-weight: 700;
      text-transform: uppercase;
      letter-spacing: 0.04em;
      color: var(--court-emerald-dark);
      background: var(--court-emerald-light);
      padding: 0.25rem 0.85rem;
      border-radius: var(--radius-full);
      margin-bottom: 1.1rem;
      border: 1px solid rgba(5, 150, 105, 0.22);
    }

    .kicker-dot {
      width: 7px;
      height: 7px;
      border-radius: 50%;
      background: var(--court-emerald);
      box-shadow: 0 0 6px rgba(5, 150, 105, 0.6);
      display: inline-block;
    }

    .hero h1 {
      font-size: clamp(2rem, 3.4vw, 2.9rem);
      font-weight: 900;
      color: var(--text-primary);
      line-height: 1.15;
      letter-spacing: -0.025em;
      margin-bottom: 0.8rem;
    }

    .hero-highlight {
      display: block;
      color: var(--court-emerald-dark);
      font-size: 0.48em;
      font-weight: 800;
      letter-spacing: normal;
      margin-top: 0.2rem;
    }

    .hero-lead {
      font-size: 1.02rem;
      color: var(--text-secondary);
      line-height: 1.72;
      margin-bottom: 1.75rem;
      max-width: 54ch;
    }

    .hero-actions {
      display: flex;
      flex-wrap: wrap;
      gap: 0.85rem;
      align-items: center;
    }

    /* HERO SHOWCASE CARD (OLD VERSION.JPG PRESENTATION) */
    .hero-showcase {
      position: relative;
      z-index: 2;
      min-width: 0;
    }

    .hero-window-frame {
      background: #0f172a;
      border-radius: var(--radius-lg);
      border: 1px solid #334155;
      box-shadow: 0 20px 40px -10px rgba(15, 23, 42, 0.35), 0 0 0 1px rgba(255, 255, 255, 0.05);
      overflow: hidden;
      display: flex;
      flex-direction: column;
    }

    .hero-window-topbar {
      background: #1e293b;
      padding: 0.6rem 0.85rem;
      display: flex;
      align-items: center;
      justify-content: space-between;
      gap: 0.75rem;
      border-bottom: 1px solid rgba(255, 255, 255, 0.08);
    }

    .window-dots {
      display: flex;
      align-items: center;
      gap: 6px;
    }

    .window-dots span {
      width: 9px;
      height: 9px;
      border-radius: 50%;
      background: #475569;
      display: inline-block;
    }

    .window-dots span:nth-child(1) { background: #ef4444; }
    .window-dots span:nth-child(2) { background: #f59e0b; }
    .window-dots span:nth-child(3) { background: #10b981; }

    .window-title {
      font-family: 'JetBrains Mono', monospace;
      font-size: 0.72rem;
      font-weight: 600;
      color: #94a3b8;
      direction: ltr;
    }

    .window-pill {
      font-family: 'JetBrains Mono', monospace;
      font-size: 0.65rem;
      font-weight: 700;
      background: rgba(16, 185, 129, 0.15);
      color: #34d399;
      padding: 0.1rem 0.45rem;
      border-radius: var(--radius-sm);
      border: 1px solid rgba(16, 185, 129, 0.3);
    }

    .hero-window-body {
      background: #020617;
      position: relative;
      display: flex;
      align-items: center;
      justify-content: center;
      overflow: hidden;
    }

    .hero-window-launch {
      position: relative;
      display: flex;
      align-items: center;
      justify-content: center;
      width: 100%;
      cursor: pointer;
      text-decoration: none;
    }

    .hero-window-body img {
      width: 100%;
      height: auto;
      max-height: 400px;
      object-fit: contain;
      display: block;
      transition: transform 0.3s ease;
    }

    .hero-window-launch:hover img,
    .hero-window-launch:focus-visible img {
      transform: scale(1.015);
    }

    .hero-play-badge {
      position: absolute;
      inset-inline-end: 0.85rem;
      bottom: 0.85rem;
      display: inline-flex;
      align-items: center;
      gap: 0.45rem;
      background: rgba(15, 23, 42, 0.86);
      color: #fff;
      border: 1px solid rgba(52, 211, 153, 0.45);
      border-radius: var(--radius-full);
      padding: 0.38rem 0.78rem;
      font-size: 0.74rem;
      font-weight: 700;
      box-shadow: 0 8px 20px rgba(0, 0, 0, 0.35);
      backdrop-filter: blur(6px);
      transition: background 0.2s ease, transform 0.2s ease;
      pointer-events: none;
    }

    .hero-window-launch:hover .hero-play-badge,
    .hero-window-launch:focus-visible .hero-play-badge {
      background: var(--court-emerald);
      border-color: var(--court-emerald);
      transform: translateY(-1px);
    }

    .hero-window-footer {
      background: #1e293b;
      padding: 0.6rem 0.85rem;
      display: flex;
      align-items: center;
      justify-content: space-between;
      font-size: 0.74rem;
      color: #94a3b8;
      border-top: 1px solid rgba(255, 255, 255, 0.08);
    }

    /* ===== STUDY FACTS (KPI STRIP) ===== */
    .study-facts {
      display: grid;
      grid-template-columns: repeat(4, 1fr);
      gap: 1.1rem;
      margin-bottom: 2rem;
    }

    .fact-item {
      background: #fff;
      border: 1px solid var(--border-light);
      border-top: 3px solid var(--court-emerald);
      border-radius: var(--radius-lg);
      padding: 1.35rem 1.4rem;
      box-shadow: var(--shadow-subtle);
      display: flex;
      flex-direction: column;
      justify-content: space-between;
      transition: transform 0.2s ease, box-shadow 0.2s ease;
    }

    .fact-item:nth-child(2) {
      border-top-color: var(--sky-blue);
    }

    .fact-item:nth-child(3) {
      border-top-color: var(--court-emerald-dark);
    }

    .fact-item:nth-child(4) {
      border-top-color: var(--optic-volt);
    }

    .fact-item:hover {
      transform: translateY(-2px);
      box-shadow: var(--shadow-card);
    }

    .fact-item dt {
      font-size: 0.82rem;
      font-weight: 600;
      color: var(--text-muted);
      margin-bottom: 0.4rem;
    }

    .fact-item dd {
      font-family: 'JetBrains Mono', monospace;
      font-size: 1.9rem;
      font-weight: 800;
      color: var(--text-primary);
      line-height: 1.1;
      margin-bottom: 0.3rem;
    }

    .fact-detail {
      font-size: 0.75rem;
      color: var(--text-light);
      line-height: 1.4;
    }

    /* ===== CENTRAL FINDING BOX ===== */
    .finding-box {
      background: linear-gradient(135deg, #f0fdf4 0%, #ecfdf5 100%);
      border: 1px solid #bbf7d0;
      border-right: 4px solid var(--court-emerald);
      border-radius: var(--radius-lg);
      padding: 1.4rem 1.7rem;
      margin-bottom: 2.2rem;
      box-shadow: var(--shadow-subtle);
    }

    .finding-box h2 {
      font-size: 1.05rem;
      font-weight: 800;
      color: #065f46;
      margin-bottom: 0.5rem;
    }

    .finding-box p {
      font-size: 0.92rem;
      color: #166534;
      line-height: 1.68;
    }

    /* ===== SECTION CARDS & STRUCTURE ===== */
    .section-card {
      background: #fff;
      border: 1px solid var(--border-light);
      border-radius: var(--radius-xl);
      padding: 2.3rem;
      margin-bottom: 2.2rem;
      box-shadow: var(--shadow-card);
    }

    .section-header {
      margin-bottom: 1.75rem;
      border-bottom: 1px solid var(--border-light);
      padding-bottom: 1rem;
    }

    .section-step-num {
      display: inline-block;
      font-size: 0.72rem;
      font-weight: 700;
      color: var(--court-emerald-dark);
      background: var(--court-emerald-light);
      padding: 0.15rem 0.55rem;
      border-radius: var(--radius-full);
      margin-bottom: 0.45rem;
      border: 1px solid rgba(5, 150, 105, 0.2);
    }

    .section-header h2 {
      font-size: 1.45rem;
      font-weight: 800;
      color: var(--text-primary);
      letter-spacing: -0.01em;
      margin-bottom: 0.4rem;
    }

    .section-header p {
      font-size: 0.93rem;
      color: var(--text-muted);
      line-height: 1.6;
    }

    /* ===== CARDS & GRIDS ===== */
    .tracking-recovery-grid {
      display: grid;
      grid-template-columns: minmax(0, 1fr);
      gap: 1.25rem;
      align-items: start;
      margin-top: 1.25rem;
    }

    .tracking-recovery-grid > * { min-width: 0; margin: 0; }
    .tracking-recovery-grid .compact-media-split { display: flex; flex-direction: column; align-items: stretch; margin: 0; }
    .tracking-recovery-grid .compact-media-box { width: 100%; flex: none; }
    .tracking-recovery-grid .compact-media-desc { width: 100%; }
    .tracking-recovery-grid #tracking-recovery-explainer strong,
    .tracking-recovery-grid #tracking-recovery-explainer span { overflow-wrap: anywhere; }

    .kalman-recovery-summary {
      margin-bottom: 1rem;
    }

    .kalman-recovery-summary > p {
      margin: 0 0 0.9rem;
      color: var(--text-secondary);
      font-size: 0.84rem;
      line-height: 1.65;
    }

    .kalman-recovery-compare {
      display: grid;
      grid-template-columns: repeat(2, minmax(0, 1fr));
      gap: 0.75rem;
    }

    .tracker-mode {
      padding: 0.9rem;
      border: 1px solid var(--border-color);
      border-radius: var(--radius-md);
      background: var(--card-bg);
    }

    .tracker-mode--recovery {
      border-color: rgba(5, 150, 105, 0.35);
      background: var(--court-emerald-light);
    }

    .tracker-mode-label {
      display: inline-block;
      margin-bottom: 0.35rem;
      color: var(--text-muted);
      font-size: 0.7rem;
      font-weight: 800;
      letter-spacing: 0.03em;
    }

    .tracker-mode--recovery .tracker-mode-label {
      color: var(--court-emerald-dark);
    }

    .tracker-mode h4 {
      margin: 0 0 0.5rem;
      color: var(--text-primary);
      font-size: 1.2rem;
      line-height: 1.35;
    }

    .tracker-mode ol {
      margin: 0;
      padding-inline-start: 1.15rem;
      color: var(--text-secondary);
      font-size: 0.77rem;
      line-height: 1.55;
    }

    .tracker-mode li + li {
      margin-top: 0.3rem;
    }

    .tracker-mode-outcome {
      margin: 0.7rem 0 0;
      padding-top: 0.65rem;
      border-top: 1px solid var(--border-light);
      color: var(--text-secondary);
      font-size: 0.76rem;
      line-height: 1.5;
    }

    .kalman-recovery-key {
      margin: 0.75rem 0 0;
      padding: 0.7rem 0.8rem;
      border-inline-start: 3px solid var(--court-emerald);
      background: var(--bg-page);
      color: var(--text-secondary);
      font-size: 0.78rem;
      line-height: 1.55;
    }

    @media (max-width: 900px) {
      .tracking-recovery-grid { grid-template-columns: minmax(0, 1fr); }
      .kalman-recovery-compare { grid-template-columns: minmax(0, 1fr); }
    }

    .card-grid-2 {
      display: grid;
      grid-template-columns: repeat(2, 1fr);
      gap: 1.25rem;
      margin-top: 1.25rem;
    }

    .card-grid-3 {
      display: grid;
      grid-template-columns: repeat(3, 1fr);
      gap: 1.25rem;
      margin-top: 1.25rem;
    }

    .info-card {
      background: var(--bg-page);
      border: 1px solid var(--border-light);
      border-radius: var(--radius-lg);
      padding: 1.35rem;
      position: relative;
      display: flex;
      flex-direction: column;
      justify-content: flex-start;
      gap: 0.6rem;
    }

    .info-card.accent-emerald {
      border-top: 3px solid var(--court-emerald);
    }

    .info-card.accent-sky {
      border-top: 3px solid var(--sky-blue);
    }

    .info-card.accent-amber {
      border-top: 3px solid var(--amber-warn);
    }

    .info-card.arch-decision {
      background: #fff;
      border-inline-end: 3px solid #4f46e5;
      box-shadow: var(--shadow-subtle);
    }

    .info-card.arch-service {
      background: #fff;
      border-inline-end: 3px solid var(--court-emerald);
      box-shadow: var(--shadow-subtle);
    }

    .decision-pill {
      display: inline-block;
      align-self: flex-start;
      font-size: 0.7rem;
      font-weight: 700;
      padding: 0.15rem 0.55rem;
      border-radius: var(--radius-full);
      background: #e2e8f0;
      color: var(--text-secondary);
      border: 1px solid var(--border-medium);
    }

    .decision-pill.indigo {
      background: #eef2ff;
      color: #4338ca;
      border-color: #c7d2fe;
    }

    .decision-pill.emerald {
      background: var(--court-emerald-light);
      color: var(--court-emerald-dark);
      border-color: rgba(5, 150, 105, 0.25);
    }

    .decision-pill.sky {
      background: var(--sky-blue-light);
      color: var(--sky-blue);
      border-color: rgba(2, 132, 199, 0.25);
    }

    .decision-pill.amber {
      background: var(--amber-warn-light);
      color: var(--amber-warn);
      border-color: rgba(217, 119, 6, 0.25);
    }

    .info-card h3 {
      font-size: 1.02rem;
      font-weight: 700;
      color: var(--text-primary);
      line-height: 1.35;
    }

    .info-card p {
      font-size: 0.88rem;
      color: var(--text-secondary);
      line-height: 1.6;
    }

    .subtopic-heading {
      font-size: 1.08rem;
      font-weight: 800;
      color: var(--text-primary);
      margin-top: 2rem;
      margin-bottom: 0.6rem;
    }

    /* ===== DETAIL CARDS & SECTIONS ===== */
    .detail-card {
      background: var(--bg-page);
      border: 1px solid var(--border-light);
      border-radius: var(--radius-lg);
      padding: 1.5rem;
      margin-bottom: 1.25rem;
    }

    .detail-card-header {
      display: flex;
      align-items: center;
      justify-content: space-between;
      gap: 1rem;
      margin-bottom: 1.1rem;
      border-bottom: 1px solid var(--border-light);
      padding-bottom: 0.65rem;
    }

    .detail-card-header h3 {
      font-size: 1.05rem;
      font-weight: 800;
      color: var(--text-primary);
    }

    .detail-section {
      margin-top: 1rem;
    }

    .detail-section h4 {
      font-size: 0.92rem;
      font-weight: 700;
      color: var(--text-primary);
      margin-bottom: 0.4rem;
    }

    .detail-section p, .detail-section ul {
      font-size: 0.88rem;
      color: var(--text-secondary);
      line-height: 1.62;
    }

    .detail-section ul {
      padding-inline-start: 1.25rem;
    }

    .detail-section li {
      margin-bottom: 0.35rem;
    }

    .before-after {
      display: grid;
      grid-template-columns: 1fr 1fr;
      gap: 1rem;
      margin-top: 0.75rem;
    }

    .before-after > div {
      background: #fff;
      border: 1px solid var(--border-light);
      border-radius: var(--radius-md);
      padding: 0.9rem 1.1rem;
    }

    .before-after > div span {
      display: inline-block;
      font-size: 0.72rem;
      font-weight: 700;
      text-transform: uppercase;
      color: var(--court-emerald-dark);
      margin-bottom: 0.3rem;
    }

    .before-after > div p {
      font-size: 0.86rem;
      color: var(--text-secondary);
      line-height: 1.5;
    }

    /* ===== EVIDENCE COMPACT FIGURE (FIXED HEIGHT, NO VERTICAL BLOAT) ===== */
    .compact-media-split {
      display: grid;
      grid-template-columns: 1.1fr 1fr;
      gap: 1.25rem;
      align-items: center;
      background: #fff;
      border-radius: var(--radius-lg);
      padding: 1.35rem 0;
      margin: 1rem 0;
    }

    .compact-media-box {
      height: 380px;
      border-radius: var(--radius-md);
      overflow: hidden;
      border: 1px solid #1e293b;
      background: #020617;
      display: flex;
      align-items: center;
      justify-content: center;
      position: relative;
    }

    .compact-media-box img {
      max-width: 100%;
      max-height: 100%;
      width: auto;
      height: auto;
      object-fit: contain;
      display: block;
    }

    .compact-media-tag {
      position: absolute;
      top: 8px;
      right: 8px;
      font-family: 'JetBrains Mono', monospace;
      font-size: 0.68rem;
      font-weight: 700;
      background: rgba(15, 23, 42, 0.8);
      color: #38bdf8;
      padding: 0.15rem 0.45rem;
      border-radius: 4px;
      backdrop-filter: blur(4px);
    }

    .compact-media-desc {
      display: flex;
      flex-direction: column;
      gap: 0.4rem;
    }

    .compact-media-desc h4 {
      font-size: 0.95rem;
      font-weight: 800;
      color: var(--text-primary);
    }

    .compact-media-desc p {
      font-size: 0.86rem;
      color: var(--text-secondary);
      line-height: 1.58;
    }

    /* 2-UP COMPACT GALLERY */
    .evidence-grid-compact {
      display: grid;
      grid-template-columns: repeat(2, 1fr);
      gap: 1.1rem;
      margin: 1rem 0;
    }

    .evidence-card-compact {
      background: #fff;
      border: 1px solid var(--border-medium);
      border-radius: var(--radius-md);
      overflow: hidden;
      display: flex;
      flex-direction: column;
    }

    .evidence-card-compact .img-wrap {
      height: 380px;
      background: #020617;
      border-bottom: 1px solid rgba(255, 255, 255, 0.08);
      overflow: hidden;
      position: relative;
      display: flex;
      align-items: center;
      justify-content: center;
    }

    .evidence-card-compact .img-wrap img {
      max-width: 100%;
      max-height: 100%;
      width: auto;
      height: auto;
      object-fit: contain;
      display: block;
      transition: transform 0.25s ease;
    }

    .evidence-card-compact:hover .img-wrap img {
      transform: scale(1.02);
    }

    .evidence-card-compact .meta-wrap {
      padding: 0.75rem 0.9rem;
      display: flex;
      flex-direction: column;
      gap: 0.2rem;
    }

    .evidence-card-compact .meta-title {
      font-size: 0.82rem;
      font-weight: 700;
      color: var(--text-primary);
      display: flex;
      justify-content: space-between;
      align-items: center;
    }

    .evidence-card-compact .meta-sub {
      font-size: 0.74rem;
      color: var(--text-muted);
      line-height: 1.4;
    }

    /* ===== INSIGHT & ISSUE BOXES ===== */
    .insight-box {
      background: #f0fdf4;
      border-right: 3px solid var(--court-emerald);
      border-radius: var(--radius-md);
      padding: 0.9rem 1.15rem;
      font-size: 0.88rem;
      color: #14532d;
      line-height: 1.6;
      margin: 1rem 0;
    }

    .issue-box {
      background: #fffbeb;
      border-right: 3px solid var(--amber-warn);
      border-radius: var(--radius-md);
      padding: 0.9rem 1.15rem;
      font-size: 0.88rem;
      color: #78350f;
      line-height: 1.6;
      margin: 1rem 0;
    }

    /* ===== TABLES ===== */
    .table-scroll {
      overflow-x: auto;
      margin-top: 1rem;
      border-radius: var(--radius-lg);
      border: 1px solid var(--border-light);
      box-shadow: var(--shadow-subtle);
    }

    .styled-table {
      width: 100%;
      border-collapse: collapse;
      background: #fff;
      font-size: 0.88rem;
      text-align: right;
    }

    .styled-table caption {
      text-align: right;
      padding: 0.6rem 1rem;
      font-size: 0.76rem;
      color: var(--text-muted);
      background: var(--bg-subtle);
      border-bottom: 1px solid var(--border-light);
      font-weight: 600;
    }

    .styled-table th {
      background: #f8fafc;
      color: var(--text-primary);
      font-weight: 700;
      padding: 0.8rem 1rem;
      border-bottom: 1px solid var(--border-medium);
      white-space: nowrap;
    }

    .styled-table td {
      padding: 0.85rem 1rem;
      border-bottom: 1px solid var(--border-light);
      vertical-align: middle;
    }

    .styled-table tbody tr:last-child td {
      border-bottom: none;
    }

    .styled-table tbody tr:hover {
      background: #f8fafc;
    }

    .status-pill {
      display: inline-flex;
      align-items: center;
      gap: 0.35rem;
      font-size: 0.74rem;
      font-weight: 700;
      padding: 0.2rem 0.6rem;
      border-radius: var(--radius-full);
      white-space: nowrap;
    }

    .status-pill.done {
      background: var(--court-emerald-light);
      color: var(--court-emerald-dark);
      border: 1px solid rgba(5, 150, 105, 0.25);
    }

    .status-pill.progress {
      background: var(--sky-blue-light);
      color: var(--sky-blue);
      border: 1px solid rgba(2, 132, 199, 0.25);
      
    }

    .status-pill.blocked {
      background: var(--rose-danger-light);
      color: var(--rose-danger);
      border: 1px solid rgba(220, 38, 38, 0.25);
    }

    /* ===== DATA VIZ (STACK & BARS) ===== */
    .viz-card {
      background: #fff;
      border: 1px solid var(--border-light);
      border-radius: var(--radius-lg);
      padding: 1.25rem;
      margin-top: 1rem;
    }

    .viz-card h5 {
      font-size: 0.9rem;
      font-weight: 700;
      color: var(--text-primary);
      margin-bottom: 0.75rem;
    }

    .stack {
      display: flex;
      height: 28px;
      border-radius: var(--radius-md);
      overflow: hidden;
      box-shadow: inset 0 1px 2px rgba(0,0,0,0.06);
    }

    .stack div {
      display: flex;
      align-items: center;
      justify-content: center;
      font-family: 'JetBrains Mono', monospace;
      font-size: 0.78rem;
      font-weight: 700;
      color: #fff;
    }

    .stack div.train { background: var(--court-emerald); }
    .stack div.val { background: var(--sky-blue); }
    .stack div.test { background: #6366f1; }

    .legend {
      display: flex;
      flex-wrap: wrap;
      gap: 1rem;
      margin-top: 0.75rem;
      font-size: 0.76rem;
      color: var(--text-secondary);
    }

    .legend span {
      display: inline-flex;
      align-items: center;
      gap: 0.35rem;
    }

    .dot {
      width: 10px;
      height: 10px;
      border-radius: 50%;
      background: var(--court-emerald);
      display: inline-block;
    }

    .dot.sky { background: var(--sky-blue); }
    .dot.indigo { background: #6366f1; }

    /* ===== STAGE 7: HIGH-END BENCHMARK DASHBOARD ===== */
    .benchmark-dashboard {
      background: #fff;
      border: 1px solid var(--border-light);
      border-radius: var(--radius-lg);
      padding: 1.4rem;
      margin-top: 1.1rem;
    }

    .metric-delta-grid {
      display: grid;
      grid-template-columns: repeat(4, 1fr);
      gap: 1rem;
      margin-bottom: 1.5rem;
    }

    .metric-delta-card {
      background: var(--bg-subtle);
      border: 1px solid var(--border-light);
      border-radius: var(--radius-md);
      padding: 1rem;
      display: flex;
      flex-direction: column;
      gap: 0.35rem;
    }

    .metric-delta-card .title {
      font-size: 0.78rem;
      font-weight: 700;
      color: var(--text-muted);
    }

    .metric-delta-card .values {
      display: flex;
      align-items: baseline;
      justify-content: space-between;
      margin-top: 0.2rem;
    }

    .metric-delta-card .val-num {
      font-family: 'JetBrains Mono', monospace;
      font-size: 1.35rem;
      font-weight: 800;
      color: var(--text-primary);
    }

    .metric-delta-card .delta-tag {
      font-family: 'JetBrains Mono', monospace;
      font-size: 0.72rem;
      font-weight: 700;
      padding: 0.1rem 0.4rem;
      border-radius: 4px;
    }

    .delta-positive { background: #dcfce7; color: #15803d; }
    .delta-neutral { background: #f1f5f9; color: #475569; }
    .delta-warning { background: #fef3c7; color: #b45309; }

    .dual-progress-bar {
      height: 6px;
      background: #e2e8f0;
      border-radius: 3px;
      overflow: hidden;
      margin-top: 0.4rem;
      position: relative;
    }

    .dual-progress-fill {
      height: 100%;
      border-radius: 3px;
      background: var(--court-emerald);
    }

    .class-ap-grid {
      display: grid;
      grid-template-columns: repeat(3, 1fr);
      gap: 1rem;
    }

    .class-ap-card {
      background: #fff;
      border: 1px solid var(--border-medium);
      border-radius: var(--radius-md);
      padding: 0.9rem 1.1rem;
      display: flex;
      flex-direction: column;
      gap: 0.4rem;
    }

    .class-ap-card.bottleneck {
      border-color: #f59e0b;
      background: #fffdfa;
    }

    .class-header-row {
      display: flex;
      align-items: center;
      justify-content: space-between;
    }

    .class-name {
      font-family: 'JetBrains Mono', monospace;
      font-size: 0.85rem;
      font-weight: 700;
      color: var(--text-primary);
    }

    .class-score {
      font-family: 'JetBrains Mono', monospace;
      font-size: 1.15rem;
      font-weight: 800;
      color: var(--court-emerald-dark);
    }

    .class-score.warn { color: var(--amber-warn); }

    .class-ap-card p {
      font-size: 0.76rem;
      color: var(--text-muted);
      line-height: 1.45;
    }

    /* ===== STAGE 09: MEDIAPIPE POSE OVERHAUL ===== */
    .pose-inspector-card {
      background: #fff;
      border: 1px solid var(--border-light);
      border-radius: var(--radius-lg);
      padding: 1.35rem;
      margin-top: 1rem;
    }

    .pose-telemetry-grid {
      display: grid;
      grid-template-columns: 1.15fr 1fr;
      gap: 1.5rem;
      align-items: center;
    }

    .pose-preview-box {
      height: 380px;
      background: #020617;
      border-radius: var(--radius-md);
      overflow: hidden;
      border: 1px solid #1e293b;
      position: relative;
      display: flex;
      align-items: center;
      justify-content: center;
    }

    .pose-preview-box img {
      max-width: 100%;
      max-height: 100%;
      width: auto;
      height: auto;
      object-fit: contain;
      display: block;
    }

    .pose-live-badge {
      position: absolute;
      top: 10px;
      right: 10px;
      font-family: 'JetBrains Mono', monospace;
      font-size: 0.7rem;
      font-weight: 700;
      background: rgba(5, 150, 105, 0.9);
      color: #fff;
      padding: 0.2rem 0.55rem;
      border-radius: 4px;
      backdrop-filter: blur(4px);
    }

    .pose-angles-list {
      display: flex;
      flex-direction: column;
      gap: 0.65rem;
    }

    .pose-angle-row {
      display: grid;
      grid-template-columns: 140px 1fr 50px;
      align-items: center;
      gap: 0.75rem;
      font-size: 0.8rem;
    }

    .pose-angle-label {
      color: var(--text-secondary);
      font-weight: 600;
      white-space: nowrap;
    }

    .pose-angle-bar-track {
      background: #f1f5f9;
      height: 10px;
      border-radius: 5px;
      overflow: hidden;
      border: 1px solid var(--border-light);
    }

    .pose-angle-bar-fill {
      height: 100%;
      background: var(--court-emerald);
      border-radius: 5px;
    }

    .pose-angle-bar-fill.dim {
      background: var(--sky-blue);
    }

    .pose-angle-val {
      font-family: 'JetBrains Mono', monospace;
      font-size: 0.78rem;
      font-weight: 700;
      color: var(--text-primary);
      text-align: left;
    }

    /* ===== TIMELINE (STAGE LOG) ===== */
    .timeline {
      position: relative;
      padding-right: 2.35rem;
    }

    .timeline::before {
      content: "";
      position: absolute;
      top: 14px;
      bottom: 14px;
      right: 12px;
      width: 2px;
      z-index: 0;
      background: linear-gradient(to bottom, var(--court-emerald) 0%, var(--court-emerald) 84%, var(--sky-blue) 96%, var(--border-medium) 100%);
    }

    .timeline-list {
      list-style: none;
      display: flex;
      flex-direction: column;
      gap: 1.5rem;
      position: relative;
      z-index: 1;
    }

    .timeline-item {
      position: relative;
      z-index: 1;
    }

    .js-stage-log #stage-log .timeline-item {
      opacity: 0;
      transform: translateY(16px);
      will-change: opacity, transform;
      transition:
        opacity 0.55s cubic-bezier(0.22, 1, 0.36, 1) var(--stage-delay, 0ms),
        transform 0.55s cubic-bezier(0.22, 1, 0.36, 1) var(--stage-delay, 0ms);
    }

    .js-stage-log #stage-log .timeline-item .timeline-dot {
      transform: scale(0.75);
      transition: transform 0.42s cubic-bezier(0.22, 1, 0.36, 1) var(--stage-delay, 0ms);
    }

    .js-stage-log #stage-log .timeline-item.is-revealed {
      opacity: 1;
      transform: translateY(0);
    }

    .js-stage-log #stage-log .timeline-item.is-revealed .timeline-dot {
      transform: scale(1);
    }

    @media (prefers-reduced-motion: reduce) {
      .js-stage-log #stage-log .timeline-item,
      .js-stage-log #stage-log .timeline-item .timeline-dot {
        opacity: 1;
        transform: none;
        transition: none;
      }
    }

    @media print {
      #stage-log .timeline-item {
        opacity: 1 !important;
        transform: none !important;
        transition: none !important;
      }
      #stage-log .timeline-item .timeline-dot {
        transform: none !important;
        transition: none !important;
      }
    }

    .timeline-dot {
      position: absolute;
      top: 10px;
      right: -2.35rem;
      width: 28px;
      height: 28px;
      border-radius: 50%;
      background: #fff;
      border: 2px solid var(--border-medium);
      display: flex;
      align-items: center;
      justify-content: center;
      font-size: 0.78rem;
      font-weight: 800;
      line-height: 1;
      direction: ltr;
      unicode-bidi: isolate;
      font-variant-numeric: tabular-nums;
      color: var(--text-muted);
      z-index: 2;
      box-shadow: 0 0 0 3px #fff;
    }

    .timeline-dot.completed {
      background: var(--court-emerald);
      border-color: var(--court-emerald);
      color: #fff;
    }

    .timeline-dot.in-progress {
      background: var(--sky-blue);
      border-color: var(--sky-blue);
      color: #fff;
      box-shadow: 0 0 0 4px rgba(2, 132, 199, 0.18);
    }

    #tracking-stage-10 {
      border-color: rgba(2, 132, 199, 0.35);
      box-shadow: 0 6px 20px -4px rgba(2, 132, 199, 0.08);
    }

    .timeline-dot.planned {
      background: #fff;
      border-color: var(--text-muted);
      color: var(--text-muted);
    }

    .timeline-card {
      background: #fff;
      border: 1px solid var(--border-light);
      border-radius: var(--radius-lg);
      padding: 1.25rem 1.4rem;
      box-shadow: var(--shadow-subtle);
    }

    .timeline-card-header {
      display: flex;
      align-items: center;
      justify-content: space-between;
      gap: 1rem;
      margin-bottom: 0.5rem;
    }

    .timeline-card-header h4 {
      font-size: 0.98rem;
      font-weight: 800;
      color: var(--text-primary);
    }

    .timeline-status {
      font-size: 0.72rem;
      font-weight: 700;
      padding: 0.15rem 0.5rem;
      border-radius: var(--radius-full);
    }

    .timeline-status.completed {
      background: var(--court-emerald-light);
      color: var(--court-emerald-dark);
    }

    .timeline-status.in-progress {
      background: var(--sky-blue-light);
      color: var(--sky-blue);
    }

    .timeline-status.planned {
      background: #f1f5f9;
      color: var(--text-muted);
    }

    .timeline-insight {
      font-size: 0.88rem;
      color: var(--text-secondary);
      line-height: 1.6;
      margin-bottom: 0.75rem;
    }

    .timeline-metrics {
      display: flex;
      flex-wrap: wrap;
      gap: 0.75rem;
      margin: 0.75rem 0;
    }

    .timeline-metric {
      background: var(--bg-subtle);
      border: 1px solid var(--border-light);
      border-radius: var(--radius-md);
      padding: 0.45rem 0.75rem;
      display: flex;
      flex-direction: column;
      min-width: 110px;
    }

    .timeline-metric b {
      font-family: 'JetBrains Mono', monospace;
      font-size: 1.05rem;
      font-weight: 800;
      color: var(--text-primary);
    }

    .timeline-metric span {
      font-size: 0.72rem;
      color: var(--text-muted);
    }

    .timeline-decision {
      background: #f1f4f8;
      border-right: 3px solid var(--text-muted);
      border-radius: var(--radius-sm);
      padding: 0.6rem 0.85rem;
      font-size: 0.82rem;
      color: var(--text-secondary);
      margin-top: 0.75rem;
      line-height: 1.55;
    }

    .timeline-details {
      margin-top: 0.75rem;
      border-top: 1px dashed var(--border-light);
      padding-top: 0.6rem;
    }

    .timeline-details summary {
      font-size: 0.78rem;
      font-weight: 700;
      color: var(--court-emerald-dark);
      cursor: pointer;
      user-select: none;
    }

    .timeline-details summary:hover {
      text-decoration: underline;
    }

    .timeline-details ul {
      margin-top: 0.5rem;
      padding-inline-start: 1.25rem;
      font-size: 0.82rem;
      color: var(--text-secondary);
      line-height: 1.55;
    }

    /* ===== PIPELINE FLOW ===== */
    .pipeline-flow {
      direction: rtl;
      display: flex;
      align-items: center;
      gap: 0.2em;
      overflow-x: auto;
      padding: 0.85rem 0.2rem;
      scrollbar-width: thin;
    }

    .pipeline-stage-card {
      background: #fff;
      border: 1px solid var(--border-medium);
      border-top: 3px solid var(--court-emerald);
      border-radius: var(--radius-lg);
      padding: 0.85rem 1rem;
      min-width: 110px;
      flex: 1;
      display: flex;
      flex-direction: column;
      align-items: center;
      text-align: center;
      box-shadow: var(--shadow-subtle);
      transition: transform 0.18s ease, box-shadow 0.18s ease;
    }

    .pipeline-stage-card:hover {
      transform: translateY(-2px);
      box-shadow: var(--shadow-card);
    }

    .pipeline-stage-badge {
      width: 24px;
      height: 24px;
      border-radius: 50%;
      background: var(--court-emerald);
      color: #fff;
      font-family: 'JetBrains Mono', monospace;
      font-size: 0.72rem;
      font-weight: 800;
      display: flex;
      align-items: center;
      justify-content: center;
      margin-bottom: 0.35rem;
    }

    .pipeline-stage-card b {
      font-size: 0.86rem;
      font-weight: 700;
      color: var(--text-primary);
      white-space: nowrap;
    }

    .pipeline-stage-card small {
      font-size: 0.72rem;
      color: var(--text-muted);
      margin-top: 0.15rem;
      white-space: nowrap;
    }

    .pipeline-arrow {
      font-size: 0.95rem;
      font-weight: 800;
      color: var(--court-emerald);
      background: var(--court-emerald-light);
      width: 24px;
      height: 24px;
      border-radius: 50%;
      display: inline-flex;
      align-items: center;
      justify-content: center;
      flex-shrink: 0;
    }

    /* ===== FORMULA CARD (LIGHT THEME MATCHED) ===== */
    .formula-card {
      background: #f8fafc !important;
      border: 1px solid var(--border-medium) !important;
      border-radius: var(--radius-lg) !important;
      padding: 1.1rem 1.35rem !important;
      box-shadow: var(--shadow-subtle) !important;
      color: var(--text-primary) !important;
      margin-block: 1rem;
    }

    .formula-head {
      display: flex;
      align-items: center;
      justify-content: space-between;
      gap: 0.8rem;
      margin-bottom: 0.65rem;
      border-bottom: 1px solid var(--border-light);
      padding-bottom: 0.45rem;
    }

    .formula-head span {
      font-size: 0.82rem;
      font-weight: 700;
      color: var(--court-emerald-dark);
      font-family: 'JetBrains Mono', monospace;
    }

    .formula-copy {
      background: #fff;
      color: var(--text-secondary);
      border: 1px solid var(--border-medium);
      border-radius: var(--radius-sm);
      padding: 0.25rem 0.65rem;
      font-size: 0.72rem;
      font-weight: 600;
      cursor: pointer;
      transition: all 0.15s ease;
    }

    .formula-copy:hover {
      background: var(--court-emerald-light);
      color: var(--court-emerald-dark);
      border-color: var(--court-emerald);
    }

    .formula-expression {
      background: #020617;
      border: 1px solid var(--border-light);
      border-radius: var(--radius-md);
      padding: 0.85rem 1rem;
      color: #ffffff;
      overflow-x: auto;
      direction: ltr;
      text-align: center;
      font-size: 1.05rem;
    }

    /* ===== WALL TARGET VISUALIZATION ===== */
    .wall-target-canvas {
      background: #0f172a;
      border-radius: var(--radius-lg);
      position: relative;
      overflow: hidden;
      border: 2px solid var(--border-medium);
      direction: ltr; /* Standard CV coordinate origin at top-left */
    }

    .wall-marking-net {
      position: absolute;
      bottom: 25%;
      left: 0;
      right: 0;
      height: 2px;
      background: rgba(255, 255, 255, 0.4);
      border-top: 1px dashed rgba(255, 255, 255, 0.8);
    }

    .wall-marking-mid-h {
      position: absolute;
      top: 50%;
      left: 0;
      right: 0;
      height: 1px;
      background: rgba(255, 255, 255, 0.2);
    }

    .wall-marking-mid-v {
      position: absolute;
      top: 0;
      bottom: 0;
      left: 50%;
      width: 1px;
      background: rgba(255, 255, 255, 0.2);
    }

    .wall-target-point {
      position: absolute;
      transform: translate(-50%, -50%);
      display: flex;
      flex-direction: column;
      align-items: center;
      gap: 2px;
    }

    .target-dot {
      width: 16px;
      height: 16px;
      border-radius: 50%;
      background: #84cc16;
      border: 2px solid #fff;
      box-shadow: 0 0 10px #84cc16;
      color: #000;
      font-size: 0.65rem;
      font-weight: 800;
      display: flex;
      align-items: center;
      justify-content: center;
    }

    .target-tag {
      font-size: 0.65rem;
      color: #f8fafc;
      background: rgba(0,0,0,0.6);
      padding: 0.1rem 0.35rem;
      border-radius: 3px;
      white-space: nowrap;
    }

    .wall-coords-label {
      position: absolute;
      bottom: 6px;
      left: 10px;
      right: 10px;
      display: flex;
      justify-content: space-between;
      font-family: 'JetBrains Mono', monospace;
      font-size: 0.65rem;
      color: rgba(255, 255, 255, 0.6);
      direction: ltr; /* Fix RTL coordinate inversion: TL stays left, TR stays right */
    }

    /* ===== ACCORDION ===== */
    .accordion {
      background: #fff;
      border: 1px solid var(--border-light);
      border-radius: var(--radius-lg);
      padding: 1rem 1.25rem;
      margin-top: 1.25rem;
    }

    .accordion summary {
      font-size: 0.9rem;
      font-weight: 700;
      color: var(--text-primary);
      cursor: pointer;
      user-select: none;
      display: flex;
      align-items: center;
      justify-content: space-between;
    }

    .accordion summary::-webkit-details-marker {
      display: none;
    }

    .accordion summary::after {
      content: "+";
      font-size: 1.1rem;
      font-weight: 700;
      color: var(--court-emerald);
    }

    .accordion[open] summary::after {
      content: "-";
    }

    .accordion > div {
      margin-top: 1rem;
      padding-top: 0.75rem;
      border-top: 1px solid var(--border-light);
      padding-right: 18px;
    }

    /* ===== FOOTER & BACK TO TOP ===== */
    .report-footer {
      max-width: 1240px;
      margin: 2.5rem auto 0;
      padding: 1.5rem 1.5rem 0;
      border-top: 1px solid var(--border-light);
      display: flex;
      align-items: center;
      justify-content: space-between;
      flex-wrap: wrap;
      gap: 1rem;
      font-size: 0.8rem;
      color: var(--text-muted);
    }

    .back-to-top {
      display: none;
      position: fixed;
      bottom: 1.5rem;
      left: 1.5rem;
      width: 42px;
      height: 42px;
      border-radius: 50%;
      background: var(--court-emerald);
      color: #fff;
      border: none;
      font-size: 1.1rem;
      font-weight: 800;
      cursor: pointer;
      align-items: center;
      justify-content: center;
      box-shadow: 0 4px 14px rgba(5, 150, 105, 0.35);
      z-index: 1800;
      transition: background 0.15s ease, transform 0.15s ease;
    }

    .back-to-top:hover {
      background: var(--court-emerald-dark);
      transform: translateY(-2px);
    }

    /* ===== METHODOLOGY PILLS (SEPARATE FROM ENGINEERING STATUS PILLS) ===== */
    .methodology-pill {
      display: inline-flex;
      align-items: center;
      gap: 0.35rem;
      padding: 0.18rem 0.65rem;
      border-radius: var(--radius-full);
      font-size: 0.72rem;
      font-weight: 600;
      background: var(--sky-blue-light);
      color: var(--sky-blue);
      border: 1px solid rgba(2, 132, 199, 0.22);
      white-space: nowrap;
    }

    /* Mini Grids with Responsive Mobile Collapse */
    .rules-grid-2 {
      display: grid;
      grid-template-columns: repeat(2, 1fr);
      gap: 0.45rem;
      margin-top: 0.9rem;
    }

    .biomech-mini-grid {
      display: grid;
      grid-template-columns: repeat(2, 1fr);
      gap: 0.4rem;
    }

    /* ===== RESPONSIVENESS ===== */
    @media (max-width: 1024px) {
      .desktop-subnav {
        display: none;
      }

      body {
        padding-top: calc(var(--header-h) + 1.25rem);
      }

      html {
        scroll-padding-top: calc(var(--header-h) + 1rem);
      }

      .hamburger-btn {
        display: flex;
      }

      .hero {
        grid-template-columns: minmax(0, 1fr);
        gap: 2rem;
        padding: 2rem;
      }

      .study-facts {
        grid-template-columns: repeat(2, 1fr);
      }

      .metric-delta-grid {
        grid-template-columns: repeat(2, 1fr);
      }

      .pose-telemetry-grid {
        grid-template-columns: 1fr;
      }
    }

    @media (max-width: 768px) {
      .study-facts {
        grid-template-columns: 1fr;
      }

      .card-grid-2, .card-grid-3, .evidence-grid-compact, .compact-media-split, .speed-panel, .class-ap-grid {
        grid-template-columns: 1fr;
      }

      .before-after {
        grid-template-columns: 1fr;
      }

      .section-card {
        padding: 1.4rem;
      }

      .header-subtitle-text {
        display: none;
      }
    }

    @media (max-width: 640px) {
      .styled-table {
        display: block;
        max-width: 100%;
        overflow-x: auto;
      }

      .container, .header-inner {
        padding-inline: 1rem;
      }

      .hero {
        padding: 1.5rem 0 2rem;
      }

      .hero h1 {
        font-size: clamp(1.75rem, 7.5vw, 2.5rem);
        overflow-wrap: anywhere;
      }

      .kicker {
        max-width: 100%;
        letter-spacing: 0;
      }

      .hero-actions .btn {
        white-space: normal;
      }

      .header-tag-pill, .header-actions {
        display: none;
      }

      .hero-window-footer {
        overflow-wrap: anywhere;
      }

      .rules-grid-2,
      .biomech-mini-grid {
        grid-template-columns: 1fr;
      }
    }

    /* ===== PRINT SPECIFICATION ===== */
    @media print {
      @page {
        size: A4 portrait;
        margin: 12mm;
      }

      body {
        padding: 0;
        background: #fff;
        color: #000;
        font-size: 0.85rem;
      }

      .fixed-header, .desktop-subnav, .mobile-nav-drawer, .mobile-nav-overlay,
      .image-modal-overlay, .back-to-top, .scroll-progress, .skip-link, .formula-copy, .btn {
        display: none !important;
      }

      .section-card, .hero, .detail-card, .fact-item {
        box-shadow: none !important;
        border: 1px solid #cbd5e1 !important;
        break-inside: avoid;
        margin-bottom: 1rem;
      }

      .accordion > div {
        display: block !important;
      }
    }
  
    /* ===== SECTION 10: PILLARS & CERTAINTY CARDS ===== */
    .pillar-card {
      margin: 0;
      display: flex;
      flex-direction: column;
      justify-content: space-between;
      border-top: 3px solid var(--court-emerald);
    }

    .pillar-card:nth-child(2) {
      border-top-color: var(--sky-blue);
    }

    .pillar-card:nth-child(3) {
      border-top-color: var(--amber-warn);
    }

    .pillar-card-head {
      text-align: right;
      padding-bottom: 0.75rem;
      border-bottom: 1px solid var(--border-light);
      margin-bottom: 0.85rem;
    }

    .pillar-card-head h3 {
      margin: 0;
      font-size: 1.02rem;
      color: var(--text-primary);
      font-weight: 800;
    }

    .pillar-card-text {
      font-size: 0.84rem;
      color: var(--text-secondary);
      line-height: 1.68;
      margin: 0 0 1rem 0;
      text-align: right;
    }

    .sim-box {
      background: var(--bg-subtle);
      border: 1px solid var(--border-light);
      border-radius: 10px;
      padding: 0.85rem;
      margin-top: auto;
    }

    .certainty-card {
      background: #fff;
      border: 1px solid var(--border-light);
      border-radius: 10px;
      padding: 1rem;
      display: flex;
      flex-direction: column;
      justify-content: space-between;
    }

    .certainty-card--emerald {
      border-top: 3px solid var(--court-emerald);
    }

    .certainty-card--sky {
      border-top: 3px solid var(--sky-blue);
    }

    .certainty-card--amber {
      border-top: 3px solid var(--amber-warn);
    }

    /* ===== INTERACTIVE IMAGE MODAL (LIGHTBOX) ===== */
    .image-modal-overlay {
      position: fixed;
      inset: 0;
      z-index: 99999;
      background: rgba(2, 6, 23, 0.9);
      backdrop-filter: blur(10px);
      -webkit-backdrop-filter: blur(10px);
      display: flex;
      align-items: center;
      justify-content: center;
      padding: 1.25rem;
      opacity: 0;
      pointer-events: none;
      transition: opacity 0.25s ease;
    }

    .image-modal-overlay.open {
      opacity: 1;
      pointer-events: auto;
    }

    .image-modal-container {
      background: #0f172a;
      border: 1px solid #334155;
      border-radius: var(--radius-lg);
      box-shadow: 0 25px 60px -15px rgba(0, 0, 0, 0.75), 0 0 0 1px rgba(255, 255, 255, 0.1);
      max-width: 95vw;
      max-height: 94vh;
      display: flex;
      flex-direction: column;
      overflow: hidden;
      transform: scale(0.95);
      transition: transform 0.25s cubic-bezier(0.16, 1, 0.3, 1);
    }

    .image-modal-overlay.open .image-modal-container {
      transform: scale(1);
    }

    .image-modal-header {
      background: #1e293b;
      padding: 0.75rem 1.25rem;
      display: flex;
      align-items: center;
      justify-content: space-between;
      border-bottom: 1px solid rgba(255, 255, 255, 0.08);
      gap: 1rem;
    }

    .image-modal-title {
      font-size: 0.8rem;
      font-weight: 700;
      color: #f8fafc;
      white-space: nowrap;
      overflow: hidden;
      text-overflow: ellipsis;
    }

    .image-modal-close {
      background: rgba(255, 255, 255, 0.08);
      border: 1px solid rgba(255, 255, 255, 0.15);
      color: #f8fafc;
      width: 32px;
      height: 32px;
      border-radius: 50%;
      font-size: 1.35rem;
      line-height: 1;
      display: flex;
      align-items: center;
      justify-content: center;
      cursor: pointer;
      transition: background 0.2s ease, transform 0.2s ease, border-color 0.2s ease;
      padding: 0;
    }

    .image-modal-close:hover {
      background: #ef4444;
      border-color: #ef4444;
      transform: scale(1.1);
    }

    .image-modal-body {
      background: #020617;
      padding: 0.85rem;
      display: flex;
      align-items: center;
      justify-content: center;
      overflow: auto;
      max-height: calc(94vh - 110px);
    }

    .image-modal-body img,
    .image-modal-body video {
      max-width: 90vw;
      max-height: calc(90vh - 120px);
      width: auto;
      height: auto;
      object-fit: contain;
      border-radius: var(--radius-sm);
      box-shadow: 0 10px 35px rgba(0, 0, 0, 0.6);
      display: block;
    }

    .image-modal-footer {
      background: #1e293b;
      padding: 0.6rem 1.25rem;
      display: flex;
      align-items: center;
      justify-content: space-between;
      border-top: 1px solid rgba(255, 255, 255, 0.08);
      font-size: 0.78rem;
      color: #94a3b8;
      gap: 1rem;
    }

    .image-modal-dim {
      font-family: 'JetBrains Mono', monospace;
      color: #38bdf8;
      font-weight: 700;
      white-space: nowrap;
      direction: ltr;
    }

    /* Clickable image affordance */
    .evidence-card-compact .img-wrap,
    .compact-media-box,
    .pose-preview-box,
    .hero-window-body {
      cursor: zoom-in;
      position: relative;
    }

    .zoom-hint-badge {
      position: absolute;
      bottom: 8px;
      left: 8px;
      background: rgba(15, 23, 42, 0.85);
      color: #f8fafc;
      font-size: 0.68rem;
      font-weight: 600;
      padding: 0.2rem 0.5rem;
      border-radius: 4px;
      backdrop-filter: blur(4px);
      display: flex;
      align-items: center;
      gap: 0.3rem;
      opacity: 0.8;
      transition: opacity 0.2s ease, transform 0.2s ease;
      pointer-events: none;
      border: 1px solid rgba(255, 255, 255, 0.1);
    }

    .evidence-card-compact:hover .zoom-hint-badge,
    .compact-media-box:hover .zoom-hint-badge,
    .pose-preview-box:hover .zoom-hint-badge,
    .hero-window-body:hover .zoom-hint-badge {
      opacity: 1;
      transform: scale(1.04);
    }
</style>

  <script>
    window.MathJax = {
      tex: { inlineMath: [['\\(', '\\)']], displayMath: [['\\[', '\\]']], processEscapes: true },
      options: { skipHtmlTags: ['script', 'noscript', 'style', 'textarea', 'pre', 'code'] },
      chtml: { scale: 0.94 },
      startup: {
        ready: () => {
          MathJax.startup.defaultReady();
          MathJax.startup.promise.then(() => document.documentElement.classList.add('mathjax-ready'));
        }
      }
    };
  </script>
  <script async src="https://cdn.jsdelivr.net/npm/mathjax@3/es5/tex-chtml.js"></script>
</head>

<body>
  <a href="#main-content" class="skip-link">דילוג לתוכן המרכזי</a>
  <div class="scroll-progress" aria-hidden="true"></div>

  <!-- FIXED HEADER (CLEANED: NO KPI BADGE, NO POSE BUTTON) -->
  <header class="fixed-header" id="main-header">
    <div class="header-inner">
      <div class="header-brand-group">
        <button class="hamburger-btn" id="hamburgerBtn" onclick="toggleMobileNav()" aria-label="תפריט פרקים" title="פרקי הדוח">
          <span class="hamburger-line"></span>
          <span class="hamburger-line"></span>
          <span class="hamburger-line"></span>
        </button>
        <div class="brand-logo-badge" aria-hidden="true">
          <svg viewBox="0 0 24 24"><circle cx="12" cy="12" r="9"></circle><path d="M12 3a9 9 0 0 0 0 18"></path><path d="M3 12a9 9 0 0 0 18 0"></path></svg>
        </div>
        <div class="header-title-box">
          <div class="header-title-text">
            <span>Tennis AI Coach</span>
          </div>
          <span class="header-subtitle-text">ראייה ממוחשבת בטניס מונוקולרי · פרויקט גמר AI Engineering</span>
        </div>
      </div>

      <div class="header-actions">
        <a class="btn btn-secondary btn-sm" href="../../artifacts/roboflow/tennis-analysis.mp4" data-video-modal data-video-title="וידאו מנותח · analytics_preview.mp4">
          <span>וידאו מנותח</span>
          <span dir="ltr">MP4</span>
        </a>
        <a class="btn btn-secondary btn-sm" href="#stage-log">יומן שלבים</a>
        <a class="btn btn-primary btn-sm app-launch-link" href="/">מעבר לאפליקציה ↗</a>
      </div>
    </div>
  </header>

  <!-- DESKTOP SUBNAV / CHAPTER STRIP -->
  <nav class="desktop-subnav" id="desktopSubnav" aria-label="פרקי הדוח">
    <div class="subnav-inner">
      <a class="subnav-link active" href="#hero-summary"><span class="subnav-idx">01</span><span>סקירה</span></a>
      <a class="subnav-link" href="#goal"><span class="subnav-idx">02</span><span>מטרה ומחקר</span></a>
      <a class="subnav-link" href="#readiness"><span class="subnav-idx">03</span><span>מוכנות וחסמים</span></a>
      <a class="subnav-link" href="#data-split"><span class="subnav-idx">04</span><span>חלוקת נתונים</span></a>
      <a class="subnav-link" href="#stage-log"><span class="subnav-idx">05</span><span>יומן שלבים</span></a>
      <a class="subnav-link" href="#temporal-pipeline"><span class="subnav-idx">06</span><span>פייפליין</span></a>
      <a class="subnav-link" href="#wall-geometry"><span class="subnav-idx">07</span><span>כיול Wall ROI</span></a>
      <a class="subnav-link" href="#ball-tracking-methodology"><span class="subnav-idx">08</span><span>מעקב ואירועים</span></a>
      <a class="subnav-link" href="#event-pairing"><span class="subnav-idx">09</span><span>זיווג חבטה וקיר</span></a>
      <a class="subnav-link" href="#metrics-methodology"><span class="subnav-idx">10</span><span>מדדים ופיזיקה</span></a>
      <a class="subnav-link" href="#measured-results-summary"><span class="subnav-idx">11</span><span>סיכום ציונים</span></a>
      <a class="subnav-link" href="#conclusions"><span class="subnav-idx">12</span><span>תובנות ומסקנות</span></a>
    </div>
  </nav>

  <!-- MOBILE NAVIGATION DRAWER -->
  <div class="mobile-nav-overlay" id="mobileNavOverlay" onclick="closeMobileNav()"></div>
  <aside aria-label="תפריט פרקים לנייד" class="mobile-nav-drawer" id="mobileNavDrawer">
    <div class="mobile-nav-header">
      <div class="mobile-nav-title"><span>פרקי הדוח ההנדסי</span></div>
      <button aria-label="סגור תפריט" class="mobile-nav-close" onclick="closeMobileNav()">&times;</button>
    </div>
    <div class="mobile-nav-body">
      <a class="mobile-nav-item active" href="#hero-summary" onclick="closeMobileNav()"><span class="nav-idx">01</span><span>סקירה</span></a>
      <a class="mobile-nav-item" href="#goal" onclick="closeMobileNav()"><span class="nav-idx">02</span><span>מטרה ושאלת מחקר</span></a>
      <a class="mobile-nav-item" href="#readiness" onclick="closeMobileNav()"><span class="nav-idx">03</span><span>מפת מוכנות וחסמים</span></a>
      <a class="mobile-nav-item" href="#data-split" onclick="closeMobileNav()"><span class="nav-idx">04</span><span>חלוקת נתונים</span></a>
      <a class="mobile-nav-item" href="#stage-log" onclick="closeMobileNav()"><span class="nav-idx">05</span><span>יומן שלבים והחלטות</span></a>
      <a class="mobile-nav-item" href="#temporal-pipeline" onclick="closeMobileNav()"><span class="nav-idx">06</span><span>הפייפליין המלא</span></a>
      <a class="mobile-nav-item" href="#wall-geometry" onclick="closeMobileNav()"><span class="nav-idx">07</span><span>כיול Wall ROI והומוגרפיה</span></a>
      <a class="mobile-nav-item" href="#ball-tracking-methodology" onclick="closeMobileNav()"><span class="nav-idx">08</span><span>מעקב כדור ואירועים</span></a>
      <a class="mobile-nav-item" href="#event-pairing" onclick="closeMobileNav()"><span class="nav-idx">09</span><span>זיווג חבטה וקיר</span></a>
      <a class="mobile-nav-item" href="#metrics-methodology" onclick="closeMobileNav()"><span class="nav-idx">10</span><span>מדדים ואמינות פיזיקלית</span></a>
      <a class="mobile-nav-item" href="#measured-results-summary" onclick="closeMobileNav()"><span class="nav-idx">11</span><span>סיכום ציונים</span></a>
      <a class="mobile-nav-item" href="#conclusions" onclick="closeMobileNav()"><span class="nav-idx">12</span><span>תובנות ומסקנות</span></a>
    </div>
  </aside>

  <!-- MAIN CONTENT CONTAINER -->
  <div class="container">
    <main id="main-content">

      <!-- SECTION 01: HERO (IMPRESSIVE & WITH OLD VERSION.JPG AS HERO PREVIEW) -->
      <section class="hero" id="hero-summary" aria-labelledby="hero-title">
        <div class="hero-content">
          <span class="kicker">
            <span class="kicker-dot"></span>
            <span>מחקר הנדסי · Computer Vision & Deep Learning · פרויקט גמר 2026</span>
          </span>
          <h1 id="hero-title">
            מאימון מודל ועד
            <br>מאמן טניס ויזואלי
           <span class="hero-highlight">Computer Vision מונוקולרי בסמארטפון</span>
          </h1>
          <p class="hero-lead">
            דוח הנדסי ומחקרי מעמיק המתעד כיצד וידאו אימון טניס מונוקולרי בסמארטפון הופך לזיהוי חבטות מדויק, מפת פגיעות בקיר בהומוגרפיה דו-ממדית, מדדי מהירות מעוף ודשבורד אנליטי מסונכרן בזמן אמת.
          </p>
          <div class="hero-actions">
            <a class="btn btn-primary app-launch-link" href="/">מעבר לאפליקציה ↗</a>
            <a class="btn btn-secondary" href="#stage-log">לתהליך המחקר המלא ↓</a>
            <a class="btn btn-secondary" href="../../artifacts/roboflow/tennis-analysis.mp4" data-video-modal data-video-title="וידאו מנותח · analytics_preview.mp4">
              <span>צפייה בווידאו המנותח</span>
            </a>
          </div>
        </div>

        <!-- HERO SHOWCASE CARD -->
        <div class="hero-showcase">
          <div class="hero-window-frame">
            <div class="hero-window-topbar">
              <span class="window-pill">Final Output</span>
              <span class="window-title">analytics_preview.mp4</span>
              <div class="window-dots" aria-hidden="true"><span></span><span></span><span></span></div>
            </div>
            <div class="hero-window-body">
              <a class="hero-window-launch" href="../../artifacts/roboflow/tennis-analysis.mp4" data-video-modal data-video-title="וידאו מנותח · analytics_preview.mp4" aria-label="פתיחת הווידאו המנותח analytics_preview.mp4">
                <img src="../../artifacts/roboflow/tennis-analysis-poster.jpg" alt="הפלט הסופי המלא של המערכת: זיהוי שחקן, כדור, כיול קיר ודשבורד אנליטי מסונכרן" loading="eager">
                <span class="hero-play-badge"><span>&#9654;</span><span>צפייה בווידאו המנותח</span></span>
              </a>
            </div>
            <div class="hero-window-footer">
              <span>פלט מערכת נוכחי · RF-DETR + MediaPipe Pose + Wall Impulse (לחצו לצפייה בווידאו)</span>
            </div>
          </div>
        </div>
      </section>

      <!-- KPI STUDY FACTS -->
      <dl class="study-facts" aria-label="מדדי מפתח במחקר">
        <div class="fact-item">
          <dt>תמונות ב-Roboflow</dt>
          <dd>187</dd>
          <span class="fact-detail">111 train, 38 validation ו-38 test פנימי</span>
        </div>
        <div class="fact-item">
          <dt>Validation mAP@50</dt>
          <dd>99.0%</dd>
          <span class="fact-detail">RF-DETR Small על גרסת dataset v2</span>
        </div>
        <div class="fact-item">
          <dt>Test mAP@50</dt>
          <dd>97.7%</dd>
          <span class="fact-detail">Precision 100%, Recall 94.9%, F1 97.3%</span>
        </div>
        <div class="fact-item">
          <dt>Latency חציוני</dt>
          <dd>8.9 ms</dd>
          <span class="fact-detail">מדידת ענן על 38 בקשות ב-Test הפנימי</span>
        </div>
      </dl>

      <!-- EXECUTIVE FINDING -->
      <aside class="finding-box" aria-label="הממצא המרכזי במחקר">
        <h2>הפייפליין הקפוא אומת במלואו (Train, Validation ו-Final Test) ומחובר לאפליקציית האימון המלאה.</h2>
        <p>
          __EXECUTIVE_PURPOSE__
        </p>
        <p>__EXECUTIVE_VERDICT__</p>
      </aside>

      <!-- SECTION 02: GOAL & PROBLEM FORMULATION -->
      <section class="section-card" id="goal" aria-labelledby="goal-title">
        <div class="section-header">
          <span class="section-step-num">02 · הגדרת בעיה</span>
          <h2 id="goal-title">מטרת המוצר ושאלת המחקר</h2>
          <p>הגדרת בעיה מצומצמת ובת-ביצוע: שחקן יחיד, קיר יחיד, טלפון חכם סטנדרטי וסרטון אימון קצר.</p>
        </div>

        <div class="card-grid-2" style="margin-top:0;">
          <div class="info-card accent-emerald">
            <span class="decision-pill emerald">שאלת המחקר</span>
            <h3>שאלת המחקר המרכזית</h3>
            <p>
              האם ניתן להפיק ממצלמה מונוקולרית אחת (סמארטפון סטנדרטי) ספירת חבטות מדויקת, סיווג סוג החבטה (Forehand/Backhand), מיפוי מדויק של נקודת הפגיעה בקיר, ומהירות ממוצעת שימושית, תוך שמירה על סנכרון חזותי קפדני וגבולות טענה כנים?
            </p>
          </div>
          <div class="info-card accent-sky">
            <span class="decision-pill sky">האפליקציה המחוברת</span>
            <h3>חוויית המוצר שמומשה מקצה לקצה</h3>
            <p>
              התהליך הפעיל באפליקציה: <strong>העלאת סרטון אימון + בחירת יד וכיול קיר ← ניתוח אוטומטי אסינכרוני (FastAPI + SSE) ← צפייה חוזרת במסך מלא בדשבורד ותובנות אימון</strong>, כאשר המדדים מתעדכנים מסונכרנים לציר הזמן של הסרטון תוך הצגת ספי אמינות ברורים לכל ערך.
            </p>
          </div>
        </div>

        <h3 class="subtopic-heading"> מפת הוודאות: הפרדה קפדנית בין נמדד, מוערך ומוסק</h3>
        <div class="card-grid-3" style="margin-top:0; gap:1rem;">
          <div class="certainty-card certainty-card--emerald" style="display:flex; flex-direction:column; justify-content:space-between;">
            <div>
              <span class="decision-pill">Ground Truth & Predictions</span>
              <div style="display:flex; align-items:center; gap:0.5rem; margin:0.45rem 0;">
                <span style="display:inline-block; width:10px; height:10px; border-radius:50%; background:var(--court-emerald); flex-shrink:0;"></span>
                <strong style="color:var(--court-emerald); font-size:0.9rem;">נמדד ישירות · נתוני מקור וחיזויים (100% ודאות במקור)</strong>
              </div>
              <p style="font-size:0.81rem; color:var(--text-secondary); line-height:1.6; margin:0 0 0.65rem 0;">
                פריימים, קצב FPS וחותמות זמן הם נתוני מקור. תיבות הזיהוי של השחקן, הכדור והמחבט (BBoxes), 33 נקודות השלד (Landmarks) ופריימי אירועי המגע והפגיעה בקיר הם חיזויים אוטומטיים הניתנים להשוואה מול תיוג אנושי.
              </p>
            </div>
            <div style="font-size:0.74rem; color:var(--text-muted); background:var(--bg-subtle); padding:0.4rem 0.55rem; border-radius:6px;">
              בקרת שגיאה: בדיקת ביטחון הגלאי (מעל 0.50).
            </div>
          </div>
          <div class="certainty-card certainty-card--sky" style="display:flex; flex-direction:column; justify-content:space-between;">
            <div>
              <span class="decision-pill">Physical Estimations</span>
              <div style="display:flex; align-items:center; gap:0.5rem; margin:0.45rem 0;">
                <span style="display:inline-block; width:10px; height:10px; border-radius:50%; background:var(--sky-blue); flex-shrink:0;"></span>
                <strong style="color:var(--sky-blue); font-size:0.9rem;">מוערך בקירוב פיזיקלי · פיזיקה מחושבת (90% ודאות)</strong>
              </div>
              <p style="font-size:0.81rem; color:var(--text-secondary); line-height:1.6; margin:0 0 0.65rem 0;">
                זמן המעוף (flight time) בין מגע לפגיעה ומהירות המעוף הממוצעת (מרחק ידני לקיר חלקי זמן הטיסה), וכן בלימת הכבידה ווקטורי התנועה במסלול הכדור. זהו אומדן ממוצע, לא מדידת מהירות רגעית.
              </p>
            </div>
            <div style="font-size:0.74rem; color:var(--text-muted); background:var(--bg-subtle); padding:0.4rem 0.55rem; border-radius:6px;">
              בקרת שגיאה: פסילה אוטומטית מעל 250 קמ״ש (חריג פיזיקלי).
            </div>
          </div>
          <div class="certainty-card certainty-card--amber" style="display:flex; flex-direction:column; justify-content:space-between;">
            <div>
              <span class="decision-pill">Algorithmic Inferences</span>
              <div style="display:flex; align-items:center; gap:0.5rem; margin:0.45rem 0;">
                <span style="display:inline-block; width:10px; height:10px; border-radius:50%; background:var(--amber-warn); flex-shrink:0;"></span>
                <strong style="color:var(--amber-warn); font-size:0.9rem;">מוסק אלגוריתמית · הסקה היוריסטית (מותנית בספים)</strong>
              </div>
              <p style="font-size:0.81rem; color:var(--text-secondary); line-height:1.6; margin:0 0 0.65rem 0;">
                סיווג צד החבטה (Forehand / Backhand), דגלי טכניקה, זוויות מפרקי הכתפיים והאגן והמלצות האימון של המאמן האוטונומי מבוססים על יחס גיאומטרי וספים אלגוריתמיים.
              </p>
            </div>
            <div style="font-size:0.74rem; color:var(--text-muted); background:var(--bg-subtle); padding:0.4rem 0.55rem; border-radius:6px;">
              בקרת שגיאה: באי-ודאות המערכת נמנעת מסיווג (unknown / Abstain).
            </div>
          </div>
        </div>
      </section>

      <!-- SECTION 03: READINESS MATRIX -->
      <section class="section-card" id="readiness" aria-labelledby="readiness-title">
        <div class="section-header">
          <span class="section-step-num">03 · סטטוס מערכת</span>
          <h2 id="readiness-title">מפת מוכנות, ראיות וחסמים הנדסיים</h2>
          <p>סקירת סטטוס הרכיבים הממומשים, הראיות האמפיריות שנאספו והתלויות להמשך הפיתוח.</p>
        </div>

        <div class="table-scroll" tabindex="0" role="region" aria-label="טבלת מוכנות רכיבי המערכת">
          <table class="styled-table">
            <thead>
              <tr>
                <th scope="col">רכיב בפייפליין</th>
                <th scope="col">סטטוס</th>
                <th scope="col">ראיה הנדסית מאומתת</th>
                <th scope="col">חסם או מגבלה פעילה</th>
              </tr>
            </thead>
            <tbody>
              <tr>
                <td><strong>Data split</strong></td>
                <td><span class="status-pill done">הושלם</span></td>
                <td>111 train / 38 valid / 38 test לפי sessions שלמים; session05 נשמר חיצוני</td>
                <td>אין חסם; מונע זליגת מידע טמפורלית</td>
              </tr>
              <tr>
                <td><strong>Ground truth</strong></td>
                <td><span class="status-pill done">הושלם (6/6)</span></td>
                <td>70 contacts, 67 wall impacts (לפי r3); 6 קובצי כיול Wall ROI נבדקו גיאומטרית (כולל session05)</td>
                <td>תיוג ידני ראשוני הושלם בכל 6 הסשנים; ביקורת שנייה פתוחה על הטיוטות</td>
              </tr>
              <tr>
                <td><strong>Detector</strong></td>
                <td><span class="status-pill done">אומן ונבדק</span></td>
                <td>RF-DETR Small: test mAP@50 97.7%, latency חציונית 8.9 ms</td>
                <td>כדור טניס מאתגר תחת Motion Blur (3 FNs ב-conf 63%)</td>
              </tr>
              <tr>
                <td><strong>External video check</strong></td>
                <td><span class="status-pill done">הושלם</span></td>
                <td>session05: 569/569 frames עובדו, overlay נבדק חזותית ונמצא תקין</td>
                <td>כיסוי זיהוי כדור 48.9%; נדרש מעקב טמפורלי</td>
              </tr>
              <tr>
                <td><strong>MediaPipe Pose</strong></td>
                <td><span class="status-pill done">__POSE_STATUS__</span></td>
                <td>__POSE_SUMMARY__</td>
                <td>הורץ ואומת בכל 6 הסשנים (88.3% עד 99.3% על שחקן); עם handedness תואם (01/02 right; 03/04/05/06 left) 100% דיוק סיווג בזוגות 01-05</td>
              </tr>
              <tr>
                <td><strong>Tracking & events</strong></td>
                <td><span class="status-pill done">__TRACKING_STATUS__</span></td>
                <td>__TRACKING_SUMMARY__</td>
                <td>הושלמה הרצת Final Test (05) עם NMS נעול ללא כוונון; צוואר הבקבוק ב-Recall הוא היעדרות כדור ב-RF-DETR</td>
              </tr>
              <tr>
                <td><strong>Web App &amp; Coaching</strong></td>
                <td><span class="status-pill done">מומש ומחובר</span></td>
                <td>ממשק FastAPI + SSE, אשף העלאה וכיול קיר 4 פינות, דשבורד וידאו מסונכרן (MP4) ותובנות אימון מבוססות ראיות מחוברים לפייפליין הקפוא (ADR-028)</td>
                <td>אמינות הפלט בממשק מותנית בבחירת handedness תואמת בהעלאה, בהצגת גבולות Estimated Speed ובכיסוי הכדור של RF-DETR</td>
              </tr>
            </tbody>
          </table>
        </div>
      </section>

      <!-- SECTION 04: DATA SPLIT & LEAKAGE PREVENTION -->
      <section class="section-card" id="data-split" aria-labelledby="data-split-title">
        <div class="section-header">
          <span class="section-step-num">04 · בסיס הנתונים</span>
          <h2 id="data-split-title">חלוקת נתונים למניעת Data Leakage טמפורלי</h2>
          <p>החלוקה נעשית ברמת session שלם כדי למנוע leakage בין פריימים סמוכים ולהבטיח הכללה אמיתית בסצנות וידאו.</p>
        </div>

        <div class="detail-card">
          <div class="viz-card">
            <h5>חלוקת 187 תמונות ב-Roboflow (גרסה v2)</h5>
            <div class="stack" role="img" aria-label="חלוקת דאטהסט: 111 אימון, 38 ולידציה, 38 מבחן פנימי">
              <div class="train" style="flex:111;"><b>111 Train</b></div>
              <div class="val" style="flex:38;"><b>38 Val</b></div>
              <div class="test" style="flex:38;"><b>38 Test</b></div>
            </div>
            <div class="legend">
              <span><i class="dot"></i>Train (Sessions 01, 02, 06) · 59.4%</span>
              <span><i class="dot sky"></i>Validation (Session 03) · 20.3%</span>
              <span><i class="dot indigo"></i>Internal Test (Session 04) · 20.3%</span>
            </div>
          </div>

          <!-- COMPACT MEDIA SPLIT FOR DATASET OVERVIEW -->
          <div class="compact-media-split">
            <div class="compact-media-box">
              <span class="compact-media-tag">Session 05 Raw</span>
              <img src="../../artifacts/session05_external_test_frames/session05_010.jpg" alt="פריים גלם מקורי מתוך סשן 05 להדגמת סביבת האימון" loading="lazy">
            </div>
            <div class="compact-media-desc">
              <h4>סביבת אימון טבעית ומונוקולרית</h4>
              <p>
                האימון מתועד ממצלמת סמארטפון יחידה ללא חיישנים על הגוף. התאורה היא תאורת פנים סטנדרטית, והשחקן חובט מול קיר אימון ייעודי.
              </p>
              <div class="timeline-metric" style="align-self:flex-start; margin-top:0.3rem;">
                <b>569 פריימים</b>
                <span>סשן 05 שימש לבדיקה חיצונית חד-פעמית (Final Test)</span>
              </div>
            </div>
          </div>

          <div class="insight-box">
            <strong>החלטה הנדסית : חלוקה לפי session שלם מונעת Overfitting מטעה.</strong> חלוקת פריימים אקראית הייתה גורמת לכך שפריימים סמוכים (הנבדלים במילי-שניות בודדות) יופיעו גם ב-train וגם ב-test, מה שהיה מייצר אשליית דיוק מנופחת.
          </div>

          <div class="before-after">
            <div>
              <span>המבנה הנוכחי</span>
              <p>Session 04 שימש כמבחן פנימי אמין, בעוד Session 05 נותר חתום עד נעילת ADR-027 ואז נפתח פעם אחת כ-Final Test עיוור ללא כוונון.</p>
            </div>
            <div>
              <span>גבולות הכללה שיש לזכור</span>
              <p>הדאטהסט מכיל 187 תמונות מתויגות; סצנת האימון אחידה יחסית, ולכן הכללה למגרשים פתוחים או זוויות צילום שונות תדרוש אימון נוסף.</p>
            </div>
          </div>
        </div>

        <details class="accordion">
          <summary>פרטים טכניים, גרסאות split ופרוטוקול עיבוד מקדים</summary>
          <div>
            <ul>
              <li><strong>v1:</strong> 111 train / 76 valid / 0 test (חלוקה ראשונית).</li>
              <li><strong>v2 (סופית):</strong> 111 train / 38 valid / 38 test (העברת Session 04 למבחן פנימי נקי).</li>
              <li><strong>Session 05:</strong> 569 פריימים, נחתם מחוץ לאימון והורץ פעם אחת בלבד כ-Final Test חיצוני ללא כוונון.</li>
              <li><strong>Preprocessing:</strong> Auto-Orient בלבד, ללא Augmentation סטטי מלאכותי העלול לעוות קנה מידה גיאומטרי.</li>
            </ul>
          </div>
        </details>
      </section>

      <!-- SECTION 05: STAGE LOG & TIMELINE -->
      <section class="section-card" id="stage-log" aria-labelledby="stage-log-title">
        <div class="section-header">
          <span class="section-step-num">05 · התפתחות המחקר</span>
          <h2 id="stage-log-title">יומן שלבים, החלטות ארכיטקטורה וראיות אמפיריות</h2>
          <p>תיעוד כרונולוגי של 20 שלבי המחקר והחיבור לאפליקציה: לכל שלב מוצגות ההחלטה, הראיות המאומתות והגבול המדעי.</p>
        </div>

        <div class="timeline">
          <ol class="timeline-list">

            <!-- STAGES 01-02 -->
            <li class="timeline-item">
              <div class="timeline-dot completed">1</div>
              <article class="timeline-card">
                <div class="timeline-card-header">
                  <h4>01-02 · Charter, הגדרת פרוטוקול וחוזה נתונים</h4>
                  <span class="timeline-status completed">הושלם</span>
                </div>
                <p class="timeline-insight">
                  <strong>היסודות ננעלו.</strong> נוסחו Project Charter וחוזה נתונים קשיח; כל ששת הסרטונים עברו אימות גיבוב (hash check) להבטחת אמינות המקור.
                </p>
                <details class="timeline-details">
                  <summary>פרטים טכניים</summary>
                  <div>
                    <ul>
                      <li>הוגדרו שמות קבצים, מספרי sessions, פורמט MP4 וקצב 30/60 FPS.</li>
                      <li>חלוקה: Train (01, 02, 06), Val (03), Internal Test (04), Final Test (05).</li>
                    </ul>
                  </div>
                </details>
              </article>
            </li>

            <!-- STAGE 03 (COMPACT GALLERY) -->
            <li class="timeline-item">
              <div class="timeline-dot completed">2</div>
              <article class="timeline-card">
                <div class="timeline-card-header">
                  <h4>03 · פרוטוקול Ground Truth ותיוג ידני מאומת</h4>
                  <span class="timeline-status completed">הושלם מעבר ראשון (6/6)</span>
                </div>
                <p class="timeline-insight">
                  <strong>כל 6 הסשנים (6/6) עברו תיוג ראשון ואימות חוזה.</strong> תועדו 70 אירועי מגע (contact) ו-67 פגיעות קיר מאומתות (wall impact, לאחר הכרעת r3 ב-613), לצד 6 קובצי כיול גיאומטרי של אזור הקיר.
                </p>
                
                <!-- CLEAR 2-UP GROUND TRUTH VERIFICATION GALLERY -->
                <div class="evidence-grid-compact">
                  <div class="evidence-card-compact">
                    <div class="img-wrap">
                      <img src="../../artifacts/runs/annotation-review/session01/gt_impact_comparison_clean.jpg" alt="השוואת פריים 373 מול 374 אירוע פגיעה בקיר מאומת" loading="lazy">
                    </div>
                    <div class="meta-wrap">
                      <span class="meta-title">אירוע פגיעה בקיר (Wall Impact Ground Truth) <code style="font-size:0.7em;">Frames #373-#374</code></span>
                      <span class="meta-sub">Session 01: מעוף לעבר הקיר (373) מול רגע הפגיעה (374) במישור הקיר המכויל (u=0.65, v=0.29).</span>
                    </div>
                  </div>

                  <div class="evidence-card-compact">
                    <div class="img-wrap">
                      <img src="../../artifacts/runs/annotation-review/session02/gt_contact_comparison_clean.jpg" alt="השוואת פריים 420 מול 421 מגע מחבט כדור מאומת" loading="lazy">
                    </div>
                    <div class="meta-wrap">
                      <span class="meta-title">מגע מחבט-כדור (Contact Ground Truth) <code style="font-size:0.7em;">Frames #420-#421</code></span>
                      <span class="meta-sub">Session 02: התקרבות הכדור למחבט (420) מול רגע פגיעת הגידים (421) לחותמת זמן מוחלטת.</span>
                    </div>
                  </div>
                </div>

                <div class="timeline-decision">
                  <strong>החלטה:</strong> לשמור הפרדה מוחלטת בין תיוג ידני עיוור לבין תחזיות המודלים, כדי למנוע הטיה בתהליך האימות.
                </div>
              </article>
            </li>

            <!-- STAGE 04 -->
            <li class="timeline-item">
              <div class="timeline-dot completed">3</div>
              <article class="timeline-card">
                <div class="timeline-card-header">
                  <h4>04 · בניית Dataset רב-מחלקתי ב-Roboflow</h4>
                  <span class="timeline-status completed">הושלם</span>
                </div>
                <p class="timeline-insight">
                  <strong>דאטהסט של 187 תמונות מוכן לאימון.</strong> תיוג מוקפד של 3 מחלקות הליבה: player, tennis_ball, tennis_racket עם דוגמאות חיוביות ושליליות.
                </p>
              </article>
            </li>

            <!-- STAGE 05 -->
            <li class="timeline-item">
              <div class="timeline-dot completed">4</div>
              <article class="timeline-card">
                <div class="timeline-card-header">
                  <h4>05 · תיקון חלוקת Test ו-Versioning (גרסה v2)</h4>
                  <span class="timeline-status completed">הושלם</span>
                </div>
                <p class="timeline-insight">
                  <strong>מניעת Data Leakage הושלמה.</strong> יצירת גרסה v2 ב-Roboflow עם הקצאה מדויקת של 38 תמונות מ-Session 04 כמבחן פנימי, ונעילת Session 05 כמבחן חיצוני סופי.
                </p>
              </article>
            </li>

            <!-- STAGE 06 -->
            <li class="timeline-item">
              <div class="timeline-dot completed">5</div>
              <article class="timeline-card">
                <div class="timeline-card-header">
                  <h4>06 · אימון מודל RF-DETR Small</h4>
                  <span class="timeline-status completed">הושלם</span>
                </div>
                <p class="timeline-insight">
                  <strong>אימון מודל Transformer מהיר ומדויק.</strong> אימון במשך 27 אפוקים עם פונקציית הפסד מאוזנת ו-Early Stopping (Patience=15).
                </p>
                <div class="timeline-metrics">
                  <div class="timeline-metric">
                    <b>97.7%</b>
                    <span>Test mAP@50</span>
                  </div>
                  <div class="timeline-metric">
                    <b>8.9 ms</b>
                    <span>Latency חציוני</span>
                  </div>
                  <div class="timeline-metric">
                    <b>27</b>
                    <span>Epochs</span>
                  </div>
                  <div class="timeline-metric">
                    <b>512×512</b>
                    <span>Input Resolution</span>
                  </div>
                </div>
                <div class="timeline-decision">
                  <strong>החלטה:</strong> RF-DETR Small נבחר כמנוע זיהוי ראשי הודות ליכולת מידול טובה יותר של אובייקטים
                  קטנים (כדור טניס) ביחס ל-YOLO, לצד מהירות הסקה בזמן אמת.
                  המודל סיפק דרך מהירה ויעילה לאימון מותאם אישית (Custom Training) לשלוש מחלקות הזיהוי, לצד Cloud API
                  פשוט לתקשורת ו- Latency נמוך יחסית. גרסת Small נבחרה במכוון כדי לקצר את זמני האימון ולאפשר מחזורי
                  ניסוי ושיפור מהירים (Fast Iterations).
                </div>

              </article>
            </li>

            <!-- STAGE 07 (OVERHAULED BENCHMARK DASHBOARD) -->
            <li class="timeline-item">
              <div class="timeline-dot completed">6</div>
              <article class="timeline-card">
                <div class="timeline-card-header">
                  <h4>07 · הערכת Validation מול Test פנימי</h4>
                  <span class="timeline-status completed">הושלם</span>
                </div>
                <p class="timeline-insight">
                  <strong>יציבות גבוהה בין ולידציה למבחן, לצד איתור מדויק של צוואר הבקבוק.</strong> הדיוק הכללי נשמר כמעט ללא ירידה; מחלקת הכדור השיגה 93% AP50 עם 3 false negatives עקב Motion Blur.
                </p>

                <!-- HIGH-END BENCHMARK DASHBOARD -->
                <div class="benchmark-dashboard">
                  <div class="metric-delta-grid">
                    <div class="metric-delta-card">
                      <span class="title">mAP@50 Overall</span>
                      <div class="values">
                        <span class="val-num">97.7%</span>
                        <span class="delta-tag delta-neutral">Δ -1.3%</span>
                      </div>
                      <div class="dual-progress-bar"><div class="dual-progress-fill" style="width: 97.7%;"></div></div>
                      <span style="font-size:0.7rem; color:var(--text-muted); margin-top:0.25rem;">ולידציה: 99.0% ← מבחן פנימי: 97.7%</span>
                    </div>

                    <div class="metric-delta-card">
                      <span class="title">Precision</span>
                      <div class="values">
                        <span class="val-num">100.0%</span>
                        <span class="delta-tag delta-positive">Δ +1.0%</span>
                      </div>
                      <div class="dual-progress-bar"><div class="dual-progress-fill" style="width: 100%;"></div></div>
                      <span style="font-size:0.7rem; color:var(--text-muted); margin-top:0.25rem;">אפס זיהויי שווא (0 False Positives)</span>
                    </div>

                    <div class="metric-delta-card">
                      <span class="title">Recall</span>
                      <div class="values">
                        <span class="val-num">94.9%</span>
                        <span class="delta-tag delta-warning">Δ -1.8%</span>
                      </div>
                      <div class="dual-progress-bar"><div class="dual-progress-fill" style="width: 94.9%; background:var(--sky-blue);"></div></div>
                      <span style="font-size:0.7rem; color:var(--text-muted); margin-top:0.25rem;">3 כדורים חסרים עקב טשטוש תנועה</span>
                    </div>

                    <div class="metric-delta-card">
                      <span class="title">F1 Score</span>
                      <div class="values">
                        <span class="val-num">97.3%</span>
                        <span class="delta-tag delta-neutral">Δ -0.5%</span>
                      </div>
                      <div class="dual-progress-bar"><div class="dual-progress-fill" style="width: 97.3%;"></div></div>
                      <span style="font-size:0.7rem; color:var(--text-muted); margin-top:0.25rem;">איזון דיוק-כיסוי מצוין במבחן</span>
                    </div>
                  </div>

                  <!-- PER CLASS BREAKDOWN -->
                  <h5 style="font-size:0.86rem; font-weight:700; color:var(--text-primary); margin-bottom:0.75rem;">פילוח מדד mAP50 לפי מחלקה ב-Test הפנימי:</h5>
                  <div class="class-ap-grid">
                    <div class="class-ap-card">
                      <div class="class-header-row">
                        <span class="class-name">player</span>
                        <span class="class-score">100.0%</span>
                      </div>
                      <div class="dual-progress-bar"><div class="dual-progress-fill" style="width: 100%;"></div></div>
                      <p>זיהוי מושלם ועקבי של גוף השחקן בכל תנוחות המגרש.</p>
                    </div>

                    <div class="class-ap-card">
                      <div class="class-header-row">
                        <span class="class-name">tennis_racket</span>
                        <span class="class-score">100.0%</span>
                      </div>
                      <div class="dual-progress-bar"><div class="dual-progress-fill" style="width: 100%;"></div></div>
                      <p>אפס טעויות בזיהוי המחבט ביד השחקן ובעת הנפה.</p>
                    </div>

                    <div class="class-ap-card bottleneck">
                      <div class="class-header-row">
                        <span class="class-name">tennis_ball</span>
                        <span class="class-score warn">93.0%</span>
                      </div>
                      <div class="dual-progress-bar"><div class="dual-progress-fill" style="width: 93%; background:var(--amber-warn);"></div></div>
                      <p>צוואר הבקבוק המרכזי: 3 FNs ברף confidence של 63%. מעקב עשוי לסייע בחסרים; בבדיקות המיקום הנוכחיות לא הוכח יתרון על הזיהוי הישיר.</p>
                    </div>
                  </div>
                </div>
              </article>
            </li>

            <!-- STAGE 08 -->
            <li class="timeline-item">
              <div class="timeline-dot completed">7</div>
              <article class="timeline-card">
                <div class="timeline-card-header">
                  <h4>08 · בדיקה חיצונית על סרטון שלם (Session 05)</h4>
                  <span class="timeline-status completed">הושלם</span>
                </div>
                <p class="timeline-insight">
                  <strong>בדיקת מודל קפוא על 569 פריימים רצופים.</strong> כל הפריימים עובדו ב-12:48 דקות; 48.9% מהפריימים כללו זיהוי כדור ברמת ביטחון חציונית 0.857.
                  <a href="#ball-detection-coverage">צפייה בפריסת כיסוי הכדור לפי סשן (לפני שלב 10)</a>
                </p>

                <!-- COMPACT 2-UP GALLERY -->
                <div class="evidence-grid-compact">
                  <div class="evidence-card-compact">
                    <div class="img-wrap">
                      <img src="../../artifacts/roboflow/session05_external_test/conf50/session05_prep_frame26.jpg" alt="זיהוי משולש של שחקן מחבט וכדור בסשן 05 פריים 26" loading="lazy">
                    </div>
                    <div class="meta-wrap">
                      <span class="meta-title">הכנה לחבטה ומגע <code style="font-size:0.7em;">Frame #26 · t=0.9s</code></span>
                      <span class="meta-sub">זיהוי משולש בסרטון לא מאומן: player (0.99), tennis_racket (0.92) ו-tennis_ball (0.90) רגע לפני מגע.</span>
                    </div>
                  </div>

                  <div class="evidence-card-compact">
                    <div class="img-wrap">
                      <img src="../../artifacts/roboflow/session05_external_test/conf50/session05_flight_frame45.jpg" alt="מעקב אחר כדור במעוף חופשי בסשן 05 פריים 45" loading="lazy">
                    </div>
                    <div class="meta-wrap">
                      <span class="meta-title">מעוף כדור חופשי אל הקיר <code style="font-size:0.7em;">Frame #45 · t=1.5s</code></span>
                      <span class="meta-sub">מעקב אחר הכדור (0.83) במעוף חופשי גבוה בדרך לקיר, לצד זיהוי יציב של שחקן (0.98) ומחבט (0.93).</span>
                    </div>
                  </div>
                </div>

                <div class="timeline-metrics">
                  <div class="timeline-metric">
                    <b>569 / 569</b>
                    <span>פריימים שעובדו</span>
                  </div>
                  <div class="timeline-metric">
                    <b>48.9%</b>
                    <span>כיסוי כדור (Coverage)</span>
                  </div>
                  <div class="timeline-metric">
                    <b>0.857</b>
                    <span>Confidence חציוני</span>
                  </div>
                </div>
                <div class="timeline-decision">
                  <strong>הערה מדעית :</strong> 48.9% הוא שיעור כיסוי זיהוי (Coverage) מתוך סך פריימי הסרטון, ולא מדד Recall. כיוון שאין לסרטון 05 תיוג BBox מלא לכל פריים, אין לטעון ל-Recall חיצוני ללא כיסוי תיוג תואם.
                </div>
              </article>
            </li>

            <!-- STAGE 09 (REDESIGNED MEDIAPIPE POSE INSPECTOR) -->
            <li class="timeline-item">
              <div class="timeline-dot completed">8</div>
              <article class="timeline-card">
                <div class="timeline-card-header">
                  <h4>09 · מנח גוף ושילוב שלד - MediaPipe Pose</h4>
                  <span class="timeline-status completed">__POSE_STATUS__</span>
                </div>
                <p class="timeline-insight">
                  __POSE_SUMMARY__
                  <a href="stages/09-mediapipe-pose/manifest.json">Manifest וראיות שלב 09</a>
                </p>

                <!-- POSE INSPECTOR COMPACT DASHBOARD -->
                <div class="pose-inspector-card">
                  <div class="pose-telemetry-grid">
                    <div class="pose-preview-box">
                      <span class="pose-live-badge">Session 01 · 33 Keypoints</span>
                      <img src="../../artifacts/runs/pose/session01/smoke-stage9/evidence/frame0.png" alt="חילוץ מנח גוף שלם MediaPipe Pose" loading="lazy">
                    </div>

                    <div>
                      <h5 style="font-size:0.86rem; font-weight:700; color:var(--text-primary); margin-bottom:0.75rem;">זמינות מדדי תנועה (Joint Angle Availability):</h5>
                      <div class="pose-angles-list">
                        <div class="pose-angle-row">
                          <span class="pose-angle-label">קו כתפיים (Shoulder)</span>
                          <div class="pose-angle-bar-track"><div class="pose-angle-bar-fill" style="width: 61.36%;"></div></div>
                          <span class="pose-angle-val">61.4%</span>
                        </div>

                        <div class="pose-angle-row">
                          <span class="pose-angle-label">קו אגן (Hip Line)</span>
                          <div class="pose-angle-bar-track"><div class="pose-angle-bar-fill" style="width: 61.36%;"></div></div>
                          <span class="pose-angle-val">61.4%</span>
                        </div>

                        <div class="pose-angle-row">
                          <span class="pose-angle-label">ברך ימין (Right Knee)</span>
                          <div class="pose-angle-bar-track"><div class="pose-angle-bar-fill dim" style="width: 51.36%;"></div></div>
                          <span class="pose-angle-val">51.4%</span>
                        </div>

                        <div class="pose-angle-row">
                          <span class="pose-angle-label">ברך שמאל (Left Knee)</span>
                          <div class="pose-angle-bar-track"><div class="pose-angle-bar-fill dim" style="width: 38.03%;"></div></div>
                          <span class="pose-angle-val">38.0%</span>
                        </div>

                        <div class="pose-angle-row">
                          <span class="pose-angle-label">מרפק ימין (Right Elbow)</span>
                          <div class="pose-angle-bar-track"><div class="pose-angle-bar-fill dim" style="width: 24.55%;"></div></div>
                          <span class="pose-angle-val">24.6%</span>
                        </div>

                        <div class="pose-angle-row">
                          <span class="pose-angle-label">מרפק שמאל (Left Elbow)</span>
                          <div class="pose-angle-bar-track"><div class="pose-angle-bar-fill dim" style="width: 30.30%;"></div></div>
                          <span class="pose-angle-val">30.3%</span>
                        </div>
                      </div>
                    </div>
                  </div>
                </div>

                <div class="timeline-decision">
                  <strong>מדיניות ספים:</strong> מדד התלוי בנקודה מוסתרת או בעלת ביטחון <code>visibility &lt; 0.65</code> נשמר כ-<code>null</code> במקום להזות מיקום. נתוני ה-Pose ישמשו כאות מסייע בלבד לסיווג Forehand/Backhand ולא יחסמו את הפייפליין.
                </div>
              </article>
            </li>

            <!-- BALL DETECTION COVERAGE · INPUT TO STAGE 10 -->
            <li class="timeline-item">
              <div class="timeline-dot completed">9</div>
              __BALL_DETECTION_COVERAGE__
            </li>

            <!-- STAGE 10 -->
            <li class="timeline-item">
              <div class="timeline-dot completed">10</div>
              <article class="timeline-card" id="tracking-stage-10">
                <div class="timeline-card-header">
                  <h4>10 · מעקב כדור · Kalman Ball Tracker ו־Ball Recovery</h4>
                  <span class="timeline-status completed">הושלם (Raw עדיף)</span>
                </div>
                <p class="timeline-insight">
                  <strong>בדקנו האם קלמן משפר את מיקום הכדור.</strong> המימוש כולל Recovery אופציונלי; הטבלאות מפרידות בין תוצאות המיקום לבין בדיקות הקוד.
                </p>

                <div class="tracking-recovery-grid">
                <div class="compact-media-split" id="tracking-recovery-comparison">
                  <div class="compact-media-box">
                    <img src="stages/10-kalman-baseline/recovery-comparison-590.jpg" alt="השוואת אותו פריים בהגדלה: מימין חיזוי קלמן המקורי מתחת לכדור, ומשמאל מיקום המעקב לאחר התאוששות ליד הכדור הנראה" loading="lazy">
                  </div>
                  <div class="compact-media-desc">
                    <h4>אותה תמונה, שתי תוצאות מעקב</h4>
                    <p>
                      הכדור נראה ליד המחבט. מימין (1), קלמן המקורי מסמן מיקום נמוך מדי. משמאל (2), מנגנון ההתאוששות  מחזיר את המעקב אל זיהוי הכדור, לאחר שני זיהויים עוקבים. שתי התמונות הן הגדלה זהה של פריים 590; זו דוגמה נקודתית ולא הוכחה לשיפור בכל הסרטון.
                    </p>
                    <div class="timeline-metrics" style="margin-top:0.3rem;">
                      <div class="timeline-metric" style="min-width:90px;">
                        <b>180 px</b>
                        <span>רדיוס שיוך כדור (Gate)</span>
                        <span>מרחק מרבי מהמיקום החזוי</span>
                      </div>
                      <div class="timeline-metric" style="min-width:90px;">
                        <b>8 frames</b>
                        <span>Coasting</span>
                        <span>משך המשך החיזוי</span>
                      </div>
                    </div>
                  </div>
                </div>
              

<!-- CARD 1: HOW BALL RECOVERY WORKS -->
           <article class="detail-card" id="tracking-recovery-explainer"
               style="border:none; padding: 0; margin-bottom: 0;">

              

              <section class="kalman-recovery-summary" aria-labelledby="kalman-recovery-title">
                <p><strong>Ball Recovery אינו מסנן נוסף.</strong> זהו מנגנון אתחול מחדש שמופעל מעל אותו Kalman כאשר המסלול הישן כבר אינו מצליח להשתייך לזיהויי הכדור.</p>

                <div class="kalman-recovery-compare">
                  <article class="tracker-mode">
                    <span class="tracker-mode-label" dir="ltr">Recovery OFF</span>
                    <h4>Kalman Ball Tracker רגיל</h4>
                    <ol>
                      <li><strong>Predict:</strong> חוזה את המיקום הבא לפי המיקום והמהירות שנשמרו במסנן.</li>
                      <li><strong>Gate:</strong> מחפש זיהוי כדור במרחק של עד 180 פיקסלים מן התחזית.</li>
                      <li><strong>Correct:</strong> אם נמצא זיהוי מתאים, מתקן בעזרתו את המיקום והמהירות.</li>
                      <li><strong>Coasting:</strong> כשאין התאמה, ממשיך בתחזית בלבד עד 8 פריימים.</li>
                    </ol>
                    <p class="tracker-mode-outcome"><strong>נקודת הכשל:</strong> זיהוי שחוזר רחוק מן התחזית נדחה. המסלול עלול להמשיך לסטות עד האיפוס, ורק לאחר האיפוס יתחיל מסלול חדש.</p>
                  </article>

                  <article class="tracker-mode tracker-mode--recovery">
                    <span class="tracker-mode-label" dir="ltr">Recovery ON</span>
                    <h4>Kalman + Ball Recovery</h4>
                    <ol>
                      <li>מריץ בדיוק את אותם שלבי Predict, Gate ו־Correct.</li>
                      <li>כאשר זיהוי נדחה, שומר אותו כמועמד התאוששות במקום לסמוך עליו מיד.</li>
                      <li>דורש זיהוי חזק ועקבי גם בפריים הבא, במרחק של עד 180 פיקסלים מן המועמד הראשון.</li>
                      <li>לאחר שני זיהויים עוקבים מאתחל Kalman חדש ומחשב מהם גם מהירות התחלתית.</li>
                    </ol>
                    <p class="tracker-mode-outcome"><strong>מה נשמר:</strong> נפתח <code>segment_id</code> חדש. הפריימים החסרים אינם הופכים לתצפיות, ואין טענה שהמסלול החדש רציף עם הישן.</p>
                  </article>
                </div>

                <p class="kalman-recovery-key"><strong>ההבדל המרכזי:</strong> Kalman רגיל מנסה להמשיך את אותו מסלול; Recovery מכיר בכך שהשיוך אבד ומאפשר להתחיל מסלול חדש מוקדם יותר, רק לאחר שתי תצפיות עקביות.</p>
              </section>

              <!-- KALMAN TRAJECTORY RECOVERY ILLUSTRATION -->
              <div class="kalman-trajectory-viz" style="background:#0b1329; border-radius:12px; padding:14px 18px; margin:0.85rem 0 1rem 0; border:1px solid #1e293b; box-shadow:0 4px 15px rgba(0,0,0,0.25);">
                <svg viewBox="0 0 520 195" style="width:100%; height:auto; display:block; overflow:visible;" xmlns="http://www.w3.org/2000/svg">
                  <!-- DEFINITIONS & MOTION PATH -->
                  <defs>
                    <path id="ballTrajectoryCurve" d="M 40,158 Q 260,-15 475,152" />
                    <filter id="ballGlow" x="-50%" y="-50%" width="200%" height="200%">
                      <feDropShadow dx="0" dy="0" stdDeviation="3.5" flood-color="#a3e635" flood-opacity="0.9"/>
                    </filter>
                    <filter id="kalmanGlow" x="-50%" y="-50%" width="200%" height="200%">
                      <feDropShadow dx="0" dy="0" stdDeviation="3" flood-color="#fbbf24" flood-opacity="0.8"/>
                    </filter>
                  </defs>

                  <!-- SECTION LABELS (MATCHING EXACT IMAGE) -->
                  <text x="125" y="32" fill="#a3e635" font-size="14" font-weight="700" font-family="'Heebo', -apple-system, BlinkMacSystemFont, sans-serif" text-anchor="middle" letter-spacing="0.02em">Tracking</text>
                  <text x="260" y="20" fill="#fbbf24" font-size="14" font-weight="700" font-family="'Heebo', -apple-system, BlinkMacSystemFont, sans-serif" text-anchor="middle" letter-spacing="0.02em">Kalman Prediction</text>
                  <text x="400" y="172" fill="#a3e635" font-size="14" font-weight="700" font-family="'Heebo', -apple-system, BlinkMacSystemFont, sans-serif" text-anchor="middle" letter-spacing="0.02em">Recovery</text>

                  <!-- THEORETICAL FAINT PARABOLA GUIDE -->
                  <path d="M 40,158 Q 260,-15 475,152" fill="none" stroke="#334155" stroke-width="2" stroke-dasharray="4,4" opacity="0.6" />

                  <!-- 1. TRACKING ARC (SOLID GREEN) -->
                  <path d="M 40,158 C 95,110 155,73 215,53" fill="none" stroke="#a3e635" stroke-width="4.5" stroke-linecap="round" />

                  <!-- 2. KALMAN PREDICTION ARC (DASHED AMBER) -->
                  <path d="M 215,53 C 240,47 290,47 365,73" fill="none" stroke="#fbbf24" stroke-width="3.5" stroke-dasharray="6,4" stroke-linecap="round" />

                  <!-- 3. RECOVERY ARC (SOLID GREEN) -->
                  <path d="M 365,73 C 420,106 450,132 475,152" fill="none" stroke="#a3e635" stroke-width="4.5" stroke-linecap="round" />

                  <!-- STATIC DISCRETE SAMPLE POINTS -->
                  <!-- Tracking points (Solid Lime Circles) -->
                  <circle cx="40" cy="158" r="6.5" fill="#bef264" stroke="#4d7c0f" stroke-width="1.5" />
                  <circle cx="95" cy="110" r="6.5" fill="#bef264" stroke="#4d7c0f" stroke-width="1.5" />
                  <circle cx="155" cy="73" r="6.5" fill="#bef264" stroke="#4d7c0f" stroke-width="1.5" />
                  <circle cx="215" cy="53" r="6.5" fill="#bef264" stroke="#4d7c0f" stroke-width="1.5" />

                  <!-- Kalman Prediction Points (Dashed Hollow Amber Rings) -->
                  <circle cx="265" cy="48" r="7.5" fill="none" stroke="#fbbf24" stroke-width="2.5" stroke-dasharray="3,2" filter="url(#kalmanGlow)" />
                  <circle cx="315" cy="55" r="7.5" fill="none" stroke="#fbbf24" stroke-width="2.5" stroke-dasharray="3,2" filter="url(#kalmanGlow)" />

                  <!-- Recovery Points (Solid Lime Circles) -->
                  <circle cx="365" cy="73" r="6.5" fill="#bef264" stroke="#4d7c0f" stroke-width="1.5" />
                  <circle cx="420" cy="106" r="6.5" fill="#bef264" stroke="#4d7c0f" stroke-width="1.5" />
                  <circle cx="475" cy="152" r="6.5" fill="#bef264" stroke="#4d7c0f" stroke-width="1.5" />

                  <!-- ANIMATED TRAVELING TENNIS BALL -->
                  <g>
                    <circle r="7.5" fill="#bef264" stroke="#ffffff" stroke-width="2" filter="url(#ballGlow)">
                      <animate attributeName="fill" values="#bef264;#bef264;#fbbf24;#fbbf24;#bef264;#bef264" keyTimes="0;0.38;0.45;0.65;0.72;1" dur="3.2s" repeatCount="indefinite" />
                      <animate attributeName="stroke" values="#ffffff;#ffffff;#fef08a;#fef08a;#ffffff;#ffffff" keyTimes="0;0.38;0.45;0.65;0.72;1" dur="3.2s" repeatCount="indefinite" />
                    </circle>
                    <animateMotion dur="3.2s" repeatCount="indefinite">
                      <mpath href="#ballTrajectoryCurve" />
                    </animateMotion>
                  </g>
                </svg>
              </div>
            </article>
          </div>
          __TRACKING_TEST_REVIEW__
        </article>
      </li>

            <!-- STAGES 11-14: CONTACT BASELINE, WALL EXPERIMENTS & FLOOR ADJUDICATION -->
            <li class="timeline-item">
              <div class="timeline-dot completed">11</div>
              <article class="timeline-card">
                <div class="timeline-card-header">
                  <h4>11-14 · מגעי מחבט, ניסויי קיר קודמים והכרעת הרצפה (Frame 613)</h4>
                  <span class="timeline-status completed">הושלם ותועד (r3)</span>
                </div>
                <p class="timeline-insight">
                  <strong>מאיתור מגעי מחבט ועד הכרעה אנושית של קיר מול רצפה:</strong> שלבים 11-14 בחנו את גלאי המגעים הראשוני ואת כללי השינוי האנכי והזוויתי ליד הקיר על <code>Train</code>, שהובילו להכרעה האנושית על פריים 613 ולנוסחת <code>Wall Impulse</code> בשלב 15.
                </p>
                <div class="timeline-metrics">
                  <div class="timeline-metric">
                    <b dir="ltr">3 / 5 · 5 / 8 · 11 / 24</b>
                    <span>שלב 11: מגעי מחבט ב-Raw על Train (01, 02, 06)</span>
                  </div>
                  <div class="timeline-metric">
                    <b dir="ltr">0 / 4</b>
                    <span>שלבים 12-13: כללי Vertical ו-Cosine נדחו על 01</span>
                  </div>
                  <div class="timeline-metric">
                    <b dir="ltr">Frame 613 -> r3</b>
                    <span>שלב 14: סיווג 613 כרצפה ושמירת גרסת תיוג r3</span>
                  </div>
                </div>
                <div class="timeline-decision">
                  <strong>תובנות והחלטות (שלבים 11-14 · ADR-020 / r3):</strong>
                  <ul style="margin:0.45rem 0 0; padding-right:1.25rem; display:flex; flex-direction:column; gap:0.35rem;">
                    <li><strong>שלב 11 (מגעי מחבט ראשוניים):</strong> הוקפאו ספי קרבה <code>120 px</code>, קיבוץ <code>25</code> פריימים ושכנים ב-<code>±4</code> פריימים (תצפיות בלבד). על Train: <code>3/5</code> ב-01 (75% Precision בקלמן), <code>5/8</code> ב-02, ו-<code>11/24</code> ב-06 (91.7% Precision ב-Raw).</li>
                    <li><strong>שלבים 12-13 (ניסויי Wall Turn ו-Cosine):</strong> נבדקו שתי היפותזות קודמות (היפוך אנכי וקוסינוס 0.55) ונמצא שהן אינן תופסות פגיעות קיר אמיתיות בצילום הפורטרט (התאמה יחידה הייתה לפריים 613).</li>
                    <li><strong>שלב 14 (Human Adjudication · r3):</strong> לאחר צפייה ברצף המקור סביב פריים 613, מיכל הכריעה שמדובר בפגיעת <strong>רצפה</strong> ולא קיר. נוצרה גרסת תיוג <code>session01.annotations.r3.json</code> (4 פגיעות קיר ודאיות, <code>0/4</code> בכללי העבר), שסללה את הדרך לגילוי בלימת הכבידה והפרדת הרצפה בשלב 15.</li>
                  </ul>
                </div>
              </article>
            </li>

            <!-- STAGES 15-18: WALL IMPULSE, PAIRING, VALIDATION, NMS & POSE+HANDEDNESS -->
            <li class="timeline-item">
              <div class="timeline-dot completed">12</div>
              <article class="timeline-card">
                <div class="timeline-card-header">
                  <h4>15-18 · זיהוי קיר, זיווג אוטומטי, Validation וחקירת Recall + Pose</h4>
                  <span class="timeline-status completed">אומת ב-Validation · NMS ננעל (ADR-027)</span>
                </div>
                <p class="timeline-insight">
                  <strong>מאבן דרך תצפיתית לפייפליין שלם:</strong> מומש כלל בלימת הכבידה בקיר (<code>Wall Impulse</code>), נבנתה שכבת האנליטיקה (<code>analytics/pairing.py</code>), הורץ אימות קפוא חד-פעמי על <code>Validation</code> (03, 04), ונחקר צוואר הבקבוק של ה-Recall יחד עם הפעלת <code>MediaPipe Pose</code>, הזנת יד חזקה (<code>handedness</code>) וציון האמינות המלא <code>45/35/20</code> בכל 5 הסשנים.
                </p>
                <div class="timeline-metrics">
                  <div class="timeline-metric">
                    <b dir="ltr">100% / 100%</b>
                    <span>Precision בקיר: Train (22/22) ו-Validation (15/15), 0 FP</span>
                  </div>
                  <div class="timeline-metric">
                    <b dir="ltr">87.5% / 100%</b>
                    <span>Precision זיווג ב-Validation: 7/8 ב־±3 פריימים, 8/8 ב־±5 פריימים</span>
                  </div>
                  <div class="timeline-metric">
                    <b dir="ltr">88.3% - 99.3%</b>
                    <span>כיסוי Pose על שחקן ב-5 הסשנים (01, 02, 06, 03, 04)</span>
                  </div>
                </div>
                <div class="timeline-decision">
                  <strong>תובנות והחלטות (שלבים 15-18 · ADR-023 עד ADR-026):</strong>
                  <ul style="margin:0.45rem 0 0; padding-right:1.25rem; display:flex; flex-direction:column; gap:0.35rem;">
                    <li><strong>שלב 15 (Wall Impulse):</strong> כלל בלימת הכבידה (<code>dvy &lt;= -4.0 px/fr</code>) והפרדת הרצפה (<code>v &lt;= 0.85</code>) השיגו <strong>0 FP</strong> ב-Train (22/34 TP) וב-Validation (15/24 TP). שתי ההחמצות ב-04 (127, 166) נדחו בשפת הרצפה (<code>v &gt;= 1.00</code>), וב-03 כל 7 ההחמצות נבעו מחוסר זיהוי כדור ב-RF-DETR.</li>
                    <li><strong>שלב 16 (Event Pairing):</strong> מומשו זיווג אוטומטי בחלון 0.20-1.50 שניות, אומדן מהירות, סיווג צד חבטה וציון איכות <code>45/35/20</code> ב-<code>analytics/pairing.py</code>. ב-Train התקבל Precision 93.3% (14/15 TP) ושגיאת מהירות 0.00 קמ״ש ב-9 זוגות מדויקים.</li>
                    <li><strong>שלב 17 (Validation קפוא):</strong> הרצה חד-פעמית על 03 ו-04 ללא שינוי ספים הוכיחה הכללה שמרנית ב-<code>Raw</code> (קיר 100% Precision; זיווג 87.5% ב-±3 ו-100% ב-±5), ועליונות עקבית על <code>Kalman</code> ו-<code>Recovery</code> שאיבדו מגעי מחבט מהירים.</li>
                    <li><strong>שלב 18 (Contact NMS, Pose ויד חזקה):</strong> 7 מ-13 החמצות המגע ב-Validation נבלעו ע"י שרשור טרנזיטיבי של 25 פריימים. הפתרון: חלופת <code>contact-nms-v1</code> המממשת <strong>NMS (Non-Maximum Suppression · דיכוי לא-מקסימום)</strong> שבוחרת קודם את המועמד בעל ציון הקרבה הגבוה ביותר ומוחקת רק שכנים ישירים בטווח ±25 פריימים ממנו בלי לשרשר הלאה. ה-NMS שיפר F1 ב-Train (63.6%) וב-04 (זיווג 75.0%) וננעל ב-ADR-027 כברירת המחדל במקום <code>legacy</code>.</li>
                    <li><strong>Pose + Handedness + Quality Score:</strong> הוכח כי 01/02 הן ביד ימין ו-03/04/06 ביד שמאל; הפעלת <code>pairing-nms-v1</code> עם <code>--pose</code>, <code>--handedness</code> תואם ו-<code>pose_quality</code> פתרה 100% מהיפוך הסיווג ב-03 וב-04 (<code>quality_score</code> 0.58-0.92).</li>
                  </ul>
                </div>
              </article>
            </li>

            <!-- STAGE 19: FINAL TEST SESSION05 -->
            <li class="timeline-item">
              <div class="timeline-dot completed">13</div>
              <article class="timeline-card">
                <div class="timeline-card-header">
                  <h4>19 · הרצת Final Test חד-פעמית על session05 (ADR-028)</h4>
                  <span class="timeline-status completed">קיר 100% P · זיווג 100% P (±5) · סיווג 100%</span>
                </div>
                <p class="timeline-insight">
                  <strong>מבחן גמר עיוור על סרטון שלא השתתף בפיתוח:</strong> לאחר כיול קיר ב-<code>session05</code> (מרחק <code>2.0m</code>), תיוג עיוור (<code>9</code> מגעים, <code>7</code> פגיעות קיר ודאיות) והזנת <code>handedness="left"</code>, הורץ הפייפליין הקפוא מקצה לקצה עם <code>--allow-test</code> וללא כוונון פרמטרים.
                </p>
                <div class="timeline-metrics">
                  <div class="timeline-metric">
                    <b dir="ltr">100% (4/7 TP, 0 FP)</b>
                    <span>Precision בקיר (Raw, ±1/±3/±5) · 41/41 TP ו-0 FP בכל 6 הסשנים</span>
                  </div>
                  <div class="timeline-metric">
                    <b dir="ltr">75.0% / 100.0%</b>
                    <span>Precision זיווג ב-05: 3/4 ב-±3 (F1 54.5%), 4/4 ב-±5 (F1 72.7%)</span>
                  </div>
                  <div class="timeline-metric">
                    <b dir="ltr">96.7% / 100%</b>
                    <span>כיסוי Pose על שחקן (408/422) · דיוק סיווג Forehand ב-05 (4/4 זוגות, 5/5 מסווגות)</span>
                  </div>
                </div>
                <div class="timeline-decision">
                  <strong>מסקנות Final Test המלאות (ADR-028):</strong>
                  <ul style="margin:0.45rem 0 0; padding-right:1.25rem; display:flex; flex-direction:column; gap:0.35rem;">
                    <li><strong>אימות קיר, זיווג ו-NMS:</strong> <code>Wall Impulse Raw</code> שמר על <code>0 FP</code> (כל 3 ההחמצות <code>11, 262, 344</code> נבעו מהיעדר זיהוי כדור ב-RF-DETR); <code>Contact NMS</code> שיפר Recall מ-44.4% (legacy) ל-55.6% ב-±3 ול-66.7% (F1 75.0%) ב-±5; שגיאת המהירות בזיווג <code>±3</code> הייתה <code>0.00</code> עד <code>+1.20</code> קמ״ש.</li>
                    <li><strong>סיווג Forehand/Backhand + Quality Score:</strong> עם הזנת <code>handedness="left"</code> סווגו נכונה כל 4/4 הזוגות (<code>30, 71, 111, 160</code>) והמגע <code>328</code> (<code>5/5 = 100%</code> מהחבטות המסווגות, <code>forehand</code> מול GT, <code>quality_score</code> 0.726-0.874), בעוד <code>206</code> נמנע כ-<code>unknown</code> (<code>missing_pose</code>, <code>0.320</code>).</li>
                    <li><strong>החלטה ומגבלות:</strong> התוצאות מאמתות את הפייפליין הקפוא במלואו; צוואר הבקבוק הנותר הוא כיסוי הכדור של <code>RF-DETR</code> וחיוב הזנת <code>handedness</code> נכונה בהעלאה (טעות בהזנת יד דומיננטית הופכת את סיווג ה-2D).</li>
                  </ul>
                </div>
              </article>
            </li>

            <!-- STAGE 20: END-TO-END WEB APP & COACHING INTEGRATION -->
            <li class="timeline-item">
              <div class="timeline-dot completed">14</div>
              <article class="timeline-card">
                <div class="timeline-card-header">
                  <h4>20 · חיבור אפליקציית ה־Web המלאה, כיול אינטראקטיבי ותובנות אימון</h4>
                  <span class="timeline-status completed">מומש ומחובר (Web App + SSE)</span>
                </div>
                <p class="timeline-insight">
                  <strong>מהמנוע הקפוא לאפליקציה עובדת מקצה לקצה:</strong> הפייפליין חובר למערכת שרת-לקוח אסינכרונית מבוססת <code>FastAPI + SSE Stream</code> ואשף 5 שלבים, עם קבלה וכיול מקביל בצד הלקוח, מטמון זיהויים, שכבת תובנות אימון זהירת-ראיות (<code>insights.py</code>), ורינדור וידאו מנותח מסונכרן עם צפייה במסך מלא.
                </p>
                <div class="timeline-metrics">
                  <div class="timeline-metric">
                    <b dir="ltr">FastAPI + SSE</b>
                    <span>זרימת ניתוח בזמן אמת (<code>results_ready</code> לפני קידוד MP4)</span>
                  </div>
                  <div class="timeline-metric">
                    <b dir="ltr">Two-Pass + Cache</b>
                    <span>מעקב סריקת מסגרת יחידה + שמירת <code>detections.json</code></span>
                  </div>
                  <div class="timeline-metric">
                    <b dir="ltr">Fullscreen + Clean Pose</b>
                    <span>צפייה במסך מלא והסתרת נקודות פנים (<code>FACE_LANDMARKS</code>)</span>
                  </div>
                </div>
                <div class="timeline-decision">
                  <strong>רכיבים שמומשו וחוברו:</strong>
                  <ul style="margin:0.45rem 0 0; padding-right:1.25rem; display:flex; flex-direction:column; gap:0.35rem;">
                    <li><strong>ממשק העלאה, כיול וניתוח מקביל:</strong> כיול 4 פינות אינטראקטיבי על פריים וידאו מקומי, בחירה מחויבת של <code>handedness</code> ומרחק קיר, והעברת התקדמות בזמן אמת מה־<code>AnalysisWorker</code> לדפדפן.</li>
                    <li><strong>דשבורד אנליטי מסונכרן ותובנות אימון:</strong> הפקת <code>result.json</code> ו־<code>annotated.mp4</code> (בקידוד PyAV <code>libx264</code>) עם מדדי חבטות, מפת פגיעות בקיר ותובנות אימון התלויות במפורש באיכות ה־<code>Pose</code> והזיווג.</li>
                    <li><strong>חוויית צפייה נקייה:</strong> סינון נקודות הפנים של MediaPipe ב־<code>pose/drawing.py</code> ופתיחה ישירה למסך מלא בלחיצה על הסרטון המנותח או כפתור הניגון.</li>
                  </ul>
                </div>
              </article>
            </li>

          </ol>
        </div>
      </section>

      <!-- SECTION 06: TEMPORAL PIPELINE ARCHITECTURE -->
      <section class="section-card" id="temporal-pipeline" aria-labelledby="temporal-title">
        <div class="section-header">
          <span class="section-step-num">06 · ארכיטקטורה</span>
          <h2 id="temporal-title">הפייפליין המלא: מווידאו לתובנות אימון</h2>
          <p>שבעה שלבים הופכים סרטון סלולרי לדוח אנליטי מסונכרן, ללא צורך בחיישני גוף או במצלמות יקרות.</p>
        </div>

        <div class="detail-card">
          <div class="detail-card-header">
            <h3>זרימת הנתונים בפייפליין (Architecture Flow)</h3>
          </div>
          <div class="pipeline-flow" aria-label="שלבי פייפליין העיבוד">
            <div class="pipeline-stage-card">
              <div class="pipeline-stage-badge">1</div>
              <b>וידאו מקור</b>
              <small>OpenCV Reader</small>
            </div>
            <div class="pipeline-arrow">←</div>
            <div class="pipeline-stage-card">
              <div class="pipeline-stage-badge">2</div>
              <b>זיהוי עצמים</b>
              <small>RF-DETR Small</small>
            </div>
            <div class="pipeline-arrow">←</div>
            <div class="pipeline-stage-card">
              <div class="pipeline-stage-badge">3</div>
              <b>מנח גוף</b>
              <small>MediaPipe Pose</small>
            </div>
            <div class="pipeline-arrow">←</div>
            <div class="pipeline-stage-card">
              <div class="pipeline-stage-badge">4</div>
              <b>מעקב כדור</b>
              <small>Kalman Tracker</small>
            </div>
            <div class="pipeline-arrow">←</div>
            <div class="pipeline-stage-card">
              <div class="pipeline-stage-badge">5</div>
              <b>זיהוי אירועים</b>
              <small>Contact & Impact</small>
            </div>
            <div class="pipeline-arrow">←</div>
            <div class="pipeline-stage-card">
              <div class="pipeline-stage-badge">6</div>
              <b>אנליטיקה ופיזיקה</b>
              <small>מהירות וסיווג חבטה</small>
            </div>
            <div class="pipeline-arrow">←</div>
            <div class="pipeline-stage-card">
              <div class="pipeline-stage-badge">7</div>
              <b>פלט חזותי</b>
              <small>MP4 + JSON Dashboard</small>
            </div>
          </div>

          <div class="before-after" style="margin-top:1.25rem;">
            <div>
              <span>קלט</span>
              <p>קובץ וידאו MP4 ממצלמה יחידה, מרחק משוער שהזין המשתמש (2 עד 6 מטרים), ו-4 נקודות כיול פינות הקיר (Wall ROI).</p>
            </div>
            <div>
              <span>פלט</span>
              <p>וידאו מרונדר עם שכבות ויזואליות, קובץ JSON מובנה עם רשימת אירועי contact/impact, ונתוני מהירות וסיווג לכל חבטה.</p>
            </div>
          </div>
        </div>

        <div class="insight-box">
          <strong>הפרדת אחריות ובחירת מקור האירועים: </strong> מודל <code>RF-DETR</code> אמון על זיהוי העצמים בפריים בודד, <code>MediaPipe Pose</code> מספק גאומטריית מפרקים, ו-<code>Kalman Tracker</code> (שלב 4) נבדק להשוואת רציפות מסלול (זמינות). כפי שמוכח בהמשך (שלבים 10-19 ופרק 08), <strong>שלב 5 (זיהוי אירועי מגע וקיר) פועל בפייפליין הקפוא ישירות על תצפיות <code>RF-DETR (Raw)</code></strong> משום שהחלקת קלמן מקהה שינויי מהירות חדים ומורידה Recall.
        </div>

        <div class="app-engineering-decisions" style="margin-top: 1.35rem;">
          <div class="card-grid-2">
            <article class="info-card arch-decision">
              <span class="decision-pill indigo">החלטה הנדסית #1</span>
              <h3>שני מעברים על הווידאו (Two-Pass Architecture)</h3>
              <p>
                במעבר הראשון נאספים זיהויי המודל (<code>DETECTION_WORKERS=4</code>) ונקודות ה־Pose (פענוח סלקטיבי ב־<code>sparse_frames</code>) ללא החזקת תמונות הפריימים בזיכרון ה־RAM. במעבר השני הווידאו נפתח מחדש לרינדור וקידוד (<code>PyAV libx264 +faststart</code> בגודל <code>720×720</code>), וכך נמנעת הצטברות של אלפי פריימי HD ב־RAM.
              </p>
            </article>
            <article class="info-card arch-decision">
              <span class="decision-pill indigo">החלטה הנדסית #2</span>
              <h3>מטמון זיהויים מקומי (Detection Cache)</h3>
              <p>
                הקובץ <code>outputs/sessions/&lt;session_id&gt;/cache/detections.json</code> שומר את תוצאות הקריאות לענן Roboflow. כך ניתן לעדכן את לוגיקת האירועים והדשבורד ולהריץ ניסוי חוזר על אותו אימון עם <code>reuse_detections=true</code> ללא קריאות ענן חוזרות.
              </p>
            </article>
          </div>
          <article class="info-card arch-service" style="margin-top: 1.25rem;">
            <span class="decision-pill emerald">ארכיטקטורת שירות</span>
            <h3>מחזור חיים אסינכרוני (Async Client-Server Lifecycle)</h3>
            <p>
              מערכת ה־Web בנויה על הפרדה מוחלטת בין ממשק המשתמש (<code>FastAPI + SSE Stream</code> ואשף בן 5 שלבים) לבין מנוע העיבוד הכבד (<code>AnalysisWorker</code> בתור יחיד). המשתמש/ת מעלה סרטון ומכייל/ת מקומית במקביל ← השרת מייצר <code>Job</code> ומזרים התקדמות בזמן אמת ← מיד עם סיום האירועים נשלח <code>results_ready</code> עם <code>result.json</code> עוד לפני סיום קידוד ה־<code>annotated.mp4</code>.
            </p>
          </article>
        </div>
      </section>

      <!-- SECTION 07: WALL ROI GEOMETRY & HOMOGRAPHY (STREAMLINED & INTERACTIVE) -->
      <section class="section-card" id="wall-geometry" aria-labelledby="wall-title">
        <div class="section-header">
          <span class="section-step-num">07 · כיול גיאומטרי</span>
          <h2 id="wall-title">כיול אזור הקיר: Wall ROI והומוגרפיה דו-ממדית</h2>
          <p>הגדרת מרובע הקיר מאפשרת לסנן אירועי שווא מחוץ למשטח המשחק, להמיר נקודות פגיעה למערכת קואורדינטות אחידה ולחשב את מהירות המעוף הממוצעת.</p>
        </div>

        <!-- 1. VISUAL COMPARISON CARD -->
        <div class="detail-card">
          <div class="detail-card-header">
            <h3>פריים כיול מקורי מול מיפוי הומוגרפי מנורמל</h3>
            <span class="status-pill done">6 מתוך 6 Sessions מכוילים</span>
          </div>

          <div class="card-grid-2" style="align-items:stretch; margin-top:0.75rem;">
            <!-- COMPACT CALIBRATION FIGURE -->
            <div class="evidence-card-compact">
              <div class="img-wrap" style="height:380px;">
                <img src="../../artifacts/runs/calibration-review/session01_wall_overlay.jpg" alt="כיול 4 נקודות ROI על גבי קיר האימון האמיתי" loading="lazy">
              </div>
             <div class="meta-wrap">
                <span class="meta-title">קלט: פריים כיול פינות הקיר <code>Session 01</code></span>
                <!-- <span class="meta-sub">סימון 4 פינות הקיר (TL, TR, BR, BL) במישור התמונה המקורי.</span> -->
                <p style="font-size:0.82rem; color:var(--text-secondary); line-height:1.5;">במקום שחזור תלת-ממדי מסובך
                  הדורש מצלמות עומק, אנחנו מסמנים את 4 פינות הקיר בתמונה (TL, TR, BR, BL).
                  פונקציית ההומוגרפיה מיישרת את המרובע המשופע לריבוע יחידה מושלם במידות מנורמלות של 0 עד 1. כך כל פגיעה
                  של הכדור מקבלת מיקום מדויק ועקבי על הקיר, ללא תלות בזווית הצילום של הסמארטפון.

                </p>
              </div>
            </div>

            <!-- NORMALIZED COURT HOMOGRAPHY VIEW -->
            <div style="display:flex; flex-direction:column; justify-content:space-between;">
              <div class="wall-target-canvas" style="height:380px;">
                <div class="wall-marking-net"></div>
                <div class="wall-marking-mid-h"></div>
                <div class="wall-marking-mid-v"></div>
                <div class="wall-target-point" style="left:79%; top:45%;">
                  <div class="target-dot">1</div>
                  <span class="target-tag">פגיעה מנורמלת</span>
                </div>
                <div class="wall-coords-label" style="top:6px; bottom:auto;">
                  <span>(u=0, v=0) TL</span>
                  <span>(u=1, v=0) TR</span>
                </div>
                <div class="wall-coords-label">
                  <span>(u=0, v=1) BL</span>
                  <span>(u=1, v=1) BR</span>
                </div>
              </div>

              <div class="info-card" style="margin-top:0.75rem; padding:0.85rem;">
                <h4 style="font-size:0.86rem; font-weight:700;">קואורדינטות מנורמלות (u, v):</h4>
                <p style="font-size:0.82rem; color:var(--text-secondary); line-height:1.5;">
                  קואורדינטות היחידה u ו-v נעות בטווח שבין 0 ל-1 ומייצגות מיקום יחסי ללא תלות בזווית המצלמה או במרחק העדשה. כל נקודת פגיעה נשמרת הן כ-image_point (בפיקסלים גולמיים) והן כ-wall_point (מנורמל במישור הקיר).
                </p>
              </div>
            </div>
          </div>

          <div class="insight-box" style="margin-top:1.25rem;">
            <strong>מניעת False Positives:</strong> ללא הגדרת Wall ROI, זיהויי כדור תועה על הרצפה או באזור המזגן היו עלולים להירשם בטעות כפגיעות קיר. בדיקת <code>contains</code> (באמצעות <code>cv2.pointPolygonTest</code>) מוודאת שכל אירוע פגיעה מתרחש אך ורק בתוך גבולות המרובע המכויל.
          </div>
        </div>

        

        <!-- ESTIMATED SPEED: FULL-WIDTH EXPLANATION AND CONTAINED SIMULATOR -->
        <div class="detail-card" id="estimated-speed">
          <h3 style="margin:0 0 0.6rem; color: var(--text-primary);">נוסחת המהירות הממוצעת <bdi dir="ltr">(Estimated Speed)</bdi></h3>
          <p style="font-size:0.84rem; color:var(--text-secondary); line-height:1.8; margin:0;">
            החישוב מבוסס על המרחק שהוזן בין השחקן לקיר ועל מספר הפריימים בין מגע המחבט לפגיעה בקיר. בסרטון של 30 פריימים לשנייה, כל פריים נמשך כ־0.033 שניות. <strong style="color: var(--text-primary); background: rgba(5, 150, 105, 0.14); padding: 0.1rem 0.35rem; border-radius: 4px;">מחלקים את המרחק בזמן ומכפילים ב־3.6 לקבלת מהירות משוערת בקמ״ש. זו הערכה לפי מרחק שהוזן, ולא מדידת מסלול תלת־ממדי.</strong> הסימולטור מדגים את הנוסחה.
          </p>
          <div class="info-card speed-simulator" style="margin-top:1.25rem;">
          <div class="detail-card-header">
            <h3 style="font-size: 0.88rem;">סימולטור אינטראקטיבי: קביעת מהירות המעוף לפי מרחק וזמן</h3>
          </div>
    
          <div class="card-grid-2" style="align-items:center; gap:1.5rem; margin-top:0.75rem;">
            <!-- SLIDERS CONTROLS -->
            <div style="display:flex; flex-direction:column; gap:1.1rem;">
              <!-- SLIDER 1: DISTANCE -->
              <div>
                <div style="display:flex; justify-content:space-between; margin-bottom:0.35rem; font-size:0.84rem;">
                  <label for="speedCalcDist" style="color:var(--text-secondary); font-weight:600;">מרחק השחקן מהקיר (d):</label>
                  <span id="speedCalcDistVal" style="color:var(--sky-blue); font-weight:700;">4.0 מטר</span>
                </div>
                <input type="range" id="speedCalcDist" min="2.0" max="6.0" step="0.1" value="4.0" style="width:100%; accent-color:var(--sky-blue); cursor:pointer;" oninput="updateSpeedCalculator()">
                <div style="display:flex; justify-content:space-between; font-size:0.72rem; color:var(--text-muted); margin-top:0.2rem;">
                  <span>2.0 מ' (מינימום)</span>
                  <span>4.0 מ' (ברירת מחדל)</span>
                  <span>6.0 מ' (מקסימום)</span>
                </div>
              </div>

              <!-- SLIDER 2: FRAMES -->
              <div>
                <div style="display:flex; justify-content:space-between; margin-bottom:0.35rem; font-size:0.84rem;">
                  <label for="speedCalcFrames" style="color:var(--text-secondary); font-weight:600;">פריימים בין מגע לפגיעה (&Delta;f ב-30 FPS):</label>
                  <span id="speedCalcFramesVal" style="color:var(--court-emerald); font-weight:700;">18 פריימים (0.60 שנ')</span>
                </div>
                <input type="range" id="speedCalcFrames" min="6" max="36" step="1" value="18" style="width:100%; accent-color:var(--court-emerald); cursor:pointer;" oninput="updateSpeedCalculator()">
                <div style="display:flex; justify-content:space-between; font-size:0.72rem; color:var(--text-muted); margin-top:0.2rem;">
                  <span>6 פריימים (0.20s - חבטה מהירה)</span>
                  <span>18 פריימים (0.60s)</span>
                  <span>36 פריימים (1.20s - קשת גבוהה)</span>
                </div>
              </div>
            </div>

            <!-- DYNAMIC RESULT TELEMETRY GAUGE -->
            <div style="background:var(--bg-glass); border:1px solid var(--border-color); border-radius:10px; padding:1.2rem; text-align:center;">
              <span style="font-size:0.78rem; text-transform:uppercase; letter-spacing:0.05em; color:var(--text-muted); display:block; margin-bottom:0.3rem;">מהירות מעוף מחושבת (Estimated Speed)</span>
              <div id="speedCalcResult" aria-live="polite" style="font-size:2.4rem; font-weight:800; color:var(--court-emerald); font-family:monospace; line-height:1.1;">24.0 <span style="font-size:1.1rem; font-weight:600;">קמ״ש</span></div>
              
              <!-- SPEEDOMETER BAR -->
              <div style="background:var(--border-light); border-radius:999px; height:8px; width:100%; margin:0.85rem 0 0.5rem; overflow:hidden; border:1px solid var(--border-medium);">
                <div id="speedCalcBar" style="background:var(--court-emerald); height:100%; width:24%; border-radius:999px; transition:width 0.2s, background 0.2s;"></div>
              </div>

              <div id="speedCalcStatus" style="font-size:0.80rem; color:var(--court-emerald); font-weight:600;">טווח תקין · חבטת אימון מבוקרת</div>
              <div style="font-size:0.72rem; color:var(--text-muted); margin-top:0.4rem;">
                חישוב: <bdi id="speedCalcFormula" dir="ltr">4.0 m / 0.60 s × 3.6 = 24.0 km/h</bdi>
              </div>
            </div>
          </div>
        </div>
        </div>
      </section>

      <!-- SECTION 08: BALL TRACKING & EVENT DETECTION (2 CONCISE CARDS AS REQUESTED) -->
      <section class="section-card" id="ball-tracking-methodology" aria-labelledby="tracking-title">
        <div class="section-header">
          <span class="section-step-num">08 · מעקב ואירועים</span>
          <h2 id="tracking-title">מעקב כדור בשיטת Kalman וזיהוי אירועים</h2>
          <p>זיהוי מגעים (Contact NMS נעול ב-ADR-027), זיהוי קיר (Wall Impulse) והזיווג האוטומטי אומתו על Train, Validation ו-Final Test (session05).</p>
        </div>

        <details class="accordion" style="margin-bottom: 1.15rem;">
          <summary> סנכרון מול וקטור המצב ( kalman )</summary>
          <div>
            <p><strong>1. חותמת זמן (Timestamp) וסנכרון זרמים:</strong></p>
            <p>כל פריים מקבל חותמת זמן מוחלטת לפי <code>t_n = n / FPS</code> (למשל: ב-30 FPS, פריים 90 התרחש בשנייה <code>3.0s</code>). זיהויי העצמים, מפרקי ה-Pose ומסלול הכדור מסונכרנים כולם על בסיס אותו אינדקס פריים \(n\).</p>

            <p style="margin-top:0.75rem;"><strong>2. וקטור המצב של מסנן Kalman (אינו חותמת זמן):</strong></p>
            <p>מייצג את המיקום והמהירות הרגעית של מרכז הכדור בתמונה, כדי לאפשר למסנן לחזות את מיקומו גם ברגעי טשטוש תנועה:</p>

            <div class="formula-card" dir="ltr" role="group" aria-label="וקטור מצב Kalman">
              <div class="formula-head" dir="rtl">
                <span>State Vector Formula</span>

              </div>
              <div class="formula-expression">\[\mathbf{s}_n=[x_n,y_n,v_{x,n},v_{y,n}]^{\mathsf T}\]</div>
            </div>

            <ul style="margin: 0.65rem 1.25rem 0 0; font-size: 0.82rem; line-height: 1.6; color: var(--text-secondary);">
              <li><code>[x_n, y_n]</code> - מיקום מרכז הכדור בתמונה (פיקסלים בציר x ו-y).</li>
              <li><code>[v_{x,n}, v_{y,n}]</code> - וקטור מהירות התנועה הרגעית (תזוזה בפיקסלים לפריים בציר x ו-y).</li>
              <li><code>T</code> - שחלוף מטריצי (Transpose) המגדיר את הווקטור כווקטור עמודה.</li>
            </ul>
          </div>
        </details>

        __EVENT_DETECTION_FLOW__
        __CONTACT_EVENT_REVIEW__
        __WALL_EVENT_REVIEW__
        __FRAME_EVIDENCE_GALLERY__

       </section>

      __REFERENCE_PAIRING__

      <!-- SECTION 10: LEARNING EXPERIENCE & ANALYTICAL METHODOLOGY -->
      <section class="section-card" id="metrics-methodology" aria-labelledby="metrics-title">
        <div class="section-header">
          <span class="section-step-num">10 · למידה ותובנות</span>
          <h2 id="metrics-title">כיצד הפכנו פיקסלים לתובנות אימון</h2>
          <p> כיצד רתמנו גיאומטריה פשוטה, מנח גוף ומודל ביטחון קשיח כדי ליצור מאמן טניס אמין </p>
        </div>

        <!-- 3-PILLAR EDUCATIONAL CARDS GRID (CLEAN, NO REDUNDANT INNER BORDER BOXES) -->
        <div class="card-grid-3" style="gap:1.25rem;">

          <!-- PILLAR 1: SMART STROKE CLASSIFICATION -->
          <article class="detail-card pillar-card">
            <div>
              <div class="pillar-card-head">
                <h3>1. סיווג חבטות חכם תלוי יד חזקה</h3>
              </div>

              <p class="pillar-card-text">
                במקום מודל Deep Learning כבד, הפונקציה <code>classify_stroke()</code> בודקת את היסט הכדור ממרכז הכתפיים מנורמל לרוחב הכתפיים (עם אזור הימנעות של <code>|dx| &lt; 0.15</code>) <strong>בהתאמה ליד החזקה (<code>handedness</code>) שנבחרה בהעלאת הסרטון</strong>. בבדיקה בכל 6 הסשנים (<code>01/02 right</code>, <code>03/04/05/06 left</code>), הזנת היד החזקה התואמת השיגה <strong>100% התאמה ב-01, 02, 03, 04 וב-Final Test ב-05</strong> (4/4 זוגות ו-5/5 מהחבטות המסווגות, לצד הימנעות <code>unknown</code> מוצדקת במגע חסר Pose). הדבר ממחיש שבחירה מדויקת של <code>handedness</code> בעת ההעלאה היא תנאי סף קריטי לדיוק הסיווג.
              </p>
            </div>

            <!-- INTERACTIVE STROKE CLASSIFIER SIMULATOR -->
            <div class="sim-box">
              <div style="display:flex; justify-content:space-between; align-items:center; margin-bottom:0.4rem;">
                <span style="font-size:0.78rem; font-weight:700; color:var(--text-primary);">סימולטור סיווג חי:</span>
                <span id="strokeSimBadge" style="font-size:0.75rem; font-weight:700; color:var(--court-emerald);">Forehand (כף יד)</span>
              </div>
              
              <!-- SLIDER -->
              <input type="range" id="strokeSimSlider" dir="ltr" min="-1.0" max="1.0" step="0.05" value="0.45" style="width:100%; accent-color:var(--court-emerald); cursor:pointer;" oninput="updateStrokeSimulator()">
              
              <!-- SPECTRUM BAR -->
              <div style="display:flex; height:6px; border-radius:999px; overflow:hidden; margin:0.4rem 0;" dir="ltr">
                <div style="flex:1; background:var(--sky-blue);" title="Backhand: משמאל לגוף"></div>
                <div style="width:20%; background:var(--amber-warn);" title="Abstain: אזור אי-ודאות"></div>
                <div style="flex:1; background:var(--court-emerald);" title="Forehand: מימין לגוף"></div>
              </div>
              
              <div style="display:flex; justify-content:space-between; font-size:0.70rem; color:var(--text-muted);" dir="ltr">
                <span>Backhand (שמאל)</span>
                <span style="color:var(--amber-warn); font-weight:600;">הימנעות (מרכז)</span>
                <span>Forehand (ימין)</span>
              </div>

              <div id="strokeSimDesc" style="font-size:0.75rem; color:var(--text-secondary); margin-top:0.4rem; text-align:center;">
                הכדור זוהה מימין למרכז הכתפיים · סיווג כף יד ברור
              </div>
            </div>
          </article>

          <!-- PILLAR 2: 6 BIOMECHANICAL POSE METRICS -->
          <article class="detail-card pillar-card">
            <div>
              <div class="pillar-card-head">
                <h3>2. מנח הגוף ברגע המגע (MediaPipe Pose)</h3>
              </div>

              <p class="pillar-card-text">
                מגע הכדור במחבט נמשך פחות מעשירית שנייה. האלגוריתם מחלץ שלד קינמטי של 33 נקודות מווידאו סמארטפון רגיל ומודד 6 זוויות מפרקים במילי-שנייה המדויקת של החבטה (מפריימי <code>Pose</code> מדודים בלבד, ללא אינטרפולציה). הפעלת <code>run_pose.py</code> בכל 6 הסשנים (Train, Validation ו-Final Test) הראתה כיסוי עקבי של 88.3% עד 99.3% על פריימים שבהם זוהה שחקן (01: 90.2%, 02: 88.3%, 06: 93.1%, 03: 99.3%, 04: 97.6%, 05: 96.7%), ומשמשת ישירות את סיווג החבטה ואת ציון האמינות.
              </p>
            </div>

            <!-- 6 METRICS VISUAL CHIPS -->
            <div style="margin-top:auto;">
              <span style="font-size:0.78rem; font-weight:700; color:var(--text-primary); display:block; margin-bottom:0.45rem;">6 מדדי היציבה שנבדקים בכל חבטה:</span>
              <div class="biomech-mini-grid">
                <div style="background:var(--bg-subtle); border:1px solid var(--border-light); border-radius:6px; padding:0.45rem 0.6rem; font-size:0.75rem;">
                  <strong style="color:var(--text-primary); display:block;">1. כיפוף ברך ימין</strong>
                  <span style="color:var(--text-muted); font-size:0.70rem;">יציבות ומרכז כובד</span>
                </div>
                <div style="background:var(--bg-subtle); border:1px solid var(--border-light); border-radius:6px; padding:0.45rem 0.6rem; font-size:0.75rem;">
                  <strong style="color:var(--text-primary); display:block;">2. כיפוף ברך שמאל</strong>
                  <span style="color:var(--text-muted); font-size:0.70rem;">העברת משקל קדימה</span>
                </div>
                <div style="background:var(--bg-subtle); border:1px solid var(--border-light); border-radius:6px; padding:0.45rem 0.6rem; font-size:0.75rem;">
                  <strong style="color:var(--text-primary); display:block;">3. מפרק מרפק ימין</strong>
                  <span style="color:var(--text-muted); font-size:0.70rem;">הארכת זרוע ומעקב</span>
                </div>
                <div style="background:var(--bg-subtle); border:1px solid var(--border-light); border-radius:6px; padding:0.45rem 0.6rem; font-size:0.75rem;">
                  <strong style="color:var(--text-primary); display:block;">4. מפרק מרפק שמאל</strong>
                  <span style="color:var(--text-muted); font-size:0.70rem;">איזון גוף ופתיחת חזה</span>
                </div>
                <div style="background:var(--bg-subtle); border:1px solid var(--border-light); border-radius:6px; padding:0.45rem 0.6rem; font-size:0.75rem;">
                  <strong style="color:var(--text-primary); display:block;">5. קו הכתפיים</strong>
                  <span style="color:var(--text-muted); font-size:0.70rem;">רוטציה של הגו</span>
                </div>
                <div style="background:var(--bg-subtle); border:1px solid var(--border-light); border-radius:6px; padding:0.45rem 0.6rem; font-size:0.75rem;">
                  <strong style="color:var(--text-primary); display:block;">6. קו האגן</strong>
                  <span style="color:var(--text-muted); font-size:0.70rem;">בסיס עמידה מול הקיר</span>
                </div>
              </div>
              <div style="font-size:0.70rem; color:var(--text-muted); margin-top:0.4rem;">
                * כלל בטיחות: מדד שבו הראות מתחת ל-65% מתבטל מיידית (null) כדי לא לנחש.
              </div>
            </div>
          </article>

          <!-- PILLAR 3: COMPOSITE CONFIDENCE & ABSTAIN -->
          <article class="detail-card pillar-card">
            <div>
              <div class="pillar-card-head">
                <h3>3. ציון אמינות ומדיניות הימנעות</h3>
              </div>

              <p class="pillar-card-text">
                מנגנון האמינות הועבר במלואו לפייפליין החדש (<code>analytics/pairing.py</code>) ונמדד בכל 6 הסשנים (<code>01-04, 06</code> ו-<code>Final Test 05</code>) בתצורת <code>pairing-nms-v1</code> עם <code>--pose</code> ו-<code>handedness</code>. השקלול הוא <bdi dir="ltr">contact_score</bdi> (45%), <bdi dir="ltr">wall_score</bdi> (35%) ו-<bdi dir="ltr">side_confidence</bdi> (20%) בזוג משויך (או 65% ו-35% במגע ללא קיר). השדה <code>pose_quality</code> מתעד מקור מדוד (<code>measured</code> מול <code>missing</code>), מרחב <code>image_2d</code> וסף <code>visibility=0.65</code> (ציונים 0.726-0.874 בחבטות מדודות ב-<code>05</code> מול 0.320 במגע חסר Pose), והמערכת מחוברת לשכבת ה-Coaching באפליקציה בכפוף להזנת <code>handedness</code>.
              </p>
            </div>

            <!-- TRUST FUNNEL WEIGHTS VISUALIZATION -->
            <div class="sim-box">
              <span style="font-size:0.78rem; font-weight:700; color:var(--text-primary); display:block; margin-bottom:0.5rem;">רכיבי ציון האמינות (כאשר קיימת פגיעה משויכת):</span>
              
              <div style="display:flex; flex-direction:column; gap:0.45rem;">
                <div>
                  <div style="display:flex; justify-content:space-between; font-size:0.72rem; color:var(--text-secondary); margin-bottom:0.15rem;">
                    <bdi dir="ltr">contact_score</bdi>
                    <strong style="color:var(--court-emerald);">45%</strong>
                  </div>
                  <div style="background:var(--border-light); height:6px; border-radius:999px; overflow:hidden;">
                    <div style="background:var(--court-emerald); width:45%; height:100%; border-radius:999px;"></div>
                  </div>
                </div>

                <div>
                  <div style="display:flex; justify-content:space-between; font-size:0.72rem; color:var(--text-secondary); margin-bottom:0.15rem;">
                    <bdi dir="ltr">wall_score</bdi>
                    <strong style="color:var(--sky-blue);">35%</strong>
                  </div>
                  <div style="background:var(--border-light); height:6px; border-radius:999px; overflow:hidden;">
                    <div style="background:var(--sky-blue); width:35%; height:100%; border-radius:999px;"></div>
                  </div>
                </div>

                <div>
                  <div style="display:flex; justify-content:space-between; font-size:0.72rem; color:var(--text-secondary); margin-bottom:0.15rem;">
                    <bdi dir="ltr">side_confidence</bdi>
                    <strong style="color:var(--amber-warn);">20%</strong>
                  </div>
                  <div style="background:var(--border-light); height:6px; border-radius:999px; overflow:hidden;">
                    <div style="background:var(--amber-warn); width:20%; height:100%; border-radius:999px;"></div>
                  </div>
                </div>
              </div>

              <div style="display:flex; justify-content:space-between; align-items:center; background:rgba(16,185,129,0.08); border:1px solid rgba(16,185,129,0.2); border-radius:6px; padding:0.4rem 0.6rem; margin-top:0.6rem;">
                <span style="font-size:0.72rem; color:var(--court-emerald); font-weight:600;">סטטוס בפייפליין החדש:</span>
                <span style="font-size:0.74rem; color:var(--court-emerald); font-weight:800;">מומש ואומת ב-6 הסשנים · מחובר ל-Coaching באפליקציה</span>
              </div>
            </div>
          </article>
        </div>

      </section>

      __MEASURED_RESULTS_SUMMARY__

      <!-- SECTION 12: PROJECT-LEVEL RESULTS, CONCLUSIONS, LIMITATIONS & FUTURE WORK -->
      <section class="section-card" id="conclusions" aria-labelledby="conclusions-title">
        <div class="section-header">
          <span class="section-step-num">12 · תובנות ומסקנות</span>
          <h2 id="conclusions-title">תובנות ומסקנות</h2>
          <p>סיכום מדעי והנדסי של הפרויקט כולו: הישגי הפייפליין המונוקולרי והאפליקציה המחוברת, תובנות המחקר, מגבלות הגרסה הנוכחית וכיווני המחקר הבאים.</p>
        </div>

      

        <div class="card-grid-2" style="margin-top:0; margin-bottom:1.6rem;">
          <div class="info-card accent-emerald">
            <span class="decision-pill emerald">מה הצליח · תוצרי הפרויקט</span>
            <h3>אנליטיקה אמינה ואפליקציית אימון מחוברת ממצלמת סמארטפון יחידה</h3>
            <p>
              הוכחנו שאפשר להפוך וידאו אימון ביתי מונוקולרי למוצר עובד מקצה לקצה: הפייפליין (<code>RF-DETR</code>, כיול 4 פינות של הקיר, בלימת כבידה ו־<code>MediaPipe Pose</code>) השיג <strong>100% Precision</strong> בזיהוי פגיעות קיר בכל 6 הסשנים (<code>41/41 TP, 0 FP</code>), <strong>100% Precision</strong> בזיווג ב־<code>Validation</code> וב־<code>Final Test</code> (<code>±5</code>), ו־<strong>95.7%</strong> דיוק בסיווג <code>Forehand/Backhand</code> (<code>100%</code> ב־<code>01-05</code>). המנוע מחובר כעת לאפליקציית Web (<code>FastAPI + SSE</code> + אשף 5 שלבים) המגישה וידאו מנותח מסונכרן, מנגנון <code>Abstain</code>, ציון <code>45/35/20</code> ותובנות אימון.
            </p>
          </div>

          <div class="info-card accent-sky">
            <span class="decision-pill sky">מה למדנו · תובנות הנדסיות</span>
            <h3>פיזיקה מדויקת, ביקורת אמת ובידוד נתונים מנצחים החלקה והנחות מוקדמות</h3>
            <p>
              שלוש תובנות הנדסיות עיצבו את המערכת: (1) <strong>זיהוי ישיר (<code>Raw</code>) עדיף על <code>Kalman</code></strong> לזיהוי אירועים, כיוון שהמסנן מגדיל כיסוי אך מעוות מיקום בנקודות קיצון של חבטה; (2) <strong>הפרדת נתונים מחמירה וביקורת אנושית</strong> (פיצול לפי סשן, תיוג עיוור, אבחון פגיעת הרצפה <code>613</code> ונעילת <code>Final Test</code> עד אחרי בחירת התצורה) מונעות אשליית ביצועים וחושפות את כשלי המודל האמיתיים; (3) <strong>הקשר השחקן קריטי</strong>: הגדרת היד הדומיננטית (<code>handedness</code>) ודיווח גבולות תלת-ממד אינם פרט ממשק שולי אלא תנאי לנכונות האנליטיקה.
            </p>
          </div>
        </div>

      

        <div class="card-grid-2" style="margin-top:0;">
          <div class="info-card accent-amber">
            <span class="decision-pill amber">Limitations · מגבלות המערכת</span>
            <h3>צוואר בקבוק ב־Recall של הכדור, אילוצי 2D ומדגם מבוקר</h3>
            <p>
              <strong>כיסוי כדור ו־Motion Blur:</strong> גלאי <code>RF-DETR Raw</code> הוא הגורם המרכזי המגביל את ה־<code>Recall</code> במגעים (<code>54.3%-58.6%</code>), בקיר (<code>63.1%</code>) ובזיווג (<code>40.0%-43.1%</code>), במיוחד בטשטוש מהיר או על רקע מחזיר אור (מראה/קיר בהיר). בנוסף, חפיפה דו־ממדית מוקדמת (כמו בפריים <code>240</code>) עלולה להקדים מגע ולדכא שכן ב־<code>NMS</code>. במישור המדידה, <code>Estimated Speed</code> נשענת על מרחק ידני קבוע מהקיר ללא עומק תלת-ממדי, זוויות ה־<code>Pose</code> הן ב־<code>2D</code>, והמחקר נבחן ב־6 סרטוני פנים במצב <code>Batch</code> ולא בסטרימינג חי.
            </p>
          </div>

          <div class="info-card">
            <span class="decision-pill">Future Work · המשך המחקר</span>
            <h3>שבירת תקרת ה־Recall, ביומכניקה מוולדתת ומעבר לסטרימינג</h3>
            <p>
              כיווני המחקר וההרחבה הבאים מעבר למערכת שכבר חוברה: (1) <strong>שבירת תקרת ה־Recall:</strong> העשרת אימון הגלאי בפריימי תנועה מטושטשת, שילוב תנאי כיוון מהירות נגד חפיפה מוקדמת ובחינת צילום ב־<code>60 fps</code>; (2) <strong>ולידציה ביומכנית וסביבתית:</strong> תיקוף ייעודי ל־6 מדדי הזווית הביומכניים (<code>Pose 2D</code>), בדיקה בסביבות תאורה וקירות מגוונים וכיול עומק מונוקולרי; (3) <strong>זמן אמת:</strong> מעבר מעיבוד <code>Batch</code> לאחר העלאה לעיבוד חלונות מצטבר וזרימה בזמן אמת.
            </p>
          </div>
        </div>

        <details class="accordion">
          <summary>רשימת בדיקות לאימות מדעי ואיכות נתונים (בוצע מול המשך)</summary>
          <div>
            <ul>
              <li><strong>[בוצע ואומת]</strong> בידוד מלא של <code>Session 05</code>: לא נכלל באימון, בבחירת ספים או בכוונון עד להרצת ה-Final Test החד-פעמית (<code>ADR-028</code>).</li>
              <li><strong>[בוצע ואומת]</strong> מדידת <code>contact</code>, <code>wall_impact</code> ו-<code>pairing</code> מול תיוג ידני עיוור בטווחי <code>±1</code>, <code>±3</code> ו-<code>±5</code> פריימים בכל 6 הסשנים.</li>
              <li><strong>[בוצע ואומת]</strong> דיווח מלא של מדדי <code>Precision</code>, <code>Recall</code> ו-<code>F1</code> אמיתיים ואימות <code>95.7%</code> סיווג <code>Forehand/Backhand</code> ב-6 הסשנים (<code>100%</code> ב-01-05 עם <code>handedness</code>).</li>
              <li><strong>[בוצע וחובר]</strong> חיבור מלא לאפליקציית ה־Web (<code>FastAPI + SSE</code>): חובת הזנת <code>handedness</code> ומרחק קיר, הצגת גבולות <code>Estimated Speed</code>, תובנות אימון וסינון נקודות פנים במנח הגוף.</li>
              <li><strong>[נותר למחקר]</strong> ביצוע ולידציה נפרדת על 6 מדדי הזווית הביומכניים (Pose 2D) והעשרת דאטה בפריימים מטושטשים לשיפור Recall הכדור.</li>
            </ul>
          </div>
        </details>
      </section>

    </main>
  </div>

  <!-- BACK TO TOP BUTTON -->
  <button id="backToTop" class="back-to-top" onclick="window.scrollTo({top:0,behavior:'smooth'})" aria-label="חזרה לראש הדף" title="חזרה למעלה">↑</button>

  <!-- FOOTER -->
  <footer class="report-footer">
    <span>Tennis AI Coach · דוח תהליך הנדסי ומחקרי · פרויקט גמר AI Engineering 2026</span>
    <span>מקור האמת: <code>report_data.json</code> וממצאי הראיות ב-<code>artifacts/</code></span>
  </footer>

  <!-- INTERACTIVITY & SCROLL SPY SCRIPT -->
  <script>
    function toggleMobileNav() {
      document.getElementById('mobileNavDrawer').classList.add('open');
      document.getElementById('mobileNavOverlay').classList.add('open');
      document.body.style.overflow = 'hidden';
    }
    function closeMobileNav() {
      document.getElementById('mobileNavDrawer').classList.remove('open');
      document.getElementById('mobileNavOverlay').classList.remove('open');
      document.body.style.overflow = '';
    }
    

    // Scroll progress, Back to top & Scroll Spy for Desktop and Mobile
    (() => {
      const progressBar = document.querySelector('.scroll-progress');
      const topBtn = document.getElementById('backToTop');
      const desktopLinks = [...document.querySelectorAll('.subnav-link')];
      const mobileLinks = [...document.querySelectorAll('.mobile-nav-item')];
      
      const sections = desktopLinks.map(link => {
        const id = link.getAttribute('href').slice(1);
        return { id, link, el: document.getElementById(id) };
      }).filter(item => item.el);

      const onScroll = () => {
        const docHeight = document.documentElement.scrollHeight - window.innerHeight;
        const progress = docHeight > 0 ? window.scrollY / docHeight : 0;
        progressBar.style.transform = `scaleX(${progress})`;
        topBtn.style.display = window.scrollY > 400 ? 'flex' : 'none';

        const scrollPos = window.scrollY + 140;
        let currentSectionId = sections[0].id;

        for (let i = 0; i < sections.length; i++) {
          if (scrollPos >= sections[i].el.offsetTop - 40) {
            currentSectionId = sections[i].id;
          }
        }

        desktopLinks.forEach(l => {
          const isActive = l.getAttribute('href') === '#' + currentSectionId;
          if (isActive && !l.classList.contains('active')) {
            l.scrollIntoView({ behavior: 'smooth', block: 'nearest', inline: 'center' });
          }
          l.classList.toggle('active', isActive);
        });
        mobileLinks.forEach(l => l.classList.toggle('active', l.getAttribute('href') === '#' + currentSectionId));
      };

      window.addEventListener('scroll', onScroll, { passive: true });
      onScroll();
    })();

    // Copy LaTeX Formula
    document.querySelectorAll('.formula-copy').forEach(btn => {
      btn.addEventListener('click', async () => {
        const formula = btn.dataset.copyFormula || '';
        const origText = btn.textContent;
        try {
          await navigator.clipboard.writeText(formula);
          btn.textContent = 'הועתק ✓';
          btn.style.background = '#ecfdf5';
          btn.style.color = '#047857';
          btn.style.borderColor = '#059669';
        } catch {
          btn.textContent = 'שגיאה בהעתקה';
        }
        setTimeout(() => {
          btn.textContent = origText;
          btn.style.background = '';
          btn.style.color = '';
          btn.style.borderColor = '';
        }, 1500);
      });
    });
  
    // ===== IMAGE MODAL (LIGHTBOX) LOGIC =====
        function updateSpeedCalculator() {
      const distInput = document.getElementById('speedCalcDist');
      const framesInput = document.getElementById('speedCalcFrames');
      if (!distInput || !framesInput) return;

      const d = parseFloat(distInput.value);
      const f = parseInt(framesInput.value, 10);
      const dt = f / 30.0;
      const speed = (d / dt) * 3.6;

      const distValEl = document.getElementById('speedCalcDistVal');
      const framesValEl = document.getElementById('speedCalcFramesVal');
      if (distValEl) distValEl.textContent = d.toFixed(1) + ' מטר';
      if (framesValEl) framesValEl.textContent = f + ' פריימים (' + dt.toFixed(2) + ' שנ\')';
      distInput.setAttribute('aria-valuetext', d.toFixed(1) + ' מטר');
      framesInput.setAttribute('aria-valuetext', f + ' פריימים, ' + dt.toFixed(2) + ' שניות');
      const formulaEl = document.getElementById('speedCalcFormula');
      if (formulaEl) formulaEl.textContent = d.toFixed(1) + ' m / ' + dt.toFixed(2)
        + ' s × 3.6 = ' + speed.toFixed(1) + ' km/h';

      const resultEl = document.getElementById('speedCalcResult');
      const barEl = document.getElementById('speedCalcBar');
      const statusEl = document.getElementById('speedCalcStatus');

      if (resultEl) resultEl.innerHTML = speed.toFixed(1) + ' <span style="font-size:1.1rem; font-weight:600;">קמ״ש</span>';

      const pct = Math.min(100, Math.max(5, (speed / 100) * 100));
      if (barEl) barEl.style.width = pct + '%';

      let color = 'var(--court-emerald)';
      let statusText = 'טווח תקין · חבטת אימון מבוקרת';

      if (speed < 20) {
        color = 'var(--sky-blue)';
        statusText = 'חבטה איטית / קשת גבוהה';
      } else if (speed >= 20 && speed < 40) {
        color = 'var(--court-emerald)';
        statusText = 'טווח תקין · חבטת אימון מבוקרת';
      } else if (speed >= 40 && speed < 70) {
        color = 'var(--amber-warn)';
        statusText = 'חבטה מהירה ועוצמתית';
      } else if (speed >= 70 && speed < 250) {
        color = 'var(--coral-accent)';
        statusText = 'חבטה במהירות שיא';
      } else {
        color = '#ef4444';
        statusText = 'חריג מעל 250 קמ״ש (נפסל כבלתי פיזיקלי)';
      }

      if (resultEl) resultEl.style.color = color;
      if (barEl) barEl.style.background = color;
      if (statusEl) {
        statusEl.textContent = statusText;
        statusEl.style.color = color;
      }
    }

    
    function updateStrokeSimulator() {
      const slider = document.getElementById('strokeSimSlider');
      const badge = document.getElementById('strokeSimBadge');
      const desc = document.getElementById('strokeSimDesc');
      if (!slider || !badge || !desc) return;

      const val = parseFloat(slider.value);
      if (val > 0.15) {
        badge.textContent = 'Forehand (כף יד)';
        badge.style.color = 'var(--court-emerald)';
        slider.style.accentColor = 'var(--court-emerald)';
        desc.textContent = 'הכדור זוהה מימין למרכז הכתפיים · סיווג כף יד ברור';
      } else if (val < -0.15) {
        badge.textContent = 'Backhand (גב יד)';
        badge.style.color = 'var(--sky-blue)';
        slider.style.accentColor = 'var(--sky-blue)';
        desc.textContent = 'הכדור זוהה משמאל למרכז הכתפיים · סיווג גב יד ברור';
      } else {
        badge.textContent = 'הימנעות (Abstain)';
        badge.style.color = 'var(--amber-warn)';
        slider.style.accentColor = 'var(--amber-warn)';
        desc.textContent = 'הכדור קרוב מדי למרכז הגוף (אזור ספק) · המערכת נמנעת מסיווג כדי לא להטעות!';
      }
    }

    let imageModalOpener = null;
    function openImageModal(src, title, caption) {
      imageModalOpener = document.activeElement;
      const modal = document.getElementById('imageModal');
      const modalImg = document.getElementById('imageModalImg');
      const modalTitle = document.getElementById('imageModalTitle');
      const modalCaption = document.getElementById('imageModalCaption');
      const modalDim = document.getElementById('imageModalDim');

      modalImg.src = src;
      modalImg.alt = title || 'תצוגה מוגדלת';
      modalTitle.textContent = title || 'תצוגה מוגדלת';
      if (modalCaption) {
        modalCaption.textContent = caption || 'לחצו מחוץ לתמונה או על Esc לסגירה';
      }
      if (modalDim) {
        modalDim.textContent = '';
      }

      modalImg.onload = () => {
        if (modalDim && modalImg.naturalWidth) {
          modalDim.textContent = `${modalImg.naturalWidth} × ${modalImg.naturalHeight}`;
        }
      };

      modal.classList.add('open');
      modal.setAttribute('aria-hidden', 'false');
      document.body.style.overflow = 'hidden';
      modal.querySelector('.image-modal-close').focus({preventScroll:true});
    }

    function closeImageModal() {
      const modal = document.getElementById('imageModal');
      const wasOpen = modal.classList.contains('open');
      modal.classList.remove('open');
      modal.setAttribute('aria-hidden', 'true');
      document.body.style.overflow = '';
      if (wasOpen && imageModalOpener) imageModalOpener.focus({preventScroll:true});
      setTimeout(() => {
        if (!modal.classList.contains('open')) document.getElementById('imageModalImg').src = '';
      }, 250);
    }

    function handleModalOverlayClick(e) {
      if (e.target.id === 'imageModal') {
        closeImageModal();
      }
    }

    function handleModalBodyClick(e) {
      if (e.target.classList.contains('image-modal-body')) {
        closeImageModal();
      }
    }

    // Video lightbox modal (with explicit close button and fullscreen on click/play)
    let videoModalOpener = null;
    let suppressInitialVideoAutoPlay = false;

    function enterVideoFullscreen(player) {
      if (!player || document.fullscreenElement) return;
      if (player.requestFullscreen) {
        player.requestFullscreen().catch(() => {});
      } else if (player.webkitRequestFullscreen) {
        player.webkitRequestFullscreen();
      } else if (player.webkitEnterFullscreen) {
        try { player.webkitEnterFullscreen(); } catch {}
      }
    }

    function openVideoModal(src, title) {
      videoModalOpener = document.activeElement;
      const modal = document.getElementById('videoModal');
      const player = document.getElementById('videoModalPlayer');
      const modalTitle = document.getElementById('videoModalTitle');
      if (!modal || !player) return;
      modalTitle.textContent = title || 'וידאו מנותח';
      player.src = src;
      modal.classList.add('open');
      modal.setAttribute('aria-hidden', 'false');
      document.body.style.overflow = 'hidden';
      const closeBtn = modal.querySelector('.image-modal-close');
      if (closeBtn) closeBtn.focus({preventScroll:true});
      suppressInitialVideoAutoPlay = true;
      player.play().catch(() => { suppressInitialVideoAutoPlay = false; });
    }

    function closeVideoModal() {
      const modal = document.getElementById('videoModal');
      const player = document.getElementById('videoModalPlayer');
      if (!modal) return;
      if (document.fullscreenElement && (document.fullscreenElement === player || modal.contains(document.fullscreenElement))) {
        document.exitFullscreen().catch(() => {});
      }
      suppressInitialVideoAutoPlay = false;
      const wasOpen = modal.classList.contains('open');
      modal.classList.remove('open');
      modal.setAttribute('aria-hidden', 'true');
      document.body.style.overflow = '';
      if (player) {
        player.pause();
        player.removeAttribute('src');
        player.load();
      }
      if (wasOpen && videoModalOpener) videoModalOpener.focus({preventScroll:true});
    }

    document.addEventListener('DOMContentLoaded', () => {
      const player = document.getElementById('videoModalPlayer');
      if (!player) return;
      player.addEventListener('click', e => {
        const rect = player.getBoundingClientRect();
        const onControlsBar = rect.height > 0 && (rect.bottom - e.clientY) <= 44;
        if (!onControlsBar) {
          e.preventDefault();
          suppressInitialVideoAutoPlay = false;
          if (player.paused) player.play().catch(() => {});
          enterVideoFullscreen(player);
        }
      });
      player.addEventListener('play', () => {
        if (suppressInitialVideoAutoPlay) {
          suppressInitialVideoAutoPlay = false;
          return;
        }
        enterVideoFullscreen(player);
      });
    });

    document.addEventListener('click', e => {
      const appLink = e.target.closest('a.app-launch-link');
      if (appLink && window.location.protocol === 'file:') {
        e.preventDefault();
        window.location.href = 'http://127.0.0.1:8010/';
        return;
      }
      const link = e.target.closest('a[data-video-modal], a[href$=".mp4"]');
      if (!link) return;
      e.preventDefault();
      openVideoModal(link.getAttribute('href'), link.dataset.videoTitle || link.textContent.trim());
    });

    function initStageLogLazyReveal() {
      const items = Array.from(document.querySelectorAll('#stage-log .timeline-item'));
      if (!items.length) return;
      document.querySelectorAll('#stage-log img').forEach(img => {
        if (!img.hasAttribute('loading')) img.setAttribute('loading', 'lazy');
        img.setAttribute('decoding', 'async');
      });
      if (!('IntersectionObserver' in window) || window.matchMedia('(prefers-reduced-motion: reduce)').matches) {
        items.forEach(item => item.classList.add('is-revealed'));
        return;
      }
      document.documentElement.classList.add('js-stage-log');
      const revealAll = () => {
        items.forEach(item => {
          item.style.setProperty('--stage-delay', '0ms');
          item.classList.add('is-revealed');
        });
      };
      const revealItem = (item, delayMs) => {
        if (item.classList.contains('is-revealed')) return;
        item.style.setProperty('--stage-delay', delayMs + 'ms');
        requestAnimationFrame(() => {
          requestAnimationFrame(() => item.classList.add('is-revealed'));
        });
      };
      let hasScrolled = window.scrollY > 0;
      const observer = new IntersectionObserver((entries, io) => {
        if (!hasScrolled) return;
        const visible = entries
          .filter(entry => entry.isIntersecting && !entry.target.classList.contains('is-revealed'))
          .sort((a, b) => items.indexOf(a.target) - items.indexOf(b.target));
        visible.forEach((entry, idx) => {
          revealItem(entry.target, Math.min(idx, 5) * 90);
          io.unobserve(entry.target);
        });
      }, { threshold: 0.06, rootMargin: '0px 0px -30px 0px' });
      const sweepOnScroll = () => {
        hasScrolled = true;
        const cutoff = window.innerHeight - 24;
        let idx = 0;
        items.forEach(item => {
          if (item.classList.contains('is-revealed')) return;
          const rect = item.getBoundingClientRect();
          if (rect.top <= cutoff && rect.bottom >= 0) {
            revealItem(item, Math.min(idx++, 4) * 80);
            observer.unobserve(item);
          } else if (rect.top < 0 && rect.bottom < 0) {
            revealItem(item, 0);
            observer.unobserve(item);
          }
        });
      };
      requestAnimationFrame(() => {
        items.forEach(item => observer.observe(item));
      });
      window.addEventListener('scroll', sweepOnScroll, { passive: true });
      window.addEventListener('hashchange', sweepOnScroll);
      window.addEventListener('beforeprint', revealAll);
    }

    // Attach click listeners to all empirical evidence images
    document.addEventListener('DOMContentLoaded', () => {
      initStageLogLazyReveal();
      if (typeof updateSpeedCalculator === 'function') updateSpeedCalculator();
      if (typeof updateStrokeSimulator === 'function') updateStrokeSimulator();
    });

    // Keyboard listener: Escape closes image/video modals and mobile nav
    document.addEventListener('keydown', e => {
      if (e.key === 'Tab' && document.getElementById('imageModal').classList.contains('open')) {
        e.preventDefault();
        document.querySelector('#imageModal .image-modal-close').focus();
      }
      if (e.key === 'Tab' && document.getElementById('videoModal')?.classList.contains('open')) {
        e.preventDefault();
        document.querySelector('#videoModal .image-modal-close')?.focus();
      }
      if (e.key === 'Escape') {
        closeImageModal();
        closeVideoModal();
        closeMobileNav();
      }
    });
</script>

  <!-- IMAGE MODAL DIALOG (LIGHTBOX) -->
  <div class="image-modal-overlay" id="imageModal" role="dialog" aria-modal="true" aria-hidden="true" onclick="handleModalOverlayClick(event)">
    <div class="image-modal-container">
      <div class="image-modal-header">
        <span class="image-modal-title" id="imageModalTitle">תצוגה מוגדלת</span>
        <button type="button" class="image-modal-close" onclick="closeImageModal()" aria-label="סגור תצוגה מוגדלת">&times;</button>
      </div>
      <div class="image-modal-body" onclick="handleModalBodyClick(event)">
        <img id="imageModalImg" src="" alt="תצוגה מוגדלת">
      </div>
      <div class="image-modal-footer">
        <span id="imageModalCaption">לחצו מחוץ לתמונה או על Esc לסגירה</span>
        <span class="image-modal-dim" id="imageModalDim"></span>
      </div>
    </div>
  </div>

  <!-- VIDEO MODAL DIALOG -->
  <div class="image-modal-overlay" id="videoModal" role="dialog" aria-modal="true" aria-hidden="true" onclick="if (event.target.id === 'videoModal') closeVideoModal()">
    <div class="image-modal-container">
      <div class="image-modal-header">
        <span class="image-modal-title" id="videoModalTitle">וידאו מנותח</span>
        <button type="button" class="image-modal-close" onclick="closeVideoModal()" aria-label="סגור וידאו">&times;</button>
      </div>
      <div class="image-modal-body" onclick="if (event.target.classList.contains('image-modal-body')) closeVideoModal()">
        <video id="videoModalPlayer" controls playsinline preload="metadata"></video>
      </div>
    </div>
  </div>
</body>
</html>
"""

def main():
    data = json.loads((OUT_PATH.parent / "report_data.json").read_text(encoding="utf-8"))
    enrich_live_progress(data)
    pose = data["pose_validation"]
    content = HTML_CONTENT.replace("__POSE_STATUS__", html.escape(pose["status"]))
    content = content.replace("__EXECUTIVE_PURPOSE__", html.escape(data["executive"]["purpose"]))
    content = content.replace("__EXECUTIVE_VERDICT__", html.escape(data["executive"]["verdict"]))
    content = content.replace("__MEASURED_RESULTS_SUMMARY__", build_measured_scoreboard(data["measured_scoreboard"]))
    readiness_rows = "".join(
        '<tr><th scope="row">' + html.escape(item["component"]) + '</th>'
        '<td><span class="status-pill ' + html.escape(item["tone"]) + '">'
        + html.escape(item["status"]) + '</span></td><td>'
        + html.escape(item["evidence"]) + '</td><td>'
        + html.escape(item["limitation"]) + '</td></tr>'
        for item in data["readiness"]
    )
    readiness_start = content.index('<section class="section-card" id="readiness"')
    rows_start = content.index('<tbody>', readiness_start) + len('<tbody>')
    rows_end = content.index('</tbody>', rows_start)
    content = content[:rows_start] + readiness_rows + content[rows_end:]
    content = content.replace("__POSE_SUMMARY__", html.escape(pose["summary"]))
    tracking = next(stage for stage in data["stages"] if stage["id"] == "10")
    content = content.replace("__TRACKING_STATUS__", html.escape(tracking["status"]))
    content = content.replace("__TRACKING_SUMMARY__", html.escape(tracking["summary"]))
    content = content.replace("__TRACKING_TEST_REVIEW__", build_tracking_review(data["tracking_test_review"], data["ball_detection_coverage"]["sessions"]))
    content = content.replace("__BALL_DETECTION_COVERAGE__", build_ball_detection_coverage(data["ball_detection_coverage"]))
    content = content.replace("__CONTACT_EVENT_REVIEW__", build_contact_review(data["contact_event_review"]))
    content = content.replace("__WALL_EVENT_REVIEW__", build_wall_review(data["wall_event_review"]))
    content = content.replace("__FRAME_EVIDENCE_GALLERY__", build_frame_evidence_gallery(data["frame_evidence_gallery"]))
    content = content.replace("__REFERENCE_PAIRING__", build_pairing_section(ROOT, data["reference_pairing"]))
    content = content.replace("</body>", "<script>" + PAIRING_JS + "</script>\n</body>", 1)
    content = content.replace("</body>", "<script>" + REPORT_IMAGE_ZOOM_JS + "</script>\n</body>", 1)
    content = content.replace("__EVENT_DETECTION_FLOW__", build_event_detection_flow(data["ball_tracking_methodology"]["event_detection_flow"]))
    content = content.replace("</style>", TRACKING_REVIEW_CSS + PAIRING_CSS + "\n</style>", 1)
    OUT_PATH.parent.mkdir(parents=True, exist_ok=True)
    with open(OUT_PATH, "w", encoding="utf-8") as f:
        f.write(content)
    print(f"Successfully generated updated {OUT_PATH} ({len(content.encode('utf-8'))} bytes)")

if __name__ == "__main__":
    main()
