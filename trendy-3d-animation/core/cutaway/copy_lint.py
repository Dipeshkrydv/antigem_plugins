"""Narration, Caption & Publish Copy Linter (Zero Dependencies).

Ported from digitalsamba/agent-video-toolkit `copy_lint.py`.
Catches stock AI phrasing, marketing clichés, em-dashes, and brand vocabulary
violations in scripts, `film.json` captions, titles, and descriptions BEFORE render.
"""

from __future__ import annotations
import json
import os
import re
from typing import Any, Dict, List, Optional, Tuple

COPY_RULES: List[Tuple[re.Pattern, str]] = [
    (re.compile(r"—|\s–\s|\s--\s"), "em-dash/double-dash; use a comma, full stop, or new sentence"),
    (re.compile(r"\bit'?s worth noting\b|\bit is (worth|important) (noting|to note)\b", re.I),
     "filler phrase ('it's worth noting'); state the point directly"),
    (re.compile(
        r"\bin today'?s (fast-paced |busy |modern )?(world|age|landscape)\b|\bmoving forward\b"
        r"|\bfirst and foremost\b|\blast but not least\b|\bwithout further ado\b|\ball in all\b"
        r"|\bin conclusion\b|\bshed light on\b|\bpave the way\b|\bat the forefront\b|\bdeep[- ]dive\b"
        r"|\bdelve\b|\btapestry\b|\bembark on a journey\b|\bunlock (your|the) (full )?potential\b"
        r"|\bgame[- ]changer\b|\bnavigat(e|ing) the (complexities|world|landscape)\b"
        r"|\bseamless(ly)?\b|\bresonate(s)? with\b|\btestament to\b",
        re.I,
    ), "stock AI phrasing; write plain spoken language"),
    (re.compile(
        r"\b(unleash|supercharge|elevate[sd]?|empower(s|ing)?|revolutioni[sz]e[sd]?|game[- ]changing"
        r"|cutting[- ]edge|next[- ]gen(eration)?|world[- ]class|best[- ]in[- ]class|all[- ]in[- ]one"
        r"|effortless(ly)?|blazing(ly)?[- ]fast|lightning[- ]fast|reimagin(e|ed|ing)|leverag(e|es|ing)"
        r"|synergy|streamline[sd]?|holistic|turbocharge[sd]?|transform the way"
        r"|take your .{1,30} to the next level|say goodbye to|the future of|built for the modern)\b",
        re.I,
    ), "stock marketing cliché; name the concrete physical fact instead"),
]


def load_brand_copy_rules(brand_json_path: Optional[str]) -> List[Tuple[re.Pattern, str]]:
    if not brand_json_path or not os.path.exists(brand_json_path):
        return []
    with open(brand_json_path, "r", encoding="utf-8") as f:
        data = json.load(f)
    rules = []
    for phrase in data.get("avoid_phrases", []):
        rx = re.compile(r"(?<![\w-])" + re.escape(phrase) + r"(?![\w-])", re.I)
        rules.append((rx, f"brand avoid phrase: '{phrase}'"))
    return rules


def lint_text(text: str, extra_rules: Optional[List[Tuple[re.Pattern, str]]] = None) -> List[Dict[str, str]]:
    findings: List[Dict[str, str]] = []
    for rx, why in COPY_RULES + (extra_rules or []):
        for m in rx.finditer(text or ""):
            findings.append({"match": m.group(0).strip(), "reason": why})
    return findings


def lint_blueprint_copy(bp: Dict[str, Any], brand_json_path: Optional[str] = None) -> List[Dict[str, Any]]:
    extra = load_brand_copy_rules(brand_json_path)
    out: List[Dict[str, Any]] = []
    title = bp.get("meta", {}).get("title", "")
    for f in lint_text(title, extra):
        out.append({"source": "meta.title", **f})
    for idx, cp in enumerate(bp.get("captions", [])):
        for f in lint_text(cp.get("text", ""), extra):
            out.append({"source": f"captions[{idx}]", **f})
    for idx, lb in enumerate(bp.get("stat_labels", [])):
        for f in lint_text(lb.get("text", ""), extra):
            out.append({"source": f"stat_labels[{idx}]", **f})
    return out


def lint_file(path: str, brand_json_path: Optional[str] = None) -> List[Dict[str, Any]]:
    if path.lower().endswith(".json"):
        with open(path, "r", encoding="utf-8") as f:
            bp = json.load(f)
        return lint_blueprint_copy(bp, brand_json_path)
    extra = load_brand_copy_rules(brand_json_path)
    out: List[Dict[str, Any]] = []
    with open(path, "r", encoding="utf-8") as f:
        for lineno, line in enumerate(f, 1):
            for hit in lint_text(line, extra):
                out.append({"source": f"{os.path.basename(path)}:{lineno}", **hit})
    return out
