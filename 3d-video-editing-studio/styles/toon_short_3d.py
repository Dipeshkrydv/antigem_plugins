# -*- coding: utf-8 -*-
"""Hand-Inked 2.5D/3D Animated Story Short — 2D expressive bean-head actors inside cel-shaded, ink-outlined, hand-painted 3D cinema worlds.

IDENTITY (Cinema Director & Hand-Inked 2.5D/3D Short Film Engine)
  Inspired by viral narrative animated shorts: expressive hand-inked 2D bean-head cartoon actors
  (variable-width plum ink outlines, soft crescent face shading, auto-blinking expressive faces,
  distinct story costumes & held props) staged inside richly hand-painted, two-tone cel-shaded
  3D worlds (`pirate_ship`, `bridge_town`, `memory_alley`) wrapped in a crisp screen-space
  World Ink Outline Pass. Every beat is staged like a real film: multi-actor physical action,
  firing cannons, glowing furnaces, towering curling tidal waves, collapsing suspension bridges,
  in-world 2D comic explosions/splashes/creaks, 7-frame impact flip-kicks, and continuous
  film-director keyframe camera choreography with shallow optical depth-of-field.

VISUAL GRAMMAR
  * Rig: `toon2d` (600x1000 hand-inked 2D actor cards on NOINK layer with multiply contact shadows)
  * 3D Worlds: `pirate_ship` (galleon deck + storm sea), `bridge_town` (1831 riverside town + collapsing bridge), `memory_alley` (twilight brick pawn alley)
  * Shader & Outline: Two-tone cel shader (`celMat`: warm sunlit key vs. cool indigo/violet shadow) + screen-space `WorldInkPass` (`#09070e`)
  * Action Props: `cannon_3d`, `furnace_3d`, `cauldron_3d`, `giant_wave_3d`, plus in-world 3D `worldFx` (`explosion`, `splash`, `fire`, `smoke`, `burst`, `creak`, `stars`)
  * Camera: Multi-beat film-director `camera.keys` glides + Hollywood boom moves + 7-frame alternating impact `kick`

AVOID
  stiff solo character waving in empty void, flat plastic CGI without ink outlines, boring tripod shots, book paragraphs.
"""

NAME = "toon_short_3d"
LABEL = "Hand-Inked 2.5D/3D Animated Story Short"
ALIASES = [
    "toon_short", "animated_short", "cinema_toon", "hand_inked_3d",
    "story_short_3d", "cel_3d", "comic_short_3d", "pirate_short",
]

PALETTE = {
    "canvas":  {"hex": "#D8C8AE", "use": "hand-painted parchment deck, sunlit plaster facades, warm highlight plane"},
    "ink":     {"hex": "#1B1222", "use": "crisp screen-space world ink outlines and deep plum character linework"},
    "muted":   {"hex": "#66789E", "use": "cool slate-indigo cel-shaded shadow plane and stormy ocean depth"},
    "accent1": {"hex": "#D94430", "use": "crimson ship railings, furnace magma, comic explosion impact bursts"},
    "accent2": {"hex": "#F4BC42", "use": "golden oil cauldron glow, captain trim, twilight pawnshop lantern warmth"},
    "accent3": {"hex": "#3B88C8", "use": "cerulean sky, cobalt seafoam crests, dramatic moonlit rim highlights"},
    "rule":    "warm sunlit cel plane vs cool indigo shadow plane, unified by crisp dark ink contours and punchy red-gold action FX",
}

TYPE = {
    "title": "display",
    "label": "hand",
    "number": "display",
    "caption": "caption",
    "max_words": {"title": 4, "label": 3, "keyword": 3},
    "boxes": ["mindHook", "say", "sign", "kineticCard"],
}

MOTION = {
    "entrances": ["director_key_glide", "impact_flip_kick", "whip_cut"],
    "camera": [
        "boom-low-hero", "boom-slam-in", "boom-crane-swoop",
        "boom-dutch-impact", "boom-dolly-vertigo", "boom-whip-reveal", "boom-rocket-pullback",
    ],
    "transitions": ["cut", "whip", "zoomthrough"],
    "never": ["solo character standing idle", "un-outlined plastic CGI", "static camera", "empty black background"],
}

STYLE = {
    "look": {
        "rig": "toon2d",
        "mood": "toon_day",
        "ink": True,
        "caption_mode": "word",
        "caption_color": "#FFFFFF",
        "highlight_color": "#F4BC42",
        "grade": "eq=contrast=1.08:saturation=1.16",
        "vignette": 0.24,
        "letterbox": 0.0,
        "transition": "cut",
        "camera": "boom-crane-swoop",
    },
    "prompt": {
        "lock": "expressive 2D hand-inked bean-head cartoon story characters with variable-width plum ink linework and soft crescent face shading acting inside a rich hand-painted, two-tone cel-shaded 3D world with crisp dark world ink outlines and painted comic action FX",
        "clarity": "multi-character foreground storytelling with unmistakable physical action props, dramatic depth-of-field layering, and strong silhouette separation",
        "medium": "2.5D hand-inked cartoon actor cards composited inside a cel-shaded Three.js 3D world with screen-space silhouette and crease ink pass",
        "lighting": "warm golden sunlight key contrasting against cool indigo-violet cel shadow planes with glowing orange practical fire and lamp pools",
        "palette": "warm oak parchment, deep plum ink, cool indigo shadow, crimson action bursts, sunlit gold accents, cerulean sea and sky",
        "camera": {"shot": "wide", "angle": "low", "lens": "35mm", "movement": "director-keyframe-glide"},
        "mood": "cinematic, playful, high-stakes, mischievous, visually kinetic",
        "quality": "razor-sharp black world ink outlines, tactile hand-painted brush grain, lively comic explosions and water splashes, smooth film-director camera choreography",
        "negative": "no photorealistic faces, no blank void background, no muddy unlit CGI, no text paragraphs, no watermark",
        "asset_medium": "hand-painted 3D galleon deck, 1831 riverside bridge town, twilight brick pawn alley, firing cannons, glowing brick furnace, curling tidal waves, and 2D cartoon cast",
    },
}

RECIPES = {
    "pirate_cannon_hook": {
        "use_for": ["hook", "action", "climax"],
        "layout": "action_deck_explosion",
        "shot": {
            "set": "pirate_ship", "mood": "toon_day", "ink": True,
            "cast": {
                "cap": {"preset": "toon_captain", "at": [-2.2, 0.35, 1.8], "face": "smirk", "prop": "sword", "do": [{"do": "point", "at": 0}]},
                "gunner": {"preset": "toon_pirate", "at": [1.8, 0.35, 1.4], "face": "grin", "prop": "torch", "do": [{"do": "cheer", "at": 0.2}]},
            },
            "props": [
                {"type": "cannon_3d", "at": [0.2, 0.35, 0.5], "rotY": -0.35, "fireAt": 0.75},
                {"type": "furnace_3d", "at": [-4.2, 0.35, -2.0], "rotY": 0.45},
            ],
            "worldFx": [
                {"type": "explosion", "at": [1.6, 1.8, 0.0], "scale": 2.8, "start": 0.72, "dur": 0.9},
                {"type": "smoke", "at": [2.0, 2.5, -0.3], "scale": 2.4, "start": 0.8, "dur": 1.2},
            ],
            "camera": {"on": "cap", "shot": "wide", "angle": "low", "move": "boom-low-hero"},
            "fx": [{"kick": 0.38, "at": 0.75}],
        },
    },
    "storm_wave_compare": {
        "use_for": ["compare", "tension", "action"],
        "layout": "storm_oil_pour",
        "shot": {
            "set": "pirate_ship", "setOpts": {"storm": True}, "mood": "toon_storm", "ink": True,
            "cast": {
                "chef": {"preset": "toon_chef", "at": [-1.2, 0.35, 1.5], "face": "shock", "prop": "cauldron"},
                "sailor": {"preset": "toon_sailor", "at": [2.2, 0.35, 1.8], "face": "scared", "do": [{"do": "tremble", "at": 0}]},
            },
            "props": [
                {"type": "cauldron_3d", "at": [0.1, 0.35, 1.2], "pour": True},
                {"type": "giant_wave_3d", "at": [0, -0.4, -7.8], "scale": 1.15},
            ],
            "worldFx": [
                {"type": "splash", "at": [0.8, 1.6, -2.5], "scale": 3.4, "start": 0.2, "dur": 1.6},
            ],
            "camera": {"on": ["chef", "sailor"], "shot": "full", "angle": "low", "move": "boom-dutch-impact"},
            "fx": [{"kick": 0.30, "at": 0.35}],
        },
    },
    "bridge_march_number": {
        "use_for": ["number", "fact", "revelation"],
        "layout": "bridge_resonance_collapse",
        "shot": {
            "set": "bridge_town", "setOpts": {"bounce": 0.42, "collapseAt": 1.6}, "mood": "toon_day", "ink": True,
            "cast": {
                "off": {"preset": "toon_officer", "at": [-1.8, 0.12, 1.5], "face": "angry", "prop": "sword", "do": [{"do": "walk", "at": 0}]},
                "s1": {"preset": "toon_soldier", "at": [0.4, 0.12, 0.8], "face": "strain", "prop": "rifle", "do": [{"do": "walk", "at": 0}]},
                "s2": {"preset": "toon_soldier", "at": [2.2, 0.12, 0.2], "face": "scared", "prop": "rifle", "do": [{"do": "walk", "at": 0}]},
            },
            "worldFx": [
                {"type": "creak", "at": [-0.5, 2.8, 0.5], "scale": 2.2, "start": 0.3, "dur": 1.1},
                {"type": "splash", "at": [0.5, -0.2, 0.5], "scale": 4.2, "start": 1.65, "dur": 1.3},
            ],
            "camera": {"on": "s1", "shot": "wide", "angle": "low", "move": "boom-crane-swoop"},
            "fx": [{"kick": 0.42, "at": 1.62}],
        },
    },
    "memory_shop_twist": {
        "use_for": ["revelation", "tension", "person"],
        "layout": "twilight_alley_deal",
        "shot": {
            "set": "memory_alley", "mood": "toon_storm", "ink": True,
            "cast": {
                "keeper": {"preset": "toon_hooded", "at": [-1.4, 0, -1.6], "face": "evil"},
                "kid": {"preset": "toon_hoodie", "at": [1.5, 0, 1.6], "face": "shock", "prop": "money_bag"},
            },
            "worldFx": [
                {"type": "stars", "at": [-1.4, 2.6, -1.5], "scale": 1.8, "start": 0.2, "dur": 1.4},
            ],
            "camera": {"on": "keeper", "shot": "medium", "angle": "low", "move": "boom-dolly-vertigo"},
            "fx": [],
        },
    },
    "furnace_insert_ecu": {
        "use_for": ["object", "fact", "transition"],
        "layout": "hot_shot_closeup",
        "shot": {
            "set": "pirate_ship", "mood": "toon_golden", "ink": True,
            "cast": {
                "pirate": {"preset": "toon_pirate", "at": [-2.2, 0.35, 1.2], "face": "grin", "prop": "torch"},
            },
            "props": [
                {"type": "furnace_3d", "at": [0.5, 0.35, 0.8], "rotY": -0.25},
            ],
            "worldFx": [
                {"type": "fire", "at": [0.5, 1.6, 1.4], "scale": 2.1, "start": 0.0, "dur": 2.0},
            ],
            "camera": {"on": [0.5, 1.4, 0.8], "shot": "close", "angle": "low", "move": "boom-slam-in"},
            "fx": [],
        },
    },
    "sunset_story_outro": {
        "use_for": ["outro", "verdict"],
        "layout": "golden_crane_pullback",
        "shot": {
            "set": "bridge_town", "mood": "toon_golden", "ink": True,
            "cast": {
                "hero": {"preset": "toon_hoodie", "at": [0, 0.12, 2.2], "face": "grin", "do": [{"do": "cheer", "at": 0}]},
                "pal": {"preset": "toon_kid", "at": [2.0, 0.12, 2.5], "face": "happy", "do": [{"do": "wave", "at": 0.1}]},
            },
            "worldFx": [
                {"type": "burst", "at": [0, 2.8, 2.0], "scale": 2.4, "start": 0.1, "dur": 1.2},
            ],
            "camera": {"on": "hero", "shot": "full", "move": "boom-rocket-pullback"},
            "fx": [],
        },
    },
}

BEAT_S = 1.15
MIX = {"scene": 0.55, "asset": 0.30, "reuse": 0.07, "text": 0.08}
MENU = {
    "scene": [
        "hand-painted 3D pirate galleon deck on rolling cel ocean",
        "1831 European riverside town with iron suspension bridge",
        "twilight brick memory-pawnshop alley with warm glowing window",
    ],
    "asset": [
        "15 hand-inked 2D bean-head story characters (captain, chef, pirate, sailor, soldier, officer, hooded, hoodie, kid, detective, king)",
        "recoiling naval cannon + glowing hot-shot brick furnace + pouring oil cauldron + giant curling storm wave",
        "in-world 2D comic explosions, water splash crowns, creak tension marks, flames, and smoke puffs",
    ],
}
ACCENTS = ["crimson cannon explosion burst", "golden oil & lantern warmth", "crisp screen-space world ink outlines"]
DESIGN = __doc__
