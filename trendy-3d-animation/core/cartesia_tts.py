#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""core/cartesia_tts.py — Cartesia Sonic Neural Voiceover Client for 3D Studio.

Supports Hindi, English, and multilingual neural voices with word timestamps
when CARTESIA_API_KEY is supplied (free tier: 20k chars/mo at play.cartesia.ai).
Never hardcodes or logs secrets.
"""
import base64
import json
import os
import urllib.error
import urllib.request

API_VERSION = "2024-06-10"
BASE_URL = "https://api.cartesia.ai"

POPULAR_VOICES = {
    "rohan": "4877b818-c7fe-4c89-b1cf-eadf8e23da72",      # Hindi Male Steady
    "dev": "910fb75e-1d20-4840-ac63-ac6b26a71bdc",        # Hindi Male Friendly
    "neha": "47f3bbb1-e98f-4e0c-92c5-5f0325e1e206",       # Hindi Female
    "anuj": "7e8cb11d-37af-476b-ab8f-25da99b18644",       # Hindi Narrator
    "skylar": "db6b0ed5-d5d3-463d-ae85-518a07d3c2b4",     # English Female
    "mariana": "ae823354-f9be-4aef-8543-f569644136b4",    # Multilingual
    "barbershop": "a0e99841-438c-4a64-b679-ae501e7d6091", # English Male Crisp
    "british": "79a125e8-cd45-4c13-8a67-188112f4dd22",    # British Documentary
}

EMOTION_MAP = {
    "neutral": [],
    "calm": ["curiosity:low", "positivity:low"],
    "content": ["positivity:high"],
    "excited": ["surprise:high", "positivity:high"],
    "sad": ["sadness:high"],
    "angry": ["anger:high"],
    "curious": ["curiosity:high"],
    "dramatic": ["surprise:high"],
    "urgent": ["anger:medium", "surprise:medium"],
}


def resolve_voice_id(name_or_id: str, api_key: str = "") -> str:
    key = (name_or_id or "barbershop").strip().lower()
    if key in POPULAR_VOICES:
        return POPULAR_VOICES[key]
    if len(name_or_id) == 36 and name_or_id.count("-") == 4:
        return name_or_id
    if api_key:
        try:
            req = urllib.request.Request(
                f"{BASE_URL}/voices",
                headers={"X-API-Key": api_key, "Cartesia-Version": API_VERSION},
            )
            with urllib.request.urlopen(req, timeout=8) as resp:
                for v in json.loads(resp.read().decode()):
                    if key in v.get("name", "").lower():
                        return v.get("id")
        except Exception:
            pass
    return POPULAR_VOICES["anuj"]


def resolve_emotions(emotion: str):
    if not emotion:
        return []
    em = emotion.strip().lower()
    if em in EMOTION_MAP:
        return EMOTION_MAP[em]
    if ":" in em:
        return [em]
    return []


def synth_cartesia_sse(text: str, voice_id: str, lang: str, emotion: str, api_key: str, model: str = "sonic-3.6", sr: int = 44100):
    """Synthesizes text via Cartesia SSE endpoint, returning (array('f') float32 audio, [(word, start, end), ...]). Zero numpy required."""
    from array import array

    vd = {"mode": "id", "id": voice_id}
    em = resolve_emotions(emotion)
    if em:
        vd["__experimental_controls"] = {"emotion": em}
    payload = {
        "model_id": model,
        "transcript": text.strip(),
        "voice": vd,
        "language": lang,
        "output_format": {"container": "raw", "encoding": "pcm_f32le", "sample_rate": sr},
        "add_timestamps": True,
    }
    req = urllib.request.Request(
        f"{BASE_URL}/tts/sse",
        data=json.dumps(payload).encode("utf-8"),
        headers={
            "X-API-Key": api_key,
            "Cartesia-Version": API_VERSION,
            "Content-Type": "application/json",
        },
    )
    raw = urllib.request.urlopen(req, timeout=90).read().decode("utf-8")
    audio_bytes, words = bytearray(), []
    for line in raw.splitlines():
        if not line.startswith("data:"):
            continue
        ev = json.loads(line[5:])
        if ev.get("type") == "error":
            raise RuntimeError(ev.get("error") or ev)
        if ev.get("data"):
            audio_bytes += base64.b64decode(ev["data"])
        wt = ev.get("word_timestamps")
        if wt:
            words += list(zip(wt["words"], wt["start"], wt["end"]))
    arr = array("f")
    arr.frombytes(bytes(audio_bytes[: (len(audio_bytes) // 4) * 4]))
    return arr, words
