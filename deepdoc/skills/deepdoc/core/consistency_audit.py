"""
Backend Subsystem 7: AniDoc Visual Consistency Contact Sheet & Pre-Render Audit.

Generates a labeled visual contact sheet (`plans/consistency_contact_sheet.jpg`) placing:
  - Row 1: Pass-1 Reference Anchors (`STYLE_REF_01`, `CHAR_01..N`, `LOC_01..N`)
  - Rows 2+: Sampled beat keyframes / extracted first frames of video clips with `#beat`,
    `@CHAR_XX`, and `@LOC_XX` badges

Allows the director agent (`read_file`) and user to inspect 100% face, character,
wardrobe, line-weight, and location consistency side-by-side BEFORE FFmpeg rendering.
"""

from __future__ import annotations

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


def _load_font(size: int) -> Any:
    if not HAS_PIL:
        return None
    candidates = [
        Path.home() / "Library" / "Fonts" / "Montserrat-Bold.ttf",
        Path.home() / "Library" / "Fonts" / "Manrope-Bold.ttf",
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


def _load_media_thumbnail(media_path: Path, thumb_w: int, thumb_h: int, tmp_dir: Path) -> Optional["Image.Image"]:
    if not HAS_PIL or not media_path.exists():
        return None
    ext = media_path.suffix.lower()
    img_path = media_path
    if ext in (".mp4", ".mov", ".webm", ".mkv"):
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
        im = Image.open(img_path).convert("RGB")
        # Center-crop to target aspect before resizing
        src_w, src_h = im.size
        target_ratio = thumb_w / max(1, thumb_h)
        src_ratio = src_w / max(1, src_h)
        if src_ratio > target_ratio:
            new_w = int(round(src_h * target_ratio))
            x0 = (src_w - new_w) // 2
            im = im.crop((x0, 0, x0 + new_w, src_h))
        else:
            new_h = int(round(src_w / target_ratio))
            y0 = (src_h - new_h) // 2
            im = im.crop((0, y0, src_w, y0 + new_h))
        return im.resize((thumb_w, thumb_h), Image.Resampling.LANCZOS)
    except Exception:
        return None


def generate_consistency_contact_sheet(
    project_dir: Path,
    script_pkg: Dict[str, Any],
    output_path: Optional[Path] = None,
    max_beat_samples: int = 24,
) -> Dict[str, Any]:
    """Build a side-by-side reference + beat visual consistency contact sheet."""
    if not HAS_PIL:
        return {"created": False, "reason": "Pillow (PIL) not installed"}

    out_path = output_path or (project_dir / "plans" / "consistency_contact_sheet.jpg")
    cols = 4
    tile_w, tile_h = 440, 248
    pad = 16
    hdr_h = 64
    lbl_h = 30

    ref_tiles: List[Tuple[str, Path, Tuple[int, int, int]]] = []
    # Collect STYLE_REF_01, CHAR_XX, LOC_XX files
    style_cands = [
        project_dir / "media" / "environments" / "STYLE_REF_01.png",
        project_dir / "media" / "characters" / "STYLE_REF_01.png",
    ]
    for sc in style_cands:
        if sc.exists():
            ref_tiles.append(("STYLE_REF_01 (MASTER STYLE)", sc, (234, 179, 8)))
            break

    for c in script_pkg.get("character_bible", []):
        cid = c["id"]
        for cand in (
            project_dir / "media" / "characters" / f"{cid}.png",
            project_dir / "media" / "characters" / f"{cid}_sheet.png",
        ):
            if cand.exists():
                ref_tiles.append((f"{cid} · {c.get('name', cid)[:22]}", cand, (56, 189, 248)))
                break

    for l in script_pkg.get("environment_library", []):
        lid = l["id"]
        for cand in (
            project_dir / "media" / "environments" / f"{lid}.png",
            project_dir / "media" / "environments" / f"{lid}_plate.png",
        ):
            if cand.exists():
                ref_tiles.append((f"{lid} · {l.get('name', lid)[:22]}", cand, (52, 211, 153)))
                break

    beats = script_pkg.get("beats", [])
    clips_dir = project_dir / "media" / "clips"
    kf_dir = project_dir / "media" / "keyframes"
    available_beats: List[Tuple[Dict[str, Any], Path]] = []
    for b in beats:
        clip_p = clips_dir / b["expected_filename"]
        kf_p = kf_dir / f"{int(b['beat_index']):03d}_scene_{int(b['beat_index']):03d}_kf.png"
        if clip_p.exists():
            available_beats.append((b, clip_p))
        elif kf_p.exists():
            available_beats.append((b, kf_p))

    if len(available_beats) > max_beat_samples:
        step = len(available_beats) / float(max_beat_samples)
        sampled_beats = [available_beats[min(len(available_beats) - 1, int(round(i * step)))] for i in range(max_beat_samples)]
    else:
        sampled_beats = available_beats

    beat_tiles: List[Tuple[str, Path, Tuple[int, int, int]]] = []
    for b, p in sampled_beats:
        refs = ",".join(b.get("scene_refs") or b.get("character_refs") or ["STYLE_REF_01"])
        badge = f"#{int(b['beat_index']):03d} [{b.get('shot_type', '')[:12]}] {refs[:26]}"
        beat_tiles.append((badge, p, (248, 250, 252)))

    all_sections: List[Tuple[str, List[Tuple[str, Path, Tuple[int, int, int]]]]] = []
    if ref_tiles:
        all_sections.append(("PASS 1 — LOCKED STYLE, CHARACTER & LOCATION REFERENCES", ref_tiles))
    if beat_tiles:
        all_sections.append((f"GENERATED BEATS SAMPLE ({len(beat_tiles)} of {len(beats)} beats)", beat_tiles))

    if not all_sections:
        return {"created": False, "reason": "No reference or beat media files found yet"}

    sec_hdr_h = 38
    total_h = hdr_h + pad
    for _, items in all_sections:
        rows = (len(items) + cols - 1) // cols
        total_h += sec_hdr_h + rows * (tile_h + lbl_h + pad) + pad
    total_w = cols * tile_w + (cols + 1) * pad

    sheet = Image.new("RGB", (total_w, total_h), (11, 14, 21))
    draw = ImageDraw.Draw(sheet)
    f_title = _load_font(24)
    f_sec = _load_font(16)
    f_lbl = _load_font(13)

    topic = str(script_pkg.get("topic", "Documentary"))[:54]
    style = str(script_pkg.get("visual_style", "cinematic_2d"))
    draw.rectangle([0, 0, total_w, hdr_h], fill=(17, 22, 33))
    draw.text(
        (pad, 18),
        f"ANIDOC CONSISTENCY AUDIT  |  {topic}  |  style={style}  |  refs={len(ref_tiles)}  beats={len(beat_tiles)}",
        font=f_title,
        fill=(248, 250, 252),
    )

    y_cur = hdr_h + pad
    rendered_count = 0
    with tempfile.TemporaryDirectory(prefix="anidoc_cs_") as tmp:
        tmp_dir = Path(tmp)
        for sec_title, items in all_sections:
            draw.text((pad, y_cur + 6), sec_title, font=f_sec, fill=(234, 179, 8))
            y_cur += sec_hdr_h
            for idx, (label, path, accent) in enumerate(items):
                r_idx = idx // cols
                c_idx = idx % cols
                tx = pad + c_idx * (tile_w + pad)
                ty = y_cur + r_idx * (tile_h + lbl_h + pad)
                draw.rectangle([tx - 1, ty - 1, tx + tile_w + 1, ty + tile_h + lbl_h + 1], fill=(22, 28, 42), outline=(45, 56, 78))
                thumb = _load_media_thumbnail(path, tile_w, tile_h, tmp_dir)
                if thumb is not None:
                    sheet.paste(thumb, (tx, ty))
                    rendered_count += 1
                else:
                    draw.text((tx + 16, ty + tile_h // 2 - 8), f"UNREADABLE: {path.name}", font=f_lbl, fill=(248, 113, 113))
                draw.rectangle([tx, ty + tile_h, tx + tile_w, ty + tile_h + lbl_h], fill=(15, 20, 30))
                draw.rectangle([tx, ty + tile_h, tx + 5, ty + tile_h + lbl_h], fill=accent)
                draw.text((tx + 12, ty + tile_h + 7), label[:52], font=f_lbl, fill=(241, 245, 249))
            rows = (len(items) + cols - 1) // cols
            y_cur += rows * (tile_h + lbl_h + pad) + pad

    out_path.parent.mkdir(parents=True, exist_ok=True)
    sheet.save(out_path, format="JPEG", quality=88)
    return {
        "created": True,
        "path": str(out_path.resolve()),
        "references_shown": len(ref_tiles),
        "beats_shown": len(beat_tiles),
        "tiles_rendered": rendered_count,
    }
