# -*- coding: utf-8 -*-
"""fx_cinema.py — After-Effects-grade 3D perspective stage, 3D card tilt with glass sheen
& mirror floor reflection, volumetric god-rays + 3-depth bokeh atmosphere, laser-line
mask typography reveal, and optical anamorphic flare wipe transitions.

All functions are:
  * 100% seek-safe (pure deterministic functions of `t` / `progress`)
  * Python 3.9 compatible (`from __future__ import annotations`, zero 3.12 syntax)
  * Mobile-safe & fast (`cv2` fast path with full pure-PIL/NumPy fallback)
  * Memory-bounded (tiny LRU caches, slice-level bokeh stamping, zero leaks)
"""
from __future__ import annotations

import math
from typing import Dict, List, Optional, Tuple

import numpy as np
from PIL import Image, ImageDraw, ImageFilter

try:
    import cv2  # type: ignore
    _HAS_CV2 = True
except Exception:
    cv2 = None  # type: ignore
    _HAS_CV2 = False

# Pillow >= 9.1 / < 9.1 compatibility aliases
_RESAMPLE_BILINEAR = getattr(getattr(Image, "Resampling", Image), "BILINEAR", 2)
_RESAMPLE_BICUBIC = getattr(getattr(Image, "Resampling", Image), "BICUBIC", 3)
_TRANSFORM_PERSPECTIVE = getattr(getattr(Image, "Transform", Image), "PERSPECTIVE", 2)

# Bounded tiny caches (Android-safe RAM ceiling)
_FLOOR_BASE_CACHE: Dict[Tuple, Tuple[np.ndarray, int, np.ndarray, np.ndarray]] = {}
_FLOOR_BASE_MAX = 6
_BOKEH_KERNEL_CACHE: Dict[Tuple[int, int], np.ndarray] = {}
_BOKEH_KERNEL_MAX = 64
_PARTICLE_TABLE_CACHE: Dict[str, Tuple[np.ndarray, ...]] = {}

_ATMO_PRESETS: Dict[str, Dict[str, object]] = {
    "gold_dust": {
        "seed": 4109,
        "ray_colors": ((255, 224, 146), (245, 200, 82), (255, 238, 192), (236, 192, 92)),
        "ray_alpha": 0.092,
        "mote_colors": ((245, 200, 82), (255, 238, 194), (235, 184, 68)),
        "near_alpha": 0.18,
    },
    "emerald_rays": {
        "seed": 5217,
        "ray_colors": ((46, 214, 156), (212, 175, 55), (16, 185, 129), (232, 204, 126)),
        "ray_alpha": 0.088,
        "mote_colors": ((16, 185, 129), (212, 175, 55), (110, 231, 183)),
        "near_alpha": 0.18,
    },
    "cinema_bokeh": {
        "seed": 6329,
        "ray_colors": ((248, 176, 84), (72, 194, 208), (255, 214, 146), (96, 188, 212)),
        "ray_alpha": 0.090,
        "mote_colors": ((245, 172, 78), (76, 198, 212), (255, 228, 182)),
        "near_alpha": 0.18,
    },
    "light_mist": {
        "seed": 7433,
        "ray_colors": ((255, 242, 204), (244, 220, 168), (255, 248, 226), (238, 214, 162)),
        "ray_alpha": 0.085,
        "mote_colors": ((222, 188, 122), (255, 246, 220), (198, 162, 98)),
        "near_alpha": 0.16,
    },
}


def _clamp(v: float, lo: float = 0.0, hi: float = 1.0) -> float:
    return lo if v < lo else (hi if v > hi else v)


def _solve_pil_perspective_coeffs(
    src_pts: np.ndarray,
    dst_pts: np.ndarray,
) -> Tuple[float, float, float, float, float, float, float, float]:
    """Solve 8-parameter inverse homography mapping output (dst) -> input (src) for PIL."""
    rows: List[List[float]] = []
    rhs: List[float] = []
    for (sx, sy), (dx, dy) in zip(src_pts, dst_pts):
        rows.append([float(dx), float(dy), 1.0, 0.0, 0.0, 0.0, -float(sx) * float(dx), -float(sx) * float(dy)])
        rhs.append(float(sx))
        rows.append([0.0, 0.0, 0.0, float(dx), float(dy), 1.0, -float(sy) * float(dx), -float(sy) * float(dy)])
        rhs.append(float(sy))
    A = np.asarray(rows, dtype=np.float64)
    b = np.asarray(rhs, dtype=np.float64)
    c = np.linalg.solve(A, b)
    return (
        float(c[0]), float(c[1]), float(c[2]), float(c[3]),
        float(c[4]), float(c[5]), float(c[6]), float(c[7]),
    )


def _resize_array_linear(arr: np.ndarray, W: int, H: int) -> np.ndarray:
    """Fast bilinear resize for 2D or 3D float32/uint8 NumPy arrays."""
    if _HAS_CV2:
        return cv2.resize(arr, (W, H), interpolation=cv2.INTER_LINEAR)
    if arr.ndim == 2:
        im = Image.fromarray(arr).resize((W, H), _RESAMPLE_BILINEAR)
        return np.array(im, dtype=arr.dtype, copy=True)
    if arr.dtype == np.uint8:
        im = Image.fromarray(arr).resize((W, H), _RESAMPLE_BILINEAR)
        return np.array(im, dtype=np.uint8, copy=True)
    chs = []
    for c in range(arr.shape[2]):
        ch_im = Image.fromarray(arr[..., c].astype(np.float32)).resize((W, H), _RESAMPLE_BILINEAR)
        chs.append(np.asarray(ch_im, dtype=np.float32))
    return np.stack(chs, axis=-1)


# ====================================================================== 1. 3D Perspective Card
def perspective_card_3d(
    rgba_im: Image.Image,
    yaw_deg: float = -12.0,
    pitch_deg: float = 2.0,
    sheen_t: Optional[float] = None,
    reflection: float = 0.0,
    rim_glow: Optional[Tuple[int, int, int]] = None,
    S: float = 1.0,
) -> Image.Image:
    """Project an RGBA card sprite into true 3D pinhole perspective space with optional:
      * pre-warp diagonal glass specular sheen (`sheen_t` in 0..1)
      * delicate 1.5px luminous rim edge highlight along top & leading edges (`rim_glow` RGB)
      * soft exponentially-fading mirror floor reflection below baseline (`reflection` in 0..0.38)

    Uses generous canvas padding so zero edges ever clip. Fast cv2 path + PIL fallback.
    """
    im = rgba_im.convert("RGBA")
    w, h = im.size
    if w < 2 or h < 2:
        return im.copy()

    S_f = max(0.25, float(S))
    yaw_c = _clamp(float(yaw_deg), -60.0, 60.0)
    pitch_c = _clamp(float(pitch_deg), -45.0, 45.0)
    refl_k = _clamp(float(reflection), 0.0, 0.45)

    arr = np.asarray(im, dtype=np.float32)
    needs_edit = (sheen_t is not None) or (rim_glow is not None)
    if needs_edit:
        arr = arr.copy()
        alpha_n = arr[..., 3] * (1.0 / 255.0)

        # (A) Pre-warp glass specular sheen so reflection aligns natively with 3D plane
        if sheen_t is not None:
            st = float(sheen_t)
            if -0.35 <= st <= 1.35:
                ang = math.radians(28.0)
                ca, sa = math.cos(ang), math.sin(ang)
                inv_span = 1.0 / max(1e-5, ca + sa)
                xs = np.linspace(0.0, 1.0, w, dtype=np.float32)[None, :] * (ca * inv_span)
                ys = np.linspace(0.0, 1.0, h, dtype=np.float32)[:, None] * (sa * inv_span)
                proj = xs + ys
                center = -0.22 + st * 1.44
                # Primary soft Gaussian sheen (~18% width) + crisp twin glass reflection hairline
                band1 = np.exp(-0.5 * ((proj - center) * (1.0 / 0.082)) ** 2)
                band2 = np.exp(-0.5 * ((proj - (center + 0.095)) * (1.0 / 0.020)) ** 2) * 0.40
                band = np.clip(band1 + band2, 0.0, 1.15)
                a_s = (0.16 * band * alpha_n)[..., None]
                sheen_col = np.array((255.0, 250.0, 234.0), dtype=np.float32)
                scr = 255.0 - (255.0 - arr[..., :3]) * (1.0 - np.clip(a_s * 1.18, 0.0, 0.48))
                lin = arr[..., :3] * (1.0 - a_s) + sheen_col * a_s
                arr[..., :3] = np.clip(lin * 0.52 + scr * 0.48, 0.0, 255.0)

        # (B) Delicate 1.5px luminous rim highlight along top & leading 3D edges
        if rim_glow is not None:
            rim_rgb = np.array(
                (float(rim_glow[0]), float(rim_glow[1]), float(rim_glow[2])),
                dtype=np.float32,
            )
            core_rgb = np.clip(rim_rgb * 0.62 + 255.0 * 0.38, 0.0, 255.0)
            t_px = max(1, int(round(1.5 * S_f)))
            g_px = max(2, int(round(3.5 * S_f)))

            top_e = np.zeros((h, w), dtype=np.float32)
            top_g = np.zeros((h, w), dtype=np.float32)
            top_e[:t_px, :] = alpha_n[:t_px, :]
            top_g[:g_px, :] = alpha_n[:g_px, :]
            if h > t_px:
                top_e[t_px:, :] = np.clip(alpha_n[t_px:, :] - alpha_n[:-t_px, :], 0.0, 1.0)
            if h > g_px:
                top_g[g_px:, :] = np.clip(alpha_n[g_px:, :] - alpha_n[:-g_px, :], 0.0, 1.0)
            top_e *= alpha_n
            top_g *= alpha_n

            side_e = np.zeros((h, w), dtype=np.float32)
            side_g = np.zeros((h, w), dtype=np.float32)
            if yaw_c <= 0.0:
                # Left edge tilts closer to camera -> leading edge is left
                side_e[:, :t_px] = alpha_n[:, :t_px]
                side_g[:, :g_px] = alpha_n[:, :g_px]
                if w > t_px:
                    side_e[:, t_px:] = np.clip(alpha_n[:, t_px:] - alpha_n[:, :-t_px], 0.0, 1.0)
                if w > g_px:
                    side_g[:, g_px:] = np.clip(alpha_n[:, g_px:] - alpha_n[:, :-g_px], 0.0, 1.0)
                x_fall = np.linspace(1.0, 0.24, w, dtype=np.float32)[None, :]
            else:
                # Right edge tilts closer to camera -> leading edge is right
                side_e[:, -t_px:] = alpha_n[:, -t_px:]
                side_g[:, -g_px:] = alpha_n[:, -g_px:]
                if w > t_px:
                    side_e[:, :-t_px] = np.clip(alpha_n[:, :-t_px] - alpha_n[:, t_px:], 0.0, 1.0)
                if w > g_px:
                    side_g[:, :-g_px] = np.clip(alpha_n[:, :-g_px] - alpha_n[:, g_px:], 0.0, 1.0)
                x_fall = np.linspace(0.24, 1.0, w, dtype=np.float32)[None, :]
            side_e *= alpha_n
            side_g *= alpha_n
            y_fall = np.linspace(1.0, 0.20, h, dtype=np.float32)[:, None]

            glow_w = np.clip(top_g * (0.35 + 0.65 * x_fall) + side_g * (0.25 + 0.75 * y_fall), 0.0, 1.0)
            edge_w = np.clip(top_e * (0.45 + 0.55 * x_fall) + side_e * (0.35 + 0.65 * y_fall), 0.0, 1.0)

            ga = (glow_w * 0.22)[..., None]
            ea = (edge_w * 0.76)[..., None]
            arr[..., :3] = arr[..., :3] * (1.0 - ga) + rim_rgb * ga
            arr[..., :3] = np.clip(arr[..., :3] * (1.0 - ea) + core_rgb * ea, 0.0, 255.0)

    # (C) True 3x3 pinhole 3D perspective projection
    f = 2.4 * float(max(w, h))
    cx, cy = w * 0.5, h * 0.5
    yaw = math.radians(yaw_c)
    pitch = math.radians(pitch_c)
    cyaw, syaw = math.cos(yaw), math.sin(yaw)
    cpit, spit = math.cos(pitch), math.sin(pitch)

    dst_raw: List[Tuple[float, float]] = []
    for sx, sy in ((0.0, 0.0), (float(w), 0.0), (float(w), float(h)), (0.0, float(h))):
        dx = sx - cx
        dy = sy - cy
        x1 = dx * cyaw
        y1 = dy
        z1 = -dx * syaw
        x2 = x1
        y2 = y1 * cpit - z1 * spit
        z2 = y1 * spit + z1 * cpit
        denom = max(f * 0.25, f + z2)
        sc = f / denom
        dst_raw.append((cx + x2 * sc, cy + y2 * sc))

    min_x = min(p[0] for p in dst_raw)
    max_x = max(p[0] for p in dst_raw)
    min_y = min(p[1] for p in dst_raw)
    max_y = max(p[1] for p in dst_raw)

    pad = max(6, int(math.ceil(5.0 * S_f)))
    out_w = max(2, int(math.ceil(max_x - min_x)) + 2 * pad)
    out_h = max(2, int(math.ceil(max_y - min_y)) + 2 * pad)

    src_pts = np.array(((0.0, 0.0), (float(w), 0.0), (float(w), float(h)), (0.0, float(h))), dtype=np.float32)
    dst_pts = np.array([(p[0] - min_x + pad, p[1] - min_y + pad) for p in dst_raw], dtype=np.float32)

    if abs(yaw_c) < 1e-3 and abs(pitch_c) < 1e-3:
        warped = np.zeros((out_h, out_w, 4), dtype=np.uint8)
        warped[pad:pad + h, pad:pad + w] = np.clip(arr, 0.0, 255.0).astype(np.uint8)
    else:
        # Premultiply alpha before perspective resampling to guarantee zero dark border fringe
        a_f = arr[..., 3:4] * (1.0 / 255.0)
        pm = np.empty_like(arr, dtype=np.float32)
        pm[..., :3] = arr[..., :3] * a_f
        pm[..., 3] = arr[..., 3]

        if _HAS_CV2:
            H_mat = cv2.getPerspectiveTransform(src_pts, dst_pts)
            w_pm = cv2.warpPerspective(
                pm,
                H_mat,
                (out_w, out_h),
                flags=cv2.INTER_LINEAR,
                borderMode=cv2.BORDER_CONSTANT,
                borderValue=(0.0, 0.0, 0.0, 0.0),
            )
        else:
            coeffs = _solve_pil_perspective_coeffs(src_pts, dst_pts)
            pm_u8 = np.clip(pm, 0.0, 255.0).astype(np.uint8)
            pil_w = Image.fromarray(pm_u8).transform(
                (out_w, out_h),
                _TRANSFORM_PERSPECTIVE,
                coeffs,
                resample=_RESAMPLE_BICUBIC,
            )
            w_pm = np.asarray(pil_w, dtype=np.float32)

        wa = w_pm[..., 3:4]
        nz = wa > 0.5
        w_rgb = np.where(nz, w_pm[..., :3] * (255.0 / np.maximum(wa, 1e-4)), 0.0)
        warped = np.empty((out_h, out_w, 4), dtype=np.uint8)
        warped[..., :3] = np.clip(w_rgb, 0.0, 255.0).astype(np.uint8)
        warped[..., 3] = np.clip(wa[..., 0], 0.0, 255.0).astype(np.uint8)

    if refl_k <= 0.001:
        return Image.fromarray(warped)

    # (D) Mirror floor reflection directly below the card's bottom baseline
    row_has = (warped[..., 3] > 12).any(axis=1)
    if row_has.any():
        nz_rows = np.where(row_has)[0]
        y_top = int(nz_rows[0])
        y_base = int(nz_rows[-1]) + 1
        vis_h = max(1, y_base - y_top)
    else:
        y_base = max(1, out_h - pad)
        vis_h = max(1, out_h - 2 * pad)

    refl_h = max(8, int(round(vis_h * 0.28)))
    src_y0 = max(0, y_base - refl_h)
    strip = warped[src_y0:y_base][::-1].copy()
    rh = strip.shape[0]
    if rh < 2:
        return Image.fromarray(warped)

    sigma = max(0.6, 2.5 * S_f)
    # Blur premultiplied RGBA so darkened/transparent edges never bleed black halos
    s_f = strip.astype(np.float32)
    sa_f = s_f[..., 3:4] * (1.0 / 255.0)
    s_pm = np.empty_like(s_f)
    s_pm[..., :3] = s_f[..., :3] * sa_f
    s_pm[..., 3] = s_f[..., 3]

    if _HAS_CV2:
        b_pm = cv2.GaussianBlur(s_pm, (0, 0), sigmaX=sigma, sigmaY=sigma, borderType=cv2.BORDER_CONSTANT)
    else:
        b_im = Image.fromarray(np.clip(s_pm, 0.0, 255.0).astype(np.uint8)).filter(
            ImageFilter.GaussianBlur(radius=sigma)
        )
        b_pm = np.asarray(b_im, dtype=np.float32)

    ba = b_pm[..., 3:4]
    bnz = ba > 0.5
    b_rgb = np.where(bnz, b_pm[..., :3] * (255.0 / np.maximum(ba, 1e-4)), 0.0)

    # Exponential alpha fade from `refl_k` right below baseline down to exact 0 at bottom
    u = np.linspace(0.0, 1.0, rh, dtype=np.float32)[:, None]
    k_exp = 3.25
    exp_end = math.exp(-k_exp)
    decay = (np.exp(-k_exp * u) - exp_end) / (1.0 - exp_end)
    b_alpha = np.clip(ba[..., 0] * (refl_k * decay), 0.0, 255.0)

    refl_u8 = np.empty((rh, out_w, 4), dtype=np.uint8)
    refl_u8[..., :3] = np.clip(b_rgb, 0.0, 255.0).astype(np.uint8)
    refl_u8[..., 3] = b_alpha.astype(np.uint8)

    gap = max(1, int(round(2.0 * S_f)))
    final_h = max(out_h, y_base + gap + rh + pad)
    out = Image.new("RGBA", (out_w, final_h), (0, 0, 0, 0))
    out.alpha_composite(Image.fromarray(refl_u8), (0, y_base + gap))
    out.alpha_composite(Image.fromarray(warped), (0, 0))
    return out


# ====================================================================== 2. 3D Floor Grid Stage
def _build_floor_stage_base(
    W: int,
    H: int,
    mode_l: str,
    acc: Tuple[int, int, int],
    gld: Tuple[int, int, int],
    hy: float,
) -> Tuple[np.ndarray, int, np.ndarray, np.ndarray]:
    """Compute and cache static studio sky + nebula haze + basalt/cream floor + horizon fog."""
    key = (W, H, mode_l, acc, gld, round(hy, 4))
    cached = _FLOOR_BASE_CACHE.get(key)
    if cached is not None:
        return cached

    # Render smooth atmospheric gradients at 1/2 resolution then bilinearly upscale (4x faster, silky smooth)
    W2 = max(64, (W + 1) // 2)
    H2 = max(36, (H + 1) // 2)
    yn = np.linspace(0.0, 1.0, H2, dtype=np.float32)[:, None]
    xn = np.linspace(0.0, 1.0, W2, dtype=np.float32)[None, :]

    acc_f = np.array(acc, dtype=np.float32)
    gld_f = np.array(gld, dtype=np.float32)

    if mode_l == "light":
        # Luminous alabaster-ivory studio sky (#F7F3EA -> #EDE5D5) + matte-cream architectural floor
        sky_top = np.array((247.0, 243.0, 234.0), dtype=np.float32)   # #F7F3EA
        sky_hor = np.array((237.0, 229.0, 213.0), dtype=np.float32)   # #EDE5D5
        fl_hor = np.array((234.0, 226.0, 210.0), dtype=np.float32)
        fl_bot = np.array((224.0, 215.0, 196.0), dtype=np.float32)

        t_sky = np.clip(yn / max(1e-4, hy), 0.0, 1.0)
        t_sky = (t_sky * t_sky * (3.0 - 2.0 * t_sky))[..., None]
        sky = sky_top * (1.0 - t_sky) + sky_hor * t_sky

        t_fl = np.clip((yn - hy) / max(1e-4, 1.0 - hy), 0.0, 1.0)
        t_fl = (t_fl * t_fl * (3.0 - 2.0 * t_fl))[..., None]
        fl = fl_hor * (1.0 - t_fl) + fl_bot * t_fl

        s_mix = np.clip((yn - (hy - 0.03)) / 0.06, 0.0, 1.0)
        s_mix = (s_mix * s_mix * (3.0 - 2.0 * s_mix))[..., None]
        img2 = sky * (1.0 - s_mix) + fl * s_mix

        # Subtle sunlit champagne horizon glow
        r_sun = np.hypot((xn - 0.50) * (1.0 / 0.52), (yn - (hy - 0.03)) * (1.0 / 0.22))
        sun_w = np.exp(-r_sun * r_sun * 1.45)[..., None]
        champagne = np.array((255.0, 249.0, 234.0), dtype=np.float32)
        img2 = img2 * (1.0 - 0.36 * sun_w) + champagne * (0.36 * sun_w)

        # Gentle gold warmth off-center & subtle floor specular sheen below horizon center
        r_gld = np.hypot((xn - 0.34) * (1.0 / 0.55), (yn - (hy - 0.14)) * (1.0 / 0.36))
        gw = (np.exp(-r_gld * r_gld * 1.6) * 0.055)[..., None]
        img2 = img2 * (1.0 - gw) + gld_f * gw

        r_fref = np.hypot((xn - 0.50) * (1.0 / 0.44), (yn - (hy + 0.16)) * (1.0 / 0.24))
        img2 += (np.exp(-r_fref * r_fref * 1.8) * 5.0 * (yn >= hy - 0.02))[..., None]

        # Delicate editorial vignette
        rv = np.hypot((xn - 0.50) * 2.0, (yn - 0.48) * 2.0)
        vig = (np.clip((rv - 0.38) / 0.96, 0.0, 1.0) ** 1.8) * 0.068
        img2 *= (1.0 - vig)[..., None]
    else:
        # Deep rich obsidian-navy sky (#070B12 -> #101A28) + glossy dark basalt floor (#0D1522 -> #080C14)
        sky_top = np.array((7.0, 11.0, 18.0), dtype=np.float32)       # #070B12
        sky_hor = np.array((16.0, 26.0, 40.0), dtype=np.float32)      # #101A28
        fl_hor = np.array((13.0, 21.0, 34.0), dtype=np.float32)       # #0D1522
        fl_bot = np.array((8.0, 12.0, 20.0), dtype=np.float32)        # #080C14

        t_sky = np.clip(yn / max(1e-4, hy), 0.0, 1.0)
        t_sky = (t_sky * t_sky * (3.0 - 2.0 * t_sky))[..., None]
        sky = sky_top * (1.0 - t_sky) + sky_hor * t_sky

        t_fl = np.clip((yn - hy) / max(1e-4, 1.0 - hy), 0.0, 1.0)
        t_fl = (t_fl * t_fl * (3.0 - 2.0 * t_fl))[..., None]
        fl = fl_hor * (1.0 - t_fl) + fl_bot * t_fl

        s_mix = np.clip((yn - (hy - 0.025)) / 0.05, 0.0, 1.0)
        s_mix = (s_mix * s_mix * (3.0 - 2.0 * s_mix))[..., None]
        img2 = np.broadcast_to(sky * (1.0 - s_mix) + fl * s_mix, (H2, W2, 3)).copy()

        # Soft atmospheric horizon dome glow
        r_hor = np.hypot((xn - 0.50) * (1.0 / 0.56), (yn - (hy - 0.02)) * (1.0 / 0.22))
        img2 += (np.exp(-r_hor * r_hor * 1.45) * 16.0)[..., None] * np.array((0.78, 0.94, 1.18), dtype=np.float32)

        # Subtle institutional emerald/accent + brushed gold nebula haze pools
        r_acc = np.hypot((xn - 0.72) * (1.0 / 0.44), (yn - (hy - 0.09)) * (1.0 / 0.30))
        img2 += (np.exp(-r_acc * r_acc * 1.65) * 0.115)[..., None] * acc_f

        r_gld = np.hypot((xn - 0.28) * (1.0 / 0.46), (yn - (hy - 0.11)) * (1.0 / 0.30))
        img2 += (np.exp(-r_gld * r_gld * 1.75) * 0.075)[..., None] * gld_f

        # Glossy central specular reflection pool on dark basalt studio floor
        r_flr = np.hypot((xn - 0.50) * (1.0 / 0.38), (yn - (hy + 0.16)) * (1.0 / 0.28))
        fl_mask = np.clip((yn - (hy - 0.01)) / 0.05, 0.0, 1.0)
        fl_pool = np.exp(-r_flr * r_flr * 1.65) * fl_mask
        img2 += (fl_pool * 10.5)[..., None] * np.array((0.82, 0.96, 1.14), dtype=np.float32)
        img2 += (fl_pool * 0.038)[..., None] * (acc_f * 0.55 + gld_f * 0.45)

        # Studio vignette framing the stage
        rv = np.hypot((xn - 0.50) * 2.0, (yn - 0.48) * 2.0)
        vig = (np.clip((rv - 0.34) / 0.95, 0.0, 1.0) ** 1.75) * 0.26
        img2 *= (1.0 - vig)[..., None]

    base_f = _resize_array_linear(img2, W, H)

    # Whisper-fine deterministic dither to prevent 8-bit gradient banding on dark obsidian skies
    rng = np.random.default_rng(104729 if mode_l != "light" else 104743)
    dith = rng.uniform(-0.65, 0.65, (H, W, 1)).astype(np.float32)
    base_u8 = np.clip(base_f + dith, 0.0, 255.0).astype(np.uint8)

    # Precompute floor fog mask & luminous horizon sheen band
    y_hor = max(1, min(H - 2, int(round(hy * H))))
    floor_h = H - y_hor
    fy = np.linspace(0.0, 1.0, floor_h, dtype=np.float32)[:, None]
    # Smooth fog fade starting at 0 right at the horizon so rays never pinch brightly
    fog_y = np.clip(fy / 0.36, 0.0, 1.0)
    fog_y = (fog_y * fog_y * (3.0 - 2.0 * fog_y)) * (0.42 + 0.58 * (fy ** 0.55))
    fx = np.linspace(0.0, 1.0, W, dtype=np.float32)[None, :]
    sin_fx = np.maximum(0.0, np.sin(math.pi * fx))
    fog_x = 0.52 + 0.48 * (sin_fx ** 0.85)
    fog_2d = (fog_y * fog_x).astype(np.float32)

    # Subtle horizon hairline glow strip baked directly into base_u8
    S_f = min(W, H) / 1080.0
    band_r = max(4, int(round(9.0 * S_f)))
    yb0 = max(0, y_hor - band_r)
    yb1 = min(H, y_hor + band_r + 1)
    dy_h = (np.arange(yb0, yb1, dtype=np.float32) - float(y_hor))[:, None]
    hx_env = sin_fx ** 1.6
    h_core = np.exp(-0.5 * (dy_h / max(0.8, 1.1 * S_f)) ** 2) * hx_env
    h_halo = np.exp(-0.5 * (dy_h / max(2.2, 4.2 * S_f)) ** 2) * hx_env
    strip_f = base_u8[yb0:yb1].astype(np.float32)
    if mode_l == "light":
        line_c = np.array((156.0, 132.0, 98.0), dtype=np.float32)
        ha = (0.14 * h_core + 0.05 * h_halo)[..., None]
        strip_f = strip_f * (1.0 - ha) + line_c * ha
    else:
        line_c = gld_f * 0.48 + acc_f * 0.52
        core_c = np.clip(line_c * 0.65 + 255.0 * 0.35, 0.0, 255.0)
        strip_f = strip_f + core_c * (0.28 * h_core)[..., None] + line_c * (0.14 * h_halo)[..., None]
    base_u8[yb0:yb1] = np.clip(strip_f, 0.0, 255.0).astype(np.uint8)

    if len(_FLOOR_BASE_CACHE) >= _FLOOR_BASE_MAX:
        _FLOOR_BASE_CACHE.pop(next(iter(_FLOOR_BASE_CACHE)))
    val = (base_u8, y_hor, fog_2d, fx)
    _FLOOR_BASE_CACHE[key] = val
    return val


def render_3d_floor_grid(
    W: int,
    H: int,
    t: float = 0.0,
    mode: str = "dark",
    accent: Tuple[int, int, int] = (16, 185, 129),
    gold: Tuple[int, int, int] = (212, 175, 55),
    horizon_y: float = 0.58,
    speed: float = 0.45,
) -> Image.Image:
    """Render a living, continuously gliding 3D perspective vanishing-point studio floor (RGB).

    Modes:
      * ``"dark"``  (`cinema_3d_dark`): deep obsidian-navy sky + accent/gold nebula haze +
        glossy dark basalt floor with receding 3D perspective grid gliding smoothly in `t`.
      * ``"light"`` (`cinema_3d_light`): warm alabaster-ivory studio + sunlit champagne horizon
        + matte-cream floor with ultra-fine subtle warm-bronze perspective grid (~10% alpha).

    100% seek-safe pure function of `t`. Fast (< 4ms warm @ 720p).
    """
    W_i, H_i = max(2, int(W)), max(2, int(H))
    mode_l = "light" if str(mode or "dark").lower() == "light" else "dark"
    acc = (int(accent[0]), int(accent[1]), int(accent[2]))
    gld = (int(gold[0]), int(gold[1]), int(gold[2]))
    hy = _clamp(float(horizon_y), 0.15, 0.88)

    base_u8, y_hor, fog_2d, _ = _build_floor_stage_base(W_i, H_i, mode_l, acc, gld, hy)
    out = base_u8.copy()
    floor_h = H_i - y_hor
    if floor_h < 4:
        return Image.fromarray(out)

    S_f = min(W_i, H_i) / 1080.0
    lw_minor = max(1, int(round(1.0 * S_f)))
    lw_major = max(1, int(round(1.5 * S_f)))

    grid_minor = np.zeros((floor_h, W_i), dtype=np.uint8)
    grid_major = np.zeros((floor_h, W_i), dtype=np.uint8)

    vx = W_i * 0.5
    vx_i = int(round(vx))
    ray_step = W_i * 0.115

    # World-space continuous scrolling phase (seek-safe, major lines glide without popping)
    u_scroll = float(t) * float(speed)
    n_shift = int(math.floor(u_scroll))
    phase = u_scroll - float(n_shift)
    z_near = 1.15
    n_rows = 28

    if _HAS_CV2:
        # Radial vanishing rays from (vx, 0) to bottom/sides of floor
        for m in range(-16, 17):
            x_bot = int(round(vx + m * ray_step))
            if m % 4 == 0:
                val = 235 if m == 0 else 195
                cv2.line(grid_major, (vx_i, 0), (x_bot, floor_h - 1), val, lw_major, cv2.LINE_AA)
            else:
                cv2.line(grid_minor, (vx_i, 0), (x_bot, floor_h - 1), 165, lw_minor, cv2.LINE_AA)

        # Horizontal perspective depth lines receding with true 1/Z pinhole foreshortening
        for k in range(0, n_rows + 1):
            z = z_near + float(k) - phase
            if z < z_near * 0.999:
                continue
            frac_y = z_near / z
            yl = int(round(frac_y * (floor_h - 1)))
            if yl < 1 or yl >= floor_h:
                continue
            world_idx = n_shift + k
            depth_val = int(round(235.0 * (0.35 + 0.65 * (frac_y ** 0.45))))
            if world_idx % 4 == 0:
                cv2.line(grid_major, (0, yl), (W_i - 1, yl), depth_val, lw_major, cv2.LINE_AA)
            else:
                cv2.line(grid_minor, (0, yl), (W_i - 1, yl), int(depth_val * 0.72), lw_minor, cv2.LINE_AA)
    else:
        im_min = Image.fromarray(grid_minor)
        im_maj = Image.fromarray(grid_major)
        d_min = ImageDraw.Draw(im_min)
        d_maj = ImageDraw.Draw(im_maj)
        for m in range(-16, 17):
            x_bot = int(round(vx + m * ray_step))
            if m % 4 == 0:
                val = 235 if m == 0 else 195
                d_maj.line([(vx_i, 0), (x_bot, floor_h - 1)], fill=val, width=lw_major)
            else:
                d_min.line([(vx_i, 0), (x_bot, floor_h - 1)], fill=165, width=lw_minor)
        for k in range(0, n_rows + 1):
            z = z_near + float(k) - phase
            if z < z_near * 0.999:
                continue
            frac_y = z_near / z
            yl = int(round(frac_y * (floor_h - 1)))
            if yl < 1 or yl >= floor_h:
                continue
            world_idx = n_shift + k
            depth_val = int(round(235.0 * (0.35 + 0.65 * (frac_y ** 0.45))))
            if world_idx % 4 == 0:
                d_maj.line([(0, yl), (W_i - 1, yl)], fill=depth_val, width=lw_major)
            else:
                d_min.line([(0, yl), (W_i - 1, yl)], fill=int(depth_val * 0.72), width=lw_minor)
        grid_minor = np.asarray(im_min, dtype=np.uint8)
        grid_major = np.asarray(im_maj, dtype=np.uint8)

    # Composite perspective grid onto floor slice with smooth horizon fog
    floor_f = out[y_hor:].astype(np.float32)
    a_min = (grid_minor.astype(np.float32) * (1.0 / 255.0)) * fog_2d
    a_maj = (grid_major.astype(np.float32) * (1.0 / 255.0)) * fog_2d

    if mode_l == "light":
        # Ultra-fine subtle warm-bronze perspective grid (~10% alpha)
        col_min = np.array((148.0, 124.0, 92.0), dtype=np.float32)
        col_maj = np.array((126.0, 100.0, 68.0), dtype=np.float32)
        wm = (a_min * 0.095)[..., None]
        wM = (a_maj * 0.140)[..., None]
    else:
        # Institutional dark basalt luminous grid (cool slate-accent minor + brushed gold/accent major)
        acc_f = np.array(acc, dtype=np.float32)
        gld_f = np.array(gld, dtype=np.float32)
        col_min = np.array((124.0, 168.0, 208.0), dtype=np.float32) * 0.58 + acc_f * 0.42
        col_maj = gld_f * 0.52 + acc_f * 0.48
        wm = (a_min * 0.24)[..., None]
        wM = (a_maj * 0.36)[..., None]

    floor_f *= (1.0 - wm)
    floor_f += col_min * wm
    floor_f *= (1.0 - wM)
    floor_f += col_maj * wM

    np.clip(floor_f, 0.0, 255.0, out=floor_f)
    out[y_hor:] = floor_f.astype(np.uint8)
    return Image.fromarray(out)


# ====================================================================== 3. Volumetric Atmosphere
def _get_bokeh_kernel(tier: int, rad: int) -> np.ndarray:
    """Cached soft radial optical bokeh kernel (values in 0..1) of shape (2*rad+1, 2*rad+1)."""
    key = (tier, rad)
    k = _BOKEH_KERNEL_CACHE.get(key)
    if k is not None:
        return k

    sz = rad * 2 + 1
    ax = np.linspace(-1.0, 1.0, sz, dtype=np.float32)
    r = np.hypot(ax[None, :], ax[:, None])
    if tier == 0:
        # Far tier: crisp glowing dust pinpoint
        kern = np.exp(-((r / 0.56) ** 2)) * (r <= 1.0)
    elif tier == 1:
        # Mid tier: bright soft glowing mote with delicate halo
        kern = (0.58 * np.exp(-((r / 0.40) ** 2)) + 0.42 * np.exp(-((r / 0.78) ** 2))) * np.clip(1.0 - r, 0.0, 1.0) ** 0.35
    else:
        # Near tier: true cinema f/1.4 optical out-of-focus bokeh orb with gentle lens rim highlight
        disc = np.clip((1.0 - r) / 0.24, 0.0, 1.0)
        disc = disc * disc * (3.0 - 2.0 * disc)
        ring = 0.78 + 0.22 * np.exp(-(((r - 0.74) / 0.12) ** 2))
        soft_core = 0.85 + 0.15 * np.exp(-((r / 0.55) ** 2))
        kern = disc * ring * soft_core

    kern = np.clip(kern, 0.0, 1.0).astype(np.float32)
    if len(_BOKEH_KERNEL_CACHE) >= _BOKEH_KERNEL_MAX:
        _BOKEH_KERNEL_CACHE.pop(next(iter(_BOKEH_KERNEL_CACHE)))
    _BOKEH_KERNEL_CACHE[key] = kern
    return kern


def _get_particle_table(preset_key: str) -> Tuple[np.ndarray, ...]:
    """Deterministic seeded 42-particle 3-depth table (18 far, 16 mid, 8 near)."""
    tbl = _PARTICLE_TABLE_CACHE.get(preset_key)
    if tbl is not None:
        return tbl

    cfg = _ATMO_PRESETS[preset_key]
    rng = np.random.default_rng(int(cfg["seed"]))  # type: ignore[arg-type]
    near_a = float(cfg["near_alpha"])  # type: ignore[arg-type]

    # Tiers: 0=far (18), 1=mid (16), 2=near (8) -> 42 total motes
    tiers = np.array([0] * 18 + [1] * 16 + [2] * 8, dtype=np.int32)
    n = len(tiers)

    x0 = rng.uniform(0.0, 1.08, n).astype(np.float32)
    y0 = rng.uniform(0.0, 1.10, n).astype(np.float32)
    phase = rng.uniform(0.0, 2.0 * math.pi, n).astype(np.float32)
    col_idx = rng.integers(0, 3, n).astype(np.int32)

    rad_base = np.empty(n, dtype=np.float32)
    vx = np.empty(n, dtype=np.float32)
    vy = np.empty(n, dtype=np.float32)
    sway = np.empty(n, dtype=np.float32)
    freq = np.empty(n, dtype=np.float32)
    alpha_base = np.empty(n, dtype=np.float32)

    m0 = tiers == 0
    m1 = tiers == 1
    m2 = tiers == 2

    # Far tier: 2-3px crisp motes, slow drift
    rad_base[m0] = rng.uniform(2.0, 3.2, int(m0.sum()))
    vx[m0] = rng.uniform(0.005, 0.011, int(m0.sum()))
    vy[m0] = -rng.uniform(0.010, 0.018, int(m0.sum()))
    sway[m0] = rng.uniform(0.003, 0.008, int(m0.sum()))
    freq[m0] = rng.uniform(0.35, 0.70, int(m0.sum()))
    alpha_base[m0] = rng.uniform(0.30, 0.54, int(m0.sum()))

    # Mid tier: 4-7px soft glowing motes, medium drift + gentle twinkle
    rad_base[m1] = rng.uniform(4.2, 7.2, int(m1.sum()))
    vx[m1] = rng.uniform(0.012, 0.022, int(m1.sum()))
    vy[m1] = -rng.uniform(0.024, 0.040, int(m1.sum()))
    sway[m1] = rng.uniform(0.008, 0.018, int(m1.sum()))
    freq[m1] = rng.uniform(0.45, 0.90, int(m1.sum()))
    alpha_base[m1] = rng.uniform(0.34, 0.58, int(m1.sum()))

    # Near tier: 12-22px soft out-of-focus bokeh orbs, faster parallax drift, subtle ~18% alpha
    rad_base[m2] = rng.uniform(12.5, 22.0, int(m2.sum()))
    vx[m2] = rng.uniform(0.024, 0.042, int(m2.sum()))
    vy[m2] = -rng.uniform(0.044, 0.068, int(m2.sum()))
    sway[m2] = rng.uniform(0.014, 0.028, int(m2.sum()))
    freq[m2] = rng.uniform(0.30, 0.65, int(m2.sum()))
    alpha_base[m2] = rng.uniform(near_a * 0.78, near_a * 1.08, int(m2.sum()))

    tbl = (tiers, x0, y0, phase, col_idx, rad_base, vx, vy, sway, freq, alpha_base)
    _PARTICLE_TABLE_CACHE[preset_key] = tbl
    return tbl


def render_volumetric_atmosphere(
    W: int,
    H: int,
    t: float = 0.0,
    preset: str = "gold_dust",
    S: float = 1.0,
) -> Image.Image:
    """Render an RGBA cinema atmosphere overlay with sweeping volumetric diagonal god-rays
    (whisper-subtle 6-11% alpha) and 42 deterministic 3-depth parallax bokeh motes.

    Presets: ``"gold_dust"``, ``"emerald_rays"``, ``"cinema_bokeh"``, ``"light_mist"``.
    100% seek-safe pure function of `t`. Fast (< 4ms @ 720p).
    """
    W_i, H_i = max(2, int(W)), max(2, int(H))
    S_f = max(0.25, float(S))
    tf = float(t)
    pk = str(preset or "gold_dust").lower()
    if pk not in _ATMO_PRESETS:
        pk = "gold_dust"
    cfg = _ATMO_PRESETS[pk]
    ray_colors = cfg["ray_colors"]  # type: ignore[index]
    ray_alpha_max = float(cfg["ray_alpha"])  # type: ignore[arg-type]
    mote_colors = cfg["mote_colors"]  # type: ignore[index]

    # (A) Volumetric diagonal god-rays computed cleanly on a 1/6-res grid, upscaled bilinearly
    rw = max(48, W_i // 6)
    rh = max(28, H_i // 6)
    xn = np.linspace(0.0, 1.0, rw, dtype=np.float32)[None, :]
    yn = np.linspace(0.0, 1.0, rh, dtype=np.float32)[:, None]

    # 4 sweeping overhead studio light shafts from upper-left & upper-right corners
    # Tuple: (src_x, src_y, base_angle_rad, sweep_amp_rad, ang_sigma, phase, weight)
    shafts = (
        (-0.08, -0.26, 0.94, 0.085, 0.145, 0.00, 1.00),
        (0.20, -0.32, 1.18, 0.075, 0.130, 1.45, 0.85),
        (0.82, -0.30, 1.98, 0.080, 0.135, 2.80, 0.82),
        (1.08, -0.24, 2.22, 0.070, 0.140, 4.15, 0.74),
    )

    pm_rgb = np.zeros((rh, rw, 3), dtype=np.float32)
    a_sum = np.zeros((rh, rw), dtype=np.float32)
    v_fade = np.clip(1.0 - 0.68 * yn, 0.18, 1.0)

    for idx, (sx, sy, ang0, amp, sig, ph, w_i) in enumerate(shafts):
        ang = ang0 + amp * math.sin(tf * 0.35 + ph)
        dx = xn - sx
        dy = yn - sy
        # Distance along shaft axis & perpendicular angular deviation
        ca, sa = math.cos(ang), math.sin(ang)
        along = np.maximum(0.05, dx * ca + dy * sa)
        perp = dx * (-sa) + dy * ca
        ang_dev = perp / along
        breath = 0.84 + 0.16 * math.sin(tf * 0.42 + ph * 1.7)
        beam = (
            np.exp(-0.5 * (ang_dev * (1.0 / sig)) ** 2)
            * np.exp(-along * 0.62)
            * v_fade
            * (w_i * breath)
        )
        col = np.array(ray_colors[idx % len(ray_colors)], dtype=np.float32)
        pm_rgb += beam[..., None] * col
        a_sum += beam

    a_rays = np.clip(a_sum * ray_alpha_max, 0.0, 0.11)
    nz_r = a_sum > 1e-5
    rgb_rays = np.where(nz_r[..., None], pm_rgb / np.maximum(a_sum[..., None], 1e-5), np.array(ray_colors[0], dtype=np.float32))

    small_rgba = np.empty((rh, rw, 4), dtype=np.uint8)
    small_rgba[..., :3] = np.clip(rgb_rays, 0.0, 255.0).astype(np.uint8)
    small_rgba[..., 3] = np.clip(a_rays * 255.0, 0.0, 255.0).astype(np.uint8)

    rgba_u8 = _resize_array_linear(small_rgba, W_i, H_i)

    # (B) Stamp 42 deterministic 3-depth parallax floating bokeh motes into tiny local slices
    tiers, x0, y0, phase, col_idx, rad_base, vx, vy, sway, freq, alpha_base = _get_particle_table(pk)

    px_n = ((x0 + vx * tf + sway * np.sin(tf * freq + phase)) % 1.08) - 0.04
    py_n = ((y0 + vy * tf) % 1.10) - 0.05
    twinkle = 0.74 + 0.26 * np.sin(tf * (1.15 + freq) + phase * 1.9)

    m_cols = [np.array(c, dtype=np.float32) for c in mote_colors]
    n_p = len(tiers)

    for i in range(n_p):
        tier = int(tiers[i])
        rad = max(2, int(round(float(rad_base[i]) * S_f)))
        cx = int(round(float(px_n[i]) * W_i))
        cy = int(round(float(py_n[i]) * H_i))

        x_a = cx - rad
        y_a = cy - rad
        x_b = cx + rad + 1
        y_b = cy + rad + 1
        if x_b <= 0 or y_b <= 0 or x_a >= W_i or y_a >= H_i:
            continue

        # Clamp patch to image bounds
        ix0 = max(0, x_a)
        iy0 = max(0, y_a)
        ix1 = min(W_i, x_b)
        iy1 = min(H_i, y_b)
        kx0 = ix0 - x_a
        ky0 = iy0 - y_a
        kx1 = kx0 + (ix1 - ix0)
        ky1 = ky0 + (iy1 - iy0)

        kern = _get_bokeh_kernel(tier, rad)[ky0:ky1, kx0:kx1]
        pa = float(alpha_base[i] * twinkle[i])
        sa = kern * pa

        patch = rgba_u8[iy0:iy1, ix0:ix1]
        dst_rgb = patch[..., :3].astype(np.float32)
        da = patch[..., 3].astype(np.float32) * (1.0 / 255.0)

        inv_sa = 1.0 - sa
        out_a = sa + da * inv_sa
        inv_oa = 1.0 / np.maximum(out_a, 1e-5)
        p_col = m_cols[int(col_idx[i])]
        out_rgb = (p_col * sa[..., None] + dst_rgb * (da * inv_sa)[..., None]) * inv_oa[..., None]

        patch[..., :3] = np.clip(out_rgb, 0.0, 255.0).astype(np.uint8)
        patch[..., 3] = np.clip(out_a * 255.0, 0.0, 255.0).astype(np.uint8)

    return Image.fromarray(rgba_u8)


# ====================================================================== 4. Laser-Line Mask Reveal
def laser_line_mask_reveal(
    sprite_rgba: Image.Image,
    progress: float,
    accent: Tuple[int, int, int] = (212, 175, 55),
    S: float = 1.0,
) -> Image.Image:
    """Signature Apple / Bloomberg / After Effects laser-line masked headline reveal.

    Timeline (`progress` in 0.0..1.0):
      * ``0.00 -> 0.30``: Glowing horizontal accent laser rule expands symmetrically outward
        from center with subtle bloom.
      * ``0.20 -> 0.90``: Sprite rises smoothly (ease-out quint) from underneath an invisible
        clip-mask right along the laser line into resting position.
      * ``0.75 -> 1.00``: Laser hairline dims smoothly to an elegant thin metallic accent
        underline (~28% opacity), leaving razor-sharp typography with zero boxy clutter.

    Always returns a fixed canvas size for a given `(sprite_rgba.size, S)` so frame-to-frame
    placement never jitters.
    """
    im = sprite_rgba.convert("RGBA")
    sw, sh = im.size
    S_f = max(0.25, float(S))

    pad_x = max(10, int(round(18.0 * S_f)))
    pad_top = max(6, int(round(8.0 * S_f)))
    line_gap = max(4, int(round(6.0 * S_f)))
    pad_bot = max(12, int(round(18.0 * S_f)))

    out_w = max(2, sw + 2 * pad_x)
    out_h = max(2, pad_top + sh + line_gap + pad_bot)
    y_line = pad_top + sh + line_gap

    p = _clamp(float(progress), 0.0, 1.0)
    if p <= 0.001 or sw < 1 or sh < 1:
        return Image.new("RGBA", (out_w, out_h), (0, 0, 0, 0))

    canvas = np.zeros((out_h, out_w, 4), dtype=np.float32)

    # (A) Phase 2 (0.20 -> 0.90): ease-out-quint rise from underneath the laser plane
    rise_p = _clamp((p - 0.20) / 0.70, 0.0, 1.0)
    if rise_p > 0.001:
        rise_e = 1.0 - (1.0 - rise_p) ** 5
        travel = float(sh + line_gap)
        y_cur = float(pad_top) + (1.0 - rise_e) * travel

        sp = np.asarray(im, dtype=np.float32)
        y_int = int(math.floor(y_cur))
        frac = y_cur - float(y_int)

        # Sub-pixel vertical interpolation for silky slow-settle quintic motion
        if frac > 1e-4:
            sp_shift = np.zeros((sh + 1, sw, 4), dtype=np.float32)
            sp_shift[:-1] += sp * (1.0 - frac)
            sp_shift[1:] += sp * frac
        else:
            sp_shift = sp

        sh_s = sp_shift.shape[0]
        dst_y0 = max(0, y_int)
        dst_y1 = min(y_line, y_int + sh_s)
        if dst_y1 > dst_y0:
            src_y0 = dst_y0 - y_int
            src_y1 = src_y0 + (dst_y1 - dst_y0)
            block = sp_shift[src_y0:src_y1].copy()

            # 2px anti-aliased clip feather right at y_line
            ys_dst = np.arange(dst_y0, dst_y1, dtype=np.float32)[:, None]
            clip_m = np.clip((float(y_line) - ys_dst) * 0.5, 0.0, 1.0)
            block[..., 3] *= clip_m
            canvas[dst_y0:dst_y1, pad_x:pad_x + sw] = block

    # (B) Phase 1 (0.00 -> 0.30) expand + Phase 3 (0.75 -> 1.00) settle into metallic underline
    line_p = _clamp(p / 0.30, 0.0, 1.0)
    line_e = 1.0 - (1.0 - line_p) ** 3

    settle_p = _clamp((p - 0.75) / 0.25, 0.0, 1.0)
    settle_s = settle_p * settle_p * (3.0 - 2.0 * settle_p)

    half_w = max(1.0, (sw * 0.51) * line_e)
    cx = out_w * 0.5

    acc_f = np.array((float(accent[0]), float(accent[1]), float(accent[2])), dtype=np.float32)
    hot_f = np.clip(acc_f * 0.45 + 255.0 * 0.55, 0.0, 255.0)

    # Smooth horizontal line extent with gentle tip feather
    xs = np.arange(out_w, dtype=np.float32)[None, :]
    dx_c = np.abs(xs - cx)
    tip_feather = max(3.0, 8.0 * S_f)
    h_env = np.clip((half_w - dx_c) / tip_feather + 0.5, 0.0, 1.0)
    h_env = h_env * h_env * (3.0 - 2.0 * h_env)
    # Taper metallic underline gently toward outer tips when settled
    taper = 1.0 - 0.22 * settle_s * np.clip(dx_c / max(1.0, half_w), 0.0, 1.0) ** 2
    h_env *= taper

    # Vertical band around y_line only (fast compact slice)
    band_r = max(10, int(round(16.0 * S_f)))
    ly0 = max(0, y_line - band_r)
    ly1 = min(out_h, y_line + band_r + 1)
    dy_l = (np.arange(ly0, ly1, dtype=np.float32) - float(y_line))[:, None]

    # Core narrows from 1.25*S -> 0.78*S and dims from 0.98 -> 0.28 during settle
    core_sig = max(0.7, (1.25 - 0.47 * settle_s) * S_f)
    bloom_sig = max(2.4, (5.8 - 2.6 * settle_s) * S_f)

    core_a = np.exp(-0.5 * (dy_l / core_sig) ** 2) * h_env * (0.98 - 0.70 * settle_s)
    bloom_a = np.exp(-0.5 * (dy_l / bloom_sig) ** 2) * h_env * (0.42 * (1.0 - 0.85 * settle_s))

    # Subtle tip flare sparks while laser is actively striking outward (0.02 < line_p < 0.98)
    tip_a = np.zeros_like(core_a)
    if 0.02 < line_p < 0.98:
        tip_env = math.sin(math.pi * line_p)
        tx_sig = max(3.0, 7.0 * S_f)
        ty_sig = max(2.0, 4.2 * S_f)
        dist_tips = np.minimum(np.abs(xs - (cx - half_w)), np.abs(xs - (cx + half_w)))
        tip_a = (
            np.exp(-0.5 * ((dist_tips / tx_sig) ** 2 + (dy_l / ty_sig) ** 2))
            * (0.68 * tip_env)
        )

    # Combine laser color + alpha (straight RGBA)
    l_a = np.clip(1.0 - (1.0 - bloom_a) * (1.0 - core_a) * (1.0 - tip_a), 0.0, 1.0)
    hot_w = np.clip((core_a * (1.0 - 0.65 * settle_s) + tip_a) / np.maximum(l_a, 1e-5), 0.0, 1.0)[..., None]
    l_rgb = acc_f * (1.0 - hot_w) + hot_f * hot_w

    # Alpha-composite laser over the clipped rising sprite slice
    dst = canvas[ly0:ly1]
    da = dst[..., 3] * (1.0 / 255.0)
    inv_la = 1.0 - l_a
    oa = l_a + da * inv_la
    inv_oa = 1.0 / np.maximum(oa, 1e-5)
    out_rgb = (l_rgb * l_a[..., None] + dst[..., :3] * (da * inv_la)[..., None]) * inv_oa[..., None]

    dst[..., :3] = np.clip(out_rgb, 0.0, 255.0)
    dst[..., 3] = np.clip(oa * 255.0, 0.0, 255.0)

    return Image.fromarray(np.clip(canvas, 0.0, 255.0).astype(np.uint8))


# ====================================================================== 5. Anamorphic Flare Wipe
def anamorphic_flare_wipe(
    frame_a: Image.Image,
    frame_b: Image.Image,
    progress: float,
    color: Tuple[int, int, int] = (245, 198, 72),
) -> Image.Image:
    """True cinema optical light-sweep transition from `frame_a` to `frame_b`.

    Sweeps a soft diagonal wipe seam across the frame while a luminous horizontal
    anamorphic lens streak + warm golden core bloom glides right over the seam
    using smooth optical `screen` blending (peaking at `progress=0.5`, exact `0` at 0 & 1).
    """
    p = _clamp(float(progress), 0.0, 1.0)
    out_mode = "RGBA" if frame_a.mode == "RGBA" and frame_b.mode == "RGBA" else "RGB"

    if p <= 0.0005:
        return frame_a.convert(out_mode).copy()
    if p >= 0.9995:
        return frame_b.convert(out_mode).copy()

    im_a = frame_a.convert("RGB")
    im_b = frame_b.convert("RGB")
    W, H = im_a.size
    if im_b.size != (W, H):
        im_b = im_b.resize((W, H), _RESAMPLE_BILINEAR)

    # Smooth cinema S-curve progression for the diagonal wipe seam
    e = p * p * (3.0 - 2.0 * p)
    seam_x = -0.22 + e * 1.44
    # Optical flare intensity envelope: exact 0 at p=0 and p=1, peaking smoothly at p=0.5
    env = max(0.0, math.sin(math.pi * p)) ** 1.15

    # Compute smooth wipe mask + optical anamorphic flare field at 1/4 res (~0.4ms @ 720p!)
    rw = max(64, (W + 3) // 4)
    rh = max(36, (H + 3) // 4)
    xn = np.linspace(0.0, 1.0, rw, dtype=np.float32)[None, :]
    yn = np.linspace(0.0, 1.0, rh, dtype=np.float32)[:, None]

    # Soft diagonal wipe coordinate (subtle 8° cinema slant; seam tightly tucked inside flare curtain)
    u_diag = xn - 0.14 * (yn - 0.50)
    feather = 0.062
    m_raw = np.clip((seam_x - u_diag + feather) / (2.0 * feather), 0.0, 1.0)
    mask_s = m_raw * m_raw * (3.0 - 2.0 * m_raw)

    # Layer 1: Diagonal light curtain riding the wipe seam
    d_seam = np.abs(u_diag - seam_x)
    curtain = np.exp(-((d_seam * (1.0 / 0.105)) ** 2)) * (0.68 * env)

    # Layer 2: Horizontal Panavision anamorphic lens streak (tight hot core + wide outer wing)
    dx_f = xn - seam_x
    dy_f = yn - 0.50
    streak_core = np.exp(-((dx_f * (1.0 / 0.44)) ** 2 + (dy_f * (1.0 / 0.022)) ** 2)) * (0.95 * env)
    streak_halo = np.exp(-((dx_f * (1.0 / 0.56)) ** 2 + (dy_f * (1.0 / 0.072)) ** 2)) * (0.48 * env)
    # Subtle twin optical ghost streaks slightly above/below optical axis
    ghost = (
        np.exp(-((dx_f * (1.0 / 0.34)) ** 2 + ((yn - 0.435) * (1.0 / 0.018)) ** 2))
        + np.exp(-((dx_f * (1.0 / 0.34)) ** 2 + ((yn - 0.565) * (1.0 / 0.018)) ** 2))
    ) * (0.22 * env)

    # Layer 3: Radiant golden optical core bloom directly on seam center
    core_bloom = np.exp(-((dx_f * (1.0 / 0.15)) ** 2 + (dy_f * (1.0 / 0.24)) ** 2)) * (0.82 * env)
    hot_center = np.exp(-((dx_f * (1.0 / 0.065)) ** 2 + (dy_f * (1.0 / 0.10)) ** 2)) * (0.72 * env)

    col_f = np.array((float(color[0]), float(color[1]), float(color[2])), dtype=np.float32)
    hot_col = np.clip(col_f * 0.30 + 255.0 * 0.70, 0.0, 255.0)
    wing_col = np.clip(col_f * 0.86 + np.array((255.0, 240.0, 200.0), dtype=np.float32) * 0.14, 0.0, 255.0)

    flare_s = (
        (curtain + streak_halo + core_bloom)[..., None] * col_f
        + (streak_core + ghost)[..., None] * wing_col
        + hot_center[..., None] * hot_col
    )
    flare_s = np.clip(flare_s, 0.0, 255.0)

    # Upscale mask + flare cleanly to full resolution
    mask = _resize_array_linear(mask_s, W, H)[..., None]
    flare = _resize_array_linear(flare_s, W, H)

    a_arr = np.asarray(im_a, dtype=np.float32)
    b_arr = np.asarray(im_b, dtype=np.float32)

    # Linear diagonal cross-wipe + optical Screen blend (`255 - (255-base)*(255-flare)/255`)
    base = a_arr + (b_arr - a_arr) * mask
    inv_255 = 1.0 / 255.0
    out_rgb = 255.0 - (255.0 - base) * (255.0 - np.clip(flare, 0.0, 255.0)) * inv_255
    res = Image.fromarray(np.clip(out_rgb, 0.0, 255.0).astype(np.uint8))

    if out_mode == "RGBA":
        aa = np.asarray(frame_a.getchannel("A"), dtype=np.float32)
        ab = np.asarray(frame_b.convert("RGBA").resize((W, H), _RESAMPLE_BILINEAR).getchannel("A"), dtype=np.float32)
        out_a = np.clip(aa + (ab - aa) * mask[..., 0], 0.0, 255.0).astype(np.uint8)
        res_rgba = res.convert("RGBA")
        res_rgba.putalpha(Image.fromarray(out_a))
        return res_rgba
    return res
