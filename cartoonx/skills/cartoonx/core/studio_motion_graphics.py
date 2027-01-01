"""
Backend Subsystem 9: Full-Studio 30fps Apple UI Motion Graphics Engine (v3.1.0).

Renders broadcast-grade 30fps RGBA Apple UI / visionOS / macOS / Linear style
animated motion-graphic overlays (`.mov` `qtrle` + matching squircle backdrop-blur
masks for live FFmpeg `backdrop-filter: blur()` refraction):

  1. number_counter        : Apple Stocks / KPI frosted widget (circular SF badge,
                             delta pill, smooth softLand rolling counter, slim pill bar)
  2. calculation_visual    : macOS Spotlight / Calculator financial breakdown sheet
                             (60ms staggered rows, frosted pill operators, result pill)
  3. particle_highlight    : Apple Keynote / visionOS glass spotlight callout
                             (drifting luminous bokeh, diagonal specular sweep, clean
                             accent emphasis words — zero clunky highlight boxes)
  4. animated_growth_chart : Apple Stocks interactive smooth Catmull-Rom spline chart
                             (gradient area fill, vertical crosshair, pulsing head dot)
  5. animated_comparison   : Apple Keynote nested split-glass comparison cards
                             (opposing animated pill bars, multiplier pill)
  6. animated_timeline     : iOS Live Activity / Wallet horizontal milestone stepper
                             (animated pill track, glowing ring nodes, expanding halo)
  7. apple_notification    : macOS / Dynamic Island sleek frosted top-center banner
  8. apple_kpi_ring        : Apple Fitness / Watch radial progress ring KPI widget

Motion & Craft Principles (from motionmaxxing / mg-kit / Apple design system):
  - Measured eases: snapSettle (tau=0.118, zero bounce), softLand (expoOut k=3.41),
    softInOut (smoothP 1.42), accelExit (powerIn 2.6), cruise (linear drift/counters)
  - Squircle glass (radius 24-28px), 1px top-lit inner specular rim, zero side stripes,
    zero corner L-brackets, zero alpha-hole bugs (100% alpha_composite layers)
  - Real FFmpeg cropped backdrop-blur mask so background footage frosts live behind glass
"""

from __future__ import annotations

import json
import math
import re
import shutil
import subprocess
from pathlib import Path
from typing import Any, Dict, List, Optional, Tuple

try:
    from PIL import Image, ImageDraw, ImageFilter  # type: ignore

    HAS_PIL = True
except ImportError:
    HAS_PIL = False

from .motion_graphics import _resolve_pil_font, _shape_text_for_pil, _wrap_text_to_width, hex_to_rgb

ANIMATED_STUDIO_MG_DESIGNS = {
    "number_counter",
    "calculation_visual",
    "particle_highlight",
    "animated_growth_chart",
    "animated_comparison",
    "animated_timeline",
    "apple_notification",
    "apple_kpi_ring",
}

# Semantic Apple UI accent palette (clean, restrained, high-contrast on dark glass)
APPLE_BLUE = (10, 132, 255)
APPLE_GREEN = (48, 209, 88)
APPLE_TEAL = (100, 210, 255)
APPLE_MINT = (127, 227, 214)
APPLE_AMBER = (255, 179, 64)
APPLE_RED = (255, 69, 58)
APPLE_TEXT = (245, 245, 247)
APPLE_SUBTEXT = (235, 235, 245)


# ---------------------------------------------------------------------------
# Measured Easing Curves (mg-kit / motionmaxxing)
# ---------------------------------------------------------------------------

def _clamp01(t: float) -> float:
    return 0.0 if t <= 0.0 else (1.0 if t >= 1.0 else t)


def _snap_settle(t: float, w: float = 0.942, tau: float = 0.118) -> float:
    """Default hero entry: 54% travel in first 10% of time, long silky settle, zero bounce."""
    x = _clamp01(t)
    if x <= 0.0 or x >= 1.0:
        return x
    norm = w * (1.0 - math.exp(-1.0 / tau)) + (1.0 - w)
    return (w * (1.0 - math.exp(-x / tau)) + (1.0 - w) * x) / norm


def _soft_land(t: float, k: float = 3.41) -> float:
    """Expo-out firm deceleration for text, numbers, charts, and panels."""
    x = _clamp01(t)
    if x <= 0.0 or x >= 1.0:
        return x
    return (1.0 - math.exp(-k * x)) / (1.0 - math.exp(-k))


def _soft_in_out(t: float, p: float = 1.42) -> float:
    """Symmetric S-curve for opacity and blur transitions."""
    x = _clamp01(t)
    if x <= 0.0 or x >= 1.0:
        return x
    a = x ** p
    b = (1.0 - x) ** p
    return a / (a + b)


def _accel_exit(t: float, p: float = 2.6) -> float:
    """Clean accelerating exit curve."""
    return _clamp01(t) ** p


def _glide(t: float) -> float:
    return 1.0 - (1.0 - _clamp01(t)) ** 1.7


# ---------------------------------------------------------------------------
# Helpers: Numeric Parsing, Title Formatting, Spline Interpolation
# ---------------------------------------------------------------------------

def _parse_numeric_headline(text: str) -> Tuple[str, float, str, int]:
    """Extract (prefix, numeric_value, suffix, decimals) from strings like '₹4,000 Cr', '22,000+ votes', '87.5%'."""
    m = re.search(r"([₹$€£+\-]*\s*)(\d[\d,]*(?:\.\d+)?)(.*)", text.strip())
    if not m:
        return "", 100.0, text.strip(), 0
    prefix = m.group(1)
    num_raw = m.group(2).replace(",", "")
    suffix = m.group(3)
    decimals = len(num_raw.split(".")[1]) if "." in num_raw else 0
    try:
        val = float(num_raw)
    except ValueError:
        val = 100.0
    return prefix, val, suffix, decimals


def _format_number(prefix: str, val: float, suffix: str, decimals: int, use_commas: bool = True) -> str:
    if decimals > 0:
        num_s = f"{val:,.{decimals}f}" if use_commas else f"{val:.{decimals}f}"
    else:
        num_s = f"{int(round(val)):,}" if use_commas else f"{int(round(val))}"
    return f"{prefix}{num_s}{suffix}"


def _clean_apple_label(text: str, max_len: int = 34) -> str:
    """Convert shouting ALL-CAPS labels into crisp Apple Title Case while preserving acronyms."""
    s = (text or "").strip()[:max_len]
    if not s:
        return ""
    if s.isupper() and len(s) > 4:
        words = []
        for w in s.split():
            if w in ("AI", "UI", "VS", "KPI", "GDP", "IPO", "RBI", "SEBI", "CBI", "USA", "UK", "INR", "USD"):
                words.append(w)
            else:
                words.append(w.capitalize())
        return " ".join(words)
    return s


def _catmull_rom_spline(pts: List[Tuple[float, float]], samples_per_seg: int = 12) -> List[Tuple[float, float]]:
    """Generate smooth Catmull-Rom spline points for Apple Stocks style curves."""
    if len(pts) < 3:
        return pts
    ext = [pts[0], *pts, pts[-1]]
    out: List[Tuple[float, float]] = []
    for i in range(1, len(ext) - 2):
        p0, p1, p2, p3 = ext[i - 1], ext[i], ext[i + 1], ext[i + 2]
        for s in range(samples_per_seg):
            t = s / float(samples_per_seg)
            t2 = t * t
            t3 = t2 * t
            x = 0.5 * ((2 * p1[0]) + (-p0[0] + p2[0]) * t + (2 * p0[0] - 5 * p1[0] + 4 * p2[0] - p3[0]) * t2 + (-p0[0] + 3 * p1[0] - 3 * p2[0] + p3[0]) * t3)
            y = 0.5 * ((2 * p1[1]) + (-p0[1] + p2[1]) * t + (2 * p0[1] - 5 * p1[1] + 4 * p2[1] - p3[1]) * t2 + (-p0[1] + 3 * p1[1] - 3 * p2[1] + p3[1]) * t3)
            out.append((x, y))
    out.append(pts[-1])
    return out


# ---------------------------------------------------------------------------
# Alpha-Safe Compositing Primitives (Zero Alpha Holes!)
# ---------------------------------------------------------------------------

def _draw_apple_text(
    canvas: "Image.Image",
    xy: Tuple[int, int],
    text: str,
    font: Any,
    fill: Tuple[int, int, int, int],
    glow_rgb: Optional[Tuple[int, int, int]] = None,
    glow_alpha: int = 0,
    shadow_alpha: int = 140,
) -> None:
    """Render crisp Apple SF-style typography with subtle alpha-composited depth shadow."""
    shaped = _shape_text_for_pil(text)
    if not shaped:
        return
    x, y = xy
    if glow_rgb and glow_alpha > 8:
        gl = Image.new("RGBA", canvas.size, (0, 0, 0, 0))
        ImageDraw.Draw(gl).text((x, y), shaped, font=font, fill=(*glow_rgb, min(255, glow_alpha)))
        gl = gl.filter(ImageFilter.GaussianBlur(radius=7))
        canvas.alpha_composite(gl)
    if shadow_alpha > 10:
        sh = Image.new("RGBA", canvas.size, (0, 0, 0, 0))
        ImageDraw.Draw(sh).text((x, y + 2), shaped, font=font, fill=(4, 6, 12, min(255, shadow_alpha)))
        sh = sh.filter(ImageFilter.GaussianBlur(radius=1.5))
        canvas.alpha_composite(sh)
    txt_ov = Image.new("RGBA", canvas.size, (0, 0, 0, 0))
    ImageDraw.Draw(txt_ov).text((x, y), shaped, font=font, fill=fill)
    canvas.alpha_composite(txt_ov)


def _draw_pill_badge(
    canvas: "Image.Image",
    xy: Tuple[int, int],
    text: str,
    font: Any,
    text_rgba: Tuple[int, int, int, int],
    bg_rgba: Tuple[int, int, int, int],
    rim_rgba: Tuple[int, int, int, int],
    pad_x: int = 10,
    pad_y: int = 4,
    align_right: bool = False,
) -> Tuple[int, int, int, int]:
    """Draw a crisp Apple frosted pill badge and return its (x0, y0, x1, y1) box."""
    shaped = _shape_text_for_pil(text)
    ov = Image.new("RGBA", canvas.size, (0, 0, 0, 0))
    d = ImageDraw.Draw(ov)
    tw = int(round(d.textlength(shaped, font=font)))
    bbox = d.textbbox((0, 0), shaped, font=font)
    th = max(12, bbox[3] - bbox[1])
    pw = tw + pad_x * 2
    ph = th + pad_y * 2
    x0 = xy[0] - pw if align_right else xy[0]
    y0 = xy[1]
    x1, y1 = x0 + pw, y0 + ph
    d.rounded_rectangle([x0, y0, x1, y1], radius=ph // 2, fill=bg_rgba, outline=rim_rgba, width=1)
    d.text((x0 + pad_x, y0 + pad_y - bbox[1]), shaped, font=font, fill=text_rgba)
    canvas.alpha_composite(ov)
    return x0, y0, x1, y1


def _draw_sf_icon_badge(
    canvas: "Image.Image",
    cx: int,
    cy: int,
    radius: int,
    accent_rgb: Tuple[int, int, int],
    kind: str = "trend",
    alpha_scale: float = 1.0,
) -> None:
    """Draw a minimal Apple SF-style circular icon badge (trend / calc / spark / bell / ring)."""
    ov = Image.new("RGBA", canvas.size, (0, 0, 0, 0))
    d = ImageDraw.Draw(ov)
    bg_a = int(round(46 * alpha_scale))
    rim_a = int(round(110 * alpha_scale))
    fg_a = int(round(245 * alpha_scale))
    d.ellipse([cx - radius, cy - radius, cx + radius, cy + radius], fill=(*accent_rgb, bg_a), outline=(*accent_rgb, rim_a), width=1)

    r_in = max(4, int(round(radius * 0.45)))
    fg = (*accent_rgb, fg_a)
    if kind == "trend":
        pts = [(cx - r_in, cy + r_in // 2), (cx - r_in // 4, cy - r_in // 5), (cx + r_in // 5, cy + r_in // 5), (cx + r_in, cy - r_in // 2)]
        d.line(pts, fill=fg, width=2)
        d.line([(cx + r_in - 4, cy - r_in // 2), (cx + r_in, cy - r_in // 2), (cx + r_in, cy - r_in // 2 + 4)], fill=fg, width=2)
    elif kind == "spark":
        d.line([(cx, cy - r_in), (cx, cy + r_in)], fill=fg, width=2)
        d.line([(cx - r_in, cy), (cx + r_in, cy)], fill=fg, width=2)
        d.ellipse([cx - 2, cy - 2, cx + 2, cy + 2], fill=(255, 255, 255, fg_a))
    elif kind == "check":
        d.line([(cx - r_in, cy), (cx - r_in // 4, cy + r_in // 2), (cx + r_in, cy - r_in // 2)], fill=fg, width=2)
    else:  # calc / dot
        d.ellipse([cx - 4, cy - 4, cx + 4, cy + 4], fill=fg)
    canvas.alpha_composite(ov)


def _build_apple_glass_panel(
    total_w: int,
    total_h: int,
    pad: int,
    card_w: int,
    card_h: int,
    accent_rgb: Tuple[int, int, int],
    radius: int = 24,
    has_backdrop_blur: bool = True,
) -> "Image.Image":
    """
    Build an authentic Apple UI / visionOS frosted glass panel:
      - Soft wide ambient shadow + tight contact shadow (zero clipping)
      - Subtle vertical dark frosted glass gradient (translucent when FFmpeg backdrop blur is active)
      - Subtle top specular sheen
      - 1px top-lit inner gradient rim fading smoothly from top (0.42 alpha) to bottom (0.08 alpha)
      - ZERO thick side bars, ZERO corner HUD L-brackets
    """
    base = Image.new("RGBA", (total_w, total_h), (0, 0, 0, 0))
    x0, y0, x1, y1 = pad, pad, pad + card_w - 1, pad + card_h - 1

    # 1. Soft diffused Apple ambient drop shadow (y+12, blur=20) + subtle contact shadow
    sh_amb = Image.new("RGBA", (total_w, total_h), (0, 0, 0, 0))
    ImageDraw.Draw(sh_amb).rounded_rectangle([x0, y0 + 10, x1, y1 + 10], radius=radius, fill=(4, 6, 12, 118))
    sh_amb = sh_amb.filter(ImageFilter.GaussianBlur(radius=18))
    sh_cnt = Image.new("RGBA", (total_w, total_h), (0, 0, 0, 0))
    ImageDraw.Draw(sh_cnt).rounded_rectangle([x0, y0 + 3, x1, y1 + 3], radius=radius, fill=(0, 0, 0, 95))
    sh_cnt = sh_cnt.filter(ImageFilter.GaussianBlur(radius=4))
    base.alpha_composite(sh_amb)
    base.alpha_composite(sh_cnt)

    # 2. Translucent frosted glass interior (translucent so live FFmpeg backdrop blur shines through!)
    glass = Image.new("RGBA", (total_w, total_h), (0, 0, 0, 0))
    fill_top = (28, 30, 38, 168 if has_backdrop_blur else 218)
    fill_bot = (16, 18, 24, 188 if has_backdrop_blur else 232)

    # Build smooth vertical glass gradient clipped by squircle mask
    mask = Image.new("L", (total_w, total_h), 0)
    ImageDraw.Draw(mask).rounded_rectangle([x0, y0, x1, y1], radius=radius, fill=255)

    grad = Image.new("RGBA", (total_w, total_h), (0, 0, 0, 0))
    gd = ImageDraw.Draw(grad)
    span = max(1, y1 - y0)
    for yy in range(y0, y1 + 1):
        f = (yy - y0) / float(span)
        # Subtle top specular lift on top 25% of glass
        spec = max(0.0, 1.0 - f * 3.6) * 14.0
        r = int(round(fill_top[0] * (1 - f) + fill_bot[0] * f + spec))
        g = int(round(fill_top[1] * (1 - f) + fill_bot[1] * f + spec))
        b = int(round(fill_top[2] * (1 - f) + fill_bot[2] * f + spec))
        a = int(round(fill_top[3] * (1 - f) + fill_bot[3] * f))
        gd.line([(x0, yy), (x1, yy)], fill=(min(255, r), min(255, g), min(255, b), a))

    glass.paste(grad, (0, 0), mask)
    base.alpha_composite(glass)

    # 3. 1px Top-Lit Apple Glass Rim (bright 0.40 alpha top -> 0.08 alpha bottom)
    rim_mask = Image.new("L", (total_w, total_h), 0)
    ImageDraw.Draw(rim_mask).rounded_rectangle([x0, y0, x1, y1], radius=radius, outline=255, width=1)
    rim_grad = Image.new("RGBA", (total_w, total_h), (0, 0, 0, 0))
    rgd = ImageDraw.Draw(rim_grad)
    for yy in range(y0, y1 + 1):
        f = (yy - y0) / float(span)
        # Top edge luminous white, fading gracefully to subtle bottom edge
        ra = int(round(112 * ((1.0 - f) ** 1.35) + 22))
        rgd.line([(x0, yy), (x1, yy)], fill=(255, 255, 255, min(255, ra)))
    rim_layer = Image.new("RGBA", (total_w, total_h), (0, 0, 0, 0))
    rim_layer.paste(rim_grad, (0, 0), rim_mask)
    base.alpha_composite(rim_layer)

    return base


def _write_squircle_blur_mask(
    mask_path: Path,
    total_w: int,
    total_h: int,
    pad: int,
    card_w: int,
    card_h: int,
    radius: int,
) -> Path:
    """Write a crisp L-mode squircle mask PNG used by FFmpeg alphamerge for live backdrop blur."""
    mask = Image.new("L", (total_w, total_h), 0)
    ImageDraw.Draw(mask).rounded_rectangle(
        [pad, pad, pad + card_w - 1, pad + card_h - 1],
        radius=radius,
        fill=255,
    )
    mask_path.parent.mkdir(parents=True, exist_ok=True)
    mask.save(mask_path, format="PNG")
    return mask_path


def _draw_particles(
    canvas: "Image.Image",
    t: float,
    bounds: Tuple[int, int, int, int],
    color_rgb: Tuple[int, int, int],
    count: int = 16,
    burst_t: Optional[float] = None,
    burst_origin: Optional[Tuple[int, int]] = None,
    seed_offset: int = 0,
) -> None:
    """Draw delicate, tasteful luminous bokeh motes (restrained Apple Keynote feel)."""
    x0, y0, x1, y1 = bounds
    bw = max(20, x1 - x0)
    bh = max(20, y1 - y0)
    p_layer = Image.new("RGBA", canvas.size, (0, 0, 0, 0))
    dp = ImageDraw.Draw(p_layer)

    for i in range(count):
        h1 = ((i + 1 + seed_offset) * 0.6180339887) % 1.0
        h2 = ((i + 1 + seed_offset) * 0.3819660113) % 1.0
        h3 = ((i + 1 + seed_offset) * 0.7548776662) % 1.0
        px = x0 + int(round(((h1 + t * (0.03 + 0.02 * h3)) % 1.0) * bw))
        py = y0 + int(round(((h2 - t * (0.04 + 0.03 * h1)) % 1.0) * bh))
        rad = 1.4 + 2.2 * h3
        twinkle = 0.35 + 0.65 * math.sin(t * (2.2 + h1 * 2.6) + i * 1.7)
        alpha = int(round(105 * twinkle))
        r_i = max(1, int(round(rad)))
        dp.ellipse([px - r_i, py - r_i, px + r_i, py + r_i], fill=(*color_rgb, alpha))
        if rad > 2.6:
            dp.ellipse([px - 1, py - 1, px + 1, py + 1], fill=(255, 255, 255, min(255, alpha + 65)))

    if burst_t is not None and burst_origin is not None and 0.0 <= (t - burst_t) <= 0.65:
        dt = t - burst_t
        prog = _soft_land(dt / 0.65)
        fade = max(0.0, 1.0 - (dt / 0.65) ** 1.4)
        bx, by = burst_origin
        for k in range(12):
            ang = (k / 12.0) * 2.0 * math.pi + 0.23
            dist = (16.0 + 54.0 * (0.5 + 0.5 * ((k * 0.37) % 1.0))) * prog
            sx = int(round(bx + math.cos(ang) * dist))
            sy = int(round(by + math.sin(ang) * dist * 0.65))
            sr = max(1, int(round(2.8 * fade)))
            sa = int(round(190 * fade))
            dp.ellipse([sx - sr, sy - sr, sx + sr, sy + sr], fill=(*color_rgb, sa))

    soft = p_layer.filter(ImageFilter.GaussianBlur(radius=1.3))
    canvas.alpha_composite(soft)
    canvas.alpha_composite(p_layer)


def _apply_frame_alpha(frame: "Image.Image", factor: float) -> "Image.Image":
    if factor >= 0.995:
        return frame
    if factor <= 0.005:
        return Image.new("RGBA", frame.size, (0, 0, 0, 0))
    r, g, b, a = frame.split()
    a = a.point(lambda p: int(round(p * factor)))
    return Image.merge("RGBA", (r, g, b, a))


def _pick_apple_accent(design: str, highlight_hex: str, accent_hex: str) -> Tuple[int, int, int]:
    """Select clean Apple semantic accent hue without harsh neon clash."""
    hl = hex_to_rgb(highlight_hex) if highlight_hex else APPLE_AMBER
    ac = hex_to_rgb(accent_hex) if accent_hex else APPLE_BLUE
    if design == "animated_growth_chart":
        return APPLE_GREEN if hl == (234, 179, 8) else hl
    if design == "apple_kpi_ring":
        return APPLE_MINT if hl == (234, 179, 8) else hl
    if design == "apple_notification":
        return APPLE_BLUE
    if design == "particle_highlight":
        return hl if hl != (185, 28, 28) else APPLE_AMBER
    return hl if sum(hl) > 220 else (ac if sum(ac) > 220 else APPLE_BLUE)


# ---------------------------------------------------------------------------
# Main 30fps RGBA Overlay Renderer
# ---------------------------------------------------------------------------

def render_animated_studio_mg_mov(
    output_mov: Path,
    design: str,
    width: int,
    height: int,
    fps: int,
    duration_sec: float,
    accent_hex: str = "#0A84FF",
    highlight_hex: str = "#FFD60A",
    label: str = "",
    headline: str = "",
    excerpt: str = "",
    extra: Optional[Dict[str, Any]] = None,
    font_bold: Optional[Path] = None,
    font_regular: Optional[Path] = None,
    beat_index: int = 1,
    mask_output_png: Optional[Path] = None,
) -> Tuple[int, int, int, int, int, int]:
    """
    Render a genuine 30fps RGBA Apple UI motion graphic `.mov` (`qtrle` piped from Pillow).
    Returns `(total_w, total_h, pad, card_w, card_h, radius)`.
    """
    if not HAS_PIL:
        raise RuntimeError("Pillow is required for animated studio motion graphics.")
    ffmpeg_bin = shutil.which("ffmpeg")
    if not ffmpeg_bin:
        raise RuntimeError("ffmpeg binary not found on PATH.")

    extra = extra or {}
    scale = min(width / 1920.0, height / 1080.0)
    pad = int(round(44 * max(0.75, scale)))

    # Tight, well-proportioned Apple UI card dimensions (zero oversized empty void)
    if design == "calculation_visual":
        card_w = max(460, int(round(620 * scale)))
        card_h = max(230, int(round(296 * scale)))
    elif design == "animated_comparison":
        card_w = max(460, int(round(620 * scale)))
        card_h = max(188, int(round(238 * scale)))
    elif design == "animated_growth_chart":
        card_w = max(420, int(round(560 * scale)))
        card_h = max(216, int(round(278 * scale)))
    elif design == "animated_timeline":
        card_w = max(480, int(round(700 * scale)))
        card_h = max(144, int(round(188 * scale)))
    elif design == "particle_highlight":
        card_w = max(430, int(round(600 * scale)))
        card_h = max(168, int(round(218 * scale)))
    elif design == "apple_notification":
        card_w = max(460, int(round(620 * scale)))
        card_h = max(92, int(round(112 * scale)))
    elif design == "apple_kpi_ring":
        card_w = max(360, int(round(450 * scale)))
        card_h = max(150, int(round(186 * scale)))
    else:  # number_counter
        card_w = max(360, int(round(470 * scale)))
        card_h = max(152, int(round(192 * scale)))

    total_w = int(round((card_w + pad * 2) / 2.0) * 2)
    total_h = int(round((card_h + pad * 2) / 2.0) * 2)
    x0, y0, x1, y1 = pad, pad, pad + card_w - 1, pad + card_h - 1
    s_card = card_w / 520.0
    radius = (card_h // 2) if design == "apple_notification" else max(18, int(round(26 * s_card)))

    hl_rgb = _pick_apple_accent(design, highlight_hex, accent_hex)
    ac_rgb = hex_to_rgb(accent_hex) if accent_hex else APPLE_BLUE

    # Pre-build crisp Apple frosted glass backplate ONCE (plus optional FFmpeg blur mask)
    has_blur = mask_output_png is not None
    backplate = _build_apple_glass_panel(
        total_w, total_h, pad, card_w, card_h, hl_rgb,
        radius=radius,
        has_backdrop_blur=has_blur,
    )
    if mask_output_png is not None:
        _write_squircle_blur_mask(mask_output_png, total_w, total_h, pad, card_w, card_h, radius)

    n_frames = max(24, int(round(duration_sec * fps)))
    dur = max(1.0, duration_sec)
    in_dur = 0.24
    out_dur = 0.26
    out_start = max(in_dur + 0.4, dur - out_dur)

    # Pre-resolve fonts once per clip (include extra JSON so ₹ / Devanagari glyphs always resolve!)
    extra_txt = json.dumps(extra, ensure_ascii=False) if extra else ""
    all_txt = f"{label} {headline} {excerpt} {extra_txt}"
    f_lbl = _resolve_pil_font(max(13, int(round(15 * s_card))), label or all_txt or "Metric", preferred=font_bold, bold=True)
    f_pill = _resolve_pil_font(max(11, int(round(13 * s_card))), all_txt or "LIVE", preferred=font_bold, bold=True)
    f_big = _resolve_pil_font(max(32, int(round(52 * s_card))), headline or all_txt or "100", preferred=font_bold, bold=True, condensed=False)
    f_med = _resolve_pil_font(max(18, int(round(25 * s_card))), all_txt or "Text", preferred=font_bold, bold=True)
    f_sub = _resolve_pil_font(max(13, int(round(16 * s_card))), all_txt or "Detail", preferred=font_regular or font_bold, bold=False)
    f_sm = _resolve_pil_font(max(11, int(round(13 * s_card))), all_txt or "2025", preferred=font_bold, bold=True)

    prefix, target_val, suffix, decimals = _parse_numeric_headline(headline or excerpt or "100")
    if design == "calculation_visual":
        raw_steps = extra.get("steps")
        if not isinstance(raw_steps, list) or not raw_steps:
            raw_steps = [
                {"label": _clean_apple_label(label) or "Base Unit", "value": str(extra.get("base_value") or headline or "₹500 / mo")},
                {"op": str(extra.get("operator") or "×"), "label": _clean_apple_label(str(extra.get("factor_label") or "Multiplier")), "value": str(extra.get("factor_value") or "12 × 10 Years")},
            ]
        result_label = _clean_apple_label(str(extra.get("result_label") or "Total Impact"), 28)
        result_text = str(extra.get("result_value") or headline or "₹60,000")
        r_pre, r_val, r_suf, r_dec = _parse_numeric_headline(result_text)

    output_mov.parent.mkdir(parents=True, exist_ok=True)
    cmd = [
        ffmpeg_bin, "-y",
        "-f", "rawvideo", "-pix_fmt", "rgba", "-s", f"{total_w}x{total_h}", "-r", str(fps), "-i", "pipe:0",
        "-c:v", "qtrle", "-pix_fmt", "argb",
        str(output_mov),
    ]
    proc = subprocess.Popen(cmd, stdin=subprocess.PIPE, stdout=subprocess.DEVNULL, stderr=subprocess.PIPE)
    assert proc.stdin is not None

    try:
        for fi in range(n_frames):
            t = fi / float(fps)
            a_in = _soft_in_out(t / in_dur) if t < in_dur else 1.0
            a_out = _soft_in_out((dur - t) / out_dur) if t > out_start else 1.0
            env_a = max(0.0, min(1.0, a_in * a_out))

            frame = backplate.copy()
            dr = ImageDraw.Draw(frame)
            tx = x0 + int(round(24 * s_card))
            rx_end = x1 - int(round(24 * s_card))
            max_w = max(120, rx_end - tx)

            # ------------------------------------------------------------------
            # 1. APPLE STOCKS / KPI FROSTED WIDGET
            # ------------------------------------------------------------------
            if design == "number_counter":
                count_span = min(1.35, max(0.75, dur * 0.48))
                p_cnt = _soft_land(max(0.0, (t - 0.10) / count_span))
                cur_val = target_val * p_cnt
                disp = _format_number(prefix, cur_val, suffix, decimals)
                lock_t = 0.10 + count_span

                y_c = y0 + int(round(18 * s_card))
                badge_r = max(11, int(round(14 * s_card)))
                _draw_sf_icon_badge(frame, tx + badge_r, y_c + badge_r - 1, badge_r, hl_rgb, kind="trend")

                lbl_clean = _clean_apple_label(label or "Key Metric", 26)
                _draw_apple_text(frame, (tx + badge_r * 2 + int(round(10 * s_card)), y_c + int(round(4 * s_card))), lbl_clean, f_lbl, (*APPLE_SUBTEXT, 195), shadow_alpha=90)

                # Right-aligned Apple trend/status pill
                pill_txt = str(extra.get("badge") or "VERIFIED")
                pill_p = _snap_settle(max(0.0, (t - 0.16) / 0.28))
                if pill_p > 0.05:
                    _draw_pill_badge(
                        frame, (rx_end, y_c + 1), pill_txt, f_pill,
                        (*hl_rgb, int(245 * pill_p)),
                        (*hl_rgb, int(36 * pill_p)),
                        (*hl_rgb, int(92 * pill_p)),
                        pad_x=9, pad_y=3, align_right=True,
                    )

                y_c += badge_r * 2 + int(round(12 * s_card))

                # Hero metric with tight Apple tracking feel
                f_num = f_big
                nsz = int(round(52 * s_card))
                while nsz > 24 and dr.textlength(_shape_text_for_pil(disp), font=f_num) > max_w:
                    nsz -= 4
                    f_num = _resolve_pil_font(nsz, disp, preferred=font_bold, bold=True)

                glow_a = int(round(95 * max(0.0, 1.0 - abs(t - lock_t) * 2.4))) if t >= lock_t - 0.12 else 0
                _draw_apple_text(frame, (tx, y_c), disp, f_num, (*APPLE_TEXT, 255), glow_rgb=hl_rgb, glow_alpha=glow_a, shadow_alpha=120)
                y_c += nsz + int(round(12 * s_card))

                # Slim 4px Apple rounded pill progress track (no clunky knob!)
                bar_h = max(4, int(round(5 * s_card)))
                bar_ov = Image.new("RGBA", frame.size, (0, 0, 0, 0))
                bar_d = ImageDraw.Draw(bar_ov)
                bar_d.rounded_rectangle([tx, y_c, rx_end, y_c + bar_h], radius=bar_h // 2, fill=(255, 255, 255, 34))
                fill_w = max(bar_h, int(round((rx_end - tx) * p_cnt)))
                bar_d.rounded_rectangle([tx, y_c, tx + fill_w, y_c + bar_h], radius=bar_h // 2, fill=(*hl_rgb, 240))
                frame.alpha_composite(bar_ov)
                y_c += bar_h + int(round(11 * s_card))

                if excerpt:
                    for ln in _wrap_text_to_width(dr, excerpt, f_sub, max_w, max_lines=1):
                        if y_c + 16 <= y1 - 12:
                            _draw_apple_text(frame, (tx, y_c), ln, f_sub, (*APPLE_SUBTEXT, 175), shadow_alpha=80)

            # ------------------------------------------------------------------
            # 2. MACOS SPOTLIGHT / CALCULATOR FINANCIAL SHEET
            # ------------------------------------------------------------------
            elif design == "calculation_visual":
                res_start = min(1.25, dur * 0.42)
                res_span = min(0.95, max(0.50, dur * 0.28))
                p_res = _soft_land(max(0.0, (t - res_start) / res_span))

                y_c = y0 + int(round(18 * s_card))
                hdr = _clean_apple_label(label or "Financial Breakdown", 32)
                _draw_apple_text(frame, (tx, y_c + 3), hdr, f_lbl, (*APPLE_SUBTEXT, 185), shadow_alpha=80)
                _draw_pill_badge(
                    frame, (rx_end, y_c), "Calculation", f_pill,
                    (*APPLE_SUBTEXT, 210), (255, 255, 255, 22), (255, 255, 255, 52),
                    pad_x=9, pad_y=3, align_right=True,
                )
                y_c += int(round(32 * s_card))

                # Subtle macOS hairline header divider
                sep_ov = Image.new("RGBA", frame.size, (0, 0, 0, 0))
                ImageDraw.Draw(sep_ov).line([(tx, y_c), (rx_end, y_c)], fill=(255, 255, 255, 28), width=1)
                frame.alpha_composite(sep_ov)
                y_c += int(round(12 * s_card))

                row_h = int(round(44 * s_card))
                for ri, st_item in enumerate(raw_steps[:3]):
                    r_st = 0.10 + ri * 0.28
                    rp = _snap_settle(max(0.0, (t - r_st) / 0.36))
                    if rp <= 0.02:
                        y_c += row_h
                        continue
                    dy = int(round((1.0 - rp) * 14 * s_card))
                    ra = int(round(255 * _soft_in_out(min(1.0, (t - r_st) / 0.20))))
                    op_sym = str(st_item.get("op") or "").strip()
                    rx_txt = tx
                    if op_sym:
                        # Subtle Apple tinted glass operator pill
                        pr = max(11, int(round(13 * s_card)))
                        op_ov = Image.new("RGBA", frame.size, (0, 0, 0, 0))
                        od = ImageDraw.Draw(op_ov)
                        od.ellipse([rx_txt, y_c + dy + 2, rx_txt + pr * 2, y_c + dy + 2 + pr * 2], fill=(255, 255, 255, int(28 * (ra / 255.0))), outline=(255, 255, 255, int(72 * (ra / 255.0))), width=1)
                        frame.alpha_composite(op_ov)
                        ow = int(round(dr.textlength(op_sym, font=f_lbl)))
                        _draw_apple_text(frame, (rx_txt + pr - ow // 2, y_c + dy + 5), op_sym, f_lbl, (*hl_rgb, ra), shadow_alpha=70)
                        rx_txt += pr * 2 + int(round(10 * s_card))

                    r_lbl = _clean_apple_label(str(st_item.get("label") or ""), 28)
                    r_val_s = str(st_item.get("value") or "")[:24]
                    _draw_apple_text(frame, (rx_txt, y_c + dy + 5), r_lbl, f_sub, (*APPLE_SUBTEXT, int(ra * 0.78)), shadow_alpha=75)
                    vw = int(round(dr.textlength(_shape_text_for_pil(r_val_s), font=f_med)))
                    _draw_apple_text(frame, (rx_end - vw, y_c + dy), r_val_s, f_med, (*APPLE_TEXT, ra), shadow_alpha=95)
                    y_c += row_h

                # Inset Apple frosted result pill
                if t >= res_start:
                    res_p = _snap_settle((t - res_start) / 0.34)
                    res_a = int(round(255 * _soft_in_out(min(1.0, (t - res_start) / 0.22))))
                    res_dy = int(round((1.0 - res_p) * 12 * s_card))
                    box_y0 = y_c + res_dy
                    box_y1 = y1 - int(round(18 * s_card)) + res_dy
                    if box_y1 > box_y0 + 30:
                        res_ov = Image.new("RGBA", frame.size, (0, 0, 0, 0))
                        ImageDraw.Draw(res_ov).rounded_rectangle(
                            [tx - 4, box_y0, rx_end + 4, box_y1],
                            radius=max(12, int(round(16 * s_card))),
                            fill=(*hl_rgb, int(34 * (res_a / 255.0))),
                            outline=(*hl_rgb, int(115 * (res_a / 255.0))),
                            width=1,
                        )
                        frame.alpha_composite(res_ov)
                        mid_ry = (box_y0 + box_y1) // 2
                        _draw_sf_icon_badge(frame, tx + 18, mid_ry, max(10, int(round(12 * s_card))), hl_rgb, kind="check", alpha_scale=res_a / 255.0)
                        _draw_apple_text(frame, (tx + 40, mid_ry - int(round(9 * s_card))), result_label, f_lbl, (*hl_rgb, res_a), shadow_alpha=85)
                        cur_ans = _format_number(r_pre, r_val * p_res, r_suf, r_dec)
                        f_ans = _resolve_pil_font(max(22, int(round(34 * s_card))), cur_ans, preferred=font_bold, bold=True)
                        aw = int(round(dr.textlength(_shape_text_for_pil(cur_ans), font=f_ans)))
                        _draw_apple_text(
                            frame,
                            (rx_end - 8 - aw, mid_ry - int(round(19 * s_card))),
                            cur_ans,
                            f_ans,
                            (*APPLE_TEXT, res_a),
                            glow_rgb=hl_rgb,
                            glow_alpha=int(round(90 * (res_a / 255.0))),
                            shadow_alpha=110,
                        )

            # ------------------------------------------------------------------
            # 3. APPLE KEYNOTE / VISIONOS GLASS SPOTLIGHT CALLOUT
            # ------------------------------------------------------------------
            elif design == "particle_highlight":
                _draw_particles(
                    frame, t, (x0 + 6, y0 + 6, x1 - 6, y1 - 6), hl_rgb, count=18,
                    seed_offset=beat_index * 13,
                )
                # Subtle diagonal glass specular sweep across card
                sweep_p = (t / max(1.4, dur * 0.90)) % 1.0
                sx = x0 + int(round(sweep_p * card_w))
                sheen = Image.new("RGBA", frame.size, (0, 0, 0, 0))
                ImageDraw.Draw(sheen).polygon(
                    [(sx - 24, y0 + 2), (sx + 20, y0 + 2), (sx - 26, y1 - 2), (sx - 70, y1 - 2)],
                    fill=(255, 255, 255, 22),
                )
                sheen = sheen.filter(ImageFilter.GaussianBlur(radius=10))
                mask_clip = Image.new("L", frame.size, 0)
                ImageDraw.Draw(mask_clip).rounded_rectangle([x0, y0, x1, y1], radius=radius, fill=255)
                sheen_clipped = Image.new("RGBA", frame.size, (0, 0, 0, 0))
                sheen_clipped.paste(sheen, (0, 0), mask_clip)
                frame.alpha_composite(sheen_clipped)

                y_c = y0 + int(round(22 * s_card))
                if label:
                    badge_r = max(9, int(round(11 * s_card)))
                    _draw_sf_icon_badge(frame, tx + badge_r, y_c + badge_r - 2, badge_r, hl_rgb, kind="spark")
                    _draw_apple_text(frame, (tx + badge_r * 2 + 10, y_c + 1), _clean_apple_label(label, 32), f_lbl, (*hl_rgb, 240), shadow_alpha=85)
                    y_c += badge_r * 2 + int(round(12 * s_card))

                main_txt = (headline or excerpt or "Key Insight").strip()
                f_h = _resolve_pil_font(max(22, int(round(31 * s_card))), main_txt, preferred=font_bold, bold=True)
                lines = _wrap_text_to_width(dr, main_txt, f_h, max_w, max_lines=2)
                for li, ln in enumerate(lines):
                    st_l = 0.08 + li * 0.14
                    lp = _snap_settle(max(0.0, (t - st_l) / 0.34))
                    la = int(round(255 * _soft_in_out(min(1.0, (t - st_l) / 0.20))))
                    dy = int(round((1.0 - lp) * 14 * s_card))
                    if la > 4:
                        # Apple Keynote style: crisp white headline, last line / emphasis words tinted in Apple accent (zero yellow box!)
                        col_ln = (*hl_rgb, la) if (li == len(lines) - 1 and len(lines) > 1) else (*APPLE_TEXT, la)
                        _draw_apple_text(frame, (tx, y_c + dy), ln, f_h, col_ln, glow_rgb=hl_rgb if li == len(lines) - 1 else None, glow_alpha=int(55 * lp), shadow_alpha=110)
                    y_c += int(round(38 * s_card))

                if excerpt and excerpt != main_txt:
                    ep = _soft_in_out(max(0.0, (t - 0.32) / 0.28))
                    ea = int(round(190 * ep))
                    if ea > 4:
                        for ln in _wrap_text_to_width(dr, excerpt, f_sub, max_w, max_lines=2):
                            if y_c + 18 <= y1 - 12:
                                _draw_apple_text(frame, (tx, y_c), ln, f_sub, (*APPLE_SUBTEXT, ea), shadow_alpha=80)
                                y_c += int(round(21 * s_card))

            # ------------------------------------------------------------------
            # 4. APPLE STOCKS SMOOTH SPLINE GROWTH CHART
            # ------------------------------------------------------------------
            elif design == "animated_growth_chart":
                y_c = y0 + int(round(18 * s_card))
                lbl_clean = _clean_apple_label(label or "Market Growth", 28)
                _draw_apple_text(frame, (tx, y_c + 2), lbl_clean, f_lbl, (*APPLE_SUBTEXT, 195), shadow_alpha=80)
                trend_badge = str(extra.get("trend") or "UPTREND").replace("↗", "+").strip()
                _draw_pill_badge(
                    frame, (rx_end, y_c), trend_badge, f_pill,
                    (*hl_rgb, 245), (*hl_rgb, 36), (*hl_rgb, 96),
                    pad_x=9, pad_y=3, align_right=True,
                )
                y_c += int(round(24 * s_card))

                if headline:
                    _draw_apple_text(frame, (tx, y_c), headline[:32], f_med, (*APPLE_TEXT, 255), shadow_alpha=100)
                    y_c += int(round(34 * s_card))

                gx0, gx1 = tx, rx_end
                gy0, gy1 = y_c + 6, y1 - int(round(20 * s_card))
                grid_ov = Image.new("RGBA", frame.size, (0, 0, 0, 0))
                grid_d = ImageDraw.Draw(grid_ov)
                for gi in range(3):
                    gy = gy0 + int(round((gy1 - gy0) * gi / 2.0))
                    grid_d.line([gx0, gy, gx1, gy], fill=(255, 255, 255, 24), width=1)
                frame.alpha_composite(grid_ov)

                pts_raw = extra.get("points") or [0.08, 0.14, 0.21, 0.35, 0.54, 0.77, 0.96]
                ctrl_pts = [
                    (
                        gx0 + (gx1 - gx0) * (pi / max(1, len(pts_raw) - 1)),
                        gy1 - (gy1 - gy0) * max(0.05, min(0.96, float(v))),
                    )
                    for pi, v in enumerate(pts_raw)
                ]
                smooth_pts = _catmull_rom_spline(ctrl_pts, samples_per_seg=10)
                draw_p = _soft_land(max(0.0, (t - 0.12) / min(1.55, dur * 0.56)), k=3.0)
                max_idx = max(1, int(round(draw_p * (len(smooth_pts) - 1))))
                cur_pts = smooth_pts[: max_idx + 1]

                if len(cur_pts) >= 2:
                    # Smooth vertical alpha gradient under curve (pure Apple Stocks look)
                    hx_f, hy_f = cur_pts[-1]
                    hx, hy = int(round(hx_f)), int(round(hy_f))
                    area_poly = [(gx0, gy1), *cur_pts, (hx_f, gy1)]
                    area_mask = Image.new("L", frame.size, 0)
                    ImageDraw.Draw(area_mask).polygon(area_poly, fill=255)
                    area_grad = Image.new("RGBA", frame.size, (0, 0, 0, 0))
                    agd = ImageDraw.Draw(area_grad)
                    g_span = max(1, gy1 - gy0)
                    for yy in range(gy0, gy1 + 1):
                        f = (yy - gy0) / float(g_span)
                        aa = int(round(78 * ((1.0 - f) ** 1.4)))
                        agd.line([(gx0, yy), (gx1, yy)], fill=(*hl_rgb, aa))
                    area_clipped = Image.new("RGBA", frame.size, (0, 0, 0, 0))
                    area_clipped.paste(area_grad, (0, 0), area_mask)
                    frame.alpha_composite(area_clipped)

                    # Soft bloom + crisp spline stroke
                    gl_line = Image.new("RGBA", frame.size, (0, 0, 0, 0))
                    ImageDraw.Draw(gl_line).line(cur_pts, fill=(*hl_rgb, 130), width=max(5, int(round(6 * s_card))))
                    gl_line = gl_line.filter(ImageFilter.GaussianBlur(radius=4))
                    frame.alpha_composite(gl_line)

                    ln_ov = Image.new("RGBA", frame.size, (0, 0, 0, 0))
                    ld = ImageDraw.Draw(ln_ov)
                    ld.line([(hx, gy0), (hx, gy1)], fill=(255, 255, 255, 38), width=1)
                    ld.line(cur_pts, fill=(*hl_rgb, 252), width=max(3, int(round(3.2 * s_card))))
                    # Pulsing head halo + crisp white dot
                    pulse_r = 9 + int(round(3 * math.sin(t * 5.0)))
                    ld.ellipse([hx - pulse_r, hy - pulse_r, hx + pulse_r, hy + pulse_r], fill=(*hl_rgb, 60))
                    ld.ellipse([hx - 5, hy - 5, hx + 5, hy + 5], fill=(255, 255, 255, 255), outline=(*hl_rgb, 255), width=2)
                    frame.alpha_composite(ln_ov)

            # ------------------------------------------------------------------
            # 5. APPLE KEYNOTE NESTED SPLIT-GLASS COMPARISON CARDS
            # ------------------------------------------------------------------
            elif design == "animated_comparison":
                p_fill = _soft_land(max(0.0, (t - 0.14) / min(1.20, dur * 0.44)))
                left_pct = float(extra.get("left_pct", 0.36))
                right_pct = float(extra.get("right_pct", 0.90))
                left_t = _clean_apple_label(str(extra.get("left_title") or label or "Baseline"), 22)
                right_t = _clean_apple_label(str(extra.get("right_title") or "Actual"), 22)
                left_v = str(extra.get("left_value") or (headline.split(" vs ")[0] if " vs " in headline.lower() else headline))[:22]
                right_v = str(extra.get("right_value") or (headline.split(" vs ")[1] if " vs " in headline.lower() else excerpt))[:22]

                gap = int(round(12 * s_card))
                sub_w = (max_w - gap) // 2
                sy0 = y0 + int(round(18 * s_card))
                sy1 = y1 - int(round(18 * s_card))
                lx0, lx1 = tx, tx + sub_w
                rx0, rx1 = lx1 + gap, rx_end

                col_l = APPLE_TEAL
                col_r = APPLE_RED if ac_rgb == (185, 28, 28) else hl_rgb

                # Two nested frosted sub-cards (clean Apple bento comparison — NO yellow VS circle!)
                sub_ov = Image.new("RGBA", frame.size, (0, 0, 0, 0))
                sd = ImageDraw.Draw(sub_ov)
                sub_r = max(12, int(round(16 * s_card)))
                sd.rounded_rectangle([lx0, sy0, lx1, sy1], radius=sub_r, fill=(255, 255, 255, 18), outline=(255, 255, 255, 42), width=1)
                sd.rounded_rectangle([rx0, sy0, rx1, sy1], radius=sub_r, fill=(*col_r, 24), outline=(*col_r, 95), width=1)
                frame.alpha_composite(sub_ov)

                pad_in = int(round(16 * s_card))
                _draw_apple_text(frame, (lx0 + pad_in, sy0 + int(round(16 * s_card))), left_t, f_lbl, (*col_l, 235), shadow_alpha=70)
                _draw_apple_text(frame, (rx0 + pad_in, sy0 + int(round(16 * s_card))), right_t, f_lbl, (*col_r, 245), shadow_alpha=70)

                ratio_tag = str(extra.get("ratio_badge") or "PEAK")
                rt_w = int(round(dr.textlength(_shape_text_for_pil(right_t), font=f_lbl)))
                pill_w_est = int(round(dr.textlength(ratio_tag, font=f_pill))) + 20
                if pad_in * 2 + rt_w + pill_w_est + 10 <= sub_w:
                    _draw_pill_badge(
                        frame, (rx1 - pad_in, sy0 + int(round(13 * s_card))), ratio_tag, f_pill,
                        (*col_r, 245), (*col_r, 34), (*col_r, 92),
                        pad_x=8, pad_y=2, align_right=True,
                    )

                _draw_apple_text(frame, (lx0 + pad_in, sy0 + int(round(50 * s_card))), left_v, f_med, (*APPLE_TEXT, 250), shadow_alpha=90)
                _draw_apple_text(frame, (rx0 + pad_in, sy0 + int(round(50 * s_card))), right_v, f_med, (*APPLE_TEXT, 255), glow_rgb=col_r, glow_alpha=45, shadow_alpha=95)

                by = sy1 - int(round(28 * s_card))
                bh = max(7, int(round(8 * s_card)))
                bar_w_sub = sub_w - pad_in * 2
                tr_ov = Image.new("RGBA", frame.size, (0, 0, 0, 0))
                tr_d = ImageDraw.Draw(tr_ov)
                tr_d.rounded_rectangle([lx0 + pad_in, by, lx0 + pad_in + bar_w_sub, by + bh], radius=bh // 2, fill=(255, 255, 255, 34))
                tr_d.rounded_rectangle([rx0 + pad_in, by, rx0 + pad_in + bar_w_sub, by + bh], radius=bh // 2, fill=(255, 255, 255, 34))
                tr_d.rounded_rectangle([lx0 + pad_in, by, lx0 + pad_in + max(bh, int(round(bar_w_sub * left_pct * p_fill))), by + bh], radius=bh // 2, fill=(*col_l, 240))
                tr_d.rounded_rectangle([rx0 + pad_in, by, rx0 + pad_in + max(bh, int(round(bar_w_sub * right_pct * p_fill))), by + bh], radius=bh // 2, fill=(*col_r, 245))
                frame.alpha_composite(tr_ov)

            # ------------------------------------------------------------------
            # 6. APPLE LIVE ACTIVITY HORIZONTAL MILESTONE STEPPER
            # ------------------------------------------------------------------
            elif design == "animated_timeline":
                milestones = extra.get("milestones") or [
                    {"year": "Origin", "label": ""},
                    {"year": headline[:18] or "Turning Point", "label": excerpt[:28]},
                    {"year": "Impact", "label": ""},
                ]
                if label:
                    _draw_apple_text(frame, (tx, y0 + int(round(16 * s_card))), _clean_apple_label(label, 34), f_lbl, (*APPLE_SUBTEXT, 190), shadow_alpha=70)

                lx0, lx1 = tx + 18, rx_end - 18
                ly = y0 + int(round(78 * s_card))
                line_p = _soft_land(max(0.0, (t - 0.12) / min(1.25, dur * 0.45)))
                tl_ov = Image.new("RGBA", frame.size, (0, 0, 0, 0))
                tl_d = ImageDraw.Draw(tl_ov)
                tl_d.rounded_rectangle([lx0, ly - 2, lx1, ly + 2], radius=2, fill=(255, 255, 255, 38))
                cur_lx = lx0 + int(round((lx1 - lx0) * line_p))
                if cur_lx > lx0 + 4:
                    tl_d.rounded_rectangle([lx0, ly - 2, cur_lx, ly + 2], radius=2, fill=(*hl_rgb, 245))
                frame.alpha_composite(tl_ov)

                cnt_m = max(2, min(4, len(milestones)))
                for mi in range(cnt_m):
                    frac = mi / float(cnt_m - 1)
                    nx = lx0 + int(round((lx1 - lx0) * frac))
                    reached = line_p >= frac - 0.02
                    node_ov = Image.new("RGBA", frame.size, (0, 0, 0, 0))
                    node_d = ImageDraw.Draw(node_ov)
                    if reached:
                        rip = max(0.0, min(1.0, (line_p - frac) * 3.0))
                        rr = int(round(9 + 12 * rip))
                        ra = int(round(130 * (1.0 - rip)))
                        if ra > 6:
                            node_d.ellipse([nx - rr, ly - rr, nx + rr, ly + rr], outline=(*hl_rgb, ra), width=2)
                    nr = 8 if mi == cnt_m - 1 or (cnt_m == 3 and mi == 1) else 6
                    ncol = (*hl_rgb, 255) if reached else (142, 142, 147, 190)
                    node_d.ellipse([nx - nr, ly - nr, nx + nr, ly + nr], fill=ncol, outline=(255, 255, 255, 240) if reached else None, width=2)
                    frame.alpha_composite(node_ov)
                    yr_s = str(milestones[mi].get("year") or "")[:16]
                    yw = int(round(dr.textlength(_shape_text_for_pil(yr_s), font=f_sm)))
                    _draw_apple_text(frame, (max(x0 + 14, min(x1 - yw - 14, nx - yw // 2)), ly + 16), yr_s, f_sm, (*APPLE_TEXT, 245 if reached else 130), shadow_alpha=75)

                if excerpt:
                    _draw_apple_text(frame, (tx, y1 - int(round(32 * s_card))), excerpt[:48], f_sub, (*APPLE_SUBTEXT, 185), shadow_alpha=70)

            # ------------------------------------------------------------------
            # 7. NEW: APPLE DYNAMIC ISLAND / MACOS NOTIFICATION BANNER
            # ------------------------------------------------------------------
            elif design == "apple_notification":
                mid_y = (y0 + y1) // 2
                badge_r = max(16, int(round(19 * s_card)))
                _draw_sf_icon_badge(frame, tx + badge_r, mid_y, badge_r, hl_rgb, kind="spark")
                txt_x = tx + badge_r * 2 + int(round(14 * s_card))
                noti_w = max(180, rx_end - txt_x)
                title_s = (headline or label or "Key Fact").strip()
                title_lines = _wrap_text_to_width(dr, title_s, f_med, noti_w, max_lines=1)
                sub_s = (excerpt or _clean_apple_label(label) or "").strip()
                sub_lines = _wrap_text_to_width(dr, sub_s, f_sub, noti_w, max_lines=1) if sub_s and sub_s != title_s else []
                _draw_apple_text(frame, (txt_x, y0 + int(round(17 * s_card))), title_lines[0] if title_lines else title_s[:36], f_med, (*APPLE_TEXT, 255), shadow_alpha=95)
                if sub_lines:
                    _draw_apple_text(frame, (txt_x, y0 + int(round(49 * s_card))), sub_lines[0], f_sub, (*APPLE_SUBTEXT, 185), shadow_alpha=75)

            # ------------------------------------------------------------------
            # 8. NEW: APPLE FITNESS / WATCH ACTIVITY RING KPI WIDGET
            # ------------------------------------------------------------------
            elif design == "apple_kpi_ring":
                pct_raw = extra.get("percent")
                if pct_raw is not None:
                    target_pct = max(0.05, min(1.0, float(pct_raw) / 100.0 if float(pct_raw) > 1.0 else float(pct_raw)))
                else:
                    target_pct = max(0.15, min(0.96, target_val / 100.0 if "%" in (headline or "") else 0.78))
                p_ring = _soft_land(max(0.0, (t - 0.12) / min(1.35, dur * 0.48)))
                cur_pct = target_pct * p_ring

                ring_r = max(36, int(round(48 * s_card)))
                rcx = tx + ring_r + int(round(6 * s_card))
                rcy = (y0 + y1) // 2
                stroke_w = max(8, int(round(11 * s_card)))

                ring_ov = Image.new("RGBA", frame.size, (0, 0, 0, 0))
                rd = ImageDraw.Draw(ring_ov)
                box_r = [rcx - ring_r, rcy - ring_r, rcx + ring_r, rcy + ring_r]
                rd.arc(box_r, start=0, end=360, fill=(*hl_rgb, 42), width=stroke_w)
                end_deg = -90 + 360 * cur_pct
                if cur_pct > 0.01:
                    rd.arc(box_r, start=-90, end=end_deg, fill=(*hl_rgb, 248), width=stroke_w)
                    # Rounded end caps
                    for ang_deg in (-90.0, end_deg):
                        rad_a = math.radians(ang_deg)
                        cap_x = rcx + math.cos(rad_a) * (ring_r - stroke_w * 0.45)
                        cap_y = rcy + math.sin(rad_a) * (ring_r - stroke_w * 0.45)
                        cr = stroke_w // 2
                        rd.ellipse([cap_x - cr, cap_y - cr, cap_x + cr, cap_y + cr], fill=(*hl_rgb, 255))
                frame.alpha_composite(ring_ov)

                pct_str = f"{int(round(cur_pct * 100))}%"
                pb = dr.textbbox((0, 0), pct_str, font=f_med)
                pw, ph = pb[2] - pb[0], pb[3] - pb[1]
                _draw_apple_text(frame, (rcx - pw // 2 - pb[0], rcy - ph // 2 - pb[1]), pct_str, f_med, (*APPLE_TEXT, 255), shadow_alpha=90)

                info_x = rcx + ring_r + int(round(22 * s_card))
                info_w = max(110, rx_end - info_x)
                y_i = y0 + int(round(24 * s_card))
                if label:
                    _draw_apple_text(frame, (info_x, y_i), _clean_apple_label(label, 24), f_lbl, (*hl_rgb, 240), shadow_alpha=80)
                    y_i += int(round(26 * s_card))
                if headline:
                    for ln in _wrap_text_to_width(dr, headline, f_med, info_w, max_lines=2):
                        _draw_apple_text(frame, (info_x, y_i), ln, f_med, (*APPLE_TEXT, 255), shadow_alpha=95)
                        y_i += int(round(28 * s_card))
                if excerpt:
                    for ln in _wrap_text_to_width(dr, excerpt, f_sub, info_w, max_lines=2):
                        if y_i + 16 <= y1 - 12:
                            _draw_apple_text(frame, (info_x, y_i), ln, f_sub, (*APPLE_SUBTEXT, 180), shadow_alpha=75)
                            y_i += int(round(20 * s_card))

            out_frame = _apply_frame_alpha(frame, env_a)
            proc.stdin.write(out_frame.tobytes())
    finally:
        proc.stdin.close()
        stderr = proc.stderr.read().decode("utf-8", errors="ignore") if proc.stderr else ""
        rc = proc.wait()
        if rc != 0:
            raise RuntimeError(f"FFmpeg qtrle animated motion graphic failed ({design}): {stderr[-350:]}")

    return total_w, total_h, pad, card_w, card_h, radius


def build_animated_studio_mg_spec(
    cutout: Dict[str, Any],
    beat_index: int,
    width: int,
    height: int,
    fps: int,
    clip_duration: float,
    cutout_dir: Path,
    font_bold: Optional[Path] = None,
    font_regular: Optional[Path] = None,
) -> Dict[str, Any]:
    """
    Build and render a 30fps RGBA Apple UI motion-graphic `.mov` + squircle blur-mask spec
    with measured snapSettle motion physics ready for FFmpeg live backdrop-blur compositing.
    """
    design = str(cutout.get("design") or "number_counter")
    scale = min(width / 1920.0, height / 1080.0)
    enter_st = 0.14
    mg_dur = max(1.6, min(clip_duration - 0.12, max(1.8, clip_duration - enter_st - 0.10)))
    mov_path = cutout_dir / f"studio_mg_beat_{beat_index:03d}.mov"
    mask_path = cutout_dir / f"studio_mg_beat_{beat_index:03d}_mask.png"

    total_w, total_h, pad, card_w, card_h, radius = render_animated_studio_mg_mov(
        output_mov=mov_path,
        design=design,
        width=width,
        height=height,
        fps=fps,
        duration_sec=mg_dur,
        accent_hex=str(cutout.get("accent_hex") or "#0A84FF"),
        highlight_hex=str(cutout.get("highlight_hex") or "#FFD60A"),
        label=str(cutout.get("label") or ""),
        headline=str(cutout.get("headline") or ""),
        excerpt=str(cutout.get("excerpt") or ""),
        extra=cutout.get("extra") if isinstance(cutout.get("extra"), dict) else None,
        font_bold=font_bold,
        font_regular=font_regular or font_bold,
        beat_index=beat_index,
        mask_output_png=mask_path,
    )

    margin = int(round(44 * scale))
    caption_lift = int(round(138 * (height / 1080.0))) if cutout.get("captions_enabled") else 0
    default_pos = (
        "top_center"
        if design == "apple_notification"
        else (
            "bottom_center"
            if design in ("animated_timeline", "animated_comparison", "calculation_visual")
            else ("center" if design == "particle_highlight" else "top_right")
        )
    )
    pos = str(cutout.get("position") or default_pos)

    if pos == "center":
        target_x = max(0, (width - total_w) // 2)
        target_y = max(margin, int(round((height - total_h) * 0.44)))
    elif pos == "top_left":
        target_x = margin
        target_y = margin
    elif pos == "top_center":
        target_x = max(margin, (width - total_w) // 2)
        target_y = margin
    elif pos == "bottom_center":
        target_x = max(0, (width - total_w) // 2)
        target_y = max(margin, height - total_h - margin - caption_lift)
    elif pos == "bottom_left":
        target_x = margin
        target_y = max(margin, height - total_h - margin - caption_lift)
    elif pos == "bottom_right":
        target_x = max(margin, width - total_w - margin)
        target_y = max(margin, height - total_h - margin - caption_lift)
    else:  # top_right
        target_x = max(margin, width - total_w - margin)
        target_y = margin

    exit_end = round(enter_st + mg_dur, 3)
    rise_px = max(18, int(round(34 * scale)))
    if design == "apple_notification":
        rise_px = -max(18, int(round(32 * scale)))  # slides cleanly down from top edge!

    parallax_px = max(3, int(round(8 * scale))) if pos not in ("center", "bottom_center", "top_center") else 0
    drift_sign = -1 if pos in ("top_right", "bottom_right") else (1 if pos in ("top_left", "bottom_left") else 0)

    # Measured snapSettle curve in FFmpeg (tau=0.118, 12f=0.40s -> 54% travel in first 3 frames!)
    dt_expr = f"min(max(t-{enter_st:.3f},0),0.40)"
    snap_rem = f"((exp(-{dt_expr}/0.118)-exp(-0.40/0.118))/(1-exp(-0.40/0.118)))"
    x_expr = f"{target_x}+{drift_sign}*{parallax_px}*min(max((t-{enter_st:.3f})/{mg_dur:.3f},0),1)" if drift_sign else str(target_x)
    y_expr = f"{target_y}+({rise_px})*{snap_rem}+1.5*sin(1.3*max(0,t-{enter_st + 0.40:.3f}))"

    return {
        "beat_index": beat_index,
        "type": cutout.get("type", "studio_motion_graphic"),
        "design": design,
        "is_animated_video": True,
        "position": pos,
        "anim": "apple_snap_settle",
        "png_path": str(mov_path),
        "mov_path": str(mov_path),
        "blur_mask_path": str(mask_path),
        "dimensions": [total_w, total_h],
        "card_box": [pad, pad, card_w, card_h, radius],
        "target_xy": [target_x, target_y],
        "enter_sec": enter_st,
        "exit_sec": exit_end,
        "x_expr": x_expr,
        "y_expr": y_expr,
        "card_filter": f"setpts=PTS-STARTPTS+{enter_st:.3f}/TB,format=rgba",
        "overlay_filter": f"overlay=x='{x_expr}':y='{y_expr}':enable='between(t,{enter_st:.3f},{exit_end:.3f})':eof_action=pass",
    }
