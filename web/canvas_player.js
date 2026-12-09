/* Browser <canvas> overlay + synchronized telemetry dashboard player. */
(function (root, factory) {
  const api = factory();
  if (typeof module !== 'undefined' && module.exports) {
    module.exports = api;
  }
  if (root) {
    root.TennisCanvasPlayer = api;
  }
})(typeof globalThis !== 'undefined' ? globalThis : this, function () {
  'use strict';

  const CONTACT_BADGE_HOLD_FRAMES = 10;
  const WALL_BADGE_HOLD_FRAMES = 12;
  const IMPACT_PULSE_FRAMES = 10;

  const INK = '#0f141a';
  const PANEL = '#1c242d';
  const PANEL_RAISED = '#28323e';
  const LINE = '#606c78';
  const TEXT = '#f8fafc';
  const MUTED = '#d2c6ba';
  const EMERALD = '#059669';
  const SKY = '#0284c7';
  const AMBER = '#d97706';
  const STROKE_PALETTE = [EMERALD, SKY, AMBER, '#0ebe7a', '#306fe5'];

  function strokeColor(index) {
    const idx = Math.max(0, Number(index) || 0);
    return STROKE_PALETTE[idx % STROKE_PALETTE.length];
  }

  function validWallXY(x, y) {
    return (
      typeof x === 'number' &&
      typeof y === 'number' &&
      Number.isFinite(x) &&
      Number.isFinite(y) &&
      x >= 0 &&
      x <= 1 &&
      y >= 0 &&
      y <= 1
    );
  }

  function wallToImage(inverseMatrix, u, v) {
    if (!Array.isArray(inverseMatrix) || inverseMatrix.length !== 3) return null;
    const r0 = inverseMatrix[0];
    const r1 = inverseMatrix[1];
    const r2 = inverseMatrix[2];
    if (!r0 || !r1 || !r2) return null;
    const w = r2[0] * u + r2[1] * v + r2[2];
    if (!Number.isFinite(w) || Math.abs(w) < 1e-9) return null;
    const x = (r0[0] * u + r0[1] * v + r0[2]) / w;
    const y = (r1[0] * u + r1[1] * v + r1[2]) / w;
    if (!Number.isFinite(x) || !Number.isFinite(y)) return null;
    return [x, y];
  }

  function computeVideoContentRect(videoWidth, videoHeight, boxWidth, boxHeight) {
    const vw = Math.max(1, Number(videoWidth) || 1);
    const vh = Math.max(1, Number(videoHeight) || 1);
    const bw = Math.max(1, Number(boxWidth) || 1);
    const bh = Math.max(1, Number(boxHeight) || 1);
    const scale = Math.min(bw / vw, bh / vh);
    const width = vw * scale;
    const height = vh * scale;
    const x = (bw - width) / 2;
    const y = (bh - height) / 2;
    return { x, y, width, height, scale };
  }

  function frameIndexFromMediaTime(mediaTime, fps, totalFrames) {
    const safeFps = Number(fps) > 0 ? Number(fps) : 30;
    const maxFrame = Math.max(0, (Number(totalFrames) || 1) - 1);
    const raw = Math.round((Number(mediaTime) || 0) * safeFps);
    return Math.max(0, Math.min(maxFrame, raw));
  }

  function ballTrailAtFrame(sortedFrames, ballXy, frameIndex, length = 15, maxStep = Infinity) {
    if (!Array.isArray(sortedFrames) || !sortedFrames.length || !ballXy) return [];
    let lo = 0;
    let hi = sortedFrames.length - 1;
    let pos = -1;
    while (lo <= hi) {
      const mid = (lo + hi) >> 1;
      if (sortedFrames[mid] <= frameIndex) {
        pos = mid;
        lo = mid + 1;
      } else {
        hi = mid - 1;
      }
    }
    if (pos < 0 || frameIndex - sortedFrames[pos] > 2) return [];
    const start = Math.max(0, pos - Math.max(1, length) + 1);
    const pts = [];
    let previousFrame = null;
    for (let i = start; i <= pos; i++) {
      const xy = ballXy[String(sortedFrames[i])];
      if (Array.isArray(xy) && xy.length === 2 && xy.every(Number.isFinite)) {
        const gap = previousFrame === null ? 0 : sortedFrames[i] - previousFrame;
        const prev = pts[pts.length - 1];
        if (prev && (gap > 2 || Math.hypot(xy[0] - prev[0], xy[1] - prev[1]) > maxStep * gap)) {
          pts.length = 0;
        } else if (pts.length >= 2) {
          const before = pts[pts.length - 2];
          const ax = prev[0] - before[0], ay = prev[1] - before[1];
          const bx = xy[0] - prev[0], by = xy[1] - prev[1];
          const scale = Math.hypot(ax, ay) * Math.hypot(bx, by);
          if (scale > 0 && (ax * bx + ay * by) / scale < -0.25) pts.length = 0;
        }
        pts.push([xy[0], xy[1]]);
        previousFrame = sortedFrames[i];
      }
    }
    return pts;
  }

  function computeFrameDashboardState(shots, unpairedWalls, frameIndex, opts = {}) {
    const contactHold = Number(opts.contactHoldFrames) || CONTACT_BADGE_HOLD_FRAMES;
    const wallHold = Number(opts.wallHoldFrames) || WALL_BADGE_HOLD_FRAMES;
    const list = Array.isArray(shots) ? shots : [];
    const unpaired = Array.isArray(unpairedWalls) ? unpairedWalls : [];

    const contacted = list.filter(
      s => typeof s?.contact_frame === 'number' && Number.isFinite(s.contact_frame) && s.contact_frame <= frameIndex
    );
    const impacted = contacted.filter(
      s => typeof s?.wall_impact_frame === 'number' && Number.isFinite(s.wall_impact_frame) && s.wall_impact_frame <= frameIndex
    );
    const validImpacts = impacted.filter(
      s => s.wall_impact_status !== 'outside_calibrated_wall' && validWallXY(s.wall_x, s.wall_y)
    );

    const visibleUnpaired = unpaired.filter(
      u =>
        u &&
        u.inside_wall !== false &&
        typeof u.wall_frame === 'number' &&
        Number.isFinite(u.wall_frame) &&
        u.wall_frame <= frameIndex &&
        Array.isArray(u.wall_uv) &&
        u.wall_uv.length === 2 &&
        validWallXY(u.wall_uv[0], u.wall_uv[1])
    );

    const forehands = contacted.filter(s => s.stroke_type === 'forehand').length;
    const backhands = contacted.filter(s => s.stroke_type === 'backhand').length;

    let latestContact = null;
    for (const s of contacted) {
      if (!latestContact || s.contact_frame > latestContact.contact_frame) latestContact = s;
    }
    const inFlightLatest =
      latestContact &&
      typeof latestContact.wall_impact_frame === 'number' &&
      latestContact.wall_impact_frame > frameIndex;
    let currentSpeed = null;
    if (!inFlightLatest && validImpacts.length > 0) {
      const latestValid = validImpacts[validImpacts.length - 1];
      const val = latestValid.ball_speed_kmh;
      if (typeof val === 'number' && Number.isFinite(val) && val > 0 && val < 250) {
        currentSpeed = val;
      }
    }

    let peakSpeed = null;
    for (const s of validImpacts) {
      const val = s.ball_speed_kmh;
      if (typeof val === 'number' && Number.isFinite(val) && val > 0 && val < 250) {
        if (peakSpeed === null || val > peakSpeed) peakSpeed = val;
      }
    }

    let activeWall = null;
    for (const s of impacted) {
      if (s.wall_impact_status !== 'paired') continue;
      const age = frameIndex - s.wall_impact_frame;
      if (age >= 0 && age < wallHold) {
        if (!activeWall || s.wall_impact_frame > activeWall.shot.wall_impact_frame) {
          activeWall = { shot: s, age };
        }
      }
    }

    let wallUnpairedOnly = null;
    for (const u of visibleUnpaired) {
      const age = frameIndex - u.wall_frame;
      if (age >= 0 && age < wallHold) {
        if (!wallUnpairedOnly || u.wall_frame > wallUnpairedOnly.wall_frame) {
          wallUnpairedOnly = u;
        }
      }
    }

    let activeContact = null;
    for (const s of contacted) {
      const age = frameIndex - s.contact_frame;
      if (age >= 0 && age < contactHold) {
        const alreadyWalled = typeof s.wall_impact_frame === 'number' && s.wall_impact_frame <= frameIndex;
        if (!alreadyWalled && (!activeContact || s.contact_frame > activeContact.shot.contact_frame)) {
          activeContact = { shot: s, age };
        }
      }
    }

    return {
      contacted,
      impacted,
      validImpacts,
      visibleUnpaired,
      forehands,
      backhands,
      currentSpeed,
      peakSpeed,
      activeContact,
      activeWall,
      wallUnpairedOnly,
    };
  }

  function roundRectPath(ctx, x, y, w, h, r) {
    const rad = Math.max(0, Math.min(r, w / 2, h / 2));
    ctx.beginPath();
    ctx.moveTo(x + rad, y);
    ctx.lineTo(x + w - rad, y);
    ctx.quadraticCurveTo(x + w, y, x + w, y + rad);
    ctx.lineTo(x + w, y + h - rad);
    ctx.quadraticCurveTo(x + w, y + h, x + w - rad, y + h);
    ctx.lineTo(x + rad, y + h);
    ctx.quadraticCurveTo(x, y + h, x, y + h - rad);
    ctx.lineTo(x, y + rad);
    ctx.quadraticCurveTo(x, y, x + rad, y);
    ctx.closePath();
  }

  function drawPulseRing(ctx, cx, cy, baseRadius, maxExtra, age, pulseFrames, color) {
    if (age < 0 || age >= pulseFrames) return;
    const progress = age / Math.max(1, pulseFrames - 1);
    const radius = baseRadius + maxExtra * progress;
    const alpha = 0.85 - 0.65 * progress;
    ctx.save();
    ctx.globalAlpha = alpha;
    ctx.strokeStyle = color;
    ctx.lineWidth = age < 3 ? 2 : 1;
    ctx.beginPath();
    ctx.arc(cx, cy, radius, 0, Math.PI * 2);
    ctx.stroke();
    ctx.restore();
  }

  function drawBadge(ctx, originX, originY, maxWidth, message, accent, row) {
    ctx.save();
    ctx.font = '700 13px system-ui, -apple-system, Segoe UI, sans-serif';
    const textW = ctx.measureText(message).width;
    const w = Math.min(Math.max(40, maxWidth - 24), textW + 28);
    const h = 28;
    const x = originX + 12;
    const y = originY + 12 + row * 36;
    ctx.fillStyle = 'rgba(15, 20, 26, 0.88)';
    roundRectPath(ctx, x, y, w, h, 8);
    ctx.fill();
    ctx.fillStyle = accent;
    ctx.fillRect(x, y + 6, 4, h - 12);
    ctx.fillStyle = TEXT;
    ctx.textBaseline = 'middle';
    ctx.fillText(message, x + 12, y + h / 2, w - 18);
    ctx.restore();
  }

  function syncCanvasBacking(canvas) {
    if (!canvas) return;
    const rect = canvas.getBoundingClientRect();
    const dpr = Math.max(1, window.devicePixelRatio || 1);
    const w = Math.max(1, Math.round(rect.width * dpr));
    const h = Math.max(1, Math.round(rect.height * dpr));
    if (canvas.width !== w || canvas.height !== h) {
      canvas.width = w;
      canvas.height = h;
    }
  }

  function drawOverlayCanvas({
    canvas,
    overlay,
    dashState,
    frameIndex,
    sortedBallFrames,
    fallbackWidth,
    fallbackHeight,
  }) {
    if (!canvas || !overlay) return;
    const ctx = canvas.getContext('2d');
    if (!ctx) return;
    const dpr = Math.max(1, window.devicePixelRatio || 1);
    const boxW = canvas.width / dpr;
    const boxH = canvas.height / dpr;
    ctx.setTransform(dpr, 0, 0, dpr, 0, 0);
    ctx.clearRect(0, 0, boxW, boxH);
    if (boxW <= 2 || boxH <= 2) return;

    const srcW = Number(overlay.frame_width) || fallbackWidth || boxW;
    const srcH = Number(overlay.frame_height) || fallbackHeight || boxH;
    const rect = computeVideoContentRect(srcW, srcH, boxW, boxH);
    const mapX = x => rect.x + x * rect.scale;
    const mapY = y => rect.y + y * rect.scale;

    // 1. Calibrated wall polygon
    const wallPts = overlay.wall_points;
    if (Array.isArray(wallPts) && wallPts.length >= 3) {
      ctx.save();
      ctx.strokeStyle = '#add8f4';
      ctx.lineWidth = 2;
      ctx.beginPath();
      wallPts.forEach(([wx, wy], i) => {
        if (i === 0) ctx.moveTo(mapX(wx), mapY(wy));
        else ctx.lineTo(mapX(wx), mapY(wy));
      });
      ctx.closePath();
      ctx.stroke();
      ctx.restore();
    }

    // 2. Unpaired + paired wall impacts
    const inv = overlay.wall_inverse_matrix;
    if (inv && dashState) {
      for (const u of dashState.visibleUnpaired || []) {
        const imgPt = wallToImage(inv, u.wall_uv[0], u.wall_uv[1]);
        if (!imgPt) continue;
        const cx = mapX(imgPt[0]);
        const cy = mapY(imgPt[1]);
        const age = frameIndex - u.wall_frame;
        drawPulseRing(ctx, cx, cy, 6, 10, age, IMPACT_PULSE_FRAMES, MUTED);
        ctx.save();
        ctx.fillStyle = INK;
        ctx.strokeStyle = MUTED;
        ctx.lineWidth = 1.5;
        ctx.beginPath();
        ctx.arc(cx, cy, 6, 0, Math.PI * 2);
        ctx.fill();
        ctx.stroke();
        ctx.fillStyle = MUTED;
        ctx.beginPath();
        ctx.arc(cx, cy, 2, 0, Math.PI * 2);
        ctx.fill();
        ctx.restore();
      }

      for (let i = 0; i < (dashState.impacted || []).length; i++) {
        const s = dashState.impacted[i];
        if (!validWallXY(s.wall_x, s.wall_y)) continue;
        const imgPt = wallToImage(inv, s.wall_x, s.wall_y);
        if (!imgPt) continue;
        const cx = mapX(imgPt[0]);
        const cy = mapY(imgPt[1]);
        const sid = Number(s.stroke_id || i + 1);
        const color = strokeColor(sid - 1);
        const age = frameIndex - s.wall_impact_frame;
        drawPulseRing(ctx, cx, cy, 8, 12, age, IMPACT_PULSE_FRAMES, color);
        ctx.save();
        ctx.fillStyle = INK;
        ctx.strokeStyle = color;
        ctx.lineWidth = 1.5;
        ctx.beginPath();
        ctx.arc(cx, cy, 10, 0, Math.PI * 2);
        ctx.fill();
        ctx.stroke();
        ctx.fillStyle = TEXT;
        ctx.font = '700 9.5px system-ui, sans-serif';
        ctx.textAlign = 'center';
        ctx.textBaseline = 'middle';
        ctx.fillText(String(sid), cx, cy);
        ctx.restore();
      }
    }

    // 3. Pose skeleton
    const poseCoords = overlay.poses?.[String(frameIndex)];
    const conns = overlay.pose_connections || [];
    if (Array.isArray(poseCoords)) {
      ctx.save();
      ctx.strokeStyle = '#34d399';
      ctx.lineWidth = 2.5;
      for (const [a, b] of conns) {
        const pa = poseCoords[a];
        const pb = poseCoords[b];
        if (pa && pb) {
          ctx.beginPath();
          ctx.moveTo(mapX(pa[0]), mapY(pa[1]));
          ctx.lineTo(mapX(pb[0]), mapY(pb[1]));
          ctx.stroke();
        }
      }
      ctx.fillStyle = '#ffffff';
      for (const pt of poseCoords) {
        if (!pt) continue;
        ctx.beginPath();
        ctx.arc(mapX(pt[0]), mapY(pt[1]), 3.5, 0, Math.PI * 2);
        ctx.fill();
      }
      ctx.restore();
    }

    // 4. Ball trail
    const trail = ballTrailAtFrame(sortedBallFrames || [], overlay.ball_xy, frameIndex, 15, Math.hypot(srcW, srcH) * 0.08);
    if (trail.length) {
      ctx.save();
      ctx.strokeStyle = EMERALD;
      ctx.lineWidth = 2;
      if (trail.length > 1) {
        ctx.beginPath();
        trail.forEach(([bx, by], i) => {
          if (i === 0) ctx.moveTo(mapX(bx), mapY(by));
          else ctx.lineTo(mapX(bx), mapY(by));
        });
        ctx.stroke();
      }
      const [lx, ly] = trail[trail.length - 1];
      ctx.beginPath();
      ctx.arc(mapX(lx), mapY(ly), 5.5, 0, Math.PI * 2);
      ctx.stroke();
      ctx.restore();
    }

    // 5. Event badges (LTR badges inside video content rect)
    if (!dashState) return;
    let wallBadgeActive = false;
    const pairedFrame = dashState.activeWall?.shot.wall_impact_frame;
    const unpairedFrame = dashState.wallUnpairedOnly?.wall_frame;
    if (dashState.activeWall && (unpairedFrame === undefined || pairedFrame >= unpairedFrame)) {
      const s = dashState.activeWall.shot;
      const spd = typeof s.ball_speed_kmh === 'number' ? `  ${Math.round(s.ball_speed_kmh)} KM/H` : '';
      drawBadge(ctx, rect.x, rect.y, rect.width, `WALL #${s.stroke_id}${spd}`, SKY, 0);
      wallBadgeActive = true;
    } else if (dashState.wallUnpairedOnly) {
      drawBadge(ctx, rect.x, rect.y, rect.width, 'WALL HIT (UNPAIRED)', MUTED, 0);
      wallBadgeActive = true;
    }
    if (dashState.activeContact) {
      const s = dashState.activeContact.shot;
      drawBadge(
        ctx,
        rect.x,
        rect.y,
        rect.width,
        `CONTACT #${s.stroke_id} ${String(s.stroke_type || '').toUpperCase()}`,
        EMERALD,
        wallBadgeActive ? 1 : 0
      );
    }
  }

  function drawKpiTile(ctx, x, y, w, h, label, value, sub) {
    ctx.fillStyle = PANEL_RAISED;
    roundRectPath(ctx, x, y, w, h, 8);
    ctx.fill();
    ctx.fillStyle = MUTED;
    ctx.font = '700 9.5px system-ui, sans-serif';
    ctx.fillText(label, x + 10, y + 15, w - 18);
    ctx.fillStyle = TEXT;
    ctx.font = '800 20px system-ui, sans-serif';
    ctx.fillText(value, x + 10, y + 43, w - 18);
    if (sub) {
      ctx.fillStyle = MUTED;
      ctx.font = '600 9.5px system-ui, sans-serif';
      ctx.fillText(sub, x + 10, y + h - 9, w - 18);
    }
  }

  function drawSpeedHistoryChart(ctx, x, y, w, h, validImpacts) {
    ctx.fillStyle = PANEL;
    roundRectPath(ctx, x, y, w, h, 8);
    ctx.fill();
    ctx.fillStyle = MUTED;
    ctx.font = '700 9.5px system-ui, sans-serif';
    ctx.fillText('ESTIMATED SPEED HISTORY', x + 10, y + 15, w - 95);
    const items = (validImpacts || [])
      .filter(s => typeof s.ball_speed_kmh === 'number' && s.ball_speed_kmh > 0 && s.ball_speed_kmh < 250)
      .map((s, idx) => ({ id: s.stroke_id || idx + 1, speed: s.ball_speed_kmh }));
    if (!items.length) {
      ctx.fillStyle = MUTED;
      ctx.font = '500 10.5px system-ui, sans-serif';
      ctx.fillText('No paired wall estimates yet', x + 10, y + 40, w - 20);
      return;
    }
    const maxVal = Math.max(...items.map(it => it.speed));
    ctx.fillStyle = EMERALD;
    ctx.font = '700 9.5px system-ui, sans-serif';
    ctx.textAlign = 'right';
    ctx.fillText(`MAX ${Math.round(maxVal)} KM/H`, x + w - 10, y + 15);
    ctx.textAlign = 'left';

    const scaleMax = Math.max(40, maxVal * 1.25);
    const gTop = y + 32;
    const gBot = y + h - 18;
    const gH = Math.max(10, gBot - gTop);
    const avail = Math.max(10, w - 24);
    const barW = Math.max(8, Math.min(26, Math.floor(avail / Math.max(items.length * 1.8, 1))));
    const gap = Math.max(6, Math.floor((avail - barW * items.length) / Math.max(items.length, 1)));
    items.forEach((it, idx) => {
      const bx = x + 12 + idx * (barW + gap);
      if (bx + barW > x + w - 8) return;
      const bh = Math.max(4, Math.min(gH, (it.speed / scaleMax) * gH));
      const by = gBot - bh;
      ctx.fillStyle = strokeColor(Number(it.id) - 1);
      roundRectPath(ctx, bx, by, barW, bh, 3);
      ctx.fill();
      ctx.fillStyle = TEXT;
      ctx.font = '700 8.5px system-ui, sans-serif';
      ctx.textAlign = 'center';
      ctx.fillText(String(Math.round(it.speed)), bx + barW / 2, by - 3);
      ctx.fillStyle = MUTED;
      ctx.font = '600 9px system-ui, sans-serif';
      ctx.fillText(String(it.id), bx + barW / 2, gBot + 11);
    });
    ctx.textAlign = 'left';
  }

  function drawWallPlacementMap(ctx, x, y, w, h, dashState, frameIndex) {
    ctx.fillStyle = PANEL;
    roundRectPath(ctx, x, y, w, h, 10);
    ctx.fill();
    ctx.fillStyle = MUTED;
    ctx.font = '700 10px system-ui, sans-serif';
    ctx.fillText('WALL PLACEMENT', x + 10, y + 16, w - 20);

    const wx = x + 12;
    const wy = y + 24;
    const ww = Math.max(20, w - 24);
    const wh = Math.max(20, h - 34);
    ctx.fillStyle = '#3d4831';
    roundRectPath(ctx, wx, wy, ww, wh, 6);
    ctx.fill();
    ctx.strokeStyle = LINE;
    ctx.lineWidth = 1;
    ctx.stroke();

    ctx.save();
    ctx.beginPath();
    ctx.rect(wx, wy, ww, wh);
    ctx.clip();

    for (const u of dashState.visibleUnpaired || []) {
      const px = wx + u.wall_uv[0] * ww;
      const py = wy + u.wall_uv[1] * wh;
      const age = frameIndex - u.wall_frame;
      drawPulseRing(ctx, px, py, 8, 12, age, IMPACT_PULSE_FRAMES, MUTED);
      ctx.fillStyle = INK;
      ctx.strokeStyle = MUTED;
      ctx.lineWidth = 1.5;
      ctx.beginPath();
      ctx.arc(px, py, 7.5, 0, Math.PI * 2);
      ctx.fill();
      ctx.stroke();
    }

    (dashState.validImpacts || []).forEach((s, idx) => {
      const px = wx + s.wall_x * ww;
      const py = wy + s.wall_y * wh;
      const sid = Number(s.stroke_id || idx + 1);
      const color = strokeColor(sid - 1);
      const age = frameIndex - s.wall_impact_frame;
      drawPulseRing(ctx, px, py, 11, 15, age, IMPACT_PULSE_FRAMES, color);
      ctx.fillStyle = INK;
      ctx.strokeStyle = color;
      ctx.lineWidth = 2;
      ctx.beginPath();
      ctx.arc(px, py, 10.5, 0, Math.PI * 2);
      ctx.fill();
      ctx.stroke();
      ctx.fillStyle = TEXT;
      ctx.font = '700 11px system-ui, sans-serif';
      ctx.textAlign = 'center';
      ctx.textBaseline = 'middle';
      ctx.fillText(String(sid), px, py);
    });
    ctx.restore();
  }

  function drawDashboardCanvas({ canvas, dashState, frameIndex, fps, totalFrames, footerText }) {
    if (!canvas || !dashState) return;
    const ctx = canvas.getContext('2d');
    if (!ctx) return;
    const dpr = Math.max(1, window.devicePixelRatio || 1);
    const w = canvas.width / dpr;
    const h = canvas.height / dpr;
    ctx.setTransform(dpr, 0, 0, dpr, 0, 0);
    ctx.fillStyle = INK;
    ctx.fillRect(0, 0, w, h);
    if (w <= 20 || h <= 20) return;

    const vw = 720;
    const vh = 240;
    const pad = 10;
    const gap = 8;
    const safeFps = Number(fps) > 0 ? Number(fps) : 30;
    const elapsed = Math.max(0, Number(frameIndex) || 0) / safeFps;

    ctx.save();
    ctx.scale(w / vw, h / vh);
    ctx.direction = 'ltr';
    ctx.fillStyle = TEXT;
    ctx.font = '700 12px system-ui, sans-serif';
    ctx.fillText('TENNIS AI COACH', pad, 22);
    ctx.fillStyle = EMERALD;
    ctx.font = '700 12px system-ui, sans-serif';
    ctx.textAlign = 'right';
    ctx.fillText(`${elapsed.toFixed(1)}s`, vw - pad, 22);
    ctx.textAlign = 'left';

    const kpiTop = 34;
    const kpiH = 74;
    const tileW = (vw - pad * 2 - gap * 2) / 3;
    const wallSub = (dashState.visibleUnpaired || []).length
      ? `walls: ${dashState.impacted.length} paired (+${dashState.visibleUnpaired.length})`
      : `paired wall impacts: ${dashState.impacted.length}`;

    drawKpiTile(ctx, pad, kpiTop, tileW, kpiH, 'DETECTED CONTACTS', String(dashState.contacted.length), wallSub);
    drawKpiTile(ctx, pad + tileW + gap, kpiTop, tileW, kpiH, 'FOREHAND / BACKHAND', `${dashState.forehands} / ${dashState.backhands}`, '');
    drawKpiTile(
      ctx,
      pad + (tileW + gap) * 2,
      kpiTop,
      tileW,
      kpiH,
      'ESTIMATED SPEED',
      dashState.currentSpeed !== null ? `${Math.round(dashState.currentSpeed)} km/h` : '--',
      dashState.peakSpeed !== null ? `peak: ${Math.round(dashState.peakSpeed)} km/h` : 'peak: -- km/h'
    );

    const botTop = kpiTop + kpiH + 8;
    const botH = vh - botTop - 16;
    const leftW = Math.round((vw - pad * 2 - gap) * 0.56);
    const rightW = vw - pad * 2 - gap - leftW;
    drawSpeedHistoryChart(ctx, pad, botTop, leftW, botH, dashState.validImpacts);
    drawWallPlacementMap(ctx, pad + leftW + gap, botTop, rightW, botH, dashState, frameIndex);

    ctx.fillStyle = MUTED;
    ctx.font = '500 9px system-ui, sans-serif';
    ctx.textAlign = 'right';
    const foot = footerText != null ? String(footerText) : `frame ${frameIndex} / ${Math.max((Number(totalFrames) || 1) - 1, 0)}`;
    ctx.fillText(foot, vw - pad, vh - 4);
    ctx.textAlign = 'left';
    ctx.restore();
  }

  class TennisCanvasPlayer {
    constructor({ video, overlayCanvas, dashboardCanvas, result, overlay }) {
      this.video = video;
      this.overlayCanvas = overlayCanvas;
      this.dashboardCanvas = dashboardCanvas;
      this.result = result || {};
      this.overlay = overlay || {};
      this.destroyed = false;
      this._rvfcHandle = null;
      this._rafHandle = null;
      this._lastDrawnFrame = -1;

      this._sortedBallFrames = Object.keys(this.overlay.ball_xy || {})
        .map(Number)
        .filter(Number.isFinite)
        .sort((a, b) => a - b);

      this._onMediaSync = () => {
        if (this.destroyed) return;
        const frameIdx = frameIndexFromMediaTime(
          this.video.currentTime,
          this._fps(),
          this._totalFrames()
        );
        this.renderAtFrame(frameIdx);
      };

      ['loadeddata', 'seeked', 'pause', 'timeupdate'].forEach(ev =>
        this.video.addEventListener(ev, this._onMediaSync)
      );

      this._resizeObserver = typeof ResizeObserver !== 'undefined'
        ? new ResizeObserver(() => this.resize())
        : null;
      if (this._resizeObserver) {
        if (this.overlayCanvas.parentElement) {
          this._resizeObserver.observe(this.overlayCanvas.parentElement);
        }
        this._resizeObserver.observe(this.dashboardCanvas);
      }

      this.resize();
      this._scheduleLoop();
    }

    _fps() {
      return Number(this.overlay.fps) || Number(this.result.summary?.fps) || 30;
    }

    _totalFrames() {
      return Number(this.overlay.total_frames) || 1;
    }

    resize() {
      if (this.destroyed) return;
      this._syncCanvasBacking(this.overlayCanvas);
      this._syncCanvasBacking(this.dashboardCanvas);
      const frameIdx = this._lastDrawnFrame >= 0
        ? this._lastDrawnFrame
        : frameIndexFromMediaTime(this.video.currentTime, this._fps(), this._totalFrames());
      this.renderAtFrame(frameIdx);
    }

    _syncCanvasBacking(canvas) {
      syncCanvasBacking(canvas);
    }

    _scheduleLoop() {
      if (this.destroyed) return;
      if (typeof this.video.requestVideoFrameCallback === 'function') {
        this._rvfcHandle = this.video.requestVideoFrameCallback((_now, metadata) => {
          if (this.destroyed) return;
          const frameIdx = frameIndexFromMediaTime(
            metadata?.mediaTime ?? this.video.currentTime,
            this._fps(),
            this._totalFrames()
          );
          if (frameIdx !== this._lastDrawnFrame) {
            this.renderAtFrame(frameIdx);
          }
          this._scheduleLoop();
        });
      } else {
        this._rafHandle = requestAnimationFrame(() => {
          if (this.destroyed) return;
          const frameIdx = frameIndexFromMediaTime(
            this.video.currentTime,
            this._fps(),
            this._totalFrames()
          );
          if (frameIdx !== this._lastDrawnFrame) {
            this.renderAtFrame(frameIdx);
          }
          this._scheduleLoop();
        });
      }
    }

    renderAtFrame(frameIndex) {
      if (this.destroyed) return;
      this._lastDrawnFrame = frameIndex;
      const shots = this.result.shots || [];
      const unpaired = this.result.debug?.unpaired_walls || [];
      const dashState = computeFrameDashboardState(shots, unpaired, frameIndex);
      this._drawOverlay(frameIndex, dashState);
      this._drawDashboard(frameIndex, dashState);
    }

    _drawOverlay(frameIndex, dashState) {
      drawOverlayCanvas({
        canvas: this.overlayCanvas,
        overlay: this.overlay,
        dashState,
        frameIndex,
        sortedBallFrames: this._sortedBallFrames,
        fallbackWidth: this.video.videoWidth,
        fallbackHeight: this.video.videoHeight,
      });
    }

    _drawDashboard(frameIndex, dashState) {
      drawDashboardCanvas({
        canvas: this.dashboardCanvas,
        dashState,
        frameIndex,
        fps: this._fps(),
        totalFrames: this._totalFrames(),
      });
    }

    destroy() {
      if (this.destroyed) return;
      this.destroyed = true;
      if (this._rvfcHandle !== null && typeof this.video.cancelVideoFrameCallback === 'function') {
        this.video.cancelVideoFrameCallback(this._rvfcHandle);
      }
      if (this._rafHandle !== null) {
        cancelAnimationFrame(this._rafHandle);
      }
      if (this._resizeObserver) {
        this._resizeObserver.disconnect();
      }
      ['loadeddata', 'seeked', 'pause', 'timeupdate'].forEach(ev =>
        this.video.removeEventListener(ev, this._onMediaSync)
      );
      [this.overlayCanvas, this.dashboardCanvas].forEach(c => {
        const ctx = c?.getContext('2d');
        if (ctx) ctx.clearRect(0, 0, c.width, c.height);
      });
    }
  }

  return {
    CONTACT_BADGE_HOLD_FRAMES,
    WALL_BADGE_HOLD_FRAMES,
    IMPACT_PULSE_FRAMES,
    wallToImage,
    computeVideoContentRect,
    frameIndexFromMediaTime,
    ballTrailAtFrame,
    computeFrameDashboardState,
    syncCanvasBacking,
    drawOverlayCanvas,
    drawDashboardCanvas,
    TennisCanvasPlayer,
  };
});
