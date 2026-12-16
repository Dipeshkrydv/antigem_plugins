# -*- coding: utf-8 -*-
"""3D Stickman Storytelling — expressive 2.5D/3D ink stickmen inside richly textured, cinema-lit 3D worlds.

IDENTITY (Converted from 2D Stickman Hybrid -> Full 3D Cinema)
  Crisp white-head comic stickman characters with thick black ink contours, expressive eyebrows/eyes,
  oversized modern hoodies, shorts, and sneakers — staged inside richly textured, volumetrically lit
  3D Three.js worlds (`stickman_cliff`, `city`, `street`, `classroom`, `office`). Selective saturated
  color pops against stylized slate/warm 3D landscapes with explosive boom camera choreography.

VISUAL GRAMMAR
  * Rig: `stickman` (spherical white head + BackSide black ink shell + ink-cylinder limbs + hoodie)
  * 3D Worlds: dramatic mountain cliffs (`stickman_cliff`), sunlit city streets, study desks
  * Boom Cameras: `boom-crane-swoop`, `boom-slam-in`, `boom-low-hero`, `boom-whip-reveal`, `boom-orbit-360`
  * Zero book-style paragraphs: punchy 1-3 word callouts, wooden 3D signposts, bold kinetic reactions

AVOID
  wall-of-text paragraphs, flat unlit 2D cutouts, muddy colors, static boring tripod shots.
"""

NAME = "stickman_3d"
LABEL = "3D Stickman Storytelling"
ALIASES = ["stickman", "stickman_hybrid", "stick_figure_3d", "stick_3d"]

PALETTE = {
    "canvas":  {"hex": "#F5F1E6", "use": "warm daylight highlights and stickman head white"},
    "ink":     {"hex": "#181614", "use": "thick 3D comic ink outlines and stick limbs"},
    "muted":   {"hex": "#6E665C", "use": "stylized slate mountain/city background tones"},
    "accent1": {"hex": "#D63C28", "use": "marker crimson: problem, danger, boom callouts"},
    "accent2": {"hex": "#F0AF0F", "use": "warm amber: insight, lightbulb, signpost gold"},
    "accent3": {"hex": "#2A6BD1", "use": "cobalt blue: hero hoodie and solution pop"},
    "rule":    "expressive black-and-white ink stickman with ONE bold hero hoodie color popping inside cinema-lit 3D worlds",
}

TYPE = {
    "title": "display",
    "label": "hand",
    "number": "display",
    "caption": "caption",
    "max_words": {"title": 4, "label": 3, "keyword": 3},
    "boxes": ["sign", "mindHook", "say", "kineticCard"],
}

MOTION = {
    "entrances": ["boom_pop", "spring_drop", "whip_slide"],
    "camera": ["boom-crane-swoop", "boom-slam-in", "boom-low-hero", "boom-whip-reveal", "boom-orbit-360", "boom-snap-zoom"],
    "transitions": ["whip", "zoomthrough", "cut"],
    "never": ["book paragraphs", "flat static camera", "photoreal human avatars"],
}

STYLE = {
    "look": {
        "rig": "stickman",
        "mood": "day",
        "caption_mode": "word",
        "caption_color": "#FFFFFF",
        "highlight_color": "#F0AF0F",
        "grade": "eq=contrast=1.07:saturation=1.12",
        "vignette": 0.22,
        "letterbox": 0.0,
        "transition": "whip",
        "camera": "boom-crane-swoop",
    },
    "prompt": {
        "lock": "expressive 2.5D ink-outlined comic stickman with clean white round head, thick black contour lines, and modern cobalt hoodie standing inside a richly textured, cinema-lit 3D stylized environment with volumetric depth and dramatic rim lighting",
        "clarity": "bold hero silhouette in foreground with layered misty 3D scenery and generous upper negative space",
        "medium": "hybrid 3D Three.js PBR stylized environment with cel-outlined ink stickman character",
        "lighting": "cinematic golden-daylight directional key light, subtle horizon glow, crisp soft ground shadows",
        "palette": "ink black, pure head white, slate mountain grey, vibrant cobalt blue, warm amber, crimson accent",
        "camera": {"shot": "full", "angle": "low", "lens": "35mm", "movement": "boom-crane-swoop"},
        "mood": "energetic, witty, mind-expanding, visually explosive",
        "quality": "razor-sharp ink outlines, rich 3D lighting depth, dynamic boom camera momentum",
        "negative": "no wall of text, no subtitles, no photorealistic human faces, no watermark, no blurry artifacts",
        "asset_medium": "3D stylized cliff, street, classroom, and city worlds paired with articulated ink stickman hero and 3D signposts",
    },
}

RECIPES = {
    "cliff_hook": {
        "use_for": ["hook"],
        "layout": "scenic_cliff_boom",
        "shot": {
            "set": "stickman_cliff", "mood": "sunset",
            "cast": {"hero": {"preset": "stickman", "spot": "front", "face": "shock", "do": [{"do": "point", "at": 0}]}},
            "props": [{"type": "signpost_3d", "at": [3.8, 0, -1.5], "left": "TRAP", "right": "TRUTH"}],
            "camera": {"on": "hero", "shot": "wide", "angle": "low", "move": "boom-crane-swoop"},
            "fx": [{"speedLines": True, "at": 0.05, "dur": 0.8}],
        },
    },
    "stat_slam": {
        "use_for": ["number", "fact"],
        "layout": "numeral_boom",
        "shot": {
            "set": "stickman_cliff", "mood": "day",
            "cast": {"hero": {"preset": "stick_hoodie", "spot": "left", "face": "surprised", "do": [{"do": "jump", "at": 0.1}]}},
            "props": [{"type": "giant_numeral", "at": [2.2, 0, -2.5], "text": "35,000", "color": "#f0af0f"}],
            "camera": {"on": "hero", "shot": "medium", "move": "boom-slam-in"},
            "fx": [{"shockwave": True, "on": "hero", "at": 0.12}],
        },
    },
    "fork_compare": {
        "use_for": ["compare"],
        "layout": "duo_pendulum",
        "shot": {
            "set": "street", "mood": "day",
            "cast": {
                "a": {"preset": "stickman", "spot": "left", "face": "strain", "do": [{"do": "facepalm", "at": 0}]},
                "b": {"preset": "stick_hoodie", "spot": "right", "face": "grin", "do": [{"do": "cheer", "at": 0.1}]},
            },
            "camera": {"on": ["a", "b"], "shot": "full", "move": "boom-pendulum"},
            "fx": [{"vsSplit": {"left": "99%", "right": "1%"}, "at": 0.1}],
        },
    },
    "mind_revelation": {
        "use_for": ["revelation", "climax"],
        "layout": "dolly_shock",
        "shot": {
            "set": "city", "mood": "sunset",
            "cast": {"hero": {"preset": "stickman", "spot": "center", "face": "shock", "do": [{"do": "spin", "at": 0}]}},
            "camera": {"on": "hero", "shot": "close", "move": "boom-dolly-vertigo"},
            "fx": [{"bulb": "hero", "at": 0.1}, {"shockwave": True, "on": "hero", "at": 0.15}],
        },
    },
    "tension_twist": {
        "use_for": ["tension"],
        "layout": "dutch_impact",
        "shot": {
            "set": "stickman_cliff", "mood": "night",
            "cast": {"hero": {"preset": "stick_explorer", "spot": "center", "face": "scared", "do": [{"do": "tremble", "at": 0}]}},
            "camera": {"on": "hero", "shot": "medium", "move": "boom-dutch-impact"},
            "fx": [{"mindHook": "WAIT A SECOND...", "at": 0.1}],
        },
    },
    "horizon_outro": {
        "use_for": ["outro"],
        "layout": "rocket_pullback",
        "shot": {
            "set": "stickman_cliff", "mood": "sunset",
            "cast": {"hero": {"preset": "stickman", "spot": "front", "face": "grin", "do": [{"do": "wave", "at": 0}]}},
            "camera": {"on": "hero", "shot": "full", "move": "boom-rocket-pullback"},
            "fx": [{"sparkle": "hero", "at": 0.15}],
        },
    },
}

BEAT_S = 1.05
MIX = {"scene": 0.48, "asset": 0.34, "reuse": 0.08, "text": 0.10}
MENU = {
    "scene": ["3D misty mountain cliff overlook", "sunlit 3D city street", "stylized 3D classroom", "dramatic night ridge"],
    "asset": ["stickman/stick_hoodie/stick_explorer rigs", "wooden 3D fork signpost", "giant 3D stat numerals", "speed lines & shockwaves"],
}
ACCENTS = ["cobalt hero hoodie", "amber insight pop", "crimson warning flash"]
DESIGN = __doc__
