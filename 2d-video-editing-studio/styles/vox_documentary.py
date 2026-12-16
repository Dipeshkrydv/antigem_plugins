# -*- coding: utf-8 -*-
"""Vox / Box Pure 3-Mode 3D Camera Diorama Engine (V5.1 — Psychological Real-World Scale Math).

IDENTITY
  A pure, full-bleed 3D camera parallax diorama documentary engine for `vox` (and its `box` alias).
  Every single 3-4s scene is a living, multi-plane 3D camera world ("making images feel like a real
  cinematic video"): sunlit warm cream-to-teal-gold sky (`white`), obsidian amber-glow night (`dark`),
  or seamless daylight-to-night crossfade (`mix`), anchored onto an automatic perspective land/road
  plane (`ground_plane: "auto"`), layered with drifting volumetric clouds (`z: 0.22`, `h: 0.30`),
  mirror-seamless tiled panoramic mountain/city horizons (`z: 0.40`, `tile_x: True`, `y: 0.78`, `h: 0.60`,
  soft mist ground fade), towering epic architectural monuments (`z: 0.68`, `h: 0.80-0.86`, `y: 0.90`,
  `role: "monument"`, `ground_shadow: True`), swaying road signboards (`z: 0.84`), real-world-scale
  rolling vehicles (`z: 0.96-0.98`, `h: 0.28-0.32`, `y: 0.92`, `role: "vehicle"`, `auto_wheel: True`,
  smooth `move_x`, `bob_px: 1.8`) or off-center Rule-of-Thirds full-waist studio portraits (`z: 1.00`,
  `h: 0.58-0.62`, `y: 1.00`, `x: ±0.24`, `role: "character"`), bokeh foreground foliage framing
  (`z: 1.48`, `h: 0.62`, `y: 0.99`, `blur: 2.6`, `sway_deg: 1.5`), and restrained Z-sandwiched editorial
  years/stats (`bigtext`, `z_plane: "behind"`, `"accent2"` warm gold on dark/mix scenes).

THREE OFFICIAL VOX/BOX 3D DIORAMA MODES (`LOOK_PRESETS`)
  1. `vox_white` (Pure White / Sunlit Daylight — Flagship Reference Look):
     Sunlit warm cream parchment floor (#F4ECD8 / `vox_sky_white`) grading seamlessly into cinema
     teal-gold sky, drifting clouds, mirror-seamless misty horizons, grounded photorealistic landmarks
     and rolling hero vehicles with ambient-occlusion contact shadows, foreground bokeh foliage, crisp
     charcoal (#181614) Z-sandwiched years, and locked `vox_pill` captions.
  2. `vox_dark` (Obsidian Night Cinema Mode):
     Deep cinematic charcoal-obsidian chamber (#0E1117 / `vox_sky_dark`) with warm amber horizon glow,
     drifting night clouds, `match_mode`-lit landmarks and grounded subjects, bokeh foreground framing,
     luminous warm gold (#E8B84B) Z-sandwiched years, and locked `vox_pill` captions.
  3. `vox_mix` (Seamless White <-> Dark 3D Transition Mode):
     Continuous 3D camera glide transitioning seamlessly from sunlit daylight (`white`) through twilight
     into obsidian night (`dark`) via `mix_stops` and `grade: "match_mode"` across every layer.
  4. `vox_linen` (Warm Archival Tone Preset — 3D Diorama Compatible):
     Warm linen ground (#EAE2D3 / `archival_linen`) with locked `vox_pill` captions.

PURE 3D CAMERA DIORAMA RECIPES (8 FULL-BLEED RECIPES, 16:9 + 9:16 VERIFIED)
  Every recipe uses a REAL `diorama_3d: {"mode": ..., "stops": [...], "layers": [...]}` configuration:
  * `diorama_journey_white`  3-stop AE S-curve road journey across sunlit sky, tiled horizon, landmarks, sign, rolling hero & bokeh trees
  * `diorama_journey_dark`   obsidian night 3D camera glide with amber horizon glow, drifting clouds, illuminated landmark & golden year
  * `diorama_mix_reveal`     seamless daylight (`white`) -> twilight -> obsidian night (`dark`) 3D camera reveal with bokeh FG whip tree
  * `diorama_portrait_world` biographical full-world 3D diorama (grounded hero standing before iconic building & skyline — NEVER a floating head!)
  * `diorama_vehicle_drive`  continuous 3D camera road tracking shot with `auto_wheel` spinning wheels, suspension bob & passing landmarks
  * `diorama_industry_scale` milestone/scale 3D push-in with giant Z-sandwiched year/stat towering behind grounded landmark architecture
  * `diorama_compare_pan`    continuous horizontal 3D whip-pan from World A (`x: 0.0`) to World B (`x: 1.3`) along one unified tiled horizon
  * `diorama_finale_orbit`   cinematic 3D yaw orbit + dolly-in (`yaw: -4.0 -> +3.8`, `z: 0.96 -> 1.14`) over monument, legacy hero & glowing year

STRICTLY FORBIDDEN (HARD ARCHITECTURAL BAN)
  NEVER use lone floating cutouts on empty voids, yellow/red geometric circles (`arch_orb`), dotted
  light cones (`light_cone`), floating cropped `paper_fade` rectangles, torn chin/portrait strips,
  flat white `box` captions, clipart vectors, thick cartoon outlines, static frozen frames, or
  paragraph text walls. Every single 3-4s scene MUST be a full-bleed animated 3D camera diorama with
  locked `vox_pill` captions.
"""
from __future__ import annotations

NAME = "vox"
LABEL = "Vox 3D Cinema Diorama"
ALIASES = ["documentary", "vox_documentary", "box", "box_paper", "box_style", "vox_3d", "paper", "collage", "diorama"]

PALETTE = {
    "canvas":  {"hex": "#F4ECD8", "use": "sunlit warm cream parchment floor (#F4ECD8 / vox_sky_white) grading into cinema teal-gold sky"},
    "ink":     {"hex": "#181614", "use": "crisp editorial charcoal ink for minimal Z-sandwiched years and serif headlines (15.6:1)"},
    "muted":   {"hex": "#635B52", "use": "subtle dates, place anchors and archival attributions (5.9:1)"},
    "accent1": {"hex": "#D9483B", "use": "cinema crimson: milestone dates, key emphasis numerals and focal accents"},
    "accent2": {"hex": "#E8B84B", "use": "sunlit cinema gold: dark-mode Z-sandwiched years and active vox_pill caption highlight"},
    "accent3": {"hex": "#2E6F7E", "use": "atmospheric cinema teal: sky horizon harmony and depth accents"},
    "stamp":   {"hex": "#D9483B", "use": "crimson editorial emphasis seals"},
    "string":  {"hex": "#D9483B", "use": "crimson route accents"},
    "panel":   {"hex": "#FBF7EE", "alpha": 240, "use": "luminous parchment surface for vox_pill captions (16.4:1 contrast)"},
    "rule":    "Pure 3-mode 3D camera diorama: vox_white (#F4ECD8 sunlit), vox_dark (#0E1117 obsidian), vox_mix (white->dark live crossfade); locked vox_pill captions; zero flat voids or dummy shapes",
}

# 3 Official Vox/Box 3D Diorama Modes + Archival Linen (ALL locked to caption='vox_pill')
LOOK_PRESETS = {
    "vox_white": {
        "mode": "white",
        "bg_kind": "vox_sky_white",
        "bg": (244, 236, 216),
        "ink": (24, 22, 20),
        "muted": (99, 91, 82),
        "accent": (217, 72, 59),
        "accent2": (232, 184, 75),
        "accent3": (46, 111, 126),
        "stamp_color": (217, 72, 59),
        "string_color": (217, 72, 59),
        "highlighter_color": (232, 184, 75),
        "panel": (251, 247, 238, 240),
        "caption": "vox_pill",
        "asset_frame": "cinema_blend",
        "photo_frame": "clean",
        "seamless_cutouts": True,
        "ground": True,
        "match_bg": True,
        "photo_grade": "",
        "paper": True,
        "vig": 0.0,
    },
    "vox_dark": {
        "mode": "dark",
        "bg_kind": "vox_sky_dark",
        "bg": (14, 17, 23),
        "ink": (244, 241, 234),
        "muted": (156, 163, 178),
        "accent": (217, 72, 59),
        "accent2": (232, 184, 75),
        "accent3": (56, 152, 168),
        "stamp_color": (217, 72, 59),
        "string_color": (232, 184, 75),
        "highlighter_color": (232, 184, 75),
        "panel": (21, 26, 36, 238),
        "caption": "vox_pill",
        "asset_frame": "cinema_blend",
        "photo_frame": "clean",
        "seamless_cutouts": True,
        "ground": True,
        "match_bg": True,
        "photo_grade": "",
        "paper": False,
        "vig": 0.16,
    },
    "vox_mix": {
        "mode": "mix",
        "mix_surfaces": ("vox_sky_white", "vox_sky_dark"),
        "mix_presets": ("vox_white", "vox_dark"),
        "bg_kind": "vox_sky_white",
        "bg": (244, 236, 216),
        "ink": (24, 22, 20),
        "muted": (99, 91, 82),
        "accent": (217, 72, 59),
        "accent2": (232, 184, 75),
        "accent3": (46, 111, 126),
        "stamp_color": (217, 72, 59),
        "string_color": (217, 72, 59),
        "highlighter_color": (232, 184, 75),
        "panel": (251, 247, 238, 240),
        "caption": "vox_pill",
        "asset_frame": "cinema_blend",
        "photo_frame": "clean",
        "seamless_cutouts": True,
        "ground": True,
        "match_bg": True,
        "photo_grade": "",
        "paper": True,
        "vig": 0.0,
    },
    "vox_linen": {
        "mode": "linen",
        "bg_kind": "archival_linen",
        "bg": (234, 226, 211),
        "crumple_base": (234, 226, 211),
        "linen_tone": (213, 205, 194),
        "ink": (22, 18, 14),
        "muted": (99, 91, 82),
        "accent": (200, 64, 56),
        "accent2": (212, 168, 42),
        "accent3": (88, 147, 80),
        "stamp_color": (200, 64, 56),
        "string_color": (200, 64, 56),
        "highlighter_color": (212, 168, 42),
        "panel": (247, 243, 234, 244),
        "caption": "vox_pill",
        "asset_frame": "cinema_blend",
        "photo_frame": "clean",
        "seamless_cutouts": True,
        "ground": True,
        "match_bg": True,
        "photo_grade": "",
        "paper": True,
        "vig": 0.0,
    },
}

TYPE = {
    "title": "serif", "label": "body", "number": "serif", "caption": "caption",
    "max_words": {"title": 4, "label": 3, "keyword": 2, "note": 3},
    "boxes": ["editorial_numeral", "micro_label"],
}

MOTION = {
    "entrances": ["fade", "rise", "slide"],
    "camera": ["diorama_3d", "diorama_pan", "camera_3d_track", "truck_right_dolly", "dolly_in_hero", "hero_orbit_3d"],
    "transitions": ["smooth_zoom", "smooth_glide", "whip_paper", "luma_wipe"],
    "never": ["static_still", "flat_void", "shake", "jitter", "flash", "neon glow", "vhs_glitch", "arch_orb", "light_cone"],
}

_NEG = (
    "no cartoon, no flat clipart, no vector illustration, no thick outline, no comic ink outline, "
    "no plastic CGI gloss, no neon glow, no watermark, no logo, no text, no letters, no numbers, "
    "no UI, no frames, no borders, no drop shadow, no cast shadow, no heavy vignette, "
    "no split screen, no multi-pose lineup, no floating disembodied head, no empty void background"
)

STYLE = {
    "look": {
        # Default flagship mode: vox_white (sunlit warm parchment floor #F4ECD8 -> cinema teal-gold sky)
        "bg": (244, 236, 216), "bg_kind": "vox_sky_white",
        "crumple_base": (244, 236, 216), "linen_tone": (222, 213, 194), "vig": 0.0,
        "ink": (24, 22, 20), "muted": (99, 91, 82),
        "accent": (217, 72, 59), "accent2": (232, 184, 75), "accent3": (46, 111, 126),
        "panel": (251, 247, 238, 240), "stamp_color": (217, 72, 59), "string_color": (217, 72, 59),
        "highlighter_color": (232, 184, 75),
        # Locked sleek cinema pill captions (NEVER ugly white box captions!)
        "caption": "vox_pill",
        # Seamless VFX cinema optical compositing (light-wrap + grounded contact shadow — NEVER feels like a cutout!)
        "asset_frame": "cinema_blend", "photo_frame": "clean",
        "seamless_cutouts": True, "match_bg": True,
        "halftone": None, "photo_halftone": None, "photo_grade": "",
        "print_paper": (251, 247, 238),
        "ground": True, "jitter": False,
        "label_style": "micro_label",
        # Minimal Z-sandwiched editorial typography only — ZERO text walls or cluttered boxes
        "title_box": None, "title_font": "serif", "big_font": "serif", "number_font": "serif",
        "letterbox": 0.0, "grade": "", "grain": 2, "vignette": False,
        "transition": "smooth_zoom",
        "transitions": ["smooth_zoom", "smooth_glide", "whip_paper", "luma_wipe"],
        "camera": "diorama_3d", "paper": True,
        "kicker_prefix": "",
        "boxes": ["editorial_numeral", "micro_label"],
    },
    "prompt": {
        "lock": (
            "ultra-detailed photorealistic 3D diorama matte-painting and editorial documentary photography crafted "
            "for multi-plane 3D camera parallax: authentic physical surface textures (weathered hand-painted patina, "
            "carved sandstone and aged masonry, brushed brass and oxidized metal, natural sunlit botanical foliage, "
            "atmospheric drifting mist and layered mountain or city skyline ridges); clean edge isolation tailored for "
            "depth-layer compositing (horizon, landmark, hero_subject, vehicle, wheel, signboard, fg_tree) with realistic "
            "directional sunlight or moody amber-teal cinema rim light; strictly photorealistic tactile detail across every plane"
        ),
        "clarity": (
            "ONE unmistakable photorealistic architectural landmark, weathered vintage or modern vehicle, full-body "
            "biographical portrait, panoramic mountain or city skyline horizon plane, painted road signpost, or "
            "foreground botanical foliage cluster cleanly composed for genuine multi-plane 3D camera parallax"
        ),
        "medium": (
            "photorealistic 3D diorama matte-painting plane and medium-format editorial documentary photography with "
            "rich weathered real-world textures (carved sandstone, industrial steel, sun-faded paint, metallic patina, "
            "natural botanical leaves and atmospheric haze)"
        ),
        "lighting": (
            "luminous sunlit golden-hour documentary daylight with atmospheric teal-gold sky scatter and crisp "
            "natural surface shading (white mode), OR moody low-key amber practical key light balanced with deep "
            "obsidian-teal cinema rim light (dark mode)"
        ),
        "palette": (
            "sunlit warm cream parchment #F4ECD8 grading into atmospheric cinema teal-gold sky (white mode), OR deep "
            "charcoal-obsidian #0E1117 with warm amber horizon glow (dark mode); disciplined accents in crimson "
            "#D9483B, warm gold #E8B84B, and atmospheric teal #2E6F7E with authentic natural material colours"
        ),
        "camera": {
            "shot": "cinematic multi-plane 3D camera diorama documentary shot",
            "lens": "50mm prime architectural documentary lens",
            "angle": "eye-level straight-on or gentle three-quarter parallax perspective",
            "movement": "smooth 3D camera truck, dolly push-in, and subtle parallax yaw orbit",
        },
        "mood": "timeless, cinematic, tactile, deeply evocative, documentary realism",
        "quality": (
            "ultra-detailed photographic micro-texture (weathered paint flakes, carved stone pores, metallic patina, "
            "crisp organic leaf veins), razor-clean edge isolation for 3D depth layering, zero clipart or cartoon flatness"
        ),
        "negative": _NEG,
        "asset_medium": (
            "ultra-detailed photorealistic isolated single 3D diorama plane or subject (architectural landmark, "
            "weathered vehicle side profile, spoked wheel assembly, rustic road signpost, panoramic mountain or "
            "skyline horizon strip, full-body grounded historical figure, or foreground botanical foliage branch) "
            "photographed in natural directional studio light with authentic physical surface patina, centred with "
            "generous margin on solid flat pure chroma-key magenta #FF00FF filling every background pixel and inner "
            "gap, razor-clean natural silhouette edge with zero white outline and zero magenta spill, single clean "
            "subject ready for 3D parallax extraction"
        ),
    },
}

CENTERED = {
    "diorama_stage", "date_milestone",
    "numeral_collage", "desk_collage", "chart_grid",
}

# EVERY layout below has 100% identical slot keys in 16:9 AND 9:16 and ZERO slot/caption overlaps.
LAYOUTS_16_9 = {
    # Primary full-bleed 3D camera diorama stage (`back` hosts Z-sandwiched giant editorial years behind landmarks)
    "diorama_stage": {
        "back":   (0.06, 0.08, 0.88, 0.56),
        "back2":  (0.00, 0.18, 1.00, 0.59),
        "tag":    (0.06, 0.055, 0.28, 0.095),
        "center": (0.24, 0.19, 0.52, 0.55),
        "l1":     (0.04, 0.54, 0.18, 0.14),
        "r1":     (0.78, 0.54, 0.18, 0.14),
    },
    "date_milestone": {
        "back":  (0.06, 0.08, 0.88, 0.56),
        "title": (0.07, 0.08, 0.38, 0.22),
        "l1":    (0.07, 0.33, 0.38, 0.09),
        "right": (0.48, 0.09, 0.47, 0.64),
    },
    # Core selftest compatibility layouts (not used by any Vox diorama recipe)
    "numeral_collage": {
        "tag":    (0.06, 0.06, 0.40, 0.04),
        "back":   (0.12, 0.10, 0.76, 0.60),
        "center": (0.32, 0.10, 0.36, 0.65),
        "left":   (0.05, 0.46, 0.24, 0.29),
        "right":  (0.71, 0.46, 0.24, 0.29),
        "l1":     (0.04, 0.30, 0.25, 0.10),
        "r1":     (0.71, 0.30, 0.25, 0.10),
    },
    "desk_collage": {
        "title": (0.20, 0.05, 0.60, 0.12),
        "back":  (0.30, 0.17, 0.40, 0.58),
        "a":     (0.03, 0.20, 0.26, 0.34),
        "d":     (0.05, 0.56, 0.24, 0.195),
        "b":     (0.34, 0.20, 0.32, 0.555),
        "c":     (0.71, 0.20, 0.26, 0.34),
        "e":     (0.71, 0.56, 0.26, 0.195),
    },
    "chart_grid": {
        "tag":   (0.07, 0.055, 0.44, 0.042),
        "title": (0.07, 0.108, 0.86, 0.165),
        "band":  (0.07, 0.30, 0.86, 0.45),
    },
}

LAYOUTS_9_16 = {
    "diorama_stage": {
        "back":   (0.06, 0.08, 0.88, 0.44),
        "back2":  (0.00, 0.16, 1.00, 0.53),
        "tag":    (0.07, 0.06, 0.86, 0.065),
        "center": (0.08, 0.15, 0.84, 0.41),
        "l1":     (0.05, 0.585, 0.42, 0.085),
        "r1":     (0.53, 0.585, 0.42, 0.085),
    },
    "date_milestone": {
        "back":  (0.06, 0.08, 0.88, 0.44),
        "title": (0.07, 0.065, 0.86, 0.11),
        "right": (0.08, 0.195, 0.84, 0.38),
        "l1":    (0.12, 0.595, 0.76, 0.075),
    },
    "numeral_collage": {
        "tag":    (0.07, 0.06, 0.86, 0.032),
        "back":   (0.04, 0.10, 0.92, 0.34),
        "center": (0.18, 0.105, 0.64, 0.35),
        "left":   (0.04, 0.47, 0.44, 0.14),
        "right":  (0.52, 0.47, 0.44, 0.14),
        "l1":     (0.04, 0.622, 0.44, 0.062),
        "r1":     (0.52, 0.622, 0.44, 0.062),
    },
    "desk_collage": {
        "title": (0.05, 0.065, 0.90, 0.105),
        "back":  (0.16, 0.18, 0.68, 0.44),
        "a":     (0.04, 0.185, 0.44, 0.16),
        "b":     (0.52, 0.185, 0.44, 0.16),
        "c":     (0.04, 0.36, 0.44, 0.16),
        "d":     (0.52, 0.36, 0.44, 0.16),
        "e":     (0.18, 0.535, 0.64, 0.145),
    },
    "chart_grid": {
        "tag":   (0.07, 0.06, 0.86, 0.032),
        "title": (0.07, 0.102, 0.86, 0.14),
        "band":  (0.07, 0.265, 0.86, 0.415),
    },
}

# 8 PURE FULL-BLEED 3D CAMERA DIORAMA RECIPES (EVERY SINGLE ONE uses real `diorama_3d` with `ground_plane: "auto"`, `mode`, `stops`, `layers`)
# Psychological Real-World Scale Hierarchy: towering monuments (h 0.80-0.86), realistic grounded vehicles (h 0.28-0.32),
# flush off-center Rule-of-Thirds portraits (y 1.00, h 0.58-0.62, x ±0.24), wide panoramic horizons (y 0.78, h 0.60).
# Covers ALL 10 USE_FOR_TAGS: hook, number, compare, list, person, place, object, reveal, quote, outro
RECIPES = {
    # 1. Sunlit White-Mode 3-Stop Horizontal AE S-Curve Road Journey (Agra / Himalayas / 2026 Gold Standard)
    "diorama_journey_white": {
        "use_for": ["hook", "place", "object"],
        "layout": "diorama_stage",
        "bg": "vox_sky_white",
        "preset": "vox_white",
        "camera": "diorama_3d",
        "diorama_3d": {
            "mode": "white",
            "ground_plane": "auto",
            "horizon_y": 0.74,
            "stops": [
                {"at": "WORD_1", "x": 0.00, "z": 0.98, "hold_s": 0.50, "ease": "ae_ease"},
                {"at": "WORD_2", "x": 0.65, "z": 1.04, "hold_s": 0.45, "ease": "ae_ease"},
                {"at": "WORD_3", "x": 1.30, "z": 1.10, "hold_s": 0.55, "ease": "ae_ease"},
            ],
            "layers": [
                {"src": "procedural_clouds", "z": 0.22, "y": 0.22, "h": 0.30, "drift_vx": 0.024},
                {"src": "DIORAMA_HORIZON", "z": 0.40, "x": 0.0, "y": 0.78, "h": 0.60, "tile_x": True, "ground_fade": True},
                {"src": "DIORAMA_LANDMARK_1", "z": 0.68, "x": 0.12, "y": 0.90, "h": 0.82, "role": "monument", "ground_shadow": True},
                {"src": "DIORAMA_LANDMARK_2", "z": 0.68, "x": 1.24, "y": 0.90, "h": 0.84, "role": "monument", "ground_shadow": True},
                {"src": "DIORAMA_SIGN", "z": 0.84, "x": 0.66, "y": 0.91, "h": 0.26, "ground_shadow": True, "sway_deg": 0.8},
                {
                    "src": "HERO_VEHICLE",
                    "z": 0.98,
                    "x": "track",
                    "y": 0.92,
                    "h": 0.30,
                    "role": "vehicle",
                    "hero": True,
                    "ground_shadow": True,
                    "auto_wheel": True,
                    "move_x": 0.14,
                    "bob_px": 1.8,
                    "bob_hz": 3.2,
                    "children": [
                        {"src": "HERO_WHEEL", "rx": -0.27, "ry": 0.34, "h_rel": 0.28, "spin_dps": "auto_wheel"},
                        {"src": "HERO_WHEEL", "rx": 0.27, "ry": 0.34, "h_rel": 0.28, "spin_dps": "auto_wheel"},
                    ],
                },
                {"src": "FG_TREE_FOLIAGE", "z": 1.48, "x": 0.96, "y": 0.99, "h": 0.62, "sway_deg": 1.5, "blur": 2.6},
            ],
        },
        "items": [
            {"type": "bigtext", "text": "1960", "font": "serif", "slot": "back", "z_plane": "behind", "world_x": 0.65, "at": "WORD"},
        ],
    },

    # 2. Obsidian Night Dark-Mode 3D Camera Glide with Amber Horizon Glow & Golden Z-Sandwiched Year
    "diorama_journey_dark": {
        "use_for": ["hook", "reveal", "place"],
        "layout": "diorama_stage",
        "bg": "vox_sky_dark",
        "preset": "vox_dark",
        "camera": "diorama_3d",
        "diorama_3d": {
            "mode": "dark",
            "ground_plane": "auto",
            "horizon_y": 0.74,
            "match_mode": True,
            "stops": [
                {"at": "WORD_1", "x": 0.00, "z": 0.96, "yaw": -1.6, "hold_s": 0.45, "ease": "ae_ease"},
                {"at": "WORD_2", "x": 0.58, "z": 1.05, "yaw": 0.0, "hold_s": 0.40, "ease": "ae_ease"},
                {"at": "WORD_3", "x": 1.12, "z": 1.12, "yaw": 1.8, "hold_s": 0.50, "ease": "ae_ease"},
            ],
            "layers": [
                {"src": "procedural_clouds", "z": 0.22, "y": 0.22, "h": 0.30, "drift_vx": 0.020},
                {"src": "DIORAMA_NIGHT_HORIZON", "z": 0.40, "x": 0.0, "y": 0.78, "h": 0.60, "tile_x": True, "ground_fade": True, "grade": "match_mode"},
                {"src": "DIORAMA_DARK_LANDMARK", "z": 0.68, "x": 0.60, "y": 0.90, "h": 0.84, "role": "monument", "ground_shadow": True, "grade": "match_mode"},
                {
                    "src": "HERO_DARK_SUBJECT",
                    "z": 0.96,
                    "x": "track",
                    "y": 0.92,
                    "h": 0.30,
                    "role": "vehicle",
                    "hero": True,
                    "ground_shadow": True,
                    "auto_wheel": True,
                    "move_x": 0.14,
                    "bob_px": 1.8,
                    "bob_hz": 3.0,
                    "grade": "match_mode",
                },
                {"src": "FG_TREE_FOLIAGE", "z": 1.48, "x": 0.92, "y": 0.99, "h": 0.62, "sway_deg": 1.5, "blur": 2.6, "grade": "match_mode"},
            ],
        },
        "items": [
            {"type": "bigtext", "text": "1974", "font": "serif", "color": "accent2", "slot": "back", "z_plane": "behind", "world_x": 0.60, "at": "WORD"},
        ],
    },

    # 3. Seamless Daylight (White) -> Twilight -> Obsidian Night (Dark) 3D Camera Reveal
    "diorama_mix_reveal": {
        "use_for": ["reveal", "compare", "hook"],
        "layout": "diorama_stage",
        "bg": "vox_sky_white",
        "bg_to": "vox_sky_dark",
        "preset": "vox_mix",
        "camera": "diorama_3d",
        "diorama_3d": {
            "mode": "mix",
            "ground_plane": "auto",
            "horizon_y": 0.74,
            "match_mode": True,
            "mix_stops": [
                {"t": 0.0, "mode": "white"},
                {"t": 0.48, "mode": "mix"},
                {"t": 0.86, "mode": "dark"},
            ],
            "stops": [
                {"at": "WORD_1", "x": 0.00, "z": 0.97, "hold_s": 0.45, "ease": "ae_ease"},
                {"at": "WORD_2", "x": 0.68, "z": 1.04, "hold_s": 0.35, "ease": "ae_ease"},
                {"at": "WORD_3", "x": 1.28, "z": 1.11, "hold_s": 0.50, "ease": "ae_ease"},
            ],
            "layers": [
                {"src": "procedural_clouds", "z": 0.22, "y": 0.22, "h": 0.30, "drift_vx": 0.026},
                {"src": "DIORAMA_HORIZON", "z": 0.40, "x": 0.0, "y": 0.78, "h": 0.60, "tile_x": True, "ground_fade": True, "grade": "match_mode"},
                {"src": "DIORAMA_LANDMARK_DAY", "z": 0.68, "x": 0.06, "y": 0.90, "h": 0.82, "role": "monument", "ground_shadow": True, "grade": "match_mode"},
                {"src": "DIORAMA_LANDMARK_NIGHT", "z": 0.68, "x": 1.26, "y": 0.90, "h": 0.85, "role": "monument", "ground_shadow": True, "grade": "match_mode"},
                {
                    "src": "HERO_SUBJECT",
                    "z": 0.98,
                    "x": "track",
                    "y": 0.92,
                    "h": 0.30,
                    "role": "vehicle",
                    "hero": True,
                    "ground_shadow": True,
                    "auto_wheel": True,
                    "move_x": 0.14,
                    "bob_px": 1.8,
                    "bob_hz": 3.0,
                    "grade": "match_mode",
                },
                {"src": "FG_WHIP_TREE", "z": 1.48, "x": 0.66, "y": 0.99, "h": 0.62, "sway_deg": 1.5, "blur": 2.6, "grade": "match_mode"},
            ],
        },
        "items": [
            {"type": "bigtext", "text": "1991", "font": "serif", "color": "accent2", "slot": "back", "z_plane": "behind", "world_x": 1.26, "at": "WORD"},
        ],
    },

    # 4. Biographical Full-World 3D Diorama (Off-Center Rule-of-Thirds Flush Portrait before Towering Monument!)
    "diorama_portrait_world": {
        "use_for": ["person", "quote"],
        "layout": "diorama_stage",
        "bg": "vox_sky_white",
        "preset": "vox_white",
        "camera": "diorama_3d",
        "diorama_3d": {
            "mode": "white",
            "ground_plane": "auto",
            "horizon_y": 0.74,
            "stops": [
                {"t": 0.0, "x": -0.05, "z": 0.97, "yaw": -1.8, "ease": "in_out_cubic"},
                {"t": 1.0, "x": 0.05, "z": 1.08, "yaw": 1.8, "ease": "in_out_cubic"},
            ],
            "layers": [
                {"src": "procedural_clouds", "z": 0.22, "y": 0.22, "h": 0.30, "drift_vx": 0.018},
                {"src": "DIORAMA_SKYLINE", "z": 0.40, "x": 0.0, "y": 0.78, "h": 0.60, "tile_x": True, "ground_fade": True},
                {"src": "DIORAMA_ICONIC_BUILDING", "z": 0.68, "x": -0.06, "y": 0.90, "h": 0.84, "role": "monument", "ground_shadow": True},
                {"src": "HERO_PORTRAIT_FULL", "z": 1.00, "x": 0.24, "y": 1.00, "h": 0.60, "role": "character", "hero": True, "ground_shadow": True, "grade": "match_mode"},
                {"src": "FG_TREE_FOLIAGE", "z": 1.48, "x": -0.46, "y": 0.99, "h": 0.62, "sway_deg": 1.5, "blur": 2.6},
            ],
        },
        "items": [
            {"type": "bigtext", "text": "1991", "font": "serif", "slot": "back", "z_plane": "behind", "world_x": 0.0, "at": "WORD"},
        ],
    },

    # 5. Innovation / Vehicle Full-Road 3D Camera Tracking Shot (Real-World Scale Vehicle + Spinning Wheels + Towering Landmarks)
    "diorama_vehicle_drive": {
        "use_for": ["object", "list"],
        "layout": "diorama_stage",
        "bg": "vox_sky_white",
        "preset": "vox_white",
        "camera": "diorama_3d",
        "diorama_3d": {
            "mode": "white",
            "ground_plane": "auto",
            "horizon_y": 0.74,
            "stops": [
                {"at": "WORD_1", "x": 0.00, "z": 0.99, "hold_s": 0.30, "ease": "ae_ease"},
                {"at": "WORD_2", "x": 0.72, "z": 1.03, "hold_s": 0.25, "ease": "ae_ease"},
                {"at": "WORD_3", "x": 1.44, "z": 1.08, "hold_s": 0.35, "ease": "ae_ease"},
            ],
            "layers": [
                {"src": "procedural_clouds", "z": 0.22, "y": 0.22, "h": 0.30, "drift_vx": 0.030},
                {"src": "DIORAMA_HORIZON", "z": 0.40, "x": 0.0, "y": 0.78, "h": 0.60, "tile_x": True, "ground_fade": True},
                {"src": "DIORAMA_FACTORY_LANDMARK", "z": 0.68, "x": 0.30, "y": 0.90, "h": 0.82, "role": "monument", "ground_shadow": True},
                {"src": "DIORAMA_CITY_LANDMARK", "z": 0.68, "x": 1.38, "y": 0.90, "h": 0.85, "role": "monument", "ground_shadow": True},
                {"src": "DIORAMA_SIGN", "z": 0.84, "x": 0.82, "y": 0.91, "h": 0.26, "ground_shadow": True, "sway_deg": 0.7},
                {
                    "src": "HERO_VEHICLE",
                    "z": 0.98,
                    "x": "track",
                    "y": 0.92,
                    "h": 0.30,
                    "role": "vehicle",
                    "hero": True,
                    "ground_shadow": True,
                    "auto_wheel": True,
                    "move_x": 0.16,
                    "bob_px": 1.8,
                    "bob_hz": 3.2,
                    "children": [
                        {"src": "HERO_WHEEL", "rx": -0.28, "ry": 0.34, "h_rel": 0.28, "spin_dps": "auto_wheel"},
                        {"src": "HERO_WHEEL", "rx": 0.28, "ry": 0.34, "h_rel": 0.28, "spin_dps": "auto_wheel"},
                    ],
                },
                {"src": "FG_TREE_FOLIAGE", "z": 1.48, "x": 0.46, "y": 0.99, "h": 0.62, "sway_deg": 1.5, "blur": 2.6},
                {"src": "FG_TREE_FOLIAGE", "z": 1.48, "x": 1.18, "y": 0.99, "h": 0.62, "sway_deg": 1.5, "blur": 2.6},
            ],
        },
        "items": [
            {"type": "bigtext", "text": "2008", "font": "serif", "slot": "back", "z_plane": "behind", "world_x": 0.72, "at": "WORD"},
        ],
    },

    # 6. Milestone / Industry Scale 3D Diorama (Giant Z-Sandwiched Year/Stat Towering Behind Grounded Monumental Architecture)
    "diorama_industry_scale": {
        "use_for": ["number"],
        "layout": "diorama_stage",
        "bg": "vox_sky_white",
        "preset": "vox_white",
        "camera": "diorama_3d",
        "diorama_3d": {
            "mode": "white",
            "ground_plane": "auto",
            "horizon_y": 0.74,
            "stops": [
                {"t": 0.0, "x": -0.06, "z": 0.96, "yaw": -2.0, "ease": "in_out_cubic"},
                {"t": 1.0, "x": 0.06, "z": 1.10, "yaw": 1.6, "ease": "in_out_cubic"},
            ],
            "layers": [
                {"src": "procedural_clouds", "z": 0.22, "y": 0.22, "h": 0.30, "drift_vx": 0.022},
                {"src": "DIORAMA_SKYLINE", "z": 0.40, "x": 0.0, "y": 0.78, "h": 0.60, "tile_x": True, "ground_fade": True},
                {"src": "DIORAMA_INDUSTRY_LANDMARK", "z": 0.68, "x": 0.00, "y": 0.90, "h": 0.86, "role": "monument", "hero": True, "ground_shadow": True},
                {"src": "FG_TREE_FOLIAGE", "z": 1.48, "x": 0.46, "y": 0.99, "h": 0.62, "sway_deg": 1.5, "blur": 2.6},
            ],
        },
        "items": [
            {"type": "bigtext", "text": "1962", "font": "serif", "color": "accent", "slot": "back", "z_plane": "behind", "world_x": 0.0, "at": "WORD"},
        ],
    },

    # 7. Continuous Horizontal 3D Whip-Pan Compare (World A x=0.0 -> Bokeh Transition Tree -> World B x=1.3)
    "diorama_compare_pan": {
        "use_for": ["compare"],
        "layout": "diorama_stage",
        "bg": "vox_sky_white",
        "preset": "vox_white",
        "camera": "diorama_3d",
        "diorama_3d": {
            "mode": "white",
            "ground_plane": "auto",
            "horizon_y": 0.74,
            "stops": [
                {"at": "WORD_1", "x": 0.00, "z": 1.00, "hold_s": 0.65, "ease": "ae_ease"},
                {"at": "WORD_2", "x": 1.30, "z": 1.04, "hold_s": 0.65, "ease": "ae_ease"},
            ],
            "layers": [
                {"src": "procedural_clouds", "z": 0.22, "y": 0.22, "h": 0.30, "drift_vx": 0.024},
                {"src": "DIORAMA_UNIFIED_HORIZON", "z": 0.40, "x": 0.0, "y": 0.78, "h": 0.60, "tile_x": True, "ground_fade": True},
                {"src": "DIORAMA_WORLD_A", "z": 0.68, "x": 0.00, "y": 0.90, "h": 0.82, "role": "monument", "ground_shadow": True},
                {"src": "DIORAMA_SIGN_A", "z": 0.84, "x": -0.26, "y": 0.91, "h": 0.26, "ground_shadow": True, "sway_deg": 0.7},
                {"src": "DIORAMA_WORLD_B", "z": 0.68, "x": 1.30, "y": 0.90, "h": 0.84, "role": "monument", "ground_shadow": True},
                {"src": "DIORAMA_SIGN_B", "z": 0.84, "x": 1.04, "y": 0.91, "h": 0.26, "ground_shadow": True, "sway_deg": 0.7},
                {"src": "FG_TRANSITION_TREE", "z": 1.48, "x": 0.65, "y": 0.99, "h": 0.62, "sway_deg": 1.5, "blur": 2.6},
            ],
        },
        "items": [
            {"type": "bigtext", "text": "THEN", "font": "serif", "slot": "back", "z_plane": "behind", "world_x": 0.00, "at": "WORD_1"},
        ],
    },

    # 8. Finale 3D Yaw Orbit + Dolly-In (yaw -4.0 -> +3.8, z 0.96 -> 1.14) over Towering Monument, Flush Legacy Portrait & Luminous Year
    "diorama_finale_orbit": {
        "use_for": ["outro"],
        "layout": "diorama_stage",
        "bg": "vox_sky_dark",
        "preset": "vox_dark",
        "camera": "diorama_3d",
        "diorama_3d": {
            "mode": "dark",
            "ground_plane": "auto",
            "horizon_y": 0.74,
            "match_mode": True,
            "stops": [
                {"t": 0.0, "x": -0.04, "z": 0.96, "yaw": -4.0, "pitch": 0.8, "ease": "in_out_cubic"},
                {"t": 1.0, "x": 0.04, "z": 1.14, "yaw": 3.8, "pitch": -0.6, "ease": "in_out_cubic"},
            ],
            "layers": [
                {"src": "procedural_clouds", "z": 0.22, "y": 0.22, "h": 0.30, "drift_vx": 0.018},
                {"src": "DIORAMA_FINALE_HORIZON", "z": 0.40, "x": 0.0, "y": 0.78, "h": 0.60, "tile_x": True, "ground_fade": True, "grade": "match_mode"},
                {"src": "DIORAMA_MONUMENT_HERO", "z": 0.68, "x": -0.04, "y": 0.90, "h": 0.85, "role": "monument", "ground_shadow": True, "grade": "match_mode"},
                {"src": "HERO_LEGACY_SUBJECT", "z": 1.00, "x": 0.24, "y": 1.00, "h": 0.60, "role": "character", "hero": True, "ground_shadow": True, "grade": "match_mode"},
                {"src": "FG_TREE_FOLIAGE", "z": 1.48, "x": -0.46, "y": 0.99, "h": 0.62, "sway_deg": 1.5, "blur": 2.6, "grade": "match_mode"},
            ],
        },
        "items": [
            {"type": "bigtext", "text": "2026", "font": "serif", "color": "accent2", "slot": "back", "z_plane": "behind", "world_x": 0.0, "at": "WORD"},
        ],
    },
}

EXAMPLES = [f"{k}: RECIPES['{k}'] ({', '.join(v['use_for'])})" for k, v in RECIPES.items()]

# ---- asset plan: pure multi-plane photorealistic 3D camera diorama layers -------------------------------
BEAT_S = 1.4
MIX = {"scene": 0.35, "asset": 0.55, "reuse": 0.05, "text": 0.05}
MENU = {
    "scene": [
        "panoramic snow-capped mountain ridge or historic city skyline horizon matte-painting plane for 3D parallax",
        "sunlit golden-hour heritage avenue and monumental civic architecture horizon for 3D diorama",
        "moody obsidian-teal dusk industrial skyline and illuminated towers for dark-mode 3D diorama",
        "sweeping coastal harbor and bridge horizon matte-painting strip designed for seamless horizontal tiling",
    ],
    "asset": [
        "photorealistic weathered vintage or modern hero vehicle side profile with authentic patina, isolated on magenta",
        "photorealistic carved sandstone architectural landmark, headquarters facade, or steel plant, isolated on magenta, no people",
        "photorealistic full-body grounded biographical hero figure standing naturally, isolated on magenta",
        "photorealistic weathered metal road signboard post on clean wooden pole, isolated on magenta, no people",
        "photorealistic foreground botanical tree branch or tropical foliage cluster for bokeh 3D parallax, isolated on magenta",
        "photorealistic detailed spoked wheel or alloy wheel assembly for auto_wheel rotation, isolated on magenta, no people",
    ],
}
ACCENTS = [
    "cinema crimson #D9483B accent",
    "sunlit warm gold #E8B84B accent",
    "atmospheric cinema teal #2E6F7E accent",
]

DESIGN = __doc__
