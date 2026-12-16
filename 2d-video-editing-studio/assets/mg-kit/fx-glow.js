/**
 * fx-glow.js - Layered Bloom / Deep Glow for mg-kit.
 * Uses downsampled multi-pass blur buffer stacks (no ctx.filter, gate-safe).
 */
(function (root, factory) {
  if (typeof module === 'object' && module.exports) module.exports = factory();
  else root.MGFxGlow = factory();
})(typeof globalThis !== 'undefined' ? globalThis : this, function () {
  'use strict';

  function createBuffer(w, h) {
    if (typeof document !== 'undefined') {
      const c = document.createElement('canvas');
      c.width = Math.ceil(w);
      c.height = Math.ceil(h);
      return c;
    }
    return { width: w, height: h };
  }

  /**
   * Fast downsampled box-blur pyramid (safe without ctx.filter).
   */
  function drawGlow(targetCtx, sourceCanvas, w, h, opts = {}) {
    const {
      passes = 3,
      intensity = 0.6,
      composite = 'screen',
    } = opts;

    if (!sourceCanvas) return;

    // Build downsampled pyramid
    const b1 = createBuffer(w / 4, h / 4);
    const g1 = b1.getContext('2d');
    g1.imageSmoothingEnabled = true;
    g1.drawImage(sourceCanvas, 0, 0, b1.width, b1.height);

    const b2 = createBuffer(w / 16, h / 16);
    const g2 = b2.getContext('2d');
    g2.imageSmoothingEnabled = true;
    g2.drawImage(b1, 0, 0, b2.width, b2.height);

    targetCtx.save();
    targetCtx.globalCompositeOperation = composite;
    targetCtx.imageSmoothingEnabled = true;

    // Stack blur passes
    targetCtx.globalAlpha = intensity * 0.4;
    targetCtx.drawImage(b2, 0, 0, w, h);

    targetCtx.globalAlpha = intensity * 0.6;
    targetCtx.drawImage(b1, 0, 0, w, h);

    targetCtx.restore();
  }

  /**
   * Neon rim / bloom outline around any rounded rectangle card or badge (ClipPolish neon_edge style).
   */
  function drawNeonRect(ctx, x, y, w, h, radius = 20, opts = {}) {
    const {
      color = '#4ADE80',
      strength = 1.0,
      lineWidth = 2,
    } = opts;

    ctx.save();
    ctx.globalCompositeOperation = 'screen';
    const passes = [
      { blur: 36 * strength, alpha: 0.32 * strength, lw: lineWidth * 3.0 },
      { blur: 16 * strength, alpha: 0.55 * strength, lw: lineWidth * 1.6 },
      { blur: 4 * strength, alpha: 0.95, lw: lineWidth },
    ];
    for (const p of passes) {
      ctx.shadowColor = color;
      ctx.shadowBlur = p.blur;
      ctx.strokeStyle = color;
      ctx.globalAlpha = p.alpha;
      ctx.lineWidth = p.lw;
      ctx.beginPath();
      ctx.roundRect(x, y, w, h, radius);
      ctx.stroke();
    }
    ctx.restore();
  }

  return {
    drawGlow,
    drawNeonRect,
  };
});
