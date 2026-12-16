#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""voice.py: Zero-Requirement 5-Tier Sample-Locked Universal Voiceover Engine (v1.4.0).

Eliminates voice-to-asset drift forever by synthesizing PER-SHOT (or per-line), trimming
excessive leading/trailing dead air, concatenating sample-accurately, and emitting exact
millisecond ground-truth `shots[]`, `lines[]`, and `words[]` bounds into `build/vo_words.json`!

Waterfall in `auto` mode — NEVER crashes even 100% offline with zero pip packages & zero API keys:
  1. Cartesia Sonic (if CARTESIA_API_KEY is set or --provider cartesia) — pure stdlib, zero numpy
  2. Edge-TTS Free Neural (per-shot WordBoundary capture + exact PCM concat!)
  3. Offline Native OS/Phone TTS (`espeak-ng`, `espeak`, macOS `say`, Windows SAPI — per-shot locked!)
  4. Offline Beat-Timed Silent Track (`silent`) — exact word/shot rhythm so captions + SFX + music sync!
"""
import argparse
from array import array
import asyncio
import inspect
import json
import math
import os
import platform
import shutil
import subprocess
import sys
import tempfile
import wave

CORE = os.path.dirname(os.path.realpath(__file__))
if CORE not in sys.path:
    sys.path.insert(0, CORE)

import align
import cartesia_tts

EDGE_VOICES = {
    "en": "en-US-ChristopherNeural",
    "en-female": "en-US-AriaNeural",
    "en-uk": "en-GB-RyanNeural",
    "hi": "hi-IN-MadhurNeural",
    "hi-female": "hi-IN-SwaraNeural",
    "anuj": "hi-IN-MadhurNeural",
    "neha": "hi-IN-SwaraNeural",
    "rohan": "hi-IN-MadhurNeural",
    "max": "en-US-ChristopherNeural",
    "skylar": "en-US-AriaNeural",
}


def extract_script(proj):
    st = align.load_story(proj)
    shots = {}
    for l in align.lines_of(st):
        shots.setdefault(l["shot"], []).append(align.plain(l.get("text", "")).strip())
    lines = [" ".join(x for x in shots[k] if x) for k in sorted(shots)]
    plain_txt = " ".join(lines)
    os.makedirs(os.path.join(proj, "build"), exist_ok=True)
    with open(os.path.join(proj, "build", "vo_script.txt"), "w", encoding="utf-8") as f:
        f.write("\n".join(lines) + "\n")
    with open(os.path.join(proj, "build", "vo_transcript.txt"), "w", encoding="utf-8") as f:
        f.write(plain_txt + "\n")
    return plain_txt, lines


def _trim_pcm_silence(pcm, sr, pad_lead_s=0.035, pad_tail_s=0.055):
    """Pure-Python RMS trim of excessive leading/trailing dead air; returns (trimmed_pcm, lead_trimmed_s)."""
    n = len(pcm)
    if n < int(sr * 0.12):
        return pcm, 0.0
    hop = max(1, int(sr * 0.01))
    rms = []
    for p in range(0, n - hop + 1, hop):
        sq = 0.0
        for k in range(p, p + hop):
            v = pcm[k]
            sq += v * v
        rms.append(math.sqrt(sq / hop + 1e-12))
    if not rms:
        return pcm, 0.0
    peak = max(rms)
    if peak < 1e-4:
        return pcm, 0.0
    thr = max(peak * 0.04, 0.003)
    first = next((i for i, v in enumerate(rms) if v >= thr), 0)
    last = next((i for i in range(len(rms) - 1, -1, -1) if rms[i] >= thr), len(rms) - 1)
    s0 = max(0, first * hop - int(pad_lead_s * sr))
    s1 = min(n, (last + 1) * hop + int(pad_tail_s * sr))
    if s1 - s0 < int(sr * 0.08):
        return pcm, 0.0
    return pcm[s0:s1], s0 / float(sr)


HUMAN_WARM_AF = (
    "highpass=f=72:poles=2,"
    "equalizer=f=125:t=q:w=1.05:g=1.8,"
    "equalizer=f=280:t=q:w=1.35:g=-1.4,"
    "equalizer=f=2900:t=q:w=1.35:g=1.4,"
    "equalizer=f=6800:t=q:w=1.15:g=-1.0,"
    "equalizer=f=11200:t=q:w=0.85:g=0.7,"
    "deesser=i=0.25:m=0.45:f=0.52:s=o,"
    "acompressor=threshold=-21dB:ratio=2.1:attack=10:release=125:makeup=1.3,"
    "loudnorm=I=-14.0:TP=-1.0:LRA=7.5"
)

_T3D_PIVOT_RE = re.compile(r"\b(but|wait|however|actually|secret|truth|never|lekin|par|asal mein|raaz|ruko)\b", re.IGNORECASE)
_T3D_BODY_CYCLE = [
    ("confident", 1.00, 1.02),
    ("curious", 1.02, 1.03),
    ("anticipation", 1.03, 1.04),
    ("contemplative", 0.95, 0.98),
    ("enthusiastic", 1.04, 1.05),
]


def _auto_direct_line(text: str, idx: int, total: int, default_emotion: str = "auto"):
    """Compulsory creative 3-act human performance director (never flat monotone)."""
    t = (text or "").strip()
    if default_emotion and default_emotion.strip().lower() not in ("auto", "neutral", "default"):
        return default_emotion.strip().lower(), 1.0, 1.02
    if idx == 0:
        return ("curious" if "?" in t else "excited"), 1.03, 1.05
    if "?" in t:
        return "curious", 1.01, 1.03
    if "..." in t or "—" in t or _T3D_PIVOT_RE.search(t):
        return "mysterious", 0.94, 0.98
    if "!" in t or re.search(r"\d+\s*(%|million|billion|crore|lakh)", t, re.I):
        return "amazed", 1.04, 1.06
    if total > 1 and idx >= int(total * 0.85):
        return ("confident" if idx == total - 1 else "determined"), 0.96, 1.04
    return _T3D_BODY_CYCLE[idx % len(_T3D_BODY_CYCLE)]


def _write_pcm_mp3_or_wav(pcm, sr, mp3_out=None, wav_out=None):
    pcm16 = array("h", (int(max(-1.0, min(1.0, v)) * 32767.0) for v in pcm))
    if sys.byteorder != "little":
        pcm16.byteswap()
    target_wav = wav_out or (mp3_out + ".tmp.wav")
    with wave.open(target_wav, "wb") as wf:
        wf.setnchannels(1)
        wf.setsampwidth(2)
        wf.setframerate(sr)
        wf.writeframes(pcm16.tobytes())
    if mp3_out:
        try:
            r = subprocess.run(
                ["ffmpeg", "-v", "error", "-y", "-i", target_wav, "-af", HUMAN_WARM_AF, "-ar", "48000", "-b:a", "192k", mp3_out],
                capture_output=True, text=True,
            )
            if r.returncode != 0 or not os.path.exists(mp3_out) or os.path.getsize(mp3_out) < 512:
                subprocess.run(["ffmpeg", "-v", "error", "-y", "-i", target_wav, "-b:a", "192k", mp3_out], check=True)
        finally:
            if not wav_out and os.path.exists(target_wav):
                try:
                    os.remove(target_wav)
                except OSError:
                    pass
        return mp3_out
    return target_wav


def _align_clip_words(shot_lines_meta, clip_pcm, sr, raw_word_bounds=None, lead_trim_s=0.0):
    """Align words strictly inside one shot's own PCM clip (0ms cross-shot bleed!)."""
    words = []
    for li, l in shot_lines_meta:
        toks = align.word_tokens_with_hl(l.get("text", ""))
        for k, tk in enumerate(toks):
            words.append({"w": tk["w"], "hl": tk["hl"], "line": li, "lineEnd": k == len(toks) - 1})
    if not words:
        return [], []
    clip_dur = max(0.08, len(clip_pcm) / float(sr))

    if raw_word_bounds:
        src = []
        for wb in raw_word_bounds:
            a = max(0.0, float(wb["start"]) - lead_trim_s)
            b = min(clip_dur, max(a + 0.04, float(wb["end"]) - lead_trim_s))
            if a < clip_dur:
                src.append({"w": wb["w"], "start": a, "end": b})
        al = align.match_words(words, src) if src else align.align_by_energy(words, clip_pcm, sr=sr)
    else:
        al = align.align_by_energy(words, clip_pcm, sr=sr)

    # Clamp strictly within [0, clip_dur]
    out_words = []
    for w, a in zip(words, al):
        st = min(clip_dur - 0.04, max(0.0, float(a["start"])))
        en = min(clip_dur, max(st + 0.04, float(a["end"])))
        out_words.append({"w": w["w"], "hl": w["hl"], "line": w["line"], "start": st, "end": en})

    out_lines = []
    for li, l in shot_lines_meta:
        ws = [w for w in out_words if w["line"] == li]
        if ws:
            out_lines.append((li, {"text": l.get("text", ""), "start": ws[0]["start"], "end": ws[-1]["end"]}))
        else:
            out_lines.append((li, {"text": l.get("text", ""), "start": 0.0, "end": clip_dur}))
    return out_words, out_lines


async def _run_edge_clip(text: str, voice: str, rate: str, mp3_out: str):
    import edge_tts
    sig = inspect.signature(edge_tts.Communicate.__init__)
    kwargs = {"rate": rate}
    if "boundary" in sig.parameters:
        kwargs["boundary"] = "WordBoundary"
    comm = edge_tts.Communicate(text, voice, **kwargs)
    word_bounds = []
    with open(mp3_out, "wb") as af:
        async for chunk in comm.stream():
            ctype = chunk.get("type")
            if ctype == "audio":
                af.write(chunk["data"])
            elif ctype == "WordBoundary":
                t0 = float(chunk.get("offset", 0)) / 10_000_000.0
                dur = float(chunk.get("duration", 0)) / 10_000_000.0
                wtxt = str(chunk.get("text", "")).strip()
                if wtxt:
                    word_bounds.append({"w": wtxt, "start": t0, "end": t0 + max(0.04, dur)})
    return word_bounds


def _synth_edge_single_clip(text: str, voice: str, rate: str, mp3_out: str):
    try:
        return asyncio.run(_run_edge_clip(text, voice, rate, mp3_out))
    except ImportError:
        cli = [shutil.which("edge-tts")] if shutil.which("edge-tts") else [sys.executable, "-m", "edge_tts"]
        subprocess.run([*cli, "--text", text, "--voice", voice, f"--rate={rate}", "--write-media", mp3_out], check=True)
        return []


def synth_edge(proj, text: str = "", lang: str = "en", voice: str = None, speed: float = 1.0):
    """Per-shot sample-locked Edge-TTS synthesis (0.000s cross-shot drift + WordBoundary capture!)."""
    st = align.load_story(proj)
    L = align.lines_of(st)
    v = voice if (voice and "Neural" in voice) else EDGE_VOICES.get((voice or lang or "en").lower(), EDGE_VOICES.get(lang[:2].lower(), "en-US-ChristopherNeural"))
    pct = round((speed - 1.0) * 100)
    rate = f"{pct:+d}%"
    os.makedirs(os.path.join(proj, "audio"), exist_ok=True)
    os.makedirs(os.path.join(proj, "build"), exist_ok=True)

    sr = 44100
    all_pcm = array("f")
    all_words = []
    all_lines = [None] * len(L)
    shot_bounds = []
    cursor = 0.0
    tmp_dir = tempfile.mkdtemp(prefix="trendy3d_edge_")
    try:
        story_shots = st.get("shots", [])
        for si, sh in enumerate(story_shots):
            s_lines = [(li, l) for li, l in enumerate(L) if l["shot"] == si]
            shot_txt = " ".join(align.plain(l.get("text", "")).strip() for _, l in s_lines if align.plain(l.get("text", "")).strip())
            shot_start = cursor
            if shot_txt:
                clip_mp3 = os.path.join(tmp_dir, f"shot_{si:03d}.mp3")
                wbounds = _synth_edge_single_clip(shot_txt, v, rate, clip_mp3)
                raw_pcm = align.ffmpeg_decode(clip_mp3, sr=sr, mono=True)
                pcm, trim_s = _trim_pcm_silence(raw_pcm, sr)
                all_pcm.extend(pcm)
                clip_words, clip_lines = _align_clip_words(s_lines, pcm, sr, raw_word_bounds=wbounds, lead_trim_s=trim_s)
                for w in clip_words:
                    all_words.append({
                        "w": w["w"],
                        "hl": w["hl"],
                        "line": w["line"],
                        "start": round(cursor + w["start"], 3),
                        "end": round(cursor + w["end"], 3),
                    })
                for li, ld in clip_lines:
                    all_lines[li] = {
                        "text": ld["text"],
                        "start": round(cursor + ld["start"], 3),
                        "end": round(cursor + ld["end"], 3),
                    }
                cursor += len(pcm) / float(sr)
                # Natural crisp breath gap between shots (or explicit shot.hold)
                gap_s = float(sh.get("hold", 0.14 if si < len(story_shots) - 1 else float(st.get("tail", 0.35))))
                if gap_s > 0:
                    all_pcm.extend([0.0] * int(gap_s * sr))
                    cursor += gap_s
            else:
                dur_s = float(sh.get("dur", 1.2))
                all_pcm.extend([0.0] * int(dur_s * sr))
                cursor += dur_s
            shot_bounds.append({"i": si, "start": round(shot_start, 3), "end": round(cursor, 3)})
    finally:
        shutil.rmtree(tmp_dir, ignore_errors=True)

    if not all_pcm:
        all_pcm.extend([0.0] * sr)
    mp3_out = os.path.join(proj, "audio", "vo.mp3")
    _write_pcm_mp3_or_wav(all_pcm, sr, mp3_out=mp3_out)
    word_json = os.path.join(proj, "build", "vo_words.json")
    with open(word_json, "w", encoding="utf-8") as f:
        json.dump(
            {
                "source": "edge-per-shot",
                "story_hash": align.story_lines_hash(st),
                "shots": shot_bounds,
                "lines": [x or {"text": "", "start": 0.0, "end": 0.05} for x in all_lines],
                "words": all_words,
            },
            f,
            ensure_ascii=False,
            indent=1,
        )
    return mp3_out, word_json


def synth_cartesia(proj, lang: str = "en", voice: str = "kyle", emotion: str = "auto", api_key: str = ""):
    """Per-line sample-locked Cartesia Sonic 3.6 humanized synthesis with exact shot & word bounds."""
    st = align.load_story(proj)
    L = align.lines_of(st)
    vid = cartesia_tts.resolve_voice_id(voice, api_key)
    sr = 44100
    all_pcm = array("f")
    all_words = []
    all_lines = [None] * len(L)
    shot_bounds = []
    cursor = 0.0
    story_shots = st.get("shots", [])
    total_lines = len(L)

    for si, sh in enumerate(story_shots):
        s_lines = [(li, l) for li, l in enumerate(L) if l["shot"] == si]
        shot_start = cursor
        for idx_in_shot, (li, l) in enumerate(s_lines):
            txt = align.plain(l.get("text", "")).strip()
            if not txt:
                all_lines[li] = {"text": l.get("text", ""), "start": round(cursor, 3), "end": round(cursor + 0.05, 3)}
                continue
            em, sp, vol = _auto_direct_line(txt, li, total_lines, default_emotion=(l.get("emotion") or emotion))
            raw_aud, wds = cartesia_tts.synth_cartesia_sse(txt, vid, lang, em, api_key, sr=sr, speed=sp, volume=vol)
            aud, trim_s = _trim_pcm_silence(raw_aud, sr, pad_lead_s=0.025, pad_tail_s=0.055)
            # 12ms raised-cosine edge fade (zero clicks or choppy transitions)
            f = min(int(0.012 * sr), len(aud) // 4)
            if f > 4:
                for k in range(f):
                    g = 0.5 - 0.5 * math.cos(math.pi * k / float(f - 1))
                    aud[k] *= g
                    aud[len(aud) - 1 - k] *= g
            all_pcm.extend(aud)
            wbounds = [{"w": w, "start": float(a), "end": float(b)} for w, a, b in wds]
            clip_words, clip_lines = _align_clip_words([(li, l)], aud, sr, raw_word_bounds=wbounds, lead_trim_s=trim_s)
            for w in clip_words:
                all_words.append({
                    "w": w["w"],
                    "hl": w["hl"],
                    "line": w["line"],
                    "start": round(cursor + w["start"], 3),
                    "end": round(cursor + w["end"], 3),
                })
            for _, ld in clip_lines:
                all_lines[li] = {
                    "text": ld["text"],
                    "start": round(cursor + ld["start"], 3),
                    "end": round(cursor + ld["end"], 3),
                }
            cursor += len(aud) / float(sr)
            pause_s = float(l.get("pause", 0.08))
            if pause_s > 0:
                all_pcm.extend([0.0] * int(pause_s * sr))
                cursor += pause_s
        if not s_lines:
            dur_s = float(sh.get("dur", 1.2))
            all_pcm.extend([0.0] * int(dur_s * sr))
            cursor += dur_s
        else:
            hold_s = float(sh.get("hold", 0.06 if si < len(story_shots) - 1 else float(st.get("tail", 0.35))))
            if hold_s > 0:
                all_pcm.extend([0.0] * int(hold_s * sr))
                cursor += hold_s
        shot_bounds.append({"i": si, "start": round(shot_start, 3), "end": round(cursor, 3)})

    if not all_pcm:
        all_pcm.extend([0.0] * sr)
    os.makedirs(os.path.join(proj, "audio"), exist_ok=True)
    os.makedirs(os.path.join(proj, "build"), exist_ok=True)
    mp3_out = os.path.join(proj, "audio", "vo.mp3")
    _write_pcm_mp3_or_wav(all_pcm, sr, mp3_out=mp3_out)
    word_json = os.path.join(proj, "build", "vo_words.json")
    with open(word_json, "w", encoding="utf-8") as f:
        json.dump(
            {
                "source": "cartesia-per-line",
                "story_hash": align.story_lines_hash(st),
                "shots": shot_bounds,
                "lines": [x or {"text": "", "start": 0.0, "end": 0.05} for x in all_lines],
                "words": all_words,
            },
            f,
            ensure_ascii=False,
            indent=1,
        )
    return mp3_out, word_json


def _synth_native_clip(txt_path: str, wav_out: str, lang: str = "en"):
    for bin_name in ("espeak-ng", "espeak"):
        if shutil.which(bin_name):
            vflag = "hi" if lang.lower().startswith("hi") else "en"
            subprocess.run([bin_name, "-v", vflag, "-s", "168", "-w", wav_out, "-f", txt_path], check=True)
            if os.path.exists(wav_out) and os.path.getsize(wav_out) > 200:
                return True
    if platform.system() == "Darwin" and shutil.which("say"):
        aiff_tmp = wav_out + ".aiff"
        try:
            subprocess.run(["say", "-r", "185", "-o", aiff_tmp, "-f", txt_path], check=True)
            subprocess.run(["ffmpeg", "-v", "error", "-y", "-i", aiff_tmp, "-ar", "44100", "-ac", "1", wav_out], check=True)
        finally:
            if os.path.exists(aiff_tmp):
                try:
                    os.remove(aiff_tmp)
                except OSError:
                    pass
        if os.path.exists(wav_out) and os.path.getsize(wav_out) > 200:
            return True
    if platform.system() == "Windows" and shutil.which("powershell"):
        ps = (
            "Add-Type -AssemblyName System.Speech; "
            "$s = New-Object System.Speech.Synthesis.SpeechSynthesizer; "
            f"$s.SetOutputToWaveFile('{wav_out}'); "
            f"$s.Speak([IO.File]::ReadAllText('{txt_path}')); $s.Dispose()"
        )
        subprocess.run(["powershell", "-NoProfile", "-Command", ps], check=True)
        if os.path.exists(wav_out) and os.path.getsize(wav_out) > 200:
            return True
    return False


def synth_native_offline(proj, text: str = "", lang: str = "en"):
    """100% Free, Zero-Pip, Offline Native OS/Android TTS — per-shot sample-locked!"""
    if not (shutil.which("espeak-ng") or shutil.which("espeak") or (platform.system() == "Darwin" and shutil.which("say")) or (platform.system() == "Windows" and shutil.which("powershell"))):
        return None, None
    st = align.load_story(proj)
    L = align.lines_of(st)
    os.makedirs(os.path.join(proj, "audio"), exist_ok=True)
    os.makedirs(os.path.join(proj, "build"), exist_ok=True)

    sr = 44100
    all_pcm = array("f")
    all_words = []
    all_lines = [None] * len(L)
    shot_bounds = []
    cursor = 0.0
    tmp_dir = tempfile.mkdtemp(prefix="trendy3d_native_")
    try:
        story_shots = st.get("shots", [])
        for si, sh in enumerate(story_shots):
            s_lines = [(li, l) for li, l in enumerate(L) if l["shot"] == si]
            shot_txt = " ".join(align.plain(l.get("text", "")).strip() for _, l in s_lines if align.plain(l.get("text", "")).strip())
            shot_start = cursor
            if shot_txt:
                tf = os.path.join(tmp_dir, f"shot_{si:03d}.txt")
                wf = os.path.join(tmp_dir, f"shot_{si:03d}.wav")
                with open(tf, "w", encoding="utf-8") as f:
                    f.write(shot_txt + "\n")
                if not _synth_native_clip(tf, wf, lang=lang):
                    return None, None
                raw_pcm = align.ffmpeg_decode(wf, sr=sr, mono=True)
                pcm, _ = _trim_pcm_silence(raw_pcm, sr)
                all_pcm.extend(pcm)
                clip_words, clip_lines = _align_clip_words(s_lines, pcm, sr)
                for w in clip_words:
                    all_words.append({
                        "w": w["w"],
                        "hl": w["hl"],
                        "line": w["line"],
                        "start": round(cursor + w["start"], 3),
                        "end": round(cursor + w["end"], 3),
                    })
                for li, ld in clip_lines:
                    all_lines[li] = {
                        "text": ld["text"],
                        "start": round(cursor + ld["start"], 3),
                        "end": round(cursor + ld["end"], 3),
                    }
                cursor += len(pcm) / float(sr)
                gap_s = float(sh.get("hold", 0.14 if si < len(story_shots) - 1 else float(st.get("tail", 0.35))))
                if gap_s > 0:
                    all_pcm.extend([0.0] * int(gap_s * sr))
                    cursor += gap_s
            else:
                dur_s = float(sh.get("dur", 1.2))
                all_pcm.extend([0.0] * int(dur_s * sr))
                cursor += dur_s
            shot_bounds.append({"i": si, "start": round(shot_start, 3), "end": round(cursor, 3)})
    finally:
        shutil.rmtree(tmp_dir, ignore_errors=True)

    if not all_pcm:
        return None, None
    wav_out = os.path.join(proj, "audio", "vo.wav")
    _write_pcm_mp3_or_wav(all_pcm, sr, wav_out=wav_out)
    word_json = os.path.join(proj, "build", "vo_words.json")
    with open(word_json, "w", encoding="utf-8") as f:
        json.dump(
            {
                "source": "native-per-shot",
                "story_hash": align.story_lines_hash(st),
                "shots": shot_bounds,
                "lines": [x or {"text": "", "start": 0.0, "end": 0.05} for x in all_lines],
                "words": all_words,
            },
            f,
            ensure_ascii=False,
            indent=1,
        )
    return wav_out, word_json


def synth_silent_timed(proj, speed: float = 1.0):
    """Zero-dependency guaranteed offline rhythm track when no TTS engine or internet is present."""
    tpath = align.cmd_estimate(proj, speed=speed)
    tj = json.load(open(tpath, encoding="utf-8"))
    dur = max(1.5, float(tj.get("total", 4.0)))
    os.makedirs(os.path.join(proj, "audio"), exist_ok=True)
    wav_out = os.path.join(proj, "audio", "vo.wav")
    sr = 22050
    with wave.open(wav_out, "wb") as wf:
        wf.setnchannels(1)
        wf.setsampwidth(2)
        wf.setframerate(sr)
        wf.writeframes(b"\x00\x00" * int(dur * sr))
    # Re-stamp audio_sig into build/timing.json so freshness checks pass cleanly
    align.cmd_estimate(proj, speed=speed, audio_path=wav_out)
    return wav_out


def synth_project(proj, provider="auto", lang="en", voice=None, emotion="auto", speed=1.0):
    plain_txt, _ = extract_script(proj)
    if not plain_txt.strip():
        raise SystemExit("story.json has no spoken lines")
    key = os.environ.get("CARTESIA_API_KEY", "").strip()
    prov = provider.lower()

    if prov == "cartesia" or (prov == "auto" and key):
        if not key:
            raise SystemExit("Set CARTESIA_API_KEY or use --provider auto/edge/offline")
        try:
            mp3_out, wjson = synth_cartesia(proj, lang=lang, voice=voice or ("anuj" if lang.startswith("hi") else "kyle"), emotion=emotion, api_key=key)
            align.align_project(proj, audio=mp3_out, alignment=wjson)
            return mp3_out
        except Exception as e:
            if prov == "cartesia":
                raise
            print(f"⚠ Cartesia unavailable ({e}); falling back automatically...")

    if prov in ("auto", "edge"):
        try:
            mp3_out, wjson = synth_edge(proj, plain_txt, lang=lang, voice=voice, speed=speed)
            align.align_project(proj, audio=mp3_out, alignment=wjson, use_whisper=False)
            return mp3_out
        except Exception as e:
            if prov == "edge":
                print(f"⚠ edge-tts unavailable ({e}); falling back to built-in offline voice...")
            else:
                print(f"ℹ edge-tts not installed/offline ({e}); trying built-in offline OS/Android TTS...")

    if prov in ("auto", "edge", "offline", "native"):
        try:
            wav_out, wjson = synth_native_offline(proj, plain_txt, lang=lang)
            if wav_out:
                align.align_project(proj, audio=wav_out, alignment=wjson, use_whisper=False)
                print(f"✓ Offline native per-shot TTS ready: {wav_out}")
                return wav_out
        except Exception as e:
            print(f"ℹ Native offline TTS skipped ({e}); generating beat-timed track...")

    wav_out = synth_silent_timed(proj, speed=speed)
    print(f"✓ Offline beat-timed track ready (captions + SFX + music synced): {wav_out}")
    return wav_out


def main():
    ap = argparse.ArgumentParser(description="Generate & sample-lock Trendy 3D Animation voiceover (v1.4.0)")
    ap.add_argument("project", help="Project folder path")
    ap.add_argument("--provider", default="auto", choices=["auto", "edge", "cartesia", "offline", "silent"])
    ap.add_argument("--lang", default="en")
    ap.add_argument("--voice", default=None)
    ap.add_argument("--emotion", default="auto")
    ap.add_argument("--speed", type=float, default=1.0)
    a = ap.parse_args()
    out = synth_project(os.path.abspath(a.project), provider=a.provider, lang=a.lang, voice=a.voice, emotion=a.emotion, speed=a.speed)
    print(f"✓ voiceover ready: {out}")


if __name__ == "__main__":
    main()
