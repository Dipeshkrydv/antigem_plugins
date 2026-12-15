# -*- coding: utf-8 -*-
"""3D Painterly Anime World — live codeframes-anime-scenes wind-swept landscapes behind 3D characters & boom cameras.

IDENTITY (Powered Directly by github.com/code-frames/codeframes-anime-scenes)
  100% pure-code painterly anime landscapes drawn live frame-by-frame — 15 procedural anime tree
  species (oak, linden, poplar, birch, pine, fir, autumn, rust, gold, teal, spread, lean, faded),
  thousands of wind-swept grass blades, cel-shaded drifting cumulus clouds, Japanese utility poles
  and wooden fences, volumetric god rays, gliding cloud shadows, and fluttering torn leaves moving
  in ONE shared layered wind field — coupled seamlessly behind transparent Three.js WebGL 3D actors
  (Stickman, Chibi Mythology, Puppet, or Roblox Blocky) casting real soft directional 3D shadows
  onto the sunlit anime grass!

VISUAL GRAMMAR
  * 6 Live Anime Worlds: `anime_hillside`, `anime_meadow` (with poles & fence), `anime_forest` (sun-shaft canopy),
    `anime_sunset` (golden-hour glow), `anime_autumn` (warm amber foliage), `anime_twilight` (indigo-pink sky)
  * Universal `animeBg`: ANY style (`stickman_3d`, `mythology_3d`, `puppet_3d`, `blocky_story`, etc.) can add
    `"animeBg": "hillside"|"meadow"|"deep"|"sunset"|"autumn"|"twilight"` to any shot!
  * Standalone 3D Prop: `{"type": "anime_tree", "species": "oak"|"autumn"|"pine"|"birch", "at": [...]}`
  * Boom Cameras: `boom-crane-swoop`, `boom-parallax-sweep`, `boom-slam-in`, `boom-low-hero`, `boom-rocket-pullback`

AVOID
  neon cyber-glitch clutter, harsh outlines on trees, static frozen clouds, muddy desaturated lighting.
"""

NAME = "anime_3d"
LABEL = "3D Painterly Anime World"
ALIASES = ["anime", "anime_bg", "anime_scenes", "ghibli_3d", "shinkai_3d", "painterly_3d"]

PALETTE = {
    "canvas":  {"hex": "#4C98DC", "use": "cerulean painterly anime sky and warm sunlit horizon"},
    "ink":     {"hex": "#1B2E3C", "use": "cool teal-indigo anime foliage shade and crisp strokes"},
    "muted":   {"hex": "#A7C3D6", "use": "atmospheric misty blue distant anime mountain ridges"},
    "accent1": {"hex": "#FFE066", "use": "warm afternoon sun glow, god rays, and key captions"},
    "accent2": {"hex": "#69A446", "use": "lush wind-swept sunlit anime hillside meadow green"},
    "accent3": {"hex": "#E06D24", "use": "warm sunset/autumn foliage amber highlight"},
    "rule":    "soft painted sunlight, warm golden highlights against cool teal-indigo shadows, zero neon clutter",
}

TYPE = {
    "title": "editorial",
    "label": "hand",
    "number": "display",
    "caption": "caption",
    "max_words": {"title": 5, "label": 3, "keyword": 3},
    "boxes": ["title", "say", "sign", "highlighter"],
}

MOTION = {
    "entrances": ["breeze_glide", "sunbeam_reveal", "boom_swoop"],
    "camera": ["boom-parallax-sweep", "boom-crane-swoop", "boom-slam-in", "boom-low-hero", "boom-snap-zoom", "boom-rocket-pullback"],
    "transitions": ["fade", "zoomthrough", "slide-left"],
    "never": ["neon cyberpunk strobe", "harsh black outlines on foliage", "static frozen grass"],
}

STYLE = {
    "look": {
        "rig": "stickman",
        "mood": "day",
        "caption_mode": "word",
        "caption_color": "#FFFFFF",
        "highlight_color": "#FFE066",
        "grade": "eq=contrast=1.04:saturation=1.08",
        "vignette": 0.16,
        "letterbox": 0.0,
        "transition": "fade",
        "camera": "boom-parallax-sweep",
    },
    "prompt": {
        "lock": "lush hand-painted Japanese anime landscape background with towering sunlit cumulus clouds, wind-blown hillside meadow grass, painterly trees swaying in layered wind, Japanese utility poles and wooden fence, warm afternoon god rays and cool teal shadows, paired with expressive 3D foreground character casting soft natural ground shadow",
        "clarity": "sweeping atmospheric depth separating sunlit foreground hero from hazy cerulean mountain horizon",
        "medium": "hybrid procedural Canvas2D painterly anime landscape engine + transparent Three.js WebGL 3D character render",
        "lighting": "warm upper-left afternoon sunlight with soft halation glow, subtle sun shafts, cool teal-indigo shade",
        "palette": "cerulean sky #4C98DC, sunlit meadow green #69A446, warm gold sun #FFE066, hazy teal ridge #A7C3D6",
        "camera": {"shot": "full", "angle": "eye", "lens": "35mm", "movement": "boom-parallax-sweep"},
        "mood": "nostalgic, cinematic, breathtaking, breezy, emotional",
        "quality": "authentic painted brushstroke foliage, silky wind gusts, smooth 3D camera parallax",
        "negative": "no neon lens flares, no dark muddy grunge, no static plastic trees, no watermark",
        "asset_medium": "live procedural painterly anime hillside/meadow/forest/sunset backdrops + 3D character casting shadow-catcher ground shadows",
    },
}

RECIPES = {
    "hillside_hook": {
        "use_for": ["hook"],
        "layout": "anime_hillside_swoop",
        "shot": {
            "set": "anime_hillside", "mood": "day",
            "cast": {"hero": {"preset": "stickman", "spot": "front", "face": "surprised", "do": [{"do": "point", "at": 0}]}},
            "camera": {"on": "hero", "shot": "full", "angle": "eye", "move": "boom-parallax-sweep"},
            "fx": [{"sparkle": "hero", "at": 0.12}],
        },
    },
    "meadow_stat": {
        "use_for": ["number", "fact"],
        "layout": "anime_meadow_poles",
        "shot": {
            "set": "anime_meadow", "mood": "day",
            "cast": {"hero": {"preset": "stick_hoodie", "spot": "left", "face": "smile", "do": [{"do": "talk", "at": 0}]}},
            "props": [{"type": "giant_numeral", "at": [2.2, 0, -2.0], "text": "15 TREES", "color": "#ffe066", "bg": "#1b2e3c"}],
            "camera": {"on": "hero", "shot": "full", "move": "boom-slam-in"},
            "fx": [],
        },
    },
    "sunset_compare": {
        "use_for": ["compare"],
        "layout": "anime_sunset_duo",
        "shot": {
            "set": "anime_sunset", "mood": "sunset",
            "cast": {
                "a": {"preset": "stickman", "spot": "left", "face": "think"},
                "b": {"preset": "deity", "spot": "right", "face": "smile"},
            },
            "camera": {"on": ["a", "b"], "shot": "full", "move": "boom-pendulum"},
            "fx": [],
        },
    },
    "deep_forest_revelation": {
        "use_for": ["revelation", "climax"],
        "layout": "anime_sunbeam_forest",
        "shot": {
            "set": "anime_forest", "mood": "day",
            "cast": {"hero": {"preset": "stickman", "spot": "center", "face": "shock", "do": [{"do": "cheer", "at": 0}]}},
            "camera": {"on": "hero", "shot": "medium", "move": "boom-low-hero"},
            "fx": [{"shockwave": True, "on": "hero", "at": 0.1}],
        },
    },
    "autumn_quote": {
        "use_for": ["quote"],
        "layout": "anime_autumn_breeze",
        "shot": {
            "set": "anime_autumn", "mood": "sunset",
            "cast": {"hero": {"preset": "stickman", "spot": "center", "face": "happy", "do": [{"do": "wave", "at": 0}]}},
            "camera": {"on": "hero", "shot": "full", "move": "boom-crane-swoop"},
            "fx": [{"say": "FEEL THE WIND", "on": "hero", "at": 0.12}],
        },
    },
    "twilight_outro": {
        "use_for": ["outro"],
        "layout": "anime_twilight_pullback",
        "shot": {
            "set": "anime_twilight", "mood": "sunset",
            "cast": {"hero": {"preset": "stickman", "spot": "front", "face": "grin", "do": [{"do": "wave", "at": 0}]}},
            "camera": {"on": "hero", "shot": "full", "move": "boom-rocket-pullback"},
            "fx": [{"sparkle": "hero", "at": 0.1}],
        },
    },
}

BEAT_S = 1.2
MIX = {"scene": 0.55, "asset": 0.30, "reuse": 0.08, "text": 0.07}
MENU = {
    "scene": ["windy painterly anime hillside", "sunlit anime meadow with utility poles & fence", "deep emerald sun-shaft anime forest", "golden sunset & twilight anime horizon"],
    "asset": ["live 15-species painterly anime trees", "thousands of wind-swept grass blades", "3D character with real shadow-catcher sunlight shadow", "drifting sunlit motes"],
}
ACCENTS = ["warm golden god rays", "cool teal foliage shadows", "cerulean cumulus sky"]
DESIGN = __doc__
