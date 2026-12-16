# -*- coding: utf-8 -*-
"""timeline.py: word timings (WORDS.tsv), cue resolution and caption phrasing.

Cue syntax (used by EDIT.json "at"/"until"):
   12.4        absolute seconds
   @05         start of VO line 05
   @05+0.4     ... shifted
   राणा         first spoken word CONTAINING "राणा", searched forward from the previous cue
   राणा+0.3     same, shifted by +0.3 s (negative leads)
   w:1906      a spoken word that is itself a number
"""
from __future__ import annotations

import csv, os, re, unicodedata

PUNCT = re.compile(r"[।॥?,.!\"'“”‘’:;—–\-…()\[\]]")
_DEVA_DIGITS = str.maketrans("०१२३४५६७८९", "0123456789")
_EXACT_SOURCES = frozenset({
    "cartesia", "edge", "whisper", "whisper_fuzzy",
    "whisper_span", "whisper_acoustic", "acoustic", "exact",
})


def _norm_word(w: str) -> str:
    s = unicodedata.normalize("NFC", str(w or "")).translate(_DEVA_DIGITS)
    return PUNCT.sub("", s).strip().lower()


def _norm_fuzzy(w: str) -> str:
    s = _norm_word(w)
    s = s.replace("\u0901", "\u0902").replace("\u093c", "")
    s = s.replace("\u0940", "\u093f").replace("\u0942", "\u0941")
    return s


def snap_frame(t: float, fps: int = 30) -> float:
    """Snap a timestamp (seconds) to the exact nearest video frame boundary (zero half-frame lag)."""
    if fps <= 0:
        return max(0.0, float(t))
    return max(0.0, round(float(t) * fps) / float(fps))


class Timeline:
    """Zero-gap word/line cue resolver.

    Default `lead=0.0` guarantees 0ms gap between spoken voice onset, visual assets, and SFX
    (previously 0.08s caused an 80ms visual-to-SFX mismatch). Optional `fps` snaps cues cleanly
    to the nearest video frame boundary.
    """
    def __init__(self, words_tsv="WORDS.tsv", lead=0.0, fps=0):
        self.words = []  # (line, start, end, raw, clean) -- 5-tuple API preserved for all callers
        self._fuzzy = []  # parallel Devanagari/Unicode fuzzy normalized tokens
        self.estimated_lines = set()
        self.sources = set()
        self.lead = float(lead)
        self.fps = int(fps or 0)
        if os.path.exists(words_tsv):
            with open(words_tsv, encoding="utf-8-sig") as f:
                for r in csv.DictReader(f, delimiter="\t"):
                    raw_w = r.get("word", "")
                    if not raw_w:
                        continue
                    line_id = str(r.get("line", "") or "")
                    clean = _norm_word(raw_w)
                    fuzzy = _norm_fuzzy(raw_w)
                    self.words.append((line_id, float(r["start"]), float(r["end"]), raw_w, clean))
                    self._fuzzy.append(fuzzy)
                    src = r.get("src", "estimate")
                    if src:
                        self.sources.add(src)
                    if src not in _EXACT_SOURCES:
                        self.estimated_lines.add(line_id)
        self.ptr = 0

    def _finish(self, t_val: float) -> float:
        t_val = max(0.0, float(t_val))
        return snap_frame(t_val, self.fps) if self.fps > 0 else t_val

    def lines(self):
        out = {}
        for w in self.words:
            a = out.setdefault(w[0], [w[1], w[2]])
            a[0], a[1] = min(a[0], w[1]), max(a[1], w[2])
        return out

    def end(self):
        return self.words[-1][2] if self.words else 0.0

    def scene_words(self, t0, t1):
        """Return spoken words [(start, end, raw, clean), ...] whose onset lies within [t0, t1]."""
        return [(w[1], w[2], w[3], w[4]) for w in self.words if t0 - 0.02 <= w[1] < t1 - 0.01]

    def resolve_in_window(self, cue, t_min, t_max, default=None, advance=True):
        """Resolve a cue strictly inside the current scene window [t_min, t_max] first so a word-cued
        asset/animation/diorama stop NEVER jumps to a matching word in another scene (0ms scene-locked sync)."""
        if cue in (None, "", "-"):
            return default
        if isinstance(cue, (int, float)):
            return self._finish(float(cue))
        s = str(cue).strip()
        if s.startswith("@") or re.fullmatch(r"-?\d+(\.\d+)?([+-]\d+(\.\d+)?)?", s):
            return self.resolve(s, default=default, advance=advance, min_time=None)
        shift = 0.0
        m = re.match(r"^(.*?)([+-]\d+(?:\.\d+)?)$", s)
        if m and m.group(1) and not re.fullmatch(r"-?\d+(\.\d+)?", s):
            s_core, shift = m.group(1), float(m.group(2))
        else:
            s_core = s
        raw_target = s_core[2:] if s_core.startswith("w:") else s_core
        target = _norm_word(raw_target)
        toks = [t for t in target.split() if t]
        first_tok = toks[0] if toks else target
        fuzzy_target = _norm_fuzzy(target)
        fuzzy_first = _norm_fuzzy(first_tok)
        win_indices = [
            k for k, w in enumerate(self.words)
            if (t_min is None or w[1] >= t_min - 0.02) and (t_max is None or w[1] < t_max - 0.01)
        ]
        ordered = [k for k in win_indices if k >= self.ptr] + [k for k in win_indices if k < self.ptr]

        def _hit(tok, ftok, k, exact):
            w_clean = _norm_word(self.words[k][4])
            w_fuz = self._fuzzy[k] if k < len(self._fuzzy) else _norm_fuzzy(w_clean)
            if not w_clean or not tok:
                return False
            if exact:
                return w_clean == tok or (bool(ftok) and w_fuz == ftok)
            return (
                tok in w_clean
                or (len(w_clean) >= 3 and w_clean in tok)
                or (bool(ftok) and (ftok in w_fuz or (len(w_fuz) >= 3 and w_fuz in ftok)))
            )

        passes = [
            (target, fuzzy_target, True),
            (first_tok, fuzzy_first, True),
            (target, fuzzy_target, False),
            (first_tok, fuzzy_first, False),
        ]
        if len(first_tok) >= 5:
            passes.append((first_tok[:4], fuzzy_first[:4], False))
        for tok, ftok, exact in passes:
            if not tok:
                continue
            for k in ordered:
                if _hit(tok, ftok, k, exact):
                    if advance:
                        self.ptr = k
                    return self._finish(self.words[k][1] + shift - self.lead)
        res = self.resolve(cue, default=default, advance=advance, min_time=t_min)
        if res is not None and t_min is not None and t_max is not None and not (t_min - 0.02 <= res < t_max):
            return default if default is not None else t_min
        return res

    def resolve(self, cue, default=None, advance=True, min_time=None):
        if cue in (None, "", "-"):
            return default
        if isinstance(cue, (int, float)):
            return self._finish(float(cue))
        cue = str(cue).strip()
        shift = 0.0
        m = re.match(r"^(.*?)([+-]\d+(?:\.\d+)?)$", cue)
        if m and m.group(1) and not re.fullmatch(r"-?\d+(\.\d+)?", cue):
            cue, shift = m.group(1), float(m.group(2))
        if re.fullmatch(r"\d+(\.\d+)?", cue):
            return self._finish(float(cue) + shift)
        if cue.startswith("@"):
            raw_id = cue[1:].strip()
            for k, w in enumerate(self.words):
                if w[0] == raw_id or (raw_id.isdigit() and w[0].isdigit() and int(w[0]) == int(raw_id)):
                    if min_time is not None and w[1] < min_time - 1e-4:
                        continue
                    if advance:
                        self.ptr = k
                    return self._finish(w[1] + shift - self.lead)
            if default is not None:
                return default
            # Graceful fallback: interpolate by line index instead of crashing
            if raw_id.isdigit() and self.words:
                lns = sorted(self.lines().items())
                idx = min(max(0, int(raw_id) - 1), len(lns) - 1)
                return self._finish(lns[idx][1][0] + shift - self.lead)
            return default if default is not None else 0.0

        raw_target = cue[2:] if cue.startswith("w:") else cue
        target = _norm_word(raw_target)
        toks = [t for t in target.split() if t]
        fuzzy_toks = [_norm_fuzzy(t) for t in toks]
        first_tok = toks[0] if toks else target
        first_fuzzy = fuzzy_toks[0] if fuzzy_toks else _norm_fuzzy(target)
        # Search forward from current pointer first (respecting min_time if provided)
        forward_range = list(range(self.ptr, len(self.words)))

        # Pass 0: Multi-word phrase match (e.g. "आग कैसे" -> exact start of phrase, not earlier stray word)
        if len(toks) >= 2:
            plen = len(toks)
            for k in forward_range:
                if k + plen > len(self.words):
                    break
                if all(
                    (self.words[k + j][4] == toks[j] or (fuzzy_toks[j] and self._fuzzy[k + j] == fuzzy_toks[j]))
                    for j in range(plen)
                ):
                    cand_t = self.words[k][1] + shift - self.lead
                    if min_time is not None and cand_t <= min_time:
                        continue
                    if advance:
                        self.ptr = k
                    return self._finish(cand_t)

        def hit(tok, ftok, w_clean, w_fuzzy, mode):
            if not w_clean or not tok:
                return False
            if mode == "exact":
                return w_clean == tok
            if mode == "fuzzy_exact":
                return bool(ftok) and w_fuzzy == ftok
            return (
                tok in w_clean
                or (len(w_clean) >= 3 and w_clean in tok)
                or (ftok and ftok in w_fuzzy)
                or (len(w_fuzzy) >= 3 and ftok and w_fuzzy in ftok)
            )

        passes = [
            (target, _norm_fuzzy(target), "exact"),
            (first_tok, first_fuzzy, "exact"),
            (target, _norm_fuzzy(target), "fuzzy_exact"),
            (first_tok, first_fuzzy, "fuzzy_exact"),
            (target, _norm_fuzzy(target), "sub"),
            (first_tok, first_fuzzy, "sub"),
        ]
        if len(first_tok) >= 5:
            passes.append((first_tok[:4], first_fuzzy[:4], "sub"))
        for tok, ftok, mode in passes:
            if not tok:
                continue
            for k in forward_range:
                if hit(tok, ftok, self.words[k][4], self._fuzzy[k], mode):
                    cand_t = self.words[k][1] + shift - self.lead
                    if min_time is not None and cand_t <= min_time:
                        continue
                    if advance:
                        self.ptr = k
                    return self._finish(cand_t)
        # If not found forward and min_time is None, check full word list
        if min_time is None:
            for k in range(0, self.ptr):
                wc, wf = self.words[k][4], self._fuzzy[k]
                if wc and target and (target in wc or first_tok in wc or (first_fuzzy and first_fuzzy in wf)):
                    if advance:
                        self.ptr = k
                    return self._finish(self.words[k][1] + shift - self.lead)
        # Never crash with SystemExit: return default or advance smoothly from current pointer
        if default is not None:
            return default
        if self.words:
            k = min(self.ptr + 3, len(self.words) - 1)
            if advance:
                self.ptr = k
            return self._finish(max(min_time + 0.8 if min_time is not None else 0.0, self.words[k][1] + shift - self.lead))
        return (min_time + 2.0) if min_time is not None else 0.0

    def phrases(self, max_chars=34, max_words=6, min_gap=0.35):
        """Group words into caption phrases: break on punctuation, pauses, line ends, length."""
        out, cur = [], []
        for i, w in enumerate(self.words):
            cur.append(w)
            nxt = self.words[i + 1] if i + 1 < len(self.words) else None
            text_len = sum(len(x[4]) + 1 for x in cur)
            brk = (nxt is None or nxt[0] != w[0] or nxt[1] - w[2] > min_gap
                   or re.search(r"[।?!,…—]$", w[3]) or len(cur) >= max_words or text_len >= max_chars)
            if brk:
                out.append({"words": [(x[3].strip(), x[1], x[2]) for x in cur],
                            "start": cur[0][1], "end": cur[-1][2]})
                cur = []
        for a, b in zip(out, out[1:]):  # hold each phrase until the next one (max 0.6 s of air)
            a["hold"] = min(b["start"], a["end"] + 0.6)
        if out:
            out[-1]["hold"] = out[-1]["end"] + 1.0
        return out
