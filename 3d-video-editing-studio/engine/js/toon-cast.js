// Hand-Inked 2D Bean-Head Cartoon Character Cards + In-World 3D Action FX Sprites (adapted from claude-animated-shorts).
// Renders flat 600x1000 superellipse bean-head characters with variable-width plum ink (#241726), soft painted
// crescents, 14 expressive deadpan/shock/laugh/pained faces, automatic 4-frame blinks, custom story outfits &
// held props, real scene-lit shading, tight multiply ground contact shadows, and 9 animated 3D action FX sprites!
import * as THREE from 'three';
import { NOINK } from './ink-pass.js';

export const INK = '#241726';
const SKIN_DEF = '#fff7ec';
const WHITE = '#ffffff';
const MOUTH = '#5a1e28';
const TONGUE = '#e86e78';

const rad = (d) => (d * Math.PI) / 180;
const clamp = (x, a, b) => Math.max(a, Math.min(b, x));
const rnd = (seed, k) => { const x = Math.sin(seed * 127.1 + k * 311.7) * 43758.5453; return x - Math.floor(x); };
const mul = (c, m) => {
  const n = parseInt(c.slice(1), 16);
  const ch = (v, k) => Math.min(255, Math.round(v * k)).toString(16).padStart(2, '0');
  return `#${ch((n >> 16) & 255, m[0])}${ch((n >> 8) & 255, m[1])}${ch(n & 255, m[2])}`;
};
const mix = (a, b, t) => {
  const A = parseInt(a.slice(1), 16), B = parseInt(b.slice(1), 16);
  const ch = (s) => Math.round(((A >> s) & 255) * (1 - t) + ((B >> s) & 255) * t).toString(16).padStart(2, '0');
  return `#${ch(16)}${ch(8)}${ch(0)}`;
};
const lerp2 = (a, b, t) => [a[0] + (b[0] - a[0]) * t, a[1] + (b[1] - a[1]) * t];
const curve = (a, k, b, n = 10) => {
  const c = [2 * k[0] - (a[0] + b[0]) / 2, 2 * k[1] - (a[1] + b[1]) / 2], out = [];
  for (let i = 0; i <= n; i++) {
    const t = i / n, s = 1 - t;
    out.push([s * s * a[0] + 2 * s * t * c[0] + t * t * b[0], s * s * a[1] + 2 * s * t * c[1] + t * t * b[1]]);
  }
  return out;
};
const rotPts = (pts, a, cx, cy) => pts.map(([x, y]) => [cx + (x - cx) * Math.cos(a) - (y - cy) * Math.sin(a), cy + (x - cx) * Math.sin(a) + (y - cy) * Math.cos(a)]);
const ellPts = (cx, cy, rx, ry, a0 = 0, a1 = 360, rot = 0, n = 40) => {
  const r = rad(rot), pts = [];
  for (let i = 0; i <= n; i++) {
    const a = rad(a0 + ((a1 - a0) * i) / n), x = rx * Math.cos(a), y = ry * Math.sin(a);
    pts.push([cx + x * Math.cos(r) - y * Math.sin(r), cy + x * Math.sin(r) + y * Math.cos(r)]);
  }
  return pts;
};
const rrect = (x0, y0, x1, y1, r, n = 6) => {
  const pts = [];
  for (const [cx, cy, a] of [[x1 - r, y0 + r, -90], [x1 - r, y1 - r, 0], [x0 + r, y1 - r, 90], [x0 + r, y0 + r, 180]])
    for (let i = 0; i <= n; i++) pts.push([cx + r * Math.cos(rad(a + (90 * i) / n)), cy + r * Math.sin(rad(a + (90 * i) / n))]);
  return pts;
};

export class Pen {
  constructor(g) { this.g = g; this.ol = 12; this.rot = null; }
  P(x, y) {
    if (!this.rot) return [x, y];
    const [a, cx, cy, dx = 0, dy = 0] = this.rot, c = Math.cos(a), s = Math.sin(a);
    return [cx + (x - cx) * c - (y - cy) * s + dx, cy + (x - cx) * s + (y - cy) * c + dy];
  }
  path(pts, close) {
    const g = this.g; g.beginPath();
    pts.forEach((p, i) => { const [x, y] = this.P(p[0], p[1]); if (i) g.lineTo(x, y); else g.moveTo(x, y); });
    if (close) g.closePath();
  }
  poly(pts, fill, ol) {
    const g = this.g, w = ol ?? this.ol;
    this.path(pts, true);
    if (fill) { g.fillStyle = fill; g.fill(); }
    if (w) { g.lineWidth = w; g.strokeStyle = INK; g.lineJoin = 'round'; g.stroke(); }
  }
  ell(cx, cy, rx, ry, fill, ol, a0 = 0, a1 = 360, rot = 0) { this.poly(ellPts(cx, cy, rx, ry, a0, a1, rot), fill, ol); }
  stroke(pts, w, fill = INK) {
    const g = this.g; g.lineCap = 'round'; g.lineJoin = 'round';
    this.path(pts, false); g.strokeStyle = fill; g.lineWidth = w; g.stroke();
  }
  arc(cx, cy, rx, ry, a0, a1, w, fill = INK) {
    const pts = [];
    for (let i = 0; i <= 20; i++) pts.push([cx + rx * Math.cos(rad(a0 + ((a1 - a0) * i) / 20)), cy + ry * Math.sin(rad(a0 + ((a1 - a0) * i) / 20))]);
    this.stroke(pts, w, fill);
  }
  dot(cx, cy, r, fill = INK) { const [x, y] = this.P(cx, cy); this.g.beginPath(); this.g.arc(x, y, r, 0, Math.PI * 2); this.g.fillStyle = fill; this.g.fill(); }
  clip(pts, fn) { const g = this.g; g.save(); this.path(pts, true); g.clip(); fn(); g.restore(); }
  band(pts, fill, w, rim, cap = 'butt') {
    const g = this.g; g.lineCap = cap; g.lineJoin = 'round';
    this.path(pts, false); g.strokeStyle = INK; g.lineWidth = w + 2 * rim; g.stroke();
    this.path(pts, false); g.strokeStyle = fill; g.lineWidth = w; g.stroke(); g.lineCap = 'round';
  }
  shadedFill(pts, base, shadow, light, R) {
    const g = this.g, n = pts.length; let cx = 0, cy = 0;
    for (const [x, y] of pts) { cx += x / n; cy += y / n; }
    const [gx, gy] = this.P(cx + Math.cos(light) * 0.45 * R, cy + Math.sin(light) * 0.45 * R);
    const gr = g.createRadialGradient(gx, gy, 0, gx, gy, 1.25 * R);
    gr.addColorStop(0, base); gr.addColorStop(0.84, base); gr.addColorStop(1, shadow);
    this.path(pts, true); g.fillStyle = gr; g.fill();
  }
  gradFill(pts, base, shadow, light) {
    const g = this.g, dx = Math.cos(light), dy = Math.sin(light), n = pts.length;
    let cx = 0, cy = 0, lo = Infinity, hi = -Infinity;
    for (const [x, y] of pts) { cx += x / n; cy += y / n; const d = x * dx + y * dy; lo = Math.min(lo, d); hi = Math.max(hi, d); }
    const dc = cx * dx + cy * dy;
    const [ax, ay] = this.P(cx + dx * (hi - dc), cy + dy * (hi - dc)), [bx, by] = this.P(cx + dx * (lo - dc), cy + dy * (lo - dc));
    const gr = g.createLinearGradient(ax, ay, bx, by);
    gr.addColorStop(0, base); gr.addColorStop(0.24, base); gr.addColorStop(1, shadow);
    this.path(pts, true); g.fillStyle = gr; g.fill();
  }
  inkRing(pts, w0, thick, k = 0.44, col = INK) {
    const n = pts.length; let cx = 0, cy = 0;
    for (const [x, y] of pts) { cx += x / n; cy += y / n; }
    const out = [], inn = [];
    pts.forEach((q, i) => {
      const a = pts[(i + n - 1) % n], b = pts[(i + 1) % n];
      let nx = b[1] - a[1], ny = a[0] - b[0];
      const l = Math.hypot(nx, ny) || 1; nx /= l; ny /= l;
      const h = 0.5 * w0 * (1 + k * Math.cos(Math.atan2(q[1] - cy, q[0] - cx) - thick));
      out.push([q[0] + nx * h, q[1] + ny * h]); inn.push([q[0] - nx * h, q[1] - ny * h]);
    });
    const g = this.g;
    const trace = (r) => { r.forEach(([x0, y0], i) => { const [x, y] = this.P(x0, y0); if (i) g.lineTo(x, y); else g.moveTo(x, y); }); g.closePath(); };
    g.beginPath(); trace(out); trace(inn.reverse()); g.fillStyle = col; g.fill('evenodd');
  }
}

const taper = (p, a, b, wa, wb, col = INK) => {
  const dx = b[0] - a[0], dy = b[1] - a[1], l = Math.hypot(dx, dy) || 1, nx = -dy / l, ny = dx / l;
  p.poly([[a[0] + nx * wa / 2, a[1] + ny * wa / 2], [b[0] + nx * wb / 2, b[1] + ny * wb / 2],
    [b[0] - nx * wb / 2, b[1] - ny * wb / 2], [a[0] - nx * wa / 2, a[1] - ny * wa / 2]], col, 0);
  p.dot(a[0], a[1], wa / 2, col); p.dot(b[0], b[1], wb / 2, col);
};

const blobPts = (cx, cy, B, n = 64) => {
  const pts = [];
  for (let i = 0; i < n; i++) {
    const t = (i / n) * Math.PI * 2, c = Math.cos(t), s = Math.sin(t), e = 2 / (s < 0 ? B.nTop : B.nBot);
    let X = Math.sign(c) * Math.abs(c) ** e, Y = Math.sign(s) * Math.abs(s) ** e;
    X *= (1 + B.egg * Y) * (1 + B.asym * Math.sign(X));
    const x = B.a * X, y = B.b * Y;
    pts.push([cx + x * Math.cos(B.rot) - y * Math.sin(B.rot), cy + x * Math.sin(B.rot) + y * Math.cos(B.rot)]);
  }
  return pts;
};

// ---------------- Story Outfits (Pirate/Naval, 1831 Soldiers, Modern Hoodie, Noir, Medical, Mythology) ----------------
export const TOON_OUTFITS = {
  chef:      { skin: '#ffffff', jacket: '#f6f3ec', pants: '#2c303a', boots: INK, hat: 'chef', buttons: '#2c303a', prop: 'cauldron' },
  captain:   { skin: '#ffffff', jacket: '#23427a', pants: '#1a2744', boots: INK, hat: 'tricorne', belt: '#e8c45a', buttons: '#f4c430', moustache: '#2c1e16', beard: '#2c1e16' },
  pirate:    { skin: '#fff4e6', jacket: '#d93829', stripes: '#ffffff', pants: '#23262e', boots: INK, hat: 'bandana', hatColor: '#d93829', eyepatch: true },
  sailor:    { skin: '#ffffff', jacket: '#2a6bd1', stripes: '#ffffff', pants: '#1f2937', boots: INK, hat: 'bandana', hatColor: '#2a6bd1' },
  soldier:   { skin: '#ffe2c2', jacket: '#357650', pants: '#3d4440', boots: INK, hat: 'shako', belt: '#f1efe6', buttons: '#d9dde0', prop: 'rifle' },
  officer:   { skin: '#ffe2c2', jacket: '#c0353a', pants: '#2a2e38', boots: INK, hat: 'shako_tall', sash: '#f4c430', buttons: '#f4c430', moustache: '#4a3020', build: 'stout', prop: 'sword' },
  hoodie:    { skin: '#fff5eb', jacket: '#f08a2c', pants: '#243048', boots: '#f4f1ea', hat: 'hair_spiky', hair: '#d95d1e' },
  kid:       { skin: '#ffe2c2', jacket: '#f08a2c', pants: '#3b5b9a', boots: '#f4f1ea', hat: 'cap', cap: '#e2453c', build: 'kid' },
  doctor:    { skin: '#ffe2c2', jacket: '#f4f7fb', pants: '#2b5d8f', boots: INK, hat: 'hair', hair: '#3b2716', buttons: '#38bdf8' },
  detective: { skin: '#ffe2c2', jacket: '#4d4136', pants: '#23201d', boots: INK, hat: 'tophat', belt: '#8c6d46' },
  hooded:    { skin: '#161a24', jacket: '#1b2030', pants: '#10131d', boots: INK, hat: 'hood', glowingEyes: true },
  villager:  { skin: '#ffe2c2', jacket: '#7b5ac9', pants: '#3b3f52', boots: '#5a3b2a', hat: 'hair', hair: '#5a3b2a' },
  king:      { skin: '#ffe2c2', jacket: '#9b1c2e', pants: '#3a1a40', boots: INK, hat: 'crown', sash: '#f4c430', moustache: '#3a2a1a', build: 'stout' },
  scientist: { skin: '#fff5eb', jacket: '#eef4fa', pants: '#334155', boots: INK, hat: 'hair_spiky', hair: '#cbd5e1' },
  sage:      { skin: '#f5cfa0', jacket: '#e86f2c', pants: '#d9531e', boots: '#7a4a2c', hat: 'bun', hair: '#e2e8f0', beard: '#e2e8f0' },
};

const FACE_MAP = {
  neutral: { eye: 'lid', brow: [0, -1], mouth: 'dash' },
  smile: { eye: 'dot', brow: [0, -1], mouth: 'smile' },
  grin: { eye: 'happy', brow: [-3, -3], mouth: 'grin' },
  happy: { eye: 'happy', brow: [-2, -2], mouth: 'smileWide' },
  laugh: { eye: 'squeeze', brow: [-4, -4], mouth: 'laugh' },
  smirk: { eye: 'lid', brow: [1, -3], mouth: 'smirk' },
  stern: { eye: 'lid', brow: [4, -2], mouth: 'frown' },
  angry: { eye: 'lid', brow: [6, -3], mouth: 'teeth' },
  furious: { eye: 'shock', brow: [7, -4], mouth: 'teeth' },
  shock: { eye: 'shock', brow: [-7, -6], mouth: 'O' },
  surprised: { eye: 'shock', brow: [-6, -5], mouth: 'o' },
  scared: { eye: 'shock', brow: [-4, 3], mouth: 'wave' },
  nervous: { eye: 'small', brow: [-3, 2], mouth: 'wave' },
  sus: { eye: 'lid', brow: [3, -4], mouth: 'dash' },
  sad: { eye: 'small', brow: [-4, 3], mouth: 'frown' },
  dazed: { eye: 'spiral', brow: [-3, 2], mouth: 'wave' },
  pained: { eye: 'squeeze', brow: [-3, 2], mouth: 'teeth' },
  cool: { eye: 'lid', brow: [0, -2], mouth: 'smirk' },
  talk: { eye: 'dot', brow: [-1, -1], mouth: 'grin' },
  whistle: { eye: 'dash', brow: [-2, -4], mouth: 'o' },
};

function drawToonFace(p, cx, cy, W, exprKey, facing, blink, o) {
  const u = W / 100;
  const F = FACE_MAP[exprKey] || FACE_MAP.smile;
  const fx = cx + 7 * u * facing, ex = (F.eye === 'shock' ? 12 : 13) * u, ey = cy;
  const lw = 3.8 * u;

  if (o.glowingEyes) {
    // Creepy glowing cinema villain/shopkeeper smile & eyes inside dark hood (short05 style!)
    for (const s of [-1, 1]) p.ell(fx + s * 13 * u, ey - 2 * u, 6.5 * u, 5 * u, '#eef6ff', 0);
    p.ell(fx, cy + 20 * u, 16 * u, 10 * u, '#eef6ff', 2 * u, 0, 180);
    for (let k = -2; k <= 2; k++) p.stroke([[fx + k * 5 * u, cy + 20 * u], [fx + k * 5 * u, cy + 29 * u]], 1.8 * u, '#161a24');
    return;
  }

  for (const s of [-1, 1]) {
    const x = fx + s * ex;
    if (o.eyepatch && s === -1) {
      p.stroke([[cx - 48 * u, ey - 14 * u], [cx + 46 * u, ey + 6 * u]], 3.5 * u, INK);
      p.ell(x, ey, 11 * u, 9 * u, '#1a1822', 2.5 * u);
      continue;
    }
    const k = blink ? 'dash' : F.eye;
    if (k === 'dot') p.ell(x + facing * 2 * u, ey, 4 * u, 5.5 * u, INK, 0);
    else if (k === 'small') p.ell(x + facing * 2 * u, ey, 3.2 * u, 4.4 * u, INK, 0);
    else if (k === 'lid') { p.ell(x, ey - u, 7.2 * u, 6 * u, INK, 0, 0, 180); p.stroke([[x - 9 * u, ey - u], [x + 9 * u, ey - u]], lw); }
    else if (k === 'happy') p.arc(x, ey + 3 * u, 8.5 * u, 6 * u, 200, 340, lw);
    else if (k === 'dash') p.stroke([[x - 8.5 * u, ey], [x + 8.5 * u, ey]], lw);
    else if (k === 'squeeze') p.stroke([[x + 6 * u * s, ey - 5 * u], [x - 6 * u * s, ey], [x + 6 * u * s, ey + 5 * u]], lw);
    else if (k === 'shock') { p.ell(x, ey, 11.5 * u, 11.5 * u, WHITE, 2.8 * u); p.dot(x - s * 1.2 * u, ey + 1.2 * u, 3.3 * u); }
    else if (k === 'spiral') { const sp = []; for (let i = 1; i < 14; i++) sp.push([x + Math.cos(i * .9) * i * .55 * u, ey + Math.sin(i * .9) * i * .55 * u]); p.stroke(sp, 2.5 * u); }
    const [dI, dO] = F.brow, by = ey - 19 * u;
    if (k === 'shock') p.arc(x, by - 5 * u, 9 * u, 3.2 * u, 200, 340, 4 * u);
    else taper(p, [x - s * 8.5 * u, by + dI * u], [x + s * 8.5 * u, by + dO * u], 5.2 * u, 2.4 * u);
  }
  const mx = cx + 8 * u * facing, my = cy + 20 * u, mw = 4 * u;
  const mk = F.mouth;
  if (mk === 'dash') p.stroke([[mx - 6 * u, my], [mx + 6 * u, my - .8 * u]], mw);
  else if (mk === 'frown') p.arc(mx, my + 4 * u, 7 * u, 4 * u, 200, 340, mw);
  else if (mk === 'smirk') p.arc(mx + u, my - 3 * u, 7.5 * u, 4 * u, 10, 150, mw);
  else if (mk === 'smile') p.arc(mx, my - 3 * u, 8.5 * u, 4.8 * u, 20, 160, mw);
  else if (mk === 'smileWide') p.arc(mx, my - 4 * u, 11.5 * u, 6.5 * u, 15, 165, mw);
  else if (mk === 'o') p.ell(mx + 3 * u, my, 4 * u, 4.5 * u, MOUTH, 2.8 * u);
  else if (mk === 'O') p.ell(mx, my + 2 * u, 9.5 * u, 11.5 * u, MOUTH, 3.2 * u);
  else if (mk === 'grin' || mk === 'laugh') {
    const rx = mk === 'laugh' ? 16 * u : 12.5 * u, ry = mk === 'laugh' ? 11.5 * u : 8.5 * u;
    p.ell(mx, my - u, rx, ry, MOUTH, 0, 0, 180);
    p.clip([[mx - rx, my - u], [mx + rx, my - u], [mx + rx, my + 2.5 * u], [mx - rx, my + 2.5 * u]], () => p.ell(mx, my - u, rx, ry, WHITE, 0, 0, 180));
    if (mk === 'laugh') p.ell(mx + 2 * u, my + .55 * ry, .4 * rx, .28 * ry, TONGUE, 0);
    p.ell(mx, my - u, rx, ry, null, 3 * u, 0, 180);
  } else if (mk === 'teeth') {
    p.poly([[mx - 12 * u, my - 4 * u], [mx + 12 * u, my - 4 * u], [mx + 11 * u, my + 4.5 * u], [mx - 11 * u, my + 4.5 * u]], WHITE, 3 * u);
    for (const j of [-1, 0, 1]) p.stroke([[mx + j * 6 * u, my - 4 * u], [mx + j * 6 * u, my + 4.5 * u]], 1.6 * u);
  } else if (mk === 'wave') {
    const s = []; for (let i = 0; i <= 12; i++) s.push([mx - 9 * u + i * 1.5 * u, my + 1.8 * u * Math.sin(i * 1.3)]); p.stroke(s, 3.2 * u);
  }
  if (o.moustache) for (const s of [-1, 1]) taper(p, [mx + s * 1.5 * u, cy + 12 * u], [mx + s * 17 * u, cy + 14 * u], 5.2 * u, 1.8 * u, o.moustache);
  if (exprKey === 'nervous' || exprKey === 'scared') p.ell(cx + 42 * u, cy - 22 * u, 3.8 * u, 6.2 * u, '#8fd8ff', 2.2 * u);
}

function drawToonHat(p, o, hp, H, cx, hc, light, ow) {
  const W = 2 * H.a, HH = 2 * H.b, u = W / 100, crown = hc - H.b;
  if (o.hat === 'chef') {
    const yb = crown + 0.16 * HH;
    p.poly([[cx - 42 * u, yb], [cx + 42 * u, yb], [cx + 44 * u, yb - 42 * u], [cx - 44 * u, yb - 42 * u]], '#f8f6f0', ow);
    for (const [ox, oy, r] of [[-26, -54, 24], [0, -64, 28], [26, -54, 24]]) p.ell(cx + ox * u, yb + oy * u, r * u, r * .88 * u, '#ffffff', ow);
    p.poly([[cx - 41 * u, yb - 2 * u], [cx + 41 * u, yb - 2 * u], [cx + 41 * u, yb - 42 * u], [cx - 41 * u, yb - 42 * u]], '#f8f6f0', 0);
    p.stroke([[cx - 42 * u, yb], [cx + 42 * u, yb]], ow);
  } else if (o.hat === 'tricorne') {
    const yb = crown + 0.22 * HH;
    p.poly([[cx - 72 * u, yb + 4 * u], [cx - 42 * u, yb - 48 * u], [cx, yb - 62 * u], [cx + 42 * u, yb - 48 * u], [cx + 72 * u, yb + 4 * u], [cx, yb + 12 * u]], '#1c2b4a', ow);
    p.stroke([[cx - 64 * u, yb + 2 * u], [cx, yb - 46 * u], [cx + 64 * u, yb + 2 * u]], 5 * u, '#f4c430');
    p.ell(cx, yb - 24 * u, 11 * u, 11 * u, '#f4c430', 2.5 * u);
  } else if (o.hat === 'bandana') {
    const cut = crown + 0.34 * HH;
    const arc = hp.filter(([, y]) => y < cut).map(([x, y]) => [cx + (x - cx) * 1.04, hc + (y - hc) * 1.04]);
    if (arc.length > 3) {
      p.shadedFill(arc, o.hatColor || '#d93829', mul(o.hatColor || '#d93829', [0.65, 0.62, 0.72]), light, H.a);
      p.poly(arc, null, ow);
    }
    // Tied bandana tails on right side
    p.poly([[cx + 44 * u, cut - 6 * u], [cx + 76 * u, cut - 14 * u], [cx + 68 * u, cut + 8 * u]], o.hatColor || '#d93829', ow * .8);
  } else if (o.hat === 'shako' || o.hat === 'shako_tall') {
    const tall = o.hat === 'shako_tall', yb = crown + 0.24 * HH, ht = (tall ? 0.66 : 0.56) * HH;
    const body = [[cx - 46 * u, yb], [cx + 46 * u, yb], [cx + 52 * u, yb - ht], [cx - 52 * u, yb - ht]];
    p.shadedFill(body, '#3a3d47', '#24262d', light, 52 * u); p.poly(body, null, ow);
    if (tall) p.band([[cx - 50 * u, yb - ht + 14 * u], [cx + 50 * u, yb - ht + 14 * u]], '#e8c45a', 11 * u, 2 * u);
    p.ell(cx, yb + 3 * u, 36 * u, 9 * u, '#16171b', 2.5 * u, 0, 180);
    p.ell(cx, yb - ht - 6 * u, 8 * u, 8 * u, '#2b7a4b', 2.5 * u);
  } else if (o.hat === 'crown') {
    const yb = crown + 0.14 * HH;
    p.poly([[cx - 42 * u, yb], [cx - 48 * u, yb - 46 * u], [cx - 20 * u, yb - 24 * u], [cx, yb - 54 * u], [cx + 20 * u, yb - 24 * u], [cx + 48 * u, yb - 46 * u], [cx + 42 * u, yb]], '#f4c430', ow);
    p.ell(cx, yb - 16 * u, 8 * u, 8 * u, '#e63946', 2 * u);
  } else if (o.hat === 'tophat') {
    const yb = crown + 0.22 * HH;
    p.poly([[cx - 34 * u, yb], [cx + 34 * u, yb], [cx + 38 * u, yb - 68 * u], [cx - 38 * u, yb - 68 * u]], '#2e2a36', ow);
    p.band([[cx - 35 * u, yb - 14 * u], [cx + 35 * u, yb - 14 * u]], '#c0353a', 10 * u, 1.5 * u);
    p.ell(cx, yb + 2 * u, 54 * u, 8 * u, '#1d1b22', ow);
  } else if (o.hat === 'cap') {
    const cut = crown + 0.34 * HH;
    const arc = hp.filter(([, y]) => y < cut).map(([x, y]) => [cx + (x - cx) * 1.04, hc + (y - hc) * 1.04]);
    if (arc.length > 3) { p.shadedFill(arc, o.cap || '#e2453c', mul(o.cap || '#e2453c', [.65, .62, .72]), light, H.a); p.poly(arc, null, ow); }
    p.ell(cx + 8 * u, cut + 2 * u, 38 * u, 10 * u, mul(o.cap || '#e2453c', [.8, .8, .8]), ow, 0, 180);
  } else if (o.hat === 'hair' || o.hat === 'hair_spiky') {
    const col = o.hair || '#5a3b2a', yb = crown + 0.30 * HH;
    if (o.hat === 'hair_spiky') {
      p.poly([[cx - 48 * u, yb], [cx - 56 * u, yb - 28 * u], [cx - 26 * u, yb - 56 * u], [cx - 10 * u, yb - 36 * u], [cx + 8 * u, yb - 64 * u], [cx + 26 * u, yb - 38 * u], [cx + 48 * u, yb - 48 * u], [cx + 46 * u, yb]], col, ow);
    } else {
      const arc = hp.filter(([, y]) => y < yb + 12 * u).map(([x, y]) => [cx + (x - cx) * 1.04, hc + (y - hc) * 1.04]);
      if (arc.length > 3) { p.shadedFill(arc, col, mul(col, [.65, .62, .7]), light, H.a); p.poly(arc, null, ow); }
    }
  } else if (o.hat === 'hood') {
    const hh = blobPts(cx, hc - 6 * u, { a: H.a * 1.24, b: H.b * 1.24, nTop: 1.5, nBot: 2.2, egg: -.08, asym: 0, rot: 0 });
    p.poly(hh, null, ow * 1.2);
  }
}

export function drawToonBody(p, o, opts = {}) {
  const { phase = 0, expr = 'smile', mode = 'stand', prop = o.prop || null, tilt = 0, facing = 0, seed = 1, blink = false, light = rad(-120) } = opts;
  const isKid = o.build === 'kid', isStout = o.build === 'stout';
  const a = isKid ? 112 : 118, torsoH = isKid ? 0.85 : isStout ? 1.15 : 1.10, legsH = isKid ? 1.0 : 1.38, tw = isKid ? 0.72 : isStout ? 0.92 : 0.80;
  const skin = o.skin || SKIN_DEF, two = Math.PI * 2;
  const H = { a, b: a * 0.94, nTop: 1.75, nBot: 2.3, egg: -0.12, asym: 0.06 * (facing || 1), rot: rad(4 * (rnd(seed, 7) - 0.5)) };
  const W = 2 * H.a, HH = 2 * H.b, u = W / 100, sole = 975;
  const bob = (mode === 'march' || mode === 'walk' || mode === 'run') ? 0.028 * (1 + torsoH + legsH) * HH * Math.cos(2 * two * phase) : 0;
  const torsoBot = mode === 'sit' ? sole - 0.2 * HH : sole - legsH * HH + bob;
  const chin = torsoBot - torsoH * HH, hc = chin - H.b, crown = hc - H.b, hipY = torsoBot - 0.12 * HH;
  const thick = Math.atan2(-Math.sin(light) + 0.8, -Math.cos(light)), ow = 5.4 * u;
  const legCol = mix(o.pants || '#2a2e38', INK, 0.55), armCol = mix(o.jacket || '#357650', INK, 0.5), footCol = o.boots || INK;

  // ---- LEGS
  p.rot = null;
  if (mode === 'fall' || mode === 'jump') {
    for (const s of [-1, 1]) {
      const h = [300 + s * 15 * u, hipY], k = [300 + s * 46 * u, hipY + 0.45 * HH], f = [300 + s * 68 * u, hipY + (mode === 'fall' ? 0.25 : 0.7) * HH];
      p.stroke(curve(h, k, f), 5.8 * u, legCol);
      p.stroke([f, [f[0] + s * 14 * u, f[1] - 4 * u]], 7.5 * u, footCol);
    }
  } else {
    const lift = mode === 'run' ? 92 : mode === 'march' ? 76 : mode === 'walk' ? 48 : 0;
    for (const [s, ph] of [[-1, 0], [1, 0.5]]) {
      const up = Math.max(0, Math.sin(two * (phase + ph))) * lift;
      const hx = 300 + s * 15 * u, fx = 300 + s * 22 * u, fy = sole - 4 * u - up;
      const k = [(hx + fx) / 2 + s * (2 * u + up * 0.18), (hipY + fy) / 2 - up * 0.08];
      p.stroke(curve([hx, hipY], k, [fx, fy]), 5.8 * u, legCol);
      p.stroke([[fx - s * 3 * u, fy], [fx + s * 13 * u, fy + 0.5 * u]], 7.6 * u, footCol);
    }
  }

  // ---- TORSO
  const sway = (mode === 'march' || mode === 'walk' || mode === 'run') ? 2.0 * Math.sin(two * phase) : 0;
  const A = tilt + sway;
  p.rot = A ? [rad(A), 300, hipY] : null;
  const T = { a: ((tw / 2) * W) / 1.06, b: 0.5 * (torsoBot - (chin - 0.25 * HH)), nTop: 2.2, nBot: 2.6, egg: isStout ? 0.17 : 0.12, asym: 0.04 * facing, rot: 0 };
  const tcx = 300 + 3 * u * facing, tcy = torsoBot - T.b, tp = blobPts(tcx, tcy, T);
  const sh = (s) => [tcx + s * 0.85 * T.a, chin + 0.12 * HH];
  const sw = (mode === 'march' || mode === 'walk' || mode === 'run') ? Math.sin(two * phase) : 0;

  // Arms behind / in front depending on action
  const drawArm = (pts) => { p.stroke(curve(pts[0], pts[1], pts[2]), 5.4 * u, armCol); p.dot(pts[2][0], pts[2][1], 5.8 * u); };
  const armL = mode === 'cheer' || mode === 'fall' || mode === 'shock'
    ? [sh(-1), [tcx - 1.25 * T.a, chin - 0.18 * HH], [tcx - 1.42 * T.a, chin - 0.58 * HH]]
    : [sh(-1), [tcx - 1.15 * T.a, chin + 0.55 * HH], [tcx - 1.15 * T.a - sw * 14 * u, chin + 1.02 * HH]];
  const armR = mode === 'cheer' || mode === 'fall' || mode === 'shock'
    ? [sh(1), [tcx + 1.25 * T.a, chin - 0.18 * HH], [tcx + 1.42 * T.a, chin - 0.58 * HH]]
    : mode === 'point' || mode === 'pour'
      ? [sh(1), [tcx + 1.25 * T.a, chin + 0.30 * HH], [tcx + 1.62 * T.a, chin + 0.12 * HH]]
      : [sh(1), [tcx + 1.15 * T.a, chin + 0.55 * HH], [tcx + 1.15 * T.a + sw * 14 * u, chin + 1.02 * HH]];

  drawArm(armL);
  if (!prop) drawArm(armR);

  // Fill torso + stripes/belt/buttons + thick-thin plum ink ring
  p.gradFill(tp, o.jacket || '#357650', mul(o.jacket || '#357650', [0.64, 0.66, 0.74]), light);
  p.clip(tp, () => {
    if (o.stripes) for (let yy = chin; yy < torsoBot; yy += 28 * u) { p.g.fillStyle = o.stripes; p.g.fillRect(tcx - T.a * 1.4, yy, T.a * 2.8, 12 * u); }
    if (o.belt) for (const s of [-1, 1]) p.band([[tcx - s * 0.75 * T.a, chin - 0.05 * HH], [tcx + s * 0.8 * T.a, torsoBot - 0.1 * HH]], o.belt, 5.5 * u, 1.8 * u);
    if (o.sash) p.band([[tcx - 1.3 * T.a, torsoBot - 0.32 * HH], [tcx + 1.3 * T.a, torsoBot - 0.32 * HH]], o.sash, 0.13 * HH, 1.8 * u);
    if (o.buttons) for (let i = 0; i < 4; i++) p.dot(tcx + 2 * u * facing, chin + 0.16 * HH + i * 0.2 * HH, 2.8 * u, o.buttons);
  });
  p.inkRing(tp, ow, thick);

  // Front arm + held story prop!
  if (prop) {
    drawArm(armR);
    const [hx, hy] = armR[2];
    if (prop === 'cauldron') {
      p.ell(hx + 24 * u, hy + 18 * u, 38 * u, 30 * u, '#2a2e38', ow * .8);
      p.ell(hx + 24 * u, hy - 4 * u, 32 * u, 12 * u, '#facc15', ow * .7);
      p.ell(hx + 24 * u, hy - 4 * u, 22 * u, 7 * u, '#fef08a', 0);
    } else if (prop === 'sword') {
      p.band([[hx, hy], [hx + 52 * u, hy - 68 * u]], '#cbd5e1', 5 * u, 1.8 * u, 'round');
      p.band([[hx - 8 * u, hy - 14 * u], [hx + 16 * u, hy + 6 * u]], '#f4c430', 5 * u, 1.6 * u, 'round');
    } else if (prop === 'rifle') {
      p.band([[hx - 8 * u, hy + 26 * u], [hx + 20 * u, crown - 24 * u]], '#7a4b2a', 5.2 * u, 1.6 * u, 'round');
      p.band([[hx + 8 * u, hy - 34 * u], [hx + 20 * u, crown - 24 * u]], '#8d949c', 3 * u, 1.3 * u, 'round');
    } else if (prop === 'torch') {
      p.band([[hx, hy + 10 * u], [hx + 14 * u, hy - 42 * u]], '#7a4b2a', 6 * u, 1.8 * u, 'round');
      p.ell(hx + 16 * u, hy - 54 * u, 14 * u, 20 * u, '#ff6b1a', ow * .7);
      p.ell(hx + 16 * u, hy - 52 * u, 7 * u, 11 * u, '#fde047', 0);
    } else if (prop === 'money_bag') {
      p.ell(hx + 16 * u, hy + 18 * u, 26 * u, 28 * u, '#d4b483', ow * .8);
      p.g.fillStyle = '#15803d'; p.g.font = `900 ${Math.round(28 * u)}px sans-serif`; p.g.textAlign = 'center'; p.g.fillText('$', hx + 16 * u, hy + 28 * u);
    } else if (prop === 'hammer') {
      p.band([[hx, hy + 12 * u], [hx + 24 * u, hy - 44 * u]], '#8a5a34', 5 * u, 1.5 * u, 'round');
      p.poly(rotPts([[hx + 8 * u, hy - 54 * u], [hx + 44 * u, hy - 54 * u], [hx + 44 * u, hy - 36 * u], [hx + 8 * u, hy - 36 * u]], .4, hx + 24 * u, hy - 44 * u), '#7d848c', 2.6 * u);
    }
    p.dot(hx, hy, 5.8 * u);
  }

  // ---- HEAD (superellipse bean + radial crescent + thick-thin plum ink ring + hat + deadpan/shock face!)
  const hp = blobPts(300, hc, H);
  p.shadedFill(hp, skin, mul(skin, [0.94, 0.85, 0.83]), light, H.a);
  p.inkRing(hp, ow, thick);
  drawToonHat(p, o, hp, H, 300, hc, light, ow);
  drawToonFace(p, 300, hc, W, expr, facing, blink, o);
  p.rot = null;
}

// ---------------- Live 2D Cartoon Actor Billboard Object (compatible with engine.js actors!) ----------------
const CONTACT_TEX = (() => {
  const c = document.createElement('canvas'); c.width = 128; c.height = 128;
  const g = c.getContext('2d');
  const gr = g.createRadialGradient(64, 64, 4, 64, 64, 60);
  gr.addColorStop(0, 'rgba(20, 22, 42, 0.52)'); gr.addColorStop(0.55, 'rgba(20, 22, 42, 0.25)'); gr.addColorStop(1, 'rgba(20, 22, 42, 0)');
  g.fillStyle = gr; g.fillRect(0, 0, 128, 128);
  const t = new THREE.CanvasTexture(c); t.colorSpace = THREE.SRGBColorSpace; return t;
})();

export function makeToonActor(specIn = {}, name = 'toon') {
  const base = TOON_OUTFITS[specIn.outfit || specIn.preset] || TOON_OUTFITS.hoodie;
  const o = { ...base, ...specIn, rig: 'toon2d' };
  const root = new THREE.Group(); root.name = name;
  const body = new THREE.Group(); root.add(body);
  const hips = new THREE.Group(); hips.position.y = 2; body.add(hips);
  const upper = new THREE.Group(); hips.add(upper);
  const neck = new THREE.Group(); neck.position.y = 2.02; upper.add(neck);
  // Dummy limbs so engine.js pose/handsOf/headOf never error
  const mkDummy = (x, y) => { const g = new THREE.Group(); g.position.set(x, y, 0); const h = new THREE.Group(); h.position.set(0, -1.8, 0); g.add(h); g.userData.hand = h; g.userData.inner = h; g.userData.shoe = h; return g; };
  const armL = mkDummy(1, 1.8), armR = mkDummy(-1, 1.8), legL = mkDummy(.4, 0), legR = mkDummy(-.4, 0);
  upper.add(armL, armR); hips.add(legL, legR);

  // 420x700 high-res Canvas2D billboard (scaled to match ~4.15m tall engine characters!)
  const CW = 420, CH = 700;
  const cv = document.createElement('canvas'); cv.width = CW; cv.height = CH;
  const g2d = cv.getContext('2d', { willReadFrequently: true });
  const tex = new THREE.CanvasTexture(cv); tex.colorSpace = THREE.SRGBColorSpace; tex.anisotropy = 4;
  const mat = new THREE.MeshLambertMaterial({ map: tex, alphaTest: 0.45, side: THREE.DoubleSide, emissive: '#ffffff', emissiveMap: tex, emissiveIntensity: 0.45 });
  const geo = new THREE.PlaneGeometry(3.25, 5.42);
  geo.translate(0, 2.58, 0);
  const card = new THREE.Mesh(geo, mat);
  card.castShadow = true; card.receiveShadow = true; card.renderOrder = 2; card.layers.set(NOINK);
  body.add(card);

  // Soft multiply ground contact shadow right under feet
  const blob = new THREE.Mesh(new THREE.PlaneGeometry(2.3, 1.4), new THREE.MeshBasicMaterial({ map: CONTACT_TEX, transparent: true, depthWrite: false, polygonOffset: true, polygonOffsetFactor: -2 }));
  blob.rotation.x = -Math.PI / 2; blob.position.y = 0.04; blob.renderOrder = 1; blob.layers.set(NOINK);
  root.add(blob);

  const seed = Math.abs(name.split('').reduce((a, ch) => (a * 31 + ch.charCodeAt(0)) | 0, 7)) % 97 + 1;
  let lastKey = '';
  const redraw = (opts) => {
    const key = `${opts.expr}|${opts.mode}|${Math.round((opts.phase || 0) * 16)}|${opts.blink ? 1 : 0}|${Math.round((opts.tilt || 0) * 2)}|${opts.prop || ''}`;
    if (key === lastKey) return;
    lastKey = key;
    g2d.setTransform(1, 0, 0, 1, 0, 0);
    g2d.clearRect(0, 0, CW, CH);
    g2d.setTransform(CW / 600, 0, 0, CH / 1000, 0, 0);
    drawToonBody(new Pen(g2d), o, { ...opts, seed });
    tex.needsUpdate = true;
  };
  redraw({ expr: o.expr || 'smile', mode: 'stand', phase: 0, blink: false });

  return {
    name, spec: o, isToon2D: true, extras: [], root, body, hips, upper, neck,
    head: card, face: card, skinMat: mat, card, blob, redraw,
    armL, armR, legL, legR, held: {},
    updateToon(t, camPos, state) {
      // Yaw-only billboard facing the camera so the 2D cartoon character always reads crisply in 3D space!
      const dx = camPos.x - root.position.x, dz = camPos.z - root.position.z;
      card.rotation.y = Math.atan2(dx, dz) - root.rotation.y;
      const blink = ((t + seed * 0.37) % 3.1) > 2.97;
      redraw({
        expr: state.expr || o.expr || 'smile',
        mode: state.mode || 'stand',
        phase: state.phase || 0,
        tilt: state.tilt || 0,
        prop: state.prop !== undefined ? state.prop : o.prop,
        blink,
      });
    },
  };
}

// ---------------- In-World 3D Cartoon Action FX Sprites (Explosions, Splashes, Fire, Smoke, Bursts, Creaks, Stars!) ----------------
export function makeWorldFx(kind, opts = {}) {
  const CW = 384, CH = 384;
  const cv = document.createElement('canvas'); cv.width = CW; cv.height = CH;
  const g = cv.getContext('2d', { willReadFrequently: true });
  const tex = new THREE.CanvasTexture(cv); tex.colorSpace = THREE.SRGBColorSpace;
  const flat = kind === 'ring';
  const mat = new THREE.MeshBasicMaterial({ map: tex, transparent: true, depthWrite: false, side: THREE.DoubleSide });
  const sc = opts.scale || (kind === 'explosion' ? 7.5 : kind === 'splash' ? 6.2 : kind === 'fire' ? 4.4 : 3.2);
  const mesh = new THREE.Mesh(new THREE.PlaneGeometry(sc, sc), mat);
  if (flat) mesh.rotation.x = -Math.PI / 2;
  mesh.layers.set(NOINK); mesh.renderOrder = 4; mesh.visible = false;

  let lastQ = -1;
  const drawFrame = (u) => {
    const q = Math.round(u * 24);
    if (q === lastQ) return;
    lastQ = q;
    g.setTransform(1, 0, 0, 1, 0, 0);
    g.clearRect(0, 0, CW, CH);
    g.setTransform(CW / 500, 0, 0, CH / 500, 0, 0);
    const p = new Pen(g);
    const fade = u > 0.78 ? Math.max(0, 1 - (u - 0.78) / 0.22) : 1;
    g.globalAlpha = fade;

    if (kind === 'explosion') {
      // Giant multi-lobe inked comic explosion + glowing orange fire core + dark smoke plumes + flying wood splinters!
      const grow = Math.min(1, u * 2.8);
      const R = 50 + 165 * (1 - (1 - grow) ** 3);
      for (let i = 0; i < 9; i++) {
        const a = (i / 9) * Math.PI * 2 + 0.3, d = R * (0.48 + 0.22 * (i % 2));
        const cx = 250 + Math.cos(a) * d, cy = 260 + Math.sin(a) * d - u * 45;
        const radC = (42 + (i % 3) * 16) * (0.7 + 0.5 * grow);
        p.ell(cx, cy, radC, radC * .9, u < 0.45 ? '#fde047' : (i % 2 ? '#475569' : '#64748b'), 10);
      }
      if (u < 0.75) {
        p.ell(250, 260 - u * 20, R * 0.58, R * 0.52, '#f97316', 10);
        p.ell(250, 265 - u * 20, R * 0.36, R * 0.32, '#fef08a', 0);
      }
      // Flying splinters
      for (let i = 0; i < 8; i++) {
        const a = i * 0.78 + 0.2, d = 60 + u * 210;
        const sx = 250 + Math.cos(a) * d, sy = 250 + Math.sin(a) * d + u * u * 110;
        p.poly(rotPts([[sx - 14, sy - 4], [sx + 14, sy - 4], [sx + 14, sy + 4], [sx - 14, sy + 4]], u * 8 + i, sx, sy), '#a86b38', 5);
      }
    } else if (kind === 'splash') {
      const rise = Math.sin(Math.min(1, u * 1.25) * Math.PI);
      if (rise > 0.02) {
        const pts = [];
        for (let i = 0; i < 15; i++) {
          const h = (i % 2 ? 190 : 95) * rise * (0.7 + 0.3 * Math.sin(i * 1.7));
          pts.push([65 + (370 * i) / 14, 430 - h]);
        }
        p.poly([...pts, [435, 450], [65, 450]], '#bfe8ff', 9);
        p.ell(250, 440, 210, 32, '#6cc0f0', 8);
      }
      for (let i = 0; i < 8; i++) {
        const a = rad(200 + i * 20), d = 75 + 240 * u, y = 400 + d * Math.sin(a) + 320 * u * u;
        if (y < 470) p.ell(250 + d * Math.cos(a), y, 16 * (1 - u) + 5, 22 * (1 - u) + 6, '#e0f6ff', 5);
      }
    } else if (kind === 'fire') {
      const flk = Math.sin(u * 26) * 14;
      p.poly([[140, 440], [120, 280], [185, 190 + flk], [205, 250], [250, 95 - flk], [295, 240], [330, 175 + flk], [375, 290], [355, 440]], '#ef4444', 10);
      p.poly([[180, 435], [170, 315], [220, 235 - flk * .6], [250, 170 + flk * .5], [285, 245], [325, 315], [315, 435]], '#f97316', 7);
      p.poly([[212, 430], [218, 330], [250, 255 + flk * .4], [282, 330], [288, 430]], '#fef08a', 0);
    } else if (kind === 'smoke') {
      for (let i = 0; i < 6; i++) {
        const yy = 410 - u * 270 - i * 32, xx = 250 + Math.sin(u * 6 + i * 1.4) * (25 + i * 12);
        p.ell(xx, yy, 36 + i * 9, 30 + i * 7, i % 2 ? '#94a3b8' : '#cbd5e1', 7);
      }
    } else if (kind === 'burst') {
      const e = 1 - (1 - u) ** 3;
      for (let i = 0; i < 10; i++) {
        const a = rad(i * 36 + 7 * (i % 2)), ra = 40 + 195 * e * (0.75 + 0.25 * (i % 2));
        p.poly([[250 + 22 * Math.cos(a + .18), 250 + 22 * Math.sin(a + .18)], [250 + ra * Math.cos(a), 250 + ra * Math.sin(a)], [250 + 22 * Math.cos(a - .18), 250 + 22 * Math.sin(a - .18)]], opts.color || '#fef08a', 7);
      }
      if (u < 0.55) p.ell(250, 250, 52 * (1.2 - u), 52 * (1.2 - u), WHITE, 8);
    } else if (kind === 'creak') {
      const j = 8 * Math.sin(u * 38);
      for (const a of [-30, 0, 30]) {
        const b = rad(a - 90);
        p.stroke([[250 + 80 * Math.cos(b) + j, 360 + 80 * Math.sin(b)], [250 + 135 * Math.cos(b) + 14 + j, 360 + 135 * Math.sin(b)], [250 + 190 * Math.cos(b) + j, 360 + 190 * Math.sin(b)]], 14, INK);
      }
    } else if (kind === 'stars') {
      for (let i = 0; i < 4; i++) {
        const a = u * Math.PI * 2 + (i * Math.PI) / 2, x = 250 + 165 * Math.cos(a), y = 250 + 46 * Math.sin(a), pts = [];
        for (let k = 0; k < 10; k++) { const r = k % 2 ? 18 : 42, b = rad(k * 36 - 90); pts.push([x + r * Math.cos(b), y + r * Math.sin(b)]); }
        p.poly(pts, '#ffd84a', 7);
      }
    } else if (kind === 'notes') {
      const yy = 340 - u * 170;
      p.ell(190, yy, 36, 26, '#1f2a44', 7, 0, 360, -20);
      p.stroke([[222, yy - 6], [222, yy - 125]], 12);
      p.poly([[222, yy - 125], [295, yy - 145], [295, yy - 115], [222, yy - 95]], '#facc15', 7);
      p.ell(266, yy - 24, 34, 24, '#1f2a44', 7, 0, 360, -20);
      p.stroke([[295, yy - 30], [295, yy - 145]], 12);
    } else if (kind === 'ring') {
      for (let k = 0; k < 3; k++) {
        const v = u - k * 0.22; if (v <= 0 || v >= 1) continue;
        g.beginPath(); g.ellipse(250, 250, 45 + 190 * v, 45 + 190 * v, 0, 0, Math.PI * 2);
        g.strokeStyle = k === 0 ? '#f6fcff' : '#bae6fd'; g.lineWidth = 10 * (1 - v) + 3; g.stroke();
      }
    }
    g.globalAlpha = 1;
    tex.needsUpdate = true;
  };

  return {
    mesh, flat,
    update(u, camPos) {
      if (u < 0 || u > 1) { mesh.visible = false; return; }
      mesh.visible = true;
      drawFrame(u);
      if (!flat) mesh.lookAt(camPos);
    },
  };
}
