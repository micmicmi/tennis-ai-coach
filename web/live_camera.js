/* Live Camera & Live Video Coaching mode (Stage 31B+): WebSocket stream with source toggle, exact wall calibration, and Backpressure. */
(() => {
  'use strict';

  const $ = (sel) => document.querySelector(sel);
  const POSE_LINKS = [
    [11, 12], [11, 23], [12, 24], [23, 24],
    [11, 13], [13, 15], [12, 14], [14, 16],
    [23, 25], [25, 27], [24, 26], [26, 28],
  ];

  const I18N = {
    he: {
      launchBtn: 'מצלמת אימון חיה (Beta)',
      badge: 'מצלמת אימון חיה · Beta',
      title: 'אימון מול קיר בזמן אמת',
      closeAria: 'סגירת מצלמת אימון חיה',
      fullscreenEnter: 'הגדלה למסך מלא',
      fullscreenExit: 'יציאה ממסך מלא',
      modeCamera: 'מצלמה חיה',
      modeVideo: 'סרטון לניתוח חי',
      handLabel: 'יד חובטת',
      handRight: 'יד ימין (Right)',
      handLeft: 'יד שמאל (Left)',
      distLabel: 'מרחק מהקיר (מ׳)',
      openCam: 'פתיחת מצלמה',
      closeCam: 'כיבוי מצלמה',
      pickVideo: 'בחירת סרטון לניתוח חי',
      changeVideo: 'החלפת סרטון',
      scrubLabel: 'בחירת פריים לכיול',
      resetCal: 'איפוס קיר',
      undoCal: '↶ בטל פינה',
      startLive: '▶ התחל אימון חי',
      replayLive: '↻ נתח שוב',
      stopLive: '⏹ סיום אימון',
      settingsChip: (hand, dist) => `${hand === 'left' ? 'יד שמאל' : 'יד ימין'} · ${dist} מ׳`,
      settingsTitle: 'הגדרות אימון',
      summaryDone: 'האימון הסתיים — הסיכום מוכן.',
      placeholderCam: 'לחצו על "פתיחת מצלמה" וסמנו 4 פינות של אזור הקיר לפי הסדר.',
      placeholderVideo: 'בחרו סרטון מהמכשיר, סמנו 4 פינות של אזור הקיר ולחצו "התחל אימון חי".',
      waitingCam: 'ממתין לפתיחת מצלמה.',
      waitingVideo: 'ממתין לבחירת סרטון לניתוח חי.',
      camDenied: 'לא התקבלה הרשאת מצלמה בדפדפן או שלא נמצאה מצלמה פעילה.',
      videoError: 'לא ניתן לטעון את קובץ הווידאו בדפדפן.',
      cornerNames: ['שמאל־עליון', 'ימין־עליון', 'ימין־תחתון', 'שמאל־תחתון'],
      markPoints: (n) => {
        const names = ['שמאל־עליון', 'ימין־עליון', 'ימין־תחתון', 'שמאל־תחתון'];
        return n < 4
          ? `לחצו על פינת קיר ${n + 1} מתוך 4 (${names[n]}).`
          : 'אזור הקיר סומן ואומת (4/4). לחצו על "התחל אימון חי".';
      },
      calCrossed: 'הנקודות חוצות או אינן קמורות. לחצו "איפוס קיר" וסמנו לפי הסדר: שמאל־עליון ← ימין־עליון ← ימין־תחתון ← שמאל־תחתון.',
      calTooSmall: 'אזור הקיר שסומן קטן מדי. לחצו "איפוס קיר" ובחרו פינות רחוקות יותר.',
      calFlipped: 'סדר הפינות הפוך (הפינות העליונות נמוכות מהתחתונות). לחצו "איפוס קיר" והתחילו משמאל־עליון.',
      connecting: 'מתחבר לשרת הניתוח…',
      uploadingVideo: 'מעלה סרטון לניתוח מדויק פריים־אחר־פריים…',
      uploadFailed: 'העלאת הסרטון נכשלה.',
      streamingCam: 'אימון חי פעיל — בקרת עומס אוטומטית (Backpressure) פעילה.',
      streamingVideo: (t, dur) => `ניתוח סרטון חי פעיל (${t} / ${dur}) — הזרמה פריים־אחר־פריים.`,
      streamingServerVideo: (cur, tot, t, dur, fps) =>
        `ניתוח סרטון חי מדויק (${t} / ${dur}) · פריים ${cur}/${tot || '?'} · ${fps} FPS`,
      videoDone: 'הסרטון הסתיים — מפיק סיכום אימון…',
      wsError: 'שגיאת חיבור בשרת המצלמה החיה.',
      hudShots: (s) => `חבטות: ${s.total_strokes || 0} (FH ${s.forehands || 0} / BH ${s.backhands || 0})`,
      hudWalls: (s) => {
        const paired = s.paired_wall_impacts || 0;
        const detected = s.detected_wall_impacts || 0;
        return detected > paired ? `קיר: ${paired} (זוהו ${detected})` : `קיר: ${paired}`;
      },
      hudSpeed: (s) => s.peak_ball_speed_kmh ? `שיא: ${Math.round(s.peak_ball_speed_kmh)} קמ״ש` : 'שיא: —',
      summaryTitle: 'סיכום האימון החי',
      summaryToggleHint: 'פירוט דגשים',
      downloadRec: 'הורדת הקלטת האימון (לניתוח עומק)',
    },
    en: {
      launchBtn: 'Live Camera Coach (Beta)',
      badge: 'Live Camera · Beta',
      title: 'Real-Time Wall Practice',
      closeAria: 'Close live camera coach',
      fullscreenEnter: 'Expand to fullscreen',
      fullscreenExit: 'Exit fullscreen',
      modeCamera: 'Live Camera',
      modeVideo: 'Video Live Analysis',
      handLabel: 'Dominant hand',
      handRight: 'Right-handed',
      handLeft: 'Left-handed',
      distLabel: 'Distance from wall (m)',
      openCam: 'Open Camera',
      closeCam: 'Stop Camera',
      pickVideo: 'Choose Video for Live Analysis',
      changeVideo: 'Change Video',
      scrubLabel: 'Calibration frame',
      resetCal: 'Reset Wall',
      undoCal: '↶ Undo Corner',
      startLive: '▶ Start Live Coaching',
      replayLive: '↻ Analyze Again',
      stopLive: '⏹ End Session',
      settingsChip: (hand, dist) => `${hand === 'left' ? 'Left' : 'Right'} · ${dist}m`,
      settingsTitle: 'Session settings',
      summaryDone: 'Session complete — summary ready.',
      placeholderCam: 'Click "Open Camera" and mark the 4 wall corners in order.',
      placeholderVideo: 'Choose a video file, mark the 4 wall corners, and click "Start Live Coaching".',
      waitingCam: 'Waiting for camera stream.',
      waitingVideo: 'Waiting for a video file to analyze live.',
      camDenied: 'Camera permission was denied or no camera device was found.',
      videoError: 'Could not load this video file in the browser.',
      cornerNames: ['Top-Left', 'Top-Right', 'Bottom-Right', 'Bottom-Left'],
      markPoints: (n) => {
        const names = ['Top-Left', 'Top-Right', 'Bottom-Right', 'Bottom-Left'];
        return n < 4
          ? `Click wall corner ${n + 1} of 4 (${names[n]}).`
          : 'Wall calibrated & verified (4/4). Click "Start Live Coaching".';
      },
      calCrossed: 'Corners cross or are not convex. Click "Reset Wall" and mark in order: Top-Left → Top-Right → Bottom-Right → Bottom-Left.',
      calTooSmall: 'Selected wall area is too small. Click "Reset Wall" and mark wider corners.',
      calFlipped: 'Corner order is upside-down (top corners are below bottom corners). Click "Reset Wall" and start from Top-Left.',
      connecting: 'Connecting to live coaching server…',
      uploadingVideo: 'Uploading video for frame-exact live analysis…',
      uploadFailed: 'Video upload failed.',
      streamingCam: 'Live coaching active — automatic Backpressure enabled.',
      streamingVideo: (t, dur) => `Live video analysis active (${t} / ${dur}) — frame-by-frame stream.`,
      streamingServerVideo: (cur, tot, t, dur, fps) =>
        `Exact live video analysis (${t} / ${dur}) · frame ${cur}/${tot || '?'} · ${fps} FPS`,
      videoDone: 'Video finished — finalizing session summary…',
      wsError: 'Live session WebSocket error.',
      hudShots: (s) => `Strokes: ${s.total_strokes || 0} (FH ${s.forehands || 0} / BH ${s.backhands || 0})`,
      hudWalls: (s) => {
        const paired = s.paired_wall_impacts || 0;
        const detected = s.detected_wall_impacts || 0;
        return detected > paired ? `Walls: ${paired} (${detected} raw)` : `Walls: ${paired}`;
      },
      hudSpeed: (s) => s.peak_ball_speed_kmh ? `Peak: ${Math.round(s.peak_ball_speed_kmh)} km/h` : 'Peak: —',
      summaryTitle: 'Live Session Summary',
      summaryToggleHint: 'Insights',
      downloadRec: 'Download Session Recording',
    },
  };

  function getLang() {
    return document.documentElement?.lang?.toLowerCase().startsWith('en') ? 'en' : 'he';
  }
  function L() {
    return I18N[getLang()];
  }

  function formatSec(sec) {
    const s = Math.max(0, Number(sec) || 0);
    const mins = Math.floor(s / 60);
    const rem = (s % 60).toFixed(1).padStart(4, '0');
    return `${mins}:${rem}`;
  }

  const state = {
    sourceMode: 'camera', // 'camera' | 'video'
    stream: null,
    videoFile: null,
    videoUploadId: null,
    videoUploadPromise: null,
    videoUploadKey: null,
    videoObjectUrl: null,
    videoReady: false,
    videoStepTime: 0,
    lastVideoTime: -1,
    serverVideoStream: false,
    nativeWidth: 0,
    nativeHeight: 0,
    totalFrames: 0,
    serverPreviewBitmap: null,
    pendingBitmapPromise: null,
    uploadAbortController: null,
    ws: null,
    running: false,
    hasSessionResults: false,
    inFlight: false,
    points: [],
    calValid: false,
    wallInverseMatrix: null,
    shotsByFrame: new Map(),
    unpairedWalls: [],
    ballTrail: [],
    frameIndex: 0,
    fps: 30,
    fpsEst: 0,
    rttEmaMs: 70,
    lastSendAt: 0,
    lastResult: null,
    capCanvas: null,
    capCtx: null,
    dispCanvas: null,
    dispCtx: null,
    dashObserver: null,
    stageObserver: null,
    recorder: null,
    recChunks: [],
    recBlobUrl: null,
    recExt: 'webm',
  };

  function hasActiveSource() {
    return state.sourceMode === 'camera' ? !!state.stream : state.videoReady;
  }

  function computeUnitSquareToQuad(pts) {
    if (!Array.isArray(pts) || pts.length !== 4) return null;
    const [x0, y0] = pts[0];
    const [x1, y1] = pts[1];
    const [x2, y2] = pts[2];
    const [x3, y3] = pts[3];
    const dx1 = x1 - x2;
    const dx2 = x3 - x2;
    const sx = x0 - x1 + x2 - x3;
    const dy1 = y1 - y2;
    const dy2 = y3 - y2;
    const sy = y0 - y1 + y2 - y3;
    const det = dx1 * dy2 - dx2 * dy1;
    if (!Number.isFinite(det) || Math.abs(det) < 1e-9) return null;
    const g = (sx * dy2 - dx2 * sy) / det;
    const h = (dx1 * sy - sx * dy1) / det;
    return [
      [x1 - x0 + g * x1, x3 - x0 + h * x3, x0],
      [y1 - y0 + g * y1, y3 - y0 + h * y3, y0],
      [g, h, 1],
    ];
  }

  function validateWallPoints(points, width, height) {
    const t = L();
    if (!Array.isArray(points) || points.length !== 4) {
      return { ok: false, reason: null };
    }
    const crosses = [];
    let area2 = 0;
    let shortestEdge = Infinity;
    for (let i = 0; i < 4; i++) {
      const p0 = points[i];
      const p1 = points[(i + 1) % 4];
      const p2 = points[(i + 2) % 4];
      const e1x = p1[0] - p0[0];
      const e1y = p1[1] - p0[1];
      const e2x = p2[0] - p1[0];
      const e2y = p2[1] - p1[1];
      crosses.push(e1x * e2y - e1y * e2x);
      area2 += p0[0] * p1[1] - p0[1] * p1[0];
      shortestEdge = Math.min(shortestEdge, Math.hypot(e1x, e1y));
    }
    const allPos = crosses.every((c) => c > 1e-4);
    const allNeg = crosses.every((c) => c < -1e-4);
    if (!allPos && !allNeg) {
      return { ok: false, reason: t.calCrossed };
    }
    const area = Math.abs(area2) * 0.5;
    const coverage = area / Math.max(1, width * height);
    if (coverage < 0.015 || shortestEdge < Math.min(width, height) * 0.08) {
      return { ok: false, reason: t.calTooSmall };
    }
    const topMidY = 0.5 * (points[0][1] + points[1][1]);
    const botMidY = 0.5 * (points[2][1] + points[3][1]);
    if (topMidY >= botMidY) {
      return { ok: false, reason: t.calFlipped };
    }
    return { ok: true, reason: null };
  }

  function syncMediaBoxSize() {
    const stage = $('#live-cam-stage');
    const box = $('#live-cam-media-box');
    const canvas = $('#live-cam-canvas');
    if (!stage || !box || !canvas || !hasActiveSource()) return;
    const sw = stage.clientWidth;
    const sh = stage.clientHeight;
    if (!sw || !sh || !canvas.width || !canvas.height) return;
    const scale = Math.min(sw / canvas.width, sh / canvas.height);
    const fitW = Math.max(1, Math.round(canvas.width * scale));
    const fitH = Math.max(1, Math.round(canvas.height * scale));
    box.style.width = `${fitW}px`;
    box.style.height = `${fitH}px`;
  }

  function waitForVideoDimensions(video) {
    return new Promise((resolve, reject) => {
      if (video.videoWidth > 0 && video.videoHeight > 0) {
        resolve({ width: video.videoWidth, height: video.videoHeight });
        return;
      }
      let done = false;
      const cleanup = () => {
        video.removeEventListener('loadedmetadata', onReady);
        video.removeEventListener('loadeddata', onReady);
        video.removeEventListener('error', onErr);
      };
      const onReady = () => {
        if (done) return;
        if (video.videoWidth > 0 && video.videoHeight > 0) {
          done = true;
          cleanup();
          resolve({ width: video.videoWidth, height: video.videoHeight });
        }
      };
      const onErr = () => {
        if (done) return;
        done = true;
        cleanup();
        reject(new Error('video metadata failed'));
      };
      video.addEventListener('loadedmetadata', onReady);
      video.addEventListener('loadeddata', onReady);
      video.addEventListener('error', onErr);
      setTimeout(() => {
        if (done) return;
        done = true;
        cleanup();
        if (video.videoWidth > 0 && video.videoHeight > 0) {
          resolve({ width: video.videoWidth, height: video.videoHeight });
        } else {
          resolve({ width: 640, height: 480 });
        }
      }, 2500);
    });
  }

  function configureCanvasForVideo(vw, vh) {
    const maxSide = 1280;
    const longSide = Math.max(vw, vh);
    const scale = longSide > maxSide ? maxSide / longSide : 1;
    const canvas = $('#live-cam-canvas');
    canvas.width = Math.max(64, Math.round(vw * scale));
    canvas.height = Math.max(64, Math.round(vh * scale));
    syncMediaBoxSize();
  }

  function updateSettingsChip() {
    const chip = $('#live-settings-chip');
    if (!chip) return;
    const hand = $('#live-handedness')?.value || 'right';
    const dist = Number($('#live-wall-distance')?.value || 3.0).toFixed(1);
    chip.textContent = L().settingsChip(hand, dist);
  }

  function closeSettingsPopover() {
    const pop = $('#live-settings-popover');
    const btn = $('#live-settings-btn');
    if (pop) pop.hidden = true;
    if (btn) btn.setAttribute('aria-expanded', 'false');
  }

  function applyLabels() {
    const t = L();
    const launchLbl = $('.hero-live-label');
    if (launchLbl) launchLbl.textContent = t.launchBtn;
    const badge = $('#live-cam-badge');
    if (badge) badge.textContent = t.badge;
    const title = $('#live-cam-title');
    if (title) title.textContent = t.title;
    const closeBtn = $('#close-live-cam-dialog');
    if (closeBtn) closeBtn.setAttribute('aria-label', t.closeAria);
    const modeCamBtn = $('#live-mode-camera-btn');
    if (modeCamBtn) modeCamBtn.textContent = t.modeCamera;
    const modeVidBtn = $('#live-mode-video-btn');
    if (modeVidBtn) modeVidBtn.textContent = t.modeVideo;
    const handLbl = $('#live-hand-label');
    if (handLbl) handLbl.textContent = t.handLabel;
    const handSel = $('#live-handedness');
    if (handSel && handSel.options.length >= 2) {
      handSel.options[0].textContent = t.handRight;
      handSel.options[1].textContent = t.handLeft;
    }
    const distLbl = $('#live-dist-label');
    if (distLbl) distLbl.textContent = t.distLabel;
    const openBtn = $('#live-open-cam-btn');
    if (openBtn) openBtn.textContent = state.stream ? t.closeCam : t.openCam;
    const pickVidLbl = $('#live-pick-video-label');
    if (pickVidLbl) pickVidLbl.textContent = state.videoReady ? t.changeVideo : t.pickVideo;
    const scrubTxt = $('#live-scrub-text');
    if (scrubTxt) scrubTxt.textContent = t.scrubLabel;
    const resetBtn = $('#live-reset-cal-btn');
    if (resetBtn) resetBtn.textContent = t.resetCal;
    const undoBtn = $('#live-undo-cal-btn');
    if (undoBtn) undoBtn.textContent = t.undoCal;
    const setBtn = $('#live-settings-btn');
    if (setBtn) setBtn.title = t.settingsTitle;
    updateSettingsChip();
    const startBtn = $('#live-start-stop-btn');
    if (startBtn) startBtn.textContent = state.running ? t.stopLive : t.startLive;
    const ph = $('#live-cam-placeholder');
    if (ph) ph.textContent = state.sourceMode === 'video' ? t.placeholderVideo : t.placeholderCam;
  }

  function updateButtons() {
    const openBtn = $('#live-open-cam-btn');
    const pickVidWrap = $('#live-pick-video-wrap');
    const scrubRow = $('#live-video-scrub-row');
    const undoBtn = $('#live-undo-cal-btn');
    const resetBtn = $('#live-reset-cal-btn');
    const startBtn = $('#live-start-stop-btn');
    const setBtn = $('#live-settings-btn');
    const calDots = $('#live-cal-dots');
    const statusDot = $('#live-status-dot');
    const ph = $('#live-cam-placeholder');
    const emptyBox = $('#live-cam-empty');
    const mediaBox = $('#live-cam-media-box');
    const modeCamBtn = $('#live-mode-camera-btn');
    const modeVidBtn = $('#live-mode-video-btn');
    const t = L();
    const active = hasActiveSource();
    const summaryBox = $('#live-cam-summary');
    const summaryShown = !!(summaryBox && !summaryBox.hidden);

    if (modeCamBtn) {
      modeCamBtn.classList.toggle('is-active', state.sourceMode === 'camera');
      modeCamBtn.setAttribute('aria-selected', String(state.sourceMode === 'camera'));
      modeCamBtn.disabled = state.running;
    }
    if (modeVidBtn) {
      modeVidBtn.classList.toggle('is-active', state.sourceMode === 'video');
      modeVidBtn.setAttribute('aria-selected', String(state.sourceMode === 'video'));
      modeVidBtn.disabled = state.running;
    }
    if (setBtn) {
      setBtn.disabled = state.running;
      if (state.running) closeSettingsPopover();
    }

    // Contextual source button: prominent primary when no source loaded, subtle secondary when loaded, hidden while running
    if (openBtn) {
      openBtn.hidden = state.sourceMode !== 'camera' || state.running;
      openBtn.textContent = state.stream ? t.closeCam : t.openCam;
      openBtn.classList.toggle('primary', !state.stream);
      openBtn.classList.toggle('secondary', !!state.stream);
    }
    if (pickVidWrap) {
      pickVidWrap.hidden = state.sourceMode !== 'video' || state.running;
      pickVidWrap.classList.toggle('primary', !state.videoReady);
      pickVidWrap.classList.toggle('secondary', state.videoReady);
      const fileInput = $('#live-video-file');
      if (fileInput) fileInput.disabled = state.running;
    }
    const pickVidLbl = $('#live-pick-video-label');
    if (pickVidLbl) pickVidLbl.textContent = state.videoReady ? t.changeVideo : t.pickVideo;

    if (scrubRow) {
      scrubRow.hidden = !(state.sourceMode === 'video' && state.videoReady && !state.running && !summaryShown);
    }

    // Contextual calibration controls: only shown when source is loaded, not running, and at least 1 corner is placed
    const showCalActions = active && !state.running && state.points.length > 0;
    if (undoBtn) {
      undoBtn.hidden = !showCalActions || state.points.length === 4 && summaryShown;
    }
    if (resetBtn) {
      resetBtn.hidden = !showCalActions;
      resetBtn.disabled = !showCalActions;
    }

    // 4-dot calibration progress indicator
    if (calDots) {
      const showDots = active && !state.running && !summaryShown;
      calDots.hidden = !showDots;
      if (showDots) {
        const dots = calDots.querySelectorAll('.cal-dot');
        dots.forEach((dot, i) => {
          dot.classList.toggle('is-filled', i < state.points.length);
          dot.classList.toggle('is-valid', state.calValid);
        });
      }
    }

    // Primary Start / Stop / Replay button: only shown once calibrated (or while running)
    if (startBtn) {
      const canStart = active && state.calValid && state.points.length === 4;
      startBtn.hidden = !state.running && !canStart;
      startBtn.disabled = !state.running && !canStart;
      startBtn.classList.toggle('is-stop', state.running);
      if (state.running) {
        startBtn.textContent = t.stopLive;
      } else if (summaryShown && state.sourceMode === 'video') {
        startBtn.textContent = t.replayLive;
      } else {
        startBtn.textContent = t.startLive;
      }
    }

    if (statusDot) {
      statusDot.classList.toggle('is-live', state.running);
    }

    if (mediaBox) mediaBox.hidden = !active;
    if (emptyBox) emptyBox.hidden = active;
    if (ph) {
      ph.hidden = active;
      ph.textContent = state.sourceMode === 'video' ? t.placeholderVideo : t.placeholderCam;
    }
    const stage = $('#live-cam-stage');
    if (stage) stage.classList.toggle('is-running', state.running);
  }

  function setStatus(text, isErr = false) {
    const el = $('#live-cam-status');
    if (!el) return;
    el.textContent = text;
    el.classList.toggle('error', !!isErr);
  }

  function drawOverlay() {
    const canvas = $('#live-cam-canvas');
    if (!canvas) return;
    const ctx = canvas.getContext('2d');
    if (!ctx) return;
    ctx.clearRect(0, 0, canvas.width, canvas.height);

    const showAnalysisOverlay = state.running || state.hasSessionResults;

    // During active streaming (or final summary), draw the exact synced frame (0-frame lag)
    if (showAnalysisOverlay && state.serverVideoStream && state.serverPreviewBitmap) {
      ctx.drawImage(state.serverPreviewBitmap, 0, 0, canvas.width, canvas.height);
    } else if (state.running && state.dispCanvas && state.dispCanvas.width === canvas.width) {
      ctx.drawImage(state.dispCanvas, 0, 0, canvas.width, canvas.height);
    }

    // Draw wall calibration polygon/points only during calibration (before live session starts)
    if (!showAnalysisOverlay && state.points.length > 0) {
      ctx.save();
      const strokeColor =
        state.points.length < 4 ? '#f59e0b' : (state.calValid ? '#10b981' : '#ef4444');
      ctx.strokeStyle = strokeColor;
      ctx.lineWidth = Math.max(2.5, canvas.width * 0.0035);
      ctx.beginPath();
      state.points.forEach(([x, y], i) => {
        if (i === 0) ctx.moveTo(x, y);
        else ctx.lineTo(x, y);
      });
      if (state.points.length === 4) {
        ctx.closePath();
        ctx.fillStyle = state.calValid
          ? 'rgba(16, 185, 129, 0.10)'
          : 'rgba(239, 68, 68, 0.14)';
        ctx.fill();
      }
      ctx.stroke();
      const dotR = Math.max(6, Math.round(canvas.width * 0.009));
      state.points.forEach(([x, y], i) => {
        ctx.beginPath();
        ctx.arc(x, y, dotR, 0, Math.PI * 2);
        ctx.fillStyle = strokeColor;
        ctx.fill();
        ctx.strokeStyle = '#ffffff';
        ctx.lineWidth = 2;
        ctx.stroke();
        ctx.fillStyle = '#ffffff';
        ctx.font = `bold ${Math.max(11, Math.round(dotR * 1.5))}px sans-serif`;
        ctx.fillText(String(i + 1), x + dotR + 4, y - 4);
      });
      ctx.restore();
    }

    // Never draw impact markers, ball trail, or pose skeleton during wall calibration
    if (!showAnalysisOverlay) return;

    // Draw wall impact markers directly on the calibrated wall in the video (matching canvas_player.js)
    const inv = state.points.length === 4
      ? computeUnitSquareToQuad(state.points)
      : state.wallInverseMatrix;
    const cp = window.TennisCanvasPlayer;
    if (inv && cp?.wallToImage && cp?.computeFrameDashboardState) {
      const shots = Array.from(state.shotsByFrame.values()).sort(
        (a, b) => (a.contact_frame || 0) - (b.contact_frame || 0)
      );
      const dashState = cp.computeFrameDashboardState(shots, state.unpairedWalls, state.frameIndex);
      const pulseFrames = Number(cp.IMPACT_PULSE_FRAMES) || 14;
      const strokePalette = ['#10b981', '#38bdf8', '#f59e0b', '#a855f7', '#ec4899'];
      const drawPulse = (cx, cy, baseR, maxAdd, age, color) => {
        if (age < 0 || age > pulseFrames) return;
        const frac = age / pulseFrames;
        ctx.save();
        ctx.globalAlpha = Math.max(0, 1 - frac);
        ctx.strokeStyle = color;
        ctx.lineWidth = 2;
        ctx.beginPath();
        ctx.arc(cx, cy, baseR + maxAdd * frac, 0, Math.PI * 2);
        ctx.stroke();
        ctx.restore();
      };
      const dispRect = canvas.getBoundingClientRect();
      const markerScale = dispRect.width > 0
        ? Math.max(1, canvas.width / dispRect.width)
        : Math.max(1, canvas.width / 320);
      for (const u of dashState.visibleUnpaired || []) {
        const imgPt = cp.wallToImage(inv, u.wall_uv[0], u.wall_uv[1]);
        if (!imgPt) continue;
        const [cx, cy] = imgPt;
        const age = state.frameIndex - u.wall_frame;
        drawPulse(cx, cy, 5.5 * markerScale, 10 * markerScale, age, '#94a3b8');
        ctx.save();
        ctx.fillStyle = '#0f172a';
        ctx.strokeStyle = '#94a3b8';
        ctx.lineWidth = 1.6 * markerScale;
        ctx.beginPath();
        ctx.arc(cx, cy, 5.5 * markerScale, 0, Math.PI * 2);
        ctx.fill();
        ctx.stroke();
        ctx.fillStyle = '#94a3b8';
        ctx.beginPath();
        ctx.arc(cx, cy, 2 * markerScale, 0, Math.PI * 2);
        ctx.fill();
        ctx.restore();
      }
      for (let i = 0; i < (dashState.impacted || []).length; i++) {
        const s = dashState.impacted[i];
        if (typeof s.wall_x !== 'number' || typeof s.wall_y !== 'number') continue;
        const imgPt = cp.wallToImage(inv, s.wall_x, s.wall_y);
        if (!imgPt) continue;
        const [cx, cy] = imgPt;
        const sid = Number(s.stroke_id || i + 1);
        const color = strokePalette[(sid - 1) % strokePalette.length];
        const age = state.frameIndex - s.wall_impact_frame;
        drawPulse(cx, cy, 9 * markerScale, 12 * markerScale, age, color);
        ctx.save();
        ctx.fillStyle = '#0f172a';
        ctx.strokeStyle = color;
        ctx.lineWidth = 2 * markerScale;
        ctx.beginPath();
        ctx.arc(cx, cy, 9.5 * markerScale, 0, Math.PI * 2);
        ctx.fill();
        ctx.stroke();
        ctx.fillStyle = '#f8fafc';
        ctx.font = `700 ${Math.round(9.5 * markerScale)}px system-ui, sans-serif`;
        ctx.textAlign = 'center';
        ctx.textBaseline = 'middle';
        ctx.fillText(String(sid), cx, cy);
        ctx.restore();
      }
    }

    const res = state.lastResult;
    if (!res) return;

    // Draw clean emerald ball trail + hollow circle (no bounding boxes on ball/racket/player)
    if (state.ballTrail.length > 0) {
      const dispRect2 = canvas.getBoundingClientRect();
      const trailScale = dispRect2.width > 0
        ? Math.max(1, canvas.width / dispRect2.width)
        : Math.max(1, canvas.width / 320);
      ctx.save();
      ctx.strokeStyle = '#10b981';
      ctx.lineWidth = 2 * trailScale;
      if (state.ballTrail.length > 1) {
        ctx.beginPath();
        state.ballTrail.forEach(([bx, by], i) => {
          if (i === 0) ctx.moveTo(bx, by);
          else ctx.lineTo(bx, by);
        });
        ctx.stroke();
      }
      const [lx, ly] = state.ballTrail[state.ballTrail.length - 1];
      ctx.beginPath();
      ctx.arc(lx, ly, 5.5 * trailScale, 0, Math.PI * 2);
      ctx.stroke();
      ctx.restore();
    }

    // Draw compact pose skeleton
    const pose = res.pose;
    if (Array.isArray(pose) && pose.length >= 29) {
      ctx.save();
      ctx.strokeStyle = '#34d399';
      ctx.lineWidth = 2.5;
      POSE_LINKS.forEach(([a, b]) => {
        const pa = pose[a];
        const pb = pose[b];
        if (!pa || !pb || pa[2] <= 0 || pb[2] <= 0) return;
        ctx.beginPath();
        ctx.moveTo(pa[0] * canvas.width, pa[1] * canvas.height);
        ctx.lineTo(pb[0] * canvas.width, pb[1] * canvas.height);
        ctx.stroke();
      });
      ctx.fillStyle = '#ffffff';
      [11, 12, 13, 14, 15, 16, 23, 24, 25, 26, 27, 28].forEach((idx) => {
        const p = pose[idx];
        if (!p || p[2] <= 0) return;
        ctx.beginPath();
        ctx.arc(p[0] * canvas.width, p[1] * canvas.height, 3.5, 0, Math.PI * 2);
        ctx.fill();
      });
      ctx.restore();
    }
  }

  function drawLiveDashboard() {
    const canvas = $('#live-cam-dashboard-canvas');
    const cp = window.TennisCanvasPlayer;
    if (!canvas || !cp?.drawDashboardCanvas || !cp?.computeFrameDashboardState) return;
    if (typeof cp.syncCanvasBacking === 'function') cp.syncCanvasBacking(canvas);
    const shots = Array.from(state.shotsByFrame.values()).sort(
      (a, b) => (a.contact_frame || 0) - (b.contact_frame || 0)
    );
    const dashState = cp.computeFrameDashboardState(shots, state.unpairedWalls, state.frameIndex);
    const footer = state.running
      ? (state.serverVideoStream && state.totalFrames > 0
          ? `frame ${state.frameIndex} / ${state.totalFrames} · ${state.fpsEst || 0} FPS`
          : `live frame ${state.frameIndex} · ${state.fpsEst || 0} FPS`)
      : `live frame ${state.frameIndex}`;
    cp.drawDashboardCanvas({
      canvas,
      dashState,
      frameIndex: state.frameIndex,
      fps: state.fps,
      totalFrames: Math.max(state.totalFrames || 0, state.frameIndex + 1, 1),
      footerText: footer,
    });
  }

  function applyLiveEventsToDashboard(events) {
    if (!Array.isArray(events) || !events.length) return;
    for (const ev of events) {
      if (ev.action === 'removed') {
        state.shotsByFrame.delete(ev.contact_frame);
      } else if (ev.shot) {
        state.shotsByFrame.set(ev.contact_frame, ev.shot);
      }
    }
  }

  function updateHud(res) {
    const t = L();
    const s = res.summary || {};
    const fpsEl = $('#live-hud-fps');
    const shotsEl = $('#live-hud-shots');
    const wallsEl = $('#live-hud-walls');
    const speedEl = $('#live-hud-speed');
    const cueEl = $('#live-hud-cue');
    if (fpsEl) fpsEl.textContent = `${res.fps_est || 0} FPS (${res.inference_ms || 0}ms)`;
    if (shotsEl) shotsEl.textContent = t.hudShots(s);
    if (wallsEl) wallsEl.textContent = t.hudWalls(s);
    if (speedEl) speedEl.textContent = t.hudSpeed(s);
    if (cueEl) {
      cueEl.textContent = res.sequence_cue || '';
      cueEl.hidden = !res.sequence_cue;
    }
  }

  function captureAndSendCurrentVideoFrame() {
    if (!state.running || !state.ws || state.ws.readyState !== WebSocket.OPEN) {
      state.inFlight = false;
      return;
    }
    const video = $('#live-cam-video');
    const canvas = $('#live-cam-canvas');
    if (!video || !canvas || video.readyState < 2 || !video.videoWidth) {
      state.inFlight = false;
      requestAnimationFrame(sendNextFrame);
      return;
    }
    if (!state.capCanvas) {
      state.capCanvas = document.createElement('canvas');
      state.capCtx = state.capCanvas.getContext('2d');
    }
    state.capCanvas.width = canvas.width;
    state.capCanvas.height = canvas.height;
    state.capCtx.drawImage(video, 0, 0, canvas.width, canvas.height);
    if (!state.dispCanvas) {
      state.dispCanvas = document.createElement('canvas');
      state.dispCtx = state.dispCanvas.getContext('2d');
    }
    state.dispCanvas.width = canvas.width;
    state.dispCanvas.height = canvas.height;
    state.dispCtx.drawImage(state.capCanvas, 0, 0);
    if (state.sourceMode === 'video') {
      state.lastVideoTime = video.currentTime;
    }
    state.lastSendAt = performance.now();

    state.capCanvas.toBlob((blob) => {
      if (!blob || !state.running || !state.ws || state.ws.readyState !== WebSocket.OPEN) {
        state.inFlight = false;
        return;
      }
      blob.arrayBuffer().then((buf) => {
        if (state.running && state.ws && state.ws.readyState === WebSocket.OPEN) {
          state.ws.send(buf);
        } else {
          state.inFlight = false;
        }
      }).catch(() => {
        state.inFlight = false;
      });
    }, 'image/jpeg', 0.80);
  }

  function sendNextFrame() {
    if (!state.running || state.inFlight || !state.ws || state.ws.readyState !== WebSocket.OPEN) {
      return;
    }
    const video = $('#live-cam-video');
    if (!video || video.readyState < 2 || !video.videoWidth) {
      requestAnimationFrame(sendNextFrame);
      return;
    }

    if (state.sourceMode === 'video') {
      const dur = Number(video.duration) || 0;
      if (video.ended || (dur > 0 && video.currentTime >= dur - 0.02)) {
        setStatus(L().videoDone);
        stopLiveSession(true);
        return;
      }
      if (state.lastVideoTime >= 0 && Math.abs(video.currentTime - state.lastVideoTime) < 0.015) {
        if (typeof video.requestVideoFrameCallback === 'function') {
          video.requestVideoFrameCallback(() => sendNextFrame());
        } else {
          requestAnimationFrame(sendNextFrame);
        }
        return;
      }
      setStatus(L().streamingVideo(formatSec(video.currentTime), formatSec(dur)));
    }

    state.inFlight = true;
    captureAndSendCurrentVideoFrame();
  }

  function pickRecordingMimeType() {
    if (typeof MediaRecorder === 'undefined' || typeof MediaRecorder.isTypeSupported !== 'function') {
      return { mimeType: '', ext: 'webm' };
    }
    const candidates = [
      { mimeType: 'video/mp4;codecs=avc1', ext: 'mp4' },
      { mimeType: 'video/mp4', ext: 'mp4' },
      { mimeType: 'video/webm;codecs=vp9', ext: 'webm' },
      { mimeType: 'video/webm;codecs=vp8', ext: 'webm' },
      { mimeType: 'video/webm', ext: 'webm' },
    ];
    for (const c of candidates) {
      if (MediaRecorder.isTypeSupported(c.mimeType)) return c;
    }
    return { mimeType: '', ext: 'webm' };
  }

  function clearRecordingBlob() {
    if (state.recBlobUrl) {
      URL.revokeObjectURL(state.recBlobUrl);
      state.recBlobUrl = null;
    }
    state.recChunks = [];
  }

  function updateSummaryDownloadLink() {
    const link = $('#live-download-rec-btn');
    if (!link) return;
    if (state.recBlobUrl) {
      const stamp = new Date().toISOString().replace(/[-:T]/g, '').slice(0, 14);
      link.href = state.recBlobUrl;
      link.download = `tennis-live-${stamp}.${state.recExt || 'webm'}`;
      link.hidden = false;
    } else {
      link.hidden = true;
    }
  }

  function startSessionRecording() {
    clearRecordingBlob();
    if (state.sourceMode !== 'camera' || !state.stream || typeof MediaRecorder === 'undefined') {
      return;
    }
    try {
      const { mimeType, ext } = pickRecordingMimeType();
      state.recExt = ext;
      const opts = mimeType ? { mimeType } : undefined;
      const rec = new MediaRecorder(state.stream, opts);
      state.recChunks = [];
      rec.ondataavailable = (ev) => {
        if (ev.data && ev.data.size > 0) state.recChunks.push(ev.data);
      };
      rec.onstop = () => {
        if (state.recChunks.length > 0) {
          const blob = new Blob(state.recChunks, { type: mimeType || 'video/webm' });
          state.recBlobUrl = URL.createObjectURL(blob);
          updateSummaryDownloadLink();
        }
        state.recorder = null;
      };
      rec.start(1000);
      state.recorder = rec;
    } catch {
      state.recorder = null;
    }
  }

  function stopSessionRecording() {
    const rec = state.recorder;
    if (!rec) return;
    if (rec.state && rec.state !== 'inactive') {
      try { rec.stop(); } catch { state.recorder = null; }
    } else {
      state.recorder = null;
    }
  }

  const LIVE_UPLOAD_CACHE_KEY = 'tennis-live-upload-cache-v1';

  function getFileCacheKey(file) {
    if (!file) return null;
    return `${file.name || ''}:${file.size || 0}:${file.lastModified || 0}`;
  }

  function readCachedUploadMap() {
    try {
      const raw = sessionStorage.getItem(LIVE_UPLOAD_CACHE_KEY);
      const parsed = raw ? JSON.parse(raw) : {};
      return parsed && typeof parsed === 'object' ? parsed : {};
    } catch {
      return {};
    }
  }

  function writeCachedUploadEntry(key, meta) {
    if (!key || !meta?.upload_id) return;
    try {
      const map = readCachedUploadMap();
      map[key] = {
        upload_id: meta.upload_id,
        frame_width: Number(meta.frame_width) || 0,
        frame_height: Number(meta.frame_height) || 0,
        frame_count: Number(meta.frame_count) || 0,
        fps: Number(meta.fps) || 0,
      };
      // Keep at most the 5 most recent entries
      const keys = Object.keys(map);
      if (keys.length > 5) {
        delete map[keys[0]];
      }
      sessionStorage.setItem(LIVE_UPLOAD_CACHE_KEY, JSON.stringify(map));
    } catch { /* ignore storage errors */ }
  }

  function removeCachedUploadEntry(key) {
    if (!key) return;
    try {
      const map = readCachedUploadMap();
      if (key in map) {
        delete map[key];
        sessionStorage.setItem(LIVE_UPLOAD_CACHE_KEY, JSON.stringify(map));
      }
    } catch { /* ignore storage errors */ }
  }

  function clearServerPreview() {
    state.pendingBitmapPromise = null;
    if (state.serverPreviewBitmap) {
      try { state.serverPreviewBitmap.close(); } catch { /* noop */ }
      state.serverPreviewBitmap = null;
    }
  }

  function resetLiveAnalysisState() {
    clearServerPreview();
    state.serverVideoStream = false;
    state.hasSessionResults = false;
    state.wallInverseMatrix = null;
    state.shotsByFrame = new Map();
    state.unpairedWalls = [];
    state.ballTrail = [];
    state.frameIndex = 0;
    state.fpsEst = 0;
    state.lastResult = null;
    const summaryBox = $('#live-cam-summary');
    if (summaryBox) summaryBox.hidden = true;
    drawLiveDashboard();
  }

  function abortInFlightLiveUpload() {
    if (state.uploadAbortController) {
      try { state.uploadAbortController.abort(); } catch { /* noop */ }
      state.uploadAbortController = null;
    }
    state.videoUploadPromise = null;
  }

  function deleteUploadedLiveVideo() {
    abortInFlightLiveUpload();
    const prevKey = state.videoUploadKey;
    state.videoUploadKey = null;
    const id = state.videoUploadId;
    state.videoUploadId = null;
    if (prevKey) removeCachedUploadEntry(prevKey);
    if (id) {
      fetch(`/live-video/${encodeURIComponent(id)}`, { method: 'DELETE' }).catch(() => {});
    }
  }

  async function verifyCachedUploadOnServer(uploadId, signal) {
    if (!uploadId) return false;
    try {
      const resp = await fetch(`/live-video/${encodeURIComponent(uploadId)}`, {
        method: 'HEAD',
        cache: 'no-store',
        signal,
      });
      return resp.ok;
    } catch (err) {
      if (err?.name === 'AbortError') throw err;
      return false;
    }
  }

  function preloadLiveVideoUpload(file) {
    if (!file) return null;
    const key = getFileCacheKey(file);
    if (state.videoUploadKey === key && state.videoUploadPromise) {
      return state.videoUploadPromise;
    }
    if (state.videoUploadKey && state.videoUploadKey !== key) {
      deleteUploadedLiveVideo();
    } else {
      abortInFlightLiveUpload();
    }
    state.videoUploadKey = key;
    const ac = new AbortController();
    state.uploadAbortController = ac;

    const promise = (async () => {
      // 1. Check in-memory or sessionStorage cache and verify the file still exists on the server
      const cachedMeta = (state.videoUploadId
        ? {
            upload_id: state.videoUploadId,
            frame_width: state.nativeWidth,
            frame_height: state.nativeHeight,
            frame_count: state.totalFrames,
            fps: state.fps,
          }
        : readCachedUploadMap()[key]) || null;

      if (cachedMeta?.upload_id) {
        const exists = await verifyCachedUploadOnServer(cachedMeta.upload_id, ac.signal);
        if (state.videoUploadKey !== key) return null;
        if (exists) {
          state.uploadAbortController = null;
          state.videoUploadId = cachedMeta.upload_id;
          state.nativeWidth = Number(cachedMeta.frame_width) || state.nativeWidth;
          state.nativeHeight = Number(cachedMeta.frame_height) || state.nativeHeight;
          state.totalFrames = Number(cachedMeta.frame_count) || state.totalFrames;
          if (Number(cachedMeta.fps) > 0) state.fps = Number(cachedMeta.fps);
          return cachedMeta.upload_id;
        }
        state.videoUploadId = null;
        removeCachedUploadEntry(key);
      }

      // 2. Cache miss -> upload once to server Temp SSD cache
      const form = new FormData();
      form.append('video', file, file.name || 'video.mp4');
      const resp = await fetch('/live-video/upload', {
        method: 'POST',
        body: form,
        signal: ac.signal,
      });
      if (!resp.ok) {
        const errBody = await resp.json().catch(() => ({}));
        throw new Error(errBody.detail || L().uploadFailed);
      }
      const meta = await resp.json();
      if (state.videoUploadKey !== key) {
        if (meta?.upload_id) {
          fetch(`/live-video/${encodeURIComponent(meta.upload_id)}`, { method: 'DELETE' }).catch(() => {});
        }
        return null;
      }
      state.uploadAbortController = null;
      state.videoUploadId = meta.upload_id;
      state.nativeWidth = Number(meta.frame_width) || 0;
      state.nativeHeight = Number(meta.frame_height) || 0;
      state.totalFrames = Number(meta.frame_count) || 0;
      if (Number(meta.fps) > 0) state.fps = Number(meta.fps);
      writeCachedUploadEntry(key, meta);
      return meta.upload_id;
    })().catch((err) => {
      if (state.videoUploadKey === key) {
        state.uploadAbortController = null;
        state.videoUploadPromise = null;
      }
      throw err;
    });

    state.videoUploadPromise = promise;
    return promise;
  }

  function renderFinalSummary(result) {
    state.running = false;
    state.inFlight = false;
    state.hasSessionResults = true;
    const box = $('#live-cam-summary');
    if (!box || !result) return;
    if (Array.isArray(result.shots)) {
      state.shotsByFrame = new Map();
      for (const shot of result.shots) {
        if (shot && typeof shot.contact_frame === 'number') {
          state.shotsByFrame.set(shot.contact_frame, shot);
        }
      }
    }
    const finalUnpaired = result.debug?.unpaired_walls || result.events?.unpaired_walls || result.unpaired_walls;
    if (Array.isArray(finalUnpaired)) {
      state.unpairedWalls = finalUnpaired;
    }
    drawOverlay();
    drawLiveDashboard();
    const t = L();
    const s = result.summary || {};
    const seq = s.sequence_coaching || {};
    const insights = Array.isArray(seq.insights) ? seq.insights : [];
    const bulletItems = insights.map((item) =>
      getLang() === 'en' ? (item.en || item.he) : (item.he || item.en)
    ).filter(Boolean);
    if (typeof window.tennisCoachInsights === 'function') {
      const baseTips = window.tennisCoachInsights(result, getLang()) || [];
      for (const tip of baseTips) {
        if (tip && !bulletItems.includes(tip)) bulletItems.push(tip);
      }
    }
    const bullets = bulletItems.map((txt) => `<li>${txt}</li>`).join('');
    const statsLine = `${t.hudShots(s)} · ${t.hudWalls(s)} · ${t.hudSpeed(s)}`;
    const downloadRow =
      `<div class="live-summary-actions">` +
      `<a id="live-download-rec-btn" class="secondary live-download-rec-btn" hidden>${t.downloadRec}</a>` +
      `</div>`;
    box.innerHTML =
      `<details class="live-summary-details">` +
      `<summary class="live-summary-toggle">` +
      `<span class="live-summary-title">${t.summaryTitle}</span>` +
      `<span class="live-summary-meta">${statsLine}</span>` +
      `<span class="live-summary-chevron" aria-hidden="true">${t.summaryToggleHint} ▾</span>` +
      `</summary>` +
      `<div class="live-summary-content">` +
      (bullets ? `<ul>${bullets}</ul>` : '') +
      downloadRow +
      `</div>` +
      `</details>`;
    updateSummaryDownloadLink();
    box.hidden = false;
    setStatus(t.summaryDone);
    updateButtons();
    requestAnimationFrame(() => syncMediaBoxSize());
  }

  function stopLiveSession(sendStop = true) {
    state.running = false;
    state.inFlight = false;
    if (state.uploadAbortController) {
      try { state.uploadAbortController.abort(); } catch { /* noop */ }
      state.uploadAbortController = null;
    }
    stopSessionRecording();
    if (state.sourceMode === 'video') {
      const video = $('#live-cam-video');
      if (video) {
        video.pause();
        try { video.playbackRate = 1.0; } catch { /* noop */ }
      }
    }
    if (state.ws) {
      if (sendStop && state.ws.readyState === WebSocket.OPEN) {
        try {
          state.ws.send(JSON.stringify({ type: 'stop' }));
        } catch {
          state.ws.close();
        }
      } else {
        try { state.ws.close(); } catch { /* noop */ }
        state.ws = null;
      }
    }
    updateButtons();
  }

  function clearActiveMedia() {
    stopLiveSession(false);
    clearRecordingBlob();
    // Abort only an in-flight upload; keep completed Temp SSD cache so reopening the same video is instant
    abortInFlightLiveUpload();
    resetLiveAnalysisState();
    state.videoFile = null;
    state.nativeWidth = 0;
    state.nativeHeight = 0;
    state.totalFrames = 0;
    if (state.stream) {
      state.stream.getTracks().forEach((tr) => tr.stop());
      state.stream = null;
    }
    if (state.videoObjectUrl) {
      URL.revokeObjectURL(state.videoObjectUrl);
      state.videoObjectUrl = null;
    }
    state.videoReady = false;
    const video = $('#live-cam-video');
    if (video) {
      video.pause();
      video.srcObject = null;
      video.removeAttribute('src');
      video.load();
    }
    const fileInput = $('#live-video-file');
    if (fileInput) fileInput.value = '';
    state.points = [];
    state.calValid = false;
    drawOverlay();
    setStatus(state.sourceMode === 'video' ? L().waitingVideo : L().waitingCam);
    updateButtons();
  }

  function setSourceMode(mode) {
    if (state.running || (mode !== 'camera' && mode !== 'video')) return;
    if (state.sourceMode === mode) return;
    clearActiveMedia();
    state.sourceMode = mode;
    const summaryBox = $('#live-cam-summary');
    if (summaryBox) summaryBox.hidden = true;
    applyLabels();
    setStatus(mode === 'video' ? L().waitingVideo : L().waitingCam);
    updateButtons();
  }

  async function toggleCamera() {
    if (state.stream) {
      clearActiveMedia();
      return;
    }
    const t = L();
    try {
      const stream = await navigator.mediaDevices.getUserMedia({
        video: { facingMode: 'environment', width: { ideal: 1280 }, height: { ideal: 720 } },
        audio: false,
      });
      state.stream = stream;
      const video = $('#live-cam-video');
      video.srcObject = stream;
      await video.play();
      const { width: vw, height: vh } = await waitForVideoDimensions(video);
      resetLiveAnalysisState();
      state.points = [];
      state.calValid = false;
      updateButtons();
      configureCanvasForVideo(vw, vh);
      drawOverlay();
      setStatus(t.markPoints(0));
    } catch {
      setStatus(t.camDenied, true);
    }
  }

  async function onVideoFileSelected(ev) {
    const file = ev.target?.files?.[0];
    if (!file) return;
    const t = L();
    resetLiveAnalysisState();
    const sameFile = getFileCacheKey(file) === state.videoUploadKey;
    state.videoFile = file;
    if (!sameFile) {
      state.nativeWidth = 0;
      state.nativeHeight = 0;
      state.totalFrames = 0;
    }
    // Start pre-caching immediately (reusing cached upload when the same file is selected)
    preloadLiveVideoUpload(file)?.catch(() => {});
    if (state.stream) {
      state.stream.getTracks().forEach((tr) => tr.stop());
      state.stream = null;
    }
    if (state.videoObjectUrl) {
      URL.revokeObjectURL(state.videoObjectUrl);
      state.videoObjectUrl = null;
    }
    const video = $('#live-cam-video');
    video.pause();
    video.srcObject = null;
    state.videoObjectUrl = URL.createObjectURL(file);
    video.src = state.videoObjectUrl;
    video.load();

    try {
      const { width: vw, height: vh } = await waitForVideoDimensions(video);
      state.videoReady = true;
      state.points = [];
      state.calValid = false;

      const scrub = $('#live-video-scrub');
      const scrubTime = $('#live-scrub-time');
      const dur = Number(video.duration) || 0;
      if (scrub) {
        scrub.max = String(Math.max(0, dur));
        scrub.value = '0';
      }
      if (scrubTime) scrubTime.textContent = formatSec(0);
      video.currentTime = 0;

      updateButtons();
      configureCanvasForVideo(vw, vh);
      drawOverlay();
      setStatus(t.markPoints(0));
    } catch {
      state.videoReady = false;
      updateButtons();
      setStatus(t.videoError, true);
    }
  }

  async function startLiveSession() {
    if (state.running) {
      stopLiveSession(true);
      return;
    }
    if (!hasActiveSource() || !state.calValid || state.points.length !== 4) return;
    const t = L();
    resetLiveAnalysisState();
    if (state.sourceMode !== 'video' || !state.videoUploadId) {
      state.fps = 30;
    }
    state.rttEmaMs = 70;
    state.videoStepTime = 0;
    state.lastVideoTime = -1;
    if (state.sourceMode === 'video') {
      const video = $('#live-cam-video');
      if (video) {
        video.pause();
        video.currentTime = 0;
      }
      if (!state.videoFile) return;
      state.running = true;
      updateButtons();
      if (!state.videoUploadId) {
        setStatus(t.uploadingVideo);
      }
      try {
        const uploadId = await (state.videoUploadPromise || preloadLiveVideoUpload(state.videoFile));
        if (!state.running || !uploadId) {
          state.running = false;
          updateButtons();
          return;
        }
      } catch (err) {
        state.running = false;
        updateButtons();
        if (err?.name === 'AbortError') {
          setStatus(L().markPoints(4));
        } else {
          setStatus(err?.message || t.uploadFailed, true);
        }
        return;
      }
    }
    drawLiveDashboard();
    const proto = window.location.protocol === 'https:' ? 'wss:' : 'ws:';
    const ws = new WebSocket(`${proto}//${window.location.host}/ws/live-session`);
    state.ws = ws;
    state.running = true;
    state.inFlight = false;
    setStatus(t.connecting);
    updateButtons();

    ws.onopen = () => {
      const canvas = $('#live-cam-canvas');
      const hand = $('#live-handedness')?.value || 'right';
      const dist = Number($('#live-wall-distance')?.value || 3.0);
      if (state.sourceMode === 'video' && state.videoUploadId) {
        ws.send(JSON.stringify({
          type: 'start_video',
          upload_id: state.videoUploadId,
          handedness: hand,
          wall_distance_m: dist,
          canvas_width: canvas.width,
          canvas_height: canvas.height,
          wall_points: state.points,
        }));
      } else {
        ws.send(JSON.stringify({
          type: 'config',
          source_mode: state.sourceMode,
          handedness: hand,
          wall_distance_m: dist,
          fps: state.fps,
          frame_width: canvas.width,
          frame_height: canvas.height,
          wall_points: state.points,
        }));
      }
    };

    ws.onmessage = (ev) => {
      if (ev.data instanceof Blob) {
        const blob = ev.data;
        state.pendingBitmapPromise = typeof createImageBitmap === 'function'
          ? createImageBitmap(blob).catch(() => null)
          : Promise.resolve(null);
        return;
      }
      let msg;
      try {
        msg = JSON.parse(ev.data);
      } catch {
        return;
      }
      if (msg.type === 'configured') {
        state.wallInverseMatrix = Array.isArray(msg.wall_inverse_matrix)
          ? msg.wall_inverse_matrix
          : null;
        if (msg.server_video_stream) {
          state.serverVideoStream = true;
          if (Number(msg.frame_width) > 0) state.nativeWidth = Number(msg.frame_width);
          if (Number(msg.frame_height) > 0) state.nativeHeight = Number(msg.frame_height);
          if (Number(msg.fps) > 0) state.fps = Number(msg.fps);
          if (Number(msg.total_frames) > 0) state.totalFrames = Number(msg.total_frames);
          setStatus(L().streamingServerVideo(0, state.totalFrames, '0:00.0', formatSec(state.totalFrames / Math.max(state.fps, 1)), 0));
        } else if (state.sourceMode === 'camera') {
          startSessionRecording();
          setStatus(L().streamingCam);
          sendNextFrame();
        } else {
          const video = $('#live-cam-video');
          if (video) {
            if (video.ended || (video.duration && video.currentTime >= video.duration - 0.05)) {
              video.currentTime = 0;
            }
            try { video.playbackRate = 0.5; } catch { /* noop */ }
            video.play().then(() => sendNextFrame()).catch(() => sendNextFrame());
          } else {
            sendNextFrame();
          }
        }
      } else if (msg.type === 'frame_result') {
        state.inFlight = false;
        state.lastResult = msg;
        if (state.lastSendAt > 0 && !state.serverVideoStream) {
          const rtt = Math.max(10, performance.now() - state.lastSendAt);
          state.rttEmaMs = state.rttEmaMs * 0.75 + rtt * 0.25;
        }
        if (typeof msg.frame_index === 'number') state.frameIndex = msg.frame_index;
        if (typeof msg.fps === 'number' && msg.fps > 0) state.fps = msg.fps;
        if (typeof msg.fps_est === 'number') state.fpsEst = msg.fps_est;
        if (typeof msg.total_frames === 'number' && msg.total_frames > 0) state.totalFrames = msg.total_frames;

        if (state.serverVideoStream) {
          const curSec = typeof msg.media_time === 'number'
            ? msg.media_time
            : state.frameIndex / Math.max(state.fps, 1);
          const totSec = state.totalFrames > 0 ? state.totalFrames / Math.max(state.fps, 1) : curSec;
          setStatus(
            L().streamingServerVideo(
              state.frameIndex + 1,
              state.totalFrames,
              formatSec(curSec),
              formatSec(totSec),
              Math.round(state.fpsEst || 0)
            )
          );
        } else if (state.sourceMode === 'video') {
          const video = $('#live-cam-video');
          if (video) {
            const effectiveClientFps = 1000.0 / Math.max(16.0, state.rttEmaMs);
            const targetRate = Math.max(0.10, Math.min(1.0, effectiveClientFps / 30.0));
            try { video.playbackRate = Number(targetRate.toFixed(2)); } catch { /* noop */ }
          }
        }
        if (Array.isArray(msg.unpaired_walls)) state.unpairedWalls = msg.unpaired_walls;
        const canvas = $('#live-cam-canvas');
        const sx = state.serverVideoStream && state.nativeWidth > 0 && canvas
          ? canvas.width / state.nativeWidth
          : 1;
        const sy = state.serverVideoStream && state.nativeHeight > 0 && canvas
          ? canvas.height / state.nativeHeight
          : 1;
        const ballDet = (msg.detections || [])
          .filter((d) => d.label === 'tennis_ball')
          .sort((a, b) => (b.conf || 0) - (a.conf || 0))[0];
        if (ballDet) {
          const bx = ballDet.x * sx;
          const by = ballDet.y * sy;
          const prev = state.ballTrail[state.ballTrail.length - 1];
          const maxJump = Math.hypot(canvas?.width || 640, canvas?.height || 480) * 0.12;
          if (prev && Math.hypot(bx - prev[0], by - prev[1]) > maxJump) {
            state.ballTrail = [[bx, by]];
          } else {
            state.ballTrail.push([bx, by]);
            if (state.ballTrail.length > 12) state.ballTrail.shift();
          }
        } else if (state.ballTrail.length > 0) {
          state.ballTrail.shift();
        }
        applyLiveEventsToDashboard(msg.live_events);

        const bmpPromise = state.pendingBitmapPromise;
        state.pendingBitmapPromise = null;
        if (state.serverVideoStream && bmpPromise) {
          bmpPromise.then((bmp) => {
            if (bmp) {
              if (state.serverPreviewBitmap) {
                try { state.serverPreviewBitmap.close(); } catch { /* noop */ }
              }
              state.serverPreviewBitmap = bmp;
            }
            drawOverlay();
            drawLiveDashboard();
          });
        } else {
          drawOverlay();
          drawLiveDashboard();
        }
        updateHud(msg);
        if (state.running && !state.serverVideoStream) {
          requestAnimationFrame(sendNextFrame);
        }
      } else if (msg.type === 'session_summary') {
        renderFinalSummary(msg.result);
        try { ws.close(); } catch { /* noop */ }
        state.ws = null;
      } else if (msg.type === 'error') {
        state.inFlight = false;
        setStatus(msg.detail || L().wsError, true);
        stopLiveSession(false);
      }
    };

    ws.onerror = () => {
      setStatus(L().wsError, true);
      stopLiveSession(false);
    };

    ws.onclose = () => {
      state.inFlight = false;
      if (state.running) {
        state.running = false;
        updateButtons();
      }
    };
  }

  function onCanvasClick(ev) {
    if (!hasActiveSource() || state.running || state.points.length >= 4) return;
    const canvas = $('#live-cam-canvas');
    const rect = canvas.getBoundingClientRect();
    if (!rect.width || !rect.height) return;
    const rawX = ((ev.clientX - rect.left) / rect.width) * canvas.width;
    const rawY = ((ev.clientY - rect.top) / rect.height) * canvas.height;
    const x = Math.max(0, Math.min(canvas.width - 1, Math.round(rawX)));
    const y = Math.max(0, Math.min(canvas.height - 1, Math.round(rawY)));
    state.points.push([x, y]);

    if (state.points.length === 4) {
      const check = validateWallPoints(state.points, canvas.width, canvas.height);
      state.calValid = check.ok;
      setStatus(check.ok ? L().markPoints(4) : check.reason, !check.ok);
    } else {
      state.calValid = false;
      setStatus(L().markPoints(state.points.length));
    }
    drawOverlay();
    updateButtons();
  }

  function openDialog() {
    const dialog = $('#live-camera-dialog');
    if (!dialog) return;
    const stepHand = $('#handedness')?.value;
    const stepDist = $('#wall-distance')?.value;
    if (stepHand && $('#live-handedness')) $('#live-handedness').value = stepHand;
    if (stepDist && $('#live-wall-distance')) $('#live-wall-distance').value = stepDist;
    applyLabels();
    updateButtons();
    dialog.showModal();
    requestAnimationFrame(() => {
      syncMediaBoxSize();
      drawLiveDashboard();
    });
  }

  function syncFullscreenButton() {
    const stack = $('#live-cam-player-stack');
    const btn = $('#live-fullscreen-btn');
    if (!stack || !btn) return;
    const isFs = document.fullscreenElement === stack || stack.classList.contains('is-fullscreen');
    const t = L();
    btn.textContent = isFs ? '⤡' : '⛶';
    btn.setAttribute('aria-label', isFs ? t.fullscreenExit : t.fullscreenEnter);
    btn.title = isFs ? t.fullscreenExit : t.fullscreenEnter;
    requestAnimationFrame(() => {
      syncMediaBoxSize();
      drawLiveDashboard();
    });
  }

  async function toggleLiveFullscreen() {
    const stack = $('#live-cam-player-stack');
    if (!stack) return;
    if (document.fullscreenElement === stack) {
      try { await document.exitFullscreen(); } catch { stack.classList.remove('is-fullscreen'); }
    } else if (stack.classList.contains('is-fullscreen')) {
      stack.classList.remove('is-fullscreen');
    } else if (typeof stack.requestFullscreen === 'function') {
      try {
        await stack.requestFullscreen();
      } catch {
        stack.classList.add('is-fullscreen');
      }
    } else {
      stack.classList.add('is-fullscreen');
    }
    syncFullscreenButton();
  }

  function closeDialog() {
    const stack = $('#live-cam-player-stack');
    const dialog = $('#live-camera-dialog');
    if (document.fullscreenElement === stack) {
      try { document.exitFullscreen(); } catch { /* noop */ }
    }
    if (stack) stack.classList.remove('is-fullscreen');
    clearActiveMedia();
    if (dialog && dialog.open) dialog.close();
  }

  document.addEventListener('DOMContentLoaded', () => {
    applyLabels();
    const dashCanvas = $('#live-cam-dashboard-canvas');
    if (dashCanvas && typeof ResizeObserver !== 'undefined') {
      state.dashObserver = new ResizeObserver(() => drawLiveDashboard());
      state.dashObserver.observe(dashCanvas);
    }
    const stageEl = $('#live-cam-stage');
    if (stageEl && typeof ResizeObserver !== 'undefined') {
      state.stageObserver = new ResizeObserver(() => syncMediaBoxSize());
      state.stageObserver.observe(stageEl);
    }
    drawLiveDashboard();
    if (new URLSearchParams(window.location.search).get('live') === '1') {
      const launchBtn = $('#live-camera-launch-btn');
      if (launchBtn) launchBtn.hidden = false;
    }
    $('#live-camera-launch-btn')?.addEventListener('click', openDialog);
    $('#live-fullscreen-btn')?.addEventListener('click', toggleLiveFullscreen);
    document.addEventListener('fullscreenchange', syncFullscreenButton);
    $('#close-live-cam-dialog')?.addEventListener('click', closeDialog);
    $('#live-camera-dialog')?.addEventListener('click', (e) => {
      if (e.target === $('#live-camera-dialog')) closeDialog();
    });
    $('#live-camera-dialog')?.addEventListener('cancel', () => clearActiveMedia());
    $('#live-mode-camera-btn')?.addEventListener('click', () => setSourceMode('camera'));
    $('#live-mode-video-btn')?.addEventListener('click', () => setSourceMode('video'));
    $('#live-open-cam-btn')?.addEventListener('click', toggleCamera);
    $('#live-video-file')?.addEventListener('change', onVideoFileSelected);
    $('#live-cam-video')?.addEventListener('ended', () => {
      if (state.running && state.sourceMode === 'video') {
        setStatus(L().videoDone);
        stopLiveSession(true);
      }
    });
    $('#live-video-scrub')?.addEventListener('input', (ev) => {
      const video = $('#live-cam-video');
      const sec = Number(ev.target.value) || 0;
      const out = $('#live-scrub-time');
      if (out) out.textContent = formatSec(sec);
      if (video && state.videoReady && !state.running) {
        if (state.hasSessionResults || state.serverPreviewBitmap) {
          resetLiveAnalysisState();
          drawOverlay();
        }
        video.currentTime = sec;
      }
    });
    $('#live-reset-cal-btn')?.addEventListener('click', () => {
      resetLiveAnalysisState();
      state.points = [];
      state.calValid = false;
      if (state.sourceMode === 'video' && state.videoReady) {
        const video = $('#live-cam-video');
        const scrub = $('#live-video-scrub');
        if (video) video.currentTime = Number(scrub?.value) || 0;
      }
      drawOverlay();
      setStatus(L().markPoints(0));
      updateButtons();
      requestAnimationFrame(() => syncMediaBoxSize());
    });
    $('#live-undo-cal-btn')?.addEventListener('click', () => {
      if (state.running || state.points.length === 0) return;
      resetLiveAnalysisState();
      state.points.pop();
      state.calValid = false;
      if (state.sourceMode === 'video' && state.videoReady) {
        const video = $('#live-cam-video');
        const scrub = $('#live-video-scrub');
        if (video) video.currentTime = Number(scrub?.value) || 0;
      }
      drawOverlay();
      setStatus(L().markPoints(state.points.length));
      updateButtons();
    });
    $('#live-settings-btn')?.addEventListener('click', (ev) => {
      ev.stopPropagation();
      const pop = $('#live-settings-popover');
      const btn = $('#live-settings-btn');
      if (!pop || !btn) return;
      const nextHidden = !pop.hidden;
      pop.hidden = nextHidden;
      btn.setAttribute('aria-expanded', String(!nextHidden));
    });
    $('#live-settings-popover')?.addEventListener('click', (ev) => ev.stopPropagation());
    $('#live-handedness')?.addEventListener('change', updateSettingsChip);
    $('#live-wall-distance')?.addEventListener('input', updateSettingsChip);
    document.addEventListener('click', (ev) => {
      const pop = $('#live-settings-popover');
      if (pop && !pop.hidden && !ev.target.closest?.('.live-settings-anchor')) {
        closeSettingsPopover();
      }
    });
    $('#live-start-stop-btn')?.addEventListener('click', startLiveSession);
    $('#live-cam-canvas')?.addEventListener('click', onCanvasClick);
    $('#lang-toggle')?.addEventListener('click', () => {
      setTimeout(() => {
        applyLabels();
        updateButtons();
      }, 0);
    });
  });
})();
