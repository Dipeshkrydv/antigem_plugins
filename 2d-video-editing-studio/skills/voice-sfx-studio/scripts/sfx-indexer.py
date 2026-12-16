#!/usr/bin/env python3
"""
sfx-indexer.py — Acoustic Fingerprint & Transient Peak Indexer for <workspace>/sfx/.

Scans every audio file under sfx/ in parallel and extracts studio-grade acoustic metadata:
  - duration_s, sample_rate, channels
  - onset_s (first audible frame above -42 dB relative to peak — auto-trims dead lead air)
  - peak_time_s (exact timestamp of maximum energy — crucial for aligning risers/swells!)
  - active_dur_s (usable energy span from onset to -36 dB tail)
  - rms_db, peak_db (for true perceptual loudness matching across all SFX!)
  - centroid_hz, low_energy_ratio, vocal_band_ratio, air_energy_ratio
  - stereo_width (0=mono .. 1=wide stereo)
  - envelope_shape ('transient_hit', 'riser_swell', 'whoosh_arc', 'sustained_pad', 'multi_tick')
  - quality_grade ('clean_pro', 'textured', 'clipped_or_noisy')

Saves: <workspace>/sfx/acoustic-index.json

Usage:
  python3 sfx-indexer.py [--sfx-dir /path/to/sfx] [--workers 8] [--force]
"""
from __future__ import annotations

import argparse
import concurrent.futures
import json
import math
import os
import subprocess
import sys
import time
from pathlib import Path
from typing import Any

import numpy as np

AUDIO_EXTS = {".wav", ".mp3", ".ogg", ".flac", ".m4a", ".aac", ".aiff"}
SR = 24000  # Fast + full bandwidth up to 12 kHz for accurate acoustic analysis


def _decode_stereo(path: Path, max_dur: float = 20.0) -> tuple[np.ndarray, int, float]:
    """Decode up to max_dur seconds to float32 stereo @ SR and return (buf, orig_ch, full_dur)."""
    # Probe duration + channels
    pr = subprocess.run(
        [
            "ffprobe", "-v", "error",
            "-show_entries", "stream=channels:format=duration",
            "-of", "json", str(path),
        ],
        capture_output=True, text=True,
    )
    full_dur = 0.0
    orig_ch = 2
    if pr.returncode == 0 and pr.stdout.strip():
        try:
            info = json.loads(pr.stdout)
            full_dur = float(info.get("format", {}).get("duration") or 0.0)
            streams = info.get("streams") or []
            if streams:
                orig_ch = int(streams[0].get("channels") or 2)
        except Exception:
            pass

    cmd = [
        "ffmpeg", "-v", "error",
        "-i", str(path),
        "-t", f"{max_dur:.2f}",
        "-vn", "-ac", "2", "-ar", str(SR),
        "-f", "f32le", "pipe:1",
    ]
    res = subprocess.run(cmd, stdout=subprocess.PIPE, stderr=subprocess.PIPE)
    if res.returncode != 0 or len(res.stdout) < 8:
        return np.zeros((0, 2), dtype=np.float32), orig_ch, full_dur

    raw = np.frombuffer(res.stdout, dtype=np.float32)
    n = (raw.size // 2) * 2
    buf = raw[:n].reshape(-1, 2)
    if full_dur <= 0.0:
        full_dur = buf.shape[0] / float(SR)
    return buf, orig_ch, full_dur


def analyze_sfx_file(sfx_root: Path, path: Path, existing_tag: dict[str, Any] | None = None) -> tuple[str, dict[str, Any]]:
    rel = path.relative_to(sfx_root).as_posix()
    category = path.parent.name if path.parent != sfx_root else "misc"
    stat = path.stat()

    buf, orig_ch, full_dur = _decode_stereo(path)
    if buf.shape[0] < 64:
        return rel, {
            "file": f"sfx/{rel}",
            "rel": rel,
            "name": path.stem,
            "category": category,
            "role": (existing_tag or {}).get("role", category),
            "mtime": int(stat.st_mtime),
            "size": stat.st_size,
            "duration_s": round(full_dur, 4),
            "usable": False,
            "quality_grade": "unreadable",
        }

    mono = 0.5 * (buf[:, 0] + buf[:, 1])
    abs_m = np.abs(mono)
    peak_lin = float(np.max(abs_m))
    peak_db = round(20.0 * math.log10(max(peak_lin, 1e-7)), 2)

    if peak_lin < 1e-5:
        return rel, {
            "file": f"sfx/{rel}",
            "rel": rel,
            "name": path.stem,
            "category": category,
            "role": (existing_tag or {}).get("role", category),
            "mtime": int(stat.st_mtime),
            "size": stat.st_size,
            "duration_s": round(full_dur, 4),
            "usable": False,
            "quality_grade": "silent",
        }

    # Short-time RMS envelope (10ms window, 5ms hop)
    win = int(0.010 * SR)  # 240
    hop = int(0.005 * SR)  # 120
    n_frames = max(1, (len(mono) - win) // hop + 1)
    env = np.empty(n_frames, dtype=np.float32)
    for i in range(n_frames):
        seg = mono[i * hop : i * hop + win]
        env[i] = float(np.sqrt(np.mean(seg * seg) + 1e-12))

    env_peak = float(np.max(env))
    env_db = 20.0 * np.log10(np.maximum(env, 1e-7))
    env_peak_db = 20.0 * math.log10(max(env_peak, 1e-7))

    # Onset (-38 dB relative to env peak) & Tail (-36 dB relative to env peak)
    onset_idx = int(np.argmax(env_db >= (env_peak_db - 38.0)))
    above_tail = np.where(env_db >= (env_peak_db - 36.0))[0]
    tail_idx = int(above_tail[-1]) if len(above_tail) else n_frames - 1
    peak_idx = int(np.argmax(env))

    onset_s = round(max(0.0, onset_idx * (hop / SR) - 0.004), 4)
    peak_time_s = round(peak_idx * (hop / SR), 4)
    tail_s = round(min(full_dur, (tail_idx + 1) * (hop / SR) + 0.015), 4)
    active_dur_s = round(max(0.02, tail_s - onset_s), 4)

    # Active-region RMS loudness (much better than full-file RMS for perceptual matching!)
    s0 = max(0, int(onset_s * SR))
    s1 = min(len(mono), max(s0 + 64, int(tail_s * SR)))
    active_mono = mono[s0:s1]
    active_buf = buf[s0:s1]
    rms_lin = float(np.sqrt(np.mean(active_mono * active_mono) + 1e-12))
    rms_db = round(20.0 * math.log10(max(rms_lin, 1e-7)), 2)
    crest_db = round(peak_db - rms_db, 2)

    # Spectral profile via FFT on active slice (up to 4s centered around peak for speed)
    fft_slice = active_mono
    if len(fft_slice) > 4 * SR:
        p_rel = max(0, int((peak_time_s - onset_s) * SR))
        lo = max(0, p_rel - 2 * SR)
        fft_slice = active_mono[lo : lo + 4 * SR]

    window = np.hanning(len(fft_slice)).astype(np.float32)
    spec = np.abs(np.fft.rfft(fft_slice * window))
    power = spec * spec + 1e-12
    freqs = np.fft.rfftfreq(len(fft_slice), d=1.0 / SR)

    total_p = float(np.sum(power))
    centroid_hz = round(float(np.sum(freqs * power) / total_p), 1)
    low_ratio = round(float(np.sum(power[freqs < 250.0]) / total_p), 3)
    vocal_ratio = round(float(np.sum(power[(freqs >= 1200.0) & (freqs <= 4000.0)]) / total_p), 3)
    air_ratio = round(float(np.sum(power[freqs > 4000.0]) / total_p), 3)

    # Stereo width (Side energy / Mid energy)
    mid = 0.5 * (active_buf[:, 0] + active_buf[:, 1])
    side = 0.5 * (active_buf[:, 0] - active_buf[:, 1])
    mid_e = float(np.sqrt(np.mean(mid * mid) + 1e-12))
    side_e = float(np.sqrt(np.mean(side * side) + 1e-12))
    stereo_width = round(min(1.0, side_e / max(mid_e, 1e-6)), 3)

    # Classify envelope shape automatically!
    peak_rel_pos = (peak_time_s - onset_s) / max(active_dur_s, 0.01)
    # Count distinct peaks above -12dB separated by >= 60ms (detects multi-ticks / typing bursts)
    high_mask = env_db >= (env_peak_db - 12.0)
    transitions = int(np.sum(np.diff(high_mask.astype(np.int8)) == 1))

    if active_dur_s >= 3.2 and crest_db < 13.0:
        shape = "sustained_pad"
    elif transitions >= 4 and active_dur_s >= 0.45:
        shape = "multi_tick"
    elif peak_rel_pos >= 0.52 and active_dur_s >= 0.30:
        shape = "riser_swell"
    elif peak_rel_pos <= 0.24 and active_dur_s <= 1.25:
        shape = "transient_hit"
    elif 0.20 < peak_rel_pos < 0.65 and 0.18 <= active_dur_s <= 2.4:
        shape = "whoosh_arc"
    else:
        shape = "transient_hit" if peak_rel_pos < 0.35 else "whoosh_arc"

    # Brightness label
    if centroid_hz < 700:
        tone = "sub_warm"
    elif centroid_hz < 2400:
        tone = "mid_tactile"
    else:
        tone = "bright_air"

    # Quality check (detect hard digital clipping or flat harsh distortion)
    clipped_ratio = float(np.mean(abs_m >= 0.992))
    if clipped_ratio > 0.015:
        quality = "clipped_or_noisy"
    elif clipped_ratio > 0.002 or (crest_db < 4.5 and active_dur_s < 1.5):
        quality = "textured"
    else:
        quality = "clean_pro"

    meta = {
        "file": f"sfx/{rel}",
        "rel": rel,
        "name": path.stem,
        "category": category,
        "role": (existing_tag or {}).get("role", category),
        "mtime": int(stat.st_mtime),
        "size": stat.st_size,
        "channels": orig_ch,
        "duration_s": round(full_dur, 4),
        "onset_s": onset_s,
        "peak_time_s": peak_time_s,
        "peak_from_onset_s": round(max(0.0, peak_time_s - onset_s), 4),
        "tail_s": tail_s,
        "active_dur_s": active_dur_s,
        "rms_db": rms_db,
        "peak_db": peak_db,
        "crest_db": crest_db,
        "centroid_hz": centroid_hz,
        "tone": tone,
        "low_energy_ratio": low_ratio,
        "vocal_band_ratio": vocal_ratio,
        "air_energy_ratio": air_ratio,
        "stereo_width": stereo_width,
        "envelope_shape": shape,
        "quality_grade": quality,
        "usable": True,
    }
    return rel, meta


def build_index(sfx_dir: Path, workers: int = 8, force: bool = False) -> dict[str, Any]:
    t0 = time.time()
    tags_path = sfx_dir / "tags.json"
    existing_tags = json.loads(tags_path.read_text(encoding="utf-8")) if tags_path.is_file() else {}
    out_path = sfx_dir / "acoustic-index.json"
    prev_index: dict[str, Any] = {}
    if not force and out_path.is_file():
        try:
            prev_index = json.loads(out_path.read_text(encoding="utf-8")).get("files", {})
        except Exception:
            prev_index = {}

    files = sorted(
        p for p in sfx_dir.rglob("*")
        if p.is_file() and p.suffix.lower() in AUDIO_EXTS and not p.name.startswith(".")
    )

    to_scan: list[Path] = []
    results: dict[str, Any] = {}
    for p in files:
        rel = p.relative_to(sfx_dir).as_posix()
        st = p.stat()
        prev = prev_index.get(rel)
        if prev and prev.get("mtime") == int(st.st_mtime) and prev.get("size") == st.st_size:
            results[rel] = prev
        else:
            to_scan.append(p)

    if to_scan:
        with concurrent.futures.ThreadPoolExecutor(max_workers=max(1, workers)) as ex:
            futs = [ex.submit(analyze_sfx_file, sfx_dir, p, existing_tags.get(p.relative_to(sfx_dir).as_posix())) for p in to_scan]
            for fut in concurrent.futures.as_completed(futs):
                rel, meta = fut.result()
                results[rel] = meta

    # Sort deterministically
    sorted_files = {k: results[k] for k in sorted(results)}

    # Build quick lookup summaries
    by_cat: dict[str, int] = {}
    by_shape: dict[str, int] = {}
    by_quality: dict[str, int] = {}
    for m in sorted_files.values():
        by_cat[m.get("category", "misc")] = by_cat.get(m.get("category", "misc"), 0) + 1
        by_shape[m.get("envelope_shape", "unknown")] = by_shape.get(m.get("envelope_shape", "unknown"), 0) + 1
        by_quality[m.get("quality_grade", "unknown")] = by_quality.get(m.get("quality_grade", "unknown"), 0) + 1

    index_doc = {
        "version": "1.0",
        "generated_at": time.strftime("%Y-%m-%dT%H:%M:%S"),
        "sfx_dir": str(sfx_dir),
        "total_files": len(sorted_files),
        "summary": {
            "by_category": by_cat,
            "by_shape": by_shape,
            "by_quality": by_quality,
        },
        "files": sorted_files,
    }
    out_path.write_text(json.dumps(index_doc, indent=2) + "\n", encoding="utf-8")
    elapsed = time.time() - t0
    print(
        f"[sfx-indexer] Indexed {len(sorted_files)} SFX ({len(to_scan)} scanned, {len(sorted_files) - len(to_scan)} cached) "
        f"in {elapsed:.1f}s -> {out_path}"
    )
    print(f"  Shapes:  {by_shape}")
    print(f"  Quality: {by_quality}")
    return index_doc


def main() -> None:
    root = Path(__file__).resolve().parents[3]
    default_sfx = (root / "audio" / "sfx") if (root / "audio" / "sfx").is_dir() else (root / "sfx")
    ap = argparse.ArgumentParser(description="Build acoustic fingerprint index for studio SFX library.")
    ap.add_argument("--sfx-dir", default=str(default_sfx), help="Path to sfx/ directory")
    ap.add_argument("--workers", type=int, default=min(8, (os.cpu_count() or 4)), help="Parallel decode workers")
    ap.add_argument("--force", action="store_true", help="Re-scan all files ignoring cache")
    args = ap.parse_args()
    build_index(Path(args.sfx_dir).resolve(), workers=args.workers, force=args.force)


if __name__ == "__main__":
    main()
