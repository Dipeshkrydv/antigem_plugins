#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""voice.py: Unified 3D Studio Voiceover Engine (Edge-TTS Free / Cartesia / ElevenLabs / Offline).

Reads story.json lines -> generates audio/vo.mp3 + build/vo_words.json -> aligns build/timing.json.
Defaults cleanly:
  * If CARTESIA_API_KEY is set (or --provider cartesia), uses Cartesia Sonic with exact SSE word timestamps.
  * Otherwise defaults to free neural `edge-tts` (en-US-ChristopherNeural / hi-IN-MadhurNeural) with SRT/Whisper timing.
"""
import argparse
import asyncio
import json
import os
import re
import subprocess
import sys
import wave

CORE = os.path.dirname(os.path.realpath(__file__))
if CORE not in sys.path:
    sys.path.insert(0, CORE)

import align
import cartesia_tts

EDGE_VOICES = {
    "en": "en-US-AndrewMultilingualNeural",
    "en-female": "en-US-AriaNeural",
    "en-uk": "en-GB-RyanNeural",
    "hi": "hi-IN-MadhurNeural",
    "hi-female": "hi-IN-SwaraNeural",
    "anuj": "hi-IN-MadhurNeural",
    "dev": "hi-IN-MadhurNeural",
    "siya": "hi-IN-SwaraNeural",
    "neha": "hi-IN-SwaraNeural",
    "rohan": "hi-IN-MadhurNeural",
    "kyle": "en-US-AndrewMultilingualNeural",
    "leo": "en-US-ChristopherNeural",
    "maya": "en-US-AriaNeural",
    "tessa": "en-US-EmmaNeural",
    "max": "en-US-ChristopherNeural",
    "skylar": "en-US-AriaNeural",
}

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

_PIVOT_RE = re.compile(r"\b(but|wait|however|actually|secret|truth|never|lekin|par|asal mein|raaz|ruko)\b", re.IGNORECASE)
_BODY_CYCLE = [
    ("confident", 1.00, 1.02),
    ("curious", 1.02, 1.03),
    ("anticipation", 1.03, 1.04),
    ("contemplative", 0.95, 0.98),
    ("enthusiastic", 1.04, 1.05),
]


def auto_direct_line(text: str, idx: int, total: int, default_emotion: str = "auto"):
    """Compulsory creative 3-act human performance director (never flat robotic monotone)."""
    t = (text or "").strip()
    if default_emotion and default_emotion.strip().lower() not in ("auto", "neutral", "default"):
        return default_emotion.strip().lower(), 1.0, 1.02
    if idx == 0:
        return ("curious" if "?" in t else "excited"), 1.03, 1.05
    if "?" in t:
        return "curious", 1.01, 1.03
    if "..." in t or "—" in t or _PIVOT_RE.search(t):
        return "mysterious", 0.94, 0.98
    if "!" in t or re.search(r"\d+\s*(%|million|billion|crore|lakh)", t, re.I):
        return "amazed", 1.04, 1.06
    if total > 1 and idx >= int(total * 0.85):
        return ("confident" if idx == total - 1 else "determined"), 0.96, 1.04
    return _BODY_CYCLE[idx % len(_BODY_CYCLE)]


def _master_human_warm_mp3(in_audio: str, out_mp3: str) -> None:
    """Compulsory anti-robot warm studio vocal mastering -> 48kHz 192k MP3 (0ms timing shift)."""
    tmp_out = out_mp3 + ".warm_tmp.mp3"
    r = subprocess.run(
        ["ffmpeg", "-v", "error", "-y", "-i", in_audio, "-af", HUMAN_WARM_AF, "-ar", "48000", "-b:a", "192k", tmp_out],
        capture_output=True, text=True,
    )
    if r.returncode == 0 and os.path.exists(tmp_out) and os.path.getsize(tmp_out) > 1000:
        os.replace(tmp_out, out_mp3)
    else:
        if os.path.exists(tmp_out):
            os.remove(tmp_out)
        if os.path.abspath(in_audio) != os.path.abspath(out_mp3):
            subprocess.run(["ffmpeg", "-v", "error", "-y", "-i", in_audio, "-b:a", "192k", out_mp3], check=True)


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


async def _run_edge_tts(text: str, voice: str, rate: str, mp3_out: str, srt_out: str):
    import edge_tts
    comm = edge_tts.Communicate(text, voice, rate=rate)
    submaker = edge_tts.SubMaker()
    with open(mp3_out, "wb") as af:
        async for chunk in comm.stream():
            if chunk["type"] == "audio":
                af.write(chunk["data"])
            elif chunk["type"] in ("WordBoundary", "SentenceBoundary"):
                submaker.feed(chunk)
    with open(srt_out, "w", encoding="utf-8") as sf:
        sf.write(submaker.get_srt())


def synth_edge(proj, text: str, lang: str = "en", voice: str = None, speed: float = 1.0):
    v = voice if (voice and "Neural" in voice) else EDGE_VOICES.get((voice or lang or "en").lower(), EDGE_VOICES.get(lang[:2].lower(), "en-US-ChristopherNeural"))
    pct = round((speed - 1.0) * 100)
    rate = f"{pct:+d}%"
    os.makedirs(os.path.join(proj, "audio"), exist_ok=True)
    os.makedirs(os.path.join(proj, "build"), exist_ok=True)
    mp3_out = os.path.join(proj, "audio", "vo.mp3")
    srt_out = os.path.join(proj, "build", "vo_edge.srt")
    asyncio.run(_run_edge_tts(text, v, rate, mp3_out, srt_out))
    _master_human_warm_mp3(mp3_out, mp3_out)
    return mp3_out, srt_out if os.path.getsize(srt_out) > 20 else None


def synth_cartesia(proj, lang: str = "en", voice: str = "kyle", emotion: str = "auto", api_key: str = ""):
    import numpy as np
    st = align.load_story(proj)
    lines = align.lines_of(st)
    vid = cartesia_tts.resolve_voice_id(voice, api_key)
    sr = 44100
    all_audio, all_words, cursor = [], [], 0.0
    total_lines = len(lines)
    for li, l in enumerate(lines):
        txt = align.plain(l.get("text", "")).strip()
        if not txt:
            continue
        em, sp, vol = auto_direct_line(txt, li, total_lines, default_emotion=(l.get("emotion") or emotion))
        aud, wds = cartesia_tts.synth_cartesia_sse(txt, vid, lang, em, api_key, sr=sr, speed=sp, volume=vol)
        # Trim dead leading/trailing air cleanly + 12ms cosine edge fade (zero clicks or robotic silence)
        nz = np.where(np.abs(aud) > 0.010)[0]
        trim_off = 0.0
        if nz.size > 0:
            s0 = max(0, int(nz[0]) - int(0.025 * sr))
            s1 = min(aud.size, int(nz[-1]) + int(0.065 * sr))
            aud = aud[s0:s1].copy()
            trim_off = s0 / float(sr)
        if aud.size > 64:
            f = min(int(0.012 * sr), aud.size // 4)
            ramp = (0.5 - 0.5 * np.cos(np.linspace(0.0, np.pi, f, dtype=np.float32))).astype(np.float32)
            aud[:f] *= ramp
            aud[-f:] *= ramp[::-1]
        all_audio.append(aud)
        for w, a, b in wds:
            ws = max(0.0, float(a) - trim_off)
            we = max(ws + 0.01, float(b) - trim_off)
            all_words.append({"w": w, "start": round(cursor + ws, 3), "end": round(cursor + we, 3)})
        cursor += len(aud) / sr
        pause_s = float(l.get("pause", 0.16 if txt.endswith(("?", "...")) else 0.10))
        if pause_s > 0:
            all_audio.append(np.zeros(int(pause_s * sr), dtype=np.float32))
            cursor += pause_s
    merged = np.clip(np.concatenate(all_audio) if all_audio else np.zeros(sr, dtype=np.float32), -1, 1)
    os.makedirs(os.path.join(proj, "audio"), exist_ok=True)
    os.makedirs(os.path.join(proj, "build"), exist_ok=True)
    wav_tmp = os.path.join(proj, "build", "vo_cartesia.wav")
    mp3_out = os.path.join(proj, "audio", "vo.mp3")
    with wave.open(wav_tmp, "wb") as wf:
        wf.setnchannels(1)
        wf.setsampwidth(2)
        wf.setframerate(sr)
        wf.writeframes((merged * 32767).astype("<i2").tobytes())
    _master_human_warm_mp3(wav_tmp, mp3_out)
    word_json = os.path.join(proj, "build", "vo_words.json")
    with open(word_json, "w", encoding="utf-8") as f:
        json.dump({"source": "cartesia", "words": all_words}, f, ensure_ascii=False, indent=1)
    return mp3_out, word_json


def synth_project(proj, provider="auto", lang="en", voice=None, emotion="auto", speed=1.0):
    plain_txt, _ = extract_script(proj)
    if not plain_txt.strip():
        raise SystemExit("story.json has no spoken lines")
    key = os.environ.get("CARTESIA_API_KEY", "").strip()
    prov = provider.lower()
    if prov == "auto":
        prov = "cartesia" if key else "edge"

    if prov == "cartesia":
        if not key:
            raise SystemExit("Set CARTESIA_API_KEY or use --provider edge for $0 free neural TTS")
        mp3_out, wjson = synth_cartesia(proj, lang=lang, voice=voice or ("anuj" if lang.startswith("hi") else "kyle"), emotion=emotion, api_key=key)
        align.align_project(proj, audio=mp3_out, alignment=wjson)
        return mp3_out

    if prov == "edge":
        mp3_out, srt_out = synth_edge(proj, plain_txt, lang=lang, voice=voice, speed=speed)
        align.align_project(proj, audio=mp3_out, srt=srt_out, use_whisper=True)
        return mp3_out

    raise SystemExit(f"Unsupported --provider {provider!r} (choose auto, edge, or cartesia; or place audio/vo.mp3 and run align)")


def main():
    ap = argparse.ArgumentParser(description="Generate & word-align 3D Studio Humanized Voiceover")
    ap.add_argument("project", help="Project folder path")
    ap.add_argument("--provider", default="auto", choices=["auto", "edge", "cartesia"])
    ap.add_argument("--lang", default="en")
    ap.add_argument("--voice", default=None)
    ap.add_argument("--emotion", default="auto")
    ap.add_argument("--speed", type=float, default=1.0)
    a = ap.parse_args()
    out = synth_project(os.path.abspath(a.project), provider=a.provider, lang=a.lang, voice=a.voice, emotion=a.emotion, speed=a.speed)
    print(f"✓ voiceover ready: {out}")


if __name__ == "__main__":
    main()
