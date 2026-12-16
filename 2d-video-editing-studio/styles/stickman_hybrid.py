# -*- coding: utf-8 -*-
"""Stickman Hybrid Documentary — Universal Next-Level Animated Explainer Engine (V4.2).

IDENTITY
  Fuses the proven visual purity of the `stickman-hybrid` documentary explainer pack (`boat_hi`, `food`,
  `food_hi`, `fire_hi`, `time_hi`, `light_en`, `teeth_hybrid`) with cinema-grade universal motion physics
  ported from `motion graphic` (`MGEase` 12 human-film measured curves, squash-and-stretch elastic pops,
  living breathing camera + 2.5D sticker parallax, smooth optical transitions, and minimal AE beat-card
  animators). 100% topic-universal — ZERO hardcoded topics, scenes, or characters.

CORE VISUAL & MOTION PRINCIPLES
  1. Visual Language (ZIP 1 Authentic Purity):
     - Full-bleed, full-colour hand-drawn 2D cartoon scenes filling 100% of the frame (never blank white scenes).
     - Consistent round-head stick-figure cast locked via ONE Character Sheet split into per-character
       references (`img/ref_<name>.jpg`) with big round heads, dot eyes, curved line mouths, thin limbs.
     - Five topic-calibrated visual looks (`LOOK_PRESETS`): `bright` (DEFAULT), `warm`, `ink`, `painted`, `night`.
     - White-bordered die-cut stickers (`frame: "sticker"`) for objects the narration names that the scene does
       not already draw, auto-placed off faces/white heads (`slot: "auto"`), plus `frame: "clean"` (no white rim)
       for red prohibition `"no X"` signs.
     - Radial-vignette `stickman_card` beats (`CARD_IN -> CARD_OUT` + subtle grain) for punchy questions,
       collage hero/pair/trio/timeline rows, and framed `stickman_tag` counters.
  2. Next-Level Smooth Animation (Ported from `motion graphic` — Universal across ANY topic):
     - Living Camera (`breath`, `punch_react`, `dolly_drift`) + subtle 2.5D foreground sticker parallax: scenes
       feel organically alive like studio animation, never frozen slideshows and never jarring jitter.
     - Organic Sticker Physics: `squash_pop` (`pop_over` spring + volume-preserving squash-and-stretch + 2.4px
       micro-impact landing recoil), `crash_in` (1.18 overshoot punchline props), optional subtle `float: true`
       living breath, and 2-frame comedic `state_swap` reaction twists.
     - Smart Hybrid Transitions: crisp `cut` for rapid-fire hook/list beats + silky optical transitions
       (`smooth_glide`, `smooth_zoom` for time-rewinds, `whip_pan_blur` for comedic contrast, `smooth_morph`,
       `iris_reveal`) on era leaps, location shifts, and act turns.
  3. Minimal Typography & Clean Documentary Sound:
     - ZERO burnt-in bottom subtitles (`caption: "off"`).
     - Minimal typography in `PatrickHand-Regular` (Latin) + `Kalam-Bold` (Devanagari/Hindi via HarfBuzz/RAQM)
       strictly on radial beat/question cards (revealed with silky `ae_slide_up` or `ae_scale_blur`) and rare
       compact `stickman_tag` dates/names/map places.
     - Light `-23 dB` explainer music bed + subtle CC0 paper `card-place` (-25 dB) & real-world foley — NEVER
       cheap mouth-pop/pluck spam on stickers.

SIGNATURE UNIVERSAL RECIPES (15 RECIPES, 16:9 + 9:16 VERIFIED, ZERO HARDCODING)
  * `scene_living`          full-bleed 2D cartoon scene with living `breath` camera, zero clutter
  * `scene_sticker`         full-bleed scene + 1 `squash_pop` floating sticker in quiet corner (`slot: "auto"`)
  * `scene_duo_stickers`    full-bleed scene + 2 `squash_pop` stickers popping on spoken words (`slot: "auto"`)
  * `scene_punch_react`     comedic/twist scene with snappy `punch_react` camera + `crash_in` reaction sticker
  * `scene_tag`             full-bleed scene + compact rounded `stickman_tag` date/place/name (`slot: "auto"`)
  * `reaction_swap`         2-frame comedic `state_swap` reaction twist + `punch_react` camera on `stickman_card`
  * `beat_card`             radial `stickman_card` with minimal `ae_slide_up` question / twist beat
  * `beat_card_sticker`     radial `stickman_card` with `ae_scale_blur` question + `squash_pop` accent icon below
  * `collage_hero`          radial `stickman_card` with 1 giant centred `squash_pop` floating hero sticker
  * `collage_pair`          radial `stickman_card` with 2 side-by-side `squash_pop` stickers
  * `collage_trio`          radial `stickman_card` with 3 `squash_pop` stickers in a row
  * `collage_timeline`      radial `stickman_card` with 4 evolution stickers across a horizontal timeline
  * `counter_card`          radial `stickman_card` with framed `stickman_tag` animated counter
  * `sticker_counter_card`  radial `stickman_card` with hero sticker left + framed `stickman_tag` counter right
  * `no_sign_collage`       radial `stickman_card` with 2 plain (`frame: "clean"`) `crash_in` red-prohibition stickers
  * `bar_chart_scene`       full-bleed scene + animated right-side paper-and-ink bar chart card

AVOID
  photoreal people or places, 3D CGI renders, burnt-in bottom subtitles, paragraph walls, empty white scene
  backgrounds, dead frozen static cards, duplicate stickers repeating the scene, cheap pop/click SFX spam,
  character sheet line-ups pasted into scenes, AI-rendered gibberish text inside images.
"""
from __future__ import annotations

NAME = "stickman"
LABEL = "Stickman Hybrid Documentary"
ALIASES = ["stickman_hybrid", "explainer", "stick_figure"]

PALETTE = {
    "canvas":  {"hex": "#FCF9EE", "use": "bright default radial card centre (#FCF9EE grading to pale sky #C4DEF0)"},
    "ink":     {"hex": "#1C202C", "use": "clean dark ink outlines, card headlines and paper tag lettering (16.5:1)"},
    "muted":   {"hex": "#5C6474", "use": "secondary subtle captions and chart labels"},
    "accent1": {"hex": "#E6783C", "use": "warm coral-orange bar highlight, map pins and emphasis accents"},
    "accent2": {"hex": "#E8B84B", "use": "warm amber highlight & golden question accents"},
    "accent3": {"hex": "#4B96C8", "use": "clear cartoon sky-blue edge vignette & water tones"},
    "stamp":   {"hex": "#D8483C", "use": "prohibition / emphasis red"},
    "string":  {"hex": "#1C202C", "use": "clean ink arrows and connectors"},
    "panel":   {"hex": "#FFFDF6", "alpha": 255, "use": "crisp rounded paper tags and bar-chart cards"},
    "rule":    "full-colour full-bleed 2D cartoon scenes matching one of 5 topic looks (bright default, warm, ink, painted, night) + white-bordered die-cut stickers + radial-vignette beat/collage cards + smooth living camera & optical transitions",
}

# Exact 5 ZIP Topic Looks (`skills/stickman-hybrid/looks/*.md` + `scripts/render.py:LOOKS`)
LOOK_PRESETS = {
    "bright": {
        "bg_kind": "stickman_card",
        "bg": (252, 249, 238),
        "card_in": (252, 249, 238),
        "card_out": (196, 222, 240),
        "tag_bg": (255, 253, 246),
        "tag_ink": (28, 32, 44),
        "ink": (28, 32, 44),
        "muted": (92, 100, 116),
        "panel": (255, 253, 246, 255),
        "paper": True,
        "accent": (230, 120, 60),
        "accent2": (232, 184, 75),
        "accent3": (75, 150, 200),
        "when": "science, health, food, everyday-things history, anything cutting between today and the past (DEFAULT)",
        "prompt_lock": (
            "hand-drawn 2D cartoon illustration for a history explainer channel, clean dark ink outlines, "
            "flat colours with soft shading, a bright natural and varied colour palette like a modern flat cartoon: "
            "clear blue skies, fresh greens, clean whites, light pastel walls, colourful objects, balanced neutral "
            "daylight. Not sepia, not brown, not golden or orange colour cast. Full-bleed background that fills the "
            "whole frame, simple and readable. People are simple round-head stick-figure characters with dot eyes and "
            "thin limbs. Crisp clean linework, clear readable composition, sharp high-quality detail, no blur, no muddy colours"
        ),
        "character_sheet_prompt": (
            "Character design sheet for a 2D cartoon explainer: simple stick-figure style characters, each shown "
            "front view, three-quarter view and side view, same scale, on a plain light-grey backdrop. All have a "
            "big perfectly round head with plain light-beige skin, two small black dot eyes, a simple curved line "
            "mouth, a thin neck, and thin stick-like arms and legs with small round hands. Clean dark ink outlines, "
            "flat colours with soft shading, friendly and simple. No text, no letters, no labels, no watermark."
        ),
    },
    "warm": {
        "bg_kind": "stickman_card",
        "bg": (236, 190, 105),
        "card_in": (236, 190, 105),
        "card_out": (196, 132, 58),
        "tag_bg": (252, 244, 222),
        "tag_ink": (58, 34, 18),
        "ink": (58, 34, 18),
        "muted": (118, 78, 46),
        "panel": (252, 244, 222, 255),
        "paper": True,
        "accent": (210, 92, 42),
        "accent2": (236, 190, 105),
        "accent3": (76, 126, 92),
        "when": "ancient humans, early civilisations, religion and myth, villages, Indian history",
        "prompt_lock": (
            "warm hand-drawn 2D cartoon illustration for a history explainer channel, thick clean dark-brown ink "
            "outlines, flat warm colours with soft painterly shading and subtle paper grain, golden ochre and amber "
            "dominant palette, a full-bleed colourful background that fills the entire frame (never a white or blank "
            "background), cinematic warm light, simple and readable. People are simple round-head stick-figure "
            "characters with dot eyes and thin limbs. Crisp clean linework, clear readable composition"
        ),
        "character_sheet_prompt": (
            "Character design sheet for a 2D cartoon explainer: simple stick-figure style characters, each shown "
            "front view, three-quarter view and side view, same scale, on a warm golden-ochre textured paper backdrop "
            "with a soft vignette. All have a big perfectly round head with plain light-beige skin, two small black "
            "dot eyes, a simple curved line mouth, a thin neck, and thin stick-like arms and legs with small round "
            "hands. Thick clean dark-brown ink outlines, flat warm colours with soft painterly shading, friendly and "
            "simple. No text, no letters, no labels, no watermark."
        ),
    },
    "ink": {
        "bg_kind": "stickman_card",
        "bg": (252, 251, 247),
        "card_in": (252, 251, 247),
        "card_out": (232, 229, 220),
        "tag_bg": (255, 255, 255),
        "tag_ink": (20, 20, 20),
        "ink": (20, 20, 20),
        "muted": (96, 96, 96),
        "panel": (255, 255, 255, 255),
        "paper": True,
        "accent": (216, 60, 48),
        "accent2": (232, 180, 48),
        "accent3": (76, 148, 214),
        "when": "topics full of numbers, comparisons, this-vs-that, psychology, money, the body, what-if",
        "prompt_lock": (
            "hand-drawn 2D stick figure explainer illustration, clean black ink outlines of even weight like a "
            "felt-tip pen, flat colour fills limited to a few clear accents (sky blue, grass green, skin beige, one "
            "red), simple readable full-bleed backgrounds drawn in the same ink style (rooms, landscapes, streets), "
            "off-white paper tone, generous empty space. People are classic stickmen: a perfectly round white head "
            "outlined in black, two small black dot eyes, a simple line mouth, thin black stick limbs"
        ),
        "character_sheet_prompt": (
            "Character design sheet for a 2D stick-figure explainer: classic stickman characters, each shown front "
            "view, three-quarter view and side view, same scale, on a plain light-grey backdrop. Perfectly round "
            "white head outlined in clean even black felt-tip ink, two small black dot eyes, simple line mouth, thin "
            "black stick limbs, one identifying feature per story character. No text, no letters, no labels, no watermark."
        ),
    },
    "painted": {
        "bg_kind": "stickman_card",
        "bg": (226, 226, 222),
        "card_in": (226, 226, 222),
        "card_out": (150, 158, 160),
        "tag_bg": (246, 243, 236),
        "tag_ink": (34, 36, 40),
        "ink": (34, 36, 40),
        "muted": (92, 98, 104),
        "panel": (246, 243, 236, 255),
        "paper": True,
        "accent": (196, 96, 56),
        "accent2": (214, 172, 72),
        "accent3": (92, 128, 150),
        "when": "second-person survival stories and serials, disasters, war, expeditions",
        "prompt_lock": (
            "2D illustrated graphic-novel style, detailed hand-painted backgrounds with realistic perspective and "
            "muted natural colours (stone greys, cool blues, rust, faded greens), soft cinematic light, a full-bleed "
            "scene that fills the whole frame. Characters are simple stick figures drawn in clean ink: a round white "
            "head with two small black dot eyes and a simple mouth, thin black stick limbs, with real clothing items "
            "and accessories drawn over the stick body"
        ),
        "character_sheet_prompt": (
            "Character design sheet for a 2D graphic-novel stick-figure serial: one recurring stick-figure hero and "
            "companions shown front view, three-quarter view and side view on a neutral light-grey backdrop. Round "
            "white head with two small black dot eyes and simple mouth, thin black stick limbs, distinct practical "
            "clothing and one unmistakable accessory per character. Clean ink outlines. No text, no labels, no watermark."
        ),
    },
    "night": {
        "bg_kind": "stickman_card",
        "bg": (58, 62, 84),
        "card_in": (58, 62, 84),
        "card_out": (18, 20, 32),
        "tag_bg": (250, 242, 220),
        "tag_ink": (24, 20, 30),
        "ink": (250, 242, 220),
        "muted": (178, 184, 206),
        "panel": (250, 242, 220, 255),
        "paper": False,
        "accent": (242, 154, 62),
        "accent2": (250, 214, 120),
        "accent3": (96, 158, 212),
        "when": "mysteries, unexplained events, dark history, space, the deep sea, after-dark stories",
        "prompt_lock": (
            "hand-drawn 2D cartoon illustration for a mystery explainer channel, clean dark outlines, flat colours "
            "with soft shading, a moody night palette of deep blues and teals lit by warm firelight, lantern light "
            "or moonlight (keep characters' faces clearly lit by a nearby light source), a full-bleed background "
            "that fills the whole frame, readable contrast. People are simple round-head stick-figure characters "
            "with dot eyes and thin limbs"
        ),
        "character_sheet_prompt": (
            "Character design sheet for a 2D cartoon mystery explainer: simple stick-figure style characters, each "
            "shown front view, three-quarter view and side view, same scale, on a deep blue backdrop with soft "
            "moonlight. Big perfectly round head with light-beige skin, two small black dot eyes, simple curved line "
            "mouth, thin stick arms and legs. Clean dark ink outlines, flat colours with soft shading. No text, no watermark."
        ),
    },
}

TYPE = {
    "title": "stickman_hand", "label": "stickman_hand", "number": "stickman_hand", "caption": "stickman_hand",
    "max_words": {"title": 8, "label": 3, "keyword": 4},
    "boxes": ["stickman_tag"],
}

MOTION = {
    "entrances": ["squash_pop", "crash_in", "ae_slide_up", "ae_scale_blur", "ae_xy_reveal", "pop", "rise"],
    "camera": ["breath", "punch_react", "dolly_drift", "still"],
    "transitions": ["smooth_glide", "smooth_zoom", "whip_pan_blur", "smooth_morph", "iris_reveal", "cut"],
    "never": ["shake", "jitter", "vhs_glitch", "crt_power"],
}

_NEG = (
    "no photorealism, no live-action photo, no 3D CGI render, no photographic skin, no glossy gradients, "
    "no sepia brown colour cast unless warm look, no empty white background on scenes, "
    "no character sheet line-up inside a scene, no multiple copies of the same person, no split panel, "
    "no text, no letters, no numbers, no labels, no captions, no watermark, no logo, no UI, no frame, "
    "no blur, no muddy colours"
)

# Exact ZIP reference-lock clause appended to character-referenced shots
REF_FIX_CLAUSE = (
    "The attached image is only a character design reference: keep the same face, hair, proportions and "
    "line style (change clothes only if this prompt says so) and draw each person only once, inside the "
    "scene. Ignore the reference's backdrop and colour tone, and do not copy its line-up."
)

# Exact ZIP prohibition ("no X") sticker clause — rendered with frame="clean" (plain, no white sticker rim)
NO_SIGN_CLAUSE = (
    "with a bold red prohibition sign drawn directly over it: one thick solid red circle and one thick red "
    "diagonal slash, flat red with a thin dark outline, NO white outline, NO white edge around the sign or "
    "the object, the magenta background shows through inside the circle around the object"
)

STYLE = {
    "look": {
        "bg": (252, 249, 238), "bg_kind": "stickman_card",
        "card_in": (252, 249, 238), "card_out": (196, 222, 240),
        "tag_bg": (255, 253, 246), "tag_ink": (28, 32, 44),
        "vig": 0.0, "vig_tint": (1.0, 1.0, 1.0),
        "ink": (28, 32, 44), "muted": (92, 100, 116),
        "accent": (230, 120, 60), "accent2": (232, 184, 75), "accent3": (75, 150, 200),
        "stamp_color": (216, 72, 60), "string_color": (28, 32, 44),
        "panel": (255, 253, 246, 255),
        # Minimal typography law (ZIP Rule #6): ZERO burnt-in bottom subtitles
        "caption": "off",
        # Crisp white die-cut sticker rim + soft drop shadow (override with frame="clean" for "no X" signs)
        "asset_frame": "sticker", "photo_frame": "flat",
        "label_style": "plain",
        "halftone": False, "photo_halftone": False, "dot": 7,
        # Exact ZIP fonts: PatrickHand-Regular (Latin) + Kalam-Bold (Devanagari/Hindi via HarfBuzz/RAQM)
        "title_font": "stickman_hand", "big_font": "stickman_hand", "number_font": "stickman_hand",
        "doodles": False, "jitter": False, "ground": False,
        "letterbox": 0.0, "grade": "", "grain": 0, "vignette": False,
        # V4.2 Next-Level Smooth Motion: silky optical transitions + living micro-breathing camera!
        "transition": "smooth_glide",
        "transitions": ["smooth_glide", "cut", "smooth_zoom", "whip_pan_blur", "smooth_morph", "iris_reveal"],
        "camera": "breath", "paper": True,
        "kicker_prefix": "",
        "blocks": [((255, 253, 246), (28, 32, 44)), ((230, 120, 60), (255, 255, 255)),
                   ((75, 150, 200), (255, 255, 255)), ((232, 184, 75), (28, 32, 44))],
        "boxes": ["stickman_tag"],
    },
    "prompt": {
        "lock": LOOK_PRESETS["bright"]["prompt_lock"],
        "clarity": (
            "ONE literal, complete, natural full-bleed 2D cartoon scene showing exactly what the narration sentence "
            "describes (who does what, where, with what); leave small named objects OUT of the scene when they will "
            "pop in as cut-out stickers; add 'no people' on pure object/food close-ups"
        ),
        "medium": "hand-drawn 2D cartoon illustration for a history and science explainer channel with clean dark ink outlines and flat colours with soft shading",
        "lighting": "balanced neutral daylight (or look-calibrated light: golden ochre for warm, moody firelight/moonlight for night), clean flat shading",
        "palette": "bright natural flat cartoon palette: clear blue skies, fresh greens, clean whites, light pastel walls, colourful objects (or active topic look: warm / ink / painted / night)",
        "camera": {"shot": "medium wide establishing shot", "lens": "flat 2D cartoon framing", "angle": "eye level", "movement": "none"},
        "mood": "curious, friendly, story-driven, expressive, clear, readable",
        "quality": "crisp clean ink linework, clear readable composition, sharp high-quality detail, full-bleed background",
        "negative": _NEG,
        "asset_medium": (
            "hand-drawn 2D cartoon sticker for a stickman explainer: clean dark ink outline, flat bright colours "
            "with soft shading, ONE single isolated subject centred with a generous empty margin on all sides on a "
            "solid flat pure chroma-key magenta #FF00FF filling the entire background and showing through every gap, "
            "the subject itself contains no magenta or pink anywhere, hard crisp edges, no drop shadow, no glow, "
            "no ground, no scenery"
        ),
    },
}

CENTERED = {
    "beat_card", "beat_card_icon", "collage_1", "collage_2", "collage_3",
    "collage_4", "counter_card", "sticker_counter", "no_sign_2",
}

# EVERY layout below has 100% identical slot keys in 16:9 AND 9:16 and ZERO slot/caption overlaps.
LAYOUTS_16_9 = {
    "scene_full": {
        "tag":        (0.06, 0.06, 0.42, 0.14),
        "hero_right": (0.54, 0.23, 0.40, 0.50),
        "hero_left":  (0.06, 0.23, 0.40, 0.50),
    },
    "beat_card": {
        "title": (0.10, 0.22, 0.80, 0.34),
    },
    "beat_card_icon": {
        "title": (0.10, 0.14, 0.80, 0.34),
        "icon":  (0.39, 0.51, 0.22, 0.23),
    },
    "collage_1": {
        "center": (0.24, 0.12, 0.52, 0.60),
    },
    "collage_2": {
        "a": (0.14, 0.17, 0.32, 0.52),
        "b": (0.54, 0.17, 0.32, 0.52),
    },
    "collage_3": {
        "a": (0.08, 0.19, 0.25, 0.48),
        "b": (0.375, 0.19, 0.25, 0.48),
        "c": (0.67, 0.19, 0.25, 0.48),
    },
    "collage_4": {
        "a": (0.04, 0.22, 0.21, 0.44),
        "b": (0.275, 0.22, 0.21, 0.44),
        "c": (0.515, 0.22, 0.21, 0.44),
        "d": (0.75, 0.22, 0.21, 0.44),
    },
    "no_sign_2": {
        "a": (0.22, 0.24, 0.24, 0.36),
        "b": (0.54, 0.24, 0.24, 0.36),
    },
    "counter_card": {
        "counter": (0.22, 0.22, 0.56, 0.38),
    },
    # Signature time_hi / teeth_hybrid card: hero sticker on left + framed stickman_tag counter on right
    "sticker_counter": {
        "left":    (0.12, 0.16, 0.34, 0.54),
        "counter": (0.50, 0.24, 0.38, 0.38),
    },
    "bar_scene": {
        "band": (0.62, 0.14, 0.34, 0.60),
    },
    "whiteboard_hero": {
        "tag":    (0.06, 0.065, 0.45, 0.045),
        "title":  (0.06, 0.12, 0.45, 0.22),
        "center": (0.08, 0.36, 0.42, 0.39),
        "r1":     (0.55, 0.20, 0.39, 0.48),
    },
}

LAYOUTS_9_16 = {
    "scene_full": {
        "tag":        (0.08, 0.08, 0.84, 0.08),
        "hero_left":  (0.06, 0.22, 0.42, 0.34),
        "hero_right": (0.52, 0.22, 0.42, 0.34),
    },
    "beat_card": {
        "title": (0.08, 0.24, 0.84, 0.28),
    },
    "beat_card_icon": {
        "title": (0.08, 0.16, 0.84, 0.26),
        "icon":  (0.32, 0.45, 0.36, 0.20),
    },
    "collage_1": {
        "center": (0.14, 0.18, 0.72, 0.42),
    },
    "collage_2": {
        "a": (0.06, 0.24, 0.42, 0.32),
        "b": (0.52, 0.24, 0.42, 0.32),
    },
    "collage_3": {
        "a": (0.18, 0.10, 0.64, 0.18),
        "b": (0.18, 0.30, 0.64, 0.18),
        "c": (0.18, 0.50, 0.64, 0.18),
    },
    "collage_4": {
        "a": (0.06, 0.16, 0.42, 0.23),
        "b": (0.52, 0.16, 0.42, 0.23),
        "c": (0.06, 0.42, 0.42, 0.23),
        "d": (0.52, 0.42, 0.42, 0.23),
    },
    "no_sign_2": {
        "a": (0.08, 0.26, 0.39, 0.26),
        "b": (0.53, 0.26, 0.39, 0.26),
    },
    "counter_card": {
        "counter": (0.10, 0.24, 0.80, 0.28),
    },
    "sticker_counter": {
        "left":    (0.18, 0.14, 0.64, 0.28),
        "counter": (0.10, 0.44, 0.80, 0.22),
    },
    "bar_scene": {
        "band": (0.08, 0.36, 0.84, 0.31),
    },
    "whiteboard_hero": {
        "tag":    (0.07, 0.06, 0.86, 0.032),
        "title":  (0.07, 0.102, 0.86, 0.12),
        "center": (0.12, 0.238, 0.76, 0.27),
        "r1":     (0.12, 0.522, 0.76, 0.15),
    },
}

# 16 Universal Next-Level Stickman-Hybrid Recipes (EVERY slot verified in 16:9 AND 9:16, ZERO hardcoding)
RECIPES = {
    # 1. Pure full-bleed 2D cartoon scene with living breathing camera (zero clutter)
    "scene_living": {
        "use_for": ["place", "person", "hook"],
        "layout": "scene_full", "bg": "SCENE_BG", "camera": "breath", "transition": "smooth_glide",
        "items": [],
    },
    # 2. Full-bleed living scene + 1 Rule-of-Thirds hero cutout (harmonized lighting + subtle rack-focus!)
    "scene_sticker": {
        "use_for": ["object", "person", "place", "hook"],
        "layout": "scene_full", "bg": "SCENE_BG", "camera": "breath", "transition": "smooth_glide",
        "items": [
            {"type": "asset", "name": "st_el_01", "slot": "hero_right", "frame": "sticker",
             "enter": "squash_pop", "float": True, "at": "WORD"},
        ],
    },
    # 3. Full-bleed living scene + 2 balanced Rule-of-Thirds cutouts popping on spoken words
    "scene_duo_stickers": {
        "use_for": ["list", "object", "reveal"],
        "layout": "scene_full", "bg": "SCENE_BG", "camera": "breath", "transition": "cut",
        "items": [
            {"type": "asset", "name": "st_el_01", "slot": "hero_left", "frame": "sticker",
             "enter": "squash_pop", "float": True, "at": "WORD"},
            {"type": "asset", "name": "st_el_02", "slot": "hero_right", "frame": "sticker",
             "enter": "squash_pop", "float": True, "at": "WORD_2"},
        ],
    },
    # 4. Comedic / dramatic reaction punch-in scene + Rule-of-Thirds hero cutout with gentle bg_focus
    "scene_punch_react": {
        "use_for": ["reveal", "person", "hook"],
        "layout": "scene_full", "bg": "SCENE_BG", "bg_focus": True, "camera": "punch_react", "transition": "whip_pan_blur",
        "items": [
            {"type": "asset", "name": "st_el_react", "slot": "hero_right", "frame": "sticker",
             "enter": "crash_in", "float": True, "at": "WORD"},
        ],
    },
    # 5. Full-bleed living scene + sleek scene-adaptive editorial tag cleanly anchored at top-left
    "scene_tag": {
        "use_for": ["number", "place", "person"],
        "layout": "scene_full", "bg": "SCENE_BG", "camera": "dolly_drift", "transition": "smooth_morph",
        "items": [
            {"type": "keyword", "text": "KEY DATE", "box": "stickman_tag",
             "slot": "tag", "enter": "ae_xy_reveal", "at": "WORD"},
        ],
    },
    # 6. 2-frame comedic reaction swap (`state_swap`) on radial card (calm -> shocked!)
    "reaction_swap": {
        "use_for": ["reveal", "person", "compare"],
        "layout": "collage_1", "bg": "stickman_card", "camera": "still", "transition": "whip_pan_blur",
        "items": [
            {"type": "state_swap", "name": "st_pose_a", "swap_to": "st_pose_b",
             "slot": "center", "frame": "sticker", "enter": "squash_pop", "float": True,
             "at": "WORD", "swap_at": "WORD_2"},
        ],
    },
    # 7. Radial-vignette beat / question card with silky masked baseline rise (minimal typography!)
    "beat_card": {
        "use_for": ["hook", "reveal", "quote", "outro"],
        "layout": "beat_card", "bg": "stickman_card", "camera": "still", "transition": "smooth_zoom",
        "items": [
            {"type": "title", "text": "AND HERE IS THE TWIST", "slot": "title", "enter": "ae_slide_up", "at": "WORD"},
        ],
    },
    # 8. Radial-vignette question/twist card (optical scale-blur settle) + squash_pop accent icon below
    "beat_card_sticker": {
        "use_for": ["hook", "reveal", "outro"],
        "layout": "beat_card_icon", "bg": "stickman_card", "camera": "still", "transition": "iris_reveal",
        "items": [
            {"type": "title", "text": "HOW DID IT START?", "slot": "title", "enter": "ae_scale_blur", "at": "WORD"},
            {"type": "asset", "name": "st_el_icon", "slot": "icon", "frame": "sticker",
             "enter": "squash_pop", "float": True, "at": "WORD_2"},
        ],
    },
    # 9. Radial collage card with 1 giant centred squash_pop floating hero sticker
    "collage_hero": {
        "use_for": ["object", "reveal"],
        "layout": "collage_1", "bg": "stickman_card", "camera": "still", "transition": "smooth_glide",
        "items": [
            {"type": "asset", "name": "st_el_hero", "slot": "center", "frame": "sticker",
             "enter": "squash_pop", "float": True, "at": "WORD"},
        ],
    },
    # 10. Radial collage card with 2 side-by-side squash_pop stickers
    "collage_pair": {
        "use_for": ["compare", "object"],
        "layout": "collage_2", "bg": "stickman_card", "camera": "still", "transition": "smooth_glide",
        "items": [
            {"type": "asset", "name": "st_el_a", "slot": "a", "frame": "sticker",
             "enter": "squash_pop", "float": True, "at": "WORD"},
            {"type": "asset", "name": "st_el_b", "slot": "b", "frame": "sticker",
             "enter": "squash_pop", "float": True, "at": "WORD_2"},
        ],
    },
    # 11. Radial collage card with 3 squash_pop stickers in a row
    "collage_trio": {
        "use_for": ["list", "object"],
        "layout": "collage_3", "bg": "stickman_card", "camera": "still", "transition": "cut",
        "items": [
            {"type": "asset", "name": "st_el_1", "slot": "a", "frame": "sticker",
             "enter": "squash_pop", "float": True, "at": "WORD"},
            {"type": "asset", "name": "st_el_2", "slot": "b", "frame": "sticker",
             "enter": "squash_pop", "float": True, "at": "WORD_2"},
            {"type": "asset", "name": "st_el_3", "slot": "c", "frame": "sticker",
             "enter": "squash_pop", "float": True, "at": "WORD_3"},
        ],
    },
    # 12. Radial collage card with 4 evolution stickers across a horizontal timeline
    "collage_timeline": {
        "use_for": ["list", "compare", "outro"],
        "layout": "collage_4", "bg": "stickman_card", "camera": "still", "transition": "smooth_morph",
        "items": [
            {"type": "asset", "name": "st_ev_1", "slot": "a", "frame": "sticker",
             "enter": "squash_pop", "float": True, "at": "WORD"},
            {"type": "asset", "name": "st_ev_2", "slot": "b", "frame": "sticker",
             "enter": "squash_pop", "float": True, "at": "WORD_2"},
            {"type": "asset", "name": "st_ev_3", "slot": "c", "frame": "sticker",
             "enter": "squash_pop", "float": True, "at": "WORD_3"},
            {"type": "asset", "name": "st_ev_4", "slot": "d", "frame": "sticker",
             "enter": "squash_pop", "float": True, "at": "WORD_4"},
        ],
    },
    # 13. Radial card with framed paper-tag animated counter
    "counter_card": {
        "use_for": ["number", "reveal"],
        "layout": "counter_card", "bg": "stickman_card", "camera": "still", "transition": "smooth_zoom",
        "items": [
            {"type": "counter", "from": 0, "to": 50000, "label": "YEARS AGO",
             "box": "stickman_tag", "slot": "counter", "enter": "squash_pop", "at": "WORD"},
        ],
    },
    # 14. Signature side-by-side sticker + framed paper-tag counter card (time_hi / teeth_hybrid!)
    "sticker_counter_card": {
        "use_for": ["number", "object"],
        "layout": "sticker_counter", "bg": "stickman_card", "camera": "still", "transition": "smooth_glide",
        "items": [
            {"type": "asset", "name": "st_el_time", "slot": "left", "frame": "sticker",
             "enter": "squash_pop", "float": True, "at": "WORD"},
            {"type": "counter", "from": 0, "to": 3500, "label": "YEARS AGO",
             "box": "stickman_tag", "slot": "counter", "enter": "ae_xy_reveal", "at": "WORD_2"},
        ],
    },
    # 15. Radial collage card with 2 plain ("frame": "clean", NO white rim) crash_in red-prohibition "no X" stickers
    "no_sign_collage": {
        "use_for": ["compare", "reveal"],
        "layout": "no_sign_2", "bg": "stickman_card", "camera": "still", "transition": "cut",
        "items": [
            {"type": "asset", "name": "st_no_a", "slot": "a", "frame": "clean", "enter": "crash_in", "at": "WORD"},
            {"type": "asset", "name": "st_no_b", "slot": "b", "frame": "clean", "enter": "crash_in", "at": "WORD_2"},
        ],
    },
    # 16. Full-bleed living scene + animated right-side paper-and-ink bar chart card
    "bar_chart_scene": {
        "use_for": ["number", "compare"],
        "layout": "bar_scene", "bg": "SCENE_BG", "camera": "breath", "transition": "smooth_morph",
        "items": [
            {"type": "chart", "slot": "band", "enter": "ae_slide_up", "at": "WORD",
             "rows": [{"label": "BEFORE", "value": 51}, {"label": "AFTER", "value": 91}]},
        ],
    },
}

EXAMPLES = [f"{k}: RECIPES['{k}'] ({', '.join(v['use_for'])})" for k, v in RECIPES.items()]

# ---- asset plan (ZIP Playbook §2/§3/§9): 55% full-colour 2D scenes, 30% cut-out stickers, 10% beat/counter cards
BEAT_S = 2.0
MIX = {"scene": 0.55, "asset": 0.30, "reuse": 0.05, "text": 0.10}

MENU = {
    "scene": [
        "modern everyday opening scene with the recurring round-head stickman cast",
        "full-bleed 2D cartoon world scene with the recurring stickman cast performing a clear physical action",
        "close-up of a key object, food, tool, or artifact in matching 2D cartoon ink (no people)",
        "simple bright 2D cartoon map of the region with green land, blue sea, no text, and a red location pin",
        "wide environmental establishing scene filling 100% of the frame in the active topic look",
        "visual metaphor or progression scene showing before-to-after contrast in one clear illustration",
    ],
    "asset": [
        "isolated 1:1 die-cut object sticker on #FF00FF magenta named in the narration (no people)",
        "isolated 1:1 die-cut 'no X' prohibition sticker with red circle-slash baked into the art (rendered plain)",
        "isolated 1:1 die-cut expressive cast pose sticker referencing img/ref_<name>.jpg (for reaction swaps & surprises)",
        "isolated 1:1 die-cut symbol or icon sticker matching the active topic look",
    ],
}
ACCENTS = [
    "bright natural flat cartoon palette (DEFAULT)",
    "warm golden-ochre painterly palette (ancient / history / myth)",
    "ink felt-tip off-white palette (psychology / numbers / comparisons)",
    "painted muted graphic-novel palette (survival / disasters)",
    "night deep-blue + firelight/moonlight palette (mysteries / space)",
]

DESIGN = __doc__
