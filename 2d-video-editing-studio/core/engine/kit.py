# -*- coding: utf-8 -*-
"""kit.py: drawing toolkit for the engine -- shaped text (Devanagari via raqm),
frames (sticker / polaroid / print / card / paper / clean), stamps, pins,
strings, doodle accents, procedural backgrounds and easing.

Everything returns RGBA sprites sized to their real ink bounds (+ padding), so
the layout engine always knows the true footprint: nothing gets clipped and
nothing silently overlaps.
"""
from __future__ import annotations

import io, math, os, re, shutil, subprocess, tempfile, unicodedata, zlib
from functools import lru_cache

import numpy as np
from PIL import Image, ImageDraw, ImageFilter, ImageFont, features

try:
    from . import styles
except (ImportError, ValueError):
    import styles

ROOT = os.path.dirname(os.path.dirname(os.path.dirname(os.path.realpath(__file__))))
FONTS = os.path.join(ROOT, "fonts")
DEV = re.compile("[ऀ-ॿ]")
RAQM_OK = bool(features.check("raqm"))


def _get_collage():
    try:
        from . import collage as _mod
        return _mod
    except (ImportError, ValueError):
        import collage as _mod
        return _mod


def _check_ffmpeg_ass():
    """Return True if ffmpeg is installed and compiled with libass (`ass` video filter)."""
    ff = shutil.which("ffmpeg")
    if not ff:
        return False
    try:
        res = subprocess.run([ff, "-hide_banner", "-filters"], capture_output=True, text=True, timeout=6)
        return bool(res.returncode == 0 and re.search(r"\bass\b", res.stdout or ""))
    except Exception:
        return False


HAS_COMPLEX_SHAPING = RAQM_OK or _check_ffmpeg_ass()


# ------------------------------------------------------------------ easing
def clamp(v, a=0.0, b=1.0):
    return a if v < a else b if v > b else v

def ease_out_expo(p):
    return 1.0 if p >= 1 else 1 - 2 ** (-10 * p)

def ease_out_cubic(p):
    return 1 - (1 - p) ** 3

def ease_in_out(p):
    return p * p * (3 - 2 * p)

def ease_out_back(p, s=1.6):
    p -= 1
    return 1 + (s + 1) * p ** 3 + s * p ** 2

def ease_out_quint(p):
    p = clamp(p)
    return 1.0 - (1.0 - p) ** 5

def ease_in_out_quint(p):
    p = clamp(p)
    return 16.0 * p ** 5 if p < 0.5 else 1.0 - ((-2.0 * p + 2.0) ** 5) / 2.0

def spring_smooth(p, damping=0.78, freq=6.2):
    p = clamp(p)
    if p >= 0.999:
        return 1.0
    return 1.0 - math.exp(-damping * 8.0 * p) * math.cos(freq * p)


def snap_settle(p, w=0.942, tau=0.118):
    """Measured snappy exponential arrival with subtle settle tail (w=0.942, tau=0.118)."""
    p = clamp(float(p))
    if p <= 0.0:
        return 0.0
    if p >= 1.0:
        return 1.0
    t = max(1e-4, float(tau))
    norm = 1.0 - math.exp(-1.0 / t)
    fast = (1.0 - math.exp(-p / t)) / max(1e-9, norm)
    tail = 1.0 - (1.0 - p) ** 2
    return float(w) * fast + (1.0 - float(w)) * tail


def soft_land(p, k=3.41):
    """Measured smooth deceleration landing curve (k=3.41)."""
    p = clamp(float(p))
    return 1.0 - (1.0 - p) ** float(k)


def soft_in_out(p, power=1.42):
    """Symmetric gentle S-curve easing (power=1.42)."""
    p = clamp(float(p))
    pw = max(0.1, float(power))
    if p < 0.5:
        return 0.5 * ((2.0 * p) ** pw)
    return 1.0 - 0.5 * ((2.0 * (1.0 - p)) ** pw)


def accel_exit(p, power=2.6):
    """Smooth accelerating exit curve (power=2.6)."""
    p = clamp(float(p))
    return p ** float(power)


def manim_smooth(p):
    """Manim sigmoid rate function normalized cleanly to [0, 1]."""
    p = clamp(float(p))
    if p <= 0.0:
        return 0.0
    if p >= 1.0:
        return 1.0
    s0 = 1.0 / (1.0 + math.exp(5.0))
    s1 = 1.0 / (1.0 + math.exp(-5.0))
    sp = 1.0 / (1.0 + math.exp(-10.0 * (p - 0.5)))
    return (sp - s0) / (s1 - s0)


def manim_overshoot_pop(p, peak=1.06):
    """C1-smooth elastic pop that overshoots gently to `peak` at p=0.65 and settles to 1.0."""
    p = clamp(float(p))
    if p <= 0.0:
        return 0.0
    if p >= 1.0:
        return 1.0
    pk = float(peak)
    if p <= 0.65:
        return pk * ease_out_cubic(p / 0.65)
    return pk - (pk - 1.0) * ease_in_out((p - 0.65) / 0.35)


# ---- V4.2 Universal Cinema Motion Curves (ported from mg-kit/ease.js: 12 human-film curves + AE beziers) ----
def cubic_bezier(x1, y1, x2, y2):
    """Exact Newton-Raphson + bisection cubic-bezier solver matching After Effects / CSS motion graphs."""
    cx = 3.0 * x1
    bx = 3.0 * (x2 - x1) - cx
    ax = 1.0 - cx - bx
    cy = 3.0 * y1
    by = 3.0 * (y2 - y1) - cy
    ay = 1.0 - cy - by

    def _fn(t):
        t = clamp(float(t))
        if t <= 0.0:
            return 0.0
        if t >= 1.0:
            return 1.0
        u = t
        for _ in range(8):
            x = ((ax * u + bx) * u + cx) * u - t
            if abs(x) < 1e-5:
                return ((ay * u + by) * u + cy) * u
            dx = (3.0 * ax * u + 2.0 * bx) * u + cx
            if abs(dx) < 1e-5:
                break
            u -= x / dx
        lo, hi = 0.0, 1.0
        u = t
        for _ in range(18):
            x = ((ax * u + bx) * u + cx) * u
            if abs(x - t) < 1e-5:
                break
            if t > x:
                lo = u
            else:
                hi = u
            u = 0.5 * (lo + hi)
        return ((ay * u + by) * u + cy) * u

    return _fn


def crash_in(p, amp=2.0, ta=0.19, td=0.218):
    """Measured snappy impact overshoot (peak ~1.18 at t=0.27) for punchy props & comedic beats."""
    p = clamp(float(p))
    if p <= 0.0:
        return 0.0
    if p >= 1.0:
        return 1.0
    f = lambda t: (1.0 + amp * math.exp(-t / td)) * (1.0 - math.exp(-t / ta))
    return f(p) / max(1e-9, f(1.0))


def _damped_spring(p, c, om):
    p = clamp(float(p))
    if p <= 0.0:
        return 0.0
    if p >= 1.0:
        return 1.0
    f = lambda t: 1.0 - math.exp(-c * t) * (math.cos(om * t) + (c / om) * math.sin(om * t))
    return f(p) / max(1e-9, f(1.0))


def pop_over(p):
    """Measured organic spring overshoot (peak 1.08 at t=0.72) — silkier & livelier than raw ease_back."""
    return _damped_spring(p, 2.67, 4.36)


def bounce_hard(p):
    """Playful elastic overshoot (peak 1.48) for comedic surprise props."""
    return _damped_spring(p, 1.34, 5.07)


def whip_out(p):
    p = clamp(float(p))
    return 1.0 - (1.0 - p) ** 2.52


def glide_out(p):
    p = clamp(float(p))
    return 1.0 - (1.0 - p) ** 1.70


def gentle_in(p):
    p = clamp(float(p))
    return p ** 2.07


def crash_out(p):
    p = clamp(float(p))
    return p ** 3.97


def out_elastic(p):
    p = clamp(float(p))
    if p <= 0.0:
        return 0.0
    if p >= 1.0:
        return 1.0
    return (2.0 ** (-10.0 * p)) * math.sin((p * 10.0 - 0.75) * (2.0 * math.pi / 3.0)) + 1.0


def in_out_sine(p):
    p = clamp(float(p))
    return 0.5 - 0.5 * math.cos(math.pi * p)


def in_out_cubic(p):
    p = clamp(float(p))
    return 4.0 * p * p * p if p < 0.5 else 1.0 - ((-2.0 * p + 2.0) ** 3) * 0.5


def in_out_quart(p):
    p = clamp(float(p))
    return 8.0 * (p ** 4) if p < 0.5 else 1.0 - ((-2.0 * p + 2.0) ** 4) * 0.5


fast_snap = cubic_bezier(0.16, 1.0, 0.30, 1.0)       # Apple keynote / AE smooth settle
silk_flow = cubic_bezier(0.45, 0.0, 0.15, 1.0)       # buttery cinema transition curve
ben_marriott = cubic_bezier(0.70, 0.0, 0.30, 1.0)    # classic high-tension AE ease
clip_whip = cubic_bezier(0.70, 0.0, 0.0, 1.0)        # high-velocity whip arrive


def squash_stretch(p, intensity=0.14):
    """Volume-preserving anticipation -> stretch -> squash -> settle (sx, sy) for lively organic pops."""
    p = clamp(float(p))
    if p <= 0.0 or p >= 1.0:
        return 1.0, 1.0
    # Smoothly stretches tall during fast rise, squashes wide at apex landing, damps cleanly to (1, 1)
    env = math.exp(-p * 4.4) * math.sin(p * math.pi * 2.5)
    amp = float(intensity) * env
    sx = max(0.72, min(1.32, 1.0 - amp))
    sy = max(0.72, min(1.32, 1.0 / sx))
    return sx, sy


def micro_impact(dt, max_px=3.0, decay=18.0):
    """Decaying tactile landing recoil (0.25s) ported from mg-kit/shake.js:impact()."""
    if dt < 0.0 or dt > 0.35:
        return 0.0, 0.0
    k = math.exp(-dt * float(decay))
    return math.sin(dt * 90.0) * float(max_px) * k, math.cos(dt * 77.0) * float(max_px) * 0.7 * k


def living_float(t, amp_y=3.5, amp_rot=0.9, seed=0):
    """Ultra-smooth deterministic gentle floating breath so landed props feel alive (zero jitter)."""
    ph = float(seed) * 1.73
    dy = math.sin(t * 2.1 + ph) * float(amp_y)
    rot = math.sin(t * 1.45 + ph * 0.7 + 0.9) * float(amp_rot)
    return dy, rot


def optical_blur_rgba(im, blur_px, vx=0.0, vy=0.0):
    """Fast continuous anisotropic optical/motion blur via downsampling + bicubic upsampling
    (ported from mg-kit/text.js:drawOpticalText — zero ghosting, Android-fast, pure Pillow)."""
    bp = float(blur_px)
    if bp < 0.55 or im is None:
        return im
    W, H = im.size
    if W < 4 or H < 4:
        return im
    mag = math.hypot(vx, vy)
    if mag > 0.01:
        ax, ay = abs(vx) / mag, abs(vy) / mag
        sx = 1.0 / (1.0 + bp * (0.12 + 0.55 * ax))
        sy = 1.0 / (1.0 + bp * (0.12 + 0.55 * ay))
    else:
        sx = sy = 1.0 / (1.0 + bp * 0.42)
    bw = max(2, int(round(W * sx)))
    bh = max(2, int(round(H * sy)))
    if bw >= W and bh >= H:
        return im
    small = im.resize((bw, bh), Image.BILINEAR)
    if bp > 5.0 and bw >= 6 and bh >= 6:
        small = small.resize((max(2, int(round(bw * 0.68))), max(2, int(round(bh * 0.68)))), Image.BILINEAR)
    return small.resize((W, H), Image.BICUBIC)


def masked_slide_up(im, progress, from_frac=0.95):
    """AE masked baseline slide-up (`ae-slide-up` / `textRiseMask`): sprite glides upward out of its own
    hard baseline clip window with `fast_snap` deceleration — zero translucent fade ghosting."""
    p = clamp(float(progress))
    if p >= 0.999:
        return im
    if p <= 0.001:
        return Image.new("RGBA", im.size, (0, 0, 0, 0))
    W, H = im.size
    k = fast_snap(p)
    dy = int(round(H * float(from_frac) * (1.0 - k)))
    out = Image.new("RGBA", (W, H), (0, 0, 0, 0))
    if dy < H:
        src_crop = im.crop((0, 0, W, max(1, H - dy)))
        out.paste(src_crop, (0, dy))
    alpha = clamp(p * 2.4)
    if alpha < 0.999:
        out = with_alpha(out, alpha)
    return out


_EASE_MAP = {
    "linear": lambda p: clamp(float(p)),
    "cruise": lambda p: clamp(float(p)),
    "snap_settle": snap_settle,
    "snap": snap_settle,
    "soft_land": soft_land,
    "land": soft_land,
    "soft_in_out": soft_in_out,
    "accel_exit": accel_exit,
    "exit": accel_exit,
    "crash_in": crash_in,
    "pop_over": pop_over,
    "bounce_hard": bounce_hard,
    "whip": whip_out,
    "whip_out": whip_out,
    "glide": glide_out,
    "glide_out": glide_out,
    "gentle_in": gentle_in,
    "crash_out": crash_out,
    "fast_snap": fast_snap,
    "silk_flow": silk_flow,
    "ben_marriott": ben_marriott,
    "clip_whip": clip_whip,
    "out_elastic": out_elastic,
    "in_out_sine": in_out_sine,
    "in_out_cubic": in_out_cubic,
    "in_out_quart": in_out_quart,
    "manim_smooth": manim_smooth,
    "smooth": manim_smooth,
    "manim_overshoot_pop": manim_overshoot_pop,
    "overshoot": manim_overshoot_pop,
    "overshoot_pop": manim_overshoot_pop,
    "ease_out_expo": ease_out_expo,
    "expo": ease_out_expo,
    "ease_out_cubic": ease_out_cubic,
    "cubic": ease_out_cubic,
    "ease_in_out": ease_in_out,
    "in_out": ease_in_out,
    "ease_out_back": ease_out_back,
    "back": ease_out_back,
    "ease_out_quint": ease_out_quint,
    "quint": ease_out_quint,
    "ease_in_out_quint": ease_in_out_quint,
    "spring": spring_smooth,
    "spring_smooth": spring_smooth,
}


def ease(name, p):
    """Named easing dispatcher supporting all measured and classic curves."""
    fn = _EASE_MAP.get(str(name or "ease_out_cubic").lower(), ease_out_cubic)
    return fn(clamp(float(p)))

def feathered_wipe(im, progress, feather_px=28):
    """Smooth left-to-right feathered alpha wipe (never slices cards or shadows with a hard straight razor edge)."""
    p = clamp(progress)
    if p >= 0.999:
        return im
    if p <= 0.001:
        return Image.new("RGBA", im.size, (0, 0, 0, 0))
    W, H = im.size
    feather = max(4.0, float(feather_px))
    edge = p * (W + feather)
    xs = np.arange(W, dtype=np.float32)[None, :]
    mask = np.clip((edge - xs) / feather, 0.0, 1.0)
    a = np.asarray(im.getchannel("A"), dtype=np.float32) * mask
    out = im.copy()
    out.putalpha(Image.fromarray(a.astype(np.uint8)))
    return out


def sketch_draw_reveal(im, progress, seed=1, S=1.0, nib_color=(200, 50, 27)):
    """True 2-Phase Hand-Drawn Speed-Draw Reveal (V5.0 Doodle Studio):
      Phase 1 (0.00 -> 0.62): Extracts real ink outlines & edges from the AI illustration and
                              sketches the crisp charcoal ink linework onto the page FIRST.
      Phase 2 (0.42 -> 1.00): Sweeps vibrant marker/watercolor color washes across the ink lines!
    100% vectorized NumPy and deterministic for pixel-exact frame-cache parity.
    """
    p = clamp(progress)
    if p >= 0.999:
        return im
    if p <= 0.001:
        return Image.new("RGBA", im.size, (0, 0, 0, 0))
    W, H = im.size
    if W < 4 or H < 4:
        return im
    arr = np.asarray(im.convert("RGBA"), dtype=np.float32)
    rgb = arr[:, :, :3]
    alpha = arr[:, :, 3]

    # Normalized diagonal hand-sketch sweep field with lively back-and-forth crayon wave
    xn = np.linspace(0.0, 1.0, W, dtype=np.float32)[None, :]
    yn = np.linspace(0.0, 1.0, H, dtype=np.float32)[:, None]
    phase = float(seed % 19) * 0.63
    diag = 0.62 * xn + 0.38 * yn
    ripple = (
        0.055 * np.sin((yn * 18.0 - xn * 8.0) + phase)
        + 0.028 * np.sin((yn * 36.0 + xn * 14.0) + phase * 1.7)
    )
    field = diag + ripple

    # Extract true ink lines & high-contrast edges (dark ink strokes + Sobel magnitude)
    luma = 0.299 * rgb[:, :, 0] + 0.587 * rgb[:, :, 1] + 0.114 * rgb[:, :, 2]
    gx = np.abs(np.diff(luma, axis=1, prepend=luma[:, :1]))
    gy = np.abs(np.diff(luma, axis=0, prepend=luma[:1, :]))
    edge_mag = np.clip((gx + gy) / 48.0, 0.0, 1.0)
    dark_ink = np.clip((125.0 - luma) / 75.0, 0.0, 1.0)
    ink_strength = np.clip(np.maximum(dark_ink, edge_mag * 0.92), 0.0, 1.0)

    # Phase 1: Ink sketch frontier (fast, completes by p=0.68)
    p_ink = clamp(p / 0.68)
    f_ink = 0.085
    edge_ink = p_ink * (1.0 + f_ink * 1.6) - f_ink * 0.3
    mask_ink = np.clip((edge_ink - field) / f_ink, 0.0, 1.0)

    # Phase 2: Color marker/watercolor wash frontier (follows behind ink from p=0.36 -> 1.00)
    p_col = clamp((p - 0.36) / 0.64)
    f_col = 0.13
    edge_col = p_col * (1.0 + f_col * 1.6) - f_col * 0.3
    # Sweep color wash at a lively counter-angle for genuine brush-fill feel
    col_field = 0.44 * xn + 0.56 * yn - 0.045 * np.sin((xn * 15.0 + yn * 9.0) + phase)
    mask_col = np.clip((edge_col - col_field) / f_col, 0.0, 1.0) if p_col > 0.0 else np.zeros_like(mask_ink)

    # Composite: ink-sketch pixels appear first in crisp charcoal ink, then full RGB floods in!
    out_rgb = rgb.copy()
    ink_only = mask_ink * (1.0 - mask_col)
    # Darken ink-only stage toward crisp charcoal sketch linework (#1E1B18)
    charcoal = np.array((30.0, 27.0, 24.0), dtype=np.float32)[None, None, :]
    out_rgb = out_rgb * (1.0 - ink_only[..., None] * 0.72) + charcoal * (ink_only[..., None] * 0.72)
    # Alpha combines ink strokes (weighted by ink_strength) + full color wash
    eff_mask = np.clip(np.maximum(mask_ink * (0.18 + 0.82 * ink_strength), mask_col), 0.0, 1.0)

    out_arr = np.empty_like(arr)
    out_arr[:, :, :3] = out_rgb
    out_arr[:, :, 3] = alpha * eff_mask
    return Image.fromarray(np.clip(out_arr, 0, 255).astype(np.uint8), "RGBA")


def draw_doodle_sparks(cv, cx, cy, rx, ry, progress, color=(200, 50, 27), S=1.0, seed=1):
    """Draw lively hand-inked comic impact burst rays shooting outward around a hero reveal."""
    p = clamp(progress)
    if p <= 0.01 or p >= 0.99:
        return
    # Fade in fast, burst outward, fade out cleanly
    alpha_f = clamp(p / 0.18) * clamp((1.0 - p) / 0.42)
    a = int(round(235 * alpha_f))
    if a <= 4:
        return
    ov = Image.new("RGBA", cv.size, (0, 0, 0, 0))
    gd = ImageDraw.Draw(ov)
    col = tuple(int(c) for c in color[:3]) + (a,)
    lw = max(2, int(round(4.2 * S)))
    n_rays = 8
    e = ease_out_expo(p)
    for i in range(n_rays):
        ang = (2.0 * math.pi * i / n_rays) + ((seed % 7) * 0.14) + ((i % 2) * 0.08)
        r0 = 0.88 + 0.16 * e
        r1 = 0.96 + 0.34 * e
        x0 = cx + math.cos(ang) * rx * r0
        y0 = cy + math.sin(ang) * ry * r0
        x1 = cx + math.cos(ang) * rx * r1
        y1 = cy + math.sin(ang) * ry * r1
        gd.line([(x0, y0), (x1, y1)], fill=col, width=lw)
    cv.paste(ov, (0, 0), ov)


def doodle_circle_animated(text, size, look, max_w, S=1.0, variant=0, progress=1.0):
    """Studio editorial self-drawing accent ring (`0deg -> 390deg`) around crisp upright display type."""
    p = clamp(progress)
    is_dark_lk = sum(tuple(look.get("bg", (248, 246, 239)))[:3]) < 384
    ink = (247, 245, 238) if is_dark_lk else (24, 22, 20)
    t_im, _ = text_block(text, "pro_display", size * 0.92, ink, max_w - size * 1.4, max_lines=2, align="center")
    t_im = trim(t_im)
    pw, ph = int(size * 0.72), int(size * 0.48)
    w, h = t_im.width + pw * 2, t_im.height + ph * 2
    im = Image.new("RGBA", (w, h), (0, 0, 0, 0))
    patch_col = (22, 34, 30, 244) if is_dark_lk else (253, 250, 243, 246)
    d = ImageDraw.Draw(im)
    d.rounded_rectangle([pw * 0.20, ph * 0.18, w - pw * 0.20, h - ph * 0.18], radius=int(h * 0.46), fill=patch_col)
    txt_op = ease_out_cubic(clamp(p / 0.32))
    im.alpha_composite(with_alpha(t_im, txt_op), (pw, ph))
    accent_col = tuple(look.get("accent", (200, 50, 27)))[:3]
    pts = scribble_circle(w / 2, h / 2, w * 0.465, h * 0.445, n=96, wob=0.024, seed=variant % 43 + 3)
    pts = pts + pts[:len(pts) // 8]
    n_draw = max(2, int(round(len(pts) * ease_out_quint(p))))
    if n_draw >= 2:
        d.line(pts[:n_draw], fill=accent_col + (248,), width=max(4, int(round(size * 0.088))), joint="curve")
    return shadow(im, blur=int(10 * S), dy=int(5 * S), alpha=0.22)


def highlighter_animated(text, size, look, max_w, S=1.0, progress=1.0):
    """Broadcast-grade left-to-right editorial marker sweep behind crisp InterDisplay-ExtraBold type."""
    p = clamp(progress)
    hl_col = tuple(look.get("highlighter_color", (246, 190, 26)))[:3]
    t_im, _ = text_block(text, "pro_display", size * 0.94, (20, 19, 17), max_w - size, max_lines=2, align="center")
    t_im = trim(t_im)
    pad_x, pad_y = int(size * 0.54), int(size * 0.26)
    w, h = t_im.width + pad_x * 2, t_im.height + pad_y * 2
    im = Image.new("RGBA", (w, h), (0, 0, 0, 0))
    sweep = ease_out_quint(p)
    if sweep > 0.02:
        d = ImageDraw.Draw(im)
        r = max(4, int(round(6 * S)))
        x0 = int(pad_x * 0.35)
        x1 = x0 + int((w - pad_x * 0.70) * sweep)
        if x1 > x0 + 4:
            d.rounded_rectangle([x0, int(h * 0.10), x1, int(h * 0.92)], radius=r, fill=hl_col + (236,))
    im.alpha_composite(with_alpha(t_im, ease_out_cubic(clamp(p / 0.28))), (pad_x, pad_y))
    return shadow(im, blur=int(6 * S), dy=int(3 * S), alpha=0.14)


# ------------------------------------------------------------------ fonts & text
@lru_cache(maxsize=128)
def _font(rel, size):
    """rel is a path under fonts/, optionally 'path@700' to pick a weight on a variable font."""
    path, _, wght = rel.partition("@")
    full = path if os.path.isabs(path) else os.path.join(FONTS, path)
    kwargs = {"layout_engine": ImageFont.Layout.RAQM} if RAQM_OK else {}
    f = ImageFont.truetype(full, max(8, int(size)), **kwargs)
    if wght:
        try:
            f.set_variation_by_axes([float(wght)])
        except Exception:
            pass
    return f


_FALLBACK_ROLES = {
    "label": ("english/Manrope-Bold.ttf", "hindi/NotoSansDevanagari-Bold.ttf"),
}


def _font_rel(role, text=""):
    pair = styles.FONT_FILES.get(role) or _FALLBACK_ROLES.get(role) or styles.FONT_FILES["headline"]
    lat, dev = pair
    return dev if DEV.search(text or "") else lat


def _num_font_role(text, default="mono"):
    """Promote monospace numbers/labels to 'label' (Manrope-Bold / NotoSansDevanagari-Bold)
    whenever ₹, non-ASCII currency symbols, or Devanagari appear (SpaceMono-Bold renders ₹ as a tiny dot)."""
    s = str(text or "")
    if "₹" in s or DEV.search(s):
        return "label"
    for ch in s:
        if ord(ch) > 127 and unicodedata.category(ch) == "Sc":
            return "label"
    return default


def font(role, size, text=""):
    return _font(_font_rel(role, text), int(size))


def _ass_escape_filter_path(p):
    """Escape a filesystem path for FFmpeg's ass='...':fontsdir='...' filter arguments."""
    s = p.replace("\\", "/")
    s = s.replace(":", "\\:")
    s = s.replace("'", "\\'")
    s = s.replace("[", "\\[").replace("]", "\\]")
    return s


def _ass_escape_text(t):
    return t.replace("{", "\\{").replace("}", "\\}").replace("\n", "\\N")


def _ass_bgr(col):
    r, g, b = int(clamp(col[0], 0, 255)), int(clamp(col[1], 0, 255)), int(clamp(col[2], 0, 255))
    return f"&H00{b:02X}{g:02X}{r:02X}"


@lru_cache(maxsize=512)
def _libass_render_cached(text, font_rel, size_int, color_rgb, stroke_int, stroke_rgb):
    """Internal cached FFmpeg/libass complex-script rasterizer.
    Returns (tight_rgba_image, y_offset_from_margin_v, ass_fontsize)."""
    if not text or not text.strip():
        return Image.new("RGBA", (1, 1), (0, 0, 0, 0)), 0, size_int

    ff = shutil.which("ffmpeg")
    if not ff:
        return None, 0, size_int

    path, _, wght = font_rel.partition("@")
    full_path = os.path.abspath(path if os.path.isabs(path) else os.path.join(FONTS, path))
    fonts_dir = os.path.dirname(full_path)

    f = _font(font_rel, size_int)
    fam, sty = f.getname()
    is_bold = ("Bold" in sty) or ("Black" in sty) or ("Heavy" in sty) or (bool(wght) and float(wght) >= 600.0)
    is_italic = ("Italic" in sty) or ("Oblique" in sty)
    bold_flag = -1 if is_bold else 0
    italic_flag = -1 if is_italic else 0

    ass_fs = max(12, int(round(size_int * 1.56)))
    margin_x = max(16, int(size_int * 0.40) + stroke_int * 2)
    margin_v = max(16, int(size_int * 0.45) + stroke_int * 2)
    est_w = max(float(size_int) * len(text) * 0.72, float(f.getlength(text)))
    W_est = max(128, min(4096, int(est_w * 1.75 + size_int * 2.5 + margin_x * 2)))
    H_est = max(64, min(2048, int(ass_fs * 2.0 + margin_v * 2 + stroke_int * 4)))
    W_est += W_est % 2
    H_est += H_est % 2

    prim = _ass_bgr(color_rgb)
    outl = _ass_bgr(stroke_rgb)
    safe_txt = _ass_escape_text(text)

    ass_doc = (
        "[Script Info]\n"
        "ScriptType: v4.00+\n"
        f"PlayResX: {W_est}\n"
        f"PlayResY: {H_est}\n"
        "ScaledBorderAndShadow: yes\n"
        "\n"
        "[V4+ Styles]\n"
        "Format: Name, Fontname, Fontsize, PrimaryColour, SecondaryColour, OutlineColour, BackColour, "
        "Bold, Italic, Underline, StrikeOut, ScaleX, ScaleY, Spacing, Angle, BorderStyle, Outline, "
        "Shadow, Alignment, MarginL, MarginR, MarginV, Encoding\n"
        f"Style: Default,{fam},{ass_fs},{prim},{prim},{outl},&H00000000,{bold_flag},{italic_flag},"
        f"0,0,100,100,0,0,1,{stroke_int},0,7,{margin_x},{margin_x},{margin_v},1\n"
        "\n"
        "[Events]\n"
        "Format: Layer, Start, End, Style, Name, MarginL, MarginR, MarginV, Effect, Text\n"
        f"Dialogue: 0,0:00:00.00,0:00:01.00,Default,,0,0,0,,{safe_txt}\n"
    )

    try:
        with tempfile.TemporaryDirectory(prefix="kit_ass_") as td:
            ass_path = os.path.join(td, "line.ass")
            with open(ass_path, "w", encoding="utf-8") as fh:
                fh.write(ass_doc)
            esc_ass = _ass_escape_filter_path(ass_path)
            esc_dir = _ass_escape_filter_path(fonts_dir)
            vf = f"ass='{esc_ass}':fontsdir='{esc_dir}':shaping=complex:alpha=1"
            src = f"color=c=black@0.0:s={W_est}x{H_est}:d=0.1,format=rgba"
            cmd = [
                ff, "-y", "-loglevel", "error",
                "-f", "lavfi", "-i", src,
                "-vf", vf,
                "-frames:v", "1",
                "-f", "image2pipe", "-vcodec", "png", "-",
            ]
            res = subprocess.run(cmd, capture_output=True, timeout=12)
            if res.returncode != 0 or not res.stdout:
                return None, 0, ass_fs
            raw_im = Image.open(io.BytesIO(res.stdout)).convert("RGBA")
            bb = raw_im.getchannel("A").getbbox()
            if not bb:
                return Image.new("RGBA", (1, 1), (0, 0, 0, 0)), 0, ass_fs
            cropped = raw_im.crop(bb)
            return cropped, int(bb[1] - margin_v), ass_fs
    except Exception:
        return None, 0, ass_fs


def _libass_render_text(text, font_rel, size, color, stroke=0, stroke_color=(0, 0, 0)):
    """Cached HarfBuzz/FFmpeg libass complex-script text rasterizer (Devanagari conjuncts & matras).
    Returns a tight-cropped RGBA PIL.Image with metadata `info['y_offset']` for exact baseline
    and shirorekha alignment across adjacent words."""
    size_int = max(8, int(round(size)))
    col_rgb = (int(color[0]), int(color[1]), int(color[2]))
    st_int = max(0, int(round(stroke)))
    st_rgb = (int(stroke_color[0]), int(stroke_color[1]), int(stroke_color[2]))
    im, y_off, ass_fs = _libass_render_cached(str(text), str(font_rel), size_int, col_rgb, st_int, st_rgb)
    if im is None:
        # Safe Pillow fallback if ffmpeg unavailable at runtime
        f = _font(font_rel, size_int)
        pad = max(8, int(size_int * 0.4) + st_int)
        tw = max(8, int(f.getlength(text or " ") + pad * 2))
        th = max(16, int(size_int * 2.0 + pad * 2))
        fb = Image.new("RGBA", (tw, th), (0, 0, 0, 0))
        ImageDraw.Draw(fb).text(
            (pad, pad + int(size_int * 0.9)), str(text), font=f,
            fill=col_rgb + (255,), anchor="ls", stroke_width=st_int, stroke_fill=st_rgb + (255,),
        )
        bb = fb.getchannel("A").getbbox()
        out = fb.crop(bb) if bb else Image.new("RGBA", (1, 1), (0, 0, 0, 0))
        out.info["y_offset"] = (bb[1] - pad) if bb else 0
        out.info["ass_fs"] = ass_fs
        return out
    out = im.copy()
    out.info["y_offset"] = y_off
    out.info["ass_fs"] = ass_fs
    return out

MARKS = {"*": "acc", "^": "alt", "_": "hl", "~": "ul"}
LEAD = "({'\"“‘"
TRAIL = ")]}'\"”’।॥,.!?:;"

# symbols the bundled Hindi/display fonts don't contain -> nearest glyph they do (no tofu boxes on screen)
GLYPH_SUBS = {"→": "»", "⟶": "»", "➜": "»", "←": "«", "⟵": "«", "✓": "√", "✔": "√", "✗": "x", "✘": "x",
              "•": "·", "…": "...", "“": '"', "”": '"', "‘": "'", "’": "'", "×": "x"}

SUPERSCRIPTS = {
    "⁰": "0", "¹": "1", "²": "2", "³": "3", "⁴": "4",
    "⁵": "5", "⁶": "6", "⁷": "7", "⁸": "8", "⁹": "9",
    "⁺": "+", "⁻": "-", "⁼": "=", "⁽": "(", "⁾": ")",
}

TOFU_EMOJI_PATTERN = re.compile(r"[\uFFFD\u25A0-\u25FF\U0001F000-\U0001FAFF\u2600-\u27BF]")
ALLOWED_SYMBOLS = {
    '*', '^', '_', '~', '[', ']', '$', '₹', '€', '£', '¥',
    '%', '+', '=', '<', '>', '/', '\\', '°', '«', '»', '·', '—', '–', '#', '@', '&',
}


def sanitize_scene_text(text):
    """Sanitizer function for every scene text string (title, subtitle, caption, label):
    - Normalizes Unicode to NFC so Devanagari matras stay combined with base consonants
    - Replaces superscripts (e.g. ³ -> 3, ² -> 2) so units like m3 don't trigger tofu boxes
    - Replaces common unsupported symbols with their safe substitutes
    - Strips tofu boxes, unrendered symbols and emojis
    - Allows valid letters (L), numbers (N), combining marks (M), punctuation (P), currency (Sc),
      spaces (Zs), ZWJ/ZWNJ (\u200C, \u200D), and rich markup characters (*, ^, _, ~, [, ])
    - Collapses consecutive whitespace and trims.
    """
    if not text or not isinstance(text, str):
        return ""
    text = unicodedata.normalize("NFC", text)
    text = text.replace("|", " ")
    for k, v in SUPERSCRIPTS.items():
        text = text.replace(k, v)
    for k, v in GLYPH_SUBS.items():
        text = text.replace(k, v)
    text = TOFU_EMOJI_PATTERN.sub("", text)
    cleaned = []
    for ch in text:
        cat = unicodedata.category(ch)
        if (
            cat[0] in ("L", "N", "M", "P")
            or cat in ("Zs", "Sc")
            or ch in ALLOWED_SYMBOLS
            or ch in ("\u200c", "\u200d")
        ):
            cleaned.append(ch)
    text = "".join(cleaned)
    return re.sub(r"\s+", " ", text).strip()


def safe_glyphs(text, f):
    text = sanitize_scene_text(text)
    out = []
    for ch in text:
        if ch in GLYPH_SUBS:
            try:
                if f.getmask(ch).getbbox() and ch not in "→⟶➜←⟵✓✔✗✘":
                    out.append(ch); continue
            except Exception:
                pass
            out.append(GLYPH_SUBS[ch])
        else:
            out.append(ch)
    return "".join(out)


def parse_rich(text):
    """Inline emphasis markup (spans may cover several words):
        *word*     accent colour          ^word^   second accent colour
        _word_     highlighter box        ==word== highlighter box
        [word]     outlined box           ~word~   hand-drawn underline
    Leading brackets/parens/quotes and trailing punctuation are stripped before markup
    detection and cleanly reattached so '(क्षत्रिय *ज्ञान*)' and '(*100%*)' leave zero stray '*'."""
    text = sanitize_scene_text(text)
    out, active = [], set()
    for tok in text.split():
        w = tok
        flags = set(active)
        lead = ""
        trail = ""

        # Peel leading punctuation and opening markup in any nesting order (e.g. '(*100%*)', '([word])', '[*word*]')
        while len(w) > 1:
            if w.startswith("==") and len(w) > 2 and w[2:].rstrip(TRAIL):
                flags.add("hl")
                active.add("hl")
                w = w[2:]
            elif w[0] in MARKS and w[1:].rstrip(TRAIL):
                m = MARKS[w[0]]
                flags.add(m)
                active.add(m)
                w = w[1:]
            elif w[0] == "[" and w[1:].rstrip(TRAIL):
                flags.add("box")
                active.add("box")
                w = w[1:]
            elif w[0] in LEAD:
                lead += w[0]
                w = w[1:]
            else:
                break

        # Peel trailing punctuation and closing markup in any nesting order (checking ']' as box-close before TRAIL)
        while len(w) > 1:
            if w.endswith("==") and "hl" in flags and len(w) > 2:
                active.discard("hl")
                w = w[:-2]
            elif w[-1] == "]" and "box" in flags:
                active.discard("box")
                w = w[:-1]
            elif w[-1] in MARKS and MARKS[w[-1]] in flags:
                active.discard(MARKS[w[-1]])
                w = w[:-1]
            elif w[-1] in TRAIL:
                trail = w[-1] + trail
                w = w[:-1]
            else:
                break

        out.append((lead + w + trail, frozenset(flags)))
    return out

def serialize(words):
    """Inverse of parse_rich for a list of (word, flags[, width]) -- used to re-render wrapped lines."""
    out = []
    for item in words:
        w, fl = item[0], item[1]
        for f, (a, b) in (("acc", ("*", "*")), ("alt", ("^", "^")), ("hl", ("_", "_")), ("ul", ("~", "~")), ("box", ("[", "]"))):
            if f in fl:
                w = a + w + b
        out.append(w)
    return " ".join(out)

def wrap(words, role, size, max_w, sample):
    f = font(role, size, sample)
    sp = f.getlength(" ")
    lines, cur, cw = [], [], 0.0
    for w, fl in words:
        ww = f.getlength(w)
        if cur and cw + sp + ww > max_w:
            lines.append(cur)
            cur, cw = [], 0.0
        cur.append((w, fl, ww))
        cw += (sp if len(cur) > 1 else 0) + ww
    if cur:
        lines.append(cur)
    return lines, f, sp

def _widest(lines, sp):
    return max(sum(w[2] for w in l) + sp * (len(l) - 1) for l in lines)

def fit_text(text, role, size, max_w, max_lines=2, min_size=18, balance=True):
    """Shrink until it wraps into max_lines within max_w, then BALANCE the lines
    (narrowest width that keeps the same line count) so no single orphan word
    hangs on the last line. Respects explicit `|` or `\\n` line breaks.
    Returns (size, lines, font, space)."""
    raw_str = str(text or "")
    if "|" in raw_str or "\n" in raw_str:
        parts = [seg.strip() for seg in re.split(r"[|\n]+", raw_str) if seg.strip()]
        if len(parts) > 1:
            s = size
            while True:
                all_lines, f_last, sp_last = [], None, 0
                for seg in parts:
                    ls, f_last, sp_last = wrap(parse_rich(seg), role, s, max_w, seg)
                    all_lines.extend(ls)
                if (_widest(all_lines, sp_last) <= max_w and len(all_lines) <= max(max_lines, len(parts))) or s <= min_size:
                    return s, all_lines, f_last, sp_last
                s = int(s * 0.92)
    words = parse_rich(text)
    s = size
    while True:
        lines, f, sp = wrap(words, role, s, max_w, text)
        if (len(lines) <= max_lines and _widest(lines, sp) <= max_w) or s <= min_size:
            break
        s = int(s * 0.92)
    if balance and len(lines) > 1:
        lo, hi = _widest(lines, sp) * 0.4, _widest(lines, sp)
        best = lines
        for _ in range(12):
            mid = (lo + hi) / 2
            trial, _, _ = wrap(words, role, s, mid, text)
            if len(trial) <= len(lines):
                best, hi = trial, mid
            else:
                lo = mid
        lines = best
    return s, lines, f, sp

def _rel_luminance(rgb):
    """True WCAG 2.1 gamma-expanded relative luminance."""
    lin = []
    for c in rgb[:3]:
        s = float(c) / 255.0
        lin.append(s / 12.92 if s <= 0.03928 else ((s + 0.055) / 1.055) ** 2.4)
    return 0.2126 * lin[0] + 0.7152 * lin[1] + 0.0722 * lin[2]


def readable_on(bg):
    """Black or white text, whichever has higher WCAG 2.1 contrast ratio against bg."""
    L_bg = _rel_luminance(bg)
    L_dark = _rel_luminance((18, 18, 20))
    L_light = 1.0
    c_dark = (max(L_bg, L_dark) + 0.05) / (min(L_bg, L_dark) + 0.05)
    c_light = (max(L_bg, L_light) + 0.05) / (min(L_bg, L_light) + 0.05)
    return (18, 18, 20) if c_dark >= c_light else (255, 255, 255)


def _rgb_tuple(val):
    """Extract an (R, G, B) int tuple from a tuple/list or '#RRGGBB' hex string, else None."""
    if isinstance(val, (tuple, list)) and len(val) >= 3:
        return (int(val[0]), int(val[1]), int(val[2]))
    if isinstance(val, str):
        s = val.strip().lstrip("#")
        if len(s) >= 6:
            try:
                return (int(s[0:2], 16), int(s[2:4], 16), int(s[4:6], 16))
            except ValueError:
                return None
    return None


def _luma255(rgb):
    return 0.299 * float(rgb[0]) + 0.587 * float(rgb[1]) + 0.114 * float(rgb[2])


def _contrast_ratio(c1, c2):
    l1, l2 = _rel_luminance(c1), _rel_luminance(c2)
    return (max(l1, l2) + 0.05) / (min(l1, l2) + 0.05)


def _is_dark_look(look, default_dark=True):
    """Determine surface polarity cleanly from `look` (editorial_cream / vox_sky_white -> light;
    finance_slate / finance_obsidian / arcade / noir -> dark)."""
    if not look:
        return bool(default_dark)
    bg_rgb = _rgb_tuple(look.get("bg"))
    if bg_rgb is not None:
        return sum(bg_rgb) < 384
    paper_rgb = _rgb_tuple(look.get("paper"))
    if paper_rgb is not None:
        return sum(paper_rgb) < 384
    if look.get("paper") is True:
        return False
    bg_kind = look.get("bg_kind")
    if isinstance(bg_kind, str) and bg_kind in PROC_BG and bg_kind not in ("auto", "gradient_card"):
        return bg_kind in DARK_PROC_BG
    return bool(default_dark)


def _lift_on_dark(rgb, min_luma=145.0, fallback=(255, 214, 64), bg=(18, 20, 26)):
    """Ensure accent/subtitle color stays bright and crisp on dark pill backgrounds."""
    col = _rgb_tuple(rgb) or fallback
    if _luma255(col) >= min_luma and _contrast_ratio(col, bg) >= 4.5:
        return col
    if max(col) < 35:
        return fallback
    for k in (0.35, 0.50, 0.65, 0.78):
        lifted = tuple(min(255, int(round(c + (255 - c) * k))) for c in col)
        if _luma255(lifted) >= min_luma and _contrast_ratio(lifted, bg) >= 5.0:
            return lifted
    return fallback


def _ensure_contrast(rgb, bg_rgb, min_ratio=4.5):
    """Adjust `rgb` (darken on light bg, brighten on dark bg) until it meets WCAG `min_ratio`."""
    col = _rgb_tuple(rgb)
    bg = _rgb_tuple(bg_rgb) or (247, 243, 235)
    if col is None:
        return readable_on(bg)
    if _contrast_ratio(col, bg) >= min_ratio:
        return col
    bg_dark = sum(bg) < 384
    for k in (0.25, 0.45, 0.62, 0.78):
        if bg_dark:
            cand = tuple(min(255, int(round(c + (255 - c) * k))) for c in col)
        else:
            cand = tuple(max(0, int(round(c * (1.0 - k)))) for c in col)
        if _contrast_ratio(cand, bg) >= min_ratio:
            return cand
    return readable_on(bg)


def text_block(text, role, size, color, max_w, max_lines=2, align="left", accent=None,
               stroke=0, stroke_color=(0, 0, 0), shadow=0, line_gap=1.08, upper=False, tracking=0.0,
               alt=None, hl=None, deco=None, underline_style="squiggle"):
    """Render rich text (see parse_rich markup) into a tight RGBA sprite. Returns (sprite, info)
    where info has per-word boxes (for karaoke highlights) and the final font size."""
    if upper:
        text = text.upper()
    _f_chk = font(role, size, text)
    if "|" in str(text) or "\n" in str(text):
        text = "|".join(safe_glyphs(seg, _f_chk) for seg in re.split(r"[|\n]+", str(text)) if seg.strip())
    else:
        text = safe_glyphs(text, _f_chk)
    s, lines, f, sp = fit_text(text, role, size, max_w, max_lines)
    if not lines:
        return Image.new("RGBA", (4, 4), (0, 0, 0, 0)), {"size": s, "boxes": [], "lines": 0, "pad": 0}
    dev = bool(DEV.search(text))
    lh = s * (1.28 if dev else 1.12) * line_gap
    pad = int(s * 0.32) + stroke + (int(math.ceil(shadow * 3.2)) + 2 if shadow else 0)   # room for the full blur tail
    hl = hl or accent or (255, 210, 0)
    deco = deco or accent or (230, 60, 50)
    use_libass = (not RAQM_OK) and dev and HAS_COMPLEX_SHAPING

    if use_libass:
        font_rel = _font_rel(role, text)
        sp_sh = max(sp, s * 0.28)
        rendered_lines = []
        widths = []
        line_spans = []
        for l in lines:
            row = []
            min_yo, max_yb = 0, int(s * 1.15)
            for w, fl, _ in l:
                col = color
                if "hl" in fl:
                    col = readable_on(hl)
                elif "acc" in fl and accent:
                    col = accent
                elif "alt" in fl and alt:
                    col = alt
                gim = _libass_render_text(w, font_rel, s, col, stroke=stroke, stroke_color=stroke_color)
                yo = int(gim.info.get("y_offset", 0))
                yb = yo + gim.height
                min_yo = min(min_yo, yo)
                max_yb = max(max_yb, yb)
                row.append((w, fl, gim, yo))
            lw = sum(item[2].width for item in row) + (sp_sh + tracking * s) * max(0, len(row) - 1)
            rendered_lines.append(row)
            widths.append(lw)
            line_spans.append((min_yo, max_yb))
        max_row_h = max(yb - yo for yo, yb in line_spans)
        lh = max(lh, max_row_h * 1.14 * line_gap)
        W = max(8, int(max(widths) + pad * 2))
        H = max(8, int(lh * max(0, len(rendered_lines) - 1) + max_row_h + pad * 2))
        im = Image.new("RGBA", (W, H), (0, 0, 0, 0))
        d = ImageDraw.Draw(im)
        boxes = []
        for i, (row, lw, (min_yo, max_yb)) in enumerate(zip(rendered_lines, widths, line_spans)):
            x = pad + (0 if align == "left" else (max(widths) - lw) / (2 if align == "center" else 1))
            line_origin_y = pad - min_yo + i * lh
            bar_top = line_origin_y + min_yo - s * 0.06
            bar_bot = line_origin_y + max_yb + s * 0.06
            for j, (w, fl, gim, yo) in enumerate(row):
                nxt = row[j + 1][1] if j + 1 < len(row) else frozenset()
                w_left = x
                w_right = x + gim.width
                if "hl" in fl:
                    ext = sp_sh + tracking * s if "hl" in nxt else 0
                    d.rounded_rectangle(
                        [w_left - s * 0.11, bar_top, w_right + ext + s * 0.11, bar_bot],
                        int(s * 0.14), fill=tuple(hl[:3]) + (255,),
                    )
                if "box" in fl:
                    d.rounded_rectangle(
                        [w_left - s * 0.14, bar_top - s * 0.04, w_right + s * 0.14, bar_bot + s * 0.04],
                        int(s * 0.14), outline=tuple(deco[:3]) + (255,), width=max(3, int(s * 0.07)),
                    )
                im.alpha_composite(gim, (int(round(x)), int(round(line_origin_y + yo))))
                if "ul" in fl:
                    if underline_style == "bold_bar":
                        bh = max(5, int(s * 0.105))
                        by = bar_bot + max(2, int(s * 0.03))
                        d.rounded_rectangle(
                            [w_left - s * 0.02, by, w_right + s * 0.02, by + bh],
                            max(2, bh // 2), fill=tuple(deco[:3]) + (255,),
                        )
                    else:
                        pts = squiggle(w_left, w_right, bar_bot + s * 0.04, s * 0.05, seed=len(w))
                        d.line(pts, fill=tuple(deco[:3]) + (255,), width=max(3, int(s * 0.07)), joint="curve")
                boxes.append((w_left, bar_top, w_right - w_left, bar_bot - bar_top, w))
                x += gim.width + sp_sh + tracking * s
    else:
        widths = [sum(w[2] for w in l) + (sp + tracking * s) * (len(l) - 1) for l in lines]
        W = max(8, int(max(widths) + pad * 2))
        H = max(8, int(lh * len(lines) + pad * 2 - (lh - s * (1.05 if dev else 0.95))))
        im = Image.new("RGBA", (W, H), (0, 0, 0, 0))
        d = ImageDraw.Draw(im)
        asc = f.getmetrics()[0]
        boxes = []
        top_k, bot_k = (0.98 if dev else 0.82), (0.30 if dev else 0.22)
        for i, (l, lw) in enumerate(zip(lines, widths)):
            x = pad + (0 if align == "left" else (max(widths) - lw) / (2 if align == "center" else 1))
            base = pad + asc * (0.92 if dev else 1.0) + i * lh
            line_str = " ".join(w for w, _, _ in l) or "A"
            try:
                _, l_top, _, l_bot = f.getbbox(line_str, anchor="ls")
                top_px = max(s * (0.76 if dev else 0.70), -l_top + s * 0.10)
                bot_px = max(s * (0.22 if dev else 0.16), l_bot + s * 0.10)
            except Exception:
                top_px, bot_px = s * top_k, s * bot_k
            for j, (w, fl, ww) in enumerate(l):
                nxt = l[j + 1][1] if j + 1 < len(l) else frozenset()
                col = color
                try:
                    bx0, _, bx1, _ = f.getbbox(w, anchor="ls")
                    w_left = x + min(0, bx0)
                    w_right = x + max(ww, bx1)
                except Exception:
                    w_left, w_right = x, x + ww
                if "hl" in fl:   # highlighter: continuous glyph-aligned bar across a highlighted span
                    ext = sp + tracking * s if "hl" in nxt else 0
                    d.rounded_rectangle([w_left - s * 0.11, base - top_px, w_right + ext + s * 0.11, base + bot_px],
                                        int(s * 0.14), fill=tuple(hl) + (255,))
                    col = readable_on(hl)
                elif "acc" in fl and accent:
                    col = accent
                elif "alt" in fl and alt:
                    col = alt
                if "box" in fl:
                    d.rounded_rectangle([w_left - s * 0.14, base - top_px - s * 0.04, w_right + s * 0.14, base + bot_px + s * 0.04],
                                        int(s * 0.14), outline=tuple(deco) + (255,), width=max(3, int(s * 0.07)))
                d.text((x, base), w, font=f, fill=col, anchor="ls", stroke_width=stroke, stroke_fill=stroke_color)
                if "ul" in fl:
                    if underline_style == "bold_bar":
                        bh = max(5, int(s * 0.105))
                        by = base + max(4, int(bot_px * 0.52))
                        d.rounded_rectangle(
                            [w_left - s * 0.02, by, w_right + s * 0.02, by + bh],
                            max(2, bh // 2), fill=tuple(deco[:3]) + (255,),
                        )
                    else:
                        pts = squiggle(w_left, w_right, base + bot_px * 0.75, s * 0.05, seed=len(w))
                        d.line(pts, fill=tuple(deco) + (255,), width=max(3, int(s * 0.07)), joint="curve")
                boxes.append((w_left, base - top_px, w_right - w_left, top_px + bot_px, w))
                x += ww + sp + tracking * s
    if shadow:
        sh = Image.new("RGBA", im.size, (8, 6, 5, 0))
        sh.putalpha(im.getchannel("A").filter(ImageFilter.GaussianBlur(shadow)).point(lambda v: int(v * 0.62)))
        base_im = Image.new("RGBA", im.size, (0, 0, 0, 0))
        base_im.alpha_composite(sh, (0, max(1, shadow // 2)))
        base_im.alpha_composite(im)
        im = base_im
    return im, {"size": s, "boxes": boxes, "lines": len(lines), "pad": pad}


# ------------------------------------------------------------------ sprite helpers
def fit_into(im, w, h, pixel=False):
    """Scale to fit. pixel=True (pixel-art looks) uses nearest-neighbour so sprites keep hard pixel edges
    instead of being smeared by LANCZOS."""
    r = min(w / im.width, h / im.height)
    return im.resize((max(1, int(im.width * r)), max(1, int(im.height * r))), Image.NEAREST if pixel else Image.LANCZOS)

def trim(im):
    bb = im.getchannel("A").getbbox() if im.mode == "RGBA" else None
    return im.crop(bb) if bb else im

def with_alpha(im, op):
    if op >= 0.999:
        return im
    im = im.copy()
    im.putalpha(im.getchannel("A").point(lambda v: int(v * op)))
    return im

SHADOW_TINT = (26, 20, 16)      # warm near-black: real shadows pick up the colour of the surface, never pure #000


def shadow(im, blur=14, dx=0, dy=10, alpha=0.55, color=None):
    """NATURAL two-tier drop shadow (v3). Fixes the v2 'sharp cut' shadow:
      * the canvas is padded by 3.2 x blur (a Gaussian tail reaches ~3 sigma), so the shadow fades to exactly 0
        before the sprite edge -- the old 2 x blur padding clipped it into a hard straight line;
      * a tight CONTACT shadow (where the object touches the surface) + a wide soft AMBIENT shadow, instead of
        one heavy dark blob; the ambient tier is lighter and offset further, like real light;
      * warm-tinted, never pure black, and total opacity is capped so a shadow never reads as a black outline.
    Signature unchanged: blur/dy/alpha describe the ambient (main) shadow."""
    color = tuple(color or SHADOW_TINT)
    blur = max(1, int(blur))
    pad = int(math.ceil(blur * 3.2)) + max(abs(dx), abs(dy)) + 2
    W, H = im.width + pad * 2, im.height + pad * 2
    src = im.getchannel("A")
    alpha = min(alpha, 0.35)                       # subtle, professional natural shadow: never dark, muddy or pasted-on
    cb = max(1, int(blur * 0.28))                 # contact tier
    a_amb = Image.new("L", (W, H), 0)
    a_amb.paste(src, (pad + dx, pad + dy))
    a_amb = np.asarray(a_amb.filter(ImageFilter.GaussianBlur(blur)), np.float32) * (alpha * 0.78)
    a_con = Image.new("L", (W, H), 0)
    a_con.paste(src, (pad + int(dx * 0.3), pad + int(dy * 0.3)))
    a_con = np.asarray(a_con.filter(ImageFilter.GaussianBlur(cb)), np.float32) * (alpha * 0.55)
    a = 255.0 - (255.0 - a_amb) * (255.0 - a_con) / 255.0          # screen-combine: tiers add up without banding
    edge = max(2, pad // 6)                                          # belt and braces: feather the outer border to 0
    ramp = np.minimum(np.arange(W, dtype=np.float32)[None, :], np.arange(W, dtype=np.float32)[::-1][None, :])
    ramp = np.minimum(ramp, np.minimum(np.arange(H, dtype=np.float32)[:, None], np.arange(H, dtype=np.float32)[::-1][:, None]))
    a *= np.clip(ramp / edge, 0, 1)
    out = Image.new("RGBA", (W, H), color + (0,))
    out.putalpha(Image.fromarray(np.clip(a, 0, 255).astype(np.uint8)))
    out.alpha_composite(im, (pad, pad))
    return out


def ground_shadow(w, h, alpha=0.28, color=None):
    """Soft elliptical contact shadow for something standing on a surface (characters, props on the ground).
    Subtle, natural, and fully feathered -- never a heavy or hard-edged oval."""
    color = tuple(color or SHADOW_TINT)
    w, h = max(4, int(w)), max(2, int(h))
    pad = int(h * 1.2) + 4
    W, H = w + pad * 2, h + pad * 2
    yy, xx = np.mgrid[0:H, 0:W].astype(np.float32)
    r = np.hypot((xx - W / 2) / (w / 2), (yy - H / 2) / (h / 2))
    a = np.clip(1.0 - r, 0, 1) ** 1.6 * 255 * alpha
    core = np.clip(1.0 - r / 0.45, 0, 1) ** 2 * 255 * alpha * 0.5      # subtle core right under the feet
    a = np.clip(a + core, 0, 255)
    out = Image.new("RGBA", (W, H), color + (0,))
    out.putalpha(Image.fromarray(a.astype(np.uint8)).filter(ImageFilter.GaussianBlur(max(1, h * 0.12))))
    return out


def ground_contact_shadow(w, h, alpha=0.38, color=(24, 19, 14)):
    """Photorealistic two-tier elliptical contact shadow (tight dark core + wide warm feathered
    ambient falloff, zero clipping) for vehicles, monuments, and signpoles on 3D diorama stages."""
    return _get_collage().ground_contact_shadow(w, h, alpha=alpha, color=color)

def dilate_alpha(a, px):
    """Smooth circular Euclidean Distance Transform alpha dilation for silky-smooth die-cut & sticker contours."""
    px = max(1, int(round(px)))
    arr = np.asarray(a, dtype=np.float32)
    if arr.max() <= 1.0:
        return Image.new("L", a.size, 0)
    try:
        from scipy.ndimage import distance_transform_edt
        scale = 2 if max(a.size) > 900 and px >= 6 else 1
        if scale > 1:
            sw, sh = max(2, a.width // scale), max(2, a.height // scale)
            work = np.asarray(a.resize((sw, sh), Image.BILINEAR), dtype=np.float32)
            r = float(px) / scale
        else:
            work = arr
            r = float(px)
        fg = work >= 128.0
        if not fg.any():
            fg = work > 32.0
        dist = distance_transform_edt(~fg)
        aa = max(1.0, 1.5 / scale)
        out = np.clip((r - dist) / aa + 0.5, 0.0, 1.0) * 255.0
        res = Image.fromarray(out.astype(np.uint8), "L")
        if scale > 1:
            res = res.resize(a.size, Image.BICUBIC)
        return res
    except Exception:
        # Smooth circular feathered fallback (never square MaxFilter corners!)
        blur_r = max(1.0, px * 0.72)
        sm = a.filter(ImageFilter.GaussianBlur(blur_r))
        arr_b = np.asarray(sm, dtype=np.float32)
        out = np.clip((arr_b - 18.0) * 4.5, 0.0, 255.0)
        return Image.fromarray(out.astype(np.uint8), "L")

def rounded(w, h, r, fill, outline=None, width=0):
    im = Image.new("RGBA", (int(w), int(h)), (0, 0, 0, 0))
    ImageDraw.Draw(im).rounded_rectangle([0, 0, int(w) - 1, int(h) - 1], r, fill=fill, outline=outline, width=width)
    return im


# ------------------------------------------------------------------ frames for assets & photos
def frame_cinema_blend(im, S, look=None, dark_scene=False, ground=True, bg_color=None):
    """Feature-film VFX optical compositor (NEVER looks like a pasted cutout sticker!):
    1) Sub-pixel alpha edge anti-aliasing & fringe cleanup (eliminates hard scissor/keyed edges),
    2) Environmental color-temperature & shadow-depth harmonization with the scene surface,
    3) True VFX 3px atmospheric light-wrap around the silhouette rim so scene light kisses the subject,
    4) Grounded 2-tier 3D perspective floor contact shadow pool directly beneath the object's base.
    """
    if im.mode != "RGBA":
        im = im.convert("RGBA")
    look = look or {}
    w, h = im.size
    if w < 4 or h < 4:
        return im

    # Resolve scene ambient color & luminance
    if bg_color is None:
        raw_bg = look.get("bg", (14, 18, 28) if dark_scene else (244, 236, 216))
        bg_rgb = tuple(int(c) for c in raw_bg[:3]) if isinstance(raw_bg, (tuple, list)) and len(raw_bg) >= 3 else (
            (14, 18, 28) if dark_scene else (244, 236, 216)
        )
    else:
        bg_rgb = tuple(int(c) for c in bg_color[:3])
    bg_lum = (0.299 * bg_rgb[0] + 0.587 * bg_rgb[1] + 0.114 * bg_rgb[2]) / 255.0
    is_dark = bool(dark_scene) or (bg_lum < 0.42)

    arr = np.asarray(im, dtype=np.float32).copy()
    alpha = arr[..., 3]

    # 1. Sub-pixel alpha feathering (softens harsh 1px cutout edge without blurring interior detail)
    a_img = Image.fromarray(np.clip(alpha, 0, 255).astype(np.uint8), "L")
    a_soft = np.asarray(a_img.filter(ImageFilter.GaussianBlur(radius=max(0.65, 0.85 * S))), dtype=np.float32)
    # Keep interior 100% opaque, only smooth the outer fringe
    smooth_alpha = np.where(alpha > 235.0, np.maximum(alpha, a_soft), np.minimum(alpha, a_soft * 1.06))
    smooth_alpha = np.clip(smooth_alpha, 0.0, 255.0)
    arr[..., 3] = smooth_alpha

    # 2. Environmental color-temperature & atmospheric exposure harmonization
    bg_vec = np.array(bg_rgb, dtype=np.float32)
    tint = bg_vec / max(18.0, float(bg_vec.mean()))
    tint = np.clip(tint, 0.86, 1.16)
    grade_k = 0.22 if is_dark else 0.16
    exp_scale = (0.94 if is_dark else 0.99)
    mask_vis = smooth_alpha > 6.0
    graded = arr[..., :3] * ((1.0 - grade_k) + grade_k * tint[None, None, :]) * exp_scale
    # Subtle warm/cool ambient lift in deepest shadows so blacks match the scene's black floor
    if is_dark:
        shadow_lift = bg_vec[None, None, :] * 0.28
        graded = np.maximum(graded, shadow_lift * (1.0 - np.clip(graded / 90.0, 0.0, 1.0)))
    arr[..., :3] = np.where(mask_vis[..., None], np.clip(graded, 0.0, 255.0), arr[..., :3])

    # 3. Real VFX optical light-wrap (background atmosphere softly kisses the outer ~3px rim)
    erode_r = max(1, int(round(2.4 * S)))
    a_eroded = np.asarray(
        a_img.filter(ImageFilter.MinFilter(size=erode_r * 2 + 1)).filter(
            ImageFilter.GaussianBlur(radius=max(1.4, 2.2 * S))
        ),
        dtype=np.float32,
    )
    rim_band = np.clip((smooth_alpha - a_eroded) / 255.0, 0.0, 1.0) * (smooth_alpha / 255.0)
    # Mix scene background light with subtle accent rim warmth/coolness
    raw_acc = look.get("accent2") or look.get("accent") or (245, 200, 95)
    acc_vec = np.array(raw_acc[:3], dtype=np.float32) if isinstance(raw_acc, (tuple, list)) and len(raw_acc) >= 3 else np.array([245.0, 200.0, 95.0])
    wrap_col = (bg_vec * 0.62 + acc_vec * 0.38) if is_dark else (bg_vec * 0.85 + np.array([255.0, 250.0, 240.0]) * 0.15)
    wrap_strength = 0.28 if is_dark else 0.22
    arr[..., :3] = np.clip(
        arr[..., :3] * (1.0 - rim_band[..., None] * wrap_strength) + wrap_col[None, None, :] * (rim_band[..., None] * wrap_strength),
        0.0, 255.0,
    )

    blended = Image.fromarray(arr.astype(np.uint8), "RGBA")

    # 4. Grounded 2-tier 3D perspective floor contact shadow pool beneath the object's physical base
    pad_x = max(18, int(34 * S))
    pad_t = max(10, int(18 * S))
    pad_b = max(24, int(44 * S)) if ground else max(14, int(22 * S))
    cw, ch = w + pad_x * 2, h + pad_t + pad_b
    canvas = Image.new("RGBA", (cw, ch), (0, 0, 0, 0))

    if ground:
        # Measure actual opaque bottom footprint to anchor contact shadow realistically
        ys, xs = np.where(smooth_alpha > 40.0)
        if len(xs) > 0:
            y_bot = int(ys.max())
            bottom_band = xs[ys >= max(0, y_bot - max(4, int(h * 0.12)))]
            if len(bottom_band) >= 4:
                bx0, bx1 = int(bottom_band.min()), int(bottom_band.max())
            else:
                bx0, bx1 = int(xs.min()), int(xs.max())
            foot_w = max(int(w * 0.34), bx1 - bx0)
            cx = pad_x + (bx0 + bx1) * 0.5
            cy = pad_t + y_bot + max(2, int(3 * S))

            sh_col = (4, 7, 14) if is_dark else (28, 22, 16)
            # Layer A: Wide soft ambient floor occlusion pool
            wide_sh = Image.new("RGBA", (cw, ch), (0, 0, 0, 0))
            gd_w = ImageDraw.Draw(wide_sh)
            rx_w = foot_w * 0.62
            ry_w = max(8.0, min(foot_w * 0.14, 24.0 * S))
            gd_w.ellipse(
                [cx - rx_w, cy - ry_w * 0.55, cx + rx_w, cy + ry_w * 1.15],
                fill=sh_col + (int(255 * (0.42 if is_dark else 0.24)),),
            )
            wide_sh = wide_sh.filter(ImageFilter.GaussianBlur(radius=max(6.0, 14.0 * S)))
            canvas.alpha_composite(wide_sh)

            # Layer B: Tight dark contact shadow directly kissing the base
            tight_sh = Image.new("RGBA", (cw, ch), (0, 0, 0, 0))
            gd_t = ImageDraw.Draw(tight_sh)
            rx_t = foot_w * 0.44
            ry_t = max(3.5, min(foot_w * 0.055, 9.0 * S))
            gd_t.ellipse(
                [cx - rx_t, cy - ry_t * 0.6, cx + rx_t, cy + ry_t * 0.8],
                fill=sh_col + (int(255 * (0.58 if is_dark else 0.36)),),
            )
            tight_sh = tight_sh.filter(ImageFilter.GaussianBlur(radius=max(2.0, 4.5 * S)))
            canvas.alpha_composite(tight_sh)

    # Very subtle atmospheric depth drop (never a harsh sticker halo)
    soft_depth = shadow(blended, blur=max(10, int(18 * S)), dy=max(4, int(7 * S)), alpha=0.18 if is_dark else 0.12)
    dx_s = (cw - soft_depth.width) // 2
    dy_s = pad_t - (soft_depth.height - h) // 2 + max(1, int(2 * S))
    canvas.alpha_composite(soft_depth, (dx_s, dy_s))
    canvas.alpha_composite(blended, (pad_x, pad_t))
    return trim(canvas)


def frame_clean(im, S, shadow_a=0.18, dy=6, blur=14):
    """Senior editor clean cutout: pristine anti-aliased edge (NO cartoon white border)
    with a two-tier natural physical shadow (contact + soft ambient depth shadow)."""
    if im.mode != "RGBA":
        im = im.convert("RGBA")
    pad = int(24 * S)
    base = Image.new("RGBA", (im.width + pad * 2, im.height + pad * 2), (0, 0, 0, 0))
    base.paste(im, (pad, pad), im)
    # Tier 1: Tight contact shadow (darker, crisp physical grounding)
    sh_contact = shadow(base, blur=max(2, int(4 * S)), dy=max(1, int(2 * S)), alpha=0.28)
    # Tier 2: Soft ambient shadow (warm, deep physical depth)
    sh_ambient = shadow(base, blur=int(blur * S), dy=int(dy * S), alpha=shadow_a)
    
    res = Image.new("RGBA", sh_ambient.size, (0, 0, 0, 0))
    res.alpha_composite(sh_ambient)
    cx = (res.width - sh_contact.width) // 2
    cy = (res.height - sh_contact.height) // 2
    res.alpha_composite(sh_contact, (cx, cy))
    
    ox = (res.width - base.width) // 2
    oy = (res.height - base.height) // 2
    res.alpha_composite(base, (ox, oy))
    return trim(res)

def frame_sticker(im, S, color=(255, 255, 255), dark_scene=False):
    """Refined studio die-cut sticker: clean thin contour + rich 2-tier natural drop shadow.
    On dark scenes, avoids glaring cheap clipart white rims — uses subtle warm specular rim + deep float shadow."""
    if dark_scene:
        px = max(2, int(round(0.009 * max(im.size))))
        pad = px + 4
        base = Image.new("RGBA", (im.width + pad * 2, im.height + pad * 2), (0, 0, 0, 0))
        base.paste(im, (pad, pad))
        edge = dilate_alpha(base.getchannel("A"), px)
        rim = Image.new("RGBA", base.size, (248, 224, 180, 0))
        rim.putalpha(edge.point(lambda v: int(v * 0.34)))
        out = Image.new("RGBA", base.size, (0, 0, 0, 0))
        out.alpha_composite(rim)
        out.alpha_composite(base)
        return shadow(out, blur=int(22 * S), dy=int(10 * S), alpha=0.52)
    px = int(max(3, min(11, round(0.019 * max(im.size)))))
    pad = px + 4
    base = Image.new("RGBA", (im.width + pad * 2, im.height + pad * 2), (0, 0, 0, 0))
    base.paste(im, (pad, pad))
    edge = dilate_alpha(base.getchannel("A"), px)
    out = Image.new("RGBA", base.size, color + (0,))
    out.putalpha(edge)
    out.alpha_composite(base)
    return shadow(out, blur=int(16 * S), dy=int(7 * S), alpha=0.20)

def frame_paper(im, S):
    return frame_sticker(im, S, color=(252, 249, 240))

def _tape(w, h, rot):
    t = Image.new("RGBA", (int(w), int(h)), (236, 226, 196, 175))
    n = (np.random.default_rng(3).random((int(h), int(w))) * 30).astype(np.uint8)
    t.putalpha(Image.fromarray((175 - n).astype(np.uint8)))
    return t.rotate(rot, expand=True, resample=Image.BICUBIC)

def photo_crop(src, aspect):
    """Center-crop an image to aspect (w/h)."""
    w, h = src.size
    if w / h > aspect:
        nw = int(h * aspect); x = (w - nw) // 2
        return src.crop((x, 0, x + nw, h))
    nh = int(w / aspect); y = (h - nh) // 2
    return src.crop((0, y, w, y + nh))

def frame_polaroid(img, S, caption="", ink=(30, 28, 26), tilt=0.0, pin=None):
    """img must already be cropped/sized. White instant-photo card + handwritten caption + tape."""
    b = int(img.width * 0.06)
    bottom = int(img.width * (0.24 if caption else 0.10))
    card = Image.new("RGBA", (img.width + 2 * b, img.height + b + bottom), (246, 243, 236, 255))
    card.paste(img.convert("RGB"), (b, b))
    if caption:
        t, _ = text_block(caption, "hand", bottom * 0.42, ink, card.width - 2 * b, max_lines=1, align="center")
        card.alpha_composite(t, ((card.width - t.width) // 2, img.height + b + (bottom - t.height) // 2))
    if pin:
        p = pushpin(int(26 * S), pin)
        card.alpha_composite(p, ((card.width - p.width) // 2, 2))
    else:
        tp = _tape(card.width * 0.34, max(18, card.width * 0.07), -3)
        big = Image.new("RGBA", (card.width, card.height + tp.height // 2), (0, 0, 0, 0))
        big.alpha_composite(card, (0, tp.height // 2))
        big.alpha_composite(tp, ((card.width - tp.width) // 2, 0))
        card = big
    if tilt:
        card = card.rotate(tilt, expand=True, resample=Image.BICUBIC)
    return shadow(card, blur=int(14 * S), dy=int(6 * S), alpha=0.14)

def frame_print(img, S, caption="", ink=(30, 28, 26), tilt=0.0):
    b = max(6, int(img.width * 0.025))
    card = Image.new("RGBA", (img.width + 2 * b, img.height + 2 * b), (240, 236, 226, 255))
    card.paste(img.convert("RGB"), (b, b))
    if tilt:
        card = card.rotate(tilt, expand=True, resample=Image.BICUBIC)
    return shadow(card, blur=int(14 * S), dy=int(6 * S), alpha=0.12)

def frame_card(img, S, look, caption=""):
    """Framed rectangular card: soft box-shadow (0px 6px 14px rgba(0, 0, 0, 0.12))."""
    r = int(22 * S)
    pad = int(14 * S)
    head = 0
    cap = None
    if caption:
        cap, _ = text_block(caption, "body", 30 * S, look["ink"], img.width, max_lines=1)
        head = cap.height
    W, H = img.width + 2 * pad, img.height + 2 * pad + head
    panel = rounded(W, H, r, tuple(look["panel"][:3]) + (250,), outline=tuple(min(255, c + 40) for c in look["panel"][:3]), width=max(1, int(2 * S)))
    mask = rounded(img.width, img.height, int(r * 0.7), (255, 255, 255, 255)).getchannel("A")
    im = img.convert("RGBA")
    im.putalpha(Image.fromarray(np.minimum(np.array(im.getchannel("A")), np.array(mask))))
    panel.alpha_composite(im, (pad, pad))
    if cap:
        panel.alpha_composite(cap, (pad - int(cap.width * 0) , pad + img.height))
    return shadow(panel, blur=int(14 * S), dy=int(6 * S), alpha=0.12)

def match_scene_lighting(fg_rgba, bg_rgb, strength=0.30):
    """Harmonize foreground asset/plate color temperature & shadow tint with the scene's background
    so foreground motion graphics physically belong inside the film's lighting (never pasted-on!)."""
    if bg_rgb is None or fg_rgba is None:
        return fg_rgba
    fg = fg_rgba.convert("RGBA")
    bg_small = bg_rgb.convert("RGB").resize((48, 27), Image.BILINEAR)
    bg_arr = np.asarray(bg_small, dtype=np.float32)
    bg_mean = bg_arr.mean(axis=(0, 1))                       # [R, G, B]
    bg_lum = float(bg_mean.mean()) / 255.0
    # Color temperature tint normalized around neutral white
    tint = bg_mean / max(1.0, float(bg_mean.mean()))
    tint = np.clip(tint, 0.82, 1.22)
    arr = np.asarray(fg, dtype=np.float32).copy()
    alpha_mask = (arr[..., 3:4] > 8.0)
    k = clamp(strength, 0.0, 0.55)
    # Blend foreground RGB gently toward scene color temperature + subtle exposure match for dark scenes
    exp_scale = 1.0 - max(0.0, (0.36 - bg_lum) * 0.42 * k)
    graded = arr[..., :3] * ((1.0 - k) + k * tint[None, None, :]) * exp_scale
    arr[..., :3] = np.where(alpha_mask, np.clip(graded, 0, 255), arr[..., :3])
    return Image.fromarray(arr.astype(np.uint8), "RGBA")


def frame_cinema_plate(img, S, look, caption=""):
    """Hollywood / Netflix film-level foreground plate (replaces white sticker Polaroid boxes!):
    dark-velvet cinema bezel, subtle inner lens vignette, 1px specular rim, deep 3D float shadow."""
    im = img.convert("RGBA")
    w, h = im.size
    # Soft inner optical vignette so subject edges blend naturally into dark film scenes
    yy, xx = np.mgrid[0:h, 0:w].astype(np.float32)
    dx = (xx - w * 0.5) / max(1.0, w * 0.52)
    dy = (yy - h * 0.5) / max(1.0, h * 0.52)
    rad = np.sqrt(dx * dx + dy * dy)
    vig = np.clip(1.0 - np.clip((rad - 0.72) / 0.65, 0.0, 1.0) * 0.34, 0.62, 1.0)[..., None]
    arr = np.asarray(im, dtype=np.float32)
    arr[..., :3] *= vig
    im = Image.fromarray(np.clip(arr, 0, 255).astype(np.uint8), "RGBA")

    r = int(max(8, 12 * S))
    mask = rounded(w, h, r, (255, 255, 255, 255)).getchannel("A")
    im.putalpha(Image.fromarray(np.minimum(np.array(im.getchannel("A")), np.array(mask))))

    pad = max(3, int(4 * S))
    cap_sp = None
    cap_h = 0
    if caption:
        role = "cine_clean" if "cine_clean" in styles.FONT_FILES else "headline"
        cap_sp, _ = text_block(caption, role, max(20, int(26 * S)), (236, 230, 216), w, max_lines=1,
                               align="center", upper=True, tracking=0.22, shadow=int(5 * S))
        cap_sp = trim(cap_sp)
        cap_h = cap_sp.height + int(18 * S)

    W, H = w + pad * 2, h + pad * 2 + cap_h
    plate = Image.new("RGBA", (W, H), (0, 0, 0, 0))
    # Razor-thin dark glass cinema frame with subtle specular rim (ZERO bright white sticker border!)
    rim_col = (242, 212, 152, 95) if look.get("accent2") else (255, 255, 255, 72)
    bezel = rounded(w + pad * 2, h + pad * 2, r + pad, (10, 12, 16, 235), outline=rim_col, width=max(1, int(1.6 * S)))
    plate.alpha_composite(bezel, (0, 0))
    plate.alpha_composite(im, (pad, pad))
    if cap_sp is not None:
        plate.alpha_composite(cap_sp, ((W - cap_sp.width) // 2, h + pad * 2 + int(14 * S)))
    # Deep 2-tier 3D float shadow so it hovers cleanly over a rack-focused blurred background
    sh_far = shadow(plate, blur=int(26 * S), dy=int(14 * S), alpha=0.58)
    return sh_far


def pushpin(d, color):
    im = Image.new("RGBA", (d * 2, d * 2), (0, 0, 0, 0))
    g = ImageDraw.Draw(im)
    g.ellipse([d * 0.35, d * 0.45, d * 1.65, d * 1.75], fill=(0, 0, 0, 90))
    g.ellipse([d * 0.25, d * 0.25, d * 1.55, d * 1.55], fill=tuple(color) + (255,))
    g.ellipse([d * 0.55, d * 0.45, d * 0.95, d * 0.85], fill=(255, 255, 255, 150))
    return im.resize((d, d), Image.LANCZOS)


# ------------------------------------------------------------------ stamps, pills, bars
def _ink_wear(im, seed, floor=0.38, coarse=3, fine=True):
    """Uneven rubber-stamp ink: pressure falls off across the face, pores and specks drop out. Soft, never binary."""
    W, H = im.size
    rng = np.random.default_rng(seed)
    n1 = np.asarray(Image.fromarray((rng.random((H // (coarse * 6) + 2, W // (coarse * 6) + 2)) * 255).astype(np.uint8))
                    .resize((W, H), Image.BICUBIC), np.float32) / 255
    press = np.clip(0.55 + 0.6 * n1, floor, 1.0)
    if fine:
        n2 = np.asarray(Image.fromarray((rng.random((H // coarse + 1, W // coarse + 1)) * 255).astype(np.uint8))
                        .resize((W, H), Image.BILINEAR), np.float32) / 255
        press *= np.where(n2 > 0.16, 1.0, 0.25)
    a = np.asarray(im.getchannel("A"), np.float32) * press
    im = im.copy()
    im.putalpha(Image.fromarray(np.clip(a, 0, 255).astype(np.uint8)).filter(ImageFilter.GaussianBlur(0.6)))  # ink bleed
    return im


def stamp(text, color, h, seed=None, sub=None, on_image=False):
    """Classic double-ruled rubber stamp (family 'rubber'). Follows color wheel contrast
    and bold/small typography rules with distress ink wear and realistic physical shadow."""
    text = text.upper()
    sd = zlib.crc32(text.encode("utf-8")) if seed is None else int(seed)
    col = tuple(color[:3])
    
    f_main = font("display", h * 0.46, text)
    tw = f_main.getlength(text)
    
    sub_tag = sub
    t_sub = None
    sub_h = 0
    if sub_tag:
        t_sub, _ = text_block(sub_tag, "headline", h * 0.18, (255, 215, 60) if on_image else col,
                              max_w=tw + h * 1.5, max_lines=1, upper=True, tracking=0.14)
        t_sub = trim(t_sub)
        sub_h = t_sub.height + int(h * 0.08)
        
    W = int(max(tw, t_sub.width if t_sub else 0) + h * 0.85)
    H = int(h * 0.95 + (sub_h if sub_tag else 0))
    
    S2 = 2
    im = Image.new("RGBA", (W * S2, H * S2), (0, 0, 0, 0))
    d = ImageDraw.Draw(im)
    
    lw = max(3, int(h * 0.055)) * S2
    if on_image:
        # Broadcast crimson / accent distress container with double white border and pure white typography
        d.rounded_rectangle([lw, lw, W * S2 - lw, H * S2 - lw], int(h * 0.12) * S2,
                            fill=col + (248,), outline=(255, 255, 255, 200), width=lw)
        d.rounded_rectangle([lw * 2.8, lw * 2.8, W * S2 - lw * 2.8, H * S2 - lw * 2.8], int(h * 0.08) * S2,
                            outline=(255, 255, 255, 140), width=max(2, lw // 2))
    else:
        # Classic paper rubber stamp
        d.rounded_rectangle([lw * 2, lw * 2, W * S2 - lw * 2, H * S2 - lw * 2], int(h * 0.10) * S2,
                            outline=col + (255,), width=lw)
        d.rounded_rectangle([lw * 3.6, lw * 3.6, W * S2 - lw * 3.6, H * S2 - lw * 3.6], int(h * 0.07) * S2,
                            outline=col + (255,), width=max(2, lw // 2))
    
    cur_y = int(h * 0.22 * S2)
    if t_sub:
        t_sub_s2 = t_sub.resize((t_sub.width * S2, t_sub.height * S2), Image.LANCZOS)
        im.alpha_composite(t_sub_s2, ((W * S2 - t_sub_s2.width) // 2, cur_y))
        cur_y += t_sub_s2.height + int(h * 0.05 * S2)
        sep_col = (255, 255, 255, 120) if on_image else col + (160,)
        d.line([(W * S2 * 0.22, cur_y), (W * S2 * 0.78, cur_y)], fill=sep_col, width=max(1, lw // 2))
        cur_y += int(h * 0.06 * S2)
        
    f_main_s2 = font("display", h * 0.48 * S2, text)
    stamp_ink = (255, 255, 255) if on_image else col
    d.text((W * S2 / 2, cur_y + int(h * 0.22 * S2)), text, font=f_main_s2, fill=stamp_ink + (255,), anchor="mm")
    
    worn = _ink_wear(im.resize((W, H), Image.LANCZOS), sd)
    out = shadow(worn, blur=10, dy=6, alpha=0.50)
    ang = (-4.5, 4.0, -3.5, 5.0, -4.0, 3.5)[sd % 6]
    return out.rotate(ang, expand=True, resample=Image.BICUBIC)


# ------------------------------------------------------------------ emphasis families (v3 variety engine)
def seal(text, color, h, seed=None, on_image=False):
    """Oval notary seal: double ring, dotted inner track, the word knocked out of a solid band. Family 'seal'.
    Oval (not round) so even a long word stays large and readable inside a short stamp slot."""
    text = text.upper()
    sd = zlib.crc32(text.encode("utf-8")) if seed is None else int(seed)
    S2 = 2
    Hh = int(h * 1.12)
    f0 = font("display", Hh * 0.36, text)
    Ww = int(max(Hh * 1.45, f0.getlength(text) + Hh * 0.95))
    W2, H2 = Ww * S2, Hh * S2
    im = Image.new("RGBA", (W2, H2), (0, 0, 0, 0))
    g = ImageDraw.Draw(im)
    if on_image:
        g.ellipse([0, 0, W2 - 1, H2 - 1], fill=(14, 16, 22, 225))
    c = tuple(color) + (255,)
    lw = max(3, int(Hh * 0.045)) * S2
    g.ellipse([lw, lw, W2 - lw, H2 - lw], outline=c, width=lw)
    ins = Hh * 0.13 * S2
    g.ellipse([ins, ins, W2 - ins, H2 - ins], outline=c, width=max(2, lw // 2))
    cx, cy = W2 / 2, H2 / 2
    rx, ry = W2 / 2 - ins * 0.55, H2 / 2 - ins * 0.55
    for k in range(34):                                  # dotted track between the rings
        a = 2 * math.pi * k / 34
        x, y = cx + math.cos(a) * rx, cy + math.sin(a) * ry
        rr = Hh * 0.014 * S2
        g.ellipse([x - rr, y - rr, x + rr, y + rr], fill=c)
    band_h = H2 * 0.44
    g.rectangle([W2 * 0.035, cy - band_h / 2, W2 * 0.965, cy + band_h / 2], fill=c)
    fs = band_h * 0.80
    f2 = font("display", fs, text)
    while f2.getlength(text) > W2 * 0.86 and fs > 10:
        fs *= 0.93
        f2 = font("display", fs, text)
    knock = Image.new("L", im.size, 0)
    ImageDraw.Draw(knock).text((cx, cy), text, font=f2, fill=255, anchor="mm")
    a = np.asarray(im.getchannel("A"), np.int16) - np.asarray(knock, np.int16)
    im.putalpha(Image.fromarray(np.clip(a, 0, 255).astype(np.uint8)))
    im = _ink_wear(im.resize((Ww, Hh), Image.LANCZOS), sd, floor=0.5)
    return im.rotate((5, -6, 4, -4)[sd % 4], expand=True, resample=Image.BICUBIC)


def tape(text, color, h, max_w, seed=None):
    """Strip of printed label tape slapped across the frame at an angle (family 'tape'): torn ends, slight sheen."""
    text = text.upper()
    sd = zlib.crc32(text.encode("utf-8")) if seed is None else int(seed)
    col = tuple(color[:3])
    fg = readable_on(col)
    t, _ = text_block(text, "display", h * 0.56, fg, max_w * 0.9, max_lines=1, tracking=0.04)
    t = trim(t)
    W, H = int(t.width + h * 1.1), int(h * 0.92)
    strip = Image.new("RGBA", (W, H), col + (255,))
    rng = np.random.default_rng(sd)
    m = np.ones((H, W), np.float32)
    for side in (0, 1):                                  # torn zig-zag ends
        for y in range(H):
            d = int(abs(rng.normal(0, h * 0.05)) + h * 0.02)
            if side == 0:
                m[y, :d] = 0
            else:
                m[y, W - d:] = 0
    sheen = np.linspace(1.08, 0.94, H, dtype=np.float32)[:, None]
    rgb = np.clip(np.asarray(strip, np.float32)[..., :3] * sheen[..., None], 0, 255)
    strip = Image.fromarray(np.dstack([rgb, m * 255]).astype(np.uint8), "RGBA")
    strip.alpha_composite(t, ((W - t.width) // 2, (H - t.height) // 2))
    return strip.rotate((-4.5, 3.5, -2.5, 5.0)[sd % 4], expand=True, resample=Image.BICUBIC)


def scrawl(text, color, ink, h, max_w, seed=None, sub=None, on_image=False):
    """Handwritten / marker callout with an organic hand-drawn loop around it (family 'scrawl').
    Follows color wheel contrast and bold/small typography rules."""
    sd = zlib.crc32(text.encode("utf-8")) if seed is None else int(seed)
    col = tuple(color[:3])
    
    # Color wheel & contrast: dark ink on light paper; white ink on dark/photo backgrounds!
    if on_image or (ink and sum(ink[:3]) >= 384):
        txt_col = (255, 255, 255)
    else:
        txt_col = tuple(ink[:3]) if ink else (24, 22, 20)
        
    # Typography rule: Bold display headline + small tracked category tag
    t_main, _ = text_block(text, "headline", h * 0.52, txt_col, max_w * 0.78, max_lines=1, upper=True, tracking=0.08)
    t_main = trim(t_main)
    
    sub_tag = sub
    t_sub = None
    sub_h = 0
    if sub_tag:
        t_sub, _ = text_block(sub_tag, "headline", h * 0.20, col, max_w * 0.78, max_lines=1, upper=True, tracking=0.14)
        t_sub = trim(t_sub)
        sub_h = t_sub.height + int(h * 0.08)
        
    pw, ph = int(h * 0.60), int(h * 0.45)
    W = max(t_main.width, t_sub.width if t_sub else 0) + pw * 2
    H = t_main.height + sub_h + ph * 2
    
    im = Image.new("RGBA", (W, H), (0, 0, 0, 0))
    d = ImageDraw.Draw(im)
    
    # Frosted dark backing vignette on image backgrounds for 100% legibility
    if on_image:
        d.ellipse([pw * 0.35, ph * 0.35, W - pw * 0.35, H - ph * 0.35], fill=(12, 14, 18, 205))
        
    cur_y = ph
    if t_sub:
        im.alpha_composite(t_sub, ((W - t_sub.width) // 2, cur_y))
        cur_y += t_sub.height + int(h * 0.06)
        
    im.alpha_composite(t_main, ((W - t_main.width) // 2, cur_y))
    
    # Hand-drawn marker circle around the block
    pts = scribble_circle(W / 2, H / 2, W * 0.47, H * 0.44, n=120, wob=0.05, seed=sd % 97 + 1)
    pts = pts + pts[: len(pts) // 6]
    d.line(pts, fill=col + (245,), width=max(3, int(h * 0.07)), joint="curve")
    
    out = shadow(im, blur=int(h * 0.08), dy=int(h * 0.04), alpha=0.45)
    return out.rotate((-3, 2.5, -1.5, 3.5)[sd % 4], expand=True, resample=Image.BICUBIC)


def tab(text, look, h, max_w, seed=None):
    """Index tab with typed label (family 'tab'):
    - On light/editorial paper: warm archival manila folder tab.
    - On dark looks (arcade/noir/finance_slate): sleek dark obsidian HUD tab with neon border."""
    look = look or {}
    text = text.upper()
    sd = zlib.crc32(text.encode("utf-8")) if seed is None else int(seed)
    paper_or_bg = _rgb_tuple(look.get("paper")) or _rgb_tuple(look.get("bg")) or (240, 236, 228)
    is_dark = (look.get("paper") is not True) and (sum(paper_or_bg) < 384)
    role = _num_font_role(text, default="mono")

    if is_dark:
        t, _ = text_block(text, role, h * 0.44, (246, 248, 255), max_w * 0.85, max_lines=1, tracking=0.06)
        t = trim(t)
        W, H = int(t.width + h * 1.0), int(h * 0.95)
        im = Image.new("RGBA", (W, H), (0, 0, 0, 0))
        g = ImageDraw.Draw(im)
        sl = H * 0.28
        pts = [(sl, 1), (W - sl, 1), (W - 1, H - 1), (1, H - 1)]
        neon = _lift_on_dark(look.get("accent2", (0, 225, 255)), min_luma=130.0, fallback=(0, 225, 255), bg=(18, 22, 34))
        acc = _rgb_tuple(look.get("accent")) or neon
        lw = max(2, int(round(h * 0.045)))
        g.polygon(pts, fill=(18, 22, 34, 248))
        g.line(pts + [pts[0]], fill=neon + (255,), width=lw, joint="curve")
        g.line([(sl + lw, lw + 1), (W - sl - lw, lw + 1)], fill=(255, 255, 255, 70), width=max(1, lw // 2))
        g.rectangle(
            [W * 0.5 - t.width / 2 - h * 0.12, H - h * 0.14, W * 0.5 + t.width / 2 + h * 0.12, H - h * 0.08],
            fill=acc + (255,),
        )
        im.alpha_composite(t, ((W - t.width) // 2, int((H - t.height) / 2 - h * 0.04)))
        return shadow(im, blur=int(h * 0.10), dy=int(h * 0.06), alpha=0.40)

    paper = (236, 222, 186)
    t, _ = text_block(text, role, h * 0.42, (40, 34, 28), max_w * 0.85, max_lines=1, tracking=0.06)
    t = trim(t)
    W, H = int(t.width + h * 1.0), int(h * 0.95)
    im = Image.new("RGBA", (W, H), (0, 0, 0, 0))
    g = ImageDraw.Draw(im)
    sl = H * 0.32
    g.polygon([(sl, 0), (W - sl, 0), (W, H), (0, H)], fill=paper + (255,))
    g.line([(sl, 0), (W - sl, 0)], fill=(255, 250, 232, 255), width=max(2, int(h * 0.03)))
    acc = tuple(look.get("accent", (200, 40, 40))[:3])
    g.rectangle([W * 0.5 - t.width / 2 - h * 0.12, H - h * 0.14, W * 0.5 + t.width / 2 + h * 0.12, H - h * 0.08], fill=acc + (255,))
    im.alpha_composite(t, ((W - t.width) // 2, int((H - t.height) / 2 - h * 0.05)))
    im = _grain(im, sd, amp=7)
    return shadow(im, blur=int(h * 0.10), dy=int(h * 0.06), alpha=0.35)


EMPHASIS_FAMILIES = ("rubber", "seal", "tape", "scrawl", "tab")


def emphasis(family, text, look, h, max_w, S, seed=None, sub=None, on_image=False, ink=None):
    """One entry point for every emphasis design. Returns (sprite, entrance)."""
    col = tuple(look.get("stamp_color", look["accent"]))[:3]
    if family == "seal":
        return seal(text, col, h * 0.95, seed, on_image=on_image), "drop"
    if family == "tape":
        return tape(text, look.get("accent2", col), h * 0.8, max_w, seed), "wipe"
    if family == "scrawl":
        return scrawl(text, col, ink, h, max_w, seed, sub=sub, on_image=on_image), "wipe"
    if family == "tab":
        return tab(text, look, h * 0.8, max_w, seed), "rise"
    return stamp(text, col, h, seed, sub=sub, on_image=on_image), "slam"


# ------------------------------------------------------------------ kicker (case-file tag) designs
KICKER_VARIANTS = ("bar", "chip", "bracket", "rule", "index", "cinema_clean")


def _tag_text(text, size, color, max_w, sh=0):
    """Mono tag text that never shrinks below ~80% of its size: a long tag wraps onto 2 lines instead
    (v2 shrank a long 'CASE FILE ... // ...' to an unreadable 18 px)."""
    im, inf = text_block(text, "mono", size, color, max_w, max_lines=1, upper=True, tracking=0.08, shadow=sh)
    if inf["size"] < size * 0.8:
        im, inf = text_block(text, "mono", size * 0.9, color, max_w, max_lines=2, upper=True, tracking=0.06, shadow=sh,
                             align="left")
    return trim(im)


def kicker(text, variant, look, size, max_w, on_image=False, S=1.0, index=None):
    """Senior editor broadcast kicker tags: 6 sophisticated graphic designs including
    Netflix-style box-free `cinema_clean` tracked film eyebrow typography."""
    look = look or {}
    if variant not in ("chip", "capsule", "bar", "rule", "bracket", "index", "cinema_clean"):
        variant = "bar"
    acc = _rgb_tuple(look.get("accent")) or (205, 42, 48)
    acc2 = _rgb_tuple(look.get("accent2")) or (247, 196, 36)
    surf_dark = bool(on_image) or _is_dark_look(look, default_dark=True)
    bg_rgb = (
        _rgb_tuple(look.get("bg"))
        or _rgb_tuple(look.get("paper"))
        or ((16, 18, 24) if surf_dark else (247, 243, 235))
    )
    raw_ink = _rgb_tuple(look.get("ink")) or ((244, 240, 232) if surf_dark else (22, 24, 30))
    if on_image:
        ink = (244, 240, 232)
    elif _contrast_ratio(raw_ink, bg_rgb) >= 4.5:
        ink = raw_ink
    else:
        ink = readable_on(bg_rgb)
    # High-contrast subtitle accent on dark (18, 20, 26) pills (luminance >= 145) & on light paper
    acc2_dark = _lift_on_dark(acc2, min_luma=145.0, fallback=(255, 214, 64), bg=(18, 20, 26))
    acc_on_bg = _ensure_contrast(acc, bg_rgb, min_ratio=4.2) if not surf_dark else _lift_on_dark(acc, min_luma=135.0, fallback=(255, 214, 64), bg=bg_rgb)
    idx_str = f"{index:02d}" if isinstance(index, int) else "01"
    clean_txt = re.sub(r"\s*//\s*", " · ", text or "").strip()

    if variant == "cinema_clean":
        # Pure Netflix / feature-film tracked eyebrow typography — ZERO boxes, ZERO dummy lines
        role = "cinema_era" if "cinema_era" in styles.FONT_FILES else "headline"
        eyebrow_col = (234, 202, 138) if surf_dark else _ensure_contrast((150, 102, 24), bg_rgb, min_ratio=4.5)
        t_eyebrow, _ = text_block(clean_txt, role, size * 0.72, eyebrow_col, max_w, max_lines=1,
                                  upper=True, tracking=0.22, shadow=int(6 * S) if surf_dark else 0)
        return shadow(trim(t_eyebrow), blur=int(12 * S), dy=int(4 * S), alpha=0.82 if surf_dark else 0.22)

    parts = [p.strip() for p in text.split("//")]
    cat = parts[0]
    sub = parts[1] if len(parts) > 1 else ""

    if variant in ("chip", "capsule"):
        t_cat = trim(text_block(cat, "headline", size * 0.70, (245, 245, 247), max_w, max_lines=1, upper=True, tracking=0.09)[0])
        t_idx = trim(text_block(idx_str, "headline", size * 0.65, readable_on(acc), 100, max_lines=1, upper=True)[0])

        badge_w = t_idx.width + int(size * 0.48)
        badge_h = t_idx.height + int(size * 0.26)
        badge = rounded(badge_w, badge_h, int(size * 0.16), acc + (255,))
        badge.alpha_composite(t_idx, ((badge_w - t_idx.width) // 2, (badge_h - t_idx.height) // 2))

        t_sub = None
        if sub:
            t_sub = trim(text_block(sub, "headline", size * 0.68, acc2_dark, max_w, max_lines=1, upper=True, tracking=0.06)[0])

        gap = int(size * 0.32)
        inner_w = badge_w + gap + t_cat.width + (gap + int(size * 0.35) + gap + t_sub.width if t_sub else 0)
        inner_h = max(badge_h, t_cat.height, t_sub.height if t_sub else 0)

        pad_x, pad_y = int(size * 0.52), int(size * 0.28)
        W, H = inner_w + pad_x * 2, inner_h + pad_y * 2

        pill_bg = rounded(W, H, int(size * 0.24), (18, 20, 26, 235), outline=(255, 255, 255, 45), width=1)
        cur_x = pad_x
        pill_bg.alpha_composite(badge, (cur_x, (H - badge_h) // 2))
        cur_x += badge_w + gap
        pill_bg.alpha_composite(t_cat, (cur_x, (H - t_cat.height) // 2))
        cur_x += t_cat.width + gap
        if t_sub:
            d = ImageDraw.Draw(pill_bg)
            sep_x = cur_x + int(size * 0.12)
            d.line([(sep_x, (H - inner_h) // 2 + 3), (sep_x, (H + inner_h) // 2 - 3)], fill=(255, 255, 255, 60), width=1)
            cur_x += int(size * 0.28) + gap
            pill_bg.alpha_composite(t_sub, (cur_x, (H - t_sub.height) // 2))
        return shadow(pill_bg, blur=int(10 * S), dy=int(5 * S), alpha=0.35)

    if variant == "bar":
        plate_bg = (16, 18, 22, 225) if surf_dark else (255, 253, 248, 242)
        cat_col = (245, 245, 247) if surf_dark else ink
        sub_col = acc2_dark if surf_dark else _ensure_contrast(acc, plate_bg[:3], min_ratio=4.5)
        sep_col = (255, 255, 255, 60) if surf_dark else (40, 42, 48, 70)
        out_col = acc + (120,) if surf_dark else acc + (155,)

        t_cat = trim(text_block(cat, "headline", size * 0.74, cat_col, max_w, max_lines=1, upper=True, tracking=0.09)[0])
        t_idx = trim(text_block(idx_str, "headline", size * 0.65, readable_on(acc), 100, max_lines=1, upper=True)[0])

        badge_w = t_idx.width + int(size * 0.44)
        badge_h = t_idx.height + int(size * 0.24)
        badge = rounded(badge_w, badge_h, max(2, int(size * 0.12)), acc + (255,))
        badge.alpha_composite(t_idx, ((badge_w - t_idx.width) // 2, (badge_h - t_idx.height) // 2))

        t_sub = None
        if sub:
            t_sub = trim(text_block(sub, "headline", size * 0.72, sub_col, max_w, max_lines=1, upper=True, tracking=0.06)[0])

        gap = int(size * 0.32)
        inner_w = badge_w + gap + t_cat.width + (gap + int(size * 0.35) + gap + t_sub.width if t_sub else 0)
        inner_h = max(badge_h, t_cat.height, t_sub.height if t_sub else 0)

        pad_x, pad_y = int(size * 0.45), int(size * 0.25)
        W, H = inner_w + pad_x * 2, inner_h + pad_y * 2

        plate = rounded(W, H, max(2, int(size * 0.12)), plate_bg, outline=out_col, width=max(1, int(round(1.5 * S))))
        cur_x = pad_x
        plate.alpha_composite(badge, (cur_x, (H - badge_h) // 2))
        cur_x += badge_w + gap
        plate.alpha_composite(t_cat, (cur_x, (H - t_cat.height) // 2))
        cur_x += t_cat.width + gap
        if t_sub:
            d = ImageDraw.Draw(plate)
            sep_x = cur_x + int(size * 0.12)
            d.line([(sep_x, (H - inner_h) // 2 + 2), (sep_x, (H + inner_h) // 2 - 2)], fill=sep_col, width=1)
            cur_x += int(size * 0.28) + gap
            plate.alpha_composite(t_sub, (cur_x, (H - t_sub.height) // 2))
        return shadow(plate, blur=int(9 * S), dy=int(4 * S), alpha=0.30 if surf_dark else 0.18)

    if variant == "rule":
        t_cat = trim(text_block(cat, "headline", size * 0.72, ink, max_w, max_lines=1, upper=True, tracking=0.10)[0])
        t_sub = trim(text_block(sub, "headline", size * 0.70, acc_on_bg, max_w, max_lines=1, upper=True, tracking=0.08)[0]) if sub else None
        t_sep = with_alpha(trim(text_block("//", "headline", size * 0.70, acc_on_bg, 120, max_lines=1)[0]), 0.55) if t_sub else None

        dot_r = max(3, int(size * 0.10))
        dot_gap = int(size * 0.25)
        gap = int(size * 0.28)
        row_h = max(t_cat.height, t_sub.height if t_sub else 0, t_sep.height if t_sep else 0, dot_r * 2)
        W = dot_r * 2 + dot_gap + t_cat.width + (gap + t_sep.width + gap + t_sub.width if t_sub and t_sep else 0) + int(size * 0.35)
        H = row_h + int(size * 0.34)

        im = Image.new("RGBA", (W, H), (0, 0, 0, 0))
        d = ImageDraw.Draw(im)
        dot_y = row_h // 2
        d.ellipse([0, dot_y - dot_r, dot_r * 2, dot_y + dot_r], fill=acc + (255,))

        cur_x = dot_r * 2 + dot_gap
        im.alpha_composite(t_cat, (cur_x, (row_h - t_cat.height) // 2))
        cur_x += t_cat.width
        if t_sub and t_sep:
            cur_x += gap
            im.alpha_composite(t_sep, (cur_x, (row_h - t_sep.height) // 2))
            cur_x += t_sep.width + gap
            im.alpha_composite(t_sub, (cur_x, (row_h - t_sub.height) // 2))

        rule_y = H - 2
        d.line([(0, rule_y), (int(W * 0.45), rule_y)], fill=acc + (255,), width=2)
        d.line([(int(W * 0.45), rule_y), (W, rule_y)], fill=acc + (60,), width=1)
        return im

    if variant == "bracket":
        plate_bg = (18, 20, 26, 220) if surf_dark else (255, 253, 248, 236)
        cat_col = (245, 245, 247) if surf_dark else ink
        sub_col = acc2_dark if surf_dark else _ensure_contrast(acc, plate_bg[:3], min_ratio=4.5)
        sep_col = (255, 255, 255, 60) if surf_dark else (40, 42, 48, 70)

        t_cat = trim(text_block(cat, "headline", size * 0.70, cat_col, max_w, max_lines=1, upper=True, tracking=0.10)[0])
        t_sub = trim(text_block(sub, "headline", size * 0.68, sub_col, max_w, max_lines=1, upper=True, tracking=0.08)[0]) if sub else None

        gap = int(size * 0.32)
        inner_w = t_cat.width + (gap + int(size * 0.35) + gap + t_sub.width if t_sub else 0)
        inner_h = max(t_cat.height, t_sub.height if t_sub else 0)

        pad_x, pad_y = int(size * 0.60), int(size * 0.34)
        W, H = inner_w + pad_x * 2, inner_h + pad_y * 2

        plate = rounded(W, H, max(2, int(size * 0.10)), plate_bg)
        d = ImageDraw.Draw(plate)
        L = int(size * 0.45)
        lw = max(2, int(size * 0.07))
        for (x, y, sx, sy) in ((3, 3, 1, 1), (W - 4, 3, -1, 1), (3, H - 4, 1, -1), (W - 4, H - 4, -1, -1)):
            d.line([(x, y + sy * L), (x, y), (x + sx * L, y)], fill=acc + (255,), width=lw)

        cur_x = pad_x
        plate.alpha_composite(t_cat, (cur_x, (H - t_cat.height) // 2))
        cur_x += t_cat.width + gap
        if t_sub:
            sep_x = cur_x + int(size * 0.12)
            d.line([(sep_x, (H - inner_h) // 2 + 2), (sep_x, (H + inner_h) // 2 - 2)], fill=sep_col, width=1)
            cur_x += int(size * 0.28) + gap
            plate.alpha_composite(t_sub, (cur_x, (H - t_sub.height) // 2))
        return shadow(plate, blur=int(9 * S), dy=int(4 * S), alpha=0.30 if surf_dark else 0.18)

    if variant == "index":
        n = trim(text_block(idx_str, "display", size * 1.6, acc_on_bg, 200, max_lines=1)[0])
        t_cat = trim(text_block(cat, "headline", size * 0.68, ink, max_w, max_lines=1, upper=True, tracking=0.08)[0])
        sub_col = acc2_dark if surf_dark else acc_on_bg
        t_sub = trim(text_block(sub, "headline", size * 0.60, sub_col, max_w, max_lines=1, upper=True, tracking=0.06)[0]) if sub else None

        stack_h = t_cat.height + (t_sub.height + 4 if t_sub else 0)
        H = max(n.height, stack_h)
        gap = int(size * 0.40)
        lw = max(2, int(size * 0.06))

        stack_w = max(t_cat.width, t_sub.width if t_sub else 0)
        W = n.width + gap + lw + gap + stack_w

        im = Image.new("RGBA", (W, H), (0, 0, 0, 0))
        im.alpha_composite(n, (0, (H - n.height) // 2))
        d = ImageDraw.Draw(im)
        div_x = n.width + gap
        d.line([(div_x, 4), (div_x, H - 4)], fill=acc + (180,), width=lw)

        text_x = div_x + lw + gap
        text_y = (H - stack_h) // 2
        im.alpha_composite(t_cat, (text_x, text_y))
        if t_sub:
            im.alpha_composite(t_sub, (text_x, text_y + t_cat.height + 4))
        return im

def pill(text, role, size, fg, bg, max_w, pad=(0.45, 0.22), radius=None):
    t, info = text_block(text, role, size, fg, max_w - size, max_lines=1)
    pw, ph = int(size * pad[0]), int(size * pad[1])
    W, H = t.width + pw * 2 - info["pad"], t.height + ph * 2 - info["pad"]
    box = rounded(W, H, radius if radius is not None else H // 2, bg)
    box.alpha_composite(t, ((W - t.width) // 2, (H - t.height) // 2))
    return box


# ------------------------------------------------------------------ strings, doodles
def bezier(a, b, sag, n=40):
    mx, my = (a[0] + b[0]) / 2, (a[1] + b[1]) / 2 + sag
    return [((1 - t) ** 2 * a[0] + 2 * (1 - t) * t * mx + t * t * b[0],
             (1 - t) ** 2 * a[1] + 2 * (1 - t) * t * my + t * t * b[1]) for t in (i / n for i in range(n + 1))]

def draw_path(cv, pts, p, color, width):
    """Draw the first fraction p of a polyline onto an RGB canvas, anti-aliased-ish (2 passes)."""
    k = max(2, int(len(pts) * clamp(p)))
    seg = pts[:k]
    if len(seg) < 2:
        return
    g = ImageDraw.Draw(cv, "RGBA")
    g.line(seg, fill=tuple(color) + (90,), width=width + 2, joint="curve")
    g.line(seg, fill=tuple(color) + (255,), width=width, joint="curve")

def burst_points(cx, cy, r, n=7, a0=-150, a1=-30):
    out = []
    for i in range(n):
        ang = math.radians(a0 + (a1 - a0) * i / max(1, n - 1))
        out.append(((cx + math.cos(ang) * r, cy + math.sin(ang) * r),
                    (cx + math.cos(ang) * r * 1.35, cy + math.sin(ang) * r * 1.35)))
    return out

def scribble_circle(cx, cy, rx, ry, n=90, wob=0.04, seed=1):
    rng = np.random.default_rng(seed)
    ph = rng.random() * 6.28
    pts = []
    for i in range(int(n * 1.12)):
        t = ph + 2 * math.pi * i / n
        k = 1 + wob * math.sin(t * 3 + seed) + 0.03 * (i / n)
        pts.append((cx + math.cos(t) * rx * k, cy + math.sin(t) * ry * k))
    return pts

def squiggle(x0, x1, y, amp, seed=2):
    n = 30
    return [(x0 + (x1 - x0) * i / n, y + amp * math.sin(i * 1.3 + seed)) for i in range(n + 1)]


# ------------------------------------------------------------------ backgrounds
_COL_MOD = _get_collage()
PROC_BG = {"auto", "dark", "night", "vox_sky_white", "vox_sky_dark", "finance_obsidian", "cinema_3d_dark", "cinema_3d_light"} | set(_COL_MOD.KINDS)
DARK_PROC_BG = {"dark", "night", "vox_sky_dark", "finance_obsidian", "cinema_3d_dark"} | set(_COL_MOD.DARK_KINDS)
_PROC_BG_CACHE = {}

def is_proc_bg(name):
    return name in PROC_BG

def procedural_bg(kind, W, H, look):
    """Procedural surface. `auto` follows the style's `bg_kind`; the collage surfaces (cream fibre paper,
    archival linen, graph paper, crumpled white, kraft, cutting mat, chalkboard) live in collage.py."""
    collage = _get_collage()
    if kind == "auto" and look.get("bg_kind"):
        kind = look["bg_kind"]
    
    # Ultra-fast in-memory cache for procedural backgrounds:
    wm_key = look.get("watermark_copy")
    if isinstance(wm_key, list):
        wm_key = tuple(wm_key)
    cache_key = (
        kind, W, H, look.get("bg_kind"),
        tuple(look.get("bg", ())),
        bool(look.get("paper")), bool(look.get("dots")), bool(look.get("grid")),
        look.get("vig", 0.0), look.get("crumple_base"), wm_key,
    )
    if cache_key in _PROC_BG_CACHE:
        return _PROC_BG_CACHE[cache_key].copy()

    if kind in collage.KINDS:
        res = collage.background(kind, W, H, look)
    else:
        res = _legacy_bg(kind, W, H, look)

    if len(_PROC_BG_CACHE) >= 12:
        _PROC_BG_CACHE.pop(next(iter(_PROC_BG_CACHE)))
    _PROC_BG_CACHE[cache_key] = res
    return res.copy()

def _legacy_bg(kind, W, H, look):
    rng = np.random.default_rng(11)
    xx = np.linspace(-1.0, 1.0, W, dtype=np.float32)[None, :]
    yy = np.linspace(-1.0, 1.0, H, dtype=np.float32)[:, None]
    r = np.hypot(xx, yy)
    base = np.array(look["bg"], np.float32)
    if kind in ("paper", "auto") and look.get("paper"):
        shade = 1 - 0.08 * np.clip(r - 0.35, 0, None)
        fib = rng.normal(0, 3.2, (H // 3 + 1, W // 3 + 1)).repeat(3, 0).repeat(3, 1)[:H, :W]
        img = base * shade[..., None] + fib[..., None]
        if look.get("dots"):   # subtle dot grid: gives sticker layouts a designed surface instead of blank paper
            step = int(min(W, H) / 18)
            r_dot = max(2, step // 16)
            xx_pix = np.arange(W, dtype=np.int32)[None, :]
            yy_pix = np.arange(H, dtype=np.int32)[:, None]
            m = (((xx_pix + step // 2) % step) < r_dot) & (((yy_pix + step // 2) % step) < r_dot)
            img = img - m[..., None] * 26
    elif kind in ("grid", "auto") and look.get("grid"):
        img = base * (1 - 0.15 * np.clip(r - 0.2, 0, None))[..., None]
        step = int(W / 32)
        xx_pix = np.arange(W, dtype=np.int32)[None, :]
        yy_pix = np.arange(H, dtype=np.int32)[:, None]
        dots = ((xx_pix % step < 2) & (yy_pix % step < 2))
        img = img + dots[..., None] * 22
    else:  # dark / noir
        shade = 1.25 - 0.55 * np.clip(r, 0, 1.3)
        img = base * shade[..., None] + rng.normal(0, 2.0, (H, W))[..., None]
    return Image.fromarray(np.clip(img, 0, 255).astype(np.uint8))


# ------------------------------------------------------------------ creative text boxes
def gradient_fill(im, c1, c2):
    """Re-colour every opaque pixel of a text sprite with a vertical gradient c1 -> c2."""
    a = im.getchannel("A")
    g = np.linspace(0, 1, im.height, dtype=np.float32)[:, None, None]
    grad = (np.array(c1, np.float32) * (1 - g) + np.array(c2, np.float32) * g)
    grad = np.repeat(grad, im.width, axis=1).astype(np.uint8)
    out = Image.fromarray(grad, "RGB").convert("RGBA")
    out.putalpha(a)
    return out

def _jagged(w, h, amp, seed):
    rng = np.random.default_rng(seed)
    top = [(x, amp * rng.random()) for x in np.linspace(0, w, 28)]
    bot = [(x, h - amp * rng.random()) for x in np.linspace(w, 0, 28)]
    return top + bot

BLOCK_PALETTE = [((94, 58, 36), (255, 255, 255)), ((255, 228, 0), (94, 58, 36)), ((255, 255, 255), (94, 58, 36)),
                 ((24, 22, 20), (255, 228, 0))]

def _grain(im, seed, amp=5):
    """Faint print grain on a flat sprite (keeps flat colour from looking like a vector fill)."""
    rng = np.random.default_rng(zlib.crc32(f"g{seed}{im.size}".encode()))
    n = rng.normal(0, amp, (im.height, im.width, 1)).astype(np.float32)
    a = np.asarray(im).astype(np.float32)
    a[..., :3] = np.clip(a[..., :3] + n, 0, 255)
    return Image.fromarray(a.astype(np.uint8), "RGBA")

def text_box(text, style, look, size, max_w, S, ink=None, variant=0):
    """One keyword/label in one of 13 designed treatments. Returns an RGBA sprite."""
    raw_text = str(text or "")
    text = sanitize_scene_text(text)
    ink = ink or look["ink"]
    a1, a2 = tuple(look["accent"]), tuple(look["accent2"])
    if style == "strip":      # Editorial title strip card (Vox / magazine standard)
        t, _ = text_block(text, "serif", size * 1.1, (22, 20, 18), max_w - size * 1.2, max_lines=2, align="center",
                          accent=tuple(look.get("accent3", (27, 56, 128))), alt=a1)
        t = trim(t)
        pad_x = int(size * 0.65)
        pad_y = int(size * 0.32)
        w, h = int(t.width + pad_x * 2), int(t.height + pad_y * 2)
        card = rounded(w, h, int(size * 0.10), a2 + (248,), outline=(0, 0, 0, 25), width=1)
        card.alpha_composite(t, ((w - t.width) // 2, (h - t.height) // 2))
        card = _grain(card, text, 3)
        return shadow(card, blur=int(6 * S), dy=int(4 * S), alpha=0.25)
    if style == "plate":      # flat caption-style plate (mustard block, dark text)
        t, _ = text_block(text, "headline", size, readable_on(a2), max_w - size, max_lines=2, align="center")
        t = trim(t)
        im = Image.new("RGBA", (int(t.width + size * 0.9), int(t.height + size * 0.4)), a2 + (255,))
        im.alpha_composite(t, ((im.width - t.width) // 2, (im.height - t.height) // 2))
        return _grain(im, text, 3)
    if style == "note":       # thin paper annotation label (white translucent, serif)
        t, _ = text_block(text, "serif_reg", size * 0.92, (40, 38, 36), max_w - size, max_lines=2, align="center")
        t = trim(t)
        w, h = int(t.width + size * 0.9), int(t.height + size * 0.5)
        im = Image.new("RGBA", (w, h), (255, 255, 255, 226))
        ImageDraw.Draw(im).rectangle([0, 0, w - 1, h - 1], outline=(206, 200, 188, 255), width=max(1, int(S)))
        im.alpha_composite(t, ((w - t.width) // 2, (h - t.height) // 2))
        return shadow(im, blur=int(5 * S), dy=int(3 * S), alpha=0.22)
    if style == "block":      # big rounded-bold type on a colour block (flat-lay desk titles)
        bgc, fgc = (look.get("blocks") or BLOCK_PALETTE)[variant % len(look.get("blocks") or BLOCK_PALETTE)]
        t, _ = text_block(text, "round", size * 1.45, fgc, max_w - size * 1.4, max_lines=2, align="center")
        t = trim(t)
        im = Image.new("RGBA", (int(t.width + size * 1.1), int(t.height + size * 0.7)), tuple(bgc) + (255,))
        im.alpha_composite(t, ((im.width - t.width) // 2, (im.height - t.height) // 2))
        im = _grain(im, text, 4)
        tilt = (-3.0, 2.0, -1.5, 3.0)[variant % 4]
        return shadow(im.rotate(tilt, expand=True, resample=Image.BICUBIC), blur=int(9 * S), dy=int(7 * S), alpha=0.38)
    if style == "ransom":
        return _get_collage().ransom(text, size, look, S, seed=variant)
    if style == "tag":
        t, inf = text_block(text, "headline", size, readable_on(a1), max_w - size * 1.6, max_lines=2)
        t = trim(t)
        h, w = int(t.height + size * 0.55), int(t.width + size * 1.4)
        im = Image.new("RGBA", (w, h), (0, 0, 0, 0))
        g = ImageDraw.Draw(im)
        g.polygon([(0, 0), (w - h * 0.42, 0), (w, h / 2), (w - h * 0.42, h), (0, h)], fill=a1 + (255,))
        r = h * 0.11
        g.ellipse([w - h * 0.42 - r, h / 2 - r, w - h * 0.42 + r, h / 2 + r], fill=(0, 0, 0, 0))
        im.alpha_composite(t, (int(size * 0.4), (h - t.height) // 2))
        return shadow(im.rotate(-2, expand=True, resample=Image.BICUBIC), blur=int(8 * S), dy=int(6 * S), alpha=0.45)
    if style == "sticky":
        # Sleek studio editorial callout card (crisp upright InterDisplay-ExtraBold + accent left bar, zero crooked PowerPoint post-it)
        t, _ = text_block(text, "pro_display", size * 0.90, (24, 22, 20), min(max_w, size * 10) - size, max_lines=2, align="center")
        t = trim(t)
        pad_x, pad_y = int(size * 0.58), int(size * 0.34)
        bar_w = max(5, int(round(6 * S)))
        w, h = t.width + pad_x * 2 + bar_w, t.height + pad_y * 2
        im = Image.new("RGBA", (w, h), (0, 0, 0, 0))
        g = ImageDraw.Draw(im)
        r = max(6, int(round(10 * S)))
        g.rounded_rectangle([0, 0, w - 1, h - 1], radius=r, fill=(252, 249, 241, 246), outline=(218, 208, 190, 255), width=max(1, int(round(1.6 * S))))
        g.rounded_rectangle([0, 0, bar_w + r, h - 1], radius=r, fill=a2 + (255,))
        g.rectangle([bar_w, 0, bar_w + r, h - 1], fill=(252, 249, 241, 246))
        im.alpha_composite(t, (bar_w + pad_x, pad_y))
        return shadow(im, blur=int(12 * S), dy=int(6 * S), alpha=0.22)
    if style == "torn":
        t, _ = text_block(text, "headline", size, (30, 27, 24), max_w - size, max_lines=2)
        t = trim(t)
        w, h = int(t.width + size * 1.0), int(t.height + size * 0.8)
        im = Image.new("RGBA", (w, h), (0, 0, 0, 0))
        ImageDraw.Draw(im).polygon(_jagged(w, h, size * 0.14, len(text)), fill=(244, 238, 222, 255))
        im.alpha_composite(t, ((w - t.width) // 2, (h - t.height) // 2))
        return shadow(im.rotate(1.5, expand=True, resample=Image.BICUBIC), blur=int(9 * S), dy=int(7 * S), alpha=0.5)
    if style == "neon":
        t, _ = text_block(text, "headline", size, (255, 255, 255), max_w - size, max_lines=2)
        t = trim(t)
        pad = int(size * 0.7)
        w, h = t.width + pad * 2, t.height + int(pad * 1.2)
        im = rounded(w, h, int(size * 0.3), (8, 8, 12, 205), outline=a2 + (255,), width=max(2, int(3 * S)))
        glow = Image.new("RGBA", t.size, a2 + (0,)); glow.putalpha(t.getchannel("A").filter(ImageFilter.GaussianBlur(size * 0.18)))
        for _ in range(2):
            im.alpha_composite(glow, ((w - t.width) // 2, (h - t.height) // 2))
        im.alpha_composite(t, ((w - t.width) // 2, (h - t.height) // 2))
        return im
    if style == "label":
        role = "headline" if DEV.search(text) else "mono"
        t, _ = text_block(text, role, size * (1.0 if role == "headline" else 0.9), (245, 245, 245), max_w - size,
                          max_lines=1, upper=True, tracking=0.04)
        t = trim(t)
        w, h = int(t.width + size * 1.0), int(t.height + size * 0.6)
        im = rounded(w, h, int(size * 0.08), (22, 22, 24, 255))
        g = ImageDraw.Draw(im)
        g.line([(0, 3), (w, 3)], fill=(60, 60, 64, 255), width=2)
        im.alpha_composite(t, ((w - t.width) // 2, (h - t.height) // 2))
        return shadow(im.rotate(-1, expand=True, resample=Image.BICUBIC), blur=int(6 * S), dy=int(5 * S), alpha=0.5)
    if style == "marker":
        t, _ = text_block(text, "headline", size, readable_on(a2), max_w - size, max_lines=2)
        t = trim(t)
        w, h = int(t.width + size * 0.7), int(t.height + size * 0.5)
        im = Image.new("RGBA", (w, h), (0, 0, 0, 0))
        g = ImageDraw.Draw(im)
        g.polygon([(size * 0.1, h * 0.12), (w, 0), (w - size * 0.12, h * 0.9), (0, h)], fill=a2 + (235,))
        im.alpha_composite(t, ((w - t.width) // 2, (h - t.height) // 2))
        return im
    if style == "outline":
        t, _ = text_block(text, "impact", size * 1.25, (255, 255, 255), max_w, max_lines=2,
                          stroke=max(3, int(size * 0.09)), stroke_color=a1)
        return shadow(trim(t), blur=int(8 * S), dy=int(5 * S), alpha=0.6)
    if style == "highlighter":
        return highlighter_animated(text, size, look, max_w, S=S, progress=1.0)
    if style == "doodle_circle" or style == "doodle":
        return doodle_circle_animated(text, size, look, max_w, S=S, variant=variant, progress=1.0)
    if style == "rpg" or style == "rpg_box":
        # 16-Bit retro RPG dialogue window
        t, _ = text_block(text, "mono", size * 0.9, (250, 250, 255), max_w - size * 1.6, max_lines=2)
        t = trim(t)
        pad = int(size * 0.5)
        w, h = t.width + pad * 2 + int(size * 0.8), t.height + pad * 2
        im = Image.new("RGBA", (w, h), (16, 14, 28, 240))
        g = ImageDraw.Draw(im)
        # Double pixel borders (outer gold/cyan, inner dark)
        border_col = tuple(look.get("accent", (255, 215, 0)))[:3]
        lw = max(2, int(size * 0.08))
        g.rectangle([0, 0, w - 1, h - 1], outline=border_col + (255,), width=lw)
        g.rectangle([lw * 2, lw * 2, w - 1 - lw * 2, h - 1 - lw * 2], outline=(60, 50, 90, 255), width=max(1, lw // 2))
        im.alpha_composite(t, (pad, pad))
        # Draw crisp vector RPG prompt triangle cursor on the right (zero font tofu!)
        tri_sz = max(7, int(size * 0.24))
        cx = w - pad - int(size * 0.16)
        cy = h // 2
        g.polygon([(cx - tri_sz, cy - tri_sz), (cx + tri_sz, cy), (cx - tri_sz, cy + tri_sz)], fill=border_col + (255,))
        return im
    if style == "cctv" or style == "timestamp":
        # CCTV / Crime dossier timestamp tag with clean horizontal clearance between red REC dot & text
        t, _ = text_block(text, "mono", size * 0.85, (235, 235, 240), max_w - size, max_lines=1, upper=True, tracking=0.08)
        t = trim(t)
        pad_x, pad_y = int(size * 0.40), int(size * 0.22)
        rd = max(3, int(size * 0.16))
        dot_cx = pad_x + rd
        dot_gap = int(round(size * 0.28 + 10.0 * S))
        text_x = dot_cx + rd + dot_gap
        w = text_x + t.width + pad_x
        h = max(t.height, rd * 2) + pad_y * 2
        im = Image.new("RGBA", (w, h), (10, 12, 16, 214))
        g = ImageDraw.Draw(im)
        acc_red = tuple(look.get("accent", (215, 38, 61)))[:3]
        # Red recording dot
        g.ellipse([dot_cx - rd, h // 2 - rd, dot_cx + rd, h // 2 + rd], fill=acc_red + (255,))
        im.alpha_composite(t, (text_x, (h - t.height) // 2))
        return im
    if style == "redact_bar":
        # Legible redacted-dossier styling: matte obsidian bar, crimson marker stripe, crisp high-contrast mono text
        role = "headline" if DEV.search(text) else "mono"
        t, _ = text_block(text, role, size * 0.88, (244, 240, 232), max_w - size * 1.4, max_lines=1, upper=True, tracking=0.06)
        t = trim(t)
        stripe = max(5, int(round(size * 0.13)))
        pad_x, pad_y = int(size * 0.46), int(size * 0.24)
        w, h = t.width + pad_x * 2 + stripe, t.height + pad_y * 2
        im = Image.new("RGBA", (w, h), (16, 16, 20, 246))
        g = ImageDraw.Draw(im)
        g.rectangle([0, 0, stripe, h - 1], fill=a1 + (255,))
        g.rectangle([0, 0, w - 1, h - 1], outline=(255, 255, 255, 36), width=1)
        # Subtle redaction-style strike accent line behind text for forensic dossier feel
        g.line([(stripe + pad_x // 2, h // 2), (w - pad_x // 2, h // 2)], fill=a1 + (70,), width=max(2, int(size * 0.08)))
        im.alpha_composite(t, (stripe + pad_x, pad_y))
        im = _grain(im, text, 3)
        return shadow(im, blur=int(8 * S), dy=int(4 * S), alpha=0.35)
    if style == "glitch_rgb":
        # High-Impact Hybrid Retro: Bold Chromatic RGB split + multi-band VHS horizontal tear + neon depth
        role = "retro_bold" if "retro_bold" in styles.FONT_FILES else "display"
        t, _ = text_block(text, role, size * 1.48, (255, 255, 255), max_w - size * 0.6, max_lines=2, align="center", upper=True)
        t = trim(t)
        shift = max(5, int(round(size * 0.12)))
        pad = shift + int(size * 0.30)
        w, h = t.width + pad * 2, t.height + pad * 2
        a_ch = t.getchannel("A")
        cyan = Image.new("RGBA", t.size, (0, 225, 255, 0)); cyan.putalpha(a_ch)
        mag = Image.new("RGBA", t.size, (255, 50, 95, 0)); mag.putalpha(a_ch)
        im = Image.new("RGBA", (w, h), (0, 0, 0, 0))
        im.alpha_composite(cyan, (pad - shift, pad - max(1, shift // 3)))
        im.alpha_composite(mag, (pad + shift, pad + max(1, shift // 3)))
        im.alpha_composite(t, (pad, pad))
        # Dual crisp VHS horizontal glitch tear slices
        arr = np.array(im)
        y1, y2 = int(h * 0.34), int(h * 0.44)
        y3, y4 = int(h * 0.64), int(h * 0.71)
        if y2 > y1:
            arr[y1:y2] = np.roll(arr[y1:y2], max(4, shift // 2), axis=1)
        if y4 > y3:
            arr[y3:y4] = np.roll(arr[y3:y4], -max(3, shift // 3), axis=1)
        im = Image.fromarray(arr, "RGBA")
        return shadow(im, blur=int(14 * S), dy=int(6 * S), alpha=0.75)
    if style == "chrome_80s":
        # High-Impact 80s Synthwave Metallic Chrome Headline with deep dark bevel & electric pink/cyan bloom
        role = "retro_bold" if "retro_bold" in styles.FONT_FILES else "display"
        t, _ = text_block(text, role, size * 1.56, (255, 255, 255), max_w - size * 0.6, max_lines=2, align="center",
                          upper=True, stroke=max(4, int(size * 0.09)), stroke_color=(14, 10, 30))
        t = trim(t)
        arr = np.array(t, dtype=np.float32)
        h_t = max(1, t.height)
        ys = np.linspace(0.0, 1.0, h_t, dtype=np.float32)[:, None]
        grad = np.zeros((h_t, 1, 3), dtype=np.float32)
        stops = [(0.0, (0, 232, 255)), (0.40, (255, 255, 255)), (0.50, (42, 16, 76)),
                 (0.74, (255, 42, 133)), (1.0, (255, 218, 28))]
        for idx in range(len(stops) - 1):
            p0, c0 = stops[idx]; p1, c1 = stops[idx + 1]
            m = (ys >= p0) & (ys <= p1)
            f = np.clip((ys - p0) / max(1e-5, p1 - p0), 0.0, 1.0)
            for ch in range(3):
                grad[:, :, ch] = np.where(m, c0[ch] * (1.0 - f) + c1[ch] * f, grad[:, :, ch])
        lum = (arr[..., 0] + arr[..., 1] + arr[..., 2]) / (3.0 * 255.0)
        is_fill = (lum > 0.45)[..., None]
        arr[..., :3] = np.where(is_fill, grad, arr[..., :3])
        chrome = Image.fromarray(np.clip(arr, 0, 255).astype(np.uint8), "RGBA")
        glow = Image.new("RGBA", chrome.size, (255, 42, 133, 0))
        glow.putalpha(chrome.getchannel("A").filter(ImageFilter.GaussianBlur(max(5, size * 0.20))))
        pad = int(size * 0.42)
        out = Image.new("RGBA", (chrome.width + pad * 2, chrome.height + pad * 2), (0, 0, 0, 0))
        out.alpha_composite(glow, (pad, pad))
        out.alpha_composite(chrome, (pad, pad))
        return shadow(out, blur=int(16 * S), dy=int(8 * S), alpha=0.75)
    if style == "vhs_hud":
        # Authentic 1980s/90s VHS Camcorder OSD ("PLAY >  SP 1989") — pure phosphor glow, zero boxy border
        role = "retro_hud" if "retro_hud" in styles.FONT_FILES else "mono"
        t, _ = text_block(text, role, size * 0.96, (232, 255, 238), max_w - size, max_lines=1, upper=True, tracking=0.14)
        t = trim(t)
        pad_x, pad_y = int(size * 0.32), int(size * 0.18)
        w, h = t.width + pad_x * 2, t.height + pad_y * 2
        im = Image.new("RGBA", (w, h), (0, 0, 0, 0))
        glow = Image.new("RGBA", t.size, (70, 255, 145, 0))
        glow.putalpha(t.getchannel("A").filter(ImageFilter.GaussianBlur(max(3, size * 0.11))))
        im.alpha_composite(glow, (pad_x, pad_y))
        im.alpha_composite(t, (pad_x, pad_y))
        arr = np.array(im)
        arr[::3, :, :3] = (arr[::3, :, :3].astype(np.float32) * 0.80).astype(np.uint8)
        return shadow(Image.fromarray(arr, "RGBA"), blur=int(10 * S), dy=int(4 * S), alpha=0.75)
    if style == "combo_pop":
        # High-energy Arcade "CRITICAL HIT!" / "COMBO x10!" skewed impact burst (large & bold)
        role = "impact" if "impact" in styles.FONT_FILES else "display"
        t, _ = text_block(text, role, size * 1.42, (255, 238, 60), max_w - size, max_lines=1, upper=True,
                          stroke=max(4, int(size * 0.11)), stroke_color=(16, 10, 28))
        t = trim(t)
        pad_x, pad_y = int(size * 0.62), int(size * 0.30)
        w, h = t.width + pad_x * 2, t.height + pad_y * 2
        im = Image.new("RGBA", (w, h), (0, 0, 0, 0))
        g = ImageDraw.Draw(im)
        sl = int(h * 0.24)
        pts = [(sl, 0), (w, 0), (w - sl, h), (0, h)]
        g.polygon(pts, fill=(255, 44, 88, 250))
        g.line(pts + [pts[0]], fill=(255, 255, 255, 255), width=max(3, int(3.5 * S)))
        im.alpha_composite(t, (pad_x, pad_y))
        return shadow(im.rotate(-4.0, expand=True, resample=Image.BICUBIC), blur=int(14 * S), dy=int(7 * S), alpha=0.65)
    if style == "comic_3d":
        # Extruded 3D Comic / Sticker / Arcade Impact Lettering with thick white die-cut contour
        role = "impact" if "impact" in styles.FONT_FILES else "display"
        face_col = (255, 218, 24)
        extrude_col = tuple(look.get("accent", (230, 57, 70)))[:3]
        t, _ = text_block(text, role, size * 1.32, face_col, max_w - size, max_lines=2, align="center", upper=True,
                          stroke=max(3, int(size * 0.08)), stroke_color=(20, 18, 22))
        t = trim(t)
        depth = max(5, int(round(size * 0.14)))
        pad = depth + int(size * 0.20)
        w, h = t.width + pad * 2, t.height + pad * 2
        base = Image.new("RGBA", (w, h), (0, 0, 0, 0))
        a_ch = t.getchannel("A")
        ext = Image.new("RGBA", t.size, extrude_col + (0,)); ext.putalpha(a_ch)
        for step in range(depth, 0, -1):
            base.alpha_composite(ext, (pad + step, pad + step))
        base.alpha_composite(t, (pad, pad))
        return frame_sticker(trim(base), S)
    if style == "era_title":
        # TRUE NETFLIX / FEATURE-FILM CHAPTER TITLE — Sculpted 3D metallic sheen + multi-pass optical cinema glow!
        # ZERO dummy lines, ZERO boxes, ZERO '//' slashes. Ported from assets/mg-kit/text.js & fx-glow.js.
        import mg_text_fx
        clean_t = re.sub(r"\s*//\s*", " · ", text or "").strip()
        role = "noir_serif" if "noir_serif" in styles.FONT_FILES else "serif"
        t, _ = text_block(clean_t, role, size * 1.80, (255, 255, 255), max_w - size * 0.4, max_lines=2, align="center",
                          upper=True, tracking=0.18, accent=a2, alt=a1)
        t = trim(t)
        metal = mg_text_fx.apply_sculpted_material(t, "silver-3d", preserve_colored=True, lip_px=max(1, int(2 * S)))
        glowed = mg_text_fx.apply_deep_glow(metal, color=(255, 224, 158), intensity=0.42, S=S)
        return shadow(glowed, blur=int(18 * S), dy=int(7 * S), alpha=0.86)
    if style == "float_name":
        # TRUE NETFLIX DOCUMENTARY SUBTITLE / LOCATION WHISPER — wide-tracked uppercase, zero boxes, zero lines!
        clean_t = re.sub(r"\s*//\s*", " · ", text or "").strip()
        role = "cine_clean" if "cine_clean" in styles.FONT_FILES else "headline"
        t, _ = text_block(clean_t, role, size * 0.96, (238, 232, 218), max_w - size * 0.4, max_lines=2, align="center",
                          upper=True, tracking=0.22, shadow=int(6 * S))
        t = trim(t)
        return shadow(t, blur=int(14 * S), dy=int(5 * S), alpha=0.88)
    if style == "glass_card":
        # PRESTIGE DOCUMENTARY EDITORIAL FACT CALLOUT — ZERO cramped SaaS pills or dummy pipes!
        # Bold broadcast-scale typography floating on a softly feathered dark cinema gradient scrim.
        clean_t = re.sub(r"\s*//\s*", " · ", text or "").strip()
        role = "cine_clean" if "cine_clean" in styles.FONT_FILES else "headline"
        t, _ = text_block(clean_t, role, size * 1.18, (250, 248, 242), max_w - size * 0.8, max_lines=2, align="left",
                          upper=True, tracking=0.08, accent=a2, alt=a1, shadow=int(5 * S))
        t = trim(t)
        pad_x, pad_y = int(size * 0.56), int(size * 0.34)
        w, h = t.width + pad_x * 2, t.height + pad_y * 2
        # Feathered left-to-right cinema scrim (strong dark velvet on left, melts seamlessly into footage on right!)
        xs = np.linspace(0.0, 1.0, max(1, w), dtype=np.float32)[None, :]
        alpha_grad = np.clip((1.0 - xs * 0.78) * 188.0, 0.0, 188.0)
        scrim = np.zeros((h, w, 4), dtype=np.uint8)
        scrim[..., 0] = 8; scrim[..., 1] = 10; scrim[..., 2] = 15
        scrim[..., 3] = np.broadcast_to(alpha_grad, (h, w)).astype(np.uint8)
        im = Image.fromarray(scrim, "RGBA")
        im.alpha_composite(t, (int(pad_x * 0.55), pad_y))
        return shadow(im, blur=int(16 * S), dy=int(6 * S), alpha=0.50)
    if style == "breaking_ticker":
        # PRESTIGE DOCUMENTARY BROADCAST FACT BAND — ZERO cheesy top red line or micro-badge!
        clean_t = re.sub(r"\s*//\s*", " · ", text or "").strip()
        role = "cinema_era" if "cinema_era" in styles.FONT_FILES else "headline"
        t, _ = text_block(clean_t, role, size * 1.12, (252, 248, 240), max_w - size * 1.4, max_lines=1,
                          upper=True, tracking=0.10, accent=a2, alt=a1, shadow=int(5 * S))
        t = trim(t)
        pad_x, pad_y = int(size * 0.55), int(size * 0.30)
        dot_r = max(5, int(size * 0.14))
        w = pad_x * 2 + dot_r * 3 + t.width + int(size * 0.4)
        h = t.height + pad_y * 2
        xs = np.linspace(0.0, 1.0, max(1, w), dtype=np.float32)[None, :]
        alpha_grad = np.clip((1.0 - xs * 0.65) * 210.0, 0.0, 210.0)
        band = np.zeros((h, w, 4), dtype=np.uint8)
        band[..., 0] = 9; band[..., 1] = 11; band[..., 2] = 16
        band[..., 3] = np.broadcast_to(alpha_grad, (h, w)).astype(np.uint8)
        im = Image.fromarray(band, "RGBA")
        g = ImageDraw.Draw(im)
        cx_d, cy_d = pad_x + dot_r, h // 2
        g.ellipse([cx_d - dot_r, cy_d - dot_r, cx_d + dot_r, cy_d + dot_r], fill=a1 + (255,))
        im.alpha_composite(t, (cx_d + dot_r + int(size * 0.32), (h - t.height) // 2))
        return shadow(im, blur=int(16 * S), dy=int(6 * S), alpha=0.55)
    if style == "kraft_tape":
        tilt = (-1.4, 1.1, -0.8, 1.5)[variant % 4]
        return _get_collage().kraft_tape_strip(text, size, max_w, S, tilt=tilt, seed=variant + 1)
    if style == "stickman_tag":
        # V4.3 Scene-adaptive sleek editorial tag (dark frosted glass on dark scenes; crisp cream plate on light scenes)
        dark_scene = sum(tuple(ink[:3])) >= 384 or sum(tuple(look.get("bg", (245, 240, 230))[:3])) < 384
        acc_c = tuple(look.get("accent", (230, 120, 60))[:3])
        if dark_scene:
            tag_bg = (16, 20, 30, 224)
            tag_ink = (250, 246, 238)
            rim_col = acc_c + (165,)
            bw = max(2, int(round(2.0 * S)))
        else:
            tag_bg = tuple(look.get("tag_bg", (255, 253, 248))[:3]) + (248,)
            tag_ink = tuple(look.get("tag_ink", (22, 26, 36))[:3])
            rim_col = (tag_ink[0], tag_ink[1], tag_ink[2], 70)
            bw = max(2, int(round(2.0 * S)))
        role_tag = look.get("tag_font") or ("pro_clean" if "pro_clean" in styles.FONT_FILES else "headline")
        role_hi = look.get("title_font") or ("pro_display" if "pro_display" in styles.FONT_FILES else role_tag)
        if role_tag not in styles.FONT_FILES:
            role_tag = "pro_clean"
        if role_hi not in styles.FONT_FILES:
            role_hi = role_tag
        raw_lines = [sanitize_scene_text(ln) for ln in re.split(r"[|\n]+", raw_text) if ln.strip()]
        raw_lines = [ln for ln in raw_lines if ln] or [text]
        rendered = []
        for idx_l, ln in enumerate(raw_lines):
            # Subtle typographic hierarchy when 2 lines (e.g. "50,000" big bold + "YEARS AGO" clean crisp sub)
            ln_sz = size * (1.06 if (len(raw_lines) > 1 and idx_l == 0) else (0.72 if len(raw_lines) > 1 else 0.96))
            ln_role = role_hi if idx_l == 0 else role_tag
            sp_ln, _ = text_block(ln, ln_role, ln_sz, tag_ink, max(80, int(max_w - 72 * S)), max_lines=2, align="center")
            rendered.append(trim(sp_ln))
        gap_y = max(4, int(round(size * 0.18)))
        tw = max(r.width for r in rendered)
        th = sum(r.height for r in rendered) + gap_y * max(0, len(rendered) - 1)
        pad_x = max(22, int(round(34 * S)))
        pad_y = max(14, int(round(22 * S)))
        bar_w = max(4, int(round(5 * S)))
        bar_gap = max(10, int(round(14 * S)))
        rad = max(12, int(round(16 * S)))
        W_t = tw + pad_x * 2 + bar_w + bar_gap + bw * 2
        H_t = th + pad_y * 2 + bw * 2
        im = Image.new("RGBA", (W_t, H_t), (0, 0, 0, 0))
        gd = ImageDraw.Draw(im)
        gd.rounded_rectangle([bw, bw, W_t - bw - 1, H_t - bw - 1], radius=rad, fill=tag_bg, outline=rim_col, width=bw)
        # Sleek left accent pill bar inside the tag for magazine-grade polish
        bx0 = bw + pad_x // 2
        gd.rounded_rectangle([bx0, bw + pad_y, bx0 + bar_w, H_t - bw - pad_y], radius=bar_w // 2, fill=acc_c + (245,))
        tx_area = bx0 + bar_w + bar_gap
        tx_w = W_t - bw - pad_x // 2 - tx_area
        cy = bw + pad_y
        for r in rendered:
            im.alpha_composite(r, (tx_area + max(0, (tx_w - r.width) // 2), cy))
            cy += r.height + gap_y
        return shadow(im, blur=int(18 * S), dy=int(8 * S), alpha=0.42 if dark_scene else 0.16)
    if style == "editorial_numeral":
        # Giant floating crimson/accent serif numeral with subtle print grain, zero box
        t, _ = text_block(text, "serif", size * 1.95, a1, max_w, max_lines=1, align="center")
        t = trim(t)
        t = _get_collage().print_texture(t, seed=text, speck=0.025, mottle=0.08)
        return shadow(t, blur=int(10 * S), dy=int(5 * S), alpha=0.22)
    if style == "pull_quote":
        # Sentence-case editorial serif pull quote, zero box — crisp vertical accent bar + serif quote
        t, _ = text_block(text, "serif_reg", size * 1.04, tuple(ink[:3]), max(80, int(max_w - size * 0.9)),
                          max_lines=3, align="left", accent=a1, line_gap=1.16)
        t = trim(t)
        bar_w = max(4, int(round(4.5 * S)))
        gap = max(12, int(round(size * 0.36)))
        w = bar_w + gap + t.width + int(size * 0.15)
        h = max(t.height + int(size * 0.16), int(size * 1.1))
        im = Image.new("RGBA", (w, h), (0, 0, 0, 0))
        g = ImageDraw.Draw(im)
        g.rounded_rectangle([0, int(size * 0.06), bar_w, h - int(size * 0.06)], bar_w // 2, fill=a1 + (235,))
        im.alpha_composite(t, (bar_w + gap, (h - t.height) // 2))
        return im
    if style == "micro_label":
        # Crisp uppercase body/headline editorial micro-label with thin accent underline
        role = "headline" if DEV.search(text) else "body"
        t, _ = text_block(text, role, size * 0.72, tuple(ink[:3]), max_w, max_lines=1, upper=True, tracking=0.14)
        t = trim(t)
        gap = max(4, int(round(size * 0.14)))
        rw = max(2, int(round(2.5 * S)))
        w, h = t.width + 4, t.height + gap + rw
        im = Image.new("RGBA", (w, h), (0, 0, 0, 0))
        im.alpha_composite(t, (2, 0))
        ImageDraw.Draw(im).line([(2, h - rw), (max(24, int(w * 0.42)), h - rw)], fill=a1 + (235,), width=rw)
        return im
    if style == "manifesto_stack":
        # Stacked uppercase bold sans lines (tight editorial poster rhythm)
        words = text.split()
        if len(words) >= 3:
            mid = len(words) // 2
            chunks = [" ".join(words[:mid]), " ".join(words[mid:])]
            if len(words) >= 5:
                step = max(1, (len(words) + 2) // 3)
                chunks = [" ".join(words[i:i + step]) for i in range(0, len(words), step)][:4]
        else:
            chunks = words or [text]
        role = "display" if "display" in styles.FONT_FILES else "extrabold"
        rendered = []
        for idx, ch in enumerate(chunks):
            col_c = a1 if (len(chunks) > 1 and idx == len(chunks) - 1) else tuple(ink[:3])
            sp_c, _ = text_block(ch, role, size * 1.24, col_c, max_w, max_lines=1, upper=True, tracking=0.03)
            rendered.append(trim(sp_c))
        gap_y = max(4, int(round(size * 0.14)))
        W = max(r.width for r in rendered) + 8
        H = sum(r.height for r in rendered) + gap_y * max(0, len(rendered) - 1) + 8
        im = Image.new("RGBA", (W, H), (0, 0, 0, 0))
        cy = 4
        for r in rendered:
            im.alpha_composite(r, (4, cy))
            cy += r.height + gap_y
        return shadow(im, blur=int(8 * S), dy=int(4 * S), alpha=0.22)
    if style == "glass_pill":
        # Frosted dark/light visionOS glass pill with 1px top-lit specular rim
        dark_mode = sum(tuple(look.get("bg", (20, 20, 24)))[:3]) < 384 or sum(tuple(ink[:3])) >= 384
        fg = (248, 250, 252) if dark_mode else (20, 20, 24)
        bg_fill = (20, 24, 36, 188) if dark_mode else (252, 250, 246, 204)
        rim_col = (255, 255, 255, 76) if dark_mode else (255, 255, 255, 200)
        top_spec = (255, 255, 255, 145) if dark_mode else (255, 255, 255, 245)
        role = "cine_clean" if "cine_clean" in styles.FONT_FILES else "headline"
        t, _ = text_block(text, role, size * 0.90, fg, max(80, int(max_w - size * 1.4)), max_lines=1, align="center")
        t = trim(t)
        pad_x, pad_y = int(size * 0.62), int(size * 0.30)
        w, h = t.width + pad_x * 2, t.height + pad_y * 2
        rad = h // 2
        im = Image.new("RGBA", (w, h), (0, 0, 0, 0))
        g = ImageDraw.Draw(im)
        g.rounded_rectangle([0, 0, w - 1, h - 1], rad, fill=bg_fill, outline=rim_col, width=max(1, int(round(S))))
        # 1px crisp top-lit specular edge
        g.line([(rad, 1), (w - rad, 1)], fill=top_spec, width=max(1, int(round(S))))
        im.alpha_composite(t, ((w - t.width) // 2, (h - t.height) // 2))
        return shadow(im, blur=int(14 * S), dy=int(6 * S), alpha=0.28)
    if style == "evidence_tag":
        # Forensic yellow exhibit marker tent tag
        role = "headline" if DEV.search(text) else "mono"
        t_head, _ = text_block("EXHIBIT", "mono", max(12, size * 0.44), (24, 20, 14), max_w, max_lines=1, upper=True, tracking=0.14)
        t_head = trim(t_head)
        t_val, _ = text_block(text, role, size * 0.96, (18, 16, 12), max(80, int(max_w - size * 1.2)), max_lines=2, align="center", upper=True)
        t_val = trim(t_val)
        pad_x, pad_y = int(size * 0.50), int(size * 0.28)
        w = max(t_head.width, t_val.width) + pad_x * 2
        band_h = t_head.height + int(size * 0.20)
        h = band_h + t_val.height + pad_y * 2
        im = Image.new("RGBA", (w, h), (0, 0, 0, 0))
        g = ImageDraw.Draw(im)
        r = max(4, int(size * 0.14))
        g.rounded_rectangle([0, 0, w - 1, h - 1], r, fill=(246, 206, 28, 252), outline=(24, 22, 18, 255), width=max(2, int(2.5 * S)))
        g.line([(0, band_h), (w - 1, band_h)], fill=(24, 22, 18, 220), width=max(2, int(2 * S)))
        # Corner punch hole
        hr = max(3, int(size * 0.11))
        g.ellipse([pad_x // 2 - hr, band_h // 2 - hr, pad_x // 2 + hr, band_h // 2 + hr], fill=(24, 22, 18, 210))
        im.alpha_composite(t_head, ((w - t_head.width) // 2 + hr // 2, (band_h - t_head.height) // 2))
        im.alpha_composite(t_val, ((w - t_val.width) // 2, band_h + (h - band_h - t_val.height) // 2))
        im = _grain(im, text, 4)
        tilt = (-2.2, 1.8, -1.4, 2.4)[variant % 4]
        return shadow(im.rotate(tilt, expand=True, resample=Image.BICUBIC), blur=int(10 * S), dy=int(6 * S), alpha=0.32)
    if style == "tape_label":
        # Clean editorial linen strip with crisp upright InterDisplay-ExtraBold type
        t, _ = text_block(text, "pro_display", size * 0.90, (28, 24, 20), max(80, int(max_w - size * 1.3)), max_lines=2, align="center")
        t = trim(t)
        pad_x, pad_y = int(size * 0.62), int(size * 0.28)
        w, h = max(64, t.width + pad_x * 2), max(32, t.height + pad_y * 2)
        rng = np.random.default_rng(zlib.crc32(f"tl|{text}|{variant}".encode("utf-8")))
        base_rgb = np.ones((h, w, 3), dtype=np.float32) * np.array((236, 226, 198), dtype=np.float32)
        base_rgb = np.clip(base_rgb + rng.normal(0.0, 3.5, (h, w, 1)).astype(np.float32), 0, 255)
        m = np.full((h, w), 224.0, dtype=np.float32)
        jag = max(4, int(h * 0.18))
        for y in range(h):
            dl = int(abs(rng.normal(0, jag * 0.5)) + 1)
            dr = int(abs(rng.normal(0, jag * 0.5)) + 1)
            m[y, :min(w // 3, dl)] = 0.0
            m[y, max(w * 2 // 3, w - dr):] = 0.0
        im = Image.fromarray(np.dstack([base_rgb, m]).astype(np.uint8), "RGBA")
        im.alpha_composite(t, ((w - t.width) // 2, (h - t.height) // 2))
        tilt = (-2.5, 2.0, -1.2, 2.8)[variant % 4]
        return shadow(im.rotate(tilt, expand=True, resample=Image.BICUBIC), blur=int(8 * S), dy=int(4 * S), alpha=0.24)
    if style == "comic_burst":
        return comic_burst_sprite(text, look, size, S)
    if style == "pixel_hud":
        # 16-bit arcade HUD bar with double pixel border, glowing icon square & scanlines
        role = "retro_hud" if "retro_hud" in styles.FONT_FILES else "mono"
        t, _ = text_block(text, role, size * 0.86, (248, 252, 255), max(80, int(max_w - size * 1.6)), max_lines=1, upper=True, tracking=0.06)
        t = trim(t)
        pad_x, pad_y = int(size * 0.45), int(size * 0.26)
        icon_s = max(10, int(size * 0.34))
        gap = int(size * 0.32)
        w, h = pad_x * 2 + icon_s + gap + t.width, max(t.height, icon_s) + pad_y * 2
        im = Image.new("RGBA", (w, h), (14, 14, 30, 242))
        g = ImageDraw.Draw(im)
        lw = max(2, int(round(3 * S)))
        g.rectangle([0, 0, w - 1, h - 1], outline=a2 + (255,), width=lw)
        g.rectangle([lw * 2, lw * 2, w - 1 - lw * 2, h - 1 - lw * 2], outline=(72, 64, 118, 255), width=max(1, lw // 2))
        # Glowing pixel status square
        ix, iy = pad_x, (h - icon_s) // 2
        g.rectangle([ix, iy, ix + icon_s, iy + icon_s], fill=a1 + (255,), outline=(255, 255, 255, 220), width=max(1, lw // 2))
        im.alpha_composite(t, (ix + icon_s + gap, (h - t.height) // 2))
        arr = np.array(im)
        arr[::3, :, :3] = (arr[::3, :, :3].astype(np.float32) * 0.86).astype(np.uint8)
        return shadow(Image.fromarray(arr, "RGBA"), blur=int(8 * S), dy=int(4 * S), alpha=0.45)
    # pill (default)
    return pill(text, "headline", size, readable_on(a2), a2 + (255,), max_w, radius=int(size * 0.22))


def strip_title(text, sub, look, size, max_w, S, ink=None):
    """Highlighter-strip headline with an optional serif sub-line beneath it (Porsche 356 / $3,750)."""
    strip = text_box(text, "strip", look, size, max_w, S, ink=ink)
    if not sub:
        return strip
    st, _ = text_block(sub, "serif_reg", size * 0.46, ink or look["ink"], max_w, max_lines=2, align="center")
    st = trim(st)
    gap = int(size * 0.22)
    out = Image.new("RGBA", (max(strip.width, st.width), strip.height + gap + st.height), (0, 0, 0, 0))
    out.alpha_composite(strip, ((out.width - strip.width) // 2, 0))
    out.alpha_composite(st, ((out.width - st.width) // 2, strip.height + gap))
    return out


def bento_card(title, value, delta, progress, sub, look, S, max_w):
    """Structured Bento Data Card for Box & Vox styles:
    Header tag + giant hero stat + delta badge (+38% / -12%) + animated progress bar + subtitle."""
    panel = tuple(look.get("panel", (24, 28, 36, 245)))
    ink = readable_on(panel[:3])
    muted = tuple(look.get("muted", (150, 155, 165)))[:3]
    acc = tuple(look.get("accent", (255, 59, 48)))[:3]
    acc2 = tuple(look.get("accent2", (255, 196, 0)))[:3]
    card_w = int(min(max_w, 680 * S))
    pad = int(32 * S)
    inner_w = max(120, card_w - pad * 2)

    layers = []
    cur_y = pad
    if title:
        t_sp, _ = text_block(title, "mono", 28 * S, muted, inner_w, max_lines=1, upper=True, tracking=0.06)
        t_sp = trim(t_sp)
        layers.append((t_sp, pad, cur_y))
        cur_y += t_sp.height + int(14 * S)

    val_sp, _ = text_block(str(value or "100%"), look.get("number_font", "display"), 96 * S, ink, inner_w, max_lines=1)
    val_sp = trim(val_sp)
    layers.append((val_sp, pad, cur_y))

    if delta:
        is_neg = str(delta).strip().startswith("-")
        d_col = (239, 68, 68) if is_neg else (34, 197, 94)
        d_pill = pill(str(delta), "mono", int(26 * S), (255, 255, 255), d_col + (255,), int(inner_w * 0.5), radius=int(12 * S))
        dx = min(card_w - pad - d_pill.width, pad + val_sp.width + int(18 * S))
        dy = cur_y + max(0, (val_sp.height - d_pill.height) // 2)
        layers.append((d_pill, dx, dy))

    cur_y += val_sp.height + int(20 * S)

    if progress is not None:
        bar_h = max(8, int(14 * S))
        bar_im = Image.new("RGBA", (inner_w, bar_h), (0, 0, 0, 0))
        bd = ImageDraw.Draw(bar_im)
        track_col = (45, 50, 62, 220) if ink == (255, 255, 255) else (215, 210, 200, 220)
        bd.rounded_rectangle([0, 0, inner_w - 1, bar_h - 1], bar_h // 2, fill=track_col)
        fill_w = int(inner_w * clamp(float(progress), 0.0, 1.0))
        if fill_w > bar_h:
            bd.rounded_rectangle([0, 0, fill_w - 1, bar_h - 1], bar_h // 2, fill=acc2 + (255,))
        layers.append((bar_im, pad, cur_y))
        cur_y += bar_h + int(16 * S)

    if sub:
        s_sp, _ = text_block(sub, "sub", 30 * S, muted, inner_w, max_lines=2)
        s_sp = trim(s_sp)
        layers.append((s_sp, pad, cur_y))
        cur_y += s_sp.height + int(8 * S)

    card_h = cur_y + pad - int(8 * S)
    im = Image.new("RGBA", (card_w, card_h), (0, 0, 0, 0))
    g = ImageDraw.Draw(im)
    r = int(24 * S)
    border_col = acc + (180,) if look.get("grid") else (120, 125, 135, 90)
    g.rounded_rectangle([0, 0, card_w - 1, card_h - 1], r, fill=panel[:3] + (242,), outline=border_col, width=max(2, int(2.5 * S)))
    # Top accent highlight bar
    g.rounded_rectangle([int(24 * S), 0, int(130 * S), max(4, int(6 * S))], int(3 * S), fill=acc + (255,))
    for sp, lx, ly in layers:
        im.alpha_composite(sp, (int(lx), int(ly)))
    return shadow(im, blur=int(18 * S), dy=int(10 * S), alpha=0.30)


def speech_bubble(text, tail="bottom_left", look=None, S=1.0, max_w=600, thought=False):
    """Expressive comic speech/thought bubble with directional pointer tail for Stickman & Sticker storytelling."""
    look = look or {}
    role = "round" if "round" in styles.FONT_FILES else "hand"
    t_sp, _ = text_block(text, role, int(42 * S), (20, 20, 24), int(max_w - 64 * S), max_lines=3, align="center",
                         accent=look.get("accent", (230, 57, 70)))
    t_sp = trim(t_sp)
    padx, pady = int(34 * S), int(24 * S)
    bw, bh = t_sp.width + padx * 2, t_sp.height + pady * 2
    tail_h = int(28 * S)
    W, H = bw + int(16 * S), bh + tail_h + int(12 * S)
    im = Image.new("RGBA", (W, H), (0, 0, 0, 0))
    g = ImageDraw.Draw(im)
    bx, by = int(8 * S), int(6 * S)
    r = int(min(bw, bh) * 0.34)
    outline_w = max(3, int(4.5 * S))
    g.rounded_rectangle([bx, by, bx + bw, by + bh], r, fill=(255, 255, 255, 252), outline=(20, 20, 24, 255), width=outline_w)
    tx = bx + int(bw * (0.72 if "right" in str(tail) else 0.28))
    ty = by + bh
    if thought:
        g.ellipse([tx - int(10 * S), ty + int(2 * S), tx + int(10 * S), ty + int(16 * S)],
                  fill=(255, 255, 255, 252), outline=(20, 20, 24, 255), width=outline_w)
        g.ellipse([tx - int(18 * S), ty + int(16 * S), tx - int(6 * S), ty + int(26 * S)],
                  fill=(255, 255, 255, 252), outline=(20, 20, 24, 255), width=outline_w)
    else:
        tip_x = tx + (int(18 * S) if "right" in str(tail) else -int(18 * S))
        pts = [(tx - int(14 * S), ty - outline_w), (tip_x, ty + tail_h), (tx + int(14 * S), ty - outline_w)]
        g.polygon(pts, fill=(255, 255, 255, 252))
        g.line([pts[0], pts[1], pts[2]], fill=(20, 20, 24, 255), width=outline_w, joint="curve")
    im.alpha_composite(t_sp, (bx + padx, by + pady))
    return shadow(im, blur=int(12 * S), dy=int(6 * S), alpha=0.25)


def highlight_sweep_sprite(text, progress, look, S, max_w):
    """Vox Documentary signature archival quote with a live left-to-right yellow chisel-tip marker sweep."""
    hl_col = tuple(look.get("accent2", (255, 214, 10)))[:3]
    ink = (24, 22, 20)
    # Render base un-highlighted text card and fully-highlighted text card, then sweep the highlight bar
    clean_text = re.sub(r"[_*~^\[\]]", "", text or "")
    t_base, info = text_block(clean_text, "serif", int(52 * S), ink, int(max_w - 64 * S), max_lines=3, align="left")
    padx, pady = int(32 * S), int(26 * S)
    W, H = t_base.width + padx * 2, t_base.height + pady * 2
    im = Image.new("RGBA", (W, H), (0, 0, 0, 0))
    g = ImageDraw.Draw(im)
    g.rounded_rectangle([0, 0, W - 1, H - 1], int(14 * S), fill=(250, 246, 236, 246), outline=(210, 200, 184, 220), width=max(2, int(2 * S)))
    # Draw animated chisel marker sweep across the text lines
    p = ease_out_quint(clamp(progress))
    if p > 0.01 and info.get("boxes"):
        hl_layer = Image.new("RGBA", t_base.size, (0, 0, 0, 0))
        hd = ImageDraw.Draw(hl_layer)
        xs = [b[0] for b in info["boxes"]]
        xe = [b[0] + b[2] for b in info["boxes"]]
        ys = [b[1] for b in info["boxes"]]
        hs = [b[3] for b in info["boxes"]]
        min_x, max_x = min(xs), max(xe)
        sweep_x = min_x + (max_x - min_x) * p
        for bx, by, bw, bh, _ in info["boxes"]:
            if bx < sweep_x:
                rx = min(bx + bw + 6 * S, sweep_x)
                slant = 5 * S
                pts = [(bx - 4 * S + slant, by + 2 * S), (rx + slant, by + 2 * S), (rx, by + bh - 2 * S), (bx - 4 * S, by + bh - 2 * S)]
                hd.polygon(pts, fill=hl_col + (215,))
        im.alpha_composite(hl_layer, (padx, pady))
    im.alpha_composite(t_base, (padx, pady))
    return shadow(im, blur=int(16 * S), dy=int(8 * S), alpha=0.28)


def camcorder_hud_overlay(W, H, t, label="REC", sub="SP // 1994", S=1.0, vhs=False, inset_y=0.0):
    """Full-frame vintage camcorder / investigative surveillance viewfinder HUD with L-brackets, pulsing REC & live timecode."""
    im = Image.new("RGBA", (W, H), (0, 0, 0, 0))
    g = ImageDraw.Draw(im)
    mx = int(round(58 * S))
    my = int(round(max(46 * S, H * (float(inset_y) + 0.025))))
    arm = int(round(58 * S))
    lw = max(2, int(round(3 * S)))
    c_col = (195, 255, 210, 185) if vhs else (242, 246, 252, 185)
    # 4 corner L-brackets
    for cx, cy, dx, dy in (
        (mx, my, arm, arm),
        (W - mx, my, -arm, arm),
        (mx, H - my, arm, -arm),
        (W - mx, H - my, -arm, -arm),
    ):
        g.line([(cx, cy), (cx + dx, cy)], fill=c_col, width=lw)
        g.line([(cx, cy), (cx, cy + dy)], fill=c_col, width=lw)
    # Subtle centre reticle crosshair
    ccx, ccy = W // 2, H // 2
    cr = max(8, int(14 * S))
    g.line([(ccx - cr, ccy), (ccx + cr, ccy)], fill=(255, 255, 255, 70), width=max(1, int(2 * S)))
    g.line([(ccx, ccy - cr), (ccx, ccy + cr)], fill=(255, 255, 255, 70), width=max(1, int(2 * S)))
    # Top-left pulsing REC dot + label
    role = "retro_hud" if "retro_hud" in styles.FONT_FILES else "mono"
    f_hud = font(role, int(26 * S), "REC 00:00:00")
    blink_on = (int(t * 2.2) % 2) == 0
    dot_r = max(5, int(9 * S))
    dx0, dy0 = mx + int(24 * S), my + int(26 * S)
    if blink_on:
        g.ellipse([dx0 - dot_r, dy0 - dot_r, dx0 + dot_r, dy0 + dot_r], fill=(235, 36, 48, 245))
    else:
        g.ellipse([dx0 - dot_r, dy0 - dot_r, dx0 + dot_r, dy0 + dot_r], outline=(235, 36, 48, 170), width=max(1, int(2 * S)))
    rec_txt = sanitize_scene_text(label or "REC").upper()
    g.text((dx0 + dot_r + int(12 * S), dy0), rec_txt, font=f_hud, fill=c_col, anchor="lm")
    # Top-right live timecode HH:MM:SS:FF
    total_s = max(0.0, float(t))
    hh = int(total_s // 3600)
    mm = int((total_s % 3600) // 60)
    ss = int(total_s % 60)
    ff = int((total_s - int(total_s)) * 24)
    tc = f"{hh:02d}:{mm:02d}:{ss:02d}:{ff:02d}"
    g.text((W - mx - int(18 * S), dy0), tc, font=f_hud, fill=c_col, anchor="rm")
    # Bottom-left tape / camera identifier
    if sub:
        sub_txt = sanitize_scene_text(sub).upper()
        g.text((mx + int(18 * S), H - my - int(22 * S)), sub_txt, font=f_hud, fill=c_col, anchor="lm")
    return im


def iris_spotlight_overlay(W, H, strength=0.72, cx=0.5, cy=0.45):
    """Prestige cinema dark circular iris spotlight framing the central focal subject."""
    yy, xx = np.mgrid[0:H, 0:W].astype(np.float32)
    dx = (xx - W * cx) / max(1.0, W * 0.44)
    dy = (yy - H * cy) / max(1.0, H * 0.46)
    dist = np.sqrt(dx * dx + dy * dy)
    alpha = np.clip((dist - 0.58) / 0.62, 0.0, 1.0) ** 1.65 * clamp(strength, 0.0, 0.92) * 255.0
    out = np.zeros((H, W, 4), dtype=np.uint8)
    out[..., 3] = alpha.astype(np.uint8)
    return Image.fromarray(out, "RGBA")


def animated_hp_bar(label, value, max_val, look, S, max_w, color_override=None, max_h=None):
    """16-bit Arcade Boss / Stat HP Bar with compact console proportions & crisp pixel shadow
    so fit_into(sp, w, h) keeps 'BOSS HP 68/100' large, bold, and razor-sharp."""
    look = look or {}
    pct = clamp(float(value) / max(1e-5, float(max_val)), 0.0, 1.0)
    lbl_txt = sanitize_scene_text(label or "HP").upper()
    val_txt = f"{int(round(value))}/{int(round(max_val))}"
    role_lbl = _num_font_role(lbl_txt, default=("retro_hud" if "retro_hud" in styles.FONT_FILES else "mono"))
    role_val = _num_font_role(val_txt, default=("retro_hud" if "retro_hud" in styles.FONT_FILES else "mono"))

    sh_off = max(3, int(round(4 * S)))
    bar_w = max(140, int(min(max_w - sh_off, 680 * S)))
    pad_x = max(10, int(round(14 * S)))
    pad_y = max(7, int(round(10 * S)))
    gap_y = max(6, int(round(8 * S)))
    inner_w = max(100, bar_w - pad_x * 2)

    fs = max(16, int(round(30 * S)))
    bar_h = max(16, int(round(24 * S)))
    if max_h is not None and max_h > 24:
        avail_h = max(24.0, float(max_h) - sh_off - pad_y * 2 - gap_y)
        est_h = fs * 1.05 + bar_h
        if est_h > avail_h:
            k_h = avail_h / max(1.0, est_h)
            fs = max(13, int(round(fs * k_h)))
            bar_h = max(12, int(round(bar_h * k_h)))

    t_lbl, _ = text_block(lbl_txt, role_lbl, fs, (255, 255, 255), int(inner_w * 0.66), max_lines=1, upper=True)
    t_val, _ = text_block(val_txt, role_val, fs, (255, 215, 0), int(inner_w * 0.34), max_lines=1, upper=True)
    t_lbl, t_val = trim(t_lbl), trim(t_val)
    head_h = max(t_lbl.height, t_val.height)
    H = pad_y * 2 + head_h + gap_y + bar_h

    im = Image.new("RGBA", (bar_w, H), (14, 12, 26, 244))
    g = ImageDraw.Draw(im)
    border_col = tuple(look.get("accent2", (0, 225, 255)))[:3]
    lw = max(2, int(round(3 * S)))
    g.rectangle([0, 0, bar_w - 1, H - 1], outline=border_col + (255,), width=lw)
    g.rectangle([lw * 2, lw * 2, bar_w - 1 - lw * 2, H - 1 - lw * 2], outline=(62, 52, 98, 255), width=max(1, lw // 2))
    im.alpha_composite(t_lbl, (pad_x, pad_y + (head_h - t_lbl.height) // 2))
    im.alpha_composite(t_val, (bar_w - pad_x - t_val.width, pad_y + (head_h - t_val.height) // 2))
    by0 = pad_y + head_h + gap_y
    g.rectangle([pad_x, by0, bar_w - pad_x, by0 + bar_h], fill=(28, 24, 46, 255), outline=(95, 90, 130, 255), width=max(1, int(2 * S)))
    # Dynamic HP color: green/cyan when high, gold mid, crimson low
    if color_override:
        fill_col = tuple(color_override)[:3]
    elif pct > 0.55:
        fill_col = (6, 214, 160)
    elif pct > 0.28:
        fill_col = (255, 215, 0)
    else:
        fill_col = (255, 50, 95)
    # Segmented pixel-art ticks inside bar
    n_seg = 16
    gap = max(2, int(round(3 * S)))
    seg_w = max(4, (inner_w - gap * (n_seg + 1)) // n_seg)
    lit = int(round(pct * n_seg))
    inset = max(2, int(round(3 * S)))
    for i in range(lit):
        sx0 = pad_x + gap + i * (seg_w + gap)
        sx1 = min(bar_w - pad_x - gap, sx0 + seg_w)
        g.rectangle([sx0, by0 + inset, sx1, by0 + bar_h - inset], fill=fill_col + (255,))
        # Crisp top 16-bit highlight pixel strip
        g.rectangle([sx0, by0 + inset, sx1, by0 + min(bar_h - inset, inset + max(2, int(3 * S)))], fill=(255, 255, 255, 115))

    # Compact crisp 16-bit drop slab (avoids bloated Gaussian shadow margins that shrink the bar in fit_into)
    out = Image.new("RGBA", (bar_w + sh_off, H + sh_off), (0, 0, 0, 0))
    slab = Image.new("RGBA", (bar_w, H), (6, 4, 14, 155))
    out.alpha_composite(slab, (sh_off, sh_off))
    out.alpha_composite(im, (0, 0))
    return out


def crt_scanlines(cv, strength=0.18, chroma=False):
    """Lightweight CRT scanline overlay + optional subtle VHS RGB chromatic aberration (RGB PIL Image -> RGB PIL Image)."""
    arr = np.asarray(cv, dtype=np.float32).copy()
    if chroma:
        shift = max(1, cv.width // 640)
        arr[:, shift:, 0] = arr[:, :-shift, 0]    # slight red right shift
        arr[:, :-shift, 2] = arr[:, shift:, 2]    # slight blue left shift
    step = 4 if cv.height >= 900 else 3
    arr[::step, :, :] *= (1.0 - clamp(strength, 0.0, 0.45))
    return Image.fromarray(np.clip(arr, 0, 255).astype(np.uint8), "RGB")


# ====================================================================== 2x SS broadcast widgets
def _catmull_rom(pts, samples_per_seg=24):
    """Smooth centripetal Catmull-Rom spline interpolation through 2D (x, y) control points."""
    if len(pts) < 2:
        return list(pts)
    ext = [pts[0]] + list(pts) + [pts[-1]]
    out = []
    for i in range(1, len(ext) - 2):
        p0, p1, p2, p3 = ext[i - 1], ext[i], ext[i + 1], ext[i + 2]
        n_s = max(4, int(samples_per_seg))
        for k in range(n_s):
            t = k / float(n_s)
            t2, t3 = t * t, t * t * t
            x = 0.5 * (
                (2.0 * p1[0])
                + (-p0[0] + p2[0]) * t
                + (2.0 * p0[0] - 5.0 * p1[0] + 4.0 * p2[0] - p3[0]) * t2
                + (-p0[0] + 3.0 * p1[0] - 3.0 * p2[0] + p3[0]) * t3
            )
            y = 0.5 * (
                (2.0 * p1[1])
                + (-p0[1] + p2[1]) * t
                + (2.0 * p0[1] - 5.0 * p1[1] + 4.0 * p2[1] - p3[1]) * t2
                + (-p0[1] + 3.0 * p1[1] - 3.0 * p2[1] + p3[1]) * t3
            )
            out.append((x, y))
    out.append(pts[-1])
    return out


def _fmt_num(v, prefix="", suffix=""):
    fv = float(v)
    if abs(fv - round(fv)) < 1e-3:
        s = f"{int(round(fv)):,}"
    elif abs(fv) >= 100:
        s = f"{fv:,.1f}"
    else:
        s = f"{fv:,.2f}".rstrip("0").rstrip(".")
    return f"{prefix}{s}{suffix}"


def _norm_pct(v):
    fv = float(v)
    if fv > 1.0:
        return clamp(fv / 100.0, 0.0, 1.0)
    if fv == 1.0 and isinstance(v, float):
        return 1.0
    if 0.0 < fv < 1.0:
        return fv
    return clamp(fv / 100.0, 0.0, 1.0)


def _fmt_tick(v, prefix="", suffix=""):
    """Format an axis tick value cleanly without .00 noise; drop magnitude suffix on exact 0 (e.g. '₹0')."""
    fv = float(v)
    if abs(fv) < 1e-6:
        suf_s = str(suffix or "").strip()
        if suf_s in ("L", "K", "M", "B", "T", "Cr", "k", "m", "b"):
            return f"{prefix}0"
        return f"{prefix}0{suffix}"
    return _fmt_num(fv, prefix, suffix)


def _nice_axis(vals):
    """Compute clean human-friendly axis bounds (y_lo, y_hi, ticks) using {1, 2, 2.5, 5} * 10^k steps.
    Clamps y_lo = 0.0 whenever min(vals) >= 0 so positive compound curves never show negative Y-axis ticks."""
    vmin, vmax = min(vals), max(vals)
    non_neg = vmin >= 0.0
    if non_neg:
        if vmax <= 1e-9:
            return 0.0, 3.0, [0.0, 1.0, 2.0, 3.0]
        raw_lo = 0.0
        raw_span = vmax * 1.12
    else:
        span0 = max(1e-6, vmax - vmin)
        raw_lo = vmin - span0 * 0.08
        raw_span = max(1e-6, (vmax + span0 * 0.12) - raw_lo)

    raw_step = max(1e-9, raw_span / 3.0)
    exp = int(math.floor(math.log10(raw_step)))
    best = None
    for strict in (True, False):
        for e in (exp - 1, exp, exp + 1):
            mag = 10.0 ** e
            for m in (1.0, 2.0, 2.5, 5.0):
                st = m * mag
                y_lo = 0.0 if non_neg else math.floor(raw_lo / st) * st
                y_hi = math.ceil(max(vmax, y_lo + st) / st) * st
                n_int = int(round((y_hi - y_lo) / st))
                if strict and not (3 <= n_int <= 5):
                    continue
                if not strict and not (2 <= n_int <= 6):
                    continue
                headroom = (y_hi - vmax) / max(1e-6, vmax - y_lo)
                score = abs(headroom - 0.15) * 2.0 + abs(n_int - 3.2) * 0.35
                if best is None or score < best[0]:
                    ticks = [y_lo + k * st for k in range(n_int + 1)]
                    # Clean floating-point zero
                    ticks = [0.0 if abs(t) < 1e-9 else round(t, 6) for t in ticks]
                    best = (score, float(ticks[0]), float(ticks[-1]), ticks)
        if best is not None:
            break
    if best is None:
        y_lo = 0.0 if non_neg else vmin
        y_hi = max(vmax, y_lo + 1.0)
        ticks = [y_lo + (y_hi - y_lo) * (k / 3.0) for k in range(4)]
        return y_lo, y_hi, ticks
    return best[1], best[2], best[3]


def _mix_rgb(c1, c2, t):
    """Linearly interpolate two RGB tuples by factor t in [0, 1]."""
    f = clamp(float(t), 0.0, 1.0)
    return (
        int(round(float(c1[0]) * (1.0 - f) + float(c2[0]) * f)),
        int(round(float(c1[1]) * (1.0 - f) + float(c2[1]) * f)),
        int(round(float(c1[2]) * (1.0 - f) + float(c2[2]) * f)),
    )


def _glass_panel(W2, H2, rad, dark, accent_rgb, S2, panel_rgb=None, corner_ticks=True):
    """Build a frosted translucent After-Effects glass dashboard panel at 2x SS:
    vertical obsidian/ceramic glass gradient, subtle top-left radial ambient accent sheen,
    inner top specular hairline highlight, bevelled rim border, and glowing corner accent ticks.
    Returns (panel_rgba_image, card_alpha_mask_L)."""
    card_mask = rounded(W2, H2, rad, (255, 255, 255, 255)).getchannel("A")
    cm_arr = np.asarray(card_mask, dtype=np.float32) / 255.0

    ys = np.linspace(0.0, 1.0, H2, dtype=np.float32)[:, None]
    xs = np.linspace(0.0, 1.0, W2, dtype=np.float32)[None, :]
    acc_v = np.array(accent_rgb[:3], dtype=np.float32)

    if dark:
        if panel_rgb is not None and sum(panel_rgb) < 384:
            base_mid = np.array(_mix_rgb(panel_rgb, (13, 20, 34), 0.45), dtype=np.float32)
        else:
            base_mid = np.array((14.0, 21.0, 34.0), dtype=np.float32)
        c_top = np.clip(base_mid + np.array((14.0, 18.0, 26.0), dtype=np.float32), 0, 255)
        c_bot = np.clip(base_mid * 0.58, 0, 255)
        a_top, a_bot = 222.0, 240.0
    else:
        c_top = np.array((255.0, 254.0, 251.0), dtype=np.float32)
        base_mid = np.array((251.0, 248.0, 242.0), dtype=np.float32)
        c_bot = np.array((242.0, 237.0, 227.0), dtype=np.float32)
        a_top, a_bot = 236.0, 246.0

    u_hi = np.clip(ys / 0.46, 0.0, 1.0)[..., None]
    u_lo = np.clip((ys - 0.46) / 0.54, 0.0, 1.0)[..., None]
    rgb = np.where(ys[..., None] <= 0.46, c_top * (1.0 - u_hi) + base_mid * u_hi, base_mid * (1.0 - u_lo) + c_bot * u_lo)
    rgb = np.repeat(rgb, W2, axis=1)

    # Subtle ambient radial accent light refracting inside top-left glass corner
    r_tl = np.hypot((xs - 0.14) / 0.52, (ys - 0.05) / 0.46)
    pool_tl = np.exp(-2.6 * (r_tl ** 2))[..., None]
    r_br = np.hypot((xs - 0.88) / 0.42, (ys - 0.96) / 0.36)
    pool_br = np.exp(-3.0 * (r_br ** 2))[..., None]
    if dark:
        rgb = rgb + pool_tl * (acc_v * 0.14 + np.array((8.0, 12.0, 18.0), dtype=np.float32)) + pool_br * (acc_v * 0.05)
    else:
        rgb = rgb * (1.0 - pool_tl * 0.045) + acc_v * (pool_tl * 0.045)

    # Soft frosted top-lip specular reflection sheen
    ys_px = np.arange(H2, dtype=np.float32)[:, None]
    lip_h = max(8.0, 26.0 * S2)
    h_bell = np.maximum(0.0, np.sin(np.clip(xs, 0.0, 1.0) * math.pi)) ** 0.55
    top_sheen = np.exp(-ys_px / lip_h) * h_bell
    rgb = rgb + top_sheen[..., None] * (20.0 if dark else 10.0)

    alpha_surf = (a_top * (1.0 - ys) + a_bot * ys) * cm_arr
    rgba = np.dstack([np.clip(rgb, 0, 255).astype(np.uint8), np.clip(alpha_surf, 0, 255).astype(np.uint8)])
    im = Image.fromarray(rgba)

    # Whisper-thin vertical-gradient bevel border (bright specular top rim -> delicate bottom rim)
    bw = max(2, int(round(1.6 * S2)))
    if W2 > bw * 4 and H2 > bw * 4:
        inner_m = rounded(W2 - bw * 2, H2 - bw * 2, max(2, rad - bw), (255, 255, 255, 255)).getchannel("A")
        inner_full = Image.new("L", (W2, H2), 0)
        inner_full.paste(inner_m, (bw, bw))
        ring_arr = np.clip(cm_arr - np.asarray(inner_full, dtype=np.float32) / 255.0, 0.0, 1.0)
        if dark:
            b_rgb = np.where(
                ys[..., None] < 0.35,
                np.array((255.0, 255.0, 255.0), dtype=np.float32),
                np.array((180.0, 200.0, 232.0), dtype=np.float32),
            )
            b_a = (112.0 * np.exp(-ys * 4.5) + 34.0) * ring_arr
        else:
            b_rgb = np.where(
                ys[..., None] < 0.16,
                np.array((255.0, 255.0, 255.0), dtype=np.float32),
                np.array((58.0, 54.0, 48.0), dtype=np.float32),
            )
            b_a = (165.0 * np.exp(-ys * 8.0) + 54.0) * ring_arr
        b_rgb = np.repeat(b_rgb, W2, axis=1)
        b_im = Image.fromarray(np.dstack([np.clip(b_rgb, 0, 255).astype(np.uint8), np.clip(b_a, 0, 255).astype(np.uint8)]))
        im.alpha_composite(b_im)

    # Razor-sharp inner top specular hairline highlight fading smoothly toward corners
    hl_y = bw + 1
    hl_x0 = max(bw + 4, int(round(rad * 0.75)))
    hl_x1 = min(W2 - bw - 4, W2 - hl_x0)
    if hl_x1 > hl_x0 + 8 and hl_y + 2 < H2:
        hl_arr = np.zeros((H2, W2, 4), dtype=np.uint8)
        span_x = np.linspace(0.0, 1.0, hl_x1 - hl_x0, dtype=np.float32)
        bell = np.maximum(0.0, np.sin(span_x * math.pi)) ** 0.65
        peak_hl = 148.0 if dark else 238.0
        hl_h = max(1, int(round(1.2 * S2)))
        for dy_i in range(hl_h):
            if hl_y + dy_i < H2:
                atten = 1.0 if dy_i == 0 else 0.48
                hl_arr[hl_y + dy_i, hl_x0:hl_x1, :3] = 255
                hl_arr[hl_y + dy_i, hl_x0:hl_x1, 3] = np.clip(bell * peak_hl * atten, 0, 255).astype(np.uint8)
        im.alpha_composite(Image.fromarray(hl_arr))

    # Crisp glowing corner accent tick (top-left jewel bar + internal refracted bloom + delicate BR tick)
    if corner_ticks:
        tick_len = int(clamp(W2 * 0.14, 52 * S2, 130 * S2))
        tick_h = max(3, int(round(3.4 * S2)))
        tx0 = max(bw + 4, int(round(rad * 0.85)))
        tx1 = min(W2 - tx0, tx0 + tick_len)
        if tx1 > tx0 + 12:
            glow_l = Image.new("RGBA", (W2, H2), (0, 0, 0, 0))
            gd = ImageDraw.Draw(glow_l)
            gd.rounded_rectangle([tx0 - int(4 * S2), 0, tx1 + int(4 * S2), tick_h + int(6 * S2)], int(4 * S2), fill=accent_rgb[:3] + (185 if dark else 110,))
            glow_l = glow_l.filter(ImageFilter.GaussianBlur(max(2.0, 6.0 * S2)))
            ga = np.minimum(np.asarray(glow_l.getchannel("A")), np.asarray(card_mask))
            glow_l.putalpha(Image.fromarray(ga))
            im.alpha_composite(glow_l)

            tick_l = Image.new("RGBA", (W2, H2), (0, 0, 0, 0))
            td = ImageDraw.Draw(tick_l)
            td.rounded_rectangle([tx0, 0, tx1, tick_h], max(2, tick_h // 2), fill=accent_rgb[:3] + (250,))
            core_t = _mix_rgb(accent_rgb[:3], (255, 255, 250), 0.76)
            td.line([(tx0 + int(6 * S2), max(1, tick_h // 2)), (tx1 - int(6 * S2), max(1, tick_h // 2))], fill=core_t + (225,), width=max(1, int(round(1.3 * S2))))
            # Delicate architectural bottom-right corner micro-tick
            br_len = max(14, int(round(20 * S2)))
            br_x1 = W2 - tx0
            br_x0 = max(tx0, br_x1 - br_len)
            td.rounded_rectangle([br_x0, H2 - max(2, int(round(2.4 * S2))), br_x1, H2], 2, fill=accent_rgb[:3] + (155 if dark else 135,))
            ta = np.minimum(np.asarray(tick_l.getchannel("A")), np.asarray(card_mask))
            tick_l.putalpha(Image.fromarray(ta))
            im.alpha_composite(tick_l)

    return im, card_mask


def _metallic_rect_grad(w, h, r, col, dark, horizontal=True):
    """Render a rounded metallic gradient bar/pill sprite (deeper start -> luminous leading highlight
    + perpendicular cylindrical sheen)."""
    iw, ih = max(2, int(round(w))), max(2, int(round(h)))
    r_c = max(1, min(int(round(r)), iw // 2, ih // 2))
    mask = rounded(iw, ih, r_c, (255, 255, 255, 255)).getchannel("A")

    c_deep = np.array(_mix_rgb(col, (6, 10, 18) if dark else (18, 22, 30), 0.34 if dark else 0.24), dtype=np.float32)
    c_mid = np.array(col[:3], dtype=np.float32)
    c_hi = np.array(_mix_rgb(col, (255, 255, 252), 0.36 if dark else 0.24), dtype=np.float32)

    if horizontal:
        u = np.linspace(0.0, 1.0, iw, dtype=np.float32)[None, :]
        v = np.linspace(0.0, 1.0, ih, dtype=np.float32)[:, None]
        t1 = np.clip(u / 0.58, 0.0, 1.0)[..., None]
        t2 = np.clip((u - 0.58) / 0.42, 0.0, 1.0)[..., None]
        base = np.where(u[..., None] <= 0.58, c_deep * (1.0 - t1) + c_mid * t1, c_mid * (1.0 - t2) + c_hi * t2)
        base = np.repeat(base, ih, axis=0)
        # Cylindrical top specular band + sculpted lower edge
        spec = np.exp(-((v - 0.22) / 0.19) ** 2)[..., None] * (32.0 if dark else 24.0)
        under = np.clip((v - 0.72) / 0.28, 0.0, 1.0)[..., None] * (22.0 if dark else 16.0)
        rgb = np.clip(base + spec - under, 0, 255)
    else:
        # Vertical bar grows upward: deeper at bottom (v=1), luminous highlight at top (v=0)
        u = 1.0 - np.linspace(0.0, 1.0, ih, dtype=np.float32)[:, None]
        h_x = np.linspace(0.0, 1.0, iw, dtype=np.float32)[None, :]
        t1 = np.clip(u / 0.58, 0.0, 1.0)[..., None]
        t2 = np.clip((u - 0.58) / 0.42, 0.0, 1.0)[..., None]
        base = np.where(u[..., None] <= 0.58, c_deep * (1.0 - t1) + c_mid * t1, c_mid * (1.0 - t2) + c_hi * t2)
        base = np.repeat(base, iw, axis=1)
        spec = np.exp(-((h_x - 0.26) / 0.20) ** 2)[..., None] * (30.0 if dark else 22.0)
        under = np.clip((h_x - 0.74) / 0.26, 0.0, 1.0)[..., None] * (20.0 if dark else 14.0)
        rgb = np.clip(base + spec - under, 0, 255)

    out = Image.fromarray(rgb.astype(np.uint8)).convert("RGBA")
    out.putalpha(mask)
    return out


def spline_chart(points, labels, progress, look, S, w, h, title="", prefix="", suffix="",
                 color=None, fill_area=True):
    """2x supersampled glowing Bloomberg / AE laser-curve spline chart on frosted translucent
    glass dashboard panel: 3-pass luminous laser trace, multi-stop vertical gradient curtain,
    dashed glowing drop-line, concentric radar pulse rings & floating luminous value pill."""
    W, H = max(120, int(round(w))), max(80, int(round(h)))
    K = 2
    W2, H2 = W * K, H * K
    S2 = S * K

    look = look or {}
    dark = _is_dark_look(look, default_dark=True)
    panel_rgb = None
    if dark:
        raw_p = _rgb_tuple(look.get("panel"))
        panel_rgb = raw_p if (raw_p is not None and sum(raw_p) < 384) else (14, 21, 34)
        ink = (246, 249, 255)
        muted = (162, 176, 198)
        grid_col = (255, 255, 255, 24)
        vgrid_col = (255, 255, 255, 13)
        base_axis_col = (255, 255, 255, 58)
    else:
        ink = (20, 23, 30)
        muted = (74, 80, 92)
        grid_col = (34, 32, 28, 26)
        vgrid_col = (34, 32, 28, 14)
        base_axis_col = (34, 32, 28, 64)

    raw_line = _rgb_tuple(color) or _rgb_tuple(look.get("accent2")) or _rgb_tuple(look.get("accent")) or (34, 197, 94)
    if (not dark) and _luma255(raw_line) > 185.0:
        line_col = tuple(max(0, int(round(c * 0.74))) for c in raw_line)
    else:
        line_col = raw_line

    rad = int(20 * S2)
    im, card_mask = _glass_panel(W2, H2, rad, dark, line_col, S2, panel_rgb=panel_rgb, corner_ticks=True)
    cm_np = np.asarray(card_mask)
    g = ImageDraw.Draw(im, "RGBA")

    vals = [float(v) for v in (points or [])]
    if not vals:
        return shadow(im.resize((W, H), Image.LANCZOS), blur=int(14 * S), dy=int(6 * S), alpha=0.26 if dark else 0.18)

    y_lo, y_hi, y_ticks = _nice_axis(vals)
    y_tick_strs = [_fmt_tick(tv, prefix, suffix) for tv in y_ticks]
    tick_sample = f"{prefix}0123456789{suffix}" + "".join(str(x) for x in (labels or []))
    tick_role = _num_font_role(tick_sample, default="mono")
    f_tick = font(tick_role, max(12, int(15 * S2)), tick_sample)

    max_tick_w = max((f_tick.getlength(s) for s in y_tick_strs), default=40.0)
    # Extra horizontal Y-tick clearance so bottom Y-tick never crowds X-label Y1
    y_tick_gap = int(round(22.0 * S2))
    pad_l = int(max(60 * S2, W2 * 0.135, max_tick_w + y_tick_gap + 20 * S2))
    pad_r = int(max(30 * S2, W2 * 0.072))
    pad_t = int(max(28 * S2, H2 * (0.21 if title else 0.13)))
    pad_b = int(max(44 * S2, H2 * 0.18))

    title_bot = int(14 * S2)
    if title:
        t_role = _num_font_role(title, default="headline")
        dot_r = max(4, int(round(5.0 * S2)))
        tx_start = int(28 * S2)
        ty_start = int(20 * S2)
        t_sp, _ = text_block(title, t_role, max(16, int(24 * S2)), ink, W2 - pad_r - tx_start - dot_r * 4, max_lines=1, upper=True, tracking=0.05)
        t_sp = trim(t_sp)
        dcx = tx_start + dot_r
        dcy = ty_start + t_sp.height // 2
        dot_glow = Image.new("RGBA", (W2, H2), (0, 0, 0, 0))
        ImageDraw.Draw(dot_glow).ellipse([dcx - dot_r * 2.4, dcy - dot_r * 2.4, dcx + dot_r * 2.4, dcy + dot_r * 2.4], fill=line_col + (155 if dark else 95,))
        dot_glow = dot_glow.filter(ImageFilter.GaussianBlur(max(2.0, 3.5 * S2)))
        im.alpha_composite(dot_glow)
        g.ellipse([dcx - dot_r, dcy - dot_r, dcx + dot_r, dcy + dot_r], fill=line_col + (255,))
        g.ellipse([dcx - dot_r * 0.42, dcy - dot_r * 0.42, dcx + dot_r * 0.42, dcy + dot_r * 0.42], fill=(255, 255, 252, 235))
        im.alpha_composite(t_sp, (tx_start + dot_r * 2 + int(10 * S2), ty_start))
        title_bot = ty_start + t_sp.height + int(8 * S2)

    px0, px1 = pad_l, W2 - pad_r
    py0, py1 = pad_t, H2 - pad_b
    pw = max(10, px1 - px0)
    ph = max(10, py1 - py0)

    # Clean nice-step horizontal gridlines + baseline + Y ticks
    y_span = max(1e-6, y_hi - y_lo)
    for ti, (tv, lbl) in enumerate(zip(y_ticks, y_tick_strs)):
        frac = (tv - y_lo) / y_span
        gy = int(round(py1 - frac * ph))
        is_base = (ti == 0)
        g.line([(px0, gy), (px1, gy)], fill=base_axis_col if is_base else grid_col, width=max(1, int((1.8 if is_base else 1.2) * S2)))
        g.text((px0 - y_tick_gap, gy), lbl, font=f_tick, fill=muted + (235,), anchor="rm")

    # Bottom X-axis labels + faint precision vertical telemetry gridlines
    lbls = list(labels or [])
    n_pts = len(vals)
    if lbls:
        max_lbls = min(len(lbls), 7)
        idxs = [int(round(i * (len(lbls) - 1) / max(1, max_lbls - 1))) for i in range(max_lbls)] if max_lbls > 1 else [0]
        for idx in sorted(set(idxs)):
            fx = idx / float(max(1, len(lbls) - 1)) if len(lbls) > 1 else 0.5
            lx = int(round(px0 + fx * pw))
            g.line([(lx, py0), (lx, py1)], fill=vgrid_col, width=max(1, int(1.0 * S2)))
            g.text((lx, py1 + int(18 * S2)), sanitize_scene_text(str(lbls[idx])), font=f_tick, fill=muted + (235,), anchor="mt")

    # Map control points into plot coordinates
    ctrl = []
    for i, v in enumerate(vals):
        fx = i / float(max(1, n_pts - 1)) if n_pts > 1 else 0.5
        fy = (v - y_lo) / y_span
        ctrl.append((px0 + fx * pw, py1 - fy * ph))

    dense = _catmull_rom(ctrl, samples_per_seg=26) if len(ctrl) >= 2 else ctrl
    p = ease_out_cubic(clamp(progress))
    if p > 0.002 and dense:
        if len(dense) == 1:
            vis = dense
            head_x, head_y = dense[0]
            cur_val = vals[0]
        else:
            target_x = px0 + pw * p
            vis = [dense[0]]
            for pt_a, pt_b in zip(dense, dense[1:]):
                if pt_b[0] <= target_x:
                    vis.append(pt_b)
                else:
                    if pt_b[0] > pt_a[0] and pt_a[0] <= target_x:
                        t_seg = clamp((target_x - pt_a[0]) / max(1e-5, pt_b[0] - pt_a[0]))
                        vis.append((pt_a[0] + (pt_b[0] - pt_a[0]) * t_seg, pt_a[1] + (pt_b[1] - pt_a[1]) * t_seg))
                    break
            head_x, head_y = vis[-1]
            # Interpolate exact live value from head_y (clamped >= 0 for non-negative datasets)
            cur_val = y_lo + ((py1 - head_y) / max(1.0, float(ph))) * y_span
            if min(vals) >= 0.0:
                cur_val = max(0.0, cur_val)

        # Multi-stop vertical luminous gradient curtain under spline fading smoothly to 0 at baseline
        if fill_area and len(vis) >= 2:
            poly = [(vis[0][0], float(py1))] + vis + [(vis[-1][0], float(py1))]
            mask_a = Image.new("L", (W2, H2), 0)
            ImageDraw.Draw(mask_a).polygon(poly, fill=255)
            vx_arr = np.maximum.accumulate(np.array([pt[0] for pt in vis], dtype=np.float32))
            vy_arr = np.array([pt[1] for pt in vis], dtype=np.float32)
            cy_col = np.interp(np.arange(W2, dtype=np.float32), vx_arr, vy_arr)
            ys_px = np.arange(H2, dtype=np.float32)[:, None]
            span_col = np.maximum(14.0 * S2, float(py1) - cy_col)[None, :]
            u_loc = np.clip((ys_px - cy_col[None, :]) / span_col, 0.0, 1.0)
            # Multi-stop alpha: hot luminous upper corona -> rich mid glow -> clean 0 at baseline
            peak_a = 148.0 if dark else 104.0
            grad_a = peak_a * (0.44 * np.exp(-u_loc * 5.2) + 0.56 * ((1.0 - u_loc) ** 1.65)) * (1.0 - (u_loc ** 4.0))
            a_arr = (np.asarray(mask_a, dtype=np.float32) / 255.0) * (cm_np.astype(np.float32) / 255.0) * grad_a
            c_top_f = np.array(_mix_rgb(line_col, (255, 255, 248), 0.30 if dark else 0.16), dtype=np.float32)
            c_bot_f = np.array(_mix_rgb(line_col, (10, 16, 28) if dark else line_col, 0.35 if dark else 0.0), dtype=np.float32)
            mix_t = np.clip(u_loc * 1.15, 0.0, 1.0)[..., None]
            fill_rgb = c_top_f * (1.0 - mix_t) + c_bot_f * mix_t
            fill_im = Image.fromarray(np.dstack([np.clip(fill_rgb, 0, 255).astype(np.uint8), np.clip(a_arr, 0, 255).astype(np.uint8)]))
            im.alpha_composite(fill_im)

        # Vertical dashed/glowing drop-line from live curve tip down to X-axis
        hr = max(6, int(round(8.0 * S2)))
        if head_y < py1 - hr * 0.6:
            dl_glow = Image.new("RGBA", (W2, H2), (0, 0, 0, 0))
            ImageDraw.Draw(dl_glow).line([(head_x, head_y), (head_x, py1)], fill=line_col + (105 if dark else 65,), width=max(3, int(round(3.6 * S2))))
            dl_glow = dl_glow.filter(ImageFilter.GaussianBlur(max(1.5, 3.2 * S2)))
            dl_a = np.minimum(np.asarray(dl_glow.getchannel("A")), cm_np)
            dl_glow.putalpha(Image.fromarray(dl_a))
            im.alpha_composite(dl_glow)

            dash_l = Image.new("RGBA", (W2, H2), (0, 0, 0, 0))
            dd = ImageDraw.Draw(dash_l)
            dash_col = _mix_rgb(line_col, (255, 255, 250), 0.42 if dark else 0.0)
            dash_w = max(2, int(round(1.8 * S2)))
            dash_on = max(5.0, 7.0 * S2)
            dash_step = dash_on + max(4.0, 5.5 * S2)
            y_cur = float(head_y) + hr * 1.1
            while y_cur < py1 - 2:
                y_end = min(float(py1), y_cur + dash_on)
                fade = 0.45 + 0.55 * (1.0 - clamp((y_cur - head_y) / max(1.0, py1 - head_y)))
                dd.line([(head_x, y_cur), (head_x, y_end)], fill=dash_col + (int(round((220 if dark else 190) * fade)),), width=dash_w)
                y_cur += dash_step
            # Tiny glowing anchor dot on X-axis baseline
            ar = max(3, int(round(3.4 * S2)))
            dd.ellipse([head_x - ar, py1 - ar, head_x + ar, py1 + ar], fill=line_col + (240,))
            im.alpha_composite(dash_l)

        # 3-Pass Luminous AE Laser Trace
        if len(vis) >= 2:
            # Pass 1: Wide soft atmospheric glow halo (GaussianBlur(9*S) visual scale) + tight plasma bloom
            glow_wide = Image.new("RGBA", (W2, H2), (0, 0, 0, 0))
            lw_wide = max(8, int(round(9.5 * S2)))
            ImageDraw.Draw(glow_wide).line(vis, fill=line_col + (112 if dark else 74,), width=lw_wide, joint="curve")
            glow_wide = glow_wide.filter(ImageFilter.GaussianBlur(max(2.5, 9.0 * S2)))
            gw_a = np.minimum(np.asarray(glow_wide.getchannel("A")), cm_np)
            glow_wide.putalpha(Image.fromarray(gw_a))
            im.alpha_composite(glow_wide)

            glow_tight = Image.new("RGBA", (W2, H2), (0, 0, 0, 0))
            lw_tight = max(5, int(round(6.0 * S2)))
            ImageDraw.Draw(glow_tight).line(vis, fill=_mix_rgb(line_col, (255, 255, 250), 0.22) + (108 if dark else 54,), width=lw_tight, joint="curve")
            glow_tight = glow_tight.filter(ImageFilter.GaussianBlur(max(1.5, 3.0 * S2)))
            gt_a = np.minimum(np.asarray(glow_tight.getchannel("A")), cm_np)
            glow_tight.putalpha(Image.fromarray(gt_a))
            im.alpha_composite(glow_tight)

            # Pass 2: Medium crisp neon-emerald/gold stroke (~4.5*S)
            trace_l = Image.new("RGBA", (W2, H2), (0, 0, 0, 0))
            td = ImageDraw.Draw(trace_l)
            lw_mid = max(4, int(round(4.5 * S2)))
            td.line(vis, fill=line_col + (255,), width=lw_mid, joint="curve")
            im.alpha_composite(trace_l)

            # Pass 3: Razor-sharp bright hot-white/cream inner core highlight (~1.8*S, alpha ~210)
            core_l = Image.new("RGBA", (W2, H2), (0, 0, 0, 0))
            lw_core = max(2, int(round(1.8 * S2)))
            core_col = _mix_rgb(line_col, (255, 255, 248), 0.84)
            ImageDraw.Draw(core_l).line(vis, fill=core_col + (215 if dark else 198,), width=lw_core, joint="curve")
            im.alpha_composite(core_l)

        # Concentric glowing radar pulse rings + hot jewel node at live curve tip
        halo = Image.new("RGBA", (W2, H2), (0, 0, 0, 0))
        ImageDraw.Draw(halo).ellipse([head_x - hr * 3.4, head_y - hr * 3.4, head_x + hr * 3.4, head_y + hr * 3.4], fill=line_col + (145 if dark else 88,))
        halo = halo.filter(ImageFilter.GaussianBlur(max(2.5, 5.5 * S2)))
        ha = np.minimum(np.asarray(halo.getchannel("A")), cm_np)
        halo.putalpha(Image.fromarray(ha))
        im.alpha_composite(halo)

        node_l = Image.new("RGBA", (W2, H2), (0, 0, 0, 0))
        nd = ImageDraw.Draw(node_l)
        # Outer radar pulse ring
        r_out_p = hr * 2.75
        nd.ellipse([head_x - r_out_p, head_y - r_out_p, head_x + r_out_p, head_y + r_out_p], outline=line_col + (92 if dark else 98,), width=max(2, int(round(1.6 * S2))))
        # Inner radar pulse ring
        r_mid_p = hr * 1.82
        nd.ellipse([head_x - r_mid_p, head_y - r_mid_p, head_x + r_mid_p, head_y + r_mid_p], outline=_mix_rgb(line_col, (255, 255, 252), 0.34) + (175 if dark else 160,), width=max(2, int(round(2.0 * S2))))
        # Core jewel node
        nd.ellipse([head_x - hr * 1.12, head_y - hr * 1.12, head_x + hr * 1.12, head_y + hr * 1.12], fill=(255, 255, 252, 255))
        nd.ellipse([head_x - hr * 0.72, head_y - hr * 0.72, head_x + hr * 0.72, head_y + hr * 0.72], fill=line_col + (255,))
        nd.ellipse([head_x - hr * 0.32, head_y - hr * 0.32, head_x + hr * 0.32, head_y + hr * 0.32], fill=(255, 255, 255, 255))
        na = np.minimum(np.asarray(node_l.getchannel("A")), cm_np)
        node_l.putalpha(Image.fromarray(na))
        im.alpha_composite(node_l)

        # Sleek glowing floating value pill
        val_txt = _fmt_num(cur_val, prefix, suffix)
        val_role = _num_font_role(val_txt, default="label")
        pill_fg = _ensure_contrast(readable_on(line_col), line_col, min_ratio=5.2)
        t_val, _ = text_block(val_txt, val_role, max(14, int(19 * S2)), pill_fg, int(W2 * 0.44), max_lines=1)
        t_val = trim(t_val)
        p_px, p_py = int(round(14 * S2)), int(round(8 * S2))
        pw_v, ph_v = t_val.width + p_px * 2, t_val.height + p_py * 2
        pr_v = max(8, int(round(10 * S2)))
        val_pill = _metallic_rect_grad(pw_v, ph_v, pr_v, line_col, dark=dark, horizontal=False)
        vp_d = ImageDraw.Draw(val_pill, "RGBA")
        vp_d.rounded_rectangle([0, 0, pw_v - 1, ph_v - 1], pr_v, outline=_mix_rgb(line_col, (255, 255, 252), 0.55) + (215,), width=max(1, int(round(1.5 * S2))))
        val_pill.alpha_composite(t_val, ((pw_v - t_val.width) // 2, (ph_v - t_val.height) // 2))

        vx = int(clamp(head_x - pw_v / 2.0, px0, max(px0, W2 - pad_r - pw_v)))
        vy = int(head_y - ph_v - hr * 2.65)
        if vy < max(int(12 * S2), title_bot):
            # Prefer floating cleanly in open space to the left of radar rings (avoids rising curve & drop-line)
            vx_left = int(round(head_x - pw_v - hr * 2.85))
            if vx_left >= px0 + int(6 * S2):
                vx = vx_left
                vy = int(clamp(round(head_y - ph_v * 0.50), max(int(12 * S2), title_bot), py1 - ph_v - int(6 * S2)))
            else:
                vy = int(min(py1 - ph_v - int(4 * S2), head_y + hr * 2.55))
        # Subtle glow aura behind floating pill
        p_glow = Image.new("RGBA", (W2, H2), (0, 0, 0, 0))
        ImageDraw.Draw(p_glow).rounded_rectangle([vx - int(2 * S2), vy - int(2 * S2), vx + pw_v + int(2 * S2), vy + ph_v + int(2 * S2)], pr_v, fill=line_col + (110 if dark else 58,))
        p_glow = p_glow.filter(ImageFilter.GaussianBlur(max(2.0, 5.0 * S2)))
        pa = np.minimum(np.asarray(p_glow.getchannel("A")), cm_np)
        p_glow.putalpha(Image.fromarray(pa))
        im.alpha_composite(p_glow)
        im.alpha_composite(val_pill, (vx, vy))

    out = im.resize((W, H), Image.LANCZOS)
    return shadow(out, blur=int(14 * S), dy=int(6 * S), alpha=0.28 if dark else 0.18)


def kpi_ring(value_pct, label, display_val, progress, look, S, size, color=None):
    """2x supersampled glowing executive radial telemetry donut: precision segmented background
    tick track, multi-pass luminous bloom behind angular-gradient progress arc, glowing leading
    arc tip dot & razor-sharp centered percentage readout."""
    sz = max(64, int(round(size)))
    K = 2
    D = sz * K
    look = look or {}
    dark = _is_dark_look(look, default_dark=True)
    if dark:
        ink = (250, 252, 255)
        muted = (164, 178, 200)
        track_col = (255, 255, 255, 34)
        tick_dim = (255, 255, 255, 62)
        rim_col = (255, 255, 255, 42)
    else:
        ink = (18, 21, 28)
        muted = (68, 75, 88)
        track_col = (196, 190, 178, 215)
        tick_dim = (66, 64, 58, 108)
        rim_col = (46, 44, 38, 56)

    raw_acc = _rgb_tuple(color) or _rgb_tuple(look.get("accent")) or (34, 197, 94)
    if (not dark) and _luma255(raw_acc) > 188.0:
        acc = tuple(max(0, int(round(c * 0.76))) for c in raw_acc)
    else:
        acc = raw_acc

    im = Image.new("RGBA", (D, D), (0, 0, 0, 0))
    cx, cy = D * 0.5, D * 0.5
    thick = max(8.0, D * 0.088)
    r_mid = D * 0.376
    r_in, r_out = r_mid - thick * 0.5, r_mid + thick * 0.5

    yy, xx = np.mgrid[0:D, 0:D].astype(np.float32)
    dist = np.hypot(xx - cx, yy - cy)
    # Angle measured clockwise from 12 o'clock (-pi/2) in [0, 2*pi)
    ang = (np.arctan2(yy - cy, xx - cx) + math.pi * 0.5) % (2.0 * math.pi)
    ring_m = np.clip((r_out - dist) * 1.2 + 0.5, 0.0, 1.0) * np.clip((dist - r_in) * 1.2 + 0.5, 0.0, 1.0)

    # Subtle frosted inner dial glass backdrop + precision inner hairline ring
    inner_r = r_in - max(4.0, D * 0.032)
    inner_hair = np.clip(1.0 - np.abs(dist - inner_r) / max(1.0, D * 0.0045), 0.0, 1.0)
    hair_im = Image.new("RGBA", (D, D), rim_col[:3] + (0,))
    hair_im.putalpha(Image.fromarray(np.clip(inner_hair * rim_col[3], 0, 255).astype(np.uint8)))
    im.alpha_composite(hair_im)

    # Precision subtle segmented background tick track (36 crisp etched segment divisions)
    n_seg = 36
    seg_step = (2.0 * math.pi) / float(n_seg)
    seg_phase = (ang % seg_step) / seg_step
    seg_notch = np.clip((np.minimum(seg_phase, 1.0 - seg_phase) - 0.045) / 0.035, 0.0, 1.0)
    track_m = ring_m * (0.35 + 0.65 * seg_notch)
    track_im = Image.new("RGBA", (D, D), track_col[:3] + (0,))
    track_im.putalpha(Image.fromarray(np.clip(track_m * track_col[3], 0, 255).astype(np.uint8)))
    im.alpha_composite(track_im)

    frac = _norm_pct(value_pct) * ease_out_cubic(clamp(progress))
    sweep = 2.0 * math.pi * clamp(frac, 0.0, 1.0)

    # Precision outer radial telemetry ticks around perimeter (active ticks illuminated in accent)
    tick_layer = Image.new("RGBA", (D, D), (0, 0, 0, 0))
    td = ImageDraw.Draw(tick_layer)
    r_tk0 = r_out + max(3.0, D * 0.015)
    for ti in range(n_seg):
        th_t = -math.pi * 0.5 + ti * seg_step
        is_maj = (ti % 9 == 0)
        is_med = (ti % 3 == 0)
        t_len = D * (0.032 if is_maj else (0.023 if is_med else 0.015))
        t_w = max(1, int(round(D * (0.0068 if is_maj else 0.0042))))
        t_ang = ti * seg_step
        is_act = (frac > 0.002) and (t_ang <= sweep + 0.02)
        if is_act:
            t_col = acc + ((225 if is_maj else (175 if dark else 160)),)
        else:
            t_col = tick_dim[:3] + (min(255, int(tick_dim[3] * (1.55 if is_maj else 1.0))),)
        x0_t = cx + r_tk0 * math.cos(th_t)
        y0_t = cy + r_tk0 * math.sin(th_t)
        x1_t = cx + (r_tk0 + t_len) * math.cos(th_t)
        y1_t = cy + (r_tk0 + t_len) * math.sin(th_t)
        td.line([(x0_t, y0_t), (x1_t, y1_t)], fill=t_col, width=t_w)
    im.alpha_composite(tick_layer)

    # Active rounded-cap luminous sweep arc + multi-pass bloom + glowing leading tip dot
    if frac > 0.002:
        in_arc = (ang <= sweep).astype(np.float32)
        arc_m = ring_m * in_arc
        # Exact circular rounded end-caps at start (0 rad) and end (sweep rad)
        cap_r = thick * 0.5
        start_th = -math.pi * 0.5
        end_th = -math.pi * 0.5 + sweep
        for th_cap in (start_th, end_th):
            kx = cx + r_mid * math.cos(th_cap)
            ky = cy + r_mid * math.sin(th_cap)
            cd = np.hypot(xx - kx, yy - ky)
            cap_m = np.clip((cap_r - cd) * 1.2 + 0.5, 0.0, 1.0)
            arc_m = np.maximum(arc_m, cap_m)

        # Wide atmospheric bloom behind active progress arc
        glow_w = Image.new("RGBA", (D, D), acc + (0,))
        glow_w.putalpha(Image.fromarray(np.clip(arc_m * (146.0 if dark else 72.0), 0, 255).astype(np.uint8)).filter(ImageFilter.GaussianBlur(max(3.0, D * 0.034))))
        im.alpha_composite(glow_w)

        # Tight core plasma glow
        glow_c = Image.new("RGBA", (D, D), _mix_rgb(acc, (255, 255, 250), 0.30) + (0,))
        glow_c.putalpha(Image.fromarray(np.clip(arc_m * (120.0 if dark else 52.0), 0, 255).astype(np.uint8)).filter(ImageFilter.GaussianBlur(max(1.5, D * 0.014))))
        im.alpha_composite(glow_c)

        # Angular luminous sweep gradient (richer base -> bright energized leading edge) + radial specular ridge
        u_sw = np.clip(ang / max(1e-4, sweep), 0.0, 1.0)[..., None]
        c_start = np.array(_mix_rgb(acc, (8, 12, 20) if dark else acc, 0.22 if dark else 0.0), dtype=np.float32)
        c_end = np.array(_mix_rgb(acc, (255, 255, 248), 0.32 if dark else 0.18), dtype=np.float32)
        arc_rgb = c_start * (1.0 - u_sw) + c_end * u_sw
        ridge = np.exp(-((dist - (r_mid + thick * 0.12)) / max(1.0, thick * 0.24)) ** 2)[..., None]
        arc_rgb = np.clip(arc_rgb + ridge * (34.0 if dark else 24.0), 0, 255)
        arc_rgba = np.dstack([arc_rgb.astype(np.uint8), np.clip(arc_m * 255.0, 0, 255).astype(np.uint8)])
        im.alpha_composite(Image.fromarray(arc_rgba))

        # Bright glowing leading arc tip dot + radiant flare
        tx_e = cx + r_mid * math.cos(end_th)
        ty_e = cy + r_mid * math.sin(end_th)
        tip_glow = Image.new("RGBA", (D, D), (0, 0, 0, 0))
        tr_g = cap_r * 2.8
        ImageDraw.Draw(tip_glow).ellipse([tx_e - tr_g, ty_e - tr_g, tx_e + tr_g, ty_e + tr_g], fill=_mix_rgb(acc, (255, 255, 250), 0.45) + (195 if dark else 120,))
        im.alpha_composite(tip_glow.filter(ImageFilter.GaussianBlur(max(2.0, D * 0.022))))

        tip_dot = Image.new("RGBA", (D, D), (0, 0, 0, 0))
        tdd = ImageDraw.Draw(tip_dot)
        r_ring_t = cap_r * 0.92
        r_core_t = cap_r * 0.56
        tdd.ellipse([tx_e - r_ring_t, ty_e - r_ring_t, tx_e + r_ring_t, ty_e + r_ring_t], fill=(255, 255, 252, 245))
        tdd.ellipse([tx_e - r_core_t, ty_e - r_core_t, tx_e + r_core_t, ty_e + r_core_t], fill=(255, 255, 255, 255))
        im.alpha_composite(tip_dot)

    # Razor-sharp bold centered percentage + tracked uppercase label inside the ring
    inner_w = int(r_in * 1.56)
    val_str = str(display_val) if display_val is not None else f"{int(round(_norm_pct(value_pct) * 100 * ease_out_cubic(clamp(progress))))}%"
    num_role = _num_font_role(val_str, default=look.get("number_font", "label"))
    t_val, _ = text_block(val_str, num_role, max(16, int(D * 0.205)), ink, inner_w, max_lines=1, align="center")
    t_val = trim(t_val)
    if label:
        lbl_role = _num_font_role(str(label), default="mono")
        t_lbl, _ = text_block(str(label), lbl_role, max(11, int(D * 0.072)), muted, inner_w, max_lines=2, align="center", upper=True, tracking=0.07)
        t_lbl = trim(t_lbl)
        gap = max(4, int(D * 0.026))
        tot_h = t_val.height + gap + t_lbl.height
        y0 = int((D - tot_h) // 2)
        vx0 = (D - t_val.width) // 2
        if dark:
            vg = Image.new("RGBA", (D, D), acc + (0,))
            va = Image.new("L", (D, D), 0)
            va.paste(t_val.getchannel("A"), (vx0, y0))
            vg.putalpha(Image.fromarray(np.clip(np.asarray(va.filter(ImageFilter.GaussianBlur(max(2.0, D * 0.018))), dtype=np.float32) * 0.45, 0, 255).astype(np.uint8)))
            im.alpha_composite(vg)
        im.alpha_composite(t_val, (vx0, y0))
        im.alpha_composite(t_lbl, ((D - t_lbl.width) // 2, y0 + t_val.height + gap))
    else:
        vx0 = (D - t_val.width) // 2
        vy0 = (D - t_val.height) // 2
        if dark:
            vg = Image.new("RGBA", (D, D), acc + (0,))
            va = Image.new("L", (D, D), 0)
            va.paste(t_val.getchannel("A"), (vx0, vy0))
            vg.putalpha(Image.fromarray(np.clip(np.asarray(va.filter(ImageFilter.GaussianBlur(max(2.0, D * 0.018))), dtype=np.float32) * 0.45, 0, 255).astype(np.uint8)))
            im.alpha_composite(vg)
        im.alpha_composite(t_val, (vx0, vy0))

    return im.resize((sz, sz), Image.LANCZOS)


def calc_card(title, rows, total_label, total_val, progress, look, S, max_w):
    """Frosted/editorial staggered financial breakdown card: '+' emerald, '-' crimson,
    hairline divider, and highlighted total pill. Surface-aware light ivory / dark slate
    with generous legible typography and crisp ₹ currency glyph rendering."""
    look = look or {}
    dark = _is_dark_look(look, default_dark=True)
    if dark:
        card_fill = (18, 25, 38, 242)
        border_c = (255, 255, 255, 52)
        ink = (246, 248, 252)
        muted = (158, 170, 190)
        pos_col = (34, 197, 94)
        neg_col = (248, 113, 113)
        div_col = (255, 255, 255, 60)
    else:
        card_fill = (255, 253, 248, 248)
        border_c = (42, 46, 56, 72)
        ink = (22, 24, 30)
        muted = (78, 84, 96)
        pos_col = (21, 128, 61)
        neg_col = (196, 40, 44)
        div_col = (36, 34, 30, 56)
    acc = _rgb_tuple(look.get("accent")) or ((245, 183, 0) if dark else (21, 128, 61))

    card_w = int(min(max_w, 720 * S))
    pad = int(30 * S)
    inner_w = max(160, card_w - pad * 2)

    norm_rows = []
    for r in (rows or []):
        if isinstance(r, dict):
            norm_rows.append((str(r.get("label", "")), str(r.get("value", ""))))
        else:
            norm_rows.append((str(r[0]), str(r[1]) if len(r) > 1 else ""))

    p = clamp(float(progress))
    t_role = _num_font_role(title, default="headline")
    t_title = trim(text_block(str(title), t_role, max(17, int(28 * S)), ink, inner_w, max_lines=1, upper=True, tracking=0.04)[0]) if title else None
    row_sprites = []
    for r_lbl, r_val in norm_rows:
        s_val = r_val.strip()
        if s_val.startswith("+"):
            vc = pos_col
        elif s_val.startswith("-"):
            vc = neg_col
        else:
            vc = ink
        sp_l = trim(text_block(r_lbl, "body", max(16, int(31 * S)), ink, int(inner_w * 0.60), max_lines=1)[0])
        v_role = _num_font_role(s_val, default="mono")
        sp_v = trim(text_block(s_val, v_role, max(16, int(31 * S)), vc, int(inner_w * 0.40), max_lines=1, align="right")[0])
        row_sprites.append((sp_l, sp_v))

    sp_tot_l = trim(text_block(str(total_label or "TOTAL"), "headline", max(18, int(33 * S)), ink, int(inner_w * 0.52), max_lines=1, upper=True)[0])
    tot_str = str(total_val or "")
    tot_bg = pos_col if tot_str.strip().startswith("+") else (neg_col if tot_str.strip().startswith("-") else acc)
    tot_role = _num_font_role(tot_str, default="mono")
    sp_tot_pill = pill(tot_str, tot_role, max(18, int(33 * S)), readable_on(tot_bg), tot_bg + (255,), int(inner_w * 0.48), radius=int(12 * S))

    row_gap = int(18 * S)
    cur_y = pad
    if t_title:
        cur_y += t_title.height + int(20 * S)
    for sp_l, sp_v in row_sprites:
        cur_y += max(sp_l.height, sp_v.height) + row_gap
    div_y = cur_y + int(4 * S)
    cur_y = div_y + int(20 * S)
    tot_h = max(sp_tot_l.height, sp_tot_pill.height)
    card_h = cur_y + tot_h + pad

    im = Image.new("RGBA", (card_w, card_h), (0, 0, 0, 0))
    g = ImageDraw.Draw(im)
    rad = int(20 * S)
    g.rounded_rectangle([0, 0, card_w - 1, card_h - 1], rad, fill=card_fill, outline=border_c, width=max(1, int(2 * S)))
    g.rounded_rectangle([pad, 0, pad + int(96 * S), max(4, int(5 * S))], int(3 * S), fill=acc + (255,))

    y = pad
    if t_title:
        im.alpha_composite(t_title, (pad, y))
        y += t_title.height + int(20 * S)

    n_r = max(1, len(row_sprites))
    for i, (sp_l, sp_v) in enumerate(row_sprites):
        rh = max(sp_l.height, sp_v.height)
        t0 = 0.05 + (i / float(n_r)) * 0.56
        rp = ease_out_cubic(clamp((p - t0) / 0.22))
        if rp > 0.01:
            dy_off = int(round((1.0 - rp) * 14 * S))
            im.alpha_composite(with_alpha(sp_l, rp), (pad, y + (rh - sp_l.height) // 2 + dy_off))
            im.alpha_composite(with_alpha(sp_v, rp), (card_w - pad - sp_v.width, y + (rh - sp_v.height) // 2 + dy_off))
        y += rh + row_gap

    # Sweeping hairline divider
    dp = ease_out_cubic(clamp((p - 0.62) / 0.18))
    if dp > 0.01:
        g.line([(pad, div_y), (int(pad + inner_w * dp), div_y)], fill=div_col, width=max(1, int(2 * S)))

    # Total row + highlighted pill
    tp = manim_overshoot_pop(clamp((p - 0.72) / 0.28), peak=1.04)
    if tp > 0.01:
        op = clamp((p - 0.72) / 0.16)
        im.alpha_composite(with_alpha(sp_tot_l, op), (pad, cur_y + (tot_h - sp_tot_l.height) // 2))
        im.alpha_composite(with_alpha(sp_tot_pill, op), (card_w - pad - sp_tot_pill.width, cur_y + (tot_h - sp_tot_pill.height) // 2))

    return shadow(im, blur=int(16 * S), dy=int(8 * S), alpha=0.28 if dark else 0.18)


def metric_bar(label, value, max_val, progress, look, S, max_w, color=None, style="modern", suffix=""):
    """2x-clean animated metric bar supporting 'modern', 'finance', 'comic', and 16-bit 'arcade'."""
    look = look or {}
    st = str(style or "modern").lower()
    p = ease_out_cubic(clamp(progress))
    cur_v = float(value) * p
    pct = clamp(cur_v / max(1e-5, float(max_val)), 0.0, 1.0)

    if st == "arcade":
        return animated_hp_bar(label, cur_v, max_val, look, S, max_w, color_override=color)

    bar_w = int(min(max_w, 640 * S))
    dark = _is_dark_look(look, default_dark=True)
    panel_fill = (18, 25, 38, 240) if dark else (255, 253, 248, 246)
    ink = (246, 248, 252) if dark else (22, 24, 30)
    muted = (156, 166, 184) if dark else (78, 84, 96)
    fill_col = tuple((color or look.get("accent") or (34, 197, 94))[:3])
    val_txt = _fmt_num(cur_v, "", suffix)

    if st == "comic":
        pad = int(20 * S)
        inner_w = max(120, bar_w - pad * 2)
        t_l = trim(text_block(str(label), "impact", max(16, int(30 * S)), (20, 18, 16), int(inner_w * 0.65), max_lines=1, upper=True)[0])
        t_v = trim(text_block(val_txt, "impact", max(16, int(30 * S)), fill_col, int(inner_w * 0.35), max_lines=1, upper=True)[0])
        bh = max(20, int(28 * S))
        head_h = max(t_l.height, t_v.height)
        H = pad * 2 + head_h + int(12 * S) + bh
        im = Image.new("RGBA", (bar_w, H), (0, 0, 0, 0))
        g = ImageDraw.Draw(im)
        lw = max(3, int(3.5 * S))
        g.rounded_rectangle([0, 0, bar_w - 1, H - 1], int(12 * S), fill=(255, 250, 232, 252), outline=(20, 18, 16, 255), width=lw)
        im.alpha_composite(t_l, (pad, pad))
        im.alpha_composite(t_v, (bar_w - pad - t_v.width, pad))
        by0 = pad + head_h + int(12 * S)
        g.rectangle([pad, by0, bar_w - pad, by0 + bh], fill=(235, 228, 212, 255), outline=(20, 18, 16, 255), width=lw)
        fw = int(round(inner_w * pct))
        if fw > 4:
            g.rectangle([pad + lw // 2, by0 + lw // 2, pad + fw - lw // 2, by0 + bh - lw // 2], fill=fill_col + (255,))
            # Pop-art diagonal accent stripes inside filled bar
            step = max(10, int(14 * S))
            for sx in range(pad, pad + fw, step):
                g.line([(sx, by0 + bh - lw), (min(pad + fw, sx + bh // 2), by0 + lw)], fill=(255, 255, 255, 95), width=max(2, int(3 * S)))
        return shadow(im, blur=int(10 * S), dy=int(6 * S), alpha=0.30)

    if st == "finance":
        pad = int(20 * S)
        inner_w = max(120, bar_w - pad * 2)
        t_l = trim(text_block(str(label), _num_font_role(label, "mono"), max(14, int(23 * S)), muted, int(inner_w * 0.65), max_lines=1, upper=True, tracking=0.06)[0])
        t_v = trim(text_block(val_txt, _num_font_role(val_txt, "mono"), max(15, int(26 * S)), ink, int(inner_w * 0.35), max_lines=1)[0])
        bh = max(10, int(14 * S))
        head_h = max(t_l.height, t_v.height)
        H = pad * 2 + head_h + int(12 * S) + bh + int(8 * S)
        im = Image.new("RGBA", (bar_w, H), (0, 0, 0, 0))
        g = ImageDraw.Draw(im)
        border_c = (255, 255, 255, 42) if dark else (52, 48, 42, 68)
        g.rounded_rectangle([0, 0, bar_w - 1, H - 1], int(10 * S), fill=panel_fill, outline=border_c, width=max(1, int(1.5 * S)))
        im.alpha_composite(t_l, (pad, pad + (head_h - t_l.height) // 2))
        im.alpha_composite(t_v, (bar_w - pad - t_v.width, pad + (head_h - t_v.height) // 2))
        by0 = pad + head_h + int(12 * S)
        track_c = (255, 255, 255, 28) if dark else (30, 28, 24, 28)
        g.rectangle([pad, by0, bar_w - pad, by0 + bh], fill=track_c)
        fw = int(round(inner_w * pct))
        if fw > 2:
            g.rectangle([pad, by0, pad + fw, by0 + bh], fill=fill_col + (255,))
        # Quarter scale ticks underneath
        for k in range(5):
            tx = int(round(pad + inner_w * (k / 4.0)))
            g.line([(tx, by0 + bh + 1), (tx, by0 + bh + max(4, int(6 * S)))], fill=muted + (140,), width=max(1, int(S)))
        return shadow(im, blur=int(10 * S), dy=int(5 * S), alpha=0.22)

    # Default: "modern" sleek pill bar
    pad = int(20 * S)
    inner_w = max(120, bar_w - pad * 2)
    t_l = trim(text_block(str(label), "body", max(14, int(25 * S)), ink, int(inner_w * 0.65), max_lines=1)[0])
    t_v = trim(text_block(val_txt, _num_font_role(val_txt, "headline"), max(15, int(27 * S)), fill_col, int(inner_w * 0.35), max_lines=1)[0])
    bh = max(12, int(18 * S))
    head_h = max(t_l.height, t_v.height)
    H = pad * 2 + head_h + int(12 * S) + bh
    im = Image.new("RGBA", (bar_w, H), (0, 0, 0, 0))
    g = ImageDraw.Draw(im)
    border_c = (255, 255, 255, 38) if dark else (52, 48, 42, 65)
    g.rounded_rectangle([0, 0, bar_w - 1, H - 1], int(16 * S), fill=panel_fill, outline=border_c, width=max(1, int(1.5 * S)))
    im.alpha_composite(t_l, (pad, pad + (head_h - t_l.height) // 2))
    im.alpha_composite(t_v, (bar_w - pad - t_v.width, pad + (head_h - t_v.height) // 2))
    by0 = pad + head_h + int(12 * S)
    track_c = (255, 255, 255, 30) if dark else (30, 28, 24, 30)
    g.rounded_rectangle([pad, by0, bar_w - pad, by0 + bh], bh // 2, fill=track_c)
    fw = int(round(inner_w * pct))
    if fw >= bh:
        g.rounded_rectangle([pad, by0, pad + fw, by0 + bh], bh // 2, fill=fill_col + (255,))
        g.rounded_rectangle([pad + bh // 3, by0 + 2, max(pad + bh // 3 + 2, pad + fw - bh // 3), by0 + max(3, bh // 3)], bh // 4, fill=(255, 255, 255, 65))
    elif fw > 2:
        g.ellipse([pad, by0, pad + bh, by0 + bh], fill=fill_col + (255,))
    return shadow(im, blur=int(12 * S), dy=int(6 * S), alpha=0.25 if dark else 0.16)


def clock_face(hours, minutes, progress, look, S, size, label=""):
    """2x supersampled analog clock with smoothstep sweeping hands and surface-aware label badge
    (crisp charcoal ink (22, 24, 30) on light editorial cream, luminous white on dark slate)."""
    sz = max(64, int(round(size)))
    K = 2
    D = sz * K
    look = look or {}
    dark = _is_dark_look(look, default_dark=True)
    dial_bg = (22, 26, 36, 248) if dark else (255, 253, 248, 252)
    ink = (242, 244, 248) if dark else (22, 24, 30)
    bezel = (255, 255, 255, 85) if dark else (48, 44, 38, 225)
    acc = _rgb_tuple(look.get("accent")) or (205, 42, 48)

    im = Image.new("RGBA", (D, D), (0, 0, 0, 0))
    g = ImageDraw.Draw(im)
    cx, cy = D * 0.5, D * 0.5
    R = D * 0.44
    bw = max(4, int(D * 0.025))
    g.ellipse([cx - R, cy - R, cx + R, cy + R], fill=dial_bg, outline=bezel, width=bw)

    # 12 hour ticks
    for k in range(12):
        th = -math.pi * 0.5 + k * (2.0 * math.pi / 12.0)
        major = (k % 3 == 0)
        r0 = R * (0.76 if major else 0.84)
        r1 = R * 0.91
        g.line(
            [(cx + r0 * math.cos(th), cy + r0 * math.sin(th)), (cx + r1 * math.cos(th), cy + r1 * math.sin(th))],
            fill=ink + (235 if major else 140,),
            width=max(2, int(D * (0.022 if major else 0.011))),
        )

    # Smoothstep sweeping hands from offset (-1.5 hr / -90 deg) to target (hours, minutes)
    sp = ease_in_out(clamp(progress))
    target_min = float(hours) * 60.0 + float(minutes)
    cur_min = target_min - 90.0 * (1.0 - sp)
    ang_m = -math.pi * 0.5 + ((cur_min % 60.0) / 60.0) * 2.0 * math.pi
    ang_h = -math.pi * 0.5 + (((cur_min / 60.0) % 12.0) / 12.0) * 2.0 * math.pi
    ang_s = -math.pi * 0.5 + (sp * 2.0 * math.pi)

    # Hour hand
    g.line([(cx, cy), (cx + R * 0.50 * math.cos(ang_h), cy + R * 0.50 * math.sin(ang_h))],
           fill=ink + (255,), width=max(4, int(D * 0.036)))
    # Minute hand
    g.line([(cx, cy), (cx + R * 0.72 * math.cos(ang_m), cy + R * 0.72 * math.sin(ang_m))],
           fill=ink + (245,), width=max(3, int(D * 0.024)))
    # Accent second hand
    g.line([(cx - R * 0.14 * math.cos(ang_s), cy - R * 0.14 * math.sin(ang_s)),
            (cx + R * 0.78 * math.cos(ang_s), cy + R * 0.78 * math.sin(ang_s))],
           fill=acc + (240,), width=max(2, int(D * 0.012)))
    # Center pin
    pr = max(4, int(D * 0.035))
    g.ellipse([cx - pr, cy - pr, cx + pr, cy + pr], fill=acc + (255,), outline=ink + (255,), width=max(2, int(D * 0.01)))

    dial = im.resize((sz, sz), Image.LANCZOS)
    if label:
        lbl_role = _num_font_role(str(label), default="mono")
        t_lbl = trim(text_block(str(label), lbl_role, max(12, int(sz * 0.14)), ink, int(sz * 1.4), max_lines=1, upper=True, tracking=0.06)[0])
        gap = max(6, int(sz * 0.08))
        out_w = max(sz, t_lbl.width + 8)
        out_h = sz + gap + t_lbl.height
        out = Image.new("RGBA", (out_w, out_h), (0, 0, 0, 0))
        out.alpha_composite(dial, ((out_w - sz) // 2, 0))
        out.alpha_composite(t_lbl, ((out_w - t_lbl.width) // 2, sz + gap))
        return shadow(out, blur=int(12 * S), dy=int(5 * S), alpha=0.22 if dark else 0.16)
    return shadow(dial, blur=int(12 * S), dy=int(5 * S), alpha=0.22 if dark else 0.16)


def pie_wedge(pct, label, progress, look, S, size, color=None):
    """2x supersampled animated circular sector chart with crisp divider & optional label."""
    sz = max(64, int(round(size)))
    K = 2
    D = sz * K
    look = look or {}
    dark = _is_dark_look(look, default_dark=True)
    ink = (244, 246, 250) if dark else (22, 24, 30)
    track_col = (44, 50, 66, 220) if dark else (216, 210, 198, 240)
    acc = _rgb_tuple(color) or _rgb_tuple(look.get("accent")) or (205, 42, 48)

    im = Image.new("RGBA", (D, D), (0, 0, 0, 0))
    g = ImageDraw.Draw(im)
    pad = int(D * 0.06)
    box = [pad, pad, D - pad, D - pad]
    g.ellipse(box, fill=track_col)

    frac = _norm_pct(pct) * ease_out_cubic(clamp(progress))
    sweep_deg = 360.0 * clamp(frac, 0.0, 1.0)
    if sweep_deg > 0.5:
        g.pieslice(box, start=-90.0, end=-90.0 + sweep_deg, fill=acc + (255,))
        # Crisp white divider along sector borders
        cx, cy = D * 0.5, D * 0.5
        R = (D - pad * 2) * 0.5
        lw = max(2, int(D * 0.014))
        for deg in (-90.0, -90.0 + sweep_deg):
            th = math.radians(deg)
            g.line([(cx, cy), (cx + R * math.cos(th), cy + R * math.sin(th))], fill=(255, 255, 255, 220), width=lw)

    im = _grain(im, f"pie|{pct}|{label}", amp=3)
    chart = im.resize((sz, sz), Image.LANCZOS)

    pct_txt = f"{int(round(_norm_pct(pct) * 100 * ease_out_cubic(clamp(progress))))}%"
    cap_txt = f"{pct_txt}  {label}" if label else pct_txt
    t_cap = trim(text_block(cap_txt, "headline", max(13, int(sz * 0.14)), ink, int(sz * 1.6), max_lines=1, align="center")[0])
    gap = max(6, int(sz * 0.08))
    out_w = max(sz, t_cap.width + 8)
    out_h = sz + gap + t_cap.height
    out = Image.new("RGBA", (out_w, out_h), (0, 0, 0, 0))
    out.alpha_composite(chart, ((out_w - sz) // 2, 0))
    out.alpha_composite(t_cap, ((out_w - t_cap.width) // 2, sz + gap))
    return shadow(out, blur=int(12 * S), dy=int(5 * S), alpha=0.22)


def cross_slash(w, h, progress, color, S):
    """2x supersampled two-stroke animated red/accent 'X' slash."""
    W, H = max(24, int(round(w))), max(24, int(round(h)))
    K = 2
    W2, H2 = W * K, H * K
    col = tuple((color or (215, 38, 48))[:3])
    p = clamp(float(progress))
    im = Image.new("RGBA", (W2, H2), (0, 0, 0, 0))
    if p <= 0.002:
        return Image.new("RGBA", (W, H), (0, 0, 0, 0))

    g = ImageDraw.Draw(im)
    lw = max(6, int(round(min(W2, H2) * 0.095)))
    pad = max(lw, int(round(min(W2, H2) * 0.12)))

    def _draw_stroke(a, b, frac, bend):
        if frac <= 0.005:
            return
        n = 32
        mx = (a[0] + b[0]) * 0.5 + bend * min(W2, H2)
        my = (a[1] + b[1]) * 0.5 - bend * min(W2, H2)
        pts = [
            ((1 - t) ** 2 * a[0] + 2 * (1 - t) * t * mx + t * t * b[0],
             (1 - t) ** 2 * a[1] + 2 * (1 - t) * t * my + t * t * b[1])
            for t in (i / float(n) for i in range(n + 1))
        ]
        k = max(2, int(round(len(pts) * ease_out_cubic(clamp(frac)))))
        seg = pts[:k]
        g.line(seg, fill=col + (248,), width=lw, joint="curve")
        r_cap = lw * 0.5
        for px, py in (seg[0], seg[-1]):
            g.ellipse([px - r_cap, py - r_cap, px + r_cap, py + r_cap], fill=col + (248,))

    # Stroke 1: top-left -> bottom-right (p: 0.0 -> 0.52)
    _draw_stroke((pad, pad), (W2 - pad, H2 - pad), clamp(p / 0.52), bend=0.04)
    # Stroke 2: top-right -> bottom-left (p: 0.44 -> 1.0)
    if p > 0.44:
        _draw_stroke((W2 - pad, pad), (pad, H2 - pad), clamp((p - 0.44) / 0.56), bend=-0.04)

    return im.resize((W, H), Image.LANCZOS)


def comic_burst_sprite(text, look, size, S):
    """2x supersampled extruded 3D pop-art impact badge on a spiky comic starburst with vinyl rim."""
    look = look or {}
    role = "impact" if "impact" in styles.FONT_FILES else "display"
    acc = tuple(look.get("accent", (225, 42, 54))[:3])
    face = (255, 224, 36)

    t, _ = text_block(str(text), role, size * 1.15, face, max(120, int(size * 10)), max_lines=2, align="center",
                      upper=True, stroke=max(3, int(size * 0.09)), stroke_color=(20, 16, 22))
    t = trim(t)

    # 3D extruded lettering
    depth = max(4, int(round(size * 0.12)))
    tw_e, th_e = t.width + depth + 4, t.height + depth + 4
    txt_3d = Image.new("RGBA", (tw_e, th_e), (0, 0, 0, 0))
    ext = Image.new("RGBA", t.size, (20, 16, 22, 0))
    ext.putalpha(t.getchannel("A"))
    for st in range(depth, 0, -1):
        txt_3d.alpha_composite(ext, (st, st))
    txt_3d.alpha_composite(t, (0, 0))

    # Spiky 2x supersampled comic burst behind text
    bw = int(max(txt_3d.width * 1.55, size * 3.0))
    bh = int(max(txt_3d.height * 1.95, size * 2.2))
    K = 2
    W2, H2 = bw * K, bh * K
    burst = Image.new("RGBA", (W2, H2), (0, 0, 0, 0))
    g = ImageDraw.Draw(burst)
    cx, cy = W2 * 0.5, H2 * 0.5
    rng = np.random.default_rng(zlib.crc32(f"burst|{text}".encode("utf-8")))
    n_pts = 28
    outer_pts, inner_pts = [], []
    for i in range(n_pts):
        th = 2.0 * math.pi * i / n_pts
        spike = (i % 2 == 0)
        jit = float(rng.uniform(0.90, 1.08)) if spike else float(rng.uniform(0.94, 1.04))
        rx = W2 * (0.47 if spike else 0.33) * jit
        ry = H2 * (0.47 if spike else 0.32) * jit
        outer_pts.append((cx + rx * math.cos(th), cy + ry * math.sin(th)))
        inner_pts.append((cx + rx * 0.82 * math.cos(th), cy + ry * 0.82 * math.sin(th)))
    g.polygon(outer_pts, fill=acc + (255,), outline=(20, 16, 22, 255))
    g.line(outer_pts + [outer_pts[0]], fill=(20, 16, 22, 255), width=max(4, int(5 * S * K)), joint="curve")
    g.polygon(inner_pts, fill=(255, 118, 42, 245))

    comp = burst.resize((bw, bh), Image.LANCZOS)
    comp.alpha_composite(txt_3d, ((bw - txt_3d.width) // 2, (bh - txt_3d.height) // 2))
    comp = comp.rotate(-4.5, expand=True, resample=Image.BICUBIC)
    return frame_sticker(trim(comp), S, color=(255, 255, 255))


# ====================================================================== mature finance & psychology widgets (2x SS)
def odometer_counter(value, prefix="", suffix="", decimals=0, look=None, size=96, S=1.0, ink=None, accent=None):
    """2x supersampled luxury brushed-metal / glass mechanical digit drum counter.
    Precision watch / Bloomberg ticker reels with vertical metallic drum curvature shading,
    top 35% sapphire specular reflection band, recessed dark bevel seams, gold/emerald rim
    highlight, soft ambient glow, exact fractional rolling mechanics & full cap-height ₹/$ /%."""
    look = look or {}
    dark = _is_dark_look(look, default_dark=True)
    K = 2
    sz2 = max(28, int(round(float(size) * K)))
    S2 = float(S) * K

    if dark:
        h_top = np.array((32.0, 41.0, 58.0), dtype=np.float32)
        h_mid = np.array((15.0, 20.0, 32.0), dtype=np.float32)
        h_bot = np.array((8.0, 12.0, 20.0), dtype=np.float32)
        cell_top = np.array((7.0, 10.0, 17.0), dtype=np.float32)
        cell_mid = np.array((30.0, 41.0, 61.0), dtype=np.float32)
        cell_bot = np.array((6.0, 9.0, 15.0), dtype=np.float32)
        cell_border = (255, 255, 255, 52)
        cell_spec = (255, 255, 255, 118)
        split_col = (0, 0, 0, 96)
        split_hi = (255, 255, 255, 22)
        dig_ink = _rgb_tuple(ink) or (248, 250, 255)
        raw_acc = _rgb_tuple(accent) or _rgb_tuple(look.get("accent2")) or _rgb_tuple(look.get("accent")) or (212, 175, 55)
        acc_col = _lift_on_dark(raw_acc, min_luma=145.0, fallback=(245, 196, 64), bg=(10, 14, 22))
        sep_ink = (176, 190, 212)
    else:
        h_top = np.array((252.0, 248.0, 240.0), dtype=np.float32)
        h_mid = np.array((238.0, 231.0, 218.0), dtype=np.float32)
        h_bot = np.array((220.0, 212.0, 198.0), dtype=np.float32)
        cell_top = np.array((210.0, 203.0, 190.0), dtype=np.float32)
        cell_mid = np.array((255.0, 254.0, 250.0), dtype=np.float32)
        cell_bot = np.array((204.0, 197.0, 184.0), dtype=np.float32)
        cell_border = (52, 48, 42, 82)
        cell_spec = (255, 255, 255, 245)
        split_col = (34, 30, 26, 42)
        split_hi = (255, 255, 255, 110)
        dig_ink = _rgb_tuple(ink) or (18, 21, 28)
        raw_acc = _rgb_tuple(accent) or _rgb_tuple(look.get("accent")) or (21, 128, 61)
        acc_col = _ensure_contrast(raw_acc, (240, 234, 222), min_ratio=4.6)
        sep_ink = (66, 72, 84)

    val_f = float(value)
    neg = val_f < 0.0
    av = abs(val_f)
    dec = max(0, int(decimals))
    scale10 = 10 ** dec
    scaled = av * scale10
    base_int = int(math.floor(scaled + 1e-9))
    frac = clamp(scaled - base_int, 0.0, 1.0)

    if dec > 0:
        int_part = base_int // scale10
        dec_part = base_int % scale10
        num_str = f"{int_part:,}.{dec_part:0{dec}d}"
    else:
        num_str = f"{base_int:,}"

    # Assign digit place index k (0 = least significant digit) right-to-left
    tokens = []
    k_pos = 0
    for ch in reversed(num_str):
        if ch.isdigit():
            d_cur = (base_int // (10 ** k_pos)) % 10
            d_nxt = ((base_int + 1) // (10 ** k_pos)) % 10
            if k_pos == 0:
                roll = frac
            elif d_cur != d_nxt:
                roll = ease_in_out(clamp((frac - 0.70) / 0.30))
            else:
                roll = 0.0
            tokens.append(("dig", d_cur, d_nxt, roll))
            k_pos += 1
        else:
            tokens.append(("sep", ch, 0, 0.0))
    tokens.reverse()

    f_dig = font("label", sz2, "0123456789")
    pref_str = sanitize_scene_text(("-" if neg else "") + str(prefix or ""))
    suf_str = sanitize_scene_text(str(suffix or ""))

    # Measure uniform digit reel cell dimensions
    max_dw = max(f_dig.getlength(str(d)) for d in range(10))
    cell_w = int(round(max(max_dw * 1.44, sz2 * 0.80)))
    cell_h = int(round(sz2 * 1.34))
    cell_r = max(6, int(round(sz2 * 0.14)))
    gap_c = max(4, int(round(sz2 * 0.088)))

    # Pre-build brushed cylindrical metallic drum tile (cell_w x cell_h)
    ys = np.linspace(0.0, 1.0, cell_h, dtype=np.float32)[:, None]
    xs_c = np.linspace(0.0, 1.0, cell_w, dtype=np.float32)[None, :]
    # Realistic cosine cylindrical drum lighting (crown slightly above midline at y=0.44)
    cyl_curve = np.maximum(0.0, np.cos(np.clip((ys - 0.46) / 0.54, -1.0, 1.0) * (math.pi * 0.5))) ** 1.35
    drum_rgb = np.where(
        ys[..., None] <= 0.46,
        cell_top * (1.0 - cyl_curve[..., None]) + cell_mid * cyl_curve[..., None],
        cell_bot * (1.0 - cyl_curve[..., None]) + cell_mid * cyl_curve[..., None],
    )
    # Fine horizontal brushed-metal micro-grain
    rng_b = np.random.default_rng(77)
    brush_c = rng_b.normal(0.0, 2.6 if dark else 1.8, (cell_h, 1, 1)).astype(np.float32)
    drum_rgb = np.repeat(drum_rgb + brush_c, cell_w, axis=1)
    # Subtle side-wall vignette inside each aperture
    side_v = (1.0 - 0.14 * (np.abs(xs_c - 0.5) * 2.0) ** 3.0)[..., None]
    drum_rgb = drum_rgb * side_v
    cell_mask = rounded(cell_w, cell_h, cell_r, (255, 255, 255, 255)).getchannel("A")
    cm_cell = np.asarray(cell_mask)
    drum_base = Image.fromarray(np.clip(drum_rgb, 0, 255).astype(np.uint8)).convert("RGBA")
    drum_base.putalpha(cell_mask)

    # Deep recessed top/bottom bevel shadow overlay (applied over scrolling digits)
    top_bev = np.clip((0.18 - ys) / 0.18, 0.0, 1.0) ** 1.75
    bot_bev = np.clip((ys - 0.80) / 0.20, 0.0, 1.0) ** 1.65
    cyl_shade = np.maximum(top_bev, bot_bev)
    # Subtle recessed left/right aperture bevel shadow
    side_sh = np.clip((np.abs(xs_c - 0.5) * 2.0 - 0.84) / 0.16, 0.0, 1.0) ** 1.5 * 0.45
    comb_sh = np.clip(cyl_shade + side_sh, 0.0, 1.0)
    cyl_a = comb_sh * (168.0 if dark else 82.0)
    cyl_im = Image.new("RGBA", (cell_w, cell_h), (4, 6, 12, 0) if dark else (44, 38, 30, 0))
    cyl_im.putalpha(Image.fromarray(np.minimum(cm_cell, np.clip(cyl_a, 0, 255).astype(np.uint8))))

    # Bright sapphire-glass specular reflection band across top 35% of each digit window
    glass_band = np.where(ys <= 0.35, (np.maximum(0.0, 1.0 - ys / 0.35) ** 0.72) * 0.65 + 0.35, 0.0).astype(np.float32)
    # Crisp delicate glass edge line right at y = 35%
    cut_y = int(round(cell_h * 0.35))
    glass_a = np.repeat(glass_band * (44.0 if dark else 112.0), cell_w, axis=1)
    if 0 <= cut_y < cell_h:
        glass_a[cut_y, :] = np.maximum(glass_a[cut_y, :], 38.0 if dark else 92.0)
    glass_im = Image.new("RGBA", (cell_w, cell_h), (255, 255, 255, 0))
    glass_im.putalpha(Image.fromarray(np.minimum(cm_cell, np.clip(glass_a, 0, 255).astype(np.uint8))))

    def _render_cell(d_cur, d_nxt, roll):
        c_im = drum_base.copy()
        txt_layer = Image.new("RGBA", (cell_w, cell_h), (0, 0, 0, 0))
        td = ImageDraw.Draw(txt_layer)
        cx_c, cy_c = cell_w * 0.5, cell_h * 0.52
        y_cur = cy_c - roll * cell_h
        sh_off = max(1.0, 1.5 * S2)
        if dark:
            td.text((cx_c, y_cur + sh_off), str(d_cur), font=f_dig, fill=(0, 0, 0, 150), anchor="mm")
        td.text((cx_c, y_cur), str(d_cur), font=f_dig, fill=dig_ink + (255,), anchor="mm")
        if roll > 1e-4:
            y_nxt = cy_c + (1.0 - roll) * cell_h
            if dark:
                td.text((cx_c, y_nxt + sh_off), str(d_nxt), font=f_dig, fill=(0, 0, 0, 150), anchor="mm")
            td.text((cx_c, y_nxt), str(d_nxt), font=f_dig, fill=dig_ink + (255,), anchor="mm")
        # Clip scrolling digits cleanly to the rounded cell interior
        ta = np.minimum(np.asarray(txt_layer.getchannel("A")), cm_cell)
        txt_layer.putalpha(Image.fromarray(ta))
        c_im.alpha_composite(txt_layer)
        # Apply deep recessed bevel shadows + sapphire top 35% glass sheen
        c_im.alpha_composite(cyl_im)
        c_im.alpha_composite(glass_im)

        cd = ImageDraw.Draw(c_im, "RGBA")
        # Precision midline split seam + subtle lower highlight
        mid_y = cell_h // 2
        cd.line([(cell_r // 2, mid_y), (cell_w - cell_r // 2, mid_y)], fill=split_col, width=max(1, int(round(1.5 * S2))))
        cd.line([(cell_r // 2, mid_y + max(1, int(round(1.4 * S2)))), (cell_w - cell_r // 2, mid_y + max(1, int(round(1.4 * S2))))], fill=split_hi, width=1)
        # Crisp recessed dark top/bottom bevel seams + outer metallic bezel
        cd.line([(cell_r, 1), (cell_w - cell_r, 1)], fill=(0, 0, 0, 130 if dark else 65), width=max(1, int(round(1.4 * S2))))
        cd.line([(cell_r, cell_h - 2), (cell_w - cell_r, cell_h - 2)], fill=(0, 0, 0, 140 if dark else 75), width=max(1, int(round(1.4 * S2))))
        cd.rounded_rectangle([0, 0, cell_w - 1, cell_h - 1], cell_r, outline=cell_border, width=max(2, int(round(1.6 * S2))))
        cd.line([(cell_r, 3), (cell_w - cell_r, 3)], fill=cell_spec, width=max(1, int(round(1.3 * S2))))
        return c_im

    # Assemble horizontal parts list: (kind, sprite, trailing_gap)
    parts = []
    if pref_str:
        p_sp, _ = text_block(pref_str, "label", int(round(sz2 * 0.88)), acc_col, int(sz2 * 6), max_lines=1)
        p_sp = trim(p_sp)
        parts.append(("aff", p_sp, int(round(sz2 * 0.16))))
    for kind, a, b, roll in tokens:
        if kind == "dig":
            parts.append(("cell", _render_cell(a, b, roll), gap_c))
        else:
            s_sp, _ = text_block(a, "label", int(round(sz2 * 0.84)), sep_ink, int(sz2 * 2), max_lines=1)
            s_sp = trim(s_sp)
            parts.append(("sep", s_sp, gap_c))
    if suf_str:
        sf_sp, _ = text_block(suf_str, "label", int(round(sz2 * 0.84)), acc_col, int(sz2 * 6), max_lines=1)
        sf_sp = trim(sf_sp)
        parts.append(("aff", sf_sp, int(round(sz2 * 0.16))))

    pad_x = int(round(sz2 * 0.30))
    pad_y = int(round(sz2 * 0.22))
    box_w = pad_x * 2
    for idx_p, (pk, sp_i, sp_gap) in enumerate(parts):
        box_w += sp_i.width + (sp_gap if idx_p < len(parts) - 1 else 0)
    box_h = cell_h + pad_y * 2
    h_rad = max(10, int(round(sz2 * 0.22)))

    # Brushed-metal luxury housing with vertical gradient + subtle horizontal micro-grain
    hy = np.linspace(0.0, 1.0, box_h, dtype=np.float32)[:, None]
    u1 = np.clip(hy / 0.45, 0.0, 1.0)[..., None]
    u2 = np.clip((hy - 0.45) / 0.55, 0.0, 1.0)[..., None]
    h_rgb = np.where(hy[..., None] <= 0.45, h_top * (1.0 - u1) + h_mid * u1, h_mid * (1.0 - u2) + h_bot * u2)
    h_brush = np.random.default_rng(109).normal(0.0, 2.4 if dark else 1.8, (box_h, 1, 1)).astype(np.float32)
    h_rgb = np.repeat(h_rgb + h_brush, box_w, axis=1)
    h_mask = rounded(box_w, box_h, h_rad, (255, 255, 255, 255)).getchannel("A")
    hm_arr = np.asarray(h_mask, dtype=np.float32) / 255.0
    h_alpha = (242.0 if dark else 246.0) * hm_arr
    housing = Image.fromarray(np.dstack([np.clip(h_rgb, 0, 255).astype(np.uint8), np.clip(h_alpha, 0, 255).astype(np.uint8)]))

    # Subtle golden/emerald rim highlight along outer frame (brighter specular crown at top)
    bw_h = max(2, int(round(2.2 * S2)))
    if box_w > bw_h * 4 and box_h > bw_h * 4:
        in_m = rounded(box_w - bw_h * 2, box_h - bw_h * 2, max(2, h_rad - bw_h), (255, 255, 255, 255)).getchannel("A")
        in_full = Image.new("L", (box_w, box_h), 0)
        in_full.paste(in_m, (bw_h, bw_h))
        rim_m = np.clip(hm_arr - np.asarray(in_full, dtype=np.float32) / 255.0, 0.0, 1.0)
        rim_hi = np.array(_mix_rgb(acc_col, (255, 252, 236), 0.52), dtype=np.float32)
        rim_lo = np.array(_mix_rgb(acc_col, (90, 100, 120) if dark else (80, 74, 62), 0.45), dtype=np.float32)
        rim_rgb = np.repeat(rim_hi * (1.0 - hy[..., None]) + rim_lo * hy[..., None], box_w, axis=1)
        rim_a = ((215.0 if dark else 175.0) * np.exp(-hy * 2.4) + (92.0 if dark else 74.0)) * rim_m
        housing.alpha_composite(Image.fromarray(np.dstack([np.clip(rim_rgb, 0, 255).astype(np.uint8), np.clip(rim_a, 0, 255).astype(np.uint8)])))

    # Top luminous accent bar + internal refracted bevel glow
    bar_x0 = pad_x
    bar_x1 = min(box_w - pad_x, pad_x + int(sz2 * 1.35))
    bar_h = max(4, int(round(4.0 * S2)))
    tb_glow = Image.new("RGBA", (box_w, box_h), (0, 0, 0, 0))
    ImageDraw.Draw(tb_glow).rounded_rectangle([bar_x0 - int(4 * S2), 0, bar_x1 + int(4 * S2), bar_h + int(6 * S2)], int(4 * S2), fill=acc_col + (180 if dark else 105,))
    tb_glow = tb_glow.filter(ImageFilter.GaussianBlur(max(2.0, 5.5 * S2)))
    tb_glow.putalpha(Image.fromarray(np.minimum(np.asarray(tb_glow.getchannel("A")), np.asarray(h_mask))))
    housing.alpha_composite(tb_glow)
    hd = ImageDraw.Draw(housing, "RGBA")
    hd.rounded_rectangle([bar_x0, 0, bar_x1, bar_h], max(2, bar_h // 2), fill=acc_col + (250,))
    hd.line([(bar_x0 + int(6 * S2), max(1, bar_h // 2)), (bar_x1 - int(6 * S2), max(1, bar_h // 2))], fill=_mix_rgb(acc_col, (255, 255, 250), 0.72) + (225,), width=max(1, int(round(1.3 * S2))))

    # Composite digits, separators & glowing currency/unit affixes inside housing
    cx_cur = pad_x
    for idx_p, (pk, sp_i, sp_gap) in enumerate(parts):
        if pk == "sep":
            py = pad_y + cell_h - sp_i.height - int(round(cell_h * 0.14))
        else:
            py = (box_h - sp_i.height) // 2
        if pk == "aff" and dark:
            # Subtle backlit watch-lume glow behind ₹ / $ / %
            ag = Image.new("RGBA", (box_w, box_h), acc_col + (0,))
            aa = Image.new("L", (box_w, box_h), 0)
            aa.paste(sp_i.getchannel("A"), (int(cx_cur), int(py)))
            ag.putalpha(Image.fromarray(np.minimum(np.asarray(h_mask), np.clip(np.asarray(aa.filter(ImageFilter.GaussianBlur(max(2.0, 4.2 * S2))), dtype=np.float32) * 0.65, 0, 255).astype(np.uint8))))
            housing.alpha_composite(ag)
        housing.alpha_composite(sp_i, (int(cx_cur), int(py)))
        cx_cur += sp_i.width + (sp_gap if idx_p < len(parts) - 1 else 0)

    # Soft ambient luminous aura around the entire counter housing (zero edge clipping)
    g_blur = max(4.0, sz2 * 0.12)
    g_pad = int(math.ceil(g_blur * 3.1)) + 2
    total_w, total_h = box_w + g_pad * 2, box_h + g_pad * 2
    canvas = Image.new("RGBA", (total_w, total_h), (0, 0, 0, 0))
    aura = Image.new("RGBA", (total_w, total_h), (0, 0, 0, 0))
    ImageDraw.Draw(aura).rounded_rectangle([g_pad, g_pad, g_pad + box_w - 1, g_pad + box_h - 1], h_rad, fill=acc_col + (96 if dark else 42,))
    aura = aura.filter(ImageFilter.GaussianBlur(g_blur))
    canvas.alpha_composite(aura)
    canvas.alpha_composite(housing, (g_pad, g_pad))

    out = canvas.resize((max(2, total_w // K), max(2, total_h // K)), Image.LANCZOS)
    return shadow(out, blur=int(12 * S), dy=int(6 * S), alpha=0.28 if dark else 0.16)


def bar_chart(bars, progress, look, w, h, S=1.0, title="", prefix="", suffix="", orientation="horizontal"):
    """2x supersampled luminous executive motion-graphic bar chart on frosted translucent glass
    panel: horizontal/vertical metallic gradient bars, glowing hot-tip leading caps, soft accent
    bloom glow, and right-aligned live ticking numerals in full cap-height 'label' font."""
    W, H = max(160, int(round(w))), max(110, int(round(h)))
    K = 2
    W2, H2 = W * K, H * K
    S2 = float(S) * K
    look = look or {}
    dark = _is_dark_look(look, default_dark=True)

    panel_rgb = None
    if dark:
        raw_p = _rgb_tuple(look.get("panel"))
        panel_rgb = raw_p if (raw_p is not None and sum(raw_p) < 384) else (14, 21, 34)
        ink = (246, 249, 255)
        muted = (162, 176, 198)
        track_c = (255, 255, 255, 20)
        track_b = (255, 255, 255, 26)
        grid_c = (255, 255, 255, 16)
        acc_hi = _rgb_tuple(look.get("accent")) or (34, 197, 94)
        acc_danger = (239, 68, 68)
        acc_neutral = (96, 138, 196)
        top_bar_c = _rgb_tuple(look.get("accent2")) or acc_hi
        card_ref_bg = (14, 21, 34)
    else:
        ink = (20, 23, 30)
        muted = (74, 80, 92)
        track_c = (32, 30, 26, 20)
        track_b = (32, 30, 26, 28)
        grid_c = (32, 30, 26, 18)
        acc_hi = _ensure_contrast(_rgb_tuple(look.get("accent")) or (21, 128, 61), (251, 248, 242), min_ratio=3.8)
        acc_danger = (198, 40, 44)
        acc_neutral = (94, 114, 142)
        top_bar_c = acc_hi
        card_ref_bg = (251, 248, 242)

    rad = int(20 * S2)
    im, card_mask = _glass_panel(W2, H2, rad, dark, top_bar_c, S2, panel_rgb=panel_rgb, corner_ticks=True)
    cm_np = np.asarray(card_mask)
    g = ImageDraw.Draw(im, "RGBA")
    pad_x = int(max(26 * S2, W2 * 0.06))
    pad_y = int(max(24 * S2, H2 * 0.075))

    norm = []
    for item in (bars or []):
        if isinstance(item, dict):
            lbl = str(item.get("label", item.get("name", "")))
            val = float(item.get("val", item.get("value", 0.0)))
            raw_col = _rgb_tuple(item.get("color"))
            if raw_col is None:
                if item.get("danger"):
                    col = acc_danger
                elif item.get("accent"):
                    col = acc_hi
                else:
                    col = acc_neutral
            else:
                col = raw_col
                if (not dark) and _luma255(col) > 192.0:
                    col = tuple(max(0, int(round(c * 0.76))) for c in col)
            b_pre = str(item.get("prefix", prefix))
            b_suf = str(item.get("suffix", suffix))
            is_hi = bool(item.get("accent") or item.get("danger") or (raw_col is not None))
            norm.append((lbl, val, col, b_pre, b_suf, is_hi))
        elif isinstance(item, (tuple, list)) and len(item) >= 2:
            norm.append((str(item[0]), float(item[1]), acc_neutral, prefix, suffix, False))

    if not norm:
        return shadow(im.resize((W, H), Image.LANCZOS), blur=int(14 * S), dy=int(6 * S), alpha=0.26 if dark else 0.16)

    top_y = pad_y
    if title:
        t_role = _num_font_role(title, default="headline")
        dot_r = max(4, int(round(4.6 * S2)))
        t_sp, _ = text_block(str(title), t_role, max(14, int(22 * S2)), ink if dark else muted, W2 - pad_x * 2 - dot_r * 4, max_lines=1, upper=True, tracking=0.07)
        t_sp = trim(t_sp)
        dcx = pad_x + dot_r
        dcy = top_y + t_sp.height // 2
        dg = Image.new("RGBA", (W2, H2), (0, 0, 0, 0))
        ImageDraw.Draw(dg).ellipse([dcx - dot_r * 2.4, dcy - dot_r * 2.4, dcx + dot_r * 2.4, dcy + dot_r * 2.4], fill=top_bar_c + (155 if dark else 95,))
        im.alpha_composite(dg.filter(ImageFilter.GaussianBlur(max(2.0, 3.2 * S2))))
        g.ellipse([dcx - dot_r, dcy - dot_r, dcx + dot_r, dcy + dot_r], fill=top_bar_c + (255,))
        g.ellipse([dcx - dot_r * 0.42, dcy - dot_r * 0.42, dcx + dot_r * 0.42, dcy + dot_r * 0.42], fill=(255, 255, 252, 235))
        im.alpha_composite(t_sp, (pad_x + dot_r * 2 + int(10 * S2), top_y))
        top_y += t_sp.height + int(18 * S2)

    max_v = max(1e-5, max(abs(x[1]) for x in norm))
    any_explicit_hi = any(x[5] for x in norm)
    n = len(norm)
    p_glob = clamp(float(progress))
    inner_w = max(80, W2 - pad_x * 2)
    inner_h = max(60, H2 - top_y - pad_y)

    if str(orientation or "horizontal").lower() == "vertical":
        # Executive luminous vertical column comparison chart
        lbl_h = int(max(26 * S2, inner_h * 0.16))
        val_h = int(max(24 * S2, inner_h * 0.14))
        plot_top = top_y + val_h
        plot_bot = H2 - pad_y - lbl_h
        plot_h = max(30, plot_bot - plot_top)
        for k in range(3):
            gy = int(round(plot_bot - (k / 2.0) * plot_h))
            g.line([(pad_x, gy), (W2 - pad_x, gy)], fill=grid_c, width=max(1, int(1.2 * S2)))

        col_slot = inner_w / float(n)
        bar_w = int(clamp(col_slot * 0.54, 18 * S2, 108 * S2))
        cap_r = max(4, min(bar_w // 4, int(10 * S2)))
        for i, (lbl, val, col, b_pre, b_suf, is_hi) in enumerate(norm):
            t0 = i * (0.28 / max(1, n))
            pi = ease_out_cubic(clamp((p_glob - t0) / max(0.30, 1.0 - t0)))
            cur_v = val * pi
            frac = clamp(abs(cur_v) / max_v, 0.0, 1.0)
            cx = int(round(pad_x + (i + 0.5) * col_slot))
            bh = int(round(plot_h * frac))
            bx0, bx1 = cx - bar_w // 2, cx + bar_w // 2
            g.rounded_rectangle([bx0, plot_top, bx1, plot_bot], cap_r, fill=track_c, outline=track_b, width=max(1, int(1.1 * S2)))
            hero_glow = is_hi or ((not any_explicit_hi) and abs(val) >= max_v * 0.999)
            if bh >= 6:
                by0 = plot_bot - bh
                # Soft bloom glow around vertical bar
                bg_l = Image.new("RGBA", (W2, H2), (0, 0, 0, 0))
                ga_v = (128 if hero_glow else 58) if dark else (62 if hero_glow else 26)
                ImageDraw.Draw(bg_l).rounded_rectangle([bx0 - int(2 * S2), by0 - int(2 * S2), bx1 + int(2 * S2), plot_bot], cap_r, fill=col + (ga_v,))
                bg_l = bg_l.filter(ImageFilter.GaussianBlur(max(2.0, 6.0 * S2)))
                bg_l.putalpha(Image.fromarray(np.minimum(np.asarray(bg_l.getchannel("A")), cm_np)))
                im.alpha_composite(bg_l)

                # Vertical metallic gradient fill + integrated glowing hot-tip cap
                bar_sp = _metallic_rect_grad(bx1 - bx0, bh, cap_r, col, dark=dark, horizontal=False)
                bw_v = bx1 - bx0
                tip_h = max(3, min(bh // 3, int(round(4.0 * S2))))
                hot_c = _mix_rgb(col, (255, 255, 252), 0.80)
                tip_ov = Image.new("RGBA", (bw_v, bh), (0, 0, 0, 0))
                ImageDraw.Draw(tip_ov).rounded_rectangle([max(2, int(2 * S2)), 1, bw_v - max(2, int(2 * S2)), 1 + tip_h], max(2, tip_h // 2), fill=hot_c + (235,))
                tip_ov.putalpha(Image.fromarray(np.minimum(np.asarray(tip_ov.getchannel("A")), np.asarray(bar_sp.getchannel("A")))))
                bar_sp.alpha_composite(tip_ov)
                im.alpha_composite(bar_sp, (bx0, by0))
                fl_v = Image.new("RGBA", (W2, H2), (0, 0, 0, 0))
                ImageDraw.Draw(fl_v).ellipse([cx - bar_w * 0.48, by0 - bar_w * 0.16, cx + bar_w * 0.48, by0 + bar_w * 0.24], fill=_mix_rgb(col, (255, 255, 250), 0.38) + (125 if dark else 58,))
                fl_v = fl_v.filter(ImageFilter.GaussianBlur(max(2.0, 3.4 * S2)))
                fl_v.putalpha(Image.fromarray(np.minimum(np.asarray(fl_v.getchannel("A")), cm_np)))
                im.alpha_composite(fl_v)

            v_str = _fmt_num(cur_v, b_pre, b_suf)
            v_col = _ensure_contrast(col, card_ref_bg, min_ratio=4.6) if is_hi else ink
            v_sp = trim(text_block(v_str, "label", max(14, int(20 * S2)), v_col, int(col_slot * 0.94), max_lines=1, align="center")[0])
            im.alpha_composite(v_sp, (cx - v_sp.width // 2, max(top_y, plot_bot - bh - v_sp.height - int(8 * S2))))
            l_sp = trim(text_block(lbl, "label", max(13, int(18 * S2)), ink if is_hi else muted, int(col_slot * 0.94), max_lines=1, align="center")[0])
            im.alpha_composite(l_sp, (cx - l_sp.width // 2, plot_bot + int(10 * S2)))
    else:
        # Executive luminous horizontal comparison bars with right-aligned live ticking values
        for k in (1, 2):
            gx = int(round(pad_x + inner_w * (k * 0.5)))
            g.line([(gx, top_y), (gx, H2 - pad_y)], fill=grid_c, width=max(1, int(1.2 * S2)))

        row_step = inner_h / float(n)
        bar_h = int(clamp(row_step * 0.32, 16 * S2, 34 * S2))
        fs = int(clamp(row_step * 0.29, 18 * S2, 30 * S2))
        gap_b = max(8, int(round(row_step * 0.10)))

        # Pre-render labels/values in full cap-height "label" font for balanced distribution
        row_items = []
        for i, (lbl, val, col, b_pre, b_suf, is_hi) in enumerate(norm):
            t0 = i * (0.28 / max(1, n))
            pi = ease_out_cubic(clamp((p_glob - t0) / max(0.30, 1.0 - t0)))
            cur_v = val * pi
            frac = clamp(abs(cur_v) / max_v, 0.0, 1.0)
            hero_glow = is_hi or ((not any_explicit_hi) and abs(val) >= max_v * 0.999)
            l_col = ink if is_hi else ((218, 226, 240) if dark else muted)
            l_sp = trim(text_block(lbl, "label", fs, l_col, int(inner_w * 0.64), max_lines=1)[0])
            v_str = _fmt_num(cur_v, b_pre, b_suf)
            v_col = _ensure_contrast(col, card_ref_bg, min_ratio=4.8) if is_hi else ink
            v_sp = trim(text_block(v_str, "label", fs, v_col, int(inner_w * 0.36), max_lines=1, align="right")[0])
            head_h = max(l_sp.height, v_sp.height)
            row_items.append((l_sp, v_sp, head_h, frac, col, hero_glow))

        tot_rows_h = sum(r[2] + gap_b + bar_h for r in row_items)
        if n > 1:
            row_gap = max(int(10 * S2), int(round((inner_h - tot_rows_h) / float(n - 1))))
            start_y = top_y + max(0, (inner_h - (tot_rows_h + row_gap * (n - 1))) // 2)
        else:
            row_gap = 0
            start_y = top_y + max(0, (inner_h - tot_rows_h) // 2)

        ry = start_y
        for l_sp, v_sp, head_h, frac, col, hero_glow in row_items:
            im.alpha_composite(l_sp, (pad_x, ry + (head_h - l_sp.height) // 2))
            im.alpha_composite(v_sp, (W2 - pad_x - v_sp.width, ry + (head_h - v_sp.height) // 2))

            by0 = ry + head_h + gap_b
            by1 = min(H2 - pad_y, by0 + bar_h)
            bh_eff = max(8, by1 - by0)
            r_eff = bh_eff // 2
            # Inlaid recessed glass bar track
            g.rounded_rectangle([pad_x, by0, pad_x + inner_w, by1], r_eff, fill=track_c, outline=track_b, width=max(1, int(1.1 * S2)))
            fw = int(round(inner_w * frac))
            if fw >= bh_eff:
                # Soft bloom glow around accent/hero bars (gentle glow on neutral bars)
                bar_glow = Image.new("RGBA", (W2, H2), (0, 0, 0, 0))
                ga = (132 if hero_glow else 58) if dark else (66 if hero_glow else 24)
                ImageDraw.Draw(bar_glow).rounded_rectangle(
                    [pad_x - int(2 * S2), by0 - int(2 * S2), pad_x + fw + int(3 * S2), by1 + int(2 * S2)],
                    r_eff, fill=col + (ga,),
                )
                bar_glow = bar_glow.filter(ImageFilter.GaussianBlur(max(2.0, (6.2 if hero_glow else 4.0) * S2)))
                bar_glow.putalpha(Image.fromarray(np.minimum(np.asarray(bar_glow.getchannel("A")), cm_np)))
                im.alpha_composite(bar_glow)

                # Horizontal metallic gradient fill (deep left -> luminous right + cylindrical bevel)
                bar_sp = _metallic_rect_grad(fw, bh_eff, r_eff, col, dark=dark, horizontal=True)
                bar_mask_np = np.asarray(bar_sp.getchannel("A"))
                # Sleek integrated glowing hot-tip cap sculpted cleanly inside the leading rounded edge
                hot_ov = Image.new("RGBA", (fw, bh_eff), (0, 0, 0, 0))
                hod = ImageDraw.Draw(hot_ov)
                cap_w = max(3, int(round(3.6 * S2)))
                hot_c = _mix_rgb(col, (255, 255, 252), 0.82 if dark else 0.72)
                hod.rounded_rectangle([max(0, fw - cap_w - int(3 * S2)), 1, fw - 1, bh_eff - 2], max(2, r_eff - 1), fill=hot_c + (175 if dark else 150,))
                hod.rounded_rectangle([max(0, fw - max(2, int(round(2.4 * S2))) - 1), max(2, int(bh_eff * 0.16)), fw - 1, bh_eff - max(2, int(bh_eff * 0.16))], max(2, r_eff // 2), fill=(255, 255, 252, 235 if dark else 210))
                hot_ov = hot_ov.filter(ImageFilter.GaussianBlur(max(0.8, 1.2 * S2)))
                hot_ov.putalpha(Image.fromarray(np.minimum(np.asarray(hot_ov.getchannel("A")), bar_mask_np)))
                bar_sp.alpha_composite(hot_ov)
                # Subtle bright anodized edge rim on bar
                bd = ImageDraw.Draw(bar_sp, "RGBA")
                bd.rounded_rectangle([0, 0, fw - 1, bh_eff - 1], r_eff, outline=_mix_rgb(col, (255, 255, 252), 0.45) + (115 if dark else 85,), width=max(1, int(1.2 * S2)))
                im.alpha_composite(bar_sp, (pad_x, by0))

                # Compact color-matched radiant energy flare at leading tip (never bleeds into text above)
                tip_x = pad_x + fw - r_eff * 0.35
                tip_cy = (by0 + by1) * 0.5
                tip_flare = Image.new("RGBA", (W2, H2), (0, 0, 0, 0))
                fl_rx = max(5.0, bh_eff * 0.68)
                fl_ry = max(5.0, bh_eff * 0.58)
                ImageDraw.Draw(tip_flare).ellipse(
                    [tip_x - fl_rx, tip_cy - fl_ry, tip_x + fl_rx * 0.72, tip_cy + fl_ry],
                    fill=_mix_rgb(col, (255, 255, 252), 0.36) + (142 if dark else 58,),
                )
                tip_flare = tip_flare.filter(ImageFilter.GaussianBlur(max(2.0, 3.2 * S2)))
                tip_flare.putalpha(Image.fromarray(np.minimum(np.asarray(tip_flare.getchannel("A")), cm_np)))
                im.alpha_composite(tip_flare)
            elif fw > 2:
                g.ellipse([pad_x, by0, pad_x + bh_eff, by1], fill=col + (255,))
            ry += head_h + gap_b + bh_eff + row_gap

    out = im.resize((W, H), Image.LANCZOS)
    return shadow(out, blur=int(14 * S), dy=int(6 * S), alpha=0.28 if dark else 0.16)


def psychology_meter(label, pct, progress, look, w, h, S=1.0, low_label="FEAR", high_label="GREED"):
    """2x supersampled glowing cinema telemetry gauge: 180-deg emerald -> gold -> crimson
    segmented arc with soft outer bloom glow, precision radial instrument dial tick marks,
    faceted metallic tapered needle with glowing core hub & crisp oversized center readout."""
    W, H = max(160, int(round(w))), max(110, int(round(h)))
    K = 2
    W2, H2 = W * K, H * K
    S2 = float(S) * K
    look = look or {}
    dark = _is_dark_look(look, default_dark=True)

    if dark:
        ink = (250, 252, 255)
        muted = (164, 178, 200)
        hub_bg = (16, 23, 36)
        hub_rim = (196, 210, 232)
        ndl_lit = (252, 254, 255)
        ndl_shd = (160, 176, 202)
        tick_dim = (255, 255, 255, 58)
        inner_ring_c = (255, 255, 255, 36)
        c_lo = np.array((34.0, 197.0, 94.0), dtype=np.float32)    # emerald
        c_md = np.array((245.0, 183.0, 0.0), dtype=np.float32)    # bullion gold
        c_hi = np.array((239.0, 68.0, 68.0), dtype=np.float32)    # crimson
        dim_a = 0.24
    else:
        ink = (18, 21, 28)
        muted = (70, 76, 88)
        hub_bg = (255, 253, 248)
        hub_rim = (64, 72, 86)
        ndl_lit = (84, 96, 114)
        ndl_shd = (22, 26, 36)
        tick_dim = (62, 60, 54, 108)
        inner_ring_c = (48, 46, 40, 52)
        c_lo = np.array((18.0, 144.0, 68.0), dtype=np.float32)
        c_md = np.array((204.0, 138.0, 0.0), dtype=np.float32)
        c_hi = np.array((198, 38.0, 46.0), dtype=np.float32)
        dim_a = 0.26

    im = Image.new("RGBA", (W2, H2), (0, 0, 0, 0))
    cx = W2 * 0.50
    cy = H2 * 0.56
    R = min(W2 * 0.34, H2 * 0.41)
    thick = max(14.0, R * 0.21)
    r_in, r_out = R - thick * 0.5, R + thick * 0.5

    target_u = _norm_pct(pct)
    cur_u = clamp(target_u * manim_overshoot_pop(clamp(float(progress)), peak=1.04), 0.0, 1.0)

    def _u_color(uv):
        uv = clamp(float(uv), 0.0, 1.0)
        if uv <= 0.5:
            fa = uv / 0.5
            return tuple(int(round(c_lo[i] * (1.0 - fa) + c_md[i] * fa)) for i in range(3))
        fa = (uv - 0.5) / 0.5
        return tuple(int(round(c_md[i] * (1.0 - fa) + c_hi[i] * fa)) for i in range(3))

    # Vectorized 180-degree emerald -> gold -> crimson segmented arc
    yy, xx = np.mgrid[0:H2, 0:W2].astype(np.float32)
    dx, dy = xx - cx, cy - yy   # dy > 0 above horizon
    dist = np.hypot(dx, dy)
    ring_m = np.clip((r_out - dist) * 1.2 + 0.5, 0.0, 1.0) * np.clip((dist - r_in) * 1.2 + 0.5, 0.0, 1.0)
    upper_m = np.clip(dy + 1.0, 0.0, 1.0)
    # Angle normalized left (180 deg) -> 0.0 to right (0 deg) -> 1.0
    ang = np.arctan2(np.maximum(dy, 0.0), dx)
    u = np.clip(1.0 - ang / math.pi, 0.0, 1.0)

    # Subtle inner precision telemetry arc hairline
    r_inner_h = r_in - max(5.0, R * 0.068)
    inner_m = np.clip(1.0 - np.abs(dist - r_inner_h) / max(1.0, 1.3 * S2), 0.0, 1.0) * upper_m
    inner_im = Image.new("RGBA", (W2, H2), inner_ring_c[:3] + (0,))
    inner_im.putalpha(Image.fromarray(np.clip(inner_m * inner_ring_c[3], 0, 255).astype(np.uint8)))
    im.alpha_composite(inner_im)

    # Precision radial tick marks around gauge perimeter (41 instrument dial ticks)
    tick_l = Image.new("RGBA", (W2, H2), (0, 0, 0, 0))
    tick_glow = Image.new("RGBA", (W2, H2), (0, 0, 0, 0))
    td = ImageDraw.Draw(tick_l)
    tgd = ImageDraw.Draw(tick_glow)
    r_tk0 = r_out + max(4.0, R * 0.045)
    n_ticks = 40
    for ti in range(n_ticks + 1):
        ut = ti / float(n_ticks)
        th_t = math.pi * (1.0 - ut)
        is_maj = (ti % 8 == 0)
        is_med = (ti % 4 == 0)
        t_len = R * (0.115 if is_maj else (0.078 if is_med else 0.052))
        t_w = max(1, int(round(S2 * (2.4 if is_maj else (1.7 if is_med else 1.2)))))
        x0_t = cx + r_tk0 * math.cos(th_t)
        y0_t = cy - r_tk0 * math.sin(th_t)
        x1_t = cx + (r_tk0 + t_len) * math.cos(th_t)
        y1_t = cy - (r_tk0 + t_len) * math.sin(th_t)
        if ut <= cur_u + 0.008 and cur_u > 0.005:
            tc = _u_color(ut)
            td.line([(x0_t, y0_t), (x1_t, y1_t)], fill=tc + ((235 if is_maj else (180 if dark else 165)),), width=t_w)
            if is_maj and dark:
                tgd.line([(x0_t, y0_t), (x1_t, y1_t)], fill=tc + (135,), width=t_w + 3)
        else:
            td.line([(x0_t, y0_t), (x1_t, y1_t)], fill=tick_dim[:3] + (min(255, int(tick_dim[3] * (1.6 if is_maj else 1.0))),), width=t_w)
    if dark:
        im.alpha_composite(tick_glow.filter(ImageFilter.GaussianBlur(max(2.0, 3.5 * S2))))
    im.alpha_composite(tick_l)

    # 5 crisp segments with subtle 1.6% angular notches
    notch = np.ones_like(u)
    for split_u in (0.20, 0.40, 0.60, 0.80):
        notch = np.minimum(notch, np.clip((np.abs(u - split_u) - 0.008) / 0.006, 0.0, 1.0))

    arc_m = ring_m * upper_m * notch
    # Rounded end-caps at left (0.0) and right (1.0)
    cap_r = thick * 0.5
    for kx in (cx - R, cx + R):
        cd = np.hypot(xx - kx, yy - cy)
        arc_m = np.maximum(arc_m, np.clip((cap_r - cd) * 1.2 + 0.5, 0.0, 1.0))

    # 3-stop emerald -> gold -> crimson color gradient along u + subtle outer glass-tube highlight ridge
    t1 = np.clip(u / 0.5, 0.0, 1.0)[..., None]
    t2 = np.clip((u - 0.5) / 0.5, 0.0, 1.0)[..., None]
    grad_rgb = np.where(u[..., None] <= 0.5, c_lo * (1.0 - t1) + c_md * t1, c_md * (1.0 - t2) + c_hi * t2)
    ridge = np.exp(-((dist - (R + thick * 0.14)) / max(1.0, thick * 0.24)) ** 2)[..., None]
    is_act_mask = (u <= cur_u + 0.010).astype(np.float32)
    grad_lit = np.clip(grad_rgb + ridge * is_act_mask[..., None] * (38.0 if dark else 24.0), 0, 255)

    # Multi-pass soft outer bloom glow along the active arc segment
    if cur_u > 0.004:
        glow_wide_a = np.clip(arc_m * is_act_mask * (145.0 if dark else 68.0), 0, 255).astype(np.uint8)
        glow_wide = Image.fromarray(np.dstack([np.clip(grad_rgb, 0, 255).astype(np.uint8), glow_wide_a]))
        im.alpha_composite(glow_wide.filter(ImageFilter.GaussianBlur(max(3.0, R * 0.095))))

        glow_tight_a = np.clip(arc_m * is_act_mask * (118.0 if dark else 48.0), 0, 255).astype(np.uint8)
        glow_tight = Image.fromarray(np.dstack([np.clip(grad_lit, 0, 255).astype(np.uint8), glow_tight_a]))
        im.alpha_composite(glow_tight.filter(ImageFilter.GaussianBlur(max(2.0, R * 0.032))))

    active_w = np.where(u <= cur_u + 0.010, 1.0, dim_a).astype(np.float32)
    arc_a = np.clip(arc_m * active_w * 255.0, 0, 255).astype(np.uint8)
    arc_im = Image.fromarray(np.dstack([grad_lit.astype(np.uint8), arc_a]))
    im.alpha_composite(arc_im)

    act_col = _u_color(cur_u)

    # Subtle glowing hot marker bead on the arc at cur_u
    th = math.pi * (1.0 - cur_u)
    nx_dir, ny_dir = math.cos(th), -math.sin(th)
    px_dir, py_dir = -ny_dir, nx_dir
    if cur_u > 0.004:
        ax_m, ay_m = cx + nx_dir * R, cy + ny_dir * R
        mr = max(4.0, thick * 0.28)
        mg_l = Image.new("RGBA", (W2, H2), (0, 0, 0, 0))
        ImageDraw.Draw(mg_l).ellipse([ax_m - mr * 2.8, ay_m - mr * 2.8, ax_m + mr * 2.8, ay_m + mr * 2.8], fill=_mix_rgb(act_col, (255, 255, 252), 0.45) + (175 if dark else 95,))
        im.alpha_composite(mg_l.filter(ImageFilter.GaussianBlur(max(2.0, mr * 1.1))))
        md = ImageDraw.Draw(im, "RGBA")
        md.ellipse([ax_m - mr, ay_m - mr, ax_m + mr, ay_m + mr], fill=(255, 255, 252, 240))

    # Faceted 3D metallic gradient tapered needle + soft drop shadow + glowing core hub
    tip_r = R * 0.90
    base_r = max(6.5, R * 0.060)
    tail_r = R * 0.13
    tip = (cx + nx_dir * tip_r, cy + ny_dir * tip_r)
    tail_mid = (cx - nx_dir * tail_r, cy - ny_dir * tail_r)
    b_l = (tail_mid[0] + px_dir * base_r, tail_mid[1] + py_dir * base_r)
    b_r = (tail_mid[0] - px_dir * base_r, tail_mid[1] - py_dir * base_r)

    # Needle depth drop shadow
    ndl_sh = Image.new("RGBA", (W2, H2), (0, 0, 0, 0))
    sh_d = max(2.0, 3.0 * S2)
    ImageDraw.Draw(ndl_sh).polygon([(p[0], p[1] + sh_d) for p in (tip, b_l, b_r)], fill=(0, 0, 0, 115 if dark else 65))
    im.alpha_composite(ndl_sh.filter(ImageFilter.GaussianBlur(max(2.0, 3.2 * S2))))

    hub_r = max(11.0, R * 0.105)
    hub_glow = Image.new("RGBA", (W2, H2), (0, 0, 0, 0))
    ImageDraw.Draw(hub_glow).ellipse([cx - hub_r * 2.9, cy - hub_r * 2.9, cx + hub_r * 2.9, cy + hub_r * 2.9], fill=act_col + (165 if dark else 95,))
    im.alpha_composite(hub_glow.filter(ImageFilter.GaussianBlur(max(3.0, hub_r * 0.78))))

    g = ImageDraw.Draw(im, "RGBA")
    # Two-facet metallic blade needle (lit half + shaded half + bright spine highlight)
    g.polygon([tip, b_l, tail_mid], fill=ndl_lit + (255,))
    g.polygon([tip, tail_mid, b_r], fill=ndl_shd + (255,))
    g.line([tail_mid, tip], fill=(255, 255, 255, 190 if dark else 135), width=max(1, int(round(1.3 * S2))))
    # Machined metallic outer hub bezel + glowing core jewel + specular catchlight
    g.ellipse([cx - hub_r * 1.14, cy - hub_r * 1.14, cx + hub_r * 1.14, cy + hub_r * 1.14], fill=hub_rim + (235,))
    g.ellipse([cx - hub_r * 0.94, cy - hub_r * 0.94, cx + hub_r * 0.94, cy + hub_r * 0.94], fill=hub_bg + (255,), outline=act_col + (255,), width=max(3, int(round(hub_r * 0.24))))
    inner_r = hub_r * 0.48
    g.ellipse([cx - inner_r, cy - inner_r, cx + inner_r, cy + inner_r], fill=act_col + (255,))
    spec_r = max(2.0, inner_r * 0.36)
    g.ellipse([cx - inner_r * 0.36 - spec_r, cy - inner_r * 0.36 - spec_r, cx - inner_r * 0.36 + spec_r, cy - inner_r * 0.36 + spec_r], fill=(255, 255, 255, 230))

    # Endpoint labels (FEAR / GREED) beneath arc tips (clamped cleanly inside canvas)
    end_fs = max(13, int(round(R * 0.125)))
    end_y = int(round(cy + cap_r + 12 * S2))
    if low_label:
        lo_c = tuple(int(c) for c in c_lo)
        if not dark:
            lo_c = _ensure_contrast(lo_c, (248, 244, 236), min_ratio=4.2)
        lo_sp = trim(text_block(str(low_label), _num_font_role(low_label, "label"), end_fs, lo_c, int(R * 0.95), max_lines=1, upper=True, tracking=0.06)[0])
        lo_x = int(clamp(round(cx - R - lo_sp.width * 0.5), int(6 * S2), max(int(6 * S2), W2 - lo_sp.width - int(6 * S2))))
        im.alpha_composite(lo_sp, (lo_x, end_y))
    if high_label:
        hi_c = tuple(int(c) for c in c_hi)
        if not dark:
            hi_c = _ensure_contrast(hi_c, (248, 244, 236), min_ratio=4.2)
        hi_sp = trim(text_block(str(high_label), _num_font_role(high_label, "label"), end_fs, hi_c, int(R * 0.95), max_lines=1, upper=True, tracking=0.06)[0])
        hi_x = int(clamp(round(cx + R - hi_sp.width * 0.5), int(6 * S2), max(int(6 * S2), W2 - hi_sp.width - int(6 * S2))))
        im.alpha_composite(hi_sp, (hi_x, end_y))

    # Crisp oversized center percentage readout & title below hub
    val_str = f"{int(round(cur_u * 100))}%"
    val_fs = max(24, int(round(R * 0.34)))
    v_sp = trim(text_block(val_str, "label", val_fs, ink, int(W2 * 0.60), max_lines=1, align="center")[0])
    vx = int(round(cx - v_sp.width * 0.5))
    vy = int(round(cy + hub_r + 14 * S2))
    if dark:
        vg = Image.new("RGBA", (W2, H2), act_col + (0,))
        va = Image.new("L", (W2, H2), 0)
        va.paste(v_sp.getchannel("A"), (vx, vy))
        vg.putalpha(Image.fromarray(np.clip(np.asarray(va.filter(ImageFilter.GaussianBlur(max(2.0, 5.0 * S2))), dtype=np.float32) * 0.52, 0, 255).astype(np.uint8)))
        im.alpha_composite(vg)
    im.alpha_composite(v_sp, (vx, vy))
    if label:
        l_fs = max(14, int(round(R * 0.14)))
        l_sp = trim(text_block(str(label), _num_font_role(label, "label"), l_fs, muted, int(W2 * 0.86), max_lines=1, align="center", upper=True, tracking=0.08)[0])
        ly = min(H2 - l_sp.height - int(6 * S2), vy + v_sp.height + int(8 * S2))
        im.alpha_composite(l_sp, (int(round(cx - l_sp.width * 0.5)), ly))

    out = im.resize((W, H), Image.LANCZOS)
    return shadow(out, blur=int(10 * S), dy=int(5 * S), alpha=0.24 if dark else 0.14)


def balance_scale(left_label, right_label, tilt, progress, look, w, h, S=1.0):
    """2x supersampled precision architectural metallic fulcrum balance beam:
    brushed gold/slate metallic bevels along pillar & beam, soft radiant winning-pan aura,
    spring-tilting beam weighted by `tilt` (-1..+1) & sleek frosted glass-bordered weight pills."""
    W, H = max(200, int(round(w))), max(130, int(round(h)))
    K = 2
    W2, H2 = W * K, H * K
    S2 = float(S) * K
    look = look or {}
    dark = _is_dark_look(look, default_dark=True)

    if dark:
        gold = (228, 188, 76)
        gold_hi = (255, 240, 178)
        gold_sh = (138, 102, 26)
        metal = (176, 192, 216)
        metal_hi = (232, 240, 252)
        metal_sh = (82, 96, 120)
        metal_dim = (112, 128, 156)
        pill_ink = (248, 250, 255)
        pill_border = (255, 255, 255, 76)
        win_col = _rgb_tuple(look.get("accent")) or (34, 197, 94)
        lose_col = (239, 68, 68)
    else:
        gold = (186, 138, 28)
        gold_hi = (245, 214, 118)
        gold_sh = (118, 84, 14)
        metal = (60, 70, 86)
        metal_hi = (138, 150, 168)
        metal_sh = (30, 36, 46)
        metal_dim = (104, 112, 126)
        pill_ink = (18, 21, 28)
        pill_border = (48, 46, 42, 84)
        win_col = (21, 128, 61)
        lose_col = (196, 40, 44)

    im = Image.new("RGBA", (W2, H2), (0, 0, 0, 0))
    g = ImageDraw.Draw(im, "RGBA")

    tilt_t = clamp(float(tilt), -1.0, 1.0)
    cur_tilt = tilt_t * spring_smooth(clamp(float(progress)), damping=0.72, freq=5.4)
    ang = math.radians(cur_tilt * 15.5)

    cx = W2 * 0.50
    pivot_y = H2 * 0.28
    base_y = H2 * 0.89
    half_beam = min(W2 * 0.295, H2 * 0.42)
    lw_col = max(5, int(round(min(W2, H2) * 0.020)))
    lw_beam = max(6, int(round(min(W2, H2) * 0.024)))

    # Helper to render horizontally shaded brushed-metallic polygon/rect mask onto `im`
    def _paste_metal_shape(mask_im, x_lo, x_hi, c_sh, c_md, c_hi):
        xs_m = np.linspace(0.0, 1.0, W2, dtype=np.float32)[None, :]
        u_m = np.clip((xs_m - float(x_lo)) / max(1.0, float(x_hi - x_lo)), 0.0, 1.0)
        # Cylindrical metallic profile: shadow -> bright specular ridge at u=0.33 -> mid -> faint rim bounce
        hi_bell = np.exp(-((u_m - 0.34) / 0.17) ** 2)[..., None]
        rim_b = np.exp(-((u_m - 0.88) / 0.12) ** 2)[..., None] * 0.35
        base_m = np.array(c_sh, dtype=np.float32) * (1.0 - np.clip(u_m * 1.4, 0.0, 1.0)[..., None]) + np.array(c_md, dtype=np.float32) * np.clip(u_m * 1.4, 0.0, 1.0)[..., None]
        rgb_m = np.clip(base_m * (1.0 - hi_bell) + np.array(c_hi, dtype=np.float32) * hi_bell + (np.array(c_hi, dtype=np.float32) - base_m) * rim_b, 0, 255)
        rgb_m = np.repeat(rgb_m, H2, axis=0).astype(np.uint8)
        m_sp = Image.fromarray(np.dstack([rgb_m, np.asarray(mask_im)]))
        im.alpha_composite(m_sp)

    # Architectural stepped plinth & central tapered metallic column
    base_w = min(W2 * 0.29, half_beam * 0.94)
    plinth_h = max(9, int(round(H2 * 0.038)))
    col_top_w = lw_col * 0.48
    col_bot_w = lw_col * 1.02

    # Central tapered column with metallic cylindrical bevel shading
    col_mask = Image.new("L", (W2, H2), 0)
    ImageDraw.Draw(col_mask).polygon([
        (cx - col_top_w, pivot_y), (cx + col_top_w, pivot_y),
        (cx + col_bot_w, base_y - plinth_h * 1.45), (cx - col_bot_w, base_y - plinth_h * 1.45),
    ], fill=248)
    _paste_metal_shape(col_mask, cx - col_bot_w, cx + col_bot_w, metal_sh, metal, metal_hi)
    # Crisp vertical specular highlight bevel along pillar spine
    g.line([(cx - col_top_w * 0.32, pivot_y + 4), (cx - col_bot_w * 0.32, base_y - plinth_h * 1.5)], fill=metal_hi + (185,), width=max(1, int(round(1.4 * S2))))

    # Machined gold collar ring beneath fulcrum neck
    neck_y = pivot_y + max(12, int(round(min(W2, H2) * 0.052)))
    g.rounded_rectangle([cx - col_top_w * 1.55, neck_y - max(2, int(2.5 * S2)), cx + col_top_w * 1.55, neck_y + max(2, int(2.5 * S2))], max(2, int(2 * S2)), fill=gold + (250,))
    g.line([(cx - col_top_w * 1.2, neck_y - max(1, int(1.6 * S2))), (cx + col_top_w * 1.2, neck_y - max(1, int(1.6 * S2)))], fill=gold_hi + (220,), width=max(1, int(1.1 * S2)))

    # Lower metallic slate plinth + upper brushed bullion gold tier
    pl1_m = Image.new("L", (W2, H2), 0)
    ImageDraw.Draw(pl1_m).rounded_rectangle([cx - base_w * 0.5, base_y - plinth_h, cx + base_w * 0.5, base_y], plinth_h // 2, fill=248)
    _paste_metal_shape(pl1_m, cx - base_w * 0.5, cx + base_w * 0.5, metal_sh, metal, metal_hi)
    g.line([(cx - base_w * 0.44, base_y - plinth_h + 1), (cx + base_w * 0.44, base_y - plinth_h + 1)], fill=metal_hi + (185,), width=max(1, int(1.3 * S2)))

    pl2_m = Image.new("L", (W2, H2), 0)
    ImageDraw.Draw(pl2_m).rounded_rectangle([cx - base_w * 0.32, base_y - plinth_h * 1.75, cx + base_w * 0.32, base_y - plinth_h * 0.78], max(3, plinth_h // 3), fill=250)
    _paste_metal_shape(pl2_m, cx - base_w * 0.32, cx + base_w * 0.32, gold_sh, gold, gold_hi)
    g.line([(cx - base_w * 0.27, base_y - plinth_h * 1.75 + 1), (cx + base_w * 0.27, base_y - plinth_h * 1.75 + 1)], fill=gold_hi + (225,), width=max(1, int(1.3 * S2)))

    # Tilted precision metallic beam (positive tilt weighs RIGHT side lower)
    lx = cx - half_beam * math.cos(ang)
    ly = pivot_y - half_beam * math.sin(ang)
    rx = cx + half_beam * math.cos(ang)
    ry = pivot_y + half_beam * math.sin(ang)
    # Unit normal pointing "up" perpendicular to tilted beam
    up_x, up_y = math.sin(ang), -math.cos(ang)

    if dark:
        bm_glow = Image.new("RGBA", (W2, H2), (0, 0, 0, 0))
        ImageDraw.Draw(bm_glow).line([(lx, ly), (rx, ry)], fill=gold + (95,), width=lw_beam * 2)
        im.alpha_composite(bm_glow.filter(ImageFilter.GaussianBlur(max(2.0, 4.5 * S2))))

    # Sculpted 3-layer metallic beam bevel (shadow underside + brushed gold body + upper specular bevel)
    sh_off_b = lw_beam * 0.24
    g.line([(lx - up_x * sh_off_b, ly - up_y * sh_off_b), (rx - up_x * sh_off_b, ry - up_y * sh_off_b)], fill=gold_sh + (255,), width=max(4, int(lw_beam * 0.86)))
    g.line([(lx, ly), (rx, ry)], fill=gold + (255,), width=lw_beam)
    hi_off_b = lw_beam * 0.28
    g.line([(lx + up_x * hi_off_b, ly + up_y * hi_off_b), (rx + up_x * hi_off_b, ry + up_y * hi_off_b)], fill=gold_hi + (225,), width=max(2, int(round(lw_beam * 0.28))))

    # Center precision fulcrum medallion + glowing jewel + faceted 3D finial diamond
    piv_r = max(10, int(round(min(W2, H2) * 0.036)))
    if dark:
        fg_l = Image.new("RGBA", (W2, H2), (0, 0, 0, 0))
        ImageDraw.Draw(fg_l).ellipse([cx - piv_r * 2.4, pivot_y - piv_r * 2.4, cx + piv_r * 2.4, pivot_y + piv_r * 2.4], fill=gold + (125,))
        im.alpha_composite(fg_l.filter(ImageFilter.GaussianBlur(max(2.0, piv_r * 0.55))))
    fin_h = piv_r * 1.55
    # Faceted 2-tone finial diamond (lit left facet + deeper right facet)
    g.polygon([(cx, pivot_y - piv_r - fin_h), (cx, pivot_y - piv_r), (cx - piv_r * 0.48, pivot_y - piv_r)], fill=gold_hi + (250,))
    g.polygon([(cx, pivot_y - piv_r - fin_h), (cx + piv_r * 0.48, pivot_y - piv_r), (cx, pivot_y - piv_r)], fill=gold + (250,))
    g.ellipse([cx - piv_r, pivot_y - piv_r, cx + piv_r, pivot_y + piv_r], fill=metal_sh + (255,), outline=gold + (255,), width=max(3, int(round(piv_r * 0.28))))
    g.ellipse([cx - piv_r * 0.66, pivot_y - piv_r * 0.66, cx + piv_r * 0.66, pivot_y + piv_r * 0.66], outline=gold_hi + (205,), width=max(1, int(round(1.3 * S2))))
    g.ellipse([cx - piv_r * 0.36, pivot_y - piv_r * 0.36, cx + piv_r * 0.36, pivot_y + piv_r * 0.36], fill=gold_hi + (255,))

    # Dual suspended plates + soft glowing winning-pan aura + sleek frosted glass-bordered weight pills
    drop_len = H2 * 0.24
    pan_w = min(W2 * 0.33, half_beam * 1.08)
    pan_h = max(8, int(round(H2 * 0.028)))
    rod_w = max(2, int(round(min(W2, H2) * 0.008)))
    end_r = max(5, int(round(lw_beam * 0.60)))
    pill_max_w = int(clamp(pan_w * 1.24, 130 * S2, W2 * 0.45))
    pill_fs = max(18, int(round(min(W2, H2) * 0.066)))

    sides = [
        ("left", lx, ly, left_label, tilt_t < -0.08, tilt_t > 0.08),
        ("right", rx, ry, right_label, tilt_t > 0.08, tilt_t < -0.08),
    ]
    for side_name, ex, ey, lbl_txt, is_heavier, is_lighter in sides:
        pan_y = ey + drop_len

        # Soft glowing aura under the heavier winning pan
        if is_heavier:
            aura_col = _mix_rgb(win_col, gold, 0.25)
            pan_aura = Image.new("RGBA", (W2, H2), (0, 0, 0, 0))
            ad = ImageDraw.Draw(pan_aura)
            ar_x = pan_w * 0.72
            ar_y = pan_h * 3.6
            ad.ellipse([ex - ar_x, pan_y - pan_h * 0.5, ex + ar_x, pan_y + ar_y], fill=aura_col + (152 if dark else 108,))
            im.alpha_composite(pan_aura.filter(ImageFilter.GaussianBlur(max(4.0, pan_w * 0.13))))
            # Tight warm glow hugging pan bowl
            pan_aura2 = Image.new("RGBA", (W2, H2), (0, 0, 0, 0))
            ImageDraw.Draw(pan_aura2).ellipse([ex - pan_w * 0.48, pan_y, ex + pan_w * 0.48, pan_y + pan_h * 2.3], fill=gold_hi + (115 if dark else 74,))
            im.alpha_composite(pan_aura2.filter(ImageFilter.GaussianBlur(max(2.5, pan_w * 0.055))))

        # Gravity-vertical metallic suspension V-cables + pivot eyelet
        g.line([(ex, ey), (ex - pan_w * 0.40, pan_y)], fill=metal_dim + (225,), width=rod_w)
        g.line([(ex, ey), (ex + pan_w * 0.40, pan_y)], fill=metal_dim + (225,), width=rod_w)
        g.ellipse([ex - end_r, ey - end_r, ex + end_r, ey + end_r], fill=gold + (255,), outline=gold_hi + (220,), width=max(1, int(1.2 * S2)))
        g.ellipse([ex - end_r * 0.38, ey - end_r * 0.38, ex + end_r * 0.38, ey + end_r * 0.38], fill=metal_sh + (255,))

        # Curved architectural metallic pan tray (shaded metallic gradient + specular upper rim)
        tray_m = Image.new("L", (W2, H2), 0)
        td_m = ImageDraw.Draw(tray_m)
        td_m.rounded_rectangle([ex - pan_w * 0.46, pan_y, ex + pan_w * 0.46, pan_y + pan_h], pan_h // 2, fill=250)
        td_m.pieslice([ex - pan_w * 0.42, pan_y - pan_h * 0.55, ex + pan_w * 0.42, pan_y + pan_h * 2.15], start=0, end=180, fill=225)
        if is_heavier:
            _paste_metal_shape(tray_m, ex - pan_w * 0.46, ex + pan_w * 0.46, gold_sh, gold, gold_hi)
            g.line([(ex - pan_w * 0.42, pan_y + 1), (ex + pan_w * 0.42, pan_y + 1)], fill=gold_hi + (235,), width=max(1, int(1.4 * S2)))
        else:
            _paste_metal_shape(tray_m, ex - pan_w * 0.46, ex + pan_w * 0.46, metal_sh, metal, metal_hi)
            g.line([(ex - pan_w * 0.42, pan_y + 1), (ex + pan_w * 0.42, pan_y + 1)], fill=metal_hi + (200,), width=max(1, int(1.3 * S2)))

        # Sleek frosted glass-bordered weight pill resting cleanly just above pan tray
        clean_l = sanitize_scene_text(str(lbl_txt or ""))
        if clean_l:
            t_sp, _ = text_block(clean_l, _num_font_role(clean_l, "label"), pill_fs, pill_ink, pill_max_w - int(28 * S2), max_lines=2, align="center")
            t_sp = trim(t_sp)
            px_pad = int(round(18 * S2))
            py_pad = int(round(12 * S2))
            pw_i = t_sp.width + px_pad * 2
            ph_i = t_sp.height + py_pad * 2
            pr_i = max(8, int(12 * S2))
            p_acc = win_col if is_heavier else (lose_col if is_lighter else gold)

            # Frosted glass pill surface with top inner specular hairline & crisp glass/accent rim
            pl, pl_mask = _glass_panel(pw_i, ph_i, pr_i, dark, p_acc, S2, corner_ticks=False)
            b_col = (win_col + (245,)) if is_heavier else ((lose_col + (195,)) if is_lighter else pill_border)
            pl_d = ImageDraw.Draw(pl, "RGBA")
            pl_d.rounded_rectangle([0, 0, pw_i - 1, ph_i - 1], pr_i, outline=b_col, width=max(2, int(round((2.6 if is_heavier else 2.0) * S2))))
            if is_heavier:
                # Glowing accent jewel strip along bottom-center of winning weight pill
                sw_i = max(18, int(pw_i * 0.42))
                sx0_i = (pw_i - sw_i) // 2
                pl_d.rounded_rectangle([sx0_i, ph_i - max(3, int(3.2 * S2)), sx0_i + sw_i, ph_i], 2, fill=win_col + (245,))
            pl.alpha_composite(t_sp, ((pw_i - t_sp.width) // 2, (ph_i - t_sp.height) // 2))

            px0 = int(clamp(round(ex - pw_i * 0.5), int(8 * S2), max(int(8 * S2), W2 - pw_i - int(8 * S2))))
            py0 = int(clamp(round(pan_y - ph_i - int(10 * S2)), int(8 * S2), max(int(8 * S2), H2 - ph_i - int(8 * S2))))
            if is_heavier:
                pg = Image.new("RGBA", (W2, H2), (0, 0, 0, 0))
                ImageDraw.Draw(pg).rounded_rectangle([px0 - int(2 * S2), py0 - int(2 * S2), px0 + pw_i + int(2 * S2), py0 + ph_i + int(2 * S2)], pr_i, fill=win_col + (115 if dark else 52,))
                im.alpha_composite(pg.filter(ImageFilter.GaussianBlur(max(2.5, 6.0 * S2))))
            im.alpha_composite(pl, (px0, py0))

    out = im.resize((W, H), Image.LANCZOS)
    return shadow(out, blur=int(12 * S), dy=int(6 * S), alpha=0.26 if dark else 0.15)


def draw_hand_oval(cv, cx, cy, rx, ry, p, color, width, seed=1):
    """Draw an imperfect double-overshoot hand-drawn marker oval onto canvas `cv` up to fraction `p`."""
    frac = clamp(float(p))
    if frac <= 0.005:
        return
    rng = np.random.default_rng(int(seed) & 0xFFFFFFFF)
    ph = float(rng.uniform(0.0, 2.0 * math.pi))
    n_turn = 96
    total_pts = int(round(n_turn * 1.28))  # 1.28 turns -> organic double-overshoot marker stroke
    pts = []
    for i in range(total_pts):
        u = i / float(n_turn)
        th = ph + 2.0 * math.pi * u
        wob = 1.0 + 0.045 * math.sin(th * 3.0 + seed) + 0.025 * math.cos(th * 5.0 - seed * 0.7)
        drift = 1.0 + 0.042 * (u - 0.5)
        pts.append((cx + math.cos(th) * rx * wob * drift, cy + math.sin(th) * ry * wob * drift))

    k = max(2, int(round(len(pts) * ease_out_cubic(frac))))
    seg = pts[:k]
    if len(seg) < 2:
        return
    col = tuple(int(c) for c in color[:3])
    w = max(2, int(round(width)))
    g = ImageDraw.Draw(cv, "RGBA")
    g.line(seg, fill=col + (95,), width=w + max(2, w // 2), joint="curve")
    g.line(seg, fill=col + (245,), width=w, joint="curve")


# ====================================================================== saliency, autoplace, collision & sparkle
def saliency_map(im, target_size=None):
    """Fast canonical-resolution visual saliency map combining edge gradients, white stickman
    head protection (+60), warm skin-tone face protection (+40), and center-avoidance Gaussian
    (0.50, 0.55). Uses fixed canonical 160x90 (or 90x160 portrait) LANCZOS resampling so
    saliency is scale-invariant between preview (scale=0.5) and master (scale=1.0)."""
    rgb_im = im.convert("RGB")
    W, H = rgb_im.size
    if target_size is not None:
        sw, sh = max(8, int(target_size[0])), max(8, int(target_size[1]))
    else:
        sw, sh = (160, 90) if W >= H else (90, 160)
    small = rgb_im.resize((sw, sh), Image.LANCZOS)

    arr = np.asarray(small, dtype=np.float32)
    R, G, B = arr[..., 0], arr[..., 1], arr[..., 2]
    gray = 0.299 * R + 0.587 * G + 0.114 * B

    # Spatial gradient energy (0..100)
    gx = np.zeros_like(gray)
    gy = np.zeros_like(gray)
    gx[:, 1:-1] = (gray[:, 2:] - gray[:, :-2]) * 0.5
    gy[1:-1, :] = (gray[2:, :] - gray[:-2, :]) * 0.5
    grad = np.hypot(gx, gy)
    g_max = float(np.percentile(grad, 98)) if grad.size else 1.0
    sal = np.clip(grad / max(1.0, g_max), 0.0, 1.0) * 100.0

    # White stickman head heuristic (+60): bright low-sat blob adjacent to strong dark ink outlines
    cmax = np.maximum(np.maximum(R, G), B)
    cmin = np.minimum(np.minimum(R, G), B)
    is_white = (R > 215.0) & (G > 215.0) & (B > 215.0) & ((cmax - cmin) < 26.0)
    strong_ink = np.asarray(
        Image.fromarray(((grad > 22.0) * 255).astype(np.uint8), "L").filter(ImageFilter.GaussianBlur(2.5)),
        dtype=np.float32,
    ) > 45.0
    sal = sal + np.where(is_white & strong_ink, 60.0, 0.0)

    # Warm human skin-tone detector (+40) using RGB + YCbCr bounds
    cb = 128.0 - 0.168736 * R - 0.331264 * G + 0.5 * B
    cr = 128.0 + 0.5 * R - 0.418688 * G - 0.081312 * B
    is_skin = (
        (R > 95.0) & (G > 40.0) & (B > 20.0)
        & (R > G) & (R > B) & (np.abs(R - G) > 15.0)
        & (cb >= 77.0) & (cb <= 127.0) & (cr >= 133.0) & (cr <= 173.0)
    )
    sal = sal + np.where(is_skin, 40.0, 0.0)

    # Center avoidance Gaussian centered at (0.50, 0.55)
    yy, xx = np.mgrid[0:sh, 0:sw].astype(np.float32)
    nx = xx / max(1.0, float(sw - 1))
    ny = yy / max(1.0, float(sh - 1))
    center_g = 35.0 * np.exp(-(((nx - 0.50) ** 2) / (2.0 * 0.20 ** 2) + ((ny - 0.55) ** 2) / (2.0 * 0.22 ** 2)))
    sal = sal + center_g

    # Gentle separable 2D Gaussian smoothing in pure NumPy (exact float32, works on every Pillow build)
    sigma = 2.0
    rad = max(1, int(math.ceil(sigma * 2.5)))
    kx = np.arange(-rad, rad + 1, dtype=np.float32)
    kern = np.exp(-(kx * kx) / (2.0 * sigma * sigma))
    kern /= kern.sum()
    pad_x = np.pad(sal.astype(np.float32), ((0, 0), (rad, rad)), mode="edge")
    tmp = np.apply_along_axis(lambda r: np.convolve(r, kern, mode="valid"), 1, pad_x)
    pad_y = np.pad(tmp, ((rad, rad), (0, 0)), mode="edge")
    return np.apply_along_axis(lambda c: np.convolve(c, kern, mode="valid"), 0, pad_y).astype(np.float32)


def autoplace_rect(bg_im, box_w, box_h, margin=0.05, safe_top=0.08, safe_bot=0.76, occupied=None):
    """Find the lowest-saliency, face-safe, non-overlapping (x, y) top-left coordinate for a
    (box_w, box_h) overlay inside bg_im's safe zone.
    Runs entirely in normalized coordinates on a FIXED canonical 160x90 saliency grid so
    preview (640x360) and full-res master (1920x1080) produce 100% identical normalized placement."""
    W, H = bg_im.size
    Wf, Hf = max(1.0, float(W)), max(1.0, float(H))
    nbw = clamp(float(box_w) / Wf, 1e-4, 1.0)
    nbh = clamp(float(box_h) / Hf, 1e-4, 1.0)

    nx_min = float(margin)
    nx_max = max(nx_min, 1.0 - float(margin) - nbw)
    ny_min = float(safe_top)
    ny_max = max(ny_min, float(safe_bot) - nbh)

    sal = saliency_map(bg_im, target_size=(160, 90))
    sh, sw = sal.shape
    sat = np.zeros((sh + 1, sw + 1), dtype=np.float64)
    sat[1:, 1:] = np.cumsum(np.cumsum(sal.astype(np.float64), axis=0), axis=1)

    n_occ = [
        (float(ox) / Wf, float(oy) / Hf, float(ow) / Wf, float(oh) / Hf)
        for (ox, oy, ow, oh) in (occupied or [])
    ]
    nx_steps = 18 if (nx_max - nx_min) > 1e-4 else 1
    ny_steps = 18 if (ny_max - ny_min) > 1e-4 else 1
    nxs = np.linspace(nx_min, nx_max, nx_steps) if nx_steps > 1 else [nx_min]
    nys = np.linspace(ny_min, ny_max, ny_steps) if ny_steps > 1 else [ny_min]

    best_score = float("inf")
    best_nxy = (nx_min, ny_min)
    box_narea = max(1e-6, nbw * nbh)
    for ny in nys:
        sy0 = int(clamp(round(ny * sh), 0, sh - 1))
        sy1 = int(clamp(round((ny + nbh) * sh), sy0 + 1, sh))
        for nx in nxs:
            sx0 = int(clamp(round(nx * sw), 0, sw - 1))
            sx1 = int(clamp(round((nx + nbw) * sw), sx0 + 1, sw))
            area = max(1, (sx1 - sx0) * (sy1 - sy0))
            energy = (sat[sy1, sx1] - sat[sy0, sx1] - sat[sy1, sx0] + sat[sy0, sx0]) / area

            ov_pen = 0.0
            for ox, oy, ow, oh in n_occ:
                ix = max(0.0, min(nx + nbw, ox + ow) - max(nx, ox))
                iy = max(0.0, min(ny + nbh, oy + oh) - max(ny, oy))
                if ix > 0.0 and iy > 0.0:
                    ov_pen += 1e6 * (ix * iy) / box_narea

            score = energy + ov_pen
            # Small deterministic tolerance (0.15 / 200) prevents resampling micro-noise from flipping symmetric ties
            if score < best_score - 0.15:
                best_score = score
                best_nxy = (float(nx), float(ny))

    return (int(round(best_nxy[0] * Wf)), int(round(best_nxy[1] * Hf)))


def separate_rects(rects, bounds, pad=20, max_iter=12):
    """2D collision solver with minimum-penetration X/Y push, X/Y bounds clamping, and
    colliding-subset-only scale reduction if tight bounds prevent full-size separation.
    `rects`: sequence of (x, y, w, h). `bounds`: (W, H) or (x0, y0, x1, y1)."""
    if not rects:
        return []
    if len(bounds) == 2:
        bx0, by0, bx1, by1 = 0.0, 0.0, float(bounds[0]), float(bounds[1])
    else:
        bx0, by0, bx1, by1 = float(bounds[0]), float(bounds[1]), float(bounds[2]), float(bounds[3])

    cur = [[float(r[0]), float(r[1]), max(1.0, float(r[2])), max(1.0, float(r[3]))] for r in rects]
    n = len(cur)
    pd = float(pad)

    def _clamp_all():
        for r in cur:
            r[2] = min(r[2], max(1.0, bx1 - bx0))
            r[3] = min(r[3], max(1.0, by1 - by0))
            r[0] = clamp(r[0], bx0, max(bx0, bx1 - r[2]))
            r[1] = clamp(r[1], by0, max(by0, by1 - r[3]))

    def _colliding_pairs():
        pairs = []
        for i in range(n):
            xi, yi, wi, hi = cur[i]
            cxi, cyi = xi + wi * 0.5, yi + hi * 0.5
            for j in range(i + 1, n):
                xj, yj, wj, hj = cur[j]
                cxj, cyj = xj + wj * 0.5, yj + hj * 0.5
                ox = (wi + wj) * 0.5 + pd - abs(cxi - cxj)
                oy = (hi + hj) * 0.5 + pd - abs(cyi - cyj)
                if ox > 0.5 and oy > 0.5:
                    pairs.append((i, j, ox, oy, cxj - cxi, cyj - cyi))
        return pairs

    def _push_loop(iters):
        _clamp_all()
        for _ in range(max(1, int(iters))):
            pairs = _colliding_pairs()
            if not pairs:
                return []
            for i, j, ox, oy, dx, dy in pairs:
                if ox <= oy:
                    s = 1.0 if dx > 0.0 else (-1.0 if dx < 0.0 else (1.0 if j > i else -1.0))
                    shift = ox * 0.52 * s
                    cur[i][0] -= shift
                    cur[j][0] += shift
                else:
                    s = 1.0 if dy > 0.0 else (-1.0 if dy < 0.0 else (1.0 if j > i else -1.0))
                    shift = oy * 0.52 * s
                    cur[i][1] -= shift
                    cur[j][1] += shift
            _clamp_all()
        return _colliding_pairs()

    rem = _push_loop(max_iter)
    # Colliding-subset-only scale reduction if tight bounds still cause overlap
    for _ in range(5):
        if not rem:
            break
        bad = set()
        for i, j, _, _, _, _ in rem:
            bad.add(i)
            bad.add(j)
        for idx in bad:
            x, y, w, h = cur[idx]
            nw, nh = max(8.0, w * 0.88), max(8.0, h * 0.88)
            cur[idx] = [x + (w - nw) * 0.5, y + (h - nh) * 0.5, nw, nh]
        rem = _push_loop(max(4, max_iter // 2))

    return [(int(round(x)), int(round(y)), int(round(w)), int(round(h))) for x, y, w, h in cur]


def unmark_sparkle(im):
    """Resolution-proportional Laplace harmonic corner sparkle remover (eliminates Gemini / AI
    4-point corner watermark sparkles with smooth harmonic inpainting, leaving clean images untouched)."""
    orig_mode = im.mode
    rgba = im.convert("RGBA") if orig_mode == "RGBA" else None
    rgb = np.asarray(im.convert("RGB"), dtype=np.float32).copy()
    H, W, _ = rgb.shape
    s = max(24, int(round(min(W, H) * 0.085)))
    if W < s * 2 or H < s * 2:
        return im.copy()

    # Inspect bottom-right corner patch
    y0, x0 = H - s, W - s
    patch = rgb[y0:H, x0:W, :]
    luma = 0.299 * patch[..., 0] + 0.587 * patch[..., 1] + 0.114 * patch[..., 2]

    # Compare inner sparkle zone against outer perimeter ring median
    b = max(3, int(round(s * 0.14)))
    ring = np.ones((s, s), dtype=bool)
    ring[b:s - b, b:s - b] = False
    ring_med = float(np.median(luma[ring]))
    ring_std = float(np.std(luma[ring]))

    inner = np.zeros((s, s), dtype=bool)
    inner[b:s - b, b:s - b] = True
    # Bright compact sparkle signature relative to local background
    thresh = max(ring_med + max(28.0, 2.2 * ring_std), 140.0)
    mask = inner & (luma > thresh)
    frac = float(mask.sum()) / max(1.0, float(inner.sum()))

    if frac < 0.004 or frac > 0.42:
        return im.copy()

    # Dilate mask slightly to cover anti-aliased sparkle halo
    dil_r = max(2, int(round(s * 0.06)))
    m_im = Image.fromarray((mask * 255).astype(np.uint8), "L")
    m_dil = np.asarray(dilate_alpha(m_im, dil_r)) > 64
    # Keep 1-pixel border fixed as Dirichlet boundary condition
    m_dil[0, :] = False
    m_dil[-1, :] = False
    m_dil[:, 0] = False
    m_dil[:, -1] = False
    if not m_dil.any():
        return im.copy()

    # Solve Laplace harmonic equation (nabla^2 u = 0) per channel with Red-Black SOR relaxation
    out_patch = patch.copy()
    bg_vals = ~m_dil
    yy_i, xx_i = np.mgrid[1:s - 1, 1:s - 1]
    rb_even = m_dil[1:-1, 1:-1] & (((yy_i + xx_i) & 1) == 0)
    rb_odd = m_dil[1:-1, 1:-1] & (((yy_i + xx_i) & 1) == 1)
    omega = 1.62
    for ch in range(3):
        u = out_patch[..., ch].copy()
        u[m_dil] = float(np.median(u[bg_vals])) if bg_vals.any() else ring_med
        for _ in range(56):
            avg = 0.25 * (u[:-2, 1:-1] + u[2:, 1:-1] + u[1:-1, :-2] + u[1:-1, 2:])
            u[1:-1, 1:-1] = np.where(rb_even, u[1:-1, 1:-1] + omega * (avg - u[1:-1, 1:-1]), u[1:-1, 1:-1])
            avg = 0.25 * (u[:-2, 1:-1] + u[2:, 1:-1] + u[1:-1, :-2] + u[1:-1, 2:])
            u[1:-1, 1:-1] = np.where(rb_odd, u[1:-1, 1:-1] + omega * (avg - u[1:-1, 1:-1]), u[1:-1, 1:-1])
        out_patch[..., ch] = np.clip(u, 0.0, 255.0)

    rgb[y0:H, x0:W, :] = out_patch
    out_rgb = Image.fromarray(np.clip(rgb, 0, 255).astype(np.uint8), "RGB")
    if rgba is not None:
        out_rgba = out_rgb.convert("RGBA")
        out_rgba.putalpha(rgba.getchannel("A"))
        return out_rgba
    return out_rgb if orig_mode == "RGB" else out_rgb.convert(orig_mode)
