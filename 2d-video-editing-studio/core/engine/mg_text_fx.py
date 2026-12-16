#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""mg_text_fx.py — Android-first pure-Python (Pillow + NumPy) port of `assets/mg-kit/`
(`text.js`, `fx-glow.js`, `fx-light.js`, `presets.js`) for 2D Video Editing Studio.

Provides Hollywood / After Effects kinetic typography & cinema light FX natively inside
`core/engine/kit.py` and `core/engine/render.py` with ZERO browser or Mac-only dependencies:
  - MATERIALS_3D: 7 sculpted 4-stop vertical lighting materials (`silver-3d`, `gold-3d`,
    `crimson-3d`, `violet-3d`, `cobalt-3d`, `emerald-3d`, `obsidian-3d`)
  - apply_sculpted_material(): 4-stop metallic gradient + fused micro bottom lip (zero ghosting)
  - apply_deep_glow(): multi-pass downsampled blur pyramid (`fx-glow.js` screen bloom)
  - apply_light_sweep(): animated diagonal specular sheen gliding across titles (`fx-light.js`)
  - apply_light_leak(): warm organic 35mm cinema edge light leak (`fx-light.js`)
"""
import math
import numpy as np
from PIL import Image, ImageFilter

# Exact 7 Sculpted 2.5D Materials ported from `assets/mg-kit/text.js` (MATERIALS_3D)
MATERIALS_3D = {
    "silver-3d":  {"face": ["#FFFFFF", "#F4F6FA", "#CFD8E6", "#95A2B5"], "lip": "#2E3A4D", "glow": (235, 244, 255)},
    "gold-3d":    {"face": ["#FFFCE0", "#FCD34D", "#D99B1E", "#8A5610"], "lip": "#422006", "glow": (255, 212, 102)},
    "crimson-3d": {"face": ["#FF8A8A", "#E63946", "#B91C1C", "#6B0F1A"], "lip": "#450A0A", "glow": (255, 72, 92)},
    "violet-3d":  {"face": ["#F3E8FF", "#C084FC", "#7E22CE", "#3B0764"], "lip": "#2E1065", "glow": (198, 128, 255)},
    "cobalt-3d":  {"face": ["#DBEAFE", "#60A5FA", "#2563EB", "#1E40AF"], "lip": "#0F172A", "glow": (96, 175, 255)},
    "emerald-3d": {"face": ["#BBF7D0", "#22C55E", "#15803D", "#052E16"], "lip": "#022C22", "glow": (68, 232, 145)},
    "obsidian-3d":{"face": ["#6B7280", "#374151", "#1F2937", "#0B0F16"], "lip": "#000000", "glow": (160, 175, 200)},
}


def _hex_rgb(h):
    s = str(h).lstrip("#")
    return tuple(int(s[i:i + 2], 16) for i in (0, 2, 4))


def apply_sculpted_material(rgba_im, material="silver-3d", preserve_colored=True, lip_px=0):
    """Apply a sculpted 4-stop vertical lighting material (`text.js` drawSculpted3DText)
    onto a rendered RGBA text sprite. Preserves colored *accent* words when `preserve_colored=True`."""
    mat = MATERIALS_3D.get(material) if isinstance(material, str) else material
    if not mat or rgba_im is None:
        return rgba_im
    im = rgba_im.convert("RGBA")
    arr = np.asarray(im, dtype=np.float32).copy()
    H, W = arr.shape[:2]
    if H < 2 or W < 2:
        return im

    stops_rgb = [_hex_rgb(c) for c in mat["face"]]
    pos = [0.0, 0.22, 0.64, 1.0] if len(stops_rgb) == 4 else list(np.linspace(0.0, 1.0, len(stops_rgb)))
    ys = np.linspace(0.0, 1.0, H, dtype=np.float32)[:, None]
    grad = np.zeros((H, 1, 3), dtype=np.float32)
    for i in range(len(stops_rgb) - 1):
        p0, p1 = pos[i], pos[i + 1]
        c0, c1 = stops_rgb[i], stops_rgb[i + 1]
        m = (ys >= p0) & (ys <= p1)
        f = np.clip((ys - p0) / max(1e-5, p1 - p0), 0.0, 1.0)
        for ch in range(3):
            grad[:, :, ch] = np.where(m, c0[ch] * (1.0 - f) + c1[ch] * f, grad[:, :, ch])

    alpha = arr[..., 3]
    if preserve_colored:
        # Apply metallic gradient to near-neutral white/ivory text; keep vividly colored *accent* words untouched
        spread = arr[..., :3].max(axis=-1) - arr[..., :3].min(axis=-1)
        mask = ((alpha > 10.0) & (spread < 42.0) & (arr[..., :3].mean(axis=-1) > 150.0))[..., None]
    else:
        mask = (alpha > 10.0)[..., None]

    arr[..., :3] = np.where(mask, grad, arr[..., :3])
    face = Image.fromarray(np.clip(arr, 0, 255).astype(np.uint8), "RGBA")

    # Optional micro fused bottom lip (1-2px ONLY on giant display text, zero offset duplication!)
    lip_px = int(max(0, min(3, lip_px)))
    if lip_px > 0:
        lip_rgb = _hex_rgb(mat.get("lip", "#1E1B24"))
        lip_im = Image.new("RGBA", face.size, lip_rgb + (0,))
        lip_im.putalpha(face.getchannel("A"))
        out = Image.new("RGBA", (W, H + lip_px), (0, 0, 0, 0))
        for d in range(lip_px, 0, -1):
            out.alpha_composite(lip_im, (0, d))
        out.alpha_composite(face, (0, 0))
        return out
    return face


def apply_deep_glow(rgba_im, color=None, intensity=0.55, S=1.0):
    """Multi-pass downsampled optical bloom (`fx-glow.js` pyramid glow).
    Produces silky cinema optical bloom around text/highlights with zero harsh halo rings."""
    if rgba_im is None or intensity <= 0.01:
        return rgba_im
    im = rgba_im.convert("RGBA")
    w, h = im.size
    pad = max(14, int(round(32 * S * max(0.6, intensity))))
    W, H = w + pad * 2, h + pad * 2

    if color is not None:
        base_glow = Image.new("RGBA", im.size, tuple(int(c) for c in color[:3]) + (0,))
        base_glow.putalpha(im.getchannel("A"))
    else:
        base_glow = im

    padded = Image.new("RGBA", (W, H), (0, 0, 0, 0))
    padded.paste(base_glow, (pad, pad))

    # 2-tier downsampled bloom pyramid (fast on Android ARM64, silky smooth Gaussian falloff!)
    b1 = padded.resize((max(4, W // 4), max(4, H // 4)), Image.BILINEAR).filter(ImageFilter.GaussianBlur(radius=max(1.2, 2.4 * S)))
    b1 = b1.resize((W, H), Image.BILINEAR)
    b2 = padded.resize((max(4, W // 12), max(4, H // 12)), Image.BILINEAR).filter(ImageFilter.GaussianBlur(radius=max(1.5, 2.8 * S)))
    b2 = b2.resize((W, H), Image.BILINEAR)

    a1 = np.asarray(b1, dtype=np.float32)
    a2 = np.asarray(b2, dtype=np.float32)
    k = max(0.0, min(1.3, float(intensity)))
    a1[..., 3] = np.clip(a1[..., 3] * (0.58 * k), 0, 255)
    a2[..., 3] = np.clip(a2[..., 3] * (0.42 * k), 0, 255)

    out = Image.new("RGBA", (W, H), (0, 0, 0, 0))
    out.alpha_composite(Image.fromarray(a2.astype(np.uint8), "RGBA"))
    out.alpha_composite(Image.fromarray(a1.astype(np.uint8), "RGBA"))
    out.alpha_composite(im, (pad, pad))
    return out


def apply_light_sweep(rgba_im, progress, angle_deg=32.0, width_frac=0.22, intensity=0.58, color=(255, 248, 228)):
    """Animated diagonal specular cinema light sweep gliding cleanly inside text glyphs (`fx-light.js`).
    progress: 0.0 -> 1.0."""
    p = float(progress)
    if rgba_im is None or p <= 0.01 or p >= 0.99 or intensity <= 0.01:
        return rgba_im
    im = rgba_im.convert("RGBA")
    arr = np.asarray(im, dtype=np.float32).copy()
    H, W = arr.shape[:2]
    if W < 4 or H < 4:
        return im

    rad = math.radians(angle_deg)
    ca, sa = math.cos(rad), math.sin(rad)
    yy, xx = np.mgrid[0:H, 0:W].astype(np.float32)
    # Project coordinates onto diagonal sweep axis normalized to [-0.3, 1.3]
    proj = (xx * ca + yy * sa) / max(1.0, W * ca + H * sa)
    center = -0.25 + p * 1.50
    half_w = max(0.04, float(width_frac) * 0.5)
    band = np.clip(1.0 - np.abs(proj - center) / half_w, 0.0, 1.0)
    band = (band * band * (3.0 - 2.0 * band)) * float(intensity)

    # Mask strictly inside visible text pixels (alpha > 20)
    alpha_k = np.clip(arr[..., 3] / 255.0, 0.0, 1.0)
    boost = (band * alpha_k)[..., None]
    col_v = np.array([[color[:3]]], dtype=np.float32)
    # Screen-like specular highlight inside the letters
    arr[..., :3] = np.clip(arr[..., :3] + (col_v - arr[..., :3] * 0.35) * boost, 0.0, 255.0)
    return Image.fromarray(arr.astype(np.uint8), "RGBA")


def apply_light_leak(rgb_im, t, intensity=0.22, color=(255, 168, 96), corner="top_right"):
    """Subtle warm organic 35mm cinema edge light leak (`fx-light.js`) for dramatic scenes."""
    if rgb_im is None or intensity <= 0.005:
        return rgb_im
    arr = np.asarray(rgb_im, dtype=np.float32).copy()
    H, W = arr.shape[:2]
    # Gentle breathing modulation
    breath = 0.72 + 0.28 * math.sin(float(t) * 1.45)
    amp = float(intensity) * breath
    ox = W * (0.94 if "right" in corner else 0.06)
    oy = H * (0.08 if "top" in corner else 0.92)
    yy, xx = np.mgrid[0:H, 0:W].astype(np.float32)
    dist = np.hypot((xx - ox) / max(1.0, W * 0.65), (yy - oy) / max(1.0, H * 0.75))
    falloff = np.clip(1.0 - dist, 0.0, 1.0) ** 2.2 * amp
    col_v = np.array([[color[:3]]], dtype=np.float32)
    # Screen blend: 1 - (1 - a)*(1 - b)
    leak = col_v * falloff[..., None]
    arr = 255.0 - (255.0 - arr) * (255.0 - leak) / 255.0
    return Image.fromarray(np.clip(arr, 0, 255).astype(np.uint8), "RGB")
