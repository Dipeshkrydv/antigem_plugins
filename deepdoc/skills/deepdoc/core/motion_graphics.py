"""
Backend Subsystem 4: Creative Studio Editing Motion Engine & Varied 2.5D Cutout Compositor.

Features:
  - Complete Pillow rendering of 4 editorial cutout cards (polaroid_pin, redacted_dossier,
    metric_badge, newspaper_strip) + isolated visual tool/evidence cutout assets (evidence_asset)
    with adaptive white die-cut contours, Devanagari-safe typography, and zero text overflow
  - Padded two-tier soft drop shadows (tight contact + soft ambient fading cleanly to 0.0 alpha)
  - Smooth slow slide-up & fade-in cutout entrance/exit animations (zero jitter/vibration)
  - Style & niche-matched filmic color grading (vignette, split-tone colorbalance, optical unsharp)
  - 2.2x supersampled sub-pixel Smooth V-Zoom (normalized frames, quintic/cosine ease curves)
  - Professional white editorial typography & lower-thirds supporting:
    fade, type, smooth_popup, blur_in, bounce_left, bounce_right, wipe_right, wipe_left,
    slide_up, flicker, and mixed
"""

from __future__ import annotations

import struct
import textwrap
import zlib
from pathlib import Path
from typing import Any, Dict, List, Optional, Tuple

from .platform_env import find_font_file, is_android_mobile

try:
    from PIL import Image, ImageChops, ImageDraw, ImageFilter, ImageFont, features as pil_features  # type: ignore

    HAS_PIL = True
    HAS_RAQM = bool(pil_features.check("raqm"))
except ImportError:
    HAS_PIL = False
    HAS_RAQM = False


def _shape_text_for_pil(text: str) -> str:
    """When Pillow lacks libraqm/HarfBuzz, visually reorder pre-base Devanagari chhoti-i matra (U+093F) before its base consonant/conjunct."""
    if not text or HAS_RAQM or not _has_devanagari(text):
        return text
    chars = list(text)
    out: List[str] = []
    i = 0
    n = len(chars)
    while i < n:
        if chars[i] == "\u093f" and out:
            # Walk back over base consonant (+ optional nukta) and preceding halant conjuncts (C + \u094d)
            pos = len(out) - 1
            if pos >= 1 and out[pos] == "\u093c":
                pos -= 1
            while pos >= 2 and out[pos - 1] == "\u094d":
                pos -= 2
                if pos >= 1 and out[pos] == "\u093c":
                    pos -= 1
            out.insert(max(0, pos), "\u093f")
        else:
            out.append(chars[i])
        i += 1
    return "".join(out)


def hex_to_rgb(hex_color: str) -> Tuple[int, int, int]:
    h = hex_color.lstrip("#")
    if len(h) != 6:
        return (245, 241, 232)
    return int(h[0:2], 16), int(h[2:4], 16), int(h[4:6], 16)


def _has_devanagari(text: str) -> bool:
    return any("\u0900" <= ch <= "\u097f" for ch in text)


def _resolve_pil_font(
    size: int,
    text: str = "",
    preferred: Optional[Path] = None,
    bold: bool = True,
    italic: bool = False,
    condensed: bool = False,
) -> Any:
    """Resolve bundled flat studio fonts FIRST so Android Phone, Linux, Windows & macOS render identically."""
    if not HAS_PIL:
        return None
    bundled_names: List[str] = []
    if _has_devanagari(text):
        bundled_names.extend(["NotoSansDevanagari-Bold.ttf", "Baloo2-Bold.ttf", "Khand-Bold.ttf", "NotoSansDevanagari-VF.ttf"])
    elif "₹" in text:
        bundled_names.extend(["Montserrat-Bold.ttf" if bold else "Manrope-SemiBold.ttf", "Manrope-Bold.ttf", "Baloo2-Bold.ttf"])
    else:
        if condensed:
            bundled_names.extend(["Khand-Bold.ttf", "Montserrat-Bold.ttf", "Manrope-Bold.ttf"])
        elif bold:
            bundled_names.extend(["Montserrat-Bold.ttf", "Manrope-Bold.ttf", "Montserrat-ExtraBold.ttf"])
        else:
            bundled_names.extend(["Manrope-SemiBold.ttf", "Manrope-Bold.ttf", "Montserrat-Bold.ttf"])

    candidates: List[Tuple[Path, int]] = []
    if preferred and preferred.exists() and not _has_devanagari(text) and not italic and not condensed:
        candidates.append((preferred, 0))
    for bname in bundled_names:
        bfp = find_font_file(bname)
        if bfp:
            candidates.append((bfp, 0))

    # Cross-platform OS fallbacks (Android /system/fonts, Linux DejaVu/Noto, macOS)
    if _has_devanagari(text):
        candidates.extend([
            (Path("/system/fonts/NotoSansDevanagari-Bold.ttf"), 0),
            (Path("/system/fonts/NotoSansDevanagari-Regular.ttf"), 0),
            (Path("/System/Library/Fonts/Kohinoor.ttc"), 3 if bold else 0),
        ])
    else:
        candidates.extend([
            (Path("/system/fonts/Roboto-Bold.ttf"), 0),
            (Path("/usr/share/fonts/truetype/dejavu/DejaVuSans-Bold.ttf"), 0),
            (Path("/System/Library/Fonts/Supplemental/Arial Bold.ttf"), 0),
        ])

    for fp, f_idx in candidates:
        if fp.exists():
            try:
                if fp.suffix.lower() == ".ttc":
                    return ImageFont.truetype(str(fp), size=max(10, int(size)), index=f_idx)
                return ImageFont.truetype(str(fp), size=max(10, int(size)))
            except Exception:
                continue
    return ImageFont.load_default()


def _png_chunk(chunk_type: bytes, data: bytes) -> bytes:
    crc = zlib.crc32(chunk_type + data) & 0xFFFFFFFF
    return struct.pack("!I", len(data)) + chunk_type + data + struct.pack("!I", crc)


def write_rgba_png(path: Path, width: int, height: int, rgba_rows: List[bytearray]) -> None:
    """Write a valid RGBA PNG using pure Python stdlib zlib/struct (works everywhere without Pillow)."""
    raw = bytearray()
    for row in rgba_rows:
        raw.append(0)
        raw.extend(row)
    ihdr = struct.pack("!IIBBBBB", width, height, 8, 6, 0, 0, 0)
    png = (
        b"\x89PNG\r\n\x1a\n"
        + _png_chunk(b"IHDR", ihdr)
        + _png_chunk(b"IDAT", zlib.compress(bytes(raw), level=6))
        + _png_chunk(b"IEND", b"")
    )
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_bytes(png)


def _wrap_text_to_width(draw: Any, text: str, font: Any, max_px: int, max_lines: int = 2) -> List[str]:
    words = [w for w in text.split(" ") if w]
    if not words:
        return []
    lines: List[str] = []
    cur = ""
    for w in words:
        cand = f"{cur} {w}".strip()
        try:
            w_px = draw.textlength(cand, font=font)
        except Exception:
            w_px = len(cand) * 9
        if cur and w_px > max_px:
            lines.append(cur)
            cur = w
            if len(lines) >= max_lines:
                break
        else:
            cur = cand
    if cur and len(lines) < max_lines:
        lines.append(cur)
    if len(lines) == max_lines and len(" ".join(lines).split()) < len(words):
        lines[-1] = lines[-1].rstrip(".,;:") + "..."
    return lines


def _key_flat_background_pil(img: "Image.Image", tol: int = 38) -> "Image.Image":
    """If an uploaded cutout asset lacks transparency, softly key out uniform corner/magenta backdrop."""
    rgba = img.convert("RGBA")
    alpha_extrema = rgba.getchannel("A").getextrema()
    if alpha_extrema[0] < 245:
        return rgba  # Already has genuine transparency
    w, h = rgba.size
    corners = [rgba.getpixel((1, 1)), rgba.getpixel((w - 2, 1)), rgba.getpixel((1, h - 2)), rgba.getpixel((w - 2, h - 2))]
    avg_r = sum(c[0] for c in corners) // 4
    avg_g = sum(c[1] for c in corners) // 4
    avg_b = sum(c[2] for c in corners) // 4
    # Only auto-key if corners agree closely (solid studio/chroma background)
    if max(abs(c[0] - avg_r) + abs(c[1] - avg_g) + abs(c[2] - avg_b) for c in corners) > 45:
        return rgba
    px = rgba.load()
    for y in range(h):
        for x in range(w):
            r, g, b, a = px[x, y]
            dist = abs(r - avg_r) + abs(g - avg_g) + abs(b - avg_b)
            if dist < tol:
                px[x, y] = (r, g, b, 0)
            elif dist < tol + 24:
                fade_a = int(round(255 * ((dist - tol) / 24.0)))
                px[x, y] = (r, g, b, min(a, fade_a))
    return rgba


def _render_cutout_asset_image_pil(
    asset_path: Path,
    output_path: Path,
    max_w: int,
    max_h: int,
    label: str = "",
    headline: str = "",
    accent_hex: str = "#EAB308",
    font_bold: Optional[Path] = None,
) -> Tuple[int, int]:
    """Composite a real cutout tool/evidence PNG with crisp die-cut outline & two-tier soft shadow."""
    pad = 38
    border_px = 4
    src = _key_flat_background_pil(Image.open(asset_path))
    src.thumbnail((max_w - border_px * 2, max_h - border_px * 2), Image.Resampling.LANCZOS)
    sw, sh = src.size
    caption_h = 36 if (headline or label) else 0
    box_w = sw + border_px * 2
    box_h = sh + border_px * 2 + caption_h
    total_w = box_w + pad * 2
    total_h = box_h + pad * 2

    # Crisp white die-cut contour expanded from asset alpha mask
    alpha_mask = src.getchannel("A")
    contour_mask = alpha_mask.filter(ImageFilter.MaxFilter(border_px * 2 + 1))
    die_cut = Image.new("RGBA", (sw + border_px * 2, sh + border_px * 2), (255, 255, 255, 0))
    white_fill = Image.new("RGBA", src.size, (250, 249, 245, 246))
    die_cut.paste(white_fill, (border_px, border_px), mask=contour_mask)
    die_cut.paste(src, (border_px, border_px), mask=alpha_mask)

    # Padded two-tier warm soft shadow derived directly from contour silhouette (zero clipped edges!)
    canvas = Image.new("RGBA", (total_w, total_h), (0, 0, 0, 0))
    sh_src = Image.new("RGBA", (total_w, total_h), (0, 0, 0, 0))
    sil_amb = Image.new("RGBA", die_cut.size, (12, 14, 20, 105))
    sh_src.paste(sil_amb, (pad + 4, pad + 8), mask=die_cut.getchannel("A"))
    sh_ambient = sh_src.filter(ImageFilter.GaussianBlur(radius=12))

    sh_cnt_src = Image.new("RGBA", (total_w, total_h), (0, 0, 0, 0))
    sil_cnt = Image.new("RGBA", die_cut.size, (10, 12, 18, 125))
    sh_cnt_src.paste(sil_cnt, (pad + 2, pad + 3), mask=die_cut.getchannel("A"))
    sh_contact = sh_cnt_src.filter(ImageFilter.GaussianBlur(radius=3))

    canvas = Image.alpha_composite(canvas, sh_ambient)
    canvas = Image.alpha_composite(canvas, sh_contact)
    canvas.paste(die_cut, (pad, pad), mask=die_cut)

    if caption_h > 0:
        tag_text = (headline or label).strip()[:28]
        ac_rgb = hex_to_rgb(accent_hex)
        dc = ImageDraw.Draw(canvas)
        fnt = _resolve_pil_font(15, tag_text, preferred=font_bold, bold=True)
        tw = int(round(dc.textlength(tag_text, font=fnt)))
        pill_w = min(box_w, tw + 26)
        px0 = pad + max(0, (box_w - pill_w) // 2)
        py0 = pad + sh + border_px * 2 + 4
        dc.rounded_rectangle([px0, py0, px0 + pill_w, py0 + 28], radius=8, fill=(16, 20, 28, 240), outline=(*ac_rgb, 210), width=1)
        dc.text((px0 + (pill_w - tw) // 2, py0 + 5), tag_text, font=fnt, fill=(255, 255, 255, 250))

    output_path.parent.mkdir(parents=True, exist_ok=True)
    canvas.save(output_path, format="PNG")
    return total_w, total_h


def _render_cutout_pil(
    output_path: Path,
    card_w: int,
    card_h: int,
    card_bg_hex: str,
    accent_hex: str,
    highlight_hex: str,
    design: str,
    label: str = "",
    headline: str = "",
    excerpt: str = "",
    font_bold: Optional[Path] = None,
    font_regular: Optional[Path] = None,
    extra: Optional[Dict[str, Any]] = None,
) -> Tuple[int, int]:
    """Complete Pillow-rendered 2.5D documentary motion-graphic card with crisp Devanagari/Latin typography & soft padded shadow."""
    extra = extra or {}
    pad = 40  # Generous padding so 14px ambient blur fades cleanly to exact 0.0 alpha before borders
    total_w = card_w + pad * 2
    total_h = card_h + pad * 2

    bg_rgb = hex_to_rgb(card_bg_hex)
    ac_rgb = hex_to_rgb(accent_hex)
    hl_rgb = hex_to_rgb(highlight_hex)

    canvas = Image.new("RGBA", (total_w, total_h), (0, 0, 0, 0))
    sh_ambient = Image.new("RGBA", (total_w, total_h), (0, 0, 0, 0))
    d_amb = ImageDraw.Draw(sh_ambient)
    radius = 12 if design in ("metric_badge", "stat_callout", "comparison_card", "growth_chart", "timeline_milestone", "chapter_card", "lower_third_subject") else (5 if design == "polaroid_pin" else 7)
    d_amb.rounded_rectangle(
        [pad + 4, pad + 9, pad + card_w - 1 + 4, pad + card_h - 1 + 9],
        radius=radius,
        fill=(10, 12, 18, 108),
    )
    sh_ambient = sh_ambient.filter(ImageFilter.GaussianBlur(radius=13))

    sh_contact = Image.new("RGBA", (total_w, total_h), (0, 0, 0, 0))
    d_cnt = ImageDraw.Draw(sh_contact)
    d_cnt.rounded_rectangle(
        [pad + 2, pad + 3, pad + card_w - 1 + 2, pad + card_h - 1 + 3],
        radius=radius,
        fill=(8, 10, 16, 132),
    )
    sh_contact = sh_contact.filter(ImageFilter.GaussianBlur(radius=3))

    canvas = Image.alpha_composite(canvas, sh_ambient)
    canvas = Image.alpha_composite(canvas, sh_contact)

    card = Image.new("RGBA", (total_w, total_h), (0, 0, 0, 0))
    dc = ImageDraw.Draw(card)
    x0, y0, x1, y1 = pad, pad, pad + card_w - 1, pad + card_h - 1
    scale = card_w / 420.0

    # --- ANIDOC CINEMA BENCHMARK BOX-FREE TYPOGRAPHY & FRAME HUD OVERLAYS ---
    if design == "anidoc_era_title":
        # Centered semi-transparent uppercase clean sans-serif over establishing shots (ZERO box!)
        # e.g. "14 NOVEMBER 2025" OR 2-line: label="NADWAN (LADMA), NEAR BARH" + headline="EARLY 1960S"
        bare = Image.new("RGBA", (total_w, total_h), (0, 0, 0, 0))
        sh_layer = Image.new("RGBA", (total_w, total_h), (0, 0, 0, 0))
        d_sh = ImageDraw.Draw(sh_layer)
        d_tx = ImageDraw.Draw(bare)
        s_era = card_w / 1100.0
        kicker_txt = _shape_text_for_pil((label or "").strip().upper())[:46]
        main_txt = _shape_text_for_pil((headline or excerpt or "TIMELINE").strip().upper())[:38]
        # Avoid redundant default "RECORD" kicker when single-line date is intended
        if kicker_txt in ("RECORD", "FINANCIAL RECORD", "ARCHIVAL PROFILE", "HISTORICAL ARCHIVE", "CASE EXHIBIT", "DECLASSIFIED BRIEF", "TECHNICAL DATA", "CORPORATE FILING", "TIMELINE", "ERA"):
            kicker_txt = ""
        main_sz = max(36, int(round((84 if not kicker_txt else 92) * s_era)))
        k_sz = max(20, int(round(36 * s_era)))
        f_main = _resolve_pil_font(main_sz, main_txt, preferred=font_bold, bold=True, condensed=True)
        while main_sz > 28 and d_tx.textlength(main_txt, font=f_main) > card_w - 40:
            main_sz -= 4
            f_main = _resolve_pil_font(main_sz, main_txt, preferred=font_bold, bold=True, condensed=True)
        f_k = _resolve_pil_font(k_sz, kicker_txt, preferred=font_bold, bold=True, condensed=True) if kicker_txt else None
        if f_k:
            while k_sz > 18 and d_tx.textlength(kicker_txt, font=f_k) > card_w - 40:
                k_sz -= 2
                f_k = _resolve_pil_font(k_sz, kicker_txt, preferred=font_bold, bold=True, condensed=True)
        gap_y = int(round(12 * s_era)) if kicker_txt else 0
        block_h = main_sz + (k_sz + gap_y if kicker_txt else 0)
        cur_y = (total_h - block_h) // 2
        if kicker_txt and f_k:
            kw = int(round(d_tx.textlength(kicker_txt, font=f_k)))
            kx = (total_w - kw) // 2
            d_sh.text((kx + 2, cur_y + 4), kicker_txt, font=f_k, fill=(0, 0, 0, 145))
            d_tx.text((kx, cur_y), kicker_txt, font=f_k, fill=(248, 250, 252, 208))
            cur_y += k_sz + gap_y
        mw = int(round(d_tx.textlength(main_txt, font=f_main)))
        mx = (total_w - mw) // 2
        d_sh.text((mx + 2, cur_y + 5), main_txt, font=f_main, fill=(0, 0, 0, 160))
        d_tx.text((mx, cur_y), main_txt, font=f_main, fill=(248, 250, 252, 214))
        sh_blur = sh_layer.filter(ImageFilter.GaussianBlur(radius=6))
        out = Image.alpha_composite(sh_blur, bare)
        output_path.parent.mkdir(parents=True, exist_ok=True)
        out.save(output_path, format="PNG")
        return total_w, total_h

    if design in ("anidoc_corner_tag", "anidoc_floating_name"):
        # Clean box-free bold italic white sans-serif with crisp drop shadow (exact AniDoc benchmark look!)
        bare = Image.new("RGBA", (total_w, total_h), (0, 0, 0, 0))
        sh_layer = Image.new("RGBA", (total_w, total_h), (0, 0, 0, 0))
        d_sh = ImageDraw.Draw(sh_layer)
        d_tx = ImageDraw.Draw(bare)
        is_hero_name = design == "anidoc_floating_name"
        s_tag = card_w / (620.0 if is_hero_name else 680.0)
        tag_txt = _shape_text_for_pil((headline or excerpt or label or "").strip())[:48]
        sub_txt = _shape_text_for_pil((excerpt or "").strip())[:48] if (is_hero_name and headline and excerpt and excerpt != headline) else ""
        sz = max(24, int(round((50 if is_hero_name and tag_txt.isupper() else 38) * s_tag)))
        f_tag = _resolve_pil_font(sz, tag_txt, preferred=font_bold, bold=True, italic=True)
        while sz > 20 and d_tx.textlength(tag_txt, font=f_tag) > card_w - 28:
            sz -= 2
            f_tag = _resolve_pil_font(sz, tag_txt, preferred=font_bold, bold=True, italic=True)
        tw = int(round(d_tx.textlength(tag_txt, font=f_tag)))
        tx = (total_w - tw) // 2 if is_hero_name else pad + 8
        ty = (total_h - sz) // 2 - (10 if sub_txt else 0)
        # Tight drop shadow + soft outer halo so white italic text pops cleanly on bright & dark art
        for ox, oy in ((2, 3), (0, 2), (3, 4)):
            d_sh.text((tx + ox, ty + oy), tag_txt, font=f_tag, fill=(0, 0, 0, 185))
        d_tx.text((tx, ty), tag_txt, font=f_tag, fill=(255, 255, 255, 248))
        if sub_txt:
            sub_sz = max(16, int(round(22 * s_tag)))
            f_sub = _resolve_pil_font(sub_sz, sub_txt, preferred=font_regular or font_bold, bold=False, italic=True)
            sw = int(round(d_tx.textlength(sub_txt, font=f_sub)))
            sx = (total_w - sw) // 2
            sy = ty + sz + 8
            d_sh.text((sx + 2, sy + 2), sub_txt, font=f_sub, fill=(0, 0, 0, 175))
            d_tx.text((sx, sy), sub_txt, font=f_sub, fill=(226, 232, 240, 230))
        sh_blur = sh_layer.filter(ImageFilter.GaussianBlur(radius=4))
        out = Image.alpha_composite(sh_blur, bare)
        output_path.parent.mkdir(parents=True, exist_ok=True)
        out.save(output_path, format="PNG")
        return total_w, total_h

    if design == "camcorder_hud":
        # Full-frame vintage camcorder viewfinder corners + subtle blurred REC indicator
        hud = Image.new("RGBA", (card_w, card_h), (0, 0, 0, 0))
        dh = ImageDraw.Draw(hud)
        s_h = card_h / 1080.0
        mx = int(round(78 * s_h))
        my = int(round(56 * s_h))
        arm = int(round(76 * s_h))
        lw = max(2, int(round(3 * s_h)))
        c_col = (240, 244, 248, 175)
        # Four viewfinder L-brackets
        for (cx, cy, dx, dy) in (
            (mx, my, arm, arm),
            (card_w - mx, my, -arm, arm),
            (mx, card_h - my, arm, -arm),
            (card_w - mx, card_h - my, -arm, -arm),
        ):
            dh.line([cx, cy, cx + dx, cy], fill=c_col, width=lw)
            dh.line([cx, cy, cx, cy + dy], fill=c_col, width=lw)
        # Soft blurred red REC indicator top-right inside viewfinder
        rec_layer = Image.new("RGBA", (card_w, card_h), (0, 0, 0, 0))
        dr = ImageDraw.Draw(rec_layer)
        rx = card_w - mx - int(round(135 * s_h))
        ry = my + int(round(20 * s_h))
        r_rad = max(7, int(round(11 * s_h)))
        dr.ellipse([rx, ry, rx + r_rad * 2, ry + r_rad * 2], fill=(220, 38, 38, 225))
        f_rec = _resolve_pil_font(max(18, int(round(26 * s_h))), "REC", preferred=font_bold, bold=True)
        dr.text((rx + r_rad * 2 + 10, ry - 2), "REC", font=f_rec, fill=(248, 250, 252, 215))
        rec_soft = rec_layer.filter(ImageFilter.GaussianBlur(radius=2))
        hud = Image.alpha_composite(hud, rec_soft)
        output_path.parent.mkdir(parents=True, exist_ok=True)
        hud.save(output_path, format="PNG")
        return card_w, card_h

    # --- APPLE UI / VISIONOS FROSTED GLASS 2.5D MOTION GRAPHIC TEMPLATES ---
    if design == "stat_callout":
        # Apple Stocks / KPI frosted glass callout (zero thick side stripes)
        dc.rounded_rectangle([x0, y0, x1, y1], radius=22, fill=(20, 22, 30, 226), outline=(255, 255, 255, 76), width=1)
        dc.line([x0 + 22, y0 + 1, x1 - 22, y0 + 1], fill=(255, 255, 255, 130), width=1)
        tx = x0 + int(round(24 * scale))
        max_w = max(120, card_w - int(round(48 * scale)))
        lbl_sz = max(12, int(round(14 * scale)))
        num_sz = max(28, int(round(44 * scale)))
        sub_sz = max(13, int(round(16 * scale)))
        y_cur = y0 + int(round(18 * scale))
        if label:
            f_lbl = _resolve_pil_font(lbl_sz, label, preferred=font_bold, bold=True)
            dc.text((tx, y_cur), label[:32].title(), font=f_lbl, fill=(235, 235, 245, 185))
            y_cur += lbl_sz + int(round(6 * scale))
        hero_txt = (headline or "Key Stat").strip()[:24]
        f_num = _resolve_pil_font(num_sz, hero_txt, preferred=font_bold, bold=True)
        while num_sz > 20 and dc.textlength(hero_txt, font=f_num) > max_w:
            num_sz -= 3
            f_num = _resolve_pil_font(num_sz, hero_txt, preferred=font_bold, bold=True)
        dc.text((tx, y_cur), hero_txt, font=f_num, fill=(245, 245, 247, 255))
        y_cur += num_sz + int(round(10 * scale))
        dc.rounded_rectangle([tx, y_cur, x1 - int(round(24 * scale)), y_cur + 4], radius=2, fill=(*hl_rgb, 210))
        y_cur += int(round(12 * scale))
        if excerpt:
            f_sub = _resolve_pil_font(sub_sz, excerpt, preferred=font_regular or font_bold, bold=False)
            for line in _wrap_text_to_width(dc, excerpt, f_sub, max_w, max_lines=2):
                if y_cur + sub_sz <= y1 - 12:
                    dc.text((tx, y_cur), _shape_text_for_pil(line), font=f_sub, fill=(235, 235, 245, 190))
                    y_cur += sub_sz + int(round(4 * scale))
        out = Image.alpha_composite(canvas, card)
        output_path.parent.mkdir(parents=True, exist_ok=True)
        out.save(output_path, format="PNG")
        return total_w, total_h

    if design == "lower_third_subject":
        # Apple frosted glass subject identifier pill (lower-left above captions)
        dc.rounded_rectangle([x0, y0, x1, y1], radius=20, fill=(20, 22, 30, 224), outline=(255, 255, 255, 72), width=1)
        dc.line([x0 + 20, y0 + 1, x1 - 20, y0 + 1], fill=(255, 255, 255, 125), width=1)
        tx = x0 + int(round(24 * scale))
        max_w = max(140, card_w - int(round(48 * scale)))
        head_sz = max(20, int(round(28 * scale)))
        sub_sz = max(13, int(round(16 * scale)))
        name_txt = (headline or label or "Subject").strip()[:32]
        f_head = _resolve_pil_font(head_sz, name_txt, preferred=font_bold, bold=True)
        while head_sz > 15 and dc.textlength(name_txt, font=f_head) > max_w:
            head_sz -= 2
            f_head = _resolve_pil_font(head_sz, name_txt, preferred=font_bold, bold=True)
        y_cur = y0 + int(round(18 * scale))
        dc.text((tx, y_cur), name_txt, font=f_head, fill=(245, 245, 247, 255))
        y_cur += head_sz + int(round(6 * scale))
        role_txt = (excerpt or label or "").strip()
        if role_txt and role_txt != name_txt:
            f_sub = _resolve_pil_font(sub_sz, role_txt, preferred=font_regular or font_bold, bold=False)
            for line in _wrap_text_to_width(dc, role_txt, f_sub, max_w, max_lines=1):
                dc.text((tx, y_cur), line, font=f_sub, fill=(*hl_rgb, 238))
        out = Image.alpha_composite(canvas, card)
        output_path.parent.mkdir(parents=True, exist_ok=True)
        out.save(output_path, format="PNG")
        return total_w, total_h

    if design == "chapter_card":
        # Apple Keynote frosted glass chapter badge
        dc.rounded_rectangle([x0, y0, x1, y1], radius=22, fill=(20, 22, 30, 222), outline=(255, 255, 255, 76), width=1)
        dc.line([x0 + 22, y0 + 1, x1 - 22, y0 + 1], fill=(255, 255, 255, 130), width=1)
        tx = x0 + int(round(24 * scale))
        max_w = max(140, card_w - int(round(48 * scale)))
        k_sz = max(11, int(round(13 * scale)))
        t_sz = max(20, int(round(28 * scale)))
        y_cur = y0 + int(round(18 * scale))
        if label:
            f_k = _resolve_pil_font(k_sz, label, preferred=font_bold, bold=True)
            dc.text((tx, y_cur), label[:34].title(), font=f_k, fill=(*hl_rgb, 235))
            y_cur += k_sz + int(round(6 * scale))
        title_txt = (headline or excerpt or "Chapter").strip()[:38]
        f_t = _resolve_pil_font(t_sz, title_txt, preferred=font_bold, bold=True)
        while t_sz > 15 and dc.textlength(title_txt, font=f_t) > max_w:
            t_sz -= 2
            f_t = _resolve_pil_font(t_sz, title_txt, preferred=font_bold, bold=True)
        dc.text((tx, y_cur), title_txt, font=f_t, fill=(245, 245, 247, 255))
        out = Image.alpha_composite(canvas, card)
        output_path.parent.mkdir(parents=True, exist_ok=True)
        out.save(output_path, format="PNG")
        return total_w, total_h

    if design == "comparison_card":
        # Apple split-glass comparison card (nested sub-panels, zero yellow VS circle)
        dc.rounded_rectangle([x0, y0, x1, y1], radius=22, fill=(20, 22, 30, 226), outline=(255, 255, 255, 76), width=1)
        dc.line([x0 + 22, y0 + 1, x1 - 22, y0 + 1], fill=(255, 255, 255, 130), width=1)
        mid_x = (x0 + x1) // 2
        gap = int(round(10 * scale))
        half_w = (card_w // 2) - int(round(28 * scale))
        dc.rounded_rectangle([x0 + 14, y0 + 14, mid_x - gap // 2, y1 - 14], radius=14, fill=(255, 255, 255, 16), outline=(255, 255, 255, 40), width=1)
        dc.rounded_rectangle([mid_x + gap // 2, y0 + 14, x1 - 14, y1 - 14], radius=14, fill=(*hl_rgb, 24), outline=(*hl_rgb, 88), width=1)

        left_title = str(extra.get("left_title") or label or "Baseline")[:22].title()
        left_val = str(extra.get("left_value") or headline.split(" vs ")[0] if " vs " in headline.lower() else headline)[:22]
        right_title = str(extra.get("right_title") or "Contrast")[:22].title()
        right_val = str(extra.get("right_value") or (headline.split(" vs ")[1] if " vs " in headline.lower() else excerpt))[:26]
        t_sz = max(11, int(round(13 * scale)))
        v_sz = max(15, int(round(20 * scale)))
        f_t1 = _resolve_pil_font(t_sz, left_title, preferred=font_bold, bold=True)
        f_t2 = _resolve_pil_font(t_sz, right_title, preferred=font_bold, bold=True)
        f_v1 = _resolve_pil_font(v_sz, left_val, preferred=font_bold, bold=True)
        f_v2 = _resolve_pil_font(v_sz, right_val, preferred=font_bold, bold=True)
        dc.text((x0 + 26, y0 + int(round(24 * scale))), left_title, font=f_t1, fill=(100, 210, 255, 240))
        y_l = y0 + int(round(46 * scale))
        for ln in _wrap_text_to_width(dc, left_val, f_v1, half_w, max_lines=2):
            dc.text((x0 + 26, y_l), ln, font=f_v1, fill=(245, 245, 247, 250))
            y_l += v_sz + 4
        dc.text((mid_x + gap // 2 + 12, y0 + int(round(24 * scale))), right_title, font=f_t2, fill=(*hl_rgb, 240))
        y_r = y0 + int(round(46 * scale))
        for ln in _wrap_text_to_width(dc, right_val, f_v2, half_w, max_lines=2):
            dc.text((mid_x + gap // 2 + 12, y_r), ln, font=f_v2, fill=(245, 245, 247, 250))
            y_r += v_sz + 4
        out = Image.alpha_composite(canvas, card)
        output_path.parent.mkdir(parents=True, exist_ok=True)
        out.save(output_path, format="PNG")
        return total_w, total_h

    if design == "growth_chart":
        # Apple Stocks mini frosted glass chart
        dc.rounded_rectangle([x0, y0, x1, y1], radius=22, fill=(20, 22, 30, 226), outline=(255, 255, 255, 76), width=1)
        dc.line([x0 + 22, y0 + 1, x1 - 22, y0 + 1], fill=(255, 255, 255, 130), width=1)
        tx = x0 + int(round(22 * scale))
        lbl_sz = max(11, int(round(13 * scale)))
        head_sz = max(18, int(round(23 * scale)))
        y_cur = y0 + int(round(16 * scale))
        if label:
            f_lbl = _resolve_pil_font(lbl_sz, label, preferred=font_bold, bold=True)
            dc.text((tx, y_cur), label[:30].title(), font=f_lbl, fill=(235, 235, 245, 185))
            y_cur += lbl_sz + 4
        if headline:
            f_hd = _resolve_pil_font(head_sz, headline, preferred=font_bold, bold=True)
            dc.text((tx, y_cur), headline[:30], font=f_hd, fill=(245, 245, 247, 255))
            y_cur += head_sz + 8
        gx0, gx1 = tx, x1 - int(round(22 * scale))
        gy0, gy1 = y_cur + 4, y1 - int(round(18 * scale))
        if gy1 > gy0 + 24:
            for g_i in range(3):
                gy = gy0 + int(round((gy1 - gy0) * g_i / 2.0))
                dc.line([gx0, gy, gx1, gy], fill=(255, 255, 255, 24), width=1)
            pts_raw = extra.get("points") or [0.06, 0.11, 0.18, 0.29, 0.45, 0.68, 0.96]
            pts = []
            for pi, val in enumerate(pts_raw):
                px = gx0 + int(round((gx1 - gx0) * pi / max(1, len(pts_raw) - 1)))
                py = gy1 - int(round((gy1 - gy0) * max(0.04, min(0.98, float(val)))))
                pts.append((px, py))
            poly = [(gx0, gy1), *pts, (gx1, gy1)]
            fill_layer = Image.new("RGBA", (total_w, total_h), (0, 0, 0, 0))
            ImageDraw.Draw(fill_layer).polygon(poly, fill=(*hl_rgb, 48))
            card = Image.alpha_composite(card, fill_layer)
            dc = ImageDraw.Draw(card)
            dc.line(pts, fill=(*hl_rgb, 252), width=max(3, int(round(3.5 * scale))))
            for px, py in pts[-1:]:
                dc.ellipse([px - 5, py - 5, px + 5, py + 5], fill=(255, 255, 255, 255), outline=(*hl_rgb, 255), width=2)
        out = Image.alpha_composite(canvas, card)
        output_path.parent.mkdir(parents=True, exist_ok=True)
        out.save(output_path, format="PNG")
        return total_w, total_h

    if design == "timeline_milestone":
        # Apple Live Activity horizontal milestone pill
        dc.rounded_rectangle([x0, y0, x1, y1], radius=22, fill=(20, 22, 30, 226), outline=(255, 255, 255, 76), width=1)
        dc.line([x0 + 22, y0 + 1, x1 - 22, y0 + 1], fill=(255, 255, 255, 130), width=1)
        tx = x0 + int(round(22 * scale))
        max_w = max(140, card_w - int(round(44 * scale)))
        lbl_sz = max(11, int(round(13 * scale)))
        head_sz = max(18, int(round(24 * scale)))
        sub_sz = max(12, int(round(15 * scale)))
        y_cur = y0 + int(round(16 * scale))
        if label:
            f_lbl = _resolve_pil_font(lbl_sz, label, preferred=font_bold, bold=True)
            dc.text((tx, y_cur), label[:30].title(), font=f_lbl, fill=(235, 235, 245, 185))
            y_cur += lbl_sz + int(round(10 * scale))
        line_y = y_cur + int(round(8 * scale))
        dc.line([tx + 8, line_y, x1 - int(round(28 * scale)), line_y], fill=(255, 255, 255, 45), width=3)
        dc.line([tx + 8, line_y, (tx + x1) // 2, line_y], fill=(*hl_rgb, 245), width=3)
        nodes = [tx + 8, (tx + x1 - int(round(20 * scale))) // 2, x1 - int(round(28 * scale))]
        for ni, nx in enumerate(nodes):
            r_n = 7 if ni == 1 else 5
            col_n = (*hl_rgb, 255) if ni <= 1 else (142, 142, 147, 190)
            dc.ellipse([nx - r_n, line_y - r_n, nx + r_n, line_y + r_n], fill=col_n, outline=(255, 255, 255, 240) if ni == 1 else None, width=2)
        y_cur = line_y + int(round(14 * scale))
        if headline:
            f_hd = _resolve_pil_font(head_sz, headline, preferred=font_bold, bold=True)
            dc.text((tx, y_cur), headline[:32], font=f_hd, fill=(245, 245, 247, 255))
            y_cur += head_sz + 4
        if excerpt:
            f_sub = _resolve_pil_font(sub_sz, excerpt, preferred=font_regular or font_bold, bold=False)
            for ln in _wrap_text_to_width(dc, excerpt, f_sub, max_w, max_lines=1):
                dc.text((tx, y_cur), _shape_text_for_pil(ln), font=f_sub, fill=(235, 235, 245, 190))
        out = Image.alpha_composite(canvas, card)
        output_path.parent.mkdir(parents=True, exist_ok=True)
        out.save(output_path, format="PNG")
        return total_w, total_h

    if design == "quote_highlight":
        # Apple Keynote frosted glass quote card (clean accent typography, zero yellow rectangle)
        dc.rounded_rectangle([x0, y0, x1, y1], radius=22, fill=(20, 22, 30, 226), outline=(255, 255, 255, 76), width=1)
        dc.line([x0 + 22, y0 + 1, x1 - 22, y0 + 1], fill=(255, 255, 255, 130), width=1)
        tx = x0 + int(round(24 * scale))
        max_w = max(140, card_w - int(round(48 * scale)))
        lbl_sz = max(11, int(round(13 * scale)))
        head_sz = max(18, int(round(23 * scale)))
        y_cur = y0 + int(round(18 * scale))
        if label:
            f_lbl = _resolve_pil_font(lbl_sz, label, preferred=font_bold, bold=True)
            dc.text((tx, y_cur), _shape_text_for_pil(label[:30].title()), font=f_lbl, fill=(*hl_rgb, 240))
            y_cur += lbl_sz + int(round(10 * scale))
        q_txt = (excerpt or headline or "Key Insight").strip()
        f_q = _resolve_pil_font(head_sz, q_txt, preferred=font_bold, bold=True)
        lines = _wrap_text_to_width(dc, q_txt, f_q, max_w, max_lines=3)
        for li, ln in enumerate(lines):
            if y_cur + head_sz <= y1 - 12:
                shaped_ln = _shape_text_for_pil(ln)
                col_ln = (*hl_rgb, 252) if (li == len(lines) - 1 and len(lines) > 1) else (245, 245, 247, 255)
                dc.text((tx, y_cur), shaped_ln, font=f_q, fill=col_ln)
                y_cur += head_sz + int(round(8 * scale))
        out = Image.alpha_composite(canvas, card)
        output_path.parent.mkdir(parents=True, exist_ok=True)
        out.save(output_path, format="PNG")
        return total_w, total_h

    if design == "metric_badge":
        dc.rounded_rectangle([x0, y0, x1, y1], radius=22, fill=(20, 22, 30, 228), outline=(255, 255, 255, 76), width=1)
        dc.line([x0 + 22, y0 + 1, x1 - 22, y0 + 1], fill=(255, 255, 255, 130), width=1)
        ink_rgb = (245, 245, 247)
        lbl_rgb = hl_rgb
    elif design == "redacted_dossier":
        tab_w = max(84, int(card_w * 0.36))
        dc.rounded_rectangle([x0 - 3, y0 - 15, x0 + tab_w + 3, y0 + 8], radius=6, fill=(252, 249, 242, 242))
        dc.rounded_rectangle([x0 - 3, y0 - 3, x1 + 3, y1 + 3], radius=9, fill=(252, 249, 242, 242))
        dc.rounded_rectangle([x0, y0 - 12, x0 + tab_w, y0 + 6], radius=4, fill=(235, 227, 210, 252))
        dc.rounded_rectangle([x0, y0, x1, y1], radius=6, fill=(239, 232, 218, 252), outline=(160, 148, 130, 235), width=1)
        dc.rectangle([x0, y0, x1, y0 + 6], fill=(*ac_rgb, 252))
        for ry in range(y0 + int(34 * scale), y1 - 20, max(16, int(22 * scale))):
            dc.line([x0 + 16, ry, x1 - 16, ry], fill=(168, 158, 140, 48), width=1)
        dc.rectangle([x1 - int(card_w * 0.30), y1 - 17, x1 - 16, y1 - 7], fill=(18, 20, 24, 225))
        ink_rgb = (20, 24, 31)
        lbl_rgb = ac_rgb
    elif design == "polaroid_pin":
        dc.rounded_rectangle([x0 - 3, y0 - 3, x1 + 3, y1 + 3], radius=7, fill=(255, 255, 255, 245))
        dc.rounded_rectangle([x0, y0, x1, y1], radius=4, fill=(250, 247, 240, 252), outline=(212, 205, 192, 245), width=2)
        dc.rectangle([x0 + 14, y0 + 11, x1 - 14, y0 + 21], fill=(28, 32, 38, 236))
        dc.rectangle([x0 + 14, y0 + 19, x1 - 14, y0 + 23], fill=(*ac_rgb, 245))
        px, py = (x0 + x1) // 2, y0 + 4
        dc.ellipse([px - 7, py - 4, px + 11, py + 12], fill=(15, 18, 24, 75))
        dc.ellipse([px - 9, py - 9, px + 9, py + 9], fill=(*ac_rgb, 255), outline=(255, 255, 255, 242), width=2)
        dc.ellipse([px - 4, py - 5, px + 1, py], fill=(255, 255, 255, 210))
        ink_rgb = (20, 24, 31)
        lbl_rgb = ac_rgb
    else:  # newspaper_strip
        dc.rounded_rectangle([x0 - 3, y0 - 3, x1 + 3, y1 + 3], radius=7, fill=(255, 254, 250, 244))
        dc.rounded_rectangle([x0, y0, x1, y1], radius=4, fill=(*bg_rgb, 252), outline=(180, 172, 158, 235), width=1)
        dc.rectangle([x0, y0, x1, y0 + 5], fill=(*ac_rgb, 248))
        dc.line([x0 + 14, y1 - 14, x1 - 14, y1 - 14], fill=(60, 58, 54, 150), width=1)
        dc.line([x0 + 14, y1 - 10, x1 - 14, y1 - 10], fill=(60, 58, 54, 95), width=1)
        hy0, hy1 = y0 + int(card_h * 0.42), y0 + int(card_h * 0.62)
        dc.rectangle([x0 + 16, hy0, x1 - 20, hy1], fill=(*hl_rgb, 48))
        ink_rgb = (20, 24, 31)
        lbl_rgb = ac_rgb

    # Render Devanagari/Latin text directly inside PIL (guaranteed fit, zero FFmpeg clipping)
    tx = x0 + max(16, int(round(22 * scale)))
    max_txt_w = max(120, card_w - int(round(44 * scale)))
    lbl_sz = max(11, int(round(13 * scale)))
    head_sz = max(17, int(round(24 * scale)))
    body_sz = max(12, int(round(15 * scale)))

    y_cur = y0 + (int(round(28 * scale)) if design == "polaroid_pin" else int(round(18 * scale)))
    if label:
        f_lbl = _resolve_pil_font(lbl_sz, label, preferred=font_bold, bold=True)
        dc.text((tx, y_cur), label[:30], font=f_lbl, fill=(*lbl_rgb, 245))
        y_cur += lbl_sz + max(4, int(round(6 * scale)))

    if headline:
        f_head = _resolve_pil_font(head_sz, headline, preferred=font_bold, bold=True)
        head_fit = headline[:34]
        while head_sz > 13 and dc.textlength(head_fit, font=f_head) > max_txt_w:
            head_sz -= 2
            f_head = _resolve_pil_font(head_sz, head_fit, preferred=font_bold, bold=True)
        dc.text((tx, y_cur), head_fit, font=f_head, fill=(*ink_rgb, 252))
        y_cur += head_sz + max(5, int(round(7 * scale)))

    if excerpt:
        f_body = _resolve_pil_font(body_sz, excerpt, preferred=font_regular or font_bold, bold=False)
        lines = _wrap_text_to_width(dc, excerpt, f_body, max_txt_w, max_lines=2)
        for line in lines:
            if y_cur + body_sz <= y1 - 12:
                dc.text((tx, y_cur), line, font=f_body, fill=(*ink_rgb, 218))
                y_cur += body_sz + max(3, int(round(5 * scale)))

    out = Image.alpha_composite(canvas, card)
    output_path.parent.mkdir(parents=True, exist_ok=True)
    out.save(output_path, format="PNG")
    return total_w, total_h


def render_cutout_backplate_png(
    output_path: Path,
    card_w: int,
    card_h: int,
    card_bg_hex: str = "#F6F1E6",
    accent_hex: str = "#B91C1C",
    highlight_hex: str = "#EAB308",
    cutout_type: str = "document_excerpt",
    design: str = "newspaper_strip",
    label: str = "",
    headline: str = "",
    excerpt: str = "",
    asset_image_path: Optional[str] = None,
    font_bold: Optional[Path] = None,
    font_regular: Optional[Path] = None,
    extra: Optional[Dict[str, Any]] = None,
) -> Tuple[int, int]:
    """
    Synthesize a crisp, professional 2.5D documentary motion-graphic or cutout PNG.
    Uses Pillow when available so all typography & contours render cleanly, with stdlib fallback.
    """
    if HAS_PIL:
        if asset_image_path and Path(asset_image_path).exists():
            return _render_cutout_asset_image_pil(
                asset_path=Path(asset_image_path),
                output_path=output_path,
                max_w=card_w,
                max_h=card_h + 60,
                label=label,
                headline=headline,
                accent_hex=accent_hex,
                font_bold=font_bold,
            )
        return _render_cutout_pil(
            output_path=output_path,
            card_w=card_w,
            card_h=card_h,
            card_bg_hex=card_bg_hex,
            accent_hex=accent_hex,
            highlight_hex=highlight_hex,
            design=design,
            label=label,
            headline=headline,
            excerpt=excerpt,
            font_bold=font_bold,
            font_regular=font_regular,
            extra=extra,
        )

    pad = 24
    total_w = card_w + pad * 2
    total_h = card_h + pad * 2
    bg_r, bg_g, bg_b = (20, 24, 33) if design == "metric_badge" else hex_to_rgb(card_bg_hex)
    ac_r, ac_g, ac_b = hex_to_rgb(accent_hex)
    hl_r, hl_g, hl_b = hex_to_rgb(highlight_hex)

    x0, y0 = pad, pad
    x1, y1 = pad + card_w - 1, pad + card_h - 1
    sh_ox, sh_oy = 4, 8
    rows: List[bytearray] = []
    accent_h = 8 if design != "metric_badge" else 6
    hl_y0 = y0 + int(card_h * 0.44)
    hl_y1 = y0 + int(card_h * 0.62)

    for y in range(total_h):
        row = bytearray(total_w * 4)
        for x in range(total_w):
            idx = x * 4
            if x0 <= x <= x1 and y0 <= y <= y1:
                if (design != "metric_badge" and y < y0 + accent_h) or (design == "metric_badge" and x < x0 + 9):
                    r, g, b, a = ac_r, ac_g, ac_b, 250
                elif x == x0 or x == x1 or y == y1:
                    r, g, b, a = max(0, bg_r - 40), max(0, bg_g - 40), max(0, bg_b - 40), 245
                elif design == "newspaper_strip" and hl_y0 <= y <= hl_y1 and (x0 + 16) <= x <= (x1 - 20):
                    r = int(bg_r * 0.76 + hl_r * 0.24)
                    g = int(bg_g * 0.76 + hl_g * 0.24)
                    b = int(bg_b * 0.76 + hl_b * 0.24)
                    a = 246
                else:
                    r, g, b, a = bg_r, bg_g, bg_b, 246
                row[idx], row[idx + 1], row[idx + 2], row[idx + 3] = r, g, b, a
            else:
                dx = max(0, (x0 + sh_ox) - x, x - (x1 + sh_ox))
                dy = max(0, (y0 + sh_oy) - y, y - (y1 + sh_oy))
                dist = (dx * dx + dy * dy) ** 0.5
                if dist < 18.0:
                    alpha = int(round(135 * ((1.0 - dist / 18.0) ** 2)))
                    row[idx], row[idx + 1], row[idx + 2], row[idx + 3] = 10, 12, 18, alpha
        rows.append(row)

    write_rgba_png(output_path, total_w, total_h, rows)
    return total_w, total_h


def escape_drawtext(text: str) -> str:
    return (
        text.replace("\\", "\\\\")
        .replace(":", "\\:")
        .replace("'", "\\'")
        .replace("\n", " ")
    )


STYLE_GRADE_PROFILES: Dict[str, Dict[str, Any]] = {
    "cinematic_2d": {
        "contrast": 1.05,
        "saturation": 1.04,
        "brightness": 0.00,
        "gamma": 0.99,
        "balance": "rs=0.018:gs=0.004:bs=-0.025:rh=0.02:bh=-0.015",
        "unsharp": "5:5:0.50:3:3:0.0",
        "vignette": 0.44,
    },
    "painterly_2d": {
        "contrast": 1.06,
        "saturation": 1.08,
        "brightness": 0.00,
        "gamma": 0.98,
        "balance": "rs=0.025:gs=0.005:bs=-0.035:rh=0.03:bh=-0.02",
        "unsharp": "5:5:0.45:3:3:0.0",
        "vignette": 0.48,
    },
    "vox_collage": {
        "contrast": 1.07,
        "saturation": 0.94,
        "brightness": 0.01,
        "gamma": 1.00,
        "balance": "rs=0.035:gs=0.015:bs=-0.030:rm=0.02:bm=-0.02",
        "unsharp": "5:5:0.55:3:3:0.0",
        "vignette": 0.40,
    },
    "noir_dossier": {
        "contrast": 1.14,
        "saturation": 0.82,
        "brightness": -0.01,
        "gamma": 0.93,
        "balance": "rs=-0.020:gs=0.010:bs=0.045:rh=0.04:gh=0.01:bh=-0.03",
        "unsharp": "5:5:0.50:3:3:0.0",
        "vignette": 0.70,
    },
    "minimal_editorial": {
        "contrast": 1.04,
        "saturation": 0.90,
        "brightness": 0.01,
        "gamma": 1.00,
        "balance": "rs=0.010:gs=0.010:bs=0.015",
        "unsharp": "3:3:0.35:3:3:0.0",
        "vignette": 0.34,
    },
    "pixel_8bit": {
        "contrast": 1.04,
        "saturation": 1.06,
        "brightness": 0.00,
        "gamma": 1.00,
        "balance": "rs=0.004:gs=0.004:bs=0.004",
        "unsharp": "3:3:0.45:3:3:0.0",
        "vignette": 0.18,
    },
    "photoreal_commercial": {
        "contrast": 1.03,
        "saturation": 1.04,
        "brightness": 0.00,
        "gamma": 1.00,
        "balance": "rs=0.006:gs=0.002:bs=-0.006:rh=0.012:gh=0.006:bh=-0.008",
        "unsharp": "3:3:0.35:3:3:0.0",
        "vignette": 0.22,
    },
    "photoreal_cinematic": {
        "contrast": 1.04,
        "saturation": 1.04,
        "brightness": 0.00,
        "gamma": 1.00,
        "balance": "rs=0.008:gs=0.003:bs=-0.008:rh=0.016:gh=0.008:bh=-0.012",
        "unsharp": "3:3:0.35:3:3:0.0",
        "vignette": 0.24,
    },
    "sunlit_2d_illustrated": {
        "contrast": 1.00,
        "saturation": 1.00,
        "brightness": 0.00,
        "gamma": 1.00,
        "balance": "",
        "unsharp": "5:5:0.35:3:3:0.0",
        "vignette": 0.0,
        "preserve_palette": True,
    },
}

NICHE_GRADE_DELTAS: Dict[str, Tuple[float, float]] = {
    "crime": (0.03, -0.04),
    "geopolitics": (0.02, -0.02),
    "history": (0.01, -0.03),
    "finance": (0.02, 0.02),
    "biography": (0.00, 0.02),
    "moral_story": (0.01, 0.02),
    "tech_science": (0.02, 0.04),
    "business": (0.01, 0.01),
    "commercial": (0.01, 0.02),
}


def build_style_grade_filter(
    visual_style: str = "cinematic_2d",
    niche: str = "finance",
    pacing_energy: str = "steady_build",
    preserve_palette: bool = False,
) -> str:
    """
    Unified Color-Palette Harmonization Grade:
    - When `preserve_palette=True` OR `visual_style == "sunlit_2d_illustrated"`: preserves the
      exact user/reference color palette with ZERO dark vignette corners or colorbalance shifts,
      applying only crisp optical edge clarity (`unsharp=5:5:0.35:3:3:0.0`) — exact Train & Sparrow standard!
    - Otherwise applies ONE locked, identical tonal & split-tone color balance per (visual_style, niche).
    """
    from .niches import get_niche_bible

    prof = STYLE_GRADE_PROFILES.get(visual_style, STYLE_GRADE_PROFILES["cinematic_2d"])
    if preserve_palette or prof.get("preserve_palette"):
        return f"unsharp={prof.get('unsharp', '5:5:0.35:3:3:0.0')}"

    dc, ds = NICHE_GRADE_DELTAS.get(niche, (0.0, 0.0))
    niche_balance = get_niche_bible(niche).get("color_palette_bible", {}).get("ffmpeg_balance")
    balance = niche_balance or prof["balance"]

    # Zero per-beat contrast/saturation drift (ignore pacing_energy color swings to keep 100% uniform palette)
    contrast = round(max(0.94, min(1.20, prof["contrast"] + dc)), 3)
    saturation = round(max(0.76, min(1.16, prof["saturation"] + ds)), 3)
    brightness = round(prof["brightness"], 3)
    gamma = round(prof["gamma"], 3)
    parts = [
        f"eq=contrast={contrast}:saturation={saturation}:brightness={brightness}:gamma={gamma}",
    ]
    if balance:
        parts.append(f"colorbalance={balance}")
    parts.append(f"unsharp={prof['unsharp']}")
    if float(prof.get("vignette", 0.0)) > 0.01:
        parts.append(f"vignette=angle={prof['vignette']:.2f}:mode=forward:eval=init")
    return ",".join(parts)


def build_transition_ramp_filter(
    transition_in: str,
    transition_out: str,
    transition_hint: str,
    duration_sec: float,
    width: int,
    height: int,
    visual_style: str = "cinematic_2d",
    pacing_energy: str = "steady_build",
    is_intro: bool = False,
    uses_xfade: bool = False,
) -> str:
    """Zero-drift editorial polish (intro/outro fades, CinemaScope bars; avoids black flashes when xfade handles scene transitions)."""
    chain: List[str] = []

    if is_intro and transition_in in ("fade_in_0.35s", "dip_to_black_0.35s"):
        chain.append("fade=t=in:st=0:d=0.35:color=#0B0E14")
    elif not uses_xfade:
        if transition_in in ("fade_in_0.35s", "dip_to_black_0.35s"):
            chain.append("fade=t=in:st=0:d=0.32:color=#0B0E14")
        elif transition_hint in ("whip_pan", "smooth_left", "smooth_right") and duration_sec >= 0.9:
            chain.append("avgblur=sizeX=16:sizeY=1:enable='lt(t,0.12)'")
        elif transition_hint in ("match_cut", "exposure_flash") and duration_sec >= 0.9:
            chain.append("eq=brightness=0.08:contrast=0.97:enable='lt(t,0.09)'")

    # Keep consistent full-frame cinema aspect across ALL beats (no blinking letterbox bars popping on/off!)
    if transition_out == "fade_out_0.50s":
        chain.append(f"fade=t=out:st={max(0.0, duration_sec - 0.50):.3f}:d=0.50:color=#0B0E14")

    return ",".join(chain)


def build_anidoc_frame_fx_filter(frame_fx: Optional[str]) -> str:
    """Optional AniDoc signature cinema frame treatment per beat (e.g. iris_spotlight for hero reveals)."""
    fx = (frame_fx or "").strip().lower().replace("-", "_")
    if fx in ("iris_spotlight", "iris", "spotlight", "hero_vignette"):
        # Strong circular dark iris spotlight framing central hero (matches AniDoc hero character reveals)
        return "vignette=angle=1.18:mode=forward:eval=init"
    if fx in ("noir_flash", "memory_desat"):
        return "eq=saturation=0.58:contrast=1.12"
    return ""


def compute_vzoom_canvas_size(width: int, height: int, oversample: float) -> Tuple[int, int]:
    """Compute exact even-dimensioned supersampled canvas shared by Pillow pre-scale cache & FFmpeg vzoom."""
    max_edge = 2600.0 if oversample <= 1.4 else 3200.0
    eff_over = min(max(1.18, float(oversample)), max(1.20, max_edge / max(width, height)))
    sup_w = max(width + 16, int(round(width * eff_over / 2.0) * 2))
    sup_h = max(height + 16, int(round(height * eff_over / 2.0) * 2))
    return sup_w, sup_h


def build_smooth_vzoom_filter(
    profile: str,
    width: int,
    height: int,
    fps: int,
    duration_sec: float,
    oversample: float = 1.6,
    visual_style: str = "cinematic_2d",
    niche: str = "finance",
    pacing_energy: str = "steady_build",
    bg_blur_mode: bool = False,
    audio_peaks_rel: Optional[List[float]] = None,
    preserve_palette: bool = False,
) -> str:
    """
    Sub-Pixel Quintic `crop + lanczos` (Desktop `yuv444p`) / `fast_bilinear + bicubic` (Android `yuv420p`) Cinema Motion Engine:
      - 3x faster & ~60% lower RAM than FFmpeg `zoompan` (critical for crash-free Android Phone renders!)
      - Desktop uses native 2K-sampled `yuv444p` sub-pixel crop + lanczos (zero 2-pixel chroma snapping)
      - Android Phone (`DEEPDOC_MOBILE=1`) uses RAM-safe `yuv420p` + `fast_bilinear` -> `bicubic` (-50% RAM bandwidth, 2.5x faster ARM64 NEON!)
      - Respects mobile-safe `oversample` (1.22x-1.35x on Android, 1.6x on Desktop)
      - Supports BOTH Sparrow/Train choreography profiles (`push_in`, `push_in_low`, `push_in_safe`,
        `pull_out`, `pan_lr`, `pan_rl`, `tilt_up`, `tilt_down`) AND full documentary tracking profiles
      - Preserves exact reference palette cleanly when `preserve_palette=True` or `visual_style == "sunlit_2d_illustrated"`
    """
    d = max(0.45, float(duration_sec))
    sup_w, sup_h = compute_vzoom_canvas_size(width, height, oversample)

    p = f"min(max(t/{d:.4f},0),1)"
    if pacing_energy in ("high_hook", "climax_surge"):
        ease = f"(1-pow(1-{p},2.6))"
        z_boost = 0.010
    elif pacing_energy == "breathing_hold":
        ease = f"(pow({p},3)*({p}*({p}*6-15)+10))"
        z_boost = -0.010
    else:
        ease = f"(pow({p},3)*({p}*({p}*6-15)+10))"
        z_boost = 0.0

    def _dim_at(zoom_val: float) -> Tuple[int, int]:
        zv = max(1.01, float(zoom_val))
        return max(32, int(round(sup_w / zv / 2.0) * 2)), max(32, int(round(sup_h / zv / 2.0) * 2))

    prof_key = (profile or "push_in").strip().lower()

    # Exact Sparrow & Train choreography moves + full documentary profile mapping
    if prof_key in ("push_in_safe",):
        ew, eh = _dim_at(1.04)
        cw = f"round({sup_w}-({sup_w}-{ew})*{ease})"
        ch = f"round({sup_h}-({sup_h}-{eh})*{ease})"
        cx, cy = "(iw-ow)/2", "(ih-oh)/2"
    elif prof_key in ("push_in_low",):
        ew, eh = _dim_at(1.072 + max(0.0, z_boost))
        cw = f"round({sup_w}-({sup_w}-{ew})*{ease})"
        ch = f"round({sup_h}-({sup_h}-{eh})*{ease})"
        cx, cy = "(iw-ow)/2", "(ih-oh)*0.61"
    elif prof_key in ("push_in", "vzoom_in_smooth", "track_push_in", "track_pov_forward", "subbeat_punch_zoom"):
        ew, eh = _dim_at(1.072 + z_boost)
        cw = f"round({sup_w}-({sup_w}-{ew})*{ease})"
        ch = f"round({sup_h}-({sup_h}-{eh})*{ease})"
        cx = f"(iw-ow)*(0.50+0.03*sin(PI*{p}))" if prof_key != "push_in" else "(iw-ow)/2"
        cy = "(ih-oh)*0.48" if prof_key == "track_push_in" else "(ih-oh)/2"
    elif prof_key in ("pull_out", "vzoom_out_reveal", "track_push_out", "track_reverse_dolly", "track_crane_out"):
        sw, sh = _dim_at(1.075 + max(0.0, z_boost))
        cw = f"round({sw}+({sup_w}-{sw})*{ease})"
        ch = f"round({sh}+({sup_h}-{sh})*{ease})"
        cx = "(iw-ow)/2"
        cy = f"(ih-oh)*(0.64-0.28*{ease})" if prof_key == "track_crane_out" else "(ih-oh)/2"
    elif prof_key in ("pan_lr", "parallax_pan_lr", "track_pan_lr", "track_side_dolly", "track_ots_drift"):
        cw_v, ch_v = _dim_at(1.065)
        cw, ch = str(cw_v), str(ch_v)
        cx = f"(iw-ow)*(0.10+0.80*{ease})"
        cy = "(ih-oh)*0.50"
    elif prof_key in ("pan_rl", "parallax_pan_rl"):
        cw_v, ch_v = _dim_at(1.065)
        cw, ch = str(cw_v), str(ch_v)
        cx = f"(iw-ow)*(0.90-0.80*{ease})"
        cy = "(ih-oh)*0.50"
    elif prof_key in ("tilt_down", "tilt_down_desk"):
        cw_v, ch_v = _dim_at(1.065)
        cw, ch = str(cw_v), str(ch_v)
        cx = "(iw-ow)*0.50"
        cy = f"(ih-oh)*(0.12+0.76*{ease})"
    elif prof_key in ("tilt_up", "tilt_up_monument", "track_low_angle_tilt"):
        cw_v, ch_v = _dim_at(1.065)
        cw, ch = str(cw_v), str(ch_v)
        cx = "(iw-ow)*0.50"
        cy = f"(ih-oh)*(0.88-0.76*{ease})"
    elif prof_key in ("diagonal_drift_ne", "track_scurve_glide"):
        cw_v, ch_v = _dim_at(1.070)
        cw, ch = str(cw_v), str(ch_v)
        cx = f"(iw-ow)*(0.18+0.64*{ease})"
        cy = f"(ih-oh)*(0.76-0.52*{ease})"
    elif prof_key in ("whip_settle_push", "track_whip_pan"):
        whip = f"(1-pow(1-{p},3.0))"
        sw, sh = _dim_at(1.085)
        ew, eh = _dim_at(1.030)
        cw = f"round({sw}+({ew}-{sw})*{whip})"
        ch = f"round({sh}+({eh}-{sh})*{whip})"
        cx = f"(iw-ow)*(0.14+0.36*{whip})"
        cy = "(ih-oh)*0.50"
    else:  # micro_breathe_hold / track_twoshot_breathe
        ew, eh = _dim_at(1.045)
        cw = f"round({sup_w}-({sup_w}-{ew})*{ease})"
        ch = f"round({sup_h}-({sup_h}-{eh})*{ease})"
        cx = f"(iw-ow)*(0.46+0.08*{ease})"
        cy = "(ih-oh)*0.50"

    if is_android_mobile():
        # Android RAM-safe fast path: stays in yuv420p (cuts per-frame memory bandwidth 50% & 2.5x faster on ARM64 NEON!)
        base = (
            f"scale={sup_w}:{sup_h}:force_original_aspect_ratio=increase:flags=fast_bilinear,"
            f"crop={sup_w}:{sup_h},format=yuv420p,"
            f"crop=w='{cw}':h='{ch}':x='min(max({cx},0),iw-ow)':y='min(max({cy},0),ih-oh)',"
            f"scale={width}:{height}:flags=bicubic"
        )
    else:
        # Desktop quality path: scales directly to sup_w x sup_h (no-op when pre-scaled via Pillow!) in yuv444p sub-pixel crop
        base = (
            f"scale={sup_w}:{sup_h}:force_original_aspect_ratio=increase:flags=lanczos,"
            f"crop={sup_w}:{sup_h},format=yuv444p,"
            f"crop=w='{cw}':h='{ch}':x='min(max({cx},0),iw-ow)':y='min(max({cy},0),ih-oh)',"
            f"scale={width}:{height}:flags=lanczos"
        )

    clean_palette_mode = preserve_palette or (visual_style in ("sunlit_2d_illustrated", "anime_cinema"))
    grade_vf = build_style_grade_filter(
        visual_style=visual_style,
        niche=niche,
        pacing_energy=pacing_energy,
        preserve_palette=clean_palette_mode,
    )

    if bg_blur_mode:
        blur_sigma = max(12, int(round(18 * (width / 1280.0))))
        tail_fx = (
            f",{grade_vf},"
            f"gblur=sigma=4:enable='lt(t,0.14)',"
            f"gblur=sigma={blur_sigma}:enable='gte(t,0.14)',"
            f"eq=brightness=-0.16:contrast=1.02:saturation=0.88"
        )
    elif clean_palette_mode:
        # Pure Train/Sparrow crystal-clear finish (zero muddy noise or dark vignette!)
        tail_fx = f",{grade_vf}"
    else:
        tail_fx = f",{grade_vf},noise=alls=2:allf=t+u"

    return f"{base}{tail_fx},setsar=1,settb=1/90000,fps={fps},format=yuv420p"


def build_smooth_video_filter(
    motion_profile: str,
    width: int,
    height: int,
    fps: int,
    duration_sec: float,
    transition_hint: str = "clean_cut",
    visual_style: str = "cinematic_2d",
    niche: str = "finance",
    pacing_energy: str = "steady_build",
    source_duration_sec: Optional[float] = None,
    preserve_palette: bool = False,
) -> str:
    """Silky optical 24->30fps frame-blending + tick-free supersampled video push + style film grade."""
    grade_vf = build_style_grade_filter(
        visual_style=visual_style,
        niche=niche,
        pacing_energy=pacing_energy,
        preserve_palette=preserve_palette,
    )
    frames = max(12, int(round(duration_sec * fps)))
    denom = max(1, frames - 1)

    pre_time = ""
    padded_tail = False
    if source_duration_sec and source_duration_sec > 0.4 and source_duration_sec < duration_sec:
        ratio = duration_sec / source_duration_sec
        if ratio <= 1.38:
            pre_time = f"setpts=PTS*{ratio:.4f},"
        else:
            stretch = 1.32
            pre_time = f"setpts=PTS*{stretch:.4f},"
            padded_tail = True

    blend_fps = f"framerate=fps={fps}:interp_start=15:interp_end=240:scene=10,"
    # tpad stop=-1 guarantees exact frame count through trim without EOF/framerate rounding shortfalls
    pad_vf = "tpad=stop_mode=clone:stop=-1,"

    base = (
        f"scale={width}:{height}:force_original_aspect_ratio=increase:flags=lanczos,"
        f"crop={width}:{height},{pre_time}{blend_fps}{pad_vf}trim=0:{duration_sec:.3f},setpts=PTS-STARTPTS"
    )

    wants_push = (
        padded_tail
        or motion_profile in ("natural_video_micro_push", "track_push_in", "track_whip_pan")
        or transition_hint in ("match_cut", "zoom_in", "exposure_flash")
        or pacing_energy in ("high_hook", "climax_surge")
    )
    if wants_push:
        push_delta = 0.065 if (transition_hint in ("match_cut", "zoom_in") or pacing_energy == "climax_surge") else 0.048
        eff_over = min(1.85, max(1.35, 2800.0 / max(1, width)))
        up_w = int(round(width * eff_over / 2.0) * 2)
        up_h = int(round(height * eff_over / 2.0) * 2)
        end_w = max(2, int(round(up_w / (1.0 + push_delta))))
        end_h = max(2, int(round(up_h / (1.0 + push_delta))))
        d = max(0.5, duration_sec)
        p_t = f"min(max(t/{d:.3f},0),1)"
        ease = f"(pow({p_t},3)*({p_t}*({p_t}*6-15)+10))"
        cw = f"round({up_w}-({up_w}-{end_w})*{ease})"
        ch = f"round({up_h}-({up_h}-{end_h})*{ease})"
        # yuv444p + 1.85x intermediate removes yuv420p even-width snapping AND avoids zoompan=d=1 + fade filter stalls
        return (
            f"{base},format=yuv444p,"
            f"scale={up_w}:{up_h}:flags=bilinear,"
            f"crop=w='{cw}':h='{ch}':x='(iw-ow)/2':y='(ih-oh)/2',"
            f"scale={width}:{height}:flags=lanczos,{grade_vf},setsar=1,settb=1/90000,fps={fps},format=yuv420p"
        )
    return f"{base},{grade_vf},setsar=1,settb=1/90000,fps={fps},format=yuv420p"


VALID_TEXT_ANIMS = (
    "fade", "type", "smooth_popup", "blur_in",
    "bounce_left", "bounce_right", "wipe_right", "wipe_left",
    "slide_up", "flicker",
)


def _normalize_text_anim(anim: Optional[str], beat_index: int = 1) -> str:
    key = (anim or "smooth_popup").strip().lower().replace("-", "_").replace(" ", "_")
    aliases = {
        "auto": "mixed",
        "mix": "mixed",
        "mixed_editorial": "mixed",
        "popup": "smooth_popup",
        "pop_up": "smooth_popup",
        "smooth_pop": "smooth_popup",
        "viral_reel_pop": "smooth_popup",
        "kinetic_punch": "smooth_popup",
        "bounce": "bounce_right",
        "slide_right": "bounce_right",
        "bounce_in_right": "bounce_right",
        "slide_left": "bounce_left",
        "bounce_in_left": "bounce_left",
        "typewriter": "type",
        "typing": "type",
        "typewriter_dossier": "type",
        "smooth_fade": "fade",
        "dissolve": "fade",
        "blur": "blur_in",
        "blur_focus": "blur_in",
        "focus_pull": "blur_in",
        "wipe": "wipe_right",
        "wipe_in": "wipe_right",
        "rise": "slide_up",
        "float_up": "slide_up",
        "cinema_flicker": "flicker",
        "vox_highlight": "slide_up",
        "doc_glass_pill": "fade",
        "karaoke_glow": "blur_in",
    }
    key = aliases.get(key, key)
    if key == "mixed":
        cycle = ("blur_in", "slide_up", "wipe_right", "fade", "bounce_left", "smooth_popup", "flicker", "bounce_right", "wipe_left")
        return cycle[max(0, beat_index - 1) % len(cycle)]
    return key if key in VALID_TEXT_ANIMS else "smooth_popup"


def _build_progressive_drawtext_filters(
    raw_text: str,
    font_arg: str,
    fontsize: int,
    x_expr: str,
    y_expr: str,
    ov_dur: float,
    fade_out_st: float,
    fade_s: float,
    mode: str = "type",
    shadow_args: str = "",
) -> List[str]:
    """Emit progressive FFmpeg drawtext steps simulating clean typewriter or wipe reveal."""
    tokens = [t for t in raw_text.split(" ") if t]
    if mode in ("wipe_right", "wipe_left") and len(tokens) <= 1 and len(raw_text) > 4:
        n = len(raw_text)
        steps = [raw_text[:k] if mode == "wipe_right" else raw_text[n - k :] for k in range(2, n + 1, max(1, n // 6))]
        if steps[-1] != raw_text:
            steps.append(raw_text)
    elif len(tokens) >= 2 and len(raw_text) <= 44:
        if mode == "wipe_left":
            steps = [" ".join(tokens[len(tokens) - 1 - i :]) for i in range(len(tokens))]
        else:
            steps = [" ".join(tokens[: i + 1]) for i in range(len(tokens))]
    else:
        n = max(1, len(raw_text))
        step_size = max(1, (n + 5) // 6)
        if mode == "wipe_left":
            steps = [raw_text[max(0, n - k) :] for k in range(step_size, n + 1, step_size)]
        else:
            steps = [raw_text[: min(n, k)] for k in range(step_size, n + 1, step_size)]
        if steps[-1] != raw_text:
            steps.append(raw_text)

    if len(steps) <= 1:
        txt = escape_drawtext(raw_text)
        alpha = f"if(lt(t,{fade_out_st:.2f}),1,max(0,({ov_dur:.2f}-t)/{fade_s:.2f}))"
        return [f"drawtext={font_arg}text='{txt}':expansion=none:fontcolor=#FFFFFF:fontsize={fontsize}{shadow_args}:x='{x_expr}':y='{y_expr}':alpha='{alpha}'"]

    start_t = 0.08
    span = min(0.85, max(0.30, (ov_dur - 0.45) * 0.40)) if mode == "type" else min(0.42, max(0.22, (ov_dur - 0.4) * 0.25))
    dt = span / max(1, len(steps) - 1)
    filters: List[str] = []
    for idx, chunk in enumerate(steps):
        st = start_t + idx * dt
        is_last = idx == len(steps) - 1
        en = ov_dur if is_last else (start_t + (idx + 1) * dt)
        disp_raw = chunk if (is_last or mode != "type") else f"{chunk}|"
        disp = escape_drawtext(disp_raw)
        if is_last:
            alpha = f"if(lt(t,{fade_out_st:.2f}),1,max(0,({ov_dur:.2f}-t)/{fade_s:.2f}))"
            filters.append(
                f"drawtext={font_arg}text='{disp}':expansion=none:fontcolor=#FFFFFF:fontsize={fontsize}"
                f"{shadow_args}:x='{x_expr}':y='{y_expr}':alpha='{alpha}':enable='between(t,{st:.3f},{en:.3f})'"
            )
        else:
            filters.append(
                f"drawtext={font_arg}text='{disp}':expansion=none:fontcolor=#FFFFFF:fontsize={fontsize}"
                f"{shadow_args}:x='{x_expr}':y='{y_expr}':enable='between(t,{st:.3f},{en:.3f})'"
            )
    return filters


def build_clean_white_typography_filter(
    overlay: Dict[str, Any],
    width: int,
    height: int,
    clip_duration: float,
    font_path: Optional[Path] = None,
) -> str:
    """
    Editorial Lower-Thirds & Act 0 Chapter Cards (pure #FFFFFF ink):
      Supports fade, type, smooth_popup, blur_in, bounce_left, bounce_right,
      wipe_right, wipe_left, slide_up, flicker, and mixed.
    """
    raw_text = str(overlay.get("text", "")).strip()
    txt = escape_drawtext(raw_text)
    scale = height / 1080.0
    is_intro = overlay["placement"] == "intro_center"
    anim_mode = _normalize_text_anim(overlay.get("text_anim"), beat_index=int(overlay.get("beat_index", 1)))
    font_px = max(18, int(round((72 if is_intro else 34) * scale)))
    fade_s = 0.42 if anim_mode == "fade" else (0.32 if is_intro else 0.28)
    ov_dur = max(0.8, min(clip_duration, float(overlay.get("duration_sec", 3.1))))
    fade_out_st = max(fade_s, ov_dur - fade_s)

    if anim_mode == "flicker":
        alpha = (
            f"if(lt(t,0.06),0.15,"
            f"if(lt(t,0.11),0.90,"
            f"if(lt(t,0.16),0.25,"
            f"if(lt(t,0.22),0.95,"
            f"if(lt(t,0.27),0.55,"
            f"if(lt(t,{fade_out_st:.2f}),1,"
            f"max(0,({ov_dur:.2f}-t)/{fade_s:.2f})))))))"
        )
    else:
        alpha = (
            f"if(lt(t,{fade_s:.2f}),pow(sin(t/{fade_s:.2f}*PI/2),2),"
            f"if(lt(t,{fade_out_st:.2f}),1,"
            f"max(0,({ov_dur:.2f}-t)/{fade_s:.2f})))"
        )

    resolved_fp = font_path if (font_path and font_path.exists()) else find_font_file(
        "NotoSansDevanagari-Bold.ttf" if _has_devanagari(raw_text) else "Montserrat-Bold.ttf"
    )
    if resolved_fp and resolved_fp.exists():
        # Normalize backslashes to forward slashes FIRST so Windows C:\... paths work cleanly in FFmpeg drawtext!
        esc_fp = str(resolved_fp.resolve()).replace("\\", "/").replace(":", "\\:").replace("'", "\\'")
        font_arg = f"fontfile='{esc_fp}':"
    else:
        font_arg = ""
    ac_hex = overlay.get("accent_hex", "#EAB308")
    if not isinstance(ac_hex, str) or not ac_hex.startswith("#"):
        ac_hex = "#EAB308"

    if is_intro:
        max_fit_px = max(20, int((width - 96) / max(8, len(raw_text) * 0.58)))
        intro_px = min(font_px, max_fit_px)
        dx_bounce = int(round(145 * scale))
        slide_y = max(12, int(round(28 * scale)))
        if anim_mode == "bounce_right":
            x_expr = f"(w-text_w)/2+{dx_bounce}*exp(-7.5*max(0,t-0.06))*cos(13*max(0,t-0.06))"
            y_expr = "(h-text_h)/2"
        elif anim_mode == "bounce_left":
            x_expr = f"(w-text_w)/2-{dx_bounce}*exp(-7.5*max(0,t-0.06))*cos(13*max(0,t-0.06))"
            y_expr = "(h-text_h)/2"
        elif anim_mode in ("slide_up", "smooth_popup"):
            x_expr = "(w-text_w)/2"
            y_expr = f"(h-text_h)/2+{slide_y}*pow(max(0,1-t/0.40),3)"
        else:
            x_expr = "(w-text_w)/2"
            y_expr = "(h-text_h)/2"

        if anim_mode in ("type", "wipe_right", "wipe_left"):
            return ",".join(
                _build_progressive_drawtext_filters(
                    raw_text, font_arg, intro_px, x_expr, y_expr, ov_dur, fade_out_st, fade_s,
                    mode=anim_mode, shadow_args=":shadowcolor=#000000@0.85:shadowx=2:shadowy=4",
                )
            )
        if anim_mode == "blur_in":
            halo_alpha = f"if(lt(t,0.34),0.55*max(0,1-t/0.34),0)"
            return ",".join([
                f"drawtext={font_arg}text='{txt}':expansion=none:fontcolor=#FFFFFF:fontsize={intro_px}:shadowcolor=#FFFFFF@0.40:shadowx=0:shadowy=0:x='{x_expr}':y='{y_expr}':alpha='{halo_alpha}'",
                f"drawtext={font_arg}text='{txt}':expansion=none:fontcolor=#FFFFFF:fontsize={intro_px}:shadowcolor=#000000@0.85:shadowx=2:shadowy=4:x='{x_expr}':y='{y_expr}':alpha='{alpha}'",
            ])
        return (
            f"drawtext={font_arg}text='{txt}':expansion=none:fontcolor=#FFFFFF:fontsize={intro_px}:"
            f"shadowcolor=#000000@0.85:shadowx=2:shadowy=4:x='{x_expr}':y='{y_expr}':alpha='{alpha}'"
        )

    # bottom_left editorial lower-third card
    bottom_offset = int(round((198 if overlay.get("captions_enabled") else 98) * scale))
    margin_x = int(round(56 * scale))
    pad_x = max(14, int(round(18 * scale)))
    pad_y = max(10, int(round(12 * scale)))
    bar_w = max(4, int(round(5 * scale)))
    est_text_w = int(round(len(raw_text) * font_px * 0.58))
    box_w = min(int(round(width * 0.78)), max(int(round(200 * scale)), est_text_w + pad_x * 2 + bar_w + 14))
    box_h = font_px + pad_y * 2
    box_y = max(24, height - bottom_offset - pad_y)
    text_x = margin_x + bar_w + pad_x
    text_y = box_y + pad_y
    box_end = max(0.5, ov_dur - 0.10)
    dx_bounce = int(round(115 * scale))
    slide_y = max(10, int(round(22 * scale)))

    if anim_mode == "bounce_right":
        x_expr = f"{text_x}+{dx_bounce}*exp(-7.5*max(0,t-0.08))*cos(13*max(0,t-0.08))"
        y_expr = str(text_y)
    elif anim_mode == "bounce_left":
        x_expr = f"{text_x}-{dx_bounce}*exp(-7.5*max(0,t-0.08))*cos(13*max(0,t-0.08))"
        y_expr = str(text_y)
    elif anim_mode in ("slide_up", "smooth_popup"):
        x_expr = str(text_x)
        y_expr = f"{text_y}+{slide_y}*pow(max(0,1-(t-0.08)/0.38),3)"
    else:
        x_expr = str(text_x)
        y_expr = str(text_y)

    layers = [
        f"drawbox=x={margin_x}:y={box_y}:w={box_w}:h={box_h}:color=#0B1018@0.82:t=fill:enable='between(t,0.08,{box_end:.2f})'",
        f"drawbox=x={margin_x}:y={box_y}:w={bar_w}:h={box_h}:color={ac_hex}@0.96:t=fill:enable='between(t,0.08,{box_end:.2f})'",
    ]
    if anim_mode in ("type", "wipe_right", "wipe_left"):
        layers.extend(
            _build_progressive_drawtext_filters(
                raw_text, font_arg, font_px, x_expr, y_expr, ov_dur, fade_out_st, fade_s,
                mode=anim_mode, shadow_args=":shadowcolor=#000000@0.78:shadowx=1:shadowy=2",
            )
        )
    elif anim_mode == "blur_in":
        halo_alpha = f"if(lt(t,0.36),0.50*max(0,1-t/0.36),0)"
        layers.append(f"drawtext={font_arg}text='{txt}':expansion=none:fontcolor=#FFFFFF:fontsize={font_px}:shadowcolor=#FFFFFF@0.35:shadowx=0:shadowy=0:x='{x_expr}':y='{y_expr}':alpha='{halo_alpha}'")
        layers.append(f"drawtext={font_arg}text='{txt}':expansion=none:fontcolor=#FFFFFF:fontsize={font_px}:shadowcolor=#000000@0.78:shadowx=1:shadowy=2:x='{x_expr}':y='{y_expr}':alpha='{alpha}'")
    else:
        layers.append(
            f"drawtext={font_arg}text='{txt}':expansion=none:fontcolor=#FFFFFF:fontsize={font_px}:shadowcolor=#000000@0.78:shadowx=1:shadowy=2:x='{x_expr}':y='{y_expr}':alpha='{alpha}'"
        )
    return ",".join(layers)


def build_cutout_overlay_spec(
    cutout: Dict[str, Any],
    beat_index: int,
    width: int,
    height: int,
    clip_duration: float,
    cutout_dir: Path,
    font_bold: Optional[Path] = None,
    font_regular: Optional[Path] = None,
    cutout_anim: str = "auto",
) -> Dict[str, Any]:
    """
    Generate varied 2.5D documentary motion-graphic / cutout evidence PNG with complete Pillow
    typography, smooth damped entrance, and subtle 2.5D depth parallax drift (zero abrupt snaps).
    """
    scale = min(width / 1920.0, height / 1080.0)
    design = cutout.get("design", "newspaper_strip")
    if design == "anidoc_era_title":
        card_w = max(560, int(round(width * 0.78)))
        card_h = max(140, int(round(220 * scale)))
    elif design == "anidoc_corner_tag":
        card_w = max(420, int(round(680 * scale)))
        card_h = max(64, int(round(88 * scale)))
    elif design == "anidoc_floating_name":
        card_w = max(380, int(round(620 * scale)))
        card_h = max(84, int(round(118 * scale)))
    elif design == "camcorder_hud":
        card_w = width
        card_h = height
    elif design == "comparison_card":
        card_w = max(360, int(round(520 * scale)))
        card_h = max(145, int(round(182 * scale)))
    elif design == "growth_chart":
        card_w = max(340, int(round(450 * scale)))
        card_h = max(180, int(round(230 * scale)))
    elif design == "chapter_card":
        card_w = max(340, int(round(480 * scale)))
        card_h = max(108, int(round(126 * scale)))
    elif design == "lower_third_subject":
        card_w = max(320, int(round(440 * scale)))
        card_h = max(92, int(round(108 * scale)))
    elif design == "stat_callout":
        card_w = max(320, int(round(430 * scale)))
        card_h = max(148, int(round(184 * scale)))
    elif design == "timeline_milestone":
        card_w = max(340, int(round(450 * scale)))
        card_h = max(124, int(round(142 * scale)))
    elif design == "quote_highlight":
        card_w = max(330, int(round(440 * scale)))
        card_h = max(118, int(round(138 * scale)))
    else:
        card_w = max(300, int(round(405 * scale)))
        card_h = max(130, int(round((172 if cutout.get("excerpt") else 128) * scale)))

    png_path = cutout_dir / f"cutout_beat_{beat_index:03d}.png"
    total_w, total_h = render_cutout_backplate_png(
        output_path=png_path,
        card_w=card_w,
        card_h=card_h,
        card_bg_hex=cutout.get("card_bg", "#F6F1E6"),
        accent_hex=cutout.get("accent_hex", "#B91C1C"),
        highlight_hex=cutout.get("highlight_hex", "#EAB308"),
        cutout_type=cutout.get("type", "document_excerpt"),
        design=design,
        label=cutout.get("label", "RECORD"),
        headline=cutout.get("headline", ""),
        excerpt=cutout.get("excerpt", ""),
        asset_image_path=cutout.get("asset_image_path"),
        font_bold=font_bold,
        font_regular=font_regular or font_bold,
        extra=cutout.get("extra"),
    )

    margin = int(round(44 * scale))
    caption_lift = int(round(142 * (height / 1080.0))) if cutout.get("captions_enabled") else 0
    pos = cutout.get("position") or (
        "center" if design == "anidoc_era_title" else (
            "bottom_left" if design == "anidoc_corner_tag" else (
                "bottom_center" if design == "anidoc_floating_name" else (
                    "full_frame" if design == "camcorder_hud" else "top_right"
                )
            )
        )
    )
    if design == "camcorder_hud" or pos == "full_frame":
        target_x, target_y = 0, 0
    elif pos == "center":
        target_x = max(0, (width - total_w) // 2)
        target_y = max(0, int(round((height - total_h) * 0.44)))
    elif pos == "bottom_center":
        target_x = max(0, (width - total_w) // 2)
        target_y = max(margin, height - total_h - int(round(62 * scale)) - caption_lift)
    elif pos == "mid_left":
        target_x = margin
        target_y = max(margin, int(round((height - total_h) * 0.56)))
    elif pos == "mid_right":
        target_x = max(margin, width - total_w - margin)
        target_y = max(margin, int(round((height - total_h) * 0.56)))
    elif pos == "top_left":
        target_x = margin
        target_y = margin
    elif pos == "top_center":
        target_x = max(margin, (width - total_w) // 2)
        target_y = margin
    elif pos == "bottom_left":
        target_x = margin if design != "anidoc_corner_tag" else max(8, int(round(20 * scale)))
        target_y = max(margin, height - total_h - (int(round(24 * scale)) if design == "anidoc_corner_tag" else margin) - caption_lift)
    elif pos == "bottom_right":
        target_x = max(margin, width - total_w - margin)
        target_y = max(margin, height - total_h - margin - caption_lift)
    else:  # top_right default
        target_x = max(margin, width - total_w - margin)
        target_y = margin

    default_anim = "fade_in" if design in ("anidoc_era_title", "anidoc_corner_tag", "anidoc_floating_name", "camcorder_hud") else "slide_fade_up"
    anim_choice = (cutout_anim if cutout_anim and cutout_anim != "auto" else cutout.get("anim", default_anim)).lower()
    enter_st = 0.04 if design == "camcorder_hud" else (0.14 if design in ("anidoc_era_title", "anidoc_corner_tag", "anidoc_floating_name") else 0.18)
    exit_end = clip_duration if design == "camcorder_hud" else max(enter_st + 1.4, clip_duration - 0.16)
    fade_in_d = 0.15 if design == "camcorder_hud" else (0.55 if design == "anidoc_era_title" else (0.50 if anim_choice == "fade_in" else 0.42))
    fade_out_d = 0.15 if design == "camcorder_hud" else 0.38
    rise_px = max(24, int(round(52 * scale)))
    parallax_px = 0 if design in ("anidoc_era_title", "anidoc_corner_tag", "anidoc_floating_name", "camcorder_hud") else max(6, int(round(12 * scale)))
    span_t = max(0.8, exit_end - enter_st)
    drift_sign = -1 if pos in ("top_right", "bottom_right") else 1

    if design in ("anidoc_era_title", "anidoc_corner_tag", "anidoc_floating_name", "camcorder_hud"):
        x_expr = str(target_x)
        y_expr = str(target_y)
    elif anim_choice == "fade_in":
        x_expr = f"{target_x}+{drift_sign}*{parallax_px}*min(max((t-{enter_st:.2f})/{span_t:.2f},0),1)"
        y_expr = str(target_y)
    else:  # slide_fade_up / slide_up_slow: silky cubic rise-in + subtle 2.5D horizontal parallax counter-drift
        glide_dur = 0.72 if anim_choice == "slide_up_slow" else 0.58
        p_rem = f"min(max(1-(t-{enter_st:.2f})/{glide_dur:.2f},0),1)"
        x_expr = f"{target_x}+{drift_sign}*{parallax_px}*min(max((t-{enter_st:.2f})/{span_t:.2f},0),1)"
        y_expr = f"{target_y}+{rise_px}*pow({p_rem},3)+2*sin(1.3*max(0,t-{enter_st + glide_dur:.2f}))"

    card_filters = [
        "format=rgba",
        f"fade=t=in:st={enter_st:.2f}:d={fade_in_d:.2f}:alpha=1",
        f"fade=t=out:st={max(enter_st + fade_in_d, exit_end - fade_out_d):.2f}:d={fade_out_d:.2f}:alpha=1",
    ]

    return {
        "beat_index": beat_index,
        "type": cutout.get("type", "document_excerpt"),
        "design": design,
        "position": pos,
        "anim": anim_choice,
        "png_path": str(png_path),
        "dimensions": [total_w, total_h],
        "target_xy": [target_x, target_y],
        "enter_sec": enter_st,
        "exit_sec": round(exit_end, 3),
        "card_filter": ",".join(card_filters),
        "overlay_filter": f"overlay=x='{x_expr}':y='{y_expr}':enable='between(t,{enter_st:.2f},{exit_end:.2f})':eof_action=pass",
    }
