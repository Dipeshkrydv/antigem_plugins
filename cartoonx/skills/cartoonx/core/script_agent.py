"""
Backend Subsystem 2: PRIMARY FOCUS — Multi-Niche Documentary Script, Narrative Pacing & Character Bible Agent.

Works across ALL documentary niches (Finance, Biography, History, Geopolitics, Crime, Tech/Science, Business):
  - Auto-detects or locks the selected niche visual/audio bible
  - Structures every script into 7 Psychological Documentary Acts with beat-level story roles,
    micro-tension hooks, 3.5-min anti-fatigue resets, and shot-to-shot visual continuity bridges
  - Generates locked Permanent Character Bible (CHAR_01..N) with safe physical descriptors & LOC_01..N
  - Performs 100% Zero-Narration-Loss clause-boundary slicing across 3s | 4s | 10s | 15s modes
  - Prioritizes living Video Model clips (~65%) + silky Smooth V-Zoom frames (~35%)
  - Keeps cutout highlights ULTRA-MINIMAL (<=8% of beats, >=10 beats / >=36s apart — strictly rare key dates,
    archival photo highlights, or turning-point evidence figures so the main video art stays clean)
"""

from __future__ import annotations

import copy
import gc
import math
import re
import time
from typing import Any, Dict, List, Optional, Tuple

from .niches import detect_niche, get_niche_bible, get_visual_style, is_photoreal_style, resolve_visual_style
from .voice_director import _align_tokens_dp, probe_audio_duration, strip_expression_tags

MODE_SPECS: Dict[str, Dict[str, Any]] = {
    "3s": {"sec": 3.0, "sub_beats": 1, "video_model": "Google Vids Veo Native", "flow_duration": "3s", "flow_duration_sec": 3},
    "4s": {"sec": 4.0, "sub_beats": 1, "video_model": "Google Vids Veo Native", "flow_duration": "4s", "flow_duration_sec": 4},
    "10s": {"sec": 10.0, "sub_beats": 3, "video_model": "Google Vids Veo Native", "flow_duration": "10s", "flow_duration_sec": 10},
    "15s": {"sec": 15.0, "sub_beats": 4, "video_model": "Google Vids Veo Native", "flow_duration": "15s", "flow_duration_sec": 15},
}

WPM_BY_LANG: Dict[str, float] = {
    "hindi": 195.0,
    "hinglish": 195.0,
    "nepali": 195.0,
    "english": 160.0,
}

ACT_MAP = [
    (0.00, 0.08, 0, "Act 0: Cold Open & Intro Sting"),
    (0.08, 0.20, 1, "Act 1: Ordinary Origin"),
    (0.20, 0.40, 2, "Act 2: Mechanism & Rise"),
    (0.40, 0.58, 3, "Act 3: Catalyst & Micro-Dialogues"),
    (0.58, 0.78, 4, "Act 4: Twist & Countdown"),
    (0.78, 0.92, 5, "Act 5: Climax"),
    (0.92, 1.01, 6, "Act 6: Circular Aftermath"),
]

SHOT_ROTATION = [
    "aerial_establishing",
    "medium_action",
    "object_insert",
    "ots_interaction",
    "illustrated_map",
    "dutch_tension",
    "facial_closeup",
    "wide_environment",
    "silhouette_metaphor",
    "top_down_desk",
    "layered_crowd",
    "match_cut_detail",
    "portrait_office",
    "whip_transition",
]

PORTRAIT_SHOTS = {"facial_closeup", "portrait_office"}

CAMERA_TRACKING_16X9_SHOTS = [
    "pan_wide",
    "push_in",
    "ots",
    "whip_pan",
    "side_tracking",
    "scurve_tracking",
    "low_angle",
    "pov",
    "push_out",
    "reverse_tracking",
    "two_shot",
    "crane_out",
]

SHOT_TO_TRACKING_VZOOM: Dict[str, str] = {
    "pan_wide": "track_pan_lr",
    "push_in": "track_push_in",
    "ots": "track_ots_drift",
    "whip_pan": "track_whip_pan",
    "side_tracking": "track_side_dolly",
    "scurve_tracking": "track_scurve_glide",
    "low_angle": "track_low_angle_tilt",
    "pov": "track_pov_forward",
    "push_out": "track_push_out",
    "reverse_tracking": "track_reverse_dolly",
    "two_shot": "track_twoshot_breathe",
    "crane_out": "track_crane_out",
}

TRACKING_VZOOM_ROTATION = list(SHOT_TO_TRACKING_VZOOM.values())

VZOOM_ROTATION = [
    "vzoom_in_smooth",
    "parallax_pan_lr",
    "diagonal_drift_ne",
    "vzoom_out_reveal",
    "tilt_down_desk",
    "parallax_pan_rl",
    "whip_settle_push",
    "tilt_up_monument",
    "micro_breathe_hold",
]

DATE_REGEX = re.compile(
    r"\b(?:\d{1,2}\s+(?:Jan(?:uary)?|Feb(?:ruary)?|Mar(?:ch)?|Apr(?:il)?|May|Jun(?:e)?|"
    r"Jul(?:y)?|Aug(?:ust)?|Sep(?:tember)?|Oct(?:ober)?|Nov(?:ember)?|Dec(?:ember)?)\s+\d{4}|"
    r"(?:17|18|19|20)\d{2})\b",
    re.IGNORECASE,
)

METRIC_REGEX = re.compile(
    r"(?:₹|\$|€|£)?\s?\d[\d,\.]*\s*(?:%|(?:crore|lakh|billion|million|trillion|thousand|percent|hours|ghanton|days|din|years|saal|sq\.?\s*ft|km|feet|meters|करोड़|लाख|हज़ार|हजार|मिलियन|बिलियन|साल|प्रतिशत|स्क्वायर\s*फीट)\b)"
    r"|(?:₹|\$|€|£)\s?\d[\d,\.]*\s*(?:M|B|K|Cr|L)?\b",
    re.IGNORECASE,
)

HINDI_DATE_REGEX = re.compile(
    r"(?:\d{1,2}\s+(?:जनवरी|फ़रवरी|फरवरी|मार्च|अप्रैल|मई|जून|जुलाई|अगस्त|सितंबर|अक्टूबर|नवंबर|दिसंबर)\s+\d{4}|(?:18|19|20)\d{2})"
)

PROPER_NOUN_REGEX = re.compile(r"\b([A-Z][a-z]+(?:\s+[A-Z][a-z]+){1,2})\b")

NON_PERSON_STOPWORDS = {
    "State Bank", "Reserve Bank", "Bombay Stock", "Stock Exchange", "Dalal Street",
    "Wall Street", "Silicon Valley", "New York", "New Delhi", "Supreme Court",
    "Bank Receipt", "Operation Meghdoot", "Cold Open", "White House", "United States",
    "East India", "World War", "Prime Minister", "Chief Executive", "Central Bureau",
    "Times Of", "Times of India", "National Housing", "Housing Bank", "Janakiraman Committee",
    "Nariman Point", "Worli Flat", "Indian Banking", "Ready Forward",
}

NON_PERSON_WORDS = {
    "bank", "housing", "reserve", "state", "national", "times", "india", "indian",
    "committee", "commission", "point", "street", "avenue", "road", "exchange", "stock", "market",
    "april", "may", "june", "july", "august", "september", "october", "november",
    "december", "january", "february", "march", "sunday", "monday", "tuesday",
    "wednesday", "thursday", "friday", "saturday", "bombay", "mumbai", "delhi",
    "worli", "nariman", "sensex", "nifty", "system", "bureau", "board", "court",
    "police", "army", "navy", "operation", "ministry", "department", "republic",
    "parliament", "house", "embassy", "palace", "hall", "fort", "bridge", "station",
    "airport", "hospital", "university", "college", "school", "institute", "academy",
    "temple", "church", "mosque", "corporation", "company", "ltd", "limited", "group",
    "network", "agency", "council", "treasury", "foundation", "union", "federation",
    "league", "party", "county", "province", "region", "town", "village", "united",
    "flat", "office", "offices", "building", "tower", "towers", "valley", "city", "island",
    # Common Hinglish/Hindi & English sentence-initial conjunctions/prepositions/time words (prevent false names like "Par Kaka")
    "par", "lekin", "aur", "phir", "jab", "tab", "tabhi", "ek", "is", "us", "har", "subah",
    "shaam", "raat", "din", "gaon", "bina", "pehle", "unhin", "log", "woh", "yeh", "agar",
    "magar", "kyunki", "ab", "kal", "aaj", "kisi", "sab", "sabse", "poora", "thandi", "sookhe",
    "pyaase", "chhoti", "badi", "apne", "apni", "uske", "unke", "the", "this", "that", "then",
    "when", "while", "after", "before", "every", "only", "once", "one", "first", "last",
    "there", "here", "even", "still", "but", "and", "because", "with", "without", "from", "into",
}

FEMALE_ROLE_HINTS = ("journalist", "reporter", "she ", "her ", "woman", "female", "actress", "wife", "mother", "sister", "sucheta", "indira", "priya", "neha", "kavya", "dadi", "nani", "maa", "beti", "behen", "ladki", "chachi", "mausi")


def _is_likely_person_name(phrase: str) -> bool:
    if phrase in NON_PERSON_STOPWORDS:
        return False
    parts = [p.lower() for p in phrase.split()]
    if len(parts) < 2:
        return False
    if any(p in NON_PERSON_WORDS for p in parts):
        return False
    return True


def _infer_char_context(script_text: str, name: str, idx: int) -> Tuple[str, str]:
    low = script_text.lower()
    pos = low.find(name.lower())
    window = low[max(0, pos - 90): min(len(low), pos + len(name) + 120)] if pos != -1 else low
    is_female = any(h in window for h in FEMALE_ROLE_HINTS) or any(h in name.lower() for h in ("sucheta", "indira", "priya", "meera", "kavya", "neha", "dadi", "nani", "maa", "radha", "sita"))
    gender_word = "woman" if is_female else "man"

    if any(k in window for k in ("mother", "mom", "maa", "ma ", "माँ", "मां", "dadi", "nani")):
        return (
            "Mother / Matriarch",
            "warm 58-year-old South Asian mother with gentle weathered lines, silver-streaked dark hair tied in a low bun, compassionate tired eyes, wearing a soft cream cotton saree with subtle terracotta border",
        )
    if any(k in window for k in ("father", "dad", "pita", "bapu", "पिता", "पापा", "बापू")):
        return (
            "Father / Patriarch",
            "dignified 62-year-old South Asian father with kind deep-set eyes, neatly trimmed silver-white mustache and greying hair, wearing a simple cream handloom cotton kurta and muted earthy trousers",
        )
    if any(k in window for k in ("brother", "son", "beta", "bhai", "बेटा", "भाई", "लड़का")):
        return (
            "Young Man / Son",
            "expressive 25-year-old South Asian young man with sharp brows, neat short dark hair, clean-shaven jaw, wearing a casual rolled-sleeve mustard-ochre or slate-blue collared cotton shirt and dark trousers",
        )
    if any(k in window for k in ("daughter", "sister", "beti", "behen", "बेटी", "बहन")):
        return (
            "Young Woman / Daughter",
            "expressive 24-year-old South Asian young woman with bright dark eyes, long dark hair braided neatly, wearing a warm terracotta cotton kurti with cream dupatta",
        )
    if any(k in low for k in ("kisan", "farmer", "khet", "tubewell", "fasal", "gaon", "village", "किसान", "खेत", "गांव")):
        if any(k in name.lower() or k in window for k in ("kaka", "baba", "dada", "dadi", "elder", "old", "budha", "budhe")):
            if is_female:
                return (
                    "Elderly Village Woman",
                    "elderly 62-year-old village woman with kind weathered eyes, silver-streaked tied hair, worn cotton saree in muted earthy ochre, warm grounded dignity",
                )
            return (
                "Elderly Village Farmer",
                "humble 60-year-old rural Indian farmer with warm weathered sun-tanned face, gentle eyes, short white-grey mustache and cropped grey hair, wearing a faded off-white cotton kurta, rolled dhoti, and a muted checkered cotton gamcha towel draped over one shoulder",
            )
        return (
            "Village Resident",
            f"grounded 40s rural {gender_word} with warm sun-tanned skin and honest expressive eyes, wearing modest everyday handloom cotton village attire",
        )
    if any(k in window for k in ("teacher", "master", "guru", "professor", "school", "शिक्षक", "मास्टर")):
        return (
            "Teacher / Mentor",
            f"warm 45-year-old {gender_word} with calm expressive eyes, simple wire-rim glasses, neat cotton kurta or modest collared shirt",
        )
    if any(k in window for k in ("boy", "girl", "child", "baccha", "ladka", "ladki", "student", "बच्चा", "लड़का", "लड़की")):
        return (
            "Young Protagonist",
            f"earnest 12-year-old {'girl' if is_female else 'boy'} with expressive wide eyes, neatly combed dark hair, wearing simple everyday cotton clothes",
        )
    if any(k in window for k in ("journalist", "reporter", "editor", "press", "times")):
        return (
            "Investigative Journalist",
            f"mid 30s {gender_word}, keen observant gaze, crisp rolled-sleeve cotton shirt with press notepad and fountain pen",
        )
    if any(k in window for k in ("broker", "stock", "trader", "banker", "finance", "crore")):
        return (
            "Lead Financial Figure",
            f"late 30s {gender_word}, sharp focused eyes, tailored period blazer over crisp collared shirt, classic wristwatch",
        )
    if any(k in window for k in ("officer", "cbi", "police", "detective", "general", "commander", "agent")):
        return (
            "Senior Investigator / Officer",
            f"early 40s {gender_word}, composed authoritative posture, structured trench or official uniform jacket, analytical expression",
        )
    if idx == 0:
        return (
            "Protagonist / Central Figure",
            f"late 30s {gender_word}, expressive grounded features, calm natural posture, authentic everyday period attire matching the story setting",
        )
    if idx == 1:
        return (
            "Counterpart / Supporting Figure",
            f"early 40s {gender_word}, observant natural expression, authentic everyday attire contrasting slightly in color with the protagonist",
        )
    return (
        "Key Supporting Character",
        f"early 30s {gender_word}, expressive natural posture, modest everyday attire matching the story setting",
    )


def normalize_tokens(text: str) -> List[str]:
    return [tok for tok in re.split(r"\s+", text.strip()) if tok]


def detect_act(progress: float) -> Tuple[int, str]:
    for low, high, act_num, label in ACT_MAP:
        if low <= progress < high:
            return act_num, label
    return 6, "Act 6: Circular Aftermath"


def is_dialogue_beat(text: str) -> bool:
    s = text.strip()
    return "[DIALOGUE" in s.upper() or '"' in s or "“" in s or "”" in s


def detect_region_and_era(script_text: str, niche: str) -> Tuple[str, str]:
    low = script_text.lower()
    if any(k in low for k in (
        "mumbai", "delhi", "india", "rupaye", "crore", "rbi", "siachen", "dalal",
        "calcutta", "kolkata", "bengaluru", "bharat", "gaon", "kisan", "khet", "kaka",
        "matka", "tubewell", "subah", "paani", "pakshi", "chidiya", "fasal", "garib", "neki",
        "मुंबई", "दिल्ली", "भारत", "रुपये", "रुपए", "करोड़", "लाख", "यूपीआई", "पैसा", "पैसे",
        "जेब", "खाते", "गांव", "किसान", "खेत", "कहानी", "पानी", "मटका", "पक्षी",
    )):
        region = "India (authentic South Asian architecture, landscape, attire, and regional facial anatomy)"
    elif any(k in low for k in ("silicon valley", "wall street", "new york", "california", "usa", "america", "pentagon", "washington")):
        region = "United States (authentic American period architecture, signage, attire, and diverse regional anatomy)"
    elif any(k in low for k in ("london", "britain", "british", "europe", "berlin", "paris", "moscow", "rome")):
        region = "Europe (authentic European period architecture, signage, and attire)"
    elif any(k in low for k in ("tokyo", "japan", "china", "beijing", "korea", "seoul", "singapore")):
        region = "East Asia (authentic East Asian architecture, signage, and facial anatomy)"
    else:
        region = "Historically and geographically authentic setting matching the narrative"

    years = re.findall(r"\b((?:17|18|19|20)\d{2})\b", script_text)
    if years:
        y = int(years[0])
        decade = f"{(y // 10) * 10}s (around {y})"
    else:
        decade = "contemporary modern era" if niche in ("tech_science", "business", "finance") else "authentic historical period"
    return region, decade


def build_style_anchor(
    niche: str,
    region: str,
    era: str,
    style_profile: Optional[Dict[str, Any]] = None,
    palette_override: Optional[Dict[str, Any]] = None,
    custom_locations: Optional[List[Dict[str, Any]]] = None,
) -> Dict[str, Any]:
    """Build Pass-1 Master Style Anchor (STYLE_REF_01) locking identical medium, lighting & unified Color Palette Bible across 100% of beats."""
    bible = get_niche_bible(niche)
    palette_bible = palette_override or bible.get("color_palette_bible", {})
    palette_lock = palette_bible.get("palette_lock_prompt", f"Color grade: {bible['color_grade']}")
    sp = style_profile or {}
    style_id = str(sp.get("id") or "pixar_3d_cartoon")
    photoreal = is_photoreal_style(style_id, str(sp.get("style_lock") or ""))
    style_lock = sp.get("style_lock", "")
    anchor_cue = sp.get(
        "style_anchor_cue",
        "Master 3D Animated Feature Style Anchor: soft subsurface-scattered skin, dual-catchlight eyes, tactile woven fabric & matte zero-plastic finish",
    )
    if photoreal:
        medium_guard = (
            "STRICTLY NO text, NO letters, NO numbers, NO watermarks, STRICTLY authentic natural-light cinema photography, "
            "NEVER 2D cartoon, NEVER anime, NEVER cheap glossy plastic toy sheen, NEVER split panels"
        )
        anchor_name = "Master Photorealistic Cinema, Optics & Unified Color Palette Anchor"
    else:
        medium_guard = (
            "STRICTLY NO text, NO letters, NO numbers, NO watermarks, STRICTLY consistent 3D animated feature cinema, NEVER flat 2D, NEVER glossy plastic toy sheen, "
            "NEVER photorealistic photo, NEVER soft oil painting smudge, NEVER 3D CGI, NEVER split panels"
        )
        anchor_name = "Master Ink, Shading & Unified Color Palette Anchor"
    # Topic-matched environment anchor: if custom locations are supplied, showcase LOC_01 instead of unrelated niche props
    if custom_locations and isinstance(custom_locations, list) and custom_locations[0]:
        loc0 = custom_locations[0]
        setting_showcase = (
            f"{loc0.get('name', region.split('(')[0].strip())}, {era}, "
            f"key props ({str(loc0.get('props') or 'story-authentic environment details').split(',')[0].strip()})"
        )
        lighting_txt = str(loc0.get("lighting") or palette_bible.get("temperature_lock") or bible["lighting_signature"])
    else:
        setting_showcase = (
            f"{region.split('(')[0].strip()}, {era}, featuring authentic architecture/environment, "
            f"key props ({bible['environment_props'].split(',')[0].strip()})"
        )
        lighting_txt = str(palette_bible.get("temperature_lock") or bible["lighting_signature"])
    prompt = (
        f"STYLE_REF_01 master art-direction & unified color-palette reference frame — {anchor_cue}. "
        f"Style Lock: {style_lock}. "
        f"{palette_lock}. Lighting temperature: {lighting_txt}. "
        f"Setting mood showcase: {setting_showcase}, and natural lighting contrast "
        f"({lighting_txt}). "
        f"Single continuous full-bleed master color, lighting, and texture calibration frame — {medium_guard}"
    )
    return {
        "id": "STYLE_REF_01",
        "handle": "STYLE_REF_01",
        "name": anchor_name,
        "palette_id": palette_bible.get("palette_id", "LOCKED_PALETTE"),
        "prompt": prompt,
    }


def build_character_bible(
    script_text: str,
    niche: str,
    region: str,
    era: str,
    custom_characters: Optional[List[Dict[str, Any]]] = None,
    style_profile: Optional[Dict[str, Any]] = None,
    palette_override: Optional[Dict[str, Any]] = None,
) -> List[Dict[str, Any]]:
    """Build locked Character Bible (CHAR_01..N) with single-frame hero portraits (NEVER 4-panel grids that leak split-screens!)."""
    bible = get_niche_bible(niche)
    palette_bible = palette_override or bible.get("color_palette_bible", {})
    palette_lock = palette_bible.get("palette_lock_prompt", f"Color grade: {bible['color_grade']}")
    sp = style_profile or {}
    style_id = str(sp.get("id") or "pixar_3d_cartoon")
    photoreal = is_photoreal_style(style_id, str(sp.get("style_lock") or ""))
    style_turnaround = sp.get(
        "turnaround_style",
        "single clean full-bleed hero character reference portrait matching @STYLE_REF_01",
    )
    if photoreal:
        char_guard = (
            "STRICTLY single continuous full-bleed medium-close portrait frame — STRICTLY NO text, NO labels, NO letters, "
            "NEVER multi-panel grid, NEVER split-screen turnaround collage, NEVER 2D cartoon, NEVER glossy plastic toy sheen"
        )
    else:
        char_guard = (
            "STRICTLY single continuous full-bleed medium-close 3/4 character portrait frame — STRICTLY NO text, NO labels, NO letters, "
            "NEVER multi-panel grid, NEVER split-screen collage, STRICTLY consistent 3D animated feature character render, NEVER flat 2D, NEVER live-action photo, NEVER glossy plastic toy sheen"
        )
    if custom_characters:
        enriched: List[Dict[str, Any]] = []
        for idx, c in enumerate(custom_characters):
            cid = str(c.get("id") or f"CHAR_{idx + 1:02d}").upper()
            parent_ref = str(c.get("parent_ref") or "").upper().strip() or None
            anchors = c.get("identity_anchors")
            anchor_clause = ""
            if isinstance(anchors, dict) and anchors:
                anchor_clause = " Identity Lock: " + "; ".join(f"{k}: {v}" for k, v in anchors.items() if v) + "."
            elif isinstance(anchors, list) and anchors:
                anchor_clause = " Identity Lock: " + "; ".join(str(x) for x in anchors if x) + "."
            desc = c.get("safe_physical_descriptor") or c.get("description") or c.get("wardrobe_default") or f"{c.get('name', cid)}, {era}"
            dna_fp = str(c.get("character_dna_fingerprint") or "").strip()
            if not dna_fp:
                dna_fp = f"{desc}.{anchor_clause}".strip()
            parent_note = f" Age/outfit variant derived directly from @{parent_ref} — preserve 100% identical bone structure, nose, brow, eyes, and facial identity." if parent_ref else ""
            turnaround = c.get("turnaround_prompt") or (
                f"Master hero character reference portrait (single clean 3/4 medium-close chest-up frame, looking naturally toward camera) "
                f"in {style_turnaround} matching @STYLE_REF_01: {desc}.{anchor_clause}{parent_note} "
                f"Lighting: {bible['lighting_signature']}. {palette_lock}. "
                f"Soft uncluttered story-matched background, crisp clear facial features, hair, eyes, and exact wardrobe — {char_guard}"
            )
            enriched.append({
                "id": cid,
                "handle": cid,
                "name": c.get("name", cid),
                "aliases": c.get("aliases", []),
                "role": c.get("role", "Documentary Subject"),
                "ethnicity_lock": c.get("ethnicity_lock", region.split("(")[0].strip()),
                "era_lock": c.get("era_lock", era),
                "safe_physical_descriptor": desc,
                "character_dna_fingerprint": dna_fp[:220],
                "identity_anchors": anchors or {},
                "parent_ref": parent_ref,
                "wardrobe_default": c.get("wardrobe_default", desc),
                "turnaround_prompt": turnaround,
            })
        return enriched

    found_names: List[str] = []
    for match in PROPER_NOUN_REGEX.findall(script_text):
        if _is_likely_person_name(match) and match not in found_names:
            found_names.append(match)
        if len(found_names) >= 4:
            break

    is_south_asian = "south asian" in region.lower() or "india" in region.lower()
    ethnicity = "South Asian / Indian" if is_south_asian else "region-authentic documentary subject"
    low = script_text.lower()
    needs_second = len(found_names) >= 2 or is_dialogue_beat(script_text) or any(
        k in low for k in (
            "cbi", "police", "detective", "officer", "judge", "court", "rival",
            "journalist", "reporter", "minister", "investigator", "पुलिस", "अफसर", "जज", "पत्रकार",
        )
    )

    characters: List[Dict[str, Any]] = []
    count = max(2 if needs_second else 1, len(found_names))
    for i in range(count):
        cid = f"CHAR_{i + 1:02d}"
        if i < len(found_names):
            real_name = found_names[i]
            role_title, phys = _infer_char_context(script_text, real_name, i)
        else:
            real_name = f"Subject {i + 1}"
            role_title, phys = _infer_char_context(script_text, real_name, i)
            real_name = role_title

        safe_descriptor = f"{ethnicity} {role_title.lower()}, {phys}, era {era}"
        turnaround = (
            f"Master hero character reference portrait (single clean 3/4 medium-close chest-up frame, clear face and clothing) "
            f"in {style_turnaround} matching @STYLE_REF_01: {safe_descriptor}. "
            f"Lighting: {bible['lighting_signature']}. {palette_lock}. "
            f"Soft uncluttered story-matched background, crisp facial structure, hair, and exact wardrobe — {char_guard}"
        )
        characters.append(
            {
                "id": cid,
                "handle": cid,
                "name": real_name,
                "aliases": [],
                "role": role_title,
                "ethnicity_lock": ethnicity,
                "era_lock": era,
                "safe_physical_descriptor": safe_descriptor,
                "character_dna_fingerprint": safe_descriptor[:220],
                "wardrobe_default": phys,
                "turnaround_prompt": turnaround,
            }
        )
    return characters


def build_environment_library(
    script_text: str,
    niche: str,
    region: str,
    era: str,
    style_profile: Optional[Dict[str, Any]] = None,
    custom_locations: Optional[List[Dict[str, Any]]] = None,
    palette_override: Optional[Dict[str, Any]] = None,
) -> List[Dict[str, Any]]:
    bible = get_niche_bible(niche)
    palette_bible = palette_override or bible.get("color_palette_bible", {})
    palette_lock = palette_bible.get("palette_lock_prompt", f"Color grade: {bible['color_grade']}")
    sp = style_profile or {}
    style_id = str(sp.get("id") or "pixar_3d_cartoon")
    photoreal = is_photoreal_style(style_id, str(sp.get("style_lock") or ""))
    style_env = sp.get(
        "environment_style",
        "theatrical 3D animated feature establishing location plate, tactile matte sculpted 3-plane depth",
    )
    loc_guard = (
        "STRICTLY NO text, NO letters, NO numbers, NO watermarks, STRICTLY photorealistic 3D architectural location render, NEVER 2D cartoon, NEVER glossy plastic sheen, NEVER split panels"
        if photoreal
        else "STRICTLY NO text, NO letters, NO numbers, NO watermarks, STRICTLY consistent 3D animated feature environment set, NEVER flat 2D, NEVER live-action photo, NEVER split panels"
    )
    if custom_locations:
        enriched_locs: List[Dict[str, Any]] = []
        for idx, loc in enumerate(custom_locations):
            lid = str(loc.get("id") or f"LOC_{idx + 1:02d}").upper()
            parent_ref = str(loc.get("parent_ref") or "").upper().strip() or None
            name = loc.get("name", f"Location {idx + 1}")
            reg_era = loc.get("region_era") or f"{name}, {era}"
            lighting = loc.get("lighting") or bible["lighting_signature"]
            props = loc.get("props") or bible["environment_props"]
            palette = loc.get("palette") or palette_lock
            parent_note = f" Time/weather variant of @{parent_ref} — preserve 100% identical architecture, courtyard layout, rooflines, and landmarks while changing lighting/weather." if parent_ref else ""
            est = loc.get("establishing_prompt") or (
                f"{lid} master establishing location plate in {style_env} matching @STYLE_REF_01: "
                f"{reg_era}.{parent_note} Lighting: {lighting}. {palette_lock}. "
                f"Key props: {props}. Empty architectural/environmental scene with NO people — {loc_guard}"
            )
            enriched_locs.append({
                "id": lid,
                "handle": lid,
                "name": name,
                "region_era": reg_era,
                "lighting": lighting,
                "props": props,
                "palette": palette,
                "parent_ref": parent_ref,
                "establishing_prompt": est,
            })
        return enriched_locs
    low = script_text.lower()
    place_keywords = ("house", "parliament", "bank", "exchange", "court", "ministry", "street", "delhi", "mumbai", "bombay", "york", "valley", "palace", "station", "tower", "vault", "bureau", "hospital", "university")
    script_places: List[str] = []
    for m in PROPER_NOUN_REGEX.findall(script_text):
        ml = m.lower()
        if not _is_likely_person_name(m) and any(k in ml for k in place_keywords) and m not in script_places:
            script_places.append(m)

    is_digital_consumer = any(k in low for k in ("app", "phone", "subscription", "trial", "screen", "स्क्रीन", "फोन", "ट्रायल", "ऐप", "ऑटो", "जेब"))
    is_rural_story = any(k in low for k in ("gaon", "village", "khet", "kisan", "farmer", "tubewell", "matka", "fasal", "ped", "गांव", "किसान", "खेत"))

    hub_name = script_places[0] if len(script_places) >= 1 else (
        "Sunlit Village Fields & Irrigation Well" if is_rural_story else (
            "Contemporary Urban Apartment & Skyline" if is_digital_consumer else "Primary Financial / Civic Avenue"
        )
    )
    interior_name = script_places[1] if len(script_places) >= 2 else (
        "Date Palm Grove & Earthen Courtyard" if is_rural_story else (
            "Warm Study Desk & Night Bedroom" if is_digital_consumer else "Executive / Investigation Desk"
        )
    )
    climax_name = script_places[2] if len(script_places) >= 3 else (
        "Dry Village Pond & Green Harvest Horizon" if is_rural_story else (
            "Rainy City Cafe & Symbolic Labyrinth" if is_digital_consumer else "High-Stakes Institutional Arena"
        )
    )

    if len(script_places) < 1:
        if any(k in low for k in ("dalal street", "stock exchange", "trading", "sensex")):
            hub_name = "Dalal Street & Stock Exchange Trading District"
        elif any(k in low for k in ("glacier", "siachen", "border", "mountain")):
            hub_name = "High-Altitude Ridge & Strategic Frontier"
        elif any(k in low for k in ("alley", "streetlamp", "museum", "vault")):
            hub_name = "Nocturnal City Avenue & Secured Vault"

    if len(script_places) < 2:
        if any(k in low for k in ("times of india", "newsroom", "journalist", "press")):
            interior_name = "Investigative Newsroom & Bank Audit Room"
        elif any(k in low for k in ("rbi", "ledger", "bank", "audit", "branch")):
            interior_name = "Bank Reconciliation Vault & Broker Office"
        elif any(k in low for k in ("lab", "server", "rocket", "factory")):
            interior_name = "Engineering Cleanroom & Telemetry Bay"

    if len(script_places) < 3 and any(k in low for k in ("cbi", "raid", "court", "committee", "arrest", "prison")):
        climax_name = "Raid Corridor & Inquiry Chamber"

    envs = [
        {
            "id": "LOC_01",
            "handle": "LOC_01",
            "name": hub_name,
            "region_era": f"{hub_name} in {region}, {era}",
            "lighting": bible["lighting_signature"],
            "props": bible["environment_props"],
            "palette": bible["color_grade"],
        },
        {
            "id": "LOC_02",
            "handle": "LOC_02",
            "name": interior_name,
            "region_era": f"{interior_name} in {region}, {era}",
            "lighting": bible["lighting_signature"],
            "props": bible["environment_props"],
            "palette": bible["color_grade"],
        },
        {
            "id": "LOC_03",
            "handle": "LOC_03",
            "name": climax_name,
            "region_era": f"{climax_name} in {region}, {era}",
            "lighting": bible["lighting_signature"] if is_rural_story else "high-contrast dramatic directional rim light with storm clouds or emergency interior glow",
            "props": bible["environment_props"],
            "palette": bible["color_grade"],
        },
    ]
    for env in envs:
        short_region = env["region_era"].split("(")[0].strip()
        env["establishing_prompt"] = (
            f"{env['id']} master establishing location plate in {style_env} matching @STYLE_REF_01: "
            f"{short_region}, {era}. Lighting: {env['lighting']}. {palette_lock}. "
            f"Key props: {env['props']}. Empty architectural/environmental scene with NO people — {loc_guard}"
        )
    return envs


def slice_words_zero_loss(words: List[str], target_words: int) -> List[List[str]]:
    chunks: List[List[str]] = []
    n = len(words)
    i = 0
    if target_words <= 1:
        while i < n:
            take = 2 if (i + 1 < n and len(words[i]) <= 2 and len(words[i + 1]) <= 3) else 1
            chunks.append(words[i : i + take])
            i += take
        return chunks
    min_w = max(1, int(round(target_words * 0.72)))
    max_w = max(min_w + 1, int(round(target_words * 1.28)))

    while i < n:
        remaining = n - i
        if remaining <= max_w:
            chunks.append(words[i:])
            break
        best_end = min(n, i + target_words)
        candidates: List[Tuple[int, int, int]] = []
        for end in range(i + min_w, min(n, i + max_w) + 1):
            w = words[end - 1]
            if w.endswith((".", "!", "?", "।", ";", "—")):
                candidates.append((0, abs(end - (i + target_words)), end))
            elif w.endswith((",", ":")):
                candidates.append((1, abs(end - (i + target_words)), end))
        if candidates:
            candidates.sort(key=lambda t: (t[0], t[1]))
            best_end = candidates[0][2]
        chunks.append(words[i:best_end])
        i = best_end
        if len(chunks) % 10 == 0:
            time.sleep(0.001)
    return chunks


_DANGLING_NEXT_TOKENS = {
    "का", "के", "की", "में", "पर", "से", "को", "ने", "है", "हैं", "था", "थे", "थी", "हूँ", "हो", "गया", "गई", "गए", "दिया", "लिया",
    "ka", "ke", "ki", "mein", "me", "par", "se", "ko", "ne", "hai", "hain", "tha", "the", "thi",
    "of", "in", "on", "to", "for", "with", "at", "by", "is", "are", "was", "were",
}
_DANGLING_END_TOKENS = {
    "a", "an", "the", "of", "in", "on", "to", "for", "with", "and", "or", "but", "my", "his", "her", "their", "our",
    "एक", "अपना", "अपनी", "अपने", "उसका", "उसकी", "उसके", "ये", "यह", "वह", "वो", "और", "पर", "कि",
}


def slice_words_time_synced(words: List[str], vo_words: List[Dict[str, Any]], clip_sec: float) -> List[List[str]]:
    """Slice words using real VO word timestamps so every visual beat locks to clean sentence/clause boundaries."""
    chunks: List[List[str]] = []
    n = len(words)
    i = 0
    min_vis = max(0.32, clip_sec * (0.60 if clip_sec < 1.5 else 0.66))
    min_punct_vis = max(0.32, clip_sec * (0.48 if clip_sec >= 1.5 else 0.50))
    hard_cap = clip_sec * (2.00 if clip_sec < 1.5 else 1.48)
    total_end = float(vo_words[min(n, len(vo_words)) - 1].get("end", clip_sec))
    prev_cut = 0.0

    while i < n:
        start_t = float(vo_words[i].get("start", 0.0)) if i < len(vo_words) else total_end
        rem_d = total_end - prev_cut
        if rem_d <= hard_cap or i == n - 1:
            chunks.append(words[i:])
            break
        # Split cleanly near midpoint when 2 beats remain so neither beat drops below min_vis.
        split_target = rem_d * 0.5 if (hard_cap < rem_d <= (hard_cap * 1.92) and rem_d * 0.5 >= min_vis) else clip_sec

        candidates: List[Tuple[int, float, int, float]] = []
        safe_fallback: Optional[Tuple[float, int, float]] = None
        fallback_end = i + 1
        end_t0 = float(vo_words[min(i, len(vo_words) - 1)].get("end", start_t + 0.25))
        nxt_st0 = float(vo_words[i + 1].get("start", end_t0)) if (i + 1) < len(vo_words) else total_end
        nxt_gap0 = max(0.0, nxt_st0 - end_t0)
        fallback_cut = (nxt_st0 - min(0.08, nxt_gap0 * 0.35)) if nxt_gap0 >= 0.02 else end_t0
        fallback_diff = 1e9
        for end in range(i + 1, n + 1):
            end_t = float(vo_words[min(end - 1, len(vo_words) - 1)].get("end", start_t + clip_sec))
            next_st = float(vo_words[end].get("start", end_t)) if end < len(vo_words) else total_end
            next_gap = max(0.0, next_st - end_t)
            cut_t = (next_st - min(0.08, next_gap * 0.35)) if next_gap >= 0.02 else end_t
            dur_vis = cut_t - prev_cut
            diff = abs(dur_vis - split_target)
            rem_after = total_end - cut_t
            if dur_vis <= hard_cap:
                if min_vis <= dur_vis and (rem_after == 0 or rem_after >= min_vis):
                    if safe_fallback is None or diff < safe_fallback[0]:
                        safe_fallback = (diff, end, cut_t)
                if diff < fallback_diff:
                    fallback_diff = diff
                    fallback_end = end
                    fallback_cut = cut_t
            if min_punct_vis <= dur_vis <= hard_cap:
                if 0 < rem_after < min_punct_vis:
                    continue
                w = words[end - 1]
                w_stripped = w.rstrip("\"'”’)]")
                w_clean = re.sub(r"^[\"'“‘(\[]+|[\"'”’.,!?;:।—–)\]]+$", "", w).lower()
                nxt_w = words[end] if end < n else ""
                nxt_clean = re.sub(r"^[\"'“‘(\[]+|[\"'”’.,!?;:।—–)\]]+$", "", nxt_w).lower()
                if nxt_w in ("—", "–"):
                    punct_rank = 4
                elif w_stripped.endswith((".", "!", "?", "।", ";")) or w.endswith("..."):
                    punct_rank = 0
                elif w in ("—", "–") or w_stripped.endswith((",", ":", "—", "–")) or next_gap >= 0.22:
                    punct_rank = 1
                elif dur_vis >= min_vis and next_gap >= 0.12 and nxt_clean not in _DANGLING_NEXT_TOKENS and w_clean not in _DANGLING_END_TOKENS:
                    punct_rank = 2
                elif dur_vis >= min_vis and (nxt_clean in _DANGLING_NEXT_TOKENS or w_clean in _DANGLING_END_TOKENS or w.startswith(('"', "“"))):
                    punct_rank = 4
                elif dur_vis >= min_vis:
                    punct_rank = 3
                else:
                    continue
                candidates.append((punct_rank, diff - (0.35 if next_gap >= 0.18 else 0.0), end, cut_t))
            elif dur_vis > hard_cap:
                break

        if candidates:
            candidates.sort(key=lambda t: (t[0], t[1]))
            best_end = candidates[0][2]
            prev_cut = candidates[0][3]
        elif safe_fallback is not None:
            best_end = safe_fallback[1]
            prev_cut = safe_fallback[2]
        else:
            best_end = max(i + 1, fallback_end)
            prev_cut = fallback_cut
        chunks.append(words[i:best_end])
        i = best_end
        if len(chunks) % 10 == 0:
            time.sleep(0.001)
    return chunks


def _smart_title_excerpt(raw_title: str, limit: int = 28) -> str:
    s = re.sub(r"\s+", " ", raw_title.strip())
    if len(s) <= limit:
        return s.upper()
    cut = s[:limit].rsplit(" ", 1)[0].rstrip(",;:-")
    return (cut if len(cut) >= 8 else s[:limit]).upper()


def choose_shot_type(
    text: str,
    idx: int,
    portrait_streak: int,
    aspect_ratio: str = "9:16",
    prev_shot: Optional[str] = None,
    total_beats: int = 0,
) -> str:
    low = text.lower()
    is_widescreen = str(aspect_ratio).strip() == "16:9"
    if is_widescreen:
        if idx == 0:
            cand = "pan_wide"
        elif total_beats >= 5 and idx >= total_beats - 1:
            cand = "crane_out"
        elif is_dialogue_beat(text):
            cand = "ots" if idx % 2 == 0 else "two_shot"
        elif any(k in low for k in ("map", "border", "country", "route", "region", "नक्शा", "सरहद")) and idx % 2 == 1:
            cand = "illustrated_map"
        elif any(k in low for k in ("reach", "phone", "hand", "screen", "scroll", "touch", "first step", "your own", "हाथ", "फोन", "स्क्रीन", "आप")):
            cand = "pov" if idx % 2 == 0 else "side_tracking"
        elif any(k in low for k in ("walk", "run", "chase", "street", "road", "path", "stride", "rush", "travel", "भाग", "चल", "रास्ता", "सड़क")):
            cand = "side_tracking" if idx % 2 == 0 else "reverse_tracking"
        elif any(k in low for k in ("loop", "habit", "corridor", "alley", "maze", "spiral", "curve", "pattern", "cycle", "लूप", "गली", "आदत", "चक्कर")):
            cand = "scurve_tracking"
        elif any(k in low for k in ("alarm", "shock", "panic", "sudden", "snap", "crash", "collapse", "flash", "झटका", "अलार्म", "अचानक", "धोखा")):
            cand = "whip_pan"
        elif any(k in low for k in ("stair", "rise", "tower", "power", "empire", "fear", "giant", "king", "institution", "ऊपर", "सीढ़ी", "डर", "बड़ा")):
            cand = "low_angle"
        elif any(k in low for k in ("think", "mind", "focus", "decision", "eye", "brain", "idea", "quiet", "दिमाग", "सोच", "आंख", "मनोविज्ञान")):
            cand = "push_in"
        elif any(k in low for k in ("two", "between", "friend", "partner", "contrast", "against", "together", "दोनों", "साथ", "सामने")):
            cand = "two_shot"
        elif any(k in low for k in ("reveal", "aftermath", "horizon", "world", "freedom", "entire", "future", "दुनिया", "आखिर", "नतीजा")):
            cand = "push_out" if idx % 2 == 0 else "crane_out"
        elif any(k in low for k in ("cheque", "receipt", "ledger", "document", "contract", "newspaper", "audit", "रसीद", "पर्ची")):
            cand = "object_insert"
        else:
            cand = CAMERA_TRACKING_16X9_SHOTS[idx % len(CAMERA_TRACKING_16X9_SHOTS)]

        if portrait_streak >= 2 and cand in (PORTRAIT_SHOTS | {"push_in"}):
            cand = "side_tracking" if idx % 2 == 0 else "scurve_tracking"
        if cand == prev_shot:
            rot = CAMERA_TRACKING_16X9_SHOTS
            pos_i = rot.index(cand) if cand in rot else idx
            cand = rot[(pos_i + 1) % len(rot)]
            if portrait_streak >= 2 and cand in (PORTRAIT_SHOTS | {"push_in"}):
                cand = rot[(pos_i + 2) % len(rot)]
        return cand

    if idx == 0:
        cand = "aerial_establishing"
    elif is_dialogue_beat(text):
        cand = "ots_interaction"
    elif any(k in low for k in ("map", "border", "glacier", "route", "city", "country", "ocean", "empire", "street", "नक्शा", "शहर", "सरहद")):
        cand = "illustrated_map" if idx % 2 == 1 else "aerial_establishing"
    elif any(k in low for k in ("panic", "trap", "cornered", "alarm", "shock", "countdown", "collapse", "betray", "जाल", "अलार्म", "खतरा", "धोखा", "झटका")):
        cand = "dutch_tension" if idx % 2 == 0 else "whip_transition"
    elif any(k in low for k in ("shadow", "secret", "anonymous", "silhouette", "spotlight", "myth", "truth", "legacy", "दिमाग", "मनोविज्ञान", "सच", "राज")):
        cand = "silhouette_metaphor"
    elif any(k in low for k in ("changed", "same", "mirror", "clock", "before", "after", "echo", "turning point", "साल", "महीने", "घड़ी", "वक्त")):
        cand = "match_cut_detail"
    elif any(k in low for k in ("cheque", "receipt", "ledger", "document", "file", "report", "contract", "letter", "newspaper", "audit", "blueprint", "पर्चियां", "रसीद", "बिल", "स्क्रीन", "फोन", "बटन")):
        cand = "object_insert" if idx % 2 == 0 else "top_down_desk"
    elif any(k in low for k in ("crowd", "market", "floor", "protest", "traders", "army", "soldiers", "public", "streets", "लोग", "भीड़", "बाजार")):
        cand = "layered_crowd"
    elif any(k in low for k in ("office", "desk", "meeting", "director", "governor", "ceo", "broker", "founder", "judge", "दफ्तर", "ऑफिस", "कंपनी")):
        cand = "portrait_office"
    else:
        cand = SHOT_ROTATION[idx % len(SHOT_ROTATION)]

    if cand in PORTRAIT_SHOTS and portrait_streak >= 2:
        cand = "silhouette_metaphor" if idx % 3 == 0 else ("object_insert" if idx % 2 == 0 else "wide_environment")
    return cand


# Rich, balanced 2.5D Documentary Motion Graphics pacing (~28%–45% of beats, breathing cleanly every 2–3 beats)
MIN_CUTOUT_BEAT_GAP = 3
MIN_CUTOUT_SEC_GAP = 9.0


def classify_story_beat_role(act_num: int, idx: int, total_beats: int, text: str, dialogue: bool) -> Tuple[str, str]:
    """Assign a documentary director's narrative role and emotional pacing cue to every beat."""
    low = text.lower()
    if idx == 0:
        return "cold_open_hook", "Immediate atmospheric intrigue that pulls the viewer in within 3 seconds"
    if dialogue:
        return "dramatic_micro_dialogue", "Focused human tension with direct lip-synced delivery"
    if any(k in low for k in ("crash", "collapse", "panic", "raid", "arrest", "explosion", "vanish", "shock", "chaos")):
        return "climax_surge", "Urgent high-stakes escalation with kinetic visual momentum"
    if any(k in low for k in ("secret", "hidden", "anonymous", "fake", "empty", "missing", "leaked", "discovered", "without")):
        return "revelation_twist", "Quiet investigative reveal shifting viewer understanding"
    if act_num == 6 or idx >= total_beats - 2:
        return "circular_aftermath", "Reflective cinematic closure linking back to the opening hook"
    if act_num in (2, 3):
        return "rising_mechanism", "Clear visual storytelling showing how the system or ambition builds"
    if act_num in (4, 5):
        return "countdown_escalation", "Tightening dramatic pressure building toward the inevitable break"
    return "grounded_progression", "Natural documentary storytelling advancing character and place"


def build_continuity_bridge(prev_shot: Optional[str], shot_type: str, act_changed: bool) -> str:
    """Create a shot-to-shot visual continuity note for the Prompt Architect & Smooth Editor."""
    if not prev_shot:
        return "Opening master frame establishing scale, period atmosphere, and lighting palette"
    if act_changed:
        return f"Motivated chapter shift from {prev_shot} into fresh {shot_type} vista with tonal reset"
    if prev_shot in ("aerial_establishing", "wide_environment") and shot_type in ("medium_action", "portrait_office", "facial_closeup", "ots_interaction"):
        return f"Classic documentary cut-in from wide {prev_shot} directly onto human focus ({shot_type})"
    if shot_type in ("object_insert", "top_down_desk"):
        return f"Smooth visual cutaway from {prev_shot} into tactile detail insert preserving lighting direction"
    return f"Seamless editorial match-flow from {prev_shot} into {shot_type} maintaining consistent screen direction and color grade"


_LEADING_FILLER_TOKENS = {
    "इसलिए", "लेकिन", "क्योंकि", "ताकि", "और", "वे", "ये", "यह", "वह", "तो", "पर",
    "so", "but", "and", "because", "then", "while", "when", "they", "it",
}
_BAD_PHRASE_START_TOKENS = _LEADING_FILLER_TOKENS | {
    "का", "के", "की", "में", "पर", "से", "को", "ने", "भर", "ही", "भी", "तक",
    "of", "the", "a", "an", "to", "in", "on", "for", "with", "that", "which", "is", "are",
}


def _extract_bubble_phrase(text: str) -> str:
    """Extract a short natural comic dialogue/thought phrase (2-6 words) focusing on the thought/question."""
    s = re.sub(r"\s+", " ", text.strip())
    q = re.search(r'["“]([^"”]{3,48})["”]', s)
    if q:
        return q.group(1).strip()
    clauses = [c.strip() for c in re.split(r"[।.!?]+", s) if c.strip()]
    clause = next((c for c in clauses if any(k in c.lower() for k in ("?", "सोच", "अलार्म", "दिमाग", "think", "later", "alarm"))), clauses[0] if clauses else s)
    # Prefer a complete inner clause after natural Hindi/English pivot tokens
    for sep_re in (r"\s*,\s*", r"\s+(?:ही|तो)\s+", r"\s+(?:that|so|then)\s+"):
        parts = [p.strip() for p in re.split(sep_re, clause, maxsplit=1) if p.strip()]
        if len(parts) == 2 and 2 <= len(parts[1].split()) <= 6:
            right_w = parts[1].split()
            while len(right_w) > 3 and right_w[0].lower().strip(",;:") in _LEADING_FILLER_TOKENS:
                right_w = right_w[1:]
            return " ".join(right_w).rstrip(",;:") + ("?" if "?" in s and not parts[1].endswith("?") else "")
    words = clause.split()
    if len(words) <= 6:
        while len(words) > 3 and words[0].lower().strip(",;:") in _LEADING_FILLER_TOKENS:
            words = words[1:]
        out = " ".join(words)
        return out + ("?" if "?" in s and not out.endswith("?") else "")
    # Prefer trailing focal phrase without slicing right in front of a case postposition
    if any(k in clause for k in ("ही ", "तो ", "का ", "is ", "the ")):
        start_idx = max(0, len(words) - 6)
        while start_idx < len(words) - 3 and words[start_idx].lower().strip(",;:") in _BAD_PHRASE_START_TOKENS:
            if start_idx > 0 and words[start_idx].lower().strip(",;:") in ("का", "के", "की", "of") and len(words) - (start_idx - 1) <= 6:
                start_idx -= 1
                break
            start_idx += 1
        tail = words[start_idx:]
        return " ".join(tail).rstrip(",;:") + ("?" if "?" in s else "")
    return " ".join(words[:5]).rstrip(",;:") + ("?" if "?" in s else "...")


def _extract_blur_type_pair(text: str) -> Tuple[str, str]:
    """Split a punchy narration beat into a subtle kicker setup + complete bold hero impact headline (Image-2 look)."""
    s = re.sub(r'["“”]+', "", re.sub(r"\s+", " ", text.strip())).rstrip("।.!?,;: ")
    # Split cleanly at natural clause connectors or comma first
    m_split = re.search(r"(\s*,\s*|\s+(?:ही|तो|लेकिन|जबकि|while|so|then|that)\s+)", s, re.IGNORECASE)
    if m_split:
        sep = m_split.group(1)
        left = s[: m_split.start()].strip()
        right = s[m_split.end() :].strip()
        # Keep emphatic particle "ही" on left kicker if natural (e.g., "शून्य कीमत देखते ही")
        if sep.strip() == "ही" and len(left.split()) <= 4:
            left = f"{left} ही".strip()
        r_words = right.split()
        while len(r_words) > 2 and r_words[0].lower() in _LEADING_FILLER_TOKENS:
            r_words = r_words[1:]
        if len(left.split()) >= 2 and len(r_words) >= 2:
            # Keep full short hero clause (up to 6 words / 34 chars) so trailing nouns are never chopped
            if len(r_words) <= 6 and len(" ".join(r_words)) <= 34:
                hero = " ".join(r_words)
            else:
                hero = " ".join(r_words[:5])
            return " ".join(left.split()[-5:]), hero
    words = s.split()
    if len(words) <= 3:
        return "", s
    split_at = max(2, min(len(words) - 2, len(words) // 2))
    k_words = words[max(0, split_at - 4) : split_at]
    h_tail = words[split_at:]
    hero = " ".join(h_tail) if (len(h_tail) <= 6 and len(" ".join(h_tail)) <= 34) else " ".join(h_tail[:5])
    return " ".join(k_words), hero


def _extract_minimal_keyword(text: str) -> Tuple[str, str]:
    """Extract clean, meaningful editorial typography phrase (balanced natural setup + focal words, no 1-word orphans)."""
    m = METRIC_REGEX.search(text)
    if m:
        return "", m.group(0).strip()
    words = [re.sub(r"^[(\"'“]+|[.,!?;:।\"'”)\]]+$", "", w) for w in text.split()]
    words = [w for w in words if len(w) >= 2]
    while len(words) > 2 and words[0].lower() in _BAD_PHRASE_START_TOKENS:
        words = words[1:]
    _num_words = {"एक", "दो", "तीन", "चार", "पांच", "पाँच", "छह", "सात", "आठ", "नौ", "दस", "सौ", "हजार", "लाख", "करोड़", "one", "two", "three", "four", "five", "six", "ten", "hundred", "thousand"}
    _unit_words = {"हजार", "लाख", "करोड़", "रुपये", "साल", "दिन", "घंटे", "बार", "मिनट", "लोग", "week", "weeks", "year", "years", "month", "months", "day", "days", "hour", "hours", "minute", "minutes", "dollars", "times"}
    for i, w in enumerate(words):
        if w.lower() in _num_words and i + 1 < len(words):
            end_i = min(len(words), i + 2)
            while end_i < len(words) and words[end_i].lower() in (_num_words | _unit_words) and (end_i - i) < 3:
                end_i += 1
            num_phrase = " ".join(words[i:end_i])
            # Attach meaningful trailing 2-word tail (e.g., "four weeks / every year") instead of an orphan single verb
            if end_i + 2 <= len(words) and not any("\u0900" <= ch <= "\u097f" for ch in num_phrase):
                tail = " ".join(words[end_i : end_i + 2])
                return num_phrase.capitalize(), tail
            return "", num_phrase
    picked = words[:4] if len(words) >= 4 else words[:3]
    if len(picked) >= 2 and picked[-1].lower() in _num_words and len(words) > len(picked):
        picked = words[: len(picked) + 1]
    if len(picked) == 4:
        return " ".join(picked[:2]), " ".join(picked[2:])
    return "", " ".join(picked)


def detect_evidence_cutout(
    text: str,
    idx: int,
    start_sec: float,
    total_beats: int,
    act_num: int,
    niche_bible: Dict[str, Any],
    last_cutout_beat: int,
    last_cutout_sec: float,
    cutout_count_so_far: int,
    design_rotation: Optional[List[str]] = None,
    act_changed: bool = False,
    act_label: str = "",
    introduced_char: Optional[Dict[str, Any]] = None,
    storyboard_mg: Optional[Dict[str, Any]] = None,
    editorial_mode: str = "editorial_25d",
    is_image_only: bool = False,
    visual_style: str = "pixar_3d_cartoon",
    last_design: str = "",
    blur_count_so_far: int = 0,
) -> Optional[Dict[str, Any]]:
    """
    2.5D Documentary Motion Graphics & Scene-Native Typography Scheduler:
      - Honors explicit LLM-authored `storyboard_mg` first (exact stats, bubbles, typography, charts)
      - In `image_only` mode, rotates organically across scene-native speech/thought bubbles,
        Image-2 optical-blur full typography moments (`blur_type_card`), subtle Manim minimal pins
        (`minimal_type_pin`), and metric widgets so stills stay engaging without feeling pasted on
      - Preserves strict variety (zero back-to-back identical designs) and breathing scenic beats
    """
    cutout_cfg = niche_bible["cutout_style"]
    anim_cycle = ("slide_fade_up", "slide_up_slow", "fade_in", "slide_fade_up")
    designs = design_rotation or [
        "stat_callout", "lower_third_subject", "polaroid_pin", "comparison_card",
        "growth_chart", "newspaper_strip", "timeline_milestone", "quote_highlight", "redacted_dossier",
    ]
    next_design = designs[cutout_count_so_far % len(designs)]

    def _clean_excerpt(raw_txt: str, limit: int = 58) -> str:
        s = re.sub(r"\s+", " ", raw_txt.strip())
        if len(s) <= limit:
            return s
        return s[:limit].rsplit(" ", 1)[0].rstrip(",;:") + "..."

    def make_card(
        c_type: str,
        label: str,
        headline: str,
        excerpt: str,
        design: str,
        position: Optional[str] = None,
        extra: Optional[Dict[str, Any]] = None,
    ) -> Dict[str, Any]:
        is_scene_adaptive = design in (
            "speech_bubble", "thought_bubble", "minimal_type_pin",
            "creative_callout_transparent", "editorial_kpi_transparent",
        )
        default_pos = (
            "center" if design in ("anidoc_era_title", "blur_type_card")
            else ("" if is_scene_adaptive
                  else ("bottom_left" if design in ("lower_third_subject", "anidoc_corner_tag")
                        else ("bottom_center" if design == "anidoc_floating_name"
                              else ("full_frame" if design == "camcorder_hud"
                                    else ("top_left" if design == "chapter_card"
                                          else ("top_right" if cutout_count_so_far % 2 == 0 else "top_left"))))))
        )
        return {
            "type": c_type,
            "design": design,
            "anim": "fade_in" if design in ("anidoc_era_title", "anidoc_corner_tag", "anidoc_floating_name", "camcorder_hud", "blur_type_card") else anim_cycle[cutout_count_so_far % len(anim_cycle)],
            "label": label,
            "headline": headline,
            "excerpt": excerpt,
            "position": position if position is not None else default_pos,
            "accent_hex": cutout_cfg["accent_hex"],
            "highlight_hex": cutout_cfg["highlight_hex"],
            "card_bg": cutout_cfg["card_bg"],
            "card_ink": cutout_cfg["card_ink"],
            "sfx_cue": "cutout_highlight_soft",
            **({"extra": extra} if extra else {}),
        }

    # 1. Explicit LLM Storyboard Motion Graphic always wins (including explicit {"design": "none"} suppression)
    if isinstance(storyboard_mg, dict):
        if storyboard_mg.get("design") in ("none", "off", "false"):
            return None
        if storyboard_mg.get("design"):
            return make_card(
                c_type=storyboard_mg.get("type", "motion_graphic"),
                label=str(storyboard_mg.get("label") or ("" if str(storyboard_mg.get("design")).startswith(("anidoc_", "blur_", "speech_", "thought_", "minimal_")) else cutout_cfg["header_label"])),
                headline=str(storyboard_mg.get("headline") or ""),
                excerpt=str(storyboard_mg.get("excerpt") or ""),
                design=str(storyboard_mg.get("design")),
                position=storyboard_mg.get("position"),
                extra=storyboard_mg.get("extra"),
            )

    # Cinema Story Mode (Sparrow / Train clean storytelling): NEVER auto-spam bubbles/cards over full-bleed artwork!
    if editorial_mode == "cinema_story":
        return None

    if total_beats < 4:
        return None
    is_anidoc_clean = editorial_mode == "anidoc_cinema"
    max_graphics = max(2, int(math.floor(total_beats * (0.28 if is_image_only else (0.26 if is_anidoc_clean else 0.30)))))
    if cutout_count_so_far >= max_graphics:
        return None

    low = text.lower()
    metric = METRIC_REGEX.search(text)
    date_hit = DATE_REGEX.search(text) or HINDI_DATE_REGEX.search(text)
    has_dialogue_or_thought = is_dialogue_beat(text) or ("?" in text) or any(
        k in low for k in ("soch", "think", "wonder", "later", "alarm", "brain", "mind", "सोच", "दिमाग", "अलार्म", "कहते")
    )
    has_impact_turn = ("!" in text) or any(
        k in low for k in ("so i ", "built", "secret", "truth", "never", "actually", "instead", "varna", "asal mein", "वरना", "असल में", "यहीं से", "तुरंत", "सबसे")
    )

    has_calc = any(
        k in low
        for k in (
            "per month", "every month", "times", "multiply", "divided", "total", "equals", "totaled",
            "formula", "calculate", "calculation", "profit", "loss", "margin", "ratio", "cycles",
            "हर महीने", "कुल", "हिसाब", "गुणा", "नुकसान", "मुनाफा", "ब्याज", "×", "=",
        )
    )
    has_revelation = any(
        k in low
        for k in (
            "golden rule", "key lesson", "core truth", "turning point", "never forget",
            "most important", "real secret", "सबसे बड़ा सच", "असली राज", "निष्कर्ष",
        )
    )
    has_chart_cue = any(k in low for k in ("compounding", "कंपाउंडिंग", "growth", "exponential", "doubled", "billion", "मिलियन", "करोड़", "interest", "return", "chart", "surge", "rally"))
    has_contrast_cue = any(k in low for k in (" vs ", "versus", "लेकिन", "जबकि", "दूसरी तरफ", "opposite", "rich vs", "wealthy", "अंतर", "फर्क"))
    has_strong_data_need = bool((has_calc and metric) or metric or has_chart_cue or has_contrast_cue)

    if is_anidoc_clean and idx == 0 and date_hit:
        return make_card("era_title", "", date_hit.group(0).strip().upper(), "", "anidoc_era_title", position="center")

    # Only emit chapter openers on long-form documentaries (>= 18 beats) when beat has no higher-priority data graphic
    if act_changed and total_beats >= 18 and act_num in (1, 3, 5) and not has_strong_data_need and (idx - last_cutout_beat) >= 2 and (start_sec - last_cutout_sec) >= 8.0:
        clean_act = act_label.split(":", 1)[-1].strip() if ":" in act_label else act_label
        if is_anidoc_clean:
            if date_hit:
                return make_card("era_title", clean_act.upper(), date_hit.group(0).strip().upper(), "", "anidoc_era_title", position="center")
            if act_num == 3:
                return make_card("corner_tag", "", clean_act.upper(), "", "anidoc_corner_tag", position="bottom_left")
            if act_num == 5:
                return make_card("spotlight_insight", f"ACT 0{act_num}", clean_act.upper(), "", "particle_highlight", position="bottom_center")
            return make_card("era_title", f"CHAPTER 0{act_num}", clean_act.upper(), "", "anidoc_era_title", position="center")
        return make_card("chapter_opener", f"CHAPTER 0{act_num}", clean_act.upper(), "", "chapter_card", position="top_left")

    if introduced_char and idx >= 1 and (idx - last_cutout_beat) >= 2 and not (is_image_only and has_dialogue_or_thought):
        c_name = str(introduced_char.get("name") or introduced_char.get("id"))
        c_role = str(introduced_char.get("role") or "Documentary Subject")
        _generic_names = {"subject 1", "subject 2", "protagonist / central figure", "investigator / counterpart", "narrator", "speaker"}
        if c_name.lower() not in _generic_names and not (is_image_only and "subject" in c_role.lower()):
            if is_anidoc_clean:
                return make_card("subject_id", "", c_name, "", "anidoc_floating_name", position="bottom_center")
            return make_card("subject_id", c_role.upper(), c_name, c_role, "lower_third_subject", position="bottom_left")

    if idx == 0 or idx >= total_beats - 1:
        if is_image_only and idx == total_beats - 1 and blur_count_so_far < max(1, total_beats // 6) and last_design != "blur_type_card":
            k_txt, h_txt = _extract_blur_type_pair(text)
            if h_txt:
                return make_card("typography_focus", k_txt, h_txt, "", "blur_type_card", position="center")
        return None

    if is_image_only:
        # Restrained documentary cadence in editorial_25d image_only mode: leave breathing room so art never feels cluttered
        beat_gap_req = 3 if last_design == "blur_type_card" else 2
        if (idx - last_cutout_beat) <= beat_gap_req:
            return None
        max_blur = max(1, int(round(total_beats * 0.12)))
        if (has_impact_turn or has_revelation or (act_changed and total_beats >= 12)) and blur_count_so_far < max_blur and last_design != "blur_type_card" and idx >= 2:
            k_txt, h_txt = _extract_blur_type_pair(text)
            if h_txt:
                return make_card("typography_focus", k_txt, h_txt, "", "blur_type_card", position="center")
        if has_dialogue_or_thought and last_design not in ("thought_bubble", "speech_bubble"):
            b_txt = _extract_bubble_phrase(text)
            is_spoken = is_dialogue_beat(text)
            d_kind = "speech_bubble" if is_spoken else "thought_bubble"
            return make_card("dialogue_bubble", "", b_txt, "", d_kind, position="")
        if metric and last_design != "editorial_kpi_transparent":
            return make_card("metric_counter", cutout_cfg["header_label"], metric.group(0).strip(), "", "editorial_kpi_transparent", position="")
        if last_design != "minimal_type_pin":
            sub_kw, main_kw = _extract_minimal_keyword(text)
            if main_kw:
                return make_card("scene_typography", sub_kw, main_kw, "", "minimal_type_pin", position="")

    if (idx - last_cutout_beat) < MIN_CUTOUT_BEAT_GAP or (start_sec - last_cutout_sec) < MIN_CUTOUT_SEC_GAP:
        return None

    if is_anidoc_clean:
        if has_calc and metric:
            return make_card("calculation", "Visual Breakdown", metric.group(0).strip(), _clean_excerpt(text, 48), "calculation_visual", position="bottom_center")
        if metric and "%" in metric.group(0):
            return make_card("kpi_ring", cutout_cfg["header_label"], metric.group(0).strip(), _clean_excerpt(text, 48), "apple_kpi_ring", position="top_right")
        if metric:
            return make_card("metric_counter", cutout_cfg["header_label"], metric.group(0).strip(), _clean_excerpt(text, 48), "number_counter", position="top_right")
        if date_hit:
            return make_card("corner_tag", "", date_hit.group(0).strip(), "", "anidoc_corner_tag", position="bottom_left")
        if has_revelation:
            return make_card("spotlight_insight", "Key Takeaway", _clean_excerpt(text, 34), _clean_excerpt(text, 56), "particle_highlight", position="bottom_center")
        return None

    if has_calc and metric:
        return make_card("calculation", "Visual Calculation", metric.group(0).strip(), _clean_excerpt(text, 48), "calculation_visual", position="bottom_center")

    if has_chart_cue:
        hero = metric.group(0).strip() if metric else "Compounding Curve"
        return make_card("data_chart", "Data Visualization", hero, _clean_excerpt(text, 48), "animated_growth_chart", position="top_right")

    if has_contrast_cue:
        return make_card(
            "comparison",
            "Key Contrast",
            _clean_excerpt(text, 42),
            _clean_excerpt(text, 54),
            "animated_comparison",
            position="bottom_center",
            extra={
                "left_title": "Surface",
                "left_value": _clean_excerpt(text, 28),
                "right_title": "Reality",
                "right_value": "Hidden Truth",
            },
        )

    if metric and "%" in metric.group(0):
        return make_card("kpi_ring", cutout_cfg["header_label"], metric.group(0).strip(), _clean_excerpt(text, 52), "apple_kpi_ring", position="top_right")

    if metric:
        return make_card("metric_counter", cutout_cfg["header_label"], metric.group(0).strip(), _clean_excerpt(text, 52), "number_counter", position="top_right")

    if date_hit:
        return make_card("date_highlight", "Timeline Milestone", date_hit.group(0).strip(), _clean_excerpt(text, 52), "animated_timeline", position="bottom_center")

    if any(k in low for k in ("front-page", "newspaper", "headline", "photograph", "photo", "published", "magazine", "times of india", "cover story", "अखबार", "पर्चियां", "रसीद", "वसीयत")):
        head = "Times of India" if "times of india" in low else ("Front-Page Exposé" if "front-page" in low else ("Archival Record" if "वसीयत" in low else "Archival Press"))
        return make_card("archival_photo", "Archival Press", head, _clean_excerpt(text, 54), "apple_notification", position="top_center")

    if any(k in low for k in ("secret", "classified", "leaked", "audit", "cbi", "dossier", "missing", "mismatch", "fake", "seize", "छिपा", "जाल", "जांच", "सबूत", "bankrupt", "दिवालिया")):
        head = "Audit Mismatch" if ("audit" in low or "mismatch" in low) else ("Bankruptcy Record" if ("bankrupt" in low or "दिवालिया" in low) else "Case Exhibit")
        return make_card("document_excerpt", cutout_cfg["header_label"], head, _clean_excerpt(text, 54), "redacted_dossier")

    if has_revelation:
        return make_card("key_insight", "Key Takeaway", _clean_excerpt(text, 34), _clean_excerpt(text, 58), "particle_highlight", position="bottom_center")

    return None


def build_sub_beats(duration_sec: float, sub_count: int, shot_type: str) -> List[Dict[str, Any]]:
    if sub_count <= 1:
        return [{"sub_index": 1, "offset_start_sec": 0.0, "offset_end_sec": round(duration_sec, 3), "direction": f"Single cohesive motion on {shot_type}"}]
    stages = [
        "Establish 3-layer foreground/midground depth and lighting atmosphere",
        "Smooth eased V-Zoom push-in onto primary narrative focal cue",
        "Subtle angle/attention shift onto secondary evidence or character reaction",
        "Controlled hold & seamless audio J-cut lead into next beat",
    ]
    step = duration_sec / sub_count
    return [
        {
            "sub_index": k + 1,
            "offset_start_sec": round(k * step, 3),
            "offset_end_sec": round((k + 1) * step, 3),
            "direction": stages[k % len(stages)],
        }
        for k in range(sub_count)
    ]


def _align_vo_words_to_tokens(
    raw_words: List[str],
    vo_words: Optional[List[Dict[str, Any]]],
    total_audio_dur: float = 0.0,
) -> Optional[List[Dict[str, Any]]]:
    """Align external vo_words onto exact raw_words sequence (1:1 fast-path or phonetic DP remap)."""
    if not vo_words or not raw_words:
        return None
    if len(vo_words) == len(raw_words):
        return vo_words
    asr_tuples: List[Tuple[str, float, float]] = [
        (str(w.get("word", "")), float(w.get("start", 0.0)), float(w.get("end", 0.0)))
        for w in vo_words
        if str(w.get("word", "")).strip()
    ]
    if not asr_tuples:
        return None
    eff_dur = max(float(total_audio_dur or 0.0), asr_tuples[-1][2])
    return _align_tokens_dp(raw_words, asr_tuples, eff_dur)


def compute_beat_windows_from_slices(
    word_slices: List[List[str]],
    aligned_vo_words: List[Dict[str, Any]],
    total_audio_dur: float = 0.0,
    min_beat_dur: float = 0.35,
) -> List[Dict[str, float]]:
    """
    Convert word-level spoken timestamps into strictly contiguous visual beat windows.
    Absorbs natural breath pauses right up to ~80ms before the next beat's first spoken
    syllable so FFmpeg concat/xfade clips match the audio clock with ZERO cumulative drift.
    """
    n_beats = len(word_slices)
    if n_beats == 0:
        return []

    spoken_bounds: List[Tuple[float, float]] = []
    cursor = 0
    vo_n = len(aligned_vo_words)
    for w_slice in word_slices:
        if vo_n == 0:
            spoken_bounds.append((0.0, 0.0))
            continue
        i0 = min(cursor, vo_n - 1)
        i1 = min(vo_n - 1, cursor + max(1, len(w_slice)) - 1)
        sp_st = float(aligned_vo_words[i0].get("start", 0.0))
        sp_en = max(sp_st + 0.05, float(aligned_vo_words[i1].get("end", sp_st + 0.25)))
        spoken_bounds.append((sp_st, sp_en))
        cursor += len(w_slice)

    last_sp_en = spoken_bounds[-1][1]
    final_end = round(max(last_sp_en, float(total_audio_dur or 0.0), min_beat_dur), 3)

    windows: List[Dict[str, float]] = []
    prev_cut = 0.0
    for idx in range(n_beats):
        sp_st, sp_en = spoken_bounds[idx]
        if idx == n_beats - 1:
            end_t = max(round(prev_cut + min_beat_dur, 3), final_end)
        else:
            nxt_st, _ = spoken_bounds[idx + 1]
            gap = nxt_st - sp_en
            if gap >= 0.02:
                # Sharp millisecond-exact cut (~1 frame / <=33ms before next spoken syllable — zero premature drift!).
                lead_in = min(0.033, gap * 0.25)
                cut_t = nxt_st - lead_in
            else:
                cut_t = (sp_en + nxt_st) * 0.5
            # Leave enough runway for remaining beats while honoring min_beat_dur where safe.
            rem_reserve = (n_beats - 1 - idx) * min_beat_dur
            max_safe = max(prev_cut + min_beat_dur, final_end - rem_reserve)
            end_t = round(max(prev_cut + min_beat_dur, min(cut_t, max_safe)), 3)
            # Never truncate mid-word inside a clean gap unless rem_reserve prevents it.
            if gap >= 0.02 and sp_en <= max_safe:
                end_t = max(end_t, round(min(sp_en + min(0.04, gap * 0.5), nxt_st), 3))

        windows.append(
            {
                "start_sec": round(prev_cut, 3),
                "end_sec": round(end_t, 3),
                "duration_sec": round(end_t - prev_cut, 3),
                "spoken_start_sec": round(sp_st, 3),
                "spoken_end_sec": round(sp_en, 3),
            }
        )
        prev_cut = round(end_t, 3)
    return windows


def sync_script_pkg_to_vo(
    script_pkg: Dict[str, Any],
    vo_words: Optional[List[Dict[str, Any]]] = None,
    vo_audio_dur: float = 0.0,
) -> Dict[str, Any]:
    """Return a synchronized copy of script_pkg aligned contiguously to vo_words & actual audio duration.
    Honors exact director-supplied `custom_beat_sync` cut points without overwriting them."""
    pkg = copy.deepcopy(script_pkg)
    beats = pkg.get("beats") or []
    if not beats:
        return pkg

    if pkg.get("custom_beat_sync"):
        if vo_audio_dur > 0.0 and float(beats[-1].get("end_sec", 0.0)) < vo_audio_dur:
            beats[-1]["end_sec"] = round(vo_audio_dur, 3)
            beats[-1]["duration_sec"] = round(beats[-1]["end_sec"] - float(beats[-1]["start_sec"]), 3)
        final_dur = round(float(beats[-1]["end_sec"]), 3)
        pkg["estimated_runtime_sec"] = final_dur
        pkg["estimated_runtime_min"] = round(final_dur / 60.0, 2)
        return pkg

    word_slices = [normalize_tokens(b.get("narration", "")) for b in beats]
    raw_words = [w for s in word_slices for w in s]
    aligned_vo = _align_vo_words_to_tokens(raw_words, vo_words, total_audio_dur=vo_audio_dur) if raw_words else None

    if aligned_vo:
        windows = compute_beat_windows_from_slices(word_slices, aligned_vo, total_audio_dur=vo_audio_dur)
    elif vo_audio_dur > 0.0 and float(beats[-1].get("end_sec", 0.0)) > 0.0:
        cur_end = float(beats[-1]["end_sec"])
        scale = vo_audio_dur / cur_end if abs(vo_audio_dur - cur_end) > 0.03 else 1.0
        windows = []
        prev_t = 0.0
        for idx, b in enumerate(beats):
            end_t = round(vo_audio_dur, 3) if idx == len(beats) - 1 else round(max(prev_t + 0.35, float(b["end_sec"]) * scale), 3)
            windows.append(
                {
                    "start_sec": round(prev_t, 3),
                    "end_sec": end_t,
                    "duration_sec": round(end_t - prev_t, 3),
                    "spoken_start_sec": round(prev_t, 3),
                    "spoken_end_sec": end_t,
                }
            )
            prev_t = end_t
    else:
        return pkg

    for b, win in zip(beats, windows):
        b["start_sec"] = win["start_sec"]
        b["end_sec"] = win["end_sec"]
        b["duration_sec"] = win["duration_sec"]
        b["spoken_start_sec"] = win["spoken_start_sec"]
        b["spoken_end_sec"] = win["spoken_end_sec"]
        if isinstance(b.get("sub_beats"), list) and len(b["sub_beats"]) > 0:
            sb_cnt = len(b["sub_beats"])
            each = round(win["duration_sec"] / sb_cnt, 3)
            for s_idx, sb in enumerate(b["sub_beats"]):
                sb["offset_sec"] = round(s_idx * each, 3)
                sb["duration_sec"] = round(win["duration_sec"] - s_idx * each, 3) if s_idx == sb_cnt - 1 else each

    final_dur = round(float(beats[-1]["end_sec"]), 3)
    pkg["estimated_runtime_sec"] = final_dur
    pkg["estimated_runtime_min"] = round(final_dur / 60.0, 2)
    return pkg


def _parse_beat_sync_entries(beat_sync: Any) -> List[Dict[str, Any]]:
    """Normalize plans/vo_beat_sync.json (dict with 'beats'/'scenes' list OR plain list) into ordered beat timing entries."""
    if not beat_sync:
        return []
    raw_list = beat_sync
    if isinstance(beat_sync, dict):
        raw_list = beat_sync.get("beats") or beat_sync.get("scenes") or []
    if not isinstance(raw_list, list):
        return []
    entries: List[Dict[str, Any]] = []
    for i, item in enumerate(raw_list):
        if not isinstance(item, dict):
            continue
        st = item.get("start_sec", item.get("start"))
        en = item.get("end_sec", item.get("end"))
        if st is None or en is None:
            continue
        st_f = float(st)
        en_f = float(en)
        if en_f <= st_f:
            continue
        entries.append({
            "beat_index": int(item.get("beat_index") or item.get("beat") or item.get("scene") or (i + 1)),
            "start_sec": round(st_f, 3),
            "end_sec": round(en_f, 3),
            "duration_sec": round(en_f - st_f, 3),
            "narration": str(item.get("narration") or item.get("text") or item.get("vo_text") or "").strip(),
            "camera_move": str(item.get("camera_move") or item.get("motion_profile") or item.get("camera") or "").strip(),
            "transition_in": str(item.get("transition_in") or item.get("transition_hint") or item.get("transition") or "").strip(),
            "overlap_frames": item.get("overlap_frames", item.get("xfade_frames")),
            "visual_action": str(item.get("visual_action") or item.get("visual_direction") or item.get("scene_summary") or item.get("label") or "").strip(),
        })
    return entries


def _slice_words_into_beat_sync(
    raw_words: List[str],
    bs_entries: List[Dict[str, Any]],
    aligned_vo_words: Optional[List[Dict[str, Any]]],
) -> Tuple[List[List[str]], List[Dict[str, float]]]:
    """Partition raw_words into exact vo_beat_sync.json time windows with 100% zero-narration-loss guarantee."""
    n_beats = len(bs_entries)
    windows: List[Dict[str, float]] = [
        {
            "start_sec": e["start_sec"],
            "end_sec": e["end_sec"],
            "duration_sec": e["duration_sec"],
            "spoken_start_sec": e["start_sec"],
            "spoken_end_sec": e["end_sec"],
        }
        for e in bs_entries
    ]
    # Fast-path 1: if beat_sync carries exact narration slices matching raw_words verbatim
    if all(e["narration"] for e in bs_entries):
        cand_slices = [normalize_tokens(e["narration"]) for e in bs_entries]
        if [w for s in cand_slices for w in s] == raw_words:
            return cand_slices, windows

    # Fast-path 2: assign aligned VO words into beat_sync windows by word midpoint timestamp
    if aligned_vo_words and len(aligned_vo_words) == len(raw_words):
        slices: List[List[str]] = [[] for _ in range(n_beats)]
        b_idx = 0
        for tok, vw in zip(raw_words, aligned_vo_words):
            mid = 0.5 * (float(vw.get("start", 0.0)) + float(vw.get("end", 0.0)))
            while b_idx < n_beats - 1 and mid >= bs_entries[b_idx]["end_sec"]:
                b_idx += 1
            slices[b_idx].append(tok)
        # Ensure zero empty visual beats by borrowing only if possible, while keeping exact token order
        if all(len(s) > 0 for s in slices) or len(raw_words) < n_beats:
            return slices, windows

    # Fallback: proportional duration-weighted slice over raw_words (100% lossless)
    total_d = max(0.1, sum(e["duration_sec"] for e in bs_entries))
    slices = []
    cursor = 0
    for idx, e in enumerate(bs_entries):
        if idx == n_beats - 1:
            slices.append(raw_words[cursor:])
        else:
            rem_beats = n_beats - 1 - idx
            rem_words = len(raw_words) - cursor
            want = max(1, int(round((e["duration_sec"] / total_d) * len(raw_words))))
            take = max(0, min(want, max(0, rem_words - rem_beats)))
            slices.append(raw_words[cursor : cursor + take])
            cursor += take
    return slices, windows


def _extract_storyboard_word_slices(
    raw_words: List[str],
    sb_beats_by_idx: Dict[int, Dict[str, Any]],
) -> Optional[List[List[str]]]:
    """If visual_storyboard.json explicitly provides beat-by-beat narration matching raw_words, honor those exact 1:1 slices!"""
    if not raw_words or not sb_beats_by_idx:
        return None
    ordered_keys = sorted(sb_beats_by_idx.keys())
    if ordered_keys != list(range(1, len(ordered_keys) + 1)):
        return None
    cand_slices: List[List[str]] = []
    for k in ordered_keys:
        b = sb_beats_by_idx[k]
        narr = str(b.get("narration") or b.get("vo_text") or b.get("spoken_text") or "").strip()
        if not narr or narr.startswith("["):
            return None
        toks = normalize_tokens(strip_expression_tags(narr) or narr)
        if not toks:
            return None
        cand_slices.append(toks)
    flat_sb = [w for s in cand_slices for w in s]
    if flat_sb == raw_words:
        return cand_slices
    # Also accept if punctuation/quote style differs slightly while exact word count & normalized words match!
    def _clean_w(w: str) -> str:
        return re.sub(r"[\"'“”‘’.,!?;:।—–\-()\[\]]+", "", w).lower()
    if len(flat_sb) == len(raw_words):
        matches = sum(1 for a, b in zip(flat_sb, raw_words) if _clean_w(a) == _clean_w(b))
        if matches / max(1, len(raw_words)) >= 0.90:
            # Partition exact raw_words using storyboard slice lengths (100% zero narration loss!)
            out_slices: List[List[str]] = []
            cur = 0
            for s in cand_slices:
                out_slices.append(raw_words[cur : cur + len(s)])
                cur += len(s)
            return out_slices
    return None


def run_script_agent(
    script_text: str,
    topic: str = "Untitled Documentary",
    niche: str = "auto",
    mode: str = "4s",
    language: str = "hinglish",
    aspect_ratio: str = "16:9",
    video_ratio: float = 0.75,
    vo_words: Optional[List[Dict[str, Any]]] = None,
    custom_characters: Optional[List[Dict[str, Any]]] = None,
    visual_style: str = "pixar_3d_cartoon",
    video_model: Optional[str] = None,
    visual_storyboard: Optional[Dict[str, Any]] = None,
    editorial_mode: str = "auto",
    scene_gap: Optional[float] = None,
    generation_pipeline: str = "image_plus_video",
    custom_style: str = "",
    custom_palette: str = "",
    custom_bg: str = "",
    vo_duration_sec: float = 0.0,
    beat_sync: Optional[Any] = None,
    preserve_palette: Optional[bool] = None,
) -> Dict[str, Any]:
    """Full Script & Story Production Agent: returns structured Story Bible + Zero-Loss Beat Ledger."""
    if mode not in MODE_SPECS:
        raise ValueError(f"Unsupported mode: {mode}")
    if language not in WPM_BY_LANG:
        raise ValueError(f"Unsupported language: {language}")

    sb = visual_storyboard or {}
    sb_chars = custom_characters or sb.get("characters") or sb.get("character_bible")
    sb_locs = sb.get("locations") or sb.get("environment_library")
    sb_beats_by_idx: Dict[int, Dict[str, Any]] = {}
    for sb_b in sb.get("beats", []) if isinstance(sb.get("beats"), list) else []:
        if isinstance(sb_b, dict) and sb_b.get("beat_index") is not None:
            sb_beats_by_idx[int(sb_b["beat_index"])] = sb_b

    resolved_pipeline = str(generation_pipeline or sb.get("generation_pipeline") or "image_plus_video").strip().lower()
    is_image_only = resolved_pipeline in ("image_only", "image_to_image", "images_only", "image") or float(video_ratio) <= 0.0
    if is_image_only:
        resolved_pipeline = "image_only"
        video_ratio = 0.0
    else:
        resolved_pipeline = "image_plus_video"

    eff_gap = scene_gap if (scene_gap is not None and float(scene_gap) > 0) else (float(sb.get("scene_gap")) if sb.get("scene_gap") else None)

    resolved_niche = detect_niche(f"{topic} {script_text}", niche)
    niche_bible = get_niche_bible(resolved_niche)
    style_key = resolve_visual_style(visual_style)
    style_profile = get_visual_style(
        style_key,
        custom_style=custom_style or str(sb.get("custom_style") or ""),
        custom_palette=custom_palette or str(sb.get("custom_palette") or ""),
        custom_bg=custom_bg or str(sb.get("custom_bg") or ""),
    )
    eff_custom_palette = str(custom_palette or sb.get("custom_palette") or "").strip()
    if eff_custom_palette:
        pal = dict(niche_bible.get("color_palette_bible") or {})
        pal["palette_id"] = "PALETTE_USER_CUSTOM"
        pal["palette_lock_prompt"] = f"Unified Palette [PALETTE_USER_CUSTOM]: {eff_custom_palette}"
        niche_bible = {**niche_bible, "color_palette_bible": pal, "color_grade": eff_custom_palette}
    req_editorial = str(sb.get("editorial_mode") or editorial_mode or "auto").strip().lower()
    if req_editorial not in ("anidoc_cinema", "editorial_25d", "cinema_story"):
        if is_image_only and (
            resolved_niche in ("moral_story", "drama_emotional", "mythology_epic", "thriller_horror", "sci_fi_fantasy")
            or style_key in ("pixar_3d_cartoon", "clay_stop_motion_3d", "miniature_storybook_3d", "anime_3d_cel", "photoreal_3d_commercial")
            or bool(eff_custom_palette)
        ):
            resolved_editorial = "cinema_story"
        elif resolved_niche in ("biography", "history", "crime", "geopolitics"):
            resolved_editorial = "anidoc_cinema"
        else:
            resolved_editorial = "editorial_25d"
    else:
        resolved_editorial = req_editorial

    eff_preserve_palette = (
        bool(preserve_palette)
        if preserve_palette is not None
        else bool(
            eff_custom_palette
            or style_profile.get("preserve_palette_default")
            or resolved_editorial == "cinema_story"
        )
    )
    pal_override = niche_bible.get("color_palette_bible") if eff_custom_palette else None
    region, era = detect_region_and_era(script_text, resolved_niche)
    style_anchor = build_style_anchor(
        resolved_niche, region, era,
        style_profile=style_profile,
        palette_override=pal_override,
        custom_locations=sb_locs,
    )
    characters = build_character_bible(
        script_text, resolved_niche, region, era, sb_chars,
        style_profile=style_profile,
        palette_override=pal_override,
    )
    locations = build_environment_library(
        script_text, resolved_niche, region, era,
        style_profile=style_profile,
        custom_locations=sb_locs,
        palette_override=pal_override,
    )

    spoken_script = strip_expression_tags(script_text) or script_text
    raw_words = normalize_tokens(spoken_script)
    if not raw_words:
        raise ValueError("Script text cannot be empty.")

    spec = MODE_SPECS[mode]
    preferred_video_model = video_model or spec["video_model"]
    # Image-only default clause pacing is 3.0s (~20 crisp consistent scenes/min) unless user specifies custom scene_gap
    clip_sec = float(eff_gap) if eff_gap is not None else (3.0 if is_image_only else float(spec["sec"]))
    wpm = WPM_BY_LANG[language]
    aligned_vo_words = _align_vo_words_to_tokens(raw_words, vo_words, total_audio_dur=vo_duration_sec)
    bs_entries = _parse_beat_sync_entries(beat_sync)
    has_custom_beat_sync = bool(bs_entries)
    sb_locked_slices = None if has_custom_beat_sync else _extract_storyboard_word_slices(raw_words, sb_beats_by_idx)
    if has_custom_beat_sync:
        word_slices, beat_windows = _slice_words_into_beat_sync(raw_words, bs_entries, aligned_vo_words)
        avg_bs_dur = sum(e["duration_sec"] for e in bs_entries) / max(1, len(bs_entries))
        clip_sec = round(avg_bs_dur, 3)
        target_words = max(1, int(round(len(raw_words) / max(1, len(bs_entries)))))
    elif sb_locked_slices is not None:
        # Honor authored visual_storyboard.json beat narration slices 1:1 so assets NEVER drift from spoken words!
        word_slices = sb_locked_slices
        target_words = max(1, int(round(len(raw_words) / max(1, len(word_slices)))))
        if aligned_vo_words and len(aligned_vo_words) == len(raw_words):
            vo_span = max(
                1.0,
                float(aligned_vo_words[-1].get("end", clip_sec)) - float(aligned_vo_words[0].get("start", 0.0)),
            )
            wpm = round((len(raw_words) / vo_span) * 60.0, 1)
            min_vo_dur = max(0.35, round(clip_sec * 0.50, 3)) if clip_sec < 2.0 else 0.75
            beat_windows = compute_beat_windows_from_slices(
                word_slices, aligned_vo_words, total_audio_dur=vo_duration_sec, min_beat_dur=min_vo_dur
            )
        else:
            beat_windows = []
    elif aligned_vo_words and len(aligned_vo_words) == len(raw_words):
        vo_span = max(
            1.0,
            float(aligned_vo_words[-1].get("end", clip_sec)) - float(aligned_vo_words[0].get("start", 0.0)),
        )
        wpm = round((len(raw_words) / vo_span) * 60.0, 1)
        word_slices = slice_words_time_synced(raw_words, aligned_vo_words, clip_sec)
        target_words = max(1, int(round((wpm / 60.0) * clip_sec)))
        min_vo_dur = max(0.35, round(clip_sec * 0.55, 3)) if clip_sec < 2.0 else 0.90
        beat_windows = compute_beat_windows_from_slices(
            word_slices, aligned_vo_words, total_audio_dur=vo_duration_sec, min_beat_dur=min_vo_dur
        )
    else:
        target_words = max(1 if eff_gap is not None and eff_gap < 2.0 else 4, int(round((wpm / 60.0) * clip_sec)))
        word_slices = slice_words_zero_loss(raw_words, target_words)
        beat_windows = []
    total_beats = len(word_slices)

    beats: List[Dict[str, Any]] = []
    cursor_sec = 0.0
    word_cursor = 0
    portrait_streak = 0
    image_streak = 0
    videos_since_image = 0
    prev_vzoom_motion: Optional[str] = None
    prev_motion: Optional[str] = None
    prev_shot: Optional[str] = None
    prev_transition: Optional[str] = None
    prev_loc_id: Optional[str] = None
    prev_non_map_beat: Optional[int] = None
    prev_act = -1
    last_cutout_beat = -MIN_CUTOUT_BEAT_GAP
    last_cutout_sec = -MIN_CUTOUT_SEC_GAP
    cutout_count = 0
    last_cutout_design = ""
    blur_cutout_count = 0
    video_count = 0
    seen_char_ids: set = set()
    char_by_id = {c["id"]: c for c in characters}
    loc_by_id = {l["id"]: l for l in locations}

    for idx, w_slice in enumerate(word_slices):
        beat_num = idx + 1
        sb_beat = sb_beats_by_idx.get(beat_num, {})
        bs_entry = bs_entries[idx] if (has_custom_beat_sync and idx < len(bs_entries)) else {}
        tag = f"#{beat_num:03d}_scene_{beat_num:03d}"
        narration = " ".join(w_slice)
        progress = idx / max(1, total_beats)
        act_num, act_label = detect_act(progress)
        dialogue = is_dialogue_beat(narration)
        shot_type = sb_beat.get("camera_shot") or sb_beat.get("shot_type") or choose_shot_type(
            narration,
            idx,
            portrait_streak,
            aspect_ratio=aspect_ratio,
            prev_shot=prev_shot,
            total_beats=total_beats,
        )

        if shot_type in (PORTRAIT_SHOTS | {"push_in"}):
            portrait_streak += 1
        else:
            portrait_streak = 0

        story_role, story_pacing_cue = classify_story_beat_role(act_num, idx, total_beats, narration, dialogue)
        if idx == 0 or act_num == 0:
            pacing_energy = "high_hook"
            pace_mult = 0.90
        elif story_role == "climax_surge" or act_num == 5:
            pacing_energy = "climax_surge"
            pace_mult = 0.90
        elif story_role in ("revelation_twist", "circular_aftermath") or (idx > 0 and idx % 7 == 0):
            pacing_energy = "breathing_hold"
            pace_mult = 1.12
        else:
            pacing_energy = "steady_build"
            pace_mult = 1.00

        min_beat_dur = max(0.35, round(clip_sec * 0.72, 3)) if clip_sec < 2.0 else 1.5
        if beat_windows and idx < len(beat_windows):
            win = beat_windows[idx]
            start_sec = win["start_sec"]
            end_sec = win["end_sec"]
            duration_sec = win["duration_sec"]
            spoken_start_sec = win["spoken_start_sec"]
            spoken_end_sec = win["spoken_end_sec"]
        else:
            start_sec = round(cursor_sec, 3)
            ratio = max(0.82, min(1.18, (len(w_slice) / max(1, target_words)) * pace_mult))
            duration_sec = round(max(clip_sec * 0.74, min(clip_sec * 1.30, clip_sec * ratio)), 3)
            end_sec = round(start_sec + duration_sec, 3)
            spoken_start_sec = start_sec
            spoken_end_sec = end_sec

        # Hybrid Cadence OR Image-Only Mode (Image-Only keeps 100% consistent character scenes via Flow Image model)
        sb_role = str(sb_beat.get("media_role") or "").strip().lower()
        target_v_per_i = 3 if video_ratio >= 0.70 else (2 if video_ratio >= 0.58 else 1)
        if is_image_only:
            wants_video = False
        elif sb_role in ("hero_video", "vzoom_image") and not (dialogue and sb_role == "vzoom_image"):
            wants_video = (sb_role == "hero_video")
        elif dialogue:
            wants_video = True
        elif videos_since_image >= target_v_per_i:
            wants_video = False
        else:
            wants_video = True

        media_role = "hero_video" if wants_video else "vzoom_image"
        is_16_9 = str(aspect_ratio).strip() == "16:9"
        if media_role == "hero_video":
            video_count += 1
            image_streak = 0
            videos_since_image += 1
            deepx_model = "Google Vids Veo Native" if preferred_video_model in ("Google Vids Veo Native", "Veo 3.1 - Fast", "Omni 1.1 Flash") else preferred_video_model
            ext = "mp4"
            if is_16_9 and shot_type in SHOT_TO_TRACKING_VZOOM:
                motion_profile = SHOT_TO_TRACKING_VZOOM[shot_type]
            else:
                motion_profile = "natural_video_micro_push" if idx % 3 == 0 else "natural_video_native"
        else:
            image_streak += 1
            videos_since_image = 0
            deepx_model = "Google Vids 3D Image"
            ext = "png"
            if is_16_9:
                if shot_type in SHOT_TO_TRACKING_VZOOM:
                    motion_profile = SHOT_TO_TRACKING_VZOOM[shot_type]
                elif shot_type in ("object_insert", "top_down_desk"):
                    motion_profile = "tilt_down_desk"
                elif shot_type == "illustrated_map":
                    motion_profile = "track_pan_lr"
                else:
                    motion_profile = TRACKING_VZOOM_ROTATION[idx % len(TRACKING_VZOOM_ROTATION)]
                if motion_profile == prev_vzoom_motion:
                    mi = TRACKING_VZOOM_ROTATION.index(motion_profile) if motion_profile in TRACKING_VZOOM_ROTATION else idx
                    motion_profile = TRACKING_VZOOM_ROTATION[(mi + 1) % len(TRACKING_VZOOM_ROTATION)]
            else:
                if mode in ("10s", "15s"):
                    motion_profile = "subbeat_punch_zoom" if prev_vzoom_motion != "subbeat_punch_zoom" else "parallax_pan_lr"
                elif shot_type in ("object_insert", "top_down_desk"):
                    motion_profile = "tilt_down_desk"
                elif shot_type in ("aerial_establishing", "wide_environment", "layered_crowd"):
                    motion_profile = "parallax_pan_lr" if (idx // 4) % 2 == 0 else "parallax_pan_rl"
                elif shot_type in PORTRAIT_SHOTS or shot_type == "silhouette_metaphor":
                    motion_profile = "vzoom_in_smooth" if (idx // 4) % 2 == 0 else "vzoom_out_reveal"
                else:
                    motion_profile = VZOOM_ROTATION[(idx // 4) % len(VZOOM_ROTATION)]
                if motion_profile == prev_vzoom_motion:
                    mi = VZOOM_ROTATION.index(motion_profile) if motion_profile in VZOOM_ROTATION else 0
                    motion_profile = VZOOM_ROTATION[(mi + 1) % len(VZOOM_ROTATION)]
            # Honor explicit Sparrow/Train choreography overrides from storyboard or vo_beat_sync.json
            explicit_cam = str(sb_beat.get("camera_move") or sb_beat.get("motion_profile") or bs_entry.get("camera_move") or "").strip()
            if explicit_cam:
                motion_profile = explicit_cam
            prev_vzoom_motion = motion_profile
        prev_motion = motion_profile

        # Match characters mentioned in narration (English or Devanagari aliases) OR explicit storyboard character_refs
        narration_low = narration.lower()
        if isinstance(sb_beat.get("character_refs"), list):
            char_refs = [str(c).upper() for c in sb_beat["character_refs"] if str(c).upper() in char_by_id]
        else:
            mentioned_chars = []
            for ch in characters:
                names_to_check = [ch["name"], *(ch.get("aliases") or [])]
                if any(nm and len(str(nm)) >= 3 and str(nm).lower() in narration_low for nm in names_to_check):
                    mentioned_chars.append(ch["id"])
            if mentioned_chars:
                char_refs = mentioned_chars[:2]
            elif shot_type not in ("illustrated_map", "object_insert", "aerial_establishing", "wide_world_macro", "establishing"):
                char_refs = [characters[1]["id"] if (dialogue and len(characters) > 1 and idx % 2 == 1) else characters[0]["id"]]
            else:
                char_refs = []

        introduced_char = None
        for cid in char_refs:
            if cid not in seen_char_ids:
                seen_char_ids.add(cid)
                introduced_char = char_by_id.get(cid)
                break

        act_changed = (prev_act != -1 and act_num != prev_act)

        # Clean White Typography (bottom_left date jumps only; keep opening frame free of center banners or // kickers)
        date_hit = DATE_REGEX.search(narration)
        ac_hex = niche_bible["cutout_style"]["accent_hex"]
        if date_hit and idx > 0 and idx < total_beats - 1 and not act_changed and not introduced_char:
            overlay = {
                "placement": "bottom_left",
                "text": date_hit.group(0).upper(),
                "accent_hex": ac_hex,
            }
        else:
            overlay = {"placement": "none", "text": ""}

        # 2.5D Documentary Motion Graphics / AniDoc Cinema Typography Scheduler
        cutout = detect_evidence_cutout(
            narration, idx, start_sec, total_beats, act_num,
            niche_bible, last_cutout_beat, last_cutout_sec, cutout_count,
            design_rotation=style_profile["cutout_designs"],
            act_changed=act_changed,
            act_label=act_label,
            introduced_char=introduced_char,
            storyboard_mg=sb_beat.get("motion_graphic"),
            editorial_mode=resolved_editorial,
            is_image_only=is_image_only,
            visual_style=style_key,
            last_design=last_cutout_design,
            blur_count_so_far=blur_cutout_count,
        )
        if cutout and overlay["placement"] != "none":
            # Prefer richer 2.5D motion graphic card over plain drawtext date strap
            overlay = {"placement": "none", "text": ""}
        if cutout:
            last_cutout_beat = idx
            last_cutout_sec = start_sec
            cutout_count += 1
            last_cutout_design = str(cutout.get("design") or "")
            if last_cutout_design == "blur_type_card":
                blur_cutout_count += 1

        continuity_bridge = build_continuity_bridge(prev_shot, shot_type, act_changed=act_changed)
        # Mixed documentary transition choreography (smooth dissolves, slides, wipes, blurs, match zoom + punchy clean cuts)
        mixed_flow_pool = ("smooth_left", "dissolve", "wipe_right", "fade", "smooth_right", "hblur", "wipe_left", "smooth_up")
        if idx == 0:
            transition_hint = "fade_in"
        elif act_changed:
            transition_hint = "dip_to_black" if act_num in (1, 4, 5) else "hblur"
        elif shot_type in ("whip_transition", "whip_pan") or (
            pacing_energy == "high_hook" and idx > 0 and shot_type in ("medium_action", "dutch_tension")
        ):
            transition_hint = "smooth_left" if idx % 2 == 0 else "smooth_right"
        elif shot_type in ("match_cut_detail", "push_in") or (
            prev_shot in ("aerial_establishing", "wide_environment", "pan_wide")
            and shot_type in ("object_insert", "top_down_desk", "facial_closeup", "push_in", "ots")
        ) or (pacing_energy == "climax_surge" and idx % 2 == 1):
            transition_hint = "zoom_in" if idx % 2 == 0 else "match_cut"
        elif pacing_energy == "breathing_hold":
            transition_hint = "dissolve" if idx % 2 == 0 else "crossfade"
        elif dialogue or (idx % 4 == 3):
            transition_hint = "clean_cut"
        else:
            cand_t = mixed_flow_pool[idx % len(mixed_flow_pool)]
            if cand_t == prev_transition:
                cand_t = mixed_flow_pool[(idx + 1) % len(mixed_flow_pool)]
            transition_hint = cand_t
        prev_transition = transition_hint

        sb_loc_id = str(sb_beat.get("location_id") or "").upper()
        if sb_loc_id and sb_loc_id in loc_by_id:
            loc = loc_by_id[sb_loc_id]
        else:
            loc = locations[0] if len(locations) == 1 else locations[min(len(locations) - 1, act_num // 2 if len(locations) >= 3 else act_num % len(locations))]
        # ALWAYS anchor STYLE_REF_01 FIRST, followed by CHAR_XX and LOC_XX (up to 4 refs) so 100% of beats share one unified color palette, ink lineweight, and character/scene identity!
        scene_refs = ["STYLE_REF_01"]
        for cid in char_refs:
            if cid not in scene_refs:
                scene_refs.append(cid)
        if loc["id"] not in scene_refs and shot_type != "illustrated_map":
            scene_refs.append(loc["id"])
        scene_refs = scene_refs[:4]
        if sb_beat.get("transition_hint") or bs_entry.get("transition_in"):
            transition_hint = str(sb_beat.get("transition_hint") or bs_entry.get("transition_in")).strip().lower()
        explicit_ov_frames = sb_beat.get("overlap_frames", bs_entry.get("overlap_frames"))
        frame_fx = str(sb_beat.get("frame_fx") or "").strip().lower()

        same_scene_continuity = bool(
            idx > 0
            and prev_loc_id == loc["id"]
            and shot_type != "illustrated_map"
            and prev_non_map_beat is not None
        )

        beats.append(
            {
                "beat_index": beat_num,
                "prompt_tag": tag,
                "expected_filename": f"{beat_num:03d}_scene_{beat_num:03d}.{ext}",
                "act_number": act_num,
                "act_label": act_label,
                "story_beat_role": story_role,
                "story_pacing_cue": story_pacing_cue,
                "pacing_energy": pacing_energy,
                "transition_hint": transition_hint,
                **({"overlap_frames": int(explicit_ov_frames)} if explicit_ov_frames is not None else {}),
                "frame_fx": frame_fx,
                "sfx_cue": str(sb_beat.get("sfx_cue") or "").strip().lower(),
                "visual_continuity_bridge": continuity_bridge,
                "chapter_reset": (idx > 0 and int(cursor_sec // 210) > int(max(0.0, cursor_sec - duration_sec) // 210)),
                "start_sec": start_sec,
                "end_sec": end_sec,
                "duration_sec": duration_sec,
                "spoken_start_sec": spoken_start_sec,
                "spoken_end_sec": spoken_end_sec,
                "word_count": len(w_slice),
                "narration": narration,
                "visual_direction": sb_beat.get("visual_action") or sb_beat.get("visual_direction") or bs_entry.get("visual_action") or "",
                "lighting_mood_override": sb_beat.get("lighting_mood") or "",
                "media_role": media_role,
                "deepx_media_type": "video" if media_role == "hero_video" else "image",
                "deepx_model": deepx_model,
                "deepx_duration_flag": spec["flow_duration"] if media_role == "hero_video" else None,
                "shot_type": shot_type,
                "motion_profile": motion_profile,
                "lip_sync": dialogue,
                "character_refs": char_refs,
                "scene_refs": scene_refs,
                "no_references": len(scene_refs) == 0,
                "location_id": loc["id"],
                "same_scene_continuity": same_scene_continuity,
                "same_scene_as_beat": prev_non_map_beat if same_scene_continuity else None,
                "overlay": overlay,
                "evidence_cutout": cutout,
                "sub_beats": build_sub_beats(duration_sec, int(spec["sub_beats"]), shot_type),
            }
        )

        if shot_type != "illustrated_map":
            prev_loc_id = loc["id"]
            prev_non_map_beat = beat_num
        prev_shot = shot_type
        prev_act = act_num
        cursor_sec = end_sec
        word_cursor += len(w_slice)
        if beat_num % 10 == 0:
            time.sleep(0.001)

    gc.collect()
    reconstructed = normalize_tokens(" ".join(b["narration"] for b in beats))
    zero_loss = reconstructed == raw_words

    return {
        "schema": "video-project-script-package/v3.4",
        "topic": topic,
        "niche": resolved_niche,
        "niche_display_name": niche_bible["display_name"],
        "visual_style": style_key,
        "visual_style_profile": style_profile,
        "color_palette_bible": niche_bible.get("color_palette_bible", {}),
        "editorial_mode": resolved_editorial,
        "preserve_palette": eff_preserve_palette,
        "custom_beat_sync": has_custom_beat_sync,
        "style_anchor": style_anchor,
        "region_lock": region,
        "era_lock": era,
        "mode": mode,
        "generation_pipeline": resolved_pipeline,
        "scene_gap": clip_sec,
        "image_model_default": "Google Vids 3D Image",
        "image_model_fallback_chain": ["Google Vids 3D Image", "Nano Banana 2.1", "Nano Banana Pro", "Nano Banana 2 Lite"],
        "custom_style": custom_style or "",
        "custom_palette": custom_palette or "",
        "custom_bg": custom_bg or "",
        "language": language,
        "wpm_calibrated": wpm,
        "aspect_ratio": aspect_ratio,
        "total_words": len(raw_words),
        "total_beats": total_beats,
        "estimated_runtime_sec": round(cursor_sec, 3),
        "estimated_runtime_min": round(cursor_sec / 60.0, 2),
        "anti_fatigue_longform": (cursor_sec / 60.0) >= 12.0,
        "video_beats": video_count,
        "vzoom_image_beats": total_beats - video_count,
        "actual_video_ratio": round(video_count / max(1, total_beats), 3),
        "cutout_evidence_count": sum(1 for b in beats if b["evidence_cutout"]),
        "deepx_agent_parts_needed": math.ceil(total_beats / 24),
        "zero_narration_loss_verified": zero_loss,
        "character_bible": characters,
        "environment_library": locations,
        "original_script_tokens": raw_words,
        "beats": beats,
    }


_CLICHE_OPENERS = (
    "hello friends", "welcome back", "hey guys", "hi everyone", "today we will",
    "in this video", "once upon a time", "ek baar ki baat", "ek samay ki baat",
    "aaj ki is video", "aaj hum baat karenge", "namaskar dosto", "dosto aaj",
    "एक बार की बात है", "एक समय की बात है", "आज की इस वीडियो में", "नमस्कार दोस्तों",
    "हेलो दोस्तों", "आज हम बात करेंगे",
)

_HOOK_POWER_CUES = (
    "?", "!", "—", "...", "second", "minute", "midnight", "never", "secret", "nobody",
    "shatter", "crash", "broke", "vanish", "cost", "dead", "wrong", "truth", "only",
    "सिर्फ़", "सिर्फ", "तीस", "सेकंड", "मिनट", "आधी रात", "कभी", "अचानक", "राज़", "राज",
    "टूट", "पटक", "गिर", "खो", "बदल", "सच", "धोखा", "गुस्से", "फेंक", "चौंका",
)

_REHOOK_PIVOTS = (
    "but", "until", "suddenly", "then", "however", "years later", "the next morning", "nobody knew",
    "what happened", "par ", "lekin", "tabhi", "achanak", "magar", "phir", "agle din", "saalon baad",
    "पर ", "लेकिन", "तभी", "अचानक", "मगर", "फिर", "अगली सुबह", "सालों बाद", "दो घंटे बाद", "जब", "—", "?",
)

_SFX_STORY_MOMENT_CUES = (
    "shatter", "broke", "slam", "crash", "shout", "yell", "cry", "tear", "hug", "diary",
    "phone", "message", "call", "clock", "watch", "second", "door", "midnight", "box", "photo",
    "पटक", "टूटा", "टूटी", "चकनाचूर", "फेंक", "चिल्ला", "क्रैश", "आँसू", "आंसू", "रो", "गले",
    "डायरी", "फ़ोन", "फोन", "मैसेज", "कॉल", "घड़ी", "सेकंड", "बक्सा", "तस्वीर", "फ़ोटो", "अचानक",
)


def audit_story_script(
    script_text: str,
    language: str = "hindi",
    target_sec: float = 45.0,
    niche: str = "auto",
) -> Dict[str, Any]:
    """
    Viral Hook, Retention Pacing, Emotional Escalation & SFX-Readiness Script Auditor (v3.1.0).
    Catches flat/boring/cliché scripts BEFORE generating VO or images!
    """
    clean = strip_expression_tags(script_text) or script_text.strip()
    words = normalize_tokens(clean)
    word_count = len(words)
    wpm = WPM_BY_LANG.get(language, 195.0)
    est_sec = round((word_count / max(1.0, wpm)) * 60.0, 1)
    resolved_niche = detect_niche(clean, niche)
    sentences = [s.strip() for s in re.split(r"(?<=[.!?।])\s+", clean) if s.strip()]
    first_sent = sentences[0] if sentences else clean
    first_low = first_sent.lower()
    full_low = clean.lower()

    issues: List[str] = []
    score = 100

    # 1. Zero Cliché Opener Gate
    cliche_hit = next((c for c in _CLICHE_OPENERS if c in first_low), None)
    if cliche_hit:
        score -= 28
        issues.append(f"Cliché opener detected ('{cliche_hit}'): cut the intro and open mid-crisis, mid-conflict, or with a sharp paradox in sentence 1.")

    # 2. First 3-Second Hook Punchiness
    first_words = len(normalize_tokens(first_sent))
    has_hook_energy = any(k in first_low for k in _HOOK_POWER_CUES) or bool(re.search(r"\d", first_sent))
    if first_words > 24:
        score -= 12
        issues.append(f"Opening hook is too long ({first_words} words): tighten sentence 1 to <= 16-20 words so the scroll-stopper lands inside 0-3.5 seconds.")
    if not has_hook_energy:
        score -= 14
        issues.append("Opening sentence lacks high-stakes hook energy (no number/time, sharp action verb, tension pause, or curiosity question).")

    # 3. Open-Loop / Pivot Re-Hooks
    pivot_hits = sum(1 for p in _REHOOK_PIVOTS if p in full_low)
    min_pivots = 2 if target_sec <= 65 else max(3, int(target_sec // 25))
    if pivot_hits < min_pivots:
        score -= 14
        issues.append(f"Low narrative escalation/pivots ({pivot_hits} found, want >= {min_pivots}): add sharp turning-point pivots ('तभी', 'लेकिन', 'सालों बाद', 'until', 'suddenly') every 8-12s.")

    # 4. Duration Calibration & Recommended Beat Count (anti-5-second slideshow rule!)
    target_w = int(round((target_sec / 60.0) * wpm))
    min_w = max(28, int(round(target_w * 0.62)))
    max_w = int(round(target_w * 1.45))
    if word_count < min_w:
        score -= 16
        issues.append(f"Script too short for {target_sec:g}s ({word_count} words -> ~{est_sec}s; aim for ~{target_w} words at {wpm:g} WPM).")
    elif word_count > max_w:
        score -= 10
        issues.append(f"Script may run long for {target_sec:g}s ({word_count} words -> ~{est_sec}s; tighten toward ~{target_w} words).")

    # 5. SFX & Visual Action Richness
    sfx_cues_found = [k for k in _SFX_STORY_MOMENT_CUES if k in full_low]
    if len(sfx_cues_found) < 2:
        score -= 12
        issues.append("Low physical/sensory action density: add concrete visible/audible story beats (shattering, footsteps, clock tick, diary opening, phone ping, silence drop) for crazy SFX + visual impact.")

    # 6. Ending Takeaway / Twist Check
    last_sent = sentences[-1] if sentences else ""
    if len(sentences) < 4:
        score -= 12
        issues.append(f"Only {len(sentences)} sentences: break narration into 6-14 punchy cinematic micro-beats for faster scene rhythm (2.0-3.0s/scene, NEVER 5s static slides!).")

    rec_scene_gap = 2.2 if target_sec <= 45 else (2.5 if target_sec <= 75 else 3.0)
    rec_beats = max(8 if target_sec <= 45 else 12, int(round(max(est_sec, target_sec) / rec_scene_gap)))
    score = max(0, min(100, score))

    return {
        "schema": "deepdoc-script-audit/v3.1",
        "score": score,
        "grade": "A+ VIRAL CINEMA" if score >= 88 else ("B+ SOLID" if score >= 74 else "NEEDS REWRITE"),
        "passed": score >= 74 and not cliche_hit,
        "detected_niche": resolved_niche,
        "language": language,
        "word_count": word_count,
        "sentence_count": len(sentences),
        "estimated_duration_sec": est_sec,
        "target_duration_sec": round(target_sec, 1),
        "recommended_scene_gap_sec": rec_scene_gap,
        "recommended_visual_beats": rec_beats,
        "hook_sentence": first_sent,
        "closing_sentence": last_sent,
        "pivot_rehooks_detected": pivot_hits,
        "sfx_story_triggers_detected": sfx_cues_found[:10],
        "issues": issues,
    }
