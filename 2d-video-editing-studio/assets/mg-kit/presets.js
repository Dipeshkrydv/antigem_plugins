/**
 * presets.js - Pro Motion Presets for mg-kit.
 * High-level design recipes built from the AE modules:
 *  - textRiseMask
 *  - textBlurIn
 *  - wordOnBeat
 *  - glassPanelRise
 *  - logoStrokeReveal
 *  - matchCutScale
 *  - whipPanBlur
 *  - carriedObjectCut
 *  - lightSweepWipe
 *  - splitScreenSlide
 *  - numberCounter
 *  - uiTapRipple
 *  - parallax3Layer
 *  - rackFocus
 *  - endCardResolve
 */
(function (root, factory) {
  if (typeof module === 'object' && module.exports) module.exports = factory();
  else root.MGPresets = factory();
})(typeof globalThis !== 'undefined' ? globalThis : this, function () {
  'use strict';

  const clamp01 = x => (x < 0 ? 0 : x > 1 ? 1 : x);

  const Presets = {
    /**
     * 1. textRiseMask: Text rises from behind a clipping mask.
     * SFX cue: 'whoosh' or 'tick'
     */
    textRiseMask(ctx, text, t, t0, dur = 0.4, x = 0, y = 0, opts = {}) {
      const p = clamp01((t - t0) / dur);
      const easeFn = (globalThis.MGEase && globalThis.MGEase.measured.softLand) || (k => k);
      const k = easeFn(p);
      const dy = (opts.fromY || 50) * (1 - k);

      ctx.save();
      // Mask window around line
      const h = opts.lineHeight || 60;
      ctx.beginPath();
      ctx.rect(x - 20, y - h, (opts.width || 800) + 40, h + 10);
      ctx.clip();

      ctx.font = opts.font || '600 48px sans-serif';
      ctx.fillStyle = opts.fill || '#F6F1FA';
      ctx.fillText(text, x, y + dy);
      ctx.restore();
    },

    /**
     * 2. textBlurIn: Cinematic opacity + scale settle.
     */
    textBlurIn(ctx, text, t, t0, dur = 0.35, x = 0, y = 0, opts = {}) {
      const p = clamp01((t - t0) / dur);
      const easeFn = (globalThis.MGEase && globalThis.MGEase.measured.snapSettle) || (k => k);
      const k = easeFn(p);
      const scale = (opts.fromScale || 0.94) + (1 - (opts.fromScale || 0.94)) * k;

      ctx.save();
      ctx.globalAlpha *= k;
      ctx.translate(x, y);
      ctx.scale(scale, scale);
      ctx.font = opts.font || '600 48px sans-serif';
      ctx.fillStyle = opts.fill || '#F6F1FA';
      ctx.fillText(text, 0, 0);
      ctx.restore();
    },

    /**
     * 3. wordOnBeat: Kinetic typewriter word reveal on syllable hits.
     */
    wordOnBeat(ctx, text, t, opts = {}) {
      if (globalThis.MGText) {
        globalThis.MGText.drawTextAnim(ctx, text, t, { ...opts, by: 'word' });
      }
    },

    /**
     * 4. glassPanelRise: Apple-keynote frosted glass panel rising.
     * SFX cue: 'whoosh' at t0
     */
    glassPanelRise(ctx, t, t0, dur = 0.5, box = { x: 100, y: 100, w: 400, h: 300 }, opts = {}) {
      const p = clamp01((t - t0) / dur);
      const easeFn = (globalThis.MGEase && globalThis.MGEase.measured.softLand) || (k => k);
      const k = easeFn(p);
      const dy = (opts.fromY || 60) * (1 - k);
      const curY = box.y + dy;

      ctx.save();
      ctx.globalAlpha *= k;
      // Frosted Glass Fill
      ctx.fillStyle = opts.glassFill || 'rgba(255, 255, 255, 0.08)';
      if (globalThis.MGShape) {
        globalThis.MGShape.roundedRect(ctx, box.x, curY, box.w, box.h, opts.radius || 24);
      } else {
        ctx.beginPath();
        ctx.rect(box.x, curY, box.w, box.h);
      }
      ctx.fill();

      // Glass Rim Stroke
      ctx.strokeStyle = opts.rim || 'rgba(255, 255, 255, 0.35)';
      ctx.lineWidth = opts.lineWidth || 1.5;
      ctx.stroke();

      ctx.restore();
    },

    /**
     * 5. logoStrokeReveal: Trim path stroke draw followed by fill sweep.
     * SFX cue: 'whoosh' -> 'hit'
     */
    logoStrokeReveal(ctx, pathLength, t, t0, dur = 0.6) {
      const p = clamp01((t - t0) / dur);
      const easeFn = (globalThis.MGEase && globalThis.MGEase.curves.fastSnap) || (k => k);
      const k = easeFn(p);
      if (globalThis.MGShape) {
        globalThis.MGShape.applyTrimPath(ctx, pathLength, 0, k);
      }
    },

    /**
     * 6. numberCounter: Spring numeric count-up.
     * SFX cue: 'tick' per step -> 'hit' at completion
     */
    numberCounter(ctx, startVal, endVal, t, t0, dur = 1.0, x = 0, y = 0, opts = {}) {
      const p = clamp01((t - t0) / dur);
      const easeFn = (globalThis.MGEase && globalThis.MGEase.measured.softLand) || (k => k);
      const k = easeFn(p);
      const val = Math.round(startVal + (endVal - startVal) * k);
      const unit = opts.unit || '';

      ctx.save();
      ctx.font = opts.font || '700 64px sans-serif';
      ctx.fillStyle = opts.fill || '#7FE3D6';
      ctx.fillText(`${opts.prefix || ''}${val.toLocaleString()}${unit}`, x, y);
      ctx.restore();
    },

    /**
     * 7. uiTapRipple: Button/screen tap squash & ripple.
     * SFX cue: 'click' at t0
     */
    uiTapRipple(ctx, cx, cy, t, t0, dur = 0.4, maxR = 60, color = 'rgba(127, 227, 214, 0.4)') {
      if (t < t0 || t > t0 + dur) return;
      const p = (t - t0) / dur;
      ctx.save();
      ctx.beginPath();
      ctx.arc(cx, cy, p * maxR, 0, Math.PI * 2);
      ctx.strokeStyle = color;
      ctx.lineWidth = (1 - p) * 3;
      ctx.globalAlpha = (1 - p);
      ctx.stroke();
      ctx.restore();
    },

    /**
     * 8. endCardResolve: Logo crashes from 1.8x and settles, holds 0.6s - 1.4s.
     * SFX cue: 'hit' at t0
     */
    endCardResolve(ctx, drawLogoFn, t, t0, dur = 0.45) {
      const p = clamp01((t - t0) / dur);
      const easeFn = (globalThis.MGEase && globalThis.MGEase.measured.crashIn) || (k => k);
      const k = easeFn(p);
      const scale = 1.85 - 0.85 * k;

      ctx.save();
      ctx.scale(scale, scale);
      ctx.globalAlpha = clamp01(p * 2);
      drawLogoFn(ctx);
      ctx.restore();
    }
  };

  return Presets;
});
