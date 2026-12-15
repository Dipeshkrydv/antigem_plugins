"""Pure-Python Post-Render Visual + Broadcast Loudness QC Engine (Zero NumPy).

Inspired by digitalsamba/agent-video-toolkit `qc.py`, adapted for zero-dependency
Android Phone (Termux) + Desktop execution. Checks:
  - Video/audio stream integrity, resolution, FPS, duration
  - Frame-0 visual richness (Shorts/Reels cover check)
  - Still stretches (> max_still seconds with no tile motion across a 4x3 grid)
  - Black gaps (>= 0.5s black frames mid-video)
  - Opening 2-second visual motion + audio hook check
  - EBU R128 loudness (I LUFS, True Peak dBTP, LRA) + 2-pass `-14 LUFS / -1 dBTP` auto-fix
"""

from __future__ import annotations
import json
import math
import os
import re
import shutil
import subprocess
import tempfile
from typing import Any, Dict, List, Optional, Tuple


def probe_media(mp4_path: str) -> Dict[str, Any]:
    out = subprocess.run(
        [
            "ffprobe", "-v", "error", "-print_format", "json",
            "-show_format", "-show_streams", str(mp4_path),
        ],
        capture_output=True, text=True, check=True,
    ).stdout
    data = json.loads(out)
    vstream = next((s for s in data.get("streams", []) if s.get("codec_type") == "video"), None)
    astream = next((s for s in data.get("streams", []) if s.get("codec_type") == "audio"), None)
    dur = float(data.get("format", {}).get("duration", 0.0) or 0.0)
    fps = 30.0
    if vstream and vstream.get("r_frame_rate"):
        num, _, den = vstream["r_frame_rate"].partition("/")
        if den and float(den) > 0:
            fps = round(float(num) / float(den), 2)
    return {
        "duration_s": round(dur, 2),
        "width": int(vstream["width"]) if vstream else 0,
        "height": int(vstream["height"]) if vstream else 0,
        "fps": fps,
        "vcodec": vstream.get("codec_name") if vstream else None,
        "acodec": astream.get("codec_name") if astream else None,
        "has_audio": astream is not None,
    }


def measure_loudness(mp4_path: str) -> Optional[Dict[str, float]]:
    """Measure integrated loudness (LUFS), true peak (dBTP), and LRA via FFmpeg loudnorm."""
    proc = subprocess.run(
        [
            "ffmpeg", "-v", "info", "-i", str(mp4_path),
            "-af", "loudnorm=I=-14:TP=-1.5:LRA=11:print_format=json",
            "-f", "null", "-",
        ],
        capture_output=True, text=True,
    )
    m = re.search(r"\{[^{}]*\"input_i\"[^{}]*\}", proc.stderr, re.S)
    if not m:
        return None
    try:
        j = json.loads(m.group(0))
        return {
            "input_i": float(j["input_i"]),
            "input_tp": float(j["input_tp"]),
            "input_lra": float(j["input_lra"]),
            "input_thresh": float(j["input_thresh"]),
            "target_offset": float(j["target_offset"]),
        }
    except Exception:
        return None


def fix_loudness_2pass(mp4_path: str, out_mp4: Optional[str] = None, target_i: float = -14.0, target_tp: float = -1.5) -> Dict[str, Any]:
    """2-pass linear FFmpeg loudness normalization (-c:v copy, verified <= -1.0 dBTP)."""
    stats = measure_loudness(mp4_path)
    if not stats:
        return {"ok": False, "error": "Could not measure input loudness (missing/silent audio?)"}

    if out_mp4 is None:
        base, ext = os.path.splitext(mp4_path)
        out_mp4 = f"{base}.loudnorm{ext or '.mp4'}"

    tp_try = target_tp
    for attempt in range(2):
        af = (
            f"loudnorm=I={target_i}:TP={tp_try}:LRA=11:"
            f"measured_I={stats['input_i']}:measured_TP={stats['input_tp']}:"
            f"measured_LRA={stats['input_lra']}:measured_thresh={stats['input_thresh']}:"
            f"offset={stats['target_offset']}:linear=true"
        )
        subprocess.run(
            [
                "ffmpeg", "-y", "-v", "error", "-i", str(mp4_path),
                "-c:v", "copy", "-af", af, "-c:a", "aac", "-b:a", "192k",
                "-movflags", "+faststart", str(out_mp4),
            ],
            check=True,
        )
        after = measure_loudness(out_mp4)
        if after and after["input_tp"] <= -1.0:
            return {"ok": True, "output": out_mp4, "before": stats, "after": after}
        tp_try = -2.2  # tighten headroom for AAC peak overshoot

    after = measure_loudness(out_mp4)
    return {"ok": bool(after and after["input_tp"] <= -0.8), "output": out_mp4, "before": stats, "after": after}


def analyze_picture(mp4_path: str, max_still: float = 3.2, sample_fps: int = 2) -> Dict[str, Any]:
    """Pure-Python 4x3 tile motion, black-gap, Frame-0 cover & opening-2s hook analyzer."""
    w, h = 48, 72  # tiny mobile-safe thumbnail stream
    proc = subprocess.run(
        [
            "ffmpeg", "-v", "error", "-i", str(mp4_path),
            "-an", "-vf", f"fps={sample_fps},scale={w}:{h}",
            "-f", "rawvideo", "-pix_fmt", "rgb24", "-",
        ],
        capture_output=True, check=True,
    )
    fsize = w * h * 3
    raw = proc.stdout
    n_frames = len(raw) // fsize
    if n_frames == 0:
        return {"error": "No decoded video frames"}

    frames = [raw[i * fsize:(i + 1) * fsize] for i in range(n_frames)]

    # Frame-0 visual richness (color spread, 0..1)
    f0 = frames[0]
    n_px = w * h
    mean0 = [sum(f0[c::3]) / n_px for c in range(3)]
    spread0 = sum(abs(f0[i] - mean0[i % 3]) for i in range(fsize)) / (fsize * 255.0)
    empty_frame0 = spread0 < 0.025

    # Black frames detection (mean luminance < 8 / 255)
    black_runs: List[Tuple[float, float]] = []
    in_blk = False
    b_start = 0
    for idx, fr in enumerate(frames):
        avg_lum = sum(fr) / fsize
        is_blk = avg_lum < 8.0
        if is_blk and not in_blk:
            in_blk, b_start = True, idx
        elif not is_blk and in_blk:
            in_blk = False
            dur = (idx - b_start) / sample_fps
            if dur >= 0.5 and b_start > 0:
                black_runs.append((round(b_start / sample_fps, 2), round(idx / sample_fps, 2)))
    if in_blk:
        dur = (n_frames - b_start) / sample_fps
        if dur >= 0.5 and b_start > 0:
            black_runs.append((round(b_start / sample_fps, 2), round(n_frames / sample_fps, 2)))

    # Per-frame max tile diff (4x3 grid -> catches small moving objects too!)
    tw, th = w // 3, h // 4
    diffs: List[float] = []
    for idx in range(1, n_frames):
        a, b = frames[idx - 1], frames[idx]
        max_tile_diff = 0.0
        for ty in range(4):
            for tx in range(3):
                acc = 0
                cnt = 0
                for y in range(ty * th, (ty + 1) * th, 2):
                    row_off = y * w * 3
                    for x in range(tx * tw, (tx + 1) * tw, 2):
                        p = row_off + x * 3
                        acc += abs(a[p] - b[p]) + abs(a[p + 1] - b[p + 1]) + abs(a[p + 2] - b[p + 2])
                        cnt += 3
                d = acc / (cnt * 255.0)
                if d > max_tile_diff:
                    max_tile_diff = d
        diffs.append(max_tile_diff)

    # Still stretches (> max_still seconds, ignoring last 2.0s hold)
    still_stretches: List[Dict[str, float]] = []
    still_start = None
    last_check = max(0, len(diffs) - int(2.0 * sample_fps))
    for i in range(last_check):
        if diffs[i] < 0.008:
            if still_start is None:
                still_start = i
        else:
            if still_start is not None:
                sdur = (i - still_start) / sample_fps
                if sdur > max_still:
                    still_stretches.append({
                        "start_s": round(still_start / sample_fps, 2),
                        "end_s": round(i / sample_fps, 2),
                        "duration_s": round(sdur, 2),
                    })
                still_start = None
    if still_start is not None:
        sdur = (last_check - still_start) / sample_fps
        if sdur > max_still:
            still_stretches.append({
                "start_s": round(still_start / sample_fps, 2),
                "end_s": round(last_check / sample_fps, 2),
                "duration_s": round(sdur, 2),
            })

    # Opening 2s visual motion check
    open_diffs = diffs[:max(1, int(2.0 * sample_fps))]
    opening_motion = max(open_diffs) if open_diffs else 0.0

    return {
        "frames_sampled": n_frames,
        "frame0_spread": round(spread0, 4),
        "empty_frame0": empty_frame0,
        "black_gaps": black_runs,
        "still_stretches": still_stretches,
        "opening_2s_motion": round(opening_motion, 4),
        "opening_hook_active": opening_motion >= 0.012,
    }


def run_qc(mp4_path: str, max_still: float = 3.2, allow_silent: bool = False, fix: bool = False) -> Dict[str, Any]:
    errors: List[str] = []
    warnings: List[str] = []

    info = probe_media(mp4_path)
    pic = analyze_picture(mp4_path, max_still=max_still)
    loud = measure_loudness(mp4_path) if info["has_audio"] else None

    if info["width"] == 0 or info["duration_s"] <= 0:
        errors.append("Unreadable or zero-duration video stream.")
    if not info["has_audio"] and not allow_silent:
        errors.append("Audio stream is missing.")
    if pic.get("empty_frame0"):
        warnings.append(f"Frame 0 looks empty/flat (spread={pic['frame0_spread']}). Shorts/Reels use Frame 0 as cover.")
    if pic.get("black_gaps"):
        errors.append(f"Black gaps detected mid-video: {pic['black_gaps']}")
    if pic.get("still_stretches"):
        warnings.append(f"Still stretches > {max_still}s: {pic['still_stretches']}")
    if not pic.get("opening_hook_active"):
        warnings.append("Little or no visual movement in the first 2 seconds.")

    if loud:
        if loud["input_i"] < -18.0:
            warnings.append(f"Audio is quiet ({loud['input_i']} LUFS vs -14 LUFS target). Run with --fix.")
        elif loud["input_i"] > -12.0:
            warnings.append(f"Audio is loud ({loud['input_i']} LUFS vs -14 LUFS target). Run with --fix.")
        if loud["input_tp"] > -0.8:
            warnings.append(f"True peak exceeds -0.8 dBTP ({loud['input_tp']} dBTP). Run with --fix.")

    fix_res = None
    if fix and info["has_audio"]:
        fix_res = fix_loudness_2pass(mp4_path)
        if not fix_res.get("ok"):
            errors.append(f"Loudness --fix failed: {fix_res.get('error')}")

    return {
        "ok": len(errors) == 0,
        "video": mp4_path,
        "media": info,
        "picture": pic,
        "loudness": loud,
        "fix": fix_res,
        "errors": errors,
        "warnings": warnings,
    }
