# -*- coding: utf-8 -*-
"""3D Documentary, Maps & Engineering — matte-clay topographic world dioramas, glowing trajectory arcs & clean 3D data.

IDENTITY (Zero Empty Space · Broadcast 3D Documentary Aesthetic)
  Built for viral 3D investigative documentaries, geopolitics, engineering breakdowns, economics, and
  historical explainers. Uses matte-clay architectural miniatures, terraced 3D topographic continents
  surrounded by cerulean ocean (`fern_diorama`), glowing 3D parabolic trade/flight/missile trajectories
  with moving light pulses, holographic spinning `globe_3d`, clean extruded 3D bar charts, and minimalist
  smooth matte-clay sculpted human figures (`fern_figure`) — zero Roblox blocks, zero empty backgrounds.

VISUAL GRAMMAR
  * Sets: `fern_diorama` (360° topographic world map + clay city skyline + glowing trajectory arcs), `vox_diorama`
  * Cast: `fern_figure` (minimalist matte-clay sculpted figure), `narrator_3d`
  * Props: `globe_3d` (spinning Earth + pins + orbital rings), `bar_chart_3d`, `giant_numeral`, `glass_card_3d`
  * Boom Cameras: `boom-crane-swoop`, `boom-parallax-sweep`, `boom-orbit-360`, `boom-low-hero`, `boom-rocket-pullback`

AVOID
  blocky game characters, cheap flat slides, empty dark void backgrounds, chaotic screen jitter.
"""

NAME = "documentary_3d"
LABEL = "3D Documentary, Maps & Engineering"
ALIASES = ["documentary", "doc_3d", "fern_3d", "hoog_3d", "neo_3d", "maps_3d", "engineering_3d", "geopolitics_3d", "box_3d", "kinetic_3d"]

PALETTE = {
    "canvas":  {"hex": "#1B4965", "use": "cerulean documentary ocean and atmospheric daylight horizon"},
    "ink":     {"hex": "#1E293B", "use": "deep slate architectural contrast and bold typographic anchors"},
    "muted":   {"hex": "#DFD3BC", "use": "warm matte sandstone-clay topographic terrain and miniature buildings"},
    "accent1": {"hex": "#D96B38", "use": "terracotta documentary hero accent and focal landmark"},
    "accent2": {"hex": "#FACC15", "use": "glowing 3D flight/data trajectory arc gold"},
    "accent3": {"hex": "#38BDF8", "use": "clean holographic telemetry and global network routes"},
    "rule":    "tactile matte clay terrain with glowing trajectory arcs and soft atmospheric perspective, zero empty space",
}

TYPE = {
    "title": "editorial",
    "label": "editorial",
    "number": "display",
    "caption": "caption",
    "max_words": {"title": 5, "label": 3, "keyword": 3},
    "boxes": ["highlighter", "statCounter", "title", "ruleCard", "alertTicker"],
}

MOTION = {
    "entrances": ["map_swoop", "arc_trace", "data_rise"],
    "camera": ["boom-crane-swoop", "boom-parallax-sweep", "boom-orbit-360", "boom-low-hero", "boom-slam-in", "boom-rocket-pullback"],
    "transitions": ["zoomthrough", "slide-left", "fade"],
    "never": ["blocky avatars", "empty black voids", "chaotic screen jitter"],
}

STYLE = {
    "look": {
        "rig": "sculpted",
        "mood": "day",
        "caption_mode": "word",
        "caption_color": "#FFFFFF",
        "highlight_color": "#FACC15",
        "grade": "eq=contrast=1.06:saturation=1.06",
        "vignette": 0.18,
        "letterbox": 0.025,
        "transition": "zoomthrough",
        "camera": "boom-crane-swoop",
    },
    "prompt": {
        "lock": "high-end 3D documentary topographic world-map diorama rendered in smooth matte architectural clay and warm sandstone contours over deep cerulean ocean, miniature skyline clusters, glowing golden parabolic trajectory arcs with moving light pulses, minimalist sculpted matte-clay human figures, soft atmospheric daylight",
        "clarity": "crystal-clear macro miniature composition with clean separation between matte terrain and glowing route data",
        "medium": "modern stylized architectural 3D clay-PBR documentary render with soft global illumination",
        "lighting": "clean soft daylight key light, gentle ambient occlusion in terrain crevices, glowing emissive map beacons",
        "palette": "matte sandstone clay #DFD3BC, cerulean ocean #1B4965, terracotta hero #D96B38, trajectory gold #FACC15",
        "camera": {"shot": "full", "angle": "high", "lens": "35mm", "movement": "boom-crane-swoop"},
        "mood": "authoritative, cinematic, investigative, sleek, museum-grade",
        "quality": "buttery-smooth orbital crane cameras, crisp clay textures, packed 360-degree diorama horizon",
        "negative": "no blocky cartoon toys, no empty blank voids, no messy grunge text, no watermark",
        "asset_medium": "smooth matte-clay sculpted documentary figure, 3D holographic Earth globe, extruded 3D bar charts, topographic 360-degree world map",
    },
}

RECIPES = {
    "doc_hook": {
        "use_for": ["hook"],
        "layout": "map_crane_establish",
        "shot": {
            "set": "fern_diorama", "mood": "day",
            "cast": {"fig": {"preset": "fern_figure", "spot": "front"}},
            "props": [{"type": "globe_3d", "at": [2.4, 0.2, 1.2]}],
            "camera": {"on": "fig", "shot": "full", "angle": "high", "move": "boom-crane-swoop"},
            "fx": [{"highlighter": {"text": "GLOBAL SCALE 3D", "bg": "#facc15", "color": "#1e293b"}, "at": 0.06}],
        },
    },
    "doc_stat": {
        "use_for": ["number", "fact", "chart"],
        "layout": "topographic_bar_chart",
        "shot": {
            "set": "fern_diorama", "mood": "day",
            "cast": {"fig": {"preset": "fern_figure", "spot": "left"}},
            "props": [{"type": "bar_chart_3d", "at": [2.3, 0, 1.2], "values": [0.25, 0.55, 0.85, 1.0], "labels": ["2020", "2022", "2024", "NOW"], "color": "#1b4965", "highlight": "#d96b38"}],
            "camera": {"on": "fig", "shot": "full", "move": "boom-parallax-sweep"},
            "fx": [],
        },
    },
    "doc_compare": {
        "use_for": ["compare"],
        "layout": "clay_duo_globe",
        "shot": {
            "set": "fern_diorama", "mood": "day",
            "cast": {
                "a": {"preset": "fern_figure", "spot": "left"},
                "b": {"preset": "narrator_3d", "spot": "right"},
            },
            "props": [{"type": "globe_3d", "at": [0, 0.4, -2.0]}],
            "camera": {"on": ["a", "b"], "shot": "full", "move": "boom-orbit-360"},
            "fx": [],
        },
    },
    "doc_revelation": {
        "use_for": ["revelation", "climax"],
        "layout": "map_low_hero",
        "shot": {
            "set": "fern_diorama", "mood": "day",
            "cast": {"fig": {"preset": "fern_figure", "spot": "center"}},
            "props": [{"type": "giant_numeral", "at": [0, 0, -3.0], "text": "$4.2T", "color": "#facc15", "bg": "#1e293b"}],
            "camera": {"on": "fig", "shot": "medium", "angle": "low", "move": "boom-low-hero"},
            "fx": [],
        },
    },
    "doc_quote": {
        "use_for": ["quote", "place"],
        "layout": "map_evidence_brief",
        "shot": {
            "set": "fern_diorama", "mood": "day",
            "cast": {"fig": {"preset": "narrator_3d", "spot": "center", "face": "smile"}},
            "props": [{"type": "glass_card_3d", "at": [2.4, 0, 1.0], "stat": "240 KM", "label": "CORRIDOR", "color": "#d96b38"}],
            "camera": {"on": "fig", "shot": "full", "move": "boom-slam-in"},
            "fx": [],
        },
    },
    "doc_outro": {
        "use_for": ["outro"],
        "layout": "world_rocket_pullback",
        "shot": {
            "set": "fern_diorama", "mood": "day",
            "cast": {"fig": {"preset": "fern_figure", "spot": "center"}},
            "props": [{"type": "globe_3d", "at": [0, 0.3, -2.5]}],
            "camera": {"on": "fig", "shot": "full", "move": "boom-rocket-pullback"},
            "fx": [],
        },
    },
}

BEAT_S = 1.2
MIX = {"scene": 0.55, "asset": 0.30, "reuse": 0.08, "text": 0.07}
MENU = {
    "scene": ["360-degree terraced matte-clay topographic world-map diorama with glowing arcs & miniature skyline"],
    "asset": ["minimalist matte-clay sculpted figure", "spinning 3D Earth hologram with beacons", "3D extruded bar chart", "floating telemetry glass card"],
}
ACCENTS = ["glowing golden parabolic trajectory arcs", "terracotta clay focal landmarks", "pulsing crimson map pins"]
DESIGN = __doc__
