#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""story_director.py: Intelligent Story-to-Scene Director (V4.1).

Implements the complete semantic directorial pipeline:
  Script (LINES.tsv / VO.tsv / raw text)
    -> Story Analysis (entity extraction, currency auto-detect, 7-act arc, metaphor mapping,
       density oscillation, mature finance / 3-mode Vox / stickman asset registry)
    -> Scene Planning (explicit V4.1 surfaces, zero consecutive layout repeats, smooth pacing)
    -> Asset Blueprint (SHOTS.json with Nano Banana 3 photorealistic editorial DNA & 0% orphans)
    -> Motion & Audio Choreography (EDIT.json with V4.1 finance/Vox/stickman motion primitives)

CLI:
    python3 core/story_director.py --project <dir> [--lines LINES.tsv] [--style finance]
                                   [--mode white|dark|mix] [--aspect 16:9]
"""
from __future__ import annotations

import argparse
import csv
import hashlib
import json
import math
import os
import re
import sys
from pathlib import Path
from typing import Any, Dict, List, Optional, Sequence, Set, Tuple, Union

_CORE_DIR = Path(__file__).resolve().parent
if str(_CORE_DIR) not in sys.path:
    sys.path.insert(0, str(_CORE_DIR))

import script_audit  # noqa: E402

try:
    import nano_banana as _nb  # noqa: E402
except Exception:
    _nb = None

# ---------------------------------------------------------------------------
# Style Profiles & Nano Banana 3 DNA Locks (V4.1)
# ---------------------------------------------------------------------------

_DEFAULT_STYLE_PROFILES: Dict[str, Dict[str, Any]] = {
    "finance": {
        "pack_key": "finance_psychology",
        "bg": "cinema_3d_dark",
        "alt_surfaces": ["cinema_3d_dark", "cinema_3d_light"],
        "palette": (
            "midnight slate #0F172A, obsidian #0B0F17, editorial cream #F7F3EB, bullion gold #F5B700, "
            "emerald gain #22C55E, crimson loss #EF4444, muted crowd grey #64748B"
        ),
        "palette_hex": {
            "obsidian_bg": "#0B0F17",
            "slate_surface": "#0F172A",
            "archival_ivory": "#F7F3EB",
            "brushed_gold": "#F5B700",
            "emerald_gain": "#22C55E",
            "crimson_loss": "#EF4444",
            "muted_steel": "#64748B",
        },
        "medium": (
            "2D cel-shaded vector-ink cartoon editorial illustration and webtoon-grade narrative storytelling "
            "(clean 2.5-4px charcoal ink outlines #18181B, flat-to-two-tone cel shading, zero photorealism, zero comedy)"
        ),
        "lighting": "clean 2D cel-shaded lighting for explainers; motivated day/night emotional narrative lighting for story beats",
        "music_bed": "music/tech_and_corporate/tech_modern.mp3",
        "transitions": ["anamorphic_wipe", "zoom_blur", "rack_dissolve"],
        "use_character": False,
        "paradox_mode": "color_wipe",
    },
    "vox": {
        "pack_key": "vox_white",
        "bg": "vox_sky_white",
        "alt_surfaces": ["vox_sky_white", "archival_linen"],
        "palette": (
            "sunlit archival paper #F4ECD8, atmospheric teal-gold sky #2B6E7D #E8C57B, "
            "charcoal ink #1A1815, editorial crimson #C84038, botanical sage #4F7D5B"
        ),
        "palette_hex": {
            "paper_floor": "#F4ECD8",
            "sky_teal": "#2B6E7D",
            "sky_gold": "#E8C57B",
            "charcoal_ink": "#1A1815",
            "editorial_crimson": "#C84038",
            "botanical_sage": "#4F7D5B",
        },
        "medium": (
            "ultra-detailed Google Flow Nano Banana 3 photorealistic editorial documentary photography "
            "and 3D paper-craft diorama matte painting"
        ),
        "lighting": "sunlit warm museum editorial daylight with luminous teal-gold sky fill",
        "music_bed": "music/documentary_and_history/history_serious.mp3",
        "transitions": ["whip_paper", "pan_spread", "paper_slide", "luma_wipe", "smooth_zoom"],
        "use_character": False,
        "paradox_mode": "color_wipe",
    },
    "documentary": {
        "pack_key": "vox_white",
        "bg": "vox_sky_white",
        "alt_surfaces": ["vox_sky_white", "archival_linen"],
        "palette": (
            "sunlit archival paper #F4ECD8, atmospheric teal-gold sky #2B6E7D #E8C57B, "
            "charcoal ink #1A1815, editorial crimson #C84038, botanical sage #4F7D5B"
        ),
        "palette_hex": {
            "paper_floor": "#F4ECD8",
            "sky_teal": "#2B6E7D",
            "sky_gold": "#E8C57B",
            "charcoal_ink": "#1A1815",
            "editorial_crimson": "#C84038",
            "botanical_sage": "#4F7D5B",
        },
        "medium": (
            "ultra-detailed Google Flow Nano Banana 3 photorealistic editorial documentary photography "
            "and 3D diorama matte painting"
        ),
        "lighting": "even sunlit museum editorial daylight with tactile physical paper and stone detail",
        "music_bed": "music/documentary_and_history/history_serious.mp3",
        "transitions": ["pan_spread", "whip_paper", "paper_slide", "smooth_zoom"],
        "use_character": False,
        "paradox_mode": "color_wipe",
    },
    "box": {
        "pack_key": "vox_white",
        "bg": "vox_sky_white",
        "alt_surfaces": ["vox_sky_white", "archival_linen"],
        "palette": (
            "sunlit archival paper #F4ECD8, atmospheric teal-gold sky #2B6E7D #E8C57B, "
            "charcoal ink #1A1815, editorial crimson #C84038"
        ),
        "palette_hex": {
            "paper_floor": "#F4ECD8",
            "sky_teal": "#2B6E7D",
            "sky_gold": "#E8C57B",
            "charcoal_ink": "#1A1815",
            "editorial_crimson": "#C84038",
        },
        "medium": (
            "ultra-detailed Google Flow Nano Banana 3 photorealistic editorial photography and "
            "3D diorama matte painting"
        ),
        "lighting": "sunlit warm museum editorial daylight with grounded soft contact shadows",
        "music_bed": "music/documentary_and_history/history_serious.mp3",
        "transitions": ["whip_paper", "pan_spread", "paper_slide", "smooth_zoom"],
        "use_character": False,
        "paradox_mode": "color_wipe",
    },
    "stickman": {
        "pack_key": "stickman_story",
        "bg": "stickman_card",
        "alt_surfaces": ["stickman_card"],
        "palette": (
            "bright flat cartoon palette: clear blue skies, fresh greens, clean whites, cream-to-pale-blue "
            "radial card #FCF9EE -> #C4DEF0, clean dark ink #1C202C, coral orange #E6783C"
        ),
        "palette_hex": {
            "card_in": "#FCF9EE",
            "card_out": "#C4DEF0",
            "ink": "#1C202C",
            "accent_orange": "#E6783C",
            "sky_blue": "#4B96C8",
        },
        "medium": (
            "hand-drawn 2D cartoon illustration for a history/science explainer channel with clean dark ink "
            "outlines, flat colours with soft shading, full-bleed colourful scenes and simple round-head "
            "stick-figure characters with dot eyes and thin limbs"
        ),
        "lighting": "balanced neutral daylight flat cartoon shading (not sepia/brown in bright default look)",
        "music_bed": "music/tech_and_corporate/tech_modern.mp3",
        "transitions": ["smooth_glide", "cut", "smooth_zoom", "whip_pan_blur", "iris_reveal", "smooth_morph"],
        "camera": "breath",
        "use_character": True,
        "paradox_mode": "collage_card",
    },
    "noir": {
        "pack_key": "vox_dark",
        "bg": "dark",
        "alt_surfaces": ["dark"],
        "palette": "deep obsidian shadows #0C0D11, warm ivory #ECE8DE, blood crimson #D7263D, practical amber #F2A541",
        "palette_hex": {
            "dark_bg": "#0C0D11",
            "ivory": "#ECE8DE",
            "crimson": "#D7263D",
            "amber": "#F2A541",
        },
        "medium": "cinematic low-key chiaroscuro investigative film still with matte-painting detail and 35mm grain",
        "lighting": "hard practical chiaroscuro lighting with deep crushed shadows and rim illumination",
        "music_bed": "music/crime_and_suspense/mystery_ambient.mp3",
        "transitions": ["luma_wipe", "dip", "pan_spread", "smooth_zoom"],
        "use_character": False,
        "paradox_mode": "color_wipe",
    },
    "doodle": {
        "pack_key": "doodle_notebook",
        "bg": "notebook",
        "alt_surfaces": ["notebook", "chalk", "grid", "kraft"],
        "palette": (
            "warm sketchbook cream #F8F6EF, charcoal felt-tip ink #1F1C18, tomato red crayon #C8321B, "
            "sunflower yellow highlighter #F6BE1A, cobalt blue crayon #224DC2"
        ),
        "palette_hex": {
            "paper_canvas": "#F8F6EF",
            "charcoal_ink": "#1F1C18",
            "tomato_red": "#C8321B",
            "sunflower_yellow": "#F6BE1A",
            "cobalt_blue": "#224DC2",
            "chalk_slate": "#1C2924",
        },
        "medium": (
            "expressive hand-drawn felt-tip ink and dry wax-crayon editorial sketchbook illustration "
            "with lively charcoal linework, hand-inked cross-hatching, and vibrant 3-crayon shading"
        ),
        "lighting": "flat natural sketchbook page illumination with hand-inked hatching depth, zero glossy CGI shadows",
        "music_bed": "music/tech_and_corporate/tech_modern.mp3",
        "transitions": ["whip_paper", "paper_slide", "smooth_glide", "smooth_zoom"],
        "camera": "breath",
        "use_character": True,
        "paradox_mode": "sketch_flip",
    },
    "arcade": {
        "pack_key": "arcade_retro",
        "bg": "crt_grid",
        "alt_surfaces": ["crt_grid", "dark"],
        "palette": "deep arcade indigo #0D0F24, electric cyan #00E5FF, neon magenta #FF2E93, arcade gold #FFD43B",
        "palette_hex": {
            "crt_bg": "#0D0F24",
            "cyan": "#00E5FF",
            "magenta": "#FF2E93",
            "gold": "#FFD43B",
        },
        "medium": "authentic 16-bit retro arcade pixel-art game scene with crisp unblurred integer pixels",
        "lighting": "crisp pixel-art CRT neon highlights with authentic limited 16-bit palette",
        "music_bed": "music/tech_and_corporate/No_Copyright_Music_Dark_Synthwave_Stranger_Things_Type_Music_by.mp3",
        "transitions": ["cut", "smooth_zoom", "luma_wipe"],
        "use_character": False,
        "paradox_mode": "color_wipe",
    },
}

# ---------------------------------------------------------------------------
# 2D Cartoon Finance Explainer Props (Instant Cartoon Cutouts — ZERO Photorealism)
# ---------------------------------------------------------------------------

FINANCE_PSYCHOLOGY_PROPS: Dict[str, Dict[str, str]] = {
    "gold_bullion": {
        "subject": "2D cel-shaded cartoon stack of bullion gold bars and coins (#F5B700) with crisp 3.5px charcoal ink outlines (#18181B)",
        "material": "clean flat-matte 2D cartoon vector-ink with subtle cel highlight, zero readable serial text, zero photorealism",
        "view": "isometric three-quarter hero angle",
        "archetype": "gold / compounding wealth",
    },
    "bank_marble": {
        "subject": "2D cel-shaded cartoon neoclassical bank building icon with slate pillars, cream facade (#F7F3EB), and gold emblem (#F5B700)",
        "material": "clean flat-matte 2D cartoon vector-ink with crisp 3.5px charcoal outlines, zero photorealism",
        "view": "three-quarter architectural icon elevation",
        "archetype": "institution / bank",
    },
    "brass_hourglass": {
        "subject": "2D cel-shaded cartoon brass-and-glass hourglass with bright golden sand (#F5B700) pouring steadily downward",
        "material": "clean 2D cartoon vector-ink illustration with crisp 3.5px charcoal outline and flat cel shading",
        "view": "straight-on centered vertical view",
        "archetype": "time horizon / patience",
    },
    "chess_king": {
        "subject": "2D cel-shaded cartoon dark slate chess king piece (#1E293B) with bright bullion gold collar ring (#F5B700)",
        "material": "clean flat-matte 2D cartoon vector-ink with crisp 3.5px charcoal outlines",
        "view": "three-quarter hero profile",
        "archetype": "strategy / discipline",
    },
    "investor_silhouette": {
        "subject": "Composed minimalist 2D cel-shaded cartoon guide in slate-navy sweater (#1E293B) with white collar and tiny gold pin (#F5B700), hand thoughtfully on chin",
        "material": "clean 2D cartoon vector-ink editorial character with crisp 3.5px charcoal outline, zero goofy comedy",
        "view": "three-quarter upper-body profile",
        "archetype": "decision maker / calm analyst",
    },
    "ledger_vault": {
        "subject": "2D cel-shaded cartoon circular steel bank vault door (#334155) with gold combination wheel (#F5B700) and emerald lock indicator (#22C55E)",
        "material": "clean flat-matte 2D cartoon vector-ink with crisp 3.5px charcoal outlines",
        "view": "straight-on front elevation",
        "archetype": "security / capital vault",
    },
    "marble_labyrinth": {
        "subject": "2D cel-shaded cartoon isometric cashflow maze in slate (#1E293B) and cream (#F7F3EB) with one glowing emerald exit path (#22C55E)",
        "material": "clean 2D cartoon vector-ink illustration with crisp 3.5px charcoal outlines, zero photorealism",
        "view": "angled 45-degree isometric view",
        "archetype": "cashflow / debt maze",
    },
    "silver_scales": {
        "subject": "2D cel-shaded cartoon balance scale (#F5B700) weighing emerald banknote stack (#22C55E) against crimson debt block (#EF4444)",
        "material": "clean flat-matte 2D cartoon vector-ink with crisp 3.5px charcoal outlines",
        "view": "straight-on centered view",
        "archetype": "tradeoff / comparison",
    },
    "currency_bundle": {
        "subject": "2D cel-shaded cartoon tied stack of emerald banknotes (#22C55E) bound by a bullion gold strap (#F5B700)",
        "material": "clean 2D cartoon vector-ink with flat cel shading, zero fake serial text",
        "view": "isometric three-quarter top-front angle",
        "archetype": "cashflow / liquidity",
    },
    "vintage_map": {
        "subject": "2D cel-shaded cartoon cream map parchment (#F7F3EB) with bold dashed route line and crimson pin (#EF4444)",
        "material": "clean 2D cartoon vector-ink with crisp 3.5px charcoal outline, zero readable gibberish text",
        "view": "flat-lay orthographic view",
        "archetype": "geography / path",
    },
    "flowchart_gears": {
        "subject": "2D cel-shaded cartoon interlocking emerald (#22C55E) and gold (#F5B700) system gears with clean curved flow arrows",
        "material": "clean flat-matte 2D cartoon vector-ink with crisp 3.5px charcoal outlines",
        "view": "centered front flat icon view",
        "archetype": "algorithm / mechanism",
    },
    "tiffin_dabba": {
        "subject": "2D cel-shaded cartoon 3-tier stainless-steel Indian tiffin box (dabba) with top wire handle",
        "material": "clean 2D cartoon cel shading with crisp 3px charcoal ink outlines",
        "view": "three-quarter front view",
        "archetype": "daily grind / working life",
    },
}

# ---------------------------------------------------------------------------
# Vox / Documentary Photorealistic Cutout Props (Museum-Grade Craft)
# ---------------------------------------------------------------------------

VOX_EDITORIAL_PROPS: Dict[str, Dict[str, str]] = {
    "vintage_map": FINANCE_PSYCHOLOGY_PROPS["vintage_map"],
    "archival_building": {
        "subject": "Historic neoclassical central bank and stock exchange stone facade photographed in crisp museum detail",
        "material": "authentic weathered limestone masonry and carved classical portico, photographic cutout",
        "view": "straight-on orthographic architectural elevation",
        "archetype": "landmark / architecture",
    },
    "brass_compass": {
        "subject": "Weathered antique maritime brass pocket compass with dark charcoal needle and beveled glass face",
        "material": "patinated solid brass and optical glass, museum macro photography",
        "view": "slight angled overhead macro view",
        "archetype": "navigation / discovery",
    },
    "antique_ledger": {
        "subject": "Open cloth-bound archival linen ledger book with textured cream rag pages and crimson wax bookmark ribbon (#C84038)",
        "material": "hand-stitched cotton rag paper and linen hardcover, zero readable gibberish text",
        "view": "angled editorial flat-lay product photography",
        "archetype": "archival record / ledger",
    },
    "gold_bullion": FINANCE_PSYCHOLOGY_PROPS["gold_bullion"],
    "brass_hourglass": FINANCE_PSYCHOLOGY_PROPS["brass_hourglass"],
    "silver_scales": FINANCE_PSYCHOLOGY_PROPS["silver_scales"],
    "ledger_vault": FINANCE_PSYCHOLOGY_PROPS["ledger_vault"],
}

# ---------------------------------------------------------------------------
# Stickman Modular Prop Catalog (Used strictly for `stickman` style)
# ---------------------------------------------------------------------------

MODULAR_PROPS: Dict[str, Dict[str, str]] = {
    "gold_coin": {
        "subject": "Single minimalist editorial bullion gold coin (#F5B700) with embossed geometric rim",
        "material": "brushed matte gold vector-ink with crisp 4px charcoal outline",
        "view": "slight three-quarter floating hero view",
        "archetype": "coin / medal / jewel",
    },
    "banknote_stack": {
        "subject": "Neat tied stack of emerald-green editorial currency banknotes (#22C55E) with bullion-gold paper strap (#F5B700)",
        "material": "crisp textured paper vector-ink illustration, zero fake serial text",
        "view": "isometric three-quarter top-front angle",
        "archetype": "money / currency stack",
    },
    "money_tree": {
        "subject": "Stylized editorial financial growth tree sprouting emerald banknotes (#22C55E) and bullion-gold coin blossoms (#F5B700) from a slate planter",
        "material": "flat-matte 2D editorial vector-ink illustration with 4px charcoal contours",
        "view": "straight-on centered silhouette",
        "archetype": "symbolic metaphor",
    },
    "credit_card": {
        "subject": "Minimalist matte-black corporate credit card with gold EMV chip and crimson alert stripe (#EF4444)",
        "material": "flat-matte vector-ink finish, zero readable numbers or logos",
        "view": "angled three-quarter product view",
        "archetype": "tool / prop",
    },
    "wallet_cutout": {
        "subject": "Structured dark charcoal leather wallet opening slightly at the top seam",
        "material": "flat-matte 2D editorial ink illustration with warm highlight edge",
        "view": "three-quarter front view",
        "archetype": "tool / prop",
    },
    "house_asset": {
        "subject": "Minimalist modern architectural house cutout with slate-navy roof (#1E293B) and warm cream facade",
        "material": "isometric 2D editorial vector-ink illustration",
        "view": "isometric three-quarter front elevation",
        "archetype": "building / model",
    },
    "office_tower": {
        "subject": "High-contrast B&W archival financial district skyscraper cutout with subtle print grain",
        "material": "vintage monochrome archival cutout",
        "view": "low-angle architectural elevation",
        "archetype": "building / model",
    },
    "calculator": {
        "subject": "Retro-modern matte slate financial calculator with bright emerald equals button (#22C55E)",
        "material": "clean matte 2D editorial vector-ink illustration, blank screen",
        "view": "top-down slight tilt",
        "archetype": "tool / prop",
    },
    "piggy_bank": {
        "subject": "Minimalist matte-cream ceramic piggy bank with bullion-gold coin slot (#F5B700)",
        "material": "flat cel-shaded 2D editorial ink illustration",
        "view": "side three-quarter profile facing right",
        "archetype": "tool / prop",
    },
    "vault_door": {
        "subject": "Heavy circular brushed-steel bank vault door with gold combination dial (#F5B700)",
        "material": "high-contrast 2D editorial ink illustration with metallic sheen lines",
        "view": "straight-on front elevation",
        "archetype": "symbol / emblem",
    },
    "tax_document": {
        "subject": "Crisp cream official financial ledger sheet with abstract ink bar lines and a red corner seal (#EF4444)",
        "material": "textured archival paper 2D editorial illustration, zero gibberish letters",
        "view": "slight angled flat-lay",
        "archetype": "document / ledger",
    },
    "briefcase": {
        "subject": "Structured charcoal executive leather briefcase (#1E293B) with brass clasp (#F5B700)",
        "material": "clean 2D editorial vector-ink illustration",
        "view": "straight-on three-quarter profile",
        "archetype": "tool / prop",
    },
    "hourglass": {
        "subject": "Minimalist glass and brass editorial hourglass with fine golden sand pouring downward",
        "material": "clean 2D editorial vector-ink illustration with crisp glass highlights",
        "view": "centered front vertical view",
        "archetype": "clock / calendar / date",
    },
    "vintage_map": {
        "subject": "Torn-edge vintage archival cartography map parchment with compass rose and subtle topographical contour lines",
        "material": "tactile warm cream rag paper print texture, zero readable place text",
        "view": "flat-lay orthographic overhead view",
        "archetype": "map / diagram",
    },
}

HERO_POSE_PROMPTS: Dict[str, str] = {
    "idle": "Standing relaxed in three-quarter view facing right, poised posture, arms resting naturally at sides, subtle confident expression",
    "explain": "Facing three-quarter right, right hand raised presenting clearly toward a visual chart on the right side, alert engaged eyes",
    "shock": "Wide startled eyes, sharply raised eyebrows, both hands raised near cheeks in sudden shock, slight lean backward",
    "think": "One hand resting thoughtfully on chin, narrowed analytical eyes gazing slightly upward, contemplative posture",
    "walk": "Mid-stride purposeful walk facing right, carrying a compact dark leather briefcase in left hand",
    "celebrate": "Confident warm smile, one fist raised smoothly in quiet triumph, upright shoulders",
    "stressed": "Slightly slumped shoulders, one hand rubbing forehead in stress over mounting pressure, furrowed brows",
}

# ---------------------------------------------------------------------------
# Visual Metaphor Engine (Bilingual EN + HI + Hinglish)
# ---------------------------------------------------------------------------

METAPHOR_LIBRARY: Dict[str, Dict[str, Any]] = {
    "compounding_growth": {
        "label": "Compounding & Exponential Growth",
        "keywords": [
            "compound", "compounding", "grow", "grows", "growing", "growth", "invest", "investing",
            "investment", "sip", "wealth", "return", "returns", "portfolio", "exponential",
            "snowball", "dividend", "interest", "multiply", "multiplies", "double", "triple",
            "richer", "billionaire", "millionaire", "crorepati", "equity", "mutual fund", "stock",
            "निवेश", "ब्याज", "चक्रवृद्धि", "बढ़ोतरी", "दौलत", "रिटर्न", "कम्पाउंडिंग", "निवेशक",
            "अमीर", "शेयर", "करोड़पति", "ग्रोथ", "फायदा", "मुनाफा", "nivesh", "byaaj", "daulat",
        ],
        "visual_metaphor": "Exponential trajectory paired with solid gold bullion and rising wealth momentum",
        "layout": "finance_split",
        "hero_pose": "celebrate",
        "props": ["money_tree", "banknote_stack", "gold_coin"],
        "finance_props": ["gold_bullion", "currency_bundle", "bank_marble"],
        "vox_props": ["gold_bullion", "archival_building"],
        "primary_items": ["spline_chart", "odometer", "asset"],
        "transition": "smooth_zoom",
        "sfx": "sfx/click/click.mp3",
    },
    "cashflow_trap": {
        "label": "Cashflow Drain, Debt & Expense Trap",
        "keywords": [
            "cashflow", "expense", "expenses", "salary", "paycheck", "tax", "taxes", "emi",
            "debt", "loan", "bill", "bills", "credit card", "spend", "spending", "budget",
            "drain", "drains", "trap", "fee", "fees", "leak", "liability", "liabilities",
            "broke", "bankrupt", "interest rate", "penalty", "charge", "mortgage", "burn",
            "lifestyle", "creep", "impulse",
            "खर्च", "खर्चा", "सैलरी", "टैक्स", "कर्ज", "कर्ज़", "ईएमआई", "लोन", "बिल",
            "जाल", "नुकसान", "उधार", "जेब", "क्रेडिट कार्ड", "किस्त", "kharch", "karz", "jaal",
        ],
        "visual_metaphor": "Architectural obsidian labyrinth and inflow-outflow pressure showing silent capital erosion",
        "layout": "finance_split",
        "hero_pose": "stressed",
        "props": ["wallet_cutout", "gold_coin", "credit_card", "tax_document"],
        "finance_props": ["marble_labyrinth", "ledger_vault", "currency_bundle"],
        "vox_props": ["antique_ledger", "ledger_vault"],
        "primary_items": ["calc_card", "asset", "cross"],
        "transition": "whip_paper",
        "sfx": "sfx/pop/es_mouth_pop_1_sfxprod.mp3",
    },
    "time_habit": {
        "label": "Time Horizon, Decades & Daily Habit",
        "keywords": [
            "time", "wait", "waiting", "decade", "decades", "year", "years", "daily",
            "habit", "habits", "routine", "every day", "every month", "patience", "age",
            "retire", "retirement", "clock", "deadline", "schedule", "years later", "months",
            "30 days", "10 years", "20 years", "30 years", "60+ years", "lifetime", "future",
            "साल", "वर्ष", "दशक", "समय", "वक्त", "रोज़", "रोज", "आदत", "इंतजार",
            "रिटायरमेंट", "उम्र", "महीने", "दिन", "घड़ी", "saal", "waqt", "samay", "roz", "aadat",
        ],
        "visual_metaphor": "Machined brass hourglass and sweeping time horizon illustrating cumulative patience",
        "layout": "timeline",
        "hero_pose": "think",
        "props": ["hourglass"],
        "finance_props": ["brass_hourglass", "bank_marble"],
        "vox_props": ["brass_hourglass", "brass_compass"],
        "primary_items": ["clock", "timeline", "tiles"],
        "transition": "pan_spread",
        "sfx": "sfx/camera/digital_camera_click.wav",
    },
    "comparison_choice": {
        "label": "A vs B Comparison & Fork in the Road",
        "keywords": [
            "vs", "versus", "compare", "comparison", "choice", "choices", "two paths",
            "before", "after", "rich", "poor", "buy", "rent", "smart", "dumb", "winner",
            "loser", "instead", "difference", "contrast", "either", "whereas", "while",
            "middle class", "wealthy", "trap vs", "asset vs", "emi vs", "sip vs",
            "discipline", "impulse", "patience", "greed",
            "बनाम", "तुलना", "फर्क", "अंतर", "रास्ते", "खरीदना", "किराया", "सही", "गलत",
            "पहले", "बाद", "अमीर", "गरीब", "बजाय", "मुकाबले", "banam", "fark", "ameer", "gareeb",
        ],
        "visual_metaphor": "High-contrast strategic tradeoff weighed on machined brass balance scales",
        "layout": "compare_cards",
        "hero_pose": "explain",
        "props": ["house_asset", "banknote_stack"],
        "finance_props": ["silver_scales", "chess_king", "bank_marble"],
        "vox_props": ["silver_scales", "archival_building"],
        "primary_items": ["bento_card", "balance_scale", "asset"],
        "transition": "whip_paper",
        "sfx": "sfx/whoosh/01_simple_whoosh_a.wav",
    },
    "share_allocation": {
        "label": "Percentage Split, Share & Inflation Bite",
        "keywords": [
            "percent", "%", "share", "allocation", "inflation", "slice", "half", "quarter",
            "majority", "minority", "ratio", "split", "cut", "portion", "rate", "margin",
            "90%", "80%", "70%", "50%", "20%", "12%", "10%", "erodes", "purchasing power",
            "प्रतिशत", "फ़ीसदी", "हिस्सा", "महंगाई", "बंटवारा", "आधा", "चौथाई", "दर",
            "mehngai", "hissa", "pratishat",
        ],
        "visual_metaphor": "Precision proportional breakdown highlighting silent percentage erosion",
        "layout": "stat_grid",
        "hero_pose": "explain",
        "props": ["calculator", "piggy_bank"],
        "finance_props": ["gold_bullion", "ledger_vault", "currency_bundle"],
        "vox_props": ["antique_ledger", "gold_bullion"],
        "primary_items": ["kpi_ring", "pie", "odometer"],
        "transition": "paper_slide",
        "sfx": "sfx/ui/es_sci_fi_games_ui_menu_very_short_close_14_epidemicsound.mp3",
    },
    "origin_geography": {
        "label": "Historical Origin, Geography & Global Flow",
        "keywords": [
            "history", "origin", "century", "empire", "trade", "route", "country", "nation",
            "india", "america", "wall street", "london", "mumbai", "new york", "city", "tokyo",
            "bangkok", "europe", "asia", "journey", "road", "border", "migration", "map",
            "global", "world", "war", "founded", "1957", "1929", "1971", "1991", "2008",
            "central bank", "reserve", "economy", "export",
            "इतिहास", "शुरुआत", "भारत", "अमेरिका", "दुनिया", "व्यापार", "नक्शा", "शहर",
            "देश", "सदी", "युद्ध", "मुंबई", "बाज़ार", "itihas", "bharat", "duniya",
        ],
        "visual_metaphor": "Archival copperplate cartography map tracing global historical corridors",
        "layout": "map_story",
        "hero_pose": "walk",
        "props": ["vintage_map", "office_tower", "briefcase"],
        "finance_props": ["vintage_map", "bank_marble", "ledger_vault"],
        "vox_props": ["vintage_map", "brass_compass", "archival_building"],
        "primary_items": ["pin", "rule", "photo"],
        "transition": "pan_spread",
        "sfx": "sfx/camera/camera_shutter.mp3",
    },
    "turning_point_paradox": {
        "label": "Turning Point, Revelation & Behavioral Paradox",
        "keywords": [
            "but", "until", "however", "suddenly", "catch", "paradox", "twist", "shock",
            "secret", "truth", "reality", "mistake", "lie", "illusion", "crash", "collapse",
            "hidden", "actually", "nobody", "plot twist", "turns out", "wait", "problem",
            "wrong", "scam", "steals", "vanish", "silent", "danger", "warning", "fear",
            "greed", "panic", "psychology", "mindset", "ego", "bias", "emotion", "brain",
            "लेकिन", "तभी", "असली सच", "राज़", "राज", "धोखा", "झटका", "गलती", "ग़लती",
            "सच्चाई", "भ्रम", "मगर", "ट्विस्ट", "अचानक", "रुको", "lekin", "tabhi", "dhoka", "raaz",
        ],
        "visual_metaphor": "High-contrast psychological turning point inside a monolithic stone vault corridor",
        "layout": "duo",
        "hero_pose": "shock",
        "props": ["vault_door", "tax_document"],
        "finance_props": ["investor_silhouette", "chess_king", "marble_labyrinth"],
        "vox_props": ["ledger_vault", "archival_building"],
        "primary_items": ["psychology_meter", "color_wipe", "asset"],
        "transition": "luma_wipe",
        "sfx": "sfx/riser/bass_riser.wav",
    },
    "closing_manifesto": {
        "label": "Closing Thesis, Rule & Actionable Manifesto",
        "keywords": [
            "rule", "lesson", "remember", "takeaway", "conclusion", "never forget",
            "start today", "freedom", "choice is yours", "summary", "golden rule",
            "formula", "principle", "truth is", "that's why", "build your", "protect",
            "नियम", "सबक", "याद रखो", "याद रखना", "आज़ादी", "फैसला", "निष्कर्ष",
            "आज से", "शुरुआत", "सूत्र", "niyam", "sabak", "yaad rakho", "aazaadi",
        ],
        "visual_metaphor": "Calm architectural horizon and single sovereign gold emblem anchoring the closing thesis",
        "layout": "quote",
        "hero_pose": "celebrate",
        "props": ["briefcase", "gold_coin"],
        "finance_props": ["chess_king", "gold_bullion"],
        "vox_props": ["brass_compass", "archival_building"],
        "primary_items": ["manifesto_stack", "asset"],
        "transition": "whip_paper",
        "sfx": "sfx/camera/camera_flash.mp3",
    },
    "data_dossier": {
        "label": "Editorial Data Breakdown & Quantitative Evidence",
        "keywords": [
            "data", "study", "report", "number", "numbers", "fact", "stats", "billion",
            "million", "crore", "lakh", "average", "median", "survey", "research", "record",
            "आंकड़े", "रिपोर्ट", "रिसर्च", "करोड़", "लाख", "औसत", "नंबर", "रिकॉर्ड",
        ],
        "visual_metaphor": "Measured dark architectural marble dossier anchoring comparative evidence",
        "layout": "chart_focus",
        "hero_pose": "explain",
        "props": ["calculator", "tax_document"],
        "finance_props": ["bank_marble", "investor_silhouette", "currency_bundle"],
        "vox_props": ["antique_ledger", "archival_building"],
        "primary_items": ["bar_chart", "odometer", "asset"],
        "transition": "paper_slide",
        "sfx": "sfx/click/click.mp3",
    },
}

# ---------------------------------------------------------------------------
# Entity Extraction & Safe Tokenization Patterns (Preserves $200,000 / ₹5,00,000!)
# ---------------------------------------------------------------------------

_CURRENCY_RE = re.compile(
    r"(?P<sym>₹|\$|€|£|Rs\.?\s*)\s*(?P<num>\d[\d,]*(?:\.\d+)?)\s*"
    r"(?P<unit>Cr\.?|crores?|lakhs?|L\b|K\b|M\b|B\b|T\b|million|billion|trillion|हज़ार|हजार|लाख|करोड़)?"
    r"(?P<per>\s*/\s*(?:day|month|mo|yr|year|दिन|महीने|साल))?",
    re.I,
)
_HI_CURRENCY_RE = re.compile(
    r"(?P<num>\d[\d,]*(?:\.\d+)?)\s*(?P<unit>करोड़|लाख|हज़ार|हजार|रुपये|रुपए|crore|crores|lakh|lakhs)\b",
    re.I,
)
_PERCENT_RE = re.compile(r"(?P<num>\d[\d,]*(?:\.\d+)?)\s*(?:%|percent|प्रतिशत|फ़ीसदी)", re.I)
_YEAR_RE = re.compile(r"\b(?P<year>(?:18|19|20)\d{2})\b")
_TIMESPAN_RE = re.compile(
    r"(?P<num>\d+(?:\.\d+)?)\+?\s*(?P<unit>years?|yrs?|months?|weeks?|days?|hours?|decades?|साल|वर्ष|महीने|दिन|दशक)\b",
    re.I,
)
_MULTIPLIER_RE = re.compile(
    r"(?P<raw>(?:\d+(?:\.\d+)?\s*[xX]\b|\d+\s*(?:गुना|times)\b|"
    r"(?:₹|\$|€|£)\s*\d[\d,]*(?:\.\d+)?\s*/\s*(?:day|month|mo|yr|year|दिन|महीने|साल)))",
    re.I,
)
_VS_RE = re.compile(
    r"([\u0900-\u097FA-Za-z0-9₹$€£%,.]+(?:\s+[\u0900-\u097FA-Za-z0-9₹$€£%,.]+){0,2})\s+"
    r"(?:vs\.?|versus|बनाम)\s+"
    r"([\u0900-\u097FA-Za-z0-9₹$€£%,.]+(?:\s+[\u0900-\u097FA-Za-z0-9₹$€£%,.]+){0,2})",
    re.I,
)
_COMPARE_PAIR_PATTERNS: List[Tuple[re.Pattern, Tuple[str, str]]] = [
    (re.compile(r"\bbefore\b.*\bafter\b|पहले.*बाद", re.I), ("Before", "After")),
    (re.compile(r"\brich\b.*\bpoor\b|अमीर.*गरीब", re.I), ("Rich", "Poor")),
    (re.compile(r"\bbuy\b.*\brent\b|खरीदना.*किराया", re.I), ("Buy", "Rent")),
    (re.compile(r"\basset\b.*\bliabilit", re.I), ("Asset", "Liability")),
    (re.compile(r"\bsip\b.*\bemi\b|\bemi\b.*\bsip\b", re.I), ("EMI Trap", "SIP Wealth")),
    (re.compile(r"\bsaving\b.*\binvesting\b|\bsave\b.*\binvest\b", re.I), ("Saving", "Investing")),
    (re.compile(r"\bdiscipline\b.*\bimpulse\b|\bpatience\b.*\bpanic\b", re.I), ("Discipline", "Impulse")),
]

_PLACE_RE = re.compile(
    r"\b(Wall Street|New York|London|Tokyo|Bangkok|Mumbai|Delhi|India|America|United States|"
    r"Europe|China|Japan|Singapore|Zurich|Paris|Berlin|Dubai|Silicon Valley|Hong Kong|Rome|Athens|"
    r"Egypt|Cairo|Venice|Geneva|Kyoto|Seoul|Osaka|Istanbul|Bretton Woods)\b",
    re.I,
)

_CAMERA_ROTATION: List[Tuple[str, str, str, str, str]] = [
    ("wide", "wide establishing shot", "24mm", "eye level", "slow dolly push-in"),
    ("medium", "medium editorial shot", "35mm", "slight three-quarter angle", "gentle lateral drift"),
    ("close", "tight close-up shot", "50mm", "eye level", "subtle push-in"),
    ("detail", "macro detail insert", "85mm macro", "high 30-degree angle", "locked crisp focus"),
    ("medium", "medium low-angle hero shot", "35mm", "low angle", "slow upward tilt"),
    ("wide", "high-angle overview shot", "28mm", "high angle looking down", "slow overhead track"),
]

_STOP_WORDS = set(
    "a an the of to in on at for and or is are was were be been it its this that these those with as by from "
    "he she they we you i his her their our your not no do does did so if then than there here what which who "
    "how why when where can could would should will just only very into over under about out up down more most still yet also "
    "का के की को में से पर और या है हैं था थी थे यह वह ये वो एक भी तो ही न नहीं कि जो जब तक लिए साथ बाद "
    "हम आप तुम उस उन इस इन कर करना किया गया गई हुआ हुई रहा रही रहे होता होती होते".split()
)

# Strip punctuation EXCEPT commas/decimals flanked by digits ($200,000, 12.5%) and hyphens inside compound words (three-wheeled)
_PUNCT_KEEP_NUM_RE = re.compile(
    r"(?:(?<!\d)[,.]|[,.](?!\d)|(?<![A-Za-z0-9])-|-(?![A-Za-z0-9])|[।॥?!;:\"“”‘’—–()\[\]…*_~^])+"
)
_PUNCT_ALL_RE = re.compile(r"[।॥?!.,;:\"“”‘’—–\-()\[\]…*_~^]+")

# UI widget terms that must NEVER leak into bg_* Nano Banana 3 image prompts
_UI_WIDGET_LEAK_RE = re.compile(
    r"\b(?:animated\s+)?(?:kpi|percentage\s+ring|pie\s+wedge|calc\s+card|bento\s+card|"
    r"highlight\s+sweep|serif\s+numeral|editorial\s+numeral|speech\s+bubble|thought\s+bubble|"
    r"state\s*swap|color\s*wipe|odometer|spline\s+chart|bar\s+chart|psychology\s+meter|"
    r"kraft\s+tape|manifesto\s+stack|ui\s+widget|progress\s+bar|overlay\s+card)\b",
    re.I,
)

# Positive vs negative semantic cues for compare_cards polarity
_POSITIVE_COMPARE_WORDS = {
    "rich", "wealth", "wealthy", "invest", "investing", "investor", "asset", "assets",
    "sip", "compound", "compounding", "save", "saving", "savings", "discipline", "disciplined",
    "smart", "winner", "freedom", "ownership", "growth", "gain", "gains", "profit", "patient",
    "patience", "long-term", "after", "calm", "strategy", "index", "equity", "yield",
    "अमीर", "निवेश", "सही", "फायदा", "मुनाफा", "बाद", "दौलत",
}
_NEGATIVE_COMPARE_WORDS = {
    "poor", "broke", "debt", "emi", "trap", "traps", "liability", "liabilities", "spend",
    "spending", "loss", "losses", "fee", "fees", "tax", "taxes", "dumb", "loser", "panic",
    "impulse", "fear", "greed", "inflation", "rent", "burn", "risk", "risky", "before",
    "crash", "mistake", "drain", "illusion", "speculation", "gamble", "ego", "creep",
    "गरीब", "कर्ज", "कर्ज़", "गलत", "नुकसान", "पहले", "जाल", "खर्च", "महंगाई",
}

# Canonical slot tables (guaranteed valid in BOTH 16:9 and 9:16)
_LAYOUT_SLOTS: Dict[str, Set[str]] = {
    "finance_split": {"tag", "title", "left", "right", "back"},
    "chart_focus": {"tag", "title", "stamp", "center", "back"},
    "compare_cards": {"tag", "title", "left", "right", "label"},
    "stat_grid": {"tag", "title", "a", "b", "c"},
    "duo": {"tag", "title", "left", "right", "label"},
    "trio": {"tag", "title", "a", "b", "c", "la", "lb", "lc"},
    "focus": {"tag", "center", "l1", "l2", "r1", "r2", "stamp"},
    "hero": {"tag", "title", "label", "stamp", "lower", "right"},
    "timeline": {"tag", "title", "band"},
    "map_story": {"tag", "title", "center", "r2", "back"},
    "quote": {"tag", "title", "label"},
    "clean": {"tag", "stamp"},
    "free": {"tag", "title", "center", "back"},
}

_TINY_SLOTS_FOR_VISUALS = {"tag", "label", "lower", "la", "lb", "lc"}
_VISUAL_WIDGET_TYPES = {
    "asset", "photo", "pie", "spline_chart", "bar_chart", "chart", "calc_card",
    "kpi_ring", "bento_card", "stat_card", "odometer", "psychology_meter",
    "balance_scale", "clock", "clocks", "tiles", "color_wipe", "state_swap",
    "speech_bubble", "thought_bubble", "kraft_tape", "highlight_sweep",
}
_TEXT_CLUTTER_TYPES = {
    "title", "keyword", "stamp", "callout", "lower_third", "quote",
    "editorial_numeral", "kraft_tape", "manifesto_stack",
}


# ---------------------------------------------------------------------------
# Helpers
# ---------------------------------------------------------------------------

def _normalize_style(style: str) -> str:
    key = str(style or "finance").strip().lower()
    if key in ("finance", "finance_editorial", "money", "investing", "fintech", "economics", "pov_finance"):
        return "finance"
    if key in ("vox", "vox_documentary", "paper", "collage", "box_paper"):
        return "vox"
    if key in ("documentary",):
        return "documentary"
    if key in ("box",):
        return "box"
    if key in ("stickman", "stickman_hybrid", "explainer", "stick_figure"):
        return "stickman"
    if key in ("noir", "crime", "suspense", "truecrime", "thriller"):
        return "noir"
    if key in ("doodle", "hand_drawn", "hand_drawn_doodle", "crayon", "sketchbook", "whiteboard"):
        return "doodle"
    if key in ("arcade", "retro", "8bit", "16bit", "pixel", "vhs", "crt", "synthwave", "retro_hybrid"):
        return "arcade"
    return "finance"


def _normalize_vox_mode(mode: Optional[str]) -> str:
    m = str(mode or "white").strip().lower()
    return m if m in ("white", "dark", "mix") else "white"


def _is_vox_family(style_key: str) -> bool:
    return style_key in ("vox", "documentary", "box")


def _get_style_profile(style: str, mode: str = "white") -> Dict[str, Any]:
    key = _normalize_style(style)
    prof = dict(_DEFAULT_STYLE_PROFILES.get(key, _DEFAULT_STYLE_PROFILES["finance"]))
    vox_mode = _normalize_vox_mode(mode)

    if _is_vox_family(key):
        prof["pack_key"] = f"vox_{vox_mode}"
        prof["vox_mode"] = vox_mode
        if vox_mode == "white":
            prof["bg"] = "vox_sky_white"
            prof["alt_surfaces"] = ["vox_sky_white", "archival_linen"]
        elif vox_mode == "dark":
            prof["bg"] = "vox_sky_dark"
            prof["alt_surfaces"] = ["vox_sky_dark"]
            prof["lighting"] = "sculpted obsidian dark-mode studio lighting with warm golden rim light (#D4AF37)"
            prof["palette"] = "obsidian #0E1117, midnight slate #1B2230, warm gold rim #D4AF37, ivory #F4ECD8, crimson #D64541"
        else:
            prof["bg"] = "vox_sky_white"
            prof["alt_surfaces"] = ["vox_sky_white", "vox_sky_dark", "archival_linen"]
            prof["lighting"] = "dual-contrast editorial cinema lighting uniting sunlit ivory (#F4ECD8) with obsidian shadow (#0E1117)"
            prof["palette"] = "sunlit paper #F4ECD8, obsidian #0E1117, atmospheric teal #2B6E7D, gold rim #D4AF37, crimson #C84038"

    pack_key = prof.get("pack_key", "finance_psychology")
    if _nb is not None and hasattr(_nb, "STYLE_PACKS") and pack_key in _nb.STYLE_PACKS:
        pack = _nb.STYLE_PACKS[pack_key]
        prof["style_lock"] = pack.get("style_lock", prof["medium"])
        prof["character_dna"] = pack.get("character_dna", "") if key == "stickman" else ""
        prof["palette_hex"] = dict(pack.get("palette_hex", prof.get("palette_hex", {})))
    else:
        prof.setdefault("style_lock", prof["medium"])
        if key == "stickman":
            prof.setdefault(
                "character_dna",
                "Simple round-head stick-figure character for a 2D cartoon explainer: big perfectly round head "
                "with light-beige skin, two small black dot eyes, simple curved line mouth, thin stick arms and "
                "legs with small round hands, clean dark ink outlines, flat colours with soft shading.",
            )
        else:
            prof["character_dna"] = ""
    return prof


def _clean_text_preserve_numbers(text: str) -> str:
    """Strip punctuation while preserving thousands commas and decimals inside numbers ($200,000, ₹5,00,000, 12.5%)."""
    cleaned = _PUNCT_KEEP_NUM_RE.sub(" ", str(text or ""))
    return re.sub(r"\s+", " ", cleaned).strip()


def _tokenize_preserve_numbers(text: str) -> List[str]:
    return [w for w in _clean_text_preserve_numbers(text).split() if w]


def _truncate_words(text: str, max_chars: int) -> str:
    """Truncate cleanly on a word boundary so labels/topics NEVER clip mid-word."""
    s = re.sub(r"\s+", " ", str(text or "")).strip()
    if len(s) <= max_chars:
        return s
    head = s[: max_chars + 1]
    if " " in head:
        clipped = head.rsplit(" ", 1)[0].rstrip(" ,;:-—–/|")
        if clipped:
            return clipped
    return s[:max_chars].rstrip(" ,;:-—–/|")


def _strip_ui_widget_terms(text: str) -> str:
    """Ensure NO UI widget descriptions ever leak into Nano Banana 3 bg_* image generation prompts."""
    out = _UI_WIDGET_LEAK_RE.sub("", str(text or ""))
    out = re.sub(r"\(\s*\)", "", out)
    out = re.sub(r"\s{2,}", " ", out).strip(" ,;-")
    return out


def _parse_float(raw: str) -> float:
    try:
        return float(str(raw).replace(",", "").strip())
    except Exception:
        return 0.0


def _detect_dominant_currency(lines: List[Dict[str, str]]) -> str:
    """Auto-detect dominant currency symbol from script ('$', '₹', '€', '£'; defaults to '$')."""
    blob = " ".join(str(ln.get("text") or "") for ln in lines)
    scores: Dict[str, int] = {"$": 0, "₹": 0, "€": 0, "£": 0}
    scores["$"] += 3 * len(re.findall(r"\$", blob))
    scores["$"] += len(re.findall(r"\b(?:usd|dollars?|bucks?|wall\s+street|s&p\s*500|401k|fed)\b", blob, re.I))
    scores["₹"] += 3 * len(re.findall(r"₹", blob))
    scores["₹"] += 2 * len(re.findall(r"\bRs\.?\s*\d", blob, re.I))
    scores["₹"] += len(re.findall(r"\b(?:inr|rupees?|lakhs?|crores?)\b|रुपये|रुपए|लाख|करोड़", blob, re.I))
    scores["€"] += 3 * len(re.findall(r"€", blob))
    scores["€"] += len(re.findall(r"\b(?:eur|euros?)\b", blob, re.I))
    scores["£"] += 3 * len(re.findall(r"£", blob))
    scores["£"] += len(re.findall(r"\b(?:gbp|pounds?|sterling)\b", blob, re.I))

    best = max(scores.keys(), key=lambda sym: scores[sym])
    return best if scores[best] > 0 else "$"


def _format_currency(amount: float, sym: str, signed: bool = False) -> str:
    neg = amount < 0
    val = int(round(abs(amount)))
    if sym == "₹" and val >= 1000:
        s = str(val)
        last3 = s[-3:]
        rest = s[:-3]
        groups: List[str] = []
        while len(rest) > 2:
            groups.insert(0, rest[-2:])
            rest = rest[:-2]
        if rest:
            groups.insert(0, rest)
        num_str = ",".join(groups + [last3])
    else:
        num_str = f"{val:,}"
    prefix = "-" if neg else ("+" if signed else "")
    return f"{prefix}{sym}{num_str}"


def _format_cue_token(tok: str, for_edit: bool = False) -> str:
    clean_tok = _clean_text_preserve_numbers(tok).strip()
    if not clean_tok:
        return "start"
    if for_edit and re.fullmatch(r"[₹$€£]?[\d,.]+%?", clean_tok):
        return f"w:{clean_tok}"
    return clean_tok


def _pick_cue_word(text: str, preferred_token: Optional[str] = None, for_edit: bool = False) -> str:
    """Pick a clean spoken word cue that exists verbatim in `text` while preserving $200,000 commas."""
    words = _tokenize_preserve_numbers(text)
    if preferred_token:
        clean_pref = _clean_text_preserve_numbers(preferred_token).strip()
        if clean_pref:
            pref_norm = _PUNCT_ALL_RE.sub("", clean_pref).lower()
            for w in words:
                w_norm = _PUNCT_ALL_RE.sub("", w).lower()
                if clean_pref.lower() == w.lower() or (pref_norm and pref_norm == w_norm):
                    return _format_cue_token(w, for_edit=for_edit)

    alpha_content = [
        w for w in words
        if w.lower() not in _STOP_WORDS and len(w) > 2 and any(ch.isalpha() for ch in w)
    ]
    content = [
        w for w in words
        if w.lower() not in _STOP_WORDS and (len(w) > 2 or any(ch.isdigit() for ch in w))
    ]
    pool = alpha_content or content or words
    # Pick from middle-early region so single-cue fallback never lands in the tail <0.8s before a cut
    chosen = pool[min(len(pool) - 1, max(0, len(pool) // 3))] if pool else "start"
    return _format_cue_token(chosen, for_edit=for_edit)


def _short_headline(text: str, max_words: int = 5, emphasize: bool = True) -> str:
    """Build a crisp, grammatically clean editorial title preserving thousands commas ($200,000)."""
    words = _tokenize_preserve_numbers(text)
    if not words:
        return "KEY INSIGHT"
    if len(words) <= max_words:
        pick = list(words)
    else:
        def _score(w: str) -> Tuple[int, int, int]:
            return (1 if any(c.isdigit() for c in w) else 0, 1 if w.lower() not in _STOP_WORDS else 0, len(w))
        best_i = max(range(len(words)), key=lambda i: _score(words[i]))
        start = max(0, min(best_i - max_words // 2, len(words) - max_words))
        pick = words[start:start + max_words]
    while len(pick) > 1 and pick[0].lower() in _STOP_WORDS:
        pick = pick[1:]
    while len(pick) > 1 and pick[-1].lower() in _STOP_WORDS:
        pick = pick[:-1]
    if emphasize and len(pick) >= 2:
        k = max(range(len(pick)), key=lambda i: (any(c.isdigit() for c in pick[i]), len(pick[i])))
        pick[k] = f"*{pick[k]}*"
    return " ".join(pick)


def _vox_minimal_anchor(text: str, entities: Dict[str, Any], max_words: int = 3) -> str:
    """Minimal 1-3 word anchor for Vox/Box (date, place signboard, or punchy 1-3 word phrase — NEVER paragraphs)."""
    places = entities.get("places") or []
    years = entities.get("years") or []
    if places and years:
        return _truncate_words(f"{places[0].upper()} {years[0]}", 22)
    if places:
        return _truncate_words(places[0].upper(), 20)
    if years:
        return str(years[0])
    if entities.get("currencies"):
        return _truncate_words(entities["currencies"][0]["raw"], 20)
    if entities.get("percentages"):
        return _truncate_words(entities["percentages"][0]["raw"], 16)
    return _short_headline(text, max_words=max_words, emphasize=False)


def _extract_entities(text: str) -> Dict[str, Any]:
    """Extract currencies, percentages, years, places, comparisons, time spans, and multipliers from one line."""
    currencies: List[Dict[str, Any]] = []
    seen_curr: Set[str] = set()
    for m in _CURRENCY_RE.finditer(text):
        raw = m.group(0).strip()
        if raw.lower() in seen_curr:
            continue
        seen_curr.add(raw.lower())
        sym = m.group("sym").strip()
        if sym.lower().startswith("rs"):
            sym = "₹"
        num = _parse_float(m.group("num"))
        unit = (m.group("unit") or "").strip()
        per = (m.group("per") or "").strip()
        currencies.append({"raw": raw, "symbol": sym, "value": num, "unit": unit, "per": per})

    for m in _HI_CURRENCY_RE.finditer(text):
        raw = m.group(0).strip()
        if any(raw.lower() in s for s in seen_curr):
            continue
        seen_curr.add(raw.lower())
        currencies.append({
            "raw": raw,
            "symbol": "₹",
            "value": _parse_float(m.group("num")),
            "unit": m.group("unit").strip(),
            "per": "",
        })

    percentages: List[Dict[str, Any]] = []
    for m in _PERCENT_RE.finditer(text):
        percentages.append({"raw": m.group(0).strip(), "value": _parse_float(m.group("num"))})

    years = [int(m.group("year")) for m in _YEAR_RE.finditer(text)]
    places = list(dict.fromkeys(m.group(1).strip() for m in _PLACE_RE.finditer(text)))

    time_spans: List[Dict[str, Any]] = []
    for m in _TIMESPAN_RE.finditer(text):
        time_spans.append({
            "raw": m.group(0).strip(),
            "amount": _parse_float(m.group("num")),
            "unit": m.group("unit").strip(),
        })

    multipliers: List[str] = []
    for m in _MULTIPLIER_RE.finditer(text):
        val = m.group("raw").strip()
        if val not in multipliers:
            multipliers.append(val)

    comparisons: List[Dict[str, str]] = []
    for m in _VS_RE.finditer(text):
        lf = m.group(1).strip(" ,.;:")
        rt = m.group(2).strip(" ,.;:")
        comparisons.append({"left": lf, "right": rt, "raw": f"{lf} vs {rt}"})
    if not comparisons:
        for pat, (lf, rt) in _COMPARE_PAIR_PATTERNS:
            if pat.search(text):
                comparisons.append({"left": lf, "right": rt, "raw": f"{lf} vs {rt}"})
                break

    return {
        "currencies": currencies,
        "percentages": percentages,
        "years": years,
        "places": places,
        "comparisons": comparisons,
        "time_spans": time_spans,
        "multipliers": multipliers,
    }


def _classify_compare_polarity(left_lbl: str, right_lbl: str, text: str) -> Dict[str, Any]:
    """Derive accurate positive / negative / neutral badges & colors for compare_cards (never hardcode left=bad!)."""
    def _polarity(lbl: str) -> int:
        toks = set(re.findall(r"[\u0900-\u097FA-Za-z-]+", lbl.lower()))
        pos = len(toks & _POSITIVE_COMPARE_WORDS)
        neg = len(toks & _NEGATIVE_COMPARE_WORDS)
        if pos > neg:
            return 1
        if neg > pos:
            return -1
        return 0

    pl = _polarity(left_lbl)
    pr = _polarity(right_lbl)
    low = text.lower()
    if pl == 0 and pr == 0:
        if any(k in low for k in ("trap", "mistake", "lose", "drain", "erode", "fail", "wrong")):
            pl, pr = -1, 1

    if pl > pr:
        return {
            "left_accent": "#22C55E", "left_delta": "+EDGE", "left_progress": 0.84, "left_sub": "Compounding discipline",
            "right_accent": "#EF4444", "right_delta": "-DRAG", "right_progress": 0.28, "right_sub": "Silent erosion",
        }
    if pr > pl:
        return {
            "left_accent": "#EF4444", "left_delta": "-DRAG", "left_progress": 0.28, "left_sub": "Silent erosion",
            "right_accent": "#22C55E", "right_delta": "+EDGE", "right_progress": 0.84, "right_sub": "Compounding discipline",
        }
    return {
        "left_accent": "#D4AF37", "left_delta": "PATH A", "left_progress": 0.62, "left_sub": "First trade-off",
        "right_accent": "#3B82F6", "right_delta": "PATH B", "right_progress": 0.68, "right_sub": "Second trade-off",
    }


def _derive_calc_card_labels(text: str, ent: Dict[str, Any], dom_curr: str) -> Dict[str, Any]:
    """Derive context-accurate calc_card title, row labels, and formatted values (NEVER hardcode 'EMI / Tax / Fees')."""
    low = text.lower()
    if any(k in low for k in ("inflation", "purchasing power", "erode", "महंगाई")):
        title, r1_lbl, r2_lbl, tot_lbl = "Purchasing Power", "Nominal Value", "Inflation Erosion", "Real Retained"
    elif any(k in low for k in ("tax", "irs", "withheld", "capital gains", "टैक्स")):
        title, r1_lbl, r2_lbl, tot_lbl = "Tax Drag Breakdown", "Gross Earnings", "Tax Outflow", "Net Retained"
    elif any(k in low for k in ("fee", "fees", "expense ratio", "commission", "broker")):
        title, r1_lbl, r2_lbl, tot_lbl = "Hidden Fee Impact", "Gross Return", "Advisory & Fees", "Net Return"
    elif any(k in low for k in ("emi", "किस्त", "ईएमआई")):
        title, r1_lbl, r2_lbl, tot_lbl = "Monthly Cashflow", "Monthly Income", "EMI Outflow", "Net Retained"
    elif any(k in low for k in ("debt", "loan", "mortgage", "credit card", "कर्ज", "कर्ज़", "लोन")):
        title, r1_lbl, r2_lbl, tot_lbl = "Debt Pressure", "Gross Inflow", "Debt Service", "Free Cashflow"
    elif any(k in low for k in ("lifestyle", "spend", "spending", "impulse", "budget", "खर्च")):
        title, r1_lbl, r2_lbl, tot_lbl = "Spending Drift", "Income Base", "Lifestyle Outflow", "Net Saved"
    else:
        title, r1_lbl, r2_lbl, tot_lbl = "Capital Flow", "Gross Inflow", "Capital Outflow", "Net Retained"

    if len(ent["currencies"]) >= 2:
        c0, c1 = ent["currencies"][0], ent["currencies"][1]
        inflow_str = c0["raw"]
        out_raw = c1["raw"]
        outflow_str = out_raw if out_raw.startswith("-") else f"-{out_raw}"
        # Compute numeric net when units match
        if c0["unit"].lower() == c1["unit"].lower() and c0["value"] > 0:
            net_v = c0["value"] - c1["value"]
            u_sfx = f" {c0['unit']}" if c0["unit"] else ""
            tot_val = f"{_format_currency(net_v, c0['symbol'] or dom_curr)}{u_sfx}"
        else:
            tot_val = "Compounded Gap"
    elif len(ent["currencies"]) == 1:
        c0 = ent["currencies"][0]
        sym = c0["symbol"] or dom_curr
        u_sfx = f" {c0['unit']}" if c0["unit"] else ""
        inflow_str = c0["raw"]
        drag_pct = (ent["percentages"][0]["value"] / 100.0) if ent["percentages"] else 0.35
        drag_pct = max(0.05, min(0.90, drag_pct))
        out_v = c0["value"] * drag_pct
        net_v = c0["value"] - out_v
        outflow_str = f"-{_format_currency(out_v, sym)}{u_sfx}"
        tot_val = f"{_format_currency(net_v, sym)}{u_sfx}"
    else:
        inflow_str = _format_currency(100000, dom_curr)
        outflow_str = _format_currency(-38000, dom_curr)
        tot_val = _format_currency(62000, dom_curr)

    return {
        "title": title,
        "rows": [
            {"op": "+", "label": r1_lbl, "value": inflow_str, "color": "#22C55E"},
            {"op": "-", "label": r2_lbl, "value": outflow_str, "color": "#EF4444"},
        ],
        "total_label": tot_lbl,
        "total_val": tot_val,
    }


def _match_metaphor(
    text: str,
    entities: Dict[str, Any],
    act_index: int,
    line_idx: int,
    total_lines: int,
    prev_metaphor: Optional[str],
) -> Tuple[str, float, List[str]]:
    """Score every concept in METAPHOR_LIBRARY against line semantics + entities + 7-act role."""
    low = text.lower()
    scores: Dict[str, Tuple[float, List[str]]] = {}

    for key, spec in METAPHOR_LIBRARY.items():
        hits: List[str] = []
        pts = 0.0
        for kw in spec["keywords"]:
            kw_low = kw.lower()
            if len(kw_low) <= 3 and kw_low.isascii():
                if re.search(r"\b" + re.escape(kw_low) + r"\b", low):
                    hits.append(kw)
                    pts += 2.2
            elif kw_low in low:
                hits.append(kw)
                pts += 2.0 + (0.6 if " " in kw_low else 0.0)
        scores[key] = (pts, hits)

    # Entity-driven boosts
    if entities["comparisons"]:
        p, h = scores["comparison_choice"]
        scores["comparison_choice"] = (p + 5.5, h + [entities["comparisons"][0]["raw"]])
    if entities["percentages"]:
        p, h = scores["share_allocation"]
        scores["share_allocation"] = (p + 4.5, h + [entities["percentages"][0]["raw"]])
    if entities["time_spans"] and not entities["currencies"]:
        p, h = scores["time_habit"]
        scores["time_habit"] = (p + 4.0, h + [entities["time_spans"][0]["raw"]])
    if entities["years"] or entities["places"]:
        p, h = scores["origin_geography"]
        tag = str(entities["years"][0]) if entities["years"] else entities["places"][0]
        scores["origin_geography"] = (p + 3.8, h + [tag])
    if entities["multipliers"]:
        p, h = scores["compounding_growth"]
        scores["compounding_growth"] = (p + 3.8, h + [entities["multipliers"][0]])
    if entities["currencies"] and len(entities["currencies"]) >= 2:
        p, h = scores["cashflow_trap"]
        scores["cashflow_trap"] = (p + 2.8, h + [entities["currencies"][0]["raw"]])

    # 7-Act psychological priors
    if line_idx == total_lines - 1 or act_index == 6:
        p, h = scores["closing_manifesto"]
        scores["closing_manifesto"] = (p + 6.0, h + ["act_6_aftermath"])
    elif act_index == 4:
        p, h = scores["turning_point_paradox"]
        scores["turning_point_paradox"] = (p + 2.6, h + ["act_4_twist"])
    elif act_index == 0 and scores["turning_point_paradox"][0] == 0 and entities["currencies"]:
        p, h = scores["data_dossier"]
        scores["data_dossier"] = (p + 2.5, h + ["act_0_stat_hook"])

    # Variety damping so neighboring scenes do not repeat the same metaphor
    if prev_metaphor and prev_metaphor in scores:
        p, h = scores[prev_metaphor]
        scores[prev_metaphor] = (p * 0.68, h)

    best_key = max(scores.keys(), key=lambda k: scores[k][0])
    best_score, best_hits = scores[best_key]
    if best_score < 1.5:
        fallback = "closing_manifesto" if line_idx == total_lines - 1 else "data_dossier"
        return fallback, 1.0, ["narrative_default"]
    return best_key, round(best_score, 2), best_hits[:6]


def _assign_density_oscillation(scene_plans: List[Dict[str, Any]]) -> None:
    """Enforce Netflix/Vox macro density oscillation: alternate HIGH visual builds with LOW breathing holds."""
    n = len(scene_plans)
    sig_idx = min(n - 1, max(1, int(round(n * 0.65)))) if n >= 3 else 0
    high_streak = 0

    for i, sp in enumerate(scene_plans):
        act = sp["act"]
        is_sig = (i == sig_idx)
        sp["signature_hero_beat"] = is_sig

        if i == 0:
            density = "HIGH"
        elif is_sig:
            density = "HIGH"
        elif i == n - 1 or act == 6:
            density = "LOW"
        elif high_streak >= 2:
            density = "LOW"
        elif sp["metaphor"] in ("compounding_growth", "cashflow_trap", "comparison_choice", "turning_point_paradox"):
            density = "HIGH" if act in (0, 2, 4, 5) else "MEDIUM"
        elif sp["metaphor"] in ("share_allocation", "data_dossier") and i % 2 == 1:
            density = "LOW"
        elif i % 3 == 2 and sp["metaphor"] not in ("time_habit", "origin_geography"):
            density = "LOW"
        else:
            density = "MEDIUM"

        sp["density"] = density
        if density == "HIGH":
            high_streak += 1
        else:
            high_streak = 0


def _detect_character_presence(style: str, profile: Dict[str, Any]) -> bool:
    """Enable stickman characters STRICTLY for `stickman` style (ZERO cartoon bias in finance/vox/noir!)."""
    return _normalize_style(style) == "stickman" and bool(profile.get("use_character", True))


def _load_vo_timings(lines_src: Union[str, Path, Sequence[Any]]) -> Dict[str, Tuple[float, float]]:
    """Read real line start/end timestamps from VO.tsv or WORDS.tsv when available for exact pacing alignment."""
    timings: Dict[str, Tuple[float, float]] = {}
    cand_paths: List[Path] = []
    words_paths: List[Path] = []
    if isinstance(lines_src, (str, Path)):
        p = Path(lines_src)
        if p.is_file():
            cand_paths.append(p)
            sib_vo = p.parent / "VO.tsv"
            if sib_vo.is_file() and sib_vo != p:
                cand_paths.append(sib_vo)
            sib_w = p.parent / "WORDS.tsv"
            if sib_w.is_file():
                words_paths.append(sib_w)
    for cp in cand_paths:
        try:
            with cp.open(encoding="utf-8-sig", newline="") as fh:
                reader = csv.DictReader(fh, delimiter="\t")
                if not reader.fieldnames or "start" not in reader.fieldnames or "end" not in reader.fieldnames:
                    continue
                for row in reader:
                    lid = str(row.get("id") or "").strip()
                    if not lid:
                        continue
                    st = float(row["start"])
                    en = float(row["end"])
                    timings[lid] = (st, en)
                    if lid.isdigit():
                        timings.setdefault(f"{int(lid):02d}", (st, en))
                        timings.setdefault(str(int(lid)), (st, en))
            if timings:
                return timings
        except Exception:
            continue
    for wp in words_paths:
        try:
            agg: Dict[str, List[float]] = {}
            with wp.open(encoding="utf-8-sig", newline="") as fh:
                reader = csv.DictReader(fh, delimiter="\t")
                if not reader.fieldnames or "line" not in reader.fieldnames or "start" not in reader.fieldnames:
                    continue
                for row in reader:
                    lid = str(row.get("line") or "").strip()
                    if not lid:
                        continue
                    st = float(row["start"])
                    en = float(row.get("end", st + 0.25))
                    cur = agg.setdefault(lid, [st, en])
                    cur[0] = min(cur[0], st)
                    cur[1] = max(cur[1], en)
            for lid, (st, en) in agg.items():
                timings[lid] = (st, en)
                if lid.isdigit():
                    timings.setdefault(f"{int(lid):02d}", (st, en))
                    timings.setdefault(str(int(lid)), (st, en))
            if timings:
                return timings
        except Exception:
            continue
    return timings


def _select_scene_props(text: str, m_spec: Dict[str, Any], style_key: str) -> List[str]:
    """Pick 1-2 genre-authentic modular props (mature photoreal for finance/vox, 2D comic only for stickman)."""
    low = text.lower()
    chosen: List[str] = []

    if style_key == "finance":
        if re.search(r"\b(?:gold|bullion|compound|wealth|million|billion|return|invest|roi)\b|सोना|निवेश|दौलत", low):
            chosen.append("gold_bullion")
        if re.search(r"\b(?:time|year|decade|wait|patience|age|retire|clock|hour)\b|साल|समय|वक्त|दशक", low):
            chosen.append("brass_hourglass")
        if re.search(r"\b(?:trap|debt|expense|spend|impulse|bias|illusion|panic|fear|greed|mistake|maze)\b|जाल|कर्ज|खर्च|गलती", low):
            chosen.append("marble_labyrinth")
        if re.search(r"\b(?:strategy|power|rich|wealthy|rule|chess|winner|control|edge|mindset)\b|अमीर|नियम", low):
            chosen.append("chess_king")
        if re.search(r"\b(?:investor|human|people|you|your|brain|psychology|emotion|ego|crowd)\b|लोग|व्यक्ति|निवेशक", low):
            chosen.append("investor_silhouette")
        if re.search(r"\b(?:bank|vault|tax|fee|protect|reserve|inflation|crash|save|saving)\b|बैंक|टैक्स|महंगाई", low):
            chosen.append("ledger_vault")
        if re.search(r"\b(?:vs|versus|compare|choice|tradeoff|balance|risk|reward|buy|rent)\b|बनाम|तुलना|फर्क", low):
            chosen.append("silver_scales")
        if re.search(r"\b(?:wall\s+street|institution|house|real\s+estate|property|market|empire)\b|घर|बाज़ार", low):
            chosen.append("bank_marble")
        if re.search(r"\b(?:salary|paycheck|cash|income|dollar|money|bond|fund|bill)\b|सैलरी|पैसा|रुपये", low):
            chosen.append("currency_bundle")
        if re.search(r"\b(?:algorithm|how|cash\s*flow|flow|system|process|mechanism|step|formula)\b|कैसे|फॉर्मूला|तरीका|प्रवाह", low):
            chosen.append("flowchart_gears")
        if re.search(r"\b(?:tiffin|commute|lunch|worker|job|office|daily\s*grind)\b|टिफिन|नौकरी|ऑफिस", low):
            chosen.append("tiffin_dabba")
        if re.search(r"\b(?:history|origin|world|global|map|country|nation|19\d\d|20\d\d)\b|इतिहास|दुनिया", low):
            chosen.append("vintage_map")
        fallbacks = m_spec.get("finance_props") or ["gold_bullion", "currency_bundle"]
    elif _is_vox_family(style_key):
        if re.search(r"\b(?:map|world|global|route|country|border|city|journey|trade|origin)\b|नक्शा|दुनिया|शहर", low):
            chosen.append("vintage_map")
        if re.search(r"\b(?:time|decade|century|year|history|wait|era)\b|साल|सदी|इतिहास", low):
            chosen.append("brass_hourglass")
        if re.search(r"\b(?:bank|city|capital|empire|government|wall\s+street|tower|building)\b|बैंक|शहर", low):
            chosen.append("archival_building")
        if re.search(r"\b(?:report|law|treaty|study|data|ledger|record|tax|document)\b|रिपोर्ट|आंकड़े", low):
            chosen.append("antique_ledger")
        if re.search(r"\b(?:vs|compare|balance|debate|split|choice)\b|बनाम|तुलना", low):
            chosen.append("silver_scales")
        if re.search(r"\b(?:gold|money|currency|wealth|economy|price|market)\b|सोना|पैसा", low):
            chosen.append("gold_bullion")
        if re.search(r"\b(?:vault|secret|hidden|crisis|crash|reserve)\b|राज़|सच्चाई", low):
            chosen.append("ledger_vault")
        fallbacks = m_spec.get("vox_props") or ["archival_building", "antique_ledger"]
    else:
        if re.search(r"\bhouse\b|\bhome\b|\breal\s+estate\b|\brent\b|\bmortgage\b|घर|मकान|किराया", low):
            chosen.append("house_asset")
        if re.search(r"\bcredit\s+card\b|\bemi\b|\bdebt\b|\bloan\b|क्रेडिट|कर्ज|कर्ज़|ईएमआई", low):
            chosen.append("credit_card")
        if re.search(r"\btax\b|\bfee\b|\brule\b|\bdocument\b|\bledger\b|टैक्स|बिल", low):
            chosen.append("tax_document")
        if re.search(r"\bvault\b|\bbank\b|\breserve\b|बैंक|तिजोरी", low):
            chosen.append("vault_door")
        if re.search(r"\bsalary\b|\bwallet\b|\bspend\b|\bpaycheck\b|सैलरी|जेब|खर्च", low):
            chosen.append("wallet_cutout")
        if re.search(r"\bcoin\b|\bgold\b|\bcompound\b|\bsip\b|सोना|सिक्का|निवेश", low):
            chosen.append("gold_coin")
        fallbacks = m_spec.get("props") or ["gold_coin", "tax_document"]

    dedup: List[str] = []
    max_props = 3 if style_key == "finance" else 2
    for p in chosen + list(fallbacks):
        if p not in dedup:
            dedup.append(p)
        if len(dedup) >= max_props:
            break
    return dedup


# ---------------------------------------------------------------------------
# Two-Mode Finance Beat Classifier (Casual 2D Cartoon Explain vs Deep 2D Story)
# ---------------------------------------------------------------------------

_FINANCE_STORY_RE = re.compile(
    r"\b(?:story|rahul|aman|boy|man|woman|worker|employee|family|mother|mom|father|dad|sister|brother|"
    r"wedding|marriage|medical|hospital|bills|metro|train|commute|bus|home|door|night|late|overtime|"
    r"tired|exhausted|stressed|worried|boss|manager|cabin|desk|laptop|tiffin|dream|struggle|quit|fired|"
    r"salary\s+day|paycheck\s+to\s+paycheck)\b|"
    r"कहानी|लड़का|आदमी|परिवार|माँ|मां|पापा|पिता|बहन|शादी|अस्पताल|इलाज|मेट्रो|ट्रेन|घर|दरवाजा|रात|देर|"
    r"थकान|थका|तनाव|परेशान|बॉस|ऑफिस|टिफिन|नौकरी|सपना|मेहनत|मजबूरी",
    re.I,
)
_FINANCE_EXPLAIN_RE = re.compile(
    r"\b(?:what\s+is|how\s+(?:does|it|money|cash\s*flow|compound)|algorithm|formula|cash\s*flow|mechanism|"
    r"step\s+by\s+step|rule|ratio|percent|inflation|compound|compounding|sip|math|calculate|versus|vs\.?|"
    r"chart|graph|diagram|example|works)\b|"
    r"क्या\s+है|कैसे|फॉर्मूला|गणित|नियम|उदाहरण|समझ|चक्रवृद्धि|प्रवाह|महंगाई|बनाम|हिसाब|प्रतिशत|%",
    re.I,
)


def _normalize_visual_mode(visual_mode: str) -> str:
    """Normalize user-requested visual mode (ZERO hardcoding — user's exact request ALWAYS wins):
    - `auto` / `mixed`: Story-First (~65-75% high-detail 2D cartoon story + ~25-35% surgical mixed data bursts)
    - `story_only` / `cartoon_only`: 100% high-detail 2D cartoon narrative animation across the whole video
    - `explain_only` / `data_only`: 100% mixed Nano Banana cartoon assets + bold 3D motion graphics
    """
    m = (visual_mode or "auto").strip().lower().replace("-", "_").replace(" ", "_")
    if m in ("story", "story_only", "cartoon", "cartoon_only", "full_cartoon", "full_story", "animation_only"):
        return "story_only"
    if m in ("explain", "explain_only", "data", "data_only", "charts_only", "mg_only"):
        return "explain_only"
    return "auto"


def _classify_finance_beat_mode(text: str, entities: Dict[str, Any], visual_mode: str = "auto") -> str:
    """Zero-hardcoding finance beat router:
    1. If the user requested `story_only` / `cartoon_only` -> 100% `story` across the entire video.
    2. If the user requested `explain_only` / `data_only` -> 100% `explain` across the entire video.
    3. Otherwise (`auto`): Story-First default spine (~65-75% `story`), firing surgical mixed data/chart
       animations (`explain`) ONLY when the beat genuinely needs math, hard numbers, compounding, or comparison.
    """
    vm = _normalize_visual_mode(visual_mode)
    if vm == "story_only":
        return "story"
    if vm == "explain_only":
        return "explain"
    s_hits = len(_FINANCE_STORY_RE.findall(text or ""))
    e_hits = len(_FINANCE_EXPLAIN_RE.findall(text or ""))
    quant_count = (
        len(entities.get("currencies") or [])
        + len(entities.get("percentages") or [])
        + len(entities.get("multipliers") or [])
    )
    has_quant = quant_count > 0
    # Multi-number math/cashflow arithmetic (>=2 quant entities) genuinely needs a data animation
    if quant_count >= 2:
        return "explain"
    # Explicit human story beat with no heavy multi-number math stays in story mode
    if s_hits >= 1 and (not has_quant or s_hits >= e_hits):
        return "story"
    # Fire crazy data/chart animation ONLY when genuinely needed (quant data OR explicit math/chart/formula)
    if has_quant or e_hits >= 1:
        return "explain"
    # Default: human 2D cartoon storytelling (never spam charts on narrative/setup lines!)
    return "story"


def _balance_finance_story_ratio(scene_plans: List[Dict[str, Any]], visual_mode: str = "auto") -> None:
    """Anti-chart-spam guard (active ONLY in `auto` mode; never overrides explicit user `story_only`/`explain_only`)."""
    if _normalize_visual_mode(visual_mode) != "auto":
        return
    streak = 0
    for idx, sc in enumerate(scene_plans):
        if sc.get("finance_mode") == "explain":
            ent = sc.get("entities") or {}
            quant_n = (
                len(ent.get("currencies") or [])
                + len(ent.get("percentages") or [])
                + len(ent.get("multipliers") or [])
            )
            streak += 1
            if streak >= 3 and quant_n < 2:
                sc["finance_mode"] = "story"
                sc["story_archetype"] = _pick_story_plate_archetype(sc.get("text", ""), idx)
                sc["recommended_layout"] = "clean"
                sc["recommended_items"] = []
                streak = 0
        else:
            streak = 0


def _pick_story_plate_archetype(text: str, idx: int) -> str:
    """Select an adaptive cinematography framing archetype (camera grammar only — NEVER hardcodes character/persona)."""
    low = (text or "").lower()
    if re.search(r"\b(?:boss|manager|investor|client|banker|confront|meeting|negotiate|interview|pitch|raise|fired)\b|बॉस|मीटिंग|मैनेजर", low):
        if re.search(r"\b(?:outside|glass|door|wait|nervous|hesitat|threshold)\b|बाहर|दरवाजा|घबरा", low):
            return "story_threshold_pause"
        return "story_confrontation_ots"
    if re.search(r"\b(?:family|parents|kids|children|sister|marriage|wedding|medical|hospital|emi|loan|bill|photo|responsib|rent|mortgage)\b|परिवार|बहन|शादी|अस्पताल|ईएमआई|लोन|किस्त", low):
        return "story_rack_focus_stakes"
    if re.search(r"\b(?:metro|train|bus|subway|commute|crowd|traffic|station|street|market|city)\b|मेट्रो|ट्रेन|भीड़|सफर|बाज़ार", low):
        return "story_crowd_isolation"
    if re.search(r"\b(?:home|house|apartment|porch|doorstep|return|bedroom|kitchen|night|evening)\b|घर|लौट|रात", low):
        return "story_emotional_threshold"
    if re.search(r"\b(?:desk|laptop|computer|office|work|overtime|study|shop|store|cafe|notebook|plan)\b|डेस्क|लैपटॉप|ऑफिस|काम|दुकान", low):
        return "story_workspace_focus"
    return "story_dynamic_narrative"


def _build_dynamic_story_plate(sc: Dict[str, Any], topic: str) -> Tuple[str, str, str, str]:
    """Zero-hardcoding high-detail 2D narrative scene generator:
    Derives subject, character action, setting, and lighting directly from the script line & topic,
    applying high-detail 2D webtoon/anime visual craft without forcing any preset character or location.
    """
    arch = sc.get("story_archetype") or "story_dynamic_narrative"
    raw_line = _strip_ui_widget_terms(str(sc.get("text") or sc.get("headline") or "").strip())
    ent = sc.get("entities") or {}
    place_hint = (ent.get("places") or [None])[0]
    topic_clean = _strip_ui_widget_terms(topic or "the financial narrative")

    framing_map = {
        "story_emotional_threshold": (
            f"High-detail feature-grade 2D cel-shaded narrative scene directly illustrating the moment: {raw_line}; "
            "cinematic doorway or quiet residential threshold framing with warm interior glow contrasting cool evening exterior, "
            "richly textured architectural surfaces, layered ambient props, natural clothing folds, and expressive grounded acting",
            place_hint or f"detailed atmospheric home or threshold setting for {topic_clean}",
            "cool twilight/night exterior contrasting warm golden interior rim-light",
            "protagonist framed at an emotional threshold with rich 2D layered depth",
        ),
        "story_crowd_isolation": (
            f"High-detail feature-grade 2D cel-shaded narrative scene directly illustrating the moment: {raw_line}; "
            "richly detailed transit or bustling public environment (metallic handrails, interior lights, reflections, textured floor, "
            "passing city depth) with surrounding background bystanders simplified to muted neutral-grey silhouettes (#64748B) "
            "so the richly detailed full-color central character commands immediate focus",
            place_hint or f"detailed crowded public or commute setting for {topic_clean}",
            "warm overhead ambient light with crisp directional rim contrast isolating the hero",
            "detailed full-color protagonist centered among muted neutral-grey crowd silhouettes",
        ),
        "story_workspace_focus": (
            f"High-detail feature-grade 2D cel-shaded narrative scene directly illustrating the moment: {raw_line}; "
            "richly detailed workspace or study environment (textured wood/surface grain, glowing laptop or ledger, warm desk lamp pool, "
            "notebooks, personal everyday objects, and layered panoramic window showing detailed day or night city skyline depth)",
            place_hint or f"high-detail personal workspace setting for {topic_clean}",
            "motivated window sky light balanced with warm desk-lamp key light and subtle rim highlights",
            "expressive character anchored inside a richly lived-in, detailed 2D environment",
        ),
        "story_rack_focus_stakes": (
            f"High-detail feature-grade 2D cel-shaded narrative POV scene with cinematic shallow-depth rack focus illustrating: {raw_line}; "
            "finely detailed foreground financial cue (bills, screen, ledger, or receipt resting on textured wood) paired with "
            "the human emotional stakes visible in the background depth plane, soft natural window light beam, rich surface micro-detail",
            place_hint or f"detailed intimate indoor setting linking financial stakes to human life ({topic_clean})",
            "natural directional indoor daylight separating sharp foreground detail from atmospheric background plane",
            "dual focal plane connecting tangible financial pressure to human stakes",
        ),
        "story_threshold_pause": (
            f"High-detail feature-grade 2D cel-shaded narrative scene directly illustrating the moment: {raw_line}; "
            "composed doorway or corridor pause framed through detailed architectural glass/wood lines, crisp surface reflections, "
            "layered background office or interior depth, nuanced body language and grounded emotional realism",
            place_hint or f"detailed architectural corridor or doorway setting for {topic_clean}",
            "crisp directional indoor daylight with subtle glass reflections and soft floor shadows",
            "hesitant or determined character framed cleanly inside architectural lines",
        ),
        "story_confrontation_ots": (
            f"High-detail feature-grade 2D cel-shaded over-the-shoulder narrative confrontation scene directly illustrating: {raw_line}; "
            "richly detailed interior with polished surface reflections, authentic environmental props matching the script's exact roles, "
            "expansive sunlit or dramatic window depth behind, crisp 2-3px ink linework and expressive non-comedy acting",
            place_hint or f"high-detail meeting or confrontation interior for {topic_clean}",
            "bright dramatic window backlight with rich specular reflections and crisp rim-light",
            "over-the-shoulder framing highlighting tension and decision across the room",
        ),
        "story_dynamic_narrative": (
            f"High-detail feature-grade 2D cel-shaded narrative cartoon scene directly illustrating the script beat: {raw_line}; "
            "100% tailored characters, wardrobe, props, and richly layered 2D painted background derived strictly from this exact beat "
            "(fine architectural textures, natural lighting, expressive grounded acting, atmospheric depth — NEVER sparse flat empty walls)",
            place_hint or f"high-detail script-authentic 2D environment for {topic_clean}",
            "motivated cinematic 2D lighting matching the emotional tone and time of day of the beat",
            "expressive central subject framed in a richly detailed 2D painted world",
        ),
    }
    return framing_map.get(arch, framing_map["story_dynamic_narrative"])


# ---------------------------------------------------------------------------
# Phase 1: Semantic Story Analyzer
# ---------------------------------------------------------------------------

def analyze_story(
    lines: Union[str, Path, Sequence[Any]],
    style: str = "finance",
    aspect: str = "16:9",
    topic: str = "",
    target_sec: Optional[float] = None,
    mode: str = "white",
    visual_mode: str = "auto",
) -> Dict[str, Any]:
    """Analyze every line of a script into structured entities, currency, metaphors, density arc, and assets."""
    norm_lines = script_audit._load_lines(lines)
    if not norm_lines:
        raise ValueError("No script lines found to analyze.")

    style_key = _normalize_style(style)
    vox_mode = _normalize_vox_mode(mode)
    profile = _get_style_profile(style_key, mode=vox_mode)
    vo_timings = _load_vo_timings(lines)
    dom_currency = _detect_dominant_currency(norm_lines)

    raw_text = "\n".join(ln["text"] for ln in norm_lines)
    det_lang, det_wpm = script_audit._detect_language(raw_text, "auto")
    total_wc = sum(len(script_audit._tokenize_words(ln["text"])) for ln in norm_lines)
    est_sec = max(15.0, (total_wc / float(det_wpm)) * 60.0)
    audit = script_audit.audit_script(norm_lines, target_sec=target_sec or est_sec, lang=det_lang, style=style_key)

    use_hero = _detect_character_presence(style_key, profile)
    dna_prompt = profile.get("character_dna", "") if use_hero else ""
    dna_hash = hashlib.sha1(f"{style_key}:{dna_prompt}".encode("utf-8")).hexdigest()[:10]

    scene_plans: List[Dict[str, Any]] = []
    prop_usage: Dict[str, List[str]] = {}
    poses_used: List[str] = []
    prev_metaphor: Optional[str] = None

    for idx, (ln, act_row) in enumerate(zip(norm_lines, audit["acts"])):
        lid = ln["id"]
        text = ln["text"]
        entities = _extract_entities(text)
        m_key, m_score, m_hits = _match_metaphor(
            text, entities, act_row["act"], idx, len(norm_lines), prev_metaphor
        )
        prev_metaphor = m_key
        m_spec = METAPHOR_LIBRARY[m_key]

        chosen_props = _select_scene_props(text, m_spec, style_key)
        for p_name in chosen_props:
            prop_usage.setdefault(p_name, []).append(lid)

        hero_pose = m_spec.get("hero_pose", "explain") if use_hero else None
        if hero_pose and hero_pose not in poses_used:
            poses_used.append(hero_pose)

        # Pick strongest spoken cue word (preserving $200,000 commas cleanly!)
        pref_tok: Optional[str] = None
        if entities["currencies"]:
            pref_tok = entities["currencies"][0]["raw"].split()[0]
        elif entities["percentages"]:
            pref_tok = entities["percentages"][0]["raw"].split()[0]
        elif entities["years"]:
            pref_tok = str(entities["years"][0])
        cue_word = _pick_cue_word(text, preferred_token=pref_tok, for_edit=False)
        edit_cue = _pick_cue_word(text, preferred_token=pref_tok, for_edit=True)

        t_start, t_end = vo_timings.get(lid, (act_row["est_start_s"], act_row["est_end_s"]))
        headline = (
            _vox_minimal_anchor(text, entities, max_words=3)
            if _is_vox_family(style_key)
            else _short_headline(text, max_words=5)
        )
        fin_mode = _classify_finance_beat_mode(text, entities, visual_mode=visual_mode) if style_key == "finance" else "explain"
        story_arch = _pick_story_plate_archetype(text, idx) if (style_key == "finance" and fin_mode == "story") else None

        scene_plans.append({
            "index": idx,
            "line": lid,
            "text": text,
            "headline": headline,
            "minimal_anchor": _vox_minimal_anchor(text, entities, max_words=3),
            "cue": cue_word,
            "edit_cue": edit_cue,
            "act": act_row["act"],
            "act_name": act_row["act_name"],
            "energy": act_row["energy"],
            "est_start_s": round(float(t_start), 3),
            "est_end_s": round(float(t_end), 3),
            "entities": entities,
            "metaphor": m_key,
            "metaphor_label": m_spec["label"],
            "metaphor_score": m_score,
            "metaphor_triggers": m_hits,
            "visual_concept": m_spec["visual_metaphor"],
            "recommended_layout": "clean" if fin_mode == "story" else m_spec["layout"],
            "recommended_items": [] if fin_mode == "story" else list(m_spec["primary_items"]),
            "recommended_transition": m_spec["transition"],
            "sfx": m_spec["sfx"],
            "props": chosen_props,
            "hero_pose": hero_pose,
            "finance_mode": fin_mode,
            "story_archetype": story_arch,
        })

    if style_key == "finance":
        _balance_finance_story_ratio(scene_plans, visual_mode=visual_mode)
    _assign_density_oscillation(scene_plans)

    # Include idle master pose ONLY if cartoon character mode is enabled (strictly stickman style!)
    if use_hero and "idle" not in poses_used:
        poses_used.insert(0, "idle")
    elif use_hero and poses_used[0] != "idle":
        poses_used.remove("idle")
        poses_used.insert(0, "idle")

    total_prop_references = sum(len(v) for v in prop_usage.values())
    unique_props = len(prop_usage)
    reusable_registry = {
        "hero": {
            "enabled": use_hero,
            "id": "CHAR_HERO" if use_hero else None,
            "master_asset": "char_hero_idle" if use_hero else None,
            "dna_fingerprint": f"NB3-HERO-{dna_hash.upper()}" if use_hero else None,
            "dna_prompt": dna_prompt,
            "palette_hex": profile["palette_hex"],
            "poses_used": [f"char_hero_{p}" for p in poses_used] if use_hero else [],
            "pose_keys": list(poses_used) if use_hero else [],
        },
        "props": {
            pname: {
                "asset_name": f"prop_{pname}",
                "used_in_lines": lines_list,
                "reuse_count": len(lines_list),
                "reusable": len(lines_list) > 1,
            }
            for pname, lines_list in sorted(prop_usage.items())
        },
        "reuse_stats": {
            "unique_props_generated": unique_props,
            "total_prop_placements": total_prop_references,
            "generations_saved_by_reuse": max(0, total_prop_references - unique_props),
        },
    }

    clean_topic = _truncate_words(topic, 64) if topic else _truncate_words(norm_lines[0]["text"], 64)
    out: Dict[str, Any] = {
        "version": "4.1",
        "topic": clean_topic or "Untitled",
        "style": style_key,
        "aspect": aspect,
        "currency": dom_currency,
        "language": audit["lang"],
        "wpm": audit["wpm"],
        "est_duration_s": audit["est_duration_s"],
        "script_audit": {
            "score": audit["score"],
            "grade": audit["grade"],
            "passed": audit["passed"],
            "hook_formula": audit["hook_formula"],
            "beat_gap": audit["beat_gap"],
            "issues": audit["issues"],
            "strengths": audit["strengths"],
        },
        "asset_registry": reusable_registry,
        "density_arc": [
            {"line": s["line"], "act": s["act_name"], "density": s["density"], "signature": s["signature_hero_beat"]}
            for s in scene_plans
        ],
        "scenes": scene_plans,
    }
    if _is_vox_family(style_key):
        out["vox_mode"] = vox_mode
    return out


# ---------------------------------------------------------------------------
# Phase 2: Asset Blueprint Compiler (SHOTS.json)
# ---------------------------------------------------------------------------

def _prop_catalog_for(style_key: str) -> Dict[str, Dict[str, str]]:
    if style_key == "finance":
        return FINANCE_PSYCHOLOGY_PROPS
    if _is_vox_family(style_key):
        return VOX_EDITORIAL_PROPS
    return MODULAR_PROPS


def _build_plate_descriptions(style_key: str, vox_mode: str) -> Dict[str, Tuple[str, str, str, str]]:
    """Physical, strictly non-UI photographic/environmental scene plate descriptions per metaphor."""
    if style_key == "finance":
        return {
            # High-Detail 2D Narrative Cartoon Story Plates (feature-grade webtoon/anime 2D detail, trained on 9-frame grammar)
            "story_home_night": (
                "High-detail feature-grade 2D cel-shaded narrative scene: back view of young Indian office worker standing outside his modest home doorway at night, holding a detailed brushed 3-tier stainless-steel tiffin dabba with latches in left hand and stitched brown leather cross-body satchel on right shoulder; richly textured dark brick house facade, weathered concrete porch paving stones, potted leafy porch plants, wooden house door with frosted glass panes glowing warm amber from inside, dark silhouette tree branches against a starlit midnight-indigo sky, subtle warm doorway rim-light catching his hair and shirt folds",
                "detailed quiet residential porch entrance at night",
                "cool deep midnight-indigo night exterior (#0F1E2E) contrasting rich warm amber interior doorway glow (#D97706) with crisp edge rim-light on hero",
                "solitary richly detailed protagonist centered in warm doorway path",
            ),
            "story_commute_metro": (
                "High-detail feature-grade 2D cel-shaded narrative scene: exhausted office worker standing inside a crowded commuter metro carriage gripping a brushed metal overhead strap handle, carrying stitched brown leather satchel and 3-tier stainless tiffin dabba; finely detailed metro interior with ceiling fluorescent light panels, stainless grab poles, scuffed ribbed floor, overhead route map panel, and blurred night city lights streaking past dark train windows — while surrounding commuters remain clean muted flat neutral-grey silhouettes (#64748B) so the richly detailed full-color hero stands out dramatically",
                "richly detailed crowded evening commuter metro carriage",
                "warm amber overhead metro cabin lights reflecting off steel rails with dark floor contrast isolating the detailed protagonist",
                "weary detailed hero centered among muted grey commuter silhouettes",
            ),
            "story_desk_overtime": (
                "High-detail feature-grade 2D cel-shaded narrative scene: medium shot of stressed young office worker at a warm wood-grain corporate desk working late beside a brushed-aluminum silver laptop, open lined notebook, blue ballpoint pen, ceramic coffee mug, sticky notes, warm angled desk lamp, and tall stacked labeled ring-binders with crisp paper edges; wide panoramic glass office window behind revealing a richly layered night/dusk city skyline with glowing skyscraper windows, soft drifting clouds, and subtle glass reflections",
                "high-detail corporate office workstation during late-night overtime shift",
                "cool blue twilight/night city ambient light through panoramic window balanced with warm desk-lamp key light and soft laptop screen glow",
                "anxious detailed protagonist seated between silver laptop and towering binder stack",
            ),
            "story_rack_focus_stakes": (
                "High-detail feature-grade 2D cel-shaded narrative POV shot with cinematic shallow-depth rack focus: richly detailed foreground brushed-aluminum laptop bezel, crisp keyboard keys, glowing screen displaying a pinned yellow sticky note of household EMIs and medical bills resting on a warm wood-grain desk beside scattered paper receipts and a pen; in the background on a softly textured office wall hangs a detailed molded wooden frame holding a warm smiling family portrait caught in soft window daylight",
                "detailed office desk facing textured wall with framed family portrait",
                "clean soft natural indoor daylight with subtle dusty light beam separating sharp foreground laptop obligations from background framed family portrait",
                "dual focal plane linking detailed foreground EMI laptop and background framed family portrait",
            ),
            "story_glass_door": (
                "High-detail feature-grade 2D cel-shaded narrative scene: anxious office worker standing with clasped hands outside the tall brushed-aluminum glass frame of the manager cabin door, looking down nervously before entering; crisp vertical glass reflections, detailed brushed steel door handle and lock hardware, suspended tiled office ceiling with recessed lights, leather visitor chairs, potted indoor ficus plant, and bright floor-to-ceiling sunlit corporate skyline windows beyond",
                "high-detail glass-walled corporate office corridor",
                "crisp natural office daylight with layered glass reflections and soft directional floor shadows",
                "hesitant detailed protagonist framed squarely inside the tall glass doorway",
            ),
            "story_boss_cabin": (
                "High-detail feature-grade 2D cel-shaded narrative over-the-shoulder shot: facing a stern Sikh boss wearing an intricately folded deep crimson turban and tailored charcoal suit seated behind a richly polished mahogany desk with specular wood-grain reflections, crisp angled BOSS nameplate, stacked leather-bound project folders, and brass pen stand; tall floor-to-ceiling corporate curtain-wall windows behind revealing detailed sunlit city skyscrapers, glass towers, and soft painted clouds",
                "high-detail executive corner cabin overlooking bright city skyline",
                "bright crisp daylight streaming through tall skyscraper windows with polished desk reflections and warm directional rim-light",
                "detailed stern boss framed over the protagonist's shoulder across the glossy mahogany desk",
            ),
            # Casual 2D Cartoon Explainer Backdrops (ZERO photorealism)
            "compounding_growth": (
                "Clean 2D cel-shaded vector-ink editorial backdrop on midnight slate (#0F172A) with subtle geometric grid lines and ascending stepped emerald-and-gold cartoon blocks in the right third",
                "2D cartoon editorial finance studio stage",
                "clean flat cel-shaded spotlight gradient with zero photorealism",
                "ascending stepped 2D cartoon gold-and-emerald blocks in the right third",
            ),
            "cashflow_trap": (
                "Clean 2D cel-shaded cartoon isometric cashflow maze on midnight slate (#0F172A) with subtle grid lines and glowing crimson leak arrows",
                "2D cartoon editorial cashflow diagram stage",
                "crisp flat 2D studio contrast with zero photorealism",
                "isometric 2D cartoon cashflow maze center-right",
            ),
            "time_habit": (
                "Clean 2D cel-shaded vector-ink editorial illustration on warm cream paper (#F7F3EB) featuring a subtle minimalist calendar path and a cartoon brass hourglass on the right",
                "warm editorial cream 2D cartoon studio stage",
                "soft even editorial paper daylight with crisp ink outlines",
                "2D cartoon hourglass anchored cleanly in the right third",
            ),
            "comparison_choice": (
                "Clean 2D cel-shaded editorial split-path illustration on warm cream paper (#F7F3EB) dividing left into an emerald banknote upward staircase and right into a crimson flat treadmill",
                "2D cartoon editorial decision crossroads stage",
                "even warm cream editorial lighting with selective emerald and crimson accents",
                "clear central fork separating emerald growth path from crimson drain path",
            ),
            "share_allocation": (
                "Clean 2D cel-shaded vector-ink editorial backdrop on midnight slate (#0F172A) showing minimalist geometric allocation wedges in emerald (#22C55E), gold (#F5B700), and crimson (#EF4444)",
                "2D cartoon allocation studio stage",
                "clean flat studio lighting with crisp 3px ink edges",
                "contrasting geometric wedges anchored right of center",
            ),
            "origin_geography": (
                "Clean 2D cel-shaded editorial map illustration on warm cream paper (#F7F3EB) with dashed crimson route lines and cartoon bank landmarks",
                "2D cartoon cartographic explainer stage",
                "even warm editorial daylight with zero photorealism",
                "central 2D cartoon landmark and dashed route",
            ),
            "turning_point_paradox": (
                "Clean 2D cel-shaded editorial illustration of a heavy circular cartoon vault door cracked open with a sharp golden beam across dark slate (#0F172A)",
                "2D cartoon dark-slate revelation stage",
                "dramatic 2D cel-shaded golden rim beam across dark slate",
                "focused golden beam along the cartoon vault seam",
            ),
            "closing_manifesto": (
                "Clean 2D cel-shaded wide editorial horizon on warm cream paper (#F7F3EB) with an ascending emerald path toward a glowing golden summit",
                "2D cartoon calm editorial horizon",
                "calm warm 2D editorial daylight",
                "ascending path with generous open negative space",
            ),
            "data_dossier": (
                "Clean 2D cel-shaded vector-ink desk backdrop on midnight slate (#0F172A) with tidy cartoon ledger folder and subtle grid lines",
                "2D cartoon financial research stage",
                "clean flat 2D editorial studio lighting",
                "2D cartoon ledger anchored right of center",
            ),
        }

    # Vox / Documentary / Box / Stickman / Noir physical plate descriptions (zero UI widgets!)
    mode_lit = (
        "sculpted obsidian dark-mode studio lighting with warm golden rim highlights (#D4AF37)"
        if (_is_vox_family(style_key) and vox_mode == "dark")
        else "sunlit warm museum editorial daylight (#F4ECD8) with soft atmospheric teal-gold sky depth"
    )
    return {
        "compounding_growth": (
            "Tactile editorial tabletop diorama of ascending weathered stone terraces and a brushed brass weight scale against a clean sky backdrop",
            "museum paper-craft architectural stage",
            mode_lit,
            "ascending terraced stone forms in the right third",
        ),
        "cashflow_trap": (
            "Overhead editorial photography of an open stitched archival rag-paper ledger surrounded by empty brass coin trays and red archival ribbon",
            "tactile museum research table",
            mode_lit,
            "open cloth-bound ledger with crimson ribbon right of center",
        ),
        "time_habit": (
            "Quiet archival reading corridor with weathered wooden wall shelves and an antique brass clockwork pendulum in crisp focus",
            "historic editorial archive gallery",
            mode_lit,
            "brass clockwork dial anchored cleanly in the right third",
        ),
        "comparison_choice": (
            "Editorial miniature landscape model dividing left into a sunlit terraced coastal harbor and right into a clouded industrial bridge",
            "layered 3D paper-craft documentary diorama stage",
            mode_lit,
            "distinct central crossroads separating the two regions",
        ),
        "share_allocation": (
            "Overhead museum macro tabletop displaying cut geometric cotton-rag paper wedges and a crimson enamel divider marker",
            "tactile archival craft cutting table",
            mode_lit,
            "contrasting crimson-edged paper wedge set apart from the main stack",
        ),
        "origin_geography": (
            "Historic maritime trade harbor and classical stone exchange skyline set above authentic copperplate topographic terrain",
            "historic coastal trading capital and port",
            mode_lit,
            "central historic stone exchange facade in crisp focus",
        ),
        "turning_point_paradox": (
            "Dramatic archival limestone hall with a heavy riveted vault door ajar, casting a sharp diagonal beam of warm gold light",
            "neoclassical institutional vault chamber",
            mode_lit,
            "illuminated opening along the heavy steel door",
        ),
        "closing_manifesto": (
            "Calm wide editorial horizon over warm layered archival hills leading toward a weathered brass compass rose under open sky",
            "minimalist documentary diorama horizon",
            mode_lit,
            "open atmospheric horizon with generous clean negative space",
        ),
        "data_dossier": (
            "Tactile editorial archive desk with stacked linen folders, antique brass caliper, and pinned blank archival cards",
            "museum documentary research room",
            mode_lit,
            "central archival dossier anchor with clean negative space on the left",
        ),
    }


def _should_use_diorama(sc: Dict[str, Any], style_key: str) -> bool:
    if not _is_vox_family(style_key):
        return False
    ent = sc.get("entities") or {}
    if sc.get("metaphor") == "origin_geography":
        return True
    if ent.get("places"):
        return True
    if re.search(r"\b(?:journey|route|road|travel|moved|migrated|street|across|city|country|empire)\b", sc.get("text", ""), re.I):
        return True
    return False


def compile_shots(
    analysis: Dict[str, Any],
    style: str = "finance",
    aspect: str = "16:9",
    topic: str = "",
    mode: Optional[str] = None,
) -> Dict[str, Any]:
    """Compile STORY_ANALYSIS into a deduplicated, Nano Banana 3-ready SHOTS.json (zero UI leaks, zero cartoon finance)."""
    style_key = _normalize_style(style)
    vox_mode = _normalize_vox_mode(mode or analysis.get("vox_mode") or "white")
    profile = _get_style_profile(style_key, mode=vox_mode)
    registry = analysis["asset_registry"]
    hero_info = registry["hero"]
    prop_catalog = _prop_catalog_for(style_key)
    shots: List[Dict[str, Any]] = []
    seen_names: Set[str] = set()

    def _add_shot(shot: Dict[str, Any]) -> None:
        nm = shot["name"]
        if nm in seen_names:
            return
        seen_names.add(nm)
        shots.append(shot)

    # 1. Hero Character Poses (STRICTLY stickman style ONLY — never finance or vox!)
    if hero_info.get("enabled") and style_key == "stickman":
        first_line = analysis["scenes"][0]["line"]
        first_cue = analysis["scenes"][0]["cue"]
        for p_idx, pose_key in enumerate(hero_info["pose_keys"]):
            asset_name = f"char_hero_{pose_key}"
            match_sc = next((s for s in analysis["scenes"] if s.get("hero_pose") == pose_key), analysis["scenes"][0])
            pose_desc = HERO_POSE_PROMPTS.get(pose_key, HERO_POSE_PROMPTS["explain"])
            shot_doc: Dict[str, Any] = {
                "name": asset_name,
                "kind": "asset",
                "char_id": "CHAR_HERO",
                "dna_fingerprint": hero_info["dna_fingerprint"],
                "subject": f"Pose: {pose_desc}. {hero_info['dna_prompt']}",
                "pose": pose_desc,
                "material": "2D flat-matte editorial vector-ink illustration with crisp 4px dark charcoal outlines, zero magenta in clothing",
                "view": "full-body three-quarter view facing right, centered with generous margin",
                "condition": "pristine crisp vector edges",
                "archetype": f"character pose {pose_key}",
                "reusable": True,
                "line": match_sc["line"] if p_idx > 0 else first_line,
                "cue": match_sc["cue"] if p_idx > 0 else first_cue,
                "nano_banana": {
                    "model": "Nano Banana 3",
                    "thinking_level": "High" if pose_key == "idle" else "Medium",
                    "resolution": "2k" if pose_key == "idle" else "1k",
                    "aspect_ratio": "1:1",
                },
            }
            if pose_key != "idle":
                shot_doc["ref"] = "char_hero_idle"
            _add_shot(shot_doc)

    # 2. Deduplicated Reusable Modular Props
    for pname, pmeta in registry["props"].items():
        spec = prop_catalog.get(pname) or FINANCE_PSYCHOLOGY_PROPS.get(pname) or MODULAR_PROPS.get(pname)
        if not spec:
            continue
        first_lid = pmeta["used_in_lines"][0]
        match_sc = next((s for s in analysis["scenes"] if s["line"] == first_lid), analysis["scenes"][0])
        prop_shot: Dict[str, Any] = {
            "name": pmeta["asset_name"],
            "kind": "asset",
            "subject": spec["subject"],
            "material": spec["material"],
            "view": spec["view"],
            "condition": "sharp museum editorial studio finish",
            "archetype": spec["archetype"],
            "reusable": True,
            "used_in_lines": pmeta["used_in_lines"],
            "line": first_lid,
            "cue": match_sc["cue"],
            "nano_banana": {
                "model": "Nano Banana 3",
                "thinking_level": "Medium",
                "resolution": "1k",
                "aspect_ratio": "1:1",
            },
        }
        if _is_vox_family(style_key):
            prop_shot["vox_mode"] = vox_mode
        _add_shot(prop_shot)

    # 3. Optional 3D-Camera Vox Diorama Layers (at most 1 flagship diorama sequence per script)
    diorama_attached = False
    if _is_vox_family(style_key) and _nb is not None and hasattr(_nb, "build_diorama_layer_prompts"):
        for sc in analysis["scenes"]:
            if not _should_use_diorama(sc, style_key):
                continue
            places = sc.get("entities", {}).get("places") or []
            years = sc.get("entities", {}).get("years") or []
            stops = places[:2] if places else ([str(y) for y in years[:2]] if years else [sc["minimal_anchor"]])
            d_layers = _nb.build_diorama_layer_prompts(
                subject=_truncate_words(analysis.get("topic") or sc["minimal_anchor"], 48),
                stops=stops,
                mode=vox_mode,
                use_transparent_api=False,
            )
            layer_specs: List[Dict[str, Any]] = []
            lm_idx = 0
            sb_idx = 0
            for ly in d_layers:
                lr = ly["layer"]
                if lr == "sky":
                    layer_specs.append({"src": ly["name"], "z": 0.15, "x": 0.0, "y": 0.50, "anchor": "center"})
                elif lr == "mountains":
                    layer_specs.append({"src": ly["name"], "z": 0.35, "x": 0.0, "y": 0.75})
                elif lr.startswith("landmark_"):
                    lm_idx += 1
                    layer_specs.append({"src": ly["name"], "z": 0.66, "x": round(0.15 + 0.55 * (lm_idx - 1), 2), "y": 0.85, "ground_shadow": True})
                elif lr.startswith("signboard_"):
                    sb_idx += 1
                    layer_specs.append({"src": ly["name"], "z": 0.78, "x": round(0.32 + 0.55 * (sb_idx - 1), 2), "y": 0.87, "ground_shadow": True})
                elif lr == "hero_vehicle":
                    layer_specs.append({"src": ly["name"], "z": 1.00, "x": "track", "y": 0.88, "hero": True, "ground_shadow": True})
                elif lr == "wheel":
                    layer_specs.append({"src": ly["name"], "z": 1.02, "x": "track", "y": 0.90, "spin_dps": "auto_wheel"})
                else:
                    layer_specs.append({"src": ly["name"], "z": 1.32, "x": 0.72, "y": 0.96})
            sc["diorama_3d"] = {
                "enabled": True,
                "diorama": True,
                "mode": vox_mode,
                "stops": stops,
                "layers": layer_specs,
            }
            for ly in d_layers:
                ly_kind = "scene" if ly["kind"] == "bg" else "asset"
                ly_shot: Dict[str, Any] = {
                    "name": ly["name"],
                    "kind": ly_kind,
                    "subject": _strip_ui_widget_terms(ly["prompt"].split(".")[0]),
                    "material": "photorealistic 3D paper-craft diorama matte material",
                    "view": "orthographic diorama camera layer",
                    "archetype": f"diorama {ly['layer']}",
                    "diorama": True,
                    "vox_mode": vox_mode,
                    "aspect": ly["aspect"],
                    "line": sc["line"],
                    "cue": sc["cue"],
                    "nano_banana": {
                        "model": "Nano Banana 3",
                        "thinking_level": ly["thinking_level"],
                        "resolution": ly["image_resolution"],
                        "aspect_ratio": ly["aspect"],
                    },
                }
                if ly_kind == "scene":
                    ly_shot.update({
                        "location": f"3D Vox diorama horizon ({vox_mode} mode)",
                        "time": "night cinema lighting" if vox_mode == "dark" else "sunlit museum daylight",
                        "lighting": profile["lighting"],
                        "palette": profile["palette"],
                        "mood": "immersive, atmospheric, documentary",
                        "composition": "clean panoramic depth layer with open framing",
                        "focal": "smooth atmospheric horizon gradient",
                    })
                _add_shot(ly_shot)
            diorama_attached = True
            break
    _ = diorama_attached

    # 4. Dedicated Editorial & Story Scene Plates (2D Cartoon Explainers + 9-Frame Deep Story Scenes!)
    plate_map = _build_plate_descriptions(style_key, vox_mode)
    scene_plate_idx = 0
    for sc in analysis["scenes"]:
        is_story_beat = (style_key == "finance" and sc.get("finance_mode") == "story")
        needs_scene_plate = (
            is_story_beat
            or sc["index"] == 0
            or sc["signature_hero_beat"]
            or sc["metaphor"] in ("origin_geography", "turning_point_paradox")
            or sc["density"] == "LOW"
            or (sc["index"] % 3 == 0)
        )
        if not needs_scene_plate:
            continue

        size, shot_type, lens, angle, movement = _CAMERA_ROTATION[scene_plate_idx % len(_CAMERA_ROTATION)]
        scene_plate_idx += 1
        plate_key = sc.get("story_archetype") or sc["metaphor"]
        plate_name = f"bg_s{sc['line']}_{plate_key[:10]}"
        sc["scene_plate"] = plate_name

        if is_story_beat:
            subj, loc, lighting, focal = _build_dynamic_story_plate(sc, topic or analysis.get("topic", ""))
            clean_subj = _strip_ui_widget_terms(subj)
        else:
            subj, loc, lighting, focal = plate_map.get(plate_key, plate_map["data_dossier"])
            beat_detail = _strip_ui_widget_terms(sc["headline"].replace("*", ""))
            clean_subj = _strip_ui_widget_terms(f"{subj}; visual beat expressing {beat_detail}")
        scene_loc = f"{loc} — act {sc['act']} {sc['act_name'].lower()} chapter"
        neg_space = (
            "generous uncluttered negative space in the upper third for clean framing"
            if aspect == "9:16"
            else ("balanced cinematic story framing with clean focal separation" if is_story_beat
                  else "clean uncluttered negative space in the left 45 percent for editorial balance")
        )
        plate_shot: Dict[str, Any] = {
            "name": plate_name,
            "kind": "scene",
            "narrative_mode": "story" if is_story_beat else "explain",
            "story_scene": is_story_beat,
            "subject": clean_subj,
            "action": f"expressive 2D cartoon narrative acting for beat #{sc['line']}" if is_story_beat else f"clean 2D editorial explainer composition for beat #{sc['line']}",
            "location": scene_loc,
            "time": lighting if is_story_beat else ("2D cel-shaded dark slate lighting" if (style_key in ("noir", "finance") or (_is_vox_family(style_key) and vox_mode == "dark")) else "sunlit 2D editorial daylight"),
            "camera": {"shot": shot_type, "lens": lens, "angle": angle, "movement": "rack focus" if plate_key == "story_rack_focus_stakes" else movement},
            "lighting": lighting,
            "palette": profile["palette"],
            "mood": "grounded, relatable, emotionally resonant, zero goofy comedy" if style_key == "finance" else "authoritative, tactile, cinematic",
            "composition": f"rule of thirds anchor, {neg_space}",
            "focal": focal,
            "hook": f"2D cartoon storytelling contrast highlighting {sc['metaphor_label'].lower()}",
            "size": size,
            "archetype": shot_type,
            "line": sc["line"],
            "cue": sc["cue"],
            "density": sc["density"],
            "nano_banana": {
                "model": "Nano Banana 3",
                "thinking_level": "High" if (is_story_beat or sc["index"] == 0 or sc["signature_hero_beat"]) else "Medium",
                "resolution": "2k" if (is_story_beat or sc["index"] == 0 or sc["signature_hero_beat"]) else "1k",
                "aspect_ratio": aspect,
            },
        }
        if _is_vox_family(style_key):
            plate_shot["vox_mode"] = vox_mode
        _add_shot(plate_shot)

    clean_topic = _truncate_words(topic or analysis["topic"], 64)
    era_str = (
        "Contemporary Prestige Financial Documentary"
        if style_key == "finance"
        else "Archival Editorial Documentary & 3D Diorama"
    )
    # Auto-collect recurring scene locations into Phase-1 Location Master Plates (`LOC_01..`)
    loc_plates: Dict[str, Dict[str, Any]] = {}
    seen_loc_keys = set()
    for sh in shots:
        if sh.get("kind") != "scene":
            continue
        raw_loc = str(sh.get("location") or "").split("—")[0].strip()
        if not raw_loc or len(raw_loc) < 6:
            continue
        lk = re.sub(r"[^a-z0-9]+", "", raw_loc.lower())[:40]
        if lk in seen_loc_keys:
            continue
        seen_loc_keys.add(lk)
        lid = f"LOC_{len(loc_plates) + 1:02d}"
        loc_plates[lid] = {
            "name": raw_loc,
            "prompt": f"{raw_loc}, consistent establishing environment plate in {style_key} visual language",
            "aspect": aspect,
        }
        if len(loc_plates) >= 4:
            break

    world_doc: Dict[str, Any] = {
        "era": era_str,
        "location": clean_topic or "Editorial Documentary Studio",
        "palette_hex": profile["palette_hex"],
        "style_lock": profile["style_lock"],
        "characters": (
            {"CHAR_HERO": {"dna_fingerprint": hero_info["dna_fingerprint"], "description": hero_info["dna_prompt"]}}
            if (hero_info.get("enabled") and style_key in ("stickman", "finance", "doodle", "arcade"))
            else {}
        ),
        "locations": loc_plates,
    }
    if _is_vox_family(style_key):
        world_doc["vox_mode"] = vox_mode

    doc: Dict[str, Any] = {
        "style": style_key,
        "aspect": aspect,
        "topic": clean_topic,
        "generator": "story_director_v4_1",
        "world": world_doc,
        "reusable_assets": registry,
        "shots": shots,
    }
    if _is_vox_family(style_key):
        doc["vox_mode"] = vox_mode
    return doc


# ---------------------------------------------------------------------------
# Phase 3: Motion, Layout, Slot Safety, Pacing & Orphan-Pruning Compiler
# ---------------------------------------------------------------------------

def _pick_scene_surface(
    style_key: str,
    vox_mode: str,
    sc: Dict[str, Any],
    idx: int,
    plate: Optional[str],
    plate_used_as_item: bool,
) -> str:
    """Emit explicit V4.1 surfaces (NEVER ambiguous 'paper' for finance or vox!)."""
    if style_key == "noir":
        return plate if (plate and not plate_used_as_item) else "dark"

    if style_key == "finance":
        # Deep Story Mode: render full-bleed 2D narrative cartoon scene plate directly
        if sc.get("finance_mode") == "story" and plate and not plate_used_as_item:
            return plate
        # Alternate living 3D cinema stages (`cinema_3d_dark` & `cinema_3d_light`) — zero flat slide decks!
        if idx == 0 or sc.get("signature_hero_beat") or sc["metaphor"] in ("turning_point_paradox", "cashflow_trap", "compounding_growth"):
            return "cinema_3d_dark"
        if sc["metaphor"] in ("time_habit", "closing_manifesto", "origin_geography") or (idx % 3 == 2):
            return "cinema_3d_light"
        return "cinema_3d_dark" if idx % 2 == 0 else "cinema_3d_light"

    if _is_vox_family(style_key):
        if vox_mode == "dark":
            return "vox_sky_dark"
        if vox_mode == "mix":
            if sc["metaphor"] in ("turning_point_paradox", "cashflow_trap") or sc.get("signature_hero_beat") or idx % 3 == 1:
                return "vox_sky_dark"
            return "vox_sky_white" if idx % 2 == 0 else "archival_linen"
        # white mode
        if sc.get("diorama_3d") or idx == 0 or sc["metaphor"] in ("origin_geography", "compounding_growth", "turning_point_paradox"):
            return "vox_sky_white"
        return "archival_linen" if idx % 2 == 1 else "vox_sky_white"

    if style_key == "doodle":
        if sc["metaphor"] in ("turning_point_paradox", "cashflow_trap") or sc.get("signature_hero_beat"):
            return "chalk"
        if sc["metaphor"] in ("compounding_growth", "time_habit", "inflation_erosion", "data_dossier"):
            return "grid"
        # Use rich full-bleed AI-illustrated sketchbook scene plates on story beats (NEVER empty boring slides!)
        if plate and not plate_used_as_item and (idx % 2 == 0 or sc["metaphor"] in ("origin_geography", "general_narrative")):
            return plate
        if idx > 0 and idx % 4 == 3:
            return "kraft"
        return "notebook"

    if style_key == "arcade":
        return "crt_grid"

    # stickman
    return "editorial_cream" if idx % 2 == 0 else "archival_linen"


def _build_finance_scene_items(
    sc: Dict[str, Any],
    dom_curr: str,
) -> Tuple[str, List[Dict[str, Any]]]:
    """Two-Mode 2D Cartoon Finance choreography:
    - `story` beats: clean full-bleed 2D narrative cartoon scene (9-frame DNA, zero dashboard clutter).
    - `explain` beats: casual 2D cartoon explainer with abundant instant cartoon assets + animated data widgets.
    """
    metaphor = sc["metaphor"]
    density = sc["density"]
    ent = sc["entities"]
    headline = sc["headline"]
    # Bold accent + clean bold underline emphasis for finance titles (zero tiny AI kickers)
    if "*" in headline and "~" not in headline:
        headline = re.sub(r"\*([^*]+)\*", r"~*\1*~", headline, count=1)
    clean_hl = headline.replace("*", "").replace("~", "")
    props = [f"prop_{p}" for p in sc["props"]]
    primary_prop = props[0] if props else "prop_gold_bullion"
    secondary_prop = props[1] if len(props) > 1 else primary_prop
    plate = sc.get("scene_plate")
    items: List[Dict[str, Any]] = []
    tilt_l = {"yaw": -10, "pitch": 2.0, "sheen": True, "reflection": 0.22, "rim_glow": True}
    tilt_r = {"yaw": 10, "pitch": 2.0, "sheen": True, "reflection": 0.22, "rim_glow": True}

    if sc.get("finance_mode") == "story" and plate:
        # Clean full-bleed 2D narrative cartoon scene (zero bouncing stickers or noisy cards)
        return "clean", []

    if metaphor == "compounding_growth":
        layout = "finance_split"
        base_val = ent["currencies"][0]["value"] if ent["currencies"] else 10000.0
        unit_sym = ent["currencies"][0]["symbol"] if ent["currencies"] else dom_curr
        unit_suf = (" " + ent["currencies"][0]["unit"]) if (ent["currencies"] and ent["currencies"][0]["unit"]) else ""
        pts = [round(base_val * (1.28 ** k), 1) for k in range(6)]
        labels = ["Y1", "Y3", "Y5", "Y10", "Y15", "Y20"]
        if ent["time_spans"]:
            span_n = max(2, int(round(ent["time_spans"][0]["amount"])))
            unit_short = ent["time_spans"][0]["unit"][0].upper()
            labels = [f"{unit_short}{max(1, int(round(span_n * k / 5.0)))}" for k in range(6)]
        items.append({"type": "title", "slot": "title", "text": headline, "in": "laser_reveal"})
        items.append({
            "type": "odometer",
            "slot": "left",
            "from": int(round(base_val)),
            "to": int(round(pts[-1])),
            "prefix": unit_sym,
            "suffix": unit_suf,
            "label": "Compounded Value",
            "color": "#22C55E",
            "dur": 1.35,
            "tilt_3d": dict(tilt_l),
        })
        items.append({
            "type": "spline_chart",
            "slot": "right",
            "title": "Compounding Curve",
            "points": pts,
            "labels": labels,
            "prefix": unit_sym,
            "suffix": unit_suf,
            "color": "#22C55E",
            "fill_area": True,
            "animate": True,
            "tilt_3d": dict(tilt_r),
        })
        if primary_prop:
            layout = "stat_grid"
            items = [
                {"type": "title", "slot": "title", "text": headline, "in": "laser_reveal"},
                {
                    "type": "odometer",
                    "slot": "a",
                    "from": int(round(base_val)),
                    "to": int(round(pts[-1])),
                    "prefix": unit_sym,
                    "suffix": unit_suf,
                    "label": "Compounded Value",
                    "color": "#22C55E",
                    "dur": 1.35,
                    "tilt_3d": dict(tilt_l),
                },
                {
                    "type": "spline_chart",
                    "slot": "b",
                    "title": "Trajectory",
                    "points": pts,
                    "labels": labels,
                    "prefix": unit_sym,
                    "color": "#22C55E",
                    "fill_area": True,
                    "tilt_3d": dict(tilt_r),
                },
                {"type": "asset", "slot": "c", "name": primary_prop, "enter": "pop", "hover_float": True},
            ]
        return layout, items

    if metaphor == "cashflow_trap":
        layout = "finance_split"
        cc = _derive_calc_card_labels(sc["text"], ent, dom_curr)
        items.append({"type": "title", "slot": "title", "text": headline, "in": "laser_reveal"})
        items.append({
            "type": "calc_card",
            "slot": "left",
            "title": cc["title"],
            "rows": cc["rows"],
            "total_label": cc["total_label"],
            "total_val": cc["total_val"],
            "tilt_3d": dict(tilt_l),
        })
        items.append({"type": "asset", "slot": "right", "name": primary_prop, "enter": "pop", "hover_float": True})
        items.append({"type": "cross", "slot": "right", "color": "#EF4444"})
        return layout, items

    if metaphor == "time_habit":
        has_years = len(ent["years"]) >= 2
        if has_years:
            layout = "timeline"
            yrs = sorted(ent["years"])[:4]
            items.append({"type": "title", "slot": "title", "text": headline, "in": "laser_reveal"})
            items.append({
                "type": "timeline",
                "slot": "band",
                "points": [{"label": str(y), "text": f"Phase {i + 1}"} for i, y in enumerate(yrs)],
            })
            return layout, items
        if (
            (ent["time_spans"] and re.search(r"day|month|दिन|महीने", ent["time_spans"][0]["unit"], re.I))
            or re.search(r"\b(?:daily|every\s+day|every\s+month|calendar|habit|routine)\b|रोज़|रोज|आदत|महीने", sc["text"], re.I)
        ):
            layout = "finance_split"
            n_units = min(30, max(7, int(round(ent["time_spans"][0]["amount"])))) if ent["time_spans"] else 30
            span_lbl = _truncate_words(ent["time_spans"][0]["raw"] if ent["time_spans"] else "30 Days", 18)
            items.append({"type": "title", "slot": "title", "text": headline, "in": "laser_reveal"})
            items.append({
                "type": "clock",
                "slot": "left",
                "from": "09:00",
                "to": "21:00",
                "hours": 9,
                "minutes": 0,
                "label": span_lbl,
                "color": "#D4AF37",
            })
            items.append({
                "type": "tiles",
                "slot": "right",
                "count": n_units,
                "cols": 6 if n_units >= 18 else 5,
                "filled": n_units,
                "label": span_lbl,
                "color": "#D4AF37",
            })
            return layout, items
        layout = "duo"
        span_lbl = _truncate_words(ent["time_spans"][0]["raw"] if ent["time_spans"] else "10 Years", 18)
        items.append({"type": "title", "slot": "title", "text": headline, "in": "laser_reveal"})
        items.append({
            "type": "clock",
            "slot": "left",
            "from": "06:00",
            "to": "18:00",
            "hours": 12,
            "minutes": 0,
            "label": span_lbl,
            "color": "#D4AF37",
        })
        items.append({"type": "asset", "slot": "right", "name": primary_prop, "enter": "rise", "hover_float": True})
        return layout, items

    if metaphor == "comparison_choice":
        left_lbl = ent["comparisons"][0]["left"] if ent["comparisons"] else "Short-Term Impulse"
        right_lbl = ent["comparisons"][0]["right"] if ent["comparisons"] else "Long-Term Discipline"
        pol = _classify_compare_polarity(left_lbl, right_lbl, sc["text"])
        if sc["index"] % 2 == 1:
            # High-psychology architectural balance_scale visual
            layout = "chart_focus"
            items.append({"type": "title", "slot": "title", "text": headline, "in": "laser_reveal"})
            items.append({
                "type": "balance_scale",
                "slot": "center",
                "left_label": _truncate_words(left_lbl, 18),
                "right_label": _truncate_words(right_lbl, 18),
                "left_weight": round(pol["left_progress"] * 100.0, 1),
                "right_weight": round(pol["right_progress"] * 100.0, 1),
                "left_color": pol["left_accent"],
                "right_color": pol["right_accent"],
            })
            items.append({"type": "asset", "slot": "stamp", "name": primary_prop, "enter": "pop", "hover_float": True})
            return layout, items

        layout = "stat_grid"
        items.append({"type": "title", "slot": "title", "text": headline, "in": "laser_reveal"})
        items.append({
            "type": "bento_card",
            "slot": "a",
            "title": _truncate_words(left_lbl.upper(), 20),
            "value": ent["currencies"][0]["raw"] if ent["currencies"] else pol["left_delta"],
            "delta": pol["left_delta"],
            "progress": pol["left_progress"],
            "color": pol["left_accent"],
            "sub": pol["left_sub"],
            "tilt_3d": dict(tilt_l),
        })
        items.append({
            "type": "bento_card",
            "slot": "b",
            "title": _truncate_words(right_lbl.upper(), 20),
            "value": ent["currencies"][1]["raw"] if len(ent["currencies"]) >= 2 else pol["right_delta"],
            "delta": pol["right_delta"],
            "progress": pol["right_progress"],
            "color": pol["right_accent"],
            "sub": pol["right_sub"],
            "tilt_3d": dict(tilt_r),
        })
        items.append({"type": "asset", "slot": "c", "name": secondary_prop, "enter": "pop", "hover_float": True})
        return layout, items

    if metaphor == "share_allocation":
        pct_val = ent["percentages"][0]["value"] if ent["percentages"] else 75.0
        pct_raw = ent["percentages"][0]["raw"] if ent["percentages"] else "75%"
        ring_lbl = _truncate_words(clean_hl, 22)
        accent_c = "#EF4444" if pct_val >= 50 else "#22C55E"
        if density == "HIGH":
            # Spacious 3-column stat_grid: NEVER put `pie` inside tiny `tag`!
            layout = "stat_grid"
            rem = max(0.0, round(100.0 - min(100.0, pct_val), 1))
            items.append({"type": "title", "slot": "title", "text": headline, "in": "laser_reveal"})
            items.append({
                "type": "odometer",
                "slot": "a",
                "from": 0,
                "to": int(round(min(100.0, max(1.0, pct_val)))),
                "suffix": "%",
                "label": "Measured Share",
                "color": accent_c,
                "tilt_3d": dict(tilt_l),
            })
            items.append({
                "type": "pie",
                "slot": "b",
                "slices": [
                    {"label": "Core", "value": min(100.0, pct_val), "color": accent_c},
                    {"label": "Remainder", "value": rem, "color": "#D4AF37"},
                ],
            })
            # Always mix Nano Banana 3 cartoon cutout asset with animated data graphics!
            items.append({"type": "asset", "slot": "c", "name": primary_prop, "enter": "pop", "hover_float": True})
            return layout, items

        layout = "stat_grid"
        items.append({"type": "title", "slot": "title", "text": headline, "in": "laser_reveal"})
        items.append({
            "type": "odometer",
            "slot": "a",
            "from": 0,
            "to": int(round(min(100.0, max(1.0, pct_val)))),
            "suffix": "%",
            "label": _truncate_words(pct_raw + " Impact", 20),
            "color": accent_c,
            "tilt_3d": dict(tilt_l),
        })
        items.append({
            "type": "kpi_ring",
            "slot": "b",
            "label": ring_lbl,
            "value": min(100.0, max(1.0, pct_val)),
            "max": 100.0,
            "suffix": "%",
            "color": accent_c,
        })
        items.append({"type": "asset", "slot": "c", "name": primary_prop, "enter": "pop", "hover_float": True})
        return layout, items

    if metaphor == "origin_geography":
        layout = "map_story"
        items.append({"type": "title", "slot": "title", "text": headline, "in": "laser_reveal"})
        items.append({"type": "photo", "slot": "center", "src": primary_prop, "frame": "torn"})
        p_lbl = str(ent["years"][0]) if ent["years"] else (ent["places"][0] if ent["places"] else "Origin")
        items.append({"type": "pin", "slot": "center", "pos": [0.28, 0.44], "label": _truncate_words(p_lbl, 16), "color": "#EF4444"})
        items.append({"type": "pin", "slot": "center", "pos": [0.68, 0.36], "label": "Shift", "color": "#D4AF37"})
        items.append({"type": "rule", "from": [0.28, 0.44], "to": [0.68, 0.36], "dashed": True, "color": "#D4AF37"})
        if plate:
            items.append({"type": "photo", "slot": "r2", "src": plate, "frame": "card"})
        return layout, items

    if metaphor == "turning_point_paradox":
        layout = "stat_grid"
        items.append({"type": "title", "slot": "title", "text": headline, "in": "laser_reveal"})
        low = sc["text"].lower()
        bias_val = 82.0 if any(k in low for k in ("panic", "fear", "greed", "trap", "mistake", "loss", "crash")) else 68.0
        items.append({
            "type": "psychology_meter",
            "slot": "a",
            "title": "Behavioral Tension",
            "left_label": "Discipline",
            "right_label": "Impulse",
            "value": bias_val,
            "max": 100.0,
            "color": "#EF4444" if bias_val >= 70.0 else "#F5B700",
        })
        src_img = plate or primary_prop
        items.append({
            "type": "color_wipe",
            "slot": "b",
            "src": src_img,
            "direction": "left_to_right",
        })
        items.append({"type": "asset", "slot": "c", "name": primary_prop, "enter": "pop", "hover_float": True})
        return layout, items

    if metaphor == "closing_manifesto":
        layout = "hero"
        words = _tokenize_preserve_numbers(sc["text"])
        if len(words) >= 6:
            mid = min(5, len(words) // 2)
            stack_lines = [" ".join(words[:mid]), " ".join(words[mid:mid + 5])]
        else:
            stack_lines = [clean_hl, "THE QUIET EDGE"]
        items.append({
            "type": "manifesto_stack",
            "slot": "title",
            "lines": stack_lines,
            "underline": True,
            "accent_color": "#D4AF37",
        })
        items.append({"type": "asset", "slot": "right", "name": primary_prop, "enter": "rise", "hover_float": True})
        return layout, items

    # data_dossier / default: 3D tilted bar_chart + odometer + hovering prop
    layout = "finance_split"
    if ent["currencies"]:
        c0 = ent["currencies"][0]
        sym = c0["symbol"] or dom_curr
        v0 = max(1.0, c0["value"])
        u_sfx = f" {c0['unit']}" if c0["unit"] else ""
        items.append({"type": "title", "slot": "title", "text": headline, "in": "laser_reveal"})
        items.append({
            "type": "odometer",
            "slot": "left",
            "from": int(round(v0 * 0.25)),
            "to": int(round(v0)),
            "prefix": sym,
            "suffix": u_sfx,
            "label": _truncate_words(sc["act_name"], 20),
            "color": "#D4AF37",
            "tilt_3d": dict(tilt_l),
        })
        items.append({
            "type": "bar_chart",
            "slot": "right",
            "title": "Scale Comparison",
            "rows": [
                {"label": "Baseline", "value": round(v0 * 0.30, 1), "color": "#8B96A8"},
                {"label": "Median", "value": round(v0 * 0.62, 1), "color": "#3B82F6"},
                {"label": "Target", "value": round(v0, 1), "color": "#D4AF37"},
            ],
            "prefix": sym,
            "suffix": u_sfx,
            "tilt_3d": dict(tilt_r),
        })
        if density == "HIGH":
            layout = "stat_grid"
            items = [
                {"type": "title", "slot": "title", "text": headline, "in": "laser_reveal"},
                {
                    "type": "odometer",
                    "slot": "a",
                    "from": int(round(v0 * 0.25)),
                    "to": int(round(v0)),
                    "prefix": sym,
                    "suffix": u_sfx,
                    "label": _truncate_words(sc["act_name"], 20),
                    "color": "#D4AF37",
                    "tilt_3d": dict(tilt_l),
                },
                {
                    "type": "bar_chart",
                    "slot": "b",
                    "title": "Scale",
                    "rows": [
                        {"label": "Base", "value": round(v0 * 0.30, 1), "color": "#8B96A8"},
                        {"label": "Target", "value": round(v0, 1), "color": "#D4AF37"},
                    ],
                    "tilt_3d": dict(tilt_r),
                },
                {"type": "asset", "slot": "c", "name": primary_prop, "enter": "pop", "hover_float": True},
            ]
        return layout, items

    # Pure qualitative finance data beat -> 3D tilted bar_chart + hovering prop
    layout = "duo"
    items.append({"type": "title", "slot": "title", "text": headline, "in": "laser_reveal"})
    items.append({
        "type": "bar_chart",
        "slot": "left",
        "title": _truncate_words(sc["act_name"], 20),
        "rows": [
            {"label": "Emotion", "value": 34, "color": "#EF4444"},
            {"label": "Discipline", "value": 88, "color": "#22C55E"},
        ],
        "tilt_3d": dict(tilt_l),
    })
    items.append({"type": "asset", "slot": "right", "name": primary_prop, "enter": "pop", "hover_float": True})
    return layout, items


def _build_vox_scene_items(
    sc: Dict[str, Any],
    dom_curr: str,
) -> Tuple[str, List[Dict[str, Any]]]:
    """Minimal-typography Vox/Box editorial choreography (1-3 word anchors, dates, signboards, dioramas)."""
    metaphor = sc["metaphor"]
    ent = sc["entities"]
    anchor = sc["minimal_anchor"]  # Strictly 1-3 words (date / place signboard / punchy anchor)
    props = [f"prop_{p}" for p in sc["props"]]
    primary_prop = props[0] if props else "prop_archival_building"
    secondary_prop = props[1] if len(props) > 1 else None
    plate = sc.get("scene_plate")
    items: List[Dict[str, Any]] = []

    # 3D Diorama scene (minimal place/date signboard + diorama layer motion)
    if sc.get("diorama_3d"):
        layout = "map_story"
        items.append({"type": "title", "slot": "title", "text": anchor})
        items.append({"type": "photo", "slot": "center", "src": primary_prop, "frame": "torn"})
        p_lbl = str(ent["years"][0]) if ent["years"] else (ent["places"][0] if ent["places"] else anchor)
        items.append({"type": "pin", "slot": "center", "pos": [0.28, 0.46], "label": _truncate_words(p_lbl, 16), "color": "#C84038"})
        items.append({"type": "pin", "slot": "center", "pos": [0.70, 0.38], "label": "Route", "color": "#D4AF37"})
        items.append({"type": "rule", "from": [0.28, 0.46], "to": [0.70, 0.38], "dashed": True, "color": "#C84038"})
        if plate:
            items.append({"type": "photo", "slot": "r2", "src": plate, "frame": "torn"})
        return layout, items

    if metaphor == "origin_geography":
        layout = "map_story"
        items.append({"type": "title", "slot": "title", "text": anchor})
        items.append({"type": "photo", "slot": "center", "src": primary_prop, "frame": "torn"})
        p_lbl = str(ent["years"][0]) if ent["years"] else (ent["places"][0] if ent["places"] else "Origin")
        items.append({"type": "pin", "slot": "center", "pos": [0.30, 0.45], "label": _truncate_words(p_lbl, 16), "color": "#C84038"})
        items.append({"type": "pin", "slot": "center", "pos": [0.68, 0.36], "label": "Shift", "color": "#D4AF37"})
        items.append({"type": "rule", "from": [0.30, 0.45], "to": [0.68, 0.36], "dashed": True, "color": "#C84038"})
        if plate:
            items.append({"type": "photo", "slot": "r2", "src": plate, "frame": "torn"})
        return layout, items

    if metaphor == "turning_point_paradox":
        layout = "hero"
        items.append({"type": "title", "slot": "title", "text": anchor})
        items.append({
            "type": "color_wipe",
            "slot": "right",
            "src": plate or primary_prop,
            "direction": "left_to_right",
        })
        if secondary_prop and plate:
            items.append({"type": "asset", "slot": "stamp", "name": primary_prop, "enter": "pop"})
        return layout, items

    if metaphor == "share_allocation":
        layout = "finance_split"
        pct_val = ent["percentages"][0]["value"] if ent["percentages"] else 70.0
        pct_raw = ent["percentages"][0]["raw"] if ent["percentages"] else "70%"
        items.append({"type": "title", "slot": "title", "text": anchor})
        items.append({
            "type": "editorial_numeral",
            "slot": "left",
            "text": pct_raw,
            "color": "#C84038" if pct_val >= 50 else "#4F7D5B",
        })
        items.append({
            "type": "kpi_ring",
            "slot": "right",
            "label": _truncate_words(anchor, 22),
            "value": min(100.0, max(1.0, pct_val)),
            "max": 100.0,
            "suffix": "%",
            "color": "#C84038" if pct_val >= 50 else "#4F7D5B",
        })
        return layout, items

    if metaphor == "comparison_choice":
        layout = "duo"
        left_lbl = ent["comparisons"][0]["left"] if ent["comparisons"] else "Then"
        right_lbl = ent["comparisons"][0]["right"] if ent["comparisons"] else "Now"
        items.append({"type": "title", "slot": "title", "text": _truncate_words(f"{left_lbl} vs {right_lbl}", 24)})
        items.append({"type": "asset", "slot": "left", "name": primary_prop, "enter": "pop"})
        items.append({"type": "asset", "slot": "right", "name": secondary_prop or plate or primary_prop, "enter": "rise"})
        return layout, items

    if metaphor == "time_habit" and len(ent["years"]) >= 2:
        layout = "timeline"
        yrs = sorted(ent["years"])[:4]
        items.append({"type": "title", "slot": "title", "text": anchor})
        items.append({
            "type": "timeline",
            "slot": "band",
            "points": [{"label": str(y), "text": str(y)} for y in yrs],
        })
        return layout, items

    if metaphor == "compounding_growth":
        layout = "finance_split"
        base_val = ent["currencies"][0]["value"] if ent["currencies"] else 100.0
        unit_sym = ent["currencies"][0]["symbol"] if ent["currencies"] else dom_curr
        pts = [round(base_val * (1.25 ** k), 1) for k in range(5)]
        items.append({"type": "title", "slot": "title", "text": anchor})
        items.append({"type": "asset", "slot": "left", "name": primary_prop, "enter": "pop"})
        items.append({
            "type": "spline_chart",
            "slot": "right",
            "title": anchor,
            "points": pts,
            "labels": ["1", "2", "3", "4", "5"],
            "prefix": unit_sym,
            "color": "#C84038",
            "fill_area": True,
        })
        return layout, items

    if metaphor == "closing_manifesto":
        layout = "hero"
        # Minimal 2-3 word kraft_tape placed in spacious `title` slot (NEVER in tiny `tag`!)
        items.append({"type": "kraft_tape", "slot": "title", "text": anchor, "angle": -2.0})
        items.append({"type": "asset", "slot": "right", "name": primary_prop, "enter": "rise"})
        return layout, items

    # Clean visual focus with 1-3 word minimal anchor + photorealistic cutout / torn archival print
    layout = "focus" if plate else "hero"
    if layout == "focus":
        items.append({"type": "photo", "slot": "center", "src": plate, "frame": "torn"})
        items.append({"type": "keyword", "slot": "l1", "text": anchor})
        items.append({"type": "asset", "slot": "stamp", "name": primary_prop, "enter": "pop"})
    else:
        items.append({"type": "title", "slot": "title", "text": anchor})
        items.append({"type": "asset", "slot": "right", "name": primary_prop, "enter": "pop"})
    return layout, items


def _build_stickman_or_noir_items(
    sc: Dict[str, Any],
    profile: Dict[str, Any],
    hero_enabled: bool,
    style_key: str,
    dom_curr: str,
) -> Tuple[str, List[Dict[str, Any]]]:
    """Scene builder for stickman (with expressive stickman poses) and noir (with chiaroscuro full-bleed plates)."""
    metaphor = sc["metaphor"]
    ent = sc["entities"]
    headline = sc["headline"]
    # Bold accent + clean bold underline emphasis for finance titles (zero tiny AI kickers)
    if "*" in headline and "~" not in headline:
        headline = re.sub(r"\*([^*]+)\*", r"~*\1*~", headline, count=1)
    clean_hl = headline.replace("*", "").replace("~", "")
    props = [f"prop_{p}" for p in sc["props"]]
    primary_prop = props[0] if props else "prop_gold_coin"
    hero_asset = f"char_hero_{sc['hero_pose']}" if (hero_enabled and sc.get("hero_pose")) else None
    plate = sc.get("scene_plate")
    items: List[Dict[str, Any]] = []

    if metaphor == "turning_point_paradox" and hero_enabled:
        # Put speech/thought bubble in spacious `left` slot, state_swap in spacious `right` slot (NEVER tiny `label`!)
        layout = "duo"
        items.append({"type": "title", "slot": "title", "text": headline})
        bubble_type = "thought_bubble" if "?" in sc["text"] else "speech_bubble"
        items.append({
            "type": bubble_type,
            "slot": "left",
            "text": _truncate_words(clean_hl, 30),
            "tail": "bottom_right",
        })
        items.append({
            "type": "state_swap",
            "slot": "right",
            "from_asset": "char_hero_idle",
            "to_asset": "char_hero_shock",
            "effect": "snap_pop",
        })
        return layout, items

    if metaphor == "comparison_choice":
        layout = "compare_cards"
        left_lbl = ent["comparisons"][0]["left"] if ent["comparisons"] else "Path A"
        right_lbl = ent["comparisons"][0]["right"] if ent["comparisons"] else "Path B"
        pol = _classify_compare_polarity(left_lbl, right_lbl, sc["text"])
        items.append({"type": "title", "slot": "title", "text": headline})
        items.append({
            "type": "bento_card",
            "slot": "left",
            "title": _truncate_words(left_lbl.upper(), 20),
            "value": ent["currencies"][0]["raw"] if ent["currencies"] else pol["left_delta"],
            "delta": pol["left_delta"],
            "progress": pol["left_progress"],
            "color": pol["left_accent"],
            "sub": pol["left_sub"],
        })
        items.append({
            "type": "bento_card",
            "slot": "right",
            "title": _truncate_words(right_lbl.upper(), 20),
            "value": ent["currencies"][1]["raw"] if len(ent["currencies"]) >= 2 else pol["right_delta"],
            "delta": pol["right_delta"],
            "progress": pol["right_progress"],
            "color": pol["right_accent"],
            "sub": pol["right_sub"],
        })
        return layout, items

    if metaphor == "closing_manifesto":
        layout = "hero" if (hero_asset or primary_prop) else "quote"
        items.append({
            "type": "manifesto_stack",
            "slot": "title",
            "lines": [_truncate_words(clean_hl, 26), "THE REAL EDGE"],
            "underline": True,
            "accent_color": "#EF4444",
        })
        if hero_asset or primary_prop:
            items.append({"type": "asset", "slot": "right", "name": hero_asset or primary_prop, "enter": "rise"})
        return layout, items

    # General stickman / noir beat
    if style_key == "noir" and plate:
        layout = "hero"
        items.append({"type": "title", "slot": "title", "text": _short_headline(sc["text"], max_words=4)})
        items.append({"type": "color_wipe", "slot": "right", "src": plate, "direction": "left_to_right"})
        return layout, items

    layout = "duo" if (hero_asset and primary_prop) else "hero"
    items.append({"type": "title", "slot": "title", "text": _short_headline(sc["text"], max_words=4)})
    if layout == "duo":
        items.append({"type": "asset", "slot": "left", "name": primary_prop, "enter": "pop"})
        items.append({"type": "asset", "slot": "right", "name": hero_asset, "enter": "rise"})
    else:
        items.append({"type": "asset", "slot": "right", "name": hero_asset or primary_prop, "enter": "pop"})
    _ = (profile, dom_curr)
    return layout, items


def _build_doodle_scene_items(
    sc: Dict[str, Any],
    dom_curr: str,
) -> Tuple[str, List[Dict[str, Any]]]:
    """V4.3 Hand-Drawn Doodle choreography: organic `sketch_draw` crayon reveals, floating cutouts,
    hand-sketched arrows, red-pen circles, highlighter sweeps, tape callouts, and sketchbook widgets."""
    metaphor = sc["metaphor"]
    ent = sc["entities"]
    headline = _short_headline(sc["text"], max_words=5)
    primary_prop = (sc.get("props") or [None])[0]
    secondary_prop = (sc.get("props") or [None, None])[1] if len(sc.get("props") or []) > 1 else None
    plate = sc.get("scene_plate")
    hero_visual = primary_prop or plate

    items: List[Dict[str, Any]] = []
    if metaphor == "compounding_growth":
        layout = "duo"
        items.append({"type": "title", "slot": "title", "text": headline, "enter": "blur_reveal"})
        items.append({"type": "spline_chart", "slot": "left", "points": [12, 22, 38, 64, 94], "labels": ["1", "2", "3", "4", "5"]})
        if hero_visual:
            items.append({"type": "asset", "slot": "right", "name": hero_visual, "enter": "sketch_draw", "float": True})
        else:
            items.append({"type": "keyword", "slot": "right", "text": "KEY JUMP", "box": "doodle_circle", "enter": "fade"})
        return layout, items

    if metaphor in ("cashflow_trap", "inflation_erosion"):
        layout = "duo"
        items.append({"type": "title", "slot": "title", "text": headline, "enter": "blur_reveal"})
        items.append({"type": "balance_scale", "slot": "left", "left_label": "MYTH", "right_label": "REALITY", "tilt": 1.0})
        if hero_visual:
            items.append({"type": "asset", "slot": "right", "name": hero_visual, "enter": "sketch_draw", "float": True})
        else:
            items.append({"type": "keyword", "slot": "right", "text": "WATCH OUT", "box": "kraft_tape", "enter": "fade"})
        return layout, items

    if metaphor == "time_habit":
        layout = "duo"
        items.append({"type": "title", "slot": "title", "text": headline, "enter": "blur_reveal"})
        items.append({"type": "clock", "slot": "left", "hour": 9, "minute": 0, "to_hour": 12, "to_minute": 30, "label": "TIME"})
        if hero_visual:
            items.append({"type": "asset", "slot": "right", "name": hero_visual, "enter": "sketch_draw", "float": True})
        else:
            items.append({"type": "keyword", "slot": "right", "text": "EVERY DAY", "box": "tape_label", "enter": "fade"})
        return layout, items

    if metaphor == "turning_point_paradox" or sc.get("signature_hero_beat"):
        layout = "focus"
        if hero_visual:
            items.append({"type": "asset", "slot": "center", "name": hero_visual, "enter": "sketch_draw", "float": True})
        items.append({"type": "keyword", "slot": "l1", "text": _short_headline(sc["text"], max_words=3), "box": "highlighter", "enter": "fade"})
        items.append({"type": "keyword", "slot": "r1", "text": "KEY TWIST", "box": "doodle_circle", "enter": "fade"})
        return layout, items

    if primary_prop and secondary_prop:
        layout = "duo"
        items.append({"type": "title", "slot": "title", "text": headline, "enter": "blur_reveal"})
        items.append({"type": "asset", "slot": "left", "name": primary_prop, "enter": "sketch_draw", "float": True})
        items.append({"type": "asset", "slot": "right", "name": secondary_prop, "enter": "sketch_draw", "float": True})
        items.append({"type": "arrow", "from": "left", "to": "right", "color": "accent"})
        return layout, items

    if ent.get("percents"):
        pct = min(99, max(5, int(round(float(ent["percents"][0])))))
        layout = "duo"
        items.append({"type": "title", "slot": "title", "text": headline, "enter": "blur_reveal"})
        items.append({"type": "pie", "slot": "left", "value": pct, "max": 100,
                      "slices": [{"label": "MAIN", "value": pct, "color": "accent3"},
                                 {"label": "REST", "value": 100 - pct, "color": "accent"}]})
        if hero_visual:
            items.append({"type": "asset", "slot": "right", "name": hero_visual, "enter": "sketch_draw", "float": True})
        else:
            items.append({"type": "keyword", "slot": "right", "text": f"{pct}%", "box": "doodle_circle", "enter": "fade"})
        return layout, items

    layout = "hero" if (sc["index"] % 2 == 0) else "focus"
    if layout == "hero":
        items.append({"type": "title", "slot": "title", "text": headline, "enter": "blur_reveal"})
        if hero_visual:
            items.append({"type": "asset", "slot": "right", "name": hero_visual, "enter": "sketch_draw", "float": True})
        items.append({"type": "keyword", "slot": "label", "text": sc["minimal_anchor"][:18] or "KEY IDEA", "box": "kraft_tape", "enter": "fade"})
    else:
        if hero_visual:
            items.append({"type": "asset", "slot": "center", "name": hero_visual, "enter": "sketch_draw", "float": True})
        items.append({"type": "keyword", "slot": "l1", "text": _short_headline(sc["text"], max_words=3), "box": "tape_label", "enter": "fade"})
        items.append({"type": "keyword", "slot": "r1", "text": "REALITY", "box": "doodle_circle", "enter": "fade"})
    _ = dom_curr
    return layout, items


def _enforce_safe_slots(layout: str, items: List[Dict[str, Any]]) -> Tuple[str, List[Dict[str, Any]]]:
    """Enforce QA5 slot safety: NEVER place pie/highlight_sweep/kraft_tape in tag, assets/bubbles in label,
    or two non-overlay items in the exact same slot (preventing early slot replacement short holds!)."""
    valid_slots = _LAYOUT_SLOTS.get(layout, {"title", "left", "right", "center"})
    spacious_order = [s for s in ("right", "left", "center", "a", "b", "c", "band", "title", "r2", "stamp") if s in valid_slots]
    used_slots: Set[str] = set()
    cleaned: List[Dict[str, Any]] = []
    text_count = 0

    for raw_it in items:
        it = dict(raw_it)
        t = str(it.get("type") or "").strip().lower()
        slot = it.get("slot")

        # Keep max 2 text-clutter items per scene (Rule of One Dominant Idea)
        if t in _TEXT_CLUTTER_TYPES:
            if text_count >= 2:
                continue
            text_count += 1

        # Overlays (`rule`, `pin`, `fly`, `cross`) keep their coordinate/target semantics without occupying a layout slot
        if t in ("rule", "fly", "string", "arrow"):
            cleaned.append(it)
            continue
        if t in ("pin", "cross"):
            if slot not in valid_slots:
                it["slot"] = spacious_order[0] if spacious_order else "center"
            cleaned.append(it)
            continue

        # Block tiny slots for visual widgets, pie, highlight_sweep, kraft_tape, assets, speech/thought bubbles
        forbidden_slot = (
            (t in _VISUAL_WIDGET_TYPES and slot in _TINY_SLOTS_FOR_VISUALS)
            or (t in ("pie", "highlight_sweep", "kraft_tape") and slot == "tag")
            or (t in ("asset", "photo", "speech_bubble", "thought_bubble") and slot == "label")
            or (slot is not None and slot not in valid_slots)
            or (slot in used_slots)
        )
        if forbidden_slot or not slot:
            if t in ("title", "manifesto_stack", "highlight_sweep"):
                for cand_t in ("title", "l1", "r1", "label", "tag"):
                    if cand_t in valid_slots and cand_t not in used_slots:
                        if t == "highlight_sweep" and cand_t == "tag":
                            continue
                        chosen = cand_t
                        break
                else:
                    avail = [s for s in spacious_order if s not in used_slots]
                    chosen = avail[0] if avail else (spacious_order[0] if spacious_order else "center")
            elif t == "kraft_tape" and "title" in valid_slots and "title" not in used_slots:
                chosen = "title"
            elif t in ("keyword", "callout"):
                for cand_k in ("l1", "r1", "label", "title", "lower", "tag"):
                    if cand_k in valid_slots and cand_k not in used_slots:
                        chosen = cand_k
                        break
                else:
                    avail = [s for s in spacious_order if s not in used_slots]
                    chosen = avail[0] if avail else (spacious_order[0] if spacious_order else "center")
            else:
                avail = [s for s in spacious_order if s not in used_slots and s != "title"]
                if not avail:
                    avail = [s for s in spacious_order if s not in used_slots]
                chosen = avail[0] if avail else (spacious_order[0] if spacious_order else "center")
            it["slot"] = chosen

        used_slots.add(str(it["slot"]))
        cleaned.append(it)

    return layout, cleaned


def _remap_items_to_layout(items: List[Dict[str, Any]], target_layout: str) -> List[Dict[str, Any]]:
    """Remap item slots cleanly into `target_layout`'s non-overlapping slots with zero collisions."""
    valid = _LAYOUT_SLOTS.get(target_layout, {"title", "left", "right", "center"})
    content_slots = [s for s in ("center", "right", "left", "a", "b", "c", "band", "r2", "stamp") if s in valid]
    # For layouts without a `title` slot (e.g. `focus`), put titles in `l1`/`r1` so they never collide with `center`!
    title_slot = (
        "title" if "title" in valid
        else ("l1" if "l1" in valid else (content_slots[0] if content_slots else "center"))
    )

    remapped: List[Dict[str, Any]] = []
    idx_c = 0
    for raw_it in items:
        it = dict(raw_it)
        t = str(it.get("type") or "").strip().lower()
        if t in ("rule", "fly", "string", "arrow"):
            remapped.append(it)
            continue
        if t in ("title", "manifesto_stack"):
            it["slot"] = title_slot
        elif t == "pin":
            it["slot"] = "center" if "center" in valid else content_slots[0]
        elif t == "cross":
            prev_slot = remapped[-1].get("slot") if remapped else (content_slots[0] if content_slots else "right")
            it["slot"] = prev_slot if prev_slot in valid else content_slots[0]
        elif t in ("keyword", "callout") and "l1" in valid and target_layout == "focus":
            it["slot"] = "r1" if title_slot == "l1" and "r1" in valid else "l1"
        else:
            if idx_c < len(content_slots):
                it["slot"] = content_slots[idx_c]
                idx_c += 1
            else:
                it["slot"] = content_slots[-1]
        remapped.append(it)
    return remapped


def _resolve_non_repeating_layout(
    layout: str,
    items: List[Dict[str, Any]],
    prev_layout: Optional[str],
) -> Tuple[str, List[Dict[str, Any]]]:
    """Ensure NO two consecutive scenes share the same layout while preserving spacious item placement."""
    if not items and layout in ("clean", "free"):
        return ("free" if prev_layout == "clean" else "clean"), []
    if not prev_layout or layout != prev_layout:
        return _enforce_safe_slots(layout, items)

    # Pick a compatible alternative layout based on number of visual items
    n_vis = sum(1 for it in items if str(it.get("type", "")).lower() in _VISUAL_WIDGET_TYPES)
    if n_vis >= 3:
        candidates = ["stat_grid", "trio", "duo", "finance_split", "chart_focus"]
    elif n_vis == 2:
        candidates = ["duo", "finance_split", "compare_cards", "stat_grid", "hero", "chart_focus"]
    else:
        candidates = ["hero", "focus", "chart_focus", "duo", "quote", "finance_split"]

    # Avoid layouts incompatible with timeline / map pin coordinates
    item_types = {str(it.get("type", "")).lower() for it in items}
    if "timeline" in item_types:
        candidates = ["chart_focus", "finance_split", "duo"]
    if "pin" in item_types:
        candidates = ["focus", "chart_focus", "free"]

    alt = next((c for c in candidates if c != prev_layout and c in _LAYOUT_SLOTS), "duo" if prev_layout != "duo" else "hero")
    remapped = _remap_items_to_layout(items, alt)
    return _enforce_safe_slots(alt, remapped)


def _distribute_scene_cues(
    sc: Dict[str, Any],
    items: List[Dict[str, Any]],
    is_hook: bool,
    is_last_scene: bool = False,
) -> Tuple[List[Dict[str, Any]], List[Dict[str, Any]]]:
    """Distribute item cue timestamps smoothly across each scene's spoken words & duration.

    - Hook (<30s): beats every ~1.2-1.6s (strictly <= 1.85s gap, robust across 145-205 WPM!)
    - Body (>=30s): beats every ~1.8-2.5s (strictly <= 3.00s gap)
    - Pre-cut hold: ALWAYS >= 0.85s before scene end (`>= 0.8s` guarantee — never picks final 3 words!)
    - Emits subtle framing cuts when a scene's spoken span could leave a trailing gap!
    """
    lid = sc["line"]
    t0 = float(sc.get("est_start_s", 0.0))
    t1 = float(sc.get("est_end_s", t0 + 3.0))
    words = _tokenize_preserve_numbers(sc.get("text", ""))
    n_words = len(words)

    # Conservative speaking-duration estimate (guards against slower ~155 WPM voices as well as faster ~195 WPM)
    est_dur = max(1.2, t1 - t0)
    slow_dur = max(est_dur, (n_words / 150.0) * 60.0 + 0.35)
    if is_last_scene:
        slow_dur += 1.0  # engine adds ~1.0s tail padding on the last scene

    max_gap = 1.60 if is_hook else 2.80
    min_hold = 0.95
    max_safe_frac = 0.56  # NEVER cue an item past 56% of words -> guarantees >= 1.1s pre-cut hold at ANY speed!
    safe_max_word = (
        max(1, min(n_words - 4, int(math.floor(n_words * max_safe_frac))))
        if n_words >= 7
        else (max(1, n_words - 3) if n_words >= 4 else 0)
    )
    max_cue_off = max(0.0, min(est_dur - min_hold, est_dur * max_safe_frac))

    last_word_idx = [-1]

    def _word_cue_at_fraction(frac: float, fallback_off: float) -> Tuple[str, float]:
        """Pick a monotonically advancing spoken word near `frac` (strictly <= safe_max_word), else `@lid+offset`."""
        eff_off = min(max_cue_off, max(0.35, fallback_off))
        if n_words >= 5 and safe_max_word >= 1:
            raw_idx = max(1, int(round(frac * n_words)))
            idx_w = max(last_word_idx[0] + 1, min(raw_idx, safe_max_word))
            if idx_w <= safe_max_word:
                best_k = idx_w
                for cand in (idx_w, idx_w - 1, idx_w + 1):
                    if last_word_idx[0] < cand <= safe_max_word and words[cand].lower() not in _STOP_WORDS and len(words[cand]) >= 3:
                        best_k = cand
                        break
                tok = words[best_k]
                prior = [w.lower() for w in words[:best_k]]
                if tok.lower() not in prior and len(_PUNCT_ALL_RE.sub("", tok)) >= 3:
                    last_word_idx[0] = best_k
                    est_word_t = (best_k / float(max(1, n_words))) * slow_dur
                    return _format_cue_token(tok, for_edit=True), est_word_t
        return f"@{lid}+{eff_off:.2f}", eff_off

    out_items: List[Dict[str, Any]] = []
    event_slow_times: List[float] = [0.0]

    # Distribute items across at most 3 chronological visual beats (0.0, ~0.28, ~0.52) so overlays & secondary
    # items NEVER cascade past safe_max_word into the tail before the next cut!
    n_items = len(items)
    for k, raw_it in enumerate(items):
        it = dict(raw_it)
        it.pop("at", None)
        it.pop("cue", None)
        t_item = str(it.get("type") or "").lower()
        if k == 0 or max_cue_off < 0.40 or (k == 1 and t_item in ("photo", "pin") and n_items >= 4):
            out_items.append(it)
            continue

        # Co-fire paired overlays (e.g. `rule` or `cross`) with the previous staggered item to avoid overcrowding tail
        if t_item in ("rule", "cross") and out_items and out_items[-1].get("at"):
            it["at"] = out_items[-1]["at"]
            out_items.append(it)
            continue

        if len(event_slow_times) >= 3 or (n_words >= 5 and last_word_idx[0] >= safe_max_word):
            prev_at = out_items[-1].get("at") if out_items else None
            if prev_at:
                it["at"] = prev_at
            out_items.append(it)
            continue

        beat_slot = len(event_slow_times)  # 1 -> ~0.28, 2 -> ~0.52
        frac = 0.28 if beat_slot == 1 else 0.52
        fb_off = min(max_cue_off, est_dur * frac)
        cue_tok, est_t_slow = _word_cue_at_fraction(frac, fb_off)
        it["at"] = cue_tok
        event_slow_times.append(est_t_slow)
        out_items.append(it)

    # Clamp cuts strictly inside actual spoken scene duration (`est_dur`, plus tail only on last scene)
    # so intra-scene cuts NEVER overshoot shorter Edge/Cartesia lines (e.g. @06+3.86 on a 3.12s scene)
    # and hook spans never leave gaps > 2.0s.
    cuts: List[Dict[str, Any]] = []
    framings = ["medium", "close", "wide"]
    cut_i = 0
    actual_span = est_dur + (1.0 if is_last_scene else 0.0)
    clamped_events = [min(t_ev, max(0.0, actual_span - 0.85)) for t_ev in event_slow_times]
    check_pts = sorted(set(round(x, 2) for x in clamped_events)) + [actual_span]
    cut_offsets: List[float] = []
    for a, b in zip(check_pts, check_pts[1:]):
        span = b - a
        if span > max_gap:
            n_splits = int(math.ceil(span / max_gap))
            step = span / float(n_splits)
            for s in range(1, n_splits):
                co = a + s * step
                if 0.65 <= co <= max(0.75, actual_span - 0.55):
                    cut_offsets.append(co)

    for co in cut_offsets:
        cuts.append({
            "at": f"@{lid}+{co:.2f}",
            "framing": framings[cut_i % len(framings)],
        })
        cut_i += 1

    return out_items, cuts


def _collect_referenced_assets(edit_doc: Dict[str, Any]) -> Set[str]:
    """Collect EVERY shot/asset/plate/diorama-layer name referenced anywhere in EDIT.json."""
    refs: Set[str] = set()
    proc_surfaces = {
        "auto", "dark", "night", "paper", "plain", "cream", "white", "grid", "crumple",
        "kraft", "mat", "chalk", "cork", "notebook", "crt_grid", "studio_glow",
        "gradient_card", "blueprint", "archival_linen", "editorial_cream",
        "finance_slate", "finance_obsidian", "cinema_3d_dark", "cinema_3d_light",
        "vox_sky_white", "vox_sky_dark",
    }

    def _add(val: Any) -> None:
        if isinstance(val, str):
            s = val.strip()
            if s and s.lower() not in proc_surfaces:
                refs.add(s)

    for sc in edit_doc.get("scenes") or []:
        _add(sc.get("bg"))
        _add(sc.get("bg_to"))
        for ev in sc.get("bg_events") or []:
            if isinstance(ev, dict):
                _add(ev.get("bg"))
        d3 = sc.get("diorama_3d")
        if isinstance(d3, dict):
            for ly in (d3.get("layers") or d3.get("diorama_layers") or []):
                if isinstance(ly, str):
                    _add(ly)
                elif isinstance(ly, dict):
                    _add(ly.get("src") or ly.get("name"))
                    for ch in ly.get("children") or []:
                        if isinstance(ch, dict):
                            _add(ch.get("src") or ch.get("name"))
        for it in sc.get("items") or []:
            if not isinstance(it, dict):
                continue
            for key in ("name", "src", "asset", "from_asset", "to_asset", "swap_to", "cutout", "popout_asset"):
                _add(it.get(key))
            for nested_key in ("swap", "state_swap", "popout"):
                sub = it.get(nested_key)
                if isinstance(sub, dict):
                    for k2 in ("name", "to", "asset", "src"):
                        _add(sub.get(k2))
            parts = it.get("parts") or []
            if isinstance(parts, list):
                for part in parts:
                    if isinstance(part, str):
                        _add(part)
                    elif isinstance(part, dict):
                        _add(part.get("src") or part.get("name"))
    return refs


def prune_unused_shots(shots_doc: Dict[str, Any], edit_doc: Dict[str, Any]) -> Dict[str, Any]:
    """Prune ANY shot in SHOTS.json not actually referenced by EDIT.json (guarantees 0% orphaned assets)."""
    referenced = _collect_referenced_assets(edit_doc)
    orig_shots = list(shots_doc.get("shots") or [])
    kept = [s for s in orig_shots if str(s.get("name") or "").strip() in referenced]

    # Ensure if a kept shot has a parent `ref` that was pruned, drop dangling ref cleanly
    kept_names = {str(s.get("name") or "").strip() for s in kept}
    for s in kept:
        if s.get("ref") and str(s["ref"]).strip() not in kept_names:
            s.pop("ref", None)

    shots_doc["shots"] = kept
    return shots_doc


def compile_edit(
    analysis: Dict[str, Any],
    shots_doc: Dict[str, Any],
    style: str = "finance",
    aspect: str = "16:9",
    mode: Optional[str] = None,
    prune_shots: bool = True,
) -> Dict[str, Any]:
    """Compile STORY_ANALYSIS + SHOTS into V4.1 EDIT.json with zero layout repeats, smooth pacing, and 0% orphans."""
    style_key = _normalize_style(style)
    vox_mode = _normalize_vox_mode(mode or analysis.get("vox_mode") or "white")
    profile = _get_style_profile(style_key, mode=vox_mode)
    hero_enabled = bool(analysis["asset_registry"]["hero"].get("enabled")) and (style_key == "stickman")
    dom_curr = str(analysis.get("currency") or "$")
    transitions = profile["transitions"]
    cameras = ["push_in", "drift", "pan_right", "pull_out", "still", "push_in"]

    scenes_out: List[Dict[str, Any]] = []
    sfx_cues: List[Dict[str, Any]] = []
    stamp_count = 0
    last_stamp_idx = -10
    prev_layout: Optional[str] = None

    for idx, sc in enumerate(analysis["scenes"]):
        if style_key == "finance":
            layout, raw_items = _build_finance_scene_items(sc, dom_curr)
        elif _is_vox_family(style_key):
            layout, raw_items = _build_vox_scene_items(sc, dom_curr)
        elif style_key == "doodle":
            layout, raw_items = _build_doodle_scene_items(sc, dom_curr)
        else:
            layout, raw_items = _build_stickman_or_noir_items(sc, profile, hero_enabled, style_key, dom_curr)

        # Creative Variety Law: rubber stamp at most 2x per video, >= 3 scenes apart (NEVER on finance or vox!)
        text_now = sum(1 for it in raw_items if str(it.get("type", "")).lower() in _TEXT_CLUTTER_TYPES)
        if (
            sc["act"] in (0, 4)
            and stamp_count < 2
            and (idx - last_stamp_idx) >= 3
            and layout in ("hero", "focus", "chart_focus")
            and sc["density"] == "HIGH"
            and text_now < 2
            and style_key != "finance"
            and not _is_vox_family(style_key)
        ):
            stamp_txt = "TRAP" if sc["metaphor"] == "cashflow_trap" else "VERIFIED"
            raw_items.append({"type": "stamp", "slot": "stamp", "text": stamp_txt})
            stamp_count += 1
            last_stamp_idx = idx

        # Guarantee 0 consecutive layout repeats AND strict slot safety
        layout, safe_items = _resolve_non_repeating_layout(layout, raw_items, prev_layout)
        prev_layout = layout

        # Guarantee smooth cue pacing (hook <= 1.85s, body <= 3.1s) & >= 0.85s pre-cut holds
        is_hook = float(sc.get("est_start_s", 0.0)) < 30.0
        is_last = (idx == len(analysis["scenes"]) - 1)
        paced_items, extra_cuts = _distribute_scene_cues(sc, safe_items, is_hook=is_hook, is_last_scene=is_last)

        plate = sc.get("scene_plate")
        plate_used_in_items = bool(plate and any(
            (it.get("src") == plate or it.get("name") == plate) for it in paced_items
        ))
        bg = _pick_scene_surface(style_key, vox_mode, sc, idx, plate, plate_used_in_items)

        if style_key == "finance":
            tr = "cut" if idx == 0 else transitions[idx % len(transitions)]
        else:
            tr = "cut" if idx == 0 else (sc.get("recommended_transition") or transitions[idx % len(transitions)])
        if style_key == "doodle":
            doodle_cams = ["breath", "dolly_drift", "punch_react", "breath"]
            cam = doodle_cams[idx % len(doodle_cams)]
        else:
            cam = cameras[idx % len(cameras)] if (sc["density"] == "HIGH" or bg not in ("editorial_cream", "archival_linen", "cinema_3d_light")) else "still"

        scene_entry: Dict[str, Any] = {
            "id": sc["line"],
            "at": "@01" if idx == 0 else f"@{sc['line']}",
            "bg": bg,
            "layout": layout,
            "camera": cam,
            "transition": tr,
            "density": sc["density"],
            "act": sc["act_name"],
            "metaphor": sc["metaphor"],
            "sfx": sc["sfx"],
            "items": paced_items,
        }
        if style_key == "doodle":
            lp_map = {
                "chalk": "doodle_chalkboard",
                "grid": "doodle_blueprint",
                "kraft": "doodle_kraft",
                "notebook": "doodle_notebook",
            }
            if bg in lp_map:
                scene_entry["look_preset"] = lp_map[bg]
        if style_key == "finance":
            if bg == "cinema_3d_dark":
                scene_entry["atmosphere"] = (
                    "emerald_rays"
                    if (sc["metaphor"] in ("compounding_growth", "share_allocation") or (idx % 2 == 1 and idx > 0))
                    else "gold_dust"
                )
            elif bg == "cinema_3d_light":
                scene_entry["atmosphere"] = "light_mist"
            elif sc.get("signature_hero_beat"):
                scene_entry["atmosphere"] = "gold_dust"
            elif sc["metaphor"] in ("turning_point_paradox", "cashflow_trap", "closing_manifesto"):
                scene_entry["atmosphere"] = "cinema_bokeh"
        if extra_cuts:
            scene_entry["cuts"] = extra_cuts
        if sc.get("signature_hero_beat"):
            scene_entry["signature_hero_beat"] = True
        if sc.get("diorama_3d"):
            scene_entry["diorama_3d"] = sc["diorama_3d"]
        scenes_out.append(scene_entry)

        sfx_at = f"@{sc['line']}" if idx == 0 else (
            paced_items[1]["at"] if (len(paced_items) > 1 and paced_items[1].get("at")) else f"@{sc['line']}"
        )
        sfx_cues.append({
            "label": f"sfx_{sc['line']}_{sc['metaphor'][:8]}",
            "kind": "one",
            "file": sc["sfx"],
            "at": sfx_at,
            "gain_db": -14 if sc["density"] == "HIGH" else -18,
        })

    _topic_blob = " ".join(
        str(x or "") for x in (
            analysis.get("topic"),
            analysis.get("title"),
            " ".join(str(ln.get("text") or "") for ln in (analysis.get("lines") or [])[:6]),
        )
    ).strip()
    _font_pack_name = ""
    try:
        from engine import styles as _eng_styles  # type: ignore
        _font_pack_name = _eng_styles.resolve_topic_fonts(_topic_blob, style_key).get("font_pack", "")
    except Exception:
        _font_pack_name = ""

    edit_doc: Dict[str, Any] = {
        "style": style_key,
        "aspect": aspect,
        "currency": dom_curr,
        "fps": 30 if style_key == "stickman" else 24,
        "cue_lead": 0.0,
        "captions": "off" if style_key == "stickman" else "auto",
        "generator": "story_director_v4_3",
        "audio_plan": {
            "music": profile["music_bed"],
            "music_bed": profile["music_bed"],
            "bed_gain_db": -23 if style_key == "stickman" else -20,
            "sfx": sfx_cues,
            "sfx_cues": sfx_cues,
        },
        "scenes": scenes_out,
    }
    if _font_pack_name:
        edit_doc["font_pack"] = _font_pack_name
    if _topic_blob:
        edit_doc["topic"] = _topic_blob[:180]
    if _is_vox_family(style_key):
        edit_doc["vox_mode"] = vox_mode

    # Ensure 100% asset utilization (0% orphaned assets in SHOTS.json!)
    if prune_shots and isinstance(shots_doc, dict) and "shots" in shots_doc:
        prune_unused_shots(shots_doc, edit_doc)

    return edit_doc


# ---------------------------------------------------------------------------
# End-to-End Orchestrator
# ---------------------------------------------------------------------------

def _resolve_lines_file(project_dir: Path, lines_path: str) -> Path:
    cand = Path(lines_path)
    if cand.is_file():
        return cand
    for rel in (lines_path, "VO.tsv", "LINES.tsv", "SCRIPT.txt", "script.txt"):
        p = project_dir / rel
        if p.is_file():
            return p
    raise FileNotFoundError(
        f"No script found in {project_dir} (tried {lines_path}, VO.tsv, LINES.tsv, SCRIPT.txt)."
    )


def direct_project(
    project_dir: Union[str, Path],
    lines_path: str = "LINES.tsv",
    style: str = "finance",
    aspect: str = "16:9",
    topic: str = "",
    write: bool = True,
    mode: str = "white",
    visual_mode: str = "auto",
) -> Dict[str, Any]:
    """Run the complete Story-to-Scene Director pipeline and optionally write all 3 JSON blueprints."""
    proj = Path(project_dir).resolve()
    proj.mkdir(parents=True, exist_ok=True)

    src_lines = _resolve_lines_file(proj, lines_path)
    analysis = analyze_story(src_lines, style=style, aspect=aspect, topic=topic, mode=mode, visual_mode=visual_mode)
    shots_doc = compile_shots(analysis, style=style, aspect=aspect, topic=topic, mode=mode)
    edit_doc = compile_edit(analysis, shots_doc, style=style, aspect=aspect, mode=mode, prune_shots=True)

    paths: Dict[str, str] = {}
    if write:
        p_analysis = proj / "STORY_ANALYSIS.json"
        p_shots = proj / "SHOTS.json"
        p_edit = proj / "EDIT.json"
        p_analysis.write_text(json.dumps(analysis, ensure_ascii=False, indent=2), encoding="utf-8")
        p_shots.write_text(json.dumps(shots_doc, ensure_ascii=False, indent=2), encoding="utf-8")
        p_edit.write_text(json.dumps(edit_doc, ensure_ascii=False, indent=2), encoding="utf-8")
        paths = {
            "story_analysis": str(p_analysis),
            "shots": str(p_shots),
            "edit": str(p_edit),
        }

    item_types = sorted({
        it["type"] for sc in edit_doc["scenes"] for it in sc.get("items", [])
    })
    transitions_used = sorted({sc["transition"] for sc in edit_doc["scenes"] if sc.get("transition")})
    summary: Dict[str, Any] = {
        "style": analysis["style"],
        "aspect": aspect,
        "currency": analysis["currency"],
        "scenes": len(edit_doc["scenes"]),
        "shots_total": len(shots_doc["shots"]),
        "hero_poses": len(analysis["asset_registry"]["hero"]["poses_used"]),
        "unique_props": sum(1 for s in shots_doc["shots"] if s.get("kind") == "asset"),
        "prop_generations_saved": analysis["asset_registry"]["reuse_stats"]["generations_saved_by_reuse"],
        "script_score": analysis["script_audit"]["score"],
        "item_types": item_types,
        "transitions_used": transitions_used,
    }
    if "vox_mode" in analysis:
        summary["vox_mode"] = analysis["vox_mode"]

    return {
        "analysis": analysis,
        "shots": shots_doc,
        "edit": edit_doc,
        "paths": paths,
        "summary": summary,
    }


# ---------------------------------------------------------------------------
# CLI
# ---------------------------------------------------------------------------

def main(argv: Optional[Sequence[str]] = None) -> int:
    ap = argparse.ArgumentParser(description="Intelligent Story-to-Scene Director (V4.1)")
    ap.add_argument("--project", required=True, help="Project directory containing LINES.tsv / VO.tsv / SCRIPT.txt")
    ap.add_argument("--lines", default="LINES.tsv", help="Script file path (default: LINES.tsv)")
    ap.add_argument("--style", default="finance", help="Target style: finance | vox | box | stickman | noir | documentary")
    ap.add_argument("--mode", default="white", choices=["white", "dark", "mix"], help="Vox visual mode (default: white)")
    ap.add_argument(
        "--visual-mode", default="auto",
        choices=["auto", "mixed", "story_only", "cartoon_only", "explain_only", "data_only"],
        help="Finance visual mode override: auto (story-first + surgical data) | cartoon_only/story_only (100%% cartoon story) | explain_only/data_only (100%% mixed data)",
    )
    ap.add_argument("--aspect", default="16:9", choices=["16:9", "9:16"], help="Aspect ratio (default: 16:9)")
    ap.add_argument("--topic", default="", help="Optional topic title override")
    ap.add_argument("--dry-run", action="store_true", help="Analyze and compile without writing files")
    ap.add_argument("--json", action="store_true", dest="as_json", help="Print JSON summary")
    args = ap.parse_args(argv)

    result = direct_project(
        args.project,
        lines_path=args.lines,
        style=args.style,
        aspect=args.aspect,
        topic=args.topic,
        write=not args.dry_run,
        mode=args.mode,
        visual_mode=args.visual_mode,
    )
    if args.as_json:
        print(json.dumps(result["summary"], ensure_ascii=False, indent=2))
    else:
        s = result["summary"]
        mode_tag = f" / mode={s['vox_mode']}" if s.get("vox_mode") else ""
        print("=" * 72)
        print(
            f"STORY DIRECTOR V4.1  |  Style: {s['style']}{mode_tag} ({s['aspect']}, {s['currency']})  |  "
            f"Script Audit: {s['script_score']}/100"
        )
        print(
            f"Scenes: {s['scenes']}  |  Shots: {s['shots_total']} (0% orphans)  |  "
            f"Hero Poses: {s['hero_poses']}  |  Reusable Props: {s['unique_props']} "
            f"(saved {s['prop_generations_saved']} redundant gens)"
        )
        print(f"V4.1 Items: {', '.join(s['item_types'])}")
        print(f"Transitions: {', '.join(s['transitions_used'])}")
        if result["paths"]:
            for k, p in result["paths"].items():
                print(f"  wrote {k:<15s} -> {p}")
        print("=" * 72)
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
