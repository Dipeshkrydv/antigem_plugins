# -*- coding: utf-8 -*-
"""cues.tsv + VO.wav -> mix.wav   (Broadcast 3-Bus Vox / Finance Editorial Mix)

    python core/mix.py cues.tsv --vo VO.wav --lines VO.tsv --words WORDS.tsv --out mix.wav
    python core/mix.py --autocues --lines VO.tsv --words WORDS.tsv
    python core/mix.py --index-audio [audio_dir]
    python core/mix.py --selfcheck

cues.tsv columns (tab separated):
    label    any name. Rows labelled "bed" (or "bed_*") are routed to the music bus:
             multiple beds crossfade cleanly, get vocal-pocket EQ carving, duck under VO
             and SFX, and receive the optional Gaussian climax --dip.
    kind     loop | one       loop = repeat the file for `dur` seconds
    file     path relative to audio/ or the kit folder (sfx/..., music/...) or absolute
    at       WHEN it starts. One of:
               12.4         seconds
               @05          the start of VO line 05 (also matches unpadded @5)
               भारत         the first spoken word containing "भारत", searched forward
               भारत+0.3     the same word, shifted by +0.3 s (use -0.1 to lead)
               w:1906       a word that is itself a number (a bare number means seconds)
    dur      loop length in seconds, or "all" (until the end). Ignored for "one"
    gain_db  level of this sound, e.g. -18
    fade_in  seconds (supported for BOTH "loop" and "one" cues)
    fade_out seconds (supported for BOTH "loop" and "one" cues)
    pan      OPTIONAL stereo pan: numeric -1.0..+1.0 (e.g. -0.25, +0.25) or
             "L->R" / "R->L" linear pan sweep for whip-pans.

3-Bus Broadcast Mix Chain:
  * VO Bus: highpass 75Hz + warmth 240Hz + presence 3.4kHz + gentle compression
    + pre-leveling (-19 LUFS / LRA 6) -> feeds sidechain keys for Music & SFX buses.
  * Music Bus: vocal-pocket EQ carve (2.2kHz -3.5dB, 900Hz -1.5dB) + smooth VO sidechain
    + gentle SFX sidechain + optional Gaussian climax --dip.
  * SFX Bus: highpass 40Hz + light protective VO ducking so ticks/pops stay crisp.
  * Master Bus: 3-bus sum -> lookahead limiter (-1.8 dBTP) -> true 2-pass linear
    EBU R128 loudnorm (-14.0 LUFS / -1.5 dBTP / LRA 6) with 1-pass fallback.
"""
from __future__ import annotations

import argparse
import csv
import json
import math
import os
import re
import subprocess
import sys
import tempfile
import unicodedata
from typing import Any, Dict, List, Optional, Sequence, Tuple

KIT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
AUDIO_DIR = os.path.join(KIT, "audio")

# Rolling sounds START on the cue rather than peak-aligning.
# Note: ui_tick is intentionally excluded (ear-verified chime -> peak-aligned).
ROLLING = re.compile(
    r"(?i)/Numbers/|glitchy_counter|counter|counting|odometer|ticking|ui_typing|typing_ui|ui_data_loading"
)

CATALOG_OFFSET_MIN_DB = -6.0
CATALOG_OFFSET_MAX_DB = 6.0
MAX_DIRECT_CUES = 60
BATCH_SIZE = 45
COOLDOWN_SEC = 0.35

EXCLUDED_BGM_SUBSTRINGS = ("revolution", "million dollar baby", "action_drums")

CATEGORY_USE_FOR = {
    "camera": "Photos, Polaroids, evidence flash, archival frame captures",
    "click": "Number reveals, pins, mouse clicks, switch hits, transitions",
    "pop": "Stickers, icons, cutouts, callouts, bubbles popping in",
    "riser": "Suspense build-ups, twists, dramatic swells before key reveals",
    "ui": "UI popups, digital data, typing, ticks, success chimes, menu open/close",
    "whoosh": "Scene transitions, card swipes, fast reveals, impacts",
}


def clamp_offset(val: float) -> float:
    return max(CATALOG_OFFSET_MIN_DB, min(CATALOG_OFFSET_MAX_DB, float(val)))


def start_time(t: float, peak: float, file: str) -> float:
    """When a one-shot starts: its peak on the cue, but rolling sounds start on it."""
    norm = file.replace("\\", "/")
    return t if ROLLING.search(norm) else max(0.0, t - peak)


def tsv(path: str) -> List[Dict[str, str]]:
    with open(path, encoding="utf-8-sig", newline="") as f:
        rows: List[Dict[str, str]] = []
        for r in csv.DictReader(f, delimiter="\t"):
            if not r:
                continue
            cleaned = {k.strip(): (v or "").strip() for k, v in r.items() if k is not None}
            if any(cleaned.values()):
                rows.append(cleaned)
        return rows


_DEVA_DIGITS = str.maketrans("०१२३४५६७८९", "0123456789")


def clean(w: str) -> str:
    s = unicodedata.normalize("NFC", str(w or "")).translate(_DEVA_DIGITS)
    return re.sub(r"[।॥?,.!\"'“”‘’:;—–\-…()\[\]]", "", s).strip().lower()


def clean_fuzzy(w: str) -> str:
    s = clean(w)
    s = s.replace("\u0901", "\u0902").replace("\u093c", "")
    s = s.replace("\u0940", "\u093f").replace("\u0942", "\u0941")
    return s


def _split_word_shift(token: str, words_set: Optional[set] = None) -> Tuple[str, float]:
    """Parse optional trailing +/-seconds shift without mangling hyphenated tokens like COVID-19."""
    s = token.strip()
    if not s:
        return "", 0.0

    # 1. Explicit whitespace before shift: "COVID-19 -0.2", "word +0.3"
    m = re.fullmatch(r"(.+?)\s+([+-]\d+(?:\.\d+)?)", s)
    if m:
        return m.group(1).strip(), float(m.group(2))

    # 2. Explicit '+' shift: "भारत+0.3", "1906+0.3", "COVID-19+0.2"
    m = re.fullmatch(r"(.+?)(\+\d+(?:\.\d+)?)", s)
    if m:
        return m.group(1).strip(), float(m.group(2))

    # 3. Decimal '-' shift: "भारत-0.05", "COVID-19-0.2", "word-1.5"
    m = re.fullmatch(r"(.+)(-\d+\.\d+)", s)
    if m:
        return m.group(1).strip(), float(m.group(2))

    # 4. Integer '-' suffix (no space): guard alphanumeric hyphenated tokens like "COVID-19", "G-20", "F-16"
    m = re.fullmatch(r"(.+?)(-\d+)", s)
    if m:
        prefix, shift_str = m.group(1), m.group(2)
        if words_set and clean(s) in words_set:
            return s, 0.0
        if re.search(r"[A-Za-z0-9]$", prefix):
            return s, 0.0
        return prefix.strip(), float(shift_str)

    return s, 0.0


class Resolver:
    """Turns an `at` value into seconds."""

    def __init__(self, lines: Optional[List[Dict[str, str]]] = None, words: Optional[List[Dict[str, str]]] = None):
        self.lines: Dict[str, float] = {}
        self.numeric_lines: Dict[int, float] = {}
        for r in lines or []:
            lid = str(r.get("id", "")).strip()
            if not lid:
                continue
            try:
                st = float(r["start"])
            except (KeyError, ValueError):
                continue
            self.lines[lid] = st
            if lid.isdigit():
                num = int(lid)
                self.numeric_lines[num] = st
                self.lines.setdefault(str(num), st)
                self.lines.setdefault(f"{num:02d}", st)

        self.words: List[Tuple[float, str, str]] = []
        self._word_set: set = set()
        for r in words or []:
            try:
                wt = float(r["start"])
            except (KeyError, ValueError):
                continue
            cw = clean(r.get("word", ""))
            fw = clean_fuzzy(r.get("word", ""))
            self.words.append((wt, cw, fw))
            if cw:
                self._word_set.add(cw)
        self.pos = 0

    def _advance_pos_to_time(self, t_sec: float) -> None:
        if not self.words:
            return
        for idx, (wt, _, _) in enumerate(self.words):
            if wt >= t_sec - 0.05:
                self.pos = idx
                return
        self.pos = len(self.words) - 1

    def _resolve_line(self, lid: str, off: float) -> float:
        lid = lid.strip()
        base_t: Optional[float] = None
        if lid in self.lines:
            base_t = self.lines[lid]
        elif lid.isdigit():
            num = int(lid)
            if num in self.numeric_lines:
                base_t = self.numeric_lines[num]
            elif self.numeric_lines:
                closest = min(self.numeric_lines.keys(), key=lambda x: abs(x - num))
                base_t = self.numeric_lines[closest]
        if base_t is None:
            base_t = self.words[-1][0] if self.words else 0.0
        resolved = max(0.0, base_t + off)
        self._advance_pos_to_time(base_t)
        return resolved

    def __call__(self, at: Any) -> float:
        s = str(at if at is not None else "").strip()
        if not s:
            return 0.0

        # 1. Bare numeric seconds (e.g. "12.5", "0.0", "1906")
        if re.fullmatch(r"[+-]?\d+(?:\.\d+)?", s):
            return max(0.0, float(s))

        # 2. Line cue (@02, @2, @02-0.2, @05 +0.3)
        if s.startswith("@"):
            m = re.fullmatch(r"@([^\s+-]+)(?:\s*([+-]\d+(?:\.\d+)?))?", s)
            if m:
                lid = m.group(1)
                off = float(m.group(2) or 0.0)
                return self._resolve_line(lid, off)
            return self._resolve_line(s[1:], 0.0)

        # 3. Explicit numeric/literal word cue (w:1906, w:1906+0.3, w:COVID-19)
        if s.startswith("w:"):
            body = s[2:].strip()
            m_explicit = re.fullmatch(r"(.+?)\s*([+-]\d+(?:\.\d+)?)", body)
            if m_explicit and not (
                m_explicit.group(2).startswith("-")
                and "." not in m_explicit.group(2)
                and re.search(r"[A-Za-z]$", m_explicit.group(1))
                and not re.search(r"\s$", m_explicit.group(1))
            ):
                base, off = m_explicit.group(1).strip(), float(m_explicit.group(2))
            else:
                base, off = _split_word_shift(body, self._word_set)
        else:
            base, off = _split_word_shift(s, self._word_set)

        needle = clean(base)
        if not needle:
            needle = base.strip().lower()
        f_needle = clean_fuzzy(needle)
        toks = [t for t in needle.split() if t]
        ftoks = [clean_fuzzy(t) for t in toks]

        # Pass 0: Multi-word phrase match (forward from self.pos)
        if len(toks) >= 2:
            plen = len(toks)
            for k in range(self.pos, len(self.words) - plen + 1):
                if all(
                    (self.words[k + j][1] == toks[j] or (ftoks[j] and self.words[k + j][2] == ftoks[j]))
                    for j in range(plen)
                ):
                    self.pos = k
                    return max(0.0, self.words[k][0] + off)

        # Search forward from self.pos (exact -> fuzzy exact -> substring)
        for mode in ("exact", "fuzzy", "sub"):
            for k in range(self.pos, len(self.words)):
                wt, cw, fw = self.words[k]
                if not needle:
                    continue
                matched = (
                    (mode == "exact" and cw == needle)
                    or (mode == "fuzzy" and f_needle and fw == f_needle)
                    or (mode == "sub" and (needle in cw or (f_needle and f_needle in fw)))
                )
                if matched:
                    self.pos = k
                    return max(0.0, wt + off)

        # Fallback: search across all words
        for k in range(0, len(self.words)):
            wt, cw, fw = self.words[k]
            if needle and (needle in cw or (f_needle and f_needle in fw)):
                self.pos = k
                return max(0.0, wt + off)

        if os.environ.get("MIX_STRICT") == "1":
            raise SystemExit(
                f"cue {s!r}: word not found after word #{self.pos} "
                f"(pass --words WORDS.tsv, keep cues in script order)"
            )
        print(f"warning: cue {s!r}: word not found after word #{self.pos} -> fallback")
        if self.words:
            idx = min(self.pos, len(self.words) - 1)
            return max(0.0, self.words[idx][0] + off)
        return max(0.0, off)


def catalog_details() -> Dict[str, Tuple[float, float, float]]:
    """file -> (peak seconds, clamped level_offset dB, duration seconds), from CATALOG.tsv."""
    for cand in [
        os.path.join(KIT, "CATALOG.tsv"),
        os.path.join(KIT, "audio", "CATALOG.tsv"),
        os.path.join(KIT, "skills", "vox-doc-sound", "CATALOG.tsv"),
    ]:
        if os.path.exists(cand):
            out: Dict[str, Tuple[float, float, float]] = {}
            for r in tsv(cand):
                key = r["file"].replace("\\", "/")
                peak = float(r.get("peak") or 0.0)
                offset = clamp_offset(float(r.get("level_offset") or 0.0))
                secs = float(r.get("seconds") or 0.0)
                val = (peak, offset, secs)
                out[key] = val
                if key.startswith("audio/"):
                    out[key[len("audio/"):]] = val
                else:
                    out[f"audio/{key}"] = val
            return out
    return {}


def catalog() -> Dict[str, Tuple[float, float]]:
    """Backward-compatible catalog lookup: file -> (peak seconds, clamped level_offset dB)."""
    return {k: (v[0], v[1]) for k, v in catalog_details().items()}


def media_len(path: str) -> float:
    out = subprocess.run(
        [
            "ffprobe",
            "-v",
            "error",
            "-show_entries",
            "format=duration",
            "-of",
            "csv=p=0",
            path,
        ],
        capture_output=True,
        text=True,
    ).stdout
    try:
        return max(0.0, float(out.strip()))
    except ValueError:
        return 0.0


def _resolve_cue_path(file_ref: str) -> str:
    path = file_ref.strip()
    if os.path.isabs(path):
        return path
    for cand in [
        os.path.join(KIT, path),
        os.path.join(KIT, "audio", path),
        os.path.join(KIT, "skills", "vox-doc-sound", path),
    ]:
        if os.path.exists(cand):
            return cand
    base = os.path.basename(path)
    for search_root in [
        os.path.join(KIT, "audio"),
        os.path.join(KIT, "skills", "vox-doc-sound"),
    ]:
        if os.path.exists(search_root):
            for root, _, files in os.walk(search_root):
                if base in files:
                    return os.path.join(root, base)
    return os.path.join(KIT, path)


def _is_bed_cue(c: Dict[str, Any]) -> bool:
    lbl = str(c.get("label") or "").strip().lower()
    if lbl == "bed" or lbl.startswith("bed_") or lbl.startswith("bed-"):
        return True
    norm_file = str(c.get("file") or "").replace("\\", "/").lower()
    if str(c.get("kind") or "").strip().lower() == "loop" and (
        norm_file.startswith("music/") or norm_file.startswith("audio/music/")
    ):
        return True
    return False


def _pan_filters(pan_spec: str, clip_dur: float) -> List[str]:
    """Build FFmpeg stereo pan filter(s) from optional pan column (-1..1 or 'L->R'/'R->L')."""
    raw = (pan_spec or "").strip()
    if not raw:
        return []
    low = raw.lower().replace(" ", "")
    if low in ("l->r", "lr", "left->right"):
        cd = max(0.10, min(clip_dur if clip_dur > 0 else 0.35, 1.50))
        return [
            f"aeval='val(0)*(1.0-0.55*min(1,t/{cd:.3f}))|val(1)*(0.45+0.55*min(1,t/{cd:.3f}))':c=stereo"
        ]
    if low in ("r->l", "rl", "right->left"):
        cd = max(0.10, min(clip_dur if clip_dur > 0 else 0.35, 1.50))
        return [
            f"aeval='val(0)*(0.45+0.55*min(1,t/{cd:.3f}))|val(1)*(1.0-0.55*min(1,t/{cd:.3f}))':c=stereo"
        ]
    try:
        p = max(-1.0, min(1.0, float(raw)))
    except ValueError:
        return []
    if abs(p) < 1e-3:
        return []
    angle = (p + 1.0) * math.pi / 4.0
    lg = math.cos(angle) * math.sqrt(2.0)
    rg = math.sin(angle) * math.sqrt(2.0)
    return [f"pan=stereo|c0={lg:.4f}*c0|c1={rg:.4f}*c1"]


def _build_cue_chain(
    c: Dict[str, Any],
    input_idx: int,
    dur: float,
    cat_info: Dict[str, Tuple[float, float, float]],
) -> Optional[Tuple[List[str], str]]:
    """Build ffmpeg input flags and filter chain for a single cue. Returns None if cue is past dur."""
    t_start = max(0.0, float(c["t"]))
    if t_start >= dur:
        return None

    path = _resolve_cue_path(str(c["file"]))
    assert os.path.exists(path), f"cue {c.get('label')}: file missing {path}"

    gain = float(c.get("gain_db") or 0.0)
    fi = max(0.0, float(c.get("fade_in") or 0.0))
    fo = max(0.0, float(c.get("fade_out") or 0.0))
    kind = str(c.get("kind") or "one").strip().lower()
    pan_spec = str(c.get("pan") or "").strip()

    f_chain: List[str] = []
    if kind == "loop":
        raw_dur = str(c.get("dur") or "").strip().lower()
        req_d = (dur - t_start) if raw_dur in ("all", "") else float(raw_dur)
        d = min(req_d, dur - t_start)
        if d <= 0.01:
            return None
        in_args = ["-stream_loop", "-1", "-i", path]
        f_chain.append(f"atrim=0:{d:.3f}")
        f_chain.append("asetpts=N/SR/TB")
        clip_dur = d
    else:
        in_args = ["-i", path]
        norm_key = str(c["file"]).replace("\\", "/")
        clip_dur = cat_info.get(norm_key, (0.0, 0.0, 0.0))[2]
        if (fo > 0 or pan_spec) and clip_dur <= 0.0:
            clip_dur = media_len(path)

    if fi > 0.0:
        fi_eff = min(fi, clip_dur) if clip_dur > 0.0 else fi
        if fi_eff > 0.005:
            f_chain.append(f"afade=t=in:st=0:d={fi_eff:.3f}")
    if fo > 0.0 and clip_dur > 0.01:
        fo_eff = min(fo, clip_dur)
        st_out = max(0.0, clip_dur - fo_eff)
        if fo_eff > 0.005:
            f_chain.append(f"afade=t=out:st={st_out:.3f}:d={fo_eff:.3f}")

    f_chain.append("aformat=sample_fmts=fltp:sample_rates=48000:channel_layouts=stereo")
    f_chain.append(f"volume={gain:.2f}dB")

    if pan_spec:
        f_chain.extend(_pan_filters(pan_spec, clip_dur))

    if t_start > 0.0:
        delay_ms = int(round(t_start * 1000.0))
        if delay_ms > 0:
            f_chain.append(f"adelay={delay_ms}:all=1")

    chain_str = f"[{input_idx}:a]" + ",".join(f_chain) + f"[a{input_idx}]"
    return in_args, chain_str


def _render_cue_batch_stem(
    batch_cues: List[Dict[str, Any]],
    stem_path: str,
    dur: float,
    cat_info: Dict[str, Tuple[float, float, float]],
) -> bool:
    """Render a batch of cues (<= BATCH_SIZE) to a 48kHz stereo float32 WAV stem."""
    cmd = ["ffmpeg", "-y", "-loglevel", "error"]
    parts: List[str] = []
    out_pads: List[str] = []
    idx = 0
    for c in batch_cues:
        built = _build_cue_chain(c, idx, dur, cat_info)
        if built is None:
            continue
        in_args, chain_str = built
        cmd.extend(in_args)
        parts.append(chain_str)
        out_pads.append(f"[a{idx}]")
        idx += 1

    if not out_pads:
        return False

    if len(out_pads) == 1:
        parts.append(f"{out_pads[0]}apad=whole_dur={dur:.3f},atrim=0:{dur:.3f}[stem]")
    else:
        parts.append(
            "".join(out_pads)
            + f"amix=inputs={len(out_pads)}:normalize=0:dropout_transition=0:duration=longest,"
            + f"apad=whole_dur={dur:.3f},atrim=0:{dur:.3f}[stem]"
        )

    proc = subprocess.run(
        cmd + ["-filter_complex", ";".join(parts), "-map", "[stem]", "-c:a", "pcm_f32le", "-ar", "48000", stem_path],
        capture_output=True,
        text=True,
    )
    if proc.returncode != 0:
        raise RuntimeError(f"FFmpeg batch sub-mix failed: {proc.stderr.strip()}")
    return True


def _merge_stems_recursive(stems: List[str], work_dir: str, dur: float, prefix: str) -> List[str]:
    """If there are more than BATCH_SIZE stems, fold them down until <= BATCH_SIZE."""
    cur = list(stems)
    round_idx = 0
    while len(cur) > BATCH_SIZE:
        next_level: List[str] = []
        for bi in range(0, len(cur), BATCH_SIZE):
            chunk = cur[bi : bi + BATCH_SIZE]
            if len(chunk) == 1:
                next_level.append(chunk[0])
                continue
            out_stem = os.path.join(work_dir, f"{prefix}_r{round_idx}_b{bi // BATCH_SIZE}.wav")
            cmd = ["ffmpeg", "-y", "-loglevel", "error"]
            pads: List[str] = []
            for idx, p in enumerate(chunk):
                cmd.extend(["-i", p])
                pads.append(f"[{idx}:a]")
            fg = (
                "".join(pads)
                + f"amix=inputs={len(pads)}:normalize=0:dropout_transition=0:duration=longest,"
                + f"apad=whole_dur={dur:.3f},atrim=0:{dur:.3f}[out]"
            )
            proc = subprocess.run(
                cmd + ["-filter_complex", fg, "-map", "[out]", "-c:a", "pcm_f32le", "-ar", "48000", out_stem],
                capture_output=True,
                text=True,
            )
            if proc.returncode != 0:
                raise RuntimeError(f"FFmpeg stem fold failed: {proc.stderr.strip()}")
            next_level.append(out_stem)
        cur = next_level
        round_idx += 1
    return cur


def _measure_loudnorm_stats(wav_path: str) -> Optional[Dict[str, float]]:
    """Run Pass 1 EBU R128 loudnorm measurement and return parsed finite stats, or None."""
    proc = subprocess.run(
        [
            "ffmpeg",
            "-hide_banner",
            "-i",
            wav_path,
            "-af",
            "loudnorm=I=-14.0:TP=-1.5:LRA=6:print_format=json",
            "-f",
            "null",
            "-",
        ],
        capture_output=True,
        text=True,
    )
    stderr = proc.stderr or ""
    matches = re.findall(r"\{[^{}]*\"input_i\"[^{}]*\}", stderr, flags=re.DOTALL)
    if not matches:
        return None
    try:
        data = json.loads(matches[-1])
        stats = {
            "measured_I": float(data["input_i"]),
            "measured_TP": float(data["input_tp"]),
            "measured_LRA": float(data["input_lra"]),
            "measured_thresh": float(data["input_thresh"]),
            "offset": float(data["target_offset"]),
        }
        if not all(math.isfinite(v) for v in stats.values()):
            return None
        if stats["measured_I"] <= -65.0:
            return None
        return stats
    except Exception:
        return None


def _master_two_pass_loudnorm(premaster_path: str, out_path: str) -> Tuple[str, Optional[Dict[str, float]]]:
    """Apply true 2-pass linear loudnorm (I=-14.0, TP=-1.5, LRA=6) with graceful 1-pass fallback."""
    stats = _measure_loudnorm_stats(premaster_path)
    if stats is not None:
        af = (
            f"loudnorm=I=-14.0:TP=-1.5:LRA=6"
            f":measured_I={stats['measured_I']:.2f}"
            f":measured_TP={stats['measured_TP']:.2f}"
            f":measured_LRA={stats['measured_LRA']:.2f}"
            f":measured_thresh={stats['measured_thresh']:.2f}"
            f":offset={stats['offset']:.2f}"
            f":linear=true,aresample=48000"
        )
        proc = subprocess.run(
            ["ffmpeg", "-y", "-loglevel", "error", "-i", premaster_path, "-af", af, "-c:a", "pcm_s16le", "-ar", "48000", out_path],
            capture_output=True,
            text=True,
        )
        if proc.returncode == 0 and os.path.exists(out_path) and os.path.getsize(out_path) > 44:
            return "2-pass linear -14.0 LUFS", stats

    # Graceful 1-pass fallback
    proc = subprocess.run(
        [
            "ffmpeg",
            "-y",
            "-loglevel",
            "error",
            "-i",
            premaster_path,
            "-af",
            "loudnorm=I=-14.0:TP=-1.5:LRA=6,aresample=48000",
            "-c:a",
            "pcm_s16le",
            "-ar",
            "48000",
            out_path,
        ],
        capture_output=True,
        text=True,
    )
    if proc.returncode != 0:
        raise RuntimeError(f"FFmpeg loudnorm master failed: {proc.stderr.strip()}")
    return "1-pass fallback -14.0 LUFS", stats


def build(cues: List[Dict[str, Any]], vo: Optional[str], out: str, dur: float, dip: Optional[float]) -> None:
    """Render the 3-bus broadcast mix (VO + Music + SFX -> limiter -> 2-pass linear -14 LUFS)."""
    dur = max(0.25, float(dur))
    out_dir = os.path.dirname(out)
    if out_dir:
        os.makedirs(out_dir, exist_ok=True)

    cat_info = catalog_details()
    bed_cues = [c for c in cues if _is_bed_cue(c)]
    sfx_cues = [c for c in cues if not _is_bed_cue(c)]
    total_cues = len(bed_cues) + len(sfx_cues)

    # Edge case: 0 cues and no VO -> clean silent 48kHz stereo WAV
    if total_cues == 0 and not vo:
        proc = subprocess.run(
            [
                "ffmpeg",
                "-y",
                "-loglevel",
                "error",
                "-f",
                "lavfi",
                "-i",
                "anullsrc=r=48000:cl=stereo",
                "-t",
                f"{dur:.3f}",
                "-c:a",
                "pcm_s16le",
                "-ar",
                "48000",
                out,
            ],
            capture_output=True,
            text=True,
        )
        if proc.returncode != 0:
            sys.exit(f"ffmpeg failed generating silent output: {proc.stderr.strip()}")
        print(f"wrote {out}  ({dur:.2f}s, 0 cues, silence)")
        return

    with tempfile.TemporaryDirectory(prefix="studio_mix_") as work_dir:
        batched = total_cues > MAX_DIRECT_CUES
        bed_stems: List[str] = []
        sfx_stems: List[str] = []

        if batched:
            if len(bed_cues) > BATCH_SIZE:
                for bi in range(0, len(bed_cues), BATCH_SIZE):
                    sp = os.path.join(work_dir, f"bed_batch_{bi // BATCH_SIZE:03d}.wav")
                    if _render_cue_batch_stem(bed_cues[bi : bi + BATCH_SIZE], sp, dur, cat_info):
                        bed_stems.append(sp)
                bed_stems = _merge_stems_recursive(bed_stems, work_dir, dur, "bed")
            if sfx_cues:
                for bi in range(0, len(sfx_cues), BATCH_SIZE):
                    sp = os.path.join(work_dir, f"sfx_batch_{bi // BATCH_SIZE:03d}.wav")
                    if _render_cue_batch_stem(sfx_cues[bi : bi + BATCH_SIZE], sp, dur, cat_info):
                        sfx_stems.append(sp)
                sfx_stems = _merge_stems_recursive(sfx_stems, work_dir, dur, "sfx")

        cmd = ["ffmpeg", "-y", "-loglevel", "error"]
        parts: List[str] = []
        in_idx = 0

        # 1. Gather Music Bed inputs
        bed_pads: List[str] = []
        if bed_stems:
            for sp in bed_stems:
                cmd.extend(["-i", sp])
                parts.append(f"[{in_idx}:a]aformat=sample_fmts=fltp:sample_rates=48000:channel_layouts=stereo[b{in_idx}]")
                bed_pads.append(f"[b{in_idx}]")
                in_idx += 1
        else:
            for c in bed_cues:
                built = _build_cue_chain(c, in_idx, dur, cat_info)
                if built is None:
                    continue
                in_args, chain_str = built
                cmd.extend(in_args)
                parts.append(chain_str)
                bed_pads.append(f"[a{in_idx}]")
                in_idx += 1

        # 2. Gather SFX inputs
        sfx_pads: List[str] = []
        if sfx_stems:
            for sp in sfx_stems:
                cmd.extend(["-i", sp])
                parts.append(f"[{in_idx}:a]aformat=sample_fmts=fltp:sample_rates=48000:channel_layouts=stereo[s{in_idx}]")
                sfx_pads.append(f"[s{in_idx}]")
                in_idx += 1
        elif not batched:
            for c in sfx_cues:
                built = _build_cue_chain(c, in_idx, dur, cat_info)
                if built is None:
                    continue
                in_args, chain_str = built
                cmd.extend(in_args)
                parts.append(chain_str)
                sfx_pads.append(f"[a{in_idx}]")
                in_idx += 1

        has_bed = len(bed_pads) > 0
        has_sfx = len(sfx_pads) > 0
        has_vo = bool(vo)

        # Edge case: every cue was past `dur` and no VO
        if not has_bed and not has_sfx and not has_vo:
            return build([], None, out, dur, None)

        # 3. VO Bus (Velvety anti-robot broadcast vocal bus -> pre-leveled -18 LUFS, preserves human warmth & dynamics)
        if has_vo:
            cmd.extend(["-i", str(vo)])
            vo_chain = (
                f"[{in_idx}:a]"
                "aformat=sample_fmts=fltp:sample_rates=48000:channel_layouts=stereo,"
                "highpass=f=72:poles=2,"
                "equalizer=f=125:t=q:w=1.05:g=0.8,"
                "equalizer=f=260:t=q:w=1.35:g=-0.8,"
                "equalizer=f=3000:t=q:w=1.4:g=0.9,"
                "equalizer=f=6800:t=q:w=1.15:g=-0.6,"
                "deesser=i=0.22:m=0.42:f=0.52:s=o,"
                "acompressor=threshold=-21dB:ratio=1.8:attack=10:release=130:makeup=1.0,"
                "loudnorm=I=-18:TP=-1.8:LRA=7.5,"
                "aresample=48000,"
                f"apad=whole_dur={dur:.3f},atrim=0:{dur:.3f}"
            )
            if has_bed and has_sfx:
                parts.append(vo_chain + ",asplit=3[vomix][vokey_bed][vokey_sfx]")
            elif has_bed:
                parts.append(vo_chain + ",asplit=2[vomix][vokey_bed]")
            elif has_sfx:
                parts.append(vo_chain + ",asplit=2[vomix][vokey_sfx]")
            else:
                parts.append(vo_chain + "[vomix]")
            in_idx += 1

        # 4. SFX Bus (highpass 40Hz + light protective VO ducking so ticks/pops stay crisp)
        if has_sfx:
            if len(sfx_pads) == 1:
                parts.append(
                    f"{sfx_pads[0]}highpass=f=40,apad=whole_dur={dur:.3f},atrim=0:{dur:.3f}[sfx_hp]"
                )
            else:
                parts.append(
                    "".join(sfx_pads)
                    + f"amix=inputs={len(sfx_pads)}:normalize=0:dropout_transition=0:duration=longest,"
                    + f"highpass=f=40,apad=whole_dur={dur:.3f},atrim=0:{dur:.3f}[sfx_hp]"
                )

            if has_vo:
                parts.append(
                    "[sfx_hp][vokey_sfx]sidechaincompress=threshold=0.06:ratio=2:attack=20:release=180[sfx_d]"
                )
                sfx_stage = "[sfx_d]"
            else:
                sfx_stage = "[sfx_hp]"

            if has_bed:
                parts.append(f"{sfx_stage}asplit=2[sfx_bus][sfxkey_bed]")
            else:
                parts.append(f"{sfx_stage}anull[sfx_bus]")

        # 5. Music Bus (vocal-pocket EQ carve + optional Gaussian climax --dip + VO & SFX sidechains)
        if has_bed:
            music_eq_filters = [
                "highpass=f=35",
                "equalizer=f=2200:t=q:w=1.1:g=-3.5",
                "equalizer=f=900:t=q:w=1.4:g=-1.5",
            ]
            if dip is not None:
                music_eq_filters.append(f"volume='1-0.62*exp(-pow((t-{dip:.3f})/0.85,2))':eval=frame")
            music_eq_filters.append(f"apad=whole_dur={dur:.3f}")
            music_eq_filters.append(f"atrim=0:{dur:.3f}")
            eq_str = ",".join(music_eq_filters)

            if len(bed_pads) == 1:
                parts.append(f"{bed_pads[0]}{eq_str}[music_eq]")
            else:
                parts.append(
                    "".join(bed_pads)
                    + f"amix=inputs={len(bed_pads)}:normalize=0:dropout_transition=0:duration=longest,"
                    + f"{eq_str}[music_eq]"
                )

            cur_music = "[music_eq]"
            if has_vo:
                parts.append(
                    f"{cur_music}[vokey_bed]sidechaincompress=threshold=0.025:ratio=5:attack=12:release=210[music_vo]"
                )
                cur_music = "[music_vo]"
            if has_sfx:
                parts.append(
                    f"{cur_music}[sfxkey_bed]sidechaincompress=threshold=0.05:ratio=3:attack=15:release=260[music_bus]"
                )
            else:
                parts.append(f"{cur_music}anull[music_bus]")

        # 6. Master Bus sum -> lookahead limiter -> pre-master WAV -> 2-pass linear loudnorm
        active_buses: List[str] = []
        if has_vo:
            active_buses.append("[vomix]")
        if has_bed:
            active_buses.append("[music_bus]")
        if has_sfx:
            active_buses.append("[sfx_bus]")

        limiter_tail = f"apad=whole_dur={dur:.3f},atrim=0:{dur:.3f},alimiter=limit=-1.8dB:attack=3:release=40[premaster]"
        if len(active_buses) == 1:
            parts.append(f"{active_buses[0]}{limiter_tail}")
        else:
            parts.append(
                "".join(active_buses)
                + f"amix=inputs={len(active_buses)}:normalize=0:dropout_transition=0:duration=longest,"
                + limiter_tail
            )

        premaster_wav = os.path.join(work_dir, "_premaster.wav")
        proc = subprocess.run(
            cmd
            + [
                "-filter_complex",
                ";".join(parts),
                "-map",
                "[premaster]",
                "-c:a",
                "pcm_f32le",
                "-ar",
                "48000",
                premaster_wav,
            ],
            capture_output=True,
            text=True,
        )
        if proc.returncode != 0:
            sys.exit(f"ffmpeg 3-bus mix failed: {proc.stderr.strip()}")

        norm_mode, _ = _master_two_pass_loudnorm(premaster_wav, out)

    extra = []
    if has_vo:
        extra.append("with voice")
    if batched:
        extra.append("batched")
    if dip is not None:
        extra.append(f"dip@{dip:.2f}s")
    extra.append(norm_mode)
    print(f"wrote {out}  ({dur:.2f}s, {total_cues} cues, {', '.join(extra)})")


def _audio_rel_exists(rel_path: str) -> Optional[str]:
    """Verify an audio path exists under audio/ or KIT/, returning its canonical relative path."""
    norm = rel_path.replace("\\", "/").lstrip("/")
    if norm.startswith("audio/"):
        short = norm[len("audio/"):]
    else:
        short = norm
    if os.path.exists(os.path.join(AUDIO_DIR, short)):
        return short
    if os.path.exists(os.path.join(KIT, norm)):
        return norm
    return None


def _is_safe_bgm(rel_path: str) -> bool:
    low = rel_path.lower()
    return not any(bad in low for bad in EXCLUDED_BGM_SUBSTRINGS)


def _pick_existing_bgm(candidates: Sequence[str]) -> str:
    for cand in candidates:
        if not _is_safe_bgm(cand):
            continue
        found = _audio_rel_exists(cand)
        if found:
            return found
    # Guaranteed safe fallback scan inside audio/music/
    music_root = os.path.join(AUDIO_DIR, "music")
    if os.path.isdir(music_root):
        for root, _, files in os.walk(music_root):
            for fn in sorted(files):
                full = os.path.join(root, fn)
                if os.path.islink(full):
                    continue
                if not fn.lower().endswith((".mp3", ".wav", ".ogg", ".flac", ".m4a")):
                    continue
                rel = os.path.relpath(full, AUDIO_DIR).replace("\\", "/")
                if _is_safe_bgm(rel):
                    return rel
    raise FileNotFoundError("No clean instrumental background music file found under audio/music/")


def _resolve_sfx_pool(candidates: Sequence[str], category: str) -> List[str]:
    """Filter candidate SFX paths to ear-verified files that exist on disk under audio/."""
    valid: List[str] = []
    for p in candidates:
        found = _audio_rel_exists(p)
        if found and found not in valid:
            valid.append(found)
    if valid:
        return valid
    cat_dir = os.path.join(AUDIO_DIR, "sfx", category)
    if os.path.isdir(cat_dir):
        found_list = [
            f"sfx/{category}/{fn}"
            for fn in sorted(os.listdir(cat_dir))
            if fn.lower().endswith((".wav", ".mp3", ".ogg", ".flac", ".m4a"))
            and not os.path.islink(os.path.join(cat_dir, fn))
        ]
        if found_list:
            return found_list
    return []


def _resolve_audio_toggles(
    edit_file: str = "EDIT.json",
    no_bgm: bool = False,
    no_sfx: bool = False,
) -> Tuple[bool, bool]:
    """Return (include_bgm, include_sfx) honoring CLI flags first, then EDIT.json `audio` / `audio_plan`."""
    inc_bgm = not bool(no_bgm)
    inc_sfx = not bool(no_sfx)
    if edit_file and os.path.exists(edit_file):
        try:
            with open(edit_file, encoding="utf-8-sig") as f:
                spec = json.load(f)
            for key in ("audio", "audio_plan"):
                cfg = spec.get(key)
                if not isinstance(cfg, dict):
                    continue
                for b_key in ("bgm", "music", "music_enabled"):
                    if b_key in cfg:
                        v = cfg[b_key]
                        if v is False or str(v).strip().lower() in ("false", "no", "off", "none", "0"):
                            inc_bgm = False
                for s_key in ("sfx", "sfx_enabled"):
                    if s_key in cfg:
                        v = cfg[s_key]
                        if v is False or str(v).strip().lower() in ("false", "no", "off", "none", "0"):
                            inc_sfx = False
        except Exception:
            pass
    return inc_bgm, inc_sfx


def auto_generate_cues(
    out_path: str = "cues.tsv",
    edit_file: str = "EDIT.json",
    lines_file: str = "VO.tsv",
    words_file: str = "WORDS.tsv",
    style: Optional[str] = None,
    include_bgm: bool = True,
    include_sfx: bool = True,
) -> str:
    """Generate editorial cues.tsv using 100% ear-verified audio/CATALOG.tsv files,
    style-matched clean instrumental BGM, visual-event SFX rotation pools, stereo pan sweeps,
    >= 0.35s spacing cooldown, and climax riser before the final act.
    """
    spec: Dict[str, Any] = {}
    if os.path.exists(edit_file):
        try:
            with open(edit_file, encoding="utf-8-sig") as f:
                spec = json.load(f)
        except Exception:
            pass

    st = (style or spec.get("style") or "vox").strip().lower()
    audio_plan = spec.get("audio_plan") if isinstance(spec.get("audio_plan"), dict) else {}

    # 1. Style-matched clean instrumental BGM — honor director's EDIT.json["audio_plan"] first!
    plan_bed_raw: Any = (
        audio_plan.get("music")
        or audio_plan.get("music_bed")
        or audio_plan.get("bed")
    )
    plan_bed_gain: Optional[Any] = (
        audio_plan.get("bed_gain_db")
        if audio_plan.get("bed_gain_db") is not None
        else audio_plan.get("music_gain_db")
    )
    if isinstance(plan_bed_raw, dict):
        if plan_bed_gain is None and plan_bed_raw.get("gain_db") is not None:
            plan_bed_gain = plan_bed_raw.get("gain_db")
        plan_bed_raw = plan_bed_raw.get("file") or plan_bed_raw.get("path") or ""

    plan_bed_found = _audio_rel_exists(str(plan_bed_raw)) if plan_bed_raw else None
    if plan_bed_found:
        bed = plan_bed_found
        bed_gain = str(plan_bed_gain) if plan_bed_gain is not None else "-18"
    elif "finance" in st:
        bed = _pick_existing_bgm([
            "music/tech_and_corporate/tech_modern.mp3",
            "music/documentary_and_history/history_serious.mp3",
            "music/crime_and_suspense/tension_build.mp3",
        ])
        bed_gain = str(plan_bed_gain) if plan_bed_gain is not None else "-18"
    elif any(k in st for k in ("noir", "crime", "suspense")):
        bed = _pick_existing_bgm([
            "music/crime_and_suspense/mystery_ambient.mp3",
            "music/crime_and_suspense/tension_build.mp3",
        ])
        bed_gain = str(plan_bed_gain) if plan_bed_gain is not None else "-18"
    elif any(k in st for k in ("arcade", "retro", "8bit")):
        bed = _pick_existing_bgm([
            "music/tech_and_corporate/No_Copyright_Music_Dark_Synthwave_Stranger_Things_Type_Music_by.mp3",
            "music/tech_and_corporate/tech_modern.mp3",
        ])
        bed_gain = str(plan_bed_gain) if plan_bed_gain is not None else "-18"
    elif "stickman" in st:
        bed = _pick_existing_bgm([
            "music/tech_and_corporate/tech_modern.mp3",
            "music/documentary_and_history/history_serious.mp3",
        ])
        # Authentic ZIP Rule §7: light music bed at -23 dB so narration leads cleanly
        bed_gain = str(plan_bed_gain) if plan_bed_gain is not None else "-23"
    elif "doodle" in st:
        bed = _pick_existing_bgm([
            "music/tech_and_corporate/tech_modern.mp3",
            "music/documentary_and_history/history_serious.mp3",
        ])
        bed_gain = str(plan_bed_gain) if plan_bed_gain is not None else "-19"
    else:
        # vox / documentary / box / kinetic / editorial default (1.1% vocal-band masking)
        bed = _pick_existing_bgm([
            "music/tech_and_corporate/tech_modern.mp3",
            "music/documentary_and_history/history_serious.mp3",
        ])
        bed_gain = str(plan_bed_gain) if plan_bed_gain is not None else "-18"

    # 2. Ear-verified rotation pools (every candidate verified on disk under audio/)
    whip_pool = _resolve_sfx_pool([
        "sfx/transition/b2_film_transition_a.mp3",
        "sfx/transition/b2_film_transition_b.mp3",
        "sfx/whoosh/es_whip_whoosh_swoosh_4_sfxprod.mp3",
        "sfx/whoosh/whoosh_short_pack_06.mp3",
        "sfx/whoosh/whoosh_short_pack_02.mp3",
        "sfx/whoosh/whoosh_swoosh_14.wav",
    ], "whoosh")

    subdrop_pool = _resolve_sfx_pool([
        "sfx/whoosh/whoosh_swoosh_03.wav",
        "sfx/whoosh/whoosh_hit_pack_07.mp3",
    ], "whoosh")

    counter_pool = _resolve_sfx_pool([
        "sfx/ui/ui_glitchy_counter.wav",
        "sfx/click/rm_click_2.wav",
    ], "ui")

    chart_pool = _resolve_sfx_pool([
        "sfx/whoosh/short_whoosh_15.mp3",
        "sfx/whoosh/short_whoosh_16.mp3",
        "sfx/whoosh/short_whoosh_flutter.wav",
    ], "whoosh")

    photo_pool = _resolve_sfx_pool([
        "sfx/camera/es_camera_shutter_1_sfxprod.mp3",
        "sfx/camera/digital_camera_click.wav",
        "sfx/camera/camera_shutter_2.wav",
    ], "camera")

    impact_pool = _resolve_sfx_pool([
        "sfx/click/click_4.wav",
        "sfx/whoosh/whoosh_hit_pack_07.mp3",
        "sfx/pop/mixkit_hard_pop_click_2364.wav",
    ], "click")

    paper_card_pool = _resolve_sfx_pool([
        "sfx/paper/b3_paper_popup_a.mp3",
        "sfx/paper/b3_paper_popup_b.mp3",
        "sfx/paper/b4_paper_slide_h.mp3",
        "sfx/paper/b4_postit_flip_a.mp3",
        "sfx/paper/card-place-1.ogg",
        "sfx/paper/card-place-2.ogg",
        "sfx/paper/card-slide-1.ogg",
    ], "paper")
    is_stickman_style = "stickman" in st

    editorial_pop_pool = paper_card_pool if (is_stickman_style and paper_card_pool) else _resolve_sfx_pool([
        "sfx/ui/ui_6.wav",
        "sfx/ui/ui_5.wav",
        "sfx/pop/es_mouth_pop_1_sfxprod.mp3",
        "sfx/pop/pop_up_4.wav",
    ], "ui")

    micro_tick_pool = _resolve_sfx_pool([
        "sfx/click/es_switch_click_1_sfxprod.mp3",
        "sfx/click/rm_click_2.wav",
        "sfx/click/es_mouse_click_2_sfxprod.mp3",
    ], "click")

    riser_pool = _resolve_sfx_pool([
        "sfx/riser/smooth_riser.mp3",
        "sfx/riser/es_riser_suction_5_sfxprod.mp3",
    ], "riser")

    # Optional Resolver to enforce >= 0.35s real-time spacing cooldown
    lines_data = tsv(lines_file) if lines_file and os.path.exists(lines_file) else []
    words_data = tsv(words_file) if words_file and os.path.exists(words_file) else []
    resolver = Resolver(lines_data, words_data) if (lines_data or words_data) else None

    pool_cursors: Dict[str, int] = {}
    last_file = [None]
    placed_times: List[float] = []
    whip_dir_idx = [0]
    pop_pan_idx = [0]

    def next_from(key: str, pool: List[str]) -> Optional[str]:
        if not pool:
            return None
        idx = pool_cursors.get(key, 0)
        chosen = pool[idx % len(pool)]
        if chosen == last_file[0] and len(pool) > 1:
            idx += 1
            chosen = pool[idx % len(pool)]
        pool_cursors[key] = idx + 1
        last_file[0] = chosen
        return chosen

    def _fallback_sfx_for_path(raw_path: str) -> Optional[str]:
        low = str(raw_path or "").lower()
        if "riser" in low:
            return next_from("riser", riser_pool)
        if "camera" in low or "shutter" in low or "flash" in low:
            return next_from("photo", photo_pool)
        if "whoosh" in low or "whip" in low:
            return next_from("whip", whip_pool)
        if "pop" in low:
            return next_from("pop", editorial_pop_pool)
        if "ui" in low or "counter" in low:
            return next_from("counter", counter_pool)
        return next_from("tick", micro_tick_pool)

    def try_add_sfx(
        label: str,
        file_rel: Optional[str],
        at_val: Any,
        gain_db: str,
        pan: str = "",
        fade_in: str = "0",
        fade_out: str = "0",
        bypass_cooldown: bool = False,
    ) -> bool:
        if not include_sfx:
            return False
        if not file_rel:
            return False
        resolved_rel = _audio_rel_exists(file_rel)
        if not resolved_rel:
            return False
        at_str = str(at_val).strip()
        if not at_str:
            return False
        est_t: Optional[float] = None
        if resolver is not None:
            saved_pos = resolver.pos
            try:
                est_t = resolver(at_str)
            except SystemExit:
                resolver.pos = saved_pos
                est_t = None
        else:
            try:
                est_t = float(at_str)
            except ValueError:
                est_t = None

        if est_t is not None and not bypass_cooldown:
            for pt in placed_times:
                if abs(est_t - pt) < COOLDOWN_SEC:
                    return False

        rows.append({
            "label": label,
            "kind": "one",
            "file": resolved_rel,
            "at": at_str,
            "dur": "",
            "gain_db": gain_db,
            "fade_in": fade_in,
            "fade_out": fade_out,
            "pan": pan,
        })
        if est_t is not None:
            placed_times.append(est_t)
        return True

    rows: List[Dict[str, str]] = []
    if include_bgm:
        rows.append(
            {
                "label": "bed",
                "kind": "loop",
                "file": bed,
                "at": "0.0",
                "dur": "all",
                "gain_db": bed_gain,
                "fade_in": "1.0",
                "fade_out": "2.0",
                "pan": "",
            }
        )

    # 3. Honor director-planned SFX cues from EDIT.json["audio_plan"] first (sfx / sfx_cues)
    plan_sfx_list = audio_plan.get("sfx") or audio_plan.get("sfx_cues") or []
    plan_at_seen = set()
    if isinstance(plan_sfx_list, list) and plan_sfx_list:
        for idx_p, cue_spec in enumerate(plan_sfx_list):
            if not isinstance(cue_spec, dict):
                continue
            raw_f = str(cue_spec.get("file") or cue_spec.get("path") or "").strip()
            eff_f = _audio_rel_exists(raw_f) or _fallback_sfx_for_path(raw_f)
            at_v = cue_spec.get("at") if cue_spec.get("at") is not None else cue_spec.get("cue")
            if not eff_f or at_v is None:
                continue
            lbl = str(cue_spec.get("label") or f"plan_sfx_{idx_p + 1:02d}")
            gdb = str(cue_spec.get("gain_db") if cue_spec.get("gain_db") is not None else "-16")
            pan = str(cue_spec.get("pan") or "")
            fi = str(cue_spec.get("fade_in") if cue_spec.get("fade_in") is not None else "0")
            fo = str(cue_spec.get("fade_out") if cue_spec.get("fade_out") is not None else "0")
            if try_add_sfx(lbl, eff_f, at_v, gdb, pan=pan, fade_in=fi, fade_out=fo):
                plan_at_seen.add(str(at_v).strip())

    scenes = spec.get("scenes", [])
    if scenes:
        n_scenes = len(scenes)
        climax_idx = max(2, int(round(n_scenes * 0.75))) if n_scenes >= 4 else -1
        if climax_idx >= n_scenes:
            climax_idx = n_scenes - 1

        for i, sc in enumerate(scenes):
            sc_cue = sc.get("at") or sc.get("cue") or f"@{i + 1:02d}"
            if str(sc_cue).strip() not in plan_at_seen:
                if i == 0:
                    try_add_sfx("intro_impact", next_from("subdrop", subdrop_pool), sc_cue, "-16", bypass_cooldown=True)
                else:
                    pan_dir = "L->R" if (whip_dir_idx[0] % 2 == 0) else "R->L"
                    whip_dir_idx[0] += 1
                    if i == climax_idx and riser_pool:
                        try_add_sfx(
                            "climax_riser",
                            next_from("riser", riser_pool),
                            sc_cue,
                            "-17",
                            fade_in="0.1",
                            fade_out="0.05",
                            bypass_cooldown=True,
                        )
                    else:
                        try_add_sfx(
                            f"trans_{i + 1:02d}",
                            next_from("whip", whip_pool),
                            sc_cue,
                            "-17",
                            pan=pan_dir,
                            bypass_cooldown=True,
                        )
                        # Major Act-2 / Act-3 accent every 3rd scene
                        if i % 3 == 0 and subdrop_pool:
                            try_add_sfx(
                                f"act_drop_{i + 1:02d}",
                                next_from("subdrop", subdrop_pool),
                                sc_cue,
                                "-16",
                                pan="",
                                bypass_cooldown=True,
                            )

            for item in sc.get("items", []):
                t = str(item.get("type") or "").strip().lower()
                at = item.get("cue") or item.get("at") or sc_cue
                if str(at).strip() in plan_at_seen:
                    continue
                if t in ("counter", "kpi_ring", "numeral", "editorial_numeral", "odometer"):
                    sf = next_from("counter", counter_pool)
                    gdb = "-18" if (sf and "glitchy_counter" in sf) else "-19"
                    try_add_sfx(f"counter_{len(rows):02d}", sf, at, gdb)
                elif t in (
                    "spline_chart", "chart", "calc_card", "bento_card", "timeline",
                    "bar_chart", "list", "table", "comparison", "psychology_meter", "balance_scale",
                ):
                    try_add_sfx(f"chart_{len(rows):02d}", next_from("chart", chart_pool), at, "-19")
                elif t in ("photo", "polaroid", "card", "evidence", "color_wipe"):
                    try_add_sfx(f"photo_{len(rows):02d}", next_from("photo", photo_pool), at, "-17")
                elif t in ("stamp", "cross", "comic_burst", "seal", "bigtext", "redact", "redaction", "manifesto_stack"):
                    try_add_sfx(f"hit_{len(rows):02d}", next_from("impact", impact_pool), at, "-15")
                elif t in ("asset", "cutout", "speech_bubble", "thought_bubble", "tiles", "fly", "note", "sticky", "quote", "state_swap", "kraft_tape"):
                    sp = "-0.18" if (pop_pan_idx[0] % 2 == 0) else "0.18"
                    pop_pan_idx[0] += 1
                    # ZIP Rule §7: quiet paper card-place (-25 dB) sparingly on stickman stickers — never cheap pops
                    pop_gain = "-25" if is_stickman_style else "-19"
                    try_add_sfx(f"pop_{len(rows):02d}", next_from("pop", editorial_pop_pool), at, pop_gain, pan=sp)
                elif t in ("pin", "keyword", "clock", "callout", "tag", "badge", "highlight", "highlighter", "highlight_sweep", "doodle_circle"):
                    if not is_stickman_style:
                        try_add_sfx(f"tick_{len(rows):02d}", next_from("tick", micro_tick_pool), at, "-19")
    elif lines_data:
        n_lines = len(lines_data)
        climax_idx = max(2, int(round(n_lines * 0.75))) if n_lines >= 4 else -1
        if climax_idx >= n_lines:
            climax_idx = n_lines - 1

        for i, line in enumerate(lines_data):
            cid = line.get("id", f"{i + 1:02d}")
            at_ref = f"@{cid}"
            if i == 0:
                try_add_sfx("intro_impact", next_from("subdrop", subdrop_pool), at_ref, "-16", bypass_cooldown=True)
            elif i == climax_idx and riser_pool:
                try_add_sfx(
                    "climax_riser",
                    next_from("riser", riser_pool),
                    at_ref,
                    "-17",
                    fade_in="0.1",
                    fade_out="0.05",
                    bypass_cooldown=True,
                )
            elif i % 3 == 0:
                pan_dir = "L->R" if (whip_dir_idx[0] % 2 == 0) else "R->L"
                whip_dir_idx[0] += 1
                try_add_sfx(f"trans_{cid}", next_from("whip", whip_pool), at_ref, "-17", pan=pan_dir)
                try_add_sfx(f"act_drop_{cid}", next_from("subdrop", subdrop_pool), at_ref, "-16", bypass_cooldown=True)
            elif i % 2 == 1:
                sp = "-0.18" if (pop_pan_idx[0] % 2 == 0) else "0.18"
                pop_pan_idx[0] += 1
                try_add_sfx(f"pop_{cid}", next_from("pop", editorial_pop_pool), at_ref, "-19", pan=sp)
            else:
                try_add_sfx(f"tick_{cid}", next_from("tick", micro_tick_pool), at_ref, "-19")

    fieldnames = ["label", "kind", "file", "at", "dur", "gain_db", "fade_in", "fade_out", "pan"]
    with open(out_path, "w", encoding="utf-8", newline="") as f:
        writer = csv.DictWriter(f, fieldnames=fieldnames, delimiter="\t")
        writer.writeheader()
        writer.writerows(rows)
    print(
        f"Auto-generated editorial sound cues -> {out_path} "
        f"({len(rows)} cues, BGM={bed if include_bgm else 'OFF'}, SFX={'ON' if include_sfx else 'OFF'})"
    )
    return out_path


def _analyze_audio_file(path: str, is_loop_or_music: bool) -> Tuple[float, float, float]:
    """Measure (duration_sec, peak_sec, clamped_level_offset_db) for audio/CATALOG.tsv."""
    dur = media_len(path)
    peak_sec = 0.0
    offset_db = 0.0

    # Decode mono 22050Hz float32 for fast peak & RMS measurement
    sr_probe = 22050
    proc = subprocess.run(
        [
            "ffmpeg",
            "-v",
            "error",
            "-i",
            path,
            "-f",
            "f32le",
            "-acodec",
            "pcm_f32le",
            "-ac",
            "1",
            "-ar",
            str(sr_probe),
            "pipe:1",
        ],
        capture_output=True,
    )
    raw = proc.stdout
    rem = len(raw) % 4
    if rem:
        raw = raw[:-rem]
    if raw:
        try:
            import numpy as np

            samples = np.frombuffer(raw, dtype="<f4")
            if samples.size > 0:
                if not is_loop_or_music:
                    peak_idx = int(np.argmax(np.abs(samples)))
                    peak_sec = peak_idx / float(sr_probe)
                active = samples[np.abs(samples) > 0.005]
                rms_src = active if active.size >= 128 else samples
                rms = float(np.sqrt(np.mean(rms_src.astype(np.float64) ** 2)))
                if rms > 1e-6:
                    rms_db = 20.0 * math.log10(rms)
                    target_db = -16.0
                    offset_db = clamp_offset(target_db - rms_db)
        except Exception:
            pass
    return dur, peak_sec, offset_db


def index_audio(audio_dir: Optional[str] = None, force: bool = False) -> str:
    """Rebuild audio/CATALOG.tsv with measured durations, peaks, and clamped [-6, +6] dB level_offsets."""
    root_dir = os.path.abspath(audio_dir or AUDIO_DIR)
    cat_path = os.path.join(root_dir, "CATALOG.tsv")

    existing: Dict[str, Dict[str, str]] = {}
    if os.path.exists(cat_path):
        try:
            for r in tsv(cat_path):
                existing[r["file"].replace("\\", "/")] = r
        except Exception:
            existing = {}

    records: List[Dict[str, str]] = []
    audio_exts = (".wav", ".mp3", ".ogg", ".flac", ".m4a")

    for top in ("sfx", "music"):
        top_dir = os.path.join(root_dir, top)
        if not os.path.isdir(top_dir):
            continue
        for dirpath, dirnames, filenames in os.walk(top_dir):
            dirnames.sort()
            for fn in sorted(filenames):
                if fn.startswith(".") or not fn.lower().endswith(audio_exts):
                    continue
                full = os.path.join(dirpath, fn)
                if os.path.islink(full):
                    continue
                rel = os.path.relpath(full, root_dir).replace("\\", "/")
                parts = rel.split("/")
                category = parts[1] if len(parts) >= 3 else top
                st_info = os.stat(full)
                size_str = str(st_info.st_size)
                mtime_str = str(int(st_info.st_mtime))

                prev = existing.get(rel)
                if (
                    not force
                    and prev is not None
                    and prev.get("size") == size_str
                    and prev.get("mtime") == mtime_str
                ):
                    clamped = clamp_offset(float(prev.get("level_offset") or 0.0))
                    prev_copy = dict(prev)
                    prev_copy["level_offset"] = f"{clamped:.1f}"
                    records.append(prev_copy)
                    continue

                dur_probe = media_len(full)
                if top == "music":
                    kind = "music"
                elif dur_probe >= 14.0:
                    kind = "loop"
                else:
                    kind = "one"
                dur, peak, offset_db = _analyze_audio_file(full, is_loop_or_music=(kind != "one"))
                use_for = (
                    prev.get("use_for")
                    if prev and prev.get("use_for")
                    else ("Background music bed" if top == "music" else CATEGORY_USE_FOR.get(category, f"{category} SFX"))
                )
                records.append({
                    "file": rel,
                    "source": (prev.get("source") if prev else None) or "curated",
                    "category": category,
                    "kind": kind,
                    "seconds": f"{dur:.2f}",
                    "peak": f"{peak:.3f}",
                    "level_offset": f"{offset_db:.1f}",
                    "use_for": use_for,
                    "licence": (prev.get("licence") if prev else None) or "user-provided",
                    "size": size_str,
                    "mtime": mtime_str,
                })

    fieldnames = [
        "file",
        "source",
        "category",
        "kind",
        "seconds",
        "peak",
        "level_offset",
        "use_for",
        "licence",
        "size",
        "mtime",
    ]
    tmp_path = cat_path + ".tmp"
    with open(tmp_path, "w", encoding="utf-8", newline="") as f:
        writer = csv.DictWriter(f, fieldnames=fieldnames, delimiter="\t")
        writer.writeheader()
        writer.writerows(records)
    os.replace(tmp_path, cat_path)
    print(f"Indexed {len(records)} audio files -> {cat_path}")
    return cat_path


def selfcheck() -> None:
    lines = [{"id": "01", "start": "0.0"}, {"id": "2", "start": "4.5"}]
    words = [
        {"start": "0.1", "word": "भारत"},
        {"start": "1.0", "word": "1906"},
        {"start": "2.2", "word": "(COVID-19)—"},
        {"start": "5.0", "word": "1906॥"},
        {"start": "6.0", "word": "Growth"},
    ]
    r = Resolver(lines, words)
    assert r("") == 0.0                                           # empty `at` guarded
    assert r("12.5") == 12.5
    assert r("@02") == 4.5 and r("@2") == 4.5                     # unpadded & padded numeric IDs
    assert r("@02-0.2") == 4.3
    assert r.pos == 3                                             # @02 updated self.pos to >= 4.5s!
    assert r("w:1906") == 5.0                                     # forward from @02 finds 5.0s 1906, not 1.0s!

    r2 = Resolver(lines, words)
    assert r2("1906") == 1906.0                                   # bare number is seconds
    assert r2("w:1906") == 1.0
    assert abs(r2("w:1906+0.3") - 1.3) < 1e-6                     # same word again: does not skip ahead
    assert abs(r2("COVID-19") - 2.2) < 1e-6                       # hyphenated token NOT parsed as -19s!
    assert abs(r2("covid-19 +0.3") - 2.5) < 1e-6                  # case-insensitive + spaced shift
    assert abs(r2("growth") - 6.0) < 1e-6                         # case-insensitive match
    r2.pos = 2
    assert r2("w:1906") == 5.0                                    # extended clean() strips ॥
    assert abs(Resolver(lines, words)("भारत-0.05") - 0.05) < 1e-6

    try:
        os.environ["MIX_STRICT"] = "1"
        r2("नहींमिला")
        raise AssertionError("missing word must fail")
    except SystemExit:
        pass
    finally:
        os.environ.pop("MIX_STRICT", None)

    assert abs(start_time(5.0, 0.3, "sfx/pop/pop_up.wav") - 4.7) < 1e-6
    assert start_time(5.0, 0.762, "sfx/ui/ui_glitchy_counter.wav") == 5.0
    assert abs(start_time(5.0, 1.258, "sfx\\ui\\ui_tick.wav") - (5.0 - 1.258)) < 1e-6  # ui_tick is peak-aligned!
    assert clamp_offset(28.0) == 6.0 and clamp_offset(-15.0) == -6.0
    print("selfcheck ok")


def main() -> None:
    ap = argparse.ArgumentParser(description="Broadcast 3-Bus Vox/Finance Audio Mixer")
    ap.add_argument("cues", nargs="?")
    ap.add_argument("--vo", help="narration wav")
    ap.add_argument("--lines", help="VO.tsv (id, start, end, text) for @NN cues")
    ap.add_argument("--words", help="WORDS.tsv from voice.py, for word cues")
    ap.add_argument("--out", default="mix.wav")
    ap.add_argument("--dur", type=float, help="mix length (default: voice + 1.0 s)")
    ap.add_argument("--dip", help="seconds or a cue: smooth Gaussian bed dip for a held breath")
    ap.add_argument("--style", help="override style for --autocues (vox, finance, stickman, noir, arcade)")
    ap.add_argument("--edit", default="EDIT.json", help="EDIT.json path for audio.bgm / audio.sfx preferences")
    ap.add_argument("--no-bgm", "--no-music", dest="no_bgm", action="store_true", help="omit background music beds (voice/SFX only)")
    ap.add_argument("--no-sfx", dest="no_sfx", action="store_true", help="omit all sound effects (voice/BGM only)")
    ap.add_argument("--autocues", action="store_true", help="auto-generate cues.tsv from EDIT.json or VO.tsv")
    ap.add_argument("--index-audio", nargs="?", const=AUDIO_DIR, default=None, help="rebuild audio/CATALOG.tsv")
    ap.add_argument("--selfcheck", action="store_true")
    a = ap.parse_args()

    if a.selfcheck:
        return selfcheck()
    if a.index_audio is not None:
        index_audio(a.index_audio)
        return

    include_bgm, include_sfx = _resolve_audio_toggles(a.edit, no_bgm=a.no_bgm, no_sfx=a.no_sfx)

    if a.autocues or (not a.cues and not os.path.exists("cues.tsv")):
        cues_path = a.cues or "cues.tsv"
        auto_generate_cues(
            out_path=cues_path,
            edit_file=a.edit,
            lines_file=a.lines or "VO.tsv",
            words_file=a.words or "WORDS.tsv",
            style=a.style,
            include_bgm=include_bgm,
            include_sfx=include_sfx,
        )
        if a.autocues and not a.vo:
            return

    cues_file = a.cues or "cues.tsv"
    if not os.path.exists(cues_file):
        auto_generate_cues(
            out_path=cues_file,
            edit_file=a.edit,
            lines_file=a.lines or "VO.tsv",
            words_file=a.words or "WORDS.tsv",
            style=a.style,
            include_bgm=include_bgm,
            include_sfx=include_sfx,
        )

    lines_rows = tsv(a.lines) if a.lines and os.path.exists(a.lines) else None
    words_rows = tsv(a.words) if a.words and os.path.exists(a.words) else None
    res = Resolver(lines_rows, words_rows)
    cues = tsv(cues_file)
    if not include_bgm:
        cues = [c for c in cues if not _is_bed_cue(c)]
    if not include_sfx:
        cues = [c for c in cues if _is_bed_cue(c)]
    cat = catalog()

    auto_dip_t: Optional[float] = None
    for c in cues:
        resolved_t = res(c.get("at", ""))
        c["t"] = resolved_t
        lbl_low = str(c.get("label") or "").strip().lower()
        if lbl_low in ("climax_riser", "peak_reveal", "riser_climax") and auto_dip_t is None:
            auto_dip_t = resolved_t
        file_key = str(c.get("file") or "").replace("\\", "/")
        peak, offset = cat.get(file_key, (0.0, 0.0))
        offset = clamp_offset(offset)
        c["gain_db"] = str(float(c.get("gain_db") or 0.0) + offset)
        if str(c.get("kind") or "one").strip().lower() == "one":
            c["t"] = start_time(c["t"], peak, file_key)

    if a.dur:
        dur = a.dur
    elif a.vo:
        dur = media_len(a.vo) + 1.0
    elif cues:
        dur = max(float(c["t"]) for c in cues) + 5.0
    else:
        dur = 5.0

    if a.dip:
        dip = Resolver(lines_rows, words_rows)(a.dip)
    else:
        dip = auto_dip_t

    build(cues, a.vo, a.out, dur, dip)


if __name__ == "__main__":
    main()
