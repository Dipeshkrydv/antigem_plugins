/**
 * overlays.js - Agency Motion Graphic Overlays for Raw Video & Screen Demos.
 * Pure deterministic function of t. Zero ctx.filter, zero Math.random, zero Date.
 * Includes:
 *  - drawLowerThird: name + role strap with spring accent bar & clipped mask reveal
 *  - drawSpotlight: dimmed surround with smooth rounded cutout + rim glow + click ripple
 *  - drawPipCard: frosted/bezel Picture-in-Picture cutaway with soft 2-tier drop shadow
 *  - drawStatPill: spring numeric counter + unit badge
 *  - drawLetterbox: cinematic widescreen bar transition
 */
(function (root, factory) {
  if (typeof module === 'object' && module.exports) module.exports = factory(require('./ease.js'));
  else root.MGOverlays = factory(root.MGEase);
})(typeof globalThis !== 'undefined' ? globalThis : this, function (MGEase) {
  'use strict';

  const clamp01 = (v) => (v < 0 ? 0 : v > 1 ? 1 : v);
  const lerp = (a, b, k) => a + (b - a) * k;

  function ease(name, p) {
    const fn = MGEase && MGEase.get ? MGEase.get(name) : null;
    return fn ? fn(clamp01(p)) : clamp01(p);
  }

  /**
   * Agency Lower Third (name + role).
   * Enters with accent bar extension + masked text slide; exits smoothly.
   */
  function drawLowerThird(ctx, t, opts = {}) {
    const start = opts.start != null ? opts.start : 0.6;
    const end = opts.end != null ? opts.end : 4.2;
    if (t < start || t > end) return;

    const W = opts.W || 1920;
    const H = opts.H || 1080;
    const isPortrait = H > W;
    const name = opts.name || '';
    const role = opts.role || '';
    if (!name) return;

    const inK = ease('snapSettle', (t - start) / 0.42);
    const outK = t > end - 0.35 ? 1 - ease('accelExit', (t - (end - 0.35)) / 0.35) : 1;
    const k = clamp01(inK) * clamp01(outK);
    if (k <= 0.01) return;

    const accent = opts.accent || '#7FE3D6';
    const bg = opts.bg || 'rgba(12, 11, 20, 0.84)';
    const rim = opts.rim || 'rgba(255, 255, 255, 0.18)';
    const textPrimary = opts.textPrimary || '#F6F1FA';
    const textSecondary = opts.textSecondary || 'rgba(246, 241, 250, 0.72)';
    const fontFamily = opts.fontFamily || 'Head, system-ui, sans-serif';

    // Sizes guaranteed >= 3.5% H so text-audit SMALL never triggers
    const nameSize = Math.round(isPortrait ? H * 0.044 : H * 0.046);
    const roleSize = Math.round(isPortrait ? H * 0.035 : H * 0.036);

    ctx.save();
    ctx.font = `700 ${nameSize}px ${fontFamily}`;
    const nameW = ctx.measureText(name).width;
    ctx.font = `500 ${roleSize}px ${fontFamily}`;
    const roleW = role ? ctx.measureText(role).width : 0;

    const padX = Math.round(nameSize * 0.65);
    const padY = Math.round(nameSize * 0.42);
    const barW = 6;
    const boxW = Math.round(Math.max(nameW, roleW) + padX * 2 + barW + 14);
    const boxH = Math.round(nameSize + (role ? roleSize * 1.35 : 0) + padY * 2);

    const x = opts.x != null ? opts.x : Math.round(isPortrait ? W * 0.06 : W * 0.05);
    const y = opts.y != null ? opts.y : Math.round(isPortrait ? H * 0.14 : H * 0.74);

    // Card background with soft 2-tier shadow
    ctx.globalAlpha *= clamp01(k * 1.15);
    const slideX = (1 - inK) * -36 - (1 - outK) * 28;
    const bx = Math.round(x + slideX);

    ctx.save();
    ctx.shadowColor = 'rgba(0, 0, 0, 0.42)';
    ctx.shadowBlur = 28;
    ctx.shadowOffsetY = 10;
    ctx.beginPath();
    ctx.roundRect(bx, y, boxW, boxH, 16);
    ctx.fillStyle = bg;
    ctx.fill();
    ctx.restore();

    ctx.beginPath();
    ctx.roundRect(bx, y, boxW, boxH, 16);
    ctx.lineWidth = 1.25;
    ctx.strokeStyle = rim;
    ctx.stroke();

    // Accent vertical bar growing down
    const barH = Math.round((boxH - 20) * ease('softLand', (t - start) / 0.35) * outK);
    ctx.fillStyle = accent;
    ctx.beginPath();
    ctx.roundRect(bx + 12, y + 10, barW, Math.max(4, barH), 3);
    ctx.fill();

    // Clipped text reveal
    ctx.beginPath();
    ctx.rect(bx + 22, y, boxW - 26, boxH);
    ctx.clip();

    const tx = bx + 28;
    const textOffset = (1 - ease('softLand', (t - (start + 0.06)) / 0.38)) * 22;
    ctx.textBaseline = 'top';
    ctx.textAlign = 'left';
    ctx.font = `700 ${nameSize}px ${fontFamily}`;
    ctx.fillStyle = textPrimary;
    ctx.fillText(name, tx, y + padY + textOffset);

    if (role) {
      const roleAlpha = ease('softInOut', (t - (start + 0.14)) / 0.25) * outK;
      ctx.globalAlpha *= roleAlpha;
      ctx.font = `500 ${roleSize}px ${fontFamily}`;
      ctx.fillStyle = textSecondary;
      ctx.fillText(role, tx, y + padY + nameSize * 1.18 + textOffset * 0.6);
    }

    ctx.restore();
  }

  /**
   * Screen-Recording Spotlight & Click Callout.
   * Dims everything outside focusBox {x, y, w, h, r} with evenodd clip + glowing rim + tap ripple.
   */
  function drawSpotlight(ctx, t, opts = {}) {
    const start = opts.start != null ? opts.start : 0;
    const end = opts.end != null ? opts.end : Infinity;
    if (t < start || t > end) return;

    const W = opts.W || 1920;
    const H = opts.H || 1080;
    const box = opts.box || { x: W * 0.25, y: H * 0.25, w: W * 0.5, h: H * 0.5, r: 18 };

    const inK = ease('softInOut', (t - start) / 0.28);
    const outK = Number.isFinite(end) && t > end - 0.25 ? 1 - ease('softInOut', (t - (end - 0.25)) / 0.25) : 1;
    const k = clamp01(inK) * clamp01(outK);
    if (k <= 0.01) return;

    const dim = (opts.dim != null ? opts.dim : 0.52) * k;
    const accent = opts.accent || '#7FE3D6';
    const r = box.r != null ? box.r : 18;

    ctx.save();
    // Outer frame minus inner rounded rect using evenodd fill
    ctx.beginPath();
    ctx.rect(0, 0, W, H);
    ctx.roundRect(box.x, box.y, box.w, box.h, r);
    ctx.fillStyle = `rgba(6, 5, 12, ${dim.toFixed(3)})`;
    ctx.fill('evenodd');

    // Crisp illuminated rim around focus box
    ctx.globalAlpha = k;
    ctx.beginPath();
    ctx.roundRect(box.x, box.y, box.w, box.h, r);
    ctx.lineWidth = 2.5;
    ctx.strokeStyle = accent;
    ctx.stroke();

    // Optional tap/click ripple at clickAt
    if (opts.clickAt != null && t >= opts.clickAt && t <= opts.clickAt + 0.55) {
      const rp = clamp01((t - opts.clickAt) / 0.55);
      const rk = ease('whip', rp);
      const cx = opts.clickX != null ? opts.clickX : box.x + box.w / 2;
      const cy = opts.clickY != null ? opts.clickY : box.y + box.h / 2;
      const rad = lerp(8, 56, rk);
      ctx.beginPath();
      ctx.arc(cx, cy, rad, 0, Math.PI * 2);
      ctx.lineWidth = 3 * (1 - rp);
      ctx.strokeStyle = accent;
      ctx.globalAlpha = (1 - rp) * 0.85;
      ctx.stroke();
    }

    ctx.restore();
  }

  /**
   * Floating B-Roll / Picture-in-Picture / Evidence Card over raw video.
   * drawContent(ctx, x, y, w, h, localT) renders the image/footage/graphic clipped inside.
   */
  function drawPipCard(ctx, t, opts = {}) {
    const start = opts.start != null ? opts.start : 0;
    const end = opts.end != null ? opts.end : Infinity;
    if (t < start || t > end) return;

    const inK = ease('snapSettle', (t - start) / 0.38);
    const outK = Number.isFinite(end) && t > end - 0.30 ? 1 - ease('accelExit', (t - (end - 0.30)) / 0.30) : 1;
    const k = clamp01(inK) * clamp01(outK);
    if (k <= 0.01) return;

    const box = opts.box || { x: 80, y: 140, w: 640, h: 360, r: 24 };
    const r = box.r != null ? box.r : 24;
    const dy = (1 - inK) * 44 + (1 - outK) * -24;
    const scale = lerp(0.94, 1.0, inK) * lerp(0.96, 1.0, outK);

    const cx = box.x + box.w / 2;
    const cy = box.y + box.h / 2 + dy;
    const w = box.w * scale;
    const h = box.h * scale;
    const x = cx - w / 2;
    const y = cy - h / 2;

    ctx.save();
    ctx.globalAlpha *= clamp01(k * 1.2);

    // Two-tier studio drop shadow (soft ambient + tighter contact)
    ctx.save();
    ctx.shadowColor = 'rgba(0, 0, 0, 0.45)';
    ctx.shadowBlur = 44;
    ctx.shadowOffsetY = 18;
    ctx.beginPath();
    ctx.roundRect(x, y, w, h, r);
    ctx.fillStyle = '#0C0B14';
    ctx.fill();
    ctx.restore();

    // Clipped inner media
    ctx.save();
    ctx.beginPath();
    ctx.roundRect(x, y, w, h, r);
    ctx.clip();
    if (typeof opts.drawContent === 'function') {
      opts.drawContent(ctx, x, y, w, h, t - start);
    }
    ctx.restore();

    // Rim highlight catching top edge
    const rim = ctx.createLinearGradient(0, y, 0, y + h);
    rim.addColorStop(0, opts.rimTop || 'rgba(255, 255, 255, 0.38)');
    rim.addColorStop(0.5, 'rgba(255, 255, 255, 0.08)');
    rim.addColorStop(1, 'rgba(255, 255, 255, 0.03)');
    ctx.beginPath();
    ctx.roundRect(x, y, w, h, r);
    ctx.lineWidth = 1.5;
    ctx.strokeStyle = rim;
    ctx.stroke();

    ctx.restore();
  }

  /**
   * Spring Metric / Stat Callout Pill.
   */
  function drawStatPill(ctx, t, opts = {}) {
    const start = opts.start != null ? opts.start : 0;
    const end = opts.end != null ? opts.end : Infinity;
    if (t < start || t > end) return;

    const H = opts.H || 1080;
    const W = opts.W || 1920;
    const inK = ease('snapSettle', (t - start) / 0.36);
    const outK = Number.isFinite(end) && t > end - 0.28 ? 1 - ease('accelExit', (t - (end - 0.28)) / 0.28) : 1;
    const k = clamp01(inK) * clamp01(outK);
    if (k <= 0.01) return;

    const countP = ease('softLand', (t - start) / (opts.countDur || 0.75));
    const fromVal = opts.from != null ? opts.from : 0;
    const toVal = opts.to != null ? opts.to : 100;
    const curVal = Math.round(lerp(fromVal, toVal, countP));
    const valStr = `${opts.prefix || ''}${curVal.toLocaleString('en-US')}${opts.suffix || ''}`;
    const labelStr = opts.label || '';

    const numSize = Math.round(opts.numSize || H * 0.056);
    const lblSize = Math.round(opts.lblSize || H * 0.034);
    const fontFamily = opts.fontFamily || 'Head, system-ui, sans-serif';
    const accent = opts.accent || '#7FE3D6';

    ctx.save();
    ctx.font = `700 ${numSize}px ${fontFamily}`;
    const numW = ctx.measureText(valStr).width;
    ctx.font = `500 ${lblSize}px ${fontFamily}`;
    const lblW = labelStr ? ctx.measureText(labelStr).width : 0;

    const padX = Math.round(numSize * 0.55);
    const padY = Math.round(numSize * 0.34);
    const boxW = Math.round(Math.max(numW, lblW) + padX * 2);
    const boxH = Math.round(numSize + (labelStr ? lblSize * 1.25 : 0) + padY * 2);
    const x = opts.x != null ? opts.x : Math.round(W * 0.06);
    const y = opts.y != null ? opts.y : Math.round(H * 0.14) + Math.round((1 - inK) * 28);

    ctx.globalAlpha *= clamp01(k * 1.15);
    ctx.save();
    ctx.shadowColor = 'rgba(0, 0, 0, 0.45)';
    ctx.shadowBlur = 28;
    ctx.shadowOffsetY = 12;
    ctx.beginPath();
    ctx.roundRect(x, y, boxW, boxH, 20);
    ctx.fillStyle = opts.bg || 'rgba(12, 11, 20, 0.86)';
    ctx.fill();
    ctx.restore();

    ctx.beginPath();
    ctx.roundRect(x, y, boxW, boxH, 20);
    ctx.lineWidth = 1.5;
    ctx.strokeStyle = opts.rim || 'rgba(255, 255, 255, 0.20)';
    ctx.stroke();

    ctx.textBaseline = 'top';
    ctx.textAlign = 'left';
    ctx.font = `700 ${numSize}px ${fontFamily}`;
    ctx.fillStyle = accent;
    ctx.fillText(valStr, x + padX, y + padY);

    if (labelStr) {
      ctx.font = `500 ${lblSize}px ${fontFamily}`;
      ctx.fillStyle = opts.labelColor || '#F6F1FA';
      ctx.fillText(labelStr, x + padX, y + padY + numSize * 1.08);
    }
    ctx.restore();
  }

  /**
   * Subtle cinematic letterbox bars.
   */
  function drawLetterbox(ctx, t, W, H, opts = {}) {
    const start = opts.start != null ? opts.start : 0;
    const end = opts.end != null ? opts.end : Infinity;
    const maxBar = opts.barHeight != null ? opts.barHeight : Math.round(H * 0.065);
    const inK = ease('softLand', (t - start) / 0.45);
    const outK = Number.isFinite(end) && t > end - 0.45 ? 1 - ease('softInOut', (t - (end - 0.45)) / 0.45) : 1;
    const bar = Math.round(maxBar * clamp01(inK) * clamp01(outK));
    if (bar <= 0) return;

    ctx.save();
    ctx.fillStyle = opts.color || '#07060B';
    ctx.fillRect(0, 0, W, bar);
    ctx.fillRect(0, H - bar, W, bar);
    ctx.restore();
  }

  return {
    drawLowerThird,
    drawSpotlight,
    drawPipCard,
    drawStatPill,
    drawLetterbox,
  };
});
