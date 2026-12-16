# -*- coding: utf-8 -*-
"""3D Hand-Drawn Sketchbook & Crayon World — warm #F8F6EF 3D open sketchbook with strict 3-crayon pop.

IDENTITY (Converted from 2D Hand-Drawn Doodle -> Full 3D Sketchbook Pop-Up World)
  A smart friend explains ideas on a giant open 3D spiral-bound sketchbook (`sketchbook_3d`).
  Ruled warm `#F8F6EF` paper floor, gleaming metal spiral rings, oversized red/yellow/blue wax crayons
  resting along the edges, and expressive ink-outlined stickman/sketch heroes (`rig: stickman`)
  leaping across the 3D pages with bright studio light and playful boom sweeps.

VISUAL GRAMMAR
  * Stage: `sketchbook_3d` (warm `#F8F6EF` ruled paper floor, spiral rings, giant red/yellow/blue crayons)
  * Strict 3-Crayon Palette: tomato red `#E5482F`, sunflower yellow `#F6BE1A`, cobalt blue `#2B6CB0`
  * Boom Cameras: `boom-crane-swoop`, `boom-parallax-sweep`, `boom-slam-in`, `boom-pendulum`, `boom-rocket-pullback`

AVOID
  photorealistic dark lighting, neon cyberpunk effects, chaotic rainbow clutter beyond the 3 crayons.
"""

NAME = "doodle_3d"
LABEL = "3D Hand-Drawn Sketchbook & Crayon"
ALIASES = ["doodle", "hand_drawn", "hand_drawn_doodle", "crayon_3d", "sketchbook_3d", "whiteboard_3d"]

PALETTE = {
    "canvas":  {"hex": "#F8F6EF", "use": "warm textured 3D sketchbook paper surface"},
    "ink":     {"hex": "#1F1C18", "use": "felt-tip black ink outlines and handwriting"},
    "muted":   {"hex": "#8A8378", "use": "faint ruled notebook lines and pencil marks"},
    "accent1": {"hex": "#E5482F", "use": "tomato red crayon: warning, mistake, problem"},
    "accent2": {"hex": "#F6BE1A", "use": "sunflower yellow crayon: idea, insight, highlighter"},
    "accent3": {"hex": "#2B6CB0", "use": "cobalt blue crayon: hero, clarity, solution"},
    "rule":    "warm #F8F6EF sketchbook paper + felt-tip ink + STRICTLY three wax crayon accents (red, yellow, blue)",
}

TYPE = {
    "title": "hand",
    "label": "hand",
    "number": "display",
    "caption": "caption",
    "max_words": {"title": 5, "label": 3, "keyword": 3},
    "boxes": ["highlighter", "say", "sign"],
}

MOTION = {
    "entrances": ["sketch_pop", "page_swoop", "crayon_drop"],
    "camera": ["boom-crane-swoop", "boom-parallax-sweep", "boom-slam-in", "boom-pendulum", "boom-rocket-pullback"],
    "transitions": ["slide-left", "whip", "cut"],
    "never": ["dark horror fog", "neon glow bloom", "photorealistic skin"],
}

STYLE = {
    "look": {
        "rig": "stickman",
        "mood": "editorial",
        "caption_mode": "word",
        "caption_color": "#1F1C18",
        "highlight_color": "#E5482F",
        "grade": "eq=contrast=1.05:saturation=1.06",
        "vignette": 0.14,
        "letterbox": 0.0,
        "transition": "slide-left",
        "camera": "boom-crane-swoop",
    },
    "prompt": {
        "lock": "warm tactile 3D open spiral-bound sketchbook diorama on #F8F6EF ruled paper with giant red yellow and blue wax crayons resting along the margins, expressive black-ink stickman figure popping off the page casting soft paper shadows",
        "clarity": "minimalist warm sketchbook staging with massive clean paper negative space and crisp ink contrast",
        "medium": "3D Three.js physical sketchbook craft stage with hand-drawn ink character",
        "lighting": "bright soft natural desk-window daylight with gentle warm paper bounce",
        "palette": "warm paper #F8F6EF, felt ink #1F1C18, tomato red #E5482F, sunflower yellow #F6BE1A, cobalt blue #2B6CB0",
        "camera": {"shot": "full", "angle": "high", "lens": "40mm", "movement": "boom-crane-swoop"},
        "mood": "friendly, handmade, clever, warm, crystal clear",
        "quality": "clean paper grain, tactile wax crayons, zero digital harshness, fluid 3D boom glides",
        "negative": "no dark neon, no shiny CGI metal, no cluttered rainbow colors, no watermark",
        "asset_medium": "3D open sketchbook stage, giant wax crayons, ink stickman hero, wooden signposts, 3D crayon numerals",
    },
}

RECIPES = {
    "page_open_hook": {
        "use_for": ["hook"],
        "layout": "sketchbook_swoop",
        "shot": {
            "set": "sketchbook_3d", "mood": "editorial",
            "cast": {"hero": {"preset": "stickman", "spot": "front", "face": "happy", "do": [{"do": "wave", "at": 0}]}},
            "props": [{"type": "signpost_3d", "at": [3.5, 0, -2.0], "left": "MYTH", "right": "FACT"}],
            "camera": {"on": "hero", "shot": "wide", "angle": "high", "move": "boom-crane-swoop"},
            "fx": [{"highlighter": {"text": "DRAW IT OUT", "bg": "#f6be1a", "color": "#1f1c18"}, "at": 0.1}],
        },
    },
    "crayon_stat": {
        "use_for": ["number", "fact"],
        "layout": "notebook_numeral",
        "shot": {
            "set": "sketchbook_3d", "mood": "editorial",
            "cast": {"hero": {"preset": "stickman", "spot": "left", "face": "surprised", "do": [{"do": "point", "at": 0}]}},
            "props": [{"type": "giant_numeral", "at": [2.2, 0, -2.0], "text": "3 STEPS", "color": "#e5482f", "bg": "#f8f6ef"}],
            "camera": {"on": "hero", "shot": "medium", "move": "boom-slam-in"},
            "fx": [],
        },
    },
    "crayon_compare": {
        "use_for": ["compare"],
        "layout": "red_vs_blue_sketch",
        "shot": {
            "set": "sketchbook_3d", "mood": "editorial",
            "cast": {
                "a": {"preset": "stickman", "shirt": "#e5482f", "spot": "left", "face": "strain"},
                "b": {"preset": "stickman", "shirt": "#2b6cb0", "spot": "right", "face": "grin"},
            },
            "camera": {"on": ["a", "b"], "shot": "full", "move": "boom-pendulum"},
            "fx": [{"vsSplit": {"left": "WRONG", "right": "SMART"}, "at": 0.1}],
        },
    },
    "eureka_doodle": {
        "use_for": ["revelation", "climax"],
        "layout": "bulb_sketch_pop",
        "shot": {
            "set": "sketchbook_3d", "mood": "editorial",
            "cast": {"hero": {"preset": "stickman", "spot": "center", "face": "shock", "do": [{"do": "jump", "at": 0}]}},
            "camera": {"on": "hero", "shot": "close", "move": "boom-snap-zoom"},
            "fx": [{"bulb": "hero", "at": 0.08}, {"sparkle": "hero", "at": 0.15}],
        },
    },
    "note_quote": {
        "use_for": ["quote"],
        "layout": "margin_note",
        "shot": {
            "set": "sketchbook_3d", "mood": "editorial",
            "cast": {"hero": {"preset": "stickman", "spot": "center", "face": "smile", "do": [{"do": "think", "at": 0}]}},
            "camera": {"on": "hero", "shot": "medium", "move": "boom-parallax-sweep"},
            "fx": [{"say": "KEEP IT SIMPLE", "on": "hero", "at": 0.12}],
        },
    },
    "sketch_outro": {
        "use_for": ["outro"],
        "layout": "book_pullback",
        "shot": {
            "set": "sketchbook_3d", "mood": "editorial",
            "cast": {"hero": {"preset": "stickman", "spot": "front", "face": "grin", "do": [{"do": "wave", "at": 0}]}},
            "camera": {"on": "hero", "shot": "wide", "move": "boom-rocket-pullback"},
            "fx": [{"sparkle": "hero", "at": 0.1}],
        },
    },
}

BEAT_S = 1.15
MIX = {"scene": 0.48, "asset": 0.34, "reuse": 0.08, "text": 0.10}
MENU = {
    "scene": ["3D open spiral sketchbook", "ruled warm paper tabletop", "giant wax crayon border"],
    "asset": ["ink stickman character", "giant 3D red/yellow/blue wax crayons", "wooden signpost", "highlighter headlines"],
}
ACCENTS = ["tomato red crayon", "sunflower yellow insight", "cobalt blue clarity"]
DESIGN = __doc__
