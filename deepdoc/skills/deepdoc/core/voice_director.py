"""
Backend Subsystem 7: Multi-Provider Neural Voiceover & Word-Exact VO Match Aligner.

Supports:
  - Cartesia sonic-3.6 (with sonic-2 fallback) via CARTESIA_API_KEY + 13 curated voices + emotions
  - Google AI Studio / Gemini TTS (gemini-3.8-flash-tts / 3.8-flash-lite-tts / 2.5-flash-preview-tts) via GEMINI_API_KEY
  - ElevenLabs TTS (eleven_multilingual_v2 / /with-timestamps character sync) via ELEVENLABS_API_KEY
  - OpenAI TTS (gpt-4o-mini-tts / tts-1-hd) via OPENAI_API_KEY
  - Free edge-tts CLI (+ native WebVTT cue timing capture)
  - Offline macOS `say` / FFmpeg fallback
  - Automatic dead-air silence trimming (silenceremove -36dB)
  - Precision Voiceover Match (`auto` | `match` | `whisper` | `acoustic`):
      * Native ElevenLabs character timestamps
      * SequenceMatcher DP alignment over faster_whisper / whisper tokens
      * edge-tts VTT cue + FFmpeg silencedetect monotonic acoustic speech-span mapping
Outputs:
  - media/audio/voiceover.mp3
  - plans/vo_words.json
"""

from __future__ import annotations

import base64
import difflib
import importlib.util
import json
import os
import re
import shutil
import subprocess
import sys
import tempfile
import urllib.error
import urllib.parse
import urllib.request
from pathlib import Path
from typing import Any, Dict, List, Optional, Tuple

from .platform_env import _linux_total_ram_gb, get_mobile_render_profile, is_android_mobile

VOICE_PROVIDERS: Tuple[str, ...] = (
    "auto", "cartesia", "elevenlabs", "gemini", "google", "openai", "edge", "macos", "custom_audio"
)

_EXPRESSION_CUE_RULES: List[Tuple[Tuple[str, ...], str]] = [
    (("shock", "stunned", "unbelievable", "secret", "hidden", "actually", "truth", "सच", "राज", "हैरान", "चौंका", "असली"), "[shocked disbelief]"),
    (("angry", "furious", "scam", "fraud", "betray", "trap", "रुको", "धोखा", "गुस्सा", "भड़क", "जाल"), "[sharp tense urgency]"),
    (("sad", "lost", "ruin", "destroy", "grief", "cry", "fail", "दुखी", "बर्बाद", "डूब", "हार", "अकेला"), "[heavy sombre tone]"),
    (("imagine", "think", "question", "why", "what if", "क्यों", "सोचो", "सवाल", "क्या"), "[deep intrigued curiosity]"),
    (("grow", "growth", "win", "rise", "million", "billion", "crore", "power", "जीत", "करोड़", "ताकत", "बढ़"), "[rising confident emphasis]"),
]


def strip_expression_tags(text: str) -> str:
    """Remove Google AI Studio style headers, turn labels, angle-bracket vocal cues (<short pause>, <breath>, <sigh>) and legacy [bracket] tags for clean alignment."""
    lines = []
    for ln in str(text or "").splitlines():
        s = ln.strip()
        if not s:
            continue
        if re.match(r"^[=\-]{4,}$", s):
            continue
        if re.match(
            r"^(?:Audio\s+Style\s+Direction|Style\s+Direction|Speaker\s+Style|IMPORTANT|OPTION\s+[AB]|\[Style\s+instructions\s+field\]|\[Script\s*/\s*Text\s+field\]|Turn\s+\d+\s*\|\s*Style|Text\s*:|GOOGLE\s+AI\s+STUDIO)\b",
            s,
            re.IGNORECASE,
        ):
            continue
        lines.append(ln)
    body = " ".join(lines)
    body = re.sub(r"<[^>]{1,42}>", " ", body)
    body = re.sub(r"\[[^\]]{1,48}\]", " ", body)
    return re.sub(r"\s+", " ", body).strip()


def format_google_ai_studio_script(
    script_text: str,
    style_tone: str = "deep",
    language: str = "hinglish",
) -> Dict[str, Any]:
    """
    Format raw script into the OFFICIAL Google AI Studio Speech Playground (Gemini TTS) format:
      - Separate `[Style instructions field]` (NEVER pasted inside the Script box!)
      - Clean `[Script / Text field]` using ONLY official angle-bracket vocal cues
        (`<short pause>`, `<breath>`, `<sigh>`) — strictly ZERO `[square brackets]`
      - Includes BOTH Option A (Single-Turn 1-copy-paste) AND Option B (Multi-Turn per-act style)
    """
    clean_spoken = strip_expression_tags(script_text)
    tone_low = str(style_tone or "deep").lower()
    if tone_low in ("warm", "moral", "emotional", "story", "soulful", "rural"):
        style_instructions = (
            f"warm, soulful, expressive storyteller speaking natural {language}, "
            "calm nostalgia with gentle emotional shifts, authentic conversational cadence, and heartfelt closing warmth"
        )
        turn_styles = [
            "calm, intimate, gentle opening warmth",
            "concerned, slightly heavy, empathetic",
            "quietly determined, warm, hopeful",
            "uplifting, heartfelt, lingering gentle close",
        ]
    elif tone_low in ("deep", "dramatic", "noir", "mystery", "documentary"):
        style_instructions = (
            f"deep, gravelly-warm baritone documentary narrator speaking natural {language}, "
            "measured magnetic intrigue, crisp contrast on twists, intimate lower voice on secrets, and authoritative depth on revelations"
        )
        turn_styles = [
            "low, magnetic, calm documentary intrigue",
            "focused, escalating tension, crisp articulation",
            "urgent, gripping, intense revelation",
            "measured, reflective, resonant closing authority",
        ]
    else:
        style_instructions = (
            f"expressive, warm, articulate storyteller speaking natural {language} "
            "with crisp emotional contrast, clear emphasis on key moments, and natural breathing rhythm"
        )
        turn_styles = [
            "engaging, clear, natural opening warmth",
            "curious, building momentum, expressive cadence",
            "dramatic, focused turning-point energy",
            "warm, confident, memorable closing takeaway",
        ]

    raw_sentences = [s.strip() for s in re.split(r"(?<=[.!?।])\s+", clean_spoken) if s.strip()]
    if not raw_sentences:
        raw_sentences = [clean_spoken]

    tagged_sentences: List[str] = []
    tag_count = 0
    for idx, sent in enumerate(raw_sentences):
        low = sent.lower()
        prefix = ""
        if idx > 0 and any(k in low for k in ("sad", "lost", "sookh", "pyaas", "taras", "dukh", "grief", "ruin", "bina", "khatam", "बर्बाद", "दुख", "प्यास", "अकेला")):
            prefix = "<sigh> "
            tag_count += 1
        suffix = ""
        if idx < len(raw_sentences) - 1:
            if (idx + 1) % 3 == 0:
                suffix = " <breath>"
                tag_count += 1
            elif sent.endswith("?") or "..." in sent or idx % 2 == 0:
                suffix = " <short pause>"
                tag_count += 1
        tagged_sentences.append(f"{prefix}{sent}{suffix}".strip())

    # Group into natural 3-sentence paragraphs for readability in Single-Turn mode
    paragraphs: List[str] = []
    for i in range(0, len(tagged_sentences), 3):
        paragraphs.append(" ".join(tagged_sentences[i : i + 3]))
    single_turn_script = "\n\n".join(paragraphs)

    # Split into up to 4 emotional turns for Multi-Turn mode
    turn_count = min(4, max(1, len(raw_sentences)))
    chunk_sz = max(1, (len(tagged_sentences) + turn_count - 1) // turn_count)
    multi_turn_blocks: List[str] = []
    for ti in range(turn_count):
        seg = tagged_sentences[ti * chunk_sz : (ti + 1) * chunk_sz]
        if not seg:
            continue
        t_style = turn_styles[min(ti, len(turn_styles) - 1)]
        multi_turn_blocks.append(f"Turn {ti + 1} | Style: {t_style}\nText:\n{' '.join(seg)}")

    formatted_script = "\n".join([
        "====================================================================",
        "GOOGLE AI STUDIO SPEECH PLAYGROUND (Gemini TTS Official Format)",
        "====================================================================",
        "",
        "IMPORTANT:",
        "- Paste Style instructions ONLY in the separate \"Style\" / \"Style instructions\" field (NEVER inside the Script box).",
        "- Paste ONLY the spoken text + angle-bracket vocal cues (<short pause>, <breath>, <sigh>) in the Script box. Never use [square brackets].",
        "",
        "--------------------------------------------------------------------",
        "OPTION A: SINGLE-TURN (1 Copy-Paste — Recommended)",
        "--------------------------------------------------------------------",
        "[Style instructions field]:",
        style_instructions,
        "",
        "[Script / Text field]:",
        single_turn_script,
        "",
        "--------------------------------------------------------------------",
        "OPTION B: MULTI-TURN (Per-Act Style Metadata for Max Emotion)",
        "--------------------------------------------------------------------",
        "\n\n".join(multi_turn_blocks),
    ])

    return {
        "schema": "video-project-aistudio-script/v2",
        "style_tone": style_tone,
        "language": language,
        "style_instructions": style_instructions,
        "style_header": style_instructions,
        "script_box_text": single_turn_script,
        "formatted_script": formatted_script,
        "clean_spoken_script": clean_spoken,
        "tag_count": tag_count,
        "uses_square_brackets": False,
        "silence_removal_suggestion": (
            "Recommended: keep silence removal enabled when ingesting the Google AI Studio WAV/MP3 "
            "(`silenceremove` runs automatically on `--input-audio` unless `--no-trim-silence` is passed)."
        ),
    }

CARTESIA_VOICES: Dict[str, Dict[str, str]] = {
    "anuj": {"id": "7e8cb11d-37af-476b-ab8f-25da99b18644", "lang": "hi", "desc": "Hindi/Hinglish documentary narrator"},
    "rohan": {"id": "4877b818-c7fe-4c89-b1cf-eadf8e23da72", "lang": "hi", "desc": "Hindi steady communicator"},
    "dev": {"id": "910fb75e-1d20-4840-ac63-ac6b26a71bdc", "lang": "hi", "desc": "Hindi friendly host"},
    "neha": {"id": "47f3bbb1-e98f-4e0c-92c5-5f0325e1e206", "lang": "hi", "desc": "Hindi clear female narrator"},
    "siya": {"id": "4459a9a5-69d6-4680-b970-e13dc51845b6", "lang": "hi", "desc": "Bright conversationalist"},
    "sana": {"id": "e6b71342-48f1-4c70-a13a-d197b176ff24", "lang": "hi", "desc": "Warm explainer voice"},
    "varun": {"id": "4cd9f881-58f7-4969-876a-00983214c362", "lang": "hi", "desc": "Investigative narrator"},
    "sneha": {"id": "6b02ffe5-e3cb-48c0-a023-c72f85953375", "lang": "hi", "desc": "Empathetic storyteller"},
    "kavya": {"id": "ce45ddca-5f4b-4047-ada3-3fce2bc78acd", "lang": "hi", "desc": "Clear documentary briefing"},
    "skylar": {"id": "db6b0ed5-d5d3-463d-ae85-518a07d3c2b4", "lang": "en", "desc": "English friendly documentary guide"},
    "mariana": {"id": "ae823354-f9be-4aef-8543-f569644136b4", "lang": "en", "desc": "Multilingual nurturing narrator"},
    "barbershop": {"id": "a0e99841-438c-4a64-b679-ae501e7d6091", "lang": "en", "desc": "English authoritative baritone"},
    "british": {"id": "79a125e8-cd45-4c13-8a67-188112f4dd22", "lang": "en", "desc": "British documentary narrator"},
}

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

EDGE_VOICES: Dict[str, str] = {
    "hindi": "hi-IN-MadhurNeural",
    "hinglish": "hi-IN-MadhurNeural",
    "english": "en-US-AndrewMultilingualNeural",
    "nepali": "ne-NP-SagarNeural",
}

GEMINI_VOICES: Dict[str, str] = {
    "charon": "Charon",
    "kore": "Kore",
    "puck": "Puck",
    "fenrir": "Fenrir",
    "aoede": "Aoede",
    "zephyr": "Zephyr",
    "leda": "Leda",
    "orus": "Orus",
    # Documentary narrator alias mappings
    "anuj": "Charon",
    "varun": "Fenrir",
    "rohan": "Puck",
    "dev": "Puck",
    "neha": "Kore",
    "kavya": "Aoede",
    "siya": "Leda",
    "sana": "Zephyr",
    "sneha": "Aoede",
    "skylar": "Zephyr",
    "mariana": "Aoede",
    "barbershop": "Orus",
    "british": "Orus",
}

ELEVENLABS_VOICES: Dict[str, str] = {
    "adam": "pNInz6obpgDQGcFmaJgB",
    "antoni": "ErXwobaYiN019PkySvjV",
    "josh": "TxGEqnHWrfWFTfGW9XjX",
    "rachel": "21m00Tcm4TlvDq8ikWAM",
    "bella": "EXAVITQu4vr4xnSDxMaL",
    "domi": "AZnzlk1XvdvUeBnXmlld",
    "daniel": "onwK4e9ZLuTAKqWW03F9",
    "charlie": "IKne3meq5aSn9XLyUdCD",
    "george": "JBFqnCBsd6RMkjVDRZzb",
    # Documentary persona defaults (multilingual_v2 handles Hindi/Hinglish/English cleanly)
    "anuj": "pNInz6obpgDQGcFmaJgB",
    "varun": "JBFqnCBsd6RMkjVDRZzb",
    "rohan": "TxGEqnHWrfWFTfGW9XjX",
    "dev": "IKne3meq5aSn9XLyUdCD",
    "neha": "21m00Tcm4TlvDq8ikWAM",
    "kavya": "EXAVITQu4vr4xnSDxMaL",
    "siya": "AZnzlk1XvdvUeBnXmlld",
    "sana": "21m00Tcm4TlvDq8ikWAM",
    "sneha": "EXAVITQu4vr4xnSDxMaL",
    "skylar": "ErXwobaYiN019PkySvjV",
    "mariana": "21m00Tcm4TlvDq8ikWAM",
    "barbershop": "JBFqnCBsd6RMkjVDRZzb",
    "british": "onwK4e9ZLuTAKqWW03F9",
}

OPENAI_VOICES: Dict[str, str] = {
    "alloy": "alloy",
    "ash": "ash",
    "ballad": "ballad",
    "coral": "coral",
    "echo": "echo",
    "fable": "fable",
    "onyx": "onyx",
    "nova": "nova",
    "sage": "sage",
    "shimmer": "shimmer",
    "verse": "verse",
    # Alias mappings
    "anuj": "onyx",
    "varun": "ash",
    "rohan": "echo",
    "dev": "verse",
    "neha": "nova",
    "kavya": "shimmer",
    "siya": "coral",
    "sana": "sage",
    "sneha": "ballad",
    "skylar": "alloy",
    "mariana": "nova",
    "barbershop": "onyx",
    "british": "fable",
}


def get_voice_provider_status() -> Dict[str, Any]:
    return {
        "cartesia": {"configured": bool(os.environ.get("CARTESIA_API_KEY", "").strip()), "models": ["sonic-3.6", "sonic-2"], "voices": list(CARTESIA_VOICES.keys())},
        "gemini": {"configured": bool((os.environ.get("GEMINI_API_KEY") or os.environ.get("GOOGLE_AI_STUDIO_API_KEY") or os.environ.get("GOOGLE_API_KEY") or "").strip()), "models": ["gemini-3.8-flash-tts", "gemini-3.8-flash-lite-tts", "gemini-2.5-flash-preview-tts"], "voices": ["Charon", "Kore", "Puck", "Fenrir", "Aoede", "Zephyr", "Leda", "Orus"]},
        "elevenlabs": {"configured": bool((os.environ.get("ELEVENLABS_API_KEY") or os.environ.get("XI_API_KEY") or "").strip()), "models": ["eleven_multilingual_v2", "eleven_flash_v2_5"], "voices": list(ELEVENLABS_VOICES.keys())[:9]},
        "openai": {"configured": bool(os.environ.get("OPENAI_API_KEY", "").strip()), "models": ["gpt-4o-mini-tts", "tts-1-hd"], "voices": list(OPENAI_VOICES.keys())[:11]},
        "edge_tts": {"configured": bool(shutil.which("edge-tts") or importlib.util.find_spec("edge_tts")), "models": ["edge-neural"], "voices": list(EDGE_VOICES.values())},
        "macos_say": {"configured": bool(shutil.which("say")), "models": ["system-say"], "voices": ["default", "Lekha"]},
    }


def probe_audio_duration(audio_path: Path) -> float:
    ffprobe = shutil.which("ffprobe")
    if not ffprobe or not audio_path.exists():
        return 0.0
    res = subprocess.run(
        [ffprobe, "-v", "error", "-show_entries", "format=duration", "-of", "default=nw=1:nk=1", str(audio_path)],
        capture_output=True,
        text=True,
        encoding="utf-8",
        errors="replace",
    )
    try:
        return max(0.0, float(res.stdout.strip()))
    except ValueError:
        return 0.0


def _trim_dead_air_inplace(audio_path: Path) -> Tuple[float, float]:
    """Trim leading and trailing silence (-36dB) so Frame 0 starts cleanly on speech attack.
    Returns (trimmed_duration_sec, leading_silence_removed_sec)."""
    ffmpeg_bin = shutil.which("ffmpeg")
    if not ffmpeg_bin or not audio_path.exists():
        dur = probe_audio_duration(audio_path)
        return dur, 0.0

    # Measure leading silence first so provider-returned character timestamps stay synced cleanly
    lead_trim = 0.0
    probe_sil = subprocess.run(
        [ffmpeg_bin, "-y", "-i", str(audio_path), "-af", "silencedetect=noise=-36dB:d=0.04", "-f", "null", "-"],
        stdout=subprocess.DEVNULL,
        stderr=subprocess.PIPE,
        text=True,
    )
    m_lead = re.search(r"silence_start:\s*0(?:\.0+)?\b.*?silence_end:\s*([\d.]+)", probe_sil.stderr, re.DOTALL)
    if m_lead:
        try:
            lead_trim = max(0.0, float(m_lead.group(1)))
        except ValueError:
            lead_trim = 0.0

    tmp_out = audio_path.with_suffix(".trimmed.mp3")
    flt = "silenceremove=start_periods=1:start_duration=0.02:start_threshold=-36dB,areverse,silenceremove=start_periods=1:start_duration=0.02:start_threshold=-36dB,areverse"
    r = subprocess.run(
        [ffmpeg_bin, "-y", "-i", str(audio_path), "-af", flt, "-c:a", "libmp3lame", "-b:a", "192k", str(tmp_out)],
        stdout=subprocess.DEVNULL,
        stderr=subprocess.PIPE,
        text=True,
    )
    if r.returncode == 0 and tmp_out.exists() and tmp_out.stat().st_size > 1000:
        tmp_out.replace(audio_path)
    elif tmp_out.exists():
        tmp_out.unlink()
        lead_trim = 0.0
    return probe_audio_duration(audio_path), lead_trim


def _detect_acoustic_speech_spans(audio_path: Path, total_dur: float) -> List[Tuple[float, float]]:
    """Detect real spoken intervals using FFmpeg silencedetect."""
    ffmpeg_bin = shutil.which("ffmpeg")
    if not ffmpeg_bin or not audio_path.exists() or total_dur <= 0:
        return [(0.0, max(0.5, total_dur))]
    res = subprocess.run(
        [ffmpeg_bin, "-y", "-i", str(audio_path), "-af", "silencedetect=noise=-30dB:d=0.18", "-f", "null", "-"],
        stdout=subprocess.DEVNULL,
        stderr=subprocess.PIPE,
        text=True,
    )
    sil_starts = [float(x) for x in re.findall(r"silence_start:\s*([\d.]+)", res.stderr)]
    sil_ends = [float(x) for x in re.findall(r"silence_end:\s*([\d.]+)", res.stderr)]
    pauses = list(zip(sil_starts, sil_ends))
    if not pauses:
        return [(0.0, total_dur)]

    spans: List[Tuple[float, float]] = []
    cursor = 0.0
    for st, en in pauses:
        if st > cursor + 0.12:
            spans.append((cursor, min(total_dur, st)))
        cursor = max(cursor, en)
    if total_dur > cursor + 0.12:
        spans.append((cursor, total_dur))
    return spans or [(0.0, total_dur)]


def _parse_vtt_spans(vtt_path: Path, lead_trim: float = 0.0, total_dur: float = 0.0) -> List[Tuple[float, float]]:
    """Parse edge-tts WebVTT cue intervals adjusted for trimmed leading silence."""
    if not vtt_path.exists():
        return []
    raw = vtt_path.read_text(encoding="utf-8", errors="ignore")
    spans: List[Tuple[float, float]] = []
    ts_re = re.compile(r"(?:(\d{2}):)?(\d{2}):(\d{2})[.,](\d{3})\s*-->\s*(?:(\d{2}):)?(\d{2}):(\d{2})[.,](\d{3})")
    for m in ts_re.finditer(raw):
        sh, sm, ss, sms = int(m.group(1) or 0), int(m.group(2)), int(m.group(3)), int(m.group(4))
        eh, em, es, ems = int(m.group(5) or 0), int(m.group(6)), int(m.group(7)), int(m.group(8))
        st = max(0.0, sh * 3600 + sm * 60 + ss + sms / 1000.0 - lead_trim)
        en = max(st + 0.08, eh * 3600 + em * 60 + es + ems / 1000.0 - lead_trim)
        if total_dur > 0:
            en = min(total_dur, en)
            if st >= total_dur:
                continue
        if spans and st < spans[-1][1] + 0.04:
            spans[-1] = (spans[-1][0], max(spans[-1][1], en))
        else:
            spans.append((st, en))
    return spans


def _token_weights(tokens: List[str]) -> List[float]:
    weights: List[float] = []
    for tok in tokens:
        base = max(2.0, float(len(re.sub(r"[^\w]", "", tok)) or len(tok)))
        if tok.endswith((".", "!", "?", "।")):
            base += 3.5
        elif tok.endswith((",", ";", ":", "—")):
            base += 1.8
        weights.append(base)
    return weights


_DEV_PHONETIC_MAP: Dict[str, str] = {
    "अ": "a", "आ": "a", "ा": "a", "ऑ": "o", "ॉ": "o",
    "इ": "i", "ई": "i", "ि": "i", "ी": "i",
    "उ": "u", "ऊ": "u", "ु": "u", "ू": "u",
    "ए": "e", "ऐ": "e", "े": "e", "ै": "e", "ऍ": "e", "ॅ": "e",
    "ओ": "o", "औ": "o", "ो": "o", "ौ": "o",
    "ऋ": "ri", "ृ": "ri",
    "क": "k", "ख": "k", "क़": "k",
    "ग": "g", "घ": "g", "ग़": "g",
    "ङ": "n", "च": "c", "छ": "c",
    "ज": "j", "झ": "j", "ज़": "j", "ञ": "n",
    "ट": "t", "ठ": "t", "त": "t", "थ": "t",
    "ड": "d", "ढ": "d", "द": "d", "ध": "d", "ड़": "r", "ढ़": "r",
    "ण": "n", "न": "n", "ऩ": "n",
    "प": "p", "फ": "p", "फ़": "p",
    "ब": "b", "भ": "b", "म": "m",
    "य": "y", "र": "r", "ऱ": "r", "ल": "l", "ळ": "l", "व": "v",
    "श": "s", "ष": "s", "स": "s", "ह": "h",
    "ं": "n", "ँ": "n", "ः": "h", "्": "", "़": "",
    "०": "0", "१": "1", "२": "2", "३": "3", "४": "4",
    "५": "5", "६": "6", "७": "7", "८": "8", "९": "9",
}

_NUMBER_EQUIV_MAP: Dict[str, str] = {
    "0": "0", "zero": "0", "shunya": "0", "suny": "0",
    "1": "1", "ek": "1", "one": "1", "2": "2", "do": "2", "two": "2",
    "3": "3", "tin": "3", "three": "3", "4": "4", "cr": "4", "four": "4",
    "5": "5", "pnc": "5", "five": "5", "7": "7", "sat": "7", "seven": "7",
    "10": "10", "ds": "10", "ten": "10", "80": "80", "asi": "80", "asti": "80",
    "100": "100", "sau": "100", "su": "100", "hundred": "100",
    "199": "199", "1000": "1000", "hjr": "1000", "thousand": "1000",
    "16000": "16000", "sola": "16", "16": "16",
    "%": "prtst", "prtst": "prtst", "percent": "prtst", "prtisat": "prtst",
}


def _phonetic_skeleton(token: str) -> str:
    """Normalize Latin/Devanagari tokens to a compact cross-script consonant skeleton for alignment."""
    raw = str(token or "").strip().lower()
    raw = re.sub(r"[₹$]", "", raw).replace("%", " percent ")
    raw = re.sub(r"[,._'\"`!?।|():;\[\]{}<>—–\-/\\]+", "", raw)
    if not raw:
        return ""
    if raw == "सौ":
        return "100"
    if raw in _NUMBER_EQUIV_MAP:
        return _NUMBER_EQUIV_MAP[raw]

    out_chars: List[str] = []
    i = 0
    while i < len(raw):
        ch = raw[i]
        nxt = raw[i + 1] if i + 1 < len(raw) else ""
        if ch in ("क", "त", "ज", "श") and nxt == "्" and i + 2 < len(raw):
            tri = raw[i : i + 3]
            if tri == "क्ष":
                out_chars.append("ks")
                i += 3
                continue
            if tri == "त्र":
                out_chars.append("tr")
                i += 3
                continue
            if tri == "ज्ञ":
                out_chars.append("gy")
                i += 3
                continue
            if tri == "श्र":
                out_chars.append("sr")
                i += 3
                continue
        if ch in _DEV_PHONETIC_MAP:
            out_chars.append(_DEV_PHONETIC_MAP[ch])
        elif "a" <= ch <= "z" or "0" <= ch <= "9":
            out_chars.append(ch)
        i += 1

    text = "".join(out_chars)
    if not text:
        return ""
    text = text.replace("ph", "p").replace("f", "p").replace("w", "v").replace("z", "j").replace("q", "k").replace("x", "ks")
    text = re.sub(r"c(?=[eiy])", "s", text)
    text = text.replace("ch", "c").replace("sh", "s").replace("c", "k")
    text = re.sub(r"([bcdfghjklmnpqrstvwxyz])h", r"\1", text)
    text = re.sub(r"([a-z])\1+", r"\1", text)
    if text in _NUMBER_EQUIV_MAP:
        return _NUMBER_EQUIV_MAP[text]
    if len(text) <= 2:
        return text
    # Preserve initial vowel/char while dropping weak medial vowels so ASR vowel drift aligns cleanly.
    skel = text[0] + re.sub(r"[aeiou]", "", text[1:])
    skel = re.sub(r"([a-z])\1+", r"\1", skel)
    return _NUMBER_EQUIV_MAP.get(skel, skel or text)


def _phonetic_sim(a: str, b: str) -> float:
    if not a or not b:
        return 0.0
    if a == b:
        return 1.0
    if len(a) == 1 and len(b) == 1:
        return 0.0
    return difflib.SequenceMatcher(None, a, b, autojunk=False).ratio()


def _infer_whisper_language(language: str, script_text: str) -> Optional[str]:
    low = str(language or "").strip().lower()
    if low in ("hi", "hindi", "hinglish"):
        return "hi"
    if low in ("en", "english"):
        return "en"
    if low in ("es", "spanish"):
        return "es"
    if low in ("fr", "french"):
        return "fr"
    if low in ("de", "german"):
        return "de"
    if low in ("pt", "portuguese"):
        return "pt"
    if low in ("ja", "japanese"):
        return "ja"
    dev_count = len(re.findall(r"[\u0900-\u097f]", script_text or ""))
    latin_count = len(re.findall(r"[A-Za-z]", script_text or ""))
    if dev_count >= max(8, int((dev_count + latin_count) * 0.25)):
        return "hi"
    if latin_count >= 12 and dev_count == 0:
        return "en"
    return None


def _intersect_speech_spans(t_left: float, t_right: float, spans: Optional[List[Tuple[float, float]]]) -> List[Tuple[float, float]]:
    if not spans or t_right <= t_left:
        return []
    clipped: List[Tuple[float, float]] = []
    for st, en in spans:
        a = max(t_left, float(st))
        b = min(t_right, float(en))
        if b - a >= 0.04:
            clipped.append((a, b))
    return clipped


def _align_local_gap_dp(
    ref_skels: List[str],
    asr_skels: List[str],
    asr_words: List[Tuple[str, float, float]],
    i1: int,
    i2: int,
    j1: int,
    j2: int,
    tokens: List[str],
    assigned: List[Optional[Tuple[float, float]]],
) -> int:
    """Weighted DP supporting 1-1, 1-2 (split ASR compound), and 2-1 (merged ASR tokens) within a gap."""
    m = i2 - i1
    n = j2 - j1
    if m <= 0 or n <= 0:
        return 0
    if m * n > 4200:
        return 0

    neg_inf = -1e9
    dp = [[neg_inf] * (n + 1) for _ in range(m + 1)]
    bt: List[List[Optional[Tuple[int, int, str]]]] = [[None] * (n + 1) for _ in range(m + 1)]
    dp[0][0] = 0.0
    for i in range(1, m + 1):
        dp[i][0] = dp[i - 1][0] - 0.12
        bt[i][0] = (i - 1, 0, "skip_ref")
    for j in range(1, n + 1):
        dp[0][j] = dp[0][j - 1] - 0.08
        bt[0][j] = (0, j - 1, "skip_asr")

    for i in range(1, m + 1):
        r1 = ref_skels[i1 + i - 1]
        r2 = (ref_skels[i1 + i - 2] + r1) if i >= 2 else ""
        for j in range(1, n + 1):
            a1 = asr_skels[j1 + j - 1]
            # 1) skip ref / skip asr
            cand = dp[i - 1][j] - 0.12
            best = (cand, (i - 1, j, "skip_ref"))
            cand_a = dp[i][j - 1] - 0.08
            if cand_a > best[0]:
                best = (cand_a, (i, j - 1, "skip_asr"))
            # 2) 1-to-1 match
            sim11 = _phonetic_sim(r1, a1)
            if sim11 >= 0.50:
                score11 = dp[i - 1][j - 1] + (sim11 * 1.4)
                if score11 > best[0]:
                    best = (score11, (i - 1, j - 1, "m11"))
            # 3) 1-to-2 match (script word split into 2 ASR tokens, e.g. मनोविज्ञान -> मनो + विग्यान)
            if j >= 2:
                a12 = asr_skels[j1 + j - 2] + a1
                sim12 = _phonetic_sim(r1, a12)
                if sim12 >= 0.66:
                    score12 = dp[i - 1][j - 2] + (sim12 * 1.8)
                    if score12 > best[0]:
                        best = (score12, (i - 1, j - 2, "m12"))
            # 4) 2-to-1 match (2 script words merged into 1 ASR token, e.g. सो + जाता -> सोजाता)
            if i >= 2:
                sim21 = _phonetic_sim(r2, a1)
                if sim21 >= 0.66:
                    score21 = dp[i - 2][j - 1] + (sim21 * 1.8)
                    if score21 > best[0]:
                        best = (score21, (i - 2, j - 1, "m21"))
            dp[i][j], bt[i][j] = best

    matched = 0
    ci, cj = m, n
    while ci > 0 or cj > 0:
        step = bt[ci][cj]
        if step is None:
            break
        pi, pj, op = step
        if op == "m11":
            _, st, en = asr_words[j1 + cj - 1]
            assigned[i1 + ci - 1] = (st, max(st + 0.05, en))
            matched += 1
        elif op == "m12":
            st = asr_words[j1 + cj - 2][1]
            en = max(st + 0.08, asr_words[j1 + cj - 1][2])
            assigned[i1 + ci - 1] = (st, en)
            matched += 1
        elif op == "m21":
            _, st, en = asr_words[j1 + cj - 1]
            en = max(st + 0.08, en)
            sub_w = _token_weights(tokens[i1 + ci - 2 : i1 + ci])
            w_sum = sum(sub_w) or 1.0
            mid = st + (en - st) * (sub_w[0] / w_sum)
            assigned[i1 + ci - 2] = (st, max(st + 0.04, mid))
            assigned[i1 + ci - 1] = (mid, max(mid + 0.04, en))
            matched += 2
        ci, cj = pi, pj
    return matched


def _align_tokens_dp_with_stats(
    tokens: List[str],
    asr_words: List[Tuple[str, float, float]],
    total_dur: float,
    speech_spans: Optional[List[Tuple[float, float]]] = None,
) -> Tuple[List[Dict[str, Any]], float]:
    """Align script tokens against ASR words via cross-script phonetic anchoring + local 1:2/2:1 DP + acoustic gaps."""
    if not tokens:
        return [], 0.0
    ref_skels = [_phonetic_skeleton(t) for t in tokens]
    asr_skels = [_phonetic_skeleton(w) for w, _, _ in asr_words]
    sm = difflib.SequenceMatcher(None, ref_skels, asr_skels, autojunk=False)

    assigned: List[Optional[Tuple[float, float]]] = [None] * len(tokens)
    matched_tokens = 0
    raw_opcodes = sm.get_opcodes()
    # Keep multi-token anchors or distinctive content words; demote lonely short function words (e.g. 'k','h','m') into local DP windows so they cannot jump sentences.
    anchors: List[Tuple[int, int, int, int]] = []
    for tag, i1, i2, j1, j2 in raw_opcodes:
        if tag != "equal":
            continue
        is_lone_short = (i2 - i1 == 1) and (len(ref_skels[i1]) <= 2)
        if not is_lone_short:
            anchors.append((i1, i2, j1, j2))

    last_i = 0
    last_j = 0
    for i1, i2, j1, j2 in [*anchors, (len(tokens), len(tokens), len(asr_words), len(asr_words))]:
        if i1 > last_i and j1 > last_j:
            matched_tokens += _align_local_gap_dp(
                ref_skels, asr_skels, asr_words, last_i, i1, last_j, j1, tokens, assigned
            )
        for k in range(i2 - i1):
            _, st, en = asr_words[j1 + k]
            if ref_skels[i1 + k]:
                matched_tokens += 1
            assigned[i1 + k] = (st, max(st + 0.05, en))
        last_i = i2
        last_j = j2

    # Fill unmapped gaps using acoustic speech intervals inside [t_left, t_right] so breath pauses stay intact.
    n = len(tokens)
    i = 0
    while i < n:
        if assigned[i] is not None:
            i += 1
            continue
        gap_start = i
        while i < n and assigned[i] is None:
            i += 1
        gap_end = i
        t_left = assigned[gap_start - 1][1] if gap_start > 0 else 0.0
        t_right = assigned[gap_end][0] if gap_end < n else max(t_left + 0.25, total_dur or t_left + 0.25)
        if t_right <= t_left:
            t_right = t_left + 0.06 * (gap_end - gap_start)

        weights = _token_weights(tokens[gap_start:gap_end])
        w_sum = sum(weights) or 1.0
        sub_spans = _intersect_speech_spans(t_left, t_right, speech_spans)
        if sub_spans and sum(en - st for st, en in sub_spans) >= max(0.08, 0.10 * (gap_end - gap_start)):
            total_sub = sum(max(0.04, en - st) for st, en in sub_spans)
            cum = 0.0
            for k, wt in enumerate(weights):
                dur = (wt / w_sum) * total_sub
                st_off = cum
                en_off = total_sub if k == len(weights) - 1 else (cum + dur)
                st = _speech_offset_to_time(st_off, sub_spans)
                en = _speech_offset_to_time(en_off, sub_spans)
                assigned[gap_start + k] = (st, max(st + 0.04, en))
                cum = en_off
        else:
            cur = t_left
            for k, wt in enumerate(weights):
                dur = (wt / w_sum) * (t_right - t_left)
                en = t_right if k == len(weights) - 1 else (cur + dur)
                assigned[gap_start + k] = (cur, max(cur + 0.04, en))
                cur = en

    out: List[Dict[str, Any]] = []
    prev_end = 0.0
    for tok, item in zip(tokens, assigned):
        st, en = item or (prev_end, prev_end + 0.12)
        st = max(prev_end, st)
        en = max(st + 0.04, en)
        if total_dur > 0:
            st = min(st, max(0.0, total_dur - 0.04))
            en = min(en, total_dur)
            en = max(st + 0.03, en)
        out.append({"word": tok, "start": round(st, 3), "end": round(en, 3)})
        prev_end = en
    match_ratio = matched_tokens / max(1, len(tokens))
    return out, match_ratio


def _align_tokens_dp(
    tokens: List[str],
    asr_words: List[Tuple[str, float, float]],
    total_dur: float,
    speech_spans: Optional[List[Tuple[float, float]]] = None,
) -> List[Dict[str, Any]]:
    """Align recognized spoken words (text, start, end) onto exact script tokens via phonetic DP alignment."""
    words, _ = _align_tokens_dp_with_stats(tokens, asr_words, total_dur, speech_spans=speech_spans)
    return words


def _transcribe_faster_whisper(
    audio_path: Path,
    model_name: str,
    lang_code: Optional[str],
    local_only: bool,
) -> List[Tuple[str, float, float]]:
    from faster_whisper import WhisperModel  # type: ignore

    prof = get_mobile_render_profile()
    threads = int(prof.get("whisper_threads") or (2 if is_android_mobile() else max(2, min(6, (os.cpu_count() or 4) // 2))))
    try:
        model = WhisperModel(model_name, device="cpu", compute_type="int8", cpu_threads=threads, local_files_only=True)
    except Exception:
        if local_only:
            return []
        model = WhisperModel(model_name, device="cpu", compute_type="int8", cpu_threads=threads)
    # Fast DP-alignment profile: beam_size=1 is 3-4x faster on CPU & Android ARM64
    # while SequenceMatcher DP against the known script text keeps 100% word accuracy.
    kwargs: Dict[str, Any] = {
        "beam_size": 1,
        "best_of": 1,
        "word_timestamps": True,
        "condition_on_previous_text": False,
        "vad_filter": False,
    }
    if lang_code:
        kwargs["language"] = lang_code
    segs, _ = model.transcribe(str(audio_path), **kwargs)
    words: List[Tuple[str, float, float]] = []
    for s in segs:
        if s.words:
            for w in s.words:
                txt = str(w.word).strip()
                if txt:
                    words.append((txt, float(w.start), float(w.end)))
    return words


def _align_whisper(
    script_text: str,
    audio_path: Path,
    total_dur: float = 0.0,
    local_only: bool = False,
    language: str = "",
    speech_spans: Optional[List[Tuple[float, float]]] = None,
) -> Optional[Tuple[List[Dict[str, Any]], str]]:
    """Word-exact ASR match using best cached faster_whisper/whisper model + phonetic DP alignment."""
    tokens = [t for t in re.split(r"\s+", script_text.strip()) if t]
    if not tokens:
        return [], "none"

    lang_code = _infer_whisper_language(language, script_text)
    if speech_spans is None and audio_path.exists():
        speech_spans = _detect_acoustic_speech_spans(audio_path, total_dur)

    # Mobile Anti-LMK guard: tiny -> base on Android phones; fast base -> tiny -> small on desktop
    prof = get_mobile_render_profile()
    model_order = tuple(prof.get("whisper_models") or ("base", "tiny", "small"))
    best_result: Optional[Tuple[List[Dict[str, Any]], str, float]] = None

    for model_name in model_order:
        try:
            asr_words = _transcribe_faster_whisper(audio_path, model_name, lang_code, local_only=local_only)
        except (MemoryError, OSError, Exception):
            asr_words = []
        if len(asr_words) < max(3, len(tokens) // 3):
            continue
        aligned, ratio = _align_tokens_dp_with_stats(
            tokens,
            asr_words,
            total_dur or asr_words[-1][2],
            speech_spans=speech_spans,
        )
        cov = (asr_words[-1][2] / max(0.5, total_dur)) if total_dur > 0 else 1.0
        tag = f"faster_whisper_{model_name}_dp"
        if ratio >= 0.35 and cov >= 0.72:
            return aligned, tag
        if best_result is None or ratio > best_result[2]:
            best_result = (aligned, tag, ratio)

    if (best_result is None or best_result[2] < 0.25) and not local_only:
        try:
            import whisper  # type: ignore

            for model_name in model_order:
                try:
                    m = whisper.load_model(model_name, device="cpu")
                    res = m.transcribe(
                        str(audio_path),
                        language=lang_code,
                        word_timestamps=True,
                        fp16=False,
                        condition_on_previous_text=False,
                    )
                    asr_words = [
                        (str(w.get("word", "")).strip(), float(w.get("start", 0.0)), float(w.get("end", 0.0)))
                        for s in res.get("segments", [])
                        for w in s.get("words", [])
                        if str(w.get("word", "")).strip()
                    ]
                    if len(asr_words) >= max(3, len(tokens) // 3):
                        aligned, ratio = _align_tokens_dp_with_stats(
                            tokens, asr_words, total_dur or asr_words[-1][2], speech_spans=speech_spans
                        )
                        if ratio >= 0.25:
                            return aligned, f"openai_whisper_{model_name}_dp"
                        if best_result is None or ratio > best_result[2]:
                            best_result = (aligned, f"openai_whisper_{model_name}_dp", ratio)
                except Exception:
                    continue
        except Exception:
            pass

    if best_result and best_result[2] >= 0.22:
        return best_result[0], best_result[1]
    return None


def _speech_offset_to_time(offset: float, spans: List[Tuple[float, float]]) -> float:
    """Map continuous speech-time offset monotonically across real acoustic speech spans."""
    rem = max(0.0, offset)
    for st, en in spans:
        span_len = max(0.0, en - st)
        if rem <= span_len:
            return st + rem
        rem -= span_len
    return spans[-1][1]


def _align_clauses_to_spans(tokens: List[str], spans: List[Tuple[float, float]]) -> List[Dict[str, Any]]:
    """Map sentence/clause token groups onto matching acoustic speech spans before within-span weighting."""
    clauses: List[List[str]] = []
    cur: List[str] = []
    for tok in tokens:
        cur.append(tok)
        if re.search(r"[।.!?]+[\"'\)\]]*$", tok):
            clauses.append(cur)
            cur = []
    if cur:
        clauses.append(cur)

    # Fallback to proportional global mapping when clause structure doesn't map cleanly to spans.
    if len(clauses) != len(spans) or len(clauses) <= 1:
        total_speech = sum(max(0.05, en - st) for st, en in spans) or 0.5
        weights = _token_weights(tokens)
        w_sum = sum(weights) or 1.0
        out: List[Dict[str, Any]] = []
        cum = 0.0
        for i, (tok, w) in enumerate(zip(tokens, weights)):
            word_dur = (w / w_sum) * total_speech
            st = _speech_offset_to_time(cum, spans)
            en_off = total_speech if i == len(tokens) - 1 else (cum + word_dur)
            en = _speech_offset_to_time(en_off, spans)
            if en <= st:
                en = st + 0.05
            out.append({"word": tok, "start": round(st, 3), "end": round(en, 3)})
            cum = en_off
        return out

    out = []
    for clause_toks, (sp_st, sp_en) in zip(clauses, spans):
        c_weights = _token_weights(clause_toks)
        c_sum = sum(c_weights) or 1.0
        c_cur = sp_st
        for k, (tok, wt) in enumerate(zip(clause_toks, c_weights)):
            dur = (wt / c_sum) * max(0.05, sp_en - sp_st)
            en = sp_en if k == len(clause_toks) - 1 else (c_cur + dur)
            out.append({"word": tok, "start": round(c_cur, 3), "end": round(max(c_cur + 0.04, en), 3)})
            c_cur = en
    return out


def align_words_to_audio(
    script_text: str,
    audio_path: Path,
    total_duration_sec: float,
    align_mode: str = "auto",
    hint_spans: Optional[List[Tuple[float, float]]] = None,
    language: str = "",
) -> Tuple[List[Dict[str, Any]], str]:
    """Align exact script tokens using phonetic Whisper DP match, WebVTT/acoustic pause spans, or syllable weighting."""
    tokens = [t for t in re.split(r"\s+", script_text.strip()) if t]
    if not tokens:
        return [], "none"

    spans = _detect_acoustic_speech_spans(audio_path, total_duration_sec) if audio_path.exists() else [(0.0, max(0.5, total_duration_sec))]
    mode = (align_mode or "auto").strip().lower()
    if mode in ("whisper", "match", "auto"):
        w_res = _align_whisper(
            script_text,
            audio_path,
            total_duration_sec,
            local_only=(mode == "auto"),
            language=language,
            speech_spans=spans,
        )
        if w_res:
            return w_res

    method_tag = "acoustic_silencedetect" if len(spans) > 1 else "syllable_weighted"
    if len(spans) <= 1 and hint_spans:
        spans = hint_spans
        method_tag = "tts_vtt_spans"
    elif hint_spans and len(hint_spans) > len(spans):
        spans = hint_spans
        method_tag = "tts_vtt_acoustic_hybrid"

    return _align_clauses_to_spans(tokens, spans), method_tag


def analyze_audio_dynamics(audio_path: Path, total_duration_sec: float = 0.0) -> Dict[str, Any]:
    """
    Extract librosa vocal onset peaks, energy envelope, and speech accent beats from a narration file
    so kinetic typography, thought bubbles, and camera micro-impulses sync tightly to spoken emphasis.
    """
    dur = float(total_duration_sec or 0.0)
    if dur <= 0.0 and audio_path.exists():
        dur = probe_audio_duration(audio_path)
    empty = {
        "schema": "video-project-audio-dynamics/v1",
        "engine": "none",
        "duration_sec": round(dur, 3),
        "tempo_bpm": 110.0,
        "onset_peaks_sec": [],
        "strong_peaks_sec": [],
        "rms_times_sec": [],
        "rms_norm": [],
    }
    if not audio_path.exists():
        return empty
    ffmpeg_bin = shutil.which("ffmpeg")
    if not ffmpeg_bin:
        return empty

    try:
        import numpy as np  # type: ignore

        sr = 16000
        proc = subprocess.run(
            [ffmpeg_bin, "-v", "error", "-i", str(audio_path), "-ac", "1", "-ar", str(sr), "-f", "f32le", "-"],
            stdout=subprocess.PIPE,
            stderr=subprocess.PIPE,
        )
        if proc.returncode != 0 or len(proc.stdout) < 4096:
            return empty
        y = np.frombuffer(proc.stdout, dtype=np.float32)
        if dur <= 0.0:
            dur = float(len(y)) / float(sr)
        hop = 512

        try:
            import librosa  # type: ignore

            onset_env = librosa.onset.onset_strength(y=y, sr=sr, hop_length=hop, aggregate=np.median)
            rms = librosa.feature.rms(y=y, frame_length=1024, hop_length=hop)[0]
            env_min = float(np.min(onset_env)) if len(onset_env) else 0.0
            env_max = float(np.max(onset_env)) if len(onset_env) else 1.0
            norm_env = (onset_env - env_min) / max(1e-6, env_max - env_min)
            peak_frames = librosa.onset.onset_detect(
                onset_envelope=norm_env,
                sr=sr,
                hop_length=hop,
                normalize=False,
                pre_max=4,
                post_max=4,
                pre_avg=10,
                post_avg=10,
                delta=0.14,
                wait=10,
                units="frames",
            )
            onset_times = [round(float(f) * hop / sr, 3) for f in peak_frames]
            # Rank top prominent accents spaced >= 1.1s apart for subtle camera focus & kinetic hits.
            scored = sorted(
                ((float(norm_env[int(f)]), round(float(f) * hop / sr, 3)) for f in peak_frames if 0 <= int(f) < len(norm_env)),
                reverse=True,
            )
            strong: List[float] = []
            for _, ts in scored:
                if all(abs(ts - s) >= 1.10 for s in strong):
                    strong.append(ts)
            strong.sort()
            try:
                tempo_arr = librosa.feature.tempo(onset_envelope=onset_env, sr=sr, hop_length=hop)
                tempo_bpm = round(float(np.atleast_1d(tempo_arr)[0]), 1)
            except Exception:
                tempo_bpm = 110.0
            engine_name = "librosa"
        except Exception:
            # Pure-numpy RMS & energy-flux fallback (Termux / zero-librosa parity)
            n_frames = max(1, (len(y) - 1024) // hop + 1)
            rms_vals = np.array(
                [float(np.sqrt(np.mean(y[k * hop : k * hop + 1024] ** 2) + 1e-12)) for k in range(n_frames)],
                dtype=np.float32,
            )
            rms = rms_vals
            diff = np.maximum(0.0, np.diff(rms_vals, prepend=rms_vals[0]))
            thresh = float(np.percentile(diff, 78)) if len(diff) else 0.0
            onset_times = []
            last_t = -1.0
            for k, val in enumerate(diff):
                ts = round(k * hop / float(sr), 3)
                if val >= thresh and val > 1e-4 and (ts - last_t) >= 0.35:
                    onset_times.append(ts)
                    last_t = ts
            strong = []
            for ts in onset_times:
                if not strong or (ts - strong[-1]) >= 1.15:
                    strong.append(ts)
            tempo_bpm = 110.0
            engine_name = "numpy_rms_flux"

        rms_max = float(np.max(rms)) if len(rms) else 1.0
        rms_max = rms_max if rms_max > 1e-9 else 1.0
        # Downsample RMS envelope cleanly to ~10Hz to keep plans JSON compact.
        step = max(1, int(round((sr / float(hop)) / 10.0)))
        rms_times = [round(k * hop / float(sr), 2) for k in range(0, len(rms), step)]
        rms_norm = [round(min(1.0, float(rms[k]) / rms_max), 3) for k in range(0, len(rms), step)]
        return {
            "schema": "video-project-audio-dynamics/v1",
            "engine": engine_name,
            "duration_sec": round(dur, 3),
            "tempo_bpm": tempo_bpm,
            "onset_peaks_sec": onset_times,
            "strong_peaks_sec": strong,
            "rms_times_sec": rms_times,
            "rms_norm": rms_norm,
        }
    except Exception:
        return empty


def _resolve_cartesia_voice_id(voice: str, api_key: str) -> str:
    """Resolve voice alias, UUID, or user-owned cloned Cartesia voice name (v2025 + v2024 API)."""
    key = voice.strip().lower()
    if key in CARTESIA_VOICES:
        return CARTESIA_VOICES[key]["id"]
    if len(voice.strip()) == 36 and voice.count("-") == 4:
        return voice.strip()

    queries = [
        ("https://api.cartesia.ai/voices?is_owner=true&limit=100", "2025-04-16"),
        (f"https://api.cartesia.ai/voices?q={urllib.parse.quote(key)}&limit=50", "2025-04-16"),
        ("https://api.cartesia.ai/voices", "2024-06-10"),
    ]
    owner_partial = ""
    any_partial = ""
    for url, ver in queries:
        try:
            req = urllib.request.Request(
                url,
                headers={"X-API-Key": api_key, "Cartesia-Version": ver},
            )
            with urllib.request.urlopen(req, timeout=8) as resp:
                raw = json.loads(resp.read().decode("utf-8"))
            items = raw.get("data", raw) if isinstance(raw, dict) else raw
            if not isinstance(items, list):
                continue
            for item in items:
                name = str(item.get("name", "")).strip().lower()
                vid = str(item.get("id", "")).strip()
                if not vid:
                    continue
                if name == key:
                    return vid
                if key in name:
                    if item.get("is_owner") and not owner_partial:
                        owner_partial = vid
                    elif not any_partial:
                        any_partial = vid
            if owner_partial:
                return owner_partial
        except Exception:
            continue
    return any_partial or CARTESIA_VOICES["anuj"]["id"]


def _synthesize_cartesia(
    script_text: str,
    out_mp3: Path,
    voice: str,
    lang_code: str,
    emotion: str,
    api_key: str,
) -> Tuple[bool, str]:
    ffmpeg_bin = shutil.which("ffmpeg")
    if not ffmpeg_bin:
        return False, ""
    voice_id = _resolve_cartesia_voice_id(voice, api_key)
    voice_dict: Dict[str, Any] = {"mode": "id", "id": voice_id}
    em_tags = EMOTION_MAP.get(emotion.strip().lower(), [])
    if em_tags:
        voice_dict["__experimental_controls"] = {"emotion": em_tags}

    for model_id in ("sonic-3.6", "sonic-2"):
        payload = {
            "model_id": model_id,
            "transcript": script_text,
            "voice": voice_dict,
            "output_format": {"container": "wav", "encoding": "pcm_s16le", "sample_rate": 44100},
            "language": lang_code,
        }
        req = urllib.request.Request(
            "https://api.cartesia.ai/tts/bytes",
            data=json.dumps(payload).encode("utf-8"),
            headers={"Cartesia-Version": "2024-06-10", "X-API-Key": api_key, "Content-Type": "application/json"},
            method="POST",
        )
        try:
            with tempfile.TemporaryDirectory(prefix="vp_cartesia_") as tmp:
                wav_path = Path(tmp) / "vo.wav"
                with urllib.request.urlopen(req, timeout=120) as resp:
                    wav_path.write_bytes(resp.read())
                out_mp3.parent.mkdir(parents=True, exist_ok=True)
                r = subprocess.run(
                    [ffmpeg_bin, "-y", "-i", str(wav_path), "-c:a", "libmp3lame", "-b:a", "192k", str(out_mp3)],
                    stdout=subprocess.DEVNULL,
                    stderr=subprocess.PIPE,
                    text=True,
                )
                if r.returncode == 0 and out_mp3.exists() and out_mp3.stat().st_size > 1000:
                    return True, model_id
        except urllib.error.HTTPError:
            continue
    return False, ""


def _resolve_elevenlabs_voice_id(voice: str, api_key: str) -> str:
    key = voice.strip().lower()
    if key in ELEVENLABS_VOICES:
        return ELEVENLABS_VOICES[key]
    if re.fullmatch(r"[A-Za-z0-9]{18,32}", voice.strip()):
        return voice.strip()
    try:
        req = urllib.request.Request(
            "https://api.elevenlabs.io/v1/voices",
            headers={"xi-api-key": api_key, "Accept": "application/json"},
        )
        with urllib.request.urlopen(req, timeout=8) as resp:
            data = json.loads(resp.read().decode("utf-8"))
            for v in data.get("voices", []):
                if key in str(v.get("name", "")).lower():
                    return v["voice_id"]
    except Exception:
        pass
    return ELEVENLABS_VOICES["anuj"]


def _char_timestamps_to_word_list(script_text: str, alignment: Dict[str, Any]) -> Optional[List[Dict[str, Any]]]:
    chars = alignment.get("characters") or []
    starts = alignment.get("character_start_times_seconds") or []
    ends = alignment.get("character_end_times_seconds") or []
    if not (chars and len(chars) == len(starts) == len(ends)):
        return None
    raw_words: List[Tuple[str, float, float]] = []
    cur_word = []
    cur_st: Optional[float] = None
    cur_en: float = 0.0
    for ch, st, en in zip(chars, starts, ends):
        if ch.isspace():
            if cur_word and cur_st is not None:
                raw_words.append(("".join(cur_word), cur_st, max(cur_st + 0.04, cur_en)))
                cur_word = []
                cur_st = None
        else:
            if cur_st is None:
                cur_st = float(st)
            cur_word.append(ch)
            cur_en = float(en)
    if cur_word and cur_st is not None:
        raw_words.append(("".join(cur_word), cur_st, max(cur_st + 0.04, cur_en)))
    tokens = [t for t in re.split(r"\s+", script_text.strip()) if t]
    if not raw_words or not tokens:
        return None
    if len(raw_words) == len(tokens):
        return [
            {"word": tok, "start": round(st, 3), "end": round(max(st + 0.04, en), 3)}
            for tok, (_, st, en) in zip(tokens, raw_words)
        ]
    return _align_tokens_dp(tokens, raw_words, raw_words[-1][2])


def _synthesize_elevenlabs(
    script_text: str,
    out_mp3: Path,
    voice: str,
    emotion: str,
    api_key: str,
) -> Tuple[bool, str, Optional[List[Dict[str, Any]]]]:
    """ElevenLabs Neural TTS with native /with-timestamps character-to-word precision sync."""
    ffmpeg_bin = shutil.which("ffmpeg")
    if not ffmpeg_bin:
        return False, "", None
    voice_id = _resolve_elevenlabs_voice_id(voice, api_key)
    em = emotion.strip().lower()
    stability = 0.36 if em in ("dramatic", "urgent", "excited", "angry") else (0.62 if em in ("calm", "neutral") else 0.48)
    style_boost = 0.55 if em in ("dramatic", "urgent", "excited") else 0.18
    v_settings = {"stability": stability, "similarity_boost": 0.80, "style": style_boost, "use_speaker_boost": True}

    for model_id in ("eleven_multilingual_v2", "eleven_flash_v2_5"):
        payload = {"text": script_text, "model_id": model_id, "voice_settings": v_settings}
        # 1. Try /with-timestamps first to get exact sub-word timings
        req_ts = urllib.request.Request(
            f"https://api.elevenlabs.io/v1/text-to-speech/{voice_id}/with-timestamps",
            data=json.dumps(payload).encode("utf-8"),
            headers={"xi-api-key": api_key, "Content-Type": "application/json", "Accept": "application/json"},
            method="POST",
        )
        try:
            with urllib.request.urlopen(req_ts, timeout=120) as resp:
                body = json.loads(resp.read().decode("utf-8"))
                b64 = body.get("audio_base64")
                if b64:
                    out_mp3.parent.mkdir(parents=True, exist_ok=True)
                    with tempfile.TemporaryDirectory(prefix="vp_el_") as tmp:
                        raw_mp3 = Path(tmp) / "raw.mp3"
                        raw_mp3.write_bytes(base64.b64decode(b64))
                        r = subprocess.run(
                            [ffmpeg_bin, "-y", "-i", str(raw_mp3), "-c:a", "libmp3lame", "-b:a", "192k", str(out_mp3)],
                            stdout=subprocess.DEVNULL, stderr=subprocess.PIPE, text=True,
                        )
                        if r.returncode == 0 and out_mp3.exists() and out_mp3.stat().st_size > 1000:
                            exact_words = _char_timestamps_to_word_list(script_text, body.get("alignment") or {})
                            return True, model_id, exact_words
        except urllib.error.HTTPError:
            pass

        # 2. Standard audio stream endpoint fallback
        req = urllib.request.Request(
            f"https://api.elevenlabs.io/v1/text-to-speech/{voice_id}",
            data=json.dumps(payload).encode("utf-8"),
            headers={"xi-api-key": api_key, "Content-Type": "application/json", "Accept": "audio/mpeg"},
            method="POST",
        )
        try:
            with urllib.request.urlopen(req, timeout=120) as resp:
                audio_bytes = resp.read()
                if len(audio_bytes) > 1000:
                    out_mp3.parent.mkdir(parents=True, exist_ok=True)
                    out_mp3.write_bytes(audio_bytes)
                    return True, model_id, None
        except urllib.error.HTTPError:
            continue
    return False, "", None


def _synthesize_gemini(
    script_text: str,
    out_mp3: Path,
    voice: str,
    api_key: str,
) -> Tuple[bool, str]:
    """Google AI Studio / Gemini TTS (gemini-3.8-flash-tts -> 3.8-flash-lite-tts -> 2.5-flash-preview-tts)."""
    ffmpeg_bin = shutil.which("ffmpeg")
    if not ffmpeg_bin:
        return False, ""
    raw_v = voice.strip()
    v_key = raw_v.lower()
    if v_key in GEMINI_VOICES:
        voice_name = GEMINI_VOICES[v_key]
    elif raw_v and raw_v[0].isupper() and len(raw_v) <= 24 and "-" not in raw_v:
        voice_name = raw_v
    else:
        voice_name = "Charon"

    for model_id in ("gemini-3.8-flash-tts", "gemini-3.8-flash-lite-tts", "gemini-2.5-flash-preview-tts"):
        payload = {
            "contents": [{"parts": [{"text": script_text}]}],
            "generationConfig": {
                "responseModalities": ["AUDIO"],
                "speechConfig": {
                    "voiceConfig": {
                        "prebuiltVoiceConfig": {"voiceName": voice_name}
                    }
                },
            },
        }
        url = f"https://generativelanguage.googleapis.com/v1beta/models/{model_id}:generateContent?key={api_key}"
        req = urllib.request.Request(
            url,
            data=json.dumps(payload).encode("utf-8"),
            headers={"Content-Type": "application/json"},
            method="POST",
        )
        try:
            with urllib.request.urlopen(req, timeout=120) as resp:
                data = json.loads(resp.read().decode("utf-8"))
        except urllib.error.HTTPError:
            continue

        inline = None
        for cand in data.get("candidates", []):
            for part in (cand.get("content") or {}).get("parts", []):
                if part.get("inlineData", {}).get("data"):
                    inline = part["inlineData"]
                    break
            if inline:
                break
        if not inline:
            continue

        raw_bytes = base64.b64decode(inline["data"])
        mime = str(inline.get("mimeType", "")).lower()
        out_mp3.parent.mkdir(parents=True, exist_ok=True)
        with tempfile.TemporaryDirectory(prefix="vp_gemini_tts_") as tmp:
            tmp_p = Path(tmp)
            if raw_bytes[:4] == b"RIFF" or "wav" in mime:
                in_file = tmp_p / "vo.wav"
                in_file.write_bytes(raw_bytes)
                cmd = [ffmpeg_bin, "-y", "-i", str(in_file), "-c:a", "libmp3lame", "-b:a", "192k", str(out_mp3)]
            elif "mp3" in mime or "mpeg" in mime:
                in_file = tmp_p / "vo.mp3"
                in_file.write_bytes(raw_bytes)
                cmd = [ffmpeg_bin, "-y", "-i", str(in_file), "-c:a", "libmp3lame", "-b:a", "192k", str(out_mp3)]
            else:
                # Headerless PCM (audio/L16;rate=24000)
                m_rate = re.search(r"rate=(\d+)", mime)
                sr = m_rate.group(1) if m_rate else "24000"
                in_file = tmp_p / "vo.pcm"
                in_file.write_bytes(raw_bytes)
                cmd = [ffmpeg_bin, "-y", "-f", "s16le", "-ar", sr, "-ac", "1", "-i", str(in_file), "-c:a", "libmp3lame", "-b:a", "192k", str(out_mp3)]
            r = subprocess.run(cmd, stdout=subprocess.DEVNULL, stderr=subprocess.PIPE, text=True)
            if r.returncode == 0 and out_mp3.exists() and out_mp3.stat().st_size > 1000:
                return True, f"{model_id}:{voice_name}"
    return False, ""


def _synthesize_openai(
    script_text: str,
    out_mp3: Path,
    voice: str,
    emotion: str,
    api_key: str,
) -> Tuple[bool, str]:
    """OpenAI Audio Speech API (gpt-4o-mini-tts with emotional instructions -> tts-1-hd)."""
    v_name = OPENAI_VOICES.get(voice.strip().lower(), "onyx")
    em = emotion.strip().lower()
    instr = f"Speak with an engaging documentary narrator delivery, {em} tone, clear pacing." if em != "neutral" else "Clear, engaging documentary narrator pacing."
    for model_id in ("gpt-4o-mini-tts", "tts-1-hd"):
        payload: Dict[str, Any] = {"model": model_id, "input": script_text, "voice": v_name, "response_format": "mp3"}
        if model_id == "gpt-4o-mini-tts":
            payload["instructions"] = instr
        req = urllib.request.Request(
            "https://api.openai.com/v1/audio/speech",
            data=json.dumps(payload).encode("utf-8"),
            headers={"Authorization": f"Bearer {api_key}", "Content-Type": "application/json"},
            method="POST",
        )
        try:
            with urllib.request.urlopen(req, timeout=120) as resp:
                bytes_out = resp.read()
                if len(bytes_out) > 1000:
                    out_mp3.parent.mkdir(parents=True, exist_ok=True)
                    out_mp3.write_bytes(bytes_out)
                    return True, f"{model_id}:{v_name}"
        except urllib.error.HTTPError:
            continue
    return False, ""


def _synthesize_edge(script_text: str, out_mp3: Path, language: str) -> Tuple[bool, List[Tuple[float, float]]]:
    edge_bin = shutil.which("edge-tts")
    if edge_bin:
        cmd_prefix: List[str] = [edge_bin]
    elif importlib.util.find_spec("edge_tts") is not None:
        cmd_prefix = [sys.executable, "-m", "edge_tts"]
    else:
        return False, []
    has_devanagari = any("\u0900" <= ch <= "\u097f" for ch in script_text)
    if language == "hinglish" and not has_devanagari:
        voice = "en-IN-PrabhatNeural"
    else:
        voice = EDGE_VOICES.get(language, EDGE_VOICES["english"])
    out_mp3.parent.mkdir(parents=True, exist_ok=True)
    with tempfile.TemporaryDirectory(prefix="vp_edge_") as tmp:
        vtt_path = Path(tmp) / "vo.vtt"
        r = subprocess.run(
            [*cmd_prefix, "--voice", voice, "--text", script_text, "--write-media", str(out_mp3), "--write-subtitles", str(vtt_path)],
            stdout=subprocess.DEVNULL,
            stderr=subprocess.PIPE,
            text=True,
            encoding="utf-8",
            errors="replace",
        )
        ok = r.returncode == 0 and out_mp3.exists() and out_mp3.stat().st_size > 1000
        if not ok:
            r2 = subprocess.run(
                [*cmd_prefix, "--voice", voice, "--text", script_text, "--write-media", str(out_mp3)],
                stdout=subprocess.DEVNULL,
                stderr=subprocess.PIPE,
                text=True,
                encoding="utf-8",
                errors="replace",
            )
            ok = r2.returncode == 0 and out_mp3.exists() and out_mp3.stat().st_size > 1000
            return ok, []
        vtt_spans = _parse_vtt_spans(vtt_path)
        return ok, vtt_spans


def _synthesize_macos_or_silence(script_text: str, out_mp3: Path, language: str) -> str:
    ffmpeg_bin = shutil.which("ffmpeg")
    if not ffmpeg_bin:
        raise RuntimeError("ffmpeg binary required for voiceover encoding.")
    out_mp3.parent.mkdir(parents=True, exist_ok=True)
    say_bin = shutil.which("say")
    if say_bin:
        with tempfile.TemporaryDirectory(prefix="vp_say_") as tmp:
            aiff = Path(tmp) / "vo.aiff"
            txt = Path(tmp) / "script.txt"
            txt.write_text(script_text, encoding="utf-8")
            voice_args = ["-v", "Lekha"] if language in ("hindi", "hinglish") else []
            r1 = subprocess.run([say_bin, *voice_args, "-f", str(txt), "-o", str(aiff)], stderr=subprocess.PIPE, text=True)
            if r1.returncode != 0 and voice_args:
                r1 = subprocess.run([say_bin, "-f", str(txt), "-o", str(aiff)], stderr=subprocess.PIPE, text=True)
            if r1.returncode == 0 and aiff.exists():
                r2 = subprocess.run(
                    [ffmpeg_bin, "-y", "-i", str(aiff), "-c:a", "libmp3lame", "-b:a", "192k", str(out_mp3)],
                    stdout=subprocess.DEVNULL,
                    stderr=subprocess.PIPE,
                    text=True,
                )
                if r2.returncode == 0 and out_mp3.exists():
                    return "macos_say"

    wpm = 195.0 if language in ("hindi", "hinglish") else (185.0 if language == "nepali" else 160.0)
    words = len(re.split(r"\s+", script_text.strip()))
    est_sec = max(2.0, round((words / wpm) * 60.0, 2))
    subprocess.run(
        [
            ffmpeg_bin, "-y", "-f", "lavfi", "-i", f"anullsrc=r=44100:cl=stereo:d={est_sec:.2f}",
            "-c:a", "libmp3lame", "-b:a", "128k", str(out_mp3),
        ],
        check=True,
        stdout=subprocess.DEVNULL,
        stderr=subprocess.PIPE,
    )
    return "timed_silence_placeholder"


def generate_voiceover(
    script_text: str,
    project_dir: Path,
    language: str = "hinglish",
    voice: str = "anuj",
    provider: str = "auto",
    emotion: str = "neutral",
    align_mode: str = "auto",
    input_audio: Optional[Path] = None,
    trim_silence: bool = True,
) -> Dict[str, Any]:
    """
    Synthesize neural VO (Cartesia / ElevenLabs / Google AI Studio Gemini TTS / OpenAI / edge-tts / macOS)
    OR ingest pre-generated Google AI Studio / custom audio (`input_audio`),
    with optional silence removal (`trim_silence`) + precision word-match alignment (`plans/vo_words.json`).
    """
    out_mp3 = project_dir / "media" / "audio" / "voiceover.mp3"
    vo_words_path = project_dir / "plans" / "vo_words.json"
    vo_words_path.parent.mkdir(parents=True, exist_ok=True)

    clean_spoken = strip_expression_tags(script_text) or script_text
    prov_req = (provider or "auto").strip().lower()
    if prov_req in ("google", "google_ai_studio", "aistudio"):
        prov_req = "gemini"

    cartesia_key = os.environ.get("CARTESIA_API_KEY", "").strip()
    eleven_key = (os.environ.get("ELEVENLABS_API_KEY") or os.environ.get("XI_API_KEY") or "").strip()
    gemini_key = (os.environ.get("GEMINI_API_KEY") or os.environ.get("GOOGLE_AI_STUDIO_API_KEY") or os.environ.get("GOOGLE_API_KEY") or "").strip()
    openai_key = os.environ.get("OPENAI_API_KEY", "").strip()
    lang_code = "en" if language == "english" else ("ne" if language == "nepali" else "hi")

    used_provider = ""
    used_model = ""
    provider_words: Optional[List[Dict[str, Any]]] = None
    hint_spans: List[Tuple[float, float]] = []

    if input_audio is not None:
        src_audio = Path(input_audio).expanduser().resolve()
        if not src_audio.exists():
            raise FileNotFoundError(f"Input voiceover audio not found: {src_audio}")
        out_mp3.parent.mkdir(parents=True, exist_ok=True)
        out_resolved = out_mp3.resolve()
        ffmpeg_bin = shutil.which("ffmpeg")
        if src_audio != out_resolved:
            if ffmpeg_bin:
                tmp_mp3 = out_mp3.with_suffix(".tmp.mp3")
                subprocess.run(
                    [ffmpeg_bin, "-y", "-i", str(src_audio), "-c:a", "libmp3lame", "-b:a", "192k", str(tmp_mp3)],
                    check=True,
                    stdout=subprocess.DEVNULL,
                    stderr=subprocess.PIPE,
                )
                os.replace(tmp_mp3, out_mp3)
            else:
                shutil.copy2(src_audio, out_mp3)
        used_provider = "custom_audio"
        used_model = src_audio.name

    if not used_provider and prov_req in ("auto", "cartesia") and cartesia_key:
        try:
            ok, used_model = _synthesize_cartesia(clean_spoken, out_mp3, voice, lang_code, emotion, cartesia_key)
            if ok:
                used_provider = "cartesia"
        except (urllib.error.URLError, TimeoutError, OSError):
            if prov_req == "cartesia":
                raise
    elif prov_req == "cartesia" and not cartesia_key:
        raise RuntimeError("CARTESIA_API_KEY environment variable is required when --provider cartesia is set.")

    if not used_provider and prov_req in ("auto", "elevenlabs") and eleven_key:
        try:
            ok, used_model, provider_words = _synthesize_elevenlabs(clean_spoken, out_mp3, voice, emotion, eleven_key)
            if ok:
                used_provider = "elevenlabs"
        except (urllib.error.URLError, TimeoutError, OSError):
            if prov_req == "elevenlabs":
                raise
    elif prov_req == "elevenlabs" and not eleven_key:
        raise RuntimeError("ELEVENLABS_API_KEY (or XI_API_KEY) environment variable is required when --provider elevenlabs is set.")

    if not used_provider and prov_req in ("auto", "gemini") and gemini_key:
        try:
            # Never send formatted_script UI instructions banner into Gemini TTS API!
            fmt = format_google_ai_studio_script(clean_spoken, language=language)
            spoken_body = script_text.strip() if ("<" in script_text and "====" not in script_text) else fmt["script_box_text"]
            tts_text = f"{fmt['style_instructions']}:\n\n{spoken_body}"
            ok, used_model = _synthesize_gemini(tts_text, out_mp3, voice, gemini_key)
            if ok:
                used_provider = "gemini_tts"
        except (urllib.error.URLError, TimeoutError, OSError):
            if prov_req == "gemini":
                raise
    elif prov_req == "gemini" and not gemini_key:
        raise RuntimeError("GEMINI_API_KEY (or GOOGLE_AI_STUDIO_API_KEY) is required when --provider gemini/google is set.")

    if not used_provider and prov_req in ("auto", "openai") and openai_key:
        try:
            ok, used_model = _synthesize_openai(clean_spoken, out_mp3, voice, emotion, openai_key)
            if ok:
                used_provider = "openai_tts"
        except (urllib.error.URLError, TimeoutError, OSError):
            if prov_req == "openai":
                raise
    elif prov_req == "openai" and not openai_key:
        raise RuntimeError("OPENAI_API_KEY environment variable is required when --provider openai is set.")

    if not used_provider and prov_req in ("auto", "edge"):
        ok, hint_spans = _synthesize_edge(clean_spoken, out_mp3, language)
        if ok:
            used_provider = "edge_tts"
            used_model = EDGE_VOICES.get(language, EDGE_VOICES["english"])

    if not used_provider:
        used_provider = _synthesize_macos_or_silence(clean_spoken, out_mp3, language)
        used_model = used_provider

    lead_trim = 0.0
    if trim_silence and used_provider != "timed_silence_placeholder":
        dur, lead_trim = _trim_dead_air_inplace(out_mp3)
    else:
        dur = probe_audio_duration(out_mp3)

    if lead_trim > 0.0 and hint_spans:
        hint_spans = [(max(0.0, st - lead_trim), min(dur, max(0.05, en - lead_trim))) for st, en in hint_spans if en > lead_trim]

    if provider_words and align_mode in ("auto", "match"):
        # Shift ElevenLabs exact char timestamps by leading trim & map cleanly onto clean_spoken tokens
        shifted: List[Tuple[str, float, float]] = []
        for w in provider_words:
            st = max(0.0, min(dur - 0.04, round(float(w["start"]) - lead_trim, 3)))
            en = max(st + 0.04, min(dur, round(float(w["end"]) - lead_trim, 3)))
            shifted.append((str(w.get("word", "")), st, en))
        spoken_tokens = [t for t in re.split(r"\s+", clean_spoken.strip()) if t]
        if len(shifted) == len(spoken_tokens):
            words = [{"word": tok, "start": st, "end": en} for tok, (_, st, en) in zip(spoken_tokens, shifted)]
        else:
            words = _align_tokens_dp(spoken_tokens, shifted, dur)
        align_used = "elevenlabs_char_timestamps"
    else:
        words, align_used = align_words_to_audio(
            clean_spoken, out_mp3, dur, align_mode=align_mode, hint_spans=hint_spans or None, language=language
        )

    vo_words_path.write_text(json.dumps(words, indent=2, ensure_ascii=False), encoding="utf-8")
    dynamics = analyze_audio_dynamics(out_mp3, total_duration_sec=dur)
    dynamics_path = project_dir / "plans" / "audio_dynamics.json"
    dynamics_path.write_text(json.dumps(dynamics, indent=2, ensure_ascii=False), encoding="utf-8")

    return {
        "schema": "video-project-voiceover/v3",
        "provider": used_provider,
        "provider_model": used_model or used_provider,
        "alignment_method": align_used,
        "audio_dynamics_engine": dynamics.get("engine", "none"),
        "onset_peaks_count": len(dynamics.get("onset_peaks_sec", [])),
        "audio_dynamics_path": str(dynamics_path),
        "emotion": emotion,
        "language": language,
        "voice": voice,
        "trim_silence": bool(trim_silence),
        "audio_path": str(out_mp3),
        "vo_words_path": str(vo_words_path),
        "duration_sec": round(dur, 3),
        "leading_silence_trimmed_sec": round(lead_trim, 3),
        "word_count": len(words),
    }
