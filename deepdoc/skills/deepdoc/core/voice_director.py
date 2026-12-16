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

from .credentials import get_api_key, get_saved_default_voice, save_api_key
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
    # Expressive Hindi / Hinglish Storytellers
    "anuj": {"id": "7e8cb11d-37af-476b-ab8f-25da99b18644", "lang": "hi", "desc": "Hindi/Hinglish documentary narrator"},
    "rohan": {"id": "4877b818-c7fe-4c89-b1cf-eadf8e23da72", "lang": "hi", "desc": "Hindi steady communicator"},
    "dev": {"id": "910fb75e-1d20-4840-ac63-ac6b26a71bdc", "lang": "hi", "desc": "Hindi friendly host"},
    "kabir": {"id": "cb9c954d-bcaa-43ed-82bf-aeb5e88a3cb5", "lang": "hi", "desc": "Hindi composed structured narrator"},
    "neha": {"id": "47f3bbb1-e98f-4e0c-92c5-5f0325e1e206", "lang": "hi", "desc": "Hindi clear female narrator"},
    "siya": {"id": "4459a9a5-69d6-4680-b970-e13dc51845b6", "lang": "hi", "desc": "Bright conversationalist"},
    "sana": {"id": "e6b71342-48f1-4c70-a13a-d197b176ff24", "lang": "hi", "desc": "Warm explainer voice"},
    "varun": {"id": "4cd9f881-58f7-4969-876a-00983214c362", "lang": "hi", "desc": "Investigative narrator"},
    "sneha": {"id": "6b02ffe5-e3cb-48c0-a023-c72f85953375", "lang": "hi", "desc": "Empathetic storyteller"},
    "kavya": {"id": "ce45ddca-5f4b-4047-ada3-3fce2bc78acd", "lang": "hi", "desc": "Clear documentary briefing"},
    # Cartesia Sonic 3.6 Emotive English Storytellers
    "kyle": {"id": "c961b81c-a935-4c17-bfb3-ba2239de8c2f", "lang": "en", "desc": "Emotive warm conversational male storyteller"},
    "leo": {"id": "0834f3df-e650-4766-a20c-5a93a43aa6e3", "lang": "en", "desc": "Emotive high-range expressive male"},
    "jace": {"id": "6776173b-fd72-460d-89b3-d85812ee518d", "lang": "en", "desc": "Emotive dynamic male narrator"},
    "gavin": {"id": "f4a3a8e4-694c-4c45-9ca0-27caf97901b5", "lang": "en", "desc": "Emotive grounded documentary male"},
    "maya": {"id": "cbaf8084-f009-4838-a096-07ee2e6612b1", "lang": "en", "desc": "Emotive lively expressive female"},
    "tessa": {"id": "6ccbfb76-1fc6-48f7-b71d-91ac6298247b", "lang": "en", "desc": "Emotive bright engaging female"},
    "dana": {"id": "cc00e582-ed66-4004-8336-0175b85c85f6", "lang": "en", "desc": "Emotive crisp expressive female"},
    "marian": {"id": "26403c37-80c1-4a1a-8692-540551ca2ae5", "lang": "en", "desc": "Emotive calm authority female narrator"},
    "monica": {"id": "1b4ea5fb-b1c0-43ee-a7be-4e315878c2b1", "lang": "en", "desc": "Rich emotional range female narrator"},
    "brandon": {"id": "5cad89c9-d88a-4832-89fb-55f2f16d13d3", "lang": "en", "desc": "Confident persuasive male presenter"},
    "kiefer": {"id": "228fca29-3a0a-435c-8728-5cb483251068", "lang": "en", "desc": "Confident multilingual presenter"},
    "ariana": {"id": "ec1e269e-9ca0-402f-8a18-58e0e022355a", "lang": "en", "desc": "Warm approachable female host"},
    "finn": {"id": "15070120-82ab-48e5-87e5-c4bf28fa4bf9", "lang": "en", "desc": "Upbeat energetic male presenter"},
    "nolan": {"id": "65209f8e-6140-4a20-b819-3cc2e21da19b", "lang": "en", "desc": "Warm conversational male narrator"},
    "skylar": {"id": "db6b0ed5-d5d3-463d-ae85-518a07d3c2b4", "lang": "en", "desc": "English friendly documentary guide"},
    "mariana": {"id": "ae823354-f9be-4aef-8543-f569644136b4", "lang": "en", "desc": "Multilingual nurturing narrator"},
    "barbershop": {"id": "a0e99841-438c-4a64-b679-ae501e7d6091", "lang": "en", "desc": "English authoritative baritone"},
    "british": {"id": "79a125e8-cd45-4c13-8a67-188112f4dd22", "lang": "en", "desc": "British documentary narrator"},
}

SONIC3_EMOTION_ALIASES: Dict[str, str] = {
    "warm": "affectionate", "friendly": "happy", "dramatic": "anticipation",
    "suspense": "mysterious", "suspenseful": "mysterious", "tension": "anxious",
    "urgent": "determined", "serious": "contemplative", "story": "curious",
    "hook": "excited", "energetic": "enthusiastic", "bold": "confident",
    "shock": "surprised", "wow": "amazed", "empathy": "sympathetic",
    "inspiring": "proud", "epic": "triumphant", "doubt": "skeptical", "chill": "calm",
}

HUMAN_WARM_VO_AF = (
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
    c_key, c_src = get_api_key("cartesia")
    g_key, g_src = get_api_key("gemini")
    e_key, e_src = get_api_key("elevenlabs")
    o_key, o_src = get_api_key("openai")
    return {
        "cartesia": {"configured": bool(c_key), "source": c_src, "saved_default_voice": get_saved_default_voice("cartesia"), "models": ["sonic-3.6", "sonic-2"], "voices": list(CARTESIA_VOICES.keys())},
        "gemini": {"configured": bool(g_key), "source": g_src, "saved_default_voice": get_saved_default_voice("gemini"), "models": ["gemini-3.8-flash-tts", "gemini-3.8-flash-lite-tts", "gemini-2.5-flash-preview-tts"], "voices": ["Charon", "Kore", "Puck", "Fenrir", "Aoede", "Zephyr", "Leda", "Orus"]},
        "elevenlabs": {"configured": bool(e_key), "source": e_src, "saved_default_voice": get_saved_default_voice("elevenlabs"), "models": ["eleven_multilingual_v2", "eleven_flash_v2_5"], "voices": list(ELEVENLABS_VOICES.keys())[:9]},
        "openai": {"configured": bool(o_key), "source": o_src, "saved_default_voice": get_saved_default_voice("openai"), "models": ["gpt-4o-mini-tts", "tts-1-hd"], "voices": list(OPENAI_VOICES.keys())[:11]},
        "edge_tts": {"configured": bool(shutil.which("edge-tts") or importlib.util.find_spec("edge_tts")), "source": "local_free", "models": ["edge-neural"], "voices": list(EDGE_VOICES.values())},
        "macos_say": {"configured": bool(shutil.which("say")), "source": "system", "models": ["system-say"], "voices": ["default", "Lekha"]},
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


def _tighten_internal_pauses_inplace(
    audio_path: Path,
    max_pause_sec: float = 0.32,
    keep_pause_sec: float = 0.16,
) -> Tuple[float, List[Tuple[float, float]]]:
    """
    Compress awkward internal dead-air silences (> max_pause_sec) cleanly down to crisp natural breath pauses
    (keep_pause_sec) with 8ms edge fades (zero pops) BEFORE alignment — eliminating empty gaps on phones & desktops!
    Returns (new_duration_sec, removed_intervals_in_pre_cut_coords).
    """
    ffmpeg_bin = shutil.which("ffmpeg")
    dur = probe_audio_duration(audio_path)
    if not ffmpeg_bin or not audio_path.exists() or dur <= 1.2 or max_pause_sec <= 0.0:
        return dur, []

    detect_min = max(0.28, float(max_pause_sec) + 0.06)
    probe = subprocess.run(
        [ffmpeg_bin, "-y", "-i", str(audio_path), "-af", f"silencedetect=noise=-35dB:d={detect_min:.2f}", "-f", "null", "-"],
        stdout=subprocess.DEVNULL,
        stderr=subprocess.PIPE,
        text=True,
        encoding="utf-8",
        errors="replace",
    )
    starts = [float(x) for x in re.findall(r"silence_start:\s*([\d.]+)", probe.stderr or "")]
    ends = [float(x) for x in re.findall(r"silence_end:\s*([\d.]+)", probe.stderr or "")]
    removed: List[Tuple[float, float]] = []
    keep_half = max(0.05, min(float(keep_pause_sec), float(max_pause_sec) * 0.55) / 2.0)

    for st, en in zip(starts, ends):
        if st <= 0.05 or en >= dur - 0.05:
            continue
        gap = en - st
        if gap >= detect_min and gap > (keep_half * 2.0 + 0.08):
            cut_st = round(st + keep_half, 4)
            cut_en = round(en - keep_half, 4)
            if cut_en > cut_st + 0.05:
                removed.append((cut_st, cut_en))

    if not removed:
        return dur, []

    keep_segs: List[Tuple[float, float]] = []
    cursor = 0.0
    for c_st, c_en in removed:
        if c_st > cursor + 0.02:
            keep_segs.append((cursor, c_st))
        cursor = c_en
    if dur > cursor + 0.02:
        keep_segs.append((cursor, dur))
    if len(keep_segs) < 2:
        return dur, []

    flt_parts: List[str] = []
    cat_ins: List[str] = []
    for k, (s0, s1) in enumerate(keep_segs):
        seg_d = max(0.02, s1 - s0)
        fade_d = min(0.008, seg_d * 0.25)
        f_out_st = max(0.0, seg_d - fade_d)
        fades = ""
        if k > 0:
            fades += f",afade=t=in:st=0:d={fade_d:.4f}"
        if k < len(keep_segs) - 1:
            fades += f",afade=t=out:st={f_out_st:.4f}:d={fade_d:.4f}"
        flt_parts.append(f"[0:a]atrim=start={s0:.4f}:end={s1:.4f},asetpts=PTS-STARTPTS{fades}[a{k}]")
        cat_ins.append(f"[a{k}]")
    flt_parts.append(f"{''.join(cat_ins)}concat=n={len(keep_segs)}:v=0:a=1[aout]")

    tmp_out = audio_path.with_suffix(".tight.mp3")
    r = subprocess.run(
        [
            ffmpeg_bin, "-y", "-i", str(audio_path),
            "-filter_complex", ";".join(flt_parts),
            "-map", "[aout]",
            "-c:a", "libmp3lame", "-b:a", "192k",
            str(tmp_out),
        ],
        stdout=subprocess.DEVNULL,
        stderr=subprocess.PIPE,
        text=True,
        encoding="utf-8",
        errors="replace",
    )
    if r.returncode == 0 and tmp_out.exists() and tmp_out.stat().st_size > 1000:
        tmp_out.replace(audio_path)
        return probe_audio_duration(audio_path), removed
    if tmp_out.exists():
        tmp_out.unlink()
    return dur, []


def _remap_time_after_cuts(
    t_raw: float,
    lead_trim: float,
    removed_intervals: List[Tuple[float, float]],
    total_dur: float,
) -> float:
    """Map a raw pre-trim timestamp cleanly through lead_trim + removed internal pauses to exact post-cut milliseconds."""
    t = max(0.0, float(t_raw) - max(0.0, float(lead_trim)))
    shift = 0.0
    for c_st, c_en in removed_intervals:
        if t <= c_st:
            break
        if t >= c_en:
            shift += (c_en - c_st)
        else:
            shift += (t - c_st)
            break
    out = max(0.0, t - shift)
    if total_dur > 0.0:
        out = min(total_dur, out)
    return round(out, 3)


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


def _parse_vtt_word_tuples(
    vtt_path: Path,
    lead_trim: float = 0.0,
    total_dur: float = 0.0,
) -> List[Tuple[str, float, float]]:
    """Extract actual spoken words + exact millisecond timestamps from edge-tts WebVTT cues (zero-Whisper phone sync!)."""
    if not vtt_path.exists():
        return []
    raw = vtt_path.read_text(encoding="utf-8", errors="ignore")
    ts_re = re.compile(r"(?:(\d{2}):)?(\d{2}):(\d{2})[.,](\d{3})\s*-->\s*(?:(\d{2}):)?(\d{2}):(\d{2})[.,](\d{3})")
    blocks = re.split(r"\r?\n\s*\r?\n", raw)
    out: List[Tuple[str, float, float]] = []
    for blk in blocks:
        lines = [ln.strip() for ln in blk.splitlines() if ln.strip()]
        ts_idx = -1
        m_ts = None
        for idx, ln in enumerate(lines):
            m = ts_re.search(ln)
            if m:
                ts_idx = idx
                m_ts = m
                break
        if m_ts is None or ts_idx + 1 >= len(lines):
            continue
        sh, sm, ss, sms = int(m_ts.group(1) or 0), int(m_ts.group(2)), int(m_ts.group(3)), int(m_ts.group(4))
        eh, em, es, ems = int(m_ts.group(5) or 0), int(m_ts.group(6)), int(m_ts.group(7)), int(m_ts.group(8))
        st = max(0.0, sh * 3600 + sm * 60 + ss + sms / 1000.0 - lead_trim)
        en = max(st + 0.04, eh * 3600 + em * 60 + es + ems / 1000.0 - lead_trim)
        if total_dur > 0:
            if st >= total_dur:
                continue
            en = min(total_dur, en)
        cue_txt = re.sub(r"<[^>]+>", " ", " ".join(lines[ts_idx + 1 :]))
        cue_toks = [t for t in re.split(r"\s+", cue_txt.strip()) if t]
        if not cue_toks:
            continue
        if len(cue_toks) == 1:
            out.append((cue_toks[0], round(st, 3), round(max(st + 0.04, en), 3)))
        else:
            wts = _token_weights(cue_toks)
            w_sum = sum(wts) or 1.0
            cur = st
            span_d = max(0.04, en - st)
            for k, (tok, wt) in enumerate(zip(cue_toks, wts)):
                w_en = en if k == len(cue_toks) - 1 else (cur + (wt / w_sum) * span_d)
                out.append((tok, round(cur, 3), round(max(cur + 0.03, w_en), 3)))
                cur = w_en
    return out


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

_URDU_ARABIC_PHONETIC_MAP: Dict[str, str] = {
    # Whisper base/small often transcribe spoken Hindi/Hinglish in Urdu/Perso-Arabic script even with language="hi".
    # Mapping Urdu/Arabic consonants into the exact same phonetic skeleton as Devanagari/Latin recovers 90-97% word match!
    "ا": "a", "آ": "a", "أ": "a", "إ": "i", "ٱ": "a",
    "ب": "b", "پ": "p", "ت": "t", "ٹ": "t", "ث": "s",
    "ج": "j", "چ": "c", "ح": "h", "خ": "k",
    "د": "d", "ڈ": "d", "ذ": "j", "ر": "r", "ڑ": "r", "ز": "j", "ژ": "j",
    "س": "s", "ش": "s", "ص": "s", "ض": "j", "ط": "t", "ظ": "j",
    "ع": "a", "غ": "g", "ف": "p", "ق": "k", "ک": "k", "ك": "k", "گ": "g",
    "ل": "l", "م": "m", "ن": "n", "ں": "n", "و": "v",
    "ہ": "h", "ھ": "h", "ه": "h", "ة": "h", "ء": "", "ئ": "y",
    "ی": "y", "ي": "y", "ے": "e", "ى": "a",
    "۰": "0", "۱": "1", "۲": "2", "۳": "3", "۴": "4",
    "۵": "5", "۶": "6", "۷": "7", "۸": "8", "۹": "9",
    "٠": "0", "١": "1", "٢": "2", "٣": "3", "٤": "4",
    "٥": "5", "٦": "6", "٧": "7", "٨": "8", "٩": "9",
}

_NUMBER_EQUIV_MAP: Dict[str, str] = {
    "0": "0", "zero": "0", "shunya": "0", "suny": "0",
    "1": "1", "ek": "1", "one": "1",
    "2": "2", "do": "2", "two": "2",
    "3": "3", "tin": "3", "tn": "3", "three": "3", "tr": "3",
    "4": "4", "cr": "4", "kr": "4", "char": "4", "four": "4", "pr": "4",
    "5": "5", "pnc": "5", "pnk": "5", "panch": "5", "five": "5",
    "6": "6", "chh": "6", "k": "6", "six": "6", "sks": "6",
    "7": "7", "sat": "7", "st": "7", "seven": "7", "svn": "7",
    "8": "8", "at": "8", "ath": "8", "eight": "8",
    "9": "9", "nau": "9", "nv": "9", "nine": "9", "nn": "9",
    "10": "10", "ds": "10", "das": "10", "ten": "10", "tn10": "10",
    "12": "12", "brh": "12", "twelve": "12",
    "14": "14", "kdh": "14", "fourteen": "14",
    "15": "15", "pndrh": "15", "fifteen": "15",
    "16": "16", "sola": "16", "slh": "16", "sixteen": "16",
    "20": "20", "bis": "20", "bs": "20", "twenty": "20",
    "24": "24", "kbs": "24",
    "30": "30", "tis": "30", "ts": "30", "thirty": "30",
    "40": "40", "kls": "40", "forty": "40",
    "41": "41", "45": "45", "48": "48",
    "50": "50", "pks": "50", "fifty": "50",
    "60": "60", "st60": "60", "sixty": "60",
    "80": "80", "asi": "80", "asti": "80", "eighty": "80",
    "90": "90", "nbe": "90", "ninety": "90",
    "100": "100", "sau": "100", "su": "100", "hundred": "100",
    "199": "199", "1000": "1000", "hjr": "1000", "hazar": "1000", "thousand": "1000",
    "16000": "16000",
    "%": "prtst", "prtst": "prtst", "percent": "prtst", "prtisat": "prtst",
}


def _phonetic_skeleton(token: str) -> str:
    """Normalize Latin, Devanagari, and Urdu/Perso-Arabic tokens to a unified consonant skeleton for cross-script alignment."""
    raw = str(token or "").strip().lower()
    raw = re.sub(r"[₹$]", "", raw).replace("%", " percent ")
    raw = re.sub(r"[\u064b-\u065f\u0670]", "", raw)  # strip Arabic/Urdu harakat diacritics
    raw = re.sub(r"[,._'\"`!?।|():;\[\]{}<>—–\-/\\،۔؟]+", "", raw)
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
        elif ch in _URDU_ARABIC_PHONETIC_MAP:
            out_chars.append(_URDU_ARABIC_PHONETIC_MAP[ch])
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
    # Preserve initial char while dropping weak medial vowels/y so Devanagari/Urdu/Latin vowel drift aligns cleanly.
    skel = text[0] + re.sub(r"[aeiouy]", "", text[1:])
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
    if low in ("ne", "nepali"):
        return "ne"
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


def _clean_asr_hallucinations(asr_words: List[Tuple[str, float, float]]) -> List[Tuple[str, float, float]]:
    """Strip Whisper repetition-loop tails (e.g. same token >=4x in a row) & zero-duration spam bursts."""
    if not asr_words:
        return []
    cleaned: List[Tuple[str, float, float]] = []
    i = 0
    n = len(asr_words)
    while i < n:
        w, st, en = asr_words[i]
        norm = re.sub(r"\W+", "", w.lower())
        # Detect consecutive identical token loops (>=4 in a row)
        j = i + 1
        while j < n and norm and re.sub(r"\W+", "", asr_words[j][0].lower()) == norm:
            j += 1
        if (j - i) >= 4:
            cleaned.append((w, st, max(st + 0.04, en)))
            i = j
            continue
        # Detect zero-duration collapsed burst (>=5 words sharing identical start timestamp)
        k = i + 1
        while k < n and abs(asr_words[k][1] - st) < 0.012 and (asr_words[k][2] - asr_words[k][1]) < 0.015:
            k += 1
        if (k - i) >= 5:
            cleaned.append((w, st, max(st + 0.05, asr_words[k - 1][2])))
            i = k
            continue
        cleaned.append((w, st, max(st + 0.02, en)))
        i += 1
    return cleaned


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
    """O(m*W) Banded weighted DP supporting 1-1, 1-2, and 2-1 matches across ANY gap length (never bails out on long scripts!)."""
    m = i2 - i1
    n = j2 - j1
    if m <= 0 or n <= 0:
        return 0

    band = max(48, abs(m - n) + 36)
    neg_inf = -1e9
    dp: List[Dict[int, float]] = [{} for _ in range(m + 1)]
    bt: List[Dict[int, Tuple[int, int, str]]] = [{} for _ in range(m + 1)]
    dp[0][0] = 0.0
    for j in range(1, min(n, band) + 1):
        dp[0][j] = -0.08 * j
        bt[0][j] = (0, j - 1, "skip_asr")

    for i in range(1, m + 1):
        jc = int(round((i * n) / max(1, m)))
        j_lo = max(0, jc - band)
        j_hi = min(n, jc + band)
        r1 = ref_skels[i1 + i - 1]
        r2 = (ref_skels[i1 + i - 2] + r1) if i >= 2 else ""
        dp_i = dp[i]
        bt_i = bt[i]
        dp_im1 = dp[i - 1]
        dp_im2 = dp[i - 2] if i >= 2 else {}
        for j in range(j_lo, j_hi + 1):
            best_sc = neg_inf
            best_op: Optional[Tuple[int, int, str]] = None
            if j in dp_im1:
                c = dp_im1[j] - 0.12
                if c > best_sc:
                    best_sc, best_op = c, (i - 1, j, "skip_ref")
            if (j - 1) in dp_i:
                c = dp_i[j - 1] - 0.08
                if c > best_sc:
                    best_sc, best_op = c, (i, j - 1, "skip_asr")
            if j >= 1 and (j - 1) in dp_im1:
                a1 = asr_skels[j1 + j - 1]
                sim11 = _phonetic_sim(r1, a1)
                if sim11 >= 0.48:
                    c = dp_im1[j - 1] + (sim11 * 1.4)
                    if c > best_sc:
                        best_sc, best_op = c, (i - 1, j - 1, "m11")
            if j >= 2 and (j - 2) in dp_im1:
                a12 = asr_skels[j1 + j - 2] + asr_skels[j1 + j - 1]
                sim12 = _phonetic_sim(r1, a12)
                if sim12 >= 0.64:
                    c = dp_im1[j - 2] + (sim12 * 1.8)
                    if c > best_sc:
                        best_sc, best_op = c, (i - 1, j - 2, "m12")
            if i >= 2 and j >= 1 and (j - 1) in dp_im2:
                sim21 = _phonetic_sim(r2, asr_skels[j1 + j - 1])
                if sim21 >= 0.64:
                    c = dp_im2[j - 1] + (sim21 * 1.8)
                    if c > best_sc:
                        best_sc, best_op = c, (i - 2, j - 1, "m21")
            if best_op is not None:
                dp_i[j] = best_sc
                bt_i[j] = best_op

    if n not in bt[m]:
        return 0
    matched = 0
    ci, cj = m, n
    while ci > 0 or cj > 0:
        step = bt[ci].get(cj)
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
    """Align script tokens against ASR words via cross-script phonetic anchoring + banded 1:2/2:1 DP + acoustic gaps."""
    words, ratio, _ = _align_tokens_dp_detailed(tokens, asr_words, total_dur, speech_spans=speech_spans)
    return words, ratio


def _align_tokens_dp_detailed(
    tokens: List[str],
    asr_words: List[Tuple[str, float, float]],
    total_dur: float,
    speech_spans: Optional[List[Tuple[float, float]]] = None,
) -> Tuple[List[Dict[str, Any]], float, List[float]]:
    """Align script tokens and also return per-quarter match ratios so dropped-audio Whisper runs are always caught."""
    if not tokens:
        return [], 0.0, [1.0, 1.0, 1.0, 1.0]
    cleaned_asr = _clean_asr_hallucinations(asr_words)
    if not cleaned_asr:
        return [], 0.0, [0.0, 0.0, 0.0, 0.0]

    ref_skels = [_phonetic_skeleton(t) for t in tokens]
    asr_skels = [_phonetic_skeleton(w) for w, _, _ in cleaned_asr]
    sm = difflib.SequenceMatcher(None, ref_skels, asr_skels, autojunk=False)

    assigned: List[Optional[Tuple[float, float]]] = [None] * len(tokens)
    matched_tokens = 0
    raw_opcodes = sm.get_opcodes()
    n_ref = max(1, len(tokens))
    n_asr = max(1, len(cleaned_asr))
    # Keep multi-token anchors or positionally consistent distinctive content words; demote lonely short or distant words to banded DP.
    anchors: List[Tuple[int, int, int, int]] = []
    for tag, i1, i2, j1, j2 in raw_opcodes:
        if tag != "equal":
            continue
        span_len = i2 - i1
        is_lone_short = (span_len == 1) and (len(ref_skels[i1]) <= 2)
        pos_jump = abs((i1 / n_ref) - (j1 / n_asr))
        if is_lone_short or (span_len == 1 and pos_jump > 0.25):
            continue
        anchors.append((i1, i2, j1, j2))

    last_i = 0
    last_j = 0
    for i1, i2, j1, j2 in [*anchors, (len(tokens), len(tokens), len(cleaned_asr), len(cleaned_asr))]:
        if i1 > last_i and j1 > last_j:
            matched_tokens += _align_local_gap_dp(
                ref_skels, asr_skels, cleaned_asr, last_i, i1, last_j, j1, tokens, assigned
            )
        for k in range(i2 - i1):
            _, st, en = cleaned_asr[j1 + k]
            if ref_skels[i1 + k]:
                matched_tokens += 1
            assigned[i1 + k] = (st, max(st + 0.05, en))
        last_i = i2
        last_j = j2

    # Measure per-quarter real ASR match density BEFORE gap interpolation (catches Whisper dropping half the track!)
    matched_flags = [a is not None for a in assigned]
    quarter_ratios: List[float] = []
    if len(tokens) >= 16:
        for q in range(4):
            q0 = (q * len(tokens)) // 4
            q1 = ((q + 1) * len(tokens)) // 4
            q_slice = matched_flags[q0:q1]
            quarter_ratios.append(round(sum(1 for f in q_slice if f) / max(1, len(q_slice)), 3))
    else:
        r_all = round(sum(1 for f in matched_flags if f) / max(1, len(matched_flags)), 3)
        quarter_ratios = [r_all, r_all, r_all, r_all]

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
    return out, match_ratio, quarter_ratios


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
    # Fast & anti-hallucination DP profile:
    # - base/tiny use beam_size=1 (~2s, 90-97% Hindi/Hinglish match via Urdu+Devanagari phonetic skeleton!)
    # - small uses beam_size=2 (prevents beam=1 dropping half the audio on mixed Hinglish + numbers!)
    # - repetition_penalty=1.1 + no_repeat_ngram_size=3 stops trailing Whisper repetition loops!
    eff_beam = 2 if model_name in ("small", "medium") else 1
    kwargs: Dict[str, Any] = {
        "beam_size": eff_beam,
        "best_of": 1,
        "word_timestamps": True,
        "condition_on_previous_text": False,
        "vad_filter": False,
        "repetition_penalty": 1.1,
        "no_repeat_ngram_size": 3,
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
    return _clean_asr_hallucinations(words)


def _align_whisper(
    script_text: str,
    audio_path: Path,
    total_dur: float = 0.0,
    local_only: bool = False,
    language: str = "",
    speech_spans: Optional[List[Tuple[float, float]]] = None,
) -> Optional[Tuple[List[Dict[str, Any]], str, Dict[str, Any]]]:
    """Word-exact ASR match using best faster_whisper/whisper model + cross-script banded DP + strict sync gates."""
    tokens = [t for t in re.split(r"\s+", script_text.strip()) if t]
    if not tokens:
        return [], "none", {"match_ratio": 1.0, "coverage": 1.0, "quarter_match_ratios": [1.0, 1.0, 1.0, 1.0]}

    lang_code = _infer_whisper_language(language, script_text)
    if speech_spans is None and audio_path.exists():
        speech_spans = _detect_acoustic_speech_spans(audio_path, total_dur)

    # Desktop: base (~2s, 90-97% w/ Urdu+Dev phonetic map) -> small (beam=2 fallback) -> tiny
    # Android: base (~140MB int8) -> tiny (never start with tiny on Hindi/Hinglish!)
    prof = get_mobile_render_profile()
    model_order = tuple(prof.get("whisper_models") or ("base", "small", "tiny"))
    best_result: Optional[Tuple[List[Dict[str, Any]], str, float, Dict[str, Any]]] = None

    def _eval_asr(asr_words: List[Tuple[str, float, float]], tag: str) -> Optional[Tuple[List[Dict[str, Any]], str, float, Dict[str, Any]]]:
        if len(asr_words) < max(3, int(len(tokens) * 0.52)):
            return None
        eff_dur = total_dur or asr_words[-1][2]
        aligned, ratio, q_ratios = _align_tokens_dp_detailed(
            tokens,
            asr_words,
            eff_dur,
            speech_spans=speech_spans,
        )
        end_cov = (asr_words[-1][2] / max(0.5, eff_dur)) if eff_dur > 0 else 1.0
        start_cov = (asr_words[0][1] / max(0.5, eff_dur)) if eff_dur > 0 else 0.0
        min_q = min(q_ratios) if q_ratios else ratio
        meta = {
            "match_ratio": round(ratio, 3),
            "coverage": round(min(1.0, end_cov), 3),
            "start_offset_ratio": round(start_cov, 3),
            "asr_word_count": len(asr_words),
            "script_word_count": len(tokens),
            "quarter_match_ratios": q_ratios,
            "min_quarter_match": round(min_q, 3),
            "passed_sync_gate": bool(ratio >= 0.50 and end_cov >= 0.78 and start_cov <= 0.18 and min_q >= 0.20),
        }
        return aligned, tag, ratio, meta

    for model_name in model_order:
        # On Hindi/Hinglish/Nepali, skip tiny if we already have a strong candidate or unless it's the last resort
        try:
            asr_words = _transcribe_faster_whisper(audio_path, model_name, lang_code, local_only=local_only)
        except (MemoryError, OSError, Exception):
            asr_words = []
        ev = _eval_asr(asr_words, f"faster_whisper_{model_name}_dp")
        if ev is None:
            continue
        aligned, tag, ratio, meta = ev
        if ratio >= 0.65 and meta["coverage"] >= 0.85 and meta["start_offset_ratio"] <= 0.15 and meta["min_quarter_match"] >= 0.30:
            return aligned, tag, meta
        if best_result is None or (meta["passed_sync_gate"] and not best_result[3]["passed_sync_gate"]) or (
            meta["passed_sync_gate"] == best_result[3]["passed_sync_gate"] and ratio > best_result[2]
        ):
            best_result = (aligned, tag, ratio, meta)

    if (best_result is None or not best_result[3]["passed_sync_gate"]) and not local_only:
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
                    asr_words = _clean_asr_hallucinations([
                        (str(w.get("word", "")).strip(), float(w.get("start", 0.0)), float(w.get("end", 0.0)))
                        for s in res.get("segments", [])
                        for w in s.get("words", [])
                        if str(w.get("word", "")).strip()
                    ])
                    ev = _eval_asr(asr_words, f"openai_whisper_{model_name}_dp")
                    if ev is None:
                        continue
                    aligned, tag, ratio, meta = ev
                    if ratio >= 0.65 and meta["passed_sync_gate"]:
                        return aligned, tag, meta
                    if best_result is None or (meta["passed_sync_gate"] and ratio > best_result[2]):
                        best_result = (aligned, tag, ratio, meta)
                except Exception:
                    continue
        except Exception:
            pass

    # Strictly reject hallucinated / half-dropped Whisper outputs (never accept <50% match or failed sync gate!)
    if best_result and best_result[3]["passed_sync_gate"]:
        return best_result[0], best_result[1], best_result[3]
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
    """Map sentence/clause token groups onto real acoustic silence boundaries via monotonic pause-energy DP (zero-Whisper phone fallback)."""
    clauses: List[List[str]] = []
    clause_strength: List[float] = []
    cur: List[str] = []
    for tok in tokens:
        cur.append(tok)
        t_clean = tok.rstrip("\"'”’)]")
        if re.search(r"[।.!?]+$", t_clean):
            clauses.append(cur)
            clause_strength.append(3.0)
            cur = []
        elif len(cur) >= 4 and re.search(r"[,;:—–]+$", t_clean):
            clauses.append(cur)
            clause_strength.append(1.4)
            cur = []
    if cur:
        clauses.append(cur)
        clause_strength.append(3.0)

    def _fill_segment_into_spans(seg_tokens: List[str], seg_spans: List[Tuple[float, float]]) -> List[Dict[str, Any]]:
        total_speech = sum(max(0.04, en - st) for st, en in seg_spans) or 0.2
        weights = _token_weights(seg_tokens)
        w_sum = sum(weights) or 1.0
        res: List[Dict[str, Any]] = []
        cum = 0.0
        for i, (tok, w) in enumerate(zip(seg_tokens, weights)):
            word_dur = (w / w_sum) * total_speech
            st = _speech_offset_to_time(cum, seg_spans)
            en_off = total_speech if i == len(seg_tokens) - 1 else (cum + word_dur)
            en = _speech_offset_to_time(en_off, seg_spans)
            if en <= st:
                en = st + 0.04
            res.append({"word": tok, "start": round(st, 3), "end": round(en, 3)})
            cum = en_off
        return res

    if len(clauses) <= 1 or len(spans) <= 1:
        return _fill_segment_into_spans(tokens, spans)

    if len(clauses) == len(spans):
        out: List[Dict[str, Any]] = []
        for clause_toks, sp in zip(clauses, spans):
            out.extend(_fill_segment_into_spans(clause_toks, [sp]))
        return out

    # Acoustic Pause-Energy DP: align major sentence/clause breaks cleanly to the real acoustic silence pauses
    # whose cumulative speech-time proportion best matches the script's cumulative syllable weights!
    c_wts = [sum(_token_weights(c)) for c in clauses]
    total_cw = sum(c_wts) or 1.0
    cum_c_frac = []
    acc = 0.0
    for w in c_wts:
        acc += w
        cum_c_frac.append(acc / total_cw)

    s_durs = [max(0.05, en - st) for st, en in spans]
    total_sd = sum(s_durs) or 1.0
    cum_s_frac = []
    acc_s = 0.0
    for d in s_durs:
        acc_s += d
        cum_s_frac.append(acc_s / total_sd)
    pause_durs = [max(0.0, spans[j + 1][0] - spans[j][1]) for j in range(len(spans) - 1)]

    # Pick anchor boundaries matching major clauses to real pause positions monotonically
    m_c = len(clauses)
    n_s = len(spans)
    if m_c < n_s:
        # More acoustic speech spans than clauses: assign each clause boundary i -> span boundary j (monotonic)
        inf = 1e9
        dp = [[inf] * n_s for _ in range(m_c)]
        bt = [[-1] * n_s for _ in range(m_c)]
        for j in range(n_s - (m_c - 1)):
            pause_bonus = min(0.10, pause_durs[j] * 0.14) if j < len(pause_durs) else 0.0
            dp[0][j] = abs(cum_c_frac[0] - cum_s_frac[j]) - pause_bonus * (clause_strength[0] / 3.0)
        for i in range(1, m_c):
            j_end_cap = n_s - 1 if i == m_c - 1 else (n_s - (m_c - i))
            j_start_min = i
            for j in range(j_start_min, j_end_cap + 1):
                if i == m_c - 1 and j != n_s - 1:
                    continue
                pause_bonus = min(0.10, pause_durs[j] * 0.14) if j < len(pause_durs) else 0.0
                step_cost = abs(cum_c_frac[i] - cum_s_frac[j]) - pause_bonus * (clause_strength[i] / 3.0)
                best_prev = inf
                best_k = -1
                for prev_j in range(i - 1, j):
                    if dp[i - 1][prev_j] < best_prev:
                        best_prev = dp[i - 1][prev_j]
                        best_k = prev_j
                if best_k >= 0:
                    dp[i][j] = best_prev + step_cost
                    bt[i][j] = best_k
        if dp[m_c - 1][n_s - 1] < inf / 2:
            chosen = [0] * m_c
            cur_j = n_s - 1
            for i in range(m_c - 1, -1, -1):
                chosen[i] = cur_j
                cur_j = bt[i][cur_j]
            out = []
            prev_s = 0
            for i, end_s in enumerate(chosen):
                out.extend(_fill_segment_into_spans(clauses[i], spans[prev_s : end_s + 1]))
                prev_s = end_s + 1
            return out
    else:
        # More clauses than acoustic spans: group clauses cleanly onto spans via cumulative weight matching
        inf = 1e9
        dp = [[inf] * m_c for _ in range(n_s)]
        bt = [[-1] * m_c for _ in range(n_s)]
        for j in range(m_c - (n_s - 1)):
            dp[0][j] = abs(cum_s_frac[0] - cum_c_frac[j]) - (0.04 if clause_strength[j] >= 2.5 else 0.0)
        for i in range(1, n_s):
            j_end_cap = m_c - 1 if i == n_s - 1 else (m_c - (n_s - i))
            for j in range(i, j_end_cap + 1):
                if i == n_s - 1 and j != m_c - 1:
                    continue
                step_cost = abs(cum_s_frac[i] - cum_c_frac[j]) - (0.04 if clause_strength[j] >= 2.5 else 0.0)
                best_prev = inf
                best_k = -1
                for prev_j in range(i - 1, j):
                    if dp[i - 1][prev_j] < best_prev:
                        best_prev = dp[i - 1][prev_j]
                        best_k = prev_j
                if best_k >= 0:
                    dp[i][j] = best_prev + step_cost
                    bt[i][j] = best_k
        if dp[n_s - 1][m_c - 1] < inf / 2:
            chosen = [0] * n_s
            cur_j = m_c - 1
            for i in range(n_s - 1, -1, -1):
                chosen[i] = cur_j
                cur_j = bt[i][cur_j]
            out = []
            prev_c = 0
            for i, end_c in enumerate(chosen):
                grp_toks = [t for c in clauses[prev_c : end_c + 1] for t in c]
                out.extend(_fill_segment_into_spans(grp_toks, [spans[i]]))
                prev_c = end_c + 1
            return out

    return _fill_segment_into_spans(tokens, spans)


def align_words_to_audio_detailed(
    script_text: str,
    audio_path: Path,
    total_duration_sec: float,
    align_mode: str = "auto",
    hint_spans: Optional[List[Tuple[float, float]]] = None,
    language: str = "",
) -> Tuple[List[Dict[str, Any]], str, Dict[str, Any]]:
    """Align exact script tokens using cross-script Whisper DP match + sync gates, WebVTT/acoustic pause spans, or syllable weighting."""
    tokens = [t for t in re.split(r"\s+", script_text.strip()) if t]
    if not tokens:
        return [], "none", {"match_ratio": 1.0, "coverage": 1.0, "passed_sync_gate": True}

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
        # On fresh installs where faster_whisper is installed but not yet cached, auto mode downloads base once unless DEEPDOC_OFFLINE=1
        if (
            w_res is None
            and mode == "auto"
            and os.environ.get("DEEPDOC_OFFLINE", "").strip().lower() not in ("1", "true", "yes")
            and importlib.util.find_spec("faster_whisper") is not None
        ):
            w_res = _align_whisper(
                script_text,
                audio_path,
                total_duration_sec,
                local_only=False,
                language=language,
                speech_spans=spans,
            )
        if w_res:
            return w_res[0], w_res[1], w_res[2]

    method_tag = "acoustic_silencedetect" if len(spans) > 1 else "syllable_weighted"
    if len(spans) <= 1 and hint_spans:
        spans = hint_spans
        method_tag = "tts_vtt_spans"
    elif hint_spans and len(hint_spans) > len(spans):
        spans = hint_spans
        method_tag = "tts_vtt_acoustic_hybrid"

    return _align_clauses_to_spans(tokens, spans), method_tag, {
        "match_ratio": None,
        "coverage": 1.0,
        "speech_spans_count": len(spans),
        "script_word_count": len(tokens),
        "passed_sync_gate": False,
    }


def align_words_to_audio(
    script_text: str,
    audio_path: Path,
    total_duration_sec: float,
    align_mode: str = "auto",
    hint_spans: Optional[List[Tuple[float, float]]] = None,
    language: str = "",
) -> Tuple[List[Dict[str, Any]], str]:
    """Align exact script tokens using phonetic Whisper DP match, WebVTT/acoustic pause spans, or syllable weighting."""
    words, method_tag, _ = align_words_to_audio_detailed(
        script_text=script_text,
        audio_path=audio_path,
        total_duration_sec=total_duration_sec,
        align_mode=align_mode,
        hint_spans=hint_spans,
        language=language,
    )
    return words, method_tag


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


def _parse_cartesia_sse_stream(raw_text: str) -> Tuple[bytes, List[Dict[str, Any]]]:
    """Parse Cartesia POST /tts/sse response lines into raw PCM bytes + exact native word_timestamps."""
    pcm_chunks: List[bytes] = []
    words_out: List[Dict[str, Any]] = []
    for line in raw_text.splitlines():
        s = line.strip()
        if not s.startswith("data:"):
            continue
        payload_str = s[5:].strip()
        if not payload_str or payload_str == "[DONE]":
            continue
        try:
            ev = json.loads(payload_str)
        except Exception:
            continue
        ev_type = str(ev.get("type") or "").lower()
        if ev_type == "chunk" and ev.get("data"):
            try:
                pcm_chunks.append(base64.b64decode(ev["data"]))
            except Exception:
                pass
        elif ev_type == "timestamps" or isinstance(ev.get("word_timestamps"), dict):
            wt = ev.get("word_timestamps") or {}
            ws = wt.get("words") or []
            sts = wt.get("start") or []
            ens = wt.get("end") or []
            for w_txt, st, en in zip(ws, sts, ens):
                txt = str(w_txt or "").strip()
                if txt:
                    st_f = float(st)
                    en_f = max(st_f + 0.03, float(en))
                    words_out.append({"word": txt, "start": round(st_f, 3), "end": round(en_f, 3)})
    return b"".join(pcm_chunks), words_out


def _synthesize_cartesia(
    script_text: str,
    out_mp3: Path,
    voice: str,
    lang_code: str,
    emotion: str,
    api_key: str,
) -> Tuple[bool, str, Optional[List[Dict[str, Any]]]]:
    """Synthesize Cartesia neural VO via /tts/sse (native millisecond word_timestamps — zero Whisper needed on phones!) with /tts/bytes fallback."""
    ffmpeg_bin = shutil.which("ffmpeg")
    if not ffmpeg_bin:
        return False, "", None
    voice_id = _resolve_cartesia_voice_id(voice, api_key)
    em_clean = (emotion or "curious").strip().lower()
    s3_em = SONIC3_EMOTION_ALIASES.get(em_clean, em_clean)
    if s3_em in ("neutral", "auto", "default", ""):
        s3_em = "curious"
    em_tags = EMOTION_MAP.get(em_clean, [])

    # Path 1: /tts/sse with add_timestamps=True + native Sonic 3.6 generation_config!
    for model_id in ("sonic-3.6", "sonic-3", "sonic-2"):
        vdict: Dict[str, Any] = {"mode": "id", "id": voice_id}
        sse_payload: Dict[str, Any] = {
            "model_id": model_id,
            "transcript": script_text,
            "voice": vdict,
            "output_format": {"container": "raw", "encoding": "pcm_s16le", "sample_rate": 44100},
            "language": lang_code,
            "add_timestamps": True,
        }
        if model_id.startswith("sonic-3"):
            sse_payload["generation_config"] = {"emotion": s3_em, "speed": 1.01, "volume": 1.03}
            api_ver = "2026-08-14"
        else:
            if em_tags:
                vdict["__experimental_controls"] = {"emotion": em_tags}
            api_ver = "2025-04-16"
        req_sse = urllib.request.Request(
            "https://api.cartesia.ai/tts/sse",
            data=json.dumps(sse_payload).encode("utf-8"),
            headers={
                "Cartesia-Version": api_ver,
                "X-API-Key": api_key,
                "Authorization": f"Bearer {api_key}",
                "Content-Type": "application/json",
                "Accept": "text/event-stream",
            },
            method="POST",
        )
        try:
            with urllib.request.urlopen(req_sse, timeout=120) as resp:
                sse_text = resp.read().decode("utf-8", errors="replace")
            pcm_bytes, ts_words = _parse_cartesia_sse_stream(sse_text)
            if len(pcm_bytes) > 4000:
                with tempfile.TemporaryDirectory(prefix="vp_cartesia_sse_") as tmp:
                    pcm_path = Path(tmp) / "vo.pcm"
                    pcm_path.write_bytes(pcm_bytes)
                    out_mp3.parent.mkdir(parents=True, exist_ok=True)
                    r = subprocess.run(
                        [
                            ffmpeg_bin, "-y", "-f", "s16le", "-ar", "44100", "-ac", "1",
                            "-i", str(pcm_path), "-c:a", "libmp3lame", "-b:a", "192k", str(out_mp3),
                        ],
                        stdout=subprocess.DEVNULL,
                        stderr=subprocess.PIPE,
                        text=True,
                    )
                    if r.returncode == 0 and out_mp3.exists() and out_mp3.stat().st_size > 1000:
                        return True, model_id, (ts_words if len(ts_words) >= 2 else None)
        except Exception:
            continue

    # Path 2: Standard /tts/bytes fallback
    for model_id in ("sonic-3.6", "sonic-3", "sonic-2"):
        vdict2: Dict[str, Any] = {"mode": "id", "id": voice_id}
        payload: Dict[str, Any] = {
            "model_id": model_id,
            "transcript": script_text,
            "voice": vdict2,
            "output_format": {"container": "wav", "encoding": "pcm_s16le", "sample_rate": 44100},
            "language": lang_code,
        }
        if model_id.startswith("sonic-3"):
            payload["generation_config"] = {"emotion": s3_em, "speed": 1.01, "volume": 1.03}
            api_ver2 = "2026-08-14"
        else:
            if em_tags:
                vdict2["__experimental_controls"] = {"emotion": em_tags}
            api_ver2 = "2024-06-10"
        req = urllib.request.Request(
            "https://api.cartesia.ai/tts/bytes",
            data=json.dumps(payload).encode("utf-8"),
            headers={"Cartesia-Version": api_ver2, "X-API-Key": api_key, "Content-Type": "application/json"},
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
                    return True, model_id, None
        except urllib.error.HTTPError:
            continue
    return False, "", None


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


def _synthesize_edge(script_text: str, out_mp3: Path, language: str) -> Tuple[bool, List[Tuple[float, float]], List[Dict[str, Any]]]:
    edge_bin = shutil.which("edge-tts")
    if edge_bin:
        cmd_prefix: List[str] = [edge_bin]
    elif importlib.util.find_spec("edge_tts") is not None:
        cmd_prefix = [sys.executable, "-m", "edge_tts"]
    else:
        return False, [], []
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
            return ok, [], []
        vtt_spans = _parse_vtt_spans(vtt_path)
        vtt_words = [{"word": w, "start": st, "end": en} for w, st, en in _parse_vtt_word_tuples(vtt_path)]
        return ok, vtt_spans, vtt_words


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
    max_pause_sec: float = 0.32,
    api_key: Optional[str] = None,
    save_key: bool = True,
) -> Dict[str, Any]:
    """
    Synthesize neural VO (Cartesia SSE w/ native word_timestamps / ElevenLabs / Gemini TTS / OpenAI / edge-tts w/ VTT word cues / macOS)
    OR ingest pre-generated Google AI Studio / custom audio (`input_audio`),
    with local private API key auto-loading (`~/.deepdoc/credentials.json` — save once, never re-ask!),
    leading/trailing dead-air trim + internal pause tightening (`max_pause_sec`) + millisecond word-match alignment (`plans/vo_words.json`).
    """
    out_mp3 = project_dir / "media" / "audio" / "voiceover.mp3"
    vo_words_path = project_dir / "plans" / "vo_words.json"
    vo_words_path.parent.mkdir(parents=True, exist_ok=True)

    clean_spoken = strip_expression_tags(script_text) or script_text
    prov_req = (provider or "auto").strip().lower()
    if prov_req in ("google", "google_ai_studio", "aistudio"):
        prov_req = "gemini"

    # If the user supplied an API key inline, save it privately on their device (~/.deepdoc/credentials.json)
    # so they are NEVER asked for it again on future projects!
    clean_inline_key = str(api_key or "").strip()
    if clean_inline_key and prov_req in ("cartesia", "elevenlabs", "gemini", "openai") and save_key:
        save_api_key(prov_req, clean_inline_key)

    cartesia_key = clean_inline_key if (clean_inline_key and prov_req == "cartesia") else get_api_key("cartesia")[0]
    eleven_key = clean_inline_key if (clean_inline_key and prov_req == "elevenlabs") else get_api_key("elevenlabs")[0]
    gemini_key = clean_inline_key if (clean_inline_key and prov_req == "gemini") else get_api_key("gemini")[0]
    openai_key = clean_inline_key if (clean_inline_key and prov_req == "openai") else get_api_key("openai")[0]
    lang_code = "en" if language == "english" else ("ne" if language == "nepali" else "hi")

    def _eff_voice(prov_name: str, requested_voice: str) -> str:
        req_v = str(requested_voice or "").strip()
        if req_v and req_v.lower() != "auto":
            return req_v
        return get_saved_default_voice(prov_name) or "anuj"

    used_provider = ""
    used_model = ""
    provider_words: Optional[List[Dict[str, Any]]] = None
    provider_align_tag = ""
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
            ok, used_model, provider_words = _synthesize_cartesia(clean_spoken, out_mp3, _eff_voice("cartesia", voice), lang_code, emotion, cartesia_key)
            if ok:
                used_provider = "cartesia"
                if provider_words:
                    provider_align_tag = "cartesia_sse_word_timestamps"
        except (urllib.error.URLError, TimeoutError, OSError):
            if prov_req == "cartesia":
                raise
    elif prov_req == "cartesia" and not cartesia_key:
        raise RuntimeError("Cartesia API key not found (save once via `engine.py keys set --provider cartesia --key ...` or set CARTESIA_API_KEY).")

    if not used_provider and prov_req in ("auto", "elevenlabs") and eleven_key:
        try:
            ok, used_model, provider_words = _synthesize_elevenlabs(clean_spoken, out_mp3, _eff_voice("elevenlabs", voice), emotion, eleven_key)
            if ok:
                used_provider = "elevenlabs"
                if provider_words:
                    provider_align_tag = "elevenlabs_char_timestamps"
        except (urllib.error.URLError, TimeoutError, OSError):
            if prov_req == "elevenlabs":
                raise
    elif prov_req == "elevenlabs" and not eleven_key:
        raise RuntimeError("ElevenLabs API key not found (save once via `engine.py keys set --provider elevenlabs --key ...` or set ELEVENLABS_API_KEY).")

    if not used_provider and prov_req in ("auto", "gemini") and gemini_key:
        try:
            # Never send formatted_script UI instructions banner into Gemini TTS API!
            fmt = format_google_ai_studio_script(clean_spoken, language=language)
            spoken_body = script_text.strip() if ("<" in script_text and "====" not in script_text) else fmt["script_box_text"]
            tts_text = f"{fmt['style_instructions']}:\n\n{spoken_body}"
            ok, used_model = _synthesize_gemini(tts_text, out_mp3, _eff_voice("gemini", voice), gemini_key)
            if ok:
                used_provider = "gemini_tts"
        except (urllib.error.URLError, TimeoutError, OSError):
            if prov_req == "gemini":
                raise
    elif prov_req == "gemini" and not gemini_key:
        raise RuntimeError("Gemini API key not found (save once via `engine.py keys set --provider gemini --key ...` or set GEMINI_API_KEY).")

    if not used_provider and prov_req in ("auto", "openai") and openai_key:
        try:
            ok, used_model = _synthesize_openai(clean_spoken, out_mp3, _eff_voice("openai", voice), emotion, openai_key)
            if ok:
                used_provider = "openai_tts"
        except (urllib.error.URLError, TimeoutError, OSError):
            if prov_req == "openai":
                raise
    elif prov_req == "openai" and not openai_key:
        raise RuntimeError("OpenAI API key not found (save once via `engine.py keys set --provider openai --key ...` or set OPENAI_API_KEY).")

    if not used_provider and prov_req in ("auto", "edge"):
        ok, hint_spans, vtt_words = _synthesize_edge(clean_spoken, out_mp3, language)
        if ok:
            used_provider = "edge_tts"
            used_model = EDGE_VOICES.get(language, EDGE_VOICES["english"])
            if vtt_words:
                provider_words = vtt_words
                provider_align_tag = "edge_tts_vtt_word_dp"

    if not used_provider:
        used_provider = _synthesize_macos_or_silence(clean_spoken, out_mp3, language)
        used_model = used_provider

    lead_trim = 0.0
    removed_pauses: List[Tuple[float, float]] = []
    if trim_silence and used_provider != "timed_silence_placeholder":
        dur, lead_trim = _trim_dead_air_inplace(out_mp3)
        if max_pause_sec and float(max_pause_sec) > 0.0:
            dur, removed_pauses = _tighten_internal_pauses_inplace(out_mp3, max_pause_sec=float(max_pause_sec))
    else:
        dur = probe_audio_duration(out_mp3)

    # Compulsory Anti-Robot `human-warm` Studio Vocal Finishing (0ms timing shift, pure FFmpeg)
    if used_provider != "timed_silence_placeholder":
        ffmpeg_bin = shutil.which("ffmpeg")
        if ffmpeg_bin and out_mp3.exists():
            warm_tmp = out_mp3.with_name(out_mp3.stem + "_warm.mp3")
            r_w = subprocess.run(
                [ffmpeg_bin, "-y", "-v", "error", "-i", str(out_mp3), "-af", HUMAN_WARM_VO_AF, "-ar", "48000", "-c:a", "libmp3lame", "-b:a", "192k", str(warm_tmp)],
                capture_output=True, text=True,
            )
            if r_w.returncode == 0 and warm_tmp.exists() and warm_tmp.stat().st_size > 1000:
                warm_tmp.replace(out_mp3)
            elif warm_tmp.exists():
                warm_tmp.unlink()

    if (lead_trim > 0.0 or removed_pauses) and hint_spans:
        remapped_spans: List[Tuple[float, float]] = []
        for st, en in hint_spans:
            nst = _remap_time_after_cuts(st, lead_trim, removed_pauses, dur)
            nen = max(nst + 0.04, _remap_time_after_cuts(en, lead_trim, removed_pauses, dur))
            if nen > nst:
                remapped_spans.append((nst, min(dur, nen)))
        hint_spans = remapped_spans

    align_stats: Dict[str, Any] = {}
    if provider_words and align_mode in ("auto", "match"):
        # Remap native Cartesia SSE / ElevenLabs / edge-tts VTT timestamps cleanly through lead_trim + tightened pauses!
        shifted: List[Tuple[str, float, float]] = []
        for w in provider_words:
            st = _remap_time_after_cuts(float(w["start"]), lead_trim, removed_pauses, dur)
            en = max(st + 0.04, _remap_time_after_cuts(float(w["end"]), lead_trim, removed_pauses, dur))
            shifted.append((str(w.get("word", "")), st, min(dur, en)))
        spoken_tokens = [t for t in re.split(r"\s+", clean_spoken.strip()) if t]
        if len(shifted) == len(spoken_tokens):
            words = [{"word": tok, "start": st, "end": en} for tok, (_, st, en) in zip(spoken_tokens, shifted)]
            p_ratio, p_q = 1.0, [1.0, 1.0, 1.0, 1.0]
        else:
            spans_post = _detect_acoustic_speech_spans(out_mp3, dur) if out_mp3.exists() else None
            words, p_ratio, p_q = _align_tokens_dp_detailed(spoken_tokens, shifted, dur, speech_spans=spans_post)
        align_used = provider_align_tag or "provider_word_timestamps"
        align_stats = {
            "match_ratio": round(p_ratio, 3),
            "coverage": 1.0,
            "quarter_match_ratios": p_q,
            "min_quarter_match": round(min(p_q) if p_q else p_ratio, 3),
            "script_word_count": len(words),
            "pauses_tightened_count": len(removed_pauses),
            "passed_sync_gate": bool(p_ratio >= 0.70),
        }
    else:
        words, align_used, align_stats = align_words_to_audio_detailed(
            clean_spoken, out_mp3, dur, align_mode=align_mode, hint_spans=hint_spans or None, language=language
        )
        align_stats["pauses_tightened_count"] = len(removed_pauses)

    vo_words_path.write_text(json.dumps(words, indent=2, ensure_ascii=False), encoding="utf-8")
    align_report_path = project_dir / "plans" / "vo_alignment_report.json"
    align_report_path.write_text(
        json.dumps(
            {
                "schema": "deepdoc-vo-alignment-report/v1",
                "alignment_method": align_used,
                "language": language,
                "audio_duration_sec": round(dur, 3),
                "word_count": len(words),
                "pauses_tightened_count": len(removed_pauses),
                **align_stats,
            },
            indent=2,
            ensure_ascii=False,
        ),
        encoding="utf-8",
    )
    dynamics = analyze_audio_dynamics(out_mp3, total_duration_sec=dur)
    dynamics_path = project_dir / "plans" / "audio_dynamics.json"
    dynamics_path.write_text(json.dumps(dynamics, indent=2, ensure_ascii=False), encoding="utf-8")

    return {
        "schema": "video-project-voiceover/v3",
        "provider": used_provider,
        "provider_model": used_model or used_provider,
        "alignment_method": align_used,
        "alignment_match_ratio": align_stats.get("match_ratio"),
        "alignment_coverage": align_stats.get("coverage"),
        "alignment_sync_passed": bool(align_stats.get("passed_sync_gate")),
        "pauses_tightened_count": len(removed_pauses),
        "alignment_report_path": str(align_report_path),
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
