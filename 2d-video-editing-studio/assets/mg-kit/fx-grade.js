/**
 * fx-grade.js - Cinema Color Looks (Warm Film, Teal Night, Cinema Emerald, Amber Studio),
 * Spotlights, Vignette, and Seeded Film Grain for mg-kit.
 * Pure Canvas 2D without ctx.filter (gate-safe).
 */
(function (root, factory) {
  if (typeof module === 'object' && module.exports) module.exports = factory();
  else root.MGFxGrade = factory();
})(typeof globalThis !== 'undefined' ? globalThis : this, function () {
  'use strict';

  function mulberry(seed) {
    return () => {
      seed |= 0;
      seed = (seed + 0x6D2B79F5) | 0;
      let x = Math.imul(seed ^ (seed >>> 15), 1 | seed);
      x = x + Math.imul(x ^ (x >>> 7), 61 | x) ^ x;
      return ((x ^ (x >>> 14)) >>> 0) / 4294967296;
    };
  }

  function hash(n) {
    const s = Math.sin(n * 127.1 + 311.7) * 43758.5453;
    return s - Math.floor(s);
  }

  let grainTiles = null;
  function getGrainTiles() {
    if (grainTiles) return grainTiles;
    if (typeof document === 'undefined') return [];

    grainTiles = [0, 1, 2, 3].map(k => {
      const c = document.createElement('canvas');
      c.width = 256;
      c.height = 256;
      const g = c.getContext('2d');
      const img = g.createImageData(256, 256);
      const r = mulberry(9001 + k);
      for (let p = 0; p < img.data.length; p += 4) {
        const v = 128 + (r() - 0.5) * 255;
        img.data[p] = v;
        img.data[p + 1] = v;
        img.data[p + 2] = v;
        img.data[p + 3] = 255;
      }
      g.putImageData(img, 0, 0);
      return c;
    });
    return grainTiles;
  }

  const COLOR_LOOKS = {
    'warm-film': {
      shadowTint: 'rgba(18, 10, 6, 0.24)',
      highlightGlow: 'rgba(255, 178, 92, 0.24)',
      rimGlow: 'rgba(255, 120, 48, 0.16)',
      contrastOverlay: 'rgba(255, 224, 180, 0.08)',
    },
    'teal-night': {
      shadowTint: 'rgba(4, 14, 24, 0.26)',
      highlightGlow: 'rgba(56, 189, 248, 0.22)',
      rimGlow: 'rgba(45, 212, 191, 0.18)',
      contrastOverlay: 'rgba(186, 230, 253, 0.07)',
    },
    'cinema-emerald': {
      shadowTint: 'rgba(3, 12, 10, 0.22)',
      highlightGlow: 'rgba(255, 194, 102, 0.20)', // warm amber key vs deep emerald shadows!
      rimGlow: 'rgba(74, 222, 128, 0.22)',
      contrastOverlay: 'rgba(240, 253, 244, 0.06)',
    },
    'neon-night': {
      shadowTint: 'rgba(10, 6, 22, 0.26)',
      highlightGlow: 'rgba(34, 211, 238, 0.22)',
      rimGlow: 'rgba(244, 114, 182, 0.18)',
      contrastOverlay: 'rgba(240, 249, 255, 0.06)',
    },
  };

  /**
   * Studio spotlight cone + atmospheric hotspot + floor reflection pool.
   */
  function drawSpotlight(ctx, w, h, opts = {}) {
    const {
      x = w * 0.5,
      y = h * 0.12,
      color = 'rgba(255, 200, 120, 0.22)',
      coolFill = 'rgba(74, 222, 128, 0.14)',
      spread = 0.65,
    } = opts;

    ctx.save();
    ctx.globalCompositeOperation = 'screen';

    // Key spotlight pool
    const r1 = Math.hypot(w, h) * spread;
    const g1 = ctx.createRadialGradient(x, y, 0, x, y, r1);
    g1.addColorStop(0, color);
    g1.addColorStop(0.45, coolFill);
    g1.addColorStop(1, 'rgba(0, 0, 0, 0)');
    ctx.fillStyle = g1;
    ctx.fillRect(0, 0, w, h);

    // Subtle volumetric cone
    ctx.beginPath();
    ctx.moveTo(x - w * 0.08, 0);
    ctx.lineTo(x + w * 0.08, 0);
    ctx.lineTo(x + w * 0.42, h);
    ctx.lineTo(x - w * 0.42, h);
    ctx.closePath();
    const cone = ctx.createLinearGradient(x, 0, x, h);
    cone.addColorStop(0, color);
    cone.addColorStop(1, 'rgba(0, 0, 0, 0)');
    ctx.globalAlpha = 0.45;
    ctx.fillStyle = cone;
    ctx.fill();
    ctx.restore();
  }

  /**
   * Apply ClipPolish-style split-tone Color Look (warm/cool lighting contrast + bloom).
   */
  function applyColorLook(ctx, w, h, t, lookName = 'cinema-emerald', intensity = 1.0) {
    const look = COLOR_LOOKS[lookName] || COLOR_LOOKS['cinema-emerald'];
    if (intensity <= 0) return;

    ctx.save();
    // 1. Deep shadow split-tone around perimeter
    ctx.globalCompositeOperation = 'multiply';
    ctx.globalAlpha = 0.85 * intensity;
    const sh = ctx.createRadialGradient(w * 0.5, h * 0.46, Math.min(w, h) * 0.25, w * 0.5, h * 0.5, Math.hypot(w, h) * 0.72);
    sh.addColorStop(0, 'rgba(255, 255, 255, 1)');
    sh.addColorStop(1, look.shadowTint);
    ctx.fillStyle = sh;
    ctx.fillRect(0, 0, w, h);

    // 2. Key highlight warm/cool glow
    ctx.globalCompositeOperation = 'screen';
    ctx.globalAlpha = intensity;
    const hx = w * (0.28 + 0.04 * Math.sin(t * 0.7));
    const hy = h * 0.16;
    const hg = ctx.createRadialGradient(hx, hy, 0, hx, hy, Math.hypot(w, h) * 0.65);
    hg.addColorStop(0, look.highlightGlow);
    hg.addColorStop(0.5, look.rimGlow);
    hg.addColorStop(1, 'rgba(0, 0, 0, 0)');
    ctx.fillStyle = hg;
    ctx.fillRect(0, 0, w, h);

    // 3. Soft contrast lift in midtones
    ctx.globalCompositeOperation = 'overlay';
    ctx.fillStyle = look.contrastOverlay;
    ctx.fillRect(0, 0, w, h);
    ctx.restore();
  }

  function applyGrade(ctx, w, h, t, opts = {}) {
    const {
      vignette = 0.5,
      grain = 0.05,
      look = null,
      lookIntensity = 1.0,
      blackPoint = 'rgba(7,4,10,',
      center = { x: w / 2, y: h * 0.48 },
    } = opts;

    if (look) applyColorLook(ctx, w, h, t, look, lookIntensity);

    ctx.save();
    if (vignette > 0) {
      const maxR = Math.hypot(w, h) * 0.65;
      const innerR = Math.min(w, h) * 0.35;
      const vig = ctx.createRadialGradient(center.x, center.y, innerR, w / 2, h / 2, maxR);
      vig.addColorStop(0, `${blackPoint}0)`);
      vig.addColorStop(1, `${blackPoint}${vignette})`);
      ctx.fillStyle = vig;
      ctx.fillRect(0, 0, w, h);
    }

    if (grain > 0) {
      const tiles = getGrainTiles();
      if (tiles.length > 0) {
        const f = Math.floor(t * 30 + 1e-6);
        const tile = tiles[f % 4];
        const pat = ctx.createPattern(tile, 'repeat');
        if (pat && typeof DOMMatrix !== 'undefined') {
          pat.setTransform(new DOMMatrix().translate(hash(f) * 256, hash(f + 7) * 256));
        }
        ctx.globalCompositeOperation = 'overlay';
        ctx.globalAlpha = grain * 2.2;
        ctx.fillStyle = pat;
        ctx.fillRect(0, 0, w, h);
      }
    }

    ctx.restore();
  }

  return {
    applyGrade,
    applyColorLook,
    drawSpotlight,
    getGrainTiles,
    COLOR_LOOKS,
  };
});
