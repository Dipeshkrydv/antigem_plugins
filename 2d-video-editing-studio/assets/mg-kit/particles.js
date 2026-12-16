/**
 * particles.js - Seeded Particle Emitters for mg-kit.
 * Floating dust, embers, spark bursts, and bokeh.
 * Completely deterministic pure function of t and seed (no Math.random).
 */
(function (root, factory) {
  if (typeof module === 'object' && module.exports) module.exports = factory();
  else root.MGParticles = factory();
})(typeof globalThis !== 'undefined' ? globalThis : this, function () {
  'use strict';

  function hash(n) {
    const s = Math.sin(n * 127.1 + 311.7) * 43758.5453123;
    return s - Math.floor(s);
  }

  /**
   * Draw floating dust particles in ambient/volumetric light.
   */
  function drawFloatingDust(ctx, w, h, t, opts = {}) {
    const {
      count = 35,
      color = 'rgba(255, 240, 255, 0.45)',
      maxRadius = 2.2,
      speed = 12,
      seed = 77,
    } = opts;

    ctx.save();
    ctx.fillStyle = color;

    for (let i = 0; i < count; i++) {
      const s = seed + i * 13.37;
      const initX = hash(s) * w;
      const initY = hash(s + 1.1) * h;
      const r = 0.8 + hash(s + 2.2) * (maxRadius - 0.8);
      const vx = (hash(s + 3.3) - 0.5) * 8;
      const vy = -speed * (0.5 + hash(s + 4.4) * 0.5);

      // Wrap-around bounds
      const x = (initX + vx * t + w * 10) % w;
      const y = (initY + vy * t + h * 10) % h;

      // Twinkle alpha
      const twinkle = 0.5 + 0.5 * Math.sin(t * 3 + hash(s + 5.5) * 6.28);

      ctx.globalAlpha = twinkle * 0.6;
      ctx.beginPath();
      ctx.arc(x, y, r, 0, Math.PI * 2);
      ctx.fill();
    }

    ctx.restore();
  }

  /**
   * Spark burst on impact at t0.
   */
  function drawSparkBurst(ctx, originX, originY, t, t0, opts = {}) {
    const {
      count = 20,
      color = '#7FE3D6',
      duration = 0.4,
      maxDist = 120,
      seed = 101,
    } = opts;

    if (t < t0 || t > t0 + duration) return;

    const p = (t - t0) / duration;
    ctx.save();
    ctx.fillStyle = color;

    for (let i = 0; i < count; i++) {
      const s = seed + i * 7.7;
      const angle = hash(s) * Math.PI * 2;
      const speed = 0.4 + hash(s + 1.1) * 0.6;
      const dist = p * maxDist * speed;
      const x = originX + Math.cos(angle) * dist;
      const y = originY + Math.sin(angle) * dist + p * p * 40; // gravity
      const alpha = (1 - p);
      const size = (1 - p) * 2.5;

      ctx.globalAlpha = alpha;
      ctx.beginPath();
      ctx.arc(x, y, size, 0, Math.PI * 2);
      ctx.fill();
    }

    ctx.restore();
  }

  return {
    drawFloatingDust,
    drawSparkBurst,
  };
});
