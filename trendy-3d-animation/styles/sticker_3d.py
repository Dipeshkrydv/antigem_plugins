# -*- coding: utf-8 -*-
"""3D Pop-Art Vinyl Sticker Studio — thick extruded glossy vinyl die-cut 3D stickers & explosive comic booms.

IDENTITY (Converted from 2D Sticker Hybrid -> Full 3D Extruded Vinyl Pop-Art)
  Every character, prop, and badge is a tactile, glossy 3D vinyl die-cut piece with a crisp thick
  white outer border (`rig: sticker`) standing upright on a teal craft cutting mat (`sticker_mat`).
  Extruded 3D comic badges (`GOOD!`, `BOOM!`, `CRASH!`), playful satirical props, speed lines,
  and explosive spring-slam boom zooms create hyper-viral social retention.

VISUAL GRAMMAR
  * Stage: `sticker_mat` (teal cutting mat with white grid + paper backplate + pop-art pedestals)
  * Rig: `sticker` (glossy laminated 3D character backed by a thick pure-white die-cut vinyl silhouette)
  * Props: `comic_word_3d`, `bigphone`, `money`, `trophy`, `balloon`
  * Boom Cameras: `boom-slam-in`, `boom-snap-zoom`, `boom-dutch-impact`, `boom-whip-reveal`, `boom-pendulum`

AVOID
  long textbook paragraphs, grim dark noir shadows, muted desaturated grays, flat borderless stickers.
"""

NAME = "sticker_3d"
LABEL = "3D Pop-Art Vinyl Sticker"
ALIASES = ["sticker", "sticker_hybrid", "pop_art_3d", "vinyl_3d", "cutout_3d"]

PALETTE = {
    "canvas":  {"hex": "#1D6F6A", "use": "teal craft cutting-mat 3D table surface"},
    "ink":     {"hex": "#141416", "use": "bold comic ink strokes and shadow depth"},
    "muted":   {"hex": "#F4F1EA", "use": "clean warm paper backdrop and white vinyl rims"},
    "accent1": {"hex": "#E63946", "use": "pop crimson: bevels, punchlines, crash badges"},
    "accent2": {"hex": "#FFB703", "use": "sunflower pop: comic faces, money, highlights"},
    "accent3": {"hex": "#06D6A0", "use": "mint pop: good verdicts, rewards, checkmarks"},
    "rule":    "crisp pure-white vinyl borders around hyper-saturated pop-art 3D forms on a clean teal cutting mat",
}

TYPE = {
    "title": "display",
    "label": "display",
    "number": "display",
    "caption": "caption",
    "max_words": {"title": 3, "label": 2, "keyword": 2},
    "boxes": ["kineticCard", "sign", "say", "stamp"],
}

MOTION = {
    "entrances": ["spring_slam", "vinyl_pop", "whip_drop"],
    "camera": ["boom-slam-in", "boom-snap-zoom", "boom-dutch-impact", "boom-whip-reveal", "boom-pendulum"],
    "transitions": ["whip", "zoom", "slide-up"],
    "never": ["book-length text", "slow dreary fades", "unbordered murky cutouts"],
}

STYLE = {
    "look": {
        "rig": "sticker",
        "mood": "editorial",
        "caption_mode": "word",
        "caption_color": "#FFFFFF",
        "highlight_color": "#FFB703",
        "grade": "eq=contrast=1.08:saturation=1.22",
        "vignette": 0.16,
        "letterbox": 0.0,
        "transition": "whip",
        "camera": "boom-slam-in",
    },
    "prompt": {
        "lock": "vibrant 3D extruded glossy vinyl die-cut sticker diorama standing on a teal craft cutting mat with white grid lines, every character and prop wrapped in a thick crisp white beveled vinyl rim casting soft studio shadows, 3D extruded yellow-and-red comic typography badges",
        "clarity": "punchy pop-art silhouette with instant visual readability and bold negative space",
        "medium": "3D Three.js glossy vinyl die-cut pop-art studio animation",
        "lighting": "bright crisp softbox pop-art studio lighting with subtle glossy specular highlights",
        "palette": "teal cutting mat #1D6F6A, pure white vinyl #FFFFFF, pop crimson #E63946, sunflower #FFB703, mint #06D6A0",
        "camera": {"shot": "full", "angle": "eye", "lens": "35mm", "movement": "boom-slam-in"},
        "mood": "playful, satirical, punchy, scroll-stopping, energetic",
        "quality": "glossy vinyl sheen, clean die-cut white borders, crisp snappy boom camera punches",
        "negative": "no dark depressing noir, no multi-line paragraphs, no flat muddy tones, no watermark",
        "asset_medium": "3D vinyl die-cut characters, extruded 3D comic word badges (BOOM/GOOD/CRASH), satirical 3D props",
    },
}

RECIPES = {
    "comic_slam_hook": {
        "use_for": ["hook"],
        "layout": "sticker_boom_opener",
        "shot": {
            "set": "sticker_mat", "mood": "editorial",
            "cast": {"star": {"preset": "sticker_star", "spot": "front", "face": "shock", "do": [{"do": "jump", "at": 0}]}},
            "props": [{"type": "comic_word_3d", "at": [2.8, 0, -1.8], "text": "BOOM!", "bg": "#ffb703", "bevel": "#e63946"}],
            "camera": {"on": "star", "shot": "full", "move": "boom-slam-in"},
            "fx": [{"speedLines": True, "at": 0.05, "dur": 0.8}, {"shockwave": True, "on": "star", "at": 0.1}],
        },
    },
    "pop_number": {
        "use_for": ["number", "fact"],
        "layout": "vinyl_stat_pop",
        "shot": {
            "set": "sticker_mat", "mood": "editorial",
            "cast": {"star": {"preset": "sticker_star", "spot": "left", "face": "grin", "do": [{"do": "point", "at": 0}]}},
            "props": [{"type": "giant_numeral", "at": [2.4, 0, -1.5], "text": "100%", "color": "#06d6a0", "bg": "#141416"}],
            "camera": {"on": "star", "shot": "medium", "move": "boom-snap-zoom"},
            "fx": [],
        },
    },
    "satire_compare": {
        "use_for": ["compare"],
        "layout": "sticker_vs_mat",
        "shot": {
            "set": "sticker_mat", "mood": "editorial",
            "cast": {
                "a": {"preset": "sticker_star", "spot": "left", "face": "angry"},
                "b": {"preset": "kid", "rig": "sticker", "spot": "right", "face": "happy"},
            },
            "camera": {"on": ["a", "b"], "shot": "full", "move": "boom-pendulum"},
            "fx": [{"vsSplit": {"left": "FAKE", "right": "REAL"}, "at": 0.1}],
        },
    },
    "crash_twist": {
        "use_for": ["tension", "climax"],
        "layout": "dutch_vinyl_hit",
        "shot": {
            "set": "sticker_mat", "mood": "editorial",
            "cast": {"star": {"preset": "sticker_star", "spot": "center", "face": "dizzy", "do": [{"do": "shake", "at": 0}]}},
            "props": [{"type": "comic_word_3d", "at": [-2.6, 0, -1.8], "text": "CRASH!", "bg": "#e63946", "color": "#ffffff", "bevel": "#141416"}],
            "camera": {"on": "star", "shot": "close", "move": "boom-dutch-impact"},
            "fx": [{"stamp": {"text": "EXPOSED", "color": "#e63946"}, "at": 0.15}],
        },
    },
    "good_verdict": {
        "use_for": ["verdict", "revelation"],
        "layout": "mint_badge_reveal",
        "shot": {
            "set": "sticker_mat", "mood": "editorial",
            "cast": {"star": {"preset": "sticker_star", "spot": "center", "face": "cool", "do": [{"do": "cheer", "at": 0}]}},
            "props": [{"type": "comic_word_3d", "at": [2.6, 0, -1.5], "text": "GOOD!", "bg": "#06d6a0", "bevel": "#141416"}],
            "camera": {"on": "star", "shot": "medium", "move": "boom-whip-reveal"},
            "fx": [{"sparkle": "star", "at": 0.1}],
        },
    },
    "sticker_outro": {
        "use_for": ["outro"],
        "layout": "mat_pullback",
        "shot": {
            "set": "sticker_mat", "mood": "editorial",
            "cast": {"star": {"preset": "sticker_star", "spot": "front", "face": "wink", "do": [{"do": "wave", "at": 0}]}},
            "camera": {"on": "star", "shot": "wide", "move": "boom-rocket-pullback"},
            "fx": [{"sparkle": "star", "at": 0.1}],
        },
    },
}

BEAT_S = 0.95
MIX = {"scene": 0.40, "asset": 0.42, "reuse": 0.08, "text": 0.10}
MENU = {
    "scene": ["teal craft cutting mat 3D studio", "pastel pop-art pedestal deck", "tactile white paper backdrop"],
    "asset": ["vinyl die-cut 3D characters", "3D extruded comic words (BOOM/GOOD/CRASH)", "satirical 3D props", "speed lines"],
}
ACCENTS = ["pure-white vinyl contours", "crimson/sunflower 3D comic badges", "mint green pop awards"]
DESIGN = __doc__
