"""Voice Delivery-Pace Guard & Audio-Anchored Cue Resolver (Zero NumPy).

Inspired by digitalsamba/agent-video-toolkit `pacing.py` & `sync_timing.py`.
Ensures TTS / cloned narration matches our calm, non-rushed cutaway pacing:
  - Measures true spoken WPM (stripping [pause 1.0s], SSML <break/>, headers)
  - Applies pitch-preserving FFmpeg `atempo` clamping (--max-wpm 155, floor 0.85x)
  - Resolves `"cue:<phrase>"` timestamps directly from Whisper / `.captions.json`
    word arrays so visual beats stay 100% locked to spoken words (zero TTS drift).
"""

from __future__ import annotations
import json
import os
import re
import shutil
import subprocess
import tempfile
from typing import Any, Dict, List, Optional, Tuple

_MARKUP = re.compile(
    r"\[pause[^\]]*\]|<break[^>]*/?>|^\[(tone|instruct):[^\]]*\]\s*",
    re.IGNORECASE | re.MULTILINE,
)

WARN_FAST_WPM = 170.0
WARN_SLOW_WPM = 110.0
DEFAULT_CALM_MAX_WPM = 155.0
MIN_ATEMPO = 0.85


def spoken_text(text: str) -> str:
    return _MARKUP.sub(" ", text or "")


def count_words(text: str) -> int:
    return len(spoken_text(text).split())


def probe_duration(audio_path: str) -> Optional[float]:
    try:
        out = subprocess.run(
            ["ffprobe", "-v", "error", "-show_entries", "format=duration", "-of", "csv=p=0", str(audio_path)],
            capture_output=True, text=True, timeout=30, check=True,
        ).stdout.strip()
        return float(out)
    except Exception:
        return None


def measure_wpm(text: str, duration_s: Optional[float]) -> Optional[float]:
    if not duration_s or duration_s <= 0:
        return None
    w = count_words(text)
    return round(w / duration_s * 60.0, 1) if w > 0 else None


def pace_label(text: str, duration_s: Optional[float]) -> Tuple[Optional[float], Optional[str]]:
    wpm = measure_wpm(text, duration_s)
    if wpm is None or count_words(text) < 6:
        return wpm, None
    if wpm > WARN_FAST_WPM:
        return wpm, "fast"
    if wpm < WARN_SLOW_WPM:
        return wpm, "slow"
    return wpm, "ok"


def clamp_pace(audio_path: str, text: str, max_wpm: float = DEFAULT_CALM_MAX_WPM, min_atempo: float = MIN_ATEMPO) -> Dict[str, Any]:
    """Slow rushed narration cleanly via pitch-preserving FFmpeg `atempo`."""
    dur = probe_duration(audio_path)
    wpm = measure_wpm(text, dur)
    if wpm is None:
        return {"applied": False, "wpm": None, "error": "Could not measure WPM"}
    if wpm <= max_wpm:
        return {"applied": False, "wpm": wpm, "duration_s": round(dur, 2)}

    atempo = max(max_wpm / wpm, min_atempo)
    ext = os.path.splitext(audio_path)[1] or ".mp3"
    fd, tmp_path = tempfile.mkstemp(suffix=ext)
    os.close(fd)
    try:
        cmd = ["ffmpeg", "-y", "-v", "error", "-i", str(audio_path), "-filter:a", f"atempo={atempo:.4f}"]
        if ext.lower() == ".mp3":
            cmd += ["-b:a", "192k"]
        cmd.append(tmp_path)
        subprocess.run(cmd, check=True)
        shutil.move(tmp_path, audio_path)
        new_dur = probe_duration(audio_path)
        return {
            "applied": True,
            "old_wpm": wpm,
            "new_wpm": measure_wpm(text, new_dur),
            "atempo": round(atempo, 4),
            "floored": (max_wpm / wpm) < min_atempo,
            "duration_s": round(new_dur, 2) if new_dur else None,
        }
    finally:
        if os.path.exists(tmp_path):
            os.unlink(tmp_path)


def _find_phrase_time(words: List[Dict[str, Any]], phrase: str) -> Optional[float]:
    """Locate start time (seconds) of a spoken phrase inside Whisper/captions word array."""
    needle = re.sub(r"[^a-z0-9\s]", "", phrase.lower()).split()
    if not needle or not words:
        return None
    norm = [re.sub(r"[^a-z0-9]", "", str(w.get("word", w.get("text", ""))).lower()) for w in words]
    for i in range(len(norm) - len(needle) + 1):
        if norm[i:i + len(needle)] == needle:
            return float(words[i].get("start", words[i].get("startTime", 0.0)))
    return None


def resolve_cue_markers(bp: Dict[str, Any], captions_json_path: str) -> Dict[str, Any]:
    """Replace any `"cue:<spoken phrase>"` frame fields in `film.json` with exact audio-anchored frames."""
    with open(captions_json_path, "r", encoding="utf-8") as f:
        cdata = json.load(f)
    words = cdata if isinstance(cdata, list) else cdata.get("words", [])
    fps = int(bp.get("meta", {}).get("fps", 30))

    def _walk(node: Any) -> Any:
        if isinstance(node, dict):
            return {k: _walk(v) for k, v in node.items()}
        if isinstance(node, list):
            return [_walk(v) for v in node]
        if isinstance(node, str) and node.startswith("cue:"):
            phrase = node[4:].strip()
            t = _find_phrase_time(words, phrase)
            if t is not None:
                return max(1, int(round(t * fps)) + 1)
        return node

    return _walk(bp)
