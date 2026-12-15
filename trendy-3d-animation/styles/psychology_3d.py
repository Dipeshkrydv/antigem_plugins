# -*- coding: utf-8 -*-
"""3D Psychology & Mind Explainer — glowing neural cortex dome, firing synapses, chess strategy & sculpted humans.

IDENTITY (Zero Empty Space · Deep Mind Visualization)
  Turns invisible psychological phenomena (dopamine loops, dark psychology, cognitive biases, habits,
  memory, focus, manipulation, anxiety) into vivid, packed 3D mental architecture inside `mind_chamber`:
  a luminous 360-degree neural dome filled with 36 pulsing neurons, axon light bridges, floating memory
  hologram screens, firing `synapse_3d` dopamine orbs, giant `brain_3d`, ticking `clock_3d`, and obsidian
  `chess_king_3d` strategy props — fronted by smooth sculpted `psych_human` characters.

VISUAL GRAMMAR
  * Sets: `mind_chamber` (360° neural cortex & memory dome), `movie_set_3d` (real-world social scene)
  * Cast: `psych_human` (sculpted thinker with glowing floating brain aura), `narrator_3d`
  * Props: `synapse_3d` (animated dopamine stream), `brain_3d`, `chess_king_3d`, `clock_3d`, `glass_card_3d`
  * Boom Cameras: `boom-dolly-vertigo`, `boom-orbit-360`, `boom-portal-push`, `boom-crane-swoop`, `boom-low-hero`

AVOID
  blank black screen space, blocky cartoon avatars, static PowerPoint bullets, repetitive jumps.
"""

NAME = "psychology_3d"
LABEL = "3D Psychology & Mind Explainer"
ALIASES = ["psychology", "psych_3d", "mind_3d", "brain_3d", "dark_psychology_3d", "neuroscience_3d", "habits_3d"]

PALETTE = {
    "canvas":  {"hex": "#1E1B4B", "use": "deep luminous indigo neural cortex dome wrapping 360 degrees"},
    "ink":     {"hex": "#F8FAFC", "use": "clean high-contrast white captions and thought labels"},
    "muted":   {"hex": "#818CF8", "use": "glowing axon pathways and memory frame borders"},
    "accent1": {"hex": "#38BDF8", "use": "electric neural signal cyan and cognitive clarity"},
    "accent2": {"hex": "#C084FC", "use": "subconscious violet plasma and dendritic glow"},
    "accent3": {"hex": "#FACC15", "use": "dopamine reward spark gold and strategic emphasis"},
    "rule":    "rich layered indigo-cyan-violet atmosphere with gold dopamine focal points, zero empty black space",
}

TYPE = {
    "title": "editorial",
    "label": "display",
    "number": "display",
    "caption": "caption",
    "max_words": {"title": 5, "label": 3, "keyword": 3},
    "boxes": ["mindHook", "title", "statCounter", "vsSplit", "ruleCard"],
}

MOTION = {
    "entrances": ["synapse_spark", "vertigo_push", "hologram_rise"],
    "camera": ["boom-dolly-vertigo", "boom-orbit-360", "boom-portal-push", "boom-crane-swoop", "boom-low-hero", "boom-rocket-pullback"],
    "transitions": ["zoomthrough", "spin", "whip"],
    "never": ["empty dark void", "blocky avatars", "flat static slides"],
}

STYLE = {
    "look": {
        "rig": "sculpted",
        "mood": "studio_dark",
        "caption_mode": "word",
        "caption_color": "#FFFFFF",
        "highlight_color": "#38BDF8",
        "grade": "eq=contrast=1.10:saturation=1.16",
        "vignette": 0.26,
        "letterbox": 0.0,
        "transition": "zoomthrough",
        "camera": "boom-dolly-vertigo",
    },
    "prompt": {
        "lock": "cinematic 3D neuroscience and psychology visualization inside an illuminated indigo neural cortex chamber filled with 36 glowing pulsing neurons, luminous cyan axon bridges, floating memory screens, animated golden dopamine sparks, and a smooth sculpted 3D human silhouette, zero empty space",
        "clarity": "crystal-clear focal silhouette framed by layered foreground synaptic depth and mid-air glowing memory frames",
        "medium": "sleek stylized 3D PBR volumetric sci-fi psychology render with bioluminescent shaders",
        "lighting": "electric cyan key light, violet subsurface rim light, warm golden dopamine point accents",
        "palette": "deep neural indigo #1E1B4B, electric cyan #38BDF8, violet synapse #C084FC, dopamine gold #FACC15",
        "camera": {"shot": "full", "angle": "low", "lens": "35mm", "movement": "boom-dolly-vertigo"},
        "mood": "hypnotic, intelligent, mind-bending, psychological, high-retention",
        "quality": "silky orbital motion, rich atmospheric glow, smooth sculpted anatomy, packed 360-degree depth",
        "negative": "no blank black voids, no blocky game characters, no flat clip-art, no watermark",
        "asset_medium": "smooth sculpted 3D thinker rig, firing 3D synapse/brain/chess-king/clock props, 360-degree glowing neural cortex dome",
    },
}

RECIPES = {
    "mind_hook": {
        "use_for": ["hook"],
        "layout": "cortex_vertigo_hook",
        "shot": {
            "set": "mind_chamber", "mood": "studio_dark",
            "cast": {"thinker": {"preset": "psych_human", "spot": "front", "face": "sus"}},
            "props": [{"type": "synapse_3d", "at": [0, 1.8, -2.8]}],
            "camera": {"on": "thinker", "shot": "full", "angle": "low", "move": "boom-dolly-vertigo"},
            "fx": [{"mindHook": "YOUR BRAIN IS LYING TO YOU", "at": 0.05}],
        },
    },
    "dopamine_stat": {
        "use_for": ["number", "fact"],
        "layout": "synapse_stat_orbit",
        "shot": {
            "set": "mind_chamber", "mood": "studio_dark",
            "cast": {"thinker": {"preset": "psych_human", "spot": "left", "face": "shock"}},
            "props": [{"type": "brain_3d", "at": [2.2, 0.2, 1.4]}, {"type": "glass_card_3d", "at": [-2.6, 0, -2.2], "stat": "95%", "label": "SUBCONSCIOUS", "color": "#38bdf8"}],
            "camera": {"on": "thinker", "shot": "full", "move": "boom-orbit-360"},
            "fx": [],
        },
    },
    "strategy_compare": {
        "use_for": ["compare"],
        "layout": "chess_vs_clock",
        "shot": {
            "set": "mind_chamber", "mood": "studio_dark",
            "cast": {"thinker": {"preset": "narrator_3d", "spot": "center", "face": "smirk"}},
            "props": [{"type": "chess_king_3d", "at": [-2.8, 0, 1.5]}, {"type": "clock_3d", "at": [2.8, 0, 1.5]}],
            "camera": {"on": "thinker", "shot": "full", "move": "boom-crane-swoop"},
            "fx": [{"vsSplit": {"left": "IMPULSE", "right": "STRATEGY"}, "at": 0.1}],
        },
    },
    "bias_revelation": {
        "use_for": ["revelation", "climax"],
        "layout": "portal_push_reveal",
        "shot": {
            "set": "mind_chamber", "mood": "studio_dark",
            "cast": {"thinker": {"preset": "psych_human", "spot": "center", "face": "surprised", "do": [{"do": "point", "at": 0}]}},
            "props": [{"type": "synapse_3d", "at": [0, 1.4, -2.2]}],
            "camera": {"on": "thinker", "shot": "medium", "move": "boom-portal-push"},
            "fx": [{"shockwave": True, "on": "thinker", "at": 0.1}],
        },
    },
    "habit_rule": {
        "use_for": ["quote", "list"],
        "layout": "rule_card_mind",
        "shot": {
            "set": "mind_chamber", "mood": "studio_dark",
            "cast": {"thinker": {"preset": "narrator_3d", "spot": "left", "face": "cool"}},
            "props": [{"type": "clock_3d", "at": [2.4, 0, 1.2]}],
            "camera": {"on": "thinker", "shot": "full", "move": "boom-low-hero"},
            "fx": [{"ruleCard": "RULE #1: REWIRE THE CUE", "at": 0.1}],
        },
    },
    "mind_outro": {
        "use_for": ["outro"],
        "layout": "cortex_pullback",
        "shot": {
            "set": "mind_chamber", "mood": "studio_dark",
            "cast": {"thinker": {"preset": "psych_human", "spot": "center", "face": "smile"}},
            "props": [{"type": "brain_3d", "at": [0, 0.8, -2.6]}],
            "camera": {"on": "thinker", "shot": "full", "move": "boom-rocket-pullback"},
            "fx": [],
        },
    },
}

BEAT_S = 1.15
MIX = {"scene": 0.52, "asset": 0.33, "reuse": 0.08, "text": 0.07}
MENU = {
    "scene": ["360-degree illuminated neural cortex chamber with 36 neurons & floating memory screens"],
    "asset": ["smooth sculpted psych thinker", "firing 3D synapse with dopamine stream", "glowing 3D brain", "obsidian & gold chess king", "spinning ornate 3D clock"],
}
ACCENTS = ["electric cyan axon bridges", "golden dopamine sparks", "violet floating memory frames"]
DESIGN = __doc__
