"""
Backend Subsystem 10: Scene-Native Animated Typography & Thought/Speech Bubble Engine.

Synthesizes organic, art-matched 30fps RGBA motion graphics (`.mov` `qtrle`) inspired by
Manim smooth mathematical easing / stroke reveals and librosa vocal onset dynamics so
image-to-image (`image_only`) and hybrid documentaries look 100% natively illustrated:

  1. speech_bubble   : Scene-harmonized inked comic speech oval + curved tapered tail
                       pointing toward the detected focal subject quadrant (`tail_dir`),
                       using hand-lettered `Kalam` / `Baloo2` typography and onset-synced pop.
  2. thought_bubble  : Scalloped Bezier cloud bubble + rising trailing thought puffs (`o o O`)
                       tinted to scene highlight warmth, gentle floating breath & ease-out-back.
  3. blur_type_card  : Image-2 full-scene optical-blur typography hit — pairs with live
                       FFmpeg background DOF blur (`bg_blur_mode=True`) + borderless stacked
                       White Kicker + Bold Gold Hero Impact line timed to vocal emphasis.
  4. minimal_type_pin: Subtle box-free diegetic typography (1-3 word callout) anchored in the
                       scene's lowest-clutter negative space with quadrant-adaptive ink
                       contrast and animated Manim underline / highlight sweep.
"""

from __future__ import annotations

import math
import re
import shutil
import subprocess
import tempfile
from pathlib import Path
from typing import Any, Dict, List, Optional, Tuple

try:
    from PIL import Image, ImageDraw, ImageFilter, ImageFont  # type: ignore

    HAS_PIL = True
except ImportError:
    HAS_PIL = False

from .motion_graphics import HAS_RAQM, _has_devanagari, _resolve_pil_font, _shape_text_for_pil, hex_to_rgb

SCENE_NATIVE_MG_DESIGNS = {
    "speech_bubble",
    "thought_bubble",
    "blur_type_card",
    "minimal_type_pin",
    "creative_callout_transparent",
    "editorial_kpi_transparent",
    "editorial_frosted_callout",
}

_EXT_FONTS_ROOT = Path("/Users/toshbritech/extensions/2d-video-editing-studio/fonts")


# ---------------------------------------------------------------------------
# Manim-Style Smooth Mathematical Easing & Envelope Curves
# ---------------------------------------------------------------------------

def _clamp01(t: float) -> float:
    return 0.0 if t <= 0.0 else (1.0 if t >= 1.0 else t)


def manim_smooth(t: float) -> float:
    """Standard Manim smootherstep with zero velocity and zero acceleration at endpoints."""
    x = _clamp01(t)
    return (x ** 3) * (x * (x * 6.0 - 15.0) + 10.0)


def manim_rush_from(t: float, p: float = 3.2) -> float:
    """Fast responsive arrival decelerating organically into rest (expo/power-out)."""
    x = _clamp01(t)
    return 1.0 - ((1.0 - x) ** p)


def manim_overshoot_pop(t: float, overshoot: float = 1.065) -> float:
    """Crisp elastic bubble/type entrance blooming slightly past 1.0 then settling smoothly."""
    x = _clamp01(t)
    if x <= 0.0 or x >= 1.0:
        return x
    if x < 0.62:
        p = manim_rush_from(x / 0.62, 2.8)
        return p * overshoot
    settle = manim_smooth((x - 0.62) / 0.38)
    return overshoot - (overshoot - 1.0) * settle


def manim_there_and_back(t: float) -> float:
    """Symmetric Manim bell curve peaking smoothly at 0.5 and returning to 0."""
    x = _clamp01(t)
    return math.sin(math.pi * x) ** 2


# ---------------------------------------------------------------------------
# Real Font Resolution (Scene-Native Typefaces per Mood & Visual Style)
# ---------------------------------------------------------------------------

def _safe_exists(path: Optional[Path]) -> bool:
    if path is None:
        return False
    try:
        return path.exists()
    except OSError:
        return False


def _ass_font_family_for_role(
    text: str, role: str, visual_style: str, assets_root: Optional[Path] = None
) -> Tuple[str, Optional[Path]]:
    f_root = (assets_root / "fonts") if (assets_root and _safe_exists(assets_root / "fonts")) else _EXT_FONTS_ROOT
    if _has_devanagari(text) or ("₹" in text and not any("a" <= c.lower() <= "z" for c in text)):
        hindi_dir = f_root / "hindi"
        has_kohinoor = _safe_exists(Path("/System/Library/Fonts/Kohinoor.ttc"))
        if role in ("minimal_lead_sans", "minimal_lead_serif"):
            if has_kohinoor:
                return "Kohinoor Devanagari", None
            if _safe_exists(hindi_dir / "NotoSansDevanagari-VF.ttf"):
                return "Noto Sans Devanagari", hindi_dir
        if role in ("minimal_hero_serif",):
            if _safe_exists(hindi_dir / "NotoSerifDevanagari-VF.ttf"):
                return "Noto Serif Devanagari", hindi_dir
        if role in ("comic", "blur_hero", "blur_kicker", "minimal_hero_human", "minimal") and _safe_exists(hindi_dir / "Baloo2-Bold.ttf"):
            return "Baloo 2", hindi_dir
        if has_kohinoor:
            return "Kohinoor Devanagari", None
        if _safe_exists(hindi_dir / "NotoSansDevanagari-VF.ttf"):
            return "Noto Sans Devanagari", hindi_dir
        return "Noto Sans Devanagari", None
    eng_dir = f_root / "english"
    if role == "comic" and _safe_exists(f_root / "Kalam-Bold.ttf"):
        return "Kalam", f_root
    if role == "blur_hero" and _safe_exists(eng_dir / "Montserrat-Bold.ttf"):
        return "Montserrat", eng_dir
    if role == "blur_kicker" and _safe_exists(eng_dir / "Manrope-Bold.ttf"):
        return "Manrope", eng_dir
    if role in ("minimal_lead_sans", "minimal_hero_human") and _safe_exists(Path("/System/Library/Fonts/Avenir Next.ttc")):
        return "Avenir Next", None
    if role in ("minimal_lead_serif", "minimal_hero_serif") and _safe_exists(Path("/System/Library/Fonts/Supplemental/Georgia.ttf")):
        return "Georgia", None
    if role == "minimal_hero_serif" and _safe_exists(eng_dir / "PlayfairDisplay-Bold.ttf"):
        return "Playfair Display", eng_dir
    if role in ("minimal_lead_sans", "minimal_hero_human") and _safe_exists(eng_dir / "Metropolis-Bold.otf"):
        return "Metropolis", eng_dir
    return ("Helvetica Neue" if _safe_exists(Path("/System/Library/Fonts/HelveticaNeue.ttc")) else "Arial"), None


def _render_shaped_text_rgba(
    text: str,
    font_size: int,
    role: str,
    visual_style: str,
    fill_rgba: Tuple[int, int, int, int],
    assets_root: Optional[Path] = None,
    tracking: float = 0.0,
) -> "Image.Image":
    """
    Render crisp single-line text into a tightly cropped RGBA Image.
    Uses FFmpeg libass (HarfBuzz/CoreText shaping) for Devanagari when Pillow lacks libraqm,
    eliminating broken conjunct/halant glyphs cleanly.
    """
    clean = re.sub(r"\s+", " ", (text or "").strip())
    if not clean or not HAS_PIL:
        return Image.new("RGBA", (8, 8), (0, 0, 0, 0))

    ffmpeg_bin = shutil.which("ffmpeg")
    if ffmpeg_bin and _has_devanagari(clean) and not HAS_RAQM:
        font_name, fdir = _ass_font_family_for_role(clean, role, visual_style, assets_root=assets_root)
        ass_sz = int(round(font_size * 1.16))
        fsp = round(float(tracking), 2)
        cw = max(240, int(round(len(clean) * ass_sz * 1.35 + 160)))
        ch = max(90, int(round(ass_sz * 2.2 + 40)))
        esc = clean.replace("\\", "\\\\").replace("{", "\\{").replace("}", "\\}")
        ass_txt = "\n".join([
            "[Script Info]",
            "ScriptType: v4.00+",
            f"PlayResX: {cw}",
            f"PlayResY: {ch}",
            "ScaledBorderAndShadow: yes",
            "",
            "[V4+ Styles]",
            "Format: Name, Fontname, Fontsize, PrimaryColour, SecondaryColour, OutlineColour, BackColour, Bold, Italic, Underline, StrikeOut, ScaleX, ScaleY, Spacing, Angle, BorderStyle, Outline, Shadow, Alignment, MarginL, MarginR, MarginV, Encoding",
            f"Style: T,{font_name},{ass_sz},&H00FFFFFF,&H00000000,&H00000000,&H00000000,-1,0,0,0,100,100,{fsp},0,1,0,0,5,10,10,10,1",
            "",
            "[Events]",
            "Format: Layer, Start, End, Style, Name, MarginL, MarginR, MarginV, Effect, Text",
            f"Dialogue: 0,0:00:00.00,0:00:01.00,T,,0,0,0,,{esc}",
        ])
        with tempfile.TemporaryDirectory(prefix="vp_txt_") as td:
            ap = Path(td) / "t.ass"
            op = Path(td) / "t.png"
            ap.write_text(ass_txt, encoding="utf-8")
            vf = f"ass={ap}:fontsdir={fdir}" if (fdir and fdir.exists()) else f"ass={ap}"
            r = subprocess.run(
                [ffmpeg_bin, "-y", "-v", "error", "-f", "lavfi", "-i", f"color=c=black:s={cw}x{ch}:d=0.1", "-vf", vf, "-frames:v", "1", str(op)],
                stdout=subprocess.DEVNULL,
                stderr=subprocess.PIPE,
            )
            if r.returncode == 0 and op.exists():
                mask = Image.open(op).convert("L")
                bbox = mask.getbbox()
                if bbox:
                    crop_box = (max(0, bbox[0] - 2), max(0, bbox[1] - 2), min(cw, bbox[2] + 2), min(ch, bbox[3] + 2))
                    cropped = mask.crop(crop_box)
                    if fill_rgba[3] < 255:
                        cropped = cropped.point(lambda p: int(round(p * (fill_rgba[3] / 255.0))))
                    out = Image.new("RGBA", cropped.size, (fill_rgba[0], fill_rgba[1], fill_rgba[2], 255))
                    out.putalpha(cropped)
                    return out

    shaped = _shape_text_for_pil(clean)
    font = pick_real_typography_font(font_size, shaped, role=role, visual_style=visual_style, assets_root=assets_root)
    pad = max(10, int(round(font_size * 0.35)))
    probe = ImageDraw.Draw(Image.new("RGBA", (80, 80)))
    tw = max(8, int(round(probe.textlength(shaped, font=font) + max(0.0, tracking) * len(shaped))))
    th = max(font_size, int(round(font_size * 1.45)))
    canvas = Image.new("RGBA", (tw + pad * 2, th + pad * 2), (0, 0, 0, 0))
    dr = ImageDraw.Draw(canvas)
    if tracking > 0.2 and not _has_devanagari(shaped):
        cx = float(pad)
        for ch_i in shaped:
            dr.text((cx, pad), ch_i, font=font, fill=fill_rgba)
            cx += probe.textlength(ch_i, font=font) + tracking
    else:
        dr.text((pad, pad), shaped, font=font, fill=fill_rgba)
    bbox = canvas.getbbox()
    return canvas.crop(bbox) if bbox else canvas


def _wrap_balanced_lines(text: str, max_lines: int = 2) -> List[str]:
    words = [w for w in re.sub(r"\s+", " ", (text or "").strip()).split() if w]
    if not words:
        return [""]
    if max_lines <= 1 or len(words) <= 2:
        return [" ".join(words)]
    mid = max(1, len(words) // 2)
    return [" ".join(words[:mid]), " ".join(words[mid:])]


def pick_real_typography_font(
    size: int,
    text: str,
    role: str = "clean_sans",
    visual_style: str = "cinematic_2d",
    assets_root: Optional[Path] = None,
) -> Any:
    """Resolve authentic bundled/system `.ttf`/`.otf` typefaces tuned to scene role & script."""
    if not HAS_PIL:
        return None

    roots = [r for r in (assets_root / "fonts" if assets_root else None, _EXT_FONTS_ROOT, Path.home() / "Library" / "Fonts") if r]
    is_dev = _has_devanagari(text) or ("₹" in text and not any("a" <= c.lower() <= "z" for c in text))

    # Candidates may be relative string paths or (absolute/relative path, ttc_index) pairs
    if is_dev:
        role_files = {
            "comic": ["hindi/Baloo2-Bold.ttf", "hindi/NotoSansDevanagari-VF.ttf", "Kalam-Bold.ttf"],
            "blur_hero": ["hindi/Baloo2-ExtraBold.ttf", "hindi/Khand-Bold.ttf", "hindi/NotoSansDevanagari-VF.ttf"],
            "blur_kicker": ["hindi/Baloo2-Bold.ttf", "hindi/NotoSansDevanagari-VF.ttf"],
            "minimal_lead_sans": [("/System/Library/Fonts/Kohinoor.ttc", 1), "hindi/Baloo2-Bold.ttf", "hindi/NotoSansDevanagari-VF.ttf"],
            "minimal_lead_serif": [("/System/Library/Fonts/Kohinoor.ttc", 0), "hindi/NotoSansDevanagari-VF.ttf", "hindi/Baloo2-Bold.ttf"],
            "minimal_hero_human": ["hindi/Baloo2-Bold.ttf", ("/System/Library/Fonts/Kohinoor.ttc", 3), "hindi/NotoSansDevanagari-VF.ttf"],
            "minimal_hero_serif": ["hindi/NotoSerifDevanagari-VF.ttf", "hindi/Baloo2-ExtraBold.ttf"],
            "minimal": ["hindi/Baloo2-Bold.ttf", ("/System/Library/Fonts/Kohinoor.ttc", 2), "hindi/NotoSerifDevanagari-VF.ttf"],
        }
        names = role_files.get(role, ["hindi/Baloo2-Bold.ttf", "hindi/NotoSansDevanagari-VF.ttf"])
    else:
        if role == "comic":
            names = ["Kalam-Bold.ttf", "english/Manrope-Bold.ttf", "english/Montserrat-Bold.ttf"]
        elif role == "blur_hero":
            names = ["english/Montserrat-Bold.ttf", "english/Aquawax-Black.ttf", "english/Anton-Regular.ttf", "english/Manrope-Bold.ttf"]
        elif role == "blur_kicker":
            names = ["english/Manrope-Bold.ttf", "english/Metropolis-Bold.otf", "english/Montserrat-Bold.ttf"]
        elif role == "minimal_lead_sans":
            names = [("/System/Library/Fonts/Avenir Next.ttc", 5), ("/System/Library/Fonts/HelveticaNeue.ttc", 10), "english/Metropolis-Bold.otf"]
        elif role == "minimal_lead_serif":
            names = [
                ("/System/Library/Fonts/Supplemental/Georgia Italic.ttf", 0),
                ("/System/Library/Fonts/Avenir Next.ttc", 6),
                ("/System/Library/Fonts/Supplemental/Baskerville.ttc", 2),
                "english/Merriweather-Bold.ttf",
                "english/Lora-Bold.ttf",
            ]
        elif role == "minimal_hero_human":
            names = [
                ("/System/Library/Fonts/Avenir Next.ttc", 2),
                ("/System/Library/Fonts/Avenir Next.ttc", 0),
                ("/System/Library/Fonts/Optima.ttc", 1),
                "english/Metropolis-Bold.otf",
            ]
        elif role == "minimal_hero_serif":
            names = [
                ("/System/Library/Fonts/Supplemental/Georgia Bold.ttf", 0),
                ("/System/Library/Fonts/Supplemental/Baskerville.ttc", 4),
                "english/PlayfairDisplay-Bold.ttf",
                "english/Lora-Bold.ttf",
            ]
        elif role == "minimal":
            if visual_style == "pixel_8bit":
                names = ["english/SpaceMono-Bold.ttf", "english/Metropolis-Bold.otf"]
            else:
                names = [
                    ("/System/Library/Fonts/Avenir Next.ttc", 2),
                    ("/System/Library/Fonts/Supplemental/Georgia Bold.ttf", 0),
                    "english/PlayfairDisplay-Bold.ttf",
                    "english/Metropolis-Bold.otf",
                ]
        else:
            names = [("/System/Library/Fonts/Avenir Next.ttc", 2), "english/Metropolis-Bold.otf"]

    for item in names:
        rel, face_idx = item if isinstance(item, tuple) else (item, 0)
        p_obj = Path(rel)
        if p_obj.is_absolute():
            if _safe_exists(p_obj):
                try:
                    return ImageFont.truetype(str(p_obj), size=max(10, int(size)), index=face_idx)
                except Exception:
                    pass
            continue
        base_name = p_obj.name
        for r in roots:
            for cand in (r / rel, r / base_name):
                if _safe_exists(cand):
                    try:
                        return ImageFont.truetype(str(cand), size=max(10, int(size)), index=face_idx)
                    except Exception:
                        continue
    return _resolve_pil_font(size=size, text=text, bold=(role not in ("blur_kicker", "minimal_lead_sans", "minimal_lead_serif")))


# ---------------------------------------------------------------------------
# Scene Image Saliency & Color Harmony Inspector
# ---------------------------------------------------------------------------

def _load_scene_pil_thumbnail(scene_path: Optional[Path]) -> Optional["Image.Image"]:
    if not HAS_PIL or not scene_path or not scene_path.exists():
        return None
    try:
        if scene_path.suffix.lower() in (".png", ".jpg", ".jpeg", ".webp"):
            with Image.open(scene_path) as im:
                return im.convert("RGB").resize((144, 81), Image.Resampling.BILINEAR)
        if scene_path.suffix.lower() in (".mp4", ".mov", ".webm"):
            import cv2  # type: ignore

            cap = cv2.VideoCapture(str(scene_path))
            ok, frame = cap.read()
            cap.release()
            if ok and frame is not None:
                rgb = cv2.cvtColor(frame, cv2.COLOR_BGR2RGB)
                return Image.fromarray(rgb).resize((144, 81), Image.Resampling.BILINEAR)
    except Exception:
        return None
    return None


def inspect_scene_visual_context(scene_path: Optional[Path], default_bg_hex: str = "#FAF7EE") -> Dict[str, Any]:
    """
    Analyze the actual beat scene image for luminance, ambient warmth, ink tone,
    safe low-clutter quadrant placement, and character/subject focal direction
    so bubbles and minimal typography integrate seamlessly into the scene art.
    """
    fallback_paper = hex_to_rgb(default_bg_hex)
    # Mix gently toward warm parchment so light fill feels organic across scenes
    paper_base = (
        int(round(fallback_paper[0] * 0.45 + 250 * 0.55)),
        int(round(fallback_paper[1] * 0.45 + 247 * 0.55)),
        int(round(fallback_paper[2] * 0.45 + 238 * 0.55)),
    )
    default = {
        "has_image": False,
        "paper_tint": paper_base,
        "ink_color": (30, 32, 38),
        "is_dark_scene": False,
        "avg_luma": 0.55,
        "safe_pos": "top_right",
        "safe_top_pos": "top_right",
        "tail_dir": "bl",
        "cx_norm": 0.50,
        "cy_norm": 0.40,
        "active_x0_norm": 0.0,
        "active_x1_norm": 1.0,
        "zone_luma": {},
        "corner_min_clutter": 0.25,
        "center_zone_clutter": {},
        "center_zone_luma": {},
    }
    thumb = _load_scene_pil_thumbnail(scene_path)
    if thumb is None:
        return default

    try:
        import numpy as np  # type: ignore

        arr = np.asarray(thumb, dtype=np.float32)
        h, w, _ = arr.shape
        luma = (0.299 * arr[:, :, 0] + 0.587 * arr[:, :, 1] + 0.114 * arr[:, :, 2]) / 255.0
        avg_luma = float(np.mean(luma))
        is_dark = avg_luma < 0.44

        # Sample bright soft highlights (75th-92nd percentile) to match paper warmth to scene lighting
        q_mask = (luma >= np.percentile(luma, 65)) & (luma <= np.percentile(luma, 94))
        if np.any(q_mask):
            hi_rgb = np.mean(arr[q_mask], axis=0)
        else:
            hi_rgb = np.array([250.0, 246.0, 236.0])
        paper_tint = (
            int(round(max(222, min(253, hi_rgb[0] * 0.22 + 250 * 0.78)))),
            int(round(max(218, min(251, hi_rgb[1] * 0.22 + 246 * 0.78)))),
            int(round(max(208, min(246, hi_rgb[2] * 0.22 + 235 * 0.78)))),
        )

        # Sample dark shadow hue (bottom 15%) for harmonious dark ink contour
        lo_mask = luma <= np.percentile(luma, 18)
        if np.any(lo_mask):
            lo_rgb = np.mean(arr[lo_mask], axis=0)
            ink_color = (
                int(round(max(18, min(52, lo_rgb[0] * 0.55 + 24 * 0.45)))),
                int(round(max(18, min(52, lo_rgb[1] * 0.55 + 24 * 0.45)))),
                int(round(max(20, min(58, lo_rgb[2] * 0.55 + 30 * 0.45)))),
            )
        else:
            ink_color = (26, 28, 34)

        # Edge gradient energy to locate busy character areas vs clean negative space
        gx = np.abs(np.diff(luma, axis=1, prepend=luma[:, :1]))
        gy = np.abs(np.diff(luma, axis=0, prepend=luma[:1, :]))
        edges = gx + gy

        # Evaluate 4 safe upper/mid zones (preserve lower center for voiceover captions!)
        zones = {
            "top_left": (0, int(h * 0.42), 0, int(w * 0.45)),
            "top_right": (0, int(h * 0.42), int(w * 0.55), w),
            "mid_left": (int(h * 0.24), int(h * 0.64), 0, int(w * 0.42)),
            "mid_right": (int(h * 0.24), int(h * 0.64), int(w * 0.58), w),
        }
        zone_clutter: Dict[str, float] = {}
        zone_luma: Dict[str, float] = {}
        for z_name, (y0, y1, x0, x1) in zones.items():
            patch_e = edges[y0:y1, x0:x1]
            patch_l = luma[y0:y1, x0:x1]
            zone_clutter[z_name] = float(np.mean(patch_e)) + 0.35 * float(np.std(patch_l))
            zone_luma[z_name] = float(np.mean(patch_l))

        # Detect horizontal pillarbox / blurred sidebar strips on wide stills so overlays stay inside the active scene
        active_x0_norm = 0.0
        active_x1_norm = 1.0
        if w > h * 1.15 and w >= 60:
            col_p92 = np.percentile(edges, 92, axis=0)
            mid_sharp = float(np.median(col_p92[int(w * 0.34):int(w * 0.66)])) if int(w * 0.66) > int(w * 0.34) else float(np.median(col_p92))
            if mid_sharp > 0.02:
                # Find sharp vertical pillarbox edges or sustained low-detail blurred outer margins
                thresh = mid_sharp * 0.34
                left_end = 0
                for xi in range(0, int(w * 0.42)):
                    if col_p92[xi] < thresh:
                        left_end = xi + 1
                    else:
                        break
                right_start = w
                for xi in range(w - 1, int(w * 0.58), -1):
                    if col_p92[xi] < thresh:
                        right_start = xi
                    else:
                        break
                # Confirm true pillarbox pattern (significant sidebars on both outer flanks)
                if left_end >= int(w * 0.12) and (w - right_start) >= int(w * 0.12) and (right_start - left_end) >= int(w * 0.24):
                    active_x0_norm = round(left_end / float(w), 4)
                    active_x1_norm = round(right_start / float(w), 4)

        ax0_px = max(0, min(w - 1, int(round(active_x0_norm * w))))
        ax1_px = max(ax0_px + 2, min(w, int(round(active_x1_norm * w))))

        # Re-evaluate corner zones inside the active horizontal window
        if ax0_px > 0 or ax1_px < w:
            aw_px = max(1, ax1_px - ax0_px)
            active_zones = {
                "top_left": (0, int(h * 0.45), ax0_px, ax0_px + int(aw_px * 0.48)),
                "top_right": (0, int(h * 0.45), ax0_px + int(aw_px * 0.52), ax1_px),
                "mid_left": (int(h * 0.22), int(h * 0.66), ax0_px, ax0_px + int(aw_px * 0.46)),
                "mid_right": (int(h * 0.22), int(h * 0.66), ax0_px + int(aw_px * 0.54), ax1_px),
            }
            for z_name, (y0, y1, x0, x1) in active_zones.items():
                patch_e = edges[y0:y1, x0:x1]
                patch_l = luma[y0:y1, x0:x1]
                if patch_e.size:
                    zone_clutter[z_name] = float(np.mean(patch_e)) + 0.35 * float(np.std(patch_l))
                    zone_luma[z_name] = float(np.mean(patch_l))

        # Character / head focal center of gravity inside active scene upper/mid torso region
        y_head0, y_head1 = int(h * 0.14), max(int(h * 0.15), int(h * 0.66))
        yy_h, xx_h = np.mgrid[y_head0:y_head1, ax0_px:ax1_px]
        sub_edges = edges[y_head0:y_head1, ax0_px:ax1_px]
        weights = np.power(np.clip(sub_edges, 0.0, 1.0), 1.45) + 0.005
        w_sum = float(np.sum(weights))
        if w_sum > 0:
            cx_norm = float(np.sum(xx_h * weights) / (w_sum * max(1, w)))
            cy_norm = float(np.sum(yy_h * weights) / (w_sum * max(1, h)))
        else:
            cx_norm = (active_x0_norm + active_x1_norm) * 0.5
            cy_norm = 0.40
        cx_norm = max(active_x0_norm + 0.05, min(active_x1_norm - 0.05, cx_norm))
        cy_norm = max(0.18, min(0.68, cy_norm))

        safe_pos = min(zone_clutter, key=lambda k: zone_clutter[k])
        safe_top_pos = min(("top_left", "top_right"), key=lambda k: zone_clutter[k])

        center_zones = {
            "top_center": (int(h * 0.04), int(h * 0.20), int(w * 0.25), int(w * 0.75)),
            "mid_top": (int(h * 0.18), int(h * 0.36), int(w * 0.30), int(w * 0.70)),
            "middle": (int(h * 0.36), int(h * 0.56), int(w * 0.30), int(w * 0.70)),
            "mid_bottom": (int(h * 0.62), int(h * 0.80), int(w * 0.24), int(w * 0.76)),
            "bottom_center": (int(h * 0.80), int(h * 0.94), int(w * 0.22), int(w * 0.78)),
        }
        center_zone_clutter: Dict[str, float] = {}
        center_zone_luma: Dict[str, float] = {}
        for cz_name, (y0, y1, x0, x1) in center_zones.items():
            patch_e = edges[y0:y1, x0:x1]
            patch_l = luma[y0:y1, x0:x1]
            # Weight high-percentile edges on middle/mid_top so portrait eyes/faces never get covered
            p85 = float(np.percentile(patch_e, 85)) if patch_e.size else 0.0
            center_zone_clutter[cz_name] = round(float(np.mean(patch_e)) + 0.35 * float(np.std(patch_l)) + 0.25 * p85, 4)
            center_zone_luma[cz_name] = round(float(np.mean(patch_l)), 3)

        # Choose bubble tail direction pointing from safe_pos back toward subject focal point
        box_on_right = "right" in safe_pos
        box_high = "top" in safe_pos
        if box_on_right:
            tail_h = "l" if cx_norm < (active_x0_norm + active_x1_norm) * 0.58 else "r"
        else:
            tail_h = "r" if cx_norm > (active_x0_norm + active_x1_norm) * 0.42 else "l"
        tail_v = "b" if (box_high or cy_norm >= 0.45) else "t"
        tail_dir = f"{tail_v}{tail_h}"

        return {
            "has_image": True,
            "paper_tint": paper_tint,
            "ink_color": ink_color,
            "is_dark_scene": is_dark,
            "avg_luma": round(avg_luma, 3),
            "safe_pos": safe_pos,
            "safe_top_pos": safe_top_pos,
            "tail_dir": tail_dir,
            "cx_norm": round(cx_norm, 4),
            "cy_norm": round(cy_norm, 4),
            "active_x0_norm": active_x0_norm,
            "active_x1_norm": active_x1_norm,
            "zone_luma": {k: round(v, 3) for k, v in zone_luma.items()},
            "corner_min_clutter": round(min(zone_clutter.values()), 4) if zone_clutter else 0.25,
            "center_zone_clutter": center_zone_clutter,
            "center_zone_luma": center_zone_luma,
        }
    except Exception:
        return default


def _pick_bubble_box_from_image(
    scene_path: Optional[Path],
    width: int,
    height: int,
    total_w: int,
    total_h: int,
    candidates: List[Tuple[int, int, str, bool]],
    subj_x: float,
    active_x0_norm: float,
    active_x1_norm: float,
    is_pillarboxed: bool,
) -> Tuple[int, int, str]:
    """
    Evaluate exact candidate bubble rectangles directly against the scene image so
    bubbles never overlap a face/torso when open window/sky space exists next to them.
    Each candidate is (tx, ty, pos_label, is_high_row).
    """
    if not candidates:
        return 0, 0, "top_right"
    thumb = _load_scene_pil_thumbnail(scene_path)
    if thumb is None:
        return candidates[0][0], candidates[0][1], candidates[0][2]
    try:
        import numpy as np  # type: ignore

        arr = np.asarray(thumb, dtype=np.float32)
        th, tw, _ = arr.shape
        luma = (0.299 * arr[:, :, 0] + 0.587 * arr[:, :, 1] + 0.114 * arr[:, :, 2]) / 255.0
        avg_luma = float(np.mean(luma))
        dark_thresh = max(0.08, avg_luma * 0.65) if avg_luma < 0.36 else 0.30
        gx = np.abs(np.diff(luma, axis=1, prepend=luma[:, :1]))
        gy = np.abs(np.diff(luma, axis=0, prepend=luma[:1, :]))
        edges = gx + gy

        ax0_t = active_x0_norm * tw
        ax1_t = active_x1_norm * tw
        aw_t = max(4.0, ax1_t - ax0_t)
        face_band_x0 = ax0_t + aw_t * 0.26
        face_band_x1 = ax0_t + aw_t * 0.72

        best_score = float("inf")
        best = (candidates[0][0], candidates[0][1], candidates[0][2])
        for tx, ty, pos_lbl, is_high in candidates:
            x0 = max(0, min(tw - 2, int(round((tx / float(max(1, width))) * tw))))
            y0 = max(0, min(th - 2, int(round((ty / float(max(1, height))) * th))))
            x1 = max(x0 + 2, min(tw, int(round(((tx + total_w) / float(max(1, width))) * tw))))
            y1 = max(y0 + 2, min(th, int(round(((ty + total_h) / float(max(1, height))) * th))))

            patch_e = edges[y0:y1, x0:x1]
            patch_l = luma[y0:y1, x0:x1]
            e_score = float(np.mean(patch_e)) + 0.38 * float(np.std(patch_l))
            box_dark = float(np.mean(patch_l < dark_thresh))
            ty0 = min(th - 1, y1)
            ty1 = min(th, int(round(th * 0.86)))
            torso_patch = luma[ty0:ty1, x0:x1] if ty1 > ty0 else patch_l
            torso_dark = float(np.mean(torso_patch < dark_thresh)) if torso_patch.size else 0.0

            score = e_score + 0.24 * torso_dark + 0.12 * box_dark
            if is_pillarboxed:
                ov = max(0.0, min(float(x1), face_band_x1) - max(float(x0), face_band_x0))
                score += 0.14 * (ov / float(max(1, x1 - x0)))
            else:
                bx_mid = tx + total_w * 0.5
                score += 0.04 * (abs(bx_mid - subj_x) / float(max(1, width)))
            if not is_high:
                score += 0.015
            if score < best_score:
                best_score = score
                best = (tx, ty, pos_lbl)
        return best
    except Exception:
        return candidates[0][0], candidates[0][1], candidates[0][2]


# ---------------------------------------------------------------------------
# Alpha-Safe Image Helpers & Micro Texture
# ---------------------------------------------------------------------------

def _apply_alpha_scale(img: "Image.Image", alpha_factor: float) -> "Image.Image":
    if alpha_factor >= 0.995:
        return img
    if alpha_factor <= 0.005:
        return Image.new("RGBA", img.size, (0, 0, 0, 0))
    out = img.copy()
    r, g, b, a = out.split()
    a = a.point(lambda p: int(round(p * alpha_factor)))
    out.putalpha(a)
    return out


def _draw_soft_shadow_from_alpha(alpha_mask: "Image.Image", dx: int, dy: int, radius: int, color: Tuple[int, int, int, int]) -> "Image.Image":
    w, h = alpha_mask.size
    sh = Image.new("RGBA", (w, h), (0, 0, 0, 0))
    tint = Image.new("RGBA", (w, h), color)
    shifted_mask = Image.new("L", (w, h), 0)
    shifted_mask.paste(alpha_mask, (dx, dy))
    sh.paste(tint, (0, 0), shifted_mask)
    return sh.filter(ImageFilter.GaussianBlur(radius=max(1, radius)))


def _add_subtle_paper_grain(img: "Image.Image", amplitude: int = 3) -> "Image.Image":
    """Add tiny deterministic paper-grain micro-texture inside opaque regions so vector ink matches illustration texture."""
    try:
        import numpy as np  # type: ignore

        arr = np.asarray(img, dtype=np.int16)
        rng = np.random.default_rng(42)
        noise = rng.integers(-amplitude, amplitude + 1, size=(arr.shape[0], arr.shape[1], 1))
        mask = arr[:, :, 3:4] > 40
        arr[:, :, :3] = np.where(mask, np.clip(arr[:, :, :3] + noise, 0, 255), arr[:, :, :3])
        return Image.fromarray(arr.astype(np.uint8), mode="RGBA")
    except Exception:
        return img


# ---------------------------------------------------------------------------
# 30fps qtrle MOV Frame Streamer
# ---------------------------------------------------------------------------

def _encode_frames_qtrle(output_mov: Path, total_w: int, total_h: int, fps: int, frame_iter) -> None:
    ffmpeg_bin = shutil.which("ffmpeg")
    if not ffmpeg_bin:
        raise RuntimeError("FFmpeg is required for scene-native motion graphics.")
    output_mov.parent.mkdir(parents=True, exist_ok=True)
    cmd = [
        ffmpeg_bin, "-y",
        "-f", "rawvideo", "-vcodec", "rawvideo",
        "-pix_fmt", "rgba", "-s", f"{total_w}x{total_h}", "-r", str(fps),
        "-i", "-",
        "-c:v", "qtrle", "-pix_fmt", "argb",
        str(output_mov),
    ]
    proc = subprocess.Popen(cmd, stdin=subprocess.PIPE, stdout=subprocess.DEVNULL, stderr=subprocess.PIPE)
    assert proc.stdin is not None
    for frame in frame_iter:
        proc.stdin.write(frame.tobytes())
    proc.stdin.close()
    err = proc.stderr.read() if proc.stderr else b""
    proc.wait()
    if proc.returncode != 0:
        raise RuntimeError(f"Scene typography qtrle encode failed: {err.decode('utf-8', 'ignore')[-400:]}")


# ---------------------------------------------------------------------------
# Design 1 & 2: Scene-Native Comic Speech & Thought Bubbles (Image-1 Look)
# ---------------------------------------------------------------------------

def _build_bubble_artwork_2x(
    total_w: int,
    total_h: int,
    bubble_box: Tuple[int, int, int, int],
    design: str,
    tail_dir: str,
    paper_rgb: Tuple[int, int, int],
    ink_rgb: Tuple[int, int, int],
    lines: List[str],
    font_path_size: int,
    raw_text: str,
    visual_style: str,
    assets_root: Optional[Path],
) -> Tuple["Image.Image", Tuple[int, int], List["Image.Image"]]:
    """
    Build crisp 2x-supersampled bubble body+tail layer, pop origin (tail tip), and progressive text layers.
    Downsampled back cleanly with LANCZOS so oval curves, comic pointer tails, and thought puffs look hand-inked.
    """
    ss = 2
    sw, sh = total_w * ss, total_h * ss
    bx0, by0, bx1, by1 = [v * ss for v in bubble_box]
    bw, bh = bx1 - bx0, by1 - by0
    bcx, bcy = (bx0 + bx1) // 2, (by0 + by1) // 2

    mask_img = Image.new("L", (sw, sh), 0)
    dm = ImageDraw.Draw(mask_img)

    fill_img = Image.new("RGBA", (sw, sh), (0, 0, 0, 0))
    df = ImageDraw.Draw(fill_img)
    fill_rgba = (*paper_rgb, 238)
    ink_rgba = (*ink_rgb, 244)
    ink_w = max(4, int(round(3.0 * ss * (total_w / 440.0))))

    on_left = "l" in tail_dir
    on_bottom = "b" in tail_dir

    # Compute tail anchor point toward speaker/subject
    tip_x = bx0 + int(bw * (0.16 if on_left else 0.84))
    tip_y = by1 + int(36 * ss) if on_bottom else by0 - int(34 * ss)
    tip_x = max(ink_w * 2, min(sw - ink_w * 2, tip_x))
    tip_y = max(ink_w * 2, min(sh - ink_w * 2, tip_y))
    origin_1x = (tip_x // ss, tip_y // ss)

    if design == "thought_bubble":
        # Generous outer cloud lobes strictly outside the central safe interior so text never touches scallops!
        rx, ry = bw * 0.45, bh * 0.43
        lobes = 14
        cloud_blobs: List[Tuple[int, int, int, int]] = [(bx0 + int(bw * 0.06), by0 + int(bh * 0.08), bx1 - int(bw * 0.06), by1 - int(bh * 0.08))]
        for k in range(lobes):
            ang = (2.0 * math.pi * k) / lobes
            lx = bcx + math.cos(ang) * rx
            ly = bcy + math.sin(ang) * ry
            lobe_rx = max(int(bh * 0.24), int(bw * 0.16))
            lobe_ry = max(int(bh * 0.23), int(bh * 0.27))
            cloud_blobs.append((int(lx - lobe_rx), int(ly - lobe_ry), int(lx + lobe_rx), int(ly + lobe_ry)))

        # Outer ink silhouette first, then warm paper interior cleanly over seams -> pure clean cloud!
        for x0, y0, x1, y1 in cloud_blobs:
            df.ellipse([x0 - ink_w, y0 - ink_w, x1 + ink_w, y1 + ink_w], fill=ink_rgba)
            dm.ellipse([x0 - ink_w, y0 - ink_w, x1 + ink_w, y1 + ink_w], fill=255)
        for x0, y0, x1, y1 in cloud_blobs:
            df.ellipse([x0, y0, x1, y1], fill=fill_rgba)

        # 3 descending thought puffs toward speaker head
        base_x = bx0 + int(bw * (0.26 if on_left else 0.74))
        base_y = (by1 + int(bh * 0.12)) if on_bottom else (by0 - int(bh * 0.12))
        for frac, r_px in ((0.28, 10.5 * ss), (0.64, 7.2 * ss), (0.94, 4.6 * ss)):
            px = int(round(base_x + (tip_x - base_x) * frac))
            py = int(round(base_y + (tip_y - base_y) * frac))
            rr = int(round(r_px))
            df.ellipse([px - rr - ink_w, py - rr - ink_w, px + rr + ink_w, py + rr + ink_w], fill=ink_rgba)
            dm.ellipse([px - rr - ink_w, py - rr - ink_w, px + rr + ink_w, py + rr + ink_w], fill=255)
            df.ellipse([px - rr, py - rr, px + rr, py + rr], fill=fill_rgba)
    else:
        # Clean rounded comic speech oval + curved pointer tail (matching Reference Image 1!)
        base_x1 = bx0 + int(bw * (0.28 if on_left else 0.62))
        base_x2 = bx0 + int(bw * (0.40 if on_left else 0.74))
        attach_y = (by1 - int(bh * 0.14)) if on_bottom else (by0 + int(bh * 0.14))
        mid_x = int(round((base_x1 + base_x2) * 0.5 * 0.6 + tip_x * 0.4))
        mid_y = int(round(attach_y * 0.45 + tip_y * 0.55))
        tail_poly = [(base_x1, attach_y), (base_x2, attach_y), (mid_x + (8 * ss if on_left else -8 * ss), mid_y), (tip_x, tip_y)]
        ink_tail = [
            (base_x1 - ink_w, attach_y),
            (base_x2 + ink_w, attach_y),
            (mid_x + (8 * ss + ink_w if on_left else -(8 * ss + ink_w)), mid_y),
            (tip_x, tip_y + (ink_w + 2 if on_bottom else -(ink_w + 2))),
        ]
        df.rounded_rectangle([bx0 - ink_w, by0 - ink_w, bx1 + ink_w, by1 + ink_w], radius=int(bh * 0.48) + ink_w, fill=ink_rgba)
        dm.rounded_rectangle([bx0 - ink_w, by0 - ink_w, bx1 + ink_w, by1 + ink_w], radius=int(bh * 0.48) + ink_w, fill=255)
        df.polygon(ink_tail, fill=ink_rgba)
        dm.polygon(ink_tail, fill=255)
        df.rounded_rectangle([bx0, by0, bx1, by1], radius=int(bh * 0.48), fill=fill_rgba)
        df.polygon(tail_poly, fill=fill_rgba)

    sh_dx = (-4 * ss) if on_left else (4 * ss)
    sh_dy = 7 * ss
    sh_layer = _draw_soft_shadow_from_alpha(mask_img, dx=sh_dx, dy=sh_dy, radius=9 * ss, color=(18, 16, 14, 78))
    bubble_comp = Image.alpha_composite(sh_layer, fill_img)
    bubble_1x = bubble_comp.resize((total_w, total_h), Image.Resampling.LANCZOS)
    bubble_1x = _add_subtle_paper_grain(bubble_1x, amplitude=2)

    # Render each line crisply using native shaping at 2x resolution then center cleanly inside bubble
    line_imgs: List["Image.Image"] = [
        _render_shaped_text_rgba(ln, font_path_size * ss, role="comic", visual_style=visual_style, fill_rgba=(*ink_rgb, 246), assets_root=assets_root)
        for ln in lines
    ]
    max_w_allowed = max(40, bw - int(round(44 * ss)))
    resized_imgs: List["Image.Image"] = []
    for li_img in line_imgs:
        if li_img.width > max_w_allowed:
            sc_fit = max_w_allowed / float(li_img.width)
            li_img = li_img.resize((max(4, int(round(li_img.width * sc_fit))), max(4, int(round(li_img.height * sc_fit)))), Image.Resampling.LANCZOS)
        resized_imgs.append(li_img)

    line_gap = max(6, int(round(font_path_size * ss * 0.34)))
    total_th = sum(im.height for im in resized_imgs) + line_gap * max(0, len(resized_imgs) - 1)
    cur_y = bcy - total_th // 2
    txt_layers: List["Image.Image"] = []
    for li_img in resized_imgs:
        lt = Image.new("RGBA", (sw, sh), (0, 0, 0, 0))
        tx = bcx - li_img.width // 2
        lt.paste(li_img, (tx, cur_y), li_img)
        cur_y += li_img.height + line_gap
        txt_layers.append(lt.resize((total_w, total_h), Image.Resampling.LANCZOS))

    return bubble_1x, origin_1x, txt_layers


# ---------------------------------------------------------------------------
# Design 3: Full-Scene Optical-Blur + Stacked Clean Typography (Image-2 Look)
# ---------------------------------------------------------------------------

def _render_blur_type_card_frames(
    output_mov: Path,
    total_w: int,
    total_h: int,
    fps: int,
    clip_duration: float,
    kicker: str,
    hero: str,
    accent_hex: str,
    visual_style: str,
    word_times_rel: List[float],
    assets_root: Optional[Path],
) -> None:
    """Render Image-2 style clean borderless stacked white kicker + high-contrast gold impact headline."""
    n_frames = max(12, int(round(clip_duration * fps)))
    k_raw = re.sub(r"\s+", " ", (kicker or "").strip())
    h_raw = re.sub(r"\s+", " ", (hero or "").strip())
    if not _has_devanagari(h_raw) and len(h_raw) <= 28:
        h_raw = h_raw.upper()

    scale = total_w / 1200.0
    k_sz = max(21, int(round(total_w * 0.056)))
    h_sz = max(36, int(round(total_w * 0.118)))
    max_line_w = int(total_w * 0.90)

    ac_rgb = hex_to_rgb(accent_hex)
    hero_rgb = (253, 224, 71) if (ac_rgb[0] < 180 or ac_rgb[1] < 120) else ac_rgb

    h_lines_txt = _wrap_balanced_lines(h_raw, max_lines=2 if len(h_raw.split()) >= 4 else 1) if h_raw else []
    rendered_h = [
        _render_shaped_text_rgba(hl, h_sz, role="blur_hero", visual_style=visual_style, fill_rgba=(*hero_rgb, 255), assets_root=assets_root)
        for hl in h_lines_txt
    ]
    fitted_h: List["Image.Image"] = []
    for im in rendered_h:
        if im.width > max_line_w:
            sc = max_line_w / float(im.width)
            im = im.resize((max(4, int(round(im.width * sc))), max(4, int(round(im.height * sc)))), Image.Resampling.LANCZOS)
        fitted_h.append(im)

    k_img: Optional["Image.Image"] = None
    if k_raw:
        k_img = _render_shaped_text_rgba(k_raw, k_sz, role="blur_kicker", visual_style=visual_style, fill_rgba=(255, 255, 255, 252), assets_root=assets_root)
        if k_img.width > int(total_w * 0.86):
            sc = int(total_w * 0.86) / float(k_img.width)
            k_img = k_img.resize((max(4, int(round(k_img.width * sc))), max(4, int(round(k_img.height * sc)))), Image.Resampling.LANCZOS)

    gap = int(round(18 * scale)) if (k_img is not None and fitted_h) else 0
    h_gap = max(8, int(round(12 * scale)))
    total_h_stack = (k_img.height + gap if k_img is not None else 0) + sum(im.height for im in fitted_h) + h_gap * max(0, len(fitted_h) - 1)
    y_cursor = max(12, (total_h - total_h_stack) // 2)

    k_layer: Optional["Image.Image"] = None
    if k_img is not None:
        k_base = Image.new("RGBA", (total_w, total_h), (0, 0, 0, 0))
        k_base.paste(k_img, ((total_w - k_img.width) // 2, y_cursor), k_img)
        k_sh = _draw_soft_shadow_from_alpha(k_base.split()[3], 0, 3, 7, (0, 0, 0, 145))
        k_layer = Image.alpha_composite(k_sh, k_base)
        y_cursor += k_img.height + gap

    h_layers: List["Image.Image"] = []
    for im in fitted_h:
        hb = Image.new("RGBA", (total_w, total_h), (0, 0, 0, 0))
        hb.paste(im, ((total_w - im.width) // 2, y_cursor), im)
        h_sh = _draw_soft_shadow_from_alpha(hb.split()[3], 0, 4, 10, (0, 0, 0, 165))
        h_layers.append(Image.alpha_composite(h_sh, hb))
        y_cursor += im.height + h_gap

    hero_delay = min(0.22, max(0.08, word_times_rel[len(word_times_rel) // 2] * 0.35 if word_times_rel else 0.12))
    exit_dur = min(0.28, clip_duration * 0.16)
    exit_start = max(0.65, clip_duration - exit_dur)

    def _frames():
        for fi in range(n_frames):
            t_s = fi / float(fps)
            canvas = Image.new("RGBA", (total_w, total_h), (0, 0, 0, 0))
            fade_out = 1.0 if t_s < exit_start else (1.0 - manim_smooth((t_s - exit_start) / max(0.08, exit_dur)))
            if fade_out <= 0.01:
                yield canvas
                continue

            if k_layer is not None:
                pk = manim_rush_from((t_s - 0.04) / 0.28)
                dy_k = int(round((1.0 - pk) * 18.0 * scale))
                if pk > 0.02:
                    cur_k = _apply_alpha_scale(k_layer, pk * fade_out)
                    if dy_k != 0:
                        shifted = Image.new("RGBA", (total_w, total_h), (0, 0, 0, 0))
                        shifted.paste(cur_k, (0, dy_k))
                        cur_k = shifted
                    canvas = Image.alpha_composite(canvas, cur_k)

            for li, hl_img in enumerate(h_layers):
                st_t = hero_delay + li * 0.08
                if t_s < st_t:
                    continue
                ph = _clamp01((t_s - st_t) / 0.30)
                sc_h = 0.88 + 0.12 * manim_overshoot_pop(ph, 1.045)
                # Subtle organic float once settled
                drift_sc = 1.0 + 0.018 * manim_smooth(max(0.0, t_s - st_t - 0.30) / max(0.8, clip_duration))
                eff_sc = sc_h * drift_sc
                alpha_h = manim_rush_from(ph, 2.4) * fade_out
                if alpha_h <= 0.01:
                    continue
                scaled = hl_img.resize(
                    (max(2, int(round(total_w * eff_sc))), max(2, int(round(total_h * eff_sc)))),
                    Image.Resampling.BILINEAR,
                )
                ox = (total_w - scaled.width) // 2
                oy = (total_h - scaled.height) // 2
                layer = Image.new("RGBA", (total_w, total_h), (0, 0, 0, 0))
                layer.paste(_apply_alpha_scale(scaled, alpha_h), (ox, oy))
                canvas = Image.alpha_composite(canvas, layer)
            yield canvas

    _encode_frames_qtrle(output_mov, total_w, total_h, fps, _frames())


# ---------------------------------------------------------------------------
# Design 4: Subtle Scene-Integrated Minimal Typography + Manim Accent Stroke
# ---------------------------------------------------------------------------

def _render_minimal_pin_frames(
    output_mov: Path,
    total_w: int,
    total_h: int,
    fps: int,
    clip_duration: float,
    title: str,
    subtitle: str,
    accent_hex: str,
    scene_ctx: Dict[str, Any],
    visual_style: str,
    assets_root: Optional[Path],
    beat_index: int = 1,
) -> None:
    """
    Natural, simple, film-grade transparent scene typography with balanced ~1:1.5 font proportions
    and soft humanist/editorial pairings (Avenir Next, Georgia Italic, Kohinoor Devanagari, Baloo 2).
    """
    n_frames = max(12, int(round(clip_duration * fps)))
    main_raw = re.sub(r"\s+", " ", (title or "").strip())
    sub_raw = re.sub(r"\s+", " ", (subtitle or "").strip())
    scale = total_w / 460.0
    variant = abs(int(beat_index)) % 3

    # Balanced ~1 : 1.5 typographic hierarchy (warm, legible, natural proportions — zero tiny specks)
    pairings = [
        ("minimal_lead_sans", "minimal_hero_human", 38, 0.68, 0.6),
        ("minimal_lead_serif", "minimal_hero_human", 38, 0.70, 0.4),
        ("minimal_lead_sans", "minimal_hero_serif", 39, 0.66, 0.6),
    ]
    lead_role, hero_role, base_hero_px, ratio_sub, track_px = pairings[variant]
    if visual_style == "pixel_8bit":
        lead_role, hero_role = "minimal_lead_sans", "minimal"

    # When single phrase has >= 3 words and no explicit subtitle, naturally split across balanced 2 lines
    if not sub_raw and len(main_raw.split()) >= 4:
        lines_2 = _wrap_balanced_lines(main_raw, max_lines=2)
        if len(lines_2) == 2:
            sub_raw, main_raw = lines_2[0], lines_2[1]

    single_boost = 1.0 if sub_raw else 1.12
    m_sz = max(29, int(round(base_hero_px * single_boost * scale)))
    s_sz = max(20, int(round(m_sz * ratio_sub)))

    pos = scene_ctx.get("safe_pos", "mid_bottom")
    z_luma = (
        (scene_ctx.get("center_zone_luma") or {}).get(pos)
        or (scene_ctx.get("zone_luma") or {}).get(pos, scene_ctx.get("avg_luma", 0.5))
    )
    light_zone = z_luma >= 0.56

    ink = scene_ctx.get("ink_color", (24, 26, 32))
    warm_gold = (253, 224, 96)
    warm_ivory = (252, 250, 245)
    if light_zone:
        lead_rgba = (min(74, ink[0] + 22), min(74, ink[1] + 22), min(82, ink[2] + 22), 235)
        hero_rgba = (*ink, 250)
        halo_rgba = (255, 253, 248, 128)
    else:
        lead_rgba = (*warm_ivory, 232)
        hero_rgba = (*warm_gold, 252) if (sub_raw and variant in (0, 2)) else (255, 255, 255, 252)
        halo_rgba = (6, 10, 18, 182)

    pad_x = int(round(22 * scale))
    max_mw = max(110, total_w - pad_x * 2)

    m_img = _render_shaped_text_rgba(
        main_raw, m_sz, role=hero_role, visual_style=visual_style, fill_rgba=hero_rgba, assets_root=assets_root
    )
    if m_img.width > max_mw:
        sc = max_mw / float(m_img.width)
        m_img = m_img.resize((max(4, int(round(m_img.width * sc))), max(4, int(round(m_img.height * sc)))), Image.Resampling.LANCZOS)

    s_img: Optional["Image.Image"] = None
    if sub_raw:
        s_track = (track_px * scale) if not _has_devanagari(sub_raw) else 0.0
        s_img = _render_shaped_text_rgba(
            sub_raw, s_sz, role=lead_role, visual_style=visual_style,
            fill_rgba=lead_rgba, assets_root=assets_root, tracking=s_track,
        )
        if s_img.width > max_mw:
            sc = max_mw / float(s_img.width)
            s_img = s_img.resize((max(4, int(round(s_img.width * sc))), max(4, int(round(s_img.height * sc)))), Image.Resampling.LANCZOS)

    is_centered = ("center" in pos) or (pos in ("middle", "mid_top", "mid_bottom"))
    right_align = ("right" in pos) and not is_centered
    mw, mh = m_img.width, m_img.height
    mx = ((total_w - mw) // 2) if is_centered else ((total_w - pad_x - mw) if right_align else pad_x)

    line_gap = max(6, int(round(m_sz * 0.20)))
    stack_h = mh + ((s_img.height + line_gap) if s_img is not None else 0)
    top_y = max(8, (total_h - stack_h) // 2)
    sy = top_y
    my = top_y + ((s_img.height + line_gap) if s_img is not None else 0)

    main_base = Image.new("RGBA", (total_w, total_h), (0, 0, 0, 0))
    main_base.paste(m_img, (mx, my), m_img)
    main_contact = _draw_soft_shadow_from_alpha(main_base.split()[3], 0, 2, 3, (halo_rgba[0], halo_rgba[1], halo_rgba[2], min(225, halo_rgba[3] + 18)))
    main_ambient = _draw_soft_shadow_from_alpha(main_base.split()[3], 0, 5 if not light_zone else 2, 12, halo_rgba)
    main_layer = Image.alpha_composite(Image.alpha_composite(main_ambient, main_contact), main_base)

    sub_layer: Optional["Image.Image"] = None
    if s_img is not None:
        sx = ((total_w - s_img.width) // 2) if is_centered else ((total_w - pad_x - s_img.width) if right_align else pad_x)
        sb = Image.new("RGBA", (total_w, total_h), (0, 0, 0, 0))
        sb.paste(s_img, (sx, sy), s_img)
        s_halo = _draw_soft_shadow_from_alpha(sb.split()[3], 0, 2, 9, halo_rgba)
        sub_layer = Image.alpha_composite(s_halo, sb)

    exit_dur = min(0.24, clip_duration * 0.16)
    exit_start = max(0.55, clip_duration - exit_dur)

    def _frames():
        for fi in range(n_frames):
            t_s = fi / float(fps)
            canvas = Image.new("RGBA", (total_w, total_h), (0, 0, 0, 0))
            fade_out = 1.0 if t_s < exit_start else (1.0 - manim_smooth((t_s - exit_start) / max(0.08, exit_dur)))
            if fade_out <= 0.01:
                yield canvas
                continue

            if sub_layer is not None:
                ps = manim_rush_from(t_s / 0.26)
                if ps > 0.02:
                    s_dy = int(round((1.0 - ps) * 10.0 * scale))
                    s_cur = _apply_alpha_scale(sub_layer, ps * fade_out)
                    if s_dy != 0:
                        sh_s = Image.new("RGBA", (total_w, total_h), (0, 0, 0, 0))
                        sh_s.paste(s_cur, (0, s_dy))
                        s_cur = sh_s
                    canvas = Image.alpha_composite(canvas, s_cur)

            pm = manim_rush_from((t_s - 0.06) / 0.28)
            if pm > 0.02:
                dy = int(round((1.0 - pm) * 12.0 * scale))
                m_cur = _apply_alpha_scale(main_layer, pm * fade_out)
                if dy != 0:
                    shf = Image.new("RGBA", (total_w, total_h), (0, 0, 0, 0))
                    shf.paste(m_cur, (0, dy))
                    m_cur = shf
                canvas = Image.alpha_composite(canvas, m_cur)
            yield canvas

    _encode_frames_qtrle(output_mov, total_w, total_h, fps, _frames())


# ---------------------------------------------------------------------------
# Design 5: Transparent Editorial KPI Count-Up + Open Brush Arc (Zero Box!)
# ---------------------------------------------------------------------------

def _render_editorial_kpi_frames(
    output_mov: Path,
    total_w: int,
    total_h: int,
    fps: int,
    clip_duration: float,
    metric_raw: str,
    label_raw: str,
    accent_hex: str,
    scene_ctx: Dict[str, Any],
    visual_style: str,
    assets_root: Optional[Path],
) -> None:
    """Render pure transparent editorial KPI count-up + open radial arc stroke (no opaque card box)."""
    n_frames = max(12, int(round(clip_duration * fps)))
    m_txt = re.sub(r"\s+", " ", (metric_raw or "80%").strip())
    l_txt = re.sub(r"\s+", " ", (label_raw or "").strip())
    scale = total_w / 440.0
    val_sz = max(38, int(round(68 * scale)))
    lbl_sz = max(14, int(round(19 * scale)))

    pos = scene_ctx.get("safe_pos", "top_right")
    z_luma = (scene_ctx.get("zone_luma") or {}).get(pos, scene_ctx.get("avg_luma", 0.5))
    light_zone = z_luma >= 0.54
    ink = scene_ctx.get("ink_color", (28, 30, 36))
    text_rgba = (*ink, 250) if light_zone else (248, 250, 252, 252)
    halo_rgba = (252, 249, 240, 125) if light_zone else (8, 12, 20, 185)
    ac_rgb = hex_to_rgb(accent_hex)
    ring_rgb = (250, 204, 21) if not light_zone else (max(145, ac_rgb[0]), min(135, ac_rgb[1] + 24), max(24, ac_rgb[2]))

    m_num = re.search(r"([₹$€£]?\s*)([\d,]+(?:\.\d+)?)(.*)", m_txt)
    prefix = m_num.group(1) if m_num else ""
    target_val = float(m_num.group(2).replace(",", "")) if m_num else 0.0
    suffix = (m_num.group(3) if m_num else m_txt).strip()
    is_pct = "%" in m_txt
    sweep_target = min(320.0, max(95.0, (target_val / 100.0) * 320.0)) if is_pct else 270.0
    has_comma = bool(m_num and "," in m_num.group(2))
    is_int = bool(m_num and "." not in m_num.group(2))

    # Measure final width cleanly first to lock center alignment
    final_val_img = _render_shaped_text_rgba(m_txt, val_sz, role="blur_hero", visual_style=visual_style, fill_rgba=text_rgba, assets_root=assets_root)
    max_vw = max(100, int(round(total_w * 0.62)))
    if final_val_img.width > max_vw:
        sc = max_vw / float(final_val_img.width)
        val_sz = max(28, int(round(val_sz * sc)))
        final_val_img = final_val_img.resize((max(4, int(round(final_val_img.width * sc))), max(4, int(round(final_val_img.height * sc)))), Image.Resampling.LANCZOS)

    lbl_layer: Optional["Image.Image"] = None
    if l_txt:
        disp_lbl = l_txt.upper() if not _has_devanagari(l_txt) else l_txt
        l_img = _render_shaped_text_rgba(disp_lbl, lbl_sz, role="blur_kicker", visual_style=visual_style, fill_rgba=(*ring_rgb, 240), assets_root=assets_root)
        if l_img.width > int(round(total_w * 0.70)):
            sc = int(round(total_w * 0.70)) / float(l_img.width)
            l_img = l_img.resize((max(4, int(round(l_img.width * sc))), max(4, int(round(l_img.height * sc)))), Image.Resampling.LANCZOS)
        lb = Image.new("RGBA", (total_w, total_h), (0, 0, 0, 0))
        lb.paste(l_img, ((total_w - l_img.width) // 2, max(8, total_h - l_img.height - int(round(12 * scale)))), l_img)
        lbl_layer = Image.alpha_composite(_draw_soft_shadow_from_alpha(lb.split()[3], 0, 1, 6, halo_rgba), lb)

    # Pre-cache static final numeral layer after count-up completes for ultra-fast rendering
    fb_val = Image.new("RGBA", (total_w, total_h), (0, 0, 0, 0))
    vx_end = (total_w - final_val_img.width) // 2
    vy_end = max(8, int(round((total_h - final_val_img.height) * 0.40)))
    fb_val.paste(final_val_img, (vx_end, vy_end), final_val_img)
    final_val_layer = Image.alpha_composite(_draw_soft_shadow_from_alpha(fb_val.split()[3], 0, 3, 9, halo_rgba), fb_val)

    ring_r = max(34, int(round(min(total_w, total_h) * 0.36)))
    rcx, rcy = total_w // 2, vy_end + final_val_img.height // 2
    ring_w = max(3, int(round(4.5 * scale)))
    exit_dur = min(0.24, clip_duration * 0.16)
    exit_start = max(0.55, clip_duration - exit_dur)
    val_cache: Dict[str, "Image.Image"] = {}

    def _frames():
        count_dur = 0.56
        for fi in range(n_frames):
            t_s = fi / float(fps)
            canvas = Image.new("RGBA", (total_w, total_h), (0, 0, 0, 0))
            fade_out = 1.0 if t_s < exit_start else (1.0 - manim_smooth((t_s - exit_start) / max(0.08, exit_dur)))
            if fade_out <= 0.01:
                yield canvas
                continue

            p_in = manim_rush_from(t_s / 0.24)
            p_cnt = manim_smooth(t_s / count_dur)

            # Open translucent radial arc on pure transparent canvas (no opaque fill!)
            arc_deg = sweep_target * p_cnt
            if arc_deg >= 4.0:
                ss = 2
                arc_img = Image.new("RGBA", (total_w * ss, total_h * ss), (0, 0, 0, 0))
                ad = ImageDraw.Draw(arc_img)
                bx = [int((rcx - ring_r) * ss), int((rcy - ring_r) * ss), int((rcx + ring_r) * ss), int((rcy + ring_r) * ss)]
                ad.arc(bx, start=-90, end=270, fill=(*ring_rgb, int(round(36 * fade_out))), width=ring_w * ss)
                ad.arc(bx, start=-90, end=int(round(-90 + arc_deg)), fill=(*ring_rgb, int(round(220 * fade_out))), width=ring_w * ss)
                canvas = Image.alpha_composite(canvas, arc_img.resize((total_w, total_h), Image.Resampling.LANCZOS))

            if p_cnt >= 0.995 or target_val <= 0:
                v_layer = final_val_layer
            else:
                cur_n = target_val * p_cnt
                fmt_n = f"{int(round(cur_n)):,}" if (is_int and has_comma) else (str(int(round(cur_n))) if is_int else f"{cur_n:.1f}")
                cur_txt = f"{prefix}{fmt_n}{(' ' + suffix) if (suffix and not suffix.startswith('%')) else suffix}"
                if cur_txt not in val_cache:
                    im_c = _render_shaped_text_rgba(cur_txt, val_sz, role="blur_hero", visual_style=visual_style, fill_rgba=text_rgba, assets_root=assets_root)
                    cb = Image.new("RGBA", (total_w, total_h), (0, 0, 0, 0))
                    cb.paste(im_c, ((total_w - im_c.width) // 2, vy_end), im_c)
                    val_cache[cur_txt] = Image.alpha_composite(_draw_soft_shadow_from_alpha(cb.split()[3], 0, 3, 9, halo_rgba), cb)
                v_layer = val_cache[cur_txt]

            dy = int(round((1.0 - p_in) * 14.0 * scale))
            v_cur = _apply_alpha_scale(v_layer, p_in * fade_out)
            if dy != 0:
                shf = Image.new("RGBA", (total_w, total_h), (0, 0, 0, 0))
                shf.paste(v_cur, (0, dy))
                v_cur = shf
            canvas = Image.alpha_composite(canvas, v_cur)

            if lbl_layer is not None:
                p_l = manim_rush_from((t_s - 0.14) / 0.28)
                if p_l > 0.02:
                    canvas = Image.alpha_composite(canvas, _apply_alpha_scale(lbl_layer, p_l * fade_out))
            yield canvas

    _encode_frames_qtrle(output_mov, total_w, total_h, fps, _frames())


def _render_bubble_mov(
    output_mov: Path,
    total_w: int,
    total_h: int,
    bubble_box: Tuple[int, int, int, int],
    fps: int,
    clip_duration: float,
    design: str,
    tail_dir: str,
    scene_ctx: Dict[str, Any],
    lines: List[str],
    font_size: int,
    raw_text: str,
    visual_style: str,
    assets_root: Optional[Path],
) -> None:
    """Render 30fps qtrle bubble emerging organically from the speaker/thinker tail tip."""
    n_frames = max(12, int(round(clip_duration * fps)))
    bubble_1x, origin, txt_layers = _build_bubble_artwork_2x(
        total_w=total_w,
        total_h=total_h,
        bubble_box=bubble_box,
        design=design,
        tail_dir=tail_dir,
        paper_rgb=scene_ctx["paper_tint"],
        ink_rgb=scene_ctx["ink_color"],
        lines=lines,
        font_path_size=font_size,
        raw_text=raw_text,
        visual_style=visual_style,
        assets_root=assets_root,
    )
    ox, oy = origin
    exit_dur = min(0.24, clip_duration * 0.16)
    exit_start = max(0.55, clip_duration - exit_dur)

    def _frames():
        for fi in range(n_frames):
            t_s = fi / float(fps)
            fade_out = 1.0 if t_s < exit_start else (1.0 - manim_smooth((t_s - exit_start) / max(0.08, exit_dur)))
            if fade_out <= 0.01:
                yield Image.new("RGBA", (total_w, total_h), (0, 0, 0, 0))
                continue

            p_pop = _clamp01((t_s - 0.04) / 0.32)
            sc = 0.25 + 0.75 * manim_overshoot_pop(p_pop, 1.055)
            # Subtle ambient bob after settling
            bob_y = int(round(1.6 * math.sin(2.0 * math.pi * 0.45 * max(0.0, t_s - 0.36)))) if p_pop >= 1.0 else 0

            # Compose text lines staggering 90ms after bubble expands
            merged = bubble_1x.copy()
            for li, tl in enumerate(txt_layers):
                pt = manim_rush_from((t_s - (0.14 + li * 0.09)) / 0.22)
                if pt > 0.02:
                    merged = Image.alpha_composite(merged, _apply_alpha_scale(tl, pt))

            alpha = min(1.0, p_pop * 3.2) * fade_out
            if sc < 0.995:
                nw = max(4, int(round(total_w * sc)))
                nh = max(4, int(round(total_h * sc)))
                scaled = merged.resize((nw, nh), Image.Resampling.BILINEAR)
                px = int(round(ox - ox * sc))
                py = int(round(oy - oy * sc)) + bob_y
                out = Image.new("RGBA", (total_w, total_h), (0, 0, 0, 0))
                out.paste(_apply_alpha_scale(scaled, alpha), (px, py))
                yield out
            else:
                out = _apply_alpha_scale(merged, alpha)
                if bob_y != 0:
                    shifted = Image.new("RGBA", (total_w, total_h), (0, 0, 0, 0))
                    shifted.paste(out, (0, bob_y))
                    out = shifted
                yield out

    _encode_frames_qtrle(output_mov, total_w, total_h, fps, _frames())


# ---------------------------------------------------------------------------
# Unified Scene-Native Overlay Spec Builder (called by render_pipeline)
# ---------------------------------------------------------------------------

def _render_frosted_callout_frames(
    output_mov: Path,
    total_w: int,
    total_h: int,
    fps: int,
    clip_duration: float,
    title: str,
    subtitle: str,
    visual_style: str,
    assets_root: Optional[Path],
) -> None:
    """Subtle translucent matte frosted pill for busy scenes where bare text cannot cleanly read."""
    n_frames = max(12, int(round(clip_duration * fps)))
    main_raw = re.sub(r"\s+", " ", (title or "").strip())
    sub_raw = re.sub(r"\s+", " ", (subtitle or "").strip())
    scale = total_w / 480.0
    m_sz = max(24, int(round(32 * scale)))
    s_sz = max(18, int(round(m_sz * 0.72)))
    max_mw = max(100, int(round(total_w * 0.80)))

    m_img = _render_shaped_text_rgba(
        main_raw, m_sz, role="minimal_hero_human", visual_style=visual_style, fill_rgba=(255, 255, 255, 250), assets_root=assets_root
    )
    if m_img.width > max_mw:
        sc = max_mw / float(m_img.width)
        m_img = m_img.resize((max(4, int(round(m_img.width * sc))), max(4, int(round(m_img.height * sc)))), Image.Resampling.LANCZOS)

    s_img: Optional["Image.Image"] = None
    if sub_raw:
        s_img = _render_shaped_text_rgba(
            sub_raw, s_sz, role="minimal_lead_serif", visual_style=visual_style, fill_rgba=(253, 224, 96, 240), assets_root=assets_root
        )
        if s_img.width > max_mw:
            sc = max_mw / float(s_img.width)
            s_img = s_img.resize((max(4, int(round(s_img.width * sc))), max(4, int(round(s_img.height * sc)))), Image.Resampling.LANCZOS)

    gap = max(5, int(round(m_sz * 0.18)))
    content_w = max(m_img.width, s_img.width if s_img is not None else 0)
    content_h = m_img.height + ((s_img.height + gap) if s_img is not None else 0)
    pad_x = max(24, int(round(32 * scale)))
    pad_y = max(14, int(round(18 * scale)))
    pw = min(total_w - 24, content_w + pad_x * 2)
    ph = min(total_h - 24, content_h + pad_y * 2)
    bx0 = (total_w - pw) // 2
    by0 = (total_h - ph) // 2
    bx1 = bx0 + pw
    by1 = by0 + ph

    pill_mask = Image.new("L", (total_w, total_h), 0)
    ImageDraw.Draw(pill_mask).rounded_rectangle([bx0, by0, bx1, by1], radius=min(24, ph // 2), fill=255)
    sh = _draw_soft_shadow_from_alpha(pill_mask, 0, 5, 14, (6, 8, 14, 110))
    pill = Image.new("RGBA", (total_w, total_h), (0, 0, 0, 0))
    pd = ImageDraw.Draw(pill)
    pd.rounded_rectangle([bx0, by0, bx1, by1], radius=min(24, ph // 2), fill=(12, 16, 24, 152), outline=(255, 255, 255, 36), width=1)
    base = Image.alpha_composite(sh, pill)

    cy = by0 + (ph - content_h) // 2
    if s_img is not None:
        base.paste(s_img, ((total_w - s_img.width) // 2, cy), s_img)
        cy += s_img.height + gap
    base.paste(m_img, ((total_w - m_img.width) // 2, cy), m_img)

    exit_dur = min(0.24, clip_duration * 0.16)
    exit_start = max(0.55, clip_duration - exit_dur)

    def _frames():
        for fi in range(n_frames):
            t_s = fi / float(fps)
            fade_out = 1.0 if t_s < exit_start else (1.0 - manim_smooth((t_s - exit_start) / max(0.08, exit_dur)))
            p_in = manim_rush_from(t_s / 0.28)
            dy = int(round((1.0 - p_in) * 12.0 * scale))
            cur = _apply_alpha_scale(base, p_in * fade_out)
            if dy != 0:
                shf = Image.new("RGBA", (total_w, total_h), (0, 0, 0, 0))
                shf.paste(cur, (0, dy))
                cur = shf
            yield cur

    _encode_frames_qtrle(output_mov, total_w, total_h, fps, _frames())


def build_scene_native_mg_spec(
    cutout: Dict[str, Any],
    beat_index: int,
    width: int,
    height: int,
    fps: int,
    clip_duration: float,
    cutout_dir: Path,
    scene_path: Optional[Path] = None,
    visual_style: str = "cinematic_2d",
    word_times_rel: Optional[List[float]] = None,
    emphasis_peaks_rel: Optional[List[float]] = None,
    assets_root: Optional[Path] = None,
) -> Dict[str, Any]:
    """
    Build animated 30fps RGBA scene-native overlay spec (bubble, blurred typography, or minimal pin)
    and auto-adapt color, placement, and tail orientation to the actual scene illustration.
    """
    design = str(cutout.get("design") or "speech_bubble")
    scene_ctx = inspect_scene_visual_context(scene_path, default_bg_hex=cutout.get("card_bg", "#FAF7EE"))
    mov_path = cutout_dir / f"scene_native_beat_{beat_index:03d}.mov"
    scale = min(width / 1920.0, height / 1080.0)
    is_vert = height > width

    enter_st = 0.08
    if design == "blur_type_card":
        enter_st = 0.06
        if emphasis_peaks_rel:
            early_pk = next((p for p in emphasis_peaks_rel if 0.04 <= p <= 0.14), None)
            if early_pk is not None:
                enter_st = max(0.05, round(early_pk - 0.02, 3))
    elif emphasis_peaks_rel:
        first_peak = next((p for p in emphasis_peaks_rel if 0.06 <= p <= max(0.3, clip_duration * 0.45)), None)
        if first_peak is not None:
            enter_st = max(0.05, round(first_peak - 0.05, 3))

    mov_dur = max(0.85, round(clip_duration - enter_st - 0.04, 3))
    exit_end = round(min(clip_duration - 0.03, enter_st + mov_dur), 3)

    # Art-director quality gate: if bare floating typography doesn't fit cleanly over a busy/portrait frame,
    # upgrade seamlessly to a think text box (thought_bubble), optical blur card (blur_type_card), or frosted film pill.
    if design in ("minimal_type_pin", "creative_callout_transparent") and not str(cutout.get("position") or "").strip():
        cz = scene_ctx.get("center_zone_clutter") or {}
        clean_center_ok = (not cz) or (min(cz.values()) <= 0.105)
        if not clean_center_ok and scene_ctx.get("has_image"):
            corner_ok = float(scene_ctx.get("corner_min_clutter", 1.0)) <= 0.088
            if corner_ok and (abs(int(beat_index)) % 3) in (0, 1):
                design = "thought_bubble"
                combined = re.sub(r"\s+", " ", f"{cutout.get('label') or ''} {cutout.get('headline') or cutout.get('excerpt') or ''}".strip())
                cutout = {**cutout, "design": "thought_bubble", "headline": combined, "label": "", "position": ""}
            elif (abs(int(beat_index)) % 3) == 2 or not corner_ok:
                design = "blur_type_card"
                enter_st = 0.06
                mov_dur = max(0.85, round(clip_duration - enter_st - 0.04, 3))
                exit_end = round(min(clip_duration - 0.03, enter_st + mov_dur), 3)
            else:
                design = "editorial_frosted_callout"

    if design == "editorial_frosted_callout":
        card_w = max(380, int(round(width * (0.86 if is_vert else 0.62))))
        card_h = max(130, int(round(170 * scale)))
        _render_frosted_callout_frames(
            output_mov=mov_path,
            total_w=card_w,
            total_h=card_h,
            fps=fps,
            clip_duration=mov_dur,
            title=str(cutout.get("headline") or cutout.get("excerpt") or ""),
            subtitle=str(cutout.get("label") or ""),
            visual_style=visual_style,
            assets_root=assets_root,
        )
        pos = str(cutout.get("position") or ("bottom_center" if (beat_index % 2 == 1) else "mid_bottom"))
        tx = max(0, (width - card_w) // 2)
        ty = max(0, int(round(height - card_h - max(18, height * (0.055 if pos == "bottom_center" else 0.18)))))
        return {
            "beat_index": beat_index,
            "type": cutout.get("type", "scene_typography"),
            "design": design,
            "position": pos,
            "anim": "manim_frosted_pill",
            "is_animated_video": True,
            "bg_blur_mode": False,
            "png_path": str(mov_path),
            "dimensions": [card_w, card_h],
            "target_xy": [tx, ty],
            "x_expr": str(tx),
            "y_expr": str(ty),
            "enter_sec": round(enter_st, 3),
            "exit_sec": exit_end,
            "card_filter": f"setpts=PTS+{enter_st:.3f}/TB,format=rgba",
            "overlay_filter": f"overlay=x='{tx}':y='{ty}':enable='between(t,{enter_st:.3f},{exit_end:.3f})':eof_action=pass",
        }

    if design == "blur_type_card":
        card_w = int(round(width * (0.90 if is_vert else 0.80)))
        card_h = int(round(height * (0.50 if is_vert else 0.56)))
        kicker = str(cutout.get("label") or "")
        hero = str(cutout.get("headline") or cutout.get("excerpt") or "")
        _render_blur_type_card_frames(
            output_mov=mov_path,
            total_w=card_w,
            total_h=card_h,
            fps=fps,
            clip_duration=mov_dur,
            kicker=kicker,
            hero=hero,
            accent_hex=cutout.get("highlight_hex", "#FDE047"),
            visual_style=visual_style,
            word_times_rel=word_times_rel or [],
            assets_root=assets_root,
        )
        tx = max(0, (width - card_w) // 2)
        ty = max(0, int(round((height - card_h) * (0.44 if cutout.get("captions_enabled") else 0.48))))
        return {
            "beat_index": beat_index,
            "type": cutout.get("type", "typography_focus"),
            "design": design,
            "position": "center",
            "anim": "manim_blur_focus",
            "is_animated_video": True,
            "bg_blur_mode": True,
            "png_path": str(mov_path),
            "dimensions": [card_w, card_h],
            "target_xy": [tx, ty],
            "x_expr": str(tx),
            "y_expr": str(ty),
            "enter_sec": round(enter_st, 3),
            "exit_sec": exit_end,
            "card_filter": f"setpts=PTS+{enter_st:.3f}/TB,format=rgba",
            "overlay_filter": f"overlay=x='{tx}':y='{ty}':enable='between(t,{enter_st:.3f},{exit_end:.3f})':eof_action=pass",
        }

    if design in ("minimal_type_pin", "creative_callout_transparent"):
        card_w = max(380, int(round(width * (0.86 if is_vert else 0.62))))
        card_h = max(145, int(round(195 * scale)))
        # Rotate naturally across middle, middle-top, middle-bottom, and bottom caption spot
        cz = scene_ctx.get("center_zone_clutter") or {}
        cycle_slots = ("mid_bottom", "top_center", "bottom_center", "middle", "mid_top")
        rot = abs(int(beat_index)) % len(cycle_slots)
        rotated = cycle_slots[rot:] + cycle_slots[:rot]
        pos = str(cutout.get("position") or "").strip()
        if not pos:
            if cz:
                min_c = min(cz.values())
                # Avoid placing over high-clutter portrait face regions ("middle" / "mid_top")
                for cand_z in rotated:
                    if cand_z in ("middle", "mid_top") and cz.get(cand_z, 1.0) > min_c * 1.15:
                        continue
                    pos = cand_z
                    break
                if not pos:
                    pos = min(cz, key=lambda k: cz[k])
            else:
                pos = rotated[0]
        _render_minimal_pin_frames(
            output_mov=mov_path,
            total_w=card_w,
            total_h=card_h,
            fps=fps,
            clip_duration=mov_dur,
            title=str(cutout.get("headline") or cutout.get("excerpt") or ""),
            subtitle=str(cutout.get("label") or ""),
            accent_hex=cutout.get("highlight_hex", "#EAB308"),
            scene_ctx={**scene_ctx, "safe_pos": pos},
            visual_style=visual_style,
            assets_root=assets_root,
            beat_index=beat_index,
        )
        margin = int(round(44 * scale))
        if "left" in pos:
            tx = margin
        elif "right" in pos:
            tx = max(margin, width - card_w - margin)
        else:
            tx = max(0, (width - card_w) // 2)
        if pos == "top_center":
            ty = max(16, int(round(height * 0.05)))
        elif pos == "mid_top":
            ty = max(24, int(round(height * 0.19)))
        elif pos == "middle":
            ty = max(0, (height - card_h) // 2)
        elif pos == "mid_bottom":
            ty = max(0, int(round((height - card_h) * 0.74)))
        elif pos == "bottom_center":
            ty = max(0, int(round(height - card_h - max(18, height * 0.055))))
        elif "top" in pos:
            ty = margin
        else:
            ty = max(0, int(round((height - card_h) * 0.72)))
        return {
            "beat_index": beat_index,
            "type": cutout.get("type", "scene_typography"),
            "design": design,
            "position": pos,
            "anim": "manim_write_on",
            "is_animated_video": True,
            "bg_blur_mode": False,
            "png_path": str(mov_path),
            "dimensions": [card_w, card_h],
            "target_xy": [tx, ty],
            "x_expr": str(tx),
            "y_expr": str(ty),
            "enter_sec": round(enter_st, 3),
            "exit_sec": exit_end,
            "card_filter": f"setpts=PTS+{enter_st:.3f}/TB,format=rgba",
            "overlay_filter": f"overlay=x='{tx}':y='{ty}':enable='between(t,{enter_st:.3f},{exit_end:.3f})':eof_action=pass",
        }

    if design == "editorial_kpi_transparent":
        card_w = max(320, int(round(width * (0.58 if is_vert else 0.36))))
        card_h = max(200, int(round(270 * scale)))
        pos = cutout.get("position") or scene_ctx.get("safe_top_pos") or scene_ctx.get("safe_pos", "top_right")
        _render_editorial_kpi_frames(
            output_mov=mov_path,
            total_w=card_w,
            total_h=card_h,
            fps=fps,
            clip_duration=mov_dur,
            metric_raw=str(cutout.get("headline") or "80%"),
            label_raw=str(cutout.get("label") or ""),
            accent_hex=cutout.get("highlight_hex", "#EAB308"),
            scene_ctx={**scene_ctx, "safe_pos": pos},
            visual_style=visual_style,
            assets_root=assets_root,
        )
        margin = int(round(42 * scale))
        tx = margin if "left" in pos else max(margin, width - card_w - margin)
        ty = margin if "top" in pos else int(round((height - card_h) * 0.38))
        return {
            "beat_index": beat_index,
            "type": cutout.get("type", "metric_counter"),
            "design": design,
            "position": pos,
            "anim": "manim_kpi_arc",
            "is_animated_video": True,
            "bg_blur_mode": False,
            "png_path": str(mov_path),
            "dimensions": [card_w, card_h],
            "target_xy": [tx, ty],
            "x_expr": str(tx),
            "y_expr": str(ty),
            "enter_sec": round(enter_st, 3),
            "exit_sec": exit_end,
            "card_filter": f"setpts=PTS+{enter_st:.3f}/TB,format=rgba",
            "overlay_filter": f"overlay=x='{tx}':y='{ty}':enable='between(t,{enter_st:.3f},{exit_end:.3f})':eof_action=pass",
        }

    # speech_bubble / thought_bubble (Reference Image 1 aesthetic: 2 balanced lines + plump roomy lobes/oval)
    raw_bubble = re.sub(r"\s+", " ", str(cutout.get("headline") or cutout.get("excerpt") or "").strip())
    ax0_norm = float(scene_ctx.get("active_x0_norm", 0.0))
    ax1_norm = float(scene_ctx.get("active_x1_norm", 1.0))
    ax0 = max(0, int(round(ax0_norm * width)))
    ax1 = min(width, max(ax0 + 180, int(round(ax1_norm * width))))
    active_w = max(200, ax1 - ax0)
    is_pillarboxed = (not is_vert) and (ax0_norm > 0.08 or ax1_norm < 0.92)

    font_sz = max(20 if is_pillarboxed else 22, int(round((25 if is_pillarboxed else 29) * scale)))
    lines = _wrap_balanced_lines(raw_bubble, max_lines=2)
    measured = [
        _render_shaped_text_rgba(ln, font_sz, role="comic", visual_style=visual_style, fill_rgba=(30, 30, 30, 255), assets_root=assets_root)
        for ln in lines
    ]
    if is_pillarboxed:
        max_bw = max(210, int(round(active_w * 0.72)))
    else:
        max_bw = max(260, int(round(width * (0.58 if is_vert else 0.30))))
    longest_w = max((im.width for im in measured), default=120)
    if longest_w > max_bw - int(round(78 * scale)):
        scale_down = (max_bw - int(round(78 * scale))) / float(max(1, longest_w))
        font_sz = max(17, int(round(font_sz * scale_down)))
        measured = [
            _render_shaped_text_rgba(ln, font_sz, role="comic", visual_style=visual_style, fill_rgba=(30, 30, 30, 255), assets_root=assets_root)
            for ln in lines
        ]
        longest_w = max((im.width for im in measured), default=120)

    sum_lh = sum(im.height for im in measured) + int(round(font_sz * 0.36 * max(0, len(measured) - 1)))
    bw = max(int(round(190 * scale)), min(max_bw, int(round(longest_w + 84 * scale))))
    bh = max(int(round(104 * scale)), int(round(sum_lh + 62 * scale)))

    pad_x = max(32, int(round(36 * scale)))
    pad_top = max(46, int(round(52 * scale)))
    pad_bot = max(50, int(round(54 * scale)))
    total_w = bw + pad_x * 2
    total_h = bh + pad_top + pad_bot

    pos = cutout.get("position") or scene_ctx.get("safe_pos", "top_right")
    margin = int(round(34 * scale))
    caption_lift = int(round(140 * (height / 1080.0))) if cutout.get("captions_enabled") else 0
    cx_norm = float(scene_ctx.get("cx_norm", 0.50))
    cy_norm = float(scene_ctx.get("cy_norm", 0.40))
    subj_x = cx_norm * width
    subj_y = cy_norm * height

    if not is_vert and total_w < width * 0.75:
        # Place bubble beside the speaker/subject head inside the active scene span (never stranded in outer margins/pillarboxes!)
        gap_x = max(14, int(round(active_w * 0.05)))
        if is_pillarboxed:
            inset = max(8, int(round(margin * 0.35)))
            min_tx = max(margin, ax0 + inset)
            max_tx = min(width - total_w - margin, ax1 - total_w - inset)
            if max_tx < min_tx:
                # Narrow portrait pillarbox: allow slight outer cushion while keeping bubble & tail anchored inside panel
                min_tx = max(margin, ax0 - int(round(total_w * 0.14)))
                max_tx = min(width - total_w - margin, ax1 - total_w + int(round(total_w * 0.14)))
            if max_tx < min_tx:
                min_tx = max_tx = max(0, (ax0 + ax1 - total_w) // 2)
            rx = max_tx
            lx = min_tx
        else:
            min_tx = max(margin, ax0 + margin)
            max_tx = min(width - total_w - margin, ax1 - total_w - margin)
            if max_tx < min_tx:
                min_tx = max_tx = max(0, (ax0 + ax1 - total_w) // 2)
            rx = max(min_tx, min(max_tx, int(round(subj_x + gap_x))))
            lx = max(min_tx, min(max_tx, int(round(subj_x - gap_x - total_w))))

        max_ty = max(margin, height - total_h - margin - caption_lift)
        ty_hi = max(margin, min(max_ty, int(round(subj_y - total_h * 1.02))))
        ty_lo = max(margin, min(max_ty, int(round(subj_y - total_h * 0.72))))
        cand_list = [
            (rx, ty_hi, "top_right", True),
            (lx, ty_hi, "top_left", True),
            (rx, ty_lo, "top_right", False),
            (lx, ty_lo, "top_left", False),
        ]
        tx, ty, pos = _pick_bubble_box_from_image(
            scene_path=scene_path,
            width=width,
            height=height,
            total_w=total_w,
            total_h=total_h,
            candidates=cand_list,
            subj_x=subj_x,
            active_x0_norm=ax0_norm,
            active_x1_norm=ax1_norm,
            is_pillarboxed=is_pillarboxed,
        )
    else:
        if "left" in pos:
            tx = margin
        elif "right" in pos:
            tx = max(margin, width - total_w - margin)
        else:
            tx = max(margin, (width - total_w) // 2)
        if "top" in pos:
            ty = margin
        elif "bottom" in pos:
            ty = max(margin, height - total_h - margin - caption_lift)
        else:
            ty = max(margin, int(round((height - total_h) * (0.28 if is_vert else 0.34))))

    explicit_tail = (cutout.get("extra") or {}).get("tail_dir")
    if explicit_tail:
        tail_dir = str(explicit_tail)
    else:
        b_cx = tx + total_w * 0.5
        b_cy = ty + total_h * 0.5
        tail_h = "l" if subj_x <= b_cx else "r"
        tail_v = "b" if subj_y >= (b_cy - total_h * 0.10) else "t"
        tail_dir = f"{tail_v}{tail_h}"

    _render_bubble_mov(
        output_mov=mov_path,
        total_w=total_w,
        total_h=total_h,
        bubble_box=(pad_x, pad_top, pad_x + bw, pad_top + bh),
        fps=fps,
        clip_duration=mov_dur,
        design=design,
        tail_dir=tail_dir,
        scene_ctx=scene_ctx,
        lines=lines,
        font_size=font_sz,
        raw_text=raw_bubble,
        visual_style=visual_style,
        assets_root=assets_root,
    )

    return {
        "beat_index": beat_index,
        "type": cutout.get("type", "dialogue_bubble"),
        "design": design,
        "position": pos,
        "tail_dir": tail_dir,
        "anim": "manim_bubble_pop",
        "is_animated_video": True,
        "bg_blur_mode": False,
        "png_path": str(mov_path),
        "dimensions": [total_w, total_h],
        "target_xy": [tx, ty],
        "x_expr": str(tx),
        "y_expr": str(ty),
        "enter_sec": round(enter_st, 3),
        "exit_sec": exit_end,
        "card_filter": f"setpts=PTS+{enter_st:.3f}/TB,format=rgba",
        "overlay_filter": f"overlay=x='{tx}':y='{ty}':enable='between(t,{enter_st:.3f},{exit_end:.3f})':eof_action=pass",
    }
