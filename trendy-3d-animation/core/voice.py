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
    return mp3_out, srt_out if os.path.getsize(srt_out) > 20 else None


def synth_cartesia(proj, lang: str = "en", voice: str = "barbershop", emotion: str = "neutral", api_key: str = ""):
    import numpy as np
    st = align.load_story(proj)
    lines = align.lines_of(st)
    vid = cartesia_tts.resolve_voice_id(voice, api_key)
    sr = 44100
    all_audio, all_words, cursor = [], [], 0.0
    for li, l in enumerate(lines):
        txt = align.plain(l.get("text", "")).strip()
        if not txt:
            continue
        aud, wds = cartesia_tts.synth_cartesia_sse(txt, vid, lang, emotion, api_key, sr=sr)
        all_audio.append(aud)
        for w, a, b in wds:
            all_words.append({"w": w, "start": round(cursor + float(a), 3), "end": round(cursor + float(b), 3)})
        cursor += len(aud) / sr
        pause_s = float(l.get("pause", 0.08))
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
    subprocess.run(["ffmpeg", "-v", "error", "-y", "-i", wav_tmp, "-b:a", "192k", mp3_out], check=True)
    word_json = os.path.join(proj, "build", "vo_words.json")
    with open(word_json, "w", encoding="utf-8") as f:
        json.dump({"source": "cartesia", "words": all_words}, f, ensure_ascii=False, indent=1)
    return mp3_out, word_json


def synth_project(proj, provider="auto", lang="en", voice=None, emotion="neutral", speed=1.0):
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
        mp3_out, wjson = synth_cartesia(proj, lang=lang, voice=voice or ("anuj" if lang.startswith("hi") else "barbershop"), emotion=emotion, api_key=key)
        align.align_project(proj, audio=mp3_out, alignment=wjson)
        return mp3_out

    if prov == "edge":
        mp3_out, srt_out = synth_edge(proj, plain_txt, lang=lang, voice=voice, speed=speed)
        align.align_project(proj, audio=mp3_out, srt=srt_out, use_whisper=True)
        return mp3_out

    raise SystemExit(f"Unsupported --provider {provider!r} (choose auto, edge, or cartesia; or place audio/vo.mp3 and run align)")


def main():
    ap = argparse.ArgumentParser(description="Generate & word-align 3D Studio voiceover")
    ap.add_argument("project", help="Project folder path")
    ap.add_argument("--provider", default="auto", choices=["auto", "edge", "cartesia"])
    ap.add_argument("--lang", default="en")
    ap.add_argument("--voice", default=None)
    ap.add_argument("--emotion", default="neutral")
    ap.add_argument("--speed", type=float, default=1.0)
    a = ap.parse_args()
    out = synth_project(os.path.abspath(a.project), provider=a.provider, lang=a.lang, voice=a.voice, emotion=a.emotion, speed=a.speed)
    print(f"✓ voiceover ready: {out}")


if __name__ == "__main__":
    main()
