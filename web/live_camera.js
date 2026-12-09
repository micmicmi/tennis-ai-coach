/* Live Camera Coaching mode (Stage 31B): WebSocket stream with strict Backpressure & live calibration. */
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
      handLabel: 'יד חובטת',
      handRight: 'יד ימין (Right)',
      handLeft: 'יד שמאל (Left)',
      distLabel: 'מרחק מהקיר (מ׳)',
      openCam: 'פתיחת מצלמה',
      closeCam: 'כיבוי מצלמה',
      resetCal: 'איפוס קיר',
      startLive: 'התחל אימון חי',
      stopLive: 'סיום אימון',
      placeholder: 'לחצו על "פתיחת מצלמה" וסמנו 4 פינות של אזור הקיר.',
      waitingCam: 'ממתין לפתיחת מצלמה.',
      checkingHw: 'בודק תמיכת חומרה…',
      hwReady: (provider) => `השרת מוכן לעיבוד חי ב־GPU (${provider}). ניתן להתחיל אימון בזמן אמת.`,
      hwCloudWarn: 'אתם פתוחים כעת בגרסת הענן (Hugging Face CPU ללא GPU) — קצב האימון החי יהיה איטי (~2–4 FPS). כדי להפעיל את כרטיס ה־NVIDIA המקומי, הפעילו את run_app.bat ופתחו http://127.0.0.1:8000.',
      hwLocalWarn: (mode, provider) => `השרת המקומי רץ כעת במצב ${mode || 'cpu'} (${provider || 'CPU'}) ולא על TensorRT GPU. סגרו והפעילו את run_app.bat כדי להפעיל את כרטיס המסך ב־25–60 FPS.`,
      hwCpuWarn: 'האפליקציה רצה כעת ללא GPU (ענן/CPU) — קצב האימון החי יהיה איטי (~2–4 FPS). לעיבוד חלק ב־25–60 FPS הריצו מקומית עם כרטיס NVIDIA.',
      camDenied: 'לא התקבלה הרשאת מצלמה בדפדפן או שלא נמצאה מצלמה פעילה.',
      markPoints: (n) => n < 4 ? `לחצו על פינת קיר ${n + 1} מתוך 4 על התמונה החיה.` : 'אזור הקיר סומן (4/4). לחצו על "התחל אימון חי".',
      connecting: 'מתחבר לשרת הניתוח…',
      streaming: 'אימון חי פעיל — בקרת עומס אוטומטית (Backpressure) פעילה.',
      wsError: 'שגיאת חיבור בשרת המצלמה החיה.',
      hudShots: (s) => `חבטות: ${s.total_strokes || 0} (FH ${s.forehands || 0} / BH ${s.backhands || 0})`,
      hudWalls: (s) => `קיר: ${s.paired_wall_impacts || 0}`,
      hudSpeed: (s) => s.peak_ball_speed_kmh ? `שיא: ${Math.round(s.peak_ball_speed_kmh)} קמ״ש` : 'שיא: —',
      summaryTitle: 'סיכום האימון החי',
    },
    en: {
      launchBtn: 'Live Camera Coach (Beta)',
      badge: 'Live Camera · Beta',
      title: 'Real-Time Wall Practice',
      closeAria: 'Close live camera coach',
      handLabel: 'Dominant hand',
      handRight: 'Right-handed',
      handLeft: 'Left-handed',
      distLabel: 'Distance from wall (m)',
      openCam: 'Open Camera',
      closeCam: 'Stop Camera',
      resetCal: 'Reset Wall',
      startLive: 'Start Live Coaching',
      stopLive: 'End Session',
      placeholder: 'Click "Open Camera" and mark the 4 corners of the wall zone.',
      waitingCam: 'Waiting for camera stream.',
      checkingHw: 'Checking hardware acceleration…',
      hwReady: (provider) => `Server ready for real-time GPU coaching (${provider}).`,
      hwCloudWarn: 'You are currently on the Hugging Face cloud server (CPU only, no GPU) — live speed is ~2–4 FPS. To use your local NVIDIA GPU, run run_app.bat and open http://127.0.0.1:8000.',
      hwLocalWarn: (mode, provider) => `Local server is running in ${mode || 'cpu'} mode (${provider || 'CPU'}) rather than TensorRT GPU. Restart via run_app.bat for 25–60 FPS.`,
      hwCpuWarn: 'Server is currently running on CPU/Cloud — live stream will run at ~2–4 FPS. For smooth 25–60 FPS, run locally with an NVIDIA GPU.',
      camDenied: 'Camera permission was denied or no camera device was found.',
      markPoints: (n) => n < 4 ? `Click wall corner ${n + 1} of 4 on the live feed.` : 'Wall calibrated (4/4). Click "Start Live Coaching".',
      connecting: 'Connecting to live coaching server…',
      streaming: 'Live coaching active — automatic Backpressure enabled.',
      wsError: 'Live session WebSocket error.',
      hudShots: (s) => `Strokes: ${s.total_strokes || 0} (FH ${s.forehands || 0} / BH ${s.backhands || 0})`,
      hudWalls: (s) => `Walls: ${s.paired_wall_impacts || 0}`,
      hudSpeed: (s) => s.peak_ball_speed_kmh ? `Peak: ${Math.round(s.peak_ball_speed_kmh)} km/h` : 'Peak: —',
      summaryTitle: 'Live Session Summary',
    },
  };

  function getLang() {
    return document.documentElement?.lang?.toLowerCase().startsWith('en') ? 'en' : 'he';
  }
  function L() {
    return I18N[getLang()];
  }

  const state = {
    stream: null,
    ws: null,
    running: false,
    inFlight: false,
    points: [],
    shotsByFrame: new Map(),
    frameIndex: 0,
    fps: 30,
    fpsEst: 0,
    lastResult: null,
    capCanvas: null,
    capCtx: null,
    dashObserver: null,
  };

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
    const resetBtn = $('#live-reset-cal-btn');
    if (resetBtn) resetBtn.textContent = t.resetCal;
    const startBtn = $('#live-start-stop-btn');
    if (startBtn) startBtn.textContent = state.running ? t.stopLive : t.startLive;
    const ph = $('#live-cam-placeholder');
    if (ph) ph.textContent = t.placeholder;
  }

  async function refreshHardwareBanner() {
    const t = L();
    const banner = $('#live-cam-hw-banner');
    if (!banner) return;
    banner.textContent = t.checkingHw;
    banner.className = 'live-cam-banner';
    try {
      const data = await (await fetch('/health', { cache: 'no-store' })).json();
      if (data.live_ready) {
        banner.textContent = t.hwReady(data.active_provider || 'GPU');
        banner.classList.add('is-ready');
      } else {
        const host = window.location.hostname || '';
        const isLocal = host === '127.0.0.1' || host === 'localhost';
        banner.textContent = isLocal
          ? t.hwLocalWarn(data.detector_mode, data.active_provider)
          : (host.includes('hf.space') ? t.hwCloudWarn : t.hwCpuWarn);
        banner.classList.add('is-warn');
      }
    } catch {
      banner.textContent = t.hwCpuWarn;
      banner.classList.add('is-warn');
    }
  }

  function updateButtons() {
    const openBtn = $('#live-open-cam-btn');
    const resetBtn = $('#live-reset-cal-btn');
    const startBtn = $('#live-start-stop-btn');
    const ph = $('#live-cam-placeholder');
    const hud = $('#live-cam-hud');
    const t = L();
    if (openBtn) openBtn.textContent = state.stream ? t.closeCam : t.openCam;
    if (resetBtn) resetBtn.disabled = !state.stream || state.running || state.points.length === 0;
    if (startBtn) {
      startBtn.textContent = state.running ? t.stopLive : t.startLive;
      startBtn.disabled = !state.stream || (!state.running && state.points.length !== 4);
    }
    if (ph) ph.hidden = !!state.stream;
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

    // Draw wall calibration polygon/points
    if (state.points.length > 0) {
      ctx.save();
      ctx.strokeStyle = state.points.length === 4 ? '#10b981' : '#f59e0b';
      ctx.lineWidth = 2.5;
      ctx.beginPath();
      state.points.forEach(([x, y], i) => {
        if (i === 0) ctx.moveTo(x, y);
        else ctx.lineTo(x, y);
      });
      if (state.points.length === 4) {
        ctx.closePath();
        ctx.fillStyle = 'rgba(16, 185, 129, 0.08)';
        ctx.fill();
      }
      ctx.stroke();
      state.points.forEach(([x, y], i) => {
        ctx.beginPath();
        ctx.arc(x, y, 6, 0, Math.PI * 2);
        ctx.fillStyle = '#10b981';
        ctx.fill();
        ctx.strokeStyle = '#ffffff';
        ctx.lineWidth = 1.5;
        ctx.stroke();
        ctx.fillStyle = '#ffffff';
        ctx.font = 'bold 11px sans-serif';
        ctx.fillText(String(i + 1), x + 8, y - 6);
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
      ctx.lineWidth = 2;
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
        ctx.arc(p[0] * canvas.width, p[1] * canvas.height, 3.2, 0, Math.PI * 2);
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
    const dashState = cp.computeFrameDashboardState(shots, [], state.frameIndex);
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

  function sendNextFrame() {
    if (!state.running || state.inFlight || !state.ws || state.ws.readyState !== WebSocket.OPEN) {
      return;
    }
    const video = $('#live-cam-video');
    if (!video || video.readyState < 2 || !video.videoWidth) {
      requestAnimationFrame(sendNextFrame);
      return;
    }
    if (!state.capCanvas) {
      state.capCanvas = document.createElement('canvas');
      state.capCtx = state.capCanvas.getContext('2d');
    }
    const canvas = $('#live-cam-canvas');
    state.capCanvas.width = canvas.width;
    state.capCanvas.height = canvas.height;
    state.capCtx.drawImage(video, 0, 0, canvas.width, canvas.height);

    state.inFlight = true;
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
    }, 'image/jpeg', 0.78);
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
    box.innerHTML =
      `<h4>${t.summaryTitle}</h4>` +
      `<p class="muted">${t.hudShots(s)} · ${t.hudWalls(s)} · ${t.hudSpeed(s)}</p>` +
      (bullets ? `<ul>${bullets}</ul>` : '');
    box.hidden = false;
  }

  function stopLiveSession(sendStop = true) {
    state.running = false;
    state.inFlight = false;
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

  function closeCameraStream() {
    stopLiveSession(false);
    if (state.stream) {
      state.stream.getTracks().forEach((tr) => tr.stop());
      state.stream = null;
    }
    const video = $('#live-cam-video');
    if (video) video.srcObject = null;
    state.points = [];
    state.lastResult = null;
    drawOverlay();
    setStatus(L().waitingCam);
    updateButtons();
  }

  async function toggleCamera() {
    if (state.stream) {
      closeCameraStream();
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
      const vw = video.videoWidth || 640;
      const vh = video.videoHeight || 480;
      const maxW = 640;
      const scale = vw > maxW ? maxW / vw : 1;
      const canvas = $('#live-cam-canvas');
      canvas.width = Math.round(vw * scale);
      canvas.height = Math.round(vh * scale);
      state.points = [];
      state.lastResult = null;
      const summaryBox = $('#live-cam-summary');
      if (summaryBox) summaryBox.hidden = true;
      drawOverlay();
      setStatus(t.markPoints(0));
      updateButtons();
    } catch {
      setStatus(t.camDenied, true);
    }
  }

  function startLiveSession() {
    if (state.running) {
      stopLiveSession(true);
      return;
    }
    if (!state.stream || state.points.length !== 4) return;
    const t = L();
    const summaryBox = $('#live-cam-summary');
    if (summaryBox) summaryBox.hidden = true;
    state.shotsByFrame = new Map();
    state.frameIndex = 0;
    state.fps = 30;
    state.fpsEst = 0;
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
        handedness: hand,
        wall_distance_m: dist,
        fps: 30.0,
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
        setStatus(L().streaming);
        sendNextFrame();
      } else if (msg.type === 'frame_result') {
        state.inFlight = false;
        state.lastResult = msg;
        if (typeof msg.frame_index === 'number') state.frameIndex = msg.frame_index;
        if (typeof msg.fps === 'number' && msg.fps > 0) state.fps = msg.fps;
        if (typeof msg.fps_est === 'number') state.fpsEst = msg.fps_est;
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
    if (!state.stream || state.running || state.points.length >= 4) return;
    const canvas = $('#live-cam-canvas');
    const rect = canvas.getBoundingClientRect();
    if (!rect.width || !rect.height) return;
    const x = Math.round(((ev.clientX - rect.left) / rect.width) * canvas.width);
    const y = Math.round(((ev.clientY - rect.top) / rect.height) * canvas.height);
    state.points.push([x, y]);
    drawOverlay();
    setStatus(L().markPoints(state.points.length));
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
    refreshHardwareBanner();
    dialog.showModal();
    requestAnimationFrame(() => drawLiveDashboard());
  }

  function closeDialog() {
    closeCameraStream();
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
    drawLiveDashboard();
    $('#live-camera-launch-btn')?.addEventListener('click', openDialog);
    $('#close-live-cam-dialog')?.addEventListener('click', closeDialog);
    $('#live-camera-dialog')?.addEventListener('click', (e) => {
      if (e.target === $('#live-camera-dialog')) closeDialog();
    });
    $('#live-camera-dialog')?.addEventListener('cancel', () => closeCameraStream());
    $('#live-open-cam-btn')?.addEventListener('click', toggleCamera);
    $('#live-reset-cal-btn')?.addEventListener('click', () => {
      state.points = [];
      drawOverlay();
      setStatus(L().markPoints(0));
      updateButtons();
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
