# -*- coding: utf-8 -*-
"""3D Arcade Challenge & Game World — vibrant level stages, score counters & retro bounce.

IDENTITY
  Gamified 3D explainers & challenge narratives framed as playful interactive stages (`studio`,
  `court`, `plaza`, `bedroom`). Features bold cyan/magenta/gold contrast, banner stage headers
  (`LEVEL 1`, `BOSS FIGHT`), buoyant jump/boing physics, score sign cards, and celebratory clap bursts.

VISUAL GRAMMAR
  * Saturated arcade accents (`#FF2E63`, `#FFE600`, `#08D9D6`) over clean dark/day stages
  * Upbeat jump, spin, celebrate poses paired with crisp blip, boing, pop, and applause SFX
  * Snappy jump-reframe and orbit-push camera choreography

AVOID
  desaturated gloomy sadness, slow lethargic pacing, or multi-sentence prose walls.
"""

NAME = "arcade_3d"
LABEL = "3D Arcade Challenge & Game World"
ALIASES = ["arcade", "game_3d", "retro_3d", "level_up"]

PALETTE = {
    "canvas":  {"hex": "#161829", "use": "deep arcade backdrop and shadow plate"},
    "ink":     {"hex": "#FFFFFF", "use": "crisp arcade HUD white"},
    "muted":   {"hex": "#6C7293", "use": "secondary stage props"},
    "accent1": {"hex": "#FF2E63", "use": "boss health, critical hit, level banner"},
    "accent2": {"hex": "#FFE600", "use": "high score, gold coins, *power-up* words"},
    "accent3": {"hex": "#08D9D6", "use": "player 1 neon cyan shield and boost glow"},
    "rule":    "vibrant primary neon arcade triad (magenta/yellow/cyan) on clean stage geometry",
}

TYPE = {
    "title": "mono",
    "label": "mono",
    "number": "display",
    "caption": "caption",
    "max_words": {"title": 4, "label": 3, "keyword": 2, "banner": 3},
    "boxes": ["banner", "sign", "say", "stamp"],
}

MOTION = {
    "entrances": ["pop", "jump", "spin", "flash"],
    "camera": ["boom-parallax-sweep", "boom-slam-in", "boom-orbit-360", "boom-spiral-dive", "boom-snap-zoom"],
    "transitions": ["zoomthrough", "whip", "glitch", "flash"],
    "never": ["dull slow sepia fade", "monotone gray wash", "static webcam talk"],
}

STYLE = {
    "look": {
        "rig": "voxel",
        "mood": "neon",
        "caption_mode": "word",
        "caption_color": "#FFFFFF",
        "highlight_color": "#00E1FF",
        "grade": "eq=contrast=1.10:saturation=1.24",
        "vignette": 0.24,
        "letterbox": 0.0,
        "transition": "zoomthrough",
        "camera": "boom-parallax-sweep",
    },
    "prompt": {
        "lock": "colorful stylized 3D game level world, toy-block arcade geometry, snappy playful poses, crisp HUD sign overlays",
        "clarity": "bold player 1 silhouette framed cleanly on arena floor with unobstructed score card zone",
        "medium": "Three.js real-time 3D gamified explainer world with bright bloom",
        "lighting": "vibrant studio rim lighting with electric cyan and magenta accents",
        "palette": "arcade cyan, hot magenta, golden coin yellow against deep indigo stage",
        "camera": {"shot": "full", "angle": "eye", "lens": "50deg", "movement": "orbit-push"},
        "mood": "energetic, competitive, fun, gamified",
        "quality": "clean geometric blocks, crisp contrast, unmistakable poses",
        "negative": "no muddy brown tones, no slow realistic blur, no cramped prose, no watermark",
        "asset_medium": "gamer/athlete blocky avatar with arcade banner and trophy props",
    },
}

RECIPES = {
    "level_start": {
        "use_for": ["hook"],
        "layout": "arcade_arena",
        "shot": {
            "set": "studio", "mood": "day",
            "cast": {"p1": {"preset": "gamer", "spot": "front", "face": "grin", "do": [{"do": "jump", "at": 0.1}]}},
            "camera": {"on": "p1", "shot": "full", "move": "jump-reframe"},
            "fx": [{"title": {"text": "STAGE 01", "style": "banner"}, "at": 0.05}],
        },
    },
    "score_counter": {
        "use_for": ["number"],
        "layout": "hud_score_3d",
        "shot": {
            "set": "court", "mood": "day",
            "cast": {"p1": {"preset": "gamer", "spot": "left", "face": "happy", "do": [{"do": "cheer", "at": 0}]}},
            "camera": {"on": "p1", "shot": "medium", "move": "orbit-push"},
            "fx": [{"sign": {"text": "+999 XP", "color": "#08D9D6"}, "at": 0.1}],
        },
    },
    "p1_vs_boss": {
        "use_for": ["compare"],
        "layout": "versus_3d",
        "shot": {
            "set": "court", "mood": "night",
            "cast": {
                "p1": {"preset": "kid", "spot": "left", "face": "happy", "do": [{"do": "jump", "at": 0}]},
                "boss": {"preset": "boss", "spot": "right", "legs": 2, "face": "angry", "do": [{"do": "slam", "at": 0.2}]},
            },
            "camera": {"on": ["p1", "boss"], "shot": "full", "move": "truck-through"},
            "fx": [{"stamp": {"text": "VS", "color": "#FF2E63"}, "at": 0.1}],
        },
    },
    "powerup_unlock": {
        "use_for": ["revelation", "fact"],
        "layout": "powerup_stage",
        "shot": {
            "set": "studio", "mood": "day",
            "cast": {"p1": {"preset": "gamer", "spot": "center", "face": "shock", "do": [{"do": "jump", "at": 0.1}]}},
            "camera": {"on": "p1", "shot": "close", "move": "fast-push"},
            "fx": [{"sparkle": "p1", "at": 0.1}, {"bulb": "p1", "at": 0.2}],
        },
    },
    "map_overview": {
        "use_for": ["place", "list"],
        "layout": "topdown_board",
        "shot": {
            "set": "plaza", "mood": "day",
            "cast": {"p1": {"preset": "gamer", "spot": "front", "face": "happy", "do": [{"do": "run", "at": 0}]}},
            "extras": {"walkers": 5},
            "camera": {"on": "p1", "shot": "wide", "angle": "top", "move": "ref-topdown"},
            "fx": [{"say": {"on": "p1", "text": "SPEEDRUN!"}, "at": 0.15}],
        },
    },
    "victory_outro": {
        "use_for": ["outro"],
        "layout": "podium_finish",
        "shot": {
            "set": "studio", "mood": "day",
            "cast": {"p1": {"preset": "gamer", "spot": "front", "face": "grin", "do": [{"do": "cheer", "at": 0}]}},
            "extras": {"crowd": 6, "do": "clap"},
            "camera": {"on": "p1", "shot": "full", "move": "pullback-reveal"},
            "fx": [{"sign": {"text": "HIGH SCORE!", "color": "#FFE600"}, "at": 0.1}],
        },
    },
}

BEAT_S = 0.90
MIX = {"scene": 0.45, "asset": 0.35, "reuse": 0.10, "text": 0.10}
MENU = {
    "scene": ["bright studio arena", "outdoor game court", "night boss battle court", "bedroom gaming setup"],
    "asset": ["gamer/boss/athlete cast", "XP/score banner signs", "jump/spin/clap game actions", "blip/boing/applause SFX"],
}
ACCENTS = ["electric cyan player hue", "coin gold score signs", "boss magenta alerts"]
DESIGN = __doc__
