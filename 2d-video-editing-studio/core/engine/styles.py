# -*- coding: utf-8 -*-
"""Style packs: ONE place that defines how a style looks on screen AND how its
images are prompted. The renderer (core/engine/render.py) and the prompt engine
(core/prompt_engine.py) both read from here, so visuals and prompts never drift apart.

Each pack:
  look      colours, fonts, caption style, asset frame, finishing (grade/grain/vignette)
  prompt    defaults the prompt engine uses when a shot leaves a field empty
"""
from __future__ import annotations

FONT_FILES = {
    # role -> (latin file, devanagari file)   paths relative to the studio fonts/ folder
    # V4.0 genuine static-bold bundled studio fonts across Latin & Unicode Devanagari
    "display": ("english/Anton-Regular.ttf", "hindi/Khand-Bold.ttf"),
    "headline": ("english/Manrope-Bold.ttf", "hindi/Khand-Bold.ttf"),
    "extrabold": ("english/Montserrat-ExtraBold.ttf", "hindi/Khand-Bold.ttf"),
    "cine_clean": ("english/Manrope-Bold.ttf", "hindi/NotoSansDevanagari-Bold.ttf"),
    "movie_sub": ("english/Manrope-SemiBold.ttf", "hindi/NotoSansDevanagari-Bold.ttf"),
    "body": ("english/Manrope-SemiBold.ttf", "hindi/NotoSansDevanagari-Bold.ttf"),
    "caption": ("english/Montserrat-Bold.ttf", "hindi/NotoSansDevanagari-Bold.ttf"),
    "sub": ("english/Lora-Bold.ttf", "hindi/NotoSerifDevanagari-VF.ttf@600"),
    "mono": ("english/SpaceMono-Bold.ttf", "hindi/Khand-Bold.ttf"),
    "hand": ("Kalam-Bold.ttf", "Kalam-Bold.ttf"),              # handwriting (Latin + Devanagari, doodle only)
    "stickman_hand": ("english/PatrickHand-Regular.ttf", "hindi/Baloo2-Bold.ttf"),
    "pro_display": ("english/InterDisplay-ExtraBold.otf", "hindi/NotoSansDevanagari-Bold.ttf"),
    "pro_black": ("english/InterDisplay-Black.otf", "hindi/NotoSansDevanagari-Bold.ttf"),
    "pro_clean": ("english/Inter-SemiBold.ttf", "hindi/Baloo2-Bold.ttf"),
    "editorial_serif": ("english/PlayfairDisplay-Bold.ttf", "hindi/NotoSerifDevanagari-VF.ttf@700"),
    "editorial_press": ("english/Lora-Bold.ttf", "hindi/NotoSerifDevanagari-VF.ttf@700"),
    "cinema_thriller": ("english/Anton-Regular.ttf", "hindi/Khand-Bold.ttf"),
    "modern_bold": ("english/Montserrat-ExtraBold.ttf", "hindi/NotoSansDevanagari-Bold.ttf"),
    "friendly_pop": ("english/Metropolis-Bold.otf", "hindi/Baloo2-ExtraBold.ttf"),
    "comic_punch": ("english/Classic tomato.ttf", "hindi/Baloo2-ExtraBold.ttf"),
    "mythic_display": ("english/Merriweather-Bold.ttf", "hindi/YatraOne-Regular.ttf"),
    "impact_bold": ("english/Anton-Regular.ttf", "hindi/Baloo2-ExtraBold.ttf"),
    # serif for magazine / Vox headlines. Hindi uses Noto Serif Devanagari (variable font, @weight)
    "serif": ("english/PlayfairDisplay-Bold.ttf", "hindi/NotoSerifDevanagari-VF.ttf@700"),
    "serif_reg": ("english/NotoSerif-Regular.ttf", "hindi/NotoSerifDevanagari-VF.ttf@500"),
    "round": ("hindi/Baloo2-ExtraBold.ttf", "hindi/Baloo2-ExtraBold.ttf"),
    "vintage": ("english/PlayfairDisplay-Bold.ttf", "hindi/YatraOne-Regular.ttf"),
    "impact": ("english/Anton-Regular.ttf", "hindi/Khand-Bold.ttf"),
    "cinema": ("english/TheGodfather.TTF", "hindi/YatraOne-Regular.ttf"),
    "cinema_era": ("english/Montserrat-ExtraBold.ttf", "hindi/Khand-Bold.ttf"),
    "noir_serif": ("english/PlayfairDisplay-Bold.ttf", "hindi/YatraOne-Regular.ttf"),
    "retro_hud": ("english/SpaceMono-Bold.ttf", "hindi/Khand-Bold.ttf"),
    "retro_bold": ("english/Aquawax-Black.ttf", "hindi/Khand-Bold.ttf"),
    "futuristic": ("english/Aquawax-Black.ttf", "hindi/Khand-Bold.ttf"),
    "sticker_pop": ("hindi/Baloo2-ExtraBold.ttf", "hindi/Baloo2-ExtraBold.ttf"),
}

# ---- Universal Topic-Adaptive Typography Engine (V4.4) ----------------------
# Never repeat one static font across every video! Dynamically selects a
# distinct, high-impact Latin + clean upright Unicode Devanagari (Nepali/Hindi)
# font pairing matched to the user's topic, idea, era, and genre.
TOPIC_FONT_PACKS = {
    "tech_ai_future": {
        "title_font": "futuristic", "big_font": "pro_black", "number_font": "mono",
        "tag_font": "pro_clean", "body_font": "body",
        "keywords": ("ai", "tech", "software", "app", "code", "coding", "robot", "space", "quantum",
                     "startup", "crypto", "cyber", "internet", "algorithm", "phone", "computer", "future",
                     "rocket", "nasa", "isro", "tesla", "elon", "chip", "gpu", "llm", "एआई", "तकनीक", "भविष्य", "अंतरिक्ष"),
    },
    "finance_wealth": {
        "title_font": "pro_black", "big_font": "pro_display", "number_font": "pro_black",
        "tag_font": "pro_clean", "body_font": "body",
        "keywords": ("money", "finance", "wealth", "rich", "poor", "invest", "stock", "market", "bank",
                     "economy", "tax", "compound", "sip", "billion", "million", "crore", "lakh", "salary",
                     "business", "profit", "debt", "inflation", "पैसा", "अमीर", "निवेश", "करोड़", "व्यापार", "अर्थव्यवस्था"),
    },
    "history_empire": {
        "title_font": "editorial_serif", "big_font": "vintage", "number_font": "editorial_serif",
        "tag_font": "editorial_press", "body_font": "sub",
        "keywords": ("history", "ancient", "empire", "king", "queen", "dynasty", "war", "battle", "fort",
                     "civilization", "century", "egypt", "rome", "mughal", "british", "revolution", "kingdom",
                     "caveman", "stone age", "boat", "इतिहास", "प्राचीन", "साम्राज्य", "राजा", "युद्ध", "सभ्यता"),
    },
    "crime_mystery": {
        "title_font": "cinema_thriller", "big_font": "display", "number_font": "mono",
        "tag_font": "mono", "body_font": "cine_clean",
        "keywords": ("crime", "murder", "mystery", "secret", "spy", "cia", "raw", "isi", "mafia", "heist",
                     "scam", "conspiracy", "unsolved", "dark", "night", "shadow", "killer", "prison", "case",
                     "detective", "classified", "रहस्य", "अपराध", "जासूस", "साजिश", "अंधेरा", "खौफनाक", "गुप्त"),
    },
    "psychology_mind": {
        "title_font": "modern_bold", "big_font": "pro_display", "number_font": "modern_bold",
        "tag_font": "pro_clean", "body_font": "body",
        "keywords": ("psychology", "brain", "mind", "habit", "dopamine", "focus", "sleep", "stress",
                     "anxiety", "manipulation", "memory", "decision", "thinking", "motivation", "lonely",
                     "behavior", "ego", "दिमाग", "मनोविज्ञान", "आदत", "फोकस", "नींद", "तनाव"),
    },
    "science_curiosity": {
        "title_font": "friendly_pop", "big_font": "pro_display", "number_font": "friendly_pop",
        "tag_font": "pro_clean", "body_font": "body",
        "keywords": ("science", "biology", "physics", "body", "health", "food", "water", "teeth", "cook",
                     "animal", "nature", "ocean", "earth", "climate", "evolution", "bacteria", "dna", "cell",
                     "time", "clock", "sun", "moon", "fire", "विज्ञान", "शरीर", "खाना", "समय", "प्रकृति", "जानवर", "आग"),
    },
    "story_playful": {
        "title_font": "comic_punch", "big_font": "friendly_pop", "number_font": "impact_bold",
        "tag_font": "stickman_hand", "body_font": "pro_clean",
        "keywords": ("funny", "comedy", "weird", "crazy", "prank", "meme", "cartoon", "challenge", "survival",
                     "adventure", "what if", "imagine", "school", "college", "friends", "game", "life hack",
                     "मजेदार", "अजीब", "कहानी", "चुनौती", "क्या होगा अगर"),
    },
    "mythology_epic": {
        "title_font": "mythic_display", "big_font": "vintage", "number_font": "editorial_serif",
        "tag_font": "editorial_press", "body_font": "sub",
        "keywords": ("krishna", "shiva", "ram", "ramayana", "mahabharata", "bhakti", "god", "temple", "myth",
                     "mythology", "dharma", "karma", "vedas", "gita", "hanuman", "radha", "vrindavan", "sacred",
                     "कृष्ण", "शिव", "राम", "महाभारत", "रामायण", "मंदिर", "धर्म", "देवता", "पुराण"),
    },
    "documentary_press": {
        "title_font": "editorial_press", "big_font": "editorial_serif", "number_font": "pro_black",
        "tag_font": "headline", "body_font": "body",
        "keywords": ("documentary", "news", "politics", "country", "nation", "border", "crisis", "scandal",
                     "report", "journalism", "map", "city", "india", "nepal", "china", "usa", "global", "world",
                     "देश", "नेपाल", "भारत", "दुनिया", "राजनीति", "रिपोर्ट", "शहर"),
    },
    "viral_hook": {
        "title_font": "impact_bold", "big_font": "pro_black", "number_font": "pro_black",
        "tag_font": "pro_display", "body_font": "pro_clean",
        "keywords": ("truth", "exposed", "shocking", "fastest", "biggest", "richest", "top ", "vs ", "versus",
                     "secret", "mistake", "never", "always", "unbelievable", "सच", "गलती", "सबसे बड़ा", "बनाम"),
    },
}


def resolve_topic_fonts(topic_text="", style_name="", font_pack=None):
    """Select a distinct, high-impact Latin + clean upright Unicode Devanagari font pairing based on the
    user's topic, idea, and style — guaranteeing different topics get distinct mind-blowing typography."""
    import hashlib
    if font_pack and str(font_pack).strip().lower() in TOPIC_FONT_PACKS:
        pk = str(font_pack).strip().lower()
        return pk, {k: v for k, v in TOPIC_FONT_PACKS[pk].items() if k != "keywords"}

    blob = f" {str(topic_text or '').lower()} "
    best_pk, best_score = None, 0
    for pk, cfg in TOPIC_FONT_PACKS.items():
        score = sum(1 for kw in cfg["keywords"] if kw in blob)
        if score > best_score:
            best_score, best_pk = score, pk

    if best_pk is None:
        pool = [
            "science_curiosity", "psychology_mind", "history_empire",
            "finance_wealth", "tech_ai_future", "story_playful", "viral_hook",
        ]
        seed_str = (str(topic_text or "").strip() or str(style_name or "default")).encode("utf-8")
        best_pk = pool[int(hashlib.md5(seed_str).hexdigest()[:8], 16) % len(pool)]

    return best_pk, {k: v for k, v in TOPIC_FONT_PACKS[best_pk].items() if k != "keywords"}

_NEG = ("no text, no letters, no captions, no watermark, no logo, no signature, no UI, "
        "no borders, no frames, no split screen, no collage")

STYLES = {
    # ---------------------------------------------------------------- crime / noir documentary
    "noir": {
        "look": {
            "bg": (12, 13, 17), "ink": (236, 232, 222), "muted": (150, 146, 138),
            "accent": (215, 38, 61), "accent2": (242, 165, 65), "panel": (16, 17, 22, 215),
            "caption": "cinema", "asset_frame": "clean", "photo_frame": "polaroid",
            "stamp_color": (205, 38, 48), "string_color": (196, 30, 45),
            "letterbox": 0.075, "grade": "eq=contrast=1.07:saturation=0.86:gamma=0.97",
            "grain": 4, "vignette": True, "transition": "dip", "camera": "push_in",
            "kicker_prefix": "CASE FILE", "title_font": "display",
            "boxes": ["label", "pill", "torn", "marker", "neon"], "accent3": (120, 170, 210),
        },
        "prompt": {
            "clarity": "one dominant focal subject, minimal uncluttered background, strong silhouette and rim light, one bold blood-red or amber accent against dark tones, clean dark negative space for a headline",
            "medium": "cinematic photoreal historical film still, matte-painting detail",
            "lighting": "low-key chiaroscuro, hard practical light sources, deep crushed shadows, volumetric haze",
            "palette": "desaturated teal-blue shadows, warm amber practical highlights, touches of blood red",
            "camera": {"shot": "wide establishing shot", "lens": "35mm anamorphic", "angle": "eye level",
                       "movement": "slow dolly push-in"},
            "mood": "tense, ominous, investigative",
            "quality": "35mm film grain, high dynamic range, ultra detailed, sharp focus on subject",
            "negative": _NEG,
            "asset_medium": "photoreal museum-archive product photograph",
        },
    },
    # ---------------------------------------------------------------- Vox-style paper documentary
    "documentary": {
        "look": {
            "bg": (240, 233, 218), "ink": (34, 30, 27), "muted": (120, 110, 98),
            "accent": (217, 69, 43), "accent2": (242, 183, 5), "panel": (250, 246, 236, 240),
            "caption": "box", "asset_frame": "clean", "photo_frame": "print",
            "stamp_color": (217, 69, 43), "string_color": (217, 69, 43),
            "letterbox": 0.0, "grade": "", "grain": 2, "vignette": False,
            "transition": "slide", "camera": "drift", "paper": True,
            "kicker_prefix": "", "title_font": "headline",
            "boxes": ["marker", "torn", "tag", "sticky", "pill"], "accent3": (41, 128, 185),
        },
        "prompt": {
            "clarity": "one dominant focal subject, minimal clean composition, flat readable shapes, one bold red or yellow accent, clean paper-coloured negative space for a headline",
            "medium": "editorial collage illustration with archival photo textures, Vox explainer style",
            "lighting": "even soft light, gentle paper texture",
            "palette": "warm cream paper, ink black, signal red and mustard yellow accents",
            "camera": {"shot": "medium shot", "lens": "50mm", "angle": "straight-on", "movement": "slow push-in"},
            "mood": "clear, curious, informative",
            "quality": "clean shapes, crisp edges, print texture",
            "negative": _NEG,
            "asset_medium": "archival photograph cut-out with clean edges, muted vintage colours",
        },
    },
}
STYLES["crime"] = STYLES["noir"]
STYLES["vox"] = STYLES["documentary"]


# ---- Creative style modules ------------------------------------------------
# The built-in STYLES above is a minimal safety net. The authoritative definitions
# live in styles/<name>.py -- each is a comprehensive "creative engine" for one
# style (visual language, prompt defaults, extra layouts, scene recipes).
# A style file wins over the built-in with the same name, so dropping a new
# styles/*.py into a project adds / replaces a style without touching the engine.
# The SIX official V4.x trained flagship styles (what agents offer the user).
OFFICIAL = ["finance", "vox", "stickman", "noir", "doodle", "arcade"]
DEPRECATED = frozenset({"toon", "cute_toon", "kinetic", "kinetic_typography", "cinematic", "box"})
VALID_CAPTION_MODES = (
    "box", "plate", "pop", "pill", "vox_pill",
    "cinema", "cinema_glow", "movie_sub", "arcade_hud", "off", "none",
)
VALID_SURFACES = frozenset({
    "auto", "dark", "night",
    "paper", "archival_linen", "editorial_cream",
    "finance_slate", "finance_obsidian",
    "vox_sky_white", "vox_sky_dark",
    "stickman_card",
    "blueprint", "cork", "notebook", "crt_grid", "studio_glow", "gradient_card",
    "grid", "white", "crumple", "kraft", "mat", "chalk",
})
_LOOK_COLOR_KEYS = frozenset({
    "bg", "ink", "muted", "accent", "accent2", "accent3",
    "stamp_color", "string_color", "highlighter_color",
    "gain_color", "loss_color", "crumple_base", "linen_tone", "print_paper",
    "card_in", "card_out", "tag_bg", "tag_ink",
})
_DARK_SURFACE_NAMES = frozenset({
    "dark", "night", "vox_sky_dark", "vox_dark",
    "finance_obsidian", "finance_slate", "finance_dark",
    "blueprint", "cork", "crt_grid", "studio_glow", "mat", "chalk",
})
_LIGHT_SURFACE_NAMES = frozenset({
    "vox_sky_white", "vox_white", "editorial_cream", "finance_ivory",
    "archival_linen", "vox_linen", "paper", "notebook", "grid", "white", "crumple", "kraft",
})
SPEC_FIELDS = ("PALETTE", "TYPE", "MOTION", "RECIPES", "BEAT_S", "MIX", "MENU", "ACCENTS", "DESIGN")
USE_FOR_TAGS = ("hook", "number", "compare", "list", "person", "place", "object", "reveal", "quote", "outro")

RECIPES = {}      # style name -> dict of named scene templates
DESIGN = {}       # style name -> free-text design/engagement notes
EXAMPLES = {}     # style name -> list of example scene JSONs
_CANON = {"crime": "noir", "vox": "documentary"}       # alias -> canonical name (updated dynamically from styles/*.py)
PLANS = {}        # style name -> asset plan (beat length, image mix, shot/asset menus, accents)
SPECS = {}        # style name -> {"PALETTE":..., "TYPE":..., "MOTION":..., "LABEL":..., "module": canonical}


def hex_rgb(v):
    """'#F8F6EF' -> (248, 246, 239). Tuples pass through."""
    if isinstance(v, (tuple, list)):
        return tuple(v)
    v = str(v).lstrip("#")
    return tuple(int(v[j:j + 2], 16) for j in (0, 2, 4))


# PALETTE role -> look key(s) it drives. A style's look colours are DERIVED from its PALETTE, so the
# hex values printed in STYLES.md are exactly the colours the renderer uses (no doc/code drift).
PALETTE_TO_LOOK = {"canvas": ("bg",), "ink": ("ink",), "muted": ("muted",),
                   "accent1": ("accent",), "accent2": ("accent2",), "accent3": ("accent3",),
                   "stamp": ("stamp_color",), "string": ("string_color",)}


def _apply_palette(style, palette):
    look = style.setdefault("look", {})
    for role, keys in PALETTE_TO_LOOK.items():
        if role in palette:
            for k in keys:
                look[k] = hex_rgb(palette[role]["hex"] if isinstance(palette[role], dict) else palette[role])
    if "panel" in palette:
        p = palette["panel"]
        rgb = hex_rgb(p["hex"] if isinstance(p, dict) else p)
        look["panel"] = rgb + (int(p.get("alpha", 240)) if isinstance(p, dict) else 240,)


def canonical(name):
    if not name:
        return name
    return _CANON.get(name) or _CANON.get(str(name).lower(), name)


def recipes_for(style, tag=None):
    """[(recipe_name, recipe)] of a style, optionally only those tagged `use_for: tag`."""
    rec = RECIPES.get(style) or RECIPES.get(canonical(style)) or {}
    return [(k, r) for k, r in rec.items() if tag is None or tag in r.get("use_for", ())]

# How many images a video needs depends on the STYLE: a Vox collage or noir doc changes picture every ~2.5 s and
# needs a dedicated image for most beats; a kinetic-type or box/stat video is mostly typography and needs few.
#   beat_s   seconds per visual beat
#   mix      share of beats realised as: scene (full-frame image) / asset (isolated cut-out) /
#            reuse (re-framing of an existing image: camera cut, crop) / text (title, number, chart, keyword: no image)
#   menu     the shot types and asset archetypes the planner rotates through, so no two neighbours repeat
DEFAULT_MENU = {
    "scene": ["wide establishing", "medium action", "close-up", "detail insert", "over-the-shoulder", "high angle",
              "low-angle hero", "silhouette", "symbolic metaphor", "through a doorway / frame"],
    "asset": ["portrait", "document / letter / newspaper", "tool / weapon / prop", "map / diagram", "symbol / emblem / flag",
              "building / model", "book / ledger / scroll", "coin / medal / jewel", "costume / uniform piece",
              "vehicle / ship / plane", "hands holding an object", "clock / calendar / date"],
}
# Style-aware asset plans (High-density Zero-Gap Standard):
DEFAULT_PLAN = {"beat_s": 1.4, "mix": {"scene": 0.40, "asset": 0.48, "reuse": 0.04, "text": 0.08},
                "menu": DEFAULT_MENU, "accents": []}
PLANS["finance"] = dict(DEFAULT_PLAN, beat_s=1.5, mix={"scene": 0.40, "asset": 0.45, "reuse": 0.05, "text": 0.10})
PLANS["documentary"] = dict(DEFAULT_PLAN, beat_s=1.4, mix={"scene": 0.35, "asset": 0.50, "reuse": 0.05, "text": 0.10})
PLANS["vox"] = PLANS["documentary"]
PLANS["noir"] = dict(DEFAULT_PLAN, beat_s=1.6, mix={"scene": 0.65, "asset": 0.25, "reuse": 0.05, "text": 0.05})
PLANS["crime"] = PLANS["noir"]
PLANS["suspense"] = PLANS["noir"]
PLANS["stickman"] = dict(DEFAULT_PLAN, beat_s=2.0, mix={"scene": 0.55, "asset": 0.30, "reuse": 0.05, "text": 0.10})
PLANS["stickman_hybrid"] = PLANS["stickman"]
PLANS["doodle"] = PLANS["stickman"]
PLANS["arcade"] = dict(DEFAULT_PLAN, beat_s=1.4, mix={"scene": 0.55, "asset": 0.35, "reuse": 0.05, "text": 0.05})



def plan_for(name):
    if not name:
        return DEFAULT_PLAN
    c = canonical(name)
    return PLANS.get(c) or PLANS.get(name) or PLANS.get(str(name).lower()) or DEFAULT_PLAN


def _load_style_modules():
    import importlib.util, os, traceback
    root = os.path.dirname(os.path.dirname(os.path.dirname(os.path.realpath(__file__))))
    sdir = os.path.join(root, "styles")
    if not os.path.isdir(sdir):
        return
    import sys
    lay = sys.modules.get("layouts")           # loaded as a sibling by render.py
    if lay is None:
        try:
            from . import layouts as lay       # loaded as a package by test imports
        except Exception:
            try:
                import layouts as lay          # engine dir on sys.path
            except Exception:
                lay = None
    # Load each file BY PATH (bypassing sys.path) so the top-level name "styles"
    # cannot collide with this engine module, which is also called styles.py.
    for fn in sorted(os.listdir(sdir)):
        if not fn.endswith(".py") or fn.startswith("_"):
            continue
        mod_name = fn[:-3]
        path = os.path.join(sdir, fn)
        try:
            spec = importlib.util.spec_from_file_location(f"deepesh_style_{mod_name}", path)
            mod = importlib.util.module_from_spec(spec)
            spec.loader.exec_module(mod)
        except Exception:
            print(f"⚠ styles/{fn}: failed to load\n{traceback.format_exc()}")
            continue
        if not hasattr(mod, "STYLE"):
            continue
        canonical = getattr(mod, "NAME", mod_name)
        if hasattr(mod, "PALETTE"):
            _apply_palette(mod.STYLE, mod.PALETTE)
        STYLES[canonical] = mod.STYLE
        _CANON[canonical] = canonical
        for alias in getattr(mod, "ALIASES", ()):
            STYLES[alias] = mod.STYLE
            _CANON[alias] = canonical
        if lay is not None:
            for lname, slots in getattr(mod, "LAYOUTS_16_9", {}).items():
                lay.L169[f"{canonical}.{lname}"] = slots
                lay.L169.setdefault(lname, slots)       # bare name also works unless taken
            for lname, slots in getattr(mod, "LAYOUTS_9_16", {}).items():
                lay.L916[f"{canonical}.{lname}"] = slots
                lay.L916.setdefault(lname, slots)
            for lname in getattr(mod, "CENTERED", ()):      # layouts whose text is centred, not left-aligned
                lay.CENTERED.update({lname, f"{canonical}.{lname}"})
        plan = dict(DEFAULT_PLAN)
        for attr, key in (("BEAT_S", "beat_s"), ("MIX", "mix"), ("MENU", "menu"), ("ACCENTS", "accents")):
            if hasattr(mod, attr):
                plan[key] = getattr(mod, attr)
        # recipes / docs / look presets are stored under canonical AND every alias so lookup works both ways
        look_presets = getattr(mod, "LOOK_PRESETS", {}) or {}
        for k in [canonical, *getattr(mod, "ALIASES", ())]:
            PLANS[k] = plan
            if hasattr(mod, "RECIPES"):
                RECIPES[k] = mod.RECIPES
            if hasattr(mod, "DESIGN"):
                DESIGN[k] = mod.DESIGN
            if hasattr(mod, "EXAMPLES"):
                EXAMPLES[k] = mod.EXAMPLES
            SPECS[k] = {"module": canonical, "LABEL": getattr(mod, "LABEL", canonical),
                        "_defined": [f for f in SPEC_FIELDS if hasattr(mod, f)],
                        "LOOK_PRESETS": dict(look_presets),
                        **{f: getattr(mod, f) for f in ("PALETTE", "TYPE", "MOTION") if hasattr(mod, f)}}

    # Guarantee vox <-> documentary seamless alias symmetry consistent with styles/vox_documentary.py
    if "vox" in SPECS and "documentary" not in SPECS:
        c = _CANON.get("vox", "vox")
        STYLES["documentary"] = STYLES["vox"]
        _CANON["documentary"] = c
        PLANS["documentary"] = PLANS.get("vox", DEFAULT_PLAN)
        if "vox" in RECIPES:
            RECIPES["documentary"] = RECIPES["vox"]
        if "vox" in DESIGN:
            DESIGN["documentary"] = DESIGN["vox"]
        if "vox" in EXAMPLES:
            EXAMPLES["documentary"] = EXAMPLES["vox"]
        SPECS["documentary"] = SPECS["vox"]
    elif "documentary" in SPECS and "vox" not in SPECS:
        c = _CANON.get("documentary", "documentary")
        STYLES["vox"] = STYLES["documentary"]
        _CANON["vox"] = c
        PLANS["vox"] = PLANS.get("documentary", DEFAULT_PLAN)
        if "documentary" in RECIPES:
            RECIPES["vox"] = RECIPES["documentary"]
        if "documentary" in DESIGN:
            DESIGN["vox"] = DESIGN["documentary"]
        if "documentary" in EXAMPLES:
            EXAMPLES["vox"] = EXAMPLES["documentary"]
        SPECS["vox"] = SPECS["documentary"]


_load_style_modules()


def get(name):
    if name not in STYLES:
        c = canonical(name)
        if c in STYLES:
            return STYLES[c]
        raise SystemExit(f"unknown style {name!r}; choose one of: {', '.join(sorted(set(STYLES)))}")
    return STYLES[name]


def _merge_preset_dict(dst, preset):
    if not preset:
        return dst
    for k, v in preset.items():
        if k in _LOOK_COLOR_KEYS and isinstance(v, str) and v.startswith("#"):
            dst[k] = hex_rgb(v)
        elif k == "panel" and isinstance(v, str) and v.startswith("#"):
            dst[k] = hex_rgb(v) + (240,)
        elif isinstance(v, (list, tuple)):
            dst[k] = tuple(v)
        else:
            dst[k] = v
    return dst


def resolve_scene_look(style_name, base_look, bg_name=None, preset_name=None, scene_index=None):
    """Merge any matching LOOK_PRESETS entry for `style_name` into a fresh copy of `base_look`.

    Resolution order:
      1. Explicit `preset_name` (e.g. 'vox_white', 'vox_dark', 'vox_mix', 'finance_dark', 'finance_ivory').
         When a mix preset (`mode == 'mix'`) is selected, optional `bg_name` or `scene_index` resolves the
         active light/dark surface while preserving `mode='mix'` and `mix_surfaces`.
      2. Scene `bg_name` matching either a preset key (e.g. 'editorial_cream', 'finance_slate') or a preset's
         declared `bg_kind` (e.g. 'vox_sky_white', 'vox_sky_dark', 'finance_obsidian', 'archival_linen').
    """
    if base_look is None:
        st_key = style_name if style_name in STYLES else canonical(style_name)
        base_look = (STYLES.get(st_key) or {}).get("look", {})
    out = dict(base_look or {})

    spec = SPECS.get(style_name) or SPECS.get(canonical(style_name)) or {}
    presets = spec.get("LOOK_PRESETS") or {}
    if not presets:
        return out

    lower_map = {str(k).lower(): v for k, v in presets.items()}

    def _by_key(key):
        if not key:
            return None
        return presets.get(key) or lower_map.get(str(key).strip().lower())

    def _by_bg(bg_key):
        if not bg_key:
            return None
        bk = str(bg_key).strip().lower()
        if bk == "auto":
            return None
        direct = _by_key(bk)
        if direct is not None:
            return direct
        fallback_mix = None
        for pv in presets.values():
            if str(pv.get("bg_kind", "")).strip().lower() == bk:
                if pv.get("mode") != "mix":
                    return pv
                fallback_mix = pv
        return fallback_mix

    matched_preset = _by_key(preset_name) if preset_name else None
    bn = str(bg_name).strip().lower() if bg_name else ""

    if matched_preset is not None:
        _merge_preset_dict(out, matched_preset)
        if matched_preset.get("mode") == "mix" and matched_preset.get("mix_presets"):
            mix_presets = tuple(matched_preset.get("mix_presets"))
            mix_surfaces = tuple(matched_preset.get("mix_surfaces", ()))
            sub = None
            if bn and bn != "auto":
                sub = _by_bg(bn)
                if sub is None:
                    if bn in _DARK_SURFACE_NAMES:
                        sub = _by_key(mix_presets[-1])
                    elif bn in _LIGHT_SURFACE_NAMES:
                        sub = _by_key(mix_presets[0])
            elif scene_index is not None:
                sub = _by_key(mix_presets[int(scene_index) % len(mix_presets)])
            if sub is not None and sub is not matched_preset:
                _merge_preset_dict(out, sub)
            out["mode"] = "mix"
            if mix_surfaces:
                out["mix_surfaces"] = mix_surfaces
            out["mix_presets"] = mix_presets
    elif bn and bn != "auto":
        bg_preset = _by_bg(bn)
        if bg_preset is not None:
            _merge_preset_dict(out, bg_preset)

    return out


def list_styles(include_deprecated=False):
    """Returns [(canonical_name, aliases_list), ...] in a stable order.
    Canonical is the module's declared NAME when known, else the shortest alias.
    Deprecated styles (e.g. cute_toon / toon) remain loadable via get(), but are
    excluded from auto-advertisement unless include_deprecated=True."""
    canon = {}
    for n, s in STYLES.items():
        canon.setdefault(id(s), []).append(n)
    out = []
    for names in canon.values():
        head = next(
            (n for n in names if n in OFFICIAL and _CANON.get(n) == n),
            next((n for n in names if _CANON.get(n) == n), min(names, key=len)),
        )
        if not include_deprecated and head not in OFFICIAL and (head in DEPRECATED or any(n in DEPRECATED for n in names)):
            continue
        aliases = sorted(x for x in names if x != head and (include_deprecated or x not in DEPRECATED))
        out.append((head, aliases))
    return sorted(out)


# ---- spec lint: the contract every OFFICIAL style must keep (run by selftest and `studio.py styles --lint`)
PROMPT_KEYS = ("lock", "clarity", "medium", "lighting", "palette", "camera", "mood", "quality", "negative", "asset_medium")
BANNED_IN_PROMPTS = ("hindi", "casually explained", "alan becker", "vox", "johnny harris", "netflix", "nintendo", "mario",
                     "pokemon", "pokémon", "sega", "disney", "pixar", "marvel")
REQUIRED_TAGS = ("hook", "number", "compare", "outro")


def _get_layouts_module():
    import sys
    lay = sys.modules.get("layouts")
    if lay is not None:
        return lay
    try:
        from . import layouts as lay
        return lay
    except Exception:
        try:
            import layouts as lay
            return lay
        except Exception:
            return None


def lint_official():
    """[(style, problem)] for every broken rule of the official style contract. Empty list = all good.
    Validates FONT_FILES on disk, caption mode, style palettes/prompts/recipes, AND both 16:9 and 9:16
    recipe slot existence + layout slot overlap checks."""
    import os
    import re
    lay = _get_layouts_module()
    probs = []

    # 1. Verify every bundled font path in FONT_FILES actually exists on disk
    root = os.path.dirname(os.path.dirname(os.path.dirname(os.path.realpath(__file__))))
    fonts_dir = os.path.join(root, "fonts")
    for role, pair in FONT_FILES.items():
        if not isinstance(pair, (tuple, list)) or len(pair) != 2:
            probs.append(("_fonts", f"FONT_FILES[{role!r}] must be a (latin, devanagari) tuple"))
            continue
        for script_tag, spec_path in zip(("latin", "devanagari"), pair):
            rel = str(spec_path).split("@", 1)[0]
            full = os.path.join(fonts_dir, rel)
            if not os.path.isfile(full):
                probs.append(("_fonts", f"FONT_FILES[{role!r}] {script_tag} missing file: fonts/{rel}"))

    for name in OFFICIAL:
        P = lambda m: probs.append((name, m))          # noqa: E731
        if name not in STYLES:
            P("not loaded")
            continue
        st, spec = STYLES[name], SPECS.get(name, {})
        missing = [f for f in SPEC_FIELDS if f not in spec.get("_defined", [])]
        if missing:
            P(f"module lacks {', '.join(missing)}")
        pal = spec.get("PALETTE", {})
        for role in ("canvas", "ink", "muted", "accent1", "accent2", "accent3"):
            if role not in pal:
                P(f"PALETTE has no {role!r}")
        for role, keys in PALETTE_TO_LOOK.items():
            if role in pal:
                want = hex_rgb(pal[role]["hex"] if isinstance(pal[role], dict) else pal[role])
                for k in keys:
                    if tuple(st["look"].get(k, ())) != want:
                        P(f"look[{k!r}] {st['look'].get(k)} != PALETTE {role} {want}")

        # Verify font roles declared in TYPE and look exist in FONT_FILES
        tp = spec.get("TYPE", {})
        for fk in ("title", "label", "number", "caption"):
            fr = tp.get(fk)
            if fr and fr not in FONT_FILES:
                P(f"TYPE[{fk!r}] references unknown FONT_FILES role {fr!r}")
        look = st.get("look", {})
        for fk in ("title_font", "big_font", "body_font", "caption_font", "mono_font"):
            fr = look.get(fk)
            if fr and fr not in FONT_FILES:
                P(f"look[{fk!r}] references unknown FONT_FILES role {fr!r}")

        # Verify caption mode is supported by the renderer
        cap_mode = look.get("caption")
        if cap_mode not in VALID_CAPTION_MODES:
            P(f"look['caption']={cap_mode!r} is not a valid caption mode (choose from: {', '.join(VALID_CAPTION_MODES)})")

        # Verify V4.1 surface names on look and LOOK_PRESETS
        bg_kind = look.get("bg_kind")
        if bg_kind and bg_kind not in VALID_SURFACES:
            P(f"look['bg_kind']={bg_kind!r} is not a valid surface name")
        look_presets = spec.get("LOOK_PRESETS") or {}
        for pk, pv in look_presets.items():
            p_bgk = (pv or {}).get("bg_kind")
            if p_bgk and p_bgk not in VALID_SURFACES:
                P(f"LOOK_PRESETS[{pk!r}]['bg_kind']={p_bgk!r} is not a valid surface name")

        pr = st.get("prompt", {})
        for k in PROMPT_KEYS:
            if not pr.get(k):
                P(f"prompt has no {k!r}")
        blob = " ".join(str(v) for v in pr.values()).lower()
        for bad in BANNED_IN_PROMPTS:
            if re.search(rf"\b{re.escape(bad)}\b", blob):
                P(f"prompt mentions {bad!r} (language / creator / brand names do not belong in image prompts)")
        neg, am = str(pr.get("negative", "")).lower(), str(pr.get("asset_medium", "")).lower()
        for w in ("border", "frame", "text"):
            if f"no {w}" in neg and re.search(rf"(?<!no )(?<!no white )\b{w}\b", am):
                P(f"asset_medium asks for a {w} the negative prompt forbids")

        rec = RECIPES.get(name, {})
        if len(rec) < 8:
            P(f"only {len(rec)} recipes (need 8+)")
        tags = {t for r in rec.values() for t in r.get("use_for", ())}
        for t in REQUIRED_TAGS:
            if t not in tags:
                P(f"no recipe tagged use_for {t!r}")

        checked_layouts = set()
        canon_name = canonical(name)

        def _check_layout_overlaps(tab_name, layout_key, slots_dict, cap_rect):
            sig = (tab_name, layout_key)
            if sig in checked_layouts or lay is None:
                return
            checked_layouts.add(sig)
            boxes = [(k, v) for k, v in slots_dict.items() if v[2] > 0] + [("caption", cap_rect)]
            for idx_a in range(len(boxes)):
                for idx_b in range(idx_a + 1, len(boxes)):
                    ka, ba = boxes[idx_a]
                    kb, bb = boxes[idx_b]
                    if lay.is_backdrop(ka) or lay.is_backdrop(kb):
                        continue
                    if lay.overlaps(ba, bb):
                        P(f"layout {layout_key!r} ({tab_name}): slot {ka!r} overlaps {kb!r}")

        for rn, r in rec.items():
            bad = [t for t in r.get("use_for", ()) if t not in USE_FOR_TAGS]
            if not r.get("use_for"):
                P(f"recipe {rn}: no use_for tags")
            if bad:
                P(f"recipe {rn}: unknown tags {bad}")
            for bg_key in ("bg", "bg_to"):
                r_bg = r.get(bg_key)
                if isinstance(r_bg, str) and r_bg and r_bg == r_bg.lower() and r_bg not in VALID_SURFACES:
                    P(f"recipe {rn}: {bg_key}={r_bg!r} is not a valid surface name")
            r_preset = r.get("preset")
            if r_preset and r_preset not in look_presets:
                P(f"recipe {rn}: preset={r_preset!r} not in LOOK_PRESETS")
            if lay is None:
                continue
            for tab_name, tab, cap_rect in (("16:9", lay.L169, lay.CAPTION_169), ("9:16", lay.L916, lay.CAPTION_916)):
                ln = r["layout"]
                own = f"{canon_name}.{ln}"
                resolved_key = ln if "." in ln else (own if own in tab else ln)
                slots = tab.get(resolved_key)
                if slots is None:
                    P(f"recipe {rn}: layout {ln!r} missing in {tab_name}")
                    continue
                _check_layout_overlaps(tab_name, resolved_key, slots, cap_rect)
                for d in r.get("items", []):
                    if d.get("slot") and d["slot"] != "auto" and d["slot"] not in slots:
                        P(f"recipe {rn}: slot {d['slot']!r} not in layout {ln!r} ({tab_name})")

        # Also check overlap integrity on every style-owned custom layout (even if not yet referenced by a recipe)
        if lay is not None:
            prefix = f"{canon_name}."
            for tab_name, tab, cap_rect in (("16:9", lay.L169, lay.CAPTION_169), ("9:16", lay.L916, lay.CAPTION_916)):
                for lk, slots in tab.items():
                    if lk.startswith(prefix):
                        _check_layout_overlaps(tab_name, lk, slots, cap_rect)

        plan = plan_for(name)
        if abs(sum(plan.get("mix", {}).values()) - 1) > 0.05:
            P("MIX does not sum to 1")

    return probs
