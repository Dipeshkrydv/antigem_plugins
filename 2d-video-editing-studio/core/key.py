# -*- coding: utf-8 -*-
"""Chroma-key the fixed magenta background off a Flow element and write a
transparent PNG, OR pass through native transparent PNGs (e.g., from Nano
Banana 3 direct v1beta API `background="transparent"`).

Why magenta and not white: white keying can only remove background that is
connected to the image border, so an enclosed white region is ambiguous -- the
phone's screen must stay, the hourglass frame's gaps must go, and nothing in
the pixels says which is which. A background colour the object never contains
removes that ambiguity: every magenta pixel is background, inside or outside.

usage:  python key.py <src_dir> <dst_dir>
        python key.py --qc <src_dir>
        python key.py --demo
"""
from __future__ import annotations

import os
import sys
from typing import Tuple, Union

import numpy as np
from PIL import Image
from scipy import ndimage

# "Magenta-ness": how far red AND blue both sit above green. Pure magenta
# scores 255. Every colour in the VOX palette scores at or below zero --
# cream -12, coral -15, muted blue -36, terracotta -34, black/grey/white 0 --
# so this separates background from subject far more cleanly than Euclidean
# distance to the key colour, which was still passing dark magenta JPEG fringe
# through and despilling it into a navy outline.
KEY_HI = 40.0    # at or above this, it is background
KEY_LO = -15.0   # at or below this, it is subject

# Saturation gate, calibrated PER IMAGE.
SAT_HI_FRAC = 0.85   # at this fraction of the measured background saturation, background
SAT_LO_FRAC = 0.45   # below this fraction, subject

REDO_OVER = 2.5      # b2 1.57, b3 1.48 -- the ones judged perfect sit well under this
MIN_FILE_BYTES = 512
_IMG_EXTS = {".png", ".jpg", ".jpeg", ".webp"}


def _load_drop_specks():
    try:
        from core.cutout import drop_specks
    except ImportError:
        from cutout import drop_specks
    return drop_specks


def _load_cutout():
    try:
        from core.cutout import cutout
    except ImportError:
        from cutout import cutout
    return cutout


def _open_image(src: Union[str, os.PathLike, Image.Image]) -> Image.Image:
    if isinstance(src, Image.Image):
        return src
    return Image.open(src)


def _check_file_size(src: Union[str, os.PathLike, Image.Image]) -> None:
    if isinstance(src, Image.Image):
        return
    path = os.fspath(src)
    if not os.path.isfile(path):
        raise FileNotFoundError(f"Missing image file for keying: {path}")
    fsize = os.path.getsize(path)
    if fsize <= MIN_FILE_BYTES:
        raise ValueError(f"Refusing to key stub/empty image ({fsize} bytes <= {MIN_FILE_BYTES}): {path}")


def magentaness(a: np.ndarray) -> np.ndarray:
    r, g, b = a[..., 0], a[..., 1], a[..., 2]
    return np.minimum(r, b) - g


def _border_ring_1d(arr2d: np.ndarray) -> np.ndarray:
    """Return 1px perimeter pixels without double-counting corners."""
    h, w = arr2d.shape[:2]
    if h == 0 or w == 0:
        return np.empty((0,), dtype=arr2d.dtype)
    if h == 1:
        return arr2d[0, :]
    if w == 1:
        return arr2d[:, 0]
    if h == 2:
        return np.concatenate([arr2d[0, :], arr2d[-1, :]])
    return np.concatenate([arr2d[0, :], arr2d[-1, :], arr2d[1:-1, 0], arr2d[1:-1, -1]])


def is_transparent_png(src: Union[str, os.PathLike, Image.Image]) -> bool:
    """True when `src` already carries native alpha with a transparent 1px border (> 70% alpha < 16)."""
    im = _open_image(src)
    if im.mode not in ("RGBA", "LA") and "transparency" not in im.info:
        return False
    rgba = im.convert("RGBA")
    alpha = np.asarray(rgba)[..., 3]
    if alpha.size == 0:
        return False
    border_alpha = _border_ring_1d(alpha)
    return bool((border_alpha < 16).mean() > 0.70)


def border_alpha_ok(
    img: Union[str, os.PathLike, Image.Image],
    max_opaque_frac: float = 0.50,
    warn: bool = True,
    name: str = "",
) -> bool:
    """Post-key QC gate: fails and warns if > 50% of the 1px output perimeter has alpha > 8."""
    im = _open_image(img).convert("RGBA")
    alpha = np.asarray(im)[..., 3]
    if alpha.size == 0:
        return False
    perim = _border_ring_1d(alpha)
    opaque_frac = float((perim > 8).mean())
    if opaque_frac > max_opaque_frac:
        if warn:
            tag = f" ({name})" if name else ""
            print(
                f"  ⚠ key QC warning{tag}: {opaque_frac * 100:.1f}% of 1px output perimeter "
                f"has alpha > 8 (possible failed chroma-key)",
                file=sys.stderr,
            )
        return False
    return True


def unmark_sparkle_bg(src: Union[str, os.PathLike, Image.Image]) -> Image.Image:
    """Safely remove an isolated bottom-right AI sparkle watermark on uniform/transparent corners.

    Uses a proportional corner ROI (~7.5% of shorter side, capped at <= 8.5% of width/height)
    and verifies the surrounding top/left collar is uniform background with NO subject touching
    the ROI entrance. Safe on 512px/1K/2K/4K images and NEVER destroys cropped subjects.
    """
    im = _open_image(src)
    has_alpha = im.mode in ("RGBA", "LA") or "transparency" in im.info
    w, h = im.size
    if w < 64 or h < 64:
        return im.copy()

    box = max(16, min(int(round(min(w, h) * 0.075)), int(round(w * 0.085)), int(round(h * 0.085))))
    collar_w = max(2, min(6, box // 8))
    y0 = h - box
    x0 = w - box
    if y0 < collar_w or x0 < collar_w:
        return im.copy()

    if has_alpha:
        rgba = im.convert("RGBA")
        arr = np.asarray(rgba).copy()
        top_c = arr[y0 - collar_w:y0, x0:w, 3]
        left_c = arr[y0:h, x0 - collar_w:x0, 3]
        collar_a = np.concatenate([top_c.ravel(), left_c.ravel()])
        if (collar_a < 16).mean() > 0.90:
            roi_a = arr[y0:h, x0:w, 3]
            fg = roi_a >= 16
            if not fg.any():
                return rgba
            lbl, n = ndimage.label(fg)
            erase = np.zeros_like(fg)
            roi_area = float(roi_a.size)
            for idx in range(1, n + 1):
                comp = lbl == idx
                # If a component touches the top or left boundary of the corner ROI, it belongs to the subject.
                if comp[0, :].any() or comp[:, 0].any():
                    continue
                area = int(comp.sum())
                if 4 <= area <= 0.45 * roi_area:
                    erase |= comp
            if erase.any():
                erase_dil = ndimage.binary_dilation(erase, iterations=1)
                erase_dil[0, :] = False
                erase_dil[:, 0] = False
                roi = arr[y0:h, x0:w]
                roi[erase_dil] = (0, 0, 0, 0)
                arr[y0:h, x0:w] = roi
            return Image.fromarray(arr)

    rgb_im = im.convert("RGB")
    arr = np.asarray(rgb_im).astype(np.float32)
    top_c = arr[y0 - collar_w:y0, x0:w].reshape(-1, 3)
    left_c = arr[y0:h, x0 - collar_w:x0].reshape(-1, 3)
    collar = np.concatenate([top_c, left_c], axis=0)
    collar_std = float(collar.std(axis=0).max())
    collar_mg = magentaness(collar)
    collar_is_magenta = bool((collar_mg > KEY_HI).mean() > 0.85)
    # Require a smooth/uniform background collar; never touch textured scenes or cropped subjects
    if not collar_is_magenta and collar_std > 22.0:
        return im.copy()

    bg_med = np.median(collar, axis=0)
    roi = arr[y0:h, x0:w]
    dist = np.sqrt(np.sum((roi - bg_med.reshape(1, 1, 3)) ** 2, axis=-1))
    if collar_is_magenta:
        diff = (magentaness(roi) < KEY_HI) | (dist > 34.0)
    else:
        diff = dist > max(26.0, collar_std * 2.5)

    if not diff.any():
        return im.copy()

    lbl, n = ndimage.label(diff)
    erase = np.zeros_like(diff)
    roi_area = float(diff.size)
    for idx in range(1, n + 1):
        comp = lbl == idx
        if comp[0, :].any() or comp[:, 0].any():
            continue
        area = int(comp.sum())
        if 4 <= area <= 0.45 * roi_area:
            erase |= comp

    if not erase.any():
        return im.copy()

    erase_dil = ndimage.binary_dilation(erase, iterations=2)
    erase_dil[0, :] = False
    erase_dil[:, 0] = False
    out_arr = np.asarray(im.convert("RGBA" if has_alpha else "RGB")).copy()
    fill_rgb = np.clip(np.round(bg_med), 0, 255).astype(np.uint8)
    sub = out_arr[y0:h, x0:w]
    if has_alpha:
        sub[erase_dil, :3] = fill_rgb
    else:
        sub[erase_dil] = fill_rgb
    out_arr[y0:h, x0:w] = sub
    return Image.fromarray(out_arr)


def _crop_with_pad(img: Image.Image, pad: int) -> Image.Image:
    bb = img.getbbox()
    if not bb:
        return img
    x0, y0, x1, y1 = bb
    return img.crop((
        max(0, x0 - pad),
        max(0, y0 - pad),
        min(img.width, x1 + pad),
        min(img.height, y1 + pad),
    ))


def key(src: Union[str, os.PathLike, Image.Image], pad: int = 10, crop: bool = True) -> Image.Image:
    clean_src = unmark_sparkle_bg(_open_image(src))
    im = clean_src.convert("RGB")
    a = np.asarray(im).astype(float)

    mg = magentaness(a)

    # ---- unmixing key -------------------------------------------------------
    # Solve composite C = alpha*F + (1-alpha)*B against the image's own measured
    # border magenta colour so washed-out magenta and 4:2:0 JPEG fringes unmix cleanly.
    ring = np.concatenate([a[0], a[-1], a[:, 0], a[:, -1]])
    ring_sel = magentaness(ring.astype(float)) > KEY_HI
    B = np.median(ring[ring_sel], axis=0) if ring_sel.any() else np.array([255.0, 0.0, 255.0])
    mg_b = max(float(magentaness(B.reshape(1, 1, 3))[0, 0]), 1.0)
    alpha = np.clip(1.0 - mg / mg_b, 0.0, 1.0)

    # Topological reachability + color distance discriminator:
    # Outer background connects to borders via magenta/near-magenta pixels;
    # enclosed holes closely match B (dist < 45, mg > 110); interior pink/red stays opaque.
    dist_B = np.sqrt(np.sum((a - B) ** 2, axis=-1))
    h_im, w_im = a.shape[:2]
    border_mask = np.zeros((h_im, w_im), dtype=bool)
    border_mask[0, :] = border_mask[-1, :] = border_mask[:, 0] = border_mask[:, -1] = True
    is_magenta_path = (mg > 12) | (dist_B < 55)
    outer_bg = ndimage.binary_dilation(border_mask, mask=is_magenta_path, iterations=-1)
    is_inner_hole = ~outer_bg & (dist_B < 45) & (mg > 110)
    alpha = np.where(outer_bg, alpha, np.where(is_inner_hole, 0.0, 1.0))

    drop_specks = _load_drop_specks()
    alpha = drop_specks(alpha)

    # Recover true foreground colour F = (C - (1-alpha)*B) / alpha
    safe = np.maximum(alpha, 0.25)[..., None]
    F = (a - (1.0 - alpha)[..., None] * B.reshape(1, 1, 3)) / safe

    # Colour extension + isolated DCT ringing speck removal
    Yf = (F * np.array([0.299, 0.587, 0.114])).sum(axis=2)
    pale = (Yf > 150) & ((F.max(axis=2) - F.min(axis=2)) < 60)
    lbl, k = ndimage.label(pale)
    ring_specks = np.zeros_like(pale)
    if k:
        sizes = ndimage.sum(pale, lbl, range(1, k + 1))
        ring_specks = np.isin(lbl, 1 + np.flatnonzero(sizes <= 20))

    conf = (alpha > 0.70) & ~ring_specks
    if conf.any():
        idx = ndimage.distance_transform_edt(~conf, return_indices=True)[1]
        F = np.where(conf[..., None], F, F[idx[0], idx[1]])
    out = np.clip(F, 0, 255)

    # Smoothstep edge tightening (anti-aliased, crisp border)
    al = np.clip((alpha - 0.30) / 0.40, 0.0, 1.0)
    al = al * al * (3.0 - 2.0 * al)

    img = Image.fromarray(
        np.dstack([out.astype(np.uint8), (al * 255.0).astype(np.uint8)])
    )

    if crop:
        img = _crop_with_pad(img, pad)
    return img


def _passthrough_transparent(src: Union[str, os.PathLike, Image.Image], pad: int = 10) -> Image.Image:
    """Clean native RGBA transparent PNGs without chroma keying."""
    im = unmark_sparkle_bg(_open_image(src)).convert("RGBA")
    arr = np.asarray(im).copy()
    alpha_u8 = arr[..., 3]
    alpha_u8[alpha_u8 < 16] = 0
    drop_specks = _load_drop_specks()
    kept = drop_specks(alpha_u8.astype(np.float32) / 255.0)
    arr[..., 3] = np.where(kept > 0.0, alpha_u8, 0).astype(np.uint8)
    img = Image.fromarray(arr)
    return _crop_with_pad(img, pad)


def coverage(p: Union[str, os.PathLike, Image.Image]) -> float:
    """Fraction of the frame that survived the key -- a quick sanity number."""
    a = np.asarray(_open_image(p).convert("RGBA"))[..., 3]
    return float((a > 128).mean())


def bleed(src: Union[str, os.PathLike, Image.Image]) -> float:
    """How much of the frame is caught in the magenta bleed band -- neither
    clean background nor clean subject. Native transparent PNGs score 0.0%."""
    if is_transparent_png(src):
        return 0.0
    a = np.asarray(_open_image(src).convert("RGB")).astype(float)
    ring = np.concatenate([a[0], a[-1], a[:, 0], a[:, -1]])
    sel = magentaness(ring.astype(float)) > KEY_HI
    if not sel.any():
        return float("inf")                      # came back on white: redo
    mgb = float(magentaness(np.median(ring[sel], axis=0).reshape(1, 1, 3))[0, 0])
    mg = magentaness(a)
    return float(((mg > 20) & (mg < mgb * 0.85)).mean() * 100.0)


def bg_is_magenta(src: Union[str, os.PathLike, Image.Image]) -> bool:
    """Judge from the border ring, not the whole frame."""
    a = np.asarray(_open_image(src).convert("RGB")).astype(float)
    mg = magentaness(a)
    ring = np.concatenate([mg[0], mg[-1], mg[:, 0], mg[:, -1]])
    return bool(np.median(ring) > KEY_HI)


def extract(src: Union[str, os.PathLike], pad: int = 10) -> Tuple[Image.Image, str]:
    """Extract a clean RGBA cutout from native transparent PNG, magenta key, or white fallback."""
    _check_file_size(src)
    label = os.path.basename(os.fspath(src))
    if is_transparent_png(src):
        img = _passthrough_transparent(src, pad=pad)
        border_alpha_ok(img, warn=True, name=label)
        return img, "transparent"
    if bg_is_magenta(src):
        img = key(src, pad=pad)
        border_alpha_ok(img, warn=True, name=label)
        return img, "magenta"
    cutout = _load_cutout()
    img = cutout(src, pad=pad)
    border_alpha_ok(img, warn=True, name=label)
    return img, "white"


def demo() -> None:
    """Verify magenta key, enclosed panel/hole handling, native transparent passthrough,
    proportional corner sparkle removal, and border_alpha_ok QC gate."""
    from PIL import ImageDraw

    here = os.path.dirname(os.path.abspath(__file__))
    # 1. Magenta key with enclosed cream panel + enclosed magenta gap + corner sparkle
    im = Image.new("RGB", (400, 400), (255, 0, 255))
    d = ImageDraw.Draw(im)
    d.rectangle((80, 60, 320, 340), fill=(40, 48, 62))        # dark body
    d.rectangle((110, 95, 290, 250), fill=(244, 240, 228))    # cream screen: KEEP
    d.rectangle((150, 275, 250, 315), fill=(255, 0, 255))     # cut-out gap: DROP
    d.polygon([(386, 378), (390, 386), (386, 394), (382, 386)], fill=(240, 240, 240))  # sparkle
    p = os.path.join(here, "_keydemo.png")
    im.save(p)
    try:
        out_img = key(p, crop=False)
        a = np.asarray(out_img)[..., 3]
        assert a[170, 200] > 200, "enclosed cream panel must stay opaque"
        assert a[200, 20] < 40, "outside the object must be transparent"
        gap = int(a[295, 200])
        assert gap < 40, f"enclosed magenta gap must key out, got alpha {gap}"
        body = int(a[80, 200])
        assert body > 200, f"dark body must stay opaque, got {body}"
        assert int(a[386, 386]) < 20, "isolated corner sparkle must be removed"
        assert border_alpha_ok(out_img, warn=False), "clean keyed border must pass QC"
    finally:
        if os.path.exists(p):
            os.remove(p)

    # 2. Native transparent PNG passthrough
    tp = os.path.join(here, "_keydemo_rgba.png")
    rgba = Image.new("RGBA", (320, 320), (0, 0, 0, 0))
    dt = ImageDraw.Draw(rgba)
    dt.ellipse((60, 60, 260, 260), fill=(245, 183, 0, 255))
    # sprinkle sparse near-zero alpha noise (<16)
    arr_t = np.asarray(rgba).copy()
    arr_t[5:25, 5:25, 3] = 9
    Image.fromarray(arr_t).save(tp)
    try:
        t_img, how = extract(tp, pad=10)
        assert how == "transparent", f"expected transparent passthrough, got {how}"
        assert border_alpha_ok(t_img, warn=False), "transparent passthrough must pass border QC"
    finally:
        if os.path.exists(tp):
            os.remove(tp)

    # 3. Cropped subject corner safety check (unmark_sparkle_bg must NOT destroy real subject in corner)
    cropped = Image.new("RGB", (300, 300), (20, 40, 80))
    dc = ImageDraw.Draw(cropped)
    dc.rectangle((180, 180, 299, 299), fill=(210, 160, 90))
    cleaned_crop = unmark_sparkle_bg(cropped)
    assert np.asarray(cleaned_crop)[290, 290, 0] == 210, "cropped subject corner must stay untouched"

    # 4. Failed key caught by border_alpha_ok
    bad_key = Image.new("RGBA", (200, 200), (120, 120, 120, 255))
    assert not border_alpha_ok(bad_key, warn=False), "opaque border must fail border_alpha_ok"

    print("key demo OK - magenta key, inner hole, sparkle cleanup, transparent passthrough & border QC verified")


def _iter_images(src_dir: str):
    out = []
    if not os.path.isdir(src_dir):
        return out
    for fn in sorted(os.listdir(src_dir)):
        ext = os.path.splitext(fn)[1].lower()
        if ext in _IMG_EXTS:
            full = os.path.join(src_dir, fn)
            if os.path.isfile(full):
                out.append(full)
    return out


def process_single_key(item):
    f, dst, pad = item
    o = os.path.join(dst, os.path.splitext(os.path.basename(f))[0] + ".png")
    img, how = extract(f, pad=pad)
    img.save(o)
    cov = coverage(o) * 100.0
    return how, os.path.basename(o), cov


if __name__ == "__main__":
    if "--demo" in sys.argv:
        demo()
        raise SystemExit
    if "--qc" in sys.argv:
        src = sys.argv[sys.argv.index("--qc") + 1]
        imgs = _iter_images(src)
        bad = []
        for f in imgs:
            if os.path.getsize(f) <= MIN_FILE_BYTES:
                bad.append((float("inf"), os.path.basename(f) + " (stub <= 512B)"))
                continue
            s = bleed(f)
            if s > REDO_OVER:
                bad.append((s, os.path.basename(f)))
        for s, n in sorted(bad, reverse=True):
            label = "white" if s == float("inf") else f"{s:.2f}%"
            print(f"REDO {label:>6s}  {n}")
        print(f"{len(bad)} of {len(imgs)} need regenerating")
        raise SystemExit
    src, dst = sys.argv[1], sys.argv[2]
    if os.path.isfile(src):
        os.makedirs(os.path.dirname(os.path.abspath(dst)) or ".", exist_ok=True)
        out_path = dst if dst.lower().endswith(".png") else os.path.join(dst, os.path.splitext(os.path.basename(src))[0] + ".png")
        os.makedirs(os.path.dirname(os.path.abspath(out_path)) or ".", exist_ok=True)
        out_im = key(src, pad=10)
        out_im.save(out_path)
        print(f"{'keyed':<11s} {os.path.basename(out_path):<44s} {coverage(out_path)*100.0:.1f}% kept", flush=True)
        raise SystemExit
    os.makedirs(dst, exist_ok=True)
    files = [f for f in _iter_images(src) if os.path.getsize(f) > MIN_FILE_BYTES]
    items = [(f, dst, 10) for f in files]

    import concurrent.futures
    workers = min(4, os.cpu_count() or 2)
    print(f"Parallel Chroma-Keying {len(items)} assets using {workers} CPU workers...")
    with concurrent.futures.ProcessPoolExecutor(max_workers=workers) as executor:
        for how, name, cov in executor.map(process_single_key, items):
            print(f"{how:<11s} {name[:44]:<44s} {cov:.1f}% kept", flush=True)
