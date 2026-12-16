# -*- coding: utf-8 -*-
"""High-Detail 2D Cartoon Finance Storytelling & Mixed Cinema Motion Graphics Studio (V4.2).

IDENTITY
  A zero-hardcoding, instruction-first 2D cel-shaded cartoon finance storytelling & cinema motion graphics
  studio combining feature-grade high-detail 2D narrative art with living 3D cinema data animations
  (ZERO photorealistic stock clichés, ZERO goofy slapstick comedy, ZERO tiny AI-slop kickers):

  * **ZERO HARDCODING / USER-INSTRUCTION SUPREMACY:**
    NEVER hardcode a preset protagonist, ethnicity, gender, wardrobe, location, or fixed chart ratio.
    Every character, setting, prop, and visual balance is driven 100% by the user's exact request & script:
    - `--visual-mode cartoon_only` / `story_only`: 100% high-detail 2D cartoon narrative animation across the whole video.
    - `--visual-mode explain_only` / `data_only`: 100% mixed Nano Banana cartoon assets + bold 3D motion graphics.
    - `--visual-mode auto` (default when unspecified): Story-First spine (~65-75% high-detail 2D cartoon story)
      + surgical mixed data bursts (~25-35%, max 2 consecutive scenes) ONLY when real math/numbers hit.

  * **HIGH-DETAIL 2D NARRATIVE STORY SCENES (Nano Banana 3):**
    Feature-grade 2D cel-shaded webtoon/anime storytelling craft with rich layered 2D painted environments
    (textured surfaces, wood/brick grain, glass reflections, warm/cool rim lighting, detailed everyday props,
    city/outdoor depth — NEVER sparse flat empty walls). Background crowds simplify to muted neutral-grey
    silhouettes (`#64748B`) when crowd scenes occur; 2D rack-focus links foreground financial reality to human stakes.

  * **MIXED NANO BANANA ASSETS + LIVING 3D CINEMA MOTION GRAPHICS:**
    On data/explainer beats, ALWAYS mix keyed Nano Banana 3 2D cartoon prop cutouts (`hover_float`) WITH
    living 3D studio stages (`cinema_3d_dark` / `cinema_3d_light`, volumetric rays/bokeh) and 3D-tilted
    glowing widgets (`odometer`, `spline_chart`, `bar_chart`, `calc_card`, `balance_scale`, `psychology_meter`,
    `kpi_ring`, `bento_card`, `clock`, `tiles`, `fly` coin flows) and `anamorphic_wipe` / `laser_reveal`.

  * **BOLD CLEAN TYPOGRAPHY ONLY (ZERO AI-SLOP KICKERS):**
    Strictly zero tiny uppercase `//` kickers, `[02]` tags, or thin `micro_label` chips. Use big, heavy bold
    fonts (`Montserrat-ExtraBold` / `Khand-Bold`, `Anton` counters) with bold accent color + thick straight
    underline (`~*word*~` via `underline_style: "bold_bar"`).
"""
from __future__ import annotations

import sys

NAME = "finance"
LABEL = "High-Detail 2D Cartoon Finance & Mixed Cinema MG"
ALIASES = ["finance_editorial", "money", "wealth", "investing", "fintech", "economics", "pov_finance"]
EXTRA_SURFACES = ("cinema_3d_dark", "cinema_3d_light")

# Register living 3D cinema surfaces into the loaded styles engine so lint & look resolution stay in sync
for _smod_name in ("styles", "core.engine.styles"):
    _smod = sys.modules.get(_smod_name)
    if _smod is not None and hasattr(_smod, "VALID_SURFACES"):
        if not set(EXTRA_SURFACES).issubset(_smod.VALID_SURFACES):
            _smod.VALID_SURFACES = _smod.VALID_SURFACES | frozenset(EXTRA_SURFACES)
        if hasattr(_smod, "_DARK_SURFACE_NAMES") and "cinema_3d_dark" not in _smod._DARK_SURFACE_NAMES:
            _smod._DARK_SURFACE_NAMES = _smod._DARK_SURFACE_NAMES | frozenset({"cinema_3d_dark"})
        if hasattr(_smod, "_LIGHT_SURFACE_NAMES") and "cinema_3d_light" not in _smod._LIGHT_SURFACE_NAMES:
            _smod._LIGHT_SURFACE_NAMES = _smod._LIGHT_SURFACE_NAMES | frozenset({"cinema_3d_light"})

PALETTE = {
    "canvas":  {"hex": "#0B0F17", "use": "midnight slate/obsidian studio (#0B0F17 / #0F172A) & warm editorial cream (#F7F3EB)"},
    "ink":     {"hex": "#F5F7FA", "use": "crisp off-white headlines and captions on dark slate; charcoal #18181B on cream"},
    "muted":   {"hex": "#94A3B8", "use": "secondary labels, chart ticks, and muted grey background crowd silhouettes"},
    "accent1": {"hex": "#F5B700", "use": "bullion gold: key counters, coins, trajectory arcs, warm doorway/highlight accents"},
    "accent2": {"hex": "#22C55E", "use": "emerald green: compounding growth, cashflow gain, assets"},
    "accent3": {"hex": "#3B82F6", "use": "cobalt blue: neutral benchmarks, night skies, calm analytical cues"},
    "stamp":   {"hex": "#EF4444", "use": "warning crimson: debt traps, EMIs, inflation erosion, red slashes"},
    "string":  {"hex": "#F5B700", "use": "gold trajectory arcs, flowchart arrows and annotation leaders"},
    "panel":   {"hex": "#131A26", "alpha": 242, "use": "elevated dark-slate data cards & high-contrast box captions"},
    "rule":    "High-detail 2D cel-shaded cartoon storytelling (zero photorealism, zero goofy slapstick, zero AI kickers) paired with living cinema_3d_dark (#0B0F17) & cinema_3d_light (#F4F0E8) stages, brushed gold #F5B700 & emerald #22C55E glowing 3D widgets, and bold underlined typography",
}

LOOK_PRESETS = {
    "cinema_3d_dark": {
        "bg_kind": "cinema_3d_dark", "bg": (10, 14, 24), "ink": (245, 247, 250),
        "muted": (148, 163, 184), "panel": (16, 22, 34, 236), "paper": False, "vig": 0.24,
        "accent": (16, 185, 129), "accent2": (245, 198, 72), "accent3": (59, 130, 246),
        "stamp_color": (239, 68, 68), "string_color": (245, 198, 72),
        "gain_color": (16, 185, 129), "loss_color": (239, 68, 68),
    },
    "cinema_3d_light": {
        "bg_kind": "cinema_3d_light", "bg": (244, 240, 232), "ink": (20, 22, 28),
        "muted": (82, 88, 100), "panel": (255, 253, 248, 242), "paper": True, "vig": 0.0,
        "accent": (4, 120, 87), "accent2": (212, 175, 55), "accent3": (29, 78, 216),
        "stamp_color": (185, 28, 28), "string_color": (212, 175, 55),
        "gain_color": (4, 120, 87), "loss_color": (185, 28, 28),
    },
    "finance_dark": {
        "bg_kind": "finance_obsidian", "bg": (11, 15, 23), "ink": (245, 247, 250),
        "muted": (148, 163, 184), "panel": (19, 26, 38, 242), "paper": False, "vig": 0.22,
        "accent": (245, 183, 0), "accent2": (34, 197, 94), "accent3": (59, 130, 246),
        "stamp_color": (239, 68, 68), "string_color": (245, 183, 0),
        "gain_color": (34, 197, 94), "loss_color": (239, 68, 68),
    },
    "finance_slate": {
        "bg_kind": "finance_slate", "bg": (15, 23, 42), "ink": (245, 247, 250),
        "muted": (148, 163, 184), "panel": (22, 32, 51, 240), "paper": False, "vig": 0.20,
        "accent": (245, 183, 0), "accent2": (34, 197, 94), "accent3": (59, 130, 246),
        "stamp_color": (239, 68, 68), "string_color": (245, 183, 0),
        "gain_color": (34, 197, 94), "loss_color": (239, 68, 68),
    },
    "editorial_cream": {
        "bg_kind": "editorial_cream", "bg": (247, 243, 235), "ink": (24, 24, 27),
        "muted": (82, 88, 100), "panel": (255, 253, 248, 244), "paper": True, "vig": 0.0,
        "accent": (4, 120, 87), "accent2": (161, 114, 14), "accent3": (29, 78, 216),
        "stamp_color": (185, 28, 28), "string_color": (161, 114, 14),
        "gain_color": (4, 120, 87), "loss_color": (185, 28, 28),
    },
    "finance_ivory": {
        "bg_kind": "editorial_cream", "bg": (244, 239, 230), "ink": (24, 24, 27),
        "muted": (86, 90, 102), "panel": (252, 249, 243, 244), "paper": True, "vig": 0.0,
        "accent": (4, 120, 87), "accent2": (161, 114, 14), "accent3": (30, 64, 175),
        "stamp_color": (185, 28, 28), "string_color": (161, 114, 14),
        "gain_color": (4, 120, 87), "loss_color": (185, 28, 28),
    },
    "archival_linen": {
        "bg_kind": "archival_linen", "bg": (234, 226, 211), "ink": (24, 24, 27),
        "muted": (99, 91, 82), "panel": (247, 243, 234, 244), "paper": True, "vig": 0.0,
        "accent": (4, 120, 87), "accent2": (161, 114, 14), "accent3": (29, 78, 216),
        "stamp_color": (185, 28, 28), "string_color": (161, 114, 14),
    },
    "blueprint": {
        "bg_kind": "blueprint", "bg": (16, 46, 78), "ink": (242, 248, 255),
        "muted": (148, 196, 235), "panel": (14, 36, 62, 238), "paper": False, "vig": 0.14,
        "accent": (245, 183, 0), "accent2": (34, 197, 94), "accent3": (96, 165, 250),
        "stamp_color": (239, 68, 68), "string_color": (245, 183, 0),
    },
}

TYPE = {
    "title": "extrabold", "label": "headline", "number": "display", "caption": "caption",
    "max_words": {"title": 5, "label": 3, "keyword": 3},
    "boxes": ["pill", "glass_pill"],
}

MOTION = {
    "entrances": ["laser_reveal", "pop", "rise", "fade", "wipe", "snap"],
    "camera": ["push_in", "drift", "rack_focus", "still"],
    "transitions": ["anamorphic_wipe", "zoom_blur", "rack_dissolve", "smooth_zoom", "luma_wipe", "cut"],
    "never": ["shake", "jitter", "slapstick bounce", "vhs_glitch", "neon flicker", "rubber_stamp", "hand_oval"],
}

_NEG = (
    "no photorealism, no live-action photograph, no stock photography, no glossy 3D plastic CGI, "
    "no goofy slapstick comedy, no exaggerated rubber-hose cartoon faces, no flat empty walls, "
    "no gibberish text, no fake currency serial numbers, no watermark, no logo, no UI chrome, "
    "no borders, no frames, no split screen, no multi-pose character sheet, no drop shadow, no cast shadow"
)

STYLE = {
    "look": {
        "bg": (11, 15, 23), "bg_kind": "finance_obsidian", "vig": 0.22,
        "ink": (245, 247, 250), "muted": (148, 163, 184),
        "accent": (245, 183, 0), "accent2": (34, 197, 94), "accent3": (59, 130, 246),
        "loss_color": (239, 68, 68), "gain_color": (34, 197, 94),
        "stamp_color": (239, 68, 68), "string_color": (245, 183, 0),
        "panel": (19, 26, 38, 242),
        "caption": "box",
        "asset_frame": "cinema_blend", "photo_frame": "cinema_plate",
        "seamless_cutouts": True, "match_bg": True,
        "halftone": None, "photo_halftone": None,
        "title_font": "extrabold", "big_font": "extrabold", "number_font": "display",
        "underline_style": "bold_bar",
        "label_style": "pill",
        "ground": True, "jitter": False, "paper": False, "grid": True,
        "letterbox": 0.0, "grade": "", "grain": 0, "vignette": False,
        "transition": "anamorphic_wipe",
        "transitions": ["anamorphic_wipe", "zoom_blur", "rack_dissolve", "smooth_zoom", "luma_wipe", "cut"],
        "camera": "push_in",
        "kicker_prefix": "",
        "boxes": ["pill", "glass_pill"],
    },
    "prompt": {
        "lock": (
            "High-detail feature-grade 2D cel-shaded webtoon/anime narrative cartoon & editorial illustration: "
            "crisp variable-weight 2.5-3.5px dark charcoal ink outlines (#18181B), rich multi-tone matte cel "
            "shading with motivated warm-amber and cool-slate rim lighting, richly layered 2D painted environments "
            "with fine architectural & prop micro-detail (wood/brick texture, glass reflections, city/sky depth — "
            "NEVER sparse flat empty walls), grounded serious human-storytelling tone (ZERO photorealism, ZERO "
            "3D plastic CGI, ZERO goofy slapstick comedy); palette anchored in deep obsidian #0B0F17, midnight "
            "slate #0F172A, warm cream #F7F3EB, bullion gold #F5B700, emerald #22C55E, and warning crimson #EF4444"
        ),
        "clarity": (
            "For story scenes: full-bleed high-detail 2D cel-shaded narrative framing with expressive grounded "
            "character acting, layered environmental storytelling, and clean focal separation (simplify background "
            "crowds to muted neutral-grey silhouettes #64748B only in crowd scenes). For data/concept cutouts: "
            "ONE unmistakable high-detail 2D cartoon financial prop with bold silhouette ready to mix beside 3D charts"
        ),
        "medium": (
            "high-detail feature-grade 2D cel-shaded anime/webtoon narrative illustration and crisp editorial "
            "vector-ink art with layered 2D painted environmental depth, zero photorealism, zero 3D plastic CGI"
        ),
        "story_scene_medium": (
            "high-detail feature-grade full-bleed 2D cel-shaded narrative cartoon scene illustration (premium "
            "cinematic webtoon/anime storytelling craft with rich layered 2D environmental art): crisp variable-weight "
            "2-3px charcoal ink outlines on foreground hero and props, multi-layer 2-tone cel shading with warm rim "
            "highlights, finely detailed 2D painted backgrounds (textured brick, wood grain, desk props, glass "
            "reflections, city skyline bokeh, atmospheric light beams — NEVER sparse flat empty walls), muted "
            "neutral-grey background crowd silhouettes when crowd scenes occur, grounded relatable acting, "
            "ZERO goofy comedy, ZERO photorealism, ZERO 3D plastic CGI"
        ),
        "lighting": (
            "motivated cinematic 2D lighting: warm golden-amber practical key light contrasting cool midnight-slate "
            "shadows with crisp character rim-highlights (or clean sunlit editorial daylight for warm cream scenes)"
        ),
        "palette": (
            "deep obsidian #0B0F17, midnight slate #0F172A, warm editorial cream #F7F3EB, "
            "bullion gold #F5B700, emerald green #22C55E, warning crimson #EF4444, muted crowd grey #64748B"
        ),
        "camera": {
            "shot": "cinematic medium narrative story frame or wide establishing 2D editorial scene",
            "lens": "feature-grade 2D editorial cinema perspective with shallow rack-focus depth on POV stakes shots",
            "angle": "confident eye-level, emotional threshold, or over-the-shoulder story framing",
            "movement": "slow measured dolly push-in, gentle drift, or smooth rack focus",
        },
        "mood": "deep, emotionally gripping, relatable, grounded, sharp, zero goofy comedy",
        "quality": (
            "razor-sharp 2.5px charcoal ink linework, rich layered 2D environmental micro-detail, smooth multi-tone "
            "cel shading, expressive non-comedy human acting, zero photoreal stock textures, zero blurry artifacts"
        ),
        "negative": _NEG,
        "asset_medium": (
            "isolated single high-detail 2D cel-shaded cartoon financial prop illustration (gold coins, bound emerald "
            "banknote stack, leather wallet, matte-black credit card, calculator, ceramic piggy bank, modern house, "
            "steel bank vault door, financial ledger, brass hourglass, laptop, or script-matched everyday prop) with "
            "crisp 3.5px charcoal ink outline (#18181B) and clean multi-tone matte cel shading, centred with generous "
            "margin on solid flat pure chroma-key magenta #FF00FF filling every background pixel and inner gap, "
            "zero photorealism, zero 3D plastic CGI, zero drop shadow, zero magenta spill"
        ),
    },
}

CENTERED = {"compare_cards", "stat_grid", "timeline"}

LAYOUTS_16_9 = {
    "hero_r": {
        "left":  (0.06, 0.11, 0.38, 0.62),
        "title": (0.50, 0.10, 0.44, 0.26),
        "label": (0.50, 0.38, 0.44, 0.09),
        "stamp": (0.50, 0.49, 0.36, 0.16),
        "lower": (0.50, 0.67, 0.44, 0.09),
    },
    "quote": {
        "title": (0.06, 0.12, 0.50, 0.48),
        "label": (0.06, 0.63, 0.50, 0.095),
        "right": (0.60, 0.12, 0.34, 0.60),
    },
}

LAYOUTS_9_16 = {
    "hero_r": {
        "title": (0.07, 0.08, 0.86, 0.14),
        "left":  (0.06, 0.24, 0.88, 0.30),
        "label": (0.07, 0.555, 0.86, 0.05),
        "lower": (0.07, 0.615, 0.41, 0.085),
        "stamp": (0.50, 0.615, 0.43, 0.085),
    },
    "quote": {
        "title": (0.07, 0.09, 0.86, 0.25),
        "right": (0.14, 0.36, 0.72, 0.24),
        "label": (0.07, 0.62, 0.86, 0.07),
    },
}

# 20 Living-Cinema & Dual-Mode Finance Recipes (16 Surgical Cinema Data Beats + 4 Deep Story Beats)
# ZERO slide-deck kickers, ZERO rubber stamps, ZERO hand-drawn scribble ovals!
_TILT_L = {"yaw": -10.0, "pitch": 2.2, "sheen": True, "reflection": 0.22, "rim_glow": True}
_TILT_R = {"yaw": 10.0, "pitch": 2.2, "sheen": True, "reflection": 0.22, "rim_glow": True}

RECIPES = {
    # 1. Z-sandwiched monumental number + 3D tilted odometer + weightless floating banknote stack on living 3D stage
    "wealth_odometer": {
        "use_for": ["hook", "number"], "layout": "finance_split",
        "bg": "cinema_3d_dark", "preset": "cinema_3d_dark", "atmosphere": "gold_dust",
        "transition": "anamorphic_wipe",
        "items": [
            {"type": "bigtext", "text": "25X", "slot": "back", "z": -1, "color": "#1E293B"},
            {"type": "title", "text": "Quiet Capital ~*Compounds*~ Loudly", "slot": "title",
             "in": "laser_reveal", "at": "WORD"},
            {"type": "odometer", "from": 10000, "to": 1480000, "prefix": "$", "dur": 1.8,
             "color": "#F5C648", "tilt_3d": _TILT_L, "slot": "left", "at": "WORD"},
            {"type": "asset", "name": "fn_banknote_stack", "frame": "cinema_blend",
             "slot": "right", "z": 0, "enter": "blur_focus", "hover_float": True, "at": "WORD"},
        ],
    },
    # 2. Living 3D emerald-rays compounding spline curve + tilted glass odometer + Nano Banana 3 cartoon prop mixed
    "compound_curve": {
        "use_for": ["number", "hook", "reveal"], "layout": "stat_grid",
        "bg": "cinema_3d_dark", "preset": "cinema_3d_dark", "atmosphere": "emerald_rays",
        "transition": "anamorphic_wipe",
        "items": [
            {"type": "title", "text": "The Silent ~*Multiplier*~", "slot": "title",
             "in": "laser_reveal", "at": "WORD"},
            {"type": "odometer", "from": 10000, "to": 148000, "prefix": "$",
             "color": "#F5C648", "tilt_3d": _TILT_L, "slot": "a", "at": "WORD"},
            {"type": "spline_chart", "slot": "b", "title": "20-YEAR GROWTH",
             "color": "#10B981", "prefix": "$", "suffix": "k", "fill_area": True,
             "tilt_3d": _TILT_R,
             "labels": ["Yr 1", "Yr 5", "Yr 10", "Yr 15", "Yr 20"],
             "points": [10, 18, 34, 72, 148], "at": "WORD"},
            {"type": "asset", "name": "fn_banknote_stack", "frame": "cinema_blend",
             "slot": "c", "enter": "blur_focus", "hover_float": True, "at": "WORD"},
        ],
    },
    # 3. Purchasing-power erosion bar_chart on living 3D warm ivory stage
    "inflation_bars": {
        "use_for": ["number", "compare"], "layout": "chart_focus",
        "bg": "cinema_3d_light", "preset": "cinema_3d_light", "atmosphere": "light_mist",
        "transition": "rack_dissolve",
        "items": [
            {"type": "bigtext", "text": "-48%", "slot": "back", "z": -1, "color": "#E5DDD0"},
            {"type": "title", "text": "Idle Cash ~*Shrinks*~ Quietly", "slot": "title",
             "in": "laser_reveal", "at": "WORD"},
            {"type": "keyword", "text": "-48% VALUE", "box": "glass_pill", "slot": "stamp", "at": "WORD"},
            {"type": "bar_chart", "slot": "center", "title": "VALUE OF $100",
             "prefix": "$", "color": "#EF4444", "tilt_3d": _TILT_L, "rows": [
                 {"label": "2000", "value": 100, "at": "WORD_1"},
                 {"label": "2010", "value": 79, "at": "WORD_2"},
                 {"label": "2020", "value": 64, "at": "WORD_3"},
                 {"label": "2030", "value": 52, "at": "WORD_4"},
             ], "at": "WORD"},
        ],
    },
    # 4. Cashflow mechanism tilted calc_card + hovering vault prop on living 3D stage
    "cashflow_breakdown": {
        "use_for": ["number", "object", "list"], "layout": "finance_split",
        "bg": "cinema_3d_dark", "preset": "cinema_3d_dark", "atmosphere": "gold_dust",
        "transition": "zoom_blur",
        "items": [
            {"type": "title", "text": "Where Every ~*Dollar*~ Flows", "slot": "title",
             "in": "laser_reveal", "at": "WORD"},
            {"type": "calc_card", "slot": "left", "title": "MONTHLY FLOW",
             "tilt_3d": _TILT_L,
             "rows": [
                 {"label": "Gross Income", "value": "+$8,500"},
                 {"label": "Tax & Fixed", "value": "-$4,900"},
             ],
             "total_label": "COMPOUNDED", "total_val": "+$3,600", "at": "WORD"},
            {"type": "asset", "name": "fn_vault_door", "frame": "cinema_blend",
             "slot": "right", "z": 0, "enter": "blur_focus", "hover_float": True, "at": "WORD"},
        ],
    },
    # 5. Behavioral psychology_meter + hovering guide on living 3D warm ivory stage
    "psychology_discipline": {
        "use_for": ["person", "hook", "reveal"], "layout": "hero",
        "bg": "cinema_3d_light", "preset": "cinema_3d_light", "atmosphere": "light_mist",
        "transition": "rack_dissolve",
        "items": [
            {"type": "title", "text": "Discipline Beats ~*Talent*~", "slot": "title",
             "in": "laser_reveal", "at": "WORD"},
            {"type": "psychology_meter", "left_label": "FEAR", "right_label": "DISCIPLINE",
             "from": 22, "to": 84, "value": 84, "color": "#047857", "warn_color": "#EF4444",
             "slot": "label", "at": "WORD"},
            {"type": "odometer", "from": 0, "to": 78, "suffix": "%",
             "color": "#047857", "tilt_3d": _TILT_L, "slot": "stamp", "at": "WORD"},
            {"type": "asset", "name": "fn_guide_think", "frame": "cinema_blend",
             "slot": "right", "z": 0, "enter": "blur_focus", "hover_float": True, "at": "WORD"},
        ],
    },
    # 6. Animated risk vs compounding balance_scale + tilted calc_card
    "risk_compounding_scale": {
        "use_for": ["compare", "reveal"], "layout": "finance_split",
        "bg": "cinema_3d_dark", "preset": "cinema_3d_dark", "atmosphere": "cinema_bokeh",
        "transition": "anamorphic_wipe",
        "items": [
            {"type": "title", "text": "Noise vs ~*Compounding*~", "slot": "title",
             "in": "laser_reveal", "at": "WORD"},
            {"type": "calc_card", "slot": "left", "title": "10-YEAR RESULT",
             "tilt_3d": _TILT_L,
             "rows": [
                 {"label": "Short-Term Hype", "value": "-18% avg"},
                 {"label": "Index Growth", "value": "+10.4%/yr"},
             ],
             "total_label": "WINNER", "total_val": "TIME", "at": "WORD"},
            {"type": "balance_scale", "left_label": "RISK", "right_label": "COMPOUNDING",
             "left_val": 26, "right_val": 88, "left_color": "#EF4444", "right_color": "#10B981",
             "slot": "right", "at": "WORD"},
        ],
    },
    # 7. 3-column tilted portfolio telemetry on living 3D stage
    "kpi_dashboard": {
        "use_for": ["number", "list"], "layout": "stat_grid",
        "bg": "cinema_3d_dark", "preset": "cinema_3d_dark", "atmosphere": "emerald_rays",
        "transition": "zoom_blur",
        "items": [
            {"type": "title", "text": "Three Numbers For ~*Freedom*~", "slot": "title",
             "in": "laser_reveal", "at": "WORD"},
            {"type": "kpi_ring", "label": "SAVINGS RATE", "value": 42, "value_pct": 42,
             "display_val": "42%", "color": "#10B981", "tilt_3d": _TILT_L, "slot": "a", "at": "WORD"},
            {"type": "bento_card", "title": "REAL YIELD", "value": "10.8%", "delta": "+3.2%",
             "progress": 0.78, "sub": "Net inflation-adjusted return", "tilt_3d": _TILT_R, "slot": "b", "at": "WORD"},
            {"type": "metric_bar", "label": "DEBT RATIO", "value": 15, "max": 100, "suffix": "%",
             "style": "finance", "color": "#F5C648", "slot": "c", "at": "WORD"},
        ],
    },
    # 8. 100-unit matrix tiles grid + Z-sandwiched monumental number + tilted odometer
    "unit_multiplier": {
        "use_for": ["number", "list"], "layout": "chart_focus",
        "bg": "cinema_3d_dark", "preset": "cinema_3d_dark", "atmosphere": "gold_dust",
        "transition": "anamorphic_wipe",
        "items": [
            {"type": "bigtext", "text": "4%", "slot": "back", "z": -1, "color": "#1E293B"},
            {"type": "odometer", "from": 1, "to": 100, "suffix": "%",
             "color": "#F5C648", "tilt_3d": _TILT_L, "slot": "title", "at": "WORD"},
            {"type": "keyword", "text": "TOP 4% WINS", "box": "glass_pill", "slot": "stamp", "at": "WORD"},
            {"type": "tiles", "count": 100, "cols": 10, "highlight": 4,
             "color": "#10B981", "accent": "#F5C648", "slot": "center", "at": "WORD"},
        ],
    },
    # 9. Time-cost clock + tilted odometer on living 3D stage
    "time_cost_clock": {
        "use_for": ["number", "reveal", "object"], "layout": "hero_r",
        "bg": "cinema_3d_dark", "preset": "cinema_3d_dark", "atmosphere": "gold_dust",
        "transition": "rack_dissolve",
        "items": [
            {"type": "clock", "hours": 9, "minutes": 45, "label": "7.5 MONTHS",
             "color": "#F5C648", "slot": "left", "at": "WORD"},
            {"type": "title", "text": "The Real Price Is ~*Time*~", "slot": "title",
             "in": "laser_reveal", "at": "WORD"},
            {"type": "odometer", "from": 0, "to": 1420, "suffix": " hrs",
             "color": "#F5C648", "tilt_3d": _TILT_R, "slot": "stamp", "at": "WORD"},
            {"type": "keyword", "text": "7.5 Months Work", "box": "glass_pill", "slot": "lower", "at": "WORD"},
        ],
    },
    # 10. Multi-decade timeline rail on living 3D ivory stage
    "decade_timeline": {
        "use_for": ["list", "place", "reveal"], "layout": "timeline",
        "bg": "cinema_3d_light", "preset": "cinema_3d_light", "atmosphere": "light_mist",
        "transition": "anamorphic_wipe",
        "items": [
            {"type": "title", "text": "Patience Turns ~*Small*~ Into Huge", "slot": "title",
             "in": "laser_reveal", "at": "WORD"},
            {"type": "timeline", "slot": "band", "color": "#D4AF37", "events": [
                {"year": "YR 01", "label": "Habit Built", "at": "WORD_1"},
                {"year": "YR 05", "label": "Base Formed", "at": "WORD_2"},
                {"year": "YR 10", "label": "Inflection", "at": "WORD_3"},
                {"year": "YR 25", "label": "Freedom", "at": "WORD_4"},
            ]},
        ],
    },
    # 11. Parabolic gold coin flow from wallet to compounding vault with Z-sandwiched backdrop
    "coin_transfer": {
        "use_for": ["object", "reveal", "compare"], "layout": "finance_split",
        "bg": "cinema_3d_dark", "preset": "cinema_3d_dark", "atmosphere": "gold_dust",
        "transition": "zoom_blur",
        "items": [
            {"type": "bigtext", "text": "FLOW", "slot": "back", "z": -1, "color": "#172033"},
            {"type": "odometer", "from": 0, "to": 1500, "prefix": "$", "suffix": "/mo",
             "color": "#F5C648", "tilt_3d": _TILT_L, "slot": "title", "at": "WORD"},
            {"type": "asset", "name": "fn_wallet_cutout", "frame": "clean",
             "slot": "left", "z": 0, "hover_float": True, "label": "Salary", "at": "WORD"},
            {"type": "asset", "name": "fn_vault_door", "frame": "clean",
             "slot": "right", "z": 0, "hover_float": True, "label": "Assets", "at": "WORD"},
            {"type": "fly", "from": "left", "to": "right", "sprite": "coin", "count": 9,
             "arc": 0.28, "color": "#F5C648", "at": "WORD"},
        ],
    },
    # 12. Side-by-side 3D tilted Emerald vs Crimson path cards
    "compare_paths": {
        "use_for": ["compare"], "layout": "compare_cards",
        "bg": "cinema_3d_dark", "preset": "cinema_3d_dark", "atmosphere": "cinema_bokeh",
        "transition": "anamorphic_wipe",
        "items": [
            {"type": "title", "text": "Same Salary, ~*Two*~ Futures", "slot": "title",
             "in": "laser_reveal", "at": "WORD"},
            {"type": "bento_card", "title": "OWNERSHIP PATH", "value": "$1.42M", "delta": "+10.2%/yr",
             "progress": 0.88, "sub": "Automated equity compounding", "color": "#10B981",
             "tilt_3d": _TILT_L, "slot": "left", "at": "WORD"},
            {"type": "bento_card", "title": "EMI TREADMILL", "value": "$48K", "delta": "-4.1%/yr",
             "progress": 0.22, "sub": "Depreciating buys + high APR", "color": "#EF4444",
             "tilt_3d": _TILT_R, "slot": "right", "at": "WORD"},
            {"type": "keyword", "text": "29x Wealth Gap", "box": "glass_pill", "slot": "label", "at": "WORD"},
        ],
    },
    # 13. Hovering credit card slashed by crimson X on living 3D stage
    "trap_rejected": {
        "use_for": ["reveal", "object", "hook"], "layout": "hero",
        "bg": "cinema_3d_dark", "preset": "cinema_3d_dark", "atmosphere": "gold_dust",
        "transition": "zoom_blur",
        "items": [
            {"type": "title", "text": "Minimum Payments Are a ~*Trap*~", "slot": "title",
             "in": "laser_reveal", "at": "WORD"},
            {"type": "keyword", "text": "24.9% APR", "box": "glass_pill", "slot": "label", "at": "WORD"},
            {"type": "asset", "name": "fn_credit_card", "frame": "cinema_blend",
             "slot": "right", "z": 0, "enter": "blur_focus", "hover_float": True, "at": "WORD"},
            {"type": "cross", "slot": "right", "color": "#EF4444", "z": 5, "at": "WORD_2"},
        ],
    },
    # 14. Closing cinematic manifesto + 3D tilted pie allocation
    "wealth_verdict": {
        "use_for": ["quote", "outro"], "layout": "quote",
        "bg": "cinema_3d_dark", "preset": "cinema_3d_dark", "atmosphere": "gold_dust",
        "transition": "anamorphic_wipe",
        "items": [
            {"type": "keyword", "text": "OWN ASSETS PROTECT TIME COMPOUND QUIETLY",
             "box": "manifesto_stack", "slot": "title", "at": "WORD"},
            {"type": "pie", "pct": 72, "label": "COMPOUNDING", "color": "#10B981",
             "tilt_3d": _TILT_R, "slot": "right", "at": "WORD"},
            {"type": "keyword", "text": "Time Beats Timing", "box": "glass_pill", "slot": "label", "at": "WORD"},
        ],
    },
    # 15. Living 3D warm ivory ledger + hovering banknote stack
    "historical_ledger": {
        "use_for": ["place", "person", "quote"], "layout": "finance_split",
        "bg": "cinema_3d_light", "preset": "cinema_3d_light", "atmosphere": "light_mist",
        "transition": "rack_dissolve",
        "items": [
            {"type": "bigtext", "text": "01", "slot": "back", "z": -1, "color": "#E5DDD0"},
            {"type": "title", "text": "Track Where ~*Money*~ Goes", "slot": "title",
             "in": "laser_reveal", "at": "WORD"},
            {"type": "asset", "name": "fn_tax_document", "frame": "cinema_blend",
             "slot": "left", "z": 0, "enter": "blur_focus", "hover_float": True, "at": "WORD"},
            {"type": "asset", "name": "fn_banknote_stack", "frame": "cinema_blend",
             "slot": "right", "z": 0, "enter": "blur_focus", "hover_float": True, "at": "WORD"},
        ],
    },
    # 16. 2-asset floating comparison on living 3D warm ivory stage
    "compare_assets": {
        "use_for": ["compare", "object"], "layout": "compare_cards",
        "bg": "cinema_3d_light", "preset": "cinema_3d_light", "atmosphere": "light_mist",
        "transition": "rack_dissolve",
        "items": [
            {"type": "title", "text": "What ~*Builds*~ vs What Drains", "slot": "title",
             "in": "laser_reveal", "at": "WORD"},
            {"type": "asset", "name": "fn_house_asset", "frame": "clean",
             "label": "Asset", "slot": "left", "z": 0, "hover_float": True, "at": "WORD"},
            {"type": "asset", "name": "fn_credit_card", "frame": "clean",
             "label": "Debt Drain", "slot": "right", "z": 0, "hover_float": True, "at": "WORD"},
            {"type": "keyword", "text": "Build Real Equity", "box": "glass_pill", "slot": "label", "at": "WORD"},
        ],
    },
    # 17. Deep Story Mode: Full-bleed 2D narrative scene (crowded commute with grey silhouettes)
    "story_commute_grind": {
        "use_for": ["person", "place", "hook"], "layout": "clean",
        "bg": "cinema_3d_dark", "preset": "cinema_3d_dark", "atmosphere": "cinema_bokeh",
        "items": [],
    },
    # 18. Deep Story Mode: Day/night office desk pressure with binder stack & laptop
    "story_desk_pressure": {
        "use_for": ["person", "reveal"], "layout": "clean",
        "bg": "cinema_3d_dark", "preset": "cinema_3d_dark", "atmosphere": "cinema_bokeh",
        "items": [],
    },
    # 19. Deep Story Mode: 2D rack-focus between framed family photo & EMI laptop stakes
    "story_rack_focus_stakes": {
        "use_for": ["reveal", "number", "person"], "layout": "clean",
        "bg": "cinema_3d_dark", "preset": "cinema_3d_dark", "atmosphere": "gold_dust",
        "items": [],
    },
    # 20. Deep Story Mode: Glass cabin pause / OTS boss confrontation
    "story_confrontation": {
        "use_for": ["person", "quote", "outro"], "layout": "clean",
        "bg": "cinema_3d_dark", "preset": "cinema_3d_dark", "atmosphere": "gold_dust",
        "items": [],
    },
}

EXAMPLES = [f"{k}: RECIPES['{k}'] ({', '.join(v['use_for'])})" for k, v in RECIPES.items()]

# ---- asset plan: rapid instant 2D cartoon assets for explainers + full-bleed 2D story scenes ----------
BEAT_S = 1.0
MIX = {"scene": 0.30, "asset": 0.50, "reuse": 0.05, "text": 0.15}

MENU = {
    "scene": [
        "High-detail 2D cel-shaded narrative scene: protagonist at an emotional evening threshold or doorway, warm interior glow contrasting cool night exterior, rich layered architectural texture and personal props tailored strictly to the script",
        "High-detail 2D cel-shaded narrative scene: protagonist navigating a richly detailed crowded commute or public street while surrounding bystanders simplify to muted neutral-grey silhouettes so the colored hero stands out",
        "High-detail 2D cel-shaded narrative scene: protagonist working or planning at a richly detailed desk or workspace with textured wood grain, warm lamp pool, personal props, and a wide window showing detailed day/night skyline depth",
        "High-detail 2D cel-shaded narrative POV scene with shallow-depth rack focus linking foreground financial obligations (bills, ledger, or screen) to human personal stakes in the background depth plane",
        "High-detail 2D cel-shaded narrative scene: protagonist pausing nervously before an architectural glass or wooden doorway with crisp reflections and layered interior depth",
        "High-detail 2D cel-shaded over-the-shoulder confrontation or negotiation scene across a polished desk against expansive sunlit windows, characters and attire derived strictly from the script",
        "Clean 2D cel-shaded editorial backdrop on midnight slate studio grid with generous negative space for mixed Nano Banana cutouts and animated charts",
        "Clean 2D cel-shaded editorial backdrop on warm cream paper stage with clean split visual metaphor floor",
    ],
    "asset": [
        "2D cel-shaded cartoon gold coin with embossed rim and crisp 3.5px charcoal ink outline, no people",
        "2D cel-shaded cartoon tied stack of emerald green banknotes with gold band, isometric 3/4 view, no people",
        "2D cel-shaded cartoon dark leather wallet opening cleanly with cash peeking out, no people",
        "2D cel-shaded cartoon matte-black credit card with gold chip and red warning stripe, zero readable numbers, no people",
        "2D cel-shaded cartoon slate calculator with emerald equals button, blank screen, no people",
        "2D cel-shaded cartoon cream piggy bank with gold coin slot, crisp ink outline, no people",
        "2D cel-shaded cartoon minimalist modern house with emerald illuminated window, no people",
        "2D cel-shaded cartoon heavy circular steel bank vault door with gold dial, no people",
        "2D cel-shaded cartoon cream financial ledger sheet with bar lines and red corner seal, zero gibberish text, no people",
        "2D cel-shaded cartoon glass and brass hourglass draining golden sand, no people",
        "2D cel-shaded cartoon silver open laptop displaying clean simple bar blocks, zero gibberish text, no people",
        "2D cel-shaded cartoon script-matched everyday prop or symbolic financial object with crisp 3.5px charcoal ink contour, no people",
    ],
}

ACCENTS = [
    "bullion gold #F5B700 accent",
    "emerald green #22C55E accent",
    "warning crimson #EF4444 accent",
    "cobalt blue #3B82F6 accent",
]

DESIGN = __doc__
