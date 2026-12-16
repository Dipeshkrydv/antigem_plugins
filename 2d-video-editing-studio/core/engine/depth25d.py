# -*- coding: utf-8 -*-
"""depth25d.py -- Broadcast 2.5D Pinhole Parallax, DoF Bokeh & Depth-Sandwiched Stage Engine (v4.0).

Zero-dependency (NumPy + Pillow) with automatic OpenCV (`cv2`) SIMD acceleration and graceful
pure-PIL fallback. 100% Python 3.9+ compatible and flat-RAM bounded (<= 2 live stages via LRU
eviction so mobile/Termux stays comfortably under 140 MB).

Key capabilities
----------------
1. Built-in 3D Camera Presets (`PRESETS`):
   - `dolly_in_hero`, `truck_right_dolly`, `truck_left_dolly`, `hero_orbit_3d`,
     `crane_reveal`, `punch_in_blur`, `rack_focus_pull`, `archival_float`,
     plus speed-ramp curve presets `speed_dolly_in` and `orbit_drift`.
2. Exact 3D Pinhole Camera + Scale-Invariant Plane Projection (`DepthStage`):
   - Virtual focal length `f_px = (focal_mm / 36.0) * max(W, H)` (default 50 mm),
     `D_0 = f_px`, `depth_span = 1.35 * f_px`.
   - Distance-compensated scale invariant `Z_i = z * depth_span`, `D_i = D_0 + Z_i`,
     `S_i = D_i / D_0` -> 100% pixel-identical registration at t = t0 across all depths!
   - Exact 2x3 affine fast-path when `pitch == yaw == roll == 0`, and full 3x3 projective
     homography `H_plane = K @ [r1, r2, t_vec] @ T_center` when rotation/orbit is active.
   - Layer 0 opaque background uses `BORDER_REFLECT_101` + `overscan = 1.12` so camera moves
     never expose black edges.
3. 4 Seamless Ingestion Modes:
   - `layers_dir`: auto-loads sorted `layer_00.png`..`layer_05.png` (from `decompose_layers`),
     cleans alpha < 16, assigns linear `z` from `1.0` (BG) down to `0.0` (closest FG).
   - `layers`: explicit list of layer dicts with `src`, `z`, `hero`, `bw`, `scale`, `offset`,
     `drift`, `opacity`, `blur_mult`, `grad_blur`.
   - `src` + `hero_cutout`: builds dilated hero mask & fills behind it ONCE via
     `cv2.inpaint(..., INPAINT_TELEA)` (or pure-PIL multi-scale harmonic fallback), placing
     clean BG at `z=1.0` and hero at `z=0.45`.
   - `src` only: optional continuous `depth_map` (3-band depth slice + dilation inpaint OR
     direct 6-iter backward ray-march) OR zero-dependency smart 3-band horizon/foreground split.
4. O(1) 4-Level DoF Bokeh Mip-Pyramid + Rack Focus (`dof`) + `"grad_blur": "bottom"` tilt-shift.
5. 3D Depth-Sandwiched Typography & Overlays (`render(t, depth_items=None, shake=(0, 0))`).
6. Photographic Grades (`apply_grade`), `print_to_full` desk-to-parallax intro, velocity motion blur,
   and WCAG-checked `sample_photo_palette(im)` helper.
7. Vectorized 6-iter backward ray-march helper (`depth_map_warp(plate_rgb, depth_f32, pose, W, H)`).
"""
from __future__ import annotations

import colorsys
import math
import os
import re
import zlib
from pathlib import Path
from typing import Any, Callable, Dict, Iterable, List, Optional, Sequence, Tuple, Union

import numpy as np
from PIL import Image, ImageDraw, ImageFilter

try:
    import cv2
except Exception:
    cv2 = None

try:
    from . import kit, collage
except (ImportError, ValueError):
    try:
        import kit  # type: ignore
        import collage  # type: ignore
    except Exception:
        kit = None
        collage = None


# ====================================================================== constants & presets
MAX_LIVE_STAGES: int = 2
_LIVE: List["DepthStage"] = []

SCENE_CONFIG_KEYS: Tuple[str, ...] = (
    "depth25d",
    "depth_25d",
    "diorama_3d",
    "camera_3d",
    "depth_parallax",
    "cinematic_25d",
    "parallax",
    "depth",
)

DEPTH_CAMERA_MODES: Tuple[str, ...] = (
    "diorama_3d",
    "diorama_pan",
    "camera_3d_track",
    "cinematic_25d",
    "depth_parallax",
)

DIORAMA_CAMERA_MODES: Tuple[str, ...] = (
    "diorama_3d",
    "diorama_pan",
    "camera_3d_track",
)

DIORAMA_MODES: Tuple[str, ...] = (
    "white",
    "dark",
    "mix",
)

GROUND_PLANE_MODES: Tuple[str, ...] = (
    "auto",
    "asphalt",
    "stone",
    "sand",
    "obsidian_road",
    "none",
)

GRADES: Tuple[str, ...] = (
    "none",
    "vox_cinema",
    "archival_bw",
    "selective_color",
    "sepia_map",
    "noir_chiaroscuro",
)

DOF_MODES: Tuple[str, ...] = (
    "none",
    "lock_mid",
    "rack_fg_to_mid",
    "rack_bg_to_mid",
    "rack_mid_to_fg",
)

# Built-in 3D Camera Presets.
# Translations (tx, ty, tz) are in units of f_px; rotations (yaw, pitch, roll) are in degrees.
PRESETS: Dict[str, Dict[str, Any]] = {
    "dolly_in_hero": {
        "tx": (0.0, 0.0),
        "ty": (0.006, -0.006),
        "tz": (0.0, 0.22),
        "yaw": (0.0, 0.0),
        "pitch": (0.0, 0.0),
        "roll": (0.0, 0.0),
        "fov_scale": (1.0, 1.0),
        "orbit_hero": False,
        "ease": "in_out_cubic",
        "dof": "lock_mid",
        "motion_blur": 0.0,
    },
    "truck_right_dolly": {
        "tx": (-0.044, 0.044),
        "ty": (0.0, 0.0),
        "tz": (0.0, 0.14),
        "yaw": (0.0, 0.0),
        "pitch": (0.0, 0.0),
        "roll": (0.0, 0.0),
        "fov_scale": (1.0, 1.0),
        "orbit_hero": False,
        "ease": "in_out_cubic",
        "dof": "lock_mid",
        "motion_blur": 0.0,
    },
    "truck_left_dolly": {
        "tx": (0.044, -0.044),
        "ty": (0.0, 0.0),
        "tz": (0.0, 0.14),
        "yaw": (0.0, 0.0),
        "pitch": (0.0, 0.0),
        "roll": (0.0, 0.0),
        "fov_scale": (1.0, 1.0),
        "orbit_hero": False,
        "ease": "in_out_cubic",
        "dof": "lock_mid",
        "motion_blur": 0.0,
    },
    "hero_orbit_3d": {
        "tx": (0.0, 0.0),
        "ty": (0.0, 0.0),
        "tz": (0.0, 0.13),
        "yaw": (-4.2, 4.2),
        "pitch": (1.1, -0.9),
        "roll": (-0.55, 0.55),
        "fov_scale": (1.0, 1.0),
        "orbit_hero": True,
        "ease": "in_out_cubic",
        "dof": "lock_mid",
        "motion_blur": 0.0,
    },
    "crane_reveal": {
        "tx": (0.0, 0.0),
        "ty": (0.042, -0.038),
        "tz": (-0.015, 0.14),
        "yaw": (0.0, 0.0),
        "pitch": (-2.4, 1.8),
        "roll": (0.0, 0.0),
        "fov_scale": (1.0, 1.0),
        "orbit_hero": False,
        "ease": "out_cubic",
        "dof": "lock_mid",
        "motion_blur": 0.0,
    },
    "punch_in_blur": {
        "tx": (0.0, 0.0),
        "ty": (0.008, 0.0),
        "tz": (0.0, 0.28),
        "yaw": (0.0, 0.0),
        "pitch": (0.0, 0.0),
        "roll": (-0.9, 0.0),
        "fov_scale": (1.0, 1.0),
        "orbit_hero": False,
        "ease": "out_expo",
        "dof": "lock_mid",
        "motion_blur": 0.78,
    },
    "rack_focus_pull": {
        "tx": (-0.016, 0.016),
        "ty": (0.0, 0.0),
        "tz": (0.0, 0.10),
        "yaw": (0.0, 0.0),
        "pitch": (0.0, 0.0),
        "roll": (0.0, 0.0),
        "fov_scale": (1.0, 1.0),
        "orbit_hero": False,
        "ease": "in_out_cubic",
        "dof": "rack_fg_to_mid",
        "motion_blur": 0.0,
    },
    "archival_float": {
        "tx": (-0.020, 0.020),
        "ty": (-0.010, 0.010),
        "tz": (0.0, 0.095),
        "yaw": (0.0, 0.0),
        "pitch": (0.0, 0.0),
        "roll": (-0.55, 0.55),
        "fov_scale": (1.0, 1.0),
        "orbit_hero": False,
        "ease": "in_out_cubic",
        "float_amp": (0.010, 0.007, 0.014, 0.30),
        "dof": "none",
        "motion_blur": 0.0,
    },
    "speed_dolly_in": {
        "tx": (0.0, 0.0),
        "ty": (0.008, -0.006),
        "tz": (0.0, 0.24),
        "yaw": (0.0, 0.0),
        "pitch": (0.0, 0.0),
        "roll": (0.0, 0.0),
        "fov_scale": (1.0, 1.0),
        "orbit_hero": False,
        "ease": "speed_ramp",
        "snap_s": 0.55,
        "alpha": 0.15,
        "dof": "lock_mid",
        "motion_blur": 0.65,
    },
    "orbit_drift": {
        "tx": (0.0, 0.0),
        "ty": (0.0, 0.0),
        "tz": (0.0, 0.16),
        "yaw": (-3.6, 3.6),
        "pitch": (0.85, -0.75),
        "roll": (-0.45, 0.45),
        "fov_scale": (1.0, 1.0),
        "orbit_hero": True,
        "ease": "speed_ramp",
        "snap_s": 0.55,
        "alpha": 0.15,
        "float_amp": (0.005, 0.004, 0.008, 0.18),
        "dof": "lock_mid",
        "motion_blur": 0.35,
    },
}


# ====================================================================== easing & curves
def clamp(v: float, lo: float = 0.0, hi: float = 1.0) -> float:
    return lo if v < lo else hi if v > hi else v


def ease_linear(p: float) -> float:
    return clamp(p)


def ease_smoothstep(p: float) -> float:
    p = clamp(p)
    return p * p * (3.0 - 2.0 * p)


def ease_out_cubic(p: float) -> float:
    p = clamp(p)
    return 1.0 - (1.0 - p) ** 3


def ease_in_out_cubic(p: float) -> float:
    p = clamp(p)
    if p < 0.5:
        return 4.0 * p * p * p
    return 1.0 - ((-2.0 * p + 2.0) ** 3) / 2.0


def ease_out_quint(p: float) -> float:
    p = clamp(p)
    return 1.0 - (1.0 - p) ** 5


def ease_in_out_quint(p: float) -> float:
    p = clamp(p)
    return 16.0 * (p ** 5) if p < 0.5 else 1.0 - ((-2.0 * p + 2.0) ** 5) / 2.0


def ease_out_expo(p: float) -> float:
    p = clamp(p)
    return 1.0 if p >= 1.0 else (1.0 - math.pow(2.0, -10.0 * p))


def speed_ramp_curve(
    dt: float,
    dur: float,
    snap_s: float = 0.55,
    alpha: float = 0.15,
) -> float:
    """Expo-out snap + residual linear drift curve:
    u_ramp(t) = (1 - alpha) * (1 - exp(-6.5 * min(t / snap_s, 1))) / (1 - exp(-6.5)) + alpha * (t / dur)
    """
    dur_safe = max(1e-3, float(dur))
    dt_clamped = clamp(float(dt), 0.0, dur_safe)
    snap_safe = max(1e-3, float(snap_s))
    a = clamp(float(alpha), 0.0, 1.0)
    denom = 1.0 - math.exp(-6.5)
    u_snap = (1.0 - math.exp(-6.5 * min(dt_clamped / snap_safe, 1.0))) / denom
    return (1.0 - a) * u_snap + a * (dt_clamped / dur_safe)


def cubic_bezier_ease(
    u: float,
    x1: float = 0.70,
    y1: float = 0.0,
    x2: float = 0.30,
    y2: float = 1.0,
) -> float:
    """Evaluate 1D cubic-bezier S-curve P0=(0,0), P1=(x1,y1), P2=(x2,y2), P3=(1,1) at u in [0, 1].
    Default (0.70, 0.0, 0.30, 1.0) matches After Effects Graph Editor smooth ease-in/out.
    """
    u_c = clamp(float(u), 0.0, 1.0)
    if u_c <= 0.0:
        return 0.0
    if u_c >= 1.0:
        return 1.0
    cx = 3.0 * x1
    bx = 3.0 * (x2 - x1) - cx
    ax = 1.0 - cx - bx
    lo, hi = 0.0, 1.0
    s = u_c
    for _ in range(8):
        x_val = ((ax * s + bx) * s + cx) * s - u_c
        if abs(x_val) < 1e-6:
            break
        if x_val < 0.0:
            lo = s
        else:
            hi = s
        dx = (3.0 * ax * s + 2.0 * bx) * s + cx
        if abs(dx) > 1e-6:
            s_next = s - x_val / dx
            s = s_next if (lo < s_next < hi) else (0.5 * (lo + hi))
        else:
            s = 0.5 * (lo + hi)
    cy = 3.0 * y1
    by = 3.0 * (y2 - y1) - cy
    ay = 1.0 - cy - by
    return clamp(((ay * s + by) * s + cy) * s, 0.0, 1.0)


def ease_ae_scurve(p: float) -> float:
    return cubic_bezier_ease(p, 0.70, 0.0, 0.30, 1.0)


_EASE_TABLE: Dict[str, Callable[[float], float]] = {
    "linear": ease_linear,
    "smoothstep": ease_smoothstep,
    "in_out": ease_smoothstep,
    "out_cubic": ease_out_cubic,
    "in_out_cubic": ease_in_out_cubic,
    "out_quint": ease_out_quint,
    "in_out_quint": ease_in_out_quint,
    "out_expo": ease_out_expo,
    "ae_ease": ease_ae_scurve,
    "cubic_bezier": ease_ae_scurve,
}


def _eval_diorama_ease(u: float, spec: Any = "ae_ease") -> float:
    if isinstance(spec, (list, tuple)) and len(spec) >= 4:
        return cubic_bezier_ease(u, float(spec[0]), float(spec[1]), float(spec[2]), float(spec[3]))
    fn = _EASE_TABLE.get(str(spec or "ae_ease").lower().strip(), ease_ae_scurve)
    return fn(u)


def _lerp_pair(val: Any, u: float, default: float = 0.0) -> float:
    if val is None:
        return default
    if isinstance(val, (int, float)):
        return float(val) * u
    if isinstance(val, (list, tuple)) and len(val) >= 2:
        a, b = float(val[0]), float(val[1])
        return a + (b - a) * u
    if isinstance(val, (list, tuple)) and len(val) == 1:
        return float(val[0]) * u
    return default


def pose_at(
    preset_name: str,
    dt: float,
    dur: float,
    overrides: Optional[Dict[str, Any]] = None,
    parallax_scale: float = 1.0,
) -> Dict[str, Any]:
    """Evaluate 3D pinhole camera pose dict at local time `dt` inside `[0, dur]`."""
    base = dict(PRESETS.get(preset_name, PRESETS["dolly_in_hero"]))
    ov = overrides or {}
    for k in (
        "tx", "ty", "tz", "yaw", "pitch", "roll", "fov_scale",
        "orbit_hero", "ease", "snap_s", "alpha", "float_amp", "motion_blur",
    ):
        if k in ov and ov[k] is not None:
            base[k] = ov[k]

    dur_safe = max(1e-3, float(dur))
    dt_clamped = clamp(float(dt), 0.0, dur_safe)
    p_lin = dt_clamped / dur_safe

    ease_name = str(base.get("ease", "in_out_cubic"))
    if ease_name == "speed_ramp":
        u = speed_ramp_curve(
            dt_clamped,
            dur_safe,
            snap_s=float(base.get("snap_s", 0.55)),
            alpha=float(base.get("alpha", 0.15)),
        )
    else:
        u = _EASE_TABLE.get(ease_name, ease_in_out_cubic)(p_lin)

    # Ensure exact zero-displacement registration at dt == 0 when default-zeroed,
    # while still allowing presets that start offset (e.g., truck_right_dolly from -tx to +tx).
    ps = float(parallax_scale)
    tx = _lerp_pair(base.get("tx"), u, 0.0) * ps
    ty = _lerp_pair(base.get("ty"), u, 0.0) * ps
    tz = _lerp_pair(base.get("tz"), u, 0.0) * ps
    yaw = _lerp_pair(base.get("yaw"), u, 0.0) * ps
    pitch = _lerp_pair(base.get("pitch"), u, 0.0) * ps
    roll = _lerp_pair(base.get("roll"), u, 0.0) * ps

    fov_raw = base.get("fov_scale", (1.0, 1.0))
    if isinstance(fov_raw, (int, float)):
        fov_scale = 1.0 + (float(fov_raw) - 1.0) * u
    else:
        fov_scale = _lerp_pair(fov_raw, u, 1.0)

    # Optional organic harmonic micro-float (smoothly envelopes from 0 at dt=0 so t=0 stays exact)
    famp = base.get("float_amp")
    if famp and isinstance(famp, (list, tuple)) and len(famp) >= 4:
        env = math.sin(math.pi * p_lin)  # 0 at ends, 1 in middle
        tx += float(famp[0]) * ps * env * math.sin(dt_clamped * 1.15)
        ty += float(famp[1]) * ps * env * math.cos(dt_clamped * 0.85)
        tz += float(famp[2]) * ps * env * math.sin(dt_clamped * 0.65)
        roll += float(famp[3]) * ps * env * math.sin(dt_clamped * 0.95)

    return {
        "tx": tx,
        "ty": ty,
        "tz": tz,
        "yaw": yaw,
        "pitch": pitch,
        "roll": roll,
        "fov_scale": max(0.25, fov_scale),
        "orbit_hero": bool(base.get("orbit_hero", False)),
        "motion_blur": float(base.get("motion_blur", 0.0)),
        "u": u,
        "p": p_lin,
    }


# ====================================================================== WCAG photo palette
def _srgb_to_linear(c: float) -> float:
    x = clamp(c / 255.0, 0.0, 1.0)
    return x / 12.92 if x <= 0.03928 else ((x + 0.055) / 1.055) ** 2.4


def _relative_luminance(rgb: Tuple[int, int, int]) -> float:
    return (
        0.2126 * _srgb_to_linear(float(rgb[0]))
        + 0.7152 * _srgb_to_linear(float(rgb[1]))
        + 0.0722 * _srgb_to_linear(float(rgb[2]))
    )


def _wcag_contrast(c1: Tuple[int, int, int], c2: Tuple[int, int, int]) -> float:
    l1 = _relative_luminance(c1)
    l2 = _relative_luminance(c2)
    hi, lo = (l1, l2) if l1 >= l2 else (l2, l1)
    return (hi + 0.05) / (lo + 0.05)


def _rgb_hex(rgb: Tuple[int, int, int]) -> str:
    return "#{:02X}{:02X}{:02X}".format(
        int(clamp(rgb[0], 0, 255)),
        int(clamp(rgb[1], 0, 255)),
        int(clamp(rgb[2], 0, 255)),
    )


def _to_rgb_u8(im: Union[Image.Image, np.ndarray, str, Path]) -> np.ndarray:
    if isinstance(im, (str, Path)):
        pil = Image.open(str(im)).convert("RGB")
        return np.asarray(pil, dtype=np.uint8)
    if isinstance(im, Image.Image):
        return np.asarray(im.convert("RGB"), dtype=np.uint8)
    arr = np.asarray(im)
    if arr.ndim == 2:
        arr = np.stack([arr, arr, arr], axis=-1)
    elif arr.shape[-1] == 4:
        arr = arr[..., :3]
    if arr.dtype != np.uint8:
        arr = np.clip(arr, 0, 255).astype(np.uint8)
    return arr


def sample_photo_palette(im: Union[Image.Image, np.ndarray, str, Path]) -> Dict[str, Any]:
    """Extract photo-harmonized `shadow_tint`, `mid_tint`, and `pop_accent` RGB tuples
    (WCAG 2.1 contrast checked >= 4.5:1) so Z-sandwiched serif headlines harmonize
    organically with colorful photography.
    """
    rgb_full = _to_rgb_u8(im)
    pil_small = Image.fromarray(rgb_full).resize((96, 96), Image.Resampling.BILINEAR)
    arr = np.asarray(pil_small, dtype=np.float32).reshape(-1, 3)

    # Perceptual luma & chroma
    luma = 0.2126 * arr[:, 0] + 0.7152 * arr[:, 1] + 0.0722 * arr[:, 2]
    cmax = arr.max(axis=1)
    cmin = arr.min(axis=1)
    sat = (cmax - cmin) / np.maximum(cmax, 1.0)

    q20 = float(np.percentile(luma, 20))
    q40 = float(np.percentile(luma, 40))
    q70 = float(np.percentile(luma, 70))

    # Shadow tint: dark lower-20% pixels, kept rich and deep (not muddy grey)
    sh_mask = luma <= max(q20, 12.0)
    sh_rgb = arr[sh_mask].mean(axis=0) if np.any(sh_mask) else np.array([22.0, 24.0, 30.0])
    sh_h, sh_s, sh_v = colorsys.rgb_to_hsv(sh_rgb[0] / 255.0, sh_rgb[1] / 255.0, sh_rgb[2] / 255.0)
    sh_v = clamp(sh_v, 0.07, 0.22)
    sh_s = clamp(sh_s * 1.15, 0.12, 0.55)
    sr, sg, sb = colorsys.hsv_to_rgb(sh_h, sh_s, sh_v)
    shadow_tint = (int(round(sr * 255)), int(round(sg * 255)), int(round(sb * 255)))

    # Mid tint: atmospheric 40..70% luminance band
    mid_mask = (luma >= q40) & (luma <= max(q70, q40 + 5.0))
    mid_rgb = arr[mid_mask].mean(axis=0) if np.any(mid_mask) else arr.mean(axis=0)
    mid_tint = (
        int(round(clamp(float(mid_rgb[0]), 0.0, 255.0))),
        int(round(clamp(float(mid_rgb[1]), 0.0, 255.0))),
        int(round(clamp(float(mid_rgb[2]), 0.0, 255.0))),
    )

    # Pop accent: most salient chromatic pixels (high saturation + visible brightness)
    salience = sat * np.clip(luma / 255.0, 0.15, 0.95)
    top_k = max(24, len(salience) // 12)
    top_idx = np.argpartition(salience, -top_k)[-top_k:]
    sal_pixels = arr[top_idx]
    mean_sat = float(sat[top_idx].mean())

    if mean_sat < 0.14:
        # Monochrome / very low-chroma image: warm editorial gold harmonized with shadow hue
        acc_h = (sh_h + 0.12) % 1.0
        acc_s, acc_v = 0.72, 0.94
    else:
        # Dominant salient hue weighted by salience
        w = salience[top_idx] + 1e-4
        acc_rgb_raw = (sal_pixels * w[:, None]).sum(axis=0) / w.sum()
        acc_h, acc_s, acc_v = colorsys.rgb_to_hsv(
            float(acc_rgb_raw[0]) / 255.0,
            float(acc_rgb_raw[1]) / 255.0,
            float(acc_rgb_raw[2]) / 255.0,
        )
        acc_s = clamp(max(acc_s, 0.48), 0.42, 0.88)
        acc_v = clamp(max(acc_v, 0.78), 0.72, 0.98)

    ar, ag, ab = colorsys.hsv_to_rgb(acc_h, acc_s, acc_v)
    pop_accent = (int(round(ar * 255)), int(round(ag * 255)), int(round(ab * 255)))

    # WCAG 2.1 contrast enforcement (>= 4.5:1 against shadow_tint)
    ratio = _wcag_contrast(pop_accent, shadow_tint)
    if ratio < 4.5:
        cur_v = acc_v
        cur_s = acc_s
        for _ in range(18):
            cur_v = min(1.0, cur_v + 0.04)
            if cur_v >= 0.99:
                cur_s = max(0.18, cur_s - 0.06)
            ar, ag, ab = colorsys.hsv_to_rgb(acc_h, cur_s, cur_v)
            pop_accent = (int(round(ar * 255)), int(round(ag * 255)), int(round(ab * 255)))
            ratio = _wcag_contrast(pop_accent, shadow_tint)
            if ratio >= 4.5:
                break
        if ratio < 4.5:
            # Deepen shadow_tint slightly to guarantee AA contrast
            sr, sg, sb = colorsys.hsv_to_rgb(sh_h, sh_s, max(0.04, sh_v * 0.55))
            shadow_tint = (int(round(sr * 255)), int(round(sg * 255)), int(round(sb * 255)))
            ratio = _wcag_contrast(pop_accent, shadow_tint)

    # Photo-harmonized serif headline ink (light ivory tinted by photo or deep shadow ink)
    mean_luma = float(luma.mean())
    is_dark = mean_luma < 128.0
    if is_dark:
        hr, hg, hb = colorsys.hsv_to_rgb(acc_h, 0.08, 0.97)
        headline_ink = (int(round(hr * 255)), int(round(hg * 255)), int(round(hb * 255)))
    else:
        headline_ink = shadow_tint

    return {
        "shadow_tint": shadow_tint,
        "mid_tint": mid_tint,
        "pop_accent": pop_accent,
        "headline_ink": headline_ink,
        "contrast_ratio": round(float(ratio), 2),
        "is_dark": is_dark,
        "hex": {
            "shadow_tint": _rgb_hex(shadow_tint),
            "mid_tint": _rgb_hex(mid_tint),
            "pop_accent": _rgb_hex(pop_accent),
            "headline_ink": _rgb_hex(headline_ink),
        },
    }


# ====================================================================== photographic grades
_VIG_CACHE: Dict[Tuple[int, int, float], np.ndarray] = {}


def _vignette_mask(W: int, H: int, strength: float) -> np.ndarray:
    key = (W, H, round(strength, 3))
    hit = _VIG_CACHE.get(key)
    if hit is not None:
        return hit
    if len(_VIG_CACHE) > 8:
        _VIG_CACHE.clear()
    xx = np.linspace(-1.0, 1.0, W, dtype=np.float32)[None, :]
    yy = np.linspace(-1.0, 1.0, H, dtype=np.float32)[:, None]
    r2 = xx * xx + yy * yy
    vig = np.clip(1.0 - strength * np.clip((r2 - 0.38) / 1.45, 0.0, 1.0), 0.35, 1.0)
    _VIG_CACHE[key] = vig[..., None]
    return _VIG_CACHE[key]


def _scurve(x: np.ndarray, amount: float = 0.25) -> np.ndarray:
    """Smooth filmic S-curve on [0, 1] float32 array."""
    s = x * x * (3.0 - 2.0 * x)
    return x * (1.0 - amount) + s * amount


def _desaturate_archival(rgb_f: np.ndarray, contrast: float = 1.18, warm: bool = True) -> np.ndarray:
    """Convert [0, 1] float32 RGB to rich warm silver-gelatin monochrome."""
    luma = 0.299 * rgb_f[..., 0] + 0.587 * rgb_f[..., 1] + 0.114 * rgb_f[..., 2]
    luma = np.clip((luma - 0.5) * contrast + 0.5, 0.0, 1.0)
    luma = _scurve(luma, 0.22)
    if warm:
        # Subtle warm ivory highlights + deep neutral charcoal shadows
        out = np.empty_like(rgb_f)
        out[..., 0] = np.clip(luma * 0.97 + 0.025 * luma * luma, 0.0, 1.0)
        out[..., 1] = np.clip(luma * 0.955 + 0.012 * luma * luma, 0.0, 1.0)
        out[..., 2] = np.clip(luma * 0.915, 0.0, 1.0)
        return out
    return np.repeat(luma[..., None], 3, axis=-1)


def _boost_saturation(rgb_f: np.ndarray, factor: float) -> np.ndarray:
    luma = (0.299 * rgb_f[..., 0] + 0.587 * rgb_f[..., 1] + 0.114 * rgb_f[..., 2])[..., None]
    return np.clip(luma + (rgb_f - luma) * factor, 0.0, 1.0)


def apply_grade(
    img: Union[Image.Image, np.ndarray],
    grade: str = "none",
    hero_mask: Optional[np.ndarray] = None,
    strength: float = 1.0,
    seed: int = 1,
) -> Union[Image.Image, np.ndarray]:
    """Apply broadcast photographic grade to a PIL Image or uint8 RGB/RGBA numpy array.

    Supported grades:
      - `none`: passthrough
      - `vox_cinema`: editorial S-curve + warm highlight / cool shadow split + subtle vignette
      - `archival_bw`: warm silver-gelatin B&W with subtle archival grain & vignette
      - `selective_color`: monochrome BG + vivid color hero (via `hero_mask` or chroma salience)
      - `sepia_map`: warm antique parchment / walnut sepia map tone
      - `noir_chiaroscuro`: deep chiaroscuro blacks, steel shadows, strong cinema vignette
    """
    gname = (grade or "none").lower().strip()
    st = clamp(float(strength), 0.0, 1.0)
    if gname in ("none", "off", "") or st <= 1e-3:
        return img

    is_pil = isinstance(img, Image.Image)
    orig_mode = img.mode if is_pil else None
    arr = np.asarray(img)
    has_alpha = arr.ndim == 3 and arr.shape[2] == 4
    alpha_ch = arr[..., 3:4] if has_alpha else None
    rgb_u8 = arr[..., :3] if arr.ndim == 3 else np.stack([arr, arr, arr], axis=-1)

    H, W = rgb_u8.shape[:2]
    x = rgb_u8.astype(np.float32) * (1.0 / 255.0)

    if gname == "vox_cinema":
        y = _scurve(x, 0.24)
        y = _boost_saturation(y, 1.09)
        # Split tone: cool slate in shadows, warm ivory-gold in highlights
        luma = (0.299 * y[..., 0] + 0.587 * y[..., 1] + 0.114 * y[..., 2])[..., None]
        sh_w = np.clip(1.0 - luma * 1.8, 0.0, 1.0)
        hi_w = np.clip((luma - 0.45) * 1.8, 0.0, 1.0)
        y[..., 0] += hi_w[..., 0] * 0.022 - sh_w[..., 0] * 0.012
        y[..., 1] += hi_w[..., 0] * 0.010
        y[..., 2] += sh_w[..., 0] * 0.024 - hi_w[..., 0] * 0.014
        y *= _vignette_mask(W, H, 0.16)
    elif gname == "archival_bw":
        y = _desaturate_archival(x, contrast=1.22, warm=True)
        # Subtle organic grain (deterministic from seed)
        rng = np.random.default_rng(int(seed) & 0xFFFFFFFF)
        gh, gw = max(1, H // 2), max(1, W // 2)
        grain = rng.normal(0.0, 0.012, (gh, gw)).astype(np.float32)
        if cv2 is not None:
            grain = cv2.resize(grain, (W, H), interpolation=cv2.INTER_NEAREST)
        else:
            grain = np.repeat(np.repeat(grain, 2, axis=0), 2, axis=1)[:H, :W]
        y = y + grain[..., None]
        y *= _vignette_mask(W, H, 0.24)
    elif gname == "selective_color":
        bw = _desaturate_archival(x, contrast=1.18, warm=True)
        vivid = _boost_saturation(_scurve(x, 0.18), 1.18)
        if hero_mask is not None:
            m = np.asarray(hero_mask, dtype=np.float32)
            if m.max() > 1.5:
                m = m * (1.0 / 255.0)
            if m.shape[:2] != (H, W):
                if cv2 is not None:
                    m = cv2.resize(m, (W, H), interpolation=cv2.INTER_LINEAR)
                else:
                    m_pil = Image.fromarray(np.clip(m * 255.0, 0, 255).astype(np.uint8))
                    m = np.asarray(m_pil.resize((W, H), Image.Resampling.BILINEAR), np.float32) / 255.0
            if m.ndim == 2:
                m = m[..., None]
            m = np.clip(m, 0.0, 1.0)
        else:
            # Smart chroma salience mask when no explicit hero_mask is provided
            cmax = x.max(axis=-1)
            cmin = x.min(axis=-1)
            sat = (cmax - cmin) / np.maximum(cmax, 1e-4)
            m = np.clip((sat - 0.28) / 0.26, 0.0, 1.0)[..., None]
        y = bw * (1.0 - m) + vivid * m
        y *= _vignette_mask(W, H, 0.14)
    elif gname == "sepia_map":
        luma = 0.30 * x[..., 0] + 0.59 * x[..., 1] + 0.11 * x[..., 2]
        luma = _scurve(np.clip(luma * 0.94 + 0.05, 0.0, 1.0), 0.18)
        # Warm parchment highlights, roasted walnut shadows
        y = np.empty_like(x)
        y[..., 0] = np.clip(luma * 1.04 + 0.045, 0.0, 1.0)
        y[..., 1] = np.clip(luma * 0.90 + 0.020, 0.0, 1.0)
        y[..., 2] = np.clip(luma * 0.69 + 0.005, 0.0, 1.0)
        y = y * 0.88 + x * 0.12
        y *= _vignette_mask(W, H, 0.26)
    elif gname == "noir_chiaroscuro":
        y = _scurve(x, 0.45)
        y = _boost_saturation(y, 0.58)
        # Crushed deep blacks + cold steel shadows + dramatic vignette
        y = np.clip((y - 0.06) * 1.12, 0.0, 1.0)
        luma = (0.299 * y[..., 0] + 0.587 * y[..., 1] + 0.114 * y[..., 2])[..., None]
        sh_w = np.clip(1.0 - luma * 1.7, 0.0, 1.0)
        y[..., 0] -= sh_w[..., 0] * 0.025
        y[..., 2] += sh_w[..., 0] * 0.038
        y *= _vignette_mask(W, H, 0.40)
    else:
        y = x

    if st < 0.999:
        y = x * (1.0 - st) + y * st

    out_rgb = np.clip(y * 255.0 + 0.5, 0.0, 255.0).astype(np.uint8)
    if has_alpha and alpha_ch is not None:
        out_arr = np.concatenate([out_rgb, alpha_ch], axis=-1)
    else:
        out_arr = out_rgb

    if is_pil:
        pil_out = Image.fromarray(out_arr)
        if orig_mode in ("RGB", "RGBA") and pil_out.mode != orig_mode:
            pil_out = pil_out.convert(orig_mode)
        return pil_out
    return out_arr


# ====================================================================== image & alpha helpers
def _default_find_image(name: str) -> Optional[str]:
    if not name:
        return None
    if os.path.isfile(name):
        return name
    for base in ("elements/cut", "elements/raw", "elements", "backgrounds", "."):
        for ext in ("", ".png", ".jpg", ".jpeg", ".webp"):
            p = os.path.join(base, name + ext)
            if os.path.isfile(p):
                return p
    return None


def _load_pil(
    src: Union[str, Path, Image.Image, np.ndarray],
    find_image: Callable[[str], Optional[str]],
    mode: str = "RGBA",
) -> Optional[Image.Image]:
    if isinstance(src, Image.Image):
        return src.convert(mode)
    if isinstance(src, np.ndarray):
        arr = src
        if arr.dtype != np.uint8:
            arr = np.clip(arr, 0, 255).astype(np.uint8)
        if arr.ndim == 2:
            return Image.fromarray(arr).convert(mode)
        if arr.shape[2] == 4:
            return Image.fromarray(arr).convert(mode)
        return Image.fromarray(arr[..., :3]).convert(mode)
    if isinstance(src, (str, Path)):
        s = str(src)
        p = s if os.path.isfile(s) else find_image(s)
        if p and os.path.isfile(p):
            return Image.open(p).convert(mode)
    return None


def _cover_fit(im: Image.Image, W: int, H: int) -> Image.Image:
    """Cover-crop image to exact (W, H) preserving aspect ratio without distortion."""
    if im.size == (W, H):
        return im
    ar = W / float(H)
    iw, ih = im.size
    if iw / float(ih) > ar:
        cw, ch = ih * ar, float(ih)
    else:
        cw, ch = float(iw), iw / ar
    cx0 = (iw - cw) * 0.5
    cy0 = (ih - ch) * 0.5
    return im.resize((W, H), Image.Resampling.LANCZOS, box=(cx0, cy0, cx0 + cw, cy0 + ch))


def _place_cutout_on_canvas(
    cut_im: Image.Image,
    W: int,
    H: int,
    scale: float = 0.88,
    offset: Tuple[float, float] = (0.0, 0.0),
) -> Image.Image:
    """Place a hero cutout onto a full (W, H) RGBA canvas.
    If its aspect matches (W, H) within 8% (registered full-canvas cutout), resize directly;
    otherwise fit cleanly inside (W, H) centered horizontally & slightly grounded.
    """
    cw, ch = cut_im.size
    target_ar = W / float(H)
    cut_ar = cw / float(max(1, ch))
    if abs(cut_ar - target_ar) / target_ar < 0.08 and abs(scale - 1.0) < 1e-3 and offset == (0.0, 0.0):
        return cut_im.resize((W, H), Image.Resampling.LANCZOS)
    if abs(cut_ar - target_ar) / target_ar < 0.08 and scale == 0.88 and offset == (0.0, 0.0):
        # Full-frame registered cutout (same aspect as source photo)
        return cut_im.resize((W, H), Image.Resampling.LANCZOS)

    k = min((W * scale) / float(max(1, cw)), (H * scale) / float(max(1, ch)))
    nw = max(1, int(round(cw * k)))
    nh = max(1, int(round(ch * k)))
    resized = cut_im.resize((nw, nh), Image.Resampling.LANCZOS)
    canvas = Image.new("RGBA", (W, H), (0, 0, 0, 0))
    ox, oy = offset
    ox_px = ox * W if abs(ox) <= 2.0 else ox
    oy_px = oy * H if abs(oy) <= 2.0 else oy
    px = int(round((W - nw) * 0.5 + ox_px))
    py = int(round((H - nh) * 0.5 + oy_px))
    canvas.alpha_composite(resized, (max(0, px), max(0, py)),
                           source=(max(0, -px), max(0, -py)))
    return canvas


def _clean_and_premultiply(rgba_u8: np.ndarray, alpha_thresh: int = 16) -> np.ndarray:
    """Zero faint matting dust (`alpha < alpha_thresh`) and premultiply RGB by alpha."""
    out = rgba_u8.copy()
    a = out[..., 3]
    if alpha_thresh > 0:
        a = np.where(a < alpha_thresh, np.uint8(0), a)
        out[..., 3] = a
    a16 = a.astype(np.uint16)[..., None]
    out[..., :3] = ((out[..., :3].astype(np.uint16) * a16 + 127) // 255).astype(np.uint8)
    return out


def _reflect_pad_rgb(rgb_u8: np.ndarray, pad_x: int, pad_y: int) -> np.ndarray:
    """Pad an opaque RGB array with BORDER_REFLECT_101 (cv2 or pure NumPy)."""
    if pad_x <= 0 and pad_y <= 0:
        return rgb_u8
    if cv2 is not None:
        return cv2.copyMakeBorder(
            rgb_u8, pad_y, pad_y, pad_x, pad_x, borderType=cv2.BORDER_REFLECT_101
        )
    # NumPy mode='reflect' matches OpenCV BORDER_REFLECT_101 (dcb|abcdefgh|gfe)
    h, w = rgb_u8.shape[:2]
    px = min(pad_x, max(0, w - 1))
    py = min(pad_y, max(0, h - 1))
    padded = np.pad(rgb_u8, ((py, py), (px, px), (0, 0)), mode="reflect")
    if pad_x > px or pad_y > py:
        padded = np.pad(
            padded,
            ((pad_y - py, pad_y - py), (pad_x - px, pad_x - px), (0, 0)),
            mode="edge",
        )
    return padded


def _gaussian_blur_arr(arr: np.ndarray, sigma: float) -> np.ndarray:
    """Fast Gaussian blur on RGB or premultiplied RGBA uint8 array (cv2 or PIL)."""
    if sigma <= 0.15:
        return arr
    if cv2 is not None:
        ksize = int(round(sigma * 3.0)) * 2 + 1
        ksize = max(3, min(ksize, 151))
        return cv2.GaussianBlur(arr, (ksize, ksize), sigmaX=sigma, sigmaY=sigma, borderType=cv2.BORDER_REPLICATE)
    pil = Image.fromarray(arr).filter(ImageFilter.GaussianBlur(radius=float(sigma)))
    return np.asarray(pil, dtype=np.uint8)


def _resize_arr(arr: np.ndarray, tw: int, th: int) -> np.ndarray:
    tw = max(1, int(tw))
    th = max(1, int(th))
    if arr.shape[1] == tw and arr.shape[0] == th:
        return arr
    if cv2 is not None:
        interp = cv2.INTER_AREA if (tw < arr.shape[1] or th < arr.shape[0]) else cv2.INTER_LINEAR
        return cv2.resize(arr, (tw, th), interpolation=interp)
    pil = Image.fromarray(arr).resize((tw, th), Image.Resampling.BILINEAR)
    return np.asarray(pil, dtype=np.uint8)


def _make_safe_rgba_canvas(W: int, H: int) -> Image.Image:
    """Create a real PIL RGBA Image whose `.paste(im, box, mask)` performs true Porter-Duff
    `alpha_composite` when compositing an RGBA sprite onto transparency (fixing PIL's
    `RGBA.paste` alpha-squaring bug when `render.py` Items call `cv.paste(sp, pos, sp)`),
    while remaining 100% compatible with `ImageDraw.Draw(cv)`.
    """
    cv = Image.new("RGBA", (W, H), (0, 0, 0, 0))
    _orig_paste = Image.Image.paste
    _orig_comp = Image.Image.alpha_composite

    def _safe_paste(im: Any, box: Any = None, mask: Any = None) -> None:
        if (
            isinstance(im, Image.Image)
            and im.mode == "RGBA"
            and mask is not None
            and (mask is im or (isinstance(mask, Image.Image) and mask.size == im.size and mask.mode == "RGBA"))
        ):
            if box is None:
                px, py = 0, 0
            elif isinstance(box, (tuple, list)):
                px, py = int(box[0]), int(box[1])
            else:
                _orig_paste(cv, im, box, mask)
                return
            sw, sh = im.size
            # Clip source & destination cleanly so negative/overhang coordinates never raise
            sx0 = max(0, -px)
            sy0 = max(0, -py)
            dx0 = max(0, px)
            dy0 = max(0, py)
            cw = min(sw - sx0, W - dx0)
            ch = min(sh - sy0, H - dy0)
            if cw <= 0 or ch <= 0:
                return
            if sx0 == 0 and sy0 == 0 and cw == sw and ch == sh:
                _orig_comp(cv, im, (dx0, dy0))
            else:
                _orig_comp(cv, im.crop((sx0, sy0, sx0 + cw, sy0 + ch)), (dx0, dy0))
            return
        _orig_paste(cv, im, box, mask)

    cv.paste = _safe_paste  # type: ignore[method-assign]
    return cv


# ====================================================================== inpainting & auto-split
def _dilate_mask_u8(mask_u8: np.ndarray, radius: int) -> np.ndarray:
    r = max(1, int(radius))
    if cv2 is not None:
        k = r * 2 + 1
        kernel = cv2.getStructuringElement(cv2.MORPH_ELLIPSE, (k, k))
        return cv2.dilate(mask_u8, kernel, iterations=1)
    # Pure PIL MaxFilter dilation (works on any odd kernel size)
    pil = Image.fromarray(mask_u8)
    step = min(11, r * 2 + 1)
    if step % 2 == 0:
        step += 1
    iters = max(1, int(math.ceil(r / max(1.0, (step - 1) * 0.5))))
    for _ in range(iters):
        pil = pil.filter(ImageFilter.MaxFilter(size=step))
    return np.asarray(pil, dtype=np.uint8)


def _pil_harmonic_inpaint(rgb_u8: np.ndarray, mask_u8: np.ndarray) -> np.ndarray:
    """Pure-PIL + NumPy multi-scale normalized-convolution harmonic inpaint fallback (no cv2).
    Smoothly fills arbitrary hole sizes with zero hard boundary seams.
    """
    H, W = rgb_u8.shape[:2]
    m = (mask_u8 > 16)
    if not np.any(m):
        return rgb_u8.copy()

    # Run fill on half-res for large plates so mobile stays fast
    scale_down = 2 if max(W, H) > 960 else 1
    if scale_down > 1:
        ww, hh = max(16, W // scale_down), max(16, H // scale_down)
        rgb_w = np.asarray(
            Image.fromarray(rgb_u8).resize((ww, hh), Image.Resampling.BILINEAR),
            dtype=np.float32,
        )
        m_w = np.asarray(
            Image.fromarray(mask_u8).resize((ww, hh), Image.Resampling.NEAREST),
            dtype=np.uint8,
        ) > 16
    else:
        ww, hh = W, H
        rgb_w = rgb_u8.astype(np.float32)
        m_w = m

    valid = (~m_w).astype(np.float32)
    mean_col = rgb_w[~m_w].mean(axis=0) if np.any(~m_w) else np.array([128.0, 128.0, 128.0], np.float32)

    # Step 1: Normalized convolution seed so every masked pixel starts from true boundary colors
    seed_rad = max(12.0, min(ww, hh) * 0.08)
    v_img = Image.fromarray(np.clip(valid * 255.0, 0, 255).astype(np.uint8))
    v_blur = np.asarray(v_img.filter(ImageFilter.GaussianBlur(seed_rad)), dtype=np.float32) / 255.0
    c_img = Image.fromarray(np.clip(rgb_w * valid[..., None], 0, 255).astype(np.uint8))
    c_blur = np.asarray(c_img.filter(ImageFilter.GaussianBlur(seed_rad)), dtype=np.float32)
    est = np.where(
        v_blur[..., None] > 0.01,
        c_blur / np.maximum(v_blur[..., None], 1e-3),
        mean_col[None, None, :],
    )
    work = np.where(m_w[..., None], np.clip(est, 0.0, 255.0), rgb_w)

    # Step 2: Multi-scale Dirichlet harmonic relaxation (strictly preserves [min, max] luminance)
    for rad in (16.0, 10.0, 6.0, 3.0, 1.5):
        c_img = Image.fromarray(np.clip(work + 0.5, 0, 255).astype(np.uint8))
        c_blur = np.asarray(c_img.filter(ImageFilter.GaussianBlur(rad)), dtype=np.float32)
        work = np.where(m_w[..., None], c_blur, rgb_w)

    filled_u8 = np.clip(work + 0.5, 0, 255).astype(np.uint8)
    if scale_down > 1:
        filled_u8 = np.asarray(
            Image.fromarray(filled_u8).resize((W, H), Image.Resampling.BILINEAR),
            dtype=np.uint8,
        )

    # Feathered merge strictly over masked pixels
    soft_m = np.asarray(
        Image.fromarray(mask_u8).filter(ImageFilter.GaussianBlur(2.0)),
        dtype=np.float32,
    )[..., None] / 255.0
    soft_m = np.where(m[..., None], np.maximum(soft_m, 0.85), soft_m * 0.5)
    out = rgb_u8.astype(np.float32) * (1.0 - soft_m) + filled_u8.astype(np.float32) * soft_m
    return np.clip(out + 0.5, 0, 255).astype(np.uint8)


def inpaint_behind_cutout(
    bg_rgb: np.ndarray,
    cutout_alpha_u8: np.ndarray,
    dilate_px: int = 12,
    inpaint_radius: int = 9,
) -> np.ndarray:
    """Fill behind a foreground/hero cutout ONCE using `cv2.inpaint(..., INPAINT_TELEA)`
    (with smooth pure-PIL harmonic inpaint fallback when `cv2` is unavailable).
    """
    H, W = bg_rgb.shape[:2]
    raw_mask = np.where(cutout_alpha_u8 > 16, np.uint8(255), np.uint8(0))
    if not np.any(raw_mask):
        return bg_rgb.copy()
    mask = _dilate_mask_u8(raw_mask, max(3, int(dilate_px)))

    if cv2 is None:
        return _pil_harmonic_inpaint(bg_rgb, mask)

    # Half-res Telea for >960px plates: ~8x faster and cleaner across broad hero regions,
    # while preserving unmasked background pixels at 100% original resolution.
    if max(W, H) > 960:
        ww, hh = max(32, W // 2), max(32, H // 2)
        bg_s = cv2.resize(bg_rgb, (ww, hh), interpolation=cv2.INTER_AREA)
        m_s = cv2.resize(mask, (ww, hh), interpolation=cv2.INTER_NEAREST)
        inp_s = cv2.inpaint(bg_s, m_s, max(3, inpaint_radius // 2), cv2.INPAINT_TELEA)
        inp = cv2.resize(inp_s, (W, H), interpolation=cv2.INTER_LINEAR)
    else:
        inp = cv2.inpaint(bg_rgb, mask, max(3, int(inpaint_radius)), cv2.INPAINT_TELEA)

    feather = cv2.GaussianBlur(mask.astype(np.float32) * (1.0 / 255.0), (5, 5), 1.4)[..., None]
    out = bg_rgb.astype(np.float32) * (1.0 - feather) + inp.astype(np.float32) * feather
    return np.clip(out + 0.5, 0, 255).astype(np.uint8)


def auto_split_layers(
    src_rgb: np.ndarray,
    depth_f32: Optional[np.ndarray] = None,
    S: float = 1.0,
) -> List[Dict[str, Any]]:
    """Convert a single flat photo into a 3-plane 2.5D layer stack.
    - If `depth_f32` (H, W) in [0, 1] (`1.0` = closest FG, `0.0` = furthest BG) is supplied:
      3-band quantile depth slice + dilation inpaint behind FG & MG so camera shifts never leave cracks.
    - Otherwise (zero-dependency flat photo):
      smart 3-band horizon/foreground split (`fg` lower 32% feathered, `mid` center band,
      `bg` full horizon/sky base).
    """
    H, W = src_rgb.shape[:2]
    dil = max(6, int(round(10 * S)))
    rad = max(5, int(round(8 * S)))

    if depth_f32 is not None:
        d = depth_f32.astype(np.float32)
        if d.shape[:2] != (H, W):
            d = _resize_arr(np.clip(d * 255.0, 0, 255).astype(np.uint8), W, H).astype(np.float32) / 255.0
        q_bg = float(np.percentile(d, 38))
        q_fg = float(np.percentile(d, 72))
        if q_fg - q_bg < 0.08:
            q_bg, q_fg = 0.35, 0.68

        # Soft feathered band alpha masks
        feather_w = max(0.04, (q_fg - q_bg) * 0.16)
        fg_a = np.clip((d - (q_fg - feather_w)) / (2.0 * feather_w), 0.0, 1.0)
        mid_a = np.clip((d - (q_bg - feather_w)) / (2.0 * feather_w), 0.0, 1.0) * (1.0 - fg_a * 0.35)
        fg_a_u8 = _gaussian_blur_arr((fg_a * 255.0).astype(np.uint8), max(1.0, 1.8 * S))
        mid_a_u8 = _gaussian_blur_arr((mid_a * 255.0).astype(np.uint8), max(1.0, 2.0 * S))

        # Inpaint FG+MG out of BG, and FG out of MG so edges never duplicate or tear
        occ_bg = np.maximum(fg_a_u8, mid_a_u8)
        bg_clean = inpaint_behind_cutout(src_rgb, occ_bg, dilate_px=dil, inpaint_radius=rad)
        mid_clean = inpaint_behind_cutout(src_rgb, fg_a_u8, dilate_px=max(4, dil // 2), inpaint_radius=max(4, rad // 2))

        mid_rgba = np.dstack([mid_clean, mid_a_u8])
        fg_rgba = np.dstack([src_rgb, fg_a_u8])
        return [
            {"rgb": bg_clean, "z": 1.0, "is_bg": True, "hero": False, "bw": False},
            {"rgba": mid_rgba, "z": 0.50, "is_bg": False, "hero": True, "bw": False},
            {"rgba": fg_rgba, "z": 0.12, "is_bg": False, "hero": False, "bw": False},
        ]

    # Zero-dependency smart 3-band horizon / foreground split
    yy = np.linspace(0.0, 1.0, H, dtype=np.float32)[:, None]

    # Foreground: lower 32% (y >= 0.68) with smooth cosine feather over 12% height
    fg_u = np.clip((yy - 0.64) / 0.12, 0.0, 1.0)
    fg_alpha = (fg_u * fg_u * (3.0 - 2.0 * fg_u))
    fg_a_u8 = np.broadcast_to((fg_alpha * 255.0).astype(np.uint8), (H, W)).copy()

    # Midground: center band y in [0.28, 0.78] with soft top/bottom feathers
    mid_top = np.clip((yy - 0.24) / 0.14, 0.0, 1.0)
    mid_bot = np.clip((0.82 - yy) / 0.14, 0.0, 1.0)
    mid_alpha = (mid_top * mid_top * (3.0 - 2.0 * mid_top)) * (mid_bot * mid_bot * (3.0 - 2.0 * mid_bot))
    mid_a_u8 = np.broadcast_to((mid_alpha * 255.0).astype(np.uint8), (H, W)).copy()

    return [
        {"rgb": src_rgb.copy(), "z": 1.0, "is_bg": True, "hero": False, "bw": False},
        {"rgba": np.dstack([src_rgb, mid_a_u8]), "z": 0.52, "is_bg": False, "hero": True, "bw": False},
        {"rgba": np.dstack([src_rgb, fg_a_u8]), "z": 0.16, "is_bg": False, "hero": False, "bw": False},
    ]


# ====================================================================== 3D pinhole projection
def _rot_matrix(yaw_deg: float, pitch_deg: float, roll_deg: float) -> np.ndarray:
    """World-to-camera 3x3 rotation matrix R = Rz(roll) @ Rx(pitch) @ Ry(yaw)."""
    ry = math.radians(yaw_deg)
    rx = math.radians(pitch_deg)
    rz = math.radians(roll_deg)

    cy, sy = math.cos(ry), math.sin(ry)
    cx, sx = math.cos(rx), math.sin(rx)
    cz, sz = math.cos(rz), math.sin(rz)

    R_y = np.array([[cy, 0.0, -sy], [0.0, 1.0, 0.0], [sy, 0.0, cy]], dtype=np.float64)
    R_x = np.array([[1.0, 0.0, 0.0], [0.0, cx, -sx], [0.0, sx, cx]], dtype=np.float64)
    R_z = np.array([[cz, sz, 0.0], [-sz, cz, 0.0], [0.0, 0.0, 1.0]], dtype=np.float64)
    return R_z @ R_x @ R_y


def compute_plane_homography(
    W: int,
    H: int,
    src_w: int,
    src_h: int,
    z: float,
    pose: Dict[str, Any],
    focal_mm: float = 50.0,
    depth_span_mult: float = 1.35,
    hero_z: float = 0.5,
    layer_scale: float = 1.0,
    offset_px: Tuple[float, float] = (0.0, 0.0),
    src_scale_xy: Tuple[float, float] = (1.0, 1.0),
    shake: Tuple[float, float] = (0.0, 0.0),
) -> Tuple[bool, np.ndarray]:
    """Compute exact 3D pinhole projection from layer source pixels to output screen pixels.

    Returns `(is_affine, M)`:
      - When `pitch == yaw == roll == 0`: returns `(True, M_2x3)` for the exact 2x3 affine fast-path.
      - Otherwise: returns `(False, H_3x3)` via `H_plane = K @ [r1, r2, t_vec] @ T_center`.

    Scale invariant guarantee:
      `f_px = (focal_mm / 36.0) * max(W, H)`, `D_0 = f_px`, `depth_span = depth_span_mult * f_px`,
      `Z_i = z * depth_span`, `D_i = D_0 + Z_i`, `S_i = D_i / D_0`.
      At identity pose (`tx=ty=tz=yaw=pitch=roll=0, fov_scale=1, layer_scale=1, offset=(0,0)`),
      every depth `z in [0, 1]` projects 100% pixel-identically!
    """
    f_px = (float(focal_mm) / 36.0) * float(max(W, H))
    D_0 = f_px
    depth_span = float(depth_span_mult) * f_px
    Z_i = float(z) * depth_span
    D_i = D_0 + Z_i
    S_i = D_i / D_0

    cx = W * 0.5 + float(shake[0])
    cy = H * 0.5 + float(shake[1])
    cx_s = src_w * 0.5
    cy_s = src_h * 0.5

    sx_src, sy_src = float(src_scale_xy[0]), float(src_scale_xy[1])
    s_x = S_i * float(layer_scale) * sx_src
    s_y = S_i * float(layer_scale) * sy_src
    ox_px, oy_px = float(offset_px[0]), float(offset_px[1])

    tx = float(pose.get("tx", 0.0)) * f_px
    ty = float(pose.get("ty", 0.0)) * f_px
    tz = float(pose.get("tz", 0.0)) * f_px
    yaw = float(pose.get("yaw", 0.0))
    pitch = float(pose.get("pitch", 0.0))
    roll = float(pose.get("roll", 0.0))
    fov_scale = max(0.25, float(pose.get("fov_scale", 1.0)))
    orbit_hero = bool(pose.get("orbit_hero", False))
    f_eff = f_px * fov_scale

    # Fast exact 2x3 affine path when rotation is zero
    if abs(yaw) < 1e-6 and abs(pitch) < 1e-6 and abs(roll) < 1e-6:
        denom = max(0.08 * f_px, D_i - tz)
        a_x = (f_eff * s_x) / denom
        a_y = (f_eff * s_y) / denom
        b_x = cx + f_eff * ((ox_px * S_i - tx) / denom) - cx_s * a_x
        b_y = cy + f_eff * ((oy_px * S_i - ty) / denom) - cy_s * a_y
        M = np.array([[a_x, 0.0, b_x], [0.0, a_y, b_y]], dtype=np.float64)
        return True, M

    # Full 3x3 projective homography: H_plane = K @ [r1, r2, t_vec] @ T_center
    R = _rot_matrix(yaw, pitch, roll)
    if orbit_hero:
        D_hero = D_0 + float(hero_z) * depth_span
        dist = max(0.15 * f_px, D_hero - tz)
        pivot = np.array([0.0, 0.0, D_hero], dtype=np.float64)
        C = pivot - R.T @ np.array([0.0, 0.0, dist], dtype=np.float64) + np.array([tx, ty, 0.0], dtype=np.float64)
    else:
        C = np.array([tx, ty, tz], dtype=np.float64)

    r1 = R[:, 0]
    r2 = R[:, 1]
    t_vec = R @ (np.array([0.0, 0.0, D_i], dtype=np.float64) - C)
    if t_vec[2] < 0.08 * f_px:
        t_vec[2] = 0.08 * f_px

    RT_plane = np.column_stack([r1, r2, t_vec])  # 3x3
    K = np.array([[f_eff, 0.0, cx], [0.0, f_eff, cy], [0.0, 0.0, 1.0]], dtype=np.float64)
    T_center = np.array(
        [
            [s_x, 0.0, -cx_s * s_x + ox_px * S_i],
            [0.0, s_y, -cy_s * s_y + oy_px * S_i],
            [0.0, 0.0, 1.0],
        ],
        dtype=np.float64,
    )
    H_plane = K @ RT_plane @ T_center
    if abs(H_plane[2, 2]) > 1e-12:
        H_plane = H_plane / H_plane[2, 2]
    return False, H_plane


def _numpy_reflect_sample(arr: np.ndarray, mx: np.ndarray, my: np.ndarray) -> np.ndarray:
    """Pure-NumPy bilinear sampler with BORDER_REFLECT_101 boundary handling (PIL fallback)."""
    H_s, W_s = arr.shape[:2]
    # Exact reflect-101 index folding: period = 2*(N-1)
    def _fold(coords: np.ndarray, limit: int) -> np.ndarray:
        if limit <= 1:
            return np.zeros_like(coords)
        per = 2.0 * (limit - 1)
        c = np.mod(np.abs(coords), per)
        return np.where(c >= limit, per - c, c)

    fx = _fold(mx, W_s)
    fy = _fold(my, H_s)
    x0 = np.floor(fx).astype(np.int32)
    y0 = np.floor(fy).astype(np.int32)
    x1 = np.minimum(x0 + 1, W_s - 1)
    y1 = np.minimum(y0 + 1, H_s - 1)
    wx = (fx - x0).astype(np.float32)
    wy = (fy - y0).astype(np.float32)

    if arr.ndim == 3:
        wx = wx[..., None]
        wy = wy[..., None]
    c00 = arr[y0, x0].astype(np.float32)
    c10 = arr[y0, x1].astype(np.float32)
    c01 = arr[y1, x0].astype(np.float32)
    c11 = arr[y1, x1].astype(np.float32)
    top = c00 * (1.0 - wx) + c10 * wx
    bot = c01 * (1.0 - wx) + c11 * wx
    out = top * (1.0 - wy) + bot * wy
    if arr.dtype == np.uint8:
        return np.clip(out + 0.5, 0.0, 255.0).astype(np.uint8)
    return out.astype(arr.dtype)


def warp_plane(
    arr: np.ndarray,
    is_affine: bool,
    M: np.ndarray,
    W: int,
    H: int,
    reflect_border: bool = False,
    force_pil: bool = False,
) -> np.ndarray:
    """Warp an RGB or premultiplied RGBA plane using OpenCV fast-path or graceful pure-PIL fallback."""
    if cv2 is not None and not force_pil:
        bmode = cv2.BORDER_REFLECT_101 if reflect_border else cv2.BORDER_CONSTANT
        bval = (0, 0, 0, 0) if (arr.ndim == 3 and arr.shape[2] == 4) else (0, 0, 0)
        if is_affine:
            return cv2.warpAffine(
                arr,
                M.astype(np.float32),
                (W, H),
                flags=cv2.INTER_LINEAR,
                borderMode=bmode,
                borderValue=bval,
            )
        return cv2.warpPerspective(
            arr,
            M.astype(np.float64),
            (W, H),
            flags=cv2.INTER_LINEAR,
            borderMode=bmode,
            borderValue=bval,
        )

    # Pure-PIL fallback
    H_s, W_s = arr.shape[:2]
    if is_affine:
        M3 = np.vstack([M, [0.0, 0.0, 1.0]])
    else:
        M3 = M
    M_inv = np.linalg.inv(M3)
    if abs(M_inv[2, 2]) > 1e-12:
        M_inv = M_inv / M_inv[2, 2]

    # Check if reflect_border needs out-of-bounds reflection in pure-PIL mode
    if reflect_border:
        corners = np.array([[0, 0, 1], [W - 1, 0, 1], [0, H - 1, 1], [W - 1, H - 1, 1]], dtype=np.float64).T
        src_c = M_inv @ corners
        src_c = src_c[:2] / np.maximum(src_c[2:3], 1e-9)
        oob = (
            float(src_c[0].min()) < 0.0
            or float(src_c[0].max()) > (W_s - 1.0)
            or float(src_c[1].min()) < 0.0
            or float(src_c[1].max()) > (H_s - 1.0)
        )
        if oob:
            yy, xx = np.mgrid[0:H, 0:W].astype(np.float64)
            denom = M_inv[2, 0] * xx + M_inv[2, 1] * yy + M_inv[2, 2]
            denom = np.where(np.abs(denom) < 1e-9, 1e-9, denom)
            mx = (M_inv[0, 0] * xx + M_inv[0, 1] * yy + M_inv[0, 2]) / denom
            my = (M_inv[1, 0] * xx + M_inv[1, 1] * yy + M_inv[1, 2]) / denom
            return _numpy_reflect_sample(arr, mx, my)

    pil = Image.fromarray(arr)
    if is_affine:
        data6 = (
            float(M_inv[0, 0]), float(M_inv[0, 1]), float(M_inv[0, 2]),
            float(M_inv[1, 0]), float(M_inv[1, 1]), float(M_inv[1, 2]),
        )
        warped = pil.transform((W, H), Image.Transform.AFFINE, data6, resample=Image.Resampling.BILINEAR)
    else:
        data8 = (
            float(M_inv[0, 0]), float(M_inv[0, 1]), float(M_inv[0, 2]),
            float(M_inv[1, 0]), float(M_inv[1, 1]), float(M_inv[1, 2]),
            float(M_inv[2, 0]), float(M_inv[2, 1]),
        )
        warped = pil.transform((W, H), Image.Transform.PERSPECTIVE, data8, resample=Image.Resampling.BILINEAR)
    return np.asarray(warped, dtype=np.uint8)


# ====================================================================== DoF mip-pyramid & grad_blur
_GRAD_BLUR_MASK_CACHE: Dict[Tuple[int, str, float], np.ndarray] = {}


def _grad_blur_mask(H: int, side: str = "bottom", frac: float = 0.35) -> np.ndarray:
    """Return vertical tilt-shift bokeh mask of shape (H, 1, 1) float32 in [0, 1].
    For `side == "bottom"`, stays 0.0 across upper 65% (horizon rim crisp) and smoothly
    ramps 0 -> 1 across the bottom 35%.
    """
    key = (H, side, round(float(frac), 3))
    hit = _GRAD_BLUR_MASK_CACHE.get(key)
    if hit is not None:
        return hit
    if len(_GRAD_BLUR_MASK_CACHE) > 16:
        _GRAD_BLUR_MASK_CACHE.clear()
    yy = np.linspace(0.0, 1.0, H, dtype=np.float32)
    f = clamp(float(frac), 0.05, 0.85)
    if side == "top":
        u = np.clip((f - yy) / f, 0.0, 1.0)
        m = u * u * (3.0 - 2.0 * u)
    elif side == "edges":
        u_b = np.clip((yy - (1.0 - f)) / f, 0.0, 1.0)
        u_t = np.clip((f * 0.65 - yy) / max(0.05, f * 0.65), 0.0, 1.0)
        m = np.maximum(u_b * u_b * (3.0 - 2.0 * u_b), u_t * u_t * (3.0 - 2.0 * u_t))
    else:  # "bottom"
        start = 1.0 - f
        u = np.clip((yy - start) / f, 0.0, 1.0)
        m = u * u * (3.0 - 2.0 * u)
    out = m[:, None, None].astype(np.float32)
    _GRAD_BLUR_MASK_CACHE[key] = out
    return out


class _DoFMipPyramid:
    """O(1) 4-level bokeh mip-pyramid built lazily per layer:
    Level 0: sigma = 0.0      (1x full res)
    Level 1: sigma = 2.5 * S  (1/2 res, 1/4 RAM)
    Level 2: sigma = 6.0 * S  (1/4 res, 1/16 RAM)
    Level 3: sigma = 12.0 * S (1/4 res, 1/16 RAM)
    Total overhead across levels 1..3 is ~3 MB at 1080p and <2 ms/frame warp+blend!
    """

    def __init__(self, base_arr: np.ndarray, S: float) -> None:
        self.base = base_arr
        self.S = max(0.25, float(S))
        self.sigmas = (0.0, 2.5 * self.S, 6.0 * self.S, 12.0 * self.S)
        # Each level stores (arr, scale_x_to_base, scale_y_to_base)
        self.levels: Optional[List[Tuple[np.ndarray, float, float]]] = None

    def _ensure_levels(self) -> List[Tuple[np.ndarray, float, float]]:
        if self.levels is not None:
            return self.levels
        H, W = self.base.shape[:2]
        w2, h2 = max(16, W // 2), max(16, H // 2)
        w4, h4 = max(16, W // 4), max(16, H // 4)

        l1_small = _resize_arr(self.base, w2, h2)
        l1 = _gaussian_blur_arr(l1_small, max(0.6, self.sigmas[1] * 0.5))

        l2_small = _resize_arr(l1_small, w4, h4)
        l2 = _gaussian_blur_arr(l2_small, max(0.8, self.sigmas[2] * 0.25))
        l3 = _gaussian_blur_arr(l2_small, max(1.5, self.sigmas[3] * 0.25))

        self.levels = [
            (self.base, 1.0, 1.0),
            (l1, W / float(w2), H / float(h2)),
            (l2, W / float(w4), H / float(h4)),
            (l3, W / float(w4), H / float(h4)),
        ]
        return self.levels

    def bracket(self, sigma: float) -> Tuple[Tuple[np.ndarray, float, float], Optional[Tuple[np.ndarray, float, float]], float]:
        """Return `(lvl_lo, lvl_hi_or_None, weight)` bracketing `sigma`."""
        sig = max(0.0, float(sigma))
        if sig <= 0.08:
            return (self.base, 1.0, 1.0), None, 0.0
        lvls = self._ensure_levels()
        s = self.sigmas
        if sig >= s[3]:
            return lvls[3], None, 0.0
        for k in range(3):
            if s[k] <= sig <= s[k + 1]:
                w = (sig - s[k]) / max(1e-6, s[k + 1] - s[k])
                if w <= 0.02:
                    return lvls[k], None, 0.0
                if w >= 0.98:
                    return lvls[k + 1], None, 0.0
                return lvls[k], lvls[k + 1], float(w)
        return lvls[3], None, 0.0

    def release(self) -> None:
        self.levels = None
        self.base = np.empty((0, 0, 3), dtype=np.uint8)


# ====================================================================== velocity motion blur & print_to_full
def apply_velocity_motion_blur(
    frame_rgb: np.ndarray,
    vel_tx: float,
    vel_ty: float,
    vel_tz: float,
    W: int,
    H: int,
    gain: float = 0.75,
) -> np.ndarray:
    """Fast multi-tap shutter motion blur during rapid camera bursts (`punch_in_blur`,
    `speed_dolly_in`, `print_to_full`). Automatically skips when velocity is gentle.
    """
    if gain <= 1e-3:
        return frame_rgb
    # Convert per-frame pose delta into screen-pixel blur span
    dx = vel_tx * W * 0.55 * gain
    dy = vel_ty * H * 0.55 * gain
    dz = vel_tz * 0.45 * gain
    trans_mag = math.hypot(dx, dy)
    zoom_mag = abs(dz)
    if trans_mag < 1.8 and zoom_mag < 0.0045:
        return frame_rgb

    # Cap max shutter blur so frame remains legible
    if trans_mag > 22.0:
        s = 22.0 / trans_mag
        dx, dy = dx * s, dy * s
    dz = clamp(dz, -0.045, 0.045)

    taps = (-0.5, -0.25, 0.0, 0.25, 0.5)
    weights = (0.14, 0.22, 0.28, 0.22, 0.14)
    acc = np.zeros((H, W, 3), dtype=np.float32)
    cx, cy = W * 0.5, H * 0.5

    for k, w in zip(taps, weights):
        if abs(k) < 1e-6:
            acc += frame_rgb.astype(np.float32) * w
            continue
        sc = 1.0 + dz * k
        sx = dx * k
        sy = dy * k
        M = np.array([[sc, 0.0, cx * (1.0 - sc) + sx], [0.0, sc, cy * (1.0 - sc) + sy]], dtype=np.float64)
        sample = warp_plane(frame_rgb, True, M, W, H, reflect_border=True)
        acc += sample.astype(np.float32) * w

    return np.clip(acc + 0.5, 0.0, 255.0).astype(np.uint8)


def _procedural_desk_paper(kind: str, W: int, H: int, look: Optional[Dict[str, Any]] = None) -> np.ndarray:
    """Generate a tactile desk/paper background (`kraft`, `paper`, `crumple`, `dark`, `mat`)."""
    lk = dict(look or {})
    if kit is not None and hasattr(kit, "procedural_bg") and kit.is_proc_bg(kind):
        try:
            lk.setdefault("bg", (204, 182, 150))
            lk.setdefault("paper", True)
            return np.asarray(kit.procedural_bg(kind, W, H, lk).convert("RGB"), dtype=np.uint8)
        except Exception:
            pass

    # Standalone procedural kraft/paper desk fallback
    rng = np.random.default_rng(zlib.crc32(f"desk_{kind}_{W}x{H}".encode()))
    palettes = {
        "kraft": np.array([196.0, 168.0, 130.0], np.float32),
        "paper": np.array([242.0, 235.0, 222.0], np.float32),
        "crumple": np.array([236.0, 232.0, 224.0], np.float32),
        "dark": np.array([24.0, 24.0, 28.0], np.float32),
        "mat": np.array([38.0, 74.0, 62.0], np.float32),
    }
    base = palettes.get(kind, palettes["kraft"])
    xx = np.linspace(-1.0, 1.0, W, dtype=np.float32)[None, :]
    yy = np.linspace(-1.0, 1.0, H, dtype=np.float32)[:, None]
    r2 = xx * xx + yy * yy
    vig = np.clip(1.04 - 0.16 * r2, 0.72, 1.06)[..., None]
    gh, gw = max(4, H // 4), max(4, W // 4)
    fib = rng.normal(0.0, 5.5, (gh, gw)).astype(np.float32)
    if cv2 is not None:
        fib = cv2.resize(fib, (W, H), interpolation=cv2.INTER_LINEAR)
    else:
        fib = np.asarray(
            Image.fromarray(np.clip(fib + 128.0, 0, 255).astype(np.uint8)).resize((W, H), Image.Resampling.BILINEAR),
            dtype=np.float32,
        ) - 128.0
    img = base[None, None, :] * vig + fib[..., None]
    return np.clip(img, 0.0, 255.0).astype(np.uint8)


def _compose_print_to_full(
    scene_rgb: np.ndarray,
    desk_rgb: np.ndarray,
    p: float,
    S: float,
    tilt_deg: float = -2.6,
    scale_from: float = 0.64,
) -> np.ndarray:
    """Smoothly transition a tilted photographic paper print on a desk into full-bleed 2.5D."""
    H, W = scene_rgb.shape[:2]
    e = ease_in_out_cubic(clamp(p, 0.0, 1.0))
    if e >= 0.999:
        return scene_rgb

    scale = float(scale_from) + (1.0 - float(scale_from)) * e
    angle = float(tilt_deg) * (1.0 - e)
    border = max(0, int(round(22.0 * S * ((1.0 - e) ** 1.35))))
    shadow_alpha = 0.34 * (1.0 - e)

    # Build framed print RGBA with ivory photographic margin
    if border > 0:
        pw, ph = W + border * 2, H + border * 2
        card = np.empty((ph, pw, 4), dtype=np.uint8)
        card[..., 0] = 249
        card[..., 1] = 246
        card[..., 2] = 238
        card[..., 3] = 255
        card[border:border + H, border:border + W, :3] = scene_rgb
    else:
        pw, ph = W, H
        card = np.dstack([scene_rgb, np.full((H, W), 255, dtype=np.uint8)])

    # Scale factor maps original inner photo WxH to scale * (W x H), so when e -> 1
    # card matches full screen (W x H) seamlessly.
    rad = math.radians(angle)
    ca, sa = math.cos(rad) * scale, math.sin(rad) * scale
    cx_s, cy_s = pw * 0.5, ph * 0.5
    cx_d, cy_d = W * 0.5, H * 0.5
    M = np.array(
        [
            [ca, -sa, cx_d - ca * cx_s + sa * cy_s],
            [sa, ca, cy_d - sa * cx_s - ca * cy_s],
        ],
        dtype=np.float64,
    )

    warped_card = warp_plane(card, True, M, W, H, reflect_border=False)
    a_card = warped_card[..., 3].astype(np.float32) * (1.0 / 255.0)

    out = desk_rgb.astype(np.float32)
    # Soft two-tier warm drop shadow under the print (computed at half-res, zero clipped edges)
    if shadow_alpha > 0.01:
        dy_sh = max(2, int(round(14.0 * S * (1.0 - e))))
        dx_sh = max(1, int(round(5.0 * S * (1.0 - e))))
        sh_src = np.zeros((H, W), dtype=np.uint8)
        y_end = H - dy_sh
        x_end = W - dx_sh
        if y_end > 0 and x_end > 0:
            sh_src[dy_sh:H, dx_sh:W] = warped_card[:y_end, :x_end, 3]
        w2, h2 = max(16, W // 2), max(16, H // 2)
        sh_half = _resize_arr(sh_src, w2, h2)
        sh_blur_h = _gaussian_blur_arr(sh_half, max(2.0, 14.0 * S))
        sh_full = _resize_arr(sh_blur_h, W, H).astype(np.float32) * (shadow_alpha / 255.0)
        # Warm shadow tint (28, 22, 16)
        sh_col = np.array([28.0, 22.0, 16.0], dtype=np.float32)
        out = out * (1.0 - sh_full[..., None]) + sh_col[None, None, :] * sh_full[..., None]

    # Composite card over desk + shadow
    out = out * (1.0 - a_card[..., None]) + warped_card[..., :3].astype(np.float32) * a_card[..., None]
    return np.clip(out + 0.5, 0.0, 255.0).astype(np.uint8)


# ====================================================================== 2.5D depth-map ray-march
def _normalize_depth_map(
    depth_in: Union[np.ndarray, Image.Image, str, Path],
    W: int,
    H: int,
    invert: bool = False,
) -> np.ndarray:
    """Load and normalize a continuous depth map to float32 (H, W) in [0.0, 1.0]
    where `1.0` = closest foreground, `0.0` = furthest background (MiDaS/DepthAnything/depthshot).
    """
    if isinstance(depth_in, (str, Path)):
        arr = np.asarray(Image.open(str(depth_in)).convert("L"), dtype=np.float32) / 255.0
    elif isinstance(depth_in, Image.Image):
        arr = np.asarray(depth_in.convert("L"), dtype=np.float32) / 255.0
    else:
        raw = np.asarray(depth_in, dtype=np.float32)
        if raw.ndim == 3:
            raw = 0.299 * raw[..., 0] + 0.587 * raw[..., 1] + 0.114 * raw[..., 2]
        if raw.max() > 1.5:
            raw = raw / 255.0
        arr = np.clip(raw, 0.0, 1.0)
    if arr.shape[:2] != (H, W):
        if cv2 is not None:
            arr = cv2.resize(arr, (W, H), interpolation=cv2.INTER_LINEAR)
        else:
            pil = Image.fromarray(np.clip(arr * 255.0, 0, 255).astype(np.uint8))
            arr = np.asarray(pil.resize((W, H), Image.Resampling.BILINEAR), dtype=np.float32) / 255.0
    if invert:
        arr = 1.0 - arr
    return np.ascontiguousarray(arr, dtype=np.float32)


def depth_map_warp(
    plate_rgb: Union[Image.Image, np.ndarray],
    depth_f32: Union[np.ndarray, Image.Image],
    pose: Dict[str, Any],
    W: int,
    H: int,
) -> np.ndarray:
    """Vectorized 6-iteration backward parallax occlusion ray-march (`depthshot.js` port)
    using NumPy + `cv2.remap` (with pure-NumPy reflect-bilinear fallback when `cv2` is absent).

    Supports:
      - `dolly_push`: forward 3D volumetric dolly push (`tz`)
      - `dolly_zoom`: Vertigo counter-zoom (`tz` + compensating `fov_scale` anchored at `focus_depth`)
      - `truck`: horizontal/vertical lateral camera truck (`tx`, `ty`)
      - `rack_focus`: continuous per-pixel depth-of-field bokeh pull around `focus_depth`

    Convention: `depth_f32` in `[0.0, 1.0]` with `1.0` = closest FG, `0.0` = furthest BG
    (pass `pose["invert_depth"] = True` to invert).
    Returns uint8 RGB `(H, W, 3)` array (or PIL Image if `plate_rgb` was a PIL Image and
    `pose.get("return_pil")` is True; defaults to uint8 RGB `np.ndarray`).
    """
    is_pil_in = isinstance(plate_rgb, Image.Image)
    rgb = _to_rgb_u8(plate_rgb)
    if rgb.shape[:2] != (H, W):
        rgb = _resize_arr(rgb, W, H)

    invert = bool(pose.get("invert_depth", False))
    dmap = _normalize_depth_map(depth_f32, W, H, invert=invert)

    # Resolve high-level mode shorthands (`dolly_push`, `dolly_zoom`, `truck`, `rack_focus`)
    mode = str(pose.get("mode", "")).lower().strip()
    p = clamp(float(pose.get("p", pose.get("u", 1.0))), 0.0, 1.0)
    tx = float(pose.get("tx", 0.0))
    ty = float(pose.get("ty", 0.0))
    tz = float(pose.get("tz", 0.0))
    yaw = float(pose.get("yaw", 0.0))
    pitch = float(pose.get("pitch", 0.0))
    roll = float(pose.get("roll", 0.0))
    focus_depth = clamp(float(pose.get("focus_depth", 0.55)), 0.0, 1.0)
    depth_scale = float(pose.get("depth_scale", 0.16))
    fov_scale = float(pose.get("fov_scale", pose.get("zoom", 1.0)))
    dof_strength = float(pose.get("dof_strength", 0.0))
    iters = max(1, int(pose.get("iters", 6)))

    if mode == "dolly_push" and abs(tz) < 1e-6:
        tz = 0.22 * p
    elif mode == "dolly_zoom":
        if abs(tz) < 1e-6:
            tz = 0.24 * p
        if abs(fov_scale - 1.0) < 1e-6:
            # Exact Vertigo compensation so surface at `focus_depth` keeps constant screen size
            scale_at_focus = max(0.35, 1.0 + tz * (0.35 + 1.65 * focus_depth))
            fov_scale = 1.0 / scale_at_focus
    elif mode == "truck" and abs(tx) < 1e-6 and abs(ty) < 1e-6:
        tx = (p - 0.5) * 0.28
    elif mode == "rack_focus":
        if abs(tz) < 1e-6:
            tz = 0.08 * p
        if dof_strength <= 1e-6:
            dof_strength = 1.0
        if "focus_depth" not in pose:
            focus_depth = clamp(0.92 - 0.55 * ease_in_out_cubic(p), 0.0, 1.0)

    fov_scale = max(0.25, fov_scale)

    # Normalized base screen grid [0, 1] x [0, 1]
    u_lin = (np.arange(W, dtype=np.float32) + 0.5) / float(W)
    v_lin = (np.arange(H, dtype=np.float32) + 0.5) / float(H)
    u_grid, v_grid = np.meshgrid(u_lin, v_lin)

    dx_c = (u_grid - 0.5) / np.float32(fov_scale)
    dy_c = (v_grid - 0.5) / np.float32(fov_scale)

    if abs(roll) > 1e-5:
        rr = math.radians(-roll)
        cr, sr = np.float32(math.cos(rr)), np.float32(math.sin(rr))
        ar = np.float32(W / float(H))
        dx_r = dx_c * cr - (dy_c / ar) * sr
        dy_r = (dx_c * ar) * sr + dy_c * cr
        dx_c, dy_c = dx_r, dy_r

    yaw_shift = np.float32(math.tan(math.radians(yaw)) * 0.55)
    pitch_shift = np.float32(math.tan(math.radians(pitch)) * 0.55)
    u_base = np.float32(0.5) + dx_c - yaw_shift
    v_base = np.float32(0.5) + dy_c - pitch_shift

    # 6-iteration damped backward parallax ray-march (seeded on the focal depth plane so
    # Vertigo dolly_zoom locks onto `focus_depth` with zero edge erosion on iteration 0).
    scale_focus_init = np.float32(max(0.30, 1.0 + tz * (0.35 + 1.65 * focus_depth)))
    u_cur = np.float32(0.5) + (u_base - np.float32(0.5)) / scale_focus_init
    v_cur = np.float32(0.5) + (v_base - np.float32(0.5)) / scale_focus_init
    Wm1 = np.float32(W - 1)
    Hm1 = np.float32(H - 1)
    tz_f = np.float32(tz)
    tx_s = np.float32(tx * depth_scale)
    ty_s = np.float32(ty * depth_scale)

    d_sample = dmap
    for _ in range(iters):
        mx = u_cur * Wm1
        my = v_cur * Hm1
        if cv2 is not None:
            d_sample = cv2.remap(dmap, mx, my, interpolation=cv2.INTER_LINEAR, borderMode=cv2.BORDER_REFLECT_101)
        else:
            d_sample = _numpy_reflect_sample(dmap, mx, my)

        scale_d = np.maximum(np.float32(0.30), np.float32(1.0) + tz_f * (np.float32(0.35) + np.float32(1.65) * d_sample))
        par_w = np.float32(0.25) + np.float32(1.25) * d_sample
        u_next = np.float32(0.5) + (u_base - np.float32(0.5)) / scale_d + tx_s * par_w
        v_next = np.float32(0.5) + (v_base - np.float32(0.5)) / scale_d + ty_s * par_w
        u_cur = np.float32(0.35) * u_cur + np.float32(0.65) * u_next
        v_cur = np.float32(0.35) * v_cur + np.float32(0.65) * v_next

    map_x = (u_cur * Wm1).astype(np.float32)
    map_y = (v_cur * Hm1).astype(np.float32)
    if cv2 is not None:
        warped = cv2.remap(rgb, map_x, map_y, interpolation=cv2.INTER_LINEAR, borderMode=cv2.BORDER_REFLECT_101)
    else:
        warped = _numpy_reflect_sample(rgb, map_x, map_y)

    # Continuous optical DoF bokeh for rack_focus or explicit dof_strength > 0
    if dof_strength > 1e-3:
        S = min(W, H) / 1080.0
        if cv2 is not None:
            d_out = cv2.remap(dmap, map_x, map_y, interpolation=cv2.INTER_LINEAR, borderMode=cv2.BORDER_REFLECT_101)
        else:
            d_out = _numpy_reflect_sample(dmap, map_x, map_y)
        coc = np.clip(np.abs(d_out - np.float32(focus_depth)) * np.float32(2.2 * dof_strength), 0.0, 1.0)

        w2, h2 = max(16, W // 2), max(16, H // 2)
        w4, h4 = max(16, W // 4), max(16, H // 4)
        b1 = _resize_arr(_gaussian_blur_arr(_resize_arr(warped, w2, h2), max(0.7, 1.3 * S)), W, H)
        b2 = _resize_arr(_gaussian_blur_arr(_resize_arr(warped, w4, h4), max(1.0, 1.6 * S)), W, H)
        b3 = _resize_arr(_gaussian_blur_arr(_resize_arr(warped, w4, h4), max(2.0, 3.2 * S)), W, H)

        t3 = coc * np.float32(3.0)
        w01 = np.clip(t3, 0.0, 1.0)[..., None]
        w12 = np.clip(t3 - 1.0, 0.0, 1.0)[..., None]
        w23 = np.clip(t3 - 2.0, 0.0, 1.0)[..., None]

        m01 = warped.astype(np.float32) * (1.0 - w01) + b1.astype(np.float32) * w01
        m12 = b1.astype(np.float32) * (1.0 - w12) + b2.astype(np.float32) * w12
        m23 = b2.astype(np.float32) * (1.0 - w23) + b3.astype(np.float32) * w23

        out = np.where((t3 < 1.0)[..., None], m01, np.where((t3 < 2.0)[..., None], m12, m23))
        warped = np.clip(out + 0.5, 0.0, 255.0).astype(np.uint8)

    if is_pil_in and bool(pose.get("return_pil", False)):
        return Image.fromarray(warped)
    return warped


# ====================================================================== AE-style 3D Diorama Engine
def _build_diorama_backdrop(
    W: int,
    H: int,
    mode: str = "white",
    horizon_y: float = 0.74,
    seed: int = 1,
) -> np.ndarray:
    """Bake a cinema-grade Vox/Box editorial diorama backdrop (H, W, 3) uint8 RGB.

    Modes:
      - `white`: sunlit warm cream archival paper ground (`#F4ECD8`) seamlessly blending
        upward into a rich cinema teal-gold graded sky (`#87ADA3` -> `#D8D9BC` -> `#F4ECD8`),
        warm sunlight glow, subtle film grain, zero muddy clouds or cartoon borders.
      - `dark`: deep cinematic charcoal-obsidian editorial chamber (`#0E1117` -> `#18202E`
        -> `#0D1016`) with subtle warm golden-amber horizon atmosphere & moody rim sheen.
    """
    hy = clamp(float(horizon_y), 0.18, 0.92)
    yy = np.linspace(0.0, 1.0, H, dtype=np.float32)[:, None]
    xx = np.linspace(0.0, 1.0, W, dtype=np.float32)[None, :]
    img = np.empty((H, W, 3), dtype=np.float32)

    m = (mode or "white").lower().strip()
    if m == "dark":
        # Upper chamber sky: #0E1117 -> #18202E -> #252A36
        sky_s = np.clip(yy / hy, 0.0, 1.0)
        c_top = np.array([14.0, 17.0, 23.0], dtype=np.float32)
        c_mid = np.array([24.0, 32.0, 46.0], dtype=np.float32)
        c_hor = np.array([38.0, 41.0, 50.0], dtype=np.float32)
        w1 = np.clip(sky_s / 0.58, 0.0, 1.0)
        w1 = w1 * w1 * (3.0 - 2.0 * w1)
        w2 = np.clip((sky_s - 0.52) / 0.48, 0.0, 1.0)
        w2 = w2 * w2 * (3.0 - 2.0 * w2)
        sky_col = (c_top * (1.0 - w1[..., None]) + c_mid * w1[..., None])
        sky_col = sky_col * (1.0 - w2[..., None]) + c_hor * w2[..., None]

        # Obsidian floor: #1B202C -> #121620 -> #0D1016
        g_s = np.clip((yy - hy) / max(0.05, 1.0 - hy), 0.0, 1.0)
        g_s_e = g_s * g_s * (3.0 - 2.0 * g_s)
        g_near = np.array([26.0, 30.0, 40.0], dtype=np.float32)
        g_far = np.array([13.0, 16.0, 22.0], dtype=np.float32)
        gnd_col = g_near * (1.0 - g_s_e[..., None]) + g_far * g_s_e[..., None]

        # Seamless horizon blend across +/- 2.5% of height
        h_blend = np.clip((yy - (hy - 0.024)) / 0.048, 0.0, 1.0)
        h_blend = h_blend * h_blend * (3.0 - 2.0 * h_blend)
        col_1d = sky_col * (1.0 - h_blend[..., None]) + gnd_col * h_blend[..., None]
        img[:] = col_1d

        # Warm golden-amber horizon atmosphere & subtle floor reflection
        dx_h = (xx - 0.50) / 0.62
        dy_sky = (yy - (hy - 0.02)) / 0.14
        hor_glow = np.exp(-(dx_h * dx_h * 0.7 + dy_sky * dy_sky))
        sky_mask = np.clip((hy + 0.04 - yy) / 0.08, 0.0, 1.0)
        img += hor_glow[..., None] * sky_mask[..., None] * np.array([56.0, 35.0, 14.0], dtype=np.float32)

        dy_fl = (yy - (hy + 0.03)) / 0.16
        fl_glow = np.exp(-(dx_h * dx_h * 0.9 + dy_fl * dy_fl)) * np.clip((yy - hy) / 0.04, 0.0, 1.0)
        img += fl_glow[..., None] * np.array([22.0, 14.0, 7.0], dtype=np.float32)

        # Moody top-center rim-light sheen
        dx_r = (xx - 0.50) / 0.52
        dy_r = (yy - 0.24) / 0.34
        rim = np.exp(-(dx_r * dx_r + dy_r * dy_r))
        img += rim[..., None] * np.array([10.0, 15.0, 24.0], dtype=np.float32)

        # Studio vignette
        vx = (xx - 0.5) * 2.0
        vy = (yy - 0.5) * 2.0
        vig = np.clip(1.0 - 0.17 * np.clip(vx * vx + vy * vy - 0.25, 0.0, 1.8), 0.68, 1.0)
        img *= vig[..., None]
        grain_std = 2.1
    else:
        # Sunlit cinema teal-gold sky: #87ADA3 -> #B5C9B9 -> #D8D9BC -> #F4ECD8
        sky_s = np.clip(yy / hy, 0.0, 1.0)
        c0 = np.array([135.0, 173.0, 163.0], dtype=np.float32)  # #87ADA3
        c1 = np.array([182.0, 202.0, 185.0], dtype=np.float32)  # luminous sage mist
        c2 = np.array([216.0, 217.0, 188.0], dtype=np.float32)  # #D8D9BC
        c3 = np.array([244.0, 236.0, 216.0], dtype=np.float32)  # #F4ECD8

        w01 = np.clip(sky_s / 0.44, 0.0, 1.0)
        w01 = w01 * w01 * (3.0 - 2.0 * w01)
        w12 = np.clip((sky_s - 0.40) / 0.36, 0.0, 1.0)
        w12 = w12 * w12 * (3.0 - 2.0 * w12)
        w23 = np.clip((sky_s - 0.72) / 0.28, 0.0, 1.0)
        w23 = w23 * w23 * (3.0 - 2.0 * w23)

        sky_col = c0 * (1.0 - w01[..., None]) + c1 * w01[..., None]
        sky_col = sky_col * (1.0 - w12[..., None]) + c2 * w12[..., None]
        sky_col = sky_col * (1.0 - w23[..., None]) + c3 * w23[..., None]

        # Warm sunlit cream archival paper ground: #F4ECD8 -> #EDE1C5 -> #E4D5B6
        g_s = np.clip((yy - hy) / max(0.05, 1.0 - hy), 0.0, 1.0)
        g_e = g_s * g_s * (3.0 - 2.0 * g_s)
        g_top = np.array([244.0, 236.0, 216.0], dtype=np.float32)
        g_bot = np.array([229.0, 215.0, 186.0], dtype=np.float32)
        gnd_col = g_top * (1.0 - g_e[..., None]) + g_bot * g_e[..., None]

        # Seamless horizon blend across +/- 2.8% height
        h_blend = np.clip((yy - (hy - 0.028)) / 0.056, 0.0, 1.0)
        h_blend = h_blend * h_blend * (3.0 - 2.0 * h_blend)
        col_1d = sky_col * (1.0 - h_blend[..., None]) + gnd_col * h_blend[..., None]
        img[:] = col_1d

        # Soft warm sunlight glow in upper sky
        dx_s = (xx - 0.70) / 0.48
        dy_s = (yy - 0.26) / 0.32
        sun = np.exp(-(dx_s * dx_s + dy_s * dy_s))
        img += sun[..., None] * np.array([15.0, 12.0, 4.0], dtype=np.float32)

        # Delicate warm horizon bloom
        dy_hb = (yy - hy) / 0.06
        h_bloom = np.exp(-(dy_hb * dy_hb))
        img += h_bloom[..., None] * np.array([5.0, 4.0, 2.0], dtype=np.float32)

        # Very gentle edge vignette (keeps airy daylight crisp)
        vx = (xx - 0.5) * 2.0
        vy = (yy - 0.5) * 2.0
        vig = np.clip(1.0 - 0.055 * np.clip(vx * vx + vy * vy - 0.40, 0.0, 1.6), 0.88, 1.0)
        img *= vig[..., None]
        grain_std = 1.9

    # Subtle deterministic fine archival film grain
    rng = np.random.default_rng((int(seed) ^ (0x5A17 if m == "dark" else 0x1B31)) & 0xFFFFFFFF)
    gh, gw = max(4, H // 2), max(4, W // 2)
    grain = rng.normal(0.0, grain_std, (gh, gw)).astype(np.float32)
    if cv2 is not None:
        grain = cv2.resize(grain, (W, H), interpolation=cv2.INTER_LINEAR)
    else:
        grain = np.repeat(np.repeat(grain, 2, axis=0), 2, axis=1)[:H, :W]
    img += grain[..., None]
    return np.clip(img + 0.5, 0.0, 255.0).astype(np.uint8)


def _build_procedural_clouds(
    TW: int,
    TH: int,
    seed: int = 1,
    dark_mode: bool = False,
) -> np.ndarray:
    """Build a seamless horizontally-tileable premultiplied RGBA cinema cloud strip (TH, TW, 4)."""
    TW = max(64, int(TW))
    TH = max(32, int(TH))
    rng = np.random.default_rng((int(seed) ^ 0xC10D5) & 0xFFFFFFFF)

    density = np.zeros((TH, TW), dtype=np.float32)
    shade_acc = np.zeros((TH, TW), dtype=np.float32)

    n_clusters = max(8, int(round(TW / max(180.0, TH * 1.4))))
    for k in range(n_clusters):
        cx = (k + 0.15 + 0.70 * float(rng.random())) * (TW / float(n_clusters))
        cy = (0.34 + 0.34 * float(rng.random())) * TH
        base_rx = (0.45 + 0.45 * float(rng.random())) * TH * 0.62
        base_ry = (0.16 + 0.14 * float(rng.random())) * TH
        n_puffs = int(rng.integers(4, 7))
        for p in range(n_puffs):
            t_p = (p / float(max(1, n_puffs - 1))) - 0.5
            px = (cx + t_p * base_rx * 1.35 + float(rng.normal(0.0, base_rx * 0.12))) % TW
            arch = 1.0 - min(1.0, abs(t_p) * 1.65)
            py = cy - arch * base_ry * 0.55 + float(rng.normal(0.0, base_ry * 0.10))
            rx = max(8.0, base_rx * (0.42 + 0.38 * arch) * (0.85 + 0.30 * float(rng.random())))
            ry = max(5.0, base_ry * (0.58 + 0.48 * arch) * (0.85 + 0.30 * float(rng.random())))

            # Bounding rows/cols with periodic horizontal wrap
            y0 = max(0, int(math.floor(py - ry * 2.1)))
            y1 = min(TH, int(math.ceil(py + ry * 1.6)))
            if y1 <= y0:
                continue
            ys = np.arange(y0, y1, dtype=np.float32)[:, None]
            dy = (ys - py) / ry
            # Cumulus flat-bottom shaping: compress lower half slightly
            dy_shaped = np.where(dy > 0.0, dy * 1.42, dy)

            span_x = int(math.ceil(rx * 2.2))
            offs_x = np.arange(-span_x, span_x + 1, dtype=np.int32)
            xs_idx = (int(round(px)) + offs_x) % TW
            dx = (offs_x.astype(np.float32) + (int(round(px)) - px)) / rx

            r2 = dx[None, :] * dx[None, :] + dy_shaped * dy_shaped
            puff = np.exp(-1.9 * r2).astype(np.float32)
            puff = np.where(puff > 0.015, puff, 0.0)
            # Top-lit shading: 1.0 at top of puff -> 0.0 at underside
            top_lit = np.clip(0.65 - 0.55 * dy_shaped, 0.0, 1.0)

            density[y0:y1, xs_idx] = np.maximum(density[y0:y1, xs_idx], puff)
            shade_acc[y0:y1, xs_idx] = np.maximum(shade_acc[y0:y1, xs_idx], puff * top_lit)

    # Soft atmospheric feathering (wrap-safe via horizontal pad)
    sig = max(1.6, TH * 0.032)
    pad_w = max(8, int(math.ceil(sig * 3.0)))
    dens_u8 = np.clip(density * 255.0, 0, 255).astype(np.uint8)
    dens_pad = np.concatenate([dens_u8[:, -pad_w:], dens_u8, dens_u8[:, :pad_w]], axis=1)
    dens_soft = _gaussian_blur_arr(dens_pad, sig)[:, pad_w:pad_w + TW].astype(np.float32) * (1.0 / 255.0)

    # Smooth vertical fade near top & bottom borders so strips never show horizontal edges
    vy = np.linspace(0.0, 1.0, TH, dtype=np.float32)[:, None]
    edge_fade = np.clip(vy / 0.14, 0.0, 1.0) * np.clip((1.0 - vy) / 0.18, 0.0, 1.0)
    alpha_f = np.clip(dens_soft * edge_fade * (0.58 if dark_mode else 0.78), 0.0, 1.0)
    lit_f = np.clip(shade_acc / np.maximum(density, 1e-3), 0.0, 1.0)
    lit_f = lit_f * 0.65 + (1.0 - vy) * 0.35

    if dark_mode:
        c_hi = np.array([56.0, 68.0, 90.0], dtype=np.float32)
        c_lo = np.array([92.0, 68.0, 44.0], dtype=np.float32)  # warm horizon under-glow
    else:
        c_hi = np.array([255.0, 252.0, 244.0], dtype=np.float32)
        c_lo = np.array([196.0, 212.0, 206.0], dtype=np.float32)

    rgb = c_lo[None, None, :] * (1.0 - lit_f[..., None]) + c_hi[None, None, :] * lit_f[..., None]
    rgba = np.empty((TH, TW, 4), dtype=np.uint8)
    rgba[..., :3] = np.clip(rgb + 0.5, 0.0, 255.0).astype(np.uint8)
    rgba[..., 3] = np.clip(alpha_f * 255.0 + 0.5, 0.0, 255.0).astype(np.uint8)
    return _clean_and_premultiply(rgba, alpha_thresh=2)


def _build_procedural_mountains(
    TW: int,
    TH: int,
    seed: int = 1,
    dark_mode: bool = False,
) -> np.ndarray:
    """Build a seamless horizontally-tileable 2-range atmospheric mountain strip (TH, TW, 4) premultiplied RGBA."""
    TW = max(64, int(TW))
    TH = max(32, int(TH))
    rng = np.random.default_rng((int(seed) ^ 0xA195E) & 0xFFFFFFFF)

    theta = np.linspace(0.0, 2.0 * math.pi, TW, endpoint=False, dtype=np.float32)
    yy = np.linspace(0.0, 1.0, TH, dtype=np.float32)[:, None]

    def _ridge_profile(freqs: Sequence[int], amps: Sequence[float], base_h: float, scale_h: float) -> np.ndarray:
        prof = np.zeros(TW, dtype=np.float32)
        for fq, am in zip(freqs, amps):
            ph = float(rng.uniform(0.0, 2.0 * math.pi))
            # Sharp-crested ridge shaping: 1 - |sin| blended with smooth cosine
            w_sin = 1.0 - np.abs(np.sin(theta * fq + ph))
            w_cos = 0.5 + 0.5 * np.cos(theta * fq + ph * 0.7)
            prof += am * (0.62 * w_sin + 0.38 * w_cos)
        prof = (prof - prof.min()) / max(1e-5, float(prof.max() - prof.min()))
        # Returns ridge top y in [0, 1] (smaller y = higher peak)
        return np.clip(1.0 - (base_h + prof * scale_h), 0.06, 0.92)

    far_top = _ridge_profile((2, 3, 5, 8, 13), (0.42, 0.34, 0.22, 0.13, 0.07), base_h=0.28, scale_h=0.62)
    near_top = _ridge_profile((2, 4, 7, 11), (0.40, 0.32, 0.18, 0.09), base_h=0.14, scale_h=0.46)

    # Periodic slope derivative for subtle sunlit right-facing facets
    far_slope = np.roll(far_top, -1) - np.roll(far_top, 1)
    near_slope = np.roll(near_top, -1) - np.roll(near_top, 1)
    far_sun = np.clip(-far_slope * 18.0, 0.0, 1.0)[None, :]
    near_sun = np.clip(-near_slope * 22.0, 0.0, 1.0)[None, :]

    aa = max(1.2 / float(TH), 0.008)
    far_cov = np.clip((yy - far_top[None, :]) / aa, 0.0, 1.0)
    near_cov = np.clip((yy - near_top[None, :]) / aa, 0.0, 1.0)

    # Vertical depth inside each mountain for atmospheric mist gradient
    far_v = np.clip((yy - far_top[None, :]) / np.maximum(0.10, 1.0 - far_top[None, :]), 0.0, 1.0)
    near_v = np.clip((yy - near_top[None, :]) / np.maximum(0.10, 1.0 - near_top[None, :]), 0.0, 1.0)

    if dark_mode:
        f_top_c = np.array([32.0, 42.0, 58.0], dtype=np.float32)
        f_bot_c = np.array([58.0, 46.0, 36.0], dtype=np.float32)
        n_top_c = np.array([20.0, 27.0, 40.0], dtype=np.float32)
        n_bot_c = np.array([28.0, 26.0, 32.0], dtype=np.float32)
        sun_tint = np.array([16.0, 12.0, 6.0], dtype=np.float32)
    else:
        f_top_c = np.array([142.0, 168.0, 165.0], dtype=np.float32)
        f_bot_c = np.array([224.0, 222.0, 200.0], dtype=np.float32)
        n_top_c = np.array([104.0, 130.0, 129.0], dtype=np.float32)
        n_bot_c = np.array([232.0, 224.0, 202.0], dtype=np.float32)
        sun_tint = np.array([18.0, 15.0, 6.0], dtype=np.float32)

    far_rgb = (
        f_top_c[None, None, :] * (1.0 - far_v[..., None])
        + f_bot_c[None, None, :] * far_v[..., None]
        + far_sun[..., None] * (1.0 - far_v[..., None]) * sun_tint * 0.65
    )
    near_rgb = (
        n_top_c[None, None, :] * (1.0 - near_v[..., None])
        + n_bot_c[None, None, :] * near_v[..., None]
        + near_sun[..., None] * (1.0 - near_v[..., None]) * sun_tint
    )

    # Composite near range over far range
    out_a = near_cov + far_cov * (1.0 - near_cov)
    out_rgb = (near_rgb * near_cov[..., None] + far_rgb * (far_cov * (1.0 - near_cov))[..., None]) / np.maximum(
        out_a[..., None], 1e-4
    )

    # Soft bottom horizon fade so ridge melts smoothly into diorama ground plane
    bot_fade = np.clip((1.0 - yy) / 0.16, 0.0, 1.0)
    bot_fade = bot_fade * bot_fade * (3.0 - 2.0 * bot_fade)
    out_a = out_a * bot_fade

    rgba = np.empty((TH, TW, 4), dtype=np.uint8)
    rgba[..., :3] = np.clip(out_rgb + 0.5, 0.0, 255.0).astype(np.uint8)
    rgba[..., 3] = np.clip(out_a * 255.0 + 0.5, 0.0, 255.0).astype(np.uint8)
    return _clean_and_premultiply(rgba, alpha_thresh=2)


def _periodic_noise_2d(
    H_n: int,
    W_n: int,
    scale_x: float,
    scale_y: float,
    rng: Any,
    std: float = 1.0,
) -> np.ndarray:
    """Generate a horizontally seamless periodic 2D float32 noise field of shape `(H_n, W_n)`."""
    gw = max(6, int(round(W_n / max(1.0, float(scale_x)))))
    gh = max(4, int(round(H_n / max(1.0, float(scale_y)))))
    grid = rng.normal(0.0, float(std), (gh, gw)).astype(np.float32)
    pad = 2
    g_pad = np.concatenate([grid[:, -pad:], grid, grid[:, :pad]], axis=1)
    pad_w_out = int(round(W_n * (float(gw + 2 * pad) / float(gw))))
    if cv2 is not None:
        up = cv2.resize(g_pad, (max(W_n + 4, pad_w_out), H_n), interpolation=cv2.INTER_LINEAR)
    else:
        g_min = float(g_pad.min())
        g_span = max(1e-5, float(g_pad.max()) - g_min)
        g_u8 = np.clip((g_pad - g_min) / g_span * 255.0, 0.0, 255.0).astype(np.uint8)
        up_u8 = np.asarray(
            Image.fromarray(g_u8).resize((max(W_n + 4, pad_w_out), H_n), Image.Resampling.BILINEAR),
            dtype=np.float32,
        )
        up = (up_u8 / 255.0) * g_span + g_min
    x0 = int(round(up.shape[1] * (float(pad) / float(gw + 2 * pad))))
    if x0 + W_n > up.shape[1]:
        x0 = max(0, up.shape[1] - W_n)
    return np.ascontiguousarray(up[:, x0:x0 + W_n], dtype=np.float32)


def _build_diorama_ground_plane(
    W: int,
    H: int,
    kind: str = "auto",
    dark_mode: bool = False,
    horizon_y: float = 0.74,
    seed: int = 1,
) -> Dict[str, Any]:
    """Precompute a seamless horizontally-tileable 3D perspective ground/road strip ONCE at stage init.

    Occupies lower perspective floor (`y ~ 0.76..1.00`, extended with bottom overscan to `1.14` so
    camera pitch/y/zoom never exposes a gap) with soft horizon mist feather (ZERO hard line!).
    Returns dict with `strip_pad` (1px periodic wrap-padded RGB uint8 for sub-pixel `cv2.remap`),
    `strip` (GH, TW, 3 uint8), `alpha_1d` (GH, float32), `row_z` (GH, float32), `y_start_frac`,
    and `glow_y` (GH, float32) for night/obsidian amber architectural ground reflection.
    """
    gkind = (kind or "auto").lower().strip()
    eff_dark = bool(dark_mode) or (gkind == "obsidian_road")
    hy = clamp(float(horizon_y), 0.18, 0.90)
    y_start_frac = clamp(hy + 0.015, 0.60, 0.84)
    y_end_frac = 1.14
    vis_span = max(0.10, 1.0 - y_start_frac)
    GH = max(48, int(round((y_end_frac - y_start_frac) * H)))
    TW = max(W, 1024)

    # Normalized vertical perspective coordinate v: 0.0 at y_start_frac, 1.0 at bottom of frame (y=1.0)
    y_norm = np.linspace(y_start_frac, y_end_frac, GH, dtype=np.float32)
    v = ((y_norm - y_start_frac) / vis_span).astype(np.float32)  # [0.0 .. ~1.55]
    vc = np.clip(v, 0.0, 1.35)
    vv = vc[:, None]

    # Per-row depth parallax factor: horizon plaza (~0.54) -> building curb (~0.74) -> road (~0.98) -> near edge (~1.22)
    row_z = (0.54 + 0.68 * np.power(np.clip(v, 0.0, 1.35), 1.24)).astype(np.float32)

    # Smooth horizon mist fade across top 17% of visible floor (ZERO hard horizon line!)
    u_mist = np.clip(v / 0.175, 0.0, 1.0)
    alpha_1d = (u_mist * u_mist * (3.0 - 2.0 * u_mist)).astype(np.float32)

    rng = np.random.default_rng((int(seed) ^ (0x90AD7 if eff_dark else 0x570E3)) & 0xFFFFFFFF)
    theta = np.linspace(0.0, 2.0 * math.pi, TW, endpoint=False, dtype=np.float32)[None, :]
    n_coarse = _periodic_noise_2d(GH, TW, scale_x=max(18.0, TW / 34.0), scale_y=max(6.0, GH / 18.0), rng=rng, std=1.0)
    n_mid = _periodic_noise_2d(GH, TW, scale_x=max(6.0, TW / 120.0), scale_y=max(3.0, GH / 48.0), rng=rng, std=1.0)
    n_fine = _periodic_noise_2d(GH, TW, scale_x=2.2, scale_y=1.8, rng=rng, std=1.0)

    rgb = np.empty((GH, TW, 3), dtype=np.float32)

    if gkind == "stone":
        # Grand architectural travertine / moonlit slate flagstone plaza all the way down
        if eff_dark:
            c0 = np.array([25.0, 30.0, 41.0], dtype=np.float32)
            c1 = np.array([17.0, 21.0, 30.0], dtype=np.float32)
            c2 = np.array([11.0, 14.0, 21.0], dtype=np.float32)
        else:
            c0 = np.array([242.0, 233.0, 213.0], dtype=np.float32)
            c1 = np.array([218.0, 203.0, 176.0], dtype=np.float32)
            c2 = np.array([192.0, 175.0, 148.0], dtype=np.float32)
        w1 = np.clip(vv / 0.55, 0.0, 1.0)
        w1 = w1 * w1 * (3.0 - 2.0 * w1)
        w2 = np.clip((vv - 0.50) / 0.55, 0.0, 1.0)
        w2 = w2 * w2 * (3.0 - 2.0 * w2)
        base_1d = c0 * (1.0 - w1) + c1 * w1
        base_1d = base_1d * (1.0 - w2) + c2 * w2
        rgb[:] = base_1d[:, None, :]

        # Subtle perspective-foreshortened travertine stone courses + staggered soft slab seams
        persp_y = np.log(0.14 + np.clip(v, 0.0, 1.4)) * 4.4
        course_wave = np.exp(-(((np.mod(persp_y, 1.0) - 0.5) / 0.085) ** 2))[:, None]
        row_id = np.floor(persp_y)[:, None]
        slab_phase = np.mod(theta * (12.0 / (2.0 * math.pi)) + 0.5 * np.mod(row_id, 2.0), 1.0)
        slab_joint = np.exp(-(((slab_phase - 0.5) / 0.04) ** 2))
        persp_vis = np.clip((vv - 0.10) / 0.25, 0.0, 1.0)
        joint_amp = -3.8 if eff_dark else -7.5
        rgb += (course_wave * 0.72 + slab_joint * 0.35)[..., None] * persp_vis[..., None] * joint_amp
        grain_amp = 2.6 if eff_dark else 4.6
        rgb += (n_coarse * 0.45 + n_mid * 0.35 + n_fine * 0.35)[..., None] * grain_amp
        glow_y = np.exp(-(((v - 0.38) / 0.36) ** 2)) * np.clip(v / 0.14, 0.0, 1.0)

    elif gkind == "sand":
        # Sun-baked warm sandstone/desert terrace or nocturnal bronze-slate earth
        if eff_dark:
            c0 = np.array([30.0, 26.0, 25.0], dtype=np.float32)
            c1 = np.array([20.0, 18.0, 20.0], dtype=np.float32)
            c2 = np.array([13.0, 12.0, 16.0], dtype=np.float32)
        else:
            c0 = np.array([239.0, 224.0, 195.0], dtype=np.float32)
            c1 = np.array([214.0, 188.0, 148.0], dtype=np.float32)
            c2 = np.array([185.0, 155.0, 116.0], dtype=np.float32)
        w1 = np.clip(vv / 0.52, 0.0, 1.0)
        w1 = w1 * w1 * (3.0 - 2.0 * w1)
        w2 = np.clip((vv - 0.48) / 0.58, 0.0, 1.0)
        w2 = w2 * w2 * (3.0 - 2.0 * w2)
        base_1d = c0 * (1.0 - w1) + c1 * w1
        base_1d = base_1d * (1.0 - w2) + c2 * w2
        rgb[:] = base_1d[:, None, :]

        # Wind-sculpted perspective sand ripples (periodic in x!)
        persp_y = np.log(0.16 + np.clip(v, 0.0, 1.4)) * 6.5
        ripple = np.sin(persp_y[:, None] * 2.0 * math.pi + 0.55 * np.sin(theta * 3.0) + 0.35 * np.cos(theta * 7.0))
        vis_r = np.clip((vv - 0.08) / 0.24, 0.0, 1.0)
        r_amp = 2.4 if eff_dark else 5.8
        rgb += ripple[..., None] * vis_r[..., None] * r_amp
        rgb += (n_coarse * 0.50 + n_mid * 0.35 + n_fine * 0.40)[..., None] * (2.5 if eff_dark else 4.8)
        glow_y = np.exp(-(((v - 0.34) / 0.32) ** 2)) * np.clip(v / 0.14, 0.0, 1.0)

    else:
        # "auto", "asphalt", or "obsidian_road":
        # Upper travertine/obsidian architectural plaza (y ~ 0.76..0.858) + soft curb bevel +
        # smooth editorial asphalt/wet-obsidian avenue band (y ~ 0.86..0.97) + foreground shoulder.
        curb_v = 0.425   # y ~ 0.859 (buildings sit at y=0.85, signs at y=0.87, cars at y=0.89..0.91!)
        verge_v = 0.885  # y ~ 0.972

        if eff_dark:
            # Deep matte wet obsidian-slate cinema avenue
            p_top = np.array([26.0, 30.0, 40.0], dtype=np.float32)
            p_bot = np.array([20.0, 24.0, 34.0], dtype=np.float32)
            r_top = np.array([21.0, 25.0, 35.0], dtype=np.float32)
            r_mid = np.array([15.5, 19.5, 28.5], dtype=np.float32)
            r_bot = np.array([11.5, 14.5, 21.5], dtype=np.float32)
            f_bot = np.array([8.5, 10.5, 15.5], dtype=np.float32)
        else:
            # Warm sun-baked travertine/sandstone plaza + muted warm-slate editorial asphalt avenue
            p_top = np.array([241.0, 232.0, 212.0], dtype=np.float32)
            p_bot = np.array([211.0, 196.0, 168.0], dtype=np.float32)
            r_top = np.array([150.0, 144.0, 134.0], dtype=np.float32)
            r_mid = np.array([128.0, 123.0, 115.0], dtype=np.float32)
            r_bot = np.array([108.0, 104.0, 97.0], dtype=np.float32)
            f_bot = np.array([82.0, 77.0, 70.0], dtype=np.float32)

        # Smooth plaza gradient
        u_p = np.clip(vv / max(0.05, curb_v), 0.0, 1.0)
        u_p = u_p * u_p * (3.0 - 2.0 * u_p)
        plaza_col = p_top * (1.0 - u_p) + p_bot * u_p

        # Smooth road perspective gradient
        u_r = np.clip((vv - curb_v) / max(0.05, verge_v - curb_v), 0.0, 1.0)
        r_hi = r_top * (1.0 - np.clip(u_r * 2.0, 0.0, 1.0)) + r_mid * np.clip(u_r * 2.0, 0.0, 1.0)
        r_lo = r_mid * (1.0 - np.clip((u_r - 0.5) * 2.0, 0.0, 1.0)) + r_bot * np.clip((u_r - 0.5) * 2.0, 0.0, 1.0)
        road_col = np.where(u_r < 0.5, r_hi, r_lo)

        # Soft transition from plaza -> avenue across curb
        m_road = np.clip((vv - (curb_v - 0.018)) / 0.036, 0.0, 1.0)
        m_road = m_road * m_road * (3.0 - 2.0 * m_road)
        col_1d = plaza_col * (1.0 - m_road) + road_col * m_road

        # Soft foreground verge darkening below y ~ 0.97
        m_fg = np.clip((vv - (verge_v - 0.025)) / 0.070, 0.0, 1.0)
        m_fg = m_fg * m_fg * (3.0 - 2.0 * m_fg)
        col_1d = col_1d * (1.0 - m_fg) + f_bot * m_fg
        rgb[:] = col_1d[:, None, :]

        # Subtle travertine stone texture on upper plaza
        plaza_mask = (1.0 - m_road) * np.clip((vv - 0.06) / 0.16, 0.0, 1.0)
        persp_p = np.log(0.18 + np.clip(vv, 0.0, curb_v + 0.05)) * 3.8
        p_seam = np.exp(-(((np.mod(persp_p, 1.0) - 0.5) / 0.09) ** 2))
        stone_joints = np.exp(-(((np.mod(theta * (10.0 / (2.0 * math.pi)) + 0.5 * np.mod(np.floor(persp_p), 2.0), 1.0) - 0.5) / 0.035) ** 2))
        rgb += plaza_mask[..., None] * (
            (n_coarse * 0.45 + n_mid * 0.35 + n_fine * 0.35)[..., None] * (2.2 if eff_dark else 4.2)
            + (p_seam * 0.60 + stone_joints * 0.30)[..., None] * (-2.8 if eff_dark else -6.0)
        )

        # Architectural curb bevel highlight & soft kerb shadow
        curb_hi = np.exp(-(((vv - (curb_v - 0.014)) / 0.012) ** 2))
        curb_sh = np.exp(-(((vv - (curb_v + 0.016)) / 0.018) ** 2))
        curb_block = 0.85 + 0.15 * np.cos(theta * 14.0)
        if eff_dark:
            rgb += (curb_hi * curb_block)[..., None] * np.array([15.0, 11.5, 6.5], dtype=np.float32)
            rgb -= curb_sh[..., None] * np.array([6.5, 6.5, 6.0], dtype=np.float32)
        else:
            rgb += (curb_hi * curb_block)[..., None] * np.array([16.0, 14.0, 10.5], dtype=np.float32)
            rgb -= curb_sh[..., None] * np.array([22.0, 20.5, 18.5], dtype=np.float32)

        # Tactile asphalt aggregate grain + subtle tire-track sheen + weathered editorial lane dashes
        road_mask = m_road * (1.0 - m_fg * 0.85)
        scale_persp = 0.65 + 0.55 * u_r
        if eff_dark:
            # Wet obsidian micro-specular streaks (subtle horizontal wet reflection texture)
            wet_streak = _periodic_noise_2d(GH, TW, scale_x=max(26.0, TW / 24.0), scale_y=max(2.0, GH / 85.0), rng=rng, std=1.0)
            rgb += road_mask[..., None] * (
                (n_fine * 0.55 + n_mid * 0.40)[..., None] * scale_persp[..., None] * 2.4
                + np.clip(wet_streak, -0.8, 1.5)[..., None] * np.array([3.2, 3.6, 4.6], dtype=np.float32)
            )
        else:
            # Fine mineral asphalt aggregate + subtle sunlit wheel-track polish
            track_1 = np.exp(-(((vv - 0.56) / 0.045) ** 2))
            track_2 = np.exp(-(((vv - 0.75) / 0.050) ** 2))
            rgb += road_mask[..., None] * (
                (n_fine * 0.58 + n_mid * 0.42 + n_coarse * 0.25)[..., None] * scale_persp[..., None] * 4.4
                + (track_1 + track_2)[..., None] * 4.5
            )

        # Ultra-refined weathered heritage avenue center dashes (shows crisp horizontal speed lock!)
        lane_v = np.exp(-(((vv - 0.655) / 0.0115) ** 2))
        dash_phase = np.mod(theta * (5.0 / (2.0 * math.pi)), 1.0)
        dash_edge = np.clip((0.40 - np.abs(dash_phase - 0.50)) / 0.045, 0.0, 1.0)
        dash_edge = dash_edge * dash_edge * (3.0 - 2.0 * dash_edge)
        weather_wear = np.clip(0.76 + 0.16 * n_mid + 0.12 * n_fine, 0.42, 1.0)
        dash_mask = lane_v * dash_edge * weather_wear * road_mask
        if eff_dark:
            dash_col = np.array([72.0, 70.0, 66.0], dtype=np.float32)
            dash_op = 0.24
        else:
            dash_col = np.array([218.0, 210.0, 192.0], dtype=np.float32)
            dash_op = 0.26
        rgb = rgb * (1.0 - dash_mask[..., None] * dash_op) + dash_col[None, None, :] * (dash_mask[..., None] * dash_op)

        # Subtle foreground curb shoulder highlight
        fg_lip = np.exp(-(((vv - verge_v) / 0.012) ** 2))
        if eff_dark:
            rgb += fg_lip[..., None] * np.array([6.0, 5.5, 4.5], dtype=np.float32)
        else:
            rgb += fg_lip[..., None] * np.array([10.0, 9.0, 7.0], dtype=np.float32)

        glow_y = np.exp(-(((v - 0.44) / 0.34) ** 2)) * np.clip(v / 0.16, 0.0, 1.0)

    strip_u8 = np.clip(rgb + 0.5, 0.0, 255.0).astype(np.uint8)
    strip_pad = np.ascontiguousarray(np.concatenate([strip_u8[:, -1:, :], strip_u8, strip_u8[:, :1, :]], axis=1))
    return {
        "strip": strip_u8,
        "strip_pad": strip_pad,
        "alpha_1d": alpha_1d,
        "row_z": row_z,
        "glow_y": glow_y.astype(np.float32),
        "y_start_frac": float(y_start_frac),
        "GH": int(GH),
        "TW": int(TW),
    }


def _composite_diorama_ground_plane(
    canvas: np.ndarray,
    gp_white: Optional[Dict[str, Any]],
    gp_dark: Optional[Dict[str, Any]],
    cam: Dict[str, float],
    dark_weight: float,
    shake: Tuple[float, float],
    ground_kind: str = "auto",
    force_pil: bool = False,
) -> None:
    """Fast per-frame 3D perspective-scrolling ground/road compositor locked to `cam_x`, `pitch`, `y`, `z`.

    Samples ONLY the visible lower floor rows (`y ~ 0.76..1.00`) with sub-pixel horizontal wrap-safe
    `cv2.remap` (or vectorized NumPy fallback), crossfades day/night cleanly in `mix` mode, and adds
    screen-space golden/amber horizon ground reflection in dark/obsidian modes.
    """
    ref_gp = gp_white if gp_white is not None else gp_dark
    if ref_gp is None:
        return
    H, W = canvas.shape[:2]
    GH = int(ref_gp["GH"])
    TW = int(ref_gp["TW"])
    y_start_frac = float(ref_gp["y_start_frac"])

    # Dynamic vertical tracking locked subtly to camera pitch, y, z, and shake
    z_g = 0.80
    dz = cam["z"] - 1.0
    g_zoom = max(0.68, 1.0 + dz * (0.25 + 0.75 * z_g))
    pitch_shift = math.tan(math.radians(cam["pitch"])) * H * 0.35 * (0.30 + 0.70 * z_g)
    dy_g = (0.86 * H - H * 0.5) * (g_zoom - 1.0) - cam["y"] * H * z_g * g_zoom + pitch_shift + shake[1] * z_g
    dy_g = clamp(dy_g, -0.13 * H, 0.12 * H)

    y_top_px = int(round(y_start_frac * H + dy_g))
    dst_y0 = max(0, y_top_px)
    dst_y1 = H
    if dst_y1 <= dst_y0:
        return

    src_y0 = dst_y0 - y_top_px
    roi_h = dst_y1 - dst_y0
    if src_y0 >= GH:
        return
    if src_y0 + roi_h > GH:
        # Clamp gracefully at bottom if extreme pitch pushed past overscan
        src_rows = np.minimum(np.arange(src_y0, src_y0 + roi_h, dtype=np.int32), GH - 1)
    else:
        src_rows = np.arange(src_y0, src_y0 + roi_h, dtype=np.int32)

    row_z = ref_gp["row_z"][src_rows]
    alpha_r = ref_gp["alpha_1d"][src_rows]

    # Per-row perspective horizontal parallax scroll locked 1:1 to camera cam_x & yaw
    yaw_px = -math.tan(math.radians(cam["yaw"])) * W * 0.35
    row_shift = (
        (float(cam["x"]) * W * g_zoom - float(shake[0])) * row_z
        - yaw_px * (0.30 + 0.70 * row_z)
    ).astype(np.float32)

    xs = np.arange(W, dtype=np.float32)
    inv_gz = np.float32(1.0 / max(0.50, g_zoom))
    x_base = (xs - np.float32(W * 0.5)) * inv_gz + np.float32(W * 0.5)
    sx = np.mod(x_base[None, :] + row_shift[:, None], np.float32(TW))

    def _sample_strip(gp: Dict[str, Any]) -> np.ndarray:
        if cv2 is not None and not force_pil:
            map_x = (sx + np.float32(1.0)).astype(np.float32)
            map_y = np.broadcast_to(src_rows.astype(np.float32)[:, None], (roi_h, W))
            return cv2.remap(
                gp["strip_pad"],
                map_x,
                map_y,
                interpolation=cv2.INTER_LINEAR,
                borderMode=cv2.BORDER_REPLICATE,
            )
        col_i = np.mod(np.round(sx).astype(np.int32), TW)
        return gp["strip"][src_rows[:, None], col_i]

    dw = clamp(float(dark_weight), 0.0, 1.0)
    if ground_kind == "obsidian_road" and gp_dark is not None:
        sampled = _sample_strip(gp_dark)
        amber_w = 1.0
    elif gp_white is not None and gp_dark is not None:
        if dw <= 0.005:
            sampled = _sample_strip(gp_white)
        elif dw >= 0.995:
            sampled = _sample_strip(gp_dark)
        else:
            sw_roi = _sample_strip(gp_white)
            sd_roi = _sample_strip(gp_dark)
            if cv2 is not None and not force_pil:
                sampled = cv2.addWeighted(sw_roi, 1.0 - dw, sd_roi, dw, 0.0)
            else:
                w_q = np.uint16(int(round(dw * 256.0)))
                iw_q = np.uint16(256) - w_q
                sampled = (
                    (sw_roi.astype(np.uint16) * iw_q + sd_roi.astype(np.uint16) * w_q + np.uint16(128))
                    >> np.uint16(8)
                ).astype(np.uint8)
        amber_w = dw
    elif gp_dark is not None:
        sampled = _sample_strip(gp_dark)
        amber_w = 1.0
    else:
        sampled = _sample_strip(gp_white)  # type: ignore[arg-type]
        amber_w = 0.0

    # Screen-space warm golden/amber architectural reflection glow on wet dark/obsidian road
    if amber_w > 0.015:
        gx = np.exp(-(((xs / max(1.0, float(W)) - 0.50) / 0.44) ** 2)).astype(np.float32)
        gy = ref_gp["glow_y"][src_rows]
        glow_2d = (gy[:, None] * gx[None, :]) * np.float32(amber_w)
        # Modulate gently with wet pavement luma texture so amber shimmer feels organic as road scrolls
        tex_mod = 0.72 + 0.55 * (sampled[..., 2].astype(np.float32) * (1.0 / 38.0))
        tex_mod = np.clip(tex_mod, 0.65, 1.30)
        g_eff = glow_2d * tex_mod
        s_f = sampled.astype(np.float32)
        s_f[..., 0] += g_eff * np.float32(28.0)
        s_f[..., 1] += g_eff * np.float32(17.0)
        s_f[..., 2] += g_eff * np.float32(7.0)
        sampled = np.clip(s_f + np.float32(0.5), 0.0, 255.0).astype(np.uint8)

    # Fast composite: feather only the top mist rows (alpha < 0.996), direct copy on solid road rows!
    dst = canvas[dst_y0:dst_y1, :]
    solid_idx = np.where(alpha_r >= 0.996)[0]
    first_solid = int(solid_idx[0]) if len(solid_idx) > 0 else roi_h
    if first_solid > 0:
        a16 = np.clip(alpha_r[:first_solid] * 255.0 + 0.5, 0.0, 255.0).astype(np.uint16)[:, None, None]
        inv_a = np.uint16(255) - a16
        t_b = dst[:first_solid].astype(np.uint16) * inv_a + sampled[:first_solid].astype(np.uint16) * a16 + np.uint16(128)
        dst[:first_solid] = ((t_b + (t_b >> np.uint16(8))) >> np.uint16(8)).astype(np.uint8)
    if first_solid < roi_h:
        dst[first_solid:] = sampled[first_solid:]


def _build_contact_shadow(alpha_u8: np.ndarray, S: float) -> Tuple[np.ndarray, float]:
    """Build a soft, generously padded two-tier elliptical ambient-occlusion ground contact
    shadow mask (float32 in [0, 1]) measured from the sprite's real bottom contact footprint.
    Returns `(shadow_mask_f32, center_dx_px)`. Zero hard edges or clipped ovals.
    """
    info = _build_dual_contact_shadow(alpha_u8, S)
    if info is None:
        return np.zeros((12, 16), dtype=np.float32), 0.0
    combined = np.clip(0.68 * info["ao_mask"] + 0.32 * info["dir_mask"], 0.0, 1.0).astype(np.float32)
    return combined, float(info["center_dx"])


def _build_dual_contact_shadow(
    alpha_u8: np.ndarray,
    S: float,
    role: str = "",
) -> Optional[Dict[str, Any]]:
    """Compute a grounded dual-layer contact occlusion + soft directional ground shadow
    strictly aligned to the sprite's REAL non-transparent bottom pixels `[x_left, x_right]`
    and true bottom row `y_bot` (NEVER the padded transparent bounding box!).

    Returns dict with:
      - `ao_mask`: (mh, mw) float32 tight deep contact occlusion directly under tires/base
      - `dir_mask`: (mh, mw) float32 wider soft directional ground shadow shifted downward
      - `origin_x`, `origin_y`: pixel coordinates inside mask corresponding to `(contact_cx, y_bot)`
      - `contact_cx`: horizontal center of real bottom opaque span in unpadded sprite coords
      - `y_bot`: true lowest opaque pixel row in unpadded sprite coords
      - `center_dx`: `contact_cx - sw * 0.5`
      - `x_left`, `x_right`: real non-transparent bottom span in unpadded sprite coords
    """
    if alpha_u8 is None or alpha_u8.ndim != 2 or alpha_u8.size == 0:
        return None
    sh, sw = alpha_u8.shape[:2]
    ys = np.where(alpha_u8.max(axis=1) > 28)[0]
    if len(ys) == 0:
        ys = np.where(alpha_u8.max(axis=1) > 12)[0]
    if len(ys) == 0:
        return None

    y_top = int(ys[0])
    y_bot = int(ys[-1])
    vis_h = max(1, y_bot - y_top + 1)

    s_eff = max(0.35, float(S))
    role_l = (role or "").lower().strip()
    is_arch = role_l in ("building", "monument")
    is_veh = role_l == "vehicle"

    # Inspect strict bottom contact band so padded borders or upper wide canopies never inflate
    # the ground footprint; vehicles allow 18% bottom height so 3/4-angle rear tires stay grounded!
    band_frac = 0.18 if is_veh else 0.09
    band_cap = 64 if is_veh else 28
    band_h = max(3, min(band_cap, int(round(vis_h * band_frac))))
    y_band_top = max(y_top, y_bot - band_h + 1)
    band = alpha_u8[y_band_top:y_bot + 1, :]
    col_max = band.max(axis=0)
    xs = np.where(col_max > 28)[0]
    if len(xs) < 2:
        # Slight widening only if single-pixel point touches y_bot
        y_band_top2 = max(y_top, y_bot - max(band_h, int(round(vis_h * 0.20))) + 1)
        band = alpha_u8[y_band_top2:y_bot + 1, :]
        col_max = band.max(axis=0)
        xs = np.where(col_max > 24)[0]
    if len(xs) < 2:
        xs = np.where(alpha_u8.max(axis=0) > 24)[0]
    if len(xs) == 0:
        return None

    x_left = float(xs[0])
    x_right = float(xs[-1])
    contact_w = max(6.0, x_right - x_left + 1.0)
    contact_cx = 0.5 * (x_left + x_right)
    center_dx = contact_cx - float(sw) * 0.5

    # Perspective wheelbase contour for vehicles (follows exact tire contact line on 3/4 cars too!)
    veh_y_off_span: Optional[np.ndarray] = None
    max_rise_px = 0.0
    if is_veh and contact_w >= 16.0:
        il, ir = int(x_left), int(x_right)
        span_len = ir - il + 1
        sub_b = band[:, il:ir + 1] > 28
        has_c = sub_b.any(axis=0)
        if np.any(has_c):
            rev_c = np.argmax(sub_b[::-1, :], axis=0)
            col_ybot = (y_bot - rev_c).astype(np.float32)
            # Interpolate across any tiny gaps & apply gentle rolling bottom-envelope smoothing
            idx_all = np.arange(span_len, dtype=np.float32)
            valid_idx = idx_all[has_c]
            valid_y = col_ybot[has_c]
            y_interp = np.interp(idx_all, valid_idx, valid_y).astype(np.float32)
            # Fit smooth perspective baseline from left/mid/right lowest tire contact quartiles
            # blended with local tire contour so rear 3/4 wheel & front wheel BOTH stay planted!
            k_sm = max(5, int(round(span_len * 0.16)) | 1)
            k_sm = min(k_sm, max(5, (span_len // 2) | 1))
            ker_s = np.ones(k_sm, dtype=np.float32) / float(k_sm)
            y_sm = np.convolve(np.pad(y_interp, (k_sm // 2, k_sm // 2), mode="edge"), ker_s, mode="valid")[:span_len]
            # Keep contour clinging to tire bottoms (max of local y_interp and smoothed baseline)
            y_hull = np.maximum(y_sm, y_interp * 0.65 + y_sm * 0.35)
            y_off = np.clip(y_hull - float(y_bot), -float(band_h), 0.0).astype(np.float32)
            veh_y_off_span = y_off
            max_rise_px = float(-y_off.min())

    # Layer 1: Tight, deep contact occlusion right under actual bottom span [x_left, x_right]
    rx_tight = max(4.5, contact_w * (0.50 if is_arch else 0.485))
    ry_tight = clamp(contact_w * (0.036 if is_arch else 0.030), 2.4 * s_eff, 10.5 * s_eff)

    # Layer 2: Wider soft directional ground shadow offset downward onto perspective floor
    dx_dir = contact_w * (0.045 if is_arch else 0.035)
    dy_dir = ry_tight * 1.40 + (5.2 if is_arch else 4.2) * s_eff
    rx_wide = rx_tight * (1.28 if is_arch else 1.22)
    ry_wide = max(ry_tight * (2.75 if is_arch else 2.50), (13.0 if is_arch else 10.5) * s_eff)

    # Generous asymmetric padding so both AO and downward-shifted directional shadow fade cleanly to 0
    pad_l = int(math.ceil(max(rx_tight * 2.8, rx_wide * 2.7 - dx_dir))) + 4
    pad_r = int(math.ceil(max(rx_tight * 2.8, rx_wide * 2.7 + dx_dir))) + 4
    pad_t = int(math.ceil(max(ry_tight * 3.0, ry_wide * 2.5 - dy_dir) + max_rise_px)) + 4
    pad_b = int(math.ceil(max(ry_tight * 3.0, ry_wide * 2.7 + dy_dir))) + 4

    mw = max(16, pad_l + pad_r + 1)
    mh = max(12, pad_t + pad_b + 1)
    origin_x = float(pad_l)
    origin_y = float(pad_t)

    mx = (np.arange(mw, dtype=np.float32) - np.float32(origin_x))[None, :]
    my = (np.arange(mh, dtype=np.float32) - np.float32(origin_y))[:, None]

    # Sample real 1D bottom-contact opacity profile across [x_left .. x_right] so vehicles with
    # front/rear tires get extra-deep rubber contact under each tire plus cohesive underbody shadow!
    raw_prof = (col_max[int(x_left):int(x_right) + 1].astype(np.float32) * (1.0 / 255.0))
    if len(raw_prof) >= 4:
        k_len = max(3, int(round(len(raw_prof) * 0.12)) | 1)
        k_len = min(k_len, max(3, (len(raw_prof) // 2) | 1))
        ker = np.ones(k_len, dtype=np.float32) / float(k_len)
        prof_sm = np.convolve(np.pad(raw_prof, (k_len // 2, k_len // 2), mode="edge"), ker, mode="valid")[:len(raw_prof)]
        x_in_span = np.clip(mx[0] + np.float32(contact_cx - x_left), 0.0, float(len(raw_prof) - 1))
        prof_1d = np.interp(x_in_span, np.arange(len(raw_prof), dtype=np.float32), prof_sm).astype(np.float32)
        prof_mod = (0.64 + 0.36 * prof_1d)[None, :] if is_veh else (0.76 + 0.24 * prof_1d)[None, :]
        if veh_y_off_span is not None and len(veh_y_off_span) == len(raw_prof):
            y_off_1d = np.interp(x_in_span, np.arange(len(raw_prof), dtype=np.float32), veh_y_off_span).astype(np.float32)
            my_eff = my - y_off_1d[None, :]
        else:
            my_eff = my
    else:
        prof_mod = np.ones((1, mw), dtype=np.float32)
        my_eff = my

    r2_t = (mx / np.float32(rx_tight)) ** 2 + (my_eff / np.float32(ry_tight)) ** 2
    ao_mask = np.exp(-np.float32(2.60) * r2_t) * prof_mod
    ao_mask = np.where(ao_mask < 0.004, np.float32(0.0), np.clip(ao_mask, 0.0, 1.0)).astype(np.float32)

    r2_w = ((mx - np.float32(dx_dir)) / np.float32(rx_wide)) ** 2 + ((my_eff - np.float32(dy_dir)) / np.float32(ry_wide)) ** 2
    dir_mask = np.exp(-np.float32(1.55) * r2_w)
    dir_mask = np.where(dir_mask < 0.004, np.float32(0.0), np.clip(dir_mask, 0.0, 1.0)).astype(np.float32)

    return {
        "ao_mask": ao_mask,
        "dir_mask": dir_mask,
        "origin_x": origin_x,
        "origin_y": origin_y,
        "contact_cx": float(contact_cx),
        "y_bot": float(y_bot),
        "center_dx": float(center_dx),
        "x_left": float(x_left),
        "x_right": float(x_right),
        "contact_w": float(contact_w),
    }


def _detect_vehicle_wheels(rgba_u8: np.ndarray) -> List[Dict[str, Any]]:
    """Detect front & rear circular wheel hubs on side-profile or mild 3/4 vehicle cutouts.

    Extracts softly feathered circular wheel-hub patches (`r_spin = 0.76 * r`) ready for smooth
    in-arch rotation proportional to travel distance, and gracefully returns `[]` without glitches
    on extreme front-3/4 or head-on angles where wheels are heavily elliptical or misaligned.
    """
    if rgba_u8 is None or rgba_u8.ndim != 3 or rgba_u8.shape[2] < 4:
        return []
    sh, sw = rgba_u8.shape[:2]
    alpha = rgba_u8[..., 3]
    ys = np.where(alpha.max(axis=1) > 28)[0]
    xs = np.where(alpha.max(axis=0) > 28)[0]
    if len(ys) < 24 or len(xs) < 60:
        return []

    y0, y1 = int(ys[0]), int(ys[-1])
    x0, x1 = int(xs[0]), int(xs[-1])
    bw = x1 - x0 + 1
    bh = y1 - y0 + 1
    # Side or mild 3/4 car must be clearly wider than tall (reject head-on / extreme angles)
    if bw < 72 or bh < 32 or (bw / float(bh)) < 1.32:
        return []

    # Lowest opaque pixel row per column to locate tire contact lobes cleanly
    y_bot_col = np.full(sw, -1, dtype=np.int32)
    a_sub = alpha[y0:y1 + 1, x0:x1 + 1] > 120
    if not np.any(a_sub):
        a_sub = alpha[y0:y1 + 1, x0:x1 + 1] > 32
    has_px = a_sub.any(axis=0)
    rev_idx = np.argmax(a_sub[::-1, :], axis=0)
    y_bot_col[x0:x1 + 1] = np.where(has_px, y1 - rev_idx, -1)

    lx0, lx1 = x0 + int(round(0.06 * bw)), x0 + int(round(0.46 * bw))
    rx0, rx1 = x0 + int(round(0.54 * bw)), x0 + int(round(0.94 * bw))
    if lx1 <= lx0 + 6 or rx1 <= rx0 + 6:
        return []

    ly_slice = y_bot_col[lx0:lx1]
    ry_slice = y_bot_col[rx0:rx1]
    if ly_slice.max() < y0 + int(0.5 * bh) or ry_slice.max() < y0 + int(0.5 * bh):
        return []
    ly_max = int(ly_slice.max())
    ry_max = int(ry_slice.max())
    # Extreme perspective 3/4 view has one wheel much higher than the other -> skip cleanly!
    if abs(ly_max - ry_max) > max(6, int(round(0.11 * bh))):
        return []

    l_cols = np.where(ly_slice >= ly_max - max(4, int(round(0.06 * bh))))[0] + lx0
    r_cols = np.where(ry_slice >= ry_max - max(4, int(round(0.06 * bh))))[0] + rx0
    if len(l_cols) < 3 or len(r_cols) < 3:
        return []
    l_lobe_cx = float(0.5 * (l_cols[0] + l_cols[-1]))
    r_lobe_cx = float(0.5 * (r_cols[0] + r_cols[-1]))

    # Grayscale & gradients on full sprite
    rgb_f = rgba_u8[..., :3].astype(np.float32)
    luma = (0.299 * rgb_f[..., 0] + 0.587 * rgb_f[..., 1] + 0.114 * rgb_f[..., 2]).astype(np.float32)
    # Gradients via fast central differences
    gx = np.zeros_like(luma)
    gy = np.zeros_like(luma)
    gx[:, 1:-1] = 0.5 * (luma[:, 2:] - luma[:, :-2])
    gy[1:-1, :] = 0.5 * (luma[2:, :] - luma[:-2, :])

    r_min = max(7, int(round(0.11 * bh)))
    r_max = max(r_min + 4, int(round(min(0.32 * bh, 0.17 * bw))))

    # Collect Hough circle candidates from lower half (if cv2 available) + lobe-guided grid
    cands_l: List[Tuple[float, float, float]] = []
    cands_r: List[Tuple[float, float, float]] = []
    if cv2 is not None:
        y_crop = max(y0, y0 + int(round(0.40 * bh)))
        g_u8 = np.clip(luma[y_crop:y1 + 1, x0:x1 + 1], 0.0, 255.0).astype(np.uint8)
        g_blur = cv2.GaussianBlur(g_u8, (5, 5), 1.1)
        circles = cv2.HoughCircles(
            g_blur,
            cv2.HOUGH_GRADIENT,
            dp=1.2,
            minDist=max(14, int(round(0.24 * bw))),
            param1=85,
            param2=18,
            minRadius=r_min,
            maxRadius=r_max,
        )
        if circles is not None and len(circles) > 0:
            for c in circles[0]:
                cx_h = float(c[0]) + x0
                cy_h = float(c[1]) + y_crop
                r_h = float(c[2])
                if lx0 <= cx_h <= lx1:
                    cands_l.append((cx_h, cy_h, r_h))
                elif rx0 <= cx_h <= rx1:
                    cands_r.append((cx_h, cy_h, r_h))

    # Add lobe-anchored candidates so clean/stylized or shadowed wheels are also found accurately
    r_grid = np.linspace(float(max(r_min, int(0.13 * bh))), float(min(r_max, int(0.28 * bh))), 7)
    dx_grid = (-0.03 * bw, 0.0, 0.03 * bw)
    for r_g in r_grid:
        for dx_g in dx_grid:
            cands_l.append((l_lobe_cx + dx_g, float(ly_max) - float(r_g), float(r_g)))
            cands_r.append((r_lobe_cx + dx_g, float(ry_max) - float(r_g), float(r_g)))

    angles = np.linspace(0.0, 2.0 * math.pi, 24, endpoint=False, dtype=np.float32)
    cos_a = np.cos(angles)
    sin_a = np.sin(angles)

    def _score_candidate(cx: float, cy: float, r: float, z_y_max: int) -> float:
        if r < r_min or r > r_max:
            return -1.0
        if abs((cy + r) - float(z_y_max)) > max(6.0, 0.12 * bh):
            return -1.0
        ix0 = max(0, int(math.floor(cx - 1.25 * r)))
        ix1 = min(sw, int(math.ceil(cx + 1.25 * r)) + 1)
        iy0 = max(0, int(math.floor(cy - 1.15 * r)))
        iy1 = min(sh, int(math.ceil(cy + 1.15 * r)) + 1)
        if ix1 - ix0 < 10 or iy1 - iy0 < 10:
            return -1.0

        yy_p, xx_p = np.mgrid[iy0:iy1, ix0:ix1].astype(np.float32)
        dist = np.hypot(xx_p - np.float32(cx), yy_p - np.float32(cy))
        a_patch = alpha[iy0:iy1, ix0:ix1]
        l_patch = luma[iy0:iy1, ix0:ix1]

        # Must be solidly opaque inside the wheel disk (no transparent cutouts inside hub!)
        in_hub = dist <= (0.68 * r)
        if not np.any(in_hub) or float(a_patch[in_hub].mean()) < 225.0:
            return -1.0

        tire_ring = (dist >= (0.64 * r)) & (dist <= (0.98 * r)) & (a_patch > 140)
        hub_disk = (dist <= (0.56 * r)) & (a_patch > 140)
        if int(tire_ring.sum()) < 16 or int(hub_disk.sum()) < 12:
            return -1.0

        l_tire = float(l_patch[tire_ring].mean())
        l_hub = float(l_patch[hub_disk].mean())
        s_hub = float(l_patch[hub_disk].std())

        # Tire should be dark rubber (or at least noticeably darker than hub/body)
        if l_tire > 125.0:
            return -1.0

        # CRITICAL Ellipticity / Front-3/4 Guard:
        # Check horizontal vs vertical span of the dark rubber tire ring around (cx, cy)!
        dark_thr = min(115.0, l_tire + 26.0)
        dark_mask = (dist <= (1.22 * r)) & (a_patch > 140) & (l_patch <= dark_thr)
        if int(dark_mask.sum()) < 20:
            return -1.0
        dy_pts = yy_p[dark_mask]
        dx_pts = xx_p[dark_mask]
        span_x = float(np.percentile(dx_pts, 95) - np.percentile(dx_pts, 5))
        span_y = float(np.percentile(dy_pts, 95) - np.percentile(dy_pts, 5))
        if span_y < 6.0:
            return -1.0
        ellip_ratio = span_x / span_y
        # True circular side-view wheel has ratio ~0.85..1.18; extreme front-3/4 elliptical wheel has <0.74!
        if ellip_ratio < 0.76 or ellip_ratio > 1.32:
            return -1.0

        # Quadrant symmetry guard at r_ring = 0.80 * r (catches narrow vertical ellipses & half-hidden wheels!)
        q_ok = 0
        for qdx, qdy in ((-0.80 * r, 0.0), (0.80 * r, 0.0), (0.0, -0.80 * r), (0.0, 0.80 * r)):
            qx = int(round(cx + qdx))
            qy = int(round(cy + qdy))
            if 1 <= qx < sw - 1 and 1 <= qy < sh - 1:
                if alpha[qy, qx] > 128 and float(luma[qy - 1:qy + 2, qx - 1:qx + 2].mean()) <= dark_thr + 12.0:
                    q_ok += 1
        if q_ok < 3:
            return -1.0

        # Radial circular gradient support on rim ring (0.58*r) and outer tire ring (0.94*r)
        rad_score = 0.0
        for r_ring, wt in ((0.58 * r, 1.0), (0.94 * r, 0.7)):
            rx_s = np.clip(np.round(cx + cos_a * r_ring).astype(np.int32), 0, sw - 1)
            ry_s = np.clip(np.round(cy + sin_a * r_ring).astype(np.int32), 0, sh - 1)
            rad_g = np.abs(gx[ry_s, rx_s] * cos_a + gy[ry_s, rx_s] * sin_a)
            rad_score += float(rad_g.mean()) * wt

        contrast = max(0.0, l_hub - l_tire)
        dark_bonus = max(0.0, 95.0 - l_tire) * 0.45
        circ_bonus = max(0.0, 1.0 - abs(ellip_ratio - 1.0) * 3.0) * 18.0
        score = contrast * 0.90 + s_hub * 0.45 + rad_score * 0.75 + dark_bonus + circ_bonus
        return score if (contrast >= 10.0 or rad_score >= 12.0 or s_hub >= 10.0) else -1.0

    best_l: Optional[Tuple[float, float, float, float]] = None
    for cx_c, cy_c, r_c in cands_l:
        sc = _score_candidate(cx_c, cy_c, r_c, ly_max)
        if sc > 22.0 and (best_l is None or sc > best_l[3]):
            best_l = (cx_c, cy_c, r_c, sc)

    best_r: Optional[Tuple[float, float, float, float]] = None
    for cx_c, cy_c, r_c in cands_r:
        sc = _score_candidate(cx_c, cy_c, r_c, ry_max)
        if sc > 22.0 and (best_r is None or sc > best_r[3]):
            best_r = (cx_c, cy_c, r_c, sc)

    if best_l is None or best_r is None:
        return []

    cx1, cy1, r1, _ = best_l
    cx2, cy2, r2, _ = best_r
    # Strict pair geometry verification (guarantees both wheels belong to the same clean side profile)
    sep = cx2 - cx1
    if sep < 0.30 * bw or sep > 0.84 * bw:
        return []
    if abs(cy2 - cy1) > max(6.0, 0.09 * bh):
        return []
    if min(r1, r2) / max(1e-4, max(r1, r2)) < 0.78:
        return []

    out_wheels: List[Dict[str, Any]] = []
    for cx_w, cy_w, r_w in ((cx1, cy1, r1), (cx2, cy2, r2)):
        # Spin inner rim + sidewall cleanly inside wheel arch (`r_spin = 0.78 * r`, feathered 0.62..0.78)
        # so the car's painted fender arch is NEVER clipped or torn!
        r_outer = max(6, int(math.ceil(r_w * 0.78)))
        d_px = r_outer * 2 + 1
        patch = np.zeros((d_px, d_px, 4), dtype=np.uint8)
        icx = int(round(cx_w))
        icy = int(round(cy_w))
        sx0 = max(0, icx - r_outer)
        sy0 = max(0, icy - r_outer)
        sx1 = min(sw, icx + r_outer + 1)
        sy1 = min(sh, icy + r_outer + 1)
        dx0 = sx0 - (icx - r_outer)
        dy0 = sy0 - (icy - r_outer)
        patch[dy0:dy0 + (sy1 - sy0), dx0:dx0 + (sx1 - sx0), :] = rgba_u8[sy0:sy1, sx0:sx1, :]

        py_g, px_g = np.mgrid[0:d_px, 0:d_px].astype(np.float32)
        dist_p = np.hypot(px_g - np.float32(r_outer), py_g - np.float32(r_outer))
        r_in = np.float32(r_w * 0.60)
        r_out = np.float32(max(r_in + 1.5, r_w * 0.78))
        u_f = np.clip((r_out - dist_p) / np.maximum(np.float32(1.0), r_out - r_in), 0.0, 1.0)
        w_rad = u_f * u_f * (3.0 - 2.0 * u_f)
        patch[..., 3] = np.clip(patch[..., 3].astype(np.float32) * w_rad + 0.5, 0.0, 255.0).astype(np.uint8)
        patch_pm = _clean_and_premultiply(patch, alpha_thresh=4)
        out_wheels.append(
            {
                "cx_rel": float(icx) - float(sw) * 0.5,
                "cy_rel": float(icy) - float(sh) * 0.5,
                "radius_px": float(r_w),
                "patch_pm": patch_pm,
            }
        )
    return out_wheels


def _eval_diorama_entrance(
    spec: Dict[str, Any],
    dt: float,
    dur: float,
    S: float,
) -> Tuple[float, float, float]:
    """Evaluate optional `fade_in` / `pop_in` entrance -> `(alpha_mult, scale_mult, rise_px)`."""
    alpha_m = 1.0
    scale_m = 1.0
    rise_px = 0.0

    def _parse_timing(raw: Any, def_dur: float) -> Optional[Tuple[float, float]]:
        if raw is None or raw is False:
            return None
        if raw is True:
            return 0.0, def_dur
        if isinstance(raw, (int, float)):
            v = float(raw)
            at_s = v * dur if 0.0 <= v <= 1.0 else v
            return at_s, def_dur
        if isinstance(raw, dict):
            if "at_s" in raw:
                at_s = float(raw["at_s"])
            else:
                v = float(raw.get("at", raw.get("t", 0.0)))
                at_s = v * dur if 0.0 <= v <= 1.0 else v
            d_s = max(0.05, float(raw.get("dur", raw.get("duration", def_dur))))
            return at_s, d_s
        return None

    fi = _parse_timing(spec.get("fade_in"), 0.42)
    if fi is not None:
        at_s, d_s = fi
        u = clamp((dt - at_s) / d_s, 0.0, 1.0)
        alpha_m *= ease_out_cubic(u)

    pi = _parse_timing(spec.get("pop_in"), 0.48)
    if pi is not None:
        at_s, d_s = pi
        u = clamp((dt - at_s) / d_s, 0.0, 1.0)
        if u <= 0.0:
            return 0.0, 0.82, 20.0 * S
        alpha_m *= ease_out_cubic(min(1.0, u * 1.45))
        # Smooth spring-settle pop: 0.82 -> 1.025 -> 1.00
        if u < 0.72:
            e1 = ease_out_cubic(u / 0.72)
            scale_m *= 0.82 + 0.205 * e1
        else:
            e2 = ease_smoothstep((u - 0.72) / 0.28)
            scale_m *= 1.025 - 0.025 * e2
        rise_px += (1.0 - ease_out_cubic(u)) * 18.0 * S

    return alpha_m, scale_m, rise_px


def _anchor_in_sprite(anchor: str, sw: int, sh: int, pad: int = 0) -> Tuple[float, float]:
    """Compute anchor point (ax, ay) in padded sprite pixel coordinates."""
    iw = max(1, sw - 2 * pad)
    ih = max(1, sh - 2 * pad)
    a = (anchor or "bottom_center").lower().strip()
    if a in ("center", "mid", "middle"):
        return pad + iw * 0.5, pad + ih * 0.5
    if a in ("top_center", "top"):
        return pad + iw * 0.5, float(pad)
    if a == "bottom_left":
        return float(pad), pad + float(ih)
    if a == "bottom_right":
        return pad + float(iw), pad + float(ih)
    if a == "top_left":
        return float(pad), float(pad)
    if a == "top_right":
        return pad + float(iw), float(pad)
    return pad + iw * 0.5, pad + float(ih)


def _apply_ground_fade(rgba_u8: np.ndarray, frac: float = 0.22) -> np.ndarray:
    """Softly feather the bottom edge of a horizon/mountain/skyline sprite into transparency
    using a smoothstep ramp so bases melt organically into the cream/obsidian mist floor with
    ZERO hard rectangular bottom edges.
    """
    if rgba_u8.ndim != 3 or rgba_u8.shape[2] < 4 or rgba_u8.shape[0] < 4:
        return rgba_u8
    alpha = rgba_u8[..., 3]
    ys = np.where(alpha.max(axis=1) > 16)[0]
    if len(ys) == 0:
        return rgba_u8
    y_top = int(ys[0])
    y_bot = int(ys[-1])
    vis_h = max(1, y_bot - y_top + 1)
    fade_h = max(8, int(round(vis_h * clamp(float(frac), 0.04, 0.55))))
    y_start = max(0, y_bot - fade_h + 1)
    span = max(1, y_bot - y_start)
    row_idx = np.arange(y_start, y_bot + 1, dtype=np.float32)
    u = np.clip((float(y_bot) - row_idx) / float(span), 0.0, 1.0)
    w = u * u * (3.0 - 2.0 * u)
    out = rgba_u8.copy()
    out[y_start:y_bot + 1, :, 3] = np.clip(
        out[y_start:y_bot + 1, :, 3].astype(np.float32) * w[:, None] + 0.5, 0.0, 255.0
    ).astype(np.uint8)
    if y_bot + 1 < out.shape[0]:
        out[y_bot + 1:, :, 3] = 0
    return out


def _build_mirror_tile_x(rgba_u8: np.ndarray, max_w: int = 3072) -> np.ndarray:
    """Build a mirror-seamless periodic horizontal tile `[A, flip_h(A)]` (dropping the single
    duplicate seam columns so both internal and wraparound joins have C0 symmetry and ZERO
    vertical seam during wide 3D camera pans).
    """
    h, w = rgba_u8.shape[:2]
    if w < 2:
        return rgba_u8
    max_single = max(64, int(max_w) // 2)
    base = rgba_u8
    if w > max_single:
        if cv2 is not None:
            base = cv2.resize(base, (max_single, h), interpolation=cv2.INTER_AREA)
        else:
            base = np.asarray(
                Image.fromarray(base, mode="RGBA").resize((max_single, h), Image.Resampling.LANCZOS),
                dtype=np.uint8,
            )
        w = base.shape[1]
    if w >= 4:
        mirror = base[:, -2:0:-1, :]
    else:
        mirror = base[:, ::-1, :]
    return np.ascontiguousarray(np.concatenate([base, mirror], axis=1))


def _composite_diorama_tiled(
    canvas: np.ndarray,
    sprite_pm: np.ndarray,
    screen_x: float,
    screen_y: float,
    scale_x: float,
    scale_y: float,
    anchor: str,
    pad_px: int,
    opacity: float,
    match_mode: bool,
    dark_weight: float,
    force_pil: bool = False,
) -> None:
    """Single-pass zero-seam periodic horizontal compositing for tiled sky/cloud/horizon strips.
    Uses 1-column horizontal wrap padding so bilinear filtering across the tile boundary never
    fades to transparent or creates a 1px vertical seam.
    """
    if opacity <= 1e-3 or scale_x <= 1e-4 or scale_y <= 1e-4:
        return
    H, W = canvas.shape[:2]
    sh, sw = sprite_pm.shape[:2]
    if sh <= 0 or sw <= 1:
        return

    ax, ay = _anchor_in_sprite(anchor, sw, sh, pad=pad_px)
    m02 = screen_x - ax * scale_x
    m12 = screen_y - ay * scale_y

    y0 = max(0, int(math.floor(m12)) - 1)
    y1 = min(H, int(math.ceil(m12 + sh * scale_y)) + 1)
    if y1 <= y0:
        return
    roi_h = y1 - y0

    if cv2 is not None and not force_pil:
        sp_wrap = np.concatenate([sprite_pm[:, -1:, :], sprite_pm, sprite_pm[:, :1, :]], axis=1)
        xs = np.arange(W, dtype=np.float32)
        sx = (xs - np.float32(m02)) / np.float32(scale_x)
        sx_mod = np.mod(sx, np.float32(sw))
        sx_mod = np.where(sx_mod >= np.float32(sw), np.float32(0.0), sx_mod) + np.float32(1.0)
        ys = np.arange(y0, y1, dtype=np.float32)
        sy = (ys - np.float32(m12)) / np.float32(scale_y)
        map_x = np.broadcast_to(sx_mod[None, :], (roi_h, W)).copy()
        map_y = np.broadcast_to(sy[:, None], (roi_h, W)).copy()
        warped = cv2.remap(
            sp_wrap,
            map_x,
            map_y,
            interpolation=cv2.INTER_LINEAR,
            borderMode=cv2.BORDER_CONSTANT,
            borderValue=(0, 0, 0, 0),
        )
    else:
        tw_i = max(2, int(round(sw * scale_x)))
        th_i = max(1, int(round(sh * scale_y)))
        pil_s = Image.fromarray(sprite_pm, mode="RGBA").resize((tw_i, th_i), Image.Resampling.BILINEAR)
        arr_s = np.asarray(pil_s, dtype=np.uint8)
        warped = np.zeros((roi_h, W, 4), dtype=np.uint8)
        y_off = int(round(m12))
        sy0 = max(0, y0 - y_off)
        sy1 = min(th_i, y1 - y_off)
        if sy1 > sy0:
            dy0 = (y_off + sy0) - y0
            dy1 = dy0 + (sy1 - sy0)
            x_off = int(round(m02))
            idx_x = (np.arange(W, dtype=np.int32) - x_off) % tw_i
            warped[dy0:dy1, :, :] = arr_s[sy0:sy1, idx_x, :]

    dst = canvas[y0:y1, :]
    if not match_mode:
        a16 = warped[..., 3:4].astype(np.uint16)
        pm16 = warped[..., :3].astype(np.uint16)
        if opacity < 0.999:
            op_q = np.uint16(int(round(clamp(opacity, 0.0, 1.0) * 256.0)))
            a16 = (a16 * op_q + np.uint16(128)) >> np.uint16(8)
            pm16 = (pm16 * op_q + np.uint16(128)) >> np.uint16(8)
        inv_a = np.uint16(255) - a16
        t_val = dst.astype(np.uint16) * inv_a + np.uint16(128)
        blended = ((t_val + (t_val >> np.uint16(8))) >> np.uint16(8)) + pm16
        np.minimum(blended, np.uint16(255), out=blended)
        dst[:] = blended.astype(np.uint8)
        return

    dw = clamp(dark_weight, 0.0, 1.0)
    a_f = warped[..., 3:4].astype(np.float32) * (1.0 / 255.0)
    pm_rgb = warped[..., :3].astype(np.float32)
    gain = np.array(
        [
            1.02 * (1.0 - dw) + 0.77 * dw,
            1.01 * (1.0 - dw) + 0.76 * dw,
            0.98 * (1.0 - dw) + 0.82 * dw,
        ],
        dtype=np.float32,
    )
    bias = np.array(
        [
            3.5 * (1.0 - dw) + 5.0 * dw,
            2.0 * (1.0 - dw) + 3.0 * dw,
            -1.0 * (1.0 - dw) + 7.0 * dw,
        ],
        dtype=np.float32,
    )
    pm_rgb = np.clip(pm_rgb * gain + a_f * bias, 0.0, a_f * 255.0)
    if opacity < 0.999:
        op_f = np.float32(opacity)
        a_f *= op_f
        pm_rgb *= op_f
    out_f = dst.astype(np.float32) * (1.0 - a_f) + pm_rgb
    dst[:] = np.clip(out_f + 0.5, 0.0, 255.0).astype(np.uint8)


def _composite_diorama_sprite(
    canvas: np.ndarray,
    sprite_pm: np.ndarray,
    screen_x: float,
    screen_y: float,
    scale_x: float,
    scale_y: float,
    angle_deg: float,
    anchor: str,
    pivot: str,
    pad_px: int,
    opacity: float,
    match_mode: bool,
    dark_weight: float,
    force_pil: bool = False,
    hero_rim: bool = False,
    S: float = 1.0,
) -> None:
    """Fast ROI affine-warp + premultiplied Porter-Duff composite of a diorama sprite onto uint8 RGB `canvas`."""
    if opacity <= 1e-3 or scale_x <= 1e-4 or scale_y <= 1e-4:
        return
    H, W = canvas.shape[:2]
    sh, sw = sprite_pm.shape[:2]
    if sh <= 0 or sw <= 0:
        return

    ax, ay = _anchor_in_sprite(anchor, sw, sh, pad=pad_px)
    if pivot == "bottom_center":
        ih = max(1, sh - 2 * pad_px)
        px_s = pad_px + (sw - 2 * pad_px) * 0.5
        py_s = pad_px + ih * 0.98
    elif pivot == "center":
        px_s = sw * 0.5
        py_s = sh * 0.5
    else:
        px_s, py_s = ax, ay

    px_d = screen_x + (px_s - ax) * scale_x
    py_d = screen_y + (py_s - ay) * scale_y

    rad = math.radians(angle_deg)
    ca = math.cos(rad)
    sa = math.sin(rad)
    m00 = ca * scale_x
    m01 = -sa * scale_y
    m10 = sa * scale_x
    m11 = ca * scale_y
    m02 = px_d - (m00 * px_s + m01 * py_s)
    m12 = py_d - (m10 * px_s + m11 * py_s)

    # Tight viewport-clipped ROI via transformed corners
    c0x, c0y = m02, m12
    c1x, c1y = m00 * sw + m02, m10 * sw + m12
    c2x, c2y = m01 * sh + m02, m11 * sh + m12
    c3x, c3y = m00 * sw + m01 * sh + m02, m10 * sw + m11 * sh + m12

    x0 = max(0, int(math.floor(min(c0x, c1x, c2x, c3x))) - 1)
    x1 = min(W, int(math.ceil(max(c0x, c1x, c2x, c3x))) + 1)
    y0 = max(0, int(math.floor(min(c0y, c1y, c2y, c3y))) - 1)
    y1 = min(H, int(math.ceil(max(c0y, c1y, c2y, c3y))) + 1)
    if x1 <= x0 or y1 <= y0:
        return

    roi_w = x1 - x0
    roi_h = y1 - y0
    M_roi = np.array([[m00, m01, m02 - x0], [m10, m11, m12 - y0]], dtype=np.float64)
    warped = warp_plane(sprite_pm, True, M_roi, roi_w, roi_h, reflect_border=False, force_pil=force_pil)

    dst = canvas[y0:y1, x0:x1]
    if not match_mode:
        a16 = warped[..., 3:4].astype(np.uint16)
        pm16 = warped[..., :3].astype(np.uint16)
        if opacity < 0.999:
            op_q = np.uint16(int(round(clamp(opacity, 0.0, 1.0) * 256.0)))
            a16 = (a16 * op_q + np.uint16(128)) >> np.uint16(8)
            pm16 = (pm16 * op_q + np.uint16(128)) >> np.uint16(8)
        inv_a = np.uint16(255) - a16
        t = dst.astype(np.uint16) * inv_a + np.uint16(128)
        blended = ((t + (t >> np.uint16(8))) >> np.uint16(8)) + pm16
        np.minimum(blended, np.uint16(255), out=blended)
        dst[:] = blended.astype(np.uint8)
        return

    # Dynamic white/dark/mix lighting harmony tint inside tight ROI
    dw = clamp(dark_weight, 0.0, 1.0)
    a_u8 = warped[..., 3]
    a_f = a_u8.astype(np.float32)[..., None] * (1.0 / 255.0)
    pm_rgb = warped[..., :3].astype(np.float32)

    if hero_rim:
        # Subtle photographic hero/character tone match + cinema atmospheric edge wrap (max 12-15% intensity
        # so skin tones and faces stay 100% crisp, natural, and photographic -- NEVER muddy or neon!)
        gain = np.array(
            [
                1.015 * (1.0 - dw) + 0.875 * dw,
                1.005 * (1.0 - dw) + 0.870 * dw,
                0.988 * (1.0 - dw) + 0.905 * dw,
            ],
            dtype=np.float32,
        )
        bias = np.array(
            [
                2.2 * (1.0 - dw) + 2.0 * dw,
                1.4 * (1.0 - dw) + 1.5 * dw,
                -0.6 * (1.0 - dw) + 4.0 * dw,
            ],
            dtype=np.float32,
        )
        pm_rgb = np.clip(pm_rgb * gain + a_f * bias, 0.0, a_f * 255.0)

        # Gentle shadow black-point harmony (max 12% blend strictly on deep shadows luma < 0.28)
        lum_unp = (0.299 * pm_rgb[..., 0] + 0.587 * pm_rgb[..., 1] + 0.114 * pm_rgb[..., 2]) / np.maximum(
            a_f[..., 0] * 255.0, np.float32(1e-4)
        )
        sh_w = np.clip((np.float32(0.28) - lum_unp) / np.float32(0.28), 0.0, 1.0)[..., None] * np.float32(0.12)
        bp_col = np.array(
            [
                18.0 * (1.0 - dw) + 10.0 * dw,
                17.0 * (1.0 - dw) + 13.0 * dw,
                15.0 * (1.0 - dw) + 20.0 * dw,
            ],
            dtype=np.float32,
        )
        pm_rgb = pm_rgb * (np.float32(1.0) - sh_w) + (a_f * bp_col) * sh_w

        # Delicate inner-silhouette atmospheric light wrap (3-5px inner rim ONLY, capped at 14% intensity)
        rim_sig = max(1.6, 3.0 * max(0.35, float(S)))
        a_blur = _gaussian_blur_arr(a_u8, rim_sig).astype(np.float32)[..., None] * (1.0 / 255.0)
        inner_rim = np.clip((a_f - a_blur) * np.float32(2.4), 0.0, 1.0) * np.float32(0.14)
        rim_col = np.array(
            [
                248.0 * (1.0 - dw) + 196.0 * dw,
                240.0 * (1.0 - dw) + 162.0 * dw,
                222.0 * (1.0 - dw) + 118.0 * dw,
            ],
            dtype=np.float32,
        )
        pm_rgb = np.clip(pm_rgb * (np.float32(1.0) - inner_rim) + (a_f * rim_col) * inner_rim, 0.0, a_f * 255.0)
    else:
        gain = np.array(
            [
                1.02 * (1.0 - dw) + 0.77 * dw,
                1.01 * (1.0 - dw) + 0.76 * dw,
                0.98 * (1.0 - dw) + 0.82 * dw,
            ],
            dtype=np.float32,
        )
        bias = np.array(
            [
                3.5 * (1.0 - dw) + 5.0 * dw,
                2.0 * (1.0 - dw) + 3.0 * dw,
                -1.0 * (1.0 - dw) + 7.0 * dw,
            ],
            dtype=np.float32,
        )
        pm_rgb = np.clip(pm_rgb * gain + a_f * bias, 0.0, a_f * 255.0)

    if opacity < 0.999:
        op_f = np.float32(opacity)
        a_f *= op_f
        pm_rgb *= op_f
    out_f = dst.astype(np.float32) * (1.0 - a_f) + pm_rgb
    dst[:] = np.clip(out_f + 0.5, 0.0, 255.0).astype(np.uint8)


def _blit_dual_contact_shadow(
    canvas: np.ndarray,
    shadow_info: Dict[str, Any],
    cx: float,
    cy: float,
    scale_x: float,
    scale_y: float,
    opacity: float,
    dark_weight: float,
) -> None:
    """Blit grounded dual-layer contact occlusion + soft directional ground shadow onto `canvas`.

    Uses multiplicative texture-preserving darkening + subtle warm/obsidian tint so real asphalt
    and travertine micro-grain stay visible inside the shadow while tires/buildings plant solidly.
    """
    if opacity <= 1e-3 or scale_x <= 1e-3 or scale_y <= 1e-3:
        return
    ao_m = shadow_info["ao_mask"]
    dir_m = shadow_info["dir_mask"]
    H, W = canvas.shape[:2]
    mh, mw = ao_m.shape[:2]
    tw = max(4, int(round(mw * scale_x)))
    th = max(3, int(round(mh * scale_y)))

    ox_s = float(shadow_info["origin_x"]) * (tw / float(max(1, mw)))
    oy_s = float(shadow_info["origin_y"]) * (th / float(max(1, mh)))
    x0_raw = int(round(cx - ox_s))
    y0_raw = int(round(cy - oy_s))
    dx0 = max(0, x0_raw)
    dy0 = max(0, y0_raw)
    dx1 = min(W, x0_raw + tw)
    dy1 = min(H, y0_raw + th)
    if dx1 <= dx0 or dy1 <= dy0:
        return

    if tw != mw or th != mh:
        if cv2 is not None:
            ao_sc = cv2.resize(ao_m, (tw, th), interpolation=cv2.INTER_LINEAR)
            dir_sc = cv2.resize(dir_m, (tw, th), interpolation=cv2.INTER_LINEAR)
        else:
            ao_u8 = np.clip(ao_m * 255.0, 0, 255).astype(np.uint8)
            dir_u8 = np.clip(dir_m * 255.0, 0, 255).astype(np.uint8)
            ao_sc = np.asarray(Image.fromarray(ao_u8).resize((tw, th), Image.Resampling.BILINEAR), np.float32) / 255.0
            dir_sc = np.asarray(Image.fromarray(dir_u8).resize((tw, th), Image.Resampling.BILINEAR), np.float32) / 255.0
    else:
        ao_sc = ao_m
        dir_sc = dir_m

    sx0 = dx0 - x0_raw
    sy0 = dy0 - y0_raw
    rh = dy1 - dy0
    rw = dx1 - dx0
    ao_roi = ao_sc[sy0:sy0 + rh, sx0:sx0 + rw]
    dir_roi = dir_sc[sy0:sy0 + rh, sx0:sx0 + rw]

    dw = clamp(float(dark_weight), 0.0, 1.0)
    op = clamp(float(opacity), 0.0, 1.0)
    peak_ao = (0.64 * (1.0 - dw) + 0.80 * dw) * op
    peak_dir = (0.28 * (1.0 - dw) + 0.42 * dw) * op

    sh_ao = np.clip(ao_roi * np.float32(peak_ao), 0.0, 0.92)
    sh_dir = np.clip(dir_roi * np.float32(peak_dir), 0.0, 0.80)
    # Smooth Porter-Duff union: deep occlusion right under tires/base + soft directional floor shadow
    sh_tot = (np.float32(1.0) - (np.float32(1.0) - sh_ao) * (np.float32(1.0) - sh_dir))[..., None]

    # Multiplicative darkening preserves real asphalt/stone micro-grain inside the shadow!
    sh_tint = np.array(
        [
            38.0 * (1.0 - dw) + 3.0 * dw,
            32.0 * (1.0 - dw) + 4.0 * dw,
            26.0 * (1.0 - dw) + 8.0 * dw,
        ],
        dtype=np.float32,
    )
    dst = canvas[dy0:dy1, dx0:dx1]
    dst_f = dst.astype(np.float32)
    # 86% multiplicative darkening + 14% subtle warm/cool shadow tint
    out_f = dst_f * (np.float32(1.0) - sh_tot * np.float32(0.86)) + sh_tint[None, None, :] * (sh_tot * np.float32(0.14))
    dst[:] = np.clip(out_f + np.float32(0.5), 0.0, 255.0).astype(np.uint8)


def _blit_contact_shadow(
    canvas: np.ndarray,
    mask_f32: np.ndarray,
    cx: float,
    cy: float,
    scale_x: float,
    scale_y: float,
    opacity: float,
    dark_weight: float,
) -> None:
    """Blit a precomputed soft elliptical ambient-occlusion ground shadow onto uint8 RGB `canvas`."""
    if opacity <= 1e-3 or scale_x <= 1e-3 or scale_y <= 1e-3:
        return
    H, W = canvas.shape[:2]
    mh, mw = mask_f32.shape[:2]
    tw = max(4, int(round(mw * scale_x)))
    th = max(3, int(round(mh * scale_y)))

    x0_raw = int(round(cx - tw * 0.5))
    y0_raw = int(round(cy - th * 0.5))
    dx0 = max(0, x0_raw)
    dy0 = max(0, y0_raw)
    dx1 = min(W, x0_raw + tw)
    dy1 = min(H, y0_raw + th)
    if dx1 <= dx0 or dy1 <= dy0:
        return

    if tw != mw or th != mh:
        if cv2 is not None:
            m_scaled = cv2.resize(mask_f32, (tw, th), interpolation=cv2.INTER_LINEAR)
        else:
            u8 = np.clip(mask_f32 * 255.0, 0, 255).astype(np.uint8)
            m_scaled = np.asarray(Image.fromarray(u8).resize((tw, th), Image.Resampling.BILINEAR), np.float32) / 255.0
    else:
        m_scaled = mask_f32

    sx0 = dx0 - x0_raw
    sy0 = dy0 - y0_raw
    m_roi = m_scaled[sy0:sy0 + (dy1 - dy0), sx0:sx0 + (dx1 - dx0)]

    dw = clamp(dark_weight, 0.0, 1.0)
    peak = (0.35 * (1.0 - dw) + 0.54 * dw) * clamp(opacity, 0.0, 1.0)
    a16 = np.clip(m_roi * np.float32(peak * 255.0) + np.float32(0.5), 0.0, 255.0).astype(np.uint16)[..., None]
    inv_a = np.uint16(255) - a16
    sh_col = np.array(
        [
            int(round(58.0 * (1.0 - dw) + 4.0 * dw)),
            int(round(48.0 * (1.0 - dw) + 6.0 * dw)),
            int(round(38.0 * (1.0 - dw) + 10.0 * dw)),
        ],
        dtype=np.uint16,
    )
    dst = canvas[dy0:dy1, dx0:dx1]
    t = dst.astype(np.uint16) * inv_a + sh_col[None, None, :] * a16 + np.uint16(128)
    dst[:] = ((t + (t >> np.uint16(8))) >> np.uint16(8)).astype(np.uint8)


# ====================================================================== DepthStage
def _normalize_intro_spec(raw_intro: Any) -> Optional[Dict[str, Any]]:
    """Normalize `intro` config: accepts dict OR bare string (e.g. `'print_to_full'` ->
    `{'type': 'print_to_full', 'duration': 0.9, 'dur': 0.9}`).
    """
    if isinstance(raw_intro, str) and raw_intro.strip():
        return {"type": raw_intro.strip().lower(), "duration": 0.9, "dur": 0.9}
    if isinstance(raw_intro, dict):
        out = dict(raw_intro)
        if "duration" in out and "dur" not in out:
            out["dur"] = float(out["duration"])
        elif "dur" in out and "duration" not in out:
            out["duration"] = float(out["dur"])
        return out
    return None


def _is_diorama_cfg(cfg: Dict[str, Any], sc: Dict[str, Any]) -> bool:
    """Return True when scene/config activates the AE-style 3D multi-plane diorama engine."""
    if bool(cfg.get("diorama")):
        return True
    if sc.get("diorama_3d") is not None or sc.get("diorama_layers") is not None:
        return True
    if cfg.get("diorama_layers") is not None or cfg.get("stops") is not None:
        return True
    cam = str(cfg.get("camera") or sc.get("camera") or "").lower().strip()
    if cam in DIORAMA_CAMERA_MODES:
        if (
            cfg.get("layers")
            or cfg.get("diorama_layers")
            or cfg.get("stops")
            or cfg.get("pan_from") is not None
            or cfg.get("pan_to") is not None
            or cfg.get("pan_x") is not None
            or str(cfg.get("mode", "")).lower() in DIORAMA_MODES
            or not (cfg.get("src") or sc.get("bg") or cfg.get("layers_dir") or cfg.get("hero_cutout"))
        ):
            return True
    return False


def get_depth_config(sc: Dict[str, Any]) -> Optional[Dict[str, Any]]:
    """Extract the 2.5D/3D configuration dict from a scene spec using any accepted alias key:
    `depth25d`, `depth_25d`, `diorama_3d`, `camera_3d`, `depth_parallax`, `cinematic_25d`,
    `parallax`, `depth`, `diorama_layers`, `stage` with depth markers, or `camera` in
    `DEPTH_CAMERA_MODES`.
    """
    if not isinstance(sc, dict):
        return None
    for k in SCENE_CONFIG_KEYS:
        if k not in sc:
            continue
        val = sc.get(k)
        is_diorama_key = k == "diorama_3d"
        if isinstance(val, dict):
            if is_diorama_key and not val.get("diorama"):
                out = dict(val)
                out["diorama"] = True
                return out
            if k == "camera_3d" and not val.get("diorama"):
                if any(mk in val for mk in ("diorama_layers", "stops", "pan_from", "pan_to", "pan_x")):
                    out = dict(val)
                    out["diorama"] = True
                    return out
            return val
        if isinstance(val, list):
            if k in ("diorama_3d", "camera_3d"):
                return {"diorama": True, "diorama_layers": val}
            return {"layers": val}
        if isinstance(val, str) and val:
            if is_diorama_key and val.lower().strip() in DIORAMA_MODES:
                return {"diorama": True, "mode": val.lower().strip()}
            res: Dict[str, Any] = {"preset": val}
            if is_diorama_key:
                res["diorama"] = True
            return res
        if val is True:
            return {"diorama": True} if is_diorama_key else {}

    if isinstance(sc.get("diorama_layers"), (list, dict)):
        out = {"diorama": True, "diorama_layers": sc["diorama_layers"]}
        for fk in (
            "mode", "stops", "pan_from", "pan_to", "pan_x", "pan_y", "zoom",
            "camera_pitch", "camera_yaw", "mix_stops", "mix_at", "mix_span",
            "mix_reverse", "mix_from", "horizon_y", "ground_plane", "intro", "grade",
            "grade_strength", "dof", "preset", "depth_preset", "ease",
            "match_mode", "motion_blur",
        ):
            if fk in sc:
                out[fk] = sc[fk]
        return out

    st = sc.get("stage")
    if isinstance(st, dict) and any(
        mk in st
        for mk in (
            "layers_dir", "hero_cutout", "depth_map", "preset", "depth_preset",
            "dof", "intro", "focal_mm", "grad_blur", "diorama", "diorama_layers", "stops",
        )
    ):
        return st

    cam_val = str(sc.get("camera") or "").lower().strip()
    if cam_val in DEPTH_CAMERA_MODES:
        out = {"camera": cam_val}
        if cam_val in DIORAMA_CAMERA_MODES:
            for fk in (
                "mode", "stops", "diorama_layers", "layers", "pan_from", "pan_to",
                "pan_x", "pan_y", "zoom", "camera_pitch", "camera_yaw",
                "mix_stops", "mix_at", "mix_span", "mix_reverse", "mix_from",
                "horizon_y", "ground_plane", "ease", "match_mode",
            ):
                if fk in sc:
                    out[fk] = sc[fk]
        for fk in ("preset", "depth_preset", "intro", "grade", "grade_strength", "dof", "src", "hero_cutout", "depth_map", "layers_dir", "grad_blur", "motion_blur"):
            if fk in sc:
                out[fk] = sc[fk]
        return out

    if any(mk in sc for mk in ("layers_dir", "hero_cutout", "depth_map")):
        return sc
    return None


def is_depth_scene(sc: Dict[str, Any]) -> bool:
    """Return True if `sc` should be rendered by `DepthStage`."""
    return get_depth_config(sc) is not None


def _sorted_layer_files(layers_dir: str) -> List[str]:
    """Return sorted layer PNG files (`layer_00.png`..`layer_05.png` prioritized)."""
    if not os.path.isdir(layers_dir):
        return []
    entries = [f for f in os.listdir(layers_dir) if f.lower().endswith((".png", ".webp"))]
    layer_pat = re.compile(r"^layer[_-]?(\d+)\.", re.IGNORECASE)
    matched: List[Tuple[int, str]] = []
    for name in entries:
        m = layer_pat.match(name)
        if m:
            matched.append((int(m.group(1)), os.path.join(layers_dir, name)))
    if matched:
        matched.sort(key=lambda x: x[0])
        return [p for _, p in matched]
    entries.sort()
    return [os.path.join(layers_dir, f) for f in entries]


def _resolve_layers_dir(raw_dir: str) -> Optional[str]:
    if not raw_dir:
        return None
    if os.path.isdir(raw_dir):
        return raw_dir
    for base in ("elements/layers", "elements", "backgrounds", "."):
        cand = os.path.join(base, raw_dir)
        if os.path.isdir(cand):
            return cand
    return None


class DepthStage:
    """Lazy-loading, LRU-evicted 2.5D pinhole camera stage with 4 ingestion modes,
    O(1) 4-level DoF bokeh mip-pyramid, depth-sandwiched typography, photographic grades,
    `print_to_full` desk intro, and velocity motion blur.
    """

    def __init__(
        self,
        eng: Any,
        sc: Dict[str, Any],
        find_image: Optional[Callable[[str], Optional[str]]] = None,
    ) -> None:
        self.e = eng
        self.sc = sc
        self.find_image = find_image or _default_find_image
        cfg = get_depth_config(sc)
        self.cfg: Dict[str, Any] = dict(cfg) if isinstance(cfg, dict) else {}

        self.W = int(getattr(eng, "W", 1920))
        self.H = int(getattr(eng, "H", 1080))
        self.S = float(getattr(eng, "S", min(self.W, self.H) / 1080.0))
        self.fps = float(getattr(eng, "fps", 24.0))
        self.look = dict(sc.get("look") or getattr(eng, "look", {}) or {})
        self.warnings: List[str] = getattr(eng, "warnings", [])

        self.t0 = float(sc.get("t0", 0.0))
        self.t1 = float(sc.get("t1", self.t0 + 4.0))
        self.dur = max(0.25, self.t1 - self.t0)
        self.seed = zlib.crc32(str(sc.get("id", "depth25d")).encode("utf-8"))

        # Camera configuration
        cam_name = (
            self.cfg.get("preset")
            or self.cfg.get("depth_preset")
            or sc.get("depth_preset")
            or self.cfg.get("camera")
            or (sc.get("camera") if sc.get("camera") in PRESETS else None)
            or "dolly_in_hero"
        )
        self.preset_name: str = str(cam_name) if str(cam_name) in PRESETS else "dolly_in_hero"
        self.focal_mm: float = float(self.cfg.get("focal_mm", 50.0))
        self.depth_span_mult: float = float(self.cfg.get("depth_span_mult", 1.35))
        self.overscan: float = max(1.0, float(self.cfg.get("overscan", 1.12)))
        self.parallax_scale: float = float(self.cfg.get("parallax_scale", 1.0))

        # DoF configuration
        preset_dof = PRESETS.get(self.preset_name, {}).get("dof", "lock_mid")
        raw_dof = self.cfg.get("dof", preset_dof)
        if isinstance(raw_dof, dict):
            self.dof_mode = str(raw_dof.get("mode", preset_dof))
            self.dof_strength = float(raw_dof.get("strength", 1.0))
            self.dof_aperture = float(raw_dof.get("aperture", 1.25))
            self.dof_start = float(raw_dof.get("start", 0.08))
            self.dof_end = float(raw_dof.get("end", 0.68))
            self.dof_fixed_z: Optional[float] = (
                float(raw_dof["z_focus"]) if "z_focus" in raw_dof else None
            )
        elif isinstance(raw_dof, (int, float)) and not isinstance(raw_dof, bool):
            self.dof_mode = "fixed"
            self.dof_strength = float(self.cfg.get("dof_strength", 1.0))
            self.dof_aperture = float(self.cfg.get("dof_aperture", 1.25))
            self.dof_start = 0.08
            self.dof_end = 0.68
            self.dof_fixed_z = clamp(float(raw_dof), 0.0, 1.0)
        elif raw_dof in (False, None, "none", "off"):
            self.dof_mode = "none"
            self.dof_strength = 0.0
            self.dof_aperture = 1.25
            self.dof_start = 0.08
            self.dof_end = 0.68
            self.dof_fixed_z = None
        else:
            self.dof_mode = str(raw_dof)
            self.dof_strength = float(self.cfg.get("dof_strength", 1.0))
            self.dof_aperture = float(self.cfg.get("dof_aperture", 1.25))
            self.dof_start = float(self.cfg.get("dof_start", 0.08))
            self.dof_end = float(self.cfg.get("dof_end", 0.68))
            self.dof_fixed_z = None

        # Grade & intro (accepts dict OR bare string e.g. intro: "print_to_full")
        self.grade: str = str(self.cfg.get("grade", "none")).lower().strip()
        self.grade_strength: float = clamp(float(self.cfg.get("grade_strength", 1.0)), 0.0, 1.0)
        raw_intro = self.cfg.get("intro")
        if raw_intro is None:
            raw_intro = sc.get("intro")
        self.intro: Optional[Dict[str, Any]] = _normalize_intro_spec(raw_intro)
        self.scene_grad_blur: Any = self.cfg.get("grad_blur")
        self.force_pil: bool = bool(self.cfg.get("force_pil", False))

        # AE-style 3D multi-plane diorama state
        self._diorama_active: bool = _is_diorama_cfg(self.cfg, sc)
        raw_dmode = str(
            self.cfg.get("mode")
            or self.cfg.get("atmosphere")
            or self.cfg.get("lighting_mode")
            or sc.get("mode")
            or "white"
        ).lower().strip()
        self.diorama_mode: str = raw_dmode if raw_dmode in DIORAMA_MODES else "white"
        self.diorama_horizon_y: float = clamp(float(self.cfg.get("horizon_y", 0.74)), 0.18, 0.92)
        raw_gp = self.cfg.get("ground_plane")
        if raw_gp is None:
            raw_gp = sc.get("ground_plane")
        if raw_gp is False:
            self.diorama_ground_plane: str = "none"
        elif raw_gp is True or raw_gp is None:
            self.diorama_ground_plane = "auto"
        else:
            gp_s = str(raw_gp).lower().strip()
            if gp_s in ("none", "off", "false", "0", "disabled"):
                self.diorama_ground_plane = "none"
            elif gp_s in GROUND_PLANE_MODES:
                self.diorama_ground_plane = gp_s
            else:
                self.diorama_ground_plane = "auto"
        self._diorama_match_mode_default: bool = bool(self.cfg.get("match_mode", False))
        self._diorama_ready: bool = False
        self._diorama_bg_white: Optional[np.ndarray] = None
        self._diorama_bg_dark: Optional[np.ndarray] = None
        self._diorama_ground_white: Optional[Dict[str, Any]] = None
        self._diorama_ground_dark: Optional[Dict[str, Any]] = None
        self._diorama_layers: Optional[List[Dict[str, Any]]] = None
        self._diorama_stops: List[Dict[str, Any]] = []
        self._diorama_cam_x0: float = 0.0
        self._diorama_landmark_z: float = 0.68

        # Lazy runtime buffers (cleared on LRU eviction)
        self.layers: Optional[List[Dict[str, Any]]] = None
        self.hero_z: float = float(self.cfg.get("hero_z", 1.0 if self._diorama_active else 0.50))
        self.mode_used: str = "unloaded"
        self._ray_march_active: bool = False
        self._depth_plate: Optional[np.ndarray] = None
        self._depth_map: Optional[np.ndarray] = None
        self._paper_bg: Optional[np.ndarray] = None
        self._auto_flat_parallax: bool = False

        if self._diorama_active:
            self._init_diorama_track()

    # ------------------------------------------------------------------ LRU & lifecycle
    @staticmethod
    def evict_all() -> None:
        while _LIVE:
            st = _LIVE.pop(0)
            st.release()

    def release(self) -> None:
        """Free heavy pixel buffers & DoF mip pyramids to keep RAM strictly flat."""
        if self.layers is not None:
            for L in self.layers:
                pyr = L.get("pyramid")
                if pyr is not None:
                    pyr.release()
                L.clear()
        self.layers = None
        self._depth_plate = None
        self._depth_map = None
        self._paper_bg = None
        if self._diorama_layers is not None:
            for L in self._diorama_layers:
                L.clear()
        self._diorama_layers = None
        self._diorama_bg_white = None
        self._diorama_bg_dark = None
        self._diorama_ground_white = None
        self._diorama_ground_dark = None
        self._diorama_ready = False

    def _touch_lru(self) -> None:
        if self in _LIVE:
            _LIVE.remove(self)
        _LIVE.append(self)
        while len(_LIVE) > MAX_LIVE_STAGES:
            old = _LIVE.pop(0)
            if old is not self:
                old.release()

    # ------------------------------------------------------------------ diorama camera & ingestion
    def _init_diorama_track(self) -> None:
        cfg = self.cfg
        default_ease = cfg.get("ease", "ae_ease")
        pitch_raw = cfg.get("camera_pitch", 0.0)
        yaw_raw = cfg.get("camera_yaw", 0.0)

        def _interp_opt_pair(val: Any, u: float) -> float:
            if isinstance(val, (list, tuple)) and len(val) >= 2:
                return float(val[0]) + (float(val[1]) - float(val[0])) * u
            if isinstance(val, (int, float)):
                return float(val)
            return 0.0

        raw_stops = cfg.get("stops")
        if raw_stops is None:
            raw_stops = self.sc.get("stops")

        has_explicit_pan = any(cfg.get(k) is not None for k in ("pan_from", "pan_to", "pan_x"))
        is_static_req = bool(cfg.get("static", False))
        life_ease = cfg.get("ease", "in_out_cubic")

        parsed: List[Dict[str, Any]] = []
        if isinstance(raw_stops, list) and len(raw_stops) >= 2:
            n = len(raw_stops)
            raw_ts: List[float] = []
            for idx, st in enumerate(raw_stops):
                if isinstance(st, dict) and st.get("t") is not None:
                    raw_ts.append(float(st["t"]))
                else:
                    raw_ts.append(float(idx) / float(max(1, n - 1)))
            max_t = max(raw_ts) if raw_ts else 1.0
            in_seconds = max_t > 1.001
            t_scale = (1.0 / max(self.dur, max_t)) if in_seconds else 1.0

            for idx, st in enumerate(raw_stops):
                sd = st if isinstance(st, dict) else {}
                t_norm = clamp(raw_ts[idx] * t_scale, 0.0, 1.0)
                if "hold_s" in sd:
                    h_norm = clamp(float(sd["hold_s"]) / self.dur, 0.0, 0.45)
                elif "hold" in sd:
                    hv = float(sd["hold"])
                    h_norm = clamp(hv * t_scale if in_seconds else hv, 0.0, 0.45)
                else:
                    h_norm = 0.0
                parsed.append(
                    {
                        "t": t_norm,
                        "x": float(sd.get("x", 0.0)),
                        "y": float(sd.get("y", 0.0)),
                        "z": max(0.25, float(sd.get("z", sd.get("zoom", 1.0)))),
                        "pitch": float(sd["pitch"]) if "pitch" in sd else _interp_opt_pair(pitch_raw, t_norm),
                        "yaw": float(sd["yaw"]) if "yaw" in sd else _interp_opt_pair(yaw_raw, t_norm),
                        "hold": h_norm,
                        "ease": sd.get("ease", default_ease),
                    }
                )
            parsed.sort(key=lambda item: item["t"])
        elif isinstance(raw_stops, list) and len(raw_stops) == 1:
            sd = raw_stops[0] if isinstance(raw_stops[0], dict) else {}
            cx = float(sd.get("x", 0.0))
            cy = float(sd.get("y", 0.0))
            cz = max(0.25, float(sd.get("z", sd.get("zoom", 1.0))))
            cpitch = float(sd["pitch"]) if "pitch" in sd else _interp_opt_pair(pitch_raw, 0.0)
            cyaw = float(sd["yaw"]) if "yaw" in sd else _interp_opt_pair(yaw_raw, 0.0)
            st_ease = sd.get("ease", life_ease)
            if is_static_req:
                parsed = [
                    {
                        "t": 0.0, "x": cx, "y": cy, "z": cz,
                        "pitch": cpitch, "yaw": cyaw, "hold": 0.0, "ease": st_ease,
                    }
                ]
            else:
                # Smooth default cinematic life motion for 1-stop diorama scenes (never a frozen still!)
                p0 = _interp_opt_pair(pitch_raw, 0.0) if isinstance(pitch_raw, (list, tuple)) else cpitch
                p1 = _interp_opt_pair(pitch_raw, 1.0) if isinstance(pitch_raw, (list, tuple)) else cpitch
                yw0 = _interp_opt_pair(yaw_raw, 0.0) if isinstance(yaw_raw, (list, tuple)) else (cyaw - 1.8)
                yw1 = _interp_opt_pair(yaw_raw, 1.0) if isinstance(yaw_raw, (list, tuple)) else (cyaw + 1.8)
                parsed = [
                    {
                        "t": 0.0,
                        "x": cx - 0.05,
                        "y": cy,
                        "z": max(0.25, cz * 0.97),
                        "pitch": p0,
                        "yaw": yw0,
                        "hold": 0.0,
                        "ease": st_ease,
                    },
                    {
                        "t": 1.0,
                        "x": cx + 0.05,
                        "y": cy,
                        "z": max(0.25, cz * 1.07),
                        "pitch": p1,
                        "yaw": yw1,
                        "hold": 0.0,
                        "ease": st_ease,
                    },
                ]
        elif has_explicit_pan:
            pan_x = cfg.get("pan_x")
            if isinstance(pan_x, (list, tuple)) and len(pan_x) >= 2:
                x0, x1 = float(pan_x[0]), float(pan_x[1])
            else:
                x0 = float(cfg.get("pan_from", 0.0))
                x1 = float(cfg.get("pan_to", float(pan_x) if isinstance(pan_x, (int, float)) else 1.0))

            pan_y = cfg.get("pan_y")
            if isinstance(pan_y, (list, tuple)) and len(pan_y) >= 2:
                y0, y1 = float(pan_y[0]), float(pan_y[1])
            else:
                y0 = float(cfg.get("pan_y_from", 0.0))
                y1 = float(cfg.get("pan_y_to", float(pan_y) if isinstance(pan_y, (int, float)) else 0.0))

            zoom_raw = cfg.get("zoom", (1.0, 1.05))
            if isinstance(zoom_raw, (list, tuple)) and len(zoom_raw) >= 2:
                z0, z1 = max(0.25, float(zoom_raw[0])), max(0.25, float(zoom_raw[1]))
            elif isinstance(zoom_raw, (int, float)):
                z0, z1 = 1.0, max(0.25, float(zoom_raw))
            else:
                z0, z1 = 1.0, 1.05

            parsed = [
                {
                    "t": 0.0, "x": x0, "y": y0, "z": z0,
                    "pitch": _interp_opt_pair(pitch_raw, 0.0),
                    "yaw": _interp_opt_pair(yaw_raw, 0.0),
                    "hold": 0.0, "ease": default_ease,
                },
                {
                    "t": 1.0, "x": x1, "y": y1, "z": z1,
                    "pitch": _interp_opt_pair(pitch_raw, 1.0),
                    "yaw": _interp_opt_pair(yaw_raw, 1.0),
                    "hold": 0.0, "ease": default_ease,
                },
            ]
        else:
            # 0 stops & no pan_from/pan_to: automatic buttery 3D dolly-in + gentle horizontal drift + soft 3D yaw
            pan_y = cfg.get("pan_y")
            if isinstance(pan_y, (list, tuple)) and len(pan_y) >= 2:
                y0, y1 = float(pan_y[0]), float(pan_y[1])
            else:
                y0 = float(cfg.get("pan_y_from", 0.0))
                y1 = float(cfg.get("pan_y_to", float(pan_y) if isinstance(pan_y, (int, float)) else 0.0))

            if "zoom" in cfg and cfg["zoom"] is not None:
                zoom_raw = cfg["zoom"]
                if isinstance(zoom_raw, (list, tuple)) and len(zoom_raw) >= 2:
                    z0, z1 = max(0.25, float(zoom_raw[0])), max(0.25, float(zoom_raw[1]))
                elif isinstance(zoom_raw, (int, float)):
                    z0, z1 = 0.97, max(0.25, float(zoom_raw))
                else:
                    z0, z1 = 0.97, 1.07
            else:
                z0, z1 = 0.97, 1.07

            if "camera_yaw" in cfg and cfg["camera_yaw"] is not None:
                yw0 = _interp_opt_pair(yaw_raw, 0.0)
                yw1 = _interp_opt_pair(yaw_raw, 1.0)
            else:
                yw0, yw1 = -1.8, 1.8

            parsed = [
                {
                    "t": 0.0, "x": -0.05, "y": y0, "z": z0,
                    "pitch": _interp_opt_pair(pitch_raw, 0.0),
                    "yaw": yw0,
                    "hold": 0.0, "ease": life_ease,
                },
                {
                    "t": 1.0, "x": 0.05, "y": y1, "z": z1,
                    "pitch": _interp_opt_pair(pitch_raw, 1.0),
                    "yaw": yw1,
                    "hold": 0.0, "ease": life_ease,
                },
            ]

        # Build non-overlapping hold intervals [h_start, h_end] for each stop
        n = len(parsed)
        for i, st in enumerate(parsed):
            h = max(0.0, float(st["hold"]))
            t_i = float(st["t"])
            if n == 1:
                st["h_start"], st["h_end"] = 0.0, 1.0
            elif i == 0:
                st["h_start"], st["h_end"] = t_i, min(1.0, t_i + h)
            elif i == n - 1:
                st["h_start"], st["h_end"] = max(0.0, t_i - h), t_i
            else:
                st["h_start"] = max(0.0, t_i - 0.5 * h)
                st["h_end"] = min(1.0, t_i + 0.5 * h)

        for i in range(n - 1):
            a = parsed[i]
            b = parsed[i + 1]
            span = max(0.0, b["t"] - a["t"])
            min_gap = min(0.02, span * 0.25)
            if a["h_end"] > b["h_start"] - min_gap:
                mid = 0.5 * (a["t"] + b["t"])
                a["h_end"] = max(a["t"], mid - 0.5 * min_gap)
                b["h_start"] = min(b["t"], mid + 0.5 * min_gap)

        self._diorama_stops = parsed
        self._diorama_cam_x0 = self._eval_diorama_camera_raw(0.0)["x"]

    def _eval_diorama_camera_raw(self, p_norm: float) -> Dict[str, float]:
        stops = self._diorama_stops
        if not stops:
            return {"x": 0.0, "y": 0.0, "z": 1.0, "pitch": 0.0, "yaw": 0.0}
        p = clamp(float(p_norm), 0.0, 1.0)
        if len(stops) == 1 or p <= stops[0]["h_end"]:
            s = stops[0]
            out = {"x": s["x"], "y": s["y"], "z": s["z"], "pitch": s["pitch"], "yaw": s["yaw"]}
        elif p >= stops[-1]["h_start"]:
            s = stops[-1]
            out = {"x": s["x"], "y": s["y"], "z": s["z"], "pitch": s["pitch"], "yaw": s["yaw"]}
        else:
            out = {"x": stops[-1]["x"], "y": stops[-1]["y"], "z": stops[-1]["z"], "pitch": stops[-1]["pitch"], "yaw": stops[-1]["yaw"]}
            for i, a in enumerate(stops):
                if a["h_start"] <= p <= a["h_end"]:
                    out = {"x": a["x"], "y": a["y"], "z": a["z"], "pitch": a["pitch"], "yaw": a["yaw"]}
                    break
                if i < len(stops) - 1:
                    b = stops[i + 1]
                    if a["h_end"] < p < b["h_start"]:
                        u = (p - a["h_end"]) / max(1e-6, b["h_start"] - a["h_end"])
                        e = _eval_diorama_ease(u, b.get("ease", a.get("ease", "ae_ease")))
                        out = {
                            "x": a["x"] + (b["x"] - a["x"]) * e,
                            "y": a["y"] + (b["y"] - a["y"]) * e,
                            "z": a["z"] + (b["z"] - a["z"]) * e,
                            "pitch": a["pitch"] + (b["pitch"] - a["pitch"]) * e,
                            "yaw": a["yaw"] + (b["yaw"] - a["yaw"]) * e,
                        }
                        break

        # Subtle optional organic perspective drift
        p_drift = float(self.cfg.get("pitch_drift", 0.0))
        y_drift = float(self.cfg.get("yaw_drift", 0.0))
        if abs(p_drift) > 1e-5 or abs(y_drift) > 1e-5:
            env = math.sin(math.pi * p)
            out["pitch"] += p_drift * env * math.sin(2.0 * math.pi * p)
            out["yaw"] += y_drift * env * math.cos(2.0 * math.pi * p)
        return out

    def diorama_camera_at(self, t: float) -> Dict[str, float]:
        """Evaluate 3D diorama camera pose and velocity `(vx, vy, vz)` at timestamp `t`."""
        dt = clamp(float(t) - self.t0, 0.0, self.dur)
        p = dt / self.dur
        cur = self._eval_diorama_camera_raw(p)
        dp = min(1e-3, 0.25 / max(1.0, self.fps * self.dur))
        p0 = max(0.0, p - dp)
        p1 = min(1.0, p + dp)
        dt_span = max(1e-6, (p1 - p0) * self.dur)
        c0 = self._eval_diorama_camera_raw(p0)
        c1 = self._eval_diorama_camera_raw(p1)
        cur["vx"] = (c1["x"] - c0["x"]) / dt_span
        cur["vy"] = (c1["y"] - c0["y"]) / dt_span
        cur["vz"] = (c1["z"] - c0["z"]) / dt_span
        cur["p"] = p
        cur["dt"] = dt
        return cur

    def diorama_dark_weight(self, t: float) -> float:
        """Evaluate atmospheric lighting blend weight `0.0` (white) -> `1.0` (dark) at time `t`."""
        if self.diorama_mode == "white":
            return 0.0
        if self.diorama_mode == "dark":
            return 1.0
        p = clamp((float(t) - self.t0) / self.dur, 0.0, 1.0)
        mix_stops = self.cfg.get("mix_stops")
        if isinstance(mix_stops, list) and len(mix_stops) >= 2:
            pts: List[Tuple[float, float]] = []
            for idx, ms in enumerate(mix_stops):
                if isinstance(ms, dict):
                    tm = clamp(float(ms.get("t", float(idx) / float(len(mix_stops) - 1))), 0.0, 1.0)
                    if "dark" in ms:
                        dw = clamp(float(ms["dark"]), 0.0, 1.0)
                    elif "weight" in ms:
                        dw = clamp(float(ms["weight"]), 0.0, 1.0)
                    else:
                        ms_m = str(ms.get("mode", "white")).lower().strip()
                        dw = 1.0 if ms_m == "dark" else (0.5 if ms_m == "mix" else 0.0)
                    pts.append((tm, dw))
                elif isinstance(ms, (int, float)):
                    tm = float(idx) / float(len(mix_stops) - 1)
                    pts.append((tm, clamp(float(ms), 0.0, 1.0)))
            if pts:
                pts.sort(key=lambda pair: pair[0])
                if p <= pts[0][0]:
                    return pts[0][1]
                if p >= pts[-1][0]:
                    return pts[-1][1]
                for (t0_, w0_), (t1_, w1_) in zip(pts, pts[1:]):
                    if t0_ <= p <= t1_:
                        u = (p - t0_) / max(1e-6, t1_ - t0_)
                        e = ease_in_out_cubic(u)
                        return w0_ + (w1_ - w0_) * e
                return pts[-1][1]

        mix_at = clamp(float(self.cfg.get("mix_at", 0.50)), 0.0, 1.0)
        mix_span = max(0.04, float(self.cfg.get("mix_span", 0.28)))
        u = clamp((p - (mix_at - 0.5 * mix_span)) / mix_span, 0.0, 1.0)
        dw = ease_in_out_cubic(u)
        if bool(self.cfg.get("mix_reverse", False)) or str(self.cfg.get("mix_from", "")).lower().strip() == "dark":
            dw = 1.0 - dw
        return dw

    def _prepare_diorama_sprite(
        self,
        spec: Dict[str, Any],
        idx: int,
        is_child: bool = False,
        parent_h_px: int = 0,
    ) -> Optional[Dict[str, Any]]:
        """Pre-scale, statically blur, premultiply, and build AO contact shadow for one diorama layer."""
        W, H, S = self.W, self.H, self.S
        src = spec.get("src")
        src_str = src.lower().strip() if isinstance(src, str) else ""
        is_proc_clouds = src_str == "procedural_clouds"
        is_proc_mountains = src_str == "procedural_mountains"

        default_z = 0.25 if is_proc_clouds else (0.40 if is_proc_mountains else 0.68)
        z_val = float(spec.get("z", default_z))

        if is_child:
            if "h" in spec and spec["h"] is not None:
                target_h = max(8, int(round(H * float(spec["h"]))))
            else:
                rel_h = float(spec.get("h_rel", spec.get("scale", 0.26)))
                target_h = max(8, int(round(max(24, parent_h_px) * rel_h)))
        else:
            default_h = 0.30 if is_proc_clouds else (0.34 if is_proc_mountains else 0.46)
            target_h = max(12, int(round(H * float(spec.get("h", default_h)))))

        sprite_pm: Optional[np.ndarray] = None
        sprite_pm_dark: Optional[np.ndarray] = None
        orig_alpha_u8: Optional[np.ndarray] = None
        orig_rgba_u8: Optional[np.ndarray] = None
        is_tile_x = bool(spec.get("tile_x", False))
        is_tile = bool(spec.get("tile", is_tile_x or is_proc_clouds or is_proc_mountains))
        pad_px = 0
        role = str(spec.get("role", "")).lower().strip()

        if is_proc_clouds or is_proc_mountains:
            tw = min(2560, max(W * 2, int(round(W * float(spec.get("tile_w", 2.0))))))
            l_seed = (self.seed ^ ((idx + 1) * 0x9E3779B1)) & 0xFFFFFFFF
            builder = _build_procedural_clouds if is_proc_clouds else _build_procedural_mountains
            if self.diorama_mode in ("white", "mix"):
                sprite_pm = builder(tw, target_h, seed=l_seed, dark_mode=False)
            if self.diorama_mode in ("dark", "mix"):
                sprite_pm_dark = builder(tw, target_h, seed=l_seed, dark_mode=True)
            if sprite_pm is None:
                sprite_pm = sprite_pm_dark
            assert sprite_pm is not None
            orig_alpha_u8 = sprite_pm[..., 3]
        else:
            pil = _load_pil(src, self.find_image, "RGBA")
            if pil is None:
                self.warnings.append(f"diorama_3d scene {self.sc.get('id')}: layer {src!r} missing")
                return None
            iw, ih = pil.size
            if "w" in spec and spec["w"] is not None and "h" not in spec:
                tw_img = max(8, int(round(W * float(spec["w"]))))
                th_img = max(8, int(round(ih * (tw_img / float(max(1, iw))))))
            else:
                th_img = target_h
                tw_img = max(8, int(round(iw * (th_img / float(max(1, ih))))))
            if (tw_img, th_img) != (iw, ih):
                pil = pil.resize((tw_img, th_img), Image.Resampling.LANCZOS)

            layer_grade = str(spec.get("grade", "")).lower().strip()
            if layer_grade and layer_grade not in ("none", "off", "match_mode") and layer_grade in GRADES:
                pil = apply_grade(pil, layer_grade, strength=float(spec.get("grade_strength", 1.0)), seed=self.seed + idx)  # type: ignore[assignment]

            rgba_u8 = np.asarray(pil, dtype=np.uint8)

            # Soft bottom ground-feathering (explicit ground_fade or auto on z <= 0.45 horizon/mountain layers)
            gf_raw = spec.get("ground_fade")
            if gf_raw is False:
                gf_frac = 0.0
            elif isinstance(gf_raw, (int, float)) and not isinstance(gf_raw, bool):
                gf_frac = clamp(float(gf_raw), 0.0, 0.55)
            elif gf_raw is True or (gf_raw is None and not is_child and z_val <= 0.45):
                gf_frac = 0.22
            else:
                gf_frac = 0.0
            if gf_frac > 1e-3:
                rgba_u8 = _apply_ground_fade(rgba_u8, frac=gf_frac)

            # Seamless mirror-periodic horizontal tile for wide 3D pans (zero vertical seam!)
            if is_tile and not is_child and bool(spec.get("mirror_tile", True)):
                rgba_u8 = _build_mirror_tile_x(rgba_u8, max_w=max(W * 3, 3072))

            orig_alpha_u8 = rgba_u8[..., 3].copy()
            orig_rgba_u8 = rgba_u8
            ath = int(spec.get("alpha_thresh", 8))
            sprite_pm = _clean_and_premultiply(rgba_u8, alpha_thresh=ath)

        # Static optical DoF / blur (pre-blurred ONCE with transparent padding so edges never clip;
        # tiled layers wrap horizontally so blur never introduces a vertical seam)
        blur_raw = spec.get("blur")
        dof_raw = spec.get("dof")
        blur_sigma = 0.0
        if blur_raw is not None and not isinstance(blur_raw, bool) and float(blur_raw) > 0.0:
            blur_sigma = float(blur_raw) * max(0.35, S)
        elif isinstance(dof_raw, (int, float)) and not isinstance(dof_raw, bool) and float(dof_raw) > 0.0:
            blur_sigma = float(dof_raw) * max(0.35, S)
        elif dof_raw is True:
            if z_val >= 1.25:
                blur_sigma = clamp((z_val - 1.15) * 6.5, 1.0, 10.0) * max(0.35, S)
            elif z_val <= 0.45:
                blur_sigma = clamp((0.50 - z_val) * 4.5, 0.8, 5.5) * max(0.35, S)

        if blur_sigma > 0.20 and sprite_pm is not None:
            pad_px = int(math.ceil(blur_sigma * 2.5)) + 2
            if is_tile:
                sprite_pm = np.pad(sprite_pm, ((pad_px, pad_px), (0, 0), (0, 0)), mode="constant", constant_values=0)
                sprite_pm = np.pad(sprite_pm, ((0, 0), (pad_px, pad_px), (0, 0)), mode="wrap")
                sprite_pm = _gaussian_blur_arr(sprite_pm, blur_sigma)[:, pad_px:-pad_px, :]
                if sprite_pm_dark is not None:
                    sprite_pm_dark = np.pad(sprite_pm_dark, ((pad_px, pad_px), (0, 0), (0, 0)), mode="constant", constant_values=0)
                    sprite_pm_dark = np.pad(sprite_pm_dark, ((0, 0), (pad_px, pad_px), (0, 0)), mode="wrap")
                    sprite_pm_dark = _gaussian_blur_arr(sprite_pm_dark, blur_sigma)[:, pad_px:-pad_px, :]
            else:
                sprite_pm = np.pad(sprite_pm, ((pad_px, pad_px), (pad_px, pad_px), (0, 0)), mode="constant", constant_values=0)
                sprite_pm = _gaussian_blur_arr(sprite_pm, blur_sigma)
                if sprite_pm_dark is not None:
                    sprite_pm_dark = np.pad(
                        sprite_pm_dark, ((pad_px, pad_px), (pad_px, pad_px), (0, 0)), mode="constant", constant_values=0
                    )
                    sprite_pm_dark = _gaussian_blur_arr(sprite_pm_dark, blur_sigma)

        # Grounded dual-layer contact + ambient-occlusion shadow (strictly from real opaque bottom span)
        raw_gs = spec.get("ground_shadow")
        if raw_gs is False:
            want_shadow = False
        elif raw_gs is True:
            want_shadow = True
        else:
            want_shadow = (not is_child) and (role in ("vehicle", "building", "monument"))
        shadow_dual: Optional[Dict[str, Any]] = None
        shadow_mask: Optional[np.ndarray] = None
        shadow_dx = 0.0
        if want_shadow and orig_alpha_u8 is not None and not is_tile:
            shadow_dual = _build_dual_contact_shadow(orig_alpha_u8, S, role=role)
            if shadow_dual is not None:
                shadow_dx = float(shadow_dual["center_dx"])

        # Anchor & defaults
        if is_child:
            default_anchor = "center"
        elif is_proc_clouds:
            default_anchor = "center"
        else:
            default_anchor = "bottom_center"
        anchor = str(spec.get("anchor", default_anchor)).lower().strip()

        raw_x = spec.get("x", 0.0)
        is_track = isinstance(raw_x, str) and raw_x.lower().strip() in ("track", "camera", "follow")
        world_x = 0.0 if is_track else float(raw_x)

        raw_move_x = spec.get("move_x")
        move_x_pair: Optional[Tuple[float, float]] = None
        if isinstance(raw_move_x, (list, tuple)) and len(raw_move_x) >= 2:
            move_x_pair = (float(raw_move_x[0]), float(raw_move_x[1]))
        elif isinstance(raw_move_x, (int, float)) and not isinstance(raw_move_x, bool) and abs(float(raw_move_x)) > 1e-6:
            move_x_pair = (0.0, float(raw_move_x))
        move_ease = spec.get("move_ease", "linear")

        default_y = 0.22 if is_proc_clouds else (self.diorama_horizon_y + 0.02 if is_proc_mountains else 0.86)
        layer_y = float(spec.get("y", default_y))

        default_drift = 0.032 if is_proc_clouds else 0.0
        drift_vx = float(spec.get("drift_vx", default_drift))

        raw_grade = str(spec.get("grade", "")).lower().strip()
        if raw_grade == "match_mode":
            match_mode = True
        elif raw_grade in ("none", "off"):
            match_mode = False
        else:
            match_mode = self._diorama_match_mode_default and not (is_proc_clouds or is_proc_mountains)

        is_hero_flag = bool(spec.get("hero", is_track))
        hero_rim_blend = bool(match_mode and (is_hero_flag or role == "character") and not is_tile and not is_child)

        raw_spin = spec.get("spin_dps", 0.0)
        spin_mode = "none"
        spin_dps = 0.0
        if isinstance(raw_spin, str) and raw_spin.lower().strip() in ("auto_wheel", "auto", "wheel", "auto_wheel_reverse"):
            spin_mode = raw_spin.lower().strip()
        elif raw_spin is not None and not isinstance(raw_spin, bool):
            spin_dps = float(raw_spin)
            if abs(spin_dps) > 1e-6:
                spin_mode = "dps"

        # Recursively prepare AE-parented children
        inner_h = max(1, sprite_pm.shape[0] - 2 * pad_px)
        inner_w = max(1, sprite_pm.shape[1] - 2 * pad_px)
        children_out: List[Dict[str, Any]] = []
        raw_children = spec.get("children") or []
        for c_idx, c_spec in enumerate(raw_children):
            if not isinstance(c_spec, dict):
                continue
            ch = self._prepare_diorama_sprite(c_spec, idx * 31 + c_idx + 1, is_child=True, parent_h_px=inner_h)
            if ch is not None:
                rel = c_spec.get("offset_rel") or c_spec.get("offset")
                if "rx" in c_spec or "ry" in c_spec:
                    ch["rx"] = float(c_spec.get("rx", 0.0))
                    ch["ry"] = float(c_spec.get("ry", 0.0))
                elif isinstance(rel, (list, tuple)) and len(rel) >= 2:
                    ch["rx"] = float(rel[0])
                    ch["ry"] = float(rel[1])
                else:
                    ch["rx"] = 0.0
                    ch["ry"] = 0.0
                ch["behind_parent"] = bool(c_spec.get("behind_parent", False))
                default_ibob = 0.22 if ch["spin_mode"] in ("auto_wheel", "auto", "wheel", "auto_wheel_reverse") else 1.0
                ch["inherit_bob"] = float(c_spec.get("inherit_bob", default_ibob))
                children_out.append(ch)

        # Single-sprite auto_wheel hub detection (spins embedded front+rear circular hubs on side/3/4 cars,
        # skips gracefully on extreme front-3/4 elliptical angles; skipped if explicit wheel children exist)
        has_wheel_children = any(
            ch.get("spin_mode") in ("auto_wheel", "auto", "wheel", "auto_wheel_reverse") for ch in children_out
        )
        raw_aw = spec.get("auto_wheel", False)
        auto_wheel_enabled = bool(raw_aw) and not is_child and not is_tile
        auto_wheel_reverse = isinstance(raw_aw, str) and "reverse" in raw_aw.lower()
        auto_wheels: List[Dict[str, Any]] = []
        if auto_wheel_enabled and not has_wheel_children and orig_rgba_u8 is not None:
            auto_wheels = _detect_vehicle_wheels(orig_rgba_u8)

        return {
            "z": z_val,
            "role": role,
            "is_track": is_track,
            "track_offset": float(spec.get("track_offset", spec.get("offset_x", 0.0))),
            "track_lead": float(spec.get("track_lead", 0.0)),
            "x": world_x,
            "y": layer_y,
            "move_x_pair": move_x_pair,
            "move_ease": move_ease,
            "anchor": anchor,
            "tile": is_tile,
            "sprite_pm": sprite_pm,
            "sprite_pm_dark": sprite_pm_dark,
            "pad_px": pad_px,
            "inner_w": inner_w,
            "inner_h": inner_h,
            "opacity": clamp(float(spec.get("opacity", 1.0)), 0.0, 1.0),
            "hero": is_hero_flag,
            "match_mode": match_mode,
            "hero_rim_blend": hero_rim_blend,
            "shadow_dual": shadow_dual,
            "shadow_mask": shadow_mask,
            "shadow_dx": shadow_dx,
            "shadow_opacity": float(spec.get("shadow_opacity", 1.0)),
            "drift_vx": drift_vx,
            "spin_mode": spin_mode,
            "spin_dps": spin_dps,
            "wheel_scale": float(spec.get("wheel_scale", 1.0)),
            "auto_wheel_enabled": auto_wheel_enabled,
            "auto_wheel_reverse": auto_wheel_reverse,
            "auto_wheels": auto_wheels,
            "base_angle": float(spec.get("angle", spec.get("rotate", 0.0))),
            "bob_px": float(spec.get("bob_px", 0.0)),
            "bob_hz": float(spec.get("bob_hz", 3.0)),
            "bob_idle": clamp(float(spec.get("bob_idle", 0.12)), 0.0, 1.0),
            "bob_speed_sync": bool(spec.get("bob_speed_sync", True)),
            "sway_deg": float(spec.get("sway_deg", 0.0)),
            "sway_hz": float(spec.get("sway_hz", 0.55)),
            "phase": float(spec.get("phase", ((idx * 1.6180339) % 1.0) * 2.0 * math.pi)),
            "fade_in": spec.get("fade_in"),
            "pop_in": spec.get("pop_in"),
            "children": children_out,
        }

    def _ensure_diorama(self) -> None:
        W, H = self.W, self.H
        self.mode_used = f"diorama_3d:{self.diorama_mode}"

        if self.diorama_mode in ("white", "mix"):
            self._diorama_bg_white = _build_diorama_backdrop(W, H, mode="white", horizon_y=self.diorama_horizon_y, seed=self.seed)
        if self.diorama_mode in ("dark", "mix"):
            self._diorama_bg_dark = _build_diorama_backdrop(W, H, mode="dark", horizon_y=self.diorama_horizon_y, seed=self.seed)

        # Precompute seamless 3D perspective ground/road strip ONCE at stage init (default ON unless "none"/False)
        if self.diorama_ground_plane != "none":
            gp_kind = self.diorama_ground_plane
            if gp_kind == "obsidian_road":
                self._diorama_ground_dark = _build_diorama_ground_plane(
                    W, H, kind="obsidian_road", dark_mode=True, horizon_y=self.diorama_horizon_y, seed=self.seed
                )
            else:
                if self.diorama_mode in ("white", "mix"):
                    self._diorama_ground_white = _build_diorama_ground_plane(
                        W, H, kind=gp_kind, dark_mode=False, horizon_y=self.diorama_horizon_y, seed=self.seed
                    )
                if self.diorama_mode in ("dark", "mix"):
                    self._diorama_ground_dark = _build_diorama_ground_plane(
                        W, H, kind=gp_kind, dark_mode=True, horizon_y=self.diorama_horizon_y, seed=self.seed
                    )

        raw_specs = (
            self.cfg.get("diorama_layers")
            or self.cfg.get("layers")
            or self.sc.get("diorama_layers")
            or []
        )
        prepared: List[Dict[str, Any]] = []
        for idx, sp in enumerate(raw_specs):
            if not isinstance(sp, dict):
                continue
            item = self._prepare_diorama_sprite(sp, idx, is_child=False)
            if item is not None:
                prepared.append(item)

        # Compute landmark & hero Z planes for intuitive Z-sandwiched typography
        lm_zs = [L["z"] for L in prepared if 0.48 <= L["z"] <= 0.92 and not L["hero"]]
        if lm_zs:
            self._diorama_landmark_z = min(lm_zs)
        else:
            self._diorama_landmark_z = 0.68

        hero_zs = [L["z"] for L in prepared if L["hero"]]
        if hero_zs:
            self.hero_z = hero_zs[0]
        elif "hero_z" not in self.cfg:
            self.hero_z = 1.0

        self._diorama_layers = prepared
        self._diorama_ready = True
        self._touch_lru()

    def _render_diorama_layer_unit(
        self,
        canvas: np.ndarray,
        L: Dict[str, Any],
        cam: Dict[str, float],
        dw: float,
        shake: Tuple[float, float],
    ) -> None:
        W, H, S = self.W, self.H, self.S
        dt = cam["dt"]
        a_ent, s_ent, rise_px = _eval_diorama_entrance(L, dt, self.dur, S)
        eff_op = L["opacity"] * a_ent
        if eff_op <= 1e-3:
            return

        z_val = L["z"]
        z_eff = clamp(z_val, 0.0, 1.85)
        dz = cam["z"] - 1.0
        layer_zoom = max(0.25, 1.0 + dz * (0.25 + 0.75 * z_eff))
        scale = layer_zoom * s_ent

        yaw_shift = -math.tan(math.radians(cam["yaw"])) * W * 0.35 * (0.30 + 0.70 * z_eff)
        pitch_shift = math.tan(math.radians(cam["pitch"])) * H * 0.35 * (0.30 + 0.70 * z_eff)

        move_val = 0.0
        move_dx = 0.0
        move_vx_est = 0.0
        mpair = L.get("move_x_pair")
        if mpair is not None:
            u_mv = _eval_diorama_ease(cam["p"], L.get("move_ease", "linear"))
            move_val = mpair[0] + (mpair[1] - mpair[0]) * u_mv
            move_dx = move_val - mpair[0]
            move_vx_est = abs(mpair[1] - mpair[0]) / max(0.25, self.dur)

        cam_dx = cam["x"] - self._diorama_cam_x0
        if L["is_track"]:
            lead_x = cam["vx"] * L["track_lead"] * W
            screen_x = W * 0.5 + (L["track_offset"] + move_val + L["drift_vx"] * dt) * W * layer_zoom + lead_x + yaw_shift + shake[0] * z_eff
            travel_px = (cam_dx + move_dx + L["drift_vx"] * dt) * W
        else:
            cur_world_x = L["x"] + move_val + L["drift_vx"] * dt
            screen_x = W * 0.5 + (cur_world_x - cam["x"]) * W * z_val * layer_zoom + yaw_shift + shake[0] * z_eff
            if L.get("auto_wheel_enabled"):
                travel_px = (move_dx + L["drift_vx"] * dt + cam_dx) * W * max(0.5, z_val)
            else:
                travel_px = (move_dx + L["drift_vx"] * dt) * W

        base_y = L["y"] * H
        ground_y = H * 0.5 + (base_y - H * 0.5 - cam["y"] * H * z_eff) * layer_zoom + pitch_shift + shake[1] * z_eff

        # Suspension / engine micro-bounce (smoothly scaled by travel velocity so it settles at stops)
        bob_y = 0.0
        if abs(L["bob_px"]) > 1e-4:
            if L["bob_speed_sync"]:
                spd = abs(cam["vx"]) + abs(L["drift_vx"]) + move_vx_est
                spd_env = L["bob_idle"] + (1.0 - L["bob_idle"]) * ease_smoothstep(clamp(spd / 0.24, 0.0, 1.0))
            else:
                spd_env = 1.0
            bob_y = math.sin(2.0 * math.pi * L["bob_hz"] * dt + L["phase"]) * L["bob_px"] * max(0.45, S) * spd_env

        screen_y = ground_y + bob_y + rise_px

        # Organic dual-harmonic wind sway (pivoted at bottom-center) & spin rotation
        sway_angle = 0.0
        if abs(L["sway_deg"]) > 1e-4:
            ph = L["phase"]
            w = 2.0 * math.pi * L["sway_hz"]
            sway_angle = L["sway_deg"] * (0.78 * math.sin(w * dt + ph) + 0.22 * math.sin(w * 1.63 * dt + ph * 1.7))

        spin_angle = 0.0
        if L["spin_mode"] == "dps":
            spin_angle = L["spin_dps"] * dt
        elif L["spin_mode"] in ("auto_wheel", "auto", "wheel", "auto_wheel_reverse"):
            w_dir = -1.0 if L["spin_mode"] == "auto_wheel_reverse" else 1.0
            radius_px = max(6.0, L["inner_h"] * 0.5 * layer_zoom)
            spin_angle = math.degrees((travel_px * L["wheel_scale"]) / radius_px) * w_dir

        if L["spin_mode"] != "none":
            angle_deg = L["base_angle"] + spin_angle + sway_angle
            pivot = "center"
        elif abs(sway_angle) > 1e-4:
            angle_deg = L["base_angle"] + sway_angle
            pivot = "bottom_center"
        else:
            angle_deg = L["base_angle"]
            pivot = "center"

        # 1. Grounded dual-layer contact + ambient-occlusion shadow (directly under REAL opaque bottom pixels)
        if L.get("shadow_dual") is not None:
            s_info = L["shadow_dual"]
            lift_ratio = clamp(-bob_y / max(12.0, 28.0 * max(0.45, S)), -0.10, 0.20)
            sh_sc = scale * (1.0 - 0.12 * lift_ratio)
            sh_op = eff_op * L["shadow_opacity"] * (1.0 - 0.16 * max(0.0, lift_ratio))
            sp_ref = L["sprite_pm"]
            ax_sh, ay_sh = _anchor_in_sprite(L["anchor"], sp_ref.shape[1], sp_ref.shape[0], pad=L["pad_px"])
            sh_cx = screen_x + ((s_info["contact_cx"] + L["pad_px"]) - ax_sh) * scale
            sh_cy = ground_y + ((s_info["y_bot"] + L["pad_px"]) - ay_sh) * scale + rise_px * 0.35
            _blit_dual_contact_shadow(
                canvas,
                s_info,
                cx=sh_cx,
                cy=sh_cy,
                scale_x=sh_sc,
                scale_y=sh_sc,
                opacity=sh_op,
                dark_weight=dw,
            )
        elif L.get("shadow_mask") is not None:
            lift_ratio = clamp(-bob_y / max(12.0, 28.0 * max(0.45, S)), -0.10, 0.20)
            sh_sc = scale * (1.0 - 0.14 * lift_ratio)
            sh_op = eff_op * L["shadow_opacity"] * (1.0 - 0.18 * max(0.0, lift_ratio))
            _blit_contact_shadow(
                canvas,
                L["shadow_mask"],
                cx=screen_x + L["shadow_dx"] * scale,
                cy=ground_y + rise_px * 0.35,
                scale_x=sh_sc,
                scale_y=sh_sc,
                opacity=sh_op,
                dark_weight=dw,
            )

        # Resolve active sprite (handles seamless mix-mode crossfade for procedural clouds/mountains)
        sp_light = L["sprite_pm"]
        sp_dark = L["sprite_pm_dark"]
        if sp_dark is not None and sp_light is not None and sp_dark is not sp_light:
            if dw <= 0.01:
                active_sp = sp_light
            elif dw >= 0.99:
                active_sp = sp_dark
            elif cv2 is not None and not self.force_pil:
                active_sp = cv2.addWeighted(sp_light, 1.0 - dw, sp_dark, dw, 0.0)
            else:
                active_sp = np.clip(
                    sp_light.astype(np.float32) * (1.0 - dw) + sp_dark.astype(np.float32) * dw + 0.5, 0, 255
                ).astype(np.uint8)
        else:
            active_sp = sp_light

        # Compute parent visual center for AE-parented children
        ax, ay = _anchor_in_sprite(L["anchor"], active_sp.shape[1], active_sp.shape[0], pad=L["pad_px"])
        cx_s = active_sp.shape[1] * 0.5
        cy_s = active_sp.shape[0] * 0.5
        parent_cx = screen_x + (cx_s - ax) * scale
        parent_cy = screen_y + (cy_s - ay) * scale
        parent_w_eff = L["inner_w"] * scale
        parent_h_eff = L["inner_h"] * scale

        def _draw_children(behind_flag: bool) -> None:
            for ch in L["children"]:
                if bool(ch.get("behind_parent", False)) != behind_flag:
                    continue
                ch_a_ent, ch_s_ent, ch_rise = _eval_diorama_entrance(ch, dt, self.dur, S)
                ch_op = eff_op * ch["opacity"] * ch_a_ent
                if ch_op <= 1e-3:
                    continue
                rx = ch["rx"]
                ry = ch["ry"]
                dx_rel = (rx * parent_w_eff) if abs(rx) <= 2.0 else (rx * max(0.35, S) * scale)
                dy_rel = (ry * parent_h_eff) if abs(ry) <= 2.0 else (ry * max(0.35, S) * scale)
                if abs(sway_angle) > 1e-4:
                    rr = math.radians(sway_angle)
                    cr, sr = math.cos(rr), math.sin(rr)
                    dx_rot = dx_rel * cr - dy_rel * sr
                    dy_rot = dx_rel * sr + dy_rel * cr
                    dx_rel, dy_rel = dx_rot, dy_rot

                # Adjust vertical bob inheritance (wheels hug road while chassis bounces on suspension)
                ibob = ch.get("inherit_bob", 1.0)
                ch_bob_adj = (ibob - 1.0) * bob_y
                if abs(ch["bob_px"]) > 1e-4:
                    ch_bob_adj += math.sin(2.0 * math.pi * ch["bob_hz"] * dt + ch["phase"]) * ch["bob_px"] * max(0.45, S)

                ch_x = parent_cx + dx_rel
                ch_y = parent_cy + dy_rel + ch_bob_adj + ch_rise
                ch_scale = scale * ch_s_ent

                if ch["spin_mode"] == "dps":
                    ch_ang = ch["base_angle"] + ch["spin_dps"] * dt + sway_angle
                elif ch["spin_mode"] in ("auto_wheel", "auto", "wheel", "auto_wheel_reverse"):
                    w_dir = -1.0 if ch["spin_mode"] == "auto_wheel_reverse" else 1.0
                    c_rad = max(5.0, ch["inner_h"] * 0.5 * ch_scale)
                    ch_ang = ch["base_angle"] + math.degrees((travel_px * ch["wheel_scale"]) / c_rad) * w_dir + sway_angle
                else:
                    ch_ang = ch["base_angle"] + sway_angle

                _composite_diorama_sprite(
                    canvas,
                    ch["sprite_pm"],
                    screen_x=ch_x,
                    screen_y=ch_y,
                    scale_x=ch_scale,
                    scale_y=ch_scale,
                    angle_deg=ch_ang,
                    anchor=ch["anchor"],
                    pivot="center",
                    pad_px=ch["pad_px"],
                    opacity=ch_op,
                    match_mode=ch["match_mode"],
                    dark_weight=dw,
                    force_pil=self.force_pil,
                )

        # 2. Children tucked behind parent
        if L["children"]:
            _draw_children(True)

        # 3. Main layer sprite (seamless horizontal tiling for clouds/mountains/horizons or single ROI blit)
        if L["tile"]:
            if abs(angle_deg) < 1e-3:
                _composite_diorama_tiled(
                    canvas,
                    active_sp,
                    screen_x=screen_x,
                    screen_y=screen_y,
                    scale_x=scale,
                    scale_y=scale,
                    anchor=L["anchor"],
                    pad_px=L["pad_px"],
                    opacity=eff_op,
                    match_mode=L["match_mode"],
                    dark_weight=dw,
                    force_pil=self.force_pil,
                )
            else:
                tile_w_px = active_sp.shape[1] * scale
                if tile_w_px >= 8.0:
                    first_x = ((screen_x - 0.5 * tile_w_px) % tile_w_px) - tile_w_px + 0.5 * tile_w_px
                    cur_x = first_x
                    guard = 0
                    while cur_x - 0.5 * tile_w_px < W + 2.0 and guard < 16:
                        _composite_diorama_sprite(
                            canvas,
                            active_sp,
                            screen_x=cur_x,
                            screen_y=screen_y,
                            scale_x=scale,
                            scale_y=scale,
                            angle_deg=angle_deg,
                            anchor=L["anchor"],
                            pivot=pivot,
                            pad_px=L["pad_px"],
                            opacity=eff_op,
                            match_mode=L["match_mode"],
                            dark_weight=dw,
                            force_pil=self.force_pil,
                        )
                        cur_x += tile_w_px
                        guard += 1
        else:
            _composite_diorama_sprite(
                canvas,
                active_sp,
                screen_x=screen_x,
                screen_y=screen_y,
                scale_x=scale,
                scale_y=scale,
                angle_deg=angle_deg,
                anchor=L["anchor"],
                pivot=pivot,
                pad_px=L["pad_px"],
                opacity=eff_op,
                match_mode=L["match_mode"],
                dark_weight=dw,
                force_pil=self.force_pil,
                hero_rim=bool(L.get("hero_rim_blend", False)),
                S=S,
            )

        # 3b. Single-sprite auto_wheel spinning circular wheel hubs (proportionally to move_x + cam_x)
        auto_wheels = L.get("auto_wheels")
        if auto_wheels and abs(travel_px) > 0.25:
            w_dir_aw = -1.0 if L.get("auto_wheel_reverse") else 1.0
            for wh in auto_wheels:
                dx_w = wh["cx_rel"] * scale
                dy_w = wh["cy_rel"] * scale
                if abs(angle_deg) > 1e-4:
                    rr_w = math.radians(angle_deg)
                    cr_w, sr_w = math.cos(rr_w), math.sin(rr_w)
                    dx_w, dy_w = dx_w * cr_w - dy_w * sr_w, dx_w * sr_w + dy_w * cr_w
                w_rad_eff = max(5.0, wh["radius_px"] * layer_zoom)
                wh_spin = math.degrees((travel_px * L["wheel_scale"]) / w_rad_eff) * w_dir_aw
                if abs(wh_spin) <= 0.15:
                    continue
                _composite_diorama_sprite(
                    canvas,
                    wh["patch_pm"],
                    screen_x=parent_cx + dx_w,
                    screen_y=parent_cy + dy_w,
                    scale_x=scale,
                    scale_y=scale,
                    angle_deg=angle_deg + wh_spin,
                    anchor="center",
                    pivot="center",
                    pad_px=0,
                    opacity=eff_op,
                    match_mode=L["match_mode"],
                    dark_weight=dw,
                    force_pil=self.force_pil,
                    hero_rim=False,
                    S=S,
                )

        # 4. Front children (e.g. spinning wheels, passengers, accessories)
        if L["children"]:
            _draw_children(False)

    def _render_diorama_frame(
        self,
        t: float,
        depth_items: Optional[Iterable[Any]],
        shake: Tuple[float, float],
    ) -> np.ndarray:
        """Composite one full 3D multi-plane diorama frame (RGB uint8) at timestamp `t`."""
        W, H = self.W, self.H
        cam = self.diorama_camera_at(t)
        dw = self.diorama_dark_weight(t)

        # Atmospheric mode backdrop directly in uint8 RGB (4x lower RAM, SIMD addWeighted)
        if self.diorama_mode == "dark" and self._diorama_bg_dark is not None:
            canvas = self._diorama_bg_dark.copy()
        elif self.diorama_mode == "white" and self._diorama_bg_white is not None:
            canvas = self._diorama_bg_white.copy()
        elif self._diorama_bg_white is not None and self._diorama_bg_dark is not None:
            if dw <= 0.005:
                canvas = self._diorama_bg_white.copy()
            elif dw >= 0.995:
                canvas = self._diorama_bg_dark.copy()
            elif cv2 is not None and not self.force_pil:
                canvas = cv2.addWeighted(self._diorama_bg_white, 1.0 - dw, self._diorama_bg_dark, dw, 0.0)
            else:
                w_q = np.uint16(int(round(dw * 256.0)))
                iw_q = np.uint16(256) - w_q
                canvas = (
                    (self._diorama_bg_white.astype(np.uint16) * iw_q + self._diorama_bg_dark.astype(np.uint16) * w_q + np.uint16(128))
                    >> np.uint16(8)
                ).astype(np.uint8)
        else:
            canvas = np.zeros((H, W, 3), dtype=np.uint8)

        # Build back-to-front ascending-Z render queue:
        # 0.10..0.48 sky/horizon -> 0.515 perspective ground/road plane -> 0.55..1.45+ buildings/heroes/FG
        queue: List[Tuple[float, int, str, Dict[str, Any]]] = []
        order = 0
        for L in (self._diorama_layers or []):
            queue.append((L["z"], order, "layer", L))
            order += 1

        if self.diorama_ground_plane != "none" and (
            self._diorama_ground_white is not None or self._diorama_ground_dark is not None
        ):
            queue.append((0.515, order, "ground_plane", {}))
            order += 1

        temp_pyramids: List[_DoFMipPyramid] = []
        if depth_items:
            for item in depth_items:
                plane = self._prepare_depth_item(item, t)
                if plane is not None:
                    queue.append((plane["z"], order, "item", plane))
                    temp_pyramids.append(plane["pyramid"])
                    order += 1

        queue.sort(key=lambda tup: (tup[0], tup[1]))

        for _, _, kind, obj in queue:
            if kind == "ground_plane":
                _composite_diorama_ground_plane(
                    canvas,
                    self._diorama_ground_white,
                    self._diorama_ground_dark,
                    cam=cam,
                    dark_weight=dw,
                    shake=shake,
                    ground_kind=self.diorama_ground_plane,
                    force_pil=self.force_pil,
                )
            elif kind == "layer":
                self._render_diorama_layer_unit(canvas, obj, cam, dw, shake)
            else:
                # Z-sandwiched typography / graphic item inside the 3D diorama stack
                iz = obj["z"]
                z_eff = clamp(iz, 0.0, 1.85)
                dz = cam["z"] - 1.0
                iz_zoom = max(0.25, 1.0 + dz * (0.25 + 0.75 * z_eff)) * float(obj.get("scale", 1.0))
                item_pm = obj["pyramid"].base
                if obj.get("is_bigtext") and item_pm.shape[1] > 0:
                    max_bt_w = float(int(0.90 * W))
                    if item_pm.shape[1] * iz_zoom > max_bt_w:
                        iz_zoom = min(iz_zoom, max_bt_w / float(item_pm.shape[1]))
                yaw_shift = -math.tan(math.radians(cam["yaw"])) * W * 0.35 * (0.30 + 0.70 * z_eff)
                pitch_shift = math.tan(math.radians(cam["pitch"])) * H * 0.35 * (0.30 + 0.70 * z_eff)

                world_x = obj.get("world_x")
                if world_x is not None:
                    ix = W * 0.5 + (float(world_x) - cam["x"]) * W * iz * iz_zoom + yaw_shift + shake[0] * z_eff
                else:
                    ix = W * 0.5 + yaw_shift + shake[0] * z_eff
                iy = H * 0.5 - cam["y"] * H * z_eff * iz_zoom + pitch_shift + shake[1] * z_eff

                # Offset cleanly for tightly cropped depth_item bbox
                ix += float(obj.get("bbox_cx_off", 0.0)) * iz_zoom
                iy += float(obj.get("bbox_cy_off", 0.0)) * iz_zoom

                if obj.get("is_bigtext") and world_x is None and item_pm.shape[1] > 0:
                    half_bt_w = 0.5 * item_pm.shape[1] * iz_zoom
                    lo_ix = 0.05 * W + half_bt_w
                    hi_ix = 0.95 * W - half_bt_w
                    if hi_ix >= lo_ix:
                        ix = clamp(ix, lo_ix, hi_ix)

                item_blur = float(obj.get("item_blur", 0.0))
                if item_blur > 0.20:
                    item_pm = _gaussian_blur_arr(item_pm, item_blur * max(0.35, self.S))

                _composite_diorama_sprite(
                    canvas,
                    item_pm,
                    screen_x=ix,
                    screen_y=iy,
                    scale_x=iz_zoom,
                    scale_y=iz_zoom,
                    angle_deg=0.0,
                    anchor="center",
                    pivot="center",
                    pad_px=0,
                    opacity=obj["opacity"],
                    match_mode=False,
                    dark_weight=dw,
                    force_pil=self.force_pil,
                )

        for tp in temp_pyramids:
            tp.release()

        return canvas

    # ------------------------------------------------------------------ lazy ingestion
    def _ensure(self) -> None:
        if self.layers is not None or self._depth_plate is not None or self._diorama_ready:
            self._touch_lru()
            return

        if self._diorama_active:
            self._ensure_diorama()
            return

        cfg = self.cfg
        W, H, S = self.W, self.H, self.S
        raw_layers: List[Dict[str, Any]] = []

        # Mode 1: layers_dir (from core/nano_banana.py::decompose_layers)
        if cfg.get("layers_dir"):
            self.mode_used = "layers_dir"
            ldir = _resolve_layers_dir(str(cfg["layers_dir"]))
            files = _sorted_layer_files(ldir) if ldir else []
            if not files:
                self.warnings.append(f"depth25d scene {self.sc.get('id')}: layers_dir {cfg['layers_dir']!r} empty or missing")
            else:
                n = len(files)
                hero_idx = int(cfg.get("hero_index", min(n - 1, max(1, n - 2))))
                ov_map = cfg.get("layer_overrides") or {}
                for i, path in enumerate(files):
                    z = 1.0 if n == 1 else (1.0 - float(i) / float(n - 1))
                    is_bg = (i == 0)
                    ov = ov_map.get(i) or ov_map.get(str(i)) or ov_map.get(os.path.basename(path)) or {}
                    im = Image.open(path).convert("RGB" if is_bg else "RGBA")
                    im = _cover_fit(im, W, H)
                    entry: Dict[str, Any] = {
                        "z": float(ov.get("z", z)),
                        "is_bg": bool(ov.get("is_bg", is_bg)),
                        "hero": bool(ov.get("hero", i == hero_idx)),
                        "bw": bool(ov.get("bw", False)),
                        "scale": float(ov.get("scale", 1.0)),
                        "offset": ov.get("offset", [0.0, 0.0]),
                        "drift": ov.get("drift", [0.0, 0.0]),
                        "opacity": float(ov.get("opacity", 1.0)),
                        "blur_mult": float(ov.get("blur_mult", 1.0)),
                        "grad_blur": ov.get("grad_blur"),
                    }
                    if is_bg:
                        entry["rgb"] = np.asarray(im, dtype=np.uint8)
                    else:
                        entry["rgba"] = np.asarray(im, dtype=np.uint8)
                    raw_layers.append(entry)

        # Mode 2: explicit layers list
        elif cfg.get("layers"):
            self.mode_used = "layers"
            specs = list(cfg["layers"])
            n = len(specs)
            for i, L in enumerate(specs):
                z_default = 1.0 if n == 1 else (1.0 - float(i) / float(n - 1))
                z_val = float(L.get("z", z_default))
                src_obj = L.get("src")
                im = _load_pil(src_obj, self.find_image, "RGBA")
                if im is None:
                    self.warnings.append(f"depth25d scene {self.sc.get('id')}: layer {src_obj!r} missing")
                    continue
                im = _cover_fit(im, W, H) if L.get("cover", True) else _place_cutout_on_canvas(im, W, H)
                a_min = int(im.getchannel("A").getextrema()[0])
                is_bg = bool(L.get("is_bg", (i == 0 and a_min >= 250) or (z_val >= 0.95 and a_min >= 250)))
                entry = {
                    "z": z_val,
                    "is_bg": is_bg,
                    "hero": bool(L.get("hero", False)),
                    "bw": bool(L.get("bw", False)),
                    "scale": float(L.get("scale", 1.0)),
                    "offset": L.get("offset", [0.0, 0.0]),
                    "drift": L.get("drift", [0.0, 0.0]),
                    "opacity": float(L.get("opacity", 1.0)),
                    "blur_mult": float(L.get("blur_mult", 1.0)),
                    "grad_blur": L.get("grad_blur"),
                    "alpha_thresh": int(L.get("alpha_thresh", 16 if L.get("clean_alpha", True) else 0)),
                }
                if is_bg:
                    entry["rgb"] = np.asarray(im.convert("RGB"), dtype=np.uint8)
                else:
                    entry["rgba"] = np.asarray(im, dtype=np.uint8)
                raw_layers.append(entry)

        # Mode 3: src + hero_cutout (auto-inpaint behind hero ONCE)
        elif (cfg.get("src") or self.sc.get("bg")) and cfg.get("hero_cutout"):
            self.mode_used = "src_hero_cutout"
            src_key = cfg.get("src") or self.sc.get("bg")
            bg_pil = _load_pil(src_key, self.find_image, "RGB")
            hero_pil = _load_pil(cfg["hero_cutout"], self.find_image, "RGBA")
            if bg_pil is None:
                bg_arr = _procedural_desk_paper("dark", W, H, self.look)
                self.warnings.append(f"depth25d scene {self.sc.get('id')}: src {src_key!r} missing")
            else:
                bg_arr = np.asarray(_cover_fit(bg_pil, W, H), dtype=np.uint8)

            if hero_pil is not None:
                h_scale = float(cfg.get("hero_scale", 0.88))
                h_off_raw = cfg.get("hero_offset", [0.0, 0.0])
                h_off = (float(h_off_raw[0]), float(h_off_raw[1]))
                hero_canvas = _place_cutout_on_canvas(hero_pil, W, H, scale=h_scale, offset=h_off)
                hero_rgba = np.asarray(hero_canvas, dtype=np.uint8)
                dil_px = int(cfg.get("inpaint_dilate", max(7, int(round(12 * S)))))
                rad_px = int(cfg.get("inpaint_radius", max(5, int(round(9 * S)))))
                bg_inpainted = inpaint_behind_cutout(bg_arr, hero_rgba[..., 3], dilate_px=dil_px, inpaint_radius=rad_px)
                raw_layers.append(
                    {
                        "rgb": bg_inpainted,
                        "z": float(cfg.get("bg_z", 1.0)),
                        "is_bg": True,
                        "hero": False,
                        "bw": bool(cfg.get("bg_bw", False)),
                    }
                )
                raw_layers.append(
                    {
                        "rgba": hero_rgba,
                        "z": float(cfg.get("hero_z", 0.45)),
                        "is_bg": False,
                        "hero": True,
                        "bw": bool(cfg.get("hero_bw", False)),
                        "blur_mult": float(cfg.get("hero_blur_mult", 1.0)),
                    }
                )
            else:
                raw_layers.append({"rgb": bg_arr, "z": 1.0, "is_bg": True, "hero": False, "bw": False})

        # Mode 4: src only (optional depth_map -> ray-march or 3-band slice, or smart 3-band flat split)
        else:
            src_key = cfg.get("src") or self.sc.get("bg")
            src_pil = _load_pil(src_key, self.find_image, "RGB") if src_key else None
            if src_pil is None:
                src_arr = _procedural_desk_paper("paper", W, H, self.look)
                if src_key:
                    self.warnings.append(f"depth25d scene {self.sc.get('id')}: src {src_key!r} missing -> procedural fallback")
            else:
                src_arr = np.asarray(_cover_fit(src_pil, W, H), dtype=np.uint8)

            dmap_spec = cfg.get("depth_map")
            dmap_f32: Optional[np.ndarray] = None
            if dmap_spec is not None:
                if isinstance(dmap_spec, (str, Path)):
                    dp = str(dmap_spec) if os.path.isfile(str(dmap_spec)) else self.find_image(str(dmap_spec))
                    if dp and os.path.isfile(dp):
                        dmap_f32 = _normalize_depth_map(dp, W, H, invert=bool(cfg.get("invert_depth", False)))
                else:
                    dmap_f32 = _normalize_depth_map(dmap_spec, W, H, invert=bool(cfg.get("invert_depth", False)))

            if dmap_f32 is not None and (bool(cfg.get("ray_march", False)) or cfg.get("mode") == "ray_march"):
                self.mode_used = "src_depth_raymarch"
                self._ray_march_active = True
                self._depth_plate = src_arr
                self._depth_map = dmap_f32
                self.layers = []
                self.hero_z = float(cfg.get("hero_z", 0.50))
                self._touch_lru()
                return

            if dmap_f32 is not None:
                self.mode_used = "src_depth_3band"
                raw_layers = auto_split_layers(src_arr, depth_f32=dmap_f32, S=S)
            else:
                self.mode_used = "src_flat_3band"
                self._auto_flat_parallax = True
                raw_layers = auto_split_layers(src_arr, depth_f32=None, S=S)

        # Ensure we always have at least 1 base layer
        if not raw_layers:
            raw_layers = [{"rgb": _procedural_desk_paper("dark", W, H, self.look), "z": 1.0, "is_bg": True, "hero": False}]

        # Finalize layer structures: sort back-to-front (z=1.0 -> 0.0), apply overscan & premultiplication
        indexed = list(enumerate(raw_layers))
        indexed.sort(key=lambda pair: (-float(pair[1].get("z", 0.5)), pair[0]))

        final_layers: List[Dict[str, Any]] = []
        hero_zs: List[float] = []
        for idx, L in enumerate(L for _, L in indexed):
            z_val = clamp(float(L.get("z", 0.5)), 0.0, 1.0)
            is_bg = bool(L.get("is_bg", idx == 0 and "rgb" in L))
            is_hero = bool(L.get("hero", False))
            if is_hero:
                hero_zs.append(z_val)

            # Determine per-layer B&W (explicit `bw` OR scene `selective_color` on non-hero layers)
            layer_bw = bool(L.get("bw", False)) or (self.grade == "selective_color" and not is_hero and len(raw_layers) > 1)
            layer_vivid = (self.grade == "selective_color" and is_hero)

            if is_bg and "rgb" in L:
                rgb_arr = L["rgb"]
                if layer_bw:
                    rgb_arr = np.clip(_desaturate_archival(rgb_arr.astype(np.float32) / 255.0) * 255.0 + 0.5, 0, 255).astype(np.uint8)
                elif layer_vivid:
                    rgb_arr = np.clip(_boost_saturation(rgb_arr.astype(np.float32) / 255.0, 1.16) * 255.0 + 0.5, 0, 255).astype(np.uint8)
                # Overscan reflect-padding on Layer 0 opaque BG so t=0 is exact AND edges never turn black
                pad_x = int(round(W * (self.overscan - 1.0) * 0.5))
                pad_y = int(round(H * (self.overscan - 1.0) * 0.5))
                padded_rgb = _reflect_pad_rgb(rgb_arr, pad_x, pad_y)
                base_arr = padded_rgb
                has_alpha = False
            else:
                rgba_arr = L.get("rgba")
                if rgba_arr is None and "rgb" in L:
                    rgba_arr = np.dstack([L["rgb"], np.full((H, W), 255, dtype=np.uint8)])
                assert rgba_arr is not None
                if layer_bw:
                    rgb_bw = np.clip(
                        _desaturate_archival(rgba_arr[..., :3].astype(np.float32) / 255.0) * 255.0 + 0.5,
                        0,
                        255,
                    ).astype(np.uint8)
                    rgba_arr = np.dstack([rgb_bw, rgba_arr[..., 3]])
                elif layer_vivid:
                    rgb_viv = np.clip(
                        _boost_saturation(rgba_arr[..., :3].astype(np.float32) / 255.0, 1.16) * 255.0 + 0.5,
                        0,
                        255,
                    ).astype(np.uint8)
                    rgba_arr = np.dstack([rgb_viv, rgba_arr[..., 3]])
                ath = int(L.get("alpha_thresh", 16))
                base_arr = _clean_and_premultiply(rgba_arr, alpha_thresh=ath)
                has_alpha = True

            off = L.get("offset", [0.0, 0.0]) or [0.0, 0.0]
            dr = L.get("drift", [0.0, 0.0]) or [0.0, 0.0]
            if isinstance(dr, (int, float)):
                dr = [float(dr), 0.0]

            final_layers.append(
                {
                    "z": z_val,
                    "is_bg": is_bg,
                    "has_alpha": has_alpha,
                    "hero": is_hero,
                    "scale": float(L.get("scale", 1.0)),
                    "offset": (float(off[0]), float(off[1])),
                    "drift": (float(dr[0]), float(dr[1])),
                    "opacity": clamp(float(L.get("opacity", 1.0)), 0.0, 1.0),
                    "blur_mult": max(0.0, float(L.get("blur_mult", 1.0))),
                    "grad_blur": L.get("grad_blur"),
                    "pyramid": _DoFMipPyramid(base_arr, S),
                }
            )

        # Assign scene-level grad_blur to closest FG layer if no individual layer claimed it
        if self.scene_grad_blur and not any(L["grad_blur"] for L in final_layers):
            fg_cands = [L for L in final_layers if not L["is_bg"] and L["z"] <= 0.28]
            if fg_cands:
                fg_cands[-1]["grad_blur"] = self.scene_grad_blur
            elif len(final_layers) >= 2:
                final_layers[-1]["grad_blur"] = self.scene_grad_blur

        if hero_zs:
            self.hero_z = hero_zs[0]
        elif len(final_layers) >= 2:
            # Pick middle plane as hero
            self.hero_z = final_layers[len(final_layers) // 2]["z"]
        else:
            self.hero_z = float(self.cfg.get("hero_z", 0.50))

        self.layers = final_layers
        self._touch_lru()

    # ------------------------------------------------------------------ focus & pose helpers
    def _effective_parallax_scale(self) -> float:
        # Flat single-photo auto-split defaults to subtle +/-3% parallax unless user overrode
        if self._auto_flat_parallax and "parallax_scale" not in self.cfg:
            return 0.36
        return self.parallax_scale

    def pose(self, t: float) -> Dict[str, Any]:
        dt = float(t) - self.t0
        return pose_at(
            self.preset_name,
            dt,
            self.dur,
            overrides=self.cfg,
            parallax_scale=self._effective_parallax_scale(),
        )

    def focus_z_at(self, t: float) -> Optional[float]:
        """Compute active optical focus plane `z_focus in [0, 1]` at time `t`."""
        if self.dof_mode in ("none", "off", "") or self.dof_strength <= 1e-4:
            return None
        if self.dof_mode == "fixed" and self.dof_fixed_z is not None:
            return self.dof_fixed_z
        if self.dof_mode == "lock_mid":
            return self.hero_z

        p = clamp((float(t) - self.t0) / self.dur, 0.0, 1.0)
        span = max(0.05, self.dof_end - self.dof_start)
        u = ease_in_out_cubic(clamp((p - self.dof_start) / span, 0.0, 1.0))

        if self.dof_mode == "rack_fg_to_mid":
            return 0.0 + (self.hero_z - 0.0) * u
        if self.dof_mode == "rack_bg_to_mid":
            return 1.0 + (self.hero_z - 1.0) * u
        if self.dof_mode == "rack_mid_to_fg":
            return self.hero_z + (0.0 - self.hero_z) * u
        return self.hero_z

    def sigma_for_depth(self, z: float, z_focus: Optional[float], blur_mult: float = 1.0) -> float:
        if z_focus is None or blur_mult <= 1e-4:
            return 0.0
        coc = abs(float(z) - float(z_focus)) * self.dof_aperture * self.dof_strength * float(blur_mult)
        return clamp(coc, 0.0, 1.0) * 12.0 * self.S

    def _offset_px(self, offset: Tuple[float, float], drift: Tuple[float, float], dt: float) -> Tuple[float, float]:
        ox, oy = offset
        ox_px = ox * self.W if abs(ox) <= 2.0 else ox
        oy_px = oy * self.H if abs(oy) <= 2.0 else oy
        dx, dy = drift
        dx_px = (dx * self.W if abs(dx) < 1.0 else dx * self.S) * dt
        dy_px = (dy * self.H if abs(dy) < 1.0 else dy * self.S) * dt
        return ox_px + dx_px, oy_px + dy_px

    def _warp_from_pyramid(
        self,
        pyr: _DoFMipPyramid,
        z: float,
        pose: Dict[str, Any],
        sigma: float,
        layer_scale: float,
        offset_px: Tuple[float, float],
        reflect_border: bool,
        shake: Tuple[float, float],
    ) -> np.ndarray:
        lo, hi, w = pyr.bracket(sigma)
        arr_lo, sx_lo, sy_lo = lo
        is_aff, M_lo = compute_plane_homography(
            self.W, self.H, arr_lo.shape[1], arr_lo.shape[0],
            z=z, pose=pose, focal_mm=self.focal_mm, depth_span_mult=self.depth_span_mult,
            hero_z=self.hero_z, layer_scale=layer_scale, offset_px=offset_px,
            src_scale_xy=(sx_lo, sy_lo), shake=shake,
        )
        out_lo = warp_plane(arr_lo, is_aff, M_lo, self.W, self.H, reflect_border=reflect_border, force_pil=self.force_pil)
        if hi is None or w <= 0.02:
            return out_lo

        arr_hi, sx_hi, sy_hi = hi
        is_aff2, M_hi = compute_plane_homography(
            self.W, self.H, arr_hi.shape[1], arr_hi.shape[0],
            z=z, pose=pose, focal_mm=self.focal_mm, depth_span_mult=self.depth_span_mult,
            hero_z=self.hero_z, layer_scale=layer_scale, offset_px=offset_px,
            src_scale_xy=(sx_hi, sy_hi), shake=shake,
        )
        out_hi = warp_plane(arr_hi, is_aff2, M_hi, self.W, self.H, reflect_border=reflect_border, force_pil=self.force_pil)

        if cv2 is not None and not self.force_pil:
            return cv2.addWeighted(out_lo, 1.0 - w, out_hi, w, 0.0)
        blended = out_lo.astype(np.float32) * (1.0 - w) + out_hi.astype(np.float32) * w
        return np.clip(blended + 0.5, 0.0, 255.0).astype(np.uint8)

    def _apply_grad_blur(
        self,
        warped_base: np.ndarray,
        pyr: _DoFMipPyramid,
        grad_spec: Any,
        z: float,
        pose: Dict[str, Any],
        base_sigma: float,
        layer_scale: float,
        offset_px: Tuple[float, float],
        reflect_border: bool,
        shake: Tuple[float, float],
    ) -> np.ndarray:
        if not grad_spec:
            return warped_base
        if isinstance(grad_spec, dict):
            side = str(grad_spec.get("side", "bottom")).lower()
            frac = float(grad_spec.get("frac", 0.35))
            target_sigma = float(grad_spec.get("sigma", 10.0 * self.S))
        else:
            side = str(grad_spec).lower()
            frac = 0.35
            target_sigma = 10.0 * self.S

        eff_sigma = max(base_sigma, target_sigma)
        if eff_sigma <= base_sigma + 0.25:
            return warped_base
        warped_blur = self._warp_from_pyramid(
            pyr, z, pose, eff_sigma, layer_scale, offset_px, reflect_border, shake
        )
        mask = _grad_blur_mask(self.H, side=side, frac=frac)
        mixed = warped_base.astype(np.float32) * (1.0 - mask) + warped_blur.astype(np.float32) * mask
        return np.clip(mixed + 0.5, 0.0, 255.0).astype(np.uint8)

    # ------------------------------------------------------------------ depth items
    def _prepare_depth_item(self, item: Any, t: float) -> Optional[Dict[str, Any]]:
        """Render a depth-sandwiched typography/overlay item onto a transparent RGBA canvas."""
        if item is None:
            return None
        if hasattr(item, "alive") and callable(item.alive) and not item.alive(t):
            return None

        # Extract metadata from Item.d, dict, or object attributes
        meta: Dict[str, Any] = {}
        if isinstance(item, dict):
            meta = item
            draw_fn = item.get("draw")
        else:
            d_attr = getattr(item, "d", None)
            if isinstance(d_attr, dict):
                meta = d_attr
            draw_fn = getattr(item, "draw", None) or (item if callable(item) else None)

        if not callable(draw_fn):
            return None

        zp_raw = meta.get("z_plane")
        if zp_raw is None:
            zp_raw = getattr(item, "z_plane", None)
        z_hi = 3.0 if self._diorama_active else 1.0

        if "z_depth" in meta and meta["z_depth"] is not None:
            z_val = clamp(float(meta["z_depth"]), 0.0, z_hi)
        elif getattr(item, "z_depth", None) is not None:
            z_val = clamp(float(getattr(item, "z_depth")), 0.0, z_hi)
        elif isinstance(zp_raw, (int, float)) and not isinstance(zp_raw, bool):
            z_val = clamp(float(zp_raw), 0.0, z_hi)
        elif isinstance(zp_raw, str) and zp_raw.strip():
            zp_l = zp_raw.strip().lower()
            if self._diorama_active:
                if zp_l in ("behind", "bg", "back", "far", "behind_monument", "behind_landmarks"):
                    z_val = max(0.05, self._diorama_landmark_z - 0.05)
                elif zp_l == "behind_hero":
                    z_val = max(0.05, self.hero_z - 0.05)
                elif zp_l in ("front", "fg", "in_front_of_hero", "near"):
                    z_val = self.hero_z + 0.08
                else:
                    z_val = max(0.05, self._diorama_landmark_z - 0.05)
            else:
                if zp_l in ("behind", "behind_hero", "bg", "back", "far"):
                    z_val = clamp(self.hero_z + 0.08, 0.0, 0.99)
                elif zp_l in ("front", "fg", "in_front_of_hero", "near"):
                    z_val = clamp(self.hero_z - 0.08, 0.01, 1.0)
                else:
                    z_val = clamp(self.hero_z - 0.05, 0.0, 1.0)
        elif meta.get("behind_hero") or getattr(item, "behind_hero", False):
            if self._diorama_active:
                z_val = max(0.05, min(self._diorama_landmark_z, self.hero_z) - 0.05)
            else:
                z_val = clamp(self.hero_z + 0.08, 0.0, 0.99)
        elif meta.get("in_front_of_hero") or getattr(item, "in_front_of_hero", False):
            if self._diorama_active:
                z_val = self.hero_z + 0.08
            else:
                z_val = clamp(self.hero_z - 0.08, 0.01, 1.0)
        else:
            if self._diorama_active:
                z_val = max(0.05, self._diorama_landmark_z - 0.05)
            else:
                z_val = clamp(self.hero_z - 0.05, 0.0, 1.0)

        tmp_cv = _make_safe_rgba_canvas(self.W, self.H)
        draw_fn(tmp_cv, t)
        bbox = tmp_cv.getchannel("A").getbbox()
        if bbox is None:
            return None

        bbox_cx_off = 0.0
        bbox_cy_off = 0.0
        if self._diorama_active:
            bx0 = max(0, int(bbox[0]) - 2)
            by0 = max(0, int(bbox[1]) - 2)
            bx1 = min(self.W, int(bbox[2]) + 2)
            by1 = min(self.H, int(bbox[3]) + 2)
            bbox_cx_off = 0.5 * (bx0 + bx1) - self.W * 0.5
            bbox_cy_off = 0.5 * (by0 + by1) - self.H * 0.5
            rgba = np.asarray(tmp_cv.crop((bx0, by0, bx1, by1)), dtype=np.uint8)
        else:
            rgba = np.asarray(tmp_cv, dtype=np.uint8)

        pm = _clean_and_premultiply(rgba, alpha_thresh=0)
        world_x = meta.get("world_x")
        if world_x is None:
            world_x = meta.get("x_world", meta.get("diorama_x"))
        if world_x is None:
            world_x = getattr(item, "world_x", None)
        return {
            "z": z_val,
            "is_bg": False,
            "has_alpha": True,
            "hero": False,
            "is_item": True,
            "is_bigtext": str(meta.get("type", getattr(item, "type", ""))).lower().strip() == "bigtext",
            "scale": float(meta.get("depth_scale", 1.0)),
            "offset": (0.0, 0.0),
            "drift": (0.0, 0.0),
            "opacity": clamp(float(meta.get("depth_opacity", 1.0)), 0.0, 1.0),
            "blur_mult": max(0.0, float(meta.get("blur_mult", 1.0))),
            "grad_blur": None,
            "world_x": float(world_x) if world_x is not None else None,
            "item_blur": float(meta.get("blur", 0.0)) if meta.get("blur") is not None else 0.0,
            "bbox_cx_off": bbox_cx_off,
            "bbox_cy_off": bbox_cy_off,
            "pyramid": _DoFMipPyramid(pm, self.S),
        }

    # ------------------------------------------------------------------ main render
    def render(
        self,
        t: float,
        depth_items: Optional[Iterable[Any]] = None,
        shake: Tuple[float, float] = (0.0, 0.0),
    ) -> Image.Image:
        """Render one broadcast-quality 2.5D/3D frame at timestamp `t` as an RGB PIL Image.

        - Supports AE-style 3D Camera Multi-Plane Diorama (`diorama_3d`), continuous
          `depth_map` ray-marching, and 4-mode pinhole 2.5D compositing.
        - Interleaves `depth_items` at their exact Z depth so foreground/monument/hero
          subjects naturally occlude them.
        - Applies photographic grade (`apply_grade`), peak velocity motion blur, and
          `print_to_full` intro.
        """
        self._ensure()
        W, H = self.W, self.H
        dt = float(t) - self.t0

        if self._diorama_active:
            frame_rgb = self._render_diorama_frame(t, depth_items=depth_items, shake=shake)
            cur_pose: Dict[str, Any] = {"motion_blur": float(self.cfg.get("motion_blur", 0.0))}
        else:
            cur_pose = self.pose(t)
            z_focus = self.focus_z_at(t)

            # Ray-march fast path when configured with continuous depth_map
            if self._ray_march_active and self._depth_plate is not None and self._depth_map is not None:
                rm_pose = dict(cur_pose)
                if "mode" in self.cfg and self.cfg["mode"] != "ray_march":
                    rm_pose["mode"] = self.cfg["mode"]
                if z_focus is not None:
                    rm_pose["focus_depth"] = clamp(1.0 - z_focus, 0.0, 1.0)
                    rm_pose["dof_strength"] = self.dof_strength
                if "depth_scale" in self.cfg:
                    rm_pose["depth_scale"] = float(self.cfg["depth_scale"])
                frame_rgb = depth_map_warp(self._depth_plate, self._depth_map, rm_pose, W, H)

                # Optional Z-occluded depth items in ray-march mode using continuous depth map
                if depth_items:
                    canvas = frame_rgb.astype(np.float32)
                    for item in depth_items:
                        plane = self._prepare_depth_item(item, t)
                        if plane is None:
                            continue
                        sig = self.sigma_for_depth(plane["z"], z_focus, plane["blur_mult"])
                        warped = self._warp_from_pyramid(
                            plane["pyramid"], plane["z"], cur_pose, sig,
                            plane["scale"], (0.0, 0.0), False, shake,
                        )
                        # Depth map uses 1.0=closest, plane z uses 0.0=closest
                        item_d = 1.0 - plane["z"]
                        vis_mask = np.clip((item_d - self._depth_map + 0.03) / 0.06, 0.0, 1.0)
                        a = (warped[..., 3].astype(np.float32) * (plane["opacity"] / 255.0)) * vis_mask
                        canvas *= (1.0 - a[..., None])
                        canvas += warped[..., :3].astype(np.float32) * (plane["opacity"] * vis_mask[..., None])
                        plane["pyramid"].release()
                    frame_rgb = np.clip(canvas + 0.5, 0.0, 255.0).astype(np.uint8)
            else:
                # Multi-plane 3D pinhole compositor
                stack: List[Tuple[float, int, Dict[str, Any]]] = []
                order = 0
                for L in (self.layers or []):
                    stack.append((-L["z"], order, L))
                    order += 1

                temp_pyramids: List[_DoFMipPyramid] = []
                if depth_items:
                    for item in depth_items:
                        plane = self._prepare_depth_item(item, t)
                        if plane is not None:
                            stack.append((-plane["z"], order, plane))
                            temp_pyramids.append(plane["pyramid"])
                            order += 1

                # Sort back-to-front: z=1.0 (furthest BG) first, z=0.0 (closest FG) last
                stack.sort(key=lambda tup: (tup[0], tup[1]))

                canvas: Optional[np.ndarray] = None
                for _, _, L in stack:
                    sig = self.sigma_for_depth(L["z"], z_focus, L["blur_mult"])
                    off_px = self._offset_px(L["offset"], L["drift"], dt)
                    warped = self._warp_from_pyramid(
                        L["pyramid"],
                        z=L["z"],
                        pose=cur_pose,
                        sigma=sig,
                        layer_scale=L["scale"],
                        offset_px=off_px,
                        reflect_border=bool(L["is_bg"]),
                        shake=shake,
                    )
                    if L.get("grad_blur"):
                        warped = self._apply_grad_blur(
                            warped, L["pyramid"], L["grad_blur"],
                            z=L["z"], pose=cur_pose, base_sigma=sig,
                            layer_scale=L["scale"], offset_px=off_px,
                            reflect_border=bool(L["is_bg"]), shake=shake,
                        )

                    if canvas is None:
                        if warped.shape[2] == 3:
                            canvas = warped.astype(np.float32)
                        else:
                            canvas = np.zeros((H, W, 3), dtype=np.float32)
                            op = L["opacity"]
                            a = warped[..., 3:4].astype(np.float32) * (op / 255.0)
                            canvas = canvas * (1.0 - a) + warped[..., :3].astype(np.float32) * op
                    else:
                        if warped.shape[2] == 3:
                            op = L["opacity"]
                            if op >= 0.999:
                                canvas = warped.astype(np.float32)
                            else:
                                canvas *= (1.0 - op)
                                canvas += warped.astype(np.float32) * op
                        else:
                            op = L["opacity"]
                            a = warped[..., 3:4].astype(np.float32) * (op / 255.0)
                            canvas *= (1.0 - a)
                            if op < 0.999:
                                canvas += warped[..., :3].astype(np.float32) * np.float32(op)
                            else:
                                canvas += warped[..., :3].astype(np.float32)

                for tp in temp_pyramids:
                    tp.release()

                if canvas is None:
                    frame_rgb = np.zeros((H, W, 3), dtype=np.uint8)
                else:
                    frame_rgb = np.clip(canvas + 0.5, 0.0, 255.0).astype(np.uint8)

        # Photographic grade (note: for multi-layer selective_color, non-hero layers are already
        # archival monochrome and hero is already vibrant, so we only add subtle cinema finish)
        if self.grade not in ("none", "off", ""):
            if self.grade == "selective_color" and not self._ray_march_active and not self._diorama_active and self.layers and len(self.layers) > 1:
                # Subtle cinema finish without re-desaturating the vivid hero
                frame_rgb = apply_grade(frame_rgb, "vox_cinema", strength=0.35 * self.grade_strength, seed=self.seed)
            else:
                h_mask = None
                if self.grade == "selective_color" and self._depth_map is not None:
                    fd = 1.0 - self.hero_z
                    h_mask = np.exp(-(((self._depth_map - fd) / 0.18) ** 2)).astype(np.float32)
                frame_rgb = apply_grade(
                    frame_rgb, self.grade, hero_mask=h_mask, strength=self.grade_strength, seed=self.seed
                )

        # Peak velocity motion blur during rapid camera bursts
        mb_gain = float(cur_pose.get("motion_blur", 0.0))
        if mb_gain > 1e-3 and dt > 1e-4:
            dt_step = 1.0 / max(24.0, self.fps)
            if self._diorama_active:
                cam_now = self.diorama_camera_at(t)
                frame_rgb = apply_velocity_motion_blur(
                    frame_rgb,
                    vel_tx=-cam_now["vx"] * dt_step * 0.45,
                    vel_ty=-cam_now["vy"] * dt_step * 0.45,
                    vel_tz=cam_now["vz"] * dt_step * 0.45,
                    W=W,
                    H=H,
                    gain=mb_gain,
                )
            else:
                prev_pose = self.pose(max(self.t0, float(t) - dt_step))
                frame_rgb = apply_velocity_motion_blur(
                    frame_rgb,
                    vel_tx=cur_pose["tx"] - prev_pose["tx"],
                    vel_ty=cur_pose["ty"] - prev_pose["ty"],
                    vel_tz=cur_pose["tz"] - prev_pose["tz"],
                    W=W,
                    H=H,
                    gain=mb_gain,
                )

        # Optional `print_to_full` physical print intro (supports both `duration` and `dur`)
        if self.intro and str(self.intro.get("type", "")).lower() == "print_to_full":
            intro_dur = max(0.1, float(self.intro.get("duration", self.intro.get("dur", 0.9))))
            if 0.0 <= dt < intro_dur:
                if self._paper_bg is None:
                    paper_kind = str(self.intro.get("paper", "kraft"))
                    self._paper_bg = _procedural_desk_paper(paper_kind, W, H, self.look)
                p_intro = clamp(dt / intro_dur, 0.0, 1.0)
                frame_rgb = _compose_print_to_full(
                    frame_rgb,
                    self._paper_bg,
                    p=p_intro,
                    S=self.S,
                    tilt_deg=float(self.intro.get("tilt_deg", -2.6)),
                    scale_from=float(self.intro.get("scale_from", 0.64)),
                )
                # Subtle zoom velocity blur at peak speed of print_to_full pull-in
                if bool(self.intro.get("motion_blur", True)):
                    dt_step = 1.0 / max(24.0, self.fps)
                    p_prev = clamp((dt - dt_step) / intro_dur, 0.0, 1.0)
                    dv = ease_in_out_cubic(p_intro) - ease_in_out_cubic(p_prev)
                    sc_from = float(self.intro.get("scale_from", 0.64))
                    vel_z = dv * (1.0 - sc_from) * 1.4
                    if vel_z > 0.008:
                        frame_rgb = apply_velocity_motion_blur(
                            frame_rgb, 0.0, 0.0, vel_z, W, H, gain=0.45
                        )

        return Image.fromarray(frame_rgb)


__all__ = [
    "PRESETS",
    "GRADES",
    "DOF_MODES",
    "SCENE_CONFIG_KEYS",
    "DEPTH_CAMERA_MODES",
    "DIORAMA_CAMERA_MODES",
    "DIORAMA_MODES",
    "GROUND_PLANE_MODES",
    "MAX_LIVE_STAGES",
    "_LIVE",
    "DepthStage",
    "apply_grade",
    "depth_map_warp",
    "sample_photo_palette",
    "speed_ramp_curve",
    "cubic_bezier_ease",
    "pose_at",
    "compute_plane_homography",
    "warp_plane",
    "inpaint_behind_cutout",
    "auto_split_layers",
    "apply_velocity_motion_blur",
    "get_depth_config",
    "is_depth_scene",
]


# ====================================================================== built-in smoke check
if __name__ == "__main__":
    class _DummyEng:
        W, H, S, fps = 640, 360, 360 / 1080.0, 24
        look = {"bg": (204, 182, 150), "paper": True}
        warnings: List[str] = []

    bg = Image.new("RGB", (640, 360), (42, 74, 128))
    hero = Image.new("RGBA", (640, 360), (0, 0, 0, 0))
    ImageDraw.Draw(hero).polygon([(220, 320), (320, 90), (420, 320)], fill=(235, 110, 48, 255))
    fg = Image.new("RGBA", (640, 360), (0, 0, 0, 0))
    ImageDraw.Draw(fg).rectangle([0, 250, 640, 360], fill=(24, 38, 28, 255))

    sc = {
        "id": "smoke",
        "t0": 0.0,
        "t1": 3.0,
        "depth25d": {
            "preset": "dolly_in_hero",
            "dof": "lock_mid",
            "grad_blur": "bottom",
            "layers": [
                {"src": bg, "z": 1.0, "is_bg": True},
                {"src": hero, "z": 0.5, "hero": True},
                {"src": fg, "z": 0.05},
            ],
        },
    }
    st = DepthStage(_DummyEng(), sc)
    out = st.render(1.5)
    print("Smoke OK:", out.size, out.mode, "presets:", len(PRESETS), "palette:", sample_photo_palette(out)["hex"])
