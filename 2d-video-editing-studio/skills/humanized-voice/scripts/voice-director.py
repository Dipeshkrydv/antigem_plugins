#!/usr/bin/env python3
"""
voice-director.py — Humanized, Expressive Cartesia Sonic 3.6 Voiceover Engine.

Turns any script (plain text, inline director tags, or beat-by-beat JSON plan) into a
natural, expressive, pronunciation-locked, silence-tightened, -14 LUFS studio voiceover.

Features:
  - Cartesia Sonic 3.6 (Cartesia-Version: 2026-08-14, Authorization: Bearer)
  - Secure API key resolution: --api-key -> $CARTESIA_API_KEY -> workspace .env -> ~/.config/cartesia/env
  - Automatic Hinglish / Hindi / English locale & normalization routing (hi-IN + en-IN for Hinglish)
  - Master Cartesia Pronunciation Dictionary API integration (pronunciation_dict_id) + per-run --pron overrides
  - Beat-by-beat emotional direction (58 official Sonic 3.6 emotions + speed & volume micro-dynamics)
  - Inline director syntax: [curious], [excited speed=1.08], [mysterious vol=0.95], [pause 300ms], [laugh]
  - Automatic Anti-Boring Prosody Guard: audits generated beats via Librosa and auto-retries flat beats
  - Automatic Smart Breath-Aware Silence Removal + Broadcast -14 LUFS Vocal Mastering via voice-polish.py
  - Full voice roster including all user-owned Cartesia clones (deepx, deepesh, deeptech, etc.)

Usage:
  python3 voice-director.py --text "..." --out voiceover.wav --voice kyle --pace reel
  python3 voice-director.py --script-file script.txt --out vo.wav --voice deepx --lang hinglish --pace youtube
  python3 voice-director.py --plan voice-script.json --out vo.wav --voice leo --pace documentary
  python3 voice-director.py --list-voices
"""
from __future__ import annotations

import argparse
import importlib.util
import json
import os
import re
import subprocess
import sys
import tempfile
import time
import urllib.error
import urllib.request
from pathlib import Path
from typing import Any

API_BASE = "https://api.cartesia.ai"
API_VERSION = "2026-08-14"
DEFAULT_MODEL = "sonic-3.6"

SCRIPT_DIR = Path(__file__).resolve().parent
MG_ROOT = SCRIPT_DIR.parents[2]
VOICE_DIR = (MG_ROOT / "audio" / "voice") if (MG_ROOT / "audio" / "voice").is_dir() else (MG_ROOT / "me" / "voice")
PROFILE_FILE = VOICE_DIR / "profile.json"
VOICE_POLISH_SCRIPT = MG_ROOT / "skills" / "voice-polish-silence" / "scripts" / "voice-polish.py"

VALID_EMOTIONS = {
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

EMOTION_ALIASES = {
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

# Boosted upgrade map if a generated beat audits as flat/boring
BORING_UPGRADE_MAP = {
    "neutral": ("curious", 1.05, 1.06),
    "calm": ("contemplative", 0.94, 1.04),
    "content": ("enthusiastic", 1.06, 1.08),
    "contemplative": ("mysterious", 0.92, 1.05),
    "curious": ("amazed", 1.07, 1.08),
    "confident": ("determined", 1.05, 1.10),
    "anticipation": ("excited", 1.09, 1.10),
    "mysterious": ("alarmed", 0.93, 1.07),
    "skeptical": ("sarcastic", 1.04, 1.08),
    "excited": ("enthusiastic", 1.11, 1.12),
    "determined": ("triumphant", 1.06, 1.12),
}

STYLE_PROFILES: dict[str, dict[str, Any]] = {
    "storyteller": {
        "hook_emotion": "curious",
        "body_cycle": ["anticipation", "confident", "amazed", "contemplative", "excited", "curious"],
        "climax_emotion": "amazed",
        "outro_emotion": "confident",
        "base_speed": 1.01,
        "pause_ms": 210,
        "master_preset": "narrator",
    },
    "viral-reel": {
        "hook_emotion": "excited",
        "body_cycle": ["curious", "enthusiastic", "amazed", "determined", "surprised", "confident"],
        "climax_emotion": "triumphant",
        "outro_emotion": "enthusiastic",
        "base_speed": 1.07,
        "pause_ms": 135,
        "master_preset": "punchy-reel",
    },
    "documentary": {
        "hook_emotion": "mysterious",
        "body_cycle": ["contemplative", "curious", "anticipation", "confident", "mysterious", "amazed"],
        "climax_emotion": "determined",
        "outro_emotion": "proud",
        "base_speed": 0.97,
        "pause_ms": 310,
        "master_preset": "warm-doc",
    },
    "tech-explainer": {
        "hook_emotion": "curious",
        "body_cycle": ["confident", "excited", "skeptical", "amazed", "enthusiastic", "determined"],
        "climax_emotion": "enthusiastic",
        "outro_emotion": "confident",
        "base_speed": 1.03,
        "pause_ms": 185,
        "master_preset": "narrator",
    },
    "suspense": {
        "hook_emotion": "mysterious",
        "body_cycle": ["anxious", "mysterious", "skeptical", "alarmed", "anticipation", "determined"],
        "climax_emotion": "surprised",
        "outro_emotion": "mysterious",
        "base_speed": 0.94,
        "pause_ms": 280,
        "master_preset": "warm-doc",
    },
    "warm-host": {
        "hook_emotion": "happy",
        "body_cycle": ["content", "curious", "affectionate", "enthusiastic", "sympathetic", "confident"],
        "climax_emotion": "proud",
        "outro_emotion": "grateful",
        "base_speed": 1.00,
        "pause_ms": 220,
        "master_preset": "narrator",
    },
}

KEEP_ACRONYMS = {
    "AI", "API", "APIS", "SDK", "CLI", "MCP", "LLM", "LLMS", "TTS", "STT", "GPU", "CPU",
    "UI", "UX", "SQL", "NOSQL", "FPS", "LUFS", "GLSL", "WEBGL", "URL", "PDF", "MP4", "WAV",
    "HTML", "CSS", "JS", "TS", "JSON", "YAML", "USA", "UK", "UAE", "NASA", "NATO", "FBI",
    "CIA", "RAW", "ISI", "CEO", "CTO", "CFO", "KPI", "ROI", "GDP", "IPO", "OTP", "ATM",
    "VIP", "DM", "OS", "IOS", "VR", "AR", "XR", "2D", "3D", "4K", "8K", "HD", "RGB", "SFX",
    "BGM", "VO", "CTA", "SAAS", "B2B", "B2C", "AWS", "GCP", "MIT", "IIT", "IIM", "ISRO", "RBI",
}

HINGLISH_HINTS = {
    "aap", "aapka", "aapki", "aapke", "hai", "hain", "nahi", "nahin", "kya", "kaise", "kyun",
    "kyunki", "lekin", "magar", "aur", "bhi", "bahut", "bohot", "dekho", "suno", "samjho",
    "matlab", "toh", "yaar", "dosto", "bhai", "hoga", "hogi", "gaya", "gayi", "karo", "karna",
    "wala", "wali", "wale", "sabse", "sirf", "abhi", "yahan", "wahan", "mera", "meri", "hum",
    "tum", "tumhe", "tumhara", "iske", "iska", "uski", "uska", "ruko", "chalo", "sach", "bilkul",
    "kaafi", "zyada", "jyada", "samay", "waqt", "duniya", "paisa", "paise", "kaam", "baat",
}

FRACTION_WORDS = {
    "1/2": "one half",
    "1/3": "one third",
    "2/3": "two thirds",
    "1/4": "one quarter",
    "3/4": "three quarters",
    "1/5": "one fifth",
    "2/5": "two fifths",
    "3/5": "three fifths",
    "4/5": "four fifths",
}


def _load_voice_polish():
    spec = importlib.util.spec_from_file_location("voice_polish", str(VOICE_POLISH_SCRIPT))
    if not spec or not spec.loader:
        sys.exit(f"voice-director: cannot load voice-polish.py at {VOICE_POLISH_SCRIPT}")
    mod = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(mod)
    return mod


def load_profile() -> dict[str, Any]:
    if PROFILE_FILE.is_file():
        return json.loads(PROFILE_FILE.read_text(encoding="utf-8"))
    return {"model_id": DEFAULT_MODEL, "api_version": API_VERSION, "voices": {}, "defaults": {}}


def load_api_key(explicit: str | None = None) -> str:
    if explicit and explicit.strip():
        return explicit.strip()
    env_val = os.environ.get("CARTESIA_API_KEY", "").strip()
    if env_val:
        return env_val
    for cand in [MG_ROOT / ".env", Path.home() / ".config" / "cartesia" / "env"]:
        if cand.is_file():
            for line in cand.read_text(encoding="utf-8").splitlines():
                line = line.strip()
                if line.startswith("CARTESIA_API_KEY="):
                    val = line.split("=", 1)[1].strip().strip('"').strip("'")
                    if val:
                        return val
    sys.exit("voice-director: missing CARTESIA_API_KEY (pass --api-key, set CARTESIA_API_KEY, or save in ~/.config/cartesia/env)")


def detect_script_language(text: str, requested_lang: str | None = None) -> tuple[str, str]:
    """
    Returns (locale, normalization) optimized for Cartesia Sonic 3.6.
    Handles pure English, pure Devanagari Hindi, Devanagari+English, and Romanized Hinglish.
    """
    req = (requested_lang or "auto").strip().lower()
    if req in ("hinglish", "hi-en", "hi_en", "roman-hi"):
        return "hi-IN", "en-IN"
    if req in ("en-us", "en-gb", "en-in", "en-au", "en-ca"):
        return req[:2] + "-" + req[3:].upper(), "auto"
    if req == "en":
        return "en-US", "auto"
    if req in ("hi", "hi-in"):
        has_devanagari = bool(re.search(r"[\u0900-\u097F]", text))
        return ("hi", "hi-IN") if has_devanagari else ("hi-IN", "en-IN")
    if req and req != "auto":
        return requested_lang.strip(), "auto"

    # Auto-detect from text
    dev_chars = len(re.findall(r"[\u0900-\u097F]", text))
    if dev_chars >= 6:
        return "hi", "hi-IN"

    words = re.findall(r"[a-zA-Z]+", text.lower())
    if words:
        hi_hits = sum(1 for w in words if w in HINGLISH_HINTS)
        if hi_hits >= 2 and (hi_hits / len(words)) >= 0.08:
            return "hi-IN", "en-IN"

    return "en-US", "auto"


def resolve_voice(voice_arg: str, locale: str, profile: dict[str, Any], api_key: str) -> tuple[str, str]:
    """Resolve preset name, 'auto', UUID, or live Cartesia voice name -> (voice_id, display_name)."""
    voices = profile.get("voices", {})
    defaults = profile.get("defaults", {})
    raw = (voice_arg or "auto").strip()
    low = raw.lower()

    if low == "auto":
        if locale.lower().startswith("hi"):
            low = defaults.get("voice_hi", "anuj")
        else:
            low = defaults.get("voice_en", "kyle")

    if low in voices:
        v = voices[low]
        return v["id"], v.get("name", low)

    if re.match(r"^[0-9a-fA-F]{8}-[0-9a-fA-F]{4}-[0-9a-fA-F]{4}-[0-9a-fA-F]{4}-[0-9a-fA-F]{12}$", raw):
        return raw, raw[:8]

    # Live lookup by name on Cartesia account (owned voices first, then general)
    for query in (f"/voices?is_owner=true&q={urllib.request.quote(raw)}", f"/voices?q={urllib.request.quote(raw)}&limit=10"):
        try:
            req = urllib.request.Request(
                f"{API_BASE}{query}",
                headers={"Authorization": f"Bearer {api_key}", "Cartesia-Version": API_VERSION},
            )
            with urllib.request.urlopen(req, timeout=12) as resp:
                res = json.loads(resp.read().decode("utf-8"))
                items = res.get("data", res) if isinstance(res, dict) else res
                for it in items:
                    if low in (it.get("name") or "").lower():
                        return it["id"], it["name"]
        except Exception:
            pass

    fallback_key = defaults.get("voice_hi", "anuj") if locale.lower().startswith("hi") else defaults.get("voice_en", "kyle")
    fb = voices.get(fallback_key, {"id": "c961b81c-a935-4c17-bfb3-ba2239de8c2f", "name": "Kyle"})
    print(f"[voice-director] Voice '{voice_arg}' not found, falling back to {fb['name']}", file=sys.stderr)
    return fb["id"], fb["name"]


def normalize_emotion(em: str | None) -> str:
    if not em:
        return "neutral"
    low = em.strip().lower()
    low = EMOTION_ALIASES.get(low, low)
    return low if low in VALID_EMOTIONS else "curious"


def clean_spoken_text(text: str, extra_prons: dict[str, str] | None = None) -> str:
    """
    Prepares text for Sonic 3.6 so it sounds 100% spoken and never reads markdown,
    misreads hyphenated ranges, or spells out accidentally capitalized words.
    """
    t = text.replace("\r\n", "\n").strip()

    # Preserve valid Sonic tags (<spell>, <break>, <speed>, <volume>, <emotion>, [laughter])
    # Convert shorthand [laugh] -> [laughter]
    t = re.sub(r"\[\s*laugh(?:ter)?\s*\]", "[laughter]", t, flags=re.I)

    # Strip markdown headings, bullets, bold/italic, inline code
    t = re.sub(r"(?m)^\s{0,3}#{1,6}\s+", "", t)
    t = re.sub(r"(?m)^\s*[-*•]\s+", "", t)
    t = re.sub(r"\*\*([^*]+)\*\*", r"\1", t)
    t = re.sub(r"__([^_]+)__", r"\1", t)
    t = re.sub(r"(?<!\*)\*([^*]+)\*(?!\*)", r"\1", t)
    t = re.sub(r"`([^`]+)`", r"\1", t)

    # Fix Sonic 3.6 known range/fraction normalization pitfalls
    t = re.sub(r"\b((?:19|20)\d{2})\s*[-–—]\s*((?:19|20)\d{2})\b", r"\1 to \2", t)
    t = re.sub(r"\$(\d+(?:\.\d+)?)\s*[-–—]\s*\$?(\d+(?:\.\d+)?)\b", r"\1 to \2 dollars", t)
    t = re.sub(r"\b(\d+(?:\.\d+)?)\s*[-–—]\s*(\d+(?:\.\d+)?)\s*%", r"\1 to \2 percent", t)
    for frac, spoken in FRACTION_WORDS.items():
        t = re.sub(rf"(?<!\d){re.escape(frac)}(?!\d)", spoken, t)

    # Fix accidental ALL-CAPS shouting on ordinary words (Sonic spells all-caps letter by letter!)
    # Avoid touching inside <...> tags or <<...>> IPA blocks
    def _fix_caps_segment(seg: str) -> str:
        def _repl(m: re.Match) -> str:
            w = m.group(0)
            if w in KEEP_ACRONYMS or len(w) <= 1:
                return w
            # If short 2-3 letter acronym without vowels (e.g. "BGP", "SSH"), keep uppercase
            if len(w) <= 3 and not re.search(r"[AEIOU]", w):
                return w
            return w.lower()
        return re.sub(r"\b[A-Z]{2,}\b", _repl, seg)

    parts = re.split(r"(<<[^>]+>>|<[^>]+>|\[laughter\])", t)
    for i in range(0, len(parts), 2):
        parts[i] = _fix_caps_segment(parts[i])
    t = "".join(parts)

    # Apply per-run custom pronunciation overrides if provided
    if extra_prons:
        for word, pron in extra_prons.items():
            t = re.sub(rf"\b{re.escape(word)}\b", pron, t, flags=re.I)

    # Collapse excess whitespace
    t = re.sub(r"[ \t]+", " ", t)
    t = re.sub(r"\n{2,}", "\n", t).strip()

    # Ensure terminal punctuation so Sonic closes intonation naturally
    if t and t[-1] not in ".?!।\"'”’)" and not t.endswith("/>") and not t.endswith("[laughter]"):
        t += "."
    return t


def parse_inline_director_script(text: str, style: str = "storyteller") -> list[dict[str, Any]] | None:
    """
    Parse scripts containing inline director tags like:
      [curious] Wait, have you noticed this? [pause 300ms]
      [excited speed=1.08 vol=1.06] Because nobody directs AI voices! [laugh]
      [confident speed=0.95] Here is the exact method.
    Returns None if no inline director tags exist (so auto_direct_beats handles it).
    """
    tag_re = re.compile(
        r"\[(?P<tag>[a-zA-Z_-]+)(?P<attrs>(?:\s+[a-zA-Z0-9_.=-]+)*)\]"
    )
    matches = [m for m in tag_re.finditer(text) if m.group("tag").lower() not in ("laugh", "laughter")]
    if not matches:
        return None

    sp = STYLE_PROFILES.get(style, STYLE_PROFILES["storyteller"])
    beats: list[dict[str, Any]] = []
    cur_emotion = sp["hook_emotion"]
    cur_speed = sp["base_speed"]
    cur_vol = 1.0
    pos = 0

    for m in matches:
        chunk = text[pos : m.start()].strip()
        tag = m.group("tag").lower()
        attrs_raw = (m.group("attrs") or "").strip()

        if chunk:
            beats.append({
                "text": chunk,
                "emotion": cur_emotion,
                "speed": cur_speed,
                "volume": cur_vol,
                "pause_after_ms": sp["pause_ms"],
            })

        if tag in ("pause", "break"):
            ms = sp["pause_ms"]
            pm = re.search(r"(\d+(?:\.\d+)?)\s*(ms|s)?", attrs_raw, re.I)
            if pm:
                val = float(pm.group(1))
                unit = (pm.group(2) or "ms").lower()
                ms = int(round(val * 1000 if unit == "s" else val))
            if beats:
                beats[-1]["pause_after_ms"] = max(60, min(2500, ms))
        else:
            if tag in VALID_EMOTIONS or tag in EMOTION_ALIASES:
                cur_emotion = normalize_emotion(tag)
            for kv in re.finditer(r"(speed|vol|volume|pause)\s*=\s*([0-9.]+)(ms|s)?", attrs_raw, re.I):
                k = kv.group(1).lower()
                v = float(kv.group(2))
                if k == "speed":
                    cur_speed = max(0.6, min(1.5, v))
                elif k in ("vol", "volume"):
                    cur_vol = max(0.5, min(2.0, v))
                elif k == "pause" and beats:
                    unit = (kv.group(3) or "ms").lower()
                    beats[-1]["pause_after_ms"] = int(round(v * 1000 if unit == "s" else v))

        pos = m.end()

    tail = text[pos:].strip()
    if tail:
        beats.append({
            "text": tail,
            "emotion": cur_emotion,
            "speed": cur_speed,
            "volume": cur_vol,
            "pause_after_ms": sp["pause_ms"],
        })

    return [b for b in beats if b["text"].strip()]


def auto_direct_beats(text: str, style: str = "storyteller", pace: str = "youtube") -> list[dict[str, Any]]:
    """
    Automatically directs a plain script into expressive, non-monotone performance beats
    with a genuine 3-act emotional arc, semantic emotion cues, and micro-speed/volume dynamics.
    """
    sp = STYLE_PROFILES.get(style, STYLE_PROFILES["storyteller"])
    base_speed = float(sp["base_speed"])
    if pace == "reel":
        base_speed = min(1.12, base_speed + 0.04)
        base_pause = 140
    elif pace == "tight":
        base_speed = min(1.14, base_speed + 0.06)
        base_pause = 100
    elif pace == "documentary":
        base_speed = max(0.92, base_speed - 0.03)
        base_pause = 300
    else:
        base_pause = int(sp["pause_ms"])

    # Split into paragraphs -> sentences, then group into 1-2 sentence performance beats (~120-260 chars)
    paras = [p.strip() for p in re.split(r"\n\s*\n|\n", text.replace("\r\n", "\n")) if p.strip()]
    raw_beats: list[tuple[str, bool]] = []  # (text, is_para_end)

    for p in paras:
        sents = [s.strip() for s in re.split(r"(?<=[.!?।])\s+", p) if s.strip()]
        buf = ""
        for idx, sent in enumerate(sents):
            is_last_in_para = idx == len(sents) - 1
            # Start a fresh beat on questions, exclamations, or strong contrast openers for genuine shift
            starts_shift = bool(re.match(r"^(but|however|wait|stop|now|here's|here is|so|listen|look|and yet|the secret|lekin|magar|ruko|suno|dekho|par)\b", sent, re.I))
            if buf and (len(buf) + len(sent) > 220 or starts_shift or buf.endswith("?") or buf.endswith("!")):
                raw_beats.append((buf, False))
                buf = sent
            else:
                buf = f"{buf} {sent}".strip() if buf else sent
            if is_last_in_para and buf:
                raw_beats.append((buf, True))
                buf = ""
        if buf:
            raw_beats.append((buf, True))

    if not raw_beats:
        raw_beats = [(text.strip(), True)]

    n = len(raw_beats)
    cycle = sp["body_cycle"]
    beats: list[dict[str, Any]] = []
    prev_em = ""

    for i, (btxt, is_para_end) in enumerate(raw_beats):
        pos_ratio = i / max(1, n - 1) if n > 1 else 0.0
        low = btxt.lower()

        # Infer natural emotion from genuine text cues + 3-act arc
        em = cycle[i % len(cycle)]
        spd = base_speed
        vol = 1.02

        if i == 0:
            em = sp["hook_emotion"]
            spd = round(min(1.14, base_speed + 0.04), 2)
            vol = 1.07
        elif i == n - 1 and n >= 3:
            em = sp["outro_emotion"]
            spd = round(max(0.90, base_speed - 0.04), 2)
            vol = 1.04
        elif "?" in btxt:
            em = "curious"
            spd = round(min(1.10, base_speed + 0.02), 2)
            vol = 1.03
        elif any(k in low for k in ("secret", "hidden", "nobody", "truth", "actually", "wait", "plot twist", "raaz", "sach", "ruko", "lekin", "magar")):
            em = "mysterious" if style in ("documentary", "suspense") else "skeptical"
            spd = round(max(0.89, base_speed - 0.06), 2)
            vol = 0.96
        elif any(k in low for k in ("mistake", "warning", "danger", "never", "wrong", "problem", "fail", "boring", "flat", "galti", "khatra", "bekar")):
            em = "determined" if "never" in low or "stop" in low else "frustrated"
            spd = round(base_speed + 0.02, 2)
            vol = 1.06
        elif "!" in btxt or any(k in low for k in ("10x", "100%", "million", "billion", "crore", "breakthrough", "instant", "insane", "amazing", "kamaal", "zabardast")):
            em = "excited" if pos_ratio < 0.55 else "amazed"
            spd = round(min(1.13, base_speed + 0.06), 2)
            vol = 1.10
        elif 0.62 <= pos_ratio <= 0.85:
            em = sp["climax_emotion"]
            spd = round(base_speed + 0.03, 2)
            vol = 1.09
        elif len(btxt) < 65:
            # Short punchline beat: slow slightly and punch confidently
            em = "confident"
            spd = round(max(0.90, base_speed - 0.05), 2)
            vol = 1.07

        # Avoid repeating identical emotion back-to-back
        if em == prev_em and n > 2:
            alt = cycle[(i + 2) % len(cycle)]
            em = alt if alt != prev_em else ("confident" if prev_em != "confident" else "curious")

        # Gentle natural cadence alternation so consecutive beats never feel metronomic
        if i > 0 and abs(spd - beats[-1]["speed"]) < 0.02:
            spd = round(spd + (0.04 if i % 2 == 1 else -0.04), 2)
        spd = round(max(0.84, min(1.16, spd)), 2)

        pause_ms = int(base_pause * (1.45 if is_para_end else 1.0))
        if "?" in btxt or btxt.endswith("..."):
            pause_ms = int(pause_ms * 1.25)

        beats.append({
            "text": btxt,
            "emotion": normalize_emotion(em),
            "speed": spd,
            "volume": round(max(0.88, min(1.15, vol)), 2),
            "pause_after_ms": min(520, max(80, pause_ms)),
        })
        prev_em = beats[-1]["emotion"]

    return beats


def synthesize_beat(
    transcript: str,
    voice_id: str,
    api_key: str,
    locale: str,
    normalization: str,
    model_id: str,
    emotion: str,
    speed: float,
    volume: float,
    pronunciation_dict_id: str | None = None,
) -> bytes:
    """Call Cartesia POST /tts/bytes (Sonic 3.6, Cartesia-Version: 2026-08-14, Bearer auth)."""
    gen_cfg: dict[str, Any] = {
        "speed": round(max(0.6, min(1.5, float(speed))), 3),
        "volume": round(max(0.5, min(2.0, float(volume))), 3),
    }
    em = normalize_emotion(emotion)
    if em and em != "neutral":
        gen_cfg["emotion"] = em

    payload: dict[str, Any] = {
        "model_id": model_id,
        "transcript": transcript,
        "voice": {"id": voice_id},
        "locale": locale,
        "output_format": {
            "container": "wav",
            "encoding": "pcm_s16le",
            "sample_rate": 44100,
        },
        "generation_config": gen_cfg,
    }
    if normalization and normalization != "auto":
        payload["normalization"] = normalization
    if pronunciation_dict_id:
        payload["pronunciation_dict_id"] = pronunciation_dict_id

    def _post(body_dict: dict[str, Any]) -> bytes:
        req = urllib.request.Request(
            f"{API_BASE}/tts/bytes",
            data=json.dumps(body_dict).encode("utf-8"),
            headers={
                "Authorization": f"Bearer {api_key}",
                "Cartesia-Version": API_VERSION,
                "Content-Type": "application/json",
            },
            method="POST",
        )
        with urllib.request.urlopen(req, timeout=60) as resp:
            return resp.read()

    for attempt in range(3):
        try:
            return _post(payload)
        except urllib.error.HTTPError as e:
            err_body = e.read().decode("utf-8", errors="replace")
            # Retry gracefully on rate limit (429) or transient 5xx
            if e.code in (429, 500, 502, 503, 504) and attempt < 2:
                time.sleep(1.2 * (attempt + 1))
                continue
            # If a voice/locale rejects emotion or pronunciation_dict_id on 400, gracefully retry without it
            if e.code == 400 and "emotion" in payload.get("generation_config", {}):
                payload["generation_config"].pop("emotion", None)
                try:
                    return _post(payload)
                except urllib.error.HTTPError:
                    pass
            sys.exit(f"voice-director: Cartesia HTTP {e.code}: {err_body[:400]}")
        except Exception as e:
            if attempt < 2:
                time.sleep(1.0)
                continue
            sys.exit(f"voice-director: request failed: {e}")
    sys.exit("voice-director: exhausted retries")


def _trim_beat_edges(in_wav: Path, out_wav: Path, pause_after_ms: int) -> float:
    """Trim awkward trailing/leading dead silence on an individual TTS beat cleanly (zero consonant damage!)."""
    af = (
        "silenceremove=start_periods=1:start_duration=0.02:start_threshold=-46dB:detection=rms,"
        "areverse,silenceremove=start_periods=1:start_duration=0.02:start_threshold=-46dB:detection=rms,areverse,"
        "afade=t=in:d=0.005"
    )
    subprocess.run(
        [
            "ffmpeg", "-y", "-loglevel", "error",
            "-i", str(in_wav), "-af", af,
            "-ar", "48000", "-ac", "1", "-c:a", "pcm_s24le",
            str(out_wav),
        ],
        check=True,
    )
    r = subprocess.run(
        ["ffprobe", "-v", "error", "-show_entries", "format=duration", "-of", "csv=p=0", str(out_wav)],
        capture_output=True, text=True, check=True,
    )
    return float(r.stdout.strip() or 0.0)


def _concat_wavs_smooth(wavs: list[Path], pauses_ms: list[int], out_wav: Path, sr: int = 48000) -> list[tuple[float, float]]:
    """
    Level per-beat active speech RMS smoothly (within +-1.5 dB continuity) and stitch beats
    over a continuous subtle -64 dBFS warm studio room-tone bed with raised-cosine fades.
    Returns exact (start_s, end_s) speech spans for each beat.
    """
    import numpy as np
    import soundfile as sf

    arrs: list[np.ndarray] = []
    rms_vals: list[float] = []
    for w in wavs:
        raw = subprocess.run(
            ["ffmpeg", "-v", "error", "-i", str(w), "-vn", "-ac", "1", "-ar", str(sr), "-f", "f32le", "pipe:1"],
            stdout=subprocess.PIPE, check=True,
        ).stdout
        a = np.frombuffer(raw, dtype=np.float32).copy()
        arrs.append(a)
        hop = int(0.010 * sr)
        n_f = len(a) // hop
        if n_f >= 2:
            fr = a[: n_f * hop].reshape(n_f, hop)
            r = np.sqrt(np.mean(fr * fr, axis=1) + 1e-12)
            db_v = 20.0 * np.log10(r)
            act = r[db_v >= float(np.percentile(db_v, 85)) - 18.0]
            rms_vals.append(float(20.0 * np.log10(max(float(np.sqrt(np.mean(act * act))) if len(act) else 1e-5, 1e-6))))
        else:
            rms_vals.append(-22.0)

    med_rms = float(np.median(rms_vals)) if rms_vals else -20.0
    lead_s = 0.04
    total_s = lead_s + sum(len(a) / float(sr) + p / 1000.0 for a, p in zip(arrs, pauses_ms)) + 0.06
    total_n = int(round(total_s * sr))

    # Subtle continuous warm studio room tone (-64 dBFS)
    rng = np.random.default_rng(7719)
    rt = rng.standard_normal(total_n).astype(np.float32)
    freqs = np.fft.rfftfreq(total_n, d=1.0 / sr)
    rt = np.fft.irfft(np.fft.rfft(rt) / np.sqrt(1.0 + (freqs / 420.0) ** 1.5), n=total_n).astype(np.float32)
    rt_rms = float(np.sqrt(np.mean(rt * rt) + 1e-12))
    canvas = (rt / rt_rms) * float(10.0 ** (-64.0 / 20.0))

    spans: list[tuple[float, float]] = []
    cursor_s = lead_s
    fi_n, fo_n = int(0.008 * sr), int(0.012 * sr)

    for a, r_db, p_ms in zip(arrs, rms_vals, pauses_ms):
        # Smooth continuity gain correction (gentle cap so deliberate soft/loud beats still breathe)
        adj_db = max(-3.5, min(3.5, (med_rms - r_db) * 0.72))
        seg = (a * float(10.0 ** (adj_db / 20.0))).astype(np.float32)
        fi = min(fi_n, len(seg) // 4)
        fo = min(fo_n, len(seg) // 4)
        if fi > 1:
            seg[:fi] *= 0.5 * (1.0 - np.cos(np.linspace(0.0, np.pi, fi, dtype=np.float32)))
        if fo > 1:
            seg[-fo:] *= 0.5 * (1.0 + np.cos(np.linspace(0.0, np.pi, fo, dtype=np.float32)))
        s0 = int(round(cursor_s * sr))
        s1 = min(total_n, s0 + len(seg))
        if s1 > s0:
            canvas[s0:s1] += seg[: s1 - s0]
        dur_s = len(seg) / float(sr)
        spans.append((round(cursor_s, 3), round(cursor_s + dur_s, 3)))
        cursor_s += dur_s + (p_ms / 1000.0)

    final_n = min(total_n, int(round((cursor_s + 0.04) * sr)))
    sf.write(str(out_wav), np.clip(canvas[:final_n], -0.99, 0.99), sr, subtype="PCM_24")
    return spans


def list_voices_pretty(profile: dict[str, Any]) -> None:
    voices = profile.get("voices", {})
    by_cat: dict[str, list[tuple[str, dict[str, Any]]]] = {}
    for k, v in voices.items():
        by_cat.setdefault(v.get("category", "other"), []).append((k, v))
    for cat, label in [
        ("user_cloned", "Your Cloned Voices (Cartesia Account)"),
        ("emotive_en", "Top Cartesia Emotive English Voices"),
        ("stable_en", "Stable English Narrator Voices"),
        ("hindi", "Expressive Hindi / Hinglish Voices"),
    ]:
        items = by_cat.get(cat, [])
        if not items:
            continue
        print(f"\n=== {label} ===")
        for key, v in items:
            print(f"  {key:<14} | {v.get('locale', ''):<5} | {v.get('style', '')}")


def main() -> None:
    profile = load_profile()
    defaults = profile.get("defaults", {})

    ap = argparse.ArgumentParser(description="Cartesia Sonic 3.6 Humanized Expressive Voiceover Director.")
    ap.add_argument("--text", default=None, help="Inline script text (plain or with [curious] / [excited speed=1.08] tags)")
    ap.add_argument("--script-file", default=None, help="Path to text script file")
    ap.add_argument("--plan", default=None, help="Path to director-authored beat-by-beat JSON plan")
    ap.add_argument("--out", default=None, help="Output mastered WAV path")
    ap.add_argument("--voice", default="auto", help="Voice preset name (deepx, kyle, leo, maya, anuj, ...), 'auto', or UUID")
    ap.add_argument("--lang", "--locale", dest="lang", default="auto", help="Language/locale (auto, en, en-US, en-GB, en-IN, hi, hi-IN, hinglish)")
    ap.add_argument("--normalization", default=None, help="Override normalization (auto, off, en-IN, hi-IN, en-US)")
    ap.add_argument("--model", default=profile.get("model_id", DEFAULT_MODEL), help="Cartesia model ID (default: sonic-3.6)")
    ap.add_argument("--style", choices=list(STYLE_PROFILES), default="storyteller", help="Director storytelling style preset")
    ap.add_argument("--pace", choices=["tight", "reel", "youtube", "channel-mentor", "podcast", "documentary"], default=defaults.get("pace", "channel-mentor"))
    ap.add_argument("--master-preset", choices=["narrator", "punchy-reel", "warm-doc", "hookrex-mentor", "sm7b-podcast", "cinematic-trailer", "clear-tutorial", "clear-natural", "bedroom-rescue", "raw-clean"], default=None)
    ap.add_argument("--match-profile", default=None, help="Optional Creator Audio DNA JSON profile for EQ/loudness match")
    ap.add_argument("--align-words", action="store_true", help="Run faster-whisper after mastering to save <out>.words.json")
    ap.add_argument("--whisper-model", default="base")
    ap.add_argument("--dict-id", default=None, help="Explicit Cartesia pronunciation_dict_id (defaults to synced studio dict)")
    ap.add_argument("--no-dict", action="store_true", help="Disable pronunciation dictionary for this run")
    ap.add_argument("--pron", action="append", default=[], help="Extra inline pronunciation override 'Word=spoken form' (repeatable)")
    ap.add_argument("--no-auto-direct", action="store_true", help="Disable automatic emotion/speed direction on plain text")
    ap.add_argument("--no-trim", action="store_true", help="Skip smart silence removal")
    ap.add_argument("--no-retry-boring", action="store_true", help="Skip automatic anti-boring retry on flat beats")
    ap.add_argument("--min-score", type=int, default=int(defaults.get("min_expression_score", 54)), help="Minimum beat expressiveness score before auto-retry")
    ap.add_argument("--report", default=None, help="Output JSON report path (default: <out>.voice-report.json)")
    ap.add_argument("--api-key", default=None, help="Cartesia API key (defaults to env / ~/.config/cartesia/env)")
    ap.add_argument("--list-voices", action="store_true", help="List available voices and exit")
    args = ap.parse_args()

    if args.list_voices:
        list_voices_pretty(profile)
        return

    if not args.out:
        sys.exit("voice-director: --out <path.wav> is required")
    if not (args.plan or args.script_file or args.text):
        sys.exit("voice-director: provide --plan, --script-file, or --text")

    api_key = load_api_key(args.api_key)
    vp = _load_voice_polish()

    extra_prons: dict[str, str] = {}
    for p_item in args.pron:
        if "=" in p_item:
            k, v = p_item.split("=", 1)
            extra_prons[k.strip()] = v.strip()

    # Load beats from JSON plan, annotated text, or plain text
    plan_meta: dict[str, Any] = {}
    if args.plan:
        raw_plan = json.loads(Path(args.plan).read_text(encoding="utf-8"))
        if isinstance(raw_plan, list):
            beats = raw_plan
        else:
            plan_meta = raw_plan
            beats = raw_plan.get("beats", [])
        full_text = " ".join(str(b.get("text", "")) for b in beats)
    else:
        raw_text = Path(args.script_file).read_text(encoding="utf-8").strip() if args.script_file else args.text.strip()
        if not raw_text:
            sys.exit("voice-director: input script is empty")
        full_text = raw_text
        parsed = parse_inline_director_script(raw_text, style=args.style)
        if parsed:
            beats = parsed
        elif args.no_auto_direct:
            beats = [{"text": raw_text, "emotion": "neutral", "speed": 1.0, "volume": 1.0, "pause_after_ms": 200}]
        else:
            beats = auto_direct_beats(raw_text, style=args.style, pace=args.pace)

    if not beats:
        sys.exit("voice-director: zero beats to synthesize")

    # Resolve language/locale & normalization
    req_lang = plan_meta.get("locale") or plan_meta.get("language") or args.lang
    default_locale, default_norm = detect_script_language(full_text, req_lang)
    if args.normalization:
        default_norm = args.normalization
    elif plan_meta.get("normalization"):
        default_norm = plan_meta["normalization"]

    # Resolve voice
    req_voice = plan_meta.get("voice") or args.voice
    default_voice_id, default_voice_name = resolve_voice(req_voice, default_locale, profile, api_key)

    # Resolve pronunciation dictionary ID
    dict_id = None
    if not args.no_dict:
        dict_id = args.dict_id or plan_meta.get("pronunciation_dict_id") or profile.get("pronunciation_dict_id")

    master_preset = args.master_preset or plan_meta.get("master_preset") or STYLE_PROFILES[args.style]["master_preset"]
    out_path = Path(args.out).resolve()
    out_path.parent.mkdir(parents=True, exist_ok=True)

    print(
        f"[voice-director] Model={args.model} | Voice={default_voice_name} | Locale={default_locale} "
        f"(norm={default_norm}) | Beats={len(beats)} | Dict={dict_id or 'none'} | Pace={args.pace}"
    )

    beat_logs: list[dict[str, Any]] = []
    with tempfile.TemporaryDirectory() as tmp:
        tmp_dir = Path(tmp)
        beat_wavs: list[Path] = []
        beat_pauses: list[int] = []
        cursor_t = 0.0

        for idx, b in enumerate(beats):
            b_text = clean_spoken_text(str(b.get("text", "")), extra_prons=extra_prons)
            if not b_text:
                continue
            b_em = normalize_emotion(b.get("emotion", "curious"))
            b_spd = float(b.get("speed", STYLE_PROFILES[args.style]["base_speed"]))
            b_vol = float(b.get("volume", 1.02))
            b_pause = int(b.get("pause_after_ms", STYLE_PROFILES[args.style]["pause_ms"]))
            b_loc = b.get("locale") or default_locale
            b_norm = b.get("normalization") or default_norm
            b_vid, b_vname = (
                resolve_voice(b["voice"], b_loc, profile, api_key)
                if b.get("voice")
                else (default_voice_id, default_voice_name)
            )

            raw_bytes = synthesize_beat(
                transcript=b_text,
                voice_id=b_vid,
                api_key=api_key,
                locale=b_loc,
                normalization=b_norm,
                model_id=args.model,
                emotion=b_em,
                speed=b_spd,
                volume=b_vol,
                pronunciation_dict_id=dict_id,
            )
            raw_path = tmp_dir / f"beat_{idx:03d}_raw.wav"
            raw_path.write_bytes(raw_bytes)

            # Anti-boring beat quality check & automatic expressive retry
            retried = False
            beat_score = None
            raw_dur = vp.ffprobe_duration(raw_path)
            if not args.no_retry_boring and raw_dur >= 2.2:
                aud1 = vp.audit_audio(raw_path)
                beat_score = aud1["expression_score"]
                if beat_score < args.min_score:
                    up_em, up_spd, up_vol = BORING_UPGRADE_MAP.get(b_em, ("enthusiastic", 1.07, 1.09))
                    print(
                        f"  [anti-boring] Beat {idx + 1} scored {beat_score}/100 ({b_em}) -> "
                        f"re-directing with {up_em} (speed={up_spd}, vol={up_vol})"
                    )
                    retry_bytes = synthesize_beat(
                        transcript=b_text,
                        voice_id=b_vid,
                        api_key=api_key,
                        locale=b_loc,
                        normalization=b_norm,
                        model_id=args.model,
                        emotion=up_em,
                        speed=up_spd,
                        volume=up_vol,
                        pronunciation_dict_id=dict_id,
                    )
                    retry_path = tmp_dir / f"beat_{idx:03d}_retry.wav"
                    retry_path.write_bytes(retry_bytes)
                    aud2 = vp.audit_audio(retry_path)
                    if aud2["expression_score"] >= beat_score:
                        raw_path = retry_path
                        b_em, b_spd, b_vol = up_em, up_spd, up_vol
                        beat_score = aud2["expression_score"]
                        retried = True
                        print(f"    -> Improved to {beat_score}/100!")

            # Trim outer padding cleanly; intentional breath pause is stitched over studio room tone
            pad_ms = 140 if idx == len(beats) - 1 else b_pause
            clean_beat_path = tmp_dir / f"beat_{idx:03d}_clean.wav"
            beat_dur = _trim_beat_edges(raw_path, clean_beat_path, pause_after_ms=pad_ms)
            beat_wavs.append(clean_beat_path)
            beat_pauses.append(pad_ms)

            beat_logs.append({
                "index": idx + 1,
                "start_est": round(cursor_t, 3),
                "end_est": round(cursor_t + beat_dur, 3),
                "duration": round(beat_dur, 3),
                "voice": b_vname,
                "emotion": b_em,
                "speed": b_spd,
                "volume": b_vol,
                "pause_after_ms": pad_ms,
                "retried_for_expression": retried,
                "beat_expression_score": beat_score,
                "text": b_text,
            })
            cursor_t += beat_dur + (pad_ms / 1000.0)
            print(
                f"  Beat {idx + 1:02d}/{len(beats):02d} [{b_em:<12} spd={b_spd:.2f}] "
                f"({beat_dur:.2f}s) {b_text[:68]}{'...' if len(b_text) > 68 else ''}"
            )

        joined_wav = tmp_dir / "joined_raw.wav"
        spans = _concat_wavs_smooth(beat_wavs, beat_pauses, joined_wav)
        for bl, (s0, s1) in zip(beat_logs, spans):
            bl["start_est"] = s0
            bl["end_est"] = s1

        # Smart silence removal + true 2-pass broadcast mastering + final anti-boring audit
        polish_rep = vp.polish_voice(
            joined_wav,
            out_path,
            pace=args.pace,
            master_preset=master_preset,
            trim=not args.no_trim,
            match_profile=Path(args.match_profile) if args.match_profile else None,
        )

    words_path = None
    if args.align_words:
        wdoc = vp.transcribe_words_fast(out_path, model_size=args.whisper_model, language=default_locale)
        words_path = out_path.with_suffix(".words.json")
        words_path.write_text(json.dumps(wdoc, indent=2, ensure_ascii=False) + "\n", encoding="utf-8")

    final_audit = polish_rep["audit"]
    trim_info = polish_rep.get("trim")
    report = {
        "output": str(out_path),
        "model_id": args.model,
        "api_version": API_VERSION,
        "voice": default_voice_name,
        "voice_id": default_voice_id,
        "locale": default_locale,
        "normalization": default_norm,
        "pronunciation_dict_id": dict_id,
        "style": args.style,
        "pace": args.pace,
        "master_preset": master_preset,
        "duration": polish_rep["master"]["duration"],
        "silence_trim": {
            "enabled": not args.no_trim,
            "removed_sec": trim_info["silence_removed_sec"] if trim_info else 0.0,
            "cuts_count": trim_info["cuts_count"] if trim_info else 0,
        },
        "final_audit": final_audit,
        "beats": beat_logs,
    }
    report_path = Path(args.report) if args.report else out_path.with_suffix(".voice-report.json")
    report_path.write_text(json.dumps(report, indent=2, ensure_ascii=False) + "\n", encoding="utf-8")

    print(f"[voice-director] DONE -> {out_path} ({report['duration']}s)")
    if trim_info:
        print(
            f"[voice-director] Silence trimmed: -{trim_info['silence_removed_sec']}s "
            f"({trim_info['cuts_count']} smooth cut(s), pace={args.pace})"
        )
    print(
        f"[voice-director] Final Human Expression Score: {final_audit['expression_score']}/100 "
        f"({final_audit['verdict']})"
    )
    print(f"[voice-director] Report saved -> {report_path}")


if __name__ == "__main__":
    main()
