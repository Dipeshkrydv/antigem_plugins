// 2D overlay layer drawn on top of the 3D frame: captions, pop-in signs, stamps, icons, speech bubbles,
// title cards, sparkles, comic bursts, transitions, cached vignette, and extraordinary motion-graphic designs.
import { clamp, lerp, E, rng } from './util.js';

export const FONT = "'BS Bold', 'Inter Display', 'Inter', 'Poppins', 'Noto Sans Devanagari', sans-serif";
export const FONT_BLACK = "'BS Black', 'BS Bold', 'Inter Display', 'Noto Sans Devanagari', sans-serif";

const cardScale = (W, H) => (W > H ? Math.min(1, H / 880) : Math.min(1, W / 720));

function fitFontSize(ctx, text, baseSize, maxW, font = FONT_BLACK, weight = 900) {
  let sz = baseSize;
  ctx.font = `${weight} ${sz}px ${font}`;
  const tw = ctx.measureText(text).width;
  if (tw > maxW && tw > 0) sz = Math.max(14, Math.floor(sz * (maxW / tw)));
  ctx.font = `${weight} ${sz}px ${font}`;
  return sz;
}

// ---------- captions: "found a *cheat code.*" -> segments; whole line in *...* = highlighted line
export function parseCaption(text) {
  const segs = []; const re = /\*([^*]+)\*/g; let last = 0, m;
  while ((m = re.exec(text))) { if (m.index > last) segs.push({ t: text.slice(last, m.index), hl: false }); segs.push({ t: m[1], hl: true }); last = re.lastIndex; }
  if (last < text.length) segs.push({ t: text.slice(last), hl: false });
  return segs.filter(s => s.t.length);
}
export const plain = (text) => text.replace(/\*/g, '');
export function drawCaption(ctx, W, H, segs, age, st = {}) {
  if (age < 0) return;
  const isLand = W > H;
  const size = st.size || (isLand ? 54 : 58);
  const y = H * (st.y ?? (isLand ? .84 : .725));
  const anim = st.anim || 'pop', design = st.design || 'classic';
  let s = 1, dy = 0, alpha = 1, tilt = 0;
  if (anim === 'pop' && age < .09) s = lerp(.8, 1, E.back(age / .09));
  if (anim === 'bounce' && age < .16) s = lerp(.58, 1, E.elastic(age / .16));
  if (anim === 'rise' && age < .12) { dy = 20 * (1 - E.out(age / .12)); alpha = E.out(age / .12); }
  const parts = segs.map(p => ({ ...p, t: st.uppercase ? p.t.toUpperCase() : p.t }));
  const anyHl = parts.some(p => p.hl);
  if ((design === 'kinetic' || design === 'pop3d') && anyHl) {
    s *= age < .14 ? lerp(.72, 1.06, E.elastic(age / .14)) : 1.04;
    tilt = ((Math.abs(parts[0]?.t?.charCodeAt(0) || 1) % 2) ? 1 : -1) * .035 * Math.exp(-age * 6);
  }
  ctx.save(); ctx.globalAlpha = alpha; ctx.translate(W / 2, y + dy); ctx.rotate(tilt); ctx.scale(s, s);
  ctx.font = `800 ${size}px ${st.font || FONT}`; ctx.textBaseline = 'middle'; ctx.lineJoin = 'round';
  const maxW = W * .86; let total = parts.reduce((a, p) => a + ctx.measureText(p.t).width, 0);
  if (total > maxW && total > 0) { const k = maxW / total; ctx.scale(k, k); }
  if (design === 'pill' || design === 'box') {
    const padX = 28, padY = 14, bw = total + padX * 2, bh = size * 1.15 + padY * 2;
    ctx.shadowColor = 'rgba(0,0,0,.45)'; ctx.shadowBlur = 14; ctx.shadowOffsetY = 5;
    ctx.beginPath(); ctx.roundRect(-bw / 2, -bh / 2, bw, bh, design === 'pill' ? bh / 2 : 16);
    ctx.fillStyle = anyHl ? (st.pillHlBg || 'rgba(18, 12, 46, 0.90)') : (st.pillBg || 'rgba(12, 14, 22, 0.84)');
    ctx.fill(); ctx.shadowColor = 'transparent';
    ctx.lineWidth = 4; ctx.strokeStyle = anyHl ? (st.highlight || '#ffdc1f') : 'rgba(255,255,255,0.28)'; ctx.stroke();
  }
  let x = -total / 2;
  for (const p of parts) {
    const w = ctx.measureText(p.t).width; ctx.textAlign = 'left';
    if ((design === 'kinetic' || design === 'pop3d') && p.hl) {
      const uprog = E.out(clamp(age / .16));
      ctx.fillStyle = st.highlight || '#ffdc1f';
      ctx.beginPath(); ctx.roundRect(x - 6, size * .44, (w + 12) * uprog, 9, 4); ctx.fill();
    }
    if (design === 'pop3d' || design === 'kinetic') {
      ctx.fillStyle = '#090910';
      ctx.fillText(p.t, x + 3, 6);
    }
    if ((design === 'glow' || design === 'kinetic' || design === 'pop3d') && p.hl) {
      ctx.shadowColor = st.highlight || '#ffdc1f'; ctx.shadowBlur = 22; ctx.shadowOffsetY = 0;
    } else {
      ctx.shadowColor = 'rgba(0,0,0,.55)'; ctx.shadowBlur = 8; ctx.shadowOffsetY = 3;
    }
    ctx.lineWidth = st.stroke ?? 9; ctx.strokeStyle = st.strokeColor || '#000'; ctx.strokeText(p.t, x, 0);
    ctx.shadowColor = 'transparent'; ctx.fillStyle = p.hl ? (st.highlight || '#ffdc1f') : (st.color || '#ffffff'); ctx.fillText(p.t, x, 0);
    x += w;
  }
  ctx.restore();
}

// ---------- vector icons (no emoji font needed). name or any emoji character.
export const ICONS = ['exclaim', 'question', 'interrobang', 'zzz', 'anger', 'heart', 'sweat', 'dots', 'note', 'dollar', 'star', 'skull', 'check', 'cross', 'fire', 'bulb', 'clap', 'sleep', 'yawn', 'sneeze', 'laugh', 'face', 'phone', 'clock', 'stop', 'mind', 'bolt'];
export function drawIcon(ctx, name, x, y, size, t = 0) {
  ctx.save(); ctx.translate(x, y); const s = size / 100; ctx.scale(s, s); ctx.lineJoin = 'round'; ctx.lineCap = 'round';
  const outline = (fill, w = 10) => { ctx.lineWidth = w; ctx.strokeStyle = '#111'; ctx.stroke(); ctx.fillStyle = fill; ctx.fill(); };
  const txt = (str, color, sz = 100, font = FONT_BLACK) => { ctx.font = `900 ${sz}px ${font}`; ctx.textAlign = 'center'; ctx.textBaseline = 'middle'; ctx.lineWidth = 12; ctx.strokeStyle = '#111'; ctx.strokeText(str, 0, 0); ctx.fillStyle = color; ctx.fillText(str, 0, 0); };
  switch (name) {
    case 'exclaim': txt('!', '#ff3b30', 120); break;
    case 'question': txt('?', '#ffdc1f', 120); break;
    case 'interrobang': txt('!?', '#ff3b30', 100); break;
    case 'zzz': ctx.rotate(-.15); [['Z', 0, 20, 70], ['z', 40, -30, 55], ['z', 72, -70, 42]].forEach(([c, dx, dy, sz], i) => { ctx.save(); ctx.translate(dx - 30, dy + 10 + Math.sin(t * 3 + i) * 6); txt(c, '#ffffff', sz); ctx.restore(); }); break;
    case 'anger': ctx.strokeStyle = '#e8202a'; ctx.lineWidth = 14; for (let i = 0; i < 4; i++) { ctx.save(); ctx.rotate(i * Math.PI / 2); ctx.beginPath(); ctx.moveTo(10, -40); ctx.quadraticCurveTo(12, -12, 40, -10); ctx.stroke(); ctx.restore(); } break;
    case 'heart': ctx.beginPath(); ctx.moveTo(0, 40); ctx.bezierCurveTo(-70, -5, -40, -60, 0, -22); ctx.bezierCurveTo(40, -60, 70, -5, 0, 40); outline('#ff3b6b'); break;
    case 'sweat': ctx.beginPath(); ctx.moveTo(0, -45); ctx.quadraticCurveTo(38, 20, 0, 40); ctx.quadraticCurveTo(-38, 20, 0, -45); outline('#6cc4ff', 8); break;
    case 'dots': for (let i = 0; i < 3; i++) { ctx.beginPath(); ctx.arc(-34 + i * 34, 0, 11 + 3 * Math.max(0, Math.sin(t * 6 - i)), 0, 7); outline('#ffffff', 7); } break;
    case 'note': ctx.beginPath(); ctx.ellipse(-12, 26, 20, 15, -.4, 0, 7); outline('#ffffff', 8); ctx.beginPath(); ctx.rect(2, -44, 10, 70); outline('#ffffff', 6); break;
    case 'dollar': ctx.beginPath(); ctx.arc(0, 0, 44, 0, 7); outline('#4cd964'); txt('$', '#ffffff', 70); break;
    case 'star': ctx.beginPath(); for (let i = 0; i < 10; i++) { const r = i % 2 ? 20 : 46, a = -Math.PI / 2 + i * Math.PI / 5; ctx.lineTo(Math.cos(a) * r, Math.sin(a) * r); } ctx.closePath(); outline('#ffdc1f'); break;
    case 'skull': ctx.beginPath(); ctx.arc(0, -8, 38, Math.PI * .85, Math.PI * 2.15); ctx.lineTo(18, 38); ctx.lineTo(-18, 38); ctx.closePath(); outline('#f4f4f4'); ctx.fillStyle = '#111'; for (const s of [-1, 1]) { ctx.beginPath(); ctx.arc(s * 15, -5, 10, 0, 7); ctx.fill(); } break;
    case 'check': ctx.beginPath(); ctx.arc(0, 0, 44, 0, 7); outline('#34c759'); ctx.strokeStyle = '#fff'; ctx.lineWidth = 14; ctx.beginPath(); ctx.moveTo(-20, 0); ctx.lineTo(-5, 16); ctx.lineTo(22, -14); ctx.stroke(); break;
    case 'cross': case 'stop': ctx.beginPath(); ctx.arc(0, 0, 44, 0, 7); outline('#ff3b30'); ctx.strokeStyle = '#fff'; ctx.lineWidth = 14; ctx.beginPath(); if (name === 'cross') { ctx.moveTo(-18, -18); ctx.lineTo(18, 18); ctx.moveTo(18, -18); ctx.lineTo(-18, 18); } else { ctx.moveTo(-24, 0); ctx.lineTo(24, 0); } ctx.stroke(); break;
    case 'fire': ctx.beginPath(); ctx.moveTo(0, 44); ctx.bezierCurveTo(-46, 40, -40, -10, -10, -46); ctx.bezierCurveTo(-8, -18, 10, -20, 14, -36); ctx.bezierCurveTo(44, -6, 44, 40, 0, 44); outline('#ff7a1a'); ctx.beginPath(); ctx.moveTo(0, 40); ctx.bezierCurveTo(-20, 36, -18, 10, 0, -6); ctx.bezierCurveTo(18, 12, 20, 36, 0, 40); ctx.fillStyle = '#ffdc1f'; ctx.fill(); break;
    case 'bulb': ctx.beginPath(); ctx.arc(0, -10, 34, Math.PI * .8, Math.PI * 2.2); ctx.lineTo(14, 26); ctx.lineTo(-14, 26); ctx.closePath(); outline('#ffe14d'); ctx.beginPath(); ctx.rect(-14, 28, 28, 14); outline('#999', 6); break;
    case 'bolt': ctx.beginPath(); ctx.moveTo(10, -46); ctx.lineTo(-24, 6); ctx.lineTo(-2, 6); ctx.lineTo(-12, 46); ctx.lineTo(26, -6); ctx.lineTo(4, -6); ctx.closePath(); outline('#ffdc1f', 8); break;
    case 'mind': {
      ctx.beginPath();
      ctx.arc(-16, -6, 24, Math.PI * .55, Math.PI * 1.85);
      ctx.arc(16, -6, 24, Math.PI * 1.15, Math.PI * 2.45);
      ctx.quadraticCurveTo(32, 34, 6, 30); ctx.lineTo(-6, 30); ctx.quadraticCurveTo(-32, 34, -16, 18);
      ctx.closePath(); outline('#ff78c8', 8);
      ctx.strokeStyle = '#6b124d'; ctx.lineWidth = 5;
      ctx.beginPath(); ctx.moveTo(0, -24); ctx.lineTo(0, 26);
      ctx.moveTo(-18, -6); ctx.quadraticCurveTo(-8, -14, -2, -4);
      ctx.moveTo(18, -4); ctx.quadraticCurveTo(8, 4, 2, 10); ctx.stroke();
      break;
    }
    case 'clap': for (const sx of [-1, 1]) { ctx.save(); ctx.translate(sx * 16, 6); ctx.rotate(sx * .35); ctx.beginPath(); ctx.roundRect(-17, -42, 34, 84, 16); outline('#ffe2b8', 7); ctx.restore(); } break;
    case 'clock': ctx.beginPath(); ctx.arc(0, 0, 44, 0, 7); outline('#ffffff'); ctx.strokeStyle = '#111'; ctx.lineWidth = 8; ctx.beginPath(); ctx.moveTo(0, 0); ctx.lineTo(0, -28); ctx.moveTo(0, 0); ctx.lineTo(20, 8); ctx.stroke(); break;
    case 'phone': ctx.beginPath(); ctx.roundRect(-24, -44, 48, 88, 10); outline('#333'); ctx.fillStyle = '#4a8cff'; ctx.fillRect(-17, -34, 34, 62); break;
    case 'sleep': drawIcon(ctx, 'zzz', 0, 0, 100, t); break;
    case 'yawn': case 'face': case 'sneeze': case 'laugh': { ctx.beginPath(); ctx.arc(0, 0, 44, 0, 7); outline('#f5cd30', 8); ctx.strokeStyle = '#111'; ctx.lineWidth = 7; for (const s of [-1, 1]) { ctx.beginPath(); if (name === 'laugh') ctx.arc(s * 16, -8, 8, Math.PI * 1.1, Math.PI * 1.9); else ctx.arc(s * 16, -12, 9, Math.PI * .15, Math.PI * .85); ctx.stroke(); } ctx.fillStyle = '#111'; ctx.beginPath(); if (name === 'yawn') ctx.ellipse(0, 18, 12, 17, 0, 0, 7); else if (name === 'laugh') { ctx.moveTo(-20, 8); ctx.quadraticCurveTo(0, 40, 20, 8); ctx.closePath(); } else if (name === 'sneeze') ctx.ellipse(0, 16, 9, 7, 0, 0, 7); else { ctx.lineWidth = 6; ctx.arc(0, 4, 18, .2 * Math.PI, .8 * Math.PI); ctx.stroke(); break; } ctx.fill(); if (name === 'sneeze') { ctx.fillStyle = '#7cc6ff'; for (const [x, y] of [[30, 14], [38, 24], [26, 30]]) { ctx.beginPath(); ctx.arc(x, y, 5, 0, 7); ctx.fill(); } } break; }
    default: ctx.font = `100px 'Noto Color Emoji', 'Apple Color Emoji', 'Segoe UI Emoji', sans-serif`; ctx.textAlign = 'center'; ctx.textBaseline = 'middle'; ctx.fillText(name, 0, 6);
  }
  ctx.restore();
}

// ---------- pop-in sign card (top of frame)
export function drawSign(ctx, W, H, t, t0, o = {}) {
  const age = t - t0; if (age < 0) return;
  const kScale = cardScale(W, H);
  const s = (age < .35 ? E.back(clamp(age / .28)) : 1) * kScale;
  const rot = -.07 + .16 * Math.exp(-age * 7) * Math.cos(age * 26);
  const lines = Array.isArray(o.text) ? o.text : String(o.text || 'NO\nYAWNING').split('\n');
  const red = o.color || '#e1262c';
  const defY = W > H ? H * .17 : 230;
  const baseY = o.y != null ? (o.y > 0 && o.y <= 1 ? H * o.y : o.y) : defY;
  ctx.save(); ctx.translate(W / 2 + (o.dx ?? (W > H ? 0 : 32)), baseY + 5 * Math.sin(t * 2.2)); ctx.rotate(o.tilt ?? rot); ctx.scale(s, s);
  ctx.shadowColor = 'rgba(0,0,0,.35)'; ctx.shadowBlur = 20; ctx.shadowOffsetY = 10;
  ctx.beginPath(); ctx.roundRect(-250, -100, 500, 200, 26); ctx.fillStyle = o.bg || '#fbf6ea'; ctx.fill(); ctx.shadowColor = 'transparent';
  ctx.lineWidth = 14; ctx.strokeStyle = red; ctx.stroke();
  const hasIcon = o.icon !== false && o.icon !== 'none';
  if (hasIcon) {
    ctx.beginPath(); ctx.roundRect(-225, -75, 150, 150, 22); ctx.fillStyle = o.iconBg || '#f3c48a'; ctx.fill();
    drawIcon(ctx, o.icon || 'yawn', -150, 0, 92, t);
    if (o.slash !== false) { ctx.strokeStyle = red; ctx.lineWidth = 14; ctx.lineCap = 'round'; ctx.beginPath(); ctx.moveTo(-215, 65); ctx.lineTo(-85, -65); ctx.stroke(); }
  }
  ctx.fillStyle = red; ctx.textAlign = 'center'; ctx.textBaseline = 'middle';
  const cx = hasIcon ? 85 : 0, maxW = hasIcon ? 300 : 440;
  const n = lines.length; let sz = n === 1 ? 74 : n === 2 ? 60 : 44;
  ctx.font = `900 ${sz}px ${FONT_BLACK}`; const wmax = Math.max(...lines.map(l => ctx.measureText(l).width)); if (wmax > maxW && wmax > 0) { sz *= maxW / wmax; ctx.font = `900 ${sz}px ${FONT_BLACK}`; }
  lines.forEach((l, i) => ctx.fillText(l, cx, (i - (n - 1) / 2) * sz * 1.08 + 4));
  ctx.restore();
}
// ---------- rubber stamp (distressed onto isolated offscreen canvas so destination-out never punches holes in 3D scene)
const _stampCache = new Map();
function getStampCanvas(probeCtx, text, col) {
  const key = `${text}\0${col}`;
  const hit = _stampCache.get(key);
  if (hit) return hit;
  probeCtx.save();
  probeCtx.font = `900 74px ${FONT_BLACK}`;
  const rawTw = probeCtx.measureText(text).width;
  probeCtx.restore();
  const sc = rawTw > 520 ? 520 / rawTw : 1;
  const tw = Math.max(rawTw, 300);
  const pad = 16;
  const dpr = 2;
  const c = document.createElement('canvas');
  c.width = Math.max(2, Math.ceil((tw + 60 + pad * 2) * sc * dpr));
  c.height = Math.max(2, Math.ceil((124 + pad * 2) * sc * dpr));
  const g = c.getContext('2d');
  g.save();
  g.translate(c.width / 2, c.height / 2);
  g.scale(sc * dpr, sc * dpr);
  g.strokeStyle = col; g.lineWidth = 10;
  g.beginPath(); g.roundRect(-tw / 2 - 30, -62, tw + 60, 124, 14); g.stroke();
  g.lineWidth = 4;
  g.beginPath(); g.roundRect(-tw / 2 - 16, -48, tw + 32, 96, 8); g.stroke();
  g.font = `900 74px ${FONT_BLACK}`;
  g.fillStyle = col; g.textAlign = 'center'; g.textBaseline = 'middle';
  g.fillText(text, 0, 4);
  g.globalCompositeOperation = 'destination-out';
  g.fillStyle = '#000';
  const r = rng(3);
  for (let i = 0; i < 70; i++) {
    g.beginPath();
    g.arc(-tw / 2 - 30 + r() * (tw + 60), -62 + r() * 124, 1 + r() * 3, 0, 7);
    g.fill();
  }
  g.restore();
  if (_stampCache.size >= 64) _stampCache.delete(_stampCache.keys().next().value);
  const entry = { canvas: c, drawW: c.width / dpr, drawH: c.height / dpr };
  _stampCache.set(key, entry);
  return entry;
}
export function drawStamp(ctx, W, H, t, t0, o = {}) {
  const age = t - t0; if (age < 0 || (o.dur != null && age > o.dur)) return; const k = clamp(age / .1);
  const s = lerp(2.6, 1, E.in(k)) * cardScale(W, H), al = lerp(0, .95, clamp(k * 2));
  const text = String(o.text || 'DENIED!'); const col = o.color || '#e0242b';
  const stamp = getStampCanvas(ctx, text, col);
  ctx.save();
  ctx.globalAlpha = al;
  ctx.translate(W * (o.x ?? .5), H * (o.y ?? .43));
  ctx.rotate(o.rot ?? -.18);
  ctx.scale(s, s);
  ctx.drawImage(stamp.canvas, -stamp.drawW / 2, -stamp.drawH / 2, stamp.drawW, stamp.drawH);
  ctx.restore();
}
// ---------- sparkles & comic burst (anchored to a screen point)
function star4(ctx, x, y, r, rot, fill) { ctx.save(); ctx.translate(x, y); ctx.rotate(rot); ctx.beginPath(); for (let i = 0; i < 4; i++) { const a = i * Math.PI / 2; ctx.lineTo(Math.cos(a) * r, Math.sin(a) * r); ctx.quadraticCurveTo(0, 0, Math.cos(a + Math.PI / 2) * r, Math.sin(a + Math.PI / 2) * r); } ctx.closePath(); ctx.fillStyle = fill; ctx.shadowColor = '#fff6b0'; ctx.shadowBlur = 18; ctx.fill(); ctx.restore(); }
export function drawSparkles(ctx, t, t0, p, scale = 1) { const age = t - t0; if (age < 0 || age > .6) return; const pts = [[-70, -40, 26], [80, -70, 20], [60, 50, 16], [-55, 70, 14], [0, -110, 18]]; pts.forEach(([dx, dy, r], i) => { const a = clamp((age - i * .04) / .45); if (a <= 0 || a >= 1) return; const s = Math.sin(a * Math.PI); star4(ctx, p.x + dx * scale * (1 + a * .3), p.y + dy * scale * (1 + a * .3), r * s * 1.4 * scale, a * 1.5, i % 2 ? '#fff' : '#fff2a0'); }); }
export function drawGlint(ctx, t, t0, p) { const age = t - t0; if (age < 0 || age > .35) return; const s = Math.sin(age / .35 * Math.PI); star4(ctx, p.x, p.y, 34 * s, age * 4, '#ffffff'); }
export function drawBurst(ctx, t, t0, p, scale = 1) { const age = t - t0; if (age < 0 || age > .2) return; const a = age / .2; ctx.save(); ctx.translate(p.x, p.y); ctx.scale(scale, scale); ctx.lineCap = 'round'; for (let i = 0; i < 9; i++) { const ang = i / 9 * Math.PI * 2 + .3; const r0 = 40 + a * 50, r1 = r0 + 34 * (1 - a); ctx.strokeStyle = '#000'; ctx.lineWidth = 10; ctx.beginPath(); ctx.moveTo(Math.cos(ang) * r0, Math.sin(ang) * r0); ctx.lineTo(Math.cos(ang) * r1, Math.sin(ang) * r1); ctx.stroke(); ctx.strokeStyle = i % 2 ? '#fff' : '#ffe14d'; ctx.lineWidth = 5; ctx.stroke(); } ctx.restore(); }
export function drawFloatIcon(ctx, t, t0, dur, p, name, size = 90) { const age = t - t0; if (age < 0 || age > dur) return; const s = E.back(clamp(age / .2)) * (1 - clamp((age - dur + .15) / .15)); ctx.save(); ctx.globalAlpha = clamp(1 - (age - dur + .15) / .15); drawIcon(ctx, name, p.x + 40, p.y - 40 - age * 14 + 4 * Math.sin(age * 6), size * s, t); ctx.restore(); }
export function drawBubble(ctx, W, H, t, t0, dur, p, text, o = {}) {
  const age = t - t0; if (age < 0 || age > dur) return; const s = Math.max(0, age < .18 ? E.back(age / .18) : 1 - clamp((age - dur + .12) / .12));
  ctx.save(); const sz = o.size || 40; ctx.font = `800 ${sz}px ${FONT}`; const lines = String(text).split('\n'); const tw = Math.max(...lines.map(l => ctx.measureText(l).width)); const bw = Math.min(W * .8, tw + 60), bh = lines.length * sz * 1.15 + 40;
  let bx = clamp(p.x - bw / 2, 20, W - bw - 20), by = clamp(p.y - bh - 70, 40, H - bh - 48);
  ctx.translate(bx + bw / 2, by + bh); ctx.scale(s, s); ctx.translate(-bw / 2, -bh);
  ctx.fillStyle = o.bg || '#ffffff'; ctx.strokeStyle = '#111'; ctx.lineWidth = 7; ctx.beginPath(); ctx.roundRect(0, 0, bw, bh, 28); ctx.fill(); ctx.stroke();
  const tx = clamp(p.x - bx, 30, bw - 30); ctx.beginPath(); ctx.moveTo(tx - 18, bh - 4); ctx.lineTo(tx + (p.x - (bx + tx)) * .4, bh + 40); ctx.lineTo(tx + 18, bh - 4); ctx.closePath(); ctx.fill(); ctx.stroke(); ctx.fillRect(tx - 15, bh - 10, 30, 10);
  ctx.fillStyle = o.color || '#111'; ctx.textAlign = 'center'; ctx.textBaseline = 'middle'; lines.forEach((l, i) => ctx.fillText(l, bw / 2, 20 + sz * 1.15 * (i + .5), bw - 44));
  ctx.restore();
}
export function drawTitle(ctx, W, H, t, t0, dur, o = {}) {
  const age = t - t0; if (age < 0 || age > dur) return; const lines = String(o.text || '').split('\n');
  const fin = clamp(age / .12), fout = 1 - clamp((age - dur + .12) / .12);
  if ((o.style || 'card') === 'card') {
    ctx.save(); ctx.globalAlpha = Math.min(fin, fout); ctx.fillStyle = o.bg || '#000'; ctx.fillRect(0, 0, W, H);
    const sc = lerp(1.15, 1, E.out(fin)); ctx.translate(W / 2, H / 2); ctx.scale(sc, sc); ctx.textAlign = 'center'; ctx.textBaseline = 'middle';
    let sz = o.size || 78; ctx.font = `900 ${sz}px ${FONT_BLACK}`; const mw = Math.max(...lines.map(l => ctx.measureText(l).width)); if (mw > W * .86 && mw > 0) { sz *= W * .86 / mw; }
    if (lines.length * sz * 1.1 > H * .82) sz = (H * .82) / (lines.length * 1.1);
    ctx.font = `900 ${sz}px ${FONT_BLACK}`;
    ctx.fillStyle = o.color || '#ffffff'; lines.forEach((l, i) => ctx.fillText(l, 0, (i - (lines.length - 1) / 2) * sz * 1.1)); ctx.restore();
  } else {
    ctx.save(); const kScale = cardScale(W, H); const k = E.back(clamp(age / .2)) * fout * kScale;
    const defY = W > H ? H * .16 : 170;
    const baseY = o.y != null ? (o.y > 0 && o.y <= 1 ? H * o.y : o.y) : defY;
    ctx.translate(W / 2, baseY); ctx.scale(k, k); ctx.rotate(-.03);
    const sz = o.size || 58; ctx.font = `900 ${sz}px ${FONT_BLACK}`; const tw = Math.min(W * .88 / kScale, Math.max(...lines.map(l => ctx.measureText(l).width)) + 60); const bh = lines.length * sz * 1.1 + 34;
    ctx.fillStyle = o.bg || '#ffdc1f'; ctx.strokeStyle = '#111'; ctx.lineWidth = 8; ctx.beginPath(); ctx.roundRect(-tw / 2, -bh / 2, tw, bh, 16); ctx.fill(); ctx.stroke();
    ctx.fillStyle = o.color || '#111'; ctx.textAlign = 'center'; ctx.textBaseline = 'middle'; lines.forEach((l, i) => ctx.fillText(l, 0, (i - (lines.length - 1) / 2) * sz * 1.1 + 3, tw - 44)); ctx.restore();
  }
}

// =========================================================================
// EXTRAORDINARY AUDIENCE-ENGAGING MOTION GRAPHICS (Upgraded 7 + 5 Brand-New FX)
// =========================================================================

// 1. Animated "Mind / Brain-Blown" Hook Card: electric arcs, dual rotating rings, pulsing brain, glossy pill
export function drawMindHook(ctx, W, H, t, t0, dur = 1.6, o = {}) {
  o = (o && typeof o === 'object') ? o : (typeof o === 'string' ? { text: o } : {});
  const age = t - t0; if (age < 0 || age > dur) return;
  const kScale = cardScale(W, H);
  const fin = clamp(age / .18), fout = clamp((dur - age) / .18);
  const sc = (age < .22 ? E.back(age / .22) : 1 + .035 * Math.sin(age * 10)) * kScale;
  const cy = clamp(H * (o.y ?? (W > H ? .20 : .15)), 118 * kScale, H - 150 * kScale), cx = W / 2;
  ctx.save(); ctx.globalAlpha = Math.min(fin, fout); ctx.lineJoin = 'round'; ctx.lineCap = 'round';
  const rg = ctx.createRadialGradient(cx, cy, 10, cx, cy, 250 * kScale);
  rg.addColorStop(0, o.glow || 'rgba(138, 43, 226, 0.62)');
  rg.addColorStop(.55, 'rgba(92, 39, 254, 0.24)');
  rg.addColorStop(1, 'rgba(0, 0, 0, 0)');
  ctx.fillStyle = rg; ctx.beginPath(); ctx.arc(cx, cy, 250 * kScale, 0, 7); ctx.fill();
  for (let r = 0; r < 2; r++) {
    const p = ((age * 1.4 + r * .5) % 1);
    ctx.strokeStyle = `rgba(255, 120, 220, ${(1 - p) * .8})`;
    ctx.lineWidth = (4 * (1 - p) + 1) * kScale;
    ctx.beginPath(); ctx.arc(cx, cy - 26 * kScale, (48 + p * 130) * kScale, 0, 7); ctx.stroke();
  }
  ctx.translate(cx, cy); ctx.scale(sc, sc);
  ctx.save(); ctx.translate(0, -28); ctx.rotate(age * 1.6);
  ctx.strokeStyle = 'rgba(108, 240, 255, 0.55)'; ctx.lineWidth = 3; ctx.setLineDash([14, 12]);
  ctx.beginPath(); ctx.arc(0, 0, 78, 0, 7); ctx.stroke(); ctx.setLineDash([]); ctx.restore();
  for (let i = 0; i < 6; i++) {
    const a = i / 6 * Math.PI * 2 + age * 2.5;
    const rx = Math.cos(a) * 92, ry = Math.sin(a) * 68 - 28;
    ctx.strokeStyle = i % 2 ? '#ffdc1f' : '#6cf0ff'; ctx.lineWidth = 4;
    ctx.beginPath(); ctx.moveTo(rx * .7, ry * .7 - 10); ctx.lineTo(rx * .9, ry - 4); ctx.lineTo(rx * 1.08, ry + 10); ctx.stroke();
  }
  drawIcon(ctx, 'mind', 0, -28, 124, t);
  const text = String(o.text || 'WAIT WHAT?!').toUpperCase();
  const maxMainW = Math.min(620, W * .86 / kScale);
  fitFontSize(ctx, text, o.size || 54, maxMainW, FONT_BLACK, 900);
  ctx.textAlign = 'center'; ctx.textBaseline = 'middle';
  ctx.lineWidth = 10; ctx.strokeStyle = '#120826'; ctx.strokeText(text, 0, 64, maxMainW);
  ctx.fillStyle = o.color || '#ffdc1f'; ctx.fillText(text, 0, 64, maxMainW);
  if (o.sub) {
    const sub = String(o.sub).toUpperCase();
    const maxSubW = Math.min(480, W * .75 / kScale);
    fitFontSize(ctx, sub, 26, maxSubW, FONT, 800);
    const sw = Math.min(maxSubW + 38, ctx.measureText(sub).width + 38);
    ctx.beginPath(); ctx.roundRect(-sw / 2, 98, sw, 40, 20);
    ctx.fillStyle = 'rgba(20, 12, 48, 0.92)'; ctx.fill(); ctx.lineWidth = 3; ctx.strokeStyle = '#ff78c8'; ctx.stroke();
    ctx.fillStyle = '#ffffff'; ctx.fillText(sub, 0, 118, sw - 24);
  }
  ctx.restore();
}

// 2. Animated Bento Stat Count-Up Card with Glossy Reflection Sweep & Target Spark
export function drawStatCounter(ctx, W, H, t, t0, dur = 1.8, o = {}) {
  o = (o && typeof o === 'object') ? o : (typeof o === 'number' || typeof o === 'string' ? { to: Number(o) || 100 } : {});
  const age = t - t0; if (age < 0 || age > dur) return;
  const kScale = cardScale(W, H);
  const fin = E.back(clamp(age / .22)) * kScale, fout = clamp((dur - age) / .16);
  const k = E.out(clamp(age / Math.min(dur * .65, 1.0)));
  const val = Math.round(lerp(o.from ?? 0, o.to ?? 100, k));
  const numTxt = `${o.prefix || ''}${val}${o.suffix ?? '%'}`;
  const label = String(o.label || 'CAUGHT').toUpperCase();
  const bw = 430, bh = 176;
  const cx = clamp(W * (o.x ?? .5), (bw * .58) * kScale, W - (bw * .58) * kScale);
  const cy = clamp(H * (o.y ?? (W > H ? .19 : .14)), (bh * .62) * kScale, H - (bh * .62) * kScale);
  ctx.save(); ctx.globalAlpha = Math.min(clamp(age / .14), fout); ctx.lineJoin = 'round'; ctx.lineCap = 'round';
  ctx.translate(cx, cy); ctx.scale(fin, fin);
  ctx.shadowColor = 'rgba(0,0,0,.45)'; ctx.shadowBlur = 22; ctx.shadowOffsetY = 10;
  const bg = ctx.createLinearGradient(-bw / 2, -bh / 2, bw / 2, bh / 2);
  bg.addColorStop(0, o.bg0 || '#14172b'); bg.addColorStop(1, o.bg1 || '#271a54');
  ctx.beginPath(); ctx.roundRect(-bw / 2, -bh / 2, bw, bh, 26); ctx.fillStyle = bg; ctx.fill();
  ctx.shadowColor = 'transparent';
  // diagonal glossy sweep inside card
  ctx.save(); ctx.clip();
  const sx = lerp(-bw, bw, clamp(age / 1.1));
  ctx.fillStyle = 'rgba(255,255,255,0.09)';
  ctx.beginPath(); ctx.moveTo(sx - 40, -bh / 2); ctx.lineTo(sx + 20, -bh / 2); ctx.lineTo(sx - 40, bh / 2); ctx.lineTo(sx - 100, bh / 2); ctx.closePath(); ctx.fill();
  ctx.restore();
  const accent = k >= .99 ? (o.doneAccent || '#ffdc1f') : (o.accent || '#3df5b8');
  ctx.lineWidth = 4; ctx.strokeStyle = accent; ctx.beginPath(); ctx.roundRect(-bw / 2, -bh / 2, bw, bh, 26); ctx.stroke();
  const gx = -128, gy = 0, gr = 50;
  ctx.strokeStyle = 'rgba(255,255,255,.15)'; ctx.lineWidth = 11;
  ctx.beginPath(); ctx.arc(gx, gy, gr, 0, 7); ctx.stroke();
  ctx.strokeStyle = accent; ctx.lineCap = 'round';
  const arcPct = o.pct != null ? clamp(o.pct) * k : val / Math.max(1, o.to || 100);
  ctx.beginPath(); ctx.arc(gx, gy, gr, -Math.PI / 2, -Math.PI / 2 + Math.PI * 2 * clamp(arcPct)); ctx.stroke();
  if (k >= .98 && age < 1.35) star4(ctx, gx + Math.cos(-Math.PI / 2 + Math.PI * 2 * clamp(arcPct)) * gr, gy + Math.sin(-Math.PI / 2 + Math.PI * 2 * clamp(arcPct)) * gr, 16 * Math.sin(clamp((age - .65) / .65) * Math.PI), age * 6, '#fff');
  ctx.textAlign = 'left'; ctx.textBaseline = 'middle';
  fitFontSize(ctx, numTxt, 62, 240, FONT_BLACK, 900); ctx.fillStyle = '#ffffff'; ctx.fillText(numTxt, -54, -18, 240);
  fitFontSize(ctx, label, 25, 240, FONT, 800); ctx.fillStyle = accent; ctx.fillText(label, -52, 36, 240);
  ctx.restore();
}

// 3. Interactive Audience "Test / Poll / Brain Challenge" Card with Live Vote Bars
export function drawPollCard(ctx, W, H, t, t0, dur = 2.0, o = {}) {
  o = (o && typeof o === 'object') ? o : (typeof o === 'string' ? { text: o } : {});
  const age = t - t0; if (age < 0 || age > dur) return;
  const kScale = cardScale(W, H);
  const sc = E.back(clamp(age / .22)) * kScale, fout = clamp((dur - age) / .18);
  const bw = 490, bh = 215;
  const cx = clamp(W * (o.x ?? .5), (bw * .58) * kScale, W - (bw * .58) * kScale);
  const cy = clamp(H * (o.y ?? (W > H ? .21 : .15)), (bh * .72) * kScale, H - (bh * .72) * kScale);
  const choices = Array.isArray(o.choices) && o.choices.length ? o.choices : ['YES', 'NO'];
  const pickIdx = (o.pick ?? 0) % choices.length;
  const picked = age > .55;
  const fillK = picked ? E.out(clamp((age - .55) / .35)) : 0;
  ctx.save(); ctx.globalAlpha = Math.min(clamp(age / .12), fout); ctx.lineJoin = 'round'; ctx.lineCap = 'round';
  ctx.translate(cx, cy); ctx.scale(sc, sc);
  ctx.shadowColor = 'rgba(0,0,0,.45)'; ctx.shadowBlur = 24; ctx.shadowOffsetY = 12;
  ctx.beginPath(); ctx.roundRect(-bw / 2, -bh / 2, bw, bh, 26); ctx.fillStyle = '#ffffff'; ctx.fill();
  ctx.shadowColor = 'transparent'; ctx.lineWidth = 6; ctx.strokeStyle = '#111'; ctx.stroke();
  const kicker = String(o.kicker || 'TEST YOUR BRAIN').toUpperCase();
  ctx.font = `900 22px ${FONT_BLACK}`; const kw = Math.min(bw - 40, ctx.measureText(kicker).width + 36);
  ctx.beginPath(); ctx.roundRect(-kw / 2, -bh / 2 - 20, kw, 40, 20);
  ctx.fillStyle = '#ff2e63'; ctx.fill(); ctx.lineWidth = 4; ctx.strokeStyle = '#111'; ctx.stroke();
  ctx.fillStyle = '#fff'; ctx.textAlign = 'center'; ctx.textBaseline = 'middle'; ctx.fillText(kicker, 0, -bh / 2, kw - 18);
  const q = String(o.text || 'WOULD YOU DO IT?');
  fitFontSize(ctx, q, 36, bw - 48, FONT_BLACK, 900); ctx.fillStyle = '#111';
  ctx.fillText(q, 0, -34, bw - 48);
  const gap = 18, btnW = (bw - 54 - gap * (Math.min(3, choices.length) - 1)) / Math.min(3, choices.length), btnH = 68;
  choices.slice(0, 3).forEach((ch, idx) => {
    const bx = -bw / 2 + 27 + idx * (btnW + gap), by = 18;
    const isPick = picked && idx === pickIdx;
    const pulse = isPick ? 1 + .055 * Math.sin((age - .55) * 18) : 1;
    const share = isPick ? .78 : .22;
    ctx.save(); ctx.translate(bx + btnW / 2, by + btnH / 2); ctx.scale(pulse, pulse);
    ctx.beginPath(); ctx.roundRect(-btnW / 2, -btnH / 2, btnW, btnH, 16);
    ctx.fillStyle = '#eef1f7'; ctx.fill();
    if (picked) {
      ctx.save(); ctx.clip();
      ctx.fillStyle = isPick ? '#ffdc1f' : 'rgba(180,192,214,0.55)';
      ctx.fillRect(-btnW / 2, -btnH / 2, btnW * share * fillK, btnH);
      ctx.restore();
    }
    ctx.lineWidth = isPick ? 5 : 3; ctx.strokeStyle = '#111'; ctx.beginPath(); ctx.roundRect(-btnW / 2, -btnH / 2, btnW, btnH, 16); ctx.stroke();
    const labelTxt = String(ch).toUpperCase();
    fitFontSize(ctx, labelTxt, 26, btnW - 22, FONT_BLACK, 900);
    ctx.fillStyle = '#111'; ctx.fillText(labelTxt, 0, 2, btnW - 22);
    ctx.restore();
  });
  ctx.restore();
}

// 4. Breaking / Alert Warning Ticker Bar with Scrolling Hazard Stripes & Live Beacon
export function drawAlertTicker(ctx, W, H, t, t0, dur = 1.6, o = {}) {
  o = (o && typeof o === 'object') ? o : (typeof o === 'string' ? { text: o } : {});
  const age = t - t0; if (age < 0 || age > dur) return;
  const kScale = cardScale(W, H);
  const slide = E.back(clamp(age / .18)), fout = clamp((dur - age) / .15);
  const h = Math.round(84 * kScale);
  const y = clamp(H * (o.y ?? (W > H ? .11 : .10)), h * .65, H - h * .65);
  ctx.save(); ctx.globalAlpha = Math.min(clamp(age / .1), fout); ctx.lineJoin = 'round'; ctx.lineCap = 'round';
  ctx.translate(W / 2, y); ctx.scale(1, slide);
  ctx.fillStyle = o.bg || '#d91624'; ctx.fillRect(-W / 2, -h / 2, W, h);
  ctx.save(); ctx.beginPath(); ctx.rect(-W / 2, -h / 2, W, 8); ctx.rect(-W / 2, h / 2 - 8, W, 8); ctx.clip();
  ctx.fillStyle = '#ffdc1f'; ctx.fillRect(-W / 2, -h / 2, W, h);
  ctx.fillStyle = '#111';
  const shift = (age * 90) % 28;
  for (let x = -W / 2 - 28 + shift; x < W / 2 + 28; x += 28) {
    ctx.beginPath(); ctx.moveTo(x, -h / 2); ctx.lineTo(x + 14, -h / 2); ctx.lineTo(x + 4, h / 2); ctx.lineTo(x - 10, h / 2); ctx.closePath(); ctx.fill();
  }
  ctx.restore();
  const tag = String(o.tag || 'ALERT').toUpperCase(), msg = String(o.text || 'RULE BROKEN').toUpperCase();
  ctx.font = `900 ${Math.round(26 * kScale)}px ${FONT_BLACK}`;
  const tw = Math.min(W * .38, ctx.measureText(tag).width + 42 * kScale);
  ctx.beginPath(); ctx.roundRect(-W / 2 + 20, -21 * kScale, tw, 42 * kScale, 10); ctx.fillStyle = '#ffdc1f'; ctx.fill();
  // live pulsing red dot
  ctx.fillStyle = `rgba(217,22,36,${.55 + .45 * Math.sin(age * 16)})`;
  ctx.beginPath(); ctx.arc(-W / 2 + 20 + 16 * kScale, 0, 6 * kScale, 0, 7); ctx.fill();
  ctx.fillStyle = '#111'; ctx.textAlign = 'center'; ctx.textBaseline = 'middle';
  const tagMaxW = Math.max(40, tw - 34 * kScale);
  ctx.fillText(tag, -W / 2 + 20 + 27 * kScale + tagMaxW / 2, 2, tagMaxW);
  ctx.fillStyle = '#fff'; ctx.textAlign = 'left';
  const maxMsgW = Math.max(120, W - (54 + tw));
  fitFontSize(ctx, msg, Math.round(34 * kScale), maxMsgW, FONT_BLACK, 900);
  ctx.fillText(msg, -W / 2 + 34 + tw, 2, maxMsgW);
  ctx.restore();
}

// 5. Radial Countdown Ring with Per-Beat Shockwave Ripple
export function drawCountdown(ctx, W, H, t, t0, dur = 1.5, o = {}) {
  o = (o && typeof o === 'object') ? o : (typeof o === 'number' ? { from: o } : {});
  const age = t - t0; if (age < 0 || age > dur) return;
  const kScale = cardScale(W, H);
  const from = Math.max(1, o.from ?? 3), prog = clamp(age / dur);
  const cur = Math.max(1, Math.ceil(from * (1 - prog)));
  const subAge = ((age / (dur / from)) % 1);
  const pop = (1 + .25 * Math.exp(-subAge * 8)) * kScale;
  const cx = clamp(W * (o.x ?? .5), 130 * kScale, W - 130 * kScale);
  const cy = clamp(H * (o.y ?? (W > H ? .18 : .14)), 126 * kScale, H - 145 * kScale);
  ctx.save(); ctx.translate(cx, cy); ctx.scale(pop, pop); ctx.lineJoin = 'round'; ctx.lineCap = 'round';
  ctx.strokeStyle = `rgba(255, 59, 48, ${(1 - subAge) * .65})`; ctx.lineWidth = 4;
  ctx.beginPath(); ctx.arc(0, 0, 76 + subAge * 46, 0, 7); ctx.stroke();
  ctx.beginPath(); ctx.arc(0, 0, 74, 0, 7); ctx.fillStyle = 'rgba(12, 12, 22, 0.88)'; ctx.fill();
  ctx.strokeStyle = 'rgba(255,255,255,.2)'; ctx.lineWidth = 10; ctx.stroke();
  ctx.strokeStyle = o.color || '#ff3b30'; ctx.lineCap = 'round';
  ctx.beginPath(); ctx.arc(0, 0, 74, -Math.PI / 2, -Math.PI / 2 + Math.PI * 2 * (1 - prog)); ctx.stroke();
  ctx.font = `900 74px ${FONT_BLACK}`; ctx.fillStyle = '#fff'; ctx.textAlign = 'center'; ctx.textBaseline = 'middle';
  ctx.fillText(String(cur), 0, 3);
  if (o.label) {
    const lbl = String(o.label).toUpperCase();
    const maxLblW = Math.min(260, W * .78 / kScale);
    const sz = fitFontSize(ctx, lbl, 22, maxLblW, FONT, 800);
    const tw = Math.min(maxLblW, ctx.measureText(lbl).width);
    const pw = tw + 26, ph = sz + 14;
    ctx.beginPath(); ctx.roundRect(-pw / 2, 102 - ph / 2, pw, ph, ph / 2);
    ctx.fillStyle = 'rgba(12, 12, 22, 0.9)'; ctx.fill();
    ctx.lineWidth = 2; ctx.strokeStyle = 'rgba(255, 220, 31, 0.55)'; ctx.stroke();
    ctx.lineWidth = 4; ctx.strokeStyle = 'rgba(0,0,0,0.85)'; ctx.strokeText(lbl, 0, 102, maxLblW);
    ctx.fillStyle = '#ffdc1f'; ctx.fillText(lbl, 0, 102, maxLblW);
  }
  ctx.restore();
}

// 6. Kuku-Style Purple Starry / Comic Burst Kinetic Cut-In Card with 3D Extrusion & Tilt Pop
export function drawKineticCard(ctx, W, H, t, t0, dur = 1.2, o = {}) {
  o = (o && typeof o === 'object') ? o : (typeof o === 'string' ? { text: o } : {});
  const age = t - t0; if (age < 0 || age > dur) return;
  const fin = clamp(age / .1), fout = clamp((dur - age) / .1);
  const rawWords = Array.isArray(o.words) ? o.words.map(String).filter(Boolean) : String(o.text || 'WAIT FOR IT').trim().split(/\s+/).filter(Boolean);
  const words = rawWords.length ? rawWords : ['WAIT'];
  const style = o.style || 'starry';
  ctx.save(); ctx.globalAlpha = Math.min(fin, fout);
  if (style === 'starry') {
    const g = ctx.createLinearGradient(0, 0, W, H);
    g.addColorStop(0, '#16093d'); g.addColorStop(.55, '#3b1387'); g.addColorStop(1, '#12062e');
    ctx.fillStyle = g; ctx.fillRect(0, 0, W, H);
    // subtle rotating sunburst behind words
    ctx.save(); ctx.translate(W / 2, H / 2); ctx.rotate(t * .18);
    for (let i = 0; i < 12; i++) {
      ctx.rotate(Math.PI / 6); ctx.fillStyle = 'rgba(255, 255, 255, 0.04)';
      ctx.beginPath(); ctx.moveTo(0, 0); ctx.lineTo(-42, -Math.max(W, H)); ctx.lineTo(42, -Math.max(W, H)); ctx.closePath(); ctx.fill();
    }
    ctx.restore();
    const r = rng(42);
    for (let i = 0; i < 36; i++) {
      const sx = r() * W, sy = r() * H, sr = 3 + r() * 8;
      const tw = .4 + .6 * Math.abs(Math.sin(t * 4 + i));
      ctx.globalAlpha = Math.min(fin, fout) * tw;
      star4(ctx, sx, sy, sr, t + i, i % 3 ? '#fff' : '#ffdc1f');
    }
  } else {
    ctx.fillStyle = o.bg || '#ffdc1f'; ctx.fillRect(0, 0, W, H);
    ctx.save(); ctx.translate(W / 2, H / 2); ctx.rotate(t * .28);
    for (let i = 0; i < 16; i++) {
      ctx.rotate(Math.PI / 8); ctx.fillStyle = 'rgba(255, 80, 0, 0.24)';
      ctx.beginPath(); ctx.moveTo(0, 0); ctx.lineTo(-55, -Math.max(W, H)); ctx.lineTo(55, -Math.max(W, H)); ctx.closePath(); ctx.fill();
    }
    ctx.restore();
  }
  ctx.globalAlpha = Math.min(fin, fout);
  const kScale = cardScale(W, H);
  const step = dur / Math.max(1, words.length + .5);
  const lineH = Math.min(Math.round(98 * kScale), Math.floor((H * .82) / Math.max(1, words.length)));
  const fontSz = Math.min(Math.round(84 * kScale), Math.max(24, Math.round(lineH * .86)));
  const totalH = words.length * lineH;
  words.forEach((w, idx) => {
    const wa = age - idx * (step * .52); if (wa < 0) return;
    const sc = E.back(clamp(wa / .16));
    const wobble = ((idx % 2) ? 1 : -1) * .045 * Math.exp(-wa * 7);
    const yy = H / 2 - totalH / 2 + (idx + .5) * lineH;
    const uw = w.toUpperCase();
    ctx.save(); ctx.translate(W / 2, yy); ctx.rotate(wobble); ctx.scale(sc, sc); ctx.lineJoin = 'round'; ctx.lineCap = 'round';
    ctx.font = `900 ${fontSz}px ${FONT_BLACK}`; ctx.textAlign = 'center'; ctx.textBaseline = 'middle';
    const mw = ctx.measureText(uw).width; if (mw > W * .84 && mw > 0) { const k = (W * .84) / mw; ctx.scale(k, k); }
    ctx.fillStyle = '#0b041c'; ctx.fillText(uw, 4, 10);
    ctx.lineWidth = Math.max(6, 14 * (fontSz / 84)); ctx.strokeStyle = '#0b041c'; ctx.strokeText(uw, 0, 4);
    ctx.fillStyle = idx === words.length - 1 ? (style === 'starry' ? '#ffdc1f' : '#d91624') : '#ffffff';
    ctx.fillText(uw, 0, 0);
    ctx.restore();
  });
  ctx.restore();
}

// 7. Animated Glowing Pointer Arrow + Target Reticle (SCALE-safe ctx.save/restore!)
export function drawPointerArrow(ctx, W, H, t, t0, dur = 1.4, target = { x: W / 2, y: H / 2 }, o = {}) {
  o = (o && typeof o === 'object') ? o : (typeof o === 'string' ? { label: o } : {});
  const age = t - t0; if (age < 0 || age > dur) return;
  const fin = E.out(clamp(age / .18)), fout = clamp((dur - age) / .15);
  const col = o.color || '#ff2e63';
  const pulse = 1 + .12 * Math.sin(age * 12);
  ctx.save(); ctx.globalAlpha = Math.min(clamp(age / .1), fout);
  ctx.strokeStyle = col; ctx.lineWidth = 6; ctx.setLineDash([12, 8]);
  ctx.beginPath(); ctx.arc(target.x, target.y, 44 * pulse, age * 3, age * 3 + Math.PI * 2); ctx.stroke();
  ctx.strokeStyle = '#ffdc1f'; ctx.lineWidth = 3;
  ctx.beginPath(); ctx.arc(target.x, target.y, 58 * (2 - pulse), -age * 2, -age * 2 + Math.PI * 1.4); ctx.stroke();
  ctx.setLineDash([]);
  const sx = clamp(target.x + (o.dx ?? 115), 80, W - 80), sy = clamp(target.y + (o.dy ?? -145), 70, H - 90);
  const ex = target.x + (o.dx ? Math.sign(o.dx) * 48 : 34), ey = target.y - 46;
  const mx = lerp(sx, ex, fin), my = lerp(sy, ey, fin);
  ctx.lineWidth = 12; ctx.lineCap = 'round'; ctx.strokeStyle = '#111';
  ctx.beginPath(); ctx.moveTo(sx, sy); ctx.quadraticCurveTo(sx - 20, ey - 40, mx, my); ctx.stroke();
  ctx.lineWidth = 7; ctx.strokeStyle = col;
  ctx.beginPath(); ctx.moveTo(sx, sy); ctx.quadraticCurveTo(sx - 20, ey - 40, mx, my); ctx.stroke();
  if (fin > .6) {
    const ang = Math.atan2(my - (ey - 40), mx - (sx - 20));
    ctx.save();
    ctx.translate(mx, my); ctx.rotate(ang);
    ctx.fillStyle = col; ctx.strokeStyle = '#111'; ctx.lineWidth = 5;
    ctx.beginPath(); ctx.moveTo(14, 0); ctx.lineTo(-14, -14); ctx.lineTo(-14, 14); ctx.closePath(); ctx.fill(); ctx.stroke();
    ctx.restore();
  }
  if (o.label) {
    const lbl = String(o.label).toUpperCase();
    ctx.font = `900 26px ${FONT_BLACK}`; const lw = Math.min(W * .5, ctx.measureText(lbl).width + 32);
    const lblX = clamp(sx, lw / 2 + 16, W - lw / 2 - 16);
    ctx.beginPath(); ctx.roundRect(lblX - lw / 2, sy - 42, lw, 38, 19);
    ctx.fillStyle = '#111'; ctx.fill(); ctx.lineWidth = 3; ctx.strokeStyle = '#ffdc1f'; ctx.stroke();
    ctx.textAlign = 'center'; ctx.textBaseline = 'middle';
    ctx.fillStyle = '#ffdc1f'; ctx.fillText(lbl, lblX, sy - 23, lw - 16);
  }
  ctx.restore();
}

// 8. Radial Anime/Action Speed Lines (around edges during high-energy / chase / panic / twist beats)
export function drawSpeedLines(ctx, W, H, t, t0, dur = .9, o = {}) {
  o = (o && typeof o === 'object') ? o : {};
  const age = t - t0; if (age < 0 || age > dur) return;
  const fin = clamp(age / .08), fout = clamp((dur - age) / .14);
  const cx = W * (o.x ?? .5), cy = H * (o.y ?? .46);
  const rMax = Math.hypot(W, H) * .68;
  const n = o.count ?? 28;
  const tick = Math.floor(t * 24);
  const r = rng(101 + tick);
  ctx.save(); ctx.globalAlpha = Math.min(fin, fout) * (o.alpha ?? .58);
  ctx.lineCap = 'round';
  for (let i = 0; i < n; i++) {
    const a = (i / n) * Math.PI * 2 + (r() - .5) * .12;
    const r0 = Math.min(W, H) * (.32 + r() * .16);
    const len = rMax - r0;
    ctx.strokeStyle = i % 4 === 0 ? (o.accent || '#ffdc1f') : (o.color || '#ffffff');
    ctx.lineWidth = 2 + r() * 6;
    ctx.beginPath();
    ctx.moveTo(cx + Math.cos(a) * r0, cy + Math.sin(a) * r0);
    ctx.lineTo(cx + Math.cos(a) * (r0 + len), cy + Math.sin(a) * (r0 + len));
    ctx.stroke();
  }
  ctx.restore();
}

// 9. Expanding Chromatic Shockwave Ripple (for slams, impacts, twists, leg explosions)
export function drawShockwave(ctx, W, H, t, t0, dur = .55, pt = { x: W / 2, y: H / 2 }, o = {}) {
  o = (o && typeof o === 'object') ? o : {};
  const age = t - t0; if (age < 0 || age > dur) return;
  const k = E.out(clamp(age / dur));
  const rad = lerp(24, Math.max(W, H) * .52, k);
  const al = (1 - k) * .9;
  ctx.save(); ctx.globalAlpha = al;
  for (const [dr, col, lw] of [[0, o.color || '#ffffff', 10], [-14, '#ff3b6b', 5], [14, '#4df0ff', 5]]) {
    const rr = Math.max(4, rad + dr);
    ctx.strokeStyle = col; ctx.lineWidth = lw * (1 - k * .65);
    ctx.beginPath(); ctx.arc(pt.x, pt.y, rr, 0, 7); ctx.stroke();
  }
  ctx.restore();
}

// 10. Signature "RULE #1" Frosted Glass Reveal Card
export function drawRuleCard(ctx, W, H, t, t0, dur = 1.9, o = {}) {
  o = (o && typeof o === 'object') ? o : (typeof o === 'string' ? { text: o } : {});
  const age = t - t0; if (age < 0 || age > dur) return;
  const kScale = cardScale(W, H);
  const fin = E.back(clamp(age / .22)) * kScale, fout = clamp((dur - age) / .18);
  const bw = 520, bh = 160;
  const cx = clamp(W * (o.x ?? .5), bw * .58 * kScale, W - bw * .58 * kScale);
  const cy = clamp(H * (o.y ?? (W > H ? .18 : .14)), bh * .66 * kScale, H - bh * .66 * kScale);
  ctx.save(); ctx.globalAlpha = Math.min(clamp(age / .12), fout); ctx.lineJoin = 'round'; ctx.lineCap = 'round';
  ctx.translate(cx, cy); ctx.scale(fin, fin);
  ctx.shadowColor = 'rgba(0,0,0,.48)'; ctx.shadowBlur = 24; ctx.shadowOffsetY = 12;
  const bg = ctx.createLinearGradient(-bw / 2, -bh / 2, bw / 2, bh / 2);
  bg.addColorStop(0, '#11162a'); bg.addColorStop(1, '#1e2545');
  ctx.beginPath(); ctx.roundRect(-bw / 2, -bh / 2, bw, bh, 24); ctx.fillStyle = bg; ctx.fill();
  ctx.shadowColor = 'transparent'; ctx.lineWidth = 4; ctx.strokeStyle = o.accent || '#ffdc1f'; ctx.stroke();
  const tag = String(o.tag || 'RULE #1').toUpperCase();
  ctx.font = `900 22px ${FONT_BLACK}`; const tw = Math.min(bw - 44, ctx.measureText(tag).width + 32);
  ctx.beginPath(); ctx.roundRect(-bw / 2 + 22, -bh / 2 - 18, tw, 36, 18); ctx.fillStyle = o.accent || '#ffdc1f'; ctx.fill();
  ctx.fillStyle = '#111'; ctx.textAlign = 'center'; ctx.textBaseline = 'middle'; ctx.fillText(tag, -bw / 2 + 22 + tw / 2, -bh / 2, tw - 18);
  const headline = String(o.text || 'NEVER BREAK THE RULE').toUpperCase();
  fitFontSize(ctx, headline, 40, bw - 48, FONT_BLACK, 900);
  ctx.fillStyle = '#ffffff'; ctx.fillText(headline, 0, -6, bw - 48);
  const barW = (bw - 72) * E.out(clamp(age / .35));
  ctx.fillStyle = o.accent || '#ffdc1f'; ctx.beginPath(); ctx.roundRect(-barW / 2, 34, barW, 8, 4); ctx.fill();
  if (o.sub) {
    fitFontSize(ctx, String(o.sub), 22, bw - 48, FONT, 800);
    ctx.fillStyle = '#a8b8e6'; ctx.fillText(String(o.sub), 0, 56, bw - 48);
  }
  ctx.restore();
}

// 11. Split Comparison Badge (EXPECTATION vs REALITY / LEFT vs RIGHT)
export function drawVsSplit(ctx, W, H, t, t0, dur = 1.6, o = {}) {
  if (typeof o === 'string') { const p = o.split(/\s+vs\.?\s+/i); o = { left: p[0] || 'BEFORE', right: p[1] || 'AFTER' }; }
  else if (!o || typeof o !== 'object') o = {};
  const age = t - t0; if (age < 0 || age > dur) return;
  const kScale = cardScale(W, H);
  const fin = E.back(clamp(age / .2)) * kScale, fout = clamp((dur - age) / .16);
  const bw = 540, bh = 128;
  const cy = clamp(H * (o.y ?? (W > H ? .18 : .14)), bh * .64 * kScale, H - bh * .64 * kScale);
  ctx.save(); ctx.globalAlpha = Math.min(clamp(age / .1), fout); ctx.translate(W / 2, cy); ctx.scale(fin, fin);
  ctx.shadowColor = 'rgba(0,0,0,.45)'; ctx.shadowBlur = 20; ctx.shadowOffsetY = 10;
  ctx.beginPath(); ctx.roundRect(-bw / 2, -bh / 2, bw / 2 - 4, bh, [22, 6, 6, 22]); ctx.fillStyle = o.leftBg || '#1971c2'; ctx.fill();
  ctx.beginPath(); ctx.roundRect(4, -bh / 2, bw / 2 - 4, bh, [6, 22, 22, 6]); ctx.fillStyle = o.rightBg || '#d91624'; ctx.fill();
  ctx.shadowColor = 'transparent';
  ctx.textAlign = 'center'; ctx.textBaseline = 'middle';
  const left = String(o.left || 'BEFORE').toUpperCase(), right = String(o.right || 'AFTER').toUpperCase();
  const halfMax = bw / 2 - 76;
  fitFontSize(ctx, left, 32, halfMax, FONT_BLACK, 900); ctx.fillStyle = '#fff'; ctx.fillText(left, -bw / 4 - 14, 2, halfMax);
  fitFontSize(ctx, right, 32, halfMax, FONT_BLACK, 900); ctx.fillStyle = '#fff'; ctx.fillText(right, bw / 4 + 14, 2, halfMax);
  ctx.beginPath(); ctx.arc(0, 0, 34, 0, 7); ctx.fillStyle = '#ffdc1f'; ctx.fill(); ctx.lineWidth = 5; ctx.strokeStyle = '#111'; ctx.stroke();
  ctx.font = `900 24px ${FONT_BLACK}`; ctx.fillStyle = '#111'; ctx.fillText('VS', 0, 2);
  ctx.restore();
}

// 12. Sliding Push Notification Banner (iOS / Roblox System Alert)
export function drawNotif(ctx, W, H, t, t0, dur = 1.8, o = {}) {
  o = (o && typeof o === 'object') ? o : (typeof o === 'string' ? { text: o } : {});
  const age = t - t0; if (age < 0 || age > dur) return;
  const kScale = cardScale(W, H);
  const fin = E.back(clamp(age / .22)), fout = clamp((dur - age) / .18);
  const bw = Math.min(540, W * .9 / kScale), bh = 112;
  const targetY = clamp(H * (o.y ?? (W > H ? .14 : .11)), 74 * kScale, H - 100 * kScale);
  const dy = lerp(-120, targetY, fin);
  ctx.save(); ctx.globalAlpha = Math.min(clamp(age / .1), fout);
  ctx.translate(W / 2, dy); ctx.scale(kScale, kScale);
  ctx.shadowColor = 'rgba(0,0,0,.45)'; ctx.shadowBlur = 22; ctx.shadowOffsetY = 10;
  ctx.beginPath(); ctx.roundRect(-bw / 2, -bh / 2, bw, bh, 26); ctx.fillStyle = 'rgba(18, 22, 38, 0.94)'; ctx.fill();
  ctx.shadowColor = 'transparent'; ctx.lineWidth = 3; ctx.strokeStyle = 'rgba(255,255,255,0.22)'; ctx.stroke();
  ctx.beginPath(); ctx.roundRect(-bw / 2 + 18, -32, 64, 64, 16); ctx.fillStyle = o.badgeBg || '#ff3b30'; ctx.fill();
  drawIcon(ctx, o.icon || 'exclaim', -bw / 2 + 50, 0, 42, t);
  const app = String(o.app || 'SYSTEM ALERT').toUpperCase();
  const msg = String(o.text || 'RULE ACTIVATED!');
  ctx.textAlign = 'left'; ctx.textBaseline = 'middle';
  ctx.font = `800 20px ${FONT}`; ctx.fillStyle = '#ffdc1f'; ctx.fillText(app, -bw / 2 + 98, -20, bw - 122);
  fitFontSize(ctx, msg, 30, bw - 122, FONT_BLACK, 900); ctx.fillStyle = '#ffffff'; ctx.fillText(msg, -bw / 2 + 98, 16, bw - 122);
  ctx.restore();
}

// Cached radial vignette canvas (identical pixels, zero per-frame createRadialGradient rebuild)
let _vigKey = '', _vigCanvas = null;
export function vignette(ctx, W, H, amt = .42) {
  if (!amt) return;
  const key = `${W}x${H}:${amt}`;
  if (_vigKey !== key) {
    const c = document.createElement('canvas'); c.width = W; c.height = H;
    const gctx = c.getContext('2d');
    const g = gctx.createRadialGradient(W / 2, H * .48, H * .28, W / 2, H * .5, H * .78);
    g.addColorStop(0, 'rgba(0,0,0,0)'); g.addColorStop(1, `rgba(0,0,0,${amt})`);
    gctx.fillStyle = g; gctx.fillRect(0, 0, W, H);
    _vigKey = key; _vigCanvas = c;
  }
  ctx.drawImage(_vigCanvas, 0, 0);
}
export function flash(ctx, W, H, a, color = '#ffffff') { if (a <= 0) return; ctx.save(); ctx.globalAlpha = a; ctx.fillStyle = color; ctx.fillRect(0, 0, W, H); ctx.restore(); }
export function progressBar(ctx, W, H, u, color = '#ffdc1f') { ctx.fillStyle = 'rgba(255,255,255,.25)'; ctx.fillRect(0, H - 8, W, 8); ctx.fillStyle = color; ctx.fillRect(0, H - 8, W * u, 8); }

// ---- Cinema letterbox bars (Noir / Mythology / Widescreen punch)
export function drawLetterbox(ctx, W, H, frac = 0.06) {
  if (!frac || frac <= 0) return;
  const bar = Math.round(H * Math.min(0.16, frac));
  ctx.save(); ctx.fillStyle = '#050608';
  ctx.fillRect(0, 0, W, bar);
  ctx.fillRect(0, H - bar, W, bar);
  ctx.restore();
}

// ---- Noir CCTV timestamp + live REC indicator
export function drawCctvOverlay(ctx, W, H, t, o = {}) {
  const pad = Math.round(Math.min(W, H) * 0.045);
  const cam = o.cam || 'CAM 04 // ARCHIVE';
  const secs = Math.floor(t);
  const ms = Math.floor((t - secs) * 100);
  const ts = o.time || `03:${String(14 + Math.floor(secs / 60)).padStart(2, '0')}:${String(secs % 60).padStart(2, '0')}.${String(ms).padStart(2, '0')}`;
  ctx.save();
  ctx.strokeStyle = 'rgba(236,232,222,0.55)'; ctx.lineWidth = 3;
  const cLen = Math.round(Math.min(W, H) * 0.05);
  for (const [cx, cy, dx, dy] of [[pad, pad, 1, 1], [W - pad, pad, -1, 1], [pad, H - pad, 1, -1], [W - pad, H - pad, -1, -1]]) {
    ctx.beginPath(); ctx.moveTo(cx, cy + dy * cLen); ctx.lineTo(cx, cy); ctx.lineTo(cx + dx * cLen, cy); ctx.stroke();
  }
  const sz = Math.round(Math.min(W, H) * 0.026);
  ctx.font = `700 ${sz}px monospace`;
  ctx.fillStyle = 'rgba(236,232,222,0.85)'; ctx.textAlign = 'left'; ctx.textBaseline = 'top';
  ctx.fillText(cam, pad + 14, pad + 12);
  ctx.textAlign = 'right';
  ctx.fillText(ts, W - pad - 14, pad + 12);
  if (Math.floor(t * 2) % 2 === 0) {
    ctx.fillStyle = '#d7263d'; ctx.beginPath(); ctx.arc(pad + 22, pad + 12 + sz + 14, 7, 0, Math.PI * 2); ctx.fill();
    ctx.fillStyle = '#ece8de'; ctx.textAlign = 'left'; ctx.fillText('REC', pad + 36, pad + 12 + sz + 4);
  }
  ctx.restore();
}

// ---- Noir Redaction Reveal Bar (slides black censor bar away on cue)
export function drawRedactBar(ctx, W, H, t, t0, dur = 1.8, o = {}) {
  const age = t - t0; if (age < 0 || age > dur) return;
  const sc = cardScale(W, H);
  const text = String(o.text || 'CLASSIFIED').toUpperCase();
  const y = (o.y ?? 0.24) * H;
  const revAt = o.revealAt ?? 0.55;
  const revK = E.inout(clamp((age - revAt) / 0.35));
  const outA = clamp((dur - age) / 0.2);
  ctx.save(); ctx.globalAlpha = outA;
  const fs = fitFontSize(ctx, text, Math.round(46 * sc), W * 0.72, FONT_BLACK, 900);
  ctx.font = `900 ${fs}px ${FONT_BLACK}`;
  const tw = ctx.measureText(text).width + 44 * sc;
  const th = fs + 24 * sc;
  const x = (W - tw) / 2;
  ctx.fillStyle = o.paper || '#f4ece1'; ctx.fillRect(x, y - th / 2, tw, th);
  ctx.fillStyle = o.color || '#d7263d'; ctx.textAlign = 'center'; ctx.textBaseline = 'middle';
  ctx.fillText(text, W / 2, y + 2);
  // sliding black censor bar
  const barW = tw * (1 - revK);
  if (barW > 2) {
    ctx.fillStyle = '#0a0b0e';
    ctx.fillRect(x + tw - barW, y - th / 2 - 2, barW + 2, th + 4);
  }
  ctx.restore();
}

// ---- Vox Editorial Highlighter Strip Title
export function drawHighlighterTitle(ctx, W, H, t, t0, dur = 2.0, o = {}) {
  const age = t - t0; if (age < 0 || age > dur) return;
  const sc = cardScale(W, H);
  const kIn = E.out(clamp(age / 0.28));
  const outA = clamp((dur - age) / 0.2);
  const text = String(o.text || 'KEY INSIGHT');
  const sub = o.sub ? String(o.sub) : '';
  const y = (o.y ?? 0.16) * H;
  ctx.save(); ctx.globalAlpha = outA;
  const fs = fitFontSize(ctx, text, Math.round(52 * sc), W * 0.82, FONT_BLACK, 900);
  ctx.font = `900 ${fs}px ${FONT_BLACK}`;
  const tw = ctx.measureText(text).width + 48 * sc;
  const th = fs + 22 * sc;
  const x = (W - tw) / 2;
  ctx.fillStyle = o.bg || '#f7c424';
  ctx.fillRect(x, y - th / 2, tw * kIn, th);
  ctx.fillStyle = o.color || '#181614'; ctx.textAlign = 'center'; ctx.textBaseline = 'middle';
  ctx.globalAlpha = outA * clamp((age - 0.08) / 0.18);
  ctx.fillText(text, W / 2, y + 2);
  if (sub) {
    const sfs = Math.round(24 * sc);
    ctx.font = `700 ${sfs}px ${FONT}`;
    ctx.fillStyle = o.subColor || '#383430';
    ctx.fillText(sub, W / 2, y + th / 2 + 22 * sc);
  }
  ctx.restore();
}

// ---- Retro 16-bit Arcade Double-Border RPG Dialogue Box
export function drawRpgBox(ctx, W, H, t, t0, dur = 2.0, o = {}) {
  const age = t - t0; if (age < 0 || age > dur) return;
  const sc = cardScale(W, H);
  const bw = Math.min(W * 0.88, 660 * sc), bh = Math.round(118 * sc);
  const x = (W - bw) / 2, y = (o.y ?? 0.14) * H;
  const full = String(o.text || 'STAGE 1 CLEAR!');
  const chars = Math.min(full.length, Math.floor(age * 42) + 1);
  const shown = full.slice(0, chars);
  const outA = clamp((dur - age) / 0.18);
  ctx.save(); ctx.globalAlpha = outA;
  ctx.fillStyle = '#0d1026'; ctx.fillRect(x, y, bw, bh);
  ctx.strokeStyle = o.border || '#00e1ff'; ctx.lineWidth = 6 * sc; ctx.strokeRect(x + 3, y + 3, bw - 6, bh - 6);
  ctx.strokeStyle = '#ffffff'; ctx.lineWidth = 2.5 * sc; ctx.strokeRect(x + 11 * sc, y + 11 * sc, bw - 22 * sc, bh - 22 * sc);
  if (o.speaker) {
    ctx.fillStyle = '#ffd700'; ctx.font = `900 ${Math.round(20 * sc)}px monospace`; ctx.textAlign = 'left'; ctx.textBaseline = 'top';
    ctx.fillText(String(o.speaker).toUpperCase(), x + 22 * sc, y + 18 * sc);
  }
  ctx.fillStyle = '#f5f5fa'; ctx.font = `800 ${Math.round(28 * sc)}px monospace`; ctx.textAlign = 'left'; ctx.textBaseline = 'middle';
  ctx.fillText(shown, x + 22 * sc, y + bh * (o.speaker ? 0.64 : 0.52));
  ctx.restore();
}

// ---- Hoodie-Guy Style Stylized Cartoon Face Overlay (eyes + brows + mouth on any target)
export function drawHoodieFace(ctx, W, H, t, t0, dur = 2.0, pt = { x: W / 2, y: H * 0.45 }, o = {}) {
  const age = t - t0; if (age < 0 || age > dur) return;
  const sc = (o.scale ?? 1.0) * cardScale(W, H);
  const expr = o.expr || 'shock';
  const pop = E.back(clamp(age / 0.18)) * clamp((dur - age) / 0.15);
  const talk = Math.abs(Math.sin(t * 15)) * (o.talk !== false ? 1 : 0);
  ctx.save();
  ctx.translate(pt.x, pt.y);
  ctx.scale(sc * pop, sc * pop);
  // Crisp white cartoon eyes with thick ink stroke
  for (const s of [-1, 1]) {
    ctx.fillStyle = '#ffffff'; ctx.strokeStyle = '#111111'; ctx.lineWidth = 7;
    ctx.beginPath(); ctx.ellipse(s * 34, -18, 22, expr === 'shock' ? 28 : 22, 0, 0, Math.PI * 2); ctx.fill(); ctx.stroke();
    ctx.fillStyle = '#111111';
    ctx.beginPath(); ctx.arc(s * 34 + (o.lookX || 0) * 6, -18 + (o.lookY || 0) * 5, expr === 'shock' ? 7 : 10, 0, Math.PI * 2); ctx.fill();
    ctx.fillStyle = '#ffffff'; ctx.beginPath(); ctx.arc(s * 34 + 3, -23, 3.5, 0, Math.PI * 2); ctx.fill();
    // Expressive eyebrow
    ctx.strokeStyle = '#111111'; ctx.lineWidth = 8; ctx.lineCap = 'round';
    ctx.beginPath();
    if (expr === 'angry') { ctx.moveTo(s * 14, -44); ctx.lineTo(s * 54, -56); }
    else if (expr === 'smirk') { ctx.moveTo(s * 16, -48 - (s > 0 ? 8 : 0)); ctx.lineTo(s * 54, -46); }
    else { ctx.moveTo(s * 16, -54); ctx.lineTo(s * 52, -50); }
    ctx.stroke();
  }
  // Animated expressive mouth
  ctx.fillStyle = '#8b1e28'; ctx.strokeStyle = '#111111'; ctx.lineWidth = 7;
  ctx.beginPath();
  if (expr === 'shock') {
    ctx.ellipse(0, 32, 18, 22 + talk * 8, 0, 0, Math.PI * 2); ctx.fill(); ctx.stroke();
  } else if (expr === 'smirk') {
    ctx.moveTo(-24, 24); ctx.quadraticCurveTo(6, 40, 32, 16); ctx.stroke();
  } else {
    ctx.ellipse(0, 28, 26, 8 + talk * 16, 0, 0, Math.PI * 2); ctx.fill(); ctx.stroke();
  }
  ctx.restore();
}
