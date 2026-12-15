#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""voice.py: Zero-Requirement 5-Tier Universal Voiceover Engine (Android Termux / Windows / macOS / Linux).

Waterfall in `auto` mode — NEVER crashes even 100% offline with zero pip packages & zero API keys:
  1. Cartesia Sonic (if CARTESIA_API_KEY is set or --provider cartesia) — pure stdlib, zero numpy
  2. Edge-TTS Free Neural (tries `import edge_tts`, then `edge-tts` CLI, then `python3 -m edge_tts`)
  3. Offline Native OS/Phone TTS (`espeak-ng`, `espeak`, macOS `say`, Windows PowerShell SpeechSynthesizer)
  4. Offline Beat-Timed Silent Track (`silent`) — exact word/shot rhythm so captions + SFX + music render smoothly!
"""
import argparse
from array import array
import asyncio
import json
import os
import platform
import shutil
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
    try:
        asyncio.run(_run_edge_tts(text, v, rate, mp3_out, srt_out))
    except ImportError:
        # Try edge-tts CLI or python -m edge_tts (common on Windows/Termux venvs)
        cli = [shutil.which("edge-tts")] if shutil.which("edge-tts") else [sys.executable, "-m", "edge_tts"]
        subprocess.run(
            [*cli, "--text", text, "--voice", v, f"--rate={rate}", "--write-media", mp3_out, "--write-subtitles", srt_out],
            check=True,
        )
    return mp3_out, srt_out if (os.path.exists(srt_out) and os.path.getsize(srt_out) > 20) else None


def synth_cartesia(proj, lang: str = "en", voice: str = "barbershop", emotion: str = "neutral", api_key: str = ""):
    st = align.load_story(proj)
    lines = align.lines_of(st)
    vid = cartesia_tts.resolve_voice_id(voice, api_key)
    sr = 44100
    all_pcm = array("f")
    all_words, cursor = [], 0.0
    for l in lines:
        txt = align.plain(l.get("text", "")).strip()
        if not txt:
            continue
        aud, wds = cartesia_tts.synth_cartesia_sse(txt, vid, lang, emotion, api_key, sr=sr)
        all_pcm.extend(aud)
        for w, a, b in wds:
            all_words.append({"w": w, "start": round(cursor + float(a), 3), "end": round(cursor + float(b), 3)})
        cursor += len(aud) / sr
        pause_s = float(l.get("pause", 0.08))
        if pause_s > 0:
            all_pcm.extend([0.0] * int(pause_s * sr))
            cursor += pause_s
    if not all_pcm:
        all_pcm.extend([0.0] * sr)
    os.makedirs(os.path.join(proj, "audio"), exist_ok=True)
    os.makedirs(os.path.join(proj, "build"), exist_ok=True)
    wav_tmp = os.path.join(proj, "build", "vo_cartesia.wav")
    mp3_out = os.path.join(proj, "audio", "vo.mp3")
    pcm16 = array("h", (int(max(-1.0, min(1.0, v)) * 32767.0) for v in all_pcm))
    if sys.byteorder != "little":
        pcm16.byteswap()
    with wave.open(wav_tmp, "wb") as wf:
        wf.setnchannels(1)
        wf.setsampwidth(2)
        wf.setframerate(sr)
        wf.writeframes(pcm16.tobytes())
    try:
        subprocess.run(["ffmpeg", "-v", "error", "-y", "-i", wav_tmp, "-b:a", "192k", mp3_out], check=True)
    finally:
        try:
            if os.path.exists(wav_tmp) and os.path.exists(mp3_out):
                os.remove(wav_tmp)
        except OSError:
            pass
    word_json = os.path.join(proj, "build", "vo_words.json")
    with open(word_json, "w", encoding="utf-8") as f:
        json.dump({"source": "cartesia", "words": all_words}, f, ensure_ascii=False, indent=1)
    return mp3_out, word_json


def synth_native_offline(proj, text: str, lang: str = "en"):
    """100% Free, Zero-Pip, Offline Native OS/Android TTS (espeak-ng / espeak / macOS say / Windows SAPI)."""
    os.makedirs(os.path.join(proj, "audio"), exist_ok=True)
    os.makedirs(os.path.join(proj, "build"), exist_ok=True)
    wav_out = os.path.join(proj, "audio", "vo.wav")
    txt_file = os.path.join(proj, "build", "vo_transcript.txt")
    # 1. Android Termux / Linux / Cross-platform espeak-ng or espeak
    for bin_name in ("espeak-ng", "espeak"):
        if shutil.which(bin_name):
            vflag = "hi" if lang.lower().startswith("hi") else "en"
            subprocess.run([bin_name, "-v", vflag, "-s", "168", "-w", wav_out, "-f", txt_file], check=True)
            if os.path.exists(wav_out) and os.path.getsize(wav_out) > 1000:
                return wav_out
    # 2. macOS built-in `say`
    if platform.system() == "Darwin" and shutil.which("say"):
        aiff_tmp = os.path.join(proj, "build", "vo_say.aiff")
        try:
            subprocess.run(["say", "-r", "185", "-o", aiff_tmp, "-f", txt_file], check=True)
            subprocess.run(["ffmpeg", "-v", "error", "-y", "-i", aiff_tmp, "-ar", "44100", "-ac", "1", wav_out], check=True)
        finally:
            try:
                if os.path.exists(aiff_tmp):
                    os.remove(aiff_tmp)
            except OSError:
                pass
        if os.path.exists(wav_out) and os.path.getsize(wav_out) > 1000:
            return wav_out
    # 3. Windows built-in PowerShell SpeechSynthesizer
    if platform.system() == "Windows" and shutil.which("powershell"):
        ps = (
            "Add-Type -AssemblyName System.Speech; "
            "$s = New-Object System.Speech.Synthesis.SpeechSynthesizer; "
            f"$s.SetOutputToWaveFile('{wav_out}'); "
            f"$s.Speak([IO.File]::ReadAllText('{txt_file}')); $s.Dispose()"
        )
        subprocess.run(["powershell", "-NoProfile", "-Command", ps], check=True)
        if os.path.exists(wav_out) and os.path.getsize(wav_out) > 1000:
            return wav_out
    return None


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
    return wav_out


def synth_project(proj, provider="auto", lang="en", voice=None, emotion="neutral", speed=1.0):
    plain_txt, _ = extract_script(proj)
    if not plain_txt.strip():
        raise SystemExit("story.json has no spoken lines")
    key = os.environ.get("CARTESIA_API_KEY", "").strip()
    prov = provider.lower()

    if prov == "cartesia" or (prov == "auto" and key):
        if not key:
            raise SystemExit("Set CARTESIA_API_KEY or use --provider auto/edge/offline")
        try:
            mp3_out, wjson = synth_cartesia(proj, lang=lang, voice=voice or ("anuj" if lang.startswith("hi") else "barbershop"), emotion=emotion, api_key=key)
            align.align_project(proj, audio=mp3_out, alignment=wjson)
            return mp3_out
        except Exception as e:
            if prov == "cartesia":
                raise
            print(f"⚠ Cartesia unavailable ({e}); falling back automatically...")

    if prov in ("auto", "edge"):
        try:
            mp3_out, srt_out = synth_edge(proj, plain_txt, lang=lang, voice=voice, speed=speed)
            align.align_project(proj, audio=mp3_out, srt=srt_out, use_whisper=True)
            return mp3_out
        except Exception as e:
            if prov == "edge":
                print(f"⚠ edge-tts unavailable ({e}); falling back to built-in offline voice...")
            else:
                print(f"ℹ edge-tts not installed/offline ({e}); trying built-in offline OS/Android TTS...")

    if prov in ("auto", "edge", "offline", "native"):
        try:
            wav_out = synth_native_offline(proj, plain_txt, lang=lang)
            if wav_out:
                align.align_project(proj, audio=wav_out, use_whisper=False)
                print(f"✓ Offline native TTS ready: {wav_out}")
                return wav_out
        except Exception as e:
            print(f"ℹ Native offline TTS skipped ({e}); generating beat-timed track...")

    wav_out = synth_silent_timed(proj, speed=speed)
    print(f"✓ Offline beat-timed track ready (captions + SFX + music synced): {wav_out}")
    return wav_out


def main():
    ap = argparse.ArgumentParser(description="Generate & word-align Trendy 3D Animation voiceover (Zero-Requirement Waterfall)")
    ap.add_argument("project", help="Project folder path")
    ap.add_argument("--provider", default="auto", choices=["auto", "edge", "cartesia", "offline", "silent"])
    ap.add_argument("--lang", default="en")
    ap.add_argument("--voice", default=None)
    ap.add_argument("--emotion", default="neutral")
    ap.add_argument("--speed", type=float, default=1.0)
    a = ap.parse_args()
    out = synth_project(os.path.abspath(a.project), provider=a.provider, lang=a.lang, voice=a.voice, emotion=a.emotion, speed=a.speed)
    print(f"✓ voiceover ready: {out}")


if __name__ == "__main__":
    main()
