#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""Deepesh Studio Engine v4.0 -- EDIT.json + WORDS.tsv + images + audio -> master.mp4

    python core/engine/render.py check                 validate the edit (cues, slots, assets, text fit)
    python core/engine/render.py pacing                audit hook/body visual beat gaps & pre-cut holds
    python core/engine/render.py still 3.5 41 120      render single frames  -> _stills/*.png
    python core/engine/render.py sheet --every 8       contact sheet of the whole video -> _stills/sheet.jpg
    python core/engine/render.py qc                    overlay-landing QC contact sheet -> _stills/qc.jpg
    python core/engine/render.py preview               fast 960x540 draft -> preview.mp4
    python core/engine/render.py video                 full quality -> master.mp4
    options: --project DIR  --edit EDIT.json  --workers N  --from 30 --to 60 (partial)  --out FILE

Design rules this engine enforces:
  * every element sits in a layout SLOT (core/engine/layouts.py) or face-safe auto-placed zone
  * the caption band is reserved in every layout and captions render with real Devanagari shaping
  * true 2.5D/3D pinhole depth parallax & DoF (core/engine/depth25d.py) with Z-sandwiched typography
  * Tuk-Tuk Vox 1-image/2-image motion formulas, Finance 2x SS widgets, kinetic typography & V4 transitions
  * colour grade / vignette / grain run inside ffmpeg (C speed); mobile Anti-Offline shield & desktop pool
"""
from __future__ import annotations

import argparse
import gc
import inspect
import json
import math
import os
import re
import subprocess
import sys
import time
import zlib

HERE = os.path.dirname(os.path.realpath(__file__))
if HERE not in sys.path:
    sys.path.insert(0, HERE)

import numpy as np
from PIL import Image, ImageDraw, ImageFilter

import kit, layouts, styles
import collage
import depth25d
import mg_text_fx
import variety
import character
from timeline import Timeline

try:                      # living 3D perspective stage, volumetric atmosphere, 3D glass cards, laser reveal, anamorphic wipe
    import fx_cinema
except Exception:
    try:
        from . import fx_cinema
    except Exception:
        fx_cinema = None

try:                      # optional: `pip install opencv-python-headless` makes camera warps ~5x faster
    import cv2
except Exception:
    cv2 = None

TRANS_D = 0.45     # scene transition length (s)
ENTER_D = 0.55     # element entrance length (s)
EXIT_D = 0.28      # element exit length (s)
CENTER_LAYOUTS = layouts.CENTERED          # style files extend this set (CENTERED = {...})
CAM_FPS = float(os.environ.get("DEEPESH_CAM_FPS", "30"))   # true 30fps smooth cinema camera (zero 12fps stutter!)
OVERLAYS = {
    "string", "arrow", "loops", "camcorder_hud", "iris_spotlight",
    "pin", "vline", "rule", "fly", "particles", "light_rays", "cursor", "hand_oval",
}
Z_DEFAULT = {"block": -2, "bigtext": -1, "cross": 5}    # layers behind/above cut-outs unless item sets "z"
HEX = lambda v: tuple(int(v.lstrip("#")[j:j + 2], 16) for j in (0, 2, 4))

_IMG_EXTS = ("", ".png", ".PNG", ".jpg", ".JPG", ".jpeg", ".JPEG", ".webp", ".WEBP")
_DEPTH_SCENE_KEYS = (
    "depth25d", "depth_25d", "depth_parallax", "cinematic_25d", "parallax", "depth",
    "layers_dir", "hero_cutout", "depth_map",
    "diorama_3d", "diorama_layers", "diorama", "camera_3d", "depth_preset",
    "vox_mode", "stops", "mode", "look_preset",
)
_DEPTH_CAMERA_MODES = (
    "cinematic_25d", "depth_parallax", "diorama_3d", "diorama_pan", "camera_3d_track",
)
_LIGHT_PROC_BGS = {
    "vox_sky_white": (252, 251, 248),
    "editorial_cream": (247, 243, 235),
    "archival_linen": (234, 226, 211),
    "cinema_3d_light": (244, 240, 232),
    "notebook": (250, 247, 240),
    "white": (248, 247, 244),
    "crumple": (247, 246, 242),
    "kraft": (222, 196, 160),
}
_DARK_PROC_BGS = {
    "vox_sky_dark": (14, 18, 28),
    "finance_obsidian": (10, 14, 24),
    "finance_slate": (15, 23, 42),
    "cinema_3d_dark": (10, 14, 24),
    "blueprint": (16, 46, 78),
    "studio_glow": (18, 20, 28),
    "crt_grid": (12, 14, 34),
    "dark": (14, 15, 20),
    "night": (12, 14, 24),
}
_CINEMA_3D_BGS = ("cinema_3d_dark", "cinema_3d_light")


def _is_proc_bg_name(name):
    return (name in _CINEMA_3D_BGS) or kit.is_proc_bg(name)
_WIDGET_PREFER_FALLBACK = {
    "odometer": ["stamp", "label", "center", "right", "left", "title", "r2", "l2"],
    "bar_chart": ["center", "right", "left", "band", "main"],
    "bar_race": ["center", "right", "left", "band", "main"],
    "psychology_meter": ["right", "left", "center", "a", "b", "c", "main"],
    "balance_scale": ["center", "right", "left", "band", "main"],
}
_SIG_CACHE = {}


def _call_kit_widget(fn, aliases):
    """Signature-adaptive invocation for kit.py widgets so parameter-name variations never fail."""
    sig = _SIG_CACHE.get(fn)
    if sig is None:
        sig = _SIG_CACHE[fn] = inspect.signature(fn)
    kwargs = {}
    pos = []
    for pname, param in sig.parameters.items():
        if param.kind == inspect.Parameter.VAR_KEYWORD:
            continue
        if param.kind == inspect.Parameter.VAR_POSITIONAL:
            continue
        if pname in aliases:
            val = aliases[pname]
            if param.kind == inspect.Parameter.POSITIONAL_ONLY:
                pos.append(val)
            else:
                kwargs[pname] = val
        elif param.default is inspect.Parameter.empty:
            raise TypeError(f"missing required parameter {pname!r} for {fn.__name__}")
    return fn(*pos, **kwargs)


def _fallback_odometer(cur_val, look, S, w, h, prefix="", suffix="", decimals=0, label="", color=None):
    """2x-SS mechanical rolling-digit slot counter fallback if kit.odometer_counter is unavailable."""
    look = look or {}
    panel = tuple(look.get("panel", (18, 24, 38, 242)))
    dark = sum(panel[:3]) < 384
    ink = (248, 250, 252) if dark else (22, 24, 30)
    muted = (152, 164, 184) if dark else (92, 96, 108)
    acc = tuple((color or look.get("accent2") or look.get("accent") or (245, 183, 0))[:3])
    num_s = f"{cur_val:,.{int(decimals)}f}" if int(decimals) > 0 else f"{int(round(cur_val)):,}"
    full_s = f"{prefix}{num_s}{suffix}"
    K = 2
    S2 = S * K
    cell_h = max(44, int(min(h * 0.62, 112 * S) * K))
    cell_w = max(26, int(cell_h * 0.62))
    gap = max(4, int(6 * S2))
    pad_x, pad_y = int(22 * S2), int(18 * S2)
    chars = list(full_s)
    widths = [cell_w if ch.isdigit() else max(16, int(cell_w * 0.48)) for ch in chars]
    inner_w = sum(widths) + gap * max(0, len(chars) - 1)
    lbl_sp = None
    if label:
        lbl_sp = kit.trim(kit.text_block(str(label), "mono", max(14, int(22 * S2)), muted, max(120, inner_w), max_lines=1, upper=True, tracking=0.08)[0])
        inner_w = max(inner_w, lbl_sp.width)
    W2 = inner_w + pad_x * 2
    H2 = cell_h + pad_y * 2 + (lbl_sp.height + int(14 * S2) if lbl_sp else 0)
    im = Image.new("RGBA", (W2, H2), (0, 0, 0, 0))
    g = ImageDraw.Draw(im)
    g.rounded_rectangle([0, 0, W2 - 1, H2 - 1], int(18 * S2), fill=panel[:3] + (242,),
                        outline=(255, 255, 255, 44) if dark else (180, 174, 162, 170), width=max(2, int(2 * S2)))
    y0 = pad_y
    if lbl_sp:
        im.alpha_composite(lbl_sp, ((W2 - lbl_sp.width) // 2, y0))
        y0 += lbl_sp.height + int(14 * S2)
    f_dig = kit.font("display", max(18, int(cell_h * 0.72)), full_s)
    cx = (W2 - (sum(widths) + gap * max(0, len(chars) - 1))) // 2
    for ch, cw_c in zip(chars, widths):
        if ch.isdigit():
            slot_bg = (10, 14, 26, 255) if dark else (244, 240, 232, 255)
            g.rounded_rectangle([cx, y0, cx + cw_c, y0 + cell_h], int(10 * S2), fill=slot_bg,
                                outline=acc + (170,), width=max(2, int(1.8 * S2)))
            g.line([(cx + 2, y0 + cell_h // 2), (cx + cw_c - 2, y0 + cell_h // 2)],
                   fill=(0, 0, 0, 70) if dark else (0, 0, 0, 28), width=max(1, int(S2)))
            g.text((cx + cw_c // 2, y0 + cell_h // 2), ch, font=f_dig, fill=acc + (255,), anchor="mm")
        else:
            g.text((cx + cw_c // 2, y0 + cell_h // 2), ch, font=f_dig, fill=ink + (255,), anchor="mm")
        cx += cw_c + gap
    out = im.resize((max(16, W2 // K), max(16, H2 // K)), Image.LANCZOS)
    return kit.shadow(out, blur=int(14 * S), dy=int(6 * S), alpha=0.26)


def _fallback_bar_chart(rows, progress, look, S, w, h, title="", prefix="", suffix="", vmax=None, color=None):
    """2x-SS executive horizontal bar comparison card fallback if kit.bar_chart is unavailable."""
    look = look or {}
    panel = tuple(look.get("panel", (18, 24, 38, 242)))
    dark = sum(panel[:3]) < 384
    ink = (244, 246, 250) if dark else (22, 24, 30)
    muted = (152, 164, 184) if dark else (92, 96, 108)
    acc = tuple((color or look.get("accent") or (34, 197, 94))[:3])
    W, H = max(160, int(round(w))), max(120, int(round(h)))
    K = 2
    W2, H2 = W * K, H * K
    S2 = S * K
    im = Image.new("RGBA", (W2, H2), (0, 0, 0, 0))
    g = ImageDraw.Draw(im)
    g.rounded_rectangle([0, 0, W2 - 1, H2 - 1], int(18 * S2), fill=panel[:3] + (242,),
                        outline=(255, 255, 255, 42) if dark else (180, 174, 162, 170), width=max(2, int(2 * S2)))
    pad = int(26 * S2)
    y_cur = pad
    if title:
        t_sp = kit.trim(kit.text_block(str(title), "mono", max(14, int(22 * S2)), muted, W2 - pad * 2, max_lines=1, upper=True, tracking=0.08)[0])
        im.alpha_composite(t_sp, (pad, y_cur))
        y_cur += t_sp.height + int(18 * S2)
    if rows:
        mx = float(vmax or max((float(r["value"]) for r in rows), default=1.0) or 1.0)
        p = kit.ease_out_cubic(kit.clamp(progress))
        avail_h = max(40, H2 - y_cur - pad)
        row_h = avail_h / float(len(rows))
        bar_h = max(14, int(min(row_h * 0.42, 36 * S2)))
        lw_max = int((W2 - pad * 2) * 0.28)
        bar_x0 = pad + lw_max + int(14 * S2)
        bar_wmax = max(40, W2 - bar_x0 - pad - int(96 * S2))
        f_lbl = kit.font("body", max(13, int(min(22 * S2, row_h * 0.34))), "A")
        f_val = kit.font("mono", max(13, int(min(22 * S2, row_h * 0.34))), "0")
        for i, r in enumerate(rows):
            ry = y_cur + i * row_h + row_h * 0.5
            r_col = tuple(r["color"][:3]) if r.get("color") else acc
            cur_v = float(r["value"]) * p
            frac = kit.clamp(cur_v / max(1e-5, mx))
            g.text((bar_x0 - int(14 * S2), ry), str(r.get("label", ""))[:22], font=f_lbl, fill=ink + (245,), anchor="rm")
            g.rounded_rectangle([bar_x0, ry - bar_h / 2, bar_x0 + bar_wmax, ry + bar_h / 2],
                                bar_h // 3, fill=(255, 255, 255, 24) if dark else (30, 28, 24, 24))
            fw = max(bar_h // 2, int(bar_wmax * frac)) if frac > 0.01 else 0
            if fw > 0:
                g.rounded_rectangle([bar_x0, ry - bar_h / 2, bar_x0 + fw, ry + bar_h / 2], bar_h // 3, fill=r_col + (255,))
            v_str = f"{prefix}{cur_v:,.0f}{suffix}" if abs(cur_v) >= 10 else f"{prefix}{cur_v:.1f}{suffix}"
            g.text((bar_x0 + fw + int(12 * S2), ry), v_str, font=f_val, fill=ink + (245,), anchor="lm")
    return kit.shadow(im.resize((W, H), Image.LANCZOS), blur=int(14 * S), dy=int(6 * S), alpha=0.25)


def _fallback_psychology_meter(value, progress, look, S, size, title="FEAR & GREED", left_label="FEAR", right_label="GREED"):
    """2x-SS semicircular fear-vs-greed cognitive bias gauge fallback if kit.psychology_meter is unavailable."""
    look = look or {}
    panel = tuple(look.get("panel", (18, 24, 38, 242)))
    dark = sum(panel[:3]) < 384
    ink = (246, 248, 252) if dark else (22, 24, 30)
    muted = (152, 164, 184) if dark else (92, 96, 108)
    W = max(180, int(round(size * 1.25)))
    H = max(130, int(round(size * 0.88)))
    K = 2
    W2, H2 = W * K, H * K
    S2 = S * K
    im = Image.new("RGBA", (W2, H2), (0, 0, 0, 0))
    g = ImageDraw.Draw(im)
    g.rounded_rectangle([0, 0, W2 - 1, H2 - 1], int(18 * S2), fill=panel[:3] + (242,),
                        outline=(255, 255, 255, 42) if dark else (180, 174, 162, 170), width=max(2, int(2 * S2)))
    if title:
        t_sp = kit.trim(kit.text_block(str(title), "mono", max(13, int(20 * S2)), muted, W2 - int(36 * S2), max_lines=1, upper=True, tracking=0.08)[0])
        im.alpha_composite(t_sp, ((W2 - t_sp.width) // 2, int(18 * S2)))
    cx, cy = W2 * 0.5, H2 * 0.74
    R = min(W2 * 0.36, H2 * 0.46)
    lw = max(12, int(R * 0.22))
    segs = ((180, 225, (239, 68, 68)), (225, 270, (245, 158, 11)), (270, 315, (234, 179, 8)), (315, 360, (34, 197, 94)))
    box = [cx - R, cy - R, cx + R, cy + R]
    for a0, a1, col_s in segs:
        g.arc(box, a0, a1, fill=col_s + (240,), width=lw)
    p = kit.ease_out_back(kit.clamp(progress), 1.15)
    cur_v = kit.clamp(float(value), 0.0, 100.0) * p
    ang = math.radians(180.0 + cur_v * 1.8)
    nx, ny = cx + R * 0.80 * math.cos(ang), cy + R * 0.80 * math.sin(ang)
    g.line([(cx, cy), (nx, ny)], fill=ink + (255,), width=max(4, int(6 * S2)))
    pr = max(8, int(10 * S2))
    g.ellipse([cx - pr, cy - pr, cx + pr, cy + pr], fill=ink + (255,))
    f_sm = kit.font("mono", max(12, int(16 * S2)), "A")
    g.text((cx - R * 0.92, cy + int(22 * S2)), str(left_label).upper(), font=f_sm, fill=(239, 68, 68, 240), anchor="lm")
    g.text((cx + R * 0.92, cy + int(22 * S2)), str(right_label).upper(), font=f_sm, fill=(34, 197, 94, 240), anchor="rm")
    f_v = kit.font("display", max(18, int(34 * S2)), "0")
    g.text((cx, cy + int(24 * S2)), f"{int(round(cur_v))}", font=f_v, fill=ink + (255,), anchor="mm")
    return kit.shadow(im.resize((W, H), Image.LANCZOS), blur=int(14 * S), dy=int(6 * S), alpha=0.26)


def _fallback_balance_scale(left_label, right_label, left_val, right_val, progress, look, S, w, h, title="", left_color=None, right_color=None):
    """2x-SS animated fulcrum balance scale fallback if kit.balance_scale is unavailable."""
    look = look or {}
    panel = tuple(look.get("panel", (18, 24, 38, 242)))
    dark = sum(panel[:3]) < 384
    ink = (246, 248, 252) if dark else (22, 24, 30)
    muted = (152, 164, 184) if dark else (92, 96, 108)
    lc = tuple((left_color or (239, 68, 68))[:3])
    rc = tuple((right_color or look.get("accent") or (34, 197, 94))[:3])
    W, H = max(180, int(round(w))), max(140, int(round(h)))
    K = 2
    W2, H2 = W * K, H * K
    S2 = S * K
    im = Image.new("RGBA", (W2, H2), (0, 0, 0, 0))
    g = ImageDraw.Draw(im)
    g.rounded_rectangle([0, 0, W2 - 1, H2 - 1], int(18 * S2), fill=panel[:3] + (242,),
                        outline=(255, 255, 255, 42) if dark else (180, 174, 162, 170), width=max(2, int(2 * S2)))
    if title:
        t_sp = kit.trim(kit.text_block(str(title), "mono", max(13, int(20 * S2)), muted, W2 - int(36 * S2), max_lines=1, upper=True, tracking=0.08)[0])
        im.alpha_composite(t_sp, ((W2 - t_sp.width) // 2, int(18 * S2)))
    cx, base_y = W2 * 0.5, H2 * 0.84
    piv_y = H2 * 0.44
    # Fulcrum triangle + pillar
    tw_f = max(24, int(36 * S2))
    g.polygon([(cx, piv_y), (cx - tw_f, base_y), (cx + tw_f, base_y)], fill=muted + (190,))
    g.rectangle([cx - tw_f * 1.8, base_y - int(8 * S2), cx + tw_f * 1.8, base_y + int(4 * S2)], fill=ink + (220,))
    tot = max(1e-5, abs(float(left_val)) + abs(float(right_val)))
    raw_tilt = kit.clamp((float(right_val) - float(left_val)) / tot, -1.0, 1.0)
    ang = raw_tilt * 0.28 * kit.ease_out_back(kit.clamp(progress), 1.15)
    arm = W2 * 0.30
    lx, ly = cx - arm * math.cos(ang), piv_y - arm * math.sin(ang)
    rx, ry = cx + arm * math.cos(ang), piv_y + arm * math.sin(ang)
    g.line([(lx, ly), (rx, ry)], fill=ink + (255,), width=max(6, int(7 * S2)))
    g.ellipse([cx - int(10 * S2), piv_y - int(10 * S2), cx + int(10 * S2), piv_y + int(10 * S2)], fill=(245, 183, 0, 255))
    drop = H2 * 0.16
    pan_w = W2 * 0.17
    f_pan = kit.font("headline", max(13, int(19 * S2)), "A")
    for px_s, py_s, col_s, lbl_s in ((lx, ly, lc, left_label), (rx, ry, rc, right_label)):
        g.line([(px_s, py_s), (px_s - pan_w * 0.42, py_s + drop)], fill=muted + (210,), width=max(2, int(2.5 * S2)))
        g.line([(px_s, py_s), (px_s + pan_w * 0.42, py_s + drop)], fill=muted + (210,), width=max(2, int(2.5 * S2)))
        g.rounded_rectangle([px_s - pan_w * 0.52, py_s + drop - int(6 * S2), px_s + pan_w * 0.52, py_s + drop + int(22 * S2)],
                            int(10 * S2), fill=col_s + (248,))
        g.text((px_s, py_s + drop + int(8 * S2)), str(lbl_s)[:14], font=f_pan, fill=kit.readable_on(col_s) + (255,), anchor="mm")
    return kit.shadow(im.resize((W, H), Image.LANCZOS), blur=int(14 * S), dy=int(6 * S), alpha=0.26)
_KEEP_BOX_STYLES = (
    "pill", "marker", "strip", "note", "plate", "block", "ransom",
    "era_title", "float_name", "glass_card", "breaking_ticker", "cctv", "timestamp",
    "redact_bar", "torn", "glitch_rgb", "chrome_80s", "vhs_hud", "combo_pop",
    "comic_3d", "rpg", "rpg_box", "neon", "highlighter", "doodle_circle",
    "kraft_tape", "editorial_numeral", "pull_quote", "micro_label", "manifesto_stack",
    "glass_pill", "evidence_tag", "tape_label", "comic_burst", "pixel_hud",
)


def _valid_image_file(p):
    try:
        return os.path.isfile(p) and os.path.getsize(p) > 512
    except OSError:
        return False


def find_image(name):
    if not name or not isinstance(name, str):
        return None
    # Direct path check first if already qualified
    if os.path.isabs(name):
        for ext in _IMG_EXTS:
            cand = name + ext
            if _valid_image_file(cand):
                return cand
        return None
    for base in ("elements/cut", "elements/raw", "elements", "backgrounds", "."):
        for ext in _IMG_EXTS:
            p = os.path.join(base, name + ext)
            if _valid_image_file(p):
                return p
    # Case-insensitive fallback scan for case-sensitive filesystems (Linux/Android)
    low_stem = os.path.splitext(os.path.basename(name))[0].lower()
    low_name = os.path.basename(name).lower()
    sub = os.path.dirname(name)
    valid_exts = {".png", ".jpg", ".jpeg", ".webp"}
    for base in ("elements/cut", "elements/raw", "elements", "backgrounds", "."):
        dpath = os.path.join(base, sub) if sub else base
        if not os.path.isdir(dpath):
            continue
        try:
            for fn in os.listdir(dpath):
                fl = fn.lower()
                stem, ext = os.path.splitext(fl)
                if ext in valid_exts and (fl == low_name or stem == low_stem):
                    cand = os.path.join(dpath, fn)
                    if _valid_image_file(cand):
                        return cand
        except OSError:
            continue
    return None


def probe_duration(path):
    try:
        out = subprocess.run(
            ["ffprobe", "-v", "error", "-show_entries", "format=duration", "-of", "csv=p=0", path],
            capture_output=True, text=True,
        ).stdout.strip()
        return float(out)
    except Exception:
        return 0.0


def clean_caption_word(w):
    w = w.replace("।", "").replace("॥", "").strip()
    if w in ("—", "–", "-", "…", ","):
        return ""
    return w.rstrip(",.")


def _parse_clock_minutes(spec, default_min=540.0):
    """Parse '6:00', '11:59', [9, 45], or numeric hour into total minutes."""
    if spec is None:
        return float(default_min)
    if isinstance(spec, (int, float)):
        return float(spec) * 60.0
    if isinstance(spec, (list, tuple)) and len(spec) >= 2:
        return float(spec[0]) * 60.0 + float(spec[1])
    s = str(spec).strip()
    if ":" in s:
        parts = s.split(":")
        try:
            return float(parts[0]) * 60.0 + float(parts[1])
        except ValueError:
            return float(default_min)
    try:
        return float(s) * 60.0
    except ValueError:
        return float(default_min)


def _frame_medal(im, S, apply_bw=True):
    """Circular archival B&W portrait medallion with double concentric white rings + soft drop shadow."""
    im = im.convert("RGBA")
    side = min(im.width, im.height)
    x0 = (im.width - side) // 2
    y0 = (im.height - side) // 2
    sq = im.crop((x0, y0, x0 + side, y0 + side))
    if apply_bw:
        sq = collage.archival_bw(sq, contrast=1.22, grain=1.5)
    D = side
    K = 2
    D2 = D * K
    ring_pad = max(8, int(round(D * 0.065)))
    cw = D + ring_pad * 2
    cw2 = cw * K

    # 2x SS circular mask for portrait
    m2 = Image.new("L", (D2, D2), 0)
    ImageDraw.Draw(m2).ellipse([0, 0, D2 - 1, D2 - 1], fill=255)
    mask = m2.resize((D, D), Image.LANCZOS)
    sq_a = np.minimum(np.asarray(sq.getchannel("A")), np.asarray(mask))
    sq.putalpha(Image.fromarray(sq_a))

    # Double concentric crisp white rings at 2x SS
    rings2 = Image.new("RGBA", (cw2, cw2), (0, 0, 0, 0))
    g2 = ImageDraw.Draw(rings2)
    outer_w = max(4, int(round(3.8 * S * K)))
    inner_w = max(2, int(round(2.0 * S * K)))
    g2.ellipse([outer_w // 2, outer_w // 2, cw2 - 1 - outer_w // 2, cw2 - 1 - outer_w // 2],
               outline=(255, 254, 250, 248), width=outer_w)
    ins = int(round(ring_pad * 0.56 * K))
    if cw2 - 2 * ins > 12:
        g2.ellipse([ins, ins, cw2 - 1 - ins, cw2 - 1 - ins],
                   outline=(255, 254, 250, 220), width=inner_w)
    rings = rings2.resize((cw, cw), Image.LANCZOS)

    out = Image.new("RGBA", (cw, cw), (0, 0, 0, 0))
    out.alpha_composite(sq, (ring_pad, ring_pad))
    out.alpha_composite(rings, (0, 0))
    return kit.shadow(out, blur=int(14 * S), dy=int(6 * S), alpha=0.24)


def _normalize_item_dict(d):
    """Normalize V4.0 recipe/story_director item aliases cleanly into canonical engine item dicts."""
    if isinstance(d, dict) and "in" in d and "enter" not in d:
        d = dict(d, enter=d["in"])
    t = d.get("type")
    if t == "note":
        return dict(d, type="keyword", box="note")
    if t == "kraft_tape":
        out = dict(d, type="keyword", box="kraft_tape")
        if "angle" in d and "tilt" not in d:
            out["tilt"] = d["angle"]
        return out
    if t == "editorial_numeral":
        return dict(d, type="keyword", box="editorial_numeral")
    if t == "manifesto_stack":
        out = dict(d, type="title", box="manifesto_stack", enter=d.get("enter", "manifesto_stack"))
        if isinstance(d.get("lines"), list):
            out["_manifesto_lines"] = [str(x) for x in d["lines"] if str(x).strip()]
            out["text"] = "\n".join(out["_manifesto_lines"])
        return out
    if t == "color_wipe":
        cw_cfg = d.get("color_wipe")
        if not isinstance(cw_cfg, dict):
            cw_cfg = {
                "direction": d.get("direction", "left_to_right"),
                "dur": float(d.get("dur", 0.55)),
            }
            if d.get("wipe_at") is not None:
                cw_cfg["at"] = d["wipe_at"]
        out = dict(d, type="asset", color_wipe=cw_cfg)
        if not out.get("name") and out.get("src"):
            out["name"] = out["src"]
        return out
    if t == "state_swap":
        sw_cfg = d.get("swap") or d.get("state_swap")
        if not isinstance(sw_cfg, dict):
            sw_cfg = {
                "to": d.get("swap_to") or d.get("to_asset") or d.get("to"),
                "at": d.get("swap_at"),
            }
        out = dict(d, type="asset", swap=sw_cfg)
        if not out.get("name"):
            out["name"] = d.get("from_asset") or d.get("src") or ""
        return out
    if t == "photo_popout":
        po_cfg = d.get("popout")
        if not isinstance(po_cfg, dict):
            po_cfg = {
                "asset": d.get("cutout") or d.get("popout_asset") or d.get("name"),
                "at": d.get("popout_at"),
                "frame": d.get("frame", "vox_cutout"),
            }
        out = dict(d, type="photo", popout=po_cfg, frame=d.get("base_frame", "archival_photo"))
        return out
    if t == "assembly":
        parts = d.get("parts") or []
        if isinstance(parts, list) and parts:
            base_src = parts[0] if isinstance(parts[0], str) else parts[0].get("src", "")
            dirs = ("top", "right", "left", "bottom")
            children = []
            for idx, part in enumerate(parts[1:]):
                if isinstance(part, str):
                    children.append({"src": part, "from": dirs[idx % len(dirs)], "offset": [0.0, 0.0]})
                elif isinstance(part, dict):
                    children.append(dict(part))
            out = dict(d, type="asset", name=d.get("name") or base_src, assembly=children)
            return out
        return dict(d, type="asset")
    return d


# ====================================================================== items
class Item:
    def __init__(self, d, scene, eng):
        d = _normalize_item_dict(d)
        self.d, self.sc, self.e = d, scene, eng
        self.look = scene.get("look", eng.look)
        self.type = d.get("type", "")
        self.enter = d.get("enter")
        self.slot = None
        self.rect = None           # px rect of slot
        self.t_in = self.t_out = 0.0
        self.exit = False
        self.cache = {}
        self._t3d_cache = {}
        self.built = None
        self.bbox = None

    def col(self, spec, default="accent2"):
        """Colour from a name (accent/accent2/accent3/ink/muted/bg/white/black), '#rrggbb' or [r,g,b]."""
        spec = spec if spec is not None else default
        if isinstance(spec, (list, tuple)):
            return tuple(int(c) for c in spec[:3])
        if isinstance(spec, str) and spec.startswith("#"):
            return HEX(spec)
        named = {
            "white": (255, 255, 255), "black": (18, 18, 20), "red": (198, 40, 40), "crimson": (176, 28, 46),
            "orange": (239, 108, 0), "yellow": (250, 196, 30), "gold": (212, 160, 23), "green": (46, 125, 50),
            "blue": (30, 100, 200), "navy": (24, 44, 92), "purple": (106, 27, 154), "pink": (216, 27, 96),
            "grey": (120, 120, 124), "gray": (120, 120, 124), "brown": (109, 76, 65),
        }
        return named.get(spec) or tuple(self.look.get(spec, self.look[default]))[:3]

    def _rich_accent(self, ink):
        """High-contrast accent colour for rich *words* and counters (WCAG contrast on light paper)."""
        if sum(ink[:3]) < 384:
            c = tuple(self.look.get("accent", (198, 40, 40))[:3])
            luma = 0.299 * c[0] + 0.587 * c[1] + 0.114 * c[2]
            if luma > 155:
                c = tuple(max(0, int(v * 0.65)) for v in c)
            return c
        return tuple(self.look.get("accent2", (245, 183, 0))[:3])

    def z(self):
        zv = self.d.get("z")
        if zv is None:
            return int(Z_DEFAULT.get(self.type, 0))
        try:
            return int(zv)
        except (TypeError, ValueError):
            return int(Z_DEFAULT.get(self.type, 0))

    def _apply_laser_reveal(self, sp, t, t_start=None, dur=0.72, cache_tag="las"):
        """Reveal any RGBA sprite cleanly through a precision horizontal cinema laser line.
        Maintains constant padded canvas size through settle (p=1.0) so zero 1px jump ever occurs."""
        t0 = self.t_in if t_start is None else t_start
        dt = t - t0
        p = kit.clamp(dt / max(0.05, dur))
        if fx_cinema is not None:
            if self.d.get("laser_color"):
                acc = self.col(self.d["laser_color"])
            elif self.d.get("color"):
                acc = self.col(self.d["color"])
            else:
                acc = tuple(self.look.get("accent2") or self.look.get("accent") or (212, 175, 55))[:3]
            if p >= 0.999:
                ck = (cache_tag, "done", sp.size, acc)
                if not self.e.NO_CACHE and ck in self.cache:
                    return self.cache[ck]
                out = fx_cinema.laser_line_mask_reveal(sp, 1.0, accent=acc, S=self.e.S)
                if not self.e.NO_CACHE:
                    self.cache[ck] = out
                return out
            return fx_cinema.laser_line_mask_reveal(sp, p, accent=acc, S=self.e.S)
        if dt <= 0.0:
            return Image.new("RGBA", sp.size, (0, 0, 0, 0))
        if p >= 0.999:
            return sp
        return kit.feathered_wipe(sp, kit.ease_out_cubic(p), feather_px=max(6, int(18 * self.e.S)))

    def _apply_tilt_3d(self, sp, t, base_ck=None):
        """Apply 3D perspective card tilt + specular glass sheen + mirror floor reflection + rim glow."""
        cfg = self.d.get("tilt_3d")
        if not cfg or fx_cinema is None:
            return sp
        if isinstance(cfg, bool):
            yaw, pitch, enter_yaw = -10.0, 2.0, -22.0
            use_sheen, reflection, rim_spec = True, 0.22, True
        elif isinstance(cfg, (int, float)):
            yaw = float(cfg)
            pitch, enter_yaw = 2.0, yaw * 2.2
            use_sheen, reflection, rim_spec = True, 0.0, True
        elif isinstance(cfg, dict):
            yaw = float(cfg.get("yaw", -12.0))
            pitch = float(cfg.get("pitch", 2.0))
            enter_yaw = float(cfg.get("enter_yaw", yaw * 2.2))
            use_sheen = bool(cfg.get("sheen", True))
            reflection = float(cfg.get("reflection", 0.0))
            rim_spec = cfg.get("rim_glow", True)
        else:
            return sp

        age = max(0.0, t - self.t_in)
        settled = age >= 2.2
        q_frame = -1 if settled else int(round(age * 24.0))
        q_age = 2.2 if settled else (q_frame / 24.0)
        ck = (base_ck, q_frame)
        if not self.e.NO_CACHE and ck in self._t3d_cache:
            return self._t3d_cache[ck]

        p_yaw = kit.ease_out_cubic(kit.clamp(q_age / 0.65))
        cur_yaw = enter_yaw + (yaw - enter_yaw) * p_yaw
        if not use_sheen or settled or q_age < 0.35:
            sheen_t = None
        else:
            sheen_t = kit.clamp((q_age - 0.35) / 1.8, 0.0, 1.0)

        if rim_spec is False or rim_spec is None:
            rim_glow = None
        elif rim_spec is True:
            if self.d.get("color"):
                rim_glow = self.col(self.d["color"])
            else:
                rim_glow = tuple(self.look.get("accent", (212, 175, 55)))[:3]
        else:
            rim_glow = self.col(rim_spec)

        out = fx_cinema.perspective_card_3d(
            sp.convert("RGBA"),
            yaw_deg=cur_yaw,
            pitch_deg=pitch,
            sheen_t=sheen_t,
            reflection=reflection,
            rim_glow=rim_glow,
            S=self.e.S,
        )
        if not self.e.NO_CACHE:
            if settled:
                self._t3d_cache = {ck: out}
            else:
                if len(self._t3d_cache) > 16:
                    self._t3d_cache.clear()
                self._t3d_cache[ck] = out
        return out

    def _postprocess_widget(self, sp, t, b, base_ck, op):
        """Apply optional laser_reveal + tilt_3d + opacity to any widget sprite."""
        if b.get("enter") == "laser_reveal":
            sp = self._apply_laser_reveal(sp, t)
        if self.d.get("tilt_3d"):
            sp = self._apply_tilt_3d(sp, t, base_ck=base_ck)
        return kit.with_alpha(sp, op)

    def jitter(self, t):
        """Subtle sub-pixel organic micro-variation (never an aggressive shaking loop)."""
        if not self.look.get("jitter") or self.type not in ("asset", "photo"):
            return 0.0, 0.0
        r = collage.rng_for(self.slot, int(t * 4))
        amp = 0.4 * self.e.S
        return (r.random() - 0.5) * amp, (r.random() - 0.5) * amp

    # ---------------------------------------------------------------- build (once per worker)
    def build(self):
        if self.built is not None:
            return self.built
        e, look = self.e, self.look
        S = e.S * (1.22 if e.aspect == "9:16" else 1.0)   # vertical video is watched on phones: bigger type
        x, y, w, h = self.rect or (0, 0, e.W, e.H)
        ink = e.ink(self.sc, t=self.t_in)
        rich_acc = self._rich_accent(ink)
        d, t = self.d, self.type
        align = "center" if (self.sc["layout"] in CENTER_LAYOUTS or e.aspect == "9:16") else "left"
        on_image = self.sc["bg_is_image"]
        b = {"anchor": "center", "align": align}
        if t == "kicker":
            k_design = d.get("design") or d.get("_kv", "bar")
            if k_design not in kit.KICKER_VARIANTS:
                e.warnings.append(f"kicker design {k_design!r} unknown (use {', '.join(kit.KICKER_VARIANTS)}) -> 'bar'")
                k_design = "bar"
            size = float(d.get("size", look.get("kicker_size", 46))) * S
            sp = kit.kicker(d["text"], k_design, look, size, w, on_image=on_image,
                            S=S, index=d.get("number", d.get("_kidx")))
            if sp.width > w:
                sp = kit.fit_into(sp, w, sp.height * w / sp.width)
            b.update(sprite=sp, anchor="left" if align == "left" else "center",
                     enter=d.get("enter", "wipe" if k_design in ("chip", "rule") else "type"))
        elif t in ("title", "quote") and (
            d.get("box") == "manifesto_stack"
            or d.get("enter") == "manifesto_stack"
            or d.get("anim") == "manifesto_stack"
        ):
            self._build_manifesto(b, w, h, S, ink, align)
        elif t in ("title", "quote") and (d.get("box") or (look.get("title_box") if t == "title" else None)) == "strip":
            sp = kit.strip_title(d["text"], d.get("sub"), look, 74 * S, w, S, ink=ink)
            if sp.width > w or sp.height > h:
                sp = kit.fit_into(sp, w, h)
            b.update(sprite=sp, anchor="left" if align == "left" else "center", enter=d.get("enter", "wipe"))
        elif t in ("title", "quote"):
            k_mode = d.get("anim") or d.get("enter")
            role = d.get("font") or ("serif" if t == "quote" and look.get("paper") else look["title_font"])
            size = (100 if t == "title" else 110) * S
            max_lines = d.get("lines", 2 if t == "title" else 3)
            if k_mode == "word_pop":
                self._build_word_pop(b, w, h, S, role, size, max_lines, ink, rich_acc, on_image, align)
            elif k_mode == "char_reveal":
                self._build_char_reveal(b, w, h, S, role, size, max_lines, ink, rich_acc, on_image, align)
            else:
                while True:
                    s, lines, f, sp_ = kit.fit_text(d["text"], role, size, w, max_lines)
                    rows = []
                    for ln in lines:
                        row_txt = kit.serialize(ln)
                        bright_img_title = bool(on_image and sum(tuple(ink)[:3]) < 384)
                        im, inf = kit.text_block(
                            row_txt, role, s, ink, w * 1.2, max_lines=1, accent=rich_acc,
                            alt=look.get("accent3"), hl=look["accent2"], deco=look["accent"],
                            shadow=0 if bright_img_title else (int(7 * S) if on_image else 0),
                            stroke=max(3, int(round(5.5 * S))) if bright_img_title else 0,
                            stroke_color=(252, 249, 242) if bright_img_title else (0, 0, 0),
                            align=align,
                            underline_style=d.get("underline_style") or look.get("underline_style", "squiggle"),
                        )
                        if d.get("fill") == "gradient":
                            im = kit.gradient_fill(im, d.get("from", look["accent2"]), d.get("to", look["accent"]))
                        elif d.get("fill") == "print":
                            im = collage.print_texture(im, seed=d["text"])
                        if d.get("material"):
                            im = mg_text_fx.apply_sculpted_material(im, d["material"], preserve_colored=True,
                                                                    lip_px=max(1, int(2 * S)) if s >= 70 * S else 0)
                        if d.get("glow"):
                            g_col = self.col(d["glow_color"]) if d.get("glow_color") else None
                            im = mg_text_fx.apply_deep_glow(im, color=g_col, intensity=float(d["glow"]), S=S)
                        rows.append(im)
                        b["pad"] = inf["pad"]
                    total = sum(r.height for r in rows) * 0.86
                    if total <= h * 1.08 or size < 30 * S:
                        break
                    size *= 0.9
                if d.get("sub"):
                    b["sub"] = kit.trim(kit.text_block(
                        d["sub"], "serif_reg" if look.get("paper") else "body", 38 * S,
                        look["muted"] if not on_image else (210, 206, 198), w,
                        max_lines=2, align=align,
                    )[0])
                if k_mode == "blur_reveal":
                    ent_mode = "blur_reveal"
                elif k_mode == "laser_reveal":
                    ent_mode = "laser_reveal"
                    # Pre-composite all rows onto ONE tight headline sprite so one sleek laser baseline reveals the full title
                    if rows:
                        row_w = max(r.width for r in rows)
                        tot_h = int(math.ceil(sum(r.height for r in rows[:-1]) * 0.86 + rows[-1].height))
                        comp_las = Image.new("RGBA", (max(2, row_w), max(2, tot_h)), (0, 0, 0, 0))
                        yc = 0.0
                        for r_im in rows:
                            rx = 0 if align == "left" else (row_w - r_im.width) // 2
                            comp_las.alpha_composite(r_im, (int(rx), int(round(yc))))
                            yc += r_im.height * 0.86
                        b["laser_sprite"] = kit.trim(comp_las)
                else:
                    ent_mode = "mask"
                b.update(rows=rows, anchor="left" if align == "left" else "center", enter=ent_mode)
        elif t == "bigtext":     # giant numeral / word BEHIND the cut-outs (auto-fit inside 5% L/R margins)
            role = d.get("font") or look.get("big_font", "serif")
            col_big = self.col(d.get("color"), "accent2")
            # Enforce strict 5% left & right editorial breathing margins: width never exceeds int(0.90 * W)
            max_w_canvas = float(int(0.90 * e.W))
            max_w_safe = min(float(w), max_w_canvas)
            slot_cx = x + w * 0.5
            margin_w = 2.0 * min(max(0.0, slot_cx - 0.05 * e.W), max(0.0, 0.95 * e.W - slot_cx))
            if margin_w >= 0.35 * e.W:
                max_w_safe = min(max_w_safe, float(int(margin_w)))
            # Reserve zoom headroom when Z-sandwiched inside a zooming diorama_3d stage
            depth_st = self.sc.get("_depth")
            if depth_st is not None and getattr(depth_st, "_diorama_active", False):
                stops_d = getattr(depth_st, "_diorama_stops", None) or []
                max_cam_z = max((float(st.get("z", 1.0)) for st in stops_d), default=1.0)
                if max_cam_z > 1.005:
                    item_z = max(0.05, float(getattr(depth_st, "_diorama_landmark_z", 0.68)) - 0.05)
                    zoom_peak = kit.clamp(
                        1.0 + (max_cam_z - 1.0) * (0.25 + 0.75 * kit.clamp(item_z, 0.0, 1.85)),
                        1.0,
                        1.24,
                    )
                    max_w_safe = min(max_w_safe, float(int(max_w_canvas / zoom_peak)))
            if d.get("scale") is not None:
                try:
                    sc_big = kit.clamp(float(d["scale"]), 0.25, 1.0)
                    max_w_safe = min(max_w_safe, float(int(max_w_canvas * sc_big)))
                except (TypeError, ValueError):
                    pass
            max_w_safe = max(16.0, float(int(max_w_safe)))
            base_sz = float(d["size"]) * S if d.get("size") else min(h * 1.5, 1300 * S)
            # Auto-scale font size down cleanly whenever measured width exceeds max_w_safe (<= 0.90 * W)
            font_sz = base_sz
            im = None
            for _ in range(4):
                im_try, _ = kit.text_block(
                    d["text"], role, font_sz, col_big,
                    max(max_w_safe * 4.0, float(e.W) * 4.0), max_lines=1, align="center",
                )
                im = kit.trim(im_try)
                if im.width <= int(max_w_safe) or font_sz <= 18.0 * S:
                    break
                scale_down = (max_w_safe / float(max(1, im.width))) * 0.985
                font_sz = max(18.0 * S, font_sz * scale_down)
            if im.width > int(max_w_safe) or im.height > int(h):
                im = kit.fit_into(im, max_w_safe, h)
            elif not d.get("size") and im.width < int(max_w_safe) and im.height < int(h):
                im = kit.fit_into(im, max_w_safe, h)
            if d.get("fill", "print") == "print":
                im = collage.print_texture(im, seed=d["text"], speck=0.05, mottle=0.16)
            b.update(sprite=im, anchor="center", enter=d.get("enter", "grow"))
        elif t == "block":       # solid colour block / circle / cone / stripe
            shape = d.get("shape", "rect")
            if shape in ("circle", "ring"):
                bw = bh = int(min(w, h) * d.get("scale", 1.0))
            else:
                bw, bh = int(w * d.get("scale", 1.0)), int(h * d.get("scale", 1.0))
            b.update(sprite=collage.block(shape, bw, bh, self.col(d.get("color"), "accent2"), seed=d.get("color", "c"),
                                          glitch=bool(d.get("glitch")), S=S),
                     anchor="center", enter=d.get("enter", "wipe"))
        elif t == "badge":       # tiny UI chip
            side = max(24, int(min(w, h) * d.get("scale", 0.85)))
            sp = collage.badge(d.get("icon", "dot"), side, self.col(d.get("color"), "accent3"),
                               self.col(d.get("fg"), "white"), d.get("shape", "circle"))
            b.update(sprite=kit.shadow(sp, blur=int(6 * S), dy=int(4 * S), alpha=0.28), anchor="center",
                     enter=d.get("enter", "pop"))
        elif t == "ransom":      # ransom-note letter tiles
            sp = kit.text_box(d["text"], "ransom", look, 54 * S, w, S, variant=int(d.get("seed", 1)))
            b.update(sprite=kit.fit_into(sp, w, h) if sp.width > w or sp.height > h else sp,
                     anchor="left" if align == "left" else "center", enter=d.get("enter", "pop"))
        elif t == "chart":
            self._build_chart(b, w, h, S, ink)
        elif t == "keyword":
            style_ = d.get("box") or d.get("_auto_box", "pill")
            if style_ == "manifesto_stack":
                self._build_manifesto(b, w, h, S, ink, "left" if align == "left" else "center")
            elif style_ == "kraft_tape":
                tilt = float(d.get("tilt", (-1.4, 1.1, -0.8, 1.5)[d.get("_variant", 0) % 4]))
                seed_kt = d.get("_variant", 0) + 1
                sp_blank = collage.kraft_tape_strip(d["text"], 46 * S, w, S, tilt=tilt, reveal_text=0.0, seed=seed_kt)
                sp_full = collage.kraft_tape_strip(d["text"], 46 * S, w, S, tilt=tilt, reveal_text=1.0, seed=seed_kt)
                if sp_full.width > w or sp_full.height > h:
                    scale_kt = min(w / max(1, sp_full.width), h / max(1, sp_full.height))
                    sp_blank = kit.fit_into(sp_blank, sp_blank.width * scale_kt, sp_blank.height * scale_kt)
                    sp_full = kit.fit_into(sp_full, w, h)
                b.update(sprite=sp_full, kraft_blank=sp_blank, kraft_meta=(d["text"], 46 * S, w, S, tilt, seed_kt),
                         anchor="left" if align == "left" else "center", enter="kraft_2stage")
            elif style_ in ("doodle_circle", "highlighter"):
                lk_kw = dict(look, accent=self.col(d["color"])) if d.get("color") else look
                sp = kit.text_box(d["text"], style_, lk_kw, 46 * S, w, S, ink=ink, variant=d.get("_variant", 0))
                if sp.width > w or sp.height > h:
                    sp = kit.fit_into(sp, w, h)
                b.update(
                    sprite=sp,
                    live_box_kind=style_,
                    live_box_meta=(d["text"], 46 * S, lk_kw, w, h, S, d.get("_variant", 0)),
                    anchor="left" if align == "left" else "center",
                    enter=d.get("enter", "pop"),
                )
            else:
                lk_kw = dict(look, accent=self.col(d["color"])) if d.get("color") else look
                sp = kit.text_box(d["text"], style_, lk_kw, 46 * S, w, S, ink=ink, variant=d.get("_variant", 0))
                if d.get("sub") and style_ == "editorial_numeral":
                    sub_sp = kit.trim(kit.text_block(d["sub"], "mono", 24 * S, lk_kw.get("muted", ink), w, max_lines=1, align="center")[0])
                    gap = int(10 * S)
                    comp = Image.new("RGBA", (max(sp.width, sub_sp.width), sp.height + gap + sub_sp.height), (0, 0, 0, 0))
                    comp.alpha_composite(sp, ((comp.width - sp.width) // 2, 0))
                    comp.alpha_composite(sub_sp, ((comp.width - sub_sp.width) // 2, sp.height + gap))
                    sp = comp
                if min(w / max(1, sp.width), h / max(1, sp.height)) < 0.75 and style_ not in _KEEP_BOX_STYLES and not d.get("box"):
                    sp = kit.text_box(d["text"], "marker" if style_ != "label" else "pill", lk_kw, 46 * S, w, S, ink=ink)
                if d.get("material"):
                    sp = mg_text_fx.apply_sculpted_material(sp, d["material"], preserve_colored=True, lip_px=max(1, int(2 * S)))
                if d.get("glow"):
                    g_col = self.col(d["glow_color"]) if d.get("glow_color") else None
                    sp = mg_text_fx.apply_deep_glow(sp, color=g_col, intensity=float(d["glow"]), S=S)
                if sp.width > w or sp.height > h:
                    sp = kit.fit_into(sp, w, h)
                b.update(sprite=sp, anchor="left" if align == "left" else "center", enter=d.get("enter", "wipe"))
        elif t == "stamp":
            fam = d.get("_family") or d.get("design") or "rubber"
            lk = dict(look, stamp_color=self.col(d["color"]) if d.get("color") else look["stamp_color"])
            sp, ent = kit.emphasis(fam, d["text"], lk, min(h * 0.92, 180 * S), w, S,
                                   seed=zlib.crc32(f"{d['text']}{self.sc['i']}".encode()),
                                   sub=d.get("sub"), on_image=on_image, ink=ink)
            if sp.width > w or sp.height > h:
                sp = kit.fit_into(sp, w, h)
            b.update(sprite=sp, enter=d.get("enter", ent))
        elif t == "lower_third":
            name, _ = kit.text_block(d["text"], "headline", 44 * S, ink, w, max_lines=1)
            role_ = kit.text_block(d.get("sub", ""), "body", 28 * S, look["muted"], w, max_lines=1)[0] if d.get("sub") else None
            hh = name.height + (role_.height if role_ else 0) - int(10 * S)
            sp = kit.Image.new("RGBA", (int(max(name.width, role_.width if role_ else 0) + 22 * S), max(8, hh)), (0, 0, 0, 0))
            sp.alpha_composite(kit.rounded(int(8 * S), max(6, hh - int(16 * S)), int(3 * S), tuple(look["accent"]) + (255,)), (0, int(8 * S)))
            sp.alpha_composite(name, (int(14 * S), 0))
            if role_:
                sp.alpha_composite(role_, (int(14 * S), name.height - int(18 * S)))
            b.update(sprite=kit.fit_into(sp, w, h) if sp.width > w else sp, anchor="left", enter="wipe")
        elif t in ("counter", "odometer"):
            b.update(anchor="left" if align == "left" else "center", enter=d.get("enter", "fade"))
        elif t in ("asset", "photo"):
            b.update(self._build_visual(w, h))
        elif t == "callout":
            sp = kit.pill(d["text"], "headline", 38 * S, look["ink"], tuple(look["panel"][:3]) + (235,), w, radius=int(10 * S))
            b.update(sprite=kit.fit_into(sp, w, h) if sp.width > w else sp, enter="pop")
        elif t == "list":
            rows = []
            for it in d["items"]:
                txt, _ = kit.text_block(it["text"], "body", 40 * S, ink, w - 60 * S, max_lines=2)
                row = kit.Image.new("RGBA", (int(txt.width + 56 * S), txt.height), (0, 0, 0, 0))
                dot = kit.rounded(int(20 * S), int(20 * S), int(5 * S), tuple(look["accent"]) + (255,))
                row.alpha_composite(dot, (int(6 * S), (txt.height - dot.height) // 2))
                row.alpha_composite(txt, (int(40 * S), 0))
                rows.append(row)
            b.update(rows=rows, anchor="left", enter="rise")
        elif t == "redact":
            sp, _ = kit.text_block(d["text"], "headline", 52 * S, ink, w, max_lines=1, shadow=int(5 * S) if on_image else 0)
            b.update(sprite=sp, anchor="left" if align == "left" else "center", enter="fade")
        elif t == "timeline":
            b.update(anchor="left", enter="none")
        elif t in ("bento_card", "stat_card"):
            lk_b = dict(look, accent=self.col(d["color"]), accent2=self.col(d["color"])) if d.get("color") else look
            sp = kit.bento_card(d.get("title", d.get("kicker", "")), d.get("value", d.get("text", "100%")),
                                d.get("delta"), d.get("progress"), d.get("sub", ""), lk_b, S, w)
            b.update(sprite=kit.fit_into(sp, w, h) if sp.width > w or sp.height > h else sp,
                     anchor="center", enter=d.get("enter", "rise"))
        elif t in ("speech_bubble", "thought_bubble"):
            sp = kit.speech_bubble(d["text"], d.get("tail", "bottom_left"), look, S, w,
                                   thought=(t == "thought_bubble" or bool(d.get("thought"))))
            b.update(sprite=kit.fit_into(sp, w, h) if sp.width > w or sp.height > h else sp,
                     anchor="center", enter=d.get("enter", "pop"))
        elif t == "highlight_sweep":
            sp = kit.highlight_sweep_sprite(d["text"], 1.0, look, S, w)
            b.update(sprite=kit.fit_into(sp, w, h) if sp.width > w or sp.height > h else sp,
                     anchor="center", enter=d.get("enter", "rise"))
        elif t in ("hp_bar", "metric_bar"):
            b.update(anchor="center", enter=d.get("enter", "pop"))
        elif t == "spline_chart":
            b.update(anchor="center", enter=d.get("enter", "fade"))
        elif t in ("bar_chart", "bar_race"):
            b.update(anchor="center", enter=d.get("enter", "rise"))
        elif t == "psychology_meter":
            b.update(anchor="center", enter=d.get("enter", "pop"))
        elif t == "balance_scale":
            b.update(anchor="center", enter=d.get("enter", "pop"))
        elif t == "kpi_ring":
            b.update(anchor="center", enter=d.get("enter", "pop"))
        elif t == "calc_card":
            b.update(anchor="center", enter=d.get("enter", "rise"))
        elif t in ("clock", "clocks"):
            b.update(anchor="center", enter=d.get("enter", "pop"))
        elif t == "pie":
            b.update(anchor="center", enter=d.get("enter", "pop"))
        elif t == "cross":
            b.update(anchor="center", enter="none")
        elif t == "comic_burst":
            lk_cb = dict(look, accent=self.col(d["color"])) if d.get("color") else look
            sz_cb = float(d.get("size", 58)) * S
            sp = kit.comic_burst_sprite(d.get("text", "BOOM!"), lk_cb, sz_cb, e.S)
            if sp.width > w or sp.height > h:
                sp = kit.fit_into(sp, w, h)
            b.update(sprite=sp, anchor="center", enter=d.get("enter", "punch_zoom"))
        elif t == "tiles":
            self._build_tiles(b, w, h, S)
        elif t in OVERLAYS:
            b.update(anchor="center", enter="none")
        else:
            e.warnings.append(f"scene {self.sc['id']}: unknown item type {t!r} ignored")
        self.enter = b.get("enter", self.d.get("enter"))
        self.built = b
        return b

    def _build_manifesto(self, b, w, h, S, ink, align):
        """Giant left-aligned stacked manifesto words revealing line-by-line + crimson underline."""
        d, look = self.d, self.look
        if d.get("_manifesto_lines"):
            chunks = list(d["_manifesto_lines"])
        elif "\n" in str(d.get("text", "")):
            chunks = [ln.strip() for ln in str(d["text"]).split("\n") if ln.strip()]
        else:
            words = str(d.get("text", "")).split()
            if len(words) >= 5:
                step = max(1, (len(words) + 2) // 3)
                chunks = [" ".join(words[i:i + step]) for i in range(0, len(words), step)][:4]
            elif len(words) >= 3:
                mid = len(words) // 2
                chunks = [" ".join(words[:mid]), " ".join(words[mid:])]
            else:
                chunks = words or [str(d.get("text", ""))]
        role = d.get("font") or ("display" if "display" in styles.FONT_FILES else "extrabold")
        ul_col = self.col(d.get("accent_color") or d.get("color"), "accent")
        last_col = ul_col if sum(ink[:3]) < 384 or d.get("accent_color") else self._rich_accent(ink)
        size = float(d.get("size", 96)) * S
        while True:
            rows = []
            for idx, ch in enumerate(chunks):
                col_c = last_col if (len(chunks) > 1 and idx == len(chunks) - 1) else ink
                sp_c, _ = kit.text_block(ch, role, size, col_c, w, max_lines=1, upper=True, tracking=0.03)
                rows.append(kit.trim(sp_c))
            gap_y = max(4, int(round(size * 0.14)))
            tot_h = sum(r.height for r in rows) + gap_y * max(0, len(rows) - 1)
            max_rw = max((r.width for r in rows), default=1)
            if (tot_h <= h * 0.92 and max_rw <= w * 0.98) or size <= 24 * S:
                break
            size *= 0.88
        b.update(
            manifesto_rows=rows, manifesto_gap=gap_y,
            manifesto_underline=bool(d.get("underline", True)),
            manifesto_ul_col=ul_col,
            anchor="left" if align == "left" else "center",
            enter="manifesto_stack",
        )

    def _build_word_pop(self, b, w, h, S, role, size, max_lines, ink, rich_acc, on_image, align):
        d, look = self.d, self.look
        while True:
            s, lines, f, sp_ = kit.fit_text(d["text"], role, size, w, max_lines)
            word_lines = []
            line_hs = []
            for ln in lines:
                toks = []
                x_cur = 0.0
                lh = 1
                for idx_w, (w_txt, mark, ww) in enumerate(ln):
                    tok_str = kit.serialize([(w_txt, mark, ww)])
                    im, inf = kit.text_block(
                        tok_str, role, s, ink, w * 1.2, max_lines=1, accent=rich_acc,
                        alt=look.get("accent3"), hl=look["accent2"], deco=look["accent"],
                        shadow=int(7 * S) if on_image else 0, align="left",
                    )
                    toks.append((im, x_cur, inf["pad"]))
                    lh = max(lh, im.height)
                    x_cur += ww + sp_
                line_w = max(1.0, x_cur - sp_) if toks else 1.0
                word_lines.append((toks, line_w, lh))
                line_hs.append(lh)
            total = sum(line_hs) * 0.86
            if total <= h * 1.08 or size < 30 * S:
                break
            size *= 0.9
        b.update(word_lines=word_lines, anchor="left" if align == "left" else "center", enter="word_pop")

    def _build_char_reveal(self, b, w, h, S, role, size, max_lines, ink, rich_acc, on_image, align):
        d, look = self.d, self.look
        while True:
            s, lines, f, sp_ = kit.fit_text(d["text"], role, size, w, max_lines)
            char_lines = []
            line_hs = []
            for ln in lines:
                units = []
                x_cur = 0.0
                lh = 1
                for w_txt, mark, ww in ln:
                    if kit.DEV.search(w_txt):
                        # Devanagari: keep whole word intact (NEVER split conjuncts/matras)
                        tok_str = kit.serialize([(w_txt, mark, ww)])
                        im, inf = kit.text_block(
                            tok_str, role, s, ink, w * 1.2, max_lines=1, accent=rich_acc,
                            alt=look.get("accent3"), hl=look["accent2"], deco=look["accent"],
                            shadow=int(7 * S) if on_image else 0, align="left",
                        )
                        units.append((im, x_cur, inf["pad"]))
                        lh = max(lh, im.height)
                        x_cur += ww + sp_
                    else:
                        for ch in w_txt:
                            cw_ch = max(4.0, f.getlength(ch))
                            tok_str = kit.serialize([(ch, mark, cw_ch)])
                            im, inf = kit.text_block(
                                tok_str, role, s, ink, w * 1.2, max_lines=1, accent=rich_acc,
                                alt=look.get("accent3"), hl=look["accent2"], deco=look["accent"],
                                shadow=int(7 * S) if on_image else 0, align="left",
                            )
                            units.append((im, x_cur, inf["pad"]))
                            lh = max(lh, im.height)
                            x_cur += cw_ch
                        x_cur += sp_
                line_w = max(1.0, x_cur - sp_) if units else 1.0
                char_lines.append((units, line_w, lh))
                line_hs.append(lh)
            total = sum(line_hs) * 0.86
            if total <= h * 1.08 or size < 30 * S:
                break
            size *= 0.9
        b.update(char_lines=char_lines, anchor="left" if align == "left" else "center", enter="char_reveal")

    def _build_tiles(self, b, w, h, S):
        d = self.d
        N = max(1, int(d.get("count", d.get("n", 12))))
        cols = int(d.get("cols", 0))
        if cols <= 0:
            cols = max(1, int(round(math.sqrt(N * (w / max(1.0, float(h)))))))
        rows = max(1, int(math.ceil(N / float(cols))))
        gap = max(4.0, min(w, h) * 0.025)
        cw = (w - gap * (cols - 1)) / max(1, cols)
        ch = (h - gap * (rows - 1)) / max(1, rows)
        cell = max(14.0, min(cw, ch))
        src = d.get("asset") or d.get("src") or d.get("name")
        p = find_image(src) if src else None
        if p:
            raw = kit.trim(Image.open(p).convert("RGBA"))
            tile_sp = kit.fit_into(raw, cell * 0.92, cell * 0.92, pixel=bool(self.look.get("pixel")))
            hi_sp = tile_sp
        else:
            sz = max(12, int(round(cell * 0.88)))
            rad = max(3, int(round(sz * 0.22)))
            c_base = self.col(d.get("color"), "accent")
            c_hi = self.col(d.get("accent"), "accent2")

            def _mk_tile(col_rgb):
                im2 = Image.new("RGBA", (sz * 2, sz * 2), (0, 0, 0, 0))
                g2 = ImageDraw.Draw(im2)
                g2.rounded_rectangle([2, 2, sz * 2 - 3, sz * 2 - 3], rad * 2, fill=col_rgb + (248,),
                                     outline=(255, 255, 255, 75), width=max(2, int(2 * S)))
                g2.rounded_rectangle([rad, 6, sz * 2 - rad, max(10, sz // 2)], max(2, rad // 2),
                                     fill=(255, 255, 255, 45))
                return im2.resize((sz, sz), Image.LANCZOS)

            tile_sp = _mk_tile(c_base)
            hi_sp = _mk_tile(c_hi)
        b.update(
            tile_sp=tile_sp, tile_hi=hi_sp, tile_n=N, tile_cols=cols, tile_rows=rows,
            tile_cell=cell, tile_gap=gap, tile_highlight=int(d.get("highlight", 0)),
            anchor="center", enter="none",
        )

    def _frame_one_visual(self, im_orig, w, avail_h, frame, tilt, seed, ht, apply_bw=False):
        """Apply cropping, grading, halftone, feathering and framing to a visual image."""
        e, look, S, d = self.e, self.look, self.e.S, self.d
        pf = d.get("paper_fade") or ("bottom" if frame == "paper_fade" else None)

        def dot(img):
            return collage.halftone(
                img.convert("RGBA"), cell=max(5, int(round(look.get("dot", 7) * S))), mode=ht,
                spot=self.col(d.get("spot"), "accent2"),
                paper=tuple(look.get("print_paper", (250, 247, 238))),
            )

        if self.type == "asset":
            im = kit.trim(im_orig.convert("RGBA"))
            im = kit.fit_into(im, w * 0.84, avail_h * 0.84, pixel=bool(look.get("pixel")))
            if apply_bw:
                im = collage.archival_bw(im, selective_hue=d.get("selective_hue"))
            if ht:
                im = dot(im)
            is_dark_bg = self.e._bg_is_dark(self.sc)
            bg_avg_col = None
            if self.sc.get("bg_is_image"):
                bg_src = find_image(self.sc["bg"])
                if bg_src:
                    bg_im_lit = Image.open(bg_src).convert("RGB")
                    bg_small_arr = np.asarray(bg_im_lit.resize((24, 14), Image.BILINEAR), dtype=np.float32)
                    bg_mean_lum = float(bg_small_arr.mean())
                    bg_avg_col = tuple(int(v) for v in bg_small_arr.mean(axis=(0, 1)))
                    is_dark_bg = bg_mean_lum < 108.0
                    if d.get("match_bg", look.get("match_bg", True)) is not False:
                        im = kit.match_scene_lighting(im, bg_im_lit, strength=float(d.get("match_strength", 0.30)))
            if pf:
                im = collage.feather_to_paper(im, im.width, im.height, side=pf,
                                              start=float(d.get("fade_start", 0.16)),
                                              end=float(d.get("fade_end", 0.56)))
                return im, im
            raw_for_contour = im
            ground = d.get("ground", look.get("ground", True if frame == "cinema_blend" else False))
            off_col = self.col(d.get("offset_color"), "accent")
            tape_c = None if d.get("tape_color") is False else self.col(d.get("tape_color"), "accent")
            seamless_mode = bool(look.get("seamless_cutouts", False))
            framed = {
                "cinema_blend": lambda: kit.frame_cinema_blend(im, S, look=look, dark_scene=is_dark_bg, ground=ground, bg_color=bg_avg_col),
                "sticker": lambda: kit.frame_sticker(im, S, dark_scene=is_dark_bg),
                "paper": lambda: kit.frame_paper(im, S),
                "card": lambda: kit.frame_card(im.convert("RGBA"), S, look),
                "cinema_plate": lambda: kit.frame_cinema_plate(im, S, look, caption=d.get("caption", "")),
                "polaroid": lambda: kit.frame_polaroid(im, S, tilt=tilt),
                "flat": lambda: collage.frame_flat(im, S),
                "cutout": lambda: (
                    kit.frame_cinema_blend(im, S, look=look, dark_scene=is_dark_bg, ground=True, bg_color=bg_avg_col)
                    if seamless_mode else collage.frame_cutout(im, S, ground=ground, tilt=tilt)
                ),
                "retro": lambda: collage.frame_cutout(im, S, border=0.032, tilt=tilt),
                "torn": lambda: collage.frame_torn(im, S, seed=seed, tilt=tilt),
                "torn_strip": lambda: collage.frame_torn(im, S, seed=seed, tilt=tilt),
                "gilt": lambda: collage.frame_gilt(im, S),
                "vox_cutout": lambda: (
                    kit.frame_cinema_blend(im, S, look=look, dark_scene=is_dark_bg, ground=True, bg_color=bg_avg_col)
                    if seamless_mode else collage.frame_vox_cutout(im, S, offset_color=off_col, tilt=tilt)
                ),
                "archival_photo": lambda: collage.frame_archival_photo(im, S, tilt=tilt, tape_color=tape_c, seed=seed),
                "medal": lambda: _frame_medal(im, S, apply_bw=(d.get("bw", True) is not False)),
            }.get(
                frame,
                lambda: (
                    kit.frame_cinema_blend(im, S, look=look, dark_scene=is_dark_bg, ground=ground, bg_color=bg_avg_col)
                    if seamless_mode else kit.frame_clean(im, S)
                ),
            )()
            if tilt and frame == "sticker":
                framed = framed.rotate(tilt, expand=True, resample=Image.BICUBIC)
            return framed, raw_for_contour

        # photo path
        im = im_orig.convert("RGB")
        if d.get("crop"):
            cx0, cy0, cx1, cy1 = d["crop"]
            im = im.crop((int(cx0 * im.width), int(cy0 * im.height), int(cx1 * im.width), int(cy1 * im.height)))
        if frame == "medal":
            aspect = 1.0
        elif frame in ("polaroid", "cinema_plate"):
            aspect = d.get("aspect", 0.82)
        else:
            aspect = d.get("aspect", w / max(1, avail_h))
        im = kit.photo_crop(im, aspect)
        im = kit.fit_into(im, w * 0.84 if pf else w * 0.84,
                          avail_h * 0.90 if pf else (avail_h * 0.78 if frame in ("polaroid", "cinema_plate") else avail_h * 0.86),
                          pixel=bool(look.get("pixel")))
        if apply_bw:
            im = collage.archival_bw(im, selective_hue=d.get("selective_hue"))
        if ht:
            im = dot(im)
        if d.get("match_bg", look.get("match_bg", False)) and self.sc.get("bg_is_image"):
            bg_src = find_image(self.sc["bg"])
            if bg_src:
                im = kit.match_scene_lighting(im.convert("RGBA"), Image.open(bg_src), strength=float(d.get("match_strength", 0.30)))
        if pf:
            im_f = collage.feather_to_paper(im, im.width, im.height, side=pf,
                                            start=float(d.get("fade_start", 0.16)),
                                            end=float(d.get("fade_end", 0.56)))
            return im_f, im_f
        raw_for_contour = im.convert("RGBA")
        tape_c = None if d.get("tape_color") is False else self.col(d.get("tape_color"), "accent")
        off_col = self.col(d.get("offset_color"), "accent")
        if frame == "cinema_plate":
            framed = kit.frame_cinema_plate(im, S, look, caption=d.get("caption", ""))
        elif frame == "polaroid":
            framed = kit.frame_polaroid(im, S, caption=d.get("caption", ""), tilt=tilt,
                                        pin=look["string_color"] if self.sc["layout"] == "board" else None)
        elif frame == "card":
            framed = kit.frame_card(im.convert("RGBA"), S, look, caption=d.get("caption", ""))
        elif frame == "sticker":
            framed = kit.frame_sticker(im.convert("RGBA"), S).rotate(tilt, expand=True, resample=Image.BICUBIC)
        elif frame in ("torn", "torn_strip"):
            framed = collage.frame_torn(im.convert("RGBA"), S, seed=seed, tilt=tilt)
        elif frame in ("cutout", "retro"):
            framed = collage.frame_cutout(im.convert("RGBA"), S, border=0.012 if frame == "cutout" else 0.032, tilt=tilt)
        elif frame == "vox_cutout":
            framed = collage.frame_vox_cutout(im.convert("RGBA"), S, offset_color=off_col, tilt=tilt)
        elif frame == "archival_photo":
            framed = collage.frame_archival_photo(im.convert("RGBA"), S, tilt=tilt, tape_color=tape_c, seed=seed)
        elif frame == "medal":
            framed = _frame_medal(im, S, apply_bw=(d.get("bw", True) is not False))
        elif frame == "flat":
            framed = collage.frame_flat(im.convert("RGBA"), S)
        elif frame == "gilt":
            framed = collage.frame_gilt(im, S)
        else:
            framed = kit.frame_print(im, S, tilt=tilt)
        return framed, raw_for_contour

    def _build_visual(self, w, h):
        e, look, S, d = self.e, self.look, self.e.S, self.d
        src_name = d.get("name") or d.get("src") or ""
        p = find_image(src_name)
        if not p:
            ph = kit.rounded(max(40, int(w * 0.8)), max(40, int(h * 0.8)), int(16 * S), (90, 30, 30, 200))
            t_im, _ = kit.text_block("MISSING: " + str(src_name), "mono", 26 * S, (255, 255, 255), max(40, w * 0.7), max_lines=2)
            ph.alpha_composite(t_im, ((ph.width - t_im.width) // 2, (ph.height - t_im.height) // 2))
            return {"sprite": ph, "enter": "fade"}
        im = Image.open(p)
        ink = e.ink(self.sc, t=self.t_in)
        label = d.get("label")
        lab = None
        if label and self.type == "asset":
            ls = d.get("label_style") or look.get("label_style", "pill")
            if ls == "plain":
                lab = kit.trim(kit.text_block(label, "body", 40 * S, ink, w, max_lines=2, align="center")[0])
            elif ls == "note":
                lab = kit.text_box(label, "note", look, 40 * S, w, S)
            else:
                lab = kit.pill(
                    label, "headline", 46 * S,
                    kit.readable_on(look["accent2"]) if look.get("paper") else look["ink"],
                    tuple(look["accent2"]) + (255,) if look.get("paper") else tuple(look["panel"][:3]) + (230,),
                    w, radius=int(8 * S),
                )
        avail_h = max(32.0, h - (lab.height + 10 * S if lab else 0))
        frame = d.get("frame") or (look["asset_frame"] if self.type == "asset" else look["photo_frame"])
        seed = zlib.crc32(str(src_name).encode())
        tilt = d.get("tilt", 0.0)
        if frame in ("sticker", "polaroid", "retro", "torn", "torn_strip", "archival_photo") and "tilt" not in d:
            tilt = (-2.6, 2.2, -1.6, 2.8)[zlib.crc32(str(self.slot or src_name).encode()) % 4]
        ht = d.get("halftone", look.get("halftone" if self.type == "asset" else "photo_halftone"))
        if ht is True:
            ht = "bw"

        cw_spec = d.get("color_wipe")
        p_grade = d.get("photo_grade") or d.get("grade")
        if p_grade is None and self.type == "photo" and not cw_spec:
            p_grade = look.get("photo_grade")
        apply_bw = (p_grade == "archival_bw") and not cw_spec

        framed, raw_contour = self._frame_one_visual(im, w, avail_h, frame, tilt, seed, ht, apply_bw=apply_bw)
        scale_fit = 1.0
        if framed.width > w or framed.height > avail_h:
            scale_fit = min(w / max(1, framed.width), avail_h / max(1, framed.height))
            framed = kit.fit_into(framed, w, avail_h, pixel=bool(look.get("pixel")))

        res = {
            "sprite": framed, "label": lab,
            "enter": d.get("enter", d.get("_enter", {
                "sticker": "pop", "polaroid": "drop", "paper": "slide", "card": "rise",
                "torn": "snap", "torn_strip": "snap", "cutout": "snap", "vox_cutout": "snap",
                "archival_photo": "drop", "medal": "pop", "retro": "pop", "flat": "rise", "gilt": "drop",
            }.get(frame, "rise"))),
        }

        # Tuk-Tuk 1-Image Formula: color_wipe (B&W -> vivid full color from ONE source image)
        if cw_spec:
            framed_bw, _ = self._frame_one_visual(im, w, avail_h, frame, tilt, seed, ht, apply_bw=True)
            if framed_bw.size != framed.size:
                framed_bw = framed_bw.resize(framed.size, Image.LANCZOS)
            cw_dur = float(cw_spec.get("dur", 0.55)) if isinstance(cw_spec, dict) else 0.55
            cw_dir = str(cw_spec.get("direction", "left_to_right")) if isinstance(cw_spec, dict) else "left_to_right"
            res["sprite_bw"] = framed_bw
            res["color_wipe"] = {"t": d.get("_wipe_t", self.t_in + 0.20), "dur": cw_dur, "dir": cw_dir}

        # Tuk-Tuk 1-Image Formula: contour_trace (hand-drawn animated outline tracing around cutout)
        ct_spec = d.get("contour_trace")
        if ct_spec:
            c_im = framed if frame in ("clean", "flat", "cutout", "vox_cutout", "sticker") else raw_contour
            if c_im.size != framed.size:
                c_im = c_im.resize(framed.size, Image.LANCZOS)
            pts = collage.contour_points(c_im, dilate_px=max(3, int(round(6 * S))), seed=seed)
            if pts:
                ct_col = self.col(ct_spec.get("color") if isinstance(ct_spec, dict) else None, "accent")
                ct_dur = float(ct_spec.get("dur", 0.75)) if isinstance(ct_spec, dict) else 0.75
                res["contour_trace"] = {
                    "pts": pts, "color": ct_col, "dur": ct_dur,
                    "t": d.get("_contour_t", self.t_in + 0.15),
                }

        # Tuk-Tuk 2-Image Formula: state_swap / swap (zero-morph stop-motion pose swap)
        sw_spec = d.get("swap") or d.get("state_swap")
        if isinstance(sw_spec, dict):
            sw_name = sw_spec.get("to") or sw_spec.get("name") or sw_spec.get("src")
            p_b = find_image(sw_name) if sw_name else None
            if p_b:
                im_b = Image.open(p_b)
                framed_b, _ = self._frame_one_visual(im_b, w, avail_h, frame, tilt, seed + 17, ht, apply_bw=apply_bw)
                if framed_b.width > w or framed_b.height > avail_h:
                    framed_b = kit.fit_into(framed_b, w, avail_h, pixel=bool(look.get("pixel")))
                res["sprite_b"] = framed_b
                res["swap_t"] = d.get("_swap_t", self.t_in + 0.75)

        # Tuk-Tuk 2-Image Formula: popout (vox_cutout hero lifting out of archival photo frame)
        po_spec = d.get("popout")
        if isinstance(po_spec, dict):
            po_name = po_spec.get("asset") or po_spec.get("src") or po_spec.get("name")
            p_po = find_image(po_name) if po_name else None
            if p_po:
                im_po = kit.trim(Image.open(p_po).convert("RGBA"))
                im_po = kit.fit_into(im_po, framed.width * 0.90, framed.height * 0.92, pixel=bool(look.get("pixel")))
                po_fr = po_spec.get("frame", "vox_cutout")
                if po_fr == "vox_cutout":
                    po_sp = collage.frame_vox_cutout(im_po, S, offset_color=self.col(po_spec.get("offset_color"), "accent"))
                else:
                    po_sp = kit.frame_clean(im_po, S)
                if po_sp.width > w or po_sp.height > avail_h:
                    po_sp = kit.fit_into(po_sp, w, avail_h)
                res["popout"] = {"sprite": po_sp, "t": d.get("_popout_t", self.t_in + 0.45)}

        # Modular assembly: child parts dropping cleanly onto base asset
        asm_spec = d.get("assembly")
        if isinstance(asm_spec, list) and asm_spec:
            parts_built = []
            for idx_p, part in enumerate(asm_spec):
                if not isinstance(part, dict):
                    continue
                p_src = part.get("src") or part.get("asset") or part.get("name")
                p_file = find_image(p_src) if p_src else None
                if not p_file:
                    continue
                im_p = kit.trim(Image.open(p_file).convert("RGBA"))
                sc_p = float(part.get("scale", 0.78))
                im_p = kit.fit_into(im_p, w * sc_p, avail_h * sc_p, pixel=bool(look.get("pixel")))
                im_p = kit.frame_clean(im_p, S)
                off = part.get("offset", [0.0, 0.0]) or [0.0, 0.0]
                parts_built.append({
                    "sprite": im_p,
                    "t": part.get("_t", self.t_in + 0.25 * (idx_p + 1)),
                    "from": str(part.get("from", "top")).lower(),
                    "offset": (float(off[0]), float(off[1])),
                })
            if parts_built:
                res["assembly"] = parts_built

        return res

    # ---------------------------------------------------------------- animation state
    def state(self, t, kind):
        S = self.e.S
        dt = t - self.t_in
        dy = dx = rot = 0.0
        op, scale, reveal = 1.0, 1.0, 1.0
        p = kit.clamp(dt / ENTER_D)
        ee = kit.ease_out_expo(p)
        if kind == "rise":
            dy, op, scale = (1 - ee) * 32 * S, kit.clamp(dt / 0.26), 0.98 + 0.02 * ee
        elif kind == "pop":
            scale, op = 0.88 + 0.12 * kit.ease_out_back(kit.clamp(dt / 0.35), 1.15), kit.clamp(dt / 0.15)
        elif kind in ("zoom", "push_in"):
            scale, op = 0.94 + 0.06 * ee, kit.clamp(dt / 0.25)
        elif kind == "drop":
            dy, op, rot = -(1 - kit.ease_out_back(kit.clamp(dt / 0.45), 1.15)) * 90 * S, kit.clamp(dt / 0.18), (1 - ee) * 3
        elif kind == "slide":
            dx, op = (1 - ee) * 80 * S, kit.clamp(dt / 0.25)
        elif kind == "slide_l":
            dx, op = -(1 - ee) * 80 * S, kit.clamp(dt / 0.25)
        elif kind == "fade":
            op = kit.ease_out_cubic(kit.clamp(dt / 0.35))
        elif kind in ("wipe", "draw"):
            reveal = kit.ease_out_expo(kit.clamp(dt / 0.45))
        elif kind == "sketch_draw":  # V5.1 Broadcast-grade smooth 2-Phase Ink -> Color bloom (quintic settle, zero cartoonish bounce)
            p_sd = kit.clamp(dt / 0.82)
            reveal = kit.ease_out_quint(p_sd)
            scale = 0.985 + 0.015 * reveal
        elif kind == "type":
            reveal = kit.clamp(dt / 0.6)
        elif kind == "slam":
            q = kit.ease_out_cubic(kit.clamp(dt / 0.16))
            scale, op = 1.35 - 0.35 * q, kit.clamp(dt / 0.08)
        elif kind == "grow":      # giant backdrop type swells in slowly
            scale, op = 0.92 + 0.08 * ee, kit.clamp(dt / 0.35)
        elif kind == "snap":      # paper settles with a subtle, gentle tactile bounce
            q = kit.ease_out_back(kit.clamp(dt / 0.30), 1.15)
            scale, op, rot = 1.08 - 0.08 * q, kit.clamp(dt / 0.10), (1 - q) * -2.0
        elif kind == "blur_focus":  # prestige cinema optical focus pull
            q = kit.ease_out_expo(kit.clamp(dt / 0.42))
            scale, op = 1.07 - 0.07 * q, kit.clamp(dt / 0.22)
        elif kind == "blur_reveal":  # Apple optical blur-to-sharp cinematic focus reveal
            q = kit.ease_out_expo(kit.clamp(dt / 0.52))
            scale, op = 1.12 - 0.12 * q, kit.clamp(dt / 0.22)
        elif kind == "cinema_track":  # signature Netflix opening title: optical focus pull + breathing settle
            q = kit.ease_out_cubic(kit.clamp(dt / 0.85))
            scale, op = 0.96 + 0.04 * q, kit.clamp(dt / 0.45)
        elif kind in ("ae_scale_blur", "ae-scale-blur"):  # ported from mg-kit/text.js: fastSnap 1.24->1.0 + optical blur pull
            q = kit.fast_snap(kit.clamp(dt / 0.48))
            scale, op = 1.24 - 0.24 * q, kit.clamp((dt / 0.22) ** 0.75)
            dy = (1.0 - q) * 18.0 * S
        elif kind in ("ae_glow_reveal", "ae-glow-reveal"):  # ported from mg-kit/text.js + fx-light.js: glow pull + specular sweep
            q = kit.ease_out_cubic(kit.clamp(dt / 0.70))
            scale, op = 0.95 + 0.05 * q, kit.clamp(dt / 0.34)
        elif kind in ("mask_rise", "ae_slide_up", "ae-slide-up"):  # DaVinci Resolve / AE clip-mask upward reveal (fastSnap)
            q = kit.fast_snap(kit.clamp(dt / 0.44))
            op = kit.clamp(dt / 0.14)
            dy = (1.0 - q) * 28.0 * S
        elif kind in ("ae_xy_reveal", "ae-xy-reveal"):  # ported from mg-kit/text.js: silkFlow diagonal glide + directional blur
            q = kit.silk_flow(kit.clamp(dt / 0.46))
            dx = (1.0 - q) * -42.0 * S
            dy = (1.0 - q) * 26.0 * S
            op = kit.clamp(dt / 0.18)
        elif kind in ("squash_pop", "elastic_pop"):  # V4.3 buttery silky spring settle (zero crunchy vibration!)
            q = kit.pop_over(kit.clamp(dt / 0.54))
            scale = 0.72 + 0.28 * q
            op = kit.fast_snap(kit.clamp(dt / 0.20))
            dy = (1.0 - kit.fast_snap(kit.clamp(dt / 0.42))) * 24.0 * S
        elif kind in ("crash_in", "comic_hit"):  # V4.3 smooth fastSnap punch settle (zero Nyquist jitter!)
            q = kit.crash_in(kit.clamp(dt / 0.44), amp=0.95, ta=0.22, td=0.26)
            scale = 0.80 + 0.20 * q
            op = kit.fast_snap(kit.clamp(dt / 0.14))
            dy = (1.0 - kit.fast_snap(kit.clamp(dt / 0.36))) * 16.0 * S
        elif kind == "depth_focus":   # Hollywood 2.5D rack-focus + continuous Z-plane parallax float!
            q = kit.ease_out_expo(kit.clamp(dt / 0.58))
            op = kit.clamp(dt / 0.28)
            life = kit.clamp(dt / max(1.2, self.t_out - self.t_in))
            scale = (0.90 + 0.10 * q) + 0.055 * life
            dy = (1.0 - q) * 26 * S - 8.0 * S * life
            dx = 14.0 * S * (life - 0.5)
        elif kind == "glitch_snap":  # VHS / Arcade RGB glitch snap-in
            q = kit.ease_out_cubic(kit.clamp(dt / 0.24))
            op = kit.clamp(dt / 0.07)
            if dt < 0.22:
                dx = math.sin(dt * 95.0) * (1.0 - q) * 18.0 * S
            scale = 1.04 - 0.04 * q
        elif kind == "punch_zoom":   # viral hook high-impact slam zoom with crisp settle
            q = kit.ease_out_back(kit.clamp(dt / 0.26), 1.35)
            scale, op = 1.38 - 0.38 * q, kit.clamp(dt / 0.08)
        elif kind == "laser_reveal":  # precision optical laser-line reveal handled per-sprite
            pass
        if self.exit and t > self.t_out - EXIT_D:
            q = kit.clamp((self.t_out - t) / EXIT_D)
            op *= q
            dy += (1 - q) * 22 * S
        # Optional weightless 3D sinusoidal float for cinema props & floating dashboards
        if self.d.get("hover_float"):
            hf_raw = self.d.get("hover_float")
            hf_amp = 5.0 if isinstance(hf_raw, bool) else float(hf_raw)
            dy += math.sin(max(0.0, dt) * 1.6) * hf_amp * S
        # Optional subtle deterministic living float after entrance so stickers/props breathe organically
        if self.d.get("float") or self.d.get("life") or self.d.get("sketch_life"):
            lf_blend = kit.clamp((dt - 0.22) / 0.55)
            if lf_blend > 0.0:
                is_sk = bool(self.d.get("sketch_life")) or (
                    self.e.style_name in ("doodle", "hand_drawn", "crayon", "sketchbook", "whiteboard")
                    and self.type in ("asset", "state_swap", "photo")
                )
                seed_lf = zlib.crc32(str(self.d.get("name", self.slot or "f")).encode()) % 97
                # Broadcast-smooth weightless studio parallax float (zero jitter, zero clumsy tilt wobble)
                f_dy, f_rot = kit.living_float(
                    t,
                    amp_y=float(self.d.get("float_px", 2.6 if is_sk else 3.0)) * S,
                    amp_rot=float(self.d.get("float_rot", 0.0 if is_sk else 0.45)),
                    seed=seed_lf,
                )
                dy += f_dy * lf_blend
                rot += f_rot * lf_blend
                if is_sk:
                    scale *= 1.0 + 0.004 * math.sin(t * 1.45 + seed_lf) * lf_blend
        return dx, dy, scale, op, rot, reveal

    def alive(self, t):
        return self.t_in <= t < self.t_out

    def settled_at(self):
        """Time after which this item no longer changes between frames (entrance, draw-on, count-up & sub-cues done)."""
        if "_settled" not in self.__dict__:
            t0, d, k = self.t_in, self.d, self.type
            tail = 0.65
            if k in ("camcorder_hud", "particles"):
                return 1e9
            if d.get("enter") == "depth_focus" or d.get("frame") == "cinema_plate":
                return 1e9
            if d.get("float") or d.get("life") or d.get("hover_float") or d.get("sketch_life"):
                return 1e9
            if self.sc.get("camera") in ("breath", "punch_react", "dolly_drift", "parallax_drift") and k in ("asset", "photo", "state_swap"):
                return 1e9
            if d.get("tilt_3d"):
                tail = max(tail, 2.25)
            if d.get("enter") == "laser_reveal":
                tail = max(tail, 0.85)
            if d.get("enter") in ("squash_pop", "elastic_pop", "crash_in", "comic_hit", "ae_xy_reveal", "ae-xy-reveal", "sketch_draw"):
                tail = max(tail, 0.92)
            if d.get("box") in ("doodle_circle", "highlighter") or d.get("sparks"):
                tail = max(tail, 0.72)
            if d.get("light_sweep") or d.get("enter") in ("ae_glow_reveal", "ae-glow-reveal"):
                tail = max(tail, 2.2)
            if k == "light_rays":
                return 1e9 if d.get("shimmer") else (t0 + 0.55)
            if k in ("counter", "odometer"):
                tail = float(d.get("dur", 1.4)) + 0.30
            elif k in ("hp_bar", "metric_bar"):
                tail = float(d.get("dur", 1.2)) + 0.35
            elif k in ("spline_chart", "bar_chart", "bar_race"):
                tail = float(d.get("dur", 1.35)) + 0.30
            elif k in ("kpi_ring", "psychology_meter", "balance_scale"):
                tail = float(d.get("dur", 1.15)) + 0.30
            elif k == "calc_card":
                tail = float(d.get("dur", 1.35)) + 0.30
            elif k == "clock":
                tail = float(d.get("dur", 0.80)) + 0.35
            elif k == "clocks":
                n_ck = max(1, int(d.get("count", d.get("n", len(d.get("items", [])) or 3))))
                tail = (n_ck - 1) * float(d.get("stagger", 0.14)) + float(d.get("dur", 0.80)) + 0.35
            elif k == "pie":
                tail = float(d.get("dur", 1.0)) + 0.30
            elif k == "cross":
                tail = float(d.get("dur", 0.48)) + 0.30
            elif k == "tiles":
                n_tl = max(1, int(d.get("count", d.get("n", 12))))
                tail = (n_tl - 1) * min(0.06, 1.2 / n_tl) + 0.40
            elif k in ("title", "quote"):
                tail = 1.55
            elif k in ("chart", "timeline", "list"):
                tail = 1.65
            elif k == "highlight_sweep":
                tail = 1.35
            elif k == "keyword" and d.get("box") == "kraft_tape":
                tail = 0.85
            elif k == "fly":
                n_fl = max(1, int(d.get("count", d.get("n", 7))))
                tail = (n_fl - 1) * float(d.get("stagger", 0.11)) + float(d.get("dur", 0.72)) + 0.25
            elif k == "pin":
                tail = 0.90
            elif k in ("vline", "rule"):
                tail = float(d.get("dur", 0.65)) + 0.15
            elif k == "cursor":
                tail = float(d.get("dur", 0.75)) + 0.60
            elif k in OVERLAYS:
                tail = 1.70
            elif k in ("asset", "photo") and d.get("accent"):
                tail = 1.05
            subs = [x.get("_t", t0) for x in (d.get("items") or d.get("points") or d.get("rows") or []) if isinstance(x, dict)]
            st = max(t0 + tail, (max(subs) + 1.6) if subs else 0.0)
            if k == "redact":
                st = max(st, d.get("_reveal", t0 + 0.8) + 0.7)
            if "_wipe_t" in d:
                cw = d.get("color_wipe")
                cw_d = float(cw.get("dur", 0.55)) if isinstance(cw, dict) else 0.55
                st = max(st, d["_wipe_t"] + cw_d + 0.20)
            if d.get("contour_trace"):
                ct = d["contour_trace"]
                ct_d = float(ct.get("dur", 0.75)) if isinstance(ct, dict) else 0.75
                st = max(st, d.get("_contour_t", t0 + 0.15) + ct_d + 0.20)
            if "_swap_t" in d:
                st = max(st, d["_swap_t"] + 0.30)
            if "_popout_t" in d:
                st = max(st, d["_popout_t"] + 0.55)
            if isinstance(d.get("assembly"), list) and d["assembly"]:
                asm_ts = [p.get("_t", t0) for p in d["assembly"] if isinstance(p, dict)]
                if asm_ts:
                    st = max(st, max(asm_ts) + 0.65)
            self._settled = st
        return self._settled

    # ---------------------------------------------------------------- draw
    def draw(self, cv, t, ox=0, oy=0):
        if not self.alive(t):
            return
        b = self.build()
        x, y, w, h = self.rect or (0, 0, self.e.W, self.e.H)
        x += ox; y += oy
        dx, dy, scale, op, rot, reveal = self.state(t, b.get("enter", "rise"))
        t_ = self.type
        S_ui = self.e.S * (1.22 if self.e.aspect == "9:16" else 1.0)
        resamp = Image.NEAREST if self.look.get("pixel") else Image.BILINEAR

        # 1. Manifesto stack kinetic reveal
        if "manifesto_rows" in b:
            rows = b["manifesto_rows"]
            gap_y = b.get("manifesto_gap", int(10 * self.e.S))
            tot_h = sum(r.height for r in rows) + gap_y * max(0, len(rows) - 1)
            yy = y + max(0, (h - tot_h) / 2)
            last_row_pos = None
            for i, row in enumerate(rows):
                ldt = t - self.t_in - i * 0.14
                if ldt <= 0:
                    yy += row.height + gap_y
                    continue
                pp = kit.ease_out_expo(kit.clamp(ldt / 0.38))
                off_y = int((1.0 - pp) * row.height * 0.65)
                vis = row.crop((0, 0, row.width, max(1, row.height - off_y)))
                sc_m = 1.04 - 0.04 * pp
                if abs(sc_m - 1.0) > 0.004:
                    vis = vis.resize((max(1, int(vis.width * sc_m)), max(1, int(vis.height * sc_m))), Image.BILINEAR)
                vis = kit.with_alpha(vis, op * kit.clamp(ldt / 0.14))
                xx = x if b["anchor"] == "left" else x + (w - vis.width) / 2
                cv.paste(vis, (int(xx + dx), int(yy + off_y + dy)), vis)
                last_row_pos = (xx + dx, yy + row.height + dy, row.width)
                yy += row.height + gap_y
            if b.get("manifesto_underline") and last_row_pos is not None:
                ul_dt = t - (self.t_in + len(rows) * 0.14)
                if ul_dt > 0:
                    up = kit.ease_out_expo(kit.clamp(ul_dt / 0.35))
                    lx, ly, lw_r = last_row_pos
                    uh = max(4, int(7 * self.e.S))
                    ImageDraw.Draw(cv).rectangle(
                        [lx, ly + int(6 * self.e.S), lx + lw_r * up, ly + int(6 * self.e.S) + uh],
                        fill=tuple(b["manifesto_ul_col"][:3]),
                    )
            self.bbox = (x, y, w, h)
            return

        # 2. Word-pop kinetic title/quote
        if "word_lines" in b:
            wlines = b["word_lines"]
            tot_h = sum(lh for _, _, lh in wlines) * 0.86
            yy = y + max(0, (h - tot_h) / 2) if (b["anchor"] == "center" or self.sc["layout"] in ("quote",)) else y
            n_tot = sum(len(toks) for toks, _, _ in wlines)
            stagger = min(0.11, 0.72 / max(1, n_tot))
            w_idx = 0
            for toks, line_w, lh in wlines:
                base_x = x if b["anchor"] == "left" else x + (w - line_w) / 2
                for im_w, wx, pad_w in toks:
                    wdt = t - (self.t_in + w_idx * stagger)
                    w_idx += 1
                    if wdt <= 0:
                        continue
                    wp = kit.clamp(wdt / 0.28)
                    sc_w = 0.78 + 0.22 * kit.ease_out_back(wp, 1.35)
                    a_w = kit.clamp(wdt / 0.12) * op
                    vis = im_w
                    if abs(sc_w - 1.0) > 0.005:
                        vis = im_w.resize((max(1, int(im_w.width * sc_w)), max(1, int(im_w.height * sc_w))), Image.BILINEAR)
                    vis = kit.with_alpha(vis, a_w)
                    px = base_x + wx - pad_w - (vis.width - im_w.width) / 2 + dx
                    py = yy - pad_w * 0.5 - (vis.height - im_w.height) / 2 + dy
                    cv.paste(vis, (int(px), int(py)), vis)
                yy += lh * 0.86
            self.bbox = (x, y, w, h)
            return

        # 3. Char-reveal kinetic title/quote (word-cluster safe for Devanagari)
        if "char_lines" in b:
            clines = b["char_lines"]
            tot_h = sum(lh for _, _, lh in clines) * 0.86
            yy = y + max(0, (h - tot_h) / 2) if (b["anchor"] == "center" or self.sc["layout"] in ("quote",)) else y
            n_tot = sum(len(units) for units, _, _ in clines)
            stagger = min(0.038, 0.70 / max(1, n_tot))
            u_idx = 0
            for units, line_w, lh in clines:
                base_x = x if b["anchor"] == "left" else x + (w - line_w) / 2
                for im_u, ux, pad_u in units:
                    udt = t - (self.t_in + u_idx * stagger)
                    u_idx += 1
                    if udt <= 0:
                        continue
                    up = kit.ease_out_cubic(kit.clamp(udt / 0.22))
                    vis = kit.with_alpha(im_u, kit.clamp(udt / 0.14) * op)
                    px = base_x + ux - pad_u + dx
                    py = yy - pad_u * 0.5 + (1.0 - up) * 12.0 * self.e.S + dy
                    cv.paste(vis, (int(px), int(py)), vis)
                yy += lh * 0.86
            self.bbox = (x, y, w, h)
            return

        # 4. 2-Stage kraft_tape reveal (Stage 1: tape L->R 0.22s; Stage 2: +0.25s espresso text reveal)
        if b.get("enter") == "kraft_2stage":
            dt_k = t - self.t_in
            sp_full = b["sprite"]
            if dt_k < 0.24:
                p1 = kit.ease_out_expo(kit.clamp(dt_k / 0.22))
                sp_cur = kit.feathered_wipe(b["kraft_blank"], p1, feather_px=max(6, int(14 * self.e.S)))
            elif dt_k < 0.70:
                p2 = kit.ease_out_cubic(kit.clamp((dt_k - 0.25) / 0.40))
                q_k = int(round(p2 * 16))
                if ("kt", q_k) not in self.cache:
                    txt_k, sz_k, mw_k, s_k, tlt_k, sd_k = b["kraft_meta"]
                    sp_q = collage.kraft_tape_strip(txt_k, sz_k, mw_k, s_k, tilt=tlt_k, reveal_text=q_k / 16.0, seed=sd_k)
                    if sp_q.size != sp_full.size:
                        sp_q = sp_q.resize(sp_full.size, Image.LANCZOS)
                    self.cache[("kt", q_k)] = sp_q
                sp_cur = self.cache[("kt", q_k)]
            else:
                sp_cur = sp_full
            sp_cur = kit.with_alpha(sp_cur, op)
            px = (x if b["anchor"] == "left" else x + (w - sp_cur.width) / 2) + dx
            py = y + (h - sp_cur.height) / 2 + dy
            cv.paste(sp_cur, (int(px), int(py)), sp_cur)
            self.bbox = (px, py, sp_cur.width, sp_cur.height)
            return

        # 5. Highlight sweep
        if t_ == "highlight_sweep" and 0 <= t - self.t_in < 1.2:
            sweep_p = kit.clamp((t - self.t_in - 0.18) / 0.95)
            q_step = int(round(sweep_p * 24))
            if q_step not in self.cache:
                sp_sw = kit.highlight_sweep_sprite(self.d["text"], q_step / 24.0, self.look, S_ui, w)
                self.cache[q_step] = kit.fit_into(sp_sw, w, h) if sp_sw.width > w or sp_sw.height > h else sp_sw
            sp = kit.with_alpha(self.cache[q_step], op)
            px = x + (w - sp.width) / 2 + dx
            py = y + (h - sp.height) / 2 + dy
            cv.paste(sp, (int(px), int(py)), sp)
            self.bbox = (px, py, sp.width, sp.height)
            return

        # 6. Multi-row title / quote (mask reveal, Apple optical blur_reveal, OR cinema laser_reveal)
        if t_ in ("title", "quote") and "rows" in b:
            yy = y
            total_h = sum(r.height for r in b["rows"]) * 0.86
            if b["anchor"] == "center" or self.sc["layout"] in ("quote",):
                yy = y + max(0, (h - total_h) / 2)
            is_blur = (b.get("enter") == "blur_reveal")
            is_laser = (b.get("enter") == "laser_reveal")
            if is_laser and b.get("laser_sprite") is not None:
                lsp = b["laser_sprite"]
                vis = self._apply_laser_reveal(lsp, t, t_start=self.t_in, dur=0.72, cache_tag="tlas")
                if self.d.get("tilt_3d"):
                    ldt_l = max(0.0, t - self.t_in)
                    vis = self._apply_tilt_3d(vis, t, base_ck=("tlr", int(round(kit.clamp(ldt_l / 0.72) * 24)) if ldt_l < 0.72 else "done"))
                vis = kit.with_alpha(vis, op)
                pad_x_l = max(10, int(round(18.0 * max(0.25, float(self.e.S)))))
                xx = (x - pad_x_l if b["anchor"] == "left" else x + (w - vis.width) / 2) + dx
                py_l = y + max(0, (h - vis.height) / 2) + dy
                cv.paste(vis, (int(xx), int(py_l)), vis)
                if b.get("sub") is not None:
                    sub = kit.with_alpha(b["sub"], op * kit.clamp((t - self.t_in - 0.35) / 0.35))
                    sx = x if b["anchor"] == "left" else x + (w - sub.width) / 2
                    cv.paste(sub, (int(sx), int(py_l + vis.height + 8 * self.e.S)), sub)
                self.bbox = (xx, py_l, vis.width, vis.height)
                return
            for i, row in enumerate(b["rows"]):
                ldt = t - self.t_in - i * (0.07 if is_blur else 0.09)
                if is_blur:
                    if ldt <= 0:
                        yy += row.height * 0.86
                        continue
                    q = kit.ease_out_expo(kit.clamp(ldt / 0.52))
                    blur_step = int(round((1.0 - q) * 12))
                    ck = ("br", i, blur_step)
                    if ck not in self.cache:
                        br_px = (blur_step / 12.0) * 14.0 * self.e.S
                        self.cache[ck] = row.filter(ImageFilter.GaussianBlur(radius=br_px)) if br_px >= 0.5 else row
                    vis = self.cache[ck]
                    sc_r = 1.12 - 0.12 * q
                    if abs(sc_r - 1.0) > 0.004:
                        vis = vis.resize((max(1, int(vis.width * sc_r)), max(1, int(vis.height * sc_r))), Image.BILINEAR)
                    if self.d.get("tilt_3d"):
                        vis = self._apply_tilt_3d(vis, t, base_ck=("tbr", i, blur_step))
                    vis = kit.with_alpha(vis, op * kit.clamp(ldt / 0.22))
                    xx = (x - b.get("pad", 0) if b["anchor"] == "left" else x + (w - row.width) / 2) - (vis.width - row.width) / 2
                    cv.paste(vis, (int(xx), int(yy - b.get("pad", 0) * 0.5 - (vis.height - row.height) / 2 + dy)), vis)
                else:
                    pp = kit.ease_out_expo(kit.clamp(ldt / 0.6))
                    if pp <= 0:
                        yy += row.height * 0.86
                        continue
                    off = int((1 - pp) * row.height * 0.75)
                    vis = row.crop((0, 0, row.width, max(1, row.height - off)))
                    if self.d.get("tilt_3d"):
                        vis = self._apply_tilt_3d(vis, t, base_ck=("tmk", i, int(round(pp * 24)) if pp < 0.999 else "done"))
                    vis = kit.with_alpha(vis, op)
                    xx = x - b.get("pad", 0) if b["anchor"] == "left" else x + (w - row.width) / 2
                    cv.paste(vis, (int(xx), int(yy + off + dy - b.get("pad", 0) * 0.5)), vis)
                yy += row.height * 0.86
            uw = kit.ease_out_expo(kit.clamp((t - self.t_in - 0.35) / 0.5))
            if uw > 0 and t_ == "title" and self.d.get("underline", self.look.get("title_underline", False)):
                bw = int(w * 0.16 * uw)
                bx = x + (0 if b["anchor"] == "left" else (w - w * 0.16) / 2)
                ImageDraw.Draw(cv).rectangle([bx, yy + 6 * self.e.S, bx + bw, yy + 13 * self.e.S], fill=tuple(self.look["accent"]))
            if b.get("sub") is not None:
                sub = kit.with_alpha(b["sub"], op * kit.clamp((t - self.t_in - 0.3) / 0.35))
                sx = x if b["anchor"] == "left" else x + (w - sub.width) / 2
                cv.paste(sub, (int(sx), int(yy + 26 * self.e.S + dy)), sub)
            self.bbox = (x, y, w, h)
            return

        # 7. V4.0 Animated Finance & Editorial Widgets
        if t_ == "spline_chart":
            d = self.d
            dur = float(d.get("dur", 1.35))
            q = int(round(kit.clamp((t - self.t_in) / max(0.05, dur)) * 24))
            ck = ("sp", q)
            if ck not in self.cache:
                raw_pts = d.get("points") or []
                raw_lbls = d.get("labels") or []
                if raw_pts and isinstance(raw_pts[0], dict):
                    pts = [float(p.get("value", p.get("y", 0))) for p in raw_pts]
                    if not raw_lbls:
                        raw_lbls = [str(p.get("label", p.get("x", ""))) for p in raw_pts]
                else:
                    pts = [float(v) for v in raw_pts]
                col = self.col(d["color"]) if d.get("color") else None
                sp_c = kit.spline_chart(
                    pts, raw_lbls, q / 24.0, self.look, self.e.S, w, h,
                    title=d.get("title", ""), prefix=d.get("prefix", ""), suffix=d.get("suffix", ""),
                    color=col, fill_area=bool(d.get("fill_area", True)),
                )
                self.cache[ck] = kit.fit_into(sp_c, w, h) if sp_c.width > w or sp_c.height > h else sp_c
            sp = self._postprocess_widget(self.cache[ck], t, b, ck, op)
            px = x + (w - sp.width) / 2 + dx
            py = y + (h - sp.height) / 2 + dy
            cv.paste(sp, (int(px), int(py)), sp)
            self.bbox = (px, py, sp.width, sp.height)
            return

        if t_ == "kpi_ring":
            d = self.d
            dur = float(d.get("dur", 1.15))
            q = int(round(kit.clamp((t - self.t_in) / max(0.05, dur)) * 24))
            ck = ("kpi", q)
            if ck not in self.cache:
                if "value_pct" in d:
                    vpct = float(d["value_pct"])
                elif "max" in d and "value" in d:
                    vpct = 100.0 * float(d["value"]) / max(1e-5, float(d["max"]))
                else:
                    vpct = float(d.get("value", d.get("pct", 75)))
                disp = d.get("display_val")
                if disp is not None and q < 24 and str(disp).strip().endswith("%"):
                    disp_arg = None   # let kpi_ring animate percentage count-up cleanly
                else:
                    disp_arg = disp
                sz_k = min(w, h) * float(d.get("scale", 0.92))
                col = self.col(d["color"]) if d.get("color") else None
                sp_k = kit.kpi_ring(vpct, d.get("label", d.get("text", "")), disp_arg, q / 24.0,
                                    self.look, self.e.S, sz_k, color=col)
                self.cache[ck] = kit.fit_into(sp_k, w, h) if sp_k.width > w or sp_k.height > h else sp_k
            sp = self._postprocess_widget(self.cache[ck], t, b, ck, op)
            px = x + (w - sp.width) / 2 + dx
            py = y + (h - sp.height) / 2 + dy
            cv.paste(sp, (int(px), int(py)), sp)
            self.bbox = (px, py, sp.width, sp.height)
            return

        if t_ == "calc_card":
            d = self.d
            dur = float(d.get("dur", 1.35))
            q = int(round(kit.clamp((t - self.t_in) / max(0.05, dur)) * 24))
            ck = ("calc", q)
            if ck not in self.cache:
                S_c = self.e.S * (1.12 if self.e.aspect == "9:16" else 1.0)
                sp_cc = kit.calc_card(
                    d.get("title", ""), d.get("rows", []),
                    d.get("total_label", "TOTAL"), d.get("total_val", d.get("total", "")),
                    q / 24.0, self.look, S_c, w,
                )
                self.cache[ck] = kit.fit_into(sp_cc, w, h) if sp_cc.width > w or sp_cc.height > h else sp_cc
            sp = self._postprocess_widget(self.cache[ck], t, b, ck, op)
            px = x + (w - sp.width) / 2 + dx
            py = y + (h - sp.height) / 2 + dy
            cv.paste(sp, (int(px), int(py)), sp)
            self.bbox = (px, py, sp.width, sp.height)
            return

        if t_ in ("hp_bar", "metric_bar"):
            d = self.d
            dur = float(d.get("dur", 1.1))
            p = kit.clamp((t - self.t_in) / max(0.05, dur))
            bar_style = d.get("style") or ("arcade" if t_ == "hp_bar" else "modern")
            col_ov = self.col(d["color"]) if d.get("color") else None
            lbl_b = d.get("label", d.get("text", "BOSS HP" if t_ == "hp_bar" else "METRIC"))
            if t_ == "hp_bar" or ("from" in d or "start" in d):
                v_from = float(d.get("from", d.get("start", 100)))
                v_to = float(d.get("to", d.get("end", d.get("value", 25))))
                v_max = float(d.get("max", max(v_from, v_to, 100)))
                val = v_from + (v_to - v_from) * kit.ease_out_cubic(p)
                q_val = int(round(val))
                ck = ("bar", q_val)
                if ck not in self.cache:
                    if bar_style == "arcade":
                        sp_b = kit.animated_hp_bar(lbl_b, q_val, v_max, self.look, S_ui, w, color_override=col_ov)
                    else:
                        sp_b = kit.metric_bar(lbl_b, q_val, v_max, 1.0, self.look, S_ui, w,
                                              color=col_ov, style=bar_style, suffix=d.get("suffix", ""))
                    self.cache[ck] = kit.fit_into(sp_b, w, h) if sp_b.width > w or sp_b.height > h else sp_b
            else:
                v_val = float(d.get("value", d.get("to", 65)))
                v_max = float(d.get("max", max(v_val, 100)))
                q = int(round(p * 24))
                ck = ("mbar", q)
                if ck not in self.cache:
                    sp_b = kit.metric_bar(lbl_b, v_val, v_max, q / 24.0, self.look, S_ui, w,
                                          color=col_ov, style=bar_style, suffix=d.get("suffix", ""))
                    self.cache[ck] = kit.fit_into(sp_b, w, h) if sp_b.width > w or sp_b.height > h else sp_b
            sp = self._postprocess_widget(self.cache[ck], t, b, ck, op)
            px = x + (w - sp.width) / 2 + dx
            py = y + (h - sp.height) / 2 + dy
            cv.paste(sp, (int(px), int(py)), sp)
            self.bbox = (px, py, sp.width, sp.height)
            return

        if t_ == "clock":
            d = self.d
            dur = float(d.get("dur", 0.80))
            q = int(round(kit.clamp((t - self.t_in) / max(0.05, dur)) * 24))
            ck = ("clk", q)
            if ck not in self.cache:
                lk_ck = dict(self.look, accent=self.col(d["color"])) if d.get("color") else self.look
                sz_ck = min(w, h) * float(d.get("scale", 0.78 if d.get("label") else 0.90))
                sweep = d.get("sweep")
                if sweep and ">" in str(sweep):
                    s_a, s_b = str(sweep).split(">", 1)
                    m0, m1 = _parse_clock_minutes(s_a, 360.0), _parse_clock_minutes(s_b, 420.0)
                    sp_val = kit.ease_in_out(q / 24.0)
                    cur_m = m0 + (m1 - m0) * sp_val
                    sp_ck = kit.clock_face(0.0, cur_m, 1.0, lk_ck, self.e.S, sz_ck, label=d.get("label", ""))
                elif "from" in d and "to" in d:
                    m0, m1 = _parse_clock_minutes(d["from"], 360.0), _parse_clock_minutes(d["to"], 719.0)
                    sp_val = kit.ease_in_out(q / 24.0)
                    cur_m = m0 + (m1 - m0) * sp_val
                    sp_ck = kit.clock_face(0.0, cur_m, 1.0, lk_ck, self.e.S, sz_ck, label=d.get("label", ""))
                else:
                    hrs = float(d.get("hours", 9))
                    mins = float(d.get("minutes", 0))
                    sp_ck = kit.clock_face(hrs, mins, q / 24.0, lk_ck, self.e.S, sz_ck, label=d.get("label", ""))
                self.cache[ck] = kit.fit_into(sp_ck, w, h) if sp_ck.width > w or sp_ck.height > h else sp_ck
            sp = self._postprocess_widget(self.cache[ck], t, b, ck, op)
            px = x + (w - sp.width) / 2 + dx
            py = y + (h - sp.height) / 2 + dy
            cv.paste(sp, (int(px), int(py)), sp)
            self.bbox = (px, py, sp.width, sp.height)
            return

        if t_ == "clocks":
            d = self.d
            c_items = d.get("items") or []
            n_ck = max(1, int(d.get("count", d.get("n", len(c_items) or 3))))
            stagger = float(d.get("stagger", 0.14))
            dur = float(d.get("dur", 0.80))
            cell_w = w / float(n_ck)
            dial_sz = min(cell_w * 0.82, h * 0.72)
            lk_ck = dict(self.look, accent=self.col(d["color"])) if d.get("color") else self.look
            lbls = d.get("labels") or []
            for i in range(n_ck):
                dt_i = t - (self.t_in + i * stagger)
                if dt_i < 0:
                    continue
                q = int(round(kit.clamp(dt_i / max(0.05, dur)) * 24))
                ck = ("clks", i, q)
                if ck not in self.cache:
                    ci = c_items[i] if i < len(c_items) and isinstance(c_items[i], dict) else {}
                    lbl_i = ci.get("label") or (lbls[i] if i < len(lbls) else "")
                    hrs_i = float(ci.get("hours", d.get("hours", 6 + i * 2)))
                    mins_i = float(ci.get("minutes", d.get("minutes", 0)))
                    sp_i = kit.clock_face(hrs_i, mins_i, q / 24.0, lk_ck, self.e.S, dial_sz, label=lbl_i)
                    if sp_i.width > cell_w * 0.94 or sp_i.height > h:
                        sp_i = kit.fit_into(sp_i, cell_w * 0.94, h)
                    self.cache[ck] = sp_i
                sp_i = kit.with_alpha(self.cache[ck], op * kit.clamp(dt_i / 0.14))
                px = x + i * cell_w + (cell_w - sp_i.width) / 2 + dx
                py = y + (h - sp_i.height) / 2 + dy
                cv.paste(sp_i, (int(px), int(py)), sp_i)
            self.bbox = (x, y, w, h)
            return

        if t_ == "pie":
            d = self.d
            dur = float(d.get("dur", 1.0))
            q = int(round(kit.clamp((t - self.t_in) / max(0.05, dur)) * 24))
            ck = ("pie", q)
            if ck not in self.cache:
                slices = d.get("slices")
                if isinstance(slices, list) and slices:
                    s0 = slices[0]
                    tot_s = sum(float(s.get("value", 0)) for s in slices) or 100.0
                    pct = 100.0 * float(s0.get("value", 50)) / tot_s
                    lbl_p = d.get("label", s0.get("label", ""))
                    col_p = self.col(d.get("color") or s0.get("color"), "accent")
                else:
                    pct = float(d.get("pct", d.get("value", 65)))
                    lbl_p = d.get("label", d.get("text", ""))
                    col_p = self.col(d["color"]) if d.get("color") else None
                sz_p = min(w, h) * float(d.get("scale", 0.78))
                sp_p = kit.pie_wedge(pct, lbl_p, q / 24.0, self.look, self.e.S, sz_p, color=col_p)
                self.cache[ck] = kit.fit_into(sp_p, w, h) if sp_p.width > w or sp_p.height > h else sp_p
            sp = self._postprocess_widget(self.cache[ck], t, b, ck, op)
            px = x + (w - sp.width) / 2 + dx
            py = y + (h - sp.height) / 2 + dy
            cv.paste(sp, (int(px), int(py)), sp)
            self.bbox = (px, py, sp.width, sp.height)
            return

        if t_ == "cross":
            d = self.d
            dur = float(d.get("dur", 0.48))
            q = int(round(kit.clamp((t - self.t_in) / max(0.05, dur)) * 20))
            ck = ("crs", q)
            if ck not in self.cache:
                sz_c = max(48, int(min(w, h) * float(d.get("scale", 0.76))))
                col_c = self.col(d.get("color"), "red")
                self.cache[ck] = kit.cross_slash(sz_c, sz_c, q / 20.0, col_c, self.e.S)
            sp = kit.with_alpha(self.cache[ck], op)
            px = x + (w - sp.width) / 2 + dx
            py = y + (h - sp.height) / 2 + dy
            cv.paste(sp, (int(px), int(py)), sp)
            self.bbox = (px, py, sp.width, sp.height)
            return

        if t_ == "tiles":
            N = b["tile_n"]
            cols, rows = b["tile_cols"], b["tile_rows"]
            cell, gap = b["tile_cell"], b["tile_gap"]
            hi_n = b["tile_highlight"]
            grid_w = cols * cell + (cols - 1) * gap
            grid_h = rows * cell + (rows - 1) * gap
            gx0 = x + (w - grid_w) / 2 + dx
            gy0 = y + (h - grid_h) / 2 + dy
            dt_step = min(0.06, 1.2 / max(1, N))
            for i in range(N):
                dt_i = t - (self.t_in + i * dt_step)
                if dt_i < 0:
                    continue
                r_i, c_i = divmod(i, cols)
                base_sp = b["tile_hi"] if i < hi_n else b["tile_sp"]
                p_i = kit.clamp(dt_i / 0.24)
                if p_i >= 0.999 and op >= 0.999:
                    vis = base_sp
                else:
                    sc_i = 0.45 + 0.55 * kit.ease_out_back(p_i, 1.35)
                    vis = base_sp.resize((max(1, int(base_sp.width * sc_i)), max(1, int(base_sp.height * sc_i))), resamp)
                    vis = kit.with_alpha(vis, kit.clamp(dt_i / 0.10) * op)
                cx_i = gx0 + c_i * (cell + gap) + (cell - vis.width) / 2
                cy_i = gy0 + r_i * (cell + gap) + (cell - vis.height) / 2
                cv.paste(vis, (int(cx_i), int(cy_i)), vis)
            self.bbox = (gx0, gy0, grid_w, grid_h)
            return

        # 7b. New Finance Number & Psychology Widgets (odometer, bar_chart/bar_race, psychology_meter, balance_scale)
        if t_ == "odometer" or (t_ == "counter" and str(self.d.get("style", "")).lower() == "odometer"):
            d = self.d
            dur = max(0.05, float(d.get("dur", 1.35)))
            p_lin = kit.clamp((t - self.t_in) / dur)
            # Match engine FPS (30fps silky rolling, zero 24-step stutter)
            n_steps = max(24, int(round(dur * float(max(24, self.e.fps)))))
            settled = p_lin >= 0.999
            q = n_steps if settled else int(round(p_lin * n_steps))
            p_q = 1.0 if settled else (q / float(n_steps))
            ck = ("odo", "final") if settled else ("odo", q)
            if ck not in self.cache:
                c_from = float(d.get("from", d.get("start", 0)))
                c_to = float(d.get("to", d.get("end", d.get("value", 100))))
                cur_val = c_from + (c_to - c_from) * kit.ease_out_cubic(p_q)
                dec = int(d.get("decimals", 0) or 0)
                col = self.col(d["color"]) if d.get("color") else None
                prefix = str(d.get("prefix", ""))
                suffix = str(d.get("suffix", ""))
                lbl = str(d.get("label", d.get("title", d.get("sub", ""))))
                if hasattr(kit, "odometer_counter"):
                    fn = kit.odometer_counter
                    sig_p = inspect.signature(fn).parameters
                    has_range = any(k_r in sig_p for k_r in ("start", "from_val", "v_from", "val_from"))
                    ink_o = self.e.ink(self.sc, t=self.t_in)
                    odo_sz = min(h * 0.56, float(d.get("size", 96)) * self.e.S)
                    aliases = {
                        "start": c_from, "from_val": c_from, "v_from": c_from, "val_from": c_from,
                        "end": c_to, "to_val": c_to, "v_to": c_to, "val_to": c_to, "target": c_to,
                        "value": c_to if has_range else cur_val, "val": c_to if has_range else cur_val,
                        "progress": p_q, "p": p_q,
                        "look": self.look, "S": self.e.S, "ink": ink_o,
                        "w": w, "width": w, "max_w": w, "size": odo_sz, "h": h, "height": h,
                        "prefix": prefix, "suffix": suffix, "decimals": dec,
                        "label": lbl, "title": lbl, "sub": str(d.get("sub", "")),
                        "color": col, "accent": col, "plain": bool(d.get("plain", False)),
                    }
                    sp_o = _call_kit_widget(fn, aliases)
                else:
                    sp_o = _fallback_odometer(cur_val, self.look, self.e.S, w, h,
                                              prefix=prefix, suffix=suffix, decimals=dec, label=lbl, color=col)
                sp_o = kit.fit_into(sp_o, w, h) if sp_o.width > w or sp_o.height > h else sp_o
                if settled:
                    self.cache = {ck: sp_o}
                else:
                    if len(self.cache) > 12:
                        self.cache.clear()
                    self.cache[ck] = sp_o
            sp = self._postprocess_widget(self.cache[ck], t, b, ck, op)
            xx = x if b["anchor"] == "left" else x + (w - sp.width) / 2
            py = y + (h - sp.height) / 2 + dy
            cv.paste(sp, (int(xx + dx), int(py)), sp)
            self.bbox = (xx + dx, py, sp.width, sp.height)
            return

        if t_ in ("bar_chart", "bar_race"):
            d = self.d
            dur = max(0.05, float(d.get("dur", 1.35)))
            _steps_bc = max(24, int(round(dur * float(max(24, self.e.fps)))))
            q = int(round(kit.clamp((t - self.t_in) / dur) * _steps_bc))
            _p_bc = kit.ease_out_cubic(q / float(_steps_bc))
            ck = ("bchart", q)
            if ck not in self.cache:
                raw_rows = d.get("rows") or d.get("bars") or d.get("items") or d.get("data") or []
                norm_rows = []
                if raw_rows:
                    for rr in raw_rows:
                        if isinstance(rr, dict):
                            rc = self.col(rr["color"]) if rr.get("color") else None
                            norm_rows.append({
                                "label": str(rr.get("label", rr.get("name", ""))),
                                "value": float(rr.get("value", rr.get("val", 0))),
                                "color": rc,
                            })
                        elif isinstance(rr, (list, tuple)) and len(rr) >= 2:
                            norm_rows.append({"label": str(rr[0]), "value": float(rr[1]), "color": None})
                elif d.get("labels") and d.get("values"):
                    for ll, vv in zip(d["labels"], d["values"]):
                        norm_rows.append({"label": str(ll), "value": float(vv), "color": None})
                col = self.col(d["color"]) if d.get("color") else None
                title_bc = str(d.get("title", ""))
                prefix_bc = str(d.get("prefix", ""))
                suffix_bc = str(d.get("suffix", ""))
                vmax_bc = d.get("max", d.get("max_val"))
                is_race = (t_ == "bar_race") or bool(d.get("race"))
                orient_bc = str(d.get("orientation") or d.get("orient") or ("vertical" if d.get("horizontal") is False else "horizontal"))
                if hasattr(kit, "bar_chart"):
                    aliases = {
                        "rows": norm_rows, "bars": norm_rows, "items": norm_rows, "data": norm_rows,
                        "labels": [r["label"] for r in norm_rows],
                        "values": [r["value"] for r in norm_rows],
                        "progress": _p_bc, "p": _p_bc,
                        "look": self.look, "S": self.e.S,
                        "w": w, "width": w, "max_w": w, "h": h, "height": h,
                        "title": title_bc, "prefix": prefix_bc, "suffix": suffix_bc,
                        "max_val": vmax_bc, "vmax": vmax_bc, "color": col,
                        "race": is_race, "bar_race": is_race, "sort": is_race,
                        "horizontal": (orient_bc != "vertical"),
                        "orient": orient_bc, "orientation": orient_bc,
                    }
                    sp_bc = _call_kit_widget(kit.bar_chart, aliases)
                else:
                    sp_bc = _fallback_bar_chart(norm_rows, _p_bc, self.look, self.e.S, w, h,
                                                title=title_bc, prefix=prefix_bc, suffix=suffix_bc, vmax=vmax_bc, color=col)
                self.cache[ck] = kit.fit_into(sp_bc, w, h) if sp_bc.width > w or sp_bc.height > h else sp_bc
            sp = self._postprocess_widget(self.cache[ck], t, b, ck, op)
            px = x + (w - sp.width) / 2 + dx
            py = y + (h - sp.height) / 2 + dy
            cv.paste(sp, (int(px), int(py)), sp)
            self.bbox = (px, py, sp.width, sp.height)
            return

        if t_ == "psychology_meter":
            d = self.d
            dur = max(0.05, float(d.get("dur", 1.15)))
            _steps_pm = max(24, int(round(dur * float(max(24, self.e.fps)))))
            q = int(round(kit.clamp((t - self.t_in) / dur) * _steps_pm))
            _p_pm = kit.ease_out_cubic(q / float(_steps_pm))
            ck = ("pmeter", q)
            if ck not in self.cache:
                val_pm = float(d.get("value", d.get("score", d.get("pct", d.get("level", 72)))))
                title_pm = str(d.get("title", d.get("label", "FEAR & GREED")))
                left_pm = str(d.get("left_label", d.get("low_label", "FEAR")))
                right_pm = str(d.get("right_label", d.get("high_label", "GREED")))
                mid_pm = str(d.get("mid_label", "NEUTRAL"))
                sub_pm = str(d.get("sub", d.get("verdict", "")))
                sz_pm = min(w, h) * float(d.get("scale", 0.92))
                col = self.col(d["color"]) if d.get("color") else None
                if hasattr(kit, "psychology_meter"):
                    aliases = {
                        "value": val_pm, "score": val_pm, "pct": val_pm, "level": val_pm,
                        "progress": _p_pm, "p": _p_pm,
                        "look": self.look, "S": self.e.S,
                        "size": sz_pm, "w": w, "width": w, "max_w": w, "h": h, "height": h,
                        "title": title_pm, "label": title_pm,
                        "left_label": left_pm, "low_label": left_pm, "min_label": left_pm,
                        "right_label": right_pm, "high_label": right_pm, "max_label": right_pm,
                        "mid_label": mid_pm, "sub": sub_pm, "verdict": sub_pm,
                        "zones": d.get("zones"), "color": col,
                    }
                    sp_pm = _call_kit_widget(kit.psychology_meter, aliases)
                else:
                    sp_pm = _fallback_psychology_meter(val_pm, _p_pm, self.look, self.e.S, sz_pm,
                                                       title=title_pm, left_label=left_pm, right_label=right_pm)
                self.cache[ck] = kit.fit_into(sp_pm, w, h) if sp_pm.width > w or sp_pm.height > h else sp_pm
            sp = self._postprocess_widget(self.cache[ck], t, b, ck, op)
            px = x + (w - sp.width) / 2 + dx
            py = y + (h - sp.height) / 2 + dy
            cv.paste(sp, (int(px), int(py)), sp)
            self.bbox = (px, py, sp.width, sp.height)
            return

        if t_ == "balance_scale":
            d = self.d
            dur = max(0.05, float(d.get("dur", 1.15)))
            _steps_bs = max(24, int(round(dur * float(max(24, self.e.fps)))))
            q = int(round(kit.clamp((t - self.t_in) / dur) * _steps_bs))
            _p_bs = kit.ease_out_cubic(q / float(_steps_bs))
            ck = ("bscale", q)
            if ck not in self.cache:
                l_raw = d.get("left")
                r_raw = d.get("right")
                if isinstance(l_raw, dict):
                    l_lbl = str(l_raw.get("label", "RISK"))
                    l_val = float(l_raw.get("value", l_raw.get("weight", d.get("left_val", 35))))
                    l_col = self.col(l_raw["color"]) if l_raw.get("color") else (self.col(d["left_color"]) if d.get("left_color") else None)
                else:
                    l_lbl = str(d.get("left_label", l_raw if isinstance(l_raw, str) else "RISK"))
                    l_val = float(d.get("left_val", d.get("left_weight", 35)))
                    l_col = self.col(d["left_color"]) if d.get("left_color") else None
                if isinstance(r_raw, dict):
                    r_lbl = str(r_raw.get("label", "WEALTH"))
                    r_val = float(r_raw.get("value", r_raw.get("weight", d.get("right_val", 80))))
                    r_col = self.col(r_raw["color"]) if r_raw.get("color") else (self.col(d["right_color"]) if d.get("right_color") else None)
                else:
                    r_lbl = str(d.get("right_label", r_raw if isinstance(r_raw, str) else "WEALTH"))
                    r_val = float(d.get("right_val", d.get("right_weight", 80)))
                    r_col = self.col(d["right_color"]) if d.get("right_color") else None
                title_bs = str(d.get("title", d.get("label", d.get("verdict", ""))))
                tilt_bs = float(d["tilt"]) if "tilt" in d else ((r_val - l_val) / max(1e-5, abs(l_val) + abs(r_val)))
                if hasattr(kit, "balance_scale"):
                    aliases = {
                        "left_label": l_lbl, "left_text": l_lbl, "left": l_lbl,
                        "right_label": r_lbl, "right_text": r_lbl, "right": r_lbl,
                        "left_val": l_val, "left_weight": l_val, "left_score": l_val,
                        "right_val": r_val, "right_weight": r_val, "right_score": r_val,
                        "tilt": tilt_bs, "progress": _p_bs, "p": _p_bs,
                        "look": self.look, "S": self.e.S,
                        "w": w, "width": w, "max_w": w, "size": min(w, h), "h": h, "height": h,
                        "title": title_bs, "label": title_bs, "verdict": str(d.get("verdict", "")),
                        "left_color": l_col, "right_color": r_col,
                    }
                    sp_bs = _call_kit_widget(kit.balance_scale, aliases)
                else:
                    sp_bs = _fallback_balance_scale(l_lbl, r_lbl, l_val, r_val, _p_bs, self.look, self.e.S, w, h,
                                                    title=title_bs, left_color=l_col, right_color=r_col)
                self.cache[ck] = kit.fit_into(sp_bs, w, h) if sp_bs.width > w or sp_bs.height > h else sp_bs
            sp = self._postprocess_widget(self.cache[ck], t, b, ck, op)
            px = x + (w - sp.width) / 2 + dx
            py = y + (h - sp.height) / 2 + dy
            cv.paste(sp, (int(px), int(py)), sp)
            self.bbox = (px, py, sp.width, sp.height)
            return

        # 8. Currency-aware WCAG counter (smooth cubic-out roll + soft spring entrance, plus ZIP stickman_tag)
        if t_ == "counter":
            d = self.d
            dt_cnt = max(0.0, t - self.t_in)
            is_stick_tag = str(d.get("box") or d.get("style") or "").lower() == "stickman_tag"
            cnt_dur = float(d.get("dur", 0.90 if is_stick_tag else 1.25))
            p_raw = kit.clamp(dt_cnt / max(0.05, cnt_dur))
            p = kit.ease_out_cubic(p_raw) if is_stick_tag else kit.ease_out_expo(p_raw)
            # Smooth fade-in & subtle critically-damped entrance glide (never hard-pop!)
            cnt_alpha = op * kit.ease_out_cubic(kit.clamp(dt_cnt / 0.16))
            cnt_dy = dy + (1.0 - kit.fast_snap(kit.clamp(dt_cnt / 0.24))) * 14.0 * self.e.S
            c_from = float(d.get("from", d.get("start", 0)))
            c_to = float(d.get("to", d.get("end", 100)))
            val = c_from + (c_to - c_from) * p
            dec = d.get("decimals")
            plain = d.get("plain", False)
            if dec is not None and int(dec) > 0:
                num_s = f"{val:,.{int(dec)}f}"
            else:
                num_s = f"{int(round(val)):,}"
            if plain or (abs(c_to) < 1000 and abs(c_from) < 1000):
                num_s = num_s.replace(",", "")
            txt = f"{d.get('prefix', '')}{num_s}{d.get('suffix', '')}"
            if is_stick_tag:
                cap_line = str(d.get("label") or d.get("sub") or "").strip()
                tag_txt = f"{txt}|{cap_line}" if cap_line else txt
                if tag_txt not in self.cache:
                    sp = kit.text_box(tag_txt, "stickman_tag", self.look, 88 * self.e.S, w, self.e.S)
                    self.cache = {tag_txt: kit.fit_into(sp, w, h) if sp.height > h or sp.width > w else sp}
                sp = self._postprocess_widget(self.cache[tag_txt], t, b, ("cnt_tag", tag_txt), cnt_alpha)
            else:
                if txt not in self.cache:
                    ink_c = self.e.ink(self.sc, t=self.t_in)
                    cnt_col = self.col(d["color"]) if d.get("color") else self._rich_accent(ink_c)
                    sp, _ = kit.text_block(txt, "display", 150 * self.e.S, cnt_col, w, max_lines=1,
                                           shadow=int(6 * self.e.S) if self.sc["bg_is_image"] else 0)
                    self.cache = {txt: kit.fit_into(sp, w, h) if sp.height > h or sp.width > w else sp}
                sp = self._postprocess_widget(self.cache[txt], t, b, ("cnt", txt), cnt_alpha)
            xx = x if b["anchor"] == "left" else x + (w - sp.width) / 2
            cv.paste(sp, (int(xx), int(y + (h - sp.height) / 2 + cnt_dy)), sp)
            self.bbox = (xx, y + (h - sp.height) / 2 + cnt_dy, sp.width, sp.height)
            return

        if t_ == "list":
            yy = y
            for i, (row, it) in enumerate(zip(b["rows"], self.d["items"])):
                ti = it.get("_t", self.t_in + i * 0.6)
                ldt = t - ti
                if ldt < 0:
                    break
                pp = kit.ease_out_expo(kit.clamp(ldt / 0.5))
                vis = kit.with_alpha(row, kit.clamp(ldt / 0.25) * op)
                cv.paste(vis, (int(x + (1 - pp) * 60 * self.e.S), int(yy)), vis)
                yy += row.height + 14 * self.e.S
            return
        if t_ == "timeline":
            self._draw_timeline(cv, t, x, y, w, h, op)
            return
        if t_ == "chart":
            self._draw_chart(cv, t, x, y, w, h, op)
            return
        if t_ == "redact":
            sp = kit.with_alpha(b["sprite"], op)
            xx = x if b["anchor"] == "left" else x + (w - sp.width) / 2
            yy = y + (h - sp.height) / 2
            cv.paste(sp, (int(xx), int(yy)), sp)
            rv = self.d.get("_reveal", self.t_in + 0.8)
            q = kit.ease_in_out(kit.clamp((t - rv) / 0.45))
            pad = sp.height * 0.18
            bx0 = xx + pad + (sp.width - 2 * pad) * q
            if q < 1:
                ImageDraw.Draw(cv).rectangle([bx0, yy + pad, xx + sp.width - pad, yy + sp.height - pad], fill=(8, 8, 10))
            return
        if t_ == "callout":
            self._draw_callout(cv, t, b, x, y, w, h, scale, op)
            return

        # 9. Generic sprite (kicker, keyword, stamp, lower_third, asset, photo, bento_card, speech_bubble, comic_burst)
        sp = b.get("sprite")
        if sp is None:
            return

        # Tuk-Tuk state_swap / swap: zero-morph 2-frame pose swap with crisp 1.04 -> 1.0 settle
        if b.get("sprite_b") is not None and t >= b.get("swap_t", 1e9):
            sp = b["sprite_b"]
            dt_sw = t - b["swap_t"]
            if 0.0 <= dt_sw < 0.16:
                scale *= 1.04 - 0.04 * kit.ease_out_cubic(dt_sw / 0.16)

        # Tuk-Tuk color_wipe: smooth feathered wipe from archival B&W to vivid full color
        if b.get("color_wipe") is not None and b.get("sprite_bw") is not None:
            cw_info = b["color_wipe"]
            wp = kit.ease_out_cubic(kit.clamp((t - cw_info["t"]) / max(0.05, cw_info["dur"])))
            if wp <= 0.002:
                sp = b["sprite_bw"]
            elif wp < 0.998:
                q_cw = int(round(wp * 24))
                ck_cw = ("cw", q_cw)
                if ck_cw not in self.cache:
                    a_bw = np.asarray(b["sprite_bw"], dtype=np.float32)
                    a_co = np.asarray(sp, dtype=np.float32)
                    sw_w = a_co.shape[1]
                    fth = max(12.0, sw_w * 0.09)
                    edge = (q_cw / 24.0) * (sw_w + fth)
                    xs_w = np.arange(sw_w, dtype=np.float32)[None, :, None]
                    if "right_to_left" in cw_info["dir"]:
                        m_w = np.clip((xs_w - (sw_w - edge)) / fth, 0.0, 1.0)
                    else:
                        m_w = np.clip((edge - xs_w) / fth, 0.0, 1.0)
                    mix_cw = a_bw * (1.0 - m_w) + a_co * m_w
                    self.cache[ck_cw] = Image.fromarray(np.clip(mix_cw, 0, 255).astype(np.uint8))
                sp = self.cache[ck_cw]

        ent_kind = b.get("enter", "rise")
        dt_ent = t - self.t_in
        # Live animated self-drawing red-pen circle (`0deg -> 390deg`) & sweeping yellow chisel-tip highlighter
        lb_kind = b.get("live_box_kind")
        if lb_kind in ("doodle_circle", "highlighter") and 0.0 <= dt_ent < 0.52:
            lb_dur = 0.48 if lb_kind == "doodle_circle" else 0.42
            lb_p = kit.clamp(dt_ent / lb_dur)
            q_lb = int(round(lb_p * 18))
            ck_lb = (lb_kind, q_lb)
            if ck_lb not in self.cache:
                l_txt, l_sz, l_lk, l_w, l_h, l_S, l_var = b["live_box_meta"]
                if lb_kind == "doodle_circle":
                    l_sp = kit.doodle_circle_animated(l_txt, l_sz, l_lk, l_w, l_S, variant=l_var, progress=q_lb / 18.0)
                else:
                    l_sp = kit.highlighter_animated(l_txt, l_sz, l_lk, l_w, l_S, progress=q_lb / 18.0)
                if l_sp.width > l_w or l_sp.height > l_h:
                    l_sp = kit.fit_into(l_sp, l_w, l_h)
                self.cache[ck_lb] = l_sp
            sp = self.cache[ck_lb]
        if ent_kind == "blur_focus" and 0.0 <= dt_ent < 0.36:
            blur_r = (1.0 - kit.ease_out_expo(kit.clamp(dt_ent / 0.36))) * 7.0 * self.e.S
            if blur_r >= 0.6:
                sp = sp.filter(ImageFilter.GaussianBlur(radius=blur_r))
        elif ent_kind == "blur_reveal" and 0.0 <= dt_ent < 0.52:
            blur_r = (1.0 - kit.ease_out_expo(kit.clamp(dt_ent / 0.52))) * 14.0 * self.e.S
            if blur_r >= 0.6:
                sp = sp.filter(ImageFilter.GaussianBlur(radius=blur_r))
        elif ent_kind == "cinema_track" and 0.0 <= dt_ent < 0.72:
            blur_r = (1.0 - kit.ease_out_expo(kit.clamp(dt_ent / 0.62))) * 8.5 * self.e.S
            if blur_r >= 0.5:
                sp = sp.filter(ImageFilter.GaussianBlur(radius=blur_r))
        elif ent_kind in ("ae_scale_blur", "ae-scale-blur") and 0.0 <= dt_ent < 0.48:
            blur_r = (1.0 - kit.fast_snap(kit.clamp(dt_ent / 0.48))) * 12.0 * self.e.S
            if blur_r >= 0.55:
                sp = kit.optical_blur_rgba(sp, blur_r)
        elif ent_kind in ("ae_xy_reveal", "ae-xy-reveal") and 0.0 <= dt_ent < 0.46:
            blur_r = (1.0 - kit.silk_flow(kit.clamp(dt_ent / 0.46))) * 10.0 * self.e.S
            if blur_r >= 0.55:
                sp = kit.optical_blur_rgba(sp, blur_r, vx=-1.0, vy=0.65)
        elif ent_kind in ("ae_glow_reveal", "ae-glow-reveal") and 0.0 <= dt_ent < 0.55:
            blur_r = (1.0 - kit.ease_out_expo(kit.clamp(dt_ent / 0.55))) * 9.0 * self.e.S
            if blur_r >= 0.5:
                sp = sp.filter(ImageFilter.GaussianBlur(radius=blur_r))
        elif ent_kind == "depth_focus" and 0.0 <= dt_ent < 0.44:
            blur_r = (1.0 - kit.ease_out_expo(kit.clamp(dt_ent / 0.44))) * 9.0 * self.e.S
            if blur_r >= 0.5:
                sp = sp.filter(ImageFilter.GaussianBlur(radius=blur_r))
        elif ent_kind in ("mask_rise", "ae_slide_up", "ae-slide-up") and 0.0 <= dt_ent < 0.44:
            sp = kit.masked_slide_up(sp, kit.clamp(dt_ent / 0.44), from_frac=0.92)
        elif ent_kind == "laser_reveal":
            sp = self._apply_laser_reveal(sp, t)
        # Live animated diagonal cinema light sweep (`assets/mg-kit/fx-light.js`) across metallic/glow titles
        if (self.d.get("light_sweep") or ent_kind in ("ae_glow_reveal", "ae-glow-reveal")) and 0.35 <= dt_ent <= 1.85:
            sw_p = kit.ease_in_out(kit.clamp((dt_ent - 0.35) / 1.35))
            sp = mg_text_fx.apply_light_sweep(sp, sw_p, intensity=float(self.d.get("sweep_intensity", 0.62)))
        elif ent_kind == "glitch_snap" and 0.0 <= dt_ent < 0.22:
            sh_px = max(2, int(round((1.0 - dt_ent / 0.22) * 10 * self.e.S)))
            arr_g = np.array(sp)
            if arr_g.shape[1] > sh_px * 2:
                out_g = arr_g.copy()
                out_g[:, :-sh_px, 0] = arr_g[:, sh_px:, 0]
                out_g[:, sh_px:, 2] = arr_g[:, :-sh_px, 2]
                sp = Image.fromarray(out_g)
        if reveal < 1:
            if ent_kind == "type":
                sp = kit.feathered_wipe(sp, round(reveal * 24) / 24, feather_px=max(2, int(4 * self.e.S)))
            elif ent_kind == "sketch_draw" or (ent_kind == "draw" and self.e.style_name in ("doodle", "hand_drawn", "crayon", "sketchbook", "whiteboard")):
                nib_col = self.look.get("accent", (200, 50, 27))
                sd_seed = zlib.crc32(str(self.d.get("name", self.slot or "sk")).encode()) % 97
                sp = kit.sketch_draw_reveal(sp, reveal, seed=sd_seed, S=self.e.S, nib_color=nib_col)
            else:
                sp = kit.feathered_wipe(sp, reveal, feather_px=max(6, int(24 * self.e.S)))
        base_w, base_h = sp.width, sp.height
        sx_sc = sy_sc = scale
        if ent_kind in ("squash_pop", "elastic_pop") and 0.0 < dt_ent < 0.54:
            sqx, sqy = kit.squash_stretch(kit.clamp(dt_ent / 0.54), intensity=float(self.d.get("squash", 0.065)))
            sx_sc *= sqx
            sy_sc *= sqy
        if t_ == "bigtext" and sp.width > 0:
            max_bt_w = float(int(0.90 * self.e.W))
            if sp.width * sx_sc > max_bt_w:
                cap_k = max_bt_w / float(sp.width * sx_sc)
                sx_sc *= cap_k
                sy_sc *= cap_k
        if sx_sc != 1.0 or sy_sc != 1.0 or rot:
            sp_resamp = Image.NEAREST if self.look.get("pixel") else Image.BICUBIC
            sp = sp.resize((max(1, int(sp.width * sx_sc)), max(1, int(sp.height * sy_sc))), sp_resamp)
            if rot:
                sp = sp.rotate(rot, expand=True, resample=sp_resamp)
        if self.d.get("tilt_3d"):
            spr_ck = (
                "spr",
                round(sx_sc, 3),
                round(rot, 2),
                bool(ent_kind == "laser_reveal" and dt_ent < 0.65),
                bool(b.get("sprite_b") is not None and t >= b.get("swap_t", 1e9)),
                int(round(reveal * 24)) if reveal < 1.0 else 24,
            )
            sp = self._apply_tilt_3d(sp, t, base_ck=spr_ck)
            base_w, base_h = sp.width, sp.height
        sp = kit.with_alpha(sp, op)
        lab = b.get("label")
        lab_h = lab.height + 10 * self.e.S if lab is not None else 0
        if b["anchor"] == "left":
            px, py = x + dx, y + (h - base_h) / 2 + dy
            if self.type == "kicker":
                py = y + h - base_h + dy
        else:
            px = x + (w - sp.width) / 2 + dx
            py = y + (h - lab_h - base_h) / 2 + dy - (sp.height - base_h) / 2
        jx, jy = self.jitter(t)
        # Subtle 2.5D multi-plane foreground parallax when the scene uses a living camera (z=1.15 vs bg z=1.0)
        sc_cam = self.sc.get("camera", "still")
        if sc_cam in ("breath", "punch_react", "dolly_drift", "parallax_drift") and self.type in ("asset", "photo", "state_swap"):
            p_z = float(self.d.get("parallax", 0.15))
            jx += math.sin(t * 0.52) * 5.0 * self.e.S * (1.0 + p_z)
            jy += math.cos(t * 0.41) * 3.5 * self.e.S * (1.0 + p_z)
        px, py = px + jx, py + jy
        if t_ == "bigtext" and sp.width <= int(0.90 * self.e.W):
            min_px = float(int(0.05 * self.e.W))
            max_px = float(int(0.95 * self.e.W) - sp.width)
            if max_px >= min_px:
                px = kit.clamp(px, min_px, max_px)
        cv.paste(sp, (int(px), int(py)), sp)

        # Optional comic impact burst rays ONLY when explicitly requested (`sparks: True`)
        if bool(self.d.get("sparks")):
            sp_start = 0.56 if ent_kind == "sketch_draw" else 0.06
            sp_dur = 0.44
            if sp_start <= dt_ent <= sp_start + sp_dur:
                sp_p = kit.clamp((dt_ent - sp_start) / sp_dur)
                sp_col = self.look.get("accent", (200, 50, 27))
                sp_seed = zlib.crc32(str(self.d.get("name", self.slot or "sp")).encode()) % 97
                kit.draw_doodle_sparks(
                    cv,
                    px + sp.width * 0.5,
                    py + sp.height * 0.5,
                    sp.width * 0.48,
                    sp.height * 0.48,
                    sp_p,
                    color=sp_col,
                    S=self.e.S,
                    seed=sp_seed,
                )

        # Modular assembly child parts dropping smoothly onto base asset
        if b.get("assembly"):
            for part in b["assembly"]:
                dt_p = t - part["t"]
                if dt_p < 0:
                    continue
                ee_p = kit.ease_out_back(kit.clamp(dt_p / 0.44), 1.15)
                op_p = kit.clamp(dt_p / 0.14) * op
                sp_p = kit.with_alpha(part["sprite"], op_p)
                off_x = part["offset"][0] * w
                off_y = part["offset"][1] * h
                d_from = part["from"]
                sx_p = sy_p = 0.0
                span = 68.0 * self.e.S
                if d_from == "top":
                    sy_p = -(1.0 - ee_p) * span
                elif d_from == "bottom":
                    sy_p = (1.0 - ee_p) * span
                elif d_from == "left":
                    sx_p = -(1.0 - ee_p) * span
                elif d_from == "right":
                    sx_p = (1.0 - ee_p) * span
                p_px = x + (w - sp_p.width) / 2 + off_x + sx_p + dx
                p_py = y + (h - lab_h - sp_p.height) / 2 + off_y + sy_p + dy
                cv.paste(sp_p, (int(p_px), int(p_py)), sp_p)

        # Tuk-Tuk 2-Image popout: vox_cutout hero lifting forward out of archival photo frame
        if b.get("popout") is not None:
            po = b["popout"]
            dt_po = t - po["t"]
            if dt_po >= 0:
                q_po = kit.ease_out_back(kit.clamp(dt_po / 0.42), 1.25)
                sc_po = 1.0 + 0.08 * q_po
                dy_po = -8.0 * self.e.S * q_po
                sp_po = po["sprite"]
                if abs(sc_po - 1.0) > 0.004:
                    sp_po = sp_po.resize((max(1, int(sp_po.width * sc_po)), max(1, int(sp_po.height * sc_po))), resamp)
                sp_po = kit.with_alpha(sp_po, kit.clamp(dt_po / 0.14) * op)
                po_x = x + (w - sp_po.width) / 2 + dx
                po_y = y + (h - lab_h - sp_po.height) / 2 + dy + dy_po
                cv.paste(sp_po, (int(po_x), int(po_y)), sp_po)

        # Animated hand-drawn contour trace around cutout
        if b.get("contour_trace") is not None:
            ct = b["contour_trace"]
            dt_ct = t - ct["t"]
            if dt_ct > 0:
                p_ct = kit.ease_out_cubic(kit.clamp(dt_ct / max(0.05, ct["dur"])))
                shifted = [(pt[0] + px, pt[1] + py) for pt in ct["pts"]]
                kit.draw_path(cv, shifted, p_ct, ct["color"], max(3, int(round(5 * self.e.S))))

        if lab is not None:
            lt = t - self.t_in - 0.25
            if lt > 0:
                lp = kit.ease_out_expo(kit.clamp(lt / 0.4))
                l2 = kit.with_alpha(lab.crop((0, 0, max(1, int(lab.width * lp)), lab.height)), op)
                cv.paste(l2, (int(x + (w - lab.width) / 2), int(y + h - lab.height)), l2)
        self.bbox = (px, py, sp.width, sp.height)
        acc = self.d.get("accent")
        if acc and t - self.t_in > 0.4:
            self._draw_accent(cv, t, acc, (x + (w - base_w) / 2, y + (h - lab_h - base_h) / 2, base_w, base_h))

    def _draw_accent(self, cv, t, kind, box):
        S = self.e.S
        p = kit.ease_out_expo(kit.clamp((t - self.t_in - 0.4) / 0.45))
        bx, by, bw, bh = box
        if kind == "burst":   # emphasis ticks OUTSIDE top-right corner, never over asset
            if not hasattr(self.e, "_burst_assets"):
                self.e._burst_assets = set()
            asset_key = (self.sc.get("id"), self.d.get("name", ""))
            if asset_key not in self.e._burst_assets:
                if len(self.e._burst_assets) >= 2:
                    return
                self.e._burst_assets.add(asset_key)
            cx, cy = bx + bw * 1.0, by + bh * 0.02
            col = self.look["accent"]
            for a, b_ in kit.burst_points(cx, cy, 30 * S, n=5, a0=-140, a1=20):
                a2 = (a[0] + (b_[0] - a[0]) * 1.9, a[1] + (b_[1] - a[1]) * 1.9)
                ImageDraw.Draw(cv).line([a, (a[0] + (a2[0] - a[0]) * p, a[1] + (a2[1] - a[1]) * p)],
                                        fill=tuple(col), width=max(4, int(8 * S)))
        elif kind in ("hand_oval", "circle"):
            ov_spec = self.d.get("_oval_color") or self.d.get("oval_color")
            if ov_spec == "yellow":
                ov_col = (238, 178, 20)
            elif ov_spec == "red":
                ov_col = (205, 42, 48)
            elif ov_spec:
                ov_col = self.col(ov_spec, "accent")
            else:
                ov_col = self.look["accent"]
            seed_ov = zlib.crc32(f"{self.sc.get('id')}|{self.d.get('name', self.d.get('text', ''))}".encode())
            kit.draw_hand_oval(cv, bx + bw / 2, by + bh / 2, bw * 0.54, bh * 0.54,
                               p, ov_col, max(3, int(6 * S)), seed=seed_ov)
        elif kind == "underline":
            kit.draw_path(cv, kit.squiggle(bx + bw * 0.1, bx + bw * 0.9, by + bh + 8 * S, 5 * S),
                          p, self.look["accent"], max(3, int(5 * S)))

    def _draw_callout(self, cv, t, b, x, y, w, h, scale, op):
        S = self.e.S
        tx, ty = self.d.get("point", (0.5, 0.4))
        tx, ty = tx * self.e.W, ty * self.e.H
        sp = b["sprite"]
        px = x + (w - sp.width) / 2
        py = y + (h - sp.height) / 2
        ax = px + sp.width if tx > px + sp.width else px
        ay = py + sp.height / 2
        lp = kit.ease_out_expo(kit.clamp((t - self.t_in) / 0.35))
        g = ImageDraw.Draw(cv)
        ex, ey = tx + (ax - tx) * lp, ty + (ay - ty) * lp
        g.line([tx, ty, ex, ey], fill=tuple(self.look["accent2"]), width=max(2, int(4 * S)))
        r = 9 * S
        g.ellipse([tx - r, ty - r, tx + r, ty + r], outline=tuple(self.look["accent2"]), width=max(2, int(4 * S)))
        if t - self.t_in > 0.25:
            pp = kit.ease_out_back(kit.clamp((t - self.t_in - 0.25) / 0.35))
            s2 = sp.resize((max(1, int(sp.width * (0.7 + 0.3 * pp))), max(1, int(sp.height * (0.7 + 0.3 * pp)))), Image.BILINEAR)
            s2 = kit.with_alpha(s2, op * kit.clamp((t - self.t_in - 0.25) / 0.12))
            cv.paste(s2, (int(px + (sp.width - s2.width) / 2), int(py + (sp.height - s2.height) / 2)), s2)

    def _build_chart(self, b, w, h, S, ink):
        """Horizontal bar chart: label above each bar, textured (screen-printed) bars, value after the bar."""
        d = self.d
        rows = d.get("rows") or []
        if not rows:
            b.update(rows=[], anchor="left", enter="none", rowh=h, bar_h=24)
            return
        rowh = h / len(rows)
        lab_size = min(44 * S, rowh * 0.30)
        bar_h = int(min(rowh * 0.40, 58 * S))
        vmax = d.get("max") or max(r["value"] for r in rows) * 1.08
        bar_w = int(w * 0.78)
        built = []
        for i, r in enumerate(rows):
            lab = kit.trim(kit.text_block(r["label"], "body", lab_size, ink, w, max_lines=1)[0])
            col = self.col(r.get("color"), d.get("color", "accent3"))
            length = max(2, int(bar_w * r["value"] / max(1e-5, vmax)))
            rng = collage.rng_for("bar", i, r["label"])
            tex = (collage.noise(length, bar_h, 11, rng, 15) + collage.noise(length, bar_h, 2.4, rng, 8))[..., None]
            arr = np.clip(np.array(col, np.float32) + tex, 0, 255).astype(np.uint8)
            bar = Image.fromarray(np.dstack([arr, np.full(arr.shape[:2], 255, np.uint8)]))
            val = kit.trim(kit.text_block(f"{r['value']:g}{r.get('suffix', d.get('suffix', ''))}", "headline",
                                          lab_size * 1.1, ink, w * 0.2, max_lines=1)[0])
            built.append((lab, bar, val, length))
        b.update(rows=built, anchor="left", enter="none", rowh=rowh, bar_h=bar_h)

    def _draw_chart(self, cv, t, x, y, w, h, op):
        b, S = self.build(), self.e.S
        rowh, bar_h = b["rowh"], b["bar_h"]
        for i, (lab, bar, val, length) in enumerate(b["rows"]):
            dt = t - self.d["rows"][i].get("_t", self.t_in + 0.35 * i)
            if dt < 0:
                continue
            y0 = y + i * rowh + (rowh - (lab.height + bar_h + 8 * S)) / 2
            a = kit.clamp(dt / 0.25) * op
            lab2 = kit.with_alpha(lab, a)
            cv.paste(lab2, (int(x), int(y0)), lab2)
            cl = max(1, int(length * kit.ease_out_expo(kit.clamp(dt / 0.9))))
            by = int(y0 + lab.height + 8 * S)
            seg = kit.with_alpha(bar.crop((0, 0, cl, bar_h)), a)
            cv.paste(seg, (int(x), by), seg)
            if dt > 0.9:
                v2 = kit.with_alpha(val, kit.clamp((dt - 0.9) / 0.3) * op)
                cv.paste(v2, (int(x + length + 14 * S), int(by + (bar_h - val.height) / 2)), v2)

    def _draw_timeline(self, cv, t, x, y, w, h, op):
        S, look = self.e.S, self.look
        pts = self.d.get("points") or []
        if not pts:
            return
        n = len(pts)
        g = ImageDraw.Draw(cv)
        ly = y + h * 0.5
        times = [pt.get("_t", self.t_in + i * 0.8) for i, pt in enumerate(pts)]
        xs = [x + w * (0.06 + 0.88 * i / max(1, n - 1)) for i in range(n)]
        cur = max([i for i, ti in enumerate(times) if ti <= t] or [0])
        p_line = kit.ease_out_expo(kit.clamp((t - self.t_in) / 0.8))
        g.line([x + w * 0.02, ly, x + w * 0.02 + (w * 0.96) * p_line, ly], fill=tuple(look["muted"]), width=max(2, int(4 * S)))
        prog_x = xs[cur] if t >= times[0] else x
        g.line([x + w * 0.02, ly, prog_x, ly], fill=tuple(look["accent"]), width=max(3, int(7 * S)))
        ink = self.e.ink(self.sc, t=self.t_in)
        hi_col = self._rich_accent(ink)
        for i, (px, ti, pt) in enumerate(zip(xs, times, pts)):
            if t < ti:
                continue
            q = kit.ease_out_back(kit.clamp((t - ti) / 0.35))
            r = (13 if i == cur else 9) * S * q
            g.ellipse([px - r, ly - r, px + r, ly + r], fill=tuple(look["accent"] if i == cur else ink))
            key = ("tl", i, i == cur)
            if key not in self.cache:
                yr, _ = kit.text_block(pt["label"], "display", 56 * S, hi_col if i == cur else ink, w / n * 1.1, max_lines=1, align="center")
                tx, _ = kit.text_block(pt.get("text", ""), "body", 30 * S, ink, w / n * 1.05, max_lines=2, align="center") if pt.get("text") else (None, None)
                self.cache[key] = (yr, tx)
            yr, tx = self.cache[key]
            a = kit.clamp((t - ti) / 0.3) * op
            yr2 = kit.with_alpha(yr, a)
            cv.paste(yr2, (int(px - yr.width / 2), int(ly - 20 * S - yr.height)), yr2)
            if tx is not None:
                tx2 = kit.with_alpha(tx, a)
                cv.paste(tx2, (int(px - tx.width / 2), int(ly + 16 * S)), tx2)


# ====================================================================== engine
class Engine:
    def __init__(self, edit="EDIT.json", scale=1.0):
        self.spec = json.load(open(edit, encoding="utf-8"))
        self.style_name = self.spec.get("style", "noir")
        self.look = dict(styles.get(self.style_name)["look"])
        # Universal Topic-Adaptive Typography (V4.4): pick distinct, topic-matched fonts per video/idea
        if self.spec.get("font_pack") != "style_default" and hasattr(styles, "resolve_topic_fonts"):
            _topic_parts = [str(self.spec.get("topic") or ""), str(self.spec.get("title") or "")]
            for _sc in (self.spec.get("scenes") or [])[:6]:
                for _it in (_sc.get("items") or []):
                    if _it.get("text"):
                        _topic_parts.append(str(_it["text"]))
            _topic_blob = " ".join(p for p in _topic_parts if p).strip()
            if self.spec.get("font_pack") or _topic_blob:
                _fpk, _fmap = styles.resolve_topic_fonts(
                    _topic_blob, style_name=self.style_name, font_pack=self.spec.get("font_pack")
                )
                self.font_pack = _fpk
                if self.spec.get("font_pack") or styles.canonical(self.style_name) in ("stickman", "finance", "documentary", "box"):
                    self.look.update(_fmap)
        self.aspect = os.environ.get("VOX_ASPECT") or self.spec.get("aspect", "16:9")
        bw, bh = (1080, 1920) if self.aspect == "9:16" else (1920, 1080)
        self.W, self.H = int(bw * scale) // 2 * 2, int(bh * scale) // 2 * 2
        self.S = min(self.W, self.H) / 1080.0
        self.fps = int(self.spec.get("fps", 24))
        # V4.3 Zero-Gap Voice-to-Asset Sync: default cue_lead=0.0 + exact frame-boundary snapping
        # guarantees 0.0ms visual-to-voice and visual-to-SFX offset (zero 80ms early drift).
        self.tl = Timeline(
            self.spec.get("words", "WORDS.tsv"),
            lead=float(self.spec.get("cue_lead", 0.0)),
            fps=self.fps,
        )
        self.audio = self.spec.get("audio") or next((a for a in ("mix.wav", "VO.wav") if os.path.exists(a)), None)
        self.dur = probe_duration(self.audio) if self.audio else 0.0
        self.dur = self.dur or float(self.spec.get("duration", 0.0)) or (self.tl.end() + 1.5)
        self.slots, self.cap_rect = layouts.table(self.aspect)
        self.warnings = []
        self.variety = variety.direct(self.spec, self.style_name, self.look)
        self.warnings += variety.warnings(self.variety)
        self.cast = character.load_cast(self.spec, find_image, self.warnings)
        self._bg_cache = {}
        self.scenes = self._plan()
        self._init_captions()

    def sub_time(self, cue, default, from_t):
        if not cue:
            return default
        keep = self.tl.ptr
        self.tl.ptr = next((k for k, w in enumerate(self.tl.words) if w[1] >= from_t - 0.01), keep)
        t = self.tl.resolve(cue, default, advance=False)
        self.tl.ptr = keep
        return t

    def _is_stage_3d(self, sc):
        return (sc.get("bg") in _CINEMA_3D_BGS) or bool(sc.get("stage_3d"))

    def _bg_is_dark(self, sc, bg_name=None, is_img=None):
        lk = sc.get("look", self.look)
        if is_img is None:
            is_img = bool(sc.get("bg_is_image"))
        if is_img:
            # Measure actual image luminance (cached) so bright illustrated/paper scenes get crisp DARK ink,
            # while dark/noir scenes still get crisp WHITE ink!
            img_name = sc.get("bg") if bg_name is None else bg_name
            if img_name and isinstance(img_name, str):
                cache_map = self.__dict__.setdefault("_img_dark_cache", {})
                if img_name not in cache_map:
                    is_dark_img = True
                    try:
                        p_im = self._resolve_bg_path(img_name) if hasattr(self, "_resolve_bg_path") else None
                        if not p_im:
                            for cand in (
                                img_name,
                                os.path.join("elements", "raw", img_name),
                                os.path.join("elements", "raw", img_name + ".jpg"),
                                os.path.join("elements", "raw", img_name + ".png"),
                                os.path.join("elements", "raw", img_name + ".webp"),
                            ):
                                if os.path.isfile(cand):
                                    p_im = cand
                                    break
                        if p_im and os.path.isfile(p_im):
                            with Image.open(p_im) as bi:
                                thumb = np.asarray(bi.convert("RGB").resize((64, 36), Image.BILINEAR), dtype=np.float32)
                                # Weight top 45% (title band) heavily alongside overall scene brightness
                                luma_all = 0.299 * thumb[:, :, 0] + 0.587 * thumb[:, :, 1] + 0.114 * thumb[:, :, 2]
                                luma_top = float(np.mean(luma_all[:16, :]))
                                luma_mid = float(np.mean(luma_all))
                                eff_luma = 0.65 * luma_top + 0.35 * luma_mid
                                is_dark_img = eff_luma < 152.0
                    except Exception:
                        is_dark_img = True
                    cache_map[img_name] = is_dark_img
                return cache_map[img_name]
            return True
        if bg_name is None and isinstance(sc.get("stage_3d"), dict):
            s3_mode = str(sc["stage_3d"].get("mode", "")).strip().lower()
            if s3_mode == "dark":
                return True
            if s3_mode == "light":
                return False
        name = sc.get("bg", "auto") if bg_name is None else bg_name
        eff = lk.get("bg_kind", "paper") if name == "auto" else name
        if eff in ("vox_sky_dark", "finance_obsidian", "cinema_3d_dark") or eff in collage.DARK_KINDS:
            return True
        if eff == "cinema_3d_light" or eff in _LIGHT_PROC_BGS:
            return False
        if eff in ("paper", "plain", "grain", "grid", "gradient_card", "stickman_card"):
            pv = lk.get("paper")
            if eff == "stickman_card":
                base_col = lk.get("card_in", lk.get("bg", (252, 249, 238)))
            else:
                base_col = pv if (isinstance(pv, (tuple, list)) and len(pv) >= 3) else lk.get("bg", (240, 236, 228))
            if isinstance(base_col, (tuple, list)) and len(base_col) >= 3:
                return sum(tuple(base_col)[:3]) < 384
            return False
        return False

    def _resolve_scene_look(self, sd, bg, scene_index=0):
        """Merge dual-surface LOOK_PRESETS (finance_slate / editorial_cream / archival_linen / vox_sky_* /
        stickman presets) and enforce light/dark ink safety so widgets never draw white-on-cream."""
        look = dict(self.look)
        if sd.get("font_pack") and hasattr(styles, "resolve_topic_fonts"):
            _, _sc_fmap = styles.resolve_topic_fonts("", style_name=self.style_name, font_pack=sd.get("font_pack"))
            look.update(_sc_fmap)
        canon = styles.canonical(self.style_name)
        preset_cand = (
            sd.get("look_preset")
            or sd.get("preset")
            or sd.get("vox_mode")
            or sd.get("mode")
            or self.spec.get("look_preset")
            or self.spec.get("preset")
            or self.spec.get("vox_mode")
            or self.spec.get("mode")
        )

        # 1. Delegate to styles.resolve_scene_look(...) if present
        if hasattr(styles, "resolve_scene_look"):
            try:
                resolved = styles.resolve_scene_look(
                    self.style_name,
                    look,
                    bg_name=bg,
                    preset_name=preset_cand,
                    scene_index=scene_index,
                )
                if isinstance(resolved, dict):
                    look.update(resolved)
            except Exception:
                pass

        # 2. Directly merge LOOK_PRESETS from styles.SPECS or loaded style module (fallback / belt-and-suspenders)
        presets = None
        for sk in (canon, self.style_name):
            sp_d = styles.SPECS.get(sk)
            if isinstance(sp_d, dict) and isinstance(sp_d.get("LOOK_PRESETS"), dict):
                presets = sp_d["LOOK_PRESETS"]
                break
        if presets is None:
            for mname, mod in list(sys.modules.items()):
                if mname.startswith("deepesh_style_") and mod is not None:
                    m_canon = getattr(mod, "NAME", None)
                    m_aliases = getattr(mod, "ALIASES", ())
                    if (m_canon in (canon, self.style_name) or self.style_name in m_aliases) and isinstance(getattr(mod, "LOOK_PRESETS", None), dict):
                        presets = mod.LOOK_PRESETS
                        break
        if isinstance(presets, dict) and not hasattr(styles, "resolve_scene_look"):
            for cand in (preset_cand, bg):
                if isinstance(cand, str) and cand in presets and isinstance(presets[cand], dict):
                    look.update(presets[cand])
                    break

        # 3. Safety net: light procedural surface with inherited dark look -> switch bg/panel/ink/muted to crisp light theme
        if bg in _LIGHT_PROC_BGS:
            cur_bg = look.get("bg", (247, 243, 235))
            if isinstance(cur_bg, (tuple, list)) and len(cur_bg) >= 3 and sum(tuple(cur_bg)[:3]) < 384:
                light_rgb = _LIGHT_PROC_BGS[bg]
                look["bg"] = light_rgb
                look["bg_kind"] = bg
                look["ink"] = (22, 24, 30)
                look["muted"] = (92, 96, 108)
                look["panel"] = (255, 253, 248, 244)
                look["paper"] = True
        elif bg in _DARK_PROC_BGS:
            cur_bg = look.get("bg", (15, 23, 42))
            if isinstance(cur_bg, (tuple, list)) and len(cur_bg) >= 3 and sum(tuple(cur_bg)[:3]) >= 384:
                dark_rgb = _DARK_PROC_BGS[bg]
                look["bg"] = dark_rgb
                look["bg_kind"] = bg
                look["ink"] = (245, 247, 250)
                look["muted"] = (148, 163, 184)
                look["panel"] = (22, 32, 51, 240)
                look["paper"] = False

        # 4. Explicit per-scene accent overrides win
        for k in ("accent", "accent2", "accent3"):
            if sd.get(k):
                v = sd[k]
                look[k] = tuple(int(v.lstrip("#")[j:j + 2], 16) for j in (0, 2, 4)) if isinstance(v, str) else tuple(v)
        return look

    def ink(self, sc, t=None):
        """Text colour drawn straight on the background: switches dark ink -> crisp light ink
        on ALL collage.DARK_KINDS + image backgrounds + dark bg_to crossfades, and light ink -> dark ink on paper."""
        lk = sc.get("look", self.look)
        ink = tuple(lk["ink"][:3])
        bg_dark = self._bg_is_dark(sc)
        bg_to = sc.get("bg_to")
        to_dark = bool(bg_to) and self._bg_is_dark(sc, bg_to, bool(sc.get("bg_to_is_image")))
        if t is not None and bg_to is not None:
            fade_t = sc.get("_bg_fade_t", sc.get("t0", 0.0))
            active_dark = to_dark if t >= fade_t else bg_dark
        else:
            active_dark = bg_dark or to_dark
        if active_dark and sum(ink) < 384:
            return (246, 244, 238)
        if not active_dark and sum(ink) >= 384:
            return (24, 22, 20)
        return ink

    def _letterbox_for(self, sc):
        lb = float(self.look.get("letterbox", 0) or 0)
        if not lb or self.aspect != "16:9":
            return 0.0
        if sc["bg_is_image"] or self._bg_is_dark(sc) or sc.get("_depth") is not None:
            return lb
        return 0.0

    def px(self, r):
        lb = self.look.get("letterbox", 0) if self.aspect == "16:9" else 0
        if lb:  # squeeze slots into the picture area between cinema bars
            r = (r[0], lb + r[1] * (1 - 2 * lb), r[2], r[3] * (1 - 2 * lb))
        return (r[0] * self.W, r[1] * self.H, r[2] * self.W, r[3] * self.H)

    # ------------------------------------------------------------------ plan
    def _plan(self):
        raw_scenes = self.spec.get("scenes") or []
        if not raw_scenes:
            self.warnings.append("EDIT.json has no scenes -- using blank fallback scene")
            fallback_lay = "hero" if "hero" in self.slots else next(iter(self.slots))
            return [{
                "look": dict(self.look), "i": 0, "id": "01", "t0": 0.0, "t1": max(1.0, self.dur),
                "bg": "auto", "bg_is_image": False, "bg_to": None, "bg_to_is_image": False,
                "layout": fallback_lay, "camera": "still", "transition": "cut", "captions": True,
                "raw_items": [], "items": [], "raw_cuts": [], "cuts": [(0.0, (0.0, 0.0, 1.0, 1.0))],
                "stage": None, "fx": None,
            }]
        scenes = []
        n_sc = max(1, len(raw_scenes))
        prev_t0 = 0.0
        for i, sd in enumerate(raw_scenes):
            raw_at = sd.get("at")
            if raw_at is None and sd.get("line") is not None:
                raw_at = f"@{sd['line']}"
            default_t0 = round(self.dur * i / n_sc, 2)
            t0 = 0.0 if i == 0 else self.tl.resolve(raw_at, default=default_t0, min_time=prev_t0)
            if i > 0 and (t0 is None or t0 <= prev_t0):
                t0 = min(self.dur - 0.5 * (n_sc - i), max(prev_t0 + 1.2, default_t0))
                self.warnings.append(f"scene {sd.get('id', i + 1)}: cue {raw_at!r} auto-aligned to {t0:.2f}s")
            prev_t0 = t0
            layout = sd.get("layout", "hero")
            own = f"{styles.canonical(self.style_name)}.{layout}"
            if "." not in layout and own in self.slots:
                layout = own
            if layout not in self.slots:
                self.warnings.append(f"scene {i + 1}: unknown layout {layout!r} -> 'hero'")
                layout = "hero"
            cam_sd = sd.get("camera")
            is_d25 = (
                depth25d.is_depth_scene(sd)
                or bool(sd.get("depth_25d"))
                or bool(sd.get("diorama_3d"))
                or bool(sd.get("diorama_layers"))
                or bool(sd.get("diorama"))
                or cam_sd in _DEPTH_CAMERA_MODES
            )
            stage = None if is_d25 else sd.get("stage", {} if layout == "stage" else None)
            bg = sd.get("bg", "stage" if stage is not None else "auto")
            bg_is_image = bool(find_image(bg)) if not _is_proc_bg_name(bg) and stage is None else False
            if is_d25 and not bg_is_image and bg not in _LIGHT_PROC_BGS:
                d_cfg = depth25d.get_depth_config(sd) or (sd.get("depth_25d") if isinstance(sd.get("depth_25d"), dict) else None) or (sd.get("diorama_3d") if isinstance(sd.get("diorama_3d"), dict) else None) or {}
                if d_cfg.get("layers_dir") or d_cfg.get("layers") or d_cfg.get("hero_cutout") or sd.get("diorama_layers") or find_image(d_cfg.get("src") or bg):
                    bg_is_image = True
            if stage is None and not is_d25 and not _is_proc_bg_name(bg) and not bg_is_image:
                self.warnings.append(f"scene {i + 1}: background image {bg!r} missing -> procedural")
            bg_to = sd.get("bg_to")
            bg_to_is_image = bool(find_image(bg_to)) if (bg_to and not _is_proc_bg_name(bg_to)) else False
            look = self._resolve_scene_look(sd, bg, scene_index=i)
            # Auto-derive stickman_card palette from the video's scene images so text/collage cards harmonize with the whole film!
            if bg == "stickman_card":
                pf_src = sd.get("palette_from") or self.spec.get("palette_from")
                has_explicit_preset = bool(sd.get("preset") or sd.get("look_preset"))
                if pf_src and pf_src != "auto":
                    pf_path = find_image(pf_src)
                elif pf_src == "auto" or not has_explicit_preset:
                    pf_path = None
                    raw_all = self.spec.get("scenes", [])
                    for dist in range(0, len(raw_all)):
                        for j in (i - dist, i + dist):
                            if 0 <= j < len(raw_all):
                                cand_bg = raw_all[j].get("bg", "")
                                if cand_bg and not _is_proc_bg_name(cand_bg):
                                    hit = find_image(cand_bg)
                                    if hit:
                                        pf_path = hit
                                        break
                        if pf_path:
                            break
                else:
                    pf_path = None
                if pf_path:
                    derived = collage.derive_card_palette(pf_path, prefer_dark=sd.get("palette_dark"))
                    if derived:
                        look = dict(look, **derived)
            eff_cam = sd.get("camera", look.get("camera", self.look["camera"]) if bg_is_image else "still")
            if eff_cam in _DEPTH_CAMERA_MODES:
                is_d25 = True
            sc_rec = {
                "look": look, "i": i, "id": sd.get("id", f"{i + 1:02d}"), "t0": t0,
                "_raw_at": raw_at,
                "bg": bg, "bg_is_image": bg_is_image,
                "bg_to": bg_to, "bg_to_is_image": bg_to_is_image,
                "bg_fade_at": sd.get("bg_fade_at"),
                "bg_fade_dur": float(sd.get("bg_fade_dur", 0.50)),
                "raw_bg_events": sd.get("bg_events") or [],
                "layout": layout, "camera": eff_cam,
                "transition": sd.get("transition", self.look["transition"]) if i else "cut",
                "captions": sd.get("captions", True), "raw_items": sd.get("items", []), "items": [],
                "raw_cuts": sd.get("cuts", []), "stage": stage, "fx": sd.get("fx"),
                "atmosphere": sd.get("atmosphere"),
                "stage_3d": sd.get("stage_3d"),
                "bg_blur": sd.get("bg_blur", False),
                "bg_focus": sd.get("bg_focus", False),
                "auto_punch_in": sd.get("auto_punch_in", self.spec.get("auto_punch_in", False)),
                "_is_depth25d": is_d25,
            }
            for dk in _DEPTH_SCENE_KEYS:
                if dk in sd:
                    sc_rec[dk] = sd[dk]
            if is_d25:
                if not depth25d.is_depth_scene(sc_rec):
                    if isinstance(sd.get("depth_25d"), dict):
                        sc_rec["depth25d"] = dict(sd["depth_25d"])
                    elif isinstance(sd.get("diorama_3d"), dict):
                        sc_rec["depth25d"] = dict(sd["diorama_3d"])
                    elif isinstance(sd.get("diorama"), dict):
                        sc_rec["depth25d"] = dict(sd["diorama"])
                    else:
                        sc_rec["depth25d"] = {}
                if isinstance(sc_rec.get("depth25d"), dict):
                    if sd.get("diorama_layers") and "layers" not in sc_rec["depth25d"]:
                        sc_rec["depth25d"]["layers"] = sd["diorama_layers"]
                    if sd.get("depth_preset") and "preset" not in sc_rec["depth25d"]:
                        sc_rec["depth25d"]["preset"] = sd["depth_preset"]
                    if isinstance(sd.get("camera_3d"), str) and "preset" not in sc_rec["depth25d"]:
                        sc_rec["depth25d"]["preset"] = sd["camera_3d"]
                    elif isinstance(sd.get("camera_3d"), dict):
                        for ck_3d, cv_3d in sd["camera_3d"].items():
                            sc_rec["depth25d"].setdefault(ck_3d, cv_3d)
                    if sd.get("stops") and "stops" not in sc_rec["depth25d"]:
                        sc_rec["depth25d"]["stops"] = sd["stops"]
                if sd.get("stage") is not None:
                    sc_rec["stage"] = sd["stage"]
            scenes.append(sc_rec)
        for a, b in zip(scenes, scenes[1:]):
            if b["t0"] <= a["t0"]:
                b["t0"] = a["t0"] + 1.0
            a["t1"] = b["t0"]
        scenes[-1]["t1"] = max(scenes[-1]["t0"] + 1.0, self.dur)

        # Resolve cuts, auto_punch_in, bg_to / bg_events, and DepthStage
        for sc in scenes:
            sc["cuts"] = [(sc["t0"], (0.0, 0.0, 1.0, 1.0))]
            for c in sc["raw_cuts"]:
                tc = self.sub_time(c.get("at"), None, sc["t0"])
                if tc is None or not (sc["t0"] < tc < sc["t1"]):
                    self.warnings.append(f"scene {sc['id']}: cut at {c.get('at')!r} is outside the scene")
                    continue
                sc["cuts"].append((tc, self._cut_rect(c)))
            # Word-synced auto_punch_in: subtle 1.24x quintic punch-in on long image scenes with no explicit cuts
            if sc["auto_punch_in"] and sc["bg_is_image"] and not sc["raw_cuts"] and (sc["t1"] - sc["t0"]) > 3.8 and not sc["_is_depth25d"]:
                mid_t = sc["t0"] + (sc["t1"] - sc["t0"]) * 0.48
                cand_words = [w[1] for w in self.tl.words if sc["t0"] + 1.2 <= w[1] <= sc["t1"] - 1.2]
                punch_t = min(cand_words, key=lambda wt: abs(wt - mid_t)) if cand_words else mid_t
                sz = 1.0 / 1.24
                fx, fy = 0.5, 0.46
                x0 = min(max(0.0, fx - sz / 2), 1.0 - sz)
                y0 = min(max(0.0, fy - sz / 2), 1.0 - sz)
                sc["cuts"].append((punch_t, (x0, y0, x0 + sz, y0 + sz)))
            sc["cuts"].sort()

            # Resolve bg_to / bg_events crossfades
            if sc["bg_to"]:
                default_ft = sc["t0"] + (sc["t1"] - sc["t0"]) * 0.50
                sc["_bg_fade_t"] = self.sub_time(sc["bg_fade_at"], default_ft, sc["t0"])
            sc["_bg_events"] = []
            for ev in sc["raw_bg_events"]:
                if isinstance(ev, dict) and ev.get("bg"):
                    ev_t = self.sub_time(ev.get("at"), sc["t0"] + (sc["t1"] - sc["t0"]) * 0.5, sc["t0"])
                    ev_bg = ev["bg"]
                    sc["_bg_events"].append({
                        "bg": ev_bg, "is_image": bool(find_image(ev_bg)) if not _is_proc_bg_name(ev_bg) else False,
                        "t": ev_t, "dur": float(ev.get("dur", 0.50)),
                    })
            sc["_bg_events"].sort(key=lambda e_: e_["t"])

            # Attach True 2.5D/3D DepthStage (resolving any voice-cued diorama stops[].at to 0ms exact timestamps!)
            if sc["_is_depth25d"]:
                d25_cfg = sc.get("depth25d") if isinstance(sc.get("depth25d"), dict) else (
                    sc.get("diorama_3d") if isinstance(sc.get("diorama_3d"), dict) else None
                )
                if isinstance(d25_cfg, dict) and isinstance(d25_cfg.get("stops"), list):
                    sc_dur = max(0.1, sc["t1"] - sc["t0"])
                    resolved_stops = []
                    for st_i, st in enumerate(d25_cfg["stops"]):
                        if not isinstance(st, dict):
                            resolved_stops.append(st)
                            continue
                        st_copy = dict(st)
                        if st_copy.get("at") is not None and st_copy.get("t") is None:
                            t_abs = self.tl.resolve_in_window(
                                st_copy["at"], sc["t0"], sc["t1"],
                                default=sc["t0"] + sc_dur * (st_i / max(1, len(d25_cfg["stops"]) - 1)),
                                advance=False,
                            )
                            st_copy["t"] = round(kit.clamp((t_abs - sc["t0"]) / sc_dur, 0.0, 1.0), 4)
                        resolved_stops.append(st_copy)
                    d25_cfg["stops"] = resolved_stops
                sc["_depth"] = depth25d.DepthStage(self, sc, find_image)

        boxes, nbox = self.look.get("boxes", ["pill"]), 0
        for sc in scenes:
            for d in sc["raw_items"]:
                if d.get("type") == "keyword":
                    d["_variant"] = nbox
                    if not d.get("box"):
                        d["_auto_box"] = boxes[nbox % len(boxes)]
                    nbox += 1
            # Lock timeline pointer cleanly to the scene's own line (if @NN) or exact t0
            _sc_at = str(sc.get("_raw_at") or "").strip()
            _ptr_set = False
            if _sc_at.startswith("@"):
                _lid_tok = re.split(r"[+-]", _sc_at[1:].strip(), maxsplit=1)[0].strip()
                for k, w in enumerate(self.tl.words):
                    if w[0] == _lid_tok or (_lid_tok.isdigit() and w[0].isdigit() and int(w[0]) == int(_lid_tok)):
                        self.tl.ptr = k
                        _ptr_set = True
                        break
            if not _ptr_set:
                self.tl.ptr = next((k for k, w in enumerate(self.tl.words) if w[1] >= sc["t0"] - (0.5 / max(1, self.fps))), 0)
            slots = self.slots[sc["layout"]]
            occupied = {}
            auto_items = []
            n_actors = sum(1 for d in sc["raw_items"] if d.get("type") == "character")
            if n_actors > 1:
                for d in sc["raw_items"]:
                    if d.get("type") == "character":
                        d["_height"] = (0.62 if self.aspect == "9:16" else 0.86)
            sc_spoken = self.tl.scene_words(sc["t0"], sc["t1"]) if hasattr(self.tl, "scene_words") else []
            sc_word_ts = [wt[0] for wt in sc_spoken if sc["t0"] + 0.25 <= wt[0] <= sc["t1"] - 0.65]
            uncued_sec = 0
            for n, d in enumerate(sc["raw_items"]):
                if d.get("_skip"):
                    continue
                it = character.CharacterItem(d, sc, self) if d.get("type") == "character" else Item(d, sc, self)
                raw_item_at = it.d.get("at")
                if raw_item_at not in (None, "", "-"):
                    it.t_in = self.tl.resolve_in_window(raw_item_at, sc["t0"], sc["t1"], default=sc["t0"])
                elif n == 0 or (n == 1 and (it.z() < 0 or it.type in (
                    "asset", "photo", "title", "odometer", "spline_chart", "bar_chart",
                    "psychology_meter", "balance_scale", "kpi_ring", "calc_card",
                ))):
                    # Zero-millisecond gap law: primary visual & hero asset fire on exact voice onset (0ms lag)!
                    it.t_in = sc["t0"]
                else:
                    # Snap uncued secondary items directly onto real spoken word onsets inside this scene
                    uncued_sec += 1
                    if sc_word_ts:
                        idx_w = min(len(sc_word_ts) - 1, int(round(uncued_sec * len(sc_word_ts) / max(2, len(sc["raw_items"]) - 1))))
                        it.t_in = sc_word_ts[idx_w]
                    else:
                        it.t_in = min(sc["t1"] - 0.55, sc["t0"] + 0.24 * uncued_sec)
                if not (sc["t0"] - 0.01 <= it.t_in < sc["t1"]):
                    self.warnings.append(
                        f"scene {sc['id']}: {it.type} {it.d.get('text', it.d.get('name', ''))!r} "
                        f"cue at {it.t_in:.2f}s is outside the scene ({sc['t0']:.2f}-{sc['t1']:.2f}s)"
                    )
                    it.t_in = min(max(it.t_in, sc["t0"]), sc["t1"] - 0.3)

                if it.type == "kicker" and it.d.get("design") and it.d["design"] not in kit.KICKER_VARIANTS:
                    self.warnings.append(
                        f"scene {sc['id']}: kicker design {it.d['design']!r} unknown "
                        f"(use {', '.join(kit.KICKER_VARIANTS)}) -> 'bar'"
                    )
                    it.d["design"] = "bar"
                # Resolve sub-cues searching forward from this item
                sub_list = (
                    it.d.get("items", []) if it.type == "list"
                    else it.d.get("points", []) if it.type == "timeline"
                    else it.d.get("rows", []) if it.type == "chart"
                    else []
                )
                for k, sub in enumerate(sub_list):
                    if isinstance(sub, dict):
                        sub["_t"] = self.sub_time(sub.get("at"), it.t_in + k * 0.6, it.t_in)
                if it.type == "redact":
                    it.d["_reveal"] = self.sub_time(it.d.get("reveal"), it.t_in + 0.8, it.t_in)
                if it.d.get("color_wipe"):
                    cw = it.d["color_wipe"]
                    cw_at = cw.get("at") if isinstance(cw, dict) else None
                    it.d["_wipe_t"] = self.sub_time(cw_at, it.t_in + 0.20, it.t_in)
                if it.d.get("contour_trace"):
                    ct = it.d["contour_trace"]
                    ct_at = ct.get("at") if isinstance(ct, dict) else None
                    it.d["_contour_t"] = self.sub_time(ct_at, it.t_in + 0.15, it.t_in)
                sw = it.d.get("swap") or it.d.get("state_swap")
                if isinstance(sw, dict):
                    it.d["_swap_t"] = self.sub_time(sw.get("at"), min(sc["t1"] - 0.35, it.t_in + 0.75), it.t_in)
                po = it.d.get("popout")
                if isinstance(po, dict):
                    it.d["_popout_t"] = self.sub_time(po.get("at"), min(sc["t1"] - 0.35, it.t_in + 0.45), it.t_in)
                if isinstance(it.d.get("assembly"), list):
                    for idx_a, part in enumerate(it.d["assembly"]):
                        if isinstance(part, dict):
                            part["_t"] = self.sub_time(part.get("at"), it.t_in + 0.25 * (idx_a + 1), it.t_in)

                until = self.tl.resolve(it.d.get("until"), None, advance=False) if it.d.get("until") else None
                it.t_out = until if until else sc["t1"] + TRANS_D
                it.exit = bool(until)

                if it.type in OVERLAYS:
                    if it.d.get("slot") and it.d["slot"] in slots:
                        it.slot = it.d["slot"]
                        it.rect = self.px(slots[it.slot])
                    sc["items"].append(it)
                    continue

                if it.d.get("slot") == "auto":
                    it.slot = "auto"
                    auto_items.append(it)
                    sc["items"].append(it)
                    continue

                pref_slots = layouts.PREFER.get(it.type) or _WIDGET_PREFER_FALLBACK.get(it.type, [])
                cands = [it.d["slot"]] if it.d.get("slot") else [s for s in pref_slots if s in slots and slots[s][2] > 0]
                if not cands and it.type == "character":
                    self.warnings.append(f"scene {sc['id']}: layout {sc['layout']!r} has no 'cast' slot -- character placed in default zone")
                    it.rect = self.px((0.66, 0.14, 0.31, 0.625) if self.aspect == "16:9" else (0.10, 0.45, 0.80, 0.24))
                    it.resolve()
                    sc["items"].append(it)
                    continue
                if not cands:
                    self.warnings.append(f"scene {sc['id']}: no slot for {it.type} in layout {sc['layout']!r}")
                    continue
                if cands[0] not in slots:
                    self.warnings.append(f"scene {sc['id']}: slot {cands[0]!r} not in layout {sc['layout']!r} (has {', '.join(slots)})")
                    continue
                chosen = next((s for s in cands if not any(o.alive(it.t_in) and o.z() == it.z() for o in occupied.get(s, []))), cands[0])
                if it.type == "character":
                    pass
                elif it.type not in ("block", "cross", "bigtext") and it.z() >= 0:
                    for o in occupied.get(chosen, []):
                        if o.alive(it.t_in) and o.z() == it.z():
                            o.t_out, o.exit = it.t_in + 0.05, True
                    occupied.setdefault(chosen, []).append(it)
                it.slot, it.rect = chosen, self.px(slots[chosen])
                if it.type == "character":
                    it.resolve()
                sc["items"].append(it)

            # Face-safe auto placement for slot: "auto" items via kit.autoplace_rect + kit.separate_rects
            if auto_items:
                bg_im = self._bg_base(sc, (0.0, 0.0, 1.0, 1.0))
                occ_rects = [o.rect for o in sc["items"] if o.rect is not None and o.slot != "auto" and o.type not in OVERLAYS]
                placed = []
                for it in auto_items:
                    sf = it.d.get("size_frac")
                    if isinstance(sf, (list, tuple)) and len(sf) >= 2:
                        bw, bh = self.W * float(sf[0]), self.H * float(sf[1])
                    elif it.type in ("asset", "photo", "spline_chart", "bar_chart", "bar_race", "calc_card", "bento_card", "stat_card", "kpi_ring", "psychology_meter", "balance_scale", "odometer", "clock", "pie"):
                        bw, bh = self.W * (0.36 if self.aspect == "16:9" else 0.56), self.H * (0.36 if self.aspect == "16:9" else 0.24)
                    else:
                        bw, bh = self.W * (0.34 if self.aspect == "16:9" else 0.62), self.H * (0.14 if self.aspect == "16:9" else 0.09)
                    ax, ay = kit.autoplace_rect(bg_im, bw, bh, margin=0.075, safe_top=0.10, safe_bot=0.76, occupied=occ_rects + placed)
                    placed.append((ax, ay, bw, bh))
                mx = int(self.W * 0.075)
                bounds = (mx, int(self.H * 0.10), self.W - mx, int(self.H * 0.76))
                sep = kit.separate_rects(placed, bounds, pad=max(12, int(18 * self.S)))
                for it, r_sep in zip(auto_items, sep):
                    it.rect = tuple(float(v) for v in r_sep)

            if sc["stage"] is not None and sc.get("_depth") is None:
                sc["_stage"] = character.Stage(self, sc, find_image)
                chars = [i for i in sc["items"] if i.type == "character"]
                want = sc["stage"].get("track", chars[0].d.get("cast") if chars else None)
                tr = next((i for i in chars if i.d.get("cast") == want), None)
                if tr is not None and want is not False:
                    sc["_stage"].track(tr)
                    for o in chars:
                        o.camx = sc["_stage"].cam_at
        self._audit_vox_quality(scenes)
        self._audit_anti_repetition(scenes)
        return scenes

    def _audit_vox_quality(self, scenes):
        """Hard Vox Dummy-Void Quality Gate: catch banned legacy shapes, empty floating-cutout voids,
        and deprecated `box` captions before rendering."""
        if styles.canonical(self.style_name) not in ("documentary", "vox", "box"):
            return
        void_bgs = {"vox_sky_white", "vox_sky_dark", "archival_linen", "dark", "paper"}
        cutout_types = {"asset", "state_swap", "color_wipe"}
        rich_data_types = {"chart", "spline_chart", "bar_chart", "bar_race", "timeline"}
        for sc in scenes:
            sid = sc.get("id", "?")
            raw_items = [d for d in (sc.get("raw_items") or []) if isinstance(d, dict)]
            has_depth = bool(sc.get("_is_depth25d") or sc.get("_depth") is not None)
            bg_low = str(sc.get("bg") or "").strip().lower()
            for it in raw_items:
                itype = str(it.get("type") or "").strip().lower()
                shape = str(it.get("shape") or "").strip().lower()
                frame = str(it.get("frame") or "").strip().lower()
                if itype == "block" and shape in ("cone", "ring"):
                    self.warnings.append(
                        f"VOX QUALITY VIOLATION [scene {sid}]: banned legacy dummy shape block(shape={shape!r}) "
                        "-- replace arch_orb/light_cone with a full-bleed multi-plane diorama_3d world"
                    )
                if frame in ("paper_fade", "torn"):
                    self.warnings.append(
                        f"VOX QUALITY VIOLATION [scene {sid}]: banned legacy frame={frame!r} on {itype or 'item'} "
                        "-- ground photorealistic layers inside diorama_3d instead of cropped/torn boxes"
                    )
            if bg_low in void_bgs and not sc.get("bg_is_image") and not has_depth:
                itypes = [str(it.get("type") or "").strip().lower() for it in raw_items]
                has_cutout = any(t in cutout_types for t in itypes)
                has_data = any(t in rich_data_types for t in itypes)
                if has_cutout and not has_data:
                    self.warnings.append(
                        f"VOX QUALITY VIOLATION [scene {sid}]: bare empty procedural void bg={sc.get('bg')!r} "
                        "without diorama_3d/depth25d and with floating cutout(s) "
                        "-- wrap scene in multi-plane diorama_3d (clouds + horizon + landmark + hero + fg bokeh)"
                    )
        if styles.canonical(self.style_name) == "noir":
            raw_cap = str(self.spec.get("captions", "auto") or "").strip().lower()
            if raw_cap not in ("auto", "movie_sub", "off", "none", "false"):
                self.warnings.append(
                    f"NOIR QUALITY VIOLATION: captions={raw_cap!r} is banned for Film-Level Cinema "
                    "-- use \"captions\": \"movie_sub\" (subtle movie subtitles) or \"off\""
                )
            prev_ncam = None
            prev_ntr = None
            for sc in self.scenes:
                sid = sc.get("id", sc.get("i", "?"))
                lay = str(sc.get("layout") or "")
                ncam = str(sc.get("camera") or "")
                ntr = str(sc.get("transition") or "")
                if prev_ncam and ncam == prev_ncam and not sc.get("_is_depth25d"):
                    self.warnings.append(
                        f"NOIR QUALITY VIOLATION [scene {sid}]: consecutive repeated camera={ncam!r} -- rotate slides, 3D depth25d, rise, parallax_drift!"
                    )
                if prev_ntr and ntr == prev_ntr and ntr != "cut":
                    self.warnings.append(
                        f"NOIR QUALITY VIOLATION [scene {sid}]: consecutive repeated transition={ntr!r} -- rotate smooth_glide/anamorphic_wipe/film_burn/iris_wipe/swish_wipe/dip!"
                    )
                if sc.get("raw_cuts"):
                    self.warnings.append(
                        f"NOIR QUALITY VIOLATION [scene {sid}]: mid-scene zoom-pumping cuts={len(sc['raw_cuts'])} banned -- use ONE smooth 3D/slide motion per scene!"
                    )
                prev_ncam = ncam
                prev_ntr = ntr
                if lay in ("era_card", "redacted_statement", "cold_open") and sc.get("captions", True):
                    self.warnings.append(
                        f"NOIR QUALITY VIOLATION [scene {sid}]: captions must be false on {lay!r} theatrical cards"
                    )
                for it in sc.get("raw_items") or []:
                    if not isinstance(it, dict):
                        continue
                    if str(it.get("frame") or "").lower() == "polaroid":
                        self.warnings.append(
                            f"NOIR QUALITY VIOLATION [scene {sid}]: white 'polaroid' box banned -- use frame='cinema_plate' + match_bg=true"
                        )
                    txt_v = str(it.get("text") or "")
                    if "//" in txt_v or "~" in txt_v:
                        self.warnings.append(
                            f"NOIR QUALITY VIOLATION [scene {sid}]: AI slash '//' or underline '~' in {txt_v!r} -- use clean '·' middot & sculpted 3D glow"
                        )

    def _audit_anti_repetition(self, scenes):
        """Hard Anti-Repetition Quality Gate (ALL 6 styles): catch back-to-back repeated
        transitions, repeated camera/diorama moves, and 3-in-a-row primary item entrances."""
        if not scenes or len(scenes) < 2:
            return
        st_canon = styles.canonical(self.style_name)

        def _cam_signature(sc):
            d3 = sc.get("diorama_3d") if isinstance(sc.get("diorama_3d"), dict) else None
            if d3 is None and isinstance(sc.get("depth25d"), dict) and sc["depth25d"].get("diorama"):
                d3 = sc["depth25d"]
            cam_raw = str(sc.get("camera") or "still").strip().lower()
            if d3 is not None or cam_raw in ("diorama_3d", "diorama_pan"):
                mv = variety._infer_diorama_move(d3)
                return ("diorama_3d", mv), f"diorama_3d:{mv}"
            d25 = sc.get("depth25d") if isinstance(sc.get("depth25d"), dict) else None
            if d25 and d25.get("preset"):
                pr = str(d25["preset"]).strip().lower()
                return ("depth25d", cam_raw, pr), f"{cam_raw}/{pr}"
            if cam_raw in ("still", "none", ""):
                return None, cam_raw
            return ("2d", cam_raw), cam_raw

        def _primary_enter(sc):
            lk = sc.get("look", self.look)
            for src_items in (sc.get("items") or [], sc.get("raw_items") or []):
                for it in src_items:
                    d = it.d if hasattr(it, "d") else (it if isinstance(it, dict) else None)
                    if not d or not variety._is_enter_tracked(d):
                        continue
                    ent = d.get("enter") or d.get("_enter")
                    return str(ent).strip() if ent else variety._default_enter_for_item(d, lk)
            return None

        cut_streak = 0
        for i in range(1, len(scenes)):
            a, b = scenes[i - 1], scenes[i]
            sid_a = a.get("id", f"{i:02d}")
            sid_b = b.get("id", f"{i + 1:02d}")

            tr_a = str(a.get("transition") or "").strip().lower()
            tr_b = str(b.get("transition") or "").strip().lower()
            cut_streak = (cut_streak + 1) if tr_b == "cut" else 0
            if i >= 2 and tr_a == tr_b and tr_b not in ("cut", ""):
                self.warnings.append(
                    f"ANTI-REPETITION VIOLATION [scenes {sid_a}->{sid_b}]: repeated transition {tr_b!r} "
                    "-- rotate style transitions so cuts never feel repetitive"
                )
            elif tr_b == "cut" and st_canon != "stickman" and cut_streak >= 3:
                self.warnings.append(
                    f"ANTI-REPETITION VIOLATION [scenes {sid_a}->{sid_b}]: repeated transition 'cut' "
                    f"({cut_streak} consecutive cuts) -- mix optical transitions"
                )

            cam_a, _ = _cam_signature(a)
            cam_b, lbl_b = _cam_signature(b)
            if cam_a is not None and cam_b is not None and cam_a == cam_b:
                self.warnings.append(
                    f"ANTI-REPETITION VIOLATION [scenes {sid_a}->{sid_b}]: repeated camera/diorama motion {lbl_b!r} "
                    "-- vary camera direction or diorama move between consecutive scenes"
                )

        p_enters = [_primary_enter(sc) for sc in scenes]
        for i in range(2, len(scenes)):
            e0, e1, e2 = p_enters[i - 2], p_enters[i - 1], p_enters[i]
            if e0 and e0 == e1 == e2:
                sid_prev = scenes[i - 1].get("id", f"{i:02d}")
                sid_cur = scenes[i].get("id", f"{i + 1:02d}")
                self.warnings.append(
                    f"ANTI-REPETITION VIOLATION [scenes {sid_prev}->{sid_cur}]: repeated entrance animation {e2!r} "
                    "across 3 consecutive scenes -- vary primary item entrances"
                )

    def _init_captions(self):
        self.cap_keys = [w for w in self.spec.get("highlight_words", []) if w]
        mode = self.spec.get("captions", "auto")
        self.cap_style = self.look["caption"] if mode in ("auto", True, "on") else mode
        if styles.canonical(self.style_name) in ("documentary", "vox", "box"):
            raw_cap = str(mode or "").strip().lower()
            eff_cap = str(self.cap_style or "").strip().lower()
            if raw_cap == "box" or eff_cap == "box":
                self.warnings.append(
                    "VOX QUALITY VIOLATION: captions='box' is banned for Vox 3D Diorama "
                    "-- set \"captions\": \"vox_pill\" (recommended) or \"off\""
                )
        if mode in ("off", False, "none") or self.cap_style in ("off", False, "none", None):
            self.phrases = []
            self._cap_cache = {}
            return
        if self.cap_style in ("pop", "vox_pill"):
            self.phrases = self.tl.phrases(max_chars=18, max_words=3)
        else:
            self.phrases = self.tl.phrases(max_chars=40 if self.aspect == "16:9" else 26, max_words=7)
        for ph in self.phrases:
            ph["words"] = [(clean_caption_word(w), s, e) for w, s, e in ph["words"]]
            ph["words"] = [x for x in ph["words"] if x[0]]
        self.phrases = [p for p in self.phrases if p["words"]]
        off = [s for s in self.scenes if not s["captions"]]
        if off:
            self.phrases = [p for p in self.phrases if not any(s["t0"] <= p["start"] < s["t1"] for s in off)]
        self._cap_cache = {}

    # ------------------------------------------------------------------ backgrounds & camera
    @staticmethod
    def _cut_rect(c):
        fr = c.get("frame", "close")
        if isinstance(fr, (list, tuple)):
            x0, y0, x1, y1 = fr
            return (x0, y0, x1, y1)
        size = {"wide": 1.0, "medium": 0.78, "close": 0.6, "extreme": 0.45}.get(fr, 0.6)
        fx, fy = c.get("focus", [0.5, 0.5])
        x0 = min(max(0.0, fx - size / 2), 1 - size)
        y0 = min(max(0.0, fy - size / 2), 1 - size)
        return (x0, y0, x0 + size, y0 + size)

    def _bg_surface(self, bg_name, is_img, layout, look, rect=(0.0, 0.0, 1.0, 1.0)):
        key = (bg_name, is_img, layout, rect, tuple(look.get("bg", ()))[:3], tuple(look.get("accent3", ()))[:3])
        if key in self._bg_cache:
            return self._bg_cache[key]
        if len(self._bg_cache) > 8:
            self._bg_cache.pop(next(iter(self._bg_cache)))
        if is_img:
            p = find_image(bg_name)
            if p:
                im = Image.open(p).convert("RGB")
                ar = self.W / self.H
                if im.width / im.height > ar:
                    cw, ch = im.height * ar, im.height
                else:
                    cw, ch = im.width, im.width / ar
                cx0, cy0 = (im.width - cw) / 2, (im.height - ch) / 2
                x0, y0, x1, y1 = rect
                im = im.resize(
                    (self.W, self.H),
                    Image.NEAREST if look.get("pixel") else Image.LANCZOS,
                    box=(cx0 + x0 * cw, cy0 + y0 * ch, cx0 + x1 * cw, cy0 + y1 * ch),
                )
                # Skip dark subtitle/edge scrim on bright illustrated paper worlds when captions are off
                _caps_off = getattr(self, "cap_style", None) in ("off", False, "none")
                _arr_chk = np.asarray(im.resize((48, 27), Image.BILINEAR), dtype=np.float32)
                _bright_art = float(np.mean(0.299 * _arr_chk[..., 0] + 0.587 * _arr_chk[..., 1] + 0.114 * _arr_chk[..., 2])) >= 152.0
                if not (_bright_art and (_caps_off or look.get("paper"))):
                    im = Image.alpha_composite(im.convert("RGBA"), self._scrim(layout, bottom_scrim=not _caps_off)).convert("RGB")
            else:
                im = kit.procedural_bg("auto", self.W, self.H, look)
        elif bg_name in _CINEMA_3D_BGS:
            if fx_cinema is not None:
                mode_3d = "light" if bg_name == "cinema_3d_light" else "dark"
                im = fx_cinema.render_3d_floor_grid(
                    self.W, self.H, t=0.0, mode=mode_3d,
                    accent=tuple(look.get("accent", (16, 185, 129)))[:3],
                    gold=tuple(look.get("accent2", (212, 175, 55)))[:3],
                )
                if im.mode != "RGB":
                    im = im.convert("RGB")
            else:
                fb = "editorial_cream" if bg_name == "cinema_3d_light" else "finance_obsidian"
                im = kit.procedural_bg(fb, self.W, self.H, look)
        else:
            im = kit.procedural_bg(bg_name, self.W, self.H, look)
        self._bg_cache[key] = im
        return im

    def _bg_base(self, sc, rect=(0.0, 0.0, 1.0, 1.0)):
        return self._bg_surface(sc["bg"], sc["bg_is_image"], sc["layout"], sc["look"], rect)

    def _scrim(self, layout, bottom_scrim=True):
        """Darkening gradients that keep text legible over busy photos."""
        W, H = self.W, self.H
        a = np.zeros((H, W), np.float32)
        xx = np.linspace(0, 1, W, dtype=np.float32)[None, :]
        yy = np.linspace(0, 1, H, dtype=np.float32)[:, None]
        if self.aspect == "16:9":
            if layout in ("hero",):
                a = np.maximum(a, 0.78 * np.clip(1 - xx / 0.62, 0, 1) ** 1.4)
            elif layout == "hero_r":
                a = np.maximum(a, 0.78 * np.clip((xx - 0.38) / 0.62, 0, 1) ** 1.4)
            elif layout in ("duo", "trio", "board", "focus", "quote", "split", "timeline"):
                a = np.maximum(a, np.full_like(a, 0.45))
                a = np.maximum(a, 0.7 * np.clip(1 - yy / 0.3, 0, 1))
            if bottom_scrim:
                a = np.maximum(a, 0.62 * np.clip((yy - 0.62) / 0.38, 0, 1) ** 1.2)
        else:
            a = np.maximum(a, 0.7 * np.clip(1 - yy / 0.28, 0, 1))
            if bottom_scrim:
                a = np.maximum(a, 0.75 * np.clip((yy - 0.55) / 0.45, 0, 1))
            if layout != "clean":
                a = np.maximum(a, np.full_like(a, 0.25))
        out = np.zeros((H, W, 4), np.uint8)
        out[..., 3] = (a * 255).astype(np.uint8)
        return Image.fromarray(out)

    def _bg_with_crossfades(self, sc, t):
        """Resolve background image including any mid-scene bg_to or bg_events smooth crossfades."""
        base = self._bg_base(sc, (0.0, 0.0, 1.0, 1.0))
        if sc.get("bg_to"):
            ft = sc.get("_bg_fade_t", sc["t0"])
            fd = max(0.05, float(sc.get("bg_fade_dur", 0.50)))
            if t >= ft:
                dst = self._bg_surface(sc["bg_to"], sc["bg_to_is_image"], sc["layout"], sc["look"])
                if t >= ft + fd:
                    base = dst
                else:
                    u = kit.ease_in_out(kit.clamp((t - ft) / fd))
                    base = Image.blend(base, dst, u)
        for ev in sc.get("_bg_events", []):
            if t >= ev["t"]:
                dst = self._bg_surface(ev["bg"], ev["is_image"], sc["layout"], sc["look"])
                fd = max(0.05, ev["dur"])
                if t >= ev["t"] + fd:
                    base = dst
                else:
                    u = kit.ease_in_out(kit.clamp((t - ev["t"]) / fd))
                    base = Image.blend(base, dst, u)
        return base

    def _bg_in_crossfade(self, sc, t):
        if sc.get("bg_to"):
            ft = sc.get("_bg_fade_t", sc["t0"])
            fd = max(0.05, float(sc.get("bg_fade_dur", 0.50)))
            if ft <= t < ft + fd:
                return True
        for ev in sc.get("_bg_events", []):
            if ev["t"] <= t < ev["t"] + max(0.05, ev["dur"]):
                return True
        return False

    def _bg_phase_key(self, sc, t):
        ph = 0
        if sc.get("bg_to") and t >= sc.get("_bg_fade_t", sc["t0"]):
            ph += 1
        for k, ev in enumerate(sc.get("_bg_events", [])):
            if t >= ev["t"]:
                ph += (k + 2)
        return ph

    def _bg_frame(self, sc, t):
        if sc.get("_stage") is not None:
            return sc["_stage"].background(t, self.W)
        # Living 3D perspective stage floor grid: render LIVE per frame `t`, bypassing static cache!
        if self._is_stage_3d(sc) and fx_cinema is not None:
            lk = sc.get("look", self.look)
            s3d = sc.get("stage_3d") if isinstance(sc.get("stage_3d"), dict) else {}
            mode_3d = s3d.get("mode") or ("light" if (sc.get("bg") == "cinema_3d_light" or not self._bg_is_dark(sc)) else "dark")
            horizon_y = float(s3d.get("horizon_y", 0.58))
            speed = float(s3d.get("speed", 0.45))
            out_3d = fx_cinema.render_3d_floor_grid(
                self.W, self.H,
                t=max(0.0, t - sc["t0"]),
                mode=mode_3d,
                accent=tuple(lk.get("accent", (16, 185, 129)))[:3],
                gold=tuple(lk.get("accent2", (212, 175, 55)))[:3],
                horizon_y=horizon_y,
                speed=speed,
            )
            return out_3d.convert("RGB") if out_3d.mode != "RGB" else out_3d
        base = self._bg_with_crossfades(sc, t)
        cam = sc["camera"]
        sc_fx = sc.get("fx")
        fx_l = [sc_fx] if isinstance(sc_fx, str) else list(sc_fx or [])
        want_blur = bool(sc.get("bg_blur")) or bool(sc.get("bg_focus")) or ("rack_focus" in fx_l)
        proc_glide = cam in ("pan_spread", "parallax_drift")
        if (not sc["bg_is_image"] and not proc_glide) or (cam == "still" and len(sc["cuts"]) <= 1 and not want_blur):
            return base.copy()
        use_quant = sc["bg_is_image"] and not proc_glide
        tq = (math.floor(t * CAM_FPS) / CAM_FPS) if use_quant else t
        ckey = (sc["i"], round(tq * CAM_FPS), self._bg_phase_key(sc, t))
        wc = self.__dict__.setdefault("_warp_cache", {})
        in_xfade = self._bg_in_crossfade(sc, t)
        if use_quant and not in_xfade and not self.NO_CACHE and ckey in wc:
            return wc[ckey].copy()
        k = max(i for i, (tc, _) in enumerate(sc["cuts"]) if tc <= tq or i == 0)
        c0, rect = sc["cuts"][k]
        if k > 0 and tq - c0 < 0.55:
            prev_rect = sc["cuts"][k - 1][1]
            u = kit.ease_in_out_quint(kit.clamp((tq - c0) / 0.55))
            rect = tuple(prev_rect[j] + (rect[j] - prev_rect[j]) * u for j in range(4))
        p = kit.ease_in_out(kit.clamp((tq - sc["t0"]) / max(0.5, sc["t1"] - sc["t0"])))
        W, H = self.W, self.H
        z, px_, py_ = 1.0, 0.0, 0.0
        if cam == "push_in":
            z = 1.0 + 0.068 * p
        elif cam == "pull_out":
            z = 1.068 - 0.068 * p
        elif cam == "pan_left":
            z, px_ = 1.05, (0.5 - p) * 0.45
        elif cam == "pan_right":
            z, px_ = 1.05, (p - 0.5) * 0.45
        elif cam == "rise":
            z, py_ = 1.05, (0.5 - p) * 0.45
        elif cam == "pan_spread":
            # Smooth ±2.2% W horizontal glide across shared archival paper tabletop
            z = 1.052
            px_ = (p - 0.5) * 0.88
        elif cam == "parallax_drift":
            z = 1.048 + 0.012 * p
            px_ = (p - 0.5) * 0.82
            py_ = math.sin(p * math.pi) * 0.16
        elif cam == "breath":
            # Ported from spatial-camera.js:evaluateCamera — subtle organic breathing life (never dead static!)
            z = 1.018 + 0.006 * math.sin(tq * 0.72)
            px_ = 0.28 * math.sin(tq * 0.52)
            py_ = 0.22 * math.cos(tq * 0.41)
        elif cam == "punch_react":
            # Snappy comedic / reveal punch-in (fastSnap 1.0 -> 1.085) settling into gentle organic breath
            dt_sc = max(0.0, tq - sc["t0"])
            q_pr = kit.fast_snap(kit.clamp(dt_sc / 0.42))
            z = 1.005 + 0.080 * q_pr + 0.004 * math.sin(tq * 0.68)
            px_ = 0.18 * math.sin(tq * 0.48)
            py_ = 0.14 * math.cos(tq * 0.38)
        elif cam == "dolly_drift":
            # Silky cinema inOutSine forward push with gentle lateral breathing
            q_dd = kit.in_out_sine(kit.clamp((tq - sc["t0"]) / max(0.5, sc["t1"] - sc["t0"])))
            z = 1.0 + 0.055 * q_dd
            px_ = (q_dd - 0.5) * 0.34
            py_ = 0.10 * math.sin(q_dd * math.pi)
        elif cam != "still":  # drift
            z, px_ = 1.022 + 0.032 * p, (p - 0.5) * 0.36
        rx0, ry0, rx1, ry1 = rect
        rw, rh = max(1.0, (rx1 - rx0) * W), max(1.0, (ry1 - ry0) * H)
        cw, ch = rw / z, rh / z
        x0 = rx0 * W + (rw - cw) / 2 + (rw - cw) / 2 * px_
        y0 = ry0 * H + (rh - ch) / 2 + (rh - ch) / 2 * py_
        is_pix = bool(sc.get("look", self.look).get("pixel"))
        if cv2 is not None:
            if not in_xfade and self._bg_phase_key(sc, t) == 0:
                cache = self.__dict__.setdefault("_np_cache", {})
                nk = (sc["i"], sc["bg"], sc["layout"])
                arr = cache.get(nk)
                if arr is None:
                    if len(cache) > 3:
                        cache.clear()
                    arr = cache[nk] = np.asarray(base)
            else:
                arr = np.asarray(base)
            sx, sy = W / cw, H / ch
            m = np.float32([[sx, 0, -x0 * sx], [0, sy, -y0 * sy]])
            interp = cv2.INTER_NEAREST if is_pix else cv2.INTER_LINEAR
            out = Image.fromarray(cv2.warpAffine(arr, m, (W, H), flags=interp))
        else:
            resamp = Image.NEAREST if is_pix else Image.BILINEAR
            out = base.resize((W, H), resamp, box=(x0, y0, x0 + cw, y0 + ch))
        if want_blur:
            if sc.get("bg_focus") and not sc.get("bg_blur"):
                max_r = float(sc["bg_focus"]) if isinstance(sc.get("bg_focus"), (int, float)) and not isinstance(sc.get("bg_focus"), bool) else 5.2
                dim_max = 0.16
                cinema_shader = False
            else:
                raw_r = float(sc["bg_blur"]) if isinstance(sc.get("bg_blur"), (int, float)) and not isinstance(sc.get("bg_blur"), bool) else 9.5
                # Cap optical bokeh gracefully so architecture stays evocatively legible (never dead flat mud!)
                max_r = min(raw_r, 10.5)
                dim_max = 0.22
                cinema_shader = True
            fg_t0 = min((it.t_in for it in sc["items"] if it.type in ("asset", "photo", "title", "redact")), default=sc["t0"])
            bp = kit.ease_in_out_quint(kit.clamp((tq - fg_t0 + 0.18) / 0.58))
            cur_r = max_r * self.S * bp
            if cur_r >= 0.8:
                if cinema_shader:
                    # Hollywood Anamorphic Optical Cinema Bokeh Shader:
                    # 1. Specular highlight bokeh lift (lamps/windows bloom into golden/cyan cinema discs!)
                    f0 = np.asarray(out, dtype=np.float32)
                    lum = 0.299 * f0[..., 0] + 0.587 * f0[..., 1] + 0.114 * f0[..., 2]
                    hi = np.clip((lum - 142.0) / 113.0, 0.0, 1.0)[..., None]
                    f_bloom = np.clip(f0 + hi * hi * (58.0 * bp), 0.0, 255.0).astype(np.uint8)
                    # 2. 2x Anamorphic horizontal-weighted optical bokeh pass
                    ow, oh = out.size
                    sw = max(8, int(round(ow * 0.82)))
                    ana = Image.fromarray(f_bloom).resize((sw, oh), Image.BILINEAR)
                    ana = ana.filter(ImageFilter.GaussianBlur(radius=cur_r))
                    out_b = ana.resize((ow, oh), Image.BILINEAR)
                    # 3. Chiaroscuro radial spotlight depth shader + velvety shadow crush + subtle teal/amber split-tone
                    arr = np.asarray(out_b, dtype=np.float32)
                    skey = (ow, oh)
                    sh_cache = self.__dict__.setdefault("_cinema_blur_shader_cache", {})
                    if skey not in sh_cache:
                        yy, xx = np.mgrid[0:oh, 0:ow].astype(np.float32)
                        dx = (xx - ow * 0.50) / max(1.0, ow * 0.54)
                        dy = (yy - oh * 0.44) / max(1.0, oh * 0.56)
                        rad = np.sqrt(dx * dx + dy * dy)
                        # Velvety vignette falloff: rich lit center (0.96) -> deep obsidian cinema edges (0.34)
                        rad_mask = np.clip(0.96 - 0.62 * np.power(np.clip(rad / 1.18, 0.0, 1.25), 1.65), 0.30, 0.98)
                        # Subtle diagonal volumetric studio beam from upper-right to center-left
                        beam_d = np.abs((xx / max(1.0, float(ow))) * 0.68 - (yy / max(1.0, float(oh))) * 0.55 - 0.08)
                        beam = np.exp(-(beam_d * beam_d) / 0.042) * 0.14
                        sh_cache[skey] = (rad_mask[..., None], beam[..., None])
                    rad_m, beam_m = sh_cache[skey]
                    # Blend from sharp (1.0) to full chiaroscuro cinema shader as bp goes 0 -> 1
                    shade = (1.0 - bp) + bp * np.clip(rad_m * (1.0 - dim_max * 0.55) + beam_m, 0.26, 1.05)
                    # Subtle contrast S-crush on darks + warm amber / cold cyan chiaroscuro depth polish
                    arr = arr * shade
                    arr[..., 0] = arr[..., 0] * (1.0 + 0.035 * bp) + beam_m[..., 0] * (24.0 * bp)
                    arr[..., 1] = arr[..., 1] * (1.0 + 0.012 * bp) + beam_m[..., 0] * (15.0 * bp)
                    arr[..., 2] = arr[..., 2] * (1.0 + 0.025 * bp) + (1.0 - rad_m[..., 0]) * (10.0 * bp)
                    out = Image.fromarray(np.clip(arr, 0, 255).astype(np.uint8))
                else:
                    out = out.filter(ImageFilter.GaussianBlur(radius=cur_r))
                    dim_k = 1.0 - dim_max * bp
                    out = Image.fromarray(np.clip(np.asarray(out, dtype=np.float32) * dim_k, 0, 255).astype(np.uint8))
        if use_quant and not in_xfade and not self.NO_CACHE:
            if len(wc) >= 4:
                wc.pop(next(iter(wc)))
            wc[ckey] = out.copy()
        return out

    # ------------------------------------------------------------------ captions
    def _caption_sprite(self, pi, active, sc=None):
        bg_is_img = bool(sc["bg_is_image"]) if sc is not None else (bool(self.scenes[0]["bg_is_image"]) if self.scenes else False)
        key = (pi, active, bg_is_img)
        if key in self._cap_cache:
            return self._cap_cache[key]
        if len(self._cap_cache) > 60:
            self._cap_cache.clear()
        S, look = self.S, self.look
        ph = self.phrases[pi]
        style = self.cap_style
        words = [w.upper() if style == "vox_pill" else w for w, _, _ in ph["words"]]
        text = " ".join(words)
        cx, cy, cw, chh = self.px(self.cap_rect)
        role = ("movie_sub" if style == "movie_sub" and "movie_sub" in styles.FONT_FILES else
                ("display" if style in ("pop", "vox_pill") else "caption"))
        base = (42 if style == "movie_sub" else (82 if style == "pop" else (54 if style == "vox_pill" else 50))) * S * (1.20 if self.aspect == "9:16" else 1)
        size, lines, f, sp = kit.fit_text(text, role, base, cw * (0.88 if style == "box" else 0.92), max_lines=2)
        dev = bool(kit.DEV.search(text))
        use_libass = (not kit.RAQM_OK) and dev and kit.HAS_COMPLEX_SHAPING
        lh = size * (1.32 if dev else 1.15)
        padx = int(size * (0.46 if style == "vox_pill" else 0.55))
        pady = int(size * (0.24 if style == "vox_pill" else 0.32))
        cinema_light_plate = (style == "cinema" and not bg_is_img and look.get("paper"))
        hi = tuple(look["accent2"][:3])
        if style == "pill":
            ink = (255, 255, 255)
            # Ensure active highlight pops brightly against dark slate (24, 28, 36)
            if (0.299 * hi[0] + 0.587 * hi[1] + 0.114 * hi[2]) < 120:
                hi = (255, 214, 64)
        elif style == "pop":
            ink = (255, 255, 255)
            # Ensure active word highlight has luminance >= 145 over thick black outline (lifts dark cobalt etc.)
            if (0.299 * hi[0] + 0.587 * hi[1] + 0.114 * hi[2]) < 145:
                hi = (255, 214, 64) if (hi[0] < 200 or hi[1] < 170) else (96, 165, 250)
        elif style == "vox_pill":
            ink = (246, 247, 238)   # crisp #F6F7EE
            hi = (246, 212, 74) if (0.299 * hi[0] + 0.587 * hi[1] + 0.114 * hi[2]) < 130 else hi
        elif style == "plate":
            ink = kit.readable_on(hi)
        elif style == "box":
            ink = tuple(look["ink"][:3])
        elif cinema_light_plate:
            ink = (24, 22, 20)
            hi = tuple(look.get("accent", (198, 40, 40))[:3])
        else:
            ink = (255, 255, 255)

        def _cap_word_style(w, st_name):
            key_word = any(h in w for h in self.cap_keys)
            if style == "movie_sub":
                if st_name == "now":
                    col = (255, 253, 246, 244)
                elif st_name == "past":
                    col = (240, 237, 229, 226)
                else:
                    col = (232, 229, 222, 208)
                return col, max(1, int(size * 0.028)), (0, 0, 0, 118)
            if style == "plate":
                col = ink + (255,)
            elif style == "box" and st_name == "now":
                col = kit.readable_on(hi) + (255,)
            elif st_name == "now":
                col = hi + (255,)
            elif key_word and st_name == "past":
                col = tuple(look["accent"][:3]) + (255,)
            elif st_name == "past":
                col = ink + (255,)
            else:
                col = ink + (int(255 * (0.55 if style in ("cinema", "vox_pill") else 1.0)),)
            if style == "pop":
                return col, max(3, int(size * 0.09)), (0, 0, 0, 255)
            if style in ("cinema", "cinema_glow") and not cinema_light_plate:
                return col, max(2, int(size * 0.06)), (0, 0, 0, 195)
            if style == "arcade_hud":
                return col, max(2, int(size * 0.05)), (0, 0, 0, 230)
            return col, 0, (0, 0, 0, 0)

        def _draw_cap_bg(g_bg, Wb, Hb):
            if style == "box":
                g_bg.rounded_rectangle([0, 0, Wb - 1, Hb - 1], int(size * 0.3), fill=tuple(look["panel"][:3]) + (226,))
            elif style == "pill":
                g_bg.rounded_rectangle([0, 0, Wb - 1, Hb - 1], int(size * 0.38),
                                       fill=(24, 28, 36, 230), outline=(255, 255, 255, 36), width=max(1, int(S)))
            elif style == "vox_pill":
                g_bg.rounded_rectangle([0, 0, Wb - 1, Hb - 1], int(size * 0.30), fill=(34, 54, 53, 220))
            elif style == "arcade_hud":
                g_bg.rectangle([0, 0, Wb - 1, Hb - 1], fill=(14, 12, 26, 236), outline=tuple(look["accent2"]) + (255,), width=max(2, int(3 * S)))
                g_bg.rectangle([int(5 * S), int(5 * S), Wb - 1 - int(5 * S), Hb - 1 - int(5 * S)], outline=tuple(look["accent"]) + (160,), width=max(1, int(1.5 * S)))
            elif style == "plate":
                g_bg.rectangle([0, 0, Wb - 1, Hb - 1], fill=tuple(look["accent2"]) + (255,))
            elif cinema_light_plate:
                g_bg.rounded_rectangle([0, 0, Wb - 1, Hb - 1], int(size * 0.3), fill=(250, 246, 236, 224))

        if use_libass:
            font_rel = kit._font_rel(role, text)
            sp_sh = max(sp, size * (0.34 if style == "box" else 0.28))
            pill_pad_x = min(size * 0.08, sp_sh * 0.36)
            rows, widths, spans = [], [], []
            k = 0
            for l in lines:
                row = []
                min_yo, max_yb = 0, int(size * 1.15)
                for w, _, _ in l:
                    st_name = "past" if k < active else ("now" if k == active else "future")
                    col, sw, sf = _cap_word_style(w, st_name)
                    gim = kit._libass_render_text(w, font_rel, size, col[:3], stroke=sw, stroke_color=sf[:3])
                    if col[3] < 255:
                        gim = kit.with_alpha(gim, col[3] / 255.0)
                    yo = int(gim.info.get("y_offset", 0))
                    min_yo = min(min_yo, yo)
                    max_yb = max(max_yb, yo + gim.height)
                    row.append((w, st_name, gim, yo))
                    k += 1
                lw = sum(x[2].width for x in row) + sp_sh * max(0, len(row) - 1)
                rows.append(row)
                widths.append(lw)
                spans.append((min_yo, max_yb))
            max_rh = max((yb - yo for yo, yb in spans), default=int(size * 1.15))
            lh_sh = max(lh, max_rh * 1.14)
            Wc = max(8, int(max(widths or [1]) + padx * 2))
            Hc = max(8, int(lh_sh * max(0, len(rows) - 1) + max_rh + pady * 2))
            im = Image.new("RGBA", (Wc, Hc), (0, 0, 0, 0))
            g = ImageDraw.Draw(im)
            _draw_cap_bg(g, Wc, Hc)
            for li, (row, lw, (min_yo, max_yb)) in enumerate(zip(rows, widths, spans)):
                x = (Wc - lw) / 2
                y_orig = pady - min_yo + li * lh_sh
                for w, st_name, gim, yo in row:
                    if style == "box" and st_name == "now":
                        g.rounded_rectangle(
                            [x - pill_pad_x, y_orig + min_yo - size * 0.06, x + gim.width + pill_pad_x, y_orig + max_yb + size * 0.06],
                            int(size * 0.16), fill=hi + (255,),
                        )
                    im.alpha_composite(gim, (int(round(x)), int(round(y_orig + yo))))
                    x += gim.width + sp_sh
        else:
            sp_draw = max(sp, size * 0.32) if style == "box" else sp
            pill_pad_x = min(size * 0.08, sp_draw * 0.36)
            widths = [sum(x[2] for x in l) + sp_draw * max(0, len(l) - 1) for l in lines]
            Wc = max(8, int(max(widths or [1]) + padx * 2))
            Hc = max(8, int(lh * max(1, len(lines)) + pady * 2))
            im = Image.new("RGBA", (Wc, Hc), (0, 0, 0, 0))
            g = ImageDraw.Draw(im)
            _draw_cap_bg(g, Wc, Hc)
            asc = f.getmetrics()[0]
            k = 0
            for li, (l, lw) in enumerate(zip(lines, widths)):
                x = (Wc - lw) / 2
                yb = pady + asc * (0.92 if dev else 1.0) + li * lh
                line_str = " ".join(w for w, _, _ in l) or "A"
                try:
                    _, l_top, _, l_bot = f.getbbox(line_str, anchor="ls")
                    top_px = max(size * (0.76 if dev else 0.70), -l_top + size * 0.10)
                    bot_px = max(size * (0.22 if dev else 0.16), l_bot + size * 0.10)
                except Exception:
                    top_px, bot_px = size * 0.88, size * 0.28
                for w, _, ww in l:
                    st_name = "past" if k < active else ("now" if k == active else "future")
                    col, sw, sf = _cap_word_style(w, st_name)
                    if style == "box" and st_name == "now":
                        try:
                            bx0, _, bx1, _ = f.getbbox(w, anchor="ls")
                            wl, wr = x + min(0, bx0), x + max(ww, bx1)
                        except Exception:
                            wl, wr = x, x + ww
                        wr = min(wr, x + ww + sp_draw * 0.30)
                        g.rounded_rectangle([wl - pill_pad_x, yb - top_px, wr + pill_pad_x, yb + bot_px],
                                            int(size * 0.16), fill=hi + (255,))
                    if sw > 0:
                        g.text((x, yb), w, font=f, fill=col, anchor="ls", stroke_width=sw, stroke_fill=sf)
                    else:
                        g.text((x, yb), w, font=f, fill=col, anchor="ls")
                    x += ww + sp_draw
                    k += 1
        if style == "movie_sub":
            im = kit.shadow(im, blur=int(9 * S), dy=int(2 * S), alpha=0.68)
        elif style in ("cinema", "cinema_glow", "pop"):
            im = kit.shadow(im, blur=int((11 if style == "cinema_glow" else 8) * S), dy=int(3 * S), alpha=0.78 if style == "cinema_glow" else 0.7)
        elif style in ("plate", "pill", "vox_pill"):
            im = kit.shadow(im, blur=int(8 * S), dy=int(4 * S), alpha=0.26)
        self._cap_cache[key] = im
        return im

    def _draw_captions(self, cv, t):
        cx, cy, cw, chh = self.px(self.cap_rect)
        sc = self.scene_at(t)
        # Strict film rule: never bleed captions onto intro / chapter / verdict scenes with captions=False!
        if sc is not None and not sc.get("captions", True):
            return
        for pi, ph in enumerate(self.phrases):
            # Exact 0ms phrase onset lock + silky cubic fade-in & fade-out (zero abrupt pop or cut!)
            if ph["start"] <= t < ph["hold"]:
                active = max([k for k, (_, s, _) in enumerate(ph["words"]) if s <= t] or [0])
                if t > ph["end"]:
                    active = len(ph["words"])
                sp = self._caption_sprite(pi, active, sc=sc)
                dt = max(0.0, t - ph["start"])
                rem = max(0.0, ph["hold"] - t)
                fade_out = kit.ease_out_cubic(kit.clamp(rem / 0.09)) if rem < 0.09 else 1.0
                if self.cap_style == "movie_sub":
                    # Gentle theatrical subtitle fade, tucked cleanly near bottom of full-bleed 16:9/9:16 frame
                    alpha_c = kit.ease_out_cubic(kit.clamp(dt / 0.14)) * fade_out
                    sp2 = kit.with_alpha(sp, alpha_c)
                    x = cx + (cw - sp.width) / 2
                    lb_px = int(self.H * self.look.get("letterbox", 0)) if (sc and sc["bg_is_image"] and self.aspect == "16:9") else 0
                    bot_pad = int(42 * self.S) if (lb_px == 0 and self.aspect == "16:9") else int(18 * self.S)
                    y = min(cy + chh - sp.height, self.H - lb_px - sp.height - bot_pad)
                else:
                    e = kit.fast_snap(kit.clamp(dt / 0.16))
                    alpha_c = kit.ease_out_cubic(kit.clamp(dt / 0.09)) * fade_out
                    sp2 = kit.with_alpha(sp, alpha_c)
                    x = cx + (cw - sp.width) / 2
                    y = cy + chh - sp.height + (1.0 - e) * 10.0 * self.S
                cv.paste(sp2, (int(x), int(y)), sp2)
                break

    # ------------------------------------------------------------------ frames
    def scene_at(self, t):
        if not self.scenes:
            return None
        for sc in self.scenes:
            if sc["t0"] <= t < sc["t1"]:
                return sc
        return self.scenes[-1]

    NO_CACHE = os.environ.get("DEEPESH_NOCACHE") == "1"

    def _static_key(self, sc, t):
        """Key under which the composed scene body is IDENTICAL for this frame, or None while anything moves."""
        if self.NO_CACHE or sc.get("_stage") is not None or sc.get("_depth") is not None:
            return None
        if self._is_stage_3d(sc) or sc.get("atmosphere"):
            return None
        if sc["camera"] in ("pan_spread", "parallax_drift") or self._bg_in_crossfade(sc, t):
            return None
        sc_fx = sc.get("fx")
        fx_l = [sc_fx] if isinstance(sc_fx, str) else list(sc_fx or [])
        if "vhs_cam" in fx_l or "camcorder_hud" in fx_l:
            return None
        if self._shake(sc, t) != (0, 0):
            return None
        alive = []
        for it in sc["items"]:
            if it.t_in > t or t >= it.t_out:
                continue
            if t < it.settled_at() or (it.exit and t > it.t_out - EXIT_D):
                return None
            alive.append(id(it))
        cam_step = round(math.floor(t * CAM_FPS)) if (sc["bg_is_image"] and (sc["camera"] != "still" or len(sc["cuts"]) > 1)) else -1
        return (sc["i"], cam_step, self._bg_phase_key(sc, t), tuple(alive), int(t * 8) if sc["look"].get("jitter") else 0)

    def _compose(self, sc, t):
        key = self._static_key(sc, t)
        if key is None:
            return self._compose_layered(sc, t) or self._compose_raw(sc, t)
        cache = self.__dict__.setdefault("_body_cache", {})
        hit = cache.get(key)
        if hit is None:
            if len(cache) >= 4:
                cache.pop(next(iter(cache)))
            hit = cache[key] = self._compose_raw(sc, t)
        return hit.copy()

    def _caption_key(self, t):
        for pi, ph in enumerate(self.phrases):
            if ph["start"] <= t < ph["hold"]:
                active = max([k for k, (_, s, _) in enumerate(ph["words"]) if s <= t] or [0])
                if t > ph["end"]:
                    active = len(ph["words"])
                dt = max(0.0, t - ph["start"])
                rem = max(0.0, ph["hold"] - t)
                if dt < 0.22 or rem < 0.11:
                    return (pi, active, int(round(t * self.fps)))
                return (pi, active, -1)
        return None

    def frame_key(self, t):
        """Equal keys => identical frames (renderer reuses previous frame's bytes), None = always render."""
        sc = self.scene_at(t)
        if sc is None:
            return None
        if sc["i"] > 0 and t - sc["t0"] < max(TRANS_D, 0.46) and sc["transition"] != "cut":
            return None
        body = self._static_key(sc, t)
        return None if body is None else (body, self._caption_key(t))

    def _shake(self, sc, t):
        """Screen shake offset while a stamp slams (first 0.12 s) -- subtle haptic micro-pulse."""
        ox = oy = 0
        for it in sc["items"]:
            if it.type == "stamp" and it.d.get("_family", "rubber") == "rubber" and 0 <= t - it.t_in < 0.12:
                amp = 3.0 * self.S * math.exp(-(t - it.t_in) * 26)
                ox, oy = int(math.sin(t * 70) * amp), int(math.cos(t * 60) * amp)
        return ox, oy

    @staticmethod
    def _draw_bubbles(cv, sc, t):
        for it in sc["items"]:
            if it.type == "character":
                it.draw_bubbles(cv, t)

    # ------------------------------------------------------------------ V4.0 overlays
    def _draw_pin(self, cv, sc, it, t):
        if not it.alive(t):
            return
        d, S = it.d, self.S
        if isinstance(d.get("pos"), (list, tuple)) and len(d["pos"]) >= 2:
            px, py = float(d["pos"][0]) * self.W, float(d["pos"][1]) * self.H
        elif d.get("target") is not None:
            px, py = self._centre(sc, d["target"], t)[0]
        elif it.slot:
            px, py = self._centre(sc, it.slot, t)[0]
        else:
            px, py = self.W * 0.5, self.H * 0.5
        dt = t - it.t_in
        col = it.col(d.get("color"), "accent")

        # Concentric expanding ripple rings (0.70s)
        if 0.06 <= dt < 0.80:
            ov = Image.new("RGBA", cv.size, (0, 0, 0, 0))
            og = ImageDraw.Draw(ov)
            for delay in (0.06, 0.24):
                rp = kit.clamp((dt - delay) / 0.70)
                if 0.0 < rp < 1.0:
                    rad = (10.0 + 46.0 * kit.ease_out_cubic(rp)) * S
                    al = int(round((1.0 - rp) ** 1.4 * 215))
                    lw = max(2, int(round((3.5 - 2.0 * rp) * S)))
                    og.ellipse([px - rad, py - rad, px + rad, py + rad], outline=col + (al,), width=lw)
            cv.paste(ov, (0, 0), ov)

        # Cached 2x SS map pin teardrop sprite
        if "pin_sp" not in it.cache:
            ps = max(26, int(round(44 * S)))
            D = ps * 2
            pin_im = Image.new("RGBA", (D, int(D * 1.35)), (0, 0, 0, 0))
            pg = ImageDraw.Draw(pin_im)
            cx_p, cy_p, r_p = D * 0.5, D * 0.44, D * 0.34
            tip = (cx_p, int(D * 1.24))
            pg.polygon([(cx_p - r_p * 0.82, cy_p + r_p * 0.35), tip, (cx_p + r_p * 0.82, cy_p + r_p * 0.35)], fill=col + (255,))
            pg.ellipse([cx_p - r_p, cy_p - r_p, cx_p + r_p, cy_p + r_p], fill=col + (255,), outline=(255, 255, 255, 240), width=max(3, int(3.5 * S)))
            ir = r_p * 0.38
            pg.ellipse([cx_p - ir, cy_p - ir, cx_p + ir, cy_p + ir], fill=(255, 255, 255, 252))
            pin_sm = pin_im.resize((ps, int(ps * 1.35)), Image.LANCZOS)
            it.cache["pin_sp"] = kit.shadow(pin_sm, blur=int(8 * S), dy=int(4 * S), alpha=0.30)
        pin_sp = it.cache["pin_sp"]
        drop_q = kit.ease_out_back(kit.clamp(dt / 0.32), 1.35)
        dy_drop = -(1.0 - drop_q) * 42.0 * S
        op_p = kit.clamp(dt / 0.12)
        p_vis = kit.with_alpha(pin_sp, op_p)
        cv.paste(p_vis, (int(px - p_vis.width / 2), int(py - p_vis.height * 0.84 + dy_drop)), p_vis)

        # Auto left/right label pill
        lbl = d.get("label") or d.get("text")
        if lbl and dt > 0.18:
            if "pin_lbl" not in it.cache:
                fg_l = kit.readable_on(col)
                it.cache["pin_lbl"] = kit.pill(str(lbl), "headline", max(14, int(28 * S)), fg_l, col + (242,),
                                               int(self.W * 0.32), radius=int(8 * S))
            lsp = it.cache["pin_lbl"]
            lp = kit.ease_out_expo(kit.clamp((dt - 0.18) / 0.30))
            lsp2 = kit.with_alpha(lsp, lp)
            gap_l = int(20 * S)
            if px > self.W * 0.65:
                lx = max(int(12 * S), px - gap_l - lsp.width + (1.0 - lp) * 18 * S)
            else:
                lx = min(self.W - lsp.width - int(12 * S), px + gap_l - (1.0 - lp) * 18 * S)
            ly = max(int(12 * S), min(self.H - lsp.height - int(12 * S), py - lsp.height * 0.85))
            cv.paste(lsp2, (int(lx), int(ly)), lsp2)

    def _draw_vline(self, cv, sc, it, t):
        if not it.alive(t):
            return
        d, S = it.d, self.S
        if "x" in d:
            vx = float(d["x"]) * self.W
        elif it.slot:
            vx = self._centre(sc, it.slot, t)[0][0]
        else:
            vx = self.W * 0.5
        y0 = float(d.get("y0", 0.12)) * self.H
        y1 = float(d.get("y1", 0.76)) * self.H
        p = kit.ease_out_cubic(kit.clamp((t - it.t_in) / float(d.get("dur", 0.60))))
        if p <= 0.002:
            return
        col = it.col(d.get("color"), "muted")
        lw = max(2, int(round(float(d.get("width", 3)) * S)))
        pts = [(vx, y0), (vx, y1)]
        if d.get("dashed", True):
            collage.draw_dashed(cv, pts, p, col, lw, dash=14 * S, gap=10 * S)
        else:
            kit.draw_path(cv, pts, p, col, lw)
        # Subtle meridian end ticks
        g = ImageDraw.Draw(cv)
        tw = 7 * S
        g.line([(vx - tw, y0), (vx + tw, y0)], fill=tuple(col), width=lw)
        if p > 0.96:
            g.line([(vx - tw, y1), (vx + tw, y1)], fill=tuple(col), width=lw)

    def _draw_rule(self, cv, sc, it, t):
        if not it.alive(t):
            return
        d, S = it.d, self.S
        src_a = d.get("from", [0.2, 0.5])
        src_b = d.get("to", [0.8, 0.5])
        ca, ha = self._centre(sc, src_a, t)
        cb, hb = self._centre(sc, src_b, t)
        pa = ca if isinstance(src_a, (list, tuple)) else self._edge(ca, ha, cb)
        pb = cb if isinstance(src_b, (list, tuple)) else self._edge(cb, hb, ca)
        p = kit.ease_out_cubic(kit.clamp((t - it.t_in) / float(d.get("dur", 0.65))))
        if p <= 0.002:
            return
        col = it.col(d.get("color"), "accent")
        lw = max(2, int(round(float(d.get("width", 4)) * S)))
        pts = [pa, pb]
        if d.get("dotted") or d.get("style") == "dotted":
            collage.draw_dashed(cv, pts, p, col, lw, dash=4 * S, gap=9 * S)
        elif d.get("dashed"):
            collage.draw_dashed(cv, pts, p, col, lw, dash=16 * S, gap=11 * S)
        else:
            kit.draw_path(cv, pts, p, col, lw)
        g = ImageDraw.Draw(cv)
        r_dot = max(3, int(round(5 * S)))
        ex = pa[0] + (pb[0] - pa[0]) * p
        ey = pa[1] + (pb[1] - pa[1]) * p
        g.ellipse([pa[0] - r_dot, pa[1] - r_dot, pa[0] + r_dot, pa[1] + r_dot], fill=tuple(col))
        g.ellipse([ex - r_dot, ey - r_dot, ex + r_dot, ey + r_dot], fill=tuple(col))
        if d.get("head") and p > 0.94:
            collage.draw_arrowhead(cv, [pa, pb], col, lw, 22 * S)

    def _draw_fly(self, cv, sc, it, t):
        if not it.alive(t):
            return
        d, S = it.d, self.S
        ca, _ = self._centre(sc, d.get("from", "left"), t)
        cb, _ = self._centre(sc, d.get("to", "right"), t)
        N = max(1, int(d.get("count", d.get("n", 7))))
        stagger = float(d.get("stagger", 0.11))
        dur = float(d.get("dur", 0.72))
        arch = float(d.get("arc", 0.20)) * self.H
        col = it.col(d.get("color"), "accent2")
        if "fly_sp" not in it.cache:
            src_name = d.get("asset") or d.get("src") or d.get("name") or d.get("sprite")
            p_img = find_image(src_name) if src_name else None
            sz_f = max(28, int(round(float(d.get("size", 68)) * S)))
            if p_img:
                raw = kit.trim(Image.open(p_img).convert("RGBA"))
                it.cache["fly_sp"] = kit.fit_into(raw, sz_f, sz_f, pixel=bool(self.look.get("pixel")))
            elif str(d.get("sprite", "")).lower() in ("coin", "gold", "dollar", "rupee", ""):
                # Crisp 2x SS embossed gold coin sprite
                D = sz_f * 2
                cm = Image.new("RGBA", (D, D), (0, 0, 0, 0))
                cg = ImageDraw.Draw(cm)
                cg.ellipse([2, 2, D - 3, D - 3], fill=col + (255,), outline=(146, 98, 12, 255), width=max(4, D // 18))
                ins = max(8, D // 7)
                cg.ellipse([ins, ins, D - 1 - ins, D - 1 - ins], outline=(255, 242, 180, 210), width=max(2, D // 28))
                cg.arc([ins + 4, ins + 4, D - 1 - ins - 4, D - 1 - ins - 4], 200, 320, fill=(255, 255, 235, 175), width=max(3, D // 24))
                it.cache["fly_sp"] = kit.shadow(cm.resize((sz_f, sz_f), Image.LANCZOS), blur=int(6 * S), dy=int(3 * S), alpha=0.28)
            else:
                it.cache["fly_sp"] = kit.shadow(collage.badge(str(d.get("sprite")), sz_f, col), blur=int(6 * S), dy=int(3 * S), alpha=0.28)
        base_sp = it.cache["fly_sp"]
        for i in range(N):
            dt_i = t - (it.t_in + i * stagger)
            if dt_i < 0.0 or dt_i > dur:
                continue
            u = kit.clamp(dt_i / max(0.05, dur))
            eu = kit.ease_in_out(u)
            # Parabolic gravity arc with subtle per-item spread
            spread_y = ((i % 3) - 1) * 0.025 * self.H
            px = ca[0] + (cb[0] - ca[0]) * eu
            py = ca[1] + (cb[1] - ca[1]) * eu - (4.0 * u * (1.0 - u)) * (arch + spread_y)
            sc_i = 1.0 - 0.42 * u   # smooth shrink 1.0 -> 0.58
            rot_i = u * float(d.get("spin", 140.0)) * (1.0 if i % 2 == 0 else -1.0)
            a_in = kit.clamp(u / 0.12)
            a_out = kit.clamp((1.0 - u) / 0.14) if u > 0.86 else 1.0
            sp_i = base_sp.resize((max(1, int(base_sp.width * sc_i)), max(1, int(base_sp.height * sc_i))), Image.BILINEAR)
            if abs(rot_i) > 1.0:
                sp_i = sp_i.rotate(rot_i, expand=True, resample=Image.BILINEAR)
            sp_i = kit.with_alpha(sp_i, a_in * a_out)
            cv.paste(sp_i, (int(px - sp_i.width / 2), int(py - sp_i.height / 2)), sp_i)

    def _draw_particles(self, cv, sc, it, t):
        if not it.alive(t):
            return
        d, S = it.d, self.S
        kind = str(d.get("kind", "spark")).lower()
        micro_kind = "spark" if kind in ("dust", "motes", "gold", "sparks") else kind
        n_p = max(1, min(48, int(d.get("count", d.get("n", 16)))))
        col = it.col(d.get("color"), "accent2")
        speed = float(d.get("speed", 1.0))
        if "pt_specs" not in it.cache:
            seed_p = zlib.crc32(f"pt|{sc['id']}|{kind}|{n_p}".encode())
            rng = np.random.default_rng(seed_p)
            base_sz = max(12, int(round((16 if kind in ("dust", "motes") else 26) * S)))
            variants = [
                collage.micro_accent_sprite(micro_kind, max(10, int(base_sz * sc_v)), col, seed=seed_p + idx_v)
                for idx_v, sc_v in enumerate((0.65, 0.85, 1.05, 1.25))
            ]
            specs = []
            for i in range(n_p):
                specs.append((
                    float(rng.uniform(0.0, self.W)),
                    float(rng.uniform(0.0, self.H)),
                    float(rng.uniform(-16.0, 18.0)) * S * speed,
                    float(rng.uniform(-26.0, -8.0) if micro_kind in ("spark", "smoke_puff") else rng.uniform(10.0, 28.0)) * S * speed,
                    float(rng.uniform(8.0, 24.0)) * S,
                    float(rng.uniform(0.4, 1.4)),
                    float(rng.uniform(0.0, 6.28)),
                    int(rng.integers(0, len(variants))),
                    float(rng.uniform(0.24, 0.62)),
                ))
            it.cache["pt_variants"] = variants
            it.cache["pt_specs"] = specs
        variants = it.cache["pt_variants"]
        dt = t - it.t_in
        fade_in = kit.clamp(dt / 0.40)
        for x0, y0, vx, vy, amp, freq, ph, vi, alpha_p in it.cache["pt_specs"]:
            px = (x0 + vx * dt + math.sin(dt * freq + ph) * amp) % max(1, self.W)
            py = (y0 + vy * dt) % max(1, self.H)
            sp = kit.with_alpha(variants[vi], alpha_p * fade_in)
            cv.paste(sp, (int(px - sp.width / 2), int(py - sp.height / 2)), sp)

    def _draw_light_rays(self, cv, sc, it, t):
        if not it.alive(t):
            return
        d = it.d
        W, H = self.W, self.H
        angle = float(d.get("angle", -26.0))
        strength = kit.clamp(float(d.get("strength", 0.22)), 0.02, 0.65)
        col = it.col(d.get("color"), "accent2")
        if "color" not in d:
            col = (255, 244, 214)
        orig = d.get("origin", [0.16, -0.05])
        ox_f, oy_f = float(orig[0]), float(orig[1])
        ck = ("lr", W, H, round(angle, 1), col, round(ox_f, 2), round(oy_f, 2))
        ray_map = self.__dict__.setdefault("_fx_cache", {}).get(ck)
        if ray_map is None:
            yy, xx = np.mgrid[0:H, 0:W].astype(np.float32)
            dx_r = (xx / max(1.0, float(W))) - ox_f
            dy_r = (yy / max(1.0, float(H))) - oy_f
            rad = np.hypot(dx_r, dy_r)
            ang = np.degrees(np.arctan2(dy_r, dx_r))
            target_ang = 52.0 + angle
            diff = np.abs(((ang - target_ang + 180.0) % 360.0) - 180.0)
            cone = np.clip(1.0 - diff / 34.0, 0.0, 1.0) ** 1.6
            shafts = 0.62 + 0.38 * (0.5 + 0.5 * np.sin(diff * 0.55 + 0.8)) * (0.5 + 0.5 * np.cos(diff * 0.28))
            falloff = np.exp(-rad * 1.15)
            ray_map = (cone * shafts * falloff)[..., None].astype(np.float32)
            self._fx_cache[ck] = ray_map
        fade = kit.ease_out_cubic(kit.clamp((t - it.t_in) / 0.45))
        pulse = (0.88 + 0.12 * math.sin(t * 1.1)) if d.get("shimmer") else 1.0
        eff = strength * fade * pulse
        if eff <= 0.002:
            return
        dst = np.asarray(cv, dtype=np.float32)
        src = ray_map * (eff * np.array(col[:3], dtype=np.float32)[None, None, :])
        # Screen blend: 255 - (255 - dst) * (255 - src) / 255
        out = 255.0 - ((255.0 - dst) * (255.0 - np.clip(src, 0.0, 255.0))) / 255.0
        cv.paste(Image.fromarray(np.clip(out, 0, 255).astype(np.uint8)))

    def _draw_cursor(self, cv, sc, it, t):
        if not it.alive(t):
            return
        d, S = it.d, self.S
        p0, _ = self._centre(sc, d.get("from", [0.16, 0.72]), t)
        p3, _ = self._centre(sc, d.get("to", d.get("target", [0.56, 0.44])), t)
        dur = max(0.1, float(d.get("dur", 0.75)))
        dt = t - it.t_in
        u = kit.ease_in_out(kit.clamp(dt / dur))
        # Smooth cubic Bezier control points
        c1 = (p0[0] + (p3[0] - p0[0]) * 0.35, p0[1] - 60.0 * S)
        c2 = (p0[0] + (p3[0] - p0[0]) * 0.72, p3[1] + 35.0 * S)
        om = 1.0 - u
        cx = om ** 3 * p0[0] + 3 * om ** 2 * u * c1[0] + 3 * om * u ** 2 * c2[0] + u ** 3 * p3[0]
        cy = om ** 3 * p0[1] + 3 * om ** 2 * u * c1[1] + 3 * om * u ** 2 * c2[1] + u ** 3 * p3[1]

        # Click ripple & press scale-dip upon arrival
        click_scale = 1.0
        if d.get("click", True) and dt >= dur:
            cdt = dt - dur
            if cdt < 0.18:
                click_scale = 1.0 - 0.14 * math.sin(math.pi * cdt / 0.18)
            if cdt < 0.48:
                rp = kit.clamp(cdt / 0.45)
                ov = Image.new("RGBA", cv.size, (0, 0, 0, 0))
                og = ImageDraw.Draw(ov)
                rad = (8.0 + 38.0 * kit.ease_out_cubic(rp)) * S
                al = int(round((1.0 - rp) ** 1.4 * 220))
                rcol = it.col(d.get("color"), "accent2")
                og.ellipse([p3[0] - rad, p3[1] - rad, p3[0] + rad, p3[1] + rad], outline=rcol + (al,), width=max(2, int(3 * S)))
                cv.paste(ov, (0, 0), ov)

        if "cur_sp" not in it.cache:
            sz_c = max(24, int(round(44 * S)))
            D = sz_c * 2
            cur = Image.new("RGBA", (D, D), (0, 0, 0, 0))
            cg = ImageDraw.Draw(cur)
            poly = [
                (D * 0.10, D * 0.08),
                (D * 0.10, D * 0.86),
                (D * 0.32, D * 0.66),
                (D * 0.50, D * 0.94),
                (D * 0.62, D * 0.88),
                (D * 0.45, D * 0.60),
                (D * 0.74, D * 0.58),
            ]
            cg.polygon(poly, fill=(255, 255, 255, 255), outline=(18, 20, 26, 255))
            cg.line(poly + [poly[0]], fill=(18, 20, 26, 255), width=max(3, int(3.5 * S)))
            it.cache["cur_sp"] = kit.shadow(cur.resize((sz_c, sz_c), Image.LANCZOS), blur=int(6 * S), dy=int(4 * S), alpha=0.35)
        sp_c = it.cache["cur_sp"]
        if abs(click_scale - 1.0) > 0.005:
            sp_c = sp_c.resize((max(1, int(sp_c.width * click_scale)), max(1, int(sp_c.height * click_scale))), Image.BILINEAR)
        sp_c = kit.with_alpha(sp_c, kit.clamp(dt / 0.12))
        cv.paste(sp_c, (int(cx - sp_c.width * 0.12), int(cy - sp_c.height * 0.10)), sp_c)

    def _draw_overlays(self, cv, sc, t):
        for it in (i for i in sc["items"] if i.type in OVERLAYS):
            if it.type == "string":
                self._draw_string(cv, sc, it, t)
            elif it.type == "pin":
                self._draw_pin(cv, sc, it, t)
            elif it.type == "vline":
                self._draw_vline(cv, sc, it, t)
            elif it.type == "rule":
                self._draw_rule(cv, sc, it, t)
            elif it.type == "fly":
                self._draw_fly(cv, sc, it, t)
            elif it.type == "particles":
                self._draw_particles(cv, sc, it, t)
            elif it.type == "light_rays":
                self._draw_light_rays(cv, sc, it, t)
            elif it.type == "cursor":
                self._draw_cursor(cv, sc, it, t)
            elif it.type == "hand_oval":
                if it.alive(t):
                    tc, th = self._centre(sc, it.d.get("target") or it.slot or [0.5, 0.5], t)
                    rx = max(40 * self.S, th[0] * 1.08)
                    ry = max(30 * self.S, th[1] * 1.08)
                    p = kit.ease_out_expo(kit.clamp((t - it.t_in) / 0.45))
                    ov_spec = it.d.get("_oval_color") or it.d.get("oval_color") or it.d.get("color")
                    ov_col = (238, 178, 20) if ov_spec == "yellow" else ((205, 42, 48) if ov_spec == "red" else it.col(ov_spec, "accent"))
                    kit.draw_hand_oval(cv, tc[0], tc[1], rx, ry, p, ov_col, max(3, int(6 * self.S)), seed=sc["i"] + 1)
            elif it.type == "camcorder_hud":
                if it.alive(t):
                    d = it.d
                    lb_off = self._letterbox_for(sc)
                    hud = kit.camcorder_hud_overlay(
                        self.W, self.H, t, label=d.get("label", d.get("text", "REC")),
                        sub=d.get("sub", "SP · ARCHIVE"), S=self.S, vhs=bool(d.get("vhs")),
                        inset_y=lb_off,
                    )
                    cv.paste(hud, (0, 0), hud)
            elif it.type == "iris_spotlight":
                if it.alive(t):
                    key = ("iris", self.W, self.H, float(it.d.get("strength", 0.72)))
                    ov = self.__dict__.setdefault("_fx_cache", {}).get(key)
                    if ov is None:
                        ov = self._fx_cache[key] = kit.iris_spotlight_overlay(self.W, self.H, strength=float(it.d.get("strength", 0.72)))
                    op_ir = kit.ease_out_cubic(kit.clamp((t - it.t_in) / 0.45))
                    sp_ir = kit.with_alpha(ov, op_ir) if op_ir < 0.99 else ov
                    cv.paste(sp_ir, (0, 0), sp_ir)
            else:
                self._draw_hand_line(cv, sc, it, t)
        # Scene-level cinematic / retro FX
        fx = sc.get("fx")
        fx_list = [fx] if isinstance(fx, str) else list(fx or [])
        if "iris_spotlight" in fx_list:
            key = ("iris_sc", self.W, self.H)
            ov = self.__dict__.setdefault("_fx_cache", {}).get(key)
            if ov is None:
                ov = self._fx_cache[key] = kit.iris_spotlight_overlay(self.W, self.H, strength=0.68)
            cv.paste(ov, (0, 0), ov)
        if "vhs_cam" in fx_list or "camcorder_hud" in fx_list:
            lb_off = self._letterbox_for(sc)
            hud = kit.camcorder_hud_overlay(
                self.W, self.H, t, label="PLAY" if "vhs_cam" in fx_list else "REC",
                sub="VHS-C · SP" if "vhs_cam" in fx_list else "CAM 01 · ARCHIVE",
                S=self.S, vhs=("vhs_cam" in fx_list), inset_y=lb_off,
            )
            cv.paste(hud, (0, 0), hud)

    def _draw_atmosphere(self, cv, sc, t):
        """Composite living volumetric atmosphere (gold_dust / emerald_rays / cinema_bokeh / light_mist)
        in front of background + midground hero subjects/charts and cleanly behind captions."""
        atm = sc.get("atmosphere")
        if not atm or fx_cinema is None:
            return
        if isinstance(atm, dict):
            preset = str(atm.get("preset", "gold_dust"))
            op = float(atm.get("opacity", 1.0))
        else:
            preset = str(atm)
            op = 1.0
        if preset.strip().lower() in ("", "none", "off", "false"):
            return
        ov = fx_cinema.render_volumetric_atmosphere(self.W, self.H, t=t, preset=preset, S=self.S)
        if ov is None:
            return
        if ov.mode != "RGBA":
            ov = ov.convert("RGBA")
        if ov.size != cv.size:
            ov = ov.resize(cv.size, Image.BILINEAR)
        if op < 0.999:
            ov = kit.with_alpha(ov, kit.clamp(op))
        cv.paste(ov, (0, 0), ov)

    def _compose_raw(self, sc, t):
        ox, oy = self._shake(sc, t)
        body = sorted((it for it in sc["items"] if it.type not in OVERLAYS), key=lambda it: it.z())
        if sc.get("_depth") is not None:
            depth_items, front_items = [], []
            for it in body:
                if (
                    it.d.get("z_depth") is not None
                    or it.d.get("behind_hero")
                    or it.d.get("in_front_of_hero")
                    or it.d.get("z_plane") is not None
                ):
                    if it.d.get("z_depth") is None and it.d.get("z_plane") is not None:
                        zp = it.d["z_plane"]
                        if isinstance(zp, (int, float)):
                            it.z_depth = float(zp)
                        elif str(zp).lower() in ("behind", "behind_hero", "bg", "back", "far"):
                            it.behind_hero = True
                        elif str(zp).lower() in ("front", "fg", "in_front_of_hero", "near"):
                            it.in_front_of_hero = True
                    depth_items.append(it)
                else:
                    front_items.append(it)
            cv = sc["_depth"].render(t, depth_items=depth_items, shake=(ox, oy))
            for it in front_items:
                it.draw(cv, t, ox, oy)
            self._draw_bubbles(cv, sc, t)
            self._draw_overlays(cv, sc, t)
            self._draw_atmosphere(cv, sc, t)
            return cv

        cv = self._bg_frame(sc, t)
        for it in body:
            it.draw(cv, t, ox, oy)
        if sc.get("_stage") is not None:
            sc["_stage"].foreground(cv, t, self.W)
        self._draw_bubbles(cv, sc, t)
        self._draw_overlays(cv, sc, t)
        self._draw_atmosphere(cv, sc, t)
        return cv

    def _compose_layered(self, sc, t):
        """Background + settled items cached once; each frame redraws only moving items and overlays."""
        if self.NO_CACHE or sc.get("_stage") is not None or sc.get("_depth") is not None:
            return None
        if self._is_stage_3d(sc) or sc.get("atmosphere"):
            return None
        if sc["camera"] in ("pan_spread", "parallax_drift") or self._bg_in_crossfade(sc, t):
            return None
        sc_fx = sc.get("fx")
        fx_l = [sc_fx] if isinstance(sc_fx, str) else list(sc_fx or [])
        if "vhs_cam" in fx_l or "camcorder_hud" in fx_l:
            return None
        if self._shake(sc, t) != (0, 0):
            return None
        body = sorted((it for it in sc["items"] if it.type not in OVERLAYS), key=lambda it: it.z())
        alive = [(n, it) for n, it in enumerate(body) if it.alive(t)]
        settled = [(n, it) for n, it in alive if t >= it.settled_at() and not (it.exit and t > it.t_out - EXIT_D)]
        if not settled:
            return None
        moving = [(n, it) for n, it in alive if (n, it) not in settled]
        last_settled = max(n for n, _ in settled)
        if any(n < last_settled for n, _ in moving):
            return None
        cam_step = round(math.floor(t * CAM_FPS)) if (sc["bg_is_image"] and (sc["camera"] != "still" or len(sc["cuts"]) > 1)) else -1
        key = (sc["i"], cam_step, self._bg_phase_key(sc, t), tuple(id(it) for _, it in settled), int(t * 8) if sc["look"].get("jitter") else 0)
        cache = self.__dict__.setdefault("_layer_cache", {})
        base = cache.get(key)
        if base is None:
            if len(cache) >= 6:
                cache.pop(next(iter(cache)))
            base = cache[key] = self._bg_frame(sc, t)
            for _, it in settled:
                it.draw(base, t)
        cv = base.copy()
        for _, it in moving:
            it.draw(cv, t)
        self._draw_bubbles(cv, sc, t)
        self._draw_overlays(cv, sc, t)
        return cv

    def _centre(self, sc, spec, t):
        """Centre + half-extent of a slot (its visible occupant if there is one) or a normalised [x, y] point."""
        if isinstance(spec, (list, tuple)) and len(spec) >= 2:
            return (float(spec[0]) * self.W, float(spec[1]) * self.H), (0.0, 0.0)
        occ = [o for o in sc["items"] if o.slot == spec and o.alive(t) and getattr(o, "bbox", None)]
        if occ:
            x, y, w, h = occ[-1].bbox
            return (x + w / 2, y + h / 2), (w / 2, h / 2)
        lay_slots = self.slots.get(sc["layout"], {})
        if spec in lay_slots:
            x, y, w, h = self.px(lay_slots[spec])
            return (x + w / 2, y + h / 2), (w / 2, h / 2)
        return (self.W * 0.5, self.H * 0.5), (0.0, 0.0)

    def _edge(self, c, half, toward):
        """Point on the border of the box (c, half) facing `toward`, pushed out a little."""
        dx, dy = toward[0] - c[0], toward[1] - c[1]
        if (dx == 0 and dy == 0) or half == (0.0, 0.0):
            return c
        pad = 10 * self.S
        k = min((half[0] + pad) / abs(dx) if dx else 1e9, (half[1] + pad) / abs(dy) if dy else 1e9)
        return (c[0] + dx * k, c[1] + dy * k)

    def _draw_hand_line(self, cv, sc, it, t):
        """Hand-drawn dashed arrow or looping thread between two slots (or [x, y] points)."""
        if not it.alive(t):
            return
        d, S = it.d, self.S
        ca, ha = self._centre(sc, d["from"], t)
        cb, hb = self._centre(sc, d["to"], t)
        pa, pb = self._edge(ca, ha, cb), self._edge(cb, hb, ca)
        p = kit.ease_out_expo(kit.clamp((t - it.t_in) / (0.9 if it.type == "arrow" else 1.2)))
        col = it.col(d.get("color"), "accent")
        seed = zlib.crc32(f"{d['from']}{d['to']}".encode())
        width = max(3, int(d.get("width", 5) * S))
        if it.type == "loops":
            pts = collage.loops_path(pa, pb, loops=int(d.get("loops", 3)), seed=seed, size=float(d.get("size", 1.0)))
            kit.draw_path(cv, pts, p, col, width)
            return
        pts = collage.hand_path(pa, pb, bend=float(d.get("bend", 0.22)), seed=seed)
        if d.get("dashed", True):
            collage.draw_dashed(cv, pts, p, col, width, dash=20 * S, gap=14 * S)
        else:
            kit.draw_path(cv, pts, p, col, width)
        if d.get("head", True) and p > 0.96:
            collage.draw_arrowhead(cv, pts, col, width, 30 * S)

    def _draw_string(self, cv, sc, it, t):
        if not it.alive(t):
            return
        ends = []
        for slot in (it.d["from"], it.d["to"]):
            occ = [o for o in sc["items"] if o.slot == slot and o.alive(t)]
            if not occ:
                return
            x, y, w, h = occ[0].rect
            ends.append((x + w / 2, y + h * 0.12))
        p = kit.ease_out_expo(kit.clamp((t - it.t_in) / 0.7))
        pts = kit.bezier(ends[0], ends[1], sag=abs(ends[1][0] - ends[0][0]) * 0.12 + 20 * self.S)
        kit.draw_path(cv, pts, p, sc["look"]["string_color"], max(3, int(5 * self.S)))

    def _horiz_motion_blur(self, pil_im, ksize):
        ksize = int(max(3, ksize) // 2 * 2 + 1)
        if cv2 is not None:
            return Image.fromarray(cv2.GaussianBlur(np.asarray(pil_im), (ksize, 1), 0))
        # Fast pure-NumPy 1D horizontal blur fallback when OpenCV is absent
        arr = np.asarray(pil_im, dtype=np.float32)
        rad = min(24, ksize // 2)
        k = np.ones(rad * 2 + 1, dtype=np.float32) / float(rad * 2 + 1)
        pad = np.pad(arr, ((0, 0), (rad, rad), (0, 0)), mode="edge")
        cs = np.cumsum(pad, axis=1)
        out = (cs[:, rad * 2:, :] - np.concatenate([np.zeros((arr.shape[0], 1, 3), np.float32), cs[:, :-rad * 2 - 1, :]], axis=1)) / float(rad * 2 + 1)
        return Image.fromarray(np.clip(out, 0, 255).astype(np.uint8))

    def frame(self, t):
        sc = self.scene_at(t)
        if sc is None:
            return Image.new("RGB", (self.W, self.H), (16, 16, 20))
        cv = self._compose(sc, t)
        i = sc["i"]
        tr = sc["transition"]
        tr_dur = 0.50 if tr in ("anamorphic_wipe", "light_sweep") else (
            0.46 if tr in ("smooth_glide", "smooth_zoom", "smooth_morph", "swish_wipe") else (
                0.38 if tr in ("whip_paper", "whip_pan_blur") else TRANS_D
            )
        )
        if i > 0 and t - sc["t0"] < tr_dur and tr != "cut":
            p_tr = kit.clamp((t - sc["t0"]) / tr_dur)
            e = kit.ease_in_out_quint(p_tr)
            a = self._compose(self.scenes[i - 1], t)
            W, H = self.W, self.H
            tr_cache = self.__dict__.setdefault("_tr_cache", {})
            if tr in ("anamorphic_wipe", "light_sweep"):
                if fx_cinema is not None:
                    flare_col = tuple(sc["look"].get("accent2", (245, 198, 72)))[:3]
                    cv_w = fx_cinema.anamorphic_flare_wipe(a, cv, p_tr, color=flare_col)
                    cv = cv_w.convert("RGB") if cv_w.mode != "RGB" else cv_w
                else:
                    cv = Image.blend(a, cv, e)
            elif tr in ("fade", "dissolve", "film_dissolve"):
                cv = Image.blend(a, cv, e)
            elif tr == "dip":
                dark = Image.new("RGB", cv.size, (10, 11, 14))
                cv = Image.blend(a, dark, e * 2) if e < 0.5 else Image.blend(dark, cv, (e - 0.5) * 2)
            elif tr == "flash":
                cv = Image.blend(Image.blend(a, cv, e), Image.new("RGB", cv.size, (248, 246, 240)), 0.55 * (1 - abs(2 * e - 1)))
            elif tr in ("smooth_zoom", "scale_in", "zoom"):
                # Ported from smooth-zoom.glsl: continuous optical dolly push-through + subtle radial blur bell
                k_sz = kit.in_out_cubic(p_tr)
                bell = math.sin(math.pi * p_tr)
                za = 1.0 + 0.22 * k_sz
                zb = 1.0 + 0.09 * (1.0 - k_sz)
                cwa, cha = W / za, H / za
                a_z = a.resize((W, H), Image.BILINEAR, box=((W - cwa) / 2, (H - cha) / 2, (W + cwa) / 2, (H + cha) / 2))
                cwb, chb = W / zb, H / zb
                b_z = cv.resize((W, H), Image.BILINEAR, box=((W - cwb) / 2, (H - chb) / 2, (W + cwb) / 2, (H + chb) / 2))
                mix_k = kit.clamp((k_sz - 0.06) / 0.88)
                mix_k = mix_k * mix_k * (3.0 - 2.0 * mix_k)
                blended = Image.blend(a_z, b_z, mix_k)
                if bell > 0.15:
                    # Fast 3-tap radial optical zoom blur (pure Pillow/NumPy, zero streaks)
                    rad_b = 0.022 * (bell ** 1.45)
                    c1w, c1h = W / (1.0 + rad_b), H / (1.0 + rad_b)
                    s1 = blended.resize((W, H), Image.BILINEAR, box=((W - c1w) / 2, (H - c1h) / 2, (W + c1w) / 2, (H + c1h) / 2))
                    cv = Image.blend(blended, s1, 0.35 * bell)
                else:
                    cv = blended
            elif tr == "smooth_glide":
                # Ported from smooth-glide.glsl: silkFlow parallax glide + 4% zoom pull + feathered seam + motion blur
                k_sg = kit.silk_flow(p_tr)
                bell = math.sin(math.pi * p_tr)
                z_sc = 1.0 + 0.04 * bell
                cw_g, ch_g = W / z_sc, H / z_sc
                a_g = a.resize((W, H), Image.BILINEAR, box=((W - cw_g) / 2, (H - ch_g) / 2, (W + cw_g) / 2, (H + ch_g) / 2))
                b_g = cv.resize((W, H), Image.BILINEAR, box=((W - cw_g) / 2, (H - ch_g) / 2, (W + cw_g) / 2, (H + ch_g) / 2))
                off = int(round((1.0 - k_sg) * W))
                out = Image.new("RGB", (W, H))
                out.paste(a_g, (off - W, 0))
                out.paste(b_g, (off, 0))
                # Soft feathered seam blend across the boundary
                f_w = max(16, int(round(W * 0.09 * bell)))
                if 2 < off < W - 2 and f_w > 4:
                    x0_f, x1_f = max(0, off - f_w), min(W, off + f_w)
                    arr_o = np.asarray(out, dtype=np.float32).copy()
                    arr_a = np.asarray(a_g, dtype=np.float32)
                    arr_b = np.asarray(b_g, dtype=np.float32)
                    u_f = np.linspace(0.0, 1.0, max(1, x1_f - x0_f), dtype=np.float32)[None, :, None]
                    u_f = u_f * u_f * (3.0 - 2.0 * u_f)
                    arr_o[:, x0_f:x1_f] = arr_a[:, x0_f:x1_f] * (1.0 - u_f) + arr_b[:, x0_f:x1_f] * u_f
                    out = Image.fromarray(np.clip(arr_o, 0, 255).astype(np.uint8))
                if 0.06 < p_tr < 0.94:
                    ksize = int(max(3, round((bell ** 1.4) * 32.0 * self.S)) // 2 * 2 + 1)
                    if ksize >= 3:
                        out = self._horiz_motion_blur(out, ksize)
                cv = out
            elif tr == "smooth_morph":
                # Ported from transitions.js:smoothMorph — gentle directional drift + synchronized scale settle + silkFlow dissolve
                k_sm = kit.silk_flow(p_tr)
                shift = int(round(W * 0.045))
                za = 1.0 + 0.045 * k_sm
                zb = 1.045 - 0.045 * k_sm
                cwa, cha = W / za, H / za
                ax0 = kit.clamp((W - cwa) / 2 + shift * k_sm, 0, max(0, W - cwa))
                a_m = a.resize((W, H), Image.BILINEAR, box=(ax0, (H - cha) / 2, ax0 + cwa, (H + cha) / 2))
                cwb, chb = W / zb, H / zb
                bx0 = kit.clamp((W - cwb) / 2 - shift * (1.0 - k_sm), 0, max(0, W - cwb))
                b_m = cv.resize((W, H), Image.BILINEAR, box=(bx0, (H - chb) / 2, bx0 + cwb, (H + chb) / 2))
                cv = Image.blend(a_m, b_m, k_sm)
            elif tr == "whip_pan_blur":
                # Ported from whip-pan.glsl: high-velocity directional whip pan + strong Gaussian motion blur
                k_wp = kit.in_out_quart(p_tr)
                bell = math.sin(math.pi * p_tr)
                off = int(round((1.0 - k_wp) * W))
                out = Image.new("RGB", (W, H))
                out.paste(a, (off - W, 0))
                out.paste(cv, (off, 0))
                if 0.04 < p_tr < 0.96:
                    ksize = int(max(5, round((bell ** 1.35) * 56.0 * self.S)) // 2 * 2 + 1)
                    out = self._horiz_motion_blur(out, ksize)
                cv = out
            elif tr == "swish_wipe":
                # Ported from transitions.js:wipe — angled feathered diagonal wipe with subtle light sheen
                k_sw = kit.in_out_quart(p_tr)
                bell = math.sin(math.pi * p_tr)
                sk = ("swish_grid", W, H)
                sgrid = tr_cache.get(sk)
                if sgrid is None:
                    yy_s, xx_s = np.mgrid[0:H, 0:W].astype(np.float32)
                    sgrid = (xx_s / max(1.0, float(W)) * 0.88 + yy_s / max(1.0, float(H)) * 0.12)
                    tr_cache[sk] = sgrid
                fth = 0.09
                edge = k_sw * (1.0 + fth * 2.0) - fth
                m_sw = np.clip((edge - sgrid) / fth, 0.0, 1.0)[..., None]
                arr = np.asarray(a, np.float32) * (1.0 - m_sw) + np.asarray(cv, np.float32) * m_sw
                sheen = np.exp(-(((sgrid - edge) / 0.035) ** 2))[..., None] * (bell * 48.0)
                cv = Image.fromarray(np.clip(arr + sheen, 0, 255).astype(np.uint8))
            elif tr == "iris_reveal":
                # Smooth circular iris spotlight reveal directly from A -> B (zero black flash!)
                k_ir = kit.soft_in_out(p_tr)
                ik = ("iris_rad", W, H)
                rad = tr_cache.get(ik)
                if rad is None:
                    yy, xx = np.mgrid[0:H, 0:W].astype(np.float32)
                    cx, cy = W * 0.5, H * 0.5
                    rad = np.hypot(xx - cx, yy - cy) / max(1.0, math.hypot(cx, cy))
                    tr_cache[ik] = rad
                r_lim = k_ir * 1.06
                mask = np.clip((r_lim - rad) * 26.0, 0.0, 1.0)[..., None]
                arr = np.asarray(a, np.float32) * (1.0 - mask) + np.asarray(cv, np.float32) * mask
                cv = Image.fromarray(np.clip(arr, 0, 255).astype(np.uint8))
            elif tr in ("zoom_blur", "speed_zoom_cut"):
                # Accelerating zoom-out A -> decelerating zoom-in B with 3-tap radial zoom blur
                amp = math.sin(math.pi * p_tr)
                if e < 0.5:
                    u = e * 2.0
                    src_im = a
                    z0 = 1.0 + 0.22 * (u * u)
                else:
                    u = (e - 0.5) * 2.0
                    src_im = cv
                    z0 = 1.24 - 0.24 * kit.ease_out_cubic(u)
                taps = (
                    (z0, 0.50),
                    (z0 * (1.0 + 0.032 * amp), 0.30),
                    (z0 * (1.0 + 0.068 * amp), 0.20),
                )
                acc = np.zeros((H, W, 3), dtype=np.float32)
                for z_t, wt in taps:
                    cw_t, ch_t = W / max(0.5, z_t), H / max(0.5, z_t)
                    sample = src_im.resize((W, H), Image.BILINEAR, box=((W - cw_t) / 2, (H - ch_t) / 2, (W + cw_t) / 2, (H + ch_t) / 2))
                    acc += np.asarray(sample, dtype=np.float32) * wt
                cv = Image.fromarray(np.clip(acc, 0, 255).astype(np.uint8))
            elif tr == "rack_dissolve":
                # Optical defocus out A -> smooth crossfade -> pull focus in B
                r_a = max(0.0, kit.ease_in_out(min(1.0, p_tr * 1.4)) * 14.0 * self.S)
                r_b = max(0.0, kit.ease_in_out(min(1.0, (1.0 - p_tr) * 1.4)) * 14.0 * self.S)
                a_b = a.filter(ImageFilter.GaussianBlur(radius=r_a)) if r_a >= 0.6 else a
                b_b = cv.filter(ImageFilter.GaussianBlur(radius=r_b)) if r_b >= 0.6 else cv
                cv = Image.blend(a_b, b_b, e)
            elif tr in ("luma_wipe", "wipe"):
                feather = max(24.0, W * 0.14)
                edge = e * (W + feather)
                xs = np.arange(W, dtype=np.float32)[None, :, None]
                mask = np.clip((edge - xs) / feather, 0.0, 1.0)
                arr = np.asarray(a, np.float32) * (1.0 - mask) + np.asarray(cv, np.float32) * mask
                cv = Image.fromarray(np.clip(arr, 0, 255).astype(np.uint8))
            elif tr == "split_wipe":
                # Crisp vertical divider wipe with sleek illuminated split line
                x_cut = int(round(e * W))
                out = a.copy()
                if x_cut > 0:
                    out.paste(cv.crop((0, 0, x_cut, H)), (0, 0))
                if 2 < x_cut < W - 2:
                    lw_s = max(2, int(round(3.5 * self.S)))
                    ImageDraw.Draw(out).rectangle([x_cut - lw_s // 2, 0, x_cut + lw_s // 2, H], fill=tuple(sc["look"]["accent"][:3]))
                cv = out
            elif tr == "ink_dissolve":
                # Deterministic low-frequency noise luma-matte ink wipe (cached noise field)
                nk = ("ink_noise", W, H)
                field = tr_cache.get(nk)
                if field is None:
                    rng_i = collage.rng_for("ink_dissolve", W, H)
                    n0 = collage.noise(W, H, max(24, int(W * 0.06)), rng_i, 1.0)
                    n1 = collage.noise(W, H, max(8, int(W * 0.018)), rng_i, 0.45)
                    f_raw = n0 + n1
                    fmin, fmax = float(f_raw.min()), float(f_raw.max())
                    field = ((f_raw - fmin) / max(1e-5, fmax - fmin)).astype(np.float32)
                    tr_cache[nk] = field
                soft = 0.14
                thr = e * (1.0 + soft) - soft * 0.5
                mask = np.clip((thr - field) / soft, 0.0, 1.0)[..., None]
                arr = np.asarray(a, np.float32) * (1.0 - mask) + np.asarray(cv, np.float32) * mask
                cv = Image.fromarray(np.clip(arr, 0, 255).astype(np.uint8))
            elif tr == "pixel_dissolve":
                # 16-bit arcade pixel-block mosaic dissolve
                amp = math.sin(math.pi * p_tr)
                blk = max(1, int(round(1.0 + amp * 36.0 * self.S)))
                src_p = a if e < 0.5 else cv
                if blk > 1:
                    sw_p = max(2, W // blk)
                    sh_p = max(2, H // blk)
                    cv = src_p.resize((sw_p, sh_p), Image.NEAREST).resize((W, H), Image.NEAREST)
                else:
                    cv = src_p
            elif tr == "vhs_glitch":
                mix = Image.blend(a, cv, e)
                arr = np.asarray(mix, dtype=np.float32).copy()
                amp = math.sin(math.pi * p_tr)
                sh = max(2, int(round(amp * 22 * self.S)))
                if sh < W // 3:
                    arr[:, :-sh, 0] = arr[:, sh:, 0]
                    arr[:, sh:, 2] = arr[:, :-sh, 2]
                band_y = int(p_tr * H)
                bh = max(12, int(H * 0.08))
                y0, y1 = max(0, band_y - bh // 2), min(H, band_y + bh // 2)
                if y1 > y0:
                    arr[y0:y1] = np.roll(arr[y0:y1], int(amp * 48 * self.S), axis=1)
                    arr[y0:y1] = np.clip(arr[y0:y1] + 55.0 * amp, 0, 255)
                cv = Image.fromarray(np.clip(arr, 0, 255).astype(np.uint8))
            elif tr == "crt_power":
                beam = Image.new("RGB", (W, H), (8, 8, 14))
                if e < 0.5:
                    q = max(0.02, 1.0 - e * 2.0)
                    nh = max(4, int(H * q))
                    beam.paste(a.resize((W, nh), Image.BILINEAR), (0, (H - nh) // 2))
                else:
                    q = max(0.02, (e - 0.5) * 2.0)
                    nh = max(4, int(H * q))
                    beam.paste(cv.resize((W, nh), Image.BILINEAR), (0, (H - nh) // 2))
                if 0.38 < e < 0.62:
                    ImageDraw.Draw(beam).rectangle([0, H // 2 - max(2, int(4 * self.S)), W, H // 2 + max(2, int(4 * self.S))], fill=(215, 252, 255))
                cv = beam
            elif tr in ("film_burn", "light_leak_warm"):
                # Organic warm amber screen-blend optical light leak across the cut
                amp = math.sin(math.pi * p_tr)
                base = np.asarray(Image.blend(a, cv, e), dtype=np.float32)
                gk = ("leak_grid", W, H)
                grid = tr_cache.get(gk)
                if grid is None:
                    yy_l, xx_l = np.mgrid[0:H, 0:W].astype(np.float32)
                    grid = (xx_l / max(1.0, float(W)), yy_l / max(1.0, float(H)))
                    tr_cache[gk] = grid
                xn, yn = grid
                lobe1 = np.exp(-(((xn - p_tr) / 0.30) ** 2 + ((yn - 0.35) / 0.58) ** 2))
                lobe2 = np.exp(-(((xn - (p_tr * 0.8 + 0.15)) / 0.24) ** 2 + ((yn - 0.72) / 0.45) ** 2)) * 0.72
                leak_m = np.clip((lobe1 + lobe2) * amp, 0.0, 1.0)[..., None]
                leak_rgb = leak_m * np.array([[[255.0, 152.0, 48.0]]], dtype=np.float32) * 0.92
                # Screen blend for silky optical glow without ugly clipping
                arr = 255.0 - ((255.0 - base) * (255.0 - np.clip(leak_rgb, 0.0, 255.0))) / 255.0
                cv = Image.fromarray(np.clip(arr, 0, 255).astype(np.uint8))
            elif tr in ("iris", "iris_wipe"):
                # Cached isotropic circular radial wipe mask (true circle in both 16:9 and 9:16)
                ik = ("iris_rad", W, H)
                rad = tr_cache.get(ik)
                if rad is None:
                    yy, xx = np.mgrid[0:H, 0:W].astype(np.float32)
                    cx, cy = W * 0.5, H * 0.5
                    max_r = max(1.0, math.hypot(cx, cy))
                    rad = np.hypot(xx - cx, yy - cy) / max_r
                    tr_cache[ik] = rad
                if e < 0.5:
                    r_lim = max(0.0, (1.0 - e * 2.0) * 1.06)
                    mask = np.clip((r_lim - rad) * 24.0, 0.0, 1.0)[..., None]
                    arr = np.asarray(a, np.float32) * mask
                else:
                    r_lim = max(0.0, (e - 0.5) * 2.0 * 1.06)
                    mask = np.clip((r_lim - rad) * 24.0, 0.0, 1.0)[..., None]
                    arr = np.asarray(cv, np.float32) * mask
                cv = Image.fromarray(np.clip(arr, 0, 255).astype(np.uint8))
            elif tr in ("whip_paper", "pan_spread"):
                # Continuous shared paper tabletop horizontal whip-pan with heavy directional motion blur (0.38s, ksize up to 48*S)
                off = int((1.0 - e) * W)
                out = Image.new("RGB", cv.size)
                out.paste(a, (off - W, 0))
                out.paste(cv, (off, 0))
                if 0.04 < p_tr < 0.96:
                    strength = math.sin(math.pi * p_tr)
                    ksize = int(max(3, round(strength * 48.0 * self.S)) // 2 * 2 + 1)
                    if ksize >= 3:
                        out = self._horiz_motion_blur(out, ksize)
                cv = out
            elif tr in ("slide", "paper_slide", "whip", "whip_left", "whip_right"):
                dir_sign = -1 if tr == "whip_right" else 1
                off = int((1.0 - e) * W) * dir_sign
                out = Image.new("RGB", cv.size)
                if dir_sign > 0:
                    out.paste(a, (off - W, 0))
                    out.paste(cv, (off, 0))
                else:
                    out.paste(a, (W + off, 0))
                    out.paste(cv, (off, 0))
                if tr in ("whip", "whip_left", "whip_right") and 0.06 < p_tr < 0.94:
                    strength = math.sin(math.pi * p_tr)
                    ksize = int(max(3, round(strength * 38.0 * self.S)) // 2 * 2 + 1)
                    if ksize >= 3:
                        out = self._horiz_motion_blur(out, ksize)
                cv = out
            else:
                cv = Image.blend(a, cv, e)

        # CRT scanlines & optional VHS chromatic aberration
        sc_fx = sc.get("fx")
        sc_fx_list = [sc_fx] if isinstance(sc_fx, str) else list(sc_fx or [])
        if "light_leak" in sc_fx_list:
            cv = mg_text_fx.apply_light_leak(cv, t, intensity=0.22)
        if self.look.get("scanlines") or "crt_scanlines" in sc_fx_list or "vhs_cam" in sc_fx_list:
            cv = kit.crt_scanlines(cv, strength=float(self.look.get("scanlines_strength", 0.14)),
                                   chroma=("vhs_cam" in sc_fx_list or bool(self.look.get("vhs_chroma"))))
        lb = self._letterbox_for(sc)
        if lb:
            g = ImageDraw.Draw(cv)
            bh = int(self.H * lb)
            g.rectangle([0, 0, self.W, bh], fill=(0, 0, 0))
            g.rectangle([0, self.H - bh, self.W, self.H], fill=(0, 0, 0))
        self._draw_captions(cv, t)
        return cv

    # ------------------------------------------------------------------ encode
    def vf(self, preview):
        if preview:
            return []
        f = [x for x in (self.look.get("grade"),) if x]
        if self.look.get("vignette"):
            f.append("vignette=angle=PI/5")
        if self.look.get("grain"):
            f.append(f"noise=alls={self.look['grain']}:allf=t")
        return f


_ENG = None
_ENG_KEY = None


def is_mobile():
    """Detects whether running on an Android / Termux / AntiGem mobile environment."""
    return (
        os.environ.get("IS_MOBILE") in ("1", "true", "True")
        or os.environ.get("ANDROID_ROOT") is not None
        or os.environ.get("ANDROID_DATA") is not None
        or os.path.exists("/data/data/com.termux")
        or os.environ.get("TERMUX_VERSION") is not None
        or os.environ.get("ANTIGEM_MOBILE") is not None
    )


def _resolve_encode_params(e, preview, preset="fast", crf=None):
    if crf is None or crf <= 0:
        if preview or preset == "draft":
            crf = 26 if preview else 28
        elif preset == "turbo":
            crf = 24
        elif preset == "fast":
            crf = 22
        else:
            crf = 22 if e.look.get("grain") else 19
    enc_preset = "ultrafast" if (preview or preset in ("draft", "turbo")) else "veryfast"
    return enc_preset, str(int(crf))


def _render_chunk(job):
    if len(job) >= 9:
        edit, scale, f0, f1, out, preview, fps, preset, crf = job[:9]
    else:
        edit, scale, f0, f1, out, preview = job[:6]
        fps, preset, crf = None, ("draft" if preview else "quality"), None
    global _ENG, _ENG_KEY
    key = (os.path.abspath(edit), round(float(scale), 5))
    if _ENG is None or _ENG_KEY != key:
        _ENG = Engine(edit, scale)
        _ENG_KEY = key
    e = _ENG
    if fps:
        e.fps = int(fps)
    cmd = ["ffmpeg", "-y", "-loglevel", "error", "-f", "rawvideo", "-pix_fmt", "rgb24", "-s", f"{e.W}x{e.H}",
           "-r", str(e.fps), "-i", "-"]
    vf = e.vf(preview)
    if vf:
        cmd += ["-vf", ",".join(vf)]
    enc_preset, crf_s = _resolve_encode_params(e, preview, preset=preset, crf=crf)
    cmd += ["-c:v", "libx264", "-preset", enc_preset, "-crf", crf_s,
            "-r", str(e.fps), "-video_track_timescale", str(e.fps * 512),
            "-pix_fmt", "yuv420p", "-threads", "2", "-g", str(e.fps * 2), out]
    pr = subprocess.Popen(cmd, stdin=subprocess.PIPE)
    prev_key, prev = None, None
    for idx, fr in enumerate(range(f0, f1)):
        t = fr / e.fps
        k = e.frame_key(t)
        if k is None or k != prev_key:
            prev, prev_key = e.frame(t).tobytes(), k
        pr.stdin.write(prev)
        if idx > 0 and idx % 200 == 0:
            gc.collect()
            time.sleep(0.001)
    pr.stdin.close()
    if pr.wait() != 0:
        raise RuntimeError(f"ffmpeg failed on chunk {out}")
    return out


def _render_direct(e, f_start, f_end, out, preview, t_from, t_to, preset="fast", crf=None, threads=None, no_audio=False):
    """Direct single-process streaming directly to one FFmpeg pipe (Anti-Offline Mobile Shield)."""
    cmd = ["ffmpeg", "-y", "-loglevel", "error", "-f", "rawvideo", "-pix_fmt", "rgb24", "-s", f"{e.W}x{e.H}",
           "-r", str(e.fps), "-i", "-"]
    if not no_audio and e.audio and os.path.exists(e.audio):
        cmd += ["-ss", f"{t_from:.3f}", "-t", f"{t_to - t_from:.3f}", "-i", e.audio,
                "-map", "0:v", "-map", "1:a", "-c:a", "aac", "-b:a", "192k", "-shortest"]
    else:
        cmd += ["-an"]

    vf = e.vf(preview)
    if vf:
        cmd += ["-vf", ",".join(vf)]

    enc_preset, crf_s = _resolve_encode_params(e, preview, preset=preset, crf=crf)
    if threads is None:
        available_cpus = os.cpu_count() or 4
        threads = str(max(1, min(available_cpus - 1, 3)))

    cmd += ["-c:v", "libx264", "-preset", enc_preset, "-crf", crf_s,
            "-r", str(e.fps), "-video_track_timescale", str(e.fps * 512),
            "-pix_fmt", "yuv420p", "-threads", str(threads), "-movflags", "+faststart", out]

    total_frames = max(1, f_end - f_start)
    t0 = time.time()
    print(f"▶ [Anti-Offline Stream] {preset} ({e.W}x{e.H} @ {e.fps}fps) | {total_frames} frames ({total_frames / e.fps:.1f}s) | threads: {threads}", flush=True)

    pr = subprocess.Popen(cmd, stdin=subprocess.PIPE)
    prev_key, prev = None, None
    last_print = 0.0

    try:
        for idx, fr in enumerate(range(f_start, f_end)):
            t = fr / e.fps
            k = e.frame_key(t)
            if k is None or k != prev_key:
                prev = e.frame(t).tobytes()
                prev_key = k
            pr.stdin.write(prev)

            if idx % 8 == 0:
                time.sleep(0.005)  # Yield GIL for AntiGem / Termux WebSocket heartbeat
            if idx > 0 and idx % 200 == 0:
                gc.collect()

            now = time.time()
            if now - last_print >= 0.8 or idx == total_frames - 1:
                elapsed = now - t0
                fps_cur = (idx + 1) / max(0.001, elapsed)
                eta = (total_frames - (idx + 1)) / max(0.001, fps_cur)
                pct = int((idx + 1) * 100 / total_frames)
                print(f"  → [{pct:3d}%] {idx + 1}/{total_frames} frames | {fps_cur:.1f} fps | ETA: {eta:.0f}s", flush=True)
                last_print = now
    finally:
        if pr.stdin:
            pr.stdin.close()
        rc = pr.wait()
        print()

    if rc != 0:
        raise RuntimeError(f"FFmpeg encoding failed with exit code {rc}")
    dt = time.time() - t0
    print(f"✓ Render Complete: {out} ({probe_duration(out):.1f}s) in {dt:.1f}s ({total_frames / max(0.1, dt):.1f} fps)")


def default_workers():
    if is_mobile():
        return 1
    cpus = os.cpu_count() or 2
    avail = None
    try:
        if os.path.exists("/proc/meminfo"):
            avail = int(open("/proc/meminfo").read().split("MemAvailable:")[1].split()[0]) / 1024.0
    except Exception:
        avail = None
    if avail is None:
        try:
            out = subprocess.run(["sysctl", "-n", "hw.memsize"], capture_output=True, text=True).stdout.strip()
            if out.isdigit():
                avail = (int(out) / (1024.0 * 1024.0)) * 0.55
        except Exception:
            pass
    if avail is None:
        try:
            avail = (os.sysconf("SC_PHYS_PAGES") * os.sysconf("SC_PAGE_SIZE")) / (1024.0 * 1024.0) * 0.55
        except Exception:
            avail = 4096.0
    if avail <= 3500:
        return 1
    return max(1, min(cpus - 2, int(avail // 600), 4))


def _cues_is_stub(path="cues.tsv"):
    """True only if cues.tsv is missing, has explicit '# STUB' marker, or has <= 1 non-comment data line."""
    if not os.path.exists(path):
        return True
    try:
        raw_lines = [l.strip() for l in open(path, encoding="utf-8") if l.strip()]
    except Exception:
        return True
    if any("# STUB" in l.upper() or "#STUB" in l.upper() for l in raw_lines):
        return True
    data_lines = [l for l in raw_lines if not l.startswith("#")]
    return len(data_lines) <= 1


def _ensure_audio_mix():
    """Runs once in the parent process before spawning render workers (eliminates multi-worker race conditions)."""
    cues_is_stub = _cues_is_stub("cues.tsv")
    if os.path.exists("VO.wav") and (not os.path.exists("mix.wav") or cues_is_stub):
        try:
            mix_script = os.path.join(os.path.dirname(os.path.dirname(os.path.abspath(__file__))), "mix.py")
            if cues_is_stub:
                subprocess.run([
                    sys.executable, mix_script, "--autocues",
                    *(["--lines", "VO.tsv"] if os.path.exists("VO.tsv") else []),
                    *(["--words", "WORDS.tsv"] if os.path.exists("WORDS.tsv") else []),
                ], check=False)
            if os.path.exists("cues.tsv"):
                subprocess.run([
                    sys.executable, mix_script, "cues.tsv", "--vo", "VO.wav",
                    *(["--lines", "VO.tsv"] if os.path.exists("VO.tsv") else []),
                    *(["--words", "WORDS.tsv"] if os.path.exists("WORDS.tsv") else []),
                    "--out", "mix.wav",
                ], check=False)
        except Exception:
            pass


def render_video(edit, scale, out, preview, workers=None, t_from=0.0, t_to=None, preset="fast", fps=None, crf=None, no_audio=False):
    if not no_audio:
        _ensure_audio_mix()
    e = Engine(edit, scale)
    if fps:
        e.fps = int(fps)
    for w in e.warnings:
        print("⚠", w)
    t_to_eff = min(t_to, e.dur) if t_to is not None else e.dur
    f_start = max(0, int(round(t_from * e.fps)))
    f_to_raw = t_to_eff * e.fps
    if abs(f_to_raw - round(f_to_raw)) < 1e-2:
        f_end = int(round(f_to_raw))
    else:
        f_end = int(math.ceil(f_to_raw))
    f_end = max(f_start + 1, f_end)
    t_to = t_to_eff

    mobile = is_mobile()
    if workers is None or workers <= 0:
        workers = 1 if mobile else default_workers()
    if mobile and not os.environ.get("FORCE_MULTIPROCESS"):
        workers = 1

    # Anti-Offline Shield on mobile, or when 1 worker / very short clip
    if workers <= 1 or (f_end - f_start) < 96:
        if mobile:
            print("🛡️ Anti-Offline Shield Active: Direct In-Memory Stream (<140MB RAM, Anti-Drop Heartbeat Active)", flush=True)
        _render_direct(e, f_start, f_end, out, preview, t_from, t_to, preset=preset, crf=crf, threads=None, no_audio=no_audio)
        return

    n_chunks = max(1, min(workers * 3, (f_end - f_start) // 48))
    edges = [f_start + (f_end - f_start) * k // n_chunks for k in range(n_chunks + 1)]
    os.makedirs("_chunks", exist_ok=True)
    jobs = [
        (edit, scale, a, b, f"_chunks/c{k:03d}.mp4", preview, e.fps, preset, crf)
        for k, (a, b) in enumerate(zip(edges, edges[1:]))
    ]
    t0 = time.time()
    print(f"rendering {f_end - f_start} frames ({(f_end - f_start) / e.fps:.1f}s) at {e.W}x{e.H} "
          f"in {len(jobs)} chunks on {workers} workers ...", flush=True)
    from concurrent.futures import ThreadPoolExecutor, as_completed
    script_path = os.path.abspath(__file__)
    run_cwd = os.getcwd()
    run_env = os.environ.copy()

    def _run_chunk_proc(job_tuple):
        cmd_c = [sys.executable, script_path, "--_chunk", json.dumps(list(job_tuple))]
        res = subprocess.run(cmd_c, cwd=run_cwd, env=run_env, capture_output=True, text=True)
        if res.returncode != 0:
            err_msg = (res.stderr or res.stdout or "").strip()
            raise RuntimeError(f"chunk worker failed ({job_tuple[4]}): {err_msg}")
        return job_tuple[4]

    with ThreadPoolExecutor(max_workers=workers) as pool:
        futs = [pool.submit(_run_chunk_proc, j) for j in jobs]
        for k, fut in enumerate(as_completed(futs), 1):
            fut.result()
            gc.collect()
            print(f"  chunk {k}/{len(jobs)}  ({time.time() - t0:.0f}s)", flush=True)
    with open("_chunks/list.txt", "w", encoding="utf-8") as f:
        for j in jobs:
            f.write(f"file '{os.path.abspath(j[4])}'\n")
    cmd = ["ffmpeg", "-y", "-loglevel", "error", "-f", "concat", "-safe", "0", "-i", "_chunks/list.txt"]
    if not no_audio and e.audio and os.path.exists(e.audio):
        cmd += ["-ss", f"{t_from:.3f}", "-t", f"{t_to - t_from:.3f}", "-i", e.audio, "-map", "0:v", "-map", "1:a",
                "-c:a", "aac", "-b:a", "192k", "-shortest"]
    else:
        cmd += ["-an"]
    cmd += ["-c:v", "copy", "-video_track_timescale", str(e.fps * 512), "-movflags", "+faststart", out]
    subprocess.run(cmd, check=True)
    for j in jobs:
        try:
            os.remove(j[4])
        except Exception:
            pass
    dt = time.time() - t0
    print(f"✓ {out}  {probe_duration(out):.1f}s video in {dt:.0f}s ({(f_end - f_start) / max(1, dt):.1f} fps)")


def _collect_visual_events(e):
    """Return sorted [(timestamp, label), ...] of all visual beats consistently for check() & pacing()."""
    raw_events = []
    for sc in e.scenes:
        raw_events.append((sc["t0"], f"scene {sc['id']}"))
        for tc, _ in sc["cuts"][1:]:
            raw_events.append((tc, f"scene {sc['id']} cut"))
        if sc.get("bg_to") and "_bg_fade_t" in sc:
            raw_events.append((sc["_bg_fade_t"], f"scene {sc['id']} bg_fade"))
        for bev in sc.get("_bg_events") or []:
            if isinstance(bev, dict) and "t" in bev:
                raw_events.append((bev["t"], f"scene {sc['id']} bg_event"))
        for it in sc["items"]:
            lbl = it.d.get("text") or it.d.get("name") or it.d.get("src") or it.d.get("title") or it.type
            raw_events.append((it.t_in, f"scene {sc['id']} {it.type}:{str(lbl)[:22]}"))
            for key_s in ("_wipe_t", "_swap_t", "_popout_t", "_contour_t", "_reveal"):
                if key_s in it.d:
                    raw_events.append((it.d[key_s], f"scene {sc['id']} {key_s[1:]}"))
            for sub in (
                (it.d.get("items") or [])
                + (it.d.get("points") or [])
                + (it.d.get("rows") or [])
                + (it.d.get("assembly") or [])
            ):
                if isinstance(sub, dict) and "_t" in sub:
                    raw_events.append((sub["_t"], f"scene {sc['id']} {it.type}:sub"))
    raw_events.sort(key=lambda x: x[0])
    return raw_events


def _draw_strip_label(out, g, x, y, tw, hdr, text, fill=(242, 244, 248)):
    """Render contact-sheet / QC header label with real Devanagari shaping (zero □□□ tofu)."""
    txt = kit.sanitize_scene_text(str(text or ""))[:52]
    if not txt:
        return
    max_w = max(24, tw - 12)
    if kit.DEV.search(txt):
        if (not kit.RAQM_OK) and kit.HAS_COMPLEX_SHAPING:
            try:
                font_rel = kit._font_rel("body", txt)
                gim = kit._libass_render_text(txt, font_rel, 14, fill[:3])
                if gim.width > max_w:
                    gim = gim.crop((0, 0, max_w, gim.height))
                if gim.height > hdr - 4:
                    gim = kit.fit_into(gim, max_w, hdr - 4)
                py = y + max(2, (hdr - gim.height) // 2)
                out.paste(gim, (int(x + 6), int(py)), gim)
                return
            except Exception:
                pass
        try:
            f_dev = kit.font("body", 14, txt)
            g.text((x + 6, y + max(2, (hdr - 16) // 2)), txt, font=f_dev, fill=fill)
            return
        except Exception:
            pass
    try:
        f_lat = kit.font("mono", 13, txt)
        g.text((x + 6, y + max(2, (hdr - 14) // 2)), txt, font=f_lat, fill=fill)
    except Exception:
        g.text((x + 6, y + 6), txt, fill=fill)


def check(edit):
    e = Engine(edit)
    print(f"style {e.style_name} · {e.aspect} · {e.W}x{e.H} · {e.dur:.1f}s · {len(e.scenes)} scenes · captions: {e.cap_style if e.phrases else 'off'}")
    gaps = 0
    for sc in e.scenes:
        its = sorted(sc["items"], key=lambda x: x.t_in)
        bg_ok = sc["bg_is_image"] or kit.is_proc_bg(sc["bg"]) or sc.get("_stage") is not None or sc.get("_depth") is not None
        d25_tag = " [2.5D]" if sc.get("_depth") is not None else ""
        print(f"\n[{sc['id']}] {sc['t0']:6.2f}-{sc['t1']:6.2f}s  {sc['layout']:8} bg={sc['bg']}{'' if bg_ok else ' (MISSING)'}{d25_tag}  cam={sc['camera']}  tr={sc['transition']}")
        prev = sc["t0"]
        for tc, rect in sc["cuts"][1:]:
            print(f"   {tc:6.2f}          cut         {'':7} framing {tuple(round(v, 2) for v in rect)}")
        for it in its:
            what = (
                it.d.get("text") or it.d.get("name") or it.d.get("src") or it.d.get("title") or it.d.get("label")
                or (f"🙂 {it.d.get('cast')} ({len(it.d.get('actions', []))} actions)" if it.type == "character" else "")
                or (f"{it.d.get('from')}→{it.d.get('to')}" if it.type in ("string", "rule", "fly", "arrow") else "")
            )
            miss = ""
            if it.type in ("asset", "photo") and not find_image(it.d.get("name") or it.d.get("src")):
                miss = "  ✗ MISSING IMAGE"
                e.warnings.append(f"scene {sc['id']}: image {what!r} missing")
            print(f"   {it.t_in:6.2f}-{min(it.t_out, sc['t1']):6.2f}  {it.type:11} {str(it.slot or ''):7} {str(what)[:48]}{miss}")
            if it.t_in - prev > 3.2:
                gaps += 1
                print(f"   ⚠ {it.t_in - prev:.1f}s gap before this item -- add a beat (asset/keyword)")
            prev = max(prev, it.t_in)
        if sc["t1"] - prev > 3.5 and sc["t1"] - sc["t0"] > 3.5:
            gaps += 1
            print(f"   ⚠ {sc['t1'] - prev:.1f}s with no new visual -- add a beat (keyword, asset, stamp, callout)")
    events = [t_ev for t_ev, _ in _collect_visual_events(e)]
    bare = []
    for lid, (ls, le) in sorted(e.tl.lines().items()):
        if le - ls > 2.0 and not any(ls - 0.3 <= ev <= le for ev in events):
            bare.append(lid)
    ev_gaps = [b - a for a, b in zip(events, events[1:])]
    src_lbl = "/".join(sorted(getattr(e.tl, "sources", set()) or {"exact"}))
    print(f"\nsync: {len(e.tl.words)} words, " + (f"ALL exact ({src_lbl} timestamps)" if not e.tl.estimated_lines
          else f"⚠ ESTIMATED timing on lines {', '.join(sorted(e.tl.estimated_lines))} -- re-run `studio.py voice` for exact sync"))
    if e.tl.estimated_lines:
        e.warnings.append("word timings are estimated for some lines (visuals may land up to ~0.4 s off)")
    print(f"density: {len(events)} visual events over {e.dur:.0f}s = one every {e.dur / max(1, len(events)):.1f}s "
          f"(target ≤ 2.0s); longest gap {max(ev_gaps or [0]):.1f}s")
    if bare:
        e.warnings.append(f"lines with NO visual while spoken: {', '.join(bare)} -- add a beat cued to a word in each")
    same = [b["id"] for a, b in zip(e.scenes, e.scenes[1:]) if a["layout"] == b["layout"] and a["layout"] != "clean"]
    if same:
        e.warnings.append(f"scenes {', '.join(same)} repeat the previous scene's layout -- vary layouts for rhythm")
    text_types = {"title", "keyword", "stamp", "callout", "lower_third", "quote"}
    is_visual_style = e.style_name in ("sticker", "stickman", "stickman_hybrid", "doodle", "noir", "crime", "suspense")
    for sc in e.scenes:
        n_text = sum(1 for it in sc["items"] if it.type in text_types)
        if n_text > 2:
            e.warnings.append(f"scene {sc['id']}: text clutter ({n_text} competing text items) -- obey Rule of One Main Idea per beat!")
        if is_visual_style:
            for it in sc["items"]:
                txt = it.d.get("text") or ""
                words = txt.split()
                if it.type in ("title", "keyword", "quote", "callout") and len(words) > 6:
                    e.warnings.append(
                        f"scene {sc['id']}: book-style typography ('{txt[:32]}...' has {len(words)} words) "
                        f"-- in {e.style_name} style, typography is only for NAMING or HIGHLIGHTING (1-4 words)."
                    )
    if e.dur / max(1, len(events)) > 2.0:
        e.warnings.append(f"visual density too low ({e.dur / max(1, len(events)):.1f}s per beat, target ≤ 2.0s): "
                          f"add cuts, keywords, cut-outs, callouts -- see PLAN.md (`studio.py plan`)")
    for line in variety.summary(e.variety):
        print(line)
    print()
    for w in e.warnings:
        print("⚠", w)
    vox_viols = [w for w in e.warnings if "VOX QUALITY VIOLATION" in str(w)]
    if vox_viols:
        print(f"\n⚠ VOX QUALITY GATE FAILED: {len(vox_viols)} violation(s) detected in {e.style_name!r} edit!")
        print("  Fix: Use full-bleed multi-plane `diorama_3d` scenes (clouds + horizon + landmark + hero + fg bokeh),")
        print("       set `\"captions\": \"vox_pill\"` (or `\"off\"`), and remove all legacy `cone`/`ring`/`paper_fade`/`torn`/void cutouts.")
        print("       Tip: Re-generate via `python3 core/story_director.py --project <dir> --style vox --mode mix`.")
    anti_rep_viols = [w for w in e.warnings if "ANTI-REPETITION VIOLATION" in str(w)]
    if anti_rep_viols:
        print(f"\n⚠ ANTI-REPETITION QUALITY GATE FAILED: {len(anti_rep_viols)} violation(s) detected in {e.style_name!r} edit!")
        print("  Fix: Remove `variety.auto=false` (let variety engine auto-rotate) or vary consecutive transitions, cameras/diorama moves, and item entrances.")
    print(f"{'✓ edit OK' if not e.warnings else f'{len(e.warnings)} warning(s)'}; {gaps} long static stretch(es)")
    return e


def pacing(edit):
    """Audit consecutive visual gaps (>2.0s in 0-30s hook, >3.5s in body) and >=0.70s pre-cut reveal holds."""
    e = Engine(edit)
    raw_events = _collect_visual_events(e)
    # Append end of video to measure trailing dead air
    timeline_pts = list(raw_events) + [(e.dur, "END")]

    hook_warns = []
    body_warns = []
    hook_max = 0.0
    body_max = 0.0
    for (ta, la), (tb, lb) in zip(timeline_pts, timeline_pts[1:]):
        gap = tb - ta
        if ta < 30.0:
            hook_max = max(hook_max, gap)
            if gap > 2.0:
                hook_warns.append((ta, tb, gap, la, lb))
        else:
            body_max = max(body_max, gap)
            if gap > 3.5:
                body_warns.append((ta, tb, gap, la, lb))

    short_holds = []
    for sc in e.scenes:
        for it in sc["items"]:
            hold = min(it.t_out, sc["t1"]) - it.t_in
            if hold < 0.70:
                lbl = it.d.get("text") or it.d.get("name") or it.d.get("src") or it.type
                short_holds.append((sc["id"], it.t_in, hold, f"{it.type}:{str(lbl)[:24]}"))

    avg_beat = e.dur / max(1, len(raw_events))
    print(f"PACING AUDIT · {e.style_name} · {e.dur:.1f}s · {len(raw_events)} visual beats (avg {avg_beat:.2f}s/beat)")
    print(f"  hook (0-30s) max gap: {hook_max:.2f}s (limit ≤ 2.00s) · {'PASS' if not hook_warns else f'WARN ({len(hook_warns)})'}")
    for ta, tb, gap, la, lb in hook_warns:
        print(f"    ⚠ HOOK GAP {gap:.2f}s  [{ta:5.2f}s -> {tb:5.2f}s]  {la} -> {lb}")
    print(f"  body (>30s)  max gap: {body_max:.2f}s (limit ≤ 3.50s) · {'PASS' if not body_warns else f'WARN ({len(body_warns)})'}")
    for ta, tb, gap, la, lb in body_warns:
        print(f"    ⚠ BODY GAP {gap:.2f}s  [{ta:5.2f}s -> {tb:5.2f}s]  {la} -> {lb}")
    print(f"  pre-cut reveal holds (≥ 0.70s): {'PASS' if not short_holds else f'WARN ({len(short_holds)})'}")
    for sid, ti, hld, desc in short_holds:
        print(f"    ⚠ SHORT HOLD {hld:.2f}s  scene {sid} @ {ti:5.2f}s  {desc}")
    ok = (not hook_warns) and (not body_warns) and (not short_holds)
    print(f"{'✓ PACING PASS' if ok else '⚠ PACING WARNINGS FOUND'}")
    return {
        "ok": ok, "events": len(raw_events), "avg_beat": avg_beat,
        "hook_max_gap": hook_max, "body_max_gap": body_max,
        "hook_warns": hook_warns, "body_warns": body_warns, "short_holds": short_holds,
    }


def stills(edit, times, scale=1.0):
    e = Engine(edit, scale)
    os.makedirs("_stills", exist_ok=True)
    paths = []
    for t in times:
        p = f"_stills/t{t:07.2f}.png"
        e.frame(t).save(p)
        paths.append(p)
        print(p)
    return paths


def sheet(edit, every=6.0, cols=4, scale=0.5):
    e = Engine(edit, scale)
    every = max(0.25, float(every))
    ts = [x * every + every / 2 for x in range(int(e.dur // every))]
    if not ts:
        ts = [min(max(0.0, e.dur * 0.5), max(0.0, e.dur - 0.05))]
    tw = 480 if e.aspect == "16:9" else 270
    th = int(tw * e.H / e.W)
    rows = max(1, math.ceil(len(ts) / cols))
    out = Image.new("RGB", (cols * tw, rows * (th + 24)), (30, 30, 30))
    g = ImageDraw.Draw(out)
    for k, t in enumerate(ts):
        fr = e.frame(t).resize((tw, th), Image.BILINEAR)
        x, y = (k % cols) * tw, (k // cols) * (th + 24)
        out.paste(fr, (x, y + 24))
        sc = e.scene_at(t)
        sid = sc["id"] if sc else "00"
        _draw_strip_label(out, g, x, y, tw, 24, f"{int(t // 60)}:{t % 60:04.1f}  scene {sid}", fill=(230, 230, 230))
    os.makedirs("_stills", exist_ok=True)
    out.save("_stills/sheet.jpg", quality=88)
    print("_stills/sheet.jpg")


def qc(edit, cols=4, scale=0.5):
    """Build _stills/qc.jpg overlay-landing contact sheet capturing every scene & visual item +0.25s after landing."""
    e = Engine(edit, scale)
    raw_targets = []
    for sc in e.scenes:
        t_sc = min(max(sc["t0"], sc["t0"] + 0.25), max(sc["t0"], sc["t1"] - 0.05))
        raw_targets.append((t_sc, f"S{sc['id']} [{sc['layout']}]"))
        for it in sorted(sc["items"], key=lambda x: x.t_in):
            t_cap = min(it.t_in + 0.25, max(it.t_in, min(it.t_out, sc["t1"]) - 0.05))
            name_lbl = it.d.get("text") or it.d.get("name") or it.d.get("src") or it.d.get("title") or it.d.get("label") or ""
            short_n = str(name_lbl).replace("\n", " ")[:18]
            tag = f"S{sc['id']} {it.type}" + (f":{short_n}" if short_n else "")
            raw_targets.append((t_cap, tag))
            for sub_k, sub_lbl in (("_wipe_t", "wipe"), ("_swap_t", "swap"), ("_popout_t", "popout"), ("_contour_t", "contour")):
                if sub_k in it.d:
                    t_sub = min(it.d[sub_k] + 0.25, max(it.d[sub_k], sc["t1"] - 0.05))
                    raw_targets.append((t_sub, f"S{sc['id']} {sub_lbl}"))
    if not raw_targets:
        raw_targets = [(min(0.25, max(0.0, e.dur * 0.5)), "S01")]
    raw_targets.sort(key=lambda x: x[0])

    # Deduplicate frames within 0.15s while keeping concise combined labels
    samples = []
    for t_val, lbl in raw_targets:
        if samples and abs(t_val - samples[-1][0]) < 0.15:
            prev_t, prev_lbl = samples[-1]
            if lbl not in prev_lbl and len(prev_lbl) < 42:
                samples[-1] = (max(prev_t, t_val), prev_lbl + " + " + lbl.split(" ", 1)[-1])
        else:
            samples.append((t_val, lbl))

    tw = 480 if e.aspect == "16:9" else 270
    th = int(tw * e.H / e.W)
    hdr = 28
    rows = max(1, math.ceil(len(samples) / cols))
    out = Image.new("RGB", (cols * tw, rows * (th + hdr)), (22, 24, 28))
    g = ImageDraw.Draw(out)
    for k, (t_val, lbl) in enumerate(samples):
        fr = e.frame(t_val).resize((tw, th), Image.BILINEAR)
        x, y = (k % cols) * tw, (k // cols) * (th + hdr)
        g.rectangle([x, y, x + tw - 1, y + hdr - 1], fill=(32, 36, 44))
        out.paste(fr, (x, y + hdr))
        _draw_strip_label(out, g, x, y, tw, hdr, f"{int(t_val // 60)}:{t_val % 60:04.1f}  {lbl}", fill=(242, 244, 248))
    os.makedirs("_stills", exist_ok=True)
    out_path = "_stills/qc.jpg"
    out.save(out_path, quality=90)
    print(f"{out_path} ({len(samples)} landing frames)")
    return out_path


def sync_audit(edit):
    """Zero-Millisecond Voice-to-Asset-to-Animation Sync Audit.
    Verifies:
      1. Timeline cue_lead == 0ms (exact acoustic onset parity with VO.wav & mix.Resolver)
      2. Every scene's first visual asset fires on the exact millisecond of that scene's voice start (<= 1 frame)
      3. Every word-cued item matches its spoken word onset in WORDS.tsv with 0ms drift
    """
    e = Engine(edit, scale=0.35)
    lead_ms = round(abs(float(e.tl.lead)) * 1000.0, 2)
    frame_ms = round(1000.0 / max(1, e.fps), 1)
    scene_reports = []
    max_first_gap_ms = 0.0
    max_word_drift_ms = 0.0
    offenders = []
    words = e.tl.words

    for sc in e.scenes:
        sc_w = [w for w in words if sc["t0"] - 0.05 <= w[1] < sc["t1"] - 0.01]
        first_word_t = sc_w[0][1] if sc_w else sc["t0"]
        vis_items = [it for it in sc["items"] if it.type not in OVERLAYS]
        first_vis_t = min((it.t_in for it in vis_items), default=sc["t0"])
        if sc["i"] == 0 and first_vis_t <= first_word_t:
            first_gap_ms = 0.0
        elif sc.get("_depth") is not None and not vis_items:
            first_gap_ms = 0.0
        else:
            first_gap_ms = max(0.0, (first_vis_t - first_word_t) * 1000.0)
        max_first_gap_ms = max(max_first_gap_ms, first_gap_ms)
        if first_gap_ms > frame_ms + 2.0:
            offenders.append(
                f"scene {sc['id']}: first visual enters {first_gap_ms:.1f}ms AFTER voice start "
                f"({first_word_t:.3f}s -> {first_vis_t:.3f}s)"
            )

        for it in sc["items"]:
            raw_at = it.d.get("at")
            if isinstance(raw_at, str) and raw_at.strip() and not raw_at.strip().startswith("@"):
                if not re.fullmatch(r"-?\d+(\.\d+)?([+-]\d+(\.\d+)?)?", raw_at.strip()):
                    t_exact = e.tl.resolve_in_window(raw_at, sc["t0"], sc["t1"], default=it.t_in, advance=False)
                    drift_ms = abs(it.t_in - t_exact) * 1000.0
                    max_word_drift_ms = max(max_word_drift_ms, drift_ms)
                    if drift_ms > frame_ms + 2.0:
                        offenders.append(f"scene {sc['id']} {it.type} ({raw_at!r}): {drift_ms:.1f}ms drift from spoken word")

        scene_reports.append({
            "id": sc["id"],
            "t0": round(sc["t0"], 3),
            "first_word_t": round(first_word_t, 3),
            "first_vis_t": round(first_vis_t, 3),
            "first_gap_ms": round(first_gap_ms, 1),
        })

    ok = (lead_ms <= 1.0) and (max_first_gap_ms <= frame_ms + 2.0) and (max_word_drift_ms <= frame_ms + 2.0) and not offenders
    print(f"0ms VOICE-TO-ASSET SYNC AUDIT · {e.style_name} · {len(e.scenes)} scenes · cue_lead={lead_ms:.1f}ms")
    print(f"  first-visual-to-voice gap : max {max_first_gap_ms:.1f}ms (limit <= {frame_ms:.1f}ms / 1 frame)")
    print(f"  word-cued asset drift     : max {max_word_drift_ms:.1f}ms (limit <= {frame_ms:.1f}ms / 1 frame)")
    for off in offenders:
        print(f"    ⚠ {off}")
    print("✓ 0ms SYNC AUDIT PASS" if ok else "⚠ SYNC DRIFT DETECTED")
    return {
        "ok": ok,
        "lead_ms": lead_ms,
        "max_first_gap_ms": round(max_first_gap_ms, 1),
        "max_word_drift_ms": round(max_word_drift_ms, 1),
        "scenes": scene_reports,
        "offenders": offenders,
    }


def main():
    if len(sys.argv) >= 3 and sys.argv[1] == "--_chunk":
        _render_chunk(tuple(json.loads(sys.argv[2])))
        return
    ap = argparse.ArgumentParser(description="Deepesh Studio Engine v4.0 - High Performance Video Renderer")
    ap.add_argument("cmd", choices=["check", "pacing", "sync-audit", "still", "sheet", "qc", "preview", "video"])
    ap.add_argument("times", nargs="*", default=[], help="Times for 'still' frames, or optional project folder / edit file")
    ap.add_argument("--project", default=None, help="Project folder containing EDIT.json, WORDS.tsv & elements/")
    ap.add_argument("--edit", default="EDIT.json")
    ap.add_argument("--aspect", choices=["9:16", "16:9"], default=None, help="Override aspect ratio")
    ap.add_argument("--workers", type=int, default=None, help="Parallel worker count (desktop auto-scales if omitted)")
    ap.add_argument("--from", dest="t_from", type=float, default=0.0)
    ap.add_argument("--to", dest="t_to", type=float, default=None)
    ap.add_argument("--every", type=float, default=6.0)
    ap.add_argument("--out", default=None)
    ap.add_argument("--preset", choices=["fast", "turbo", "draft", "quality"], default=None,
                    help="Rendering speed preset (fast=720p HD, turbo=540p ultrafast, quality=1080p)")
    ap.add_argument("--fast", action="store_true", help="Fast 720p HD rendering optimized for mobile")
    ap.add_argument("--turbo", action="store_true", help="Ultra-fast 540p draft rendering")
    ap.add_argument("--draft", action="store_true", help="Quick draft preview rendering")
    ap.add_argument("--1080p", "--full", dest="full_hd", action="store_true", help="Full 1080p resolution")
    ap.add_argument("--scale", type=float, default=None, help="Explicit resolution scale (e.g. 0.6667 for 720p, 1.0 for 1080p)")
    ap.add_argument("--fps", type=int, default=None, help="Frame rate override")
    ap.add_argument("--crf", type=int, default=None, help="H.264 CRF quality level")
    ap.add_argument("--no-audio", dest="no_audio", action="store_true",
                    help="Render pure video-only CFR H.264 stream with no AAC audio mux (ideal for split/join chapters)")
    a = ap.parse_args()

    if a.project:
        if os.path.isdir(a.project):
            os.chdir(a.project)
        else:
            raise SystemExit(f"Project folder not found: {a.project}")

    # Gracefully handle positional arguments (project folder or custom EDIT.json path)
    remaining_times = []
    for item in a.times:
        if isinstance(item, str):
            if item.endswith(".json") and os.path.isfile(item):
                a.edit = item
                continue
            if os.path.isdir(item):
                os.chdir(item)
                continue
            try:
                remaining_times.append(float(item))
            except ValueError:
                pass
        else:
            try:
                remaining_times.append(float(item))
            except (ValueError, TypeError):
                pass

    if a.aspect:
        os.environ["VOX_ASPECT"] = a.aspect

    mobile = is_mobile()

    # Determine preset
    preset = a.preset
    if a.draft:
        preset = "draft"
    elif a.turbo:
        preset = "turbo"
    elif a.fast:
        preset = "fast"
    elif preset is None:
        preset = "fast" if mobile else "quality"

    # Determine scale
    if a.scale is not None:
        scale = a.scale
    elif a.full_hd:
        scale = 1.0
    elif preset in ("draft", "turbo"):
        scale = 0.5
    elif a.cmd in ("preview", "sheet", "qc") and not (a.fast or a.preset == "fast"):
        scale = 0.5
    elif preset == "fast":
        scale = 0.6667
    else:
        scale = 0.6667 if mobile else 1.0

    if a.cmd == "check":
        check(a.edit)
    elif a.cmd == "pacing":
        pacing(a.edit)
    elif a.cmd == "sync-audit":
        sync_audit(a.edit)
    elif a.cmd == "still":
        stills(a.edit, remaining_times or [1.0], scale=scale)
    elif a.cmd == "sheet":
        sheet(a.edit, a.every, scale=scale)
    elif a.cmd == "qc":
        qc(a.edit, scale=scale)
    elif a.cmd == "preview":
        render_video(a.edit, scale, a.out or "preview.mp4", True, a.workers, a.t_from, a.t_to,
                     preset="draft", fps=a.fps, crf=a.crf, no_audio=a.no_audio)
    else:
        render_video(a.edit, scale, a.out or "master.mp4", False, a.workers, a.t_from, a.t_to,
                     preset=preset, fps=a.fps, crf=a.crf, no_audio=a.no_audio)


if __name__ == "__main__":
    main()
