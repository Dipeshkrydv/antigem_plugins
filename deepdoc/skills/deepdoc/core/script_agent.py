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

import gc
import math
import re
import time
from typing import Any, Dict, List, Optional, Tuple

from .niches import detect_niche, get_niche_bible, get_visual_style, resolve_visual_style

MODE_SPECS: Dict[str, Dict[str, Any]] = {
    "3s": {"sec": 3.0, "sub_beats": 1, "video_model": "Omni Flash 1.2", "flow_duration": "3s", "flow_duration_sec": 3},
    "4s": {"sec": 4.0, "sub_beats": 1, "video_model": "Omni Flash 1.2", "flow_duration": "4s", "flow_duration_sec": 4},
    "10s": {"sec": 10.0, "sub_beats": 3, "video_model": "Omni Flash 1.2", "flow_duration": "10s", "flow_duration_sec": 10},
    "15s": {"sec": 15.0, "sub_beats": 4, "video_model": "Omni Flash 1.2", "flow_duration": "15s", "flow_duration_sec": 15},
}

WPM_BY_LANG: Dict[str, float] = {
    "hindi": 195.0,
    "hinglish": 195.0,
    "nepali": 185.0,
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
    r"(?:₹|\$|€|£)?\s?\d[\d,\.]*\s*(?:crore|lakh|billion|million|trillion|thousand|percent|%|hours|ghanton|days|din|years|saal|km|feet|meters)\b",
    re.IGNORECASE,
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
}

FEMALE_ROLE_HINTS = ("journalist", "reporter", "she ", "her ", "woman", "female", "actress", "wife", "mother", "sister", "sucheta", "indira", "priya", "neha", "kavya")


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
    window = low[max(0, pos - 60): min(len(low), pos + len(name) + 80)] if pos != -1 else low
    is_female = any(h in window for h in FEMALE_ROLE_HINTS) or any(h in name.lower() for h in ("sucheta", "indira", "priya", "meera", "kavya", "neha"))
    gender_word = "woman" if is_female else "man"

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
            f"late 30s {gender_word}, sharp focused eyes, composed authoritative posture, tailored period blazer over crisp collared shirt",
        )
    if idx == 1:
        return (
            "Investigator / Counterpart",
            f"early 40s {gender_word}, observant analytical expression, subtle tortoiseshell glasses, structured jacket with ledger notebook",
        )
    return (
        "Key Insider / Witness",
        f"early 30s {gender_word}, tense guarded expression, modest professional period office attire",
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
        "nepal", "kathmandu", "lalitpur", "koteshwor", "balkumari", "pokhara",
        "नेपाल", "काठमाडौं", "ललितपुर", "कोटेश्वर", "बालकुमारी", "पोखरा", "छतबाट", "सुरक्षित",
    )):
        region = "Nepal / Kathmandu Valley (authentic Nepali residential & urban architecture, signage, and Himalayan valley atmosphere)"
    elif any(k in low for k in (
        "mumbai", "delhi", "india", "rupaye", "crore", "rbi", "siachen", "dalal",
        "calcutta", "kolkata", "bengaluru", "bharat", "मुंबई", "दिल्ली", "भारत",
        "रुपये", "रुपए", "करोड़", "लाख", "यूपीआई", "पैसा", "पैसे", "जेब", "खाते",
    )):
        region = "India (authentic South Asian architecture, signage, attire, and regional facial anatomy)"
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


def build_character_bible(
    script_text: str,
    niche: str,
    region: str,
    era: str,
    custom_characters: Optional[List[Dict[str, Any]]] = None,
    style_profile: Optional[Dict[str, Any]] = None,
) -> List[Dict[str, Any]]:
    """Build locked Character Bible (CHAR_01..N) with real-name safety descriptors & style-locked turnaround prompts."""
    if custom_characters:
        return custom_characters

    bible = get_niche_bible(niche)
    style_turnaround = (style_profile or {}).get(
        "turnaround_style",
        "Portrait-Office semi-realistic 2D illustrated documentary style with crisp tonal linework",
    )
    found_names: List[str] = []
    for match in PROPER_NOUN_REGEX.findall(script_text):
        if _is_likely_person_name(match) and match not in found_names:
            found_names.append(match)
        if len(found_names) >= 3:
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
        elif i == 0 and any(k in low for k in ("app", "phone", "subscription", "trial", "brain", "dopamine", "स्मार्टफोन", "ट्रायल", "जेब", "दिमाग", "फोन", "ऐप", "ऑटो")):
            role_title = "Relatable Urban Consumer"
            real_name = role_title
            phys = (
                "late 20s man, expressive dark eyes, neatly tousled dark hair, wearing a charcoal zip-hoodie "
                "over a muted olive crew-neck t-shirt, clean watch on left wrist"
            )
        else:
            real_name = f"Subject {i + 1}"
            role_title, phys = _infer_char_context(script_text, real_name, i)
            real_name = role_title

        safe_descriptor = f"{ethnicity} {role_title.lower()}, {phys}, era {era}"
        turnaround = (
            f"Character turnaround reference sheet (Front View, Three-Quarter View, Side Profile, Close-Up Portrait) "
            f"in {style_turnaround}: {safe_descriptor}. "
            f"Lighting: {bible['lighting_signature']}. Color grade: {bible['color_grade']}. "
            f"Clean neutral slate studio backdrop, consistent facial structure and exact wardrobe across all 4 angles — "
            f"STRICTLY NO text, NO labels, NO letters, NOT photorealistic photo, NOT plastic 3D, NOT generic Western features, NOT flat vector"
        )
        characters.append(
            {
                "id": cid,
                "handle": cid,
                "name": real_name,
                "role": role_title,
                "ethnicity_lock": ethnicity,
                "era_lock": era,
                "safe_physical_descriptor": safe_descriptor,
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
) -> List[Dict[str, Any]]:
    bible = get_niche_bible(niche)
    style_env = (style_profile or {}).get(
        "environment_style",
        "cinematic semi-realistic 2D illustrated documentary establishing plate, painterly 3-layer depth",
    )
    low = script_text.lower()
    place_keywords = ("house", "parliament", "bank", "exchange", "court", "ministry", "street", "delhi", "mumbai", "bombay", "york", "valley", "palace", "station", "tower", "vault", "bureau", "hospital", "university")
    script_places: List[str] = []
    for m in PROPER_NOUN_REGEX.findall(script_text):
        ml = m.lower()
        if not _is_likely_person_name(m) and any(k in ml for k in place_keywords) and m not in script_places:
            script_places.append(m)

    is_digital_consumer = any(k in low for k in ("app", "phone", "subscription", "trial", "screen", "स्क्रीन", "फोन", "ट्रायल", "ऐप", "ऑटो", "जेब"))

    hub_name = script_places[0] if len(script_places) >= 1 else ("Contemporary Urban Apartment & Skyline" if is_digital_consumer else "Primary Financial / Civic Avenue")
    interior_name = script_places[1] if len(script_places) >= 2 else ("Warm Study Desk & Night Bedroom" if is_digital_consumer else "Executive / Investigation Desk")
    climax_name = script_places[2] if len(script_places) >= 3 else ("Rainy City Cafe & Symbolic Labyrinth" if is_digital_consumer else "High-Stakes Institutional Arena")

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
            "lighting": "high-contrast dramatic directional rim light with storm clouds or emergency interior glow",
            "props": bible["environment_props"],
            "palette": bible["color_grade"],
        },
    ]
    for env in envs:
        short_region = env["region_era"].split("(")[0].strip()
        env["establishing_prompt"] = (
            f"{env['id']} master establishing location plate in {style_env}: "
            f"{short_region}, {era}. Lighting: {env['lighting']}. Color grade: {env['palette']}. "
            f"Key props: {env['props']}. Empty architectural/environmental scene with NO people — "
            f"STRICTLY NO text, NO letters, NO numbers, NO watermarks, NOT photorealistic photo, NOT flat vector"
        )
    return envs


def slice_words_zero_loss(words: List[str], target_words: int) -> List[List[str]]:
    chunks: List[List[str]] = []
    n = len(words)
    i = 0
    min_w = max(2, int(round(target_words * 0.78)))
    max_w = max(min_w + 1, int(round(target_words * 1.22)))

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


def slice_words_time_synced(words: List[str], vo_words: List[Dict[str, Any]], clip_sec: float) -> List[List[str]]:
    """Slice words using real VO word timestamps so every beat stays strictly within [0.72*clip_sec, 1.32*clip_sec]."""
    chunks: List[List[str]] = []
    n = len(words)
    i = 0
    min_d = clip_sec * 0.74
    max_d = clip_sec * 1.30
    total_end = float(vo_words[min(n, len(vo_words)) - 1].get("end", clip_sec))

    while i < n:
        start_t = float(vo_words[i].get("start", 0.0)) if i < len(vo_words) else total_end
        rem_d = total_end - start_t
        if rem_d <= max_d:
            chunks.append(words[i:])
            break
        # If remaining duration fits nicely into 2 balanced beats, split near half to keep last beat >= min_d
        split_target = rem_d * 0.5 if (max_d < rem_d < (min_d + max_d) and rem_d * 0.5 >= min_d) else clip_sec

        candidates: List[Tuple[int, float, int]] = []
        fallback_end = i + 1
        fallback_diff = 1e9
        for end in range(i + 1, n + 1):
            end_t = float(vo_words[min(end - 1, len(vo_words) - 1)].get("end", start_t + clip_sec))
            dur = end_t - start_t
            diff = abs(dur - split_target)
            if dur <= max_d and diff < fallback_diff:
                fallback_diff = diff
                fallback_end = end
            if min_d <= dur <= max_d:
                rem_after = total_end - end_t
                if 0 < rem_after < min_d:
                    continue
                w = words[end - 1]
                next_gap = (float(vo_words[end].get("start", end_t)) - end_t) if end < len(vo_words) else 0.0
                if w.endswith((".", "!", "?", "।", ";", "—")):
                    punct_rank = 0
                elif w.endswith((",", ":")) or next_gap >= 0.16:
                    punct_rank = 1
                else:
                    punct_rank = 2
                candidates.append((punct_rank, diff - (0.20 if next_gap >= 0.14 else 0.0), end))
            elif dur > max_d:
                break

        if candidates:
            candidates.sort(key=lambda t: (t[0], t[1]))
            best_end = candidates[0][2]
        else:
            best_end = max(i + 1, fallback_end)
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


def choose_shot_type(text: str, idx: int, portrait_streak: int) -> str:
    low = text.lower()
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


# Ultra-minimal cutout discipline: >90% of documentary stays pure clean video & Smooth V-Zoom art
MIN_CUTOUT_BEAT_GAP = 10
MIN_CUTOUT_SEC_GAP = 36.0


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
) -> Optional[Dict[str, Any]]:
    """
    ULTRA-SPARSE minimal cutout highlight selector with rotating editorial card designs:
      - NEVER clutters the video; >= 92% of beats have ZERO cutouts so video prompts shine
      - Minimum 10 beats AND 36 seconds between cutouts, hard-capped at max(1, total_beats // 12)
      - Rotates across 4 distinct editorial card designs: polaroid_pin, redacted_dossier, metric_badge, newspaper_strip
    """
    if total_beats < 8 or idx <= 2 or idx >= total_beats - 1:
        return None
    max_cutouts = max(1, total_beats // 12)
    if cutout_count_so_far >= max_cutouts:
        return None
    if (idx - last_cutout_beat) < MIN_CUTOUT_BEAT_GAP or (start_sec - last_cutout_sec) < MIN_CUTOUT_SEC_GAP:
        return None

    low = text.lower()
    cutout_cfg = niche_bible["cutout_style"]
    metric = METRIC_REGEX.search(text)
    date_hit = DATE_REGEX.search(text)
    designs = design_rotation or ["polaroid_pin", "redacted_dossier", "metric_badge", "newspaper_strip"]
    next_design = designs[cutout_count_so_far % len(designs)]

    def make_card(c_type: str, label: str, headline: str, excerpt: str, preferred: str) -> Dict[str, Any]:
        chosen_design = preferred if (cutout_count_so_far == 0 or preferred != designs[(cutout_count_so_far - 1) % len(designs)]) else next_design
        anim_cycle = ("slide_fade_up", "fade_in", "slide_up_slow", "fade_in")
        return {
            "type": c_type,
            "design": chosen_design,
            "anim": anim_cycle[cutout_count_so_far % len(anim_cycle)],
            "label": label,
            "headline": headline,
            "excerpt": excerpt,
            "position": "top_right",
            "accent_hex": cutout_cfg["accent_hex"],
            "highlight_hex": cutout_cfg["highlight_hex"],
            "card_bg": cutout_cfg["card_bg"],
            "card_ink": cutout_cfg["card_ink"],
            "sfx_cue": "cutout_highlight_soft",
        }

    def _clean_excerpt(raw_txt: str, limit: int = 52) -> str:
        s = re.sub(r"\s+", " ", raw_txt.strip())
        if len(s) <= limit:
            return s
        return s[:limit].rsplit(" ", 1)[0].rstrip(",;:") + "..."

    if any(k in low for k in ("front-page", "newspaper", "headline", "photograph", "photo", "published", "magazine", "times of india", "cover story", "अखबार", "पर्चियां", "रसीद")):
        head = "TIMES OF INDIA" if "times of india" in low else ("FRONT-PAGE EXPOSÉ" if "front-page" in low else ("BILLING RECORD" if any(k in low for k in ("पर्चियां", "रसीद")) else "ARCHIVAL PRESS"))
        return make_card("archival_photo", "ARCHIVAL PRESS", head, _clean_excerpt(text), "newspaper_strip")
    if metric and act_num in (2, 3, 4, 5):
        return make_card("metric_callout", cutout_cfg["header_label"], metric.group(0).strip().upper(), _clean_excerpt(text, 46), "metric_badge")
    if any(k in low for k in ("सोलह हजार", "दो हजार", "करोड़", "लाख", "80%", "16,000", "₹199")) and act_num in (2, 3, 4, 5):
        m_lbl = "80% | ₹16,000+" if ("80%" in low or "सोलह हजार" in low) else ("₹2,000 CONTRAST" if "दो हजार" in low else "KEY METRIC")
        return make_card("metric_callout", cutout_cfg["header_label"], m_lbl, _clean_excerpt(text, 46), "metric_badge")
    if date_hit and act_num in (3, 4, 5):
        return make_card("date_highlight", "TURNING POINT", date_hit.group(0).strip().upper(), _clean_excerpt(text, 46), "polaroid_pin")
    if any(k in low for k in ("secret", "classified", "leaked", "audit", "cbi", "dossier", "missing", "mismatch", "fake", "seize", "छिपा", "जाल", "जांच", "सबूत")):
        head = "AUDIT MISMATCH" if ("audit" in low or "mismatch" in low) else ("CBI SEIZURE" if "cbi" in low else ("HIDDEN PATTERN" if "छिपा" in low or "जाल" in low else "KEY RECORD"))
        return make_card("document_excerpt", cutout_cfg["header_label"], head, _clean_excerpt(text, 48), "redacted_dossier")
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


def run_script_agent(
    script_text: str,
    topic: str = "Untitled Documentary",
    niche: str = "auto",
    mode: str = "4s",
    language: str = "hinglish",
    aspect_ratio: str = "16:9",
    video_ratio: float = 0.65,
    vo_words: Optional[List[Dict[str, Any]]] = None,
    custom_characters: Optional[List[Dict[str, Any]]] = None,
    visual_style: str = "cinematic_2d",
    video_model: Optional[str] = None,
) -> Dict[str, Any]:
    """Full Script & Story Production Agent: returns structured Story Bible + Zero-Loss Beat Ledger."""
    if mode not in MODE_SPECS:
        raise ValueError(f"Unsupported mode: {mode}")
    if language not in WPM_BY_LANG:
        raise ValueError(f"Unsupported language: {language}")

    resolved_niche = detect_niche(f"{topic} {script_text}", niche)
    niche_bible = get_niche_bible(resolved_niche)
    style_key = resolve_visual_style(visual_style)
    style_profile = get_visual_style(style_key)
    region, era = detect_region_and_era(script_text, resolved_niche)
    characters = build_character_bible(script_text, resolved_niche, region, era, custom_characters, style_profile=style_profile)
    locations = build_environment_library(script_text, resolved_niche, region, era, style_profile=style_profile)

    raw_words = normalize_tokens(script_text)
    if not raw_words:
        raise ValueError("Script text cannot be empty.")

    spec = MODE_SPECS[mode]
    preferred_video_model = video_model or spec["video_model"]
    clip_sec = float(spec["sec"])
    wpm = WPM_BY_LANG[language]
    if vo_words and len(vo_words) >= len(raw_words):
        vo_span = max(1.0, float(vo_words[len(raw_words) - 1].get("end", clip_sec)) - float(vo_words[0].get("start", 0.0)))
        wpm = round((len(raw_words) / vo_span) * 60.0, 1)
        word_slices = slice_words_time_synced(raw_words, vo_words, clip_sec)
    else:
        target_words = max(4, int(round((wpm / 60.0) * clip_sec)))
        word_slices = slice_words_zero_loss(raw_words, target_words)
    target_words = max(4, int(round((wpm / 60.0) * clip_sec)))
    total_beats = len(word_slices)

    beats: List[Dict[str, Any]] = []
    cursor_sec = 0.0
    word_cursor = 0
    portrait_streak = 0
    image_streak = 0
    prev_motion: Optional[str] = None
    prev_shot: Optional[str] = None
    prev_transition: Optional[str] = None
    prev_loc_id: Optional[str] = None
    prev_non_map_beat: Optional[int] = None
    prev_act = -1
    last_cutout_beat = -MIN_CUTOUT_BEAT_GAP
    last_cutout_sec = -MIN_CUTOUT_SEC_GAP
    cutout_count = 0
    video_count = 0

    for idx, w_slice in enumerate(word_slices):
        beat_num = idx + 1
        tag = f"#{beat_num:03d}_scene_{beat_num:03d}"
        narration = " ".join(w_slice)
        progress = idx / max(1, total_beats)
        act_num, act_label = detect_act(progress)
        dialogue = is_dialogue_beat(narration)
        shot_type = choose_shot_type(narration, idx, portrait_streak)

        if shot_type in PORTRAIT_SHOTS:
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

        if vo_words and word_cursor < len(vo_words):
            start_sec = float(vo_words[word_cursor].get("start", cursor_sec))
            end_idx = min(len(vo_words) - 1, word_cursor + len(w_slice) - 1)
            end_sec = float(vo_words[end_idx].get("end", start_sec + clip_sec))
            duration_sec = max(1.5, round(end_sec - start_sec, 3))
        else:
            start_sec = round(cursor_sec, 3)
            ratio = max(0.82, min(1.18, (len(w_slice) / max(1, target_words)) * pace_mult))
            duration_sec = round(max(clip_sec * 0.74, min(clip_sec * 1.30, clip_sec * ratio)), 3)
            end_sec = round(start_sec + duration_sec, 3)

        # Hybrid Video Model + Smooth V-Zoom Image interleaving
        wants_video = (
            dialogue
            or act_num == 0
            or (act_num == 5 and idx % 3 != 2)
            or shot_type in ("aerial_establishing", "medium_action", "layered_crowd", "ots_interaction", "dutch_tension", "whip_transition", "match_cut_detail")
            or image_streak >= 3
            or (video_count / max(1, beat_num)) < video_ratio
        )
        if (
            not dialogue
            and act_num != 0
            and shot_type in ("object_insert", "top_down_desk", "illustrated_map", "portrait_office", "silhouette_metaphor")
            and image_streak < 3
            and (video_count / max(1, beat_num)) >= (video_ratio - 0.12)
        ):
            wants_video = False

        media_role = "hero_video" if wants_video else "vzoom_image"
        if media_role == "hero_video":
            video_count += 1
            image_streak = 0
            deepx_model = preferred_video_model or "Omni Flash 1.2"
            ext = "mp4"
            motion_profile = "natural_video_micro_push" if idx % 3 == 0 else "natural_video_native"
        else:
            image_streak += 1
            deepx_model = "Nano Banana 2.1"
            ext = "png"
            if mode in ("10s", "15s"):
                motion_profile = "subbeat_punch_zoom" if prev_motion != "subbeat_punch_zoom" else "parallax_pan_lr"
            elif shot_type in ("object_insert", "top_down_desk"):
                motion_profile = "tilt_down_desk"
            elif shot_type in ("aerial_establishing", "wide_environment", "layered_crowd"):
                motion_profile = "parallax_pan_lr" if idx % 2 == 0 else "parallax_pan_rl"
            elif shot_type in PORTRAIT_SHOTS or shot_type == "silhouette_metaphor":
                motion_profile = "vzoom_in_smooth" if idx % 2 == 0 else "vzoom_out_reveal"
            else:
                motion_profile = VZOOM_ROTATION[idx % len(VZOOM_ROTATION)]
            if motion_profile == prev_motion:
                mi = VZOOM_ROTATION.index(motion_profile) if motion_profile in VZOOM_ROTATION else 0
                motion_profile = VZOOM_ROTATION[(mi + 1) % len(VZOOM_ROTATION)]
        prev_motion = motion_profile

        # Clean White Typography (bottom_left date jumps only; keep opening frame free of center banners or // kickers)
        date_hit = DATE_REGEX.search(narration)
        ac_hex = niche_bible["cutout_style"]["accent_hex"]
        if date_hit and idx > 0 and idx < total_beats - 1:
            overlay = {
                "placement": "bottom_left",
                "text": date_hit.group(0).upper(),
                "accent_hex": ac_hex,
            }
        else:
            overlay = {"placement": "none", "text": ""}

        # Ultra-Sparse Minimal Cutout Highlights (>=10 beats & >=36s apart, <=8% of beats, varied designs)
        cutout = detect_evidence_cutout(
            narration, idx, start_sec, total_beats, act_num,
            niche_bible, last_cutout_beat, last_cutout_sec, cutout_count,
            design_rotation=style_profile["cutout_designs"],
        )
        if cutout and overlay["placement"] != "none":
            cutout = None  # Never collide a cutout card with a date/title typography card
        if cutout:
            last_cutout_beat = idx
            last_cutout_sec = start_sec
            cutout_count += 1

        act_changed = (prev_act != -1 and act_num != prev_act)
        continuity_bridge = build_continuity_bridge(prev_shot, shot_type, act_changed=act_changed)
        # Mixed documentary transition choreography (smooth dissolves, slides, wipes, blurs, match zoom + punchy clean cuts)
        mixed_flow_pool = ("smooth_left", "dissolve", "wipe_right", "fade", "smooth_right", "hblur", "wipe_left", "smooth_up")
        if idx == 0:
            transition_hint = "fade_in"
        elif act_changed:
            transition_hint = "dip_to_black" if act_num in (1, 4, 5) else "hblur"
        elif shot_type == "whip_transition" or (
            pacing_energy == "high_hook" and idx > 0 and shot_type in ("medium_action", "dutch_tension")
        ):
            transition_hint = "smooth_left" if idx % 2 == 0 else "smooth_right"
        elif shot_type == "match_cut_detail" or (
            prev_shot in ("aerial_establishing", "wide_environment")
            and shot_type in ("object_insert", "top_down_desk", "facial_closeup")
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

        loc = locations[0] if len(locations) == 1 else locations[min(len(locations) - 1, act_num // 2 if len(locations) >= 3 else act_num % len(locations))]
        char_refs = []
        if shot_type not in ("illustrated_map", "object_insert", "aerial_establishing"):
            char_refs = [characters[1]["id"] if (dialogue and len(characters) > 1 and idx % 2 == 1) else characters[0]["id"]]
        scene_refs = list(char_refs)
        if loc["id"] not in scene_refs and shot_type != "illustrated_map":
            scene_refs.append(loc["id"])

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
                "visual_continuity_bridge": continuity_bridge,
                "chapter_reset": (idx > 0 and int(cursor_sec // 210) > int(max(0.0, cursor_sec - duration_sec) // 210)),
                "start_sec": start_sec,
                "end_sec": end_sec,
                "duration_sec": duration_sec,
                "word_count": len(w_slice),
                "narration": narration,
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
        "schema": "deepdoc-script-package/v2",
        "topic": topic,
        "niche": resolved_niche,
        "niche_display_name": niche_bible["display_name"],
        "visual_style": style_key,
        "visual_style_profile": style_profile,
        "region_lock": region,
        "era_lock": era,
        "mode": mode,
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
