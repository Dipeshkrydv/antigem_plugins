/**
 * fx-light.js - Light Sweeps, Volumetric Beams, and Light Leaks for mg-kit.
 */
(function (root, factory) {
  if (typeof module === 'object' && module.exports) module.exports = factory();
  else root.MGFxLight = factory();
})(typeof globalThis !== 'undefined' ? globalThis : this, function () {
  'use strict';

  /**
   * Linear angled light sweep across an element or frame.
   * progress: 0 -> 1
   */
  function drawLightSweep(ctx, w, h, progress, opts = {}) {
    const {
      angle = 35,
      width = 200,
      color = 'rgba(255, 255, 255, 0.4)',
      composite = 'screen',
    } = opts;

    if (progress <= 0 || progress >= 1) return;

    const rad = (angle * Math.PI) / 180;
    const diag = Math.hypot(w, h);
    const cx = progress * (w + diag) - diag / 2;
    const cy = h / 2;

    ctx.save();
    ctx.globalCompositeOperation = composite;
    ctx.translate(cx, cy);
    ctx.rotate(rad);

    const grad = ctx.createLinearGradient(-width / 2, 0, width / 2, 0);
    grad.addColorStop(0, 'rgba(255, 255, 255, 0)');
    grad.addColorStop(0.5, color);
    grad.addColorStop(1, 'rgba(255, 255, 255, 0)');

    ctx.fillStyle = grad;
    ctx.fillRect(-width / 2, -diag, width, diag * 2);
    ctx.restore();
  }

  /**
   * Warm organic light leak from the edge.
   */
  function drawLightLeak(ctx, w, h, t, opts = {}) {
    const {
      intensity = 0.35,
      color = 'rgba(255, 200, 160, 0.25)',
      origin = { x: 0, y: 0 },
    } = opts;

    if (intensity <= 0) return;

    ctx.save();
    ctx.globalCompositeOperation = 'screen';
    const radius = Math.hypot(w, h) * 0.75;
    const leak = ctx.createRadialGradient(origin.x, origin.y, 0, origin.x, origin.y, radius);
    leak.addColorStop(0, color);
    leak.addColorStop(1, 'rgba(255, 200, 160, 0)');

    ctx.globalAlpha = intensity;
    ctx.fillStyle = leak;
    ctx.fillRect(0, 0, w, h);
    ctx.restore();
  }

  /**
   * Smooth focus tap-zoom transform (ClipPolish tap-tutorial style: zooms smoothly onto target x,y).
   * Call inside ctx.save() before drawing focused elements, then ctx.restore().
   */
  function applyTapZoom(ctx, w, h, focusX, focusY, p, maxZoom = 1.28) {
    const k = p < 0.5 ? (p * 2) : (1 - (p - 0.5) * 2);
    const s = 1 + (maxZoom - 1) * (k * k * (3 - 2 * k));
    ctx.translate(w / 2, h / 2);
    ctx.scale(s, s);
    ctx.translate(-((w / 2) + (focusX - w / 2) * (k * 0.75)), -((h / 2) + (focusY - h / 2) * (k * 0.75)));
  }

  return {
    drawLightSweep,
    drawLightLeak,
    applyTapZoom,
  };
});
