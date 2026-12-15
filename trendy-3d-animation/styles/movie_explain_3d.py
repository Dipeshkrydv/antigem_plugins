# -*- coding: utf-8 -*-
"""3D Movie Explain & Cinematic Story Recap — packed 360° miniature cinema plaza, rain, volumetric lamps & sculpted heroes.

IDENTITY (Zero Empty Space · Widescreen Cinema-Grade 3D Storytelling)
  Built for viral 3D movie explainers, thriller recaps, anime/sci-fi breakdowns, historical dramas,
  and emotional storytelling Shorts/Longform. Stages smooth sculpted 3D protagonists (`cinema_hero`,
  `detective`, `narrator_3d`) inside `movie_set_3d` — a 360-degree packed miniature neon-noir cinema
  plaza with multi-story lit amber/cyan buildings on all sides, glowing "CINEMA" marquee, wet cobblestone
  reflections, volumetric amber streetlamp cones, and falling animated rain streaks + anamorphic letterbox!

VISUAL GRAMMAR
  * Sets: `movie_set_3d` (packed 360° rain-slick cinema plaza), `noir_loft` (detective room), `anime_sunset`
  * Cast: `cinema_hero` (smooth sculpted trenchcoat protagonist), `detective`, `narrator_3d`
  * Props: `clapperboard_3d` (snapping slate), `clock_3d`, `chess_king_3d`, `evidence_board_3d`
  * Boom Cameras: `boom-low-hero`, `boom-whip-reveal`, `boom-dolly-vertigo`, `boom-crane-swoop`, `boom-dutch-impact`

AVOID
  blocky game characters, empty flat backgrounds, static locked cameras, bright flat cartoon lighting.
"""

NAME = "movie_explain_3d"
LABEL = "3D Movie Explain & Story Recap"
ALIASES = ["movie_3d", "movie_explain", "recap_3d", "cinema_3d", "story_3d", "film_3d", "film_recap_3d"]

PALETTE = {
    "canvas":  {"hex": "#0F172A", "use": "deep twilight cinematic atmosphere framed by lit city towers"},
    "ink":     {"hex": "#F8FAFC", "use": "crisp theatrical subtitle white and silver highlights"},
    "muted":   {"hex": "#38BDF8", "use": "cool moonlight cyan rain streaks and wet asphalt reflections"},
    "accent1": {"hex": "#FBBF24", "use": "warm golden cinema marquee and volumetric streetlamp glow"},
    "accent2": {"hex": "#F43F5E", "use": "dramatic crimson plot-twist highlight and neon rim accent"},
    "accent3": {"hex": "#94A3B8", "use": "moody architectural stone and dramatic silhouette edges"},
    "rule":    "teal-and-amber blockbuster color contrast, volumetric rain & lit windows on all sides, zero empty void",
}

TYPE = {
    "title": "display",
    "label": "editorial",
    "number": "display",
    "caption": "caption",
    "max_words": {"title": 5, "label": 3, "keyword": 3},
    "boxes": ["title", "kineticCard", "alertTicker", "redact"],
}

MOTION = {
    "entrances": ["cinema_whip", "rain_push", "marquee_reveal"],
    "camera": ["boom-low-hero", "boom-whip-reveal", "boom-dolly-vertigo", "boom-crane-swoop", "boom-dutch-impact", "boom-rocket-pullback"],
    "transitions": ["zoomthrough", "whip", "fade"],
    "never": ["empty black screen", "blocky avatars", "flat unlit backgrounds"],
}

STYLE = {
    "look": {
        "rig": "sculpted",
        "mood": "noir",
        "caption_mode": "word",
        "caption_color": "#FFFFFF",
        "highlight_color": "#FBBF24",
        "grade": "eq=contrast=1.12:saturation=1.12",
        "vignette": 0.34,
        "letterbox": 0.055,
        "transition": "zoomthrough",
        "camera": "boom-low-hero",
    },
    "prompt": {
        "lock": "blockbuster stylized 3D movie explainer scene inside a richly packed 360-degree twilight miniature cinema plaza surrounded by multi-story buildings with glowing amber and cyan windows, illuminated vintage theater marquee, wet reflective cobblestones, volumetric amber streetlamp beams, falling rain streaks, smooth sculpted 3D protagonist in trench coat",
        "clarity": "dramatic theatrical rim lighting separating sculpted hero cleanly from warm-lit city background depth",
        "medium": "cinematic stylized 3D PBR anamorphic miniature film render with volumetric lighting and bloom",
        "lighting": "warm tungsten amber streetlamps contrasting cool moonlight cyan rain and crimson neon rim highlights",
        "palette": "cinema twilight #0F172A, golden marquee amber #FBBF24, rain cyan #38BDF8, plot-twist crimson #F43F5E",
        "camera": {"shot": "full", "angle": "low", "lens": "24mm", "movement": "boom-low-hero"},
        "mood": "gripping, cinematic, dramatic, suspenseful, blockbuster",
        "quality": "anamorphic letterbox polish, packed 360-degree miniature architecture, smooth sculpted characters, dynamic rain",
        "negative": "no empty dark void, no blocky toy avatars, no flat 2D backdrop, no watermark",
        "asset_medium": "smooth sculpted 3D movie hero rig, animated 3D clapperboard/clock/chess-king props, packed 360-degree cinema plaza with rain",
    },
}

RECIPES = {
    "movie_hook": {
        "use_for": ["hook"],
        "layout": "marquee_low_hero",
        "shot": {
            "set": "movie_set_3d", "mood": "noir",
            "cast": {"hero": {"preset": "cinema_hero", "spot": "front", "face": "sus", "do": [{"do": "point", "at": 0}]}},
            "props": [{"type": "clapperboard_3d", "at": [2.5, 0.2, 1.8], "label": "ACT ONE"}],
            "camera": {"on": "hero", "shot": "full", "angle": "low", "move": "boom-low-hero"},
            "fx": [{"kineticCard": "THE PLOT TWIST", "at": 0.05}],
        },
    },
    "movie_stat": {
        "use_for": ["number", "fact"],
        "layout": "clock_tension_push",
        "shot": {
            "set": "movie_set_3d", "mood": "noir",
            "cast": {"hero": {"preset": "cinema_hero", "spot": "left", "face": "shock"}},
            "props": [{"type": "clock_3d", "at": [2.4, 0.2, 1.5]}],
            "camera": {"on": "hero", "shot": "full", "move": "boom-dolly-vertigo"},
            "fx": [{"alertTicker": "3 SECONDS CHANGED EVERYTHING", "at": 0.08}],
        },
    },
    "movie_compare": {
        "use_for": ["compare"],
        "layout": "hero_vs_mastermind",
        "shot": {
            "set": "movie_set_3d", "mood": "noir",
            "cast": {
                "hero": {"preset": "cinema_hero", "spot": "left", "face": "angry"},
                "rival": {"preset": "detective", "spot": "right", "face": "smirk"},
            },
            "props": [{"type": "chess_king_3d", "at": [0, 0, -1.8]}],
            "camera": {"on": ["hero", "rival"], "shot": "full", "move": "boom-whip-reveal"},
            "fx": [],
        },
    },
    "movie_twist": {
        "use_for": ["revelation", "climax"],
        "layout": "dutch_plot_twist",
        "shot": {
            "set": "movie_set_3d", "mood": "noir",
            "cast": {"hero": {"preset": "cinema_hero", "spot": "center", "face": "surprised"}},
            "props": [{"type": "clapperboard_3d", "at": [-2.6, 0.2, 1.4], "label": "TWIST"}],
            "camera": {"on": "hero", "shot": "medium", "move": "boom-dutch-impact"},
            "fx": [{"shockwave": True, "on": "hero", "at": 0.1}],
        },
    },
    "movie_clue": {
        "use_for": ["quote", "tension"],
        "layout": "loft_evidence_scene",
        "shot": {
            "set": "noir_loft", "mood": "noir",
            "cast": {"det": {"preset": "detective", "spot": "center", "face": "sus"}},
            "props": [{"type": "evidence_board_3d", "at": [0, 0, -4.5]}],
            "camera": {"on": "det", "shot": "full", "move": "boom-crane-swoop"},
            "fx": [],
        },
    },
    "movie_outro": {
        "use_for": ["outro"],
        "layout": "cinema_plaza_pullback",
        "shot": {
            "set": "movie_set_3d", "mood": "noir",
            "cast": {"hero": {"preset": "cinema_hero", "spot": "center", "face": "cool"}},
            "props": [{"type": "clapperboard_3d", "at": [2.4, 0, 1.2], "label": "FINALE"}],
            "camera": {"on": "hero", "shot": "full", "move": "boom-rocket-pullback"},
            "fx": [],
        },
    },
}

BEAT_S = 1.15
MIX = {"scene": 0.58, "asset": 0.28, "reuse": 0.08, "text": 0.06}
MENU = {
    "scene": ["360-degree rain-slick cinema plaza with lit amber/cyan buildings & marquee", "chiaroscuro detective loft"],
    "asset": ["smooth sculpted cinema hero", "animated 3D snapping clapperboard", "ticking ornate 3D clock", "obsidian chess king"],
}
ACCENTS = ["warm volumetric streetlamp cones", "animated cyan cinema rain", "anamorphic theatrical letterbox"]
DESIGN = __doc__
