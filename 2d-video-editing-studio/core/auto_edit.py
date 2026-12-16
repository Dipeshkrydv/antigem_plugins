#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""auto_edit.py: Zero-Loop Senior Video Editor Auto-Choreographer (V4.0).

Automatically builds or heals EDIT.json from SHOTS.json + LINES.tsv/VO.tsv + WORDS.tsv
using all 6 official style packs (finance, vox, stickman, noir, doodle, arcade),
V4.0 motion graphic widgets (spline_chart, calc_card, kpi_ring, metric_bar, hp_bar,
bento_card, stat_card, clock, pie, cross, tiles, fly, comic_burst, thought_bubble, list,
camcorder_hud, iris_spotlight, pin, rule, vline), Hindi/English number parsing, and
smooth quintic / editorial transitions.
"""
from __future__ import annotations

import csv
import json
import os
import re
import sys

LAYOUT_ROTATION = ["hero", "hero_r", "duo", "focus", "split", "hero", "duo", "focus"]
TRANSITION_ROTATION = {
    "finance":     ["smooth_glide", "smooth_zoom", "anamorphic_wipe", "whip_pan_blur", "luma_wipe", "smooth_morph", "swish_wipe", "iris_reveal"],
    "box":         ["rack_dissolve", "smooth_zoom", "whip_paper", "smooth_glide", "luma_wipe", "anamorphic_wipe", "iris_reveal", "smooth_morph"],
    "documentary": ["rack_dissolve", "smooth_zoom", "whip_paper", "smooth_glide", "luma_wipe", "anamorphic_wipe", "iris_reveal", "smooth_morph"],
    "vox":         ["rack_dissolve", "smooth_zoom", "whip_paper", "smooth_glide", "luma_wipe", "anamorphic_wipe", "iris_reveal", "smooth_morph"],
    "stickman":    ["smooth_glide", "smooth_zoom", "whip_pan_blur", "iris_reveal", "smooth_morph", "swish_wipe", "paper_slide"],
    "noir":        ["film_burn", "smooth_zoom", "dip", "luma_wipe", "iris_reveal", "smooth_morph", "fade"],
    "cinematic":   ["film_burn", "smooth_zoom", "dip", "luma_wipe", "iris_reveal", "smooth_morph", "fade"],
    "doodle":      ["whip_paper", "smooth_glide", "swish_wipe", "smooth_zoom", "paper_slide", "fade"],
    "arcade":      ["crt_power", "vhs_glitch", "pixel_dissolve", "whip_pan_blur", "iris_reveal", "flash", "slide"],
    "default":     ["smooth_glide", "smooth_zoom", "anamorphic_wipe", "whip_pan_blur", "luma_wipe", "smooth_morph"],
}
STYLE_CAMERA_ROTATION = {
    "finance":     ["push_in", "pan_right", "pull_out", "pan_left", "drift", "dolly_drift", "breath"],
    "vox":         ["push_in", "pan_right", "pull_out", "pan_left", "drift", "dolly_drift", "breath"],
    "documentary": ["push_in", "pan_right", "pull_out", "pan_left", "drift", "dolly_drift", "breath"],
    "box":         ["push_in", "pan_right", "pull_out", "pan_left", "drift", "dolly_drift", "breath"],
    "stickman":    ["breath", "dolly_drift", "punch_react", "pan_right", "push_in", "pan_left", "pull_out"],
    "noir":        ["pan_right", "parallax_drift", "pan_left", "rise", "dolly_drift", "pull_out", "push_in"],
    "cinematic":   ["pan_right", "parallax_drift", "pan_left", "rise", "dolly_drift", "pull_out", "push_in"],
    "doodle":      ["breath", "dolly_drift", "pan_right", "push_in", "pan_left", "drift", "pull_out"],
    "arcade":      ["pan_right", "drift", "pan_left", "push_in", "pull_out", "dolly_drift", "breath"],
}
DIORAMA_MOVES = ("dolly_in", "yaw_orbit", "road_pan", "pull_reveal", "low_sweep", "horizon_drift")
STYLE_ENTER_ROTATION = {
    "finance":     ["blur_focus", "ae_slide_up", "rise", "slide", "ae_scale_blur", "slide_l", "depth_focus", "fade"],
    "vox":         ["rise", "slide", "snap", "blur_focus", "slide_l", "drop", "fade", "pop"],
    "documentary": ["rise", "slide", "snap", "blur_focus", "slide_l", "drop", "fade", "pop"],
    "box":         ["rise", "slide", "snap", "blur_focus", "slide_l", "drop", "fade", "pop"],
    "stickman":    ["squash_pop", "crash_in", "ae_slide_up", "slide", "pop", "slide_l", "drop", "rise"],
    "noir":        ["fade", "depth_focus", "blur_focus", "slide", "slide_l", "ae_glow_reveal", "rise"],
    "cinematic":   ["fade", "depth_focus", "blur_focus", "slide", "slide_l", "ae_glow_reveal", "rise"],
    "doodle":      ["sketch_draw", "blur_reveal", "pop", "slide", "rise", "slide_l", "snap", "fade"],
    "arcade":      ["glitch_snap", "punch_zoom", "slam", "pop", "slide", "slide_l", "drop", "snap"],
}
TITLE_ENTER_ROTATION = {
    "finance": ["blur_reveal", "word_pop", "mask", "char_reveal", "laser_reveal"],
    "arcade":  ["blur_reveal", "word_pop", "mask", "char_reveal", "laser_reveal"],
    "default": ["blur_reveal", "word_pop", "mask", "char_reveal"],
}
BIGTEXT_ENTER_ROTATION = ["grow", "blur_focus", "rise", "fade", "slide", "slide_l"]
_AE_NO_ENTER_TYPES = frozenset({
    "arrow", "string", "loops", "rule", "vline", "pin", "fly", "cross",
    "particles", "light_rays", "cursor", "camcorder_hud", "iris_spotlight",
    "hand_oval", "timeline", "character", "kicker", "stamp", "kraft_tape",
})
VOX_DIORAMA_RECIPES = (
    "diorama_journey_white",
    "diorama_journey_dark",
    "diorama_mix_reveal",
    "diorama_portrait_world",
    "diorama_vehicle_drive",
    "diorama_industry_scale",
    "diorama_compare_pan",
    "diorama_finale_orbit",
)
_VOX_DIORAMA_RECIPE_SET = frozenset(VOX_DIORAMA_RECIPES)
_VOX_PURE_DIORAMA_SPECS = {
    "diorama_journey_white": {
        "use_for": ["hook", "place", "object"],
        "layout": "diorama_stage", "bg": "vox_sky_white", "look_preset": "vox_white",
        "diorama_mode": "white", "camera_move": "road_pan", "camera": "diorama_3d",
        "transition": "rack_dissolve", "items": [],
    },
    "diorama_journey_dark": {
        "use_for": ["reveal", "place", "hook"],
        "layout": "date_milestone", "bg": "vox_sky_dark", "look_preset": "vox_dark",
        "diorama_mode": "dark", "camera_move": "dolly_in", "camera": "diorama_3d",
        "transition": "smooth_zoom", "items": [],
    },
    "diorama_mix_reveal": {
        "use_for": ["reveal", "compare", "hook"],
        "layout": "free", "bg": "vox_sky_white", "look_preset": "vox_mix",
        "diorama_mode": "mix", "camera_move": "yaw_orbit", "camera": "diorama_3d",
        "transition": "whip_paper", "items": [],
    },
    "diorama_portrait_world": {
        "use_for": ["person", "quote", "reveal"],
        "layout": "diorama_stage", "bg": "vox_sky_white", "look_preset": "vox_white",
        "diorama_mode": "white", "camera_move": "pull_reveal", "camera": "diorama_3d",
        "transition": "smooth_glide", "items": [],
    },
    "diorama_vehicle_drive": {
        "use_for": ["object", "place", "hook"],
        "layout": "date_milestone", "bg": "vox_sky_white", "look_preset": "vox_white",
        "diorama_mode": "white", "camera_move": "road_pan", "camera": "diorama_3d",
        "transition": "luma_wipe", "items": [],
    },
    "diorama_industry_scale": {
        "use_for": ["number", "list", "object"],
        "layout": "free", "bg": "vox_sky_dark", "look_preset": "vox_dark",
        "diorama_mode": "dark", "camera_move": "low_sweep", "camera": "diorama_3d",
        "transition": "anamorphic_wipe", "items": [],
    },
    "diorama_compare_pan": {
        "use_for": ["compare", "list", "reveal"],
        "layout": "diorama_stage", "bg": "vox_sky_white", "look_preset": "vox_mix",
        "diorama_mode": "mix", "camera_move": "horizon_drift", "camera": "diorama_3d",
        "transition": "iris_reveal", "items": [],
    },
    "diorama_finale_orbit": {
        "use_for": ["outro", "quote", "reveal"],
        "layout": "date_milestone", "bg": "vox_sky_white", "look_preset": "vox_white",
        "diorama_mode": "white", "camera_move": "yaw_orbit", "camera": "diorama_3d",
        "transition": "smooth_morph", "items": [],
    },
}
CAMERA_ROTATION = ["breath", "dolly_drift", "push_in", "pan_right", "pull_out", "pan_left"]
AUTO_MARK = "auto_edit"          # EDIT.json files we generated carry "generator": AUTO_MARK
# names used only by the bundled sample project (templates/v2) -- never valid in a user's video
TEMPLATE_NAMES = {
    "bg_kot_night", "ct_khukuri", "ct_musket", "ct_royal_seal", "ct_oil_lamp", "ct_scroll",
    "vid_kot_dawn", "sheet_evidence_1",
}

_ENGINE = os.path.join(os.path.dirname(os.path.abspath(__file__)), "engine")

_BASE_PROC_BGS = {
    "paper", "grid", "mat", "chalk", "auto", "stage", "board", "dark", "night",
    "noir", "plain", "cream", "white", "crumple", "kraft",
    "procedural_clouds", "procedural_mountains",
}


def _load_proc_bgs() -> set[str]:
    """Sync procedural background names dynamically from `collage.KINDS` + base aliases."""
    bgs = set(_BASE_PROC_BGS)
    try:
        if _ENGINE not in sys.path:
            sys.path.insert(0, _ENGINE)
        import collage
        bgs.update(str(k).lower() for k in getattr(collage, "KINDS", ()))
        bgs.update(str(k).lower() for k in getattr(collage, "DARK_KINDS", ()))
    except Exception:
        pass
    return bgs


PROC_BGS = _load_proc_bgs()


def norm_line(v):
    """Normalise a voice-line id so 1, '1', '01', 'L01', 'line_01' all compare equal."""
    if v is None:
        return None
    t = str(v).strip()
    m = re.search(r"(\d+)$", t)
    return str(int(m.group(1))) if m else t.lower()


def _image_on_disk(name):
    for base in ("elements/cut", "elements/raw", "elements", "backgrounds"):
        for ext in ("", ".png", ".jpg", ".jpeg", ".webp"):
            if os.path.isfile(os.path.join(base, f"{name}{ext}")):
                return True
    return False


def _final_names():
    """prompt_engine renames duplicate shot names; BEATS.json/ELEMENTS.tsv hold the names on disk."""
    names = set()
    if os.path.exists("ELEMENTS.tsv"):
        with open("ELEMENTS.tsv", encoding="utf-8") as f:
            for r in csv.DictReader(f, delimiter="\t"):
                names.add(r.get("name") or r.get("id"))
                parts = (r.get("parts") or "").split("|")[0]
                names.update(x for x in parts.split(",") if x)
    return names


def _load_lines():
    for fname in ("VO.tsv", "LINES.tsv"):
        if os.path.exists(fname):
            with open(fname, encoding="utf-8") as f:
                return list(csv.DictReader(f, delimiter="\t"))
    return []


def _extract_short_phrase(text, max_words=4):
    clean = re.sub(r"[।॥?!.,;:\"“”‘’—–\-()\[\]]+", " ", str(text or "")).strip()
    words = [w for w in clean.split() if len(w) > 1]
    if not words:
        return "KEY INSIGHT"
    pick = words[:max_words]
    if len(pick) >= 2:
        pick[-1] = f"_{pick[-1]}_"
    return " ".join(pick)


def _mid_word_cue(text):
    """A word near the middle of the line that is spoken only ONCE in it (a repeated word resolves to its
    first occurrence, i.e. the scene start)."""
    clean = re.sub(r"[।॥?!.,;:\"“”‘’—–\-()\[\]]+", " ", str(text or "")).strip()
    allw = clean.split()
    words = [w for w in allw if len(w) > 2]
    if len(words) < 4:
        return None
    once = [i for i, w in enumerate(words) if allw.count(w) == 1 and i > 0]
    if not once:
        return None
    mid = len(words) // 2
    w = words[min(once, key=lambda i: abs(i - mid))]
    return _cue_word(w)


def _edit_refs(ed):
    refs = []
    for sc in ed.get("scenes", []):
        if sc.get("bg") and str(sc["bg"]).lower() not in PROC_BGS:
            refs.append(str(sc["bg"]))
        d3 = sc.get("diorama_3d")
        if isinstance(d3, dict):
            for ly in (d3.get("layers") or d3.get("diorama_layers") or []):
                if isinstance(ly, dict):
                    nm = ly.get("src") or ly.get("name")
                    if nm and str(nm).lower() not in PROC_BGS:
                        refs.append(str(nm))
        for it in sc.get("items", []):
            itype = it.get("type")
            if itype in ("asset", "photo", "color_wipe"):
                n = it.get("name") or it.get("src")
                if n:
                    refs.append(str(n))
            elif itype == "state_swap":
                for k in ("name", "swap_to"):
                    if it.get(k):
                        refs.append(str(it[k]))
            elif itype == "photo_popout":
                for k in ("src", "cutout"):
                    if it.get(k):
                        refs.append(str(it[k]))
            elif itype == "assembly":
                for p in it.get("parts") or []:
                    if p:
                        refs.append(str(p))
    return refs


def is_edit_stub(edit_path="EDIT.json", shots_path="SHOTS.json"):
    """True when EDIT.json must be (re)built: missing, empty, the bundled sample, pointing at images
    that are not part of THIS video's shot list, or an auto-built edit older than the voice / shots."""
    if not os.path.exists(edit_path):
        return True
    try:
        with open(edit_path, encoding="utf-8") as f:
            ed = json.load(f)
        scenes = ed.get("scenes", [])
        if not scenes:
            return True
        refs = _edit_refs(ed)
        shot_names = set()
        if os.path.exists(shots_path):
            with open(shots_path, encoding="utf-8") as f:
                sh = json.load(f)
            for s in sh.get("shots", []):
                shot_names.add(s.get("name"))
                shot_names.update(it.get("name") for it in s.get("items", []))
            shot_names |= _final_names()
            # sample-project images in a user's edit = template stub leaking dummy assets
            if any(r in TEMPLATE_NAMES and r not in shot_names for r in refs):
                return True
            # most referenced images belong to some other shot list -> stale edit
            foreign = [r for r in refs if r not in shot_names and not _image_on_disk(r)]
            if refs and len(foreign) * 2 > len(refs):
                return True
        # an edit WE generated is rebuilt whenever the voice or the shot list changed after it
        if ed.get("generator") == AUTO_MARK:
            et = os.path.getmtime(edit_path)
            for src in (shots_path, "VO.tsv", "WORDS.tsv"):
                if os.path.exists(src) and os.path.getmtime(src) > et + 1:
                    return True
        return False
    except Exception:
        return True


# ====================================================================== recipe-driven choreography
# Every official style ships RECIPES (styles/<name>.py): scene templates in that style's own layouts.
# The auto editor picks a recipe per voice line from what the line SAYS (hook / number / compare / list /
# person / place / object / quote / outro) and what images were made FOR that line, then fills the template
# with the line's own images, words, numbers and cue words. Nothing is invented: a template element that
# cannot be filled from the script or the shot list is dropped.

_PUNCT = re.compile(r"[।॥?!.,;:\"“”‘’—–\-()\[\]…*_~^]+")
_DEV_DIGIT_TRANS = str.maketrans("०१२३४५६७८९", "0123456789")
_NUM = re.compile(
    r"(?P<cur>[₹$€£])?\s*(?P<num>[\d\u0966-\u096f][\d\u0966-\u096f,]*(?:\.[\d\u0966-\u096f]+)?)"
    r"\s*(?P<unit>%|प्रतिशत|percent|फीसदी|करोड़|करोड|लाख|हज़ार|हजार|अरब|million|billion|thousand|Cr|L|[kKmMbB](?=\b))?",
    re.IGNORECASE,
)
_COMPARE = re.compile(
    r"\b(vs\.?|versus|compared?|than|unlike|whereas|but|instead|rather)\b|बनाम|बजाय|तुलना|जबकि|लेकिन|मुकाबले|से ज़्यादा|से कम",
    re.IGNORECASE,
)
_STOP = set("""a an the of to in on at for and or is are was were be been it its this that these those with as by from
he she they we you i his her their our your not no do does did so if then than there here what which who whom
का के की को में से पर और या है हैं था थी थे यह वह ये वो एक भी तो ही न नहीं कि जो जब तक लिए साथ बाद अपने अपनी अपना
हम आप तुम उस उन इस इन कर करना किया गया गई हुआ हुई रहा रही रहे होता होती होते""".split())
PERSON_HINTS = re.compile(
    r"\b(person|man|woman|boy|girl|king|queen|general|soldier|officer|leader|scientist|doctor|"
    r"portrait|face|character|stickman|sprite|suspect|witness|hero|figure|people|crowd)\b",
    re.I,
)
PLACE_HINTS = re.compile(
    r"\b(city|street|room|palace|courtyard|village|map|landscape|mountain|river|forest|building|"
    r"temple|fort|harbour|office|lab|desert|sea|ocean|stage|level|arena|road)\b",
    re.I,
)
# Priority order for the 2-text-elements rule (pure competing text items)
TEXT_TYPES = [
    "counter", "bigtext", "redact", "highlight_sweep", "title", "quote",
    "speech_bubble", "thought_bubble", "lower_third", "keyword", "note",
    "ransom", "callout", "kicker",
]
# Rich data/graphic/HUD widgets that belong to the visual composition rather than competing prose
WIDGET_TYPES = frozenset({
    "spline_chart", "calc_card", "kpi_ring", "metric_bar", "hp_bar",
    "bento_card", "stat_card", "clock", "clocks", "pie", "tiles",
    "chart", "timeline", "list", "comic_burst", "stamp",
    "camcorder_hud", "iris_spotlight",
})
# Expressive keyword box treatments that read best as concise phrases (not truncated to 1 word)
PHRASE_BOXES = frozenset({
    "kraft_tape", "glass_pill", "pull_quote", "manifesto_stack",
    "era_title", "chrome_80s", "glitch_rgb", "vhs_hud", "rpg",
    "breaking_ticker", "glass_card", "evidence_tag", "pixel_hud",
})
_LONG_PHRASE_BOXES = frozenset({
    "pull_quote", "manifesto_stack", "rpg", "breaking_ticker", "glass_card",
})
SAFE_STAMPS = {
    "CLASSIFIED", "CONFIDENTIAL", "EVIDENCE", "VERIFIED", "EXPOSED",
    "CONSPIRACY", "PRIME SUSPECT", "ASYMMETRIC", "APPROVED", "REJECTED",
    "LOCKED", "FACT", "MYTH", "TRAP", "WIN", "ALERT",
}

# Hindi spoken cardinal words (0..100) + scale words for native Hindi scripts
_HI_UNITS: dict[str, int] = {
    "शून्य": 0, "जीरो": 0, "ज़ीरो": 0,
    "एक": 1, "दो": 2, "तीन": 3, "चार": 4, "पांच": 5, "पाँच": 5, "छह": 6, "छः": 6, "सात": 7, "आठ": 8, "नौ": 9,
    "दस": 10, "ग्यारह": 11, "बारह": 12, "तेरह": 13, "चौदह": 14, "पंद्रह": 15, "पन्द्रह": 15, "सोलह": 16,
    "सत्रह": 17, "अठारह": 18, "अट्ठारह": 18, "उन्नीस": 19, "बीस": 20,
    "इक्कीस": 21, "बाईस": 22, "तेईस": 23, "चौबीस": 24, "पच्चीस": 25, "छब्बीस": 26, "सत्ताईस": 27,
    "अट्ठाईस": 28, "अठाईस": 28, "उनतीस": 29, "तीस": 30,
    "इकतीस": 31, "बत्तीस": 32, "तैंतीस": 33, "चौंतीस": 34, "पैंतीस": 35, "छत्तीस": 36, "सैंतीस": 37,
    "अड़तीस": 38, "उनतालीस": 39, "चालीस": 40,
    "इकतालीस": 41, "बयालीस": 42, "तैंतालीस": 43, "चवालीस": 44, "पैंतालीस": 45, "छियालीस": 46,
    "सैंतालीस": 47, "अड़तालीस": 48, "उनचास": 49, "पचास": 50,
    "इक्यावन": 51, "बावन": 52, "तिरपन": 53, "चौवन": 54, "पचपन": 55, "छप्पन": 56, "सत्तावन": 57,
    "अट्ठावन": 58, "उनसठ": 59, "साठ": 60,
    "इकसठ": 61, "बासठ": 62, "तिरसठ": 63, "चौंसठ": 64, "पैंसठ": 65, "छियासठ": 66, "सड़सठ": 67,
    "अड़सठ": 68, "उनहत्तर": 69, "सत्तर": 70,
    "इकहत्तर": 71, "बहत्तर": 72, "तिहत्तर": 73, "चौहत्तर": 74, "पचहत्तर": 75, "छिहत्तर": 76,
    "सतहत्तर": 77, "अठहत्तर": 78, "उनासी": 79, "अस्सी": 80,
    "इक्यासी": 81, "बयासी": 82, "तिरासी": 83, "चौरासी": 84, "पचासी": 85, "छियासी": 86, "सत्तासी": 87,
    "अट्ठासी": 88, "नवासी": 89, "नब्बे": 90,
    "इक्यानवे": 91, "बानवे": 92, "तिरानवे": 93, "चौरानवे": 94, "पचानवे": 95, "छियानवे": 96,
    "सत्तानवे": 97, "अट्ठानवे": 98, "निन्यानवे": 99,
}
_HI_SCALES: dict[str, int] = {
    "सौ": 100,
    "हज़ार": 1000, "हजार": 1000,
    "लाख": 100000,
    "करोड़": 10000000, "करोड": 10000000,
    "अरब": 1000000000,
}
_UNIT_MULT: dict[str, tuple[float, str]] = {
    "k": (1.0, "K"),
    "m": (1.0, "M"),
    "b": (1.0, "B"),
    "cr": (1.0, " Cr"),
    "l": (1.0, " L"),
    "thousand": (1000.0, ""),
    "million": (1000000.0, ""),
    "billion": (1000000000.0, ""),
    "हज़ार": (1000.0, ""),
    "हजार": (1000.0, ""),
    "लाख": (100000.0, ""),
    "करोड़": (10000000.0, ""),
    "करोड": (10000000.0, ""),
    "अरब": (1000000000.0, ""),
}
_PCT_WORDS = {"%", "प्रतिशत", "percent", "फीसदी"}


def _engine():
    if _ENGINE not in sys.path:
        sys.path.insert(0, _ENGINE)
    import layouts            # noqa: F401  (must load before styles so style layouts register)
    import styles
    return layouts, styles


def _words(text):
    return [w for w in _PUNCT.sub(" ", str(text or "")).split() if w]


def _content_words(text):
    return [w for w in _words(text) if w.lower() not in _STOP and (len(w) > 2 or w.isdigit())]


def _parse_hindi_word_numbers(text: str) -> list[dict]:
    """Extract spoken Hindi word numbers (e.g. 'चौदह' -> 14, 'अठारह सौ छियालीस' -> 1846,
    'एक सौ चार' -> 104, 'पचास लाख' -> 5000000, 'बीस प्रतिशत' -> 20%)."""
    s = str(text or "")
    tokens = [(m.group(0), m.start(), m.end()) for m in re.finditer(r"[^\s।॥?!.,;:\"“”‘’—–\-()\[\]…]+", s)]
    out: list[dict] = []
    i = 0
    n_tok = len(tokens)
    while i < n_tok:
        tok, st, en = tokens[i]
        if tok not in _HI_UNITS and tok not in _HI_SCALES:
            i += 1
            continue
        # Parse a contiguous Hindi number phrase
        j = i
        total = 0
        current = 0
        has_scale = False
        while j < n_tok:
            w = tokens[j][0]
            if w in _HI_UNITS:
                current += _HI_UNITS[w]
                j += 1
            elif w in _HI_SCALES:
                sc = _HI_SCALES[w]
                has_scale = True
                if sc == 100:
                    current = (current if current else 1) * 100
                else:
                    total += (current if current else 1) * sc
                    current = 0
                j += 1
            else:
                break
        val = total + current
        pct = False
        if j < n_tok and tokens[j][0].lower() in _PCT_WORDS:
            pct = True
            j += 1
        # Skip bare standalone "एक" (indefinite article 'a/an') unless part of a compound number or %
        if j - i == 1 and tok == "एक" and not has_scale and not pct:
            i += 1
            continue
        raw_display = f"{val:,}" if val >= 10000 else str(val)
        out.append({
            "value": val,
            "raw": raw_display,
            "pct": pct,
            "prefix": "",
            "suffix": "%" if pct else "",
            "start": st,
            "end": tokens[j - 1][2],
            "word": tokens[i][0],
        })
        i = j
    return out


def _numbers(text):
    """Extract numeric quantities from ASCII digits, Devanagari digits, AND Hindi number words."""
    s = str(text or "")
    out = []
    occupied_spans: list[tuple[int, int]] = []
    for m in _NUM.finditer(s):
        raw_orig = m.group("num")
        raw_ascii = raw_orig.translate(_DEV_DIGIT_TRANS).replace(",", "")
        try:
            val = float(raw_ascii)
        except ValueError:
            continue
        cur = m.group("cur") or ""
        unit_raw = (m.group("unit") or "").strip()
        unit_low = unit_raw.lower()
        pct = unit_low in _PCT_WORDS
        suffix = "%" if pct else ""
        if unit_low in _UNIT_MULT:
            mult, suf = _UNIT_MULT[unit_low]
            if suf:
                suffix = suf
            else:
                val = val * mult
        num_val = int(val) if float(val).is_integer() else val
        raw_clean = raw_orig.translate(_DEV_DIGIT_TRANS)
        out.append({
            "value": num_val,
            "raw": raw_clean,
            "pct": pct,
            "prefix": cur,
            "suffix": suffix,
            "start": m.start(),
            "end": m.end(),
        })
        occupied_spans.append((m.start(), m.end()))

    for hn in _parse_hindi_word_numbers(s):
        if any(not (hn["end"] <= a or hn["start"] >= b) for a, b in occupied_spans):
            continue
        out.append(hn)

    out.sort(key=lambda x: x["start"])
    return out


_CLAUSE = re.compile(r"[,;:—–।॥?!.…]+")


def _phrase(text, max_words, accent=True):
    """Headline from the line: a CONTIGUOUS clause of the spoken words (grammar intact), the clause that holds
    the line's strongest word, trimmed to max_words; that strongest word is *accented*."""
    clauses = [c.split() for c in _CLAUSE.split(str(text or "")) if len(c.split()) >= 1]
    clauses = [[w for w in (_PUNCT.sub(" ", x).strip() for x in c) if w] for c in clauses]
    clauses = [c for c in clauses if c]
    if not clauses:
        return None

    def strength(w):
        return (any(ch.isdigit() for ch in w), w.lower() not in _STOP, len(w))
    best = max(clauses, key=lambda c: (min(len(c), max_words) >= 2, max(strength(w) for w in c), -abs(len(c) - max_words)))
    if len(best) > max_words:                       # keep the window around the strongest word
        k = max(range(len(best)), key=lambda i: strength(best[i]))
        a = max(0, min(k - max_words // 2, len(best) - max_words))
        best = best[a:a + max_words]
    while len(best) > 1 and best[-1].lower() in _STOP:  # never end a headline on "का" / "the"
        best = best[:-1]
    while len(best) > 1 and best[0].lower() in _STOP:   # ... nor start one on "में" / "of"
        best = best[1:]
    if accent and len(best) >= 2:
        k = max(range(len(best)), key=lambda i: strength(best[i]))
        best = best[:k] + [f"*{best[k]}*"] + best[k + 1:]
    return " ".join(best)


def _cue_word(w):
    """A spoken number must be cued as w:<number>; a bare number is read as SECONDS by the timeline."""
    if w is None:
        return None
    w = str(w).strip()
    if not w:
        return None
    if w.startswith("w:") or w.startswith("@"):
        return w
    w_ascii = w.translate(_DEV_DIGIT_TRANS)
    return f"w:{w}" if re.fullmatch(r"[\d,.]+", w_ascii) else w


def _short_label(shot):
    """Label for an image IN THE SCRIPT'S LANGUAGE: the shot's own label, else its cue word (a spoken word).
    Strips any leading `w:` cue prefix. The English prompt subject is never shown on screen."""
    lab = shot.get("label") or shot.get("cue")
    if not lab:
        return None
    lab = re.sub(r"^w:", "", str(lab).strip(), flags=re.IGNORECASE)
    lab = _PUNCT.sub(" ", lab).strip()
    return " ".join(lab.split()[:3]) or None


def classify(idx, n, text, line_assets, line_scenes):
    """Ordered candidate tags for a line: what kind of beat it is."""
    tags = []
    if idx == 0:
        tags.append("hook")
    if idx == n - 1 and n > 1:
        tags.append("outro")
    if _numbers(text):
        tags.append("number")
    if _COMPARE.search(str(text or "")) or len(line_assets) == 2:
        tags.append("compare")
    if len(line_assets) >= 3:
        tags.append("list")
    blob = " ".join(str(s.get("subject", "")) + " " + str(s.get("archetype", "")) for s in line_assets + line_scenes)
    if PERSON_HINTS.search(blob):
        tags.append("person")
    if PLACE_HINTS.search(blob) or (line_scenes and not line_assets):
        tags.append("place")
    if line_assets:
        tags.append("object")
    if re.search(r"[\"“”]", str(text or "")):
        tags.append("quote")
    tags.append("reveal")
    seen = []
    return [t for t in tags if not (t in seen or seen.append(t))]


class _Fill:
    """Fills ONE recipe for ONE line. `ok` False when the recipe cannot honestly carry this line."""

    def __init__(self, styles, layouts, style, aspect, recipe, ctx):
        self.styles, self.layouts = styles, layouts
        self.raw_style = style
        self.style = styles.canonical(style)
        self.aspect = aspect
        self.r, self.c = recipe, ctx
        self.spec = styles.SPECS.get(style) or styles.SPECS.get(self.style) or {}
        self.maxw = (self.spec.get("TYPE") or {}).get("max_words", {})
        self.upper = (self.spec.get("TYPE") or {}).get("case") == "upper"
        self.placed, self.ok, self.scene = 0, True, None
        self.slot_shots: dict[str, dict] = {}
        self._build()

    # -- helpers ---------------------------------------------------------------------------------
    def _slots(self, layout):
        tab, _ = self.layouts.table(self.aspect)
        own = f"{self.style}.{layout}"
        return tab.get(layout if "." in layout else (own if own in tab else layout))

    def _case(self, t):
        return t.upper() if (t and self.upper) else t

    def _next_cue(self):
        cues = self.c["cues"]
        return _cue_word(cues.pop(0)) if cues else None

    def _last_cue(self):
        cw = _content_words(self.c["text"]) or _words(self.c["text"])
        return _cue_word(cw[-1]) if cw else None

    def _resolve_placeholder_at(self, val):
        if isinstance(val, str) and val.startswith("WORD"):
            if "LAST" in val.upper():
                return self._last_cue()
            return self._next_cue()
        return _cue_word(val) if val not in (None, "") else None

    def _kw(self):
        while self.c["keywords"]:
            w = self.c["keywords"].pop(0)
            if w not in self.c["used_words"]:
                self.c["used_words"].add(w)
                return w
        return None

    def _fmt_num(self, num: dict) -> str:
        prefix = num.get("prefix") or ""
        suffix = "%" if num.get("pct") else (num.get("suffix") or "")
        return f"{prefix}{num['raw']}{suffix}"

    # -- build -----------------------------------------------------------------------------------
    def _build(self):
        r, c = self.r, self.c
        slots = self._slots(r["layout"])
        if slots is None:
            self.ok = False
            return
        cut_pool, scene_pool = list(c["assets"]), list(c["scenes"])
        items, texts, widgets = [], [], []
        visual_slots = 0
        for d0 in r.get("items", []):
            d = json.loads(json.dumps(d0, ensure_ascii=False))
            t = d.get("type")
            if d.get("slot") and d["slot"] != "auto" and d["slot"] not in slots:
                d.pop("slot")                          # slot missing in this aspect: let the engine choose
            if t in ("asset", "photo"):
                visual_slots += 1
                prefer = (cut_pool, scene_pool) if t == "asset" else (scene_pool, cut_pool)
                shot = prefer[0].pop(0) if prefer[0] else (prefer[1].pop(0) if prefer[1] else None)
                if shot is None:
                    continue
                is_scene = shot.get("kind", "scene") == "scene"
                if t == "asset" and is_scene:              # a full-frame image goes in as a framed photo
                    d = {k: v for k, v in d.items() if k not in ("name", "halftone", "ground", "frame")}
                    d["type"], t = "photo", "photo"
                elif t == "photo" and not is_scene:        # a keyed cut-out stays a cut-out (never a see-through print)
                    d = {k: v for k, v in d.items() if k not in ("src", "caption", "frame", "crop")}
                    d["type"], t = "asset", "asset"
                if t == "photo":
                    d.pop("name", None)
                    d["src"] = shot["name"]
                    lab = _short_label(shot)
                    if "caption" in d or d.get("frame") == "polaroid":
                        if lab:
                            d["caption"] = self._case(lab)
                        else:
                            d.pop("caption", None)
                else:
                    d["name"] = shot["name"]
                    lab = _short_label(shot)
                    if "label" in d or self.style == "doodle":
                        if lab:
                            d["label"] = self._case(lab)
                        else:
                            d.pop("label", None)
                d.pop("crop", None)
                at_val = shot.get("cue") or self._next_cue() or d.get("at")
                at_res = self._resolve_placeholder_at(at_val)
                if at_res:
                    d["at"] = at_res
                else:
                    d.pop("at", None)
                if d.get("slot"):
                    self.slot_shots[d["slot"]] = shot
                self.placed += 1
                items.append(d)
                continue
            if t == "state_swap":
                visual_slots += 1
                pool = cut_pool if len(cut_pool) >= 2 else (cut_pool + scene_pool)
                if len(pool) < 2:
                    continue
                s1 = cut_pool.pop(0) if cut_pool else scene_pool.pop(0)
                s2 = cut_pool.pop(0) if cut_pool else scene_pool.pop(0)
                d["name"] = s1["name"]
                d["swap_to"] = s2["name"]
                at_res = self._resolve_placeholder_at(s1.get("cue") or d.get("at"))
                sw_res = self._resolve_placeholder_at(s2.get("cue") or d.get("swap_at"))
                if at_res:
                    d["at"] = at_res
                else:
                    d.pop("at", None)
                if sw_res:
                    d["swap_at"] = sw_res
                else:
                    d.pop("swap_at", None)
                if d.get("slot"):
                    self.slot_shots[d["slot"]] = s1
                self.placed += 2
                items.append(d)
                continue
            if t == "photo_popout":
                visual_slots += 1
                if not scene_pool or not cut_pool:
                    continue
                sc_shot = scene_pool.pop(0)
                ct_shot = cut_pool.pop(0)
                d["src"] = sc_shot["name"]
                d["cutout"] = ct_shot["name"]
                at_res = self._resolve_placeholder_at(ct_shot.get("cue") or sc_shot.get("cue") or d.get("at"))
                if at_res:
                    d["at"] = at_res
                else:
                    d.pop("at", None)
                if d.get("slot"):
                    self.slot_shots[d["slot"]] = ct_shot
                self.placed += 2
                items.append(d)
                continue
            if t == "color_wipe":
                visual_slots += 1
                shot = cut_pool.pop(0) if cut_pool else (scene_pool.pop(0) if scene_pool else None)
                if shot is None:
                    continue
                d["src"] = shot["name"]
                at_res = self._resolve_placeholder_at(shot.get("cue") or d.get("at"))
                if at_res:
                    d["at"] = at_res
                else:
                    d.pop("at", None)
                if d.get("slot"):
                    self.slot_shots[d["slot"]] = shot
                self.placed += 1
                items.append(d)
                continue
            if t == "assembly":
                visual_slots += 1
                if len(cut_pool) < 2:
                    continue
                parts = [cut_pool.pop(0) for _ in range(min(3, len(cut_pool)))]
                d["parts"] = [p["name"] for p in parts]
                at_res = self._resolve_placeholder_at(parts[0].get("cue") or d.get("at"))
                if at_res:
                    d["at"] = at_res
                else:
                    d.pop("at", None)
                if d.get("slot"):
                    self.slot_shots[d["slot"]] = parts[0]
                self.placed += len(parts)
                items.append(d)
                continue
            if t in ("arrow", "string", "loops", "block", "badge", "fly", "rule", "vline", "pin", "cross"):
                items.append(d)                            # checked after placement (endpoints/targets must exist)
                continue
            filled = self._text(d)
            if filled is not None:
                if filled.get("type") in WIDGET_TYPES:
                    widgets.append(filled)
                else:
                    texts.append(filled)
        need = visual_slots if visual_slots <= 2 else visual_slots - 1
        if visual_slots and self.placed < need:            # a 4-panel grid with one picture looks broken: skip it
            self.ok = False
            return
        # Numeric recipes MUST have at least one numeric widget filled from real script numbers
        numeric_widget_types = {
            "counter", "bigtext", "chart", "timeline", "spline_chart",
            "calc_card", "kpi_ring", "metric_bar", "pie", "bento_card", "stat_card",
        }
        if r.get("_needs_number") and not any(d["type"] in numeric_widget_types for d in texts + widgets + items):
            self.ok = False
            return
        # 2-text-elements law: keep the strongest two pure competing text items; preserve all data widgets
        texts.sort(key=lambda d: TEXT_TYPES.index(d["type"]) if d["type"] in TEXT_TYPES else 99)
        kept_texts = [d for d in texts if d["type"] not in TEXT_TYPES][:2] + [d for d in texts if d["type"] in TEXT_TYPES][:2]
        items = items + widgets + kept_texts
        occupied = {d.get("slot") for d in items if d.get("slot") and d.get("type") not in ("cross", "pin")}
        visual_idx = {
            d.get("slot") for d in items
            if d.get("type") in ("asset", "photo", "state_swap", "photo_popout", "color_wipe", "assembly")
            and d.get("slot")
        }
        keep = []
        for d in items:
            dtype = d.get("type")
            if dtype in ("arrow", "string", "loops"):
                if not ({d.get("from"), d.get("to")} <= visual_idx):
                    continue
            elif dtype in ("fly", "rule"):
                if not ({d.get("from"), d.get("to")} <= occupied):
                    continue
            elif dtype == "pin":
                tgt = d.get("target")
                if tgt and tgt not in occupied and tgt not in slots:
                    continue
                sh = self.slot_shots.get(tgt) if tgt else None
                lab = (_short_label(sh) if sh else None) or self._kw()
                if lab:
                    d["label"] = self._case(lab)
                else:
                    d.pop("label", None)
            elif dtype == "cross":
                if d.get("slot") and d["slot"] not in occupied:
                    continue
            keep.append(d)
        for d in keep:
            for k in ("at", "reveal", "swap_at"):
                if isinstance(d.get(k), str) and d[k].startswith("WORD"):
                    cue = self._resolve_placeholder_at(d[k])
                    if cue:
                        d[k] = cue
                    else:
                        d.pop(k, None)
        self.items = spoken_order(keep, c["text"])
        self.leftover = cut_pool + scene_pool
        self.occupied = occupied

    def _text(self, d):
        t, c = d.get("type"), self.c
        if t in ("title", "quote"):
            txt = _phrase(c["text"], self.maxw.get("title", 5))
            if not txt:
                return None
            d["text"] = self._case(txt)
            d.pop("sub", None)
            words = _words(txt)
            c["used_words"].update(words)
            d["at"] = _cue_word(words[0]) if words else d.get("at")
            return d
        if t == "redact":
            txt = _phrase(c["text"], self.maxw.get("title", 6), accent=False)
            if not txt:
                return None
            d["text"] = txt.upper()
            words = _words(txt)
            c["used_words"].update(words)
            d["at"] = _cue_word(words[0])                    # the bar lands as the phrase starts ...
            if len(words) > 1:
                d["reveal"] = _cue_word(words[-1])           # ... and slides away on its last spoken word
            else:
                d.pop("reveal", None)
            return d
        if t == "highlight_sweep":
            words = _words(c["text"])
            if len(words) < 3:
                return None
            d["text"] = " ".join(words[:12])
            d["highlight"] = (_content_words(c["text"]) or words)[0]
            d.pop("source", None)
            return d
        if t in ("counter", "bigtext"):
            if not c["numbers"]:
                return None
            num = c["numbers"].pop(0)
            if t == "counter":
                year = isinstance(num["value"], int) and 1000 <= num["value"] <= 2100 and not num["pct"] and not num.get("prefix")
                d["to"] = num["value"]
                if year:
                    d["from"] = num["value"]                  # a year is shown, never counted up from 0
                d.pop("value", None)
                d["suffix"] = "%" if num["pct"] else (num.get("suffix") or "")
                if self.style == "arcade":
                    d["prefix"] = "YEAR " if year else (num.get("prefix") or d.get("prefix", ""))
                elif num.get("prefix"):
                    d["prefix"] = num["prefix"]
                else:
                    d.pop("prefix", None)
                d["plain"] = True
            else:
                d["text"] = self._fmt_num(num)
            d["at"] = _cue_word(num.get("word")) or d.get("at")
            return d
        if t == "spline_chart":
            nums = c["numbers"]
            if not nums:
                return None
            if len(nums) >= 2:
                used = nums[:6]
                d["points"] = [n["value"] for n in used]
                d["labels"] = [self._case(n.get("label") or f"P{i + 1}") for i, n in enumerate(used)]
                first = used[0]
                c["numbers"] = nums[len(used):]
            else:
                first = nums.pop(0)
                v = first["value"]
                if not isinstance(v, (int, float)) or v <= 0:
                    return None
                pts = [v * 0.16, v * 0.36, v * 0.68, v]
                d["points"] = [int(round(x)) if isinstance(v, int) else round(x, 2) for x in pts]
                lbl_end = self._case(first.get("label") or "NOW")
                d["labels"] = ["Start", "Mid", "Late", lbl_end]
            title_txt = _phrase(c["text"], 4, accent=False)
            if title_txt:
                d["title"] = self._case(title_txt)
            if first.get("prefix"):
                d["prefix"] = first["prefix"]
            elif "prefix" in d and not any(n.get("prefix") for n in ([first])):
                d.pop("prefix", None)
            if first.get("pct"):
                d["suffix"] = "%"
            elif first.get("suffix"):
                d["suffix"] = first["suffix"]
            else:
                d.pop("suffix", None)
            d["at"] = _cue_word(first.get("word")) or d.get("at")
            return d
        if t == "calc_card":
            nums = c["numbers"]
            if not nums:
                return None
            first_num = nums[0]
            title_txt = _phrase(c["text"], 3, accent=False)
            if title_txt:
                d["title"] = self._case(title_txt)
            if len(nums) >= 3:
                row_nums = nums[:2]
                tot = nums[2]
                d["rows"] = [
                    {"label": self._case(n.get("label") or f"Item {i + 1}"), "value": self._fmt_num(n)}
                    for i, n in enumerate(row_nums)
                ]
                d["total_label"] = self._case(tot.get("label") or d.get("total_label") or "TOTAL")
                d["total_val"] = self._fmt_num(tot)
                c["numbers"] = nums[3:]
            elif len(nums) == 2:
                d["rows"] = [
                    {"label": self._case(nums[0].get("label") or "Base"), "value": self._fmt_num(nums[0])},
                    {"label": self._case(nums[1].get("label") or "Net"), "value": self._fmt_num(nums[1])},
                ]
                d["total_label"] = self._case(nums[1].get("label") or "RESULT")
                d["total_val"] = self._fmt_num(nums[1])
                c["numbers"] = []
            else:
                n0 = nums.pop(0)
                d["rows"] = [{"label": self._case(n0.get("label") or "Amount"), "value": self._fmt_num(n0)}]
                d["total_label"] = self._case(n0.get("label") or "TOTAL")
                d["total_val"] = self._fmt_num(n0)
            d["at"] = _cue_word(first_num.get("word")) or self._next_cue() or d.get("at")
            return d
        if t == "kpi_ring":
            if not c["numbers"]:
                return None
            num = c["numbers"].pop(0)
            v = num["value"]
            pct = max(1, min(100, v)) if (num["pct"] or (isinstance(v, (int, float)) and 0 < v <= 100)) else 72
            d["value"] = pct
            d["value_pct"] = pct
            d["display_val"] = self._fmt_num(num)
            lbl = num.get("label") or _phrase(c["text"], 2, accent=False) or d.get("label") or "METRIC"
            d["label"] = self._case(lbl)
            d["at"] = _cue_word(num.get("word")) or d.get("at")
            return d
        if t == "metric_bar":
            if not c["numbers"]:
                return None
            num = c["numbers"].pop(0)
            v = num["value"]
            max_v = 100 if (num["pct"] or (isinstance(v, (int, float)) and 0 <= v <= 100)) else max(float(v) * 1.25, 1.0)
            d["value"] = v
            if "to" in d:
                d["to"] = v
            d["max"] = int(max_v) if float(max_v).is_integer() else round(max_v, 1)
            d["suffix"] = "%" if num["pct"] else (num.get("suffix") or "")
            lbl = num.get("label") or _phrase(c["text"], 3, accent=False) or d.get("label") or "LEVEL"
            d["label"] = self._case(lbl)
            d["at"] = _cue_word(num.get("word")) or d.get("at")
            return d
        if t == "hp_bar":
            lbl = _phrase(c["text"], 2, accent=False)
            if c["numbers"]:
                num = c["numbers"].pop(0)
                v = num["value"]
                max_v = 100 if (num["pct"] or (isinstance(v, (int, float)) and 0 <= v <= 100)) else max(int(v), 1)
                d["to"] = v
                d["max"] = max_v
                if num.get("label"):
                    lbl = num["label"]
                d["at"] = _cue_word(num.get("word")) or d.get("at")
            else:
                d["at"] = self._next_cue() or d.get("at")
            if lbl:
                d["label"] = self._case(lbl)
            return d
        if t in ("bento_card", "stat_card"):
            if not c["numbers"]:
                return None
            num = c["numbers"].pop(0)
            v = num["value"]
            d["value"] = self._fmt_num(num)
            lbl = num.get("label") or _phrase(c["text"], 3, accent=False) or d.get("title") or "STAT"
            d["title"] = self._case(lbl)
            sub_txt = _phrase(c["text"], 5, accent=False)
            if sub_txt:
                d["sub"] = sub_txt
            else:
                d.pop("sub", None)
            if num["pct"] or (isinstance(v, (int, float)) and 0 < v <= 100):
                d["progress"] = round(max(0.12, min(0.96, float(v) / 100.0)), 2)
            else:
                d["progress"] = 0.72
            d.pop("delta", None)
            d["at"] = _cue_word(num.get("word")) or d.get("at")
            return d
        if t in ("clock", "clocks"):
            hm = re.search(r"\b(\d{1,2}):(\d{2})\b", str(c["text"] or ""))
            lbl = None
            cue_w = None
            if hm:
                hr, mn = int(hm.group(1)) % 12 or 12, int(hm.group(2)) % 60
                if "hour" in d:
                    d["hour"], d["minute"] = hr, mn
                else:
                    d["hours"], d["minutes"] = hr, mn
                lbl = f"{hr}:{mn:02d}"
                cue_w = hm.group(1)
            elif c["numbers"]:
                num = c["numbers"].pop(0)
                lbl = f"{self._fmt_num(num)} {num['label']}".strip() if num.get("label") else self._fmt_num(num)
                cue_w = num.get("word")
                if isinstance(num["value"], (int, float)) and 1 <= num["value"] <= 12:
                    if "hour" in d:
                        d["hour"] = int(num["value"])
                    else:
                        d["hours"] = int(num["value"])
            else:
                lbl = _phrase(c["text"], 3, accent=False)
                cue_w = self._next_cue()
            if lbl:
                d["label"] = self._case(lbl)
            if cue_w:
                d["at"] = _cue_word(cue_w)
            return d
        if t == "pie":
            nums = c["numbers"]
            if not nums:
                return None
            if "slices" in d and len(nums) >= 2:
                pal = ["accent3", "accent", "accent2", "muted"]
                d["slices"] = [
                    {
                        "label": self._case(n.get("label") or n["raw"]),
                        "value": n["value"],
                        "color": pal[i % len(pal)],
                    }
                    for i, n in enumerate(nums[:4])
                ]
                first = nums[0]
                d["value"] = first["value"]
                d["max"] = sum(n["value"] for n in nums[:4]) or 100
                c["numbers"] = nums[4:]
                d["at"] = _cue_word(first.get("word")) or d.get("at")
            else:
                num = nums.pop(0)
                v = num["value"]
                pct = max(5, min(95, v)) if (num["pct"] or (isinstance(v, (int, float)) and 0 < v <= 100)) else 65
                d["pct"] = pct
                if "value" in d:
                    d["value"] = pct
                lbl = num.get("label") or _phrase(c["text"], 2, accent=False) or d.get("label") or "SHARE"
                d["label"] = self._case(lbl)
                d.pop("slices", None)
                d["at"] = _cue_word(num.get("word")) or d.get("at")
            return d
        if t == "tiles":
            if c["numbers"]:
                num = c["numbers"].pop(0)
                v = num["value"]
                cnt = int(d.get("count", 24))
                if isinstance(v, (int, float)) and 1 <= v <= cnt:
                    d["highlight"] = int(v)
                elif num["pct"] and isinstance(v, (int, float)):
                    d["highlight"] = max(1, min(cnt, int(round(cnt * v / 100.0))))
                d["at"] = _cue_word(num.get("word")) or d.get("at")
            else:
                d["at"] = self._next_cue() or d.get("at")
            return d
        if t == "comic_burst":
            w = self._kw()
            if w:
                d["text"] = self._case(w.upper() if self.upper else f"{w}!")
                d["at"] = _cue_word(w)
            elif d.get("text"):
                d["at"] = self._next_cue() or d.get("at")
            else:
                return None
            return d
        if t == "list":
            raw_clauses = [x.strip() for x in re.split(r"[,;:—–।॥?!]|\b(?:and|or)\b|और|या", str(c["text"] or "")) if x.strip()]
            pts = []
            for cl in raw_clauses:
                ws = _words(cl)
                if len(ws) >= 2:
                    pts.append(" ".join(ws[:5]))
            if len(pts) < 2:
                cw = _content_words(c["text"])
                if len(cw) < 4:
                    return None
                step = max(2, len(cw) // 3)
                pts = [" ".join(cw[k:k + step]) for k in range(0, min(len(cw), step * 3), step)]
            items_out = []
            for idx_p, pt in enumerate(pts[:4], 1):
                fw = _words(pt)
                entry = {"text": f"{idx_p:02d}   {self._case(pt)}"}
                if fw:
                    entry["at"] = _cue_word(fw[0])
                items_out.append(entry)
            if len(items_out) < 2:
                return None
            d["items"] = items_out
            return d
        if t in ("camcorder_hud", "iris_spotlight"):
            if t == "camcorder_hud" and c["numbers"]:
                yr = next((n for n in c["numbers"] if isinstance(n["value"], int) and 1900 <= n["value"] <= 2099), None)
                if yr:
                    d["sub"] = f"SP // {yr['value']}"
            at_res = self._resolve_placeholder_at(d.get("at"))
            if at_res:
                d["at"] = at_res
            else:
                d.pop("at", None)
            return d
        if t == "chart":
            nums = c["numbers"]
            if len(nums) < 2:
                return None
            d["rows"] = [
                {
                    "label": n.get("label") or n["raw"],
                    "value": n["value"],
                    **({"at": _cue_word(n["word"])} if n.get("word") else {}),
                }
                for n in nums[:4]
            ]
            if not all(n["pct"] for n in nums[:4]):
                d.pop("suffix", None)
            c["numbers"] = []
            return d
        if t == "timeline":
            nums = c["numbers"]
            if len(nums) < 2:
                return None
            d["points"] = [
                {
                    "label": n["raw"],
                    "text": n.get("label", ""),
                    **({"at": _cue_word(n["word"])} if n.get("word") else {}),
                }
                for n in nums[:5]
            ]
            c["numbers"] = []
            return d
        if t in ("keyword", "note", "ransom", "speech_bubble", "thought_bubble", "callout"):
            if t == "callout":
                txt = _phrase(c["text"], 3, accent=False) or self._kw()
                if not txt:
                    return None
                d["text"] = self._case(txt)
                d.setdefault("point", [0.5, 0.45])
                fw = _words(txt)
                c["used_words"].update(fw)
                d["at"] = _cue_word(fw[0]) if fw else d.get("at")
                return d
            if t in ("speech_bubble", "thought_bubble"):
                max_b = self.maxw.get("speech_bubble", 5)
                txt = _phrase(c["text"], max_b, accent=False)
                if not txt:
                    w = self._kw()
                    if not w:
                        return None
                    more = [x for x in _content_words(c["text"]) if x != w][:max(0, max_b - 1)]
                    txt = " ".join([w] + more[:2])
                fw = _words(txt)
                c["used_words"].update(fw)
                d["text"] = self._case(txt)
                d["at"] = _cue_word(fw[0]) if fw else d.get("at")
                return d
            if t == "keyword" and d.get("box") in PHRASE_BOXES:
                box_name = d["box"]
                lim = 6 if box_name in _LONG_PHRASE_BOXES else 4
                max_kw = self.maxw.get("keyword")
                if isinstance(max_kw, int) and max_kw >= 3:
                    lim = min(lim, max_kw) if box_name not in _LONG_PHRASE_BOXES else max(lim, max_kw)
                txt = _phrase(c["text"], lim, accent=False)
                if not txt:
                    txt = self._kw()
                if not txt:
                    return None
                fw = _words(txt)
                c["used_words"].update(fw)
                d["text"] = self._case(txt)
                d["at"] = _cue_word(fw[0]) if fw else d.get("at")
                return d
            w = self._kw()
            if not w:
                return None
            d["text"] = self._case(w.upper() if t == "ransom" else w)
            d["at"] = _cue_word(w.split()[0])             # the keyword appears ON the word that says it
            return d
        if t == "lower_third":
            person = next((s for s in c["assets"] + c["scenes"] if PERSON_HINTS.search(str(s.get("subject", "")))), None)
            lab = _short_label(person) if person else None
            if not lab:
                return None
            d["text"] = self._case(lab)
            d.pop("sub", None)
            return d
        if t == "kicker":
            k = c.get("kicker")
            if not k:
                return None
            d["text"] = k
            return d
        if t == "stamp":
            txt = str(d.get("text", "")).strip().upper()
            if not txt or txt not in SAFE_STAMPS:
                w = self._kw()
                if not w:
                    return None
                d["text"] = w.upper()
                d["at"] = _cue_word(w)
            else:
                at_res = self._resolve_placeholder_at(d.get("at"))
                if at_res:
                    d["at"] = at_res
                else:
                    d.pop("at", None)
            return d
        return None


def spoken_order(items, text):
    """The engine resolves word cues FORWARD from the previous one, so items must be listed in the order their
    words are spoken (else a later word sends an earlier one back to a previous line). Backdrops stay first."""
    words = [PUNCT_CLEAN(w) for w in _words(text)]

    def pos(d, fallback):
        cue = str(d.get("at") or "")
        cue = PUNCT_CLEAN(cue[2:] if cue.startswith("w:") else cue)
        if not cue:
            return fallback
        for i, w in enumerate(words):
            if w == cue or (len(cue) >= 3 and cue in w):
                return i
        return fallback
    keyed, last = [], -1.0
    for n, d in enumerate(items):
        if d.get("type") in ("block", "bigtext", "camcorder_hud", "iris_spotlight") and not d.get("at"):
            keyed.append(((-1, n), d))
            continue
        p = pos(d, last + 0.01)
        last = p
        keyed.append(((p, n), d))
    return [d for _, d in sorted(keyed, key=lambda x: x[0])]


def PUNCT_CLEAN(w):
    return _PUNCT.sub("", str(w or "")).strip().lower()


def _line_ctx(text, line_assets, line_scenes, tags, kicker):
    nums = _numbers(text)
    words = _words(text)
    for n in nums:                       # the spoken word carrying the number = its cue; the word before = its label
        pos = len(_words(text[:n["start"]]))
        if not n.get("word"):
            n["word"] = words[pos] if pos < len(words) else None
        prev = [w for w in words[max(0, pos - 2):pos] if w.lower() not in _STOP]
        n["label"] = prev[-1] if prev else None
    image_cues = {s.get("cue") for s in line_assets + line_scenes if s.get("cue")}
    kw = [w for w in _content_words(text) if w not in image_cues and not w.replace(",", "").replace(".", "").isdigit()]
    kw.sort(key=len, reverse=True)
    cues = [w for w in _content_words(text) if w not in image_cues]
    return {
        "text": text, "assets": line_assets, "scenes": line_scenes, "numbers": nums,
        "keywords": kw, "cues": cues, "used_words": set(), "tags": tags, "kicker": kicker,
    }


def _recipe_needs_number(r):
    return any(
        d.get("type") in (
            "counter", "bigtext", "chart", "spline_chart", "calc_card",
            "kpi_ring", "metric_bar", "pie", "bento_card", "stat_card",
        )
        for d in r.get("items", [])
    )


def choose_scene(styles, layouts, style, aspect, recipes, tags, ctx_args, history):
    """Best recipe for this line: tag priority first, then how many of the line's images it shows,
    then variety (never the same recipe / layout as the previous scene, least-used first)."""
    best = None
    for rank, (name, r) in enumerate(recipes):
        r_tags = r.get("use_for") or []
        tag_rank = min((tags.index(t) for t in r_tags if t in tags), default=len(tags) + 1)
        r2 = dict(r, _needs_number=_recipe_needs_number(r))
        if r2["_needs_number"] and "number" not in tags:
            continue
        f = _Fill(styles, layouts, style, aspect, r2, _line_ctx(*ctx_args))
        if not f.ok:
            continue
        n_imgs = len(ctx_args[1]) + len(ctx_args[2])
        unshown = n_imgs - f.placed
        same_prev = history and (history[-1][0] == name or history[-1][1] == r["layout"])
        used = sum(1 for h in history if h[0] == name)
        # 1st: every image made for this line is on screen; 2nd: the beat type; then variety
        score = (unshown > 0, tag_rank, unshown, bool(same_prev), used, rank)
        if best is None or score < best[0]:
            best = (score, name, r, f)
    return best


def _is_vox_style(style: str, canon_style: str) -> bool:
    return (
        canon_style in ("vox", "documentary", "box")
        or str(style or "").strip().lower() in (
            "vox", "documentary", "box", "vox_documentary", "vox_3d",
            "box_paper", "box_style", "paper", "collage", "diorama",
        )
    )


def _vox_diorama_recipes(raw_recipes: list[tuple[str, dict]]) -> list[tuple[str, dict]]:
    """Restrict Vox/Box strictly to the 8 pure `diorama_3d` recipes (NEVER legacy dummy/void recipes)."""
    by_name = {k: r for k, r in raw_recipes if k in _VOX_DIORAMA_RECIPE_SET}
    out: list[tuple[str, dict]] = []
    for k in VOX_DIORAMA_RECIPES:
        base = dict(_VOX_PURE_DIORAMA_SPECS[k])
        if k in by_name:
            src_r = by_name[k]
            if src_r.get("use_for"):
                base["use_for"] = list(src_r["use_for"])
            if src_r.get("transition"):
                base["transition"] = src_r["transition"]
            if src_r.get("look_preset") or src_r.get("preset"):
                base["look_preset"] = src_r.get("look_preset") or src_r.get("preset")
            if isinstance(src_r.get("diorama_3d"), dict):
                base["diorama_3d"] = json.loads(json.dumps(src_r["diorama_3d"], ensure_ascii=False))
        out.append((k, base))
    return out


def _pick_vox_diorama_recipe(
    vox_recipes: list[tuple[str, dict]],
    tags: list[str],
    history: list[tuple],
    vox_mode: str,
    idx: int,
) -> tuple[str, dict]:
    """Choose the best pure `diorama_3d` recipe for this Vox/Box beat (zero consecutive recipe repeats)."""
    best = None
    for rank, (name, rec) in enumerate(vox_recipes):
        r_tags = rec.get("use_for") or []
        tag_rank = min((tags.index(t) for t in r_tags if t in tags), default=len(tags) + 1)
        rec_mode = str(rec.get("diorama_mode") or "white")
        mode_pen = 0 if (vox_mode == "mix" or rec_mode == vox_mode) else 1
        same_prev = bool(history and history[-1][0] == name)
        used = sum(1 for h in history if h[0] == name)
        score = (mode_pen, tag_rank, same_prev, used, (rank + idx) % len(vox_recipes))
        if best is None or score < best[0]:
            best = (score, name, rec)
    assert best is not None
    return best[1], best[2]


def _build_diorama_stops_for_move(move_kind: str, mid_cue: str | None = None) -> tuple[str, list[dict]]:
    """Build 3-stop voice-locked diorama choreography for any of the 6 cinematic 3D moves."""
    mv = "road_pan" if move_kind == "pan_2stop" else move_kind
    if mv == "dolly_in":
        mid_st: dict = {"x": 0.01, "y": 0.0, "z": 1.06, "yaw": 0.3, "pitch": 0.1, "hold": 0.06, "ease": "ae_ease"}
        stops = [
            {"t": 0.0, "x": -0.05, "y": 0.01, "z": 0.98, "yaw": -1.3, "pitch": 0.4, "ease": "ae_ease"},
            mid_st,
            {"t": 1.0, "x": 0.05, "y": -0.01, "z": 1.13, "yaw": 1.5, "pitch": -0.3, "ease": "ae_ease"},
        ]
    elif mv == "yaw_orbit":
        mid_st = {"x": 0.0, "y": -0.01, "z": 1.07, "yaw": 0.1, "pitch": 0.0, "hold": 0.06, "ease": "ae_ease"}
        stops = [
            {"t": 0.0, "x": 0.06, "y": 0.0, "z": 1.02, "yaw": -3.0, "pitch": 0.4, "ease": "ae_ease"},
            mid_st,
            {"t": 1.0, "x": -0.06, "y": 0.0, "z": 1.11, "yaw": 3.0, "pitch": -0.4, "ease": "ae_ease"},
        ]
    elif mv == "road_pan":
        mid_st = {"x": 0.02, "y": -0.01, "z": 1.06, "yaw": 0.4, "pitch": 0.0, "hold": 0.08, "ease": "ae_ease"}
        stops = [
            {"t": 0.0, "x": -0.20, "y": 0.0, "z": 1.02, "yaw": -1.8, "pitch": 0.2, "hold": 0.05, "ease": "ae_ease"},
            mid_st,
            {"t": 1.0, "x": 0.20, "y": 0.0, "z": 1.09, "yaw": 1.8, "pitch": -0.2, "ease": "ae_ease"},
        ]
    elif mv == "pull_reveal":
        mid_st = {"x": 0.0, "y": 0.0, "z": 1.05, "yaw": 0.2, "pitch": 0.0, "hold": 0.06, "ease": "ae_ease"}
        stops = [
            {"t": 0.0, "x": 0.04, "y": -0.01, "z": 1.14, "yaw": 2.0, "pitch": -0.3, "ease": "ae_ease"},
            mid_st,
            {"t": 1.0, "x": -0.04, "y": 0.01, "z": 0.97, "yaw": -1.6, "pitch": 0.3, "ease": "ae_ease"},
        ]
    elif mv == "low_sweep":
        mid_st = {"x": 0.0, "y": 0.0, "z": 1.07, "yaw": -0.2, "pitch": 0.2, "hold": 0.06, "ease": "ae_ease"}
        stops = [
            {"t": 0.0, "x": 0.10, "y": 0.03, "z": 1.01, "yaw": 1.6, "pitch": 1.2, "ease": "ae_ease"},
            mid_st,
            {"t": 1.0, "x": -0.10, "y": -0.02, "z": 1.12, "yaw": -1.8, "pitch": -0.8, "ease": "ae_ease"},
        ]
    else:
        mv = "horizon_drift"
        mid_st = {"x": 0.0, "y": 0.0, "z": 1.05, "yaw": 0.0, "pitch": 0.0, "hold": 0.06, "ease": "ae_ease"}
        stops = [
            {"t": 0.0, "x": 0.16, "y": -0.01, "z": 1.01, "yaw": 1.4, "pitch": 0.2, "ease": "ae_ease"},
            mid_st,
            {"t": 1.0, "x": -0.16, "y": 0.01, "z": 1.08, "yaw": -1.5, "pitch": -0.2, "ease": "ae_ease"},
        ]
    if mid_cue:
        mid_st["at"] = mid_cue
    else:
        mid_st["t"] = 0.54
    return mv, stops


def _ae_pick_distinct(bank, recent, cursor):
    """Select next item from `bank` avoiding the last 2 items (no repeats, no A-B-A ping-pong)."""
    n = len(bank)
    recent2 = set(recent[-2:])
    for off in range(n):
        cand = bank[(cursor + off) % n]
        if cand not in recent2:
            return cand, cursor + off + 1
    prev = recent[-1] if recent else None
    for off in range(n):
        cand = bank[(cursor + off) % n]
        if cand != prev:
            return cand, cursor + off + 1
    return bank[cursor % n], cursor + 1


def _enforce_zero_repeat_scenes(scenes: list[dict], canon_style: str, aspect: str = "16:9", layouts_mod=None) -> None:
    """Global Zero-Repetition Anti-Boring Post-Pass for auto_edit (ALL 6 Styles):
    Guarantees 0% consecutive transition repeats, 0% consecutive camera/diorama-move repeats,
    0% consecutive layout repeats, and 0% consecutive entrance repeats."""
    if not scenes:
        return
    tr_bank = [x for x in (TRANSITION_ROTATION.get(canon_style) or TRANSITION_ROTATION["default"]) if x and x != "cut"]
    cam_bank = list(STYLE_CAMERA_ROTATION.get(canon_style) or CAMERA_ROTATION)
    ent_bank = list(STYLE_ENTER_ROTATION.get(canon_style) or STYLE_ENTER_ROTATION["finance"])
    title_bank = list(TITLE_ENTER_ROTATION.get(canon_style) or TITLE_ENTER_ROTATION["default"])
    tab = layouts_mod.table(aspect)[0] if layouts_mod is not None else {}

    recent_tr: list[str] = []
    tr_cur = 0
    recent_cam: list[str] = []
    cam_cur = 0
    recent_d3: list[str] = []
    d3_cur = 0
    recent_primary_ent: list[str] = []
    ent_cur = 0
    title_cur = 0
    big_cur = 0
    prev_layout: str | None = None

    for idx, sc in enumerate(scenes):
        # 1. Transitions: scene 0 = "cut", scenes 1..N-1 zero consecutive repeats & anti-ping-pong
        if idx == 0:
            sc["transition"] = "cut"
        else:
            tr_raw = str(sc.get("transition") or "").strip().lower()
            bad_cut = (tr_raw == "cut" and (canon_style != "stickman" or (recent_tr and recent_tr[-1] == "cut")))
            if (not tr_raw) or bad_cut or (tr_raw in recent_tr[-2:]):
                new_tr, tr_cur = _ae_pick_distinct(tr_bank, recent_tr, tr_cur)
                sc["transition"] = new_tr
                tr_raw = new_tr
            recent_tr.append(tr_raw)

        # 2. Cameras & Diorama 3D Camera Moves: zero back-to-back repeats
        d3 = sc.get("diorama_3d") if isinstance(sc.get("diorama_3d"), dict) else None
        if d3 is not None or str(sc.get("camera") or "").strip().lower() == "diorama_3d":
            if d3 is None:
                d3 = sc.setdefault("diorama_3d", {"enabled": True, "diorama": True})
            mv_raw = str(d3.get("camera_move") or "").strip().lower()
            if mv_raw == "pan_2stop":
                mv_raw = "road_pan"
                d3["camera_move"] = mv_raw
            if (not mv_raw) or (mv_raw in recent_d3[-2:]):
                new_mv, d3_cur = _ae_pick_distinct(DIORAMA_MOVES, recent_d3, d3_cur)
                mid_at = None
                for st_s in (d3.get("stops") or []):
                    if isinstance(st_s, dict) and st_s.get("at") is not None:
                        mid_at = str(st_s["at"])
                        break
                new_mv, new_stops = _build_diorama_stops_for_move(new_mv, mid_cue=mid_at)
                d3["camera_move"] = new_mv
                d3["stops"] = new_stops
                mv_raw = new_mv
            recent_d3.append(mv_raw)
        else:
            cam_raw = str(sc.get("camera") or "").strip().lower()
            if (not cam_raw) or (cam_raw == "still" and not sc.get("lock_camera")) or (cam_raw in recent_cam[-2:]):
                new_cam, cam_cur = _ae_pick_distinct(cam_bank, recent_cam, cam_cur)
                sc["camera"] = new_cam
                cam_raw = new_cam
            recent_cam.append(cam_raw)

        # 3. Layouts: zero consecutive layout repeats (safely remapping slots to valid target slots)
        lay = str(sc.get("layout") or "hero")
        items = sc.get("items") or []
        if prev_layout and lay == prev_layout:
            if d3 is not None:
                alt_lay = next((x for x in ("diorama_stage", "date_milestone", "free") if x != prev_layout), "date_milestone")
                sc["layout"] = alt_lay
                lay = alt_lay
            elif not items and lay in ("clean", "free", "cinematic_full"):
                alt_lay = "free" if lay == "clean" else "clean"
                sc["layout"] = alt_lay
                lay = alt_lay
            elif tab:
                req_slots = {str(it["slot"]) for it in items if isinstance(it, dict) and it.get("slot") and it["slot"] != "auto"}
                cand_layouts = [
                    k for k in (
                        [f"{canon_style}.{ln}" for ln in ("hero", "hero_r", "duo", "focus", "split", "trio")]
                        + ["hero", "hero_r", "duo", "focus", "split", "trio", "free", "clean"]
                    )
                    if k in tab and k != prev_layout and k != f"{canon_style}.{prev_layout}"
                ]
                # Prefer a layout that already contains every required slot; otherwise pick a spacious layout and remap cleanly
                chosen_lay = next((k for k in cand_layouts if req_slots <= set(tab[k].keys())), None)
                if chosen_lay is None and cand_layouts:
                    chosen_lay = cand_layouts[idx % len(cand_layouts)]
                if chosen_lay:
                    valid_sl = set(tab[chosen_lay].keys())
                    used_sl: set[str] = set()
                    spacious = [s for s in ("center", "right", "left", "a", "b", "c", "band", "r2", "l1", "r1") if s in valid_sl]
                    for it in items:
                        if not isinstance(it, dict):
                            continue
                        itype = str(it.get("type") or "").strip().lower()
                        if itype in ("arrow", "string", "loops", "fly", "rule"):
                            continue
                        cur_sl = it.get("slot")
                        if cur_sl and cur_sl in valid_sl and cur_sl not in used_sl:
                            used_sl.add(cur_sl)
                            continue
                        if itype in ("title", "quote", "manifesto_stack") and "title" in valid_sl and "title" not in used_sl:
                            it["slot"] = "title"
                        elif itype == "kicker" and "tag" in valid_sl and "tag" not in used_sl:
                            it["slot"] = "tag"
                        else:
                            avail = [s for s in spacious if s not in used_sl]
                            if avail:
                                it["slot"] = avail[0]
                            else:
                                it.pop("slot", None)
                        if it.get("slot"):
                            used_sl.add(it["slot"])
                    sc["layout"] = chosen_lay
                    lay = chosen_lay
        prev_layout = lay

        # 4. Item entrances: zero consecutive primary-item repeats AND zero sibling repeats within scene
        scene_prev_ent: str | None = None
        primary_done = False
        for it in items:
            if not isinstance(it, dict):
                continue
            itype = str(it.get("type") or "").strip().lower()
            if not itype or itype in _AE_NO_ENTER_TYPES:
                continue
            if itype == "keyword" and it.get("box") in ("kraft_tape", "manifesto_stack"):
                continue
            if itype in ("title", "quote") and (
                it.get("box") == "manifesto_stack"
                or it.get("enter") == "manifesto_stack"
                or it.get("anim") == "manifesto_stack"
            ):
                continue
            is_title_like = (itype in ("title", "quote") and it.get("box") not in ("strip", "manifesto_stack"))
            raw_ent = str(it.get("enter") or "").strip()
            if is_title_like and raw_ent and raw_ent not in ("blur_reveal", "word_pop", "mask", "char_reveal", "laser_reveal"):
                raw_ent = ""
            avoid = list(recent_primary_ent[-2:])
            if scene_prev_ent:
                avoid.append(scene_prev_ent)
            need_pick = (not raw_ent) or (
                (not primary_done and raw_ent in recent_primary_ent[-2:])
                or (primary_done and scene_prev_ent and raw_ent == scene_prev_ent)
            )
            if need_pick and not it.get("lock_enter"):
                if is_title_like:
                    chosen_e, title_cur = _ae_pick_distinct(title_bank, avoid, title_cur)
                elif itype == "bigtext":
                    chosen_e, big_cur = _ae_pick_distinct(BIGTEXT_ENTER_ROTATION, avoid, big_cur)
                else:
                    chosen_e, ent_cur = _ae_pick_distinct(ent_bank, avoid, ent_cur)
                it["enter"] = chosen_e
                raw_ent = chosen_e
            scene_prev_ent = raw_ent
            if not primary_done:
                recent_primary_ent.append(raw_ent)
                primary_done = True


def _build_vox_diorama_scene(
    idx: int,
    lid: str,
    ltext: str,
    recipe_name: str,
    recipe: dict,
    vox_mode: str,
    line_scenes: list[dict],
    line_assets: list[dict],
    all_shots: list[dict],
) -> dict:
    """Build a 100% full-bleed multi-plane `diorama_3d` scene for Vox/Box (zero dummy shapes or voids)."""
    # Resolve scene mode respecting project-level vox_mode (white | dark | mix)
    if vox_mode in ("white", "dark"):
        sc_mode = vox_mode
    else:
        sc_mode = str(recipe.get("diorama_mode") or ("dark" if idx % 3 == 2 else ("mix" if idx % 3 == 1 else "white")))

    # Partition available shots cleanly into horizon / landmark / signboard / hero / foreground planes
    pool = [s for s in (line_assets + line_scenes) if str(s.get("ref_type") or "") not in ("style", "character")]
    shared_pool = [s for s in all_shots if str(s.get("ref_type") or "") not in ("style", "character")]

    def _find_by(shots_list: list[dict], pat: str, used_names: set[str]) -> dict | None:
        rx = re.compile(pat, re.I)
        for s in shots_list:
            nm = str(s.get("name") or "")
            if not nm or nm in used_names:
                continue
            blob = f"{nm} {s.get('archetype', '')} {s.get('subject', '')}"
            if rx.search(blob):
                used_names.add(nm)
                return s
        return None

    used_names: set[str] = set()
    horizon_s = (
        _find_by(pool, r"horizon|skyline|mountain|ridge", used_names)
        or _find_by(shared_pool, r"horizon_night" if sc_mode == "dark" else r"horizon_day", used_names)
        or _find_by(shared_pool, r"horizon|skyline|mountain|ridge", used_names)
    )
    fg_s = (
        _find_by(pool, r"fg_|foliage|tree|pillar|branch", used_names)
        or _find_by(shared_pool, r"fg_pillar" if idx % 2 == 1 else r"fg_foliage", used_names)
        or _find_by(shared_pool, r"fg_|foliage|tree|pillar|branch", used_names)
    )
    sign_s = _find_by(pool, r"sign|signboard|milestone|post", used_names)
    landmark_s = (
        _find_by(pool, r"landmark|building|facade|factory|tower|pavilion|palace|hall|monument", used_names)
        or next((s for s in line_scenes if s.get("name") and s["name"] not in used_names and str(s.get("ref_type") or "") != "style"), None)
    )
    if landmark_s and landmark_s.get("name"):
        used_names.add(str(landmark_s["name"]))
    hero_s = (
        _find_by(pool, r"hero|vehicle|portrait|car|engineer|artifact", used_names)
        or next((s for s in pool if s.get("name") and s["name"] not in used_names), None)
        or next((s for s in shared_pool if s.get("name") and s["name"] not in used_names), None)
    )
    if hero_s and hero_s.get("name"):
        used_names.add(str(hero_s["name"]))

    move_kind = str(recipe.get("camera_move") or DIORAMA_MOVES[idx % len(DIORAMA_MOVES)])
    mid = _mid_word_cue(ltext)
    move_kind, stops = _build_diorama_stops_for_move(move_kind, mid_cue=mid)
    is_pan = move_kind in ("road_pan", "horizon_drift", "pan_2stop")

    layers: list[dict] = [
        {"src": "procedural_clouds", "z": 0.22, "drift_vx": 0.022, "y": 0.22, "h": 0.30},
    ]
    if horizon_s:
        layers.append({
            "src": horizon_s["name"], "z": 0.40, "x": 0.0, "y": 0.74, "h": 0.48,
            "tile_x": True, "tile": True, "ground_fade": True, "grade": "match_mode",
        })
    else:
        layers.append({"src": "procedural_mountains", "z": 0.40, "y": 0.74, "h": 0.36})

    if landmark_s:
        layers.append({
            "src": landmark_s["name"], "z": 0.68,
            "x": 0.14 if is_pan else (-0.05 if idx % 2 == 1 else 0.05),
            "y": 0.86, "h": 0.62, "ground_shadow": True, "grade": "match_mode",
        })
    if sign_s:
        layers.append({
            "src": sign_s["name"], "z": 0.84, "x": -0.34, "y": 0.88, "h": 0.26,
            "ground_shadow": True, "sway_deg": 0.7, "grade": "match_mode",
        })
    if hero_s:
        is_veh = bool(re.search(r"vehicle|car|truck|bus|train|ship|plane|car|कार|गाड़ी|वाहन", f"{hero_s.get('name', '')} {hero_s.get('subject', '')} {ltext}", re.I))
        h_layer: dict = {
            "src": hero_s["name"], "z": 1.00,
            "x": "track" if is_pan else (0.08 if sign_s else 0.0),
            "y": 0.90, "h": 0.44 if is_veh else 0.48,
            "hero": True, "ground_shadow": True, "grade": "match_mode",
        }
        if is_veh:
            h_layer["bob_px"] = 1.8
            h_layer["bob_hz"] = 3.0
        layers.append(h_layer)
    if fg_s:
        layers.append({
            "src": fg_s["name"], "z": 1.48, "x": -0.44 if idx % 2 == 1 else 0.44,
            "y": 0.98, "h": 0.58, "blur": 2.6, "sway_deg": 1.5, "grade": "match_mode",
        })

    # Strict minimal typography ONLY: at most ONE Z-sandwiched giant year/number/1-3 word anchor behind landmark/hero
    items: list[dict] = []
    nums = _numbers(ltext)
    yr = next((n for n in nums if isinstance(n["value"], int) and 1800 <= n["value"] <= 2099 and not n.get("pct") and not n.get("prefix")), None)
    anchor_txt = str(yr["value"]) if yr else (
        f"{nums[0].get('prefix', '')}{nums[0]['raw']}{'%' if nums[0].get('pct') else nums[0].get('suffix', '')}" if nums
        else (_phrase(ltext, 3, accent=False) or "")
    )
    if anchor_txt:
        items.append({
            "type": "bigtext",
            "text": anchor_txt,
            "z_plane": "behind",
            "slot": "back",
            "color": "accent2" if sc_mode == "dark" else "ink",
        })

    layout = ("diorama_stage", "date_milestone", "free")[idx % 3]
    vox_trans = TRANSITION_ROTATION["vox"]
    tr = "cut" if idx == 0 else vox_trans[idx % len(vox_trans)]
    d3_cfg: dict = {
        "enabled": True,
        "diorama": True,
        "mode": sc_mode,
        "camera_move": move_kind,
        "stops": stops,
        "layers": layers,
    }
    if sc_mode == "mix":
        d3_cfg["mix_at"] = 0.50
        d3_cfg["mix_span"] = 0.28
    return {
        "id": lid,
        "at": "@01" if idx == 0 else f"@{lid}",
        "bg": "vox_sky_dark" if sc_mode == "dark" else "vox_sky_white",
        "layout": layout,
        "look_preset": "vox_dark" if sc_mode == "dark" else ("vox_mix" if sc_mode == "mix" else "vox_white"),
        "camera": "diorama_3d",
        "transition": tr,
        "recipe": recipe_name,
        "diorama_3d": d3_cfg,
        "items": items,
    }


def build_auto_edit(shots_path="SHOTS.json", out_path="EDIT.json"):
    if not os.path.exists(shots_path):
        raise SystemExit(f"missing {shots_path}")
    with open(shots_path, encoding="utf-8") as f:
        spec = json.load(f)
    style = spec.get("style", "documentary")
    aspect = spec.get("aspect", "16:9")
    shots = spec.get("shots", [])
    lines = _load_lines()
    if not lines:
        lines = [{"id": f"{i + 1:02d}", "text": s.get("subject", "")} for i, s in enumerate(shots)]
    layouts, styles = _engine()
    if style not in styles.STYLES:
        raise SystemExit(f"unknown style {style!r} in {shots_path}")
    canon_style = styles.canonical(style)
    is_vox = _is_vox_style(style, canon_style)
    vox_mode = str(spec.get("vox_mode") or (spec.get("world") or {}).get("vox_mode") or "white").strip().lower()
    if vox_mode not in ("white", "dark", "mix"):
        vox_mode = "white"
    look = styles.get(style)["look"]
    motion = (styles.SPECS.get(style) or styles.SPECS.get(canon_style) or {}).get("MOTION", {})
    recipes = _vox_diorama_recipes(styles.recipes_for(style)) if is_vox else styles.recipes_for(style)

    final = _final_names()
    bg_shots, asset_shots = [], []
    for s in shots:
        kind = s.get("kind", "scene")
        if kind == "scene":
            bg_shots.append(s)
        elif kind == "asset":
            asset_shots.append(s)
        elif kind == "sheet":
            for it in s.get("items", []):
                asset_shots.append(dict(
                    it, kind="asset", line=it.get("line", s.get("line")), cue=it.get("cue", s.get("cue"))
                ))
    if final:   # only use shots that really became images (prompt_engine may have renamed / rejected some)
        bg_shots = [s for s in bg_shots if s.get("name") in final] or bg_shots
        asset_shots = [a for a in asset_shots if a.get("name") in final] or asset_shots

    line_order = [norm_line(ln.get("id", f"{i + 1:02d}")) for i, ln in enumerate(lines)]
    pos = {lid: i for i, lid in enumerate(line_order)}

    def by_line(items):
        """Group shots by the voice line they were written for. Shots without a (valid) line are spread
        in shot-list order over the lines that got nothing, never over lines that have their own."""
        got, loose = {}, []
        for it in items:
            k = norm_line(it.get("line"))
            (got.setdefault(k, []).append(it) if k in pos else loose.append(it))
        empty = [l for l in line_order if l not in got]
        if loose and empty:
            for j, it in enumerate(loose):
                got.setdefault(empty[min(len(empty) - 1, j * len(empty) // len(loose))], []).append(it)
        return got

    bg_by_line, assets_by_line = by_line(bg_shots), by_line(asset_shots)
    if not any(norm_line(s.get("line")) in pos for s in bg_shots + asset_shots) and (bg_shots or asset_shots):
        print("⚠ auto_edit: no shot in SHOTS.json has a \"line\" matching VO.tsv/LINES.tsv ids "
              f"({', '.join(line_order[:5])}...). Assets were spread in shot order; add \"line\" + \"cue\" "
              "to every shot so each image lands on the words it illustrates.")

    world = spec.get("world", {})
    topic = spec.get("title") or spec.get("topic") or world.get("location") or ""
    kicker_prefix = look.get("kicker_prefix", "")
    cams = STYLE_CAMERA_ROTATION.get(canon_style) or motion.get("camera") or CAMERA_ROTATION
    trans = (
        TRANSITION_ROTATION.get(style)
        or TRANSITION_ROTATION.get(canon_style)
        or motion.get("transitions")
        or TRANSITION_ROTATION["default"]
    )
    scene_led = (
        look.get("letterbox", 0) > 0
        or canon_style in ("noir", "arcade", "cinematic")
        or style in ("noir", "crime", "suspense", "arcade", "cinematic")
    )

    scenes, history, chapter = [], [], 0
    n = len(lines)
    for idx, ln in enumerate(lines):
        lid = str(ln.get("id", f"{idx + 1:02d}"))
        ltext = ln.get("text", "")
        nl = norm_line(lid)
        line_scenes = list(bg_by_line.get(nl, []))
        line_assets = list(assets_by_line.get(nl, []))
        prev_bg = next((bg_by_line[l][-1] for l in reversed(line_order[:idx]) if bg_by_line.get(l)), None)
        next_bg = next((bg_by_line[l][0] for l in line_order[idx + 1:] if bg_by_line.get(l)), None)
        tags = classify(idx, n, ltext, line_assets, line_scenes)
        if is_vox:
            rname, recipe = _pick_vox_diorama_recipe(recipes, tags, history, vox_mode, idx)
            scene = _build_vox_diorama_scene(
                idx=idx,
                lid=lid,
                ltext=ltext,
                recipe_name=rname,
                recipe=recipe,
                vox_mode=vox_mode,
                line_scenes=line_scenes,
                line_assets=line_assets,
                all_shots=bg_shots + asset_shots,
            )
            history.append((rname, scene["layout"]))
            scenes.append(scene)
            continue
        if "hook" in tags or idx % 6 == 0:
            chapter += 1
        kicker = None
        if kicker_prefix:
            kicker = f"{kicker_prefix} {chapter}" if canon_style == "arcade" else (
                f"{kicker_prefix} · {str(topic).upper()[:28]}" if topic else None
            )

        # backdrop: scene-led styles show this line's own scene full-frame; paper styles keep paper and show
        # scene images inside the composition (photos), so nothing generated for the line goes unseen
        bg_shot = None
        if scene_led:
            bg_shot = line_scenes.pop(0) if line_scenes else (prev_bg or next_bg)
        picked = choose_scene(
            styles, layouts, style, aspect, recipes, tags,
            (ltext, line_assets, line_scenes, tags, kicker), history,
        ) if recipes else None
        if picked:
            _, rname, recipe, fill = picked
            items = list(fill.items)
            leftovers = list(fill.leftover)
            occ = set(fill.occupied)
            layout = recipe["layout"]
            bg = recipe.get("bg", "auto")
            history.append((rname, layout))
        else:
            rname, recipe, layout = None, {}, LAYOUT_ROTATION[idx % len(LAYOUT_ROTATION)]
            leftovers = line_assets + line_scenes
            occ = set()
            items = []
            phrase = _phrase(ltext, 5)
            if phrase:
                items.append({"type": "title", "text": phrase})
                occ.add("title")
            bg = "auto"
            history.append((None, layout))

        # Prevent SCENE_BG from duplicating an image already placed as a photo/asset in `items`
        used_in_items = {
            it.get("src") or it.get("name")
            for it in items
            if it.get("type") in ("photo", "asset", "photo_popout", "color_wipe", "state_swap")
        }
        if bg == "SCENE_BG" or scene_led:
            if not bg_shot and not scene_led:
                unused_scene = next(
                    (s for s in leftovers if s.get("kind", "scene") == "scene" and s.get("name") not in used_in_items),
                    None,
                )
                if unused_scene is not None:
                    bg_shot = unused_scene
                    leftovers.remove(unused_scene)
                else:
                    for cand in (prev_bg, next_bg):
                        if cand and cand.get("name") not in used_in_items:
                            bg_shot = cand
                            break
            if bg_shot and bg_shot.get("name") in used_in_items:
                bg = "dark" if scene_led else "auto"
                bg_shot = None
            else:
                bg = bg_shot["name"] if bg_shot else ("dark" if scene_led else "auto")

        # images of this line the recipe had no slot for: place ONLY into unoccupied visual slots
        tab, _ = layouts.table(aspect)
        lay_slots = tab.get(layout) or tab.get(f"{canon_style}.{layout}") or {}
        free_visual = [sl for sl in layouts.PREFER["asset"] if sl in lay_slots and sl not in occ]
        for s in leftovers:
            if s is bg_shot or (bg_shot and s.get("name") == bg_shot.get("name")):
                continue
            if not free_visual:
                break
            slot = free_visual.pop(0)
            occ.add(slot)
            is_sc = s.get("kind", "scene") == "scene"
            it = {
                "type": "photo" if is_sc else "asset",
                ("src" if is_sc else "name"): s["name"],
                "slot": slot,
            }
            if s.get("cue"):
                cue_val = _cue_word(s["cue"])
                if cue_val:
                    it["at"] = cue_val
            items.append(it)

        items = spoken_order(items, ltext)
        cuts = []
        mid = _mid_word_cue(ltext)
        if canon_style != "stickman" and bg_shot and mid and not any(d.get("at") == mid for d in items):
            cuts.append({
                "at": mid,
                "frame": "close" if idx % 2 == 0 else "medium",
                "focus": [0.42 if idx % 2 == 0 else 0.58, 0.48],
            })
        scene = {
            "id": lid,
            "at": "@01" if idx == 0 else f"@{lid}",
            "bg": bg,
            "layout": layout,
            "camera": (recipe.get("camera") or ("breath" if bg_shot else "still")) if canon_style == "stickman" else (recipe.get("camera") or cams[idx % len(cams)]),
            "transition": "cut" if idx == 0 else (recipe.get("transition") or trans[idx % len(trans)]),
            "items": items,
            **({"recipe": rname} if rname else {}),
            **({"cuts": cuts} if cuts else {}),
        }
        # Preserve recipe-level Film VFX, 2.5D rack-focus blur, caption gates, and palette overrides
        for extra_key in ("fx", "bg_blur", "bg_dim", "accent", "accent2", "accent3", "atmosphere", "look_preset"):
            if recipe.get(extra_key) is not None:
                scene[extra_key] = recipe[extra_key]
        if "captions" in recipe:
            scene["captions"] = recipe["captions"]
        scenes.append(scene)

    # Global Zero-Repetition Anti-Boring Choreography Pass (ALL 6 official styles!)
    _enforce_zero_repeat_scenes(scenes, canon_style, aspect=aspect, layouts_mod=layouts)

    # Universal Topic-Adaptive Typography: select a distinct, clean font pairing for THIS project's topic!
    topic_blob = " ".join(str(r.get("text") or "") for r in lines[:12])
    if os.path.exists(shots_path):
        try:
            with open(shots_path, encoding="utf-8") as _sf:
                _shd = json.load(_sf)
            topic_blob = f"{_shd.get('topic', '')} {_shd.get('title', '')} {topic_blob}"
        except Exception:
            pass
    chosen_font_pack, _ = styles.resolve_topic_fonts(topic_blob, style_name=style)

    edit_doc = {
        "style": style,
        "aspect": aspect,
        "fps": 30,
        "cue_lead": 0.0,
        "font_pack": chosen_font_pack,
        "captions": (
            "vox_pill" if is_vox
            else ("movie_sub" if canon_style == "noir" else ("off" if canon_style == "stickman" else "auto"))
        ),
        "generator": AUTO_MARK,
        "scenes": scenes,
    }
    if is_vox:
        edit_doc["vox_mode"] = vox_mode
    with open(out_path, "w", encoding="utf-8") as f:
        json.dump(edit_doc, f, ensure_ascii=False, indent=2)
    used = {}
    for h in history:
        used[h[0]] = used.get(h[0], 0) + 1
    print(f"✓ auto-choreographed {out_path} ({len(scenes)} scenes, style={style!r}, aspect={aspect!r}, "
          f"recipes: {', '.join(f'{k}×{v}' for k, v in used.items() if k)})")
    return edit_doc


if __name__ == "__main__":
    shots_arg = sys.argv[1] if len(sys.argv) > 1 else "SHOTS.json"
    out_arg = sys.argv[2] if len(sys.argv) > 2 else "EDIT.json"
    build_auto_edit(shots_arg, out_arg)
