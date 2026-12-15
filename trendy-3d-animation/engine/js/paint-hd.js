// Hand-Painted HD Procedural Canvas2D Textures & Two-Tone Cel Shader (adapted from claude-animated-shorts).
// Gives every 3D surface genuine illustrated painterly brushwork: weathered wood planks with dark seams & nail glints,
// staggered bricks with soot weathering, ashlar stone courses, granite cobbles, terracotta/slate roofs, shuttered facades,
// stylized water waves, 3-tone cumulus clouds, AND warm-sun vs. cool-indigo-shadow two-tone cel lighting!
import * as THREE from 'three';

export const hdRng = (seed) => {
  let s = (seed * 9301 + 49297) % 233280 || 1;
  return () => { s = (s * 16807) % 2147483647; return (s - 1) / 2147483646; };
};
const pick = (r, a) => a[Math.floor(r() * a.length) % a.length];
const U = (r, a, b) => a + (b - a) * r();
const TAU = Math.PI * 2;
const _jc = new THREE.Color(), _hsl = { h: 0, s: 0, l: 0 };

const jit = (r, hex, dv = 0.1, dh = 5, ds = 0.15) => {
  _jc.set(hex).getHSL(_hsl);
  const k = (a) => 1 + (r() * 2 - 1) * a;
  _jc.setHSL((_hsl.h + ((r() * 2 - 1) * dh) / 360 + 1) % 1, Math.min(1, _hsl.s * k(ds)), Math.min(0.97, _hsl.l * k(dv)));
  return '#' + _jc.getHexString();
};
const dim = (hex, k) => {
  _jc.set(hex).getHSL(_hsl);
  _jc.setHSL(_hsl.h, _hsl.s, Math.min(0.92, _hsl.l * k));
  return '#' + _jc.getHexString();
};

const HD_CACHE = new Map();
export const ctexHD = (key, w, h, draw) => {
  let t = HD_CACHE.get(key);
  if (!t) {
    const cv = document.createElement('canvas'); cv.width = w; cv.height = h;
    const g = cv.getContext('2d', { willReadFrequently: true });
    draw(g, hdRng(key.length * 131 + key.charCodeAt(0) * 17));
    t = new THREE.CanvasTexture(cv);
    t.colorSpace = THREE.SRGBColorSpace;
    t.anisotropy = 8;
    t.wrapS = t.wrapT = THREE.RepeatWrapping;
    HD_CACHE.set(key, t);
  }
  return t;
};
export const repHD = (t, x, y = x) => { const c = t.clone(); c.repeat.set(x, y); c.needsUpdate = true; return c; };

const blotch = (g, x, y, rad, sx, rgb, a) => {
  g.save(); g.translate(x, y); g.scale(sx, 1);
  const gr = g.createRadialGradient(0, 0, 0, 0, 0, rad);
  gr.addColorStop(0, `rgba(${rgb},${a})`); gr.addColorStop(1, `rgba(${rgb},0)`);
  g.fillStyle = gr; g.fillRect(-rad, -rad, rad * 2, rad * 2); g.restore();
};
const nail = (g, x, y, rad, col = '#2a180d') => {
  g.fillStyle = col; g.beginPath(); g.arc(x, y, rad, 0, TAU); g.fill();
  g.fillStyle = 'rgba(255,240,215,0.55)'; g.beginPath(); g.arc(x - rad * 0.3, y - rad * 0.3, rad * 0.36, 0, TAU); g.fill();
};
const rr = (g, x, y, w, h, k) => {
  k = Math.max(0, Math.min(k, w / 2, h / 2));
  g.beginPath(); g.moveTo(x + k, y);
  g.arcTo(x + w, y, x + w, y + h, k); g.arcTo(x + w, y + h, x, y + h, k);
  g.arcTo(x, y + h, x, y, k); g.arcTo(x, y, x + w, y, k); g.closePath();
};

// ---------------- HD Hand-Painted World Textures ----------------

export const planksHD = () => ctexHD('planksHD', 1024, 1024, (g, r) => {
  const S = 1024, B = 128, GAP = 7;
  const fills = ['#c99259', '#be8651', '#d29c62', '#b8804c', '#c68d54', '#cd9860'];
  for (let i = 0; i < 8; i++) {
    const y = i * B;
    g.save(); g.beginPath(); g.rect(0, y, S, B); g.clip();
    g.fillStyle = jit(r, pick(r, fills), 0.06, 3, 0.08); g.fillRect(0, y, S, B);
    for (let k = 0; k < 4; k++) blotch(g, U(r, 0, S), y + B / 2, U(r, 60, 140), 3, r() > 0.5 ? '255,236,200' : '110,60,25', 0.12);
    for (let k = 0; k < 14; k++) {
      g.strokeStyle = r() < 0.25 ? 'rgba(255,232,195,0.22)' : 'rgba(95,48,18,0.30)';
      g.lineWidth = U(r, 1.5, 3);
      const yy = y + U(r, 10, B - 10);
      g.beginPath(); g.moveTo(0, yy); g.bezierCurveTo(S * .33, yy + U(r, -6, 6), S * .66, yy + U(r, -6, 6), S, yy); g.stroke();
    }
    if (r() < 0.4) {
      const kx = U(r, 90, S - 90), ky = y + U(r, 34, B - 34);
      g.fillStyle = 'rgba(130,72,30,0.34)'; g.beginPath(); g.ellipse(kx, ky, 14, 7, 0, 0, TAU); g.fill();
      g.strokeStyle = 'rgba(90,48,18,0.55)'; g.lineWidth = 2; g.stroke();
    }
    g.fillStyle = 'rgba(255,238,200,0.35)'; g.fillRect(0, y + GAP / 2, S, 2);
    const jx = U(r, 80, S - 80);
    g.fillStyle = '#24110a'; g.fillRect(jx - 2, y, 5, B);
    for (const nx of [jx - 14, jx + 14]) for (const f of [0.28, 0.72]) nail(g, nx, y + B * f, 3.5);
    g.restore();
  }
  for (let i = 0; i <= 8; i++) {
    g.fillStyle = 'rgba(40,18,8,0.6)'; g.fillRect(0, i * B - GAP / 2 - 2, S, GAP + 4);
    g.fillStyle = '#1c0c05'; g.fillRect(0, i * B - GAP / 2, S, GAP);
  }
});

export const brickHD = () => ctexHD('brickHD', 512, 512, (g, r) => {
  g.fillStyle = '#e6d3b3'; g.fillRect(0, 0, 512, 512);
  const cols = ['#c0583a', '#b44f35', '#c8643f', '#a94a33', '#cf6e45', '#b9603f'];
  for (let row = 0; row < 16; row++) for (let i = 0; i < 8; i++) {
    let c = jit(r, pick(r, cols), 0.22, 6, 0.15);
    const u = r(); if (u < 0.12) c = dim(c, 0.68); else if (u > 0.9) c = dim(c, 1.2);
    const x = i * 64 + (row % 2) * 32 + 2, y = row * 32 + 2;
    for (const ox of [0, -512]) {
      g.fillStyle = c; g.fillRect(x + ox, y, 60, 28);
      g.fillStyle = 'rgba(255,235,210,0.18)'; g.fillRect(x + ox + 2, y, 56, 3);
      g.fillStyle = 'rgba(70,30,20,0.16)'; g.fillRect(x + ox + 2, y + 25, 56, 3);
    }
  }
  for (let i = 0; i < 9; i++) blotch(g, r() * 512, r() * 512, 35 + r() * 65, 1.3, '70,45,35', 0.13);
});

export const stoneHD = (key = 'stoneHD') => ctexHD(key, 1024, 1024, (g, r) => {
  const S = 1024, RH = 128, J = 6;
  const cols = ['#d6c4a8', '#cbb89c', '#decfb5', '#c2ae91', '#d0bea2'];
  g.fillStyle = '#8e7e68'; g.fillRect(0, 0, S, S);
  for (let row = 0; row < 8; row++) {
    const y = row * RH; let x = (row % 2) * 90;
    while (x < S + 200) {
      const w = U(r, 170, 290), col = jit(r, pick(r, cols), 0.1, 5, 0.16);
      const X = (x % S) + J / 2, Y = y + J / 2, BW = w - J, BH = RH - J;
      for (const ox of [0, -S]) {
        rr(g, X + ox, Y, BW, BH, 5); g.fillStyle = col; g.fill();
        g.fillStyle = 'rgba(255,252,245,0.22)'; g.fillRect(X + ox + 3, Y, BW - 6, 5);
        g.fillStyle = 'rgba(70,55,45,0.14)'; g.fillRect(X + ox + 3, Y + BH - 5, BW - 6, 5);
      }
      x += w;
    }
  }
  for (let i = 0; i < 16; i++) blotch(g, U(r, 0, S), U(r, 0, S), U(r, 40, 140), 1.4, r() < .7 ? '105,82,55' : '255,246,225', 0.1);
});

export const cobbleHD = () => ctexHD('cobbleHD', 1024, 1024, (g, r) => {
  const S = 1024, N = 24, CH = S / N, J = 4;
  g.fillStyle = '#7e7160'; g.fillRect(0, 0, S, S);
  const cols = ['#c4b6a0', '#b8aa93', '#cdc1ab', '#af9f88', '#c7baa3'];
  for (let row = 0; row < N; row++) {
    const y = row * CH; let x = (row % 2) * 28;
    while (x < S + 80) {
      const w = U(r, 44, 68), col = jit(r, pick(r, cols), 0.1, 5, 0.18);
      for (const ox of [0, -S]) {
        rr(g, (x % S) + ox + J / 2, y + J / 2, w - J, CH - J, 7); g.fillStyle = col; g.fill();
        g.fillStyle = 'rgba(255,250,240,0.20)'; g.fillRect((x % S) + ox + 5, y + 3, w - 10, 4);
      }
      x += w;
    }
  }
  for (let i = 0; i < 20; i++) blotch(g, U(r, 0, S), U(r, 0, S), U(r, 45, 130), 1.3, '85,68,48', 0.09);
});

export const roofHD = (col = '#b84f3c', slate = false) => ctexHD('roofHD_' + col + (slate ? 's' : ''), 512, 512, (g, r) => {
  const S = 512, C = 32, TW = slate ? 28 : 42;
  g.fillStyle = col; g.fillRect(0, 0, S, S);
  for (let row = 0; row < S / C; row++) {
    const y = row * C, off = (row % 2) * TW / 2;
    for (let x = -TW; x < S + TW; x += TW) {
      const tone = U(r, -1, 1);
      g.fillStyle = tone > 0 ? `rgba(255,240,225,${0.12 * tone})` : `rgba(55,22,18,${-0.12 * tone})`;
      g.fillRect(x + off, y, TW, C);
      g.fillStyle = slate ? 'rgba(20,25,35,0.28)' : 'rgba(60,25,20,0.24)'; g.fillRect(x + off, y, 2, C);
    }
    g.fillStyle = 'rgba(255,235,220,0.20)'; g.fillRect(0, y + C - 5, S, 2);
    g.fillStyle = 'rgba(45,18,14,0.34)'; g.fillRect(0, y + C - 3, S, 3);
  }
});

export const grassHD = () => ctexHD('grassHD', 512, 512, (g, r) => {
  g.fillStyle = '#73b23d'; g.fillRect(0, 0, 512, 512);
  for (let i = 0; i < 16; i++) blotch(g, U(r, 0, 512), U(r, 0, 512), U(r, 60, 150), 1.4, r() > 0.5 ? '140,198,80' : '92,154,48', 0.34);
  g.lineWidth = 2; g.lineCap = 'round';
  for (let i = 0; i < 900; i++) {
    const x = U(r, 0, 512), y = U(r, 0, 512), h = U(r, 6, 14);
    g.strokeStyle = r() < 0.4 ? 'rgba(165,218,98,0.4)' : 'rgba(78,138,38,0.45)';
    g.beginPath(); g.moveTo(x - 2, y - h); g.lineTo(x, y); g.lineTo(x + 2, y - h * .8); g.stroke();
  }
  for (let i = 0; i < 16; i++) {
    g.fillStyle = pick(r, ['#f7f3e8', '#f4d24a', '#f3a9bb']);
    g.beginPath(); g.arc(U(r, 0, 512), U(r, 0, 512), 3, 0, TAU); g.fill();
  }
});

export const facadeHD = (key, wm, hm, o = {}) => {
  const PX = Math.min(64, 1024 / Math.max(wm, hm));
  const W = Math.max(128, Math.round(wm * PX)), H = Math.max(128, Math.round(hm * PX)), m = v => v * PX;
  return ctexHD('facHD_' + key, W, H, (g, r) => {
    if (o.brick) {
      g.fillStyle = '#e6d3b3'; g.fillRect(0, 0, W, H);
      const bw = m(0.28), bh = m(0.11);
      for (let y = 0, row = 0; y < H; y += bh, row++) for (let x = -(row % 2) * bw / 2; x < W; x += bw) {
        g.fillStyle = jit(r, pick(r, ['#c0583a', '#b44f35', '#c8643f', '#a94a33']), 0.2, 5, 0.14);
        g.fillRect(x + 1, y + 1, bw - 2, bh - 2);
      }
    } else {
      g.fillStyle = o.wall || '#ebd8b8'; g.fillRect(0, 0, W, H);
      for (let i = 0; i < 20; i++) blotch(g, U(r, 0, W), U(r, 0, H), m(U(r, 0.5, 1.4)), 1.5, r() > 0.5 ? '255,255,255' : '115,85,55', 0.08);
    }
    const floors = Math.max(1, Math.floor(hm / 2.8)), nWin = Math.max(1, Math.floor(wm / 2.2));
    g.fillStyle = 'rgba(70,55,45,0.32)'; g.fillRect(0, H - m(0.45), W, m(0.45));
    if (o.timber) {
      const t = m(0.18); g.fillStyle = '#624029';
      g.fillRect(0, 0, t, H); g.fillRect(W - t, 0, t, H); g.fillRect(0, 0, W, t);
      for (let fl = 1; fl < floors; fl++) g.fillRect(0, H - m(fl * 2.8) - t / 2, W, t);
    }
    for (let fl = 0; fl < floors; fl++) for (let i = 0; i < nWin; i++) {
      const cx = ((i + 0.5) * W) / nWin, by = H - m(fl * 2.8 + 0.9);
      if (o.door && fl === 0 && i === Math.floor(nWin / 2)) {
        const dw = m(1.1), dh = m(2.1);
        g.fillStyle = '#7a4a2c'; g.strokeStyle = 'rgba(35,20,15,0.8)'; g.lineWidth = 3;
        g.beginPath(); g.moveTo(cx - dw / 2, H); g.lineTo(cx - dw / 2, H - dh + dw / 2);
        g.arc(cx, H - dh + dw / 2, dw / 2, Math.PI, 0); g.lineTo(cx + dw / 2, H); g.fill(); g.stroke();
        nail(g, cx + dw / 3, H - dh / 2, m(0.04), '#e8c45a');
        continue;
      }
      const ww = m(0.88), wh = m(1.25), x0 = cx - ww / 2, y0 = by - wh, sw = m(0.42);
      g.fillStyle = o.shutter || '#3d6b52'; g.strokeStyle = 'rgba(35,25,35,0.65)'; g.lineWidth = 2;
      for (const sx of [x0 - sw - 3, x0 + ww + 3]) { g.fillRect(sx, y0, sw, wh); g.strokeRect(sx, y0, sw, wh); }
      g.fillStyle = '#f7f2e8'; g.fillRect(x0 - 4, y0 - 4, ww + 8, wh + 8);
      const gl = g.createLinearGradient(0, y0, 0, y0 + wh);
      if (o.lit) { gl.addColorStop(0, '#ffe89c'); gl.addColorStop(1, '#f59e0b'); }
      else { gl.addColorStop(0, '#8d9cdb'); gl.addColorStop(1, '#4f5ba2'); }
      g.fillStyle = gl; g.fillRect(x0, y0, ww, wh);
      g.fillStyle = 'rgba(255,255,255,0.45)';
      g.beginPath(); g.moveTo(x0 + 4, y0 + wh * .6); g.lineTo(x0 + ww * .55, y0 + 4); g.lineTo(x0 + ww * .75, y0 + 4); g.lineTo(x0 + 4, y0 + wh * .85); g.fill();
      g.fillStyle = '#f7f2e8'; g.fillRect(cx - 2, y0, 4, wh); g.fillRect(x0, y0 + wh * .45 - 2, ww, 4);
      g.strokeRect(x0 - 4, y0 - 4, ww + 8, wh + 8);
      g.fillStyle = '#ebe3d4'; g.fillRect(x0 - 6, by + 4, ww + 12, 6);
    }
  });
};

export const waterHD = (storm = false) => ctexHD(storm ? 'waterHD_storm' : 'waterHD_day', 512, 512, (g, r) => {
  const gr = g.createLinearGradient(0, 0, 0, 512);
  if (storm) { gr.addColorStop(0, '#18448a'); gr.addColorStop(0.5, '#133772'); gr.addColorStop(1, '#1a4a94'); }
  else { gr.addColorStop(0, '#229bd0'); gr.addColorStop(0.5, '#1a7ec2'); gr.addColorStop(1, '#229bd0'); }
  g.fillStyle = gr; g.fillRect(0, 0, 512, 512);
  g.lineCap = 'round';
  for (let i = 0; i < 110; i++) {
    const x = r() * 512, y = r() * 512, l = 26 + r() * 68;
    g.strokeStyle = storm ? pick(r, ['rgba(105,175,245,.45)', 'rgba(185,225,255,.55)']) : pick(r, ['rgba(130,225,250,.6)', 'rgba(225,250,255,.65)']);
    g.lineWidth = 3 + r() * 3.5;
    g.beginPath(); g.moveTo(x, y); g.quadraticCurveTo(x + l / 2, y - 7, x + l, y); g.stroke();
  }
  for (let i = 0; i < 45; i++) { g.fillStyle = 'rgba(255,255,255,.78)'; g.fillRect(r() * 512, r() * 512, 8 + r() * 14, 2.5); }
});

export const CLOUD_DAY = { lit: '#fbf8f1', mid: '#e1e5f3', shade: '#b8c4e8' };
export const CLOUD_GOLD = { lit: '#ffd2a8', mid: '#f2a08f', shade: '#9e84be' };
export const cloudHD = (seed, pal = CLOUD_DAY) => ctexHD(`cloudHD_${pal.lit}_${seed}`, 512, 256, (g) => {
  const r = hdRng(seed * 7919 + 17);
  const W = 512, H = 256, base = 200;
  const n = 6 + Math.floor(r() * 3), lobes = [];
  for (let i = 0; i < n; i++) {
    const t = (i + 0.5) / n, rad = (32 + 52 * Math.sin(Math.PI * t) ** 0.8) * U(r, 0.78, 1.12);
    lobes.push({ x: 75 + t * 362 + U(r, -14, 14), y: base - rad * U(r, 0.35, 0.65), r: rad });
  }
  for (let i = 0; i < 3; i++) lobes.push({ x: 140 + i * 110, y: base - 72 - U(r, 12, 34), r: U(r, 34, 52) });
  const layer = (dx, dy, k, col, blur) => {
    g.save(); g.filter = `blur(${blur}px)`; g.fillStyle = col; g.beginPath();
    for (const l of lobes) { const x = l.x + dx * l.r, y = l.y + dy * l.r; g.moveTo(x + l.r * k, y); g.arc(x, y, l.r * k, 0, TAU); }
    g.fill(); g.restore();
  };
  layer(0, 0, 1.0, pal.shade, 3);
  layer(-0.04, -0.12, 0.9, pal.mid, 4);
  layer(-0.1, -0.26, 0.72, pal.lit, 5);
  g.globalCompositeOperation = 'destination-in';
  const m = g.createLinearGradient(0, base - 10, 0, base + 4);
  m.addColorStop(0, 'rgba(0,0,0,1)'); m.addColorStop(1, 'rgba(0,0,0,0)');
  g.fillStyle = m; g.fillRect(0, 0, W, H);
  g.globalCompositeOperation = 'source-over';
});

// ---------------- Two-Tone Cel-Shading Material Upgrade (claude-animated-shorts shade.ts) ----------------
export const CEL_UNIFORMS = {
  uLitCol: { value: new THREE.Vector3(1.42, 1.36, 1.24) },
  uShadeCol: { value: new THREE.Vector3(0.42, 0.42, 0.56) },
  uShadeLift: { value: new THREE.Vector3(0.04, 0.05, 0.09) },
  uTerm: { value: 0.22 },
  uSideK: { value: 0.86 },
};

export function setCelLight(preset = 'day') {
  if (preset === 'golden' || preset === 'sunset' || preset === 'divine') {
    CEL_UNIFORMS.uLitCol.value.set(1.52, 0.92, 0.56);
    CEL_UNIFORMS.uShadeCol.value.set(0.32, 0.30, 0.52);
    CEL_UNIFORMS.uShadeLift.value.set(0.05, 0.05, 0.14);
    CEL_UNIFORMS.uTerm.value = 0.12;
  } else if (preset === 'storm' || preset === 'noir' || preset === 'night') {
    CEL_UNIFORMS.uLitCol.value.set(1.05, 1.14, 1.38);
    CEL_UNIFORMS.uShadeCol.value.set(0.22, 0.26, 0.44);
    CEL_UNIFORMS.uShadeLift.value.set(0.03, 0.05, 0.12);
    CEL_UNIFORMS.uTerm.value = 0.18;
  } else {
    CEL_UNIFORMS.uLitCol.value.set(1.44, 1.38, 1.26);
    CEL_UNIFORMS.uShadeCol.value.set(0.42, 0.42, 0.56);
    CEL_UNIFORMS.uShadeLift.value.set(0.04, 0.05, 0.09);
    CEL_UNIFORMS.uTerm.value = 0.20;
  }
}

const CEL_PATCH = /* glsl */ `
#if NUM_DIR_LIGHTS > 0
{
  vec3 sunV = directionalLights[0].direction;
  vec3 upV = normalize((viewMatrix * vec4(0.0, 1.0, 0.0, 0.0)).xyz);
  float ndl = max(dot(geometryNormal, sunV), 0.0);
  float sunTerm = smoothstep(0.0, uTerm, ndl);
  float skyK = mix(uSideK, 1.0, 0.5 + 0.5 * dot(geometryNormal, upV));
  vec3 lit = uLitCol * mix(1.0, ndl, 0.30);
  reflectedLight.directDiffuse = diffuseColor.rgb * mix(uShadeCol, lit, sunTerm) * skyK + uShadeLift * (1.0 - sunTerm);
  reflectedLight.indirectDiffuse *= 0.28;
}
#endif
`;

export function celMat(params = {}) {
  const m = new THREE.MeshLambertMaterial(params);
  m.onBeforeCompile = (sh) => {
    Object.assign(sh.uniforms, CEL_UNIFORMS);
    sh.fragmentShader = sh.fragmentShader
      .replace('#include <common>', '#include <common>\nuniform vec3 uLitCol; uniform vec3 uShadeCol; uniform vec3 uShadeLift; uniform float uTerm; uniform float uSideK;')
      .replace('#include <lights_fragment_end>', '#include <lights_fragment_end>\n' + CEL_PATCH);
  };
  m.customProgramCacheKey = () => 'celTwoTone_v4';
  return m;
}
