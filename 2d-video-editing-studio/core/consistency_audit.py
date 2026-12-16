#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""consistency_audit.py: Pure-PIL + NumPy Quantitative Visual Consistency & Cutout Quality Auditor (V4.6).

Inspired by DeepDoc v3.1.1 Lock-4 quantitative consistency gating, built with zero external
ML dependencies (pure Python 3.9 + Pillow + NumPy):

  - Scans `elements/raw/` and `elements/cut/` images in a project directory.
  - Computes per-image visual signature:
      * 3-channel 12-bin normalized RGB histogram (36 bins total)
      * warmth = mean(R - B)
      * mean_luma, std_luma
      * mean_sat
  - Runs a split-panel collage seam detector (catches accidental 2x2 / 4-panel turnaround grids
    via center vertical & horizontal edge-gradient ratio > 3.6 and absolute gradient > 0.14,
    capping score at 52 and flagging `split_panel_collage_suspect`).
  - Runs the V4.6 Automated Cutout & Character Edge Quality Scanner (`audit_cutout_quality`) on
    `elements/cut/*.png` to catch ugly raw web-photo / Apple Vision / rembg boxy chops
    (`BOXY_CHOPPED_CUTOUT`), pink/magenta chroma bleed (`MAGENTA_BLEED`), and jagged sticker
    halos (`JAGGED_HALO_CUTOUT`) — directing flagged portraits to Nano Banana 3 ref-regen.
  - Scores each image 0-100 against baseline (`0.45 * style_ref + 0.55 * median` if `style_ref`
    is provided, else pure `median`):
      50% histogram intersection + 22% warmth + 16% luma + 12% saturation.
  - Applies dark-scene threshold (54% for night/dark/rain/noir keywords, 62% standard).
  - Writes a labeled `consistency_contact_sheet.jpg` (green PASS / red REGEN badges) and
    `consistency_report.json`.

CLI:
    python3 core/consistency_audit.py <project_dir> [--style-ref STYLE_REF.png] [--out consistency_contact_sheet.jpg]
"""
from __future__ import annotations

import argparse
import json
import math
import os
import re
from pathlib import Path
from typing import Any, Dict, List, Optional, Sequence, Tuple, Union

import numpy as np
from PIL import Image, ImageDraw, ImageFont, ImageOps

IMAGE_EXTS = {".png", ".jpg", ".jpeg", ".webp"}
DARK_SCENE_RE = re.compile(
    r"(?:night|dark|rain|noir|midnight|shadow|storm|dusk|cave|alley|eclipse|underworld|black|raat|andher)",
    re.I,
)

STD_THRESHOLD = 62.0
DARK_THRESHOLD = 54.0
SEAM_RATIO_LIMIT = 3.6
SEAM_ABS_LIMIT = 0.14
SEAM_CONTINUITY_MIN = 0.72
SEAM_HALF_JUMP_MIN = 0.08
SEAM_STRIP_JUMP_MIN = 0.09
SEAM_SCORE_CAP = 52.0
HIST_BINS = 12

BG_NAME_RE = re.compile(
    r"^(?:bg_|scene_|backdrop_|sky_|diorama_sky|plate_|env_|world_)",
    re.I,
)
CHAR_NAME_RE = re.compile(
    r"(?:^|_)(?:char|hero|stickman|protagonist|actor|host|avatar|portrait|silhouette|pose)(?:_|$)",
    re.I,
)

# V4.6 Cutout Quality & Edge Scanner constants
CUTOUT_WIDE_EXEMPT_RE = re.compile(
    r"(?:^(?:bg|horizon|loc|fg|backdrop|scene|sky|plate|env|world)_|"
    r"(?:^|_)horizon(?:_|$)|(?:^|_)skyline(?:_|$)|"
    r"(?:^|_)fg_(?:foliage|tree|palm|leaf|leaves|branch|bush|cloud|pillar|whip|transition))",
    re.I,
)
CUTOUT_NON_CHAR_HERO_RE = re.compile(
    r"(?:^|_)(?:vehicle|wheel|car|truck|ship|plane|train|artifact|monument|landmark|building|part)(?:_|$)",
    re.I,
)
CUTOUT_BOXY_SIDE_LIMIT = 0.28
CUTOUT_BOXY_TOP_LIMIT = 0.25
CUTOUT_MAGENTA_BLEED_PCT_LIMIT = 0.35
CUTOUT_BINARY_PERIM_LIMIT = 0.85
NANOBANANA_REGEN_INSTRUCTION = (
    "DO NOT use Apple Silicon / rembg background removal on raw cropped photos! "
    "Pass the reference photo into Nano Banana 3 (Google Flow / image-generator) "
    "with a full-torso uncropped framing prompt on solid #FF00FF chroma magenta, "
    "then key with V4.5 core/key.py."
)

# Default editorial studio palette anchors (RGB 0..255) used when project SHOTS.json has no explicit palette_hex
DEFAULT_PALETTE_HEX: List[str] = [
    "#0B0F17", "#0F172A", "#131A26", "#18181B", "#F7F3EB", "#F4ECD8",
    "#EAE2D3", "#D4AF37", "#F5B700", "#22C55E", "#EF4444", "#C84038",
    "#2563EB", "#2B6E7D", "#94A3B8", "#635B52",
]


# ---------------------------------------------------------------------------
# Visual Signature & Seam Detection (Pure PIL + NumPy)
# ---------------------------------------------------------------------------

def _foreground_rgb_pixels(im: Image.Image, max_side: int = 256) -> np.ndarray:
    """Return N x 3 float32 RGB array [0, 255] of artwork pixels (masking transparent alpha & chroma magenta)."""
    rgba = im.convert("RGBA")
    w, h = rgba.size
    if max(w, h) > max_side:
        scale = max_side / float(max(w, h))
        rgba = rgba.resize((max(1, int(round(w * scale))), max(1, int(round(h * scale)))), Image.BILINEAR)

    arr = np.asarray(rgba, dtype=np.float32)
    rgb = arr[:, :, :3]
    alpha = arr[:, :, 3]

    # Mask transparent pixels on cutouts (elements/cut/)
    opaque_mask = alpha >= 32.0
    if opaque_mask.mean() < 0.95 and int(opaque_mask.sum()) >= 64:
        pixels = rgb[opaque_mask]
    else:
        pixels = rgb.reshape(-1, 3)

    # Mask uniform chroma-key pure magenta (#FF00FF) backdrops if present (>15% coverage)
    if len(pixels) >= 128:
        mag_mask = (pixels[:, 0] > 210.0) & (pixels[:, 1] < 50.0) & (pixels[:, 2] > 210.0)
        mag_ratio = float(mag_mask.mean())
        if mag_ratio > 0.15 and int((~mag_mask).sum()) >= 64:
            pixels = pixels[~mag_mask]

    if len(pixels) == 0:
        return rgb.reshape(-1, 3)
    return pixels


def compute_signature(path: Union[str, Path]) -> Dict[str, Any]:
    """Compute per-image 3x12 normalized RGB histogram, warmth, luma stats, and mean saturation."""
    with Image.open(path) as im:
        width, height = im.size
        pixels = _foreground_rgb_pixels(im, max_side=256)

    r = pixels[:, 0]
    g = pixels[:, 1]
    b = pixels[:, 2]

    # 3-channel 12-bin normalized RGB histogram
    hist_channels: List[List[float]] = []
    for ch in (r, g, b):
        counts, _ = np.histogram(ch, bins=HIST_BINS, range=(0.0, 256.0))
        total = float(counts.sum())
        norm = (counts.astype(np.float64) / total) if total > 0.0 else np.full(HIST_BINS, 1.0 / HIST_BINS)
        hist_channels.append([round(float(x), 6) for x in norm])

    warmth = float(np.mean(r - b))
    luma = 0.299 * r + 0.587 * g + 0.114 * b
    mean_luma = float(np.mean(luma))
    std_luma = float(np.std(luma))

    cmax = np.maximum(np.maximum(r, g), b)
    cmin = np.minimum(np.minimum(r, g), b)
    sat = np.where(cmax > 1e-6, (cmax - cmin) / np.maximum(cmax, 1e-6), 0.0)
    mean_sat = float(np.mean(sat))

    return {
        "width": width,
        "height": height,
        "hist": hist_channels,
        "warmth": round(warmth, 3),
        "mean_luma": round(mean_luma, 3),
        "std_luma": round(std_luma, 3),
        "mean_sat": round(mean_sat, 4),
    }


def _count_similar_peaks(profile: np.ndarray, center_idx: int, exclude_rad: int, thresh: float) -> int:
    """Count distinct non-adjacent gradient peaks outside the center band (detects repeated table/ledger rulings)."""
    n = len(profile)
    if n < 12 or thresh <= 1e-4:
        return 0
    peaks = 0
    i = 2
    while i < n - 2:
        if abs(i - center_idx) <= exclude_rad:
            i += 1
            continue
        val = float(profile[i])
        if val >= thresh and val >= float(profile[i - 1]) and val >= float(profile[i + 1]):
            peaks += 1
            i += 4  # skip immediate thickness of the same ruling line
            continue
        i += 1
    return peaks


def _rgb_hue_mean(rgb: np.ndarray) -> Tuple[float, float]:
    """Return (circular_hue_rad, mean_sat) for an HxWx3 float32 [0..1] slice."""
    r, g, b = rgb[:, :, 0], rgb[:, :, 1], rgb[:, :, 2]
    cmax = np.maximum(np.maximum(r, g), b)
    cmin = np.minimum(np.minimum(r, g), b)
    delta = cmax - cmin
    sat = np.where(cmax > 1e-5, delta / np.maximum(cmax, 1e-5), 0.0)
    mask = sat > 0.14
    if int(mask.sum()) < 24:
        return 0.0, float(np.mean(sat))
    rm, gm, bm, dm, cmax_m = r[mask], g[mask], b[mask], delta[mask], cmax[mask]
    hue = np.zeros_like(dm)
    is_r = cmax_m == rm
    is_g = (~is_r) & (cmax_m == gm)
    is_b = (~is_r) & (~is_g)
    hue[is_r] = ((gm[is_r] - bm[is_r]) / np.maximum(dm[is_r], 1e-5)) % 6.0
    hue[is_g] = ((bm[is_g] - rm[is_g]) / np.maximum(dm[is_g], 1e-5)) + 2.0
    hue[is_b] = ((rm[is_b] - gm[is_b]) / np.maximum(dm[is_b], 1e-5)) + 4.0
    ang = hue * (math.pi / 3.0)
    mean_ang = float(math.atan2(float(np.mean(np.sin(ang))), float(np.mean(np.cos(ang)))))
    return mean_ang, float(np.mean(sat))


def _halves_jump_metrics(arr: np.ndarray, gray: np.ndarray, axis: int, seam_idx: int) -> Tuple[float, float]:
    """Measure (strip_jump_across_seam, half_luma_or_color_jump) while skipping +/-3px around a thin ruling line."""
    hh, ww = gray.shape
    gap = 3
    band = 7
    if axis == 1:  # vertical seam at x = seam_idx (splits left vs right)
        x0_a = max(0, seam_idx - gap - band)
        x1_a = max(x0_a + 1, seam_idx - gap)
        x0_b = min(ww - 1, seam_idx + 1 + gap)
        x1_b = min(ww, seam_idx + 1 + gap + band)
        strip_a = arr[:, x0_a:x1_a, :].mean(axis=1)  # (H, 3)
        strip_b = arr[:, x0_b:x1_b, :].mean(axis=1)  # (H, 3)
        strip_diff = np.sqrt(np.mean((strip_a - strip_b) ** 2, axis=1))
        strip_jump = float(np.mean(strip_diff))
        strip_frac = float(np.mean(strip_diff > 0.08))
        half_a, half_b = arr[:, : max(1, seam_idx - gap), :], arr[:, min(ww - 1, seam_idx + 1 + gap):, :]
        luma_a, luma_b = float(gray[:, : max(1, seam_idx - gap)].mean()), float(gray[:, min(ww - 1, seam_idx + 1 + gap):].mean())
    else:  # horizontal seam at y = seam_idx (splits top vs bottom)
        y0_a = max(0, seam_idx - gap - band)
        y1_a = max(y0_a + 1, seam_idx - gap)
        y0_b = min(hh - 1, seam_idx + 1 + gap)
        y1_b = min(hh, seam_idx + 1 + gap + band)
        strip_a = arr[y0_a:y1_a, :, :].mean(axis=0)  # (W, 3)
        strip_b = arr[y0_b:y1_b, :, :].mean(axis=0)  # (W, 3)
        strip_diff = np.sqrt(np.mean((strip_a - strip_b) ** 2, axis=1))
        strip_jump = float(np.mean(strip_diff))
        strip_frac = float(np.mean(strip_diff > 0.08))
        half_a, half_b = arr[: max(1, seam_idx - gap), :, :], arr[min(hh - 1, seam_idx + 1 + gap):, :, :]
        luma_a, luma_b = float(gray[: max(1, seam_idx - gap), :].mean()), float(gray[min(hh - 1, seam_idx + 1 + gap):, :].mean())

    rgb_a = half_a.reshape(-1, 3).mean(axis=0)
    rgb_b = half_b.reshape(-1, 3).mean(axis=0)
    rgb_jump = float(np.sqrt(np.mean((rgb_a - rgb_b) ** 2)))
    luma_jump = abs(luma_a - luma_b)

    h_a, s_a = _rgb_hue_mean(half_a)
    h_b, s_b = _rgb_hue_mean(half_b)
    hue_diff = 0.0
    if s_a > 0.14 and s_b > 0.14:
        dh = abs(h_a - h_b)
        dh = min(dh, 2.0 * math.pi - dh)
        hue_diff = dh / math.pi  # 0..1

    # Require strip_diff to be genuinely broad (not a tiny isolated dot)
    eff_strip = strip_jump if strip_frac >= 0.55 else strip_jump * strip_frac
    half_jump = max(luma_jump, rgb_jump, hue_diff * 0.28)
    return eff_strip, half_jump


def detect_split_panel_seam(path: Union[str, Path]) -> Dict[str, Any]:
    """Detect accidental 2x2 / 2-panel collage grids via full-span center seams + cross-half color/luma jumps.

    Refined to avoid false positives on ruled documents/ledgers: requires a continuous full-width/full-height
    center seam, absence of repeated parallel ruling lines, AND a distinct luminance/hue/RGB jump across halves
    (skipping +/-3px so thin table rules on uniform paper score ~0 jump).
    """
    with Image.open(path) as im:
        rgba = im.convert("RGBA")
        # Composite transparent images over neutral gray so empty borders don't create false step edges
        bg = Image.new("RGBA", rgba.size, (128, 128, 128, 255))
        comp = Image.alpha_composite(bg, rgba).convert("RGB")
        w, h = comp.size
        max_side = 384
        if max(w, h) > max_side:
            scale = max_side / float(max(w, h))
            comp = comp.resize((max(16, int(round(w * scale))), max(16, int(round(h * scale)))), Image.BILINEAR)
        arr = np.asarray(comp, dtype=np.float32) / 255.0

    gray = 0.299 * arr[:, :, 0] + 0.587 * arr[:, :, 1] + 0.114 * arr[:, :, 2]
    hh, ww = gray.shape
    if ww < 24 or hh < 24:
        return {
            "suspect": False,
            "vertical_seam": False,
            "horizontal_seam": False,
            "v_ratio": 0.0,
            "v_abs": 0.0,
            "h_ratio": 0.0,
            "h_abs": 0.0,
            "v_continuity": 0.0,
            "h_continuity": 0.0,
            "v_jump": 0.0,
            "h_jump": 0.0,
        }

    # Horizontal diff -> vertical seam line; Vertical diff -> horizontal seam line
    gx = np.abs(np.diff(gray, axis=1))
    gy = np.abs(np.diff(gray, axis=0))
    col_means = gx.mean(axis=0)
    row_means = gy.mean(axis=1)

    rad_x = max(4, int(round(ww * 0.025)))
    rad_y = max(4, int(round(hh * 0.025)))
    cx = len(col_means) // 2
    cy = len(row_means) // 2

    v_start = max(0, cx - rad_x)
    v_end = min(len(col_means), cx + rad_x + 1)
    h_start = max(0, cy - rad_y)
    h_end = min(len(row_means), cy + rad_y + 1)

    v_band = col_means[v_start:v_end]
    h_band = row_means[h_start:h_end]
    v_idx = v_start + int(np.argmax(v_band)) if len(v_band) else cx
    h_idx = h_start + int(np.argmax(h_band)) if len(h_band) else cy
    v_abs = float(v_band.max()) if len(v_band) else 0.0
    h_abs = float(h_band.max()) if len(h_band) else 0.0

    # Background reference: exclude outer 6% borders and center +/- (rad + 4) band
    margin_x = max(2, int(ww * 0.06))
    margin_y = max(2, int(hh * 0.06))
    bg_cols = np.concatenate([
        col_means[margin_x: max(margin_x, cx - rad_x - 4)],
        col_means[min(len(col_means), cx + rad_x + 5): max(0, len(col_means) - margin_x)],
    ])
    bg_rows = np.concatenate([
        row_means[margin_y: max(margin_y, cy - rad_y - 4)],
        row_means[min(len(row_means), cy + rad_y + 5): max(0, len(row_means) - margin_y)],
    ])

    bg_v = float(np.median(bg_cols)) if len(bg_cols) else float(np.median(col_means))
    bg_h = float(np.median(bg_rows)) if len(bg_rows) else float(np.median(row_means))

    v_ratio = v_abs / max(bg_v, 1e-4)
    h_ratio = h_abs / max(bg_h, 1e-4)

    # Full-span continuity along the peak column / row (within +/-1px tolerance)
    v_slice = gx[:, max(0, v_idx - 1): min(gx.shape[1], v_idx + 2)].max(axis=1)
    h_slice = gy[max(0, h_idx - 1): min(gy.shape[0], h_idx + 2), :].max(axis=0)
    v_cont = float(np.mean(v_slice > 0.04))
    h_cont = float(np.mean(h_slice > 0.04))

    # Repeated parallel ruling detection (tables/ledgers have 3+ similar lines outside center)
    v_rulings = _count_similar_peaks(col_means, v_idx, rad_x + 4, v_abs * 0.55)
    h_rulings = _count_similar_peaks(row_means, h_idx, rad_y + 4, h_abs * 0.55)

    # Distinct luminance / hue / RGB jump across the two halves (ignoring +/-3px thin divider/ruling)
    v_strip_jump, v_half_jump = _halves_jump_metrics(arr, gray, axis=1, seam_idx=v_idx)
    h_strip_jump, h_half_jump = _halves_jump_metrics(arr, gray, axis=0, seam_idx=h_idx)

    v_distinct = (v_strip_jump >= SEAM_STRIP_JUMP_MIN) or (v_half_jump >= SEAM_HALF_JUMP_MIN)
    h_distinct = (h_strip_jump >= SEAM_STRIP_JUMP_MIN) or (h_half_jump >= SEAM_HALF_JUMP_MIN)

    v_hit = (
        (v_ratio > SEAM_RATIO_LIMIT)
        and (v_abs > SEAM_ABS_LIMIT)
        and (v_cont >= SEAM_CONTINUITY_MIN)
        and (v_rulings < 3)
        and v_distinct
    )
    h_hit = (
        (h_ratio > SEAM_RATIO_LIMIT)
        and (h_abs > SEAM_ABS_LIMIT)
        and (h_cont >= SEAM_CONTINUITY_MIN)
        and (h_rulings < 3)
        and h_distinct
    )
    suspect = bool(v_hit or h_hit)

    return {
        "suspect": suspect,
        "vertical_seam": bool(v_hit),
        "horizontal_seam": bool(h_hit),
        "v_ratio": round(v_ratio, 3),
        "v_abs": round(v_abs, 4),
        "h_ratio": round(h_ratio, 3),
        "h_abs": round(h_abs, 4),
        "v_continuity": round(v_cont, 3),
        "h_continuity": round(h_cont, 3),
        "v_jump": round(max(v_strip_jump, v_half_jump), 4),
        "h_jump": round(max(h_strip_jump, h_half_jump), 4),
        "v_rulings": int(v_rulings),
        "h_rulings": int(h_rulings),
    }


def _median_signature(sigs: Sequence[Dict[str, Any]]) -> Dict[str, Any]:
    hists = np.asarray([s["hist"] for s in sigs], dtype=np.float64)  # (N, 3, 12)
    med_hist = np.median(hists, axis=0)
    # Re-normalize each channel to sum to 1.0
    for c in range(3):
        csum = float(med_hist[c].sum())
        if csum > 0.0:
            med_hist[c] /= csum
        else:
            med_hist[c] = 1.0 / HIST_BINS

    return {
        "hist": [[round(float(x), 6) for x in med_hist[c]] for c in range(3)],
        "warmth": round(float(np.median([s["warmth"] for s in sigs])), 3),
        "mean_luma": round(float(np.median([s["mean_luma"] for s in sigs])), 3),
        "std_luma": round(float(np.median([s["std_luma"] for s in sigs])), 3),
        "mean_sat": round(float(np.median([s["mean_sat"] for s in sigs])), 4),
    }


def _blend_signatures(style_sig: Dict[str, Any], median_sig: Dict[str, Any], w_ref: float = 0.45) -> Dict[str, Any]:
    w_med = 1.0 - w_ref
    h_ref = np.asarray(style_sig["hist"], dtype=np.float64)
    h_med = np.asarray(median_sig["hist"], dtype=np.float64)
    blended_h = w_ref * h_ref + w_med * h_med
    for c in range(3):
        csum = float(blended_h[c].sum())
        if csum > 0.0:
            blended_h[c] /= csum

    return {
        "hist": [[round(float(x), 6) for x in blended_h[c]] for c in range(3)],
        "warmth": round(w_ref * style_sig["warmth"] + w_med * median_sig["warmth"], 3),
        "mean_luma": round(w_ref * style_sig["mean_luma"] + w_med * median_sig["mean_luma"], 3),
        "std_luma": round(w_ref * style_sig["std_luma"] + w_med * median_sig["std_luma"], 3),
        "mean_sat": round(w_ref * style_sig["mean_sat"] + w_med * median_sig["mean_sat"], 4),
    }


def _score_against_baseline(sig: Dict[str, Any], baseline: Dict[str, Any]) -> Dict[str, float]:
    """Compute weighted 0-100 similarity: 50% hist intersection + 22% warmth + 16% luma + 12% saturation."""
    h_img = np.asarray(sig["hist"], dtype=np.float64)
    h_base = np.asarray(baseline["hist"], dtype=np.float64)
    # Per-channel histogram intersection averaged across R, G, B
    inter = float(np.mean(np.sum(np.minimum(h_img, h_base), axis=1)))
    hist_sim = max(0.0, min(1.0, inter))

    warmth_diff = abs(sig["warmth"] - baseline["warmth"])
    warmth_sim = max(0.0, 1.0 - warmth_diff / 128.0)

    luma_diff = 0.75 * abs(sig["mean_luma"] - baseline["mean_luma"]) + 0.25 * abs(sig["std_luma"] - baseline["std_luma"])
    luma_sim = max(0.0, 1.0 - luma_diff / 128.0)

    sat_diff = abs(sig["mean_sat"] - baseline["mean_sat"])
    sat_sim = max(0.0, 1.0 - sat_diff / 0.70)

    raw_score = 100.0 * (0.50 * hist_sim + 0.22 * warmth_sim + 0.16 * luma_sim + 0.12 * sat_sim)
    return {
        "raw_score": round(max(0.0, min(100.0, raw_score)), 2),
        "hist_sim": round(hist_sim * 100.0, 1),
        "warmth_sim": round(warmth_sim * 100.0, 1),
        "luma_sim": round(luma_sim * 100.0, 1),
        "sat_sim": round(sat_sim * 100.0, 1),
    }


# ---------------------------------------------------------------------------
# Contact Sheet Renderer (Pure PIL)
# ---------------------------------------------------------------------------

def _load_font(size: int) -> ImageFont.ImageFont:
    studio_root = Path(__file__).resolve().parent.parent
    candidates = [
        studio_root / "fonts" / "english" / "Montserrat-Bold.ttf",
        studio_root / "fonts" / "english" / "SpaceMono-Bold.ttf",
        studio_root / "fonts" / "english" / "Metropolis-Bold.otf",
        Path("/System/Library/Fonts/Helvetica.ttc"),
        Path("/usr/share/fonts/truetype/dejavu/DejaVuSans-Bold.ttf"),
    ]
    for fp in candidates:
        if fp.is_file():
            try:
                return ImageFont.truetype(str(fp), size=size)
            except Exception:
                continue
    return ImageFont.load_default()


def _render_contact_sheet(
    records: List[Dict[str, Any]],
    out_path: Path,
    summary: Dict[str, Any],
    style_ref_path: Optional[Path] = None,
) -> str:
    cols = 4 if len(records) >= 4 else max(1, len(records))
    rows = max(1, int(math.ceil(len(records) / float(cols))))

    tile_w, tile_h = 380, 290
    thumb_w, thumb_h = 356, 200
    pad = 18
    header_h = 84

    canvas_w = cols * tile_w + (cols + 1) * pad
    canvas_h = header_h + rows * tile_h + (rows + 1) * pad

    sheet = Image.new("RGB", (canvas_w, canvas_h), (15, 20, 30))
    draw = ImageDraw.Draw(sheet)

    f_title = _load_font(22)
    f_sub = _load_font(15)
    f_badge = _load_font(15)
    f_small = _load_font(13)

    # Header bar
    draw.rectangle([0, 0, canvas_w, header_h], fill=(22, 29, 44))
    draw.line([0, header_h - 1, canvas_w, header_h - 1], fill=(55, 68, 92), width=2)
    title_txt = (
        f"CONSISTENCY PROOF AUDIT  |  PASS {summary['passed_count']}/{summary['total_images']} "
        f"({summary['pass_rate']:.0f}%)  |  MEAN {summary['mean_score']:.1f}/100"
    )
    sub_txt = (
        f"Baseline: {summary['baseline_mode']}  |  Thresholds: Standard >= {int(STD_THRESHOLD)} / "
        f"Dark >= {int(DARK_THRESHOLD)}  |  Split-Panel Suspects: {len(summary['split_panel_suspects'])}"
    )
    draw.text((pad, 16), title_txt, fill=(244, 246, 250), font=f_title)
    draw.text((pad, 48), sub_txt, fill=(156, 168, 192), font=f_sub)

    if style_ref_path and style_ref_path.is_file():
        try:
            with Image.open(style_ref_path) as ref_im:
                ref_thumb = ImageOps.contain(ref_im.convert("RGB"), (96, 62))
                rx = canvas_w - pad - ref_thumb.width
                ry = (header_h - ref_thumb.height) // 2
                sheet.paste(ref_thumb, (rx, ry))
                draw.rectangle([rx - 2, ry - 2, rx + ref_thumb.width + 1, ry + ref_thumb.height + 1], outline=(245, 183, 0), width=2)
                draw.text((rx - 86, ry + 22), "STYLE REF", fill=(245, 183, 0), font=f_small)
        except Exception:
            pass

    # Tiles
    for idx, rec in enumerate(records):
        r = idx // cols
        c = idx % cols
        x0 = pad + c * (tile_w + pad)
        y0 = header_h + pad + r * (tile_h + pad)
        x1 = x0 + tile_w
        y1 = y0 + tile_h

        passed = rec["passed"]
        border_col = (34, 197, 94) if passed else (239, 68, 68)
        draw.rectangle([x0, y0, x1, y1], fill=(24, 31, 46), outline=border_col, width=2)

        # Thumbnail box
        tx0, ty0 = x0 + 12, y0 + 12
        draw.rectangle([tx0, ty0, tx0 + thumb_w, ty0 + thumb_h], fill=(12, 16, 24))
        try:
            with Image.open(rec["path"]) as im:
                rgba = im.convert("RGBA")
                checker = Image.new("RGBA", rgba.size, (32, 39, 54, 255))
                comp = Image.alpha_composite(checker, rgba).convert("RGB")
                th = ImageOps.contain(comp, (thumb_w, thumb_h))
                px = tx0 + (thumb_w - th.width) // 2
                py = ty0 + (thumb_h - th.height) // 2
                sheet.paste(th, (px, py))
        except Exception:
            draw.text((tx0 + 12, ty0 + 84), "UNREADABLE IMAGE", fill=(239, 68, 68), font=f_sub)

        # PASS / REGEN badge (top-right of thumbnail)
        badge_txt = "PASS" if passed else "REGEN"
        badge_bg = (22, 163, 74) if passed else (220, 38, 38)
        bw, bh = 74, 26
        bx0, by0 = tx0 + thumb_w - bw - 6, ty0 + 6
        draw.rectangle([bx0, by0, bx0 + bw, by0 + bh], fill=badge_bg)
        draw.text((bx0 + (16 if passed else 10), by0 + 5), badge_txt, fill=(255, 255, 255), font=f_badge)

        # Warning ribbons (top-left of thumbnail)
        if "BOXY_CHOPPED_CUTOUT" in rec["flags"]:
            draw.rectangle([tx0 + 6, ty0 + 6, tx0 + 206, ty0 + 30], fill=(220, 38, 38))
            draw.text((tx0 + 12, ty0 + 11), "BOXY CUT -> NANOBANANA", fill=(255, 255, 255), font=f_small)
        elif "MAGENTA_BLEED" in rec["flags"]:
            draw.rectangle([tx0 + 6, ty0 + 6, tx0 + 164, ty0 + 30], fill=(192, 38, 211))
            draw.text((tx0 + 12, ty0 + 11), "MAGENTA BLEED", fill=(255, 255, 255), font=f_small)
        elif "JAGGED_HALO_CUTOUT" in rec["flags"]:
            draw.rectangle([tx0 + 6, ty0 + 6, tx0 + 164, ty0 + 30], fill=(217, 119, 6))
            draw.text((tx0 + 12, ty0 + 11), "JAGGED HALO CUT", fill=(255, 255, 255), font=f_small)
        elif "split_panel_collage_suspect" in rec["flags"]:
            draw.rectangle([tx0 + 6, ty0 + 6, tx0 + 188, ty0 + 30], fill=(217, 119, 6))
            draw.text((tx0 + 12, ty0 + 11), "SPLIT-PANEL SUSPECT", fill=(255, 255, 255), font=f_small)

        # Metadata text below thumbnail
        name_lbl = rec["rel_path"]
        if len(name_lbl) > 38:
            name_lbl = "..." + name_lbl[-35:]
        draw.text((x0 + 12, ty0 + thumb_h + 10), name_lbl, fill=(236, 240, 246), font=f_sub)

        dark_tag = " [DARK]" if rec["is_dark_scene"] else ""
        grp_tag = f" [{str(rec.get('asset_group', 'prop')).upper()[:4]}]"
        metrics_txt = (
            f"Score: {rec['score']:.1f}/100 (min {int(rec['threshold'])}){grp_tag}{dark_tag}  |  "
            f"H:{rec['breakdown']['hist_sim']:.0f} W:{rec['breakdown']['warmth_sim']:.0f} "
            f"L:{rec['breakdown']['luma_sim']:.0f} S:{rec['breakdown']['sat_sim']:.0f}"
        )
        draw.text((x0 + 12, ty0 + thumb_h + 34), metrics_txt, fill=(166, 178, 200), font=f_small)

        seam = rec["seam"]
        seam_txt = f"Seam V:{seam['v_ratio']:.2f}x ({seam['v_abs']:.2f})  H:{seam['h_ratio']:.2f}x ({seam['h_abs']:.2f})"
        draw.text((x0 + 12, ty0 + thumb_h + 54), seam_txt, fill=(134, 148, 172), font=f_small)

    out_path.parent.mkdir(parents=True, exist_ok=True)
    sheet.save(str(out_path), format="JPEG", quality=92)
    return str(out_path)


# ---------------------------------------------------------------------------
# Palette Anchors & Asset Group Classification
# ---------------------------------------------------------------------------

def _hex_to_rgb(h: str) -> Optional[Tuple[float, float, float]]:
    m = re.fullmatch(r"#?([0-9A-Fa-f]{6})", str(h or "").strip())
    if not m:
        return None
    val = m.group(1)
    return (float(int(val[0:2], 16)), float(int(val[2:4], 16)), float(int(val[4:6], 16)))


def _load_project_metadata(project_dir: Path) -> Tuple[Dict[str, str], List[Tuple[float, float, float]]]:
    """Load optional shot group hints and locked HEX palette anchors from SHOTS.json / EDIT.json."""
    shot_groups: Dict[str, str] = {}
    hex_tokens: List[str] = []

    shots_path = project_dir / "SHOTS.json"
    if shots_path.is_file():
        try:
            doc = json.loads(shots_path.read_text(encoding="utf-8"))
            world = doc.get("world") or {}
            pal = world.get("palette_hex")
            if isinstance(pal, dict):
                hex_tokens.extend(str(v) for v in pal.values())
            elif isinstance(pal, list):
                hex_tokens.extend(str(v) for v in pal)
            for s in doc.get("shots") or []:
                nm = str(s.get("name") or "").strip().lower()
                if not nm:
                    continue
                kind = str(s.get("kind") or "").strip().lower()
                if kind == "scene" or nm.startswith("bg_"):
                    shot_groups[nm] = "background"
                elif kind == "character" or s.get("char_id") or CHAR_NAME_RE.search(nm):
                    shot_groups[nm] = "character"
                else:
                    shot_groups[nm] = "prop"
        except Exception:
            pass

    if not hex_tokens:
        # Try style pack lookup via EDIT.json + nano_banana.STYLE_PACKS
        edit_path = project_dir / "EDIT.json"
        if edit_path.is_file():
            try:
                edoc = json.loads(edit_path.read_text(encoding="utf-8"))
                st = str(edoc.get("style") or "").strip().lower()
                vm = str(edoc.get("vox_mode") or edoc.get("mode") or "white").strip().lower()
                import sys as _sys
                _core = str(Path(__file__).resolve().parent)
                if _core not in _sys.path:
                    _sys.path.insert(0, _core)
                import nano_banana as _nb  # noqa: E402
                if st in ("vox", "documentary", "box"):
                    pk = f"vox_{vm}" if f"vox_{vm}" in _nb.STYLE_PACKS else "vox_white"
                elif st == "stickman":
                    pk = "stickman_story"
                else:
                    pk = "finance_psychology"
                pal = (_nb.STYLE_PACKS.get(pk) or {}).get("palette_hex") or {}
                hex_tokens.extend(str(v) for v in pal.values())
            except Exception:
                pass

    # Combine project HEX anchors with neutral editorial ink/paper/metallic fallbacks
    all_hex = list(dict.fromkeys(hex_tokens + ["#18181B", "#F7F3EB", "#D4AF37", "#F5B700"])) if hex_tokens else list(DEFAULT_PALETTE_HEX)
    anchors: List[Tuple[float, float, float]] = []
    for hx in all_hex:
        rgb = _hex_to_rgb(hx)
        if rgb is not None:
            anchors.append(rgb)
    # Add neutral grayscale anchors (pure black ink, mid stone gray, archival white highlights)
    anchors.extend([(18.0, 18.0, 22.0), (128.0, 128.0, 130.0), (242.0, 240.0, 236.0)])
    return shot_groups, anchors


def _classify_asset_group(sub: str, stem: str, shot_groups: Dict[str, str]) -> str:
    if sub == "backgrounds":
        return "background"
    low = stem.lower()
    if low in shot_groups:
        return shot_groups[low]
    if BG_NAME_RE.search(low):
        return "background"
    if CHAR_NAME_RE.search(low):
        return "character"
    return "prop"


def _score_against_palette_anchors(
    path: Union[str, Path],
    sig: Dict[str, Any],
    anchors: Sequence[Tuple[float, float, float]],
) -> Dict[str, float]:
    """Score a prop/asset's foreground colors against locked style palette HEX anchors (0..100).

    Prevents legitimate gold/emerald/crimson props from failing when dark-suited characters dominate the median.
    """
    if not anchors:
        return {"raw_score": 65.0, "hist_sim": 65.0, "warmth_sim": 65.0, "luma_sim": 65.0, "sat_sim": 65.0, "palette_match": 65.0}

    with Image.open(path) as im:
        pixels = _foreground_rgb_pixels(im, max_side=128)
    if len(pixels) > 4096:
        step = max(1, len(pixels) // 4096)
        pixels = pixels[::step]

    anc = np.asarray(anchors, dtype=np.float32)  # (K, 3)
    # Perceptual weighted RGB distance to nearest anchor (redmean approximation, normalized 0..441)
    diff = pixels[:, None, :] - anc[None, :, :]  # (N, K, 3)
    w_rgb = np.asarray([0.30, 0.59, 0.11], dtype=np.float32)
    dist = np.sqrt(np.sum((diff ** 2) * w_rgb[None, None, :], axis=2)) * math.sqrt(3.0)  # (N, K)
    min_dist = dist.min(axis=1)  # (N,)

    # Per-pixel harmony curve: dist <= 52 -> ~1.0, dist 110 -> ~0.55, dist >= 220 -> 0.0
    pix_sim = np.clip(1.0 - np.maximum(0.0, min_dist - 36.0) / 145.0, 0.0, 1.0)
    in_palette_frac = float(np.mean(min_dist <= 85.0))
    mean_pix_sim = float(np.mean(pix_sim))

    # Guard against wild neon/cyberpunk oversaturation unless palette itself includes high saturation
    anc_cmax = np.max(anc, axis=1)
    anc_cmin = np.min(anc, axis=1)
    anc_sat = np.where(anc_cmax > 1e-5, (anc_cmax - anc_cmin) / np.maximum(anc_cmax, 1e-5), 0.0)
    max_anc_sat = float(anc_sat.max()) if len(anc_sat) else 0.75
    sat_penalty = max(0.0, float(sig["mean_sat"]) - max(0.82, max_anc_sat + 0.15)) * 60.0

    pal_score = max(0.0, min(100.0, 100.0 * (0.65 * mean_pix_sim + 0.35 * in_palette_frac) - sat_penalty))
    return {
        "raw_score": round(pal_score, 2),
        "hist_sim": round(in_palette_frac * 100.0, 1),
        "warmth_sim": round(mean_pix_sim * 100.0, 1),
        "luma_sim": round(min(100.0, pal_score), 1),
        "sat_sim": round(max(0.0, 100.0 - sat_penalty), 1),
        "palette_match": round(pal_score, 2),
    }


# ---------------------------------------------------------------------------
# V4.6 Automated Cutout & Character Edge Quality Scanner (Pure PIL + NumPy)
# ---------------------------------------------------------------------------

def _max_contiguous_run(mask_1d: np.ndarray, max_gap: int = 2) -> int:
    """Return longest contiguous True span in a 1D boolean mask (bridging tiny <= max_gap aliasing gaps)."""
    if len(mask_1d) == 0 or not bool(mask_1d.any()):
        return 0
    best = 0
    cur = 0
    gap = 0
    for hit in mask_1d.tolist():
        if hit:
            if cur > 0 and gap > 0:
                cur += gap
            cur += 1
            gap = 0
            if cur > best:
                best = cur
        else:
            if cur > 0:
                gap += 1
                if gap > max_gap:
                    cur = 0
                    gap = 0
    return best


def _box_sum_2d(mat: np.ndarray, radius: int) -> np.ndarray:
    """Fast exact (2*radius+1)x(2*radius+1) 2D box sum using a padded integral image."""
    p = np.pad(mat, ((radius + 1, radius), (radius + 1, radius)), mode="constant", constant_values=0.0)
    cs = p.cumsum(axis=0).cumsum(axis=1)
    d = 2 * radius + 1
    return cs[d:, d:] - cs[:-d, d:] - cs[d:, :-d] + cs[:-d, :-d]


def _classify_cutout_target(stem: str) -> Tuple[str, bool, bool]:
    """Return `(category, is_character, wide_fullbleed_exempt)` for an `elements/cut/*.png` stem."""
    low = stem.lower()
    if CUTOUT_WIDE_EXEMPT_RE.search(low):
        return "wide_exempt", False, True
    if CHAR_NAME_RE.search(low) and not CUTOUT_NON_CHAR_HERO_RE.search(low):
        return "character", True, False
    return "prop_or_vehicle", False, False


def inspect_cutout_file(path: Union[str, Path], rel_path: Optional[str] = None) -> Dict[str, Any]:
    """Inspect a single transparent PNG cutout for boxy edge chops, magenta bleed, and jagged halos."""
    p = Path(path)
    rel = rel_path or f"elements/cut/{p.name}"
    category, is_character, wide_exempt = _classify_cutout_target(p.stem)

    with Image.open(p) as im:
        rgba = im.convert("RGBA")
        arr = np.asarray(rgba, dtype=np.uint8)

    h, w = arr.shape[:2]
    alpha = arr[:, :, 3]
    nz_mask = alpha > 20
    if not bool(nz_mask.any()):
        return {
            "name": p.name,
            "rel_path": rel,
            "path": str(p),
            "category": category,
            "is_character": is_character,
            "wide_fullbleed_exempt": wide_exempt,
            "passed": False,
            "status": "REGEN_NANOBANANA" if is_character else "REKEY_OR_REGEN",
            "flags": ["EMPTY_CUTOUT"],
            "metrics": {
                "width": w,
                "height": h,
                "bbox_w": 0,
                "bbox_h": 0,
                "left_edge_frac": 0.0,
                "right_edge_frac": 0.0,
                "top_edge_frac": 0.0,
                "left_run_frac": 0.0,
                "right_run_frac": 0.0,
                "top_run_frac": 0.0,
                "magenta_bleed_pct": 0.0,
                "binary_jump_frac": 0.0,
                "white_halo_frac": 0.0,
                "halo_contrast_frac": 0.0,
            },
            "instruction": NANOBANANA_REGEN_INSTRUCTION if is_character else "Empty cutout PNG — regenerate asset and re-key.",
        }

    ys, xs = np.nonzero(nz_mask)
    y0, y1 = int(ys.min()), int(ys.max()) + 1
    x0, x1 = int(xs.min()), int(xs.max()) + 1
    sub = arr[y0:y1, x0:x1]
    bh, bw = sub.shape[:2]
    sub_a = sub[:, :, 3]

    flags: List[str] = []

    # ---- Check 1: Boxy / Chopped Edge Detection (left x=0..2, right x=w-3..w-1, top y=0..2 of non-empty bbox)
    # Bottom edge (y == bh-1) is intentionally NOT flagged (normal for waist-up portraits & grounded buildings).
    edge_cols = min(3, bw)
    edge_rows = min(3, bh)
    outer_cols = min(2, bw)
    outer_rows = min(2, bh)

    left_hit = np.any(sub_a[:, :edge_cols] > 180, axis=1)
    right_hit = np.any(sub_a[:, bw - edge_cols:] > 180, axis=1)
    top_hit = np.any(sub_a[:edge_rows, :] > 180, axis=0)

    left_outer_hit = np.any(sub_a[:, :outer_cols] > 180, axis=1)
    right_outer_hit = np.any(sub_a[:, bw - outer_cols:] > 180, axis=1)
    top_outer_hit = np.any(sub_a[:outer_rows, :] > 180, axis=0)

    left_frac = float(left_hit.mean()) if bh > 0 else 0.0
    right_frac = float(right_hit.mean()) if bh > 0 else 0.0
    top_frac = float(top_hit.mean()) if bw > 0 else 0.0

    left_run_frac = float(_max_contiguous_run(left_hit, max_gap=2)) / float(max(1, bh))
    right_run_frac = float(_max_contiguous_run(right_hit, max_gap=2)) / float(max(1, bh))
    top_run_frac = float(_max_contiguous_run(top_hit, max_gap=2)) / float(max(1, bw))

    left_outer_frac = float(left_outer_hit.mean()) if bh > 0 else 0.0
    right_outer_frac = float(right_outer_hit.mean()) if bh > 0 else 0.0
    top_outer_frac = float(top_outer_hit.mean()) if bw > 0 else 0.0

    if not wide_exempt and bh >= 16 and bw >= 16:
        boxy_left = (left_frac > CUTOUT_BOXY_SIDE_LIMIT) and (left_run_frac > 0.22) and (left_outer_frac > 0.20)
        boxy_right = (right_frac > CUTOUT_BOXY_SIDE_LIMIT) and (right_run_frac > 0.22) and (right_outer_frac > 0.20)
        boxy_top = (top_frac > CUTOUT_BOXY_TOP_LIMIT) and (top_run_frac > 0.18) and (top_outer_frac > 0.18)
        if boxy_left or boxy_right or boxy_top:
            flags.append("BOXY_CHOPPED_CUTOUT")

    # ---- Check 2: Magenta / Pink Bleed Detection
    fg_mask = sub_a > 40
    fg_count = int(fg_mask.sum())
    r_i16 = sub[:, :, 0].astype(np.int16)
    g_i16 = sub[:, :, 1].astype(np.int16)
    b_i16 = sub[:, :, 2].astype(np.int16)
    if fg_count > 0:
        mag_mask = ((r_i16 - g_i16) > 55) & ((b_i16 - g_i16) > 55) & fg_mask
        magenta_pct = (float(mag_mask.sum()) / float(fg_count)) * 100.0
    else:
        magenta_pct = 0.0
    if magenta_pct > CUTOUT_MAGENTA_BLEED_PCT_LIMIT:
        flags.append("MAGENTA_BLEED")

    # ---- Check 3: Jagged Halo / Dirty Cutout Matte Detection (1-2px boundary + binary staircase spike)
    white_halo_frac = 0.0
    binary_jump_frac = 0.0
    halo_contrast_frac = 0.0
    if bh >= 16 and bw >= 16 and fg_count >= 64:
        # Pad 2px transparent border around bbox so subject contours at bbox sides have clean neighbor masks
        pa = np.pad(sub_a, 2, mode="constant", constant_values=0)
        prgb = np.pad(sub[:, :, :3].astype(np.float32), ((2, 2), (2, 2), (0, 0)), mode="constant", constant_values=0.0)
        is_trans = pa == 0
        # 1px & 2px adjacency to transparent pixels (4-connected)
        t_pad = np.pad(is_trans, 1, mode="constant", constant_values=True)
        adj1 = t_pad[:-2, 1:-1] | t_pad[2:, 1:-1] | t_pad[1:-1, :-2] | t_pad[1:-1, 2:]
        a1_pad = np.pad(is_trans | adj1, 1, mode="constant", constant_values=True)
        adj2 = a1_pad[:-2, 1:-1] | a1_pad[2:, 1:-1] | a1_pad[1:-1, :-2] | a1_pad[1:-1, 2:]

        perim = (pa > 0) & adj1
        semi_rim = (pa > 0) & (pa < 235) & adj2
        # Mask bottom 2 rows of subject so clean grounded bottom waistlines are never penalized
        perim[-4:, :] = False
        semi_rim[-4:, :] = False
        interior = (pa >= 235) & (~adj2)

        luma = 0.299 * prgb[:, :, 0] + 0.587 * prgb[:, :, 1] + 0.114 * prgb[:, :, 2]
        cmax = np.maximum(np.maximum(prgb[:, :, 0], prgb[:, :, 1]), prgb[:, :, 2])
        cmin = np.minimum(np.minimum(prgb[:, :, 0], prgb[:, :, 1]), prgb[:, :, 2])
        sat = np.where(cmax > 1e-5, (cmax - cmin) / np.maximum(cmax, 1e-5), 0.0)

        int_f = interior.astype(np.float32)
        local_int_cnt = _box_sum_2d(int_f, radius=4)
        local_int_luma = _box_sum_2d(luma * int_f, radius=4) / np.maximum(local_int_cnt, 1.0)

        semi_valid = semi_rim & (local_int_cnt >= 6.0)
        semi_n = int(semi_valid.sum())
        if semi_n >= 24:
            white_halo_px = semi_valid & (luma > 210.0) & (sat < 0.20) & ((luma - local_int_luma) > 45.0)
            white_halo_frac = float(white_halo_px.sum()) / float(semi_n)

        perim_valid = perim & (local_int_cnt >= 6.0)
        perim_n = int(perim_valid.sum())
        if perim_n >= 32:
            binary_jump_frac = float(np.mean(pa[perim_valid] == 255))
            dark_perim = perim_valid & (local_int_luma < 145.0)
            dark_n = int(dark_perim.sum())
            if dark_n >= 24:
                fringe_px = dark_perim & ((luma - local_int_luma) > 55.0) & (luma > 165.0)
                halo_contrast_frac = float(fringe_px.sum()) / float(dark_n)

        has_white_halo = white_halo_frac > 0.30
        has_binary_halo = (binary_jump_frac > CUTOUT_BINARY_PERIM_LIMIT) and (halo_contrast_frac > 0.22)
        if has_white_halo or has_binary_halo:
            flags.append("JAGGED_HALO_CUTOUT")

    if "BOXY_CHOPPED_CUTOUT" in flags:
        status = "REGEN_NANOBANANA"
    elif flags:
        status = "REKEY_OR_REGEN"
    else:
        status = "PASS"

    instruction = ""
    if flags:
        if is_character or "BOXY_CHOPPED_CUTOUT" in flags:
            instruction = NANOBANANA_REGEN_INSTRUCTION
        elif "MAGENTA_BLEED" in flags:
            instruction = "Re-key from raw asset with V4.5 core/key.py (or regenerate on flat #FF00FF chroma magenta without pink spill)."
        else:
            instruction = "Dirty/jagged matte detected — re-key from clean #FF00FF chroma magenta with V4.5 core/key.py (avoid rembg / binary masks)."

    return {
        "name": p.name,
        "rel_path": rel,
        "path": str(p),
        "category": category,
        "is_character": is_character,
        "wide_fullbleed_exempt": wide_exempt,
        "passed": len(flags) == 0,
        "status": status,
        "flags": flags,
        "metrics": {
            "width": w,
            "height": h,
            "bbox_w": bw,
            "bbox_h": bh,
            "left_edge_frac": round(left_frac, 4),
            "right_edge_frac": round(right_frac, 4),
            "top_edge_frac": round(top_frac, 4),
            "left_run_frac": round(left_run_frac, 4),
            "right_run_frac": round(right_run_frac, 4),
            "top_run_frac": round(top_run_frac, 4),
            "magenta_bleed_pct": round(magenta_pct, 4),
            "binary_jump_frac": round(binary_jump_frac, 4),
            "white_halo_frac": round(white_halo_frac, 4),
            "halo_contrast_frac": round(halo_contrast_frac, 4),
        },
        "instruction": instruction,
    }


def audit_cutout_quality(project_dir: Union[str, Path]) -> Dict[str, Any]:
    """Scan every transparent PNG cutout in `elements/cut/` for boxy chops, magenta bleed, and jagged halos."""
    proj = Path(project_dir).resolve()
    cut_dir = proj / "elements" / "cut"
    cutouts: List[Dict[str, Any]] = []
    regen_nanobanana: List[str] = []
    rekey_or_regen: List[str] = []
    boxy_chopped: List[str] = []
    magenta_bleed: List[str] = []
    jagged_halo: List[str] = []

    if cut_dir.is_dir():
        for p in sorted(cut_dir.iterdir()):
            if not p.is_file() or p.suffix.lower() != ".png":
                continue
            rec = inspect_cutout_file(p, rel_path=f"elements/cut/{p.name}")
            cutouts.append(rec)
            if rec["status"] == "REGEN_NANOBANANA":
                regen_nanobanana.append(rec["rel_path"])
            elif rec["status"] == "REKEY_OR_REGEN":
                rekey_or_regen.append(rec["rel_path"])
            if "BOXY_CHOPPED_CUTOUT" in rec["flags"]:
                boxy_chopped.append(rec["rel_path"])
            if "MAGENTA_BLEED" in rec["flags"]:
                magenta_bleed.append(rec["rel_path"])
            if "JAGGED_HALO_CUTOUT" in rec["flags"]:
                jagged_halo.append(rec["rel_path"])

    total = len(cutouts)
    passed_count = sum(1 for c in cutouts if c["passed"])
    flagged_count = total - passed_count
    return {
        "project_dir": str(proj),
        "cut_dir": str(cut_dir),
        "total_cutouts": total,
        "passed_count": passed_count,
        "flagged_count": flagged_count,
        "all_passed": flagged_count == 0,
        "regen_nanobanana": regen_nanobanana,
        "rekey_or_regen": rekey_or_regen,
        "boxy_chopped": boxy_chopped,
        "magenta_bleed": magenta_bleed,
        "jagged_halo": jagged_halo,
        "cutouts": cutouts,
    }


# ---------------------------------------------------------------------------
# Main Auditor
# ---------------------------------------------------------------------------

def _discover_images(
    project_dir: Path,
    style_ref_resolved: Optional[Path],
    shot_groups: Optional[Dict[str, str]] = None,
) -> List[Tuple[str, Path, str]]:
    found: List[Tuple[str, Path, str]] = []
    groups = shot_groups or {}
    for sub in ("elements/raw", "elements/cut", "backgrounds"):
        folder = project_dir / sub
        if not folder.is_dir():
            continue
        for p in sorted(folder.iterdir()):
            if not p.is_file() or p.suffix.lower() not in IMAGE_EXTS:
                continue
            if style_ref_resolved is not None and p.resolve() == style_ref_resolved:
                continue
            grp = _classify_asset_group(sub, p.stem, groups)
            found.append((f"{sub}/{p.name}", p, grp))
    return found


def audit_consistency(
    project_dir: Union[str, Path],
    style_ref: Optional[Union[str, Path]] = None,
    out_sheet: str = "consistency_contact_sheet.jpg",
) -> Dict[str, Any]:
    """Run quantitative visual consistency audit over elements/raw/, elements/cut/, and backgrounds/.

    - Tags background plates separately so they never distort cutout color medians.
    - Compares characters against character medians, backgrounds against background medians,
      and props against locked style palette anchors + prop medians so hero props (e.g. gold bullion/coins)
      are not falsely failed when dark-suited characters dominate.
    """
    proj = Path(project_dir).resolve()
    if not proj.is_dir():
        raise FileNotFoundError(f"Project directory does not exist: {proj}")

    style_ref_path: Optional[Path] = None
    if style_ref is not None and str(style_ref).strip():
        cand = Path(style_ref)
        if not cand.is_absolute():
            cand = (proj / cand).resolve()
        else:
            cand = cand.resolve()
        if not cand.is_file():
            raise FileNotFoundError(f"style_ref image not found: {cand}")
        style_ref_path = cand

    shot_groups, palette_anchors = _load_project_metadata(proj)
    images = _discover_images(proj, style_ref_path, shot_groups=shot_groups)
    cutout_quality = audit_cutout_quality(proj)
    cutout_by_rel = {c["rel_path"]: c for c in cutout_quality["cutouts"]}
    report_path = proj / "consistency_report.json"
    sheet_path = Path(out_sheet)
    if not sheet_path.is_absolute():
        sheet_path = proj / sheet_path

    if not images:
        empty_report = {
            "project_dir": str(proj),
            "style_ref": str(style_ref_path) if style_ref_path else None,
            "baseline_mode": "empty",
            "total_images": 0,
            "passed_count": 0,
            "regen_count": 0,
            "pass_rate": 0.0,
            "mean_score": 0.0,
            "min_score": 0.0,
            "all_passed": False,
            "regen_list": [],
            "split_panel_suspects": [],
            "cutout_quality": cutout_quality,
            "contact_sheet": None,
            "report_path": str(report_path),
            "images": [],
        }
        report_path.write_text(json.dumps(empty_report, ensure_ascii=False, indent=2), encoding="utf-8")
        return empty_report

    # Compute signatures & seam metrics
    sigs: List[Dict[str, Any]] = []
    seams: List[Dict[str, Any]] = []
    for _, img_path, _ in images:
        sigs.append(compute_signature(img_path))
        seams.append(detect_split_panel_seam(img_path))

    # Build separate per-group medians so background plates never distort cutout medians
    char_sigs = [sg for (_, _, grp), sg in zip(images, sigs) if grp == "character"]
    prop_sigs = [sg for (_, _, grp), sg in zip(images, sigs) if grp == "prop"]
    bg_sigs = [sg for (_, _, grp), sg in zip(images, sigs) if grp == "background"]
    cutout_sigs = char_sigs + prop_sigs

    global_median = _median_signature(cutout_sigs if cutout_sigs else sigs)
    char_median = _median_signature(char_sigs) if char_sigs else global_median
    prop_median = _median_signature(prop_sigs) if prop_sigs else global_median
    bg_median = _median_signature(bg_sigs) if bg_sigs else global_median

    if style_ref_path is not None:
        ref_sig = compute_signature(style_ref_path)
        baseline = _blend_signatures(ref_sig, global_median, w_ref=0.45)
        char_baseline = _blend_signatures(ref_sig, char_median, w_ref=0.45)
        prop_baseline = _blend_signatures(ref_sig, prop_median, w_ref=0.45)
        bg_baseline = _blend_signatures(ref_sig, bg_median, w_ref=0.45)
        baseline_mode = "group_aware(0.45*style_ref + 0.55*group_median + palette_anchors)"
    else:
        ref_sig = None
        baseline = global_median
        char_baseline = char_median
        prop_baseline = prop_median
        bg_baseline = bg_median
        baseline_mode = "group_aware(char_median | prop_palette_anchors | bg_median)"

    records: List[Dict[str, Any]] = []
    regen_list: List[str] = []
    split_suspects: List[str] = []

    for (rel_path, img_path, grp), sig, seam in zip(images, sigs, seams):
        if grp == "character":
            breakdown = _score_against_baseline(sig, char_baseline)
            comp_mode = "character_median"
        elif grp == "background":
            med_bd = _score_against_baseline(sig, bg_baseline)
            if len(bg_sigs) <= 1 and style_ref_path is None:
                pal_bd = _score_against_palette_anchors(img_path, sig, palette_anchors)
                breakdown = pal_bd if pal_bd["raw_score"] >= med_bd["raw_score"] else med_bd
                comp_mode = "background_palette_anchors"
            else:
                breakdown = med_bd
                comp_mode = "background_median"
        else:
            med_bd = _score_against_baseline(sig, prop_baseline)
            pal_bd = _score_against_palette_anchors(img_path, sig, palette_anchors)
            if pal_bd["raw_score"] >= med_bd["raw_score"]:
                # Blend palette anchor fidelity (75%) with prop median (25%) for balanced prop scoring
                blended_raw = round(min(100.0, 0.75 * pal_bd["raw_score"] + 0.25 * max(med_bd["raw_score"], pal_bd["raw_score"] * 0.85)), 2)
                breakdown = {
                    "raw_score": blended_raw,
                    "hist_sim": pal_bd["hist_sim"],
                    "warmth_sim": pal_bd["warmth_sim"],
                    "luma_sim": pal_bd["luma_sim"],
                    "sat_sim": pal_bd["sat_sim"],
                    "palette_match": pal_bd["palette_match"],
                    "prop_median_score": med_bd["raw_score"],
                }
                comp_mode = "prop_palette_anchors"
            else:
                breakdown = dict(med_bd, palette_match=pal_bd["palette_match"])
                comp_mode = "prop_median"

        score = breakdown["raw_score"]
        flags: List[str] = []

        if seam["suspect"]:
            flags.append("split_panel_collage_suspect")
            score = min(score, SEAM_SCORE_CAP)
            split_suspects.append(rel_path)

        cq_rec = cutout_by_rel.get(rel_path)
        cq_failed = False
        if cq_rec is not None and not cq_rec["passed"]:
            cq_failed = True
            for cf in cq_rec["flags"]:
                if cf not in flags:
                    flags.append(cf)

        is_dark = bool(DARK_SCENE_RE.search(img_path.stem)) or (grp == "background" and sig["mean_luma"] < 58.0)
        threshold = DARK_THRESHOLD if is_dark else STD_THRESHOLD
        passed = (score >= threshold) and ("split_panel_collage_suspect" not in flags) and (not cq_failed)
        if not passed:
            regen_list.append(rel_path)

        rec_doc: Dict[str, Any] = {
            "name": img_path.name,
            "rel_path": rel_path,
            "path": str(img_path),
            "asset_group": grp,
            "comparison_baseline": comp_mode,
            "score": round(score, 2),
            "threshold": threshold,
            "is_dark_scene": is_dark,
            "passed": passed,
            "verdict": "PASS" if passed else (cq_rec["status"] if (cq_rec is not None and cq_failed) else "REGEN"),
            "flags": flags,
            "breakdown": breakdown,
            "signature": {
                "warmth": sig["warmth"],
                "mean_luma": sig["mean_luma"],
                "std_luma": sig["std_luma"],
                "mean_sat": sig["mean_sat"],
                "width": sig["width"],
                "height": sig["height"],
            },
            "seam": seam,
        }
        if cq_rec is not None:
            rec_doc["cutout_quality"] = {
                "status": cq_rec["status"],
                "category": cq_rec["category"],
                "flags": cq_rec["flags"],
                "metrics": cq_rec["metrics"],
                "instruction": cq_rec["instruction"],
            }
        records.append(rec_doc)

    total = len(records)
    passed_count = sum(1 for r in records if r["passed"])
    regen_count = total - passed_count
    scores_all = [r["score"] for r in records]
    mean_score = round(sum(scores_all) / float(total), 2)
    min_score = round(min(scores_all), 2)
    pass_rate = round((passed_count / float(total)) * 100.0, 1)

    report: Dict[str, Any] = {
        "project_dir": str(proj),
        "style_ref": str(style_ref_path) if style_ref_path else None,
        "baseline_mode": baseline_mode,
        "group_counts": {
            "character": len(char_sigs),
            "prop": len(prop_sigs),
            "background": len(bg_sigs),
        },
        "baseline": {
            "warmth": baseline["warmth"],
            "mean_luma": baseline["mean_luma"],
            "std_luma": baseline["std_luma"],
            "mean_sat": baseline["mean_sat"],
        },
        "total_images": total,
        "passed_count": passed_count,
        "regen_count": regen_count,
        "pass_rate": pass_rate,
        "mean_score": mean_score,
        "min_score": min_score,
        "all_passed": regen_count == 0,
        "regen_list": regen_list,
        "split_panel_suspects": split_suspects,
        "cutout_quality": cutout_quality,
        "contact_sheet": str(sheet_path),
        "report_path": str(report_path),
        "images": records,
    }

    _render_contact_sheet(records, sheet_path, report, style_ref_path=style_ref_path)
    report_path.write_text(json.dumps(report, ensure_ascii=False, indent=2), encoding="utf-8")
    return report


# ---------------------------------------------------------------------------
# CLI
# ---------------------------------------------------------------------------

def _print_summary(rep: Dict[str, Any]) -> None:
    print("=" * 72)
    print(
        f"CONSISTENCY AUDIT  |  PASS: {rep['passed_count']}/{rep['total_images']} "
        f"({rep['pass_rate']:.1f}%)  |  Mean: {rep['mean_score']:.1f}/100  |  Baseline: {rep['baseline_mode']}"
    )
    print("-" * 72)
    for r in rep["images"]:
        flag_str = f"  [{', '.join(r['flags'])}]" if r["flags"] else ""
        dark_str = " (dark>=54)" if r["is_dark_scene"] else " (std>=62)"
        print(
            f"  [{r['verdict']:<5s}] {r['score']:5.1f}/100{dark_str:<11s}  {r['rel_path']}{flag_str}"
        )
    print("-" * 72)
    if rep["regen_list"]:
        print(f"REGEN REQUIRED ({len(rep['regen_list'])}): {', '.join(rep['regen_list'])}")
    else:
        print("ALL IMAGES PASSED CONSISTENCY GATE.")

    cq = rep.get("cutout_quality") or {}
    if cq.get("total_cutouts", 0) > 0:
        print("-" * 72)
        print(
            f"CUTOUT QUALITY & EDGE AUDIT  |  PASS: {cq['passed_count']}/{cq['total_cutouts']}  |  "
            f"REGEN_NANOBANANA: {len(cq.get('regen_nanobanana') or [])}  |  "
            f"REKEY_OR_REGEN: {len(cq.get('rekey_or_regen') or [])}"
        )
        print(f"  {'STATUS':<18s} {'CUTOUT':<28s} {'L/R/T EDGE%':<16s} {'MAG%':<7s} FLAGS")
        flagged_instructions: List[Tuple[str, str]] = []
        for c in cq.get("cutouts") or []:
            m = c.get("metrics") or {}
            lrt = (
                f"{m.get('left_edge_frac', 0.0) * 100:2.0f}/"
                f"{m.get('right_edge_frac', 0.0) * 100:2.0f}/"
                f"{m.get('top_edge_frac', 0.0) * 100:2.0f}%"
            )
            mag_s = f"{m.get('magenta_bleed_pct', 0.0):.2f}%"
            fl_s = ", ".join(c.get("flags") or []) or ("EXEMPT_WIDE" if c.get("wide_fullbleed_exempt") else "OK")
            nm_disp = c["name"] if len(c["name"]) <= 27 else (c["name"][:24] + "...")
            print(f"  [{c['status']:<16s}] {nm_disp:<28s} {lrt:<16s} {mag_s:<7s} {fl_s}")
            if not c["passed"] and c.get("instruction"):
                flagged_instructions.append((c["name"], c["instruction"]))
        if flagged_instructions:
            print("-" * 72)
            for fname, instr in flagged_instructions:
                print(f"  ACTION [{fname}]: {instr}")

    print(f"Contact Sheet -> {rep['contact_sheet']}")
    print(f"JSON Report   -> {rep['report_path']}")
    print("=" * 72)


def main(argv: Optional[Sequence[str]] = None) -> int:
    ap = argparse.ArgumentParser(description="Quantitative Visual Consistency Proof Auditor (V4.0)")
    ap.add_argument("project_dir", help="Project directory containing elements/raw/ and/or elements/cut/")
    ap.add_argument("--style-ref", default=None, help="Optional reference style image path (45%% weight)")
    ap.add_argument("--out", default="consistency_contact_sheet.jpg", help="Contact sheet filename or path")
    ap.add_argument("--json", action="store_true", dest="as_json", help="Print JSON report only")
    ap.add_argument("--strict", action="store_true", help="Exit 1 if any image fails")
    args = ap.parse_args(argv)

    rep = audit_consistency(args.project_dir, style_ref=args.style_ref, out_sheet=args.out)
    if args.as_json:
        print(json.dumps(rep, ensure_ascii=False, indent=2))
    else:
        _print_summary(rep)
    if args.strict and not rep["all_passed"]:
        return 1
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
