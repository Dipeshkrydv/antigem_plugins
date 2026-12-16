#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""watch_ref.py: Frame-by-Frame Reference Video Watcher & 1:1 Reverse-Engineering Blueprint Extractor (v4.0.0).

Unifies the `claude-video` (/watch) and `rea-video` (Reverse-Engineer Any Video) workflows into
a single deterministic local CLI tool for 3D Video Editing Studio:
  - Accepts any local video file OR YouTube/Shorts/TikTok/Reel URL (downloads via `yt-dlp` if URL)
  - Extracts stream specs (resolution, fps, duration, aspect ratio, audio codecs) via `ffprobe`
  - Detects scene cuts automatically (`ffmpeg select='gt(scene,0.28)'`) + regular interval frames
  - Builds a crisp numbered contact sheet (`ref_sheet.jpg`) so the agent can visually inspect every shot
  - Measures audio loudness (`ebur128` LUFS + true peak) and estimates cut pace / rhythm (cuts/min, avg shot length)
  - Outputs `ref_blueprint.json` with exact shot timestamps, pacing profile, recommended 3D style/camera grammar,
    and a ready-to-fill 1:1 remake scaffold for `story.json`.
"""
import argparse
import json
import os
import re
import shutil
import subprocess
import sys


def _run(cmd):
    return subprocess.run(cmd, capture_output=True, text=True)


def _download_if_url(src, out_dir):
    if not re.match(r"^https?://", src, re.I):
        if not os.path.exists(src):
            raise SystemExit(f"Reference video not found: {src}")
        return os.path.abspath(src)
    if not shutil.which("yt-dlp"):
        raise SystemExit("yt-dlp not found on PATH — install yt-dlp or pass a local MP4 file")
    os.makedirs(out_dir, exist_ok=True)
    target = os.path.join(out_dir, "ref_source.mp4")
    cmd = [
        "yt-dlp", "-f", "bv*[height<=1080][ext=mp4]+ba[ext=m4a]/b[height<=1080][ext=mp4]/b",
        "--merge-output-format", "mp4", "--no-playlist", "-o", target, src,
    ]
    res = _run(cmd)
    if res.returncode != 0 or not os.path.exists(target):
        raise SystemExit(f"yt-dlp failed: {res.stderr[-400:]}")
    return target


def _probe(path):
    res = _run(["ffprobe", "-v", "error", "-show_streams", "-show_format", "-of", "json", path])
    if res.returncode != 0:
        raise SystemExit(f"ffprobe failed: {res.stderr}")
    data = json.loads(res.stdout)
    v = next((s for s in data.get("streams", []) if s.get("codec_type") == "video"), {})
    a = next((s for s in data.get("streams", []) if s.get("codec_type") == "audio"), {})
    w = int(v.get("width", 0) or 0)
    h = int(v.get("height", 0) or 0)
    dur = float(data.get("format", {}).get("duration", 0) or 0)
    fps_raw = str(v.get("avg_frame_rate", "30/1"))
    try:
        num, den = fps_raw.split("/")
        fps = round(float(num) / max(1.0, float(den)), 2)
    except Exception:
        fps = 30.0
    aspect = "9:16" if h > w else ("16:9" if w > h else "1:1")
    return {
        "width": w, "height": h, "aspect": aspect, "fps": fps,
        "duration_s": round(dur, 2),
        "video_codec": v.get("codec_name", ""),
        "audio_codec": a.get("codec_name", ""),
        "has_audio": bool(a),
    }


def _measure_audio(path):
    res = _run(["ffmpeg", "-i", path, "-af", "ebur128=peak=true", "-f", "null", "-"])
    m_i = re.findall(r"I:\s*(-?\d+(?:\.\d+)?)\s*LUFS", res.stderr)
    m_p = re.findall(r"Peak:\s*(-?\d+(?:\.\d+)?)\s*dBFS", res.stderr)
    return {
        "integrated_lufs": float(m_i[-1]) if m_i else None,
        "true_peak_db": float(m_p[-1]) if m_p else None,
    }


def _detect_cuts(path, threshold=0.28, max_dur=None):
    vf = f"select='gt(scene,{threshold})',showinfo"
    cmd = ["ffmpeg", "-hide_banner", "-i", path]
    if max_dur:
        cmd += ["-t", str(max_dur)]
    cmd += ["-vf", vf, "-vsync", "vfr", "-f", "null", "-"]
    res = _run(cmd)
    cuts = [0.0]
    for m in re.finditer(r"pts_time:([0-9.]+)", res.stderr):
        t = round(float(m.group(1)), 2)
        if t - cuts[-1] >= 0.45:
            cuts.append(t)
    return cuts


def _extract_frames_and_sheet(path, out_dir, cuts, duration_s, every=1.5, cols=5, max_frames=30):
    fdir = os.path.join(out_dir, "frames")
    os.makedirs(fdir, exist_ok=True)
    # Build sample timestamps: combine detected cuts + regular grid, capped at max_frames
    stamps = sorted({round(t, 2) for t in cuts if 0.0 <= t < max(0.5, duration_s - 0.1)})
    t = 0.25
    while t < duration_s and len(stamps) < max_frames:
        if all(abs(t - s) >= every * 0.6 for s in stamps):
            stamps.append(round(t, 2))
        t += every
    stamps = sorted(stamps)[:max_frames]
    if not stamps:
        stamps = [0.0]

    saved = []
    for idx, ts in enumerate(stamps, 1):
        fp = os.path.join(fdir, f"f_{idx:03d}_{ts:06.2f}s.jpg")
        _run(["ffmpeg", "-y", "-hide_banner", "-loglevel", "error", "-ss", str(ts), "-i", path, "-frames:v", "1", "-q:v", "3", fp])
        if os.path.exists(fp):
            saved.append({"index": idx, "t": ts, "path": fp})

    sheet_path = os.path.join(out_dir, "ref_sheet.jpg")
    if saved:
        try:
            from PIL import Image, ImageDraw
            imgs = [Image.open(x["path"]).convert("RGB") for x in saved]
            tw = 320
            th = max(120, int(round(tw * imgs[0].height / max(1, imgs[0].width))))
            rows = (len(imgs) + cols - 1) // cols
            sheet = Image.new("RGB", (cols * tw, rows * th), (14, 16, 22))
            dr = ImageDraw.Draw(sheet)
            for i, im in enumerate(imgs):
                r, c = divmod(i, cols)
                thumb = im.resize((tw, th), Image.LANCZOS)
                sheet.paste(thumb, (c * tw, r * th))
                lbl = f"#{i + 1} {saved[i]['t']:.1f}s"
                dr.rectangle([c * tw + 6, r * th + 6, c * tw + 116, r * th + 28], fill=(0, 0, 0))
                dr.text((c * tw + 12, r * th + 11), lbl, fill=(255, 224, 90))
            sheet.save(sheet_path, quality=88)
        except Exception:
            sheet_path = None
    return saved, sheet_path


def analyze_reference(src, out_dir, threshold=0.28, every=1.5, max_dur=None):
    os.makedirs(out_dir, exist_ok=True)
    video_path = _download_if_url(src, out_dir)
    meta = _probe(video_path)
    dur_eff = min(meta["duration_s"], float(max_dur)) if max_dur else meta["duration_s"]
    cuts = _detect_cuts(video_path, threshold=threshold, max_dur=max_dur)
    audio = _measure_audio(video_path) if meta["has_audio"] else {}
    frames, sheet_path = _extract_frames_and_sheet(video_path, out_dir, cuts, dur_eff, every=every)

    shot_intervals = []
    for i, t0 in enumerate(cuts):
        t1 = cuts[i + 1] if i + 1 < len(cuts) else round(dur_eff, 2)
        if t1 - t0 >= 0.25:
            shot_intervals.append({"shot": len(shot_intervals) + 1, "start_s": t0, "end_s": t1, "dur_s": round(t1 - t0, 2)})

    avg_shot_s = round(sum(s["dur_s"] for s in shot_intervals) / max(1, len(shot_intervals)), 2)
    cuts_per_min = round((len(shot_intervals) / max(1.0, dur_eff)) * 60.0, 1)
    pacing_tier = "hyper_viral" if avg_shot_s <= 1.8 else ("cinema_fast" if avg_shot_s <= 3.2 else "documentary_steady")

    blueprint = {
        "source": src,
        "local_video": video_path,
        "meta": meta,
        "audio": audio,
        "pacing": {
            "detected_shots": len(shot_intervals),
            "avg_shot_s": avg_shot_s,
            "cuts_per_min": cuts_per_min,
            "pacing_tier": pacing_tier,
        },
        "shots": shot_intervals,
        "contact_sheet": sheet_path,
        "sampled_frames": len(frames),
        "remake_guidance": {
            "next_step": "Inspect ref_sheet.jpg visually, identify art direction / lighting / camera grammar / actor style, then write a 100% original story.json using matching shot cadence, camera.keys or boom-* moves, and studio_style.",
            "recommended_styles": ["toon_short_3d", "anatomy_3d", "psychology_3d", "documentary_3d", "movie_explain_3d", "anime_3d"],
            "camera_refs": "references/cinema_director/cheat-sheets.md",
        },
    }
    bp_path = os.path.join(out_dir, "ref_blueprint.json")
    with open(bp_path, "w", encoding="utf-8") as f:
        json.dump(blueprint, f, indent=2)
    print(f"✓ Reference analyzed: {meta['width']}x{meta['height']} ({meta['aspect']}) @ {meta['fps']}fps · {meta['duration_s']}s")
    print(f"  Pacing: {len(shot_intervals)} cuts · avg {avg_shot_s}s/shot ({cuts_per_min} cuts/min · {pacing_tier})")
    if sheet_path:
        print(f"  Contact sheet: {sheet_path}")
    print(f"  Blueprint JSON: {bp_path}")
    return blueprint


def main():
    ap = argparse.ArgumentParser(description="Watch & reverse-engineer any reference video into a 3D Studio remake blueprint.")
    ap.add_argument("source", help="Local MP4/MOV path OR YouTube/Shorts/Reel URL")
    ap.add_argument("--out", "-o", default="ref_study", help="Output folder for ref_sheet.jpg, frames/, and ref_blueprint.json")
    ap.add_argument("--threshold", type=float, default=0.28, help="FFmpeg scene-cut threshold (default 0.28)")
    ap.add_argument("--every", type=float, default=1.5, help="Fallback frame interval in seconds (default 1.5)")
    ap.add_argument("--max-dur", type=float, default=None, help="Optional cap in seconds (e.g. 60 for long videos)")
    a = ap.parse_args()
    analyze_reference(a.source, os.path.abspath(a.out), threshold=a.threshold, every=a.every, max_dur=a.max_dur)


if __name__ == "__main__":
    main()
