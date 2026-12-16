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

try:
    import character_designer as _cd  # noqa: E402
except Exception:
    _cd = None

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
        "transitions": ["smooth_glide", "smooth_zoom", "anamorphic_wipe", "whip_pan_blur", "luma_wipe", "smooth_morph", "swish_wipe", "iris_reveal"],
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
        "transitions": ["rack_dissolve", "smooth_zoom", "whip_paper", "smooth_glide", "luma_wipe", "anamorphic_wipe"],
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
        "transitions": ["rack_dissolve", "smooth_zoom", "whip_paper", "smooth_glide", "luma_wipe", "anamorphic_wipe"],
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
        "transitions": ["rack_dissolve", "smooth_zoom", "whip_paper", "smooth_glide", "luma_wipe", "anamorphic_wipe"],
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
            "hand-drawn 2D cartoon explainer illustration with crisp dark ink outlines, flat colours with soft "
            "cel-shading, full-bleed colourful environments, and expressive cast characters matching the exact "
            "14-archetype or custom user design locked in CHAR_01..CHAR_04"
        ),
        "lighting": "balanced neutral daylight flat cartoon shading (not sepia/brown in bright default look)",
        "music_bed": "music/tech_and_corporate/tech_modern.mp3",
        "transitions": ["smooth_glide", "smooth_zoom", "whip_pan_blur", "iris_reveal", "smooth_morph", "swish_wipe", "paper_slide"],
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
        "transitions": ["film_burn", "smooth_zoom", "dip", "luma_wipe", "iris_reveal", "smooth_morph", "fade"],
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
        "transitions": ["whip_paper", "smooth_glide", "swish_wipe", "smooth_zoom", "paper_slide", "fade"],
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
        "transitions": ["crt_power", "vhs_glitch", "pixel_dissolve", "whip_pan_blur", "iris_reveal", "flash", "slide"],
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
# Cinematic Documentary & Crime Noir Forensic Props (35mm Photoreal Cutouts)
# ---------------------------------------------------------------------------

NOIR_FORENSIC_PROPS: Dict[str, Dict[str, str]] = {
    "exhibit_ledger": {
        "subject": "Weathered vintage dark-leather financial ledger bound with twine and stamped crimson archival wax seal",
        "material": "photoreal forensic museum-archive evidence photography, textured cracked leather and aged paper edges, warm directional desk-lamp rim light, zero readable gibberish text",
        "view": "slight three-quarter elevated hero angle",
        "archetype": "financial ledger / secret accounts",
    },
    "classified_dossier": {
        "subject": "Thick weathered manila intelligence dossier folder bound with crimson ribbon and brass paperclip holding stacked archival pages",
        "material": "photoreal forensic evidence photography, worn fibrous paper texture, crisp directional tungsten rim lighting, zero readable gibberish text",
        "view": "angled three-quarter studio macro view",
        "archetype": "secret dossier / classified file",
    },
    "surveillance_tape": {
        "subject": "Matte black vintage analog magnetic surveillance reel-to-reel cassette tape with brushed steel hub and faint amber wear marks",
        "material": "photoreal 35mm forensic evidence photography, authentic worn plastic and brushed metal reflections, cold cyan rim light",
        "view": "slight three-quarter hero close-up",
        "archetype": "surveillance tape / audio recording",
    },
    "vault_keycard": {
        "subject": "Brushed dark-steel security vault access key and weathered brass master key on a tarnished steel ring",
        "material": "photoreal macro forensic evidence photography, realistic scratched steel patina, crisp practical amber edge highlight",
        "view": "angled hero close-up",
        "archetype": "vault access / breach key",
    },
    "evidence_map": {
        "subject": "Folded antique dark-toned city intelligence map marked with a single crimson pushpin and fine red yarn loop",
        "material": "photoreal museum-archive photography, creased cotton map paper, dramatic directional side lighting, zero readable gibberish text",
        "view": "slight tilted orthographic hero angle",
        "archetype": "location map / escape route",
    },
    "forensic_watch": {
        "subject": "Stopped vintage stainless-steel mechanical wristwatch with cracked sapphire crystal frozen near midnight",
        "material": "photoreal forensic evidence photography, fine metallic reflections and shattered glass detail, moody tungsten highlight",
        "view": "macro three-quarter angle",
        "archetype": "timestamp / fatal hour",
    },
    "newspaper_clipping": {
        "subject": "Torn archival broadsheet newspaper clipping with dramatic halftone photograph fold and faint aged paper yellowing",
        "material": "photoreal archival photography, authentic fibrous newsprint grain, soft dramatic rim lighting, zero readable gibberish text",
        "view": "slight angled flat-lay hero view",
        "archetype": "public scandal / press archive",
    },
    "cash_briefcase": {
        "subject": "Half-open weathered dark charcoal aluminum briefcase revealing crisp banded currency bundles caught in warm amber side-light",
        "material": "photoreal 35mm cinema prop photography, brushed scratched aluminum latches and textured paper notes, zero fake serial text",
        "view": "three-quarter dramatic hero angle",
        "archetype": "black money / illicit deal",
    },
    "forensic_magnifier": {
        "subject": "Heavy vintage tarnished brass and ebony-handle forensic magnifying lens with subtle optical glass reflection",
        "material": "photoreal museum evidence photography, patinated brass rim and real glass caustic glint, low-key directional rim light",
        "view": "angled three-quarter macro hero view",
        "archetype": "investigation / hidden clue",
    },
    "court_gavel": {
        "subject": "Polished dark walnut courtroom judge gavel resting on a scarred brass-rimmed sounding block",
        "material": "photoreal documentary still photography, rich dark wood grain and subtle tungsten specular reflection",
        "view": "low three-quarter hero angle",
        "archetype": "verdict / trial / law",
    },
    "microfilm_drive": {
        "subject": "Encrypted matte-black titanium data drive and vintage microfilm strip glowing faintly with a single amber status LED",
        "material": "photoreal high-contrast forensic photography, anodized metal micro-texture, cold cyan and amber practical rim light",
        "view": "macro three-quarter hero view",
        "archetype": "digital leak / cyber evidence",
    },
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
            "compound", "compounds", "compounded", "compounding", "grow", "grows", "growing", "growth",
            "invest", "invests", "investing", "investment", "sip", "wealth", "return", "returns",
            "portfolio", "exponential", "snowball", "dividend", "interest", "multiply", "multiplies",
            "multiplied", "double", "doubled", "triple", "tripled", "net worth", "richer", "billionaire",
            "millionaire", "crorepati", "equity", "mutual fund", "stock",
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
            "cashflow", "expense", "expenses", "salary", "paycheck", "tax", "taxes", "emi", "rent",
            "sales", "revenue", "cost", "costs", "vanish", "vanished", "leaving",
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
    r"(?:\b("
    r"Wall Street|New York|London|Tokyo|Bangkok|Mumbai|Bombay House|Bombay|Delhi|New Delhi|India|"
    r"Jamshedpur|Detroit|Pune|Agra|Kolkata|Calcutta|Bangalore|Bengaluru|Chennai|Madras|Hyderabad|"
    r"America|United States|Britain|England|UK|Europe|China|Japan|Singapore|Zurich|Paris|Berlin|"
    r"Dubai|Silicon Valley|Hong Kong|Rome|Athens|Egypt|Cairo|Venice|Geneva|Kyoto|Seoul|Osaka|"
    r"Istanbul|Bretton Woods"
    r")\b|"
    r"(जमशेदपुर|बॉम्बे हाउस|बॉम्बे|बंबई|मुंबई|दिल्ली|नई दिल्ली|भारत|हिंदुस्तान|डेट्रॉइट|"
    r"अमेरिका|लंदन|ब्रिटेन|इंग्लैंड|पुणे|आगरा|कोलकाता|बेंगलुरु|चेन्नई|हैदराबाद|दुबई|टोक्यो|पेरिस|न्यूयॉर्क))",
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
    "diorama_stage": {"back", "back2", "tag", "center", "l1", "r1"},
    "date_milestone": {"back", "title", "l1", "right"},
    "quote": {"tag", "title", "label"},
    "clean": {"tag", "stamp"},
    "free": {"tag", "title", "center", "back"},
    # Film-Level Cinematic Documentary & Crime Noir layouts (16:9 + 9:16 parity)
    "era_card": {"tag", "title", "label"},
    "cinematic_full": {"tag", "stamp"},
    "intel_brief": {"tag", "title", "l1", "l2", "lower", "right"},
    "interrogation": {"tag", "center", "l1", "l2", "r1", "r2", "stamp"},
    "redacted_statement": {"tag", "title", "label"},
    "cold_open": {"tag", "title", "label", "stamp"},
    "evidence_board": {"tag", "a", "b", "c", "d", "e", "stamp", "label"},
    "cctv_grid": {"tag", "a", "b", "c", "d"},
    "dossier": {"tag", "title", "list", "right", "stamp"},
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
    if key in ("vox", "vox_documentary", "vox_3d", "documentary", "box", "box_paper", "box_style", "paper", "collage", "diorama"):
        return "vox"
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


def _short_headline(text: str, max_words: int = 4, emphasize: bool = True) -> str:
    """Build a crisp, Title-Cased, broadcast-clean editorial headline preserving currency/numbers ($1.18M, $200,000)."""
    words = _tokenize_preserve_numbers(text)
    if not words:
        return "Key Insight"
    weak_edges = _STOP_WORDS | {
        "in", "of", "on", "at", "to", "for", "by", "from", "with", "into", "over", "under",
        "stuck", "leaving", "vanished", "decides", "whether", "actually", "really", "just",
        "only", "then", "when", "where", "how", "why", "that", "this", "these", "those",
    }
    if len(words) <= max_words:
        pick = list(words)
    else:
        def _score(w: str) -> Tuple[int, int, int]:
            return (1 if any(c.isdigit() for c in w) else 0, 1 if w.lower() not in weak_edges else 0, len(w))
        best_i = max(range(len(words)), key=lambda i: _score(words[i]))
        start = max(0, min(best_i - max_words // 2, len(words) - max_words))
        pick = words[start:start + max_words]
    while len(pick) > 2 and pick[0].lower() in weak_edges:
        pick = pick[1:]
    while len(pick) > 2 and pick[-1].lower() in weak_edges:
        pick = pick[:-1]

    def _title_tok(tok: str) -> str:
        # Preserve currency/numbers/acronyms/Devanagari cleanly; Title-Case ordinary Latin words
        if any(c.isdigit() for c in tok) or any("\u0900" <= c <= "\u097F" for c in tok):
            return tok
        if tok.isupper() and len(tok) <= 4:
            return tok
        if tok.lower() in ("vs", "vs."):
            return "vs"
        return tok[0].upper() + tok[1:].lower() if tok else tok

    pick = [_title_tok(w) for w in pick]
    if emphasize and len(pick) >= 2:
        k = max(range(len(pick)), key=lambda i: (any(c.isdigit() for c in pick[i]), pick[i].lower() not in weak_edges, len(pick[i])))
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
    places = list(dict.fromkeys((m.group(1) or m.group(2) or "").strip() for m in _PLACE_RE.finditer(text) if (m.group(1) or m.group(2))))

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
    elif style_key == "noir":
        if re.search(r"\b(?:camera|cctv|footage|video|tape|record|recording|audio|wiretap|call|phone|surveillance)\b|कैमरा|फुटेज|रिकॉर्डिंग|टेप|फोन", low):
            chosen.append("surveillance_tape")
        if re.search(r"\b(?:vault|key|keycard|lock|door|breach|security|entry|access|password|safe)\b|तिजोरी|चाबी|ताला|दरवाजा|सुरक्षा", low):
            chosen.append("vault_keycard")
        if re.search(r"\b(?:billion|million|crore|lakh|scam|money|bank|account|ledger|audit|transfer|fraud|vanish)\b|करोड़|लाख|बैंक|घोटाला|खाता|पैसा", low):
            chosen.append("exhibit_ledger")
        if re.search(r"\b(?:bribe|cash|black\s+money|ransom|offshore|launder|deal|briefcase)\b|रिश्वत|नकद|काला\s+धन|सौदा", low):
            chosen.append("cash_briefcase")
        if re.search(r"\b(?:secret|classified|file|dossier|agency|raw|cia|isi|report|document|sealed|spy|intel)\b|गुप्त|फ़ाइल|फाइल|दस्तावेज़|रिपोर्ट|जासूस", low):
            chosen.append("classified_dossier")
        if re.search(r"\b(?:map|city|border|country|route|escape|mumbai|delhi|london|location|border|track)\b|नक्शा|शहर|सीमा|रास्ता|देश", low):
            chosen.append("evidence_map")
        if re.search(r"\b(?:midnight|night|hour|minute|clock|time|deadline|19\d\d|20\d\d|date|am|pm)\b|रात|बजे|समय|वक्त|घड़ी", low):
            chosen.append("forensic_watch")
        if re.search(r"\b(?:news|headline|media|press|scandal|public|expose|exposed|front\s+page)\b|अखबार|खबर|मीडिया|खुलासा", low):
            chosen.append("newspaper_clipping")
        if re.search(r"\b(?:court|judge|verdict|trial|arrest|prison|jail|law|sentence|guilty)\b|अदालत|कोर्ट|सजा|गिरफ्तार|जेल|फैसला", low):
            chosen.append("court_gavel")
        if re.search(r"\b(?:hack|data|server|code|cyber|leak|digital|drive|computer|encrypted)\b|डेटा|सर्वर|हैक|कंप्यूटर|लीक", low):
            chosen.append("microfilm_drive")
        if re.search(r"\b(?:clue|evidence|investigat|police|detective|probe|mystery|truth|suspect|proof)\b|सबूत|जांच|पुलिस|जासूस|रहस्य|सच्चाई", low):
            chosen.append("forensic_magnifier")
        fallbacks = ["exhibit_ledger", "classified_dossier", "forensic_magnifier"]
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
    Derives unique angle, subject, character action, setting, and lighting directly from the script line & topic,
    ensuring zero repetitive boilerplate between scenes while keeping feature-grade 2D environmental detail.
    """
    arch = sc.get("story_archetype") or "story_dynamic_narrative"
    idx = int(sc.get("index") or 0)
    raw_line = _strip_ui_widget_terms(str(sc.get("text") or sc.get("headline") or "").strip())
    ent = sc.get("entities") or {}
    place_hint = (ent.get("places") or [None])[0]
    topic_clean = _strip_ui_widget_terms(topic or "the financial narrative")

    angle_cycle = (
        "cinematic medium-wide three-quarter shot",
        "intimate over-the-shoulder angle",
        "low-angle establishing frame",
        "tight expressive medium close-up",
        "wide atmospheric environmental shot",
        "high-angle contemplative view",
    )
    shot_angle = angle_cycle[idx % len(angle_cycle)]

    framing_map = {
        "story_emotional_threshold": (
            f"{shot_angle} depicting: {raw_line} — warm interior light glowing against cool night exterior, rich doorway architecture and personal details",
            place_hint or f"atmospheric residential threshold for {topic_clean}",
            "cool twilight exterior contrasting warm golden interior rim-light",
            "protagonist framed at an emotional doorway threshold",
        ),
        "story_crowd_isolation": (
            f"{shot_angle} depicting: {raw_line} — bustling textured public/transit setting with surrounding bystanders as muted neutral-grey silhouettes (#64748B) so the full-color protagonist pops cleanly",
            place_hint or f"crowded public or transit environment for {topic_clean}",
            "warm overhead ambient light with crisp rim contrast isolating the hero",
            "detailed protagonist centered among muted grey crowd silhouettes",
        ),
        "story_workspace_focus": (
            f"{shot_angle} depicting: {raw_line} — richly detailed wood/metal workstation with practical lamp glow, everyday work props, and panoramic window skyline depth",
            place_hint or f"detailed workspace setting for {topic_clean}",
            "window sky light balanced with warm practical lamp glow",
            "expressive character inside a richly lived-in 2D environment",
        ),
        "story_rack_focus_stakes": (
            f"shallow-depth rack-focus POV shot depicting: {raw_line} — crisp foreground financial cue (bills, screen, or ledger on textured surface) juxtaposed with human stakes visible in the background depth plane",
            place_hint or f"intimate indoor setting linking financial pressure to personal stakes ({topic_clean})",
            "directional indoor window light separating foreground reality from background stakes",
            "dual focal plane connecting financial obligations to human stakes",
        ),
        "story_threshold_pause": (
            f"{shot_angle} depicting: {raw_line} — architectural glass or doorway pause with subtle surface reflections and layered corridor depth",
            place_hint or f"architectural corridor or doorway for {topic_clean}",
            "crisp indoor daylight with subtle glass reflections",
            "character framed inside clean architectural doorway lines",
        ),
        "story_confrontation_ots": (
            f"over-the-shoulder confrontation shot depicting: {raw_line} — polished desk reflections, authentic script-matched meeting props, and bright expansive window skyline behind",
            place_hint or f"executive or meeting interior for {topic_clean}",
            "dramatic window backlight with specular surface reflections",
            "over-the-shoulder framing highlighting decision and tension",
        ),
        "story_dynamic_narrative": (
            f"{shot_angle} depicting: {raw_line} — high-detail 2D cel-shaded anime/webtoon environmental storytelling tailored strictly to this moment",
            place_hint or f"script-authentic 2D location for {topic_clean}",
            "motivated cinematic 2D lighting matching this moment's mood and time of day",
            "expressive central subject framed in a richly layered 2D world",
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
    if style_key == "noir":
        return NOIR_FORENSIC_PROPS
    return MODULAR_PROPS


def _build_noir_cinema_plate(sc: Dict[str, Any], topic: str, idx: int) -> Tuple[str, str, str, str]:
    """Hyper-detailed, voiceover-literal 35mm feature-film prompt architect for `noir` (Cinematic Documentary & Crime).
    Because 85–90% of a prestige documentary is pure animated 35mm imagery (minimal typography), EVERY single spoken
    voiceover line is translated into a rich foreground/midground/background cinematography frame with authentic
    environmental storytelling, motivated practical lighting, atmospheric physics, and consistent Phase-1 locations."""
    raw_line = _strip_ui_widget_terms(str(sc.get("text") or sc.get("headline") or "").strip())
    low = raw_line.lower()
    topic_clean = _strip_ui_widget_terms(topic or "the investigation")

    # Rich environmental storytelling + recurring location lock (LOC_01..LOC_06) for 10–15 min film continuity
    if re.search(r"\b(?:vault|bank|safe|treasury|gold|reserve|billion|million|crore)\b|बैंक|तिजोरी", low):
        loc_name = "high-security subterranean bank vault and arched stone corridor at night"
        env_detail = (
            "massive riveted brushed-steel circular vault door standing slightly ajar, interlocking brass gears, "
            "weathered damp concrete arches, faint floor puddle reflections, glowing red security indicator lamp"
        )
        light = "warm hanging caged tungsten bulb above the vault door contrasting cold steel-blue shadows down the corridor"
    elif re.search(r"\b(?:camera|cctv|corridor|hallway|elevator|lobby|security|guard|footage|enter|entered|shadow)\b|कैमरा|कॉरिडोर|लिफ्ट|फुटेज", low):
        loc_name = "dimly lit concrete security corridor and basement hallway at 2 AM"
        env_detail = (
            "long perspective of damp weathered concrete walls, heavy iron security doors, gleaming wet tiled floor reflecting "
            "distant overhead strip lights, lone silhouetted figure disappearing into mist at the far end of the hall"
        )
        light = "flickering cool overhead fluorescent tube cutting through thin atmospheric haze with deep chiaroscuro shadows"
    elif re.search(r"\b(?:interrogat|suspect|architect|mastermind|confess|witness|question|trap|insider|man|woman|officer|agent)\b|संदिग्ध|पूछताछ|मास्टरमाइंड|गवाह", low):
        loc_name = "shadowy bare-concrete interrogation chamber with single hanging metal lamp"
        env_detail = (
            "scarred dark wooden table in foreground, metal folding chair, textured damp concrete walls, floating dust motes "
            "in the downward cone of light, subtle cold reflection on dark one-way observation glass behind"
        )
        light = "single hard overhead tungsten pendant casting dramatic chiaroscuro rim light and deep teal-black room shadows"
    elif re.search(r"\b(?:war\s+room|office|desk|headquarters|agency|cia|raw|police|file|dossier|archive|map|plan|detective)\b|ऑफिस|डेस्क|फ़ाइल|जांच|पुलिस", low):
        loc_name = "late-night investigative war room with brass desk lamp and cork evidence wall"
        env_detail = (
            "aged mahogany detective desk stacked with manila case folders, vintage brass magnifying lens, fountain pen, "
            "softly lit corkboard map pinned with photographs in the moody background depth, rain-streaked dark window"
        )
        light = "warm amber practical banker's desk lamp illuminating the foreground desk against cool midnight-blue shadows"
    elif re.search(r"\b(?:court|judge|trial|parliament|senate|prison|jail|verdict|arrest|handcuff)\b|अदालत|जेल|कोर्ट|गिरफ्तार", low):
        loc_name = "austere wood-paneled courtroom and shadowed stone hallway at dusk"
        env_detail = (
            "carved dark oak gallery benches, polished brass railings, tall arched windows with slatted venetian blinds, "
            "long dramatic floor shadows stretching across worn marble tiles, silent atmospheric stillness"
        )
        light = "diagonal shaft of golden late-afternoon sunlight slicing through tall blinds into deep velvet wood shadows"
    elif re.search(r"\b(?:server|data|cyber|hack|screen|computer|trading|wall\s+street|stock|market|digital|log|erased)\b|सर्वर|कंप्यूटर|बाज़ार|ट्रेडिंग", low):
        loc_name = "dark high-security server vault and late-night financial operations room"
        env_detail = (
            "rows of matte-black mainframe tape racks and vintage CRT terminals, tiny blinking amber and emerald status LEDs, "
            "glass reflections across dark polished floor, subtle cool mist rising from floor cooling vents"
        )
        light = "soft cold cyan terminal glow intersecting subtle warm amber rack indicators in dark atmospheric depth"
    else:
        loc_name = f"rain-slicked midnight city street and atmospheric heritage exterior of {topic_clean}"
        env_detail = (
            "neoclassical weathered stone bank facade glistening in steady night rain, glowing vintage wrought-iron streetlamps "
            "reflecting long golden streaks across wet cobblestones, solitary vintage dark sedan parked at the curb, rolling night mist"
        )
        light = "warm sodium streetlamps cutting through rain mist with cold cyan-slate shadows across wet stone architecture"

    shot_grammar = [
        ("24mm anamorphic wide establishing shot", "sweeping architectural scale with foreground rain/surface detail leading into deep atmospheric background"),
        ("50mm anamorphic medium shot", "intimate human-eye perspective with rich foreground texture and creamy shallow depth-of-field background"),
        ("85mm shallow-focus cinematic close-up", "razor-sharp focal detail on key physical storytelling elements with lush anamorphic background bokeh"),
        ("35mm dramatic low-angle cinema frame", "monumental tension looking slightly upward through atmospheric haze and directional practical light"),
        ("35mm over-the-shoulder documentary perspective", "immersive investigative vantage point looking past foreground silhouette into the lit scene"),
        ("28mm moody high-angle surveillance frame", "quiet observational perspective from above capturing full room geometry and long shadows"),
    ]
    cam_lens, depth_cue = shot_grammar[idx % len(shot_grammar)]
    subj = (
        f"Prestige Netflix / feature-film 35mm anamorphic documentary still ({cam_lens}) directly dramatizing: {raw_line}. "
        f"Environment & micro-detail: {env_detail}, set in {loc_name}. "
        f"Framing & depth: {depth_cue}. Lighting: {light}. "
        "Color & texture: natural Kodak 35mm film grain, rich tonal latitude, desaturated cool shadows, warm practical highlights, "
        "authentic lived-in textures, 100% full-bleed edge-to-edge 16:9 cinema composition, ZERO text, ZERO UI, ZERO watermark, ZERO cartoon"
    )
    focal = f"crisp 35mm optical focus on physical storytelling details of '{_truncate_words(raw_line, 48)}' with authentic cinema depth"
    return subj, loc_name, light, focal


def _build_plate_descriptions(style_key: str, vox_mode: str) -> Dict[str, Tuple[str, str, str, str]]:
    """Physical, strictly non-UI photographic/environmental scene plate descriptions per metaphor."""
    if style_key == "finance":
        return {
            # Casual 2D Cartoon Explainer Backdrops (ZERO photorealism, ZERO hardcoded persona!)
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
    """100% of Vox / Box scenes use full-bleed multi-plane 3D diorama worlds (zero floating void cutouts!)."""
    return _is_vox_family(style_key)


_VOX_VEHICLE_RE = re.compile(
    r"\b(?:car|cars|automobile|hatchback|sedan|suv|truck|trucks|bus|train|ship|vessel|plane|aircraft|"
    r"rocket|auto|rickshaw|tuk[\s-]?tuk|vehicle|motor|drive|driving|road|highway|"
    r"journey|ride|fleet|wheels?|locomotive|taxi|bike|motorcycle|voyage)\b|"
    r"कार|गाड़ी|गाडी|ट्रक|बस|ट्रेन|जहाज|विमान|सफर|सड़क|सडक|रोड|वाहन|पहिया|यात्रा",
    re.I,
)
_VOX_DARK_MOOD_RE = re.compile(
    r"\b(?:insult\w*|humiliat\w*|reject\w*|fail\w*|crash\w*|crisis|loss|losses|debt|trap|dark|night|"
    r"mock\w*|laugh\w*|struggle|scandal|collapse|war|threat|mistake|bankrupt|decline|betray\w*|shadow)\b|"
    r"अपमान|हार|नुकसान|फेल|मुश्किल|असफल|संकट|धोखा|अंधेरा|रात|दर्द|संघर्ष|मजाक|मज़ाक|खतरा|बर्बाद",
    re.I,
)
_VOX_COMEBACK_RE = re.compile(
    r"\b(?:comeback|revenge|acquir\w*|bought|buy|launch\w*|debut|revolution|transform\w*|shift|turn\w*|"
    r"triumph|victory|return|global|empire|breakthrough|rise|rising|expand\w*)\b|"
    r"वापसी|बदला|खरीद|लॉन्च|क्रांति|बदलाव|जीत|विजय|दुनिया|ग्लोबल|तुलना|साम्राज्य|उड़ान",
    re.I,
)


def _pick_vox_diorama_scene_mode(
    sc: Dict[str, Any],
    idx: int,
    vox_mode: str,
    prev_modes: Sequence[str],
) -> Tuple[str, Optional[str]]:
    """Return `(mode, mix_from)` for a Vox 3D diorama scene.

    - `white` / `dark` lock cleanly to the requested mode.
    - `mix` cycles emotionally and rhythmically across `white`, `dark`, and `mix`
      (avoiding >2 identical consecutive modes).
    """
    if vox_mode == "white":
        return "white", None
    if vox_mode == "dark":
        return "dark", None

    text = str(sc.get("text") or "")
    metaphor = str(sc.get("metaphor") or "")
    is_dark = bool(_VOX_DARK_MOOD_RE.search(text)) or metaphor in ("turning_point_paradox", "cashflow_trap")
    is_comeback = bool(_VOX_COMEBACK_RE.search(text)) or metaphor == "comparison_choice"

    if is_dark and not is_comeback:
        chosen = "dark"
        mix_from = None
    elif is_comeback:
        chosen = "mix"
        mix_from = "dark" if (prev_modes and prev_modes[-1] == "dark") else "white"
    elif idx == 0:
        chosen = "white"
        mix_from = None
    elif idx % 3 == 1:
        chosen = "mix"
        mix_from = "white"
    elif idx % 3 == 2:
        chosen = "dark"
        mix_from = None
    else:
        chosen = "white"
        mix_from = None

    # Never repeat the exact same mode more than 2 scenes in a row in `mix` mode
    if len(prev_modes) >= 2 and prev_modes[-1] == chosen and prev_modes[-2] == chosen:
        cycle = ("white", "mix", "dark")
        chosen = cycle[(cycle.index(chosen) + 1) % len(cycle)]
        mix_from = ("dark" if prev_modes[-1] == "dark" else "white") if chosen == "mix" else None

    return chosen, mix_from


def _vox_scene_mid_cue(text: str) -> Optional[str]:
    """Pick a clean mid-sentence spoken word (unique in line) for 0ms voice-locked diorama stops[].at."""
    words = _tokenize_preserve_numbers(text)
    n = len(words)
    if n < 4:
        return None
    low_words = [_PUNCT_ALL_RE.sub("", w).lower() for w in words]
    mid = n // 2
    candidates: List[int] = []
    for i in range(1, max(2, n - 1)):
        wn = low_words[i]
        if len(wn) < 2 or wn in _STOP_WORDS:
            continue
        if low_words.count(wn) != 1:
            continue
        candidates.append(i)
    if not candidates:
        return None
    best_i = min(candidates, key=lambda i: abs(i - mid))
    return _format_cue_token(words[best_i], for_edit=True)


_VOX_DIORAMA_MOVES: Tuple[str, ...] = (
    "dolly_in",
    "yaw_orbit",
    "road_pan",
    "pull_reveal",
    "low_sweep",
    "horizon_drift",
)


def _build_vox_diorama_stops(
    sc: Dict[str, Any],
    idx: int,
    move_override: Optional[str] = None,
    mid_cue_override: Optional[str] = None,
) -> Tuple[str, List[Dict[str, Any]]]:
    """Build voice-locked 3D camera choreography rotating across 6 distinct cinematic 3D moves:
    dolly_in, yaw_orbit, road_pan, pull_reveal, low_sweep, horizon_drift."""
    mid_cue = mid_cue_override if mid_cue_override is not None else _vox_scene_mid_cue(str(sc.get("text") or ""))
    move_kind = move_override or _VOX_DIORAMA_MOVES[idx % len(_VOX_DIORAMA_MOVES)]

    if move_kind == "dolly_in":
        mid_stop: Dict[str, Any] = {
            "x": 0.01, "y": 0.0, "z": 1.06, "yaw": 0.3, "pitch": 0.1,
            "hold": 0.06, "ease": "ae_ease",
        }
        stops = [
            {"t": 0.0, "x": -0.05, "y": 0.01, "z": 0.98, "yaw": -1.3, "pitch": 0.4, "ease": "ae_ease"},
            mid_stop,
            {"t": 1.0, "x": 0.05, "y": -0.01, "z": 1.13, "yaw": 1.5, "pitch": -0.3, "ease": "ae_ease"},
        ]
    elif move_kind == "yaw_orbit":
        mid_stop = {
            "x": 0.0, "y": -0.01, "z": 1.07, "yaw": 0.1, "pitch": 0.0,
            "hold": 0.06, "ease": "ae_ease",
        }
        stops = [
            {"t": 0.0, "x": 0.06, "y": 0.0, "z": 1.02, "yaw": -3.0, "pitch": 0.4, "ease": "ae_ease"},
            mid_stop,
            {"t": 1.0, "x": -0.06, "y": 0.0, "z": 1.11, "yaw": 3.0, "pitch": -0.4, "ease": "ae_ease"},
        ]
    elif move_kind in ("road_pan", "pan_2stop"):
        move_kind = "road_pan"
        mid_stop = {
            "x": 0.02, "y": -0.01, "z": 1.06, "yaw": 0.4, "pitch": 0.0,
            "hold": 0.08, "ease": "ae_ease",
        }
        stops = [
            {"t": 0.0, "x": -0.20, "y": 0.0, "z": 1.02, "yaw": -1.8, "pitch": 0.2, "hold": 0.05, "ease": "ae_ease"},
            mid_stop,
            {"t": 1.0, "x": 0.20, "y": 0.0, "z": 1.09, "yaw": 1.8, "pitch": -0.2, "ease": "ae_ease"},
        ]
    elif move_kind == "pull_reveal":
        mid_stop = {
            "x": 0.0, "y": 0.0, "z": 1.05, "yaw": 0.2, "pitch": 0.0,
            "hold": 0.06, "ease": "ae_ease",
        }
        stops = [
            {"t": 0.0, "x": 0.04, "y": -0.01, "z": 1.14, "yaw": 2.0, "pitch": -0.3, "ease": "ae_ease"},
            mid_stop,
            {"t": 1.0, "x": -0.04, "y": 0.01, "z": 0.97, "yaw": -1.6, "pitch": 0.3, "ease": "ae_ease"},
        ]
    elif move_kind == "low_sweep":
        mid_stop = {
            "x": 0.0, "y": 0.0, "z": 1.07, "yaw": -0.2, "pitch": 0.2,
            "hold": 0.06, "ease": "ae_ease",
        }
        stops = [
            {"t": 0.0, "x": 0.10, "y": 0.03, "z": 1.01, "yaw": 1.6, "pitch": 1.2, "ease": "ae_ease"},
            mid_stop,
            {"t": 1.0, "x": -0.10, "y": -0.02, "z": 1.12, "yaw": -1.8, "pitch": -0.8, "ease": "ae_ease"},
        ]
    else:  # horizon_drift
        move_kind = "horizon_drift"
        mid_stop = {
            "x": 0.0, "y": 0.0, "z": 1.05, "yaw": 0.0, "pitch": 0.0,
            "hold": 0.06, "ease": "ae_ease",
        }
        stops = [
            {"t": 0.0, "x": 0.16, "y": -0.01, "z": 1.01, "yaw": 1.4, "pitch": 0.2, "ease": "ae_ease"},
            mid_stop,
            {"t": 1.0, "x": -0.16, "y": 0.01, "z": 1.08, "yaw": -1.5, "pitch": -0.2, "ease": "ae_ease"},
        ]

    if mid_cue:
        mid_stop["at"] = mid_cue
    else:
        mid_stop["t"] = 0.54
    return move_kind, stops


def _describe_vox_landmark(
    sc: Dict[str, Any],
    idx: int,
    topic: str,
    sc_mode: str,
) -> Tuple[str, str, str, str]:
    """Return distinct, topic-agnostic photorealistic Nano Banana 3 `(subject, material, view, archetype)` for a diorama landmark."""
    text = str(sc.get("text") or "")
    ent = sc.get("entities") or {}
    place = (ent.get("places") or [""])[0]
    year = str(ent["years"][0]) if ent.get("years") else ""
    era_tag = f"{year}-era " if year else ""
    place_tag = f"in {place} " if place else ""
    lit_tag = (
        "moody twilight amber-teal rim light"
        if sc_mode == "dark"
        else ("warm sunlit editorial daylight" if sc_mode == "white" else "golden-hour dramatic contrast daylight")
    )

    if re.search(r"steel|स्टील|furnace|factory|plant|कारखाना|प्लांट|mill|workshop|foundry|mine|industrial|industry", text, re.I):
        return (
            f"Photorealistic {era_tag}historic industrial steelworks and foundry complex {place_tag}with weathered red-brick smokestacks, riveted iron blast furnaces, and steel-truss workshop roofs",
            f"authentic aged brickwork, patinated iron steel plating, and industrial concrete micro-texture under {lit_tag}, isolated cleanly on pure chroma-key magenta #FF00FF with zero cast shadow",
            f"straight-on wide architectural diorama elevation #{idx + 1}, flat bottom edge ready for ground contact shadow",
            f"landmark_industrial_{idx}",
        )
    if re.search(r"chairman|चेयरमैन|headquarters|house|हाउस|मुख्यालय|palace|महल|parliament|bank|court|colonial|heritage|empire|fort|किला", text, re.I):
        return (
            f"Photorealistic {era_tag}grand carved sandstone heritage institutional headquarters facade {place_tag}with classical arched porticoes, stone balustrade balconies, and weathered teak doors",
            f"tactile hand-carved warm sandstone masonry, weathered granite plinth, and aged brass cornice fixtures under {lit_tag}, isolated cleanly on pure chroma-key magenta #FF00FF with zero cast shadow",
            f"orthographic museum-grade front three-quarter architectural elevation #{idx + 1} with clean base silhouette",
            f"landmark_heritage_hq_{idx}",
        )
    if re.search(r"car|cars|automobile|showroom|assembly|launch|लॉन्च|motor|auto|hatchback|vehicle|कार|गाड़ी|गाडी|वाहन", text, re.I):
        return (
            f"Photorealistic {era_tag}modern engineering assembly pavilion and exhibition hall {place_tag}with sweeping brushed-steel roof trusses and expansive glass curtain bays",
            f"brushed architectural aluminum, reflective structural glazing, and precision concrete apron under {lit_tag}, isolated cleanly on pure chroma-key magenta #FF00FF with zero cast shadow",
            f"three-quarter wide industrial pavilion elevation #{idx + 1} with crisp geometric edges",
            f"landmark_engineering_hall_{idx}",
        )
    if re.search(r"wall\s*street|skyscraper|corporate|boardroom|metropolis|finance|stock|market|tower|america|अमेरिका|detroit|डेट्रॉइट|new\s*york|meeting|deal", text, re.I):
        return (
            f"Photorealistic {era_tag}imposing modernist glass-and-granite corporate skyscraper headquarters {place_tag}with towering vertical steel mullions and dramatic recessed entrance plaza",
            f"dark smoked architectural glass, honed charcoal granite, and brushed steel fins under {lit_tag}, isolated cleanly on pure chroma-key magenta #FF00FF with zero cast shadow",
            f"dramatic low-angle architectural tower facade #{idx + 1} cropped cleanly at ground plinth",
            f"landmark_corporate_tower_{idx}",
        )
    if re.search(r"space|rocket|satellite|science|lab|research|technology|ai|chip|quantum|computer|विज्ञान|अंतरिक्ष|रॉकेट|लैब", text, re.I):
        return (
            f"Photorealistic {era_tag}monumental concrete-and-steel research observatory and launch gantry facility {place_tag}with parabolic dish dome and precision structural steelwork",
            f"raw architectural concrete, brushed titanium panels, and optical glass dome segments under {lit_tag}, isolated cleanly on pure chroma-key magenta #FF00FF with zero cast shadow",
            f"wide precision architectural elevation #{idx + 1} grounded cleanly at base",
            f"landmark_science_facility_{idx}",
        )
    if re.search(r"comeback|वापसी|britain|uk|london|लंदन|europe|global|takeover|acquir|खरीद|victory|जीत|triumph", text, re.I):
        return (
            f"Photorealistic {era_tag}iconic European red-brick and curved-glass flagship grand hall {place_tag}with arched ironwork clerestory windows and stone triumphal gateway",
            f"rich weathered red brickwork, honed limestone arches, and dark wrought iron under {lit_tag}, isolated cleanly on pure chroma-key magenta #FF00FF with zero cast shadow",
            f"balanced symmetrical three-quarter architectural landmark elevation #{idx + 1} grounded cleanly at base",
            f"landmark_global_hall_{idx}",
        )
    if re.search(r"legacy|विरासत|future|भविष्य|memorial|trust|inspiration|प्रेरणा|hospital|university|campus|museum|school|college", text, re.I):
        return (
            f"Photorealistic {era_tag}timeless carved marble and sandstone civic memorial pavilion {place_tag}with stepped courtyard terrace, classical colonnade, and warm sunlit archways",
            f"warm honed cream limestone, finely dressed marble columns, and patinated bronze accents under {lit_tag}, isolated cleanly on pure chroma-key magenta #FF00FF with zero cast shadow",
            f"serene wide architectural courtyard facade elevation #{idx + 1} with crisp silhouette",
            f"landmark_legacy_pavilion_{idx}",
        )

    fallback_landmarks = [
        ("historic stone clock-tower gateway and timber-arched civic facade", "weathered limestone masonry and aged copper cupola"),
        ("grand iron-truss railway terminus arch and vaulted glass train shed", "riveted dark cast iron, aged brick, and clear glass panes"),
        ("classic waterfront trading warehouse and stone harbor quay building", "sun-worn coastal sandstone, weathered shutters, and heavy timber lintels"),
        ("neoclassical marble financial exchange portico with fluted stone columns", "honed cream marble and patinated bronze cornice trim"),
        ("ornate domed observatory hall and carved stone rotunda courtyard", "textured travertine stone and oxidized copper dome panels"),
        ("bustling historic boulevard arcade with arched merchant facade and stone parapet", "aged lime plaster, carved stone trim, and wrought-iron balconies"),
    ]
    base_subj, base_mat = fallback_landmarks[idx % len(fallback_landmarks)]
    clean_ctx = _truncate_words(_strip_ui_widget_terms(sc.get("minimal_anchor") or topic), 28)
    return (
        f"Photorealistic {era_tag}{base_subj} {place_tag}anchored to '{clean_ctx}'",
        f"{base_mat} under {lit_tag}, isolated cleanly on pure chroma-key magenta #FF00FF with zero cast shadow",
        f"crisp orthographic architectural diorama elevation #{idx + 1} with clean horizontal base",
        f"landmark_arch_{idx}",
    )


_VOX_CHAR_PROMPT_RULE = (
    "full waist-up editorial documentary portrait, BOTH shoulders and upper arms fully inside frame "
    "with generous empty margin on left, right, and top (ZERO cropped edges), isolated on pure flat "
    "#FF00FF chroma magenta background, cinematic lighting, ZERO white halo, ZERO rembg cutout look"
)


def _describe_vox_hero(
    sc: Dict[str, Any],
    idx: int,
    topic: str,
    sc_mode: str,
) -> Tuple[str, str, str, str, bool]:
    """Return distinct, topic-agnostic photorealistic Nano Banana 3 `(subject, material, view, archetype, is_vehicle)` for hero layer."""
    text = str(sc.get("text") or "")
    ent = sc.get("entities") or {}
    year = str(ent["years"][0]) if ent.get("years") else ""
    era_tag = f"{year}-era " if year else ""
    lit_tag = (
        "moody amber-teal cinema key light"
        if sc_mode == "dark"
        else ("crisp natural museum editorial daylight" if sc_mode == "white" else "warm directional golden-hour key light")
    )
    is_vehicle = bool(_VOX_VEHICLE_RE.search(text))

    if is_vehicle:
        if re.search(r"luxury|global|acquir|comeback|वापसी|खरीद|suv|saloon|sedan", text, re.I):
            v_desc = "flagship dark-green luxury grand tourer saloon with gleaming chrome trim and spoked alloy wheels, zero brand text"
            v_mat = "deep lacquered metallic bodywork, polished chrome grille, and detailed rubber tires"
        elif re.search(r"launch|लॉन्च|hatchback|compact|city|modern|car|कार", text, re.I):
            v_desc = "period-accurate compact silver-champagne 5-door passenger hatchback automobile in clean aerodynamic profile, zero brand text"
            v_mat = "authentic automotive metallic paint reflection, rubber tires, and tinted glass"
        elif re.search(r"train|locomotive|railway|ट्रेन", text, re.I):
            v_desc = "weathered riveted steel railway locomotive engine with brass headlamps and iron cowcatcher, zero readable markings"
            v_mat = "oiled cast iron, weathered painted steel, and patinated brass hardware"
        elif re.search(r"ship|vessel|harbor|port|जहाज", text, re.I):
            v_desc = "historic steel-hulled cargo merchant steamship with weathered funnels and rigging, zero text"
            v_mat = "salt-weathered painted hull steel, timber deck rails, and oxidized brass"
        elif re.search(r"plane|aircraft|rocket|विमान|रॉकेट", text, re.I):
            v_desc = "brushed-aluminum classic fuselage aircraft in sleek side profile with metallic wings, zero markings"
            v_mat = "riveted bare aerospace aluminum and clear cockpit glazing"
        else:
            v_desc = "classic weathered steel transport vehicle in period-accurate documentary finish with authentic surface patina, zero readable text"
            v_mat = "weathered painted sheet metal, brushed chrome bumpers, and rubber tires"
        return (
            f"Photorealistic {era_tag}{v_desc}",
            f"{v_mat} under {lit_tag}, isolated cleanly on pure chroma-key magenta #FF00FF with zero cast shadow",
            f"clean low-angle side three-quarter moving vehicle profile facing right with generous empty margin on all sides (beat #{idx + 1})",
            f"hero_vehicle_{idx}",
            True,
        )
    if re.search(r"steel|स्टील|furnace|worker|shop\s*floor|कारखाना|इंजीनियर|engineer|builder|factory|scientist|वैज्ञानिक", text, re.I):
        return (
            f"Photorealistic {era_tag}focused young industrial engineer in rolled-sleeve cotton work shirt holding a rolled architectural blueprint cylinder; {_VOX_CHAR_PROMPT_RULE}",
            f"natural woven cotton fabric, worn paper blueprint roll, and realistic editorial documentary photography under {lit_tag}, isolated on pure flat #FF00FF chroma magenta background, ZERO white halo, ZERO rembg cutout look",
            f"full waist-up editorial documentary portrait #{idx + 1} facing slightly right, BOTH shoulders and upper arms fully inside frame with generous empty margin on left, right, and top",
            f"hero_engineer_{idx}",
            False,
        )
    if re.search(
        r"chairman|चेयरमैन|leader|founder|ceo|executive|president|king|minister|visionary|industrialist|tycoon|"
        r"entrepreneur|inventor|pioneer|billionaire|millionaire|architect|director|mentor|professor|doctor|author|"
        r"man|woman|person|hero|legend|नेता|संस्थापक|अध्यक्ष|आदमी|शख्स|कहानी|व्यक्ति|महिला|उद्योगपति|दिग्गज",
        text,
        re.I,
    ):
        pose_variants = [
            "distinguished senior leader in tailored charcoal wool suit, crisp white shirt, and subtle spectacles in calm dignified posture",
            "composed visionary executive in classic dark navy tailored blazer holding a leather portfolio folder, resolute calm expression",
            "dignified statesman figure in crisp double-breasted slate suit poised at three-quarter angle looking forward with quiet determination",
        ]
        p_desc = pose_variants[idx % len(pose_variants)]
        return (
            f"Photorealistic {era_tag}{p_desc}; {_VOX_CHAR_PROMPT_RULE}",
            f"authentic medium-format editorial portrait photography, fine wool tailoring texture, and realistic natural lighting under {lit_tag}, isolated on pure flat #FF00FF chroma magenta background, ZERO white halo, ZERO rembg cutout look",
            f"full waist-up editorial documentary portrait #{idx + 1}, BOTH shoulders and upper arms fully inside frame with generous empty margin on left, right, and top",
            f"hero_portrait_{idx}",
            False,
        )

    fallback_heroes = [
        ("weathered antique brass maritime compass and stitched leather travel folio on a timber plinth", "patinated solid brass and aged saddle leather"),
        ("classic silver-gelatin documentary press camera on a wooden tripod stand", "brushed black-enamel metal, optical glass lens, and mahogany wood"),
        ("precision cast-bronze architectural scale model resting on an archival stone pedestal", "oxidized bronze patina and honed limestone base"),
        ("vintage cloth-bound archival ledger stack tied with crimson cotton ribbon and brass wax seal", "textured rag paper edges, linen binding, and matte crimson wax"),
        ("sculpted brushed-brass balance scale holding stone counterweights in quiet equilibrium", "machined antique brass and matte river stone"),
        ("polished steel and glass industrial precision turbine gear assembly on a workshop stand", "machined steel micro-grain and subtle oil patina"),
    ]
    h_subj, h_mat = fallback_heroes[idx % len(fallback_heroes)]
    clean_ctx = _truncate_words(_strip_ui_widget_terms(sc.get("minimal_anchor") or topic), 24)
    return (
        f"Photorealistic {era_tag}{h_subj} symbolizing '{clean_ctx}'",
        f"{h_mat} photographed in crisp museum editorial clarity under {lit_tag}, isolated cleanly on pure chroma-key magenta #FF00FF with zero cast shadow",
        f"grounded three-quarter diorama foreground subject #{idx + 1} with crisp silhouette and generous empty margin",
        f"hero_artifact_{idx}",
        False,
    )


def _compile_vox_diorama_shots(
    analysis: Dict[str, Any],
    style_key: str,
    vox_mode: str,
    aspect: str,
    topic: str,
    profile: Dict[str, Any],
    _add_shot: Any,
) -> None:
    """Compile 100% full-bleed multi-plane 3D diorama worlds for EVERY scene in a Vox / Box project (V4.6).

    Enforces Old-Class Cinema Psychological Real-World Scale & Ground Math (`ground_plane: "auto"`):
      1. `procedural_clouds` (`z: 0.22`, `h: 0.30`, `drift_vx: 0.022`)
      2. Shared panoramic misted horizon/skyline (`z: 0.40`, `y: 0.78`, `h: 0.60`, `tile_x: True`, `ground_fade: True`)
      3. Towering monumental building/landmark (`z: 0.68`, `y: 0.90`, `h: 0.80-0.86`, `role: "monument"`, `ground_shadow: True`)
      4. Optional weathered place signboard (`z: 0.84`, `x: -0.34`, `y: 0.91`, `h: 0.26`, `ground_shadow: True`, `sway_deg: 0.7`)
      5. Grounded hero subject:
           - Vehicle: `z: 0.96`, `y: 0.92`, `h: 0.30`, `role: "vehicle"`, `auto_wheel: True`, `move_x`, `bob_px: 1.8`
           - Character portrait: `z: 1.00`, `y: 1.00`, `h: 0.60`, `x: ±0.24`, `role: "character"`, `hero: True`, `ground_shadow: True`
           - Documentary artifact: `z: 0.98`, `y: 0.92`, `h: 0.36`, `x: ±0.22`, `role: "prop"`, `hero: True`, `ground_shadow: True`
      6. Shared foreground optical bokeh framing (`z: 1.48`, `y: 0.99`, `h: 0.62`, `x: ±0.46`, `blur: 2.6`, `sway_deg: 1.5`)
    """
    scenes = analysis.get("scenes") or []
    if not scenes:
        return
    clean_t = _truncate_words(topic or analysis.get("topic") or "documentary world", 42)
    first_sc = scenes[0]
    n_scenes = len(scenes)
    is_long_video = n_scenes > 24

    # 1. Assign emotional/rhythmic per-scene diorama modes first so we only emit horizons actually used (0% orphans!)
    prev_modes: List[str] = []
    scene_modes: List[Tuple[str, Optional[str]]] = []
    for idx, sc in enumerate(scenes):
        sm, mix_from = _pick_vox_diorama_scene_mode(sc, idx, vox_mode, prev_modes)
        prev_modes.append(sm)
        scene_modes.append((sm, mix_from))

    uses_day_horizon = any(sm in ("white", "mix") for sm, _ in scene_modes)
    uses_night_horizon = any(sm == "dark" for sm, _ in scene_modes)

    # 2. Emit lean shared panoramic horizons (`z: 0.40`, `tile_x: True`, `ground_fade: True`)
    if uses_day_horizon:
        _add_shot({
            "name": "diorama_horizon_day",
            "kind": "asset",
            "ref": "STYLE_REF",
            "subject": (
                f"Panoramic sunlit misted distant skyline and layered atmospheric mountain-and-city horizon ridge "
                f"for '{clean_t}', soft warm golden-teal aerial perspective fading cleanly into mist at the lower base"
            ),
            "material": (
                "photorealistic matte-painting panoramic horizon strip with soft atmospheric haze, "
                "isolated cleanly on pure chroma-key magenta #FF00FF with seamless horizontal edges"
            ),
            "view": "ultra-wide orthographic panoramic horizon silhouette suitable for seamless horizontal tiling",
            "condition": "soft distant aerial perspective matching STYLE_REF, zero foreground objects, zero text",
            "archetype": "diorama_horizon_day",
            "diorama": True,
            "vox_mode": "white",
            "reusable": True,
            "line": first_sc["line"],
            "cue": first_sc["cue"],
            "nano_banana": {
                "model": "Nano Banana 3",
                "thinking_level": "High",
                "resolution": "2k",
                "aspect_ratio": "16:9",
            },
        })

    if uses_night_horizon:
        first_dark_sc = next((sc for sc, (sm, _) in zip(scenes, scene_modes) if sm == "dark"), first_sc)
        _add_shot({
            "name": "diorama_horizon_night",
            "kind": "asset",
            "ref": "STYLE_REF",
            "subject": (
                f"Panoramic twilight obsidian metropolitan skyline and misty distant industrial ridges "
                f"for '{clean_t}' with tiny warm amber distant window glints and cool midnight-teal atmospheric fog"
            ),
            "material": (
                "photorealistic low-key nocturnal matte-painting skyline horizon strip, "
                "isolated cleanly on pure chroma-key magenta #FF00FF with seamless horizontal edges"
            ),
            "view": "ultra-wide orthographic nocturnal horizon ridge suitable for seamless horizontal tiling",
            "condition": "moody obsidian-teal aerial depth matching STYLE_REF, zero foreground clutter, zero text",
            "archetype": "diorama_horizon_night",
            "diorama": True,
            "vox_mode": "dark",
            "reusable": True,
            "line": first_dark_sc["line"],
            "cue": first_dark_sc["cue"],
            "nano_banana": {
                "model": "Nano Banana 3",
                "thinking_level": "High",
                "resolution": "2k",
                "aspect_ratio": "16:9",
            },
        })

    # 3. Emit lean shared foreground optical bokeh framing assets (`z: 1.48`, `blur: 2.6`, `sway_deg: 1.5`)
    _add_shot({
        "name": "diorama_fg_foliage",
        "kind": "asset",
        "ref": "STYLE_REF",
        "subject": "Photorealistic overhanging botanical banyan and tropical tree branch foliage cluster for 3D foreground depth framing",
        "material": "natural sunlit translucent green leaves and textured dark bark twigs, isolated cleanly on pure chroma-key magenta #FF00FF",
        "view": "close-up foreground side framing silhouette entering cleanly from frame edge",
        "condition": "razor-clean organic leaf silhouette ready for optical bokeh blur matching STYLE_REF",
        "archetype": "diorama_fg_foliage",
        "diorama": True,
        "vox_mode": vox_mode,
        "reusable": True,
        "line": first_sc["line"],
        "cue": first_sc["cue"],
        "nano_banana": {
            "model": "Nano Banana 3",
            "thinking_level": "Medium",
            "resolution": "1k",
            "aspect_ratio": "1:1",
        },
    })
    if n_scenes >= 2:
        sec_sc = scenes[1]
        _add_shot({
            "name": "diorama_fg_pillar",
            "kind": "asset",
            "ref": "STYLE_REF",
            "subject": "Photorealistic weathered carved sandstone architectural archway edge and vintage wrought-iron streetlamp bracket for foreground framing",
            "material": "aged carved stone masonry and dark oxidized ironwork, isolated cleanly on pure chroma-key magenta #FF00FF",
            "view": "close-up vertical foreground architectural framing silhouette at frame edge",
            "condition": "crisp physical edge detail ready for foreground optical bokeh blur matching STYLE_REF",
            "archetype": "diorama_fg_pillar",
            "diorama": True,
            "vox_mode": vox_mode,
            "reusable": True,
            "line": sec_sc["line"],
            "cue": sec_sc["cue"],
            "nano_banana": {
                "model": "Nano Banana 3",
                "thinking_level": "Medium",
                "resolution": "1k",
                "aspect_ratio": "3:4",
            },
        })

    # 4. Build full 6-layer multi-plane `diorama_3d` world for EVERY SINGLE SCENE (100% coverage!)
    last_landmark_name = ""
    prev_fg_side = 1      # flips cleanly -1 (+0.24 hero / -0.46 fg) <-> +1 (-0.24 hero / +0.46 fg)
    for idx, (sc, (sc_mode, mix_from)) in enumerate(zip(scenes, scene_modes)):
        lid = sc["line"]
        ent = sc.get("entities") or {}
        places = ent.get("places") or []
        years = ent.get("years") or []
        move_kind, stops = _build_vox_diorama_stops(sc, idx)
        is_pan = move_kind in ("road_pan", "horizon_drift", "pan_2stop")

        # Layer 2: shared panoramic misted horizon/skyline
        horizon_name = "diorama_horizon_night" if sc_mode == "dark" else "diorama_horizon_day"

        # Layer 3: grounded iconic building / landmark (for very long >24-scene videos, gently share across 2-scene beats)
        if is_long_video and idx % 2 == 1 and last_landmark_name:
            landmark_name = last_landmark_name
        else:
            landmark_name = f"diorama_s{lid}_landmark"
            lm_subj, lm_mat, lm_view, lm_arch = _describe_vox_landmark(sc, idx, clean_t, sc_mode)
            _add_shot({
                "name": landmark_name,
                "kind": "asset",
                "ref": "STYLE_REF",
                "subject": lm_subj,
                "material": lm_mat,
                "view": lm_view,
                "condition": f"photorealistic architectural museum diorama detail matching STYLE_REF ({sc_mode} mode)",
                "archetype": lm_arch,
                "diorama": True,
                "vox_mode": sc_mode,
                "line": lid,
                "cue": sc["cue"],
                "nano_banana": {
                    "model": "Nano Banana 3",
                    "thinking_level": "High" if (idx == 0 or sc.get("signature_hero_beat")) else "Medium",
                    "resolution": "2k" if (idx == 0 or sc.get("signature_hero_beat")) else "1k",
                    "aspect_ratio": "16:9",
                },
            })
            last_landmark_name = landmark_name

        # Layer 4 (optional): weathered place/year signboard when scene mentions a place or year
        sign_name: Optional[str] = None
        if places or years:
            sign_name = f"diorama_s{lid}_sign"
            sign_target = " · ".join(
                [p for p in places[:1] if p] + ([str(years[0])] if years else [])
            ) or str(sc.get("minimal_anchor") or lid)
            sign_styles = (
                "weathered enameled steel roadside milestone signboard mounted on a rusted iron post",
                "aged painted timber directional street signpost with riveted iron brackets and peeling vintage paint",
                "carved colonial stone kilometer milestone pillar with weathered weathered bronze plaque mount",
            )
            sign_style = sign_styles[idx % len(sign_styles)]
            _add_shot({
                "name": sign_name,
                "kind": "asset",
                "ref": "STYLE_REF",
                "subject": f"Photorealistic {sign_style} evoking the historic milestone of {sign_target} (clean weathered surface patina, no gibberish text)",
                "material": (
                    f"authentic aged metal, stone, and weathered timber texture matching STYLE_REF ({sc_mode} lighting), "
                    "isolated cleanly on pure chroma-key magenta #FF00FF with zero cast shadow"
                ),
                "view": f"straight-on three-quarter upright signboard post view #{idx + 1} with clean bottom post base",
                "condition": "tactile weathered documentary prop patina, zero cartoon outline",
                "archetype": f"diorama_signboard_{idx}",
                "diorama": True,
                "vox_mode": sc_mode,
                "line": lid,
                "cue": sc["cue"],
                "nano_banana": {
                    "model": "Nano Banana 3",
                    "thinking_level": "Medium",
                    "resolution": "1k",
                    "aspect_ratio": "3:4",
                },
            })

        # Layer 5: grounded hero subject / vehicle / character portrait (`z: 0.96..1.00`)
        hero_name = f"diorama_s{lid}_hero"
        h_subj, h_mat, h_view, h_arch, is_vehicle = _describe_vox_hero(sc, idx, clean_t, sc_mode)
        is_character = (not is_vehicle) and h_arch.startswith(("hero_portrait_", "hero_engineer_"))
        hero_cond = (
            f"{_VOX_CHAR_PROMPT_RULE}; matching STYLE_REF ({sc_mode} mode)"
            if is_character
            else f"ultra-detailed photorealistic documentary foreground hero matching STYLE_REF ({sc_mode} mode)"
        )
        _add_shot({
            "name": hero_name,
            "kind": "asset",
            "ref": "STYLE_REF",
            "subject": h_subj,
            "material": h_mat,
            "view": h_view,
            "condition": hero_cond,
            "archetype": h_arch,
            "diorama": True,
            "vox_mode": sc_mode,
            "line": lid,
            "cue": sc["cue"],
            "nano_banana": {
                "model": "Nano Banana 3",
                "thinking_level": "High" if (idx == 0 or is_vehicle or is_character or sc.get("signature_hero_beat")) else "Medium",
                "resolution": "2k" if (idx == 0 or is_vehicle or is_character) else "1k",
                "aspect_ratio": "4:3" if is_vehicle else "3:4",
            },
        })

        # Layer 6: shared foreground optical bokeh framing (`z: 1.48`, `h: 0.62`, `y: 0.99`, `x: ±0.46`)
        # Strictly alternate foreground side (-0.46 vs +0.46) and hero Rule-of-Thirds side (+0.24 vs -0.24 vs center vehicle)
        fg_side = -prev_fg_side
        prev_fg_side = fg_side
        hero_side = -fg_side
        fg_name = "diorama_fg_pillar" if (n_scenes >= 2 and idx % 2 == 1) else "diorama_fg_foliage"
        char_x = round(0.24 * hero_side, 2)
        fg_x = round(0.46 * fg_side, 2)
        sign_x = round(-0.34 * hero_side, 2)
        if is_character:
            lm_x = round(-0.05 * hero_side, 2)
        elif is_vehicle:
            lm_x = 0.10 if move_kind == "road_pan" else (-0.10 if move_kind == "horizon_drift" else round(-0.04 * hero_side, 2))
        else:
            lm_x = round(-0.05 * hero_side, 2)
        monument_h = (0.84, 0.82, 0.86, 0.82)[idx % 4]

        layers: List[Dict[str, Any]] = [
            {"src": "procedural_clouds", "z": 0.22, "drift_vx": 0.022, "y": 0.22, "h": 0.30},
            {
                "src": horizon_name,
                "z": 0.40,
                "x": 0.0,
                "y": 0.78,
                "h": 0.60,
                "tile_x": True,
                "tile": True,
                "ground_fade": True,
                "grade": "match_mode",
            },
            {
                "src": landmark_name,
                "z": 0.68,
                "x": lm_x,
                "y": 0.90,
                "h": monument_h,
                "role": "monument",
                "ground_shadow": True,
                "grade": "match_mode",
            },
        ]
        if sign_name:
            layers.append({
                "src": sign_name,
                "z": 0.84,
                "x": sign_x,
                "y": 0.91,
                "h": 0.26,
                "ground_shadow": True,
                "sway_deg": 0.7,
                "grade": "match_mode",
            })

        if is_vehicle:
            veh_move = [-0.18, 0.16] if hero_side > 0 else [0.16, -0.18]
            hero_layer: Dict[str, Any] = {
                "src": hero_name,
                "z": 0.96,
                "x": "track" if is_pan else 0.0,
                "y": 0.92,
                "h": 0.30,
                "role": "vehicle",
                "hero": True,
                "ground_shadow": True,
                "auto_wheel": True,
                "move_x": veh_move,
                "bob_px": 1.8,
                "bob_hz": 3.0,
                "grade": "match_mode",
            }
        elif is_character:
            hero_layer = {
                "src": hero_name,
                "z": 1.00,
                "x": char_x,
                "y": 1.00,
                "h": 0.60,
                "role": "character",
                "hero": True,
                "ground_shadow": True,
                "grade": "match_mode",
            }
        else:
            prop_x = round(0.22 * hero_side, 2)
            hero_layer = {
                "src": hero_name,
                "z": 0.98,
                "x": prop_x,
                "y": 0.92,
                "h": 0.36,
                "role": "prop",
                "hero": True,
                "ground_shadow": True,
                "grade": "match_mode",
            }
        layers.append(hero_layer)

        layers.append({
            "src": fg_name,
            "z": 1.48,
            "x": fg_x,
            "y": 0.99,
            "h": 0.62,
            "blur": 2.6,
            "sway_deg": 1.5,
            "grade": "match_mode",
        })

        d3_cfg: Dict[str, Any] = {
            "enabled": True,
            "diorama": True,
            "mode": sc_mode,
            "ground_plane": "auto",
            "horizon_y": 0.74,
            "camera_move": move_kind,
            "stops": stops,
            "layers": layers,
        }
        if sc_mode == "mix":
            d3_cfg["mix_at"] = 0.50
            d3_cfg["mix_span"] = 0.28
            if mix_from == "dark":
                d3_cfg["mix_from"] = "dark"
                d3_cfg["mix_reverse"] = True
        sc["diorama_3d"] = d3_cfg


def _extract_script_protagonist(analysis: Dict[str, Any], topic: str) -> Dict[str, str]:
    """Derive protagonist identity dynamically from the user's actual script (ZERO hardcoded persona!)."""
    all_text = " ".join(str(s.get("text") or "") for s in (analysis.get("scenes") or [])[:12])
    low = all_text.lower()
    # Look for a capitalized human first name near action verbs (excluding common sentence starters / months / places)
    stop_names = {
        "the", "every", "when", "then", "after", "before", "inside", "outside", "behind", "because",
        "money", "time", "wealth", "finance", "bank", "market", "india", "london", "america", "tokyo",
        "january", "february", "march", "april", "may", "june", "july", "august", "september",
        "october", "november", "december", "monday", "tuesday", "wednesday", "thursday", "friday",
        "saturday", "sunday", "year", "years", "month", "months", "day", "days", "one", "two", "three",
        "four", "five", "ten", "first", "second", "third", "today", "now", "here", "there", "most",
        "many", "some", "your", "their", "this", "that", "these", "those", "how", "why", "what", "who",
        "out", "from", "with", "into", "over", "under", "still", "never", "always", "quiet", "same",
        "project", "boss", "home", "loan", "medical", "bills", "salary", "income", "rich", "poor",
    }
    found_name = ""
    for m in re.finditer(r"\b([A-Z][a-z]{2,14})\b", all_text):
        cand = m.group(1)
        if cand.lower() not in stop_names:
            found_name = cand
            break

    # Infer gender/role cues strictly from what the script actually says
    she_hits = len(re.findall(r"\b(?:she|her|hers|woman|girl|mother|mom|sister|daughter|wife|female)\b", low))
    he_hits = len(re.findall(r"\b(?:he|him|his|man|boy|father|dad|brother|son|husband|male)\b", low))
    pronoun_desc = "young woman" if she_hits > he_hits else ("young man" if he_hits > she_hits else "relatable modern adult protagonist")

    role_hints = []
    role_patterns = [
        (r"\b(?:bakery|baker|chef|cafe|coffee|kitchen|restaurant)\b", "artisan cafe/bakery entrepreneur wearing a clean apron over casual modern attire"),
        (r"\b(?:student|college|university|exam|campus|dorm)\b", "ambitious college student in neat everyday casual jacket and backpack"),
        (r"\b(?:founder|startup|coder|developer|engineer|tech|app)\b", "focused modern startup builder in smart-casual hoodie or rolled-sleeve shirt"),
        (r"\b(?:shop|store|merchant|vendor|business|owner)\b", "grounded small-business owner in clean everyday smart-casual attire"),
        (r"\b(?:office|desk|commute|metro|salary|boss|employee|job|corporate|work)\b", "grounded modern office worker in crisp rolled-sleeve button-down shirt and neat trousers"),
        (r"\b(?:investor|trader|analyst|wealth|advisor)\b", "composed sharp financial thinker in structured minimalist jacket and crisp collar"),
        (r"\b(?:freelance|creator|designer|writer|remote)\b", "modern independent creative worker in relaxed structured knitwear"),
    ]
    for pat, desc in role_patterns:
        if re.search(pat, low):
            role_hints.append(desc)
            break

    role_str = role_hints[0] if role_hints else f"{pronoun_desc} in grounded, relatable everyday modern attire matching the story"
    who_label = f"{found_name} ({role_str})" if found_name else role_str
    clean_topic = _truncate_words(topic or analysis.get("topic") or "the story", 36)
    dna = (
        f"Consistent protagonist design for {who_label} in '{clean_topic}': identical face structure, hairstyle, "
        "skin tone, expressive eyes, and signature outfit across every single shot; feature-grade 2D cel-shaded "
        "webtoon/anime narrative cartoon craft with crisp 2.5px dark charcoal ink outlines (#18181B), rich multi-tone "
        "cel shading, natural clothing folds, grounded serious expression, zero goofy slapstick comedy"
    )
    return {
        "id": "CHAR_01",
        "name": found_name or "Protagonist",
        "role": role_str,
        "dna": dna,
        "dna_fingerprint": hashlib.sha1(dna.encode("utf-8")).hexdigest()[:12],
    }


def compile_shots(
    analysis: Dict[str, Any],
    style: str = "finance",
    aspect: str = "16:9",
    topic: str = "",
    mode: Optional[str] = None,
    user_character: str = "",
    archetype: str = "",
    project_dir: Optional[Union[str, Path]] = None,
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

    # 0. UNIVERSAL Phase-1 Master Consistency Anchors (`STYLE_REF` + dynamic script-derived `CHAR_01`)
    # Applies across ALL 6 official styles so 5-20+ minute videos NEVER lose art style or character identity!
    has_finance_story = (
        style_key == "finance"
        and any(sc.get("finance_mode") == "story" for sc in analysis["scenes"])
    )
    has_character_story = bool(
        has_finance_story
        or style_key in ("stickman", "doodle", "arcade", "noir")
        or hero_info.get("enabled")
    )
    finance_protagonist: Optional[Dict[str, str]] = None
    first_sc = analysis["scenes"][0] if analysis["scenes"] else {"line": "01", "cue": "opening", "text": ""}
    clean_t = _truncate_words(topic or analysis.get("topic") or "visual documentary story", 48)
    _style_ref_shot: Dict[str, Any] = {
        "name": "STYLE_REF",
        "kind": "scene",
        "ref_type": "style",
        "narrative_mode": "story" if has_character_story else "explain",
        "story_scene": has_character_story,
        "subject": (
            f"Photorealistic 35mm anamorphic feature-film documentary master frame establishing the exact chiaroscuro "
            f"color grade (deep crushed obsidian shadows, cold desaturated teal lowlights, warm practical amber "
            f"highlights, 35mm Kodak film grain) for '{clean_t}' (zero text, zero captions, zero cartoon)"
            if style_key == "noir"
            else (
                f"Master visual style reference frame establishing the exact {style_key} aesthetic, "
                f"lighting palette, ink/material craft ({profile['medium']}), and rich layered environmental "
                f"depth for '{clean_t}' (zero text, zero captions)"
            )
        ),
        "location": f"establishing visual world for {clean_t}",
        "lighting": profile["lighting"],
        "palette": profile["palette"],
        "mood": "tense, cinematic, feature-film prestige documentary master grade" if style_key == "noir" else "deep, emotionally gripping, cohesive, studio-grade master style lock",
        "composition": "balanced wide 35mm anamorphic master frame showcasing full lighting and tonal depth" if style_key == "noir" else "balanced wide cinematic master frame showcasing full color palette and visual craft",
        "focal": "35mm anamorphic lens character, film grain, and locked chiaroscuro palette" if style_key == "noir" else "consistent line weight, texture, lighting, and locked color harmony",
        "line": first_sc["line"],
        "cue": first_sc["cue"],
        "density": "LOW",
        "nano_banana": {
            "model": "Nano Banana 3",
            "thinking_level": "High",
            "resolution": "2k",
            "aspect_ratio": aspect,
        },
    }
    if _is_vox_family(style_key):
        _style_ref_shot["vox_mode"] = vox_mode
    _add_shot(_style_ref_shot)

    designed_cast: List[Dict[str, Any]] = []
    if has_character_story:
        finance_protagonist = _extract_script_protagonist(analysis, clean_t)
        if style_key == "noir":
            who_noir = finance_protagonist["name"] if finance_protagonist["name"] != "Protagonist" else "central enigmatic figure"
            noir_dna = (
                f"Photorealistic 35mm film portrait of {who_noir} ({finance_protagonist['role']}) in '{clean_t}': "
                "identical facial structure, age, hair, sharp gaze, and dark structured coat/attire across every shot; "
                "low-key chiaroscuro single overhead practical tungsten light, cold cyan rim shadow, authentic 35mm "
                "film grain, moody feature-film documentary cinematography, zero cartoon or illustration"
            )
            finance_protagonist = {
                **finance_protagonist,
                "dna": noir_dna,
                "dna_fingerprint": hashlib.sha1(noir_dna.encode("utf-8")).hexdigest()[:12],
            }
            designed_cast = [finance_protagonist]
            _add_shot({
                "name": "CHAR_01",
                "kind": "scene",
                "ref_type": "character",
                "char_id": "CHAR_01",
                "ref": "STYLE_REF",
                "dna_fingerprint": finance_protagonist["dna_fingerprint"],
                "subject": (
                    f"Single dramatic 35mm anamorphic chiaroscuro close-up portrait of {noir_dna}. "
                    "Front three-quarter view emerging from deep obsidian shadow, single practical rim light, "
                    "single portrait frame only (never a multi-panel grid or lineup, no text, no border)"
                ),
                "location": "shadowy interrogation portrait backdrop",
                "lighting": "single hard overhead practical tungsten light with cold cyan shadow falloff",
                "palette": profile["palette"],
                "mood": "enigmatic, tense, prestige documentary portrait",
                "composition": "centered head-and-shoulders cinema portrait for dark cinema_plate reveal",
                "focal": "razor-sharp eyes catching subtle practical light",
                "reusable": True,
                "line": first_sc["line"],
                "cue": first_sc["cue"],
                "nano_banana": {
                    "model": "Nano Banana 3",
                    "thinking_level": "High",
                    "resolution": "2k",
                    "aspect_ratio": "3:4",
                },
            })
        else:
            # Universal Multi-Archetype Character & Cast Designer (V4.5):
            # NEVER forces one single stock stickman! Honors user `--character` / `CAST.json` first,
            # then selects from 14 studio archetypes x 12 accent palettes + multi-character roles (`CHAR_01..CHAR_04`).
            script_blob = " ".join(str(s.get("text") or "") for s in (analysis.get("scenes") or []))
            if _cd is not None:
                loaded_cast = (
                    _cd.load_project_cast(str(project_dir))
                    if (project_dir and not user_character and not archetype)
                    else None
                )
                designed_cast = loaded_cast or _cd.design_cast(
                    script_text=script_blob,
                    topic=clean_t,
                    style=style_key,
                    user_character=user_character or None,
                    archetype=archetype or None,
                    max_chars=4,
                )
            if designed_cast:
                finance_protagonist = designed_cast[0]
                hero_info["dna_prompt"] = designed_cast[0]["dna"]
                hero_info["dna_fingerprint"] = designed_cast[0]["dna_fingerprint"]
                for anchor_sh in _cd.cast_to_anchor_shots(
                    designed_cast,
                    style=style_key,
                    first_line=first_sc["line"],
                    first_cue=first_sc["cue"],
                ):
                    _add_shot(anchor_sh)
            else:
                char_dna_text = finance_protagonist["dna"]
                char_fp = finance_protagonist["dna_fingerprint"]
                designed_cast = [finance_protagonist]
                _add_shot({
                    "name": "CHAR_01",
                    "kind": "asset",
                    "ref_type": "character",
                    "char_id": "CHAR_01",
                    "ref": "STYLE_REF",
                    "dna_fingerprint": char_fp,
                    "subject": (
                        f"STRICT SINGLE-POSE CHARACTER MASTER PORTRAIT of {char_dna_text}. "
                        "Front three-quarter view, calm expressive natural face, single isolated pose only "
                        "(NEVER a multi-pose turnaround sheet or character lineup)"
                    ),
                    "pose": "calm front three-quarter portrait facing slightly right, single pose only",
                    "material": f"authentic {style_key} editorial craft matching STYLE_REF, crisp clean contours, zero magenta in clothing",
                    "view": "clean full-figure or waist-up three-quarter master portrait centered with generous margin",
                    "condition": "razor-sharp contours, consistent cel-shading, zero magenta inside clothing",
                    "archetype": "phase1 character master anchor",
                    "reusable": True,
                    "line": first_sc["line"],
                    "cue": first_sc["cue"],
                    "nano_banana": {
                        "model": "Nano Banana 3",
                        "thinking_level": "High",
                        "resolution": "2k",
                        "aspect_ratio": "1:1",
                    },
                })

    # 1. Hero Character Poses (STRICTLY stickman style ONLY — anchored to STYLE_REF + CHAR_01!)
    if hero_info.get("enabled") and style_key == "stickman":
        first_line = analysis["scenes"][0]["line"]
        first_cue = analysis["scenes"][0]["cue"]
        for p_idx, pose_key in enumerate(hero_info["pose_keys"]):
            asset_name = f"char_hero_{pose_key}"
            match_sc = next((s for s in analysis["scenes"] if s.get("hero_pose") == pose_key), analysis["scenes"][0])
            pose_desc = HERO_POSE_PROMPTS.get(pose_key, HERO_POSE_PROMPTS["explain"])
            pose_refs = ["STYLE_REF", "CHAR_01"]
            if pose_key != "idle" and "char_hero_idle" in seen_names:
                pose_refs.append("char_hero_idle")
            shot_doc: Dict[str, Any] = {
                "name": asset_name,
                "kind": "asset",
                "char_id": "CHAR_01",
                "ref": ",".join(pose_refs),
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
            _add_shot(shot_doc)

    # 2. Vox / Box: 100% Full-Bleed Multi-Plane 3D Diorama World (ZERO dummy floating cutouts or void props!)
    if _is_vox_family(style_key):
        _compile_vox_diorama_shots(
            analysis=analysis,
            style_key=style_key,
            vox_mode=vox_mode,
            aspect=aspect,
            topic=topic,
            profile=profile,
            _add_shot=_add_shot,
        )
    else:
        # 2. Deduplicated Reusable Modular Props (non-Vox styles locked to STYLE_REF!)
        for pname, pmeta in registry["props"].items():
            spec = prop_catalog.get(pname) or FINANCE_PSYCHOLOGY_PROPS.get(pname) or MODULAR_PROPS.get(pname)
            if not spec:
                continue
            first_lid = pmeta["used_in_lines"][0]
            match_sc = next((s for s in analysis["scenes"] if s["line"] == first_lid), analysis["scenes"][0])
            prop_shot: Dict[str, Any] = {
                "name": pmeta["asset_name"],
                "kind": "asset",
                "ref": "STYLE_REF",
                "subject": spec["subject"],
                "material": spec["material"],
                "view": spec["view"],
                "condition": (
                    "crisp high-detail 2D cel-shaded vector-ink finish, zero photorealism"
                    if style_key == "finance"
                    else "sharp museum editorial studio finish matching STYLE_REF"
                ),
                "archetype": spec["archetype"],
                "reusable": True,
                "used_in_lines": pmeta["used_in_lines"],
                "line": first_lid,
                "cue": match_sc["cue"],
                "nano_banana": {
                    "model": "Nano Banana 3",
                    "thinking_level": "High" if style_key == "finance" else "Medium",
                    "resolution": "2k" if style_key == "finance" else "1k",
                    "aspect_ratio": "1:1",
                },
            }
            if style_key == "noir":
                prop_shot["ref"] = "STYLE_REF"
                prop_shot["condition"] = "photoreal 35mm forensic museum-archive evidence lighting matching STYLE_REF, zero cartoon"
            _add_shot(prop_shot)

    # 4. ZERO-EMPTY-SCENE Visual Coverage (Short AND 5-20+ Minute Long Videos across ALL non-Vox Styles!)
    # Vox/Box already received 100% multi-plane `diorama_3d` worlds above; skip legacy flat plates/cutouts for Vox!
    plate_map = _build_plate_descriptions(style_key, vox_mode)
    n_total_scenes = len(analysis["scenes"])
    is_long_video = n_total_scenes > 24
    is_visual_first = style_key in ("stickman", "noir", "doodle", "arcade")
    scene_plate_idx = 0
    for sc in ([] if _is_vox_family(style_key) else analysis["scenes"]):
        is_story_beat = (style_key == "finance" and sc.get("finance_mode") == "story")
        is_noir_cinema = (style_key == "noir")
        needs_scene_plate = (
            is_story_beat
            or (is_noir_cinema and (not is_long_video or sc["index"] % 4 != 3 or sc["signature_hero_beat"]))
            or sc["index"] == 0
            or sc["signature_hero_beat"]
            or sc["metaphor"] in ("origin_geography", "turning_point_paradox", "closing_manifesto")
            or sc["density"] == "LOW"
            or (not is_long_video and (is_visual_first or sc["index"] % 2 == 0))
            or (is_long_video and (sc["index"] % 2 == 0 or sc["index"] % 5 == 0))
        )
        plate_key = sc.get("story_archetype") or sc["metaphor"]
        if not needs_scene_plate:
            # Never leave alternating long-video scenes bare: emit a bespoke script-specific hero cutout (`ct_sNN_...`)
            # when the beat doesn't already carry a dedicated prop, anchored to STYLE_REF (+ CHAR_01 when character-driven)!
            if not sc.get("prop_asset"):
                ct_name = f"ct_s{sc['line']}_{plate_key[:8]}"
                beat_obj = _strip_ui_widget_terms(sc["headline"].replace("*", "") or sc["minimal_anchor"] or sc["text"][:42])
                ct_refs = ["STYLE_REF"]
                if has_character_story and style_key in ("stickman", "doodle", "arcade"):
                    ct_refs.append("CHAR_01")
                ct_shot: Dict[str, Any] = {
                    "name": ct_name,
                    "kind": "asset",
                    "ref": ",".join(ct_refs),
                    "subject": f"Single expressive focal visual cutout illustrating '{beat_obj}' ({sc['metaphor_label'].lower()})",
                    "material": f"consistent {style_key} editorial illustration matching STYLE_REF, zero magenta inside object",
                    "view": "three-quarter hero angle centered with generous empty margin",
                    "condition": "crisp broadcast-grade detail",
                    "archetype": f"beat cutout {plate_key[:12]}",
                    "line": sc["line"],
                    "cue": sc["cue"],
                    "nano_banana": {
                        "model": "Nano Banana 3",
                        "thinking_level": "Medium",
                        "resolution": "1k",
                        "aspect_ratio": "1:1",
                    },
                }
                if _is_vox_family(style_key):
                    ct_shot["vox_mode"] = vox_mode
                _add_shot(ct_shot)
                sc["prop_asset"] = ct_name
            continue

        size, shot_type, lens, angle, movement = _CAMERA_ROTATION[scene_plate_idx % len(_CAMERA_ROTATION)]
        scene_plate_idx += 1
        plate_name = f"bg_s{sc['line']}_{plate_key[:10]}"
        sc["scene_plate"] = plate_name

        if is_noir_cinema:
            subj, loc, lighting, focal = _build_noir_cinema_plate(sc, topic or analysis.get("topic", ""), sc["index"])
            clean_subj = _strip_ui_widget_terms(subj)
        elif is_story_beat:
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
            else (
                "deep dark theatrical negative space framing the focal subject cleanly for film titles and 2.5D depth"
                if is_noir_cinema
                else ("balanced cinematic story framing with clean focal separation" if is_story_beat
                      else "clean uncluttered negative space in the left 45 percent for editorial balance")
            )
        )
        plate_shot: Dict[str, Any] = {
            "name": plate_name,
            "kind": "scene",
            "ref": "STYLE_REF",
            "narrative_mode": "story" if (is_story_beat or is_noir_cinema) else "explain",
            "story_scene": is_story_beat or is_visual_first,
            "subject": clean_subj,
            "action": (
                f"dramatic 35mm photoreal documentary cinema beat #{sc['line']} directly matching spoken narration"
                if is_noir_cinema
                else (f"expressive 2D cartoon narrative acting for beat #{sc['line']}" if (is_story_beat or is_visual_first) else f"clean 2D editorial explainer composition for beat #{sc['line']}")
            ),
            "location": scene_loc,
            "time": (
                lighting
                if (is_story_beat or is_noir_cinema)
                else ("2D cel-shaded dark slate lighting" if (style_key == "finance" or (_is_vox_family(style_key) and vox_mode == "dark")) else "sunlit 2D editorial daylight")
            ),
            "camera": {"shot": shot_type, "lens": "35mm anamorphic" if is_noir_cinema else lens, "angle": angle, "movement": "rack focus" if plate_key == "story_rack_focus_stakes" else movement},
            "lighting": lighting,
            "palette": profile["palette"],
            "mood": (
                "tense, suspenseful, photoreal 35mm feature-film documentary, zero cartoon"
                if is_noir_cinema
                else ("grounded, relatable, emotionally resonant, zero goofy comedy" if style_key == "finance" else "authoritative, tactile, cinematic")
            ),
            "composition": f"rule of thirds anchor, {neg_space}",
            "focal": focal,
            "hook": (
                f"35mm chiaroscuro dramatic tension illustrating '{_truncate_words(sc['text'], 44)}'"
                if is_noir_cinema
                else f"2D cartoon storytelling contrast highlighting {sc['metaphor_label'].lower()}"
            ),
            "size": size,
            "archetype": shot_type,
            "line": sc["line"],
            "cue": sc["cue"],
            "density": sc["density"],
            "nano_banana": {
                "model": "Nano Banana 3",
                "thinking_level": "High" if (is_story_beat or sc["index"] == 0 or sc["signature_hero_beat"] or (is_noir_cinema and sc["index"] % 3 == 0)) else "Medium",
                "resolution": "2k" if (is_story_beat or sc["index"] == 0 or sc["signature_hero_beat"]) else "1k",
                "aspect_ratio": aspect,
            },
        }
        if is_noir_cinema and finance_protagonist and re.search(
            r"\b(?:he|she|him|her|man|woman|suspect|architect|mastermind|detective|officer|agent|witness|boss|leader|killer|thief|spy|ceo|founder)\b|आदमी|शख्स|अफसर|मास्टरमाइंड|जासूस|गवाह",
            str(sc.get("text") or ""), re.I,
        ):
            plate_shot["ref"] = "STYLE_REF,CHAR_01"
            plate_shot["cast"] = ["CHAR_01"]
            plate_shot["char_id"] = "CHAR_01"
            plate_shot["dna_fingerprint"] = finance_protagonist["dna_fingerprint"]
        elif has_character_story and (is_story_beat or style_key in ("stickman", "doodle", "arcade")) and finance_protagonist:
            scene_cast_ids = ["CHAR_01"]
            # Attach secondary cast refs (`CHAR_02..CHAR_04`) whenever this beat mentions them or rotates ensemble scenes
            sc_low = str(sc.get("text") or "").lower()
            for sec_ch in designed_cast[1:]:
                sec_name = str(sec_ch.get("name") or "").lower()
                sec_role_toks = [t for t in re.findall(r"[a-z]+", str(sec_ch.get("role") or "").lower()) if len(t) >= 3]
                if (sec_name and sec_name in sc_low) or any(tok in sc_low for tok in sec_role_toks):
                    if sec_ch["id"] not in scene_cast_ids:
                        scene_cast_ids.append(sec_ch["id"])
            if len(designed_cast) >= 2 and len(scene_cast_ids) == 1 and (sc["index"] % 4 == 2):
                # Keep ensemble casts alive on multi-character videos
                sec_pick = designed_cast[1 + (sc["index"] // 4) % (len(designed_cast) - 1)]
                scene_cast_ids.append(sec_pick["id"])
            plate_shot["ref"] = ",".join(["STYLE_REF"] + scene_cast_ids)
            plate_shot["cast"] = scene_cast_ids
            plate_shot["char_id"] = scene_cast_ids[0]
            plate_shot["dna_fingerprint"] = finance_protagonist["dna_fingerprint"]
        if _is_vox_family(style_key):
            plate_shot["vox_mode"] = vox_mode
        _add_shot(plate_shot)

    clean_topic = _truncate_words(topic or analysis["topic"], 64)
    era_str = (
        "Contemporary Prestige Financial Documentary"
        if style_key == "finance"
        else ("Feature-Film 35mm Investigative Documentary & Crime Cinema" if style_key == "noir" else "Archival Editorial Documentary & 3D Diorama")
    )
    # Auto-collect recurring scene locations into Phase-1 Location Master Plates (`LOC_01..LOC_06`)
    # Crucial for 5-20+ min videos across ALL 6 styles so recurring rooms/streets/worlds stay 100% consistent!
    loc_plates: Dict[str, Dict[str, Any]] = {}
    loc_key_to_id: Dict[str, str] = {}
    loc_counts: Dict[str, int] = {}
    for sh in shots:
        if sh.get("kind") != "scene" or sh.get("ref_type") == "style":
            continue
        raw_loc = str(sh.get("location") or "").split("—")[0].strip()
        if not raw_loc or len(raw_loc) < 6:
            continue
        lk = re.sub(r"[^a-z0-9]+", "", raw_loc.lower())[:40]
        loc_counts[lk] = loc_counts.get(lk, 0) + 1
        if lk not in loc_key_to_id and len(loc_plates) < 6:
            lid = f"LOC_{len(loc_plates) + 1:02d}"
            loc_key_to_id[lk] = lid
            loc_plates[lid] = {
                "name": raw_loc,
                "prompt": f"{raw_loc}, high-detail establishing environment plate in {style_key} visual language",
                "aspect": aspect,
            }
    # For ALL styles with recurring locations (especially 5-20+ min videos), attach LOC_XX anchors to recurring scenes
    # AND assign locked LOC_XX backgrounds to any alternating visual-first scene that lacks its own fresh plate!
    recurring_lids: Set[str] = set()
    for lk, cnt in loc_counts.items():
        if cnt >= 2 and lk in loc_key_to_id:
            recurring_lids.add(loc_key_to_id[lk])
    if recurring_lids:
        loc_shots: List[Dict[str, Any]] = []
        for lid in sorted(recurring_lids):
            lp = loc_plates[lid]
            ls_doc: Dict[str, Any] = {
                "name": lid,
                "kind": "scene",
                "ref_type": "location",
                "ref": "STYLE_REF",
                "narrative_mode": "story",
                "story_scene": True,
                "subject": (
                    f"Empty photorealistic 35mm anamorphic establishing cinema plate of {lp['name']} matching STYLE_REF "
                    "(low-key chiaroscuro lighting, 35mm film grain, no people, no text, pure world continuity across chapters)"
                    if style_key == "noir"
                    else f"Empty high-detail establishing environment plate of {lp['name']} matching STYLE_REF (no people, no text, pure consistent world continuity)"
                ),
                "location": lp["name"],
                "lighting": f"consistent motivated {style_key} lighting matching STYLE_REF",
                "palette": profile["palette"],
                "line": first_sc["line"],
                "cue": first_sc["cue"],
                "density": "LOW",
                "nano_banana": {
                    "model": "Nano Banana 3",
                    "thinking_level": "High",
                    "resolution": "2k",
                    "aspect_ratio": aspect,
                },
            }
            if _is_vox_family(style_key):
                ls_doc["vox_mode"] = vox_mode
            loc_shots.append(ls_doc)
        # Insert Phase-1 location anchors right after STYLE_REF / CHAR_01
        anchor_end = 0
        while anchor_end < len(shots) and shots[anchor_end].get("ref_type") in ("style", "character"):
            anchor_end += 1
        for ls in reversed(loc_shots):
            if ls["name"] not in seen_names:
                seen_names.add(ls["name"])
                shots.insert(anchor_end, ls)
        for sh in shots:
            if sh.get("kind") == "scene" and sh.get("ref_type") not in ("style", "location"):
                raw_loc = str(sh.get("location") or "").split("—")[0].strip()
                lk = re.sub(r"[^a-z0-9]+", "", raw_loc.lower())[:40]
                lid = loc_key_to_id.get(lk)
                if lid and lid in recurring_lids:
                    cur_refs = [x.strip() for x in str(sh.get("ref") or "").split(",") if x.strip()]
                    if lid not in cur_refs:
                        cur_refs.append(lid)
                        sh["ref"] = ",".join(cur_refs)
        # Zero-empty-scene guarantee on alternating visual-first beats: bind a locked LOC_XX backdrop!
        sorted_rec = sorted(recurring_lids)
        for sc in analysis["scenes"]:
            if not sc.get("scene_plate") and is_visual_first and sorted_rec:
                sc["scene_plate"] = sorted_rec[sc["index"] % len(sorted_rec)]

    chars_map: Dict[str, Any] = {}
    if designed_cast:
        for ch in designed_cast:
            chars_map[ch["id"]] = {
                "name": ch.get("name", ch["id"]),
                "role": ch.get("role", "Character"),
                "archetype": ch.get("archetype", "custom"),
                "archetype_label": ch.get("archetype_label", ""),
                "accent_palette": ch.get("accent_palette", ""),
                "dna": ch["dna"],
                "dna_fingerprint": ch["dna_fingerprint"],
                "description": ch["dna"],
                "prompt": ch["dna"],
            }
    elif finance_protagonist:
        chars_map["CHAR_01"] = {
            "name": finance_protagonist["name"],
            "dna": finance_protagonist["dna"],
            "dna_fingerprint": finance_protagonist["dna_fingerprint"],
            "description": finance_protagonist["dna"],
            "prompt": finance_protagonist["dna"],
        }

    world_doc: Dict[str, Any] = {
        "era": era_str,
        "location": clean_topic or "Editorial Documentary Studio",
        "palette_hex": profile["palette_hex"],
        "style_lock": profile["style_lock"],
        "characters": chars_map,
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
        d3 = sc.get("diorama_3d") if isinstance(sc.get("diorama_3d"), dict) else {}
        sc_mode = str(d3.get("mode") or vox_mode).strip().lower()
        if sc_mode == "dark":
            return "vox_sky_dark"
        return "vox_sky_white"

    if style_key == "doodle":
        # Full-bleed hand-drawn sketchbook scenes on story/even beats + tactile notebook/chalk/grid/kraft contrast
        if plate and not plate_used_as_item and (idx % 2 == 0 or sc["metaphor"] in ("origin_geography", "general_narrative", "closing_manifesto")):
            return plate
        if sc["metaphor"] in ("turning_point_paradox", "cashflow_trap") or sc.get("signature_hero_beat"):
            return "chalk"
        if sc["metaphor"] in ("compounding_growth", "time_habit", "inflation_erosion", "data_dossier"):
            return "grid"
        if idx > 0 and idx % 4 == 3:
            return "kraft"
        return plate if (plate and not plate_used_as_item) else "notebook"

    if style_key == "arcade":
        return plate if (plate and not plate_used_as_item) else "crt_grid"

    # stickman: FULL-BLEED 2D cartoon worlds + locked LOC_XX continuity plates (ZERO empty cream walls!)
    # Deliberately alternate ~1 in 4 contrast/number beats onto scene-palette-derived dimensional `stickman_card`.
    if idx > 0 and idx % 4 == 3 and not sc.get("signature_hero_beat"):
        return "stickman_card"
    if plate and not plate_used_as_item:
        return plate
    return "stickman_card"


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
                {"type": "asset", "slot": "c", "name": primary_prop, "frame": "cinema_blend", "enter": "blur_focus", "hover_float": True},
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
        items.append({"type": "asset", "slot": "right", "name": primary_prop, "frame": "cinema_blend", "enter": "blur_focus", "hover_float": True})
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
            items.append({"type": "asset", "slot": "stamp", "name": primary_prop, "frame": "cinema_blend", "enter": "blur_focus", "hover_float": True})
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
        items.append({"type": "asset", "slot": "c", "name": secondary_prop, "frame": "cinema_blend", "enter": "blur_focus", "hover_float": True})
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
            items.append({"type": "asset", "slot": "c", "name": primary_prop, "frame": "cinema_blend", "enter": "blur_focus", "hover_float": True})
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
        items.append({"type": "asset", "slot": "c", "name": primary_prop, "frame": "cinema_blend", "enter": "blur_focus", "hover_float": True})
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
        items.append({"type": "asset", "slot": "c", "name": primary_prop, "frame": "cinema_blend", "enter": "blur_focus", "hover_float": True})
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
                {"type": "asset", "slot": "c", "name": primary_prop, "frame": "cinema_blend", "enter": "blur_focus", "hover_float": True},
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
    items.append({"type": "asset", "slot": "right", "name": primary_prop, "frame": "cinema_blend", "enter": "blur_focus", "hover_float": True})
    return layout, items


def _build_vox_scene_items(
    sc: Dict[str, Any],
    dom_curr: str,
) -> Tuple[str, List[Dict[str, Any]]]:
    """Strict minimal-typography Vox 3D Diorama choreography.

    Every Vox/Box scene runs a full-bleed multi-plane `diorama_3d` world, so foreground `items`
    are strictly limited to at most ONE giant Z-sandwiched year/date or 1-3 word anchor
    (`{"type": "bigtext", "text": ..., "z_plane": "behind", "slot": "back"}`) — ZERO `arch_orb`
    circles, ZERO `light_cone` dotted triangles, ZERO `paper_fade` boxes, ZERO `torn` chin boxes,
    and ZERO floating cutouts in empty void!
    """
    _ = dom_curr
    ent = sc.get("entities") or {}
    d3 = sc.get("diorama_3d") if isinstance(sc.get("diorama_3d"), dict) else {}
    sc_mode = str(d3.get("mode") or "white").strip().lower()
    idx = int(sc.get("index", 0))

    # Alternate valid 16:9+9:16 layouts that all provide `back` (zero consecutive layout repeats!)
    layout = ("diorama_stage", "date_milestone", "free")[idx % 3]
    # In dark AND mix mode scenes (background transitions daylight -> night mid-scene), ALWAYS use warm gold (`accent2`)
    # so the Z-sandwiched year pops legibly across BOTH sunlit and night halves!
    text_color = "accent2" if sc_mode in ("dark", "mix") else "ink"

    big_text = ""
    if ent.get("years"):
        big_text = str(ent["years"][0])
    elif ent.get("currencies"):
        big_text = _truncate_words(str(ent["currencies"][0].get("raw") or ""), 14)
    elif ent.get("percentages"):
        big_text = _truncate_words(str(ent["percentages"][0].get("raw") or ""), 12)
    else:
        raw_anchor = _truncate_words(str(sc.get("minimal_anchor") or ""), 18)
        words_a = raw_anchor.split()
        big_text = " ".join(words_a[:3])

    items: List[Dict[str, Any]] = []
    if big_text:
        items.append({
            "type": "bigtext",
            "text": big_text,
            "z_plane": "behind",
            "slot": "back",
            "color": text_color,
        })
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
    primary_prop = sc.get("prop_asset") or (props[0] if props else "prop_gold_coin")
    hero_asset = f"char_hero_{sc['hero_pose']}" if (hero_enabled and sc.get("hero_pose")) else None
    plate = sc.get("scene_plate")
    items: List[Dict[str, Any]] = []

    if style_key == "stickman":
        # V4.6 Full-Feature Stickman Choreography:
        # - Minimal 1-4 word typography (ZERO book-style walls!)
        # - Smooth 30fps `squash_pop` / `crash_in` + `float: True` cutouts (alternating left <-> right)
        # - Scene-adaptive `stickman_tag` animated number counters on percentage/currency/time beats
        # - `ae_slide_up` / `ae_scale_blur` punchy beat titles & `state_swap` 2-frame reaction twists
        idx_s = int(sc.get("index", 0))
        short_hl = _short_headline(sc["text"], max_words=4)
        hero_side = "right" if idx_s % 2 == 0 else "left"
        other_side = "left" if hero_side == "right" else "right"
        pop_enter = "squash_pop" if idx_s % 2 == 0 else "crash_in"

        if metaphor == "turning_point_paradox" and hero_enabled:
            layout = "duo"
            items.append({"type": "title", "slot": "title", "text": short_hl, "enter": "ae_scale_blur"})
            bubble_type = "thought_bubble" if "?" in sc["text"] else "speech_bubble"
            items.append({
                "type": bubble_type,
                "slot": other_side,
                "text": _truncate_words(short_hl.replace("*", "").replace("~", ""), 26),
                "tail": "bottom_right" if other_side == "left" else "bottom_left",
            })
            items.append({
                "type": "state_swap",
                "slot": hero_side,
                "from_asset": "char_hero_idle",
                "to_asset": "char_hero_shock",
                "effect": "snap_pop",
            })
            return layout, items

        if metaphor == "comparison_choice":
            layout = "compare_cards"
            left_lbl = ent["comparisons"][0]["left"] if ent["comparisons"] else "Before"
            right_lbl = ent["comparisons"][0]["right"] if ent["comparisons"] else "After"
            pol = _classify_compare_polarity(left_lbl, right_lbl, sc["text"])
            items.append({"type": "title", "slot": "title", "text": short_hl, "enter": "ae_slide_up"})
            items.append({
                "type": "bento_card",
                "slot": "left",
                "title": _truncate_words(left_lbl.upper(), 18),
                "value": ent["currencies"][0]["raw"] if ent["currencies"] else pol["left_delta"],
                "delta": pol["left_delta"],
                "progress": pol["left_progress"],
                "color": pol["left_accent"],
                "sub": pol["left_sub"],
            })
            items.append({
                "type": "bento_card",
                "slot": "right",
                "title": _truncate_words(right_lbl.upper(), 18),
                "value": ent["currencies"][1]["raw"] if len(ent["currencies"]) >= 2 else pol["right_delta"],
                "delta": pol["right_delta"],
                "progress": pol["right_progress"],
                "color": pol["right_accent"],
                "sub": pol["right_sub"],
            })
            return layout, items

        if metaphor == "closing_manifesto":
            layout = "hero"
            items.append({"type": "title", "slot": "title", "text": short_hl, "enter": "ae_scale_blur"})
            if hero_asset or primary_prop:
                items.append({
                    "type": "asset", "slot": hero_side,
                    "name": hero_asset or primary_prop,
                    "enter": "crash_in", "float": True,
                })
            return layout, items

        # Quantitative / Number / Percentage / Year beat -> Silky 30fps `stickman_tag` animated counter + cutout!
        has_pct = bool(ent.get("percentages"))
        has_curr = bool(ent.get("currencies"))
        has_year = bool(ent.get("years"))
        if has_pct or has_curr or has_year:
            layout = "duo"
            if has_pct:
                p_val = float(ent["percentages"][0]["value"])
                cnt_item = {
                    "type": "counter", "slot": other_side, "box": "stickman_tag",
                    "from": 0, "to": int(round(p_val)), "suffix": "%",
                    "label": _truncate_words(short_hl.replace("*", "").replace("~", ""), 18),
                    "dur": 0.90,
                }
            elif has_curr:
                c_val = float(ent["currencies"][0]["value"])
                cnt_item = {
                    "type": "counter", "slot": other_side, "box": "stickman_tag",
                    "from": 0, "to": int(round(c_val)), "prefix": dom_curr,
                    "label": _truncate_words(short_hl.replace("*", "").replace("~", ""), 18),
                    "dur": 0.95,
                }
            else:
                y_val = int(ent["years"][0])
                cnt_item = {
                    "type": "counter", "slot": other_side, "box": "stickman_tag",
                    "from": max(0, y_val - 25), "to": y_val, "plain": True,
                    "label": _truncate_words(short_hl.replace("*", "").replace("~", ""), 18),
                    "dur": 0.85,
                }
            items.append(cnt_item)
            items.append({
                "type": "asset", "slot": hero_side,
                "name": hero_asset or primary_prop,
                "enter": pop_enter, "float": True,
            })
            return layout, items

        # Hook or dimensional `stickman_card` beat -> crisp minimal 1-4 word animated headline + floating cutout
        if idx_s == 0 or (idx_s % 4 == 3):
            layout = "duo" if (hero_asset and primary_prop) else "hero"
            items.append({
                "type": "title", "slot": "title", "text": short_hl,
                "enter": "ae_scale_blur" if idx_s == 0 else "ae_slide_up",
            })
            if layout == "duo":
                items.append({"type": "asset", "slot": other_side, "name": primary_prop, "enter": "squash_pop", "float": True})
                items.append({"type": "asset", "slot": hero_side, "name": hero_asset, "enter": "crash_in", "float": True})
            else:
                items.append({"type": "asset", "slot": hero_side, "name": hero_asset or primary_prop, "enter": pop_enter, "float": True})
            return layout, items

        # Visual-first full-bleed cartoon storytelling beat -> ZERO title clutter, bold Rule-of-Thirds floating cutout!
        layout = "duo" if (hero_asset and primary_prop and idx_s % 3 == 0) else "hero"
        if layout == "duo":
            items.append({"type": "asset", "slot": other_side, "name": primary_prop, "enter": "squash_pop", "float": True})
            items.append({"type": "asset", "slot": hero_side, "name": hero_asset, "enter": "crash_in", "float": True})
        else:
            items.append({"type": "asset", "slot": hero_side, "name": hero_asset or primary_prop, "enter": pop_enter, "float": True})
        return layout, items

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


_NOIR_CCTV_RE = re.compile(
    r"\b(?:camera|cctv|footage|surveillance|tape|recorded|recording|security|hallway|corridor|caught|monitor|cam\s*\d)\b|"
    r"कैमरा|फुटेज|रिकॉर्डिंग|कॉरिडोर|सुरक्षा|निगरानी",
    re.I,
)
_NOIR_TWIST_RE = re.compile(
    r"\b(?:architect|mastermind|suspect|betray|betrayed|trap|secretly|behind\s+it|really\s+was|truth\s+is|one\s+man|one\s+woman|killer|culprit|exposed|inside\s+job|conspiracy|twist|real\s+face)\b|"
    r"मास्टरमाइंड|असली\s+चेहरा|धोखा|जाल|साजिश|संदिग्ध|सच्चाई|खुलासा",
    re.I,
)
_NOIR_PROP_HIGHLIGHT_RE = re.compile(
    r"\b(?:billion|million|thousand|crore|lakh|percent|%|vanished|missing|stolen|ledger|dossier|file|vault|key|keycard|evidence|proof|document|report|secret|bribe|offshore|transfer|account|clue|map|watch|gavel|hack|leak)\b|"
    r"करोड़|लाख|गायब|सबूत|फ़ाइल|फाइल|तिजोरी|घोटाला|खाता|दस्तावेज़|नक्शा|राज़",
    re.I,
)


def _noir_era_title(sc: Dict[str, Any], topic: str, chapter_num: int = 0) -> Tuple[str, str]:
    """Build clean Netflix-style `era_title` + `float_name` (ZERO `//` slashes, ZERO AI underlines)."""
    text = str(sc.get("text") or "").strip()
    ent = sc.get("entities") or {}
    places = ent.get("places") or []
    years = ent.get("years") or []
    months_m = re.search(
        r"\b(January|February|March|April|May|June|July|August|September|October|November|December)\b",
        text,
        re.I,
    )
    if chapter_num >= 2:
        romans = {2: "II", 3: "III", 4: "IV", 5: "V", 6: "VI", 7: "VII", 8: "VIII", 9: "IX", 10: "X"}
        r_lbl = romans.get(chapter_num, str(chapter_num))
        short_hook = _short_headline(text, max_words=3, emphasize=False).upper()
        main = f"CHAPTER {r_lbl} · {short_hook}" if short_hook else f"CHAPTER {r_lbl}"
        sub = _truncate_words(_strip_ui_widget_terms(text), 40).upper()
        return main[:34], sub[:44]

    parts: List[str] = []
    if places:
        parts.append(str(places[0]).upper())
    if months_m and years:
        parts.append(f"{months_m.group(1).upper()} {years[0]}")
    elif years:
        parts.append(str(years[0]))
    if len(parts) >= 2:
        main = " · ".join(parts[:2])
    elif len(parts) == 1:
        t_head = _short_headline(topic or text, max_words=3, emphasize=False).upper()
        main = f"{parts[0]} · {t_head}" if t_head and t_head != parts[0] else parts[0]
    else:
        main = _short_headline(topic or text, max_words=4, emphasize=False).upper() or "THE UNTOLD FILE"

    # Prefer the dramatic second clause after a comma/dash so `float_name` never repeats the date/place in `era_title`
    sub_src = text
    if "," in text:
        after_c = text.split(",", 1)[1].strip()
        if len(after_c.split()) >= 3:
            sub_src = after_c
    else:
        # Strip tokens already shown in `main`
        main_toks = {w.lower() for w in re.findall(r"[A-Za-z0-9]+", main)}
        rem_words = [w for w in text.split() if re.sub(r"[^A-Za-z0-9]", "", w).lower() not in main_toks]
        if len(rem_words) >= 3:
            sub_src = " ".join(rem_words)
    # Keep float_name crisp, complete, and theatrical (never trailing on a dangling article/preposition/adverb)
    sub_words = _strip_ui_widget_terms(sub_src).rstrip(".,;:!?").split()
    sub = " ".join(sub_words[:6]).upper() if len(sub_words) <= 6 else " ".join(sub_words[:5]).upper()
    if len(sub) > 42:
        sub = _truncate_words(sub, 40).upper()
    dangling = {"IN", "OF", "THE", "A", "AN", "TO", "AT", "BY", "ON", "FOR", "WITH", "AND", "OR", "SILENTLY", "QUIETLY", "JUST"}
    s_parts = sub.split()
    while len(s_parts) > 3 and s_parts[-1] in dangling:
        s_parts.pop()
    sub = " ".join(s_parts)
    if not sub or sub == main:
        sub = _short_headline(text, max_words=5, emphasize=False).upper()
    return main[:34], sub[:44]


def _build_noir_scene_spec(
    sc: Dict[str, Any],
    idx: int,
    total_scenes: int,
    dom_curr: str,
    topic: str,
    has_char_anchor: bool,
    noir_state: Dict[str, Any],
) -> Tuple[str, List[Dict[str, Any]], Dict[str, Any]]:
    """Pure Prestige Documentary & Crime Cinema Director (V4.2 — Image-First, Minimal Typography!).

    Built strictly around real documentary cinema discipline (for 60s shorts AND 10–15 min multi-chapter films):
      - 80–85% PURE FULL-BLEED 35MM ANIMATED IMAGERY (`cinematic_full`, `items: []` — ZERO text clutter, ZERO boxes!)
        gliding seamlessly with non-repeating 3D pinhole parallax (`depth25d`) & directional slides (`pan_right`/`pan_left`/`rise`).
      - TYPOGRAPHY ONLY AT 3 PURPOSEFUL MOMENTS (NEVER spamming text on every scene!):
          1. Start (Beat 0 Intro) + Long-Form Chapter Resets (every ~16 scenes / ~2.5 min): clean simple documentary title
             (`era_card`, `era_title` + `float_name`, `captions: False`, ZERO boxes, ZERO black bars).
          2. Rare Middle Highlight (strictly spaced >= 5 scenes apart — e.g. 1 key stat/reveal in an 8-scene short,
             or 1 every ~90s in a 10–15 min film): clean simple warm-ivory/gold title + subtle `depth_focus` prop or `cinema_plate`
             over gentle optical bokeh (`bg_blur: 7.5`, ZERO cluttered sub-boxes!).
          3. End (Final Beat Outro): clean simple theatrical closing title (`era_card`, `era_title`, `captions: False`,
             ZERO ugly black redaction bars!).
      - ZERO consecutive camera, transition, or entrance repeats; ZERO mid-scene zoom-pumping cuts.
    """
    text = str(sc.get("text") or "").strip()
    ent = sc.get("entities") or {}
    props = [f"prop_{p}" for p in (sc.get("props") or [])]
    primary_prop = sc.get("prop_asset") or (props[0] if props else "prop_exhibit_ledger")
    last_kind = str(noir_state.get("last_kind") or "")
    since_typo = int(noir_state.get("since_typo", 0))
    highlight_n = int(noir_state.get("highlight_n", 0))
    chapter_n = int(noir_state.get("chapter_n", 1))

    noir_cams = [
        "pan_right",        # smooth horizontal slide right
        "parallax_drift",   # smooth 2.5D diagonal glide
        "pan_left",         # smooth horizontal slide left
        "rise",             # smooth vertical crane tilt up
        "dolly_drift",      # smooth organic cinema float
        "pull_out",         # smooth wide reveal (rare, never back-to-back!)
    ]
    noir_depth_presets = ["truck_right_dolly", "crane_reveal", "hero_orbit_3d", "truck_left_dolly", "archival_float"]
    # Clean, smooth documentary transitions only (NO jarring cartoon circle iris_wipe!)
    noir_trans = ["smooth_glide", "fade", "film_burn", "luma_wipe", "anamorphic_wipe", "dip"]
    noir_fg_enters = ["fade", "depth_focus", "slide", "blur_focus", "slide_l"]

    def _pick_non_repeat(pool: List[str], state_key: str, preferred: Optional[str] = None) -> str:
        prev_v = str(noir_state.get(state_key) or "")
        cursor_k = f"{state_key}_i"
        ci = int(noir_state.get(cursor_k, 0))
        if preferred and preferred != prev_v:
            chosen = preferred
        else:
            chosen = pool[ci % len(pool)]
            if chosen == prev_v and len(pool) > 1:
                chosen = pool[(ci + 1) % len(pool)]
            noir_state[cursor_k] = ci + 1
        noir_state[state_key] = chosen
        return chosen

    # 1. START (Beat 0): Clean Simple Documentary Opening Title (ZERO boxes, ZERO captions!)
    if idx == 0:
        era_main, era_sub = _noir_era_title(sc, topic, chapter_num=1)
        cam_0 = _pick_non_repeat(noir_cams, "last_cam", preferred="pan_right")
        noir_state.update({"last_kind": "intro", "since_typo": 0, "chapter_n": 1, "last_tr": "cut"})
        items = [
            {
                "type": "keyword",
                "text": era_main,
                "box": "era_title",
                "slot": "title",
                "enter": "ae_glow_reveal",
                "light_sweep": True,
            },
            {
                "type": "keyword",
                "text": era_sub,
                "box": "float_name",
                "slot": "label",
                "enter": "fade",
                "glow": 0.20,
            },
        ]
        meta = {
            "camera": cam_0,
            "transition": "cut",
            "fx": ["light_leak"],
            "atmosphere": "gold_dust",
            "captions": False,
        }
        return "era_card", items, meta

    # 2. END (Final Beat when >= 5 scenes): Clean Simple Documentary Closing Title (ZERO black redact bar, ZERO captions!)
    if idx == total_scenes - 1 and total_scenes >= 5:
        end_main = _short_headline(text, max_words=5, emphasize=False).upper() or "THE FILE WAS NEVER CLOSED"
        cam_v = _pick_non_repeat(noir_cams, "last_cam", preferred="pull_out")
        tr_v = _pick_non_repeat(noir_trans, "last_tr", preferred="dip")
        noir_state.update({"last_kind": "outro", "since_typo": 0})
        items = [
            {
                "type": "keyword",
                "text": end_main[:38],
                "box": "era_title",
                "slot": "title",
                "enter": "ae_glow_reveal",
                "light_sweep": True,
            },
        ]
        meta = {
            "camera": cam_v,
            "transition": tr_v,
            "bg_blur": 6.5,
            "fx": ["light_leak"],
            "atmosphere": "gold_dust",
            "captions": False,
        }
        return "era_card", items, meta

    # 3. Long-Form Chapter Opener (every ~16 scenes / ~2.5 min in 10–15+ min documentaries, ZERO captions!)
    if total_scenes >= 18 and idx >= 15 and idx % 16 == 0 and idx < total_scenes - 2:
        chapter_n += 1
        era_main, era_sub = _noir_era_title(sc, topic, chapter_num=chapter_n)
        cam_c = _pick_non_repeat(noir_cams, "last_cam")
        tr_c = _pick_non_repeat(noir_trans, "last_tr", preferred="fade")
        noir_state.update({"last_kind": "chapter", "since_typo": 0, "chapter_n": chapter_n})
        items = [
            {
                "type": "keyword",
                "text": era_main,
                "box": "era_title",
                "slot": "title",
                "enter": "ae_glow_reveal",
                "light_sweep": True,
            },
            {
                "type": "keyword",
                "text": era_sub,
                "box": "float_name",
                "slot": "label",
                "enter": "fade",
                "glow": 0.20,
            },
        ]
        meta = {
            "camera": cam_c,
            "transition": tr_c,
            "fx": ["light_leak"],
            "atmosphere": "gold_dust",
            "captions": False,
        }
        return "era_card", items, meta

    has_quant = bool(
        (ent.get("currencies") or [])
        or (ent.get("percentages") or [])
        or (ent.get("multipliers") or [])
    )
    is_cctv = bool(_NOIR_CCTV_RE.search(text))
    is_twist = bool(sc.get("signature_hero_beat") or _NOIR_TWIST_RE.search(text))

    # 4. Surveillance / Archive Beat — 100% Pure Full-Bleed 35mm Imagery + Discreet Viewfinder HUD (ZERO text clutter!)
    if is_cctv and last_kind != "camcorder":
        cam_s = _pick_non_repeat(noir_cams, "last_cam", preferred="pan_left")
        tr_s = _pick_non_repeat(noir_trans, "last_tr", preferred="film_burn")
        d3d_preset = _pick_non_repeat(noir_depth_presets, "last_d3d", preferred="truck_right_dolly")
        noir_state.update({"last_kind": "camcorder", "since_typo": since_typo + 1})
        meta = {
            "camera": cam_s,
            "transition": tr_s,
            "fx": "camcorder_hud",
            "depth25d": {"preset": d3d_preset},
            "captions": True,
        }
        return "cinematic_full", [], meta

    # 5. RARE MIDDLE HIGHLIGHT (Strictly sparse: at most once every >= 5 scenes, or 1–2 middle accents in a short film!)
    #    Clean simple documentary color (warm ivory/gold, ZERO cluttered glass_card sub-boxes, gentle 7.5px shallow-DoF!)
    min_typo_gap = 4 if total_scenes <= 10 else 6
    if has_quant and since_typo >= 2 and highlight_n == 0 and idx < total_scenes - 2:
        hl_text = _short_headline(text, max_words=3, emphasize=True).upper().replace("~", "")
        cam_p = _pick_non_repeat(noir_cams, "last_cam")
        tr_p = _pick_non_repeat(noir_trans, "last_tr", preferred="smooth_glide")
        ent_p = _pick_non_repeat(noir_fg_enters, "last_enter", preferred="depth_focus")
        noir_state.update({"last_kind": "mid_stat", "since_typo": 0, "highlight_n": highlight_n + 1})
        items = [
            {
                "type": "title",
                "text": hl_text or "THE MISSING SUM",
                "font": "noir_serif",
                "slot": "title",
                "material": "silver-3d",
                "glow": 0.36,
                "glow_color": "#E8C67D",
                "enter": "blur_focus",
                "light_sweep": True,
            },
            {
                "type": "asset",
                "name": primary_prop,
                "slot": "right",
                "enter": ent_p,
                "match_bg": True,
                "tilt_3d": {"yaw": -7.0, "pitch": 1.8, "enter_yaw": -14.0, "sheen": True, "rim_glow": False},
            },
        ]
        meta = {
            "camera": cam_p,
            "transition": tr_p,
            "bg_blur": 7.5,
            "fx": "light_leak",
            "atmosphere": "cinema_bokeh",
            "captions": True,
        }
        return "intel_brief", items, meta

    if is_twist and since_typo >= min_typo_gap and idx < total_scenes - 1:
        reveal_src = "CHAR_01" if has_char_anchor else (sc.get("scene_plate") or "STYLE_REF")
        cap_lbl = _short_headline(text, max_words=2, emphasize=False).upper() or "THE ARCHITECT"
        cam_t = _pick_non_repeat(noir_cams, "last_cam", preferred="rise")
        tr_t = _pick_non_repeat(noir_trans, "last_tr", preferred="fade")
        noir_state.update({"last_kind": "mid_portrait", "since_typo": 0, "highlight_n": highlight_n + 1})
        items = [
            {
                "type": "photo",
                "src": reveal_src,
                "slot": "center",
                "frame": "cinema_plate",
                "caption": cap_lbl[:22],
                "enter": "depth_focus",
                "match_bg": True,
                "tilt_3d": {"yaw": -6.0, "pitch": 1.5, "enter_yaw": -13.0, "sheen": True, "reflection": 0.10, "rim_glow": False},
            },
        ]
        meta = {
            "camera": cam_t,
            "transition": tr_t,
            "bg_blur": 7.5,
            "fx": "light_leak",
            "atmosphere": "cinema_bokeh",
            "captions": True,
        }
        return "interrogation", items, meta

    # 6. DEFAULT (~80-85% of the ENTIRE documentary!): PURE FULL-BLEED 35MM ANIMATED FILM IMAGERY (ZERO typography clutter!)
    #    Smoothly alternates true 3D pinhole parallax (`depth25d`) & silky directional slides (`pan_right`/`pan_left`/`rise`),
    #    ZERO consecutive camera/transition repeats, letting the hyper-detailed 35mm cinema artwork hold 100% of viewer focus!
    cam_f = _pick_non_repeat(noir_cams, "last_cam")
    tr_f = _pick_non_repeat(noir_trans, "last_tr")
    use_3d_stage = (last_kind != "pure_3d")
    noir_state.update({"last_kind": "pure_3d" if use_3d_stage else "pure_slide", "since_typo": since_typo + 1})
    meta = {
        "camera": cam_f,
        "transition": tr_f,
        "captions": True,
    }
    if use_3d_stage:
        meta["depth25d"] = {"preset": _pick_non_repeat(noir_depth_presets, "last_d3d")}
    _ = dom_curr
    return "cinematic_full", [], meta


def _build_arcade_scene_spec(
    sc: Dict[str, Any],
    idx: int,
    total_scenes: int,
    dom_curr: str,
    topic: str,
    arcade_state: Dict[str, Any],
) -> Tuple[str, List[Dict[str, Any]], Dict[str, Any]]:
    """Dedicated Hybrid Retro (16-Bit Arcade + 80s/90s VHS/CRT) Director (V4.6).
    Activates 100% of retro-hybrid features automatically when `style == 'arcade'`:
      - Beat 0 Cold Open: live `vhs_cam` viewfinder + `vhs_hud` (`PLAY · SP 1989`) + `chrome_80s` title + `tilt_3d` sprite (`captions: False`)
      - Stat / Number / Tension Beats: live animated 16-bit `hp_bar` + `glitch_rgb` headline + `combo_pop` badge (max 2x)
      - VS / Compare Showdowns: `chrome_80s` VS banner + opposing sprites/assets
      - Story / RPG Beats: `rpg` double-border RPG dialogue box + pixel sprite / `vhs_cam` flashback
      - Final Beat: `GAME OVER / CONTINUE?` `chrome_80s` + `vhs_hud` + `crt_power` (`captions: False`)
    """
    text = str(sc.get("text") or "").strip()
    ent = sc.get("entities") or {}
    props = [f"prop_{p}" for p in (sc.get("props") or [])]
    primary_prop = sc.get("prop_asset") or (props[0] if props else "prop_gold_coin")
    combo_used = int(arcade_state.get("combo_used", 0))
    retro_trans = ["crt_power", "vhs_glitch", "pixel_dissolve", "smooth_glide", "iris_reveal", "flash"]
    retro_cams = ["pan_right", "dolly_drift", "pan_left", "push_in", "pull_out", "drift"]
    tr = "cut" if idx == 0 else retro_trans[idx % len(retro_trans)]
    cam = retro_cams[idx % len(retro_cams)]

    # 1. Beat 0: 80s VHS Camcorder + Chrome Synthwave Cold Open (ZERO captions on title intro!)
    if idx == 0:
        title_txt = _short_headline(topic or text, max_words=4, emphasize=False).upper() or "INSERT COIN"
        items = [
            {"type": "keyword", "text": "PLAY · SP 1989", "box": "vhs_hud", "slot": "tag", "enter": "glitch_snap"},
            {"type": "keyword", "text": title_txt[:26], "box": "chrome_80s", "slot": "title", "enter": "ae_glow_reveal", "light_sweep": True},
            {"type": "asset", "name": primary_prop, "slot": "right", "enter": "slide", "tilt_3d": {"yaw": -8.0, "pitch": 2.0, "sheen": True}},
        ]
        return "hero", items, {"camera": "pan_right", "transition": "cut", "fx": "vhs_cam", "captions": False}

    # 2. Final Beat: CRT Power-Off / Continue Outro (ZERO captions!)
    if idx == total_scenes - 1 and total_scenes >= 4:
        end_txt = _short_headline(text, max_words=4, emphasize=False).upper() or "CONTINUE? 9..."
        items = [
            {"type": "keyword", "text": "REC · TAPE END", "box": "vhs_hud", "slot": "tag", "enter": "glitch_snap"},
            {"type": "keyword", "text": end_txt[:28], "box": "chrome_80s", "slot": "title", "enter": "ae_glow_reveal", "light_sweep": True},
        ]
        return "hero", items, {"camera": "pull_out", "transition": "crt_power", "fx": "vhs_cam", "captions": False}

    # 3. Comparison / VS Showdown
    if sc.get("metaphor") == "comparison_choice" or ent.get("comparisons"):
        left_lbl = (ent["comparisons"][0]["left"] if ent.get("comparisons") else "PLAYER 1").upper()[:12]
        right_lbl = (ent["comparisons"][0]["right"] if ent.get("comparisons") else "BOSS").upper()[:12]
        sec_prop = props[1] if len(props) > 1 else primary_prop
        items = [
            {"type": "keyword", "text": f"{left_lbl} VS {right_lbl}", "box": "chrome_80s", "slot": "title", "enter": "ae_scale_blur"},
            {"type": "asset", "name": primary_prop, "slot": "left", "enter": "slide_l"},
            {"type": "asset", "name": sec_prop, "slot": "right", "enter": "slide"},
        ]
        return "duo", items, {"camera": cam, "transition": "flash" if idx % 2 else "pixel_dissolve", "captions": True}

    # 4. Stat / Number / Drop / Boss HP Bar Beat
    has_quant = bool((ent.get("currencies") or []) or (ent.get("percentages") or []) or (ent.get("multipliers") or []))
    if has_quant or idx % 3 == 2:
        hl_txt = _short_headline(text, max_words=3, emphasize=False).upper() or "CRITICAL HIT"
        pct = 24 if re.search(r"\b(?:drop|crash|loss|drain|vanish|fell|down|zero)\b", text, re.I) else 82
        items = [
            {"type": "keyword", "text": hl_txt[:26], "box": "glitch_rgb", "slot": "title", "enter": "glitch_snap"},
            {"type": "hp_bar", "slot": "left", "label": "POWER LVL", "pct": pct},
            {"type": "asset", "name": primary_prop, "slot": "right", "enter": "pop", "tilt_3d": {"yaw": 8.0, "pitch": 2.0, "sheen": True}},
        ]
        if combo_used < 2:
            arcade_state["combo_used"] = combo_used + 1
            items.append({"type": "keyword", "text": "COMBO x10", "box": "combo_pop", "slot": "label", "enter": "pop"})
        return "duo", items, {"camera": cam, "transition": "vhs_glitch", "captions": True}

    # 5. Default 16-Bit RPG Story / VHS Flashback Beat
    rpg_line = _truncate_words(_strip_ui_widget_terms(text), 46).upper()
    items = [
        {"type": "keyword", "text": rpg_line, "box": "rpg", "slot": "title", "enter": "rise"},
        {"type": "asset", "name": primary_prop, "slot": "right", "enter": "slide"},
    ]
    meta: Dict[str, Any] = {"camera": cam, "transition": tr, "captions": True}
    if idx % 2 == 1:
        meta["fx"] = "vhs_cam"
    _ = dom_curr
    return "hero", items, meta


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
    if not items and layout in ("clean", "free", "cinematic_full"):
        if layout == "cinematic_full":
            return ("clean" if prev_layout == "cinematic_full" else "cinematic_full"), []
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

        beat_slot = len(event_slow_times)  # 1 -> semantic cue or ~0.28, 2 -> ~0.52
        frac = 0.28 if beat_slot == 1 else 0.52
        fb_off = min(max_cue_off, est_dur * frac)
        cue_tok, est_t_slow = "", fb_off
        if beat_slot == 1 and n_words >= 4 and safe_max_word >= 1:
            pref_cue = str(sc.get("edit_cue") or "").strip()
            pref_norm = _PUNCT_ALL_RE.sub("", pref_cue).lower()
            if pref_norm and len(pref_norm) >= 2:
                for wi in range(max(1, last_word_idx[0] + 1), safe_max_word + 1):
                    wn = _PUNCT_ALL_RE.sub("", words[wi]).lower()
                    if wn == pref_norm and not any(_PUNCT_ALL_RE.sub("", pw).lower() == wn for pw in words[:wi]):
                        last_word_idx[0] = wi
                        cue_tok = _format_cue_token(words[wi], for_edit=True)
                        est_t_slow = (wi / float(max(1, n_words))) * slow_dur
                        break
        if not cue_tok:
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
        "procedural_clouds", "procedural_mountains",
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
    """Prune unused shots in SHOTS.json while ALWAYS preserving Phase-1 consistency anchors
    (`STYLE_REF`, `CHAR_01..`, `LOC_01..`) referenced via comma-separated `ref` chains!"""
    referenced = _collect_referenced_assets(edit_doc)
    orig_shots = list(shots_doc.get("shots") or [])
    by_name = {str(s.get("name") or "").strip(): s for s in orig_shots if str(s.get("name") or "").strip()}

    def _split_refs(val: Any) -> List[str]:
        if isinstance(val, list):
            return [str(x).strip() for x in val if str(x).strip()]
        return [x.strip() for x in re.split(r"[,|;]+", str(val or "")) if x.strip()]

    # Transitive closure: keep every shot directly in EDIT.json AND every Phase-1 anchor it depends on via `ref`!
    needed: Set[str] = set(referenced)
    queue = list(referenced)
    while queue:
        cur = queue.pop()
        sh = by_name.get(cur)
        if not sh:
            continue
        for parent_ref in _split_refs(sh.get("ref")):
            if parent_ref in by_name and parent_ref not in needed:
                needed.add(parent_ref)
                queue.append(parent_ref)

    kept = [s for s in orig_shots if str(s.get("name") or "").strip() in needed]

    # Ensure Phase-1 anchors (style -> character -> location) always appear BEFORE Phase-2 dependent shots
    def _phase_order(s: Dict[str, Any]) -> int:
        rt = str(s.get("ref_type") or "").lower()
        if rt == "style":
            return 0
        if rt == "character":
            return 1
        if rt == "location":
            return 2
        return 3

    kept.sort(key=_phase_order)

    # Validate multi-refs token-by-token so valid comma-separated refs like "STYLE_REF,CHAR_01" are NEVER stripped!
    kept_names = {str(s.get("name") or "").strip() for s in kept}
    for s in kept:
        if s.get("ref"):
            valid_refs = [r for r in _split_refs(s.get("ref")) if r in kept_names and r != str(s.get("name") or "").strip()]
            if valid_refs:
                s["ref"] = ",".join(valid_refs)
            else:
                s.pop("ref", None)

    shots_doc["shots"] = kept
    return shots_doc


_ZERO_REPEAT_TRANSITIONS: Dict[str, List[str]] = {
    "finance":     ["smooth_glide", "smooth_zoom", "anamorphic_wipe", "whip_pan_blur", "luma_wipe", "smooth_morph", "swish_wipe", "iris_reveal"],
    "vox":         ["rack_dissolve", "smooth_zoom", "whip_paper", "smooth_glide", "luma_wipe", "anamorphic_wipe", "iris_reveal", "smooth_morph"],
    "documentary": ["rack_dissolve", "smooth_zoom", "whip_paper", "smooth_glide", "luma_wipe", "anamorphic_wipe", "iris_reveal", "smooth_morph"],
    "box":         ["rack_dissolve", "smooth_zoom", "whip_paper", "smooth_glide", "luma_wipe", "anamorphic_wipe", "iris_reveal", "smooth_morph"],
    "stickman":    ["smooth_glide", "smooth_zoom", "whip_pan_blur", "iris_reveal", "smooth_morph", "swish_wipe", "paper_slide"],
    "noir":        ["film_burn", "smooth_zoom", "dip", "luma_wipe", "iris_reveal", "smooth_morph", "fade"],
    "doodle":      ["whip_paper", "smooth_glide", "swish_wipe", "smooth_zoom", "paper_slide", "fade"],
    "arcade":      ["crt_power", "vhs_glitch", "pixel_dissolve", "whip_pan_blur", "iris_reveal", "flash", "slide"],
}
_ZERO_REPEAT_CAMERAS: Dict[str, List[str]] = {
    "finance":     ["push_in", "pan_right", "pull_out", "pan_left", "drift", "dolly_drift", "breath"],
    "vox":         ["push_in", "pan_right", "pull_out", "pan_left", "drift", "dolly_drift", "breath"],
    "documentary": ["push_in", "pan_right", "pull_out", "pan_left", "drift", "dolly_drift", "breath"],
    "box":         ["push_in", "pan_right", "pull_out", "pan_left", "drift", "dolly_drift", "breath"],
    "stickman":    ["breath", "dolly_drift", "punch_react", "pan_right", "push_in", "pan_left", "pull_out"],
    "noir":        ["pan_right", "parallax_drift", "pan_left", "rise", "dolly_drift", "pull_out", "push_in"],
    "doodle":      ["breath", "dolly_drift", "pan_right", "push_in", "pan_left", "drift", "pull_out"],
    "arcade":      ["pan_right", "drift", "pan_left", "push_in", "pull_out", "dolly_drift", "breath"],
}
_ZERO_REPEAT_ENTRANCES: Dict[str, List[str]] = {
    "finance":     ["blur_focus", "ae_slide_up", "rise", "slide", "ae_scale_blur", "slide_l", "depth_focus", "fade"],
    "vox":         ["rise", "slide", "snap", "blur_focus", "slide_l", "drop", "fade", "pop"],
    "documentary": ["rise", "slide", "snap", "blur_focus", "slide_l", "drop", "fade", "pop"],
    "box":         ["rise", "slide", "snap", "blur_focus", "slide_l", "drop", "fade", "pop"],
    "stickman":    ["squash_pop", "crash_in", "ae_slide_up", "slide", "pop", "slide_l", "drop", "rise"],
    "noir":        ["fade", "depth_focus", "blur_focus", "slide", "slide_l", "ae_glow_reveal", "rise"],
    "doodle":      ["sketch_draw", "blur_reveal", "pop", "slide", "rise", "slide_l", "snap", "fade"],
    "arcade":      ["glitch_snap", "punch_zoom", "slam", "pop", "slide", "slide_l", "drop", "snap"],
}
_ZERO_REPEAT_TITLE_ENTRANCES: Dict[str, List[str]] = {
    "finance": ["blur_reveal", "word_pop", "mask", "char_reveal", "laser_reveal"],
    "arcade":  ["blur_reveal", "word_pop", "mask", "char_reveal", "laser_reveal"],
    "default": ["blur_reveal", "word_pop", "mask", "char_reveal"],
}
_ZERO_REPEAT_BIGTEXT_ENTRANCES: List[str] = ["grow", "blur_focus", "rise", "fade", "slide", "slide_l"]
_SD_NO_ENTER_TYPES: Set[str] = {
    "arrow", "string", "loops", "rule", "vline", "pin", "fly", "cross",
    "particles", "light_rays", "cursor", "camcorder_hud", "iris_spotlight",
    "hand_oval", "timeline", "character", "kicker", "stamp", "kraft_tape",
}


def _pick_distinct_token(bank: Sequence[str], recent: Sequence[str], cursor: int) -> Tuple[str, int]:
    """Select next item from `bank` avoiding the last 2 recent items (no repeats, no A-B-A ping-pong)."""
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


def _enforce_zero_repeat_choreography(scenes_out: List[Dict[str, Any]], style_key: str) -> None:
    """Global Zero-Repetition Anti-Boring Post-Pass (ALL 6 Styles):
    Guarantees 0 consecutive transition repeats (and zero A-B-A ping-pong),
    0 consecutive camera / diorama_3d.camera_move repeats,
    0 consecutive non-full-bleed layout repeats, and
    0 consecutive primary item / sibling item entrance repeats."""
    if not scenes_out:
        return
    tr_bank = _ZERO_REPEAT_TRANSITIONS.get(style_key, _ZERO_REPEAT_TRANSITIONS["finance"])
    cam_bank = _ZERO_REPEAT_CAMERAS.get(style_key, _ZERO_REPEAT_CAMERAS["finance"])
    ent_bank = _ZERO_REPEAT_ENTRANCES.get(style_key, _ZERO_REPEAT_ENTRANCES["finance"])
    title_bank = _ZERO_REPEAT_TITLE_ENTRANCES.get(style_key, _ZERO_REPEAT_TITLE_ENTRANCES["default"])
    depth_presets = ["truck_right_dolly", "crane_reveal", "hero_orbit_3d", "truck_left_dolly", "archival_float"]

    recent_tr: List[str] = []
    tr_cur = 0
    recent_cam: List[str] = []
    cam_cur = 0
    recent_d3: List[str] = []
    d3_cur = 0
    recent_d25: List[str] = []
    d25_cur = 0
    recent_primary_ent: List[str] = []
    ent_cur = 0
    title_cur = 0
    big_cur = 0
    prev_layout: Optional[str] = None

    for idx, sc in enumerate(scenes_out):
        # 1. Transitions: scene 0 = "cut", scenes 1..N-1 strictly distinct & anti-ping-pong
        if idx == 0:
            sc["transition"] = "cut"
        else:
            tr_raw = str(sc.get("transition") or "").strip().lower()
            bad_cut = (tr_raw == "cut" and (style_key != "stickman" or (recent_tr and recent_tr[-1] == "cut")))
            if (not tr_raw) or bad_cut or (tr_raw in recent_tr[-2:]):
                new_tr, tr_cur = _pick_distinct_token(tr_bank, recent_tr, tr_cur)
                sc["transition"] = new_tr
                tr_raw = new_tr
            recent_tr.append(tr_raw)

        # 2. Cameras & Diorama 3D Camera Moves: strictly zero back-to-back repeats
        d3 = sc.get("diorama_3d") if isinstance(sc.get("diorama_3d"), dict) else None
        if d3 is not None or str(sc.get("camera") or "").strip().lower() == "diorama_3d":
            if d3 is None:
                d3 = sc.setdefault("diorama_3d", {"enabled": True, "diorama": True})
            mv_raw = str(d3.get("camera_move") or "").strip().lower()
            if mv_raw == "pan_2stop":
                mv_raw = "road_pan"
                d3["camera_move"] = mv_raw
            if (not mv_raw) or (mv_raw in recent_d3[-2:]):
                new_mv, d3_cur = _pick_distinct_token(_VOX_DIORAMA_MOVES, recent_d3, d3_cur)
                old_stops = d3.get("stops") if isinstance(d3.get("stops"), list) else []
                mid_at = None
                for st_s in old_stops:
                    if isinstance(st_s, dict) and st_s.get("at") is not None:
                        mid_at = str(st_s["at"])
                        break
                _, new_stops = _build_vox_diorama_stops({}, idx, move_override=new_mv, mid_cue_override=mid_at)
                d3["camera_move"] = new_mv
                d3["stops"] = new_stops
                mv_raw = new_mv
            recent_d3.append(mv_raw)
        else:
            cam_raw = str(sc.get("camera") or "").strip().lower()
            if (not cam_raw) or (cam_raw == "still" and not sc.get("lock_camera")) or (cam_raw in recent_cam[-2:]):
                new_cam, cam_cur = _pick_distinct_token(cam_bank, recent_cam, cam_cur)
                sc["camera"] = new_cam
                cam_raw = new_cam
            recent_cam.append(cam_raw)
            d25 = sc.get("depth25d") if isinstance(sc.get("depth25d"), dict) else None
            if d25 and d25.get("preset"):
                pr = str(d25["preset"]).strip()
                if pr in recent_d25[-2:]:
                    new_pr, d25_cur = _pick_distinct_token(depth_presets, recent_d25, d25_cur)
                    d25["preset"] = new_pr
                    pr = new_pr
                recent_d25.append(pr)

        # 3. Layouts: zero consecutive repeats for non-full-bleed layouts
        lay = str(sc.get("layout") or "hero")
        items = sc.get("items") or []
        if prev_layout and lay == prev_layout and lay not in ("clean", "free", "cinematic_full"):
            new_lay, new_items = _resolve_non_repeating_layout(lay, items, prev_layout)
            sc["layout"] = new_lay
            sc["items"] = new_items
            lay = new_lay
            items = new_items
        prev_layout = lay

        # 4. Item entrances: zero consecutive primary-item repeats AND zero sibling repeats within scene
        scene_prev_ent: Optional[str] = None
        primary_done = False
        for it in items:
            if not isinstance(it, dict):
                continue
            itype = str(it.get("type") or "").strip().lower()
            if not itype or itype in _SD_NO_ENTER_TYPES:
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
            # Keep title entrances strictly within render.py's distinct kinetic title modes
            if is_title_like and raw_ent and raw_ent not in ("blur_reveal", "word_pop", "mask", "char_reveal", "laser_reveal"):
                raw_ent = ""
            avoid = list(recent_primary_ent[-2:])
            if scene_prev_ent:
                avoid.append(scene_prev_ent)

            need_pick = False
            if not raw_ent:
                need_pick = True
            elif not primary_done:
                if raw_ent in recent_primary_ent[-2:]:
                    need_pick = True
            else:
                if scene_prev_ent and raw_ent == scene_prev_ent:
                    need_pick = True

            if need_pick and not it.get("lock_enter"):
                if is_title_like:
                    chosen_e, title_cur = _pick_distinct_token(title_bank, avoid, title_cur)
                elif itype == "bigtext":
                    chosen_e, big_cur = _pick_distinct_token(_ZERO_REPEAT_BIGTEXT_ENTRANCES, avoid, big_cur)
                else:
                    chosen_e, ent_cur = _pick_distinct_token(ent_bank, avoid, ent_cur)
                it["enter"] = chosen_e
                raw_ent = chosen_e

            scene_prev_ent = raw_ent
            if not primary_done:
                recent_primary_ent.append(raw_ent)
                primary_done = True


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
    cameras = ["push_in", "pan_right", "pull_out", "pan_left", "drift", "dolly_drift", "breath"]

    scenes_out: List[Dict[str, Any]] = []
    sfx_cues: List[Dict[str, Any]] = []
    stamp_count = 0
    last_stamp_idx = -10
    prev_layout: Optional[str] = None
    noir_state: Dict[str, Any] = {"last_kind": "", "since_typo": 0, "highlight_n": 0, "chapter_n": 1}
    arcade_state: Dict[str, Any] = {"combo_used": 0}
    has_char_anchor = any(
        str(sh.get("name") or "") == "CHAR_01"
        for sh in (shots_doc.get("shots") or [] if isinstance(shots_doc, dict) else [])
    )
    total_scenes = len(analysis["scenes"])

    for idx, sc in enumerate(analysis["scenes"]):
        scene_meta: Dict[str, Any] = {}
        if style_key == "finance":
            layout, raw_items = _build_finance_scene_items(sc, dom_curr)
        elif _is_vox_family(style_key):
            layout, raw_items = _build_vox_scene_items(sc, dom_curr)
        elif style_key == "doodle":
            layout, raw_items = _build_doodle_scene_items(sc, dom_curr)
        elif style_key == "noir":
            layout, raw_items, scene_meta = _build_noir_scene_spec(
                sc, idx, total_scenes, dom_curr, str(analysis.get("topic") or ""), has_char_anchor, noir_state
            )
        elif style_key == "arcade":
            layout, raw_items, scene_meta = _build_arcade_scene_spec(
                sc, idx, total_scenes, dom_curr, str(analysis.get("topic") or ""), arcade_state
            )
        else:
            layout, raw_items = _build_stickman_or_noir_items(sc, profile, hero_enabled, style_key, dom_curr)

        # Creative Variety Law: rubber stamp at most 2x per video, >= 3 scenes apart (NEVER on finance, vox, or film-level noir!)
        text_now = sum(1 for it in raw_items if str(it.get("type", "")).lower() in _TEXT_CLUTTER_TYPES)
        if (
            sc["act"] in (0, 4)
            and stamp_count < 2
            and (idx - last_stamp_idx) >= 3
            and layout in ("hero", "focus", "chart_focus")
            and sc["density"] == "HIGH"
            and text_now < 2
            and style_key not in ("finance", "noir")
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
        is_last = (idx == total_scenes - 1)
        paced_items, extra_cuts = _distribute_scene_cues(sc, safe_items, is_hook=is_hook, is_last_scene=is_last)

        plate = sc.get("scene_plate")
        plate_used_in_items = bool(plate and any(
            (it.get("src") == plate or it.get("name") == plate) for it in paced_items
        ))
        bg = _pick_scene_surface(style_key, vox_mode, sc, idx, plate, plate_used_in_items)

        if scene_meta.get("transition"):
            tr = "cut" if idx == 0 else str(scene_meta["transition"])
        elif _is_vox_family(style_key):
            vox_transitions = ["rack_dissolve", "smooth_zoom", "whip_paper", "smooth_glide", "luma_wipe", "anamorphic_wipe"]
            tr = "cut" if idx == 0 else vox_transitions[idx % len(vox_transitions)]
        elif style_key == "finance":
            tr = "cut" if idx == 0 else transitions[idx % len(transitions)]
        else:
            tr = "cut" if idx == 0 else (sc.get("recommended_transition") or transitions[idx % len(transitions)])

        if scene_meta.get("camera"):
            cam = str(scene_meta["camera"])
        elif _is_vox_family(style_key) and sc.get("diorama_3d"):
            cam = "diorama_3d"
        elif style_key in ("doodle", "stickman"):
            living_cams = ["breath", "dolly_drift", "punch_react", "pan_right", "push_in", "pan_left", "pull_out"]
            cam = living_cams[idx % len(living_cams)]
        elif style_key == "finance" and sc.get("finance_mode") == "story":
            # Never leave a story scene frozen/static: living cinematic camera rotation matching film storytelling!
            fin_story_cams = ["push_in", "pan_right", "pull_out", "pan_left", "drift", "dolly_drift", "rise"]
            cam = fin_story_cams[idx % len(fin_story_cams)]
        elif style_key == "finance":
            # Keep 3D cinema data stages subtly alive too (rotating living cameras, zero repeats!)
            fin_data_cams = ["push_in", "drift", "pan_right", "dolly_drift", "pan_left", "pull_out"]
            cam = fin_data_cams[idx % len(fin_data_cams)]
        else:
            cam = cameras[idx % len(cameras)]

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
        for _mk in ("bg_blur", "bg_dim", "fx", "atmosphere", "depth25d"):
            if scene_meta.get(_mk) is not None:
                scene_entry[_mk] = scene_meta[_mk]
        if "captions" in scene_meta:
            scene_entry["captions"] = scene_meta["captions"]
        if _is_vox_family(style_key) and isinstance(sc.get("diorama_3d"), dict):
            _d3m = str(sc["diorama_3d"].get("mode") or vox_mode).lower()
            scene_entry["look_preset"] = "vox_dark" if _d3m == "dark" else ("vox_mix" if _d3m == "mix" else "vox_white")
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
        if style_key == "stickman" and bg != "stickman_card" and any(
            str(it.get("type", "")).lower() in ("asset", "counter", "state_swap", "bento_card") for it in paced_items
        ):
            # Subtle cinema rack-focus blur (5.2px + 16% dim) when hero cutouts/tags land on full-bleed cartoon worlds
            scene_entry["bg_focus"] = True
        if extra_cuts and not sc.get("diorama_3d") and not scene_meta.get("depth25d") and style_key != "noir":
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

    # Global Zero-Repetition Anti-Boring Choreography Pass (ALL 6 official styles!)
    _enforce_zero_repeat_choreography(scenes_out, style_key)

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
        _fp_res = _eng_styles.resolve_topic_fonts(_topic_blob, style_key)
        _font_pack_name = _fp_res[0] if isinstance(_fp_res, tuple) else str(_fp_res.get("font_pack", ""))
    except Exception:
        _font_pack_name = ""

    edit_doc: Dict[str, Any] = {
        "style": style_key,
        "aspect": aspect,
        "currency": dom_curr,
        "fps": 30,
        "cue_lead": 0.0,
        "captions": (
            "off" if style_key == "stickman"
            else ("movie_sub" if style_key == "noir"
                  else ("arcade_hud" if style_key == "arcade"
                        else ("vox_pill" if _is_vox_family(style_key) else "auto")))
        ),
        "generator": "story_director_v4_4",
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
    user_character: str = "",
    archetype: str = "",
) -> Dict[str, Any]:
    """Run the complete Story-to-Scene Director pipeline and optionally write all JSON blueprints."""
    proj = Path(project_dir).resolve()
    proj.mkdir(parents=True, exist_ok=True)

    src_lines = _resolve_lines_file(proj, lines_path)
    analysis = analyze_story(src_lines, style=style, aspect=aspect, topic=topic, mode=mode, visual_mode=visual_mode)
    shots_doc = compile_shots(
        analysis,
        style=style,
        aspect=aspect,
        topic=topic,
        mode=mode,
        user_character=user_character,
        archetype=archetype,
        project_dir=proj,
    )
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
        chars_out = (shots_doc.get("world") or {}).get("characters") or {}
        if chars_out and not (proj / "CAST.json").exists():
            p_cast = proj / "CAST.json"
            p_cast.write_text(
                json.dumps(
                    {
                        "generator": "character_designer_v4_5",
                        "style": analysis["style"],
                        "topic": shots_doc.get("topic", topic),
                        "cast": [dict(id=cid, **cinfo) for cid, cinfo in chars_out.items()],
                    },
                    ensure_ascii=False,
                    indent=2,
                ),
                encoding="utf-8",
            )
            paths["cast"] = str(p_cast)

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
    ap.add_argument("--character", default="", help="Custom user character description (overrides archetype auto-pick)")
    ap.add_argument("--archetype", default="", help="Optional character archetype from `studio.py character --list`")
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
        user_character=args.character,
        archetype=args.archetype,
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
