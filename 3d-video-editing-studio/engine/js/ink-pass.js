// Screen-space World Ink Outline Pass (adapted from claude-animated-shorts/ink.ts to native Three.js EffectComposer).
// Draws crisp near-black (#0a080d) 2.5D animated silhouettes + 35° normal creases on 3D architecture/props while
// keeping 2D hand-inked character cards, sky, clouds, and FX sprites cleanly on layer NOINK = 3!
import * as THREE from 'three';
import { Pass, FullScreenQuad } from 'three/addons/postprocessing/Pass.js';

export const NOINK = 3;

const FS_VERT = /* glsl */ `
varying vec2 vUv;
void main() { vUv = uv; gl_Position = vec4(position.xy, 0.0, 1.0); }`;

const NORMAL_VERT = /* glsl */ `
#include <common>
uniform mat3 cutUv;
varying vec3 vN;
varying vec3 vV;
varying vec2 vCut;
void main() {
  #include <beginnormal_vertex>
  #include <defaultnormal_vertex>
  vN = transformedNormal;
  vCut = (cutUv * vec3(uv, 1.0)).xy;
  #include <begin_vertex>
  #include <project_vertex>
  vV = mvPosition.xyz;
}`;

const NORMAL_FRAG = /* glsl */ `
uniform sampler2D tCut;
uniform float cut;
varying vec3 vN;
varying vec3 vV;
varying vec2 vCut;
void main() {
  if (cut > 0.0 && texture2D(tCut, vCut).a < cut) discard;
  vec3 n;
  if (dot(vN, vN) < 1e-8) n = normalize(cross(dFdx(vV), dFdy(vV)));
  else n = normalize(vN) * (gl_FrontFacing ? 1.0 : -1.0);
  gl_FragColor = vec4(n, 1.0);
}`;

const DEPTH_ONLY_FRAG = /* glsl */ `
uniform sampler2D tCut;
uniform float cut;
varying vec2 vCut;
void main() {
  if (cut > 0.0 && texture2D(tCut, vCut).a < cut) discard;
  gl_FragColor = vec4(1.0);
}`;

const MASK_FRAG = /* glsl */ `
#include <packing>
uniform sampler2D tNormal;
uniform sampler2D tDepth;
uniform sampler2D tMainDepth;
uniform vec2 texel;
uniform float cNear;
uniform float cFar;
uniform float p00;
uniform float p11;
uniform float wNear;
uniform float wFar;
uniform float dNear;
uniform float dFar;
uniform float creaseScale;
uniform float depthLo;
uniform float depthHi;
uniform float cosLo;
uniform float cosHi;
uniform float concaveGain;
uniform float farOpacity;
uniform float fadeNear;
uniform float fadeFar;
uniform float strength;
uniform float pxScale;
uniform vec2 fogRange;
uniform float fogStart;
varying vec2 vUv;

const vec2 STEP[4] = vec2[4](vec2(1.0, 0.0), vec2(0.0, 1.0), vec2(1.0, 1.0), vec2(1.0, -1.0));
const float SLEN[4] = float[4](1.0, 1.0, 1.41421, 1.41421);
#define RMAX 7

float dist(sampler2D t, vec2 uv) { return -perspectiveDepthToViewZ(texture2D(t, uv).x, cNear, cFar); }
vec3 viewPos(vec2 uv, float d) { vec2 n = uv * 2.0 - 1.0; return vec3(n.x * d / p00, n.y * d / p11, -d); }

float crease(vec3 n0, vec3 P0, float zc, vec2 uq, float zq) {
  vec4 nq = texture2D(tNormal, uq);
  if (nq.a < 0.5 || abs(zq - zc) > zc * depthLo) return 0.0;
  float k = 1.0 - smoothstep(cosHi, cosLo, dot(n0, nq.xyz));
  if (dot(viewPos(uq, zq) - P0, n0) > 0.0) k *= concaveGain;
  return k;
}

void main() {
  vec4 nc = texture2D(tNormal, vUv);
  if (nc.a < 0.5) { gl_FragColor = vec4(0.0); return; }
  float zc = dist(tDepth, vUv);

  // Respect foreground 2D cards (NOINK layer) so world ink never draws over characters standing in front
  float zm = dist(tMainDepth, vUv);
  zm = min(zm, dist(tMainDepth, vUv + vec2(texel.x, 0.0)));
  zm = min(zm, dist(tMainDepth, vUv - vec2(texel.x, 0.0)));
  zm = min(zm, dist(tMainDepth, vUv + vec2(0.0, texel.y)));
  zm = min(zm, dist(tMainDepth, vUv - vec2(0.0, texel.y)));
  if (zm < zc * 0.985 - 0.03) { gl_FragColor = vec4(0.0); return; }

  float t = clamp(log(max(zc, 0.1) / dNear) / log(dFar / dNear), 0.0, 1.0);
  float w = mix(wNear, wFar, t) * pxScale;
  float hc = 0.5 * w * creaseScale;
  float Wc = 1.0 / max(zc, 0.05);
  vec3 n0 = nc.xyz;
  vec3 P0 = viewPos(vUv, zc);
  float eD = 0.0, eN = 0.0;
  for (int a = 0; a < 4; a++) {
    for (int r = 1; r <= RMAX; r++) {
      vec2 o = STEP[a] * texel * float(r);
      float d = (float(r) - 0.5) * SLEN[a];
      float cw = clamp(w + 0.5 - d, 0.0, 1.0);
      float ch = clamp(hc + 0.5 - d, 0.0, 1.0);
      if (cw <= 0.0 && ch <= 0.0) break;
      float z1 = dist(tDepth, vUv - o), z2 = dist(tDepth, vUv + o);
      float s = (1.0 / max(z1, 0.05) + 1.0 / max(z2, 0.05) - 2.0 * Wc) / Wc;
      eD = max(eD, smoothstep(depthLo, depthHi, -s) * cw);
      if (ch > 0.0) eN = max(eN, max(crease(n0, P0, zc, vUv - o, z1), crease(n0, P0, zc, vUv + o, z2)) * ch);
    }
  }
  float ink = max(eD, eN) * strength * mix(1.0, farOpacity, t) * (1.0 - smoothstep(fadeNear, fadeFar, zc));
  float f0 = max(fogRange.x, fogStart);
  float fogK = fogRange.y > f0 ? clamp((zc - f0) / (fogRange.y - f0), 0.0, 1.0) : 0.0;
  gl_FragColor = vec4(ink, fogK, 0.0, 1.0);
}`;

const COMP_FRAG = /* glsl */ `
uniform sampler2D tDiffuse;
uniform sampler2D tMask;
uniform vec2 texel;
uniform vec3 inkColor;
uniform vec3 fogColor;
uniform float fogInk;
varying vec2 vUv;
float m(float x, float y) { return texture2D(tMask, vUv + vec2(x, y) * texel).r; }
void main() {
  float a = (4.0 * m(0.0, 0.0)
    + 2.0 * (m(1.0, 0.0) + m(-1.0, 0.0) + m(0.0, 1.0) + m(0.0, -1.0))
    + m(1.0, 1.0) + m(-1.0, 1.0) + m(1.0, -1.0) + m(-1.0, -1.0)) / 16.0;
  vec4 c = texture2D(tDiffuse, vUv);
  float fk = texture2D(tMask, vUv).g;
  vec3 inkC = mix(inkColor, fogColor, fk * fogInk);
  vec3 g = pow(max(c.rgb, 0.0), vec3(1.0 / 2.2));
  gl_FragColor = vec4(pow(mix(g, pow(inkC, vec3(1.0 / 2.2)), a), vec3(2.2)), c.a);
}`;

export class WorldInkPass extends Pass {
  constructor(scene, camera, opts = {}) {
    super();
    this.scene = scene;
    this.camera = camera;
    this.camera.layers.enable(NOINK);
    this.needsSwap = true;
    this.enabled = false;

    const o = {
      color: '#09070e', strength: 0.96, widthNear: 4.4, widthFar: 2.6,
      distNear: 6, distFar: 95, creaseScale: 0.78, depthLo: 0.012, depthHi: 0.035,
      angleLo: 36, angleHi: 52, concaveGain: 0.65, farOpacity: 0.9, fadeNear: 140, fadeFar: 420,
      ...opts,
    };

    const mkRT = (withDepth) => new THREE.WebGLRenderTarget(1, 1, {
      type: withDepth ? THREE.HalfFloatType : THREE.UnsignedByteType,
      minFilter: THREE.NearestFilter, magFilter: THREE.NearestFilter,
      generateMipmaps: false, depthBuffer: withDepth,
      ...(withDepth ? { depthTexture: new THREE.DepthTexture(1, 1, THREE.UnsignedIntType) } : {}),
    });

    this.worldRT = mkRT(true);
    this.mainDepthRT = mkRT(true);
    this.maskRT = mkRT(false);

    const bindCutout = (mat) => {
      mat.onBeforeRender = (_r, _s, _c, _g, object, group) => {
        const m = object.material;
        const src = Array.isArray(m) ? m[group?.materialIndex ?? 0] : m;
        const map = src && src.alphaTest > 0 ? src.map : null;
        mat.uniforms.tCut.value = map;
        mat.uniforms.cut.value = map ? src.alphaTest : 0;
        if (map) { map.updateMatrix(); mat.uniforms.cutUv.value.copy(map.matrix); }
        mat.uniformsNeedUpdate = true;
      };
    };

    this.normalMat = new THREE.ShaderMaterial({
      vertexShader: NORMAL_VERT, fragmentShader: NORMAL_FRAG, side: THREE.DoubleSide,
      uniforms: { tCut: { value: null }, cut: { value: 0 }, cutUv: { value: new THREE.Matrix3() } },
    });
    bindCutout(this.normalMat);

    this.depthOnlyMat = new THREE.ShaderMaterial({
      vertexShader: NORMAL_VERT, fragmentShader: DEPTH_ONLY_FRAG, side: THREE.DoubleSide,
      uniforms: { tCut: { value: null }, cut: { value: 0 }, cutUv: { value: new THREE.Matrix3() } },
    });
    bindCutout(this.depthOnlyMat);

    const texel = new THREE.Vector2(1, 1);
    this.maskMat = new THREE.ShaderMaterial({
      vertexShader: FS_VERT, fragmentShader: MASK_FRAG, depthTest: false, depthWrite: false,
      uniforms: {
        tNormal: { value: this.worldRT.texture },
        tDepth: { value: this.worldRT.depthTexture },
        tMainDepth: { value: this.mainDepthRT.depthTexture },
        texel: { value: texel }, cNear: { value: 0.1 }, cFar: { value: 2000 }, p00: { value: 1 }, p11: { value: 1 },
        wNear: { value: o.widthNear }, wFar: { value: o.widthFar }, dNear: { value: o.distNear }, dFar: { value: o.distFar },
        creaseScale: { value: o.creaseScale }, depthLo: { value: o.depthLo }, depthHi: { value: o.depthHi },
        cosLo: { value: Math.cos((o.angleLo * Math.PI) / 180) }, cosHi: { value: Math.cos((o.angleHi * Math.PI) / 180) },
        concaveGain: { value: o.concaveGain }, farOpacity: { value: o.farOpacity },
        fadeNear: { value: o.fadeNear }, fadeFar: { value: o.fadeFar },
        strength: { value: o.strength }, pxScale: { value: 1 },
        fogRange: { value: new THREE.Vector2(0, 0) }, fogStart: { value: 55 },
      },
    });
    this.compMat = new THREE.ShaderMaterial({
      vertexShader: FS_VERT, fragmentShader: COMP_FRAG, depthTest: false, depthWrite: false,
      uniforms: {
        tDiffuse: { value: null }, tMask: { value: this.maskRT.texture },
        texel: { value: texel }, inkColor: { value: new THREE.Color(o.color) },
        fogColor: { value: new THREE.Color('#b8d0ec') }, fogInk: { value: 0.28 },
      },
    });
    this.fsQuad = new FullScreenQuad(this.maskMat);
    this._clearCol = new THREE.Color();
  }

  setSize(w, h) {
    this.worldRT.setSize(w, h);
    this.mainDepthRT.setSize(w, h);
    this.maskRT.setSize(w, h);
    this.maskMat.uniforms.texel.value.set(1 / w, 1 / h);
    this.maskMat.uniforms.pxScale.value = h / 1920;
  }

  render(renderer, writeBuffer, readBuffer) {
    const scene = this.scene, cam = this.camera;
    const autoClear = renderer.autoClear, shadowAuto = renderer.shadowMap.autoUpdate;
    const mask = cam.layers.mask, ov = scene.overrideMaterial, bg = scene.background;
    renderer.getClearColor(this._clearCol);
    const ca = renderer.getClearAlpha();
    renderer.autoClear = false;
    renderer.shadowMap.autoUpdate = false;
    scene.background = null;

    // 1. World-only normals & depth (excludes NOINK cards, sky, clouds, FX)
    cam.layers.disable(NOINK);
    scene.overrideMaterial = this.normalMat;
    renderer.setClearColor(0x000000, 0);
    renderer.setRenderTarget(this.worldRT);
    renderer.clear(true, true, false);
    renderer.render(scene, cam);

    // 2. Full depth (including NOINK foreground cards) so characters occlude background ink cleanly
    cam.layers.mask = mask;
    scene.overrideMaterial = this.depthOnlyMat;
    renderer.setRenderTarget(this.mainDepthRT);
    renderer.clear(true, true, false);
    renderer.render(scene, cam);

    scene.overrideMaterial = ov;
    scene.background = bg;
    renderer.shadowMap.autoUpdate = shadowAuto;
    renderer.setClearColor(this._clearCol, ca);

    // 3. Edge & crease mask
    const u = this.maskMat.uniforms, e = cam.projectionMatrix.elements;
    u.cNear.value = cam.near; u.cFar.value = cam.far; u.p00.value = e[0]; u.p11.value = e[5];
    if (scene.fog?.isFog && scene.fog.near < 4000) {
      u.fogRange.value.set(scene.fog.near, scene.fog.far);
      this.compMat.uniforms.fogColor.value.copy(scene.fog.color);
    } else {
      u.fogRange.value.set(0, 0);
    }
    this.fsQuad.material = this.maskMat;
    renderer.setRenderTarget(this.maskRT);
    this.fsQuad.render(renderer);

    // 4. Composite anti-aliased ink onto scene image
    this.compMat.uniforms.tDiffuse.value = readBuffer.texture;
    this.fsQuad.material = this.compMat;
    renderer.setRenderTarget(this.renderToScreen ? null : writeBuffer);
    this.fsQuad.render(renderer);
    renderer.autoClear = autoClear;
  }

  dispose() {
    this.worldRT.depthTexture?.dispose(); this.worldRT.dispose();
    this.mainDepthRT.depthTexture?.dispose(); this.mainDepthRT.dispose();
    this.maskRT.dispose(); this.normalMat.dispose(); this.depthOnlyMat.dispose();
    this.maskMat.dispose(); this.compMat.dispose(); this.fsQuad.dispose();
  }
}

export function markNoInk(obj) {
  if (!obj) return obj;
  obj.layers.set(NOINK);
  obj.traverse?.(c => { c.layers.set(NOINK); });
  return obj;
}
