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

try:
    from PIL import Image, ImageChops, ImageDraw, ImageFilter, ImageFont  # type: ignore

    HAS_PIL = True
except ImportError:
    HAS_PIL = False


def hex_to_rgb(hex_color: str) -> Tuple[int, int, int]:
    h = hex_color.lstrip("#")
    if len(h) != 6:
        return (245, 241, 232)
    return int(h[0:2], 16), int(h[2:4], 16), int(h[4:6], 16)


def _has_devanagari(text: str) -> bool:
    return any("\u0900" <= ch <= "\u097f" for ch in text)


def _find_studio_font(*rel_candidates: str) -> Optional[Path]:
    """Locate a bundled font across installed AntiGem plugin/extension directories without hardcoded home paths."""
    home = Path.home()
    roots = [
        Path(__file__).resolve().parent.parent,
        home / "extensions" / "2d-video-editing-studio",
        home / ".gemini" / "config" / "skills" / "2d-video-editing-studio",
        home / ".antigem" / "extensions" / "2d-video-editing-studio",
    ]
    for root in roots:
        for rel in rel_candidates:
            p = root / "fonts" / rel
            if p.exists():
                return p
            p2 = root / rel
            if p2.exists():
                return p2
    return None


def _resolve_pil_font(
    size: int,
    text: str = "",
    preferred: Optional[Path] = None,
    bold: bool = True,
) -> Any:
    if not HAS_PIL:
        return None
    candidates: List[Path] = []
    if _has_devanagari(text):
        for rel in ("hindi/Baloo2-ExtraBold.ttf", "hindi/Baloo2-Bold.ttf", "hindi/NotoSansDevanagari-VF.ttf"):
            found = _find_studio_font(rel)
            if found:
                candidates.append(found)
        candidates.append(Path("/System/Library/Fonts/Kohinoor.ttc"))
    else:
        if preferred and preferred.exists():
            candidates.append(preferred)
        rels = ("english/Montserrat-Bold.ttf", "english/Manrope-Bold.ttf") if bold else ("english/Manrope-Bold.ttf", "english/Montserrat-Bold.ttf")
        for rel in rels:
            found = _find_studio_font(rel)
            if found:
                candidates.append(found)
    for fp in candidates:
        if fp.exists():
            try:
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
) -> Tuple[int, int]:
    """Complete Pillow-rendered documentary cutout card with crisp Devanagari/Latin typography & soft padded shadow."""
    pad = 38  # Generous padding so 13px ambient blur fades cleanly to exact 0.0 alpha before borders
    total_w = card_w + pad * 2
    total_h = card_h + pad * 2

    bg_rgb = hex_to_rgb(card_bg_hex)
    ac_rgb = hex_to_rgb(accent_hex)
    hl_rgb = hex_to_rgb(highlight_hex)

    canvas = Image.new("RGBA", (total_w, total_h), (0, 0, 0, 0))
    sh_ambient = Image.new("RGBA", (total_w, total_h), (0, 0, 0, 0))
    d_amb = ImageDraw.Draw(sh_ambient)
    radius = 12 if design == "metric_badge" else (5 if design == "polaroid_pin" else 7)
    d_amb.rounded_rectangle(
        [pad + 4, pad + 8, pad + card_w - 1 + 4, pad + card_h - 1 + 8],
        radius=radius,
        fill=(14, 16, 22, 92),
    )
    sh_ambient = sh_ambient.filter(ImageFilter.GaussianBlur(radius=12))

    sh_contact = Image.new("RGBA", (total_w, total_h), (0, 0, 0, 0))
    d_cnt = ImageDraw.Draw(sh_contact)
    d_cnt.rounded_rectangle(
        [pad + 2, pad + 3, pad + card_w - 1 + 2, pad + card_h - 1 + 3],
        radius=radius,
        fill=(10, 12, 18, 120),
    )
    sh_contact = sh_contact.filter(ImageFilter.GaussianBlur(radius=3))

    canvas = Image.alpha_composite(canvas, sh_ambient)
    canvas = Image.alpha_composite(canvas, sh_contact)

    card = Image.new("RGBA", (total_w, total_h), (0, 0, 0, 0))
    dc = ImageDraw.Draw(card)
    x0, y0, x1, y1 = pad, pad, pad + card_w - 1, pad + card_h - 1
    scale = card_w / 380.0

    if design == "metric_badge":
        dc.rounded_rectangle([x0 - 3, y0 - 3, x1 + 3, y1 + 3], radius=15, fill=(248, 250, 252, 238))
        dc.rounded_rectangle([x0, y0, x1, y1], radius=12, fill=(18, 22, 31, 248), outline=(255, 255, 255, 48), width=1)
        dc.rounded_rectangle([x0, y0, x0 + max(7, int(9 * scale)), y1], radius=4, fill=(*ac_rgb, 255))
        dc.line([x0 + int(18 * scale), y0 + int(12 * scale), x1 - int(18 * scale), y0 + int(12 * scale)], fill=(*hl_rgb, 110), width=2)
        dc.ellipse([x1 - int(22 * scale), y0 + int(7 * scale), x1 - int(14 * scale), y0 + int(15 * scale)], fill=(*hl_rgb, 220))
        ink_rgb = (248, 250, 252)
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
) -> Tuple[int, int]:
    """
    Synthesize a crisp, professional documentary cutout evidence card PNG (or isolated asset PNG).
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
}

NICHE_GRADE_DELTAS: Dict[str, Tuple[float, float]] = {
    "crime": (0.03, -0.04),
    "geopolitics": (0.02, -0.02),
    "history": (0.01, -0.03),
    "finance": (0.02, 0.02),
    "biography": (0.00, 0.02),
    "tech_science": (0.02, 0.04),
    "business": (0.01, 0.01),
}


def build_style_grade_filter(
    visual_style: str = "cinematic_2d",
    niche: str = "finance",
    pacing_energy: str = "steady_build",
) -> str:
    """Style-matched filmic color grade, split-tone balance, crispness & subtle lens vignette."""
    prof = STYLE_GRADE_PROFILES.get(visual_style, STYLE_GRADE_PROFILES["cinematic_2d"])
    dc, ds = NICHE_GRADE_DELTAS.get(niche, (0.0, 0.0))
    if pacing_energy in ("high_hook", "climax_surge"):
        dc += 0.02
    elif pacing_energy == "breathing_hold":
        ds -= 0.03

    contrast = round(max(0.92, min(1.24, prof["contrast"] + dc)), 3)
    saturation = round(max(0.70, min(1.22, prof["saturation"] + ds)), 3)
    brightness = round(prof["brightness"], 3)
    gamma = round(prof["gamma"], 3)
    return (
        f"eq=contrast={contrast}:saturation={saturation}:brightness={brightness}:gamma={gamma},"
        f"colorbalance={prof['balance']},"
        f"unsharp={prof['unsharp']},"
        f"vignette=angle={prof['vignette']:.2f}:mode=forward:eval=init"
    )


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

    if width > height and visual_style in ("cinematic_2d", "noir_dossier") and (
        is_intro or pacing_energy in ("high_hook", "climax_surge")
    ):
        bar_h = max(12, int(round(height * 0.052)))
        chain.append(f"drawbox=x=0:y=0:w={width}:h={bar_h}:color=#07090D@0.92:t=fill")
        chain.append(f"drawbox=x=0:y={height - bar_h}:w={width}:h={bar_h}:color=#07090D@0.92:t=fill")

    if transition_out == "fade_out_0.50s":
        chain.append(f"fade=t=out:st={max(0.0, duration_sec - 0.50):.3f}:d=0.50:color=#0B0E14")

    return ",".join(chain)


def build_smooth_vzoom_filter(
    profile: str,
    width: int,
    height: int,
    fps: int,
    duration_sec: float,
    oversample: float = 2.8,
    visual_style: str = "cinematic_2d",
    niche: str = "finance",
    pacing_energy: str = "steady_build",
) -> str:
    """Sub-pixel supersampled Smooth V-Zoom / 2.5D Ken Burns with normalized [0..1] quintic smootherstep curves."""
    frames = max(12, int(round(duration_sec * fps)))
    denom = max(1, frames - 1)
    # High lanczos oversampling minimizes zoompan integer pixel snapping (<0.36px at 1080p)
    eff_over = min(oversample, max(1.45, 4800.0 / max(1, width)))
    up_w = int(round(width * eff_over / 2.0) * 2)
    up_h = int(round(height * eff_over / 2.0) * 2)

    p_norm = f"min(max((on-1)/{denom},0),1)"
    if pacing_energy in ("high_hook", "climax_surge"):
        ease = f"(1-pow(1-{p_norm},2.5))"
        travel_boost = 0.025
    elif pacing_energy == "breathing_hold":
        # Quintic smootherstep (zero velocity & zero acceleration at endpoints)
        ease = f"(pow({p_norm},3)*({p_norm}*({p_norm}*6-15)+10))"
        travel_boost = -0.015
    else:
        # Smooth quintic ease for silky documentary camera travel across transitions
        ease = f"(pow({p_norm},3)*({p_norm}*({p_norm}*6-15)+10))"
        travel_boost = 0.0

    z_travel = round(0.11 + travel_boost, 3)

    if profile == "vzoom_out_reveal":
        z_start = round(1.12 + max(0.0, travel_boost), 3)
        z_expr, x_expr, y_expr = f"{z_start}-{z_travel}*{ease}", "iw/2-(iw/zoom/2)", "ih/2-(ih/zoom/2)"
    elif profile == "parallax_pan_lr":
        z_expr, x_expr, y_expr = "1.10", f"(iw-iw/zoom)*(0.12+0.76*{ease})", "(ih-ih/zoom)/2"
    elif profile == "parallax_pan_rl":
        z_expr, x_expr, y_expr = "1.10", f"(iw-iw/zoom)*(0.88-0.76*{ease})", "(ih-ih/zoom)/2"
    elif profile == "diagonal_drift_ne":
        z_expr = "1.11"
        x_expr = f"(iw-iw/zoom)*(0.14+0.72*{ease})"
        y_expr = f"(ih-ih/zoom)*(0.78-0.58*{ease})"
    elif profile == "whip_settle_push":
        z_expr = f"1.13-0.09*(1-pow(1-{p_norm},3.2))"
        x_expr = f"(iw-iw/zoom)*(0.16+0.34*(1-pow(1-{p_norm},3.2)))"
        y_expr = "(ih-ih/zoom)/2"
    elif profile == "tilt_up_monument":
        z_expr, x_expr, y_expr = f"1.07+0.05*{ease}", "iw/2-(iw/zoom/2)", f"(ih-ih/zoom)*(0.82-0.58*{ease})"
    elif profile == "tilt_down_desk":
        z_expr, x_expr, y_expr = f"1.06+0.07*{ease}", "iw/2-(iw/zoom/2)", f"(ih-ih/zoom)*(0.18+0.60*{ease})"
    elif profile == "subbeat_punch_zoom":
        half1 = max(6, int(round(denom * 0.48)))
        mid = max(6, int(round(denom * 0.52)))
        z_expr = (
            f"1.00+0.06*0.5*(1-cos(PI*min(max((on-1)/{half1},0),1)))"
            f"+0.07*0.5*(1-cos(PI*max(0,min((on-1-{mid})/{half1},1))))"
        )
        x_expr, y_expr = "iw/2-(iw/zoom/2)", "ih/2-(ih/zoom/2)"
    elif profile == "micro_breathe_hold":
        z_expr, x_expr, y_expr = f"1.025+0.020*sin(PI*{p_norm})", "iw/2-(iw/zoom/2)", "ih/2-(ih/zoom/2)"
    else:
        z_expr, x_expr, y_expr = f"1.00+{z_travel}*{ease}", "iw/2-(iw/zoom/2)", "ih/2-(ih/zoom/2)"

    grade_vf = build_style_grade_filter(visual_style=visual_style, niche=niche, pacing_energy=pacing_energy)
    return (
        f"scale={up_w}:{up_h}:force_original_aspect_ratio=increase:flags=lanczos+accurate_rnd,"
        f"crop={up_w}:{up_h},"
        f"zoompan=z='{z_expr}':x='{x_expr}':y='{y_expr}':d={frames}:s={width}x{height}:fps={fps},"
        f"trim=0:{duration_sec:.3f},setpts=PTS-STARTPTS,"
        f"{grade_vf},setsar=1,settb=1/90000,fps={fps},format=yuv420p"
    )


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
) -> str:
    """Silky optical 24->30fps frame-blending + tick-free supersampled video push + style film grade."""
    grade_vf = build_style_grade_filter(visual_style=visual_style, niche=niche, pacing_energy=pacing_energy)
    frames = max(12, int(round(duration_sec * fps)))
    denom = max(1, frames - 1)

    # Keep live commercial & documentary video clips crisp near 1.0x real-time speed; never stretch into slow-motion
    pre_time = ""
    padded_tail = False
    if source_duration_sec and source_duration_sec > 0.4 and source_duration_sec < duration_sec:
        ratio = duration_sec / source_duration_sec
        if ratio <= 1.12:
            pre_time = f"setpts=PTS*{ratio:.4f},"
        else:
            pre_time = "setpts=PTS*1.08,"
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
        or motion_profile == "natural_video_micro_push"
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

    font_arg = f"fontfile='{font_path}':" if (font_path and font_path.exists()) else ""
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
    Generate varied 2.5D cutout evidence PNG (or isolated asset PNG) with complete Pillow
    typography & smooth slow slide-up / fade-in documentary entrance (zero abrupt snaps).
    """
    scale = min(width / 1920.0, height / 1080.0)
    card_w = max(290, int(round(390 * scale)))
    card_h = max(124, int(round((166 if cutout.get("excerpt") else 124) * scale)))
    design = cutout.get("design", "newspaper_strip")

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
    )

    margin = int(round(44 * scale))
    target_x = width - total_w - margin
    caption_lift = int(round(138 * (height / 1080.0))) if cutout.get("captions_enabled") else 0
    target_y = (
        margin
        if cutout.get("position", "top_right") == "top_right"
        else max(margin, height - total_h - margin - int(round(20 * scale)) - caption_lift)
    )

    anim_choice = (cutout_anim if cutout_anim and cutout_anim != "auto" else cutout.get("anim", "slide_fade_up")).lower()
    enter_st = 0.22
    exit_end = max(enter_st + 1.4, clip_duration - 0.18)
    fade_in_d = 0.58 if anim_choice == "fade_in" else 0.48
    fade_out_d = 0.42
    rise_px = max(24, int(round(56 * scale)))

    if anim_choice == "fade_in":
        x_expr = str(target_x)
        y_expr = str(target_y)
    else:  # slide_fade_up / slide_up_slow: silky 0.72s slow upward glide + subtle calm breathe
        glide_dur = 0.78 if anim_choice == "slide_up_slow" else 0.68
        p_rem = f"min(max(1-(t-{enter_st:.2f})/{glide_dur:.2f},0),1)"
        x_expr = str(target_x)
        y_expr = f"{target_y}+{rise_px}*pow({p_rem},3)+2*sin(1.4*max(0,t-{enter_st + glide_dur:.2f}))"

    card_filters = [
        "format=rgba",
        f"fade=t=in:st={enter_st:.2f}:d={fade_in_d:.2f}:alpha=1",
        f"fade=t=out:st={max(enter_st + fade_in_d, exit_end - fade_out_d):.2f}:d={fade_out_d:.2f}:alpha=1",
    ]

    return {
        "beat_index": beat_index,
        "type": cutout.get("type", "document_excerpt"),
        "design": design,
        "anim": anim_choice,
        "png_path": str(png_path),
        "dimensions": [total_w, total_h],
        "target_xy": [target_x, target_y],
        "enter_sec": enter_st,
        "exit_sec": round(exit_end, 3),
        "card_filter": ",".join(card_filters),
        "overlay_filter": f"overlay=x='{x_expr}':y='{y_expr}':enable='between(t,{enter_st:.2f},{exit_end:.2f})':shortest=1",
    }


def create_contoured_transparent_logo(
    src_path: Path,
    out_png: Path,
    bg_threshold: int = 236,
    halo_radius: float = 2.0,
) -> Path:
    """
    Remove outer solid white box background via edge floodfill (preserving interior white badge details)
    and apply a subtle dark ambient drop halo so brand logos read cleanly over both bright skies and dark scenes.
    """
    if not HAS_PIL:
        raise RuntimeError("Pillow is required for contoured transparent logo extraction.")
    from collections import deque

    img = Image.open(src_path).convert("RGBA")
    w, h = img.size
    px = img.load()
    visited = bytearray(w * h)
    q: deque[Tuple[int, int]] = deque()

    def is_bg(r: int, g: int, b: int, a: int) -> bool:
        return a < 16 or (r >= bg_threshold and g >= bg_threshold and b >= bg_threshold and max(r, g, b) - min(r, g, b) < 22)

    for x in range(w):
        q.append((x, 0))
        q.append((x, h - 1))
    for y in range(h):
        q.append((0, y))
        q.append((w - 1, y))

    while q:
        cx, cy = q.popleft()
        if cx < 0 or cx >= w or cy < 0 or cy >= h:
            continue
        idx = cy * w + cx
        if visited[idx]:
            continue
        visited[idx] = 1
        r, g, b, a = px[cx, cy]
        if is_bg(r, g, b, a):
            px[cx, cy] = (0, 0, 0, 0)
            q.append((cx + 1, cy))
            q.append((cx - 1, cy))
            q.append((cx, cy + 1))
            q.append((cx, cy - 1))

    bbox = img.getbbox()
    if bbox:
        pad = 12
        img = img.crop((max(0, bbox[0] - pad), max(0, bbox[1] - pad), min(w, bbox[2] + pad), min(h, bbox[3] + pad)))

    alpha = img.split()[3]
    halo = alpha.filter(ImageFilter.GaussianBlur(radius=halo_radius))
    shadow = Image.new("RGBA", img.size, (5, 10, 22, 0))
    shadow.putalpha(halo.point(lambda p: min(170, int(p * 0.72))))
    out = Image.alpha_composite(shadow, img)
    out_png.parent.mkdir(parents=True, exist_ok=True)
    out.save(out_png)
    return out_png
