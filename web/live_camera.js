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
      startLive: 'התחל אימון חי',
      stopLive: 'סיום אימון',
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
      streamingCam: 'אימון חי פעיל — בקרת עומס אוטומטית (Backpressure) פעילה.',
      streamingVideo: (t, dur) => `ניתוח סרטון חי פעיל (${t} / ${dur}) — הזרמה פריים־אחר־פריים.`,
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
    },
    en: {
      launchBtn: 'Live Camera Coach (Beta)',
      badge: 'Live Camera · Beta',
      title: 'Real-Time Wall Practice',
      closeAria: 'Close live camera coach',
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
      startLive: 'Start Live Coaching',
      stopLive: 'End Session',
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
      streamingCam: 'Live coaching active — automatic Backpressure enabled.',
      streamingVideo: (t, dur) => `Live video analysis active (${t} / ${dur}) — frame-by-frame stream.`,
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
    videoObjectUrl: null,
    videoReady: false,
    videoStepTime: 0,
    ws: null,
    running: false,
    inFlight: false,
    points: [],
    calValid: false,
    shotsByFrame: new Map(),
    unpairedWalls: [],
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
  };

  function hasActiveSource() {
    return state.sourceMode === 'camera' ? !!state.stream : state.videoReady;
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
    const maxSide = 640;
    const longSide = Math.max(vw, vh);
    const scale = longSide > maxSide ? maxSide / longSide : 1;
    const canvas = $('#live-cam-canvas');
    canvas.width = Math.max(64, Math.round(vw * scale));
    canvas.height = Math.max(64, Math.round(vh * scale));
    syncMediaBoxSize();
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
    const startBtn = $('#live-start-stop-btn');
    if (startBtn) startBtn.textContent = state.running ? t.stopLive : t.startLive;
    const ph = $('#live-cam-placeholder');
    if (ph) ph.textContent = state.sourceMode === 'video' ? t.placeholderVideo : t.placeholderCam;
  }

  function updateButtons() {
    const openBtn = $('#live-open-cam-btn');
    const pickVidWrap = $('#live-pick-video-wrap');
    const scrubRow = $('#live-video-scrub-row');
    const resetBtn = $('#live-reset-cal-btn');
    const startBtn = $('#live-start-stop-btn');
    const ph = $('#live-cam-placeholder');
    const emptyBox = $('#live-cam-empty');
    const mediaBox = $('#live-cam-media-box');
    const hud = $('#live-cam-hud');
    const modeCamBtn = $('#live-mode-camera-btn');
    const modeVidBtn = $('#live-mode-video-btn');
    const t = L();
    const active = hasActiveSource();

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

    if (openBtn) {
      openBtn.hidden = state.sourceMode !== 'camera';
      openBtn.textContent = state.stream ? t.closeCam : t.openCam;
      openBtn.disabled = state.running;
    }
    if (pickVidWrap) {
      pickVidWrap.hidden = state.sourceMode !== 'video';
      const fileInput = $('#live-video-file');
      if (fileInput) fileInput.disabled = state.running;
    }
    const pickVidLbl = $('#live-pick-video-label');
    if (pickVidLbl) pickVidLbl.textContent = state.videoReady ? t.changeVideo : t.pickVideo;

    const summaryBox = $('#live-cam-summary');
    const summaryShown = !!(summaryBox && !summaryBox.hidden);
    if (scrubRow) {
      scrubRow.hidden = !(state.sourceMode === 'video' && state.videoReady && !state.running && !summaryShown);
    }
    if (resetBtn) resetBtn.disabled = !active || state.running || state.points.length === 0;
    if (startBtn) {
      startBtn.textContent = state.running ? t.stopLive : t.startLive;
      startBtn.disabled = !active || (!state.running && !state.calValid);
    }
    if (mediaBox) mediaBox.hidden = !active;
    if (emptyBox) emptyBox.hidden = active;
    if (ph) {
      ph.hidden = active;
      ph.textContent = state.sourceMode === 'video' ? t.placeholderVideo : t.placeholderCam;
    }
    const stage = $('#live-cam-stage');
    if (stage) stage.classList.toggle('is-running', state.running);
    if (hud) hud.hidden = !state.running;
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

    // During active streaming, draw the exact captured frame synced to the returned detections/pose (0-frame lag)
    if (state.running && state.dispCanvas && state.dispCanvas.width === canvas.width) {
      ctx.drawImage(state.dispCanvas, 0, 0, canvas.width, canvas.height);
    }

    // Draw wall calibration polygon/points only during calibration (before live session starts)
    if (!state.running && state.points.length > 0) {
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

    const res = state.lastResult;
    if (!res) return;

    // Draw detections (ball / racket)
    (res.detections || []).forEach((d) => {
      if (d.label === 'player') return;
      const color = d.label === 'tennis_ball' ? '#facc15' : '#38bdf8';
      ctx.save();
      ctx.strokeStyle = color;
      ctx.lineWidth = 2.5;
      ctx.strokeRect(d.x - d.w / 2, d.y - d.h / 2, d.w, d.h);
      ctx.restore();
    });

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
      ? `live frame ${state.frameIndex} · ${state.fpsEst || 0} FPS`
      : `live frame ${state.frameIndex}`;
    cp.drawDashboardCanvas({
      canvas,
      dashState,
      frameIndex: state.frameIndex,
      fps: state.fps,
      totalFrames: Math.max(state.frameIndex + 1, 1),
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
      setStatus(L().streamingVideo(formatSec(video.currentTime), formatSec(dur)));
    }

    state.inFlight = true;
    captureAndSendCurrentVideoFrame();
  }

  function renderFinalSummary(result) {
    const box = $('#live-cam-summary');
    if (!box || !result) return;
    const t = L();
    const s = result.summary || {};
    const seq = s.sequence_coaching || {};
    const insights = Array.isArray(seq.insights) ? seq.insights : [];
    const bullets = insights.map((item) => {
      const txt = getLang() === 'en' ? (item.en || item.he) : (item.he || item.en);
      return txt ? `<li>${txt}</li>` : '';
    }).filter(Boolean).join('');
    const statsLine = `${t.hudShots(s)} · ${t.hudWalls(s)} · ${t.hudSpeed(s)}`;
    box.innerHTML =
      `<details class="live-summary-details">` +
      `<summary class="live-summary-toggle">` +
      `<span class="live-summary-title">${t.summaryTitle}</span>` +
      `<span class="live-summary-meta">${statsLine}</span>` +
      `<span class="live-summary-chevron" aria-hidden="true">${t.summaryToggleHint} ▾</span>` +
      `</summary>` +
      (bullets ? `<div class="live-summary-content"><ul>${bullets}</ul></div>` : '') +
      `</details>`;
    box.hidden = false;
    updateButtons();
    requestAnimationFrame(() => syncMediaBoxSize());
  }

  function stopLiveSession(sendStop = true) {
    state.running = false;
    state.inFlight = false;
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
    state.lastResult = null;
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
      state.points = [];
      state.calValid = false;
      state.lastResult = null;
      const summaryBox = $('#live-cam-summary');
      if (summaryBox) summaryBox.hidden = true;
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
      state.lastResult = null;
      const summaryBox = $('#live-cam-summary');
      if (summaryBox) summaryBox.hidden = true;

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

  function startLiveSession() {
    if (state.running) {
      stopLiveSession(true);
      return;
    }
    if (!hasActiveSource() || !state.calValid || state.points.length !== 4) return;
    const t = L();
    const summaryBox = $('#live-cam-summary');
    if (summaryBox) summaryBox.hidden = true;
    state.shotsByFrame = new Map();
    state.unpairedWalls = [];
    state.frameIndex = 0;
    state.fps = 30;
    state.fpsEst = 0;
    state.rttEmaMs = 70;
    state.videoStepTime = 0;
    if (state.sourceMode === 'video') {
      const video = $('#live-cam-video');
      if (video) {
        video.pause();
        video.currentTime = 0;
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
    };

    ws.onmessage = (ev) => {
      let msg;
      try {
        msg = JSON.parse(ev.data);
      } catch {
        return;
      }
      if (msg.type === 'configured') {
        if (state.sourceMode === 'camera') {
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
        if (state.lastSendAt > 0) {
          const rtt = Math.max(10, performance.now() - state.lastSendAt);
          state.rttEmaMs = state.rttEmaMs * 0.75 + rtt * 0.25;
        }
        if (typeof msg.frame_index === 'number') state.frameIndex = msg.frame_index;
        if (typeof msg.fps === 'number' && msg.fps > 0) state.fps = msg.fps;
        if (typeof msg.fps_est === 'number') {
          state.fpsEst = msg.fps_est;
        }
        if (state.sourceMode === 'video') {
          const video = $('#live-cam-video');
          if (video) {
            const effectiveClientFps = 1000.0 / Math.max(16.0, state.rttEmaMs);
            const targetRate = Math.max(0.10, Math.min(1.0, effectiveClientFps / 30.0));
            try { video.playbackRate = Number(targetRate.toFixed(2)); } catch { /* noop */ }
          }
        }
        if (Array.isArray(msg.unpaired_walls)) state.unpairedWalls = msg.unpaired_walls;
        applyLiveEventsToDashboard(msg.live_events);
        drawOverlay();
        drawLiveDashboard();
        updateHud(msg);
        if (state.running) {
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

  function closeDialog() {
    clearActiveMedia();
    const dialog = $('#live-camera-dialog');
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
    $('#live-camera-launch-btn')?.addEventListener('click', openDialog);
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
        video.currentTime = sec;
      }
    });
    $('#live-reset-cal-btn')?.addEventListener('click', () => {
      state.points = [];
      state.calValid = false;
      const summaryBox = $('#live-cam-summary');
      if (summaryBox) summaryBox.hidden = true;
      drawOverlay();
      setStatus(L().markPoints(0));
      updateButtons();
      requestAnimationFrame(() => syncMediaBoxSize());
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
