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
import json
import os
import re
import shutil
import subprocess
import tempfile
import urllib.error
import urllib.request
from pathlib import Path
from typing import Any, Dict, List, Optional, Tuple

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
    """Remove Google AI Studio style headers and inline bracketed expression cues for clean alignment."""
    lines = []
    for ln in str(text or "").splitlines():
        if re.match(r"^\s*(?:Audio\s+Style\s+Direction|Style\s+Direction|Speaker\s+Style)\s*:", ln, re.IGNORECASE):
            continue
        lines.append(ln)
    body = " ".join(lines)
    body = re.sub(r"\[[^\]]{1,48}\]", " ", body)
    return re.sub(r"\s+", " ", body).strip()


def format_google_ai_studio_script(
    script_text: str,
    style_tone: str = "deep",
    language: str = "hinglish",
) -> Dict[str, Any]:
    """
    Format raw script into Google AI Studio expressive narration with:
      - High-depth Audio Style Direction header
      - Contextual inline emotional expression & pause cues on every beat/sentence
      - Recommended silence removal tip for crisp pacing
    """
    clean_spoken = strip_expression_tags(script_text)
    if str(style_tone or "deep").lower() in ("deep", "dramatic", "noir", "mystery"):
        style_header = (
            "Audio Style Direction: Deep, gravelly-warm baritone documentary narrator speaking "
            f"in natural {language}. Pacing starts with slow magnetic intrigue, builds intense crisp contrast "
            "during reversals, drops to an intimate near-whisper on secrets, and swells with authoritative depth on revelations."
        )
    else:
        style_header = (
            f"Audio Style Direction: Expressive, warm, articulate storyteller speaking in natural {language} "
            "with crisp emotional contrast, lively emphasis on key words, and natural breathing rhythm."
        )

    raw_sentences = [s.strip() for s in re.split(r"(?<=[.!?।])\s+", clean_spoken) if s.strip()]
    if not raw_sentences:
        raw_sentences = [clean_spoken]

    tagged_lines: List[str] = []
    tag_count = 0
    for idx, sent in enumerate(raw_sentences):
        low = sent.lower()
        chosen_tag = "[deep engaging tone]" if idx == 0 else ""
        for kws, tag in _EXPRESSION_CUE_RULES:
            if any(k in low for k in kws):
                chosen_tag = tag
                break
        if not chosen_tag:
            chosen_tag = "[warm authoritative cadence]" if idx % 2 == 0 else "[steady intrigued reflection]"
        pause = " [short dramatic pause]" if (idx < len(raw_sentences) - 1 and (sent.endswith("?") or "..." in sent or idx % 3 == 0)) else ""
        tagged_lines.append(f"{chosen_tag} {sent}{pause}".strip())
        tag_count += 1 + (1 if pause else 0)

    formatted_script = f"{style_header}\n\n" + "\n\n".join(tagged_lines)
    return {
        "schema": "video-project-aistudio-script/v1",
        "style_tone": style_tone,
        "language": language,
        "style_header": style_header,
        "formatted_script": formatted_script,
        "clean_spoken_script": clean_spoken,
        "tag_count": tag_count,
        "silence_removal_suggestion": (
            "Recommended: enable silence removal on the generated Google AI Studio audio "
            "(`silenceremove` is automatic unless `--no-trim-silence` is passed) so dead-air pauses never slow scene flow."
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
    "nepali": "ne-NP-SagarNeural",
    "english": "en-US-AndrewMultilingualNeural",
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
        "edge_tts": {"configured": bool(shutil.which("edge-tts")), "models": ["edge-neural"], "voices": list(EDGE_VOICES.values())},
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


def _align_tokens_dp(
    tokens: List[str],
    asr_words: List[Tuple[str, float, float]],
    total_dur: float,
) -> List[Dict[str, Any]]:
    """Align recognized spoken words (text, start, end) onto exact script tokens via SequenceMatcher."""
    norm = lambda s: re.sub(r"[^\w]", "", s.lower())
    ref_norm = [norm(t) for t in tokens]
    asr_norm = [norm(w) for w, _, _ in asr_words]
    sm = difflib.SequenceMatcher(None, ref_norm, asr_norm, autojunk=False)

    assigned: List[Optional[Tuple[float, float]]] = [None] * len(tokens)
    for tag, i1, i2, j1, j2 in sm.get_opcodes():
        if tag == "equal":
            for k in range(i2 - i1):
                _, st, en = asr_words[j1 + k]
                assigned[i1 + k] = (st, max(st + 0.05, en))
        elif tag == "replace" and j2 > j1 and i2 > i1:
            span_st = asr_words[j1][1]
            span_en = max(span_st + 0.08, asr_words[j2 - 1][2])
            sub_toks = tokens[i1:i2]
            weights = _token_weights(sub_toks)
            w_sum = sum(weights) or 1.0
            cur = span_st
            for k, wt in enumerate(weights):
                dur = (wt / w_sum) * (span_en - span_st)
                en = span_en if k == len(weights) - 1 else (cur + dur)
                assigned[i1 + k] = (cur, max(cur + 0.04, en))
                cur = en

    # Fill any remaining unmapped (deleted/missed) token gaps smoothly between nearest anchors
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
    return out


def _align_whisper(script_text: str, audio_path: Path, total_dur: float = 0.0, local_only: bool = False) -> Optional[Tuple[List[Dict[str, Any]], str]]:
    """Word-exact ASR match using faster_whisper (or openai-whisper fallback) + SequenceMatcher DP alignment."""
    tokens = [t for t in re.split(r"\s+", script_text.strip()) if t]
    if not tokens:
        return [], "none"

    asr_words: List[Tuple[str, float, float]] = []
    backend_tag = ""
    try:
        from faster_whisper import WhisperModel  # type: ignore

        if local_only:
            model = WhisperModel("tiny", device="cpu", compute_type="int8", cpu_threads=min(4, os.cpu_count() or 2), local_files_only=True)
        else:
            try:
                model = WhisperModel("tiny", device="cpu", compute_type="int8", cpu_threads=min(4, os.cpu_count() or 2), local_files_only=True)
            except Exception:
                model = WhisperModel("tiny", device="cpu", compute_type="int8", cpu_threads=min(4, os.cpu_count() or 2))
        segs, _ = model.transcribe(str(audio_path), beam_size=1, word_timestamps=True)
        for s in segs:
            if s.words:
                for w in s.words:
                    asr_words.append((str(w.word), float(w.start), float(w.end)))
        backend_tag = "faster_whisper_dp"
    except Exception:
        asr_words = []

    if not asr_words and not local_only:
        try:
            import whisper  # type: ignore

            m = whisper.load_model("tiny", device="cpu")
            res = m.transcribe(str(audio_path), word_timestamps=True, fp16=False)
            for s in res.get("segments", []):
                for w in s.get("words", []):
                    asr_words.append((str(w.get("word", "")), float(w.get("start", 0.0)), float(w.get("end", 0.0))))
            if asr_words:
                backend_tag = "openai_whisper_dp"
        except Exception:
            asr_words = []

    if len(asr_words) < max(3, len(tokens) // 3):
        return None
    return _align_tokens_dp(tokens, asr_words, total_dur or asr_words[-1][2]), backend_tag


def _speech_offset_to_time(offset: float, spans: List[Tuple[float, float]]) -> float:
    """Map continuous speech-time offset monotonically across real acoustic speech spans."""
    rem = max(0.0, offset)
    for st, en in spans:
        span_len = max(0.0, en - st)
        if rem <= span_len:
            return st + rem
        rem -= span_len
    return spans[-1][1]


def align_words_to_audio(
    script_text: str,
    audio_path: Path,
    total_duration_sec: float,
    align_mode: str = "auto",
    hint_spans: Optional[List[Tuple[float, float]]] = None,
) -> Tuple[List[Dict[str, Any]], str]:
    """Align exact script tokens using DP Whisper match, WebVTT/acoustic pause spans, or syllable weighting."""
    tokens = [t for t in re.split(r"\s+", script_text.strip()) if t]
    if not tokens:
        return [], "none"

    mode = (align_mode or "auto").strip().lower()
    if mode in ("whisper", "match", "auto"):
        w_res = _align_whisper(script_text, audio_path, total_duration_sec, local_only=(mode == "auto"))
        if w_res:
            return w_res

    spans = _detect_acoustic_speech_spans(audio_path, total_duration_sec) if audio_path.exists() else [(0.0, max(0.5, total_duration_sec))]
    method_tag = "acoustic_silencedetect" if len(spans) > 1 else "syllable_weighted"
    if len(spans) <= 1 and hint_spans:
        spans = hint_spans
        method_tag = "tts_vtt_spans"
    elif hint_spans and len(hint_spans) > len(spans):
        spans = hint_spans
        method_tag = "tts_vtt_acoustic_hybrid"

    total_speech = sum(max(0.05, en - st) for st, en in spans) or max(0.5, total_duration_sec)
    weights = _token_weights(tokens)
    w_sum = sum(weights) or 1.0

    # Map words continuously across ALL real speech spans with zero lost remainder time
    out: List[Dict[str, Any]] = []
    cum = 0.0
    for i, (tok, w) in enumerate(zip(tokens, weights)):
        word_dur = (w / w_sum) * total_speech
        st_off = cum
        en_off = total_speech if i == len(tokens) - 1 else (cum + word_dur)
        st = _speech_offset_to_time(st_off, spans)
        en = _speech_offset_to_time(en_off, spans)
        if en <= st:
            en = st + 0.05
        out.append({"word": tok, "start": round(st, 3), "end": round(en, 3)})
        cum = en_off
    return out, method_tag


def _resolve_cartesia_voice_id(voice: str, api_key: str) -> str:
    key = voice.strip().lower()
    if key in CARTESIA_VOICES:
        return CARTESIA_VOICES[key]["id"]
    if len(voice) == 36 and voice.count("-") == 4:
        return voice
    try:
        req = urllib.request.Request(
            "https://api.cartesia.ai/voices",
            headers={"X-API-Key": api_key, "Cartesia-Version": "2024-06-10"},
        )
        with urllib.request.urlopen(req, timeout=6) as resp:
            for item in json.loads(resp.read().decode("utf-8")):
                if key in item.get("name", "").lower():
                    return item["id"]
    except Exception:
        pass
    return CARTESIA_VOICES["anuj"]["id"]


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
    if not edge_bin:
        return False, []
    voice = EDGE_VOICES.get(language, EDGE_VOICES["english"])
    out_mp3.parent.mkdir(parents=True, exist_ok=True)
    with tempfile.TemporaryDirectory(prefix="vp_edge_") as tmp:
        vtt_path = Path(tmp) / "vo.vtt"
        r = subprocess.run(
            [edge_bin, "--voice", voice, "--text", script_text, "--write-media", str(out_mp3), "--write-subtitles", str(vtt_path)],
            stdout=subprocess.DEVNULL,
            stderr=subprocess.PIPE,
            text=True,
        )
        ok = r.returncode == 0 and out_mp3.exists() and out_mp3.stat().st_size > 1000
        if not ok:
            r2 = subprocess.run(
                [edge_bin, "--voice", voice, "--text", script_text, "--write-media", str(out_mp3)],
                stdout=subprocess.DEVNULL,
                stderr=subprocess.PIPE,
                text=True,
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
        ffmpeg_bin = shutil.which("ffmpeg")
        if ffmpeg_bin and src_audio != out_mp3:
            subprocess.run(
                [ffmpeg_bin, "-y", "-i", str(src_audio), "-c:a", "libmp3lame", "-b:a", "192k", str(out_mp3)],
                check=True,
                stdout=subprocess.DEVNULL,
                stderr=subprocess.PIPE,
            )
        elif src_audio != out_mp3:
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
            tts_text = script_text if "[" in script_text else format_google_ai_studio_script(clean_spoken, language=language)["formatted_script"]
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
        # Shift ElevenLabs exact char timestamps by leading trim & clamp cleanly to duration
        words = []
        for w in provider_words:
            st = max(0.0, min(dur - 0.04, round(float(w["start"]) - lead_trim, 3)))
            en = max(st + 0.04, min(dur, round(float(w["end"]) - lead_trim, 3)))
            words.append({"word": w["word"], "start": st, "end": en})
        align_used = "elevenlabs_char_timestamps"
    else:
        words, align_used = align_words_to_audio(
            clean_spoken, out_mp3, dur, align_mode=align_mode, hint_spans=hint_spans or None
        )

    vo_words_path.write_text(json.dumps(words, indent=2, ensure_ascii=False), encoding="utf-8")

    return {
        "schema": "video-project-voiceover/v3",
        "provider": used_provider,
        "provider_model": used_model or used_provider,
        "alignment_method": align_used,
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
