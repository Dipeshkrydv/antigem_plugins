# -*- coding: utf-8 -*-
"""3D Puppet, Felt & Clay Studio — tactile handmade felt/clay 3D puppets inside miniature theater dioramas.

IDENTITY (The Requested 3D Puppet / Felt / Clay / Poppit Studio Style)
  Charming, ultra-tactile 3D plush-felt and claymation-inspired characters (`rig: puppet` — matte fuzzy
  fabric textures, expressive eyes, bulbous warm clay noses, stitched collars, mitten hands) performing
  on a miniature handmade wooden puppet stage (`puppet_stage`) framed by crimson velvet curtains, warm
  marquee footlight bulbs, and rolling felt hills. Combines cozy handcrafted warmth with explosive boom
  camera reveals and hilarious expressive reactions.

VISUAL GRAMMAR
  * Stage: `puppet_stage` (wooden plank floor, velvet crimson curtains, marquee footlights, felt hills)
  * Rig: `puppet` (`puppet_hero`, `puppet_host`, `puppet_professor`) with matte stitched felt PBR shading
  * Lighting: warm golden theatrical tungsten spotlight + soft bounce fill
  * Boom Cameras: `boom-crane-swoop`, `boom-slam-in`, `boom-pendulum`, `boom-snap-zoom`, `boom-rocket-pullback`

AVOID
  cold metallic chrome surfaces, grim horror gore, stiff motionless cameras, flat vector clipart.
"""

NAME = "puppet_3d"
LABEL = "3D Puppet, Felt & Clay Studio"
ALIASES = ["puppet", "poppit", "clay_3d", "felt_3d", "muppet_3d", "stopmotion_3d"]

PALETTE = {
    "canvas":  {"hex": "#6EC6FF", "use": "painted cardboard theater sky backdrop"},
    "ink":     {"hex": "#264653", "use": "deep slate shadows and stitched outlines"},
    "muted":   {"hex": "#D8CBB8", "use": "warm felt weave and natural wood stage"},
    "accent1": {"hex": "#B5172C", "use": "velvet crimson theater curtains and bold props"},
    "accent2": {"hex": "#FFB703", "use": "warm marquee tungsten gold and highlight badges"},
    "accent3": {"hex": "#52B788", "use": "handcrafted sage-mint felt hills and puppet accents"},
    "rule":    "matte plush felt & clay textures lit by warm theatrical footlights with rich crimson-and-gold contrast",
}

TYPE = {
    "title": "display",
    "label": "hand",
    "number": "display",
    "caption": "caption",
    "max_words": {"title": 5, "label": 3, "keyword": 3},
    "boxes": ["say", "title", "sign", "mindHook"],
}

MOTION = {
    "entrances": ["puppet_bounce", "curtain_swoop", "spring_hop"],
    "camera": ["boom-crane-swoop", "boom-slam-in", "boom-pendulum", "boom-snap-zoom", "boom-orbit-360", "boom-rocket-pullback"],
    "transitions": ["whip", "slide-up", "zoomthrough"],
    "never": ["glossy wet chrome", "harsh strobe glitch", "static boring framing"],
}

STYLE = {
    "look": {
        "rig": "puppet",
        "mood": "day",
        "caption_mode": "word",
        "caption_color": "#FFFDF7",
        "highlight_color": "#FFB703",
        "grade": "eq=contrast=1.05:saturation=1.14",
        "vignette": 0.24,
        "letterbox": 0.0,
        "transition": "whip",
        "camera": "boom-crane-swoop",
    },
    "prompt": {
        "lock": "tactile handcrafted 3D felt-and-clay puppet character with soft matte fabric grain, stitched collar, rounded nose, and expressive animated eyes performing inside a miniature wooden puppet theater stage with crimson velvet curtains, glowing tungsten marquee footlights, and layered felt hills",
        "clarity": "cozy handcrafted miniature diorama depth with crisp foreground puppet silhouette and soft shallow focus",
        "medium": "3D Three.js tactile felt/clay miniature stop-motion theater render",
        "lighting": "warm golden theatrical spotlight key light with glowing marquee footlight rim glow",
        "palette": "velvet crimson #B5172C, marquee gold #FFB703, felt sage #52B788, warm wood, sky blue #6EC6FF",
        "camera": {"shot": "full", "angle": "eye", "lens": "50mm", "movement": "boom-crane-swoop"},
        "mood": "charming, witty, tactile, theatrical, irresistibly watchable",
        "quality": "visible felt fuzz texture, miniature tilt-shift depth, joyful energetic boom camera moves",
        "negative": "no glossy plastic metal, no uncanny photoreal skin, no bleak monochrome, no watermark",
        "asset_medium": "3D felt/clay articulated puppets, miniature theater stage props, handmade painted backdrops",
    },
}

RECIPES = {
    "curtain_hook": {
        "use_for": ["hook"],
        "layout": "theater_swoop_open",
        "shot": {
            "set": "puppet_stage", "mood": "day",
            "cast": {"host": {"preset": "puppet_host", "spot": "front", "face": "grin", "do": [{"do": "jump", "at": 0}]}},
            "camera": {"on": "host", "shot": "wide", "move": "boom-crane-swoop"},
            "fx": [{"title": {"text": "SHOWTIME!", "style": "banner", "bg": "#ffb703", "color": "#181614"}, "at": 0.08, "dur": 1.1}],
        },
    },
    "puppet_stat": {
        "use_for": ["number", "fact"],
        "layout": "marquee_number_boom",
        "shot": {
            "set": "puppet_stage", "mood": "day",
            "cast": {"prof": {"preset": "puppet_professor", "spot": "left", "face": "surprised", "do": [{"do": "point", "at": 0}]}},
            "props": [{"type": "giant_numeral", "at": [2.2, 0, -1.8], "text": "92%", "color": "#ffb703", "bg": "#264653"}],
            "camera": {"on": "prof", "shot": "medium", "move": "boom-slam-in"},
            "fx": [],
        },
    },
    "puppet_banter": {
        "use_for": ["compare"],
        "layout": "stage_duo_pendulum",
        "shot": {
            "set": "puppet_stage", "mood": "day",
            "cast": {
                "a": {"preset": "puppet_hero", "spot": "left", "face": "angry", "do": [{"do": "shake", "at": 0}]},
                "b": {"preset": "puppet_host", "spot": "right", "face": "laugh", "do": [{"do": "clap", "at": 0.1}]},
            },
            "camera": {"on": ["a", "b"], "shot": "full", "move": "boom-pendulum"},
            "fx": [{"say": "NO WAY!", "on": "a", "at": 0.1}],
        },
    },
    "puppet_shock": {
        "use_for": ["revelation", "climax"],
        "layout": "snap_zoom_gasp",
        "shot": {
            "set": "puppet_stage", "mood": "sunset",
            "cast": {"hero": {"preset": "puppet_hero", "spot": "center", "face": "shock", "do": [{"do": "spin", "at": 0}]}},
            "camera": {"on": "hero", "shot": "close", "move": "boom-snap-zoom"},
            "fx": [{"bulb": "hero", "at": 0.1}, {"shockwave": True, "on": "hero", "at": 0.12}],
        },
    },
    "puppet_quote": {
        "use_for": ["quote"],
        "layout": "spotlight_monologue",
        "shot": {
            "set": "puppet_stage", "mood": "day",
            "cast": {"prof": {"preset": "puppet_professor", "spot": "center", "face": "smile", "do": [{"do": "talk", "at": 0}]}},
            "camera": {"on": "prof", "shot": "medium", "move": "boom-orbit-360"},
            "fx": [{"say": "LISTEN CLOSELY", "on": "prof", "at": 0.12}],
        },
    },
    "curtain_outro": {
        "use_for": ["outro"],
        "layout": "applause_pullback",
        "shot": {
            "set": "puppet_stage", "mood": "day",
            "cast": {"host": {"preset": "puppet_host", "spot": "front", "face": "happy", "do": [{"do": "bow", "at": 0}]}},
            "camera": {"on": "host", "shot": "wide", "move": "boom-rocket-pullback"},
            "fx": [{"sparkle": "host", "at": 0.1}],
        },
    },
}

BEAT_S = 1.05
MIX = {"scene": 0.45, "asset": 0.37, "reuse": 0.08, "text": 0.10}
MENU = {
    "scene": ["miniature wooden puppet theater", "velvet curtain proscenium", "rolling felt hills diorama"],
    "asset": ["tactile felt/clay puppet characters", "marquee footlight bulbs", "giant stage numerals", "speech bubbles"],
}
ACCENTS = ["velvet crimson curtains", "warm tungsten marquee gold", "sage felt texture"]
DESIGN = __doc__
