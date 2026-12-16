#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""core/cartesia_tts.py — Zero-NumPy Cartesia Sonic 3.6 Humanized Voiceover Client for Trendy 3D Animation.

Native Sonic 3.6 API (2026-08-14) with `generation_config` (58 emotions, speed, volume),
31 curated Emotive English & Expressive Hindi voices, and pure-stdlib `array('f')` PCM output.
Never hardcodes or logs secrets.
"""
from array import array
import base64
import json
import os
import urllib.error
import urllib.request

API_VERSION = "2026-08-14"
BASE_URL = "https://api.cartesia.ai"

POPULAR_VOICES = {
    # Expressive Hindi / Hinglish Storytellers
    "anuj": "7e8cb11d-37af-476b-ab8f-25da99b18644",
    "dev": "910fb75e-1d20-4840-ac63-ac6b26a71bdc",
    "siya": "4459a9a5-69d6-4680-b970-e13dc51845b6",
    "rohan": "4877b818-c7fe-4c89-b1cf-eadf8e23da72",
    "kabir": "cb9c954d-bcaa-43ed-82bf-aeb5e88a3cb5",
    "neha": "47f3bbb1-e98f-4e0c-92c5-5f0325e1e206",
    "sana": "e6b71342-48f1-4c70-a13a-d197b176ff24",
    "varun": "4cd9f881-58f7-4969-876a-00983214c362",
    "sneha": "6b02ffe5-e3cb-48c0-a023-c72f85953375",
    "kavya": "ce45ddca-5f4b-4047-ada3-3fce2bc78acd",
    # Cartesia Sonic 3.6 Emotive English Voices
    "kyle": "c961b81c-a935-4c17-bfb3-ba2239de8c2f",
    "leo": "0834f3df-e650-4766-a20c-5a93a43aa6e3",
    "jace": "6776173b-fd72-460d-89b3-d85812ee518d",
    "gavin": "f4a3a8e4-694c-4c45-9ca0-27caf97901b5",
    "maya": "cbaf8084-f009-4838-a096-07ee2e6612b1",
    "tessa": "6ccbfb76-1fc6-48f7-b71d-91ac6298247b",
    "dana": "cc00e582-ed66-4004-8336-0175b85c85f6",
    "marian": "26403c37-80c1-4a1a-8692-540551ca2ae5",
    "monica": "1b4ea5fb-b1c0-43ee-a7be-4e315878c2b1",
    "brandon": "5cad89c9-d88a-4832-89fb-55f2f16d13d3",
    "kiefer": "228fca29-3a0a-435c-8728-5cb483251068",
    "ariana": "ec1e269e-9ca0-402f-8a18-58e0e022355a",
    "finn": "15070120-82ab-48e5-87e5-c4bf28fa4bf9",
    "nolan": "65209f8e-6140-4a20-b819-3cc2e21da19b",
    "skylar": "db6b0ed5-d5d3-463d-ae85-518a07d3c2b4",
    "mariana": "ae823354-f9be-4aef-8543-f569644136b4",
    "daniel": "47c38ca4-5f35-497b-b1a3-415245fb35e1",
    "gemma": "62ae83ad-4f6a-430b-af41-a9bede9286ca",
    "archie": "ef191366-f52f-447a-a398-ed8c0f2943a1",
    "barbershop": "a0e99841-438c-4a64-b679-ae501e7d6091",
    "british": "79a125e8-cd45-4c13-8a67-188112f4dd22",
}

SONIC3_VALID_EMOTIONS = {
    "neutral", "happy", "excited", "enthusiastic", "elated", "euphoric", "triumphant",
    "amazed", "surprised", "flirtatious", "curious", "content", "peaceful", "serene",
    "calm", "grateful", "affectionate", "trust", "sympathetic", "anticipation", "mysterious",
    "angry", "mad", "outraged", "frustrated", "agitated", "threatened", "disgusted",
    "contempt", "envious", "sarcastic", "ironic", "sad", "dejected", "melancholic",
    "disappointed", "hurt", "guilty", "bored", "tired", "rejected", "nostalgic", "wistful",
    "apologetic", "hesitant", "insecure", "confused", "resigned", "anxious", "panicked",
    "alarmed", "scared", "proud", "confident", "distant", "skeptical", "contemplative",
    "determined",
}

SONIC3_EMOTION_ALIASES = {
    "warm": "affectionate", "friendly": "happy", "dramatic": "anticipation",
    "suspense": "mysterious", "suspenseful": "mysterious", "tension": "anxious",
    "urgent": "determined", "serious": "contemplative", "story": "curious",
    "hook": "excited", "energetic": "enthusiastic", "bold": "confident",
    "shock": "surprised", "wow": "amazed", "playful": "happy", "empathy": "sympathetic",
    "inspiring": "proud", "epic": "triumphant", "doubt": "skeptical", "chill": "calm",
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


def resolve_sonic3_emotion(emotion: str) -> str:
    if not emotion:
        return "curious"
    em = emotion.strip().lower().split(":")[0]
    em = SONIC3_EMOTION_ALIASES.get(em, em)
    return em if em in SONIC3_VALID_EMOTIONS else "curious"


def resolve_voice_id(name_or_id: str, api_key: str = "") -> str:
    key = (name_or_id or "kyle").strip().lower()
    if key in POPULAR_VOICES:
        return POPULAR_VOICES[key]
    if len(name_or_id or "") == 36 and (name_or_id or "").count("-") == 4:
        return name_or_id
    if api_key:
        try:
            req = urllib.request.Request(
                f"{BASE_URL}/voices",
                headers={"X-API-Key": api_key, "Cartesia-Version": API_VERSION},
            )
            with urllib.request.urlopen(req, timeout=8) as resp:
                raw = json.loads(resp.read().decode())
                items = raw.get("data", raw) if isinstance(raw, dict) else raw
                for v in items:
                    if key in (v.get("name") or "").lower():
                        return v.get("id")
        except Exception:
            pass
    return POPULAR_VOICES["kyle"]


def resolve_emotions(emotion: str):
    if not emotion:
        return []
    em = emotion.strip().lower()
    if em in EMOTION_MAP:
        return EMOTION_MAP[em]
    if ":" in em:
        return [em]
    return []


def synth_cartesia_sse(
    text: str,
    voice_id: str,
    lang: str,
    emotion: str,
    api_key: str,
    model: str = "sonic-3.6",
    sr: int = 44100,
    speed: float = 1.0,
    volume: float = 1.0,
):
    """Synthesizes text via Cartesia Sonic 3.6 SSE endpoint, returning (array('f') float32, words). Zero numpy required."""
    vd = {"mode": "id", "id": voice_id}
    payload = {
        "model_id": model,
        "transcript": text.strip(),
        "voice": vd,
        "language": lang,
        "output_format": {"container": "raw", "encoding": "pcm_f32le", "sample_rate": sr},
        "add_timestamps": True,
    }
    if (model or "sonic-3.6").lower().startswith(("sonic-3", "sonic-turbo")):
        s3_em = resolve_sonic3_emotion(emotion)
        gcfg = {
            "speed": round(max(0.6, min(1.5, float(speed))), 3),
            "volume": round(max(0.5, min(2.0, float(volume))), 3),
        }
        if s3_em and s3_em != "neutral":
            gcfg["emotion"] = s3_em
        payload["generation_config"] = gcfg
    else:
        em = resolve_emotions(emotion)
        if em:
            vd["__experimental_controls"] = {"emotion": em}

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
        ps = line[5:].strip()
        if not ps or ps == "[DONE]":
            continue
        ev = json.loads(ps)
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
