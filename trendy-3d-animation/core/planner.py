#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""planner.py: Semantic 3D Storyboard Director & Pre-Render Shot Linter (v2.0.0 — 13 Styles + Crazy Boom Cameras).

Transforms LINES.tsv or narration scripts into style-coherent, cinema-grade `story.json` timelines with:
  - Full support for ALL 13 Official 3D Styles, 22 3D Sets, 6 Character Rigs, 35 Presets, 49 Props
  - Crazy BOOM-type 3D camera choreography (never repeating consecutive moves, Act 1/2/3 energy arc)
  - Style-authentic props (sacred_chakra/divine_lotus/diya_lamp, giant_numeral/color_orb/bar_chart_3d,
    glass_card_3d, evidence_board_3d, comic_word_3d, voxel_coin/voxel_heart, dna_helix/brain_3d, signpost_3d)
  - Style-authentic 2D motion overlays (highlighter, cctv, redact, rpg, speedLines, shockwave, vsSplit, etc.)
  - Hard creative-variety enforcement (max 2 rubber stamps >= 4 shots apart)
"""
import argparse
import csv
import json
import os
import re
import sys

CORE = os.path.dirname(os.path.realpath(__file__))
ROOT = os.path.dirname(CORE)
if ROOT not in sys.path:
    sys.path.insert(0, ROOT)

import styles as s3d

VALID_SETS = {
    "plaza", "street", "living_room", "bedroom", "classroom",
    "office", "farm", "clinic", "studio", "city", "court",
    # v2.0 Cinema 3D Worlds (densified zero empty space)
    "stickman_cliff", "vox_diorama", "sticker_mat",
    "puppet_stage", "sketchbook_3d", "noir_loft", "arcade_arena",
    "mythology_temple", "cosmic_realm", "survival_arena",
    # v2.1 Live CodeFrames Painterly Anime Worlds
    "anime_hillside", "anime_meadow", "anime_forest", "anime_sunset",
    "anime_autumn", "anime_twilight",
    # v3.0 Packed Competitor 3D Worlds (Anatomy, Psychology, Documentary Maps, Movie Explain)
    "anatomy_tunnel", "mind_chamber", "fern_diorama", "movie_set_3d",
    # v4.0 Hand-Inked Cel-Shaded 2.5D/3D Story Short Worlds (WorldInkPass)
    "pirate_ship", "bridge_town", "memory_alley",
}
VALID_PRESETS = {
    "kid", "girl", "boy", "dad", "mom", "grandma", "grandpa", "teacher", "mayor",
    "boss", "worker", "chef", "doctor", "dentist", "cop", "farmer", "gamer", "noob",
    "king", "robot", "villain",
    # v2.0 Multi-Style Presets
    "stickman", "stick_hoodie", "stick_explorer",
    "puppet_hero", "puppet_host", "puppet_professor",
    "deity", "sage", "warrior", "devotee",
    "sticker_star", "paper_anchor", "voxel_hero", "detective",
    # v3.0 Smooth Sculpted Competitor Presets (Zero Roblox Blockiness)
    "anatomical", "psych_human", "fern_figure", "cinema_hero", "narrator_3d",
    # v4.0 Hand-Inked 2D Bean-Head Cartoon Story Cast (toon2d rig)
    "toon_chef", "toon_captain", "toon_pirate", "toon_sailor", "toon_soldier",
    "toon_officer", "toon_hoodie", "toon_kid", "toon_doctor", "toon_detective",
    "toon_hooded", "toon_king", "toon_villager", "toon_scientist", "toon_sage",
}
VALID_FACES = {
    "smile", "grin", "happy", "laugh", "smirk", "surprised", "shock", "scared",
    "sad", "cry", "angry", "furious", "sleepy", "asleep", "yawn", "strain",
    "sus", "love", "dead", "wink", "nervous", "blank", "evil", "cool",
    "disgust", "proud", "dizzy", "cringe", "talk",
}

STYLE_DEFAULTS = {
    "toon_short_3d":    {"sets": ["pirate_ship", "bridge_town", "memory_alley"], "preset": "toon_captain", "alt": "toon_pirate", "mood": "toon_day", "cams": ["boom-low-hero", "boom-slam-in", "boom-crane-swoop", "boom-dutch-impact", "boom-dolly-vertigo", "boom-rocket-pullback"], "trans": "cut"},
    "cutaway_3d":       {"sets": ["fern_diorama", "vox_diorama"], "preset": "fern_figure", "alt": "narrator_3d", "mood": "day", "cams": ["boom-parallax-sweep", "boom-crane-swoop", "boom-orbit-360", "boom-low-hero", "boom-rocket-pullback"], "trans": "zoomthrough"},
    "anatomy_3d":       {"sets": ["anatomy_tunnel", "clinic"], "preset": "anatomical", "alt": "doctor", "mood": "studio_dark", "cams": ["boom-portal-push", "boom-orbit-360", "boom-slam-in", "boom-crane-swoop", "boom-dolly-vertigo", "boom-rocket-pullback"], "trans": "zoomthrough"},
    "psychology_3d":    {"sets": ["mind_chamber"], "preset": "psych_human", "alt": "narrator_3d", "mood": "studio_dark", "cams": ["boom-dolly-vertigo", "boom-orbit-360", "boom-portal-push", "boom-crane-swoop", "boom-low-hero", "boom-rocket-pullback"], "trans": "zoomthrough"},
    "documentary_3d":   {"sets": ["fern_diorama", "vox_diorama"], "preset": "fern_figure", "alt": "narrator_3d", "mood": "day", "cams": ["boom-crane-swoop", "boom-parallax-sweep", "boom-orbit-360", "boom-low-hero", "boom-slam-in", "boom-rocket-pullback"], "trans": "zoomthrough"},
    "movie_explain_3d": {"sets": ["movie_set_3d", "noir_loft"], "preset": "cinema_hero", "alt": "detective", "mood": "noir", "cams": ["boom-low-hero", "boom-whip-reveal", "boom-dolly-vertigo", "boom-crane-swoop", "boom-dutch-impact", "boom-rocket-pullback"], "trans": "zoomthrough"},
    "mythology_3d":     {"sets": ["mythology_temple", "cosmic_realm"], "preset": "deity", "alt": "sage", "mood": "divine", "cams": ["boom-god-reveal", "boom-crane-swoop", "boom-orbit-360", "boom-low-hero", "boom-spiral-dive", "boom-rocket-pullback"], "trans": "fade"},
    "anime_3d":         {"sets": ["anime_hillside", "anime_meadow", "anime_sunset", "anime_forest", "anime_autumn", "anime_twilight"], "preset": "stickman", "alt": "stick_hoodie", "mood": "day", "cams": ["boom-parallax-sweep", "boom-crane-swoop", "boom-slam-in", "boom-low-hero", "boom-snap-zoom", "boom-rocket-pullback"], "trans": "fade"},
    "stickman_3d":      {"sets": ["stickman_cliff", "street", "city", "classroom"], "preset": "stickman", "alt": "stick_hoodie", "mood": "day", "cams": ["boom-crane-swoop", "boom-slam-in", "boom-low-hero", "boom-whip-reveal", "boom-orbit-360", "boom-snap-zoom"], "trans": "whip"},
    "puppet_3d":        {"sets": ["puppet_stage"], "preset": "puppet_host", "alt": "puppet_hero", "mood": "day", "cams": ["boom-crane-swoop", "boom-slam-in", "boom-pendulum", "boom-snap-zoom", "boom-orbit-360", "boom-rocket-pullback"], "trans": "whip"},
    "sticker_3d":       {"sets": ["sticker_mat"], "preset": "sticker_star", "alt": "narrator_3d", "mood": "editorial", "cams": ["boom-slam-in", "boom-snap-zoom", "boom-dutch-impact", "boom-whip-reveal", "boom-pendulum", "boom-rocket-pullback"], "trans": "whip"},
    "vox_3d":           {"sets": ["vox_diorama"], "preset": "paper_anchor", "alt": "fern_figure", "mood": "editorial", "cams": ["boom-parallax-sweep", "boom-crane-swoop", "boom-orbit-360", "boom-slam-in", "boom-low-hero", "boom-rocket-pullback"], "trans": "slide-left"},
    "doodle_3d":        {"sets": ["sketchbook_3d"], "preset": "stickman", "alt": "stick_hoodie", "mood": "editorial", "cams": ["boom-crane-swoop", "boom-parallax-sweep", "boom-slam-in", "boom-pendulum", "boom-snap-zoom", "boom-rocket-pullback"], "trans": "slide-left"},
    "noir_3d":          {"sets": ["noir_loft", "movie_set_3d", "street", "office"], "preset": "detective", "alt": "cinema_hero", "mood": "noir", "cams": ["boom-dolly-vertigo", "boom-low-hero", "boom-dutch-impact", "boom-whip-reveal", "boom-orbit-360", "boom-rocket-pullback"], "trans": "zoomthrough"},
    "arcade_3d":        {"sets": ["arcade_arena"], "preset": "voxel_hero", "alt": "gamer", "mood": "neon", "cams": ["boom-parallax-sweep", "boom-slam-in", "boom-spiral-dive", "boom-orbit-360", "boom-snap-zoom", "boom-rocket-pullback"], "trans": "zoomthrough"},
    "survival_3d":      {"sets": ["survival_arena", "street", "city"], "preset": "cinema_hero", "alt": "narrator_3d", "mood": "sunset", "cams": ["boom-dutch-impact", "boom-slam-in", "boom-spiral-dive", "boom-whip-reveal", "boom-dolly-vertigo", "boom-rocket-pullback"], "trans": "whip"},
    "blocky_story":     {"sets": ["city", "plaza", "street", "classroom", "living_room"], "preset": "kid", "alt": "girl", "mood": "day", "cams": ["boom-crane-swoop", "boom-slam-in", "boom-snap-zoom", "boom-whip-reveal", "boom-orbit-360", "boom-rocket-pullback"], "trans": "whip"},
}


def _parse_grade_look(style_spec):
    look = dict(style_spec.get("look") or {})
    grade_str = str(look.get("grade") or "")
    sat, con = 1.12, 1.06
    m_sat = re.search(r"saturation=([0-9.]+)", grade_str)
    m_con = re.search(r"contrast=([0-9.]+)", grade_str)
    if m_sat:
        sat = float(m_sat.group(1))
    if m_con:
        con = float(m_con.group(1))
    return {
        "rig": look.get("rig", "blocky"),
        "saturate": sat,
        "contrast": con,
        "brightness": 1.0,
        "vignette": 0.42 if look.get("vignette") is True else (0.0 if look.get("vignette") is False else float(look.get("vignette", 0.24))),
        "letterbox": float(look.get("letterbox", 0.0) or 0.0),
        "caption_color": look.get("caption_color", "#FFFFFF"),
        "highlight_color": look.get("highlight_color", "#FFE01B"),
        "default_mood": look.get("mood", "day"),
    }


def _extract_stat(text):
    clean = re.sub(r"\*", "", text)
    m = re.search(r"(\$?\d+(?:[.,]\d+)?\s*(?:%|percent|million|billion|thousand|x|sec|seconds|min|minutes|hours|hrs|years|days|k|m|b))", clean, re.I)
    if m:
        val = m.group(1).upper().replace("PERCENT", "%").replace(" %", "%")
        return val[:14]
    return None


def _pick_semantic(text, style_id, idx, total):
    low = re.sub(r"\*", "", text).lower()
    sd = STYLE_DEFAULTS.get(style_id, STYLE_DEFAULTS["blocky_story"])
    chosen_set = sd["sets"][idx % len(sd["sets"])]

    # Genre-authentic semantic set switching only for styles with multi-world sets
    if style_id in ("blocky_story", "stickman_3d", "noir_3d", "clinic_explainer", "survival_3d"):
        if re.search(r"\b(clinic|doctor|hospital|brain|neuron|dna|health|medical)\b", low):
            chosen_set = "clinic"
        elif re.search(r"\b(office|desk|deadline|laptop|boss)\b", low) and style_id != "noir_3d":
            chosen_set = "office"
        elif re.search(r"\b(school|class|teacher|exam|student)\b", low):
            chosen_set = "classroom"
        elif re.search(r"\b(city|tower|traffic|downtown|street|road|car|bus)\b", low):
            chosen_set = "city" if "city" in low or "tower" in low else "street"
    elif style_id == "mythology_3d":
        if re.search(r"\b(cosmos|universe|galaxy|brahm|divine|sky|heaven|chakra|shiva|vishnu|krishna)\b", low) and idx % 2 == 1:
            chosen_set = "cosmic_realm"
        else:
            chosen_set = "mythology_temple"
    elif style_id == "toon_short_3d":
        if re.search(r"\b(pirate|ship|ocean|sea|wave|cannon|sailor|captain|furnace|oil|storm)\b", low):
            chosen_set = "pirate_ship"
        elif re.search(r"\b(bridge|soldier|march|river|town|bolt|collapse|iron)\b", low):
            chosen_set = "bridge_town"
        elif re.search(r"\b(memory|alley|shop|deal|secret|night|pawn|shadow|hooded)\b", low):
            chosen_set = "memory_alley"

    preset = sd["preset"]
    if style_id == "toon_short_3d":
        if chosen_set == "bridge_town":
            preset = "toon_officer" if idx % 2 == 0 else "toon_soldier"
        elif chosen_set == "memory_alley":
            preset = "toon_hooded" if idx % 2 == 0 else "toon_hoodie"
        elif re.search(r"\b(chef|cook|oil|pot|cauldron)\b", low):
            preset = "toon_chef"
        elif re.search(r"\b(sailor|crew|deck|storm)\b", low):
            preset = "toon_sailor"
        else:
            preset = "toon_captain" if idx % 2 == 0 else "toon_pirate"
    elif style_id == "mythology_3d":
        if re.search(r"\b(sage|guru|rishi|wisdom|scripture|ancient)\b", low):
            preset = "sage"
        elif re.search(r"\b(war|battle|arrow|king|arjuna|warrior|fight)\b", low):
            preset = "warrior"
        elif re.search(r"\b(devotee|radha|bhakti|prayer|love)\b", low):
            preset = "devotee"
    elif style_id == "puppet_3d":
        if re.search(r"\b(science|fact|data|study|explain|professor)\b", low):
            preset = "puppet_professor"
        elif idx % 2 == 1:
            preset = "puppet_hero"

    is_compare = bool(re.search(r"\b(vs|versus|while|opposite|contrast|instead|whereas)\b", low))

    mood = sd["mood"]
    if style_id in ("blocky_story", "stickman_3d") and re.search(r"\b(night|dark|midnight|fear|secret|trap)\b", low):
        mood = "night"
    elif style_id in ("blocky_story", "stickman_3d") and (idx == 0 or idx >= total - 2):
        mood = "sunset"

    face, action = "smile", "idle"
    if re.search(r"\b(shock|paradox|weird|strange|reveal|wait|secret|crazy|boom|mind)\b", low):
        face, action = "shock", "point"
    elif re.search(r"\b(stress|pain|hard|heavy|overload|risk|spike|trap|crash|wrong|fail)\b", low):
        face, action = "strain", "shake" if idx % 2 == 0 else "facepalm"
    elif re.search(r"\b(scared|fear|panic|danger|alarm|volcano|lava)\b", low):
        face, action = "scared", "tremble"
    elif re.search(r"\b(why|how|question|think|wonder|truth|clue)\b", low):
        face, action = "sus", "think" if idx % 2 == 0 else "shrug"
    elif re.search(r"\b(win|good|happy|divine|blessing|power|hero|love|peace|glow)\b", low):
        face, action = "grin" if idx % 2 == 0 else "happy", "cheer" if idx % 3 == 0 else "jump"
    elif re.search(r"\b(run|fast|rush|walk|step|move)\b", low):
        face, action = "happy", "run" if "run" in low or "fast" in low else "walk"

    stat = _extract_stat(text)
    props = []
    set_opts = {}
    world_fx = []
    # Voiceover-driven 3D prop orchestration (EN + Hindi + Hinglish across ALL 17 styles — ZERO mismatched props!)
    if style_id == "toon_short_3d":
        if re.search(r"\b(cannon|fire|shot|blast|boom|explod|gun|tope|dhamaka)\b", low):
            props.append({"type": "cannon_3d", "at": [1.8, 0.35, 0.9], "rotY": -0.35, "fireAt": "highlight"})
            world_fx.append({"type": "explosion", "at": [2.2, 1.9, 1.3], "scale": 4.5, "start": "highlight", "dur": 1.1})
        elif re.search(r"\b(furnace|red-hot|hot|heat|melt|lava|flame|aag|bhatti)\b", low):
            props.append({"type": "furnace_3d", "at": [2.0, 0.35, 0.8], "rotY": -0.25})
            world_fx.append({"type": "fire", "at": [2.0, 1.8, 1.0], "scale": 2.2, "start": 0.0, "dur": 3.5, "loop": 2})
        elif re.search(r"\b(oil|cauldron|pour|cook|chef|boil|tel)\b", low):
            props.append({"type": "cauldron_3d", "at": [1.8, 0.35, 1.1], "pour": True})
        elif re.search(r"\b(wave|storm|tsunami|ocean|sea|water|toofan|samudra)\b", low):
            props.append({"type": "giant_wave_3d", "at": [0, -0.4, -7.2], "scale": 1.1})
            world_fx.append({"type": "splash", "at": [0.2, 2.2, -4.5], "scale": 6.5, "start": "highlight", "dur": 1.8})
        elif chosen_set == "bridge_town" and re.search(r"\b(snap|snapped|collaps|broke|break|toot|gira)\b", low):
            set_opts["collapseAt"] = "highlight"
            set_opts["bounce"] = 0.55
            world_fx.append({"type": "burst", "at": [0.0, 2.8, 0.5], "scale": 4.2, "start": "highlight", "dur": 0.7})
        elif chosen_set == "pirate_ship":
            props.append({"type": "cannon_3d", "at": [2.0, 0.35, 0.9], "rotY": -0.3, "fireAt": "highlight"})
    elif style_id == "cutaway_3d":
        if stat or re.search(r"\b(data|chart|grow|rise|percent|money|billion|million|economy|paisa)\b", low):
            props.append({"type": "bar_chart_3d", "at": [2.2, 0, 1.2], "values": [0.25, 0.52, 0.78, 1.0], "labels": ["L1", "L2", "L3", "MAX"], "color": "#1b4965", "highlight": "#d96b38"})
        elif re.search(r"\b(wave|ocean|water|flood|submarine|sea|storm|paani|samudra)\b", low):
            props.append({"type": "giant_wave_3d", "at": [0, -0.4, -7.2], "scale": 1.0})
        elif re.search(r"\b(fire|heat|furnace|lava|bunker|energy|aag)\b", low):
            props.append({"type": "furnace_3d", "at": [2.0, 0.2, 0.9], "rotY": -0.25})
        elif re.search(r"\b(time|clock|second|minute|hour|day|samay)\b", low):
            props.append({"type": "clock_3d", "at": [2.2, 0.2, 1.3]})
        else:
            props.append({"type": "globe_3d", "at": [2.2, 0.2, 1.2]})
    elif style_id == "anatomy_3d":
        if re.search(r"\b(lung|breath|oxygen|air|chest|saans)\b", low):
            props.append({"type": "lungs_3d", "at": [2.2, 0.2, 1.4]})
        elif re.search(r"\b(dna|gene|cell|virus|bacteria|mutate)\b", low):
            props.append({"type": "dna_helix", "at": [2.2, 0, 1.4]})
        elif re.search(r"\b(pill|drug|medicine|dose|caffeine|chemical|dawai)\b", low):
            props.append({"type": "pill_capsule_3d", "at": [2.2, 0.2, 1.5]})
        elif re.search(r"\b(brain|nerve|neuron|signal|pain|dimag)\b", low):
            props.append({"type": "brain_3d", "at": [2.2, 0.2, 1.4]})
        else:
            props.append({"type": "heart_3d", "at": [2.2, 0.2, 1.6]})
    elif style_id == "psychology_3d":
        if re.search(r"\b(chess|strategy|manipulat|power|control|game|play|shatranj)\b", low):
            props.append({"type": "chess_king_3d", "at": [2.4, 0, 1.4]})
        elif re.search(r"\b(time|second|minute|hour|habit|loop|wait|samay)\b", low):
            props.append({"type": "clock_3d", "at": [2.4, 0.2, 1.4]})
        elif re.search(r"\b(dopamine|neuron|synapse|trigger|addict|spark)\b", low) or idx % 2 == 0:
            props.append({"type": "synapse_3d", "at": [0, 1.8, -2.5]})
        else:
            props.append({"type": "brain_3d", "at": [2.3, 0.2, 1.4]})
    elif style_id == "documentary_3d":
        if stat or re.search(r"\b(data|chart|grow|rise|percent|money|billion|million|economy|paisa)\b", low):
            props.append({"type": "bar_chart_3d", "at": [2.3, 0, 1.2], "values": [0.28, 0.54, 0.80, 1.0], "labels": ["T1", "T2", "T3", "NOW"], "color": "#1b4965", "highlight": "#d96b38"})
        else:
            props.append({"type": "globe_3d", "at": [2.4, 0.2, 1.2]})
    elif style_id == "movie_explain_3d":
        if re.search(r"\b(time|countdown|tick|hour|late|past|future|samay)\b", low):
            props.append({"type": "clock_3d", "at": [2.4, 0.2, 1.4]})
        elif re.search(r"\b(plan|mastermind|villain|trap|king|chess|secret|raaz)\b", low):
            props.append({"type": "chess_king_3d", "at": [2.4, 0, 1.4]})
        else:
            props.append({"type": "clapperboard_3d", "at": [2.4, 0.2, 1.5], "label": f"SCENE {idx + 1:02d}"})
    elif style_id == "mythology_3d":
        if idx == 0 or re.search(r"\b(chakra|power|divine|cosmos|light|krishna|vishnu|shiva)\b", low):
            props.append({"type": "sacred_chakra", "at": [0, 1.3, -3.4], "radius": 2.3})
        elif idx % 2 == 0:
            props.append({"type": "divine_lotus", "at": [-2.8, .7, 1.8]})
            props.append({"type": "diya_lamp", "at": [2.8, .7, 2.0]})
    elif style_id == "vox_3d":
        if stat:
            props.append({"type": "giant_numeral", "at": [2.2, 0, -2.5], "text": stat, "color": "#f7c424", "bg": "#181614"})
        elif idx % 2 == 1:
            props.append({"type": "bar_chart_3d", "at": [2.4, 0, -1.8], "values": [0.3, 0.52, 0.78, 1.0], "labels": ["T1", "T2", "T3", "NOW"], "color": "#1d4ed8", "highlight": "#ec6624"})
        else:
            props.append({"type": "color_orb", "at": [-5.2, 0, -5.2], "color": "#ec6624", "radius": 2.6})
    elif style_id == "sticker_3d":
        word = "BOOM!" if idx == 0 else ("CRASH!" if face in ("strain", "scared") else "GOOD!")
        props.append({"type": "comic_word_3d", "at": [2.6, 0, -1.8], "text": stat or word, "bg": "#ffb703" if word != "CRASH!" else "#e63946"})
    elif style_id == "noir_3d" and chosen_set == "noir_loft":
        props.append({"type": "evidence_board_3d", "at": [0, 0, -4.5]})
    elif style_id == "arcade_3d":
        props.append({"type": "voxel_coin" if idx % 2 == 0 else "voxel_heart", "at": [2.6, 0, -1.2]})
    elif style_id in ("stickman_3d", "doodle_3d"):
        if stat:
            props.append({"type": "giant_numeral", "at": [2.4, 0, -2.2], "text": stat, "color": "#f0af0f", "bg": "#181614"})
        elif idx == 0:
            props.append({"type": "signpost_3d", "at": [3.5, 0, -1.8], "left": "MYTH", "right": "TRUTH"})

    # Cross-style universal voice-to-asset fallback: ensure concrete spoken nouns ALWAYS spawn their matching 3D prop!
    existing_types = {p.get("type") for p in props}
    universal_prop_checks = [
        (r"\b(heart|beat\w*|pulse|blood|dil|dhadkan)\b", {"type": "heart_3d", "at": [2.1, 0.2, 1.4]}),
        (r"\b(brain|mind|psycholog\w*|neuron|dopamine|dimag|soch)\b", {"type": "brain_3d", "at": [2.1, 0.2, 1.4]}),
        (r"\b(lung\w*|breath\w*|oxygen|saans)\b", {"type": "lungs_3d", "at": [2.1, 0.2, 1.4]}),
        (r"\b(dna|gene\w*|virus|cell\w*)\b", {"type": "dna_helix", "at": [2.1, 0.0, 1.4]}),
        (r"\b(cannon\w*|blast|explod\w*|tope|dhamaka)\b", {"type": "cannon_3d", "at": [1.9, 0.25, 1.0], "rotY": -0.3, "fireAt": "highlight"}),
        (r"\b(phone|smartphone|mobile|scroll\w*|doomscroll\w*|app)\b", {"type": "bigphone", "at": [1.9, 0.0, 2.0], "speed": 0.9}),
        (r"\b(clock|time|countdown|deadline|samay|waqt)\b", {"type": "clock_3d", "at": [2.2, 0.2, 1.3]}),
        (r"\b(globe|world|earth|map\w*|duniya|dharti)\b", {"type": "globe_3d", "at": [2.2, 0.2, 1.3]}),
        (r"\b(money|dollar\w*|billion|million|profit|paisa|paise|rupee)\b", {"type": "bar_chart_3d", "at": [2.2, 0.0, 1.2], "values": [0.28, 0.54, 0.80, 1.0], "labels": ["T1", "T2", "T3", "NOW"], "color": "#1d4ed8", "highlight": "#ec6624"}),
        (r"\b(trophy|winner|champion|victory|jeet|inaam)\b", {"type": "trophy", "at": [2.1, 0.0, 1.3]}),
        (r"\b(book\w*|history|lesson|story|kitaab|kahani)\b", {"type": "book", "at": [2.1, 0.2, 1.3]}),
    ]
    if not props:
        for pat, pspec in universal_prop_checks:
            if re.search(pat, low) and pspec["type"] not in existing_types:
                props.append(dict(pspec))
                break

    return {
        "set": chosen_set, "preset": preset, "alt": sd["alt"], "mood": mood,
        "face": face, "action": action, "is_compare": is_compare,
        "props": props, "set_opts": set_opts, "world_fx": world_fx,
        "stat": stat, "cams": sd["cams"], "trans": sd["trans"],
    }


def _split_phrase_cleanly(ph, max_words=8):
    """Split long narration phrases at natural punctuation/clause boundaries (NEVER chopping mid-noun phrase!)."""
    words = ph.split()
    if len(words) <= max_words:
        return [ph]
    # Try splitting on natural clause punctuation (, ; — – :) near middle
    parts = [p.strip() for p in re.split(r"(?<=[,;—–:])\s+", ph) if p.strip()]
    if len(parts) > 1 and all(len(p.split()) <= max_words for p in parts):
        merged = []
        for p in parts:
            if merged and len(merged[-1].split()) + len(p.split()) <= max_words:
                merged[-1] = merged[-1] + " " + p
            else:
                merged.append(p)
        return merged
    # Balanced split avoiding dangling articles/prepositions at chunk ends
    stop_ends = {"a", "an", "the", "of", "to", "in", "on", "at", "for", "with", "and", "or", "but", "by"}
    out = []
    cur = words[:]
    while len(cur) > max_words:
        cut = min(max_words, max(4, len(cur) // 2 + (len(cur) % 2)))
        while cut > 3 and re.sub(r"[^a-z]", "", cur[cut - 1].lower()) in stop_ends:
            cut -= 1
        out.append(" ".join(cur[:cut]))
        cur = cur[cut:]
    if cur:
        out.append(" ".join(cur))
    return out


def plan_from_lines(proj, style="stickman_3d", aspect="9:16", title="My 3D Video", lines_file="LINES.tsv"):
    style_id = s3d.canonical(style)
    style_spec = s3d.get(style_id)
    pal = s3d.SPECS.get(style_id, {}).get("PALETTE", {})
    accent1 = (pal.get("accent1") or {}).get("hex", "#FF3B30")
    accent2 = (pal.get("accent2") or {}).get("hex", "#FFE01B")
    look = _parse_grade_look(style_spec)

    w = 720 if aspect == "9:16" else (1280 if aspect == "16:9" else 720)
    h = 1280 if aspect == "9:16" else (720 if aspect == "16:9" else 720)

    lpath = lines_file if os.path.isabs(lines_file) else os.path.join(proj, lines_file)
    phrases = []
    if lpath.endswith(".tsv") and os.path.exists(lpath):
        with open(lpath, encoding="utf-8") as f:
            for r in csv.DictReader(f, delimiter="\t"):
                txt = (r.get("text") or "").strip()
                if txt:
                    phrases.append(txt)
    elif os.path.exists(lpath):
        with open(lpath, encoding="utf-8") as f:
            for line in f:
                t = line.strip()
                if t:
                    phrases.append(t)

    if not phrases:
        phrases = [
            "Welcome to next-level *3D* storytelling,",
            "where every camera move *explodes* with energy.",
            "Watch this *wild* transformation in real time.",
            "Built 100% with *code* and pure imagination.",
        ]

    beats = []
    for ph in phrases:
        beats.extend(_split_phrase_cleanly(ph, max_words=8))

    shot_sizes = ["wide", "full", "medium", "close", "full", "cowboy"]
    angles = ["low", "eye", "low", "eye", "high"]

    cast_map = {}
    shots = []
    stamps_used = 0
    last_stamp_idx = -10
    prev_move = None

    for idx, txt in enumerate(beats):
        sem = _pick_semantic(txt, style_id, idx, len(beats))
        cams = sem["cams"]
        move = cams[idx % len(cams)]
        if move == prev_move and len(cams) > 1:
            move = cams[(idx + 1) % len(cams)]
        if idx == len(beats) - 1:
            move = "boom-rocket-pullback" if prev_move != "boom-rocket-pullback" else "boom-god-reveal"
        prev_move = move

        fx = []
        if style_id == "kinetic_3d":
            cast = {}
            cam = {"on": [0, 2.2, -1.6], "shot": "full", "angle": angles[idx % len(angles)], "move": move}
            if idx == 0:
                fx.append({"speedLines": True, "at": 0.04, "dur": 0.75})
                fx.append({"shockwave": True, "at": 0.1})
            elif sem["stat"]:
                fx.append({"kineticCard": sem["stat"], "at": 0.08})
        elif sem["is_compare"] and 0 < idx < len(beats) - 1:
            cast = {
                "a": {"preset": sem["preset"], "spot": "left", "face": "strain", "do": [{"do": "shake", "at": 0}]},
                "b": {"preset": sem["alt"], "spot": "right", "face": "grin", "do": [{"do": "cheer", "at": 0.1}]},
            }
            cast_map.setdefault("a", {"preset": sem["preset"]})
            cast_map.setdefault("b", {"preset": sem["alt"]})
            cam = {"on": ["a", "b"], "shot": "full", "move": "boom-pendulum"}
            fx.append({"vsSplit": {"left": "BEFORE", "right": "AFTER"}, "at": 0.08})
        else:
            cid = "hero"
            spot = "front" if idx in (0, len(beats) - 1) else "center"
            act = "wave" if idx == len(beats) - 1 else sem["action"]
            fc = "grin" if idx == len(beats) - 1 else sem["face"]
            cast = {cid: {"preset": sem["preset"], "spot": spot, "face": fc, "do": [{"do": act, "at": 0}]}}
            cast_map.setdefault(cid, {"preset": sem["preset"]})
            cam = {
                "on": cid,
                "shot": "wide" if idx == 0 else shot_sizes[idx % len(shot_sizes)],
                "angle": "low" if idx == 0 else angles[idx % len(angles)],
                "move": move,
            }
            if style_id == "noir_3d":
                fx.append({"cctv": {"cam": f"CAM {idx + 1:02d} // FILE"}, "at": 0})
                if idx == 0:
                    fx.append({"redact": {"text": "CLASSIFIED", "revealAt": 0.45}, "at": 0.08})
            elif style_id == "vox_3d" and idx == 0:
                fx.append({"highlighter": {"text": title.upper()[:24]}, "at": 0.08})
            elif style_id == "arcade_3d" and idx in (0, len(beats) - 1):
                fx.append({"rpg": {"speaker": "STAGE 1", "text": title.upper()[:24]}, "at": 0.08})
            elif idx == 0:
                fx.append({"speedLines": True, "at": 0.05, "dur": 0.7})
                fx.append({"shockwave": True, "on": cid, "at": 0.1})
            elif idx == len(beats) - 1:
                fx.append({"sparkle": cid, "at": 0.1})
            elif sem["face"] in ("strain", "scared") and stamps_used < 2 and (idx - last_stamp_idx) >= 4:
                fx.append({"stamp": {"text": "WARNING", "color": accent1}, "at": "highlight"})
                stamps_used += 1
                last_stamp_idx = idx
            elif sem["face"] == "shock":
                fx.append({"shockwave": True, "on": cid, "at": "highlight"})

        sh = {
            "set": sem["set"],
            "mood": sem["mood"],
            "cast": cast,
            "camera": cam,
            "lines": [txt],
            "fx": fx,
        }
        if style_id == "toon_short_3d":
            sh["ink"] = True
        if sem.get("set_opts"):
            sh["setOpts"] = sem["set_opts"]
        if sem["props"]:
            sh["props"] = sem["props"]
        if sem.get("world_fx"):
            sh["worldFx"] = sem["world_fx"]
        if idx > 0 and (idx % 2 == 0):
            sh["in"] = sem["trans"]
        shots.append(sh)

    story = {
        "title": title,
        "studio_style": style_id,
        "rig": look["rig"],
        "fps": 30,
        "width": w,
        "height": h,
        "style": {
            "saturate": look["saturate"],
            "contrast": look["contrast"],
            "brightness": look["brightness"],
            "vignette": look["vignette"],
            "letterbox": look["letterbox"],
            "cameraSpeed": 0.85,
            "caption": {
                "mode": "word",
                "size": 58 if h > w else 48,
                "y": 0.775 if h > w else 0.84,
                "anim": "pop",
                "color": look["caption_color"],
                "highlight": look["highlight_color"],
            },
        },
        "cast": cast_map or {"hero": {"preset": STYLE_DEFAULTS.get(style_id, {}).get("preset", "kid")}},
        "shots": shots,
    }
    os.makedirs(proj, exist_ok=True)
    out = os.path.join(proj, "story.json")
    with open(out, "w", encoding="utf-8") as f:
        json.dump(story, f, indent=2, ensure_ascii=False)
    print(f"✓ wrote {out} ({len(shots)} 3D BOOM shots, style={style_id}, rig={look['rig']}, {w}x{h})")
    return out


def lint_story(proj):
    sp = os.path.join(proj, "story.json")
    if not os.path.exists(sp):
        return ["story.json does not exist"], []
    story = json.load(open(sp, encoding="utf-8"))
    errors, warns = [], []
    shots = story.get("shots", [])
    if not shots:
        errors.append("story.json has zero shots")
        return errors, warns
    top_cast = set((story.get("cast") or {}).keys())
    stamps = 0
    for i, sh in enumerate(shots, 1):
        st = sh.get("set")
        if st and st not in VALID_SETS:
            warns.append(f"shot {i}: set {st!r} is non-standard ({', '.join(sorted(VALID_SETS))})")
        for cid, cs in (sh.get("cast") or {}).items():
            if isinstance(cs, dict):
                pr = cs.get("preset")
                if pr and pr not in VALID_PRESETS:
                    errors.append(f"shot {i}: cast {cid!r} uses unknown preset {pr!r}")
                elif not pr and cid not in top_cast:
                    warns.append(f"shot {i}: cast {cid!r} missing preset and not declared in top-level cast")
                fc = cs.get("face")
                if fc and fc not in VALID_FACES and fc not in ("front", "back", "left", "right", "camera", "away"):
                    errors.append(f"shot {i}: cast {cid!r} uses unknown face {fc!r}")
        for l in sh.get("lines", []):
            txt = l if isinstance(l, str) else l.get("text", "")
            wc = len(re.sub(r"\*", "", txt).split())
            if wc > 9:
                warns.append(f"shot {i}: line '{txt[:36]}' has {wc} words (target 3-6 words for crisp 3D pacing)")
        for f in sh.get("fx", []):
            if isinstance(f, dict) and f.get("stamp") is not None:
                stamps += 1
    if stamps > 2:
        warns.append(f"creative variety: {stamps} rubber stamps used (max 2 recommended)")
    return errors, warns


def main():
    ap = argparse.ArgumentParser(description="3D Studio Story Planner & Linter (v2.0.0)")
    ap.add_argument("cmd", choices=["plan", "lint"])
    ap.add_argument("project")
    ap.add_argument("--style", default="stickman_3d")
    ap.add_argument("--aspect", default="9:16")
    ap.add_argument("--title", default="My 3D Video")
    ap.add_argument("--lines", default="LINES.tsv")
    a = ap.parse_args()
    proj = os.path.abspath(a.project)
    if a.cmd == "plan":
        plan_from_lines(proj, style=a.style, aspect=a.aspect, title=a.title, lines_file=a.lines)
    else:
        errs, warns = lint_story(proj)
        for w in warns:
            print("⚠", w)
        for e in errs:
            print("✗", e)
        if errs:
            sys.exit(1)
        print(f"✓ lint ok ({len(warns)} warning(s))")


if __name__ == "__main__":
    main()
