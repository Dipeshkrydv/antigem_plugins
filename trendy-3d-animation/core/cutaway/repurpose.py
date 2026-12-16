"""Subtitles (.srt/.vtt), Multi-Aspect Repurposing, Brand Loader & Publish Kit.

Inspired by digitalsamba/agent-video-toolkit (`captions.py`, `cutdown.py`,
`publish_kit.py`, `brands/`), built 100% pure-Python + FFmpeg for Desktop & Android.
"""

from __future__ import annotations
import json
import os
import subprocess
from typing import Any, Dict, List, Optional

from contact_sheet import build_contact_sheet
from copy_lint import lint_text


def _fmt_ts(seconds: float, vtt: bool = False) -> str:
    ms = int(round(max(0.0, seconds) * 1000.0))
    hrs, ms = divmod(ms, 3_600_000)
    mins, ms = divmod(ms, 60_000)
    secs, ms = divmod(ms, 1_000)
    sep = "." if vtt else ","
    return f"{hrs:02d}:{mins:02d}:{secs:02d}{sep}{ms:03d}"


def export_subtitles(bp: Dict[str, Any], out_dir: str) -> Dict[str, str]:
    """Generate exact .srt and .vtt caption tracks from `film.json`."""
    os.makedirs(out_dir, exist_ok=True)
    fps = int(bp.get("meta", {}).get("fps", 30))
    slug = bp.get("meta", {}).get("slug", "cutaway_3d")
    caps = bp.get("captions", [])

    srt_lines: List[str] = []
    vtt_lines: List[str] = ["WEBVTT", ""]
    for idx, cp in enumerate(caps, start=1):
        t0 = (int(cp["start"]) - 1) / fps
        t1 = int(cp["end"]) / fps
        txt = str(cp.get("text", "")).strip()
        if not txt:
            continue
        srt_lines += [str(idx), f"{_fmt_ts(t0, False)} --> {_fmt_ts(t1, False)}", txt, ""]
        vtt_lines += [f"{_fmt_ts(t0, True)} --> {_fmt_ts(t1, True)}", txt, ""]

    srt_path = os.path.join(out_dir, f"{slug}.srt")
    vtt_path = os.path.join(out_dir, f"{slug}.vtt")
    with open(srt_path, "w", encoding="utf-8") as f:
        f.write("\n".join(srt_lines))
    with open(vtt_path, "w", encoding="utf-8") as f:
        f.write("\n".join(vtt_lines))
    return {"srt": srt_path, "vtt": vtt_path}


def repurpose_aspect(mp4_path: str, aspect: str, out_mp4: str, mobile: bool = False) -> str:
    """Convert vertical 9:16 master cleanly to 16:9 (blurred cinema backdrop) or 1:1 square."""
    os.makedirs(os.path.dirname(os.path.abspath(out_mp4)), exist_ok=True)
    if aspect == "16:9":
        w, h = (1280, 720) if mobile else (1920, 1080)
        vf = (
            f"split=2[bg][fg];"
            f"[bg]scale={w}:{h}:force_original_aspect_ratio=increase,crop={w}:{h},boxblur=22:8[b];"
            f"[fg]scale=-2:{h}[f];"
            f"[b][f]overlay=(W-w)/2:(H-h)/2,format=yuv420p"
        )
    elif aspect == "1:1":
        sz = 720 if mobile else 1080
        vf = f"scale={sz}:{sz}:force_original_aspect_ratio=increase,crop={sz}:{sz},format=yuv420p"
    else:
        w, h = (720, 1280) if mobile else (1080, 1920)
        vf = f"scale={w}:{h}:force_original_aspect_ratio=increase,crop={w}:{h},format=yuv420p"

    cmd = [
        "ffmpeg", "-y", "-v", "error", "-i", str(mp4_path),
        "-filter_complex", vf,
        "-c:v", "libx264", "-preset", "veryfast" if mobile else "medium",
        "-crf", "20" if mobile else "18",
        "-c:a", "copy", "-movflags", "+faststart",
    ]
    if mobile:
        cmd += ["-threads", "2"]
    cmd.append(str(out_mp4))
    subprocess.run(cmd, check=True)
    return out_mp4


def apply_brand_profile(bp: Dict[str, Any], brand_path: str) -> Dict[str, Any]:
    """Merge brand palette / caption style / font preferences cleanly into a blueprint."""
    if not brand_path or not os.path.exists(brand_path):
        return bp
    with open(brand_path, "r", encoding="utf-8") as f:
        brand = json.load(f)
    meta = bp.setdefault("meta", {})
    if "caption_style" in brand and "caption_style" not in meta:
        meta["caption_style"] = brand["caption_style"]
    if "materials" in brand:
        bp.setdefault("materials", {})
        for k, v in brand["materials"].items():
            bp["materials"].setdefault(k, v)
    return bp


def generate_publish_kit(bp: Dict[str, Any], mp4_path: Optional[str], out_dir: str) -> Dict[str, Any]:
    """Generate upload-ready YouTube/Reels/Shorts publish_kit.json, DESCRIPTION.md, SRT/VTT, and thumbnail sheet."""
    os.makedirs(out_dir, exist_ok=True)
    subs = export_subtitles(bp, out_dir)
    title = bp.get("meta", {}).get("title", "3D Cutaway Animation")
    slug = bp.get("meta", {}).get("slug", "cutaway_3d")
    fps = int(bp.get("meta", {}).get("fps", 30))
    dur_s = round(int(bp.get("meta", {}).get("total_frames", 540)) / fps, 1)
    cap_words = " ".join(c.get("text", "") for c in bp.get("captions", []))

    desc = (
        f"{title}\n\n"
        f"One unbroken 3D cutaway take built step by step ({dur_s}s).\n\n"
        f"Story beats: {cap_words.strip()}\n\n"
        f"#3danimation #cutaway #engineering #shorts #howitworks\n"
    )
    lint_hits = lint_text(title) + lint_text(desc)

    desc_path = os.path.join(out_dir, "DESCRIPTION.md")
    with open(desc_path, "w", encoding="utf-8") as f:
        f.write(desc)

    thumb_sheet = None
    if mp4_path and os.path.exists(mp4_path):
        thumb_sheet = build_contact_sheet(mp4_path, os.path.join(out_dir, f"{slug}_thumbs.png"), count=5, cols=5, tile_w=360)

    kit = {
        "title": title,
        "slug": slug,
        "duration_s": dur_s,
        "video": mp4_path,
        "subtitles": subs,
        "description_file": desc_path,
        "thumbnail_candidates": thumb_sheet,
        "copy_lint_warnings": lint_hits,
        "tags": ["3d animation", "cutaway 3d", "how it works", "3d explainer", "shorts", slug.replace("_", " ")],
    }
    kit_path = os.path.join(out_dir, "publish_kit.json")
    with open(kit_path, "w", encoding="utf-8") as f:
        json.dump(kit, f, indent=2)
    return {"publish_kit": kit_path, **kit}
