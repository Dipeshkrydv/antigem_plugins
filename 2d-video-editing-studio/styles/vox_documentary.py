# -*- coding: utf-8 -*-
"""Vox 3D Cinema Diorama — photorealistic multi-plane documentary & cinema collage engine (V4.1).

IDENTITY
  A feature-grade 3D camera parallax diorama and editorial documentary cinema engine for `vox`.
  Ultra-detailed photorealistic Nano Banana 3 architectural landmarks, weathered vintage vehicles,
  misty mountain horizons, painted road signboards, and botanical foliage are composited in genuine multi-plane
  3D depth with realistic grounded contact shadows (ZERO ugly thick cartoon outlines!) and restrained minimal
  typography (clean dates like `1960`, diegetic road signboards like `बंबई` / `दिल्ली` / `आगरा`, or 1-3 word
  anchors — NEVER paragraph walls or cluttered boxes!).

THREE OFFICIAL VOX VISUAL MODES (`LOOK_PRESETS`)
  1. `vox_white` (Pure White / Light Mode — Flagship Reference Look):
     Luminous sunlit warm cream parchment floor (#F4ECD8 / `vox_sky_white`) grading seamlessly into cinema
     teal-gold sky, drifting clouds, misty snow-capped mountains, photorealistic Nano Banana 3 landmark &
     vehicle cutouts with realistic ground shadows, foreground foliage parallax, and crisp dark charcoal
     (#181614) minimal dates and diegetic road signboards.
  2. `vox_dark` (Dark Mode):
     Deep cinematic charcoal-obsidian canvas (#0E1117 / `vox_sky_dark`), moody amber/teal cinema lighting,
     photorealistic cutouts with grounded contact shadows, warm off-white (#F4F1EA) minimal dates/labels,
     and crimson (#D9483B) / warm gold (#E8B84B) accents.
  3. `vox_mix` (Dark + White Mix):
     Alternates seamlessly between luminous warm parchment (`vox_sky_white` #F4ECD8) and deep obsidian
     chambers (`vox_sky_dark` #0E1117) across story beats for high emotional and visual contrast.
  4. `vox_linen` (Classic Archival Linen — Preserved):
     Warm archival linen paper (#EAE2D3 / `archival_linen`) with `+` registration marks, silver-gelatin B&W
     torn photography, selective-color `vox_cutout` crimson-rimmed heroes, and `kraft_tape` spreads.

SIGNATURE MOVES (20 CINEMA DIORAMA & EDITORIAL RECIPES, 16:9 + 9:16 VERIFIED)
  * `diorama_journey_white`  3D camera truck-dolly across sunlit `vox_sky_white`, mountains, landmark, hero vehicle & date
  * `diorama_journey_dark`   3D dolly-in across moody `vox_sky_dark` obsidian sky, amber-teal hero & minimal gold year
  * `diorama_mix_reveal`     light-to-dark `vox_mix` 3D crane reveal with seamless `state_swap` hero transformation
  * `monument_parallax`      3D hero-orbit parallax around photorealistic sandstone monument & foreground foliage
  * `date_milestone_minimal` giant minimal editorial year (`1960`) + single photorealistic landmark/object hero
  * `color_wipe_archive`     smooth archival B&W-to-photorealistic-color `color_wipe` restoration reveal on `vox_linen`
  * `hook_strip_hero`        tilted torn B&W archival strip + selective-color `vox_cutout` hero + crisp serif hook
  * `archive_board`          counter-tilted B&W prints + `photo_popout` + `kraft_tape` + floating crimson numeral
  * `map_assembly`           torn vintage map + `pin`/`rule` + modular `assembly` + `color_wipe` payoff
  * `diorama_pan`            horizon backdrop + 3 photorealistic heroes + minimal `micro_label` row
  * `polaroid_stack`         counter-tilted torn prints bridged by `kraft_tape` + `pull_quote` + crimson `loops`
  * `manifesto_finale`       `paper_fade` horizon + `manifesto_stack` + `state_swap` hero
  * `bar_chart`              clean serif title + textured editorial horizontal bars on `grid`
  * `spline_data`            clean serif title + archival `spline_chart` trend curve
  * `light_cone`             halftone `cone` beam expanding behind hero cutout + minimal title
  * `arch_orb`               editorial crimson `ring` orb behind architectural hero cutout
  * `seesaw_compare`         side-by-side photorealistic cutout pair + minimal `micro_label` anchors + arrow
  * `highlight_sweep`        chisel-tip yellow marker sweep over primary-source quote + archival document
  * `blueprint_breakdown`    technical cyan-navy `blueprint` canvas + patent drafting cutout + spec anchor
  * `framed_portrait`        archival torn portrait + clean `lower_third` + minimal location anchor

AVOID
  thick cartoon sticker outlines on photorealistic cutouts, flat clipart vectors, paragraph text walls,
  forced yellow title boxes, muddy corner vignettes, chunky polka-dot faces, neon cyber glow, cluttered frames.
"""
from __future__ import annotations

NAME = "vox"
LABEL = "Vox 3D Cinema Diorama"
ALIASES = ["documentary", "vox_documentary", "paper", "collage", "diorama"]

PALETTE = {
    "canvas":  {"hex": "#F4ECD8", "use": "sunlit warm cream parchment floor (#F4ECD8 / vox_sky_white) grading into cinema teal-gold sky"},
    "ink":     {"hex": "#181614", "use": "crisp editorial charcoal ink for minimal dates, diegetic signboards and serif headlines (15.6:1)"},
    "muted":   {"hex": "#635B52", "use": "subtle dates, place anchors and archival attributions (5.9:1)"},
    "accent1": {"hex": "#D9483B", "use": "cinema crimson: floating dates, key emphasis numerals, route lines and map pins"},
    "accent2": {"hex": "#E8B84B", "use": "sunlit cinema gold: warm light accents, highlighter sweeps and active caption pill"},
    "accent3": {"hex": "#2E6F7E", "use": "atmospheric cinema teal: sky horizon harmony, charts and depth accents"},
    "stamp":   {"hex": "#D9483B", "use": "crimson editorial emphasis seals and map pins"},
    "string":  {"hex": "#D9483B", "use": "crimson route paths, narrative loops and leader lines"},
    "panel":   {"hex": "#FBF7EE", "alpha": 240, "use": "luminous parchment cards & high-contrast box captions (16.4:1 contrast)"},
    "rule":    "3 official modes: vox_white (#F4ECD8 sunlit diorama), vox_dark (#0E1117 obsidian cinema), vox_mix (light+dark contrast) + vox_linen (#EAE2D3 archival B&W); photorealistic Nano Banana 3 cutouts with grounded shadows and minimal 1-3 word typography",
}

# 3 Official Vox Modes (vox_white, vox_dark, vox_mix) + Classic Archival Linen (vox_linen) & Blueprint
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
        "asset_frame": "clean",
        "photo_frame": "torn",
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
        "asset_frame": "clean",
        "photo_frame": "cinema_plate",
        "photo_grade": "",
        "paper": False,
        "vig": 0.18,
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
        "asset_frame": "clean",
        "photo_frame": "torn",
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
        "asset_frame": "vox_cutout",
        "photo_frame": "torn",
        "photo_grade": "archival_bw",
        "paper": True,
        "vig": 0.0,
    },
    "blueprint": {
        "mode": "blueprint",
        "bg_kind": "blueprint",
        "bg": (16, 46, 78),
        "ink": (242, 248, 255),
        "muted": (148, 196, 235),
        "accent": (232, 184, 75),
        "accent2": (217, 72, 59),
        "accent3": (96, 165, 250),
        "stamp_color": (232, 184, 75),
        "string_color": (148, 196, 235),
        "panel": (14, 36, 62, 238),
        "asset_frame": "clean",
        "photo_frame": "card",
        "photo_grade": "",
        "paper": False,
        "vig": 0.14,
    },
}

TYPE = {
    "title": "serif", "label": "body", "number": "serif", "caption": "caption",
    "max_words": {"title": 5, "label": 3, "keyword": 3, "note": 4},
    "boxes": ["micro_label", "editorial_numeral", "kraft_tape", "pull_quote", "note"],
}

MOTION = {
    "entrances": ["rise", "slide", "snap", "wipe", "fade"],
    "camera": ["truck_right_dolly", "dolly_in_hero", "hero_orbit_3d", "crane_reveal", "pan_spread", "drift"],
    "transitions": ["whip_paper", "paper_slide", "smooth_zoom", "luma_wipe"],
    "never": ["shake", "jitter", "flash", "neon glow", "vhs_glitch"],
}

_NEG = (
    "no cartoon, no flat clipart, no vector illustration, no thick outline, no comic ink outline, "
    "no plastic CGI gloss, no neon glow, no watermark, no logo, no text, no letters, no numbers, "
    "no UI, no frames, no borders, no drop shadow, no cast shadow, no heavy vignette, "
    "no split screen, no multi-pose lineup"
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
        # High-contrast editorial box captions
        "caption": "box",
        # Clean photorealistic cutouts with grounded contact shadows (NO thick cartoon outlines!)
        "asset_frame": "clean", "photo_frame": "torn",
        "halftone": None, "photo_halftone": None, "photo_grade": "",
        "print_paper": (251, 247, 238),
        "ground": False, "jitter": False,
        "label_style": "micro_label",
        # Minimal editorial typography — ZERO forced yellow boxes or cluttered paragraphs
        "title_box": None, "title_font": "serif", "big_font": "serif", "number_font": "serif",
        "letterbox": 0.0, "grade": "", "grain": 2, "vignette": False,
        "transition": "whip_paper",
        "transitions": ["whip_paper", "paper_slide", "smooth_zoom", "luma_wipe"],
        "camera": "truck_right_dolly", "paper": True,
        "kicker_prefix": "",
        "boxes": ["micro_label", "editorial_numeral", "kraft_tape", "pull_quote", "note"],
    },
    "prompt": {
        "lock": (
            "ultra-detailed photorealistic 3D diorama matte-painting and editorial documentary photography crafted "
            "for multi-plane 3D camera parallax: authentic physical surface textures (weathered hand-painted patina, "
            "carved sandstone and aged masonry, brushed brass and oxidized metal, natural sunlit botanical foliage, "
            "atmospheric drifting mist and layered mountain ridges); clean edge isolation tailored for depth-layer "
            "compositing (sky, mountains, landmark, hero_vehicle, wheel, signboard, fg_tree) with realistic directional "
            "sunlight or moody amber-teal cinema rim light; strictly photorealistic tactile detail across every asset"
        ),
        "clarity": (
            "ONE unmistakable photorealistic historical landmark, weathered vintage vehicle, atmospheric mountain "
            "plane, painted road signpost, or tactile documentary artifact cleanly composed for 3D camera parallax "
            "depth layering, with generous uncluttered negative space for a single minimal date or 1-3 word anchor"
        ),
        "medium": (
            "photorealistic 3D diorama matte-painting plate and medium-format editorial documentary photography with "
            "rich weathered real-world textures (carved sandstone, sun-faded paint, metallic patina, natural foliage), "
            "OR silver-gelatin archival monochrome photography for vintage linen spreads, OR crisp patent technical "
            "drafting diagrams for engineering breakdowns"
        ),
        "lighting": (
            "luminous sunlit golden-hour documentary daylight with atmospheric teal-gold sky scatter and crisp "
            "natural surface shading (light mode), OR moody low-key amber practical key light balanced with deep "
            "obsidian-teal cinema rim light (dark mode)"
        ),
        "palette": (
            "sunlit warm cream parchment #F4ECD8 grading into atmospheric cinema teal-gold sky (light mode), OR deep "
            "charcoal-obsidian #0E1117 with moody amber-teal cinema light (dark mode); disciplined accents in crimson "
            "#D9483B, warm gold #E8B84B, and atmospheric teal #2E6F7E with authentic natural material colours"
        ),
        "camera": {
            "shot": "cinematic multi-plane 3D diorama documentary shot",
            "lens": "50mm prime architectural documentary lens",
            "angle": "eye-level straight-on or gentle three-quarter parallax perspective",
            "movement": "smooth 3D parallax camera truck and dolly push-in",
        },
        "mood": "timeless, cinematic, tactile, deeply evocative, documentary realism",
        "quality": (
            "ultra-detailed photographic micro-texture (weathered paint flakes, carved stone pores, metallic patina, "
            "crisp organic leaf veins), razor-clean edge isolation for 3D depth layering, zero clipart or cartoon flatness"
        ),
        "negative": _NEG,
        "asset_medium": (
            "ultra-detailed photorealistic isolated single 3D diorama plane or subject (architectural landmark, "
            "weathered vintage vehicle, spoked wheel assembly, rustic painted road signpost, misty mountain ridge, "
            "or foreground botanical tree foliage branch) photographed in natural directional studio light with "
            "authentic physical surface patina, centred with generous margin on solid flat pure chroma-key magenta "
            "#FF00FF filling every background pixel and inner gap, razor-clean natural silhouette edge with zero "
            "white outline and zero magenta spill, single clean subject ready for 3D parallax extraction"
        ),
    },
}

CENTERED = {
    "diorama_stage", "date_milestone",
    "hook_strip", "archive_board", "map_assembly", "diorama_pan", "polaroid_stack",
    "light_cone", "numeral_collage", "strip_hero", "desk_collage", "chart_grid",
    "framed_portrait", "doc_highlight", "split_compare",
}

# EVERY layout below has 100% identical slot keys in 16:9 AND 9:16 and ZERO slot/caption overlaps.
LAYOUTS_16_9 = {
    # ---- V4.1 3D Cinema Diorama Minimal-Typography Layouts ----
    # Multi-plane 3D parallax diorama: sky/mountains (back) + landmark (back2) + hero cutout (center)
    # + minimal date/milestone (tag) + diegetic signpost / foreground foliage (l1 / r1)
    "diorama_stage": {
        "back":   (0.00, 0.00, 1.00, 0.77),
        "back2":  (0.00, 0.18, 1.00, 0.59),
        "tag":    (0.06, 0.055, 0.28, 0.095),
        "center": (0.24, 0.19, 0.52, 0.55),
        "l1":     (0.04, 0.54, 0.18, 0.14),
        "r1":     (0.78, 0.54, 0.18, 0.14),
    },
    # Ultra-minimal date + single photorealistic landmark / hero object
    "date_milestone": {
        "back":  (0.00, 0.00, 1.00, 0.77),
        "title": (0.07, 0.08, 0.38, 0.22),
        "l1":    (0.07, 0.33, 0.38, 0.09),
        "right": (0.48, 0.09, 0.47, 0.64),
    },
    # ---- V4.0 Museum-Grade Archival Editorial Layouts (Preserved & Upgraded) ----
    "hook_strip": {
        "back":   (0.04, 0.22, 0.92, 0.48),
        "tag":    (0.06, 0.04, 0.34, 0.04),
        "title":  (0.12, 0.09, 0.76, 0.14),
        "center": (0.26, 0.25, 0.48, 0.50),
        "l1":     (0.04, 0.34, 0.20, 0.12),
        "r1":     (0.76, 0.34, 0.20, 0.12),
    },
    "archive_board": {
        "back":   (0.14, 0.06, 0.72, 0.62),
        "tag":    (0.06, 0.05, 0.38, 0.045),
        "left":   (0.04, 0.12, 0.27, 0.52),
        "center": (0.33, 0.12, 0.34, 0.54),
        "right":  (0.69, 0.12, 0.27, 0.52),
        "lower":  (0.18, 0.68, 0.64, 0.075),
    },
    "map_assembly": {
        "tag":    (0.06, 0.05, 0.40, 0.042),
        "title":  (0.06, 0.102, 0.88, 0.115),
        "left":   (0.04, 0.24, 0.29, 0.50),
        "center": (0.355, 0.24, 0.29, 0.50),
        "right":  (0.67, 0.24, 0.29, 0.50),
    },
    "diorama_pan": {
        "back":  (0.00, 0.18, 1.00, 0.54),
        "tag":   (0.06, 0.05, 0.40, 0.042),
        "title": (0.06, 0.102, 0.88, 0.11),
        "a":     (0.05, 0.235, 0.28, 0.42),
        "b":     (0.36, 0.235, 0.28, 0.42),
        "c":     (0.67, 0.235, 0.28, 0.42),
        "la":    (0.05, 0.67, 0.28, 0.07),
        "lb":    (0.36, 0.67, 0.28, 0.07),
        "lc":    (0.67, 0.67, 0.28, 0.07),
    },
    "polaroid_stack": {
        "tag":   (0.30, 0.05, 0.40, 0.055),
        "left":  (0.06, 0.125, 0.41, 0.445),
        "right": (0.53, 0.125, 0.41, 0.445),
        "lower": (0.10, 0.59, 0.56, 0.155),
        "l1":    (0.68, 0.61, 0.26, 0.11),
    },
    "manifesto_finale": {
        "back":  (0.00, 0.00, 1.00, 0.77),
        "tag":   (0.06, 0.06, 0.42, 0.052),
        "left":  (0.06, 0.14, 0.48, 0.48),
        "lower": (0.06, 0.64, 0.48, 0.08),
        "right": (0.58, 0.10, 0.36, 0.62),
    },
    "light_cone": {
        "back":   (0.04, 0.22, 0.92, 0.52),
        "tag":    (0.06, 0.04, 0.36, 0.04),
        "title":  (0.14, 0.09, 0.72, 0.14),
        "center": (0.26, 0.25, 0.48, 0.50),
        "l1":     (0.04, 0.36, 0.20, 0.10),
        "r1":     (0.76, 0.36, 0.20, 0.10),
    },
    "numeral_collage": {
        "tag":    (0.06, 0.06, 0.40, 0.04),
        "back":   (0.12, 0.10, 0.76, 0.60),
        "center": (0.32, 0.10, 0.36, 0.65),
        "left":   (0.05, 0.46, 0.24, 0.29),
        "right":  (0.71, 0.46, 0.24, 0.29),
        "l1":     (0.04, 0.30, 0.25, 0.10),
        "r1":     (0.71, 0.30, 0.25, 0.10),
    },
    "doc_highlight": {
        "tag":    (0.06, 0.05, 0.40, 0.04),
        "title":  (0.15, 0.095, 0.70, 0.16),
        "center": (0.18, 0.275, 0.64, 0.475),
        "l1":     (0.04, 0.42, 0.12, 0.10),
    },
    "stat_hero": {
        "tag":   (0.06, 0.07, 0.45, 0.04),
        "back":  (0.06, 0.13, 0.45, 0.38),
        "l1":    (0.06, 0.53, 0.45, 0.12),
        "right": (0.54, 0.11, 0.40, 0.62),
    },
    "split_compare": {
        "tag":   (0.06, 0.055, 0.88, 0.04),
        "title": (0.06, 0.105, 0.88, 0.12),
        "left":  (0.06, 0.245, 0.42, 0.44),
        "right": (0.52, 0.245, 0.42, 0.44),
        "l1":    (0.06, 0.70, 0.42, 0.06),
        "r1":    (0.52, 0.70, 0.42, 0.06),
    },
    "strip_hero": {
        "back":   (0.24, 0.24, 0.52, 0.50),
        "tag":    (0.06, 0.035, 0.34, 0.035),
        "title":  (0.14, 0.08, 0.72, 0.16),
        "center": (0.22, 0.26, 0.56, 0.49),
        "l1":     (0.03, 0.33, 0.17, 0.10),
        "r1":     (0.80, 0.33, 0.17, 0.10),
        "l2":     (0.03, 0.51, 0.17, 0.10),
        "r2":     (0.80, 0.51, 0.17, 0.10),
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
    "framed_portrait": {
        "tag":    (0.06, 0.055, 0.26, 0.042),
        "center": (0.34, 0.07, 0.32, 0.575),
        "lower":  (0.28, 0.66, 0.44, 0.095),
        "l1":     (0.04, 0.14, 0.26, 0.10),
        "r1":     (0.70, 0.14, 0.26, 0.10),
    },
    "wide_cutout": {
        "title":  (0.06, 0.05, 0.56, 0.09),
        "back":   (0.34, 0.12, 0.60, 0.40),
        "back2":  (0.05, 0.58, 0.38, 0.14),
        "center": (0.08, 0.155, 0.84, 0.495),
        "l1":     (0.60, 0.67, 0.32, 0.075),
    },
}

LAYOUTS_9_16 = {
    "diorama_stage": {
        "back":   (0.00, 0.00, 1.00, 0.69),
        "back2":  (0.00, 0.16, 1.00, 0.53),
        "tag":    (0.07, 0.06, 0.86, 0.065),
        "center": (0.08, 0.15, 0.84, 0.41),
        "l1":     (0.05, 0.585, 0.42, 0.085),
        "r1":     (0.53, 0.585, 0.42, 0.085),
    },
    "date_milestone": {
        "back":  (0.00, 0.00, 1.00, 0.69),
        "title": (0.07, 0.065, 0.86, 0.11),
        "right": (0.08, 0.195, 0.84, 0.38),
        "l1":    (0.12, 0.595, 0.76, 0.075),
    },
    "hook_strip": {
        "back":   (0.03, 0.24, 0.94, 0.36),
        "tag":    (0.07, 0.06, 0.86, 0.032),
        "title":  (0.06, 0.102, 0.88, 0.13),
        "center": (0.10, 0.248, 0.80, 0.35),
        "l1":     (0.05, 0.612, 0.43, 0.068),
        "r1":     (0.52, 0.612, 0.43, 0.068),
    },
    "archive_board": {
        "back":   (0.06, 0.10, 0.88, 0.30),
        "tag":    (0.07, 0.06, 0.86, 0.032),
        "center": (0.12, 0.105, 0.76, 0.27),
        "left":   (0.04, 0.39, 0.44, 0.22),
        "right":  (0.52, 0.39, 0.44, 0.22),
        "lower":  (0.07, 0.625, 0.86, 0.06),
    },
    "map_assembly": {
        "tag":    (0.07, 0.06, 0.86, 0.032),
        "title":  (0.07, 0.102, 0.86, 0.10),
        "left":   (0.05, 0.215, 0.90, 0.21),
        "center": (0.04, 0.44, 0.44, 0.245),
        "right":  (0.52, 0.44, 0.44, 0.245),
    },
    "diorama_pan": {
        "back":  (0.00, 0.20, 1.00, 0.46),
        "tag":   (0.07, 0.06, 0.86, 0.032),
        "title": (0.07, 0.10, 0.86, 0.095),
        "a":     (0.04, 0.21, 0.44, 0.18),
        "b":     (0.52, 0.21, 0.44, 0.18),
        "la":    (0.04, 0.395, 0.44, 0.042),
        "lb":    (0.52, 0.395, 0.44, 0.042),
        "c":     (0.16, 0.45, 0.68, 0.185),
        "lc":    (0.16, 0.642, 0.68, 0.045),
    },
    "polaroid_stack": {
        "tag":   (0.10, 0.06, 0.80, 0.04),
        "left":  (0.04, 0.115, 0.44, 0.335),
        "right": (0.52, 0.115, 0.44, 0.335),
        "lower": (0.06, 0.468, 0.88, 0.145),
        "l1":    (0.14, 0.628, 0.72, 0.055),
    },
    "manifesto_finale": {
        "back":  (0.00, 0.00, 1.00, 0.69),
        "tag":   (0.07, 0.06, 0.86, 0.038),
        "left":  (0.07, 0.11, 0.86, 0.245),
        "right": (0.12, 0.37, 0.76, 0.24),
        "lower": (0.07, 0.625, 0.86, 0.058),
    },
    "light_cone": {
        "back":   (0.02, 0.22, 0.96, 0.38),
        "tag":    (0.07, 0.06, 0.86, 0.032),
        "title":  (0.06, 0.10, 0.88, 0.13),
        "center": (0.10, 0.245, 0.80, 0.355),
        "l1":     (0.05, 0.615, 0.43, 0.065),
        "r1":     (0.52, 0.615, 0.43, 0.065),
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
    "doc_highlight": {
        "tag":    (0.07, 0.06, 0.86, 0.032),
        "title":  (0.07, 0.102, 0.86, 0.135),
        "center": (0.08, 0.252, 0.84, 0.355),
        "l1":     (0.10, 0.622, 0.80, 0.062),
    },
    "stat_hero": {
        "tag":   (0.07, 0.06, 0.86, 0.032),
        "back":  (0.08, 0.105, 0.84, 0.21),
        "l1":    (0.08, 0.325, 0.84, 0.075),
        "right": (0.10, 0.415, 0.80, 0.27),
    },
    "split_compare": {
        "tag":   (0.07, 0.06, 0.86, 0.032),
        "title": (0.07, 0.102, 0.86, 0.10),
        "left":  (0.04, 0.22, 0.44, 0.37),
        "right": (0.52, 0.22, 0.44, 0.37),
        "l1":    (0.04, 0.605, 0.44, 0.07),
        "r1":    (0.52, 0.605, 0.44, 0.07),
    },
    "strip_hero": {
        "back":   (0.10, 0.22, 0.80, 0.36),
        "tag":    (0.07, 0.05, 0.86, 0.03),
        "title":  (0.06, 0.09, 0.88, 0.135),
        "center": (0.10, 0.24, 0.80, 0.32),
        "l1":     (0.04, 0.575, 0.44, 0.052),
        "r1":     (0.52, 0.575, 0.44, 0.052),
        "l2":     (0.04, 0.635, 0.44, 0.052),
        "r2":     (0.52, 0.635, 0.44, 0.052),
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
    "framed_portrait": {
        "tag":    (0.07, 0.06, 0.86, 0.032),
        "center": (0.14, 0.105, 0.72, 0.42),
        "lower":  (0.08, 0.54, 0.84, 0.075),
        "l1":     (0.05, 0.628, 0.43, 0.058),
        "r1":     (0.52, 0.628, 0.43, 0.058),
    },
    "wide_cutout": {
        "title":  (0.06, 0.06, 0.88, 0.095),
        "back":   (0.22, 0.17, 0.72, 0.25),
        "back2":  (0.04, 0.43, 0.52, 0.10),
        "center": (0.04, 0.18, 0.92, 0.41),
        "l1":     (0.10, 0.61, 0.80, 0.072),
    },
}

# 20 Cinematic 3D Diorama & Museum-Grade Editorial Recipes (EVERY slot verified in 16:9 AND 9:16 with ZERO overlaps)
RECIPES = {
    # ---- V4.1 Flagship 3D Camera Diorama Recipes (Minimal Typography + Photorealistic Cutouts) ----
    # 1. Pure White / Light Mode Reference Diorama: sunlit warm cream -> teal-gold sky, mountains, landmark, hero vehicle & date
    "diorama_journey_white": {
        "use_for": ["hook", "place", "object"],
        "layout": "diorama_stage",
        "bg": "vox_sky_white",
        "preset": "vox_white",
        "camera": "truck_right_dolly",
        "depth25d": {"preset": "truck_right_dolly", "grade": "vox_cinema", "dof": "lock_mid"},
        "items": [
            {"type": "photo", "src": "DIORAMA_MOUNTAINS", "frame": "paper_fade", "slot": "back", "at": "WORD"},
            {"type": "asset", "name": "DIORAMA_LANDMARK", "frame": "clean", "slot": "back2", "at": "WORD"},
            {"type": "keyword", "text": "1960", "box": "editorial_numeral", "slot": "tag", "at": "WORD"},
            {"type": "asset", "name": "HERO_VEHICLE", "frame": "clean", "enter": "slide", "slot": "center", "at": "WORD"},
            {"type": "keyword", "text": "बंबई · दिल्ली", "box": "micro_label", "slot": "l1", "at": "WORD"},
            {"type": "asset", "name": "FG_TREE_FOLIAGE", "frame": "clean", "enter": "fade", "slot": "r1", "at": "WORD"},
        ],
    },
    # 2. Dark Mode Diorama: obsidian cinema sky, amber-teal lighting, photorealistic hero & warm gold date
    "diorama_journey_dark": {
        "use_for": ["hook", "place", "reveal"],
        "layout": "diorama_stage",
        "bg": "vox_sky_dark",
        "preset": "vox_dark",
        "camera": "dolly_in_hero",
        "depth25d": {"preset": "dolly_in_hero", "grade": "vox_cinema", "dof": "rack_bg_to_mid"},
        "items": [
            {"type": "photo", "src": "DIORAMA_NIGHT_HORIZON", "frame": "paper_fade", "slot": "back", "at": "WORD"},
            {"type": "asset", "name": "DIORAMA_DARK_LANDMARK", "frame": "clean", "slot": "back2", "at": "WORD"},
            {"type": "keyword", "text": "1974", "box": "editorial_numeral", "color": "accent2", "slot": "tag", "at": "WORD"},
            {"type": "asset", "name": "HERO_DARK_VEHICLE", "frame": "clean", "enter": "rise", "slot": "center", "at": "WORD"},
            {"type": "keyword", "text": "आगरा", "box": "micro_label", "slot": "l1", "at": "WORD"},
            {"type": "asset", "name": "FG_SIGNBOARD", "frame": "clean", "enter": "slide", "slot": "r1", "at": "WORD"},
        ],
    },
    # 3. Mix Mode Reveal: luminous warm parchment cross-shifting into deep obsidian chamber with state_swap
    "diorama_mix_reveal": {
        "use_for": ["reveal", "compare", "hook"],
        "layout": "diorama_stage",
        "bg": "vox_sky_white",
        "bg_to": "vox_sky_dark",
        "preset": "vox_mix",
        "camera": "crane_reveal",
        "depth25d": {"preset": "crane_reveal", "grade": "vox_cinema", "dof": "rack_fg_to_mid"},
        "items": [
            {"type": "photo", "src": "DIORAMA_HORIZON", "frame": "paper_fade", "slot": "back", "at": "WORD"},
            {"type": "keyword", "text": "1947", "box": "editorial_numeral", "slot": "tag", "at": "WORD"},
            {"type": "state_swap", "name": "HERO_ERA_BEFORE", "swap_to": "HERO_ERA_AFTER",
             "frame": "clean", "slot": "center", "at": "WORD", "swap_at": "WORD_2"},
            {"type": "keyword", "text": "THEN · NOW", "box": "micro_label", "slot": "l1", "at": "WORD"},
        ],
    },
    # 4. Monument Parallax: 3D orbit around carved sandstone landmark with misty peaks & foreground leaves
    "monument_parallax": {
        "use_for": ["place", "person", "object"],
        "layout": "diorama_stage",
        "bg": "vox_sky_white",
        "preset": "vox_white",
        "camera": "hero_orbit_3d",
        "depth25d": {"preset": "hero_orbit_3d", "grade": "vox_cinema", "dof": "lock_mid"},
        "items": [
            {"type": "photo", "src": "DIORAMA_SKY_CLOUDS", "frame": "paper_fade", "slot": "back", "at": "WORD"},
            {"type": "asset", "name": "DIORAMA_MOUNTAIN_MIST", "frame": "clean", "slot": "back2", "at": "WORD"},
            {"type": "keyword", "text": "दिल्ली", "box": "micro_label", "slot": "tag", "at": "WORD"},
            {"type": "asset", "name": "MONUMENT_HERO", "frame": "clean", "enter": "rise", "slot": "center", "at": "WORD"},
            {"type": "asset", "name": "FG_TREE_BRANCH", "frame": "clean", "enter": "fade", "slot": "r1", "at": "WORD"},
        ],
    },
    # 5. Date Milestone Minimal: clean editorial year + single photorealistic artifact (zero text walls)
    "date_milestone_minimal": {
        "use_for": ["number", "reveal", "outro"],
        "layout": "date_milestone",
        "bg": "vox_sky_white",
        "preset": "vox_white",
        "camera": "dolly_in_hero",
        "depth25d": {"preset": "dolly_in_hero", "grade": "vox_cinema", "dof": "lock_mid"},
        "items": [
            {"type": "photo", "src": "DIORAMA_WARM_SKY", "frame": "paper_fade", "slot": "back", "at": "WORD"},
            {"type": "keyword", "text": "1960", "box": "editorial_numeral", "slot": "title", "at": "WORD"},
            {"type": "keyword", "text": "आगरा · MILE 01", "box": "micro_label", "slot": "l1", "at": "WORD"},
            {"type": "asset", "name": "MILESTONE_HERO", "frame": "clean", "enter": "rise", "slot": "right", "at": "WORD"},
        ],
    },
    # 6. Color Wipe Archive: archival B&W restoration sweeping cleanly into photorealistic natural color
    "color_wipe_archive": {
        "use_for": ["reveal", "quote", "outro"],
        "layout": "date_milestone",
        "bg": "archival_linen",
        "preset": "vox_linen",
        "camera": "pan_spread",
        "items": [
            {"type": "keyword", "text": "1959", "box": "editorial_numeral", "slot": "title", "at": "WORD"},
            {"type": "keyword", "text": "RESTORED ARCHIVE", "box": "micro_label", "slot": "l1", "at": "WORD"},
            {"type": "color_wipe", "src": "HERO_RESTORED_CUTOUT", "direction": "left_to_right",
             "slot": "right", "at": "WORD"},
        ],
    },
    # ---- Preserved Classic Archival Linen & Data Spread Recipes (Minimal Typography) ----
    "hook_strip_hero": {
        "use_for": ["hook", "object"], "layout": "hook_strip", "bg": "archival_linen", "preset": "vox_linen",
        "items": [
            {"type": "photo", "src": "SC_STREET_STRIP", "frame": "torn", "grade": "archival_bw",
             "tilt": -2.2, "slot": "back", "at": "WORD"},
            {"type": "keyword", "text": "CHAPTER 01", "box": "kraft_tape", "slot": "tag", "at": "WORD"},
            {"type": "title", "text": "The *Three-Wheel* Revolution", "font": "serif",
             "slot": "title", "at": "WORD"},
            {"type": "asset", "name": "CUTOUT_HERO", "frame": "clean",
             "enter": "snap", "slot": "center", "at": "WORD"},
            {"type": "keyword", "text": "1959 · BANGKOK", "box": "micro_label", "slot": "l1", "at": "WORD"},
        ],
    },
    "archive_board": {
        "use_for": ["place", "person", "number"], "layout": "archive_board", "bg": "archival_linen", "preset": "vox_linen",
        "items": [
            {"type": "keyword", "text": "1959", "box": "editorial_numeral", "slot": "back", "at": "WORD"},
            {"type": "keyword", "text": "ORIGINS", "box": "kraft_tape", "slot": "tag", "at": "WORD"},
            {"type": "photo", "src": "ARCHIVE_LEFT", "frame": "torn", "grade": "archival_bw",
             "tilt": -2.8, "slot": "left", "at": "WORD"},
            {"type": "photo_popout", "src": "ARCHIVE_CENTER", "cutout": "CUTOUT_POP",
             "frame": "clean", "slot": "center", "at": "WORD"},
            {"type": "photo", "src": "ARCHIVE_RIGHT", "frame": "torn", "grade": "archival_bw",
             "tilt": 2.6, "slot": "right", "at": "WORD"},
            {"type": "keyword", "text": "EXPORT ERA", "box": "micro_label", "slot": "lower", "at": "WORD"},
        ],
    },
    "map_assembly": {
        "use_for": ["place", "reveal", "object"], "layout": "map_assembly", "bg": "vox_sky_white", "preset": "vox_white",
        "items": [
            {"type": "keyword", "text": "ROUTE · 1962", "box": "micro_label", "slot": "tag", "at": "WORD"},
            {"type": "title", "text": "One *Highway* Across Continents", "font": "serif",
             "slot": "title", "at": "WORD"},
            {"type": "photo", "src": "VINTAGE_MAP", "frame": "torn", "grade": "archival_bw",
             "slot": "left", "at": "WORD"},
            {"type": "pin", "target": "left", "color": "accent", "label": "बंबई", "at": "WORD"},
            {"type": "rule", "from": "left", "to": "center", "color": "accent", "at": "WORD"},
            {"type": "assembly", "parts": ["PART_CHASSIS", "PART_ENGINE", "PART_CANOPY"],
             "slot": "center", "at": "WORD"},
            {"type": "color_wipe", "src": "CUTOUT_FINAL_HERO", "direction": "left_to_right",
             "slot": "right", "at": "WORD"},
        ],
    },
    "diorama_pan": {
        "use_for": ["list", "place", "object"], "layout": "diorama_pan", "bg": "vox_sky_white", "preset": "vox_white",
        "camera": "pan_spread",
        "items": [
            {"type": "photo", "src": "DIORAMA_HORIZON", "frame": "paper_fade", "slot": "back", "at": "WORD"},
            {"type": "keyword", "text": "THREE STOPS", "box": "micro_label", "slot": "tag", "at": "WORD"},
            {"type": "title", "text": "Across *Three* Cities", "font": "serif", "slot": "title", "at": "WORD"},
            {"type": "asset", "name": "CUTOUT_A", "frame": "clean", "slot": "a", "at": "WORD"},
            {"type": "asset", "name": "CUTOUT_B", "frame": "clean", "slot": "b", "at": "WORD"},
            {"type": "asset", "name": "CUTOUT_C", "frame": "clean", "slot": "c", "at": "WORD"},
            {"type": "keyword", "text": "बंबई", "box": "micro_label", "slot": "la", "at": "WORD"},
            {"type": "keyword", "text": "आगरा", "box": "micro_label", "slot": "lb", "at": "WORD"},
            {"type": "keyword", "text": "दिल्ली", "box": "micro_label", "slot": "lc", "at": "WORD"},
        ],
    },
    "polaroid_stack": {
        "use_for": ["person", "quote", "reveal"], "layout": "polaroid_stack", "bg": "archival_linen", "preset": "vox_linen",
        "items": [
            {"type": "keyword", "text": "FIELD ARCHIVE", "box": "kraft_tape", "slot": "tag", "at": "WORD"},
            {"type": "photo", "src": "PRINT_LEFT", "frame": "torn", "grade": "archival_bw",
             "tilt": -3.0, "slot": "left", "at": "WORD"},
            {"type": "photo", "src": "PRINT_RIGHT", "frame": "torn", "grade": "archival_bw",
             "tilt": 2.8, "slot": "right", "at": "WORD"},
            {"type": "loops", "from": "left", "to": "right", "loops": 3, "color": "accent", "at": "WORD"},
            {"type": "keyword", "text": "Every city reshapes the road to its own rhythm.",
             "box": "pull_quote", "slot": "lower", "at": "WORD"},
            {"type": "keyword", "text": "1964 STUDY", "box": "micro_label", "slot": "l1", "at": "WORD"},
        ],
    },
    "manifesto_finale": {
        "use_for": ["outro", "quote"], "layout": "manifesto_finale", "bg": "vox_sky_dark", "preset": "vox_dark",
        "items": [
            {"type": "photo", "src": "DIORAMA_HORIZON_OUTRO", "frame": "paper_fade", "slot": "back", "at": "WORD"},
            {"type": "keyword", "text": "EPILOGUE", "box": "micro_label", "slot": "tag", "at": "WORD"},
            {"type": "keyword", "text": "BUILT TO ENDURE",
             "box": "manifesto_stack", "slot": "left", "at": "WORD"},
            {"type": "state_swap", "name": "CUTOUT_VINTAGE", "swap_to": "CUTOUT_MODERN",
             "frame": "clean", "slot": "right", "at": "WORD", "swap_at": "WORD_2"},
            {"type": "keyword", "text": "1960 — 2026", "box": "micro_label", "slot": "lower", "at": "WORD"},
        ],
    },
    "bar_chart": {
        "use_for": ["number"], "layout": "chart_grid", "bg": "grid", "preset": "vox_white",
        "items": [
            {"type": "keyword", "text": "FLEET SHARE", "box": "micro_label", "slot": "tag", "at": "WORD"},
            {"type": "title", "text": "Urban *Transit* Shift", "font": "serif",
             "sub": "Municipal Archive", "lines": 2, "slot": "title", "at": "WORD"},
            {"type": "chart", "slot": "band", "color": "accent", "suffix": "%", "rows": [
                {"label": "Three-Wheelers", "value": 42, "at": "WORD_1"},
                {"label": "Public Buses", "value": 31, "at": "WORD_2"},
                {"label": "Private Cars", "value": 19, "at": "WORD_3"}]},
        ],
    },
    "spline_data": {
        "use_for": ["number", "reveal"], "layout": "chart_grid", "bg": "vox_sky_white", "preset": "vox_white",
        "items": [
            {"type": "keyword", "text": "ADOPTION", "box": "micro_label", "slot": "tag", "at": "WORD"},
            {"type": "title", "text": "Exports *Tripled* Rapidly", "font": "serif",
             "slot": "title", "at": "WORD"},
            {"type": "spline_chart", "slot": "band", "title": "ANNUAL FLEET",
             "color": "#D9483B", "suffix": "k", "fill_area": True,
             "labels": ["1960", "1970", "1980", "1990", "2000"],
             "points": [12, 29, 54, 88, 140], "at": "WORD"},
        ],
    },
    "light_cone": {
        "use_for": ["object", "reveal"], "layout": "light_cone", "bg": "vox_sky_dark", "preset": "vox_dark",
        "accent2": "#E8B84B",
        "items": [
            {"type": "block", "shape": "cone", "color": "accent2", "slot": "back", "at": "WORD"},
            {"type": "keyword", "text": "SPOTLIGHT", "box": "micro_label", "slot": "tag", "at": "WORD"},
            {"type": "title", "text": "First *Signal* Heard", "font": "serif", "slot": "title", "at": "WORD"},
            {"type": "asset", "name": "CUTOUT_BROADCAST", "frame": "clean", "slot": "center", "at": "WORD"},
            {"type": "keyword", "text": "1968", "box": "micro_label", "slot": "l1", "at": "WORD"},
        ],
    },
    "arch_orb": {
        "use_for": ["place", "hook"], "layout": "strip_hero", "bg": "vox_sky_white", "preset": "vox_white",
        "accent": "#D9483B",
        "items": [
            {"type": "block", "shape": "ring", "color": "accent", "slot": "back", "at": "WORD"},
            {"type": "keyword", "text": "LANDMARK", "box": "micro_label", "slot": "tag", "at": "WORD"},
            {"type": "title", "text": "Sixty *Years* Standing", "font": "serif", "slot": "title", "at": "WORD"},
            {"type": "asset", "name": "CUTOUT_MONUMENT", "frame": "clean", "slot": "center", "at": "WORD"},
            {"type": "keyword", "text": "OLD QUARTER", "box": "micro_label", "slot": "l1", "at": "WORD"},
        ],
    },
    "seesaw_compare": {
        "use_for": ["compare"], "layout": "split_compare", "bg": "vox_sky_white", "preset": "vox_white",
        "items": [
            {"type": "keyword", "text": "COMPARISON", "box": "micro_label", "slot": "tag", "at": "WORD"},
            {"type": "title", "text": "Four Wheels vs *Three*", "font": "serif", "slot": "title", "at": "WORD"},
            {"type": "asset", "name": "CUTOUT_LEFT", "frame": "clean", "slot": "left", "at": "WORD"},
            {"type": "asset", "name": "CUTOUT_RIGHT", "frame": "clean", "slot": "right", "at": "WORD"},
            {"type": "keyword", "text": "WIDE TURN", "box": "micro_label", "slot": "l1", "at": "WORD"},
            {"type": "keyword", "text": "3M PIVOT", "box": "micro_label", "slot": "r1", "at": "WORD"},
            {"type": "arrow", "from": "left", "to": "right", "color": "accent", "at": "WORD"},
        ],
    },
    "highlight_sweep": {
        "use_for": ["quote", "outro"], "layout": "doc_highlight", "bg": "archival_linen", "preset": "vox_linen",
        "items": [
            {"type": "keyword", "text": "SOURCE · 1964", "box": "kraft_tape", "slot": "tag", "at": "WORD"},
            {"type": "highlight_sweep", "text": "Design survives when it fits the street.",
             "slot": "title", "at": "WORD"},
            {"type": "photo", "src": "ARCHIVE_DOCUMENT", "frame": "torn", "grade": "archival_bw",
             "slot": "center", "at": "WORD"},
            {"type": "keyword", "text": "PATENT #402", "box": "micro_label", "slot": "l1", "at": "WORD"},
        ],
    },
    "blueprint_breakdown": {
        "use_for": ["object", "list", "reveal"], "layout": "wide_cutout", "bg": "blueprint", "preset": "blueprint",
        "items": [
            {"type": "block", "shape": "rect", "color": "accent2", "slot": "back", "at": "WORD"},
            {"type": "asset", "name": "PATENT_BLUEPRINT_CUTOUT", "frame": "clean", "slot": "center", "at": "WORD"},
            {"type": "title", "text": "Inside The *Engine*", "font": "serif", "slot": "title", "at": "WORD"},
            {"type": "keyword", "text": "350CC SPEC", "box": "micro_label", "slot": "l1", "at": "WORD"},
        ],
    },
    "framed_portrait": {
        "use_for": ["person", "quote"], "layout": "framed_portrait", "bg": "archival_linen", "preset": "vox_linen",
        "items": [
            {"type": "keyword", "text": "PROFILE · 1957", "box": "kraft_tape", "slot": "tag", "at": "WORD"},
            {"type": "photo", "src": "ARCHIVE_PORTRAIT", "frame": "torn", "grade": "archival_bw",
             "slot": "center", "at": "WORD"},
            {"type": "lower_third", "text": "Chief Engineer", "sub": "Prototype · 1957",
             "slot": "lower", "at": "WORD"},
            {"type": "keyword", "text": "OSAKA WORKS", "box": "micro_label", "slot": "l1", "at": "WORD"},
        ],
    },
}

EXAMPLES = [f"{k}: RECIPES['{k}'] ({', '.join(v['use_for'])})" for k, v in RECIPES.items()]

# ---- asset plan: multi-plane photorealistic 3D diorama layers + archival documentary plates -------------
BEAT_S = 1.2
MIX = {"scene": 0.35, "asset": 0.50, "reuse": 0.05, "text": 0.10}
MENU = {
    "scene": [
        "sunlit cinema teal-gold sky with drifting cumulus clouds and distant snow-capped mountain peaks",
        "historic carved sandstone monument avenue bathed in warm golden-hour atmospheric haze",
        "moody obsidian-teal dusk highway stretching toward distant illuminated city towers",
        "silver-gelatin archival monochrome bustling street panorama with rich 35mm film detail",
        "vintage hand-engraved topographic cartography spread with subtle weathered paper texture",
        "panoramic mountain pass and coastal harbor horizon matte painting for 3D parallax",
    ],
    "asset": [
        "photorealistic weathered vintage hero vehicle side profile with authentic painted patina, isolated on magenta",
        "photorealistic carved sandstone architectural landmark or monument facade, isolated on magenta, no people",
        "photorealistic misty layered mountain ridge plane for background 3D parallax, isolated on magenta",
        "photorealistic weathered metal road signboard post on clean wooden pole, isolated on magenta, no people",
        "photorealistic foreground botanical tree branch or tropical palm foliage cluster for 3D parallax, isolated on magenta",
        "photorealistic detailed spoked wheel or mechanical brass assembly with metallic patina, isolated on magenta, no people",
        "patent technical blueprint ink diagram of a mechanical assembly, isolated on magenta, no people",
        "photorealistic historical artifact, brass compass, or vintage luggage trunk, isolated on magenta, no people",
    ],
}
ACCENTS = [
    "cinema crimson #D9483B accent",
    "sunlit warm gold #E8B84B accent",
    "atmospheric cinema teal #2E6F7E accent",
    "archival silver-gelatin monochrome",
]

DESIGN = __doc__
