"""
Multi-Niche Documentary Visual, Audio, Cutout Evidence & Cinematography Bibles.

Supports universal documentary niches — never locked to a single channel style:
  1. finance      : Finance, Money, Banking, Scams, Market Crashes
  2. biography    : Biographies, Founders, Icons, Rise & Fall Profiles
  3. history      : History, Ancient/Modern Civilizations, Wars, Pivotal Events
  4. geopolitics  : Geopolitics, Intelligence, Espionage, Military Operations
  5. crime        : True Crime, Heists, Investigations, Cold Cases
  6. tech_science : Science, Tech Empires, Space, AI, Mega-Engineering
  7. business     : Corporate Empires, Startup Wars, Industrial Revolutions
"""

from __future__ import annotations

from typing import Any, Dict, List

NICHE_BIBLES: Dict[str, Dict[str, Any]] = {
    "finance": {
        "display_name": "Finance, Banking & Market Investigations",
        "color_grade": "obsidian slate shadows, warm tungsten desk lamp highlights, restrained crimson alert accents, brushed brass and banknote ink tones",
        "lighting_signature": "dramatic chiaroscuro office lighting, warm overhead tungsten pool contrasting cool monsoon blue or skyscraper dusk window light",
        "camera_vocabulary": "measured dolly push-ins, disciplined architectural tilts, overhead ledger/cheque macro inserts, authoritative portrait-office framing",
        "aerial_landmarks": "historic financial district towers, stock exchange colonnades, and bustling morning market avenues",
        "environment_props": "green banker lamps, stamped bank receipts, dot-matrix printouts, flickering CRT market tickers, stacked legal binders, mahogany trading desks",
        "cutout_style": {
            "card_bg": "#F6F1E6",
            "card_ink": "#14181F",
            "accent_hex": "#B91C1C",
            "highlight_hex": "#EAB308",
            "header_label": "FINANCIAL RECORD",
            "preferred_cutouts": ["document_excerpt", "metric_callout", "newspaper_clipping"],
        },
        "bgm_profile": {
            "intro": "audio/music/crime_and_suspense/tension_build.mp3",
            "act_1_2": "audio/music/documentary.mp3",
            "act_3_4": "audio/music/crime_and_suspense/mystery_ambient.mp3",
            "act_5": "audio/music/suspense.mp3",
            "act_6": "audio/music/history.mp3",
        },
        "keywords": ["bank", "scam", "crore", "billion", "million", "stock", "market", "rupee", "dollar", "loan", "audit", "cheque", "rbi", "fed", "crash", "fraud", "broker", "ledger", "crypto", "debt"],
    },
    "biography": {
        "display_name": "Biography, Icons & Human Journeys",
        "color_grade": "rich filmic golden-hour amber, warm skin fidelity, deep charcoal shadow roll-off, understated archival ivory tones",
        "lighting_signature": "intimate soft directional window key light, subtle golden rim separation, atmospheric sunlit dust motes in quiet rooms",
        "camera_vocabulary": "empathetic 85mm close-ups, slow breathing push-ins, reflective over-the-shoulder reveals, nostalgic archival polaroid floats",
        "aerial_landmarks": "sunlit industrial skylines, heritage boulevards, and expansive period city rooftops",
        "environment_props": "handwritten notebooks, vintage studio lamps, worn wooden workbenches, framed photographs, rain-streaked train windows, personal letters",
        "cutout_style": {
            "card_bg": "#F7F3EA",
            "card_ink": "#1C1917",
            "accent_hex": "#B45309",
            "highlight_hex": "#F59E0B",
            "header_label": "ARCHIVAL PROFILE",
            "preferred_cutouts": ["archival_photo", "quote_card", "timeline_milestone"],
        },
        "bgm_profile": {
            "intro": "audio/music/tension.mp3",
            "act_1_2": "audio/music/acoustic.mp3",
            "act_3_4": "audio/music/documentary_and_history/history_serious.mp3",
            "act_5": "audio/music/drums.mp3",
            "act_6": "audio/music/documentary.mp3",
        },
        "keywords": ["born", "childhood", "journey", "founder", "legend", "struggle", "father", "mother", "dream", "award", "biography", "life", "career", "mentor", "empire", "legacy"],
    },
    "history": {
        "display_name": "History, Civilizations & Turning Points",
        "color_grade": "painterly museum sepia-slate, weathered parchment ochre, atmospheric charcoal mist, torchlight amber and iron indigo",
        "lighting_signature": "epic volumetric shafts of light through stone arches or battlefield smoke, overcast dawn realism, natural candle and lantern warmth",
        "camera_vocabulary": "sweeping aerial horizon glides, monumental low-angle tilts, tactile parchment map pans, grounded historical crowd tableaux",
        "aerial_landmarks": "mist-shrouded historic citadels, snowbound mountain passes, and dramatic period horizons",
        "environment_props": "hand-drawn cartography maps, wax-sealed decrees, period stone architecture, archival telegraphs, weathered uniforms, museum artifacts",
        "cutout_style": {
            "card_bg": "#EFE6D5",
            "card_ink": "#1F1A14",
            "accent_hex": "#8C2D19",
            "highlight_hex": "#D97706",
            "header_label": "HISTORICAL ARCHIVE",
            "preferred_cutouts": ["newspaper_clipping", "document_excerpt", "timeline_milestone"],
        },
        "bgm_profile": {
            "intro": "audio/music/documentary_and_history/history_serious.mp3",
            "act_1_2": "audio/music/history.mp3",
            "act_3_4": "audio/music/documentary_and_history/history_serious.mp3",
            "act_5": "audio/music/revolution.mp3",
            "act_6": "audio/music/history.mp3",
        },
        "keywords": ["century", "empire", "king", "war", "treaty", "battle", "independence", "colonial", "dynasty", "1947", "1971", "1984", "ancient", "revolution", "army", "kingdom", "british"],
    },
    "geopolitics": {
        "display_name": "Geopolitics, Intelligence & Military Ops",
        "color_grade": "tactical steel navy, cold glacier cyan, sodium-vapor radar amber, high-contrast midnight charcoal",
        "lighting_signature": "crisp tactical war-room overhead glow, stark satellite-blue rim light, high-altitude overcast mist and floodlight beams",
        "camera_vocabulary": "commanding strategic map sweeps, tense situation-room OTS cuts, crisp macro inserts on radar/cables, disciplined slow push-ins",
        "aerial_landmarks": "high-altitude border ridges, fortified diplomatic quarters, and sweeping coastal radar horizons",
        "environment_props": "topographic ridge maps, encrypted telex dispatches, radar consoles, classified red-stamped dossiers, mountain bunkers, embassy corridors",
        "cutout_style": {
            "card_bg": "#F1F5F9",
            "card_ink": "#0F172A",
            "accent_hex": "#DC2626",
            "highlight_hex": "#0284C7",
            "header_label": "DECLASSIFIED BRIEF",
            "preferred_cutouts": ["document_excerpt", "metric_callout", "timeline_milestone"],
        },
        "bgm_profile": {
            "intro": "audio/music/crime_and_suspense/tension_build.mp3",
            "act_1_2": "audio/music/crime_and_suspense/mystery_ambient.mp3",
            "act_3_4": "audio/music/tension.mp3",
            "act_5": "audio/music/action.mp3",
            "act_6": "audio/music/documentary_and_history/history_serious.mp3",
        },
        "keywords": ["border", "spy", "raw", "cia", "isi", "operation", "missile", "glacier", "siachen", "intelligence", "embassy", "treaty", "sanction", "navy", "airforce", "geopolitics", "secret"],
    },
    "crime": {
        "display_name": "True Crime, Heists & Forensic Mysteries",
        "color_grade": "deep noir charcoal, wet asphalt midnight blue, sodium streetlight amber, restrained forensic crimson",
        "lighting_signature": "low-key venetian-blind shadow bars, moody rainy neon reflections on wet glass, stark single-bulb interrogation contrast",
        "camera_vocabulary": "prowling lateral tracking shots, unsettling slow-creep close-ups, forensic overhead evidence table drops, tense silence holds",
        "aerial_landmarks": "rain-slicked metropolitan avenues, shadowed stone museum facades, and sodium-lit midnight streets",
        "environment_props": "case file folders, red-string evidence pins, rain-soaked streetlamps, tape recorders, fingerprint cards, police dispatch radios",
        "cutout_style": {
            "card_bg": "#F4EFE6",
            "card_ink": "#111317",
            "accent_hex": "#991B1B",
            "highlight_hex": "#CA8A04",
            "header_label": "CASE EXHIBIT",
            "preferred_cutouts": ["document_excerpt", "archival_photo", "newspaper_clipping"],
        },
        "bgm_profile": {
            "intro": "audio/music/suspense.mp3",
            "act_1_2": "audio/music/mystery.mp3",
            "act_3_4": "audio/music/crime_and_suspense/mystery_ambient.mp3",
            "act_5": "audio/music/crime_and_suspense/tension_build.mp3",
            "act_6": "audio/music/documentary.mp3",
        },
        "keywords": ["murder", "heist", "police", "detective", "cbi", "fbi", "prison", "gang", "suspect", "evidence", "victim", "crime", "robbery", "mafia", "investigation", "witness"],
    },
    "tech_science": {
        "display_name": "Science, Technology & Mega-Engineering",
        "color_grade": "clean deep-space slate, crisp laboratory silver-blue, precision copper-amber circuitry accents, studio dark graphite",
        "lighting_signature": "clean volumetric lab illumination, soft server-rack rim glow, bright horizon light over aerospace or cleanroom silhouettes",
        "camera_vocabulary": "precision orbital glides, macro mechanical/chip depth pushes, architectural scale tilts, sleek multi-layer parallax pans",
        "aerial_landmarks": "sleek research campuses, steel aerospace launch complexes, and twilight tech-corridor skylines",
        "environment_props": "blueprint schematics, silicon wafers, mission control telemetry boards, orbital trajectories, cleanroom glass, prototype hardware",
        "cutout_style": {
            "card_bg": "#F8FAFC",
            "card_ink": "#0F172A",
            "accent_hex": "#0369A1",
            "highlight_hex": "#0EA5E9",
            "header_label": "TECHNICAL DATA",
            "preferred_cutouts": ["metric_callout", "document_excerpt", "timeline_milestone"],
        },
        "bgm_profile": {
            "intro": "audio/music/tension.mp3",
            "act_1_2": "audio/music/tech_and_corporate/tech_modern.mp3",
            "act_3_4": "audio/music/tech.mp3",
            "act_5": "audio/music/synthwave.mp3",
            "act_6": "audio/music/documentary.mp3",
        },
        "keywords": ["ai", "chip", "semiconductor", "rocket", "nasa", "isro", "algorithm", "quantum", "software", "engineer", "satellite", "reactor", "nuclear", "internet", "robot", "science"],
    },
    "business": {
        "display_name": "Business Empires, Startup Wars & Collapses",
        "color_grade": "executive charcoal-slate, warm boardroom walnut, glass-tower twilight teal, disciplined gold/crimson emphasis",
        "lighting_signature": "architectural glass-wall daylight fading to nocturnal boardroom tungsten, sharp rim lighting on executive silhouettes",
        "camera_vocabulary": "confident low-angle tower tilts, smooth boardroom tracking moves, sharp product/contract inserts, crisp portrait-office framing",
        "aerial_landmarks": "glass corporate headquarters, bustling shipping ports, and dusk metropolitan business districts",
        "environment_props": "glass boardroom tables, product prototypes, quarterly pitch decks, factory assembly lines, shipping containers, retail storefronts",
        "cutout_style": {
            "card_bg": "#F8F6F1",
            "card_ink": "#18181B",
            "accent_hex": "#C2410C",
            "highlight_hex": "#EAB308",
            "header_label": "CORPORATE FILING",
            "preferred_cutouts": ["metric_callout", "newspaper_clipping", "quote_card"],
        },
        "bgm_profile": {
            "intro": "audio/music/crime_and_suspense/tension_build.mp3",
            "act_1_2": "audio/music/tech_and_corporate/tech_modern.mp3",
            "act_3_4": "audio/music/documentary_and_history/history_serious.mp3",
            "act_5": "audio/music/suspense.mp3",
            "act_6": "audio/music/documentary.mp3",
        },
        "keywords": ["company", "ceo", "startup", "brand", "factory", "merger", "ipo", "revenue", "valuation", "monopoly", "business", "retail", "store", "competitor", "patent", "corporate"],
    },
    "commercial": {
        "display_name": "Commercials, Brand Ads & Service Promos",
        "color_grade": "crisp high-key commercial daylight contrast, clean skin fidelity, vibrant trust-gold highlights, neutral concrete and glass clarity",
        "lighting_signature": "bright 5600K commercial daylight and warm golden-hour rim light with clean high-visibility shadow detail",
        "camera_vocabulary": "snappy 1.0x real-time 3-cut hooks, uplifting gimbal push-ins, smooth tracking sweeps, extreme macro quality proofs, crisp exterior reveals",
        "aerial_landmarks": "modern residential and commercial rooftops, clean urban service sites, and sunlit architectural exteriors",
        "environment_props": "uniformed technicians, brand-clean tools and surfaces, spotless treated concrete roofs, trust badges, customer handshakes, family lifestyle terraces",
        "cutout_style": {
            "card_bg": "#0F172A",
            "card_ink": "#F8FAFC",
            "accent_hex": "#FACC15",
            "highlight_hex": "#38BDF8",
            "header_label": "BRAND PROOF",
            "preferred_cutouts": ["metric_callout", "timeline_milestone", "quote_card"],
        },
        "bgm_profile": {
            "intro": "audio/music/tech_and_corporate/tech_modern.mp3",
            "act_1_2": "audio/music/acoustic.mp3",
            "act_3_4": "audio/music/tech_and_corporate/tech_modern.mp3",
            "act_5": "audio/music/acoustic.mp3",
            "act_6": "audio/music/acoustic.mp3",
        },
        "keywords": ["waterproof", "commercial", "warranty", "guarantee", "service", "contact", "call", "offer", "book", "discount", "construction", "clinic", "product", "customer", "promo", "brand"],
    },
}


def detect_niche(text: str, explicit_niche: str = "auto") -> str:
    """Resolve user-specified niche or auto-detect best documentary niche from script/topic."""
    cleaned = (explicit_niche or "auto").strip().lower().replace("-", "_").replace(" ", "_")
    if cleaned in NICHE_BIBLES:
        return cleaned

    aliases = {
        "money": "finance",
        "banking": "finance",
        "scam": "finance",
        "bio": "biography",
        "profile": "biography",
        "war": "history",
        "historical": "history",
        "spy": "geopolitics",
        "military": "geopolitics",
        "true_crime": "crime",
        "mystery": "crime",
        "tech": "tech_science",
        "science": "tech_science",
        "corporate": "business",
        "startup": "business",
        "ad": "commercial",
        "ads": "commercial",
        "commercial_ad": "commercial",
        "commercial_ads": "commercial",
        "promo": "commercial",
        "brand": "commercial",
    }
    if cleaned in aliases:
        return aliases[cleaned]

    lower = text.lower()
    scores: Dict[str, int] = {}
    for niche_key, bible in NICHE_BIBLES.items():
        scores[niche_key] = sum(1 for kw in bible["keywords"] if kw in lower)

    best_niche = max(scores, key=lambda k: scores[k])
    return best_niche if scores[best_niche] > 0 else "finance"


def get_niche_bible(niche: str) -> Dict[str, Any]:
    key = detect_niche("", niche) if niche != "auto" else "finance"
    return NICHE_BIBLES.get(key, NICHE_BIBLES["finance"])


VISUAL_STYLES: Dict[str, Dict[str, Any]] = {
    "cinematic_2d": {
        "display_name": "AniDoc Crisp Black-Ink 2D Graphic-Novel Documentary",
        "style_lock": (
            "consistent 2D graphic-novel documentary illustration with uniform crisp fine-to-medium black ink outlines "
            "(1.5-2.5px line weight) on every character, facial fold, clothing crease, vehicle, building, and prop, "
            "clean two-tone cel shading with flat matte muted color fills and soft atmospheric lighting gradient washes, "
            "realistic grounded human proportions and authentic regional facial anatomy (European ligne-claire / Indian "
            "graphic-novel documentary style, strictly uniform 2D cel-shaded ink artwork — NEVER soft oil-painting smudges, "
            "NEVER photorealistic live-action film, NEVER 3D CGI render shine, NEVER chibi/cartoon)"
        ),
        "turnaround_style": (
            "consistent 2D graphic-novel character turnaround sheet with uniform crisp black ink outlines (1.5-2.5px), "
            "clean two-tone cel shading, flat matte color fills, and realistic facial anatomy (strictly 2D cel-shaded ink "
            "illustration matching STYLE_REF_01 — NEVER photorealistic photo, NEVER soft oil brushwork, NEVER 3D CGI)"
        ),
        "environment_style": (
            "consistent 2D graphic-novel establishing plate with uniform crisp black ink architectural linework (1.5-2.5px), "
            "clean two-tone cel shading, flat matte earth/slate fills, and soft atmospheric depth haze (strictly 2D cel-shaded "
            "ink illustration matching STYLE_REF_01 — NEVER photorealistic live-action, NEVER soft oil smudges)"
        ),
        "style_anchor_cue": (
            "Master 2D Graphic-Novel Ink & Cel-Shading Style Anchor: uniform crisp 2px black ink contours on architecture, "
            "trees, props, and faces; clean two-tone matte cel shading with subtle atmospheric gradient wash"
        ),
        "composition_cue": "crisp inked foreground-midground-background 2.5D staging with clean two-tone cel shadows and atmospheric lighting wash",
        "cutout_designs": ["anidoc_era_title", "anidoc_corner_tag", "anidoc_floating_name", "stat_callout", "lower_third_subject", "polaroid_pin", "comparison_card", "growth_chart", "newspaper_strip", "timeline_milestone", "quote_highlight", "redacted_dossier"],
        "qa_marker": "black ink outlines",
    },
    "painterly_2d": {
        "display_name": "Hand-Painted Brushwork 2.5D Illustrated Documentary",
        "style_lock": (
            "cinematic semi-realistic 2D illustrated documentary animation, hand-painted graphic novel brushwork "
            "with crisp dark ink linework and visible painted brushstrokes, realistic human proportions and authentic "
            "regional facial anatomy, rich 2.5D layered depth and atmospheric perspective, strictly illustrated 2D artwork "
            "(NEVER photorealistic live-action film or stock photography)"
        ),
        "turnaround_style": "Portrait-Office semi-realistic 2D illustrated documentary character turnaround sheet with crisp dark ink linework (strictly 2D illustration, NOT photorealistic photo)",
        "environment_style": "cinematic semi-realistic 2D illustrated documentary establishing plate, painterly 3-layer 2.5D depth (strictly 2D illustration, NOT live-action)",
        "style_anchor_cue": "Master Hand-Painted 2D Graphic-Novel Style Anchor: tactile gouache brushwork with crisp dark ink contours",
        "composition_cue": "3-layer foreground-midground-background 2.5D parallax staging with atmospheric rim lighting and painted brushwork",
        "cutout_designs": ["stat_callout", "lower_third_subject", "polaroid_pin", "comparison_card", "growth_chart", "newspaper_strip", "timeline_milestone", "quote_highlight", "redacted_dossier"],
        "qa_marker": "2D illustrated documentary",
    },
    "vox_collage": {
        "display_name": "Vox / Paper Collage & Halftone Editorial",
        "style_lock": (
            "editorial paper-collage documentary aesthetic on warm tactile paper grain, high-contrast black-and-white "
            "halftone ink subjects layered against bold giant geometric color orbs, pinned archival map fragments, "
            "and subtle projector light-cone overlays"
        ),
        "turnaround_style": "editorial paper-collage portrait sheet, crisp halftone ink shading over warm archival paper",
        "environment_style": "editorial paper-collage documentary environment plate, tactile paper grain, geometric accent blocks",
        "composition_cue": "editorial Swiss collage framing with tactile paper edges, selective monochrome isolation, and generous negative space",
        "cutout_designs": ["newspaper_strip", "polaroid_pin", "metric_badge", "redacted_dossier"],
        "qa_marker": "editorial paper-collage",
    },
    "noir_dossier": {
        "display_name": "Suspense Noir & Declassified Dossier",
        "style_lock": (
            "moody chiaroscuro documentary thriller illustration, deep obsidian shadows, rain-slicked sodium streetlights, "
            "venetian-blind light slashes, dramatic single-bulb interrogation contrast, and restrained forensic crimson highlights"
        ),
        "turnaround_style": "chiaroscuro documentary thriller portrait sheet, dramatic rim light and deep obsidian shadow contrast",
        "environment_style": "chiaroscuro documentary thriller environment plate, moody architectural shadows and atmospheric light rays",
        "composition_cue": "tight shadows, low-key rim silhouette framing, and red-string investigative evidence focus",
        "cutout_designs": ["redacted_dossier", "polaroid_pin", "newspaper_strip", "metric_badge"],
        "qa_marker": "chiaroscuro documentary thriller",
    },
    "minimal_editorial": {
        "display_name": "Minimal Architectural Ink & Editorial Slate",
        "style_lock": (
            "refined architectural ink and gouache documentary illustration on matte warm-ivory canvas, "
            "clean expressive linework, restrained two-tone slate and spot-amber palette, expansive clean negative space"
        ),
        "turnaround_style": "architectural ink and gouache portrait sheet on matte warm-ivory canvas with clean expressive linework",
        "environment_style": "architectural ink and gouache environment plate on warm-ivory paper with restrained slate and amber palette",
        "composition_cue": "minimalist architectural balance with a single high-contrast focal anchor and clean uncluttered margins",
        "cutout_designs": ["metric_badge", "redacted_dossier", "newspaper_strip", "polaroid_pin"],
        "qa_marker": "architectural ink and gouache",
    },
    "photoreal_commercial": {
        "display_name": "Photorealistic Commercial & Brand Ad Cinema",
        "style_lock": (
            "photorealistic high-clarity commercial cinematography shot on Sony FX3 35mm-90mm cinema lenses, "
            "natural 5600K daylight and warm late-afternoon skin tones, sharp real-world surface textures, "
            "clean lower-third negative space for overlays, zero baked-in AI text or distorted labels"
        ),
        "turnaround_style": "photorealistic commercial casting reference sheet, clean neutral studio backdrop, natural wardrobe consistency",
        "environment_style": "photorealistic architectural commercial location plate, crisp daylight exposure, balanced negative space",
        "composition_cue": "clean commercial rule-of-thirds framing with dedicated lower-third CTA clearance and zero on-screen gibberish text",
        "cutout_designs": ["metric_badge", "polaroid_pin", "newspaper_strip", "redacted_dossier"],
        "qa_marker": "photorealistic high-clarity commercial",
    },
}


def resolve_visual_style(style: str = "cinematic_2d") -> str:
    s = (style or "cinematic_2d").strip().lower().replace("-", "_").replace(" ", "_")
    aliases = {
        "default": "cinematic_2d",
        "2d": "cinematic_2d",
        "anidoc": "cinematic_2d",
        "anidoc_ink": "cinematic_2d",
        "graphic_novel": "cinematic_2d",
        "painterly": "painterly_2d",
        "vox": "vox_collage",
        "collage": "vox_collage",
        "box": "vox_collage",
        "noir": "noir_dossier",
        "crime": "noir_dossier",
        "dossier": "noir_dossier",
        "minimal": "minimal_editorial",
        "editorial": "minimal_editorial",
        "ink": "minimal_editorial",
        "commercial": "photoreal_commercial",
        "photoreal": "photoreal_commercial",
        "ad": "photoreal_commercial",
    }
    s = aliases.get(s, s)
    return s if s in VISUAL_STYLES else "cinematic_2d"


def get_visual_style(style: str = "cinematic_2d") -> Dict[str, Any]:
    key = resolve_visual_style(style)
    return {"id": key, **VISUAL_STYLES[key]}


def list_visual_styles() -> List[Dict[str, str]]:
    return [
        {"id": k, "display_name": v["display_name"], "composition_cue": v["composition_cue"]}
        for k, v in VISUAL_STYLES.items()
    ]


def list_niches() -> List[Dict[str, str]]:
    return [
        {"id": k, "display_name": v["display_name"], "color_grade": v["color_grade"]}
        for k, v in NICHE_BIBLES.items()
    ]
