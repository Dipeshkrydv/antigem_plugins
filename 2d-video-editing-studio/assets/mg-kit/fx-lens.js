/**
 * fx-lens.js - Chromatic Aberration and Lens Distortion for mg-kit.
 */
(function (root, factory) {
  if (typeof module === 'object' && module.exports) module.exports = factory();
  else root.MGFxLens = factory();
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
   * Subtle RGB edge split on high-motion hits.
   */
  function drawChromaticAberration(targetCtx, sourceCanvas, w, h, offsetPx = 2.5) {
    if (offsetPx <= 0 || !sourceCanvas) return;

    const redBuf = createBuffer(w, h);
    const blueBuf = createBuffer(w, h);
    const rg = redBuf.getContext('2d');
    const bg = blueBuf.getContext('2d');

    // Red shift
    rg.drawImage(sourceCanvas, 0, 0);
    rg.globalCompositeOperation = 'source-in';
    rg.fillStyle = 'rgba(255, 0, 0, 0.5)';
    rg.fillRect(0, 0, w, h);

    // Blue shift
    bg.drawImage(sourceCanvas, 0, 0);
    bg.globalCompositeOperation = 'source-in';
    bg.fillStyle = 'rgba(0, 100, 255, 0.5)';
    bg.fillRect(0, 0, w, h);

    targetCtx.save();
    targetCtx.globalCompositeOperation = 'screen';
    targetCtx.drawImage(redBuf, -offsetPx, 0);
    targetCtx.drawImage(blueBuf, offsetPx, 0);
    targetCtx.restore();
  }

  return {
    drawChromaticAberration,
  };
});
