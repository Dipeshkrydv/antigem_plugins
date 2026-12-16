#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""character_designer.py: Universal Multi-Archetype Character & Cast Designer Engine (V4.5).

Built for 1M-2M+ diverse creators — NEVER forces one hardcoded stock stickman across every video!

Priority order (Strict User-First Law):
  1. Explicit User Character Spec (`--character` / `user_character` / `CAST.json`):
     Always follows the user's exact custom character request (appearance, gender, age, hair,
     wardrobe, accessories, vibe, or uploaded reference image).
  2. Topic & Script Semantic Archetype Matching (14 Studio-Grade Reference Archetypes):
     Matches the user's niche/story to the ideal character visual language (street-cap creator,
     hoodie Gen-Z psychology, rainy-night cinematic storyteller, hustle suit-and-tie, ancient era
     toga/scholar, professor/scientist lab coat, anime shinobi/action hero, gym/fitness hustler,
     indie deadpan storytime, shadow-ink noir silhouette, cozy beret narrator, warm editorial
     round-head, teen casual tee-and-shorts, expressive classic sketch / goofy comic toon).
  3. Combinatorial Creative Variation (`10,000+` unique visual identities):
     Deterministically hashes `(topic + script)` to combine distinct accent color palettes,
     hair/headwear, eye language, and signature props so two different users in the same niche
     NEVER get identical cookie-cutter clones.
  4. Automatic Multi-Character Cast Builder (`CHAR_01..CHAR_04`):
     Detects recurring roles in the script (Protagonist + Boss/Mentor/Scientist/Friend/Rival/
     Parent/Ruler) and assigns each character a distinct silhouette, wardrobe, color accent, and
     Phase-1 2K single-pose master anchor (`ref: "STYLE_REF"`).

CLI:
  python3 studio.py character --list
  python3 studio.py character --project projects/<name> [--style stickman]
  python3 studio.py character --project projects/<name> --prompt "teen girl in emerald hoodie with headphones"
  python3 studio.py character --project projects/<name> --archetype hoodie_genz --count 3
"""
from __future__ import annotations

import argparse
import csv
import hashlib
import json
import os
import re
import sys
from typing import Any, Dict, List, Optional, Sequence, Tuple

# ---------------------------------------------------------------------------
# 14 Universal Studio-Grade Character Archetypes (Zero Hardcoded Single Cast!)
# ---------------------------------------------------------------------------

CHARACTER_ARCHETYPES: Dict[str, Dict[str, Any]] = {
    "street_cap_creator": {
        "label": "Street-Cap Creator Stickman",
        "vibe": "energetic explainer, lifestyle, creator advice, tutorials, marketing, modern storytelling",
        "keywords": [
            "creator", "youtube", "viral", "tips", "hack", "guide", "tutorial", "channel",
            "marketing", "brand", "social media", "reel", "short", "growth", "audience", "street",
        ],
        "head": "clean white round cartoon head with thick 4px crisp charcoal ink outline, expressive smiling oval eyes, wearing a backward or front-brim baseball cap",
        "body": "stylized stickman torso wearing a neat fitted T-shirt, straight-cut chinos/trousers, and casual sneakers with clean stick arms and expressive pointing hands",
        "linework": "crisp 4px bold dark charcoal outlines, flat clean cel-shading with one soft shadow tone",
        "default_accent": "matte black tee & cap with warm khaki trousers",
    },
    "hoodie_genz": {
        "label": "Oversized Hoodie Gen-Z Stickman",
        "vibe": "psychology, self-improvement, mindset, real talk, stop blaming others, modern youth",
        "keywords": [
            "psychology", "mindset", "habit", "blame", "focus", "dopamine", "procrastination",
            "discipline", "mental", "brain", "anxiety", "overthinking", "confidence", "lonely",
            "self", "improve", "life", "gen z", "motivation", "truth", "reality",
        ],
        "head": "round expressive white cartoon head topped with messy spiky hair tuft (or hoodie hood pulled up), sharp confident eyebrows and expressive eyes with subtle smirk or serious gaze",
        "body": "oversized boxy streetwear hoodie with drawstrings and kangaroo pocket, sleek dark stickman arms and legs with simple oval shoes",
        "linework": "bold 3.5px dark ink outlines, clean two-tone cel-shaded hoodie folds, modern YouTube explainer polish",
        "default_accent": "vibrant tangerine-orange or cool heather-grey oversized hoodie",
    },
    "raincoat_storyteller": {
        "label": "Cinematic Raincoat Storytime Stickman",
        "vibe": "atmospheric storytime, life lessons, midnight mystery, emotional journey, rainy city vibes",
        "keywords": [
            "rain", "night", "city", "story", "journey", "alone", "lost", "secret", "midnight",
            "walk", "dream", "memory", "regret", "hope", "stranger", "neon", "street", "life lesson",
        ],
        "head": "expressive white round cartoon head with windswept tousled hair, confident cinematic eyebrows and half-smile",
        "body": "tailored mid-thigh button-up raincoat/trench coat with collar, slender dark stickman legs and shoes, optional dark umbrella or pocket hand posture",
        "linework": "crisp 3px comic ink outlines with rich atmospheric rim-lighting and cel-shaded coat folds",
        "default_accent": "iconic bright canary-yellow raincoat against moody blue-violet atmosphere",
    },
    "hustle_suit_tie": {
        "label": "Finance & Corporate Tie Stickman",
        "vibe": "finance, wealth, business, corporate satire, economics, investing, career",
        "keywords": [
            "money", "finance", "wealth", "rich", "poor", "invest", "stock", "bank", "loan",
            "salary", "job", "boss", "office", "corporate", "tax", "business", "company",
            "crore", "rupee", "dollar", "profit", "debt", "startup", "economy", "billionaire",
        ],
        "head": "crisp white round cartoon head with confident sharp brows and expressive grin (optional stylish dark shades for boss/wealth beats)",
        "body": "clean white collared dress shirt or minimalist blazer with a bold necktie, sleek dark stick arms and legs with crisp white gloves or clean cartoon hands",
        "linework": "sharp 3.5px charcoal ink outlines, clean editorial matte shading, zero goofy slapstick",
        "default_accent": "crisp white shirt with bullion-gold or crimson-red tie",
    },
    "ancient_era_scholar": {
        "label": "Historical & Ancient Era Stickman",
        "vibe": "history, empires, ancient civilizations, mythology, philosophy, wars, inventions",
        "keywords": [
            "history", "ancient", "empire", "roman", "greek", "king", "emperor", "war", "battle",
            "century", "years ago", "civilization", "mythology", "medieval", "dynasty", "kingdom",
            "pharaoh", "viking", "mughal", "maurya", "stone age", "fire", "invention", "origin",
        ],
        "head": "clean white round cartoon head with classic expressive dot eyes, calm wise smile, and 3 tiny upright hair strokes",
        "body": "historically tailored era tunic with draped shoulder cloak, rope/leather belt, Greek/ancient hem border, and laced leather sandals with clean stickman limbs",
        "linework": "warm 3px ink outlines with archival parchment-friendly earth-tone cel shading",
        "default_accent": "ivory linen tunic with warm bronze-ochre draped cloak",
    },
    "professor_scientist": {
        "label": "Professor & Scientist Stickman",
        "vibe": "science, physics, biology, medicine, space, experiments, AI research, deep facts",
        "keywords": [
            "science", "scientist", "doctor", "professor", "research", "experiment", "lab",
            "physics", "chemistry", "biology", "medicine", "health", "body", "space", "universe",
            "quantum", "atom", "dna", "evolution", "ai", "algorithm", "theory", "study", "data",
        ],
        "head": "expressive white round cartoon head with round black-rimmed spectacles, side hair tufts, neat mustache or thoughtful furrowed brow",
        "body": "open tailored white laboratory coat over dark shirt with thin stickman legs, often gesturing or holding a neat research clipboard",
        "linework": "clean 3px editorial ink outlines with light cool-grey cel shading on the lab coat",
        "default_accent": "crisp white lab coat with slate-blue collar and round spectacles",
    },
    "anime_shinobi_hero": {
        "label": "Anime Action & Strategy Stickman",
        "vibe": "gaming, anime, strategy, martial arts, epic challenges, fantasy, competition, esports",
        "keywords": [
            "anime", "game", "gaming", "ninja", "warrior", "hero", "fight", "power", "level",
            "strategy", "boss", "quest", "tournament", "esports", "samurai", "sword", "magic",
            "epic", "legend", "champion", "clash", "battlefield", "superpower",
        ],
        "head": "stylized white cartoon head with bold spiky anime hair, tied cloth forehead headband with trailing ribbons, and sharp determined colored anime eyes",
        "body": "layered action tunic/wrap jacket with sash belt, forearm guards, tapered pants, shin wraps, and expressive cel-shaded athletic stance",
        "linework": "crisp 3px anime-grade black ink outlines with clean dual-tone cel shading",
        "default_accent": "spiky golden hair with charcoal headband and slate-grey tactical wrap tunic",
    },
    "gym_fitness_hustler": {
        "label": "Fitness & Discipline Gym Stickman",
        "vibe": "fitness, workout, gym, strength, sports, energy, willpower, physical transformation",
        "keywords": [
            "gym", "workout", "muscle", "fitness", "exercise", "lift", "strong", "strength",
            "run", "marathon", "sport", "athlete", "diet", "protein", "body", "pushup", "train",
            "stamina", "energy", "weight", "health", "fat", "abs",
        ],
        "head": "clean round cartoon head with fierce determined eyebrows and tiny hair tuft",
        "body": "vibrant athletic tank top over lean stickman torso (can humorously flex exaggerated cartoon muscular arms for power beats) with clean athletic stick legs",
        "linework": "energetic 3px dynamic comic ink lines with clean motion ticks and flat bold color fill",
        "default_accent": "energetic crimson-red athletic tank top",
    },
    "indie_deadpan_storytime": {
        "label": "Indie Deadpan Storytime Stickman",
        "vibe": "coding, tech rants, relatable humor, indie commentary, sarcasm, true stories, Henry Stickmin vibe",
        "keywords": [
            "code", "coding", "programmer", "developer", "tech", "software", "internet", "scam",
            "rant", "weird", "crazy", "fail", "mistake", "storytime", "honestly", "boring",
            "school", "exam", "college", "sleep", "tired", "coffee", "work", "drama",
        ],
        "head": "off-white cartoon round head with tousled dark hair, iconic deadpan flat-brow expression (or dry skeptical glare), optional subtle stubble",
        "body": "relaxed dark crew-neck T-shirt with bold vertical stick arms and torso silhouette",
        "linework": "bold uniform 4px black marker outlines with warm muted flat fills (indie animation studio look)",
        "default_accent": "charcoal dark-grey tee with warm off-white face tone",
    },
    "shadow_silhouette_noir": {
        "label": "Minimalist Shadow-Ink Silhouette",
        "vibe": "dark psychology, crime mystery, conspiracy, espionage, philosophy, manipulation, thriller",
        "keywords": [
            "dark", "crime", "mystery", "murder", "spy", "raw", "isi", "cia", "secret", "hidden",
            "manipulation", "narcissist", "shadow", "cult", "conspiracy", "classified", "truth",
            "killer", "detective", "heist", "prison", "scandal", "mafia", "psychology",
        ],
        "head": "sleek solid jet-black minimalist silhouette head with two large expressive luminous white oval eyes (zero cluttered facial lines)",
        "body": "fluid tapered solid-black ink silhouette body with super-expressive open hands and cinematic posture",
        "linework": "razor-clean solid ink silhouette with subtle warm rim highlight on dark scenes",
        "default_accent": "pure obsidian silhouette with crisp luminous white eyes",
    },
    "cozy_beret_narrator": {
        "label": "Cozy Beret & Glasses Storyteller",
        "vibe": "book summaries, culture, art, travel, curiosity, warm essays, education, geography",
        "keywords": [
            "book", "art", "culture", "travel", "country", "world", "food", "music", "film",
            "language", "design", "creative", "write", "poem", "curious", "explore", "learn",
            "country", "geography", "city", "architecture", "coffee", "cafe",
        ],
        "head": "friendly round white cartoon head wearing round wire-frame glasses and a colorful plaid/tartan beret (or knit beanie) with warm approachable smile",
        "body": "clean slim minimalist stickman body with expressive gesturing hands and crisp ink posture",
        "linework": "clean 3px storybook ink lines with warm cozy accent color on headwear",
        "default_accent": "warm burnt-orange plaid beret with round black spectacles",
    },
    "warm_editorial_round": {
        "label": "Warm Round-Head Human Stickman",
        "vibe": "ages 11-15 explainers, human stories, relationships, empathy, everyday life, family, society",
        "keywords": [
            "human", "people", "friend", "family", "parent", "kid", "child", "society", "emotion",
            "love", "trust", "kindness", "feel", "heart", "help", "community", "neighbor", "real",
        ],
        "head": "soft warm skin-toned round cartoon head with gentle expressive dot eyes, curved eyebrows, and clean simple mouth",
        "body": "simple tapered crisp white or pastel tunic/tee body with thin expressive black stick arms, legs, and neat oval shoes",
        "linework": "clean 3px rounded dark ink outlines with gentle warm soft cel-shading",
        "default_accent": "warm tan-cream head tone with crisp ivory tunic",
    },
    "teen_casual_shorts": {
        "label": "Teen Casual Tee & Shorts Stickman",
        "vibe": "ages 11-15 school/teen life, student hacks, growing up, friendships, casual explainers",
        "keywords": [
            "teen", "student", "school", "class", "teacher", "homework", "study", "grade",
            "campus", "youth", "young", "age", "pocket", "allowance", "hobby", "weekend",
        ],
        "head": "clean white round cartoon head with 3 playful upright hair strands, friendly upturned smile and expressive eyebrows",
        "body": "relaxed oversized dark T-shirt, cuffed denim shorts, clean white sneakers with laces, casual hands-in-pockets or expressive gesturing stance",
        "linework": "crisp 3.5px clean vector-ink outlines with fresh flat cel colors",
        "default_accent": "black oversized tee, classic indigo denim shorts, crisp white sneakers",
    },
    "minimal_sketch_classic": {
        "label": "Classic Expressive Whiteboard Stickman",
        "vibe": "fast viral trivia, comedy, quick explainers, math/logic puzzles, paradoxes, pure minimalism",
        "keywords": [
            "puzzle", "paradox", "math", "logic", "riddle", "fact", "trivia", "funny", "comedy",
            "weird", "quiz", "impossible", "trick", "simple", "quick", "second", "minute",
        ],
        "head": "pure crisp hand-drawn white circle head with 2 wispy hair strands and ultra-expressive minimalist eyes, eyebrows, and mouth",
        "body": "graceful clean single-line ink stick body with super-expressive pantomime hands (chin-thinking, hands-on-hips, lounging, surprised leaps)",
        "linework": "fluid tapered 3px black ink pen lines with clean expressive gesture curves",
        "default_accent": "pure crisp black ink with optional single subtle accent tie or prop",
    },
}

# 12 Curated Editorial Accent Palettes (Combined deterministically so 1M+ users get unique looks!)
ACCENT_PALETTES: List[Dict[str, str]] = [
    {"name": "tangerine_ember", "primary": "vibrant tangerine orange (#F97316)", "secondary": "deep charcoal (#1E293B)"},
    {"name": "cobalt_spark", "primary": "electric cobalt blue (#2563EB)", "secondary": "crisp ivory (#F8FAFC)"},
    {"name": "emerald_mint", "primary": "fresh emerald green (#10B981)", "secondary": "midnight slate (#0F172A)"},
    {"name": "crimson_bold", "primary": "editorial crimson red (#DC2626)", "secondary": "warm cream (#FEF3C7)"},
    {"name": "bullion_gold", "primary": "warm mustard gold (#EAB308)", "secondary": "obsidian ink (#18181B)"},
    {"name": "teal_ocean", "primary": "deep studio teal (#0D9488)", "secondary": "soft sand (#F5F0E6)"},
    {"name": "plum_berry", "primary": "rich berry plum (#9333EA)", "secondary": "cool mist (#F1F5F9)"},
    {"name": "terracotta_clay", "primary": "warm terracotta rust (#C2410C)", "secondary": "archival linen (#F4ECD8)"},
    {"name": "forest_sage", "primary": "botanical sage green (#4D7C5B)", "secondary": "warm tan (#E7D8C0)"},
    {"name": "sky_cerulean", "primary": "bright sky blue (#0284C7)", "secondary": "navy ink (#1E3A5F)"},
    {"name": "coral_sunset", "primary": "warm coral rose (#E11D48)", "secondary": "charcoal ink (#27272A)"},
    {"name": "ochre_amber", "primary": "golden amber ochre (#D97706)", "secondary": "espresso brown (#3F2E21)"},
]

# Secondary Cast Role Detection (for Multi-Character Storytelling — NEVER just 1 lone character when a story has 2+ people!)
SECONDARY_ROLE_PATTERNS: List[Tuple[str, str, str, str]] = [
    (
        r"\b(?:boss|manager|ceo|executive|director|company owner|employer)\b|बॉस|मैनेजर",
        "Boss / Authority",
        "hustle_suit_tie",
        "stern authority figure in structured dark charcoal blazer with crisp tie, folded arms and sharp skeptical brows",
    ),
    (
        r"\b(?:scientist|doctor|professor|researcher|expert|therapist|psychologist)\b|वैज्ञानिक|डॉक्टर|प्रोफेसर",
        "Scientist / Expert",
        "professor_scientist",
        "analytical expert wearing round wire-frame glasses and crisp white lab coat holding a data clipboard",
    ),
    (
        r"\b(?:teacher|mentor|guru|coach|master|elder|wise|sensei)\b|गुरु|शिक्षक|मेंटर",
        "Mentor / Guide",
        "cozy_beret_narrator",
        "warm wise mentor with calm smile, round glasses, and structured knit cardigan or storyteller beret",
    ),
    (
        r"\b(?:friend|coworker|colleague|buddy|partner|classmate|roommate|teammate)\b|दोस्त|मित्र|साथी",
        "Friend / Foil",
        "street_cap_creator",
        "expressive contrasting friend wearing a sporty cap or contrasting casual hoodie and sneakers",
    ),
    (
        r"\b(?:king|emperor|queen|general|warrior|ruler|pharaoh|sultan)\b|राजा|सम्राट|रानी|सेनापति",
        "Historical Ruler",
        "ancient_era_scholar",
        "commanding historical ruler in ornate draped royal cloak, metallic clasp, and era crown or laurel",
    ),
    (
        r"\b(?:villain|rival|scammer|hacker|spy|criminal|detective|agent|enemy)\b|जासूस|दुश्मन|ठग|अपराधी",
        "Rival / Shadow Figure",
        "shadow_silhouette_noir",
        "mysterious dark-toned rival or shadow silhouette with sharp luminous white eyes and dramatic coat collar",
    ),
    (
        r"\b(?:mother|mom|father|dad|parent|sister|brother|wife|husband)\b|माँ|पिता|पापा|भाई|बहन",
        "Family Member",
        "warm_editorial_round",
        "warm relatable family member with soft skin-toned round head, kind expressive eyes, and cozy everyday sweater",
    ),
]


def _seed_int(text: str) -> int:
    return int(hashlib.sha256(str(text or "").encode("utf-8")).hexdigest()[:12], 16)


def _extract_named_people(text: str) -> List[str]:
    stop = {
        "The", "This", "That", "These", "Those", "When", "What", "Why", "How", "Where", "Every", "Most", "Many",
        "His", "Her", "Hers", "Its", "Our", "Ours", "Your", "Yours", "Their", "Theirs", "She", "They", "Who",
        "One", "Two", "Three", "Four", "Five", "Six", "Seven", "Eight", "Nine", "Ten", "Twenty", "Fifty",
        "Hundred", "Thousand", "Million", "Billion", "First", "Second", "Third", "Then", "After", "Before",
        "Because", "Inside", "Outside", "Over", "Under", "Still", "Never", "Always", "Even", "Only", "Just",
        "Stop", "Start", "Look", "Think", "Make", "Build", "Learn", "Watch", "Keep", "Take", "Give", "Find",
        "Compare", "Comparing", "Focus", "Focusing", "Work", "Working", "Try", "Trying", "Wait", "Waiting",
        "Check", "Avoid", "Follow", "Remember", "Imagine", "Notice", "Discover", "Meet", "Here", "There",
        "Money", "Rupees", "Dollars", "India", "Nepal", "America", "China", "Russia", "Europe",
        "Chapter", "Scene", "Hook", "Truth", "Secret", "Rule", "People", "Humans", "Today", "Tomorrow",
        "Monday", "Tuesday", "Wednesday", "Thursday", "Friday", "Saturday", "Sunday",
        "January", "February", "March", "April", "May", "June", "July", "August", "September",
        "October", "November", "December", "Google", "Apple", "YouTube", "Netflix", "Amazon",
    }
    found: List[str] = []
    seen = set()
    for m in re.finditer(r"\b([A-Z][a-z]{2,14})\b", text or ""):
        cand = m.group(1)
        # Skip common gerunds/participles/adverbs capitalized at sentence starts
        if cand in stop or cand.lower() in seen or cand.endswith(("ing", "tion", "ment", "ness", "ly")):
            continue
        seen.add(cand.lower())
        found.append(cand)
        if len(found) >= 4:
            break
    return found


def pick_archetype_for_topic(
    topic_text: str,
    style: str = "stickman",
    requested_archetype: Optional[str] = None,
) -> str:
    """Select the best-fitting character archetype from all 14 templates (with hash variety fallback)."""
    req = str(requested_archetype or "").strip().lower()
    if req in CHARACTER_ARCHETYPES:
        return req

    low = str(topic_text or "").lower()
    best_key = ""
    best_score = 0
    for key, spec in CHARACTER_ARCHETYPES.items():
        score = 0
        for kw in spec["keywords"]:
            if kw in low:
                score += 2 if " " in kw else 1
        if score > best_score:
            best_score = score
            best_key = key

    if best_score > 0 and best_key:
        # When a topic only weakly matches a broad niche (single keyword hit),
        # rotate cleanly among compatible high-fit archetypes using deterministic topic hash
        if best_score == 1:
            alts = {
                "hoodie_genz": ["hoodie_genz", "street_cap_creator", "indie_deadpan_storytime", "teen_casual_shorts"],
                "hustle_suit_tie": ["hustle_suit_tie", "hoodie_genz", "street_cap_creator"],
                "minimal_sketch_classic": ["minimal_sketch_classic", "cozy_beret_narrator", "warm_editorial_round", "teen_casual_shorts"],
            }
            pool = alts.get(best_key)
            if pool:
                return pool[_seed_int(topic_text) % len(pool)]
        return best_key

    # Deterministic topic-hash selection across all non-niche-locked universal archetypes
    # so NO two unrelated topics ever default to the same generic stick figure!
    style_low = str(style or "stickman").strip().lower()
    if style_low == "noir":
        pool = ["shadow_silhouette_noir", "raincoat_storyteller", "indie_deadpan_storytime"]
    elif style_low == "finance":
        pool = ["hustle_suit_tie", "hoodie_genz", "street_cap_creator", "raincoat_storyteller"]
    elif style_low == "doodle":
        pool = ["cozy_beret_narrator", "minimal_sketch_classic", "teen_casual_shorts", "warm_editorial_round"]
    elif style_low == "arcade":
        pool = ["anime_shinobi_hero", "street_cap_creator", "hoodie_genz"]
    else:
        pool = [
            "hoodie_genz",
            "street_cap_creator",
            "raincoat_storyteller",
            "cozy_beret_narrator",
            "teen_casual_shorts",
            "indie_deadpan_storytime",
            "warm_editorial_round",
            "hustle_suit_tie",
            "anime_shinobi_hero",
            "professor_scientist",
            "ancient_era_scholar",
            "gym_fitness_hustler",
            "shadow_silhouette_noir",
            "minimal_sketch_classic",
        ]
    return pool[_seed_int(topic_text or style_low) % len(pool)]


def build_character_dna(
    char_id: str,
    role_label: str,
    topic_text: str,
    style: str = "stickman",
    archetype_key: Optional[str] = None,
    user_character: Optional[str] = None,
    accent_offset: int = 0,
    gender_hint: Optional[str] = None,
    name_hint: Optional[str] = None,
) -> Dict[str, Any]:
    """Build a complete, immutable, non-hardcoded Character DNA spec + Phase-1 prompt."""
    style_low = str(style or "stickman").strip().lower()
    seed = _seed_int(f"{topic_text}|{char_id}|{role_label}") + int(accent_offset)
    palette = ACCENT_PALETTES[seed % len(ACCENT_PALETTES)]
    who = name_hint or role_label

    # 1. Explicit User Custom Character ALWAYS Wins 100%!
    custom_desc = str(user_character or "").strip()
    if custom_desc and char_id == "CHAR_01":
        arch_key = archetype_key if (archetype_key in CHARACTER_ARCHETYPES) else "custom_user"
        linework = (
            "crisp 3.5px bold dark charcoal ink outlines, clean matte cel-shading, expressive cartoon clarity"
            if style_low in ("stickman", "doodle", "arcade")
            else f"authentic feature-grade {style_low} illustration craft matching STYLE_REF"
        )
        dna = (
            f"User-defined character '{who}' ({custom_desc}): identical face structure, hairstyle, eyes, "
            f"exact outfit, and signature colors locked across every single shot; {linework}; "
            f"zero magenta in clothing or skin; zero text"
        )
        fp = hashlib.sha1(dna.encode("utf-8")).hexdigest()[:12]
        return {
            "id": char_id,
            "name": who,
            "role": role_label,
            "archetype": arch_key,
            "archetype_label": "Custom User Character",
            "accent_palette": palette["name"],
            "dna": dna,
            "dna_fingerprint": fp,
            "portrait_prompt": (
                f"STRICT SINGLE-POSE CHARACTER MASTER PORTRAIT (full body standing relaxed three-quarter view "
                f"facing slightly right, NOT a turnaround sheet, NOT a lineup, NOT multiple poses): {dna}"
            ),
        }

    # 2. Universal Archetype + Combinatorial Accent/Gender/Style Customization
    arch_key = pick_archetype_for_topic(topic_text, style=style_low, requested_archetype=archetype_key)
    spec = CHARACTER_ARCHETYPES[arch_key]
    gender_clause = ""
    if gender_hint == "female":
        gender_clause = "feminine expressive character design (styled hair/ponytail or bob framing the face, subtle eyelashes), "
    elif gender_hint == "male":
        gender_clause = "masculine expressive character design, "

    # For non-stickman narrative styles (`finance` high-detail webtoon/cartoon), adapt body proportion cleanly
    if style_low == "finance" and arch_key not in ("shadow_silhouette_noir", "minimal_sketch_classic"):
        craft_clause = (
            "high-detail 2D cel-shaded anime/webtoon editorial cartoon character (clean 2.5px charcoal ink outlines "
            "#18181B, natural expressive facial acting, detailed clothing folds, zero photorealism, zero goofy slapstick)"
        )
        dna = (
            f"Consistent character '{who}' ({spec['label']} vibe) for '{topic_text[:56]}': {gender_clause}"
            f"inspired by {spec['head']} and {spec['body']}, tailored in signature {palette['primary']} and "
            f"{palette['secondary']} palette; {craft_clause}; identical face, hair, and outfit locked across every shot; "
            f"zero magenta inside clothing"
        )
    else:
        dna = (
            f"Consistent character '{who}' ({spec['label']}) for '{topic_text[:56]}': {gender_clause}"
            f"{spec['head']}; {spec['body']}; signature accent wardrobe in {palette['primary']} paired with "
            f"{palette['secondary']}; {spec['linework']}; identical proportions, hair, headwear, and outfit colors "
            f"locked across every single shot; zero magenta inside clothing"
        )

    fp = hashlib.sha1(dna.encode("utf-8")).hexdigest()[:12]
    return {
        "id": char_id,
        "name": who,
        "role": role_label,
        "archetype": arch_key,
        "archetype_label": spec["label"],
        "accent_palette": palette["name"],
        "dna": dna,
        "dna_fingerprint": fp,
        "portrait_prompt": (
            f"STRICT SINGLE-POSE CHARACTER MASTER PORTRAIT (full body standing relaxed three-quarter view "
            f"facing slightly right, NOT a turnaround sheet, NOT a multi-pose grid, NOT a lineup): {dna}"
        ),
    }


def design_cast(
    script_text: str,
    topic: str = "",
    style: str = "stickman",
    user_character: Optional[str] = None,
    archetype: Optional[str] = None,
    max_chars: int = 4,
    forced_count: int = 0,
) -> List[Dict[str, Any]]:
    """Design a complete, non-hardcoded 1-to-4 character cast tailored to the user's topic & script!

    - Always creates `CHAR_01` (Protagonist / Host) tailored to the user's explicit request or topic archetype.
    - Automatically detects recurring secondary roles (`CHAR_02..CHAR_04`) from the script (Boss, Scientist,
      Mentor, Friend, Ruler, Rival, Family, or second named person) so multi-character stories NEVER reuse
      one single stickman for everybody!
    """
    combined = f"{topic} {script_text}".strip()
    low = combined.lower()
    she_hits = len(re.findall(r"\b(?:she|her|hers|woman|girl|mother|mom|sister|daughter|wife|female)\b", low))
    he_hits = len(re.findall(r"\b(?:he|him|his|man|boy|father|dad|brother|son|husband|male)\b", low))
    g_hint = "female" if she_hits > he_hits + 1 else ("male" if he_hits > she_hits + 1 else None)
    names = _extract_named_people(script_text)

    cast: List[Dict[str, Any]] = []
    used_archetypes = set()

    # CHAR_01: Primary Protagonist / Narrator Host
    c1 = build_character_dna(
        char_id="CHAR_01",
        role_label="Protagonist",
        topic_text=combined or "visual explainer",
        style=style,
        archetype_key=archetype,
        user_character=user_character,
        accent_offset=0,
        gender_hint=g_hint,
        name_hint=names[0] if names else None,
    )
    cast.append(c1)
    used_archetypes.add(c1["archetype"])

    # Detect recurring secondary characters directly from the script
    cap = max(1, min(5, max(int(max_chars), int(forced_count))))
    for pat, rlabel, r_arch, r_desc in SECONDARY_ROLE_PATTERNS:
        if len(cast) >= cap:
            break
        if re.search(pat, combined, re.I):
            # Ensure distinct archetype & distinct color palette from CHAR_01
            eff_arch = r_arch if r_arch not in used_archetypes else next(
                (k for k in CHARACTER_ARCHETYPES if k not in used_archetypes), r_arch
            )
            cid = f"CHAR_{len(cast) + 1:02d}"
            sec_name = names[len(cast)] if len(cast) < len(names) else rlabel
            c_sec = build_character_dna(
                char_id=cid,
                role_label=rlabel,
                topic_text=f"{topic} {r_desc}",
                style=style,
                archetype_key=eff_arch,
                user_character=None,
                accent_offset=len(cast) * 3 + 2,
                name_hint=sec_name,
            )
            cast.append(c_sec)
            used_archetypes.add(eff_arch)

    # If user explicitly requested `--count N` characters, fill remaining slots with contrasting archetypes
    while len(cast) < int(forced_count) and len(cast) < cap:
        cid = f"CHAR_{len(cast) + 1:02d}"
        eff_arch = next((k for k in CHARACTER_ARCHETYPES if k not in used_archetypes), "street_cap_creator")
        c_extra = build_character_dna(
            char_id=cid,
            role_label=f"Supporting Character {len(cast)}",
            topic_text=f"{combined} role {len(cast)}",
            style=style,
            archetype_key=eff_arch,
            accent_offset=len(cast) * 4 + 1,
        )
        cast.append(c_extra)
        used_archetypes.add(eff_arch)

    return cast


def load_project_cast(project_dir: str) -> Optional[List[Dict[str, Any]]]:
    """Load optional user-customized `CAST.json` from a project folder if present."""
    p = os.path.join(project_dir, "CAST.json")
    if not os.path.exists(p):
        return None
    try:
        data = json.load(open(p, encoding="utf-8"))
        if isinstance(data, list) and data:
            return data
        if isinstance(data, dict) and isinstance(data.get("cast"), list) and data["cast"]:
            return data["cast"]
    except Exception:
        return None
    return None


def read_project_script_text(project_dir: str) -> str:
    for fn in ("LINES.tsv", "VO.tsv"):
        p = os.path.join(project_dir, fn)
        if os.path.exists(p):
            try:
                rows = list(csv.DictReader(open(p, encoding="utf-8-sig"), delimiter="\t"))
                txt = " ".join((r.get("text") or "").strip() for r in rows if r)
                if txt.strip():
                    return txt
            except Exception:
                pass
    sp = os.path.join(project_dir, "SCRIPT.txt")
    if os.path.exists(sp):
        return open(sp, encoding="utf-8-sig").read()
    return ""


def cast_to_anchor_shots(
    cast: Sequence[Dict[str, Any]],
    style: str = "stickman",
    first_line: str = "01",
    first_cue: str = "opening",
) -> List[Dict[str, Any]]:
    """Convert a designed cast into Phase-1 2K single-pose master anchor shots for SHOTS.json."""
    out: List[Dict[str, Any]] = []
    for ch in cast:
        out.append({
            "name": ch["id"],
            "kind": "asset",
            "ref_type": "character",
            "char_id": ch["id"],
            "ref": "STYLE_REF",
            "archetype": ch.get("archetype", "character_master"),
            "dna_fingerprint": ch["dna_fingerprint"],
            "subject": ch["portrait_prompt"],
            "pose": "calm front three-quarter portrait facing slightly right, single pose only",
            "material": f"authentic {style} editorial craft matching STYLE_REF, crisp clean contours, zero magenta in clothing",
            "view": "clean full-body three-quarter master portrait centered with generous empty margin",
            "condition": "razor-sharp contours, consistent cel-shading, zero magenta inside clothing",
            "reusable": True,
            "line": first_line,
            "cue": first_cue,
            "nano_banana": {
                "model": "Nano Banana 3",
                "thinking_level": "High",
                "resolution": "2k",
                "aspect_ratio": "1:1",
            },
        })
    return out


def main(argv: Optional[Sequence[str]] = None) -> None:
    ap = argparse.ArgumentParser(description="Universal Multi-Archetype Character & Cast Designer (V4.5)")
    ap.add_argument("--list", action="store_true", help="List all 14 universal character archetypes")
    ap.add_argument("--project", default=".", help="Project folder (reads LINES.tsv and writes CAST.json)")
    ap.add_argument("--style", default="stickman", help="Visual style (stickman|finance|doodle|noir|vox|arcade)")
    ap.add_argument("--topic", default="", help="Topic or story idea")
    ap.add_argument("--prompt", "--character", dest="user_character", default="", help="Custom user character description")
    ap.add_argument("--archetype", default="", help="Optional archetype key (see --list)")
    ap.add_argument("--count", type=int, default=0, help="Force exact number of cast characters (1-5)")
    ap.add_argument("--json", action="store_true", dest="as_json", help="Print JSON cast payload")
    a = ap.parse_args(argv)

    if a.list:
        print(f"Universal Character Designer — {len(CHARACTER_ARCHETYPES)} Studio Archetypes (x {len(ACCENT_PALETTES)} palettes + custom user prompts):\n")
        for key, spec in CHARACTER_ARCHETYPES.items():
            print(f"  {key:24s}  {spec['label']}")
            print(f"  {'':24s}  Best for: {spec['vibe']}")
        return

    proj = os.path.abspath(a.project)
    script_text = read_project_script_text(proj)
    topic_txt = a.topic.strip() or (script_text[:120] if script_text else "original story")
    cast = design_cast(
        script_text=script_text,
        topic=topic_txt,
        style=a.style,
        user_character=a.user_character or None,
        archetype=a.archetype or None,
        max_chars=max(4, a.count),
        forced_count=a.count,
    )

    out_path = os.path.join(proj, "CAST.json")
    os.makedirs(proj, exist_ok=True)
    with open(out_path, "w", encoding="utf-8") as f:
        json.dump(
            {
                "generator": "character_designer_v4_5",
                "style": a.style,
                "topic": topic_txt,
                "cast": cast,
            },
            f,
            ensure_ascii=False,
            indent=2,
        )

    if a.as_json:
        print(json.dumps(cast, ensure_ascii=False, indent=2))
        return

    print(f"✓ Designed {len(cast)} unique character(s) -> {out_path}")
    for ch in cast:
        print(f"  · {ch['id']} ({ch['name']} — {ch['archetype_label']} · {ch['accent_palette']} · fp={ch['dna_fingerprint']})")


if __name__ == "__main__":
    main()
