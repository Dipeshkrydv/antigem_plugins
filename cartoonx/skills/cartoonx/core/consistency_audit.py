"""
Backend Subsystem 7: Consistency-Proof Visual Contact Sheet & Palette/Artifact Audit (v2.6.0).

Generates:
  1. `plans/consistency_contact_sheet.jpg` — native-aspect (9:16 portrait or 16:9 widescreen,
     zero face cropping!) contact sheet placing:
       - Row 1: Locked Pass-1 References (`STYLE_REF_01`, `CHAR_01..N`, `LOC_01..N`, `PROP_01..N`)
       - Rows 2+: Generated beat stills / keyframes / video first-frames with `#beat`,
         `@CHAR_XX/@LOC_XX` tags, and live Palette Coherence & Artifact Status badges (`OK 94%` / `DRIFT 58%`)
  2. `plans/consistency_report.json` — quantitative consistency proof report for Image-Only
     and Image+Video pipelines:
       - Scans `.png`, `.jpg`, `.jpeg`, `.webp`, `.mp4`, `.mov` across `references/`, `media/characters/`,
         `media/environments/`, `media/keyframes/`, and `media/clips/`
       - Computes RGB/luma/warmth coherence vs `STYLE_REF_01` & sequence median (0–100%)
       - Flags accidental split-panel collage leaks (strong center cross-seam detector)
       - Lists exact `flagged_beats` so only outlier scenes are surgically regenerated!
"""

from __future__ import annotations

import json
import shutil
import subprocess
import tempfile
from pathlib import Path
from typing import Any, Dict, List, Optional, Tuple

try:
    from PIL import Image, ImageDraw, ImageFont  # type: ignore

    HAS_PIL = True
except ImportError:
    HAS_PIL = False

try:
    import numpy as np  # type: ignore

    HAS_NP = True
except ImportError:
    HAS_NP = False

from .platform_env import find_font_file, resolve_clip_search_dirs, resolve_master_search_dirs

IMAGE_EXTS = (".png", ".jpg", ".jpeg", ".webp")
VIDEO_EXTS = (".mp4", ".mov", ".webm", ".mkv")


def _load_font(size: int) -> Any:
    if not HAS_PIL:
        return None
    for bname in ("Montserrat-Bold.ttf", "Manrope-Bold.ttf"):
        bfp = find_font_file(bname)
        if bfp:
            try:
                return ImageFont.truetype(str(bfp), size=size)
            except Exception:
                pass
    candidates = [
        Path("/system/fonts/Roboto-Bold.ttf"),
        Path("/usr/share/fonts/truetype/dejavu/DejaVuSans-Bold.ttf"),
        Path("/System/Library/Fonts/Helvetica.ttc"),
        Path("/System/Library/Fonts/Supplemental/Arial Bold.ttf"),
    ]
    for fp in candidates:
        if fp.exists():
            try:
                return ImageFont.truetype(str(fp), size=size)
            except Exception:
                continue
    return ImageFont.load_default()


def _find_first_existing(candidates: List[Path]) -> Optional[Path]:
    for p in candidates:
        if p.exists() and p.is_file() and p.stat().st_size > 1024:
            return p
    return None


def _find_ref_asset(project_dir: Path, stem_candidates: List[str], subdirs: Optional[List[str]] = None) -> Optional[Path]:
    raw_dirs = subdirs if subdirs is not None else resolve_master_search_dirs(project_dir)
    search_bases = [d if isinstance(d, Path) else (project_dir / str(d)) for d in raw_dirs]
    for base in search_bases:
        if not base.is_dir():
            continue
        for stem in stem_candidates:
            for ext in IMAGE_EXTS:
                cand = base / f"{stem}{ext}"
                if cand.exists() and cand.stat().st_size > 1024:
                    return cand
        # Prefix fallback (e.g. STYLE_REF_01_tubewell.jpg)
        for stem in stem_candidates:
            for ext in IMAGE_EXTS:
                matches = sorted(base.glob(f"{stem}_*{ext}"))
                for m in matches:
                    if m.is_file() and m.stat().st_size > 1024:
                        return m
    return None


def _extract_image_pil(media_path: Path, tmp_dir: Path) -> Optional["Image.Image"]:
    if not HAS_PIL or not media_path.exists():
        return None
    ext = media_path.suffix.lower()
    img_path = media_path
    if ext in VIDEO_EXTS:
        ffmpeg_bin = shutil.which("ffmpeg")
        if not ffmpeg_bin:
            return None
        out_jpg = tmp_dir / f"{media_path.stem}_f0.jpg"
        r = subprocess.run(
            [ffmpeg_bin, "-y", "-ss", "0.25", "-i", str(media_path), "-frames:v", "1", "-q:v", "3", str(out_jpg)],
            stdout=subprocess.DEVNULL,
            stderr=subprocess.DEVNULL,
        )
        if r.returncode != 0 or not out_jpg.exists():
            return None
        img_path = out_jpg
    try:
        return Image.open(img_path).convert("RGB")
    except Exception:
        return None


def _fit_thumbnail(im: "Image.Image", thumb_w: int, thumb_h: int) -> "Image.Image":
    src_w, src_h = im.size
    target_ratio = thumb_w / max(1, thumb_h)
    src_ratio = src_w / max(1, src_h)
    if src_ratio > target_ratio:
        new_w = int(round(src_h * target_ratio))
        x0 = (src_w - new_w) // 2
        im = im.crop((x0, 0, x0 + new_w, src_h))
    else:
        new_h = int(round(src_w / target_ratio))
        # Upper-weighted crop (35%) preserves heads/faces better than dead-center crop
        y0 = int(round((src_h - new_h) * 0.35))
        im = im.crop((0, y0, src_w, y0 + new_h))
    return im.resize((thumb_w, thumb_h), Image.Resampling.LANCZOS)


def _compute_image_signature(im: "Image.Image") -> Optional[Dict[str, Any]]:
    """Compute compact color-temperature, luminance, saturation, histogram, and split-grid artifact features.
    Works with numpy when available AND falls back cleanly to pure Pillow on minimal Android/Termux installs."""
    if not HAS_PIL or im is None:
        return None
    if not HAS_NP:
        small = im.resize((64, 64), Image.Resampling.BILINEAR).convert("RGB")
        px = list(small.getdata())
        n_px = max(1, len(px))
        r_vals = [p[0] / 255.0 for p in px]
        g_vals = [p[1] / 255.0 for p in px]
        b_vals = [p[2] / 255.0 for p in px]
        lumas = [0.299 * r + 0.587 * g + 0.114 * b for r, g, b in zip(r_vals, g_vals, b_vals)]
        sats = [((max(r, g, b) - min(r, g, b)) / max(r, g, b)) if max(r, g, b) > 1e-4 else 0.0 for r, g, b in zip(r_vals, g_vals, b_vals)]
        mean_l = sum(lumas) / n_px
        std_l = (sum((v - mean_l) ** 2 for v in lumas) / n_px) ** 0.5
        warmth = sum(r - b for r, b in zip(r_vals, b_vals)) / n_px
        mean_sat = sum(sats) / n_px
        hist = [0.0] * 36
        for r, g, b in zip(r_vals, g_vals, b_vals):
            hist[min(11, int(r * 12))] += 1.0
            hist[12 + min(11, int(g * 12))] += 1.0
            hist[24 + min(11, int(b * 12))] += 1.0
        h_sum = max(1.0, sum(hist))
        hist = [v / h_sum for v in hist]
        # Pure-PIL center cross-seam detector on 64x64 grid
        v_seam = sum(abs(lumas[y * 64 + 32] - lumas[y * 64 + 31]) for y in range(64)) / 64.0
        h_seam = sum(abs(lumas[32 * 64 + x] - lumas[31 * 64 + x]) for x in range(64)) / 64.0
        v_bg = (sum(abs(lumas[y * 64 + x] - lumas[y * 64 + x - 1]) for y in range(64) for x in range(22, 42)) / (64.0 * 20.0)) + 1e-4
        h_bg = (sum(abs(lumas[y * 64 + x] - lumas[(y - 1) * 64 + x]) for y in range(22, 42) for x in range(64)) / (20.0 * 64.0)) + 1e-4
        split_grid_suspect = (v_seam / v_bg > 3.6 and h_seam / h_bg > 3.6 and v_seam > 0.14 and h_seam > 0.14)
        return {
            "mean_rgb": [sum(r_vals) / n_px, sum(g_vals) / n_px, sum(b_vals) / n_px],
            "mean_luma": mean_l,
            "std_luma": std_l,
            "mean_sat": mean_sat,
            "warmth": warmth,
            "hist": hist,
            "split_grid_suspect": bool(split_grid_suspect),
        }
    small = im.resize((128, 128), Image.Resampling.BILINEAR)
    arr = np.asarray(small, dtype=np.float32) / 255.0
    r, g, b = arr[:, :, 0], arr[:, :, 1], arr[:, :, 2]
    luma = 0.299 * r + 0.587 * g + 0.114 * b
    mx = np.maximum(np.maximum(r, g), b)
    mn = np.minimum(np.minimum(r, g), b)
    sat = np.where(mx > 1e-4, (mx - mn) / np.maximum(mx, 1e-4), 0.0)
    warmth = float(np.mean(r - b))
    mean_rgb = [float(np.mean(r)), float(np.mean(g)), float(np.mean(b))]
    mean_luma = float(np.mean(luma))
    std_luma = float(np.std(luma))
    mean_sat = float(np.mean(sat))

    # 3-channel 12-bin normalized color histogram for perceptual palette similarity
    h_r, _ = np.histogram(r, bins=12, range=(0.0, 1.0))
    h_g, _ = np.histogram(g, bins=12, range=(0.0, 1.0))
    h_b, _ = np.histogram(b, bins=12, range=(0.0, 1.0))
    hist = np.concatenate([h_r, h_g, h_b]).astype(np.float32)
    hist /= max(1.0, float(np.sum(hist)))

    # Split-panel / 4-grid collage leak detector: compare center seam gradient against surrounding interior
    v_seam = float(np.mean(np.abs(luma[:, 64] - luma[:, 63])))
    h_seam = float(np.mean(np.abs(luma[64, :] - luma[63, :])))
    v_bg = float(np.mean(np.abs(np.diff(luma[:, 44:84], axis=1)))) + 1e-4
    h_bg = float(np.mean(np.abs(np.diff(luma[44:84, :], axis=0)))) + 1e-4
    split_grid_suspect = (v_seam / v_bg > 3.6 and h_seam / h_bg > 3.6 and v_seam > 0.14 and h_seam > 0.14)

    return {
        "mean_rgb": mean_rgb,
        "mean_luma": mean_luma,
        "std_luma": std_luma,
        "mean_sat": mean_sat,
        "warmth": warmth,
        "hist": hist,
        "split_grid_suspect": bool(split_grid_suspect),
    }


def _score_against_baseline(sig: Dict[str, Any], base_hist: Any, base_warmth: float, base_luma: float, base_sat: float) -> Tuple[float, List[str]]:
    """Return (0..100 coherence score, list of specific drift flags)."""
    if sig is None:
        return 100.0, []
    # Histogram intersection similarity (0..1) — works for both numpy arrays and pure-Python lists
    if HAS_NP and not isinstance(sig["hist"], list):
        hist_sim = float(np.sum(np.minimum(sig["hist"], base_hist)))
    else:
        hist_sim = float(sum(min(float(a), float(b)) for a, b in zip(sig["hist"], base_hist)))
    warmth_diff = abs(sig["warmth"] - base_warmth)
    luma_diff = abs(sig["mean_luma"] - base_luma)
    sat_diff = abs(sig["mean_sat"] - base_sat)

    # Weighted 0..100 visual coherence score (forgiving of intentional close-ups/night shifts, catches harsh palette breaks)
    score = 100.0 * (
        0.50 * min(1.0, hist_sim * 1.25)
        + 0.22 * max(0.0, 1.0 - warmth_diff * 2.4)
        + 0.16 * max(0.0, 1.0 - luma_diff * 2.0)
        + 0.12 * max(0.0, 1.0 - sat_diff * 2.2)
    )
    flags: List[str] = []
    if sig.get("split_grid_suspect"):
        flags.append("split_panel_collage_suspect")
        score = min(score, 52.0)
    if warmth_diff > 0.24:
        flags.append("color_temperature_drift")
    if luma_diff > 0.34:
        flags.append("exposure_jump")
    if sat_diff > 0.30:
        flags.append("saturation_drift")
    if sig["std_luma"] < 0.03:
        flags.append("near_blank_or_solid_frame")
        score = min(score, 40.0)
    return round(max(0.0, min(100.0, score)), 1), flags


def generate_consistency_contact_sheet(
    project_dir: Path,
    script_pkg: Dict[str, Any],
    output_path: Optional[Path] = None,
    max_beat_samples: int = 24,
) -> Dict[str, Any]:
    """Build native-aspect reference + beat visual consistency contact sheet & quantitative consistency_report.json."""
    if not HAS_PIL:
        return {"created": False, "reason": "Pillow (PIL) not installed"}

    out_path = output_path or (project_dir / "plans" / "consistency_contact_sheet.jpg")
    report_path = project_dir / "plans" / "consistency_report.json"
    aspect = str(script_pkg.get("aspect_ratio") or "16:9").strip()
    is_vert = aspect == "9:16"

    if is_vert:
        cols = 5
        tile_w, tile_h = 270, 480
    else:
        cols = 4
        tile_w, tile_h = 440, 248

    pad = 16
    hdr_h = 68
    lbl_h = 34

    ref_tiles: List[Tuple[str, Path, Tuple[int, int, int], str]] = []
    style_path = _find_ref_asset(
        project_dir,
        ["STYLE_REF_01", "STYLE_REF"],
    )
    if style_path:
        ref_tiles.append(("STYLE_REF_01 (MASTER STYLE)", style_path, (234, 179, 8), "STYLE_REF_01"))

    anchor_path = _find_ref_asset(project_dir, ["ANCHOR_SCENE_01"])
    if anchor_path and anchor_path != style_path:
        ref_tiles.append(("ANCHOR_SCENE_01 (WAVE-1)", anchor_path, (251, 146, 60), "ANCHOR_SCENE_01"))

    for c in script_pkg.get("character_bible", []):
        cid = str(c["id"]).upper()
        cp = _find_ref_asset(
            project_dir,
            [cid, f"{cid}_sheet", f"{cid}_portrait"],
        )
        if cp:
            ref_tiles.append((f"{cid} · {str(c.get('name', cid))[:20]}", cp, (56, 189, 248), cid))

    for l in script_pkg.get("environment_library", []):
        lid = str(l["id"]).upper()
        lp = _find_ref_asset(
            project_dir,
            [lid, f"{lid}_plate"],
        )
        if lp:
            ref_tiles.append((f"{lid} · {str(l.get('name', lid))[:20]}", lp, (52, 211, 153), lid))

    beats = script_pkg.get("beats", [])
    clip_dirs = resolve_clip_search_dirs(project_dir)
    kf_dir = project_dir / "media" / "keyframes"
    available_beats: List[Tuple[Dict[str, Any], Path]] = []
    for b in beats:
        bi = int(b["beat_index"])
        exp = str(b.get("expected_filename") or f"{bi:03d}_scene_{bi:03d}.png")
        stem = Path(exp).stem
        alt_stems = [stem, f"{bi:03d}_scene_{bi:03d}", f"scene_{bi:02d}", f"scene_{bi:03d}", f"{bi:02d}", f"S{bi:02d}"]
        cands: List[Path] = []
        for cdir in clip_dirs:
            cands.append(cdir / exp)
            for st in alt_stems:
                for ext in (*VIDEO_EXTS, *IMAGE_EXTS):
                    cands.append(cdir / f"{st}{ext}")
        cands.extend(kf_dir / f"{bi:03d}_scene_{bi:03d}_kf{ext}" for ext in IMAGE_EXTS)
        found = _find_first_existing(cands)
        if found:
            available_beats.append((b, found))

    if len(available_beats) > max_beat_samples:
        step = len(available_beats) / float(max_beat_samples)
        sampled_beats = [available_beats[min(len(available_beats) - 1, int(round(i * step)))] for i in range(max_beat_samples)]
    else:
        sampled_beats = available_beats

    if not ref_tiles and not sampled_beats:
        return {"created": False, "reason": "No reference or beat media files found yet"}

    # Extract images & run quantitative Palette/Luminance/Artifact coherence audit
    beat_scores: Dict[int, Tuple[float, List[str]]] = {}
    beat_report_rows: List[Dict[str, Any]] = []
    flagged_beats: List[Dict[str, Any]] = []
    overall_score = 100.0

    with tempfile.TemporaryDirectory(prefix="cartoonx_cs_") as tmp:
        tmp_dir = Path(tmp)
        ref_pils: Dict[str, Optional["Image.Image"]] = {}
        ref_sigs: Dict[str, Optional[Dict[str, Any]]] = {}
        for _, rpath, _, rid in ref_tiles:
            im = _extract_image_pil(rpath, tmp_dir)
            ref_pils[rid] = im
            ref_sigs[rid] = _compute_image_signature(im) if im is not None else None

        beat_pils: Dict[int, Optional["Image.Image"]] = {}
        beat_sigs: Dict[int, Optional[Dict[str, Any]]] = {}
        for b, bpath in sampled_beats:
            bi = int(b["beat_index"])
            im = _extract_image_pil(bpath, tmp_dir)
            beat_pils[bi] = im
            beat_sigs[bi] = _compute_image_signature(im) if im is not None else None

        # Compute baseline signature from STYLE_REF_01 + median of generated beats (handles both numpy & pure-PIL)
        valid_sigs = [s for s in beat_sigs.values() if s is not None]
        style_sig = ref_sigs.get("STYLE_REF_01")
        if valid_sigs:
            if HAS_NP and not isinstance(valid_sigs[0]["hist"], list):
                med_hist: Any = np.median(np.stack([s["hist"] for s in valid_sigs], axis=0), axis=0)
                med_hist /= max(1e-5, float(np.sum(med_hist)))
                med_warmth = float(np.median([s["warmth"] for s in valid_sigs]))
                med_luma = float(np.median([s["mean_luma"] for s in valid_sigs]))
                med_sat = float(np.median([s["mean_sat"] for s in valid_sigs]))
                if style_sig is not None:
                    base_hist: Any = 0.45 * style_sig["hist"] + 0.55 * med_hist
                    base_hist /= max(1e-5, float(np.sum(base_hist)))
                    base_warmth = 0.45 * style_sig["warmth"] + 0.55 * med_warmth
                    base_luma = 0.45 * style_sig["mean_luma"] + 0.55 * med_luma
                    base_sat = 0.45 * style_sig["mean_sat"] + 0.55 * med_sat
                else:
                    base_hist, base_warmth, base_luma, base_sat = med_hist, med_warmth, med_luma, med_sat
            else:
                def _med(vals: List[float]) -> float:
                    sv = sorted(vals)
                    return sv[len(sv) // 2]
                hlen = len(valid_sigs[0]["hist"])
                med_h = [_med([float(s["hist"][k]) for s in valid_sigs]) for k in range(hlen)]
                mh_sum = max(1e-5, sum(med_h))
                med_h = [v / mh_sum for v in med_h]
                med_warmth = _med([float(s["warmth"]) for s in valid_sigs])
                med_luma = _med([float(s["mean_luma"]) for s in valid_sigs])
                med_sat = _med([float(s["mean_sat"]) for s in valid_sigs])
                if style_sig is not None:
                    bh = [0.45 * float(style_sig["hist"][k]) + 0.55 * med_h[k] for k in range(hlen)]
                    bh_sum = max(1e-5, sum(bh))
                    base_hist = [v / bh_sum for v in bh]
                    base_warmth = 0.45 * float(style_sig["warmth"]) + 0.55 * med_warmth
                    base_luma = 0.45 * float(style_sig["mean_luma"]) + 0.55 * med_luma
                    base_sat = 0.45 * float(style_sig["mean_sat"]) + 0.55 * med_sat
                else:
                    base_hist, base_warmth, base_luma, base_sat = med_h, med_warmth, med_luma, med_sat

            _MOTIVATED_DARK_KWS = (
                "night", "midnight", "rain", "storm", "monsoon",
                "nocturnal", "flashback", "dark", "silhouette", "dusk",
            )
            beat_needs_regen: Dict[int, bool] = {}
            scores_list: List[float] = []
            for b, bpath in sampled_beats:
                bi = int(b["beat_index"])
                sig = beat_sigs.get(bi)
                sc, flags = _score_against_baseline(sig, base_hist, base_warmth, base_luma, base_sat)
                mood_blob = f"{b.get('lighting_mood', '')} {b.get('visual_action', '')} {b.get('shot_title', '')}".lower()
                is_motivated_dark = any(k in mood_blob for k in _MOTIVATED_DARK_KWS)
                min_thresh = 54.0 if is_motivated_dark else 62.0
                if is_motivated_dark and min_thresh <= sc < 62.0:
                    flags = [f for f in flags if f not in ("exposure_jump", "color_temperature_drift")]
                    flags.append("motivated_night_or_rain_shift_ok")
                beat_scores[bi] = (sc, flags)
                scores_list.append(sc)
                needs_regen = bool(
                    sc < min_thresh
                    or "split_panel_collage_suspect" in flags
                    or "near_blank_or_solid_frame" in flags
                )
                beat_needs_regen[bi] = needs_regen
                row = {
                    "beat_index": bi,
                    "file": bpath.name,
                    "scene_refs": b.get("scene_refs") or b.get("character_refs") or [],
                    "coherence_score": sc,
                    "flags": flags,
                    "needs_regeneration": needs_regen,
                }
                beat_report_rows.append(row)
                if row["needs_regeneration"]:
                    flagged_beats.append(row)
            if scores_list:
                overall_score = round(sum(scores_list) / len(scores_list), 1)
        else:
            beat_needs_regen = {}

        beat_tiles: List[Tuple[str, Optional["Image.Image"], Tuple[int, int, int], str]] = []
        for b, bpath in sampled_beats:
            bi = int(b["beat_index"])
            refs = ",".join(b.get("scene_refs") or b.get("character_refs") or ["STYLE_REF_01"])
            sc, flags = beat_scores.get(bi, (100.0, []))
            is_bad = beat_needs_regen.get(bi, sc < 62.0 or "split_panel_collage_suspect" in flags)
            accent = (248, 113, 113) if is_bad else ((250, 204, 21) if sc < 74.0 else (52, 211, 153))
            tag_sc = f"DRIFT {sc:.0f}%" if is_bad else f"OK {sc:.0f}%"
            badge = f"#{bi:03d} [{tag_sc}] {refs[:24]}"
            beat_tiles.append((badge, beat_pils.get(bi), accent, bpath.name))

        all_sections: List[Tuple[str, List[Tuple[str, Optional["Image.Image"], Tuple[int, int, int], str]]]] = []
        if ref_tiles:
            all_sections.append((
                "PASS 1 — LOCKED STYLE, CHARACTER & LOCATION REFERENCES",
                [(lbl, ref_pils.get(rid), acc, rpath.name) for lbl, rpath, acc, rid in ref_tiles],
            ))
        if beat_tiles:
            all_sections.append((
                f"GENERATED BEATS CONSISTENCY AUDIT ({len(beat_tiles)} of {len(beats)} beats · Avg Coherence: {overall_score:.1f}% · Flagged: {len(flagged_beats)})",
                beat_tiles,
            ))

        sec_hdr_h = 38
        total_h = hdr_h + pad
        for _, items in all_sections:
            rows = (len(items) + cols - 1) // cols
            total_h += sec_hdr_h + rows * (tile_h + lbl_h + pad) + pad
        total_w = cols * tile_w + (cols + 1) * pad

        sheet = Image.new("RGB", (total_w, total_h), (11, 14, 21))
        draw = ImageDraw.Draw(sheet)
        f_title = _load_font(17 if is_vert else 22)
        f_sec = _load_font(15)
        f_lbl = _load_font(12 if is_vert else 13)

        topic = str(script_pkg.get("topic", "Documentary"))[:34 if is_vert else 48]
        style = str(script_pkg.get("visual_style", "pixar_3d_cartoon"))
        pipe = str(script_pkg.get("generation_pipeline", "image_plus_video"))
        draw.rectangle([0, 0, total_w, hdr_h], fill=(17, 22, 33))
        draw.text(
            (pad, 22),
            f"DEEPDOC CONSISTENCY PROOF  |  {topic}  |  {pipe} ({aspect})  |  {style}  |  coherence={overall_score:.1f}%",
            font=f_title,
            fill=(248, 250, 252),
        )

        y_cur = hdr_h + pad
        rendered_count = 0
        for sec_title, items in all_sections:
            draw.text((pad, y_cur + 7), sec_title, font=f_sec, fill=(234, 179, 8))
            y_cur += sec_hdr_h
            for idx, (label, pil_im, accent, fname) in enumerate(items):
                r_idx = idx // cols
                c_idx = idx % cols
                tx = pad + c_idx * (tile_w + pad)
                ty = y_cur + r_idx * (tile_h + lbl_h + pad)
                draw.rectangle([tx - 1, ty - 1, tx + tile_w + 1, ty + tile_h + lbl_h + 1], fill=(22, 28, 42), outline=(45, 56, 78))
                if pil_im is not None:
                    sheet.paste(_fit_thumbnail(pil_im, tile_w, tile_h), (tx, ty))
                    rendered_count += 1
                else:
                    draw.text((tx + 12, ty + tile_h // 2 - 8), f"UNREADABLE: {fname[:24]}", font=f_lbl, fill=(248, 113, 113))
                draw.rectangle([tx, ty + tile_h, tx + tile_w, ty + tile_h + lbl_h], fill=(15, 20, 30))
                draw.rectangle([tx, ty + tile_h, tx + 5, ty + tile_h + lbl_h], fill=accent)
                draw.text((tx + 10, ty + tile_h + 9), label[:40 if is_vert else 54], font=f_lbl, fill=(241, 245, 249))
            rows = (len(items) + cols - 1) // cols
            y_cur += rows * (tile_h + lbl_h + pad) + pad

        out_path.parent.mkdir(parents=True, exist_ok=True)
        sheet.save(out_path, format="JPEG", quality=88)

    report = {
        "schema": "cartoonx-consistency-report/v1",
        "aspect_ratio": aspect,
        "generation_pipeline": script_pkg.get("generation_pipeline", "image_plus_video"),
        "references_shown": len(ref_tiles),
        "beats_audited": len(beat_report_rows),
        "overall_coherence_score": overall_score,
        "flagged_count": len(flagged_beats),
        "consistency_proof_passed": len(flagged_beats) == 0 and overall_score >= 70.0,
        "flagged_beats": flagged_beats,
        "beats": beat_report_rows,
        "contact_sheet_path": str(out_path.resolve()),
    }
    report_path.parent.mkdir(parents=True, exist_ok=True)
    report_path.write_text(json.dumps(report, indent=2, ensure_ascii=False), encoding="utf-8")

    return {
        "created": True,
        "path": str(out_path.resolve()),
        "report_path": str(report_path.resolve()),
        "references_shown": len(ref_tiles),
        "beats_shown": len(sampled_beats),
        "tiles_rendered": rendered_count,
        "overall_coherence_score": overall_score,
        "flagged_count": len(flagged_beats),
        "consistency_proof_passed": report["consistency_proof_passed"],
    }
