// Blocky character builder: rounded-cylinder head with a wrapped face decal, torso with printed shirt designs,
// sleeves/hands, pants/shorts/skirt, shoes, and a library of hats, hair and accessories.
import * as THREE from 'three';
import { RoundedBoxGeometry } from 'three/addons/geometries/RoundedBoxGeometry.js';
import { M, mesh, canvasTex, tex, rng, pick, hash } from './util.js';
import { faceMaterial, faceParts, FW, FH } from './faces.js';
import { makeToonActor } from './toon-cast.js';

// ---------- shared geometry
const HEAD_R = .62, HEAD_H = 1.2;
function roundedCylinder(r, h, cr, seg = 40) {
  const pts = []; const hh = h / 2;
  pts.push(new THREE.Vector2(0, -hh));
  for (let i = 0; i <= 8; i++) { const a = -Math.PI / 2 + i / 8 * Math.PI / 2; pts.push(new THREE.Vector2(r - cr + Math.cos(a) * cr, -hh + cr + Math.sin(a) * cr)); }
  for (let i = 0; i <= 8; i++) { const a = i / 8 * Math.PI / 2; pts.push(new THREE.Vector2(r - cr + Math.cos(a) * cr, hh - cr + Math.sin(a) * cr)); }
  pts.push(new THREE.Vector2(0, hh));
  const g = new THREE.LatheGeometry(pts, seg); g.computeVertexNormals(); return g;
}
const GEO = {
  head: roundedCylinder(HEAD_R, HEAD_H, .27),
  face: new THREE.CylinderGeometry(HEAD_R + .006, HEAD_R + .006, .72, 32, 1, true, -0.9, 1.8),
  torso: new RoundedBoxGeometry(2, 2, 1, 3, .12),
  shirtDecal: new THREE.PlaneGeometry(1.92, 1.92),
  limb: new RoundedBoxGeometry(1, 2, 1, 3, .13),
  sleeveShort: new RoundedBoxGeometry(1.04, .8, 1.04, 2, .12),
  shoe: new RoundedBoxGeometry(1.04, .38, 1.18, 2, .13),
  hand: new RoundedBoxGeometry(1.02, .5, 1.02, 2, .14),
};

// ---------- shirt designs (front decal)
const shirtCache = {};
function shirtMaterial(design, main, accent) {
  const key = design + main + accent; if (shirtCache[key]) return shirtCache[key];
  const [kind, arg] = String(design).split(':');
  const t = canvasTex(256, 256, (g, w, h) => {
    g.clearRect(0, 0, w, h); g.lineCap = 'round';
    const A = accent || '#ffffff';
    switch (kind) {
      case 'stripe': g.fillStyle = A; g.fillRect(0, 96, w, 44); break;
      case 'stripes': g.fillStyle = A; for (let y = 20; y < h; y += 56) g.fillRect(0, y, w, 24); break;
      case 'number': g.fillStyle = A; g.font = "900 150px 'BS Black'"; g.textAlign = 'center'; g.textBaseline = 'middle'; g.fillText(arg || '7', w / 2, h / 2 + 8); break;
      case 'letter': g.fillStyle = A; g.beginPath(); g.arc(w / 2, h / 2 - 10, 62, 0, 7); g.fill(); g.fillStyle = main; g.font = "900 84px 'BS Black'"; g.textAlign = 'center'; g.textBaseline = 'middle'; g.fillText((arg || 'A').slice(0, 2), w / 2, h / 2 - 4); break;
      case 'star': g.fillStyle = A; g.beginPath(); for (let i = 0; i < 10; i++) { const r = i % 2 ? 30 : 70, a = -Math.PI / 2 + i * Math.PI / 5; g.lineTo(w / 2 + Math.cos(a) * r, h / 2 - 6 + Math.sin(a) * r); } g.fill(); break;
      case 'heart': g.fillStyle = A; const x = w / 2, y = h / 2; g.beginPath(); g.moveTo(x, y + 60); g.bezierCurveTo(x - 110, y - 10, x - 50, y - 90, x, y - 30); g.bezierCurveTo(x + 50, y - 90, x + 110, y - 10, x, y + 60); g.fill(); break;
      case 'suit': g.fillStyle = '#ffffff'; g.beginPath(); g.moveTo(w / 2 - 54, 0); g.lineTo(w / 2, 150); g.lineTo(w / 2 + 54, 0); g.fill(); g.fillStyle = A; g.beginPath(); g.moveTo(w / 2 - 14, 14); g.lineTo(w / 2 + 14, 14); g.lineTo(w / 2 + 20, 120); g.lineTo(w / 2, 150); g.lineTo(w / 2 - 20, 120); g.fill(); g.strokeStyle = 'rgba(0,0,0,.35)'; g.lineWidth = 6; g.beginPath(); g.moveTo(w / 2 - 54, 0); g.lineTo(w / 2 - 6, 150); g.moveTo(w / 2 + 54, 0); g.lineTo(w / 2 + 6, 150); g.stroke(); g.fillStyle = 'rgba(0,0,0,.4)'; for (const yy of [180, 220]) { g.beginPath(); g.arc(w / 2, yy, 7, 0, 7); g.fill(); } break;
      case 'hoodie': g.fillStyle = 'rgba(0,0,0,.18)'; g.beginPath(); g.roundRect(56, 150, 144, 80, 20); g.fill(); g.strokeStyle = A; g.lineWidth = 8; g.beginPath(); g.moveTo(104, 0); g.lineTo(98, 80); g.moveTo(152, 0); g.lineTo(158, 80); g.stroke(); break;
      case 'overalls': g.fillStyle = A; g.fillRect(56, 110, 144, 146); g.fillRect(56, 0, 26, 120); g.fillRect(174, 0, 26, 120); g.fillStyle = '#f4d35e'; for (const xx of [69, 187]) { g.beginPath(); g.arc(xx, 116, 9, 0, 7); g.fill(); } break;
      case 'coat': g.fillStyle = 'rgba(0,0,0,.12)'; g.fillRect(124, 0, 8, h); g.fillStyle = '#9fb3c8'; g.beginPath(); g.moveTo(w / 2 - 50, 0); g.lineTo(w / 2, 90); g.lineTo(w / 2 + 50, 0); g.fill(); g.fillStyle = 'rgba(0,0,0,.35)'; for (const yy of [120, 165, 210]) { g.beginPath(); g.arc(w / 2 + 18, yy, 7, 0, 7); g.fill(); } g.fillStyle = A; g.fillRect(150, 130, 50, 8); break;
      case 'police': g.fillStyle = '#f2c230'; g.beginPath(); for (let i = 0; i < 12; i++) { const r = i % 2 ? 16 : 30, a = -Math.PI / 2 + i * Math.PI / 6; g.lineTo(170 + Math.cos(a) * r, 80 + Math.sin(a) * r); } g.fill(); g.fillStyle = 'rgba(0,0,0,.3)'; g.fillRect(124, 0, 8, h); break;
      case 'chef': g.fillStyle = 'rgba(0,0,0,.35)'; for (const yy of [60, 120, 180]) for (const xx of [96, 160]) { g.beginPath(); g.arc(xx, yy, 8, 0, 7); g.fill(); } break;
      case 'tank': g.fillStyle = 'rgba(0,0,0,0)'; break;
      case 'tie': g.fillStyle = A; g.beginPath(); g.moveTo(w / 2 - 14, 0); g.lineTo(w / 2 + 14, 0); g.lineTo(w / 2 + 22, 150); g.lineTo(w / 2, 180); g.lineTo(w / 2 - 22, 150); g.fill(); break;
      case 'skull': g.fillStyle = A; g.beginPath(); g.arc(w / 2, 110, 56, 0, 7); g.fill(); g.fillRect(w / 2 - 34, 140, 68, 50); g.fillStyle = main; for (const s of [-1, 1]) { g.beginPath(); g.arc(w / 2 + s * 24, 110, 15, 0, 7); g.fill(); } break;
      default: break;
    }
  });
  shirtCache[key] = new THREE.MeshStandardMaterial({ map: t, transparent: true, alphaTest: .05, roughness: .6, polygonOffset: true, polygonOffsetFactor: -2, depthWrite: false });
  return shirtCache[key];
}

// ---------- presets
export const PRESETS = {
  kid: { skin: '#f5cd30', shirt: '#1fbf6a', shirtDesign: 'stripe', accent: '#ffffff', pants: '#2b4fb8', sleeves: 'long', hat: 'cap', hatColor: '#e8352e' },
  girl: { skin: '#f1c9a5', shirt: '#ff5fa2', shirtDesign: 'heart', accent: '#ffffff', pants: '#6fa8ff', sleeves: 'short', hair: 'pony', hairColor: '#5a3a1e', extras: ['blush'] },
  boy: { skin: '#c58c5c', shirt: '#2b7bf0', shirtDesign: 'number:7', accent: '#ffffff', pants: '#1f1f24', sleeves: 'short', hair: 'short', hairColor: '#1b120c' },
  dad: { skin: '#e9b98f', shirt: '#4a7fbf', shirtDesign: 'plain', pants: '#5b4a3a', sleeves: 'long', hair: 'short', hairColor: '#3b2716', beard: '#3b2716' },
  mom: { skin: '#f1c9a5', shirt: '#9b59d0', shirtDesign: 'plain', pants: '#2a2a35', sleeves: 'long', hair: 'bob', hairColor: '#6b3a1e' },
  grandma: { skin: '#f1c9a5', shirt: '#c97fb5', shirtDesign: 'plain', pants: '#7d5a8a', bottom: 'skirt', hair: 'bun', hairColor: '#d9d9d9', extras: ['glasses'] },
  grandpa: { skin: '#e9b98f', shirt: '#8a7a5a', shirtDesign: 'plain', pants: '#4a4a52', hair: 'bald', hairColor: '#dddddd', extras: ['glasses', 'stache'] },
  teacher: { skin: '#e2b48a', shirt: '#f4f4f4', shirtDesign: 'tie', accent: '#1f2b5a', pants: '#2c2c34', sleeves: 'long', hair: 'short', hairColor: '#2e1e12', beard: '#3b2716', extras: ['glasses'], bowtie: '#151515', suspenders: '#4a3a2a' },
  mayor: { skin: '#f5cd30', shirt: '#e2ad1e', shirtDesign: 'suit', accent: '#7a1414', pants: '#1d1d22', sleeves: 'long', hat: 'top', hatColor: '#141418', extras: ['stache'], shoes: '#111111' },
  boss: { skin: '#e9b98f', shirt: '#2a2d36', shirtDesign: 'suit', accent: '#c0392b', pants: '#2a2d36', sleeves: 'long', hair: 'short', hairColor: '#222', shoes: '#111111' },
  worker: { skin: '#c58c5c', shirt: '#f28c1c', shirtDesign: 'overalls', accent: '#2b4fb8', pants: '#2b4fb8', sleeves: 'none', hat: 'hard', hatColor: '#f4c20d' },
  chef: { skin: '#f1c9a5', shirt: '#ffffff', shirtDesign: 'chef', pants: '#2c2c34', sleeves: 'long', hat: 'chef', hatColor: '#ffffff', extras: ['stache'] },
  doctor: { rig: 'sculpted', skin: '#e9b98f', shirt: '#ffffff', shirtDesign: 'coat', accent: '#2a6fd6', pants: '#3a4a6a', sleeves: 'long', hair: 'short', hairColor: '#3b2716', extras: ['glasses'] },
  dentist: { skin: '#f1c9a5', shirt: '#5ec2b7', shirtDesign: 'plain', pants: '#5ec2b7', sleeves: 'short', hair: 'pony', hairColor: '#2e1e12', mask: true },
  cop: { skin: '#8a5a36', shirt: '#24407a', shirtDesign: 'police', pants: '#1c2c52', sleeves: 'long', hat: 'police', hatColor: '#1c2c52', extras: ['shades'] },
  farmer: { skin: '#e9b98f', shirt: '#c0392b', shirtDesign: 'overalls', accent: '#3a5fa8', pants: '#3a5fa8', sleeves: 'long', hat: 'cowboy', hatColor: '#c8a04a', beard: '#8a5a2b' },
  gamer: { skin: '#f5cd30', shirt: '#222428', shirtDesign: 'hoodie', accent: '#ffffff', pants: '#3a3d44', sleeves: 'long', hat: 'beanie', hatColor: '#8e44d6', headphones: '#e8352e' },
  noob: { skin: '#f5cd30', shirt: '#2a7bd8', shirtDesign: 'plain', pants: '#3cba54', sleeves: 'none', hair: 'bald' },
  king: { skin: '#f5cd30', shirt: '#8e1c2a', shirtDesign: 'plain', pants: '#3a1a40', sleeves: 'long', hat: 'crown', hatColor: '#f2c230', cape: '#b3132e', beard: '#d9d9d9' },
  robot: { skin: '#b9c2cc', shirt: '#8a96a3', shirtDesign: 'letter:R', accent: '#3fd0ff', pants: '#6b7682', sleeves: 'long', hair: 'bald', antenna: true, extras: [] },
  villain: { skin: '#a8b0a0', shirt: '#151518', shirtDesign: 'skull', accent: '#b3132e', pants: '#151518', sleeves: 'long', hair: 'spiky', hairColor: '#151518', cape: '#151518', extras: [] },
  // ---- New v2.0 Multi-Style 3D Presets (Stickman, Puppet, Mythology, Sticker, Voxel, Noir)
  stickman: { rig: 'stickman', skin: '#ffffff', shirt: '#2a6bd1', shirtDesign: 'hoodie', accent: '#ffffff', pants: '#1f2937', bottom: 'shorts', shoes: '#f8fafc', hat: 'cap_back', hatColor: '#e65100' },
  stick_hoodie: { rig: 'stickman', skin: '#ffffff', shirt: '#ec6624', shirtDesign: 'hoodie', accent: '#fff8e7', pants: '#274c77', bottom: 'shorts', shoes: '#ffffff' },
  stick_explorer: { rig: 'stickman', skin: '#ffffff', shirt: '#d97706', shirtDesign: 'plain', pants: '#4a3b2c', shoes: '#2b2118', hat: 'fedora', hatColor: '#6b4425', backpack: '#8b5a2b' },
  puppet_hero: { rig: 'puppet', skin: '#f4c79c', shirt: '#e63946', shirtDesign: 'stripe', accent: '#ffb703', pants: '#264653', shoes: '#f4a261', hair: 'spiky', hairColor: '#5c3317' },
  puppet_host: { rig: 'puppet', skin: '#74c69d', shirt: '#ffb703', shirtDesign: 'plain', pants: '#1d3557', shoes: '#e63946', bowtie: '#d62828', hair: 'afro', hairColor: '#2d6a4f' },
  puppet_professor: { rig: 'puppet', skin: '#f2d0a4', shirt: '#457b9d', shirtDesign: 'suit', accent: '#e63946', pants: '#1d3557', hair: 'bald', extras: ['glasses', 'stache'] },
  deity: { rig: 'chibi', skin: '#4ea8de', shirt: '#f4b400', shirtDesign: 'plain', pants: '#d9531e', shoes: '#f4b400', hat: 'mukut', hatColor: '#f4b400', halo: '#ffd700', scarf: '#d9531e' },
  sage: { rig: 'chibi', skin: '#e8ba8e', shirt: '#e86f2c', shirtDesign: 'plain', pants: '#d9531e', shoes: '#8b5a2b', hair: 'bun', hairColor: '#e5e5e5', beard: '#e5e5e5', halo: '#ffda6b', scarf: '#f4b400' },
  warrior: { rig: 'chibi', skin: '#dfa97a', shirt: '#9b2226', shirtDesign: 'star', accent: '#f4b400', pants: '#58181f', shoes: '#6b4425', hat: 'crown', hatColor: '#f4b400', cape: '#ae2012' },
  devotee: { rig: 'chibi', skin: '#e6b88a', shirt: '#f7c424', shirtDesign: 'plain', pants: '#fdf3e1', shoes: '#8b5a2b', hair: 'long', hairColor: '#1a1412', scarf: '#d9531e' },
  sticker_star: { rig: 'sticker', skin: '#ffe066', shirt: '#ff2e63', shirtDesign: 'star', accent: '#ffffff', pants: '#06d6a0', shoes: '#ffffff', hat: 'cap', hatColor: '#118ab2' },
  paper_anchor: { rig: 'sticker', skin: '#e6e1d6', shirt: '#2b2926', shirtDesign: 'suit', accent: '#ec6624', pants: '#1f1d1b', shoes: '#181614', hair: 'short', hairColor: '#181614', vinylColor: '#f7f3e8' },
  voxel_hero: { rig: 'voxel', skin: '#ffd166', shirt: '#00e1ff', shirtDesign: 'letter:P1', accent: '#10101c', pants: '#ff325f', shoes: '#ffd700', visor: '#00e1ff' },
  detective: { rig: 'sculpted', skin: '#e2b48a', shirt: '#3a352f', shirtDesign: 'coat', accent: '#d7263d', pants: '#1e1c1a', sleeves: 'long', hat: 'fedora', hatColor: '#2a2622', shoes: '#111111' },
  // ---- v3.0 Universal Smooth Sculpted 3D Competitor Presets (Zack D. Anatomy, Psychology, Fern/Hoog Clay, Movie Explain)
  anatomical: { rig: 'sculpted', xray: true, skin: '#7dd3fc', shirt: '#7dd3fc', pants: '#38bdf8', shoes: '#0284c7', hair: 'bald', expr: 'blank' },
  psych_human: { rig: 'sculpted', glowBrain: true, skin: '#e8c4a8', shirt: '#334155', pants: '#1e293b', shoes: '#0f172a', hair: 'short', hairColor: '#231912', expr: 'sus' },
  fern_figure: { rig: 'sculpted', clay: true, skin: '#ebe6dc', shirt: '#d96b38', pants: '#334155', shoes: '#1e293b', hair: 'bald', expr: 'blank' },
  cinema_hero: { rig: 'sculpted', skin: '#e5b895', shirt: '#1e293b', shirtDesign: 'coat', accent: '#f59e0b', pants: '#0f172a', shoes: '#111111', hair: 'spiky', hairColor: '#1b1410' },
  narrator_3d: { rig: 'sculpted', skin: '#f0c8a8', shirt: '#2563eb', shirtDesign: 'hoodie', accent: '#ffffff', pants: '#1e293b', shoes: '#f8fafc', hair: 'short', hairColor: '#2a1d14' },
  // ---- v4.0 Hand-Inked 2D Bean-Head Cartoon Cast in 3D Worlds (claude-animated-shorts engine!)
  toon_chef:      { rig: 'toon2d', outfit: 'chef' },
  toon_captain:   { rig: 'toon2d', outfit: 'captain' },
  toon_pirate:    { rig: 'toon2d', outfit: 'pirate' },
  toon_sailor:    { rig: 'toon2d', outfit: 'sailor' },
  toon_soldier:   { rig: 'toon2d', outfit: 'soldier' },
  toon_officer:   { rig: 'toon2d', outfit: 'officer' },
  toon_hoodie:    { rig: 'toon2d', outfit: 'hoodie' },
  toon_kid:       { rig: 'toon2d', outfit: 'kid' },
  toon_doctor:    { rig: 'toon2d', outfit: 'doctor' },
  toon_detective: { rig: 'toon2d', outfit: 'detective' },
  toon_hooded:    { rig: 'toon2d', outfit: 'hooded' },
  toon_king:      { rig: 'toon2d', outfit: 'king' },
  toon_villager:  { rig: 'toon2d', outfit: 'villager' },
  toon_scientist: { rig: 'toon2d', outfit: 'scientist' },
  toon_sage:      { rig: 'toon2d', outfit: 'sage' },
};
export const SKINS = ['#f5cd30', '#e9b98f', '#c58c5c', '#8a5a36', '#f1c9a5', '#5e3b24'];
export const SHIRTS = ['#e8352e', '#2b7bf0', '#f28c1c', '#8e44d6', '#ff5fa2', '#16a3a3', '#f2f2f2', '#222428', '#f4c542', '#3cba54', '#1fbf6a', '#c0392b'];
export const PANTS = ['#2b4fb8', '#1f1f24', '#4a7f2a', '#6b4a2b', '#2a6fd6', '#7d7f86', '#3a3d44'];

export function randomSpec(seed) {
  const r = rng(seed); const hk = r();
  const o = { skin: pick(r, SKINS), shirt: pick(r, SHIRTS), pants: pick(r, PANTS), sleeves: pick(r, ['long', 'short', 'none']), shirtDesign: pick(r, ['plain', 'plain', 'stripe', 'hoodie', 'number:' + (1 + (r() * 9 | 0)), 'star', 'stripes']), accent: '#ffffff' };
  if (hk < .2) Object.assign(o, { hat: 'hard', hatColor: '#f4c20d' });
  else if (hk < .36) Object.assign(o, { hat: pick(r, ['cap', 'cap_back', 'beanie']), hatColor: pick(r, SHIRTS) });
  else if (hk < .56) Object.assign(o, { hair: pick(r, ['pony', 'bob', 'long', 'buns']), hairColor: pick(r, ['#5a3a1e', '#1b120c', '#c8a04a', '#8a2a1a']) });
  else if (hk < .82) Object.assign(o, { hair: pick(r, ['short', 'spiky', 'afro']), hairColor: pick(r, ['#1b120c', '#3b2716', '#5a3a1e']) });
  if (r() < .12) o.extras = ['glasses'];
  return o;
}

// ---------- builder (multi-rig: blocky | stickman | puppet | chibi | sticker | voxel)
function outlineMesh(geo, scale = 1.07, color = '#141414') {
  const m = new THREE.Mesh(geo, new THREE.MeshBasicMaterial({ color, side: THREE.BackSide }));
  m.scale.setScalar(scale);
  m.castShadow = false;
  return m;
}

export function makeCharacter(specIn = {}, name = 'npc') {
  const spec = { ...(PRESETS[specIn.preset] || {}), ...specIn };
  const rig = spec.rig || 'blocky';
  if (rig === 'toon2d') return makeToonActor(spec, name);
  const o = { skin: rig === 'stickman' ? '#ffffff' : '#f5cd30', shirt: '#2b7bf0', pants: '#2b4fb8', shoes: '#f2f2f2', sleeves: 'long', shirtDesign: 'plain', accent: '#ffffff', expr: 'smile', ...spec, rig };
  const c = { name, spec: o, extras: [...(o.extras || [])] };
  const root = c.root = new THREE.Group(); root.name = name;
  const body = c.body = new THREE.Group(); root.add(body);            // body: whole-body rotations (fall/lie/spin)
  const hips = c.hips = new THREE.Group(); hips.position.y = 2; body.add(hips);
  const upper = c.upper = new THREE.Group(); hips.add(upper);

  const isPuppet = rig === 'puppet';
  const isFelt = isPuppet;
  const isVoxel = rig === 'voxel';
  const isStick = rig === 'stickman';
  const isChibi = rig === 'chibi';
  const isSticker = rig === 'sticker';
  const isSculpted = rig === 'sculpted';
  const isXray = isSculpted && Boolean(o.xray);
  const isClay = isSculpted && Boolean(o.clay);

  const xrayShellM = isXray
    ? new THREE.MeshStandardMaterial({ color: '#7dd3fc', emissive: '#0284c7', emissiveIntensity: 0.42, transparent: true, opacity: 0.34, roughness: 0.18, metalness: 0.1, depthWrite: false })
    : null;
  const shirtM = isXray
    ? xrayShellM
    : isClay
      ? new THREE.MeshStandardMaterial({ color: o.shirt, roughness: .88, metalness: 0 })
      : isSculpted
        ? new THREE.MeshStandardMaterial({ color: o.shirt, roughness: .42, metalness: .06 })
        : isFelt
          ? new THREE.MeshStandardMaterial({ color: o.shirt, map: tex('felt', 2), roughness: .96, metalness: 0 })
          : isVoxel
            ? new THREE.MeshStandardMaterial({ color: o.shirt, roughness: .35, metalness: .15, flatShading: true })
            : M(o.shirt, { roughness: isStick ? .75 : .5 });
  const skinM = isXray
    ? xrayShellM
    : isClay
      ? new THREE.MeshStandardMaterial({ color: o.skin || '#ebe6dc', roughness: .86, metalness: 0 })
      : isSculpted
        ? new THREE.MeshStandardMaterial({ color: o.skin, roughness: .46, metalness: .02 })
        : isFelt
          ? new THREE.MeshStandardMaterial({ color: o.skin, map: tex('felt', 2), roughness: .95 })
          : isStick
            ? new THREE.MeshStandardMaterial({ color: o.skin || '#ffffff', roughness: .85 })
            : new THREE.MeshStandardMaterial({ color: o.skin, roughness: isChibi ? .42 : .5 });
  c.skinMat = skinM;

  // ---- TORSO per rig
  if (isSculpted) {
    // Smooth organic contoured 3D human torso (Zero Roblox blockiness!)
    const tPts = [
      new THREE.Vector2(0, 0), new THREE.Vector2(.64, .06), new THREE.Vector2(.68, .32),
      new THREE.Vector2(.58, .78), new THREE.Vector2(.76, 1.38), new THREE.Vector2(.82, 1.72),
      new THREE.Vector2(.52, 1.94), new THREE.Vector2(.28, 2.02), new THREE.Vector2(0, 2.04),
    ];
    const tGeo = new THREE.LatheGeometry(tPts, 28);
    tGeo.scale(1.08, 1.0, 0.70);
    tGeo.computeVertexNormals();
    const torso = mesh(tGeo, shirtM, !isXray, true);
    upper.add(torso);
    // Smooth rounded neck column
    const nCol = mesh(new THREE.CylinderGeometry(.24, .29, .42, 18), skinM, !isXray, true);
    nCol.position.y = 2.04; upper.add(nCol);
    // Smooth rounded pelvis/hips cap
    const pelv = mesh(new THREE.SphereGeometry(.66, 20, 14), isXray ? xrayShellM : M(o.pants, { roughness: isClay ? .88 : .48 }), !isXray, true);
    pelv.scale.set(1.06, .55, .72); pelv.position.y = .04; upper.add(pelv);
    // Smooth rounded shoulder caps blended seamlessly into sculpted clavicle
    for (const s of [-1, 1]) {
      const shCap = mesh(new THREE.SphereGeometry(.26, 16, 12), shirtM, !isXray, true);
      shCap.position.set(s * .78, 1.72, 0); upper.add(shCap);
    }
    if (isXray) {
      // Zack D. Films Anatomical X-Ray Internals: glowing spine, ribcage, pulsing heart & breathing lungs!
      const boneM = new THREE.MeshStandardMaterial({ color: '#e2f1ff', emissive: '#93c5fd', emissiveIntensity: .65, roughness: .35 });
      const heartM = new THREE.MeshStandardMaterial({ color: '#ff2442', emissive: '#e11d48', emissiveIntensity: 1.5, roughness: .22 });
      const lungM = new THREE.MeshStandardMaterial({ color: '#fb7185', emissive: '#f43f5e', emissiveIntensity: .65, transparent: true, opacity: .68, roughness: .35 });
      // Spine vertebrae
      for (let vi = 0; vi < 7; vi++) {
        const vb = mesh(new THREE.CylinderGeometry(.11, .12, .18, 10), boneM, false, false);
        vb.position.set(0, .28 + vi * .25, -.16); upper.add(vb);
      }
      // 5 Ribcage arcs
      for (let ri = 0; ri < 5; ri++) {
        const rr = .42 + Math.sin((ri / 4) * Math.PI) * .14;
        const rib = mesh(new THREE.TorusGeometry(rr, .035, 8, 22, Math.PI * 1.65), boneM, false, false);
        rib.rotation.x = Math.PI / 2; rib.rotation.z = -Math.PI * 0.32;
        rib.position.set(0, .86 + ri * .21, .02); rib.scale.set(1.15, .72, 1);
        upper.add(rib);
      }
      // Pulsing anatomical heart (left-of-center chest)
      const hGrp = new THREE.Group(); hGrp.position.set(.14, 1.32, .12); upper.add(hGrp);
      const hMain = mesh(new THREE.SphereGeometry(.23, 16, 12), heartM, false, false); hMain.scale.set(.85, 1.18, .85); hGrp.add(hMain);
      const hAorta = mesh(new THREE.TorusGeometry(.14, .05, 8, 16, Math.PI), heartM, false, false); hAorta.position.set(0, .22, 0); hGrp.add(hAorta);
      c.xrayHeart = hGrp;
      // Glowing paired lungs
      for (const s of [-1, 1]) {
        const lg = mesh(new THREE.SphereGeometry(.26, 14, 12), lungM, false, false);
        lg.scale.set(.75, 1.48, .72); lg.position.set(s * .34, 1.32, -.02); upper.add(lg);
      }
    } else if (!isClay && o.shirtDesign && o.shirtDesign !== 'plain') {
      const d = new THREE.Mesh(new THREE.PlaneGeometry(1.18, 1.42), shirtMaterial(o.shirtDesign, o.shirt, o.accent));
      d.position.set(0, 1.12, .57); upper.add(d);
    }
  } else if (isStick) {
    const inkM = M('#161618', { roughness: .8 });
    const spine = mesh(new THREE.CylinderGeometry(.13, .13, 2.0, 12), inkM); spine.position.y = 1.0; upper.add(spine);
    if (!o.bare) {
      const hGeo = new RoundedBoxGeometry(1.55, 1.75, .78, 3, .22);
      const hoodie = mesh(hGeo, shirtM); hoodie.position.y = 1.02; upper.add(hoodie);
      const ol = outlineMesh(hGeo, 1.06, '#141414'); ol.position.y = 1.02; upper.add(ol);
      if (o.shirtDesign && o.shirtDesign !== 'plain') {
        const d = new THREE.Mesh(new THREE.PlaneGeometry(1.42, 1.55), shirtMaterial(o.shirtDesign, o.shirt, o.accent));
        d.position.set(0, 1.02, .40); upper.add(d);
      }
    }
  } else if (isPuppet) {
    const pts = [new THREE.Vector2(0, 0), new THREE.Vector2(.88, .12), new THREE.Vector2(1.02, .65), new THREE.Vector2(.86, 1.5), new THREE.Vector2(.55, 1.95), new THREE.Vector2(0, 2.0)];
    const pGeo = new THREE.LatheGeometry(pts, 28);
    const torso = mesh(pGeo, shirtM); upper.add(torso);
    const collar = mesh(new THREE.TorusGeometry(.56, .11, 10, 24), M(o.accent || '#ffffff', { roughness: .95 }));
    collar.rotation.x = Math.PI / 2; collar.position.y = 1.92; upper.add(collar);
  } else if (isChibi) {
    // Smooth organic chibi mythology torso (rounded kurta/dhoti silhouette, zero Roblox blocks!)
    const cPts = [new THREE.Vector2(0, 0), new THREE.Vector2(.82, .08), new THREE.Vector2(.88, .55), new THREE.Vector2(.78, 1.38), new THREE.Vector2(.64, 1.82), new THREE.Vector2(.36, 1.98), new THREE.Vector2(0, 2.0)];
    const tGeo = new THREE.LatheGeometry(cPts, 28); tGeo.scale(1.06, 1.0, .82); tGeo.computeVertexNormals();
    const torso = mesh(tGeo, shirtM); upper.add(torso);
    if (o.scarf) {
      const scM = M(o.scarf, { roughness: .5 });
      const st = mesh(new THREE.TorusGeometry(.58, .13, 12, 24), scM); st.rotation.x = Math.PI / 2; st.position.y = 1.82; upper.add(st);
      const drape = mesh(new THREE.CylinderGeometry(.18, .24, 1.45, 14), scM); drape.scale.set(1.2, 1, .42); drape.position.set(.62, 1.12, .52); drape.rotation.z = -.22; upper.add(drape);
    }
    if (o.shirtDesign && o.shirtDesign !== 'plain') {
      const d = new THREE.Mesh(new THREE.PlaneGeometry(1.15, 1.25), shirtMaterial(o.shirtDesign, o.shirt, o.accent));
      d.position.set(0, 1.02, .72); upper.add(d);
    }
  } else if (isVoxel) {
    const torso = mesh(new THREE.BoxGeometry(1.9, 1.9, 1.0), shirtM); torso.position.y = 1; upper.add(torso);
    const core = new THREE.Mesh(new THREE.BoxGeometry(.7, .7, 1.06), new THREE.MeshStandardMaterial({ color: o.accent || '#ffd700', emissive: o.accent || '#ffd700', emissiveIntensity: 1.4 }));
    core.position.set(0, 1.15, 0); upper.add(core);
  } else {
    const torso = mesh(GEO.torso, shirtM); torso.position.y = 1; upper.add(torso);
    if (o.shirtDesign && o.shirtDesign !== 'plain') { const d = new THREE.Mesh(GEO.shirtDecal, shirtMaterial(o.shirtDesign, o.shirt, o.accent)); d.position.set(0, 1, .505); upper.add(d); }
  }

  // Vinyl die-cut white backing plate for Sticker / Paper-Standee 3D style
  if (isSticker) {
    const vinylM = new THREE.MeshStandardMaterial({ color: o.vinylColor || '#ffffff', roughness: .22, metalness: .05 });
    const plate = mesh(new RoundedBoxGeometry(3.15, 4.75, .18, 3, .45), vinylM);
    plate.position.set(0, .95, -.62);
    upper.add(plate);
  }

  if (o.bowtie) for (const s of [-1, 1]) { const b = mesh(new THREE.BoxGeometry(.32, .26, .1), M(o.bowtie)); b.position.set(s * .19, 1.86, .54); b.rotation.z = s * .35; upper.add(b); }
  if (o.suspenders) for (const s of [-.55, .55]) { const b = mesh(new THREE.BoxGeometry(.18, 2.02, 1.03), M(o.suspenders)); b.position.set(s, 1, 0); upper.add(b); }
  if (o.backpack) { const b = mesh(new RoundedBoxGeometry(1.5, 1.5, .6, 2, .15), M(o.backpack)); b.position.set(0, 1.1, -.75); upper.add(b); }
  if (o.cape) { const cp = mesh(new THREE.BoxGeometry(2.1, 3.2, .08), M(o.cape, { side: THREE.DoubleSide })); cp.position.set(0, .45, -.56); cp.rotation.x = .08; upper.add(cp); c.cape = cp; }

  // ---- HEAD & FACE per rig
  const neck = c.neck = new THREE.Group(); neck.position.y = isSculpted ? 2.18 : (isChibi ? 1.98 : 2.02); upper.add(neck);
  let head;
  if (isSculpted) {
    // Smooth organic sculpted 3D human head (oval cranium + subtle jaw + ears)
    const hGeo = new THREE.SphereGeometry(.56, 32, 24);
    head = mesh(hGeo, skinM, !isXray, true); head.scale.set(.92, 1.12, .98); head.position.y = .62; neck.add(head);
    for (const s of [-1, 1]) {
      const ear = mesh(new THREE.SphereGeometry(.12, 10, 8), skinM, !isXray, true);
      ear.scale.set(.5, 1.15, .7); ear.position.set(s * .52, .58, -.02); neck.add(ear);
    }
    if (isXray || o.glowBrain) {
      // Glowing internal 3D brain lobes visible inside translucent skull (or floating halo for psychology)
      const brM = new THREE.MeshStandardMaterial({ color: '#ff6b9d', emissive: '#f43f5e', emissiveIntensity: 1.4, roughness: .3 });
      const bGrp = new THREE.Group(); bGrp.position.set(0, isXray ? .72 : 1.45, 0); neck.add(bGrp);
      const bScale = isXray ? 1.0 : 0.72;
      for (const s of [-1, 1]) {
        const lobe = mesh(new THREE.SphereGeometry(.22 * bScale, 14, 12), brM, false, false);
        lobe.scale.set(.85, .95, 1.25); lobe.position.set(s * .14 * bScale, 0, -.02); bGrp.add(lobe);
      }
      c.xrayBrain = bGrp;
    }
    if (!isXray && !isClay) {
      c.face = new THREE.Mesh(new THREE.CylinderGeometry(.55, .55, .64, 32, 1, true, -.82, 1.64), faceMaterial(faceParts(o.expr, c.extras)));
      c.face.position.set(0, .58, .03); neck.add(c.face);
    } else {
      // Dummy invisible face mesh so applyFace() never throws
      c.face = new THREE.Mesh(new THREE.PlaneGeometry(.01, .01), new THREE.MeshBasicMaterial({ visible: false }));
      neck.add(c.face);
    }
  } else if (isStick) {
    const hGeo = new THREE.SphereGeometry(.72, 28, 20);
    head = mesh(hGeo, skinM); head.position.y = .7; neck.add(head);
    const ol = outlineMesh(hGeo, 1.08, '#141414'); ol.position.y = .7; neck.add(ol);
    c.face = new THREE.Mesh(new THREE.CylinderGeometry(.73, .73, .72, 32, 1, true, -.9, 1.8), faceMaterial(faceParts(o.expr, c.extras)));
    c.face.position.y = .7; neck.add(c.face);
  } else if (isPuppet) {
    const hGeo = new THREE.SphereGeometry(.76, 28, 22);
    head = mesh(hGeo, skinM); head.position.y = .74; head.scale.set(1.06, .96, 1.0); neck.add(head);
    const nose = mesh(new THREE.SphereGeometry(.16, 16, 12), M(o.noseColor || '#e76f51', { roughness: .92 }));
    nose.position.set(0, .64, .75); neck.add(nose);
    c.face = new THREE.Mesh(new THREE.CylinderGeometry(.81, .81, .76, 32, 1, true, -.9, 1.8), faceMaterial(faceParts(o.expr, c.extras)));
    c.face.position.y = .76; neck.add(c.face);
  } else if (isChibi) {
    const hGeo = new THREE.SphereGeometry(.82, 32, 24);
    head = mesh(hGeo, skinM); head.position.y = .8; neck.add(head);
    c.face = new THREE.Mesh(new THREE.CylinderGeometry(.83, .83, .78, 32, 1, true, -.85, 1.7), faceMaterial(faceParts(o.expr, c.extras)));
    c.face.position.y = .76; neck.add(c.face);
    if (o.halo) {
      const hMat = new THREE.MeshStandardMaterial({ color: o.halo, emissive: o.halo, emissiveIntensity: 2.2, roughness: .2 });
      const halo = mesh(new THREE.TorusGeometry(1.18, .06, 12, 36), hMat, false, false);
      halo.position.set(0, .95, -.68); neck.add(halo); c.halo = halo;
    }
  } else if (isVoxel) {
    head = mesh(new THREE.BoxGeometry(1.36, 1.32, 1.32), skinM); head.position.y = .66; neck.add(head);
    c.face = new THREE.Mesh(new THREE.PlaneGeometry(1.24, .88), faceMaterial(faceParts(o.expr, c.extras)));
    c.face.position.set(0, .66, .67); neck.add(c.face);
    if (o.visor) {
      const vis = mesh(new THREE.BoxGeometry(1.4, .34, .18), new THREE.MeshStandardMaterial({ color: o.visor, emissive: o.visor, emissiveIntensity: 1.8, transparent: true, opacity: .65 }));
      vis.position.set(0, .82, .64); neck.add(vis);
    }
  } else {
    head = mesh(GEO.head, skinM); head.position.y = .6; neck.add(head);
    c.face = new THREE.Mesh(GEO.face, faceMaterial(faceParts(o.expr, c.extras))); c.face.position.y = .6; neck.add(c.face);
  }
  c.head = head;

  if (o.beard) { const b = mesh(new RoundedBoxGeometry(1.18, .5, .5, 2, .2), M(o.beard)); b.position.set(0, .18, .42); neck.add(b); }
  if (o.mask) { const mk = mesh(new THREE.CylinderGeometry(HEAD_R + .02, HEAD_R + .02, .34, 24, 1, true, -1.0, 2.0), M('#cfe9f2', { side: THREE.DoubleSide })); mk.position.y = .36; neck.add(mk); }
  if (o.antenna) { const a = mesh(new THREE.CylinderGeometry(.04, .04, .6, 8), M('#555')); a.position.y = 1.5; neck.add(a); const b = mesh(new THREE.SphereGeometry(.12, 12, 8), new THREE.MeshStandardMaterial({ color: '#ff4040', emissive: '#ff2020', emissiveIntensity: 1.5 })); b.position.y = 1.82; neck.add(b); }
  if (o.router) { const rg = new THREE.Group(); rg.position.y = 1.22; neck.add(rg); const rbx = mesh(new THREE.BoxGeometry(1.9, .45, 1.3), M('#f2f2f2', { roughness: .4 })); rbx.position.y = .22; rg.add(rbx);
    for (const x of [-.7, -.25, .25, .7]) { const an = mesh(new THREE.CylinderGeometry(.05, .05, 1.3, 8), M('#222')); an.position.set(x, 1.0, -.45); an.rotation.x = -.12; rg.add(an); }
    for (let i = 0; i < 4; i++) { const l = new THREE.Mesh(new THREE.PlaneGeometry(.11, .07), new THREE.MeshStandardMaterial({ color: '#3cff7a', emissive: '#3cff7a', emissiveIntensity: 2 })); l.position.set(-.5 + i * .3, .26, .66); rg.add(l); } }
  if (o.headphones) { const hm = M(o.headphones); const band = mesh(new THREE.TorusGeometry(.7, .07, 8, 24, Math.PI), hm); band.position.y = .72; neck.add(band); for (const s of [-1, 1]) { const cup = mesh(new THREE.CylinderGeometry(.24, .24, .2, 16), hm); cup.rotation.z = Math.PI / 2; cup.position.set(s * .7, .62, 0); neck.add(cup); } }
  addHeadwear(neck, o);

  // ---- ARMS (pivot at shoulder)
  const mkArm = (sx) => {
    const p = new THREE.Group(); p.position.set(sx * (isSculpted ? .84 : isStick ? 1.05 : isPuppet ? 1.15 : isChibi ? 1.25 : 1.5), isSculpted ? 1.74 : 1.85, 0); p.rotation.order = 'YXZ'; upper.add(p);
    if (isSculpted) {
      const upperArm = mesh(new THREE.CylinderGeometry(.22, .19, .92, 16), shirtM, !isXray, true); upperArm.position.y = -.46; p.add(upperArm);
      const elbow = mesh(new THREE.SphereGeometry(.19, 14, 10), o.sleeves === 'long' ? shirtM : skinM, !isXray, true); elbow.position.y = -.92; p.add(elbow);
      const foreArm = mesh(new THREE.CylinderGeometry(.18, .15, .86, 16), o.sleeves === 'long' ? shirtM : skinM, !isXray, true); foreArm.position.y = -1.35; p.add(foreArm);
      const handS = mesh(new THREE.SphereGeometry(.18, 14, 12), skinM, !isXray, true); handS.scale.set(.88, 1.15, .75); handS.position.y = -1.82; p.add(handS);
    } else if (isStick) {
      const inkM = M('#161618', { roughness: .8 });
      const a = mesh(new THREE.CylinderGeometry(.11, .11, 1.85, 12), inkM); a.position.y = -.9; p.add(a);
      if (!o.bare) { const sl = mesh(new THREE.CylinderGeometry(.22, .20, .72, 12), shirtM); sl.position.y = -.28; p.add(sl); }
      const h = mesh(new THREE.SphereGeometry(.18, 12, 10), inkM); h.position.y = -1.85; p.add(h);
    } else if (isChibi) {
      const shCap = mesh(new THREE.SphereGeometry(.3, 14, 12), shirtM); shCap.position.y = -.04; p.add(shCap);
      const a = mesh(new THREE.CylinderGeometry(.26, .22, 1.55, 16), shirtM); a.position.y = -.82; p.add(a);
      const cuff = mesh(new THREE.TorusGeometry(.23, .06, 8, 16), M('#f4b400', { metalness: .75, roughness: .25 })); cuff.rotation.x = Math.PI / 2; cuff.position.y = -1.52; p.add(cuff);
      const h = mesh(new THREE.SphereGeometry(.26, 14, 12), skinM); h.position.y = -1.72; p.add(h);
    } else if (isPuppet) {
      const a = mesh(new THREE.CylinderGeometry(.26, .22, 1.65, 14), shirtM); a.position.y = -.82; p.add(a);
      const h = mesh(new THREE.SphereGeometry(.32, 14, 12), skinM); h.position.y = -1.72; p.add(h);
    } else if (isVoxel) {
      const a = mesh(new THREE.BoxGeometry(.82, 1.9, .82), o.sleeves === 'long' ? shirtM : skinM); a.position.y = -.85; p.add(a);
    } else {
      const a = mesh(GEO.limb, o.sleeves === 'long' ? shirtM : skinM); a.position.y = -.85; p.add(a);
      if (o.sleeves === 'short') { const s = mesh(GEO.sleeveShort, shirtM); s.position.y = -.25; p.add(s); }
      if (o.sleeves === 'long') { const h = mesh(GEO.hand, skinM); h.position.y = -1.62; p.add(h); }
    }
    const hand = new THREE.Group(); hand.position.set(0, -1.9, 0); p.add(hand); p.userData.hand = hand;
    return p;
  };
  c.armL = mkArm(1); c.armR = mkArm(-1);

  // ---- LEGS
  const pantsM = isXray ? xrayShellM : (isFelt ? new THREE.MeshStandardMaterial({ color: o.pants, map: tex('felt', 2), roughness: .96 }) : M(o.pants, { roughness: isClay ? .88 : .5 }));
  const mkLeg = (sx) => {
    const p = new THREE.Group(); p.position.set(sx * (isSculpted ? .36 : isStick ? .42 : .5), 0, 0); hips.add(p);
    const inner = new THREE.Group(); p.add(inner); p.userData.inner = inner; // scaled for long/short legs
    if (isSculpted) {
      const thigh = mesh(new THREE.CylinderGeometry(.28, .23, .98, 16), pantsM, !isXray, true); thigh.position.y = -.49; inner.add(thigh);
      const knee = mesh(new THREE.SphereGeometry(.22, 14, 10), pantsM, !isXray, true); knee.position.y = -.98; inner.add(knee);
      const calf = mesh(new THREE.CylinderGeometry(.21, .16, .88, 16), pantsM, !isXray, true); calf.position.y = -1.42; inner.add(calf);
      const s = mesh(new THREE.SphereGeometry(.24, 14, 10), isXray ? xrayShellM : M(o.shoes, { roughness: isClay ? .85 : .42 }), !isXray, true);
      s.scale.set(.95, .62, 1.65); s.position.set(0, -1.84, .14); p.add(s); p.userData.shoe = s;
    } else if (isStick) {
      const inkM = M('#161618', { roughness: .8 });
      const l = mesh(new THREE.CylinderGeometry(.11, .11, 1.9, 12), inkM); l.position.y = -.95; inner.add(l);
      if (!o.bare) { const sh = mesh(new THREE.CylinderGeometry(.24, .26, .68, 12), pantsM); sh.position.y = -.32; p.add(sh); }
      const s = mesh(new RoundedBoxGeometry(.44, .28, .72, 2, .12), M(o.shoes)); s.position.set(0, -1.86, .14); p.add(s); p.userData.shoe = s;
    } else if (isChibi) {
      const l = mesh(new THREE.CylinderGeometry(.36, .28, 1.72, 16), pantsM); l.position.y = -.88; inner.add(l);
      const s = mesh(new THREE.SphereGeometry(.34, 14, 10), M(o.shoes, { roughness: .4 })); s.scale.set(1, .6, 1.45); s.position.set(0, -1.82, .12); p.add(s); p.userData.shoe = s;
    } else if (isPuppet) {
      const l = mesh(new THREE.CylinderGeometry(.32, .28, 1.75, 14), pantsM); l.position.y = -.9; inner.add(l);
      const s = mesh(new THREE.SphereGeometry(.42, 14, 10), M(o.shoes, { roughness: .9 })); s.scale.set(1, .65, 1.35); s.position.set(0, -1.82, .12); p.add(s); p.userData.shoe = s;
    } else if (isVoxel) {
      const l = mesh(new THREE.BoxGeometry(.9, 1.95, .9), pantsM); l.position.y = -.98; inner.add(l);
      const s = mesh(new THREE.BoxGeometry(.96, .38, 1.12), M(o.shoes)); s.position.set(0, -1.82, .08); p.add(s); p.userData.shoe = s;
    } else {
      if (o.bottom === 'shorts') { const l = mesh(GEO.limb, skinM); l.position.y = -1; inner.add(l); const s = mesh(new RoundedBoxGeometry(1.03, .9, 1.03, 2, .12), pantsM); s.position.y = -.42; p.add(s); }
      else { const l = mesh(GEO.limb, pantsM); l.position.y = -1; inner.add(l); }
      const s = mesh(GEO.shoe, M(o.shoes)); s.position.set(0, -1.82, .07); p.add(s); p.userData.shoe = s;
    }
    return p;
  };
  c.legL = mkLeg(1); c.legR = mkLeg(-1);
  if (o.bottom === 'skirt') { const sk = mesh(new THREE.CylinderGeometry(1.05, 1.45, 1.2, 24), pantsM); sk.position.y = -.5; hips.add(sk); }
  root.traverse(m => { if (m.isMesh && m !== c.face && m.material?.side !== THREE.BackSide) { m.castShadow = true; } });
  c.held = {};
  return c;
}

// leg length: 1 = normal, 12 = twelve times longer, 0.02 = almost none. The pose lifts the hips to match.
export function setLegs(c, L) {
  L = Math.max(.02, L); c.legLen = L;
  for (const leg of [c.legL, c.legR]) { leg.userData.inner.scale.y = L; leg.userData.shoe.position.y = -1.82 * L - .18 * (1 - Math.min(1, L)); }
}

function addHeadwear(neck, o) {
  const top = 1.2; const hc = o.hatColor || '#333';
  const H = (geo, mat, y, x = 0, z = 0) => { const m = mesh(geo, mat); m.position.set(x, y, z); neck.add(m); return m; };
  switch (o.hat) {
    case 'cap': case 'cap_back': { H(new THREE.SphereGeometry(.68, 22, 12, 0, Math.PI * 2, 0, Math.PI / 2), M(hc), top - .06).scale.y = .78; const br = H(new THREE.BoxGeometry(1.0, .07, .78), M(o.brimColor || hc), top - .03, 0, o.hat === 'cap' ? .82 : -.82); void br; break; }
    case 'beanie': { H(new THREE.SphereGeometry(.69, 22, 14, 0, Math.PI * 2, 0, Math.PI / 2), M(hc, { roughness: .9 }), top - .12).scale.y = .95; H(new THREE.CylinderGeometry(.7, .7, .26, 24), M(hc, { roughness: .9 }), top - .06); H(new THREE.SphereGeometry(.16, 12, 8), M('#ffffff', { roughness: 1 }), top + .56); break; }
    case 'top': { H(new THREE.CylinderGeometry(.56, .56, 1.25, 28), M(hc, { roughness: .35 }), top + .58); H(new THREE.CylinderGeometry(.96, .96, .08, 28), M(hc, { roughness: .35 }), top - .03); H(new THREE.CylinderGeometry(.575, .575, .24, 28), M(o.bandColor || '#d4a017', { metalness: .6, roughness: .3 }), top + .14); break; }
    case 'fedora': { H(new THREE.CylinderGeometry(.55, .63, .6, 24), M(hc, { roughness: .6 }), top + .27); const b = H(new THREE.CylinderGeometry(1.06, 1.06, .07, 28), M(hc, { roughness: .6 }), top); b.rotation.x = .08; H(new THREE.CylinderGeometry(.635, .635, .14, 24), M('#111'), top + .05); break; }
    case 'hard': { H(new THREE.SphereGeometry(.73, 22, 12, 0, Math.PI * 2, 0, Math.PI / 2), M(hc, { roughness: .3 }), top - .07).scale.y = .82; H(new THREE.CylinderGeometry(.9, .9, .07, 26), M(hc, { roughness: .3 }), top - .05); H(new THREE.BoxGeometry(.18, .12, 1.44), M('#41a7ff'), top + .5); break; }
    case 'crown': { const g = new THREE.CylinderGeometry(.62, .62, .5, 10, 1, true); H(g, M(hc, { metalness: .8, roughness: .25, side: THREE.DoubleSide }), top + .2); for (let i = 0; i < 5; i++) { const a = i / 5 * Math.PI * 2; const s = H(new THREE.ConeGeometry(.14, .34, 4), M(hc, { metalness: .8, roughness: .25 }), top + .58, Math.sin(a) * .58, Math.cos(a) * .58); void s; } H(new THREE.SphereGeometry(.11, 10, 8), M('#e8352e', { roughness: .2 }), top + .2, 0, .63); break; }
    case 'mukut': { // Sacred golden mythology crown + morpankh peacock feather
      const gold = M(hc || '#f4b400', { metalness: .85, roughness: .22 });
      H(new THREE.CylinderGeometry(.48, .72, .85, 16), gold, top + .42);
      H(new THREE.ConeGeometry(.38, .65, 12), gold, top + 1.05);
      H(new THREE.SphereGeometry(.13, 12, 8), M('#d92638', { emissive: '#a01020', emissiveIntensity: .6, roughness: .15 }), top + .34, 0, .68);
      // Peacock feather (morpankh)
      const stem = H(new THREE.CylinderGeometry(.03, .03, 1.25, 8), M('#2e8b57'), top + 1.15, .38, -.08); stem.rotation.z = -.32;
      const eye1 = H(new THREE.SphereGeometry(.26, 12, 10), M('#0ea5e9', { emissive: '#0284c7', emissiveIntensity: .5 }), top + 1.72, .58, -.08); eye1.scale.set(1, 1.35, .35);
      const eye2 = H(new THREE.SphereGeometry(.13, 10, 8), M('#1e1b4b'), top + 1.74, .58, .02); eye2.scale.set(1, 1.25, .4);
      break;
    }
    case 'chef': { H(new THREE.CylinderGeometry(.66, .6, .7, 24), M('#ffffff'), top + .3); H(new THREE.SphereGeometry(.82, 20, 12), M('#ffffff'), top + .82).scale.y = .6; break; }
    case 'police': { H(new THREE.CylinderGeometry(.74, .64, .42, 24), M(hc), top + .16); const v = H(new THREE.BoxGeometry(1.0, .06, .5), M('#111'), top - .02, 0, .7); v.rotation.x = .2; H(new THREE.CylinderGeometry(.12, .12, .04, 12), M('#f2c230', { metalness: .7 }), top + .2, 0, .66).rotation.x = Math.PI / 2; break; }
    case 'cowboy': { H(new THREE.CylinderGeometry(.5, .62, .6, 22), M(hc), top + .27); const b = H(new THREE.TorusGeometry(.95, .14, 8, 28), M(hc), top); b.rotation.x = Math.PI / 2; b.scale.set(1, 1.2, .5); H(new THREE.CylinderGeometry(.96, .96, .05, 28), M(hc), top - .02); break; }
    case 'party': { const cone = H(new THREE.ConeGeometry(.45, 1.1, 20), M(hc), top + .5); cone.rotation.z = .15; H(new THREE.SphereGeometry(.12, 10, 8), M('#ffffff'), top + 1.06, -.08); break; }
    case 'bunny': { for (const s of [-1, 1]) { const e = H(new RoundedBoxGeometry(.28, 1.0, .14, 2, .07), M(hc || '#fff'), top + .55, s * .3); e.rotation.z = -s * .15; } break; }
  }
  if (o.hat) return;
  const hm = M(o.hairColor || '#2a1a0e', { roughness: .7 });
  if (o.rig === 'sculpted' && o.hair && o.hair !== 'bald') {
    // Smooth organic sculpted hair cap tailored for the oval sculpted head (zero blocky slab!)
    const cap = H(new THREE.SphereGeometry(.56, 24, 16, 0, Math.PI * 2, 0, Math.PI * .56), hm, .72, 0, -.03);
    cap.scale.set(.96, 1.08, 1.02);
    if (o.hair === 'spiky') {
      for (let i = 0; i < 6; i++) { const sp = H(new THREE.ConeGeometry(.14, .42, 6), hm, 1.25, (i % 3 - 1) * .22, (i < 3 ? .14 : -.18)); sp.rotation.x = -.25; }
    } else if (o.hair === 'long' || o.hair === 'bob') {
      H(new THREE.CylinderGeometry(.52, .56, o.hair === 'long' ? 1.3 : .75, 20), hm, o.hair === 'long' ? .1 : .35, 0, -.14);
    } else {
      // Swept stylish front fringe wave
      const wave = H(new THREE.SphereGeometry(.28, 14, 10), hm, 1.18, .12, .24); wave.scale.set(1.5, .55, .95);
    }
    return;
  }
  switch (o.hair) {
    case 'short': H(new RoundedBoxGeometry(1.36, .36, 1.36, 2, .16), hm, top - .02); H(new RoundedBoxGeometry(1.36, .7, .3, 2, .1), hm, .82, 0, -.55); break;
    case 'spiky': H(new RoundedBoxGeometry(1.34, .3, 1.34, 2, .12), hm, top - .04); for (let i = 0; i < 7; i++) { const sp = H(new THREE.ConeGeometry(.22, .6, 5), hm, top + .3, (i % 4 - 1.5) * .3, (i < 4 ? .2 : -.25)); sp.rotation.x = -.3; } break;
    case 'bob': H(new RoundedBoxGeometry(1.42, .5, 1.42, 2, .2), hm, top - .02); H(new RoundedBoxGeometry(1.44, 1.05, .34, 2, .12), hm, .62, 0, -.58); for (const s of [-1, 1]) H(new RoundedBoxGeometry(.24, 1.0, 1.2, 2, .1), hm, .65, s * .68, -.05); break;
    case 'pony': H(new RoundedBoxGeometry(1.38, .5, 1.38, 2, .2), hm, top); H(new RoundedBoxGeometry(1.38, 1.2, .34, 2, .12), hm, .66, 0, -.56); { const p = H(new THREE.CylinderGeometry(.24, .1, 1.7, 10), hm, .3, 0, -.88); p.rotation.x = .25; } break;
    case 'long': H(new RoundedBoxGeometry(1.42, .5, 1.42, 2, .2), hm, top); H(new RoundedBoxGeometry(1.5, 2.3, .4, 2, .14), hm, .1, 0, -.56); for (const s of [-1, 1]) H(new RoundedBoxGeometry(.26, 1.7, .9, 2, .1), hm, .25, s * .7, -.2); break;
    case 'buns': H(new RoundedBoxGeometry(1.38, .45, 1.38, 2, .2), hm, top); for (const s of [-1, 1]) H(new THREE.SphereGeometry(.34, 14, 10), hm, top + .3, s * .55, -.1); break;
    case 'bun': H(new RoundedBoxGeometry(1.38, .45, 1.38, 2, .2), hm, top); H(new THREE.SphereGeometry(.42, 14, 10), hm, top + .38, 0, -.2); break;
    case 'afro': H(new THREE.SphereGeometry(.95, 18, 14), M(o.hairColor || '#1b120c', { roughness: 1 }), top + .05).scale.set(1, .85, 1); break;
    case 'mohawk': for (let i = 0; i < 5; i++) H(new THREE.BoxGeometry(.18, .5, .3), hm, top + .2, 0, .5 - i * .26); break;
    case 'bald': default: break;
  }
}

// set the face for this frame (expression + blink/talk), and head tint
export function applyFace(c, expr, { blink = false, mouthOpen = false } = {}) {
  if (c.isToon2D || c.spec?.xray || c.spec?.clay) return;
  const parts = faceParts(expr, c.extras, { blink, mouthOpen });
  const mat = faceMaterial(parts); if (c.face.material !== mat) c.face.material = mat;
}
export function setTint(c, color, amt) {
  if (c.isToon2D) return;
  c.skinMat.color.set(c.spec.skin); if (color && amt > 0) c.skinMat.color.lerp(new THREE.Color(color), amt);
}
export const _faceSize = { FW, FH };
void hash;
