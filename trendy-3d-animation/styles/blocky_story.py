# -*- coding: utf-8 -*-
"""Blocky 3D Storytime — fast, punchy 3D animated Shorts & story explainers.

IDENTITY
  High-energy 3D storytime animation set inside colourful miniature 3D worlds (city plazas,
  streets, classrooms, living rooms, clinics, farms). Expressive blocky characters with
  snappy poses, physical props (giant scrolling phones, routers, megaphones, barbells),
  stretchable limbs for visual metaphors, and rapid word-by-word captions.

VISUAL GRAMMAR
  * Every phrase (3-6 spoken words, 0.7-1.4s) gets a fresh camera angle, pose, or visual gag
  * Clear bright daylight (`mood: day`) or warm golden-hour (`mood: sunset`) with soft shadows
  * Exaggerated 3D scale gags (`legs`, `scale`, `bigphone`, `router`) driven directly from narration
  * Kinetic one-word captions in bold display typography with yellow/red highlight words

AVOID
  long static holds (>2.2s without pose/camera change), walls of body text, cluttered frames,
  blocked cameras (always keep hero head & prop unoccluded), repeating stamp badges (>2x/video).
"""

NAME = "blocky_story"
LABEL = "Blocky 3D Storytime"
ALIASES = ["blocky", "storytime", "roblox", "3d_story"]

PALETTE = {
    "canvas":  {"hex": "#FFF7D6", "use": "bright sky/floor highlights and warm caption accents"},
    "ink":     {"hex": "#111111", "use": "bold outlines, caption strokes, floor shadows"},
    "muted":   {"hex": "#6E7681", "use": "secondary architecture and background extras"},
    "accent1": {"hex": "#FF3B30", "use": "alert stamps, warning signs, urgent *keywords*"},
    "accent2": {"hex": "#FFE01B", "use": "highlight captions, starburst popups, lightbulb cues"},
    "accent3": {"hex": "#2980B9", "use": "primary sky/city tone and hero casual outfit"},
    "rule":    "bright miniature 3D world with 1 saturated hero prop or costume accent per beat",
}

TYPE = {
    "title": "display",
    "label": "caption",
    "number": "display",
    "caption": "caption",
    "max_words": {"title": 5, "label": 3, "keyword": 2, "say": 4},
    "boxes": ["sign", "say", "stamp", "title", "badge"],
}

MOTION = {
    "entrances": ["pop", "jump", "slide", "grow", "zoom"],
    "camera": ["boom-crane-swoop", "boom-slam-in", "boom-snap-zoom", "boom-whip-reveal", "ref-drone-descend", "boom-rocket-pullback"],
    "transitions": ["whip", "zoomthrough", "cut", "zoom", "flash"],
    "never": ["2+s frozen static cam", "jitter loops", "text paragraphs"],
}

STYLE = {
    "look": {
        "mood": "day",
        "caption_mode": "word",
        "caption_color": "#FFFFFF",
        "highlight_color": "#FFE01B",
        "grade": "eq=contrast=1.04:saturation=1.08",
        "vignette": False,
        "letterbox": 0.0,
        "transition": "cut",
        "camera": "boom-slam-in",
    },
    "prompt": {
        "lock": "clean chunky 3D geometric world, toy-like cel-friendly sunlit shaders, crisp silhouettes, high readability at phone scale",
        "clarity": "one clear blocky actor + one unmistakable physical 3D prop + unobstructed horizon/room depth",
        "medium": "real-time WebGL Three.js 3D animated scene with soft shadows and bloom",
        "lighting": "bright overhead key sun with warm rim light and bounced ambient fill",
        "palette": "saturated cobalt blue, cherry red, canary yellow against warm cream stone",
        "camera": {"shot": "full", "lens": "50deg", "angle": "eye", "movement": "ref-push"},
        "mood": "playful, punchy, brisk, viral storytime",
        "quality": "clean geometric surfaces, sharp antialiasing, vivid readable silhouettes",
        "negative": "no dark mud, no photoreal skin, no clutter, no paragraphs, no watermark",
        "asset_medium": "procedural 3D blocky character preset and 3D prop mesh",
    },
}

RECIPES = {
    "opener_drone": {
        "use_for": ["hook"],
        "layout": "wide_3d_stage",
        "shot": {
            "set": "plaza", "mood": "day",
            "cast": {"hero": {"preset": "kid", "spot": "front", "face": "shock", "do": [{"do": "wave", "at": 0}]}},
            "extras": {"walkers": 6},
            "camera": {"on": "hero", "shot": "wide", "move": "ref-drone-descend"},
            "fx": [{"title": {"text": "WAIT WHAT?", "style": "banner"}, "at": 0.1}],
        },
    },
    "scale_metaphor": {
        "use_for": ["fact", "climax"],
        "layout": "hero_3d_center",
        "shot": {
            "set": "street", "mood": "day",
            "cast": {"hero": {"preset": "kid", "spot": "center", "legs": 5, "face": "dizzy", "do": [{"do": "grow", "at": 0.1, "dur": 0.8}]}},
            "camera": {"on": "hero", "shot": "full", "angle": "low", "move": "ref-creep"},
            "fx": [{"punch": 0.18, "at": 0.15}],
        },
    },
    "big_number_sign": {
        "use_for": ["number"],
        "layout": "sign_hero_3d",
        "shot": {
            "set": "studio", "mood": "day",
            "cast": {"hero": {"preset": "boy", "spot": "left", "face": "shock", "do": [{"do": "point", "at": 0}]}},
            "camera": {"on": "hero", "shot": "medium", "move": "ref-push"},
            "fx": [{"sign": {"text": "300%", "color": "#FF3B30"}, "at": 0.1}],
        },
    },
    "split_compare": {
        "use_for": ["compare"],
        "layout": "duo_3d",
        "shot": {
            "set": "court", "mood": "day",
            "cast": {
                "a": {"preset": "worker", "spot": "left", "face": "strain", "do": [{"do": "shake", "at": 0}]},
                "b": {"preset": "girl", "spot": "right", "face": "happy", "do": [{"do": "run", "at": 0}]},
            },
            "camera": {"on": ["a", "b"], "shot": "full", "move": "ref-truck"},
            "fx": [{"icon": "exclaim", "on": "a", "at": 0.2}, {"sparkle": "b", "at": 0.4}],
        },
    },
    "reaction_closeup": {
        "use_for": ["quote", "revelation"],
        "layout": "closeup_3d",
        "shot": {
            "set": "living_room", "mood": "day",
            "cast": {"hero": {"preset": "kid", "spot": "center", "face": "smirk", "do": [{"do": "shrug", "at": 0}]}},
            "camera": {"on": "hero", "shot": "close", "move": "ref-insert"},
            "fx": [{"say": {"on": "hero", "text": "WAIT..."}, "at": 0.15}],
        },
    },
    "twist_outro": {
        "use_for": ["outro"],
        "layout": "hero_3d_center",
        "shot": {
            "set": "plaza", "mood": "sunset",
            "cast": {"hero": {"preset": "kid", "spot": "front", "face": "grin", "do": [{"do": "wave", "at": 0}]}},
            "extras": {"crowd": 6, "do": "clap"},
            "camera": {"on": "hero", "shot": "full", "move": "pullback-reveal"},
            "fx": [{"bulb": "hero", "at": 0.1}],
        },
    },
}

BEAT_S = 1.05
MIX = {"scene": 0.45, "asset": 0.35, "reuse": 0.10, "text": 0.10}
MENU = {
    "scene": ["plaza sunlit street", "suburban living_room", "classroom desks", "downtown city blocks", "outdoor farm road"],
    "asset": ["blocky kid/teen/worker presets", "giant phone/router/megaphone props", "stretch-leg or giant-scale transformations", "punchy sign cards & bubbles"],
}
ACCENTS = ["canary yellow highlights", "cherry red warning cards", "cobalt hero apparel"]
DESIGN = __doc__
