#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""script_audit.py: 0-100 Viral Script & Retention Auditor for 2d-video-editing-studio V4.0.

Scores narration scripts (LINES.tsv, VO.tsv, raw text, or list of lines) across 6 concrete
editorial retention gates calibrated for Hindi/Hinglish (195 WPM) and English (160 WPM):

  1. Cliche Opener Detector (-28, auto-fail)
  2. 3-Second Hook Energy (sentence length <= 22 words, numeric/currency & tension cues)
  3. Open-Loop Re-Hook Pivots (>= 2 on shorts, >= target_sec // 25 on longer scripts)
  4. Word-Count & Duration Calibration + visual beat gap recommendation (1.2s hook, 2.2-3.0s body)
  5. Sensory & Financial Action Richness (money, charts, clocks, comparisons, shock/twist triggers)
  6. 7-Act Psychological Mapping (ACT_MAP: Cold Open -> Circular Aftermath)

CLI:
    python3 core/script_audit.py <LINES.tsv|SCRIPT.txt> [--target-sec 60] [--lang auto] [--style finance]
"""
from __future__ import annotations

import argparse
import csv
import json
import math
import os
import re
import sys
from pathlib import Path
from typing import Any, Dict, List, Optional, Sequence, Tuple, Union

# ---------------------------------------------------------------------------
# Empirical WPM & 7-Act Psychological Architecture
# ---------------------------------------------------------------------------

WPM_BY_LANG: Dict[str, int] = {
    "hi": 195,
    "hindi": 195,
    "hinglish": 195,
    "en": 160,
    "english": 160,
}

ACT_MAP: List[Dict[str, Any]] = [
    {
        "act": 0,
        "key": "cold_open",
        "name": "Cold Open",
        "start_pct": 0.00,
        "end_pct": 0.08,
        "energy": "HIGH",
        "purpose": "3-second pattern interrupt, high-stakes number or paradox, zero throat-clearing",
    },
    {
        "act": 1,
        "key": "origin",
        "name": "Origin",
        "start_pct": 0.08,
        "end_pct": 0.20,
        "energy": "MEDIUM",
        "purpose": "Establish human stakes, baseline context, and the relatable starting trap",
    },
    {
        "act": 2,
        "key": "mechanism",
        "name": "Mechanism",
        "start_pct": 0.20,
        "end_pct": 0.40,
        "energy": "HIGH",
        "purpose": "Visual explanation of how the system/math works (charts, calc cards, comparisons)",
    },
    {
        "act": 3,
        "key": "catalyst",
        "name": "Catalyst",
        "start_pct": 0.40,
        "end_pct": 0.58,
        "energy": "MEDIUM",
        "purpose": "Trigger event, hidden fee/rule, or behavioral shift that changes the trajectory",
    },
    {
        "act": 4,
        "key": "twist_countdown",
        "name": "Twist/Countdown",
        "start_pct": 0.58,
        "end_pct": 0.78,
        "energy": "PEAK",
        "purpose": "Open-loop payoff, contrarian reveal, signature hero visual beat (~65%)",
    },
    {
        "act": 5,
        "key": "climax",
        "name": "Climax",
        "start_pct": 0.78,
        "end_pct": 0.92,
        "energy": "HIGH",
        "purpose": "Maximum contrast or financial/emotional consequence laid bare",
    },
    {
        "act": 6,
        "key": "circular_aftermath",
        "name": "Circular Aftermath",
        "start_pct": 0.92,
        "end_pct": 1.00,
        "energy": "RESOLVE",
        "purpose": "Callback to Cold Open, distilled rule/manifesto, memorable lingering punchline",
    },
]

# ---------------------------------------------------------------------------
# Lexical Patterns (Bilingual EN + HI + Hinglish)
# ---------------------------------------------------------------------------

_DEVANAGARI_RE = re.compile(r"[\u0900-\u097F]")
_WORD_RE = re.compile(r"[\u0900-\u097FA-Za-z0-9₹$€£%]+(?:['’./-][\u0900-\u097FA-Za-z0-9%]+)*")
_SENTENCE_SPLIT_RE = re.compile(r"(?<=[।॥?!.])\s+|\n+")

_HINGLISH_MARKERS = {
    "hai", "hain", "nahi", "nahin", "kya", "kyunki", "kyuki", "lekin", "magar",
    "paisa", "paise", "doston", "dosto", "aaj", "tum", "tumhara", "aap", "aapka",
    "woh", "yeh", "karo", "karna", "hota", "hoti", "raaz", "dhoka", "galti",
    "samajh", "dekho", "socho", "jab", "tab", "tabhi", "agar", "sirf", "bilkul",
    "asli", "sach", "fayda", "nuksan", "nuksaan", "zindagi", "baat", "bhi",
    "matlab", "zyada", "kam", "karod", "crore", "lakh", "rupaye", "rupees",
}

# Banned cliche openers (deduct -28 and auto-fail)
_CLICHE_PATTERNS: List[Tuple[str, re.Pattern]] = [
    ("hello friends", re.compile(r"\b(?:hello|hi|hey)\s+(?:friends|guys|everyone|folks|viewers|doston|dosto)\b", re.I)),
    ("welcome back", re.compile(r"\bwelcome\s+back\b|\bwelcome\s+to\s+(?:my|our|this)\s+(?:channel|video|episode)\b", re.I)),
    ("once upon a time", re.compile(r"\bonce\s+upon\s+a\s+time\b", re.I)),
    ("in today's video", re.compile(r"\bin\s+(?:today'?s|this)\s+video\b|\btoday\s+we(?:'re|\s+are|\s+will)\s+(?:going\s+to\s+)?(?:talk|learn|discuss|explore)\b", re.I)),
    ("दोस्तों आज हम", re.compile(r"दोस्त(?:ों|ो)\s*,?\s*आज\s+हम")),
    ("एक बार की बात है", re.compile(r"एक\s+बार\s+की\s+बात\s+है")),
    ("आज की इस वीडियो में", re.compile(r"आज\s+क[ीे]\s+इस\s+वीडियो\s+में")),
    ("नमस्कार दोस्तों", re.compile(r"(?:नमस्कार|नमस्ते|हैलो|हेलो)\s+दोस्त(?:ों|ो)")),
    ("स्वागत है आपका", re.compile(r"स्वागत\s+है\s+आपका")),
    ("doston aaj hum", re.compile(r"\bdost(?:on|o)\s*,?\s*aaj\s+hum\b", re.I)),
    ("ek baar ki baat hai", re.compile(r"\bek\s+baar\s+ki\s+baat\s+hai\b", re.I)),
    ("aaj ki is video mein", re.compile(r"\baaj\s+k[ie]\s+is\s+video\s+m(?:ein|e)\b", re.I)),
]

# Hook energy signals
_HOOK_NUMBER_RE = re.compile(
    r"(?:₹|\$|€|£)\s*\d[\d,.]*|\d[\d,.]*\s*(?:%|x\b|X\b|cr\b|crore|crores|lakh|lakhs|million|billion|trillion|k\b|m\b|b\b)"
    r"|\b\d[\d,.]*\b"
    r"|(?:करोड़|करोड़ों|लाख|लाखों|हज़ार|हजार|अरब|प्रतिशत|फ़ीसदी)",
    re.I,
)

_HOOK_TENSION_PATTERNS: List[re.Pattern] = [
    re.compile(r"[?!—–]"),
    re.compile(
        r"\b(?:secret|secrets|trap|trapped|mistake|mistakes|billion|billions|crore|crores|million|"
        r"lie|lies|hidden|never|stop|why|what\s+if|shocking|bankrupt|broke|scam|crash|collapse|"
        r"truth|myth|actually|silent|deadly|stealing|steal|losing|lose|costing|danger|warning|"
        r"impossible|paradox|wrong|fool|rigged|hack|weird|crazy|destroyed)\b",
        re.I,
    ),
    re.compile(
        r"(?:राज़|राज|धोखा|करोड़|ग़लती|गलती|जाल|खतरनाक|बर्बाद|असली\s+सच|झूठ|क्यों|कैसे|क्या|"
        r"चौंक|चौंकाने|चोरी|नुकसान|गायब|सीक्रेट|ट्रैप|खेल|साजिश|अमीर|गरीब|जीरो|शून्य)"
    ),
    re.compile(
        r"\b(?:raaz|dhoka|galti|jaal|barbaad|asli\s+sach|jhooth|kyon|kyu|kaise|nuksaan|nuksan|"
        r"gayab|saazish|ameer|gareeb|zero)\b",
        re.I,
    ),
]

# Open-loop re-hook pivot markers
_PIVOT_PATTERNS: List[Tuple[str, re.Pattern]] = [
    ("but", re.compile(r"\bbut\b", re.I)),
    ("until", re.compile(r"\buntil\b", re.I)),
    ("however", re.compile(r"\bhowever\b", re.I)),
    ("suddenly", re.compile(r"\bsuddenly\b", re.I)),
    ("the catch", re.compile(r"\bthe\s+catch\b|\bcatch\s+is\b", re.I)),
    ("here's why", re.compile(r"\bhere(?:'s|\s+is)\s+(?:why|the\s+(?:problem|twist|truth|secret|trap|real\s+reason))\b", re.I)),
    ("turns out", re.compile(r"\bturns?\s+out\b|\bplot\s+twist\b|\bwait\b|\bexcept\b|\binstead\b|\byet\b", re.I)),
    ("what nobody tells you", re.compile(r"\b(?:what\s+nobody|nobody\s+tells|truth\s+is|that'?s\s+when|even\s+worse)\b", re.I)),
    ("लेकिन", re.compile(r"लेकिन")),
    ("तभी", re.compile(r"तभी")),
    ("असली सच", re.compile(r"असली\s+(?:सच|खेल|वजह|कारण)")),
    ("मगर", re.compile(r"मगर|परंतु|परन्तु")),
    ("जबकि", re.compile(r"जबकि|अचानक|रुको|रुकिए|ट्विस्ट|इसके\s+उलट|सच्चाई\s+यह")),
    ("lekin", re.compile(r"\b(?:lekin|tabhi|magar|jabki|achanak|asli\s+sach|asli\s+khel|ruko|twist\s+yeh)\b", re.I)),
]

# Sensory & financial action triggers
_SENSORY_CATEGORIES: Dict[str, re.Pattern] = {
    "money_currency": re.compile(
        r"(?:₹|\$|€|£)\s*\d[\d,.]*|\b(?:rupee|rupees|dollar|dollars|salary|income|profit|loss|tax|taxes|"
        r"emi|debt|loan|sip|invest|investing|investment|compound|compounding|wealth|gold|bank|cash|wallet|"
        r"credit\s+card|banknote|vault|dividend|asset|liability|portfolio|crore|lakh|billion|million|"
        r"paisa|paise|karz|byaaj|nivesh)\b"
        r"|(?:पैसा|पैसे|रुपये|रुपए|सैलरी|टैक्स|कर्ज|कर्ज़|ब्याज|निवेश|मुनाफा|करोड़|लाख|बैंक|सोना|जेब|ईएमआई|लोन|दौलत)",
        re.I,
    ),
    "charts_metrics": re.compile(
        r"\d[\d,.]*\s*(?:%|x\b|X\b)|\b(?:percent|percentage|chart|graph|rate|growth|inflation|return|returns|"
        r"market|index|nifty|sensex|s&p|spike|drop|surge|double|triple|multiply|exponential|ratio|margin|score)\b"
        r"|(?:प्रतिशत|फ़ीसदी|ग्राफ|चार्ट|महंगाई|रिटर्न|शेयर|मार्केट|गिरावट|बढ़ोतरी|दोगुना|गुना)",
        re.I,
    ),
    "time_clocks": re.compile(
        r"\b(?:19\d{2}|20\d{2})\b|\b\d+\+?\s*(?:years?|yrs?|months?|weeks?|days?|hours?|minutes?|seconds?|decades?)\b"
        r"|\b(?:decade|decades|century|daily|every\s+day|every\s+month|clock|countdown|deadline|hourglass|retire|retirement|patience)\b"
        r"|(?:साल|वर्ष|महीने|महीना|दिन|घंटे|दशक|सदी|वक्त|समय|घड़ी|रोज़|रोज|रिटायरमेंट|इंतजार)",
        re.I,
    ),
    "comparisons": re.compile(
        r"\b(?:vs\.?|versus|before|after|rich\s+vs\.?\s+poor|buy\s+vs\.?\s+rent|compare|compared|comparison|"
        r"winner|loser|difference|contrast|either|whereas|unlike|better\s+than|worse\s+than|more\s+than|less\s+than)\b"
        r"|(?:बनाम|तुलना|फर्क|अंतर|पहले|बाद|अमीर|गरीब|खरीदना|किराया|मुकाबले|बजाय)",
        re.I,
    ),
    "shock_twist_sfx": re.compile(
        r"\b(?:crash|crashed|boom|zero|trap|secret|vanish|vanished|stolen|hidden|collapse|collapsed|"
        r"explode|exploded|alert|danger|mistake|bankrupt|shatter|shock|shocking|instant|snap|wipe|wiped|"
        r"drain|drained|burn|burned|stamp|red\s+flag)\b"
        r"|(?:धोखा|राज़|गायब|जीरो|शून्य|जाल|खतरा|बर्बाद|धमाका|झटका|चौंकाने|गलती|ग़लती|खत्म|लूट|तबाह)",
        re.I,
    ),
}

# Concrete metric extraction regexes
_CURRENCY_ENTITY_RE = re.compile(
    r"(?:₹|\$|€|£|Rs\.?\s*)\s*\d[\d,.]*(?:\s*(?:Cr\.?|crores?|lakhs?|L\b|K\b|M\b|B\b|T\b|million|billion|trillion|हज़ार|हजार|लाख|करोड़))?"
    r"(?:\s*/\s*(?:day|month|mo|yr|year|दिन|महीने|साल))?",
    re.I,
)
_PERCENT_ENTITY_RE = re.compile(r"\d[\d,.]*\s*(?:%|percent|प्रतिशत|फ़ीसदी)", re.I)
_YEAR_ENTITY_RE = re.compile(r"\b(?:18|19|20)\d{2}\b")
_MULTIPLIER_ENTITY_RE = re.compile(r"\b\d+(?:\.\d+)?\s*[xX]\b|\b\d+\s*(?:गुना|times)\b", re.I)
_TIMESPAN_ENTITY_RE = re.compile(
    r"\b\d+\+?\s*(?:years?|yrs?|months?|weeks?|days?|hours?|minutes?|decades?|साल|वर्ष|महीने|दिन|दशक)\b",
    re.I,
)


# ---------------------------------------------------------------------------
# Helpers
# ---------------------------------------------------------------------------

def _load_lines(lines_or_text: Union[str, Path, Sequence[Any]]) -> List[Dict[str, str]]:
    """Normalize input (file path, raw text, list[str], or list[dict]) into [{id, text}]."""
    if isinstance(lines_or_text, Path):
        lines_or_text = str(lines_or_text)

    if isinstance(lines_or_text, str):
        stripped = lines_or_text.strip()
        if stripped and "\n" not in stripped and os.path.isfile(stripped):
            path = Path(stripped)
            ext = path.suffix.lower()
            raw = path.read_text(encoding="utf-8")
            if ext == ".tsv":
                rows: List[Dict[str, str]] = []
                with open(path, encoding="utf-8") as f:
                    reader = csv.DictReader(f, delimiter="\t")
                    for idx, r in enumerate(reader, 1):
                        txt = (r.get("text") or r.get("line") or "").strip()
                        if txt:
                            rows.append({"id": str(r.get("id") or f"{idx:02d}"), "text": txt})
                if rows:
                    return rows
            elif ext == ".json":
                data = json.loads(raw)
                if isinstance(data, list):
                    return _load_lines(data)
                if isinstance(data, dict) and "lines" in data:
                    return _load_lines(data["lines"])
            # Treat as plain text script
            lines_or_text = raw

        # Parse multi-line text (or tab-separated inline text)
        raw_lines = [ln.strip() for ln in str(lines_or_text).splitlines() if ln.strip()]
        if raw_lines and "\t" in raw_lines[0]:
            first_cols = [c.strip().lower() for c in raw_lines[0].split("\t")]
            if "text" in first_cols:
                t_idx = first_cols.index("text")
                id_idx = first_cols.index("id") if "id" in first_cols else 0
                out_tsv: List[Dict[str, str]] = []
                for idx, rline in enumerate(raw_lines[1:], 1):
                    cols = rline.split("\t")
                    if t_idx < len(cols) and cols[t_idx].strip():
                        lid = cols[id_idx].strip() if id_idx < len(cols) else f"{idx:02d}"
                        out_tsv.append({"id": lid, "text": cols[t_idx].strip()})
                if out_tsv:
                    return out_tsv

        out_txt: List[Dict[str, str]] = []
        # If single paragraph, split on sentence boundaries so 7-Act mapping has granularity
        if len(raw_lines) == 1:
            parts = [s.strip() for s in _SENTENCE_SPLIT_RE.split(raw_lines[0]) if s.strip()]
            raw_lines = parts or raw_lines
        for idx, ln in enumerate(raw_lines, 1):
            # Strip optional leading timestamps / line prefixes like "[00:00 - 00:04] Line 01:"
            cleaned = re.sub(r"^\[[\d:\s\-]+\]\s*(?:Line\s*\d+\s*:\s*)?", "", ln, flags=re.I).strip()
            cleaned = re.sub(r"^(?:L?\d{1,3})\s*[:\t]\s*", "", cleaned).strip()
            if cleaned:
                out_txt.append({"id": f"{idx:02d}", "text": cleaned})
        return out_txt

    out_seq: List[Dict[str, str]] = []
    for idx, item in enumerate(lines_or_text, 1):
        if isinstance(item, dict):
            txt = str(item.get("text") or item.get("line") or "").strip()
            lid = str(item.get("id") or f"{idx:02d}")
            if txt:
                out_seq.append({"id": lid, "text": txt})
        else:
            txt = str(item).strip()
            if txt:
                out_seq.append({"id": f"{idx:02d}", "text": txt})
    return out_seq


def _tokenize_words(text: str) -> List[str]:
    return _WORD_RE.findall(text or "")


def _detect_language(full_text: str, lang: str = "auto") -> Tuple[str, int]:
    """Detect Devanagari vs Hinglish vs English and calibrate empirical WPM."""
    lg = (lang or "auto").strip().lower()
    if lg in ("hi", "hindi"):
        return "hi", WPM_BY_LANG["hi"]
    if lg in ("hinglish", "hi-en", "en-hi"):
        return "hinglish", WPM_BY_LANG["hinglish"]
    if lg in ("en", "english"):
        return "en", WPM_BY_LANG["en"]

    letters = [ch for ch in full_text if ch.isalpha()]
    dev_count = len(_DEVANAGARI_RE.findall(full_text))
    if letters and (dev_count / float(len(letters))) >= 0.15:
        return "hi", WPM_BY_LANG["hi"]

    tokens = [w.lower() for w in re.findall(r"[A-Za-z]+", full_text)]
    if tokens:
        hinglish_hits = [w for w in tokens if w in _HINGLISH_MARKERS]
        distinct_hits = len(set(hinglish_hits))
        ratio = len(hinglish_hits) / float(len(tokens))
        if distinct_hits >= 3 or ratio >= 0.10:
            return "hinglish", WPM_BY_LANG["hinglish"]

    return "en", WPM_BY_LANG["en"]


def _first_sentence(lines: List[Dict[str, str]]) -> str:
    if not lines:
        return ""
    first_line = lines[0]["text"].strip()
    parts = [s.strip() for s in _SENTENCE_SPLIT_RE.split(first_line) if s.strip()]
    return parts[0] if parts else first_line


def _act_for_progress(pct: float) -> Dict[str, Any]:
    p = max(0.0, min(0.9999, float(pct)))
    for act in ACT_MAP:
        if act["start_pct"] <= p < act["end_pct"]:
            return act
    return ACT_MAP[-1]


def _classify_hook_formula(
    first_sent: str,
    opening_window: str,
    cliche_hit: Optional[str],
    has_num: bool,
    has_tension: bool,
    s1_words: int,
) -> str:
    if cliche_hit:
        return "CLICHE_OPENER_FAIL"
    has_q = "?" in first_sent
    has_curr = bool(re.search(r"₹|\$|€|£|crore|lakh|billion|million|करोड़|लाख", opening_window, re.I))
    has_myth = bool(re.search(
        r"\b(?:lie|myth|wrong|never|stop|trap|mistake|secret|illusion)\b|झूठ|धोखा|गलती|ग़लती|जाल|राज़|भ्रम",
        opening_window,
        re.I,
    ))
    if has_curr and has_q:
        return "FINANCIAL_STAKES_QUESTION"
    if has_num and has_myth:
        return "STAT_SHOCK_CONTRARIAN"
    if has_curr or (has_num and has_tension):
        return "QUANTIFIED_TENSION_HOOK"
    if has_myth:
        return "CONTRARIAN_MYTH_BREAKER"
    if has_q and s1_words <= 22:
        return "CURIOSITY_GAP_QUESTION"
    if has_tension and s1_words <= 22:
        return "DIRECT_TENSION_OPEN"
    return "FLAT_OPENER"


def _grade_for_score(score: int, cliche_failed: bool) -> str:
    if cliche_failed:
        return "F"
    if score >= 92:
        return "S"
    if score >= 84:
        return "A"
    if score >= 74:
        return "B"
    if score >= 62:
        return "C"
    if score >= 50:
        return "D"
    return "F"


# ---------------------------------------------------------------------------
# Main Auditor
# ---------------------------------------------------------------------------

def audit_script(
    lines_or_text: Union[str, Path, Sequence[Any]],
    target_sec: float = 60.0,
    lang: str = "auto",
    style: str = "finance",
) -> Dict[str, Any]:
    """Run the 6-gate viral retention audit on a script and return a 0-100 diagnostic report."""
    lines = _load_lines(lines_or_text)
    target_sec = max(5.0, float(target_sec or 60.0))

    if not lines:
        return {
            "score": 0,
            "grade": "F",
            "passed": False,
            "lang": "en",
            "style": style,
            "word_count": 0,
            "target_words": int(round(target_sec * 160 / 60.0)),
            "target_sec": target_sec,
            "est_duration_s": 0.0,
            "wpm": 160,
            "issues": ["Script is empty — provide LINES.tsv or narration text."],
            "strengths": [],
            "acts": [],
            "metrics_found": {
                "currencies": [],
                "percentages": [],
                "years": [],
                "multipliers": [],
                "time_spans": [],
                "sensory_counts": {},
                "total_sensory_hits": 0,
            },
            "hook_formula": "EMPTY_SCRIPT",
            "beat_gap": {"hook_s": 1.2, "body_s": 2.4, "climax_s": 1.5, "recommended_beats": 0},
            "checks": {},
        }

    full_text = "\n".join(ln["text"] for ln in lines)
    detected_lang, wpm = _detect_language(full_text, lang=lang)
    line_word_counts = [len(_tokenize_words(ln["text"])) for ln in lines]
    word_count = sum(line_word_counts)
    est_duration_s = round((word_count / float(wpm)) * 60.0, 2) if wpm else 0.0
    target_words = max(1, int(round(target_sec * wpm / 60.0)))

    score = 100.0
    issues: List[str] = []
    strengths: List[str] = []
    checks: Dict[str, Any] = {}

    # ------------------------------------------------------------------
    # 1. Cliche Opener Detector (-28, auto-fail)
    # ------------------------------------------------------------------
    opening_window = " ".join(ln["text"] for ln in lines[:2])
    first_sent = _first_sentence(lines)
    cliche_hit: Optional[str] = None
    for label, pat in _CLICHE_PATTERNS:
        if pat.search(first_sent) or pat.search(lines[0]["text"]):
            cliche_hit = label
            break

    cliche_failed = cliche_hit is not None
    if cliche_failed:
        score -= 28.0
        issues.append(
            f"[CLICHE_OPENER -28 | AUTO-FAIL] Opening uses banned throat-clearing phrase '{cliche_hit}'. "
            "Cut the greeting and drop straight into stakes, a number, or a contrarian question in 0-3s."
        )
    else:
        strengths.append("Zero cliché greeting — drops straight into the premise.")
    checks["cliche_opener"] = {
        "passed": not cliche_failed,
        "detected": cliche_hit,
        "penalty": -28 if cliche_failed else 0,
    }

    # ------------------------------------------------------------------
    # 2. 3-Second Hook Energy
    # ------------------------------------------------------------------
    s1_words = len(_tokenize_words(first_sent))
    hook_penalty = 0
    if s1_words > 22:
        pen = 12 if s1_words <= 32 else 16
        hook_penalty += pen
        score -= pen
        issues.append(
            f"[HOOK_LENGTH -{pen}] Sentence 1 is {s1_words} words (limit <= 22 words for a 3-second hook). "
            "Split or tighten into a punchy 8-16 word opener."
        )
    else:
        strengths.append(f"Tight 3-second opening sentence ({s1_words} words <= 22).")

    hook_num_matches = _HOOK_NUMBER_RE.findall(opening_window)
    hook_tension_hits = sum(1 for pat in _HOOK_TENSION_PATTERNS if pat.search(opening_window))
    has_hook_num = bool(hook_num_matches)
    has_hook_tension = hook_tension_hits > 0

    if not has_hook_num and not has_hook_tension:
        score -= 14.0
        hook_penalty += 14
        issues.append(
            "[HOOK_ENERGY -14] Opening lacks both quantified stakes (numbers/₹/$/%) and contrast/tension cues "
            "(?, !, —, secret/trap/mistake/राज़/धोखा)."
        )
    elif not has_hook_num:
        score -= 4.0
        hook_penalty += 4
        issues.append(
            "[HOOK_STAKES -4] Opening has tension but no concrete number or currency anchor — adding a specific "
            "figure (₹, $, %, year) sharply lifts 3-second hold."
        )
    elif not has_hook_tension:
        score -= 6.0
        hook_penalty += 6
        issues.append(
            "[HOOK_TENSION -6] Opening cites a number but lacks curiosity/contrast tension (?, !, —, trap/secret/mistake)."
        )
    else:
        strengths.append(
            f"High-energy 3s hook: concrete anchor ({hook_num_matches[0].strip()}) + tension/contrast cue."
        )

    hook_formula = _classify_hook_formula(
        first_sent, opening_window, cliche_hit, has_hook_num, has_hook_tension, s1_words
    )
    checks["hook_energy"] = {
        "sentence1_words": s1_words,
        "has_number_or_currency": has_hook_num,
        "has_tension_cue": has_hook_tension,
        "hook_formula": hook_formula,
        "penalty": -hook_penalty,
    }

    # ------------------------------------------------------------------
    # 3. Open-Loop Re-Hook Pivots
    # ------------------------------------------------------------------
    required_pivots = 2 if target_sec <= 75.0 else max(2, int(target_sec // 25))
    pivots_found: List[Dict[str, Any]] = []
    for idx, ln in enumerate(lines):
        # Count at most 1 distinct pivot per line to prevent artificially inflated counts
        for pname, ppat in _PIVOT_PATTERNS:
            if ppat.search(ln["text"]):
                pivots_found.append({"line": ln["id"], "index": idx, "pivot": pname})
                break

    pivot_count = len(pivots_found)
    pivot_penalty = 0
    if pivot_count < required_pivots:
        deficit_ratio = (required_pivots - pivot_count) / float(max(1, required_pivots))
        pivot_penalty = int(round(18.0 * deficit_ratio))
        score -= pivot_penalty
        issues.append(
            f"[OPEN_LOOPS -{pivot_penalty}] Found {pivot_count} re-hook pivot(s); need >= {required_pivots} "
            f"for a {int(round(target_sec))}s script (use 'but', 'until', 'the catch', 'here's why', 'लेकिन', 'तभी', 'असली सच')."
        )
    else:
        strengths.append(f"Strong retention re-hooks: {pivot_count} open-loop pivots (required >= {required_pivots}).")

    checks["open_loops"] = {
        "found": pivot_count,
        "required": required_pivots,
        "pivots": pivots_found,
        "penalty": -pivot_penalty,
    }

    # ------------------------------------------------------------------
    # 4. Word-Count & Duration Calibration + Visual Beat Gap
    # ------------------------------------------------------------------
    ratio = word_count / float(max(1, target_words))
    dur_penalty = 0
    if ratio < 0.45:
        dur_penalty = 20
        score -= dur_penalty
        issues.append(
            f"[UNDERWRITTEN -{dur_penalty}] Only {word_count} words (~{est_duration_s:.1f}s at {wpm} WPM) "
            f"vs target {target_words} words ({target_sec:.0f}s). Expand script to avoid visual starvation."
        )
    elif ratio < 0.80 or ratio > 1.25:
        if ratio < 0.65 or ratio > 1.40:
            dur_penalty = 14
        else:
            dur_penalty = 7
        score -= dur_penalty
        direction = "short" if ratio < 1.0 else "long"
        issues.append(
            f"[DURATION_DRIFT -{dur_penalty}] Script is too {direction}: {word_count} words (~{est_duration_s:.1f}s) "
            f"vs target {target_words} words ({target_sec:.0f}s at {wpm} WPM)."
        )
    else:
        strengths.append(
            f"Spot-on pacing: {word_count} words (~{est_duration_s:.1f}s vs {target_sec:.0f}s target at {wpm} WPM)."
        )

    # Recommended visual beat gap: 1.2s hook, 2.2s-3.0s body
    hook_beat_s = 1.2
    if target_sec <= 75.0:
        body_beat_s = 2.2
    elif target_sec <= 240.0:
        body_beat_s = 2.6
    else:
        body_beat_s = 3.0
    climax_beat_s = 1.5

    hook_span = min(est_duration_s or target_sec, max(3.0, target_sec * 0.12))
    body_span = max(0.0, (est_duration_s or target_sec) - hook_span)
    recommended_beats = max(4, int(math.ceil(hook_span / hook_beat_s) + math.ceil(body_span / body_beat_s)))
    beat_gap = {
        "hook_s": hook_beat_s,
        "body_s": body_beat_s,
        "climax_s": climax_beat_s,
        "recommended_beats": recommended_beats,
    }
    checks["duration_calibration"] = {
        "word_count": word_count,
        "target_words": target_words,
        "ratio": round(ratio, 2),
        "est_duration_s": est_duration_s,
        "wpm": wpm,
        "beat_gap": beat_gap,
        "penalty": -dur_penalty,
    }

    # ------------------------------------------------------------------
    # 5. Sensory & Financial Action Richness
    # ------------------------------------------------------------------
    sensory_counts: Dict[str, int] = {}
    for cat, pat in _SENSORY_CATEGORIES.items():
        sensory_counts[cat] = len(pat.findall(full_text))
    total_sensory = sum(sensory_counts.values())
    sensory_per_100 = (total_sensory / float(max(1, word_count))) * 100.0
    categories_hit = sum(1 for v in sensory_counts.values() if v > 0)

    currencies = sorted({m.strip() for m in _CURRENCY_ENTITY_RE.findall(full_text) if m.strip()})
    percentages = sorted({m.strip() for m in _PERCENT_ENTITY_RE.findall(full_text) if m.strip()})
    years = sorted({m.strip() for m in _YEAR_ENTITY_RE.findall(full_text) if m.strip()})
    multipliers = sorted({m.strip() for m in _MULTIPLIER_ENTITY_RE.findall(full_text) if m.strip()})
    time_spans = sorted({m.strip() for m in _TIMESPAN_ENTITY_RE.findall(full_text) if m.strip()})

    metrics_found = {
        "currencies": currencies,
        "percentages": percentages,
        "years": years,
        "multipliers": multipliers,
        "time_spans": time_spans,
        "sensory_counts": sensory_counts,
        "total_sensory_hits": total_sensory,
        "sensory_per_100_words": round(sensory_per_100, 1),
    }

    sensory_penalty = 0
    if sensory_per_100 < 3.0 or categories_hit <= 1:
        sensory_penalty = 14
        score -= sensory_penalty
        issues.append(
            f"[LOW_VISUAL_DENSITY -{sensory_penalty}] Only {total_sensory} visual/metric/SFX triggers "
            f"({sensory_per_100:.1f}/100 words, {categories_hit}/5 categories). Add concrete numbers, "
            "comparisons, clocks, or financial props so scenes visualize rather than lecture."
        )
    elif sensory_per_100 < 6.0 or categories_hit < 3:
        sensory_penalty = 6
        score -= sensory_penalty
        issues.append(
            f"[MODERATE_VISUAL_DENSITY -{sensory_penalty}] {total_sensory} visual/metric triggers across "
            f"{categories_hit}/5 categories — enrich with comparisons or time anchors."
        )
    else:
        strengths.append(
            f"High visual richness: {total_sensory} concrete triggers across {categories_hit}/5 categories "
            f"({len(currencies)} currencies, {len(percentages)} %, {len(years)} years)."
        )

    checks["sensory_richness"] = {
        "total_hits": total_sensory,
        "per_100_words": round(sensory_per_100, 1),
        "categories_hit": categories_hit,
        "counts": sensory_counts,
        "penalty": -sensory_penalty,
    }

    # ------------------------------------------------------------------
    # 6. 7-Act Psychological Mapping (ACT_MAP)
    # ------------------------------------------------------------------
    acts: List[Dict[str, Any]] = []
    cum_words = 0
    total_w = max(1, word_count)
    acts_covered = set()

    for ln, wc in zip(lines, line_word_counts):
        start_pct = cum_words / float(total_w)
        end_pct = (cum_words + wc) / float(total_w)
        mid_pct = (start_pct + end_pct) * 0.5
        act_info = _act_for_progress(mid_pct)
        acts_covered.add(act_info["act"])

        t0 = round((cum_words / float(wpm)) * 60.0, 2)
        t1 = round(((cum_words + wc) / float(wpm)) * 60.0, 2)
        gap_s = hook_beat_s if act_info["act"] == 0 else (climax_beat_s if act_info["act"] in (4, 5) else body_beat_s)

        acts.append({
            "line": ln["id"],
            "act": act_info["act"],
            "act_key": act_info["key"],
            "act_name": act_info["name"],
            "range_pct": f"{int(act_info['start_pct'] * 100)}-{int(act_info['end_pct'] * 100)}%",
            "progress_pct": round(mid_pct * 100.0, 1),
            "energy": act_info["energy"],
            "word_count": wc,
            "est_start_s": t0,
            "est_end_s": t1,
            "beat_gap_s": gap_s,
            "text_preview": ln["text"][:80],
        })
        cum_words += wc

    act_penalty = 0
    if len(lines) < 5 and target_sec >= 40.0:
        act_penalty = 8
        score -= act_penalty
        issues.append(
            f"[THIN_STRUCTURE -{act_penalty}] Only {len(lines)} script lines for a {int(round(target_sec))}s video; "
            "break into >= 8-14 crisp narrative beats to span the 7-Act arc cleanly."
        )
    elif len(acts_covered) >= 5:
        strengths.append(f"Full 7-Act psychological progression mapped across {len(lines)} lines ({len(acts_covered)}/7 acts populated).")

    checks["seven_act_arc"] = {
        "lines_mapped": len(acts),
        "acts_populated": sorted(acts_covered),
        "penalty": -act_penalty,
    }

    # Final score & verdict
    final_score = max(0, min(100, int(round(score))))
    grade = _grade_for_score(final_score, cliche_failed)
    passed = (not cliche_failed) and (final_score >= 70)

    return {
        "score": final_score,
        "grade": grade,
        "passed": passed,
        "lang": detected_lang,
        "style": style,
        "word_count": word_count,
        "target_words": target_words,
        "target_sec": target_sec,
        "est_duration_s": est_duration_s,
        "wpm": wpm,
        "issues": issues,
        "strengths": strengths,
        "acts": acts,
        "metrics_found": metrics_found,
        "hook_formula": hook_formula,
        "beat_gap": beat_gap,
        "checks": checks,
    }


# ---------------------------------------------------------------------------
# CLI
# ---------------------------------------------------------------------------

def _print_report(res: Dict[str, Any]) -> None:
    status = "PASS" if res["passed"] else "FAIL"
    print("=" * 72)
    print(
        f"SCRIPT AUDIT  |  Score: {res['score']}/100 (Grade {res['grade']})  |  "
        f"Status: {status}  |  Hook: {res['hook_formula']}"
    )
    print(
        f"Lang: {res['lang']} ({res['wpm']} WPM)  |  Words: {res['word_count']}/{res['target_words']}  |  "
        f"Est Duration: {res['est_duration_s']:.1f}s (target {res['target_sec']:.0f}s)"
    )
    bg = res["beat_gap"]
    print(
        f"Beat Cadence  |  Hook: {bg['hook_s']}s  |  Body: {bg['body_s']}s  |  "
        f"Climax: {bg['climax_s']}s  |  Recommended Beats: {bg['recommended_beats']}"
    )
    print("-" * 72)
    if res["strengths"]:
        print("STRENGTHS:")
        for s in res["strengths"]:
            print(f"  + {s}")
    if res["issues"]:
        print("ISSUES:")
        for iss in res["issues"]:
            print(f"  ! {iss}")
    print("-" * 72)
    print("7-ACT PSYCHOLOGICAL MAP:")
    for a in res["acts"]:
        print(
            f"  [{a['line']}] Act {a['act']} {a['act_name']:<18s} ({a['progress_pct']:5.1f}%) "
            f"{a['est_start_s']:5.1f}s-{a['est_end_s']:5.1f}s  {a['text_preview']}"
        )
    print("=" * 72)


def main(argv: Optional[Sequence[str]] = None) -> int:
    ap = argparse.ArgumentParser(description="0-100 Viral Script & Retention Auditor (V4.0)")
    ap.add_argument("script", help="Path to LINES.tsv, VO.tsv, or plain text script file")
    ap.add_argument("--target-sec", type=float, default=60.0, help="Target video duration in seconds (default: 60)")
    ap.add_argument("--lang", default="auto", help="Language: auto | en | hi | hinglish")
    ap.add_argument("--style", default="finance", help="Target studio style (default: finance)")
    ap.add_argument("--json", action="store_true", dest="as_json", help="Print JSON output only")
    ap.add_argument("--strict", action="store_true", help="Exit 1 if audit fails")
    args = ap.parse_args(argv)

    res = audit_script(args.script, target_sec=args.target_sec, lang=args.lang, style=args.style)
    if args.as_json:
        print(json.dumps(res, ensure_ascii=False, indent=2))
    else:
        _print_report(res)
    if args.strict and not res["passed"]:
        return 1
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
