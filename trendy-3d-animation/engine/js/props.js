// Props: hand-held items, animals, 3D graphics, mythology/editorial/arcade pieces, and Blender/Sculta .glb loader.
import * as THREE from 'three';
import { RoundedBoxGeometry } from 'three/addons/geometries/RoundedBoxGeometry.js';
import { M, mesh, box, cyl, sph, textPlane, fitText, emissive, canvasTex } from './util.js';
import { loadGLB, fitModelToStage } from './glb-loader.js';
import { buildTree, SPECIES } from './anime-bg.js';
import { brickHD, planksHD, celMat } from './paint-hd.js';
import { NOINK } from './ink-pass.js';

const rb = (w, h, d, r, mat) => mesh(new RoundedBoxGeometry(w, h, d, 2, r), mat);

export const PROPS = {
  bulb() { const g = new THREE.Group(); const gl = sph(.55, new THREE.MeshStandardMaterial({ color: '#fff3a0', emissive: '#ffd21f', emissiveIntensity: 2.4, roughness: .2 }), 0, .55, 0, g, 24); gl.scale.y = 1.08; gl.castShadow = false; cyl(.26, .32, .3, new THREE.MeshStandardMaterial({ color: '#fff3a0', emissive: '#ffd21f', emissiveIntensity: 1.5 }), 0, .02, 0, g, 16); for (let i = 0; i < 3; i++) cyl(.27, .27, .1, M('#9a9a9a', { metalness: .8, roughness: .3 }), 0, -.18 - i * .12, 0, g, 16); sph(.12, M('#555'), 0, -.52, 0, g, 10); return { obj: g }; },
  phone(o = {}) { const g = new THREE.Group(); box(.5, .9, .08, M('#111', { roughness: .3 }), 0, 0, 0, g); const s = new THREE.Mesh(new THREE.PlaneGeometry(.42, .8), emissive(o.color || '#4a8cff', 1.2)); s.position.z = .045; g.add(s); return { obj: g, hold: { pos: [0, -.1, .55], rot: [-1.3, 0, 0] } }; },
  book(o = {}) { const g = new THREE.Group(); box(.9, 1.2, .25, M(o.color || '#c0392b'), 0, 0, 0, g); box(.8, 1.12, .27, M('#f4f1e8'), .06, 0, 0, g); return { obj: g, hold: { pos: [0, 0, .6], rot: [-1.2, 0, 0] } }; },
  paper(o = {}) { const p = textPlane(.9, 1.2, (c, w, h) => { c.fillStyle = '#fff'; c.fillRect(0, 0, w, h); c.fillStyle = o.color || '#e02525'; fitText(c, [o.text || 'TEST'], w, h * .4, { color: o.color || '#e02525', maxSize: 60 }); c.fillStyle = '#999'; for (let i = 0; i < 6; i++) c.fillRect(16, h * .42 + i * 22, w - 32, 6); }); const g = new THREE.Group(); g.add(p); p.material.side = THREE.DoubleSide; return { obj: g, hold: { pos: [0, 0, .55], rot: [-1.0, 0, 0] } }; },
  cup(o = {}) { const g = new THREE.Group(); cyl(.25, .2, .5, M(o.color || '#ffffff'), 0, 0, 0, g, 16); const h = mesh(new THREE.TorusGeometry(.14, .04, 8, 16), M(o.color || '#ffffff')); h.position.x = .28; g.add(h); return { obj: g, hold: { pos: [0, 0, .35], rot: [0, 0, 0] } }; },
  pizza() { const g = new THREE.Group(); const s = mesh(new THREE.CylinderGeometry(.9, .9, .08, 3, 1, false, 0, Math.PI / 3 * 1.0), M('#f2b53c')); g.add(s); for (let i = 0; i < 3; i++) sph(.09, M('#c0392b'), .25 + i * .15, .06, .15 + (i % 2) * .15, g, 8); return { obj: g, hold: { pos: [0, 0, .5], rot: [-1.4, 0, 0] } }; },
  trophy() { const g = new THREE.Group(); const gold = M('#f2c230', { metalness: .8, roughness: .25 }); cyl(.5, .25, .7, gold, 0, .9, 0, g, 20); cyl(.08, .08, .5, gold, 0, .35, 0, g, 8); box(.7, .2, .7, M('#3a2a1a'), 0, .05, 0, g); for (const s of [-1, 1]) { const h = mesh(new THREE.TorusGeometry(.2, .05, 8, 16), gold); h.position.set(s * .55, .95, 0); h.rotation.y = Math.PI / 2; g.add(h); } return { obj: g, hold: { pos: [0, 0, .5], rot: [-1.57, 0, 0] } }; },
  money() { const g = new THREE.Group(); for (let i = 0; i < 4; i++) box(1.0, .12, .5, M('#5cb85c'), 0, i * .13, 0, g); box(.2, .53, .52, M('#f4f1e8'), 0, .2, 0, g); return { obj: g, hold: { pos: [0, 0, .45], rot: [-1.4, 0, 0] } }; },
  gavel() { const g = new THREE.Group(); const h = cyl(.06, .06, 1.1, M('#5a3216'), 0, 0, .45, g, 8); h.rotation.x = Math.PI / 2; const hd = cyl(.2, .2, .7, M('#6e3d1a'), 0, 0, 1.0, g, 14); hd.rotation.z = Math.PI / 2; return { obj: g, hold: { pos: [0, .15, 0], rot: [0, 0, 0] } }; },
  mic() { const g = new THREE.Group(); cyl(.07, .05, .7, M('#222'), 0, 0, 0, g, 10); sph(.16, M('#999', { metalness: .8, roughness: .3 }), 0, .4, 0, g, 12); return { obj: g, hold: { pos: [0, 0, .3], rot: [-1.0, 0, 0] } }; },
  balloon(o = {}) { const g = new THREE.Group(); sph(.7, M(o.color || '#e8352e', { roughness: .2 }), 0, 3.2, 0, g, 18).scale.y = 1.2; cyl(.01, .01, 2.6, M('#eee'), 0, 1.4, 0, g, 4); return { obj: g, hold: { pos: [0, 0, 0], rot: [0, 0, 0] }, update(t) { g.rotation.z = .08 * Math.sin(t * 2); } }; },
  cake() { const g = new THREE.Group(); cyl(1.2, 1.2, .9, M('#f7c4d4'), 0, .45, 0, g, 28); cyl(1.22, 1.22, .18, M('#ffffff'), 0, .85, 0, g, 28); for (let i = 0; i < 5; i++) { const a = i / 5 * Math.PI * 2; cyl(.05, .05, .4, M('#4a8cff'), Math.cos(a) * .7, 1.1, Math.sin(a) * .7, g, 6); sph(.07, emissive('#ffb020', 3), Math.cos(a) * .7, 1.36, Math.sin(a) * .7, g, 6); } return { obj: g }; },
  alarm() { const g = new THREE.Group(); box(.8, .55, .4, M('#e8352e', { roughness: .3 }), 0, .28, 0, g); const d = textPlane(.6, .3, (c, w, h) => { c.fillStyle = '#111'; c.fillRect(0, 0, w, h); fitText(c, ['7:00'], w, h, { color: '#ff4d4d', maxSize: 90 }); }, { emissiveI: 1.2 }); d.position.set(0, .28, .21); g.add(d); return { obj: g, update(t) { g.rotation.z = .06 * Math.sin(t * 60); } }; },
  laptop() { const g = new THREE.Group(); box(1.6, .08, 1.1, M('#bfc5cc', { metalness: .5 }), 0, 0, 0, g); const lid = new THREE.Group(); lid.position.set(0, .04, -.55); lid.rotation.x = -1.8; g.add(lid); box(1.6, 1.1, .06, M('#bfc5cc', { metalness: .5 }), 0, .55, 0, lid); const s = new THREE.Mesh(new THREE.PlaneGeometry(1.45, .95), emissive('#4a8cff', 1)); s.position.set(0, .55, .04); lid.add(s); return { obj: g }; },
  sign(o = {}) { const g = new THREE.Group(); cyl(.1, .1, 3, M('#6b4425'), 0, 1.5, 0, g, 8); const p = textPlane(3.2, 1.6, (c, w, h) => { c.fillStyle = o.bg || '#fbf6ea'; c.fillRect(0, 0, w, h); c.strokeStyle = o.border || '#e1262c'; c.lineWidth = 18; c.strokeRect(9, 9, w - 18, h - 18); fitText(c, String(o.text || 'SIGN').split('\n'), w, h, { color: o.color || '#e1262c', maxSize: 120 }); }); p.position.y = 3.4; g.add(p); const b = p.clone(); b.rotation.y = Math.PI; b.position.z = -.02; g.add(b); return { obj: g }; },
  box(o = {}) { const g = new THREE.Group(); const b = rb(1.4, 1.2, 1.2, .08, M(o.color || '#c8a06a')); b.position.y = .6; g.add(b); box(1.42, .12, .3, M('#a07a40'), 0, 1.2, 0, g); return { obj: g }; },
  ball(o = {}) { const g = new THREE.Group(); sph(.5, M(o.color || '#f28c1c', { roughness: .5 }), 0, .5, 0, g, 18); return { obj: g }; },
  car(o = {}) { const c = new THREE.Group(); const bm = M(o.color || '#e8352e', { roughness: .3, metalness: .2 }); const body = rb(5, 1.3, 2.4, .3, bm); body.position.y = 1.15; c.add(body); const top = rb(2.8, 1.0, 2.2, .3, M('#9fd0ff', { roughness: .1, metalness: .3 })); top.position.set(-.3, 2.2, 0); c.add(top); const wheels = []; for (const sx of [-1.6, 1.6]) for (const sz of [-1.15, 1.15]) { const w = cyl(.55, .55, .4, M('#1c1c1c'), sx, .55, sz, c, 16); w.rotation.x = Math.PI / 2; wheels.push(w); } for (const sz of [-.8, .8]) sph(.18, emissive('#fff6c8', 1.5), 2.5, 1.3, sz, c, 8); return { obj: c, update(t) { wheels.forEach(w => (w.rotation.y = t * 8)); }, faceAxis: 'x' }; },
  chicken(o = {}) { const g = new THREE.Group(); const wm = M(o.color || '#ffffff'); const body = rb(1.0, .9, 1.3, .3, wm); body.position.y = 1.0; g.add(body); const head = new THREE.Group(); head.position.set(0, 1.65, .5); g.add(head); head.add(rb(.6, .7, .6, .2, wm)); const beak = box(.25, .18, .3, M('#f2a01c'), 0, 0, .4, head); void beak; box(.12, .3, .45, M('#e8352e'), 0, .45, 0, head); box(.15, .25, .1, M('#e8352e'), 0, -.25, .32, head); for (const s of [-1, 1]) { box(.08, .12, .05, M('#111'), s * .22, .1, .3, head); box(.08, .7, .08, M('#f2a01c'), s * .25, .35, 0, g); } const tail = box(.7, .6, .2, wm, 0, 1.3, -.65, g); tail.rotation.x = -.5; return { obj: g, update(t) { const k = Math.max(0, Math.sin(t * 4)) ** 8; head.rotation.x = .9 * k; head.position.z = .5 + .2 * k; } }; },
  rooster(o = {}) { const p = PROPS.chicken({ color: o.color || '#8a3a1e' }); return p; },
  dog(o = {}) { const g = new THREE.Group(); const c = M(o.color || '#c8894a'); const body = rb(1.0, .9, 2.0, .3, c); body.position.y = 1.1; g.add(body); const head = new THREE.Group(); head.position.set(0, 1.8, 1.1); g.add(head); head.add(rb(.9, .8, .8, .25, c)); box(.5, .35, .4, M('#e8c49a'), 0, -.15, .5, head); sph(.1, M('#111'), 0, 0, .72, head, 8); for (const s of [-1, 1]) { const e = rb(.22, .55, .3, .08, M('#8a5a2b')); e.position.set(s * .48, .1, -.05); e.rotation.z = s * .3; head.add(e); box(.1, .12, .05, M('#111'), s * .2, .15, .41, head); } const legs = []; for (const sx of [-.32, .32]) for (const sz of [-.7, .7]) { const l = box(.28, .8, .28, c, sx, .4, sz, g); legs.push(l); } const tail = box(.15, .15, .7, c, 0, 1.45, -1.2, g); tail.rotation.x = .6; return { obj: g, update(t) { tail.rotation.y = .6 * Math.sin(t * 14); head.rotation.z = .05 * Math.sin(t * 3); } }; },
  cat(o = {}) { const g = new THREE.Group(); const c = M(o.color || '#f28c1c'); const body = rb(.8, .7, 1.6, .25, c); body.position.y = .8; g.add(body); const head = new THREE.Group(); head.position.set(0, 1.3, .85); g.add(head); head.add(rb(.75, .65, .6, .2, c)); for (const s of [-1, 1]) { const e = mesh(new THREE.ConeGeometry(.16, .32, 4), c); e.position.set(s * .25, .42, 0); head.add(e); box(.1, .14, .05, M('#2a8a2a'), s * .16, .05, .31, head); } for (const sx of [-.25, .25]) for (const sz of [-.55, .55]) box(.2, .5, .2, c, sx, .25, sz, g); const tail = box(.12, .12, .9, c, 0, 1.2, -1.0, g); tail.rotation.x = -.8; return { obj: g, update(t) { tail.rotation.z = .4 * Math.sin(t * 3); } }; },
  tv(o = {}) { const g = new THREE.Group(); box(3, 1.9, .2, M('#111'), 0, 0, 0, g); const s = new THREE.Mesh(new THREE.PlaneGeometry(2.8, 1.7), emissive(o.color || '#3a6fd8', 1)); s.position.z = .11; g.add(s); return { obj: g }; },
  table(o = {}) { const g = new THREE.Group(); box(3.2, .2, 2, M(o.color || '#a0623a'), 0, 2.6, 0, g); for (const sx of [-1.4, 1.4]) for (const sz of [-.8, .8]) box(.16, 2.6, .16, M('#5a3a24'), sx, 1.3, sz, g); return { obj: g }; },
  chair(o = {}) { const g = new THREE.Group(); const wm = M(o.color || '#a0623a'); box(1.8, .16, 1.5, wm, 0, 1.3, 0, g); box(1.8, 1.6, .14, wm, 0, 2.3, -.75, g); for (const sx of [-.8, .8]) for (const sz of [-.65, .65]) box(.1, 1.3, .1, M('#3a3d44'), sx, .65, sz, g); return { obj: g }; },
  podium() { const l = new THREE.Group(); const wm = M('#a0623a'); box(2.6, 2.8, 1.1, wm, 0, 1.4, 0, l); const tp = box(2.9, .18, 1.5, wm, 0, 2.9, -.1, l); tp.rotation.x = -.18; return { obj: l }; },
  bed(o = {}) { const g = new THREE.Group(); box(3.6, 1.2, 6.6, M('#a0623a'), 0, .6, 0, g); box(3.4, .5, 6.2, M('#ffffff'), 0, 1.45, 0, g); const bl = rb(3.6, .3, 4.0, .12, M(o.color || '#3a5fd8')); bl.position.set(0, 1.78, 1.0); g.add(bl); return { obj: g }; },
  tree(o = {}) { const g = new THREE.Group(); cyl(.3, .4, 2.4, M('#6b4425'), 0, 1.2, 0, g, 8); for (let i = 0; i < 4; i++) sph(1.4, M(o.color || '#3f9e3a', { flatShading: true }), (i % 2 - .5) * 1.2, 3.6 + (i >> 1) * .9, (i % 3 - 1) * .6, g, 8); return { obj: g }; },
  rock() { const g = new THREE.Group(); const s = sph(1, M('#8d9097', { flatShading: true }), 0, .5, 0, g, 6); s.scale.set(1.2, .7, 1); return { obj: g }; },
  sword() { const g = new THREE.Group(); box(.12, 2.0, .04, M('#d9dde2', { metalness: .9, roughness: .2 }), 0, 1.2, 0, g); box(.6, .1, .12, M('#f2c230', { metalness: .7 }), 0, .2, 0, g); cyl(.06, .06, .4, M('#5a3216'), 0, 0, 0, g, 8); return { obj: g, hold: { pos: [0, -.1, .2], rot: [-1.57, 0, 0] } }; },
};
// Missing poster: aged paper with a drawn blocky portrait. o.skin / o.cap / o.shirt / o.number describe the kid,
// o.text the header (in-world print), o.pole = true mounts it on a wooden post (else it is flat, for walls).
PROPS.poster = (o = {}) => {
  const g = new THREE.Group(); const W = 1.6, H = 2.2;
  const p = textPlane(W, H, (c, w, h) => {
    const gr = c.createLinearGradient(0, 0, w, h); gr.addColorStop(0, '#efe3c2'); gr.addColorStop(1, '#d8c79c'); c.fillStyle = gr; c.fillRect(0, 0, w, h);
    let sd = 7; const r = () => (sd = (sd * 16807) % 2147483647) / 2147483647;
    for (let i = 0; i < 90; i++) { c.fillStyle = `rgba(120,90,40,${r() * .06})`; c.fillRect(r() * w, r() * h, 6 + r() * 30, 6 + r() * 30); }
    c.save(); c.translate(0, h * .02); fitText(c, [o.text || 'MISSING'], w, h * .18, { color: '#1a1a1a', maxSize: 70 }); c.restore();
    const px = w * .14, py = h * .2, pw = w * .72, ph = h * .5; c.fillStyle = '#9fc3e8'; c.fillRect(px, py, pw, ph); c.strokeStyle = '#1a1a1a'; c.lineWidth = 5; c.strokeRect(px, py, pw, ph);
    const cx = w / 2;
    c.fillStyle = o.shirt || '#e8432f'; c.fillRect(px + pw * .1, py + ph * .66, pw * .8, ph * .34);
    c.fillStyle = '#fff'; c.font = `900 ${Math.round(ph * .2)}px sans-serif`; c.textAlign = 'center'; c.textBaseline = 'middle'; c.fillText(String(o.number ?? 7), cx, py + ph * .84);
    const hw = pw * .46, hh = ph * .44, hx = cx - hw / 2, hy = py + ph * .2; c.fillStyle = o.skin || '#a8662f'; c.beginPath(); c.roundRect(hx, hy, hw, hh, 14); c.fill();
    c.fillStyle = o.cap || '#2b4fb8'; c.beginPath(); c.roundRect(hx - 4, hy - hh * .2, hw + 8, hh * .38, 10); c.fill(); c.fillRect(hx + hw * .4, hy + hh * .05, hw * .75, hh * .1);
    c.fillStyle = '#111'; for (const s of [-1, 1]) { c.beginPath(); c.arc(cx + s * hw * .18, hy + hh * .52, hw * .045, 0, 7); c.fill(); }
    c.strokeStyle = '#111'; c.lineWidth = 4; c.beginPath(); c.arc(cx, hy + hh * .66, hw * .16, .15 * Math.PI, .85 * Math.PI); c.stroke();
    c.fillStyle = 'rgba(30,30,30,.55)'; for (let i = 0; i < 3; i++) c.fillRect(w * .16, h * (.77 + i * .06), w * (.68 - i * .12), h * .02);
    c.fillStyle = 'rgba(160,40,30,.85)'; c.beginPath(); c.arc(w * .5, h * .035, w * .035, 0, 7); c.fill();
  }, { px: 420, emissiveI: o.glow ?? .18 });
  if (o.pole) { cyl(.12, .14, 4.4, M('#6b4425'), 0, 2.2, -.3, g, 10); p.position.set(0, 3.0, 0); } else p.position.set(0, H / 2, 0);
  g.add(p); return { obj: g };
};
// Giant phone with a live scrolling feed (for phone close-ups). o.speed = screens per second (negative scrolls backward),
// o.freeze = absolute time after which the feed stops, o.off = time the screen goes black.
PROPS.bigphone = (o = {}) => {
  const g = new THREE.Group(); const W = 3.2, H = 6.6;
  const body = rb(W, H, .32, .38, M('#141414', { roughness: .35 })); body.position.y = H / 2; g.add(body); // "at" is the phone's bottom edge
  const cw = 360, ch = 740; const cv = document.createElement('canvas'); cv.width = cw; cv.height = ch; const c = cv.getContext('2d');
  const tex = new THREE.CanvasTexture(cv); tex.colorSpace = THREE.SRGBColorSpace;
  const scr = new THREE.Mesh(new THREE.PlaneGeometry(W - .26, H - .3), new THREE.MeshStandardMaterial({ map: tex, emissive: '#ffffff', emissiveMap: tex, emissiveIntensity: o.glow ?? .95, roughness: .3 }));
  scr.position.set(0, H / 2, .17); g.add(scr);
  const PAL = [['#ff9ad5', '#ffe08a'], ['#8fd3ff', '#c7a6ff'], ['#9ef0b0', '#fff59a'], ['#ffb38a', '#ff7aa8'], ['#a6b8ff', '#9ff0ff'], ['#ffd36e', '#ff8f6e']];
  const card = (i, y) => {
    const p = PAL[((i % PAL.length) + PAL.length) % PAL.length]; const gr = c.createLinearGradient(0, y, 0, y + ch); gr.addColorStop(0, p[0]); gr.addColorStop(1, p[1]); c.fillStyle = gr; c.fillRect(0, y, cw, ch);
    c.fillStyle = 'rgba(255,255,255,.85)'; c.beginPath(); c.arc(cw * .72, y + ch * .2, 46, 0, 7); c.fill();               // sun
    c.fillStyle = 'rgba(255,255,255,.55)'; c.fillRect(0, y + ch * .62, cw, ch * .38);                                         // ground
    const fx = cw * .45, fy = y + ch * .56; const sk = ['#f5cd30', '#e9b98f', '#c58c5c'][((i % 3) + 3) % 3];                // tiny blocky creator
    c.fillStyle = '#2b4fb8'; c.fillRect(fx - 14, fy + 26, 28, 30); c.fillStyle = ['#e8352e', '#1fbf6a', '#8e44d6'][((i % 3) + 3) % 3]; c.fillRect(fx - 18, fy, 36, 28); c.fillStyle = sk; c.fillRect(fx - 12, fy - 24, 24, 22);
    c.fillStyle = 'rgba(255,255,255,.9)'; for (let k = 0; k < 4; k++) { c.beginPath(); c.arc(cw - 34, y + ch * (.48 + k * .09), 15, 0, 7); c.fill(); } // side buttons
    c.fillStyle = 'rgba(255,255,255,.85)'; c.fillRect(22, y + ch * .84, cw * .55, 12); c.fillRect(22, y + ch * .88, cw * .38, 10);
  };
  let last = null;
  const update = (t) => {
    if (o.off != null && t >= o.off) { if (last !== 'off') { c.fillStyle = '#05070c'; c.fillRect(0, 0, cw, ch); tex.needsUpdate = true; last = 'off'; } return; }
    const tt = o.freeze != null ? Math.min(t, o.freeze) : t; const sp = o.speed ?? .8;
    let s = tt * sp; const raw = s; s = s - Math.floor(s); const e = s < .35 ? 0 : (s - .35) / .65; const pos = Math.floor(raw) + e * e * (3 - 2 * e); // swipe, pause, swipe
    const k = Math.floor(pos), f = pos - k; const key = pos.toFixed(3); if (key === last) return; last = key;
    card(k, -f * ch); card(k + 1, (1 - f) * ch);
    c.fillStyle = 'rgba(0,0,0,.25)'; c.fillRect(cw * .3, 10, cw * .4, 18); tex.needsUpdate = true;
  };
  update(0); return { obj: g, update };
};
// Router worn on a head (or standing alone): white box with antennas and blinking lights.
PROPS.router = () => {
  const g = new THREE.Group(); box(2.2, .5, 1.4, M('#f2f2f2', { roughness: .4 }), 0, .25, 0, g);
  for (const x of [-.8, -.3, .3, .8]) { const a = cyl(.06, .06, 1.4, M('#222'), x, 1.15, -.5, g, 8); a.rotation.x = -.12; }
  for (let i = 0; i < 4; i++) { const l = new THREE.Mesh(new THREE.PlaneGeometry(.12, .08), emissive('#3cff7a', 2)); l.position.set(-.6 + i * .3, .3, .71); g.add(l); }
  return { obj: g };
};
// School bus: front faces +x (use yaw), windows down both sides.
PROPS.bus = () => {
  const g = new THREE.Group(); const y = M('#f2b81c', { roughness: .45 });
  const body = rb(11, 3.4, 3.2, .35, y); body.position.y = 2.4; g.add(body);
  const hood = rb(1.8, 1.8, 3.0, .25, y); hood.position.set(6.1, 1.6, 0); g.add(hood);
  box(11.02, .25, 3.22, M('#1b1b1b'), 0, 2.0, 0, g);
  for (const s of [-1, 1]) for (let i = 0; i < 6; i++) { const w = new THREE.Mesh(new THREE.PlaneGeometry(1.3, 1.0), M('#9fd0ff', { roughness: .1, metalness: .3 })); w.position.set(-4.4 + i * 1.6, 3.2, s * 1.61); if (s < 0) w.rotation.y = Math.PI; g.add(w); }
  for (const x of [-3.6, 3.6]) for (const s of [-1, 1]) { const w = cyl(.75, .75, .5, M('#1c1c1c'), x, .75, s * 1.55, g, 18); w.rotation.x = Math.PI / 2; }
  return { obj: g };
};

// ---- v2.0 Cinema 3D Props (Vox, Box, Sticker, Noir, Mythology, Arcade, Science, Stickman, Blender GLB)
PROPS.giant_numeral = (o = {}) => {
  const g = new THREE.Group();
  const txt = String(o.text || '1925');
  const col = o.color || '#ec6624';
  const bg = o.bg || '#181614';
  const W = o.width || Math.max(5.5, txt.length * 1.6), H = o.height || 4.2, D = o.depth || .55;
  const slab = rb(W, H, D, .12, M(bg, { roughness: .45 })); slab.position.y = H / 2; g.add(slab);
  const face = textPlane(W - .18, H - .18, (c, w, h) => {
    c.fillStyle = o.faceBg || bg; c.fillRect(0, 0, w, h);
    c.strokeStyle = col; c.lineWidth = 14; c.strokeRect(10, 10, w - 20, h - 20);
    fitText(c, [txt], w, h * .82, { color: col, maxSize: 220 });
  }, { px: 480, emissiveI: o.glow ?? .35 });
  face.position.set(0, H / 2, D / 2 + .02); g.add(face);
  const back = face.clone(); back.rotation.y = Math.PI; back.position.z = -D / 2 - .02; g.add(back);
  return { obj: g, update(t) { g.position.y += Math.sin(t * 2.2) * .001; } };
};

PROPS.color_orb = (o = {}) => {
  const g = new THREE.Group();
  const r = o.radius || 3.4;
  const col = o.color || '#ec6624';
  const mat = new THREE.MeshStandardMaterial({ color: col, emissive: col, emissiveIntensity: o.glow ?? .22, roughness: .55 });
  const s = sph(r, mat, 0, r + (o.lift ?? .6), 0, g, 32);
  s.castShadow = false;
  return { obj: g, update(t) { s.position.y = r + (o.lift ?? .6) + Math.sin(t * 1.8) * .18; } };
};

PROPS.bar_chart_3d = (o = {}) => {
  const g = new THREE.Group();
  const vals = Array.isArray(o.values) && o.values.length ? o.values : [0.35, 0.58, 0.78, 1.0];
  const labels = Array.isArray(o.labels) ? o.labels : vals.map((_, i) => `Q${i + 1}`);
  const col = o.color || '#4f46e5', hi = o.highlight || '#facc15';
  const baseW = vals.length * 1.55 + 1.2;
  const base = rb(baseW, .28, 2.2, .08, M('#1e2230', { roughness: .35, metalness: .3 }));
  base.position.y = .14; g.add(base);
  const bars = [];
  vals.forEach((v, i) => {
    const isMax = i === vals.length - 1;
    const h = Math.max(.4, v * 4.4);
    const x = -((vals.length - 1) * 1.45) / 2 + i * 1.45;
    const mat = new THREE.MeshStandardMaterial({ color: isMax ? hi : col, emissive: isMax ? hi : col, emissiveIntensity: isMax ? .45 : .18, roughness: .32, metalness: .2 });
    const b = rb(.95, 1, .95, .08, mat);
    b.position.set(x, .28 + h / 2, 0); b.scale.y = h; g.add(b);
    bars.push({ b, h, delay: i * .12 });
    const lb = textPlane(1.2, .55, (c, w, h2) => {
      c.fillStyle = '#111420'; c.fillRect(0, 0, w, h2);
      fitText(c, [String(labels[i] || '')], w, h2, { color: isMax ? hi : '#ffffff', maxSize: 70 });
    }, { px: 160, emissiveI: .5 });
    lb.position.set(x, .55, 1.12); g.add(lb);
  });
  return {
    obj: g,
    update(t) {
      bars.forEach(({ b, h, delay }) => {
        const k = Math.min(1, Math.max(.05, (t - delay) * 1.8));
        const ek = 1 - Math.pow(1 - k, 3);
        const curH = h * ek;
        b.scale.y = curH;
        b.position.y = .28 + curH / 2;
      });
    },
  };
};

PROPS.glass_card_3d = (o = {}) => {
  const g = new THREE.Group();
  const W = o.width || 4.8, H = o.height || 3.0;
  const accent = o.color || '#4f46e5';
  const frame = rb(W + .16, H + .16, .22, .12, M('#181c2c', { roughness: .22, metalness: .65 }));
  frame.position.y = H / 2 + 1.2; g.add(frame);
  const strip = box(W - .2, .14, .26, emissive(accent, 1.8), 0, H + 1.12, .02, g); void strip;
  const p = textPlane(W, H, (c, w, h) => {
    const gr = c.createLinearGradient(0, 0, w, h);
    gr.addColorStop(0, '#131726'); gr.addColorStop(1, '#1d243a');
    c.fillStyle = gr; c.fillRect(0, 0, w, h);
    c.strokeStyle = accent; c.lineWidth = 8; c.strokeRect(8, 8, w - 16, h - 16);
    fitText(c, [String(o.stat || o.text || '+340%')], w, h * .52, { color: o.statColor || '#facc15', maxSize: 160 });
    if (o.label) {
      c.save(); c.translate(0, h * .58);
      fitText(c, [String(o.label)], w, h * .3, { color: '#e2e8f0', maxSize: 56 });
      c.restore();
    }
  }, { px: 420, emissiveI: .85 });
  p.position.set(0, H / 2 + 1.2, .13); g.add(p);
  return { obj: g, update(t) { g.rotation.y = Math.sin(t * 1.4) * .08; frame.position.y = H / 2 + 1.2 + Math.sin(t * 2) * .12; p.position.y = frame.position.y; } };
};

PROPS.evidence_board_3d = (o = {}) => {
  const g = new THREE.Group();
  box(7.4, 4.6, .25, M('#5c3a21', { roughness: .7 }), 0, 3.2, 0, g);
  box(6.9, 4.1, .28, M('#b88b5a', { roughness: .95 }), 0, 3.2, .02, g);
  const pts = [[-2.2, 4.1], [0.1, 4.3], [2.1, 3.7], [-1.3, 2.2], [1.4, 2.0]];
  const labels = o.clues || ['SUSPECT', '03:14 AM', 'ALIBI?', 'KEY', 'MOTIVE'];
  pts.forEach(([x, y], i) => {
    const card = textPlane(1.45, 1.55, (c, w, h) => {
      c.fillStyle = '#f3eee2'; c.fillRect(0, 0, w, h);
      c.fillStyle = '#20242c'; c.fillRect(14, 14, w - 28, h * .65);
      fitText(c, [labels[i % labels.length]], w, h * .25, { color: '#1a1a1a', maxSize: 38 });
    }, { px: 200, emissiveI: .15 });
    card.position.set(x, y, .18); card.rotation.z = ((i % 3) - 1) * .09; g.add(card);
    sph(.1, emissive('#d7263d', 1.4), x, y + .65, .24, g, 10);
  });
  const yarnM = emissive('#d7263d', 1.2);
  for (let i = 0; i < pts.length - 1; i++) {
    const a = new THREE.Vector3(pts[i][0], pts[i][1] + .65, .22);
    const b = new THREE.Vector3(pts[i + 1][0], pts[i + 1][1] + .65, .22);
    const d = a.distanceTo(b);
    const seg = cyl(.025, .025, d, yarnM, (a.x + b.x) / 2, (a.y + b.y) / 2, .22, g, 6);
    seg.rotation.z = Math.atan2(b.y - a.y, b.x - a.x) - Math.PI / 2;
  }
  return { obj: g };
};

PROPS.sacred_chakra = (o = {}) => {
  const g = new THREE.Group();
  const r = o.radius || 2.4;
  const gold = new THREE.MeshStandardMaterial({ color: '#ffd700', emissive: '#ff9900', emissiveIntensity: 2.0, metalness: .85, roughness: .2 });
  const ring = new THREE.Group(); ring.position.y = r + 1.2; g.add(ring);
  const t1 = mesh(new THREE.TorusGeometry(r, .12, 12, 40), gold, false, false); ring.add(t1);
  const t2 = mesh(new THREE.TorusGeometry(r * .58, .08, 10, 32), gold, false, false); ring.add(t2);
  sph(.36, emissive('#fff2a6', 3.0), 0, 0, 0, ring, 14);
  for (let i = 0; i < 12; i++) {
    const a = (i / 12) * Math.PI * 2;
    const sp = cyl(.05, .08, r * 2.15, gold, 0, 0, 0, ring, 6);
    sp.rotation.z = a;
    const blade = mesh(new THREE.ConeGeometry(.22, .65, 4), gold, false, false);
    blade.position.set(Math.cos(a) * (r + .32), Math.sin(a) * (r + .32), 0);
    blade.rotation.z = a - Math.PI / 2;
    ring.add(blade);
  }
  return { obj: g, update(t) { ring.rotation.z = -t * (o.speed ?? 2.2); } };
};

PROPS.divine_lotus = (o = {}) => {
  const g = new THREE.Group();
  const pink = new THREE.MeshStandardMaterial({ color: o.color || '#ff7aa2', emissive: '#ff4d88', emissiveIntensity: .35, roughness: .4 });
  const inner = new THREE.MeshStandardMaterial({ color: '#ffd166', emissive: '#ffae00', emissiveIntensity: 1.2, roughness: .3 });
  sph(.45, inner, 0, .42, 0, g, 14);
  for (let ring = 0; ring < 2; ring++) {
    const count = ring === 0 ? 8 : 10;
    const tilt = ring === 0 ? .55 : 1.05;
    const dist = ring === 0 ? .65 : 1.1;
    for (let i = 0; i < count; i++) {
      const a = (i / count) * Math.PI * 2 + ring * .3;
      const p = new THREE.Group(); p.rotation.y = a; g.add(p);
      const pet = mesh(new THREE.SphereGeometry(.42, 12, 10), pink);
      pet.scale.set(.62, 1.45, .28); pet.position.set(0, .55, dist); pet.rotation.x = tilt;
      p.add(pet);
    }
  }
  return { obj: g, update(t) { g.rotation.y = t * .35; g.position.y += Math.sin(t * 2) * .0005; } };
};

PROPS.diya_lamp = () => {
  const g = new THREE.Group();
  const brass = M('#d49b27', { metalness: .8, roughness: .28 });
  cyl(.75, .42, .45, brass, 0, .24, 0, g, 18);
  const flame = mesh(new THREE.ConeGeometry(.18, .62, 10), emissive('#ffaa00', 3.2), false, false);
  flame.position.set(0, .72, .35); g.add(flame);
  const pt = new THREE.PointLight('#ff9e2c', 16, 14, 1.6); pt.position.set(0, 1.0, .35); g.add(pt);
  return { obj: g, update(t) { const f = 1 + .14 * Math.sin(t * 22) + .08 * Math.cos(t * 37); flame.scale.set(1, f, 1); pt.intensity = 14 + 4 * f; } };
};

PROPS.voxel_coin = () => {
  const g = new THREE.Group();
  const gold = new THREE.MeshStandardMaterial({ color: '#ffd700', emissive: '#ffaa00', emissiveIntensity: .85, metalness: .6, roughness: .25 });
  const c = new THREE.Group(); c.position.y = 1.6; g.add(c);
  box(1.5, 1.8, .35, gold, 0, 0, 0, c);
  box(.45, 1.0, .42, emissive('#fff6a0', 1.4), 0, 0, 0, c);
  return { obj: g, update(t) { c.rotation.y = t * 3.2; c.position.y = 1.6 + Math.sin(t * 3.5) * .25; } };
};

PROPS.voxel_heart = () => {
  const g = new THREE.Group();
  const red = new THREE.MeshStandardMaterial({ color: '#ff2e63', emissive: '#ff2e63', emissiveIntensity: 1.0, roughness: .3 });
  const h = new THREE.Group(); h.position.y = 1.7; g.add(h);
  const pts = [[-1, 1], [1, 1], [-1.5, .5], [-.5, .5], [.5, .5], [1.5, .5], [-1, 0], [0, 0], [1, 0], [-.5, -.5], [.5, -.5], [0, -1]];
  pts.forEach(([x, y]) => box(.52, .52, .45, red, x * .52, y * .52, 0, h));
  return { obj: g, update(t) { const s = 1 + .12 * Math.sin(t * 6); h.scale.setScalar(s); h.rotation.y = Math.sin(t * 2) * .35; } };
};

PROPS.comic_word_3d = (o = {}) => {
  const g = new THREE.Group();
  const txt = String(o.text || 'BOOM!').toUpperCase();
  const W = o.width || 4.6, H = o.height || 2.1;
  // White vinyl die-cut back + red 3D bevel + yellow pop face
  const back = rb(W + .5, H + .5, .28, .25, M('#ffffff', { roughness: .2 })); back.position.set(0, 2.2, -.18); g.add(back);
  const bevel = rb(W + .12, H + .12, .36, .16, M(o.bevel || '#e63946', { roughness: .3 })); bevel.position.set(0, 2.2, 0); g.add(bevel);
  const face = textPlane(W, H, (c, w, h) => {
    c.fillStyle = o.bg || '#ffb703'; c.fillRect(0, 0, w, h);
    c.strokeStyle = '#141416'; c.lineWidth = 14; c.strokeRect(8, 8, w - 16, h - 16);
    fitText(c, [txt], w, h * .82, { color: o.color || '#141416', maxSize: 160 });
  }, { px: 360, emissiveI: .3 });
  face.position.set(0, 2.2, .2); g.add(face);
  return { obj: g, update(t) { const s = 1 + .04 * Math.sin(t * 7); g.scale.setScalar((o.scale || 1) * s); g.rotation.z = Math.sin(t * 3) * .05; } };
};

PROPS.dna_helix = () => {
  const g = new THREE.Group();
  const h = new THREE.Group(); g.add(h);
  const c1 = emissive('#00d2ff', 1.4), c2 = emissive('#ff4d6d', 1.4), barM = M('#e2e8f0', { roughness: .3 });
  for (let i = 0; i < 16; i++) {
    const y = .4 + i * .34, a = i * .55, r = 1.1;
    const x1 = Math.cos(a) * r, z1 = Math.sin(a) * r;
    sph(.16, c1, x1, y, z1, h, 10);
    sph(.16, c2, -x1, y, -z1, h, 10);
    const bar = cyl(.045, .045, r * 2, barM, 0, y, 0, h, 6);
    bar.rotation.z = Math.PI / 2; bar.rotation.y = -a;
  }
  return { obj: g, update(t) { h.rotation.y = t * 1.4; } };
};

PROPS.brain_3d = () => {
  const g = new THREE.Group();
  const b = new THREE.Group(); b.position.y = 2.4; g.add(b);
  const bm = new THREE.MeshStandardMaterial({ color: '#ff8fab', emissive: '#ff4d6d', emissiveIntensity: .38, roughness: .42 });
  for (const s of [-1, 1]) {
    const hemi = sph(1.15, bm, s * .65, 0, 0, b, 20); hemi.scale.set(.85, .95, 1.25);
    sph(.72, bm, s * .55, -.45, -.55, b, 14);
  }
  const sparks = [];
  for (let i = 0; i < 6; i++) {
    const a = (i / 6) * Math.PI * 2;
    sparks.push(sph(.11, emissive('#00f5d4', 2.6), Math.cos(a) * 1.35, Math.sin(a * 2) * .6, Math.sin(a) * 1.35, b, 8));
  }
  return { obj: g, update(t) { b.rotation.y = t * .9; b.position.y = 2.4 + Math.sin(t * 2.5) * .18; sparks.forEach((sp, i) => sp.scale.setScalar(.7 + .5 * Math.sin(t * 8 + i))); } };
};

PROPS.signpost_3d = (o = {}) => {
  const g = new THREE.Group();
  const wm = M('#7c4d2b', { roughness: .85 });
  cyl(.14, .18, 4.6, wm, 0, 2.3, 0, g, 10);
  const mkBoard = (y, txt, rotY, col) => {
    const p = textPlane(2.8, .72, (c, w, h) => {
      c.fillStyle = col; c.fillRect(0, 0, w, h);
      c.strokeStyle = '#181614'; c.lineWidth = 10; c.strokeRect(5, 5, w - 10, h - 10);
      fitText(c, [txt], w, h * .8, { color: '#181614', maxSize: 64 });
    }, { px: 220 });
    p.position.set(0, y, .18); p.rotation.y = rotY; g.add(p);
  };
  mkBoard(3.8, o.left || 'EASY WAY', -.22, '#f5f0e2');
  mkBoard(2.85, o.right || 'HARD TRUTH', .25, '#f0af0f');
  return { obj: g };
};

// ---- v3.0 COMPETITOR-GRADE 3D STORYTELLING PROPS (Zack D. Anatomy, Psychology, Fern/Hoog Documentary, Movie Explain)
PROPS.heart_3d = () => {
  const g = new THREE.Group();
  const h = new THREE.Group(); h.position.y = 2.6; g.add(h);
  const muscleM = new THREE.MeshStandardMaterial({ color: '#c81d3d', emissive: '#880d25', emissiveIntensity: .45, roughness: .28, metalness: .08 });
  const veinM = new THREE.MeshStandardMaterial({ color: '#2563eb', emissive: '#1d4ed8', emissiveIntensity: .45, roughness: .35 });
  const artM = new THREE.MeshStandardMaterial({ color: '#ef4444', emissive: '#dc2626', emissiveIntensity: .65, roughness: .25 });
  const mainL = sph(1.05, muscleM, -.32, 0, 0, h, 24); mainL.scale.set(.85, 1.25, .85);
  const mainR = sph(.92, muscleM, .38, .12, .05, h, 22); mainR.scale.set(.88, 1.15, .85);
  const apex = mesh(new THREE.ConeGeometry(.78, 1.3, 18), muscleM); apex.rotation.z = Math.PI - .25; apex.position.set(-.18, -.92, .02); h.add(apex);
  // Aortic arch + branches + vena cava
  const aorta = mesh(new THREE.TorusGeometry(.55, .2, 12, 24, Math.PI * 1.15), artM); aorta.position.set(.05, 1.15, 0); h.add(aorta);
  for (const bx of [-.25, .05, .32]) cyl(.09, .1, .52, artM, bx, 1.82, 0, h, 10);
  cyl(.18, .22, 1.35, veinM, .72, .85, -.15, h, 12);
  // Glowing coronary pulse vessels wrapped around surface
  const cor = mesh(new THREE.TorusGeometry(.88, .05, 8, 28, Math.PI * 1.3), emissive('#ff4d6d', 2.0), false, false);
  cor.rotation.set(.4, .2, .5); h.add(cor);
  return {
    obj: g,
    update(t) {
      // Authentic double-beat lub-dub cardiac pulse (72 BPM)
      const ph = (t * 1.2) % 1;
      const beat = Math.exp(-Math.pow((ph - .15) / .055, 2)) * .16 + Math.exp(-Math.pow((ph - .34) / .06, 2)) * .10;
      h.scale.setScalar(1 + beat);
      h.rotation.y = Math.sin(t * .8) * .35;
    },
  };
};

PROPS.lungs_3d = () => {
  const g = new THREE.Group();
  const root = new THREE.Group(); root.position.y = 2.6; g.add(root);
  const lungM = new THREE.MeshStandardMaterial({ color: '#fb7185', emissive: '#e11d48', emissiveIntensity: .32, transparent: true, opacity: .82, roughness: .35 });
  const trachM = M('#e2e8f0', { roughness: .45 });
  cyl(.24, .24, 1.6, trachM, 0, 1.5, 0, root, 14);
  for (let i = 0; i < 6; i++) {
    const ring = mesh(new THREE.TorusGeometry(.27, .04, 8, 18), trachM);
    ring.rotation.x = Math.PI / 2; ring.position.y = .88 + i * .22; root.add(ring);
  }
  const lobes = [];
  for (const s of [-1, 1]) {
    const lobe = new THREE.Group(); lobe.position.set(s * .95, -.1, 0); root.add(lobe);
    const body = sph(1.0, lungM, 0, 0, 0, lobe, 22); body.scale.set(.78, 1.48, .75);
    const glow = sph(.65, emissive('#38bdf8', 1.4), 0, .1, 0, lobe, 14); glow.scale.set(.6, 1.2, .6);
    lobes.push(lobe);
  }
  return {
    obj: g,
    update(t) {
      const br = 1 + .11 * Math.sin(t * 2.4);
      lobes.forEach(l => l.scale.set(br, 1 + .05 * Math.sin(t * 2.4), br));
      root.rotation.y = Math.sin(t * .6) * .25;
    },
  };
};

PROPS.synapse_3d = () => {
  const g = new THREE.Group();
  const root = new THREE.Group(); root.position.y = 2.8; g.add(root);
  const neuM = new THREE.MeshStandardMaterial({ color: '#38bdf8', emissive: '#0284c7', emissiveIntensity: .95, roughness: .25 });
  const recM = new THREE.MeshStandardMaterial({ color: '#a855f7', emissive: '#7c3aed', emissiveIntensity: .95, roughness: .25 });
  // Left presynaptic axon bulb + right postsynaptic dendrite bulb
  const left = sph(.92, neuM, -1.7, 0, 0, root, 20); left.scale.set(1.25, .85, .85);
  cyl(.32, .45, 2.2, neuM, -3.1, 0, 0, root, 12).rotation.z = Math.PI / 2;
  const right = sph(.92, recM, 1.7, 0, 0, root, 20); right.scale.set(1.25, .85, .85);
  cyl(.45, .32, 2.2, recM, 3.1, 0, 0, root, 12).rotation.z = Math.PI / 2;
  // Animated neurotransmitter dopamine spheres crossing the synaptic cleft!
  const orbs = [];
  for (let i = 0; i < 12; i++) {
    const ob = sph(.14, emissive(i % 2 ? '#facc15' : '#00f5d4', 2.8), 0, 0, 0, root, 10);
    orbs.push({ m: ob, ph: i / 12, y: ((i % 5) - 2) * .28, z: ((i % 3) - 1) * .28 });
  }
  return {
    obj: g,
    update(t) {
      root.rotation.y = Math.sin(t * .7) * .22;
      orbs.forEach(o => {
        const u = (t * .85 + o.ph) % 1;
        o.m.position.set(-0.7 + u * 1.4, o.y + Math.sin(u * Math.PI * 2 + o.ph * 6) * .16, o.z);
        o.m.scale.setScalar(.6 + .6 * Math.sin(u * Math.PI));
      });
    },
  };
};

PROPS.globe_3d = (o = {}) => {
  const g = new THREE.Group();
  const root = new THREE.Group(); root.position.y = 2.6; g.add(root);
  const R = o.radius || 1.65;
  const mapTex = canvasTex(512, 256, (c, w, h) => {
    c.fillStyle = '#0f294a'; c.fillRect(0, 0, w, h);
    // Clean Fern/Hoog stylized continents + lat/long grid
    c.strokeStyle = 'rgba(56, 189, 248, 0.28)'; c.lineWidth = 1.5;
    for (let x = 0; x < w; x += 32) { c.beginPath(); c.moveTo(x, 0); c.lineTo(x, h); c.stroke(); }
    for (let y = 0; y < h; y += 32) { c.beginPath(); c.moveTo(0, y); c.lineTo(w, y); c.stroke(); }
    c.fillStyle = '#d9c59a';
    const blobs = [[110, 85, 58, 36], [148, 165, 36, 48], [260, 78, 48, 30], [272, 148, 42, 46], [365, 92, 68, 42], [418, 178, 34, 24]];
    blobs.forEach(([x, y, rx, ry]) => { c.beginPath(); c.ellipse(x, y, rx, ry, 0.2, 0, Math.PI * 2); c.fill(); });
    // Highlight beacons
    c.fillStyle = '#ff3b30';
    for (const [x, y] of [[120, 80], [265, 80], [360, 100], [410, 175]]) { c.beginPath(); c.arc(x, y, 6, 0, Math.PI * 2); c.fill(); }
  });
  const earth = sph(R, new THREE.MeshStandardMaterial({ map: mapTex, roughness: .45, metalness: .15 }), 0, 0, 0, root, 32);
  // Atmosphere rim + orbital trade trajectory rings
  const atmo = sph(R * 1.07, new THREE.MeshBasicMaterial({ color: '#38bdf8', transparent: true, opacity: .16, side: THREE.BackSide }), 0, 0, 0, root, 24);
  atmo.castShadow = false;
  const ring1 = mesh(new THREE.TorusGeometry(R * 1.25, .045, 8, 48), emissive('#facc15', 2.2), false, false); ring1.rotation.set(.9, .3, 0); root.add(ring1);
  const ring2 = mesh(new THREE.TorusGeometry(R * 1.38, .035, 8, 48), emissive('#38bdf8', 2.2), false, false); ring2.rotation.set(-.6, .8, .2); root.add(ring2);
  // Glowing map pins on surface
  for (const [lat, lon] of [[.5, .4], [.3, 2.2], [-.4, 3.8], [.6, 5.0]]) {
    const px = Math.cos(lat) * Math.cos(lon) * R, py = Math.sin(lat) * R, pz = Math.cos(lat) * Math.sin(lon) * R;
    sph(.12, emissive('#ff3b30', 2.8), px, py, pz, earth, 10);
  }
  return {
    obj: g,
    update(t) {
      earth.rotation.y = t * .65;
      ring1.rotation.z = t * .9;
      ring2.rotation.z = -t * .7;
    },
  };
};

PROPS.clapperboard_3d = (o = {}) => {
  const g = new THREE.Group();
  const root = new THREE.Group(); root.position.y = 2.2; g.add(root);
  const slateTex = canvasTex(320, 220, (c, w, h) => {
    c.fillStyle = '#14161c'; c.fillRect(0, 0, w, h);
    c.strokeStyle = '#ffffff'; c.lineWidth = 6; c.strokeRect(8, 8, w - 16, h - 16);
    c.fillStyle = '#facc15'; c.font = "900 32px 'BS Black'"; c.fillText(o.label || 'SCENE 01', 26, 64);
    c.fillStyle = '#e2e8f0'; c.font = "700 22px 'BS Bold'"; c.fillText('TAKE 01  •  3D STUDIO', 26, 118);
    c.fillStyle = '#38bdf8'; c.fillRect(26, 148, w - 52, 6);
    c.fillStyle = '#94a3b8'; c.font = "700 18px 'BS Bold'"; c.fillText('DIRECTOR: AI 3D', 26, 188);
  });
  box(2.8, 1.9, .18, M('#14161c'), 0, 0, 0, root);
  const face = mesh(new THREE.PlaneGeometry(2.7, 1.8), new THREE.MeshStandardMaterial({ map: slateTex, roughness: .4 }), false, false);
  face.position.z = .1; root.add(face);
  const stripeTex = canvasTex(256, 48, (c, w, h) => {
    c.fillStyle = '#14161c'; c.fillRect(0, 0, w, h);
    c.fillStyle = '#ffffff';
    for (let x = -40; x < w + 40; x += 48) { c.beginPath(); c.moveTo(x, h); c.lineTo(x + 22, h); c.lineTo(x + 42, 0); c.lineTo(x + 20, 0); c.fill(); }
  });
  const arm = new THREE.Group(); arm.position.set(-1.4, 1.05, 0); root.add(arm);
  box(2.8, .38, .2, new THREE.MeshStandardMaterial({ map: stripeTex, roughness: .35 }), 1.4, .18, 0, arm);
  return {
    obj: g,
    update(t) {
      const cyc = t % 2.4;
      arm.rotation.z = cyc < .3 ? (1 - cyc / .3) * .55 : (cyc > 1.8 ? ((cyc - 1.8) / .6) * .55 : 0);
      root.rotation.y = Math.sin(t * 1.1) * .25;
    },
  };
};

PROPS.clock_3d = () => {
  const g = new THREE.Group();
  const root = new THREE.Group(); root.position.y = 2.6; g.add(root);
  const goldM = M('#e6a825', { metalness: .8, roughness: .22 });
  const rim = mesh(new THREE.TorusGeometry(1.55, .18, 14, 42), goldM); root.add(rim);
  const dialTex = canvasTex(256, 256, (c, w, h) => {
    c.fillStyle = '#fcf8ec'; c.fillRect(0, 0, w, h);
    c.strokeStyle = '#18181b'; c.lineWidth = 6;
    for (let i = 0; i < 12; i++) {
      const a = (i / 12) * Math.PI * 2;
      c.beginPath(); c.moveTo(128 + Math.cos(a) * 92, 128 + Math.sin(a) * 92);
      c.lineTo(128 + Math.cos(a) * 112, 128 + Math.sin(a) * 112); c.stroke();
    }
  });
  const dial = mesh(new THREE.CylinderGeometry(1.48, 1.48, .22, 32), new THREE.MeshStandardMaterial({ map: dialTex, roughness: .4 }));
  dial.rotation.x = Math.PI / 2; root.add(dial);
  const minH = new THREE.Group(); minH.position.z = .16; root.add(minH);
  box(.1, 1.05, .05, M('#18181b'), 0, .45, 0, minH);
  const secH = new THREE.Group(); secH.position.z = .2; root.add(secH);
  box(.05, 1.25, .05, emissive('#ef4444', 1.6), 0, .52, 0, secH);
  return {
    obj: g,
    update(t) {
      secH.rotation.z = -t * 3.2;
      minH.rotation.z = -t * .45;
      root.position.y = 2.6 + Math.sin(t * 2.2) * .12;
    },
  };
};

PROPS.chess_king_3d = (o = {}) => {
  const g = new THREE.Group();
  const root = new THREE.Group(); g.add(root);
  const pts = [
    new THREE.Vector2(0, 0), new THREE.Vector2(1.1, 0), new THREE.Vector2(1.05, .28),
    new THREE.Vector2(.72, .55), new THREE.Vector2(.48, 1.4), new THREE.Vector2(.42, 2.35),
    new THREE.Vector2(.78, 2.55), new THREE.Vector2(.56, 2.75), new THREE.Vector2(.84, 3.45),
    new THREE.Vector2(.65, 3.65), new THREE.Vector2(0, 3.72),
  ];
  const kGeo = new THREE.LatheGeometry(pts, 28); kGeo.computeVertexNormals();
  const mat = new THREE.MeshStandardMaterial({ color: o.color || '#18181b', roughness: .22, metalness: .65 });
  const goldM = M('#f4b400', { metalness: .85, roughness: .2 });
  mesh(kGeo, mat);
  root.add(mesh(kGeo, mat));
  const collar = mesh(new THREE.TorusGeometry(.64, .1, 10, 24), goldM); collar.rotation.x = Math.PI / 2; collar.position.y = 2.58; root.add(collar);
  box(.18, .92, .18, goldM, 0, 4.12, 0, root);
  box(.68, .18, .18, goldM, 0, 4.24, 0, root);
  return {
    obj: g,
    update(t) { root.rotation.y = t * .75; root.position.y = Math.sin(t * 2) * .14; },
  };
};

PROPS.pill_capsule_3d = (o = {}) => {
  const g = new THREE.Group();
  const root = new THREE.Group(); root.position.y = 2.4; root.rotation.z = .55; g.add(root);
  const topM = new THREE.MeshStandardMaterial({ color: o.top || '#ef4444', roughness: .18, metalness: .1 });
  const botM = new THREE.MeshStandardMaterial({ color: o.bot || '#e0f2fe', emissive: '#38bdf8', emissiveIntensity: .35, transparent: true, opacity: .72, roughness: .15 });
  cyl(.55, .55, 1.1, topM, 0, .55, 0, root, 20);
  sph(.55, topM, 0, 1.1, 0, root, 20);
  cyl(.54, .54, 1.1, botM, 0, -.55, 0, root, 20);
  sph(.54, botM, 0, -1.1, 0, root, 20);
  // Glowing active micro-granules inside translucent lower half
  for (let i = 0; i < 9; i++) {
    sph(.11, emissive('#facc15', 2.4), Math.cos(i * 1.4) * .25, -.35 - (i * .09), Math.sin(i * 1.4) * .25, root, 8);
  }
  return {
    obj: g,
    update(t) { root.rotation.y = t * 1.5; root.position.y = 2.4 + Math.sin(t * 3) * .22; },
  };
};

// ---- v4.0 CINEMA STORY-ACTION 3D PROPS (Naval Cannon w/ Recoil + Flying Shot, Glowing Furnace, Pouring Cauldron, Giant Tidal Wave)
PROPS.cannon_3d = (o = {}) => {
  const g = new THREE.Group();
  const woodM = celMat({ map: planksHD(), color: '#c4834b' });
  const ironM = celMat({ color: '#3b4252' });
  const wheelM = celMat({ color: '#5c3c24' });
  // Wooden wheeled carriage
  box(1.5, .75, 2.3, woodM, 0, .75, 0, g);
  for (const sx of [-.85, .85]) for (const sz of [-.75, .75]) {
    const wh = cyl(.45, .45, .22, wheelM, sx, .45, sz, g, 14); wh.rotation.z = Math.PI / 2;
  }
  const barrelGrp = new THREE.Group(); barrelGrp.position.set(0, 1.38, .1); g.add(barrelGrp);
  const bar = cyl(.32, .48, 3.1, ironM, 0, 0, .5, barrelGrp, 16); bar.rotation.x = Math.PI / 2;
  const ring = mesh(new THREE.TorusGeometry(.36, .08, 8, 18), ironM); ring.position.z = 2.02; barrelGrp.add(ring);
  // Glowing red-hot cannonball + muzzle flash orb when firing
  const ball = sph(.28, o.hot ? emissive('#ff5500', 2.8) : ironM, 0, 0, 2.2, barrelGrp, 14);
  const flash = sph(.9, emissive('#fde047', 3.0), 0, 0, 2.35, barrelGrp, 12); flash.layers.set(NOINK); flash.visible = false;
  const fireAt = o.fireAt ?? 1.1;
  return {
    obj: g,
    update(t, lt = t) {
      const dt = lt - fireAt;
      if (dt >= 0) {
        const rec = Math.exp(-dt * 9) * Math.sin(Math.min(dt * 18, Math.PI)) * -.85;
        barrelGrp.position.z = .1 + rec;
        ball.position.set(0, -.35 * dt * dt * 6, 2.2 + dt * 28);
        flash.visible = dt < .18;
        flash.scale.setScalar(1 + dt * 5);
      } else {
        barrelGrp.position.z = .1;
        ball.position.set(0, 0, 1.5);
        flash.visible = false;
      }
    },
  };
};

PROPS.furnace_3d = () => {
  const g = new THREE.Group();
  const brkM = celMat({ map: brickHD() });
  // Brick domed "HOT SHOT" furnace with glowing magma interior & red-hot cannonballs!
  box(4.8, 3.8, 3.6, brkM, 0, 1.9, 0, g);
  cyl(.65, .85, 3.2, brkM, 0, 5.2, -.4, g, 10);
  // Glowing furnace mouth + incandescent cannonballs (rich deep orange without whiteout bloom)
  const mouth = box(2.6, 1.8, .3, emissive('#d9480f', 1.05), 0, 1.65, 1.74, g); mouth.layers.set(NOINK);
  const balls = [];
  for (let i = -1; i <= 1; i++) {
    const b = sph(.34, emissive('#ff5400', 1.45), i * .72, 1.15, 1.88, g, 14); b.layers.set(NOINK); balls.push(b);
  }
  const sign = textPlane(3.6, .75, (c, w, h) => {
    c.fillStyle = '#f6ecd2'; c.fillRect(0, 0, w, h);
    c.strokeStyle = '#241726'; c.lineWidth = 12; c.strokeRect(6, 6, w - 12, h - 12);
    fitText(c, ['HOT SHOT'], w, h * .78, { color: '#c8321e', maxSize: 80 });
  }, { px: 220, emissiveI: .12 });
  sign.position.set(0, 3.25, 1.85); g.add(sign);
  const fireL = new THREE.PointLight('#ff6b1a', 24, 20, 1.5); fireL.position.set(0, 2.2, 3.5); g.add(fireL);
  return {
    obj: g,
    update(t) {
      const f = 1 + .15 * Math.sin(t * 22);
      fireL.intensity = 24 * f;
      balls.forEach((b, i) => { b.material.emissiveIntensity = 1.25 + .35 * Math.sin(t * 8 + i); });
    },
  };
};

PROPS.cauldron_3d = () => {
  const g = new THREE.Group();
  const root = new THREE.Group(); root.position.y = 1.6; g.add(root);
  const potM = celMat({ color: '#2b303c' });
  const oilM = emissive('#facc15', 1.8);
  sph(1.25, potM, 0, 0, 0, root, 18);
  const rim = mesh(new THREE.TorusGeometry(1.15, .16, 10, 24), potM); rim.rotation.x = Math.PI / 2; rim.position.y = .72; root.add(rim);
  const soup = mesh(new THREE.CylinderGeometry(1.08, 1.08, .12, 22), oilM); soup.position.y = .68; soup.layers.set(NOINK); root.add(soup);
  // Pouring golden oil stream arc
  const stream = cyl(.16, .28, 3.8, emissive('#fde047', 1.9), 1.4, -.9, 0, root, 10); stream.rotation.z = .35; stream.layers.set(NOINK);
  return {
    obj: g,
    update(t) {
      root.rotation.z = -.45 - .12 * Math.sin(t * 3.5);
      stream.scale.x = 1 + .15 * Math.sin(t * 14);
    },
  };
};

PROPS.giant_wave_3d = () => {
  const g = new THREE.Group();
  const waveM = celMat({ color: '#1b6fc2' });
  const foamM = celMat({ color: '#e8f7ff' });
  const root = new THREE.Group(); g.add(root);
  // Towering curling tidal wave crest built from curved ribs + foamy curling lip
  for (let i = -3; i <= 3; i++) {
    const x = i * 3.2;
    const h = 11.5 - Math.abs(i) * 1.1;
    const arch = mesh(new THREE.TorusGeometry(h * .55, 2.2, 10, 24, Math.PI * .78), waveM);
    arch.position.set(x, h * .45, 0); arch.rotation.y = Math.PI / 2; root.add(arch);
    const lip = sph(1.8, foamM, x, h * .85, 2.6, root, 12); lip.scale.set(1.4, .8, 1.1);
  }
  return {
    obj: g,
    update(t) {
      root.position.y = Math.sin(t * 2.2) * .65;
      root.rotation.x = Math.sin(t * 1.6) * .05;
    },
  };
};

// Painterly Anime Tree from codeframes-anime-scenes (15 species: oak, linden, poplar, birch, spread, gold, teal, pine, fir, autumn, rust, faded, lean, shrub, shrubDry)
const _animeTreeTex = new Map();
PROPS.anime_tree = (o = {}) => {
  const g = new THREE.Group();
  const spName = SPECIES[o.species] ? o.species : 'oak';
  const seed = o.seed ?? 1;
  const key = `${spName}:${seed}`;
  let tex = _animeTreeTex.get(key);
  if (!tex) {
    const cv = buildTree(SPECIES[spName], seed);
    tex = new THREE.CanvasTexture(cv);
    tex.colorSpace = THREE.SRGBColorSpace;
    _animeTreeTex.set(key, tex);
  }
  const h = o.height || 10.5;
  const w = h * (720 / 1280);
  const mat = new THREE.MeshStandardMaterial({ map: tex, transparent: true, alphaTest: 0.12, side: THREE.DoubleSide, roughness: 0.9 });
  const plane = new THREE.Mesh(new THREE.PlaneGeometry(w, h), mat);
  plane.position.y = h * 0.44;
  plane.castShadow = false; plane.receiveShadow = false;
  g.add(plane);
  return {
    obj: g,
    update(t) {
      plane.rotation.z = Math.sin(t * 1.4 + seed) * 0.032 + Math.sin(t * 3.1 + seed) * 0.012;
    },
  };
};

// Real Blender / blender-forge / sculta .glb model loader (zero CDN!)
PROPS.glb = (o = {}) => {
  const g = new THREE.Group();
  const holder = new THREE.Group();
  g.add(holder);
  let mixer = null;
  const rawUrl = o.url || o.path || '';
  const url = rawUrl.startsWith('/') || rawUrl.startsWith('http') ? rawUrl : `/project/${rawUrl}`;
  const ready = rawUrl
    ? loadGLB(THREE, url).then((res) => {
        const model = res.root || res.scene;
        if (model) {
          fitModelToStage(THREE, model, res.parts || {}, o.size || 3.4);
          holder.add(model);
          if (res.clips && res.clips.length) {
            mixer = new THREE.AnimationMixer(model);
            const clip = o.clip ? res.clips.find(c => c.name === o.clip) || res.clips[0] : res.clips[0];
            mixer.clipAction(clip).play();
          }
        }
      }).catch((err) => {
        // Fallback placeholder cube if GLB path is missing during preview
        const fb = rb(1.6, 1.6, 1.6, .15, M('#6366f1', { roughness: .35 })); fb.position.y = .8; holder.add(fb);
        console.warn('GLB prop load failed:', url, err);
      })
    : Promise.resolve();
  return {
    obj: g,
    ready,
    update(t) {
      if (mixer) mixer.setTime(t);
      if (o.spin) holder.rotation.y = t * (o.spin === true ? .9 : Number(o.spin));
      if (o.float) holder.position.y = Math.sin(t * 2.2) * (o.float === true ? .25 : Number(o.float));
    },
  };
};

export const PROP_NAMES = Object.keys(PROPS);
export function makeProp(type, o = {}) {
  const f = PROPS[type]; if (!f) return null;
  const p = f(o); p.obj.traverse(m => { if (m.isMesh) { m.castShadow = true; m.receiveShadow = true; } });
  if (o.scale && type !== 'comic_word_3d') p.obj.scale.setScalar(o.scale);
  return p;
}
