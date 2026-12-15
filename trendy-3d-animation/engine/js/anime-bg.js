// ../.gemini/antigravity-ide/brain/0e8f8337-86ec-4ecb-b992-4a52b94201f8/scratch/codeframes-anime-scenes/engine/anime/hillside/wind.ts
var W = 1920;
var H = 1080;
var HOR = Math.round(H * 0.64);
function hash(n) {
  const s = Math.sin(n * 127.1 + 311.7) * 43758.5453;
  return (s - Math.floor(s)) * 2 - 1;
}
function noise1(x) {
  const i = Math.floor(x), f = x - i, u = f * f * (3 - 2 * f);
  return hash(i) * (1 - u) + hash(i + 1) * u;
}
var GUSTS = [
  [1.6, 0.08, 0.6, 1.2],
  [4.1, 0.75, 0.45, 1.3],
  [5.7, 1.05, 0.4, 1.4],
  [7.5, 1.2, 0.35, 1.5],
  [9.3, 0.95, 0.4, 1.4],
  [10.9, 0.7, 0.5, 1.3],
  [12.8, 0.45, 0.6, 1.4],
  [14.6, 0.55, 0.55, 1.5],
  [16.6, 0.45, 0.6, 1.5],
  [18.8, 0.26, 0.7, 1.6],
  [21, 0.1, 0.8, 1.6]
];
function gust(x, t, lagA, lagD) {
  const tt = t - x / W * 0.8;
  let g = 0;
  for (const [t0, a, att, dec] of GUSTS) {
    const u = tt - t0, at = att + lagA, dc = dec + lagD;
    if (u < 0 || u > at + dc * 6)
      continue;
    g += a * (u < at ? u / at * (u / at) * (3 - 2 * u / at) : Math.exp(-(u - at) / dc));
  }
  return g;
}
var base = (x, t) => 0.22 + 0.04 * Math.sin(t * 0.7 - x * 0.002);
function wind(x, t) {
  return (base(x, t) + gust(x, t, 0, 0)) * (1 + 0.12 * noise1(t * 2.2 + x * 0.006));
}
function windLag(x, t, lagA, lagD) {
  return base(x, t) + gust(x, t, lagA, lagD);
}
var WINT = null;
function windInt(t) {
  if (!WINT) {
    WINT = new Float32Array(60 * 30);
    let acc = 0;
    for (let i = 0;i < WINT.length; i++) {
      WINT[i] = acc;
      acc += (0.3 + wind(W * 0.5, i / 60)) / 60;
    }
  }
  const f = Math.max(0, Math.min(WINT.length - 2, t * 60)), i = Math.floor(f);
  return WINT[i] + (WINT[i + 1] - WINT[i]) * (f - i);
}
var WCLASS = {
  poplar: "whippy",
  birch: "whippy",
  lean: "whippy",
  oak: "heavy",
  spread: "heavy",
  rust: "heavy",
  autumn: "heavy",
  linden: "heavy",
  gold: "heavy",
  pine: "conifer",
  fir: "conifer",
  teal: "conifer",
  faded: "conifer",
  shrub: "shrub",
  shrubDry: "shrub",
  hero: "hero"
};
var WRESP = {
  whippy: { amp: 1.45, lagA: 0.1, lagD: 0.3, exp: 1.35, from: 0, fq: 1.25, limb: 1.25, cloth: 1.2 },
  heavy: { amp: 0.85, lagA: 0.55, lagD: 1.3, exp: 2.6, from: 0.12, fq: 0.8, limb: 0.9, cloth: 1 },
  conifer: { amp: 0.95, lagA: 0.35, lagD: 0.6, exp: 1.5, from: 0.66, fq: 1, limb: 0.55, cloth: 0.6 },
  shrub: { amp: 1, lagA: 0.2, lagD: 0.5, exp: 1.4, from: 0, fq: 1, limb: 0, cloth: 1 },
  hero: { amp: 0, lagA: 0.9, lagD: 1.8, exp: 2, from: 0, fq: 0.62, limb: 0.18, cloth: 0.75, slow: true }
};
var RIPPLES = [4, 5.6, 7.3, 9.1, 10.7];
var rippleEnv = (t) => Math.max(0, Math.min(1, (t - 3.8) / 1)) * Math.max(0, Math.min(1, (12.8 - t) / 1.6));
function ripple(x, y, t, hor) {
  const e = rippleEnv(t);
  if (e <= 0)
    return 0;
  const s = x + (y - hor) * 0.9, w = 110 + (y - hor) * 0.55;
  let v = 0;
  for (const t0 of RIPPLES) {
    const c = -500 + 420 * (t - t0);
    if (c < -900 || c > W + 1200)
      continue;
    const d = (s - c) / w;
    v += Math.exp(-d * d) - 0.55 * Math.exp(-(d + 1.7) * (d + 1.7));
  }
  return v * e;
}

// ../.gemini/antigravity-ide/brain/0e8f8337-86ec-4ecb-b992-4a52b94201f8/scratch/codeframes-anime-scenes/engine/anime/tree/paintTree2.ts
var W2 = 720;
var H2 = 1280;
var S = 2;
var SEED = 0;
function rng(seed) {
  let a = seed + SEED * 7919 >>> 0;
  return () => {
    a = a + 1831565813 >>> 0;
    let t = a;
    t = Math.imul(t ^ t >>> 15, t | 1);
    t ^= t + Math.imul(t ^ t >>> 7, t | 61);
    return ((t ^ t >>> 14) >>> 0) / 4294967296;
  };
}
var add = (a, b) => [a[0] + b[0], a[1] + b[1], a[2] + b[2]];
var mul = (a, k) => [a[0] * k, a[1] * k, a[2] * k];
var norm = (v) => {
  const l = Math.hypot(v[0], v[1], v[2]) || 1;
  return [v[0] / l, v[1] / l, v[2] / l];
};
var dot = (a, b) => a[0] * b[0] + a[1] * b[1] + a[2] * b[2];
var sstep = (a, b, x) => {
  const t = Math.min(1, Math.max(0, (x - a) / (b - a)));
  return t * t * (3 - 2 * t);
};
var hx = (c) => {
  const n = parseInt(c.slice(1), 16);
  return [n >> 16 & 255, n >> 8 & 255, n & 255];
};
var lerpC = (a, b, k) => [a[0] + (b[0] - a[0]) * k, a[1] + (b[1] - a[1]) * k, a[2] + (b[2] - a[2]) * k];
var css = (c, a = 1) => `rgba(${c[0] | 0},${c[1] | 0},${c[2] | 0},${a})`;
var STUDY = { id: "study", cx: 333, cy: 548, rx: 312, ryT: 300, ryB: 272, rz: 230, taper: 0.28, fork: 852, leader: 0.522, limbs: 3, bark: "grey", leaf: "green", bunches: 8, open: true };
var SP = STUDY;
var CX = 333;
var RX = 312;
var RYT = 300;
var RYB = 272;
var RZ = 230;
var F = 852;
var FX = 341;
var TW = 1;
var LS = 1;
var DENS = 1;
var RAMPS = {
  green: ["#22314c", "#1f4053", "#234c5a", "#295851", "#2f6548", "#386f42", "#407a3c", "#4d8a40", "#5e9a49"],
  lime: ["#1f3446", "#20474f", "#275a54", "#30694d", "#3d7a45", "#4f8c42", "#64a046", "#7eb44e", "#9ac85c"],
  deep: ["#1a2638", "#1a3341", "#1d3f46", "#214a44", "#27553f", "#2e603b", "#376b38", "#427a3b", "#518942"],
  teal: ["#1f2b40", "#21394a", "#254a52", "#2b5a58", "#336a5c", "#3d7a5e", "#4a8a62", "#5a9a6a", "#6caa76"],
  olive: ["#2b3040", "#353f40", "#444e3f", "#53603f", "#636e40", "#737c44", "#838a4a", "#959854", "#a9a862"],
  gold: ["#2a3342", "#2f4648", "#3a5a46", "#4c6c40", "#687c3c", "#8a903c", "#aaa242", "#c6b44e", "#dcc45e"],
  autumn: ["#2c2534", "#3c2c32", "#52362e", "#6a422c", "#82502c", "#9a6030", "#b07436", "#c48a42", "#d6a052"],
  rust: ["#2c2432", "#3e2a30", "#56302c", "#6e3a2a", "#86462a", "#9c542c", "#b06432", "#c2783c", "#d28e4a"],
  faded: ["#2e2c36", "#3c3a3a", "#4f4a3e", "#625a44", "#746a4a", "#857a52", "#968a5c", "#a79a68", "#b8aa78"],
  pine: ["#18253a", "#1b313c", "#1f3d40", "#244a42", "#2a5644", "#326246", "#3c6e4a", "#477b4e", "#548856"]
};
var RSTOPS = [0, 0.15, 0.28, 0.4, 0.5, 0.58, 0.66, 0.76, 0.88];
var mkRamp = (n) => RAMPS[n].map((c, i) => [RSTOPS[i], hx(c)]);
var RAMP = mkRamp("green");
var RAMP2 = RAMP;
function leafColour(v, alt = false) {
  const R = alt ? RAMP2 : RAMP;
  let c = R[0][1];
  for (let i = 1;i < R.length; i++)
    c = lerpC(c, R[i][1], sstep(R[i][0] - 0.025, R[i][0] + 0.025, v));
  return c;
}
var isAlt = (x, y) => !!SP.accent && vnoise3(x / 58 + SEED * 3.1 + 7, y / 52 + 2.3) * 0.75 + vnoise3(x / 23, y / 21 + SEED) * 0.25 < 0.2 + SP.accent[1] * 0.62;
var FARMIX = hx("#47707a");
var MOT_L = "rgba(150,200,110,0.16)";
var MOT_D = "rgba(30,70,50,0.16)";
var rgbaOf = (c) => {
  const [r, g, b] = hx(c);
  return (a) => `rgba(${r},${g},${b},${a})`;
};
var bark = (stops, body, lo, hi, chipLo, crack) => ({
  stops,
  body,
  lo,
  hi,
  chip: [chipLo, hi],
  knot: [lo, body],
  mkL: rgbaOf(stops[0])(0.55),
  mkD: rgbaOf(stops[2])(0.45),
  crack: rgbaOf(crack),
  lip: rgbaOf(stops[0])
});
var BARKS = {
  grey: {
    stops: ["#c4c1ba", "#aaa7a2", "#8a8a92", "#3a4060", "#232840"],
    body: "#1e233a",
    lo: "#3c4360",
    hi: "#b4b1ad",
    chip: ["#7b8098", "#dedad2"],
    knot: ["#4a4e66", "#262b44"],
    mkL: "rgba(236,233,226,0.55)",
    mkD: "rgba(110,108,122,0.45)",
    crack: (a) => `rgba(52,56,82,${a})`,
    lip: (a) => `rgba(228,225,218,${a})`
  },
  brown: bark(["#b89e84", "#9c826a", "#7c6656", "#4a3636", "#2e2228"], "#2a2026", "#4c3a38", "#a88c72", "#7a6252", "#3a2a2a"),
  birch: bark(["#f1f0ea", "#e2e0d9", "#c9c7c1", "#5c5a68", "#363544"], "#2a2a38", "#55556a", "#e4e2da", "#a8a6a2", "#2c2c36"),
  dark: bark(["#a07e68", "#846652", "#684e42", "#3c2c2e", "#261c22"], "#241a20", "#3e2e2e", "#94765e", "#6e5444", "#2a1e20")
};
var BK = BARKS.grey;
function useSpecies(sp) {
  SP = sp;
  RX = sp.rx;
  RYT = sp.ryT;
  RYB = sp.ryB;
  RZ = sp.rz ?? Math.min(240, sp.rx * 0.74);
  F = sp.fork;
  FX = 341 + (sp.lean ?? 0);
  CX = sp.cx ?? 333 + (sp.lean ?? 0);
  C[0] = CX;
  C[1] = sp.cy;
  TW = sp.tw ?? 1;
  LS = sp.ls ?? 1;
  DENS = sp.dens ?? 1;
  RAMP = mkRamp(sp.leaf);
  RAMP2 = sp.accent ? mkRamp(sp.accent[0]) : RAMP;
  const top = RAMP[8][1], dk = RAMP[2][1];
  FARMIX = lerpC(RAMP[3][1], [150, 180, 190], 0.3);
  MOT_L = css(lerpC(top, [255, 255, 200], 0.3), 0.16);
  MOT_D = css(lerpC(dk, RAMP[4][1], 0.4), 0.16);
  BK = BARKS[sp.bark];
}
var trunkOff = (f) => (SP.lean ?? 0) * Math.pow(f, 1.6) + (SP.curve ?? 0) * Math.sin(Math.PI * f) * (1 - 0.4 * f);
var SUN = norm([-0.55, -0.7, 0.55]);
var C = [333, 548, 0];
var lobe = (a) => 1 + (SP.rag ?? 1) * (0.08 * Math.sin(a * 3 + 1.2 + SEED * 1.7) + 0.06 * Math.sin(a * 5 + 0.4 + SEED * 2.3) + 0.05 * Math.sin(a * 7 + 2.1 + SEED * 0.9));
function tierFrac(p) {
  const th = (RYT + RYB) / SP.tiers, ph = (p[1] - (C[1] - RYT) - 0.5 * th * Math.abs(p[0] - C[0]) / RX) / th + 0.45 * (vnoise3(p[0] / 38 + SEED, p[1] / 70) - 0.5) + 0.12 * Math.sin(p[0] * 0.02 + p[1] * 0.004);
  return ph - Math.floor(ph);
}
function envD(p) {
  const WF = SEED ? 0.8 + 0.38 * h01(SEED, 1.1) : 1, HF = SEED ? 0.85 + 0.3 * h01(2.2, SEED) : 1;
  const dy = (p[1] - C[1]) / (p[1] < C[1] ? RYT * HF : RYB);
  if (SP.shape === "cone") {
    const u = Math.min(1, Math.max(0, (dy + 1) / 2)), wf = 0.05 + 0.95 * Math.pow(u, 0.9);
    const dx = (p[0] - C[0]) / (RX * WF * wf), dz = p[2] / (RZ * wf);
    return Math.hypot(dx, dz, dy > 0 ? dy ** 3 : 0) / lobe(Math.atan2(dy, dx)) + (dy < -1 ? 1 : 0);
  }
  const dx = (p[0] - C[0]) / (RX * WF * (p[0] > C[0] ? 0.93 : 1.03) * (1 - (SP.taper ?? 0.28) * Math.max(0, -dy) ** 2)), dz = p[2] / RZ;
  return Math.hypot(dx, dy, dz) / lobe(Math.atan2(dy, dx));
}
var LAST_A = [];
var CLUSTER_W = 4;
var PIVOTS = new Map;
function grow() {
  const r = rng(2024), items = [];
  const A = [];
  const YM = Math.max(RYT, RYB), nA = Math.round(1500 * DENS * Math.min(1.6, Math.max(0.45, RX * (RYT + RYB) * RZ / (312 * 572 * 230))));
  let tries = 0;
  while (A.length < nA && tries++ < 400000) {
    const p = [C[0] + (r() * 2 - 1) * RX * (SEED ? 1.22 : 1.09), C[1] + (r() * 2 - 1) * YM * (SEED ? 1.1 : 1.067) - (SEED ? 10 : 0), (r() * 2 - 1) * RZ * 1.04];
    if (envD(p) > 0.98)
      continue;
    if (SP.tiers && tierFrac(p) > 0.7)
      continue;
    if (SP.open !== false && p[1] > C[1] + 0.63 * RYB && Math.abs(p[0] - FX - 4) < 55 * TW + (p[1] - C[1] - 0.63 * RYB) * 0.6 && r() < 0.8)
      continue;
    A.push(p);
  }
  LAST_A = A.map((p) => [p[0], p[1], p[2]]);
  const N = [];
  N.push({ p: [341, 1064, 0], parent: -1, kids: 0, w: 0 });
  if (!SP.stems)
    for (let y = 1050;y >= F - 2; y -= 14) {
      const f = (1064 - y) / (1064 - F);
      N.push({ p: [341 + (1064 - y) * 0.004 + trunkOff(f), y, 0], parent: N.length - 1, kids: 0, w: 0 });
    }
  for (let i = 1;i < N.length; i++)
    N[i - 1].kids++;
  const forkI = N.length - 1;
  const limb = (from, to, kinks) => {
    let prev = from;
    const a = N[from].p, steps = Math.round(Math.hypot(to[0] - a[0], to[1] - a[1]) / 7.5);
    const ids = [];
    for (let k = 1;k <= steps; k++) {
      const t = k / steps, kink = Math.sin(t * Math.PI * kinks) * 6;
      N.push({ p: [a[0] + (to[0] - a[0]) * t + kink, a[1] + (to[1] - a[1]) * t, a[2] + (to[2] - a[2]) * t], parent: prev, kids: 0, w: 0 });
      N[prev].kids++;
      prev = N.length - 1;
      ids.push(prev);
    }
    return ids;
  };
  const J = (i, amt) => SEED ? (h01(SEED * 3.17 + i, 5.3) - 0.5) * 2 * amt : 0;
  const ld = SP.leader ?? 0.522, nl = SP.limbs ?? 3, kx = RX / 312, ky = RYB / 272;
  if (SP.stems) {
    for (let i = 0;i < SP.stems; i++) {
      const u = SP.stems > 1 ? i / (SP.stems - 1) - 0.5 : 0;
      limb(forkI, [C[0] + u * RX * 1.1 + J(i, 20), C[1] + RYB * (0.25 + 0.35 * Math.abs(u)) + J(i + 5, 12), (h01(i, SEED + 1) - 0.5) * 60], 1);
    }
  } else {
    const leader = limb(forkI, [C[0] + 1 + J(1, 14), C[1] + ld * (ld < 0 ? RYT : RYB) + J(2, 20), -6], ld < 0 ? 0.5 : 1);
    if (nl >= 1)
      limb(forkI, [C[0] + 105 * kx + J(3, 26), C[1] + 164 * ky + J(4, 24), -12], 2);
    if (nl >= 2)
      limb(leader[Math.round(leader.length * 0.3)], [C[0] - 78 * kx + J(5, 26), C[1] + 164 * ky + J(6, 24), 14], 1.5);
    if (nl >= 3)
      limb(leader[Math.round(leader.length * 0.75)], [C[0] + 51 * kx, C[1] + 102 * ky, -16], 1);
  }
  const DI = 80, DK = 13, STEP = 7.5;
  const alive = A.map(() => true);
  const best = A.map(() => -1), bestD = A.map(() => 1e9);
  let checked = 0;
  for (let iter = 0;iter < 400; iter++) {
    for (let ai = 0;ai < A.length; ai++)
      if (alive[ai]) {
        for (let ni = checked;ni < N.length; ni++) {
          const d = Math.hypot(A[ai][0] - N[ni].p[0], A[ai][1] - N[ni].p[1], A[ai][2] - N[ni].p[2]);
          if (d < bestD[ai]) {
            bestD[ai] = d;
            best[ai] = ni;
          }
        }
      }
    checked = N.length;
    const pull = new Map;
    for (let ai = 0;ai < A.length; ai++)
      if (alive[ai] && bestD[ai] < DI) {
        const n = N[best[ai]].p, d = norm([A[ai][0] - n[0], A[ai][1] - n[1], A[ai][2] - n[2]]);
        pull.set(best[ai], add(pull.get(best[ai]) ?? [0, 0, 0], d));
      }
    if (pull.size === 0)
      break;
    for (const [ni, v] of pull) {
      const d = norm(add(norm(v), [(r() - 0.5) * 0.45, (r() - 0.5) * 0.35 - 0.08, (r() - 0.5) * 0.3]));
      const np = add(N[ni].p, mul(d, STEP));
      N.push({ p: np, parent: ni, kids: 0, w: 0, it: iter });
      N[ni].kids++;
    }
    for (let ai = 0;ai < A.length; ai++)
      if (alive[ai]) {
        for (let ni = checked;ni < N.length; ni++)
          if (Math.hypot(A[ai][0] - N[ni].p[0], A[ai][1] - N[ni].p[1], A[ai][2] - N[ni].p[2]) < DK) {
            alive[ai] = false;
            break;
          }
      }
  }
  const wq = N.map(() => 0);
  for (let i = N.length - 1;i >= 0; i--) {
    const n = N[i];
    if (n.kids === 0)
      wq[i] = Math.max(wq[i], Math.pow(0.55, 2.4));
    n.w = Math.pow(wq[i], 1 / 2.4);
    if (n.parent >= 0)
      wq[n.parent] += Math.pow(n.w, 2.4);
  }
  const fork = forkI;
  const scale = 18 * TW / Math.max(1, N[fork].w);
  PIVOTS = new Map;
  const clusterOf = (i) => {
    let j = i;
    if (N[j].w * scale >= CLUSTER_W)
      return -1;
    while (N[j].parent > fork && N[N[j].parent].w * scale < CLUSTER_W)
      j = N[j].parent;
    if (!PIVOTS.has(j))
      PIVOTS.set(j, N[Math.max(0, N[j].parent)].p);
    return j;
  };
  for (let i = fork + 1;i < N.length; i++) {
    const n = N[i], pa = N[n.parent];
    const w1 = Math.max(0.4, n.w * scale * (n.kids === 0 ? 0.3 : 1)), w0 = Math.max(0.6, pa.w * scale);
    const cl = clusterOf(i);
    const cap = (y) => (y > F - 72 ? 19 : 15) * Math.max(0.5, TW);
    items.push({ kind: "seg", a: pa.p, b: n.p, w0: Math.min(w0, cap(pa.p[1])), w1: Math.min(w1, cap(n.p[1])), depth: w0 > 5 ? 0 : w0 > 2.5 ? 1 : 3, z: (n.p[2] + pa.p[2]) / 2, cl, it: n.it ?? -1 });
    if (n.w * scale < 2.2 && n.p[1] < (SP.stems ? 1060 : F - 24)) {
      const dx = n.p[0] - pa.p[0], dy = n.p[1] - pa.p[1], ang = Math.atan2(dy, dx);
      const rim = sstep(0.82, 0.98, envD(n.p));
      const cnt = Math.round((n.kids === 0 ? 6 : 4) * (1 + rim * 1.2));
      for (let k = 0;k < cnt; k++) {
        const t = r(), bx = pa.p[0] + dx * t, by = pa.p[1] + dy * t;
        const la = ang + (r() < 0.5 ? 1 : -1) * (0.3 + r() * 1.3), s = (3.4 + r() * 3.2) * (1 - rim * 0.42) * LS, off = s * (0.4 + r() * 1.3);
        const lf = leafAt(bx + Math.cos(la) * off + (r() - 0.5) * 4, by + Math.sin(la) * off + (r() - 0.5) * 4, n.p[2] + (r() - 0.5) * 10, s, la + (r() - 0.5) * 1.2, Math.sin(la) < 0 ? 1 : -1);
        lf.cl = cl < 0 ? clusterOf(n.parent) : cl;
        items.push(lf);
      }
    }
  }
  return items;
  function leafAt(x, y, z, s, ang, upper) {
    const P = [x, y, z], e = envD(P);
    const gN = norm([(x - C[0]) / RX, (y - C[1]) / (RYB * 0.993), z / RZ]);
    const nz = vnoise3(x / 34, y / 30) * 0.65 + vnoise3(x / 13, y / 12) * 0.35;
    const tv = (sstep(0.4, 0.62, nz) - 0.5) * 0.2;
    let v = 0.5 + 0.3 * dot(gN, SUN) + tv * 1.5 - sstep(0, -0.5, z / RZ) * 0.14 + upper * 0.05 + (r() - 0.5) * 0.05;
    v -= (1 - Math.min(1, e)) * 0.34 * sstep(0.15, -0.45, z / RZ);
    v -= sstep(C[1] + 0.34 * RYB, C[1] + 0.93 * RYB, y) * 0.08;
    v -= sstep(0.82, 1.02, e) * 0.16;
    v -= sstep(C[0] + 0.087 * RX, C[0] + 1.02 * RX, x) * 0.08;
    if (SP.tiers)
      v += 0.4 * (0.32 - tierFrac(P));
    return { kind: "leaf", x, y, z, s, ang, v, lit: v > 0.64 && z > -30 };
  }
}
function vnoise3(x, y) {
  const h = (i, j) => {
    let t = Math.imul(i * 374761393 + j * 668265263, 1274126177);
    t ^= t >>> 15;
    return (t >>> 0) % 1e4 / 1e4;
  };
  const xi = Math.floor(x), yi = Math.floor(y), xf = x - xi, yf = y - yi, u = xf * xf * (3 - 2 * xf), v = yf * yf * (3 - 2 * yf);
  return h(xi, yi) * (1 - u) * (1 - v) + h(xi + 1, yi) * u * (1 - v) + h(xi, yi + 1) * (1 - u) * v + h(xi + 1, yi + 1) * u * v;
}
var h01 = (x, y) => {
  const t = Math.sin(x * 12.9898 + y * 78.233) * 43758.5453;
  return t - Math.floor(t);
};
function leafPath(g, x, y, s, a) {
  const hv = h01(x, y), hv2 = h01(y, x);
  const nd = SP.needle ? 1 : 0;
  const c = Math.cos(a), sn = Math.sin(a), L = s * (0.85 + hv2 * 0.35) * (1 + 0.5 * nd), Wd = s * (nd ? 0.3 : 0.74);
  const up = hv < 0.25 ? 1.35 : 1, dn = hv < 0.25 ? 0.75 : 1;
  const p = (u, v) => [x + u * c - v * sn, y + u * sn + v * c];
  const [tx, ty] = p(L, 0), [bx, by] = p(-L * 0.8, 0), [ux, uy] = p(-L * 0.1, -Wd * 1.4 * up), [dx, dy] = p(-L * 0.1, Wd * 1.4 * dn);
  g.beginPath();
  g.moveTo(bx, by);
  if (hv >= 0.25 && hv < 0.42) {
    const [m1x, m1y] = p(-L * 0.2, -Wd * 0.75), [nx, ny] = p(L * 0.15, -Wd * 0.18), [m2x, m2y] = p(L * 0.55, -Wd * 0.55);
    g.quadraticCurveTo(m1x, m1y - 0, ...p(-L * 0.05, -Wd * 0.62));
    g.lineTo(nx, ny);
    g.quadraticCurveTo(m2x, m2y, tx, ty);
  } else
    g.quadraticCurveTo(ux, uy, tx, ty);
  if (hv >= 0.42 && hv < 0.54) {
    const [vx, vy] = p(L * 0.62, Wd * 0.08), [t2x, t2y] = p(L * 0.82, Wd * 0.5);
    g.lineTo(vx, vy);
    g.lineTo(t2x, t2y);
  }
  g.quadraticCurveTo(dx, dy, bx, by);
  g.closePath();
}
function drawSeg(g, s, litBand = false) {
  const dx = s.b[0] - s.a[0], dy = s.b[1] - s.a[1], L = Math.hypot(dx, dy) || 1, nx = -dy / L, ny = dx / L;
  const quad = (w0, w1, o0, o1) => {
    g.beginPath();
    g.moveTo(s.a[0] + nx * (o0 - w0 / 2), s.a[1] + ny * (o0 - w0 / 2));
    g.lineTo(s.b[0] + nx * (o1 - w1 / 2), s.b[1] + ny * (o1 - w1 / 2));
    g.lineTo(s.b[0] + nx * (o1 + w1 / 2), s.b[1] + ny * (o1 + w1 / 2));
    g.lineTo(s.a[0] + nx * (o0 + w0 / 2), s.a[1] + ny * (o0 + w0 / 2));
    g.closePath();
    g.fill();
    g.beginPath();
    g.arc(s.a[0] + nx * o0, s.a[1] + ny * o0, w0 / 2, 0, Math.PI * 2);
    g.fill();
  };
  const quadNoCap = (w0, w1, o0, o1) => {
    g.beginPath();
    g.moveTo(s.a[0] + nx * (o0 - w0 / 2), s.a[1] + ny * (o0 - w0 / 2));
    g.lineTo(s.b[0] + nx * (o1 - w1 / 2), s.b[1] + ny * (o1 - w1 / 2));
    g.lineTo(s.b[0] + nx * (o1 + w1 / 2), s.b[1] + ny * (o1 + w1 / 2));
    g.lineTo(s.a[0] + nx * (o0 + w0 / 2), s.a[1] + ny * (o0 + w0 / 2));
    g.closePath();
    g.fill();
  };
  if (!litBand) {
    const wa = s.w0 * (0.88 + 0.24 * h01(s.a[0], s.a[1])), wb = s.w1 * (0.88 + 0.24 * h01(s.b[0], s.b[1]));
    g.fillStyle = BK.body;
    quad(wa, wb, 0, 0);
    g.beginPath();
    g.arc(s.b[0], s.b[1], wb / 2, 0, Math.PI * 2);
    g.fill();
    return;
  }
  const litSide = nx < 0 ? 1 : -1;
  const lowK = sstep(F - 107, F + 18, (s.a[1] + s.b[1]) / 2);
  if (s.w0 > 1.8) {
    const k = 0.16 + 0.5 * lowK, off = litSide * (0.32 - 0.12 * lowK);
    g.strokeStyle = css(lerpC(hx(BK.lo), hx(BK.hi), lowK), 0.9);
    g.lineCap = "round";
    g.lineWidth = (s.w0 + s.w1) / 2 * k;
    g.beginPath();
    g.moveTo(s.a[0] + nx * s.w0 * off, s.a[1] + ny * s.w0 * off);
    g.lineTo(s.b[0] + nx * s.w1 * off, s.b[1] + ny * s.w1 * off);
    g.stroke();
  }
  const ux = dx / L, uy = dy / L, wm = (s.w0 + s.w1) / 2;
  if (wm > 5 && h01(s.a[0] + 3.1, s.a[1]) < 0.16) {
    const t = 0.2 + 0.6 * h01(s.a[1], s.a[0] + 1.7), px = s.a[0] + dx * t, py = s.a[1] + dy * t, sd = nx < 0 ? 1 : -1;
    const ex = px + nx * sd * wm * 0.5, ey = py + ny * sd * wm * 0.5;
    g.strokeStyle = BK.body;
    g.lineWidth = Math.max(0.8, wm * 0.14);
    g.lineCap = "round";
    g.beginPath();
    g.moveTo(ex, ey);
    g.lineTo(ex - nx * sd * wm * 0.45 + ux * 1.5, ey - ny * sd * wm * 0.45 + uy * 1.5);
    g.stroke();
    g.strokeStyle = css(lerpC(hx(BK.chip[0]), hx(BK.chip[1]), lowK), 0.75);
    g.lineWidth = Math.max(0.6, wm * 0.08);
    g.beginPath();
    g.moveTo(ex - ux * 1.2, ey - uy * 1.2);
    g.lineTo(ex - nx * sd * wm * 0.3 - ux * 0.6, ey - ny * sd * wm * 0.3 - uy * 0.6);
    g.stroke();
  }
  if (wm > 4.5 && h01(s.a[1] + 0.5, s.a[0] + 7) < 0.16) {
    const side = h01(s.b[0], s.a[1]) < 0.5 ? 1 : -1, ang = Math.atan2(uy, ux) + side * (0.7 + 0.4 * h01(s.b[1], 2));
    const len = 5 + 6 * h01(s.a[0], 9), px = (s.a[0] + s.b[0]) / 2, py = (s.a[1] + s.b[1]) / 2;
    const qx = px + Math.cos(ang) * len, qy = py + Math.sin(ang) * len, w0 = wm * 0.42, w1 = wm * 0.3, cx = -Math.sin(ang), cy = Math.cos(ang);
    g.fillStyle = BK.body;
    g.beginPath();
    g.moveTo(px + cx * w0 / 2, py + cy * w0 / 2);
    g.lineTo(qx + cx * w1 / 2, qy + cy * w1 / 2);
    g.lineTo(qx - cx * w1 / 2, qy - cy * w1 / 2);
    g.lineTo(px - cx * w0 / 2, py - cy * w0 / 2);
    g.closePath();
    g.fill();
    g.fillStyle = css(lerpC(hx(BK.chip[0]), hx(BK.stops[0]), lowK));
    g.beginPath();
    g.ellipse(qx, qy, w1 * 0.32, w1 * 0.55, ang, 0, Math.PI * 2);
    g.fill();
  }
}
function trunkBlend(g) {
  if (SP.stems)
    return;
  const c = document.createElement("canvas");
  c.width = W2 * S;
  c.height = H2 * S;
  const t = c.getContext("2d");
  t.scale(S, S);
  trunk(t, true);
  t.setTransform(1, 0, 0, 1, 0, 0);
  t.globalCompositeOperation = "destination-in";
  const k = (1066 - F) / 214;
  const fade = t.createLinearGradient(0, (1066 - 274 * k) * S, 0, (1066 - 220 * k) * S);
  fade.addColorStop(0, "rgba(0,0,0,0)");
  fade.addColorStop(1, "rgba(0,0,0,1)");
  t.fillStyle = fade;
  t.fillRect(0, 0, W2 * S, H2 * S);
  g.save();
  g.setTransform(1, 0, 0, 1, 0, 0);
  g.drawImage(c, 0, 0);
  g.restore();
}
function trunk(g, extend = false) {
  if (SP.stems)
    return;
  const k = (1066 - F) / 214, straight = !(SP.lean || SP.curve), GI = SP.girth;
  if (straight && k === 1 && TW === 1 && !GI) {
    trunkBase(g, extend);
    return;
  }
  const c = document.createElement("canvas");
  c.width = W2 * S;
  c.height = H2 * S;
  const t = c.getContext("2d");
  t.scale(S, S);
  t.translate(337, 1066);
  t.scale(GI ? 1 : TW, k);
  t.translate(-337, -1066);
  trunkBase(t, extend);
  g.save();
  g.setTransform(1, 0, 0, 1, 0, 0);
  if (straight && !GI)
    g.drawImage(c, 0, 0);
  else {
    const y0 = Math.max(0, Math.floor((F - 90) * S));
    for (let y = y0;y < 1072 * S; y += 2) {
      const f = Math.min(1, Math.max(0, (1066 - y / S) / (1066 - F)));
      const gw = GI ? 1 + (GI - 1) * Math.pow(1 - f, 0.7) + GI * 0.5 * Math.pow(1 - f, 6) : 1;
      g.drawImage(c, 0, y, W2 * S, 2, (trunkOff(f) + 337 - 337 * gw) * S, y, W2 * S * gw, 2);
    }
  }
  g.restore();
}
function trunkBase(g, extend = false) {
  const pts = [[337, 1066], [336, 1046], [336, 1010], [337, 950], [340, 900], [342, 852]];
  if (extend)
    pts.push([341, 822], [339.6, 792]);
  const wAt = (i) => i === 0 ? 38 : 29 - i * 1.9;
  const left = [], right = [];
  const dent = (y, y0, depth) => depth * Math.max(0, 1 - Math.abs(y - y0) / 7);
  for (let i = 0;i < pts.length - 1; i++) {
    const [x0, y0] = pts[i], [x1, y1] = pts[i + 1], n = Math.max(1, Math.round(Math.abs(y1 - y0) / 4));
    for (let k = 0;k < n; k++) {
      const t = k / n, x = x0 + (x1 - x0) * t, y = y0 + (y1 - y0) * t, w = wAt(i) + (wAt(i + 1) - wAt(i)) * t;
      const wl = (vnoise3(y / 11, 3.7) - 0.5) * 2.2 + dent(y, 968, 2.6), wr = (vnoise3(y / 9, 8.1) - 0.5) * 2.4 + dent(y, 905, 3.2);
      left.push([x - w / 2 + wl, y]);
      right.push([x + w / 2 - wr, y]);
    }
  }
  left.push([pts[pts.length - 1][0] - wAt(pts.length - 1) / 2, pts[pts.length - 1][1]]);
  right.push([pts[pts.length - 1][0] + wAt(pts.length - 1) / 2, pts[pts.length - 1][1]]);
  const tg = g.createLinearGradient(318, 0, 351, 0);
  BK.stops.forEach((c, i) => tg.addColorStop([0, 0.4, 0.66, 0.78, 1][i], c));
  g.beginPath();
  g.moveTo(...left[0]);
  for (const p of left)
    g.lineTo(...p);
  for (const p of [...right].reverse())
    g.lineTo(...p);
  g.closePath();
  g.fillStyle = tg;
  g.fill();
  if (SP.bark === "birch") {
    g.save();
    g.clip();
    const rb = rng(31 + SEED);
    for (let i = 0;i < 46; i++) {
      const y = 800 + rb() * 262, x = 318 + rb() * 34, len = 3 + rb() * 9;
      g.fillStyle = `rgba(40,38,48,${0.45 + rb() * 0.4})`;
      g.beginPath();
      g.ellipse(x, y, len / 2, 0.6 + rb() * 1.1, (rb() - 0.5) * 0.15, 0, Math.PI * 2);
      g.fill();
    }
    for (let i = 0;i < 6; i++) {
      const y = 840 + rb() * 220, x = 318 + rb() * 30;
      g.fillStyle = "rgba(34,32,40,0.75)";
      g.beginPath();
      g.ellipse(x, y, 3 + rb() * 5, 2 + rb() * 3, rb(), 0, Math.PI * 2);
      g.fill();
    }
    g.restore();
  }
  const r = rng(9);
  for (let i = 0;i < 16; i++) {
    const y = 870 + r() * 180, x = 329 + r() * 13;
    g.strokeStyle = r() < 0.5 ? BK.mkL : BK.mkD;
    g.lineWidth = 0.8 + r();
    g.beginPath();
    g.moveTo(x, y);
    g.lineTo(x + (r() - 0.5) * 2, y + 8 + r() * 22);
    g.stroke();
  }
  g.fillStyle = "rgba(200,160,160,0.12)";
  g.fillRect(330, 990, 6, 60);
  const edgeAt = (y) => {
    let bi = 0;
    for (let i = 0;i < left.length; i++)
      if (Math.abs(left[i][1] - y) < Math.abs(left[bi][1] - y))
        bi = i;
    return [left[bi][0], right[bi][0]];
  };
  for (let i = 0;i < 7; i++) {
    const y = 870 + r() * 175, [lx, rx] = edgeAt(y), len = 2 + r() * 6, x = lx + len / 2 + 2 + r() * Math.max(1, rx - lx - len - 4);
    const tilt = (r() - 0.5) * 3;
    g.strokeStyle = BK.crack(0.3 + r() * 0.3);
    g.lineWidth = 0.7 + r() * 0.8;
    g.beginPath();
    g.moveTo(x - len / 2, y - tilt / 2);
    g.quadraticCurveTo(x, y + 1.2 + r(), x + len / 2, y + tilt / 2);
    g.stroke();
    if (r() < 0.4) {
      g.strokeStyle = BK.lip(0.45);
      g.lineWidth = 0.6;
      g.beginPath();
      g.moveTo(x - len / 2, y - tilt / 2 - 1);
      g.quadraticCurveTo(x, y + 0.2, x + len / 2, y + tilt / 2 - 1.2);
      g.stroke();
    }
  }
  g.fillStyle = BK.crack(0.6);
  g.beginPath();
  g.ellipse(328.2, 968, 1.6, 5.5, 0, 0, Math.PI * 2);
  g.fill();
  g.fillStyle = BK.knot[0];
  g.beginPath();
  g.ellipse(332, 1003, 2.6, 4.2, 0.1, 0, Math.PI * 2);
  g.fill();
  g.fillStyle = BK.knot[1];
  g.beginPath();
  g.ellipse(332.4, 1003.6, 1.3, 2.6, 0.1, 0, Math.PI * 2);
  g.fill();
  g.strokeStyle = BK.lip(0.8);
  g.lineWidth = 0.9;
  g.beginPath();
  g.ellipse(332, 1003, 3.4, 5, 0.1, Math.PI * 0.95, Math.PI * 1.6);
  g.stroke();
  for (let i = 0;i < 6; i++) {
    const y = 880 + r() * 160, x = edgeAt(y)[0] + 2.5 + r() * 5;
    g.fillStyle = BK.lip(0.7);
    g.beginPath();
    g.ellipse(x, y, 0.8 + r(), 1.6 + r() * 2, 0, 0, Math.PI * 2);
    g.fill();
  }
  if (!extend) {
    g.fillStyle = BK.knot[1];
    g.beginPath();
    g.moveTo(330, 938);
    g.lineTo(322, 926);
    g.lineTo(325.5, 923.5);
    g.lineTo(331, 930);
    g.closePath();
    g.fill();
    g.fillStyle = BK.stops[1];
    g.beginPath();
    g.ellipse(323.6, 924.6, 1.5, 2.4, 0.6, 0, Math.PI * 2);
    g.fill();
    g.strokeStyle = BK.mkD;
    g.lineWidth = 0.9;
    g.beginPath();
    g.moveTo(330, 931);
    g.lineTo(325, 924.5);
    g.stroke();
  }
}
function foreBunches(g, only = -1) {
  const r = rng(515);
  let bi = -1;
  const B = [
    [296, 706, 26, 46, -2.4],
    [394, 730, 24, 40, -0.7],
    [346, 652, 22, 34, -1.6],
    [248, 754, 21, 32, -2.7],
    [450, 688, 22, 34, -0.4],
    [318, 786, 15, 20, -2.2],
    [412, 792, 14, 18, -0.9],
    [212, 668, 18, 26, -2.9]
  ];
  for (const [cx1, cy1, R0, n, ta] of B.slice(0, SP.bunches ?? 8)) {
    bi++;
    const cx0 = C[0] + (cx1 - 333) / 312 * RX, cy0 = C[1] + (cy1 - 548) / 272 * RYB, R = R0 * LS;
    const cx = cx0 + (SEED ? (h01(SEED + cx1, 1.3) - 0.5) * 30 : 0), cy = cy0 + (SEED ? (h01(cy1, SEED + 2.1) - 0.5) * 24 : 0);
    const alt = isAlt(cx0, cy0);
    const tx0 = cx - Math.cos(ta) * R * 1.1, ty0 = cy - Math.sin(ta) * R * 1.1, tx1 = cx + Math.cos(ta) * R * 0.6, ty1 = cy + Math.sin(ta) * R * 0.6;
    const L = [];
    for (let i = 0;i < n; i++) {
      const a = r() * 6.28, d = Math.sqrt(r()) * R, x = cx + Math.cos(a) * d, y = cy + Math.sin(a) * d * 0.8;
      const lx = (x - cx) / R, ly = (y - cy) / R;
      const v = 0.36 - 0.16 * ly - 0.08 * lx + (r() - 0.5) * 0.08 + (ly < -0.35 && lx < 0.3 ? 0.12 : 0);
      L.push([x, y, 4.6 + r() * 3.2, a + (r() - 0.5) * 1.4, v]);
    }
    if (only >= 0 && bi !== only)
      continue;
    BUNCH = { cx, cy, R, px: tx0, py: ty0 };
    g.strokeStyle = BK.body;
    g.lineWidth = 1.6;
    g.lineCap = "round";
    g.beginPath();
    g.moveTo(tx0, ty0);
    g.quadraticCurveTo((tx0 + tx1) / 2 + 3, (ty0 + ty1) / 2 + 2, tx1, ty1);
    g.stroke();
    for (const [x, y, s, a, v] of L) {
      g.fillStyle = css(leafColour(Math.min(v - 0.14, 0.3), alt));
      leafPath(g, x + 0.8, y + 1.2, s * 1.45 * LS, a);
      g.fill();
    }
    L.sort((p, q) => p[4] - q[4]);
    for (const [x, y, s, a, v] of L) {
      g.fillStyle = css(leafColour(v, alt));
      leafPath(g, x, y, s * LS, a);
      g.fill();
    }
  }
}
function farLeaves() {
  const rf = rng(4242), out = [];
  const n = Math.round(2600 * DENS * Math.min(1.5, Math.max(0.5, RX * (RYT + RYB) / (312 * 572))));
  const yLow = C[1] + 0.69 * RYB;
  for (let i = 0;i < n; i++) {
    const x = C[0] + (rf() * 2 - 1) * RX * 1.058, y = C[1] + (rf() * 2 - 1) * RYT * 0.967, e = envD([x, y, 0]);
    if (e > 0.9 || y > (SP.stems ? 1058 : F - 22))
      continue;
    if (SP.open !== false && y > yLow && Math.abs(x - FX - 1) < 30 * TW + (y - yLow) * 0.9 && rf() < 0.75)
      continue;
    if (SP.tiers && tierFrac([x, y, 0]) > 0.74)
      continue;
    const v = 0.24 + 0.12 * rf() + 0.08 * sstep(0.6, 0.2, (y - (C[1] - RYT)) / (RYT + RYB));
    out.push([x, y, (3.5 + rf() * 3) * LS, rf() * 6.28, css(lerpC(leafColour(v), FARMIX, 0.22))]);
  }
  return out;
}
function speckList() {
  const rs = rng(808), out = [];
  for (let i = 0;i < 380 * DENS; i++) {
    const x = C[0] + (rs() * 2 - 1) * RX * 0.962, y = C[1] - RYT * 0.993 + rs() * (RYT * 0.993 + RYB * 0.816), e = envD([x, y, 0]);
    if (e > 0.92 || e < 0.25 || rs() > 0.35 + 0.5 * sstep(0.5, 0.9, e))
      continue;
    out.push([x, y, 1.4 + rs() * 2.6, rs() * 3]);
  }
  return out;
}
function mottleList(r, n = 2600) {
  const out = [];
  for (let i = 0;i < n; i++) {
    const x = C[0] - RX * 1.026 + r() * RX * 2.052, y = C[1] - RYT * 1.093 + r() * (RYT * 1.093 + RYB * 0.993), s = 3 + r() * 7;
    const light = r() < 0.5;
    out.push([x, y, s, r() * 3, light]);
  }
  return out;
}
var lowLimbs = (items) => items.filter((it) => it.kind === "seg" && it.w0 > 4.2 * Math.max(0.6, TW) && Math.max(it.a[1], it.b[1]) > C[1] + 0.34 * RYB && it.z > -25);
function buildTree(seed = 0, sp = STUDY) {
  SEED = seed;
  useSpecies(sp);
  const tree = document.createElement("canvas");
  tree.width = W2 * S;
  tree.height = H2 * S;
  const g = tree.getContext("2d");
  g.scale(S, S);
  trunk(g);
  const items = grow();
  items.sort((p, q) => p.z - q.z);
  const r = rng(77);
  for (const [x, y, s, a, col] of farLeaves()) {
    g.fillStyle = col;
    leafPath(g, x, y, s, a);
    g.fill();
  }
  for (const it of items)
    if (it.kind === "leaf") {
      g.fillStyle = css(leafColour(Math.min(it.v - 0.12, 0.34), isAlt(it.x, it.y)));
      leafPath(g, it.x + 1, it.y + 1.5, it.s * (1.75 - 0.7 * sstep(0.8, 1, envD([it.x, it.y, it.z]))), it.ang);
      g.fill();
    }
  const litC = document.createElement("canvas");
  litC.width = W2 * S;
  litC.height = H2 * S;
  const lg = litC.getContext("2d");
  lg.scale(S, S);
  for (const it of items) {
    if (it.kind === "seg") {
      if (it.w0 > 3.2 || it.w0 > 1.4 && it.z < -20)
        drawSeg(g, it);
      continue;
    }
    const alt = isAlt(it.x, it.y);
    g.fillStyle = css(leafColour(it.v + (r() - 0.5) * 0.03, alt));
    leafPath(g, it.x, it.y, it.s, it.ang);
    g.fill();
    if (it.lit) {
      lg.fillStyle = css(leafColour(it.v + 0.02, alt));
      for (let k = 0;k < 2; k++) {
        leafPath(lg, it.x + (r() - 0.5) * 4, it.y + (r() - 0.5) * 3, it.s * (1 + r() * 0.2), it.ang + (r() - 0.5) * 0.6);
        lg.fill();
      }
    }
  }
  lg.globalCompositeOperation = "source-atop";
  for (const [x, y, s, a, light] of mottleList(r)) {
    lg.fillStyle = light ? MOT_L : MOT_D;
    lg.beginPath();
    lg.ellipse(x, y, s, s * 0.7, a, 0, Math.PI * 2);
    lg.fill();
  }
  g.save();
  g.setTransform(1, 0, 0, 1, 0, 0);
  g.filter = "blur(0.6px)";
  g.drawImage(litC, 0, 0);
  g.restore();
  const tg2 = tree.getContext("2d");
  tg2.save();
  tg2.globalCompositeOperation = "destination-out";
  tg2.fillStyle = "#000";
  for (const [x, y, s, a] of speckList()) {
    leafPath(tg2, x, y, s, a);
    tg2.fill();
  }
  tg2.restore();
  const low = lowLimbs(items);
  for (const it of low)
    drawSeg(g, it);
  for (const it of low)
    drawSeg(g, it, true);
  trunkBlend(g);
  foreBunches(g);
  SEED = 0;
  useSpecies(STUDY);
  return tree;
}
var BUNCH = { cx: 0, cy: 0, R: 0, px: 0, py: 0 };
function buildTreePieces(seed = 0, sp = STUDY) {
  SEED = seed;
  useSpecies(sp);
  const full = () => {
    const c = document.createElement("canvas");
    c.width = W2 * S;
    c.height = H2 * S;
    const g = c.getContext("2d");
    g.scale(S, S);
    return { c, g };
  };
  const T = full(), B = full(), D = full();
  const fc = css(lerpC(RAMP[8][1], [235, 245, 215], 0.7));
  trunk(T.g);
  const items = grow();
  items.sort((p, q) => p.z - q.z);
  const leaves = items.filter((it) => it.kind === "leaf");
  const pivIds = [...PIVOTS.keys()];
  const nearestCl = (x, y) => {
    let best = pivIds[0], bd = 1e9;
    for (const id of pivIds) {
      const p = PIVOTS.get(id);
      const d = (p[0] - x) ** 2 + (p[1] - y) ** 2;
      if (d < bd) {
        bd = d;
        best = id;
      }
    }
    return best;
  };
  for (const lf of leaves)
    if (lf.cl === undefined || lf.cl < 0)
      lf.cl = nearestCl(lf.x, lf.y);
  const groups = new Map;
  const grp = (id) => {
    if (!groups.has(id))
      groups.set(id, { id, leaves: [], segs: [], far: [], z: 0 });
    return groups.get(id);
  };
  for (const lf of leaves)
    grp(lf.cl).leaves.push(lf);
  for (const it of items)
    if (it.kind === "seg") {
      if (it.cl !== undefined && it.cl >= 0 && groups.has(it.cl))
        groups.get(it.cl).segs.push(it);
      else if (it.w0 > 3.2 || it.w0 > 1.4 && it.z < -20)
        drawSeg(B.g, it);
    }
  for (const f of farLeaves()) {
    const id = nearestCl(f[0], f[1]);
    if (groups.has(id))
      groups.get(id).far.push(f);
  }
  const gl = [...groups.values()].filter((g) => g.leaves.length > 0);
  for (const g of gl)
    g.z = g.leaves.reduce((s, l) => s + l.z, 0) / g.leaves.length;
  gl.sort((a, b) => a.z - b.z);
  const zc = gl.length ? gl[Math.floor(gl.length * 0.4)].z : 0;
  const r = rng(77);
  const specks = speckList();
  const mottles = mottleList(rng(99));
  const clusterPiece = (g) => {
    let x0 = 1e9, y0 = 1e9, x1 = -1e9, y1 = -1e9;
    const grow = (x, y, s) => {
      x0 = Math.min(x0, x - s);
      y0 = Math.min(y0, y - s);
      x1 = Math.max(x1, x + s);
      y1 = Math.max(y1, y + s);
    };
    for (const l of g.leaves)
      grow(l.x, l.y, l.s * 2.6 + 4);
    for (const f of g.far)
      grow(f[0], f[1], f[2] * 2);
    for (const s of g.segs) {
      grow(s.a[0], s.a[1], s.w0 + 2);
      grow(s.b[0], s.b[1], s.w0 + 2);
    }
    const piv = PIVOTS.get(g.id);
    grow(piv[0], piv[1], 4);
    x0 = Math.floor(x0);
    y0 = Math.floor(y0);
    const c = document.createElement("canvas");
    c.width = Math.ceil((x1 - x0) * S) + 2;
    c.height = Math.ceil((y1 - y0) * S) + 2;
    const k = c.getContext("2d");
    k.scale(S, S);
    k.translate(-x0, -y0);
    for (const [x, y, s, a, col] of g.far) {
      k.fillStyle = col;
      leafPath(k, x, y, s, a);
      k.fill();
    }
    for (const l of g.leaves) {
      k.fillStyle = css(leafColour(Math.min(l.v - 0.12, 0.34), isAlt(l.x, l.y)));
      leafPath(k, l.x + 1, l.y + 1.5, l.s * (1.75 - 0.7 * sstep(0.8, 1, envD([l.x, l.y, l.z]))), l.ang);
      k.fill();
    }
    const own = [...g.segs, ...g.leaves].sort((a, b) => a.z - b.z);
    const lit = document.createElement("canvas");
    lit.width = c.width;
    lit.height = c.height;
    const lg = lit.getContext("2d");
    lg.scale(S, S);
    lg.translate(-x0, -y0);
    for (const it of own) {
      if (it.kind === "seg") {
        if (it.w0 > 1.4)
          drawSeg(k, it);
        continue;
      }
      const alt = isAlt(it.x, it.y);
      k.fillStyle = css(leafColour(it.v + (r() - 0.5) * 0.03, alt));
      leafPath(k, it.x, it.y, it.s, it.ang);
      k.fill();
      if (it.lit) {
        lg.fillStyle = css(leafColour(it.v + 0.02, alt));
        for (let q = 0;q < 2; q++) {
          leafPath(lg, it.x + (r() - 0.5) * 4, it.y + (r() - 0.5) * 3, it.s * (1 + r() * 0.2), it.ang + (r() - 0.5) * 0.6);
          lg.fill();
        }
      }
    }
    lg.globalCompositeOperation = "source-atop";
    for (const [x, y, s, a, light] of mottles) {
      if (x < x0 - 10 || x > x1 + 10 || y < y0 - 10 || y > y1 + 10)
        continue;
      lg.fillStyle = light ? MOT_L : MOT_D;
      lg.beginPath();
      lg.ellipse(x, y, s, s * 0.7, a, 0, Math.PI * 2);
      lg.fill();
    }
    k.save();
    k.setTransform(1, 0, 0, 1, 0, 0);
    k.filter = "blur(0.6px)";
    k.drawImage(lit, 0, 0);
    k.restore();
    k.save();
    k.globalCompositeOperation = "destination-out";
    k.fillStyle = "#000";
    for (const [x, y, s, a] of specks)
      if (x > x0 && x < x1 && y > y0 && y < y1) {
        leafPath(k, x, y, s, a);
        k.fill();
      }
    k.restore();
    const cxm = g.leaves.reduce((s, l) => s + l.x, 0) / g.leaves.length, cym = g.leaves.reduce((s, l) => s + l.y, 0) / g.leaves.length;
    const fl = [];
    for (const l of g.leaves)
      if (h01(l.x * 1.7, l.y * 0.3) < 0.06)
        fl.push(l.x, l.y);
    return { kind: "cluster", c, x: x0, y: y0, px: piv[0], py: piv[1], ph: h01(g.id * 0.37, seed + 0.5), rim: sstep(0.6, 0.95, envD([cxm, cym, 0])), flecks: fl, fc };
  };
  const back = gl.filter((g) => g.z < zc).map(clusterPiece), front = gl.filter((g) => g.z >= zc).map(clusterPiece);
  const low = lowLimbs(items);
  for (const it of low)
    drawSeg(D.g, it);
  for (const it of low)
    drawSeg(D.g, it, true);
  trunkBlend(D.g);
  const bunches = [];
  const dry = document.createElement("canvas").getContext("2d");
  const nb = SP.bunches ?? 8;
  for (let i = 0;i < nb; i++) {
    foreBunches(dry, i);
    const { cx, cy, R, px, py } = BUNCH;
    const x0 = Math.floor(Math.min(cx - R * 1.6 * LS, px - 4)), y0 = Math.floor(Math.min(cy - R * 1.6 * LS, py - 4));
    const x1 = Math.max(cx + R * 1.6 * LS, px + 4), y1 = Math.max(cy + R * 1.6 * LS, py + 4);
    const c = document.createElement("canvas");
    c.width = Math.ceil((x1 - x0) * S);
    c.height = Math.ceil((y1 - y0) * S);
    const k = c.getContext("2d");
    k.scale(S, S);
    k.translate(-x0, -y0);
    foreBunches(k, i);
    const fl = [];
    for (let q = 0;q < 6; q++)
      fl.push(cx + (h01(i, q) - 0.5) * R * 1.4, cy + (h01(q, i + 3) - 0.5) * R);
    bunches.push({ kind: "cluster", c, x: x0, y: y0, px, py, ph: h01(i + 0.3, seed + 7), rim: 0.6, flecks: fl, fc });
  }
  const bx0 = Math.max(0, Math.floor(Math.min(C[0] - RX * 1.3, FX - 60, 300) - 20)), bx1 = Math.min(W2, Math.ceil(Math.max(C[0] + RX * 1.3, FX + 60, 380) + 20));
  const by0 = Math.max(0, Math.floor(C[1] - RYT * 1.25 - 30)), by1 = 1080;
  const wood = (src) => {
    const c = document.createElement("canvas");
    c.width = (bx1 - bx0) * S;
    c.height = (by1 - by0) * S;
    c.getContext("2d").drawImage(src, -bx0 * S, -by0 * S);
    return { kind: "wood", c, x: bx0, y: by0, px: 0, py: 0, ph: 0, rim: 0, flecks: [], fc };
  };
  SEED = 0;
  useSpecies(STUDY);
  return [wood(T.c), ...back, wood(B.c), ...front, wood(D.c), ...bunches];
}

// ../.gemini/antigravity-ide/brain/0e8f8337-86ec-4ecb-b992-4a52b94201f8/scratch/codeframes-anime-scenes/engine/anime/tree/species.ts
var SPECIES = {
  oak: STUDY,
  linden: { id: "linden", cy: 520, rx: 238, ryT: 345, ryB: 270, taper: 0.16, fork: 870, tw: 0.85, bark: "brown", leaf: "lime", ls: 0.95 },
  poplar: { id: "poplar", cy: 500, rx: 132, ryT: 410, ryB: 340, rz: 120, taper: 0.06, rag: 0.7, fork: 930, tw: 0.7, leader: -0.25, limbs: 1, bark: "grey", leaf: "deep", ls: 0.85, bunches: 3 },
  spread: { id: "spread", cx: 350, cy: 640, rx: 330, ryT: 178, ryB: 150, rz: 200, taper: 0.6, fork: 862, tw: 1.25, bark: "grey", leaf: "green", accent: ["olive", 0.18] },
  birch: { id: "birch", cy: 480, rx: 200, ryT: 340, ryB: 285, taper: 0.22, rag: 1.3, fork: 880, tw: 0.5, bark: "birch", leaf: "lime", accent: ["gold", 0.16], ls: 0.78, bunches: 5 },
  pine: { id: "pine", cy: 560, rx: 205, ryT: 460, ryB: 400, rz: 170, shape: "cone", tiers: 8, rag: 0.8, fork: 985, tw: 0.75, leader: -0.95, limbs: 0, bark: "dark", leaf: "pine", needle: true, bunches: 0, open: false },
  fir: { id: "fir", cy: 545, rx: 232, ryT: 440, ryB: 345, rz: 180, shape: "cone", rag: 1.1, fork: 935, tw: 0.75, leader: -0.7, limbs: 1, bark: "brown", leaf: "deep", bunches: 3, open: false },
  autumn: { id: "autumn", cy: 560, rx: 285, ryT: 280, ryB: 250, fork: 860, bark: "brown", leaf: "autumn", accent: ["olive", 0.28] },
  faded: { id: "faded", cy: 575, rx: 262, ryT: 262, ryB: 238, rag: 1.25, fork: 868, tw: 0.9, bark: "brown", leaf: "faded", accent: ["olive", 0.35], dens: 0.72, bunches: 5 },
  gold: { id: "gold", cy: 520, rx: 250, ryT: 330, ryB: 265, taper: 0.2, fork: 870, tw: 0.85, bark: "grey", leaf: "green", accent: ["gold", 0.32] },
  lean: { id: "lean", cy: 470, rx: 245, ryT: 215, ryB: 200, taper: 0.35, rag: 1.2, fork: 820, lean: 72, curve: -32, tw: 0.78, bark: "grey", leaf: "green", bunches: 5 },
  teal: { id: "teal", cy: 560, rx: 278, ryT: 285, ryB: 245, fork: 862, bark: "grey", leaf: "teal" },
  rust: { id: "rust", cy: 600, rx: 245, ryT: 245, ryB: 215, fork: 880, tw: 0.8, bark: "brown", leaf: "rust", accent: ["autumn", 0.4], bunches: 6 },
  hero: { id: "hero", cx: 337, cy: 560, rx: 322, ryT: 300, ryB: 240, rz: 260, taper: 0.4, rag: 1.15, fork: 830, curve: -10, tw: 1.4, girth: 2.7, leader: 0.4, limbs: 4, bark: "brown", leaf: "green", accent: ["olive", 0.22], dens: 1.35, bunches: 13, open: true },
  shrub: { id: "shrub", cy: 952, rx: 250, ryT: 125, ryB: 108, rz: 150, rag: 1.4, fork: 1066, tw: 0.4, stems: 5, bark: "brown", leaf: "green", accent: ["olive", 0.25], ls: 0.85, bunches: 0, open: false },
  shrubDry: { id: "shrubDry", cy: 975, rx: 190, ryT: 95, ryB: 86, rz: 120, rag: 1.5, fork: 1066, tw: 0.35, stems: 4, bark: "brown", leaf: "olive", accent: ["faded", 0.3], ls: 0.8, bunches: 0, open: false }
};
var SPECIES_IDS = Object.keys(SPECIES);

// ../.gemini/antigravity-ide/brain/0e8f8337-86ec-4ecb-b992-4a52b94201f8/scratch/codeframes-anime-scenes/engine/anime/hillside/trees.ts
var TB = { x: 337, y: 1066 };
var REF = 620;
var SS = 1.08;
var mk = (w, h) => {
  const c = document.createElement("canvas");
  c.width = Math.max(1, Math.ceil(w));
  c.height = Math.max(1, Math.ceil(h));
  return c;
};
function leafColours(id) {
  const sp = SPECIES[id], main = RAMPS[sp.leaf];
  const out = [main[5], main[6], main[7], main[8], main[7]];
  if (sp.accent) {
    const a = RAMPS[sp.accent[0]];
    out.push(a[6], a[8]);
  }
  return out;
}
function scaled(src, s, L) {
  const pad = Math.ceil(L.blur * 2) + 1, c = mk(src.width * s / 2 + pad * 2, src.height * s / 2 + pad * 2), g = c.getContext("2d");
  g.imageSmoothingQuality = "high";
  const f = [L.filter, L.blur > 0 ? `blur(${L.blur}px)` : ""].filter((x) => x && x !== "none").join(" ");
  g.filter = f || "none";
  g.drawImage(src, pad, pad, src.width * s / 2, src.height * s / 2);
  g.filter = "none";
  if (L.hz > 0) {
    g.globalCompositeOperation = "source-atop";
    g.fillStyle = L.hzCol;
    g.globalAlpha = L.hz;
    g.fillRect(0, 0, c.width, c.height);
  }
  return { c, pad };
}
function liveCells(c, rows, cols) {
  const d = c.getContext("2d").getImageData(0, 0, c.width, c.height).data, out = [];
  const ch = c.height / rows, cw = c.width / cols;
  for (let i = 0;i < rows; i++)
    for (let j = 0;j < cols; j++) {
      let hit = false;
      const y0 = Math.floor(i * ch), y1 = Math.min(c.height, Math.ceil((i + 1) * ch)), x0 = Math.floor(j * cw), x1 = Math.min(c.width, Math.ceil((j + 1) * cw));
      for (let y = y0;y < y1 && !hit; y += 2)
        for (let x = x0;x < x1; x += 2)
          if (d[(y * c.width + x) * 4 + 3] > 6) {
            hit = true;
            break;
          }
      if (hit)
        out.push(i, j);
    }
  return Int32Array.from(out);
}
var WMASK = { lean: 1, limb: 1, leaf: 1, cloth: 1 };
var BASES = new Map;
function clearBases() {
  BASES.clear();
}
function plant(id, seed, x, base, scale, par, L, detail = 1, over) {
  const sp = over ? { ...SPECIES[id], ...over } : SPECIES[id], cls = WCLASS[id] ?? "heavy", m = REF * scale / 818, s = m * SS;
  const r = Math.sin((x + seed * 13.7) * 12.9898) * 43758.5453, ph = (r - Math.floor(r)) * 6.283;
  const rows = Math.max(6, Math.round(34 * Math.min(1, m) * detail)), cols = Math.max(2, Math.round(10 * Math.min(1, m) * detail));
  const T = {
    id,
    cls,
    x,
    base,
    par,
    s,
    sc: 1 / SS,
    m,
    pieces: [],
    top: sp.cy - sp.ryT,
    ccx: sp.cx ?? 333 + (sp.lean ?? 0),
    ccy: sp.cy,
    cr: sp.rx,
    ry: sp.ryT,
    ph,
    lean: cls === "hero" ? 0 : Math.sin(ph * 3.1) * 0.5 * 0.02,
    amp: 26,
    rows,
    cols,
    strips: Math.max(1, Math.round(9 * Math.min(1, m * 1.3) * detail)),
    cols2: leafColours(id)
  };
  if (cls === "shrub") {
    T.flat = scaled(buildTree(seed, sp), s, L).c;
    return T;
  }
  const key = `${id}#${seed}#${over ? JSON.stringify(over) : ""}`;
  if (!BASES.has(key))
    BASES.set(key, buildTreePieces(seed, sp));
  T.pieces = BASES.get(key).map((P) => {
    const { c, pad } = scaled(P.c, s, L);
    const hp = { ...P, c, pad };
    if (P.kind === "wood")
      hp.cells = liveCells(c, rows, cols);
    return hp;
  });
  return T;
}
function field(T, xs, t) {
  const R = WRESP[T.cls], G = wind(xs, t), Gs = windLag(xs, t, R.lagA, R.lagD);
  const hgt = TB.y - T.top;
  const lean = (T.lean * hgt + T.amp * R.amp * (Gs - 0.22) + 2.2 * R.amp * noise1(t * 0.4 * R.fq + T.ph)) * WMASK.lean;
  const bob = (0.45 + 0.55 * G) * Math.min(1.4, R.limb) * WMASK.limb, trail = R.limb * (Gs - 0.18) * WMASK.limb;
  return (u, v) => {
    const f = Math.max(0, Math.min(1.15, (TB.y - v) / hgt)), fb = Math.max(0, (f - R.from) / (1 - R.from));
    let dx = lean * Math.pow(fb, R.exp), dy = 0;
    const axis = TB.x + (T.ccx - TB.x) * Math.min(1, f * 1.3);
    const rr = (u - axis) / T.cr, a = Math.pow(Math.min(1.3, Math.abs(rr)), 1.6) * Math.min(1, f * 1.8);
    if (a > 0.002) {
      const side = rr > 0 ? 1 : -1;
      dy += a * T.cr * 0.028 * (bob * Math.sin(t * 1.35 * R.fq + side * 1.7 + T.ph + v * 0.004) + 0.35 * trail * side);
      dx += a * T.cr * 0.03 * trail * (rr > 0 ? 1 : 0.6) + a * T.cr * 0.008 * bob * Math.sin(t * 1.1 * R.fq + T.ph * 2 + side);
    }
    return [dx, dy];
  };
}
function contactShadow(g, x, y, rx) {
  if (rx < 1)
    return;
  g.save();
  g.globalCompositeOperation = "multiply";
  g.translate(x, y);
  g.scale(1, 0.22);
  const cg = g.createRadialGradient(0, 0, 0, 0, 0, rx);
  cg.addColorStop(0, "rgba(30,44,70,0.62)");
  cg.addColorStop(0.55, "rgba(56,76,96,0.28)");
  cg.addColorStop(1, "rgba(90,110,120,0)");
  g.fillStyle = cg;
  g.fillRect(-rx, -rx, rx * 2, rx * 2);
  g.restore();
}
function drawCloth(g, T, x, t) {
  const { flat: c, s: k, sc } = T, top = T.top - 40, wpx = T.cr * 2 * T.m;
  const G = wind(x, t), Gs = windLag(x, t, 0.2, 0.5);
  const lean = wpx * 0.035 * (Gs - 0.22), wave = wpx * 0.012 * (0.35 + G);
  const pad = (c.width - 720 * k) / 2;
  const y0 = Math.floor(top * k), y1 = Math.ceil(1070 * k), st = Math.max(2, Math.round(3 / sc));
  for (let sy = y0;sy < y1; sy += st) {
    const v = (sy + st / 2) / k, f = Math.max(0, Math.min(1, (1066 - v) / (1066 - top)));
    const dx = lean * Math.pow(f, 1.4) + wave * f * Math.sin(t * 1.9 - f * 2.6 + T.ph) + wave * 0.4 * f * Math.sin(t * 3.1 - f * 4 + T.ph * 2);
    const dy = -wave * 0.25 * f * f * Math.max(0, Math.sin(t * 1.9 - f * 2.6 + T.ph));
    g.drawImage(c, 0, sy + pad, c.width, st + 1, x - (TB.x * k + pad) * sc + dx, T.base + (sy - TB.y * k) * sc + dy, c.width * sc, (st + 1) * sc);
  }
}
function drawTree(g, T, t, p, pan) {
  const x = T.x - pan * T.par * p;
  if (x < -700 || x > W + 700)
    return;
  const { m, sc } = T;
  contactShadow(g, x, T.base, (T.flat ? T.cr * 0.95 : 52) * m);
  if (T.flat) {
    drawCloth(g, T, x, t);
    return;
  }
  const R = WRESP[T.cls], D = field(T, x, t);
  const sx = (u) => x + (u - TB.x) * m, sy = (v) => T.base + (v - TB.y) * m;
  for (const P of T.pieces) {
    const { c, pad } = P;
    if (P.kind === "wood") {
      const ch = c.height / T.rows, cw = c.width / T.cols, cl = P.cells;
      for (let q = 0;q < cl.length; q += 2) {
        const i = cl[q], j = cl[q + 1], csy = i * ch, csx = j * cw;
        const u = P.x + (csx + cw / 2 - pad) / T.s, v = P.y + (csy + ch / 2 - pad) / T.s;
        const [dx, dy] = D(u, v);
        const w = Math.min(cw + 1, c.width - csx), h = Math.min(ch + 1, c.height - csy);
        g.drawImage(c, csx, csy, w, h, sx(P.x) + (csx - pad) * sc + dx * m, sy(P.y) + (csy - pad) * sc + dy * m, w * sc, h * sc);
      }
      continue;
    }
    const G = R.slow ? windLag(sx(P.px), t, R.lagA, R.lagD) * 0.85 : wind(sx(P.px), t), ph = P.ph * 6.283 + T.ph;
    const [pdx, pdy] = D(P.px, P.py);
    const cyU = P.y + (c.height - 2 * pad) / T.s * 0.5;
    const up = cyU < P.py ? 1 : -1;
    const fq = (1.05 + 0.75 * P.ph) * R.fq;
    const set = up * 0.06 * G * R.limb;
    const sway = (0.022 + 0.045 * G) * (Math.sin(t * fq + ph) + 0.45 * Math.sin(t * fq * 2.2 + ph * 1.7));
    const flut = (0.008 + 0.024 * P.rim) * (0.4 + G) * noise1(t * (2.6 + 1.4 * P.ph) + ph * 13);
    const th = (set + sway + flut) * WMASK.leaf;
    g.save();
    g.translate(sx(P.px) + pdx * m, sy(P.py) + pdy * m);
    g.rotate(th);
    const ox = (P.x - P.px) * m - pad * sc, oy = (P.y - P.py) * m - pad * sc;
    const n = Math.max(1, Math.min(T.strips, Math.round(c.height * sc / 7)));
    if (n === 1)
      g.drawImage(c, ox, oy, c.width * sc, c.height * sc);
    else {
      const sh = c.height / n, cloth = R.cloth * (0.45 + 0.75 * G) * 1.3 * WMASK.cloth, curl = R.limb * 2.4 * Math.max(0, G - 0.15) * WMASK.cloth;
      for (let k = 0;k < n; k++) {
        const syc = k * sh, v = P.y + (syc + sh / 2 - pad) / T.s, d = Math.abs(v - P.py) / 60;
        const dxu = cloth * Math.sin(t * 2.3 * R.fq - v * 0.06 + ph) * Math.min(1, 0.3 + d) + curl * Math.pow(Math.min(1.6, d), 1.3);
        const dyu = cloth * 0.3 * Math.cos(t * 2 * R.fq - v * 0.05 + ph * 1.3) * Math.min(1, d);
        const h = Math.min(sh + 1, c.height - syc);
        g.drawImage(c, 0, syc, c.width, h, ox + dxu * m, oy + syc * sc + dyu * m, c.width * sc, h * sc);
      }
    }
    const ls = Math.max(0.9, 4 * m);
    for (let i = 0;i < P.flecks.length; i += 2) {
      const hv = Math.sin(P.flecks[i] * 12.9898 + P.flecks[i + 1] * 78.233) * 43758.5453, s = hv - Math.floor(hv);
      const fl = Math.sin(t * (3 + 3 * s) + s * 97);
      const al = Math.max(0, (fl - 0.8) / 0.2) * Math.max(0, G - 0.4) * 0.6;
      if (al < 0.04)
        continue;
      g.fillStyle = P.fc;
      g.globalAlpha = Math.min(0.8, al);
      g.beginPath();
      g.ellipse((P.flecks[i] - P.px) * m, (P.flecks[i + 1] - P.py) * m, ls, ls * 0.45 * Math.abs(fl), s * 6.28, 0, 6.283);
      g.fill();
      g.globalAlpha = 1;
    }
    g.restore();
  }
  if (T.extra)
    T.extra(g, x, t);
}

// ../.gemini/antigravity-ide/brain/0e8f8337-86ec-4ecb-b992-4a52b94201f8/scratch/codeframes-anime-scenes/engine/anime/hillside/grass.ts
var hx2 = (c) => {
  const n = parseInt(c.slice(1), 16);
  return [n >> 16 & 255, n >> 8 & 255, n & 255];
};
var lerpC2 = (a, b, k) => [a[0] + (b[0] - a[0]) * k, a[1] + (b[1] - a[1]) * k, a[2] + (b[2] - a[2]) * k];
var css2 = (c, a = 1) => `rgba(${c[0] | 0},${c[1] | 0},${c[2] | 0},${a})`;
function rng2(seed) {
  let a = seed >>> 0;
  return () => {
    a = a + 1831565813 >>> 0;
    let t = a;
    t = Math.imul(t ^ t >>> 15, t | 1);
    t ^= t + Math.imul(t ^ t >>> 7, t | 61);
    return ((t ^ t >>> 14) >>> 0) / 4294967296;
  };
}
var DARK = ["#2c6a2e", "#357634", "#2a5f33", "#3f7e35", "#4a7a36"];
var TIP = ["#b2da74", "#cde58a", "#dcdc7a", "#a3d06a", "#e8da8a", "#c9c27a"];
var PDARK = ["#1d4426", "#22502a", "#1a3d25", "#28572c"];
var PTIP = ["#4f8f3a", "#3f7d34", "#5c9a40", "#477f36", "#6aa848"];
function makeBlades(o) {
  const r = rng2(o.seed), B = [], hzc = hx2(o.hazeCol ?? "#cfe3e6");
  const dark = o.plain ? PDARK : DARK, tip = o.plain ? PTIP : TIP;
  const Hz = (c) => css2(lerpC2(hx2(c), hzc, o.hz));
  for (let i = 0;i < o.n; i++) {
    let d = Math.pow(r(), 0.8), x = r() * o.w;
    if (o.clumps) {
      const c = r() * o.clumps | 0, cr = rng2(o.seed * 977 + c), cx = cr() * o.w, cd = cr();
      const sp = (o.size0 + (o.size1 - o.size0) * cd) * (1.2 + cr() * 1.6);
      x = cx + (r() + r() + r() - 1.5) * sp * 1.3;
      d = Math.max(0, Math.min(1, cd + (r() - 0.5) * sp * 0.5 / Math.max(1, o.y1 - o.y0)));
    }
    const y = o.y0 + (o.y1 - o.y0) * d, sz = o.size0 + (o.size1 - o.size0) * d;
    const clump = 0.55 + 0.45 * Math.abs(Math.sin(x * 0.014 + o.seed));
    if (o.skip && o.skip(x, y, r()))
      continue;
    const q = r(), kind = o.plain ? q < 0.6 ? 0 : 1 : q < 0.74 ? 0 : q < 0.9 ? 1 : q < 0.965 ? 2 : 3;
    const h = sz * (kind === 1 ? 0.7 : kind >= 2 ? 1.5 : 1) * (0.55 + r() * 0.75) * clump * (o.plain ? 1 : 1.3);
    const tc = tip[r() * tip.length | 0];
    B.push({
      x,
      y,
      h,
      w: Math.max(0.7, sz * (kind === 1 ? 0.14 : 0.06) * (0.7 + r() * 0.6)),
      lean: (r() - 0.5) * 0.3,
      flex: 0.2 + r() * 0.25,
      kind,
      c0: Hz(dark[r() * dark.length | 0]),
      c1: Hz(tc),
      t1: lerpC2(hx2(tc), hzc, o.hz),
      ph: r() * 6.28,
      par: o.par(y),
      head: kind === 3 ? Hz(r() < 0.6 ? "#f4c84a" : "#f6f3ea") : kind === 2 ? Hz("#dcd5a2") : undefined
    });
  }
  return B.sort((a, b) => a.y - b.y);
}
function drawBlades(g, B, t, p, pan) {
  g.lineCap = "round";
  for (const b of B) {
    const x = b.x - pan * b.par * p;
    if (x < -60 || x > W + 60)
      continue;
    const wv = wind(x, t) + 0.55 * Math.max(-0.3, ripple(x, b.y, t, HOR)), gk = Math.max(0, wv - 0.3);
    const a = Math.max(-0.35, Math.min(1.3, b.lean + 0.18 + (wv * 0.8 + (0.18 + 0.25 * gk) * Math.sin(t * 5.6 + b.ph + b.x * 0.03)) * b.flex * 2.2));
    const tx = x + Math.sin(a) * b.h * 0.95, ty = b.y - Math.cos(a) * b.h * 0.95;
    const cx = x + Math.sin(a * 0.35) * b.h * 0.55, cy = b.y - Math.cos(a * 0.35) * b.h * 0.55;
    const c1 = gk > 0.05 ? css2(lerpC2(b.t1, [246, 234, 172], Math.min(0.5, gk * 0.45))) : b.c1;
    if (b.h < 9 && b.kind !== 3) {
      g.strokeStyle = c1;
      g.lineWidth = Math.max(0.8, b.w * (b.kind === 1 ? 2 : 1));
      g.beginPath();
      g.moveTo(x, b.y);
      g.quadraticCurveTo(cx, cy, tx, ty);
      g.stroke();
      continue;
    }
    const gr = g.createLinearGradient(x, b.y, tx, ty);
    gr.addColorStop(0, b.c0);
    gr.addColorStop(1, c1);
    if (b.kind === 1) {
      g.fillStyle = gr;
      g.beginPath();
      g.moveTo(x - b.w, b.y);
      g.quadraticCurveTo(cx - b.w * 0.8, cy, tx, ty);
      g.quadraticCurveTo(cx + b.w * 1.1, cy, x + b.w, b.y);
      g.closePath();
      g.fill();
      continue;
    }
    g.strokeStyle = gr;
    g.lineWidth = b.w;
    g.beginPath();
    g.moveTo(x, b.y);
    g.quadraticCurveTo(cx, cy, tx, ty);
    g.stroke();
    if (b.kind === 2) {
      g.fillStyle = b.head;
      g.beginPath();
      g.ellipse(tx, ty, b.w * 1.1, b.w * 3, Math.atan2(ty - cy, tx - cx) + Math.PI / 2, 0, Math.PI * 2);
      g.fill();
    }
    if (b.kind === 3) {
      const s = Math.max(1.4, b.w * 2.6);
      g.fillStyle = b.head;
      for (let k = 0;k < 5; k++) {
        const an = k * 1.2566 + b.ph;
        g.beginPath();
        g.ellipse(tx + Math.cos(an) * s * 0.8, ty + Math.sin(an) * s * 0.55, s * 0.62, s * 0.42, an, 0, Math.PI * 2);
        g.fill();
      }
      g.fillStyle = "#d9822b";
      g.beginPath();
      g.arc(tx, ty, s * 0.4, 0, Math.PI * 2);
      g.fill();
    }
  }
}

// ../.gemini/antigravity-ide/brain/0e8f8337-86ec-4ecb-b992-4a52b94201f8/scratch/codeframes-anime-scenes/engine/anime/hillside/clouds.ts
var mk2 = (w, h) => {
  const c = document.createElement("canvas");
  c.width = Math.max(1, Math.ceil(w));
  c.height = Math.max(1, Math.ceil(h));
  return c;
};
function cumulus(g, cx, base, sx, hz, seed, tall, sun) {
  const r = rng2(seed), P = [];
  const wide = tall < 0.9 ? 1.45 : 1;
  for (let i = 0;i < 22; i++) {
    const u = (r() * 2 - 1) * 0.58;
    P.push([cx + u * 210 * sx * wide, base - (16 + r() * 12) * sx, (24 + r() * 20) * sx * (1 - 0.3 * Math.abs(u))]);
  }
  for (let i = 0;i < 13; i++) {
    const u = (r() * 2 - 1) * 0.6;
    P.push([cx + u * 160 * sx * wide, base - (45 + r() * 45 * tall) * sx, (28 + r() * 30) * sx * (1 - 0.35 * Math.abs(u))]);
  }
  for (let i = 0;i < (tall < 0.9 ? 0 : 6); i++) {
    const u = (r() * 2 - 1) * 0.42;
    P.push([cx + u * 120 * sx - 18 * sx, base - (95 + r() * 60 * tall) * sx * tall, (26 + r() * 26) * sx]);
  }
  const big = P.slice(22);
  for (let i = 0;i < 70; i++) {
    const [x, y, rad] = big[r() * big.length | 0], a = -Math.PI * (0.05 + r() * 0.9);
    P.push([x + Math.cos(a) * rad * 0.92, y + Math.sin(a) * rad * 0.92, rad * (0.16 + r() * 0.22)]);
  }
  const bw = 560 * sx * wide, bh = 340 * sx * tall, q = mk2(bw, bh + 20), k = q.getContext("2d");
  const ox = cx - bw / 2, oy = base - bh;
  let lx = sun.x - cx, ly = -260;
  const ll = Math.hypot(lx, ly);
  lx /= ll;
  ly /= ll;
  const disc = (c, x, y, rad) => {
    c.moveTo(x - ox + rad, y - oy);
    c.arc(x - ox, y - oy, rad, 0, Math.PI * 2);
  };
  k.fillStyle = "#fff";
  k.beginPath();
  for (const [x, y, rad] of P)
    disc(k, x, y, rad);
  k.fill();
  k.clearRect(0, bh - 6 * sx, bw, 40 * sx + 6);
  k.globalCompositeOperation = "source-atop";
  const cxl = bw / 2, cyl = bh * 0.55, R = Math.max(bw, bh) * 0.5;
  const vg = k.createLinearGradient(cxl + lx * R * 0.7, cyl + ly * R * 0.7, cxl - lx * R * 0.5, cyl - ly * R * 0.4);
  vg.addColorStop(0, "#fff6e2");
  vg.addColorStop(0.45, "#f8f6f3");
  vg.addColorStop(0.8, "#d7d9e9");
  vg.addColorStop(1, "#adb4d2");
  k.fillStyle = vg;
  k.fillRect(0, 0, bw, bh + 20);
  const wt = k.createLinearGradient(0, 0, 0, bh * 0.55);
  wt.addColorStop(0, "rgba(255,230,186,0.42)");
  wt.addColorStop(1, "rgba(255,230,186,0)");
  k.fillStyle = wt;
  k.fillRect(0, 0, bw, bh + 20);
  const sh = mk2(bw, bh + 20), sk = sh.getContext("2d"), lit = mk2(bw, bh + 20), lk = lit.getContext("2d");
  for (const [x, y, rad] of [...big].sort((a, b) => b[1] - a[1])) {
    sk.globalCompositeOperation = "source-over";
    sk.fillStyle = "rgba(128,136,180,0.18)";
    sk.beginPath();
    disc(sk, x - lx * rad * 0.25, y - ly * rad * 0.25 + rad * 0.15, rad);
    sk.fill();
    sk.globalCompositeOperation = "destination-out";
    sk.beginPath();
    disc(sk, x, y, rad * 0.98);
    sk.fill();
    lk.globalCompositeOperation = "source-over";
    lk.fillStyle = "rgba(255,247,228,0.55)";
    lk.beginPath();
    disc(lk, x, y, rad);
    lk.fill();
    lk.globalCompositeOperation = "destination-out";
    lk.beginPath();
    disc(lk, x - lx * rad * 0.5, y - ly * rad * 0.5, rad * 1.05);
    lk.fill();
  }
  k.filter = `blur(${(3 * sx).toFixed(1)}px)`;
  k.drawImage(sh, 0, 0);
  k.filter = `blur(${(4 * sx).toFixed(1)}px)`;
  k.drawImage(lit, 0, 0);
  k.filter = "none";
  const bg = k.createLinearGradient(0, bh - 60 * sx, 0, bh);
  bg.addColorStop(0, "rgba(130,138,182,0)");
  bg.addColorStop(1, "rgba(118,126,172,0.55)");
  k.fillStyle = bg;
  k.fillRect(0, 0, bw, bh + 20);
  for (let i = 0;i < 420 * sx; i++) {
    const x = r() * bw, y = r() * bh, side = ((x - cxl) * lx + (y - cyl) * ly) / R;
    k.fillStyle = side > -0.1 ? `rgba(255,249,236,${0.08 + r() * 0.14})` : `rgba(128,138,182,${0.06 + r() * 0.12})`;
    k.beginPath();
    k.ellipse(x, y, (6 + r() * 14) * sx, (2 + r() * 4) * sx, (r() - 0.5) * 0.7, 0, Math.PI * 2);
    k.fill();
  }
  if (hz > 0) {
    k.fillStyle = `rgba(206,226,240,${hz})`;
    k.fillRect(0, 0, bw, bh + 20);
  }
  k.globalCompositeOperation = "source-over";
  const wc = mk2(bw, bh + 20), wk = wc.getContext("2d");
  wk.filter = `blur(${(2.6 * sx).toFixed(1)}px)`;
  for (let i = 0;i < (tall < 0.9 ? 4 : 9); i++) {
    const y = bh - (10 + r() * 44) * sx, xc = bw * (0.32 + r() * 0.4), len = (35 + r() * 70) * sx;
    wk.fillStyle = `rgba(${r() < 0.5 ? "246,244,240" : "214,218,236"},${0.1 + r() * 0.12})`;
    wk.beginPath();
    wk.ellipse(xc, y, len, (2 + r() * 3.5) * sx, (r() - 0.5) * 0.06, 0, Math.PI * 2);
    wk.fill();
  }
  k.drawImage(wc, 0, 0);
  const fc = mk2(bw, bh + 20), fk = fc.getContext("2d");
  fk.filter = `blur(${(3.2 * sx).toFixed(1)}px)`;
  for (let i = 0;i < (tall < 0.9 ? 8 : 16); i++) {
    const [x, y, rad] = big[r() * big.length | 0], len = rad * (1 + r() * 1.4);
    fk.fillStyle = `rgba(255,246,232,${0.1 + r() * 0.1})`;
    fk.beginPath();
    fk.ellipse(x - ox + len * 0.5, y - oy - rad * (0.55 + r() * 0.3), len, (2 + r() * 3) * sx, -0.08 + r() * 0.06, 0, Math.PI * 2);
    fk.fill();
  }
  k.globalCompositeOperation = "source-over";
  k.drawImage(fc, 0, 0);
  const soft = mk2(bw, bh + 20), so = soft.getContext("2d");
  so.filter = `blur(${(2.2 * sx).toFixed(1)}px)`;
  so.drawImage(q, 0, 0);
  k.globalCompositeOperation = "destination-in";
  k.drawImage(soft, 0, 0);
  g.save();
  g.globalAlpha = 0.22;
  g.drawImage(soft, ox, oy);
  g.restore();
  k.globalCompositeOperation = "destination-out";
  const fb = k.createLinearGradient(0, bh - 10 * sx, 0, bh + 2);
  fb.addColorStop(0, "rgba(0,0,0,0)");
  fb.addColorStop(1, "rgba(0,0,0,1)");
  k.fillStyle = fb;
  k.fillRect(0, bh - 10 * sx, bw, 40 * sx);
  g.save();
  g.filter = `blur(${(0.7 + 1.6 * hz).toFixed(1)}px)`;
  g.drawImage(q, ox, oy);
  g.restore();
}
function cloudDeck(w, h, list, sun, seed) {
  const c = mk2(w, h), g = c.getContext("2d");
  list.forEach(([x, b, s, hz, tall], i) => cumulus(g, x, b, s, hz, seed + i, tall, sun));
  return c;
}

// ../.gemini/antigravity-ide/brain/0e8f8337-86ec-4ecb-b992-4a52b94201f8/scratch/codeframes-anime-scenes/engine/anime/hillside/hero.ts
var TB2 = { x: 337, y: 1066 };
var BK2 = ["#b89e84", "#9c826a", "#6e5a4c", "#4a3636", "#2e2228"];
function attachHero(T) {
  T.extra = (g, x) => {
    const m = T.m, X = (u) => x + (u - TB2.x) * m, Y = (v) => T.base + (v - TB2.y) * m;
    const roots = [[-1, 150, 1074, 26], [-1, 104, 1082, 22], [1, 92, 1082, 22], [1, 128, 1074, 18]];
    for (const [sd, reach, vy, w] of roots) {
      const sx0 = TB2.x + sd * 40, ex = TB2.x + sd * reach, cx = TB2.x + sd * reach * 0.62, cy = 1068;
      const N = 14, up = [], dn = [];
      for (let k = 0;k <= N; k++) {
        const s = k / N, a = (1 - s) * (1 - s), b = 2 * (1 - s) * s, c = s * s;
        const px = a * sx0 + b * cx + c * ex, py = a * 1050 + b * cy + c * vy, ww = w * Math.pow(1 - s, 1.2) + 1.5;
        up.push([X(px), Y(py - ww * 0.55)]);
        dn.push([X(px), Y(py + ww * 0.45)]);
      }
      g.fillStyle = BK2[3];
      g.beginPath();
      up.forEach(([a, b], i) => i ? g.lineTo(a, b) : g.moveTo(a, b));
      [...dn].reverse().forEach(([a, b]) => g.lineTo(a, b));
      g.closePath();
      g.fill();
      g.strokeStyle = BK2[4];
      g.lineWidth = Math.max(1, 2.4 * m);
      g.beginPath();
      dn.forEach(([a, b], i) => i ? g.lineTo(a, b) : g.moveTo(a, b));
      g.stroke();
      g.strokeStyle = sd < 0 ? BK2[1] : BK2[2];
      g.lineWidth = Math.max(1, 4 * m);
      g.lineCap = "round";
      g.beginPath();
      up.forEach(([a, b], i) => i ? g.lineTo(a, b + 1.2 * m) : g.moveTo(a, b + 1.2 * m));
      g.stroke();
    }
  };
}

// ../.gemini/antigravity-ide/brain/0e8f8337-86ec-4ecb-b992-4a52b94201f8/scratch/codeframes-anime-scenes/engine/anime/hillside/paintHillside.ts
var mk3 = (w, h) => {
  const c = document.createElement("canvas");
  c.width = Math.max(1, Math.ceil(w));
  c.height = Math.max(1, Math.ceil(h));
  return c;
};
var clamp = (x, a = 0, b = 1) => Math.max(a, Math.min(b, x));
var sstep2 = (a, b, x) => {
  const u = clamp((x - a) / (b - a));
  return u * u * (3 - 2 * u);
};
var PAN = 560;
var SUN2 = { x: 330, y: 150 };
var SEC = 24;
function camera(t) {
  return { p: sstep2(12, 19, t), z: 1 + 0.032 * sstep2(0, 4.5, t) + 0.012 * t / SEC };
}
var brow = (x) => HOR + 12 - 26 * (x / W) + 7 * Math.sin(x * 0.0041 + 1.3) + 3 * Math.sin(x * 0.013);
var parY = (y) => y < 790 ? 0.15 + 0.45 * clamp((y - HOR) / (790 - HOR)) : 0.6 + 0.65 * clamp((y - 790) / (H - 790));
var PY0 = HOR + 8;
var pf = (y) => clamp((y - PY0) / (H + 40 - PY0));
var pathX = (y) => 905 - 640 * Math.pow(pf(y), 1.2) + 26 * Math.sin(pf(y) * 5.2);
var pathHW = (y) => 2.5 + 118 * Math.pow(pf(y), 1.55);
var onPath = (x, y, r) => y > PY0 && Math.abs(x - pathX(y)) < pathHW(y) * (0.78 + 0.42 * r);
function groundCanvas() {
  const w = W + PAN * 1.3 + 80, c = mk3(w, H), g = c.getContext("2d"), r = rng2(808);
  const edge = (x) => brow(x);
  const shape = () => {
    g.beginPath();
    g.moveTo(0, H);
    for (let x = 0;x <= w; x += 8)
      g.lineTo(x, edge(x));
    g.lineTo(w, H);
    g.closePath();
  };
  const gr = g.createLinearGradient(0, HOR - 30, 0, H);
  gr.addColorStop(0, "#a9cf6e");
  gr.addColorStop(0.18, "#8cc25a");
  gr.addColorStop(0.5, "#69a446");
  gr.addColorStop(1, "#3d7534");
  g.fillStyle = gr;
  shape();
  g.fill();
  g.save();
  shape();
  g.clip();
  const hz = g.createLinearGradient(0, HOR - 20, 0, HOR + 70);
  hz.addColorStop(0, "rgba(206,228,224,0.55)");
  hz.addColorStop(1, "rgba(206,228,224,0)");
  g.fillStyle = hz;
  g.fillRect(0, 0, w, H);
  g.filter = "blur(14px)";
  for (let i = 0;i < 70; i++) {
    const y = HOR + Math.pow(r(), 1.3) * (H - HOR), k = 0.3 + (y - HOR) / (H - HOR), x = r() * w, rx = (90 + r() * 260) * k, ry = rx * (0.1 + r() * 0.08);
    g.fillStyle = r() < 0.55 ? "rgba(30,70,60,0.22)" : "rgba(214,238,140,0.2)";
    g.beginPath();
    g.ellipse(x, y, rx, ry, 0, 0, Math.PI * 2);
    g.fill();
  }
  g.globalCompositeOperation = "screen";
  const pg = g.createRadialGradient(0, 0, 0, 0, 0, 420);
  pg.addColorStop(0, "rgba(255,232,150,0.5)");
  pg.addColorStop(1, "rgba(255,232,150,0)");
  g.save();
  g.translate(640, 830);
  g.scale(1.9, 0.36);
  g.fillStyle = pg;
  g.fillRect(-420, -420, 840, 840);
  g.restore();
  const kn = g.createRadialGradient(0, 0, 0, 0, 0, 300);
  kn.addColorStop(0, "rgba(236,248,170,0.34)");
  kn.addColorStop(1, "rgba(236,248,170,0)");
  g.save();
  g.translate(0.42 * W - 40, 738);
  g.scale(1.25, 0.16);
  g.fillStyle = kn;
  g.fillRect(-300, -300, 600, 600);
  g.restore();
  g.globalCompositeOperation = "source-over";
  g.filter = "none";
  const pathPoly = (k) => {
    g.beginPath();
    for (let y = PY0;y <= H + 40; y += 4)
      g.lineTo(pathX(y) - pathHW(y) * k, y);
    for (let y = H + 40;y >= PY0; y -= 4)
      g.lineTo(pathX(y) + pathHW(y) * k, y);
    g.closePath();
  };
  g.filter = "blur(1.2px)";
  g.fillStyle = "#b8a77a";
  pathPoly(1.08);
  g.fill();
  const pc = g.createLinearGradient(0, PY0, 0, H);
  pc.addColorStop(0, "#e2d6b0");
  pc.addColorStop(0.5, "#d4c294");
  pc.addColorStop(1, "#bfa877");
  g.fillStyle = pc;
  pathPoly(0.92);
  g.fill();
  g.filter = "blur(2.5px)";
  for (const off of [-0.42, 0.38]) {
    g.strokeStyle = "rgba(140,116,76,0.45)";
    g.beginPath();
    for (let y = PY0 + 20;y <= H + 40; y += 6) {
      const hw = pathHW(y);
      g.lineWidth = Math.max(0.6, hw * 0.12);
      g.lineTo(pathX(y) + hw * off, y);
    }
    g.stroke();
  }
  g.filter = "none";
  for (let i = 0;i < 700; i++) {
    const y = PY0 + Math.pow(r(), 0.7) * (H - PY0), hw = pathHW(y), x = pathX(y) + (r() * 2 - 1) * hw * 0.85, s = 0.5 + hw * 0.02 * r();
    g.fillStyle = r() < 0.5 ? "rgba(120,100,70,0.35)" : "rgba(248,240,214,0.5)";
    g.beginPath();
    g.ellipse(x, y, s * 1.6, s, 0, 0, Math.PI * 2);
    g.fill();
  }
  g.lineCap = "round";
  for (let i = 0;i < 9000; i++) {
    const y = HOR + Math.pow(r(), 1.2) * (H - HOR), k = 0.25 + (y - HOR) / (H - HOR), x = r() * w;
    if (onPath(x, y, r()))
      continue;
    g.strokeStyle = `rgba(${r() < 0.5 ? "178,220,120" : "42,96,52"},${0.25 + r() * 0.3})`;
    g.lineWidth = (0.8 + r() * 1.8) * k;
    const len = (4 + r() * 10) * k, a = -1.4 + (r() - 0.5) * 0.6;
    g.beginPath();
    g.moveTo(x, y);
    g.lineTo(x + Math.cos(a) * len, y + Math.sin(a) * len);
    g.stroke();
  }
  g.restore();
  return c;
}
function skyCanvas() {
  const c = mk3(W + 60, HOR + 40), g = c.getContext("2d");
  const gr = g.createLinearGradient(0, 0, 0, HOR);
  gr.addColorStop(0, "#1b5fbe");
  gr.addColorStop(0.35, "#4c98dc");
  gr.addColorStop(0.7, "#9fd3e6");
  gr.addColorStop(0.9, "#cdeae2");
  gr.addColorStop(1, "#e8f2dc");
  g.fillStyle = gr;
  g.fillRect(0, 0, c.width, c.height);
  g.globalCompositeOperation = "screen";
  for (const [rad, a] of [[520, 0.24], [220, 0.45], [80, 0.85]]) {
    const sg = g.createRadialGradient(SUN2.x, SUN2.y, 0, SUN2.x, SUN2.y, rad);
    sg.addColorStop(0, `rgba(255,244,210,${a})`);
    sg.addColorStop(1, "rgba(255,244,210,0)");
    g.fillStyle = sg;
    g.fillRect(0, 0, c.width, c.height);
  }
  g.globalCompositeOperation = "source-over";
  g.fillStyle = "#fffdf2";
  g.beginPath();
  g.arc(SUN2.x, SUN2.y, 30, 0, Math.PI * 2);
  g.fill();
  return c;
}
function hillsCanvas() {
  const c = mk3(W + 120, H), g = c.getContext("2d");
  const rows = [[HOR - 92, 30, "#a7c3d6", 0.0021], [HOR - 58, 24, "#93b5c4", 0.0033], [HOR - 26, 18, "#86aeae", 0.0047]];
  rows.forEach(([y0, a, col, f], i) => {
    g.fillStyle = col;
    g.beginPath();
    g.moveTo(0, H);
    for (let x = 0;x <= c.width; x += 6)
      g.lineTo(x, y0 - a * (0.6 * Math.sin(x * f + i * 2.1) + 0.4 * Math.sin(x * f * 2.7 + i)) - a * 0.4 * Math.sin(x * f * 0.4 + i * 5));
    g.lineTo(c.width, H);
    g.closePath();
    g.fill();
    const lg = g.createLinearGradient(0, y0 - a * 2, 0, y0 + 60);
    lg.addColorStop(0, "rgba(236,240,214,0.28)");
    lg.addColorStop(1, "rgba(236,240,214,0)");
    g.save();
    g.globalCompositeOperation = "source-atop";
    g.fillStyle = lg;
    g.fillRect(0, 0, c.width, H);
    g.restore();
  });
  return c;
}
var RIDGE = (x) => HOR - 4 - 10 * Math.sin(x * 0.0026 + 0.4) - 5 * Math.sin(x * 0.009);
function ridgeCanvas(front) {
  const c = mk3(W + PAN * 0.15 + 120, H), g = c.getContext("2d"), r = rng2(front ? 71 : 70);
  const top = (x) => RIDGE(x) + (front ? 14 : 0);
  g.fillStyle = front ? "#7d9f86" : "#86a88f";
  g.beginPath();
  g.moveTo(0, H);
  for (let x = 0;x <= c.width; x += 6)
    g.lineTo(x, top(x));
  g.lineTo(c.width, H);
  g.closePath();
  g.fill();
  for (let i = 0;i < (front ? 260 : 140); i++) {
    const x = r() * c.width, y = top(x) + 2 + r() * (front ? 10 : 6), s = 3 + r() * (front ? 9 : 6);
    g.fillStyle = r() < 0.6 ? "#6c8f7c" : "#94b394";
    g.beginPath();
    g.ellipse(x, y, s * 1.6, s, 0, 0, Math.PI * 2);
    g.fill();
  }
  return c;
}
function raysCanvas(seed) {
  const c = mk3(W + 100, H), g = c.getContext("2d"), r = rng2(seed);
  g.filter = "blur(14px)";
  for (let i = 0;i < 7; i++) {
    const a = 0.32 + r() * 0.95, wd = 0.02 + r() * 0.045, len = 1900, inten = 0.16 + r() * 0.14;
    const lg = g.createLinearGradient(SUN2.x, SUN2.y, SUN2.x + Math.cos(a) * 1200, SUN2.y + Math.sin(a) * 1200);
    lg.addColorStop(0, "rgba(255,240,190,0)");
    lg.addColorStop(0.15, `rgba(255,240,190,${inten})`);
    lg.addColorStop(0.7, `rgba(255,236,170,${inten * 0.45})`);
    lg.addColorStop(1, "rgba(255,236,170,0)");
    g.fillStyle = lg;
    g.beginPath();
    g.moveTo(SUN2.x, SUN2.y);
    g.lineTo(SUN2.x + Math.cos(a - wd) * len, SUN2.y + Math.sin(a - wd) * len);
    g.lineTo(SUN2.x + Math.cos(a + wd) * len, SUN2.y + Math.sin(a + wd) * len);
    g.closePath();
    g.fill();
  }
  return c;
}
function paintHillside() {
  const LOOK_NEAR = { filter: "brightness(0.84) saturate(1.08)", hz: 0, hzCol: "#cfe3e6", blur: 0 };
  const LOOK_MID = { filter: "brightness(0.97)", hz: 0.08, hzCol: "#d3e8e6", blur: 0 };
  const LOOK_FAR = { filter: "saturate(0.85) brightness(0.97)", hz: 0.5, hzCol: "#97bac8", blur: 0.45 };
  const r = rng2(4242), L4 = [], ids = ["pine", "fir", "teal", "faded"];
  const ridgeBack = mk3(W + PAN * 0.15 + 160, H), rb = ridgeBack.getContext("2d"), flats = new Map;
  for (let x = -60;x < ridgeBack.width + 40; x += 18 + r() * 26) {
    const id = ids[r() * 4 | 0], key = id + (1 + (r() * 3 | 0));
    if (!flats.has(key))
      flats.set(key, buildTree(+key.slice(-1), SPECIES[id]));
    const m = REF * (0.17 + r() * 0.09) * (id === "pine" || id === "fir" ? 0.85 : 1) / 818, base = RIDGE(x) + 2 + r() * 8;
    rb.drawImage(flats.get(key), x - 337 * m, base - 1066 * m, 720 * m, 1280 * m);
  }
  flats.clear();
  rb.globalCompositeOperation = "source-atop";
  rb.fillStyle = "rgba(162,192,210,0.7)";
  rb.fillRect(0, 0, ridgeBack.width, H);
  for (let x = -40;x < W + PAN * 0.15 + 40; x += 30 + r() * 34) {
    const id = ids[r() * 4 | 0], corridor = x > 0.4 * W && x < 0.56 * W;
    const sc = (corridor ? 0.25 : 0.27 + r() * 0.11) * (id === "pine" || id === "fir" ? 0.82 : 1);
    L4.push(plant(id, 1 + (r() * 3 | 0), x, RIDGE(x) + 8 + r() * 16, sc, 0.15, LOOK_FAR, 0.45));
  }
  L4.sort((a, b) => a.base - b.base);
  clearBases();
  const HB = 735, hero = plant("hero", 4, 0.42 * W, HB, 1.2, parY(HB), LOOK_MID);
  attachHero(hero);
  const trees23 = [
    plant("birch", 2, 0.075 * W, H * (1 - 0.3), 0.86, 0.6, LOOK_MID),
    plant("poplar", 1, 0.13 * W, H * (1 - 0.315), 0.93, 0.6, LOOK_MID),
    plant("linden", 3, 0.185 * W, H * (1 - 0.265), 0.85, 0.6, LOOK_MID),
    plant("linden", 1, 0.235 * W, H * (1 - 0.285), 0.8, 0.6, LOOK_MID),
    plant("gold", 3, 0.735 * W, H * (1 - 0.31), 0.9, 0.6, LOOK_MID),
    plant("oak", 2, 0.69 * W, H * (1 - 0.295), 0.95, 0.6, LOOK_MID, 1, { girth: 1.9 }),
    plant("rust", 1, 0.645 * W, H * (1 - 0.27), 0.92, 0.6, LOOK_MID),
    plant("spread", 3, 0.895 * W, H * (1 - 0.275), 0.98, 0.6, LOOK_MID, 1, { girth: 1.9 }),
    plant("autumn", 1, 0.81 * W, H * (1 - 0.245), 1, 0.6, LOOK_MID),
    plant("oak", 5, 1.02 * W, H * (1 - 0.285), 0.96, 0.6, LOOK_MID, 1, { girth: 1.9 }),
    plant("autumn", 3, 1.1 * W, H * (1 - 0.3), 0.9, 0.6, LOOK_MID),
    plant("linden", 2, 1.16 * W, H * (1 - 0.26), 0.94, 0.6, LOOK_MID, 1, { girth: 1.35 })
  ];
  const tuck = [];
  trees23.forEach((T, i) => {
    tuck.push(plant(i % 2 ? "shrubDry" : "shrub", 1 + i % 3, T.x + (i % 2 ? 38 : -44), T.base + 5, 0.36 + 0.1 * (i * 7 % 3) / 2, 0.6, LOOK_MID));
    if (i % 3 === 0)
      tuck.push(plant("shrubDry", 2, T.x + 70, T.base + 9, 0.3, 0.6, LOOK_MID));
  });
  tuck.push(plant("shrub", 1, hero.x - 150, HB + 8, 0.55, parY(HB + 8), LOOK_MID), plant("shrubDry", 3, hero.x - 58, HB + 12, 0.36, parY(HB + 12), LOOK_MID), plant("shrub", 3, hero.x + 190, HB + 10, 0.36, parY(HB + 10), LOOK_MID));
  const L23 = [
    hero,
    ...trees23,
    ...tuck,
    plant("shrubDry", 1, pathX(800) + pathHW(800) + 46, 800, 0.55, 0.6, LOOK_MID),
    plant("shrubDry", 2, pathX(905) - pathHW(905) - 70, 905, 0.72, 0.6, LOOK_MID),
    plant("shrubDry", 3, pathX(860) + pathHW(860) + 150, 868, 0.62, 0.6, LOOK_MID)
  ].sort((a, b) => a.base - b.base);
  clearBases();
  const L1 = [
    plant("oak", 6, 0.045 * W, H * (1 - 0.15), 1.23, 1.2, LOOK_NEAR),
    plant("shrub", 2, 0.135 * W, H * (1 - 0.13), 1, 1.2, LOOK_NEAR),
    plant("shrub", 3, 0.985 * W, H * (1 - 0.11), 0.95, 1.2, LOOK_NEAR),
    plant("shrubDry", 2, 1.15 * W, H * (1 - 0.1), 0.85, 1.2, LOOK_NEAR),
    plant("spread", 2, 1.33 * W, H * (1 - 0.125), 1.2, 1.2, LOOK_NEAR, 1, { girth: 1.4 })
  ].sort((a, b) => a.base - b.base);
  clearBases();
  const LOOK_MD = { filter: "saturate(0.9) brightness(0.98)", hz: 0.18, hzCol: "#cfe2e8", blur: 0.2 };
  const md = (id, seed, xf, base, sc, girth) => plant(id, seed, xf * W, base, sc * 0.72, parY(base), LOOK_MD, 0.8, girth ? { girth: girth + 0.3 } : undefined);
  const MDT = [
    md("faded", 1, 0.255, 714, 0.62, 1.3),
    md("oak", 3, 0.295, 724, 0.75, 1.5),
    md("linden", 4, 0.345, 716, 0.66, 1.35),
    md("gold", 1, 0.555, 722, 0.68, 1.4),
    md("oak", 4, 0.615, 728, 0.75, 1.5),
    md("faded", 3, 0.685, 715, 0.62, 1.3),
    md("pine", 2, 0.93, 703, 0.7),
    md("fir", 3, 0.99, 700, 0.66),
    md("pine", 1, 1.06, 705, 0.72),
    md("oak", 6, 0.96, 718, 0.75, 1.5),
    md("autumn", 2, 1.02, 724, 0.7, 1.35),
    md("linden", 3, 1.1, 716, 0.68, 1.35)
  ];
  const mdTuck = [];
  MDT.forEach((T, i) => {
    if (T.id === "pine" || T.id === "fir")
      return;
    mdTuck.push(md(i % 2 ? "shrubDry" : "shrub", 1 + i % 3, T.x / W + (i % 2 ? 0.016 : -0.018), T.base + 4, 0.3 + 0.05 * (i % 3)));
    if (i % 2 === 0)
      mdTuck.push(md("shrubDry", 2 + i % 2, T.x / W + 0.03, T.base + 6, 0.24));
  });
  for (let i = 0;i < 7; i++)
    mdTuck.push(md(i % 3 ? "shrub" : "shrubDry", 1 + i % 3, 0.92 + i * 0.035, 726 + i % 3 * 3, 0.3 + 0.06 * (i % 2)));
  const MD = [...MDT, ...mdTuck].sort((a, b) => a.base - b.base);
  clearBases();
  const lr = rng2(5150), leavesFor = (Ts) => {
    const out = [];
    for (const T of Ts) {
      if (T.flat)
        continue;
      const n = Math.round(6 + 16 * T.m);
      for (let i = 0;i < n; i++) {
        const tr = lr() < 0.85 ? 4.2 + lr() * 7.8 : 12 + lr() * 8;
        const a = lr() * 6.283, d = Math.sqrt(lr());
        out.push({
          T,
          u: T.ccx + Math.cos(a) * d * T.cr * 0.8,
          v: T.ccy + Math.sin(a) * d * T.ry * 0.6,
          tr,
          col: T.cols2[lr() * T.cols2.length | 0],
          s: (6 + lr() * 4) * T.m * 1.15,
          fr: 1.6 + lr() * 2.4,
          ph: lr() * 6.28,
          vx: (300 + lr() * 220) * (T.m / 0.6),
          vy: (18 + lr() * 34) * (T.m / 0.6)
        });
      }
    }
    return out;
  };
  const skip = (x, y, q) => onPath(x, y, q);
  const gw = W + PAN * 1.5 + 160, nk = gw / 2470;
  return {
    sky: skyCanvas(),
    clouds: cloudDeck(W + 1000, HOR + 40, [
      [900, HOR - 62, 1.35, 0.05, 0.85],
      [2060, HOR - 55, 1.6, 0.04, 1],
      [1400, HOR - 40, 2.45, 0.02, 1.35]
    ], SUN2, 900),
    hills: hillsCanvas(),
    ridge: [ridgeCanvas(false), ridgeCanvas(true)],
    ridgeBack,
    ground: groundCanvas(),
    L4: { trees: L4 },
    MD: { trees: MD },
    L23: { trees: L23 },
    L1: { trees: L1 },
    rays: [raysCanvas(55), raysCanvas(56)],
    tsh: poolShadowTex(),
    back: makeBlades({ seed: 21, w: gw, y0: HOR + 6, y1: 800, n: Math.round(1600 * nk), size0: 5, size1: 14, par: parY, hz: 0.2, skip }),
    tuftA: makeBlades({ seed: 26, w: gw, y0: HOR - 2, y1: 735, n: Math.round(2600 * nk), size0: 3, size1: 6, par: parY, hz: 0.24, skip, clumps: 300 }),
    tuftB: makeBlades({ seed: 27, w: gw, y0: 735, y1: 772, n: Math.round(2600 * nk), size0: 5, size1: 10, par: parY, hz: 0.16, skip, clumps: 240 }),
    tuftC: makeBlades({ seed: 28, w: gw, y0: 772, y1: 806, n: Math.round(2200 * nk), size0: 9, size1: 16, par: parY, hz: 0.1, skip, clumps: 170 }),
    mid: makeBlades({ seed: 22, w: gw, y0: 796, y1: 930, n: Math.round(3400 * nk), size0: 14, size1: 30, par: parY, hz: 0.05, skip }),
    frontA: makeBlades({ seed: 23, w: gw, y0: 926, y1: 952, n: Math.round(900 * nk), size0: 30, size1: 36, par: parY, hz: 0, skip }),
    frontB: makeBlades({ seed: 24, w: gw, y0: 952, y1: H + 4, n: Math.round(2600 * nk), size0: 36, size1: 74, par: parY, hz: 0, skip }),
    fg: makeBlades({ seed: 25, w: gw, y0: H - 10, y1: H + 30, n: Math.round(240 * nk), size0: 120, size1: 230, par: () => 1.4, hz: 0, plain: true, skip }),
    leaves: [leavesFor(L23), leavesFor(L1)]
  };
}
function drawLeaves(g, Ls, t, p, blurQ) {
  for (const L of Ls) {
    if (t < L.tr)
      continue;
    const T = L.T, x0 = T.x + (L.u - 337) * T.m, y0 = T.base + (L.v - 1066) * T.m;
    const at = (tt) => {
      const d = Math.max(0, tt - L.tr), carry = L.vx * (windInt(tt) - windInt(L.tr));
      return [x0 + carry + 14 * T.m * Math.sin(tt * L.fr * 0.7 + L.ph) - PAN * T.par * p, y0 + L.vy * d + 18 * T.m * Math.sin(tt * L.fr * 0.9 + L.ph) * Math.min(1, d)];
    };
    const [xa, ya] = at(t);
    if (xa < -60 || xa > W + 60 || ya > H + 40)
      continue;
    const draw = (tt, alpha) => {
      const [x, y] = at(tt), flip = Math.cos(tt * L.fr * 1.5 + L.ph), s = L.s;
      g.save();
      g.globalAlpha = alpha;
      g.translate(x, y);
      g.rotate(tt * L.fr * 0.8 + L.ph);
      g.scale(1, Math.max(0.12, Math.abs(flip)));
      g.fillStyle = L.col;
      if (flip < 0)
        g.filter = "brightness(0.78)";
      g.beginPath();
      g.moveTo(-s, 0);
      g.quadraticCurveTo(-s * 0.2, -s * 0.8, s, 0);
      g.quadraticCurveTo(-s * 0.2, s * 0.7, -s, 0);
      g.fill();
      g.restore();
    };
    for (let q = blurQ;q >= 1; q--) {
      const tb = t - q * 0.012;
      if (tb < L.tr)
        continue;
      const [xb, yb] = at(tb);
      if (Math.hypot(xa - xb, ya - yb) < 1.5)
        continue;
      draw(tb, 0.17 * (blurQ + 1 - q) / blurQ);
    }
    draw(t, 1);
  }
}
function motes(g, t, p, k) {
  if (k <= 0.01)
    return;
  const r = rng2(404);
  g.save();
  g.globalCompositeOperation = "screen";
  g.globalAlpha = k;
  for (let i = 0;i < 70; i++) {
    const a = 0.35 + r() * 0.9, d = 200 + r() * 900, ph = r() * 6.28, sz = 0.8 + Math.pow(r(), 2) * 2.6, dep = 0.3 + r() * 0.7;
    let x = SUN2.x + Math.cos(a) * d + 18 * Math.sin(t * 0.3 + ph) + t * 6 * dep - PAN * p * dep * 0.6;
    const y = SUN2.y + Math.sin(a) * d + 12 * Math.sin(t * 0.45 + ph * 1.3) - t * 2.5 * dep;
    x = (x % (W + 100) + W + 100) % (W + 100) - 50;
    const al = (0.25 + 0.75 * (0.5 + 0.5 * Math.sin(t * 1.4 + ph * 3))) * Math.max(0.2, 1 - d / 1200);
    g.fillStyle = `rgba(255,242,200,${al * 0.18})`;
    g.beginPath();
    g.arc(x, y, sz * 3, 0, 6.283);
    g.fill();
    g.fillStyle = `rgba(255,246,214,${al * 0.85})`;
    g.beginPath();
    g.arc(x, y, sz, 0, 6.283);
    g.fill();
  }
  g.restore();
}
var BUF = [];
var buf = (i) => {
  while (BUF.length <= i)
    BUF.push(mk3(W, H));
  const c = BUF[i], k = c.getContext("2d");
  k.setTransform(1, 0, 0, 1, 0, 0);
  k.globalCompositeOperation = "source-over";
  k.globalAlpha = 1;
  k.filter = "none";
  k.clearRect(0, 0, W, H);
  return c;
};
function layer(g, draw, treat) {
  const B = buf(0), b = B.getContext("2d");
  b.setTransform(g.getTransform());
  draw(b);
  b.setTransform(1, 0, 0, 1, 0, 0);
  const rim = treat(B);
  g.save();
  g.setTransform(1, 0, 0, 1, 0, 0);
  g.drawImage(B, 0, 0);
  if (rim) {
    g.globalCompositeOperation = "screen";
    g.drawImage(rim, 0, 0);
  }
  g.restore();
}
function lightWrap(B, col, amt, soft) {
  const E = buf(1), e = E.getContext("2d");
  e.drawImage(B, 0, 0);
  e.globalCompositeOperation = "source-in";
  e.fillStyle = col;
  e.fillRect(0, 0, W, H);
  e.globalCompositeOperation = "destination-out";
  e.filter = "blur(4px)";
  e.drawImage(B, 0, 0);
  e.filter = "none";
  const b = B.getContext("2d");
  b.save();
  b.globalCompositeOperation = "source-atop";
  b.globalAlpha = amt;
  b.drawImage(E, 0, 0);
  b.restore();
  if (soft > 0) {
    const T = buf(2), tk = T.getContext("2d");
    tk.filter = `blur(${soft}px)`;
    tk.drawImage(B, 0, 0);
    tk.filter = "none";
    b.clearRect(0, 0, W, H);
    b.drawImage(T, 0, 0);
  }
}
function coreShade(B, Ts, g, p, a) {
  const b = B.getContext("2d");
  b.save();
  b.setTransform(g.getTransform());
  b.globalCompositeOperation = "source-atop";
  for (const T of Ts) {
    if (T.flat)
      continue;
    const x = T.x - PAN * T.par * p + (T.ccx - 337) * T.m, y = T.base + (T.ccy + 40 - 1066) * T.m, R = T.cr * T.m * 0.95;
    const cg = b.createRadialGradient(x, y, 0, x, y, R);
    cg.addColorStop(0, `rgba(20,38,76,${a})`);
    cg.addColorStop(0.6, `rgba(26,50,82,${a * 0.6})`);
    cg.addColorStop(1, "rgba(26,50,82,0)");
    b.fillStyle = cg;
    b.fillRect(x - R, y - R, R * 2, R * 2);
  }
  b.restore();
}
function rimLight(B, d, a, sunX) {
  const Rc = buf(1), rk = Rc.getContext("2d");
  rk.drawImage(B, 0, 0);
  rk.globalCompositeOperation = "destination-out";
  rk.save();
  rk.beginPath();
  rk.rect(0, 0, sunX, H);
  rk.clip();
  rk.drawImage(B, -d, d * 0.7);
  rk.restore();
  rk.save();
  rk.beginPath();
  rk.rect(sunX, 0, W - sunX, H);
  rk.clip();
  rk.drawImage(B, d, d * 0.7);
  rk.restore();
  rk.globalCompositeOperation = "source-in";
  rk.fillStyle = "rgb(232,226,130)";
  rk.fillRect(0, 0, W, H);
  const T = buf(2), tk = T.getContext("2d");
  tk.filter = "blur(0.8px)";
  tk.drawImage(Rc, 0, 0);
  tk.filter = "none";
  tk.globalCompositeOperation = "destination-in";
  tk.drawImage(B, 0, 0);
  tk.globalCompositeOperation = "source-over";
  const O = buf(3), ok = O.getContext("2d");
  ok.globalAlpha = a;
  ok.drawImage(T, 0, 0);
  return O;
}
function softenBuf(B, px) {
  const T = buf(2), tk = T.getContext("2d");
  tk.filter = `blur(${px}px)`;
  tk.drawImage(B, 0, 0);
  tk.filter = "none";
  const b = B.getContext("2d");
  b.clearRect(0, 0, W, H);
  b.drawImage(T, 0, 0);
}
function poolShadowTex() {
  const c = mk3(720, 150), g = c.getContext("2d"), r = rng2(4041);
  for (let i = 0;i < 520; i++) {
    const a = r() * Math.PI * 2, d = Math.sqrt(r()), x = 360 + Math.cos(a) * d * 330, y = 75 + Math.sin(a) * d * 58 * (1 - 0.45 * Math.max(0, (x - 360) / 330));
    g.fillStyle = `rgba(0,0,0,${0.3 + r() * 0.35})`;
    g.beginPath();
    g.ellipse(x, y, 10 + r() * 22, 4 + r() * 8, (r() - 0.5) * 0.5, 0, Math.PI * 2);
    g.fill();
  }
  g.globalCompositeOperation = "destination-out";
  for (let i = 0;i < 110; i++) {
    const x = 60 + r() * 600, y = 25 + r() * 100;
    g.fillStyle = `rgba(0,0,0,${0.5 + r() * 0.5})`;
    g.beginPath();
    g.ellipse(x, y, 3 + r() * 9, 2 + r() * 4, 0, 0, Math.PI * 2);
    g.fill();
  }
  g.globalCompositeOperation = "source-in";
  g.fillStyle = "rgb(50,82,110)";
  g.fillRect(0, 0, c.width, c.height);
  const o = mk3(c.width, c.height), og = o.getContext("2d");
  og.filter = "blur(4px)";
  og.drawImage(c, 0, 0);
  return o;
}
function shadowPools(g, Ts, tex, t, p, alpha) {
  const B = buf(4), b = B.getContext("2d");
  b.setTransform(g.getTransform());
  for (const T of Ts) {
    const x = T.x - PAN * T.par * p;
    if (x < -900 || x > W + 900)
      continue;
    const R = T.cr * T.m * (T.flat ? 0.7 : T.cls === "hero" ? 1.25 : 1), G = wind(x, t);
    b.save();
    b.translate(x - R * 0.35 + R * 0.03 * noise1(t * 0.7 + T.ph) + G * R * 0.03, T.base + 2);
    b.rotate(0.2);
    b.globalAlpha = 0.9;
    b.drawImage(tex, 0, -R * 0.2, R * 2.7, R * 0.46);
    b.restore();
  }
  b.setTransform(1, 0, 0, 1, 0, 0);
  g.save();
  g.setTransform(1, 0, 0, 1, 0, 0);
  g.globalCompositeOperation = "multiply";
  g.globalAlpha = alpha;
  g.drawImage(B, 0, 0);
  g.restore();
}
function drawRipples(g, t) {
  const e = rippleEnv(t);
  if (e <= 0)
    return;
  g.save();
  g.globalCompositeOperation = "soft-light";
  for (let y = HOR;y < H; y += 8) {
    const k = (y - HOR) / (H - HOR), A = e * (0.16 + 0.2 * k);
    const gr = g.createLinearGradient(-200, 0, W + 200, 0);
    for (let i = 0;i <= 24; i++) {
      const x = -200 + i * (W + 400) / 24, v = ripple(x, y, t, HOR);
      gr.addColorStop(i / 24, v >= 0 ? `rgba(255,250,205,${Math.min(1, v) * A})` : `rgba(20,50,40,${Math.min(1, -v) * A * 1.3})`);
    }
    g.fillStyle = gr;
    g.fillRect(-200, y, W + 400, 9);
  }
  g.restore();
}
function bandAt(t) {
  const u = clamp((t - 12.9) / 4.6);
  if (u <= 0 || u >= 1)
    return null;
  const e = u * u * (3 - 2 * u) * 0.3 + u * 0.7;
  return { cx: -1150 + e * (W + 2300), a: Math.min(1, u * 7, (1 - u) * 7) };
}
function paintBand(k, b) {
  k.setTransform(1, 0, 0, 1, 0, 0);
  for (const [dx, wd, al, rot] of [[0, 820, 0.52, 0.42], [-180, 520, 0.22, 0.5], [230, 420, 0.18, 0.36]]) {
    k.save();
    k.translate(b.cx + dx, H * 0.6);
    k.rotate(rot);
    const gr = k.createLinearGradient(-wd / 2, 0, wd / 2, 0);
    gr.addColorStop(0, "rgba(84,100,148,0)");
    gr.addColorStop(0.3, `rgba(84,100,148,${al * b.a})`);
    gr.addColorStop(0.68, `rgba(84,100,148,${al * b.a})`);
    gr.addColorStop(1, "rgba(84,100,148,0)");
    k.fillStyle = gr;
    k.fillRect(-wd / 2, -1800, wd, 3600);
    k.restore();
  }
}
function featherCut(k, keepBelow) {
  k.save();
  k.globalCompositeOperation = "destination-out";
  const a = HOR - 120, b = HOR - 40, gr = k.createLinearGradient(0, a, 0, b);
  gr.addColorStop(0, `rgba(0,0,0,${keepBelow ? 1 : 0})`);
  gr.addColorStop(1, `rgba(0,0,0,${keepBelow ? 0 : 1})`);
  k.fillStyle = gr;
  k.fillRect(0, a, W, b - a);
  k.fillStyle = "#000";
  if (keepBelow)
    k.fillRect(0, 0, W, a);
  else
    k.fillRect(0, b, W, H - b);
  k.restore();
}
function bandOnLayer(B, t) {
  const cb = bandAt(t);
  if (!cb)
    return;
  const T = buf(2), tk = T.getContext("2d");
  paintBand(tk, cb);
  featherCut(tk, false);
  tk.globalCompositeOperation = "destination-in";
  tk.drawImage(B, 0, 0);
  const b = B.getContext("2d");
  b.save();
  b.globalCompositeOperation = "multiply";
  b.drawImage(T, 0, 0);
  b.restore();
}
var FG = null;
var BLM = null;
var HAL = null;
var GRAIN = null;
var HILL_DEFAULT = { only: -1, rays: true, band: true, motes: true, post: true, grain: true, tufts: true };
function compositeHill(out, S, t, O = HILL_DEFAULT) {
  const g = out.getContext("2d"), on = (i) => O.only < 0 || O.only === i, solo = O.only >= 0;
  const { p, z } = camera(t);
  g.setTransform(1, 0, 0, 1, 0, 0);
  g.clearRect(0, 0, W, H);
  g.save();
  g.translate(W * 0.5, H * 0.62);
  g.scale(z, z);
  g.translate(-W * 0.5, -H * 0.62);
  const sunX = (SUN2.x - PAN * 0.03 * p - W * 0.5) * z + W * 0.5;
  if (on(0)) {
    g.drawImage(S.sky, -PAN * 0.03 * p, 0);
    g.drawImage(S.clouds, -380 + t * 9 - PAN * 0.05 * p, 0);
    g.drawImage(S.hills, -PAN * 0.08 * p, 0);
  }
  if (on(1)) {
    g.drawImage(S.ridge[0], -PAN * 0.15 * p, 0);
    g.drawImage(S.ridgeBack, -PAN * 0.15 * p, 0);
    layer(g, (b) => {
      for (const T of S.L4.trees)
        drawTree(b, T, t, p, PAN);
    }, (B) => {
      lightWrap(B, "#bcd4e2", 0.5, 0.45);
      return null;
    });
    g.drawImage(S.ridge[1], -PAN * 0.15 * p, 0);
  }
  if (on(2)) {
    for (let y = HOR - 40;y < H; y += 12) {
      const h = Math.min(13, H - y);
      g.drawImage(S.ground, 0, y, S.ground.width, h, -PAN * parY(y + 6) * p, y, S.ground.width, h);
    }
    drawBlades(g, S.back, t, p, PAN);
    if (O.tufts !== false)
      drawBlades(g, S.tuftA, t, p, PAN);
    shadowPools(g, S.MD.trees, S.tsh, t, p, 0.4);
    layer(g, (b) => {
      for (const T of S.MD.trees)
        drawTree(b, T, t, p, PAN);
    }, (B) => {
      lightWrap(B, "#c8dde6", 0.42, 0.2);
      coreShade(B, S.MD.trees, g, p, 0.1);
      const rim = rimLight(B, 1.4, 0.4, sunX);
      if (O.band)
        bandOnLayer(B, t);
      return rim;
    });
  }
  if (on(3)) {
    shadowPools(g, [...S.L23.trees], S.tsh, t, p, 0.55);
    layer(g, (b) => {
      for (const T of S.L23.trees)
        drawTree(b, T, t, p, PAN);
    }, (B) => {
      lightWrap(B, "#d6ebee", 0.35, 0);
      coreShade(B, S.L23.trees, g, p, 0.16);
      const rim = rimLight(B, 2, 0.55, sunX);
      if (O.band)
        bandOnLayer(B, t);
      return rim;
    });
    if (O.tufts !== false) {
      drawBlades(g, S.tuftB, t, p, PAN);
      drawBlades(g, S.tuftC, t, p, PAN);
    }
    drawLeaves(g, S.leaves[0], t, p, 3);
    drawBlades(g, S.mid, t, p, PAN);
    drawRipples(g, t);
    if (O.rays && !solo) {
      g.save();
      g.globalCompositeOperation = "screen";
      const k = 0.5 + 0.5 * Math.sin(t * 0.7), shim = 0.84 + 0.16 * noise1(t * 1.1), rx = -PAN * 0.05 * p + 6 * Math.sin(t * 0.3);
      g.globalAlpha = (0.32 + 0.16 * k) * shim;
      g.drawImage(S.rays[0], rx, 0);
      g.globalAlpha = (0.32 + 0.16 * (1 - k)) * shim;
      g.drawImage(S.rays[1], rx, 0);
      g.restore();
    }
    drawBlades(g, S.frontA, t, p, PAN);
  }
  if (on(4)) {
    shadowPools(g, S.L1.trees, S.tsh, t, p, 0.6);
    layer(g, (b) => {
      for (const T of S.L1.trees)
        drawTree(b, T, t, p, PAN);
    }, (B) => {
      coreShade(B, S.L1.trees, g, p, 0.3);
      const rim = rimLight(B, 2.6, 0.6, sunX);
      softenBuf(B, 1.1);
      if (O.band)
        bandOnLayer(B, t);
      return rim;
    });
    drawBlades(g, S.frontB, t, p, PAN);
    drawLeaves(g, S.leaves[1], t, p, 4);
    if (O.fakeDim && !solo) {
      const fb = bandAt(t);
      if (fb) {
        g.save();
        g.setTransform(1, 0, 0, 1, 0, 0);
        g.globalCompositeOperation = "multiply";
        g.fillStyle = `rgba(110,124,160,${0.55 * fb.a})`;
        g.fillRect(0, 0, W, H);
        g.restore();
      }
    }
    const cb = O.band && !solo ? bandAt(t) : null;
    if (cb) {
      const T = buf(2), tk = T.getContext("2d");
      paintBand(tk, cb);
      featherCut(tk, true);
      g.save();
      g.setTransform(1, 0, 0, 1, 0, 0);
      g.globalCompositeOperation = "multiply";
      g.drawImage(T, 0, 0);
      g.restore();
    }
    if (!FG)
      FG = mk3(W, H);
    const fk = FG.getContext("2d");
    fk.setTransform(1, 0, 0, 1, 0, 0);
    fk.clearRect(0, 0, W, H);
    fk.setTransform(g.getTransform());
    drawBlades(fk, S.fg, t, p, PAN);
    g.save();
    g.setTransform(1, 0, 0, 1, 0, 0);
    g.filter = "blur(4px)";
    g.drawImage(FG, 0, 0);
    g.restore();
  }
  if (O.motes && !solo)
    motes(g, t, p, 0.85 * sstep2(18.5, 20.5, t) + 0.25);
  g.restore();
  if (solo || !O.post)
    return;
  g.save();
  g.globalCompositeOperation = "screen";
  const sg = g.createRadialGradient(sunX, SUN2.y, 0, sunX, SUN2.y, 420);
  sg.addColorStop(0, "rgba(255,244,205,0.3)");
  sg.addColorStop(1, "rgba(255,244,205,0)");
  g.fillStyle = sg;
  g.fillRect(0, 0, W, H);
  g.restore();
  if (!BLM)
    BLM = mk3(480, 270);
  const bk = BLM.getContext("2d");
  bk.clearRect(0, 0, 480, 270);
  bk.filter = "brightness(1.05) contrast(2.2) blur(6px)";
  bk.drawImage(out, 0, 0, 480, 270);
  bk.filter = "none";
  g.save();
  g.globalCompositeOperation = "screen";
  g.globalAlpha = 0.14;
  g.drawImage(BLM, 0, 0, W, H);
  g.restore();
  g.save();
  g.globalCompositeOperation = "screen";
  g.fillStyle = "rgba(20,38,80,0.1)";
  g.fillRect(0, 0, W, H);
  g.globalCompositeOperation = "soft-light";
  g.fillStyle = "rgba(255,212,140,0.22)";
  g.fillRect(0, 0, W, H);
  g.restore();
  const T = buf(2), tk = T.getContext("2d");
  tk.filter = "blur(3.2px)";
  tk.drawImage(out, 0, 0);
  tk.filter = "none";
  tk.globalCompositeOperation = "destination-in";
  const dg = tk.createLinearGradient(0, H * 0.85, 0, H * 0.97);
  dg.addColorStop(0, "rgba(0,0,0,0)");
  dg.addColorStop(1, "rgba(0,0,0,1)");
  tk.fillStyle = dg;
  tk.fillRect(0, 0, W, H);
  g.drawImage(T, 0, 0);
  if (!HAL)
    HAL = mk3(384, 216);
  const hk = HAL.getContext("2d");
  hk.globalCompositeOperation = "source-over";
  hk.clearRect(0, 0, 384, 216);
  hk.filter = "brightness(0.95) contrast(4.5) saturate(0.6) blur(6px)";
  hk.drawImage(out, 0, 0, 384, 216);
  hk.filter = "none";
  hk.globalCompositeOperation = "multiply";
  hk.fillStyle = "rgb(255,196,120)";
  hk.fillRect(0, 0, 384, 216);
  g.save();
  g.globalCompositeOperation = "screen";
  g.globalAlpha = 0.1;
  g.drawImage(HAL, 0, 0, W, H);
  g.restore();
  const lt = g.createLinearGradient(0, 0, W, H);
  lt.addColorStop(0, "rgba(255,226,160,0.10)");
  lt.addColorStop(1, "rgba(40,70,110,0.10)");
  g.fillStyle = lt;
  g.fillRect(0, 0, W, H);
  const v = g.createRadialGradient(W / 2, H * 0.5, H * 0.45, W / 2, H * 0.5, H * 1.08);
  v.addColorStop(0, "rgba(15,30,30,0)");
  v.addColorStop(1, "rgba(8,20,18,0.3)");
  g.fillStyle = v;
  g.fillRect(0, 0, W, H);
  if (!GRAIN) {
    GRAIN = mk3(W + 64, H + 64);
    const gk = GRAIN.getContext("2d"), id = gk.createImageData(GRAIN.width, GRAIN.height), q = rng2(2468);
    for (let i = 0;i < id.data.length; i += 4) {
      const val = 128 + (q() + q() + q() - 1.5) * 90;
      id.data[i] = id.data[i + 1] = id.data[i + 2] = val;
      id.data[i + 3] = 255;
    }
    gk.putImageData(id, 0, 0);
  }
  const fr = Math.floor(t * 12), ox = -(fr * 37 % 64), oy = -(fr * 23 % 64);
  if (O.grain) {
    g.save();
    g.globalCompositeOperation = "overlay";
    g.globalAlpha = 0.06;
    g.drawImage(GRAIN, ox, oy);
    g.restore();
  }
}

// ../.gemini/antigravity-ide/brain/0e8f8337-86ec-4ecb-b992-4a52b94201f8/scratch/codeframes-anime-scenes/engine/anime/forest/meadowSet.ts
var W3 = 1280;
var H3 = 720;
var PAN2 = 200;
function rng3(seed) {
  let a = seed >>> 0;
  return () => {
    a = a + 1831565813 >>> 0;
    let t = a;
    t = Math.imul(t ^ t >>> 15, t | 1);
    t ^= t + Math.imul(t ^ t >>> 7, t | 61);
    return ((t ^ t >>> 14) >>> 0) / 4294967296;
  };
}
var hx3 = (c) => {
  const n = parseInt(c.slice(1), 16);
  return [n >> 16 & 255, n >> 8 & 255, n & 255];
};
var lerpC3 = (a, b, k) => [a[0] + (b[0] - a[0]) * k, a[1] + (b[1] - a[1]) * k, a[2] + (b[2] - a[2]) * k];
var css3 = (c, a = 1) => `rgba(${c[0] | 0},${c[1] | 0},${c[2] | 0},${a})`;
var lerp = (a, b, k) => a + (b - a) * k;
var mk4 = (w, h) => {
  const c = document.createElement("canvas");
  c.width = Math.max(1, Math.ceil(w));
  c.height = Math.max(1, Math.ceil(h));
  return c;
};
var h012 = (x, y) => {
  const t = Math.sin(x * 12.9898 + y * 78.233) * 43758.5453;
  return t - Math.floor(t);
};
function noise12(x) {
  const i = Math.floor(x), f = x - i, u = f * f * (3 - 2 * f);
  const h = (n) => {
    const s = Math.sin(n * 127.1 + 311.7) * 43758.5453;
    return (s - Math.floor(s)) * 2 - 1;
  };
  return h(i) * (1 - u) + h(i + 1) * u;
}
var parY2 = (y) => y < 592 ? 0.36 + 0.22 * (y - 500) / 92 : 0.58 + 0.57 * (y - 592) / 153;
var groundX = (screenXatHalf, y) => screenXatHalf + PAN2 * parY2(y) * 0.5;
function hills() {
  const c = mk4(W3 + PAN2 * 0.06 + 60, H3), g = c.getContext("2d"), r = rng3(808);
  const ridge = (y0, amp, col, low, seed, stip) => {
    const top = (x) => y0 - amp * (0.55 + 0.3 * Math.sin(x * 0.0042 + seed) + 0.25 * Math.sin(x * 0.011 + seed * 2.3) + 0.08 * noise12(x * 0.03 + seed));
    const gr = g.createLinearGradient(0, y0 - amp, 0, 470);
    gr.addColorStop(0, col);
    gr.addColorStop(1, low);
    g.fillStyle = gr;
    g.beginPath();
    g.moveTo(0, 480);
    for (let x = 0;x <= c.width; x += 4)
      g.lineTo(x, top(x));
    g.lineTo(c.width, 480);
    g.closePath();
    g.fill();
    g.save();
    g.clip();
    for (let x = 0;x < c.width; x += 6) {
      const sl = top(x + 6) - top(x);
      if (sl > 0.4) {
        g.fillStyle = `rgba(236,240,226,${Math.min(0.22, sl * 0.08)})`;
        g.fillRect(x, top(x), 6, 40);
      }
    }
    for (let i = 0;i < stip; i++) {
      const x = r() * c.width, y = top(x) + 4 + r() * 60;
      g.fillStyle = `rgba(70,100,120,${0.08 + r() * 0.1})`;
      g.beginPath();
      g.ellipse(x, y, 3 + r() * 6, 2 + r() * 3, 0, 0, Math.PI * 2);
      g.fill();
    }
    g.restore();
  };
  ridge(352, 52, "#a9bfd6", "#c9d9e4", 1.3, 0);
  ridge(392, 40, "#8eadc4", "#b9cfdc", 4.1, 500);
  g.filter = "none";
  return c;
}
var PY02 = 508;
var PY1 = 722;
var pf2 = (y) => (y - PY02) / (PY1 - PY02);
var pathXs = (f) => 650 + 140 * f + 58 * Math.sin(f * 5.6 + 0.4) * (0.35 + 0.65 * f);
var pathX2 = (y) => groundX(pathXs(pf2(y)), y);
var pathHW2 = (y) => 2.5 + 135 * Math.pow(Math.max(0, pf2(y)), 1.7);
var STONES = (() => {
  const r = rng3(616), s = [];
  for (let i = 0;i < 170; i++)
    s.push([Math.pow(r(), 0.65), (r() * 2 - 1) * 0.92, 0.5 + r(), r()]);
  return s;
})();
function drawPath(g, p, ya, yb) {
  const y0 = Math.max(PY02, ya), y1 = Math.min(PY1, yb);
  for (let y = y0;y < y1; y += 2) {
    const f = pf2(y), hw = pathHW2(y), x = pathX2(y) - PAN2 * parY2(y) * p;
    const l = x - hw * (1 + 0.14 * noise12(y * 0.21)), rr = x + hw * (1 + 0.14 * noise12(y * 0.17 + 5));
    const n = noise12(y * 0.35 + 9) * 0.05;
    g.fillStyle = css3(lerpC3(lerpC3(hx3("#d7cba6"), hx3("#b39266"), f), [255, 240, 210], n > 0 ? n : 0));
    g.fillRect(l, y, rr - l, 2.3);
    if (f > 0.12) {
      const tw = hw * 0.17;
      g.fillStyle = `rgba(232,214,170,${0.55 * f})`;
      g.fillRect(x - hw * 0.5 - tw / 2, y, tw, 2.3);
      g.fillRect(x + hw * 0.42 - tw / 2, y, tw, 2.3);
      if (noise12(y * 0.08) > -0.3) {
        g.fillStyle = `rgba(104,146,66,${0.65 * Math.min(1, f * 2)})`;
        g.fillRect(x - hw * 0.06, y, hw * 0.1, 2.3);
      }
      g.fillStyle = `rgba(92,78,50,${0.22})`;
      g.fillRect(l, y, hw * 0.08, 2.3);
      g.fillRect(rr - hw * 0.08, y, hw * 0.08, 2.3);
    }
  }
  for (const [f, u, s, k] of STONES) {
    const y = PY02 + f * (PY1 - PY02);
    if (y < y0 || y >= y1)
      continue;
    const x = pathX2(y) - PAN2 * parY2(y) * p + u * pathHW2(y), sz = s * (0.6 + 5.5 * f);
    g.fillStyle = k < 0.5 ? "#9c8a6c" : "#a99a7e";
    g.beginPath();
    g.ellipse(x, y, sz, sz * 0.55, 0, 0, Math.PI * 2);
    g.fill();
    g.fillStyle = "rgba(245,232,200,0.55)";
    g.beginPath();
    g.ellipse(x - sz * 0.25, y - sz * 0.2, sz * 0.5, sz * 0.25, 0, 0, Math.PI * 2);
    g.fill();
  }
}
var onPath2 = (x, y, rnd, k = 1) => y >= PY02 && y < PY1 && Math.abs(x - pathX2(y)) < pathHW2(y) * (0.8 + 0.4 * rnd) * k;
var POSTS = Array.from({ length: 12 }, (_, i) => 0.97 * Math.pow(0.8, i)).filter((f) => f > 0.07);
function post(i, p, t, w) {
  const f = POSTS[i], y = PY02 + f * (PY1 - PY02) - 4;
  const xs = lerp(770, 1040, f), x = groundX(xs, y) - PAN2 * parY2(y) * p, G = w(x);
  const loose = h012(i, 7.7) < 0.4 ? 1 : 0.25;
  const rock = loose * (0.012 * (G - 0.22) + 0.01 * G * Math.sin(t * (2.6 + h012(i, 1.1)) + i * 1.7));
  return { f, x, y, h: 5 + 118 * f, w: 0.8 + 8.5 * f, lean: (h012(i, 3.3) - 0.5) * 0.14 + rock, G };
}
function drawFence(g, p, ya, yb, t = 0, w = () => 0.22) {
  for (let i = POSTS.length - 1;i >= 0; i--) {
    const P = post(i, p, t, w);
    if (P.y < ya || P.y >= yb)
      continue;
    const top = (q, k) => [q.x + Math.sin(q.lean) * q.h * k, q.y - q.h * k];
    if (i + 1 < POSTS.length) {
      const Q = post(i + 1, p, t, w);
      for (const k of [0.4, 0.8]) {
        if (i === 3 && k === 0.4)
          continue;
        const [ax, ay] = top(P, k), [bx0, by0] = top(Q, k), hang = i === 6 && k === 0.8;
        let bx = bx0, by = by0;
        if (hang) {
          const L = Math.hypot(lerp(ax, bx0, 0.55) - ax, P.h * 0.45), a0 = Math.atan2(P.h * 0.45, lerp(ax, bx0, 0.55) - ax);
          const sw = -0.16 * (P.G - 0.22) + 0.14 * P.G * Math.sin(t * 2.3 + 0.6) + 0.04 * Math.sin(t * 5.1);
          bx = ax + Math.cos(a0 + sw) * L;
          by = ay + Math.sin(a0 + sw) * L;
        }
        if (i === 5 && k === 0.4)
          by += Math.sin(t * 19) * 0.5 * Math.max(0, P.G - 0.5) * P.w * 0.3;
        const th = Math.max(0.6, (P.w + Q.w) * 0.22);
        g.strokeStyle = "#6e6254";
        g.lineWidth = th;
        g.lineCap = "round";
        g.beginPath();
        g.moveTo(ax, ay + th * 0.3);
        g.lineTo(bx, by + th * 0.3);
        g.stroke();
        g.strokeStyle = "#a99880";
        g.lineWidth = th * 0.55;
        g.beginPath();
        g.moveTo(ax, ay - th * 0.15);
        g.lineTo(bx, by - th * 0.15);
        g.stroke();
      }
    }
    g.save();
    g.translate(P.x, P.y);
    g.rotate(P.lean);
    g.fillStyle = "#5f554a";
    g.fillRect(-P.w / 2, -P.h, P.w, P.h);
    g.fillStyle = "#a3957f";
    g.fillRect(-P.w / 2, -P.h, P.w * 0.45, P.h);
    g.fillStyle = "#4c443b";
    g.fillRect(-P.w / 2, -P.h, P.w, Math.max(0.6, P.w * 0.25));
    if (P.w > 3) {
      g.strokeStyle = "rgba(50,44,38,0.6)";
      g.lineWidth = 0.7;
      g.beginPath();
      g.moveTo(-P.w * 0.1, -P.h * 0.95);
      g.lineTo(P.w * 0.05, -P.h * 0.6);
      g.stroke();
    }
    if (i === 2)
      rag(g, P, t);
    g.restore();
  }
}
function rag(g, P, t) {
  const y0 = -P.h * 0.86, len = P.h * 0.5, n = 14, wd = P.w * 0.55;
  const lift = Math.min(1, Math.max(0, (P.G - 0.3) / 0.9));
  const base = lerp(1.35, 0.12, lift) + 0.12 * Math.sin(t * 1.7);
  const top = [], bot = [];
  let x = P.w * 0.5, y = y0, a = base;
  for (let k = 0;k <= n; k++) {
    const u = k / n, wave = (0.25 + 0.55 * P.G) * Math.sin(t * (7 + 5 * P.G) - u * 7) * u;
    const ww = wd * (1 - 0.55 * u) * (0.75 + 0.25 * Math.cos(t * 9 - u * 6));
    const nx = -Math.sin(a + wave), ny = Math.cos(a + wave);
    top.push([x - nx * ww / 2, y - ny * ww / 2]);
    bot.push([x + nx * ww / 2, y + ny * ww / 2]);
    x += Math.cos(a + wave) * len / n;
    y += Math.sin(a + wave) * len / n;
  }
  g.fillStyle = "#a24a3e";
  g.beginPath();
  g.moveTo(...top[0]);
  for (const q of top)
    g.lineTo(...q);
  for (const q of [...bot].reverse())
    g.lineTo(...q);
  g.closePath();
  g.fill();
  g.fillStyle = "rgba(236,150,120,0.55)";
  g.beginPath();
  g.moveTo(...top[0]);
  for (const q of top)
    g.lineTo(...q);
  for (let k = n;k >= 0; k--)
    g.lineTo(lerp(top[k][0], bot[k][0], 0.45), lerp(top[k][1], bot[k][1], 0.45));
  g.closePath();
  g.fill();
  g.fillStyle = "#6e2f28";
  g.fillRect(-P.w / 2 - 0.3, y0 - wd * 0.35, P.w + 0.6, wd * 0.7);
}
function drawPoles(g, p, t, w) {
  const N = 7, pts = [];
  for (let j = 0;j < N; j++) {
    const d = j / (N - 1), par = lerp(0.3, 0.13, d), y = lerp(512, 452, Math.pow(d, 0.8));
    const xs = lerp(372, 612, Math.pow(d, 0.85)), x = xs + PAN2 * par * 0.5 - PAN2 * par * p, G = w(x);
    pts.push({ x, y, h: lerp(168, 34, Math.pow(d, 0.65)), w: lerp(4.2, 1.1, d), G, a: 0.006 * (G - 0.22) + 0.004 * G * Math.sin(t * 1.9 + j * 0.8) });
  }
  const arm = (q, k) => [q.x + Math.sin(q.a) * q.h * 0.9 + k * q.h * 0.17, q.y - q.h * 0.9];
  g.strokeStyle = "rgba(52,56,66,0.85)";
  for (let j = 0;j < N - 1; j++) {
    const A = pts[j], B = pts[j + 1], G = (A.G + B.G) / 2;
    for (const k of [-1, 0.15, 1]) {
      const [ax, ay] = arm(A, k), [bx, by] = arm(B, k), span = Math.hypot(bx - ax, by - ay), sag = 3 + span * 0.07;
      const ph = j * 1.3 + k * 2.1;
      const s1 = sag * (2 + 0.5 * G * Math.sin(t * 1.5 + ph)), s2 = sag * (2 + 0.5 * G * Math.sin(t * 1.5 + ph - 1.2));
      const d1 = span * 0.05 * G * Math.sin(t * 1.1 + ph), d2 = span * 0.05 * G * Math.sin(t * 1.1 + ph - 0.9);
      g.lineWidth = Math.max(0.5, A.w * 0.22);
      g.beginPath();
      g.moveTo(ax, ay);
      g.bezierCurveTo(lerp(ax, bx, 0.33) + d1, lerp(ay, by, 0.33) + s1, lerp(ax, bx, 0.67) + d2, lerp(ay, by, 0.67) + s2, bx, by);
      g.stroke();
    }
  }
  for (const k of [-1, 0.15, 1]) {
    const [ax, ay] = arm(pts[0], k), G = pts[0].G, ph = k * 2.3;
    g.lineWidth = 1.3;
    g.beginPath();
    g.moveTo(ax, ay);
    g.bezierCurveTo(ax - 170 + 14 * G * Math.sin(t * 1.2 + ph), ay + 62 + 22 * G * Math.sin(t * 1.4 + ph), ax - 340 + 10 * G * Math.sin(t * 1.2 + ph - 1), ay + 66 + 26 * G * Math.sin(t * 1.4 + ph - 1.1), ax - 520, ay + 20);
    g.stroke();
  }
  for (const q of pts) {
    g.save();
    g.translate(q.x, q.y);
    g.rotate(q.a);
    g.fillStyle = "#4b4a50";
    g.fillRect(-q.w / 2, -q.h, q.w, q.h);
    g.fillStyle = "rgba(200,196,186,0.55)";
    g.fillRect(-q.w / 2, -q.h, q.w * 0.4, q.h);
    const aw = q.h * 0.2, ah = Math.max(1, q.w * 0.55);
    g.fillStyle = "#45444a";
    g.fillRect(-aw, -q.h * 0.9 - ah / 2, aw * 2, ah);
    g.fillStyle = "#d9dcd6";
    for (const k of [-1, 0.15, 1])
      g.fillRect(k * q.h * 0.17 - ah * 0.4, -q.h * 0.9 - ah * 1.4, ah * 0.8, ah);
    g.restore();
  }
}
function treeShadowTex() {
  const c = mk4(420, 110), g = c.getContext("2d"), r = rng3(4040);
  for (let i = 0;i < 340; i++) {
    const a = r() * Math.PI * 2, d = Math.sqrt(r()), x = 210 + Math.cos(a) * d * 190, y = 55 + Math.sin(a) * d * 44;
    g.fillStyle = `rgba(0,0,0,${0.35 + r() * 0.35})`;
    g.beginPath();
    g.ellipse(x, y, 8 + r() * 18, 4 + r() * 7, 0, 0, Math.PI * 2);
    g.fill();
  }
  g.globalCompositeOperation = "destination-out";
  for (let i = 0;i < 70; i++) {
    const x = 40 + r() * 340, y = 22 + r() * 66;
    g.fillStyle = `rgba(0,0,0,${0.6 + r() * 0.4})`;
    g.beginPath();
    g.ellipse(x, y, 3 + r() * 7, 2 + r() * 3, 0, 0, Math.PI * 2);
    g.fill();
  }
  g.globalCompositeOperation = "source-in";
  g.fillStyle = "rgb(62,96,112)";
  g.fillRect(0, 0, c.width, c.height);
  const o = mk4(c.width, c.height), og = o.getContext("2d");
  og.filter = "blur(3px)";
  og.drawImage(c, 0, 0);
  return o;
}
function cloudShadowTex() {
  const c = mk4(2600, 420), g = c.getContext("2d"), r = rng3(9191);
  g.filter = "blur(22px)";
  for (let k = 0;k < 6; k++) {
    const cx = 200 + k * 430 + r() * 100, cy = 80 + r() * 260;
    for (let i = 0;i < 7; i++) {
      g.fillStyle = "rgba(104,128,162,0.5)";
      g.beginPath();
      g.ellipse(cx + (r() - 0.5) * 220, cy + (r() - 0.5) * 70, 50 + r() * 110, 22 + r() * 40, 0, 0, Math.PI * 2);
      g.fill();
    }
  }
  return c;
}
function drawCloudShadows(g, tex, p, t) {
  g.save();
  g.globalCompositeOperation = "multiply";
  const yTop = 446;
  for (let y = yTop;y < H3; y += 3) {
    const f = (y - yTop) / (H3 - yTop), f2 = (y + 3 - yTop) / (H3 - yTop);
    const sc = 0.22 + 1.8 * Math.pow(f, 1.25);
    const v = 420 * Math.pow(f, 0.6), v2 = 420 * Math.pow(f2, 0.6);
    const srcW = W3 / sc, u = 1300 - t * 16 + PAN2 * parY2(Math.max(500, y)) * p / sc - srcW / 2;
    g.drawImage(tex, u, v, srcW, Math.max(0.5, v2 - v), 0, y, W3, 3.2);
  }
  g.restore();
}

// ../.gemini/antigravity-ide/brain/0e8f8337-86ec-4ecb-b992-4a52b94201f8/scratch/codeframes-anime-scenes/engine/anime/forest/paintForest.ts
var W4 = 1280;
var H4 = 720;
var PAN3 = 200;
function rng4(seed) {
  let a = seed >>> 0;
  return () => {
    a = a + 1831565813 >>> 0;
    let t = a;
    t = Math.imul(t ^ t >>> 15, t | 1);
    t ^= t + Math.imul(t ^ t >>> 7, t | 61);
    return ((t ^ t >>> 14) >>> 0) / 4294967296;
  };
}
var hx4 = (c) => {
  const n = parseInt(c.slice(1), 16);
  return [n >> 16 & 255, n >> 8 & 255, n & 255];
};
var lerpC4 = (a, b, k) => [a[0] + (b[0] - a[0]) * k, a[1] + (b[1] - a[1]) * k, a[2] + (b[2] - a[2]) * k];
var css4 = (c, a = 1) => `rgba(${c[0] | 0},${c[1] | 0},${c[2] | 0},${a})`;
var mk5 = (w, h) => {
  const c = document.createElement("canvas");
  c.width = Math.max(1, Math.ceil(w));
  c.height = Math.max(1, Math.ceil(h));
  return c;
};
var lerp2 = (a, b, k) => a + (b - a) * k;
var SUN3 = { x: 470, y: 78 };
var HAZE = "#d3e8e2";
var PALS = {
  meadow: {
    deep: false,
    haze: HAZE,
    g: ["#86c25a", "#62a345", "#3b7a36"],
    blobD: "rgba(36,80,58,0.3)",
    blobL: "rgba(200,235,130,0.25)",
    sp: ["#b2df84", "#3a7234"],
    bush: ["#2c5446", "#26493f", "#74a64f"],
    dark: ["#2c6a2e", "#357634", "#2a5f33", "#3f7e35"],
    tip: ["#b2da74", "#cde58a", "#dcdc7a", "#a3d06a", "#e8da8a"],
    tree: ["none", "brightness(0.9)", "brightness(0.78) saturate(1.1)"],
    hz: [0.26, 0.05]
  },
  deep: {
    deep: true,
    haze: "#b9cf8f",
    g: ["#46742f", "#284f25", "#132a19"],
    blobD: "rgba(8,26,18,0.42)",
    blobL: "rgba(200,225,110,0.18)",
    sp: ["#86b35a", "#1d3a21"],
    bush: ["#1b3a2c", "#173126", "#557f3a"],
    dark: ["#163a1f", "#1d4826", "#15331d", "#24522a"],
    tip: ["#3c742c", "#538c36", "#336628", "#4a8232", "#6f9f44"],
    tree: ["brightness(0.82) saturate(0.95)", "brightness(0.58) saturate(1.05)", "brightness(0.4) saturate(1.15)"],
    hz: [0.34, 0.08]
  }
};
var PAL = PALS.meadow;
var GUSTS2 = (() => {
  const r = rng4(4711), out = [];
  for (let t = -4;t < 24; ) {
    t += 1.3 + r() * 2.7;
    out.push([t, 0.5 + r() * 0.8, 0.25 + r() * 0.35, 0.8 + r() * 1.3]);
  }
  return out;
})();
function noise13(x) {
  const i = Math.floor(x), f = x - i, u = f * f * (3 - 2 * f);
  const h = (n) => {
    const s = Math.sin(n * 127.1 + 311.7) * 43758.5453;
    return (s - Math.floor(s)) * 2 - 1;
  };
  return h(i) * (1 - u) + h(i + 1) * u;
}
function gustAt(x, t, lag) {
  let g = 0;
  const tt = t - x / 420;
  for (const [t0, a, att, dec] of GUSTS2) {
    const u = tt - t0;
    if (u < 0 || u > (dec + lag) * 6 + att)
      continue;
    const at = att + lag * 0.8, dc = dec + lag;
    g += a * (u < at ? u / at * (u / at) * (3 - 2 * u / at) : Math.exp(-(u - at) / dc));
  }
  return g;
}
function wind2(x, t) {
  return (0.22 + 0.05 * Math.sin(t * 0.9 - x * 0.003) + gustAt(x, t, 0)) * (1 + 0.14 * noise13(t * 2.6 + x * 0.008));
}
var windSlow = (x, t) => 0.22 + gustAt(x, t, 0.5);
var WINT2 = null;
function windInt2(t) {
  if (!WINT2) {
    WINT2 = new Float32Array(60 * 40);
    let acc = 0;
    for (let i = 0;i < WINT2.length; i++) {
      WINT2[i] = acc;
      acc += (0.35 + wind2(640, i / 60)) / 60;
    }
  }
  const f = Math.max(0, Math.min(WINT2.length - 2, t * 60)), i = Math.floor(f);
  return WINT2[i] + (WINT2[i + 1] - WINT2[i]) * (f - i);
}
var TB3 = { x: 337, y: 1066 };
var TOPY = 200;
var TINTS = [
  "none",
  "hue-rotate(-14deg) saturate(1.18) brightness(1.08)",
  "hue-rotate(14deg) saturate(0.92) brightness(0.95)",
  "brightness(0.8) saturate(1.06)",
  "hue-rotate(-26deg) saturate(0.82) brightness(1.12)"
];
var MIX = { oak: 3, linden: 2, poplar: 2, spread: 1.5, birch: 1.2, pine: 1.6, fir: 1.6, autumn: 1, faded: 1.2, gold: 1, lean: 0.8, teal: 1.5, rust: 0.5 };
function pickFrom(r, mix, seeds = 3) {
  const tot = Object.values(mix).reduce((a, b) => a + b, 0);
  let u = r() * tot;
  for (const [k, w] of Object.entries(mix)) {
    u -= w;
    if (u <= 0)
      return [k, 1 + Math.floor(r() * seeds)];
  }
  return ["oak", 1];
}
var tintFor = (sp, tn) => ["autumn", "faded", "rust", "shrubDry"].includes(sp) && (tn === 1 || tn === 2 || tn === 4) ? 0 : tn;
function nonEmptyTiles(c, ts) {
  const d = c.getContext("2d").getImageData(0, 0, c.width, c.height).data, out = [];
  for (let sy = 0;sy < c.height; sy += ts)
    for (let sx = 0;sx < c.width; sx += ts) {
      let hit = false;
      for (let y = sy;y < Math.min(sy + ts, c.height) && !hit; y += 2)
        for (let x = sx;x < Math.min(sx + ts, c.width); x += 2)
          if (d[(y * c.width + x) * 4 + 3] > 8) {
            hit = true;
            break;
          }
      if (hit)
        out.push(sx, sy);
    }
  return Int32Array.from(out);
}
function leafField(u, v, X, t, ph) {
  const w = wind2(X, t), g = 0.55 + 0.9 * Math.max(0, w);
  const dx = 0.3 + 0.55 * w + g * (0.5 * Math.sin(t * 2.3 - u * 0.016 + v * 0.01 + ph) + 0.33 * Math.sin(t * 4.9 + u * 0.043 - v * 0.035 + ph * 2) + 0.24 * Math.sin(t * 9.1 + u * 0.06 + v * 0.047 + ph * 3));
  const dy = g * (0.3 * Math.sin(t * 2.9 + u * 0.021 + v * 0.017 + ph) + 0.22 * Math.sin(t * 7.3 - u * 0.07 + v * 0.06 + ph * 1.7));
  return [dx, dy];
}
function drawWarped(g, P, ox, oy, sc, unit, A, t, ph, bendAt) {
  const { ts, tiles: tl } = P, cw = P.c.width, ch = P.c.height, pad = Math.ceil((1 + 0.45 * A) / sc);
  for (let i = 0;i < tl.length; i += 2) {
    const sx = tl[i], sy = tl[i + 1], X = ox + (sx + ts / 2) * sc;
    if (X < -80 || X > W4 + 80)
      continue;
    const [dx, dy] = leafField((sx + ts / 2) / unit, (sy + ts / 2) / unit, X, t, ph);
    const x0 = Math.max(0, sx - pad), y0 = Math.max(0, sy - pad), w = Math.min(cw, sx + ts + pad) - x0, h = Math.min(ch, sy + ts + pad) - y0;
    g.drawImage(P.c, x0, y0, w, h, ox + x0 * sc + bendAt(sy + ts / 2) + dx * A, oy + y0 * sc + dy * A, w * sc, h * sc);
  }
}
function variantPiece(src, s, filter, hz, blur) {
  const pad = Math.ceil(blur * 2) + 1, c = mk5(src.width * s / 2 + pad * 2, src.height * s / 2 + pad * 2), g = c.getContext("2d");
  g.imageSmoothingQuality = "high";
  const f = [filter, blur > 0 ? `blur(${blur}px)` : ""].filter((x) => x && x !== "none").join(" ");
  g.filter = f || "none";
  g.drawImage(src, pad, pad, src.width * s / 2, src.height * s / 2);
  g.filter = "none";
  if (hz > 0) {
    g.globalCompositeOperation = "source-atop";
    g.fillStyle = css4(hx4(PAL.haze), hz);
    g.fillRect(0, 0, c.width, c.height);
  }
  c.pad = pad;
  return c;
}
function variantCanvas(base, s, filter, hz, blur) {
  const c = mk5(720 * s, 1280 * s), g = c.getContext("2d");
  g.imageSmoothingQuality = "high";
  const f = [filter, blur > 0 ? `blur(${blur}px)` : ""].filter((x) => x && x !== "none").join(" ");
  g.filter = f || "none";
  g.drawImage(base, 0, 0, c.width, c.height);
  g.filter = "none";
  if (hz > 0) {
    g.globalCompositeOperation = "source-atop";
    g.fillStyle = css4(hx4(PAL.haze), hz);
    g.fillRect(0, 0, c.width, c.height);
  }
  return c;
}
function drawBent(g, c, x, base, sc, bend, strips) {
  const ch = c.height, by = TB3.y / 1280 * ch, top = TOPY / 1280 * ch, bx = TB3.x / 720 * c.width;
  const sh = ch / strips;
  for (let i = 0;i < strips; i++) {
    const sy = i * sh, f = Math.max(0, (by - (sy + sh / 2)) / (by - top)), dx = bend * Math.pow(f, 1.7);
    const hh = Math.min(sh + 1, ch - sy);
    g.drawImage(c, 0, sy, c.width, hh, x - bx * sc + dx, base - by * sc + sy * sc, c.width * sc, hh * sc);
  }
}
function drawBentPiece(g, P, x, base, s, sc, bend, strips) {
  const c = P.c, pad = c.pad ?? 0, sh = c.height / strips;
  for (let i = 0;i < strips; i++) {
    const sy = i * sh, v = P.y + (sy + sh / 2 - pad) / s, f = Math.max(0, (TB3.y - v) / (TB3.y - TOPY)), dx = bend * Math.pow(f, 2);
    const hh = Math.min(sh + 1, c.height - sy);
    g.drawImage(c, 0, sy, c.width, hh, x + (P.x - TB3.x) * s * sc - pad * sc + dx, base + (P.y - TB3.y) * s * sc + (sy - pad) * sc, c.width * sc, hh * sc);
  }
}
function ground(g, w, top, k, seed, pool = 0) {
  const r = rng4(seed);
  const edge = (x) => top + Math.sin(x * 0.011 / k + seed) * 5 * k + Math.sin(x * 0.037 / k + seed * 2) * 2.5 * k;
  const path = () => {
    g.beginPath();
    g.moveTo(0, H4);
    for (let x = 0;x <= w; x += 6)
      g.lineTo(x, edge(x));
    g.lineTo(w, H4);
    g.closePath();
  };
  const gr = g.createLinearGradient(0, top, 0, H4);
  gr.addColorStop(0, PAL.g[0]);
  gr.addColorStop(0.35, PAL.g[1]);
  gr.addColorStop(1, PAL.g[2]);
  g.fillStyle = gr;
  path();
  g.fill();
  g.save();
  path();
  g.clip();
  g.filter = `blur(${Math.max(2, 10 * k)}px)`;
  for (let i = 0;i < w / (55 * Math.max(0.3, k)); i++) {
    const x = r() * w, y = top + 6 * k + r() * Math.min(H4 - top, 160 * k + 30), rx = (60 + r() * 170) * Math.max(0.3, k), ry = rx * (0.12 + r() * 0.1);
    g.fillStyle = r() < 0.55 ? PAL.blobD : PAL.blobL;
    g.beginPath();
    g.ellipse(x, y, rx, ry, 0, 0, Math.PI * 2);
    g.fill();
  }
  if (pool) {
    g.globalCompositeOperation = "screen";
    const py = top + 40;
    const pg = g.createRadialGradient(0, 0, 6, 0, 0, 300);
    pg.addColorStop(0, "rgba(255,236,150,0.75)");
    pg.addColorStop(0.5, "rgba(255,226,130,0.3)");
    pg.addColorStop(1, "rgba(255,226,130,0)");
    if (!PAL.deep) {
      g.save();
      g.translate(pool, py);
      g.scale(1.6, 0.42);
      g.fillStyle = pg;
      g.fillRect(-320, -320, 640, 640);
      g.restore();
    } else {
      for (let i = 0;i < 26 * k + 6; i++) {
        const dx = pool + (r() - 0.5) * 900 * k + (r() - 0.5) * 300, dy = top + 8 + Math.pow(r(), 1.5) * (H4 - top) * 0.8, rr = (20 + r() * 70) * Math.max(0.35, k);
        const dg = g.createRadialGradient(0, 0, 0, 0, 0, rr);
        const a = (0.25 + r() * 0.45) * (1 - Math.min(1, Math.abs(dx - pool) / (700 * k + 250)));
        dg.addColorStop(0, `rgba(255,232,150,${a})`);
        dg.addColorStop(0.6, `rgba(250,220,120,${a * 0.5})`);
        dg.addColorStop(1, "rgba(250,220,120,0)");
        g.save();
        g.translate(dx, dy);
        g.scale(1.9, 0.38);
        g.fillStyle = dg;
        g.fillRect(-rr, -rr, rr * 2, rr * 2);
        g.restore();
      }
    }
    g.globalCompositeOperation = "source-over";
  }
  g.filter = "none";
  g.lineCap = "round";
  const n = Math.round(w * (H4 - top) / (90 * k * k + 30));
  for (let i = 0;i < n; i++) {
    const x = r() * w, y = edge(x) + 2 + Math.pow(r(), 1.4) * (H4 - top), d = Math.min(1, (y - top) / (200 * k + 40));
    g.strokeStyle = css4(lerpC4(hx4(PAL.sp[0]), hx4(PAL.sp[1]), d * 0.8 + r() * 0.3), 0.35 + r() * 0.35);
    g.lineWidth = (1 + r() * 2.2) * Math.max(0.6, k);
    const len = (4 + r() * 12) * Math.max(0.5, k), a = (r() - 0.5) * 0.5;
    g.beginPath();
    g.moveTo(x, y);
    g.lineTo(x + Math.cos(a) * len, y + Math.sin(a) * len);
    g.stroke();
  }
  g.restore();
}
function bushes(g, w, base, hgt, k, seed) {
  const r = rng4(seed), top = (x) => base - hgt * (0.55 + 0.25 * Math.sin(x * 0.03 + seed) + 0.2 * Math.sin(x * 0.11 + seed * 3)) * (0.35 + 0.65 * Math.abs(Math.sin(x * 0.0055 + seed * 1.7)));
  const s = Math.max(1.2, 9 * k);
  g.fillStyle = PAL.bush[0];
  g.beginPath();
  g.moveTo(0, base + 4);
  for (let x = 0;x <= w; x += 4)
    g.lineTo(x, top(x) + s);
  g.lineTo(w, base + 4);
  g.closePath();
  g.fill();
  const n = Math.round(w * hgt / (s * s * 0.9));
  for (let i = 0;i < n; i++) {
    const x = r() * w, t = top(x), y = t + Math.pow(r(), 0.8) * (base - t);
    const lit = Math.max(0, 1 - (y - t) / (base - t + 1));
    g.fillStyle = css4(lerpC4(hx4(PAL.bush[1]), hx4(PAL.bush[2]), Math.min(1, lit * (0.7 + r() * 0.5))));
    g.beginPath();
    g.ellipse(x, y, s * (0.6 + r() * 0.6), s * (0.4 + r() * 0.4), r() * 3, 0, Math.PI * 2);
    g.fill();
  }
}
function haze(c, amt) {
  if (amt <= 0)
    return;
  const g = c.getContext("2d");
  g.save();
  g.globalCompositeOperation = "source-atop";
  g.fillStyle = css4(hx4(PAL.haze), amt);
  g.fillRect(0, 0, c.width, c.height);
  g.restore();
}
function blurred(c, px) {
  if (px <= 0)
    return c;
  const o = mk5(c.width, c.height), g = o.getContext("2d");
  g.filter = `blur(${px}px)`;
  g.drawImage(c, 0, 0);
  return o;
}
var canvasFor = (par) => mk5(W4 + Math.ceil(PAN3 * par) + 60, H4);
function sky() {
  const c = canvasFor(0.03), g = c.getContext("2d");
  const gr = g.createLinearGradient(0, 0, 0, H4 * 0.7);
  if (PAL.deep) {
    gr.addColorStop(0, "#d8e6b0");
    gr.addColorStop(0.5, "#e6eebe");
    gr.addColorStop(1, "#cfe0a4");
  } else {
    gr.addColorStop(0, "#1c66c6");
    gr.addColorStop(0.4, "#4f9fe2");
    gr.addColorStop(0.72, "#a9dbe8");
    gr.addColorStop(0.9, "#cfeee4");
    gr.addColorStop(1, "#ecf4dc");
  }
  g.fillStyle = gr;
  g.fillRect(0, 0, c.width, H4);
  g.globalCompositeOperation = "screen";
  for (const [rad, a] of [[420, 0.35], [190, 0.5], [70, 0.8]]) {
    const sg = g.createRadialGradient(SUN3.x, SUN3.y, 0, SUN3.x, SUN3.y, rad);
    sg.addColorStop(0, `rgba(255,246,214,${a})`);
    sg.addColorStop(1, "rgba(255,246,214,0)");
    g.fillStyle = sg;
    g.fillRect(0, 0, c.width, H4);
  }
  g.globalCompositeOperation = "source-over";
  g.fillStyle = "#fffdf2";
  g.beginPath();
  g.arc(SUN3.x, SUN3.y, 24, 0, Math.PI * 2);
  g.fill();
  return c;
}
function cumulus2(g, cx, base, sx, hz, seed, tall = 1) {
  const r = rng4(seed), P = [];
  const wide = tall < 0.9 ? 1.45 : 1;
  for (let i = 0;i < 16; i++) {
    const u = (r() * 2 - 1) * 0.66;
    P.push([cx + u * 210 * sx * wide, base - (16 + r() * 12) * sx, (24 + r() * 20) * sx * (1 - 0.3 * Math.abs(u))]);
  }
  for (let i = 0;i < 11; i++) {
    const u = (r() * 2 - 1) * 0.72;
    P.push([cx + u * 160 * sx * wide, base - (45 + r() * 45 * tall) * sx, (28 + r() * 30) * sx * (1 - 0.35 * Math.abs(u))]);
  }
  for (let i = 0;i < (tall < 0.9 ? 0 : 6); i++) {
    const u = (r() * 2 - 1) * 0.42;
    P.push([cx + u * 120 * sx - 18 * sx, base - (95 + r() * 60 * tall) * sx * tall, (26 + r() * 26) * sx]);
  }
  const big = P.slice(16);
  for (let i = 0;i < 70; i++) {
    const [x, y, rad] = big[r() * big.length | 0], a = -Math.PI * (0.05 + r() * 0.9);
    P.push([x + Math.cos(a) * rad * 0.92, y + Math.sin(a) * rad * 0.92, rad * (0.16 + r() * 0.22)]);
  }
  const bw = 560 * sx, bh = 340 * sx * tall, q = mk5(bw, bh + 20), k = q.getContext("2d");
  const ox = cx - bw / 2, oy = base - bh;
  let lx = SUN3.x - cx, ly = -260;
  const ll = Math.hypot(lx, ly);
  lx /= ll;
  ly /= ll;
  const disc = (c, x, y, rad) => {
    c.moveTo(x - ox + rad, y - oy);
    c.arc(x - ox, y - oy, rad, 0, Math.PI * 2);
  };
  k.fillStyle = "#fff";
  k.beginPath();
  for (const [x, y, rad] of P)
    disc(k, x, y, rad);
  k.fill();
  k.clearRect(0, bh - 6 * sx, bw, 40 * sx + 6);
  k.globalCompositeOperation = "source-atop";
  const cxl = bw / 2, cyl = bh * 0.55, R = Math.max(bw, bh) * 0.5;
  const vg = k.createLinearGradient(cxl + lx * R * 0.7, cyl + ly * R * 0.7, cxl - lx * R * 0.5, cyl - ly * R * 0.4);
  vg.addColorStop(0, "#fff6e2");
  vg.addColorStop(0.45, "#f8f6f3");
  vg.addColorStop(0.8, "#d7d9e9");
  vg.addColorStop(1, "#adb4d2");
  k.fillStyle = vg;
  k.fillRect(0, 0, bw, bh + 20);
  const sh = mk5(bw, bh + 20), sk = sh.getContext("2d");
  const lit = mk5(bw, bh + 20), lk = lit.getContext("2d");
  for (const [x, y, rad] of [...big].sort((a, b) => b[1] - a[1])) {
    sk.globalCompositeOperation = "source-over";
    sk.fillStyle = "rgba(128,136,180,0.32)";
    sk.beginPath();
    disc(sk, x - lx * rad * 0.25, y - ly * rad * 0.25 + rad * 0.15, rad);
    sk.fill();
    sk.globalCompositeOperation = "destination-out";
    sk.beginPath();
    disc(sk, x, y, rad * 0.98);
    sk.fill();
    lk.globalCompositeOperation = "source-over";
    lk.fillStyle = "rgba(255,247,228,0.55)";
    lk.beginPath();
    disc(lk, x, y, rad);
    lk.fill();
    lk.globalCompositeOperation = "destination-out";
    lk.beginPath();
    disc(lk, x - lx * rad * 0.5, y - ly * rad * 0.5, rad * 1.05);
    lk.fill();
  }
  k.filter = `blur(${(3 * sx).toFixed(1)}px)`;
  k.drawImage(sh, 0, 0);
  k.filter = `blur(${(4 * sx).toFixed(1)}px)`;
  k.drawImage(lit, 0, 0);
  k.filter = "none";
  const bg = k.createLinearGradient(0, bh - 60 * sx, 0, bh);
  bg.addColorStop(0, "rgba(130,138,182,0)");
  bg.addColorStop(1, "rgba(118,126,172,0.55)");
  k.fillStyle = bg;
  k.fillRect(0, 0, bw, bh + 20);
  for (let i = 0;i < 420 * sx; i++) {
    const x = r() * bw, y = r() * bh, side = ((x - cxl) * lx + (y - cyl) * ly) / R;
    k.fillStyle = side > -0.1 ? `rgba(255,249,236,${0.08 + r() * 0.14})` : `rgba(128,138,182,${0.06 + r() * 0.12})`;
    k.beginPath();
    k.ellipse(x, y, (6 + r() * 14) * sx, (2 + r() * 4) * sx, (r() - 0.5) * 0.7, 0, Math.PI * 2);
    k.fill();
  }
  if (hz > 0) {
    k.fillStyle = `rgba(206,226,240,${hz})`;
    k.fillRect(0, 0, bw, bh + 20);
  }
  k.globalCompositeOperation = "source-over";
  const wc = mk5(bw, bh + 20), wk = wc.getContext("2d");
  wk.filter = `blur(${(2.6 * sx).toFixed(1)}px)`;
  for (let i = 0;i < (tall < 0.9 ? 4 : 9); i++) {
    const y = bh - (10 + r() * 44) * sx, xc = bw * (0.32 + r() * 0.4), len = (35 + r() * 70) * sx;
    wk.fillStyle = `rgba(${r() < 0.5 ? "246,244,240" : "214,218,236"},${0.1 + r() * 0.12})`;
    wk.beginPath();
    wk.ellipse(xc, y, len, (2 + r() * 3.5) * sx, (r() - 0.5) * 0.06, 0, Math.PI * 2);
    wk.fill();
  }
  k.drawImage(wc, 0, 0);
  k.globalCompositeOperation = "destination-out";
  const fb = k.createLinearGradient(0, bh - 10 * sx, 0, bh + 2);
  fb.addColorStop(0, "rgba(0,0,0,0)");
  fb.addColorStop(1, "rgba(0,0,0,1)");
  k.fillStyle = fb;
  k.fillRect(0, bh - 10 * sx, bw, 40 * sx);
  g.save();
  g.filter = `blur(${(0.7 + 1.6 * hz).toFixed(1)}px)`;
  g.drawImage(q, ox, oy);
  g.restore();
}
function clouds() {
  const c = mk5(W4 + 700, 420), g = c.getContext("2d");
  const far = [[60, 318, 0.22], [330, 306, 0.3], [600, 322, 0.18], [930, 300, 0.27], [1180, 316, 0.2], [1450, 304, 0.3], [1760, 318, 0.24]];
  far.forEach(([x, y, s], i) => cumulus2(g, x, y, s, 0.42, 300 + i, 0.6));
  const mid = [[1000, 262, 0.48], [1560, 270, 0.42], [250, 275, 0.4]];
  mid.forEach(([x, y, s], i) => cumulus2(g, x, y, s, 0.2, 400 + i, 0.8));
  cumulus2(g, 760, 232, 1.2, 0, 31, 1.15);
  cumulus2(g, 140, 238, 0.8, 0.05, 32, 1);
  cumulus2(g, 1330, 226, 0.95, 0.04, 33, 1.1);
  cumulus2(g, 1880, 240, 0.9, 0.05, 34, 1);
  return c;
}
function makeBlades2(seed, w, y0, y1, n, size0, size1, par0, par1, hz, plain = false) {
  const r = rng4(seed), B = [];
  const dark = plain ? PAL.deep ? ["#0e2415", "#122c19", "#0c2013", "#16321c"] : ["#1d4426", "#22502a", "#1a3d25", "#28572c"] : PAL.dark;
  const tip = plain ? PAL.deep ? ["#2c5a26", "#244d22", "#33642a", "#2a5524", "#3d6f2e"] : ["#4f8f3a", "#3f7d34", "#5c9a40", "#477f36", "#6aa848"] : PAL.tip;
  const Hz = (c) => css4(lerpC4(hx4(c), hx4(PAL.haze), hz));
  for (let i = 0;i < n; i++) {
    const d = Math.pow(r(), 0.8), y = lerp2(y0, y1, d), sz = lerp2(size0, size1, d);
    const x = r() * w, clump = 0.55 + 0.45 * Math.abs(Math.sin(x * 0.02 + seed));
    if (!PAL.deep && onPath2(plain ? x - 50 : x, plain ? 712 : y, r(), plain ? 1.2 : 1))
      continue;
    const q = r(), kind = plain ? q < 0.6 ? 0 : 1 : PAL.deep ? q < 0.68 ? 0 : 1 : q < 0.74 ? 0 : q < 0.9 ? 1 : q < 0.965 ? 2 : 3;
    const h = sz * (kind === 1 ? 0.7 : kind >= 2 ? 1.5 : 1) * (0.55 + r() * 0.75) * clump * (plain ? 1 : 1.3);
    const tc = tip[r() * 5 | 0];
    B.push({
      x,
      y,
      h,
      w: Math.max(0.7, sz * (kind === 1 ? 0.14 : 0.06) * (0.7 + r() * 0.6)),
      lean: (r() - 0.5) * 0.3,
      flex: 0.2 + r() * 0.25,
      kind,
      c0: Hz(dark[r() * 4 | 0]),
      c1: Hz(tc),
      t1: lerpC4(hx4(tc), hx4(PAL.haze), hz),
      ph: r() * 6.28,
      par: lerp2(par0, par1, d),
      head: kind === 3 ? Hz(r() < 0.6 ? "#f4c84a" : "#f6f3ea") : kind === 2 ? Hz("#dcd5a2") : undefined
    });
  }
  return B.sort((a, b) => a.y - b.y);
}
function drawBlades2(g, B, t, p) {
  g.lineCap = "round";
  for (const b of B) {
    const x = b.x - PAN3 * b.par * p;
    if (x < -60 || x > W4 + 60)
      continue;
    const wv = wind2(b.x - PAN3 * b.par * p * 0.2, t), gk = Math.max(0, wv - 0.3);
    const a = Math.max(-0.35, Math.min(1.3, b.lean + 0.22 + (wv * 0.85 + (0.2 + 0.25 * gk) * Math.sin(t * 6.3 + b.ph + b.x * 0.04)) * b.flex * 2.2));
    const tx = x + Math.sin(a) * b.h * 0.95, ty = b.y - Math.cos(a) * b.h * 0.95;
    const cx = x + Math.sin(a * 0.35) * b.h * 0.55, cy = b.y - Math.cos(a * 0.35) * b.h * 0.55;
    const c1 = gk > 0.05 ? css4(lerpC4(b.t1, [246, 234, 172], Math.min(0.5, gk * 0.45))) : b.c1;
    const gr = g.createLinearGradient(x, b.y, tx, ty);
    gr.addColorStop(0, b.c0);
    gr.addColorStop(1, c1);
    if (b.kind === 1) {
      g.fillStyle = gr;
      g.beginPath();
      g.moveTo(x - b.w, b.y);
      g.quadraticCurveTo(cx - b.w * 0.8, cy, tx, ty);
      g.quadraticCurveTo(cx + b.w * 1.1, cy, x + b.w, b.y);
      g.closePath();
      g.fill();
      continue;
    }
    g.strokeStyle = gr;
    g.lineWidth = b.w;
    g.beginPath();
    g.moveTo(x, b.y);
    g.quadraticCurveTo(cx, cy, tx, ty);
    g.stroke();
    if (b.kind === 2) {
      g.fillStyle = b.head;
      g.beginPath();
      g.ellipse(tx, ty, b.w * 1.1, b.w * 3, Math.atan2(ty - cy, tx - cx) + Math.PI / 2, 0, Math.PI * 2);
      g.fill();
    }
    if (b.kind === 3) {
      const s = Math.max(1.4, b.w * 2.6);
      g.fillStyle = b.head;
      for (let k = 0;k < 5; k++) {
        const a = k * 1.2566 + b.ph;
        g.beginPath();
        g.ellipse(tx + Math.cos(a) * s * 0.8, ty + Math.sin(a) * s * 0.55, s * 0.62, s * 0.42, a, 0, Math.PI * 2);
        g.fill();
      }
      g.fillStyle = "#d9822b";
      g.beginPath();
      g.arc(tx, ty, s * 0.4, 0, Math.PI * 2);
      g.fill();
    }
  }
}
function flyingLeaves(g, t, p, depth) {
  const r = rng4(depth === "near" ? 901 : depth === "far" ? 777 : 313);
  const n = depth === "far" ? 70 : depth === "near" ? 28 : 5;
  const cols = ["#7fb94e", "#a8d46a", "#5f9a3e", "#d9c75a", "#c99a48", "#d8862f", "#b5492c", "#e2b545"];
  for (let i = 0;i < n; i++) {
    const d = depth === "far" ? 0.45 + r() * 1 : depth === "near" ? 1.6 + r() * 1.4 : 4.5 + r() * 3;
    const x0 = r() * (W4 + 400), y0 = r() * H4, vx = (120 + r() * 110) * d, vy = (8 + r() * 30) * d, fr = 1.8 + r() * 2.8, ph = r() * 6.28, col = cols[r() * 8 | 0];
    const span = W4 + 400 + d * 60;
    const at = (tt) => {
      const x = x0 + vx * windInt2(tt) + 30 * d * Math.sin(tt * fr * 0.6 + ph) - PAN3 * p * d * 0.7;
      const y = y0 + vy * tt + 22 * d * Math.sin(tt * fr * 0.8 + ph) + 10 * d * Math.sin(tt * fr * 2.1 + ph * 2);
      return [x, y];
    };
    const draw = (tt, alpha, ox, oy) => {
      let [x, y] = at(tt);
      x += ox;
      y += oy;
      x = ((x + 200) % span + span) % span - 200;
      y = ((y + 60) % (H4 + 120) + H4 + 120) % (H4 + 120) - 60;
      const flip = Math.cos(tt * fr * 1.6 + ph), s = 4.4 * d;
      g.save();
      g.globalAlpha = alpha;
      g.translate(x, y);
      g.rotate(tt * fr * 0.9 + ph);
      g.scale(1, Math.max(0.1, Math.abs(flip)));
      if (depth === "hero")
        g.filter = `blur(${(d * 0.6).toFixed(1)}px)`;
      const c = hx4(col);
      g.fillStyle = css4(flip > 0 ? c : lerpC4(c, [60, 60, 40], 0.3));
      g.beginPath();
      g.moveTo(-s, 0);
      g.quadraticCurveTo(-s * 0.2, -s * 0.8, s, 0);
      g.quadraticCurveTo(-s * 0.2, s * 0.7, -s, 0);
      g.fill();
      if (s > 5) {
        g.strokeStyle = css4(lerpC4(c, [50, 40, 25], 0.45));
        g.lineWidth = Math.max(0.6, s * 0.07);
        g.beginPath();
        g.moveTo(-s * 1.25, 0);
        g.lineTo(s * 0.85, 0);
        g.stroke();
      }
      g.restore();
    };
    if (depth !== "far") {
      const [xa, ya] = at(t);
      for (let q = 4;q >= 1; q--) {
        const tb = t - q * 0.011, [xb, yb] = at(tb);
        if (Math.hypot(xa - xb, ya - yb) < 1.5)
          continue;
        draw(tb, 0.16 * (5 - q) / 4, 0, 0);
      }
    }
    draw(t, 1, 0, 0);
  }
}
function shaftCanvas(seed) {
  const c = mk5(W4 + 80, H4), g = c.getContext("2d"), r = rng4(seed);
  g.filter = PAL.deep ? "blur(7px)" : "blur(10px)";
  for (let i = 0;i < (PAL.deep ? 9 : 6); i++) {
    const a = PAL.deep ? 0.62 + r() * 0.75 : 0.75 + r() * 0.75, wdt = PAL.deep ? 0.012 + r() * 0.035 : 0.025 + r() * 0.05, len = 1000;
    const inten = PAL.deep ? 0.34 + r() * 0.3 : 0.18 + r() * 0.14;
    const x1 = SUN3.x + Math.cos(a - wdt) * len, y1 = SUN3.y + Math.sin(a - wdt) * len, x2 = SUN3.x + Math.cos(a + wdt) * len, y2 = SUN3.y + Math.sin(a + wdt) * len;
    const lg = g.createLinearGradient(SUN3.x, SUN3.y, SUN3.x + Math.cos(a) * 700, SUN3.y + Math.sin(a) * 700);
    lg.addColorStop(0, "rgba(255,240,190,0)");
    lg.addColorStop(0.2, `rgba(255,240,190,${inten})`);
    lg.addColorStop(0.75, `rgba(255,236,170,${inten * 0.5})`);
    lg.addColorStop(1, "rgba(255,236,170,0)");
    g.fillStyle = lg;
    g.beginPath();
    g.moveTo(SUN3.x, SUN3.y);
    g.lineTo(x1, y1);
    g.lineTo(x2, y2);
    g.closePath();
    g.fill();
  }
  return c;
}
function canopy(seed, par, size, front) {
  const c = mk5(W4 + PAN3 * par + 120, 330), g = c.getContext("2d"), r = rng4(seed);
  const gap = SUN3.x + PAN3 * par * 0.5;
  const leaf = (x, y, s, a) => {
    g.save();
    g.translate(x, y);
    g.rotate(a);
    g.beginPath();
    g.moveTo(-s, 0);
    g.quadraticCurveTo(0, -s * 0.62, s, 0);
    g.quadraticCurveTo(0, s * 0.62, -s, 0);
    g.fill();
    g.restore();
  };
  for (let x = -60;x < c.width + 60; x += 34 + r() * 50) {
    const gd = Math.abs(x - gap), inGap = gd < (front ? 230 : 170);
    if (inGap && r() < 0.85)
      continue;
    const R = (front ? 80 : 55) + r() * (front ? 90 : 60);
    const cy = -R * 0.35 + r() * (front ? 70 : 50) + Math.min(1, gd / 600) * (front ? 40 : 25);
    const n = Math.round(R * (front ? 2.4 : 2));
    for (let i = 0;i < n; i++) {
      const u = r() * 6.283, d = Math.sqrt(r()), lx = x + Math.cos(u) * R * d, ly = cy + Math.sin(u) * R * 0.62 * d;
      const glow = Math.max(0, 1 - Math.abs(lx - gap) / 420) * (ly > cy ? 0.6 : 1);
      const lowerRim = Math.max(0, (ly - cy) / (R * 0.62));
      if (r() < glow * 0.5)
        g.fillStyle = css4(lerpC4(hx4("#3c6a2a"), hx4("#a8cc58"), glow * (0.5 + r() * 0.5)), 0.9);
      else
        g.fillStyle = css4(lerpC4(hx4(front ? "#0a1a12" : "#163222"), hx4(front ? "#1f3d26" : "#2f5634"), (1 - lowerRim) * 0.6 + r() * 0.4));
      leaf(lx, ly, size * (0.7 + r() * 0.6), r() * 6.283);
    }
    for (let k = 0;k < (front ? 3 : 2); k++) {
      if (r() < 0.4)
        continue;
      const sx = x + (r() - 0.5) * R, len = 30 + r() * (front ? 110 : 70);
      g.strokeStyle = front ? "#0d1f15" : "#1a3424";
      g.lineWidth = front ? 2 : 1.2;
      g.beginPath();
      g.moveTo(sx, cy + R * 0.3);
      g.quadraticCurveTo(sx + 8, cy + R * 0.3 + len * 0.5, sx + 4, cy + R * 0.3 + len);
      g.stroke();
      for (let j = 0;j < len / 7; j++) {
        g.fillStyle = css4(lerpC4(hx4("#0e2216"), hx4("#2b5030"), r()), 1);
        leaf(sx + 3 + (r() - 0.5) * 10, cy + R * 0.3 + j * 7, size * 0.6, r() * 6.28);
      }
    }
  }
  return front ? c : blurred(c, 0.8);
}
function motes2(g, t, p, n = 130, k = 1) {
  const r = rng4(404);
  g.save();
  g.globalCompositeOperation = "screen";
  g.globalAlpha = k;
  for (let i = 0;i < n; i++) {
    const a = 0.62 + r() * 0.75, d = 140 + r() * 620, ph = r() * 6.28, sz = 0.7 + Math.pow(r(), 2) * 2.2, dep = 0.3 + r() * 0.7;
    let x = SUN3.x + Math.cos(a) * d + 14 * Math.sin(t * 0.35 + ph) + t * 5 * dep - PAN3 * p * dep * 0.6;
    const y = SUN3.y + Math.sin(a) * d + 10 * Math.sin(t * 0.5 + ph * 1.3) - t * 2.5 * dep;
    x = (x % (W4 + 100) + W4 + 100) % (W4 + 100) - 50;
    const al = (0.25 + 0.75 * (0.5 + 0.5 * Math.sin(t * 1.6 + ph * 3))) * Math.max(0.2, 1 - d / 900);
    g.fillStyle = `rgba(255,242,200,${al * 0.18})`;
    g.beginPath();
    g.arc(x, y, sz * 3, 0, 6.283);
    g.fill();
    g.fillStyle = `rgba(255,246,214,${al * 0.85})`;
    g.beginPath();
    g.arc(x, y, sz, 0, 6.283);
    g.fill();
  }
  g.restore();
}
function paintForest(mood = "meadow") {
  PAL = PALS[mood];
  const D = PAL.deep;
  const halfs = new Map;
  const tree = (pk) => {
    const key = pk.join("#");
    if (!halfs.has(key)) {
      const f = buildTree(pk[1], SPECIES[pk[0]]), h = mk5(720, 1280), hg = h.getContext("2d");
      hg.imageSmoothingQuality = "high";
      hg.drawImage(f, 0, 0, 720, 1280);
      halfs.set(key, h);
    }
    return halfs.get(key);
  };
  const vcache = new Map;
  const variant = (pk, tint, s, mood, hz, blur) => {
    const key = `${pk.join("#")}|${tint}|${s}|${mood}|${hz}|${blur}`;
    if (!vcache.has(key))
      vcache.set(key, variantCanvas(tree(pk), s, [TINTS[tint], mood].filter((x) => x !== "none").join(" ") || "none", hz, blur));
    return vcache.get(key);
  };
  const fcache = new Map;
  const flatAt = (pk, tint, s, mood, hz, blur) => {
    const key = `${pk.join("#")}|${tint}|${s}|${mood}|${hz}|${blur}`;
    if (!fcache.has(key))
      fcache.set(key, variantCanvas(buildTree(pk[1], SPECIES[pk[0]]), s, [TINTS[tint], mood].filter((x) => x !== "none").join(" ") || "none", hz, blur));
    return fcache.get(key);
  };
  const pbases = new Map;
  const pcache = new Map;
  const pieces = (pk, tint, s, mood, hz, blur) => {
    const key = `${pk.join("#")}|${tint}|${s}|${mood}|${hz}|${blur}`;
    if (!pcache.has(key)) {
      const bk = pk.join("#");
      if (!pbases.has(bk))
        pbases.set(bk, buildTreePieces(pk[1], SPECIES[pk[0]]));
      const f = [TINTS[tint], mood].filter((x) => x !== "none").join(" ") || "none";
      pcache.set(key, pbases.get(bk).map((P) => ({ ...P, c: variantPiece(P.c, s, f, hz, blur) })));
    }
    return pcache.get(key);
  };
  const statics = [];
  for (const sp of [
    { par: 0.1, k: 0.11, base: 440, gap: 20, jit: 14, hz: D ? 0.7 : 0.6, blur: 1.2, rows: 3, step: 4, seed: 10, bush: 32 },
    { par: 0.18, k: 0.17, base: 462, gap: D ? 30 : 38, jit: 26, hz: D ? 0.52 : 0.44, blur: 0.8, rows: D ? 3 : 2, step: 7, seed: 11, bush: 32 }
  ]) {
    const c = canvasFor(sp.par), g = c.getContext("2d"), r = rng4(sp.seed);
    ground(g, c.width, sp.base - 4, sp.k, sp.seed);
    const pl = [];
    if (D) {
      for (let row = 0;row < sp.rows; row++)
        for (let x = -sp.gap + r() * sp.gap + row * sp.gap * 0.5;x < c.width + sp.gap; x += sp.gap + (r() - 0.5) * sp.jit)
          pl.push([x, sp.base - (sp.rows - 1 - row) * sp.step + (r() - 0.3) * 4, pickFrom(r, MIX), r() * 5 | 0, (0.7 + 0.5 * r()) / 1.25]);
    } else {
      for (let x = -sp.gap * 2 + r() * sp.gap;x < c.width + sp.gap; ) {
        const n = 2 + Math.floor(r() * 7), big = 0.55 + 0.75 * Math.pow(r(), 1.3);
        for (let i = 0;i < n; i++) {
          const prof = 0.6 + 0.55 * Math.sin(Math.PI * (i + 0.5) / n);
          pl.push([x, sp.base - Math.floor(r() * sp.rows) * sp.step + (r() - 0.3) * 5, pickFrom(r, MIX), r() * 5 | 0, big * prof * (0.75 + 0.35 * r()) / 1.25]);
          x += sp.gap * (0.45 + 0.55 * r());
        }
        x += r() < 0.65 ? sp.gap * (1.5 + r() * 4.5) : sp.gap * 0.6;
      }
    }
    pl.sort((a, b) => a[1] - b[1]);
    const vs = sp.k * 1.25;
    for (const [x, b, pk, tn, sc] of pl)
      drawBent(g, variant(pk, tintFor(pk[0], tn), vs, "none", 0, 0), x, b, sc, (r() - 0.35) * 30 * sp.k, 6);
    bushes(g, c.width, sp.base + 2, sp.bush, sp.k, sp.seed + 7);
    const front = canvasFor(sp.par);
    ground(front.getContext("2d"), c.width, sp.base + 3 * sp.k + 2, sp.k, sp.seed + 50);
    g.drawImage(front, 0, 0);
    haze(c, sp.hz);
    statics.push({ c: blurred(c, sp.blur), par: sp.par });
  }
  vcache.clear();
  halfs.clear();
  const layer = (o) => {
    const r = rng4(o.seed), trees = [], vs = o.k * 1.25, mix = o.mix ?? MIX;
    const add = (x, b, pk) => {
      const tn = r() * 5 | 0, sp = SPECIES[pk[0]], shrub = !!sp.stems, tall = o.clump && ["pine", "poplar", "fir"].includes(pk[0]);
      trees.push({
        x,
        base: b,
        sc: (0.74 + 0.5 * r()) / 1.25 * (tall ? 0.74 : 1),
        s: vs,
        lean: (r() - 0.3) * 0.09,
        ph: r() * 6.28,
        cr: sp.rx,
        shrub,
        pieces: shrub ? [] : pieces(pk, tintFor(pk[0], tn), vs, o.mood, o.hz, o.blur),
        flat: shrub ? flatAt(pk, tintFor(pk[0], tn), vs, o.mood, o.hz, o.blur) : undefined,
        top: sp.cy - sp.ryT,
        ccx: sp.cx ?? 333 + (sp.lean ?? 0),
        ccy: sp.cy
      });
    };
    if (o.xs)
      o.xs.forEach((x, i) => {
        add(x, o.base + (r() - 0.5) * 8 * o.k, o.picks ? o.picks[i % o.picks.length] : pickFrom(r, mix));
        if (o.scs)
          trees[trees.length - 1].sc = o.scs[i % o.scs.length];
      });
    else if (o.hedge) {
      for (let x = -60 + r() * 40;x < W4 + PAN3 * o.par + 60; x += o.gap * (0.35 + 0.75 * r())) {
        if (r() < 0.34) {
          x += o.gap * (0.8 + 1.4 * r());
          continue;
        }
        add(x, o.base + (r() - 0.5) * 6 * o.k, pickFrom(r, mix, 4));
        trees[trees.length - 1].sc = 0.3 + 0.38 * r();
      }
    } else if (o.clump) {
      for (let x = -o.gap + r() * o.gap;x < W4 + PAN3 * o.par + o.gap; ) {
        const n = 1 + Math.floor(r() * 5), big = 0.6 + 0.7 * Math.pow(r(), 1.2);
        for (let i = 0;i < n; i++) {
          add(x, o.base - Math.floor(r() * (o.rows ?? 1)) * (o.step ?? 0) + (r() - 0.3) * 12 * o.k, pickFrom(r, mix));
          trees[trees.length - 1].sc *= big * (0.6 + 0.5 * Math.sin(Math.PI * (i + 0.5) / n)) * (0.85 + 0.3 * r());
          x += o.gap * (0.35 + 0.45 * r());
        }
        x += o.gap * (1.2 + r() * 3.2);
      }
    } else
      for (let row = 0;row < (o.rows ?? 1); row++)
        for (let x = -o.gap + r() * o.gap + row * o.gap * 0.5;x < W4 + PAN3 * o.par + o.gap; x += o.gap + (r() - 0.5) * o.jit)
          add(x, o.base - ((o.rows ?? 1) - 1 - row) * (o.step ?? 0) + (r() - 0.3) * 12 * o.k, pickFrom(r, mix));
    trees.sort((a, b) => a.base - b.base);
    pbases.clear();
    return { par: o.par, amp: o.amp, strips: o.strips, trees };
  };
  const SHRUBS = { shrub: 2, shrubDry: 1 };
  const midT = layer({ clump: !D, par: 0.36, k: 0.27, base: 502, gap: D ? 70 : 88, jit: 60, rows: 2, step: 12, hz: PAL.hz[0], blur: 0.5, mood: PAL.tree[0], amp: 1.4, strips: 14, seed: 12 });
  const midB = layer({ hedge: true, par: 0.36, k: 0.27, base: 506, gap: 74, hz: PAL.hz[0], blur: 0.4, mood: PAL.tree[0], amp: 1.6, strips: 6, seed: 17, mix: SHRUBS });
  const nearT = layer({
    par: 0.62,
    k: 0.46,
    base: 584,
    xs: D ? [-70, 80, 225, 380, 930, 1080, 1230, 1380, 1520] : [-70, 80, 225, 1000, 1150, 1310, 1460],
    hz: PAL.hz[1],
    blur: 0,
    mood: PAL.tree[1],
    amp: 3.6,
    strips: 26,
    seed: 13,
    picks: D ? undefined : [["teal", 2], ["fir", 1], ["faded", 2], ["birch", 2], ["autumn", 1], ["linden", 3], ["pine", 2]]
  });
  const nearB = layer({ par: 0.62, k: 0.46, base: 592, xs: D ? [] : [452, 1120, 1236], hz: PAL.hz[1], blur: 0, mood: PAL.tree[1], amp: 3.6, strips: 8, seed: 18, picks: [["shrub", 2], ["shrubDry", 1], ["shrub", 3]], scs: [0.46, 0.42, 0.55] });
  const heroT = layer({ par: 1, k: 0.84, base: 800, xs: D ? [120, 1060, 1380] : [120, 1350], picks: D ? [["oak", 6], ["oak", 3], ["oak", 8]] : [["oak", 6], ["gold", 3]], hz: 0, blur: 0, mood: PAL.tree[2], amp: 7, strips: 36, seed: 14 });
  const strip = (par, k, base, seed, pool, hz, bush = 0) => {
    const back = canvasFor(par), front = canvasFor(par);
    ground(back.getContext("2d"), back.width, base - 4, k, seed, pool);
    const fgx = front.getContext("2d");
    if (bush)
      bushes(fgx, front.width, base + 2, bush, k, seed + 7);
    ground(fgx, front.width, base + 3 * k + 2, k, seed + 50, pool);
    haze(back, hz);
    haze(front, hz);
    return { back, front };
  };
  const midS = strip(0.36, 0.27, 502, 12, 640 + PAN3 * 0.36 * 0.5, D ? 0.1 : 0.22);
  const nearS = strip(0.62, 0.46, 584, 13, 650 + PAN3 * 0.62 * 0.5, 0);
  return {
    pal: PAL,
    canopy: D ? [canopy(71, 0.75, 8, false), canopy(72, 1.25, 13, true)].map((c) => ({ c, leaf: true, ts: 12, tiles: nonEmptyTiles(c, 12) })) : undefined,
    set: D ? undefined : { hills: hills(), tsh: treeShadowTex(), csh: cloudShadowTex() },
    sky: sky(),
    clouds: D ? mk5(1, 1) : clouds(),
    statics,
    mid: { ...midS, trees: midT, bushes: midB, blades: makeBlades2(21, W4 + PAN3 + 80, 500, 592, 2400, 9, 18, 0.36, 0.58, 0.16) },
    near: { ...nearS, trees: nearT, bushes: nearB, blades: makeBlades2(22, W4 + PAN3 * 1.2 + 120, 582, 745, 4600, 16, 50, 0.556, 1.15, 0) },
    hero: heroT,
    fg: makeBlades2(23, W4 + PAN3 * 1.5 + 200, 724, 770, 300, 90, 190, 1.4, 1.5, 0, true),
    shafts: [shaftCanvas(55), shaftCanvas(56)]
  };
}
function drawTrees(g, L, t, p) {
  for (const tr of L.trees) {
    const x = tr.x - PAN3 * L.par * p;
    if (x < -500 || x > W4 + 500)
      continue;
    const m = tr.s * tr.sc;
    contactShadow2(g, x, tr.base, (tr.shrub ? tr.cr * 0.95 : 46) * m);
    if (tr.flat) {
      drawCloth2(g, tr, x, t);
      continue;
    }
    const h = 1280 * m, ws = windSlow(tr.x, t);
    const bend = tr.lean * h + L.amp * 2.6 * (ws - 0.22) + L.amp * 0.12 * noise13(t * 0.45 + tr.ph);
    const bendAt = (v) => bend * Math.pow(Math.max(0, (TB3.y - v) / (TB3.y - TOPY)), 2);
    const sx = (u) => x + (u - TB3.x) * m, sy = (v) => tr.base + (v - TB3.y) * m;
    for (const P of tr.pieces) {
      if (P.kind === "wood") {
        drawBentPiece(g, P, x, tr.base, tr.s, tr.sc, bend, L.strips);
        continue;
      }
      const G = wind2(sx(P.px), t), ph = P.ph * 6.283 + tr.ph;
      const cy = P.y + P.c.height / tr.s * 0.5;
      const up = cy < P.py ? 1 : -1;
      const fq = 1.1 + 0.8 * P.ph;
      const set = up * 0.075 * G;
      const sway = (0.025 + 0.05 * G) * (Math.sin(t * fq + ph) + 0.45 * Math.sin(t * fq * 2.3 + ph * 1.7));
      const flut = (0.01 + 0.028 * P.rim) * (0.4 + G) * noise13(t * (2.8 + 1.6 * P.ph) + ph * 13);
      const th = (set + sway + flut) * (L.amp / 7 * 0.6 + 0.4);
      const jx = (0.4 + P.rim) * G * noise13(t * 2.6 + ph * 7) * L.amp * 0.07, jy = 0.6 * G * noise13(t * 2.2 + ph * 5) * L.amp * 0.05;
      const pxs = sx(P.px) + bendAt(P.py) + jx, pys = sy(P.py) + jy;
      const pad = P.c.pad ?? 0;
      g.save();
      g.translate(pxs, pys);
      g.rotate(th);
      g.drawImage(P.c, (P.x - P.px) * m - pad * tr.sc, (P.y - P.py) * m - pad * tr.sc, P.c.width * tr.sc, P.c.height * tr.sc);
      const ls = Math.max(0.9, 4 * m);
      for (let i = 0;i < P.flecks.length; i += 2) {
        const hv = Math.sin(P.flecks[i] * 12.9898 + P.flecks[i + 1] * 78.233) * 43758.5453, s = hv - Math.floor(hv);
        const fl = Math.sin(t * (3 + 3 * s) + s * 97);
        const al = Math.max(0, (fl - 0.8) / 0.2) * Math.max(0, G - 0.4) * 0.6;
        if (al < 0.04)
          continue;
        g.fillStyle = P.fc;
        g.globalAlpha = Math.min(0.8, al);
        g.beginPath();
        g.ellipse((P.flecks[i] - P.px) * m, (P.flecks[i + 1] - P.py) * m, ls, ls * 0.45 * Math.abs(fl), s * 6.28, 0, 6.283);
        g.fill();
        g.globalAlpha = 1;
      }
      g.restore();
    }
  }
}
function contactShadow2(g, x, y, rx) {
  if (rx < 1)
    return;
  g.save();
  g.globalCompositeOperation = "multiply";
  g.translate(x, y);
  g.scale(1, 0.24);
  const cg = g.createRadialGradient(0, 0, 0, 0, 0, rx);
  cg.addColorStop(0, "rgba(34,48,66,0.62)");
  cg.addColorStop(0.55, "rgba(60,80,92,0.28)");
  cg.addColorStop(1, "rgba(90,110,110,0)");
  g.fillStyle = cg;
  g.fillRect(-rx, -rx, rx * 2, rx * 2);
  g.restore();
}
function drawCloth2(g, tr, x, t) {
  const c = tr.flat, k = c.width / 720, sc = tr.sc;
  const top = tr.top - 40, wpx = tr.cr * 2 * tr.s * sc;
  const G = wind2(x, t), Gs = windSlow(tr.x, t);
  const lean = wpx * 0.035 * (Gs - 0.22), wave = wpx * 0.012 * (0.35 + G);
  const y0 = Math.floor(top * k), y1 = Math.ceil(1070 * k), st = Math.max(2, Math.round(3 / sc));
  for (let sy = y0;sy < y1; sy += st) {
    const v = (sy + st / 2) / k, f = Math.max(0, Math.min(1, (1066 - v) / (1066 - top)));
    const dx = lean * Math.pow(f, 1.4) + wave * f * Math.sin(t * 1.9 - f * 2.6 + tr.ph) + wave * 0.4 * f * Math.sin(t * 3.1 - f * 4 + tr.ph * 2);
    const dy = -wave * 0.25 * f * f * Math.max(0, Math.sin(t * 1.9 - f * 2.6 + tr.ph));
    g.drawImage(c, 0, sy, c.width, st + 1, x - TB3.x * k * sc + dx, tr.base + (sy / k - TB3.y) * k * sc + dy, c.width * sc, (st + 1) * sc);
  }
}
function drawTreeShadows(g, L, tex, t, p, alpha) {
  g.save();
  g.globalCompositeOperation = "multiply";
  g.globalAlpha = alpha;
  for (const tr of L.trees) {
    const x = tr.x - PAN3 * L.par * p;
    if (x < -500 || x > W4 + 500)
      continue;
    const R = tr.cr * 0.96 * tr.s * tr.sc, G = wind2(x, t);
    const cx = x + R * 0.22 + G * R * 0.05 + R * 0.02 * noise13(t * 2 + tr.ph);
    g.drawImage(tex, cx - R * 1.15, tr.base - R * 0.12, R * 2.3, R * 0.5);
  }
  g.restore();
}
var FGC = null;
var BLM2 = null;
var BUF2 = [];
var buf2 = (i) => {
  while (BUF2.length <= i)
    BUF2.push(mk5(W4, H4));
  const c = BUF2[i];
  const k = c.getContext("2d");
  k.setTransform(1, 0, 0, 1, 0, 0);
  k.globalCompositeOperation = "source-over";
  k.globalAlpha = 1;
  k.filter = "none";
  k.clearRect(0, 0, W4, H4);
  return c;
};
function layerBuf(g, draw, treat) {
  const B = buf2(0), b = B.getContext("2d");
  b.setTransform(g.getTransform());
  draw(b);
  b.setTransform(1, 0, 0, 1, 0, 0);
  g.save();
  g.setTransform(1, 0, 0, 1, 0, 0);
  treat(B);
  g.drawImage(B, 0, 0);
  g.restore();
  if (PENDING_RIM) {
    g.save();
    g.setTransform(1, 0, 0, 1, 0, 0);
    g.globalCompositeOperation = "screen";
    g.globalAlpha = PENDING_RIM[1];
    g.drawImage(PENDING_RIM[0], 0, 0);
    g.restore();
    PENDING_RIM = null;
  }
}
function lightWrap2(B, amt) {
  const E = buf2(1), e = E.getContext("2d");
  e.drawImage(B, 0, 0);
  e.globalCompositeOperation = "source-in";
  e.fillStyle = "#d6ebee";
  e.fillRect(0, 0, W4, H4);
  e.globalCompositeOperation = "destination-out";
  e.filter = "blur(3px)";
  e.drawImage(B, 0, 0);
  e.filter = "none";
  const b = B.getContext("2d");
  b.save();
  b.globalCompositeOperation = "source-atop";
  b.globalAlpha = amt;
  b.drawImage(E, 0, 0);
  b.restore();
  const T = buf2(2), tk = T.getContext("2d");
  tk.filter = "blur(0.6px)";
  tk.drawImage(B, 0, 0);
  tk.filter = "none";
  b.clearRect(0, 0, W4, H4);
  b.drawImage(T, 0, 0);
}
function coreShade2(B, L, a, p, z) {
  const b = B.getContext("2d"), Z = 1 + 0.045 * p;
  b.save();
  b.globalCompositeOperation = "source-atop";
  for (const tr of L.trees) {
    if (tr.shrub)
      continue;
    const m = tr.s * tr.sc, x = tr.x - PAN3 * L.par * p + (tr.ccx - TB3.x) * m, y = tr.base + (tr.ccy + 40 - TB3.y) * m, R = tr.cr * m * 0.95;
    const sx = (x - W4 * 0.5) * Z + W4 * 0.5, sy = (y - H4 * 0.58) * Z + H4 * 0.58, SR = R * Z;
    const cg = b.createRadialGradient(sx, sy, 0, sx, sy, SR);
    cg.addColorStop(0, `rgba(22,40,74,${z * a})`);
    cg.addColorStop(0.6, `rgba(28,52,80,${z * a * 0.6})`);
    cg.addColorStop(1, "rgba(28,52,80,0)");
    b.fillStyle = cg;
    b.fillRect(sx - SR, sy - SR, SR * 2, SR * 2);
  }
  b.restore();
}
var PENDING_RIM = null;
function rimLight2(_g, B, d, a, p) {
  const Rc = buf2(1), rk = Rc.getContext("2d"), sunX = SUN3.x - PAN3 * 0.03 * p;
  rk.drawImage(B, 0, 0);
  rk.globalCompositeOperation = "destination-out";
  rk.save();
  rk.beginPath();
  rk.rect(0, 0, sunX, H4);
  rk.clip();
  rk.drawImage(B, -d, d * 0.6);
  rk.restore();
  rk.save();
  rk.beginPath();
  rk.rect(sunX, 0, W4 - sunX, H4);
  rk.clip();
  rk.drawImage(B, d, d * 0.6);
  rk.restore();
  rk.globalCompositeOperation = "source-in";
  rk.fillStyle = "rgb(214,232,120)";
  rk.fillRect(0, 0, W4, H4);
  const T = buf2(2), tk = T.getContext("2d");
  tk.filter = "blur(0.7px)";
  tk.drawImage(Rc, 0, 0);
  tk.filter = "none";
  tk.globalCompositeOperation = "destination-in";
  tk.drawImage(B, 0, 0);
  PENDING_RIM = [T, a];
}
var GRAIN2 = null;
var HAL2 = null;
function postPass(g, out, t) {
  const T = buf2(2), tk = T.getContext("2d");
  tk.filter = "blur(2.6px)";
  tk.drawImage(out, 0, 0);
  tk.filter = "none";
  tk.globalCompositeOperation = "destination-in";
  const dg = tk.createLinearGradient(0, H4 * 0.83, 0, H4 * 0.96);
  dg.addColorStop(0, "rgba(0,0,0,0)");
  dg.addColorStop(1, "rgba(0,0,0,1)");
  tk.fillStyle = dg;
  tk.fillRect(0, 0, W4, H4);
  g.drawImage(T, 0, 0);
  if (!HAL2)
    HAL2 = mk5(256, 144);
  const hk = HAL2.getContext("2d");
  hk.globalCompositeOperation = "source-over";
  hk.clearRect(0, 0, 256, 144);
  hk.filter = "brightness(0.95) contrast(4.5) saturate(0.6) blur(5px)";
  hk.drawImage(out, 0, 0, 256, 144);
  hk.filter = "none";
  hk.globalCompositeOperation = "multiply";
  hk.fillStyle = "rgb(255,196,120)";
  hk.fillRect(0, 0, 256, 144);
  g.save();
  g.globalCompositeOperation = "screen";
  g.globalAlpha = 0.1;
  g.drawImage(HAL2, 0, 0, W4, H4);
  g.restore();
  if (!GRAIN2) {
    GRAIN2 = mk5(W4 + 64, H4 + 64);
    const gk = GRAIN2.getContext("2d"), id = gk.createImageData(GRAIN2.width, GRAIN2.height), r = rng4(2468);
    for (let i = 0;i < id.data.length; i += 4) {
      const v = 128 + (r() + r() + r() - 1.5) * 90;
      id.data[i] = id.data[i + 1] = id.data[i + 2] = v;
      id.data[i + 3] = 255;
    }
    gk.putImageData(id, 0, 0);
  }
  const fr = Math.floor(t * 12), ox = -(fr * 37 % 64), oy = -(fr * 23 % 64);
  g.save();
  g.globalCompositeOperation = "overlay";
  g.globalAlpha = 0.07;
  g.drawImage(GRAIN2, ox, oy);
  g.restore();
}
function composite(out, S, p, t) {
  const g = out.getContext("2d");
  PAL = S.pal;
  const D = PAL.deep;
  g.clearRect(0, 0, W4, H4);
  const M = S.set;
  g.save();
  if (M) {
    const z = 1 + 0.045 * p;
    g.translate(W4 * 0.5, H4 * 0.58);
    g.scale(z, z);
    g.translate(-W4 * 0.5, -H4 * 0.58);
  }
  g.drawImage(S.sky, -PAN3 * 0.03 * p, 0);
  if (!D)
    g.drawImage(S.clouds, -40 + t * 8 - PAN3 * 0.05 * p, 0);
  if (M)
    g.drawImage(M.hills, -PAN3 * 0.05 * p, 0);
  const canopyAt = (i, par, amp) => {
    drawWarped(g, S.canopy[i], -PAN3 * par * p - 40, -8, 1, 1, amp, t, 1.7 + i, () => 0);
  };
  for (const l of S.statics)
    g.drawImage(l.c, -PAN3 * l.par * p, 0);
  if (M)
    drawPoles(g, p, t, (x) => wind2(x, t));
  g.drawImage(S.mid.back, -PAN3 * 0.36 * p, 0);
  if (M)
    layerBuf(g, (b) => drawTrees(b, S.mid.trees, t, p), (B) => lightWrap2(B, 0.55));
  else
    drawTrees(g, S.mid.trees, t, p);
  drawTrees(g, S.mid.bushes, t, p);
  g.drawImage(S.mid.front, -PAN3 * 0.36 * p, 0);
  if (M) {
    drawTreeShadows(g, S.mid.trees, M.tsh, t, p, 0.45);
    drawPath(g, p, 0, 576);
    drawFence(g, p, 0, 576, t, (x) => wind2(x, t));
  }
  drawBlades2(g, S.mid.blades, t, p);
  flyingLeaves(g, t, p, "far");
  g.drawImage(S.near.back, -PAN3 * 0.62 * p, 0);
  if (M)
    layerBuf(g, (b) => drawTrees(b, S.near.trees, t, p), (B) => {
      coreShade2(B, S.near.trees, 0.62, p, 0.2);
      rimLight2(g, B, 1.6, 0.55, p);
    });
  else
    drawTrees(g, S.near.trees, t, p);
  drawTrees(g, S.near.bushes, t, p);
  g.drawImage(S.near.front, -PAN3 * 0.62 * p, 0);
  if (M) {
    drawPath(g, p, 576, 999);
    drawTreeShadows(g, S.near.trees, M.tsh, t, p, 0.6);
    drawFence(g, p, 576, 999, t, (x) => wind2(x, t));
  }
  if (D)
    canopyAt(0, 0.75, 5);
  g.save();
  g.globalCompositeOperation = "screen";
  const k = 0.5 + 0.5 * Math.sin(t * 0.8), shim = 0.82 + 0.18 * noise13(t * 1.3), sxo = -PAN3 * 0.05 * p + 7 * Math.sin(t * 0.33);
  g.globalAlpha = (0.55 + 0.25 * k) * shim;
  g.drawImage(S.shafts[0], sxo, 0);
  g.globalAlpha = (0.55 + 0.25 * (1 - k)) * shim;
  g.drawImage(S.shafts[1], sxo, 0);
  g.restore();
  if (D)
    motes2(g, t, p);
  else
    motes2(g, t, p, 46, 0.7);
  drawBlades2(g, S.near.blades, t, p);
  if (M)
    layerBuf(g, (b) => drawTrees(b, S.hero, t, p), (B) => {
      coreShade2(B, S.hero, 1, p, 0.3);
      rimLight2(g, B, 2.4, 0.65, p);
    });
  else
    drawTrees(g, S.hero, t, p);
  if (D)
    canopyAt(1, 1.25, 9);
  flyingLeaves(g, t, p, "near");
  if (M)
    drawCloudShadows(g, M.csh, p, t);
  if (!FGC) {
    FGC = document.createElement("canvas");
    FGC.width = W4;
    FGC.height = H4;
  }
  const fg = FGC.getContext("2d");
  fg.clearRect(0, 0, W4, H4);
  drawBlades2(fg, S.fg, t, p);
  g.save();
  g.filter = "blur(3.5px)";
  g.drawImage(FGC, 0, 0);
  g.restore();
  flyingLeaves(g, t, p, "hero");
  g.restore();
  g.save();
  g.globalCompositeOperation = "screen";
  const sx = SUN3.x - PAN3 * 0.03 * p, sg = g.createRadialGradient(sx, SUN3.y, 0, sx, SUN3.y, 360);
  sg.addColorStop(0, `rgba(255,244,205,${D ? 0.6 : 0.4})`);
  sg.addColorStop(1, "rgba(255,244,205,0)");
  g.fillStyle = sg;
  g.fillRect(0, 0, W4, H4);
  g.restore();
  if (!BLM2) {
    BLM2 = document.createElement("canvas");
    BLM2.width = 320;
    BLM2.height = 180;
  }
  const bg = BLM2.getContext("2d");
  bg.clearRect(0, 0, 320, 180);
  bg.filter = "brightness(1.05) contrast(2.2) blur(5px)";
  bg.drawImage(out, 0, 0, 320, 180);
  bg.filter = "none";
  g.save();
  g.globalCompositeOperation = "screen";
  g.globalAlpha = D ? 0.3 : 0.22;
  g.drawImage(BLM2, 0, 0, W4, H4);
  g.restore();
  if (D) {
    g.save();
    g.globalCompositeOperation = "multiply";
    const dk = g.createRadialGradient(SUN3.x - PAN3 * 0.03 * p, 160, 120, SUN3.x, 300, 1100);
    dk.addColorStop(0, "rgb(255,255,255)");
    dk.addColorStop(1, "rgb(120,140,150)");
    g.fillStyle = dk;
    g.fillRect(0, 0, W4, H4);
    const lo = g.createLinearGradient(0, 470, 0, H4);
    lo.addColorStop(0, "rgb(255,255,255)");
    lo.addColorStop(1, "rgb(130,150,145)");
    g.fillStyle = lo;
    g.fillRect(0, 470, W4, H4 - 470);
    g.restore();
  }
  if (M) {
    g.save();
    g.globalCompositeOperation = "screen";
    g.fillStyle = "rgba(22,38,78,0.18)";
    g.fillRect(0, 0, W4, H4);
    g.globalCompositeOperation = "soft-light";
    g.fillStyle = "rgba(255,214,140,0.22)";
    g.fillRect(0, 0, W4, H4);
    g.restore();
  }
  if (M)
    postPass(g, out, t);
  const lt = g.createLinearGradient(0, 0, W4, H4);
  lt.addColorStop(0, "rgba(255,226,160,0.10)");
  lt.addColorStop(1, "rgba(40,70,110,0.10)");
  g.fillStyle = lt;
  g.fillRect(0, 0, W4, H4);
  const v = g.createRadialGradient(W4 / 2, H4 * 0.5, H4 * 0.42, W4 / 2, H4 * 0.5, H4 * 1.05);
  v.addColorStop(0, "rgba(15,30,30,0)");
  v.addColorStop(1, `rgba(8,20,18,${D ? 0.55 : 0.32})`);
  g.fillStyle = v;
  g.fillRect(0, 0, W4, H4);
}

// ../.gemini/antigravity-ide/brain/0e8f8337-86ec-4ecb-b992-4a52b94201f8/scratch/codeframes-anime-scenes/anime_bundle_entry.ts
var ANIME_PRESETS = ["hillside", "meadow", "deep", "sunset", "autumn", "twilight"];
var _activeKind = "";
var _activeScene = null;
var _buf = null;
var _lastKey = "";
function freeCanvases(obj, seen = new Set) {
  if (!obj || typeof obj !== "object" || seen.has(obj))
    return;
  seen.add(obj);
  if (typeof HTMLCanvasElement !== "undefined" && obj instanceof HTMLCanvasElement) {
    obj.width = 0;
    obj.height = 0;
    return;
  }
  if (Array.isArray(obj)) {
    for (const item of obj)
      freeCanvases(item, seen);
    return;
  }
  for (const v of Object.values(obj))
    freeCanvases(v, seen);
}
function withCpuCanvas(fn) {
  const proto = HTMLCanvasElement.prototype;
  const orig = proto.getContext;
  proto.getContext = function(type, opts) {
    if (type === "2d")
      return orig.call(this, type, { ...opts || {}, willReadFrequently: true });
    return orig.call(this, type, opts);
  };
  try {
    return fn();
  } finally {
    proto.getContext = orig;
  }
}
function ensureScene(kind) {
  if (_activeKind === kind && _activeScene && _buf) {
    return { scene: _activeScene, buf: _buf };
  }
  if (_activeScene)
    freeCanvases(_activeScene);
  _activeScene = null;
  _lastKey = "";
  if (!_buf)
    _buf = document.createElement("canvas");
  return withCpuCanvas(() => {
    if (kind === "hill") {
      _buf.width = 1920;
      _buf.height = 1080;
      _activeScene = paintHillside();
    } else {
      _buf.width = 1280;
      _buf.height = 720;
      _activeScene = paintForest(kind);
    }
    _activeKind = kind;
    return { scene: _activeScene, buf: _buf };
  });
}
function applyAtmosphereGrade(ctx, W, H, preset) {
  if (preset === "sunset") {
    ctx.save();
    ctx.globalCompositeOperation = "soft-light";
    const g = ctx.createLinearGradient(0, 0, 0, H);
    g.addColorStop(0, "rgba(130, 58, 168, 0.55)");
    g.addColorStop(0.45, "rgba(255, 130, 55, 0.65)");
    g.addColorStop(1, "rgba(255, 190, 95, 0.35)");
    ctx.fillStyle = g;
    ctx.fillRect(0, 0, W, H);
    ctx.globalCompositeOperation = "screen";
    const sg = ctx.createRadialGradient(W * 0.28, H * 0.22, 0, W * 0.28, H * 0.22, Math.max(W, H) * 0.65);
    sg.addColorStop(0, "rgba(255, 200, 115, 0.45)");
    sg.addColorStop(1, "rgba(255, 130, 60, 0)");
    ctx.fillStyle = sg;
    ctx.fillRect(0, 0, W, H);
    ctx.restore();
  } else if (preset === "autumn") {
    ctx.save();
    ctx.globalCompositeOperation = "soft-light";
    ctx.fillStyle = "rgba(235, 125, 42, 0.50)";
    ctx.fillRect(0, 0, W, H);
    ctx.globalCompositeOperation = "color";
    ctx.globalAlpha = 0.28;
    ctx.fillStyle = "#e06d24";
    ctx.fillRect(0, 0, W, H);
    ctx.restore();
  } else if (preset === "twilight") {
    ctx.save();
    ctx.globalCompositeOperation = "multiply";
    const g = ctx.createLinearGradient(0, 0, 0, H);
    g.addColorStop(0, "rgba(38, 46, 126, 0.78)");
    g.addColorStop(0.55, "rgba(104, 72, 155, 0.62)");
    g.addColorStop(1, "rgba(30, 42, 76, 0.72)");
    ctx.fillStyle = g;
    ctx.fillRect(0, 0, W, H);
    ctx.globalCompositeOperation = "screen";
    const hg = ctx.createLinearGradient(0, H * 0.32, 0, H * 0.66);
    hg.addColorStop(0, "rgba(255, 120, 165, 0)");
    hg.addColorStop(0.5, "rgba(255, 130, 160, 0.38)");
    hg.addColorStop(1, "rgba(255, 120, 165, 0)");
    ctx.fillStyle = hg;
    ctx.fillRect(0, 0, W, H);
    ctx.restore();
  }
}
function renderAnimeBackdrop(presetIn, ctx, outW, outH, t, camPan = 0, camZoom = 1) {
  const opts = typeof presetIn === "string" ? { preset: presetIn } : presetIn || {};
  const preset = ANIME_PRESETS.includes(opts.preset || "") ? opts.preset : "hillside";
  const tt = t * (opts.speed ?? 1) % 24;
  const tQuant = Math.floor(tt * 15) / 15;
  const kind = preset === "deep" ? "deep" : preset === "meadow" || preset === "twilight" ? "meadow" : "hill";
  const { scene, buf } = ensureScene(kind);
  const pQuant = Math.round(Math.max(0, Math.min(1, 0.5 + camPan * 0.25 + Math.sin(tQuant * 0.25) * 0.12)) * 40) / 40;
  const key = `${kind}:${tQuant.toFixed(3)}:${kind === "hill" ? 0 : pQuant.toFixed(2)}`;
  if (key !== _lastKey) {
    withCpuCanvas(() => {
      if (kind === "hill") {
        compositeHill(buf, scene, tQuant, { ...HILL_DEFAULT, band: false, post: false, grain: false });
      } else {
        composite(buf, scene, pQuant, tQuant);
      }
    });
    _lastKey = key;
  }
  const { width: sw, height: sh } = buf;
  const baseScale = Math.max(outW / sw, outH / sh) * Math.max(1, Math.min(1.42, (opts.zoom ?? 1) * camZoom));
  const dw = sw * baseScale;
  const dh = sh * baseScale;
  const maxShiftX = Math.max(0, (dw - outW) * 0.45);
  const panShift = Math.max(-maxShiftX, Math.min(maxShiftX, (camPan + (opts.pan || 0)) * 55));
  const dx = (outW - dw) * 0.5 - panShift;
  const dy = (outH - dh) * 0.54;
  ctx.save();
  ctx.globalCompositeOperation = "source-over";
  ctx.globalAlpha = 1;
  ctx.drawImage(buf, dx, dy, dw, dh);
  applyAtmosphereGrade(ctx, outW, outH, preset);
  ctx.restore();
}
export {
  ANIME_PRESETS,
  SPECIES,
  SPECIES_IDS,
  buildTree,
  renderAnimeBackdrop
};
