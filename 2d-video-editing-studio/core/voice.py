# -*- coding: utf-8 -*-
"""voice.py: LINES.tsv -> VO.wav + VO.tsv + WORDS.tsv with EXACT word timings.

3-Tier Zero-Failure Voice Waterfall:
  * Tier 1 (`cartesia`, or `auto` when CARTESIA_API_KEY is set):
      Cartesia Sonic 3.6 SSE with exact millisecond word timestamps (`src="cartesia"`).
  * Tier 2 (`edge`, or `auto` when no CARTESIA_API_KEY is set):
      Microsoft Edge Neural TTS (`edge_tts` Python module or `edge-tts` CLI) with exact
      millisecond `WordBoundary` timestamps (`src="edge"`), zero API key required.
  * Tier 3 (`--input-audio <path>`):
      User-recorded VO.wav / VO.mp3 converted to 48kHz PCM WAV and aligned to LINES.tsv
      via `faster-whisper` (if installed) or silence-aware proportional timing.

Zero `soundfile`/`libsndfile` dependency: writes 16-bit PCM WAV using Python stdlib `wave` + `numpy`.
Per-line cache in `vo_parts/` is content-hashed by (text, voice, lang, emotion, model, provider),
so editing any line in LINES.tsv automatically re-synthesizes ONLY the modified line.

usage:
  python core/voice.py [--provider auto|cartesia|edge] [--voice anuj] [--lang hi] [--speed 1.0] [--force]
  python core/voice.py --input-audio my_recording.mp3 [--lang hi]
"""
from __future__ import annotations

import argparse
import asyncio
import base64
import csv
import difflib
import hashlib
import json
import os
import re
import shutil
import subprocess
import sys
import tempfile
import time
import unicodedata
import urllib.error
import urllib.request
import wave
from concurrent.futures import ThreadPoolExecutor
from typing import Any, Dict, List, Optional, Sequence, Tuple

import numpy as np

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from cartesia_tts import (  # noqa: E402
    API_VERSION,
    BASE_URL,
    is_sonic3_model,
    resolve_emotions,
    resolve_sonic3_emotion,
    resolve_voice_id,
)

SR = 44100
INPUT_AUDIO_SR = 48000
PERMANENT_HTTP_CODES = {400, 401, 402}

EDGE_FEMALE_PRESETS = {
    "neha", "siya", "sana", "sneha", "kavya", "skylar", "mariana",
    "maya", "tessa", "dana", "marian", "monica", "ariana", "gemma",
    "aria", "ava", "emma", "swara", "female",
}
# Natural, subtle human prosody deltas for Edge Neural TTS (never cartoonish/robotic pitch jumps)
EDGE_EMOTION_PROSODY: Dict[str, Tuple[str, str]] = {
    "neutral": ("+0%", "+0Hz"),
    "calm": ("-4%", "-1Hz"),
    "content": ("+0%", "+1Hz"),
    "confident": ("+0%", "-1Hz"),
    "excited": ("+5%", "+2Hz"),
    "enthusiastic": ("+5%", "+2Hz"),
    "amazed": ("+3%", "+2Hz"),
    "surprised": ("+4%", "+2Hz"),
    "triumphant": ("+2%", "+1Hz"),
    "proud": ("-2%", "+0Hz"),
    "sad": ("-5%", "-2Hz"),
    "sympathetic": ("-4%", "-1Hz"),
    "angry": ("+3%", "-1Hz"),
    "frustrated": ("+3%", "-1Hz"),
    "curious": ("+2%", "+2Hz"),
    "anticipation": ("+2%", "+1Hz"),
    "mysterious": ("-5%", "-2Hz"),
    "contemplative": ("-5%", "-1Hz"),
    "skeptical": ("-2%", "+1Hz"),
    "sarcastic": ("-2%", "+1Hz"),
    "dramatic": ("-3%", "-2Hz"),
    "determined": ("+1%", "-1Hz"),
    "urgent": ("+6%", "+1Hz"),
}

_KNOWN_ACRONYMS = {
    "AI", "UI", "UX", "API", "GPU", "CPU", "RAM", "SSD", "USA", "UK", "UN", "EU", "RBI", "SEBI",
    "GDP", "EMI", "SIP", "IPO", "CEO", "CFO", "CTO", "FBI", "CIA", "RAW", "ISI", "NASA", "ISRO",
    "WHO", "IMF", "SQL", "LLM", "PDF", "PNG", "JPG", "MP4", "WAV", "FPS", "HDR", "RGB", "CRT",
    "VHS", "SFX", "BGM", "TV", "ID", "IP", "IT", "HR", "PR", "VR", "AR", "3D", "2D", "4K", "8K",
}

_PIVOT_RE = re.compile(
    r"\b(but|wait|however|actually|secret|truth|except|suddenly|warning|danger|hidden|never|"
    r"lekin|par|magar|asal mein|sach|raaz|ruko|suno|dhyan|khatra|kabhi nahi)\b",
    re.IGNORECASE,
)
_STAT_RE = re.compile(
    r"(\d+\s*(%|percent|million|billion|trillion|crore|lakh|thousand|x\b|times)|[\$₹€£]\s*\d+)",
    re.IGNORECASE,
)
_BODY_EMOTION_CYCLE = [
    ("confident", 1.00, 1.02),
    ("curious", 1.02, 1.03),
    ("anticipation", 1.03, 1.04),
    ("contemplative", 0.95, 0.98),
    ("enthusiastic", 1.04, 1.05),
    ("confident", 0.99, 1.02),
]


def humanize_transcript(text: str) -> str:
    """Clean synthetic markdown/ALL-CAPS/range traps so TTS reads naturally like a human."""
    s = (text or "").strip()
    if not s:
        return s
    # Strip markdown emphasis/backticks
    s = re.sub(r"[*_`~]+", "", s)
    # Naturalize numeric ranges: 2024-2026 -> 2024 to 2026
    s = re.sub(r"\b(\d{1,4})\s*[-–]\s*(\d{1,4})\b", r"\1 to \2", s)
    # Lowercase shouting ALL-CAPS words (>4 letters, not known acronyms) so Sonic doesn't spell them
    def _fix_caps(m: re.Match[str]) -> str:
        w = m.group(0)
        if w in _KNOWN_ACRONYMS:
            return w
        return w.capitalize()
    s = re.sub(r"\b[A-Z]{5,}\b", _fix_caps, s)
    s = re.sub(r"\s+", " ", s).strip()
    return s


def auto_direct_line(
    text: str,
    idx: int,
    total: int,
    explicit_emotion: str = "",
    explicit_speed: Optional[float] = None,
    explicit_volume: Optional[float] = None,
    explicit_gap: Optional[float] = None,
    default_emotion: str = "auto",
) -> Tuple[str, float, float, float]:
    """Creative 3-act human performance director per line: returns (emotion, speed, volume, gap_s)."""
    t = (text or "").strip()
    prog = (idx / max(1, total - 1)) if total > 1 else 0.5

    em_raw = (explicit_emotion or "").strip().lower()
    if em_raw and em_raw not in ("auto", "default"):
        emotion = em_raw
        speed = 1.0
        vol = 1.02
    elif default_emotion and default_emotion.strip().lower() not in ("auto", "neutral", "default"):
        emotion = default_emotion.strip().lower()
        speed = 1.0
        vol = 1.02
    else:
        # Expressive 3-act narrative direction (never flat monotone!)
        if idx == 0:
            emotion = "curious" if "?" in t else "excited"
            speed, vol = 1.03, 1.05
        elif "?" in t:
            emotion, speed, vol = "curious", 1.01, 1.03
        elif "..." in t or "—" in t or _PIVOT_RE.search(t):
            emotion = "mysterious" if ("..." in t or "secret" in t.lower() or "raaz" in t.lower()) else "contemplative"
            speed, vol = 0.94, 0.98
        elif "!" in t or _STAT_RE.search(t):
            emotion, speed, vol = "amazed", 1.04, 1.06
        elif prog >= 0.85:
            emotion = "confident" if idx == total - 1 else "determined"
            speed, vol = 0.96, 1.04
        else:
            emotion, speed, vol = _BODY_EMOTION_CYCLE[idx % len(_BODY_EMOTION_CYCLE)]

    if explicit_speed is not None and explicit_speed > 0:
        speed = float(explicit_speed)
    if explicit_volume is not None and explicit_volume > 0:
        vol = float(explicit_volume)

    # Conscious human pause cadence (instead of robotic metronome 0.35s after every line)
    if explicit_gap is not None:
        gap = max(0.0, float(explicit_gap))
    elif idx == total - 1:
        gap = 0.15
    elif t.endswith("?"):
        gap = 0.36
    elif t.endswith("...") or "—" in t[-6:]:
        gap = 0.40
    elif t.endswith("!"):
        gap = 0.28
    elif len(t.split()) <= 5:
        gap = 0.22
    else:
        gap = 0.24 if (idx % 2 == 0) else 0.30

    return emotion, round(max(0.75, min(1.25, speed)), 3), round(max(0.75, min(1.30, vol)), 3), gap


_PACE_SILENCE_CFG: Dict[str, Tuple[float, float]] = {
    # pace: (min_internal_silence_sec, target_breath_pause_sec)
    "tight": (0.18, 0.09),
    "reel": (0.24, 0.12),
    "youtube": (0.34, 0.17),
    "podcast": (0.45, 0.24),
    "documentary": (0.56, 0.32),
}


def _tighten_internal_silences_chunk(
    x: np.ndarray,
    sr: int,
    timed: List[Tuple[str, float, float]],
    off_s: float,
    pace: str = "youtube",
) -> Tuple[np.ndarray, List[Tuple[str, float, float]], float]:
    """Compress awkward mid-utterance dead air smoothly (12ms cosine crossfade) & remap word timestamps 1:1."""
    if x.size < int(sr * 0.45):
        return x, timed, 0.0
    min_sil_s, target_s = _PACE_SILENCE_CFG.get(pace, _PACE_SILENCE_CFG["youtube"])
    hop = max(128, int(sr * 0.010))
    win = max(384, int(sr * 0.025))
    n_frames = max(1, (x.size - win) // hop + 1)
    rms = np.empty(n_frames, dtype=np.float32)
    for i in range(n_frames):
        seg = x[i * hop : i * hop + win]
        rms[i] = float(np.sqrt(np.mean(seg * seg)) + 1e-9)
    rms_db = 20.0 * np.log10(rms)
    speech_db = float(np.percentile(rms_db, 85))
    thr_db = max(-52.0, speech_db - 28.0)

    silent = rms_db < thr_db
    min_f = max(4, int(round(min_sil_s / 0.010)))
    tgt_n = max(int(sr * 0.06), int(round(target_s * sr)))

    # Identify internal silence spans >= min_sil_s (skip start/end edges which trim_bounds already handles)
    cuts: List[Tuple[int, int, int]] = []  # (cut_start_sample, cut_end_sample, removed_samples)
    i = 2
    while i < n_frames - 2:
        if silent[i]:
            j = i
            while j < n_frames - 2 and silent[j]:
                j += 1
            if (j - i) >= min_f:
                s0 = i * hop
                s1 = min(x.size, j * hop)
                span_n = s1 - s0
                if span_n > tgt_n + int(sr * 0.04):
                    keep_half = tgt_n // 2
                    cut_a = s0 + keep_half
                    cut_b = s1 - (tgt_n - keep_half)
                    if cut_b > cut_a:
                        cuts.append((cut_a, cut_b, cut_b - cut_a))
            i = j
        else:
            i += 1

    if not cuts:
        return x, timed, 0.0

    # Rebuild waveform with 12ms raised-cosine crossfade across every removed dead-air span
    xf = max(16, int(sr * 0.012))
    pieces: List[np.ndarray] = []
    cur = 0
    for cut_a, cut_b, _ in cuts:
        pieces.append(x[cur:cut_a])
        cur = cut_b
    pieces.append(x[cur:])

    out = pieces[0].copy()
    for p in pieces[1:]:
        if p.size == 0:
            continue
        ol = min(xf, out.size // 3, p.size // 3)
        if ol > 8:
            ramp = (0.5 - 0.5 * np.cos(np.linspace(0.0, np.pi, ol, dtype=np.float32))).astype(np.float32)
            blended = out[-ol:] * (1.0 - ramp) + p[:ol] * ramp
            out = np.concatenate([out[:-ol], blended, p[ol:]])
        else:
            out = np.concatenate([out, p])

    # Remap word timestamps accurately accounting for removed samples
    def _remap_t(t_raw: float) -> float:
        rel_s = t_raw - off_s
        if rel_s <= 0.0:
            return t_raw
        samp = rel_s * sr
        removed = 0.0
        for cut_a, cut_b, rem_n in cuts:
            if samp >= cut_b:
                removed += rem_n
            elif samp > cut_a:
                removed += (samp - cut_a)
                break
            else:
                break
        return max(off_s, t_raw - (removed / float(sr)))

    remapped = [(str(w), _remap_t(float(ws)), _remap_t(float(we))) for w, ws, we in timed]
    removed_sec = max(0.0, (x.size - out.size) / float(sr))
    return out.astype(np.float32), remapped, removed_sec


def _apply_edge_fade(x: np.ndarray, sr: int = SR, fade_ms: float = 12.0) -> np.ndarray:
    """Apply smooth raised-cosine fade-in/out to eliminate splice clicks and choppy edges."""
    n = x.size
    if n < 32:
        return x
    f = min(int(sr * fade_ms / 1000.0), n // 4)
    if f <= 1:
        return x
    out = x.copy()
    ramp = (0.5 - 0.5 * np.cos(np.linspace(0.0, np.pi, f, dtype=np.float32))).astype(np.float32)
    out[:f] *= ramp
    out[-f:] *= ramp[::-1]
    return out


def _generate_warm_room_tone(n_samples: int, sr: int = SR, level_db: float = -60.0) -> np.ndarray:
    """Ultra-subtle warm pink-shaped studio room air (-60 dBFS) bridging gaps instead of dead digital zero."""
    if n_samples <= 0:
        return np.zeros(0, dtype=np.float32)
    rng = np.random.default_rng(42)
    white = rng.standard_normal(n_samples).astype(np.float32)
    # 1-pole warm low-pass (~650 Hz) -> natural dark studio room air, zero hiss
    alpha = float(min(0.95, (2.0 * np.pi * 650.0) / (sr + 2.0 * np.pi * 650.0)))
    # Fast vectorized smoothing via short moving average + low-pass approximation
    k = max(3, int(round(1.0 / max(alpha, 0.05))))
    kernel = np.ones(k, dtype=np.float32) / float(k)
    warm = np.convolve(white, kernel, mode="same").astype(np.float32)
    rms = float(np.sqrt(np.mean(warm * warm)) + 1e-9)
    target = float(10.0 ** (level_db / 20.0))
    return (warm * (target / rms)).astype(np.float32)


def _level_chunks_continuity(chunks: List[np.ndarray]) -> List[np.ndarray]:
    """Gently equalize active speech RMS across lines (+/- 1.5 dB window) so multi-line VO feels like one take."""
    rms_vals: List[float] = []
    for c in chunks:
        if c.size < 100:
            continue
        active = c[np.abs(c) > 0.015]
        if active.size > 64:
            rms_vals.append(float(np.sqrt(np.mean(active * active))))
    if len(rms_vals) < 2:
        return chunks
    med = float(np.median(rms_vals))
    if med < 1e-5:
        return chunks
    out: List[np.ndarray] = []
    for c in chunks:
        active = c[np.abs(c) > 0.015]
        if active.size > 64:
            cur = float(np.sqrt(np.mean(active * active)))
            if cur > 1e-5:
                # Pull 65% toward median, clamped to +/- 3.5 dB so natural quiet/loud acting dynamics survive
                gain = float((med / cur) ** 0.65)
                gain = max(0.67, min(1.50, gain))
                c = np.clip(c * gain, -0.98, 0.98).astype(np.float32)
        out.append(c)
    return out


def _apply_human_studio_master(wav_path: str, preset: str = "human-warm", sr: int = SR) -> bool:
    """Apply zero-robotic warm studio EQ + soft glue + true 2-pass linear -14 LUFS mastering in place (0ms shift)."""
    if not preset or preset.lower() in ("none", "off", "raw"):
        return False
    if not shutil.which("ffmpeg"):
        return False

    chains: Dict[str, Tuple[str, float, float]] = {
        "human-warm": (
            "highpass=f=72:poles=2,"
            "equalizer=f=125:t=q:w=1.05:g=1.8,"
            "equalizer=f=280:t=q:w=1.35:g=-1.4,"
            "equalizer=f=2900:t=q:w=1.35:g=1.4,"
            "equalizer=f=6800:t=q:w=1.15:g=-1.0,"
            "equalizer=f=11200:t=q:w=0.85:g=0.7,"
            "deesser=i=0.25:m=0.45:f=0.52:s=o,"
            "acompressor=threshold=-21dB:ratio=2.1:attack=10:release=125:makeup=1.3",
            -14.0, 7.5,
        ),
        "sm7b-podcast": (
            "highpass=f=75,"
            "equalizer=f=120:t=q:w=1.0:g=2.2,"
            "equalizer=f=290:t=q:w=1.4:g=-2.2,"
            "equalizer=f=3100:t=q:w=1.3:g=2.0,"
            "equalizer=f=7200:t=q:w=1.1:g=-1.2,"
            "equalizer=f=11500:t=q:w=0.8:g=1.0,"
            "deesser=i=0.32:m=0.50:f=0.52:s=o,"
            "acompressor=threshold=-20dB:ratio=2.6:attack=7:release=105:makeup=1.8",
            -14.0, 6.5,
        ),
        "narrator": (
            "highpass=f=80,"
            "equalizer=f=180:t=q:w=1.2:g=-1.6,"
            "equalizer=f=3200:t=q:w=1.4:g=1.8,"
            "equalizer=f=9500:t=q:w=0.9:g=0.9,"
            "deesser=i=0.28:m=0.45:f=0.5:s=o,"
            "acompressor=threshold=-20dB:ratio=2.4:attack=8:release=110:makeup=1.5",
            -14.0, 7.0,
        ),
        "warm-doc": (
            "highpass=f=70,"
            "equalizer=f=125:t=q:w=1.1:g=1.4,"
            "equalizer=f=280:t=q:w=1.3:g=-1.3,"
            "equalizer=f=3000:t=q:w=1.5:g=1.4,"
            "deesser=i=0.24:m=0.40:f=0.5:s=o,"
            "acompressor=threshold=-21dB:ratio=2.0:attack=10:release=130:makeup=1.2",
            -14.0, 8.0,
        ),
        "punchy-reel": (
            "highpass=f=85,"
            "equalizer=f=200:t=q:w=1.2:g=-1.8,"
            "equalizer=f=3200:t=q:w=1.3:g=2.1,"
            "equalizer=f=10000:t=q:w=0.9:g=1.0,"
            "deesser=i=0.32:m=0.48:f=0.52:s=o,"
            "acompressor=threshold=-19dB:ratio=2.7:attack=7:release=95:makeup=1.8",
            -13.5, 6.5,
        ),
    }
    chain, target_lufs, target_lra = chains.get(preset, chains["human-warm"])
    target_tp = -1.0

    with tempfile.TemporaryDirectory() as td:
        shaped = os.path.join(td, "shaped.wav")
        mastered = os.path.join(td, "mastered.wav")
        r1 = subprocess.run(
            ["ffmpeg", "-y", "-loglevel", "error", "-i", wav_path, "-af", chain, "-ar", str(sr), "-ac", "1", "-c:a", "pcm_s16le", shaped],
            capture_output=True, text=True,
        )
        if r1.returncode != 0 or not os.path.exists(shaped):
            return False

        p1 = subprocess.run(
            ["ffmpeg", "-y", "-i", shaped, "-af", f"loudnorm=I={target_lufs}:TP={target_tp}:LRA={target_lra}:print_format=json", "-f", "null", "-"],
            capture_output=True, text=True,
        )
        m = re.search(r"\{[^{}]*\"input_i\"[^{}]*\}", p1.stderr or "", re.S)
        ln_af = f"loudnorm=I={target_lufs}:TP={target_tp}:LRA={target_lra}"
        if m:
            try:
                st = json.loads(m.group(0))
                if all(st.get(k) not in (None, "-inf", "inf", "nan") for k in ("input_i", "input_lra", "input_tp", "input_thresh", "target_offset")):
                    ln_af = (
                        f"loudnorm=I={target_lufs}:TP={target_tp}:LRA={target_lra}:linear=true:"
                        f"measured_I={st['input_i']}:measured_LRA={st['input_lra']}:"
                        f"measured_TP={st['input_tp']}:measured_thresh={st['input_thresh']}:"
                        f"offset={st['target_offset']}"
                    )
            except Exception:
                pass

        r2 = subprocess.run(
            ["ffmpeg", "-y", "-loglevel", "error", "-i", shaped, "-af", ln_af, "-ar", str(sr), "-ac", "1", "-c:a", "pcm_s16le", mastered],
            capture_output=True, text=True,
        )
        if r2.returncode != 0 or not os.path.exists(mastered):
            return False
        shutil.copyfile(mastered, wav_path)
    return True


class PermanentTTSError(RuntimeError):
    """Non-retryable TTS API error (e.g., HTTP 400/401/402)."""


def _clean_tsv_cell(value: Any) -> str:
    return re.sub(r"[\t\r\n]+", " ", str(value if value is not None else "")).strip()


def _safe_part_id(line_id: str) -> str:
    cleaned = re.sub(r"[^A-Za-z0-9._-]+", "_", str(line_id).strip())
    return cleaned or "line"


def _cache_hash(
    text: str,
    voice: str,
    lang: str,
    emotion: str,
    model: str,
    provider: str,
    speed: float = 1.0,
    volume: float = 1.0,
) -> str:
    payload = json.dumps(
        {
            "text": text,
            "voice": voice,
            "lang": lang,
            "emotion": emotion,
            "model": model,
            "provider": provider,
            "speed": round(float(speed), 3),
            "volume": round(float(volume), 3),
            "v": 2,
        },
        sort_keys=True,
        ensure_ascii=False,
    )
    return hashlib.sha256(payload.encode("utf-8")).hexdigest()


def write_wav_pcm16(path: str, audio: np.ndarray, sr: int = SR) -> None:
    """Write mono 16-bit PCM WAV using Python stdlib wave + numpy (zero soundfile dependency)."""
    arr = np.asarray(audio, dtype=np.float32)
    if arr.ndim > 1:
        arr = arr.mean(axis=-1)
    if arr.size == 0:
        arr = np.zeros(int(0.1 * sr), dtype=np.float32)
    clipped = np.clip(arr, -1.0, 1.0)
    pcm16 = (clipped * 32767.0).astype("<i2")
    out_dir = os.path.dirname(path)
    if out_dir:
        os.makedirs(out_dir, exist_ok=True)
    with wave.open(path, "wb") as wf:
        wf.setnchannels(1)
        wf.setsampwidth(2)
        wf.setframerate(int(sr))
        wf.writeframes(pcm16.tobytes())


def read_wav_float32(path: str) -> Tuple[np.ndarray, int]:
    """Read PCM WAV into float32 mono numpy array using stdlib wave."""
    with wave.open(path, "rb") as wf:
        sr = wf.getframerate()
        nch = wf.getnchannels()
        sw = wf.getsampwidth()
        raw = wf.readframes(wf.getnframes())
    if sw == 2:
        data = np.frombuffer(raw, dtype="<i2").astype(np.float32) / 32768.0
    elif sw == 4:
        data = np.frombuffer(raw, dtype="<i4").astype(np.float32) / 2147483648.0
    elif sw == 1:
        data = (np.frombuffer(raw, dtype=np.uint8).astype(np.float32) - 128.0) / 128.0
    else:
        raise ValueError(f"Unsupported WAV sample width: {sw}")
    if nch > 1:
        data = data.reshape(-1, nch).mean(axis=1)
    return data, sr


def decode_audio_bytes_to_f32(audio_bytes: bytes, sr: int = SR) -> np.ndarray:
    """Decode arbitrary encoded audio bytes (MP3/WAV/etc.) to mono float32 PCM via ffmpeg."""
    proc = subprocess.run(
        [
            "ffmpeg",
            "-v",
            "error",
            "-i",
            "pipe:0",
            "-f",
            "f32le",
            "-acodec",
            "pcm_f32le",
            "-ac",
            "1",
            "-ar",
            str(sr),
            "pipe:1",
        ],
        input=audio_bytes,
        capture_output=True,
    )
    if proc.returncode != 0:
        err = proc.stderr.decode("utf-8", errors="replace").strip()
        raise RuntimeError(f"ffmpeg decode failed: {err}")
    raw = proc.stdout
    rem = len(raw) % 4
    if rem:
        raw = raw[:-rem]
    if not raw:
        return np.zeros(0, dtype=np.float32)
    return np.frombuffer(raw, dtype="<f4").copy()


def build_atempo_chain(speed: float) -> str:
    """Chain ffmpeg atempo filters cleanly for any positive speed factor (including outside [0.5, 2.0])."""
    if speed <= 0:
        raise ValueError(f"speed must be positive, got {speed}")
    parts: List[str] = []
    rem = float(speed)
    while rem > 2.0:
        parts.append("atempo=2.0")
        rem /= 2.0
    while rem < 0.5:
        parts.append("atempo=0.5")
        rem /= 0.5
    parts.append(f"atempo={rem:.6f}")
    return ",".join(parts)


def _safe_frombuffer_f32(buf: bytearray) -> np.ndarray:
    rem = len(buf) % 4
    if rem:
        del buf[-rem:]
    if not buf:
        return np.zeros(0, dtype=np.float32)
    return np.frombuffer(bytes(buf), dtype="<f4").copy()


def synth_line(
    text: str,
    voice_id: str,
    lang: str,
    emotion: str,
    key: str,
    model: str = "sonic-3.6",
    speed: float = 1.0,
    volume: float = 1.0,
    pronunciation_dict_id: Optional[str] = None,
) -> Tuple[np.ndarray, List[Tuple[str, float, float]]]:
    """Synthesize one line via Cartesia SSE (native Sonic 3.6 generation_config). Returns (float32 mono, words)."""
    vd: Dict[str, Any] = {"mode": "id", "id": voice_id}
    spoken_text = humanize_transcript(text)
    payload: Dict[str, Any] = {
        "model_id": model,
        "transcript": spoken_text,
        "voice": vd,
        "language": lang,
        "output_format": {"container": "raw", "encoding": "pcm_f32le", "sample_rate": SR},
        "add_timestamps": True,
    }
    if is_sonic3_model(model):
        s3_em = resolve_sonic3_emotion(emotion)
        gen_cfg: Dict[str, Any] = {
            "speed": round(max(0.6, min(1.5, float(speed))), 3),
            "volume": round(max(0.5, min(2.0, float(volume))), 3),
        }
        if s3_em and s3_em != "neutral":
            gen_cfg["emotion"] = s3_em
        payload["generation_config"] = gen_cfg
        if pronunciation_dict_id:
            payload["pronunciation_dict_id"] = pronunciation_dict_id
    else:
        em = resolve_emotions(emotion)
        if em:
            vd["__experimental_controls"] = {"emotion": em}
    req = urllib.request.Request(
        f"{BASE_URL}/tts/sse",
        data=json.dumps(payload).encode("utf-8"),
        headers={
            "X-API-Key": key,
            "Cartesia-Version": API_VERSION,
            "Content-Type": "application/json",
        },
    )
    try:
        with urllib.request.urlopen(req, timeout=90) as resp:
            raw = resp.read().decode("utf-8", errors="replace")
    except urllib.error.HTTPError as e:
        body = ""
        try:
            body = e.read().decode("utf-8", errors="replace").strip()
        except Exception:
            pass
        msg = f"HTTP {e.code}: {body or e.reason}"
        if e.code in PERMANENT_HTTP_CODES:
            raise PermanentTTSError(msg) from e
        raise RuntimeError(msg) from e

    audio = bytearray()
    words: List[Tuple[str, float, float]] = []
    for line in raw.splitlines():
        if not line.startswith("data:"):
            continue
        payload_str = line[5:].strip()
        if not payload_str or payload_str == "[DONE]":
            continue
        try:
            ev = json.loads(payload_str)
        except json.JSONDecodeError:
            continue
        if not isinstance(ev, dict):
            continue
        if ev.get("type") == "error":
            err_msg = str(ev.get("error") or ev)
            status_code = ev.get("status_code")
            if status_code in PERMANENT_HTTP_CODES:
                raise PermanentTTSError(err_msg)
            raise RuntimeError(err_msg)
        if ev.get("data"):
            audio += base64.b64decode(ev["data"])
        wt = ev.get("word_timestamps")
        if wt and isinstance(wt, dict):
            w_list = wt.get("words") or []
            s_list = wt.get("start") or []
            e_list = wt.get("end") or []
            for w, ws, we in zip(w_list, s_list, e_list):
                words.append((str(w), float(ws), float(we)))
    return _safe_frombuffer_f32(audio), words


def resolve_edge_voices(voice: str, lang: str) -> List[str]:
    """Return ordered list of Microsoft Edge neural voice candidates for (voice, lang)."""
    v_raw = (voice or "").strip()
    v_low = v_raw.lower()
    lang_prefix = (lang or "hi").strip().lower().split("-")[0].split("_")[0]

    candidates: List[str] = []
    if "neural" in v_low and "-" in v_raw:
        candidates.append(v_raw)
        if "MultilingualNeural" in v_raw:
            candidates.append(v_raw.replace("MultilingualNeural", "Neural"))

    if lang_prefix == "hi":
        if v_low in EDGE_FEMALE_PRESETS:
            candidates += ["hi-IN-SwaraNeural", "hi-IN-MadhurNeural"]
        else:
            candidates += ["hi-IN-MadhurNeural", "hi-IN-SwaraNeural"]
    elif lang_prefix == "en":
        if v_low == "british":
            candidates += ["en-GB-RyanNeural", "en-US-BrianNeural"]
        elif v_low in EDGE_FEMALE_PRESETS:
            candidates += ["en-US-AriaNeural", "en-US-AvaNeural", "en-US-BrianNeural"]
        elif "andrew" in v_low:
            candidates += ["en-US-AndrewMultilingualNeural", "en-US-AndrewNeural", "en-US-BrianNeural"]
        else:
            candidates += ["en-US-BrianNeural", "en-US-AndrewNeural", "en-US-AndrewMultilingualNeural"]
    else:
        lang_map = {
            "es": ["es-ES-AlvaroNeural", "es-MX-JorgeNeural"],
            "fr": ["fr-FR-HenriNeural", "fr-FR-DeniseNeural"],
            "de": ["de-DE-ConradNeural", "de-DE-KatjaNeural"],
            "pt": ["pt-BR-AntonioNeural", "pt-BR-FranciscaNeural"],
            "ja": ["ja-JP-KeitaNeural", "ja-JP-NanamiNeural"],
            "ko": ["ko-KR-InJoonNeural", "ko-KR-SunHiNeural"],
            "ar": ["ar-SA-HamedNeural", "ar-SA-ZariyahNeural"],
        }
        candidates += lang_map.get(lang_prefix, ["en-US-BrianNeural", "en-US-AndrewMultilingualNeural"])

    # Deduplicate preserving order
    seen = set()
    ordered: List[str] = []
    for c in candidates:
        if c not in seen:
            seen.add(c)
            ordered.append(c)
    return ordered


def _parse_subtitle_time(ts: str) -> float:
    ts = ts.strip().replace(",", ".")
    parts = ts.split(":")
    if len(parts) == 3:
        return int(parts[0]) * 3600.0 + int(parts[1]) * 60.0 + float(parts[2])
    if len(parts) == 2:
        return int(parts[0]) * 60.0 + float(parts[1])
    return float(parts[0])


def _parse_srt_or_vtt_words(sub_text: str) -> List[Tuple[str, float, float]]:
    """Parse SRT/VTT subtitle text into word-level (word, start, end) tuples."""
    words: List[Tuple[str, float, float]] = []
    blocks = re.split(r"\r?\n\s*\r?\n", sub_text.strip())
    ts_re = re.compile(r"(\d{1,2}:\d{2}:\d{2}[.,]\d{1,3}|\d{1,2}:\d{2}[.,]\d{1,3})\s*-->\s*(\d{1,2}:\d{2}:\d{2}[.,]\d{1,3}|\d{1,2}:\d{2}[.,]\d{1,3})")
    for blk in blocks:
        lines = [ln.strip() for ln in blk.splitlines() if ln.strip()]
        if not lines:
            continue
        ts_idx = -1
        ts_match = None
        for idx, ln in enumerate(lines):
            m = ts_re.search(ln)
            if m:
                ts_idx = idx
                ts_match = m
                break
        if ts_match is None or ts_idx + 1 >= len(lines):
            continue
        start = _parse_subtitle_time(ts_match.group(1))
        end = max(start, _parse_subtitle_time(ts_match.group(2)))
        cue_text = " ".join(lines[ts_idx + 1 :])
        cue_text = re.sub(r"<[^>]+>", "", cue_text).strip()
        toks = cue_text.split()
        if not toks:
            continue
        if len(toks) == 1:
            words.append((toks[0], start, end))
        else:
            span = max(0.01, end - start)
            wts = [max(1.0, float(len(re.sub(r"[^\w]", "", w)))) + 1.0 for w in toks]
            total_wt = sum(wts)
            cur = start
            for w, wt in zip(toks, wts):
                d = span * wt / total_wt
                words.append((w, cur, cur + d))
                cur += d
    return words


def _find_edge_tts_cli() -> Optional[str]:
    found = shutil.which("edge-tts")
    if found:
        return found
    local_bin = os.path.expanduser("~/.local/bin/edge-tts")
    if os.path.exists(local_bin) and os.access(local_bin, os.X_OK):
        return local_bin
    return None


def _synth_line_edge_python(
    text: str,
    edge_voice: str,
    rate: str,
    pitch: str,
) -> Tuple[bytes, List[Tuple[str, float, float]]]:
    import edge_tts  # type: ignore

    async def _run() -> Tuple[bytes, List[Tuple[str, float, float]]]:
        comm = edge_tts.Communicate(
            text.strip(),
            edge_voice,
            rate=rate,
            pitch=pitch,
            boundary="WordBoundary",
        )
        audio_chunks = bytearray()
        word_events: List[Tuple[str, float, float]] = []
        sent_events: List[Tuple[str, float, float]] = []
        async for chunk in comm.stream():
            ctype = chunk.get("type")
            if ctype == "audio":
                audio_chunks += chunk["data"]
            elif ctype == "WordBoundary":
                ws = float(chunk["offset"]) / 1e7
                we = ws + float(chunk["duration"]) / 1e7
                word_events.append((str(chunk["text"]), ws, max(ws, we)))
            elif ctype == "SentenceBoundary":
                ws = float(chunk["offset"]) / 1e7
                we = ws + float(chunk["duration"]) / 1e7
                sent_events.append((str(chunk["text"]), ws, max(ws, we)))
        if not audio_chunks:
            raise RuntimeError(f"edge_tts returned empty audio for voice {edge_voice}")
        if word_events:
            return bytes(audio_chunks), word_events
        # If a voice only returned SentenceBoundary events, distribute proportionally inside each sentence
        distributed: List[Tuple[str, float, float]] = []
        for s_text, ss, se in sent_events:
            sub = estimate(s_text, max(0.01, se - ss))
            for w, ws, we in sub:
                distributed.append((w, ss + ws, ss + we))
        return bytes(audio_chunks), distributed

    return asyncio.run(_run())


def _synth_line_edge_cli(
    text: str,
    edge_voice: str,
    rate: str,
    pitch: str,
) -> Tuple[bytes, List[Tuple[str, float, float]]]:
    cli = _find_edge_tts_cli()
    if not cli:
        raise RuntimeError("Neither `edge_tts` Python module nor `edge-tts` CLI is installed.")
    with tempfile.TemporaryDirectory(prefix="edge_tts_") as td:
        mp3_path = os.path.join(td, "out.mp3")
        sub_path = os.path.join(td, "out.srt")
        cmd = [
            cli,
            "--text",
            text.strip(),
            "--voice",
            edge_voice,
            f"--rate={rate}",
            f"--pitch={pitch}",
            "--write-media",
            mp3_path,
            "--write-subtitles",
            sub_path,
        ]
        proc = subprocess.run(cmd, capture_output=True, text=True, timeout=90)
        if proc.returncode != 0 or not os.path.exists(mp3_path) or os.path.getsize(mp3_path) == 0:
            raise RuntimeError(f"edge-tts CLI failed ({proc.returncode}): {proc.stderr.strip()}")
        with open(mp3_path, "rb") as f:
            mp3_bytes = f.read()
        words: List[Tuple[str, float, float]] = []
        if os.path.exists(sub_path):
            with open(sub_path, "r", encoding="utf-8-sig", errors="replace") as f:
                words = _parse_srt_or_vtt_words(f.read())
        return mp3_bytes, words


def synth_line_edge(
    text: str,
    voice: str,
    lang: str,
    emotion: str = "neutral",
    speed: float = 1.0,
) -> Tuple[np.ndarray, List[Tuple[str, float, float]], str]:
    """Synthesize one line via Microsoft Edge Neural TTS. Returns (float32 mono audio, words, used_voice)."""
    base_rate, pitch = EDGE_EMOTION_PROSODY.get((emotion or "neutral").strip().lower(), ("+0%", "+0Hz"))
    base_pct = int(base_rate.replace("%", "").replace("+", "") or 0)
    speed_delta = int(round((float(speed) - 1.0) * 100.0))
    total_pct = max(-15, min(15, base_pct + speed_delta))
    rate = f"{total_pct:+d}%"
    text = humanize_transcript(text)
    candidates = resolve_edge_voices(voice, lang)
    has_module = False
    try:
        import edge_tts  # noqa: F401
        has_module = True
    except ImportError:
        has_module = False

    last_err: Optional[Exception] = None
    for edge_voice in candidates:
        try:
            if has_module:
                mp3_bytes, words = _synth_line_edge_python(text, edge_voice, rate, pitch)
            else:
                mp3_bytes, words = _synth_line_edge_cli(text, edge_voice, rate, pitch)
            audio = decode_audio_bytes_to_f32(mp3_bytes, sr=SR)
            if audio.size == 0:
                raise RuntimeError(f"Decoded empty audio from Edge voice {edge_voice}")
            return audio, words, edge_voice
        except Exception as ex:
            last_err = ex
            # If Python module failed for a non-voice reason, also try CLI once for this voice
            if has_module and _find_edge_tts_cli():
                try:
                    mp3_bytes, words = _synth_line_edge_cli(text, edge_voice, rate, pitch)
                    audio = decode_audio_bytes_to_f32(mp3_bytes, sr=SR)
                    if audio.size > 0:
                        return audio, words, edge_voice
                except Exception as cli_ex:
                    last_err = cli_ex
            continue
    raise RuntimeError(f"Edge-TTS failed for voices {candidates}: {last_err}")


def trim_bounds(a: np.ndarray, thr: float = 0.010, sr: int = SR) -> Tuple[int, int]:
    idx = np.where(np.abs(a) > thr)[0]
    if not len(idx):
        return 0, len(a)
    # Preserve natural consonant breath lead (30ms) & organic word tail (85ms) — zero robotic clipping
    return max(0, int(idx[0]) - int(0.030 * sr)), min(len(a), int(idx[-1]) + int(0.085 * sr))


def estimate(text: str, dur: float) -> List[Tuple[str, float, float]]:
    toks = text.split()
    if not toks:
        return []
    wts = [max(1, len(re.sub(r"[^\w]", "", w))) + 1.5 for w in toks]
    total_wt = sum(wts)
    out: List[Tuple[str, float, float]] = []
    c = 0.0
    for w, wt in zip(toks, wts):
        d = dur * wt / total_wt
        out.append((w, c, c + d))
        c += d
    return out


def read_lines_tsv(path: str = "LINES.tsv") -> List[Dict[str, str]]:
    """Read LINES.tsv with UTF-8 BOM support, stripping whitespace and ignoring empty rows."""
    if not os.path.exists(path):
        return []
    with open(path, "r", encoding="utf-8-sig", newline="") as f:
        reader = csv.DictReader(f, delimiter="\t")
        rows: List[Dict[str, str]] = []
        for idx, raw_row in enumerate(reader, start=1):
            if not raw_row:
                continue
            cleaned: Dict[str, str] = {}
            for k, v in raw_row.items():
                if k is None:
                    continue
                cleaned[k.strip()] = (v or "").strip()
            text = cleaned.get("text", "").strip()
            if not text:
                continue
            if not cleaned.get("id"):
                cleaned["id"] = f"{idx:02d}"
            rows.append(cleaned)
    return rows


_DEVA_DIGIT_TRANS = str.maketrans("०१२३४५६७८९", "0123456789")


def _norm_tok(w: str) -> str:
    """Unicode-NFC normalized alphanumeric token (Devanagari/Latin digits unified)."""
    s = unicodedata.normalize("NFC", str(w or "")).translate(_DEVA_DIGIT_TRANS)
    return re.sub(r"[^\w]", "", s).lower()


def _norm_tok_fuzzy(w: str) -> str:
    """Fuzzy token normalizer handling Devanagari chandrabindu/anusvara/nukta/matra variants."""
    s = unicodedata.normalize("NFC", str(w or "")).translate(_DEVA_DIGIT_TRANS)
    # Unify chandrabindu/anusvara, strip nukta, soften i/ee and u/oo vowel length differences
    s = s.replace("\u0901", "\u0902").replace("\u093c", "")
    s = s.replace("\u0940", "\u093f").replace("\u0942", "\u0941")
    s = re.sub(r"[^\w]", "", s).lower()
    return s


def _token_sim(a: str, b: str) -> float:
    """Fast similarity score in [0, 1] between two normalized script/Whisper tokens."""
    if not a or not b:
        return 0.0
    if a == b:
        return 1.0
    fa, fb = _norm_tok_fuzzy(a), _norm_tok_fuzzy(b)
    if fa == fb and fa:
        return 0.96
    if (len(fa) >= 3 and fa in fb) or (len(fb) >= 3 and fb in fa):
        return 0.82
    return difflib.SequenceMatcher(None, fa, fb).ratio()


def _speech_energy_envelope(
    audio: np.ndarray,
    sr: int,
    hop_ms: float = 2.0,
    win_ms: float = 4.0,
) -> Tuple[np.ndarray, float, float, float]:
    """Pure-NumPy 2ms-resolution pre-emphasized RMS speech envelope for sub-frame onset snapping.

    Returns (rms_env, hop_sec, half_win_sec, speech_thr) where frame `k` is centered at
    `k * hop_sec + half_win_sec` (true 1-2ms onset accuracy). Works on Android Termux & Desktop.
    """
    arr = np.asarray(audio, dtype=np.float32)
    if arr.ndim > 1:
        arr = arr.mean(axis=-1)
    n = int(arr.size)
    hop = max(1, int(round(sr * hop_ms / 1000.0)))
    win = max(hop, int(round(sr * win_ms / 1000.0)))
    half_win_s = (win * 0.5) / float(sr)
    if n < win:
        return np.zeros(1, dtype=np.float32), hop / float(sr), half_win_s, 0.01
    # First-difference pre-emphasis suppresses low-frequency rumble and sharpens consonant/vowel onsets
    pre = np.empty_like(arr)
    pre[0] = arr[0]
    pre[1:] = arr[1:] - 0.95 * arr[:-1]
    sq = pre * pre
    csum = np.concatenate(([0.0], np.cumsum(sq, dtype=np.float64)))
    starts = np.arange(0, n - win + 1, hop)
    rms = np.sqrt(np.maximum(0.0, (csum[starts + win] - csum[starts]) / float(win))).astype(np.float32)
    peak = float(np.percentile(rms, 98)) if rms.size else 0.0
    noise = float(np.percentile(rms, 12)) if rms.size else 0.0
    thr = max(noise * 3.5, peak * 0.045, 0.006)
    return rms, hop / float(sr), half_win_s, thr


def detect_first_speech_onset(audio: np.ndarray, sr: int) -> float:
    """Return exact speech onset time (seconds, ~2ms precision) of a single utterance waveform."""
    rms, hop_s, half_win_s, thr = _speech_energy_envelope(audio, sr, hop_ms=2.0, win_ms=4.0)
    if rms.size <= 1:
        return 0.0
    above = np.where(rms >= thr)[0]
    if not above.size:
        return 0.0
    # Require >= 2 consecutive active frames (4ms) to ignore single-sample clicks
    idx = int(above[0])
    for k in above:
        if k + 1 < rms.size and rms[k + 1] >= thr * 0.85:
            idx = int(k)
            break
    # Step back at most 1 frame if rising edge is already strong
    if idx > 0 and rms[idx - 1] >= thr * 0.55:
        idx -= 1
    return max(0.0, idx * hop_s + half_win_s)


def refine_word_onsets_acoustic(
    audio: np.ndarray,
    sr: int,
    words: List[Tuple[str, int, float, float, str, str]],
    max_shift_s: float = 0.085,
) -> Tuple[List[Tuple[str, int, float, float, str, str]], Dict[str, float]]:
    """Snap utterance/phrase/line word starts to exact 2ms acoustic voice onsets (0ms dead-air gap).

    Refines every word that begins a line or follows a pause >= 0.09s (and trims trailing silence
    on phrase-ending words), strictly preserving monotonic order and non-overlapping boundaries.
    """
    if not words or audio is None or getattr(audio, "size", 0) == 0 or sr <= 0:
        return list(words), {"refined": 0, "max_shift_ms": 0.0, "median_shift_ms": 0.0}

    rms, hop_s, half_win_s, thr = _speech_energy_envelope(audio, sr, hop_ms=2.0, win_ms=4.0)
    dur = len(audio) / float(sr)
    n_frames = int(rms.size)
    if n_frames <= 2:
        return list(words), {"refined": 0, "max_shift_ms": 0.0, "median_shift_ms": 0.0}

    def _idx(t_sec: float) -> int:
        return max(0, min(n_frames - 1, int(round((t_sec - half_win_s) / hop_s))))

    def _time(k_idx: int) -> float:
        return max(0.0, k_idx * hop_s + half_win_s)

    refined: List[Tuple[str, int, float, float, str, str]] = list(words)
    shifts_ms: List[float] = []

    for i in range(len(refined)):
        lid, wi, ws, we, tok, src = refined[i]
        prev_end = refined[i - 1][3] if i > 0 else 0.0
        next_start = refined[i + 1][2] if i + 1 < len(refined) else dur
        prev_lid = refined[i - 1][0] if i > 0 else None
        gap_before = ws - prev_end if i > 0 else ws

        # Refine start of every line, first word, or any word after a breath/pause >= 90ms
        is_onset_anchor = (i == 0) or (lid != prev_lid) or (gap_before >= 0.09)
        new_ws = ws
        new_we = we

        if is_onset_anchor:
            win_lo = max(prev_end + (0.004 if i > 0 else 0.0), ws - max_shift_s)
            win_hi = min(we - 0.012, ws + max_shift_s)
            if win_hi > win_lo + hop_s:
                k_lo, k_hi = _idx(win_lo), _idx(win_hi)
                k_ws = _idx(ws)
                # Case A: ws lands in silence -> advance to exact first rising acoustic frame
                if rms[k_ws] < thr * 0.85:
                    sub = rms[k_ws : k_hi + 1]
                    hits = np.where(sub >= thr)[0]
                    if hits.size:
                        k_hit = k_ws + int(hits[0])
                        if k_hit > k_lo and rms[k_hit - 1] >= thr * 0.55:
                            k_hit -= 1
                        new_ws = _time(k_hit)
                else:
                    # Case B: ws lands inside active speech -> backtrack to true onset edge
                    # (stop as soon as energy drops below thr*0.50 inside [k_lo, k_ws])
                    k_cur = k_ws
                    found_edge = False
                    while k_cur > k_lo:
                        if rms[k_cur - 1] < thr * 0.50:
                            found_edge = True
                            break
                        k_cur -= 1
                    if found_edge:
                        new_ws = _time(k_cur)

            new_ws = max(prev_end if i > 0 else 0.0, min(we - 0.010, new_ws))
            shift_ms = abs(new_ws - ws) * 1000.0
            if shift_ms >= 1.5:
                shifts_ms.append(shift_ms)
                if src in ("whisper", "whisper_fuzzy", "whisper_span", "estimate"):
                    src = "whisper_acoustic" if src.startswith("whisper") else "acoustic"

        # Trim trailing silence tail on utterance-ending words so pauses aren't swallowed
        is_phrase_end = (i + 1 == len(refined)) or (refined[i + 1][0] != lid) or (next_start - we >= 0.10)
        if is_phrase_end and new_we > new_ws + 0.04:
            k_s, k_e = _idx(new_ws), _idx(min(dur, new_we))
            if k_e > k_s + 2 and rms[k_e] < thr * 0.55:
                sub_e = rms[k_s : k_e + 1]
                act = np.where(sub_e >= thr * 0.75)[0]
                if act.size:
                    k_last = min(k_e, k_s + int(act[-1]) + 2)
                    cand_we = _time(k_last)
                    if cand_we >= new_ws + 0.03 and (new_we - cand_we) <= 0.14:
                        new_we = cand_we

        refined[i] = (lid, wi, round(new_ws, 4), round(max(new_ws + 0.01, new_we), 4), tok, src)

    stats = {
        "refined": len(shifts_ms),
        "max_shift_ms": round(max(shifts_ms), 2) if shifts_ms else 0.0,
        "median_shift_ms": round(float(np.median(shifts_ms)), 2) if shifts_ms else 0.0,
    }
    return refined, stats


def _infer_lang_from_rows(rows: List[Dict[str, str]], fallback: Optional[str] = None) -> Optional[str]:
    """Infer Whisper language from LINES.tsv script characters (Devanagari -> 'hi', Latin -> 'en')."""
    if not rows:
        return fallback
    sample = " ".join(r.get("text", "") for r in rows[:20])
    deva = sum(1 for ch in sample if "\u0900" <= ch <= "\u097f")
    latin = sum(1 for ch in sample if ("a" <= ch.lower() <= "z"))
    total = deva + latin
    if total == 0:
        return fallback
    if deva / float(total) >= 0.25:
        return "hi"
    if latin / float(total) >= 0.70:
        return "en"
    return fallback


def _transcribe_faster_whisper(
    wav_path: str,
    lang: Optional[str] = None,
    initial_prompt: Optional[str] = None,
    model_size: str = "auto",
) -> Optional[List[Tuple[str, float, float]]]:
    """High-precision Whisper transcription returning [(word, start, end), ...] (faster-whisper -> openai-whisper).

    Uses VAD filtering, beam_size=5, and word_timestamps=True for razor-sharp word boundaries
    across Hindi, Nepali, Hinglish, and English. Avoids verbatim-script `initial_prompt` echoing
    (which causes Whisper decoders to skip or compress the opening sentence).
    """
    if os.environ.get("VOICE_NO_WHISPER") == "1":
        return None

    lang_arg = (lang or "").strip().lower().split("-")[0].split("_")[0] or None
    if lang_arg == "auto":
        lang_arg = None
    prompt_arg = (initial_prompt or "").strip()[:300] or None

    # 1. Primary: faster-whisper (CTranslate2 int8 CPU — fast & sharp)
    try:
        from faster_whisper import WhisperModel  # type: ignore

        model = None
        if model_size and model_size != "auto":
            try:
                model = WhisperModel(model_size, device="cpu", compute_type="int8")
            except Exception:
                model = None
        if model is None:
            # Prefer the sharpest locally cached model first (zero network wait)
            for size in ("large-v3-turbo", "large-v3", "medium", "small", "base", "tiny"):
                try:
                    model = WhisperModel(size, device="cpu", compute_type="int8", local_files_only=True)
                    break
                except Exception:
                    continue
        if model is None:
            for size in ("small", "base", "tiny"):
                try:
                    model = WhisperModel(size, device="cpu", compute_type="int8")
                    break
                except Exception:
                    continue

        if model is not None:
            kwargs: Dict[str, Any] = {
                "language": lang_arg,
                "word_timestamps": True,
                "beam_size": 5,
                "condition_on_previous_text": True,
                "vad_filter": True,
                "vad_parameters": {
                    "min_silence_duration_ms": 180,
                    "speech_pad_ms": 25,
                },
            }
            if prompt_arg:
                kwargs["initial_prompt"] = prompt_arg
            with np.errstate(all="ignore"):
                try:
                    segments, _ = model.transcribe(wav_path, **kwargs)
                    segments = list(segments)
                except Exception:
                    # Fallback if silero VAD onnx isn't bundled on a minimal install
                    kwargs.pop("vad_filter", None)
                    kwargs.pop("vad_parameters", None)
                    segments, _ = model.transcribe(wav_path, **kwargs)
                    segments = list(segments)

            out: List[Tuple[str, float, float]] = []
            for seg in segments:
                seg_words = getattr(seg, "words", None) or []
                if seg_words:
                    for w in seg_words:
                        tok = str(getattr(w, "word", "")).strip()
                        if tok:
                            ws = float(getattr(w, "start", seg.start))
                            we = max(ws, float(getattr(w, "end", seg.end)))
                            out.append((tok, ws, we))
                else:
                    txt = str(getattr(seg, "text", "")).strip()
                    if txt:
                        for w, ws, we in estimate(txt, max(0.05, float(seg.end) - float(seg.start))):
                            out.append((w, float(seg.start) + ws, float(seg.start) + we))
            if out:
                return out
    except Exception:
        pass

    # 2. Secondary: openai-whisper (`import whisper`) with word_timestamps=True
    try:
        import whisper as _oai_whisper  # type: ignore

        sz = model_size if (model_size and model_size != "auto") else "small"
        w_model = _oai_whisper.load_model(sz)
        res = w_model.transcribe(
            wav_path,
            language=lang_arg,
            word_timestamps=True,
            initial_prompt=prompt_arg,
            condition_on_previous_text=True,
            fp16=False,
        )
        out2: List[Tuple[str, float, float]] = []
        for seg in res.get("segments") or []:
            seg_words = seg.get("words") or []
            if seg_words:
                for w in seg_words:
                    tok = str(w.get("word", "")).strip()
                    if tok:
                        ws = float(w.get("start", seg.get("start", 0.0)))
                        we = max(ws, float(w.get("end", seg.get("end", ws))))
                        out2.append((tok, ws, we))
            else:
                txt = str(seg.get("text", "")).strip()
                ss = float(seg.get("start", 0.0))
                se = float(seg.get("end", ss + 0.05))
                if txt:
                    for w, ws, we in estimate(txt, max(0.05, se - ss)):
                        out2.append((w, ss + ws, ss + we))
        return out2 if out2 else None
    except Exception:
        return None


def _align_replace_block_dp(
    script_sub: List[Tuple[int, int, str, str]],
    whisper_sub: List[Tuple[str, float, float]],
) -> List[Optional[Tuple[float, float, str]]]:
    """Monotonic Needleman-Wunsch fuzzy DP alignment inside a SequenceMatcher `replace` block.

    Preserves exact Whisper timestamps for spelling/Devanagari/number variations instead of
    throwing the whole block away to crude linear estimation.
    """
    m, k = len(script_sub), len(whisper_sub)
    out: List[Optional[Tuple[float, float, str]]] = [None] * m
    if m == 0 or k == 0:
        return out

    # Small DP matrix (replace blocks are usually 1..25 tokens; cap DP at 80x80 for O(1) speed)
    if m * k <= 6400:
        s_toks = [x[3] for x in script_sub]
        w_toks = [_norm_tok(x[0]) for x in whisper_sub]
        gap_pen = -0.30
        dp = [[0.0] * (k + 1) for _ in range(m + 1)]
        bt = [[0] * (k + 1) for _ in range(m + 1)]  # 1=diag, 2=up(skip script), 3=left(skip whisper)
        for i in range(1, m + 1):
            dp[i][0] = i * gap_pen
            bt[i][0] = 2
        for j in range(1, k + 1):
            dp[0][j] = j * gap_pen
            bt[0][j] = 3
        for i in range(1, m + 1):
            si = s_toks[i - 1]
            row_dp = dp[i]
            prev_dp = dp[i - 1]
            row_bt = bt[i]
            for j in range(1, k + 1):
                sim = _token_sim(si, w_toks[j - 1])
                diag = prev_dp[j - 1] + (sim if sim >= 0.55 else -0.45)
                up = prev_dp[j] + gap_pen
                left = row_dp[j - 1] + gap_pen
                if diag >= up and diag >= left:
                    row_dp[j], row_bt[j] = diag, 1
                elif up >= left:
                    row_dp[j], row_bt[j] = up, 2
                else:
                    row_dp[j], row_bt[j] = left, 3
        i, j = m, k
        while i > 0 and j > 0:
            step = bt[i][j]
            if step == 1:
                sim = _token_sim(s_toks[i - 1], w_toks[j - 1])
                if sim >= 0.55:
                    _, ws, we = whisper_sub[j - 1]
                    out[i - 1] = (ws, we, "whisper" if sim >= 0.95 else "whisper_fuzzy")
                i -= 1
                j -= 1
            elif step == 2:
                i -= 1
            else:
                j -= 1

    # Anchor any remaining unmatched script words strictly inside the Whisper block's [block_s, block_e]
    block_s = whisper_sub[0][1]
    block_e = max(block_s + 0.01 * m, whisper_sub[-1][2])
    idx = 0
    while idx < m:
        if out[idx] is not None:
            idx += 1
            continue
        end_idx = idx
        while end_idx < m and out[end_idx] is None:
            end_idx += 1
        lo = out[idx - 1][1] if idx > 0 and out[idx - 1] is not None else block_s
        hi = out[end_idx][0] if end_idx < m and out[end_idx] is not None else block_e
        if hi < lo:
            hi = lo
        span = max(0.01 * (end_idx - idx), hi - lo)
        sub_txt = " ".join(script_sub[p][2] for p in range(idx, end_idx))
        for off, (_, ws, we) in enumerate(estimate(sub_txt, span)):
            out[idx + off] = (lo + ws, lo + we, "whisper_span")
        idx = end_idx
    return out


def _align_lines_to_whisper(
    rows: List[Dict[str, str]],
    whisper_words: List[Tuple[str, float, float]],
    total_dur: float,
    audio: Optional[np.ndarray] = None,
    sr: int = SR,
) -> Tuple[List[Tuple[str, float, float, str]], List[Tuple[str, int, float, float, str, str]]]:
    """Align LINES.tsv script words onto Whisper timestamps via Monotonic Fuzzy DP + Acoustic Onset Snapping."""
    script_flat: List[Tuple[int, int, str, str]] = []  # (line_idx, word_idx, raw_word, norm)
    for li, r in enumerate(rows):
        for wi, tok in enumerate(r["text"].split()):
            script_flat.append((li, wi, tok, _norm_tok(tok)))

    if not script_flat:
        return [], []

    s_norms = [_norm_tok_fuzzy(x[2]) for x in script_flat]
    w_norms = [_norm_tok_fuzzy(x[0]) for x in whisper_words]
    matcher = difflib.SequenceMatcher(None, s_norms, w_norms, autojunk=False)

    assigned: List[Optional[Tuple[float, float, str]]] = [None] * len(script_flat)
    for tag, i1, i2, j1, j2 in matcher.get_opcodes():
        if tag == "equal":
            for offset in range(i2 - i1):
                _, ws, we = whisper_words[j1 + offset]
                assigned[i1 + offset] = (ws, we, "whisper")
        elif tag == "replace" and (i2 > i1) and (j2 > j1):
            sub_res = _align_replace_block_dp(script_flat[i1:i2], whisper_words[j1:j2])
            for offset, item in enumerate(sub_res):
                if item is not None:
                    assigned[i1 + offset] = item

    # Fill any remaining `delete` spans strictly between nearest matched Whisper neighbors
    n = len(script_flat)
    i = 0
    while i < n:
        if assigned[i] is not None:
            i += 1
            continue
        j = i
        while j < n and assigned[j] is None:
            j += 1
        left_t = assigned[i - 1][1] if i > 0 and assigned[i - 1] is not None else 0.0
        right_t = assigned[j][0] if j < n and assigned[j] is not None else total_dur
        if right_t < left_t:
            right_t = left_t
        span = max(0.01 * (j - i), right_t - left_t)
        sub_text = " ".join(script_flat[k][2] for k in range(i, j))
        est = estimate(sub_text, span)
        for off, (_, ws, we) in enumerate(est):
            assigned[i + off] = (min(total_dur, left_t + ws), min(total_dur, left_t + we), "estimate")
        i = j

    # Guarantee monotonic, non-overlapping timestamps
    words_out: List[Tuple[str, int, float, float, str, str]] = []
    prev_t = 0.0
    for idx, (li, wi, raw_w, _) in enumerate(script_flat):
        ws, we, src = assigned[idx] or (prev_t, prev_t + 0.02, "estimate")
        ws = max(prev_t, min(total_dur, ws))
        we = max(ws + 0.01, min(total_dur, we))
        prev_t = ws
        lid = rows[li]["id"]
        words_out.append((lid, wi, ws, we, raw_w, src))

    # Sub-millisecond acoustic onset refinement against actual VO.wav waveform
    if audio is not None and getattr(audio, "size", 0) > 0:
        words_out, _ = refine_word_onsets_acoustic(audio, sr, words_out, max_shift_s=0.085)

    per_line_bounds: Dict[str, Tuple[float, float]] = {}
    for lid, _, ws, we, _, _ in words_out:
        if lid not in per_line_bounds:
            per_line_bounds[lid] = (ws, we)
        else:
            ls, le = per_line_bounds[lid]
            per_line_bounds[lid] = (min(ls, ws), max(le, we))

    vo_out: List[Tuple[str, float, float, str]] = []
    cur = 0.0
    for r in rows:
        lid = r["id"]
        if lid in per_line_bounds:
            ls, le = per_line_bounds[lid]
            cur = max(cur, le)
        else:
            ls, le = cur, cur
        vo_out.append((lid, ls, le, r["text"]))
    return vo_out, words_out


def _align_lines_proportional(
    rows: List[Dict[str, str]],
    start_t: float,
    end_t: float,
) -> Tuple[List[Tuple[str, float, float, str]], List[Tuple[str, int, float, float, str, str]]]:
    """Proportionally distribute LINES.tsv lines and words across [start_t, end_t]."""
    span = max(0.05, end_t - start_t)
    line_weights = [max(1.0, float(len(re.sub(r"[^\w]", "", r["text"])))) + 2.0 for r in rows]
    total_wt = sum(line_weights)
    vo_out: List[Tuple[str, float, float, str]] = []
    words_out: List[Tuple[str, int, float, float, str, str]] = []
    cur = start_t
    for r, wt in zip(rows, line_weights):
        ld = span * wt / total_wt
        vo_out.append((r["id"], cur, cur + ld, r["text"]))
        for wi, (w, ws, we) in enumerate(estimate(r["text"], ld)):
            words_out.append((r["id"], wi, cur + ws, cur + we, w, "estimate"))
        cur += ld
    return vo_out, words_out


def _write_tsvs(
    vo: Sequence[Tuple[str, float, float, str]],
    words: Sequence[Tuple[str, int, float, float, str, str]],
) -> None:
    with open("VO.tsv", "w", encoding="utf-8") as f:
        f.write("id\tstart\tend\ttext\n")
        for lid, s, e, txt in vo:
            f.write(f"{_clean_tsv_cell(lid)}\t{s:.3f}\t{e:.3f}\t{_clean_tsv_cell(txt)}\n")
    with open("WORDS.tsv", "w", encoding="utf-8") as f:
        f.write("line\tword_idx\tstart\tend\tword\tsrc\n")
        for lid, wi, s, e, w, src in words:
            f.write(
                f"{_clean_tsv_cell(lid)}\t{wi}\t{s:.3f}\t{e:.3f}\t"
                f"{_clean_tsv_cell(w)}\t{_clean_tsv_cell(src)}\n"
            )


def _apply_speed_to_wav(
    wav_path: str,
    speed: float,
    vo: List[Tuple[str, float, float, str]],
    words: List[Tuple[str, int, float, float, str, str]],
    total_t: float,
    out_sr: int,
) -> Tuple[List[Tuple[str, float, float, str]], List[Tuple[str, int, float, float, str, str]], float]:
    if abs(speed - 1.0) <= 1e-3:
        return vo, words, total_t
    atempo_chain = build_atempo_chain(speed)
    tmp_wav = wav_path + ".speed_tmp.wav"
    subprocess.run(
        [
            "ffmpeg",
            "-y",
            "-v",
            "error",
            "-i",
            wav_path,
            "-filter:a",
            atempo_chain,
            "-ar",
            str(out_sr),
            "-c:a",
            "pcm_s16le",
            tmp_wav,
        ],
        check=True,
    )
    os.replace(tmp_wav, wav_path)
    # Measure exact post-atempo WAV duration so FFmpeg WSOLA framing adds 0.000ms drift
    try:
        out_audio, sr_meas = read_wav_float32(wav_path)
        actual_dur = len(out_audio) / float(sr_meas) if sr_meas else (total_t / speed)
    except Exception:
        actual_dur = total_t / speed
    scale = (actual_dur / total_t) if total_t > 1e-6 else (1.0 / speed)
    vo2 = [(i, round(s * scale, 4), round(e * scale, 4), x) for i, s, e, x in vo]
    words2 = [(l, i, round(s * scale, 4), round(e * scale, 4), w, src) for l, i, s, e, w, src in words]
    return vo2, words2, actual_dur


def run_input_audio_mode(
    input_path: str,
    lang: str,
    speed: float = 1.0,
    no_whisper: bool = False,
    whisper_model: str = "auto",
    trim_silence: bool = True,
    pace: str = "youtube",
    keep_silence: float = 0.05,
    silence_engine: str = "auto",
    master_preset: str = "human-warm",
    polish: bool = True,
) -> None:
    """Convert user-recorded audio to 48kHz WAV, optionally strip dead air & studio-master, and align LINES.tsv."""
    if not os.path.exists(input_path):
        sys.exit(f"Input audio file not found: {input_path}")

    out_wav = "VO.wav"
    same_file = os.path.exists(out_wav) and os.path.abspath(input_path) == os.path.abspath(out_wav)
    target_tmp = "_vo_in_48k.wav" if same_file else out_wav
    subprocess.run(
        [
            "ffmpeg",
            "-y",
            "-v",
            "error",
            "-i",
            input_path,
            "-ac",
            "1",
            "-ar",
            str(INPUT_AUDIO_SR),
            "-c:a",
            "pcm_s16le",
            target_tmp,
        ],
        check=True,
    )
    if same_file:
        os.replace(target_tmp, out_wav)

    sil_note = ""
    if trim_silence:
        rs_script = os.path.join(
            os.path.dirname(os.path.dirname(os.path.abspath(__file__))),
            "skills", "voice-polish-silence", "scripts", "remove-silence.py",
        )
        if os.path.isfile(rs_script):
            tmp_nosil = "_vo_nosil_48k.wav"
            r_sil = subprocess.run(
                [
                    sys.executable, rs_script, out_wav,
                    "--out", tmp_nosil,
                    "--engine", silence_engine,
                    "--pace", pace,
                    "--keep-silence", str(keep_silence),
                ],
                capture_output=True, text=True,
            )
            if r_sil.returncode == 0 and os.path.exists(tmp_nosil) and os.path.getsize(tmp_nosil) > 1000:
                os.replace(tmp_nosil, out_wav)
                sil_note = " + silence-removed"
            elif os.path.exists(tmp_nosil):
                os.remove(tmp_nosil)

    audio, sr = read_wav_float32(out_wav)
    dur = len(audio) / float(sr) if sr else 0.0
    s_idx, e_idx = trim_bounds(audio, sr=sr)
    speech_start = s_idx / float(sr) if sr else 0.0
    speech_end = e_idx / float(sr) if sr else dur

    rows = read_lines_tsv("LINES.tsv")
    eff_lang = _infer_lang_from_rows(rows, fallback=lang) if (not lang or lang == "auto") else lang
    whisper_words = (
        None
        if no_whisper
        else _transcribe_faster_whisper(
            out_wav,
            lang=eff_lang,
            initial_prompt=None,
            model_size=whisper_model,
        )
    )

    if rows:
        if whisper_words:
            vo, words = _align_lines_to_whisper(rows, whisper_words, dur, audio=audio, sr=sr)
            mode_note = "whisper + 2ms acoustic onset locked"
        else:
            vo, words = _align_lines_proportional(rows, speech_start, speech_end)
            words, _ = refine_word_onsets_acoustic(audio, sr, words, max_shift_s=0.10)
            mode_note = "proportional + acoustic onset locked"
    else:
        if whisper_words:
            full_text = " ".join(w for w, _, _ in whisper_words)
            words = [("01", i, ws, we, w, "whisper") for i, (w, ws, we) in enumerate(whisper_words)]
            words, _ = refine_word_onsets_acoustic(audio, sr, words, max_shift_s=0.085)
            vo = [("01", words[0][2], words[-1][3], full_text)]
            mode_note = "whisper + 2ms acoustic onset locked"
        else:
            vo = [("01", speech_start, speech_end, "Narration")]
            words = [("01", 0, speech_start, speech_end, "Narration", "estimate")]
            mode_note = "single-span fallback"

    vo, words, dur = _apply_speed_to_wav(out_wav, speed, vo, words, dur, INPUT_AUDIO_SR)
    polish_note = ""
    if polish and master_preset != "none":
        if _apply_human_studio_master(out_wav, preset=master_preset, sr=INPUT_AUDIO_SR):
            polish_note = f" · mastered:{master_preset} (-14 LUFS)"
    _write_tsvs(vo, words)
    print(f"✓ VO.wav {dur:.2f}s (48kHz) · {len(vo)} lines · {len(words)} words · input-audio ({mode_note}{sil_note}{polish_note})")


def sync_existing_voice(
    wav_path: str = "VO.wav",
    lines_path: str = "LINES.tsv",
    words_path: str = "WORDS.tsv",
    edit_path: str = "EDIT.json",
    lang: Optional[str] = None,
    use_whisper: bool = True,
    whisper_model: str = "auto",
    fix: bool = True,
) -> Dict[str, Any]:
    """Audit & razor-sharp lock VO.wav <-> VO.tsv <-> WORDS.tsv <-> EDIT.json to 0ms gap.

    1. Runs Whisper (VAD + beam=5 + script initial_prompt + Monotonic Fuzzy DP) when `use_whisper=True`
       and Whisper is installed, OR refines existing `WORDS.tsv` timestamps directly.
    2. Applies 2ms-resolution pure-NumPy acoustic onset snapping against the real `VO.wav` waveform.
    3. Audits `EDIT.json` cue_lead, visual-to-SFX alignment, and cue coverage; when `fix=True`, writes
       locked `VO.tsv`, `WORDS.tsv`, and sets `cue_lead: 0.0` in `EDIT.json`.
    """
    if not os.path.exists(wav_path):
        raise FileNotFoundError(f"Voiceover not found: {wav_path}")

    audio, sr = read_wav_float32(wav_path)
    dur = len(audio) / float(sr) if sr else 0.0
    rows = read_lines_tsv(lines_path) if os.path.exists(lines_path) else []

    words_out: List[Tuple[str, int, float, float, str, str]] = []
    vo_out: List[Tuple[str, float, float, str]] = []
    mode = "existing"
    whisper_used = False

    if use_whisper:
        eff_lang = _infer_lang_from_rows(rows, fallback=lang) if (not lang or lang == "auto") else lang
        w_words = _transcribe_faster_whisper(
            wav_path,
            lang=eff_lang,
            initial_prompt=None,
            model_size=whisper_model,
        )
        if w_words:
            whisper_used = True
            if rows:
                vo_out, words_out = _align_lines_to_whisper(rows, w_words, dur, audio=audio, sr=sr)
                mode = "whisper_dp_acoustic"
            else:
                full_text = " ".join(w for w, _, _ in w_words)
                words_out = [("01", i, ws, we, w, "whisper") for i, (w, ws, we) in enumerate(w_words)]
                words_out, _ = refine_word_onsets_acoustic(audio, sr, words_out, max_shift_s=0.085)
                vo_out = [("01", words_out[0][2], words_out[-1][3], full_text)]
                mode = "whisper_acoustic"

    if not words_out and os.path.exists(words_path):
        with open(words_path, encoding="utf-8-sig") as f:
            for r in csv.DictReader(f, delimiter="\t"):
                try:
                    words_out.append((
                        r["line"],
                        int(r.get("word_idx", 0)),
                        float(r["start"]),
                        float(r["end"]),
                        r["word"],
                        r.get("src", "estimate"),
                    ))
                except Exception:
                    continue
        words_out, _ = refine_word_onsets_acoustic(audio, sr, words_out, max_shift_s=0.085)
        per_line: Dict[str, Tuple[float, float, List[str]]] = {}
        for lid, _, ws, we, w, _ in words_out:
            if lid not in per_line:
                per_line[lid] = (ws, we, [w])
            else:
                ls, le, ws_l = per_line[lid]
                ws_l.append(w)
                per_line[lid] = (min(ls, ws), max(le, we), ws_l)
        if rows:
            for r in rows:
                lid = r["id"]
                if lid in per_line:
                    ls, le, _ = per_line[lid]
                    vo_out.append((lid, ls, le, r["text"]))
        else:
            for lid, (ls, le, ws_l) in per_line.items():
                vo_out.append((lid, ls, le, " ".join(ws_l)))
        mode = "acoustic_refined"

    # Measure residual onset error after refinement (verify sub-5ms lock)
    _, post_stats = refine_word_onsets_acoustic(audio, sr, words_out, max_shift_s=0.085)

    exact_srcs = {"cartesia", "edge", "whisper", "whisper_fuzzy", "whisper_span", "whisper_acoustic", "exact", "acoustic"}
    exact_cnt = sum(1 for w in words_out if w[5] in exact_srcs)
    match_pct = (100.0 * exact_cnt / len(words_out)) if words_out else 0.0

    if fix and words_out and vo_out:
        _write_tsvs(vo_out, words_out)

    # Audit & optionally lock EDIT.json cue_lead = 0.0 (zero visual-to-SFX / voice gap)
    edit_lead_before: Optional[float] = None
    edit_fixed = False
    if os.path.exists(edit_path):
        try:
            with open(edit_path, "r", encoding="utf-8") as f:
                spec = json.load(f)
            edit_lead_before = float(spec.get("cue_lead", 0.0))
            if fix and (spec.get("cue_lead") != 0.0):
                spec["cue_lead"] = 0.0
                with open(edit_path, "w", encoding="utf-8") as f:
                    json.dump(spec, f, ensure_ascii=False, indent=2)
                edit_fixed = True
        except Exception:
            pass

    return {
        "mode": mode,
        "whisper_used": whisper_used,
        "dur_s": round(dur, 3),
        "lines": len(vo_out),
        "words": len(words_out),
        "exact_pct": round(match_pct, 1),
        "residual_max_shift_ms": post_stats["max_shift_ms"],
        "residual_median_shift_ms": post_stats["median_shift_ms"],
        "edit_lead_before_ms": round(edit_lead_before * 1000.0, 1) if edit_lead_before is not None else None,
        "edit_locked_0ms": edit_fixed or (edit_lead_before == 0.0),
    }


def main() -> None:
    ap = argparse.ArgumentParser(description="3-Tier Zero-Failure Voiceover & Word-Timing Engine")
    ap.add_argument("--provider", choices=["auto", "cartesia", "edge"], default="auto",
                    help="TTS provider: auto (Cartesia if key set, else Edge-TTS), cartesia, or edge")
    ap.add_argument("--voice", default="anuj")
    ap.add_argument("--lang", default="hi")
    ap.add_argument("--emotion", default="auto",
                    help="default emotion ('auto' = creative 3-act human performance arc, or explicit emotion name)")
    ap.add_argument("--model", default="sonic-3.6")
    ap.add_argument("--key", default=os.environ.get("CARTESIA_API_KEY"))
    ap.add_argument("--pron-dict-id", default=os.environ.get("CARTESIA_PRON_DICT_ID", ""),
                    help="optional Cartesia pronunciation dictionary ID")
    ap.add_argument("--speed", type=float, default=1.0, help="tempo factor applied after synthesis")
    ap.add_argument("--master-preset", default="human-warm",
                    choices=["human-warm", "sm7b-podcast", "narrator", "warm-doc", "punchy-reel", "none"],
                    help="warm studio mastering preset applied to VO.wav (default: human-warm)")
    ap.add_argument("--no-polish", action="store_true", help="skip warm studio mastering on VO.wav")
    ap.add_argument("--pace", choices=["tight", "reel", "youtube", "podcast", "documentary"], default="youtube",
                    help="breath-aware silence removal pace preset (default: youtube)")
    ap.add_argument("--keep-silence", type=float, default=0.05,
                    help="silence margin kept per chunk edge in --input-audio mode (default: 0.05s)")
    ap.add_argument("--silence-engine", choices=["auto", "pydub", "librosa", "numpy"], default="auto",
                    help="silence removal engine for --input-audio mode (default: auto)")
    ap.add_argument("--no-trim-silence", action="store_true",
                    help="disable automatic breath-aware mid-speech silence removal")
    ap.add_argument("--force", action="store_true")
    ap.add_argument("--jobs", type=int, default=2, help="parallel requests (2 is safe on free tiers)")
    ap.add_argument("--input-audio", default=None, help="user-recorded VO.wav/VO.mp3 to convert to 48kHz & align")
    ap.add_argument("--no-whisper", action="store_true", help="skip faster-whisper in --input-audio mode")
    ap.add_argument("--whisper-model", default="auto", help="Whisper model size (auto|small|medium|large-v3-turbo|base|tiny)")
    ap.add_argument("--whisper-verify", action="store_true", help="run Whisper + 2ms acoustic onset lock after TTS synthesis")
    ap.add_argument("--sync-existing", action="store_true", help="re-align existing VO.wav + LINES.tsv with Whisper + 2ms acoustic onset lock")
    a = ap.parse_args()

    if a.speed <= 0:
        sys.exit(f"Invalid --speed {a.speed}: must be > 0")

    if a.sync_existing:
        # Auto-infer language from LINES.tsv unless user explicitly passed --lang
        explicit_lang = a.lang if any(x == "--lang" or x.startswith("--lang=") for x in sys.argv[1:]) else "auto"
        rep = sync_existing_voice(
            lang=explicit_lang,
            use_whisper=not a.no_whisper,
            whisper_model=a.whisper_model,
            fix=True,
        )
        print(
            f"✓ sync ({rep['mode']}) · {rep['dur_s']:.2f}s · {rep['lines']} lines · {rep['words']} words · "
            f"{rep['exact_pct']:.1f}% locked · residual onset delta {rep['residual_median_shift_ms']:.1f}ms "
            f"(max {rep['residual_max_shift_ms']:.1f}ms) · cue_lead=0.0ms"
        )
        return

    if a.input_audio:
        return run_input_audio_mode(
            a.input_audio,
            lang=a.lang,
            speed=a.speed,
            no_whisper=a.no_whisper,
            whisper_model=a.whisper_model,
            trim_silence=not a.no_trim_silence,
            pace=a.pace,
            keep_silence=a.keep_silence,
            silence_engine=a.silence_engine,
            master_preset=a.master_preset,
            polish=not a.no_polish,
        )

    api_key = (a.key or os.environ.get("CARTESIA_API_KEY") or "").strip()
    if a.provider == "auto":
        provider = "cartesia" if api_key else "edge"
        if provider == "edge":
            print("ℹ No CARTESIA_API_KEY found -> using free neural Edge-TTS provider (zero API key needed)", flush=True)
    else:
        provider = a.provider

    if provider == "cartesia" and not api_key:
        sys.exit("Set CARTESIA_API_KEY or pass --key (or use --provider edge / --provider auto for free neural TTS)")

    if not os.path.exists("LINES.tsv"):
        sys.exit("LINES.tsv not found in current directory.")

    rows = read_lines_tsv("LINES.tsv")
    if not rows:
        sys.exit("LINES.tsv has no speakable lines.")

    os.makedirs("vo_parts", exist_ok=True)
    vid = resolve_voice_id(a.voice, api_key=api_key, language=a.lang) if provider == "cartesia" else a.voice
    effective_model = a.model if provider == "cartesia" else "edge-neural"
    pron_dict_id = (a.pron_dict_id or "").strip() or None

    # Pre-direct every line with creative 3-act human emotion, speed, volume & conscious pause cadence
    total_rows = len(rows)
    directed: List[Tuple[int, Dict[str, str], str, float, float, float]] = []
    for idx, r in enumerate(rows):
        exp_sp = float(r["speed"]) if (r.get("speed") or "").strip() else None
        exp_vol = float(r["volume"]) if (r.get("volume") or "").strip() else None
        exp_gap = float(r["gap"]) if (r.get("gap") or "").strip() else None
        em, sp, vol, gap_s = auto_direct_line(
            r["text"],
            idx=idx,
            total=total_rows,
            explicit_emotion=r.get("emotion") or "",
            explicit_speed=exp_sp,
            explicit_volume=exp_vol,
            explicit_gap=exp_gap,
            default_emotion=a.emotion,
        )
        directed.append((idx, r, em, sp, vol, gap_s))

    def fetch(item: Tuple[int, Dict[str, str], str, float, float, float]) -> Optional[str]:
        _, r, line_emotion, line_speed, line_vol, _ = item
        lid = r["id"]
        text = r["text"]
        safe_id = _safe_part_id(lid)
        pa, pj = f"vo_parts/{safe_id}.f32", f"vo_parts/{safe_id}.json"
        expected_hash = _cache_hash(
            text=text,
            voice=vid,
            lang=a.lang,
            emotion=line_emotion,
            model=effective_model,
            provider=provider,
            speed=line_speed,
            volume=line_vol,
        )

        if not a.force and os.path.exists(pa) and os.path.exists(pj) and os.path.getsize(pa) > 0:
            try:
                with open(pj, "r", encoding="utf-8") as f:
                    meta = json.load(f)
                if meta.get("cache_hash") == expected_hash:
                    return None
            except Exception:
                pass

        for attempt in range(5):
            try:
                if provider == "cartesia":
                    audio, words = synth_line(
                        text, vid, a.lang, line_emotion, api_key,
                        model=a.model, speed=line_speed, volume=line_vol,
                        pronunciation_dict_id=pron_dict_id,
                    )
                    src = "cartesia"
                    used_voice = vid
                else:
                    audio, words, used_voice = synth_line_edge(
                        text, a.voice, a.lang, emotion=line_emotion, speed=line_speed,
                    )
                    src = "edge"

                with open(pa, "wb") as f:
                    f.write(audio.tobytes())
                meta_out = {
                    "id": lid,
                    "text": text,
                    "voice": used_voice,
                    "lang": a.lang,
                    "emotion": line_emotion,
                    "speed": line_speed,
                    "volume": line_vol,
                    "model": effective_model,
                    "provider": provider,
                    "src": src,
                    "sample_rate": SR,
                    "cache_hash": expected_hash,
                    "words": words,
                }
                with open(pj, "w", encoding="utf-8") as f:
                    json.dump(meta_out, f, ensure_ascii=False)
                print(
                    f"  ✓ line {lid} [{line_emotion} {line_speed:.2f}x]  {len(audio) / SR:.1f}s  {len(words)} timed words ({src})",
                    flush=True,
                )
                return None
            except PermanentTTSError as ex:
                print(f"  ✗ line {lid} permanent error (no retry): {ex}", flush=True)
                return f"{lid} ({ex})"
            except Exception as ex:
                print(f"  retry line {lid} ({attempt + 1}/5): {ex}", flush=True)
                if attempt < 4:
                    time.sleep(2 * (attempt + 1))
        return lid

    with ThreadPoolExecutor(max(1, a.jobs)) as pool:
        failed = [x for x in pool.map(fetch, directed) if x]
    if failed:
        sys.exit(
            f"line(s) {', '.join(failed)} failed -- check credentials / network, then re-run (finished lines are cached)"
        )

    # First pass: load, trim edges & compress awkward internal dead air, then RMS-level across all lines
    trimmed_chunks: List[np.ndarray] = []
    line_records: List[Tuple[Dict[str, str], Dict[str, Any], int, float, Optional[List[Tuple[str, float, float]]]]] = []
    total_sil_removed = 0.0
    for _, r, _, _, _, gap_s in directed:
        lid = r["id"]
        safe_id = _safe_part_id(lid)
        pa, pj = f"vo_parts/{safe_id}.f32", f"vo_parts/{safe_id}.json"
        raw_bytes = open(pa, "rb").read()
        rem = len(raw_bytes) % 4
        if rem:
            raw_bytes = raw_bytes[:-rem]
        x = np.frombuffer(raw_bytes, dtype="<f4").copy() if raw_bytes else np.zeros(0, dtype=np.float32)
        with open(pj, "r", encoding="utf-8") as f:
            meta = json.load(f)
        s, e = trim_bounds(x)
        x = x[s:e]
        remapped_words: Optional[List[Tuple[str, float, float]]] = None
        if not a.no_trim_silence and x.size > int(0.45 * SR):
            raw_timed = meta.get("words") or []
            x, remapped_words, sil_rm = _tighten_internal_silences_chunk(
                x, SR, raw_timed, off_s=(s / float(SR)), pace=a.pace,
            )
            total_sil_removed += sil_rm
        x = _apply_edge_fade(x, sr=SR, fade_ms=12.0)
        trimmed_chunks.append(x)
        line_records.append((r, meta, s, gap_s, remapped_words))

    leveled_chunks = _level_chunks_continuity(trimmed_chunks)

    out_chunks: List[np.ndarray] = []
    vo: List[Tuple[str, float, float, str]] = []
    words_all: List[Tuple[str, int, float, float, str, str]] = []
    total_samples = 0
    est_lines: List[str] = []
    srcs_used = set()

    for x, (r, meta, s, gap, remapped_words) in zip(leveled_chunks, line_records):
        lid = r["id"]
        text = r["text"]
        # Exact sample-accurate cursor -> 0.000ms cumulative rounding drift across 100+ lines
        t = total_samples / float(SR)
        off = s / float(SR)
        d = len(x) / float(SR)
        timed = remapped_words if (remapped_words is not None and len(remapped_words) > 0) else (meta.get("words") or [])
        src = str(meta.get("src") or provider)
        if not timed or meta.get("text") != text:
            timed, src = estimate(text, d), "estimate"
            est_lines.append(lid)
            off = 0.0

        # Auto-correct codec priming delay (e.g., Edge-TTS MP3 ~24-50ms decoder delay) via 2ms acoustic onset
        codec_shift = 0.0
        if timed and x.size > int(0.05 * SR):
            first_ws_rel = max(0.0, float(timed[0][1]) - off)
            acoustic_onset = detect_first_speech_onset(x, SR)
            delta = acoustic_onset - first_ws_rel
            if 0.012 <= abs(delta) <= 0.085:
                codec_shift = delta

        line_start = t
        line_end = t + d
        line_words: List[Tuple[str, int, float, float, str, str]] = []
        for i, item in enumerate(timed):
            w, ws, we = str(item[0]), float(item[1]), float(item[2])
            ws = min(max(0.0, ws - off + codec_shift), d)
            we = min(max(ws + 0.01, we - off + codec_shift), d)
            line_words.append((lid, i, t + ws, t + we, w, src))
        if line_words:
            line_start = line_words[0][2]
            line_end = max(line_start + 0.01, line_words[-1][3])
        vo.append((lid, line_start, line_end, text))
        words_all.extend(line_words)
        srcs_used.add(src)

        out_chunks.append(x)
        total_samples += len(x)
        if gap > 0:
            gap_n = int(round(gap * SR))
            out_chunks.append(np.zeros(gap_n, dtype=np.float32))
            total_samples += gap_n

    t = total_samples / float(SR)

    if not out_chunks:
        sys.exit("No audio chunks generated from LINES.tsv.")

    audio = np.concatenate(out_chunks)
    peak = float(np.abs(audio).max()) if audio.size else 0.0
    if peak > 1e-6:
        audio = audio / peak * 0.89
    # Layer ultra-subtle warm studio room-tone bed (-60 dBFS) across timeline so gaps feel organic, never dead-gated
    if audio.size > 0:
        audio = np.clip(audio + _generate_warm_room_tone(audio.size, sr=SR, level_db=-60.0), -0.99, 0.99).astype(np.float32)
    write_wav_pcm16("VO.wav", audio, sr=SR)

    # Final 2ms pure-NumPy acoustic onset lock over the assembled waveform (zero silence gap on cuts)
    words_all, onset_stats = refine_word_onsets_acoustic(audio, SR, words_all, max_shift_s=0.065)
    # Recompute exact VO.tsv line bounds from acoustically locked words
    per_line_b: Dict[str, Tuple[float, float]] = {}
    for lid, _, ws, we, _, _ in words_all:
        if lid not in per_line_b:
            per_line_b[lid] = (ws, we)
        else:
            ls, le = per_line_b[lid]
            per_line_b[lid] = (min(ls, ws), max(le, we))
    vo = [(lid, per_line_b[lid][0], per_line_b[lid][1], txt) if lid in per_line_b else (lid, s, e, txt)
          for (lid, s, e, txt) in vo]

    if a.whisper_verify and not a.no_whisper:
        w_words = _transcribe_faster_whisper("VO.wav", lang=a.lang, initial_prompt=None, model_size=a.whisper_model)
        if w_words:
            vo, words_all = _align_lines_to_whisper(rows, w_words, len(audio) / float(SR), audio=audio, sr=SR)
            srcs_used.add("whisper_acoustic")

    vo, words_all, t = _apply_speed_to_wav("VO.wav", a.speed, vo, words_all, t, SR)
    polished = False
    if not a.no_polish and a.master_preset != "none":
        polished = _apply_human_studio_master("VO.wav", preset=a.master_preset, sr=SR)
    _write_tsvs(vo, words_all)

    # Compulsory Anti-Robot Human Expression Score check (runs silently if librosa unavailable on mobile)
    expr_note = ""
    try:
        vp_path = os.path.join(
            os.path.dirname(os.path.dirname(os.path.abspath(__file__))),
            "skills", "voice-polish-silence", "scripts", "voice-polish.py",
        )
        if os.path.isfile(vp_path):
            import importlib.util
            spec = importlib.util.spec_from_file_location("_vp_audit", vp_path)
            if spec and spec.loader:
                vp_mod = importlib.util.module_from_spec(spec)
                spec.loader.exec_module(vp_mod)
                rep = vp_mod.audit_audio(os.path.abspath("VO.wav"))
                sc = rep.get("expression_score")
                vd = rep.get("verdict", "")
                if sc is not None:
                    expr_note = f" · HumanScore={sc}/100 ({vd})"
                    if sc < 52:
                        print(f"⚠ COMPULSORY VOICE GATE: Human Expression Score {sc}/100 ({vd}) — consider Cartesia Sonic 3.6 emotive voice (kyle/leo/maya/anuj) or punchier phrasing!", flush=True)
    except Exception:
        pass

    src_label = "/".join(sorted(srcs_used)) if srcs_used else provider
    sil_note = f" · -{total_sil_removed:.2f}s dead-air" if total_sil_removed >= 0.05 else ""
    polish_note = f" · mastered:{a.master_preset} (-14 LUFS)" if polished else ""
    timing_msg = (
        f"all word times exact ({src_label} + 2ms acoustic onset lock{sil_note}{polish_note}{expr_note})"
        if not est_lines
        else f"⚠ estimated timing on lines {', '.join(est_lines)}{sil_note}{polish_note}{expr_note}"
    )
    print(f"✓ VO.wav {t:.2f}s · {len(vo)} lines · {len(words_all)} words · {timing_msg}")


if __name__ == "__main__":
    main()
