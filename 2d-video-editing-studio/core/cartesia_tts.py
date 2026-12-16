#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""core/cartesia_tts.py — Direct High-Speed Cartesia Sonic Voiceover Engine.
Generates broadcast-quality voiceover audio (WAV 44.1kHz) with ~1s latency,
full emotion styling (Neutral, Calm, Content, Excited, Sad, Angry, Curious, Dramatic, Urgent),
and curated top-tier voices (Rohan, Dev, Neha, Anuj, Skylar, Mariana).
"""
from __future__ import annotations

import argparse
import json
import os
import subprocess
import sys
import time
import urllib.error
import urllib.request
from typing import Any, Dict, List, Optional

DEFAULT_API_KEY = os.environ.get("CARTESIA_API_KEY", "")
API_VERSION = "2026-08-14"
BASE_URL = "https://api.cartesia.ai"

# Top Recommended Public Voice Characters (Sonic 3.6 Emotive + Expressive Hindi/English)
POPULAR_VOICES: Dict[str, str] = {
    # Expressive Hindi / Hinglish Storytellers
    "anuj": "7e8cb11d-37af-476b-ab8f-25da99b18644",       # Anuj - Expressive Hindi Male Storyteller
    "dev": "910fb75e-1d20-4840-ac63-ac6b26a71bdc",        # Dev - Warm Genuine Hindi Male Host
    "siya": "4459a9a5-69d6-4680-b970-e13dc51845b6",       # Siya - Expressive Hindi Female Storyteller
    "rohan": "4877b818-c7fe-4c89-b1cf-eadf8e23da72",      # Rohan - Clear Measured Hindi Male
    "kabir": "cb9c954d-bcaa-43ed-82bf-aeb5e88a3cb5",      # Kabir - Composed Structured Hindi Male
    "neha": "47f3bbb1-e98f-4e0c-92c5-5f0325e1e206",       # Neha - Clear Hindi Female Host
    "sana": "e6b71342-48f1-4c70-a13a-d197b176ff24",       # Sana - Friendly Precise Hindi Female
    "varun": "4cd9f881-58f7-4969-876a-00983214c362",      # Varun - Steady Articulate Hindi Male
    "sneha": "6b02ffe5-e3cb-48c0-a023-c72f85953375",      # Sneha - Empathetic Warm Hindi Female
    "kavya": "ce45ddca-5f4b-4047-ada3-3fce2bc78acd",      # Kavya - Clear Briefing Hindi Female

    # Cartesia Sonic 3.6 Emotive English Voices (Ultra-Human Dynamic Range)
    "kyle": "c961b81c-a935-4c17-bfb3-ba2239de8c2f",       # Kyle - Warm Conversational Male Storyteller
    "leo": "0834f3df-e650-4766-a20c-5a93a43aa6e3",        # Leo - High-Range Expressive Male
    "jace": "6776173b-fd72-460d-89b3-d85812ee518d",       # Jace - Dynamic Male Narrator
    "gavin": "f4a3a8e4-694c-4c45-9ca0-27caf97901b5",      # Gavin - Grounded Documentary Male
    "maya": "cbaf8084-f009-4838-a096-07ee2e6612b1",       # Maya - Lively Expressive Female
    "tessa": "6ccbfb76-1fc6-48f7-b71d-91ac6298247b",      # Tessa - Bright Engaging Female
    "dana": "cc00e582-ed66-4004-8336-0175b85c85f6",       # Dana - Crisp Expressive Female
    "marian": "26403c37-80c1-4a1a-8692-540551ca2ae5",     # Marian - Calm Authority Female Narrator
    "monica": "1b4ea5fb-b1c0-43ee-a7be-4e315878c2b1",     # Monica - Rich Emotional Range Female
    "brandon": "5cad89c9-d88a-4832-89fb-55f2f16d13d3",    # Brandon - Confident Persuasive Male
    "kiefer": "228fca29-3a0a-435c-8728-5cb483251068",     # Kiefer - Confident Multilingual Presenter
    "ariana": "ec1e269e-9ca0-402f-8a18-58e0e022355a",     # Ariana - Warm Approachable Female Host
    "finn": "15070120-82ab-48e5-87e5-c4bf28fa4bf9",       # Finn - Upbeat Energetic Male Presenter
    "nolan": "65209f8e-6140-4a20-b819-3cc2e21da19b",      # Nolan - Warm Conversational Male
    "skylar": "db6b0ed5-d5d3-463d-ae85-518a07d3c2b4",     # Skylar - Friendly Guide (English Female)
    "mariana": "ae823354-f9be-4aef-8543-f569644136b4",    # Mariana - Nurturing Guide (Multilingual)
    "daniel": "47c38ca4-5f35-497b-b1a3-415245fb35e1",     # Daniel - Authoritative Male Narrator
    "gemma": "62ae83ad-4f6a-430b-af41-a9bede9286ca",      # Gemma - British Female Narrator
    "archie": "ef191366-f52f-447a-a398-ed8c0f2943a1",     # Archie - British Male Narrator
    "barbershop": "a0e99841-438c-4a64-b679-ae501e7d6091", # Barbershop Man (English)
    "british": "79a125e8-cd45-4c13-8a67-188112f4dd22",    # British Narrator
}

POPULAR_VOICE_META: Dict[str, Dict[str, str]] = {
    "anuj": {"name": "Anuj", "language": "hi", "description": "Expressive Hindi Male Storyteller"},
    "dev": {"name": "Dev", "language": "hi", "description": "Warm Genuine Hindi Male Host"},
    "siya": {"name": "Siya", "language": "hi", "description": "Expressive Hindi Female Storyteller"},
    "rohan": {"name": "Rohan", "language": "hi", "description": "Clear Measured Hindi Male"},
    "kabir": {"name": "Kabir", "language": "hi", "description": "Composed Structured Hindi Male"},
    "neha": {"name": "Neha", "language": "hi", "description": "Clear Hindi Female Host"},
    "sana": {"name": "Sana", "language": "hi", "description": "Friendly Precise Hindi Female"},
    "varun": {"name": "Varun", "language": "hi", "description": "Steady Articulate Hindi Male"},
    "sneha": {"name": "Sneha", "language": "hi", "description": "Empathetic Warm Hindi Female"},
    "kavya": {"name": "Kavya", "language": "hi", "description": "Clear Briefing Hindi Female"},
    "kyle": {"name": "Kyle", "language": "en", "description": "Cartesia Emotive — Warm Conversational Male Storyteller"},
    "leo": {"name": "Leo", "language": "en", "description": "Cartesia Emotive — High-Range Expressive Male"},
    "jace": {"name": "Jace", "language": "en", "description": "Cartesia Emotive — Dynamic Male Narrator"},
    "gavin": {"name": "Gavin", "language": "en", "description": "Cartesia Emotive — Grounded Documentary Male"},
    "maya": {"name": "Maya", "language": "en", "description": "Cartesia Emotive — Lively Expressive Female"},
    "tessa": {"name": "Tessa", "language": "en", "description": "Cartesia Emotive — Bright Engaging Female"},
    "dana": {"name": "Dana", "language": "en", "description": "Cartesia Emotive — Crisp Expressive Female"},
    "marian": {"name": "Marian", "language": "en", "description": "Cartesia Emotive — Calm Authority Female"},
    "monica": {"name": "Monica", "language": "en", "description": "Rich Emotional Range Female Narrator"},
    "brandon": {"name": "Brandon", "language": "en", "description": "Confident Persuasive Male Presenter"},
    "kiefer": {"name": "Kiefer", "language": "multilingual", "description": "Confident Multilingual Presenter"},
    "ariana": {"name": "Ariana", "language": "en", "description": "Warm Approachable Female Host"},
    "finn": {"name": "Finn", "language": "en", "description": "Upbeat Energetic Male Presenter"},
    "nolan": {"name": "Nolan", "language": "en", "description": "Warm Conversational Male"},
    "skylar": {"name": "Skylar", "language": "en", "description": "Friendly Guide (English Female)"},
    "mariana": {"name": "Mariana", "language": "multilingual", "description": "Nurturing Guide (Multilingual)"},
    "daniel": {"name": "Daniel", "language": "en", "description": "Authoritative Male Narrator"},
    "gemma": {"name": "Gemma", "language": "en", "description": "British Female Narrator"},
    "archie": {"name": "Archie", "language": "en", "description": "British Male Narrator"},
    "barbershop": {"name": "Barbershop Man", "language": "en", "description": "Barbershop Man (English Male)"},
    "british": {"name": "British Narrator", "language": "en", "description": "British Narrator (English Male)"},
}

# Language-aware default fallback presets (expressive storytellers, never flat assistant voices)
LANGUAGE_DEFAULT_VOICES: Dict[str, str] = {
    "hi": "anuj",
    "en": "kyle",
}

# Optional user-configured cloned voice loaded securely from environment variable
if os.environ.get("CARTESIA_CUSTOM_VOICE_ID"):
    POPULAR_VOICES["custom"] = os.environ.get("CARTESIA_CUSTOM_VOICE_ID", "").strip()

# Native Sonic 3.6 Emotion Inventory (58 emotions) + Natural Aliases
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

SONIC3_EMOTION_ALIASES: Dict[str, str] = {
    "warm": "affectionate",
    "friendly": "happy",
    "dramatic": "anticipation",
    "suspense": "mysterious",
    "suspenseful": "mysterious",
    "tension": "anxious",
    "urgent": "determined",
    "serious": "contemplative",
    "story": "curious",
    "hook": "excited",
    "energetic": "enthusiastic",
    "bold": "confident",
    "shock": "surprised",
    "shocked": "amazed",
    "wow": "amazed",
    "playful": "happy",
    "empathy": "sympathetic",
    "inspiring": "proud",
    "epic": "triumphant",
    "doubt": "skeptical",
    "chill": "calm",
    "soft": "calm",
}

# Legacy Sonic-2 Emotion Mappings (only used if model explicitly requests sonic-2)
EMOTION_MAP: Dict[str, List[str]] = {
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


def resolve_sonic3_emotion(emotion: Optional[str]) -> str:
    """Resolve any emotion label or friendly alias to a native Cartesia Sonic 3.6 emotion."""
    if not emotion:
        return "neutral"
    em = emotion.strip().lower().split(":")[0]
    em = SONIC3_EMOTION_ALIASES.get(em, em)
    return em if em in SONIC3_VALID_EMOTIONS else "curious"


def is_sonic3_model(model: Optional[str]) -> bool:
    m = (model or "sonic-3.6").strip().lower()
    return m.startswith("sonic-3") or m.startswith("sonic-turbo") or m == "sonic"


def _active_api_key(api_key: Optional[str] = None) -> str:
    return (api_key or os.environ.get("CARTESIA_API_KEY") or DEFAULT_API_KEY or "").strip()


def _preset_voice_catalog() -> List[Dict[str, Any]]:
    catalog: List[Dict[str, Any]] = []
    for key, vid in POPULAR_VOICES.items():
        meta = POPULAR_VOICE_META.get(key, {})
        catalog.append({
            "id": vid,
            "preset": key,
            "name": meta.get("name", key.title()),
            "language": meta.get("language", "multilingual"),
            "description": meta.get("description", f"Preset voice ({key})"),
            "source": "preset",
        })
    return catalog


def _default_voice_for_language(language: Optional[str]) -> str:
    if not language:
        return POPULAR_VOICES["rohan"]
    lang_code = language.strip().lower().split("-")[0].split("_")[0]
    if lang_code in LANGUAGE_DEFAULT_VOICES:
        return POPULAR_VOICES[LANGUAGE_DEFAULT_VOICES[lang_code]]
    return POPULAR_VOICES["mariana"]


def _extract_voices_payload(payload: Any) -> Optional[List[Dict[str, Any]]]:
    if isinstance(payload, list):
        return [v for v in payload if isinstance(v, dict)]
    if isinstance(payload, dict):
        for field in ("data", "voices", "items"):
            val = payload.get(field)
            if isinstance(val, list):
                return [v for v in val if isinstance(v, dict)]
    return None


def list_voices(
    api_key: Optional[str] = None,
    language: Optional[str] = None,
    query: str = "",
) -> List[Dict[str, Any]]:
    """List Cartesia voices from the API (supporting list or {"data": [...]}) with safe preset fallback."""
    key = _active_api_key(api_key)
    voices: Optional[List[Dict[str, Any]]] = None

    if key:
        try:
            req = urllib.request.Request(
                f"{BASE_URL}/voices",
                headers={
                    "X-API-Key": key,
                    "Cartesia-Version": API_VERSION,
                },
            )
            with urllib.request.urlopen(req, timeout=8) as resp:
                raw = json.loads(resp.read().decode("utf-8"))
                voices = _extract_voices_payload(raw)
        except Exception:
            voices = None

    if voices is None:
        voices = _preset_voice_catalog()

    lang_filter = (language or "").strip().lower()
    lang_prefix = lang_filter.split("-")[0].split("_")[0] if lang_filter else ""
    q_filter = (query or "").strip().lower()

    filtered: List[Dict[str, Any]] = []
    for v in voices:
        if lang_prefix:
            v_lang = str(v.get("language") or "").strip().lower()
            v_lang_prefix = v_lang.split("-")[0].split("_")[0] if v_lang else ""
            if v_lang and v_lang != "multilingual" and v_lang_prefix != lang_prefix:
                continue
        if q_filter:
            hay = " ".join([
                str(v.get("name") or ""),
                str(v.get("description") or ""),
                str(v.get("preset") or ""),
                str(v.get("id") or ""),
            ]).lower()
            if q_filter not in hay:
                continue
        filtered.append(v)

    return filtered


def resolve_voice_id(
    name_or_id: str,
    api_key: Optional[str] = None,
    language: Optional[str] = None,
) -> str:
    """Resolve a preset name, UUID, or API voice name into a Cartesia voice ID with language-aware fallback."""
    custom_env = os.environ.get("CARTESIA_CUSTOM_VOICE_ID", "").strip()
    if custom_env:
        POPULAR_VOICES["custom"] = custom_env

    raw = (name_or_id or "").strip()
    if not raw:
        return _default_voice_for_language(language)

    key = raw.lower()
    if key in POPULAR_VOICES:
        return POPULAR_VOICES[key]
    if len(raw) == 36 and raw.count("-") == 4:
        return raw

    active_key = _active_api_key(api_key)
    if active_key:
        try:
            req = urllib.request.Request(
                f"{BASE_URL}/voices",
                headers={
                    "X-API-Key": active_key,
                    "Cartesia-Version": API_VERSION,
                },
            )
            with urllib.request.urlopen(req, timeout=5) as resp:
                payload = json.loads(resp.read().decode("utf-8"))
                voices = _extract_voices_payload(payload) or []
                lang_prefix = (language or "").strip().lower().split("-")[0].split("_")[0]
                fallback_match: Optional[str] = None
                for v in voices:
                    v_name = str(v.get("name") or "").lower()
                    v_id = v.get("id")
                    if v_id and key in v_name:
                        v_lang = str(v.get("language") or "").lower().split("-")[0]
                        if not lang_prefix or not v_lang or v_lang == lang_prefix:
                            return str(v_id)
                        if fallback_match is None:
                            fallback_match = str(v_id)
                if fallback_match:
                    return fallback_match
        except Exception:
            pass

    # Language-aware fallback (never blindly force Hindi "rohan" on English requests)
    if language:
        return _default_voice_for_language(language)
    if any(tok in key for tok in ("en-", "english", "british", "american", "andrew", "brian", "aria", "emma", "ava")):
        return POPULAR_VOICES["skylar"]
    return POPULAR_VOICES["rohan"]


def resolve_emotions(emotion: Optional[str]) -> List[str]:
    if not emotion:
        return []
    em_clean = emotion.strip().lower()
    if em_clean in EMOTION_MAP:
        return list(EMOTION_MAP[em_clean])
    # Check if raw Cartesia format like "positivity:high" or "anger:low"
    if ":" in em_clean:
        return [em_clean]
    return []


def generate_voiceover(
    transcript: str,
    voice: str = "anuj",
    language: str = "hi",
    emotion: str = "curious",
    output_path: str = "VO.wav",
    model: str = "sonic-3.6",
    sample_rate: int = 48000,
    api_key: Optional[str] = None,
    speed: float = 1.0,
    volume: float = 1.0,
    pronunciation_dict_id: Optional[str] = None,
) -> Dict[str, Any]:
    active_key = _active_api_key(api_key)
    if not active_key:
        raise ValueError("Missing Cartesia API Key. Please provide api_key or set CARTESIA_API_KEY.")

    voice_id = resolve_voice_id(voice, api_key=active_key, language=language)
    voice_dict: Dict[str, Any] = {
        "mode": "id",
        "id": voice_id,
    }
    payload: Dict[str, Any] = {
        "model_id": model,
        "transcript": transcript.strip(),
        "voice": voice_dict,
        "output_format": {
            "container": "wav",
            "encoding": "pcm_s16le",
            "sample_rate": sample_rate,
        },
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
        emotion_tags = [s3_em]
        if pronunciation_dict_id:
            payload["pronunciation_dict_id"] = pronunciation_dict_id
    else:
        emotion_tags = resolve_emotions(emotion)
        if emotion_tags:
            voice_dict["__experimental_controls"] = {
                "emotion": emotion_tags,
            }
    if language:
        payload["language"] = language

    t0 = time.time()
    req = urllib.request.Request(
        f"{BASE_URL}/tts/bytes",
        data=json.dumps(payload).encode("utf-8"),
        headers={
            "X-API-Key": active_key,
            "Cartesia-Version": API_VERSION,
            "Content-Type": "application/json",
        },
    )

    with urllib.request.urlopen(req, timeout=45) as resp:
        audio_bytes = resp.read()

    gen_time = time.time() - t0

    out_dir = os.path.dirname(output_path)
    if out_dir:
        os.makedirs(out_dir, exist_ok=True)
    with open(output_path, "wb") as f:
        f.write(audio_bytes)

    duration = 0.0
    try:
        dur_out = subprocess.run(
            [
                "ffprobe",
                "-v",
                "error",
                "-show_entries",
                "format=duration",
                "-of",
                "default=noprint_wrappers=1:nokey=1",
                output_path,
            ],
            capture_output=True,
            text=True,
        ).stdout.strip()
        duration = float(dur_out)
    except Exception:
        pass

    return {
        "status": "success",
        "output_path": os.path.abspath(output_path),
        "duration_seconds": round(duration, 2),
        "generation_time_seconds": round(gen_time, 2),
        "voice_id": voice_id,
        "voice_name": voice,
        "emotion": emotion,
        "applied_emotion_tags": emotion_tags,
        "model": model,
        "bytes": len(audio_bytes),
    }


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description="Cartesia TTS CLI with Emotion Control")
    parser.add_argument("--text", type=str, help="Text to speak")
    parser.add_argument("--file", type=str, help="Script text file")
    parser.add_argument("--out", type=str, default="VO.wav", help="Output WAV path (default: VO.wav)")
    parser.add_argument(
        "--voice",
        type=str,
        default="rohan",
        help="Voice: rohan, dev, neha, anuj, skylar, mariana (default: rohan)",
    )
    parser.add_argument("--lang", type=str, default="hi", help="Language code (default: hi)")
    parser.add_argument(
        "--emotion",
        type=str,
        default="neutral",
        choices=list(EMOTION_MAP.keys()),
        help="Emotion control",
    )
    parser.add_argument("--model", type=str, default="sonic-3.6", help="Model ID (default: sonic-3.6)")

    args = parser.parse_args()

    text = args.text
    if args.file and os.path.exists(args.file):
        with open(args.file, "r", encoding="utf-8-sig") as f:
            text = f.read()

    if not text:
        print('Error: Please provide --text "..." or --file script.txt')
        sys.exit(1)

    print(f"Generating voiceover via Cartesia ({args.voice}, emotion={args.emotion}, lang={args.lang})...")
    res = generate_voiceover(
        text,
        voice=args.voice,
        language=args.lang,
        emotion=args.emotion,
        output_path=args.out,
        model=args.model,
    )
    print(f"✓ Saved: {res['output_path']}")
    print(
        f"✓ Audio Duration: {res['duration_seconds']}s "
        f"(Generated in {res['generation_time_seconds']}s | Emotion: {args.emotion})"
    )
