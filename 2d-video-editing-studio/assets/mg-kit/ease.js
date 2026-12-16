/**
 * ease.js - Professional motion curves for mg-kit.
 * Contains:
 *  1. The 12 measured curves from motionmaxxing (fitted to 53 human-made films, ~4,300 measured moves).
 *  2. Standard cubic-bezier and expo/back easing equations.
 *  3. Ben Marriott pro-bezier presets (steep entry, long gentle settle).
 *
 * All functions are pure mathematical mappings from t in [0, 1] -> [0, 1] (or overshoot).
 * Attribution: motionmaxxing (Apache-2.0, Tejas Makwana).
 */
(function (root, factory) {
  if (typeof module === 'object' && module.exports) module.exports = factory();
  else root.MGEase = factory();
})(typeof globalThis !== 'undefined' ? globalThis : this, function () {
  'use strict';

  const powerOut = p => t => 1 - Math.pow(1 - t, p);
  const powerIn = p => t => Math.pow(t, p);
  const expoOut = k => { const d = 1 - Math.exp(-k); return t => (1 - Math.exp(-k * t)) / d; };
  const snapRamp = (w, tau) => {
    const n = w * (1 - Math.exp(-1 / tau)) + (1 - w);
    return t => (w * (1 - Math.exp(-t / tau)) + (1 - w) * t) / n;
  };
  const snapOver = (A, ta, td) => {
    const f = t => (1 + A * Math.exp(-t / td)) * (1 - Math.exp(-t / ta));
    const n = f(1);
    return t => f(t) / n;
  };
  const spring = (c, om) => {
    const f = t => 1 - Math.exp(-c * t) * (Math.cos(om * t) + (c / om) * Math.sin(om * t));
    const n = f(1);
    return t => f(t) / n;
  };
  const smoothP = p => t => {
    const a = Math.pow(t, p), b = Math.pow(1 - t, p);
    return a / (a + b);
  };
  const guard = f => t => (t <= 0 ? 0 : t >= 1 ? 1 : f(t));

  // The 12 Measured Curves
  const measured = {
    crashIn: guard(snapOver(2.0, 0.19, 0.218)),   // hits and slightly passes mark at once (peak 1.18 at t~.27)
    popOver: guard(spring(2.67, 4.36)),           // slow late overshoot, 1.08 at t~.72
    bounceHard: guard(spring(1.34, 5.07)),        // big overshoot 1.48, use sparingly
    snapSettle: guard(snapRamp(0.942, 0.118)),    // default hero entry: 54% travel in first 10% of time
    softLand: guard(expoOut(3.41)),               // firm decelerate, workhorse for text & panels
    whip: guard(powerOut(2.52)),                  // hard decelerating big move
    glide: guard(powerOut(1.7)),                  // gentle ease-out for medium moves
    cruise: guard(t => t),                        // linear: fades, drifts, counters
    softInOut: guard(smoothP(1.42)),              // symmetric S for opacity / blur
    gentleIn: guard(powerIn(2.07)),               // mild acceleration
    accelExit: guard(powerIn(2.6)),               // standard exit curve
    crashOut: guard(powerIn(3.97)),               // hard acceleration into a cut
  };

  // Recommended frame counts at 30 fps
  const frames = {
    crashIn: 10, popOver: 15, bounceHard: 22, snapSettle: 11,
    softLand: 12, whip: 7, glide: 10, cruise: 9,
    softInOut: 9, gentleIn: 9, accelExit: 13, crashOut: 17
  };

  // Cubic Bezier Solver (Newton-Raphson)
  function cubicBezier(x1, y1, x2, y2) {
    const cx = 3 * x1, bx = 3 * (x2 - x1) - cx, ax = 1 - cx - bx;
    const cy = 3 * y1, by = 3 * (y2 - y1) - cy, ay = 1 - cy - by;
    const sampleCurveX = t => ((ax * t + bx) * t + cx) * t;
    const sampleCurveY = t => ((ay * t + by) * t + cy) * t;
    const sampleCurveDerivativeX = t => (3 * ax * t + 2 * bx) * t + cx;

    return function (t) {
      if (t <= 0) return 0;
      if (t >= 1) return 1;
      // Newton-Raphson iteration
      let t2 = t;
      for (let i = 0; i < 8; i++) {
        const x = sampleCurveX(t2) - t;
        if (Math.abs(x) < 1e-5) return sampleCurveY(t2);
        const d2 = sampleCurveDerivativeX(t2);
        if (Math.abs(d2) < 1e-5) break;
        t2 -= x / d2;
      }
      // Bisection fallback
      let t0 = 0, t1 = 1;
      t2 = t;
      while (t0 < t1) {
        const x = sampleCurveX(t2);
        if (Math.abs(x - t) < 1e-5) return sampleCurveY(t2);
        if (t > x) t0 = t2; else t1 = t2;
        t2 = (t1 + t0) * 0.5;
      }
      return sampleCurveY(t2);
    };
  }

  // Common Pro After Effects / Flow plugin curves
  const curves = {
    benMarriott: cubicBezier(0.7, 0.0, 0.3, 1.0), // classic high-tension snappy ease
    clipWhip: cubicBezier(0.7, 0.0, 0.0, 1.0),    // ClipPolish snappy whip curve
    fastSnap: cubicBezier(0.16, 1, 0.3, 1),       // Apple keynote panel snap
    smoothDrift: cubicBezier(0.25, 0.1, 0.25, 1),
    slowInRapidOut: cubicBezier(0.7, 0, 0.84, 0),
    backOut: (s = 1.70158) => t => { t = t - 1; return t * t * ((s + 1) * t + s) + 1; },
    outBack: t => { if (t <= 0) return 0; if (t >= 1) return 1; const s = 1.70158; const u = t - 1; return u * u * ((s + 1) * u + s) + 1; },
    outElastic: t => {
      if (t <= 0) return 0; if (t >= 1) return 1;
      return Math.pow(2, -10 * t) * Math.sin((t * 10 - 0.75) * ((2 * Math.PI) / 3)) + 1;
    },
    backIn: (s = 1.70158) => t => t * t * ((s + 1) * t - s),
    expoOut: expoOut(5),
    expoInOut: t => (t === 0 ? 0 : t === 1 ? 1 : t < 0.5 ? Math.pow(2, 20 * t - 10) / 2 : (2 - Math.pow(2, -20 * t + 10)) / 2),
    inOutSine: t => (t <= 0 ? 0 : t >= 1 ? 1 : 0.5 - 0.5 * Math.cos(Math.PI * t)),
    inOutCubic: t => (t <= 0 ? 0 : t >= 1 ? 1 : t < 0.5 ? 4 * t * t * t : 1 - Math.pow(-2 * t + 2, 3) / 2),
    inOutQuart: t => (t <= 0 ? 0 : t >= 1 ? 1 : t < 0.5 ? 8 * t * t * t * t : 1 - Math.pow(-2 * t + 2, 4) / 2),
    inOutQuint: t => (t <= 0 ? 0 : t >= 1 ? 1 : t < 0.5 ? 16 * Math.pow(t, 5) : 1 - Math.pow(-2 * t + 2, 5) / 2),
    silkFlow: cubicBezier(0.45, 0.0, 0.15, 1.0), // buttery cinema transition curve
  };

  const get = nameOrFn => {
    if (typeof nameOrFn === 'function') return nameOrFn;
    if (measured[nameOrFn]) return measured[nameOrFn];
    if (curves[nameOrFn]) return curves[nameOrFn];
    return measured.cruise;
  };

  return {
    measured,
    frames,
    curves,
    cubicBezier,
    guard,
    get,
  };
});
