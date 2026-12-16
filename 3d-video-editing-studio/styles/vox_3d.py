# -*- coding: utf-8 -*-
"""Vox 3D Pop-Up Paper Diorama — editorial paper-collage explainer converted into true 3D spatial dioramas.

IDENTITY (Converted from 2D Vox Documentary -> Full 3D Pop-Up Paper Diorama)
  A premium editorial magazine spread that physically rises off the table in 3D space! Crisp halftone
  and paper-standee cutouts stand vertically on a tactile cream graph-paper 3D diorama floor (`vox_diorama`),
  casting real soft directional 3D shadows. Giant extruded 3D numerals (`1925`, `$3,750`) and huge matte
  3D spot-color orbs (burnt orange `#EC6624`, mustard `#F7C424`, navy `#1D4ED8`) sit behind the subject
  as sweeping boom cranes glide through Z-depth layers.

VISUAL GRAMMAR
  * Stage: `vox_diorama` with cream graph-paper floor, layered paper skyline cutouts & bright `editorial` mood
  * Props: `giant_numeral`, `color_orb`, `bar_chart_3d`, paper-standee `paper_anchor` character
  * Overlays: `highlighter` strip headlines, clean editorial stats, zero neon clutter
  * Boom Cameras: `boom-parallax-sweep`, `boom-crane-swoop`, `boom-orbit-360`, `boom-rocket-pullback`

AVOID
  dark sci-fi neon, multiple clashing spot colors at once, glossy plastic surfaces, muddy grading.
"""

NAME = "vox_3d"
LABEL = "Vox 3D Pop-Up Paper Diorama"
ALIASES = ["vox", "vox_documentary", "popup_3d", "paper_3d", "diorama_3d"]

PALETTE = {
    "canvas":  {"hex": "#F4F0E6", "use": "tactile cream crumpled paper and graph-paper 3D stage"},
    "ink":     {"hex": "#181614", "use": "editorial typography, paper cutouts, crisp borders"},
    "muted":   {"hex": "#706A62", "use": "secondary source tags and halftone shadows"},
    "accent1": {"hex": "#EC6624", "use": "burnt-orange spot orb and hero highlight"},
    "accent2": {"hex": "#F7C424", "use": "mustard highlighter strips and giant 3D numerals"},
    "accent3": {"hex": "#1D4ED8", "use": "editorial cobalt for charts and comparisons"},
    "rule":    "warm tactile cream paper + ink black + ONE bold spot color per 3D diorama beat",
}

TYPE = {
    "title": "editorial",
    "label": "editorial",
    "number": "display",
    "caption": "caption",
    "max_words": {"title": 6, "label": 4, "keyword": 3},
    "boxes": ["highlighter", "sign", "statCounter"],
}

MOTION = {
    "entrances": ["pop_up_fold", "parallax_glide", "bar_grow"],
    "camera": ["boom-parallax-sweep", "boom-crane-swoop", "boom-low-hero", "boom-orbit-360", "boom-rocket-pullback"],
    "transitions": ["slide-left", "zoomthrough", "cut"],
    "never": ["neon glow", "cyberpunk glitches", "cluttered overlapping text blocks"],
}

STYLE = {
    "look": {
        "rig": "sticker",
        "mood": "editorial",
        "caption_mode": "word",
        "caption_color": "#181614",
        "highlight_color": "#EC6624",
        "grade": "eq=contrast=1.06:saturation=1.04",
        "vignette": 0.18,
        "letterbox": 0.0,
        "transition": "slide-left",
        "camera": "boom-parallax-sweep",
    },
    "prompt": {
        "lock": "tactile 3D pop-up paper collage diorama on a cream graph-paper tabletop stage, layered vertical monochrome halftone paper cutouts casting soft real 3D studio shadows, giant extruded 3D spot-color numeral and matte burnt-orange orb in deep Z-parallax",
        "clarity": "clean editorial museum-model staging with unmistakable foreground/midground/background depth separation",
        "medium": "3D physical pop-up paper craft diorama rendered in Three.js PBR with soft studio lighting",
        "lighting": "bright overhead softbox studio daylight creating crisp natural drop shadows on paper floor",
        "palette": "warm cream paper #F4F0E6, archival ink black #181614, burnt orange #EC6624, mustard yellow #F7C424",
        "camera": {"shot": "full", "angle": "eye", "lens": "40mm", "movement": "boom-parallax-sweep"},
        "mood": "intelligent, journalistic, tactile, crisp, data-literate",
        "quality": "real paper-grain texture, clean cutout rims, smooth editorial 3D boom parallax",
        "negative": "no neon cyberpunk, no dark gritty grunge, no plastic CGI glare, no watermark",
        "asset_medium": "3D pop-up paper buildings, giant extruded 3D numerals, 3D rising bar charts, matte 3D color orbs",
    },
}

RECIPES = {
    "numeral_diorama": {
        "use_for": ["hook", "number"],
        "layout": "giant_numeral_diorama",
        "shot": {
            "set": "vox_diorama", "mood": "editorial",
            "cast": {"host": {"preset": "paper_anchor", "spot": "front", "face": "smile", "do": [{"do": "point", "at": 0}]}},
            "props": [
                {"type": "giant_numeral", "at": [0, 0, -4.5], "text": "1925", "color": "#f7c424", "bg": "#181614"},
                {"type": "color_orb", "at": [-6.5, 0, -6.5], "color": "#ec6624", "radius": 2.8},
            ],
            "camera": {"on": "host", "shot": "wide", "move": "boom-parallax-sweep"},
            "fx": [{"highlighter": {"text": "HOW IT ALL STARTED", "sub": "3D EDITORIAL ARCHIVE"}, "at": 0.1}],
        },
    },
    "chart_tower": {
        "use_for": ["chart", "fact"],
        "layout": "3d_bar_stage",
        "shot": {
            "set": "vox_diorama", "mood": "editorial",
            "cast": {"host": {"preset": "paper_anchor", "spot": "left", "face": "sus", "do": [{"do": "think", "at": 0}]}},
            "props": [{"type": "bar_chart_3d", "at": [2.2, 0, -1.5], "values": [0.25, 0.48, 0.72, 1.0], "labels": ["90s", "00s", "10s", "NOW"], "color": "#1d4ed8", "highlight": "#ec6624"}],
            "camera": {"on": "host", "shot": "full", "move": "boom-crane-swoop"},
            "fx": [],
        },
    },
    "editorial_compare": {
        "use_for": ["compare"],
        "layout": "paper_duo_split",
        "shot": {
            "set": "vox_diorama", "mood": "editorial",
            "cast": {
                "a": {"preset": "paper_anchor", "spot": "left", "face": "strain"},
                "b": {"preset": "boss", "rig": "sticker", "spot": "right", "face": "smirk"},
            },
            "camera": {"on": ["a", "b"], "shot": "full", "move": "boom-pendulum"},
            "fx": [{"vsSplit": {"left": "BEFORE", "right": "AFTER"}, "at": 0.1}],
        },
    },
    "revelation_orb": {
        "use_for": ["revelation", "climax"],
        "layout": "orb_boom_reveal",
        "shot": {
            "set": "vox_diorama", "mood": "editorial",
            "cast": {"host": {"preset": "paper_anchor", "spot": "center", "face": "shock", "do": [{"do": "cheer", "at": 0}]}},
            "props": [{"type": "color_orb", "at": [0, 0, -5.0], "color": "#f7c424", "radius": 4.2}],
            "camera": {"on": "host", "shot": "medium", "move": "boom-slam-in"},
            "fx": [{"highlighter": {"text": "THE HIDDEN MECHANISM"}, "at": 0.1}],
        },
    },
    "quote_strip": {
        "use_for": ["quote"],
        "layout": "strip_hero_3d",
        "shot": {
            "set": "vox_diorama", "mood": "editorial",
            "cast": {"host": {"preset": "paper_anchor", "spot": "center", "face": "smile", "do": [{"do": "talk", "at": 0}]}},
            "camera": {"on": "host", "shot": "medium", "move": "boom-orbit-360"},
            "fx": [{"say": "FOLLOW THE DATA", "on": "host", "at": 0.15}],
        },
    },
    "diorama_outro": {
        "use_for": ["outro"],
        "layout": "pullback_tabletop",
        "shot": {
            "set": "vox_diorama", "mood": "editorial",
            "cast": {"host": {"preset": "paper_anchor", "spot": "front", "face": "grin", "do": [{"do": "wave", "at": 0}]}},
            "camera": {"on": "host", "shot": "wide", "move": "boom-rocket-pullback"},
            "fx": [{"sparkle": "host", "at": 0.15}],
        },
    },
}

BEAT_S = 1.25
MIX = {"scene": 0.45, "asset": 0.35, "reuse": 0.10, "text": 0.10}
MENU = {
    "scene": ["3D graph-paper pop-up diorama", "layered halftone paper skyline", "bright studio tabletop"],
    "asset": ["giant extruded 3D numerals", "3D matte color orbs", "animated 3D bar charts", "paper-standee anchor"],
}
ACCENTS = ["burnt-orange editorial orb", "mustard highlighter strips", "cobalt data bars"]
DESIGN = __doc__
