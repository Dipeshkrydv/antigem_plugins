/**
 * fx-echo.js - Sub-frame Motion Blur Trails and Echo for mg-kit.
 */
(function (root, factory) {
  if (typeof module === 'object' && module.exports) module.exports = factory();
  else root.MGFxEcho = factory();
})(typeof globalThis !== 'undefined' ? globalThis : this, function () {
  'use strict';

  /**
   * Composite multiple sub-frame time samples for smooth ghosting/trails.
   */
  function drawEcho(ctx, drawFn, t, opts = {}) {
    const {
      echoes = 3,
      decay = 0.5,
      interval = 0.02, // 20ms separation
    } = opts;

    for (let i = echoes; i >= 0; i--) {
      const sampleT = t - i * interval;
      const alpha = Math.pow(decay, i);
      ctx.save();
      ctx.globalAlpha *= alpha;
      drawFn(ctx, sampleT);
      ctx.restore();
    }
  }

  return {
    drawEcho,
  };
});
