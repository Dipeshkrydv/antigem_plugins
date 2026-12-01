"""
Backend Subsystem 3: PRIMARY FOCUS — Cinema-Grade Video & Image Prompt Architect + Anti-Dummy-Error Sanitizer.

Converts every beat from script_agent into bespoke, director-level Video & Image prompts for
DeepX Google Flow (Omni 1.1 Flash, Veo 3.1 - Fast/Quality, Nano Banana 2.1/Pro):
  - Translates each beat's actual concrete story nouns/actions into specific visual choreography
    (never repeats boilerplate templates across consecutive beats)
  - Crafts living atmospheric video motion (drifting dust, shifting shadows, rain streaks, fluttering
    papers, flickering screens, subtle breathing/eye focus) so video clips feel organic & hypnotic
  - Encodes explicit cinema lens (24mm/35mm/50mm/85mm/100mm), 3-layer Foreground/Midground/Background
    staging, shot-to-shot continuity motivation, niche lighting & color grade, and 1 clean camera move
  - Runs an automated Anti-Dummy-Error Sanitizer BEFORE generation to eliminate gibberish AI text,
    camera contradictions, lip-sync errors, and real-person name policy blocks
  - Generates 4 high-CTR 16:9 Thumbnail prompts tailored to the detected niche
"""

from __future__ import annotations

import gc
import re
import time
from typing import Any, Dict, List, Optional, Tuple

from .niches import get_niche_bible, get_visual_style

LENS_AND_STAGING: Dict[str, Dict[str, str]] = {
    "aerial_establishing": {
        "lens": "24mm wide cinema lens, deep depth of field, sweeping high-altitude vantage",
        "layers": "Foreground: drifting clouds or rooftop silhouettes; Midground: sprawling period cityscape and arterial streets; Background: atmospheric horizon mist under dramatic sky",
        "camera_video": "slow continuous aerial glide pushing gently forward",
        "camera_image": "composed wide vista framed for smooth horizontal parallax glide",
    },
    "medium_action": {
        "lens": "35mm documentary lens, natural eye-level perspective, crisp subject separation",
        "layers": "Foreground: softly blurred doorway edge or desk corner; Midground: subject engaged in purposeful physical movement; Background: authentic period interior with ambient depth",
        "camera_video": "steady eye-level tracking shot following subject movement",
        "camera_image": "balanced rule-of-thirds composition ready for smooth slow V-Zoom push-in",
    },
    "object_insert": {
        "lens": "100mm macro insert lens, razor-thin shallow depth of field, tactile paper and metallic texture",
        "layers": "Foreground: crisp key artifact or paper corner catching directional rim light; Midground: focal physical evidence object (abstract geometric shapes/marks only, ZERO readable words); Background: richly blurred wooden desk and warm banker lamp bokeh",
        "camera_video": "ultra-slow macro push-in across tactile textures with subtle dust motes",
        "camera_image": "high-detail macro composition framed for gentle tilt-down reveal",
    },
    "ots_interaction": {
        "lens": "50mm cinema lens, over-the-shoulder two-person tension framing, natural bokeh",
        "layers": "Foreground: dark soft-focus shoulder and temple of foreground listener; Midground: facing character delivering tense reaction or dialogue; Background: office glass partition or corridor light rays",
        "camera_video": "subtle breathing handheld documentary hold with micro push-in",
        "camera_image": "cinematic over-the-shoulder composition framed for subtle slow V-Zoom",
    },
    "illustrated_map": {
        "lens": "40mm overhead editorial camera, crisp architectural cartography lighting",
        "layers": "Foreground: subtle brass compass edge or dark desk vignette; Midground: detailed hand-illustrated 2.5D topographic/city route artwork with clean luminous route lines (NO text labels); Background: weathered parchment or dark tactical table grain",
        "camera_video": "smooth overhead glide tracing illuminated route across illustrated terrain",
        "camera_image": "richly layered illustrated map artwork designed for smooth lateral pan",
    },
    "facial_closeup": {
        "lens": "85mm portrait cinema lens, expressive eye focus, soft background falloff",
        "layers": "Foreground: faint dust motes catching key light; Midground: intimate close-up on character face showing subtle guarded tension and micro-expressions; Background: moody blurred architectural interior with warm/cool contrast",
        "camera_video": "measured ultra-slow dolly push-in capturing natural blinking and subtle eye movement",
        "camera_image": "authoritative 85mm close-up portrait composed on rule of thirds for smooth V-Zoom",
    },
    "wide_environment": {
        "lens": "28mm architectural wide lens, grounded human scale, atmospheric perspective",
        "layers": "Foreground: period structural columns, railings, or parked period vehicles; Midground: authentic institutional building or bustling corridor; Background: layered skyline and moody weather light",
        "camera_video": "smooth slow lateral dolly across the architectural space",
        "camera_image": "expansive layered architectural frame designed for slow V-Zoom out reveal",
    },
    "top_down_desk": {
        "lens": "50mm bird's-eye overhead lens, crisp dramatic downward pool of lamp light",
        "layers": "Foreground: hands resting near desk edge or wooden pen; Midground: spread of folders, currency bundles, blueprints, or abstract chart graphics (NO legible words or gibberish text); Background: dark grained mahogany tabletop",
        "camera_video": "slow descending overhead crane push toward focal desk item",
        "camera_image": "clean flat-lay investigative desk composition ready for slow tilt-down",
    },
    "layered_crowd": {
        "lens": "35mm documentary lens, dynamic depth across multiple human planes",
        "layers": "Foreground: silhouetted shoulders and raised arms moving across frame edge; Midground: dense crowd of authentic period figures in intense commotion; Background: towering civic/market hall with dramatic shafts of light",
        "camera_video": "smooth sweeping crane move gliding across moving crowd energy",
        "camera_image": "deep multi-plane crowd illustration composed for smooth horizontal parallax pan",
    },
    "portrait_office": {
        "lens": "85mm Portrait-Office cinema lens, dignified executive lighting, shallow depth",
        "layers": "Foreground: subtle polished desk edge or glass reflection; Midground: character framed chest-up in tailored period wardrobe with soft rim light; Background: muted walnut shelving, frosted glass, and warm tungsten desk lamp",
        "camera_video": "calm steady portrait-office micro push-in with natural subtle posture shift",
        "camera_image": "refined Portrait-Office 2D character composition ready for silky V-Zoom push-in",
    },
    "dutch_tension": {
        "lens": "28mm wide dramatic lens tilted 11 degrees on Dutch axis, tense claustrophobic depth",
        "layers": "Foreground: angled architectural pillar or shadowed doorway framing; Midground: character or crisis centerpiece off-balance in stark key light; Background: towering distorted interior ceiling or storm horizon",
        "camera_video": "slow uneasy creeping dolly push along tilted horizon",
        "camera_image": "angled Dutch-tilt editorial illustration ready for tight slow V-Zoom",
    },
    "silhouette_metaphor": {
        "lens": "50mm cinema lens, dramatic backlit chiaroscuro and symbolic light-cone projection",
        "layers": "Foreground: crisp ink silhouette edge or projector dust beam; Midground: sweeping conical ray of warm light illuminating symbolic focal object; Background: deep textured slate or halftone paper backdrop with generous negative space",
        "camera_video": "ethereal slow zoom-in through luminous dust beam",
        "camera_image": "high-contrast symbolic silhouette composition framed for calm V-Zoom push-in",
    },
    "whip_transition": {
        "lens": "24mm dynamic cinema lens, directional peripheral speed lines and clean center anchor",
        "layers": "Foreground: streaking architectural edge or passing vehicle silhouette; Midground: sharp focal subject emerging smoothly from lateral motion sweep; Background: sweeping period streetscape or corridor",
        "camera_video": "energetic lateral whip-glide settling smoothly onto focal subject",
        "camera_image": "kinetic horizontal composition ready for brisk parallax pan",
    },
    "match_cut_detail": {
        "lens": "35mm precision lens, centered symmetric geometric match-cut alignment",
        "layers": "Foreground: clean geometric frame border or circular dial/lens rim; Midground: centered symbolic mechanism (clock gear, vault wheel, coin, compass, or lens) aligned on exact frame center; Background: softly layered tonal field",
        "camera_video": "centered rhythmic push-in locking focus on central circular symmetry",
        "camera_image": "dead-center geometric composition framed for smooth symmetrical V-Zoom",
    },
}

EMOTION_CUES = [
    (("panic", "chaos", "crash", "collapse", "shock", "alarm", "raid", "crisis", "gayab", "hila"), "urgent dread and high-stakes alarm, tense brows, shadowed contrast"),
    (("secret", "hidden", "raaz", "mystery", "whisper", "midnight", "classified", "spy"), "quiet suspicion and covert tension, guarded glance, nocturnal shadows"),
    (("rise", "empire", "success", "victory", "crore", "billion", "power", "crown", "king"), "controlled ambition and ascending confidence, warm rim illumination"),
    (("betray", "scam", "fraud", "guilty", "arrest", "court", "prison", "fall", "tragedy"), "heavy realization and impending downfall, cool desaturated shadows"),
    (("struggle", "humble", "childhood", "dream", "origin", "began", "started", "first"), "quiet resilience and grounded determination, warm nostalgic atmosphere"),
]

MASTER_2D_STYLE_LOCK = (
    "cinematic semi-realistic 2D illustrated documentary animation, hand-painted graphic novel brushwork "
    "with crisp tonal linework, realistic human proportions and authentic regional facial anatomy, "
    "subtle 2.5D layered depth and atmospheric perspective"
)

STRICT_NEGATIVE_GUARDS = (
    "STRICTLY NO text, NO letters, NO numbers, NO watermarks, NO logos, NO subtitles, "
    "NOT flat corporate vector, NOT plastic 3D CGI, NOT children's cartoon, NOT photorealistic stock photo, "
    "NOT split screen, NOT deformed hands or extra fingers"
)

CONFLICTING_CAMERA_PAIRS = [
    ("zoom in", "zoom out"),
    ("push-in", "pull-back"),
    ("static camera", "tracking shot"),
    ("static camera", "dolly"),
]


VISUAL_MOTIF_LIBRARY = [
    (("vault", "empty", "safe", "locker", "gold"), "heavy steel vault door standing ajar revealing cavernous dimly lit empty shelves and cold blue air"),
    (("auditor", "audit", "balance", "missing", "ledger", "account"), "stack of leather-bound accounting ledgers opened under a green glass banker lamp as hands trace red-ink anomalies"),
    (("cheque", "receipt", "bank receipt", "transfer", "routing", "bank"), "crisp archival paper certificates passing quietly across a polished mahogany bank counter in hushed lamplight"),
    (("stock", "exchange", "trading", "sensex", "market", "floor", "traders", "climb", "points"), "electric energy inside a crowded period trading ring with traders gesturing beneath glowing chalk-and-ticker boards"),
    (("newspaper", "front-page", "journalist", "published", "press", "report", "media"), "printing press rollers spinning out stacked morning broadsheets and a reporter leaning intently over an illuminated desk"),
    (("arrest", "cbi", "police", "court", "raid", "prison", "officers", "judge"), "flashing escort beacons outside a granite civic building as official officers stride briskly through rain-slick stone corridors"),
    (("vanish", "savings", "panic", "crash", "crashed", "investors", "collapse"), "stunned ordinary citizens and clerks frozen before downward-plunging abstract red market lines in heavy dusk shadows"),
    (("reform", "sebi", "law", "parliament", "reshaped", "forever", "policy"), "grand sunlit institutional pillars and calm disciplined governance chambers symbolizing enduring systemic change"),
    (("apartment", "glass doors", "window", "silence", "watched", "office"), "solitary silhouette standing beside tall venetian-blind office glass overlooking a glittering dusk metropolis"),
    (("border", "glacier", "army", "soldiers", "helicopter", "mountain", "war"), "jagged snow-swept ridge at dawn with disciplined silhouettes advancing through swirling wind and alpine mist"),
    (("lab", "rocket", "engine", "chip", "server", "factory", "machine", "code"), "precision engineering workspace bathed in cool cyan schematic light with subtle sparks and optical lens reflection"),
    (("childhood", "humble", "village", "school", "family", "began", "dream"), "warm golden-hour memory frame of modest period streets, worn notebooks, and quiet determination in soft light"),
    (("spy", "intelligence", "raw", "cia", "isi", "agent", "classified", "mission"), "dimly lit intelligence briefing table scattered with black-and-white surveillance photographs and glowing red route pins"),
    (("submarine", "navy", "ocean", "ship", "sea", "port", "fleet"), "storm-swept dark ocean horizon with naval silhouettes cutting through towering mist and sonar beam reflections"),
    (("radar", "missile", "airforce", "jet", "satellite", "telemetry"), "tactical nocturnal radar bay glowing with emerald-cyan sweep arcs and silhouettes tracking silent airborne vectors"),
    (("murder", "victim", "forensic", "blood", "weapon", "crime", "suspect"), "rain-soaked midnight alley illuminated by single harsh sodium streetlamp revealing chalked perimeter markers"),
    (("heist", "robbery", "tunnel", "alarm", "escape", "diamond", "museum"), "vaulted museum gallery sliced by faint red security beams and dusty shafts of skylight"),
    (("witness", "interrogation", "confession", "tape", "recorder", "alibi"), "stark bare interrogation desk with spinning magnetic reel-to-reel tape recorder under a swinging overhead lamp"),
    (("startup", "founder", "investor", "pitch", "valuation", "unicorn", "funding"), "late-night garage studio lit by glowing CRT/laptop screens, coffee cups, and hand-sketched whiteboard growth curves"),
    (("monopoly", "merger", "empire", "boardroom", "shareholder", "ceo", "buyout"), "towering glass skyscraper boardroom at twilight with silhouettes gathered around a long reflective dark oak table"),
    (("factory", "assembly", "steel", "coal", "rail", "oil", "industrial"), "cavernous industrial foundry glowing with molten amber furnace light and rhythmic steel silhouettes"),
    (("data", "algorithm", "network", "ai", "cyber", "hack", "encrypted"), "endless dark corridor of humming server monoliths with pulsing amber-cyan fiber threads in deep perspective"),
    (("treaty", "colonial", "kingdom", "king", "dynasty", "emperor", "throne"), "grand stone council hall with crimson wax-sealed parchment scrolls unfurled beneath flickering wall torches"),
    (("revolution", "protest", "freedom", "independence", "march", "flag"), "vast civic square filled with raised silhouettes backlit by blazing dawn sky and billowing dust"),
    (("train", "railway", "station", "journey", "departure", "midnight"), "steam and amber lantern haze swirling across a wet vintage railway platform as a locomotive glides past"),
    (("clock", "countdown", "hour", "midnight", "deadline", "seconds", "timer"), "macro brass pocket watch and pendulum gears ticking inside dramatic side-lit shadows"),
    (("chess", "strategy", "trap", "move", "rival", "checkmate", "counter"), "carved wooden chessboard caught in sharp chiaroscuro light as a shadowed hand advances the decisive piece"),
    (("mirror", "reflection", "shattered", "double", "illusion", "facade"), "fractured glass pane reflecting dual contrasting worlds of public glory and private ruin"),
    (("spotlight", "stage", "crowd", "speech", "microphone", "camera"), "single vintage brass microphone bathed in blinding stage spotlight before an ocean of shadowed faces"),
    (("bridge", "island", "canal", "tunnel", "highway", "infrastructure"), "sweeping engineering suspension cables stretching across misty river canyon at golden sunrise"),
    (("letter", "diary", "handwritten", "envelope", "stamp", "archive", "चिट्ठी", "डायरी"), "weathered archival envelope unsealed beside fountain pen and faded ink handwriting under warm desk lamp"),
    (("grave", "legacy", "aftermath", "memorial", "silence", "years later"), "quiet autumn boulevard bathed in long evening shadows as golden leaves drift softly across stone steps"),
    (("phone", "smartphone", "screen", "trial", "app", "फोन", "स्क्रीन", "ट्रायल", "ऐप"), "glowing smartphone screen casting cool cyan-amber light across a dimly lit desk beside an open wallet"),
    (("brain", "dopamine", "mind", "psychology", "दिमाग", "मनोविज्ञान", "डोपामिन"), "luminous neural pathways glowing across a stylized deep-indigo brain silhouette in warm ambient depth"),
    (("receipt", "subscription", "auto-pay", "micro", "पर्चियां", "रसीद", "ऑटो", "चार्ज", "जाल"), "cascading stack of fluttering thermal billing receipts beside thin glowing crimson threads on a wooden desk"),
    (("alarm", "reminder", "cancel", "button", "अलार्म", "रिमाइंडर", "कैंसल", "बटन"), "gleaming brass desk alarm clock and glowing calendar bell resting beside a dark smartphone in crisp morning light"),
    (("wallet", "pocket", "coin", "rupee", "money", "जेब", "सिक्का", "रुपये", "पैसा", "पैसे", "खर्च"), "open leather wallet resting under warm side-light as subtle silver coins slide silently toward deep shadow"),
    (("habit", "trap", "maze", "door", "hidden", "आदत", "चुपचाप", "महीने", "साल"), "receding geometric corridor of semi-transparent frosted glass doors casting crisp layered shadows"),
]

AMBIENT_VIDEO_MOTION = [
    "Subtle living motion: drifting sunbeam dust motes, gentle fabric/hair sway, natural atmospheric air depth",
    "Subtle living motion: soft shifting shadow shafts, faint distant window reflections, organic micro-breathing",
    "Subtle living motion: light wind rustling loose paper edges, slow ambient background movement, crisp focal stability",
    "Subtle living motion: gentle atmospheric haze drift, soft flickering desk/ambient lamp glow, silky filmic cadence",
    "Subtle living motion: steady rain streaks sliding down glass panes, subtle neon/lamp shimmer on wet surfaces",
    "Subtle living motion: slow rising curl of steam or mist, faint distant silhouettes passing in soft background bokeh",
    "Subtle living motion: subtle swaying venetian-blind light bars, gentle paper curl, grounded natural eye blink",
    "Subtle living motion: delicate drifting embers or snow flurries in foreground depth, crisp mid-plane stability",
]


TIME_WEATHER_CUES = [
    (("subah", "morning", "dawn", "sunrise", "surya"), "early morning golden-slate slant light, crisp long shadows, faint cool mist"),
    (("midnight", "raat", "night", "dark", "late-night"), "deep nocturnal indigo darkness pierced by isolated warm tungsten lamp pools"),
    (("rain", "barish", "monsoon", "wet", "storm"), "glistening monsoon wet surfaces, angled rain streaks catching rim light, stormy sky"),
    (("dusk", "evening", "shaam", "twilight"), "amber-cobalt twilight glow reflecting off period glass and stone facades"),
]

PHYSICAL_ANCHOR_PROPS = [
    (("whiteboard", "chalk", "board", "target"), "hand-marked strategy chalkboards and scrawled tally charts (no readable text)"),
    (("ledger", "reconciliation", "balance", "audit"), "thick leather-bound accounting ledgers opened beside crimson ink audit marks"),
    (("receipt", "cheque", "fake", "seize", "stamp"), "crisp numbered archival bank receipt slips bearing stamped wax/ink seals"),
    (("flat", "apartment", "house", "room"), "high-ceilinged period residential study overlooking city rooftops"),
    (("times of india", "newspaper", "broadsheet", "front-page"), "fresh morning broadsheet printing sheets stacked beneath a warm reporter lamp"),
    (("sensex", "ticker", "exchange", "trading"), "pulsing vintage ticker boards and crowded wooden trading-floor balustrades"),
    (("cbi", "raid", "seized", "officers"), "official steel briefcases, brass corridor lamps, and stacks of confiscated paper files"),
]


def extract_beat_specificity(narration: str, recently_used: Optional[List[str]] = None) -> Tuple[str, str, List[str]]:
    """Extract weather/time cues, concrete physical props, and up to 2 non-repeating motifs from narration."""
    low = narration.lower()
    atmo = "dramatic directional atmospheric depth matching the scene mood"
    for keys, desc in TIME_WEATHER_CUES:
        if any(k in low for k in keys):
            atmo = desc
            break

    props_hit: List[str] = []
    for keys, prop_desc in PHYSICAL_ANCHOR_PROPS:
        if any(k in low for k in keys):
            props_hit.append(prop_desc)
        if len(props_hit) >= 2:
            break

    recent = set(recently_used or [])
    matched: List[str] = []
    for keys, motif in VISUAL_MOTIF_LIBRARY:
        if any(k in low for k in keys):
            matched.append(motif)

    # Prefer fresh motifs not used in the previous 2 beats so consecutive scenes stay visually exciting
    fresh = [m for m in matched if m not in recent]
    motifs = (fresh + [m for m in matched if m not in fresh])[:2]
    return atmo, "; ".join(props_hit), motifs


def infer_visual_action(
    narration: str,
    shot_type: str,
    niche_bible: Dict[str, Any],
    lip_sync: bool,
    is_video: bool,
    beat_idx: int,
    recently_used_motifs: Optional[List[str]] = None,
) -> Tuple[str, str, str, str, List[str]]:
    """Translate each beat's exact narration into bespoke, richly detailed VIDEO or IMAGE choreography."""
    low = narration.lower()
    mood = "focused investigative poise, documentary realism, dramatic tonal balance"
    for keywords, cue in EMOTION_CUES:
        if any(k in low for k in keywords):
            mood = cue
            break

    atmo_cue, concrete_props, matched_motifs = extract_beat_specificity(narration, recently_used=recently_used_motifs)
    primary_motif = matched_motifs[0] if matched_motifs else None
    secondary_detail = f" complemented by {matched_motifs[1]}" if len(matched_motifs) > 1 else ""
    prop_list = [p.strip() for p in niche_bible["environment_props"].split(",") if p.strip()]
    rotating_prop = prop_list[beat_idx % len(prop_list)] if prop_list else "archival desk artifacts"
    prop_clause = concrete_props or rotating_prop

    if shot_type == "aerial_establishing":
        landmarks = niche_bible.get("aerial_landmarks", "sweeping period skylines and atmospheric city streets")
        core = f"Sweeping atmospheric aerial vista over {landmarks}" + (f", descending toward {primary_motif}{secondary_detail}" if primary_motif else f" with {prop_clause}")
    elif shot_type == "object_insert":
        core = f"Tactile macro insert focusing tightly on {primary_motif or prop_clause}{secondary_detail}, oblique rim light skimming paper fiber and brushed metallic edges (ZERO readable words)"
    elif shot_type == "top_down_desk":
        core = f"Overhead investigative framing over {primary_motif or prop_clause}{secondary_detail}, crisp geometric arrangement of documents and instruments with zero legible letters"
    elif shot_type == "illustrated_map":
        core = f"Hand-painted 2.5D cartographic terrain with luminous golden-amber vector arcs connecting key districts beside {prop_clause}, pure visual cartography without text labels"
    elif shot_type == "layered_crowd":
        core = f"Deep multi-plane crowd choreography: {primary_motif or 'authentic period figures surging in urgent commotion'} surrounded by {prop_clause}"
    elif shot_type == "ots_interaction":
        if lip_sync:
            core = f"Over-the-shoulder two-shot anchored by {primary_motif or prop_clause}; facing subject speaks with natural synchronized lip-sync and tense brow focus while foreground shoulder reacts"
        else:
            core = f"Over-the-shoulder silent dramatic beat beside {primary_motif or prop_clause}; facing subject listens intently with subtle eye shift and steady breathing, mouth closed, NO lip movement"
    elif shot_type == "dutch_tension":
        core = f"Angled 11-degree Dutch-tilt dramatic composition capturing {primary_motif or prop_clause}{secondary_detail}, skewed architectural verticals amplifying psychological pressure"
    elif shot_type == "silhouette_metaphor":
        core = f"Symbolic backlit chiaroscuro metaphor: crisp ink silhouette framed inside a sweeping projector cone of warm light illuminating {primary_motif or prop_clause}"
    elif shot_type == "whip_transition":
        core = f"Kinetic lateral sweep gliding briskly across foreground pillars into {primary_motif or prop_clause}{secondary_detail} with clean directional momentum"
    elif shot_type == "match_cut_detail":
        core = f"Precision dead-center geometric match-cut composition framing {primary_motif or prop_clause} on exact frame symmetry as a visual bridge across eras"
    elif shot_type in ("facial_closeup", "portrait_office"):
        if lip_sync:
            core = f"Intimate 85mm expressive portrait framed against {primary_motif or prop_clause}; subject delivers pivotal line with natural synchronized lip-sync and realistic blinking"
        else:
            core = f"Psychological close-up framed against {primary_motif or prop_clause}; subject absorbs the revelation with guarded intensity, natural slow blinking, mouth closed, NO lip movement"
    else:
        core = f"Grounded cinematic storytelling beat depicting {primary_motif or ('subject moving purposefully past ' + prop_clause)}{secondary_detail}, authentic period wardrobe and fabric weight, mouth closed, NO lip movement"

    if is_video:
        temporal_arc = (
            f"Temporal progression (0s->mid->end): establish {prop_clause} in foreground -> "
            f"smooth mid-beat optical focus shift onto primary subject/action -> controlled beat-end poise. "
            f"{AMBIENT_VIDEO_MOTION[beat_idx % len(AMBIENT_VIDEO_MOTION)]}"
        )
        craft_spec = (
            f"Optical depth & finish: cinema shallow depth-of-field separation, smooth 24fps filmic motion cadence, "
            f"tactile material sheen, color grade: {niche_bible['color_grade']}"
        )
    else:
        temporal_arc = (
            "Keyframe composition: Rule-of-Thirds focal anchor with clean uncluttered lower third for animated captions "
            "and generous top-right breathing margin for editorial cutouts, plus 12% peripheral frame margin for silky V-Zoom"
        )
        craft_spec = (
            f"Illustration craft & lighting ratio: hand-painted brushwork, tactile grain, crisp lineweight; "
            f"3-point key/rim/fill lighting ratio ({atmo_cue}); color grade: {niche_bible['color_grade']}"
        )

    return core, mood, temporal_arc, craft_spec, matched_motifs


def sanitize_prompt_anti_dummy_error(
    prompt: str,
    lip_sync: bool,
    has_character: bool,
) -> Tuple[str, List[str]]:
    """
    Anti-Dummy-Error Guardrail: fixes common AI prompt mistakes BEFORE hitting Google Flow.
    Never cuts off mid-word — trims only on complete sentence boundaries.
    """
    fixes: List[str] = []
    cleaned = prompt

    if re.search(r'["“][^"”]+["”]', cleaned):
        cleaned = re.sub(r'["“][^"”]+["”]', "", cleaned)
        fixes.append("stripped_quoted_text_to_prevent_gibberish_rendering")

    if re.search(r"(\*\*|__|```|\s{2,})", cleaned):
        cleaned = re.sub(r"(\*\*|__|```)", "", cleaned)
        cleaned = re.sub(r"\s{2,}", " ", cleaned).strip()
        fixes.append("cleaned_markdown_and_whitespace")

    low = cleaned.lower()
    for move_a, move_b in CONFLICTING_CAMERA_PAIRS:
        if move_a in low and move_b in low:
            cleaned = re.sub(re.escape(move_b), "", cleaned, flags=re.IGNORECASE)
            fixes.append(f"resolved_camera_conflict_{move_a}_vs_{move_b}")

    # Split off negative guards before inserting lip-sync clause so guards always remain at the end
    head, sep, tail = cleaned.partition(" — STRICTLY NO text")
    suffix = (sep + tail) if sep else f" — {STRICT_NEGATIVE_GUARDS}"
    if not sep:
        fixes.append("appended_strict_negative_guards")

    # Section-priority budget trim (<= 2200 chars total) preserving Lens/Camera/Lighting/Choreography/Craft
    lip_clause = ""
    if has_character:
        if lip_sync and "lip-sync" not in head.lower():
            lip_clause = ". Natural synchronized lip-sync speaking dialogue."
            fixes.append("enforced_dialogue_lipsync")
        elif not lip_sync and "no lip movement" not in head.lower():
            lip_clause = ". Natural blinking and subtle breathing, mouth closed, NO lip movement."
            fixes.append("enforced_vo_mouth_closed")

    budget = max(900, 2200 - len(suffix) - len(lip_clause))
    if len(head) > budget:
        for opt_sec in (r"\.\s*Continuity:\s*[^.]*", r"\.\s*Staging:\s*.*?(?=\.\s*(?:Continuity:|NO lip|$))", r"\.\s*Mood:\s*[^.]*"):
            if len(head) <= budget:
                break
            reduced = re.sub(opt_sec, "", head, count=1).strip()
            if len(reduced) < len(head):
                head = reduced
                fixes.append("trimmed_optional_section_for_budget")
    if len(head) > budget:
        cut = head[:budget]
        last_dot = cut.rfind(".")
        head = cut[: last_dot + 1] if last_dot > 300 else cut.rsplit(" ", 1)[0]
        fixes.append("trimmed_at_sentence_boundary")

    if lip_clause:
        head = head.rstrip(" .") + lip_clause

    cleaned = head.strip() + suffix
    return cleaned.strip(), fixes


def build_prompt_pack(script_pkg: Dict[str, Any]) -> Dict[str, Any]:
    """
    Creative Video & Image Prompt Creation Agent.
    Produces cinema-grade, sanitized DeepX Google Flow prompts + safe name-free fallbacks + 4 High-CTR Thumbnails.
    """
    niche = script_pkg["niche"]
    niche_bible = get_niche_bible(niche)
    style_key = script_pkg.get("visual_style", "cinematic_2d")
    style_profile = get_visual_style(style_key)
    style_lock = style_profile["style_lock"]
    char_by_id = {c["id"]: c for c in script_pkg.get("character_bible", [])}
    loc_by_id = {l["id"]: l for l in script_pkg.get("environment_library", [])}
    mode = script_pkg["mode"]

    prompts: List[Dict[str, Any]] = []
    total_auto_fixes = 0
    recent_motifs: List[str] = []

    for idx, beat in enumerate(script_pkg["beats"]):
        shot_type = beat["shot_type"]
        staging = LENS_AND_STAGING.get(shot_type, LENS_AND_STAGING["medium_action"])
        loc = loc_by_id.get(beat["location_id"], {"id": beat.get("location_id", "LOC_01"), "region_era": f"{script_pkg['region_lock']}, {script_pkg['era_lock']}", "lighting": niche_bible["lighting_signature"]})
        is_video = beat["media_role"] == "hero_video"
        lip_sync = bool(beat["lip_sync"])
        char_refs = beat.get("character_refs", [])
        scene_refs = beat.get("scene_refs", char_refs)
        no_refs = bool(beat.get("no_references", len(scene_refs) == 0))
        has_char = len(char_refs) > 0

        char_clause = ""
        safe_char_clause = ""
        if has_char:
            primary_char = char_by_id.get(char_refs[0])
            if primary_char:
                char_clause = f"Subject (@{primary_char['id']}): {primary_char['safe_physical_descriptor']}. "
                safe_char_clause = f"Subject: {primary_char['safe_physical_descriptor']}. "

        loc_ref_tag = f" (@{loc.get('id', beat['location_id'])})" if (not no_refs and beat["location_id"] in scene_refs) else ""
        action, mood, temporal_or_layout, craft_spec, used_motifs = infer_visual_action(
            beat["narration"], shot_type, niche_bible, lip_sync, is_video=is_video, beat_idx=idx,
            recently_used_motifs=recent_motifs[-4:],
        )
        if used_motifs:
            recent_motifs.extend(used_motifs)
        cam_move = staging["camera_video"] if is_video else staging["camera_image"]
        sub_clause = " Multi-beat flow: establish -> subtle push-in -> expressive beat." if (mode in ("10s", "15s") and is_video) else ""
        continuity_note = beat.get("visual_continuity_bridge", "")
        same_scene_cont = bool(beat.get("same_scene_continuity", False))
        same_scene_beat = beat.get("same_scene_as_beat")
        scene_anchor_clause = (
            f" Matching lighting temperature, color grade, and room architecture of Beat {same_scene_beat:03d}."
            if same_scene_cont and same_scene_beat
            else ""
        )

        short_region = loc["region_era"].split("(")[0].strip()
        raw_prompt = (
            f"{beat['prompt_tag']} [{('VIDEO' if is_video else 'IMAGE')}|{mode}|{shot_type.upper()}|{style_key.upper()}] "
            f"{style_lock}. "
            f"{char_clause}"
            f"Setting{loc_ref_tag}: {short_region}, {script_pkg['era_lock']}. "
            f"Scene: {action}.{sub_clause} "
            f"Lens: {staging['lens']}. "
            f"Camera: {cam_move}. "
            f"Lighting: {loc['lighting']}. "
            f"Choreography: {temporal_or_layout}. "
            f"Craft: {craft_spec}. "
            f"Mood: {mood}. "
            f"Staging: {staging['layers']} ({style_profile['composition_cue']}). "
            f"Continuity: {continuity_note}.{scene_anchor_clause} "
            f"— {STRICT_NEGATIVE_GUARDS}"
        )

        raw_fallback = raw_prompt.replace(char_clause, safe_char_clause) if char_clause else raw_prompt

        final_prompt, fixes = sanitize_prompt_anti_dummy_error(raw_prompt, lip_sync=lip_sync, has_character=has_char)
        safe_fallback, _ = sanitize_prompt_anti_dummy_error(raw_fallback, lip_sync=lip_sync, has_character=has_char)
        total_auto_fixes += len(fixes)

        expected_keyframe = None
        keyframe_prompt = None
        if is_video:
            expected_keyframe = f"{beat['beat_index']:03d}_scene_{beat['beat_index']:03d}_kf.png"
            raw_kf = (
                f"#{beat['beat_index']:03d}_keyframe_{beat['beat_index']:03d} [KEYFRAME|{shot_type.upper()}|{style_key.upper()}] "
                f"{style_lock}. "
                f"{char_clause}"
                f"Setting{loc_ref_tag}: {short_region}, {script_pkg['era_lock']}. "
                f"Opening frame: {action}. "
                f"Lens: {staging['lens']}. "
                f"Camera: {staging['camera_image']}. "
                f"Lighting: {loc['lighting']}. "
                f"Staging: {staging['layers']} ({style_profile['composition_cue']}). "
                f"Continuity: {continuity_note}.{scene_anchor_clause} "
                f"— {STRICT_NEGATIVE_GUARDS}"
            )
            keyframe_prompt, _ = sanitize_prompt_anti_dummy_error(raw_kf, lip_sync=False, has_character=has_char)

        prompts.append(
            {
                "beat_index": beat["beat_index"],
                "prompt_tag": beat["prompt_tag"],
                "expected_filename": beat["expected_filename"],
                "expected_keyframe": expected_keyframe,
                "media_role": beat["media_role"],
                "deepx_media_type": beat["deepx_media_type"],
                "deepx_model": beat["deepx_model"],
                "shot_type": shot_type,
                "visual_style": style_key,
                "motion_profile": beat["motion_profile"],
                "lip_sync": lip_sync,
                "character_refs": char_refs,
                "scene_refs": scene_refs,
                "no_references": no_refs,
                "location_id": beat["location_id"],
                "same_scene_continuity": same_scene_cont,
                "same_scene_as_beat": same_scene_beat,
                "lens": staging["lens"],
                "mood": mood,
                "final_prompt": final_prompt,
                "keyframe_prompt": keyframe_prompt,
                "safe_fallback_prompt": safe_fallback,
                "sanitizer_fixes_applied": fixes,
                "prompt_char_length": len(final_prompt),
            }
        )
        if (idx + 1) % 10 == 0:
            time.sleep(0.001)

    gc.collect()

    # Build 4 High-CTR 16:9 Thumbnail Concepts using distinct psychological formulas matched to Niche + Style
    lead_char = script_pkg["character_bible"][0] if script_pkg.get("character_bible") else None
    lead_desc = lead_char["safe_physical_descriptor"] if lead_char else "intense documentary protagonist in period attire"
    lead_id = lead_char["id"] if lead_char else "CHAR_01"
    hero_prop = niche_bible["environment_props"].split(",")[0].strip()

    thumb_templates = [
        f"#THUMB_01 [F1_SPLIT_CONTRAST|16:9|HIGH_CTR] {style_lock}. Rule of Thirds thumbnail composition: dramatic chest-up close-up of {lead_id} ({lead_desc}) on right third staring forward with fierce guarded intensity; left third shows high-contrast symbolic focal scene of {hero_prop} illuminated by stark crimson-amber rim light; clean negative space for post-production headline. Palette: {niche_bible['color_grade']}. 3-layer depth, crisp mobile readability — {STRICT_NEGATIVE_GUARDS}",
        f"#THUMB_02 [F2_SMOKING_GUN_INSERT|16:9|HIGH_CTR] {style_lock}. Macro-foreground + deep-shadow split thumbnail: razor-sharp foreground close-up of {hero_prop} caught in glowing amber desk pool while {lead_id} ({lead_desc}) watches from left third against towering period architecture ({script_pkg['region_lock']}, {script_pkg['era_lock']}). Lighting: {niche_bible['lighting_signature']}. Max 3 focal elements — {STRICT_NEGATIVE_GUARDS}",
        f"#THUMB_03 [F3_SPOTLIGHT_SILHOUETTE|16:9|HIGH_CTR] {style_lock}. High-mystery projector-cone thumbnail: silhouetted profile of {lead_id} ({lead_desc}) standing inside a sweeping warm spotlight beam slicing across dark slate backdrop toward glowing distant crisis skyline. Palette: {niche_bible['color_grade']} — {STRICT_NEGATIVE_GUARDS}",
        f"#THUMB_04 [F4_MONUMENT_SCALE|16:9|HIGH_CTR] {style_lock}. Dual-lighting dramatic reveal thumbnail: intense 85mm close-up of {lead_id} ({lead_desc}) lit half in warm tungsten amber and half in cold midnight blue, atmospheric rain or dust drifting across foreground, razor-sharp eyes, clean uncluttered opposite third — {STRICT_NEGATIVE_GUARDS}",
    ]

    return {
        "schema": "deepdoc-prompt-pack/v2",
        "topic": script_pkg["topic"],
        "niche": niche,
        "visual_style": style_key,
        "style_lock": style_lock,
        "mode": mode,
        "total_prompts": len(prompts),
        "sanitizer_total_auto_fixes": total_auto_fixes,
        "zero_dummy_errors_verified": all(
            ("STRICTLY NO text" in p["final_prompt"])
            and ("Lens:" in p["final_prompt"])
            and ("Camera:" in p["final_prompt"])
            and ("Lighting:" in p["final_prompt"])
            and (200 <= p["prompt_char_length"] <= 2200)
            for p in prompts
        ),
        "prompts": prompts,
        "thumbnail_prompts": thumb_templates,
    }
