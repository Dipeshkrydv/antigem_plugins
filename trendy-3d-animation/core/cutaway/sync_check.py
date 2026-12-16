"""Pure-Python SFX-to-Movement Sync Checker (Zero NumPy, Android + Desktop Safe).

Ported from digitalsamba/agent-video-toolkit `sync_check.py`.
Compares each SFX file's loudest 50ms audio peak against the actual visual
motion peak (`peak` / `impact` / `onset`) in the rendered MP4 and flags any cue
off by more than `tolerance` seconds (default 0.10s).
"""

from __future__ import annotations
import math
import struct
import subprocess
from typing import Any, Dict, List, Optional, Tuple

WIN_S = 0.05
SAMPLE_FPS = 30
SEARCH_PAD = 0.5


def sound_peak(sfx_path: str) -> Tuple[float, float]:
    """Return (seconds_of_loudest_50ms, total_length_seconds) using stdlib struct (zero numpy)."""
    raw = subprocess.run(
        ["ffmpeg", "-v", "error", "-i", str(sfx_path), "-ac", "1", "-ar", "8000", "-f", "s16le", "-"],
        capture_output=True, check=True,
    ).stdout
    n_samples = len(raw) // 2
    if n_samples == 0:
        return 0.0, 0.0
    samples = struct.unpack(f"<{n_samples}h", raw[:n_samples * 2])
    win_n = max(1, int(8000 * WIN_S))
    best_rms = -1.0
    best_idx = 0
    for i in range(0, max(1, n_samples - win_n + 1), win_n):
        chunk = samples[i:i + win_n]
        rms = math.sqrt(sum((s / 32768.0) ** 2 for s in chunk) / len(chunk))
        if rms > best_rms:
            best_rms = rms
            best_idx = i
    return round(best_idx / 8000.0 + WIN_S * 0.5, 3), round(n_samples / 8000.0, 3)


def motion_peak(video_path: str, t0: float, t1: float, region: Optional[str] = None, kind: str = "peak") -> Tuple[float, float]:
    """Find visual movement timestamp (s) and magnitude in [t0..t1] without numpy."""
    t0 = max(0.0, t0)
    dur = max(0.15, t1 - t0)
    s = 48
    vf = f"crop={region},fps={SAMPLE_FPS},scale={s}:{s},format=gray" if region else f"fps={SAMPLE_FPS},scale={s}:{s},format=gray"
    raw = subprocess.run(
        ["ffmpeg", "-v", "error", "-ss", f"{t0:.3f}", "-t", f"{dur:.3f}", "-i", str(video_path),
         "-vf", vf, "-f", "rawvideo", "-"],
        capture_output=True, check=True,
    ).stdout
    fsize = s * s
    n = len(raw) // fsize
    if n < 3:
        return round(t0, 3), 0.0

    m: List[float] = []
    for i in range(1, n):
        a = raw[(i - 1) * fsize:i * fsize]
        b = raw[i * fsize:(i + 1) * fsize]
        m.append(sum(abs(x - y) for x, y in zip(a, b)) / fsize)

    # 3-frame moving average to ignore single-frame noise
    sm = [sum(m[max(0, i - 1):min(len(m), i + 2)]) / len(m[max(0, i - 1):min(len(m), i + 2)]) for i in range(len(m))]
    peak_val = max(sm) if sm else 0.0
    if peak_val <= 1e-6:
        return round(t0, 3), 0.0

    if kind == "onset":
        idx = next((i for i, v in enumerate(sm) if v >= 0.5 * peak_val), 0)
    elif kind == "impact" and len(sm) > 4:
        falls = [sm[i] - sm[i + 3] for i in range(len(sm) - 3)]
        idx = max(range(len(falls)), key=lambda i: falls[i]) + 3
    else:
        idx = max(range(len(sm)), key=lambda i: sm[i])

    return round(t0 + (idx + 1) / SAMPLE_FPS, 3), round(peak_val, 2)


def verify_cue(video_path: str, sfx_path: str, at_s: float, region: Optional[str] = None,
               window: Optional[Tuple[float, float]] = None, kind: str = "peak", tolerance: float = 0.12) -> Dict[str, Any]:
    spk, slen = sound_peak(sfx_path)
    heard = at_s + spk
    w0, w1 = window if window else (max(0.0, at_s - SEARCH_PAD), at_s + max(0.3, slen) + SEARCH_PAD)
    seen, size = motion_peak(video_path, w0, w1, region=region, kind=kind)
    off = round(seen - heard, 3)
    return {
        "sfx": sfx_path,
        "placed_at_s": round(at_s, 3),
        "sound_peak_s": round(heard, 3),
        "movement_peak_s": seen,
        "offset_s": off,
        "shift_sound_by_s": off,
        "movement_size": size,
        "ok": abs(off) <= tolerance or size < 0.5,
    }
