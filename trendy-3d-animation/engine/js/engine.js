// Blocky Shorts engine: reads story.json (+ build/timing.json) and renders deterministic frames.
// window.ENGINE = {
// window.ENGINE = { info(), events(), frame(i), frameAt(t), sheet(times), debugCam(t) }
import * as THREE from 'three';
import { EffectComposer } from 'three/addons/postprocessing/EffectComposer.js';
import { RenderPass } from 'three/addons/postprocessing/RenderPass.js';
import { UnrealBloomPass } from 'three/addons/postprocessing/UnrealBloomPass.js';
import { OutputPass } from 'three/addons/postprocessing/OutputPass.js';
import { ShaderPass } from 'three/addons/postprocessing/ShaderPass.js';
import { clamp, lerp, inv, E, V, toV, deg, rng, hash, noise1 } from './util.js';
import { makeCharacter, randomSpec, applyFace, setTint, setLegs, PRESETS } from './characters.js';
import { EXPRESSIONS } from './faces.js';
import { REST, BASES, ACTIONS, blend, applyPose, clapTimes, slamTimes } from './poses.js';
import { SETS } from './sets.js';
import { makeProp, PROPS } from './props.js';
import * as OV from './overlays.js';
import { renderAnimeBackdrop, ANIME_PRESETS } from './anime-bg.js';
import { WorldInkPass, NOINK, markNoInk } from './ink-pass.js';
import { setCelLight } from './paint-hd.js';
import { makeWorldFx } from './toon-cast.js';

const Q = new URLSearchParams(location.search);
const PROJECT = (Q.get('project') || '/project/').replace(/\/?$/, '/');
const warnings = []; const warn = (m) => { if (!warnings.includes(m)) warnings.push(m); };

async function getJSON(url, optional) { const r = await fetch(url); if (!r.ok) { if (optional) return null; throw new Error('Cannot load ' + url); } return r.json(); }
const story = await getJSON(PROJECT + 'story.json');
const timingFile = await getJSON(PROJECT + 'build/timing.json', true);
const STUDIO_PRESETS = {
  // v4.0 Cinema Director Hand-Inked 2D-in-3D Animated Short (claude-animated-shorts + shot-director engine!)
  toon_short_3d:    { rig: 'toon2d', ink: true, saturate: 1.14, contrast: 1.07, brightness: 1.02, vignette: 0.16, letterbox: 0.00, cameraSpeed: 0.85, caption: { color: '#FFFFFF', highlight: '#FFE01B' } },
  cutaway_3d:       { rig: 'sculpted', saturate: 1.08, contrast: 1.06, brightness: 1.03, vignette: 0.14, letterbox: 0.00, cameraSpeed: 0.65, caption: { color: '#FFFFFF', highlight: '#FFD031' } },
  // v3.0 Universal Competitor-Grade 3D Styles (Smooth Sculpted / X-Ray / Fern Clay / Cinema / Anime / Mythology — ZERO Roblox bias!)
  anatomy_3d:       { rig: 'sculpted', saturate: 1.14, contrast: 1.08, brightness: 1.02, vignette: 0.22, letterbox: 0.00, cameraSpeed: 0.82, caption: { color: '#FFFFFF', highlight: '#FF4D6D' } },
  psychology_3d:    { rig: 'sculpted', saturate: 1.16, contrast: 1.10, brightness: 1.02, vignette: 0.26, letterbox: 0.00, cameraSpeed: 0.80, caption: { color: '#FFFFFF', highlight: '#38BDF8' } },
  documentary_3d:   { rig: 'sculpted', saturate: 1.06, contrast: 1.06, brightness: 1.03, vignette: 0.18, letterbox: 0.025, cameraSpeed: 0.72, caption: { color: '#FFFFFF', highlight: '#FACC15' } },
  movie_explain_3d: { rig: 'sculpted', saturate: 1.12, contrast: 1.12, brightness: 1.00, vignette: 0.34, letterbox: 0.055, cameraSpeed: 0.84, caption: { color: '#FFFFFF', highlight: '#FBBF24' } },
  mythology_3d:     { rig: 'chibi',    saturate: 1.14, contrast: 1.06, brightness: 1.03, vignette: 0.24, letterbox: 0.035, cameraSpeed: 0.74, caption: { color: '#FDF3E1', highlight: '#FFD700' } },
  anime_3d:         { rig: 'stickman', saturate: 1.08, contrast: 1.04, brightness: 1.02, vignette: 0.14, letterbox: 0.00, cameraSpeed: 0.80, caption: { color: '#FFFFFF', highlight: '#FFE066' } },
  stickman_3d:      { rig: 'stickman', saturate: 1.12, contrast: 1.07, brightness: 1.02, vignette: 0.20, letterbox: 0.00, cameraSpeed: 0.85, caption: { color: '#FFFFFF', highlight: '#F0AF0F' } },
  puppet_3d:        { rig: 'puppet',   saturate: 1.14, contrast: 1.05, brightness: 1.02, vignette: 0.22, letterbox: 0.00, cameraSpeed: 0.76, caption: { color: '#FFFDF7', highlight: '#FFB703' } },
  sticker_3d:       { rig: 'sticker',  saturate: 1.22, contrast: 1.08, brightness: 1.02, vignette: 0.14, letterbox: 0.00, cameraSpeed: 0.88, caption: { color: '#FFFFFF', highlight: '#FFB703' } },
  vox_3d:           { rig: 'sticker',  saturate: 1.04, contrast: 1.06, brightness: 1.03, vignette: 0.18, letterbox: 0.00, cameraSpeed: 0.72, caption: { color: '#181614', highlight: '#EC6624' } },
  doodle_3d:        { rig: 'stickman', saturate: 1.06, contrast: 1.05, brightness: 1.04, vignette: 0.12, letterbox: 0.00, cameraSpeed: 0.76, caption: { color: '#1F1C18', highlight: '#E5482F' } },
  noir_3d:          { rig: 'sculpted', saturate: 0.78, contrast: 1.15, brightness: 0.98, vignette: 0.46, letterbox: 0.055, cameraSpeed: 0.68, caption: { color: '#ECE8DE', highlight: '#D7263D' } },
  arcade_3d:        { rig: 'voxel',    saturate: 1.24, contrast: 1.10, brightness: 1.00, vignette: 0.22, letterbox: 0.00, cameraSpeed: 0.92, caption: { color: '#FFFFFF', highlight: '#00E1FF' } },
  survival_3d:      { rig: 'sculpted', saturate: 1.16, contrast: 1.12, brightness: 1.00, vignette: 0.30, letterbox: 0.00, cameraSpeed: 0.92, caption: { color: '#FFFFFF', highlight: '#FF4500' } },
  blocky_story:     { rig: 'blocky',   saturate: 1.15, contrast: 1.06, brightness: 1.00, vignette: 0.22, letterbox: 0.00, cameraSpeed: 0.80, caption: { color: '#FFFFFF', highlight: '#FFE01B' } },
  // Legacy compatibility aliases
  toon_mythology:   { rig: 'chibi',    saturate: 1.12, contrast: 1.05, brightness: 1.02, vignette: 0.22, letterbox: 0.025, cameraSpeed: 0.70, caption: { color: '#FDF3E1', highlight: '#F4B400' } },
  clinic_explainer: { rig: 'sculpted', saturate: 1.12, contrast: 1.06, brightness: 1.02, vignette: 0.18, letterbox: 0.00, cameraSpeed: 0.78, caption: { color: '#FFFFFF', highlight: '#FF4D6D' } },
  kinetic_3d:       { rig: 'sculpted', saturate: 1.12, contrast: 1.10, brightness: 1.02, vignette: 0.24, letterbox: 0.00, cameraSpeed: 0.88, caption: { color: '#FFFFFF', highlight: '#38BDF8' } },
};
const _sp = STUDIO_PRESETS[story.studio_style] || {};
const DEFAULT_RIG = story.rig || _sp.rig || 'blocky';
const style = { ..._sp, ...(story.style || {}), caption: { ...(_sp.caption || {}), ...((story.style || {}).caption || {}) } };
const FPS = Number(Q.get('fps') || story.fps || 30);
const SCALE = Number(Q.get('scale') || 1);
const W = Math.round((story.width || 720) * SCALE), H = Math.round((story.height || 1280) * SCALE);
const ASPECT = W / H;
// Render quality switches (defaults = full quality, auto-tuned if running on SwiftShader CPU).
const QS_REQ = Q.get('shadow') || 'high';
const POST_REQ = Q.get('post') !== '0', BLUR_REQ = Q.get('blur') !== '0', GRADE = Q.get('grade') !== '0';
const FMT = Q.get('fmt') === 'png' ? 'image/png' : 'image/jpeg';

// ============================================================== timeline (lines + shots)
const normalize = s => String(s).toLowerCase().replace(/\*/g, '').replace(/[^\p{L}\p{N}]+/gu, ' ').trim();
const LINES = []; // {text, shot, i, start, end}
story.shots.forEach((sh, si) => { (sh.lines || []).forEach(l => { const o = typeof l === 'string' ? { text: l } : { ...l }; o.shot = si; o.i = LINES.length; LINES.push(o); }); });
export function estimateLine(text, speed = 1) {
  const p = OV.plain(text); if (!p.trim()) return .5;
  const words = p.trim().split(/\s+/).length; let d = .1 + words * .25;
  if (/[.!?]["']?$/.test(p.trim())) d += .12; if (/(\.\.\.|…)$/.test(p.trim())) d += .2; if (/,$/.test(p.trim())) d += .05;
  return Math.max(.32, d) / speed;
}
{
  const tl = timingFile && Array.isArray(timingFile.lines) && timingFile.lines.length === LINES.length ? timingFile.lines : null;
  if (timingFile && !tl) warn(`build/timing.json has ${timingFile.lines?.length} lines but story has ${LINES.length}; using estimated timing. Re-run studio.py align.`);
  let t = story.lead || 0;
  story.shots.forEach((sh, si) => {
    const ls = LINES.filter(l => l.shot === si);
    ls.forEach(l => { if (tl) { l.start = tl[l.i].start; l.end = tl[l.i].end; } else { l.start = t; l.end = t + (l.dur ?? estimateLine(l.text || '', story.speed || 1)); t = l.end + (l.pause || 0); } });
    if (!tl) t += ls.length ? (sh.hold || 0) : (sh.dur || 1);
  });
}
const SHOTS = story.shots.map((sh, si) => ({ ...sh, si }));
SHOTS.forEach((s, si) => { s.lines_ = LINES.filter(l => l.shot === si); });
const _explicitShots = timingFile && Array.isArray(timingFile.shots) && timingFile.shots.length === SHOTS.length ? timingFile.shots : null;
SHOTS.forEach((s, si) => {
  if (_explicitShots) {
    s.start = Number(_explicitShots[si].start);
    s.end = Math.max(s.start + .1, Number(_explicitShots[si].end));
    return;
  }
  s.start = si ? SHOTS[si - 1].end : 0;
  const nxt = SHOTS[si + 1], L = s.lines_;
  if (L.length) {
    if (!nxt) s.end = L[L.length - 1].end + (story.tail ?? .6);
    else if (nxt.lines_.length) {
      const gapStart = L[L.length - 1].end, nxtStart = nxt.lines_[0].start;
      s.end = nxtStart >= gapStart ? Math.max(gapStart, nxtStart - Math.min(.03, (nxtStart - gapStart) * .25)) : Math.max(s.start + .1, (gapStart + nxtStart) * .5);
    } else s.end = L[L.length - 1].end + (s.hold || 0);
  } else {
    const later = SHOTS.slice(si + 1).find(x => x.lines_.length);
    s.end = s.start + (s.dur || 1);
    if (timingFile && later && later === nxt) s.end = Math.max(s.start + .2, later.lines_[0].start);
    if (!nxt) s.end = s.start + (s.dur || 1);
  }
  s.end = Math.max(s.end, s.start + .1);
});
{ const last = SHOTS[SHOTS.length - 1]; if (timingFile?.total) last.end = Math.max(last.end, timingFile.total); }
const DURATION = SHOTS[SHOTS.length - 1].end;
const FRAMES = Math.round(DURATION * FPS);
// caption windows: from line start (or shot start for a shot's first line) to the next line / shot end
SHOTS.forEach(s => s.lines_.forEach((l, k) => { l.capStart = k === 0 ? s.start : l.start; l.capEnd = k < s.lines_.length - 1 ? s.lines_[k + 1].start : s.end; }));
// ---- one-word captions: Unicode/Devanagari + hyphen-safe exact word timestamps!
const CAP_MODE = (style.caption || {}).mode || 'word';
const CAPWORDS = (() => {
  const out = []; const tw = timingFile && Array.isArray(timingFile.words) ? timingFile.words : null; const hold = (style.caption || {}).hold ?? .08;
  const cleanWord = raw => {
    const w = String(raw || '').replace(/\*/g, '').replace(/^[^\p{L}\p{N}']+|[^\p{L}\p{N}']+$/gu, '');
    if (!w) return '';
    return (style.caption || {}).lowercase === false || /^I('|$)/.test(w) || /[\u0900-\u097F]/.test(w) ? w : w.toLowerCase();
  };
  LINES.forEach((l, li) => {
    if (!l.text || l.nocap) return;
    let hl = false; const toks = [];
    for (const raw of l.text.split(/\s+/).filter(Boolean)) {
      const open = raw.startsWith('*'), close = /\*[^\p{L}\p{N}]*$/u.test(raw);
      if (open) hl = true;
      const curHl = hl || raw.includes('*');
      for (const piece of raw.replace(/\*/g, '').split(/[—–-]+/).filter(Boolean)) {
        const word = cleanWord(piece);
        if (word) toks.push({ word, hl: curHl });
      }
      if (close) hl = false;
    }
    const tws = tw ? tw.filter(w => w.line === li) : [];
    if (tws.length) {
      tws.forEach((w, k) => {
        const word = cleanWord(w.w);
        if (!word) return;
        const isHl = typeof w.hl === 'boolean' ? w.hl : Boolean(toks[Math.min(k, toks.length - 1)]?.hl);
        out.push({ word, hl: isHl, start: Number(w.start), end: Number(w.end), line: li, shot: l.shot });
      });
    } else if (toks.length) {
      const d = (l.end - l.start) / toks.length;
      toks.forEach((tk, k) => { const a = l.start + k * d; out.push({ ...tk, start: a, end: a + d, line: li, shot: l.shot }); });
    }
  });
  out.forEach((w, k) => { const next = out[k + 1]; w.show = Math.max(w.end + hold, w.start + .12); if (next) w.show = Math.min(w.show, next.start); });
  return out;
})();

// time reference resolver (relative to a shot; supports `cue:<phrase>`, `word:<w>`, `highlight`, `#1`, `#last`, `mid`, `end-0.2`)
function T(ref, shot, def) {
  if (ref == null) return def ?? shot.start;
  if (typeof ref === 'number') return shot.start + ref;
  if (typeof ref === 'object' && ref.line != null) { const l = shot.lines_[ref.line] || LINES[ref.line]; return l ? l.start : shot.start; }
  const m = String(ref).trim().match(/^(.*?)\s*([+-]\s*\d*\.?\d+)?$/); const key = (m?.[1] || '').trim(); const off = m?.[2] ? parseFloat(m[2].replace(/\s/g, '')) : 0;
  const low = key.toLowerCase();
  if (low === 'start' || low === '') return shot.start + off;
  if (low === 'end') return shot.end + off;
  if (low === 'mid') return (shot.start + shot.end) / 2 + off;
  if (low === '#last') { const l = shot.lines_[shot.lines_.length - 1]; return (l ? l.start : shot.start) + off; }
  if (/^#\d+$/.test(low)) { const l = shot.lines_[+low.slice(1)]; if (l) return l.start + off; }
  if (/^\d*\.?\d+$/.test(low)) return shot.start + parseFloat(low) + off;
  const shotWords = CAPWORDS.filter(w => w.shot === shot.si || (w.start >= shot.start - .06 && w.start <= shot.end + .06));
  if (low === 'highlight' || low === 'hl' || low === '*hl*') {
    const hw = shotWords.find(w => w.hl);
    if (hw) return clamp(hw.start + off, shot.start, shot.end - .05);
    return shot.start + Math.min(.25, (shot.end - shot.start) * .25) + off;
  }
  if (low.startsWith('cue:') || low.startsWith('word:') || low.startsWith('@')) {
    const phrase = key.includes(':') ? key.slice(key.indexOf(':') + 1).trim() : key.slice(1).trim();
    const needle = normalize(phrase).split(/\s+/).filter(Boolean);
    if (needle.length) {
      const wn = shotWords.map(w => normalize(w.word));
      for (let i = 0; i <= wn.length - needle.length; i++) {
        if (needle.every((t, k) => wn[i + k] === t)) return clamp(shotWords[i].start + off, shot.start, shot.end - .05);
      }
      const fuzzy = shotWords.find((w, i) => wn[i] === needle[0] || (needle[0].length >= 3 && (wn[i].startsWith(needle[0].slice(0, 4)) || needle[0].startsWith(wn[i].slice(0, 4)))));
      if (fuzzy) return clamp(fuzzy.start + off, shot.start, shot.end - .05);
    }
    return shot.start + off;
  }
  const n = normalize(key);
  let l = shot.lines_.find(x => normalize(x.text || '') === n) || shot.lines_.find(x => normalize(x.text || '').includes(n));
  if (!l) { l = LINES.find(x => normalize(x.text || '') === n); if (l) warn(`time ref "${key}" used in shot ${shot.si + 1} belongs to shot ${l.shot + 1}`); }
  if (!l) { warn(`time ref "${key}" not found in shot ${shot.si + 1}; using shot start`); return shot.start + off; }
  return l.start + off;
}
const D = (spec, shot, t0, def) => spec.until != null ? Math.max(.05, T(spec.until, shot) - t0) : spec.dur != null ? spec.dur : def;

// ============================================================== renderer / world
const renderer = new THREE.WebGLRenderer({ antialias: false, preserveDrawingBuffer: true, powerPreference: 'high-performance' });
const _gl = renderer.getContext();
const _dbgInfo = _gl.getExtension('WEBGL_debug_renderer_info');
const GL_RENDERER = _dbgInfo ? _gl.getParameter(_dbgInfo.UNMASKED_RENDERER_WEBGL) : 'webgl2';
const IS_SOFT_GL = /swiftshader|llvmpipe|software/i.test(String(GL_RENDERER));
const QS = IS_SOFT_GL && QS_REQ === 'high' && Q.get('force') !== '1' ? 'low' : QS_REQ;
const POST = IS_SOFT_GL && Q.get('forcepost') !== '1' ? false : POST_REQ;
const BLUR = IS_SOFT_GL && Q.get('forceblur') !== '1' ? false : BLUR_REQ;

renderer.setPixelRatio(1); renderer.setSize(W, H);
renderer.shadowMap.enabled = QS !== 'off'; renderer.shadowMap.type = QS === 'low' ? THREE.BasicShadowMap : THREE.PCFSoftShadowMap;
renderer.toneMapping = THREE.NeutralToneMapping;
document.body.appendChild(renderer.domElement);
const scene = new THREE.Scene();
scene.matrixWorldAutoUpdate = false;
const camera = new THREE.PerspectiveCamera(50, ASPECT, .1, 2000); scene.add(camera);
const camLight = new THREE.PointLight('#9fb4ff', 0, 30, 1); camera.add(camLight);
const composer = new EffectComposer(renderer, new THREE.WebGLRenderTarget(W, H, { type: THREE.HalfFloatType, samples: (SCALE < 1 || IS_SOFT_GL) ? 0 : 4 }));
composer.addPass(new RenderPass(scene, camera));
// ---- v4.0 World Ink Outline Pass (pure-black 2.5D silhouettes + 35 deg normal creases; NOINK layer protects characters/sky/FX)
const inkPass = new WorldInkPass(scene, camera);
inkPass.setSize(W, H);
composer.addPass(inkPass);
// ---- depth of field ("focus"): half-res depth pass + golden-angle disk blur weighted so sharp foreground doesn't smear
const DOF_ON = POST && Q.get('dof') !== '0' && style.dof !== false;
const depthRT = new THREE.WebGLRenderTarget(Math.round(W / 2), Math.round(H / 2));
const depthMat = new THREE.MeshDepthMaterial({ depthPacking: THREE.RGBADepthPacking });
const dofPass = new ShaderPass({
  uniforms: { tDiffuse: { value: null }, tDepth: { value: depthRT.texture }, focus: { value: 10 }, range: { value: 10 }, maxR: { value: 0 }, dbg: { value: Number(Q.get('dofdbg') || 0) }, near: { value: .1 }, far: { value: 2000 }, res: { value: new THREE.Vector2(W, H) } },
  vertexShader: 'varying vec2 vUv; void main(){ vUv = uv; gl_Position = projectionMatrix * modelViewMatrix * vec4(position, 1.); }',
  fragmentShader: `#include <packing>
    uniform sampler2D tDiffuse, tDepth; uniform float focus, range, maxR, near, far, dbg; uniform vec2 res; varying vec2 vUv;
    float vz(vec2 uv){ return -perspectiveDepthToViewZ(unpackRGBAToDepth(texture2D(tDepth, uv)), near, far); }
    float coc(float z){ return clamp(abs(z - focus) / range, 0., 1.) * maxR; }
    void main(){
      vec4 col = texture2D(tDiffuse, vUv); float z = vz(vUv); float c = coc(z);
      if (dbg > 0.) { gl_FragColor = vec4(c / max(maxR, .001), clamp(z / (focus * 3.), 0., 1.), 0., 1.); return; }
      if (c < .6) { gl_FragColor = col; return; }
      vec3 acc = col.rgb; float w = 1.;
      for (int i = 0; i < 32; i++) { float fi = float(i); float r = sqrt((fi + .5) / 32.) * c; float a = fi * 2.39996;
        vec2 uv = vUv + vec2(cos(a), sin(a)) * r / res; float zs = vz(uv); float ww = zs >= z ? 1. : clamp(coc(zs) / max(r, .001), 0., 1.);
        acc += texture2D(tDiffuse, uv).rgb * ww; w += ww; }
      gl_FragColor = vec4(acc / w, col.a); }`,
});
dofPass.uniforms.tDepth.value = depthRT.texture; // ShaderPass clones uniforms, which detaches the render-target texture
dofPass.enabled = false; composer.addPass(dofPass);
const bloom = new UnrealBloomPass(new THREE.Vector2(W, H), .3, .5, .92); composer.addPass(bloom); composer.addPass(new OutputPass());
const gradePass = new ShaderPass({
  uniforms: { tDiffuse: { value: null }, sat: { value: style.saturate ?? 1.12 }, con: { value: style.contrast ?? 1.05 }, bri: { value: style.brightness ?? 1.0 } },
  vertexShader: 'varying vec2 vUv; void main(){ vUv = uv; gl_Position = projectionMatrix * modelViewMatrix * vec4(position, 1.); }',
  fragmentShader: `uniform sampler2D tDiffuse; uniform float sat, con, bri; varying vec2 vUv;
    void main(){
      vec4 c = texture2D(tDiffuse, vUv);
      vec3 rgb = c.rgb * bri;
      float l = dot(rgb, vec3(0.2126, 0.7152, 0.0722));
      rgb = mix(vec3(l), rgb, sat);
      rgb = (rgb - 0.5) * con + 0.5;
      gl_FragColor = vec4(clamp(rgb, 0.0, 1.0), c.a); }`,
});
gradePass.enabled = GRADE && ((style.saturate ?? 1.12) !== 1 || (style.contrast ?? 1.05) !== 1 || (style.brightness ?? 1) !== 1);
composer.addPass(gradePass);
const GPU_GRADED = POST && gradePass.enabled;
let activeAnimeBg = null;
const animeCanvas = document.createElement('canvas'); animeCanvas.width = W; animeCanvas.height = H;
const animeCtx = animeCanvas.getContext('2d');
const animeTex = new THREE.CanvasTexture(animeCanvas);
animeTex.colorSpace = THREE.SRGBColorSpace;
animeTex.minFilter = THREE.LinearFilter; animeTex.magFilter = THREE.LinearFilter;
const draw3d = () => {
  if (!POST) return renderer.render(scene, camera);
  if (dofPass.enabled) { const ov = scene.overrideMaterial, bg = scene.background; scene.overrideMaterial = depthMat; scene.background = null; const cc = renderer.getClearColor(new THREE.Color()), ca = renderer.getClearAlpha(); renderer.setRenderTarget(depthRT); renderer.setClearColor(0xffffff, 1); renderer.clear(); renderer.render(scene, camera); renderer.setRenderTarget(null); renderer.setClearColor(cc, ca); scene.overrideMaterial = ov; scene.background = bg; }
  composer.render();
};

const skyU = { top: { value: new THREE.Color() }, hor: { value: new THREE.Color() }, bot: { value: new THREE.Color() } };
const sky = new THREE.Mesh(new THREE.SphereGeometry(900, 32, 16), new THREE.ShaderMaterial({ side: THREE.BackSide, depthWrite: false, fog: false, uniforms: skyU,
  vertexShader: 'varying vec3 vP; void main(){ vP = normalize(position); gl_Position = projectionMatrix*modelViewMatrix*vec4(position,1.); }',
  fragmentShader: 'uniform vec3 top,hor,bot; varying vec3 vP; void main(){ float h=vP.y; vec3 c = h>0. ? mix(hor,top,pow(clamp(h*1.6,0.,1.),.55)) : mix(hor,bot,clamp(-h*4.,0.,1.)); gl_FragColor=vec4(c,1.); }' }));
sky.renderOrder = -1; markNoInk(sky); scene.add(sky);
const stars = (() => { const g = new THREE.BufferGeometry(); const r = rng(77); const p = []; for (let i = 0; i < 1500; i++) { const th = r() * Math.PI * 2, ph = Math.acos(r() * .95); p.push(800 * Math.sin(ph) * Math.cos(th), 800 * Math.cos(ph), 800 * Math.sin(ph) * Math.sin(th)); } g.setAttribute('position', new THREE.Float32BufferAttribute(p, 3)); return new THREE.Points(g, new THREE.PointsMaterial({ color: '#cfe0ff', size: 2.2 * SCALE, sizeAttenuation: false, fog: false })); })();
markNoInk(stars); scene.add(stars);
const moon = new THREE.Mesh(new THREE.SphereGeometry(18, 24, 16), new THREE.MeshBasicMaterial({ color: '#f4f1d0', fog: false })); moon.position.set(-260, 300, -600); markNoInk(moon); scene.add(moon);
const clouds = new THREE.Group(); scene.add(clouds);
{ const r = rng(5); const cm = new THREE.MeshStandardMaterial({ color: '#ffffff', roughness: 1, emissive: '#dfe9ff', emissiveIntensity: .35, fog: false });
  for (let i = 0; i < 12; i++) { const g = new THREE.Group(); const a = r() * Math.PI * 2; const d = 380 + r() * 200; g.position.set(Math.cos(a) * d, 70 + r() * 70, Math.sin(a) * d); for (let j = 0; j < 5; j++) { const s = new THREE.Mesh(new THREE.SphereGeometry(18 + r() * 14, 10, 8), cm); s.position.set((j - 2) * 20 + r() * 8, r() * 10, r() * 10); s.scale.y = .6; g.add(s); } g.lookAt(0, g.position.y, 0); clouds.add(g); }
  clouds.userData.mat = cm; markNoInk(clouds); }
const mainFog = new THREE.Fog('#a8d0ff', 70, 320);
scene.fog = mainFog;
const hemi = new THREE.HemisphereLight('#cfe6ff', '#6f6a5c', 1.6); scene.add(hemi);
const sun = new THREE.DirectionalLight('#fff3dc', 3.2); sun.castShadow = true; sun.shadow.mapSize.setScalar(QS === 'low' ? 512 : 1024); sun.shadow.bias = -.0004; sun.shadow.normalBias = .03; sun.shadow.radius = QS === 'low' ? 1 : 2.5; scene.add(sun, sun.target);
const nightFill = new THREE.PointLight('#6b8cff', 0, 40, 1.2); scene.add(nightFill);

// ============================================================== sets
const SETCACHE = {};
// Sets never move their meshes after building, so opaque leaf meshes that share a material (and shadow flags)
// are baked into one geometry: same pixels, far fewer draw calls in the main and shadow passes. ?merge=0 disables.
const MERGE = Q.get('merge') !== '0'; const MERGE_STATS = { before: 0, after: 0, skip: {}, singles: 0 };
function mergeStatic(root) {
  root.updateMatrixWorld(true); const inv0 = root.matrixWorld.clone().invert(); const buckets = new Map(); let total = 0;
  root.traverse(o => {
    if (!o.isMesh) return; total++;
    const m = o.material, g = o.geometry;
    const why = o.children.length ? 'children' : !o.visible ? 'hidden' : o.renderOrder ? 'renderOrder' : (o.isInstancedMesh || o.isSkinnedMesh) ? 'special' : Array.isArray(m) ? 'multimat' : m.transparent ? 'transparent' : !m.isMeshStandardMaterial ? 'material' : (!g.attributes.position || !g.attributes.normal || !g.attributes.uv || Object.keys(g.attributes).length !== 3) ? 'attributes' : null;
    if (why) { MERGE_STATS.skip[why] = (MERGE_STATS.skip[why] || 0) + 1; return; }
    const mat = inv0.clone().multiply(o.matrixWorld); if (mat.determinant() <= 0) { MERGE_STATS.skip.mirrored = (MERGE_STATS.skip.mirrored || 0) + 1; return; }
    const k = m.uuid + (o.castShadow ? 'c' : '') + (o.receiveShadow ? 'r' : ''); if (!buckets.has(k)) buckets.set(k, []); buckets.get(k).push({ o, mat });
  });
  let merged = 0;
  for (const list of buckets.values()) {
    if (list.length < 2) { MERGE_STATS.singles++; continue; }
    const parts = list.map(({ o, mat }) => { const g = (o.geometry.index ? o.geometry.toNonIndexed() : o.geometry.clone()); g.applyMatrix4(mat); return g; });
    const n = parts.reduce((a, g) => a + g.attributes.position.count, 0); const out = new THREE.BufferGeometry();
    for (const [name, size] of [['position', 3], ['normal', 3], ['uv', 2]]) { const arr = new Float32Array(n * size); let off = 0; for (const g of parts) { arr.set(g.attributes[name].array, off); off += g.attributes[name].array.length; } out.setAttribute(name, new THREE.BufferAttribute(arr, size)); }
    out.computeBoundingSphere(); out.computeBoundingBox();
    const { o: first } = list[0]; const mm = new THREE.Mesh(out, first.material); mm.castShadow = first.castShadow; mm.receiveShadow = first.receiveShadow; mm.matrixAutoUpdate = false;
    for (const { o } of list) { o.parent.remove(o); o.geometry.dispose(); } parts.forEach(g => g.dispose()); root.add(mm); merged += list.length - 1;
  }
  MERGE_STATS.before += total; MERGE_STATS.after += total - merged;
}
function getSet(name, opts = {}) {
  const key = name + JSON.stringify(opts);
  if (SETCACHE[key]) return SETCACHE[key];
  const f = SETS[name]; if (!f) { warn(`unknown set "${name}" — using studio`); return getSet('studio', opts); }
  const s = f(opts); s.name = name; if (MERGE) mergeStatic(s.group); s.group.visible = false; scene.add(s.group); SETCACHE[key] = s; return s;
}
const spotOf = (set, name) => set.spots?.[name];

// ============================================================== cast
const CAST = {};
function castMember(name, shotSpec = null) {
  if (CAST[name]) return CAST[name];
  let spec = story.cast?.[name] ? { ...story.cast[name] } : (shotSpec ? { ...shotSpec } : null);
  if (!spec) { if (PRESETS[name]) spec = { preset: name }; else spec = randomSpec(hash(name)); }
  if (!spec.rig && !(spec.preset && PRESETS[spec.preset]?.rig)) spec.rig = DEFAULT_RIG;
  const c = makeCharacter(spec, name); c.root.visible = false; scene.add(c.root); CAST[name] = c; return c;
}
const NPCS = [];
function npc(i) { while (NPCS.length <= i) { const sp = randomSpec(1000 + NPCS.length * 7919 + (story.seed || 0)); if (!sp.rig) sp.rig = DEFAULT_RIG; const c = makeCharacter(sp, 'npc' + NPCS.length); c.root.visible = false; scene.add(c.root); NPCS.push(c); } return NPCS[i]; }

// ============================================================== build per-shot plans
const yawToward = (from, to) => Math.atan2(to.x - from.x, to.z - from.z) * 180 / Math.PI;
const FACING = { front: 0, camera: 0, back: 180, away: 180, left: -90, right: 90 };
function resolvePos(spec, set, fallback) {
  if (Array.isArray(spec)) return toV(spec);
  if (typeof spec === 'string') { const sp = spotOf(set, spec); if (sp) return toV(sp.pos); warn(`spot "${spec}" not found in set ${set.name}`); }
  return fallback ? fallback.clone() : V();
}
function makePlans() {
  for (const sh of SHOTS) {
    const rawOpts = { ...(sh.setOpts || {}) };
    if (rawOpts.collapseAt != null && typeof rawOpts.collapseAt !== 'number') {
      rawOpts.collapseAt = +(Math.max(0, T(rawOpts.collapseAt, sh) - sh.start)).toFixed(3);
    }
    sh.setOptsResolved = rawOpts;
    sh.set = getSet(sh.set || 'studio', rawOpts);
    sh.actors = {};
    const castEntries = Object.entries(sh.cast || {});
    // pass 1: positions
    for (const [name, a] of castEntries) {
      const c = castMember(name, a); const sp = typeof a.spot === 'string' ? spotOf(sh.set, a.spot) : null;
      const pos = a.at ? toV(a.at) : sp ? toV(sp.pos) : resolvePos(null, sh.set, V(0, 0, 6));
      const base = a.base || (sp?.seat != null ? 'sit' : sp?.bed != null ? 'lie' : 'idle');
      sh.actors[name] = { c, a, pos, yaw: 0, base, baseOpts: { seat: a.seat ?? sp?.seat, bed: a.bed ?? sp?.bed, recline: a.recline ?? sp?.recline }, spotYaw: sp?.yaw, ph: (hash(name) % 1000) / 160 };
    }
    // pass 2: facing + timeline
    for (const [name, A] of Object.entries(sh.actors)) {
      const a = A.a;
      const faceIsExpr = typeof a.face === 'string' && Boolean(EXPRESSIONS[a.face]);
      const f = (!faceIsExpr && a.face != null ? a.face : a.facing) ?? (A.spotYaw != null ? A.spotYaw : 'front');
      A.yaw = faceYaw(f, A.pos, sh, A.yaw);
      // timeline events
      const initExpr = a.expr || (faceIsExpr ? a.face : null) || A.c.spec.expr || 'smile';
      A.moves = []; A.turns = []; A.acts = []; A.exprs = [{ t: -1, e: initExpr }]; A.bases = [{ t: -1, b: A.base, o: A.baseOpts }]; A.vis = [];
      let cur = A.pos.clone(), curYaw = A.yaw;
      const list = (a.do || []).map(d => ({ ...d, name: d.do || d.a || d.action }));
      list.forEach(d => d._t = T(d.at, sh));
      list.sort((x, y) => x._t - y._t);
      for (const d of list) {
        const t0 = d._t; const n = d.name;
        if (d.expr) A.exprs.push({ t: t0, e: d.expr });
        if (!n) continue;
        if (['walk', 'run', 'sneak', 'move', 'slide'].includes(n)) {
          const to = d.to ? resolveTarget(d.to, sh, cur) : cur.clone().add(V(0, 0, 3)); const dist = to.distanceTo(cur);
          const sp = n === 'run' ? 9 : n === 'sneak' ? 2.2 : n === 'slide' ? 8 : 4.6; const dur = D(d, sh, t0, Math.max(.25, dist / sp));
          const dir = yawToward(cur, to);
          A.moves.push({ t0, t1: t0 + dur, from: cur.clone(), to, kind: n === 'move' ? 'walk' : n, yaw: dist > .05 ? dir : curYaw, endYaw: d.face != null ? faceYaw(d.face, to, sh, dir) : (dist > .05 ? dir : curYaw) });
          cur = to; curYaw = A.moves[A.moves.length - 1].endYaw; continue;
        }
        if (n === 'turn') { const y = faceYaw(d.to ?? d.face ?? 'front', cur, sh, curYaw); A.turns.push({ t0, t1: t0 + (d.dur ?? .3), from: curYaw, to: y }); curYaw = y; continue; }
        if (['sit', 'stand', 'lie', 'idle', 'float'].includes(n)) { A.bases.push({ t: t0, b: n === 'stand' ? 'idle' : n, o: { seat: d.seat ?? A.baseOpts.seat, bed: d.bed ?? A.baseOpts.bed, recline: d.recline } }); continue; }
        if (n === 'appear' || n === 'vanish' || n === 'hide' || n === 'show') { A.vis.push({ t: t0, on: n === 'appear' || n === 'show', pop: n === 'appear' || n === 'vanish' }); continue; }
        if (n === 'expr') { A.exprs.push({ t: t0, e: d.face || d.expr || 'smile' }); continue; }
        if (!ACTIONS[n]) { warn(`unknown action "${n}" for ${name} in shot ${sh.si + 1}`); continue; }
        const defDur = { clap: 1.0, wave: 1.2, bow: .6, jump: .55, slam: .5, shrug: .8, yawn: 1.4, fall: .6, faint: .7, spin: .6, nod: .6, headshake: .7, stretch: 1.2, talk: 1.5 }[n] ?? 1.0;
        A.acts.push({ n, t0, dur: D(d, sh, t0, defDur), p: d, fade: d.fade ?? (['fall', 'faint', 'spin', 'jump'].includes(n) ? .02 : .12), hold: !!d.hold });
      }
      A.exprs.sort((x, y) => x.t - y.t);
      if (a.hold) attachHeld(A, a.hold);
    }
    // extras
    sh.walkers = 0; sh.crowd = null;
    const ex = sh.extras || {};
    if (ex.walkers) sh.walkers = ex.walkers;
    if (ex.crowd) sh.crowd = planCrowd(ex.crowd, sh);
    // props (collect async ready promises for .glb assets)
    sh.props = (sh.props || []).map(p0 => {
      const p = { ...p0 };
      if (p.fireAt != null && typeof p.fireAt !== 'number') {
        p.fireAt = +(Math.max(0, T(p.fireAt, sh) - sh.start)).toFixed(3);
      }
      const pr = makeProp(p.type, p);
      if (!pr) { warn(`unknown prop "${p.type}"`); return null; }
      if (pr.ready) PENDING_ASSETS.push(pr.ready);
      pr.obj.visible = false; scene.add(pr.obj);
      const pos = resolvePos(p.at ?? p.spot, sh.set, V(0, 0, 4));
      const yaw = p.yaw != null ? p.yaw : (p.rotY != null ? p.rotY * 180 / Math.PI : 0);
      return { pr, spec: p, pos, yaw, mv: p.move ? { to: resolveTarget(p.move.to, sh, pos), t0: T(p.move.at ?? 0, sh), dur: p.move.dur ?? 1 } : null };
    }).filter(Boolean);
    const extraWfx = (sh.worldFx || []).map(w => ({ worldFx: w.type || w.worldFx, pos: w.pos || w.at, at: w.start ?? w.atTime ?? 0, dur: w.dur, scale: w.scale, loop: w.loop, color: w.color, on: w.on, y: w.y }));
    sh.fx = [...(sh.fx || []), ...extraWfx].map(f => ({ ...f, _t: T(f.at, sh) }));
    sh.cam = beatCamera(sh, SHOTS[sh.si - 1]);
  }
}
// ---- story-beat camera: "beat" picks a camera that fits the moment; anything set in "camera" wins.
// Exterior and interior versions differ, so moves never fly through walls. "focus" (background blur) only on beats that need it.
const BEATS = {
  establish: { ext: { move: 'crane-arc', angle: 'high', shot: 'wide' }, int: { move: 'settle-push', angle: 'high', shot: 'full' } },
  rule:      { ext: { move: 'low-push', angle: 'low', shot: 'full' }, int: { move: 'low-push', angle: 'eye', shot: 'full' } },
  reveal:    { ext: { move: 'pullback-reveal', shot: 'full' }, int: { move: { move: 'reveal', amount: .45, ease: 'settle' }, shot: 'full' } },
  realize:   { ext: { move: 'fast-push', shot: 'medium', focus: .7 }, int: { move: 'fast-push', shot: 'medium', focus: .7 } },
  fear:      { ext: { move: 'dolly-zoom', shot: 'medium', focus: .8 }, int: { move: 'dolly-zoom', shot: 'medium', focus: .8 } },
  tension:   { ext: { move: 'creep-up', angle: 'low', shot: 'full', focus: .5 }, int: { move: { move: 'push', amount: .3, ease: 'ramp' }, angle: 'low', shot: 'full', focus: .5 } },
  search:    { ext: { move: 'truck-through', angle: 'high', shot: 'wide' }, int: { move: 'track-right', shot: 'full' } },
  chase:     { ext: { move: 'flyby-right', shot: 'full' }, int: { move: 'track-right', shot: 'full' } },
  awe:       { ext: { move: 'drone-rise', angle: 'low', shot: 'wide' }, int: { move: 'creep-up', angle: 'low', shot: 'full' } },
  crowd:     { ext: { move: 'truck-through', angle: 'high', shot: 'wide', on: 'crowd' }, int: { move: 'track-right', angle: 'high', shot: 'wide', on: 'crowd' } },
  calm:      { ext: { move: 'settle-push', shot: 'medium', focus: .5 }, int: { move: 'settle-push', shot: 'medium', focus: .5 } },
  sfx:       { ext: { move: 'fast-push', shot: 'close', focus: .7 }, int: { move: 'fast-push', shot: 'close', focus: .7 } },
  overhead:  { ext: { move: 'top-down', angle: 'top', shot: 'full' }, int: { move: 'top-down', angle: 'top', shot: 'full' } },
  punchline: { ext: { move: 'static', shot: 'full', crash: { at: '#last', shot: 'close', dur: .3 } }, int: { move: 'static', shot: 'full', crash: { at: '#last', shot: 'close', dur: .3 } } },
};
function beatCamera(sh, prev) {
  const cam = { ...(sh.camera || {}) }; const b = BEATS[sh.beat];
  if (sh.beat && !b) warn(`unknown beat "${sh.beat}" in shot ${sh.si + 1} (beats: ${Object.keys(BEATS).join(', ')})`);
  if (b) {
    const d = sh.set.interior ? b.int : b.ext;
    for (const [k, v] of Object.entries(d)) if (cam[k] == null) cam[k] = k === 'crash' ? { ...v, at: v.at === '#last' ? '#' + (sh.lines_.length - 1) : v.at } : v;
    // transition: carry motion across a change of place or time, unless the shot sets its own
    if (sh.in == null && prev) { const moodNow = sh.mood || 'day', moodPrev = prev.mood || 'day'; if (moodNow !== moodPrev) sh.in = 'spin'; else if (prev.set !== sh.set) sh.in = 'zoomthrough'; }
  }
  return cam;
}
// ---- fit any move to the place: big flying moves become room-sized indoors, close shots get gentler translations
const INTERIOR_SWAP = { rise: { move: 'crane-up', amount: .35 }, swoop: { move: 'arc-right', amount: .4 }, 'fly-in': { move: 'push', amount: .3, ease: 'settle' }, 'flyby-left': { move: 'track-left', amount: .4 }, 'flyby-right': { move: 'track-right', amount: .4 }, 'spiral-up': { move: 'orbit-right', amount: .35 }, 'spiral-down': { move: 'orbit-left', amount: .35 } };
const TRANSLATES = new Set(['push', 'pull', 'track-left', 'track-right', 'arc-left', 'arc-right', 'crane-up', 'crane-down', 'dolly-zoom', 'reveal', 'flyby-left', 'flyby-right', 'orbit-left', 'orbit-right']);
function fitMoves(sh) {
  if (sh._fit) return sh._fit; const c = sh.cam; const tight = ['close', 'extreme'].includes(c.shot); const inside = !!sh.set.interior;
  const list = moveList(c).map(m => {
    let x = { ...m }; if (c.fit === false) return x;
    if (x.keep) return x;
    if (x.ref) { const dur = sh.end - sh.start; x.amount = (x.amount ?? (MOVE_AMOUNT[x.move] ?? .2)) * Math.min(1.6, dur / x.ref) * (typeof c.move === 'string' && c.amount != null ? c.amount : 1) * (style.cameraSpeed ?? 1); return x; } // reference speed
    if (inside && INTERIOR_SWAP[x.move]) x = { ...INTERIOR_SWAP[x.move], ease: x.ease };
    const base = x.amount ?? (MOVE_AMOUNT[x.move] ?? .2); let k = 1;
    if (inside && TRANSLATES.has(x.move)) k *= .7; if (tight && TRANSLATES.has(x.move)) k *= .6;
    if (k !== 1) x.amount = base * k; return x;
  });
  return (sh._fit = list);
}
function faceYaw(f, pos, sh, cur = 0) {
  if (typeof f === 'number') return f;
  if (Array.isArray(f)) return yawToward(pos, V(f[0], 0, f[f.length - 1]));
  if (FACING[f] != null) return FACING[f];
  if (typeof f === 'string' && sh.actors?.[f]) return yawToward(pos, sh.actors[f].pos);
  if (typeof f === 'string' && spotOf(sh.set, f)) return yawToward(pos, toV(spotOf(sh.set, f).pos));
  return cur;
}
function resolveTarget(to, sh, cur) {
  if (Array.isArray(to)) return toV(to);
  if (typeof to === 'string') { if (sh.actors[to]) { const p = sh.actors[to].pos.clone(); const dir = cur.clone().sub(p).setY(0).normalize(); return p.add(dir.multiplyScalar(2.6)); } const sp = spotOf(sh.set, to); if (sp) return toV(sp.pos); }
  if (to && typeof to === 'object' && to.dx != null) return cur.clone().add(V(to.dx || 0, 0, to.dz || 0));
  warn(`unknown move target ${JSON.stringify(to)}`); return cur.clone();
}
const HELD = [];
function attachHeld(A, h) {
  const spec = typeof h === 'string' ? { type: h } : h; const pr = makeProp(spec.type, spec); if (!pr) { warn(`unknown held prop ${spec.type}`); return; }
  const arm = spec.arm === 'L' ? A.c.armL : A.c.armR; const hold = pr.hold || { pos: [0, 0, .4], rot: [0, 0, 0] };
  pr.obj.position.set(...hold.pos); pr.obj.rotation.set(...hold.rot); arm.userData.hand.add(pr.obj); pr.obj.visible = false;
  HELD.push(pr); A.held = pr; A.heldArm = spec.arm === 'L' ? 'aL' : 'aR'; A.holdPose = spec.pose !== false;
}
function planCrowd(cs, sh) {
  const n = cs.n || 24, rows = cs.rows || Math.ceil(n / 7), per = Math.ceil(n / rows), sp = cs.spacing || 2.7;
  const center = toV(cs.center || sh.set.crowd?.center || [0, 0, 14]); const yaw = cs.yaw ?? sh.set.crowd?.yaw ?? 180; const r = rng(7 + (cs.seed || 0));
  const members = []; let i = 0;
  const fw = V(Math.sin(deg(yaw)), 0, Math.cos(deg(yaw))), side = V(Math.cos(deg(yaw)), 0, -Math.sin(deg(yaw)));
  for (let row = 0; row < rows; row++) for (let k = 0; k < per && i < n; k++, i++) {
    let x = (k - (per - 1) / 2) * sp + (row % 2) * sp * .45 + (r() - .5) * .5;
    if (cs.aisle !== false && Math.abs(x) < 1.7) x = Math.sign(x || 1) * 1.7 + x * .3;
    const p = center.clone().add(side.clone().multiplyScalar(x)).add(fw.clone().multiplyScalar(-row * 2.4 + (r() - .5) * .5));
    members.push({ c: npc(i + (cs.offset || 0)), pos: p, yaw: yaw + (r() - .5) * 8, ph: r() * 6 });
  }
  const acts = (Array.isArray(cs.do) ? cs.do : []).map(d => ({ n: d.do || d.a, t0: T(d.at, sh), dur: D(d, sh, T(d.at, sh), 1e3), p: d, fade: .12, expr: d.expr })).filter(a => ACTIONS[a.n] || warn(`unknown crowd action ${a.n}`));
  return { members, acts, expr: cs.expr || 'smile', tint: cs.tint };
}

// ============================================================== per-frame actor evaluation
function evalActor(A, t, sh) {
  const c = A.c; let pos = A.pos.clone(), yaw = A.yaw, moving = null;
  for (const m of A.moves) { if (t < m.t0) break; const k = clamp((t - m.t0) / (m.t1 - m.t0)); pos = m.from.clone().lerp(m.to, m.kind === 'slide' ? E.out(k) : k); if (t < m.t1) { moving = m; yaw = m.yaw; } else yaw = m.endYaw; }
  for (const tr of A.turns) { if (t < tr.t0) break; let d = ((tr.to - tr.from + 540) % 360) - 180; yaw = tr.from + d * E.inout(clamp((t - tr.t0) / (tr.t1 - tr.t0))); }
  let bs = A.bases[0]; for (const b of A.bases) if (t >= b.t) bs = b;
  const P = REST();
  blend(P, (BASES[bs.b] || BASES.idle)(t, A.ph, bs.o || {}), 1);
  if (moving) blend(P, (BASES[moving.kind === 'run' ? 'run' : 'walk'])(t, A.ph), clamp(Math.min((t - moving.t0) / .12, (moving.t1 - t) / .12)) || 1);
  if (moving?.kind === 'sneak') blend(P, ACTIONS.sneak(t - moving.t0, 0, {}), 1);
  let faceOverride = null, talk = false;
  for (const a of A.acts) {
    const lt = t - a.t0; if (lt < 0 || (lt > a.dur + a.fade && !a.hold)) continue;
    const w = a.hold && lt > a.dur ? 1 : Math.min(clamp(lt / Math.max(.01, a.fade)), clamp((a.dur - lt) / Math.max(.01, a.fade) + (lt > a.dur ? 0 : 0)));
    const part = ACTIONS[a.n](lt, clamp(lt / a.dur), a.p, { t, dur: a.dur, ph: A.ph });
    blend(P, part, a.hold && lt > a.dur ? 1 : w);
    if (part._face && w > .5) faceOverride = part._face; if (part._talk && w > .2) talk = true;
  }
  if (A.held && A.holdPose && !A.acts.some(a => t >= a.t0 && t <= a.t0 + a.dur)) { const arm = A.heldArm; P[arm][0] = lerp(P[arm][0], -1.0, .85); }
  // say bubbles drive talking too
  if (sh.fx.some(f => f.say != null && (f.on === A.c.name) && t >= f._t && t <= f._t + (f.dur ?? 1.4))) talk = true;
  // visibility pop
  let vis = !(A.a.hidden || (A.vis.length && A.vis[0].on)), sc = 1; for (const v of A.vis) if (t >= v.t) { vis = v.on; if (v.pop) { const k = clamp((t - v.t) / .22); if (v.on) sc = Math.max(.001, E.back(k)); else if (k < 1) { vis = true; sc = Math.max(.001, 1 - E.in(k)); } } }
  P.scale = sc * (A.a.size ?? 1); // cast "size": scale the whole character (e.g. 0.45 to fit in a backpack)
  // leg length: cast "legs" sets the start; {"do": "grow"|"shrink", "to": 12, "dur": 1.5} animates it
  let L = A.a.legs ?? 1; for (const a of A.acts) if ((a.n === 'grow' || a.n === 'shrink') && t >= a.t0) { const from = a.p.from ?? L; L = lerp(from, a.p.to ?? from, E.inout(clamp((t - a.t0) / Math.max(.01, a.dur)))); }
  setLegs(c, L); A.legNow = L; if (A.legMeasured == null) A.legMeasured = L;
  applyPose(c, P);
  c.root.position.copy(pos); c.root.rotation.set(0, deg(yaw), 0); c.root.visible = vis;
  // face
  let ex = A.exprs[0].e; for (const e of A.exprs) if (t >= e.t) ex = e.e;
  if (faceOverride) ex = faceOverride;
  const blinkP = 2.6 + (A.ph % 1.3); const bt = (t + A.ph) % blinkP; const blink = A.a.blink !== false && bt < .1;
  const mouthOpen = talk && (Math.sin(t * 17 + A.ph) + .5 * Math.sin(t * 29) > .1);
  applyFace(c, ex, { blink, mouthOpen });
  const tint = EXPRESSIONS[ex]?.tint; setTint(c, tint || A.a.tint, tint ? .5 : A.a.tint ? .4 : 0);
  if (A.held) A.held.obj.visible = vis;
  if (c.halo) c.halo.rotation.z = t * 1.1;
  A.now = { pos, yaw };
}
function evalCrowd(cr, t) {
  for (const m of cr.members) {
    const c = m.c; c.root.visible = true; const P = REST(); blend(P, BASES.idle(t, m.ph), 1); let ex = cr.expr, talk = false;
    for (const a of cr.acts) { const lt = t - a.t0 - m.ph * .012; if (lt < 0 || lt > a.dur + a.fade) continue; const w = Math.min(clamp(lt / a.fade), clamp((a.dur - lt) / a.fade)); const part = ACTIONS[a.n](lt + m.ph, clamp(lt / a.dur), a.p, {}); blend(P, part, w); if (a.expr && lt >= 0) ex = a.expr; if (part._face) ex = part._face; if (part._talk) talk = true; }
    applyPose(c, P); c.root.position.copy(m.pos); c.root.rotation.set(0, deg(m.yaw), 0);
    applyFace(c, ex, { blink: ((t + m.ph) % 3.1) < .1, mouthOpen: talk && Math.sin(t * 15 + m.ph) > 0 });
    const tint = EXPRESSIONS[ex]?.tint || cr.tint; setTint(c, tint, tint ? .5 : 0);
  }
}
function evalWalkers(n, t, set, offset = 0) {
  const z = set.walkZone || { x: [-14, 14], z: [-10, 2] };
  for (let i = 0; i < n; i++) {
    const c = npc(i + offset); const r = rng(500 + i); const zz = z.z[0] + r() * (z.z[1] - z.z[0]); const dir = r() < .5 ? 1 : -1; const sp = 2.2 + r() * 1.2; const span = z.x[1] - z.x[0];
    const x = z.x[0] + (((r() * span + dir * sp * t) % span) + span) % span;
    const P = REST(); blend(P, BASES.walk(t, r()), 1); applyPose(c, P);
    c.root.position.set(x, set.name === 'street' ? .3 : 0, zz); c.root.rotation.set(0, dir * Math.PI / 2, 0); c.root.visible = true; applyFace(c, 'smile', {}); setTint(c, null, 0);
  }
}

// ============================================================== camera
const SHOTSIZE = { extreme: { S: 2.6, k: 'head', o: -.1 }, close: { S: 4.0, k: 'head', o: -.55 }, medium: { S: 6.8, k: 'head', o: -1.5 }, cowboy: { S: 8.6, k: 'head', o: -2.4 }, full: { S: 10.5, k: 'feet', o: 3.3 }, wide: { S: 16, k: 'feet', o: 4.8 }, establishing: { S: 28, k: 'feet', o: 7 } };
const FROM = { front: 0, 'front-left': -35, 'front-right': 35, left: -80, right: 80, behind: 180, back: 180, 'behind-left': -150, 'behind-right': 150 };
function anchorOf(name, sh, t) {
  const A = sh.actors[name]; if (!A) return null;
  if (!A.headOff) { // pose at shot start to measure head offset
    A.legMeasured = null; evalActor(A, sh.start + .001, sh); A.legMeasured = A.legNow; A.c.root.updateMatrixWorld(true); const hp = new THREE.Vector3(); A.c.neck.localToWorld(hp.set(0, .6, 0)); A.headOff = hp.sub(A.c.root.position); evalActor(A, t, sh); A.nowT = t;
  }
  const pos = A.now && A.nowT === t ? A.now.pos : null;
  const p = pos || A.pos; const head = p.clone().add(A.headOff), feet = p.clone(); if (A.legNow != null && A.legMeasured != null) head.y += (A.legNow - A.legMeasured) * 2;
  if (A.headOff.y < 3) feet.y = Math.max(feet.y, head.y - .4); // lying/reclined: the body is up on the bed, not on the floor
  return { feet, head, yaw: A.yaw };
}
function targetsOf(on, sh, t) {
  const list = Array.isArray(on) && typeof on[0] !== 'number' ? on : [on];
  const out = [];
  for (const o of list) {
    if (o == null) continue;
    if (Array.isArray(o)) { const p = toV(o); out.push({ feet: p.clone().setY(p.y - 2.6), head: p, yaw: 0 }); continue; }
    if (o === 'crowd' && sh.crowd) { const ms = sh.crowd.members; const c = ms.reduce((a, m) => a.add(m.pos), V()).multiplyScalar(1 / ms.length); out.push({ feet: c, head: c.clone().add(V(0, 4.6, 0)), yaw: sh.crowd.members[0].yaw, spread: 10 }); continue; }
    const a = anchorOf(o, sh, t); if (a) { out.push(a); continue; }
    const sp = spotOf(sh.set, o); if (sp) { const p = toV(sp.pos); out.push({ feet: p, head: p.clone().add(V(0, 4.6, 0)), yaw: sp.yaw || 0 }); continue; }
    warn(`camera target "${o}" not found in shot ${sh.si + 1}`);
  }
  if (!out.length) out.push({ feet: V(0, 0, 5), head: V(0, 4.6, 5), yaw: 0 });
  return out;
}
function frameShot(spec, sh, t, fovIn) {
  const tg = targetsOf(spec.on ?? Object.keys(sh.actors)[0] ?? 'crowd', sh, t);
  const feet = tg.reduce((a, x) => a.add(x.feet), V()).multiplyScalar(1 / tg.length);
  const head = tg.reduce((a, x) => a.add(x.head), V()).multiplyScalar(1 / tg.length);
  let spread = 0; for (const a of tg) for (const b of tg) spread = Math.max(spread, Math.hypot(a.feet.x - b.feet.x, a.feet.z - b.feet.z)); spread = Math.max(spread, tg[0].spread || 0);
  const size = SHOTSIZE[spec.shot || (tg.length > 1 ? 'full' : 'full')] || SHOTSIZE.full;
  let S = size.S; if (tg.length > 1 || spread) S = Math.max(S, (spread + 4.6) / ASPECT);
  const tall = Math.max(...tg.map(x => x.head.y - x.feet.y)); // long legs: whole-body shots grow to fit the height
  if (size.k === 'feet' && tall > 5.5) S = Math.max(S, (tall + 1.8) * 1.12); // S is the frame height
  const fov = fovIn ?? spec.fov ?? 50;
  const d = (S / 2) / Math.tan(deg(fov / 2));
  const look = size.k === 'head' ? head.clone().add(V(0, size.o, 0)) : feet.clone().add(V(0, tall > 5.5 ? (tall + .6) * .5 : Math.min(size.o, S * .36), 0));
  if (size.k === 'head' && tg.length > 1) look.y = head.y + size.o;
  const yaw = (spec.yaw ?? (tg.length === 1 ? tg[0].yaw : (tg[0].yaw + (tg[1]?.yaw ?? tg[0].yaw)) / 2 * 0)) + (typeof spec.from === 'number' ? spec.from : FROM[spec.from || 'front'] ?? 0) + (spec.side ?? 10);
  const ang = spec.angle || 'eye';
  let dy = { eye: .06 * d, low: -.42 * d, high: .5 * d, top: 1.1 * d, worm: -look.y + .5 }[ang] ?? .06 * d;
  let camY = look.y + dy; if (ang === 'low') camY = Math.max(feet.y + .7, camY);
  const horiz = Math.sqrt(Math.max(d * d * .25, d * d - (camY - look.y) ** 2));
  const pos = V(look.x + Math.sin(deg(yaw)) * horiz, camY, look.z + Math.cos(deg(yaw)) * horiz);
  if (spec.look) look.add(toV(spec.look)); if (spec.offset) pos.add(toV(spec.offset));
  return { pos, look, fov, S };
}
// Camera moves. `move` may be one name or a list (["crane-up", "orbit-right", "push"]) — they stack.
// Default easing is "glide" (never comes to a dead stop, so motion carries across cuts); "inout" = the old feel.
const MOVE_AMOUNT = { push: .22, pull: .22, static: .04, 'zoom-in': .2, 'zoom-out': .2, 'crane-up': .5, 'crane-down': .5, 'track-left': .5, 'track-right': .5, 'orbit-left': .5, 'orbit-right': .5, handheld: 1,
  'arc-left': .5, 'arc-right': .5, rise: 1, swoop: 1, 'fly-in': 1, reveal: 1, 'spiral-up': 1, 'spiral-down': 1, 'tilt-up': 1, 'tilt-down': 1, 'pan-left': .5, 'pan-right': .5, 'dolly-zoom': .5, 'flyby-left': 1, 'flyby-right': 1, elevate: 1, descend: 1,
  'boom-punch': .75, 'dutch-tilt': 10, 'pendulum': 1, 'orbit-full': 1, 'rocket-pull': 1.2, 'snap-double': 1, 'parallax-glide': 1 };
const MOVE_EASE = { rise: 'ramp', swoop: 'settle', 'fly-in': 'settle', reveal: 'glide', 'spiral-up': 'glide', 'spiral-down': 'settle', 'tilt-up': 'ramp', 'flyby-left': 'linear', 'flyby-right': 'linear', 'dolly-zoom': 'inout',
  'boom-punch': 'boom', 'dutch-tilt': 'punch', 'pendulum': 'inout', 'orbit-full': 'glide', 'rocket-pull': 'boom', 'snap-double': 'linear', 'parallax-glide': 'whip' };
const MOVE_BANK = { 'arc-left': 3, 'arc-right': -3, 'spiral-up': -5, 'spiral-down': 5, 'flyby-left': 4, 'flyby-right': -4, 'orbit-left': 1.5, 'orbit-right': -1.5,
  'boom-punch': -2.5, 'pendulum': 5, 'orbit-full': -4, 'parallax-glide': -6, 'rocket-pull': 3 };
const FAST_MOVES = new Set(['rise', 'swoop', 'fly-in', 'spiral-up', 'spiral-down', 'flyby-left', 'flyby-right', 'boom-punch', 'rocket-pull', 'parallax-glide', 'orbit-full']);
// Named recipes measured from viral storytime shorts (first 10 s of the reference: 11 moves). Each expands to stacked moves.
const RECIPES = {
  'low-push':      [{ move: 'push', amount: .18, ease: 'glide' }],                                        // 1. low wide establishing, slow push
  'jump-reframe':  [{ move: 'push', amount: .1, ease: 'snap' }],                                          // 2. quick reframe inside a scene (use with "in": "zoom")
  'crane-arc':     [{ move: 'crane-up', amount: .7, ease: 'glide' }, { move: 'arc-right', amount: .6 }],  // 3. rise while arcing along the street
  'drone-rise':    [{ move: 'rise', amount: 1.2, ease: 'ramp' }, { move: 'arc-right', amount: .4, ease: 'ramp' }], // 4. fly up into the sky, accelerating into the cut
  'fast-push':     [{ move: 'push', amount: .55, ease: 'ramp' }],                                         // 5. accelerating push-in on the subject
  'pullback-reveal': [{ move: 'reveal', amount: .8, ease: 'settle' }],                                    // 6. pull back + up to show the context
  'creep-up':      [{ move: 'tilt-up', amount: .8, ease: 'ramp' }, { move: 'push', amount: .25, ease: 'ramp' }], // 7. low angle, slow creeping push up toward something tall
  'orbit-push':    [{ move: 'orbit-right', amount: .6, ease: 'ramp' }, { move: 'push', amount: .3, ease: 'ramp' }], // 8. circle the subject while closing in
  'top-down':      [{ move: 'zoom-in', amount: .22, ease: 'glide' }, { move: 'orbit-right', amount: .15 }], // 9. overhead (pair with "angle": "top")
  'settle-push':   [{ move: 'push', amount: .14, ease: 'settle' }],                                       // 10. calm interior beat
  'truck-through': [{ move: 'flyby-right', amount: .8, ease: 'linear' }],                                  // 11. lateral move past things
};
// Exact reference camera ("ref-" presets): measured shot by shot from the reference short (22 shots in 38 s, hard cuts only,
// constant-speed moves, no roll, no focus blur). S-numbers are the reference shots each preset was taken from.
Object.assign(RECIPES, {
  // ref = length (s) of the reference shot the move was measured on. Moves run at the reference SPEED:
  // a shorter shot travels a proportionally shorter part of the same path, so the camera never rushes.
  'ref-flight-rise': [{ move: 'elevate', amount: 1.4, ease: 'linear', ref: 3.87 }, { move: 'rise', amount: .45, ease: 'linear', ref: 3.87 }, { move: 'push', amount: .2, ease: 'linear', ref: 3.87 }], // S1
  'ref-pullback':    [{ move: 'reveal', amount: .6, ease: 'linear', ref: 2.13 }],                       // S2
  'ref-creep':       [{ move: 'push', amount: .35, ease: 'linear', ref: 2.47 }, { move: 'tilt-up', amount: .3, ease: 'linear', ref: 2.47 }], // S3
  'ref-topdown':     [{ move: 'zoom-in', amount: .12, ease: 'linear', ref: 1.13 }],                     // S4
  'ref-push-slow':   [{ move: 'push', amount: .1, ease: 'linear', ref: 2.4 }],                          // S5 S8 S10 S12
  'ref-truck':       [{ move: 'track-right', amount: .4, ease: 'linear', ref: 1.5 }],                   // S6
  'ref-flyover':     [{ move: 'push', amount: .45, ease: 'linear', ref: 1.53 }, { move: 'crane-down', amount: .5, ease: 'linear', ref: 1.53 }], // S7
  'ref-push':        [{ move: 'push', amount: .25, ease: 'linear', ref: 1.47 }],                        // S9 S11 S13
  'ref-push-ramp':   [{ move: 'push', amount: .4, ease: 'linear', ref: 1.47 }],                         // S14
  'ref-tilt-up':     [{ move: 'tilt-up', amount: 1, ease: 'linear', ref: 1.27 }],                       // S15
  'ref-elevate':     [{ move: 'elevate', amount: 1, ease: 'linear', ref: 2.67 }],                       // S16-18
  'ref-insert':      [{ move: 'push', amount: .08, ease: 'linear', ref: 1.27 }],                        // S19
  'ref-drone-descend': [{ move: 'descend', amount: 1, ease: 'settle', keep: 1 }, { move: 'orbit-right', amount: .25, ease: 'settle', keep: 1 }], // opener: drone comes down from the sky into the town
  'ref-shake-push':  [{ move: 'push', amount: .3, ease: 'linear', ref: 1.27 }],                         // S20 S21 (fast push; no shake)
  // ---- v2.0 CRAZY BOOM-TYPE 3D CINEMA CAMERA RECIPES (15 calibrated high-impact boom presets — zero framing crops!)
  'boom-slam-in':        [{ move: 'boom-punch', amount: .72, ease: 'boom', keep: 1 }, { move: 'zoom-in', amount: .10, ease: 'punch', keep: 1 }],
  'boom-crane-swoop':    [{ move: 'swoop', amount: .52, ease: 'boom', keep: 1 }, { move: 'arc-right', amount: .48, ease: 'settle', keep: 1 }],
  'boom-orbit-360':      [{ move: 'orbit-full', amount: .55, ease: 'glide', keep: 1 }, { move: 'crane-up', amount: .22, ease: 'inout', keep: 1 }],
  'boom-whip-reveal':    [{ move: 'parallax-glide', amount: .78, ease: 'whip', keep: 1 }, { move: 'push', amount: .22, ease: 'boom', keep: 1 }],
  'boom-dolly-vertigo':  [{ move: 'dolly-zoom', amount: .62, ease: 'boom', keep: 1 }],
  'boom-low-hero':       [{ move: 'crane-up', amount: .55, ease: 'boom', keep: 1 }, { move: 'tilt-up', amount: .32, ease: 'settle', keep: 1 }, { move: 'push', amount: .22, ease: 'boom', keep: 1 }],
  'boom-god-reveal':     [{ move: 'spiral-up', amount: .45, ease: 'settle', keep: 1 }, { move: 'reveal', amount: .42, ease: 'boom', keep: 1 }],
  'boom-spiral-dive':    [{ move: 'spiral-down', amount: .50, ease: 'boom', keep: 1 }, { move: 'push', amount: .22, ease: 'settle', keep: 1 }],
  'boom-snap-zoom':      [{ move: 'snap-double', amount: .85, ease: 'linear', keep: 1 }],
  'boom-parallax-sweep': [{ move: 'flyby-right', amount: .72, ease: 'whip', keep: 1 }, { move: 'orbit-left', amount: .22, ease: 'glide', keep: 1 }],
  'boom-dutch-impact':   [{ move: 'boom-punch', amount: .58, ease: 'punch', keep: 1 }, { move: 'dutch-tilt', amount: 9, ease: 'punch', keep: 1 }],
  'boom-pendulum':       [{ move: 'pendulum', amount: .78, ease: 'inout', keep: 1 }],
  'boom-rocket-pullback':[{ move: 'rocket-pull', amount: .65, ease: 'boom', keep: 1 }, { move: 'crane-up', amount: .28, ease: 'settle', keep: 1 }],
  'boom-portal-push':    [{ move: 'push', amount: .58, ease: 'ramp', keep: 1 }, { move: 'zoom-in', amount: .18, ease: 'ramp', keep: 1 }],
  'boom-over-shoulder':  [{ move: 'arc-left', amount: .48, ease: 'settle', keep: 1 }, { move: 'push', amount: .26, ease: 'boom', keep: 1 }],
});
const moveList = (spec) => (Array.isArray(spec.move) ? spec.move : [spec.move || 'push']).flatMap(m => typeof m === 'string' ? (RECIPES[m] || [{ move: m }]) : (RECIPES[m.move] ? RECIPES[m.move].map(r => ({ ...r, ...m, move: r.move })) : [m]));
function applyMove(F, spec, u) {
  const list = moveList(spec); F.roll = F.roll || 0;
  const rec = !Array.isArray(spec.move) && RECIPES[spec.move];
  for (const m of list) applyOne(F, { ...spec, ...m, amount: rec ? (m.amount ?? 0) * (spec.amount ?? 1) : (m.amount ?? (list.length === 1 ? spec.amount : undefined)), ease: spec.ease ?? m.ease }, u);
  return F;
}
function applyOne(F, spec, u) {
  const move = spec.move || 'push'; const a = spec.amount ?? (MOVE_AMOUNT[move] ?? .2);
  const ez = E[spec.ease || MOVE_EASE[move] || 'glide'] || E.glide; const e = ez(u); const off = F.pos.clone().sub(F.look);
  const perp = V(off.z, 0, -off.x).normalize();
  const bank = spec.bank ?? MOVE_BANK[move]; if (bank) F.roll += bank * Math.sin(Math.PI * clamp(u)) * (spec.amount != null ? spec.amount / (MOVE_AMOUNT[move] || 1) : 1);
  const orbit = (ang) => { const c = Math.cos(ang), s = Math.sin(ang); const o = F.pos.clone().sub(F.look); F.pos = F.look.clone().add(V(o.x * c + o.z * s, o.y, -o.x * s + o.z * c)); };
  switch (move) {
    case 'descend': { const k = 1 - e; F.pos.y += a * F.S * 2.8 * k; F.pos = F.look.clone().add(F.pos.clone().sub(F.look).multiplyScalar(1 + a * .7 * k)); break; }
    case 'elevate': { const h = a * F.S * 1.5 * e; F.pos.y += h; F.look.y += h; break; }
    case 'arc-left': case 'arc-right': orbit(deg(a * 60) * (move === 'arc-right' ? 1 : -1) * lerp(-.5, .5, e)); { const o = F.pos.clone().sub(F.look); F.pos = F.look.clone().add(o.multiplyScalar(lerp(1.12, .9, e))); } break;
    case 'rise': { const h = a * F.S * 2.6; F.pos.y += lerp(0, h, e); F.pos = F.look.clone().add(F.pos.clone().sub(F.look).multiplyScalar(lerp(1, 1 + a * .5, e))); break; }
    case 'swoop': { const h = a * F.S * 1.45, k = 1 - e; F.pos.y += h * k; F.pos = F.look.clone().add(F.pos.clone().sub(F.look).multiplyScalar(1 + a * .55 * k)); orbit(deg(22 * a) * k); break; }
    case 'fly-in': { const k = 1 - e; F.pos = F.look.clone().add(off.clone().multiplyScalar(1 + a * 2.4 * k)); F.pos.y += a * F.S * 1.2 * k; break; }
    case 'reveal': { F.pos = F.look.clone().add(off.clone().multiplyScalar(lerp(1 - Math.min(.32, a * .55), 1 + a * .85, e))); F.pos.y += a * F.S * .45 * e; break; }
    case 'spiral-up': case 'spiral-down': { const up = move === 'spiral-up'; const k = up ? e : 1 - e; orbit(deg(a * 64) * lerp(-.45, .45, e)); F.pos.y += a * F.S * .95 * k; F.pos = F.look.clone().add(F.pos.clone().sub(F.look).multiplyScalar(1 + a * .28 * k)); break; }
    case 'tilt-up': case 'tilt-down': { const s = a * F.S * .9; F.look.y += move === 'tilt-up' ? lerp(-s * .4, s, e) : lerp(s, -s * .4, e); break; }
    case 'pan-left': case 'pan-right': { const k = a * F.S * .9 * (move === 'pan-right' ? 1 : -1); F.look.add(perp.clone().multiplyScalar(lerp(-k, k, e))); break; }
    case 'dolly-zoom': { const d0 = off.length(); const f = lerp(1 + a, 1 - a * .25, e); F.pos = F.look.clone().add(off.clone().multiplyScalar(f)); F.fov = 2 * Math.atan(Math.tan(deg(F.fov / 2)) / f) * 180 / Math.PI; void d0; break; }
    case 'flyby-left': case 'flyby-right': { const k = a * F.S * 1.4 * (move === 'flyby-right' ? 1 : -1); F.pos.add(perp.clone().multiplyScalar(lerp(-k, k, e))); F.pos = F.look.clone().add(F.pos.clone().sub(F.look).multiplyScalar(lerp(1.15, .85, e))); break; }
    case 'push': case 'static': case 'drift': F.pos = F.look.clone().add(off.multiplyScalar(lerp(1 + a / 2, 1 - a / 2, e))); break;
    case 'pull': F.pos = F.look.clone().add(off.multiplyScalar(lerp(1 - a / 2, 1 + a / 2, e))); break;
    case 'zoom-in': F.fov *= lerp(1, 1 - a, e); break;
    case 'zoom-out': F.fov *= lerp(1 - a, 1, e); break;
    case 'crane-up': case 'crane-down': { const k = a * F.S * .5 * (move === 'crane-up' ? 1 : -1); F.pos.y += lerp(-k, k, e); F.look.y += lerp(-k, k, e) * .25; F.pos.y = Math.max(.4, F.pos.y); break; }
    case 'track-left': case 'track-right': { const k = a * F.S * .9 * (move === 'track-right' ? 1 : -1); const o = perp.multiplyScalar(lerp(-k, k, e)); F.pos.add(o); F.look.add(o); break; }
    case 'orbit-left': case 'orbit-right': { const ang = deg(a * 45) * (move === 'orbit-right' ? 1 : -1) * lerp(-1, 1, e); const c = Math.cos(ang), s = Math.sin(ang); F.pos = F.look.clone().add(V(off.x * c + off.z * s, off.y, -off.x * s + off.z * c)); break; }
    case 'boom-punch': { const sc = lerp(1 + a * .55, Math.max(.66, 1 - a * .32), e); F.pos = F.look.clone().add(off.clone().multiplyScalar(sc)); F.fov *= lerp(1.08, .96, e); break; }
    case 'dutch-tilt': { F.roll += a * Math.sin(Math.PI * clamp(u)) * (1 - 0.35 * clamp(u)); break; }
    case 'pendulum': { const ang = deg(a * 42) * Math.sin(Math.PI * (e - .5)); orbit(ang); F.pos.y += a * F.S * .16 * (1 - Math.cos(Math.PI * e)); break; }
    case 'orbit-full': { orbit(deg(a * 96) * lerp(-.45, .55, e)); F.pos = F.look.clone().add(F.pos.clone().sub(F.look).multiplyScalar(lerp(1.12, .90, e))); break; }
    case 'rocket-pull': { F.pos = F.look.clone().add(off.clone().multiplyScalar(lerp(.72, 1 + a * .72, e))); F.fov *= lerp(.92, 1.05, e); break; }
    case 'snap-double': { const k1 = E.punch(clamp(u / .45)); const k2 = E.punch(clamp((u - .52) / .45)); const z = 1.06 - .15 * k1 - .17 * k2; F.pos = F.look.clone().add(off.clone().multiplyScalar(Math.max(.68, z))); F.roll += 3.5 * Math.sin(clamp((u - .52) / .45) * Math.PI); break; }
    case 'parallax-glide': { const k = a * F.S * 1.15 * lerp(-.55, .55, e); F.pos.add(perp.clone().multiplyScalar(k)); F.look.add(perp.clone().multiplyScalar(k * .32)); break; }
    case 'handheld': break;
    default: warn(`unknown camera move "${move}"`);
  }
  return F;
}
// ---- keep the subject visible: if the set blocks the view (walls, beds, houses) at the start/middle/end of the move,
// try other angles, sides and one size wider, and keep the first clear option. "fit": false on the camera disables this.
const RAY = new THREE.Raycaster(); const WIDER = { extreme: 'close', close: 'medium', medium: 'cowboy', cowboy: 'full', full: 'wide', wide: 'establishing' };
function blocked(spec, sh, t, u) {
  const F = applyMove(frameShot(spec, sh, t), { ...spec, move: fitMoves(sh), amount: undefined }, u);
  const tg = targetsOf(spec.on ?? Object.keys(sh.actors)[0] ?? 'crowd', sh, t); const objs = [sh.set.group];
  for (const x of tg) { const lying = x.head.y - x.feet.y < 1; for (const p of lying ? [x.feet.clone().lerp(x.head, .5).add(V(0, .3, 0))] : [x.head.clone().add(V(0, -.6, 0))]) { // the face must be visible; bodies behind desks/lecterns are normal staging
    const d = p.distanceTo(F.pos); if (d < .3) continue; const dir = p.clone().sub(F.pos).normalize();
    if (d < 1.6) continue; // things right at the character (bed, chair, desk) don't count as blocking
    RAY.set(F.pos, dir); RAY.far = d - 1.8; if (RAY.intersectObjects(objs, true).length) return true; } } // one-sided walls/ceilings are see-through from behind, matching what the camera renders
  return false;
}
function fitView(sh, t) {
  const c = sh.cam; if (c.fit === false || c.raw || Array.isArray(c.keys)) return true; const test = (spec) => ![.02, .5, .97].some(u => blocked(spec, sh, t, u));
  // someone lying down reads best from above (a camera "in front" of them sits at their feet)
  const on = c.on ?? Object.keys(sh.actors)[0]; const A = typeof on === 'string' ? sh.actors[on] : null;
  if (A) targetsOf(on, sh, t); // measures A.headOff
  if (A && A.headOff && A.headOff.y < 3 && !(sh.camera || {}).angle) { c.angle = 'top'; sh._fit = null; }
  if (test(c)) return true;
  const opts = []; for (const shot of [null, WIDER[c.shot || 'full']]) for (const angle of [null, 'eye', 'high']) for (const from of [null, 'front', 'front-right', 'front-left', 'right', 'left']) { const o = {}; if (shot) o.shot = shot; if (angle && angle !== c.angle) o.angle = angle; if (from && from !== c.from) o.from = from; if (Object.keys(o).length) opts.push(o); }
  for (const o of opts) if (test({ ...c, ...o })) { Object.assign(c, o); sh._fit = null; warn(`shot ${sh.si + 1}: view was blocked by the set, camera adjusted ${JSON.stringify(o)}`); return true; }
  warn(`shot ${sh.si + 1}: subject is hidden by the set from every tried angle; consider another spot or "fit": false`); return false;
}
function cameraFor(sh, t) {
  if (!sh._viewFit) { sh._viewFit = true; fitView(sh, t); }
  const spec = sh.cam; const u = inv(sh.start, sh.end, t);
  // v4.0 Direct Film-Director Camera Keyframes (`keys: [{at, pos, look, fov, roll, dur, cut}]`) with smootherstep glides & continuous push-in creep!
  if (Array.isArray(spec.keys) && spec.keys.length) {
    const sm = (x) => { const c = clamp(x); return c * c * c * (c * (6 * c - 15) + 10); };
    const evalK = (k) => ({ pos: toV(k.pos), look: toV(k.look), fov: k.fov ?? 42, roll: k.roll ?? 0, S: 8 });
    let cur = evalK(spec.keys[0]);
    let segStart = T(spec.keys[0].at ?? 0, sh);
    for (let i = 1; i < spec.keys.length; i++) {
      const k = spec.keys[i], kt = T(k.at ?? 0, sh);
      if (t < kt) break;
      const nxt = evalK(k);
      if (k.cut) { cur = nxt; segStart = kt; }
      else {
        const dur = k.dur ?? .75;
        const m = sm((t - kt) / Math.max(.05, dur));
        cur = { pos: cur.pos.clone().lerp(nxt.pos, m), look: cur.look.clone().lerp(nxt.look, m), fov: lerp(cur.fov, nxt.fov, m), roll: lerp(cur.roll, nxt.roll, m), S: 8 };
        if (m >= 1) segStart = kt + dur;
      }
    }
    const creep = spec.creep ?? .035;
    if (creep > 0) {
      const dt = Math.max(0, t - segStart);
      const scale = Math.exp(-creep * dt);
      cur.pos = cur.look.clone().add(cur.pos.clone().sub(cur.look).multiplyScalar(scale));
    }
    return finishCam(cur, sh, t, spec);
  }
  if (spec.raw) { const a = spec.raw.from, b = spec.raw.to || a; const k = (E[spec.ease || 'inout'])(u); const F = { pos: toV(a.pos).lerp(toV(b.pos), k), look: toV(a.look).lerp(toV(b.look), k), fov: lerp(a.fov || 50, b.fov || a.fov || 50, k), S: 6 }; return finishCam(F, sh, t, spec); }
  let F = applyMove(frameShot(spec, sh, t), { ...spec, move: fitMoves(sh), amount: undefined }, u);
  if (spec.whip) { const w = spec.whip, t0 = T(w.at, sh), dur = w.dur ?? .26; const B = applyMove(frameShot({ ...spec, ...w, on: w.to ?? w.on, move: w.move || 'push' }, sh, t), { ...spec, move: w.move || 'push' }, u); const k = E.inout(inv(t0, t0 + dur, t)); if (k > 0) { F.pos.lerp(B.pos, k); F.look.lerp(B.look, k); F.fov = lerp(F.fov, B.fov, k); F.fov *= 1 + .12 * Math.sin(k * Math.PI); } }
  if (spec.crash) { const c = spec.crash, t0 = T(c.at, sh), dur = c.dur ?? .36; const C = frameShot({ ...spec, on: c.on ?? spec.on, shot: c.shot || 'close', angle: 'eye', from: c.from ?? spec.from }, sh, t); const k = E.in(inv(t0, t0 + dur, t)); if (k > 0) { const y = lerp(F.pos.y, C.pos.y, Math.pow(k, 3)); F.pos.lerp(C.pos, k); F.pos.y = Math.max(y, C.pos.y); F.look.lerp(C.look, k); F.fov = lerp(F.fov, C.fov * .95, k); if (t > t0 + dur) { const st = t - t0 - dur; F.pos.add(V(0, 0, 0)); F.settle = .06 * Math.exp(-st * 10) * Math.sin(st * 60); } } }
  if (sh._prevEnd) { const P = sh._prevEnd, g = sh._glide; const k = E.inout(inv(sh.start, sh.start + g, t)); if (k < 1) { F.pos = P.pos.clone().lerp(F.pos, k); F.look = P.look.clone().lerp(F.look, k); F.fov = lerp(P.fov, F.fov, k); } }
  return finishCam(F, sh, t, spec);
}
// Focus / depth of field. Auto strength from shot size (close-ups get a soft background, wides stay sharp).
// camera.focus: false | 0..1 | { on, to, at, dur, strength }  (on/to = actor, spot or [x,y,z]; to+at = rack focus)
const DOF_AUTO = { extreme: .9, close: .8, medium: .6, cowboy: .45, full: .3, wide: .12, establishing: 0 };
function setFocus(F, sh, t, spec) {
  if (!DOF_ON) return; const f = spec.focus ?? style.focus;
  if (f == null || f === false) { dofPass.enabled = false; return; } // focus blur only when a shot or beat asks for it
  const o = typeof f === 'number' ? { strength: f } : f === true ? {} : f;
  const str = (o.strength ?? (DOF_AUTO[spec.shot || 'full'] ?? .3)) * (style.dofAmount ?? 1);
  if (str <= 0) { dofPass.enabled = false; return; }
  const dist = (on) => { const tg = targetsOf(on, sh, t); const p = tg.reduce((a, x) => a.add(x.head.clone().lerp(x.feet, .35)), V()).multiplyScalar(1 / tg.length); const v = p.sub(camera.position); const fw = new THREE.Vector3(); camera.getWorldDirection(fw); return Math.max(.5, v.dot(fw)); };
  let fz = o.on != null ? dist(o.on) : Math.max(.5, F.pos.distanceTo(F.look));
  if (o.to != null) { const t0 = T(o.at ?? 'mid', sh); fz = lerp(fz, dist(o.to), E.inout(inv(t0, t0 + (o.dur ?? .5), t))); }
  const u = dofPass.uniforms; u.focus.value = fz; u.range.value = fz * (o.depth ?? .55); u.maxR.value = 24 * SCALE * str; u.near.value = camera.near; u.far.value = camera.far; dofPass.enabled = true;
}
function finishCam(F, sh, t, spec) {
  let fov = F.fov, shake = 0, kickX = 0, kickY = 0, kickR = 0;
  for (const f of sh.fx) {
    if (f.punch != null && t >= f._t) fov *= 1 - (f.punch === true ? .2 : f.punch) * E.out(clamp((t - f._t) / .13));
    if (f.shake != null && t >= f._t) { const dur = f.dur ?? .28, k = (t - f._t) / dur; if (k < 1) shake += (f.shake === true ? .1 : f.shake) * Math.pow(1 - k, 2); }
    // v4.0 7-frame alternating impact flip-kick (claude-animated-shorts signature camera jolt on explosions/snaps!)
    if (f.kick != null && t >= f._t) {
      const df = Math.round((t - f._t) * FPS);
      if (df >= 0 && df < 7) {
        const amp = (f.kick === true ? 0.35 : Number(f.kick)) * Math.pow(1 - df / 7, 1.4);
        const sgn = df % 2 === 0 ? 1 : -1;
        kickX += sgn * amp * 0.9; kickY += sgn * amp * 0.65; kickR += sgn * amp * 3.8;
      }
    }
  }
  if (fitMoves(sh).some(m => m.move === 'handheld') || sh.cam.handheld) F.pos.add(V(noise1(t * 1.7, 1) * .08, noise1(t * 1.3, 2) * .06, 0));
  camera.position.copy(F.pos); camera.fov = fov; camera.updateProjectionMatrix();
  if (shake) { camera.position.x += Math.sin(t * 97.3) * shake + Math.sin(t * 41.1) * shake * .6; camera.position.y += Math.sin(t * 83.7 + 1) * shake; }
  if (kickX || kickY) { camera.position.x += kickX; camera.position.y += kickY; }
  if (F.settle) camera.position.y += F.settle;
  camera.lookAt(F.look); if (shake) camera.rotateZ(Math.sin(t * 61.7) * shake * .04);
  if (kickR) camera.rotateZ(deg(kickR));
  if (spec.roll) camera.rotateZ(deg(spec.roll));
  if (F.roll) camera.rotateZ(deg(F.roll));
  setFocus(F, sh, t, spec);
  // shadows follow the subject
  const span = clamp(F.S * 1.6, 10, 40); sun.target.position.copy(F.look).setY(0); sun.position.copy(sun.target.position).add(curSunDir.clone().multiplyScalar(40));
  const sc = sun.shadow.camera; sc.left = -span; sc.right = span; sc.top = span; sc.bottom = -span; sc.near = 1; sc.far = 120; sc.updateProjectionMatrix();
  return F;
}

// ============================================================== moods
let curSunDir = V(14, 26, 18).normalize(); let curMood = null, curSetForMood = null;
const MOODS = {
  day:         { top: '#1548d6', hor: '#8cc3ff', bot: '#6aa8f0', fog: ['#a6cdff', 70, 320], hemi: ['#d4e8ff', '#77705e', 1.7], sun: ['#fff2d8', 3.3, [14, 26, 18]], stars: 0, clouds: 1, bloom: [.28, .95], exp: 1.0 },
  sunset:      { top: '#2e2a78', hor: '#ff9a5c', bot: '#d97a50', fog: ['#f0a070', 60, 260], hemi: ['#ffd2b0', '#5a4050', 1.25], sun: ['#ffb070', 2.8, [-22, 10, 14]], stars: 0, clouds: 1, bloom: [.4, .85], exp: 1.0 },
  night:       { top: '#010208', hor: '#0a1636', bot: '#050b1e', fog: ['#060c22', 30, 200], hemi: ['#2a3f8a', '#0a0d18', .9], sun: ['#7f9cff', .55, [-10, 26, 12]], stars: 1, clouds: 0, bloom: [.55, .72], exp: 1.05 },
  editorial:   { top: '#f4f0e6', hor: '#f7f3ea', bot: '#ece6d8', fog: ['#f4f0e6', 85, 360], hemi: ['#ffffff', '#d8cfbe', 2.05], sun: ['#fffaf0', 2.6, [12, 28, 20]], stars: 0, clouds: 0, bloom: [.16, 1.05], exp: 1.04 },
  studio_dark: { top: '#090b14', hor: '#151a2e', bot: '#070910', fog: ['#0b0e1a', 45, 220], hemi: ['#8da2fb', '#111827', 1.15], sun: ['#e0e7ff', 2.2, [16, 22, 18]], stars: 0, clouds: 0, bloom: [.48, .75], exp: 1.08 },
  divine:      { top: '#1d1145', hor: '#e88d3a', bot: '#b85b22', fog: ['#d98442', 75, 300], hemi: ['#ffe5b4', '#6b4226', 1.35], sun: ['#ffd98a', 2.4, [-14, 18, 18]], stars: 1, clouds: 1, bloom: [.28, .90], exp: 1.00 },
  neon:        { top: '#08051a', hor: '#260d47', bot: '#0c0824', fog: ['#140a2e', 40, 220], hemi: ['#00e1ff', '#ff2e63', 1.2], sun: ['#c4f1ff', 1.6, [10, 22, 16]], stars: 1, clouds: 0, bloom: [.68, .62], exp: 1.08 },
  noir:        { top: '#06080d', hor: '#111824', bot: '#07090e', fog: ['#0b1018', 24, 150], hemi: ['#5b8fb9', '#0b0c10', .75], sun: ['#f2a541', 1.9, [-14, 22, 14]], stars: 0, clouds: 0, bloom: [.44, .78], exp: 1.02 },
  toon_day:    { top: '#3373cc', hor: '#b8d0ec', bot: '#78b4e4', fog: ['#b8d0ec', 40, 260], hemi: ['#dcecff', '#b49a78', 1.35], sun: ['#fff3e0', 2.9, [18, 24, 14]], stars: 0, clouds: 0, bloom: [.22, .96], exp: 1.02 },
  toon_golden: { top: '#6a4f8c', hor: '#ffc47c', bot: '#e8967c', fog: ['#efb489', 50, 280], hemi: ['#f2c2a2', '#5b4b78', 1.15], sun: ['#ffab5e', 3.4, [-16, 8, -22]], stars: 0, clouds: 0, bloom: [.34, .88], exp: 1.02 },
  toon_storm:  { top: '#0b1838', hor: '#26447a', bot: '#12264d', fog: ['#1d3666', 28, 190], hemi: ['#729de0', '#182442', 1.05], sun: ['#c4dcff', 2.0, [-14, 22, 12]], stars: 0, clouds: 0, bloom: [.36, .84], exp: 1.02 },
};
function setMood(mood, set) {
  if (mood === curMood && set === curSetForMood) return; curMood = mood; curSetForMood = set;
  const m = MOODS[mood] || MOODS.day; if (!MOODS[mood]) warn(`unknown mood "${mood}" (use day, sunset, night, editorial, studio_dark, divine, neon, noir, toon_day, toon_golden, toon_storm)`);
  setCelLight(mood === 'toon_golden' || mood === 'sunset' || mood === 'divine' ? 'golden' : (mood === 'toon_storm' || mood === 'noir' || mood === 'night') ? 'storm' : 'day');
  skyU.top.value.set(m.top); skyU.hor.value.set(m.hor); skyU.bot.value.set(m.bot);
  const hideSky = !!set.noSky || !!activeAnimeBg;
  mainFog.color.set(m.fog[0]); mainFog.near = hideSky ? 8000 : m.fog[1]; mainFog.far = hideSky ? 9500 : m.fog[2];
  hemi.color.set(m.hemi[0]); hemi.groundColor.set(m.hemi[1]); hemi.intensity = m.hemi[2] * (set.interior ? .8 : 1);
  sun.color.set(m.sun[0]); sun.intensity = m.sun[1] * (set.interior ? .55 : 1); curSunDir = V(...m.sun[2]).normalize();
  stars.visible = !!m.stars && !hideSky; moon.visible = mood === 'night' && !hideSky; clouds.visible = !!m.clouds && !hideSky; clouds.userData.mat.emissive.set(mood === 'sunset' ? '#ffb090' : '#dfe9ff');
  sky.visible = !hideSky;
  if (!activeAnimeBg) scene.background = null;
  bloom.strength = m.bloom[0]; bloom.threshold = m.bloom[1]; renderer.toneMappingExposure = m.exp;
  camLight.intensity = mood === 'night' ? (set.interior ? 5 : 7) : 0;
  const nl = set.nightLight; if (mood === 'night' && nl) { nightFill.position.set(...nl.pos); nightFill.color.set(nl.color); nightFill.intensity = nl.intensity; } else nightFill.intensity = 0;
  set.setMood?.(mood);
}
function moodAt(sh, t) {
  let m = sh.mood || 'day';
  for (const f of sh.fx) {
    if (f.mood && t >= f._t) m = f.mood;
    if (f.flicker && t >= f._t) { const until = f.until != null ? T(f.until, sh) : sh.end; if (t < until) { const seq = f.flicker, every = f.every || .22; m = seq[Math.floor((t - f._t) / every) % seq.length]; } else m = f.end || f.flicker[f.flicker.length - 1]; }
  }
  return m;
}

// ============================================================== scene state per frame
let lastShot = null;
const bulbs = new Map();
const worldFxs = new Map();
function stageFrame(t, skipAnime = false) {
  const sh = SHOTS.find(s => t >= s.start && t < s.end) || SHOTS[SHOTS.length - 1];
  if (lastShot !== sh) {
    for (const s of SHOTS) { s.set.group.visible = false; s.props.forEach(p => p.pr.obj.visible = false); }
    for (const c of Object.values(CAST)) c.root.visible = false; for (const c of NPCS) c.root.visible = false;
    for (const b of bulbs.values()) b.obj.visible = false; for (const p of HELD) p.obj.visible = false;
    for (const wfx of worldFxs.values()) wfx.mesh.visible = false;
    sh.set.group.visible = true; lastShot = sh;
  }
  for (const A of Object.values(sh.actors)) {
    evalActor(A, t, sh);
    if (A.c.xrayHeart) { const ph = (t * 1.2) % 1; const beat = 1 + Math.exp(-Math.pow((ph - .15) / .055, 2)) * .22 + Math.exp(-Math.pow((ph - .34) / .06, 2)) * .12; A.c.xrayHeart.scale.setScalar(beat); }
    if (A.c.xrayBrain) { A.c.xrayBrain.scale.setScalar(1 + .06 * Math.sin(t * 4.5)); A.c.xrayBrain.rotation.y = Math.sin(t * 1.4) * .25; }
    A.nowT = t; A.c.root.updateMatrixWorld(true);
  }
  // NPCs: hide all then show the ones in use (walkers + crowd)
  for (const c of NPCS) c.root.visible = false;
  if (sh.walkers) evalWalkers(sh.walkers, t, sh.set, sh.crowd ? sh.crowd.members.length : 0);
  if (sh.crowd) evalCrowd(sh.crowd, t);
  for (const c of NPCS) if (c.root.visible) c.root.updateMatrixWorld(true);
  const lt = Math.max(0, t - sh.start);
  for (const p of sh.props) { let pos = p.pos.clone(); if (p.mv) { const k = E.inout(inv(p.mv.t0, p.mv.t0 + p.mv.dur, t)); pos.lerp(p.mv.to, k); } p.pr.obj.position.copy(pos); p.pr.obj.rotation.y = deg(p.yaw); p.pr.obj.visible = true; p.pr.update?.(t, lt); p.pr.obj.updateMatrixWorld(true); }
  sh.set.update?.(t, lt);
  sh.set.group.updateMatrixWorld(true);
  for (const A of Object.values(sh.actors)) A.held?.update?.(t);
  // 3D bulbs
  for (const f of sh.fx) if (f.bulb) { const key = sh.si + ':' + f.bulb + ':' + f._t; if (!bulbs.has(key)) { const b = makeProp('bulb'); scene.add(b.obj); bulbs.set(key, b); } const b = bulbs.get(key); const A = sh.actors[f.bulb]; if (!A) { warn(`bulb target ${f.bulb} missing`); continue; } const on = t >= f._t; b.obj.visible = on; if (on) { const hp = A.c.neck.localToWorld(V(0, 2.1, 0)); const k = inv(f._t, f._t + .45, t); b.obj.position.copy(hp); b.obj.position.y += .25 * Math.sin((t - f._t) * 9) * (1 - inv(f._t, f._t + .6, t)); b.obj.scale.setScalar(Math.max(.001, E.elastic(k) * .72)); b.obj.rotation.z = .25 * Math.sin((t - f._t) * 14) * (1 - inv(f._t, f._t + .6, t)); b.obj.updateMatrixWorld(true); } }
  const prevBg = activeAnimeBg;
  activeAnimeBg = sh.animeBg || sh.set.animeBg || null;
  if (prevBg !== activeAnimeBg) curMood = null;
  setMood(moodAt(sh, t), sh.set);
  const F = cameraFor(sh, t);
  camera.updateMatrixWorld(true);
  // v4.0 Toggle World Ink Outlines automatically for painted toon worlds (or explicit `ink: true`)
  inkPass.enabled = Boolean(POST && !activeAnimeBg && (sh.ink ?? style.ink ?? sh.set.ink));
  // v4.0 Update hand-inked 2D billboard characters to face camera & animate expressive cycles
  for (const A of Object.values(sh.actors)) {
    if (!A.c.isToon2D || !A.c.root.visible) continue;
    let expr = A.exprs[0]?.e || 'smile';
    for (const e of A.exprs) if (t >= e.t) expr = e.e;
    let mode = A.base === 'sit' ? 'sit' : 'stand';
    let phase = (t * 1.1) % 1;
    for (const mv of A.moves) if (t >= mv.t0 && t <= mv.t1) { mode = mv.kind === 'run' ? 'run' : 'march'; phase = ((t - mv.t0) * (mv.kind === 'run' ? 2.4 : 1.5)) % 1; }
    for (const ac of A.acts) if (t >= ac.t0 && (ac.hold || t <= ac.t0 + ac.dur)) {
      if (['cheer', 'jump', 'fall', 'point', 'wave', 'shock'].includes(ac.n)) mode = ac.n === 'wave' ? 'cheer' : ac.n;
      else if (ac.n === 'dance') { mode = 'march'; phase = (t * 2.0) % 1; }
    }
    A.c.updateToon(t, camera.position, { expr, mode, phase, prop: A.a.prop });
    A.c.root.updateMatrixWorld(true);
  }
  // v4.0 In-World 3D Cartoon Action FX Sprites (explosion, splash, fire, smoke, burst, creak, stars, notes, ring)
  for (const wfx of worldFxs.values()) wfx.mesh.visible = false;
  for (const f of sh.fx) if (f.worldFx) {
    const key = `${sh.si}:${f.worldFx}:${f._t}:${JSON.stringify(f.pos || f.on || '')}`;
    if (!worldFxs.has(key)) { const w = makeWorldFx(f.worldFx, f); scene.add(w.mesh); worldFxs.set(key, w); }
    const w = worldFxs.get(key);
    const dur = f.dur ?? (f.worldFx === 'fire' || f.worldFx === 'smoke' || f.worldFx === 'stars' ? 4.0 : 1.1);
    const u = (t - f._t) / dur;
    if (u >= 0 && u <= 1) {
      const targetPos = f.on && sh.actors[f.on] ? sh.actors[f.on].c.root.position.clone().add(V(0, f.y ?? 3.6, 0)) : toV(f.pos || [0, 2.5, 0]);
      w.mesh.position.copy(targetPos);
      w.update(f.loop ? (u * (f.loop === true ? 2 : f.loop)) % 1 : u, camera.position);
      w.mesh.updateMatrixWorld(true);
    }
  }
  if (activeAnimeBg && !skipAnime) {
    const camPan = camera.position.x * 0.14;
    const camZoom = 1 + Math.max(0, (50 - camera.fov) * 0.012);
    renderAnimeBackdrop(activeAnimeBg, animeCtx, W, H, t, camPan, camZoom);
    animeTex.needsUpdate = true;
    scene.background = animeTex;
  } else if (!activeAnimeBg) {
    scene.background = null;
  }
  sun.updateMatrixWorld(true);
  sun.target.updateMatrixWorld(true);
  nightFill.updateMatrixWorld(true);
  return { sh, F };
}

// ============================================================== compositor
const out = document.createElement('canvas'); out.width = W; out.height = H; const ctx = out.getContext('2d');
const tmp = document.createElement('canvas'); tmp.width = W; tmp.height = H; const tctx = tmp.getContext('2d');
const pcv = document.createElement('canvas'); pcv.width = W; pcv.height = H; const pctx = pcv.getContext('2d'); // previous shot, for carry-over transitions
const TRANS2 = { zoomthrough: .24, spin: .3, 'slide-up': .22, 'slide-down': .22, 'slide-left': .22, 'slide-right': .22 };
const grade = `saturate(${style.saturate ?? 1.12}) contrast(${style.contrast ?? 1.05}) brightness(${style.brightness ?? 1})`;
const NEED_CSS_GRADE = GRADE && !GPU_GRADED && ((style.saturate ?? 1.12) !== 1 || (style.contrast ?? 1.05) !== 1 || (style.brightness ?? 1) !== 1);
const toScreen = (v) => { const p = v.clone().project(camera); return { x: (p.x + 1) / 2 * W, y: (1 - p.y) / 2 * H, z: p.z }; };
const handsOf = (A) => A.c.armL.localToWorld(V(0, -1.9, 0)).add(A.c.armR.localToWorld(V(0, -1.9, 0))).multiplyScalar(.5);
const headOf = (A) => A.c.neck.localToWorld(V(0, 1.25, 0));
function blurWindows(sh) { const w = []; const c = sh.cam; if (c.whip) { const t0 = T(c.whip.at, sh); w.push([t0 - .02, t0 + (c.whip.dur ?? .26) + .02]); } if (c.crash) { const t0 = T(c.crash.at, sh); w.push([t0, t0 + (c.crash.dur ?? .36)]); } if (sh.blur) w.push([T(sh.blur[0], sh), T(sh.blur[1], sh)]); if (c.mblur === true || (c.mblur !== false && fitMoves(sh).some(m => FAST_MOVES.has(m.move)))) w.push([sh.start, sh.end]); return w; }

// profiling: PROF accumulates ms per stage when enabled (ENGINE.profile)
const PROF = { on: false, t: {}, n: 0 };
const glSync = () => { if (PROF.on) { const g = renderer.getContext(); g.readPixels(0, 0, 1, 1, g.RGBA, g.UNSIGNED_BYTE, new Uint8Array(4)); } };
let _pt = 0; const lap = (k) => { if (!PROF.on) return; const n = performance.now(); PROF.t[k] = (PROF.t[k] || 0) + n - _pt; _pt = n; };

function frame(i, encode = true) {
  _pt = performance.now();
  const t = i / FPS; const sh0 = SHOTS.find(s => t >= s.start && t < s.end) || SHOTS[SHOTS.length - 1];
  const blurOn = BLUR && blurWindows(sh0).some(([a, b]) => t >= a && t <= b) && SCALE >= 1;
  ctx.filter = NEED_CSS_GRADE ? grade : 'none'; ctx.globalAlpha = 1;
  const hardBlur = blurOn && (() => { const c = sh0.cam; const w = []; if (c.whip) { const t0 = T(c.whip.at, sh0); w.push([t0 - .02, t0 + (c.whip.dur ?? .26) + .02]); } if (c.crash) { const t0 = T(c.crash.at, sh0); w.push([t0, t0 + (c.crash.dur ?? .36)]); } if (sh0.blur) w.push([T(sh0.blur[0], sh0), T(sh0.blur[1], sh0)]); return w.some(([a, b]) => t >= a && t <= b); })();
  const paint3dLayer = (targetCtx) => {
    targetCtx.drawImage(renderer.domElement, 0, 0);
  };
  const willAnime = Boolean(sh0.animeBg || sh0.set.animeBg);
  let sh;
  if (blurOn && !willAnime) {
    const N = hardBlur ? (style.blurSamples || 5) : (sh0.cam.mblurSamples || style.mblurSamples || 3), shut = (1 / FPS) * .9;
    for (let j = 0; j < N; j++) { const tj = clamp(t + (j / (N - 1) - .5) * shut, sh0.start, sh0.end - 1e-4); stageFrame(tj); lap('scene_update'); draw3d(); glSync(); lap('blur_3d'); ctx.globalAlpha = 1 / (j + 1); ctx.drawImage(renderer.domElement, 0, 0); lap('grade_composite'); }
    ctx.globalAlpha = 1;
    sh = stageFrame(t).sh;
    lap('scene_update');
  } else {
    sh = stageFrame(t).sh; lap('scene_update'); draw3d(); glSync(); lap('render_3d'); paint3dLayer(ctx, sh, t); lap('grade_composite');
  }
  if (NEED_CSS_GRADE) ctx.filter = 'none';
  // transition in
  const age = t - sh.start; const tin = typeof sh.in === 'string' ? { type: sh.in } : (sh.in || {});
  // transitions that carry the previous shot's last frame into the new one (motion continues through the cut)
  const tdur = tin.dur ?? TRANS2[tin.type];
  if (tdur && age < tdur && sh.si > 0) {
    const prev = SHOTS[sh.si - 1]; stageFrame(prev.end - 1e-3); draw3d(); pctx.filter = NEED_CSS_GRADE ? grade : 'none'; paint3dLayer(pctx, prev, prev.end - 1e-3); pctx.filter = 'none';
    stageFrame(t); // restore
    tctx.drawImage(out, 0, 0); ctx.fillStyle = '#000'; ctx.fillRect(0, 0, W, H);
    const k = clamp(age / tdur); const ty = tin.type;
    const put = (src, sx, rot, dx, dy, alpha) => { ctx.save(); ctx.globalAlpha = alpha; ctx.translate(W / 2 + dx, H / 2 + dy); ctx.rotate(rot); ctx.scale(sx, sx); ctx.drawImage(src, -W / 2, -H / 2); ctx.restore(); };
    if (ty === 'zoomthrough') {
      const kp = E.in(k), kn = E.out(k);
      put(tmp, lerp(1.45, 1, kn), 0, 0, 0, 1); for (let j = 1; j <= 3; j++) put(tmp, lerp(1.45, 1, kn) * (1 + .04 * j * (1 - k)), 0, 0, 0, .18 * (1 - k));
      for (let j = 0; j < 4; j++) put(pcv, 1 + 1.3 * kp * (1 + .06 * j), 0, 0, 0, (1 - k) * (j ? .2 : 1));
    } else if (ty === 'spin') {
      const dir = tin.dir === 'left' ? -1 : 1, kn = E.inout(k);
      for (let j = 3; j >= 0; j--) { const kk = clamp(kn - j * .04); put(pcv, 1 + .5 * kk, dir * kk * Math.PI * .5, 0, 0, (1 - kk) * (j ? .2 : 1)); }
      for (let j = 3; j >= 0; j--) { const kk = clamp(kn - j * .04); put(tmp, 1.5 - .5 * kk, -dir * (1 - kk) * Math.PI * .5, 0, 0, kk * (j ? .2 : 1)); }
    } else {
      const d = { 'slide-up': [0, -1], 'slide-down': [0, 1], 'slide-left': [-1, 0], 'slide-right': [1, 0] }[ty] || [0, -1]; const kn = E.inout(k);
      for (let j = 3; j >= 0; j--) { const kk = clamp(kn - j * .05), a = j ? .22 : 1; put(pcv, 1, 0, d[0] * kk * W, d[1] * kk * H, a); put(tmp, 1, 0, -d[0] * (1 - kk) * W, -d[1] * (1 - kk) * H, a); }
    }
    ctx.globalAlpha = 1;
  }
  if (tin.type === 'zoom' && age < .18) { tctx.drawImage(out, 0, 0); const k = 1 - age / .18; for (let j = 1; j <= 5; j++) { const s = 1 + .05 * j * k; ctx.globalAlpha = .22 * k; ctx.drawImage(tmp, W / 2 - W * s / 2, H / 2 - H * s / 2, W * s, H * s); } ctx.globalAlpha = 1; }
  if (tin.type === 'whip' && age < .14) { tctx.drawImage(out, 0, 0); const k = 1 - age / .14; for (let j = 1; j <= 6; j++) { ctx.globalAlpha = .2 * k; ctx.drawImage(tmp, -j * 24 * k, 0); } ctx.globalAlpha = 1; }
  if (tin.type === 'glitch' && age < .16) { tctx.drawImage(out, 0, 0); const r = rng(Math.floor(t * 60)); for (let j = 0; j < 9; j++) { const y = r() * H, h = 10 + r() * 60, dx = (r() - .5) * 60; ctx.drawImage(tmp, 0, y, W, h, dx, y, W, h); } ctx.globalCompositeOperation = 'screen'; ctx.globalAlpha = .35; ctx.drawImage(tmp, 8, 0); ctx.globalCompositeOperation = 'source-over'; ctx.globalAlpha = 1; }
  // 2D impact shake for stamps
  for (const f of sh.fx) if (f.stamp != null) { const a = t - f._t; if (a >= .1 && a < .28) { tctx.drawImage(out, 0, 0); const k = 14 * Math.pow(1 - (a - .1) / .18, 2); ctx.drawImage(tmp, Math.sin(t * 190) * k - W * .02, Math.cos(t * 170) * k - H * .02, W * 1.04, H * 1.04); } }
  OV.vignette(ctx, W, H, style.vignette === false ? 0 : (style.vignette ?? .32));
  const S2 = SCALE; ctx.save(); ctx.scale(S2, S2); const W2 = W / S2, H2 = H / S2; const scr = (v) => { const p = toScreen(v); return { x: p.x / S2, y: p.y / S2 }; };
  // per-actor action overlays (clap bursts)
  for (const A of Object.values(sh.actors)) for (const a of A.acts) { if (a.n === 'clap' && a.p.burst !== false && (a.p.burst || style.clapBursts)) for (const tt of clapTimes(a.t0, a.dur, a.p.rate || 4.5).slice(0, a.p.burst === 'all' ? 99 : 2)) OV.drawBurst(ctx, t, tt, scr(handsOf(A))); }
  for (const f of sh.fx) {
    const A = f.on ? sh.actors[f.on] : null;
    if (f.burst) { const B = sh.actors[f.burst]; if (B) OV.drawBurst(ctx, t, f._t, scr(handsOf(B))); }
    if (f.sparkle) { const B = sh.actors[f.sparkle]; const p = B ? headOf(B).add(V(0, f.sparkle && sh.fx.some(x => x.bulb === f.sparkle) ? 1.4 : .2, 0)) : toV(f.sparkle); OV.drawSparkles(ctx, t, f._t, scr(p)); }
    if (f.glint) { const B = sh.actors[f.glint]; const p = B ? B.c.neck.localToWorld(V(.5, .9, .7)) : toV(f.glint); OV.drawGlint(ctx, t, f._t, scr(p)); }
    if (f.icon && A) OV.drawFloatIcon(ctx, t, f._t, f.dur ?? 1.2, scr(headOf(A)), f.icon, f.size || 90);
    if (f.icon && !A && f.pos) OV.drawFloatIcon(ctx, t, f._t, f.dur ?? 1.2, { x: f.pos[0] * W2, y: f.pos[1] * H2 }, f.icon, f.size || 110);
    if (f.say != null && A) OV.drawBubble(ctx, W2, H2, t, f._t, f.dur ?? 1.4, scr(headOf(A)), f.say, f);
  }
  for (const f of sh.fx) if (f.stamp != null) OV.drawStamp(ctx, W2, H2, t, f._t, typeof f.stamp === 'string' ? { text: f.stamp } : f.stamp);
  for (const f of sh.fx) if (f.sign != null) { const o = typeof f.sign === 'string' ? { text: f.sign } : f.sign; const until = f.until != null ? T(f.until, sh) : 1e9; if (t < until) OV.drawSign(ctx, W2, H2, t, f.instant ? f._t - 1 : f._t, o); }
  // v2.0 Viral & Editorial 2D Motion Graphics Overlays
  for (const f of sh.fx) {
    if (f.speedLines) OV.drawSpeedLines(ctx, W2, H2, t, f._t, f.dur ?? .9, typeof f.speedLines === 'object' ? f.speedLines : f);
    if (f.shockwave) { const B = f.on ? sh.actors[f.on] : null; const pt = B ? scr(headOf(B)) : { x: W2 / 2, y: H2 / 2 }; OV.drawShockwave(ctx, W2, H2, t, f._t, f.dur ?? .55, pt, typeof f.shockwave === 'object' ? f.shockwave : f); }
    if (f.mindHook) OV.drawMindHook(ctx, W2, H2, t, f._t, f.dur ?? 1.6, typeof f.mindHook === 'string' ? { text: f.mindHook } : f.mindHook);
    if (f.statCounter) OV.drawStatCounter(ctx, W2, H2, t, f._t, f.dur ?? 1.8, typeof f.statCounter === 'object' ? f.statCounter : { to: f.statCounter });
    if (f.pollCard) OV.drawPollCard(ctx, W2, H2, t, f._t, f.dur ?? 2.0, f.pollCard);
    if (f.alertTicker) OV.drawAlertTicker(ctx, W2, H2, t, f._t, f.dur ?? 1.6, typeof f.alertTicker === 'string' ? { text: f.alertTicker } : f.alertTicker);
    if (f.countdown) OV.drawCountdown(ctx, W2, H2, t, f._t, f.dur ?? 1.5, typeof f.countdown === 'object' ? f.countdown : { from: f.countdown });
    if (f.kineticCard) OV.drawKineticCard(ctx, W2, H2, t, f._t, f.dur ?? 1.2, typeof f.kineticCard === 'string' ? { text: f.kineticCard } : f.kineticCard);
    if (f.pointerArrow) { const B = f.on ? sh.actors[f.on] : null; const pt = B ? scr(headOf(B)) : { x: W2 / 2, y: H2 / 2 }; OV.drawPointerArrow(ctx, W2, H2, t, f._t, f.dur ?? 1.4, pt, typeof f.pointerArrow === 'object' ? f.pointerArrow : f); }
    if (f.ruleCard) OV.drawRuleCard(ctx, W2, H2, t, f._t, f.dur ?? 1.9, typeof f.ruleCard === 'string' ? { text: f.ruleCard } : f.ruleCard);
    if (f.vsSplit) OV.drawVsSplit(ctx, W2, H2, t, f._t, f.dur ?? 1.6, f.vsSplit);
    if (f.notif) OV.drawNotif(ctx, W2, H2, t, f._t, f.dur ?? 1.8, typeof f.notif === 'string' ? { text: f.notif } : f.notif);
    if (f.cctv) OV.drawCctvOverlay(ctx, W2, H2, t, typeof f.cctv === 'object' ? f.cctv : {});
    if (f.redact) OV.drawRedactBar(ctx, W2, H2, t, f._t, f.dur ?? 1.8, typeof f.redact === 'string' ? { text: f.redact } : f.redact);
    if (f.highlighter) OV.drawHighlighterTitle(ctx, W2, H2, t, f._t, f.dur ?? 2.0, typeof f.highlighter === 'string' ? { text: f.highlighter } : f.highlighter);
    if (f.rpg) OV.drawRpgBox(ctx, W2, H2, t, f._t, f.dur ?? 2.0, typeof f.rpg === 'string' ? { text: f.rpg } : f.rpg);
    if (f.hoodieFace) { const B = f.on ? sh.actors[f.on] : null; const pt = B ? scr(headOf(B)) : { x: W2 / 2, y: H2 * .45 }; OV.drawHoodieFace(ctx, W2, H2, t, f._t, f.dur ?? 2.0, pt, typeof f.hoodieFace === 'object' ? f.hoodieFace : { expr: f.hoodieFace }); }
  }
  // captions
  if (CAP_MODE === 'word' && sh.captions !== false && style.captions !== false) { const w = CAPWORDS.find(w => t >= w.start && t < w.show); if (w) OV.drawCaption(ctx, W2, H2, [{ t: w.word, hl: w.hl }], t - w.start, { size: H2 > W2 ? 58 : 48, anim: 'pop', ...(style.caption || {}) }); }
  else if (sh.captions !== false && style.captions !== false) { const l = sh.lines_.find(l => t >= l.capStart && t < l.capEnd && l.text && !l.nocap); if (l) OV.drawCaption(ctx, W2, H2, OV.parseCaption(l.text), t - l.capStart, style.caption || {}); }
  for (const f of sh.fx) if (f.title) OV.drawTitle(ctx, W2, H2, t, f._t, f.dur ?? 1.0, typeof f.title === 'string' ? { text: f.title, style: f.style, bg: f.bg, color: f.color, size: f.size } : f.title);
  // flashes / fades
  if (tin.type === 'flash') OV.flash(ctx, W2, H2, 1 - clamp(age / .15));
  if (tin.type === 'fade') OV.flash(ctx, W2, H2, 1 - clamp(age / (tin.dur || .3)), '#000');
  const tout = typeof sh.out === 'string' ? { type: sh.out } : (sh.out || {}); if (tout.type === 'fade') OV.flash(ctx, W2, H2, clamp((t - (sh.end - (tout.dur || .3))) / (tout.dur || .3)), '#000');
  for (const f of sh.fx) { if (f.flash && t >= f._t) OV.flash(ctx, W2, H2, 1 - clamp((t - f._t) / .15), f.color || '#ffffff'); if (f.fade && t >= f._t) OV.flash(ctx, W2, H2, f.fade === 'out' ? clamp((t - f._t) / (f.dur || .4)) : 1 - clamp((t - f._t) / (f.dur || .4)), '#000'); }
  if (style.progress) OV.progressBar(ctx, W2, H2, t / DURATION, style.highlight);
  if (style.letterbox) OV.drawLetterbox(ctx, W2, H2, style.letterbox);
  ctx.restore();
  lap('overlays_2d');
  if (!encode) return null;
  const url = out.toDataURL(FMT, Number(Q.get('q') || .93)); lap('encode'); PROF.n++;
  return url;
}
async function streamFrames(from, to, uploadUrl, q = Number(Q.get('q') || .88), fmt = FMT) {
  const toBlob = () => new Promise(res => out.toBlob(res, fmt, q));
  let inflight = null;
  for (let i = from; i < to; i++) {
    frame(i, false);
    const blob = await toBlob();
    if (inflight) {
      const r = await inflight;
      if (!r.ok) throw new Error(`upload failed: ${r.status}`);
    }
    inflight = fetch(`${uploadUrl}?i=${i}`, { method: 'POST', body: blob });
  }
  if (inflight) {
    const r = await inflight;
    if (!r.ok) throw new Error(`upload failed: ${r.status}`);
  }
  return to - from;
}
// time frames [from, to) and return average ms per frame for each stage
function profile(from, to) {
  PROF.on = true; PROF.t = {}; PROF.n = 0; const t0 = performance.now();
  for (let i = from; i < to; i++) frame(i);
  PROF.on = false; const tot = performance.now() - t0;
  const per = Object.fromEntries(Object.entries(PROF.t).map(([k, v]) => [k, +(v / PROF.n).toFixed(1)]));
  return { frames: PROF.n, total_ms: +tot.toFixed(0), ms_per_frame: +(tot / PROF.n).toFixed(1), per_stage_ms: per };
}

// ============================================================== sound events (for the mixer)
function events() {
  const ev = []; const add = (t, sfx, gain = 1, why = '') => { if (sfx && t >= 0 && t <= DURATION) ev.push({ t: +t.toFixed(3), sfx, gain, why }); };
  const pick = (f, def, g = 1) => { if (f.sfx === false) return; add(f._t + (f.sfxOffset || 0), f.sfx || def, (f.gain ?? 1) * g, Object.keys(f).find(k => !k.startsWith('_') && k !== 'at') || ''); };
  SHOTS.forEach((sh, si) => {
    if (si > 0 && style.cutSfx) add(sh.start, style.cutSfx === true ? 'tick' : style.cutSfx, style.cutGain ?? .35, 'cut');
    const tin = typeof sh.in === 'string' ? sh.in : sh.in?.type; if (tin) add(sh.start, { flash: 'flash', zoom: 'whoosh', whip: 'whoosh', glitch: 'glitch', fade: null, zoomthrough: 'whoosh', spin: 'whoosh_long', 'slide-up': 'swish', 'slide-down': 'swish', 'slide-left': 'swish', 'slide-right': 'swish' }[tin], .8, 'transition');
    let prevMood = sh.mood || 'day';
    for (const f of sh.fx) {
      if (f.mood) { pick(f, f.mood === 'night' ? 'night_hit' : 'day_chime', f.mood === 'night' ? 1 : .7); prevMood = f.mood; }
      if (f.flicker) { const until = f.until != null ? T(f.until, sh) : sh.end, every = f.every || .22; for (let tt = f._t, k = 0; tt < until - .01; tt += every, k++) add(tt, f.sfx || (f.flicker[k % f.flicker.length] === 'night' ? 'night_hit' : 'day_chime'), .55, 'flicker'); }
      if (f.punch != null) pick(f, 'swish', .7); if (f.shake != null && (f.shake === true || f.shake >= .08)) pick(f, 'impact', clamp((f.shake === true ? .1 : f.shake) * 7, .4, 1));
      if (f.sign != null && !f.instant) pick(f, 'pop'); if (f.stamp != null) pick(f, 'stamp'); if (f.bulb) pick(f, 'ding'); if (f.sparkle || f.glint) pick(f, 'sparkle', .8);
      if (f.icon) pick(f, { zzz: 'snore', exclaim: 'alert', question: 'boop', heart: 'pop_small', anger: 'grr' }[f.icon] || 'pop_small', .8);
      if (f.say != null) pick(f, 'blip', .5); if (f.title) pick(f, (f.style || f.title.style) === 'banner' ? 'pop' : 'whoosh', .8);
      if (f.flash) pick(f, 'flash'); if (f.sfx && !['mood', 'flicker', 'punch', 'shake', 'sign', 'stamp', 'bulb', 'sparkle', 'glint', 'icon', 'say', 'title', 'flash'].some(k => f[k] != null)) add(f._t, f.sfx, f.gain ?? 1, 'sfx');
    }
    void prevMood;
    if (sh.cam.whip) add(T(sh.cam.whip.at, sh), 'whoosh', 1, 'whip');
    if (sh.cam.crash) { const t0 = T(sh.cam.crash.at, sh); add(t0 - .05, 'whoosh_long', 1, 'crash'); add(t0 + (sh.cam.crash.dur ?? .36), 'impact', .8, 'crash'); }
    // Automatic synchronized boom SFX for boom-* camera moves!
    const rawMove = typeof sh.cam.move === 'string' ? sh.cam.move : '';
    if (rawMove.startsWith('boom-')) {
      const boomSfx = {
        'boom-slam-in': ['whoosh_long', 'impact'],
        'boom-dutch-impact': ['impact'],
        'boom-whip-reveal': ['whoosh'],
        'boom-dolly-vertigo': ['riser'],
        'boom-god-reveal': ['riser', 'day_chime'],
        'boom-rocket-pullback': ['whoosh_long'],
        'boom-portal-push': ['riser'],
        'boom-snap-zoom': ['swish', 'pop'],
      }[rawMove] || ['whoosh'];
      boomSfx.forEach((s, k) => add(sh.start + k * .22, s, k === 0 ? .85 : .75, rawMove));
    }
    for (const f of sh.fx) {
      if (f.shockwave) add(f._t, 'impact', .9, 'shockwave');
      if (f.kick) add(f._t, 'impact', .95, 'kick');
      if (f.worldFx) {
        const wfxSfx = { explosion: 'impact', splash: 'whoosh_long', burst: 'impact', creak: 'stretch', notes: 'day_chime', fire: 'whoosh', ring: 'pop' }[f.worldFx];
        if (wfxSfx) add(f._t, wfxSfx, .9, f.worldFx);
      }
      if (f.speedLines) add(f._t, 'whoosh', .75, 'speedLines');
      if (f.mindHook || f.ruleCard || f.vsSplit || f.kineticCard || f.highlighter) add(f._t, 'whoosh', .75, 'card');
      if (f.statCounter || f.notif || f.pollCard) add(f._t, 'pop', .75, 'ui_pop');
      if (f.alertTicker) add(f._t, 'alert', .8, 'alert');
      if (f.redact) add(f._t + (f.redact.revealAt ?? .55), 'swish', .8, 'redact');
      if (f.rpg) add(f._t, 'blip', .65, 'rpg');
    }
    for (const A of Object.values(sh.actors)) {
      for (const a of A.acts) {
        if (a.p.sfx === false) continue; const g = a.p.gain ?? 1;
        if (a.n === 'clap') clapTimes(a.t0, a.dur, a.p.rate || 4.5).forEach(tt => add(tt, a.p.sfx || 'clap', .9 * g, 'clap'));
        if (a.n === 'slam') slamTimes(a.t0, a.dur, a.p.times || 1).forEach(tt => add(tt, a.p.sfx || 'impact', .9 * g, 'slam'));
        if (a.n === 'jump') add(a.t0, a.p.sfx || 'boing', .8 * g, 'jump');
        if (a.n === 'fall' || a.n === 'faint') add(a.t0 + a.dur * .62, a.p.sfx || 'thud', g, a.n);
        if (a.n === 'spin') add(a.t0, a.p.sfx || 'whoosh', .7 * g, 'spin');
        if ((a.n === 'grow' || a.n === 'shrink') && a.p.sfx !== false) add(a.t0, a.p.sfx || (a.n === 'grow' ? 'stretch' : 'shrink'), .55 * g, a.n);
        if (a.p.sfx && !['clap', 'slam', 'jump', 'fall', 'faint', 'spin', 'grow', 'shrink'].includes(a.n)) add(a.t0, a.p.sfx, g, a.n);
      }
      for (const v of A.vis) if (v.pop) add(v.t, v.on ? 'pop' : 'poof', .8, 'appear');
      if ((A.a.legs ?? 1) >= 4) for (const m of A.moves) for (let tt = m.t0 + .05; tt < m.t1; tt += .55) add(tt, 'step_big', .45, 'giant step'); // long-legged footsteps
      for (const m of A.moves) if (m.kind === 'slide') add(m.t0, 'whoosh', .6, 'slide');
    }
    // giant phone: a swipe sound each time the feed moves to the next post
    for (const p of sh.props) { const o = p.spec; if (o.type !== 'bigphone' || o.sfx === false) continue; const sp = Math.abs(o.speed ?? .8); if (!sp) continue;
      const stop = Math.min(sh.end, o.freeze ?? 1e9, o.off ?? 1e9); for (let k = Math.ceil(sh.start * sp - .35); (k + .35) / sp < stop; k++) { const tt = (k + .35) / sp; if (tt >= sh.start) add(tt, 'swipe', .5, 'phone swipe'); } }
    if (sh.crowd) for (const a of sh.crowd.acts) { if (a.n === 'clap' && a.p.sfx !== false) add(a.t0, a.p.sfx || 'applause', a.p.gain ?? 1, 'crowd clap'); if (a.n === 'cheer' && a.p.sfx !== false) add(a.t0, a.p.sfx || 'applause', .8, 'crowd cheer'); if (a.p.sfx && !['clap', 'cheer'].includes(a.n)) add(a.t0, a.p.sfx, a.p.gain ?? 1, 'crowd'); }
  });
  ev.sort((a, b) => a.t - b.t); return ev;
}

// ============================================================== boot
const PENDING_ASSETS = [];
sky.updateMatrixWorld(true); moon.updateMatrixWorld(true); clouds.updateMatrixWorld(true); stars.updateMatrixWorld(true); hemi.updateMatrixWorld(true);
makePlans();
if (PENDING_ASSETS.length) await Promise.all(PENDING_ASSETS);
// Flow (style.flow, default on): consecutive phrases in the same set on (roughly) the same subject don't hard-cut;
// the camera glides from the previous shot's last framing into the new angle, so moments connect.
if (style.flow !== false) SHOTS.forEach((sh, i) => {
  if (!i || sh.in != null || sh.flow === false || SHOTS[i - 1].set !== sh.set) return;
  const a = stageFrame(sh.start - 1e-3, true).F, A = { pos: a.pos.clone(), look: a.look.clone(), fov: a.fov };
  const b = stageFrame(sh.start + 1e-3, true).F; const dur = sh.end - sh.start, S = b.S || 6;
  const travel = (A.pos.distanceTo(b.pos) + .5 * A.look.distanceTo(b.look)) / S; // in frame widths
  // glide only when it stays calm (average under 0.6 frame widths per second over most of the phrase); otherwise cut
  if (A.look.distanceTo(b.look) < 3.5 && travel / (dur * .8) <= .6) { sh._prevEnd = A; sh._glide = dur * .8; }
});
lastShot = null;
// warm-up: compile shaders once per unique (set, mood) pair
const _compiled = new Set();
for (const sh of SHOTS) {
  const mk = `${sh.set.name}:${moodAt(sh, sh.start)}`;
  if (_compiled.has(mk)) continue;
  _compiled.add(mk);
  stageFrame((sh.start + sh.end) / 2, true);
  renderer.compile(scene, camera);
}
lastShot = null;
await document.fonts.load("800 50px 'BS Bold'"); await document.fonts.load("900 50px 'BS Black'");
window.ENGINE = {
  debugCam: (t) => { const { sh, F } = stageFrame(t); return { shot: sh.si, pos: F.pos.toArray().map(v => +v.toFixed(2)), look: F.look.toArray().map(v => +v.toFixed(2)), fov: +F.fov.toFixed(1), S: F.S }; },
  info: () => ({ fps: FPS, frames: FRAMES, duration: DURATION, width: story.width || 720, height: story.height || 1280, renderWidth: W, renderHeight: H, glRenderer: GL_RENDERER, isSoftGL: IS_SOFT_GL, timing: timingFile ? (timingFile.source || 'file') : 'estimated', shots: SHOTS.map(s => ({ i: s.si, start: +s.start.toFixed(3), end: +s.end.toFixed(3), set: s.set.name, lines: s.lines_.map(l => l.text) })), lines: LINES.map(l => ({ text: l.text, start: +l.start.toFixed(3), end: +l.end.toFixed(3) })), warnings, library: { sets: Object.keys(SETS), props: Object.keys(PROPS), actions: Object.keys(ACTIONS), expressions: Object.keys(EXPRESSIONS), presets: Object.keys(PRESETS), icons: OV.ICONS, anime_presets: ANIME_PRESETS } }),
  events, frame, streamFrames, profile, actorsAt: (t) => { const { sh } = stageFrame(t); return Object.entries(sh.actors).map(([n, A]) => ({ n, pos: A.c.root.position.toArray().map(v => +v.toFixed(2)), vis: A.c.root.visible, scale: +A.c.root.scale.x.toFixed(2), legs: A.legNow })); }, capWords: () => CAPWORDS.map(w => [w.word, w.hl ? 1 : 0, +w.start.toFixed(2), +w.show.toFixed(2)]),
  debugFit: (si, over = {}, uu = .5) => { const sh = SHOTS[si]; const t = (sh.start + sh.end) / 2; stageFrame(t); const spec = { ...sh.cam, ...over }; const F = applyMove(frameShot(spec, sh, t), { ...spec, move: fitMoves(sh), amount: undefined }, uu);
    const tg = targetsOf(spec.on ?? Object.keys(sh.actors)[0], sh, t); const p = tg[0].feet.clone().lerp(tg[0].head, .5); const d = p.distanceTo(F.pos); const dir = p.clone().sub(F.pos).normalize();
    RAY.set(F.pos, dir); RAY.far = d - 1; const h = RAY.intersectObjects([sh.set.group], true).slice(0, 3).map(x => ({ dist: +x.distance.toFixed(2), pt: x.point.toArray().map(v => +v.toFixed(2)), geo: x.object.geometry.type, verts: x.object.geometry.attributes.position.count }));
    return { cam: F.pos.toArray().map(v => +v.toFixed(2)), target: p.toArray().map(v => +v.toFixed(2)), head: tg[0].head.toArray().map(v => +v.toFixed(2)), feet: tg[0].feet.toArray().map(v => +v.toFixed(2)), d: +d.toFixed(2), hits: h, spec }; },
  stats: () => { const merge = MERGE_STATS; let meshes = 0, geos = new Set(), mats = new Set(); scene.traverse(o => { if (o.isMesh) { meshes++; geos.add(o.geometry.uuid); mats.add(o.material.uuid); } }); return { merge, meshes, geometries: geos.size, materials: mats.size, calls: renderer.info.render.calls, triangles: renderer.info.render.triangles, textures: renderer.info.memory.textures }; },
  frameAt: (t) => frame(Math.round(t * FPS)),
  sheet: (times, cols = 6, tw = 240) => {
    const th = Math.round(tw * H / W), rows = Math.ceil(times.length / cols); const c = document.createElement('canvas'); c.width = cols * tw; c.height = rows * th; const g = c.getContext('2d'); g.fillStyle = '#000'; g.fillRect(0, 0, c.width, c.height);
    times.forEach((tt, k) => { frame(Math.round(tt * FPS), false); const x = (k % cols) * tw, y = Math.floor(k / cols) * th; g.drawImage(out, x, y, tw, th); g.fillStyle = 'rgba(0,0,0,.7)'; g.fillRect(x, y, 64, 22); g.fillStyle = '#ffdc1f'; g.font = "bold 15px sans-serif"; g.fillText(tt.toFixed(2) + 's', x + 5, y + 16); const sh = SHOTS.find(s => tt >= s.start && tt < s.end); if (sh && Math.abs(tt - sh.start) < .06) { g.fillStyle = '#ff3b30'; g.fillRect(x, y, 4, th); } });
    return c.toDataURL('image/jpeg', .85);
  },
};
window.READY = true;
