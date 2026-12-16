#!/usr/bin/env python3
"""
voice-polish.py (v2.0) — Studio Raw Voice Cleanup, Word-Level Filler/Stutter Surgery,
Smart Breath-Aware Silence Remover, Anti-Boring Prosody Auditor, and True 2-Pass EBU R128 Masterer.

Works standalone on ANY audio/video file (raw mic/phone recordings, podcasts, talking-head footage,
Cartesia Sonic 3.6 TTS, ElevenLabs, 10s Reels to 60+ min long-form) AND as an importable
module used by voice-director.py, script-voice-builder.py, and sfx-spotter.py.

Subcommands:
  clean    Raw recorded voice cleanup: de-click, adaptive de-noise, room de-reverb, de-ess, breath taming
  surgery  Word-level filler ('um'/'uh') & stutter ('the the') removal + silence trim + remapped words.json
  trim     Remove dead air & awkward silences with natural breath preservation + zero-click crossfades
  audit    Score vocal expressiveness (0-100) & detect boring/flat/monotone windows via Librosa
  master   Broadcast vocal EQ + de-ess + compression + optional creator EQ match + true 2-pass -14 LUFS
  polish   All-in-one studio pipeline: optional clean -> optional surgery/trim -> 2-pass master -> audit

Examples:
  python3 voice-polish.py clean raw-mic.wav --out cleaned.wav --mic phone-bedroom --tame-breaths
  python3 voice-polish.py surgery cleaned.wav --out tight.wav --pace reel --cut-fillers --cut-stutters
  python3 voice-polish.py master tight.wav --out master.wav --preset hookrex-mentor --match-profile me/audio-profiles/hookrex.json
  python3 voice-polish.py polish raw.wav --out master.wav --clean --mic usb-mic --cut-fillers --pace youtube --preset sm7b-podcast
"""
from __future__ import annotations

import argparse
import json
import math
import os
import re
import subprocess
import sys
import tempfile
from pathlib import Path
from typing import Any

PACE_PRESETS: dict[str, dict[str, float]] = {
    "tight": {
        "min_silence": 0.18,
        "target_pause": 0.09,
        "long_pause_trigger": 0.70,
        "long_target_pause": 0.17,
        "keep_tail": 0.055,
        "keep_lead": 0.045,
        "lead_in": 0.03,
        "tail_out": 0.10,
        "margin_db": 27.0,
        "crossfade": 0.010,
    },
    "reel": {
        "min_silence": 0.24,
        "target_pause": 0.13,
        "long_pause_trigger": 0.80,
        "long_target_pause": 0.22,
        "keep_tail": 0.075,
        "keep_lead": 0.055,
        "lead_in": 0.04,
        "tail_out": 0.12,
        "margin_db": 28.0,
        "crossfade": 0.012,
    },
    "youtube": {
        "min_silence": 0.36,
        "target_pause": 0.20,
        "long_pause_trigger": 0.95,
        "long_target_pause": 0.34,
        "keep_tail": 0.100,
        "keep_lead": 0.075,
        "lead_in": 0.05,
        "tail_out": 0.16,
        "margin_db": 29.0,
        "crossfade": 0.014,
    },
    "channel-mentor": {
        "min_silence": 0.34,
        "target_pause": 0.16,
        "long_pause_trigger": 0.85,
        "long_target_pause": 0.30,
        "keep_tail": 0.085,
        "keep_lead": 0.065,
        "lead_in": 0.04,
        "tail_out": 0.14,
        "margin_db": 29.0,
        "crossfade": 0.013,
    },
    "podcast": {
        "min_silence": 0.45,
        "target_pause": 0.25,
        "long_pause_trigger": 1.10,
        "long_target_pause": 0.40,
        "keep_tail": 0.110,
        "keep_lead": 0.085,
        "lead_in": 0.06,
        "tail_out": 0.18,
        "margin_db": 29.0,
        "crossfade": 0.014,
    },
    "documentary": {
        "min_silence": 0.58,
        "target_pause": 0.34,
        "long_pause_trigger": 1.25,
        "long_target_pause": 0.50,
        "keep_tail": 0.120,
        "keep_lead": 0.095,
        "lead_in": 0.08,
        "tail_out": 0.22,
        "margin_db": 30.0,
        "crossfade": 0.016,
    },
}

# Pre-loudnorm tone/EQ/de-ess/compression chains (true 2-pass EBU R128 loudnorm runs AFTER these!)
MASTER_TONE_CHAINS: dict[str, tuple[str, float, float]] = {
    # preset_name: (ffmpeg_filter_chain, default_target_lufs, default_lra)
    "human-warm": (
        # Zero-robotic warm studio condenser/SM7B contour:
        # natural chest body + mud relief + silky human presence + anti-metallic 6.8kHz smoothing + soft glue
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
    "narrator": (
        "highpass=f=80,"
        "equalizer=f=180:t=q:w=1.2:g=-1.6,"
        "equalizer=f=3200:t=q:w=1.4:g=1.8,"
        "equalizer=f=9500:t=q:w=0.9:g=0.9,"
        "deesser=i=0.28:m=0.45:f=0.5:s=o,"
        "acompressor=threshold=-20dB:ratio=2.4:attack=8:release=110:makeup=1.5",
        -14.0, 7.0,
    ),
    "punchy-reel": (
        "highpass=f=90,"
        "equalizer=f=200:t=q:w=1.2:g=-2.0,"
        "equalizer=f=3400:t=q:w=1.3:g=2.4,"
        "equalizer=f=10000:t=q:w=0.9:g=1.2,"
        "deesser=i=0.35:m=0.50:f=0.52:s=o,"
        "acompressor=threshold=-19dB:ratio=3.0:attack=6:release=90:makeup=2.0",
        -13.5, 6.0,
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
    "hookrex-mentor": (
        "highpass=f=72,"
        "equalizer=f=130:t=q:w=1.1:g=2.4,"
        "equalizer=f=320:t=q:w=1.3:g=-1.6,"
        "equalizer=f=2600:t=q:w=1.5:g=1.1,"
        "equalizer=f=5000:t=q:w=1.1:g=-2.0,"
        "equalizer=f=9000:t=q:w=0.9:g=-1.0,"
        "deesser=i=0.26:m=0.45:f=0.5:s=o,"
        "acompressor=threshold=-20dB:ratio=2.3:attack=8:release=115:makeup=1.6",
        -14.0, 7.0,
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
    "cinematic-trailer": (
        "highpass=f=65,"
        "equalizer=f=105:t=q:w=1.0:g=2.8,"
        "equalizer=f=260:t=q:w=1.4:g=-2.4,"
        "equalizer=f=3800:t=q:w=1.3:g=2.2,"
        "equalizer=f=10500:t=q:w=0.9:g=1.1,"
        "deesser=i=0.30:m=0.45:f=0.5:s=o,"
        "acompressor=threshold=-18dB:ratio=3.2:attack=5:release=95:makeup=2.2",
        -14.0, 6.5,
    ),
    "clear-tutorial": (
        "highpass=f=85,"
        "equalizer=f=220:t=q:w=1.3:g=-2.2,"
        "equalizer=f=1600:t=q:w=1.4:g=0.8,"
        "equalizer=f=3000:t=q:w=1.3:g=2.1,"
        "equalizer=f=9000:t=q:w=0.9:g=0.8,"
        "deesser=i=0.34:m=0.50:f=0.52:s=o,"
        "acompressor=threshold=-20dB:ratio=2.5:attack=7:release=100:makeup=1.6",
        -14.0, 6.5,
    ),
    "bedroom-rescue": (
        "highpass=f=95,"
        "equalizer=f=250:t=q:w=1.5:g=-3.0,"
        "equalizer=f=520:t=q:w=1.6:g=-2.0,"
        "equalizer=f=2900:t=q:w=1.3:g=2.2,"
        "equalizer=f=7000:t=q:w=1.2:g=-1.5,"
        "deesser=i=0.40:m=0.55:f=0.52:s=o,"
        "acompressor=threshold=-19dB:ratio=2.8:attack=6:release=95:makeup=1.8",
        -14.0, 6.5,
    ),
    "clear-natural": (
        "highpass=f=75,"
        "equalizer=f=180:t=q:w=1.2:g=-0.8,"
        "equalizer=f=2800:t=q:w=1.4:g=0.9,"
        "acompressor=threshold=-21dB:ratio=1.8:attack=10:release=120:makeup=1.0",
        -14.0, 7.0,
    ),
    "raw-clean": (
        "highpass=f=75",
        -14.0, 7.0,
    ),
}

# Backward-compatible dict alias
MASTER_PRESETS: dict[str, str] = {k: v[0] for k, v in MASTER_TONE_CHAINS.items()}

MIC_CLEAN_PRESETS: dict[str, dict[str, Any]] = {
    "phone-bedroom": {
        "hpf_hz": 90,
        "declick": True,
        "denoise_nr": 11.5,      # dB cap: preserves human vocal harmonics with zero metallic/underwater phasing
        "dereverb_gate_range": 0.30,  # -10.5 dB soft downward expansion in room tails (never hard-chops)
        "dereverb_ratio": 2.2,
        "deess_i": 0.40,
        "breath_duck_db": -10.5,
    },
    "usb-mic": {
        "hpf_hz": 80,
        "declick": True,
        "denoise_nr": 8.5,       # gentle cap for 100% natural voice timbre
        "dereverb_gate_range": 0.45,  # -7 dB soft tail pull
        "dereverb_ratio": 1.8,
        "deess_i": 0.32,
        "breath_duck_db": -9.5,
    },
    "studio-condenser": {
        "hpf_hz": 75,
        "declick": True,
        "denoise_nr": 6.0,
        "dereverb_gate_range": 0.65,  # -3.7 dB ultra-gentle noise floor tidy
        "dereverb_ratio": 1.5,
        "deess_i": 0.30,
        "breath_duck_db": -9.0,
    },
    "ai-tts": {
        "hpf_hz": 72,
        "declick": False,
        "denoise_nr": 0.0,            # Never FFT-denoise clean TTS
        "dereverb_gate_range": 1.0,   # Off
        "dereverb_ratio": 1.0,
        "deess_i": 0.0,
        "breath_duck_db": 0.0,
    },
}

PURE_FILLERS = {
    "um", "umm", "ummm", "uh", "uhh", "uhhh", "erm", "er", "ah", "ahh", "ahhh",
    "hmm", "hmmm", "mm", "mmm", "mhm", "uh-huh", "uhm",
}

DISCOURSE_FILLERS = {
    "like", "basically", "literally", "actually", "matlab", "yaani", "toh",
}


def ffprobe_duration(path: Path) -> float:
    r = subprocess.run(
        [
            "ffprobe", "-v", "error",
            "-show_entries", "format=duration",
            "-of", "csv=p=0", str(path),
        ],
        capture_output=True, text=True, check=True,
    )
    return float(r.stdout.strip() or 0.0)


def _extract_analysis_wav(src: Path, tmp_dir: Path) -> Path:
    """Convert any audio/video file to 16kHz mono WAV for fast Librosa analysis."""
    wav = tmp_dir / "analysis_16k.wav"
    subprocess.run(
        [
            "ffmpeg", "-y", "-loglevel", "error",
            "-i", str(src),
            "-vn", "-ar", "16000", "-ac", "1", "-c:a", "pcm_s16le",
            str(wav),
        ],
        check=True,
    )
    return wav


def measure_noise_and_speech_levels(wav_16k: Path) -> dict[str, float]:
    """Estimate active speech level, ambient noise floor (dBFS), and estimated SNR."""
    import librosa
    import numpy as np

    y, sr = librosa.load(str(wav_16k), sr=16000, mono=True)
    if len(y) < 1600:
        return {"speech_db": -20.0, "noise_floor_db": -60.0, "snr_db": 40.0}

    rms = librosa.feature.rms(y=y, frame_length=512, hop_length=160)[0]
    rms_db = 20.0 * np.log10(np.maximum(rms, 1e-7))
    speech_db = float(np.percentile(rms_db, 85))
    # Use 12th percentile for noise floor (avoids digital zero edges while catching true room hum)
    non_zero = rms_db[rms_db > -88.0]
    noise_floor_db = float(np.percentile(non_zero, 12)) if len(non_zero) > 10 else -68.0
    snr_db = max(0.0, speech_db - noise_floor_db)
    return {
        "speech_db": round(speech_db, 2),
        "noise_floor_db": round(noise_floor_db, 2),
        "snr_db": round(snr_db, 2),
    }


def tame_breaths_dsp(in_wav: Path, out_wav: Path, duck_db: float = -10.0) -> dict[str, Any]:
    """
    Smoothly attenuate loud unvoiced mic inhales by duck_db (e.g. -10 dB) with raised-cosine ramps,
    instead of harshly cutting them to zero! Preserves organic human breath rhythm without loud gasps.
    """
    import librosa
    import numpy as np
    import soundfile as sf

    if duck_db >= -0.5:
        if in_wav != out_wav:
            subprocess.run(["ffmpeg", "-y", "-loglevel", "error", "-i", str(in_wav), "-c", "copy", str(out_wav)], check=True)
        return {"breaths_tamed": 0, "duck_db": duck_db}

    data, sr = sf.read(str(in_wav), dtype="float32", always_2d=True)
    mono = np.mean(data, axis=1)
    n_samples = len(mono)
    if n_samples < int(sr * 0.5):
        sf.write(str(out_wav), data, sr, subtype="PCM_24")
        return {"breaths_tamed": 0, "duck_db": duck_db}

    hop = max(128, int(sr * 0.010))  # 10ms
    win = max(512, int(sr * 0.025))
    rms = librosa.feature.rms(y=mono, frame_length=win, hop_length=hop)[0]
    rms_db = 20.0 * np.log10(np.maximum(rms, 1e-7))
    zcr = librosa.feature.zero_crossing_rate(y=mono, frame_length=win, hop_length=hop)[0]
    flat = librosa.feature.spectral_flatness(y=mono, n_fft=min(2048, win * 2), hop_length=hop)[0]

    speech_ref = float(np.percentile(rms_db, 85))
    # Breath candidate frames: quieter than voiced speech (-34 dB .. -9 dB below ref),
    # relatively noisy/unvoiced (high spectral flatness & elevated ZCR)
    is_breath = (
        (rms_db > speech_ref - 34.0)
        & (rms_db < speech_ref - 9.5)
        & (flat > 0.025)
        & (zcr > 0.065)
    )

    frame_dt = hop / float(sr)
    n_frames = len(rms_db)
    spans: list[tuple[int, int]] = []
    i = 0
    while i < n_frames:
        if is_breath[i]:
            j = i
            while j < n_frames and is_breath[j]:
                j += 1
            dur = (j - i) * frame_dt
            # Real inhales are 0.09s .. 0.46s and typically flanked by silence on one side and speech on the other
            if 0.09 <= dur <= 0.46:
                pre_lo = max(0, i - 10)
                post_hi = min(n_frames, j + 15)
                pre_min = float(np.min(rms_db[pre_lo:i])) if i > pre_lo else -80.0
                post_max = float(np.max(rms_db[j:post_hi])) if post_hi > j else -80.0
                # Confirm it sits adjacent to silence/gap and precedes/follows speech (not a sibilant inside a loud word)
                if pre_min < speech_ref - 24.0 or post_max > speech_ref - 6.0:
                    if not (i > 0 and rms_db[i - 1] > speech_ref - 8.0 and j < n_frames and rms_db[j] > speech_ref - 8.0):
                        spans.append((i, j))
            i = j
        else:
            i += 1

    gain = np.ones(n_samples, dtype=np.float32)
    target_lin = float(10.0 ** (duck_db / 20.0))
    ramp_n = int(0.022 * sr)

    for fi, fj in spans:
        s0 = max(0, int(fi * hop))
        s1 = min(n_samples, int(fj * hop))
        if s1 - s0 < 64:
            continue
        r = min(ramp_n, (s1 - s0) // 3)
        env = np.full(s1 - s0, target_lin, dtype=np.float32)
        if r > 1:
            up = 0.5 * (1.0 + np.cos(np.linspace(0.0, math.pi, r, dtype=np.float32)))
            env[:r] = target_lin + (1.0 - target_lin) * up
            env[-r:] = target_lin + (1.0 - target_lin) * up[::-1]
        gain[s0:s1] = np.minimum(gain[s0:s1], env)

    cleaned = data * gain[:, None]
    out_wav.parent.mkdir(parents=True, exist_ok=True)
    sf.write(str(out_wav), cleaned, sr, subtype="PCM_24")
    return {
        "breaths_tamed": len(spans),
        "duck_db": duck_db,
        "breath_windows": [{"start": round(fi * frame_dt, 3), "end": round(fj * frame_dt, 3)} for fi, fj in spans[:50]],
    }


def clean_raw_voice(
    src_path: Path,
    out_path: Path,
    mic: str = "usb-mic",
    denoise_nr: float | None = None,
    deess: float | None = None,
    tame_breaths: bool = True,
    breath_duck_db: float | None = None,
    dereverb: bool = True,
    report_path: Path | None = None,
) -> dict[str, Any]:
    """
    Studio Raw Recorded Voice Cleanup Chain:
      1. Mouth-click & plosive impulse repair (adeclick + steep HPF)
      2. Adaptive FFT spectral de-noise calibrated to measured ambient floor (afftdn)
      3. Gentle room de-reverb / tail tightening (soft downward expander agate)
      4. Targeted 5-8 kHz sibilance control (deesser)
      5. Smooth unvoiced inhale taming (preserves natural breath rhythm at -10 dB)
    """
    cfg = dict(MIC_CLEAN_PRESETS.get(mic, MIC_CLEAN_PRESETS["usb-mic"]))
    if denoise_nr is not None:
        cfg["denoise_nr"] = float(denoise_nr)
    if deess is not None:
        cfg["deess_i"] = float(deess)
    if breath_duck_db is not None:
        cfg["breath_duck_db"] = float(breath_duck_db)

    src_path = Path(src_path).resolve()
    out_path = Path(out_path).resolve()
    out_path.parent.mkdir(parents=True, exist_ok=True)

    with tempfile.TemporaryDirectory() as tmp:
        tdir = Path(tmp)
        wav_16k = _extract_analysis_wav(src_path, tdir)
        levels_before = measure_noise_and_speech_levels(wav_16k)

        filters: list[str] = []
        if cfg["declick"]:
            filters.append("adeclick=w=30:o=75:t=6.0")
        filters.append(f"highpass=f={cfg['hpf_hz']}:poles=2")

        # Adaptive afftdn locked safely to measured ambient floor (skip if recording is already studio-silent)
        nr = float(cfg["denoise_nr"])
        if nr > 0.5 and levels_before["noise_floor_db"] > -64.0:
            # Clamp noise floor strictly below speech so voice is never eaten
            nf = max(-72.0, min(levels_before["speech_db"] - 22.0, levels_before["noise_floor_db"] + 3.0))
            eff_nr = min(nr, max(4.0, (levels_before["noise_floor_db"] + 66.0) * 0.65))
            filters.append(f"afftdn=nr={eff_nr:.1f}:nf={nf:.1f}:tn=1:om=o")
        else:
            eff_nr = 0.0

        # Soft room tail / de-reverb downward expansion (never hard-chops!)
        gate_range = float(cfg["dereverb_gate_range"])
        if dereverb and gate_range < 0.95 and levels_before["snr_db"] < 42.0:
            thresh_db = max(-52.0, min(-28.0, levels_before["speech_db"] - 24.0))
            thresh_lin = 10.0 ** (thresh_db / 20.0)
            filters.append(
                f"agate=threshold={thresh_lin:.5f}:ratio={cfg['dereverb_ratio']:.1f}:"
                f"range={gate_range:.2f}:attack=12:release=180:knee=4.0"
            )

        deess_i = float(cfg["deess_i"])
        if deess_i > 0.05:
            filters.append(f"deesser=i={deess_i:.2f}:m=0.5:f=0.52:s=o")

        stage1 = tdir / "cleaned_ff.wav"
        subprocess.run(
            [
                "ffmpeg", "-y", "-loglevel", "error",
                "-i", str(src_path), "-vn",
                "-af", ",".join(filters),
                "-ar", "48000", "-ac", "2", "-c:a", "pcm_s24le",
                str(stage1),
            ],
            check=True,
        )

        if tame_breaths and cfg["breath_duck_db"] < -0.5:
            breath_rep = tame_breaths_dsp(stage1, out_path, duck_db=float(cfg["breath_duck_db"]))
        else:
            subprocess.run(["ffmpeg", "-y", "-loglevel", "error", "-i", str(stage1), "-c", "copy", str(out_path)], check=True)
            breath_rep = {"breaths_tamed": 0, "duck_db": 0.0}

        wav_after = _extract_analysis_wav(out_path, tdir)
        levels_after = measure_noise_and_speech_levels(wav_after)

    report = {
        "source": str(src_path),
        "output": str(out_path),
        "mic_preset": mic,
        "filter_chain": ",".join(filters),
        "denoise_applied_db": round(eff_nr, 2),
        "levels_before": levels_before,
        "levels_after": levels_after,
        "snr_gain_db": round(levels_after["snr_db"] - levels_before["snr_db"], 2),
        "breath_taming": breath_rep,
    }
    if report_path:
        rp = Path(report_path).resolve()
        rp.parent.mkdir(parents=True, exist_ok=True)
        rp.write_text(json.dumps(report, indent=2) + "\n", encoding="utf-8")
    return report


def detect_speech_and_silences(
    wav_16k: Path,
    min_silence: float = 0.30,
    margin_db: float = 28.0,
    fixed_threshold_db: float | None = None,
) -> dict[str, Any]:
    """Streaming-safe Librosa RMS silence & speech span detector."""
    import librosa
    import numpy as np

    sr = 16000
    hop = 160  # 10ms resolution
    frame_len = 512

    rms_chunks = []
    for block in librosa.stream(
        str(wav_16k),
        block_length=512,
        frame_length=frame_len,
        hop_length=hop,
        mono=True,
        fill_value=0.0,
    ):
        r = librosa.feature.rms(y=block, frame_length=frame_len, hop_length=hop, center=False)[0]
        rms_chunks.append(r)

    if not rms_chunks:
        return {
            "duration": 0.0,
            "threshold_db": -40.0,
            "silences": [],
            "speech_spans": [],
            "dead_air_pct": 0.0,
        }

    rms = np.concatenate(rms_chunks)
    n_frames = len(rms)
    frame_dt = hop / float(sr)
    duration = ffprobe_duration(wav_16k)
    if duration <= 0.0:
        duration = n_frames * frame_dt

    rms_db = 20.0 * np.log10(np.maximum(rms, 1e-7))
    speech_ref_db = float(np.percentile(rms_db, 85))
    if fixed_threshold_db is not None:
        thresh_db = float(fixed_threshold_db)
    else:
        thresh_db = max(-54.0, min(-24.0, speech_ref_db - margin_db))

    is_silent = rms_db < thresh_db

    # Bridge tiny < 45ms energy spikes inside silence (micro-mouth clicks / noise blips)
    min_speech_frames = max(1, int(round(0.045 / frame_dt)))
    i = 0
    while i < n_frames:
        if not is_silent[i]:
            j = i
            while j < n_frames and not is_silent[j]:
                j += 1
            if (j - i) < min_speech_frames:
                is_silent[i:j] = True
            i = j
        else:
            i += 1

    silences = []
    i = 0
    while i < n_frames:
        if is_silent[i]:
            j = i
            while j < n_frames and is_silent[j]:
                j += 1
            st = i * frame_dt
            en = min(duration, j * frame_dt)
            dur = en - st
            if dur >= min_silence or i == 0 or j == n_frames:
                silences.append({
                    "start": round(st, 4),
                    "end": round(en, 4),
                    "duration": round(dur, 4),
                    "edge": "lead" if i == 0 else ("tail" if j == n_frames else "mid"),
                })
            i = j
        else:
            i += 1

    total_sil_sec = sum(s["duration"] for s in silences if s["duration"] >= 0.18)
    dead_air_pct = round(100.0 * min(duration, total_sil_sec) / max(duration, 1e-6), 2)

    return {
        "duration": round(duration, 4),
        "speech_ref_db": round(speech_ref_db, 2),
        "threshold_db": round(thresh_db, 2),
        "silences": silences,
        "dead_air_pct": dead_air_pct,
    }


def plan_keep_segments(
    duration: float,
    silences: list[dict[str, Any]],
    cfg: dict[str, float],
    extra_cuts: list[dict[str, Any]] | None = None,
) -> tuple[list[dict[str, float]], list[dict[str, Any]]]:
    """
    Convert detected silences + optional word-surgery cuts into natural breath-preserving keep segments.
    """
    if duration <= 0.0:
        return [], []

    min_sil = cfg["min_silence"]
    target_pause = cfg["target_pause"]
    long_trigger = cfg["long_pause_trigger"]
    long_target = cfg["long_target_pause"]
    keep_tail = cfg["keep_tail"]
    keep_lead = cfg["keep_lead"]
    lead_in = cfg["lead_in"]
    tail_out = cfg["tail_out"]

    cuts: list[dict[str, Any]] = list(extra_cuts or [])
    for s in silences:
        st, en, sd, edge = s["start"], s["end"], s["duration"], s["edge"]
        if edge == "lead":
            if sd > lead_in + 0.03:
                cuts.append({"from": 0.0, "to": max(0.0, en - lead_in), "kind": "lead_trim"})
            continue
        if edge == "tail":
            if sd > tail_out + 0.04:
                cuts.append({"from": min(duration, st + tail_out), "to": duration, "kind": "tail_trim"})
            continue

        if sd < min_sil:
            continue

        desired = long_target if sd >= long_trigger else target_pause
        if sd <= desired + 0.03:
            continue

        base_keep = keep_tail + keep_lead
        if desired > base_keep:
            extra = (desired - base_keep) * 0.5
            cut_start = st + keep_tail + extra
            cut_end = en - keep_lead - extra
        else:
            ratio = desired / max(base_keep, 1e-6)
            cut_start = st + keep_tail * ratio
            cut_end = en - keep_lead * ratio

        if cut_end - cut_start >= 0.04:
            cuts.append({
                "from": round(cut_start, 4),
                "to": round(cut_end, 4),
                "kind": "long_pause_compress" if sd >= long_trigger else "pause_compress",
                "orig_silence": round(sd, 3),
                "kept_pause": round(sd - (cut_end - cut_start), 3),
            })

    # Merge overlapping or touching cuts cleanly
    cuts.sort(key=lambda c: (c["from"], c["to"]))
    merged: list[dict[str, Any]] = []
    for c in cuts:
        cf, ct = max(0.0, float(c["from"])), min(duration, float(c["to"]))
        if ct - cf < 0.025:
            continue
        if merged and cf <= merged[-1]["to"] + 0.02:
            merged[-1]["to"] = max(merged[-1]["to"], ct)
            if c.get("kind") not in str(merged[-1].get("kind", "")):
                merged[-1]["kind"] = f"{merged[-1]['kind']}+{c.get('kind', 'cut')}"
        else:
            item = dict(c)
            item["from"] = round(cf, 4)
            item["to"] = round(ct, 4)
            merged.append(item)

    keeps: list[dict[str, float]] = []
    cursor = 0.0
    for c in merged:
        if c["from"] > cursor + 0.025:
            keeps.append({"from": round(cursor, 4), "to": round(c["from"], 4)})
        cursor = max(cursor, c["to"])
    if duration > cursor + 0.025:
        keeps.append({"from": round(cursor, 4), "to": round(duration, 4)})

    if not keeps:
        keeps = [{"from": 0.0, "to": round(duration, 4)}]

    return keeps, merged


def _splice_segments_ffmpeg(
    src_media: Path,
    segs: list[dict[str, float]],
    out_wav: Path,
    crossfade: float = 0.012,
    sample_rate: int = 48000,
    channels: int = 2,
) -> None:
    """Hierarchical batch FFmpeg splicer (scales cleanly to 60+ min / 800+ cuts)."""
    out_wav.parent.mkdir(parents=True, exist_ok=True)
    if len(segs) == 1:
        s = segs[0]
        subprocess.run(
            [
                "ffmpeg", "-y", "-loglevel", "error", "-i", str(src_media),
                "-vn", "-af", f"atrim={s['from']}:{s['to']},asetpts=PTS-STARTPTS",
                "-ar", str(sample_rate), "-ac", str(channels), "-c:a", "pcm_s24le",
                str(out_wav),
            ],
            check=True,
        )
        return

    if len(segs) <= 50:
        parts = []
        for i, s in enumerate(segs):
            parts.append(f"[0:a]atrim={s['from']}:{s['to']},asetpts=PTS-STARTPTS[p{i}]")
        if crossfade > 0.0:
            chain = []
            last = "p0"
            for i in range(1, len(segs)):
                seg_dur = segs[i]["to"] - segs[i]["from"]
                prev_dur = segs[i - 1]["to"] - segs[i - 1]["from"]
                cf = min(crossfade, seg_dur * 0.25, prev_dur * 0.25)
                if cf >= 0.003:
                    chain.append(f"[{last}][p{i}]acrossfade=d={cf:.4f}:c1=hsin:c2=hsin[x{i}]")
                else:
                    chain.append(f"[{last}][p{i}]concat=n=2:v=0:a=1[x{i}]")
                last = f"x{i}"
            graph = ";".join(parts + chain) + f";[{last}]anull[out]"
        else:
            graph = ";".join(parts) + ";" + "".join(f"[p{i}]" for i in range(len(segs))) + f"concat=n={len(segs)}:v=0:a=1[out]"

        with tempfile.NamedTemporaryFile("w", suffix=".txt", delete=False, encoding="utf-8") as gf:
            gf.write(graph)
            gpath = gf.name
        try:
            subprocess.run(
                [
                    "ffmpeg", "-y", "-loglevel", "error",
                    "-i", str(src_media), "-vn",
                    "-filter_complex_script", gpath,
                    "-map", "[out]",
                    "-ar", str(sample_rate), "-ac", str(channels), "-c:a", "pcm_s24le",
                    str(out_wav),
                ],
                check=True,
            )
        finally:
            Path(gpath).unlink(missing_ok=True)
        return

    with tempfile.TemporaryDirectory() as tmp:
        tmp_dir = Path(tmp)
        chunks = []
        batch_size = 45
        for b_idx in range(0, len(segs), batch_size):
            batch = segs[b_idx : b_idx + batch_size]
            cpath = tmp_dir / f"chunk_{b_idx:04d}.wav"
            _splice_segments_ffmpeg(src_media, batch, cpath, crossfade, sample_rate, channels)
            chunks.append(cpath)
        lst = tmp_dir / "concat.txt"
        lst.write_text("\n".join(f"file '{c.as_posix()}'" for c in chunks) + "\n", encoding="utf-8")
        subprocess.run(
            [
                "ffmpeg", "-y", "-loglevel", "error",
                "-f", "concat", "-safe", "0", "-i", str(lst),
                "-c", "copy", str(out_wav),
            ],
            check=True,
        )


def transcribe_words_fast(src_path: Path, model_size: str = "base", language: str | None = None) -> dict[str, Any]:
    """Run local faster-whisper word-level transcription cleanly."""
    from faster_whisper import WhisperModel

    model = WhisperModel(model_size, device="cpu", compute_type="int8")
    kw: dict[str, Any] = {"word_timestamps": True, "vad_filter": True}
    if language and language.lower() != "auto":
        kw["language"] = language.split("-")[0].lower()
    segments, info = model.transcribe(str(src_path), **kw)
    words: list[dict[str, Any]] = []
    segs_out: list[dict[str, Any]] = []
    for seg in segments:
        s_words = []
        for w in (seg.words or []):
            item = {
                "word": w.word.strip(),
                "start": round(float(w.start), 3),
                "end": round(float(w.end), 3),
                "prob": round(float(getattr(w, "probability", 1.0)), 3),
            }
            if item["word"]:
                words.append(item)
                s_words.append(item)
        segs_out.append({
            "start": round(float(seg.start), 3),
            "end": round(float(seg.end), 3),
            "text": seg.text.strip(),
            "words": s_words,
        })
    return {
        "language": getattr(info, "language", "unknown"),
        "duration": round(float(getattr(info, "duration", 0.0)), 3),
        "text": " ".join(w["word"] for w in words),
        "words": words,
        "segments": segs_out,
    }


def _remap_words_after_keeps(
    words: list[dict[str, Any]],
    keeps: list[dict[str, float]],
    crossfade: float,
    new_dur: float,
) -> list[dict[str, Any]]:
    """Remap word timestamps cleanly onto the post-cut timeline."""
    parts = []
    at = 0.0
    for idx, s in enumerate(keeps):
        d = float(s["to"]) - float(s["from"])
        if idx > 0 and crossfade > 0:
            prev_d = float(keeps[idx - 1]["to"]) - float(keeps[idx - 1]["from"])
            cf = min(crossfade, d * 0.25, prev_d * 0.25)
            if cf >= 0.003:
                at = max(0.0, at - cf)
        parts.append({"from": float(s["from"]), "to": float(s["to"]), "at": at, "dur": d})
        at += d

    mapped = []
    p_idx = 0
    for w in words:
        ws, we = float(w["start"]), float(w["end"])
        while p_idx < len(parts) and parts[p_idx]["to"] <= ws + 0.01:
            p_idx += 1
        if p_idx >= len(parts):
            break
        p = parts[p_idx]
        mid = 0.5 * (ws + we)
        if mid < p["from"] or mid > p["to"]:
            continue
        cs = max(ws, p["from"])
        ce = min(max(we, cs + 0.04), p["to"])
        ns = round(p["at"] + (cs - p["from"]), 3)
        ne = round(min(new_dur, p["at"] + (ce - p["from"])), 3)
        mapped.append({
            "word": w["word"],
            "start": ns,
            "end": ne,
            "src_start": ws,
            "src_end": we,
        })
    return mapped


def voice_surgery(
    src_path: Path,
    out_path: Path,
    pace: str = "youtube",
    cut_fillers: bool = True,
    cut_stutters: bool = True,
    cut_discourse: bool = False,
    trim_pauses: bool = True,
    drop_ranges: str = "",
    transcript_in: Path | None = None,
    whisper_model: str = "base",
    language: str | None = None,
    words_out: Path | None = None,
    report_path: Path | None = None,
) -> dict[str, Any]:
    """
    Word-level surgical voice editor:
      - Excises verbal fillers ('um', 'uh', 'umm', 'erm', 'ah', 'hmm')
      - Excises accidental consecutive stutters ('the the', 'I I', 'toh toh')
      - Optional isolated discourse crutches ('like,', 'basically,', 'matlab,')
      - Optional manual time-range drops (--drop 12.1-14.0,33.5-35.0)
      - Optional breath-aware silence tightening in the SAME single splice pass
      - Emits 1:1 remapped words.json so downstream captions & SFX stay frame-locked!
    """
    src_path = Path(src_path).resolve()
    out_path = Path(out_path).resolve()
    out_path.parent.mkdir(parents=True, exist_ok=True)
    cfg = dict(PACE_PRESETS.get(pace, PACE_PRESETS["youtube"]))

    if transcript_in and Path(transcript_in).is_file():
        tr = json.loads(Path(transcript_in).read_text(encoding="utf-8"))
    else:
        tr = transcribe_words_fast(src_path, model_size=whisper_model, language=language)

    words = tr.get("words") or [w for seg in tr.get("segments", []) for w in seg.get("words", [])]
    extra_cuts: list[dict[str, Any]] = []
    removed_fillers: list[dict[str, Any]] = []
    removed_stutters: list[dict[str, Any]] = []

    def _norm_w(s: str) -> str:
        return re.sub(r"[^a-zA-Z0-9\u0900-\u097F'-]", "", s).lower()

    for idx, w in enumerate(words):
        nw = _norm_w(str(w.get("word", "")))
        ws, we = float(w["start"]), float(w["end"])
        prev_gap = ws - float(words[idx - 1]["end"]) if idx > 0 else 1.0
        next_gap = float(words[idx + 1]["start"]) - we if idx + 1 < len(words) else 1.0

        # 1. Pure fillers ('um', 'uh', 'umm', 'erm', 'hmm')
        if cut_fillers and nw in PURE_FILLERS:
            pad_l = min(0.03, max(0.0, prev_gap * 0.4))
            pad_r = min(0.03, max(0.0, next_gap * 0.4))
            cut = {"from": round(max(0.0, ws - pad_l), 4), "to": round(we + pad_r, 4), "kind": "filler", "word": w["word"]}
            extra_cuts.append(cut)
            removed_fillers.append(cut)
            continue

        # 2. Optional isolated discourse crutches ('like,', 'basically,', 'matlab,')
        if cut_discourse and nw in DISCOURSE_FILLERS and prev_gap >= 0.14 and next_gap >= 0.14:
            cut = {"from": round(max(0.0, ws - 0.02), 4), "to": round(we + 0.02, 4), "kind": "discourse", "word": w["word"]}
            extra_cuts.append(cut)
            removed_fillers.append(cut)
            continue

        # 3. Consecutive accidental stutter repeat ('the the', 'toh toh') — drop the FIRST hesitated take
        if cut_stutters and idx + 1 < len(words) and len(nw) >= 1:
            next_nw = _norm_w(str(words[idx + 1].get("word", "")))
            if nw == next_nw and next_gap <= 0.65 and not str(w.get("word", "")).endswith((".", "?", "!")):
                cut = {
                    "from": round(max(0.0, ws - 0.015), 4),
                    "to": round(float(words[idx + 1]["start"]) - 0.01, 4),
                    "kind": "stutter",
                    "word": w["word"],
                }
                if cut["to"] > cut["from"] + 0.04:
                    extra_cuts.append(cut)
                    removed_stutters.append(cut)

    # 4. Manual --drop time ranges
    if drop_ranges:
        for chunk in drop_ranges.split(","):
            chunk = chunk.strip()
            if "-" in chunk:
                a, b = chunk.split("-", 1)
                try:
                    t0, t1 = float(a.strip()), float(b.strip())
                    if t1 > t0:
                        extra_cuts.append({"from": t0, "to": t1, "kind": "manual_drop"})
                except ValueError:
                    pass

    with tempfile.TemporaryDirectory() as tmp:
        tdir = Path(tmp)
        wav_16k = _extract_analysis_wav(src_path, tdir)
        if trim_pauses:
            det = detect_speech_and_silences(wav_16k, min_silence=cfg["min_silence"], margin_db=cfg["margin_db"])
            silences = det["silences"]
            orig_dur = det["duration"]
        else:
            silences = []
            orig_dur = ffprobe_duration(wav_16k)

        keeps, merged_cuts = plan_keep_segments(orig_dur, silences, cfg, extra_cuts=extra_cuts)
        _splice_segments_ffmpeg(src_path, keeps, out_path, crossfade=cfg["crossfade"])
        new_dur = ffprobe_duration(out_path)

    mapped_words = _remap_words_after_keeps(words, keeps, cfg["crossfade"], new_dur)
    words_doc = {
        "source": str(src_path),
        "output": str(out_path),
        "language": tr.get("language", "unknown"),
        "duration": round(new_dur, 3),
        "text": " ".join(w["word"] for w in mapped_words),
        "words": mapped_words,
        "cuts": merged_cuts,
    }
    w_path = Path(words_out).resolve() if words_out else out_path.with_suffix(".words.json")
    w_path.write_text(json.dumps(words_doc, indent=2, ensure_ascii=False) + "\n", encoding="utf-8")

    removed_sec = max(0.0, round(orig_dur - new_dur, 3))
    report = {
        "source": str(src_path),
        "output": str(out_path),
        "words_json": str(w_path),
        "original_duration": round(orig_dur, 3),
        "edited_duration": round(new_dur, 3),
        "removed_sec": removed_sec,
        "reduction_pct": round(100.0 * removed_sec / max(orig_dur, 1e-6), 2),
        "fillers_removed": len(removed_fillers),
        "stutters_removed": len(removed_stutters),
        "total_cuts": len(merged_cuts),
        "words_count": len(mapped_words),
        "removed_fillers": removed_fillers,
        "removed_stutters": removed_stutters,
    }
    if report_path:
        rp = Path(report_path).resolve()
        rp.parent.mkdir(parents=True, exist_ok=True)
        rp.write_text(json.dumps(report, indent=2, ensure_ascii=False) + "\n", encoding="utf-8")
    return report


def trim_silence_pydub(
    src_path: Path,
    out_path: Path,
    keep_silence_sec: float = 0.05,
    min_silence_ms: int = 100,
    threshold_db: float = -45.0,
    report_path: Path | None = None,
) -> dict[str, Any]:
    """NeuralFalcon pydub split_on_silence engine (snappy 100ms min silence, -45 dBFS + dBFS-16 auto fallback)."""
    import importlib.util

    pydub_script = Path(__file__).resolve().parent / "remove-silence-pydub.py"
    spec = importlib.util.spec_from_file_location("remove_silence_pydub", str(pydub_script))
    if not spec or not spec.loader:
        raise RuntimeError(f"Cannot load {pydub_script}")
    mod = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(mod)
    rep = mod.remove_silence(
        src_path,
        out_path=out_path,
        keep_silence_sec=keep_silence_sec,
        min_silence_len=min_silence_ms,
        silence_thresh=threshold_db,
        report_path=report_path,
    )
    rep.setdefault("cuts_count", max(0, rep.get("chunks_count", 1) - 1))
    return rep


def trim_silence(
    src_path: Path,
    out_path: Path,
    pace: str = "youtube",
    min_silence: float | None = None,
    target_pause: float | None = None,
    margin_db: float | None = None,
    threshold_db: float | None = None,
    crossfade: float | None = None,
    report_path: Path | None = None,
    engine: str = "librosa",
    keep_silence: float = 0.05,
) -> dict[str, Any]:
    """Smart breath-aware silence trimmer (engine='librosa' or NeuralFalcon engine='pydub')."""
    if engine == "pydub":
        ms_len = int(round(min_silence * 1000)) if min_silence is not None else 100
        thr = float(threshold_db) if threshold_db is not None else -45.0
        ks = float(target_pause) if target_pause is not None else float(keep_silence)
        return trim_silence_pydub(
            src_path, out_path,
            keep_silence_sec=ks, min_silence_ms=ms_len,
            threshold_db=thr, report_path=report_path,
        )

    cfg = dict(PACE_PRESETS.get(pace, PACE_PRESETS["youtube"]))
    if min_silence is not None:
        cfg["min_silence"] = float(min_silence)
    if target_pause is not None:
        cfg["target_pause"] = float(target_pause)
        cfg["long_target_pause"] = max(cfg["long_target_pause"], float(target_pause) * 1.45)
    if margin_db is not None:
        cfg["margin_db"] = float(margin_db)
    if crossfade is not None:
        cfg["crossfade"] = float(crossfade)

    src_path = Path(src_path).resolve()
    out_path = Path(out_path).resolve()
    out_path.parent.mkdir(parents=True, exist_ok=True)

    with tempfile.TemporaryDirectory() as tmp:
        tmp_dir = Path(tmp)
        wav_16k = _extract_analysis_wav(src_path, tmp_dir)
        det = detect_speech_and_silences(
            wav_16k,
            min_silence=cfg["min_silence"],
            margin_db=cfg["margin_db"],
            fixed_threshold_db=threshold_db,
        )
        orig_dur = det["duration"]
        keeps, cuts = plan_keep_segments(orig_dur, det["silences"], cfg)
        _splice_segments_ffmpeg(src_path, keeps, out_path, crossfade=cfg["crossfade"])
        new_dur = ffprobe_duration(out_path)

    removed_sec = max(0.0, round(orig_dur - new_dur, 3))
    report = {
        "source": str(src_path),
        "output": str(out_path),
        "pace": pace,
        "original_duration": round(orig_dur, 3),
        "trimmed_duration": round(new_dur, 3),
        "silence_removed_sec": removed_sec,
        "reduction_pct": round(100.0 * removed_sec / max(orig_dur, 1e-6), 2),
        "threshold_db": det["threshold_db"],
        "cuts_count": len(cuts),
        "segments_kept": keeps,
        "cuts": cuts,
    }
    if report_path:
        rp = Path(report_path).resolve()
        rp.parent.mkdir(parents=True, exist_ok=True)
        rp.write_text(json.dumps(report, indent=2) + "\n", encoding="utf-8")
    return report


def run_loudnorm_2pass(
    in_wav: Path,
    out_wav: Path,
    target_lufs: float = -14.0,
    target_tp: float = -1.0,
    target_lra: float = 7.0,
    pre_filter: str = "",
) -> dict[str, Any]:
    """
    True 2-Pass Linear EBU R128 Broadcast Mastering (zero dynamic pumping!).
    Runs pre_filter + pass 1 measurement -> pass 2 linear loudnorm -> EBU R128 verification.
    """
    in_wav = Path(in_wav).resolve()
    out_wav = Path(out_wav).resolve()
    out_wav.parent.mkdir(parents=True, exist_ok=True)

    with tempfile.TemporaryDirectory() as tmp:
        tdir = Path(tmp)
        if pre_filter:
            shaped = tdir / "shaped.wav"
            subprocess.run(
                [
                    "ffmpeg", "-y", "-loglevel", "error",
                    "-i", str(in_wav), "-vn",
                    "-af", pre_filter,
                    "-ar", "48000", "-ac", "2", "-c:a", "pcm_s24le",
                    str(shaped),
                ],
                check=True,
            )
        else:
            shaped = in_wav

        # Pass 1: measure true integrated LUFS / LRA / TP
        p1 = subprocess.run(
            [
                "ffmpeg", "-y", "-i", str(shaped), "-vn",
                "-af", f"loudnorm=I={target_lufs}:TP={target_tp}:LRA={target_lra}:print_format=json",
                "-f", "null", "-",
            ],
            capture_output=True, text=True, check=True,
        )
        m = re.search(r"\{[^{}]*\"input_i\"[^{}]*\}", p1.stderr, re.S)
        use_linear = False
        st: dict[str, Any] = {}
        if m:
            try:
                st = json.loads(m.group(0))
                if all(st.get(k) not in (None, "-inf", "inf", "nan") for k in ("input_i", "input_lra", "input_tp", "input_thresh", "target_offset")):
                    use_linear = True
            except Exception:
                use_linear = False

        if use_linear:
            ln_af = (
                f"loudnorm=I={target_lufs}:TP={target_tp}:LRA={target_lra}:linear=true:"
                f"measured_I={st['input_i']}:measured_LRA={st['input_lra']}:"
                f"measured_TP={st['input_tp']}:measured_thresh={st['input_thresh']}:"
                f"offset={st['target_offset']}"
            )
        else:
            ln_af = f"loudnorm=I={target_lufs}:TP={target_tp}:LRA={target_lra}"

        same_file = in_wav == out_wav
        dest = out_wav.with_suffix(".ln_tmp.wav") if same_file else out_wav
        subprocess.run(
            [
                "ffmpeg", "-y", "-loglevel", "error",
                "-i", str(shaped), "-vn",
                "-af", ln_af,
                "-ar", "48000", "-ac", "2", "-c:a", "pcm_s24le",
                str(dest),
            ],
            check=True,
        )
        if same_file:
            dest.replace(out_wav)

    # Verify final loudness via ebur128
    aud = subprocess.run(
        ["ffmpeg", "-i", str(out_wav), "-af", "ebur128=peak=true", "-f", "null", "-"],
        capture_output=True, text=True,
    )
    mi = re.findall(r"I:\s*([-\d.]+)\s*LUFS", aud.stderr)
    ml = re.findall(r"LRA:\s*([-\d.]+)\s*LU", aud.stderr)
    mt = re.findall(r"Peak:\s*([-\d.]+)\s*dBFS", aud.stderr)
    return {
        "linear_2pass": use_linear,
        "measured_lufs": float(mi[-1]) if mi else target_lufs,
        "measured_lra": float(ml[-1]) if ml else target_lra,
        "measured_tp_db": float(mt[-1]) if mt else target_tp,
    }


def master_audio(
    src_path: Path,
    out_path: Path,
    preset: str = "narrator",
    target_lufs: float | None = None,
    match_profile: Path | None = None,
    target_tp: float = -1.0,
) -> dict[str, Any]:
    """Broadcast-grade warm vocal mastering -> 48kHz stereo 24-bit WAV with true 2-pass EBU R128."""
    src_path = Path(src_path).resolve()
    out_path = Path(out_path).resolve()
    out_path.parent.mkdir(parents=True, exist_ok=True)

    chain, def_lufs, def_lra = MASTER_TONE_CHAINS.get(preset, MASTER_TONE_CHAINS["narrator"])
    lufs = float(target_lufs) if target_lufs is not None else def_lufs

    matched_name = None
    if match_profile and Path(match_profile).is_file():
        prof = json.loads(Path(match_profile).read_text(encoding="utf-8"))
        eq_f = prof.get("voice_dna", {}).get("ffmpeg_eq_filter") or prof.get("ffmpeg_eq_filter")
        if eq_f:
            chain = f"{chain},{eq_f}" if chain else eq_f
            matched_name = prof.get("profile_name", Path(match_profile).stem)
        if target_lufs is None and prof.get("mix_dna", {}).get("target_lufs"):
            lufs = float(prof["mix_dna"]["target_lufs"])

    ln_stats = run_loudnorm_2pass(src_path, out_path, target_lufs=lufs, target_tp=target_tp, target_lra=def_lra, pre_filter=chain)
    dur = ffprobe_duration(out_path)
    return {
        "output": str(out_path),
        "preset": preset,
        "matched_profile": matched_name,
        "duration": round(dur, 3),
        **ln_stats,
    }


def audit_audio(src_path: Path, max_analyze_sec: float = 180.0) -> dict[str, Any]:
    """
    Anti-Boring Prosody & Human Expressiveness Auditor.
    Scores 0-100 across pitch inflection, energy dynamics, cadence variety,
    and dead-air tightness, and flags exact monotone/boring windows.
    """
    import librosa
    import numpy as np

    src_path = Path(src_path).resolve()
    with tempfile.TemporaryDirectory() as tmp:
        tmp_dir = Path(tmp)
        wav_16k = _extract_analysis_wav(src_path, tmp_dir)
        dur = ffprobe_duration(wav_16k)
        det = detect_speech_and_silences(wav_16k, min_silence=0.35, margin_db=28.0)

        sr = 16000
        if dur <= max_analyze_sec:
            y, _ = librosa.load(str(wav_16k), sr=sr, mono=True)
        else:
            segs = []
            for offset in (0.0, max(0.0, dur * 0.45 - 30.0), max(0.0, dur - 60.0)):
                chunk, _ = librosa.load(str(wav_16k), sr=sr, mono=True, offset=offset, duration=60.0)
                segs.append(chunk)
            y = np.concatenate(segs)

    if len(y) < sr * 0.4:
        return {
            "file": str(src_path),
            "duration": round(dur, 3),
            "expression_score": 0,
            "verdict": "TOO_SHORT",
            "issues": ["AUDIO_TOO_SHORT"],
            "recommendations": ["Audio is under 0.4 seconds."],
        }

    hop = 256  # 16ms
    frame_dt = hop / float(sr)
    rms = librosa.feature.rms(y=y, frame_length=1024, hop_length=hop)[0]
    rms_db = 20.0 * np.log10(np.maximum(rms, 1e-7))
    ref_db = float(np.percentile(rms_db, 85))
    active_mask = rms_db > (ref_db - 24.0)
    active_db = rms_db[active_mask] if np.any(active_mask) else rms_db

    # 1. Energy Dynamics
    energy_std_db = float(np.std(active_db)) if len(active_db) > 5 else 0.0
    win_frames = max(10, int(round(1.2 / frame_dt)))
    phrase_means = []
    for i in range(0, len(rms_db) - win_frames + 1, max(1, win_frames // 2)):
        w_mask = active_mask[i : i + win_frames]
        if np.mean(w_mask) > 0.35:
            phrase_means.append(float(np.mean(rms_db[i : i + win_frames][w_mask])))
    phrase_contrast_db = float(np.std(phrase_means)) if len(phrase_means) >= 2 else energy_std_db * 0.55

    # 2. Pitch Inflection
    try:
        f0, voiced_flag, voiced_prob = librosa.pyin(
            y, fmin=65.0, fmax=420.0, sr=sr, frame_length=1024, hop_length=hop,
        )
        valid_f0 = f0[np.isfinite(f0) & (f0 > 60.0) & (voiced_prob > 0.35)]
    except Exception:
        f0 = np.full(len(rms), np.nan)
        valid_f0 = np.array([])

    if len(valid_f0) >= 8:
        med_f0 = float(np.median(valid_f0))
        semis = 12.0 * np.log2(valid_f0 / max(med_f0, 1.0))
        p05, p95 = np.percentile(semis, [5, 95])
        semis_clean = semis[(semis >= p05) & (semis <= p95)]
        pitch_std_semi = float(np.std(semis_clean)) if len(semis_clean) > 4 else float(np.std(semis))
        pitch_range_semi = float(np.percentile(semis, 90) - np.percentile(semis, 10))
    else:
        pitch_std_semi = 0.0
        pitch_range_semi = 0.0

    # 3. Cadence / Speaking Rhythm Variety
    onset_env = librosa.onset.onset_strength(y=y, sr=sr, hop_length=hop)
    onsets = librosa.onset.onset_detect(onset_envelope=onset_env, sr=sr, hop_length=hop, units="time")
    cadence_rates = []
    if dur >= 3.0 and len(onsets) >= 4:
        step = 1.5
        t = 0.0
        while t + 2.0 <= min(dur, len(y) / sr):
            cnt = int(np.sum((onsets >= t) & (onsets < t + 2.0)))
            if cnt >= 2:
                cadence_rates.append(cnt / 2.0)
            t += step
    if len(cadence_rates) >= 2 and np.mean(cadence_rates) > 0:
        cadence_cv = float(np.std(cadence_rates) / np.mean(cadence_rates))
    else:
        cadence_cv = 0.22

    # 4. Dead-Air & Long Silence Metrics
    mid_silences = [s for s in det["silences"] if s["edge"] == "mid"]
    max_mid_sil = max((s["duration"] for s in mid_silences), default=0.0)
    long_sil_count = sum(1 for s in mid_silences if s["duration"] >= 0.65)
    dead_air_pct = float(det["dead_air_pct"])

    # 5. Monotone Window Detector
    monotone_windows = []
    if len(y) / sr >= 4.5 and len(valid_f0) >= 12:
        med_f0 = float(np.median(valid_f0))
        w_n = int(round(4.0 / frame_dt))
        st_n = int(round(2.0 / frame_dt))
        for start_i in range(0, max(1, len(rms_db) - w_n), st_n):
            end_i = min(len(rms_db), start_i + w_n)
            seg_f0 = f0[start_i:end_i] if len(f0) >= end_i else np.array([])
            seg_f0 = seg_f0[np.isfinite(seg_f0) & (seg_f0 > 60.0)]
            seg_active = rms_db[start_i:end_i][active_mask[start_i:end_i]]
            if len(seg_f0) < 8 or len(seg_active) < 10:
                continue
            seg_semi_std = float(np.std(12.0 * np.log2(seg_f0 / max(med_f0, 1.0))))
            seg_db_std = float(np.std(seg_active))
            if seg_semi_std < 1.35 and seg_db_std < 3.0:
                t0 = round(start_i * frame_dt, 2)
                t1 = round(end_i * frame_dt, 2)
                if monotone_windows and t0 <= monotone_windows[-1]["end"] + 0.5:
                    monotone_windows[-1]["end"] = t1
                else:
                    monotone_windows.append({
                        "start": t0,
                        "end": t1,
                        "pitch_std_semi": round(seg_semi_std, 2),
                        "energy_std_db": round(seg_db_std, 2),
                    })

    pitch_score = min(38.0, max(0.0, (pitch_std_semi / 3.2) * 34.0 + min(4.0, pitch_range_semi * 0.55)))
    dyn_score = min(28.0, max(0.0, (energy_std_db / 5.8) * 18.0 + (phrase_contrast_db / 2.6) * 10.0))
    cadence_score = min(18.0, max(0.0, (cadence_cv / 0.30) * 18.0))
    tight_score = 16.0
    if dead_air_pct > 18.0:
        tight_score -= min(10.0, (dead_air_pct - 18.0) * 0.5)
    if max_mid_sil > 0.70:
        tight_score -= min(6.0, (max_mid_sil - 0.70) * 5.0)
    tight_score = max(0.0, tight_score)

    mono_penalty = min(14.0, len(monotone_windows) * 4.5)
    score = int(round(max(0.0, min(100.0, pitch_score + dyn_score + cadence_score + tight_score - mono_penalty))))

    issues = []
    recs = []
    if pitch_std_semi < 1.65:
        issues.append("LOW_PITCH_VARIETY")
        recs.append("Delivery sounds pitch-flat. Split script into emotional beats ([curious], [excited], [amazed], [confident]) and add rhetorical questions or punchy short sentences.")
    if energy_std_db < 3.6:
        issues.append("FLAT_ENERGY_DYNAMICS")
        recs.append("Vocal loudness feels uniform. Alternate intimate beats (volume 0.94, calm/mysterious) with high-impact reveals (volume 1.12, excited/determined).")
    if cadence_cv < 0.14 and dur >= 4.0:
        issues.append("METRONOME_CADENCE")
        recs.append("Speaking speed feels steady/robotic. Vary beat speed between 0.90 (dramatic punchlines) and 1.09 (momentum hooks/lists).")
    if max_mid_sil >= 0.70 or dead_air_pct > 20.0:
        issues.append("EXCESSIVE_DEAD_AIR")
        recs.append(f"Detected awkward pauses (max {max_mid_sil:.2f}s, {dead_air_pct:.1f}% dead air). Run `voice-polish.py trim --pace reel` or `--pace youtube`.")
    if monotone_windows:
        issues.append("MONOTONE_STREAK")
        recs.append(f"Found {len(monotone_windows)} flat monotone streak(s). Re-direct those beats with stronger emotion contrast.")

    if score >= 72:
        verdict = "HUMAN_EXPRESSIVE"
    elif score >= 58:
        verdict = "GOOD_NATURAL"
    elif score >= 45:
        verdict = "MODERATE_FLAT"
    else:
        verdict = "BORING_MONOTONE"

    return {
        "file": str(src_path),
        "duration": round(dur, 3),
        "expression_score": score,
        "verdict": verdict,
        "metrics": {
            "pitch_std_semitones": round(pitch_std_semi, 2),
            "pitch_range_semitones": round(pitch_range_semi, 2),
            "energy_std_db": round(energy_std_db, 2),
            "phrase_contrast_db": round(phrase_contrast_db, 2),
            "cadence_cv": round(cadence_cv, 3),
            "dead_air_pct": round(dead_air_pct, 2),
            "max_mid_silence_sec": round(max_mid_sil, 3),
            "long_silences_count": long_sil_count,
        },
        "subscores": {
            "pitch_38": round(pitch_score, 1),
            "dynamics_28": round(dyn_score, 1),
            "cadence_18": round(cadence_score, 1),
            "tightness_16": round(tight_score, 1),
            "monotone_penalty": round(mono_penalty, 1),
        },
        "monotone_windows": monotone_windows,
        "issues": issues,
        "recommendations": recs or ["Voice sounds lively, human, and well-paced."],
    }


def polish_voice(
    src_path: Path,
    out_path: Path,
    pace: str = "youtube",
    master_preset: str = "narrator",
    trim: bool = True,
    min_silence: float | None = None,
    target_pause: float | None = None,
    clean: bool = False,
    mic: str = "usb-mic",
    tame_breaths: bool = True,
    cut_fillers: bool = False,
    cut_stutters: bool = False,
    whisper_model: str = "base",
    match_profile: Path | None = None,
    target_lufs: float | None = None,
    trim_engine: str = "librosa",
    keep_silence: float = 0.05,
    report_path: Path | None = None,
) -> dict[str, Any]:
    """Full end-to-end polish: optional clean -> optional surgery/trim -> true 2-pass studio master -> audit."""
    src_path = Path(src_path).resolve()
    out_path = Path(out_path).resolve()
    out_path.parent.mkdir(parents=True, exist_ok=True)

    with tempfile.TemporaryDirectory() as tmp:
        tmp_dir = Path(tmp)
        clean_report = None
        surgery_report = None
        trim_report = None
        stage_in = src_path

        if clean:
            cleaned = tmp_dir / "cleaned.wav"
            clean_report = clean_raw_voice(stage_in, cleaned, mic=mic, tame_breaths=tame_breaths)
            stage_in = cleaned

        if cut_fillers or cut_stutters:
            surg = tmp_dir / "surgery.wav"
            surgery_report = voice_surgery(
                stage_in, surg, pace=pace,
                cut_fillers=cut_fillers, cut_stutters=cut_stutters,
                trim_pauses=trim, whisper_model=whisper_model,
                words_out=out_path.with_suffix(".words.json"),
            )
            stage_in = surg
        elif trim:
            trimmed = tmp_dir / "trimmed.wav"
            trim_report = trim_silence(
                stage_in, trimmed, pace=pace,
                min_silence=min_silence, target_pause=target_pause,
                engine=trim_engine, keep_silence=keep_silence,
            )
            stage_in = trimmed

        master_report = master_audio(
            stage_in, out_path, preset=master_preset,
            target_lufs=target_lufs, match_profile=match_profile,
        )
        audit_report = audit_audio(out_path)

    full_report = {
        "source": str(src_path),
        "output": str(out_path),
        "clean": clean_report,
        "surgery": surgery_report,
        "trim": trim_report,
        "master": master_report,
        "audit": audit_report,
    }
    if report_path:
        rp = Path(report_path).resolve()
        rp.parent.mkdir(parents=True, exist_ok=True)
        rp.write_text(json.dumps(full_report, indent=2) + "\n", encoding="utf-8")
    return full_report


def main() -> None:
    ap = argparse.ArgumentParser(description="Studio voice cleanup, filler surgery, silence trimmer, anti-boring auditor, and 2-pass broadcast masterer.")
    sub = ap.add_subparsers(dest="cmd", required=True)

    p_cln = sub.add_parser("clean", help="Raw recorded voice cleanup: de-click, adaptive de-noise, de-reverb, de-ess, breath taming.")
    p_cln.add_argument("input", help="Input raw audio or video file")
    p_cln.add_argument("--out", required=True, help="Output cleaned WAV path")
    p_cln.add_argument("--mic", choices=list(MIC_CLEAN_PRESETS), default="usb-mic", help="Recording source preset")
    p_cln.add_argument("--denoise-nr", type=float, default=None, help="Override FFT noise reduction dB (0-20)")
    p_cln.add_argument("--deess", type=float, default=None, help="Override de-esser intensity (0.0-1.0)")
    p_cln.add_argument("--no-dereverb", action="store_true", help="Disable room tail downward expansion")
    p_cln.add_argument("--no-breath-tame", action="store_true", help="Disable smooth inhale taming")
    p_cln.add_argument("--breath-duck-db", type=float, default=None, help="Override breath attenuation dB (default -10)")
    p_cln.add_argument("--report", default=None, help="Write JSON cleanup report")

    p_srg = sub.add_parser("surgery", help="Word-level filler ('um'/'uh') & stutter ('the the') excision + silence tighten + remapped words.json.")
    p_srg.add_argument("input", help="Input audio or video file")
    p_srg.add_argument("--out", required=True, help="Output edited WAV path")
    p_srg.add_argument("--pace", choices=list(PACE_PRESETS), default="youtube")
    p_srg.add_argument("--no-fillers", action="store_true", help="Do not auto-cut um/uh fillers")
    p_srg.add_argument("--no-stutters", action="store_true", help="Do not auto-cut consecutive word repeats")
    p_srg.add_argument("--cut-discourse", action="store_true", help="Also cut isolated discourse crutches (like/basically/matlab)")
    p_srg.add_argument("--no-trim", action="store_true", help="Keep original silence lengths")
    p_srg.add_argument("--drop", default="", help="Manual drop ranges '12.1-14.0,33.5-35.0'")
    p_srg.add_argument("--transcript", default=None, help="Existing word-timestamp transcript JSON (skips Whisper)")
    p_srg.add_argument("--whisper-model", default="base", help="faster-whisper model size (tiny/base/small)")
    p_srg.add_argument("--lang", default=None, help="Optional language hint (en/hi)")
    p_srg.add_argument("--words-out", default=None, help="Output remapped words.json path")
    p_srg.add_argument("--report", default=None, help="Write surgery JSON report")

    p_trim = sub.add_parser("trim", help="Remove awkward silences while preserving natural human breaths.")
    p_trim.add_argument("input", help="Input audio or video file")
    p_trim.add_argument("--out", required=True, help="Output WAV path")
    p_trim.add_argument("--engine", choices=["librosa", "pydub"], default="librosa", help="Silence engine: 'librosa' (adaptive crossfade) or 'pydub' (NeuralFalcon split_on_silence)")
    p_trim.add_argument("--keep-silence", type=float, default=0.05, help="For --engine pydub: keep silence up to N seconds per chunk edge (default 0.05s)")
    p_trim.add_argument("--pace", choices=list(PACE_PRESETS), default="youtube")
    p_trim.add_argument("--min-silence", type=float, default=None)
    p_trim.add_argument("--target-pause", type=float, default=None)
    p_trim.add_argument("--margin-db", type=float, default=None)
    p_trim.add_argument("--threshold-db", type=float, default=None)
    p_trim.add_argument("--crossfade", type=float, default=None)
    p_trim.add_argument("--report", default=None)

    p_aud = sub.add_parser("audit", help="Score vocal expressiveness (0-100) and detect flat/boring stretches.")
    p_aud.add_argument("input", help="Input audio or video file")
    p_aud.add_argument("--json-out", default=None)

    p_mas = sub.add_parser("master", help="True 2-pass broadcast vocal mastering (-14 LUFS, studio EQ, de-ess, creator EQ match).")
    p_mas.add_argument("input", help="Input audio or video file")
    p_mas.add_argument("--out", required=True, help="Output mastered WAV path")
    p_mas.add_argument("--preset", choices=list(MASTER_TONE_CHAINS), default="narrator")
    p_mas.add_argument("--target-lufs", type=float, default=None)
    p_mas.add_argument("--match-profile", default=None, help="Optional Creator Audio DNA JSON profile to match EQ & loudness")

    p_pol = sub.add_parser("polish", help="All-in-one studio polish: clean + surgery/trim + true 2-pass master + audit.")
    p_pol.add_argument("input", help="Input audio or video file")
    p_pol.add_argument("--out", required=True, help="Output polished WAV path")
    p_pol.add_argument("--clean", action="store_true", help="Enable raw mic cleanup (de-click/de-noise/de-reverb/breath-tame)")
    p_pol.add_argument("--mic", choices=list(MIC_CLEAN_PRESETS), default="usb-mic")
    p_pol.add_argument("--no-breath-tame", action="store_true")
    p_pol.add_argument("--cut-fillers", action="store_true", help="Enable Whisper word-level filler & stutter excision")
    p_pol.add_argument("--whisper-model", default="base")
    p_pol.add_argument("--pace", choices=list(PACE_PRESETS), default="youtube")
    p_pol.add_argument("--preset", choices=list(MASTER_TONE_CHAINS), default="narrator")
    p_pol.add_argument("--match-profile", default=None, help="Optional Creator Audio DNA JSON profile")
    p_pol.add_argument("--target-lufs", type=float, default=None)
    p_pol.add_argument("--no-trim", action="store_true", help="Skip silence trimming")
    p_pol.add_argument("--trim-engine", choices=["librosa", "pydub"], default="librosa", help="Silence removal engine (librosa or NeuralFalcon pydub)")
    p_pol.add_argument("--keep-silence", type=float, default=0.05, help="For --trim-engine pydub: keep silence seconds per chunk edge (default 0.05)")
    p_pol.add_argument("--min-silence", type=float, default=None)
    p_pol.add_argument("--target-pause", type=float, default=None)
    p_pol.add_argument("--report", default=None)

    args = ap.parse_args()

    if args.cmd == "clean":
        rep = clean_raw_voice(
            Path(args.input), Path(args.out),
            mic=args.mic, denoise_nr=args.denoise_nr, deess=args.deess,
            tame_breaths=not args.no_breath_tame, breath_duck_db=args.breath_duck_db,
            dereverb=not args.no_dereverb,
            report_path=Path(args.report) if args.report else None,
        )
        print(
            f"[voice-polish clean] ({rep['mic_preset']}) SNR {rep['levels_before']['snr_db']}dB -> "
            f"{rep['levels_after']['snr_db']}dB (+{rep['snr_gain_db']}dB) | "
            f"breaths tamed={rep['breath_taming']['breaths_tamed']} -> {rep['output']}"
        )
    elif args.cmd == "surgery":
        rep = voice_surgery(
            Path(args.input), Path(args.out), pace=args.pace,
            cut_fillers=not args.no_fillers, cut_stutters=not args.no_stutters,
            cut_discourse=args.cut_discourse, trim_pauses=not args.no_trim,
            drop_ranges=args.drop,
            transcript_in=Path(args.transcript) if args.transcript else None,
            whisper_model=args.whisper_model, language=args.lang,
            words_out=Path(args.words_out) if args.words_out else None,
            report_path=Path(args.report) if args.report else None,
        )
        print(
            f"[voice-polish surgery] {rep['original_duration']}s -> {rep['edited_duration']}s "
            f"(-{rep['removed_sec']}s / {rep['reduction_pct']}%) | fillers={rep['fillers_removed']} "
            f"stutters={rep['stutters_removed']} cuts={rep['total_cuts']} -> {rep['output']}"
        )
        print(f"  Remapped words ({rep['words_count']}) -> {rep['words_json']}")
    elif args.cmd == "trim":
        rep = trim_silence(
            Path(args.input), Path(args.out),
            pace=args.pace, min_silence=args.min_silence,
            target_pause=args.target_pause, margin_db=args.margin_db,
            threshold_db=args.threshold_db, crossfade=args.crossfade,
            report_path=Path(args.report) if args.report else None,
            engine=args.engine, keep_silence=args.keep_silence,
        )
        print(
            f"[voice-polish trim:{args.engine}] {rep['original_duration']}s -> {rep['trimmed_duration']}s "
            f"(removed {rep['silence_removed_sec']}s / {rep['reduction_pct']}% across {rep['cuts_count']} cut(s)) -> {rep['output']}"
        )
    elif args.cmd == "audit":
        rep = audit_audio(Path(args.input))
        if args.json_out:
            Path(args.json_out).write_text(json.dumps(rep, indent=2) + "\n", encoding="utf-8")
        m = rep.get("metrics", {})
        print(
            f"[voice-polish audit] Score: {rep['expression_score']}/100 ({rep['verdict']}) | "
            f"pitch_std={m.get('pitch_std_semitones')}st | energy_std={m.get('energy_std_db')}dB | "
            f"cadence_cv={m.get('cadence_cv')} | dead_air={m.get('dead_air_pct')}% | max_sil={m.get('max_mid_silence_sec')}s"
        )
        if rep.get("issues"):
            print("  Issues:", ", ".join(rep["issues"]))
        for rec in rep.get("recommendations", []):
            print("  ->", rec)
    elif args.cmd == "master":
        rep = master_audio(
            Path(args.input), Path(args.out), preset=args.preset,
            target_lufs=args.target_lufs,
            match_profile=Path(args.match_profile) if args.match_profile else None,
        )
        mode = "2-pass linear" if rep.get("linear_2pass") else "1-pass"
        mp = f" + match:{rep['matched_profile']}" if rep.get("matched_profile") else ""
        print(
            f"[voice-polish master] ({rep['preset']}{mp}, {mode}) {rep['duration']}s | "
            f"I={rep['measured_lufs']} LUFS | TP={rep['measured_tp_db']} dBFS | LRA={rep['measured_lra']} LU -> {rep['output']}"
        )
    elif args.cmd == "polish":
        rep = polish_voice(
            Path(args.input), Path(args.out),
            pace=args.pace, master_preset=args.preset,
            trim=not args.no_trim,
            min_silence=args.min_silence, target_pause=args.target_pause,
            clean=args.clean, mic=args.mic, tame_breaths=not args.no_breath_tame,
            cut_fillers=args.cut_fillers, cut_stutters=args.cut_fillers,
            whisper_model=args.whisper_model,
            match_profile=Path(args.match_profile) if args.match_profile else None,
            target_lufs=args.target_lufs,
            trim_engine=args.trim_engine,
            keep_silence=args.keep_silence,
            report_path=Path(args.report) if args.report else None,
        )
        if rep.get("clean"):
            c = rep["clean"]
            print(f"[voice-polish] Cleaned ({c['mic_preset']}): SNR +{c['snr_gain_db']}dB, breaths tamed={c['breath_taming']['breaths_tamed']}")
        if rep.get("surgery"):
            s = rep["surgery"]
            print(f"[voice-polish] Surgery: {s['original_duration']}s -> {s['edited_duration']}s (fillers={s['fillers_removed']}, stutters={s['stutters_removed']})")
        elif rep.get("trim"):
            t = rep["trim"]
            print(f"[voice-polish] Trimmed: {t['original_duration']}s -> {t['trimmed_duration']}s (-{t['silence_removed_sec']}s dead air)")
        m = rep["master"]
        a = rep["audit"]
        print(f"[voice-polish] Mastered ({args.preset}) I={m['measured_lufs']} LUFS | TP={m['measured_tp_db']} dBFS -> {rep['output']}")
        print(f"[voice-polish] Expression Score: {a['expression_score']}/100 ({a['verdict']})")
        for rec in a.get("recommendations", []):
            print("  ->", rec)


if __name__ == "__main__":
    main()
