#!/usr/bin/env python3
"""
ref-audio-matcher.py (v1.0) — Universal Creator Voice, EQ, SFX & Mix DNA Extractor + Matcher.

Feed it ANY YouTube/Reel URL or local video/audio file (e.g. HookRex, Vox, Ali Abdaal,
Iman Gadzhi, MagnatesMedia, Johnny Harris, or your own favorite creator) and it extracts
a complete reusable Creator Audio DNA Profile (`me/audio-profiles/<name>.json`):

  - Voice DNA: pitch register (Hz), inflection spread, WPM & dynamic swing, 4-tier pause timing,
    8-band LTAS vocal spectrum fingerprint + ready-to-use FFmpeg parametric EQ match filter!
  - SFX DNA: percussive/sub-impact/transient cue density (cues/min), median SFX gap,
    sub-bass vs crisp UI ratio, recommended sfx-spotter.py style & density!
  - Mix DNA: integrated EBU R128 LUFS, LRA, True Peak, crest factor, estimated BGM floor & duck depth!

Plugs DIRECTLY into:
  - voice-polish.py master/polish --match-profile me/audio-profiles/<name>.json
  - script-voice-builder.py build/retake --match-profile me/audio-profiles/<name>.json
  - sfx-spotter.py --profile me/audio-profiles/<name>.json

Subcommands:
  extract   Analyze URL or local audio/video -> save me/audio-profiles/<name>.json
  compare   Score your rendered audio side-by-side against any saved Creator DNA profile (0-100%)
  list      List all saved Creator Audio DNA profiles in me/audio-profiles/

Usage:
  python3 ref-audio-matcher.py extract "https://youtube.com/watch?v=..." --name hookrex
  python3 ref-audio-matcher.py extract ref_video.mp4 --name vox-style --max-sec 150
  python3 ref-audio-matcher.py compare my_mix.wav --profile me/audio-profiles/hookrex.json
"""
from __future__ import annotations

import argparse
import importlib.util
import json
import math
import re
import shutil
import subprocess
import sys
import tempfile
import time
from pathlib import Path
from typing import Any

import librosa
import numpy as np

SCRIPT_DIR = Path(__file__).resolve().parent
MG_ROOT = SCRIPT_DIR.parents[2]
PROFILES_DIR = (MG_ROOT / "me" / "audio-profiles") if (MG_ROOT / "me" / "audio-profiles").is_dir() else (MG_ROOT / "audio" / "profiles")
VP_SCRIPT = MG_ROOT / "skills" / "voice-polish-silence" / "scripts" / "voice-polish.py"

# 8-band vocal LTAS centers (Hz) and true measured clean-broadcast speech slope (dB relative to 900 Hz)
EQ_BANDS = [110, 220, 440, 900, 1800, 3200, 6000, 10000]
NEUTRAL_SPEECH_SLOPE_DB = {
    110: +12.0,
    220: +11.0,
    440: +6.2,
    900: 0.0,
    1800: -5.0,
    3200: -10.5,
    6000: -16.0,
    10000: -21.0,
}


def _load_vp():
    spec = importlib.util.spec_from_file_location("voice_polish", str(VP_SCRIPT))
    if not spec or not spec.loader:
        sys.exit(f"ref-audio-matcher: cannot load {VP_SCRIPT}")
    mod = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(mod)
    return mod


def _download_url_audio(url: str, tmp_dir: Path) -> tuple[Path, str]:
    ytdlp = shutil.which("yt-dlp") or str(Path.home() / ".local" / "bin" / "yt-dlp")
    out_tpl = str(tmp_dir / "ref_dl.%(ext)s")
    print(f"[ref-audio-matcher] Downloading reference audio via yt-dlp...")
    info_r = subprocess.run(
        [ytdlp, "--no-playlist", "--dump-single-json", "--no-warnings", url],
        capture_output=True, text=True,
    )
    title = url
    if info_r.returncode == 0 and info_r.stdout.strip():
        try:
            title = json.loads(info_r.stdout).get("title") or url
        except Exception:
            pass

    subprocess.run(
        [
            ytdlp, "--no-playlist", "-x", "--audio-format", "wav",
            "--audio-quality", "0", "-o", out_tpl, url,
        ],
        check=True,
    )
    wavs = list(tmp_dir.glob("ref_dl.*"))
    if not wavs:
        sys.exit("ref-audio-matcher: yt-dlp produced no audio file")
    return wavs[0], title


def _measure_ebur128(audio_path: Path) -> dict[str, float]:
    res = subprocess.run(
        ["ffmpeg", "-i", str(audio_path), "-vn", "-af", "ebur128=peak=true", "-f", "null", "-"],
        capture_output=True, text=True,
    )
    mi = re.findall(r"I:\s*([-\d.]+)\s*LUFS", res.stderr)
    ml = re.findall(r"LRA:\s*([-\d.]+)\s*LU", res.stderr)
    mt = re.findall(r"Peak:\s*([-\d.]+)\s*dBFS", res.stderr)
    return {
        "integrated_lufs": float(mi[-1]) if mi else -14.0,
        "lra_lu": float(ml[-1]) if ml else 7.0,
        "true_peak_db": float(mt[-1]) if mt else -1.0,
    }


def compute_ltas_8band(y_24k: np.ndarray, sr: int = 24000) -> dict[int, float]:
    """
    Compute 8-band Long-Term Average Spectrum (relative dB anchored at 900 Hz)
    strictly on active speech frames so pauses/room noise never skew the vocal EQ fingerprint!
    """
    hop = 256
    rms = librosa.feature.rms(y=y_24k, frame_length=1024, hop_length=hop)[0]
    rms_db = 20.0 * np.log10(np.maximum(rms, 1e-7))
    ref = float(np.percentile(rms_db, 85))
    active = rms_db > (ref - 16.0)

    S = np.abs(librosa.stft(y_24k, n_fft=2048, hop_length=hop)) ** 2
    if np.sum(active) >= 8 and S.shape[1] == len(active):
        spec_mean = np.mean(S[:, active], axis=1)
    else:
        spec_mean = np.mean(S, axis=1)
    freqs = librosa.fft_frequencies(sr=sr, n_fft=2048)

    band_db: dict[int, float] = {}
    for fc in EQ_BANDS:
        lo = fc / 1.414
        hi = fc * 1.414
        mask = (freqs >= lo) & (freqs <= hi)
        val = float(np.mean(spec_mean[mask])) if np.any(mask) else 1e-12
        band_db[fc] = 10.0 * math.log10(max(val, 1e-12))

    anchor = band_db[900]
    return {fc: round(band_db[fc] - anchor, 2) for fc in EQ_BANDS}


def build_eq_match_filter(ltas_db: dict[int, float]) -> tuple[str, dict[int, float]]:
    """
    Derive safe, musical FFmpeg parametric EQ delta bands (+-3.8 dB max) comparing the creator's
    measured 8-band speech LTAS against neutral broadcast speech reference.
    """
    deltas: dict[int, float] = {}
    parts: list[str] = []
    for fc in EQ_BANDS:
        if fc == 900:
            deltas[fc] = 0.0
            continue
        raw_delta = float(ltas_db.get(fc, 0.0)) - float(NEUTRAL_SPEECH_SLOPE_DB[fc])
        # Apply conservative 0.42 musical smoothing and clamp to [-3.2, +3.2] dB so EQ always sounds natural!
        gain = round(max(-3.2, min(3.2, raw_delta * 0.42)), 2)
        deltas[fc] = gain
        if abs(gain) >= 0.35:
            parts.append(f"equalizer=f={fc}:t=q:w=1.25:g={gain:+.2f}")
    return ",".join(parts), deltas


def analyze_sfx_and_bgm_dna(y_24k: np.ndarray, sr: int = 24000, pauses: list[dict[str, Any]] | None = None) -> dict[str, Any]:
    """
    Estimate creator SFX density, sub-bass impact ratio, and BGM-to-voice ducking floor
    using HPSS + sub-band impact transients + pause-floor energy analysis.
    """
    dur_s = len(y_24k) / float(sr)
    if dur_s < 2.0:
        return {
            "sfx_cues_per_min": 15.0, "median_gap_s": 2.4, "sub_impact_ratio": 0.25,
            "recommended_style": "hookrex-explainer", "recommended_density": "balanced",
            "bgm_under_voice_db": -20.0, "duck_depth_db": 9.0,
        }

    # 1. Measure active speech RMS vs mid-pause floor RMS -> estimate BGM bed level!
    hop = 240  # 10ms
    rms = librosa.feature.rms(y=y_24k, frame_length=960, hop_length=hop)[0]
    rms_db = 20.0 * np.log10(np.maximum(rms, 1e-7))
    speech_db = float(np.percentile(rms_db, 85))
    pause_floors: list[float] = []
    for p in (pauses or []):
        if p.get("edge") == "mid" and 0.25 <= p.get("duration", 0.0) <= 1.5:
            i0 = int((p["start"] + 0.07) * sr / hop)
            i1 = int((p["end"] - 0.07) * sr / hop)
            if i1 > i0 + 3:
                pause_floors.append(float(np.median(rms_db[i0:i1])))

    if pause_floors:
        bgm_pause_db = float(np.median(pause_floors))
        rel_bgm = bgm_pause_db - speech_db  # typically -26 dB (subtle) .. -12 dB (energetic)
    else:
        bgm_pause_db = float(np.percentile(rms_db, 20))
        rel_bgm = bgm_pause_db - speech_db

    # Map measured pause-floor ratio cleanly to practical sfx-spotter music_db & duck_depth_db
    has_music = rel_bgm > -36.0
    if not has_music:
        bgm_under_voice = -24.0
        duck_depth = 10.0
    else:
        bgm_under_voice = round(max(-24.5, min(-15.5, rel_bgm - 2.0)), 1)
        duck_depth = round(max(6.5, min(11.5, abs(bgm_under_voice) * 0.45)), 1)

    # 2. Sub-bass impact detector (< 115 Hz sharp energy jumps — catches sub-drops & cinema hits!)
    S = np.abs(librosa.stft(y_24k, n_fft=2048, hop_length=hop))
    freqs = librosa.fft_frequencies(sr=sr, n_fft=2048)
    sub_e = np.mean(S[(freqs >= 28) & (freqs <= 115), :], axis=0)
    sub_db = 20.0 * np.log10(np.maximum(sub_e, 1e-7))
    sub_med = float(np.median(sub_db))
    sub_diff = np.diff(sub_db, prepend=sub_db[0])
    sub_hits_idx = np.where((sub_db > sub_med + 10.5) & (sub_diff > 4.0))[0]
    sub_times: list[float] = []
    for idx in sub_hits_idx:
        t = idx * (hop / float(sr))
        if not sub_times or t - sub_times[-1] >= 1.2:
            sub_times.append(t)

    # 3. High-frequency percussive UI/whoosh transient detector (> 4.5 kHz sharp spikes)
    _, y_perc = librosa.effects.hpss(y_24k, margin=2.5)
    Sp = np.abs(librosa.stft(y_perc, n_fft=1024, hop_length=hop))
    pfreqs = librosa.fft_frequencies(sr=sr, n_fft=1024)
    hi_e = np.mean(Sp[pfreqs >= 4500, :], axis=0)
    hi_db = 20.0 * np.log10(np.maximum(hi_e, 1e-7))
    hi_thr = float(np.percentile(hi_db, 93)) + 3.5
    hi_idx = np.where(hi_db > hi_thr)[0]
    hi_times: list[float] = []
    for idx in hi_idx:
        t = idx * (hop / float(sr))
        if not hi_times or t - hi_times[-1] >= 0.85:
            hi_times.append(t)

    # Combine unique SFX hit timestamps (merge hits within 0.5s)
    all_hits = sorted(sub_times + hi_times)
    merged_hits: list[float] = []
    for t in all_hits:
        if not merged_hits or t - merged_hits[-1] >= 0.65:
            merged_hits.append(t)

    cues_per_min = round(len(merged_hits) / max(dur_s / 60.0, 1e-4), 1)
    gaps = [merged_hits[i + 1] - merged_hits[i] for i in range(len(merged_hits) - 1)]
    med_gap = round(float(np.median(gaps)), 2) if gaps else 2.5
    med_gap = max(1.1, min(4.5, med_gap))
    sub_ratio = round(len(sub_times) / max(1, len(merged_hits)), 2)

    if cues_per_min >= 30:
        rec_density = "viral"
        rec_style = "viral-reel"
    elif sub_ratio >= 0.42:
        rec_density = "cinematic"
        rec_style = "suspense-noir"
    elif cues_per_min <= 14:
        rec_density = "subtle"
        rec_style = "vox-doc"
    else:
        rec_density = "balanced"
        rec_style = "hookrex-explainer"

    return {
        "sfx_cues_per_min": cues_per_min,
        "median_gap_s": med_gap,
        "sub_hits_detected": len(sub_times),
        "hi_transients_detected": len(hi_times),
        "sub_impact_ratio": sub_ratio,
        "has_bgm_detected": has_music,
        "estimated_bgm_rel_db": round(rel_bgm, 1),
        "bgm_under_voice_db": bgm_under_voice,
        "duck_depth_db": duck_depth,
        "recommended_style": rec_style,
        "recommended_density": rec_density,
    }


def extract_creator_profile(
    source: str,
    name: str,
    max_sec: float = 150.0,
    use_whisper: bool = True,
    whisper_model: str = "base",
    out_path: Path | None = None,
) -> dict[str, Any]:
    vp = _load_vp()
    is_url = source.startswith(("http://", "https://"))

    with tempfile.TemporaryDirectory() as tmp:
        tdir = Path(tmp)
        if is_url:
            src_wav, title = _download_url_audio(source, tdir)
        else:
            src_wav = Path(source).resolve()
            if not src_wav.is_file():
                sys.exit(f"ref-audio-matcher: file not found: {src_wav}")
            title = src_wav.stem

        full_dur = vp.ffprobe_duration(src_wav)
        # Extract up to max_sec representative audio slice at 24kHz mono for fast, accurate analysis
        an_24k = tdir / "sample_24k.wav"
        subprocess.run(
            [
                "ffmpeg", "-y", "-loglevel", "error",
                "-i", str(src_wav), "-t", f"{min(full_dur, max_sec):.2f}",
                "-vn", "-ar", "24000", "-ac", "1", "-c:a", "pcm_s16le",
                str(an_24k),
            ],
            check=True,
        )
        an_16k = vp._extract_analysis_wav(an_24k, tdir)

        print(f"[ref-audio-matcher] Analyzing '{title}' ({min(full_dur, max_sec):.1f}s of {full_dur:.1f}s)...")
        y_24k, _ = librosa.load(str(an_24k), sr=24000, mono=True)
        y_16k, _ = librosa.load(str(an_16k), sr=16000, mono=True)

        # 1. Expressiveness & Silence DNA
        aud = vp.audit_audio(an_24k, max_analyze_sec=max_sec)
        sil_det = vp.detect_speech_and_silences(an_16k, min_silence=0.14, margin_db=28.0)
        mid_pauses = sorted(s["duration"] * 1000.0 for s in sil_det["silences"] if s["edge"] == "mid")
        dur_an = len(y_16k) / 16000.0
        pauses_per_min = round(len(mid_pauses) / max(dur_an / 60.0, 1e-4), 1)
        if len(mid_pauses) >= 6:
            p_breath = int(round(np.percentile(mid_pauses, 25)))
            p_pivot = int(round(np.percentile(mid_pauses, 55)))
            p_stop = int(round(np.percentile(mid_pauses, 82)))
            p_chapter = int(round(np.percentile(mid_pauses, 96)))
        else:
            p_breath, p_pivot, p_stop, p_chapter = 150, 300, 500, 880

        # 2. Pitch register & Spectral Warmth
        f0, _, vp_prob = librosa.pyin(y_16k, fmin=65.0, fmax=400.0, sr=16000, hop_length=256)
        vf0 = f0[np.isfinite(f0) & (f0 > 65.0) & (vp_prob > 0.35)]
        pitch_med = round(float(np.median(vf0)), 1) if len(vf0) else 155.0
        pitch_p10 = round(float(np.percentile(vf0, 10)), 1) if len(vf0) else 120.0
        pitch_p90 = round(float(np.percentile(vf0, 90)), 1) if len(vf0) else 200.0

        rms16 = librosa.feature.rms(y=y_16k)[0]
        act16 = rms16 > np.percentile(rms16, 60)
        cent_hz = round(float(np.mean(librosa.feature.spectral_centroid(y=y_16k, sr=16000)[0][act16])), 0)

        # 3. 8-Band LTAS EQ Fingerprint + Match Filter
        ltas_8 = compute_ltas_8band(y_24k, sr=24000)
        eq_filter, eq_deltas = build_eq_match_filter(ltas_8)

        # 4. Loudness & Dynamics (EBU R128 + Crest Factor)
        ebu = _measure_ebur128(an_24k)
        pk_db = 20.0 * math.log10(max(float(np.max(np.abs(y_24k))), 1e-6))
        rms_all_db = 20.0 * math.log10(max(float(np.sqrt(np.mean(y_24k * y_24k))), 1e-6))
        crest_db = round(pk_db - rms_all_db, 2)

        # 5. WPM, Dynamic Speed Swing, AND True BGM-Immune Pause Tiers via faster-whisper!
        avg_wpm = None
        wpm_range = None
        detected_lang = "unknown"
        whisper_pause_spans: list[dict[str, Any]] = []
        if use_whisper:
            tr = vp.transcribe_words_fast(an_16k, model_size=whisper_model)
            detected_lang = tr.get("language", "unknown")
            words = tr.get("words", [])
            if len(words) >= 10:
                avg_wpm = round(len(words) / max(dur_an / 60.0, 1e-4), 1)
                win_wpms = []
                t_c = 0.0
                while t_c + 15.0 <= dur_an:
                    cnt = sum(1 for w in words if t_c <= w["start"] < t_c + 15.0)
                    if cnt >= 15:
                        win_wpms.append(round(cnt * 4.0, 1))
                    t_c += 10.0
                if win_wpms:
                    wpm_range = [round(min(win_wpms), 1), round(max(win_wpms), 1)]

                # Compute true inter-word speech pauses (immune to continuous BGM under speech!)
                w_pauses_ms = []
                for wi in range(1, len(words)):
                    gap_s = float(words[wi]["start"]) - float(words[wi - 1]["end"])
                    if 0.13 <= gap_s <= 2.5:
                        w_pauses_ms.append(gap_s * 1000.0)
                        whisper_pause_spans.append({
                            "start": float(words[wi - 1]["end"]),
                            "end": float(words[wi]["start"]),
                            "duration": gap_s,
                            "edge": "mid",
                        })
                if len(w_pauses_ms) >= 6:
                    pauses_per_min = round(len(w_pauses_ms) / max(dur_an / 60.0, 1e-4), 1)
                    p_breath = int(round(np.percentile(w_pauses_ms, 28)))
                    p_pivot = int(round(np.percentile(w_pauses_ms, 58)))
                    p_stop = int(round(np.percentile(w_pauses_ms, 84)))
                    p_chapter = int(round(np.percentile(w_pauses_ms, 96)))

        # 6. SFX & BGM DNA (prefer true Whisper inter-word pause windows when BGM is present!)
        sfx_bgm = analyze_sfx_and_bgm_dna(
            y_24k, sr=24000,
            pauses=whisper_pause_spans if len(whisper_pause_spans) >= 4 else sil_det["silences"],
        )

    # Smart broadcast target LUFS (YouTube sometimes stores quiet streams at -22 LUFS; clamp to broadcast standard!)
    target_lufs_out = -14.0 if ebu["integrated_lufs"] < -18.0 else round(max(-15.5, min(-13.0, ebu["integrated_lufs"])), 1)

    profile = {
        "version": "1.0",
        "profile_name": name,
        "source": source,
        "title": title,
        "extracted_at": time.strftime("%Y-%m-%dT%H:%M:%S"),
        "analyzed_sec": round(dur_an, 2),
        "full_duration_sec": round(full_dur, 2),
        "language": detected_lang,
        "voice_dna": {
            "pitch_median_hz": pitch_med,
            "pitch_range_hz": [pitch_p10, pitch_p90],
            "pitch_std_semitones": aud["metrics"]["pitch_std_semitones"],
            "energy_std_db": aud["metrics"]["energy_std_db"],
            "expression_score": aud["expression_score"],
            "avg_wpm": avg_wpm,
            "wpm_dynamic_range": wpm_range,
            "pauses_per_min": pauses_per_min,
            "pause_tiers_ms": {
                "breath": max(100, min(220, p_breath)),
                "pivot": max(230, min(420, p_pivot)),
                "stop": max(430, min(680, p_stop)),
                "chapter": max(720, min(1200, p_chapter)),
            },
            "spectral_centroid_hz": cent_hz,
            "ltas_8band_db": {str(k): v for k, v in ltas_8.items()},
            "eq_match_deltas_db": {str(k): v for k, v in eq_deltas.items()},
            "ffmpeg_eq_filter": eq_filter,
        },
        "sfx_dna": {
            "sfx_cues_per_min": sfx_bgm["sfx_cues_per_min"],
            "median_gap_s": sfx_bgm["median_gap_s"],
            "sub_impact_ratio": sfx_bgm["sub_impact_ratio"],
            "recommended_style": sfx_bgm["recommended_style"],
            "recommended_density": sfx_bgm["recommended_density"],
        },
        "mix_dna": {
            "target_lufs": target_lufs_out,
            "measured_lufs": ebu["integrated_lufs"],
            "lra_lu": ebu["lra_lu"],
            "true_peak_db": ebu["true_peak_db"],
            "crest_factor_db": crest_db,
            "has_bgm_detected": sfx_bgm["has_bgm_detected"],
            "bgm_under_voice_db": sfx_bgm["bgm_under_voice_db"],
            "duck_depth_db": sfx_bgm["duck_depth_db"],
        },
    }

    PROFILES_DIR.mkdir(parents=True, exist_ok=True)
    save_path = Path(out_path).resolve() if out_path else (PROFILES_DIR / f"{re.sub(r'[^a-zA-Z0-9_-]+', '-', name.lower())}.json")
    save_path.parent.mkdir(parents=True, exist_ok=True)
    save_path.write_text(json.dumps(profile, indent=2, ensure_ascii=False) + "\n", encoding="utf-8")

    vd = profile["voice_dna"]
    sd = profile["sfx_dna"]
    md = profile["mix_dna"]
    print(f"\n=== Creator Audio DNA Extracted: {name} ===")
    print(f"  Profile Saved:   {save_path}")
    print(f"  Voice Pitch:     {vd['pitch_median_hz']} Hz (range {vd['pitch_range_hz'][0]}-{vd['pitch_range_hz'][1]} Hz, std={vd['pitch_std_semitones']}st)")
    print(f"  Expression:      {vd['expression_score']}/100 | Warmth Centroid: {vd['spectral_centroid_hz']:.0f} Hz")
    if avg_wpm:
        print(f"  Pacing (WPM):    {avg_wpm} WPM (swing {wpm_range}) | Pauses: {pauses_per_min}/min")
    print(f"  Pause Tiers:     breath={vd['pause_tiers_ms']['breath']}ms | pivot={vd['pause_tiers_ms']['pivot']}ms | stop={vd['pause_tiers_ms']['stop']}ms | chapter={vd['pause_tiers_ms']['chapter']}ms")
    print(f"  EQ Match Chain:  {vd['ffmpeg_eq_filter'] or '(already neutral)'}")
    print(f"  SFX DNA:         {sd['sfx_cues_per_min']} cues/min (gap ~{sd['median_gap_s']}s) | sub_ratio={sd['sub_impact_ratio']} -> style={sd['recommended_style']} ({sd['recommended_density']})")
    print(f"  Mix DNA:         I={md['measured_lufs']} LUFS | LRA={md['lra_lu']} LU | BGM={md['bgm_under_voice_db']} dB (duck -{md['duck_depth_db']} dB)")
    return profile


def compare_against_profile(audio_path: Path, profile_path: Path, use_whisper: bool = False) -> dict[str, Any]:
    vp = _load_vp()
    prof = json.loads(profile_path.read_text(encoding="utf-8"))
    ref_v = prof["voice_dna"]
    ref_m = prof["mix_dna"]
    ref_s = prof["sfx_dna"]

    with tempfile.TemporaryDirectory() as tmp:
        tdir = Path(tmp)
        an_24k = tdir / "cand_24k.wav"
        subprocess.run(
            ["ffmpeg", "-y", "-loglevel", "error", "-i", str(audio_path), "-t", "120", "-vn", "-ar", "24000", "-ac", "1", "-c:a", "pcm_s16le", str(an_24k)],
            check=True,
        )
        y_24k, _ = librosa.load(str(an_24k), sr=24000, mono=True)
        aud = vp.audit_audio(an_24k)
        ebu = _measure_ebur128(audio_path)
        ltas_c = compute_ltas_8band(y_24k, sr=24000)

        f0, _, vpp = librosa.pyin(y_24k, fmin=65.0, fmax=400.0, sr=24000, hop_length=384)
        vf0 = f0[np.isfinite(f0) & (f0 > 65.0) & (vpp > 0.35)]
        c_pitch = round(float(np.median(vf0)), 1) if len(vf0) else 150.0
        sfx_c = analyze_sfx_and_bgm_dna(y_24k, sr=24000)

    # Sub-scores (0-100 each)
    # 1. Pitch similarity (within 3 semitones -> 85-100)
    semi_diff = abs(12.0 * math.log2(max(c_pitch, 40.0) / max(float(ref_v["pitch_median_hz"]), 40.0)))
    pitch_sim = max(0.0, min(100.0, 100.0 - semi_diff * 11.0))

    # 2. 8-Band Vocal Tone / EQ Match (MAE across 8 bands in dB)
    ref_ltas = {int(k): float(v) for k, v in ref_v["ltas_8band_db"].items()}
    band_diffs = [abs(ltas_c[fc] - ref_ltas[fc]) for fc in EQ_BANDS if fc != 900]
    eq_mae = float(np.mean(band_diffs))
    eq_sim = max(0.0, min(100.0, 100.0 - eq_mae * 9.5))

    # 3. Expressiveness match
    exp_diff = max(0.0, float(ref_v["expression_score"]) - float(aud["expression_score"]))
    exp_sim = max(0.0, min(100.0, 100.0 - exp_diff * 2.2))

    # 4. Loudness & dynamics match
    lufs_diff = abs(ebu["integrated_lufs"] - float(ref_m["target_lufs"]))
    loud_sim = max(0.0, min(100.0, 100.0 - lufs_diff * 14.0))

    # 5. SFX pacing similarity
    gap_diff = abs(sfx_c["median_gap_s"] - float(ref_s["median_gap_s"]))
    sfx_sim = max(0.0, min(100.0, 100.0 - gap_diff * 18.0))

    overall = int(round(0.20 * pitch_sim + 0.30 * eq_sim + 0.25 * exp_sim + 0.15 * loud_sim + 0.10 * sfx_sim))

    fixes: list[str] = []
    if eq_sim < 80:
        fixes.append(f"Run `voice-polish.py master {audio_path.name} --out matched.wav --match-profile {profile_path}` to align 8-band vocal EQ (current MAE={eq_mae:.1f} dB).")
    if exp_sim < 80:
        fixes.append(f"Boost vocal expression ({aud['expression_score']} vs ref {ref_v['expression_score']}) with stronger [mode:conscious]/[mode:reveal] speed & emotion swings.")
    if loud_sim < 85:
        fixes.append(f"Master to {ref_m['target_lufs']} LUFS (currently {ebu['integrated_lufs']} LUFS).")
    if sfx_sim < 78:
        fixes.append(f"Re-spot SFX with `sfx-spotter.py --profile {profile_path}` to match ~{ref_s['sfx_cues_per_min']} cues/min.")

    print(f"\n=== Reference Match Scorecard vs '{prof['profile_name']}' ===")
    print(f"  Overall Match Score:  {overall}/100")
    print(f"  1. Vocal EQ / Tone:   {eq_sim:5.1f}%  (8-band MAE: {eq_mae:.2f} dB)")
    print(f"  2. Pitch Register:    {pitch_sim:5.1f}%  (Yours: {c_pitch} Hz vs Ref: {ref_v['pitch_median_hz']} Hz)")
    print(f"  3. Expressiveness:    {exp_sim:5.1f}%  (Yours: {aud['expression_score']}/100 vs Ref: {ref_v['expression_score']}/100)")
    print(f"  4. Broadcast Loud:    {loud_sim:5.1f}%  (Yours: {ebu['integrated_lufs']} LUFS vs Target: {ref_m['target_lufs']} LUFS)")
    print(f"  5. SFX Density:       {sfx_sim:5.1f}%  (Yours: ~{sfx_c['sfx_cues_per_min']}/min vs Ref: ~{ref_s['sfx_cues_per_min']}/min)")
    if fixes:
        print("  Recommended Fixes:")
        for fx in fixes:
            print(f"   -> {fx}")
    else:
        print("  PASS: Broadcast-ready match to creator reference DNA!")
    return {"overall_score": overall, "eq_mae_db": round(eq_mae, 2), "fixes": fixes}


def main() -> None:
    ap = argparse.ArgumentParser(description="Extract Creator Voice/EQ/SFX/Mix DNA from any reference URL or file, and match/compare your audio.")
    sub = ap.add_subparsers(dest="cmd", required=True)

    p_ex = sub.add_parser("extract", help="Extract Creator Audio DNA JSON profile from a YouTube URL or local audio/video file.")
    p_ex.add_argument("source", help="YouTube/Reel URL or local path to WAV/MP3/MP4")
    p_ex.add_argument("--name", required=True, help="Profile name (e.g. hookrex, vox, ali-abdaal)")
    p_ex.add_argument("--max-sec", type=float, default=150.0, help="Max seconds to analyze (default 150s)")
    p_ex.add_argument("--no-whisper", action="store_true", help="Skip Whisper WPM extraction for instant acoustic-only profile")
    p_ex.add_argument("--whisper-model", default="base")
    p_ex.add_argument("--out", default=None, help="Optional custom output JSON path (defaults to me/audio-profiles/<name>.json)")

    p_cp = sub.add_parser("compare", help="Compare your audio/mix against a saved Creator Audio DNA profile.")
    p_cp.add_argument("audio", help="Your WAV/MP3/MP4 path")
    p_cp.add_argument("--profile", required=True, help="Path to Creator Audio DNA profile JSON")

    sub.add_parser("list", help="List all saved Creator Audio DNA profiles in me/audio-profiles/.")

    args = ap.parse_args()
    if args.cmd == "extract":
        extract_creator_profile(
            args.source, args.name, max_sec=args.max_sec,
            use_whisper=not args.no_whisper, whisper_model=args.whisper_model,
            out_path=Path(args.out) if args.out else None,
        )
    elif args.cmd == "compare":
        compare_against_profile(Path(args.audio).resolve(), Path(args.profile).resolve())
    elif args.cmd == "list":
        if not PROFILES_DIR.is_dir():
            print("No profiles saved yet in me/audio-profiles/.")
            return
        files = sorted(PROFILES_DIR.glob("*.json"))
        if not files:
            print("No profiles saved yet in me/audio-profiles/.")
            return
        print(f"=== Saved Creator Audio DNA Profiles ({len(files)}) ===")
        for f in files:
            d = json.loads(f.read_text(encoding="utf-8"))
            vd, sd, md = d.get("voice_dna", {}), d.get("sfx_dna", {}), d.get("mix_dna", {})
            print(f"  {f.name:<24} | pitch={vd.get('pitch_median_hz')}Hz | expr={vd.get('expression_score')} | sfx={sd.get('sfx_cues_per_min')}/min ({sd.get('recommended_style')}) | {md.get('target_lufs')} LUFS")


if __name__ == "__main__":
    main()
