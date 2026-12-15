// Set library. Every set is built around the origin with "front" = +z (where the camera usually is).
// build(opts) returns { group, spots, interior, walkZone, crowd, setMood(mood) }.
// spots: { name: { pos:[x,y,z], yaw:deg, seat?:h, bed?:h } } — yaw 0 means facing +z (toward camera).
import * as THREE from 'three';
import { RoundedBoxGeometry } from 'three/addons/geometries/RoundedBoxGeometry.js';
import { M, mesh, box, cyl, sph, tex, rng, canvasTex, textPlane, fitText, emissive } from './util.js';
import { planksHD, brickHD, stoneHD, cobbleHD, roofHD, grassHD, facadeHD, waterHD, cloudHD, CLOUD_DAY, CLOUD_GOLD, repHD, celMat } from './paint-hd.js';
import { NOINK } from './ink-pass.js';

// ---------- shared pieces
const skyTex = {
  day: canvasTex(256, 256, (g, w, h) => { const gr = g.createLinearGradient(0, 0, 0, h); gr.addColorStop(0, '#2f7ff0'); gr.addColorStop(1, '#b8e0ff'); g.fillStyle = gr; g.fillRect(0, 0, w, h); g.fillStyle = 'rgba(255,255,255,.9)'; for (const [x, y, r] of [[60, 80, 26], [90, 74, 32], [120, 84, 24], [180, 150, 20], [205, 146, 26]]) { g.beginPath(); g.arc(x, y, r, 0, 7); g.fill(); } }),
  sunset: canvasTex(256, 256, (g, w, h) => { const gr = g.createLinearGradient(0, 0, 0, h); gr.addColorStop(0, '#6a4bb0'); gr.addColorStop(.6, '#ff8a5c'); gr.addColorStop(1, '#ffd27a'); g.fillStyle = gr; g.fillRect(0, 0, w, h); }),
  night: canvasTex(256, 256, (g, w, h) => { const gr = g.createLinearGradient(0, 0, 0, h); gr.addColorStop(0, '#050a1e'); gr.addColorStop(1, '#1b2a5c'); g.fillStyle = gr; g.fillRect(0, 0, w, h); const r = rng(3); g.fillStyle = '#fff'; for (let i = 0; i < 40; i++) g.fillRect(r() * w, r() * h * .8, 2, 2); g.fillStyle = '#f4f1d0'; g.beginPath(); g.arc(190, 60, 22, 0, 7); g.fill(); }),
};
function windowPane(w, h, parent, x, y, z, ry = 0) {
  const g = new THREE.Group(); g.position.set(x, y, z); g.rotation.y = ry; parent.add(g);
  const mat = new THREE.MeshStandardMaterial({ map: skyTex.day, emissive: '#ffffff', emissiveMap: skyTex.day, emissiveIntensity: .9 });
  const p = new THREE.Mesh(new THREE.PlaneGeometry(w, h), mat); g.add(p);
  const fm = M('#f4f4f4');
  box(w + .3, .18, .2, fm, 0, h / 2, .05, g); box(w + .3, .18, .2, fm, 0, -h / 2, .05, g); box(.18, h, .2, fm, -w / 2, 0, .05, g); box(.18, h, .2, fm, w / 2, 0, .05, g); box(.1, h, .12, fm, 0, 0, .05, g); box(w, .1, .12, fm, 0, 0, .05, g);
  box(w + .6, .14, .5, fm, 0, -h / 2 - .1, .2, g);
  g.traverse(m => { if (m.isMesh) m.castShadow = false; });
  return (mood) => { mat.map = mat.emissiveMap = skyTex[mood] || skyTex.day; mat.emissiveIntensity = mood === 'night' ? .7 : 1.0; mat.needsUpdate = true; };
}
function lampPost(parent, x, z, lights) {
  const g = new THREE.Group(); g.position.set(x, 0, z); parent.add(g);
  cyl(.09, .14, 4.6, M('#2b2d31', { metalness: .5, roughness: .4 }), 0, 2.3, 0, g, 10);
  const bm = new THREE.MeshStandardMaterial({ color: '#fff5d6', emissive: '#ffd27a', emissiveIntensity: .3 });
  for (const s of [-1, 1]) { box(1.0, .08, .08, M('#2b2d31'), s * .45, 4.5, 0, g); const b = sph(.26, bm, s * .9, 4.35, 0, g, 14); b.castShadow = false; }
  const L = new THREE.PointLight('#ffcf80', 0, 16, 1.6); L.position.set(0, 4.2, 0); g.add(L);
  lights.push({ L, bm });
}
function lampsMood(lights, mood) { for (const { L, bm } of lights) { L.intensity = mood === 'night' ? 30 : mood === 'sunset' ? 6 : 0; bm.emissiveIntensity = mood === 'night' ? 2.2 : mood === 'sunset' ? 1 : .3; } }
function pine(parent, x, z, s = 1) { const g = new THREE.Group(); g.position.set(x, 0, z); g.scale.setScalar(s); parent.add(g); cyl(.25, .35, 1.6, M('#6b4425'), 0, .8, 0, g, 8); for (let i = 0; i < 3; i++) { const c = mesh(new THREE.ConeGeometry(2.1 - i * .5, 2.4, 8), M('#2f7a3d', { flatShading: true })); c.position.y = 2.2 + i * 1.3; g.add(c); } return g; }
function palm(parent, x, z, s = 1, rot = 0) {
  const g = new THREE.Group(); g.position.set(x, 0, z); g.scale.setScalar(s); g.rotation.y = rot; parent.add(g);
  let y = 0, xo = 0; for (let i = 0; i < 6; i++) { const seg = cyl(.22, .28, 1.05, M('#8a6a45', { flatShading: true }), xo, y + .5, 0, g, 8); seg.rotation.z = -.06 * i; y += 1; xo += .07 * i; }
  for (let i = 0; i < 7; i++) { const lf = new THREE.Group(); lf.position.set(xo, y, 0); lf.rotation.y = i / 7 * Math.PI * 2; const a = box(.7, .06, 2.6, M('#3f9e3a', { flatShading: true }), 0, 0, 1.2, lf); a.rotation.x = .45; const b = box(.5, .05, 1.2, M('#368f33', { flatShading: true }), 0, -.75, 2.8, lf); b.rotation.x = .95; g.add(lf); }
  return g;
}
function roundTree(parent, x, z, s = 1, color = '#3f9e3a') { const g = new THREE.Group(); g.position.set(x, 0, z); g.scale.setScalar(s); parent.add(g); cyl(.3, .4, 2.4, M('#6b4425'), 0, 1.2, 0, g, 8); const r = rng(Math.round(x * 13 + z * 7)); for (let i = 0; i < 4; i++) sph(1.3 + r() * .5, M(color, { flatShading: true }), (r() - .5) * 1.6, 3.4 + r() * 1.2, (r() - .5) * 1.6, g, 8); return g; }
function bench(parent, x, z, yaw) { const g = new THREE.Group(); g.position.set(x, 0, z); g.rotation.y = yaw; parent.add(g); const wm = M('#ffffff', { map: tex('wood') }); box(2.8, .22, .9, wm, 0, .9, 0, g); box(2.8, .7, .16, wm, 0, 1.45, -.4, g); for (const s of [-1.2, 1.2]) box(.18, .9, .8, M('#3a3c40'), s, .45, 0, g); return g; }
function ground(parent, size, mat, y = 0) { const p = mesh(new THREE.PlaneGeometry(size, size), mat, false, true); p.rotation.x = -Math.PI / 2; p.position.y = y; parent.add(p); return p; }
function hills(parent, seed = 13) { const r = rng(seed); for (let i = 0; i < 9; i++) { const a = -Math.PI * .1 - r() * Math.PI * 1.2 + (i % 2) * Math.PI, d = 140 + r() * 80; const h = mesh(new THREE.SphereGeometry(1, 16, 10), M('#5d9a4a', { flatShading: true, roughness: 1 }), false, false); h.scale.set(40 + r() * 40, 12 + r() * 16, 40 + r() * 30); h.position.set(Math.cos(a) * d, -2, Math.sin(a) * d); parent.add(h); } }
function room(g, { w = 18, d = 14, h = 7, wall = '#ece0b0', low = '#2f6ed8', floor = 'planks', floorRep = 4, ceiling = true }) {
  const fl = mesh(new THREE.PlaneGeometry(w, d), M('#ffffff', { map: tex(floor, floorRep), roughness: .7 }), false, true); fl.rotation.x = -Math.PI / 2; g.add(fl);
  const up = M(wall, { roughness: .9 }), lo = M(low, { roughness: .8 });
  const wallAt = (W, x, z, ry) => { const u = mesh(new THREE.PlaneGeometry(W, h - 2), up, false, true); u.position.set(x, 2 + (h - 2) / 2, z); u.rotation.y = ry; g.add(u); const l = mesh(new THREE.PlaneGeometry(W, 2), lo, false, true); l.position.set(x, 1, z); l.rotation.y = ry; g.add(l); };
  wallAt(w, 0, -d / 2, 0); wallAt(d, -w / 2, 0, Math.PI / 2); wallAt(d, w / 2, 0, -Math.PI / 2);
  if (ceiling) { const c = mesh(new THREE.PlaneGeometry(w, d), M('#f0efe8'), false, false); c.rotation.x = Math.PI / 2; c.position.y = h; g.add(c); }
  return { up, lo };
}
function ceilingPanels(g, positions, y = 6.95) { const pm = new THREE.MeshStandardMaterial({ color: '#ffffff', emissive: '#ffffff', emissiveIntensity: 1.4 }); for (const [x, z] of positions) { const p = new THREE.Mesh(new THREE.BoxGeometry(2.6, .08, .6), pm); p.position.set(x, y, z); g.add(p); } return pm; }
function interiorLights(g, spots) { const ls = spots.map(([x, y, z]) => { const L = new THREE.PointLight('#fff4e0', 40, 40, 1.4); L.position.set(x, y, z); g.add(L); return L; }); return ls; }
function poster(g, x, y, z, ry, w, h, draw) { const p = textPlane(w, h, draw); p.position.set(x, y, z); p.rotation.y = ry; g.add(p); return p; }
function plant(g, x, z, s = 1) { const p = new THREE.Group(); p.position.set(x, 0, z); p.scale.setScalar(s); g.add(p); cyl(.5, .4, .9, M('#c0603a'), 0, .45, 0, p, 14); for (let i = 0; i < 6; i++) { const l = box(.3, 1.6, .08, M('#3f9e3a'), 0, 1.4, 0, p); l.rotation.set(Math.cos(i) * .5, i, Math.sin(i) * .5); } }
function desk(g, x, z, yaw = 0, { chair = true } = {}) { const d = new THREE.Group(); d.position.set(x, 0, z); d.rotation.y = yaw; g.add(d); const wm = M('#ffffff', { map: tex('wood') }), mm = M('#3a3d44', { metalness: .6, roughness: .35 }); box(2.4, .16, 1.4, wm, 0, 2.62, 1.45, d); for (const sx of [-1, 1]) box(.12, 2.6, .12, mm, sx * 1.05, 1.3, 1.45, d); if (chair) { box(1.8, .16, 1.5, wm, 0, 1.3, 0, d); box(1.8, 1.6, .14, wm, 0, 2.3, -.75, d); for (const sx of [-.8, .8]) for (const sz of [-.65, .65]) box(.1, 1.3, .1, mm, sx, .65, sz, d); } return d; }
function car(g, x, z, yaw, color) { const c = new THREE.Group(); c.position.set(x, 0, z); c.rotation.y = yaw; g.add(c); const bm = M(color, { roughness: .3, metalness: .2 }); const body = mesh(new RoundedBoxGeometry(5, 1.3, 2.4, 3, .3), bm); body.position.y = 1.15; c.add(body); const top = mesh(new RoundedBoxGeometry(2.8, 1.0, 2.2, 3, .3), M('#9fd0ff', { roughness: .1, metalness: .3 })); top.position.set(-.3, 2.2, 0); c.add(top); for (const sx of [-1.6, 1.6]) for (const sz of [-1.15, 1.15]) { const w = cyl(.55, .55, .4, M('#1c1c1c'), sx, .55, sz, c, 16); w.rotation.x = Math.PI / 2; } return c; }
function house(g, x, z, color, roof, seed) {
  // two-story Roblox-style house: gable roof + chimney, trims, framed windows with shutters, porch with steps and light
  const h = new THREE.Group(); h.position.set(x, 0, z); g.add(h); const r = rng(seed); const W = 7.5 + r() * 2, H = 6.4 + r() * 1.2, D = 6;
  const trim = M('#f8f9fa'), dark = M('#495057'), shut = M(['#1c7ed6', '#2f9e44', '#e03131', '#5f3dc4', '#f08c00'][Math.floor(r() * 5)]);
  box(W, H, D, M(color), 0, H / 2, 0, h); box(W + .1, .5, D + .1, M('#868e96'), 0, .25, 0, h);                         // walls + base band
  for (const sx of [-1, 1]) box(.25, H, .25, trim, sx * (W / 2), H / 2, D / 2, h);                                          // corner trims
  box(W + .2, .25, .2, trim, 0, H * .52, D / 2 + .02, h);                                                                    // floor line
  const rm = M(roof, { roughness: .7 }); const run = W / 2 + .6, rise = 2.6, len = Math.hypot(run, rise), ang = Math.atan2(rise, run);
  for (const sx of [-1, 1]) { const p = box(len, .3, D + 1.0, rm, sx * run / 2, H + rise / 2, 0, h); p.rotation.z = -sx * ang; }
  const gable = new THREE.Shape([new THREE.Vector2(-W / 2, 0), new THREE.Vector2(W / 2, 0), new THREE.Vector2(0, rise)]);
  for (const sz of [-1, 1]) { const gm = mesh(new THREE.ShapeGeometry(gable), M(color, { side: THREE.DoubleSide })); gm.position.set(0, H, sz * D / 2); h.add(gm); }
  box(.9, 2.2, .9, M('#a61e4d'), W * .25, H + rise * .7, -1, h); box(1.1, .2, 1.1, dark, W * .25, H + rise * .7 + 1.1, -1, h);  // chimney
  // door + porch
  const dx = -W / 4; box(1.7, 2.9, .12, trim, dx, 1.75, D / 2 + .03, h); box(1.3, 2.6, .14, M('#6b3a1e'), dx, 1.6, D / 2 + .05, h);
  sph(.08, M('#fcc419', { metalness: .8, roughness: .3 }), dx + .45, 1.6, D / 2 + .14, h, 8);
  box(2.4, .2, 1.2, M('#adb5bd'), dx, .3, D / 2 + .6, h); box(2.0, .2, .7, M('#ced4da'), dx, .1, D / 2 + 1.3, h);
  const pl = new THREE.Mesh(new THREE.BoxGeometry(.25, .35, .2), new THREE.MeshStandardMaterial({ color: '#fff3bf', emissive: '#ffd27a', emissiveIntensity: 0 })); pl.position.set(dx + 1.05, 2.9, D / 2 + .12); h.add(pl);
  const wins = [pl.material];
  const win = (wx, wy, w = 1.3, hh = 1.4, shutters = true) => {
    const wm = new THREE.MeshStandardMaterial({ color: '#bfe2ff', roughness: .15, metalness: .2, emissive: '#ffd27a', emissiveIntensity: 0 }); wins.push(wm);
    const pane = new THREE.Mesh(new THREE.PlaneGeometry(w, hh), wm); pane.position.set(wx, wy, D / 2 + .04); h.add(pane);
    box(w + .24, .14, .14, trim, wx, wy + hh / 2 + .05, D / 2 + .06, h); box(w + .36, .16, .3, trim, wx, wy - hh / 2 - .06, D / 2 + .12, h);   // head + sill
    for (const sx of [-1, 1]) box(.12, hh + .2, .14, trim, wx + sx * (w / 2 + .05), wy, D / 2 + .06, h);
    box(w, .07, .08, trim, wx, wy, D / 2 + .07, h); box(.07, hh, .08, trim, wx, wy, D / 2 + .07, h);                                       // cross bars
    if (shutters) for (const sx of [-1, 1]) box(.42, hh + .1, .1, shut, wx + sx * (w / 2 + .38), wy, D / 2 + .06, h);
  };
  const gy = H * .27 + .3, uy = H * .74;
  win(W / 4 - .1, gy); win(W / 4 + 1.9 > W / 2 - .6 ? W / 4 - .1 : W / 4 + 1.9, gy, 1.3, 1.4, false);
  for (const wx of [-W / 3.2, 0.2, W / 3.2]) win(wx, uy, 1.1, 1.2, wx !== 0.2);
  const fb = box(1.6, .35, .45, M('#8d5524'), W / 4 - .1, gy - .95, D / 2 + .3, h); void fb;
  for (let k = -1; k <= 1; k++) sph(.2, M(['#ff8787', '#ffd43b', '#f783ac'][k + 1], { flatShading: true }), W / 4 - .1 + k * .45, gy - .62, D / 2 + .3, h, 6);
  return wins;
}

// ---------- SETS
export const SETS = {
  plaza(opts = {}) {
    const g = new THREE.Group(); const lights = [];
    const ocean = mesh(new THREE.PlaneGeometry(3000, 3000), M('#2a74d8', { roughness: .15, metalness: .1 }), false, false); ocean.rotation.x = -Math.PI / 2; ocean.position.y = -1.2; g.add(ocean);
    const gr = mesh(new THREE.CircleGeometry(55, 64), M('#ffffff', { map: tex('asphalt', 14), roughness: .9 }), false, true); gr.rotation.x = -Math.PI / 2; g.add(gr);
    const sk = mesh(new THREE.CylinderGeometry(55, 60, 1.2, 64, 1, true), M('#6b8f4a', { roughness: 1 }), false, false); sk.position.y = -.6; g.add(sk);
    const ring = mesh(new THREE.RingGeometry(4.6, 6.6, 64), M('#ffffff', { map: tex('grass', 8), roughness: 1 }), false, true); ring.rotation.x = -Math.PI / 2; ring.position.y = .03; g.add(ring);
    const curb = mesh(new THREE.TorusGeometry(6.7, .18, 8, 64), M('#c9ccd2'), false, true); curb.rotation.x = Math.PI / 2; curb.position.y = .1; g.add(curb);
    { const r = rng(8); for (let i = 0; i < 14; i++) { const a = r() * Math.PI * 2, d = 22 + r() * 26; const p = mesh(new THREE.CircleGeometry(4 + r() * 6, 24), M('#ffffff', { map: tex('grass', 8), roughness: 1 }), false, true); p.rotation.x = -Math.PI / 2; p.position.set(Math.cos(a) * d, .02, Math.sin(a) * d); g.add(p); } }
    // fountain
    const f = new THREE.Group(); g.add(f); const st = M('#ffffff', { map: tex('stone', 3), roughness: .85 });
    cyl(4.3, 4.5, 1.1, st, 0, 0, 0, f, 48);
    const waterM = new THREE.MeshStandardMaterial({ color: '#3d8fe0', roughness: .08, metalness: .2, emissive: '#1b5fff', emissiveIntensity: 0 });
    cyl(3.95, 3.95, .1, waterM, 0, 1.0, 0, f, 48).castShadow = false;
    cyl(1.4, 1.8, 1.8, st, 0, 1.9, 0, f, 32); cyl(2.3, 1.3, .5, st, 0, 3.0, 0, f, 32); cyl(.35, .5, 1.3, st, 0, 3.9, 0, f, 16); cyl(1.0, .45, .35, st, 0, 4.6, 0, f, 24);
    const dropTex = canvasTex(64, 64, (c) => { const q = c.createRadialGradient(32, 32, 0, 32, 32, 32); q.addColorStop(0, 'rgba(255,255,255,1)'); q.addColorStop(.4, 'rgba(255,255,255,.8)'); q.addColorStop(1, 'rgba(255,255,255,0)'); c.fillStyle = q; c.fillRect(0, 0, 64, 64); });
    const JETS = []; for (let i = 0; i < 10; i++) JETS.push({ a: i / 10 * Math.PI * 2, y0: 4.85, r0: .2, R: 3.4, h: 2.6, y1: 1.05, sp: .9 }); for (let i = 0; i < 14; i++) JETS.push({ a: i / 14 * Math.PI * 2 + .2, y0: 3.3, r0: 2.2, R: 3.7, h: 1.0, y1: 1.05, sp: 1.2 });
    const PER = 46; const dg = new THREE.BufferGeometry(); dg.setAttribute('position', new THREE.Float32BufferAttribute(new Float32Array(JETS.length * PER * 3), 3));
    const dm = new THREE.PointsMaterial({ color: '#d6ecff', size: .22, map: dropTex, transparent: true, depthWrite: false, opacity: .85 });
    f.add(new THREE.Points(dg, dm));
    const update = (t) => { const p = dg.attributes.position.array; let k = 0; const r = rng(99); for (const j of JETS) for (let i = 0; i < PER; i++) { const s = ((i / PER + t * j.sp * .55 + r() * .02) % 1); const d = j.r0 + (j.R - j.r0) * s + (r() - .5) * .15, a = j.a + (r() - .5) * .05; p[k++] = Math.cos(a) * d; p[k++] = j.y0 + (j.y1 - j.y0) * s + 4 * j.h * s * (1 - s); p[k++] = Math.sin(a) * d; } dg.attributes.position.needsUpdate = true; };
    for (const a of [-Math.PI / 6, -Math.PI / 2, -5 * Math.PI / 6, Math.PI * 5 / 6, Math.PI / 6 + .05]) lampPost(g, Math.cos(a) * 10.5, Math.sin(a) * 10.5, lights);
    for (const a of [0, -Math.PI / 3, -2 * Math.PI / 3, Math.PI, 2.35]) bench(g, Math.cos(a) * 9, Math.sin(a) * 9, -a + Math.PI / 2);
    { const r = rng(42); for (let i = 0; i < 26; i++) { const a = r() * Math.PI * 2, d = 15 + r() * 30; const x = Math.cos(a) * d, z = Math.sin(a) * d; if (Math.abs(x) < 9 && z > 6 && z < 34) continue; (r() < .55 ? pine : palm)(g, x, z, .9 + r() * .6, r() * 6); } }
    hills(g);
    if (opts.stage) { box(9, .6, 4, M('#ffffff', { map: tex('stone', 3) }), 0, .3, 7.0, g); }
    const lectern = opts.stage ? (() => { const l = new THREE.Group(); l.position.set(0, .6, 8.45); g.add(l); const wm = M('#ffffff', { map: tex('wood') }); box(2.6, 2.8, 1.1, wm, 0, 1.4, 0, l); const tp = box(2.9, .18, 1.5, wm, 0, 2.9, -.1, l); tp.rotation.x = -.18; box(3.0, .25, 1.5, wm, 0, .12, 0, l); const mic = cyl(.04, .04, .9, M('#222'), .5, 3.3, -.3, l, 8); mic.rotation.x = -.5; sph(.13, M('#999', { metalness: .8, roughness: .3 }), .5, 3.72, -.52, l, 12); const seal = textPlane(1.1, 1.1, (c, w, h) => { c.fillStyle = '#f2c230'; c.beginPath(); c.arc(w / 2, h / 2, w / 2 - 2, 0, 7); c.fill(); c.fillStyle = '#b8860b'; c.beginPath(); c.arc(w / 2, h / 2, w * .38, 0, 7); c.fill(); fitText(c, ['★'], w, h, { color: '#fff3c0', maxSize: 150 }); }); seal.position.set(0, 1.8, .56); l.add(seal); return l; })() : null;
    void lectern;
    return {
      group: g, interior: false, update,
      spots: { center: { pos: [0, 0, 8] }, front: { pos: [-2, 0, 9] }, left: { pos: [-6, 0, 9], yaw: 20 }, right: { pos: [6, 0, 9], yaw: -20 }, fountain: { pos: [0, 0, 5.4] }, bench: { pos: [9, 0, 0], yaw: -90, seat: .98 }, podium: { pos: [0, .6, 7.2] }, far: { pos: [0, 0, -9], yaw: 180 } },
      walkZone: { x: [-16, 16], z: [-12, 4] }, crowd: { center: [0, 0, 16], yaw: 180 },
      setMood(m) { lampsMood(lights, m); waterM.emissiveIntensity = m === 'night' ? .9 : 0; dm.color.set(m === 'night' ? '#4d8dff' : '#d9eeff'); ocean.material.color.set(m === 'night' ? '#081a44' : '#2a74d8'); },
    };
  },

  street(opts = {}) {
    const g = new THREE.Group(); const lights = [];
    ground(g, 300, M('#ffffff', { map: tex('grass', 40), roughness: 1 }), -.02);
    box(300, .05, 9, M('#ffffff', { map: tex('asphalt', 30), roughness: .9 }), 0, 0, 0, g).castShadow = false;
    for (let x = -60; x < 60; x += 6) box(3, .02, .3, M('#f5f5f5'), x, .04, 0, g).castShadow = false;
    for (const z of [6.2, -6.2]) { box(300, .3, 3.4, M('#ffffff', { map: tex('concrete', 30) }), 0, .15, z, g).castShadow = false; box(300, .32, .3, M('#c9ccd2'), 0, .16, z - Math.sign(z) * 1.7, g); }
    for (let i = 0; i < 6; i++) box(.9, .03, 6, M('#f5f5f5'), 10 + i * 1.6, .04, 0, g).castShadow = false; // crosswalk
    const winMats = []; const cols = ['#f2d0a4', '#a8d5e2', '#f7a8a8', '#c7e9b0', '#f5e6a8', '#d6c1f0']; const roofs = ['#8a3a2a', '#3a4a6a', '#5a3a2a'];
    for (let i = 0; i < 8; i++) winMats.push(...house(g, -36 + i * 10, -13, cols[i % cols.length], roofs[i % 3], i + 3));
    for (let i = -3; i <= 3; i++) lampPost(g, i * 14 + 4, -4.8, lights);
    car(g, -14, 2.4, Math.PI / 2 * 0 + 0, '#e8352e'); car(g, 24, -2.4, Math.PI, '#2b7bf0');
    for (let i = 0; i < 8; i++) roundTree(g, -40 + i * 11 + 5, -19, 1.2);
    hills(g, 21);
    const tl = new THREE.Group(); tl.position.set(8.3, 0, 4.8); g.add(tl); cyl(.12, .12, 5, M('#2b2d31'), 0, 2.5, 0, tl, 8); box(.7, 1.9, .6, M('#222'), 0, 5.2, 0, tl); const tls = ['#ff3b30', '#ffcc00', '#34c759'].map((c, i) => { const m = emissive(c, i === 2 ? 2 : .15); sph(.22, m, 0, 5.8 - i * .6, .32, tl, 12); return m; }); void tls;
    return {
      group: g, interior: false, spots: { sidewalk: { pos: [0, .3, 6.2] }, center: { pos: [0, 0, 1.5] }, road: { pos: [0, 0, 0] }, left: { pos: [-6, .3, 6.2], yaw: 90 }, right: { pos: [6, .3, 6.2], yaw: -90 }, door: { pos: [-6.5, .3, -6.0] }, crosswalk: { pos: [13, 0, 0], yaw: -90 } },
      walkZone: { x: [-20, 20], z: [-7, -5] }, crowd: { center: [0, .3, 6.5], yaw: 0 },
      setMood(m) { lampsMood(lights, m); for (const w of winMats) w.emissiveIntensity = m === 'night' ? 1.4 : 0; },
    };
  },

  living_room(opts = {}) {
    const g = new THREE.Group(); room(g, { w: 18, d: 14, wall: opts.wall || '#e9d8b4', low: opts.trim || '#8a5a3a' });
    const sw = windowPane(4, 2.8, g, -2, 4.4, -6.95);
    const rug = mesh(new THREE.CylinderGeometry(3.6, 3.6, .04, 40), M('#c0392b', { roughness: 1 }), false, true); rug.position.set(0, .03, 0); rug.scale.z = .7; g.add(rug);
    // sofa on the left, facing +x
    const so = new THREE.Group(); so.position.set(-5.4, 0, -.5); so.rotation.y = Math.PI / 2; g.add(so); const sm = M(opts.sofa || '#4a6fa5', { roughness: .9 });
    so.add(mesh(new RoundedBoxGeometry(6, 1.1, 2.4, 3, .3), sm)); so.children[0].position.y = .9; const bk = mesh(new RoundedBoxGeometry(6, 1.8, .8, 3, .3), sm); bk.position.set(0, 1.9, -1.0); so.add(bk); for (const s of [-1, 1]) { const a = mesh(new RoundedBoxGeometry(.8, 1.6, 2.4, 3, .3), sm); a.position.set(s * 3.1, 1.2, 0); so.add(a); }
    for (const s of [-1.2, 1.2]) { const c = mesh(new RoundedBoxGeometry(1.2, 1.0, .4, 2, .15), M('#f2c230', { roughness: 1 })); c.position.set(s, 1.9, -.5); c.rotation.x = -.2; so.add(c); }
    // TV on the right wall, facing -x
    const tv = new THREE.Group(); tv.position.set(7.6, 0, -.5); tv.rotation.y = -Math.PI / 2; g.add(tv); box(4.5, 1.4, 1.4, M('#5a3a24'), 0, .7, 0, tv); box(4.6, 2.7, .2, M('#111'), 0, 3.0, 0, tv);
    const scr = new THREE.MeshStandardMaterial({ color: '#203a7a', emissive: '#3a6fd8', emissiveIntensity: .6 }); const sp = new THREE.Mesh(new THREE.PlaneGeometry(4.3, 2.4), scr); sp.position.set(0, 3.0, .11); tv.add(sp);
    box(3.2, .2, 1.8, M('#ffffff', { map: tex('wood') }), -1, 1.3, -.5, g); for (const [x, z] of [[-2.4, -1.2], [.4, -1.2], [-2.4, .2], [.4, .2]]) box(.15, 1.3, .15, M('#5a3a24'), x, .65, z, g);
    const fl = new THREE.Group(); fl.position.set(-7, 0, -5.4); g.add(fl); cyl(.08, .08, 4.6, M('#333'), 0, 2.3, 0, fl, 8); const lampM = emissive('#ffe2a8', .4); const sh = cyl(.5, .8, .9, lampM, 0, 4.7, 0, fl, 20); sh.castShadow = false;
    plant(g, 6.8, -5.5, 1.2); plant(g, -7.3, 5, 1);
    poster(g, 4, 4.6, -6.95, 0, 2.2, 1.6, (c, w, h) => { c.fillStyle = '#f4f1e8'; c.fillRect(0, 0, w, h); c.fillStyle = '#4f9a35'; c.fillRect(20, h * .55, w - 40, h * .35); c.fillStyle = '#ffd24a'; c.beginPath(); c.arc(w * .7, h * .35, 26, 0, 7); c.fill(); c.strokeStyle = '#5a3a24'; c.lineWidth = 16; c.strokeRect(0, 0, w, h); });
    const shelf = new THREE.Group(); shelf.position.set(-7.6, 0, 2.2); g.add(shelf); box(.8, 4.4, 3, M('#7a4a2a'), 0, 2.2, 0, shelf); const r = rng(5); for (let y = 0; y < 3; y++) for (let i = 0; i < 6; i++) box(.6, .9, .25, M(['#e8352e', '#2b7bf0', '#f4c542', '#3cba54'][(i + y) % 4]), .1, .9 + y * 1.3, -1.2 + i * .45 + r() * .1, shelf);
    const lights = interiorLights(g, [[0, 6.2, 0]]);
    return {
      group: g, interior: true, spots: { sofa: { pos: [-5.2, 0, -.5], yaw: 90, seat: 1.45 }, sofa2: { pos: [-5.2, 0, 1.3], yaw: 90, seat: 1.45 }, center: { pos: [1.5, 0, 1.5] }, tv: { pos: [5.5, 0, 1.5], yaw: -90 }, window: { pos: [-2, 0, -4.5], yaw: 180 }, door: { pos: [6, 0, 4] } },
      walkZone: null, crowd: null,
      setMood(m) { sw(m); for (const L of lights) L.intensity = m === 'night' ? 0 : 40; lampM.emissiveIntensity = m === 'night' ? 1.6 : .4; scr.emissiveIntensity = m === 'night' ? 1.4 : .6; },
      nightLight: { pos: [5, 4, 0], color: '#6b8cff', intensity: 18 },
    };
  },

  bedroom(opts = {}) {
    const g = new THREE.Group(); room(g, { w: 16, d: 14, wall: opts.wall || '#bcd7f2', low: opts.trim || '#f4f4f4', floor: 'planks' });
    const sw = windowPane(3.6, 2.8, g, 4, 4.4, -6.95);
    // bed: head at -z, against back wall
    const bed = new THREE.Group(); bed.position.set(-2.5, 0, -3.2); g.add(bed); const wm = M('#ffffff', { map: tex('wood') });
    box(3.6, 1.2, 6.6, wm, 0, .6, 0, bed); box(3.7, 2.8, .4, wm, 0, 1.4, -3.3, bed); box(3.4, .5, 6.2, M('#ffffff'), 0, 1.45, 0, bed); const blanket = mesh(new RoundedBoxGeometry(3.6, .3, 4.0, 2, .12), M(opts.blanket || '#3a5fd8', { roughness: 1 })); blanket.position.set(0, 1.78, 1.0); bed.add(blanket);
    const pil = mesh(new RoundedBoxGeometry(2.4, .45, 1.1, 2, .2), M('#ffffff', { roughness: 1 })); pil.position.set(0, 1.9, -2.5); bed.add(pil);
    const ns = new THREE.Group(); ns.position.set(.6, 0, -5.6); g.add(ns); box(1.4, 1.6, 1.2, wm, 0, .8, 0, ns); const clk = new THREE.Group(); clk.position.set(0, 1.9, .1); ns.add(clk); box(.8, .55, .4, M('#e8352e', { roughness: .3 }), 0, 0, 0, clk); const disp = textPlane(.6, .3, (c, w, h) => { c.fillStyle = '#111'; c.fillRect(0, 0, w, h); fitText(c, ['7:00'], w, h, { color: '#ff4d4d', maxSize: 90 }); }, { emissiveI: 1.2 }); disp.position.z = .21; clk.add(disp);
    const wardrobe = new THREE.Group(); wardrobe.position.set(6.6, 0, -2); g.add(wardrobe); box(1.6, 5.5, 3.6, M('#8a5a3a'), 0, 2.75, 0, wardrobe);
    const rug = mesh(new THREE.CylinderGeometry(2.4, 2.4, .04, 32), M('#f2c230', { roughness: 1 }), false, true); rug.position.set(2, .03, 1.5); g.add(rug);
    poster(g, -7.95, 4.4, -1, Math.PI / 2, 2, 2.6, (c, w, h) => { c.fillStyle = '#222'; c.fillRect(0, 0, w, h); c.fillStyle = '#ffdc1f'; c.beginPath(); for (let i = 0; i < 10; i++) { const r = i % 2 ? 22 : 54, a = -Math.PI / 2 + i * Math.PI / 5; c.lineTo(w / 2 + Math.cos(a) * r, h * .45 + Math.sin(a) * r); } c.fill(); });
    const lights = interiorLights(g, [[0, 6.2, 0]]);
    return {
      group: g, interior: true, spots: { bed: { pos: [-2.5, 0, -3.0], yaw: 0, bed: 1.62 }, bedside: { pos: [-.2, 0, -.5], yaw: -60 }, center: { pos: [1.5, 0, 1.5] }, window: { pos: [4, 0, -4.5], yaw: 180 }, door: { pos: [5, 0, 4.5] } },
      setMood(m) { sw(m); for (const L of lights) L.intensity = m === 'night' ? 0 : 40; },
      nightLight: { pos: [4, 4.4, -4], color: '#6b8cff', intensity: 22 },
    };
  },

  classroom(opts = {}) {
    const g = new THREE.Group(); room(g, { w: 18, d: 20, wall: '#ece0b0', low: '#2f6ed8' });
    const winFns = [-4.5, .5, 5.5].map(z => windowPane(3.2, 2.6, g, -8.95, 4.1, z, Math.PI / 2));
    const board = textPlane(9, 3.4, (c, w, h) => { c.fillStyle = '#1f3a2a'; c.fillRect(0, 0, w, h); c.strokeStyle = '#8a5a3a'; c.lineWidth = 24; c.strokeRect(0, 0, w, h); fitText(c, String(opts.board || 'MATH\n7 × 8 = ?').split('\n'), w, h, { color: '#f4f4ea', maxSize: 120, font: "'BS Black'" }); }, { px: 400 });
    board.position.set(0, 4.3, 9.9); board.rotation.y = Math.PI; g.add(board);
    const fw = mesh(new THREE.PlaneGeometry(18, 7), M('#ece0b0', { roughness: .9 }), false, true); fw.position.set(0, 3.5, 10); fw.rotation.y = Math.PI; g.add(fw);
    const bb = textPlane(9, 2.8, (c, w, h) => { c.fillStyle = '#c99556'; c.fillRect(0, 0, w, h); c.strokeStyle = '#6b4a24'; c.lineWidth = 14; c.strokeRect(0, 0, w, h); const r = rng(4); const cs = ['#ffd84d', '#ff7a7a', '#7ad0ff', '#9be37a', '#ffffff', '#ffb35c']; for (let i = 0; i < 22; i++) { c.save(); c.translate(30 + r() * (w - 90), 25 + r() * (h - 90)); c.rotate((r() - .5) * .2); c.fillStyle = cs[i % cs.length]; c.fillRect(0, 0, 60 + r() * 40, 45 + r() * 30); c.restore(); } }, { px: 280 });
    bb.position.set(0, 4.6, -9.95); g.add(bb);
    const desks = [[-4.2, 0], [0, 0], [4.2, 0], [-4.2, -4.6], [0, -4.6], [4.2, -4.6]]; desks.forEach(([x, z]) => desk(g, x, z, 0));
    const tdesk = new THREE.Group(); tdesk.position.set(3.5, 0, 7.4); g.add(tdesk); box(3.4, .2, 1.6, M('#ffffff', { map: tex('wood') }), 0, 2.6, 0, tdesk); box(3.2, 2.5, 1.4, M('#7a4a2a'), 0, 1.25, 0, tdesk);
    const pm = ceilingPanels(g, [[-3, -4], [3, -4], [-3, 1], [3, 1], [-3, 6], [3, 6]]);
    const lights = interiorLights(g, [[0, 6.2, 1]]);
    const spots = { teacher: { pos: [0, 0, 7.2], yaw: 180 }, board: { pos: [-2.5, 0, 8.6], yaw: 180 }, center: { pos: [0, 0, 3.2] } };
    desks.forEach(([x, z], i) => spots['desk' + (i + 1)] = { pos: [x, 0, z], yaw: 0, seat: 1.38 });
    return {
      group: g, interior: true, spots, crowd: null,
      setMood(m) { winFns.forEach(f => f(m)); for (const L of lights) L.intensity = m === 'night' ? 0 : 40; pm.emissiveIntensity = m === 'night' ? 0 : 1.4; },
      nightLight: { pos: [-6, 5, 2], color: '#5a7dff', intensity: 30 },
    };
  },

  office(opts = {}) {
    const g = new THREE.Group(); room(g, { w: 20, d: 16, wall: '#dfe4ea', low: '#9aa5b1', floor: 'carpet', floorRep: 6 });
    // window wall with city
    const city = canvasTex(512, 200, (c, w, h) => { c.fillStyle = '#9fd0ff'; c.fillRect(0, 0, w, h); const r = rng(9); for (let i = 0; i < 26; i++) { const bw = 14 + r() * 30, bh = 40 + r() * 140, x = r() * w; c.fillStyle = `hsl(215,${15 + r() * 15}%,${45 + r() * 25}%)`; c.fillRect(x, h - bh, bw, bh); c.fillStyle = 'rgba(255,255,255,.5)'; for (let y = h - bh + 6; y < h - 6; y += 12) for (let xx = x + 4; xx < x + bw - 4; xx += 8) c.fillRect(xx, y, 4, 6); } });
    const cityN = canvasTex(512, 200, (c, w, h) => { c.fillStyle = '#081230'; c.fillRect(0, 0, w, h); const r = rng(9); for (let i = 0; i < 26; i++) { const bw = 14 + r() * 30, bh = 40 + r() * 140, x = r() * w; c.fillStyle = '#121a33'; c.fillRect(x, h - bh, bw, bh); c.fillStyle = 'rgba(255,214,120,.9)'; for (let y = h - bh + 6; y < h - 6; y += 12) for (let xx = x + 4; xx < x + bw - 4; xx += 8) if (r() < .5) c.fillRect(xx, y, 4, 6); } });
    const cm = new THREE.MeshStandardMaterial({ map: city, emissive: '#ffffff', emissiveMap: city, emissiveIntensity: .9 }); const cw = new THREE.Mesh(new THREE.PlaneGeometry(14, 4.4), cm); cw.position.set(0, 4.1, -7.95); g.add(cw);
    for (let x = -7; x <= 7; x += 3.5) box(.2, 4.6, .2, M('#d0d4da'), x, 4.1, -7.85, g);
    const screens = []; const pos = [[-4.5, -2], [0, -2], [4.5, -2], [-4.5, 2.5], [0, 2.5], [4.5, 2.5]];
    for (const [x, z] of pos) { const d = new THREE.Group(); d.position.set(x, 0, z); g.add(d); box(3.2, .16, 1.8, M('#f2f2f2'), 0, 2.6, -1.0, d); for (const s of [-1, 1]) box(.12, 2.6, 1.6, M('#bfc5cc'), s * 1.5, 1.3, -1.0, d); box(1.8, 1.1, .1, M('#222'), 0, 3.4, -1.6, d); const sm = new THREE.MeshStandardMaterial({ color: '#2b7bf0', emissive: '#4a8cff', emissiveIntensity: .8 }); const s = new THREE.Mesh(new THREE.PlaneGeometry(1.65, .95), sm); s.position.set(0, 3.4, -1.54); d.add(s); screens.push(sm); box(1, .05, .4, M('#333'), 0, 2.7, -.6, d); const ch = new THREE.Group(); d.add(ch); cyl(.9, .9, .25, M('#222'), 0, 1.3, .3, ch, 16); box(1.5, 1.6, .2, M('#222'), 0, 2.3, 1.0, ch); cyl(.08, .08, 1.2, M('#666'), 0, .6, .3, ch, 8); }
    const wc = new THREE.Group(); wc.position.set(8.5, 0, -6); g.add(wc); box(1.2, 2.8, 1.2, M('#e6e9ee'), 0, 1.4, 0, wc); cyl(.5, .5, 1.4, M('#7fc4ff', { transparent: true, opacity: .7, roughness: .1 }), 0, 3.5, 0, wc, 16);
    plant(g, -9, -7, 1.3); plant(g, 9, 6, 1.2);
    const pm = ceilingPanels(g, [[-5, -3], [0, -3], [5, -3], [-5, 3], [0, 3], [5, 3]]);
    const lights = interiorLights(g, [[0, 6.2, 0]]);
    const spots = { center: { pos: [0, 0, 5.5] }, cooler: { pos: [7, 0, -5], yaw: 90 }, window: { pos: [0, 0, -6.2], yaw: 180 } };
    pos.forEach(([x, z], i) => spots['desk' + (i + 1)] = { pos: [x, 0, z + .3], yaw: 180, seat: 1.43 });
    return { group: g, interior: true, spots, setMood(m) { cm.map = cm.emissiveMap = m === 'night' ? cityN : city; cm.needsUpdate = true; for (const L of lights) L.intensity = m === 'night' ? 0 : 40; pm.emissiveIntensity = m === 'night' ? 0 : 1.4; for (const s of screens) s.emissiveIntensity = m === 'night' ? 1.6 : .8; }, nightLight: { pos: [0, 4, 3], color: '#5a7dff', intensity: 22 } };
  },

  farm(opts = {}) {
    const g = new THREE.Group(); const lights = [];
    ground(g, 400, M('#ffffff', { map: tex('grass', 50), roughness: 1 }));
    const path = mesh(new THREE.PlaneGeometry(5, 40), M('#ffffff', { map: tex('dirt', 6), roughness: 1 }), false, true); path.rotation.x = -Math.PI / 2; path.position.set(0, .02, 0); g.add(path);
    const barn = new THREE.Group(); barn.position.set(0, 0, -16); g.add(barn); const red = M('#c0392b', { roughness: .8 });
    box(14, 8, 10, red, 0, 4, 0, barn); for (const s of [-1, 1]) { const rf = box(14.6, .35, 6.6, M('#5a5f66'), 0, 9.9, s * 2.6, barn); rf.rotation.x = s * .62; } const gable = mesh(new THREE.CylinderGeometry(5.9, 5.9, 13.9, 3, 1), red); gable.rotation.set(-Math.PI / 2, 0, Math.PI / 2); gable.position.y = 8 + 5.9 * .5; gable.scale.set(.62, 1, 1); barn.add(gable);
    const door = box(5, 6, .2, M('#8a2a1e'), 0, 3, 5.05, barn); void door; for (const s of [-1, 1]) { const x1 = box(.3, 6.6, .25, M('#ffffff'), s * 1.25, 3, 5.15, barn); x1.rotation.z = s * .7; } box(5.4, .3, .3, M('#ffffff'), 0, 6.1, 5.15, barn); box(2, 1.6, .2, M('#ffffff'), 0, 9.2, 5.05, barn);
    for (let i = -6; i <= 6; i++) { if (Math.abs(i) < 1) continue; cyl(.15, .15, 2.2, M('#8a6a45'), i * 2.4, 1.1, 2, g, 8); }
    for (const y of [1.0, 1.8]) for (const s of [-1, 1]) box(13, .18, .12, M('#a07a50'), s * 8.6, y, 2, g);
    for (const [x, z] of [[-7, -6], [-9, -4], [8, -7]]) { const h = cyl(1.1, 1.1, 1.8, M('#e3c25a', { roughness: 1 }), x, .9, z, g, 16); h.rotation.z = Math.PI / 2; }
    for (let i = 0; i < 10; i++) roundTree(g, -40 + i * 9, -34 - (i % 2) * 6, 1.4, i % 3 ? '#3f9e3a' : '#4fae45');
    hills(g, 31);
    const pole = new THREE.Group(); pole.position.set(4.5, 0, 2); g.add(pole); cyl(.18, .2, 2.6, M('#8a6a45'), 0, 1.3, 0, pole, 8);
    return { group: g, interior: false, spots: { barn: { pos: [0, 0, -9] }, field: { pos: [-3, 0, 5] }, center: { pos: [0, 0, 6] }, post: { pos: [4.5, 2.6, 2] }, fence: { pos: [7, 0, 3.4] } }, walkZone: { x: [-14, 14], z: [-8, -2] }, crowd: { center: [0, 0, 9], yaw: 180 }, setMood(m) { lampsMood(lights, m); } };
  },

  clinic(opts = {}) {
    const g = new THREE.Group(); room(g, { w: 16, d: 14, wall: '#e8f4f2', low: '#5ec2b7', floor: 'tiles', floorRep: 5 });
    const sw = windowPane(3, 2.4, g, 5, 4.4, -6.95);
    // dentist chair facing +x (patient reclines, head toward -x)
    const ch = new THREE.Group(); ch.position.set(-1, 0, -1.5); g.add(ch); const cm = M('#2f8fd8', { roughness: .4 });
    cyl(.7, .9, 1.0, M('#dfe4ea'), 0, .5, 0, ch, 16); const seat = mesh(new RoundedBoxGeometry(2.6, .5, 2.2, 2, .2), cm); seat.position.set(.4, 1.3, 0); ch.add(seat); const back = mesh(new RoundedBoxGeometry(.5, 3.2, 2.2, 2, .2), cm); back.position.set(-1.4, 2.6, 0); back.rotation.z = -.55; ch.add(back); const leg = mesh(new RoundedBoxGeometry(2.4, .4, 2.0, 2, .18), cm); leg.position.set(2.5, 1.05, 0); leg.rotation.z = -.25; ch.add(leg);
    const arm = new THREE.Group(); arm.position.set(-2.5, 0, -3); g.add(arm); cyl(.12, .12, 6, M('#bfc5cc'), 0, 3, 0, arm, 8); const lampHead = new THREE.Group(); lampHead.position.set(1.2, 6, 1.6); arm.add(lampHead); const lh = mesh(new THREE.CylinderGeometry(.7, .4, .4, 20), M('#dfe4ea')); lampHead.add(lh); const lamp = emissive('#fffbe8', 1.8); const lg = mesh(new THREE.CircleGeometry(.6, 20), lamp); lg.rotation.x = Math.PI / 2; lg.position.y = -.21; lampHead.add(lg); box(1.4, .1, .1, M('#bfc5cc'), .6, 6, .8, arm).rotation.y = -.9;
    const cab = new THREE.Group(); cab.position.set(0, 0, -6.2); g.add(cab); box(8, 2.6, 1.4, M('#ffffff'), 0, 1.3, 0, cab); box(8.2, .2, 1.6, M('#bfc5cc'), 0, 2.7, 0, cab); for (let i = 0; i < 4; i++) box(1.6, .1, .05, M('#888'), -3 + i * 2, 2, .72, cab);
    poster(g, -7.95, 4.4, 0, Math.PI / 2, 2.4, 3, (c, w, h) => { c.fillStyle = '#ffffff'; c.fillRect(0, 0, w, h); c.fillStyle = '#5ec2b7'; c.fillRect(0, 0, w, 50); c.fillStyle = '#fff'; c.beginPath(); const x = w / 2, y = h * .55; c.moveTo(x - 50, y - 60); c.quadraticCurveTo(x, y - 90, x + 50, y - 60); c.lineTo(x + 40, y + 60); c.lineTo(x + 15, y + 60); c.lineTo(x, y + 10); c.lineTo(x - 15, y + 60); c.lineTo(x - 40, y + 60); c.closePath(); c.fill(); c.strokeStyle = '#5ec2b7'; c.lineWidth = 8; c.stroke(); });
    plant(g, 7, 5.5, 1.1);
    const lights = interiorLights(g, [[0, 6.2, 0]]);
    return { group: g, interior: true, spots: { chair: { pos: [-.6, 0, -1.5], yaw: 90, seat: 1.55, recline: .45 }, doctor: { pos: [-.6, 0, -4.0], yaw: 0 }, center: { pos: [2, 0, 2] }, door: { pos: [6, 0, 4.5] } }, setMood(m) { sw(m); for (const L of lights) L.intensity = m === 'night' ? 0 : 40; lamp.emissiveIntensity = m === 'night' ? .4 : 1.8; }, nightLight: { pos: [5, 4, -3], color: '#6b8cff', intensity: 20 } };
  },

  studio(opts = {}) {
    const g = new THREE.Group(); const c1 = opts.color || '#2c5da8';
    const wallTex = canvasTex(512, 512, (c, w, h) => {
      const gr = c.createRadialGradient(w * .5, h * .45, 20, w * .5, h * .5, w * .72);
      gr.addColorStop(0, opts.centerColor || '#4a8fe7'); gr.addColorStop(.55, c1); gr.addColorStop(1, opts.edgeColor || '#13274a');
      c.fillStyle = gr; c.fillRect(0, 0, w, h);
    });
    const floorTex = canvasTex(512, 512, (c, w, h) => {
      const gr = c.createRadialGradient(w * .5, h * .5, 16, w * .5, h * .5, w * .48);
      gr.addColorStop(0, opts.floorCenter || '#4c94ef'); gr.addColorStop(.5, c1); gr.addColorStop(1, opts.edgeColor || '#142646');
      c.fillStyle = gr; c.fillRect(0, 0, w, h);
      c.strokeStyle = 'rgba(255,255,255,0.06)'; c.lineWidth = 2;
      for (let i = 0; i <= 8; i++) { const p = i * w / 8; c.beginPath(); c.moveTo(p, 0); c.lineTo(p, h); c.moveTo(0, p); c.lineTo(w, p); c.stroke(); }
    });
    const cycMat = new THREE.MeshStandardMaterial({ map: wallTex, roughness: .92 });
    cycMat.side = THREE.BackSide;
    const cyc = mesh(new THREE.CylinderGeometry(30, 30, 30, 48, 1, true, Math.PI * .5, Math.PI), cycMat, false, true);
    cyc.position.set(0, 15, 0); g.add(cyc);
    const flMat = new THREE.MeshStandardMaterial({ map: floorTex, roughness: .78 });
    ground(g, 80, flMat);
    const ring = mesh(new THREE.RingGeometry(3.8, 4.05, 48), M('#ffffff', { transparent: true, opacity: .16 }), false, false);
    ring.rotation.x = -Math.PI / 2; ring.position.set(0, .02, 4); g.add(ring);
    const keyL = new THREE.PointLight('#fff4df', 18, 35, 1.4); keyL.position.set(4, 7, 9); g.add(keyL);
    const rimL = new THREE.PointLight('#6fb8ff', 14, 30, 1.4); rimL.position.set(-5, 5, -2); g.add(rimL);
    return {
      group: g, interior: false,
      spots: { center: { pos: [0, 0, 4] }, left: { pos: [-3, 0, 4], yaw: 20 }, right: { pos: [3, 0, 4], yaw: -20 } },
      crowd: { center: [0, 0, 14], yaw: 180 },
      setMood(m) {
        if (m === 'night') { cycMat.color.set('#303d66'); flMat.color.set('#303d66'); keyL.intensity = 24; rimL.color.set('#4c7dff'); rimL.intensity = 22; }
        else if (m === 'sunset') { cycMat.color.set('#ffcfac'); flMat.color.set('#ffc59a'); keyL.intensity = 22; rimL.color.set('#ff9666'); rimL.intensity = 16; }
        else { cycMat.color.set('#ffffff'); flMat.color.set('#ffffff'); keyL.intensity = 18; rimL.color.set('#6fb8ff'); rimL.intensity = 14; }
      },
      noSky: true
    };
  },

  // City of glass skyscrapers: street, sidewalks, colorful apartment blocks, towers behind, lamps, trees, cars.
  // opts.towers (default 22) sets how many skyscrapers; their windows glow at night.
  city(opts = {}) {
    const g = new THREE.Group(); const lights = [], glow = [];
    ground(g, 400, M('#ffffff', { map: tex('grass', 50), roughness: 1 }), -.02);
    box(400, .05, 10, M('#ffffff', { map: tex('asphalt', 40), roughness: .9 }), 0, 0, 0, g).castShadow = false;
    for (const z of [-.14, .14]) box(400, .02, .14, M('#fab005'), 0, .04, z, g).castShadow = false;                      // double yellow centre line
    for (const z of [-4.4, 4.4]) box(400, .02, .16, M('#f8f9fa'), 0, .04, z, g).castShadow = false;                      // white edge lines
    for (let x = -80; x < 80; x += 6) for (const z of [-2.2, 2.2]) box(2.6, .02, .12, M('#f8f9fa'), x, .04, z, g).castShadow = false; // lane dashes
    const tiles = canvasTex(128, 128, (c, w, h) => { c.fillStyle = '#ced4da'; c.fillRect(0, 0, w, h); c.strokeStyle = '#adb5bd'; c.lineWidth = 3; for (let i = 0; i <= 4; i++) { c.beginPath(); c.moveTo(i * 32, 0); c.lineTo(i * 32, h); c.moveTo(0, i * 32); c.lineTo(w, i * 32); c.stroke(); } }, { repeat: 1 });
    tiles.wrapS = tiles.wrapT = THREE.RepeatWrapping; tiles.repeat.set(120, 1);
    for (const z of [6.7, -6.7]) { box(400, .3, 3.4, M('#ffffff', { map: tiles, roughness: .85 }), 0, .15, z, g).castShadow = false; box(400, .36, .35, M('#e9ecef'), 0, .18, z - Math.sign(z) * 1.75, g).castShadow = false; } // tiled sidewalk + curb
    for (const x of [-40, -12, 18, 46]) { const mh = mesh(new THREE.CylinderGeometry(.6, .6, .04, 18), M('#495057', { metalness: .4 })); mh.position.set(x, .05, 1.2); g.add(mh); }
    for (let i = 0; i < 6; i++) box(.9, .03, 6.4, M('#f5f5f5'), 12 + i * 1.6, .04, 0, g).castShadow = false;
    const glass = canvasTex(128, 256, (c, w, h) => { c.fillStyle = '#e9f1f7'; c.fillRect(0, 0, w, h); const r = rng(11); for (let y = 0; y < h; y += 16) { c.fillStyle = '#cfd8e0'; c.fillRect(0, y, w, 3); for (let x = 0; x < w; x += 16) { const v = r(); c.fillStyle = v < .15 ? '#d8f2ff' : v < .55 ? '#8fd0f5' : '#6fbbe8'; c.fillRect(x + 2, y + 4, 12, 11); c.fillStyle = 'rgba(255,255,255,.35)'; c.fillRect(x + 2, y + 4, 4, 11); } } });
    const glassN = canvasTex(128, 256, (c, w, h) => { c.fillStyle = '#0b1a33'; c.fillRect(0, 0, w, h); const r = rng(4); for (let y = 0; y < h; y += 16) for (let x = 0; x < w; x += 16) { c.fillStyle = r() < .45 ? '#ffd98a' : '#13284d'; c.fillRect(x + 2, y + 2, 12, 12); } });
    const tower = (x, z, w, d, h) => {
      const tx = glass.clone(); tx.wrapS = tx.wrapT = THREE.RepeatWrapping; tx.repeat.set(Math.max(1, w / 4), Math.max(1, h / 8)); tx.needsUpdate = true;
      const tn = glassN.clone(); tn.wrapS = tn.wrapT = THREE.RepeatWrapping; tn.repeat.copy(tx.repeat); tn.needsUpdate = true;
      const m = new THREE.MeshStandardMaterial({ map: tx, roughness: .15, metalness: .35, emissive: '#ffffff', emissiveMap: tn, emissiveIntensity: 0 }); glow.push({ m, tx, tn });
      const b = mesh(new THREE.BoxGeometry(w, h, d), m); b.position.set(x, h / 2, z); g.add(b); box(w + .4, .6, d + .4, M('#e8eef4'), x, h + .3, z, g);
    };
    const r = rng(17); const n = opts.towers ?? 30;
    // colored glass towers (Roblox city palette), tinted per tower
    const TINTS = ['#ffffff', '#ffffff', '#bff0e6', '#ffd9c2', '#e3d4ff', '#fff2b3', '#cde8ff'];
    for (let i = 0; i < n; i++) { const side = i % 2 ? -1 : 1; const x = -80 + (i / n) * 160 + (r() - .5) * 6; const z = side * (26 + r() * 30); tower(x, z, 8 + r() * 7, 8 + r() * 7, 35 + r() * 80); glow[glow.length - 1].m.color.set(TINTS[i % TINTS.length]); glow[glow.length - 1].day = TINTS[i % TINTS.length]; }
    const cols = ['#ff6b6b', '#4dabf7', '#ffd43b', '#69db7c', '#b197fc', '#ffa94d', '#f783ac', '#3bc9db']; const roofs = ['#c92a2a', '#364fc7', '#5c3d2e', '#2b8a3e'];
    const winMats = []; for (let i = 2; i <= 6; i++) winMats.push(...house(g, -45 + i * 10, -14, cols[i % cols.length], roofs[i % roofs.length], i + 7));
    // shop rows with striped awnings at both ends of the street
    const stripe = (a, b) => canvasTex(64, 64, (c, w, h) => { for (let x = 0; x < w; x += 16) { c.fillStyle = (x / 16) % 2 ? a : b; c.fillRect(x, 0, 16, h); } });
    const shop = (x, z, w, color, aw) => {
      const s = new THREE.Group(); s.position.set(x, 0, z); g.add(s); const H = 6 + r() * 3;
      box(w, H, 6, M(color), 0, H / 2, 0, s); box(w + .3, .4, 6.3, M('#f1f3f5'), 0, H + .2, 0, s);
      const gl = new THREE.Mesh(new THREE.PlaneGeometry(w * .62, 2.4), M('#a5d8ff', { roughness: .1, metalness: .3 })); gl.position.set(-w * .12, 1.8, 3.02); s.add(gl);
      box(1.3, 2.6, .1, M('#5c3d2e'), w * .34, 1.3, 3.03, s);
      const at = stripe(aw, '#ffffff'); at.wrapS = THREE.RepeatWrapping; at.repeat.set(w / 3, 1); const awn = mesh(new THREE.BoxGeometry(w, .18, 1.8), new THREE.MeshStandardMaterial({ map: at, roughness: .8 })); awn.position.set(0, 3.5, 3.8); awn.rotation.x = .28; s.add(awn);
      for (let k = 0; k < Math.floor(w / 2.6); k++) box(1.6, 1.2, .1, M('#d0ebff'), -w / 2 + 1.6 + k * 2.6, H - 1.6, 3.02, s);
      const pot = cyl(.45, .35, .6, M('#e8590c'), w * .45, .3, 3.6, s, 10); void pot; sph(.55, M('#40c057', { flatShading: true }), w * .45, .95, 3.6, s, 8);
    };
    const AW = ['#e03131', '#1971c2', '#2f9e44', '#f08c00', '#ae3ec9', '#e8590c'];
    for (let i = 0; i < 4; i++) { shop(-72 + i * 10, -13, 9, cols[(i + 3) % cols.length], AW[i % AW.length]); shop(28 + i * 10, -13, 9, cols[(i + 5) % cols.length], AW[(i + 2) % AW.length]); }
    for (let i = -5; i <= 5; i++) lampPost(g, i * 14 + 4, -5.2, lights);
    // parked cars, hydrants, benches, bins, planters, bus stop
    const CAR = ['#e03131', '#1971c2', '#f2b81c', '#2f9e44', '#f1f3f5', '#7048e8', '#e8590c'];
    [[-34, 3.2, 0], [-22, -3.2, Math.PI], [-16, 3.2, 0], [22, -3.2, Math.PI], [30, 3.2, 0], [40, -3.2, Math.PI], [52, 3.2, 0]].forEach(([x, z, y], k) => car(g, x, z, y, CAR[k % CAR.length]));
    for (const x of [-27, -3, 19, 33]) { cyl(.28, .32, .8, M('#e03131'), x, .7, -5.6, g, 10); sph(.3, M('#e03131'), x, 1.15, -5.6, g, 10); }
    for (const x of [-12, 8, 26]) { const b = new THREE.Group(); b.position.set(x, .3, -7.6); g.add(b); box(3, .2, .9, M('#a0522d'), 0, .9, 0, b); box(3, .8, .15, M('#a0522d'), 0, 1.4, -.4, b); for (const s of [-1.2, 1.2]) box(.15, .9, .8, M('#343a40'), s, .45, 0, b); }
    for (const x of [-18, 2, 14]) { cyl(.45, .4, 1.2, M('#2b8a3e'), x, .9, -5.7, g, 12); }
    for (const x of [-30, -20, -8, 12, 24]) { const p = new THREE.Group(); p.position.set(x, .3, -8.3); g.add(p); box(2.4, .6, 1, M('#868e96'), 0, .3, 0, p); for (let k = -1; k <= 1; k++) sph(.35, M(['#ff8787', '#ffd43b', '#da77f2'][k + 1], { flatShading: true }), k * .7, .75, 0, p, 8); }
    { const bs = new THREE.Group(); bs.position.set(10.5, .3, -6.6); g.add(bs); box(4.2, .15, 1.6, M('#1971c2'), 0, 3, 0, bs); for (const s of [-2, 2]) box(.12, 3, .12, M('#adb5bd'), s, 1.5, -.6, bs); const gp = new THREE.Mesh(new THREE.PlaneGeometry(4, 2.6), M('#d0ebff', { transparent: true, opacity: .45, side: THREE.DoubleSide })); gp.position.set(0, 1.5, -.7); bs.add(gp); box(3.4, .2, .7, M('#495057'), 0, .9, -.3, bs); }
    for (let i = 0; i < 12; i++) roundTree(g, -56 + i * 10 + 5, -9.4, 1.0, ['#40c057', '#37b24d', '#51cf66'][i % 3]);
    for (let i = 0; i < 16; i++) { const p = new THREE.Group(); p.position.set(-58 + i * 8, .3, 8.9); g.add(p); box(2.2, .45, .8, M('#868e96'), 0, .22, 0, p); for (let k = -1; k <= 1; k++) sph(.3, M(['#ff8787', '#ffd43b', '#da77f2', '#74c0fc'][(i + k + 1) % 4], { flatShading: true }), k * .6, .6, 0, p, 8); } // low planters on the near side (never block the camera)
    return {
      group: g, interior: false,
      spots: { sidewalk: { pos: [0, .3, 6.7] }, center: { pos: [0, 0, 1.5] }, road: { pos: [0, 0, 0] }, left: { pos: [-6, .3, 6.7], yaw: 90 }, right: { pos: [6, .3, 6.7], yaw: -90 }, door: { pos: [-5.5, .3, -10.9] }, crosswalk: { pos: [16, 0, 0] }, far: { pos: [0, 0, -30] } },
      walkZone: { x: [-24, 24], z: [-7.6, -5.8] }, crowd: { center: [0, .3, 7], yaw: 0 },
      setMood(m) { lampsMood(lights, m); for (const w of winMats) w.emissiveIntensity = m === 'night' ? 1.4 : 0; for (const t of glow) { t.m.emissiveIntensity = m === 'night' ? 1.2 : 0; t.m.color.set(m === 'night' ? '#3a4a66' : (t.day || '#ffffff')); } },
    };
  },

  // Outdoor basketball court with two hoops, lines and a fence; city towers behind.
  court(opts = {}) {
    const g = new THREE.Group(); const lights = [];
    ground(g, 300, M('#ffffff', { map: tex('grass', 40), roughness: 1 }), -.02);
    const lines = canvasTex(512, 1024, (c, w, h) => { c.fillStyle = '#d9773c'; c.fillRect(0, 0, w, h); c.strokeStyle = '#ffffff'; c.lineWidth = 8; c.strokeRect(20, 20, w - 40, h - 40); c.beginPath(); c.moveTo(20, h / 2); c.lineTo(w - 20, h / 2); c.stroke(); c.beginPath(); c.arc(w / 2, h / 2, 70, 0, 7); c.stroke(); for (const y of [20, h - 20]) { c.beginPath(); c.arc(w / 2, y, 170, y < h / 2 ? 0 : Math.PI, y < h / 2 ? Math.PI : 2 * Math.PI); c.stroke(); c.strokeRect(w / 2 - 70, y < h / 2 ? 20 : h - 210, 140, 190); } });
    const fl = mesh(new THREE.PlaneGeometry(18, 32), M('#ffffff', { map: lines, roughness: .8 }), false, true); fl.rotation.x = -Math.PI / 2; fl.rotation.z = Math.PI / 2; fl.position.y = .02; g.add(fl);
    const hoop = (x, dir) => { const h = new THREE.Group(); h.position.set(x, 0, 0); h.rotation.y = dir > 0 ? Math.PI / 2 : -Math.PI / 2; g.add(h); cyl(.18, .22, 7.4, M('#2b2d31'), 0, 3.7, -1.2, h, 10); box(3.2, 2.0, .15, M('#f4f4f4'), 0, 6.6, -.6, h); box(1.2, .9, .17, M('#e8352e'), 0, 6.3, -.6, h); const rim = mesh(new THREE.TorusGeometry(.5, .05, 8, 24), M('#ff5a1f')); rim.rotation.x = Math.PI / 2; rim.position.set(0, 5.9, .05); h.add(rim); };
    hoop(-14.5, 1); hoop(14.5, -1);
    for (const z of [-10, 10]) for (let x = -18; x <= 18; x += 3) { cyl(.06, .06, 3, M('#7d8590'), x, 1.5, z, g, 6); }
    for (const z of [-10, 10]) { const f = mesh(new THREE.PlaneGeometry(36, 3), M('#9aa3ad', { transparent: true, opacity: .35, side: THREE.DoubleSide }), false, false); f.position.set(0, 1.5, z); g.add(f); }
    const r = rng(9); for (let i = 0; i < 12; i++) { const tw = mesh(new THREE.BoxGeometry(9, 50 + r() * 60, 9), M(['#7fc3ee', '#9ad2f5', '#6bb3e0'][i % 3], { roughness: .2, metalness: .3 })); tw.position.set(-60 + i * 11, tw.geometry.parameters.height / 2, -40 - r() * 20); g.add(tw); }
    for (let i = 0; i < 8; i++) roundTree(g, -28 + i * 8, -15, 1.1);
    return { group: g, interior: false, spots: { center: { pos: [0, 0, 0] }, hoop: { pos: [-12, 0, 0], yaw: -90 }, hoop2: { pos: [12, 0, 0], yaw: 90 }, bench: { pos: [0, 0, 8.6] }, sideline: { pos: [0, 0, 7] } }, walkZone: { x: [-14, 14], z: [-4, 4] }, crowd: { center: [0, 0, 12], yaw: 180 }, setMood(m) { lampsMood(lights, m); } };
  },

  // ---- v2.0 CINEMA 3D WORLDS (11 brand-new genre-authentic 3D stages)

  // 1. Stickman Scenic Mountain Cliff — richly textured 3D landscape where 2.5D/3D stickmen pop
  stickman_cliff() {
    const g = new THREE.Group();
    const rockM = M('#5a6270', { roughness: .92, flatShading: true });
    const grassM = M('#ffffff', { map: tex('grass', 10), roughness: .95 });
    // Deep misty valley floor below cliff so overhead crane shots never see void
    ground(g, 380, M('#2f4858', { roughness: .92 }), -6.2);
    // Elevated rocky cliff plateau
    const cliff = mesh(new THREE.CylinderGeometry(20, 26, 6.4, 16), rockM, true, true);
    cliff.position.set(0, -3.2, 2); g.add(cliff);
    const top = mesh(new THREE.CylinderGeometry(19.6, 20.0, .35, 16), grassM, false, true);
    top.position.set(0, -.12, 2); g.add(top);
    // Layered distant slate-blue & warm mountain peaks for rich depth parallax
    const r = rng(101);
    const peakCols = ['#6c7a89', '#52606d', '#3e4c59', '#7b8794'];
    for (let i = 0; i < 14; i++) {
      const a = -Math.PI * .92 + (i / 13) * Math.PI * .84;
      const d = 55 + (i % 3) * 32;
      const h = 24 + r() * 38;
      const cone = mesh(new THREE.ConeGeometry(16 + r() * 14, h, 6), M(peakCols[i % peakCols.length], { flatShading: true, roughness: .95 }), false, false);
      cone.position.set(Math.sin(a) * d, h / 2 - 14, -Math.cos(a) * d);
      g.add(cone);
    }
    // Stylized pines & rocks framing left/right edges (clean central negative space)
    for (const [x, z, s] of [[-12, -5, 1.3], [-9.5, -8, 1.0], [11.5, -6, 1.4], [14, -2, 1.1], [-14, 3, .95]]) pine(g, x, z, s);
    for (const [x, z, s] of [[-7, -6, 1.4], [8, -5, 1.6], [6, 7, 1.0]]) {
      const rk = sph(s, rockM, x, s * .4, z, g, 7); rk.scale.set(1.4, .65, 1.1);
    }
    // Subtle rim backlight glow sphere on horizon
    const sunOrb = sph(10, emissive('#ffd89b', 1.5), 0, 26, -130, g, 20); sunOrb.castShadow = false;
    return {
      group: g, interior: false,
      spots: { center: { pos: [0, 0, 1] }, front: { pos: [0, 0, 5] }, edge: { pos: [0, 0, -9] }, left: { pos: [-4.5, 0, 1.5], yaw: 25 }, right: { pos: [4.5, 0, 1.5], yaw: -25 } },
      walkZone: { x: [-9, 9], z: [-5, 6] }, crowd: { center: [0, 0, 6], yaw: 0 },
      setMood() {},
    };
  },

  // 2. Vox 3D Pop-Up Paper Diorama — packed 360° tactile graph paper world, giant color orbs, layered halftone skyline & paper clouds
  vox_diorama() {
    const g = new THREE.Group();
    ground(g, 200, M('#ffffff', { map: tex('graph_paper', 24), roughness: .95 }), 0);
    // Textured warm editorial sky dome wrapping 360° (ZERO blank space!)
    const domeTex = canvasTex(512, 256, (c, w, h) => {
      const gr = c.createLinearGradient(0, 0, 0, h);
      gr.addColorStop(0, '#e5dccb'); gr.addColorStop(0.55, '#f2eadc'); gr.addColorStop(1, '#dfd4be');
      c.fillStyle = gr; c.fillRect(0, 0, w, h);
      c.strokeStyle = 'rgba(24,22,20,0.08)'; c.lineWidth = 2;
      for (let x = 0; x < w; x += 24) { c.beginPath(); c.moveTo(x, 0); c.lineTo(x, h); c.stroke(); }
      for (let y = 0; y < h; y += 24) { c.beginPath(); c.moveTo(0, y); c.lineTo(w, y); c.stroke(); }
      c.fillStyle = 'rgba(236,102,36,0.14)';
      for (let i = 0; i < 6; i++) { c.beginPath(); c.arc(40 + i * 88, 90 + (i % 2) * 35, 34, 0, Math.PI * 2); c.fill(); }
    });
    const dome = new THREE.Mesh(new THREE.SphereGeometry(90, 28, 16), new THREE.MeshBasicMaterial({ map: domeTex, side: THREE.BackSide, fog: false }));
    g.add(dome);
    // Giant burnt-orange editorial orb + secondary cobalt & mustard graphic orbs framing depth
    const orb = sph(9.2, new THREE.MeshStandardMaterial({ color: '#ec6624', emissive: '#ec6624', emissiveIntensity: .22, roughness: .75 }), 0, 9.5, -16, g, 32);
    orb.castShadow = false;
    sph(5.5, M('#1d4ed8', { roughness: .78 }), -16, 12, -19, g, 24).castShadow = false;
    sph(4.8, M('#f7c424', { roughness: .78 }), 16, 11, -18, g, 24).castShadow = false;
    // Packed 360° thick paper architectural cutouts (halftone buildings left, right, back & sides!)
    const bld = [
      [-17, -9, 4.4, 12], [-12.5, -11, 4.2, 11], [-8.2, -12, 3.6, 8.5], [-4.2, -13.5, 3.2, 6.2],
      [4.2, -13.5, 3.4, 7.0], [8.5, -12, 4.0, 10.5], [13.2, -11, 3.8, 9.0], [17.5, -8, 4.4, 11.5],
      [-14, 2, 3.8, 8.5], [14, 2, 3.8, 8.5],
    ];
    bld.forEach(([x, z, w, h], i) => {
      box(w + .4, h + .4, .22, M('#f9f6ee', { roughness: .95 }), x, h / 2, z - .14, g);
      const texB = canvasTex(128, 256, (c, cw, ch) => {
        c.fillStyle = i % 3 === 0 ? '#2b2926' : (i % 3 === 1 ? '#3e3a35' : '#1f3a5f'); c.fillRect(0, 0, cw, ch);
        c.fillStyle = i % 4 === 0 ? '#f7c424' : '#e8e2d5';
        for (let yy = 18; yy < ch - 20; yy += 26) for (let xx = 16; xx < cw - 16; xx += 24) c.fillRect(xx, yy, 12, 16);
      });
      const face = mesh(new THREE.BoxGeometry(w, h, .24), M('#ffffff', { map: texB, roughness: .9 }));
      face.position.set(x, h / 2, z); g.add(face);
    });
    // Floating layered paper clouds + colorful 3D pushpins
    for (const [cx, cy, cz] of [[-11, 14.5, -13], [11.5, 15.2, -14], [0, 17.5, -15]]) {
      box(6.2, 2.0, .22, M('#fdfbf5', { roughness: .95 }), cx, cy, cz, g);
      box(3.8, 1.5, .24, M('#fdfbf5', { roughness: .95 }), cx - .8, cy + 1.1, cz + .15, g);
    }
    for (const [px, pz, col] of [[-6.5, 3.5, '#ef4444'], [6.8, 3.2, '#22c55e'], [-8.2, -4.5, '#3b82f6']]) {
      cyl(.12, .02, 1.1, M('#cbd5e1', { metalness: .7 }), px, .55, pz, g, 10);
      sph(.42, M(col, { roughness: .25 }), px, 1.35, pz, g, 14);
    }
    // Mustard highlighter floor strip & editorial red tape accent
    box(28, .05, 2.2, M('#f7c424', { roughness: .8 }), 0, .03, 1.5, g);
    box(24, .05, .8, M('#ec6624', { roughness: .8 }), 0, .03, -3.5, g);
    return {
      group: g, interior: false, noSky: true,
      spots: { center: { pos: [0, 0, 1.5] }, front: { pos: [0, 0, 5.2] }, left: { pos: [-4.8, 0, 1.5], yaw: 20 }, right: { pos: [4.8, 0, 1.5], yaw: -20 } },
      walkZone: { x: [-9, 9], z: [-4, 6] }, crowd: { center: [0, 0, 6], yaw: 0 },
      setMood() {},
    };
  },

  // 3. Legacy Box/Data Stage (densified with full 360° illuminated architectural panels — zero black void!)
  box_studio() {
    const g = new THREE.Group();
    ground(g, 180, new THREE.MeshStandardMaterial({ map: tex('obsidian_grid', 24), roughness: .28, metalness: .4 }), 0);
    const dome = new THREE.Mesh(new THREE.SphereGeometry(85, 24, 16), new THREE.MeshBasicMaterial({ color: '#131b35', side: THREE.BackSide, fog: false }));
    g.add(dome);
    const ribs = [];
    for (let i = 0; i < 16; i++) {
      const a = (i / 16) * Math.PI * 2;
      const x = Math.cos(a) * 18, z = Math.sin(a) * 18;
      box(.8, 22, .8, M('#1e2948', { metalness: .5, roughness: .35 }), x, 11, z, g);
      const strip = mesh(new THREE.BoxGeometry(.22, 18, .22), emissive(i % 2 ? '#4f46e5' : '#38bdf8', 2.2), false, false);
      strip.position.set(x * .96, 10, z * .96); g.add(strip); ribs.push(strip);
    }
    const ring = mesh(new THREE.TorusGeometry(6.8, .12, 12, 48), emissive('#38bdf8', 2.4), false, false);
    ring.rotation.x = Math.PI / 2; ring.position.y = .1; g.add(ring);
    const L1 = new THREE.PointLight('#6366f1', 55, 50, 1.3); L1.position.set(-10, 10, 8); g.add(L1);
    const L2 = new THREE.PointLight('#facc15', 38, 45, 1.3); L2.position.set(10, 9, 8); g.add(L2);
    const L3 = new THREE.PointLight('#e0e7ff', 48, 45, 1.4); L3.position.set(0, 10, 12); g.add(L3);
    return {
      group: g, interior: false, noSky: true,
      spots: { center: { pos: [0, 0, 1] }, front: { pos: [0, 0, 5] }, left: { pos: [-4.5, 0, 1.5], yaw: 20 }, right: { pos: [4.5, 0, 1.5], yaw: -20 } },
      walkZone: { x: [-8, 8], z: [-4, 6] }, crowd: { center: [0, 0, 6], yaw: 0 },
      update(t) { ring.rotation.z = t * .25; },
      setMood() {},
    };
  },

  // 4. Sticker 3D Cutting Mat Studio — packed pop-art craft tabletop, saturated vinyl hills, floating 3D badges & craft tools (0% empty wall!)
  sticker_mat() {
    const g = new THREE.Group();
    ground(g, 180, M('#ffffff', { map: tex('cutting_mat', 20), roughness: .58 }), 0);
    // Pop-art starburst & comic halftone 360° dome (ZERO plain flat background!)
    const popTex = canvasTex(512, 256, (c, w, h) => {
      c.fillStyle = '#fff5d6'; c.fillRect(0, 0, w, h);
      const colors = ['#ffb703', '#fb8500', '#06d6a0', '#3a86ff', '#ff2e63'];
      for (let i = 0; i < 16; i++) {
        c.fillStyle = colors[i % colors.length]; c.globalAlpha = 0.22;
        c.fillRect(i * (w / 16), 0, w / 32, h);
      }
      c.globalAlpha = 0.25; c.fillStyle = '#ff2e63';
      for (let y = 16; y < h; y += 28) for (let x = 16; x < w; x += 28) { c.beginPath(); c.arc(x, y, 5, 0, Math.PI * 2); c.fill(); }
    });
    const dome = new THREE.Mesh(new THREE.SphereGeometry(85, 24, 16), new THREE.MeshBasicMaterial({ map: popTex, side: THREE.BackSide, fog: false }));
    g.add(dome);
    // Bold pop-art vinyl pedestals + white die-cut backing wrapping left, center-back & right
    const shapes = [
      [-13, -7, '#ff2e63', 7.5], [-8.5, -10, '#ffb703', 9.2], [-3.8, -12, '#8338ec', 6.4],
      [3.8, -12, '#06d6a0', 7.0], [8.5, -10, '#3a86ff', 9.0], [13, -7, '#fb8500', 7.2],
    ];
    shapes.forEach(([x, z, col, h]) => {
      box(3.4, h + .5, 3.0, M('#ffffff', { roughness: .2 }), x, (h + .5) / 2, z, g);
      box(2.9, h, 2.7, M(col, { roughness: .28 }), x, h / 2 + .25, z + .22, g);
    });
    // Giant floating pop-art vinyl stars & rings hovering in upper frame
    const badges = [];
    for (const [bx, by, bz, col] of [[-7.5, 11.5, -9, '#ffb703'], [7.5, 12.0, -9, '#ff2e63'], [0, 13.5, -11, '#06d6a0']]) {
      const b = mesh(new THREE.OctahedronGeometry(1.5, 0), M(col, { roughness: .25 }));
      b.position.set(bx, by, bz); g.add(b); badges.push(b);
    }
    // Colorful craft tape strips on cutting mat
    const t1 = box(16, .05, 1.0, M('#fff8dc', { roughness: .85 }), 0, .03, 5.2, g); t1.rotation.y = -.06;
    const t2 = box(14, .05, .9, M('#ff2e63', { roughness: .6 }), -4, .03, -2.5, g); t2.rotation.y = .14;
    return {
      group: g, interior: false, noSky: true,
      spots: { center: { pos: [0, 0, 1] }, front: { pos: [0, 0, 4.8] }, left: { pos: [-4.5, 0, 1.5], yaw: 20 }, right: { pos: [4.5, 0, 1.5], yaw: -20 } },
      walkZone: { x: [-9, 9], z: [-4, 5] }, crowd: { center: [0, 0, 5.5], yaw: 0 },
      update(t) { badges.forEach((b, i) => { b.rotation.y = t * 1.4 + i; b.position.y += Math.sin(t * 2.5 + i) * .004; }); },
      setMood() {},
    };
  },

  // 5. Puppet 3D Handmade Theater Stage — velvet curtains, warm footlights, felt hills
  puppet_stage() {
    const g = new THREE.Group();
    // Wooden puppet stage floor
    ground(g, 120, M('#ffffff', { map: tex('planks', 12), roughness: .78 }), 0);
    // Painted cardboard backdrop sky & rolling felt hills
    const backdrop = mesh(new THREE.PlaneGeometry(64, 34), M('#6ec6ff', { map: tex('felt', 6), roughness: .96 }), false, true);
    backdrop.position.set(0, 16, -16); g.add(backdrop);
    for (const [x, y, z, r, col] of [[-12, 1.5, -13, 9, '#52b788'], [0, 2.2, -14.5, 11, '#40916c'], [13, 1.2, -12.5, 9, '#74c69d']]) {
      const hl = sph(r, M(col, { map: tex('felt', 3), roughness: .96 }), x, y - 3, z, g, 18); hl.scale.set(1.5, .85, .35);
    }
    // Velvet crimson proscenium curtains left/right + top valence
    const curtM = M('#b5172c', { map: tex('felt', 4), roughness: .95 });
    for (const s of [-1, 1]) {
      for (let i = 0; i < 4; i++) cyl(1.3, 1.5, 22, curtM, s * (11.5 + i * 1.9), 11, -4 + i * .4, g, 14);
    }
    box(36, 3.2, 2.2, curtM, 0, 20.5, -3.5, g);
    // Warm marquee tungsten footlight bulbs along front edge
    for (let x = -10; x <= 10; x += 2.5) {
      cyl(.28, .35, .4, M('#2a2a2e', { metalness: .6 }), x, .2, 8.8, g, 10);
      sph(.24, emissive('#ffdf88', 2.4), x, .55, 8.8, g, 10);
    }
    const warmL = new THREE.PointLight('#fff1cc', 75, 55, 1.2); warmL.position.set(0, 9, 12); g.add(warmL);
    return {
      group: g, interior: true, noSky: true,
      spots: { center: { pos: [0, 0, 1] }, front: { pos: [0, 0, 4.5] }, left: { pos: [-4.2, 0, 1.2], yaw: 20 }, right: { pos: [4.2, 0, 1.2], yaw: -20 } },
      walkZone: { x: [-8, 8], z: [-4, 5] }, crowd: { center: [0, 0, 5.5], yaw: 0 },
      setMood() {},
    };
  },

  // 6. Doodle 3D Giant Open Sketchbook — packed hand-drawn crayon mountain range, pop-up trees, clouds, spiral rings & giant crayons (0% blank white void!)
  sketchbook_3d() {
    const g = new THREE.Group();
    ground(g, 180, M('#ffffff', { map: tex('sketch_paper', 18), roughness: .96 }), 0);
    // Warm lined notebook 360° dome with subtle crayon sky doodles
    const skTex = canvasTex(512, 256, (c, w, h) => {
      c.fillStyle = '#f8f4e8'; c.fillRect(0, 0, w, h);
      c.strokeStyle = 'rgba(43,108,176,0.22)'; c.lineWidth = 2;
      for (let y = 20; y < h; y += 22) { c.beginPath(); c.moveTo(0, y); c.lineTo(w, y); c.stroke(); }
      // Hand-drawn crayon sun & swooshes
      c.fillStyle = '#f6be1a'; c.beginPath(); c.arc(90, 70, 26, 0, Math.PI * 2); c.fill();
      c.strokeStyle = '#e5482f'; c.lineWidth = 4; c.beginPath(); c.arc(380, 90, 22, 0, Math.PI * 2); c.stroke();
    });
    g.add(new THREE.Mesh(new THREE.SphereGeometry(85, 24, 16), new THREE.MeshBasicMaterial({ map: skTex, side: THREE.BackSide, fog: false })));
    // Pop-up 3D crayon mountain range wrapping behind stage
    const mtns = [[-16, -15, 7, 13, '#2b6cb0'], [-7, -17, 8, 16, '#e5482f'], [4, -18, 9, 15, '#f6be1a'], [15, -15, 7, 12, '#2b6cb0']];
    mtns.forEach(([x, z, r, h, col]) => {
      const m = mesh(new THREE.ConeGeometry(r, h, 4), M(col, { roughness: .88 })); m.position.set(x, h / 2, z); m.rotation.y = .4; g.add(m);
    });
    // Pop-up hand-drawn crayon clouds & doodle trees
    for (const [cx, cy, cz] of [[-9, 12.5, -12], [9, 13.5, -12], [0, 15, -14]]) {
      sph(2.2, M('#ffffff', { roughness: .95 }), cx, cy, cz, g, 14);
      sph(1.7, M('#ffffff', { roughness: .95 }), cx - 1.8, cy - .4, cz, g, 12);
      sph(1.7, M('#ffffff', { roughness: .95 }), cx + 1.8, cy - .4, cz, g, 12);
    }
    for (const [tx, tz] of [[-11, -5], [11.5, -5], [-13, 3], [13, 3]]) {
      cyl(.35, .45, 3.6, M('#8b5a2b', { roughness: .9 }), tx, 1.8, tz, g, 10);
      sph(2.2, M('#38a169', { roughness: .9 }), tx, 4.6, tz, g, 12);
    }
    // Giant metal spiral rings along back crease
    const metal = M('#383a40', { metalness: .7, roughness: .35 });
    for (let x = -14; x <= 14; x += 2.0) {
      const ring = mesh(new THREE.TorusGeometry(.55, .09, 10, 20), metal);
      ring.rotation.y = Math.PI / 2; ring.position.set(x, .45, -10.5); g.add(ring);
    }
    // Giant red, yellow, blue wax crayons resting in midground
    const crayons = [[-9.5, -7.5, '#e5482f', .25], [0, -9.0, '#f6be1a', -.08], [9.8, -7.5, '#2b6cb0', -.3]];
    crayons.forEach(([x, z, col, ry]) => {
      const cr = new THREE.Group(); cr.position.set(x, .55, z); cr.rotation.y = ry; g.add(cr);
      const body = cyl(.52, .52, 6.2, M(col, { roughness: .65 }), 0, 0, 0, cr, 14); body.rotation.z = Math.PI / 2;
      const tip = mesh(new THREE.ConeGeometry(.5, 1.3, 14), M(col, { roughness: .65 })); tip.rotation.z = -Math.PI / 2; tip.position.x = 3.7; cr.add(tip);
      const band = cyl(.54, .54, 1.2, M('#1f1c18'), 0, 0, 0, cr, 14); band.rotation.z = Math.PI / 2;
    });
    return {
      group: g, interior: false, noSky: true,
      spots: { center: { pos: [0, 0, 1] }, front: { pos: [0, 0, 5] }, left: { pos: [-4.5, 0, 1.5], yaw: 20 }, right: { pos: [4.5, 0, 1.5], yaw: -20 } },
      walkZone: { x: [-9, 9], z: [-4, 5] }, crowd: { center: [0, 0, 6], yaw: 0 },
      setMood() {},
    };
  },

  // 7. Noir 3D Detective Loft — chiaroscuro blinds, wet sheen, ceiling fan, glowing desk pool
  noir_loft() {
    const g = new THREE.Group();
    const fl = ground(g, 90, new THREE.MeshStandardMaterial({ map: tex('wet_asphalt', 12), roughness: .28, metalness: .2 }), 0); void fl;
    // Dark loft walls
    const wallM = M('#151821', { roughness: .9 });
    box(34, 16, .5, wallM, 0, 8, -11, g);
    box(.5, 16, 26, wallM, -17, 8, 2, g);
    box(.5, 16, 26, wallM, 17, 8, 2, g);
    // Venetian blind glowing cyan moonlight slats on back wall
    for (let i = 0; i < 9; i++) {
      box(7.2, .18, .12, emissive('#6aa3d4', 1.5), -6.5, 3.2 + i * .72, -10.65, g);
    }
    // Warm overhead tungsten spotlight cone + hanging fixture
    cyl(.06, .06, 4.5, M('#111'), 0, 13.5, 0, g, 8);
    const shade = mesh(new THREE.ConeGeometry(1.4, .9, 16, 1, true), M('#1f242c', { metalness: .6, side: THREE.DoubleSide }));
    shade.position.set(0, 11.2, 0); g.add(shade);
    sph(.28, emissive('#ffba5a', 3.0), 0, 10.9, 0, g, 10);
    // Volumetric light beam cone
    const beam = mesh(new THREE.ConeGeometry(6.8, 11.2, 24, 1, true), new THREE.MeshBasicMaterial({ color: '#f2a541', transparent: true, opacity: .07, side: THREE.DoubleSide, depthWrite: false }), false, false);
    beam.position.set(0, 5.5, 0); g.add(beam);
    const spot = new THREE.PointLight('#f2a541', 55, 32, 1.5); spot.position.set(0, 10.2, 1.5); g.add(spot);
    const rim = new THREE.PointLight('#5b8fb9', 30, 35, 1.5); rim.position.set(-10, 6, -6); g.add(rim);
    // Rotating noir ceiling fan
    const fan = new THREE.Group(); fan.position.set(6, 12.2, -3); g.add(fan);
    for (let i = 0; i < 4; i++) { const bl = box(3.6, .08, .55, M('#2b241d'), 0, 0, 0, fan); bl.rotation.y = (i * Math.PI) / 2; }
    // Noir evidence board mounted right on back wall
    box(6.8, 4.2, .2, M('#4a2e19'), 6.2, 4.8, -10.6, g);
    box(6.4, 3.8, .24, M('#8c6642'), 6.2, 4.8, -10.55, g);
    return {
      group: g, interior: true, noSky: true,
      spots: { center: { pos: [0, 0, 1] }, front: { pos: [0, 0, 4.5] }, left: { pos: [-4.5, 0, 1.5], yaw: 20 }, right: { pos: [4.5, 0, 1.5], yaw: -20 }, desk: { pos: [0, 0, -2.5] } },
      walkZone: { x: [-10, 10], z: [-6, 6] }, crowd: { center: [0, 0, 5.5], yaw: 0 },
      update(t) { fan.rotation.y = t * 2.2; },
      setMood() {},
    };
  },

  // 8. Arcade 3D Neon Synthwave & Voxel Arena — glowing grid + neon sun ring + floating pixel monoliths
  arcade_arena() {
    const g = new THREE.Group();
    const fl = ground(g, 220, new THREE.MeshStandardMaterial({ map: tex('neon_grid', 28), emissive: '#102040', emissiveMap: tex('neon_grid', 28), emissiveIntensity: .65, roughness: .25, metalness: .4 }), 0); void fl;
    // Giant glowing synthwave horizon sun
    const sunRing = mesh(new THREE.TorusGeometry(18, .65, 16, 48), emissive('#ff2e63', 2.4), false, false);
    sunRing.position.set(0, 18, -58); g.add(sunRing);
    const sunCore = sph(15.5, emissive('#ffd700', 1.3), 0, 18, -62, g, 24); sunCore.castShadow = false;
    // Voxel neon pillars flanking the arena
    const pillars = [];
    for (let i = -3; i <= 3; i++) {
      if (i === 0) continue;
      const x = i * 6.5, h = 4 + Math.abs(i) * 3.2;
      box(2.8, h, 2.8, M('#181a30', { roughness: .35 }), x, h / 2, -16 - Math.abs(i) * 2, g);
      const cap = box(3.0, .32, 3.0, emissive(i % 2 ? '#00e1ff' : '#ff2e63', 2.2), x, h + .16, -16 - Math.abs(i) * 2, g);
      pillars.push(cap);
    }
    const L1 = new THREE.PointLight('#00e1ff', 42, 48, 1.3); L1.position.set(-10, 9, 6); g.add(L1);
    const L2 = new THREE.PointLight('#ff2e63', 42, 48, 1.3); L2.position.set(10, 9, -6); g.add(L2);
    return {
      group: g, interior: false,
      spots: { center: { pos: [0, 0, 1] }, front: { pos: [0, 0, 5] }, left: { pos: [-4.8, 0, 1.5], yaw: 20 }, right: { pos: [4.8, 0, 1.5], yaw: -20 } },
      walkZone: { x: [-12, 12], z: [-6, 8] }, crowd: { center: [0, 0, 7], yaw: 0 },
      update(t) { sunRing.rotation.z = t * .4; pillars.forEach((p, i) => { p.position.y += Math.sin(t * 4 + i) * .002; }); },
      setMood() {},
    };
  },

  // 9. Mythology 3D Sacred Golden Temple Courtyard — carved sandstone pillars, lotus pool, glowing diyas & fireflies
  mythology_temple() {
    const g = new THREE.Group();
    ground(g, 200, M('#ffffff', { map: tex('sandstone', 24), roughness: .82 }), 0);
    const goldM = M('#e6a825', { metalness: .72, roughness: .28 });
    const stoneM = M('#d4a36a', { map: tex('sandstone', 3), roughness: .8 });
    // Raised sacred dais / temple platform
    box(20, .6, 16, stoneM, 0, .3, -2, g);
    box(20.6, .16, 16.6, goldM, 0, .62, -2, g);
    // 8 Ornate Temple Pillars lining the courtyard
    for (const sx of [-9.5, -5.5, 5.5, 9.5]) {
      for (const sz of [-9, -1.5]) {
        box(1.5, .8, 1.5, stoneM, sx, 1.0, sz, g);
        cyl(.55, .65, 9.2, stoneM, sx, 5.8, sz, g, 12);
        cyl(.78, .62, .65, goldM, sx, 10.5, sz, g, 12);
      }
    }
    // Grand Sacred Sanctum Arch (Torana) at back center
    box(13.5, 1.1, 1.8, goldM, 0, 11.2, -9, g);
    const shikhara = mesh(new THREE.ConeGeometry(4.6, 8.5, 4), stoneM);
    shikhara.position.set(0, 16.0, -9); shikhara.rotation.y = Math.PI / 4; g.add(shikhara);
    const kalash = sph(.72, emissive('#ffd700', 2.4), 0, 20.6, -9, g, 14); kalash.castShadow = false;
    // Glowing golden sanctum halo behind center dais
    const halo = mesh(new THREE.TorusGeometry(4.6, .14, 12, 48), emissive('#ffd166', 2.2), false, false);
    halo.position.set(0, 5.6, -8.2); g.add(halo);
    // Lush Vrindavan Kadamba trees & golden Himalayan mountain silhouette wrapping the courtyard (0% empty horizon!)
    for (const [tx, tz, sc] of [[-14, -12, 1.4], [14, -12, 1.4], [-17, -2, 1.2], [17, -2, 1.2], [-15, 8, 1.1], [15, 8, 1.1]]) {
      cyl(.45 * sc, .65 * sc, 5.5 * sc, M('#6b4425', { roughness: .9 }), tx, 2.75 * sc, tz, g, 10);
      sph(3.2 * sc, M('#2f7d4a', { roughness: .85 }), tx, 6.8 * sc, tz, g, 12);
      sph(2.3 * sc, M('#4ea854', { roughness: .85 }), tx + 1.4 * sc, 5.8 * sc, tz + .8, g, 10);
    }
    for (const [mx, mz, mr, mh] of [[-36, -55, 22, 26], [-12, -62, 26, 32], [18, -60, 24, 28], [42, -52, 22, 24]]) {
      const mtn = mesh(new THREE.ConeGeometry(mr, mh, 6), M('#6c4b75', { roughness: .95 })); mtn.position.set(mx, mh / 2 - 2, mz); g.add(mtn);
    }
    // Marigold flower garlands draped between temple pillars
    const garM = M('#ff9f1c', { emissive: '#e07a14', emissiveIntensity: .35, roughness: .7 });
    for (const [x1, x2] of [[-9.5, -5.5], [5.5, 9.5], [-5.5, 5.5]]) {
      const span = Math.abs(x2 - x1);
      const gar = mesh(new THREE.TorusGeometry(span / 2, .22, 8, 20, Math.PI), garM);
      gar.rotation.z = Math.PI; gar.position.set((x1 + x2) / 2, 10.6, -9); g.add(gar);
    }
    // Shimmering turquoise lotus water pools left & right
    const waterM = new THREE.MeshStandardMaterial({ color: '#1b9aaa', emissive: '#0e6b78', emissiveIntensity: .35, roughness: .12, metalness: .4 });
    for (const sx of [-15.5, 15.5]) {
      const pool = mesh(new THREE.PlaneGeometry(8, 16), waterM, false, true);
      pool.rotation.x = -Math.PI / 2; pool.position.set(sx, .06, 0); g.add(pool);
    }
    // Glowing brass diya oil lamps flanking foreground steps
    const flames = [];
    for (const [x, z] of [[-4.8, 5.8], [4.8, 5.8], [-8.8, 2.0], [8.8, 2.0]]) {
      cyl(.5, .35, .45, goldM, x, .24, z, g, 12);
      const fl = mesh(new THREE.ConeGeometry(.18, .55, 8), emissive('#ffaa00', 3.2), false, false);
      fl.position.set(x, .75, z); g.add(fl); flames.push(fl);
    }
    // Drifting golden divine fireflies
    const flies = [];
    const r = rng(108);
    for (let i = 0; i < 28; i++) {
      const ff = sph(.1, emissive('#ffe680', 3.0), (r() - .5) * 24, 1.5 + r() * 9, (r() - .5) * 18, g, 6);
      ff.castShadow = false;
      flies.push({ m: ff, x: ff.position.x, y: ff.position.y, z: ff.position.z, ph: r() * 6.28 });
    }
    const warmL = new THREE.PointLight('#ffbe55', 60, 52, 1.3); warmL.position.set(0, 12, 4); g.add(warmL);
    return {
      group: g, interior: false,
      spots: { center: { pos: [0, .7, 0] }, front: { pos: [0, .7, 3.8] }, left: { pos: [-4.2, .7, .5], yaw: 25 }, right: { pos: [4.2, .7, .5], yaw: -25 } },
      walkZone: { x: [-8, 8], z: [-4, 4] }, crowd: { center: [0, 0, 7.5], yaw: 0 },
      update(t) {
        halo.rotation.z = t * .35;
        flames.forEach((f, i) => { f.scale.y = 1 + .18 * Math.sin(t * 20 + i * 2); });
        flies.forEach(f => { f.m.position.y = f.y + Math.sin(t * 1.8 + f.ph) * .6; f.m.position.x = f.x + Math.cos(t * 1.1 + f.ph) * .45; });
      },
      setMood() {},
    };
  },

  // 10. Cosmic Realm — Rich Nebula Starfield Dome + Golden Celestial Pillars + Floating Planets + Mandala Floor (0% plain black void!)
  cosmic_realm() {
    const g = new THREE.Group();
    const nebTex = canvasTex(512, 256, (c, w, h) => {
      const gr = c.createLinearGradient(0, 0, 0, h);
      gr.addColorStop(0, '#0f0c2e'); gr.addColorStop(0.5, '#2b1654'); gr.addColorStop(1, '#1a1140');
      c.fillStyle = gr; c.fillRect(0, 0, w, h);
      // Swirling nebula clouds
      for (const [nx, ny, nr, col] of [[110, 95, 110, 'rgba(244,180,0,0.28)'], [290, 120, 140, 'rgba(139,92,246,0.38)'], [420, 80, 110, 'rgba(56,189,248,0.28)']]) {
        const rg = c.createRadialGradient(nx, ny, 0, nx, ny, nr); rg.addColorStop(0, col); rg.addColorStop(1, 'rgba(0,0,0,0)');
        c.fillStyle = rg; c.fillRect(0, 0, w, h);
      }
      const r = rng(99);
      c.fillStyle = '#fff9db';
      for (let i = 0; i < 420; i++) { c.fillRect(r() * w, r() * h, 1 + r() * 2, 1 + r() * 2); }
    });
    g.add(new THREE.Mesh(new THREE.SphereGeometry(95, 32, 18), new THREE.MeshBasicMaterial({ map: nebTex, side: THREE.BackSide, fog: false })));
    const mand = canvasTex(512, 512, (c, w, h) => {
      c.fillStyle = '#141136'; c.fillRect(0, 0, w, h);
      c.strokeStyle = '#ffd166'; c.lineWidth = 4;
      for (const r of [60, 110, 165, 220]) { c.beginPath(); c.arc(w / 2, h / 2, r, 0, 7); c.stroke(); }
      for (let i = 0; i < 16; i++) {
        const a = (i / 16) * Math.PI * 2;
        c.beginPath(); c.moveTo(w / 2, h / 2); c.lineTo(w / 2 + Math.cos(a) * 230, h / 2 + Math.sin(a) * 230); c.stroke();
      }
    });
    const floor = mesh(new THREE.CylinderGeometry(16, 17, .6, 48), new THREE.MeshStandardMaterial({ map: mand, emissive: '#ffb703', emissiveMap: mand, emissiveIntensity: .55, roughness: .35, metalness: .4 }), false, true);
    floor.position.y = -.3; g.add(floor);
    // 8 Sacred Golden Celestial Pillars encircling the mandala
    const goldM = M('#f4b400', { metalness: .78, roughness: .25 });
    for (let i = 0; i < 8; i++) {
      const a = (i / 8) * Math.PI * 2 + .4;
      const px = Math.cos(a) * 14.5, pz = Math.sin(a) * 14.5;
      cyl(.45, .58, 12, goldM, px, 6, pz, g, 12);
      sph(.65, emissive('#ffd166', 2.4), px, 12.6, pz, g, 12).castShadow = false;
    }
    // Glowing floating planets in outer nebula
    sph(4.2, M('#e879f9', { emissive: '#7c3aed', emissiveIntensity: .45, roughness: .5 }), -24, 18, -32, g, 20).castShadow = false;
    sph(5.4, M('#fb923c', { emissive: '#ea580c', emissiveIntensity: .45, roughness: .5 }), 26, 20, -36, g, 20).castShadow = false;
    const rings = [];
    const ringSpecs = [[18, .22, '#ffd700', .3], [24, .18, '#a855f7', -.22], [31, .16, '#38bdf8', .16]];
    ringSpecs.forEach(([rad, th, col, spd], idx) => {
      const rg = mesh(new THREE.TorusGeometry(rad, th, 12, 64), emissive(col, 2.2), false, false);
      rg.position.set(0, 6, -4); rg.rotation.x = .45 + idx * .35; g.add(rg);
      rings.push({ m: rg, spd });
    });
    const L1 = new THREE.PointLight('#ffd166', 65, 55, 1.3); L1.position.set(0, 12, 8); g.add(L1);
    const L2 = new THREE.PointLight('#a855f7', 50, 55, 1.3); L2.position.set(-12, 6, -10); g.add(L2);
    return {
      group: g, interior: false, noSky: true,
      spots: { center: { pos: [0, 0, 1] }, front: { pos: [0, 0, 4.5] }, left: { pos: [-4.5, 0, 1.5], yaw: 20 }, right: { pos: [4.5, 0, 1.5], yaw: -20 } },
      walkZone: { x: [-9, 9], z: [-6, 6] }, crowd: { center: [0, 0, 6], yaw: 0 },
      update(t) { rings.forEach(r => { r.m.rotation.z = t * r.spd; r.m.rotation.y = t * r.spd * .5; }); },
      setMood() {},
    };
  },

  // 11. Survival 3D Extreme Arena — jagged volcanic/ocean rock island + glowing lava moat + hazard beacons
  survival_arena() {
    const g = new THREE.Group();
    const lava = mesh(new THREE.PlaneGeometry(240, 240), new THREE.MeshStandardMaterial({ color: '#ff4500', emissive: '#e63900', emissiveIntensity: 1.35, roughness: .5 }), false, false);
    lava.rotation.x = -Math.PI / 2; lava.position.y = -1.6; g.add(lava);
    const rockM = M('#2d3138', { roughness: .92, flatShading: true });
    const isl = mesh(new THREE.CylinderGeometry(13.5, 16.5, 2.2, 12), rockM, true, true); isl.position.y = -1.1; g.add(isl);
    // Jagged basalt spikes & hazard warning pillars
    const beacons = [];
    for (let i = 0; i < 8; i++) {
      const a = (i / 8) * Math.PI * 2;
      const x = Math.cos(a) * 12, z = Math.sin(a) * 12;
      const sp = mesh(new THREE.ConeGeometry(1.8, 5 + (i % 3) * 3, 5), rockM);
      sp.position.set(x, 2 + (i % 3), z); g.add(sp);
      if (i % 2 === 0) {
        const b = sph(.42, emissive('#ff2a00', 2.8), x * .85, 3.6, z * .85, g, 10); b.castShadow = false;
        beacons.push(b);
      }
    }
    const glowL = new THREE.PointLight('#ff5500', 55, 50, 1.4); glowL.position.set(0, 6, -4); g.add(glowL);
    return {
      group: g, interior: false,
      spots: { center: { pos: [0, 0, 1] }, front: { pos: [0, 0, 4.8] }, left: { pos: [-4.5, 0, 1.5], yaw: 20 }, right: { pos: [4.5, 0, 1.5], yaw: -20 } },
      walkZone: { x: [-8, 8], z: [-6, 6] }, crowd: { center: [0, 0, 6], yaw: 0 },
      update(t) { beacons.forEach((b, i) => { b.material.emissiveIntensity = 1.4 + 1.8 * Math.abs(Math.sin(t * 5 + i)); }); },
      setMood() {},
    };
  },

  // ---- v3.0 PACKED ZERO-EMPTY-SPACE COMPETITOR 3D WORLDS (Zack D. Anatomy, Psychology Mind, Fern/Hoog Maps, Movie Explain Plaza)

  // 12. Anatomy Tunnel (Zack D. Films Style) — 360° glowing translucent organic bloodstream vessel + pulsing arterial rings + 32 flowing red blood cells
  anatomy_tunnel() {
    const g = new THREE.Group();
    const vesselTex = canvasTex(512, 512, (c, w, h) => {
      const gr = c.createLinearGradient(0, 0, w, h);
      gr.addColorStop(0, '#5c0c20'); gr.addColorStop(0.5, '#8c1732'); gr.addColorStop(1, '#4a0919');
      c.fillStyle = gr; c.fillRect(0, 0, w, h);
      c.strokeStyle = 'rgba(255,140,165,0.34)'; c.lineWidth = 5;
      for (let i = 0; i < 18; i++) {
        c.beginPath(); c.moveTo(0, i * 32); c.bezierCurveTo(w * .33, i * 32 + 24, w * .66, i * 32 - 24, w, i * 32); c.stroke();
      }
      c.fillStyle = 'rgba(255,190,205,0.16)';
      for (let i = 0; i < 40; i++) { c.beginPath(); c.arc((i * 73) % w, (i * 119) % h, 14 + (i % 12), 0, Math.PI * 2); c.fill(); }
    });
    vesselTex.wrapS = vesselTex.wrapT = THREE.RepeatWrapping; vesselTex.repeat.set(4, 3);
    // 360° enclosed glowing organic blood vessel wall (0% empty space from ANY camera angle!)
    const tunMat = new THREE.MeshStandardMaterial({ map: vesselTex, color: '#d9264e', emissive: '#6e0d25', emissiveIntensity: .65, roughness: .35, side: THREE.BackSide });
    const tunnel = new THREE.Mesh(new THREE.CylinderGeometry(20, 20, 110, 32, 1, false), tunMat);
    tunnel.rotation.x = Math.PI / 2; tunnel.position.set(0, 4.5, -10); g.add(tunnel);
    // Glowing arterial muscular rings + cyan bio-nerve conduits running along the vessel
    const ringM = new THREE.MeshStandardMaterial({ color: '#b91c3c', emissive: '#9f1239', emissiveIntensity: .6, roughness: .3 });
    for (let z = -52; z <= 32; z += 7.5) {
      const r = mesh(new THREE.TorusGeometry(19.2, .75, 10, 36), ringM, false, false);
      r.position.set(0, 4.5, z); g.add(r);
    }
    // Translucent cyan holographic bio-stage floor so subject stands cleanly
    const floor = mesh(new THREE.CylinderGeometry(11.5, 12.2, .35, 36), new THREE.MeshStandardMaterial({ color: '#0ea5e9', emissive: '#0284c7', emissiveIntensity: .55, transparent: true, opacity: .65, roughness: .18 }), false, true);
    floor.position.y = -.18; g.add(floor);
    const floorRing = mesh(new THREE.TorusGeometry(11.6, .16, 10, 48), emissive('#38bdf8', 2.4), false, false);
    floorRing.rotation.x = Math.PI / 2; floorRing.position.y = .05; g.add(floorRing);
    // 32 animated biconcave red blood cells + 14 glowing cyan oxygen/immune spheres streaming past camera!
    const rbcM = new THREE.MeshStandardMaterial({ color: '#e11d48', emissive: '#9f1239', emissiveIntensity: .55, roughness: .22 });
    const oxyM = emissive('#38bdf8', 2.0);
    const cells = [];
    const r = rng(301);
    for (let i = 0; i < 32; i++) {
      const ang = r() * Math.PI * 2;
      const rad = 5.5 + r() * 11.5;
      const cell = new THREE.Group();
      const rim = mesh(new THREE.TorusGeometry(.52, .22, 8, 16), rbcM, false, false); cell.add(rim);
      const disc = mesh(new THREE.CylinderGeometry(.42, .42, .18, 12), rbcM, false, false); disc.rotation.x = Math.PI / 2; cell.add(disc);
      const z0 = (r() - .5) * 76;
      cell.position.set(Math.cos(ang) * rad, 4.5 + Math.sin(ang) * (rad * .68), z0);
      cell.rotation.set(r() * 3, r() * 3, r() * 3);
      g.add(cell);
      cells.push({ m: cell, z0, spd: 3.5 + r() * 4.5, rx: .8 + r(), ry: .6 + r() });
    }
    for (let i = 0; i < 14; i++) {
      const ang = r() * Math.PI * 2, rad = 4.5 + r() * 11;
      const ob = sph(.26 + r() * .16, oxyM, Math.cos(ang) * rad, 2.5 + r() * 9, (r() - .5) * 60, g, 10);
      ob.castShadow = false;
      cells.push({ m: ob, z0: ob.position.z, spd: 4.5 + r() * 3.5, rx: .4, ry: .4 });
    }
    const L1 = new THREE.PointLight('#ff4d6d', 70, 58, 1.3); L1.position.set(0, 12, 8); g.add(L1);
    const L2 = new THREE.PointLight('#38bdf8', 55, 52, 1.3); L2.position.set(-10, 6, -6); g.add(L2);
    const L3 = new THREE.PointLight('#ffffff', 42, 46, 1.4); L3.position.set(6, 9, 12); g.add(L3);
    return {
      group: g, interior: true, noSky: true,
      spots: { center: { pos: [0, 0, 1] }, front: { pos: [0, 0, 4.4] }, left: { pos: [-4.0, 0, 1.2], yaw: 20 }, right: { pos: [4.0, 0, 1.2], yaw: -20 } },
      walkZone: { x: [-8, 8], z: [-5, 5] }, crowd: { center: [0, 0, 6], yaw: 0 },
      update(t) {
        floorRing.rotation.z = t * .4;
        for (const c of cells) {
          c.m.position.z = ((c.z0 + t * c.spd + 40) % 80) - 40;
          c.m.rotation.x += .015 * c.rx; c.m.rotation.y += .012 * c.ry;
        }
      },
      setMood() {},
    };
  },

  // 13. Mind Chamber (3D Psychology / Neuroscience World) — 360° glowing cortex dome, 40 pulsing neurons, axon light bridges & floating memory frames
  mind_chamber() {
    const g = new THREE.Group();
    const domeTex = canvasTex(512, 256, (c, w, h) => {
      const gr = c.createLinearGradient(0, 0, 0, h);
      gr.addColorStop(0, '#0f172a'); gr.addColorStop(0.5, '#1e1b4b'); gr.addColorStop(1, '#312e81');
      c.fillStyle = gr; c.fillRect(0, 0, w, h);
      // Glowing neural wave arcs across dome
      c.strokeStyle = 'rgba(56,189,248,0.28)'; c.lineWidth = 3;
      for (let i = 0; i < 12; i++) {
        c.beginPath(); c.moveTo(0, 20 + i * 20);
        for (let x = 0; x <= w; x += 32) c.lineTo(x, 20 + i * 20 + Math.sin(x * .03 + i) * 14);
        c.stroke();
      }
      for (const [nx, ny, col] of [[120, 90, 'rgba(168,85,247,0.36)'], [340, 110, 'rgba(56,189,248,0.34)'], [220, 170, 'rgba(250,204,21,0.24)']]) {
        const rg = c.createRadialGradient(nx, ny, 0, nx, ny, 120); rg.addColorStop(0, col); rg.addColorStop(1, 'rgba(0,0,0,0)');
        c.fillStyle = rg; c.fillRect(0, 0, w, h);
      }
    });
    g.add(new THREE.Mesh(new THREE.SphereGeometry(75, 28, 18), new THREE.MeshBasicMaterial({ map: domeTex, side: THREE.BackSide, fog: false })));
    // Reflective neural-grid floor with glowing concentric consciousness rings
    ground(g, 160, new THREE.MeshStandardMaterial({ map: tex('neon_grid', 22), color: '#6366f1', emissive: '#1e1b4b', emissiveIntensity: .65, roughness: .22, metalness: .5 }), 0);
    for (const [rad, col] of [[5.5, '#38bdf8'], [9.5, '#a855f7'], [14.5, '#facc15']]) {
      const rg = mesh(new THREE.TorusGeometry(rad, .1, 10, 48), emissive(col, 2.0), false, false);
      rg.rotation.x = Math.PI / 2; rg.position.y = .06; g.add(rg);
    }
    // 36 pulsing 3D neuron nodes + glowing axon bridges filling the 360° space
    const neurons = [];
    const r = rng(404);
    const nPos = [];
    for (let i = 0; i < 36; i++) {
      const a = (i / 36) * Math.PI * 2 + (r() - .5) * .25;
      const rad = 10 + r() * 14;
      const y = 2.0 + r() * 14.5;
      const p = new THREE.Vector3(Math.cos(a) * rad, y, Math.sin(a) * rad);
      nPos.push(p);
      const col = i % 3 === 0 ? '#38bdf8' : (i % 3 === 1 ? '#c084fc' : '#facc15');
      const nd = sph(.34 + r() * .26, emissive(col, 2.2), p.x, p.y, p.z, g, 10); nd.castShadow = false;
      neurons.push({ m: nd, ph: r() * 6.28 });
    }
    const bridgeM = new THREE.MeshBasicMaterial({ color: '#60a5fa', transparent: true, opacity: .45 });
    for (let i = 0; i < nPos.length; i++) {
      const a = nPos[i], b = nPos[(i + 2) % nPos.length];
      const d = a.distanceTo(b);
      if (d < 18) {
        const cylB = new THREE.Mesh(new THREE.CylinderGeometry(.05, .05, d, 6), bridgeM);
        cylB.position.copy(a).lerp(b, .5); cylB.lookAt(b); cylB.rotateX(Math.PI / 2); g.add(cylB);
      }
    }
    // 8 floating glowing memory/thought holographic screens circling the chamber
    const screens = [];
    for (let i = 0; i < 8; i++) {
      const a = (i / 8) * Math.PI * 2 + .2;
      const sx = Math.cos(a) * 12.5, sz = Math.sin(a) * 12.5;
      const scr = new THREE.Group(); scr.position.set(sx, 5.2 + (i % 2) * 2.2, sz); scr.lookAt(0, 5.2, 0); g.add(scr);
      box(3.4, 2.2, .12, new THREE.MeshStandardMaterial({ color: '#1e293b', emissive: i % 2 ? '#0284c7' : '#7c3aed', emissiveIntensity: .65, transparent: true, opacity: .78, roughness: .2 }), 0, 0, 0, scr);
      box(3.55, 2.35, .08, emissive(i % 2 ? '#38bdf8' : '#facc15', 1.8), 0, 0, -.06, scr);
      screens.push({ m: scr, y0: scr.position.y, ph: i * .9 });
    }
    const L1 = new THREE.PointLight('#38bdf8', 65, 55, 1.3); L1.position.set(-8, 11, 8); g.add(L1);
    const L2 = new THREE.PointLight('#c084fc', 58, 55, 1.3); L2.position.set(10, 9, -6); g.add(L2);
    const L3 = new THREE.PointLight('#fef08a', 42, 48, 1.4); L3.position.set(0, 9, 12); g.add(L3);
    return {
      group: g, interior: false, noSky: true,
      spots: { center: { pos: [0, 0, 1] }, front: { pos: [0, 0, 4.6] }, left: { pos: [-4.2, 0, 1.4], yaw: 20 }, right: { pos: [4.2, 0, 1.4], yaw: -20 } },
      walkZone: { x: [-9, 9], z: [-5, 6] }, crowd: { center: [0, 0, 6], yaw: 0 },
      update(t) {
        neurons.forEach(n => { const s = .8 + .4 * Math.sin(t * 4.5 + n.ph); n.m.scale.setScalar(s); });
        screens.forEach(s => { s.m.position.y = s.y0 + Math.sin(t * 1.8 + s.ph) * .35; });
      },
      setMood() {},
    };
  },

  // 14. Fern Diorama (Fern / Hoog / Neo 3D Documentary Topographic World Map & Architectural Skyline)
  fern_diorama() {
    const g = new THREE.Group();
    // Deep cerulean ocean base + terraced matte-clay topographic world continents
    const ocean = mesh(new THREE.PlaneGeometry(260, 260), new THREE.MeshStandardMaterial({ color: '#1b4965', roughness: .32, metalness: .18 }), false, true);
    ocean.rotation.x = -Math.PI / 2; ocean.position.y = -.85; g.add(ocean);
    // Central main continental stage plateau (warm matte sandstone clay)
    const clay1 = M('#dfd3bc', { roughness: .88 });
    const clay2 = M('#c6b89e', { roughness: .9 });
    const sageM = M('#7c9a76', { roughness: .9 });
    cyl(14.5, 16.0, .9, clay1, 0, -.45, 0, g, 18);
    // Surrounding topographic elevation mesas & neighboring continents wrapping 360°
    const mesas = [
      [-18, -14, 9, 2.2, clay2], [-9, -19, 11, 3.6, sageM], [4, -20, 12, 4.4, clay1], [17, -15, 10, 2.8, sageM],
      [-22, 2, 9, 2.5, sageM], [22, 2, 10, 3.0, clay2], [-15, 16, 10, 2.0, clay1], [15, 16, 10, 2.2, sageM],
    ];
    mesas.forEach(([x, z, r, h, mat]) => {
      cyl(r * .85, r, h, mat, x, h / 2 - .8, z, g, 10);
      cyl(r * .55, r * .72, h * .75, clay1, x + .8, h + h * .3 - .8, z - .5, g, 8);
    });
    // Clean minimalist matte-clay city skyline clusters on left & right ridges (pure Fern/Hoog vibe!)
    const bMat = M('#f3efe6', { roughness: .82 });
    const bAcc = M('#d96b38', { roughness: .75 });
    const r = rng(707);
    for (let i = 0; i < 24; i++) {
      const side = i % 2 === 0 ? -1 : 1;
      const bx = side * (9 + r() * 11), bz = -15 + r() * 14;
      const bw = 1.1 + r() * 1.4, bh = 2.5 + r() * 7.5;
      box(bw, bh, bw, i % 5 === 0 ? bAcc : bMat, bx, bh / 2, bz, g);
    }
    // 5 Glowing 3D parabolic flight / trade / missile trajectory arcs across the map + moving light pulses!
    const pulses = [];
    const arcSpecs = [
      [[-12, 1.5, -8], [12, 1.5, -10], 11, '#facc15'],
      [[-14, 1.5, 2], [10, 1.5, -13], 13, '#38bdf8'],
      [[13, 1.5, 3], [-10, 1.5, -12], 12, '#ef4444'],
      [[-8, 1.5, -15], [8, 1.5, -4], 9, '#10b981'],
    ];
    arcSpecs.forEach(([p0, p2, peakY, col], idx) => {
      const v0 = new THREE.Vector3(...p0), v2 = new THREE.Vector3(...p2);
      const mid = v0.clone().lerp(v2, .5); mid.y = peakY;
      const curve = new THREE.QuadraticBezierCurve3(v0, mid, v2);
      const tube = mesh(new THREE.TubeGeometry(curve, 28, .12, 8, false), emissive(col, 2.0), false, false);
      g.add(tube);
      // Beacon pin at endpoints
      for (const ep of [v0, v2]) {
        cyl(.08, .08, 1.6, emissive(col, 1.8), ep.x, ep.y + .6, ep.z, g, 8);
        sph(.32, emissive(col, 2.6), ep.x, ep.y + 1.5, ep.z, g, 10).castShadow = false;
      }
      const pl = sph(.38, emissive('#ffffff', 3.0), 0, 0, 0, g, 10); pl.castShadow = false;
      pulses.push({ m: pl, curve, ph: idx * .25 });
    });
    // Soft Horizon Sky & Pastel Volumetric Clouds
    const skyTex = canvasTex(512, 256, (c, w, h) => {
      const gr = c.createLinearGradient(0, 0, 0, h);
      gr.addColorStop(0, '#5fa8d3'); gr.addColorStop(0.55, '#cae9ff'); gr.addColorStop(1, '#f4e8d1');
      c.fillStyle = gr; c.fillRect(0, 0, w, h);
    });
    g.add(new THREE.Mesh(new THREE.SphereGeometry(110, 28, 16), new THREE.MeshBasicMaterial({ map: skyTex, side: THREE.BackSide, fog: false })));
    return {
      group: g, interior: false, noSky: true,
      spots: { center: { pos: [0, 0, 1.2] }, front: { pos: [0, 0, 5.0] }, left: { pos: [-4.5, 0, 1.5], yaw: 20 }, right: { pos: [4.5, 0, 1.5], yaw: -20 } },
      walkZone: { x: [-9, 9], z: [-5, 6] }, crowd: { center: [0, 0, 6.5], yaw: 0 },
      update(t) {
        for (const p of pulses) {
          const u = (t * .38 + p.ph) % 1;
          p.m.position.copy(p.curve.getPoint(u));
        }
      },
      setMood() {},
    };
  },

  // 15. Movie Set 3D (Cinematic Movie Explain / Recap Neon-Noir Miniature City Plaza — packed 360° architecture, cinema marquee, wet street & animated rain!)
  movie_set_3d() {
    const g = new THREE.Group();
    ground(g, 180, new THREE.MeshStandardMaterial({ map: tex('wet_asphalt', 16), roughness: .22, metalness: .32 }), 0);
    // Moody twilight cinematic sky dome
    const skyTex = canvasTex(512, 256, (c, w, h) => {
      const gr = c.createLinearGradient(0, 0, 0, h);
      gr.addColorStop(0, '#091124'); gr.addColorStop(0.55, '#1b2b4a'); gr.addColorStop(1, '#4c2b36');
      c.fillStyle = gr; c.fillRect(0, 0, w, h);
    });
    g.add(new THREE.Mesh(new THREE.SphereGeometry(110, 24, 16), new THREE.MeshBasicMaterial({ map: skyTex, side: THREE.BackSide, fog: false })));
    // Raised wet stone sidewalks left & right
    box(16, .32, 60, M('#2b303a', { roughness: .6 }), -14, .16, -6, g);
    box(16, .32, 60, M('#2b303a', { roughness: .6 }), 14, .16, -6, g);
    // Packed multi-story cinema buildings with lit warm amber & cyan windows wrapping ALL sides (ZERO empty sky holes!)
    const mkWinTex = (base, lit) => canvasTex(128, 256, (c, w, h) => {
      c.fillStyle = base; c.fillRect(0, 0, w, h);
      for (let y = 16; y < h - 18; y += 26) for (let x = 14; x < w - 14; x += 24) {
        c.fillStyle = ((x + y) % 3 === 0) ? lit : '#1b2232';
        c.fillRect(x, y, 14, 16);
      }
    });
    const bSpecs = [
      [-13, -16, 7.5, 18, '#1e2433', '#fbbf24'], [-5.2, -18, 7.2, 22, '#232838', '#38bdf8'],
      [3.2, -18, 7.6, 20, '#1c2230', '#f59e0b'], [11.5, -16, 7.5, 19, '#24293a', '#fb7185'],
      [-13.5, -6, 7.0, 16, '#232838', '#fbbf24'], [13.5, -6, 7.0, 17, '#1d2433', '#38bdf8'],
      [-13.5, 4, 7.0, 15, '#1e2536', '#f59e0b'], [13.5, 4, 7.0, 15, '#252a3b', '#fbbf24'],
    ];
    bSpecs.forEach(([x, z, w, h, bCol, lCol]) => {
      const tm = new THREE.MeshStandardMaterial({ map: mkWinTex(bCol, lCol), emissive: lCol, emissiveMap: mkWinTex('#000000', lCol), emissiveIntensity: .65, roughness: .7 });
      box(w, h, 7.0, tm, x, h / 2, z, g);
    });
    // Iconic Glowing "CINEMA" Marquee Sign dead-center background
    box(9.6, 2.2, 1.2, M('#7f1d1d', { roughness: .35 }), 0, 8.8, -14.2, g);
    box(9.0, 1.6, 1.3, emissive('#fef08a', 1.4), 0, 8.8, -14.1, g);
    // Warm Amber Cinema Streetlamps with Volumetric Glow Cones
    for (const [lx, lz] of [[-7.2, -8], [7.2, -8], [-7.2, 3], [7.2, 3]]) {
      cyl(.12, .16, 7.5, M('#1e293b', { metalness: .7 }), lx, 3.75, lz, g, 8);
      sph(.38, emissive('#fde047', 2.8), lx, 7.6, lz, g, 10).castShadow = false;
      const cone = mesh(new THREE.ConeGeometry(2.6, 7.4, 16, 1, true), new THREE.MeshBasicMaterial({ color: '#fbbf24', transparent: true, opacity: .09, side: THREE.DoubleSide, depthWrite: false }), false, false);
      cone.position.set(lx, 3.8, lz); g.add(cone);
    }
    // Animated falling cinematic rain / glowing atmospheric streaks
    const drops = [];
    const r = rng(808);
    const rainM = new THREE.MeshBasicMaterial({ color: '#bae6fd', transparent: true, opacity: .48 });
    for (let i = 0; i < 42; i++) {
      const dr = new THREE.Mesh(new THREE.CylinderGeometry(.02, .02, 1.3, 4), rainM);
      dr.position.set((r() - .5) * 24, r() * 16, (r() - .5) * 22);
      g.add(dr);
      drops.push({ m: dr, y0: dr.position.y, spd: 12 + r() * 8 });
    }
    const L1 = new THREE.PointLight('#fbbf24', 65, 55, 1.3); L1.position.set(0, 11, -6); g.add(L1);
    const L2 = new THREE.PointLight('#38bdf8', 52, 52, 1.3); L2.position.set(-10, 9, 8); g.add(L2);
    const L3 = new THREE.PointLight('#f43f5e', 44, 48, 1.3); L3.position.set(10, 8, 8); g.add(L3);
    return {
      group: g, interior: false, noSky: true,
      spots: { center: { pos: [0, 0, 1.2] }, front: { pos: [0, 0, 5.0] }, left: { pos: [-4.2, 0, 1.5], yaw: 20 }, right: { pos: [4.2, 0, 1.5], yaw: -20 } },
      walkZone: { x: [-8, 8], z: [-6, 6] }, crowd: { center: [0, 0, 6.5], yaw: 0 },
      update(t) {
        for (const d of drops) { d.m.position.y = ((d.y0 - t * d.spd) % 16 + 16) % 16; }
      },
      setMood() {},
    };
  },

  // ---- v4.0 HAND-INKED & CEL-SHADED 2.5D/3D STORY CINEMA WORLDS (claude-animated-shorts aesthetic!)

  // 16. Pirate Ship Deck — Full 3D painted wooden galleon deck, billowing striped sails, crimson railing, steering wheel, barrels, cannons & rolling turquoise/storm ocean + sea-stacks!
  pirate_ship(opts = {}) {
    const g = new THREE.Group();
    const storm = Boolean(opts.storm);
    // Animated rolling illustrated ocean surface
    const watTex = repHD(waterHD(storm), 28, 28);
    const ocean = mesh(new THREE.PlaneGeometry(360, 360), new THREE.MeshLambertMaterial({ map: watTex, color: storm ? '#5890e8' : '#78d2f8' }), false, true);
    ocean.rotation.x = -Math.PI / 2; ocean.position.y = -3.8; ocean.layers.set(NOINK); g.add(ocean);
    // Painted dramatic distant sea-stack islands & cliffs wrapping horizon (ZERO empty horizon!)
    const rockM = celMat({ map: repHD(stoneHD('seaRock'), 2, 2), color: storm ? '#465872' : '#d2b48c' });
    const leafM = celMat({ color: storm ? '#2a5a44' : '#58a846' });
    for (const [rx, rz, rw, rh] of [[-46, -54, 11, 24], [-22, -68, 9, 30], [26, -64, 12, 28], [52, -48, 10, 22], [-58, 12, 11, 20], [58, 14, 11, 22]]) {
      cyl(rw * .72, rw, rh, rockM, rx, rh / 2 - 4, rz, g, 8);
      sph(rw * .78, leafM, rx, rh - 3.5, rz, g, 10).scale.set(1.2, .55, 1.1);
    }
    // Painted 3-tone cumulus cloud cards on NOINK layer
    const cPal = storm ? CLOUD_GOLD : CLOUD_DAY;
    for (let i = 0; i < 8; i++) {
      const a = (i / 8) * Math.PI * 2;
      const cl = new THREE.Mesh(new THREE.PlaneGeometry(58, 28), new THREE.MeshBasicMaterial({ map: cloudHD(i + 1, cPal), transparent: true, depthWrite: false, fog: false }));
      cl.position.set(Math.cos(a) * 115, 28 + (i % 3) * 10, Math.sin(a) * 115);
      cl.lookAt(0, cl.position.y, 0); cl.layers.set(NOINK); g.add(cl);
    }

    // Swaying Wooden Galleon Ship Group!
    const ship = new THREE.Group(); g.add(ship);
    const deckM = celMat({ map: repHD(planksHD(), 6, 9) });
    const hullM = celMat({ map: repHD(planksHD(), 4, 2), color: '#8f4728' });
    const redTrimM = celMat({ color: '#c43228' });
    const goldTrimM = celMat({ color: '#e8b938' });
    // Main deck + lower hull + raised quarterdeck at stern (-z)
    box(16, 4.2, 32, hullM, 0, -2.1, -2, ship);
    box(15.2, .25, 31, deckM, 0, .05, -2, ship);
    box(15.2, 2.2, 10, hullM, 0, 1.1, -12.5, ship);
    box(15.0, .2, 9.8, deckM, 0, 2.22, -12.5, ship);
    // Crimson-and-gold gunwale bulwark railings left, right, stern & bow
    for (const sx of [-7.7, 7.7]) {
      box(.65, 2.0, 31.5, hullM, sx, 1.0, -2, ship);
      box(.85, .36, 32.0, redTrimM, sx, 2.05, -2, ship);
      box(.9, .2, 32.0, goldTrimM, sx, 1.15, -2, ship);
    }
    box(16.0, 2.0, .7, hullM, 0, 3.1, -17.3, ship);
    box(16.2, .38, .9, redTrimM, 0, 4.15, -17.3, ship);
    // Towering main mast + yardarms + billowing red-and-white striped sail!
    cyl(.52, .68, 22, hullM, 0, 11, -5.5, ship, 12);
    const yard = cyl(.24, .24, 15.5, hullM, 0, 15.5, -5.0, ship, 10); yard.rotation.z = Math.PI / 2;
    const yard2 = cyl(.2, .2, 12.5, hullM, 0, 8.8, -5.0, ship, 10); yard2.rotation.z = Math.PI / 2;
    const sailTex = canvasTex(256, 256, (c, w, h) => {
      for (let i = 0; i < 6; i++) { c.fillStyle = i % 2 === 0 ? '#f6f0e4' : '#c83228'; c.fillRect(i * (w / 6), 0, w / 6 + 1, h); }
      c.strokeStyle = 'rgba(40,24,18,0.45)'; c.lineWidth = 4; c.strokeRect(2, 2, w - 4, h - 4);
    });
    const sail = mesh(new THREE.CylinderGeometry(8.5, 8.5, 6.8, 16, 1, true, -0.75, 1.5), celMat({ map: sailTex, side: THREE.DoubleSide }), true, true);
    sail.position.set(0, 12.2, -12.6); ship.add(sail);
    // Wooden ship's wheel on quarterdeck + brass bell + clustered wooden deck barrels
    const wheelGrp = new THREE.Group(); wheelGrp.position.set(0, 3.6, -9.2); ship.add(wheelGrp);
    mesh(new THREE.TorusGeometry(1.1, .12, 8, 20), hullM); wheelGrp.add(mesh(new THREE.TorusGeometry(1.1, .12, 8, 20), hullM));
    for (let i = 0; i < 8; i++) { const sp = cyl(.06, .06, 2.7, hullM, 0, 0, 0, wheelGrp, 6); sp.rotation.z = (i * Math.PI) / 4; }
    for (const [bx, bz] of [[-5.6, -4.5], [-6.2, -2.8], [5.8, -5.0], [6.2, 2.2], [-5.8, 4.5]]) {
      cyl(.72, .65, 1.8, hullM, bx, .95, bz, ship, 12);
      const band = mesh(new THREE.TorusGeometry(.71, .06, 6, 16), celMat({ color: '#2e3440' })); band.rotation.x = Math.PI / 2; band.position.set(bx, 1.35, bz); ship.add(band);
    }
    return {
      group: g, interior: false, ink: true,
      spots: {
        center: { pos: [0, .2, 1.5] }, front: { pos: [0, .2, 5.5] },
        left: { pos: [-3.2, .2, 2.2], yaw: 20 }, right: { pos: [3.2, .2, 2.2], yaw: -20 },
        helm: { pos: [0, 2.35, -10.5] }, rail: { pos: [5.5, .2, 2.0], yaw: -75 },
      },
      walkZone: { x: [-5.5, 5.5], z: [-6, 9] }, crowd: { center: [0, .2, 6], yaw: 0 },
      update(t) {
        watTex.offset.y = (t * (storm ? 0.35 : 0.14)) % 1;
        ship.rotation.z = Math.sin(t * (storm ? 2.4 : 1.1)) * (storm ? 0.065 : 0.024);
        ship.position.y = Math.sin(t * (storm ? 2.8 : 1.3)) * (storm ? 0.38 : 0.12);
        wheelGrp.rotation.z = Math.sin(t * 1.4) * 0.45;
      },
      setMood() {},
    };
  },

  // 17. Bridge Town (1831 Painted European Riverside Town + Swaying Suspension Iron Bridge — claude-animated-shorts signature world!)
  bridge_town(opts = {}) {
    const g = new THREE.Group();
    const watTex = repHD(waterHD(false), 18, 28);
    const river = mesh(new THREE.PlaneGeometry(240, 260), new THREE.MeshLambertMaterial({ map: watTex, color: '#58b8e8' }), false, true);
    river.rotation.x = -Math.PI / 2; river.position.y = -3.6; river.layers.set(NOINK); g.add(river);
    // Stone river banks & cobbled promenade + lush park grass on left & right of river
    const stoneM = celMat({ map: repHD(stoneHD('quayHD'), 4, 2) });
    const cobbleM = celMat({ map: repHD(cobbleHD(), 6, 8) });
    const grassM = celMat({ map: repHD(grassHD(), 10, 10) });
    for (const sz of [-24, 24]) {
      box(120, 4.2, 24, stoneM, 0, -2.0, sz, g);
      box(120, .18, 24, cobbleM, 0, .1, sz, g);
      box(120, .16, 48, grassM, 0, .06, sz * 2.4, g);
    }
    // Painted storybook European gabled houses with shuttered windows (facadeHD) & terracotta/slate roofs (roofHD) on BOTH banks!
    const houseSpecs = [
      [-18, -22, 9, 10.5, 8, '#ebd8b8', '#3d6b52', '#b84f3c', false, true],
      [-8, -26, 8.5, 12.2, 8, '#e3c39d', '#2b4f78', '#465266', true, false],
      [9, -25, 9, 11.4, 8, '#f0e2c8', '#7c3232', '#c0583a', false, true],
      [19, -21, 9.5, 10.0, 8, '#d9c4a3', '#3b5c4b', '#525c6e', true, false],
      [-17, 22, 9, 11.0, 8, '#ebd8b8', '#2b4f78', '#b84f3c', true, false],
      [17, 22, 9, 11.5, 8, '#f0e2c8', '#3d6b52', '#465266', false, true],
    ];
    houseSpecs.forEach(([x, z, w, h, d, wall, shut, rcol, isBrk, isTimb], i) => {
      const fMat = celMat({ map: facadeHD(`bt_${i}`, w, h, { wall, shutter: shut, brick: isBrk, timber: isTimb, door: true }) });
      const rMat = celMat({ map: repHD(roofHD(rcol, rcol.startsWith('#4') || rcol.startsWith('#5')), 2, 2) });
      box(w, h, d, fMat, x, h / 2, z, g);
      const roof = mesh(new THREE.ConeGeometry(Math.max(w, d) * .78, 4.6, 4), rMat);
      roof.position.set(x, h + 2.3, z); roof.rotation.y = Math.PI / 4; g.add(roof);
      box(1.1, 3.2, 1.1, celMat({ map: brickHD() }), x + w * .28, h + 3.2, z - d * .15, g);
    });
    // Twin Stone Suspension Bridge Towers + Iron Cables + Dynamic Bouncing Wooden Deck!
    const towerM = celMat({ map: repHD(stoneHD('towerHD'), 2, 4) });
    const ironM = celMat({ color: '#3b4250' });
    for (const tz of [-12.5, 12.5]) {
      for (const tx of [-4.6, 4.6]) {
        box(2.0, 11.5, 2.2, towerM, tx, 5.75, tz, g);
        box(2.4, .7, 2.6, towerM, tx, 11.6, tz, g);
      }
      box(11.4, 1.8, 2.0, towerM, 0, 10.6, tz, g);
    }
    const deckGrp = new THREE.Group(); g.add(deckGrp);
    const deckM = celMat({ map: repHD(planksHD(), 3, 9) });
    box(7.8, .45, 26, deckM, 0, .05, 0, deckGrp);
    for (const rx of [-3.7, 3.7]) {
      box(.24, 1.4, 26, ironM, rx, .85, 0, deckGrp);
      // Catenary suspension iron cable + vertical hangers
      const curve = new THREE.QuadraticBezierCurve3(new THREE.Vector3(rx, 10.6, -12.5), new THREE.Vector3(rx, 3.8, 0), new THREE.Vector3(rx, 10.6, 12.5));
      deckGrp.add(mesh(new THREE.TubeGeometry(curve, 24, .18, 8, false), ironM));
      for (let hz = -10; hz <= 10; hz += 2.5) {
        const u = (hz + 12.5) / 25; const pt = curve.getPoint(u);
        cyl(.06, .06, pt.y - .8, ironM, rx, .8 + (pt.y - .8) / 2, hz, deckGrp, 6);
      }
    }
    // Painted 3-tone cumulus clouds on NOINK
    for (let i = 0; i < 6; i++) {
      const a = (i / 6) * Math.PI * 2;
      const cl = new THREE.Mesh(new THREE.PlaneGeometry(54, 26), new THREE.MeshBasicMaterial({ map: cloudHD(i + 10, CLOUD_DAY), transparent: true, depthWrite: false, fog: false }));
      cl.position.set(Math.cos(a) * 110, 32 + (i % 2) * 8, Math.sin(a) * 110);
      cl.lookAt(0, cl.position.y, 0); cl.layers.set(NOINK); g.add(cl);
    }
    const bounceAmp = opts.bounce ?? 0.35;
    const collapseAt = opts.collapseAt ?? null;
    return {
      group: g, interior: false, ink: true,
      spots: {
        center: { pos: [0, .3, 0] }, front: { pos: [0, .3, 5.0] },
        left: { pos: [-2.0, .3, 1.5], yaw: 15 }, right: { pos: [2.0, .3, 1.5], yaw: -15 },
        bank: { pos: [0, .2, 16.5] },
      },
      walkZone: { x: [-3.2, 3.2], z: [-11, 11] }, crowd: { center: [0, .3, 4], yaw: 0 },
      update(t, lt = t) {
        watTex.offset.x = (t * 0.12) % 1;
        if (collapseAt != null && lt >= collapseAt) {
          const d = Math.min(1, (lt - collapseAt) * 1.9);
          deckGrp.position.y = -d * d * 4.2;
          deckGrp.rotation.x = d * 0.24;
          deckGrp.rotation.z = Math.sin(d * 5) * 0.08;
        } else {
          deckGrp.position.y = Math.sin(t * 6.28) * bounceAmp;
          deckGrp.rotation.z = Math.sin(t * 3.14) * bounceAmp * 0.06;
        }
      },
      setMood() {},
    };
  },

  // 18. Memory Alley & Glowing Pawn Shop (Atmospheric twilight cel-shaded brick alley & warm glowing shop — short05 vibe!)
  memory_alley() {
    const g = new THREE.Group();
    const cobM = celMat({ map: repHD(cobbleHD(), 10, 12), color: '#6b7594' });
    ground(g, 160, cobM, 0);
    // Twilight indigo-purple sky dome on NOINK
    const sTex = canvasTex(512, 256, (c, w, h) => {
      const gr = c.createLinearGradient(0, 0, 0, h);
      gr.addColorStop(0, '#101430'); gr.addColorStop(0.55, '#2b2a5e'); gr.addColorStop(1, '#7a4f78');
      c.fillStyle = gr; c.fillRect(0, 0, w, h);
    });
    const dome = new THREE.Mesh(new THREE.SphereGeometry(100, 24, 16), new THREE.MeshBasicMaterial({ map: sTex, side: THREE.BackSide, fog: false }));
    dome.layers.set(NOINK); g.add(dome);
    // Left & Right warm brick city alley facades with lit shop windows
    const bMatL = celMat({ map: facadeHD('alley_L', 12, 14, { brick: true, shutter: '#24344d', lit: true, door: true }) });
    const bMatR = celMat({ map: facadeHD('alley_R', 12, 14, { wall: '#3e425e', shutter: '#7a2e2e', lit: true, door: true }) });
    box(10, 16, 28, bMatL, -11.5, 8, -4, g);
    box(10, 16, 28, bMatR, 11.5, 8, -4, g);
    box(16, 15, 6, celMat({ map: brickHD(), color: '#8f5242' }), 0, 7.5, -14, g);
    // Glowing Pawn Shop Window + Warm Amber Interior Pool (balanced exposure so dark hooded keeper & sign read razor-sharp!)
    const winTex = canvasTex(512, 256, (c, w, h) => {
      const gr = c.createRadialGradient(w * .5, h * .42, 20, w * .5, h * .5, w * .65);
      gr.addColorStop(0, '#ffd478'); gr.addColorStop(0.55, '#c97b28'); gr.addColorStop(1, '#5c3416');
      c.fillStyle = gr; c.fillRect(0, 0, w, h);
      // Warm pawnshop shelves & glowing jars silhouette inside window
      c.fillStyle = 'rgba(42,22,12,0.55)';
      c.fillRect(0, h * .34, w, 10); c.fillRect(0, h * .66, w, 10);
      for (let i = 0; i < 8; i++) {
        c.fillStyle = i % 2 ? 'rgba(255,220,120,0.45)' : 'rgba(130,210,255,0.35)';
        c.fillRect(36 + i * 58, h * .14, 24, h * .20);
        c.fillRect(52 + i * 56, h * .46, 22, h * .20);
      }
      c.strokeStyle = '#241726'; c.lineWidth = 10; c.strokeRect(5, 5, w - 10, h - 10);
    });
    const winGlow = box(9.5, 5.2, .35, new THREE.MeshBasicMaterial({ map: winTex }), 0, 4.0, -10.85, g); winGlow.layers.set(NOINK);
    const sign = textPlane(10.2, 1.5, (c, w, h) => {
      c.fillStyle = '#1d1624'; c.fillRect(0, 0, w, h);
      c.strokeStyle = '#facc15'; c.lineWidth = 10; c.strokeRect(5, 5, w - 10, h - 10);
      fitText(c, ['MEMORIES BOUGHT & SOLD'], w, h * .76, { color: '#fef08a', maxSize: 72 });
    }, { px: 280, emissiveI: .25 });
    sign.position.set(0, 7.6, -10.7); g.add(sign);
    // Warm wooden shop counter in foreground-midground
    box(7.8, 2.1, 1.8, celMat({ map: planksHD(), color: '#8c5a32' }), 0, 1.05, -5.2, g);
    const lamp = sph(.42, emissive('#ffd97a', 1.35), 0, 8.6, -4.5, g, 12); lamp.layers.set(NOINK);
    const warmL = new THREE.PointLight('#ffbd59', 36, 36, 1.4); warmL.position.set(0, 7.2, -3.2); g.add(warmL);
    const blueL = new THREE.PointLight('#60a5fa', 34, 46, 1.4); blueL.position.set(-7, 9, 8); g.add(blueL);
    return {
      group: g, interior: false, noSky: true, ink: true,
      spots: { center: { pos: [0, 0, 1.2] }, front: { pos: [0, 0, 5.0] }, left: { pos: [-3.2, 0, 1.5], yaw: 20 }, right: { pos: [3.2, 0, 1.5], yaw: -20 }, counter: { pos: [0, 0, -3.2] } },
      walkZone: { x: [-6, 6], z: [-4, 8] }, crowd: { center: [0, 0, 6], yaw: 0 },
      setMood() {},
    };
  },

  // ---- v2.1 LIVE CODEFRAMES-ANIME-SCENES 3D WORLDS (transparent shadow-catcher + live wind-swept painterly anime engine)
  anime_hillside() { return _animeStage('hillside', '#fff3c4'); },
  anime_meadow()   { return _animeStage('meadow',   '#e8ffcf'); },
  anime_forest()   { return _animeStage('deep',     '#d8ff99'); },
  anime_sunset()   { return _animeStage('sunset',   '#ffd18a'); },
  anime_autumn()   { return _animeStage('autumn',   '#ffb36b'); },
  anime_twilight() { return _animeStage('twilight', '#ff9ec8'); },
};

function _animeStage(preset, moteColor) {
  const g = new THREE.Group();
  // Transparent shadow-catcher floor so 3D characters cast real directional sunlight shadows directly onto the anime grass!
  const catchMat = new THREE.ShadowMaterial({ opacity: 0.36 });
  const fl = new THREE.Mesh(new THREE.PlaneGeometry(160, 160), catchMat);
  fl.rotation.x = -Math.PI / 2; fl.receiveShadow = true; fl.castShadow = false;
  g.add(fl);
  // Subtle drifting 3D sunlit dust motes / wind petals around the character so they sit INSIDE the anime atmosphere
  const motes = [];
  const r = rng(preset.length * 97 + 13);
  const mMat = new THREE.MeshBasicMaterial({ color: moteColor, transparent: true, opacity: 0.72 });
  for (let i = 0; i < 22; i++) {
    const m = new THREE.Mesh(new THREE.SphereGeometry(0.05 + r() * 0.05, 6, 6), mMat);
    m.position.set((r() - 0.5) * 14, 0.8 + r() * 6.5, (r() - 0.5) * 8);
    m.scale.set(1.5, 0.7, 1);
    g.add(m);
    motes.push({ m, x: m.position.x, y: m.position.y, z: m.position.z, sp: 0.9 + r() * 1.1, ph: r() * 6.28 });
  }
  return {
    group: g, interior: false, noSky: true, animeBg: preset,
    spots: { center: { pos: [0, 0, 1.2] }, front: { pos: [0, 0, 4.2] }, left: { pos: [-3.8, 0, 1.5], yaw: 20 }, right: { pos: [3.8, 0, 1.5], yaw: -20 } },
    walkZone: { x: [-8, 8], z: [-4, 5] }, crowd: { center: [0, 0, 5.5], yaw: 0 },
    update(t) {
      for (const p of motes) {
        p.m.position.x = ((p.x + t * p.sp * 1.4 + 10) % 20) - 10;
        p.m.position.y = p.y + Math.sin(t * 1.8 + p.ph) * 0.45;
        p.m.rotation.z = t * 1.6 + p.ph;
      }
    },
    setMood() {},
  };
}
export const SET_NAMES = Object.keys(SETS);
