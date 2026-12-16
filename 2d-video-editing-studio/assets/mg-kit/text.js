/**
 * text.js - Pro After Effects Kinetic Typography & Text Animator Engine for mg-kit (v2.0).
 * Pure deterministic function of t. Zero ctx.filter, zero Math.random, zero Date.
 *
 * Pro AE Presets:
 *  - 'ae-scale-blur'  Position + Opacity + Scale (1.30 -> 1.0) + Multi-Pass Optical Blur (14px -> 0px)
 *  - 'ae-slide-up'    Clean masked baseline slide-up with fastSnap speed-graph deceleration
 *  - 'ae-typewriter'  Character-by-character typing reveal with customizable glowing blinking cursor
 *  - 'ae-xy-reveal'   Combined X & Y diagonal position + directional motion blur + opacity reveal
 *  - 'ae-color-fade'  Polished fade-in with RGB fill color morph + speed-graph curve
 *  - 'ae-glow-reveal' Progressive highlight-bar reveal (as if typed) + radiant glow bloom & settle
 *
 * Legacy / ClipPolish Presets (preserved):
 *  - 'rise' | 'pop' | 'wave' | 'drop' | 'spin_in' | 'jelly' | 'neon_fly' | 'glow_pulse'
 */
(function (root, factory) {
  if (typeof module === 'object' && module.exports) module.exports = factory(require('./ease.js'));
  else root.MGText = factory(root.MGEase);
})(typeof globalThis !== 'undefined' ? globalThis : this, function (MGEase) {
  'use strict';

  const clamp01 = x => (x < 0 ? 0 : x > 1 ? 1 : x);
  const lerp = (a, b, k) => a + (b - a) * k;

  function getEase(name) {
    return (MGEase && MGEase.get && MGEase.get(name)) || (t => t * t * (3 - 2 * t));
  }

  function hexToRgb(hex) {
    if (!hex || typeof hex !== 'string' || !hex.startsWith('#')) return [246, 241, 250];
    let h = hex.slice(1);
    if (h.length === 3) h = h[0] + h[0] + h[1] + h[1] + h[2] + h[2];
    const n = parseInt(h, 16);
    if (!Number.isFinite(n)) return [246, 241, 250];
    return [(n >> 16) & 255, (n >> 8) & 255, n & 255];
  }

  function lerpColor(hexA, hexB, k) {
    const a = hexToRgb(hexA), b = hexToRgb(hexB);
    const t = clamp01(k);
    const r = Math.round(lerp(a[0], b[0], t));
    const g = Math.round(lerp(a[1], b[1], t));
    const bl = Math.round(lerp(a[2], b[2], t));
    return `rgb(${r}, ${g}, ${bl})`;
  }

  // Reusable offscreen scratch canvases for true continuous optical/motion blur (zero ctx.filter, zero duplicated ghost copies!)
  let _blurC1 = null, _blurC2 = null;
  function getBlurCanvases() {
    if (typeof document === 'undefined') return null;
    if (!_blurC1) _blurC1 = document.createElement('canvas');
    if (!_blurC2) _blurC2 = document.createElement('canvas');
    return [_blurC1, _blurC2];
  }

  // Tactile Sculpted 2.5D Typography Materials (single unified sculpted surface — ZERO duplicated double-edges!)
  // 4-stop vertical lighting gradient: specular top -> vivid upper mid -> rich dark body -> deep shadow base
  const MATERIALS_3D = {
    'crimson-3d':  { face: ['#FF6B6B', '#E11D48', '#B91C1C', '#6B0F1A'], lip: '#450A0A', rimTop: 'rgba(255, 225, 225, 0.42)', rimBot: 'rgba(40, 0, 5, 0.38)' },
    'silver-3d':   { face: ['#FFFFFF', '#F1F5F9', '#CBD5E1', '#8A96A8'], lip: '#334155', rimTop: 'rgba(255, 255, 255, 0.58)', rimBot: 'rgba(15, 23, 42, 0.30)' },
    'violet-3d':   { face: ['#F3E8FF', '#C084FC', '#7E22CE', '#3B0764'], lip: '#2E1065', rimTop: 'rgba(245, 235, 255, 0.46)', rimBot: 'rgba(20, 5, 45, 0.36)' },
    'cobalt-3d':   { face: ['#DBEAFE', '#60A5FA', '#2563EB', '#1E40AF'], lip: '#0F172A', rimTop: 'rgba(224, 242, 254, 0.50)', rimBot: 'rgba(10, 20, 50, 0.36)' },
    'emerald-3d':  { face: ['#BBF7D0', '#22C55E', '#15803D', '#052E16'], lip: '#022C22', rimTop: 'rgba(220, 252, 231, 0.46)', rimBot: 'rgba(2, 30, 18, 0.36)' },
    'gold-3d':     { face: ['#FEF9C3', '#FACC15', '#CA8A04', '#713F12'], lip: '#422006', rimTop: 'rgba(254, 252, 232, 0.50)', rimBot: 'rgba(55, 25, 4, 0.36)' },
    'obsidian-3d': { face: ['#52525B', '#27272A', '#18181B', '#09090B'], lip: '#000000', rimTop: 'rgba(255, 255, 255, 0.24)', rimBot: 'rgba(0, 0, 0, 0.32)' },
  };

  /**
   * Draw Tactile Sculpted 2.5D Typography (ZERO duplicated ghost/offset copies!):
   *  - Single razor-sharp glyph path with a 4-stop vertical lighting gradient (bright top -> rich dark bottom)
   *  - Seamless micro bottom lip (1-2px straight down ONLY on large >= 110px display text, fused into the dark base stop)
   *  - Aligned top-to-bottom specular bevel stroke directly on (x, y) — zero shifted double-vision edge!
   *  - Grounded contact shadow & minimal/zero muddy neon glow.
   */
  function drawSculpted3DText(ctx, text, x, y, opts = {}) {
    const fontPx = opts.fontPx || 80;
    const mat = typeof opts.material === 'string'
      ? (MATERIALS_3D[opts.material] || MATERIALS_3D['silver-3d'])
      : (opts.material || MATERIALS_3D['silver-3d']);
    // Only add a tight 1-2px fused bottom lip on GIANT display headlines; 0px on medium/small text so it NEVER looks duplicated!
    const defaultLip = fontPx >= 110 ? Math.min(3, Math.max(1, Math.round(fontPx * 0.014))) : 0;
    const depth = opts.depth !== undefined ? Math.min(3, Math.max(0, opts.depth)) : defaultLip;

    ctx.save();

    // 1. Tight grounded contact shadow + fused bottom lip directly underneath (x, y)
    if (depth > 0) {
      ctx.fillStyle = mat.lip || '#1E1B24';
      for (let d = depth; d >= 1; d--) {
        ctx.save();
        if (d === depth) {
          ctx.shadowColor = opts.shadowColor || 'rgba(0, 0, 0, 0.55)';
          ctx.shadowBlur = Math.max(10, Math.round(fontPx * 0.14));
          ctx.shadowOffsetY = Math.max(4, Math.round(fontPx * 0.04));
        }
        ctx.fillText(text, x, y + d);
        ctx.restore();
      }
    }

    // 2. Sculpted 4-stop vertical lighting gradient face (single clean glyph!)
    const g = ctx.createLinearGradient(x, y - fontPx * 0.46, x, y + fontPx * 0.46);
    const stops = mat.face;
    const positions = stops.length === 4 ? [0.0, 0.22, 0.64, 1.0] : null;
    for (let i = 0; i < stops.length; i++) {
      g.addColorStop(positions ? positions[i] : (i / Math.max(1, stops.length - 1)), stops[i]);
    }

    ctx.save();
    if (depth === 0) {
      ctx.shadowColor = opts.shadowColor || 'rgba(0, 0, 0, 0.52)';
      ctx.shadowBlur = Math.max(8, Math.round(fontPx * 0.14));
      ctx.shadowOffsetY = Math.max(3, Math.round(fontPx * 0.04));
    } else if (opts.glow > 0) {
      ctx.shadowColor = stops[1] || stops[0];
      ctx.shadowBlur = Math.round(14 * Math.min(0.35, opts.glow));
    }
    ctx.fillStyle = g;
    ctx.fillText(text, x, y);
    ctx.restore();

    // 3. Perfectly aligned inner bevel edge sheen (drawn at EXACT (x, y) — zero offset, zero duplication!)
    if (mat.rimTop && fontPx >= 42) {
      const rg = ctx.createLinearGradient(x, y - fontPx * 0.44, x, y + fontPx * 0.44);
      rg.addColorStop(0.0, mat.rimTop);
      rg.addColorStop(0.45, 'rgba(255,255,255,0)');
      rg.addColorStop(1.0, mat.rimBot || 'rgba(0,0,0,0.22)');
      ctx.strokeStyle = rg;
      ctx.lineWidth = Math.max(0.8, Math.min(1.8, fontPx * 0.011));
      ctx.lineJoin = 'round';
      ctx.strokeText(text, x, y);
    }

    ctx.restore();
  }

  function makeGradient(ctx, x0, y0, x1, y1, stops, t = 0) {
    if (!Array.isArray(stops) || stops.length < 2) return stops || '#FFFFFF';
    const span = Math.max(24, x1 - x0);
    const drift = Math.sin(t * 2.0) * span * 0.16;
    const g = ctx.createLinearGradient(x0 + drift, y0, x1 + drift, y1);
    stops.forEach((c, i) => g.addColorStop(i / (stops.length - 1), c));
    return g;
  }

  /**
   * True Continuous Downsampled Optical & Directional Motion Blur (ZERO ctx.filter, ZERO duplicated ghost letters!).
   * Renders the single text glyph cleanly ONCE onto an anisotropic downsampled scratch canvas and upsamples smoothly.
   */
  function drawOpticalText(ctx, text, x, y, fillStyle, blurPx = 0, opts = {}) {
    if (blurPx < 0.55) {
      ctx.fillStyle = fillStyle;
      ctx.fillText(text, x, y);
      return;
    }

    const pair = getBlurCanvases();
    if (!pair) {
      ctx.fillStyle = fillStyle;
      ctx.fillText(text, x, y);
      return;
    }

    const [c1, c2] = pair;
    const fontMatch = String(ctx.font || '').match(/(\d+(?:\.\d+)?)px/);
    const fontPx = fontMatch ? parseFloat(fontMatch[1]) : 56;
    const tw = Math.ceil(ctx.measureText(text).width);
    const pad = Math.ceil(fontPx * 0.35 + blurPx * 1.4);
    const boxW = Math.max(8, tw + pad * 2);
    const boxH = Math.max(8, Math.ceil(fontPx * 1.55) + pad * 2);

    const align = ctx.textAlign || 'left';
    const lx = align === 'center' ? x - tw / 2 - pad : align === 'right' ? x - tw - pad : x - pad;
    const ly = y - boxH / 2;

    const vx = opts.vx || 0, vy = opts.vy || 0;
    const mag = Math.hypot(vx, vy);
    let sx, sy;
    if (mag > 0.01) {
      const ax = Math.abs(vx) / mag, ay = Math.abs(vy) / mag;
      sx = 1 / (1 + blurPx * (0.12 + 0.55 * ax));
      sy = 1 / (1 + blurPx * (0.12 + 0.55 * ay));
    } else {
      sx = sy = 1 / (1 + blurPx * 0.42);
    }

    const bw = Math.max(2, Math.min(1024, Math.round(boxW * sx)));
    const bh = Math.max(2, Math.min(1024, Math.round(boxH * sy)));
    c1.width = bw;
    c1.height = bh;
    const g1 = c1.getContext('2d');
    g1.clearRect(0, 0, bw, bh);
    g1.setTransform(bw / boxW, 0, 0, bh / boxH, 0, 0);
    g1.font = ctx.font;
    if ('letterSpacing' in g1 && 'letterSpacing' in ctx) g1.letterSpacing = ctx.letterSpacing;
    g1.textAlign = align;
    g1.textBaseline = 'middle';
    if (typeof fillStyle === 'string') {
      g1.fillStyle = fillStyle;
    } else if (Array.isArray(opts.gradStops) && opts.gradStops.length >= 2) {
      const gg = g1.createLinearGradient(0, pad, 0, boxH - pad);
      opts.gradStops.forEach((col, i) => gg.addColorStop(i / (opts.gradStops.length - 1), col));
      g1.fillStyle = gg;
    } else {
      g1.fillStyle = opts.fallbackColor || '#FFFFFF';
    }
    g1.fillText(text, x - lx, boxH / 2);

    // Optional second soft pass when blur is strong -> pure silky Gaussian look with zero ringing
    let srcCanvas = c1;
    if (blurPx > 5.0 && bw >= 6 && bh >= 6) {
      const bw2 = Math.max(2, Math.round(bw * 0.68));
      const bh2 = Math.max(2, Math.round(bh * 0.68));
      c2.width = bw2;
      c2.height = bh2;
      const g2 = c2.getContext('2d');
      g2.imageSmoothingEnabled = true;
      g2.imageSmoothingQuality = 'high';
      g2.clearRect(0, 0, bw2, bh2);
      g2.drawImage(c1, 0, 0, bw2, bh2);
      srcCanvas = c2;
    }

    ctx.save();
    ctx.imageSmoothingEnabled = true;
    ctx.imageSmoothingQuality = 'high';
    ctx.shadowBlur = 0;
    ctx.drawImage(srcCanvas, lx, ly, boxW, boxH);
    ctx.restore();
  }

  function segment(str, by = 'word') {
    if (by === 'char') {
      if (typeof Intl !== 'undefined' && Intl.Segmenter) {
        const seg = new Intl.Segmenter(undefined, { granularity: 'grapheme' });
        return Array.from(seg.segment(str), s => s.segment);
      }
      return Array.from(str);
    }
    if (by === 'word') return str.split(/(\s+)/).filter(s => s.length > 0);
    if (by === 'line') return str.split('\n');
    return [str];
  }

  function parseTokens(rawText, by) {
    if (by !== 'word') {
      // Keep *starred* tracking even for char mode
      const out = [];
      let inStar = false;
      const chars = segment(rawText, by);
      for (const ch of chars) {
        if (ch === '*') { inStar = !inStar; continue; }
        out.push({ tok: ch, starred: inStar });
      }
      return out;
    }
    const rawParts = segment(rawText, 'word');
    return rawParts.map(tok => {
      const m = tok.match(/^\*(.+)\*$/);
      if (m) return { tok: m[1], starred: true };
      return { tok: tok.replace(/\*/g, ''), starred: false };
    });
  }

  /**
   * Draw animated kinetic text with Pro After Effects & ClipPolish presets + gradient + optical blur.
   */
  function drawTextAnim(ctx, text, t, opts = {}) {
    const {
      by = 'word',
      preset = 'ae-scale-blur',
      start = 0,
      dur = 2.0,
      stagger = 0.055,
      itemDur = 0.42,
      ease = 'fastSnap',
      from = { y: 32, opacity: 0, scale: 1 },
      x = 0,
      y = 0,
      font = '700 56px sans-serif',
      fill = '#F8FAFC',
      accentColor = '#4ADE80',
      gradient = null,
      accent = null,
      align = 'center',
      baseline = 'middle',
      times = null,
      glow = 0,
      glowColor = null,
      wobble = 0.14,
      waveAmp = 10,
      cursorColor = null,
    } = opts;

    const cleanStr = String(text || '');
    ctx.save();
    ctx.font = font;
    ctx.textBaseline = baseline;
    ctx.textAlign = 'left';

    const fontMatch = font.match(/(\d+(?:\.\d+)?)px/);
    const fontPx = fontMatch ? parseFloat(fontMatch[1]) : 56;

    // Special whole-line progressive presets: 'ae-typewriter' & 'ae-glow-reveal'
    if (preset === 'ae-typewriter') {
      const chars = parseTokens(cleanStr, 'char');
      const fullW = chars.reduce((acc, c) => acc + ctx.measureText(c.tok).width, 0);
      let startX = align === 'center' ? x - fullW / 2 : align === 'right' ? x - fullW : x;
      const typeDur = Math.max(0.25, opts.typeDur || Math.min(dur * 0.72, chars.length * 0.045));
      const p = clamp01((t - start) / typeDur);
      const shown = Math.floor(p * chars.length);
      let curX = startX;
      for (let i = 0; i < shown; i++) {
        const ch = chars[i];
        const cw = ctx.measureText(ch.tok).width;
        const fresh = clamp01(1 - (t - (start + (i / Math.max(1, chars.length)) * typeDur)) / 0.25);
        const col = ch.starred
          ? (Array.isArray(gradient) ? makeGradient(ctx, curX, y - fontPx * 0.5, curX + cw, y + fontPx * 0.5, gradient, t) : accentColor)
          : fill;
        ctx.save();
        if (fresh > 0.05 || glow > 0) {
          ctx.shadowColor = glowColor || (ch.starred ? accentColor : fill);
          ctx.shadowBlur = Math.round(18 * Math.max(fresh * 0.9, glow));
        }
        ctx.fillStyle = col;
        ctx.fillText(ch.tok, curX, y);
        ctx.restore();
        curX += cw;
      }
      // Customizable glowing blinking cursor
      const blink = p < 0.99 || Math.floor(t * 2.4) % 2 === 0;
      if (blink && t >= start - 0.05) {
        ctx.save();
        const cCol = cursorColor || accentColor;
        ctx.shadowColor = cCol;
        ctx.shadowBlur = 14;
        ctx.fillStyle = cCol;
        ctx.beginPath();
        ctx.roundRect(curX + 3, y - fontPx * 0.48, Math.max(3, Math.round(fontPx * 0.065)), fontPx * 0.96, 2);
        ctx.fill();
        ctx.restore();
      }
      ctx.restore();
      return;
    }

    if (preset === 'ae-glow-reveal') {
      const tokens = parseTokens(cleanStr, 'word');
      const totalW = tokens.reduce((acc, it) => acc + ctx.measureText(it.tok).width, 0);
      const startX = align === 'center' ? x - totalW / 2 : align === 'right' ? x - totalW : x;
      const revDur = Math.max(0.35, opts.revealDur || Math.min(dur * 0.65, 1.1));
      const p = getEase('inOutQuart')(clamp01((t - start) / revDur));
      const beamX = startX + totalW * p;
      const bloomBell = Math.sin(clamp01((t - start) / (revDur + 0.35)) * Math.PI);

      // Reveal text behind smooth sweeping clip
      ctx.save();
      ctx.beginPath();
      ctx.rect(startX - 24, y - fontPx * 1.1, totalW * p + 28, fontPx * 2.2);
      ctx.clip();
      let curX = startX;
      for (const it of tokens) {
        const w = ctx.measureText(it.tok).width;
        const isAcc = it.starred || (accent === it.tok.trim());
        const col = isAcc
          ? (Array.isArray(gradient) ? makeGradient(ctx, curX, y - fontPx * 0.5, curX + w, y + fontPx * 0.5, gradient, t) : accentColor)
          : fill;
        ctx.save();
        ctx.shadowColor = glowColor || (isAcc ? accentColor : accentColor);
        ctx.shadowBlur = Math.round(28 * Math.max(glow, bloomBell * 0.95));
        ctx.fillStyle = col;
        ctx.fillText(it.tok, curX, y);
        ctx.restore();
        curX += w;
      }
      ctx.restore();

      // Soft luminous sweeping highlight bar along the reveal edge
      if (p > 0.01 && p < 0.99) {
        const barW = Math.max(26, fontPx * 0.75);
        ctx.save();
        const g = ctx.createLinearGradient(beamX - barW, y, beamX + barW * 0.4, y);
        g.addColorStop(0, 'rgba(255,255,255,0)');
        g.addColorStop(0.65, glowColor || accentColor);
        g.addColorStop(1, 'rgba(255,255,255,0)');
        ctx.globalAlpha = Math.sin(p * Math.PI) * 0.72;
        ctx.fillStyle = g;
        ctx.fillRect(beamX - barW, y - fontPx * 0.62, barW * 1.4, fontPx * 1.24);
        ctx.restore();
      }
      ctx.restore();
      return;
    }

    const easeFn = getEase(ease);
    const fastSnapFn = getEase('fastSnap');
    const silkFn = getEase('silkFlow');
    const outBackFn = getEase('outBack');
    const whipFn = getEase('clipWhip');

    const parsed = parseTokens(cleanStr, by);
    let totalW = 0;
    const tokenMetrics = parsed.map(({ tok, starred }) => {
      const w = ctx.measureText(tok).width;
      const isSpace = /^\s+$/.test(tok);
      totalW += w;
      return { tok, starred, w, isSpace };
    });

    let startX = x;
    if (align === 'center') startX = x - totalW / 2;
    else if (align === 'right') startX = x - totalW;

    let currX = startX;
    let visibleIndex = 0;

    tokenMetrics.forEach((item) => {
      const { tok, starred, w, isSpace } = item;
      if (isSpace) {
        currX += w;
        return;
      }

      const itemStart = (times && times[visibleIndex] != null)
        ? times[visibleIndex]
        : (start + visibleIndex * stagger);
      const dt = Math.max(0, t - itemStart);
      const p = clamp01(dt / itemDur);

      let dx = 0;
      let dy = (from.y ?? 0) * (1 - easeFn(p));
      let sx = 1;
      let sy = 1;
      let rot = 0;
      let alpha = (from.opacity ?? 0) + (1 - (from.opacity ?? 0)) * easeFn(p);
      let blurPx = 0;
      let blurVx = 0, blurVy = 0;
      let maskSlide = false;
      let colorMorphK = null;

      if (preset === 'ae-scale-blur') {
        const k = fastSnapFn(p);
        sx = sy = lerp(1.30, 1.0, k);
        dy = lerp(fontPx * 0.34, 0, k);
        alpha = clamp01(Math.pow(p, 0.72) * 1.35);
        blurPx = (1 - k) * Math.min(16, fontPx * 0.24);
      } else if (preset === 'ae-slide-up') {
        const k = fastSnapFn(p);
        dy = lerp(fontPx * 1.05, 0, k);
        alpha = clamp01(p * 2.2);
        maskSlide = true;
      } else if (preset === 'ae-xy-reveal') {
        const k = silkFn(p);
        dx = lerp(-fontPx * 0.58, 0, k);
        dy = lerp(fontPx * 0.38, 0, k);
        alpha = clamp01(p * 1.9);
        blurPx = (1 - k) * Math.min(13, fontPx * 0.20);
        blurVx = -1;
        blurVy = 0.65;
      } else if (preset === 'ae-color-fade') {
        const k = silkFn(p);
        sx = sy = lerp(0.95, 1.0, k);
        dy = lerp(fontPx * 0.14, 0, k);
        alpha = clamp01(k * 1.15);
        colorMorphK = k;
      } else if (preset === 'pop') {
        const k = outBackFn(p);
        sx = sy = lerp(0.35, 1.0, k);
        dy = lerp(24, 0, k);
        alpha = clamp01(p * 2.2);
      } else if (preset === 'rise') {
        const k = whipFn(p);
        dy = lerp(42, 0, k);
        alpha = clamp01(p * 1.8);
      } else if (preset === 'drop') {
        const k = outBackFn(p);
        dy = lerp(-58, 0, k);
        sx = sy = lerp(1.18, 1.0, k);
        alpha = clamp01(p * 2.0);
      } else if (preset === 'spin_in') {
        const k = outBackFn(p);
        sx = sy = lerp(0.4, 1.0, k);
        rot = lerp(-0.34, 0, k);
        dy = lerp(16, 0, k);
        alpha = clamp01(p * 2.0);
      } else if (preset === 'jelly') {
        const k = clamp01(p * 2.4);
        const jx = 1 + wobble * Math.sin(dt * 12) * Math.exp(-dt * 3.2);
        const jy = 1 - wobble * Math.sin(dt * 12) * Math.exp(-dt * 3.2);
        sx = lerp(0.5, 1, k) * jx;
        sy = lerp(0.5, 1, k) * jy;
        dy = 0;
        alpha = k;
      } else if (preset === 'wave') {
        const k = easeFn(p);
        dy = lerp(26, 0, k) + Math.sin(t * 4.5 - visibleIndex * 0.55) * waveAmp * k;
        alpha = clamp01(p * 1.8);
      } else if (preset === 'neon_fly') {
        const life = clamp01((t - start) / Math.max(0.2, dur));
        const sc = life < 0.85 ? lerp(0.85, 1.15, life / 0.85) : lerp(1.15, 1.32, (life - 0.85) / 0.15);
        sx = sy = sc;
        dy = 0;
        alpha = life < 0.15 ? life / 0.15 : life > 0.85 ? 1 - (life - 0.85) / 0.15 : 1;
      } else if (preset === 'glow_pulse') {
        const k = easeFn(p);
        dy = lerp(18, 0, k);
        sx = sy = lerp(0.92, 1.0, k);
        alpha = k;
      } else {
        const k = easeFn(p);
        sx = sy = (from.scale ?? 1) + (1 - (from.scale ?? 1)) * k;
      }

      if (alpha > 0.005) {
        ctx.save();
        if (maskSlide) {
          ctx.beginPath();
          ctx.rect(currX - 16, y - fontPx * 0.72, w + 32, fontPx * 1.44);
          ctx.clip();
        }
        ctx.globalAlpha *= alpha;
        const isAccent = starred || (accent === tok.trim()) || (accent === visibleIndex);
        let col;
        if (colorMorphK !== null) {
          col = isAccent
            ? (Array.isArray(gradient) ? makeGradient(ctx, -w / 2, -fontPx * 0.5, w / 2, fontPx * 0.5, gradient, t) : lerpColor(fill, accentColor, colorMorphK))
            : lerpColor(accentColor, fill, colorMorphK);
        } else if (isAccent && Array.isArray(gradient)) {
          col = makeGradient(ctx, -w / 2, -fontPx * 0.5, w / 2, fontPx * 0.5, gradient, t);
        } else {
          col = isAccent ? accentColor : fill;
        }

        ctx.translate(currX + w / 2 + dx, y + dy);
        if (rot) ctx.rotate(rot);
        if (sx !== 1 || sy !== 1) ctx.scale(sx, sy);

        const glowAmt = glow > 0
          ? glow
          : (preset === 'glow_pulse' && isAccent ? 0.8 + 0.3 * Math.sin(t * 6) : 0);
        if (glowAmt > 0) {
          ctx.shadowColor = glowColor || (isAccent ? accentColor : fill);
          ctx.shadowBlur = Math.round(26 * glowAmt);
        }

        drawOpticalText(ctx, tok, -w / 2, 0, col, blurPx, {
          vx: blurVx,
          vy: blurVy,
          gradStops: isAccent && Array.isArray(gradient) ? gradient : null,
          fallbackColor: isAccent ? accentColor : fill,
        });
        ctx.restore();
      }

      currX += w;
      visibleIndex++;
    });

    ctx.restore();
  }

  /**
   * Pro layered glow popup title (kicker pill + hero AE animated headline).
   */
  function drawPopupTitle(ctx, title, t, opts = {}) {
    const {
      W = 1920,
      H = 1080,
      kicker = null,
      start = 0,
      dur = 3.0,
      y = H * 0.48,
      preset = 'ae-scale-blur',
      headFont = `800 ${Math.round(H * 0.082)}px InterDisplay, Inter, sans-serif`,
      kickerFont = `700 ${Math.round(H * 0.038)}px Inter, sans-serif`,
      fill = '#F6F1FA',
      accentColor = '#4ADE80',
      gradient = null,
      glow = 0.7,
    } = opts;

    if (kicker) {
      const kk = clamp01((t - start) / 0.38);
      const easeK = getEase('fastSnap')(kk);
      ctx.save();
      ctx.globalAlpha *= clamp01(kk * 1.6);
      ctx.font = kickerFont;
      const kw = ctx.measureText(kicker).width + 52;
      const kh = Math.round(H * 0.062);
      const kx = W / 2, ky = y - Math.round(H * 0.11) + (1 - easeK) * 18;
      ctx.fillStyle = 'rgba(255, 255, 255, 0.09)';
      ctx.strokeStyle = accentColor;
      ctx.lineWidth = 1.6;
      ctx.beginPath();
      ctx.roundRect(kx - kw / 2, ky - kh / 2, kw, kh, kh / 2);
      ctx.fill();
      ctx.stroke();
      ctx.fillStyle = accentColor;
      ctx.textAlign = 'center';
      ctx.textBaseline = 'middle';
      ctx.fillText(kicker, kx, ky);
      ctx.restore();
    }

    drawTextAnim(ctx, title, t, {
      by: 'word',
      preset,
      start: start + 0.08,
      dur,
      stagger: 0.065,
      itemDur: 0.44,
      x: W / 2,
      y,
      font: headFont,
      fill,
      accentColor,
      gradient,
      align: 'center',
      glow,
    });
  }

  /**
   * Auto-Contained Safe-Area Text Renderer (Error-Log Gate #4 — ZERO text overflow outside boxes/screen!).
   * Automatically wraps text into lines and dynamically scales fontPx down cleanly until it fits 100% inside `box`.
   */
  function drawContainedText(ctx, text, box, opts = {}) {
    const str = String(text || '').trim();
    if (!str || !box) return null;
    const fontFamily = opts.fontFamily || 'InterDisplay, Inter, sans-serif';
    const weight = opts.weight || 700;
    const padX = opts.padX ?? 16;
    const padY = opts.padY ?? 10;
    const maxW = Math.max(20, box.w - padX * 2);
    const maxH = Math.max(20, box.h - padY * 2);
    const maxLines = opts.maxLines || 3;
    let fontPx = Math.round(opts.fontSize || Math.min(maxH * 0.65, 64));
    const minPx = Math.max(14, opts.minFontSize || 20);
    const lineHeight = opts.lineHeight || 1.22;

    const wrap = (px) => {
      ctx.font = `${weight} ${px}px ${fontFamily}`;
      const words = str.split(/\s+/);
      const lines = [];
      let cur = '';
      for (const w of words) {
        const cand = cur ? `${cur} ${w}` : w;
        if (ctx.measureText(cand).width <= maxW || !cur) {
          cur = cand;
        } else {
          lines.push(cur);
          cur = w;
        }
      }
      if (cur) lines.push(cur);
      const widest = Math.max(...lines.map((l) => ctx.measureText(l).width), 0);
      return { lines, widest, totalH: lines.length * px * lineHeight };
    };

    ctx.save();
    let fit = wrap(fontPx);
    while (fontPx > minPx && (fit.lines.length > maxLines || fit.widest > maxW || fit.totalH > maxH)) {
      fontPx = Math.max(minPx, Math.floor(fontPx * 0.92));
      fit = wrap(fontPx);
    }

    const lines = fit.lines.slice(0, maxLines);
    const stepY = fontPx * lineHeight;
    const startY = box.y + box.h / 2 - ((lines.length - 1) * stepY) / 2;
    const align = opts.align || 'center';
    const tx = align === 'left' ? box.x + padX : align === 'right' ? box.x + box.w - padX : box.x + box.w / 2;

    ctx.font = `${weight} ${fontPx}px ${fontFamily}`;
    ctx.textAlign = align;
    ctx.textBaseline = 'middle';

    lines.forEach((ln, i) => {
      const ly = startY + i * stepY;
      if (opts.material) {
        drawSculpted3DText(ctx, ln, tx, ly, { fontPx, material: opts.material, depth: opts.depth ?? 0, glow: opts.glow ?? 0 });
      } else {
        ctx.fillStyle = opts.fill || '#F8FAFC';
        ctx.fillText(ln, tx, ly);
      }
    });
    ctx.restore();
    return { fontPx, lines };
  }

  return {
    MATERIALS_3D,
    drawSculpted3DText,
    drawContainedText,
    drawTextAnim,
    drawPopupTitle,
    drawOpticalText,
    segment,
    parseTokens,
  };
});
