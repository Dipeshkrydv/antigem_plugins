# -*- coding: utf-8 -*-
"""collage.py: the paper-collage toolkit behind the Vox (documentary) and sticker styles.

What the reference videos do that a plain "image in a frame" can't:
  * HALFTONE cut-outs: black-and-white dot-screen prints with ONE spot colour (the Vox signature)
  * torn / hand-cut paper edges with a white fibre rim, soft contact shadows, ground shadows
  * giant numerals or words BEHIND the cut-outs (depth), solid colour blocks, circles, glitch pixels
  * hand-drawn dashed arrows, thread loops and scribbles instead of vector lines
  * real surfaces: cream fibre paper, crumpled white paper, graph paper, kraft, green cutting mat,
    chalkboard -- with a vignette, never a flat fill
  * small UI badges, ransom-note letters, wooden picture frames, textured bar charts
Everything here returns RGBA sprites (or draws onto the RGB canvas) and is deterministic: the same
inputs give the same pixels, so parallel render workers agree frame for frame.
"""
from __future__ import annotations

import math, zlib

import numpy as np
from PIL import Image, ImageDraw, ImageEnhance, ImageFilter

KINDS = (
    "paper", "archival_linen", "editorial_cream", "finance_slate", "finance_obsidian",
    "cinema_3d_dark", "cinema_3d_light",
    "vox_sky_white", "vox_sky_dark",
    "stickman_card",
    "blueprint", "cork",
    "notebook", "crt_grid", "studio_glow", "gradient_card",
    "grid", "white", "crumple", "kraft", "mat", "chalk",
)
DARK_KINDS = (
    "finance_slate", "finance_obsidian", "cinema_3d_dark", "vox_sky_dark",
    "blueprint", "cork", "crt_grid", "studio_glow", "mat", "chalk", "dark", "night",
)

try:
    from . import kit
except (ImportError, ValueError):
    import kit


def rng_for(*key):
    return np.random.default_rng(zlib.crc32("|".join(str(k) for k in key).encode("utf-8")))


def noise(w, h, scale, rng, amp):
    """Smooth noise field (h x w), feature size ~scale px, standard deviation ~amp."""
    sw, sh = max(2, int(w / scale) + 2), max(2, int(h / scale) + 2)
    small = rng.normal(0, 1, (sh, sw)).astype(np.float32)
    big = np.asarray(Image.fromarray(small, mode="F").resize((w, h), Image.BICUBIC), dtype=np.float32)
    return big * amp


# ====================================================================== halftone
def halftone(im, cell=8, angle=45, mode="bw", ink=(22, 22, 24), spot=(245, 190, 50),
             paper=(250, 247, 238), contrast=1.3, auto=True):
    """Dot-screen print of an RGBA image (alpha is kept).
       mode  bw     black dots on paper-white            (classic newspaper cut-out)
             spot   dots in the spot colour on paper     (one-colour print)
             duo    black dots over a pale spot tint     (retro two-colour print)
             retro  the photo's own colours, dot-screened and punched up (sticker look)"""
    im = im.convert("RGBA")
    arr = np.asarray(im).astype(np.float32)
    rgb, alpha = arr[..., :3], arr[..., 3]
    gray = (rgb[..., 0] * 0.299 + rgb[..., 1] * 0.587 + rgb[..., 2] * 0.114) / 255.0
    solid = alpha > 128
    if auto and solid.sum() > 100:
        # auto-levels: stretch the subject to the full tonal range and centre its mean, so a dark night
        # photograph and a bright studio shot both print as readable dot screens
        lo, hi = np.percentile(gray[solid], (2, 98))
        if hi - lo > 0.05:
            gray = np.clip((gray - lo) / (hi - lo), 0, 1)
        m = float(np.clip(gray[solid].mean(), 0.06, 0.94))
        gray = gray ** float(np.clip(math.log(0.5) / math.log(m), 0.42, 1.9))
    gray = np.clip((gray - 0.5) * contrast + 0.5, 0, 1)
    g_img = Image.fromarray((gray * 255).astype(np.uint8)).filter(ImageFilter.GaussianBlur(cell * 0.35))
    gray = np.asarray(g_img).astype(np.float32) / 255.0          # dot size follows tone, not texture
    H, W = gray.shape
    yy, xx = np.mgrid[0:H, 0:W].astype(np.float32)
    th = math.radians(angle)
    c, s = math.cos(th), math.sin(th)
    u, v = xx * c + yy * s, -xx * s + yy * c
    du = u - (np.floor(u / cell) + 0.5) * cell
    dv = v - (np.floor(v / cell) + 0.5) * cell
    d = np.hypot(du, dv)
    r = cell * 0.74 * np.sqrt(np.clip(1 - gray, 0, 1))
    dot = np.clip((r - d) * 1.5 + 0.5, 0, 1)[..., None]
    P, K, SP = (np.array(x, np.float32) for x in (paper, ink, spot))
    if mode == "spot":
        out = P * (1 - dot) + SP * dot
    elif mode == "duo":
        light = P * 0.72 + SP * 0.28
        out = light * (1 - dot) + K * dot
    elif mode == "retro":
        boosted = np.asarray(ImageEnhance.Contrast(ImageEnhance.Color(
            Image.fromarray(np.clip(rgb, 0, 255).astype(np.uint8))).enhance(1.45)).enhance(1.18)).astype(np.float32)
        out = boosted * (1 - 0.58 * dot) + K * (0.12 * dot)
    else:
        out = P * (1 - dot) + K * dot
    res = np.dstack([np.clip(out, 0, 255), alpha]).astype(np.uint8)
    return Image.fromarray(res, "RGBA")


def print_texture(im, seed=1, speck=0.035, mottle=0.10):
    """Letterpress / screen-print feel for flat text sprites: ink pinholes + uneven coverage."""
    rng = rng_for("print", seed, im.size)
    a = np.asarray(im.getchannel("A")).astype(np.float32)
    m = 1.0 - mottle * (0.5 + 0.5 * noise(im.width, im.height, 9, rng, 1.0))
    holes = rng.random(a.shape) < speck
    a = a * m * np.where(holes, 0.45, 1.0)
    out = im.copy()
    out.putalpha(Image.fromarray(np.clip(a, 0, 255).astype(np.uint8)))
    return out


# ====================================================================== torn paper & frames
def torn_mask(w, h, rough, seed=1):
    """L mask (w x h) of a rectangle whose four edges are hand-torn (random walk inward)."""
    rng = rng_for("torn", seed, w, h)
    S2 = 2
    pts = []

    def walk(n, inset_max):
        off, out = rough * 0.5, []
        for _ in range(n):
            off = float(np.clip(off + rng.normal(0, rough * 0.30), 0, inset_max))
            out.append(off)
        return out

    step = 7
    nx, ny = max(4, w // step), max(4, h // step)
    top, bot = walk(nx, rough * 1.7), walk(nx, rough * 1.7)
    lef, rig = walk(ny, rough * 1.7), walk(ny, rough * 1.7)
    for i in range(nx):
        pts.append((w * i / (nx - 1), top[i]))
    for i in range(ny):
        pts.append((w - rig[i], h * i / (ny - 1)))
    for i in range(nx):
        pts.append((w * (nx - 1 - i) / (nx - 1), h - bot[nx - 1 - i]))
    for i in range(ny):
        pts.append((lef[ny - 1 - i], h * (ny - 1 - i) / (ny - 1)))
    m = Image.new("L", (w * S2, h * S2), 0)
    ImageDraw.Draw(m).polygon([(x * S2, y * S2) for x, y in pts], fill=255)
    return m.resize((w, h), Image.LANCZOS)


def frame_torn(im, S, rough=None, seed=1, tilt=0.0, rim=(251, 248, 240), shadow_a=0.14):
    """Torn-paper print: image with irregular edges on a slightly larger white fibre sheet, soft natural shadow."""
    im = im.convert("RGBA")
    w, h = im.size
    r = rough or max(3.0, 0.011 * max(w, h))
    m = int(r * 1.9) + 3
    cw, ch = w + 2 * m, h + 2 * m
    paper = Image.new("RGBA", (cw, ch), rim + (255,))
    paper.putalpha(torn_mask(cw, ch, r * 1.2, seed))
    inner = Image.new("L", (cw, ch), 0)
    inner.paste(torn_mask(w, h, r * 0.9, seed + 7), (m, m))
    layer = Image.new("RGBA", (cw, ch), (0, 0, 0, 0))
    layer.paste(im, (m, m))
    a = np.minimum(np.asarray(layer.getchannel("A")), np.asarray(inner))
    layer.putalpha(Image.fromarray(a))
    paper.alpha_composite(layer)
    if tilt:
        paper = paper.rotate(tilt, expand=True, resample=Image.BICUBIC)
    return kit.shadow(paper, blur=int(14 * S), dy=int(6 * S), alpha=shadow_a)


def frame_flat(im, S, color=(255, 255, 255), outline=True):
    """Flat illustration with crisp clean contour outline and subtle, professional natural shadow."""
    im = im.convert("RGBA")
    if outline and (np.asarray(im.getchannel("A")) < 255).any():
        px = max(2, int(round(0.020 * max(im.size))))
        pad = px + 2
        base = Image.new("RGBA", (im.width + pad * 2, im.height + pad * 2), (0, 0, 0, 0))
        base.paste(im, (pad, pad))
        edge = kit.dilate_alpha(base.getchannel("A"), px)
        out = Image.new("RGBA", base.size, color + (0,))
        out.putalpha(edge)
        out.alpha_composite(base)
        return kit.shadow(out, blur=int(12 * S), dy=int(5 * S), alpha=0.12)
    return kit.shadow(im, blur=int(12 * S), dy=int(5 * S), alpha=0.10)


def add_ground(im, k=0.06):
    """Floor oval shadows completely removed in v3.
    Contour drop shadows are applied directly to the asset silhouette instead."""
    return im


def ground_contact_shadow(w, h, alpha=0.38, color=(24, 19, 14)):
    """Photorealistic two-tier elliptical contact shadow (tight dark core + wide warm
    feathered ambient falloff, fully padded so alpha reaches 0 before every edge).
    Designed to ground vehicles, monuments, and signpoles on 3D diorama stages."""
    w_i, h_i = max(8, int(round(w))), max(4, int(round(h)))
    a_max = float(kit.clamp(alpha, 0.0, 1.0))
    blur_r = max(1.2, min(w_i, h_i) * 0.14)
    pad_x = int(math.ceil(blur_r * 3.5 + w_i * 0.28)) + 8
    pad_y = int(math.ceil(blur_r * 3.5 + h_i * 0.65)) + 8
    W, H = w_i + pad_x * 2, h_i + pad_y * 2

    yy, xx = np.mgrid[0:H, 0:W].astype(np.float32)
    cx, cy = W * 0.5, H * 0.5

    # Wide warm feathered ambient footprint
    r_amb = np.hypot((xx - cx) / max(1.0, w_i * 0.52), (yy - cy) / max(1.0, h_i * 0.54))
    amb_env = np.clip(1.0 - r_amb / 1.42, 0.0, 1.0)
    amb = np.exp(-(r_amb * r_amb) * 1.85) * (amb_env * amb_env * (3.0 - 2.0 * amb_env)) * (a_max * 0.62)

    # Tight dark physical contact core directly under wheels / base
    r_core = np.hypot((xx - cx) / max(1.0, w_i * 0.30), (yy - cy) / max(1.0, h_i * 0.21))
    core_env = np.clip(1.0 - r_core / 1.32, 0.0, 1.0)
    core = np.exp(-(r_core * r_core) * 2.15) * (core_env * core_env * (3.0 - 2.0 * core_env)) * (a_max * 0.88)

    # Screen-combine tiers smoothly without banding
    a_f = 1.0 - (1.0 - np.clip(amb, 0.0, 1.0)) * (1.0 - np.clip(core, 0.0, 1.0))

    # Belt-and-braces zero-clipping border feather
    edge = max(4, min(pad_x, pad_y) // 2)
    ramp_x = np.minimum(np.arange(W, dtype=np.float32), np.arange(W, dtype=np.float32)[::-1])[None, :]
    ramp_y = np.minimum(np.arange(H, dtype=np.float32), np.arange(H, dtype=np.float32)[::-1])[:, None]
    a_f *= np.clip(np.minimum(ramp_x, ramp_y) / float(edge), 0.0, 1.0)

    # Subtle color shift: slightly deeper cool-charcoal in tight contact core, warm umber in ambient rim
    base_col = np.array(color[:3], dtype=np.float32)
    core_col = np.clip(base_col * 0.68, 0.0, 255.0)
    amb_col = np.clip(base_col + np.array((10.0, 7.0, 4.0), dtype=np.float32), 0.0, 255.0)
    core_w = np.clip(core / np.maximum(a_f, 1e-5), 0.0, 1.0)[..., None]
    rgb = amb_col * (1.0 - core_w) + core_col * core_w

    a_im = Image.fromarray(np.clip(a_f * 255.0, 0.0, 255.0).astype(np.uint8), "L")
    a_im = a_im.filter(ImageFilter.GaussianBlur(blur_r))
    # Ensure exact 0 on outermost pixel border after Gaussian polish
    a_arr = np.asarray(a_im, dtype=np.uint8).copy()
    a_arr[0, :] = 0
    a_arr[-1, :] = 0
    a_arr[:, 0] = 0
    a_arr[:, -1] = 0

    out = Image.fromarray(np.clip(rgb, 0.0, 255.0).astype(np.uint8), "RGB").convert("RGBA")
    out.putalpha(Image.fromarray(a_arr, "L"))
    return out


def frame_cutout(im, S, border=0.015, ground=False, color=(255, 255, 255), tilt=0.0, shadow_a=0.12):
    """Scissor-cut sticker: crisp white contour border + subtle, professional natural shadow."""
    px = max(3, int(border * max(im.size)))
    pad = px + 4
    base = Image.new("RGBA", (im.width + 2 * pad, im.height + 2 * pad), (0, 0, 0, 0))
    base.paste(im, (pad, pad))
    edge = kit.dilate_alpha(base.getchannel("A"), px)
    out = Image.new("RGBA", base.size, color + (0,))
    out.putalpha(edge)
    out.alpha_composite(base)
    if tilt:
        out = out.rotate(tilt, expand=True, resample=Image.BICUBIC)
    return kit.shadow(out, blur=int(14 * S), dy=int(6 * S), alpha=shadow_a)


def frame_gilt(img, S):
    """Wooden picture frame with a gold lip (the Einstein portrait)."""
    img = img.convert("RGBA")
    b = max(10, int(max(img.size) * 0.058))
    W, H = img.width + 2 * b, img.height + 2 * b
    fr = Image.new("RGBA", (W, H), (96, 62, 30, 255))
    g = ImageDraw.Draw(fr)
    for i, c in enumerate(((132, 90, 46), (110, 72, 36), (84, 54, 26))):
        g.rectangle([i * b // 6, i * b // 6, W - 1 - i * b // 6, H - 1 - i * b // 6], outline=c, width=max(2, b // 7))
    g.rectangle([b - 5, b - 5, W - b + 4, H - b + 4], outline=(198, 158, 78), width=max(2, b // 9))
    fr.paste(img, (b, b))
    inner = Image.new("RGBA", (W, H), (0, 0, 0, 0))
    ImageDraw.Draw(inner).rectangle([b, b, W - b, H - b], outline=(0, 0, 0, 90), width=4)
    fr.alpha_composite(inner.filter(ImageFilter.GaussianBlur(3)))
    return kit.shadow(fr, blur=int(16 * S), dy=int(12 * S), alpha=0.55)


def archival_bw(im, contrast=1.22, warm_paper=(246, 241, 232), grain=1.8, selective_hue=None):
    """Crisp silver-gelatin documentary monochrome with +8 warm archival tone.
    If selective_hue=(h_lo, h_hi, sat_min) is given (degrees 0-360, sat 0-1), keeps
    matching pixels in vivid full color while the rest stays archival silver-gelatin."""
    im = im.convert("RGBA")
    arr = np.asarray(im, dtype=np.float32)
    rgb, alpha = arr[..., :3], arr[..., 3]
    H, W = alpha.shape

    gray = (rgb[..., 0] * 0.299 + rgb[..., 1] * 0.587 + rgb[..., 2] * 0.114) / 255.0
    g = np.clip((gray - 0.5) * float(contrast) + 0.5, 0.0, 1.0)
    # Gentle silver-gelatin S-curve for rich shadows and clean highlight roll-off
    g = np.clip(g * g * (3.0 - 2.0 * g) * 0.30 + g * 0.70, 0.0, 1.0)

    shadow_ink = np.array((18.0, 16.0, 15.0), dtype=np.float32)
    paper_hi = np.array(warm_paper[:3], dtype=np.float32)
    mono = shadow_ink * (1.0 - g[..., None]) + paper_hi * g[..., None]
    # +8 warm archival split tone across midtones
    mid = np.sin(np.pi * g)[..., None]
    mono = mono + mid * np.array((8.0, 4.0, -4.0), dtype=np.float32)

    if grain and float(grain) > 0.0:
        rng = rng_for("archival_bw", W, H, round(float(contrast), 3), round(float(grain), 3))
        mono = mono + rng.normal(0.0, float(grain), (H, W, 1)).astype(np.float32)

    out = mono
    if selective_hue is not None:
        h_lo, h_hi, sat_min = float(selective_hue[0]) % 360.0, float(selective_hue[1]) % 360.0, float(selective_hue[2])
        rn, gn, bn = rgb[..., 0] / 255.0, rgb[..., 1] / 255.0, rgb[..., 2] / 255.0
        cmax = np.maximum(np.maximum(rn, gn), bn)
        cmin = np.minimum(np.minimum(rn, gn), bn)
        delta = cmax - cmin
        sat = np.where(cmax > 1e-6, delta / np.maximum(cmax, 1e-6), 0.0)

        hue = np.zeros_like(cmax)
        nz = delta > 1e-6
        m_r = nz & (cmax == rn)
        m_g = nz & (cmax == gn) & (~m_r)
        m_b = nz & (~m_r) & (~m_g)
        hue[m_r] = (60.0 * (((gn[m_r] - bn[m_r]) / delta[m_r]) % 6.0))
        hue[m_g] = (60.0 * (((bn[m_g] - rn[m_g]) / delta[m_g]) + 2.0))
        hue[m_b] = (60.0 * (((rn[m_b] - gn[m_b]) / delta[m_b]) + 4.0))
        hue = hue % 360.0

        # Circular angular distance outside [h_lo, h_hi] for soft anti-aliased transition
        if h_lo <= h_hi:
            in_hue = (hue >= h_lo) & (hue <= h_hi)
            dist_lo = np.minimum((h_lo - hue) % 360.0, (hue - h_lo) % 360.0)
            dist_hi = np.minimum((h_hi - hue) % 360.0, (hue - h_hi) % 360.0)
            hue_dist = np.where(in_hue, 0.0, np.minimum(dist_lo, dist_hi))
        else:
            in_hue = (hue >= h_lo) | (hue <= h_hi)
            dist_lo = np.minimum((h_lo - hue) % 360.0, (hue - h_lo) % 360.0)
            dist_hi = np.minimum((h_hi - hue) % 360.0, (hue - h_hi) % 360.0)
            hue_dist = np.where(in_hue, 0.0, np.minimum(dist_lo, dist_hi))

        hue_w = np.clip(1.0 - hue_dist / 10.0, 0.0, 1.0)
        sat_w = np.clip((sat - (sat_min - 0.06)) / 0.12, 0.0, 1.0)
        sel_mask = (hue_w * sat_w)[..., None]

        # Punch up vivid color slightly so selective hues pop cleanly off the silver-gelatin plate
        luma3 = (gray * 255.0)[..., None]
        vivid = np.clip(luma3 + (rgb - luma3) * 1.18, 0.0, 255.0)
        out = mono * (1.0 - sel_mask) + vivid * sel_mask

    res = np.dstack([np.clip(out, 0, 255), alpha]).astype(np.uint8)
    return Image.fromarray(res, "RGBA")


def frame_vox_cutout(im, S, rim_px=None, offset_color=(200, 57, 56), offset=(5, 6), tilt=0.0, shadow_a=0.22):
    """Signature 3-layer compound Vox cutout:
    1) smooth EDT circular warm-white (#FFFEFB) scissor-cut contour,
    2) down-right offset solid accent/crimson backing silhouette,
    3) 2-tier warm kit.shadow()."""
    im = im.convert("RGBA")
    w, h = im.size
    px = int(rim_px) if rim_px is not None else max(6, int(0.011 * max(w, h)))
    dx = int(round(offset[0] * S))
    dy = int(round(offset[1] * S))
    pad = px + max(abs(dx), abs(dy)) + 8

    cw, ch = w + pad * 2, h + pad * 2
    base = Image.new("RGBA", (cw, ch), (0, 0, 0, 0))
    base.paste(im, (pad, pad))

    edge = kit.dilate_alpha(base.getchannel("A"), px)

    # Layer 1: down-right offset solid accent backing silhouette
    out = Image.new("RGBA", (cw, ch), (0, 0, 0, 0))
    back = Image.new("RGBA", (cw, ch), tuple(offset_color[:3]) + (0,))
    back.putalpha(edge)
    out.alpha_composite(back, (dx, dy))

    # Layer 2: warm-white #FFFEFB scissor-cut contour
    rim = Image.new("RGBA", (cw, ch), (255, 254, 251, 0))
    rim.putalpha(edge)
    out.alpha_composite(rim, (0, 0))

    # Layer 3: foreground subject
    out.alpha_composite(base, (0, 0))

    if tilt:
        out = out.rotate(tilt, expand=True, resample=Image.BICUBIC)
    return kit.shadow(out, blur=int(16 * S), dy=int(7 * S), alpha=shadow_a)


def frame_archival_photo(im, S, tilt=0.0, tape_color=(190, 69, 65), seed=1):
    """Thin crisp off-white gallery print border (#F8F5EE) + optional angled translucent
    corner washi tape tab + warm drop shadow."""
    im = im.convert("RGBA")
    b = max(5, int(round(7 * S)))
    cw, ch = im.width + 2 * b, im.height + 2 * b
    card = Image.new("RGBA", (cw, ch), (248, 245, 238, 255))
    card.alpha_composite(im, (b, b))
    ImageDraw.Draw(card).rectangle([0, 0, cw - 1, ch - 1], outline=(224, 218, 206, 255), width=max(1, int(round(S))))

    if tape_color is not None:
        rng = rng_for("archival_tape", seed, cw, ch)
        tw = max(40, int(round(min(cw, ch) * 0.30)))
        th = max(14, int(round(max(16 * S, tw * 0.24))))
        tape_rgb = np.ones((th, tw, 3), dtype=np.float32) * np.array(tape_color[:3], dtype=np.float32)
        fiber = np.asarray(
            Image.fromarray(rng.normal(0, 1, (max(2, th // 2), max(2, tw // 28))).astype(np.float32), mode="F")
            .resize((tw, th), Image.BICUBIC),
            dtype=np.float32,
        )
        tape_rgb = np.clip(tape_rgb + fiber[..., None] * 6.0 + noise(tw, th, 2.0, rng, 2.5)[..., None], 0, 255)
        m = np.full((th, tw), 188.0, dtype=np.float32)
        jag = max(2, int(th * 0.20))
        for y in range(th):
            dl = int(abs(rng.normal(0, jag * 0.55)) + 1)
            dr = int(abs(rng.normal(0, jag * 0.55)) + 1)
            m[y, :min(tw // 3, dl)] = 0.0
            m[y, max(tw * 2 // 3, tw - dr):] = 0.0
        tape_im = Image.fromarray(np.dstack([tape_rgb, m]).astype(np.uint8), "RGBA")
        ang = -38.0 if (int(seed) % 2 == 1) else 38.0
        tape_im = tape_im.rotate(ang, expand=True, resample=Image.BICUBIC)

        pad_t = max(8, tape_im.height // 3)
        pad_x = max(8, tape_im.width // 3)
        big = Image.new("RGBA", (cw + pad_x * 2, ch + pad_t * 2), (0, 0, 0, 0))
        big.alpha_composite(card, (pad_x, pad_t))
        if int(seed) % 2 == 1:
            tx = pad_x - tape_im.width // 3 + int(6 * S)
            ty = pad_t - tape_im.height // 3 + int(4 * S)
        else:
            tx = pad_x + cw - int(tape_im.width * 2 / 3) - int(6 * S)
            ty = pad_t - tape_im.height // 3 + int(4 * S)
        big.alpha_composite(tape_im, (max(0, tx), max(0, ty)))
        card = kit.trim(big)

    if tilt:
        card = card.rotate(tilt, expand=True, resample=Image.BICUBIC)
    return kit.shadow(card, blur=int(14 * S), dy=int(6 * S), alpha=0.20)


def feather_to_paper(im, W, H, side="left", start=0.16, end=0.56):
    """Returns RGBA image sized (W, H) with a smooth cosine alpha ramp dissolving `side`
    ('left'/'right'/'top'/'bottom') smoothly to transparent so a scene blends seamlessly
    into archival paper negative space."""
    W, H = max(2, int(W)), max(2, int(H))
    im = im.convert("RGBA")
    if im.size != (W, H):
        # Aspect-preserving cover crop so scenes never stretch
        src_ar = im.width / max(1.0, float(im.height))
        dst_ar = W / max(1.0, float(H))
        if src_ar > dst_ar:
            nw = max(1, int(round(im.height * dst_ar)))
            x0 = (im.width - nw) // 2
            im = im.crop((x0, 0, x0 + nw, im.height))
        else:
            nh = max(1, int(round(im.width / dst_ar)))
            y0 = (im.height - nh) // 2
            im = im.crop((0, y0, im.width, y0 + nh))
        im = im.resize((W, H), Image.LANCZOS)

    side = str(side or "left").lower()
    if side == "right":
        u = np.linspace(1.0, 0.0, W, dtype=np.float32)[None, :]
    elif side == "top":
        u = np.linspace(0.0, 1.0, H, dtype=np.float32)[:, None]
    elif side == "bottom":
        u = np.linspace(1.0, 0.0, H, dtype=np.float32)[:, None]
    else:
        u = np.linspace(0.0, 1.0, W, dtype=np.float32)[None, :]

    span = max(1e-5, float(end) - float(start))
    t = np.clip((u - float(start)) / span, 0.0, 1.0)
    ramp = 0.5 - 0.5 * np.cos(np.pi * t)

    arr = np.asarray(im, dtype=np.float32).copy()
    arr[..., 3] = np.clip(arr[..., 3] * ramp, 0.0, 255.0)
    return Image.fromarray(arr.astype(np.uint8), "RGBA")


def contour_points(rgba_im, dilate_px=10, wobble=0.015, seed=1):
    """Extract an ordered closed outer silhouette polyline around any RGBA cutout.
    Uses cv2.findContours when OpenCV is available, or a clean vectorized NumPy polar
    ray-marching fallback, so render.py can trace an animated pen outline around any object."""
    im = rgba_im.convert("RGBA")
    w, h = im.size
    a_src = im.getchannel("A")
    if np.asarray(a_src).max() < 20:
        return []

    dpx = max(0, int(round(dilate_px)))
    pad = dpx + 8
    padded = Image.new("L", (w + pad * 2, h + pad * 2), 0)
    padded.paste(a_src, (pad, pad))
    if dpx > 0:
        dil = kit.dilate_alpha(padded, dpx)
    else:
        dil = padded
    mask = (np.asarray(dil) > 127).astype(np.uint8)
    if not mask.any():
        return []

    pts = []
    used_cv2 = False
    try:
        import cv2
        cnts, _ = cv2.findContours(mask, cv2.RETR_EXTERNAL, cv2.CHAIN_APPROX_NONE)
        if cnts:
            best = max(cnts, key=cv2.contourArea)
            if len(best) >= 3:
                perim = cv2.arcLength(best, True)
                approx = cv2.approxPolyDP(best, max(1.0, 0.0025 * perim), True)
                raw = [(float(p[0][0]) - pad, float(p[0][1]) - pad) for p in approx]
                if len(raw) >= 3:
                    raw.append(raw[0])
                    step = max(3.0, perim / 140.0)
                    pts = resample(raw, step=step)
                    used_cv2 = True
    except Exception:
        used_cv2 = False

    if not used_cv2 or len(pts) < 6:
        # Clean vectorized polar ray-marching fallback in pure NumPy
        ys, xs = np.nonzero(mask)
        cy, cx = float(ys.mean()), float(xs.mean())
        mh, mw = mask.shape
        max_r = float(math.hypot(mw, mh)) * 0.55
        n_ang = 128
        n_rad = max(64, int(max_r))
        thetas = np.linspace(0.0, 2.0 * math.pi, n_ang, endpoint=False, dtype=np.float32)
        radii = np.linspace(0.0, max_r, n_rad, dtype=np.float32)
        gx = np.clip(np.round(cx + np.outer(np.cos(thetas), radii)).astype(np.int32), 0, mw - 1)
        gy = np.clip(np.round(cy + np.outer(np.sin(thetas), radii)).astype(np.int32), 0, mh - 1)
        hits = mask[gy, gx] > 0
        # Find outermost True index along each ray
        rev_idx = np.argmax(hits[:, ::-1], axis=1)
        any_hit = hits.any(axis=1)
        outer_r = np.where(any_hit, radii[n_rad - 1 - rev_idx], float(min(w, h)) * 0.25)
        # Circular smoothing for clean organic silhouette
        k_rad = np.array([0.10, 0.20, 0.40, 0.20, 0.10], dtype=np.float32)
        ext = np.concatenate([outer_r[-2:], outer_r, outer_r[:2]])
        outer_r = np.convolve(ext, k_rad, mode="valid")
        pts = [
            (float(cx + r * math.cos(th) - pad), float(cy + r * math.sin(th) - pad))
            for r, th in zip(outer_r, thetas)
        ]

    if not pts:
        return []

    if wobble and float(wobble) > 0.0 and len(pts) >= 4:
        rng = rng_for("contour", seed, w, h, dpx)
        n = len(pts)
        raw_w = rng.normal(0.0, 1.0, n).astype(np.float32)
        ext_w = np.concatenate([raw_w[-3:], raw_w, raw_w[:3]])
        kern = np.ones(7, dtype=np.float32) / 7.0
        sm_w = np.convolve(ext_w, kern, mode="valid")[:n]
        amp = math.hypot(w, h) * 0.5 * float(wobble)
        wobbled = []
        for i in range(n):
            p_prev = pts[(i - 1) % n]
            p_next = pts[(i + 1) % n]
            tx, ty = p_next[0] - p_prev[0], p_next[1] - p_prev[1]
            tl = math.hypot(tx, ty) or 1.0
            nx, ny = -ty / tl, tx / tl
            wobbled.append((pts[i][0] + nx * float(sm_w[i]) * amp, pts[i][1] + ny * float(sm_w[i]) * amp))
        pts = wobbled

    if pts[0] != pts[-1]:
        pts.append(pts[0])
    return pts


# ====================================================================== surfaces
def _vignette(img, W, H, strength, tint=(1.0, 0.95, 0.88)):
    yy, xx = np.mgrid[0:H, 0:W].astype(np.float32)
    r = np.hypot((xx - W / 2) / (W / 2), (yy - H / 2) / (H / 2))
    v = (np.clip((r - 0.30) / 0.95, 0, 1) ** 1.8) * strength
    img *= (1 - v)[..., None]
    img *= 1 - (v * 1.1)[..., None] * (1 - np.array(tint, np.float32))
    return img


def _grid(img, W, H, step, alpha=0.16, major=5, line=(110, 100, 86), lw=1):
    for k, x in enumerate(range(0, W, step)):
        a = alpha * (1.9 if major and k % major == 0 else 1.0)
        img[:, x:x + lw] = img[:, x:x + lw] * (1 - a) + np.array(line, np.float32) * a
    for k, y in enumerate(range(0, H, step)):
        a = alpha * (1.9 if major and k % major == 0 else 1.0)
        img[y:y + lw, :] = img[y:y + lw, :] * (1 - a) + np.array(line, np.float32) * a
    return img


def derive_card_palette(im_or_path, prefer_dark=None):
    """Derive a rich, harmonized atmospheric card palette (card_in, card_out, ink, accent, tag_bg, tag_ink)
    directly from any scene image in the video so beat/collage cards ALWAYS match the video's world
    instead of using a generic snow-white default."""
    try:
        im = Image.open(im_or_path).convert("RGB") if isinstance(im_or_path, str) else im_or_path.convert("RGB")
    except Exception:
        return None
    small = im.resize((48, 27), Image.BILINEAR)
    arr = np.asarray(small, dtype=np.float32).reshape(-1, 3)
    lum = 0.299 * arr[:, 0] + 0.587 * arr[:, 1] + 0.114 * arr[:, 2]
    mean_lum = float(lum.mean())
    is_dark = bool(prefer_dark) if prefer_dark is not None else (mean_lum < 118.0)

    # Pick dominant atmospheric tint + rich accent from saturated pixels
    sat = arr.max(axis=1) - arr.min(axis=1)
    mean_rgb = arr.mean(axis=0)
    top_sat = arr[sat >= np.percentile(sat, 82)] if arr.shape[0] > 10 else arr
    acc_rgb = np.median(top_sat, axis=0) if top_sat.size else mean_rgb

    if is_dark:
        # Deep rich atmospheric canvas tinted by the scene's own hues (zero flat grey/snow)
        base = mean_rgb * 0.26 + np.array([14.0, 18.0, 26.0], np.float32) * 0.74
        card_in = tuple(int(np.clip(c, 18, 74)) for c in (base * 1.48 + acc_rgb * 0.14))
        card_out = tuple(int(np.clip(c, 8, 42)) for c in (base * 0.62))
        ink = (248, 244, 234)
        tag_bg = (18, 22, 32)
        tag_ink = (248, 244, 234)
    else:
        # Warm, rich editorial sunlit studio canvas harmonized with the scene's actual dominant color
        warm_base = np.array([245.0, 239.0, 226.0], np.float32)
        c_in_arr = warm_base * 0.76 + mean_rgb * 0.24
        c_out_arr = warm_base * 0.52 + mean_rgb * 0.38 + acc_rgb * 0.10
        # Ensure strong readability (light enough for crisp dark ink >= 9:1 contrast, never dull muddy)
        c_in_arr = np.clip(c_in_arr, 212.0, 248.0)
        c_out_arr = np.clip(c_out_arr, 178.0, 226.0)
        card_in = tuple(int(round(c)) for c in c_in_arr)
        card_out = tuple(int(round(c)) for c in c_out_arr)
        ink = (22, 26, 36)
        tag_bg = (255, 253, 248)
        tag_ink = (22, 26, 36)

    accent = tuple(int(np.clip(c, 45, 245)) for c in acc_rgb)
    return {
        "bg": card_in,
        "card_in": card_in,
        "card_out": card_out,
        "ink": ink,
        "accent": accent,
        "tag_bg": tag_bg,
        "tag_ink": tag_ink,
        "paper": not is_dark,
    }


def vox_sky_white(w, h, look=None, seed=0):
    """Sunlit luminous white-mode cinema Vox stage:
    - Lower ~35%: warm archival parchment floor (#F4ECD8 -> #EDE3CB) with fine organic paper grain.
    - Upper ~65%: seamless champagne horizon lifting into airy cinema teal-sage sky (#87ADA3 top-center)
      with sunlit golden horizon/edge wash (#F3DFBA) and subtle atmospheric vignette."""
    W, H = max(2, int(w)), max(2, int(h))
    rng = rng_for("vox_sky_white", W, H, int(seed))
    yy, xx = np.mgrid[0:H, 0:W].astype(np.float32)
    yn = yy / max(1.0, float(H - 1))
    xn = xx / max(1.0, float(W - 1))

    y_hor = 0.65
    # Lower ~35% warm parchment floor (#F4ECD8 -> #EDE3CB)
    t_fl = np.clip((yn - y_hor) / max(1e-4, 1.0 - y_hor), 0.0, 1.0)[..., None]
    fl_top = np.array((244.0, 236.0, 216.0), dtype=np.float32)   # #F4ECD8
    fl_bot = np.array((237.0, 227.0, 203.0), dtype=np.float32)   # #EDE3CB
    floor_rgb = fl_top * (1.0 - t_fl) + fl_bot * t_fl

    # Upper ~65% sunlit champagne -> airy cinema teal-sage (#87ADA3) + warm golden horizon/edge wash (#F3DFBA)
    u_sky = np.clip((y_hor - yn) / y_hor, 0.0, 1.0)
    dx = np.abs(xn - 0.5) * 2.0
    champagne = np.array((246.0, 237.0, 218.0), dtype=np.float32)
    teal_sky = np.array((135.0, 173.0, 163.0), dtype=np.float32)   # #87ADA3
    gold_wash = np.array((243.0, 223.0, 186.0), dtype=np.float32)  # #F3DFBA

    # Smooth lift from champagne horizon into top-center teal-sage
    teal_w = np.clip((u_sky ** 1.08) * (1.0 - 0.34 * (dx ** 1.55)), 0.0, 1.0)[..., None]
    sky_rgb = champagne * (1.0 - teal_w) + teal_sky * teal_w

    # Warm sunlit golden wash along horizon and side edges
    hor_band = np.exp(-(((yn - 0.58) / 0.17) ** 2))
    edge_sun = (dx ** 1.35) * np.clip(1.0 - 0.58 * u_sky, 0.22, 1.0)
    gold_w = np.clip(0.32 * hor_band + 0.44 * edge_sun * (1.0 - 0.35 * u_sky), 0.0, 0.68)[..., None]
    sky_rgb = sky_rgb * (1.0 - gold_w) + gold_wash * gold_w

    # Seamless horizon mist blend between upper sky and lower archival paper floor
    s_blend = np.clip((yn - 0.58) / 0.10, 0.0, 1.0)
    s_blend = (s_blend * s_blend * (3.0 - 2.0 * s_blend))[..., None]
    img = sky_rgb * (1.0 - s_blend) + floor_rgb * s_blend

    # Subtle sunlit horizon bloom
    r_sun = np.hypot((xn - 0.50) / 0.62, (yn - 0.61) / 0.22)
    img += (np.exp(-r_sun * r_sun * 1.45) * 6.5)[..., None] * np.array((1.05, 1.0, 0.90), dtype=np.float32)

    # Fine organic paper tooth ONLY (zero blotchy clouds!)
    img += (noise(W, H, 1.6, rng, 1.45) + noise(W, H, 5.5, rng, 0.45))[..., None]
    img = _vignette(img, W, H, 0.08, (1.0, 0.97, 0.92))
    return Image.fromarray(np.clip(img, 0, 255).astype(np.uint8))


def vox_sky_dark(w, h, look=None, seed=0):
    """Dark-mode cinematic Vox stage:
    Deep obsidian-charcoal editorial backdrop (#0D1117 -> #161E2C subtle horizon glow -> #0A0D13 floor)
    with warm subtle amber-gold/slate atmospheric depth and ultra-fine 35mm film grain."""
    W, H = max(2, int(w)), max(2, int(h))
    rng = rng_for("vox_sky_dark", W, H, int(seed))
    yy, xx = np.mgrid[0:H, 0:W].astype(np.float32)
    yn = yy / max(1.0, float(H - 1))
    xn = xx / max(1.0, float(W - 1))

    y_hor = 0.64
    c_top = np.array((13.0, 17.0, 23.0), dtype=np.float32)   # #0D1117
    c_hor = np.array((22.0, 30.0, 44.0), dtype=np.float32)   # #161E2C
    c_bot = np.array((10.0, 13.0, 19.0), dtype=np.float32)   # #0A0D13

    t_up = np.clip(yn / y_hor, 0.0, 1.0)
    t_up = (t_up * t_up * (3.0 - 2.0 * t_up))[..., None]
    upper = c_top * (1.0 - t_up) + c_hor * t_up

    t_dn = np.clip((yn - y_hor) / max(1e-4, 1.0 - y_hor), 0.0, 1.0)
    t_dn = (t_dn * t_dn * (3.0 - 2.0 * t_dn))[..., None]
    lower = c_hor * (1.0 - t_dn) + c_bot * t_dn

    s_fl = np.clip((yn - (y_hor - 0.04)) / 0.08, 0.0, 1.0)
    s_fl = (s_fl * s_fl * (3.0 - 2.0 * s_fl))[..., None]
    img = upper * (1.0 - s_fl) + lower * s_fl

    # Subtle slate atmospheric depth in upper dome
    r_slate = np.hypot((xn - 0.50) / 0.66, (yn - 0.42) / 0.44)
    img += (np.exp(-r_slate * r_slate * 1.45) * 11.0)[..., None] * np.array((0.76, 0.92, 1.18), dtype=np.float32)

    # Warm subtle amber-gold horizon atmospheric glow
    r_amb = np.hypot((xn - 0.50) / 0.68, (yn - 0.62) / 0.21)
    img += (np.exp(-r_amb * r_amb * 1.65) * 13.0)[..., None] * np.array((1.16, 0.86, 0.46), dtype=np.float32)

    # Ultra-fine 35mm film grain
    grain = rng.normal(0.0, 1.55, (H, W, 1)).astype(np.float32) + noise(W, H, 2.0, rng, 0.65)[..., None]
    img += grain
    img = _vignette(img, W, H, 0.28, (0.96, 0.96, 1.0))
    return Image.fromarray(np.clip(img, 0, 255).astype(np.uint8))


def finance_obsidian(w, h, look=None, seed=0):
    """Mature institutional finance dark canvas (#0B0F17) with whisper-subtle architectural
    micro-grid (6% opacity), brushed gold top/bottom hairline rule (#D4AF37 at 18% alpha),
    and radial dark-emerald/navy studio lighting falloff."""
    W, H = max(2, int(w)), max(2, int(h))
    S = min(W, H) / 1080.0
    rng = rng_for("finance_obsidian", W, H, int(seed))
    yy, xx = np.mgrid[0:H, 0:W].astype(np.float32)
    xn = xx / max(1.0, float(W - 1))

    base = np.array((11.0, 15.0, 23.0), dtype=np.float32)  # #0B0F17
    img = np.ones((H, W, 3), dtype=np.float32) * base

    # Radial institutional navy overhead studio lighting
    r_navy = np.hypot((xx - 0.46 * W) / (0.62 * W), (yy - 0.28 * H) / (0.56 * H))
    img += (np.exp(-r_navy * r_navy * 1.45) * 16.0)[..., None] * np.array((0.72, 0.94, 1.24), dtype=np.float32)

    # Radial dark-emerald lower-right lighting falloff
    r_em = np.hypot((xx - 0.82 * W) / (0.48 * W), (yy - 0.78 * H) / (0.48 * H))
    img += (np.exp(-r_em * r_em * 1.70) * 13.0)[..., None] * np.array((0.26, 1.12, 0.74), dtype=np.float32)

    # Whisper-subtle architectural micro-grid (6% opacity)
    img = _grid(
        img, W, H, max(32, int(round(60 * S))),
        alpha=0.06, major=4, line=(134, 160, 198), lw=max(1, int(round(S))),
    )

    # Ultra-fine matte finish grain
    img += noise(W, H, 1.8, rng, 1.0)[..., None]
    img = _vignette(img, W, H, 0.24, (0.93, 0.97, 1.0))

    # Brushed gold top/bottom hairline rule (#D4AF37 at 18% alpha)
    hl_h = max(2, int(round(2.5 * S)))
    gold = np.array((212.0, 175.0, 55.0), dtype=np.float32)  # #D4AF37
    sheen = (0.74 + 0.26 * np.sin(math.pi * xn[0, :]))[:, None]
    ga = 0.18 * sheen
    img[:hl_h, :, :] = img[:hl_h, :, :] * (1.0 - ga[None, :, :]) + gold[None, None, :] * ga[None, :, :]
    img[H - hl_h:, :, :] = img[H - hl_h:, :, :] * (1.0 - ga[None, :, :]) + gold[None, None, :] * ga[None, :, :]

    return Image.fromarray(np.clip(img, 0, 255).astype(np.uint8))


def cinema_3d_dark(w, h, look=None, seed=0):
    """Static t=0.0 fallback for the obsidian-navy 3D perspective studio stage (`fx_cinema`)."""
    try:
        from . import fx_cinema
    except (ImportError, ValueError):
        import fx_cinema
    d = look if isinstance(look, dict) else {}
    acc = tuple(int(c) for c in d.get("accent", (16, 185, 129))[:3])
    gld = tuple(int(c) for c in d.get("gold", d.get("accent2", (212, 175, 55)))[:3])
    return fx_cinema.render_3d_floor_grid(w, h, t=0.0, mode="dark", accent=acc, gold=gld)


def cinema_3d_light(w, h, look=None, seed=0):
    """Static t=0.0 fallback for the alabaster-ivory 3D perspective studio stage (`fx_cinema`)."""
    try:
        from . import fx_cinema
    except (ImportError, ValueError):
        import fx_cinema
    d = look if isinstance(look, dict) else {}
    acc = tuple(int(c) for c in d.get("accent", (16, 185, 129))[:3])
    gld = tuple(int(c) for c in d.get("gold", d.get("accent2", (212, 175, 55)))[:3])
    return fx_cinema.render_3d_floor_grid(w, h, t=0.0, mode="light", accent=acc, gold=gld)


def background(kind, W, H, look):
    rng = rng_for("bg", kind, W, H)
    base = np.array(look["bg"], np.float32)
    S = min(W, H) / 1080
    if kind == "paper":                               # crisp archival cream fibre paper (zero muddy blotches)
        yy, xx = np.mgrid[0:H, 0:W].astype(np.float32)
        img = np.ones((H, W, 3), np.float32) * base
        r_key = np.hypot((xx - 0.50 * W) / (0.68 * W), (yy - 0.36 * H) / (0.68 * H))
        img += (np.exp(-r_key * r_key * 1.3) * 5.0)[..., None]
        img += (noise(W, H, 1.8, rng, 1.4) + noise(W, H, 12, rng, 0.7))[..., None]
        if look.get("dots"):
            step = int(min(W, H) / 18)
            rr = max(2, step // 16)
            m = (((xx.astype(np.int32) + step // 2) % step) < rr) & (((yy.astype(np.int32) + step // 2) % step) < rr)
            img = img - m[..., None] * 18
        img = _vignette(img, W, H, min(look.get("vig", 0.08), 0.12), tuple(look.get("vig_tint", (1.0, 0.97, 0.93))))
    elif kind == "archival_linen":                    # warm archival linen paper tabletop (#D5CDC2 / #EAE2D3)
        yy, xx = np.mgrid[0:H, 0:W].astype(np.float32)
        c_hi = np.array((234, 226, 211), np.float32)  # #EAE2D3 warm archival cream linen
        c_lo = np.array((213, 205, 194), np.float32)  # #D5CDC2 archival tabletop stone-linen
        r_tbl = np.hypot((xx - 0.48 * W) / (0.78 * W), (yy - 0.42 * H) / (0.78 * H))
        blend = np.clip(r_tbl * 0.72, 0.0, 1.0)[..., None]
        img = c_hi * (1.0 - blend) + c_lo * blend
        # Fine paper tooth (sigma=2.0) + subtle linen weave fibers
        img += (noise(W, H, 1.6, rng, 2.0) + noise(W, H, 14.0, rng, 0.75))[..., None]
        weave_h = np.asarray(
            Image.fromarray(rng.normal(0, 1, (max(2, H // 2), max(2, W // 48))).astype(np.float32), mode="F")
            .resize((W, H), Image.BICUBIC),
            dtype=np.float32,
        )
        weave_v = np.asarray(
            Image.fromarray(rng.normal(0, 1, (max(2, H // 48), max(2, W // 2))).astype(np.float32), mode="F")
            .resize((W, H), Image.BICUBIC),
            dtype=np.float32,
        )
        img += (weave_h * 1.15 + weave_v * 0.95)[..., None]
        # 1-2 ultra-subtle vertical fold creases
        crease_xs = (int(W * 0.34), int(W * 0.67)) if W >= H else (int(W * 0.51),)
        cw_half = max(4, int(round(9.0 * S)))
        v_mod = 0.65 + 0.35 * np.sin(yy / max(1.0, H) * math.pi * 2.5 + 0.7)
        for cx0 in crease_xs:
            x_a = max(0, cx0 - cw_half)
            x_b = min(W, cx0 + cw_half + 1)
            dx_c = (np.arange(x_a, x_b, dtype=np.float32) - cx0) / max(1.0, float(cw_half))
            # Soft dip on left of crease, gentle catch-light on right
            ridge = (-np.exp(-((dx_c + 0.28) * 3.0) ** 2) * 3.8 + np.exp(-((dx_c - 0.28) * 3.0) ** 2) * 2.8)
            img[:, x_a:x_b, :] += (ridge[None, :] * v_mod[:, :1])[..., None]
        # Faint '+' drafting crosshair registration ticks at ~9% alpha every ~14% of min(W,H)
        step = max(48, int(round(min(W, H) * 0.14)))
        arm = max(4, int(round(6.5 * S)))
        lw = max(1, int(round(1.2 * S)))
        tick_col = np.array((76, 66, 56), np.float32)
        ta = 0.09
        for ty in range(step // 2, H, step):
            for tx in range(step // 2, W, step):
                y0, y1 = max(0, ty - arm), min(H, ty + arm + 1)
                x0, x1 = max(0, tx - arm), min(W, tx + arm + 1)
                img[ty:min(H, ty + lw), x0:x1] = img[ty:min(H, ty + lw), x0:x1] * (1.0 - ta) + tick_col * ta
                img[y0:y1, tx:min(W, tx + lw)] = img[y0:y1, tx:min(W, tx + lw)] * (1.0 - ta) + tick_col * ta
        # Optional faint ghosted serif margin copy
        wm_copy = look.get("watermark_copy")
        if wm_copy:
            wm_lines = [wm_copy] if isinstance(wm_copy, str) else [str(s) for s in wm_copy if s]
            if wm_lines:
                base_im = Image.fromarray(np.clip(img, 0, 255).astype(np.uint8)).convert("RGBA")
                ov = Image.new("RGBA", (W, H), (0, 0, 0, 0))
                gd = ImageDraw.Draw(ov)
                wm_f = kit.font("serif_reg", max(14, int(round(20 * S))), wm_lines[0])
                mx = int(round(W * 0.045))
                my_top = int(round(H * 0.032))
                my_bot = int(round(H * 0.945))
                gd.text((mx, my_top), wm_lines[0], font=wm_f, fill=(84, 74, 62, 22))
                if len(wm_lines) > 1:
                    gd.text((mx, my_bot), wm_lines[1], font=wm_f, fill=(84, 74, 62, 20))
                else:
                    gd.text((mx, my_bot), wm_lines[0], font=wm_f, fill=(84, 74, 62, 18))
                base_im.alpha_composite(ov)
                img = np.asarray(base_im.convert("RGB"), np.float32)
        # Near-flat tabletop lighting
        img = _vignette(img, W, H, 0.04, (1.0, 0.98, 0.95))
    elif kind == "editorial_cream":                   # flagship Vox / NYT / Finance magazine editorial paper
        yy, xx = np.mgrid[0:H, 0:W].astype(np.float32)
        cream = np.array((247, 243, 235), np.float32)
        t = (yy / max(1, H))[..., None]
        img = cream * (1.0 - 0.025 * t) + np.array((238, 232, 220), np.float32) * (0.025 * t)
        r_key = np.hypot((xx - 0.45 * W) / (0.65 * W), (yy - 0.30 * H) / (0.65 * H))
        img += (np.exp(-r_key * r_key * 1.2) * 5.5)[..., None]
        img += (noise(W, H, 1.6, rng, 1.25) + noise(W, H, 10, rng, 0.55))[..., None]
        # Subtle editorial graph micro-rules (ultra refined, barely visible structure)
        img = _grid(img, W, H, max(36, int(64 * S)), alpha=0.055, major=4, line=(148, 138, 122), lw=max(1, int(S)))
        # Crisp top magazine folio accent rule
        bar_h = max(3, int(4 * S))
        acc = np.array(look.get("accent", (217, 119, 6))[:3], np.float32)
        img[:bar_h, :] = img[:bar_h, :] * 0.15 + acc * 0.85
        img = _vignette(img, W, H, 0.07, (1.0, 0.98, 0.94))
    elif kind == "finance_slate":                     # Bloomberg / Fern dark midnight editorial finance studio
        yy, xx = np.mgrid[0:H, 0:W].astype(np.float32)
        t = (yy / max(1, H))[..., None]
        top_c = np.array((15, 23, 42), np.float32)    # #0F172A deep slate navy
        bot_c = np.array((8, 12, 24), np.float32)     # #080C18 obsidian midnight
        img = top_c * (1.0 - t) + bot_c * t
        # Soft overhead directional studio spotlight + subtle emerald/gold corner ambient glow
        r1 = np.hypot((xx - 0.50 * W) / (0.58 * W), (yy - 0.25 * H) / (0.52 * H))
        img += (np.exp(-r1 * r1 * 1.5) * 18.0)[..., None] * np.array((0.85, 0.96, 1.15), np.float32)
        r2 = np.hypot((xx - 0.84 * W) / (0.42 * W), (yy - 0.78 * H) / (0.45 * H))
        acc_glow = np.array(look.get("accent", (34, 197, 94))[:3], np.float32) / 255.0
        img += (np.exp(-r2 * r2 * 1.8) * 14.0)[..., None] * acc_glow
        img = _grid(img, W, H, max(36, int(68 * S)), alpha=0.055, major=4, line=(148, 180, 224), lw=max(1, int(S)))
        img += noise(W, H, 1.8, rng, 1.2)[..., None]
        bar_h = max(3, int(4 * S))
        acc2 = np.array(look.get("accent2", (245, 183, 0))[:3], np.float32)
        img[:bar_h, :] = img[:bar_h, :] * 0.25 + acc2 * 0.75
        img = _vignette(img, W, H, 0.26, (0.92, 0.96, 1.0))
    elif kind == "finance_obsidian":
        return finance_obsidian(W, H, look)
    elif kind == "cinema_3d_dark":
        return cinema_3d_dark(W, H, look)
    elif kind == "cinema_3d_light":
        return cinema_3d_light(W, H, look)
    elif kind == "vox_sky_white":
        return vox_sky_white(W, H, look)
    elif kind == "vox_sky_dark":
        return vox_sky_dark(W, H, look)
    elif kind == "stickman_card":                     # rich palette-adaptive studio backdrop (zero boring flat snow!)
        yy, xx = np.mgrid[0:H, 0:W].astype(np.float32)
        c_in = np.array(look.get("card_in", look.get("bg", (244, 239, 228)))[:3], np.float32)
        c_out = np.array(look.get("card_out", (216, 226, 232))[:3], np.float32)
        is_dk = float(c_in.sum()) < 384.0
        # Off-center studio keylight radial gradient + subtle vertical tonal depth
        r = np.clip(np.hypot((xx - W * 0.48) / max(1.0, W * 0.64), (yy - H * 0.42) / max(1.0, H * 0.64)), 0.0, 1.0)[..., None]
        v_grad = (yy / max(1.0, float(H)))[..., None]
        img = c_in * (1.0 - r) + c_out * r
        img = img * (1.0 - 0.04 * v_grad) + (c_out * 0.92) * (0.04 * v_grad)
        # Soft directional ambient accent bloom so the canvas feels rich & alive
        acc = np.array(look.get("accent", (230, 120, 60))[:3], np.float32)
        r_acc = np.hypot((xx - W * 0.82) / max(1.0, W * 0.46), (yy - H * 0.22) / max(1.0, H * 0.50))
        bloom = np.exp(-r_acc * r_acc * 1.8)[..., None] * (0.14 if is_dk else 0.075)
        img = img * (1.0 - bloom) + acc * bloom
        # Ultra-refined architectural micro-dot grid (subtle studio texture, never noisy or blank!)
        step = max(28, int(round(min(W, H) * 0.052)))
        rad_d = max(1, int(round(1.6 * S)))
        dot_m = (((xx.astype(np.int32) + step // 2) % step) <= rad_d) & (((yy.astype(np.int32) + step // 2) % step) <= rad_d)
        dot_col = np.array((255.0, 255.0, 255.0), np.float32) if is_dk else np.array((30.0, 34.0, 44.0), np.float32)
        dot_a = 0.055 if is_dk else 0.045
        img = np.where(dot_m[..., None], img * (1.0 - dot_a) + dot_col * dot_a, img)
        img += rng_for("stickman_card", W, H).normal(0.0, 2.2, (H, W)).astype(np.float32)[..., None]
        img = _vignette(img, W, H, 0.14 if is_dk else 0.06)
    elif kind == "blueprint":                         # technical architectural cyan-navy blueprint
        yy, xx = np.mgrid[0:H, 0:W].astype(np.float32)
        t = (yy / max(1, H))[..., None]
        img = np.array((16, 46, 78), np.float32) * (1.0 - t) + np.array((10, 30, 54), np.float32) * t
        r = np.hypot((xx - 0.5 * W) / (0.62 * W), (yy - 0.42 * H) / (0.62 * H))
        img += (np.exp(-r * r * 1.4) * 18.0)[..., None]
        img = _grid(img, W, H, max(24, int(44 * S)), alpha=0.14, major=5, line=(130, 206, 250), lw=max(1, int(S)))
        img += noise(W, H, 2.0, rng, 1.5)[..., None]
        img = _vignette(img, W, H, 0.28, (0.90, 0.98, 1.0))
    elif kind == "cork":                              # tactile noir detective corkboard
        yy, xx = np.mgrid[0:H, 0:W].astype(np.float32)
        cork_base = np.array((132, 94, 58), np.float32)
        img = np.ones((H, W, 3), np.float32) * cork_base
        img += (noise(W, H, 2.4, rng, 9.0) + noise(W, H, 8.0, rng, 7.5) + noise(W, H, 24.0, rng, 5.0))[..., None]
        # Warm overhead desk lamp pool + heavy noir edge shadow
        r = np.hypot((xx - 0.50 * W) / (0.55 * W), (yy - 0.44 * H) / (0.55 * H))
        img *= (1.14 - 0.44 * np.clip(r, 0, 1.3))[..., None]
        img = _vignette(img, W, H, 0.42, (1.0, 0.90, 0.78))
    elif kind == "notebook":                          # tactile studio ruled sketchbook page (V4.3)
        yy, xx = np.mgrid[0:H, 0:W].astype(np.float32)
        img = np.ones((H, W, 3), np.float32) * np.array((250, 247, 239), np.float32)
        # Warm subtle desk-lamp overhead glow + fine cotton-paper tooth
        r_lamp = np.hypot((xx - 0.56 * W) / (0.62 * W), (yy - 0.34 * H) / (0.62 * H))
        img += (np.exp(-r_lamp * r_lamp * 1.3) * 6.5)[..., None] * np.array((1.0, 0.97, 0.90), np.float32)
        img += (noise(W, H, 1.8, rng, 1.35) + noise(W, H, 14.0, rng, 0.55))[..., None]
        step = max(32, int(56 * S))
        lw = max(1, int(round(1.4 * S)))
        for y0 in range(int(96 * S), H, step):
            img[y0:y0 + lw, :] = img[y0:y0 + lw, :] * 0.84 + np.array((144, 182, 224), np.float32) * 0.16
        # Classic double red vertical sketchbook margin line at x=0.082 & 0.087
        mx1 = int(W * 0.082)
        mx2 = mx1 + max(4, int(round(5 * S)))
        mw = max(1, int(round(1.8 * S)))
        img[:, mx1:mx1 + mw] = img[:, mx1:mx1 + mw] * 0.72 + np.array((224, 92, 88), np.float32) * 0.28
        img[:, mx2:mx2 + max(1, mw - 1)] = img[:, mx2:mx2 + max(1, mw - 1)] * 0.82 + np.array((224, 92, 88), np.float32) * 0.18
        # Subtle 3-hole binder punch marks on the far-left edge (outside all content slots)
        hx = int(W * 0.032)
        hr = max(5.0, 11.0 * S)
        for hy_frac in (0.18, 0.50, 0.82):
            hy = int(H * hy_frac)
            dist = np.hypot(xx - hx, yy - hy)
            hole = dist <= hr
            rim = (dist > hr) & (dist <= hr + max(1.5, 2.5 * S))
            img[hole] = img[hole] * 0.74 + np.array((198, 192, 180), np.float32) * 0.26
            img[rim] = img[rim] * 0.88 + np.array((168, 160, 148), np.float32) * 0.12
        img = _vignette(img, W, H, 0.08, (1.0, 0.98, 0.94))
    elif kind == "crt_grid":                          # retro 16-bit arcade console backdrop + perspective horizon grid
        yy, xx = np.mgrid[0:H, 0:W].astype(np.float32)
        t = (yy / max(1, H))[..., None]
        img = np.array((12, 14, 34), np.float32) * (1.0 - t) + np.array((24, 16, 48), np.float32) * t
        # Perspective retro floor grid below horizon
        horizon = int(H * 0.62)
        base_im = Image.fromarray(np.clip(img, 0, 255).astype(np.uint8)).convert("RGBA")
        ov = Image.new("RGBA", (W, H), (0, 0, 0, 0))
        gd = ImageDraw.Draw(ov)
        # Horizon glow line
        gd.line([(0, horizon), (W, horizon)], fill=(0, 229, 255, 110), width=max(2, int(3 * S)))
        # Horizontal perspective lines
        for k in range(1, 11):
            frac = (k / 10.0) ** 1.7
            yp = int(horizon + frac * (H - horizon))
            gd.line([(0, yp), (W, yp)], fill=(120, 90, 255, int(45 + 55 * frac)), width=max(1, int(1.5 * S)))
        # Vanishing rays
        vx = W * 0.5
        for k in range(-9, 10):
            x_bot = vx + k * (W * 0.14)
            gd.line([(vx + k * (W * 0.03), horizon), (x_bot, H)], fill=(0, 229, 255, 52), width=max(1, int(1.5 * S)))
        # Pixel stars in upper sky
        for _ in range(42):
            sx, sy = int(rng.integers(0, W)), int(rng.integers(0, max(1, horizon - 10)))
            ps = max(2, int(3 * S))
            gd.rectangle([sx, sy, sx + ps, sy + ps], fill=(220, 236, 255, int(rng.integers(50, 150))))
        base_im.alpha_composite(ov)
        img = np.asarray(base_im.convert("RGB"), np.float32)
        # Faint CRT scanlines
        scan = ((yy.astype(np.int32) % max(3, int(4 * S))) == 0).astype(np.float32)[..., None]
        img *= (1.0 - 0.12 * scan)
        img = _vignette(img, W, H, 0.34, (0.90, 0.92, 1.0))
    elif kind == "studio_glow":                       # prestige dark documentary / true-crime studio chamber
        yy, xx = np.mgrid[0:H, 0:W].astype(np.float32)
        t = (yy / max(1, H))[..., None]
        img = np.array((20, 22, 30), np.float32) * (1.0 - t) + np.array((9, 10, 14), np.float32) * t
        r = np.hypot((xx - 0.50 * W) / (0.50 * W), (yy - 0.34 * H) / (0.54 * H))
        img += (np.exp(-r * r * 1.4) * 24.0)[..., None] * np.array((1.05, 0.98, 0.92), np.float32)
        img += noise(W, H, 1.8, rng, 1.6)[..., None]
        img = _vignette(img, W, H, 0.38, (1.0, 0.96, 0.92))
    elif kind == "gradient_card":                     # clean modern editorial multi-stop beat card
        yy, xx = np.mgrid[0:H, 0:W].astype(np.float32)
        t = (0.65 * yy / max(1, H) + 0.35 * xx / max(1, W))[..., None]
        c1 = np.array(look.get("bg", (16, 24, 42))[:3], np.float32)
        c2 = np.array(look.get("accent3", (30, 58, 138))[:3], np.float32)
        c_mix = c1 * 0.72 + c2 * 0.28
        img = c1 * (1.0 - t) + c_mix * t
        img += noise(W, H, 1.8, rng, 1.1)[..., None]
        img = _vignette(img, W, H, 0.18)
    elif kind == "grid":                              # crisp editorial graph paper
        img = np.ones((H, W, 3), np.float32) * base
        img += (noise(W, H, 1.8, rng, 1.3) + noise(W, H, 12, rng, 0.6))[..., None]
        img = _grid(img, W, H, max(24, int(48 * S)), alpha=0.11, major=5, line=(120, 114, 102), lw=max(1, int(S)))
        img = _vignette(img, W, H, min(look.get("vig", 0.08), 0.12))
    elif kind in ("white", "crumple"):                # crumpled white paper (soft creases)
        base = np.array(look.get("crumple_base", (247, 246, 242)), np.float32)
        n = noise(W, H, 110, rng, 1.0) + 0.6 * noise(W, H, 42, rng, 1.0) + 0.3 * noise(W, H, 16, rng, 1.0)
        gy, gx = np.gradient(n)
        light = np.clip((gx + gy) * 90, -3.5, 3.5)         # barely-there folds: paper, not plaster
        img = base + light[..., None] + (noise(W, H, 2.0, rng, 1.5))[..., None]
        img = _vignette(img, W, H, look.get("vig", 0.05), (1.0, 0.99, 0.97))
    elif kind == "kraft":                             # warm tan paper with a soft light pool
        yy, xx = np.mgrid[0:H, 0:W].astype(np.float32)
        t = (yy / H)[..., None]
        img = (np.array((226, 200, 164), np.float32) * (1 - t) + np.array((198, 168, 130), np.float32) * t)
        r = np.hypot((xx - 0.72 * W) / (0.55 * W), (yy - 0.20 * H) / (0.60 * H))
        img += (np.exp(-r * r * 1.4) * 26)[..., None]
        streak = np.asarray(Image.fromarray(rng.normal(0, 1, (H // 3 + 1, max(2, W // 70))).astype(np.float32), mode="F")
                            .resize((W, H), Image.BICUBIC), dtype=np.float32)
        img += (streak * 3.2 + noise(W, H, 2.2, rng, 2.0))[..., None]
        img = _vignette(img, W, H, 0.16, (1.0, 0.93, 0.84))
    elif kind == "mat":                               # green self-healing cutting mat
        img = np.ones((H, W, 3), np.float32) * np.array((52, 116, 68), np.float32)
        img += (noise(W, H, 2.0, rng, 2.4) + noise(W, H, 90, rng, 3.0))[..., None]
        img = _grid(img, W, H, max(20, int(W / 40)), alpha=0.20, major=5, line=(236, 244, 230), lw=max(1, int(S)))
        img = _vignette(img, W, H, 0.30, (0.95, 1.0, 0.95))
    elif kind == "chalk":                             # chalkboard with faint hand-written physics
        yy, xx = np.mgrid[0:H, 0:W].astype(np.float32)
        t = (yy / H)[..., None]
        img = (np.array((40, 56, 50), np.float32) * (1 - t) + np.array((26, 38, 35), np.float32) * t)
        r = np.hypot((xx - 0.45 * W) / (0.7 * W), (yy - 0.4 * H) / (0.7 * H))
        img += (np.exp(-r * r * 1.6) * 22)[..., None]
        img += (noise(W, H, 2.0, rng, 3.0) + noise(W, H, 40, rng, 2.2))[..., None]
        base_im = Image.fromarray(np.clip(img, 0, 255).astype(np.uint8)).convert("RGBA")
        ov = Image.new("RGBA", base_im.size, (0, 0, 0, 0))
        g = ImageDraw.Draw(ov)
        formulas = ["E = mc^2", "F = ma", "a^2 + b^2 = c^2", "v = d / t", "PV = nRT", "sin^2 + cos^2 = 1",
                    "dx/dt", "p = mv", "e^(i*pi) + 1 = 0", "x = (-b +- sqrt(b^2-4ac)) / 2a", "G m1 m2 / r^2"]
        for i in range(26):
            f = kit.font("hand", rng.uniform(34, 70) * S, "x")
            g.text((rng.uniform(0.02, 0.88) * W, rng.uniform(0.03, 0.9) * H), formulas[i % len(formulas)], font=f,
                   fill=(235, 238, 230, int(rng.uniform(16, 38))))
        for i in range(7):                             # chalk doodles: waves, circles
            cx, cy = rng.uniform(0.05, 0.9) * W, rng.uniform(0.05, 0.9) * H
            if i % 2:
                g.ellipse([cx, cy, cx + rng.uniform(80, 200) * S, cy + rng.uniform(80, 200) * S],
                          outline=(235, 238, 230, 26), width=max(2, int(3 * S)))
            else:
                pts = [(cx + k * 9 * S, cy + math.sin(k * 0.45) * 34 * S) for k in range(34)]
                g.line(pts, fill=(235, 238, 230, 26), width=max(2, int(3 * S)))
        base_im.alpha_composite(ov.filter(ImageFilter.GaussianBlur(0.8)))
        img = np.asarray(base_im.convert("RGB")).astype(np.float32)
        img = _vignette(img, W, H, 0.34, (0.92, 1.0, 0.96))
    else:
        raise ValueError(kind)
    return Image.fromarray(np.clip(img, 0, 255).astype(np.uint8))


# ====================================================================== hand-drawn lines
def hand_path(p0, p1, bend=0.22, seed=1, n=56, wobble=0.006):
    (x0, y0), (x1, y1) = p0, p1
    dx, dy = x1 - x0, y1 - y0
    L = math.hypot(dx, dy) or 1.0
    nx, ny = -dy / L, dx / L
    cx, cy = (x0 + x1) / 2 + nx * bend * L, (y0 + y1) / 2 + ny * bend * L
    rng = rng_for("hand", seed)
    wob = np.convolve(rng.normal(0, 1, n + 8), np.ones(5) / 5, "same")[4:n + 5]
    pts = []
    for i in range(n + 1):
        t = i / n
        x = (1 - t) ** 2 * x0 + 2 * (1 - t) * t * cx + t * t * x1
        y = (1 - t) ** 2 * y0 + 2 * (1 - t) * t * cy + t * t * y1
        k = wob[i] * L * wobble * math.sin(math.pi * t)
        pts.append((x + nx * k, y + ny * k))
    return pts


def loops_path(p0, p1, loops=3, seed=1, n=220, size=1.0):
    """Looping thread (prolate cycloid) from p0 to p1, like the pen loops in the hands collage."""
    (x0, y0), (x1, y1) = p0, p1
    L = math.hypot(x1 - x0, y1 - y0) or 1.0
    ang = math.atan2(y1 - y0, x1 - x0)
    th = np.linspace(0, 2 * math.pi * loops, n)
    R = L / (2 * math.pi * loops)
    d = R * (1.7 + 0.5 * size)
    xs, ys = R * th - d * np.sin(th), d - d * np.cos(th)
    xs = xs * (L / max(xs[-1], 1e-6))
    c, s = math.cos(ang), math.sin(ang)
    return [(x0 + x * c - y * s, y0 + x * s + y * c) for x, y in zip(xs, ys)]


def resample(pts, step=3.0):
    """Polyline -> points spaced `step` px apart along its length."""
    out, carry = [pts[0]], 0.0
    for a, b in zip(pts, pts[1:]):
        L = math.hypot(b[0] - a[0], b[1] - a[1])
        d = step - carry
        while d <= L:
            out.append((a[0] + (b[0] - a[0]) * d / L, a[1] + (b[1] - a[1]) * d / L))
            d += step
        carry = L - (d - step)
    return out


def draw_dashed(cv, pts, p, color, width, dash, gap):
    """Draw the first fraction p of a polyline as hand-drawn dashes (dash/gap in px)."""
    step = 3.0
    rp = resample(pts, step)
    n = int(len(rp) * kit.clamp(p))
    g = ImageDraw.Draw(cv)
    period = dash + gap
    for i in range(1, n):
        if (i * step) % period < dash:
            g.line([rp[i - 1], rp[i]], fill=tuple(color), width=width)


def draw_arrowhead(cv, pts, color, width, size):
    (x1, y1), (x0, y0) = pts[-1], pts[max(0, len(pts) - 6)]
    ang = math.atan2(y1 - y0, x1 - x0)
    g = ImageDraw.Draw(cv)
    for da in (math.radians(150), math.radians(-150)):
        g.line([(x1, y1), (x1 + size * math.cos(ang + da), y1 + size * math.sin(ang + da))], fill=tuple(color), width=width)


# ====================================================================== badges, blocks, letters
def badge(icon, d, bg, fg=(255, 255, 255), shape="circle"):
    """Small UI badge (the blue circles on the dark collage, the YouTube/mail chips)."""
    K = 4
    D = int(d * K)
    im = Image.new("RGBA", (D, D), (0, 0, 0, 0))
    g = ImageDraw.Draw(im)
    if shape == "square":
        g.rounded_rectangle([0, 0, D - 1, D - 1], int(D * 0.24), fill=tuple(bg) + (255,))
    else:
        g.ellipse([0, 0, D - 1, D - 1], fill=tuple(bg) + (255,))
    f = tuple(fg) + (255,)
    c, u = D / 2, D / 100.0
    w = max(2, int(6 * u))
    if icon == "play":
        g.polygon([(c - 14 * u, c - 20 * u), (c - 14 * u, c + 20 * u), (c + 22 * u, c)], fill=f)
    elif icon == "star":
        pts = []
        for i in range(10):
            rr = (26 if i % 2 == 0 else 11) * u
            a = -math.pi / 2 + i * math.pi / 5
            pts.append((c + rr * math.cos(a), c + rr * math.sin(a)))
        g.polygon(pts, fill=f)
    elif icon == "hash":
        for dx in (-9, 9):
            g.line([(c + dx * u + 4 * u, c - 24 * u), (c + dx * u - 4 * u, c + 24 * u)], fill=f, width=w)
        for dy in (-9, 9):
            g.line([(c - 24 * u, c + dy * u), (c + 24 * u, c + dy * u)], fill=f, width=w)
    elif icon == "check":
        g.line([(c - 22 * u, c + 2 * u), (c - 6 * u, c + 18 * u), (c + 24 * u, c - 18 * u)], fill=f, width=int(8 * u), joint="curve")
    elif icon == "bell":
        g.pieslice([c - 20 * u, c - 26 * u, c + 20 * u, c + 14 * u], 180, 360, fill=f)
        g.polygon([(c - 20 * u, c - 6 * u), (c + 20 * u, c - 6 * u), (c + 26 * u, c + 16 * u), (c - 26 * u, c + 16 * u)], fill=f)
        g.ellipse([c - 6 * u, c + 16 * u, c + 6 * u, c + 28 * u], fill=f)
    elif icon == "mail":
        g.rounded_rectangle([c - 26 * u, c - 17 * u, c + 26 * u, c + 17 * u], int(4 * u), outline=f, width=w)
        g.line([(c - 24 * u, c - 14 * u), (c, c + 4 * u), (c + 24 * u, c - 14 * u)], fill=f, width=w)
    elif icon == "search":
        g.ellipse([c - 22 * u, c - 22 * u, c + 8 * u, c + 8 * u], outline=f, width=int(7 * u))
        g.line([(c + 6 * u, c + 6 * u), (c + 24 * u, c + 24 * u)], fill=f, width=int(8 * u))
    elif icon == "bolt":
        g.polygon([(c + 6 * u, c - 28 * u), (c - 16 * u, c + 4 * u), (c - 1 * u, c + 4 * u), (c - 7 * u, c + 28 * u),
                   (c + 17 * u, c - 6 * u), (c + 2 * u, c - 6 * u)], fill=f)
    elif icon == "arrow":
        g.line([(c - 24 * u, c), (c + 20 * u, c)], fill=f, width=int(8 * u))
        g.polygon([(c + 28 * u, c), (c + 8 * u, c - 17 * u), (c + 8 * u, c + 17 * u)], fill=f)
    elif icon == "plus":
        g.line([(c - 22 * u, c), (c + 22 * u, c)], fill=f, width=int(9 * u))
        g.line([(c, c - 22 * u), (c, c + 22 * u)], fill=f, width=int(9 * u))
    elif icon == "heart":
        g.ellipse([c - 26 * u, c - 24 * u, c + 2 * u, c + 4 * u], fill=f)
        g.ellipse([c - 2 * u, c - 24 * u, c + 26 * u, c + 4 * u], fill=f)
        g.polygon([(c - 25 * u, c - 4 * u), (c + 25 * u, c - 4 * u), (c, c + 28 * u)], fill=f)
    else:
        g.ellipse([c - 14 * u, c - 14 * u, c + 14 * u, c + 14 * u], fill=f)
    return im.resize((int(d), int(d)), Image.LANCZOS)


def block(shape, w, h, color, seed=1, glitch=False, S=1.0):
    """Flat colour block / circle / stripe with a faint paper-print grain; optional glitch pixels."""
    w, h = max(2, int(w)), max(2, int(h))
    rng = rng_for("block", seed, w, h)
    n = (noise(w, h, 3, rng, 3.0) + noise(w, h, 40, rng, 3.0))[..., None]
    arr = np.clip(np.array(color[:3], np.float32) + n, 0, 255).astype(np.uint8)
    im = Image.fromarray(np.dstack([arr, np.full((h, w), 255, np.uint8)]), "RGBA")
    m = Image.new("L", (w, h), 255)
    if shape == "circle":
        m = Image.new("L", (w * 2, h * 2), 0)
        ImageDraw.Draw(m).ellipse([0, 0, w * 2 - 1, h * 2 - 1], fill=255)
        m = m.resize((w, h), Image.LANCZOS)
    elif shape == "ring":
        m = Image.new("L", (w * 2, h * 2), 0)
        g2 = ImageDraw.Draw(m)
        ring_w = max(8, int(min(w, h) * 0.14))
        g2.ellipse([0, 0, w * 2 - 1, h * 2 - 1], outline=255, width=ring_w)
        ins = int(ring_w * 1.55)
        if w * 2 - 2 * ins > 12 and h * 2 - 2 * ins > 12:
            g2.ellipse([ins, ins, w * 2 - 1 - ins, h * 2 - 1 - ins], outline=180, width=max(4, ring_w // 3))
        m = m.resize((w, h), Image.LANCZOS)
    elif shape == "cone":
        # Vox signature halftone dot-pattern projector light beam expanding left -> right
        yy, xx = np.mgrid[0:h, 0:w].astype(np.float32)
        u = xx / max(1.0, float(w))
        cy = h * 0.5
        half_span = (0.10 + 0.40 * u) * h
        in_beam = np.clip(1.0 - (np.abs(yy - cy) - half_span) / max(4.0, 12.0 * S), 0.0, 1.0)
        fade = np.clip(1.0 - 0.72 * u, 0.15, 1.0)
        cell = max(6.0, 10.0 * S)
        du = (xx % cell) - cell * 0.5
        dv = (yy % cell) - cell * 0.5
        rad = cell * 0.44 * np.sqrt(np.clip(fade, 0.05, 1.0))
        dots = np.clip((rad - np.hypot(du, dv)) * 1.4 + 0.5, 0.0, 1.0)
        alpha_f = in_beam * (0.22 * fade + 0.78 * dots * fade) * 235.0
        m = Image.fromarray(np.clip(alpha_f, 0, 255).astype(np.uint8), "L")
    elif shape == "sunburst":
        # Pop-art radial sunburst rays (Sticker / Comic hero backdrop)
        yy, xx = np.mgrid[0:h, 0:w].astype(np.float32)
        cx, cy = w * 0.5, h * 0.5
        ang = np.arctan2(yy - cy, xx - cx)
        rad = np.hypot((xx - cx) / max(1.0, w * 0.5), (yy - cy) / max(1.0, h * 0.5))
        rays = (np.sin(ang * 14.0) > 0.0).astype(np.float32)
        soft_edge = np.clip(1.0 - (rad - 0.72) / 0.28, 0.0, 1.0)
        alpha_f = (0.28 + 0.72 * rays) * soft_edge * 230.0
        m = Image.fromarray(np.clip(alpha_f, 0, 255).astype(np.uint8), "L")
    elif shape == "ribbon":
        m = Image.new("L", (w * 2, h * 2), 0)
        cut = int(min(w, h) * 0.24)
        ImageDraw.Draw(m).polygon([(0, 0), (w * 2, 0), (w * 2 - cut, h), (w * 2, h * 2), (0, h * 2), (cut, h)], fill=255)
        m = m.resize((w, h), Image.LANCZOS)
    elif shape == "stripe":
        m = Image.new("L", (w * 2, h * 2), 0)
        ImageDraw.Draw(m).polygon([(int(w * 0.04) * 2, 0), (w * 2, 0), (int(w * 0.96) * 2, h * 2), (0, h * 2)], fill=255)
        m = m.resize((w, h), Image.LANCZOS)
    if glitch:
        px = max(6, int(10 * S))
        g = ImageDraw.Draw(im)
        for gy in range(0, h, px):
            for gx in range(int(w * 0.72), w, px):
                if rng.random() < 0.05 + 0.42 * (gx / w - 0.72):
                    k = int(rng.integers(0, 3))
                    col = [tuple(int(c * 0.88) for c in color[:3]), (250, 248, 240), tuple(min(255, int(c * 1.12)) for c in color[:3])][k]
                    g.rectangle([gx, gy, gx + px, gy + px], fill=col + (255,))
    im.putalpha(Image.fromarray(np.minimum(np.asarray(im.getchannel("A")), np.asarray(m))))
    return im


def ransom(text, size, look, S, seed=1):
    """Ransom-note letter tiles in mixed fonts, colours and tiny rotations."""
    rng = rng_for("ransom", text, seed)
    dev = bool(kit.DEV.search(text))
    units = text.split(" ") if dev else list(text)           # Devanagari: whole words (never split conjuncts)
    roles = ["serif", "impact", "headline", "display", "vintage"]
    pals = [((20, 20, 22), (250, 248, 240)), ((250, 214, 38), (20, 20, 22)), ((250, 248, 240), (20, 20, 22)),
            (tuple(look["accent"]), (255, 255, 255)), (tuple(look["accent3"]), (255, 255, 255))]
    tiles = []
    for u in units:
        if not u.strip():
            tiles.append(None)
            continue
        sz = size * rng.uniform(0.82, 1.18)
        f = kit.font(roles[int(rng.integers(len(roles)))], sz, u)
        bb = f.getbbox(u)
        tw, th = bb[2] - bb[0], bb[3] - bb[1]
        pad = int(sz * 0.2)
        bg, fg = pals[int(rng.integers(len(pals)))]
        t = Image.new("RGBA", (tw + 2 * pad, th + 2 * pad), bg + (255,))
        ImageDraw.Draw(t).text((pad - bb[0], pad - bb[1]), u, font=f, fill=fg + (255,))
        t = t.rotate(float(rng.uniform(-7, 7)), expand=True, resample=Image.BICUBIC)
        tiles.append(t)
    gap = int(size * 0.35)
    W = sum((t.width if t else gap) for t in tiles) - int(size * 0.05) * len(tiles)
    H = int(max(t.height for t in tiles if t) * 1.3)
    out = Image.new("RGBA", (max(W, 4), H), (0, 0, 0, 0))
    x = 0
    for t in tiles:
        if t is None:
            x += gap
            continue
        out.alpha_composite(t, (max(0, x), int((H - t.height) / 2 + rng.uniform(-0.1, 0.1) * size)))
        x += t.width - int(size * 0.05)
    return kit.shadow(out, blur=int(6 * S), dy=int(5 * S), alpha=0.4)


def kraft_tape_strip(text, size, max_w, S, tape_col=(184, 160, 134), ink=(28, 19, 12),
                     alpha=232, tilt=-1.2, reveal_text=1.0, seed=1):
    """Jagged torn-end translucent kraft masking tape strip with horizontal fiber grain
    and bold uppercase sans text supporting 2-stage animation (reveal_text: 0.0 -> 1.0)."""
    text = kit.sanitize_scene_text(text)
    t_raw, _ = kit.text_block(
        text or " ", "headline", size, tuple(ink[:3]),
        max(60, int(max_w - size * 1.6)), max_lines=2, align="center", upper=True, tracking=0.05,
    )
    t = kit.trim(t_raw)
    pad_x = max(18, int(round(max(22 * S, size * 0.85))))
    pad_y = max(10, int(round(max(11 * S, size * 0.36))))
    W = max(72, t.width + pad_x * 2)
    H = max(34, t.height + pad_y * 2)

    rng = rng_for("kraft_tape", text, W, H, seed)
    base = np.ones((H, W, 3), dtype=np.float32) * np.array(tape_col[:3], dtype=np.float32)
    # Horizontal kraft paper fiber streaks + fine paper tooth + subtle sheen
    fiber = np.asarray(
        Image.fromarray(rng.normal(0, 1, (max(2, H // 2), max(2, W // 48))).astype(np.float32), mode="F")
        .resize((W, H), Image.BICUBIC),
        dtype=np.float32,
    )
    sheen = np.linspace(1.045, 0.945, H, dtype=np.float32)[:, None, None]
    rgb = np.clip(base * sheen + fiber[..., None] * 5.2 + noise(W, H, 2.0, rng, 2.2)[..., None], 0, 255)

    # 2x supersampled jagged torn-end polygon mask
    S2 = 2
    W2, H2 = W * S2, H * S2
    n_teeth = max(6, H // max(4, int(round(6 * S))))
    amp_x = max(5.0, H * 0.22) * S2
    left_pts = []
    for i in range(n_teeth + 1):
        y_i = H2 * i / n_teeth
        jag = float(rng.uniform(0.0, amp_x)) if 0 < i < n_teeth else float(rng.uniform(0.0, amp_x * 0.45))
        left_pts.append((jag, y_i))
    right_pts = []
    for i in range(n_teeth, -1, -1):
        y_i = H2 * i / n_teeth
        jag = float(rng.uniform(0.0, amp_x)) if 0 < i < n_teeth else float(rng.uniform(0.0, amp_x * 0.45))
        right_pts.append((W2 - jag, y_i))
    mask2 = Image.new("L", (W2, H2), 0)
    ImageDraw.Draw(mask2).polygon(left_pts + right_pts, fill=255)
    mask = np.asarray(mask2.resize((W, H), Image.LANCZOS), dtype=np.float32) / 255.0

    # Translucent adhesive mottle
    mottle = np.clip(float(alpha) + noise(W, H, 18.0, rng, 9.0), 120.0, 255.0)
    strip = Image.fromarray(np.dstack([rgb, np.clip(mask * mottle, 0, 255)]).astype(np.uint8), "RGBA")

    # Stage 2: reveal text smoothly across the tape
    rt = kit.clamp(float(reveal_text), 0.0, 1.0)
    if rt > 0.001 and text:
        t_vis = kit.feathered_wipe(t, rt, feather_px=max(8, int(size * 0.45))) if rt < 0.999 else t
        if rt < 0.25:
            t_vis = kit.with_alpha(t_vis, rt / 0.25)
        strip.alpha_composite(t_vis, ((W - t.width) // 2, (H - t.height) // 2))

    if tilt:
        strip = strip.rotate(tilt, expand=True, resample=Image.BICUBIC)
    return kit.shadow(strip, blur=int(8 * S), dy=int(4 * S), alpha=0.22)


def micro_accent_sprite(kind, size, color, seed=1):
    """Clean 2x supersampled organic paper-cut micro accents:
    'leaf', 'petal', 'washi_tab', 'smoke_puff', 'spark'."""
    sz = max(12, int(round(size)))
    D = sz * 2
    col = tuple(int(c) for c in color[:3])
    rng = rng_for("micro", kind, sz, seed)
    im = Image.new("RGBA", (D, D), (0, 0, 0, 0))
    g = ImageDraw.Draw(im)
    k = str(kind or "spark").lower()

    if k == "leaf":
        pts = []
        n = 28
        for i in range(n + 1):
            t = i / n
            x = D * (0.12 + 0.76 * t)
            y = D * (0.52 - 0.34 * math.sin(math.pi * t) ** 0.85 - 0.06 * math.sin(2.0 * math.pi * t))
            pts.append((x, y))
        for i in range(n, -1, -1):
            t = i / n
            x = D * (0.12 + 0.76 * t)
            y = D * (0.52 + 0.28 * math.sin(math.pi * t) ** 0.95 - 0.04 * math.sin(2.0 * math.pi * t))
            pts.append((x, y))
        g.polygon(pts, fill=col + (248,))
        # Delicate darker central vein + side veins
        vein = tuple(max(0, int(c * 0.72)) for c in col) + (190,)
        g.line([(D * 0.08, D * 0.56), (D * 0.48, D * 0.50), (D * 0.82, D * 0.48)], fill=vein, width=max(2, D // 36), joint="curve")
        for f in (0.36, 0.56, 0.70):
            vx, vy = D * (0.12 + 0.76 * f), D * 0.50
            g.line([(vx, vy), (vx + D * 0.08, vy - D * 0.11)], fill=vein, width=max(1, D // 56))
            g.line([(vx, vy), (vx + D * 0.07, vy + D * 0.10)], fill=vein, width=max(1, D // 56))
    elif k == "petal":
        pts = []
        n = 32
        for i in range(n):
            th = 2.0 * math.pi * i / n
            # Soft asymmetric blossom petal teardrop
            rx = D * 0.24 * (1.0 + 0.12 * math.sin(th))
            ry = D * 0.42
            x = D * 0.50 + rx * math.sin(th) * (0.68 + 0.32 * math.cos(th * 0.5))
            y = D * 0.50 - ry * math.cos(th)
            pts.append((x, y))
        g.polygon(pts, fill=col + (242,))
        hi = tuple(min(255, int(c + (255 - c) * 0.30)) for c in col) + (110,)
        g.ellipse([D * 0.38, D * 0.22, D * 0.58, D * 0.54], fill=hi)
    elif k == "washi_tab":
        tw, th = int(D * 0.86), int(D * 0.36)
        x0, y0 = (D - tw) // 2, (D - th) // 2
        jag = max(4, th // 5)
        l_pts = [(x0 + float(rng.uniform(0, jag)), y0 + th * i / 8.0) for i in range(9)]
        r_pts = [(x0 + tw - float(rng.uniform(0, jag)), y0 + th * i / 8.0) for i in range(8, -1, -1)]
        g.polygon(l_pts + r_pts, fill=col + (188,))
        # Subtle sheen strip
        g.line([(x0 + jag, y0 + th * 0.22), (x0 + tw - jag, y0 + th * 0.22)], fill=(255, 255, 255, 55), width=max(2, th // 9))
        im = im.rotate(float(rng.uniform(-14.0, 14.0)), expand=False, resample=Image.BICUBIC)
    elif k == "smoke_puff":
        lobes = [
            (0.32, 0.56, 0.22),
            (0.50, 0.44, 0.27),
            (0.68, 0.55, 0.21),
            (0.42, 0.63, 0.20),
            (0.60, 0.62, 0.19),
        ]
        for lx, ly, lr in lobes:
            jx = float(rng.uniform(-0.03, 0.03))
            jy = float(rng.uniform(-0.03, 0.03))
            cx, cy, rr = D * (lx + jx), D * (ly + jy), D * lr
            g.ellipse([cx - rr, cy - rr, cx + rr, cy + rr], fill=col + (225,))
        hi = tuple(min(255, int(c + (255 - c) * 0.25)) for c in col) + (90,)
        g.ellipse([D * 0.34, D * 0.24, D * 0.62, D * 0.48], fill=hi)
    else:  # "spark" (4-point concave editorial starburst)
        cx, cy = D * 0.5, D * 0.5
        r_out = D * 0.44
        r_in = D * 0.11
        pts = []
        n_seg = 40
        for i in range(n_seg):
            th = 2.0 * math.pi * i / n_seg
            # Smooth concave 4-point star profile
            c4 = abs(math.cos(2.0 * th)) ** 2.6
            rr = r_in + (r_out - r_in) * c4
            pts.append((cx + rr * math.cos(th), cy + rr * math.sin(th)))
        g.polygon(pts, fill=col + (252,))

    # Subtle paper-print grain before 2x downsampling
    arr = np.asarray(im, dtype=np.float32)
    n_g = rng.normal(0.0, 3.5, (D, D, 1)).astype(np.float32)
    arr[..., :3] = np.clip(arr[..., :3] + n_g, 0, 255)
    im = Image.fromarray(arr.astype(np.uint8), "RGBA")
    return im.resize((sz, sz), Image.LANCZOS)
