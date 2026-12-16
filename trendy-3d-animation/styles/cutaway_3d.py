# -*- coding: utf-8 -*-
"""3D Cross-Section Cutaway One-Take — calm, silky vertical build-up shorts with 3D teaching outlines & seamless Frame-0 loop.

IDENTITY (Zero Hardcoding · Calm Smoothstep One-Take Cutaway Aesthetic)
  Built for viral "If you..., you have built..." build-up explainers, underground shelters, submarines,
  castles, dams, pyramids, caves, Mars habitats, and engineering cutaways. Shows the world as a clean
  front-open 3D cross-section facing the camera (ground line y=0.62, horizon y=0.30, zero front walls),
  lit by ONE screen-left sun (32 deg azimuth, 33 deg elevation, cool sky shadows ~0.36 ratio), ACES/AgX
  filmic shoulder, rigged 7-head human hero with real tools in hand, live-drawing 3D cream tube naming
  outlines (#fcc99c), chunky matte 3D flow arrows (#77abd2/#cde1f2), 180-degree shutter motion blur on
  smoothstep drops, and an exact velvety glide back to Frame 0 so the film loops endlessly.

VISUAL GRAMMAR
  * Dual Engine: `studio.py cutaway` (Desktop Blender 4.x EEVEE Next/Cycles + Android Phone Three.js Web3D player)
  * Pacing: `calm_cinematic` default (>=45f smootherstep glides, >=12f smoothstep drops, zero frantic shake)
  * Cast: 7-head rigged character (MPFB 163-bone or procedural articulated fallback), gag animal add-list payoff
  * Teaching Graphics: 3D in-world cream outlines (#fcc99c) + chunky matte 3D block arrows casting real shadows

AVOID
  hard cuts, dissolves, camera roll or handheld shake, bouncing/elastic builds, flat 2D screen arrows,
  empty void backgrounds, frantic rushed pacing.
"""

NAME = "cutaway_3d"
LABEL = "3D One-Take Cross-Section Cutaway (Calm Engineering & 'If You' Shorts)"
ALIASES = ["cutaway", "if_you_3d", "3d_if_you", "cross_section_3d", "bunker_3d", "one_take_3d", "build_up_3d"]

PALETTE = {
    "canvas":  {"hex": "#83442B", "use": "sunlit red clay / earth cutaway section face (seamless world-space relief)"},
    "ink":     {"hex": "#2F3134", "use": "deep slate structural framing, ironwork, and crisp caption outlines"},
    "muted":   {"hex": "#989893", "use": "neutral cast concrete, pale wood, and greyer hero build contrast"},
    "accent1": {"hex": "#FCC99C", "use": "in-world 3D cream-peach tube naming outline lying on built geometry"},
    "accent2": {"hex": "#77ABD2", "use": "chunky matte 3D water/air flow arrows and translucent section water"},
    "accent3": {"hex": "#FFD031", "use": "pop-in yellow screen number stat callouts and hero hat ID accent"},
    "rule":    "two hue families (warm earth/wood vs cool sky/water) plus two greens 30 L* apart (light grass #6F802C vs dark spruce #123F23)",
}

TYPE = {
    "title": "rounded",
    "label": "editorial",
    "number": "display",
    "caption": "caption",
    "max_words": {"title": 4, "label": 3, "keyword": 2},
    "boxes": ["statCounter", "title", "highlighter"],
}

MOTION = {
    "entrances": ["smoothstep_drop", "axis_extrude", "single_overshoot_pop", "live_tube_draw"],
    "camera": ["boom-parallax-sweep", "boom-crane-swoop", "boom-orbit-360", "boom-rocket-pullback", "boom-low-hero"],
    "transitions": ["zoomthrough", "fade"],
    "never": ["hard cuts", "camera roll", "handheld shake", "elastic bounce on builds", "fading parts in or out"],
}

STYLE = {
    "look": {
        "rig": "sculpted",
        "mood": "day",
        "caption_mode": "word",
        "caption_color": "#FAFAFC",
        "highlight_color": "#FFD031",
        "grade": "eq=contrast=1.04:saturation=1.05",
        "vignette": 0.0,
        "letterbox": 0.0,
        "transition": "zoomthrough",
        "camera": "boom-parallax-sweep",
    },
    "prompt": {
        "lock": "vertical 3D cross-section cutaway diorama open toward the camera, sunlit red-clay soil section with dark topsoil strip, bright meadow grass and dark layered spruce trees above a clean blue gradient sky, open-front architectural chambers with brick walls, warm timber plank floors, translucent section water, and 7-head matte-clothed character holding real tools",
        "clarity": "crystal-clear front-open cutaway diagram where every failure, build step, and 3D teaching arrow reads cleanly without words",
        "medium": "physically based 3D cutaway render with AgX filmic tone map, 180-degree shutter motion blur on drops, sharp depth of field",
        "lighting": "single screen-left sun at 32 degrees azimuth and 33 degrees elevation with cool sky-filled cast shadows (~0.36 ratio) and warm interior lamp accents",
        "palette": "red clay #83442B, light lawn #6F802C, dark spruce #123F23, sky blue #5E85BC, cream 3D naming outline #FCC99C, water arrow blue #77ABD2",
        "camera": {"shot": "full", "angle": "eye", "lens": "26mm", "movement": "boom-parallax-sweep"},
        "mood": "calm, silky, tactile, clever, mesmerizing engineering build-up",
        "quality": "zero camera roll, zero frantic shake, smoothstep builds with 1 percent settle sink, seamless Frame-0 loop-back",
        "negative": "no hard cuts, no vignette, no depth-of-field miniature blur, no drawn character outlines, no watermark",
        "asset_medium": "seamless world-space earth/ocean cutaway section, matte 3D brick and timber builds, rigged 7-head character with hand tool, 3D cream tube naming outline, chunky 3D block arrows",
    },
}

RECIPES = {
    "cutaway_open": {
        "use_for": ["hook"],
        "layout": "cutaway_establish",
        "shot": {
            "set": "fern_diorama", "mood": "day",
            "cast": {"hero": {"preset": "fern_figure", "spot": "center"}},
            "props": [{"type": "glass_card_3d", "at": [2.2, 0, 1.0], "stat": "STEP 1", "label": "CUTAWAY", "color": "#fcc99c"}],
            "camera": {"on": "hero", "shot": "full", "move": "boom-parallax-sweep"},
            "fx": [],
        },
    },
    "cutaway_failure": {
        "use_for": ["tension", "action"],
        "layout": "cutaway_pullback_storm",
        "shot": {
            "set": "fern_diorama", "mood": "day",
            "cast": {"hero": {"preset": "fern_figure", "spot": "right"}},
            "props": [{"type": "giant_wave_3d", "at": [0, 0, -1.6]}],
            "camera": {"on": "hero", "shot": "full", "move": "boom-crane-swoop"},
            "fx": [],
        },
    },
    "cutaway_fix_drop": {
        "use_for": ["fact", "object"],
        "layout": "cutaway_smoothstep_build",
        "shot": {
            "set": "fern_diorama", "mood": "day",
            "cast": {"hero": {"preset": "fern_figure", "spot": "left"}},
            "props": [{"type": "bar_chart_3d", "at": [2.0, 0, 1.0], "values": [0.4, 0.7, 1.0], "labels": ["DIG", "LINE", "SEAL"], "color": "#83442b", "highlight": "#fcc99c"}],
            "camera": {"on": "hero", "shot": "full", "move": "boom-low-hero"},
            "fx": [],
        },
    },
    "cutaway_naming": {
        "use_for": ["number", "revelation"],
        "layout": "cutaway_3d_outline",
        "shot": {
            "set": "fern_diorama", "mood": "day",
            "cast": {"hero": {"preset": "fern_figure", "spot": "left"}},
            "props": [{"type": "giant_numeral", "at": [0, 0, -2.5], "text": "400 L/HR", "color": "#ffd031", "bg": "#2f3134"}],
            "camera": {"on": "hero", "shot": "medium", "move": "boom-orbit-360"},
            "fx": [],
        },
    },
    "cutaway_compare": {
        "use_for": ["compare"],
        "layout": "cutaway_levels_compare",
        "shot": {
            "set": "fern_diorama", "mood": "day",
            "cast": {
                "a": {"preset": "fern_figure", "spot": "left"},
                "b": {"preset": "narrator_3d", "spot": "right"},
            },
            "props": [{"type": "globe_3d", "at": [0, 0.3, -2.0]}],
            "camera": {"on": ["a", "b"], "shot": "full", "move": "boom-parallax-sweep"},
            "fx": [],
        },
    },
    "cutaway_payoff": {
        "use_for": ["outro", "climax"],
        "layout": "cutaway_wide_loopback",
        "shot": {
            "set": "fern_diorama", "mood": "day",
            "cast": {"hero": {"preset": "fern_figure", "spot": "center", "action": "cheer"}},
            "props": [{"type": "glass_card_3d", "at": [2.2, 0, 1.0], "stat": "COMPLETE", "label": "LOOP TO F0", "color": "#77abd2"}],
            "camera": {"on": "hero", "shot": "full", "move": "boom-rocket-pullback"},
            "fx": [],
        },
    },
}

BEAT_S = 1.8
MIX = {"scene": 0.60, "asset": 0.25, "reuse": 0.10, "text": 0.05}
MENU = {
    "scene": [
        "front-open red-clay underground shelter cross-section with spruce forest above",
        "deep-sea ocean cutaway with research submarine hull, ballast tanks, and coral reef",
    ],
    "asset": [
        "rigged 7-head character with shovel/mallet/wrench in hand",
        "live-drawing 3D cream tube naming outline (#fcc99c)",
        "chunky matte 3D water/air block arrows (#77abd2/#cde1f2)",
        "low-poly flat-colour gag animal (fox/crab) add-list prop",
    ],
}
ACCENTS = ["live-drawing 3D cream tube outlines (#fcc99c)", "chunky matte 3D flow arrows", "yellow pop-in stat numbers (#ffd031)"]
DESIGN = __doc__
