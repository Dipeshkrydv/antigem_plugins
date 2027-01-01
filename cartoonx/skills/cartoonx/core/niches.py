"""
Multi-Niche Universal Story, Documentary, Drama, Thriller, Mythology, Sci-Fi & Ad Visual/Audio Bibles (v3.1.0).

Supports 14 universal storytelling genres — never locked to a single channel style:
  1. finance         : Finance, Money, Banking, Scams, Market Crashes
  2. biography       : Biographies, Founders, Icons, Rise & Fall Profiles
  3. history         : History, Ancient/Modern Civilizations, Wars, Pivotal Events
  4. geopolitics     : Geopolitics, Intelligence, Espionage, Military Operations
  5. crime           : True Crime, Heists, Investigations, Cold Cases
  6. tech_science    : Science, Tech Empires, Space, AI, Mega-Engineering
  7. business        : Corporate Empires, Startup Wars, Industrial Revolutions
  8. commercial      : Brand Ads, Product Promos & Service Commercials
  9. moral_story     : Moral Stories, Rural Life & Emotional Parables
 10. thriller_horror : Psychological Thrillers, Horror & Paranormal Suspense
 11. mythology_epic  : Mythology, Sacred Epics, Folklore & Ancient Legends
 12. sci_fi_fantasy  : Sci-Fi, Cyberpunk, Dystopia, Space & High Fantasy
 13. psychology_mind : Dark Psychology, Human Behavior, Habits & Mind Hacks
 14. drama_emotional : Modern Family Drama, Relationships, Motivation & Life Lessons
"""

from __future__ import annotations

from typing import Any, Dict, List

NICHE_BIBLES: Dict[str, Dict[str, Any]] = {
    "finance": {
        "display_name": "Finance, Banking & Market Investigations",
        "color_grade": "obsidian slate shadows, warm tungsten desk lamp highlights, restrained crimson alert accents, brushed brass and banknote ink tones",
        "color_palette_bible": {
            "palette_id": "PALETTE_FINANCE_OBSIDIAN_AMBER",
            "shadow_hex": "#0E141B",
            "midtone_hex": "#283340",
            "surface_hex": "#D9CFBE",
            "key_highlight_hex": "#E2A64F",
            "single_accent_hex": "#B91C1C",
            "temperature_lock": "warm 3400K tungsten key vs cool 6200K slate shadows",
            "palette_lock_prompt": "Unified Palette [PALETTE_FINANCE_OBSIDIAN_AMBER]: obsidian slate shadows (#0E141B), muted steel midtones (#283340), warm parchment surfaces (#D9CFBE), tungsten amber key (#E2A64F), restrained crimson accent (#B91C1C)",
            "ffmpeg_balance": "rs=-0.012:gs=-0.004:bs=0.022:rm=0.006:gm=0.002:bm=-0.010:rh=0.026:gh=0.010:bh=-0.022",
        },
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
        "color_palette_bible": {
            "palette_id": "PALETTE_BIO_WARM_IVORY_AMBER",
            "shadow_hex": "#1A1614",
            "midtone_hex": "#4B3F35",
            "surface_hex": "#E7DEC8",
            "key_highlight_hex": "#E4A853",
            "single_accent_hex": "#B45309",
            "temperature_lock": "warm 3600K golden window key vs deep warm charcoal shadows",
            "palette_lock_prompt": "Unified Palette [PALETTE_BIO_WARM_IVORY_AMBER]: deep charcoal shadows (#1A1614), warm umber midtones (#4B3F35), archival ivory surfaces (#E7DEC8), golden-hour amber key (#E4A853), ochre accent (#B45309)",
            "ffmpeg_balance": "rs=0.014:gs=0.004:bs=-0.018:rm=0.010:gm=0.004:bm=-0.014:rh=0.030:gh=0.012:bh=-0.026",
        },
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
        "color_palette_bible": {
            "palette_id": "PALETTE_HISTORY_PARCHMENT_SLATE",
            "shadow_hex": "#1B1917",
            "midtone_hex": "#47433B",
            "surface_hex": "#DDD0B6",
            "key_highlight_hex": "#D49B4B",
            "single_accent_hex": "#8C2D19",
            "temperature_lock": "museum overcast dawn skylight vs torchlight amber warmth",
            "palette_lock_prompt": "Unified Palette [PALETTE_HISTORY_PARCHMENT_SLATE]: iron-charcoal shadows (#1B1917), weathered slate midtones (#47433B), museum parchment (#DDD0B6), lantern amber key (#D49B4B), burnt rust accent (#8C2D19)",
            "ffmpeg_balance": "rs=0.018:gs=0.008:bs=-0.022:rm=0.012:gm=0.004:bm=-0.016:rh=0.022:gh=0.008:bh=-0.020",
        },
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
        "color_palette_bible": {
            "palette_id": "PALETTE_GEO_TACTICAL_NAVY",
            "shadow_hex": "#0B131E",
            "midtone_hex": "#24364A",
            "surface_hex": "#C8D4E0",
            "key_highlight_hex": "#D89B3C",
            "single_accent_hex": "#DC2626",
            "temperature_lock": "cold 6800K steel-blue war-room shadows vs sodium radar amber highlights",
            "palette_lock_prompt": "Unified Palette [PALETTE_GEO_TACTICAL_NAVY]: midnight navy shadows (#0B131E), tactical steel midtones (#24364A), cold silver-mist surfaces (#C8D4E0), radar amber key (#D89B3C), classified red accent (#DC2626)",
            "ffmpeg_balance": "rs=-0.022:gs=-0.004:bs=0.032:rm=-0.012:gm=0.002:bm=0.018:rh=0.016:gh=0.006:bh=-0.014",
        },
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
        "color_palette_bible": {
            "palette_id": "PALETTE_CRIME_NOIR_SODIUM",
            "shadow_hex": "#0A0E14",
            "midtone_hex": "#222B36",
            "surface_hex": "#CFC7B8",
            "key_highlight_hex": "#D9933A",
            "single_accent_hex": "#991B1B",
            "temperature_lock": "rainy 6500K asphalt indigo night vs 2800K sodium streetlamp key",
            "palette_lock_prompt": "Unified Palette [PALETTE_CRIME_NOIR_SODIUM]: deep noir charcoal (#0A0E14), wet midnight blue midtones (#222B36), muted evidence-paper surfaces (#CFC7B8), sodium amber key (#D9933A), forensic crimson accent (#991B1B)",
            "ffmpeg_balance": "rs=-0.018:gs=0.002:bs=0.030:rm=-0.006:gm=0.002:bm=0.010:rh=0.028:gh=0.008:bh=-0.024",
        },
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
        "color_palette_bible": {
            "palette_id": "PALETTE_TECH_GRAPHITE_CYAN",
            "shadow_hex": "#0D1520",
            "midtone_hex": "#2A3B4D",
            "surface_hex": "#D6E2EC",
            "key_highlight_hex": "#38BDF8",
            "single_accent_hex": "#D97706",
            "temperature_lock": "crisp 5800K cleanroom studio daylight vs copper-amber instrument rim",
            "palette_lock_prompt": "Unified Palette [PALETTE_TECH_GRAPHITE_CYAN]: dark graphite shadows (#0D1520), steel-blue midtones (#2A3B4D), laboratory silver surfaces (#D6E2EC), crisp sky-cyan key (#38BDF8), copper-amber accent (#D97706)",
            "ffmpeg_balance": "rs=-0.016:gs=0.002:bs=0.026:rm=-0.008:gm=0.004:bm=0.014:rh=0.008:gh=0.008:bh=0.012",
        },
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
        "color_palette_bible": {
            "palette_id": "PALETTE_BUSINESS_WALNUT_TEAL",
            "shadow_hex": "#11161D",
            "midtone_hex": "#2E3A44",
            "surface_hex": "#DDD6C9",
            "key_highlight_hex": "#D9A441",
            "single_accent_hex": "#C2410C",
            "temperature_lock": "twilight 5600K glass-tower teal vs warm 3400K walnut boardroom tungsten",
            "palette_lock_prompt": "Unified Palette [PALETTE_BUSINESS_WALNUT_TEAL]: executive charcoal shadows (#11161D), twilight teal-slate midtones (#2E3A44), warm ivory paper (#DDD6C9), brass gold key (#D9A441), burnt terracotta accent (#C2410C)",
            "ffmpeg_balance": "rs=-0.010:gs=0.002:bs=0.018:rm=0.006:gm=0.004:bm=-0.008:rh=0.024:gh=0.010:bh=-0.018",
        },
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
        "color_palette_bible": {
            "palette_id": "PALETTE_COMMERCIAL_DAYLIGHT_GOLD",
            "shadow_hex": "#131C2B",
            "midtone_hex": "#4B5563",
            "surface_hex": "#F1F5F9",
            "key_highlight_hex": "#FACC15",
            "single_accent_hex": "#0284C7",
            "temperature_lock": "crisp 5600K commercial daylight key vs warm late-afternoon gold rim",
            "palette_lock_prompt": "Unified Palette [PALETTE_COMMERCIAL_DAYLIGHT_GOLD]: deep slate shadows (#131C2B), neutral architectural midtones (#4B5563), crisp daylight surfaces (#F1F5F9), trust-gold highlights (#FACC15), clean brand-sky accent (#0284C7)",
            "ffmpeg_balance": "rs=-0.008:gs=0.000:bs=0.012:rm=0.004:gm=0.004:bm=-0.004:rh=0.014:gh=0.010:bh=-0.008",
        },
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
    "moral_story": {
        "display_name": "Moral Stories, Rural Life & Emotional Human Tales",
        "color_grade": "warm golden-hour sunrise amber, earthy terracotta and lush crop green, soft mist highlights, soulful natural skin fidelity",
        "color_palette_bible": {
            "palette_id": "PALETTE_MORAL_GOLDEN_SUNRISE",
            "shadow_hex": "#1D1A16",
            "midtone_hex": "#4E4639",
            "surface_hex": "#EFE6D4",
            "key_highlight_hex": "#F4B956",
            "single_accent_hex": "#C26D2E",
            "temperature_lock": "warm 3400K golden sunrise/sunset key vs soft earthy green-umber shadows",
            "palette_lock_prompt": "Unified Palette [PALETTE_MORAL_GOLDEN_SUNRISE]: deep earthy shadows (#1D1A16), warm soil-umber midtones (#4E4639), natural cream surfaces (#EFE6D4), golden sunrise amber key (#F4B956), terracotta accent (#C26D2E)",
            "ffmpeg_balance": "rs=0.010:gs=0.004:bs=-0.012:rm=0.008:gm=0.004:bm=-0.010:rh=0.022:gh=0.010:bh=-0.018",
        },
        "lighting_signature": "warm natural golden-hour dawn and late-afternoon sunlight filtering through trees, mist, and open courtyards with gentle rim light",
        "camera_vocabulary": "intimate 50mm-85mm human close-ups, gentle golden-hour establishing wides, tactile macro inserts on hands and nature, empathetic slow push-ins",
        "aerial_landmarks": "sunlit village fields, quiet earthen lanes, palm groves, courtyards, and distant morning horizons",
        "environment_props": "terracotta clay pots, village wells, wooden charpoys, brass vessels, farm tools, lanterns, leafy trees, and songbirds",
        "cutout_style": {
            "card_bg": "#F7F2E7",
            "card_ink": "#1C1917",
            "accent_hex": "#C26D2E",
            "highlight_hex": "#F4B956",
            "header_label": "MORAL STORY",
            "preferred_cutouts": ["editorial_frosted_callout", "minimal_type_pin", "speech_bubble"],
        },
        "bgm_profile": {
            "intro": "audio/music/acoustic.mp3",
            "act_1_2": "audio/music/acoustic.mp3",
            "act_3_4": "audio/music/documentary.mp3",
            "act_5": "audio/music/acoustic.mp3",
            "act_6": "audio/music/acoustic.mp3",
        },
        "keywords": [
            "moral", "kahani", "story", "neki", "kindness", "kisan", "farmer", "gaon", "village",
            "khet", "tubewell", "matka", "pakshi", "chidiya", "bird", "ped", "tree", "garib", "poor",
            "kaka", "baba", "dadi", "karma", "seekh", "lesson", "sacrifice", "honest", "imaandar",
            "insaniyat", "madad", "help", "pyaase", "paani", "water", "fasal", "harvest", "seed", "beej",
            "किसान", "गांव", "कहानी", "नेकी", "मदद", "सीख", "गरीब", "पक्षी", "मटका", "पेड़", "पानी",
        ],
    },
    "thriller_horror": {
        "display_name": "Psychological Thrillers, Horror & Paranormal Suspense",
        "color_grade": "abyssal midnight teal-black shadows, cold moonlight fog, eerie amber flashlight beam, visceral blood-crimson danger accent",
        "color_palette_bible": {
            "palette_id": "PALETTE_THRILLER_ABYSS_CRIMSON",
            "shadow_hex": "#070B10",
            "midtone_hex": "#1B2834",
            "surface_hex": "#B8C4CC",
            "key_highlight_hex": "#E0A458",
            "single_accent_hex": "#B91C1C",
            "temperature_lock": "cold 7200K moonlit fog shadows vs isolated 2900K flashlight amber beam",
            "palette_lock_prompt": "Unified Palette [PALETTE_THRILLER_ABYSS_CRIMSON]: abyssal ink shadows (#070B10), cold fog-slate midtones (#1B2834), pale moonlit surfaces (#B8C4CC), narrow flashlight amber key (#E0A458), danger crimson accent (#B91C1C)",
            "ffmpeg_balance": "rs=-0.024:gs=0.002:bs=0.036:rm=-0.010:gm=0.004:bm=0.016:rh=0.018:gh=0.006:bh=-0.018",
        },
        "lighting_signature": "stark narrow flashlight cones, flickering hallway fluorescent tubes, deep negative-space darkness, backlit silhouettes through mist",
        "camera_vocabulary": "creeping Dutch-angle push-ins, claustrophobic over-the-shoulder reveals, sudden whip-pan shocks, eerie slow-drift wide hallways",
        "aerial_landmarks": "fog-choked midnight highways, abandoned hill mansions, rain-lashed railway crossings, silent misted forests",
        "environment_props": "flickering lanterns, half-open wooden doors, cracked mirrors, antique wall clocks, rain-streaked windows, forgotten diaries",
        "cutout_style": {
            "card_bg": "#11161E",
            "card_ink": "#F1F5F9",
            "accent_hex": "#DC2626",
            "highlight_hex": "#F59E0B",
            "header_label": "CASE RECORD",
            "preferred_cutouts": ["redacted_dossier", "minimal_type_pin", "editorial_frosted_callout"],
        },
        "bgm_profile": {
            "intro": "audio/music/crime_and_suspense/tension_build.mp3",
            "act_1_2": "audio/music/crime_and_suspense/mystery_ambient.mp3",
            "act_3_4": "audio/music/tech_and_corporate/dark_synth.mp3",
            "act_5": "audio/music/crime_and_suspense/tension_build.mp3",
            "act_6": "audio/music/crime_and_suspense/mystery_ambient.mp3",
        },
        "keywords": [
            "horror", "ghost", "haunted", "thriller", "nightmare", "curse", "shadow", "midnight",
            "creepy", "paranormal", "demon", "killer", "stalker", "scary", "trapped", "mystery",
            "भूत", "डरावनी", "डर", "रहस्य", "खौफ", "अंधेरा", "शाप", "आधी रात",
        ],
    },
    "mythology_epic": {
        "display_name": "Mythology, Sacred Epics & Ancient Legends",
        "color_grade": "celestial saffron-gold divine glow, royal temple sandstone, sacred peacock indigo-teal dusk, warm vermilion and bronze accents",
        "color_palette_bible": {
            "palette_id": "PALETTE_MYTH_SAFFRON_INDIGO",
            "shadow_hex": "#14182B",
            "midtone_hex": "#3B4A6B",
            "surface_hex": "#EFE2C6",
            "key_highlight_hex": "#F5B942",
            "single_accent_hex": "#C84B1A",
            "temperature_lock": "sacred 3200K golden temple oil-lamp & divine sun-ray glow vs deep royal indigo dusk",
            "palette_lock_prompt": "Unified Palette [PALETTE_MYTH_SAFFRON_INDIGO]: royal indigo shadows (#14182B), twilight slate-blue midtones (#3B4A6B), temple sandstone cream (#EFE2C6), divine saffron-gold key (#F5B942), vermilion accent (#C84B1A)",
            "ffmpeg_balance": "rs=-0.008:gs=-0.002:bs=0.018:rm=0.010:gm=0.004:bm=-0.008:rh=0.032:gh=0.016:bh=-0.024",
        },
        "lighting_signature": "dramatic volumetric sunbeams piercing temple arches and river mist, flickering brass oil-diyas, ethereal golden rim halos",
        "camera_vocabulary": "sweeping grand crane reveals, monumental low-angle hero tilts, reverent 85mm close-ups, flowing battle and chariot tracking glides",
        "aerial_landmarks": "misty sacred rivers at dawn, carved sandstone temple citadels, ancient forest ashrams, celestial storm skies",
        "environment_props": "brass oil lamps, carved stone pillars, sacred flutes and bows, lotus ponds, palm-leaf manuscripts, ancient war chariots",
        "cutout_style": {
            "card_bg": "#F6EDD9",
            "card_ink": "#1B1610",
            "accent_hex": "#C84B1A",
            "highlight_hex": "#EAB308",
            "header_label": "EPIC CHRONICLE",
            "preferred_cutouts": ["editorial_frosted_callout", "minimal_type_pin", "quote_highlight"],
        },
        "bgm_profile": {
            "intro": "audio/music/epic_and_action/action_drums.mp3",
            "act_1_2": "audio/music/documentary_and_history/history_serious.mp3",
            "act_3_4": "audio/music/documentary.mp3",
            "act_5": "audio/music/epic_and_action/action_drums.mp3",
            "act_6": "audio/music/acoustic.mp3",
        },
        "keywords": [
            "mythology", "krishna", "radha", "shiva", "rama", "ramayana", "mahabharata", "hanuman",
            "god", "goddess", "temple", "divine", "epic", "legend", "avatar", "dharma", "vrindavan",
            "कृष्ण", "राधा", "शिव", "राम", "हनुमान", "महाभारत", "रामायण", "मंदिर", "धर्म", "पुराण", "देव",
        ],
    },
    "sci_fi_fantasy": {
        "display_name": "Sci-Fi, Cyberpunk, Future Worlds & High Fantasy",
        "color_grade": "deep cosmic obsidian, luminous bioluminescent cyan-teal, atmospheric neon-amber rim glow, crisp metallic specular depth",
        "color_palette_bible": {
            "palette_id": "PALETTE_SCIFI_COSMIC_CYAN",
            "shadow_hex": "#09101D",
            "midtone_hex": "#1F354D",
            "surface_hex": "#CFE4F2",
            "key_highlight_hex": "#38BDF8",
            "single_accent_hex": "#F59E0B",
            "temperature_lock": "electric 6500K cosmic cyan ambient vs focused 3200K molten amber energy core",
            "palette_lock_prompt": "Unified Palette [PALETTE_SCIFI_COSMIC_CYAN]: cosmic obsidian shadows (#09101D), deep orbital slate (#1F354D), luminous metallic mist (#CFE4F2), electric cyan key (#38BDF8), molten amber accent (#F59E0B)",
            "ffmpeg_balance": "rs=-0.020:gs=0.004:bs=0.032:rm=-0.010:gm=0.006:bm=0.018:rh=0.014:gh=0.010:bh=0.016",
        },
        "lighting_signature": "volumetric holographic light shafts, rain-reflected neon skylines, glowing portal rim light, deep space starfield contrast",
        "camera_vocabulary": "soaring wide world-building aerials, sleek orbital push-ins, kinetic side-tracking runs, awe-scale low-angle monolith tilts",
        "aerial_landmarks": "towering futuristic mega-cities, floating sky citadels, orbital rings, enchanted glowing forests",
        "environment_props": "holographic consoles, sleek starship cockpits, glowing runic artifacts, rain-soaked neon alleys, energy portals",
        "cutout_style": {
            "card_bg": "#0F172A",
            "card_ink": "#F8FAFC",
            "accent_hex": "#38BDF8",
            "highlight_hex": "#F59E0B",
            "header_label": "WORLD LOG",
            "preferred_cutouts": ["minimal_type_pin", "editorial_frosted_callout", "stat_callout"],
        },
        "bgm_profile": {
            "intro": "audio/music/tech_and_corporate/dark_synth.mp3",
            "act_1_2": "audio/music/tech_and_corporate/tech_modern.mp3",
            "act_3_4": "audio/music/tech_and_corporate/dark_synth.mp3",
            "act_5": "audio/music/epic_and_action/action_drums.mp3",
            "act_6": "audio/music/tech_and_corporate/tech_modern.mp3",
        },
        "keywords": [
            "sci-fi", "scifi", "cyberpunk", "future", "2050", "2100", "planet", "galaxy", "alien",
            "portal", "magic", "wizard", "dragon", "fantasy", "multiverse", "time travel", "dystopia",
            "भविष्य", "अंतरिक्ष", "जादू", "टाइम ट्रैवल", "दूसरी दुनिया",
        ],
    },
    "psychology_mind": {
        "display_name": "Dark Psychology, Human Behavior & Mind Hacks",
        "color_grade": "velvet midnight indigo-slate, stark spotlight tungsten gold, clean editorial ivory accents, crisp crimson psychological trigger cue",
        "color_palette_bible": {
            "palette_id": "PALETTE_PSYCH_INDIGO_GOLD",
            "shadow_hex": "#0E121B",
            "midtone_hex": "#2B3548",
            "surface_hex": "#E6E1D6",
            "key_highlight_hex": "#F2B84B",
            "single_accent_hex": "#DC2626",
            "temperature_lock": "analytical 6000K cool slate interior vs sharp 3300K spotlight gold focus",
            "palette_lock_prompt": "Unified Palette [PALETTE_PSYCH_INDIGO_GOLD]: midnight indigo shadows (#0E121B), slate-blue midtones (#2B3548), editorial ivory surfaces (#E6E1D6), spotlight gold key (#F2B84B), sharp crimson cue (#DC2626)",
            "ffmpeg_balance": "rs=-0.012:gs=-0.002:bs=0.022:rm=0.004:gm=0.002:bm=-0.008:rh=0.022:gh=0.010:bh=-0.016",
        },
        "lighting_signature": "dramatic single-source spotlight pools, crisp side-lit psychological profiles, clean visual-metaphor silhouettes and mirror reflections",
        "camera_vocabulary": "hypnotic slow eye-level push-ins, mirror-symmetry match cuts, crisp macro inserts on phone screens/chess pieces, sharp whip transitions",
        "aerial_landmarks": "quiet rainy city apartments, glowing late-night study rooms, geometric chess halls, misty urban bridges",
        "environment_props": "chessboards, glowing smartphones, hourglasses, cracked mirrors, notebooks, coffee cups, minimalist desks",
        "cutout_style": {
            "card_bg": "#111622",
            "card_ink": "#F8FAFC",
            "accent_hex": "#F2B84B",
            "highlight_hex": "#38BDF8",
            "header_label": "MIND INSIGHT",
            "preferred_cutouts": ["blur_type_card", "minimal_type_pin", "speech_bubble", "thought_bubble"],
        },
        "bgm_profile": {
            "intro": "audio/music/crime_and_suspense/tension_build.mp3",
            "act_1_2": "audio/music/crime_and_suspense/mystery_ambient.mp3",
            "act_3_4": "audio/music/tech_and_corporate/tech_modern.mp3",
            "act_5": "audio/music/crime_and_suspense/tension_build.mp3",
            "act_6": "audio/music/documentary.mp3",
        },
        "keywords": [
            "psychology", "dopamine", "habit", "brain", "mind", "manipulation", "ego", "overthinking",
            "focus", "procrastination", "confidence", "trauma", "addiction", "bias", "subconscious",
            "मनोविज्ञान", "दिमाग", "आदत", "लत", "ओवरथिंकिंग", "फोकस", "चालाकी",
        ],
    },
    "drama_emotional": {
        "display_name": "Modern Family Drama, Relationships, Life Lessons & Motivation",
        "color_grade": "warm sunlit ochre and terracotta hearttones, soft azure daylight sky, gentle cream highlights, soulful natural umber shadows",
        "color_palette_bible": {
            "palette_id": "PALETTE_DRAMA_SUNLIT_HEART",
            "shadow_hex": "#2A221C",
            "midtone_hex": "#6E5847",
            "surface_hex": "#F5E9D3",
            "key_highlight_hex": "#F4BA58",
            "single_accent_hex": "#E05A2B",
            "temperature_lock": "warm 3600K afternoon sunlit window & courtyard glow vs gentle umber shadows",
            "palette_lock_prompt": "Unified Palette [PALETTE_DRAMA_SUNLIT_HEART]: warm umber shadows (#2A221C), earthy midtones (#6E5847), soft sunlit cream (#F5E9D3), golden ochre key (#F4BA58), terracotta heart accent (#E05A2B)",
            "ffmpeg_balance": "rs=0.010:gs=0.004:bs=-0.012:rm=0.008:gm=0.004:bm=-0.010:rh=0.020:gh=0.010:bh=-0.016",
        },
        "lighting_signature": "warm sunlit home courtyards and kitchen windows, golden-hour streetlamps, tender close-up catchlights in expressive eyes",
        "camera_vocabulary": "empathetic 50mm-85mm character close-ups, dramatic low-angle breaking-point inserts, gentle push-ins on hands/diaries/photos, warm resolution pull-outs",
        "aerial_landmarks": "sunlit family courtyards, bustling city metro stations, quiet rain-washed balconies, cozy neighborhood cafes",
        "environment_props": "dining tables, ceramic plates, handwritten diaries, framed family photos, wristwatches, tea cups, backpacks",
        "cutout_style": {
            "card_bg": "#F7F2E7",
            "card_ink": "#1C1917",
            "accent_hex": "#E05A2B",
            "highlight_hex": "#F4BA58",
            "header_label": "LIFE LESSON",
            "preferred_cutouts": ["minimal_type_pin", "editorial_frosted_callout", "speech_bubble"],
        },
        "bgm_profile": {
            "intro": "audio/music/acoustic.mp3",
            "act_1_2": "audio/music/acoustic.mp3",
            "act_3_4": "audio/music/documentary_and_history/history_serious.mp3",
            "act_5": "audio/music/documentary.mp3",
            "act_6": "audio/music/acoustic.mp3",
        },
        "keywords": [
            "family", "mother", "father", "mom", "dad", "son", "daughter", "brother", "plate", "diary",
            "regret", "tears", "love", "respect", "parents", "sacrifice", "motivation", "struggle", "broken",
            "माँ", "पिता", "बेटा", "भाई", "परिवार", "प्लेट", "डायरी", "रिश्ते", "पछतावा", "त्याग", "ज़िंदगी", "मोटिवेशन",
        ],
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
        "promo": "commercial",
        "brand_ad": "commercial",
        "moral": "moral_story",
        "story": "moral_story",
        "kahani": "moral_story",
        "rural": "moral_story",
        "fable": "moral_story",
        "emotional": "drama_emotional",
        "drama": "drama_emotional",
        "family": "drama_emotional",
        "life_lesson": "drama_emotional",
        "life": "drama_emotional",
        "relationship": "drama_emotional",
        "motivation": "drama_emotional",
        "motivational": "drama_emotional",
        "horror": "thriller_horror",
        "thriller": "thriller_horror",
        "suspense": "thriller_horror",
        "ghost": "thriller_horror",
        "paranormal": "thriller_horror",
        "mythology": "mythology_epic",
        "myth": "mythology_epic",
        "epic": "mythology_epic",
        "spiritual": "mythology_epic",
        "bhakti": "mythology_epic",
        "folklore": "mythology_epic",
        "scifi": "sci_fi_fantasy",
        "sci_fi": "sci_fi_fantasy",
        "fantasy": "sci_fi_fantasy",
        "cyberpunk": "sci_fi_fantasy",
        "anime": "sci_fi_fantasy",
        "psychology": "psychology_mind",
        "dark_psychology": "psychology_mind",
        "mind": "psychology_mind",
        "habits": "psychology_mind",
        "self_help": "psychology_mind",
    }
    if cleaned in aliases:
        return aliases[cleaned]

    lower = text.lower()
    scores: Dict[str, int] = {}
    for niche_key, bible in NICHE_BIBLES.items():
        scores[niche_key] = sum(1 for kw in bible["keywords"] if kw in lower)

    best_niche = max(scores, key=lambda k: scores[k])
    return best_niche if scores[best_niche] > 0 else "drama_emotional"


def get_niche_bible(niche: str) -> Dict[str, Any]:
    key = detect_niche("", niche) if niche != "auto" else "finance"
    return NICHE_BIBLES.get(key, NICHE_BIBLES["finance"])


VISUAL_STYLES: Dict[str, Dict[str, Any]] = {
    "pixar_3d_cartoon": {
        "display_name": "Pixar-Style 3D Animated Feature Cartoon (Default Hero Look)",
        "style_lock": (
            "consistent theatrical 3D animated feature cartoon render (Pixar / DreamWorks feature quality) with soft "
            "subsurface-scattered matte skin, large expressive eyes featuring crisp dual catchlights, tactile groomed "
            "hair strands and woven fabric micro-fibers, appealing stylized rounded proportions, warm-vs-cool motivated "
            "cinematography, gentle bounce global illumination, and rich shallow depth of field "
            "(strictly 3D animated feature cinema — NEVER flat 2D illustration, NEVER live-action photograph, "
            "NEVER cheap glossy plastic toy sheen, NEVER split panels)"
        ),
        "turnaround_style": (
            "single clean full-bleed 3/4 medium-close 3D animated feature hero character portrait with soft subsurface "
            "skin, expressive large eyes with dual catchlights, crisp hair silhouette, exact woven wardrobe, and clean "
            "soft key-and-rim lighting (strictly single continuous portrait frame matching @STYLE_REF_01 — NEVER "
            "4-panel turnaround grid, NEVER split screen, NEVER flat 2D drawing, NEVER live-action photo)"
        ),
        "environment_style": (
            "theatrical 3D animated feature establishing location plate with rich sculpted geometry, tactile matte wood, "
            "stone, plaster and foliage shaders, warm-vs-cool motivated lighting, and soft atmospheric depth haze "
            "(strictly 3D animated feature set matching @STYLE_REF_01 — NEVER flat 2D, NEVER live-action photo)"
        ),
        "style_anchor_cue": (
            "Master 3D Animated Feature Style Anchor: Pixar-caliber subsurface skin, expressive dual-catchlight eyes, "
            "tactile fabric/hair fibers, warm key vs cool shadow separation, and authentic zero-plastic matte roughness"
        ),
        "composition_cue": "3-plane foreground-midground-background theatrical 3D staging with soft bokeh and clean lower-third caption clearance",
        "cutout_designs": ["minimal_type_pin", "speech_bubble", "thought_bubble", "editorial_frosted_callout"],
        "qa_marker": "3D animated feature",
        "preserve_palette_default": True,
    },
    "clay_stop_motion_3d": {
        "display_name": "Hand-Sculpted Clay / Stop-Motion 3D (Aardman & Felt Tactile Look)",
        "style_lock": (
            "handcrafted 3D stop-motion clay animation with matte plasticine and polymer clay characters, subtle "
            "sculptor thumbprint micro-texture, real knitted wool yarn clothing, wood and paper miniature practical set "
            "props, gentle tungsten desk-lamp bounce, and shallow tilt-shift miniature lens bokeh "
            "(strictly tactile stop-motion clay 3D — NEVER flat 2D illustration, NEVER live-action human photo, "
            "NEVER shiny wet plastic CGI, NEVER split panels)"
        ),
        "turnaround_style": (
            "single clean full-bleed 3/4 medium-close hand-sculpted stop-motion clay hero portrait showing subtle "
            "matte thumbprints, knitted wool fabric weave, expressive sculpted brows and eyelids, exact wardrobe "
            "(strictly single continuous portrait matching @STYLE_REF_01 — NEVER 4-panel grid, NEVER flat 2D)"
        ),
        "environment_style": (
            "handcrafted miniature stop-motion clay & practical-diorama establishing set with matte painted wood, "
            "chalk, sand, and felt textures under warm softbox miniature lighting (strictly stop-motion clay 3D)"
        ),
        "style_anchor_cue": (
            "Master Stop-Motion Clay 3D Anchor: authentic matte plasticine thumbprints, knitted wool fibers, handcrafted "
            "tabletop miniature props, and shallow tilt-shift macro bokeh"
        ),
        "composition_cue": "intimate miniature tabletop diorama staging with shallow tilt-shift depth and clean bottom caption zone",
        "cutout_designs": ["minimal_type_pin", "speech_bubble", "thought_bubble"],
        "qa_marker": "stop-motion clay",
        "preserve_palette_default": True,
    },
    "miniature_storybook_3d": {
        "display_name": "Sunlit Miniature Storybook Diorama 3D (Whale Rescue Benchmark)",
        "style_lock": (
            "luminous sunlit miniature 3D storybook diorama animation with matte handcrafted wood, chalk dust, woven "
            "cardigan yarn, fine sand grains, and soft rounded stylized characters, bright airy daylight sky gradients "
            "and warm-vs-cool emotional eye-contact separation (strictly sunlit miniature 3D storybook — NEVER flat 2D, "
            "NEVER gritty dark noir, NEVER live-action photo, NEVER cheap glossy plastic toy CGI)"
        ),
        "turnaround_style": (
            "single clean full-bleed 3/4 medium-close sunlit miniature 3D storybook character portrait with expressive "
            "eyes, soft matte skin/clay shading, exact hair and striped/knitted wardrobe details (strictly single "
            "continuous frame matching @STYLE_REF_01 — NEVER 4-panel split grid)"
        ),
        "environment_style": (
            "sunlit miniature 3D storybook establishing location plate with detailed handcrafted chalkboards, wooden "
            "stairs, coastal sand, or cozy village architecture in clean airy daylight (strictly miniature 3D storybook)"
        ),
        "style_anchor_cue": (
            "Master Sunlit Miniature 3D Storybook Anchor: matte tactile wood/sand/wool micro-textures, bright golden-cream "
            "to sage-teal daylight gradients, and heartfelt stylized character silhouettes"
        ),
        "composition_cue": "clean sunlit rule-of-thirds 3D diorama framing with airy sky breathing room and bottom 22% caption clearance",
        "cutout_designs": ["minimal_type_pin", "speech_bubble", "thought_bubble"],
        "qa_marker": "miniature 3D storybook",
        "preserve_palette_default": True,
    },
    "cinematic_3d_doc": {
        "display_name": "Cinematic 3D Documentary & Drama (Grounded Stylized PBR)",
        "style_lock": (
            "cinematic grounded 3D documentary animation with realistic stylized human proportions, matte physically "
            "based PBR cloth/skin/stone materials, disciplined directional chiaroscuro lighting, rich 3-plane camera "
            "depth, and authentic regional facial anatomy (strictly grounded 3D documentary cinema — NEVER flat 2D "
            "illustration, NEVER live-action stock footage, NEVER glossy toy plastic, NEVER chibi)"
        ),
        "turnaround_style": (
            "single clean full-bleed 3/4 medium-close grounded 3D documentary hero character portrait with matte PBR "
            "skin and fabric textures, realistic facial anatomy, and exact period wardrobe (strictly single continuous "
            "portrait matching @STYLE_REF_01 — NEVER 4-panel turnaround collage)"
        ),
        "environment_style": (
            "grounded 3D documentary establishing environment plate with detailed architectural geometry, weathered "
            "stone/wood/metal PBR shaders, and atmospheric haze (strictly 3D documentary render, zero live-action)"
        ),
        "style_anchor_cue": (
            "Master Cinematic 3D Documentary Anchor: grounded stylized PBR materials, warm tungsten/daylight key vs cool "
            "slate fill, realistic proportions, and measured cinema optics"
        ),
        "composition_cue": "authoritative 35mm-85mm 3D cinema framing with clean negative space for white/gold documentary type",
        "cutout_designs": [
            "anidoc_era_title", "anidoc_corner_tag", "anidoc_floating_name", "stat_callout",
            "lower_third_subject", "polaroid_pin", "comparison_card", "growth_chart",
            "newspaper_strip", "timeline_milestone", "quote_highlight", "redacted_dossier",
        ],
        "qa_marker": "3D documentary",
    },
    "painterly_3d_arcane": {
        "display_name": "Hand-Painted Stylized 3D Cinema (Arcane / Brushwork PBR)",
        "style_lock": (
            "stylized painterly 3D animated cinema combining sculpted 3D geometry and dramatic rim-lit depth with "
            "visible hand-painted gouache brushstroke albedo textures, expressive sculpted facial planes, rich volumetric "
            "light shafts, and deep atmospheric haze (strictly painterly 3D animation — NEVER flat 2D cel, NEVER "
            "live-action photo, NEVER shiny plastic toy CGI)"
        ),
        "turnaround_style": (
            "single clean full-bleed 3/4 medium-close painterly 3D hero portrait with sculpted angular planes, visible "
            "hand-painted brushstroke skin/clothing textures, and dramatic key-rim contrast (NEVER 4-panel grid)"
        ),
        "environment_style": (
            "painterly 3D establishing plate with hand-painted textured architecture, volumetric light shafts, and rich "
            "layered atmospheric fog (strictly painterly 3D cinema)"
        ),
        "style_anchor_cue": (
            "Master Painterly 3D Anchor: sculpted 3D forms dressed in expressive hand-painted gouache textures with "
            "razor-sharp rim highlights and volumetric dust haze"
        ),
        "composition_cue": "dramatic high-depth 3D painter-frame composition with strong silhouette and warm-cool contrast",
        "cutout_designs": ["stat_callout", "lower_third_subject", "polaroid_pin", "quote_highlight", "timeline_milestone"],
        "qa_marker": "painterly 3D",
    },
    "anime_3d_cel": {
        "display_name": "Theatrical 3D Anime Cel Cinema (High-Contrast Volumetric Light)",
        "style_lock": (
            "theatrical 3D anime cel-shaded feature film frame with crisp sculpted anime silhouettes, clean stylized "
            "ink-edge rim shaders, expressive detailed eyes, lush volumetric cloudscapes and lens sun-flares, and "
            "sweeping camera parallax depth (strictly 3D anime cel cinema — NEVER flat 2D clip-art, NEVER live-action "
            "photo, NEVER glossy Western plastic CGI)"
        ),
        "turnaround_style": (
            "single clean full-bleed 3/4 medium-close 3D anime cel-shaded hero portrait with crisp stylized edges, "
            "expressive detailed eyes, luminous hair rim light, and exact wardrobe (NEVER 4-panel grid)"
        ),
        "environment_style": (
            "theatrical 3D anime establishing environment plate with sweeping volumetric clouds, glowing sun shafts, "
            "and detailed 3D architecture in lush sky light (strictly 3D anime cel cinema)"
        ),
        "style_anchor_cue": (
            "Master 3D Anime Cel Anchor: sculpted 3D anime characters with crisp edge highlights, lush painted sky "
            "gradients, and volumetric theatrical sun-flares"
        ),
        "composition_cue": "sweeping theatrical 3D anime framing with luminous sky depth and clean bottom caption zone",
        "cutout_designs": ["minimal_type_pin", "blur_type_card", "speech_bubble", "thought_bubble"],
        "qa_marker": "3D anime",
        "preserve_palette_default": True,
    },
    "noir_3d_thriller": {
        "display_name": "Suspense Noir 3D Thriller & Declassified Dossier",
        "style_lock": (
            "moody chiaroscuro noir 3D animated thriller with sculpted grounded characters, wet rain-slicked asphalt "
            "sodium reflections, venetian-blind volumetric light slashes, single-bulb interrogation contrast, and "
            "restrained forensic crimson highlights (strictly noir 3D animation — NEVER flat 2D cartoon, NEVER bright "
            "glossy plastic CGI, NEVER live-action stock film)"
        ),
        "turnaround_style": (
            "single clean full-bleed 3/4 medium-close noir 3D thriller hero portrait in low-key chiaroscuro rim light "
            "with rain sheen and matte wool/trench textures (NEVER multi-panel grid)"
        ),
        "environment_style": (
            "noir 3D thriller establishing environment plate with volumetric fog, venetian shadow bars, wet sodium "
            "streetlights, and heavy negative-space darkness (strictly noir 3D animation)"
        ),
        "style_anchor_cue": (
            "Master Noir 3D Thriller Anchor: sculpted low-key chiaroscuro silhouettes, rain-slicked sodium amber vs "
            "midnight indigo shadows, and sharp volumetric beam contrast"
        ),
        "composition_cue": "tight shadows, low-key rim silhouette framing, and forensic evidence depth focus",
        "cutout_designs": [
            "anidoc_era_title", "anidoc_corner_tag", "anidoc_floating_name", "redacted_dossier",
            "polaroid_pin", "timeline_milestone", "lower_third_subject", "newspaper_strip", "stat_callout",
        ],
        "qa_marker": "noir 3D",
    },
    "diorama_editorial_3d": {
        "display_name": "Vox / Editorial 3D Paper-Cut Diorama & Tabletop Explainer",
        "style_lock": (
            "editorial 3D paper diorama and folded-cardstock miniature explainer set on warm tactile tabletop stage, "
            "layered matte cut-paper 3D silhouettes, bold spot-color geometric orbs, tiny miniature wooden pins and "
            "archival map fragments with soft contact shadows (strictly 3D paper diorama — NEVER flat 2D vector, "
            "NEVER glossy plastic CGI, NEVER live-action video)"
        ),
        "turnaround_style": (
            "single clean full-bleed 3/4 3D folded-paper/cardstock stylized character figure on warm matte stage with "
            "crisp paper bevels and soft studio shadow (NEVER multi-panel grid)"
        ),
        "environment_style": (
            "editorial 3D paper diorama tabletop plate with layered cardboard elevation, subtle grid mat, and warm "
            "directional key light (strictly 3D paper diorama)"
        ),
        "style_anchor_cue": (
            "Master 3D Paper Diorama Anchor: tactile matte cardstock layers, soft tabletop ambient occlusion, bold "
            "single spot-color accents, and crisp miniature geometry"
        ),
        "composition_cue": "clean editorial isometric/three-quarter 3D diorama framing with generous graphic breathing space",
        "cutout_designs": ["quote_highlight", "newspaper_strip", "stat_callout", "growth_chart", "comparison_card", "polaroid_pin", "timeline_milestone"],
        "qa_marker": "3D paper diorama",
    },
    "minimal_3d_clay_edu": {
        "display_name": "Minimal Matte-Architectural 3D Editorial",
        "style_lock": (
            "refined minimal matte 3D architectural and ceramic figurine illustration on warm ivory studio stage, "
            "clean sculptural rounded geometry, soft global illumination, restrained two-tone slate and spot-amber "
            "palette, expansive uncluttered negative space (strictly minimal matte 3D — NEVER flat 2D, NEVER glossy "
            "plastic toy shine, NEVER live-action photo)"
        ),
        "turnaround_style": (
            "single clean full-bleed 3/4 minimal matte 3D ceramic/plaster stylized hero portrait on warm ivory backdrop "
            "with soft directional studio fill (NEVER multi-panel grid)"
        ),
        "environment_style": (
            "minimal matte 3D architectural stage plate in warm plaster and muted slate with soft contact shadows and "
            "clean geometric depth (strictly minimal matte 3D)"
        ),
        "style_anchor_cue": (
            "Master Minimal Matte 3D Anchor: pure unglazed plaster/ceramic matte shading, serene studio GI light, "
            "two-tone slate palette, and crisp spot-amber focal anchor"
        ),
        "composition_cue": "minimalist architectural 3D balance with one high-contrast focal object and clean margins",
        "cutout_designs": ["stat_callout", "growth_chart", "comparison_card", "timeline_milestone", "quote_highlight", "polaroid_pin"],
        "qa_marker": "minimal matte 3D",
    },
    "photoreal_3d_commercial": {
        "display_name": "Photorealistic 3D CGI Product, Brand Ad & Cinema",
        "style_lock": (
            "photorealistic 3D CGI cinema shot rendered on virtual 35mm-85mm prime lenses with physically accurate PBR "
            "materials, authentic daylight or golden-hour studio lighting, subtle lens depth of field, organic surface "
            "imperfections, and clean caption-safe negative space (zero baked-in gibberish text or watermarks)"
        ),
        "turnaround_style": (
            "single clean full-bleed photorealistic 3D hero character or product reference render, crisp natural studio "
            "lighting, exact surface detail and wardrobe (NEVER split-panel collage or grid)"
        ),
        "environment_style": (
            "photorealistic 3D architectural or natural establishing plate, crisp exposure, authentic PBR atmosphere, "
            "zero people, clean caption space"
        ),
        "style_anchor_cue": (
            "Master Photorealistic 3D Cinema Anchor: physically accurate 35mm-85mm optical depth, natural PBR surface "
            "imperfections, and cohesive commercial color science"
        ),
        "composition_cue": "clean cinematic rule-of-thirds 3D framing with dedicated lower-third caption clearance",
        "cutout_designs": ["editorial_frosted_callout", "minimal_type_pin", "speech_bubble", "metric_badge", "polaroid_pin"],
        "qa_marker": "photorealistic 3D",
    },
}


def is_photoreal_style(style_key: str, custom_style: str = "") -> bool:
    sk = (style_key or "").strip().lower()
    cs = (custom_style or "").strip().lower()
    if sk in ("photoreal_3d_commercial", "photoreal_commercial", "photoreal_cinematic", "photoreal"):
        return True
    if cs and any(k in cs for k in ("photoreal", "real photo", "live-action", "live action", "candid photograph", "dslr", "35mm photo")):
        if not any(neg in cs for neg in ("never photoreal", "not photoreal", "no photoreal")):
            return True
    return False


def resolve_visual_style(style: str = "pixar_3d_cartoon") -> str:
    s = (style or "pixar_3d_cartoon").strip().lower().replace("-", "_").replace(" ", "_")
    aliases = {
        "default": "pixar_3d_cartoon",
        "3d": "pixar_3d_cartoon",
        "pixar": "pixar_3d_cartoon",
        "pixar_3d": "pixar_3d_cartoon",
        "cartoon_3d": "pixar_3d_cartoon",
        "cartoonx": "pixar_3d_cartoon",
        "disney_3d": "pixar_3d_cartoon",
        "feature_3d": "pixar_3d_cartoon",
        "clay": "clay_stop_motion_3d",
        "clay_3d": "clay_stop_motion_3d",
        "stop_motion": "clay_stop_motion_3d",
        "stop_motion_3d": "clay_stop_motion_3d",
        "aardman": "clay_stop_motion_3d",
        "plasticine": "clay_stop_motion_3d",
        "miniature": "miniature_storybook_3d",
        "miniature_3d": "miniature_storybook_3d",
        "storybook": "miniature_storybook_3d",
        "storybook_3d": "miniature_storybook_3d",
        "whale_rescue": "miniature_storybook_3d",
        "sunlit": "miniature_storybook_3d",
        "sunlit_2d_illustrated": "miniature_storybook_3d",
        "sparrow": "miniature_storybook_3d",
        "cinematic_3d": "cinematic_3d_doc",
        "doc_3d": "cinematic_3d_doc",
        "cinematic_2d": "cinematic_3d_doc",
        "anidoc": "cinematic_3d_doc",
        "painterly": "painterly_3d_arcane",
        "painterly_3d": "painterly_3d_arcane",
        "painterly_2d": "painterly_3d_arcane",
        "arcane": "painterly_3d_arcane",
        "spiderverse": "painterly_3d_arcane",
        "anime": "anime_3d_cel",
        "anime_3d": "anime_3d_cel",
        "anime_cinema": "anime_3d_cel",
        "shinkai": "anime_3d_cel",
        "noir": "noir_3d_thriller",
        "noir_3d": "noir_3d_thriller",
        "noir_dossier": "noir_3d_thriller",
        "thriller_3d": "noir_3d_thriller",
        "vox": "diorama_editorial_3d",
        "vox_collage": "diorama_editorial_3d",
        "paper_3d": "diorama_editorial_3d",
        "diorama": "diorama_editorial_3d",
        "diorama_3d": "diorama_editorial_3d",
        "pixel_8bit": "diorama_editorial_3d",
        "minimal": "minimal_3d_clay_edu",
        "minimal_3d": "minimal_3d_clay_edu",
        "minimal_editorial": "minimal_3d_clay_edu",
        "commercial": "photoreal_3d_commercial",
        "commercial_3d": "photoreal_3d_commercial",
        "photoreal": "photoreal_3d_commercial",
        "photoreal_commercial": "photoreal_3d_commercial",
        "photoreal_cinematic": "photoreal_3d_commercial",
        "ad": "photoreal_3d_commercial",
    }
    s = aliases.get(s, s)
    return s if s in VISUAL_STYLES else "pixar_3d_cartoon"


def get_visual_style(
    style: str = "pixar_3d_cartoon",
    custom_style: str = "",
    custom_palette: str = "",
    custom_bg: str = "",
) -> Dict[str, Any]:
    key = resolve_visual_style(style)
    base = {"id": key, **VISUAL_STYLES[key]}
    extra_parts = []
    if custom_style and str(custom_style).strip():
        extra_parts.append(f"User Style Spec: {str(custom_style).strip()}")
        base["display_name"] = f"{base['display_name']} ({str(custom_style).strip()[:40]})"
    if custom_palette and str(custom_palette).strip():
        extra_parts.append(f"Mandatory Color Palette: {str(custom_palette).strip()}")
        base["custom_palette_override"] = str(custom_palette).strip()
    if custom_bg and str(custom_bg).strip():
        extra_parts.append(f"Background Direction: {str(custom_bg).strip()}")
        base["custom_bg_override"] = str(custom_bg).strip()
    if extra_parts:
        joined = "; ".join(extra_parts)
        base["style_lock"] = f"{joined}. Visual Medium: {base['style_lock']}"
        base["environment_style"] = f"{joined}. {base['environment_style']}"
        base["style_anchor_cue"] = f"{base['style_anchor_cue']}; {joined}"
    return base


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
