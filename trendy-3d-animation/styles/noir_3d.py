# -*- coding: utf-8 -*-
"""3D Suspense Noir & Crime — investigative 3D shadows, case files & ominous twists.

IDENTITY
  A dark, tense investigative 3D thriller look. Stages events inside nocturnal 3D offices,
  rainy alleys (`street`, `city`), courtrooms (`court`), and locked bedrooms (`bedroom`) using
  slow creeping pushes, low angles, sharp light reveals, and forensic `CLASSIFIED`/`PRESSURE`
  stamps (capped at max 2 per video).

VISUAL GRAMMAR
  * Night lighting (`mood: night`) dominates 75%+ of shots; brief flash/bulb cues reveal clues
  * Measured creeping camera pressure (`ref-creep`, `ref-push-slow`, `creep-up`)
  * Minimalist crimson/amber keyword captions on dark shadow bands

AVOID
  bright playground comedy, exaggerated rubber legs, arcade chimes, or excessive neon candy.
"""

NAME = "noir_3d"
LABEL = "3D Suspense Noir & Crime"
ALIASES = ["noir", "crime_3d", "suspense_3d", "thriller_3d"]

PALETTE = {
    "canvas":  {"hex": "#0D0F14", "use": "deep nocturnal slate shadows"},
    "ink":     {"hex": "#ECE8DE", "use": "warm archival parchment typography"},
    "muted":   {"hex": "#7D8590", "use": "dim alley concrete and desk silhouettes"},
    "accent1": {"hex": "#C1121F", "use": "crimson stamps, redacted warnings, alert keys"},
    "accent2": {"hex": "#F2A541", "use": "practical desk-lamp amber and suspect spotlight"},
    "accent3": {"hex": "#5B8FB9", "use": "cold moonlight rim and CCTV timestamps"},
    "rule":    "90% dark chiaroscuro & desaturated slate with sharp crimson/amber focal accents",
}

TYPE = {
    "title": "cinema",
    "label": "mono",
    "number": "display",
    "caption": "caption",
    "max_words": {"title": 5, "label": 4, "keyword": 2, "stamp": 2},
    "boxes": ["stamp", "sign", "say", "title"],
}

MOTION = {
    "entrances": ["fade", "slide", "creep", "flash"],
    "camera": ["boom-dolly-vertigo", "boom-low-hero", "boom-whip-reveal", "boom-dutch-impact", "boom-orbit-360", "boom-rocket-pullback"],
    "transitions": ["zoomthrough", "fade", "flash", "cut"],
    "never": ["bouncy cartoon stretch", "bright confetti bursts", "upbeat clapping loops"],
}

STYLE = {
    "look": {
        "rig": "sculpted",
        "mood": "noir",
        "caption_mode": "word",
        "caption_color": "#ECE8DE",
        "highlight_color": "#D7263D",
        "grade": "eq=contrast=1.16:saturation=0.76:gamma=0.95",
        "vignette": 0.54,
        "letterbox": 0.055,
        "transition": "zoomthrough",
        "camera": "boom-dolly-vertigo",
    },
    "prompt": {
        "lock": "moody noir 3D crime documentary lighting, nocturnal shadows, warm practical amber rim against cold moonlit alley",
        "clarity": "strong dark silhouette, unobstructed line of sight to suspect or evidence prop, negative space for case title",
        "medium": "low-key WebGL Three.js 3D investigative film aesthetic",
        "lighting": "hard practical key pool in surrounding darkness with subtle mist",
        "palette": "charcoal ink black, pale parchment highlight, blood crimson accent, amber rim",
        "camera": {"shot": "medium", "angle": "low", "lens": "50deg", "movement": "ref-creep"},
        "mood": "tense, forensic, mysterious, deliberate",
        "quality": "deep contrast, crisp shadows, clean uncluttered framing",
        "negative": "no neon carnival colours, no slapstick poses, no giant text blocks, no watermark",
        "asset_medium": "nocturnal 3D office/court/alley sets and shadowed suspect figures",
    },
}

RECIPES = {
    "case_opener": {
        "use_for": ["hook"],
        "layout": "noir_wide",
        "shot": {
            "set": "noir_loft", "mood": "noir",
            "cast": {"detective": {"preset": "detective", "spot": "front", "face": "sus", "do": [{"do": "think", "at": 0}]}},
            "props": [{"type": "evidence_board_3d", "at": [0, 0, -4.5]}],
            "camera": {"on": "detective", "shot": "wide", "angle": "low", "move": "boom-dolly-vertigo"},
            "fx": [{"cctv": {"cam": "CAM 04 // CASE #409"}, "at": 0}, {"redact": {"text": "PRIME SUSPECT", "revealAt": 0.5}, "at": 0.1}],
        },
    },
    "forensic_stat": {
        "use_for": ["number"],
        "layout": "evidence_sign",
        "shot": {
            "set": "office", "mood": "night",
            "cast": {"detective": {"preset": "cop", "spot": "desk", "face": "nervous", "do": [{"do": "think", "at": 0}]}},
            "camera": {"on": "detective", "shot": "medium", "move": "ref-push-slow"},
            "fx": [{"sign": {"text": "03:14 AM", "color": "#C1121F"}, "at": 0.1}],
        },
    },
    "alibi_compare": {
        "use_for": ["compare"],
        "layout": "court_split",
        "shot": {
            "set": "court", "mood": "night",
            "cast": {
                "a": {"preset": "boss", "spot": "left", "face": "smirk"},
                "b": {"preset": "cop", "spot": "right", "face": "angry", "do": [{"do": "point", "at": 0}]},
            },
            "camera": {"on": ["a", "b"], "shot": "full", "move": "ref-push-slow"},
            "fx": [{"icon": "question", "on": "a", "at": 0.2}],
        },
    },
    "classified_stamp": {
        "use_for": ["revelation", "fact"],
        "layout": "classified_reveal",
        "shot": {
            "set": "office", "mood": "night",
            "cast": {"detective": {"preset": "cop", "spot": "center", "face": "shock", "do": [{"do": "slam", "at": 0.3}]}},
            "camera": {"on": "detective", "shot": "close", "move": "ref-insert"},
            "fx": [{"stamp": {"text": "CLASSIFIED", "color": "#C1121F"}, "at": 0.35}],
        },
    },
    "evidence_room": {
        "use_for": ["object", "place"],
        "layout": "locked_bedroom",
        "shot": {
            "set": "bedroom", "mood": "night",
            "cast": {"witness": {"preset": "mom", "spot": "center", "face": "scared", "do": [{"do": "tremble", "at": 0}]}},
            "camera": {"on": "witness", "shot": "full", "move": "ref-elevate"},
            "fx": [{"flash": True, "at": 0.25}],
        },
    },
    "unsolved_outro": {
        "use_for": ["outro"],
        "layout": "noir_wide",
        "shot": {
            "set": "street", "mood": "night",
            "cast": {"suspect": {"preset": "mayor", "spot": "front", "face": "smirk", "do": [{"do": "walk", "at": 0}]}},
            "camera": {"on": "suspect", "shot": "wide", "move": "pullback-reveal"},
            "fx": [{"say": {"on": "suspect", "text": "...OR WAS IT?"}, "at": 0.2}],
        },
    },
}

BEAT_S = 1.25
MIX = {"scene": 0.65, "asset": 0.20, "reuse": 0.10, "text": 0.05}
MENU = {
    "scene": ["nocturnal office desk", "rainy street corner", "shadowed courtroom", "locked bedroom", "tall dark city"],
    "asset": ["cop/mayor/boss suspects", "camera flashes", "max 2 classified/evidence stamps per video", "sub-drop & night-hit cues"],
}
ACCENTS = ["crimson red evidence highlights", "amber desk-lamp glow", "cold steel moonlight"]
DESIGN = __doc__
