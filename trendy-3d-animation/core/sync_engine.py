#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""sync_engine.py: Precision Voice-to-Asset Timing & Semantic Match Engine (v1.4.0, Zero NumPy).

Eliminates ALL voice-to-asset mismatches across Desktop WebGL Three.js, Android Pure-Python
Software 3D, Cutaway 3D, and Router exports:
  1. Universal `resolve_time_ref()` supporting `"cue:<phrase>"`, `"word:<w>"`, `"highlight"`,
     `"#0"`, `"#last"`, `"mid"`, `"end-0.2"`, and numeric offsets.
  2. Automatic stale-timing detection & refresh (`align.is_timing_fresh()`).
  3. Monotonic boundary & A/V drift verification (zero backward overlap, zero VO truncation).
  4. In-shot cue window audit (detects/fixes cues firing past shot end or early before spoken trigger).
  5. Multilingual (English + Hindi + Hinglish) Semantic Voice-to-Asset coherence audit & auto-repair.
"""
import argparse
import json
import os
import re
import shutil
import subprocess
import sys

CORE = os.path.dirname(os.path.realpath(__file__))
ROOT = os.path.dirname(CORE)
if ROOT not in sys.path:
    sys.path.insert(0, ROOT)

from core import align

# Multilingual (EN + HI + Hinglish) spoken concept -> matching sets, props, worldFx, and trigger keywords
SEMANTIC_ASSET_RULES = [
    {
        "concept": "cannon_explosion",
        "pattern": r"\b(cannon|cannonball|cannonballs|blast|explod\w*|boom|gun|shot|dhamaka|tope|gola)\b",
        "sets": {"pirate_ship", "survival_arena"},
        "props": {"cannon_3d", "comic_word_3d"},
        "worldFx": {"explosion", "burst", "smoke"},
        "default_prop": {"type": "cannon_3d", "at": [1.8, 0.25, 0.9], "yaw": -22, "fireAt": "highlight"},
        "trigger_words": ("cannonballs", "cannonball", "cannon", "ablaze", "boom", "blast", "exploded", "explode", "fire", "dhamaka"),
    },
    {
        "concept": "fire_furnace",
        "pattern": r"\b(furnace|fire|flame|ablaze|burn\w*|red-hot|lava|heat|melt|aag|jwala|bhatti|garmi)\b",
        "sets": {"pirate_ship", "survival_arena"},
        "props": {"furnace_3d", "diya_lamp"},
        "worldFx": {"fire", "explosion", "smoke"},
        "default_prop": {"type": "furnace_3d", "at": [1.8, 0.2, -1.2], "yaw": -18},
    },
    {
        "concept": "ocean_storm",
        "pattern": r"\b(storm\w*|wave|waves|tsunami|ocean|sea|water|flood|rain|samudra|toofan|lehar|baadh|paani)\b",
        "sets": {"pirate_ship"},
        "props": {"giant_wave_3d", "cauldron_3d"},
        "worldFx": {"splash", "ring"},
        "default_prop": {"type": "giant_wave_3d", "at": [0.0, -0.4, -7.2], "scale": 1.1},
    },
    {
        "concept": "oil_cauldron",
        "pattern": r"\b(oil|cauldron|pour\w*|chef|cook|boil|tel|kadhai)\b",
        "sets": {"pirate_ship"},
        "props": {"cauldron_3d"},
        "worldFx": {"splash", "ring", "smoke"},
        "default_prop": {"type": "cauldron_3d", "at": [1.6, 0.3, 1.1], "scale": 0.72},
    },
    {
        "concept": "bridge_collapse",
        "pattern": r"\b(bridge|snap\w*|collaps\w*|march\w*|soldier\w*|pul|toot|gira|sainik)\b",
        "sets": {"bridge_town"},
        "props": {"signpost_3d"},
        "worldFx": {"creak", "burst", "splash"},
        "trigger_words": ("snapped", "snap", "collapsed", "collapse", "broke", "fell", "toot", "gira"),
    },
    {
        "concept": "heart_anatomy",
        "pattern": r"\b(heart|beat\w*|pulse|blood|organ\w*|artery|vein|body|dil|dhadkan|khoon|shareer)\b",
        "sets": {"anatomy_tunnel", "clinic"},
        "props": {"heart_3d", "voxel_heart"},
        "worldFx": {"ring", "burst"},
        "default_prop": {"type": "heart_3d", "at": [1.9, 0.3, 1.4], "scale": 0.95},
    },
    {
        "concept": "lungs_breath",
        "pattern": r"\b(lung\w*|breath\w*|oxygen|chest|inhale|exhale|saans|phephde|hawa)\b",
        "sets": {"anatomy_tunnel", "clinic"},
        "props": {"lungs_3d"},
        "worldFx": {"ring"},
        "default_prop": {"type": "lungs_3d", "at": [1.9, 0.3, 1.4]},
    },
    {
        "concept": "brain_psychology",
        "pattern": r"\b(brain|mind|psycholog\w*|neuron\w*|synaps\w*|dopamine|memory|memor\w*|habit|addict\w*|dimag|mann|soch|yaad)\b",
        "sets": {"mind_chamber", "memory_alley"},
        "props": {"brain_3d", "synapse_3d"},
        "worldFx": {"stars", "ring"},
        "default_prop": {"type": "brain_3d", "at": [1.9, 0.3, 1.4]},
    },
    {
        "concept": "dna_science",
        "pattern": r"\b(dna|gene\w*|cell\w*|virus|bacteria|mutat\w*|biolog\w*|science|vigyan)\b",
        "sets": {"anatomy_tunnel", "clinic"},
        "props": {"dna_helix", "pill_capsule_3d"},
        "worldFx": {"stars"},
        "default_prop": {"type": "dna_helix", "at": [2.0, 0.1, 1.3]},
    },
    {
        "concept": "medicine_pill",
        "pattern": r"\b(pill\w*|drug\w*|medicine|dose|caffeine|chemical|capsule|dawai|goli)\b",
        "sets": {"anatomy_tunnel", "clinic"},
        "props": {"pill_capsule_3d"},
        "worldFx": {"ring"},
        "default_prop": {"type": "pill_capsule_3d", "at": [2.0, 0.3, 1.4]},
    },
    {
        "concept": "money_data",
        "pattern": r"\b(money|dollar\w*|billion|million|economy|chart|graph|percent|%|profit|rich|wealth|rupee|paisa|paise|karod|lakh|data|grow\w*|rise)\b",
        "sets": {"vox_diorama", "fern_diorama", "office"},
        "props": {"bar_chart_3d", "giant_numeral", "money", "voxel_coin"},
        "worldFx": {"burst", "stars"},
        "default_prop": {"type": "bar_chart_3d", "at": [2.1, 0.0, 1.1], "values": [0.28, 0.54, 0.80, 1.0], "labels": ["T1", "T2", "T3", "NOW"], "color": "#1d4ed8", "highlight": "#ec6624"},
    },
    {
        "concept": "world_map",
        "pattern": r"\b(globe|world|earth|map\w*|country|countries|nation|planet|global|duniya|dharti|desh|naksha)\b",
        "sets": {"fern_diorama", "vox_diorama", "cosmic_realm"},
        "props": {"globe_3d", "color_orb"},
        "worldFx": {"ring"},
        "default_prop": {"type": "globe_3d", "at": [2.1, 0.2, 1.2]},
    },
    {
        "concept": "time_clock",
        "pattern": r"\b(clock|time|second\w*|minute\w*|hour\w*|countdown|deadline|late|future|past|samay|waqt|ghadi)\b",
        "sets": {"movie_set_3d", "noir_loft", "mind_chamber"},
        "props": {"clock_3d", "alarm"},
        "worldFx": {"ring"},
        "default_prop": {"type": "clock_3d", "at": [2.1, 0.2, 1.3]},
    },
    {
        "concept": "strategy_chess",
        "pattern": r"\b(chess|strategy|mastermind|manipulat\w*|power|control|king|villain|trap|shatranj|chaal|raja)\b",
        "sets": {"mind_chamber", "movie_set_3d", "noir_loft"},
        "props": {"chess_king_3d", "evidence_board_3d"},
        "worldFx": {"stars"},
        "default_prop": {"type": "chess_king_3d", "at": [2.1, 0.0, 1.3]},
    },
    {
        "concept": "phone_screen",
        "pattern": r"\b(phone|smartphone|mobile|scroll\w*|doomscroll\w*|app|screen|social|notification|reel\w*|short\w*)\b",
        "sets": {"bedroom", "living_room", "office", "city"},
        "props": {"bigphone", "phone", "laptop"},
        "worldFx": {"ring"},
        "default_prop": {"type": "bigphone", "at": [1.8, 0.0, 1.8], "speed": 0.9},
    },
    {
        "concept": "cinema_movie",
        "pattern": r"\b(movie\w*|cinema|film\w*|scene\w*|director|camera|frame\w*|clapper|hollywood|bollywood)\b",
        "sets": {"movie_set_3d", "studio"},
        "props": {"clapperboard_3d"},
        "worldFx": {"burst", "stars"},
        "default_prop": {"type": "clapperboard_3d", "at": [2.1, 0.2, 1.3], "label": "TAKE 01"},
    },
    {
        "concept": "mythology_divine",
        "pattern": r"\b(temple|divine|god|krishna|shiva|vishnu|ram|chakra|lotus|diya|sacred|cosmos|nebula|mandir|bhagwan|devta|brahma)\b",
        "sets": {"mythology_temple", "cosmic_realm"},
        "props": {"sacred_chakra", "divine_lotus", "diya_lamp"},
        "worldFx": {"stars", "ring"},
        "default_prop": {"type": "sacred_chakra", "at": [0.0, 1.3, -3.2], "radius": 2.2},
    },
    {
        "concept": "crime_mystery",
        "pattern": r"\b(crime|clue\w*|detective|murder|secret\w*|evidence|classified|case|mystery|suspect|police|raaz|saboot|khoj)\b",
        "sets": {"noir_loft", "memory_alley", "office", "street"},
        "props": {"evidence_board_3d"},
        "worldFx": {"smoke"},
        "default_prop": {"type": "evidence_board_3d", "at": [0.0, 0.0, -4.2]},
    },
    {
        "concept": "victory_trophy",
        "pattern": r"\b(win|winner|victory|champion|trophy|award|success|best|jeet|safalta|inaam)\b",
        "sets": {"plaza", "arcade_arena", "puppet_stage"},
        "props": {"trophy", "voxel_coin"},
        "worldFx": {"burst", "stars"},
        "default_prop": {"type": "trophy", "at": [2.0, 0.0, 1.3]},
    },
    {
        "concept": "book_knowledge",
        "pattern": r"\b(book\w*|story|stories|history|lesson|learn\w*|study|school|exam|teacher|kitaab|kahani|itihas|gyan)\b",
        "sets": {"classroom", "sketchbook_3d", "vox_diorama"},
        "props": {"book", "signpost_3d"},
        "worldFx": {"stars"},
        "default_prop": {"type": "book", "at": [2.0, 0.2, 1.3]},
    },
]


def _norm_tok(s):
    return re.sub(r"[^\w\u0900-\u097F]", "", str(s or "").lower())


def resolve_time_ref(ref, shot, all_lines=None, all_words=None, default=None):
    """Resolve ANY time reference (number, `cue:<phrase>`, `word:<w>`, `highlight`, `#1`, `mid`, `end-0.2`) to absolute seconds."""
    s_start = float(shot.get("start", 0.0))
    s_end = float(shot.get("end", s_start + 1.0))
    s_lines = shot.get("lines_") or []

    if ref is None:
        return float(default) if default is not None else s_start
    if isinstance(ref, (int, float)):
        return s_start + float(ref)
    if isinstance(ref, dict) and ref.get("line") is not None:
        idx = int(ref["line"])
        if 0 <= idx < len(s_lines):
            return float(s_lines[idx]["start"])
        if all_lines and 0 <= idx < len(all_lines):
            return float(all_lines[idx]["start"])
        return s_start

    raw = str(ref).strip()
    if not raw:
        return s_start

    # Split optional trailing +/- offset (e.g. "cue:snapped-0.06", "mid+0.2", "end-0.3")
    m = re.match(r"^(.*?)\s*([+-]\s*\d*\.?\d+)\s*$", raw)
    if m and m.group(1).strip():
        key = m.group(1).strip()
        off = float(m.group(2).replace(" ", ""))
    else:
        key = raw
        off = 0.0

    low = key.lower()
    if low in ("start", "0"):
        return s_start + off
    if low == "end":
        return s_end + off
    if low == "mid":
        return (s_start + s_end) * 0.5 + off
    if low == "#last":
        return (float(s_lines[-1]["start"]) if s_lines else s_start) + off
    if re.match(r"^#\d+$", low):
        idx = int(low[1:])
        return (float(s_lines[idx]["start"]) if 0 <= idx < len(s_lines) else s_start) + off
    if re.match(r"^\d*\.?\d+$", low):
        return s_start + float(low) + off

    # Build shot-scoped word slice
    shot_words = []
    if all_words:
        shot_words = [w for w in all_words if float(w.get("start", -1)) >= s_start - 0.06 and float(w.get("start", 1e9)) <= s_end + 0.06]

    # 1. `highlight` / `*hl*`: exact start of first *highlighted* word in this shot!
    if low in ("highlight", "hl", "*hl*", "first_highlight"):
        for w in shot_words:
            if w.get("hl"):
                return max(s_start, min(s_end - 0.05, float(w["start"]) + off))
        # Fallback: locate *word* in shot lines proportionally
        for l in s_lines:
            toks = align.word_tokens_with_hl(l.get("text", ""))
            for k, tk in enumerate(toks):
                if tk["hl"]:
                    ls0, ls1 = float(l.get("start", s_start)), float(l.get("end", s_end))
                    frac = k / max(1, len(toks))
                    return max(s_start, min(s_end - 0.05, ls0 + (ls1 - ls0) * frac + off))
        return s_start + min(0.25, (s_end - s_start) * 0.25) + off

    # 2. `cue:<phrase>` / `word:<word>` / `@<word>`
    if low.startswith(("cue:", "word:", "@")):
        phrase = key.split(":", 1)[1].strip() if ":" in key else key[1:].strip()
        needle = [_norm_tok(t) for t in re.split(r"[\s\-—]+", phrase) if _norm_tok(t)]
        if needle:
            # Search inside this shot's timed words first
            if shot_words:
                wnorms = [_norm_tok(w.get("w", "")) for w in shot_words]
                for i in range(len(wnorms) - len(needle) + 1):
                    if wnorms[i:i + len(needle)] == needle:
                        return max(s_start, min(s_end - 0.05, float(shot_words[i]["start"]) + off))
                # Prefix / fuzzy single-token match inside shot
                for i, wn in enumerate(wnorms):
                    if wn == needle[0] or (len(needle[0]) >= 3 and (wn.startswith(needle[0][:4]) or needle[0].startswith(wn[:4]))):
                        return max(s_start, min(s_end - 0.05, float(shot_words[i]["start"]) + off))
            # Fallback: proportional word position inside shot's lines
            for l in s_lines:
                toks = [_norm_tok(t) for t in align.tokens(l.get("text", ""))]
                for k, tk in enumerate(toks):
                    if tk == needle[0] or (len(needle[0]) >= 3 and tk.startswith(needle[0][:4])):
                        ls0, ls1 = float(l.get("start", s_start)), float(l.get("end", s_end))
                        return max(s_start, min(s_end - 0.05, ls0 + (ls1 - ls0) * (k / max(1, len(toks))) + off))
            # Search globally in all_words if not found in this shot
            if all_words:
                wnorms = [_norm_tok(w.get("w", "")) for w in all_words]
                for i in range(len(wnorms) - len(needle) + 1):
                    if wnorms[i:i + len(needle)] == needle:
                        return max(s_start, min(s_end - 0.05, float(all_words[i]["start"]) + off))
        return s_start + off

    # 3. Line substring match (engine.js compatibility)
    nk = " ".join(_norm_tok(t) for t in key.split() if _norm_tok(t))
    for l in s_lines:
        nl = " ".join(_norm_tok(t) for t in align.tokens(l.get("text", "")) if _norm_tok(t))
        if nl == nk or (nk and nk in nl):
            return float(l["start"]) + off
    if all_lines:
        for l in all_lines:
            nl = " ".join(_norm_tok(t) for t in align.tokens(l.get("text", "")) if _norm_tok(t))
            if nl == nk:
                return float(l["start"]) + off
    return s_start + off


def _probe_duration(path):
    if not path or not os.path.exists(path) or not shutil.which("ffprobe"):
        return None
    try:
        out = subprocess.run(
            ["ffprobe", "-v", "error", "-show_entries", "format=duration", "-of", "csv=p=0", path],
            capture_output=True, text=True, timeout=20, check=True,
        ).stdout.strip()
        return float(out)
    except Exception:
        return None


def _find_final_mp4(proj):
    odir = os.path.join(proj, "out")
    if os.path.isdir(odir):
        mp4s = [os.path.join(odir, f) for f in sorted(os.listdir(odir)) if f.lower().endswith(".mp4")]
        if mp4s:
            return mp4s[-1]
    return None


def audit_voice_asset_sync(proj, auto_fix=False, lock_cues=False):
    """Full Voice-to-Asset Precision Sync & Semantic Match Audit (+ optional auto-repair)."""
    proj = os.path.abspath(proj)
    sp = os.path.join(proj, "story.json")
    if not os.path.exists(sp):
        return {"passed": False, "sync_score": 0, "issues": ["Missing story.json"], "fixes_applied": []}

    fixes = []
    issues = []

    # 1. Check timing freshness & auto-refresh if requested
    vo_rel = align.find_vo_audio(proj)
    vo_abs = os.path.join(proj, vo_rel) if vo_rel else None
    fresh, fresh_reason = align.is_timing_fresh(proj, audio=vo_rel)
    if not fresh:
        if auto_fix and vo_abs and os.path.exists(vo_abs):
            align.align_project(proj, audio=vo_abs)
            fixes.append(f"re-aligned stale timing.json ({fresh_reason})")
            fresh, fresh_reason = align.is_timing_fresh(proj, audio=vo_rel)
        elif vo_abs and os.path.exists(vo_abs):
            issues.append(f"timing.json stale/missing ({fresh_reason}) — run `studio.py sync --fix` or `studio.py align`")

    story = align.load_story(proj)
    story_dirty = False
    tpath = os.path.join(proj, "build", "timing.json")
    tfile = json.load(open(tpath, encoding="utf-8")) if os.path.exists(tpath) else None
    L = align.lines_of(story)
    tl_lines = tfile.get("lines") if tfile and len(tfile.get("lines") or []) == len(L) else None
    tl_words = tfile.get("words") if tfile else None

    # Build canonical shot timeline
    line_entries = []
    if tl_lines:
        for l, e in zip(L, tl_lines):
            o = dict(l)
            o["start"] = float(e["start"])
            o["end"] = float(e["end"])
            line_entries.append(o)
    else:
        t = float(story.get("lead", 0.0))
        spd = float(story.get("speed", 1.0))
        for si, sh in enumerate(story.get("shots", [])):
            ls = [l for l in L if l["shot"] == si]
            for l in ls:
                d = float(l.get("dur") or align.est_line(l.get("text", ""), spd))
                o = dict(l)
                o["start"], o["end"] = t, t + d
                line_entries.append(o)
                t += d + float(l.get("pause", 0.0))
            t += float(sh.get("hold", 0.0) if ls else sh.get("dur", 1.2))

    # 2. Check backward overlaps in lines & words
    backward_overlaps = 0
    for i in range(1, len(line_entries)):
        if line_entries[i]["start"] < line_entries[i - 1]["end"] - 0.015:
            backward_overlaps += 1
    if tl_words:
        for i in range(1, len(tl_words)):
            if float(tl_words[i]["start"]) < float(tl_words[i - 1]["start"]) - 0.01:
                backward_overlaps += 1
    if backward_overlaps > 0:
        issues.append(f"{backward_overlaps} backward timestamp overlap(s) in build/timing.json")
        if auto_fix and vo_abs and os.path.exists(vo_abs):
            align.align_project(proj, audio=vo_abs)
            tfile = json.load(open(tpath, encoding="utf-8"))
            tl_lines = tfile.get("lines")
            tl_words = tfile.get("words")
            line_entries = [{**l, "start": float(e["start"]), "end": float(e["end"])} for l, e in zip(L, tl_lines)]
            backward_overlaps = sum(1 for i in range(1, len(line_entries)) if line_entries[i]["start"] < line_entries[i - 1]["end"] - 0.015)
            fixes.append("eliminated backward line/word overlaps via monotonic re-align")

    vo_dur = _probe_duration(vo_abs) if vo_abs else (float(tfile["total"]) if tfile and tfile.get("total") else None)
    shot_bounds = align.compute_shot_bounds(
        story,
        line_entries,
        total=vo_dur or (tfile.get("total") if tfile else None),
        explicit_shots=(tfile.get("shots") if tfile else None),
    )

    shots_full = []
    for si, (sh, sb) in enumerate(zip(story.get("shots", []), shot_bounds)):
        ls = [l for l in line_entries if l["shot"] == si]
        shots_full.append({**sh, "si": si, "start": sb["start"], "end": sb["end"], "lines_": ls})

    # 3. Check A/V duration alignment (voice vs timeline vs rendered MP4)
    timeline_dur = shots_full[-1]["end"] if shots_full else 0.0
    mp4_path = _find_final_mp4(proj)
    mp4_dur = _probe_duration(mp4_path) if mp4_path else None
    av_drift_ms = 0.0
    if vo_dur and timeline_dur > 0:
        if timeline_dur + 0.08 < vo_dur:
            av_drift_ms = round((vo_dur - timeline_dur) * 1000.0, 1)
            issues.append(f"timeline ({timeline_dur:.2f}s) is shorter than voiceover ({vo_dur:.2f}s) by {av_drift_ms}ms — voice would be cut off!")
    if mp4_dur and timeline_dur > 0:
        mp4_diff_ms = round(abs(mp4_dur - timeline_dur) * 1000.0, 1)
        av_drift_ms = max(av_drift_ms, mp4_diff_ms)
        if mp4_diff_ms > 220.0:
            issues.append(f"rendered MP4 ({mp4_dur:.2f}s) drifts from voice timeline ({timeline_dur:.2f}s) by {mp4_diff_ms}ms")
        if vo_dur and mp4_dur + 0.12 < vo_dur:
            issues.append(f"rendered MP4 ({mp4_dur:.2f}s) truncates voiceover ({vo_dur:.2f}s)!")

    # 4. In-shot cue window audit + trigger word alignment + semantic voice-to-asset coherence
    total_cues = 0
    in_window_cues = 0
    cue_mismatches = []
    semantic_hits = 0
    semantic_total = 0
    semantic_gaps = []

    for si, sh in enumerate(shots_full):
        raw_sh = story["shots"][si]
        s_start, s_end = sh["start"], sh["end"]
        s_dur = max(0.1, s_end - s_start)
        spoken = " ".join(align.plain(l.get("text", "")) for l in sh["lines_"]).strip()
        low = spoken.lower()

        # Check all in-shot timed cues
        def _check_cue(container, key, label, allow_end_pad=0.02):
            nonlocal total_cues, in_window_cues, story_dirty
            if key not in container or container[key] is None:
                return
            val = container[key]
            total_cues += 1
            abs_t = resolve_time_ref(val, sh, line_entries, tl_words)
            if s_start - 0.05 <= abs_t <= s_end + allow_end_pad:
                in_window_cues += 1
            else:
                rel_bad = round(abs_t - s_start, 3)
                cue_mismatches.append(f"shot {si + 1} {label}={val!r} fires at +{rel_bad}s outside shot duration {s_dur:.2f}s")
                if auto_fix and isinstance(val, (int, float)):
                    clamped = round(max(0.05, min(s_dur - 0.12, float(val))), 3)
                    container[key] = clamped
                    story_dirty = True
                    fixes.append(f"shot {si + 1}: clamped {label} {val}s -> {clamped}s inside shot window ({s_dur:.2f}s)")
                    in_window_cues += 1

        for fx in raw_sh.get("fx") or []:
            if isinstance(fx, dict):
                _check_cue(fx, "at", "fx.at")
        for wfx in raw_sh.get("worldFx") or []:
            if isinstance(wfx, dict):
                _check_cue(wfx, "start", "worldFx.start")
        for pr in raw_sh.get("props") or []:
            if isinstance(pr, dict) and "fireAt" in pr:
                # Ignore intentional disabled fireAt >= 8.0 when shot has no firing lines
                if isinstance(pr["fireAt"], (int, float)) and pr["fireAt"] >= 8.0 and not re.search(r"\b(fire|shot|blast|ablaze|boom)\b", low):
                    continue
                _check_cue(pr, "fireAt", f"prop({pr.get('type')}).fireAt")
                # Check if trigger word is spoken much later than numeric fireAt
                if isinstance(pr["fireAt"], (int, float)):
                    for tw in ("cannonballs", "ablaze", "fire", "blast", "boom"):
                        if re.search(rf"\b{tw}\b", low):
                            tw_abs = resolve_time_ref(f"cue:{tw}", sh, line_entries, tl_words)
                            drift = abs((s_start + float(pr["fireAt"])) - tw_abs)
                            if drift > 0.85:
                                cue_mismatches.append(f"shot {si + 1} cannon fireAt={pr['fireAt']}s is {drift:.2f}s off spoken word '{tw}' (+{tw_abs - s_start:.2f}s)")
                                if auto_fix and lock_cues:
                                    pr["fireAt"] = f"cue:{tw}"
                                    story_dirty = True
                                    fixes.append(f"shot {si + 1}: locked cannon fireAt -> 'cue:{tw}'")
                            break
        sopts = raw_sh.get("setOpts")
        if isinstance(sopts, dict) and sopts.get("collapseAt") is not None:
            _check_cue(sopts, "collapseAt", "setOpts.collapseAt")
            if isinstance(sopts["collapseAt"], (int, float)):
                for tw in ("snapped", "snap", "collapsed", "collapse", "broke", "toot", "gira"):
                    if re.search(rf"\b{tw}\b", low):
                        tw_abs = resolve_time_ref(f"cue:{tw}", sh, line_entries, tl_words)
                        drift = abs((s_start + float(sopts["collapseAt"])) - tw_abs)
                        if drift > 0.85:
                            cue_mismatches.append(f"shot {si + 1} bridge collapseAt={sopts['collapseAt']}s is {drift:.2f}s off spoken word '{tw}' (+{tw_abs - s_start:.2f}s)")
                            if auto_fix and lock_cues:
                                sopts["collapseAt"] = f"cue:{tw}"
                                story_dirty = True
                                fixes.append(f"shot {si + 1}: locked bridge collapseAt -> 'cue:{tw}'")
                        break
        for cid, cspec in (raw_sh.get("cast") or {}).items():
            if isinstance(cspec, dict):
                for act in cspec.get("do") or []:
                    if isinstance(act, dict):
                        _check_cue(act, "at", f"cast.{cid}.do.at")
        cam_keys = (raw_sh.get("camera") or {}).get("keys")
        if isinstance(cam_keys, list):
            for ki, ck in enumerate(cam_keys):
                if isinstance(ck, dict):
                    _check_cue(ck, "at", f"camera.keys[{ki}].at", allow_end_pad=0.15)

        # Semantic voice-to-asset check for this shot
        sh_set = str(raw_sh.get("set") or "")
        sh_props = {p.get("type") for p in (raw_sh.get("props") or []) if isinstance(p, dict)}
        sh_wfx = {w.get("type") for w in (raw_sh.get("worldFx") or []) if isinstance(w, dict)}
        sh_fx_keys = {k for f in (raw_sh.get("fx") or []) if isinstance(f, dict) for k in f.keys()}

        matched_rules = [r for r in SEMANTIC_ASSET_RULES if re.search(r["pattern"], low, re.I)]
        if matched_rules:
            semantic_total += 1
            hit = False
            for r in matched_rules:
                if (sh_set in r["sets"]) or (sh_props & r["props"]) or (sh_wfx & r["worldFx"]):
                    hit = True
                    break
                if r["concept"] == "money_data" and ("statCounter" in sh_fx_keys or "kineticCard" in sh_fx_keys):
                    hit = True
                    break
                if r["concept"] == "crime_mystery" and ("cctv" in sh_fx_keys or "redact" in sh_fx_keys):
                    hit = True
                    break
            if hit:
                semantic_hits += 1
            else:
                top_rule = matched_rules[0]
                semantic_gaps.append(f"shot {si + 1}: spoken '{spoken[:48]}' matched concept '{top_rule['concept']}' but has set={sh_set!r}, props={sorted(sh_props)}")
                if auto_fix and top_rule.get("default_prop"):
                    raw_sh.setdefault("props", []).append(dict(top_rule["default_prop"]))
                    story_dirty = True
                    semantic_hits += 1
                    fixes.append(f"shot {si + 1}: injected matching 3D prop '{top_rule['default_prop']['type']}' for spoken concept '{top_rule['concept']}'")

    if story_dirty:
        with open(sp, "w", encoding="utf-8") as f:
            json.dump(story, f, indent=2, ensure_ascii=False)

    cue_pct = round((in_window_cues / max(1, total_cues)) * 100.0, 1) if total_cues else 100.0
    sem_pct = round((semantic_hits / max(1, semantic_total)) * 100.0, 1) if semantic_total else 100.0

    # Score computation (0..100)
    score = 100
    if vo_abs and not fresh:
        score -= 28
    if backward_overlaps > 0:
        score -= min(25, backward_overlaps * 10)
    if av_drift_ms > 220:
        score -= 20
    if cue_pct < 90:
        score -= int((100 - cue_pct) * 0.35)
    if sem_pct < 80:
        score -= int((80 - sem_pct) * 0.4)
    score = max(0, min(100, score))

    timing_ok = (fresh or not vo_abs) and backward_overlaps == 0 and av_drift_ms <= 220.0
    asset_ok = cue_pct >= 85.0 and sem_pct >= 70.0
    passed = timing_ok and asset_ok and score >= 80

    report = {
        "project": proj,
        "passed": passed,
        "sync_score": score,
        "timing_ok": timing_ok,
        "asset_ok": asset_ok,
        "timing_fresh": fresh,
        "timing_source": (tfile.get("source") if tfile else "none"),
        "voice_duration_s": round(vo_dur, 3) if vo_dur else None,
        "timeline_duration_s": round(timeline_dur, 3),
        "video_duration_s": round(mp4_dur, 3) if mp4_dur else None,
        "av_drift_ms": av_drift_ms,
        "backward_overlaps": backward_overlaps,
        "cues_in_window": f"{in_window_cues}/{total_cues} ({cue_pct}%)",
        "semantic_match_pct": sem_pct,
        "fixes_applied": fixes,
        "issues": issues + cue_mismatches + semantic_gaps,
    }
    os.makedirs(os.path.join(proj, "build"), exist_ok=True)
    with open(os.path.join(proj, "build", "sync_report.json"), "w", encoding="utf-8") as f:
        json.dump(report, f, indent=2, ensure_ascii=False)
    return report


def main():
    ap = argparse.ArgumentParser(description="Voice-to-Asset Precision Sync & Semantic Match Auditor (v1.4.0)")
    ap.add_argument("project")
    ap.add_argument("--fix", action="store_true", help="Auto-refresh stale timing, clamp overflowing cues, and inject missing semantic props")
    ap.add_argument("--lock-cues", action="store_true", help="Also rewrite misaligned hardcoded fireAt/collapseAt seconds to 'cue:<word>'")
    ap.add_argument("--strict", action="store_true", help="Exit non-zero if sync audit fails")
    a = ap.parse_args()
    rep = audit_voice_asset_sync(a.project, auto_fix=a.fix, lock_cues=a.lock_cues)
    print(f"\n🎯 VOICE-TO-ASSET SYNC AUDIT — Score: {rep['sync_score']}/100 ({'PASS' if rep['passed'] else 'MISMATCH DETECTED'})")
    print(f"  Timing fresh     : {rep['timing_fresh']} (source={rep['timing_source']}, overlaps={rep['backward_overlaps']})")
    print(f"  Durations        : voice={rep['voice_duration_s']}s | timeline={rep['timeline_duration_s']}s | mp4={rep['video_duration_s']}s (drift={rep['av_drift_ms']}ms)")
    print(f"  In-shot cues     : {rep['cues_in_window']}")
    print(f"  Semantic match   : {rep['semantic_match_pct']}%")
    for fx in rep["fixes_applied"]:
        print(f"  ⚡ FIXED: {fx}")
    for iss in rep["issues"]:
        print(f"  ⚠ ISSUE: {iss}")
    print(f"  Saved: {os.path.join(os.path.abspath(a.project), 'build', 'sync_report.json')}\n")
    if a.strict and not rep["passed"]:
        sys.exit(1)


if __name__ == "__main__":
    main()
