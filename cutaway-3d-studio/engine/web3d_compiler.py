"""Tier-2 Universal Android / Mobile / Zero-Blender Web3D Compiler (Three.js PBR).

Compiles the EXACT SAME `film.json` blueprint into a self-contained HTML5
Three.js PBR player that:
  1. Runs smoothly at 30-60fps live on Android phones, AntiGem chat (`html_app`),
     and desktop browsers with zero installs.
  2. Exposes the deterministic `window.renderAt(t)` / `window.TOTAL` / `window.ready`
     contract so headless Chromium or `motlab video` can export crisp offline MP4s
     even when Blender is not installed.
"""

from __future__ import annotations
import json
import os
import sys
from typing import Any, Dict

SCRIPT_DIR = os.path.dirname(os.path.abspath(__file__))
if SCRIPT_DIR not in sys.path:
    sys.path.insert(0, SCRIPT_DIR)

from cutaway_carver import carve_cutaway_section, carve_top_surface_strips


HTML_TEMPLATE = r"""<!DOCTYPE html>
<html lang="en">
<head>
<meta charset="utf-8" />
<meta name="viewport" content="width=device-width,initial-scale=1,maximum-scale=1,user-scalable=no" />
<title>__TITLE__ — Cutaway 3D Studio</title>
<style>
  * { box-sizing: border-box; margin: 0; padding: 0; -webkit-tap-highlight-color: transparent; }
  html, body {
    width: 100%; height: 100%; overflow: hidden; background: #0d1016;
    font-family: -apple-system, BlinkMacSystemFont, "Segoe UI", Roboto, sans-serif;
    display: flex; align-items: center; justify-content: center;
  }
  #stage {
    position: relative;
    height: min(100vh, 177.777vw);
    width: min(100vw, 56.25vh);
    background: #141923;
    overflow: hidden;
    box-shadow: 0 20px 60px rgba(0,0,0,0.65);
    border-radius: 14px;
  }
  body.headless #stage {
    width: 100vw; height: 100vh; border-radius: 0; box-shadow: none;
  }
  canvas#c { position: absolute; inset: 0; width: 100%; height: 100%; display: block; }
  canvas#hud { position: absolute; inset: 0; width: 100%; height: 100%; pointer-events: none; }
  #ui {
    position: absolute; left: 10px; right: 10px; bottom: 10px;
    background: rgba(14, 18, 26, 0.78); backdrop-filter: blur(10px);
    -webkit-backdrop-filter: blur(10px);
    border: 1px solid rgba(255,255,255,0.14);
    border-radius: 14px; padding: 10px 12px; color: #f3f6fb;
    display: flex; flex-direction: column; gap: 8px;
    transition: opacity 0.25s ease;
  }
  body.headless #ui, body.headless #badge { display: none !important; }
  #badge {
    position: absolute; top: 10px; left: 10px; right: 10px;
    display: flex; justify-content: space-between; align-items: center;
    pointer-events: none;
  }
  .pill {
    background: rgba(14,18,26,0.68); color: #eef3fa; font-size: 11px; font-weight: 600;
    padding: 5px 10px; border-radius: 999px; border: 1px solid rgba(255,255,255,0.15);
    letter-spacing: 0.02em;
  }
  .row { display: flex; align-items: center; gap: 8px; }
  button {
    background: rgba(255,255,255,0.12); color: #fff; border: 1px solid rgba(255,255,255,0.18);
    border-radius: 9px; padding: 6px 11px; font-size: 12px; font-weight: 600; cursor: pointer;
  }
  button.primary { background: #e89b32; border-color: #f3b558; color: #14120e; }
  input[type=range] { flex: 1; accent-color: #f0a83c; height: 6px; }
  #timeLbl { font-size: 11px; font-variant-numeric: tabular-nums; opacity: 0.85; min-width: 68px; text-align: right; }
</style>
</head>
<body>
<div id="stage">
  <canvas id="c"></canvas>
  <canvas id="hud"></canvas>
  <div id="badge">
    <span class="pill">__TITLE__</span>
    <span class="pill" id="fpsPill">3D WebGL • Mobile Ready</span>
  </div>
  <div id="ui">
    <div class="row">
      <button id="btnPlay" class="primary">Pause</button>
      <input id="scrub" type="range" min="1" max="__TOTAL_FRAMES__" value="1" step="1" />
      <span id="timeLbl">0.0s / __DUR__s</span>
    </div>
    <div class="row" style="justify-content:space-between;">
      <div class="row">
        <button id="btnSlow">0.75x</button>
        <button id="btnNorm" class="primary">1.0x</button>
        <button id="btnRestart">Restart</button>
      </div>
      <span style="font-size:11px;opacity:0.75;">One-Take Seamless Loop</span>
    </div>
  </div>
</div>

<script type="module">
import * as THREE from 'https://cdn.jsdelivr.net/npm/three@0.170.0/build/three.module.js';

const FILM = __FILM_JSON__;
const FPS = FILM.meta.fps || 30;
const TOTAL_FRAMES = FILM.meta.total_frames || 360;
const TOTAL_SEC = TOTAL_FRAMES / FPS;

const params = new URLSearchParams(location.search);
const IS_HEADLESS = params.get('headless') === '1' || params.has('scale');
if (IS_HEADLESS) document.body.classList.add('headless');
const IS_MOBILE = /Android|iPhone|iPad|Mobile/i.test(navigator.userAgent);

// Coordinate bridge: Blender right-handed Z-up (x, y, z) -> Three.js Y-up (x, z, -y)
const b2t = (p) => new THREE.Vector3(p[0], p[2], -p[1]);
const smoothstep = (t) => { t = Math.max(0, Math.min(1, t)); return t * t * (3 - 2 * t); };
const smootherstep = (t) => { t = Math.max(0, Math.min(1, t)); return t * t * t * (t * (t * 6 - 15) + 10); };
const lerp = (a, b, t) => a + (b - a) * t;

const canvas = document.getElementById('c');
const hud = document.getElementById('hud');
const hctx = hud.getContext('2d');
const stage = document.getElementById('stage');

const renderer = new THREE.WebGLRenderer({ canvas, antialias: !IS_MOBILE, preserveDrawingBuffer: IS_HEADLESS, powerPreference: 'high-performance' });
renderer.toneMapping = THREE.ACESFilmicToneMapping;
renderer.toneMappingExposure = 1.02;
renderer.shadowMap.enabled = true;
renderer.shadowMap.type = THREE.PCFSoftShadowMap;
renderer.outputColorSpace = THREE.SRGBColorSpace;

const scene = new THREE.Scene();

const fovV = (FILM.camera && FILM.camera.fov_vertical_deg) || 50;
const camera = new THREE.PerspectiveCamera(fovV, 9 / 16, 0.1, 250);

function resize() {
  const r = stage.getBoundingClientRect();
  const w = Math.max(180, Math.round(r.width));
  const h = Math.max(320, Math.round(r.height));
  const scaleParam = parseFloat(params.get('scale') || '0');
  const dpr = scaleParam > 0 ? scaleParam : Math.min(window.devicePixelRatio || 1, IS_MOBILE ? 1.75 : 2.0);
  renderer.setPixelRatio(dpr);
  renderer.setSize(w, h, false);
  hud.width = Math.round(w * dpr);
  hud.height = Math.round(h * dpr);
  camera.aspect = w / h;
  camera.updateProjectionMatrix();
}
resize();
window.addEventListener('resize', resize);

// --- Procedural Canvas Textures (zero external image assets needed!) ---
function makeNoiseTex(c1, c2, stretchY = 1.0, lowerCol = null) {
  const cv = document.createElement('canvas');
  cv.width = 256; cv.height = 256;
  const ctx = cv.getContext('2d');
  const g = ctx.createLinearGradient(0, 0, 0, 256);
  g.addColorStop(0, c1);
  g.addColorStop(0.75, c2);
  g.addColorStop(1, lowerCol || c2);
  ctx.fillStyle = g;
  ctx.fillRect(0, 0, 256, 256);
  for (let i = 0; i < 420; i++) {
    ctx.fillStyle = i % 2 === 0 ? 'rgba(0,0,0,0.065)' : 'rgba(255,255,255,0.045)';
    const x = (Math.sin(i * 12.9898) * 43758.5453) % 1;
    const y = (Math.sin(i * 78.233) * 43758.5453) % 1;
    const w = 4 + (i % 10);
    const h = (6 + (i % 24)) * stretchY;
    ctx.fillRect(Math.abs(x) * 256, Math.abs(y) * 256, w, h);
  }
  const tex = new THREE.CanvasTexture(cv);
  tex.wrapS = tex.wrapT = THREE.RepeatWrapping;
  tex.colorSpace = THREE.SRGBColorSpace;
  return tex;
}

function makeBrickTex(c1 = '#b54826', c2 = '#8c3a22', mortar = '#8e8679') {
  const cv = document.createElement('canvas');
  cv.width = 256; cv.height = 256;
  const ctx = cv.getContext('2d');
  ctx.fillStyle = mortar;
  ctx.fillRect(0, 0, 256, 256);
  const rows = 8, cols = 4;
  const rh = 256 / rows, cw = 256 / cols;
  for (let r = 0; r < rows; r++) {
    const off = (r % 2) * (cw * 0.5);
    for (let c = -1; c <= cols; c++) {
      ctx.fillStyle = ((r * 7 + c * 3) & 1) ? c1 : c2;
      ctx.fillRect(c * cw + off + 3, r * rh + 3, cw - 6, rh - 6);
    }
  }
  const tex = new THREE.CanvasTexture(cv);
  tex.wrapS = tex.wrapT = THREE.RepeatWrapping;
  tex.repeat.set(2.5, 2.0);
  tex.colorSpace = THREE.SRGBColorSpace;
  return tex;
}

function makeSkyTex(top, mid, hor) {
  const cv = document.createElement('canvas');
  cv.width = 32; cv.height = 256;
  const ctx = cv.getContext('2d');
  const g = ctx.createLinearGradient(0, 0, 0, 256);
  g.addColorStop(0.0, top);
  g.addColorStop(0.45, mid);
  g.addColorStop(0.72, hor);
  g.addColorStop(1.0, hor);
  ctx.fillStyle = g;
  ctx.fillRect(0, 0, 32, 256);
  const tex = new THREE.CanvasTexture(cv);
  tex.colorSpace = THREE.SRGBColorSpace;
  return tex;
}

const WSPEC = FILM.world;
const skyTexDay = makeSkyTex(WSPEC.sky_top || '#355485', WSPEC.sky_mid || '#5e85bc', WSPEC.sky_horizon || '#a4bad2');
scene.background = skyTexDay;

// --- Materials Palette ---
const PALETTE = {
  red_clay: new THREE.MeshStandardMaterial({ map: makeNoiseTex('#9b4e2b', '#75381f', 2.6, '#503d34'), roughness: 0.94, metalness: 0.02 }),
  ochre_soil: new THREE.MeshStandardMaterial({ map: makeNoiseTex('#a67546', '#774416', 2.4), roughness: 0.94 }),
  desert_sand: new THREE.MeshStandardMaterial({ map: makeNoiseTex('#b69564', '#927348', 1.4), roughness: 0.92 }),
  arctic_ice: new THREE.MeshStandardMaterial({ map: makeNoiseTex('#c7dce8', '#8ab2c9', 1.5), roughness: 0.35 }),
  ocean_water_section: new THREE.MeshStandardMaterial({ color: '#286d99', transparent: true, opacity: 0.56, roughness: 0.14, depthWrite: false }),
  seafloor_sand: new THREE.MeshStandardMaterial({ map: makeNoiseTex('#8c7a5b', '#6b5d44', 1.2), roughness: 0.94 }),
  rock: new THREE.MeshStandardMaterial({ map: makeNoiseTex('#66625f', '#474340', 1.8), roughness: 0.94 }),
  mars_regolith: new THREE.MeshStandardMaterial({ map: makeNoiseTex('#b15334', '#813520', 2.0), roughness: 0.94 }),
  topsoil: new THREE.MeshStandardMaterial({ color: '#472714', roughness: 0.96 }),
  grass: new THREE.MeshStandardMaterial({ color: '#6f802c', roughness: 0.92 }),
  far_grass: new THREE.MeshStandardMaterial({ color: '#7c8b3f', roughness: 0.95 }),
  far_hill: new THREE.MeshStandardMaterial({ color: '#b4bec2', roughness: 0.98 }),
  spruce: new THREE.MeshStandardMaterial({ color: '#144225', roughness: 0.90, flatShading: true }),
  spruce_var: new THREE.MeshStandardMaterial({ color: '#1d522e', roughness: 0.90, flatShading: true }),
  bush: new THREE.MeshStandardMaterial({ color: '#2b5e30', roughness: 0.92 }),
  trunk: new THREE.MeshStandardMaterial({ color: '#5c402c', roughness: 0.94 }),
  pebble: new THREE.MeshStandardMaterial({ color: '#6d5e52', roughness: 0.92 }),
  root: new THREE.MeshStandardMaterial({ color: '#5b3b24', roughness: 0.94 }),
  coral_orange: new THREE.MeshStandardMaterial({ color: '#d66842', roughness: 0.85 }),
  coral_teal: new THREE.MeshStandardMaterial({ color: '#3b9288', roughness: 0.85 }),
  kelp: new THREE.MeshStandardMaterial({ color: '#2c6840', roughness: 0.88 }),
  snow: new THREE.MeshStandardMaterial({ color: '#dee2e8', roughness: 0.82 }),
  brick: new THREE.MeshStandardMaterial({ map: makeBrickTex(), roughness: 0.90 }),
  stone_brick: new THREE.MeshStandardMaterial({ map: makeBrickTex('#8a8277', '#6f685f', '#534e47'), roughness: 0.92 }),
  concrete: new THREE.MeshStandardMaterial({ map: makeNoiseTex('#9b9b96', '#858580', 1.0), roughness: 0.90 }),
  plank: new THREE.MeshStandardMaterial({ color: '#d69e62', roughness: 0.84 }),
  timber: new THREE.MeshStandardMaterial({ color: '#8d6844', roughness: 0.88 }),
  gravel: new THREE.MeshStandardMaterial({ color: '#78746d', roughness: 0.95 }),
  steel: new THREE.MeshStandardMaterial({ color: '#adb6bf', roughness: 0.32, metalness: 0.78 }),
  hull_yellow: new THREE.MeshStandardMaterial({ color: '#d9a22b', roughness: 0.42, metalness: 0.18 }),
  hull_navy: new THREE.MeshStandardMaterial({ color: '#2d3c4e', roughness: 0.46, metalness: 0.25 }),
  hull_interior: new THREE.MeshStandardMaterial({ color: '#cdd1d6', roughness: 0.78 }),
  brass: new THREE.MeshStandardMaterial({ color: '#c99a44', roughness: 0.28, metalness: 0.85 }),
  copper: new THREE.MeshStandardMaterial({ color: '#b86843', roughness: 0.30, metalness: 0.82 }),
  charcoal: new THREE.MeshStandardMaterial({ color: '#2f3134', roughness: 0.72 }),
  glass: new THREE.MeshStandardMaterial({ color: '#b7d8ea', transparent: true, opacity: 0.35, roughness: 0.08 }),
  water: new THREE.MeshStandardMaterial({ color: '#4c869f', transparent: true, opacity: 0.66, roughness: 0.12 }),
  water_top: new THREE.MeshStandardMaterial({ color: '#87b5c9', roughness: 0.18 }),
  bulb_emit: new THREE.MeshStandardMaterial({ color: '#fff6e5', emissive: '#fff2d2', emissiveIntensity: 2.0 }),
  console_cyan: new THREE.MeshStandardMaterial({ color: '#6ee7f5', emissive: '#3cd8ec', emissiveIntensity: 1.4 }),
  console_amber: new THREE.MeshStandardMaterial({ color: '#ffbe55', emissive: '#ffaa2c', emissiveIntensity: 1.4 }),
  fire_core: new THREE.MeshStandardMaterial({ color: '#fff4e2', emissive: '#fff4e2', emissiveIntensity: 2.6 }),
  fire_halo: new THREE.MeshStandardMaterial({ color: '#ffba6e', emissive: '#ff9c3b', emissiveIntensity: 1.4 }),
  naming_cream: new THREE.MeshStandardMaterial({ color: '#fcc99c', emissive: '#fcc99c', emissiveIntensity: 0.55, roughness: 0.45 }),
  naming_gold: new THREE.MeshStandardMaterial({ color: '#f8d257', emissive: '#f8d257', emissiveIntensity: 0.55, roughness: 0.45 }),
  arrow_water: new THREE.MeshStandardMaterial({ color: '#77abd2', roughness: 0.60 }),
  arrow_air: new THREE.MeshStandardMaterial({ color: '#cde1f2', roughness: 0.60 }),
  arrow_heat: new THREE.MeshStandardMaterial({ color: '#f9d2ab', roughness: 0.60 }),
  arrow_lift: new THREE.MeshStandardMaterial({ color: '#ecd4a4', roughness: 0.60 }),
  skin: new THREE.MeshStandardMaterial({ color: '#cfa07e', roughness: 0.78 }),
  skin_dark: new THREE.MeshStandardMaterial({ color: '#8c5640', roughness: 0.78 }),
  shirt_cream: new THREE.MeshStandardMaterial({ color: '#dcd8d0', roughness: 0.86 }),
  shirt_navy: new THREE.MeshStandardMaterial({ color: '#253e68', roughness: 0.86 }),
  shirt_orange: new THREE.MeshStandardMaterial({ color: '#cc5d2a', roughness: 0.82 }),
  trousers_slate: new THREE.MeshStandardMaterial({ color: '#5d6773', roughness: 0.88 }),
  boots: new THREE.MeshStandardMaterial({ color: '#473324', roughness: 0.45 }),
  hair_brown: new THREE.MeshStandardMaterial({ color: '#2e2018', roughness: 0.86 }),
  leather: new THREE.MeshStandardMaterial({ color: '#553622', roughness: 0.58 }),
  hat_ochre: new THREE.MeshStandardMaterial({ color: '#d9a238', roughness: 0.45 }),
  tool_wood: new THREE.MeshStandardMaterial({ color: '#b58958', roughness: 0.78 }),
  olive: new THREE.MeshStandardMaterial({ color: '#556844', roughness: 0.92 }),
  red_accent: new THREE.MeshStandardMaterial({ color: '#b83b2b', roughness: 0.48 }),
  yellow_accent: new THREE.MeshStandardMaterial({ color: '#d8ab38', roughness: 0.48 }),
  blue_accent: new THREE.MeshStandardMaterial({ color: '#386e9c', roughness: 0.48 }),
  fox_orange: new THREE.MeshStandardMaterial({ color: '#c95b26', roughness: 0.86 }),
  white_soft: new THREE.MeshStandardMaterial({ color: '#e4e2dc', roughness: 0.85 }),
};
if (FILM.materials) {
  for (const [k, s] of Object.entries(FILM.materials)) {
    PALETTE[k] = new THREE.MeshStandardMaterial({
      color: s.color || '#888888',
      roughness: s.roughness ?? 0.88,
      metalness: s.kind === 'metal' ? (s.metallic ?? 0.82) : 0.04,
      transparent: s.kind === 'translucent',
      opacity: s.kind === 'translucent' ? (s.alpha ?? 0.65) : 1.0,
      emissive: s.kind === 'emissive' ? (s.color || '#ffffff') : '#000000',
      emissiveIntensity: s.kind === 'emissive' ? 1.6 : 0,
    });
  }
}
const getMat = (name) => PALETTE[name] || PALETTE.concrete;

// --- ONE SUN (screen-left 32 deg, 33 deg elevation) + cool sky fill (§9) ---
const hemi = new THREE.HemisphereLight('#b5d0eb', '#6a5748', 0.85);
scene.add(hemi);
const sun = new THREE.DirectionalLight(WSPEC.sun_color || '#fff6e8', 2.15);
const az = ((WSPEC.sun_azimuth_deg ?? 32) * Math.PI) / 180;
const el = ((WSPEC.sun_elevation_deg ?? 33) * Math.PI) / 180;
sun.position.set(-Math.sin(az) * Math.cos(el) * 24, Math.sin(el) * 24, Math.cos(az) * Math.cos(el) * 24);
sun.castShadow = true;
const shSize = IS_MOBILE ? 1024 : 2048;
sun.shadow.mapSize.set(shSize, shSize);
sun.shadow.camera.near = 2; sun.shadow.camera.far = 65;
sun.shadow.camera.left = -14; sun.shadow.camera.right = 14;
sun.shadow.camera.top = 14; sun.shadow.camera.bottom = -14;
sun.shadow.bias = -0.0005;
scene.add(sun);

// --- Geometry helpers ---
const animUpdaters = [];
function addMesh(geo, mat, pos, rotDeg = [0, 0, 0], parent = scene, cast = true) {
  const m = new THREE.Mesh(geo, mat);
  m.position.copy(b2t(pos));
  // Convert Blender Euler (rx, ry, rz) to Three.js approximately for orthogonal / hinge tilts
  m.rotation.set(rotDeg[0] * Math.PI / 180, rotDeg[2] * Math.PI / 180, -rotDeg[1] * Math.PI / 180);
  m.castShadow = cast && !mat.transparent;
  m.receiveShadow = true;
  parent.add(m);
  return m;
}
function addBox(center, size, mat, rotDeg = [0, 0, 0], pivot = 'center', parent = scene) {
  const g = new THREE.BoxGeometry(size[0], size[2], size[1]);
  if (pivot === 'bottom') g.translate(0, size[2] * 0.5, 0);
  else if (pivot === 'top') g.translate(0, -size[2] * 0.5, 0);
  else if (pivot === 'left') g.translate(size[0] * 0.5, 0, 0);
  return addMesh(g, mat, center, rotDeg, parent);
}
function addCyl(center, r1, depth, mat, verts = 16, rotDeg = [0, 0, 0], r2 = null, pivot = 'center', parent = scene) {
  const g = new THREE.CylinderGeometry(r2 ?? r1, r1, depth, verts);
  if (pivot === 'bottom') g.translate(0, depth * 0.5, 0);
  else if (pivot === 'top') g.translate(0, -depth * 0.5, 0);
  return addMesh(g, mat, center, rotDeg, parent);
}
function addSph(center, r, mat, scale = [1, 1, 1], parent = scene) {
  const g = new THREE.SphereGeometry(r, 14, 10);
  g.scale(scale[0], scale[2], scale[1]);
  return addMesh(g, mat, center, [0, 0, 0], parent);
}

function registerAnim(obj, spec) {
  if (!spec) return;
  const kind = spec.kind;
  const f0 = spec.start || 1;
  const dur = Math.max(2, spec.duration || 16);
  const basePos = obj.position.clone();

  if (kind === 'drop') {
    const dh = spec.drop_height ?? 2.6;
    const sink = spec.sink_frac ?? 0.012;
    animUpdaters.push((f) => {
      if (f < f0) { obj.visible = false; return; }
      obj.visible = true;
      if (f <= f0 + dur) {
        const u = smoothstep((f - f0) / dur);
        obj.position.set(basePos.x, lerp(basePos.y + dh, basePos.y - dh * sink, u), basePos.z);
      } else if (f <= f0 + dur + 5) {
        const u = smoothstep((f - (f0 + dur)) / 5);
        obj.position.set(basePos.x, lerp(basePos.y - dh * sink, basePos.y, u), basePos.z);
      } else {
        obj.position.copy(basePos);
      }
    });
  } else if (kind === 'pop') {
    const pk = spec.peak ?? 1.14, up = spec.up_frames ?? 7, st = spec.settle_frames ?? 5;
    const hf = spec.hide_frame || null;
    animUpdaters.push((f) => {
      if (f < f0 || (hf && f >= hf + 5)) { obj.visible = false; return; }
      obj.visible = true;
      let s = 1;
      if (f <= f0 + up) s = lerp(0.01, pk, smoothstep((f - f0) / up));
      else if (f <= f0 + up + st) s = lerp(pk, 1.0, smoothstep((f - f0 - up) / st));
      else if (hf && f >= hf) s = lerp(1.0, 0.01, (f - hf) / 5);
      obj.scale.setScalar(s);
    });
  } else if (kind === 'extrude_z') {
    animUpdaters.push((f) => {
      if (f < f0) { obj.visible = false; return; }
      obj.visible = true;
      obj.scale.set(1, Math.max(0.001, smoothstep((f - f0) / dur)), 1);
    });
  } else if (kind === 'hide_toggle') {
    const sf = spec.show_frame || 1, hf = spec.hide_frame || null;
    animUpdaters.push((f) => { obj.visible = (f >= sf && (!hf || f < hf)); });
  } else if (kind === 'shrink_down') {
    animUpdaters.push((f) => {
      if (f < f0) { obj.visible = true; obj.scale.set(1, 1, 1); return; }
      const u = smoothstep((f - f0) / dur);
      obj.visible = u < 0.99;
      obj.scale.set(1, Math.max(0.001, 1 - u), 1);
    });
  } else if (kind === 'hinge_rotate') {
    const sf = spec.show_frame || 1;
    const a0 = spec.from_deg || [0, 0, 0], a1 = spec.to_deg || [0, -62, 0];
    animUpdaters.push((f) => {
      obj.visible = f >= sf;
      if (!obj.visible) return;
      const u = smoothstep((f - f0) / dur);
      const rx = lerp(a0[0], a1[0], u) * Math.PI / 180;
      const ry = lerp(a0[2], a1[2], u) * Math.PI / 180;
      const rz = -lerp(a0[1], a1[1], u) * Math.PI / 180;
      obj.rotation.set(rx, ry, rz);
    });
  } else if (kind === 'bob_wave') {
    const fe = spec.end || TOTAL_FRAMES;
    const amp = spec.amp ?? 0.14, per = spec.period ?? 26, ph = spec.phase ?? 0;
    animUpdaters.push((f) => {
      if (f < f0 || f > fe) { obj.visible = false; return; }
      obj.visible = true;
      const sc = f < f0 + 8 ? lerp(0.01, 1.0, smoothstep((f - f0) / 8)) : (f > fe - 6 ? lerp(1.0, 0.01, (f - (fe - 6)) / 6) : 1.0);
      obj.scale.setScalar(sc);
      obj.position.set(basePos.x, basePos.y + amp * Math.sin(((f - f0) * Math.PI * 2) / per + ph), basePos.z);
    });
  } else if (kind === 'spin') {
    const dps = spec.deg_per_sec ?? 120;
    const axis = spec.axis ?? 0;
    animUpdaters.push((f) => {
      const ang = ((f - f0) / FPS) * (dps * Math.PI / 180);
      if (axis === 0) obj.rotation.x = ang;
      else if (axis === 2) obj.rotation.y = ang;
      else obj.rotation.z = -ang;
    });
  } else if (kind === 'wag_z') {
    const amp = (spec.amp_deg ?? 22) * Math.PI / 180, per = spec.period ?? 16;
    animUpdaters.push((f) => { obj.rotation.y = amp * Math.sin(((f - f0) * Math.PI * 2) / per); });
  }
}

// --- Build Section Slabs (computed by cutaway_carver.py!) ---
const sec = WSPEC.section;
const depth = sec.cavity_depth ?? 3.2;
const backDepth = sec.back_depth ?? 9.8;
const secMat = getMat(sec.material || 'red_clay');
const surfMat = sec.surface_material ? getMat(sec.surface_material) : null;
const topMat = sec.topsoil_material ? getMat(sec.topsoil_material) : null;

if (sec.has_back_wall !== false) {
  addBox([(sec.x[0] + sec.x[1]) * 0.5, depth + backDepth * 0.5, (sec.z[0] + sec.z[1]) * 0.5],
         [sec.x[1] - sec.x[0], backDepth, sec.z[1] - sec.z[0]], secMat);
  if (surfMat) {
    addBox([(sec.x[0] + sec.x[1]) * 0.5, depth + backDepth * 0.5, sec.z[1] + 0.045],
           [sec.x[1] - sec.x[0], backDepth, 0.09], surfMat);
  }
}
for (const s of FILM._carved_slabs) {
  const m = addBox([s.cx, depth * 0.5, s.cz], [s.w, depth, s.h], secMat);
  if (s.kind === 'plug') registerAnim(m, { kind: 'hide_toggle', show_frame: 1, hide_frame: s.meta });
  else if (s.kind === 'cap') registerAnim(m, { kind: 'drop', start: s.meta, duration: 14, drop_height: 2.4 });
}
for (const st of FILM._carved_strips) {
  const pairs = [[topMat, -0.08, 0.17], [surfMat, 0.045, 0.09]];
  for (const [mDef, zo, th] of pairs) {
    if (!mDef) continue;
    const o = addBox([st.cx, depth * 0.5, sec.z[1] + zo], [st.w, depth + 0.04, th], mDef);
    if (st.kind === 'plug') registerAnim(o, { kind: 'hide_toggle', show_frame: 1, hide_frame: st.meta });
    else if (st.kind === 'cap') registerAnim(o, { kind: 'drop', start: st.meta, duration: 14, drop_height: 2.4 });
  }
}
if (WSPEC.far_ground !== false) {
  addBox([0, 36, sec.z[1] - 0.25], [96, 54, 0.5], getMat(WSPEC.far_ground_material || 'far_grass'));
}
if (WSPEC.far_hills !== false) {
  const fh = getMat(WSPEC.far_hill_material || 'far_hill');
  const h1 = addCyl([-6, 48, sec.z[1] - 1.2], 19, 3.8, fh, 24); h1.scale.set(1.6, 1, 0.45);
  const h2 = addCyl([14, 56, sec.z[1] - 1.0], 22, 4.4, fh, 24); h2.scale.set(1.7, 1, 0.45);
}

// --- Scenery ---
for (const sc of (WSPEC.scenery || [])) {
  if (sc.type === 'spruce_forest') {
    sc.positions.forEach(([tx, ty, scl], idx) => {
      addCyl([tx, ty, sec.z[1] + 0.52 * scl], 0.14 * scl, 1.05 * scl, PALETTE.trunk, 8);
      const tm = idx % 2 === 0 ? PALETTE.spruce : PALETTE.spruce_var;
      [[1.32, 0.96, 1.38], [2.22, 0.77, 1.28], [3.02, 0.54, 1.12]].forEach(([zo, rb, hc]) => {
        addCyl([tx, ty, sec.z[1] + zo * scl], rb * scl, hc * scl, tm, 9, [0, 0, idx * 25], 0.04 * scl);
      });
    });
  } else if (sc.type === 'bushes') {
    for (const [bx, by, br] of sc.positions) addSph([bx, by, sec.z[1] + br * 0.55], br, PALETTE.bush, [1.2, 1.0, 0.76]);
  } else if (sc.type === 'pebbles') {
    for (const [px, pz] of sc.positions) addSph([px, 0.025, pz], 0.085, getMat(sc.material || 'pebble'), [1.2, 0.45, 0.8]);
  } else if (sc.type === 'coral_reef') {
    sc.items.forEach((it, ci) => {
      const [cx, cy, cz] = it.pos, cr = it.radius || 0.35;
      const cm = getMat(it.material || (ci % 2 === 0 ? 'coral_orange' : 'coral_teal'));
      for (let b = 0; b < 3; b++) addCyl([cx + (b - 1) * cr * 0.5, cy, cz + cr * 0.6], cr * 0.22, cr * 1.4, cm, 7, [0, (b - 1) * 22, 0], cr * 0.07);
    });
  } else if (sc.type === 'kelp') {
    for (const [kx, ky, kz, kh] of sc.positions) addCyl([kx, ky, kz + kh * 0.5], 0.06, kh, PALETTE.kelp, 6, [0, 6, 0], 0.02);
  } else if (sc.type === 'ocean_surface') {
    const oz = sc.z ?? 0, oy0 = sc.y_start ?? 3.1;
    addBox([0, oy0 + 5.5, (sec.z[0] + oz) * 0.5], [42, 11, oz - sec.z[0]], PALETTE.ocean_water_section);
    addBox([0, oy0 + 5.5, oz], [42, 11, 0.08], PALETTE.white_soft);
    addBox([0, 5.5, sec.z[0] - 1.2], [42, 13, 2.4], PALETTE.seafloor_sand);
  }
}

// --- Build Objects ---
function buildObj(spec, parent = scene) {
  const t = spec.type;
  const pos = spec.pos || [0, 0, 0];
  const rot = spec.rot_deg || [0, 0, 0];
  const mat = getMat(spec.material || 'concrete');
  let obj = null;

  if (t === 'box') {
    obj = addBox(pos, spec.size, mat, rot, spec.pivot || 'center', parent);
  } else if (t === 'cylinder') {
    obj = addCyl(pos, spec.radius, spec.depth, mat, spec.verts || 16, rot, spec.radius2 ?? null, spec.pivot || 'center', parent);
  } else if (t === 'sphere') {
    obj = addSph(pos, spec.radius, mat, spec.scale || [1, 1, 1], parent);
  } else if (t === 'arrow_3d') {
    const len = spec.length || 0.72, sw = spec.shaft_w || 0.14, hw = spec.head_w || 0.34, dp = spec.depth || 0.10;
    const sl = len * 0.56;
    const shape = new THREE.Shape();
    shape.moveTo(-sw / 2, 0); shape.lineTo(sw / 2, 0); shape.lineTo(sw / 2, -sl);
    shape.lineTo(hw / 2, -sl); shape.lineTo(0, -len); shape.lineTo(-hw / 2, -sl); shape.lineTo(-sw / 2, -sl);
    shape.closePath();
    const g = new THREE.ExtrudeGeometry(shape, { depth: dp, bevelEnabled: false });
    g.translate(0, 0, -dp * 0.5);
    obj = addMesh(g, mat, pos, rot, parent);
  } else if (t === 'tube_outline') {
    // Live drawing 3D cream tube around [x0..x1, z0..z1] using animated segment visibility!
    const grp = new THREE.Group();
    parent.add(grp);
    const [x0, x1] = spec.x, [z0, z1] = spec.z, y = spec.y ?? -0.02, r = spec.radius ?? 0.055;
    const segs = [];
    const edges = [
      [[x0, z1], [x1, z1]], [[x1, z1], [x1, z0]], [[x1, z0], [x0, z0]], [[x0, z0], [x0, z1]]
    ];
    for (const [[ax, az], [bx, bz]] of edges) {
      const steps = 10;
      for (let s = 0; s < steps; s++) {
        const u0 = s / steps, u1 = (s + 1) / steps;
        const pA = b2t([lerp(ax, bx, u0), y, lerp(az, bz, u0)]);
        const pB = b2t([lerp(ax, bx, u1), y, lerp(az, bz, u1)]);
        const len = pA.distanceTo(pB);
        const m = new THREE.Mesh(new THREE.CylinderGeometry(r, r, len + r * 0.6, 8), mat);
        m.position.copy(pA).add(pB).multiplyScalar(0.5);
        m.quaternion.setFromUnitVectors(new THREE.Vector3(0, 1, 0), pB.clone().sub(pA).normalize());
        grp.add(m);
        segs.push(m);
      }
    }
    const an = spec.anim || {};
    const fs = an.start || 1, fd = an.duration || 22, ws = an.wipe_start || (fs + fd + 30), wd = an.wipe_duration || 12;
    animUpdaters.push((f) => {
      const head = f < fs ? 0 : smoothstep((f - fs) / fd);
      const tail = f < ws ? 0 : smoothstep((f - ws) / wd);
      segs.forEach((sg, i) => {
        const u = i / segs.length;
        sg.visible = (u <= head && u >= tail && head > 0.01 && tail < 0.99);
      });
    });
    return grp;
  } else if (t === 'plank_row') {
    const cnt = spec.count, x0 = spec.x_start, dx = spec.dx, stg = spec.stagger || 3;
    for (let i = 0; i < cnt; i++) {
      const p = addBox([x0 + i * dx, pos[1], pos[2]], spec.size, mat, [0, 0, 0], 'center', parent);
      if (spec.anim) registerAnim(p, { ...spec.anim, start: (spec.anim.start || 1) + i * stg });
    }
    return null;
  } else if (t === 'beam_row') {
    const stg = spec.stagger || 5;
    spec.xs.forEach((bx, i) => {
      const b = addBox([bx, pos[1], pos[2]], spec.size, mat, [0, 0, 0], 'center', parent);
      if (spec.anim) registerAnim(b, { ...spec.anim, start: (spec.anim.start || 1) + i * stg });
    });
    return null;
  } else if (t === 'ladder') {
    obj = new THREE.Group();
    obj.position.copy(b2t(pos));
    obj.rotation.set(rot[0] * Math.PI / 180, rot[2] * Math.PI / 180, -rot[1] * Math.PI / 180);
    parent.add(obj);
    const h = spec.height || 3.2, w = spec.width || 0.62, rungs = spec.rungs || 9;
    addBox([-w / 2, 0, h / 2], [0.055, 0.055, h], mat, [0, 0, 0], 'center', obj);
    addBox([w / 2, 0, h / 2], [0.055, 0.055, h], mat, [0, 0, 0], 'center', obj);
    for (let i = 0; i < rungs; i++) {
      const rz = 0.24 + i * ((h - 0.42) / Math.max(1, rungs - 1));
      addBox([0, 0, rz], [w, 0.038, 0.038], mat, [0, 0, 0], 'center', obj);
    }
  } else if (t === 'water_volume') {
    const wb = addBox(pos, spec.size, mat, [0, 0, 0], 'bottom', parent);
    const wt = addBox(pos, [spec.size[0], spec.size[1], 0.025], PALETTE.water_top, [0, 0, 0], 'center', parent);
    const wa = spec.water_anim || {};
    const rs = wa.rise_start || 1, rd = wa.rise_duration || 32, ds = wa.drain_start ?? null, dd = wa.drain_duration || 16;
    const baseY = wb.position.y, maxH = spec.size[2];
    animUpdaters.push((f) => {
      let hf = 1.0;
      if (f < rs) hf = 0;
      else if (f <= rs + rd) hf = smoothstep((f - rs) / rd);
      else if (ds !== null && f >= ds) hf = Math.max(0, 1 - smoothstep((f - ds) / dd));
      wb.visible = wt.visible = hf > 0.01;
      if (wb.visible) { wb.scale.set(1, hf, 1); wt.position.y = baseY + maxH * hf; }
    });
    return wb;
  } else if (t === 'point_light') {
    const pl = new THREE.PointLight(spec.color || '#ffd3a6', 0, 14, 1.5);
    pl.position.copy(b2t(pos));
    parent.add(pl);
    const onF = spec.on_frame || 1, en = (spec.energy || 100) * 0.085;
    animUpdaters.push((f) => {
      if (f < onF) pl.intensity = 0;
      else {
        const ramp = Math.min(1, (f - onF) / 6);
        pl.intensity = en * ramp * (spec.flicker ? (1 + 0.08 * Math.sin(f * 1.25)) : 1);
      }
    });
    return pl;
  } else if (t === 'composite') {
    obj = new THREE.Group();
    obj.position.copy(b2t(pos));
    obj.rotation.set(rot[0] * Math.PI / 180, rot[2] * Math.PI / 180, -rot[1] * Math.PI / 180);
    parent.add(obj);
    for (const ch of (spec.children || [])) buildObj(ch, obj);
  }
  if (obj && spec.anim) registerAnim(obj, spec.anim);
  return obj;
}
for (const os of (FILM.objects || [])) buildObj(os, scene);

// --- Articulated 7-Head 3D Characters ---
for (const cs of (FILM.characters || [])) {
  const root = new THREE.Group();
  scene.add(root);
  const mSkin = getMat(cs.skin_mat || 'skin');
  const mShirt = getMat(cs.shirt_mat || 'shirt_cream');
  const mPants = getMat(cs.pants_mat || 'trousers_slate');
  const mBoots = getMat(cs.boots_mat || 'boots');
  const mHat = getMat(cs.headgear_mat || 'hat_ochre');

  addBox([0, 0, 1.12], [0.36, 0.21, 0.48], mShirt, [0, 0, 0], 'center', root);
  addSph([0, 0, 1.53], 0.115, mSkin, [0.92, 1.0, 1.12], root);
  if ((cs.headgear || 'hat') === 'hat') {
    addSph([0, 0, 1.62], 0.105, mHat, [1.08, 1.15, 0.72], root);
    addCyl([0, 0, 1.59], 0.16, 0.016, mHat, 18, [0, 0, 0], null, 'center', root);
  } else if (cs.headgear === 'helmet') {
    addSph([0, 0, 1.60], 0.128, mHat, [1.04, 1.14, 0.92], root);
  } else if (cs.headgear === 'dome_helmet') {
    addSph([0, 0, 1.55], 0.148, PALETTE.glass, [1, 1, 1], root);
    addCyl([0, 0, 1.43], 0.132, 0.045, PALETTE.steel, 16, [0, 0, 0], null, 'center', root);
  }
  for (const sx of [-0.10, 0.10]) {
    addCyl([sx, 0, 0.48], 0.078, 0.72, mPants, 10, [0, 0, 0], null, 'center', root);
    addBox([sx, -0.02, 0.07], [0.11, 0.21, 0.14], mBoots, [0, 0, 0], 'center', root);
  }
  const armL = new THREE.Group(); armL.position.copy(b2t([0.23, 0, 1.32])); root.add(armL);
  addCyl([0, 0, -0.25], 0.052, 0.50, mSkin, 8, [0, 0, 0], null, 'center', armL);
  const armR = new THREE.Group(); armR.position.copy(b2t([-0.23, 0, 1.32])); root.add(armR);
  addCyl([0, 0, -0.25], 0.052, 0.50, mSkin, 8, [0, 0, 0], null, 'center', armR);
  const shovel = new THREE.Group();
  addCyl([0, 0, -0.22], 0.018, 0.90, PALETTE.tool_wood, 8, [0, 0, 0], null, 'center', shovel);
  addBox([0, 0, -0.74], [0.19, 0.018, 0.25], PALETTE.steel, [0, 0, 0], 'center', shovel);
  shovel.position.set(0, -0.45, 0.12);
  armR.add(shovel);

  const acts = cs.actions || [];
  animUpdaters.push((f) => {
    let cur = acts[0];
    for (const a of acts) { if (f >= a.start) cur = a; }
    if (!cur) return;
    const u = smoothstep((f - cur.start) / Math.max(1, (cur.end || cur.start) - cur.start));
    const l0 = cur.loc, l1 = cur.loc_end || l0;
    root.position.copy(b2t([lerp(l0[0], l1[0], u), lerp(l0[1], l1[1], u), lerp(l0[2], l1[2], u)]));
    root.rotation.y = ((cur.rot_z || 0) * Math.PI) / 180;
    const ph = ((f - cur.start) / Math.max(6, cur.cycle_frames || 28)) * Math.PI * 2;
    shovel.visible = cur.tool === 'shovel';
    if (cur.pose === 'dig') {
      const s = Math.sin(ph) * 0.35;
      armR.rotation.set(-0.7 + s, 0, 0.25); armL.rotation.set(-0.7 + s, 0, -0.25);
    } else if (cur.pose === 'shield') {
      armR.rotation.set(-2.2, 0, -0.4); armL.rotation.set(-2.2, 0, 0.4);
    } else if (cur.pose === 'triumph') {
      const lft = Math.sin(ph) * 0.08;
      armR.rotation.set(-0.15, 0, -2.55 - lft); armL.rotation.set(-0.15, 0, 2.55 + lft);
    } else if (cur.pose === 'hammer' || cur.pose === 'work') {
      armR.rotation.set(-1.1 + Math.sin(ph) * 0.45, 0, 0.15); armL.rotation.set(-0.6, 0, 0.4);
    } else {
      armR.rotation.set(-0.15 + Math.sin(ph) * 0.06, 0, -0.1);
      armL.rotation.set(-0.15 - Math.sin(ph) * 0.06, 0, 0.1);
    }
  });
}

// --- Weather Lighting ---
const wEvents = FILM.weather_events || [];
if (wEvents.length) {
  const skyColDay = new THREE.Color('#8ba8c8');
  const skyColStorm = new THREE.Color('#394655');
  animUpdaters.push((f) => {
    let storm = 0, flash = 0;
    for (const ev of wEvents) {
      if (ev.kind === 'storm' && f >= ev.start && f <= ev.end) {
        const r = ev.ramp || 18;
        if (f < ev.start + r) storm = Math.max(storm, smoothstep((f - ev.start) / r));
        else if (f > ev.end - r) storm = Math.max(storm, smoothstep((ev.end - f) / r));
        else storm = 1;
      } else if (ev.kind === 'lightning' && f >= ev.frame && f <= ev.frame + 6) {
        flash = Math.max(flash, Math.max(0, 1 - Math.abs(f - (ev.frame + 1)) / 5));
      }
    }
    sun.intensity = lerp(2.15, 0.65, storm) + flash * 2.4;
    hemi.intensity = lerp(0.85, 0.42, storm) + flash * 0.7;
    if (storm > 0.02) scene.background = skyColDay.clone().lerp(skyColStorm, storm * 0.85);
    else scene.background = skyTexDay;
  });
}

// --- One-Take Smoothstep Camera with Automatic Exact Frame-0 Loop-Back ---
const stations = [...FILM.camera.stations];
if (FILM.camera.loop_to_frame0 !== false && stations[stations.length - 1].frame < TOTAL_FRAMES) {
  stations.push({ frame: TOTAL_FRAMES, loc: stations[0].loc, target: stations[0].target, ease: 'smootherstep' });
}
function updateCamera(f) {
  for (let i = 0; i < stations.length - 1; i++) {
    const a = stations[i], b = stations[i + 1];
    if (f >= a.frame && f <= b.frame) {
      const u = (f - a.frame) / Math.max(1, b.frame - a.frame);
      const e = b.ease === 'linear' ? u : (b.ease === 'smoothstep' ? smoothstep(u) : smootherstep(u));
      const loc = [lerp(a.loc[0], b.loc[0], e), lerp(a.loc[1], b.loc[1], e), lerp(a.loc[2], b.loc[2], e)];
      const tgt = [lerp(a.target[0], b.target[0], e), lerp(a.target[1], b.target[1], e), lerp(a.target[2], b.target[2], e)];
      camera.position.copy(b2t(loc));
      camera.lookAt(b2t(tgt));
      break;
    }
  }
}

// --- 2D HUD Overlay: Rain Streaks + Yellow Stat Pop-in + Captions ---
const rainDrops = Array.from({ length: 200 }, (_, i) => ({
  x: ((Math.sin(i * 12.9898) * 43758.5453) % 1 + 1) % 1,
  y: ((Math.sin(i * 78.233) * 43758.5453) % 1 + 1) % 1,
  len: 0.045 + (i % 7) * 0.004,
  spd: 0.042 + (i % 5) * 0.004,
  a: 0.18 + (i % 4) * 0.04,
}));

function drawHud(f) {
  const w = hud.width, h = hud.height;
  hctx.clearRect(0, 0, w, h);

  // Rain during storm events
  for (const ev of wEvents) {
    if (ev.kind === 'storm' && ev.rain !== false && f >= ev.start && f <= ev.end) {
      const r = 10;
      const rf = f < ev.start + r ? (f - ev.start) / r : (f > ev.end - r ? (ev.end - f) / r : 1);
      hctx.save();
      hctx.lineWidth = Math.max(1.5, w * 0.0028);
      for (const d of rainDrops) {
        const y0 = ((d.y + (f - ev.start) * d.spd) % 1.15) - 0.07;
        const x0 = ((d.x - (f - ev.start) * d.spd * 0.11) % 1.1 + 1.1) % 1.1 - 0.05;
        hctx.strokeStyle = `rgba(235,244,255,${(d.a * rf).toFixed(3)})`;
        hctx.beginPath();
        hctx.moveTo(x0 * w, y0 * h);
        hctx.lineTo((x0 - d.len * 0.11) * w, (y0 + d.len) * h);
        hctx.stroke();
      }
      hctx.restore();
    }
  }

  // Yellow stat labels
  for (const lb of (FILM.stat_labels || [])) {
    if (f >= lb.start && f <= lb.end) {
      const sc = f < lb.start + 5 ? lerp(0.75, 1.1, (f - lb.start) / 5) : (f < lb.start + 8 ? lerp(1.1, 1.0, (f - lb.start - 5) / 3) : 1);
      const op = f > lb.end - 6 ? Math.max(0, (lb.end - f) / 6) : 1;
      hctx.save();
      hctx.globalAlpha = op;
      hctx.font = `900 ${Math.round(w * 0.062 * sc)}px Verdana, sans-serif`;
      hctx.textAlign = 'center'; hctx.textBaseline = 'middle';
      hctx.lineWidth = Math.max(5, w * 0.012);
      hctx.strokeStyle = '#141414';
      hctx.fillStyle = lb.color || '#ffd031';
      hctx.strokeText(lb.text, w * 0.5, h * (lb.y ?? 0.20));
      hctx.fillText(lb.text, w * 0.5, h * (lb.y ?? 0.20));
      hctx.restore();
    }
  }

  // Captions
  for (const cp of (FILM.captions || [])) {
    if (f >= cp.start && f <= cp.end) {
      hctx.save();
      hctx.font = `800 ${Math.round(w * 0.074)}px "Arial Rounded MT Bold", "Trebuchet MS", sans-serif`;
      hctx.textAlign = 'center'; hctx.textBaseline = 'middle';
      hctx.shadowColor = 'rgba(0,0,0,0.6)'; hctx.shadowBlur = w * 0.018; hctx.shadowOffsetY = w * 0.008;
      hctx.lineWidth = Math.max(6, w * 0.013);
      hctx.strokeStyle = '#141414';
      hctx.fillStyle = '#fafafc';
      const yPos = h * (cp.y ?? 0.80);
      hctx.strokeText(cp.text, w * 0.5, yPos);
      hctx.fillText(cp.text, w * 0.5, yPos);
      hctx.restore();
      break;
    }
  }
}

function renderFrame(f) {
  const cf = Math.max(1, Math.min(TOTAL_FRAMES, f));
  for (const u of animUpdaters) u(cf);
  updateCamera(cf);
  renderer.render(scene, camera);
  drawHud(cf);
}

// Deterministic motlab / headless contract!
window.TOTAL = TOTAL_SEC;
window.renderAt = (t) => {
  const f = 1 + Math.max(0, Math.min(TOTAL_FRAMES - 1, t * FPS));
  renderFrame(f);
};
window.ready = true;

// Interactive playback loop
let playing = !IS_HEADLESS;
let speed = 1.0;
let curFrame = 1;
let lastTs = performance.now();

const scrub = document.getElementById('scrub');
const timeLbl = document.getElementById('timeLbl');
const btnPlay = document.getElementById('btnPlay');
const btnSlow = document.getElementById('btnSlow');
const btnNorm = document.getElementById('btnNorm');
const btnRestart = document.getElementById('btnRestart');

btnPlay.onclick = () => { playing = !playing; btnPlay.textContent = playing ? 'Pause' : 'Play'; };
btnSlow.onclick = () => { speed = 0.75; btnSlow.classList.add('primary'); btnNorm.classList.remove('primary'); };
btnNorm.onclick = () => { speed = 1.0; btnNorm.classList.add('primary'); btnSlow.classList.remove('primary'); };
btnRestart.onclick = () => { curFrame = 1; };
scrub.oninput = () => { playing = false; btnPlay.textContent = 'Play'; curFrame = parseFloat(scrub.value); renderFrame(curFrame); };

function tick(now) {
  const dt = Math.min(0.1, (now - lastTs) / 1000);
  lastTs = now;
  if (playing) {
    curFrame += dt * FPS * speed;
    if (curFrame > TOTAL_FRAMES) curFrame = 1 + (curFrame - TOTAL_FRAMES);
    renderFrame(curFrame);
    scrub.value = Math.round(curFrame);
    timeLbl.textContent = `${((curFrame - 1) / FPS).toFixed(1)}s / ${TOTAL_SEC.toFixed(1)}s`;
  }
  if (!IS_HEADLESS) requestAnimationFrame(tick);
}

renderFrame(1);
if (!IS_HEADLESS) requestAnimationFrame(tick);
</script>
</body>
</html>
"""


def compile_web3d(bp_path: str, out_html: str) -> str:
    with open(bp_path, "r", encoding="utf-8") as f:
        bp = json.load(f)

    sec = bp["world"]["section"]
    cavs = bp.get("cavities", [])
    bp["_carved_slabs"] = carve_cutaway_section((sec["x"][0], sec["x"][1]), (sec["z"][0], sec["z"][1]), cavs)
    bp["_carved_strips"] = carve_top_surface_strips((sec["x"][0], sec["x"][1]), float(sec["z"][1]), cavs)

    title = bp.get("meta", {}).get("title", "Cutaway 3D")
    total_frames = int(bp.get("meta", {}).get("total_frames", 360))
    fps = int(bp.get("meta", {}).get("fps", 30))
    dur = f"{total_frames / fps:.1f}"

    html = (
        HTML_TEMPLATE
        .replace("__TITLE__", str(title))
        .replace("__TOTAL_FRAMES__", str(total_frames))
        .replace("__DUR__", dur)
        .replace("__FILM_JSON__", json.dumps(bp, separators=(",", ":")))
    )
    os.makedirs(os.path.dirname(os.path.abspath(out_html)), exist_ok=True)
    with open(out_html, "w", encoding="utf-8") as f:
        f.write(html)
    print(f"[web3d_compiler] Generated Android/Mobile-ready 3D player: {out_html}")
    return out_html


if __name__ == "__main__":
    compile_web3d(sys.argv[1], sys.argv[2])
