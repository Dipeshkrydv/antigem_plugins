# -*- coding: utf-8 -*-
"""3D Tactical & Challenge Shorts — high-stakes 3D countdowns, scenarios & tension tests.

IDENTITY
  Adrenaline-paced 3D storytelling for survival scenarios, "What if..." challenges, timed trials,
  and dramatic transformations. Drives urgency through rapid mood switches (`day` -> `sunset` ->
  `night`), crash push-ins, warning stamps, alarm flicker cues, and dynamic crowd reactions.

VISUAL GRAMMAR
  * Alternating calm daylight setup with sudden dusk/night red-alert beats
  * Bold countdown numbers and warning overlays (`banner`, `sign`, `stamp`)
  * Fast 0.7-1.1s rhythmic cuts synchronized to impact, riser, and thud SFX

AVOID
  slow rambling holds, repetitive flicker without story payoff, or cluttered tiny props.
"""

NAME = "survival_3d"
LABEL = "3D Tactical & Challenge Shorts"
ALIASES = ["survival", "tactical", "challenge_3d", "action_3d"]

PALETTE = {
    "canvas":  {"hex": "#1C1E26", "use": "tactical slate shadows and dusk skies"},
    "ink":     {"hex": "#F4F4F6", "use": "crisp high-contrast UI & word strokes"},
    "muted":   {"hex": "#7D8590", "use": "secondary environment blocks"},
    "accent1": {"hex": "#FF4500", "use": "emergency warning flash and hazard stamps"},
    "accent2": {"hex": "#FFD60A", "use": "high-visibility countdown numbers and keywords"},
    "accent3": {"hex": "#00B4D8", "use": "tactical cool key light and radar glow"},
    "rule":    "dark slate & amber tension contrasted against sudden hazard-orange alerts",
}

TYPE = {
    "title": "display",
    "label": "mono",
    "number": "display",
    "caption": "caption",
    "max_words": {"title": 4, "label": 3, "keyword": 2, "banner": 3},
    "boxes": ["banner", "stamp", "sign", "icon"],
}

MOTION = {
    "entrances": ["crash", "pop", "flash", "slam"],
    "camera": ["boom-slam-in", "boom-dutch-impact", "boom-spiral-dive", "boom-whip-reveal", "boom-rocket-pullback"],
    "transitions": ["whip", "zoomthrough", "flash", "cut"],
    "never": ["boring static centered wide for 4s", "gentle fade-out during climax"],
}

STYLE = {
    "look": {
        "rig": "sculpted",
        "mood": "sunset",
        "caption_mode": "word",
        "caption_color": "#FFFFFF",
        "highlight_color": "#FF4500",
        "grade": "eq=contrast=1.10:saturation=1.12",
        "vignette": True,
        "letterbox": 0.0,
        "transition": "whip",
        "camera": "boom-dutch-impact",
    },
    "prompt": {
        "lock": "chunky 3D tactical challenge world, moody dramatic sky lighting, crisp hazard signage, kinetic energy",
        "clarity": "single decisive action pose under dramatic directional rim light with unobstructed countdown zone",
        "medium": "real-time WebGL 3D procedural action short with strong contrast",
        "lighting": "golden-hour sunset into sharp cold night lighting with red alert pools",
        "palette": "charcoal slate, blazing orange-red warnings, stark white-yellow impact highlights",
        "camera": {"shot": "full", "angle": "low", "lens": "50deg", "movement": "fast-push"},
        "mood": "urgent, tense, high-stakes, cinematic",
        "quality": "bold contrast, clear silhouette against rim light, sharp motion rhythm",
        "negative": "no chaotic screen vomit, no unreadable tiny text, no watermark",
        "asset_medium": "3D blocky survival character, hazard props, and warning overlays",
    },
}

RECIPES = {
    "challenge_hook": {
        "use_for": ["hook"],
        "layout": "tactical_wide",
        "shot": {
            "set": "street", "mood": "sunset",
            "cast": {"hero": {"preset": "worker", "spot": "front", "face": "nervous", "do": [{"do": "run", "at": 0}]}},
            "camera": {"on": "hero", "shot": "wide", "angle": "low", "move": "ref-flyover"},
            "fx": [{"title": {"text": "60 SECONDS", "style": "banner"}, "at": 0.08}],
        },
    },
    "countdown_stat": {
        "use_for": ["number"],
        "layout": "alert_card_3d",
        "shot": {
            "set": "city", "mood": "night",
            "cast": {"hero": {"preset": "cop", "spot": "center", "face": "shock", "do": [{"do": "point", "at": 0}]}},
            "camera": {"on": "hero", "shot": "medium", "move": "fast-push"},
            "fx": [{"sign": {"text": "LEVEL 5", "color": "#FF4500"}, "at": 0.1}],
        },
    },
    "threat_vs_safe": {
        "use_for": ["compare"],
        "layout": "duo_tactical",
        "shot": {
            "set": "farm", "mood": "sunset",
            "cast": {
                "a": {"preset": "worker", "spot": "left", "face": "strain", "do": [{"do": "lie", "at": 0.4}]},
                "b": {"preset": "boy", "spot": "right", "face": "grin", "do": [{"do": "jump", "at": 0.2}]},
            },
            "camera": {"on": ["a", "b"], "shot": "full", "move": "ref-truck"},
            "fx": [{"icon": "exclaim", "on": "a", "at": 0.15}],
        },
    },
    "alert_climax": {
        "use_for": ["climax", "fact"],
        "layout": "night_crisis_3d",
        "shot": {
            "set": "bedroom", "mood": "night",
            "cast": {"hero": {"preset": "kid", "spot": "center", "face": "shock", "do": [{"do": "tremble", "at": 0.2}]}},
            "camera": {"on": "hero", "shot": "close", "move": "ref-push-ramp"},
            "fx": [{"stamp": {"text": "FAILED", "color": "#FF4500"}, "at": 0.35}, {"shake": 0.12, "at": 0.35}],
        },
    },
    "escape_outro": {
        "use_for": ["outro"],
        "layout": "dawn_relief",
        "shot": {
            "set": "plaza", "mood": "day",
            "cast": {"hero": {"preset": "kid", "spot": "front", "face": "happy", "do": [{"do": "cheer", "at": 0}]}},
            "camera": {"on": "hero", "shot": "full", "move": "drone-rise"},
            "fx": [{"bulb": "hero", "at": 0.1}],
        },
    },
    "tactical_verdict": {
        "use_for": ["verdict", "revelation"],
        "layout": "studio_callout",
        "shot": {
            "set": "studio", "mood": "night",
            "cast": {"hero": {"preset": "cop", "spot": "center", "face": "smirk", "do": [{"do": "point", "at": 0}]}},
            "camera": {"on": "hero", "shot": "medium", "move": "ref-push"},
            "fx": [{"sign": {"text": "SURVIVED", "color": "#00B4D8"}, "at": 0.1}],
        },
    },
}

BEAT_S = 0.95
MIX = {"scene": 0.55, "asset": 0.25, "reuse": 0.10, "text": 0.10}
MENU = {
    "scene": ["night city alley", "locked bedroom", "stormy farm edge", "tactical plaza", "dim office corridor"],
    "asset": ["cop/worker/boy/kid cast", "alarm/sign/phone props", "crash zoom + impact stamps (<=2/video)"],
}
ACCENTS = ["hazard orange alert", "amber countdown gold", "ice radar cyan"]
DESIGN = __doc__
