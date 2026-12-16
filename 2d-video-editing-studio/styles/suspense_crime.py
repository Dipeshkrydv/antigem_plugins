# -*- coding: utf-8 -*-
"""Cinematic Documentary & Crime Noir — Film-Level 35mm Cinema Engine (V4.1).

IDENTITY
  A feature-film / Netflix Original documentary & true-crime thriller. 80% pure full-bleed animated 35mm
  chiaroscuro footage carries the story with relentless dolly push-ins and light theatrical movie subtitles
  (`movie_sub`, strictly OFF on Intro, Chapter Openers, Quotes, and Verdict). Highlighted proof beats pull
  the background into creamy shallow-DoF anamorphic bokeh (`bg_blur: 13.0–14.0`), harmonize foreground
  evidence/portraits to the exact scene lighting (`match_bg: True`), float dark-velvet `cinema_plate` frames
  in 2.5D parallax (`depth_focus`), and finish rare theatrical titles with sculpted 3D metallic glow +
  diagonal `light_sweep` + 35mm `light_leak` (`mg_text_fx`). ZERO white Polaroid sticker boxes, ZERO AI
  underlines, ZERO `//` slashes, ZERO text walls.

WHAT MAKES IT WORK
  * 100% full-bleed edge-to-edge 16:9 / 9:16 cinema framing (`letterbox: 0.0` — ZERO black top/bottom gaps!)
  * cold cyan shadows + warm amber highlights, with blood-red (#E63946) ONLY on rare reveals/REC dots
  * Netflix opening & chapter titles (`era_card`): `era_title` (`ae_glow_reveal` + `light_sweep: True`) +
    `float_name` (`ae_slide_up` + `glow: 0.35`) + `fx: ["iris_spotlight", "light_leak"]` + `captions: False`
  * 2.5D rack-focus motion graphic highlights (`intel_brief` / `interrogation`): `bg_blur: 13.0–14.0` +
    `match_bg: True` + dark-velvet `cinema_plate` + `depth_focus` parallax (ZERO white sticker Polaroids!)
  * light theatrical movie subtitles (`movie_sub`): warm off-white, zero loud karaoke, OFF on Intro/Chapters/Outro
  * redactions (`redact` item type) slide away on the exact spoken reveal word
  * rubber stamps strictly capped at MAX 2x per video (>= 3 scenes apart); other emphasis rotates cleanly

ESSENTIAL ELEMENTS
  era_title     massive theatrical serif (`PlayfairDisplay-Bold`) + sculpted sheen + `light_sweep` (ZERO lines)
  float_name    wide-tracked Netflix whisper subtitle under opening/chapter titles
  cinema_plate  dark-velvet film frame with inner lens vignette & 1px rim (replaces white Polaroids!)
  redact        sliding reveal bar that uncovers hidden truth on a named word cue
  stamp         CLASSIFIED / COLD CASE / EXPOSED -- max 2 rubber stamps per video
  lower_third   witness statement with role under the name
  camcorder_hud live ticking surveillance viewfinder inside full-bleed 16:9 / 9:16 safe zone

LAYOUTS unique to this style (100% 16:9 and 9:16 parity)
  era_card           box-free theatrical Netflix intro / chapter opener (`captions: False`)
  cinematic_full     pure full-bleed 35mm animated footage (ZERO text clutter!)
  intel_brief        2.5D rack-focus bokeh (`bg_blur: 13.0`) + sculpted 3D highlight + color-matched prop
  interrogation      2.5D rack-focus bokeh (`bg_blur: 14.0`) + dark-velvet `cinema_plate` portrait reveal
  redacted_statement full-screen theatrical verdict / redaction reveal (`captions: False`)
  evidence_board     dark-velvet cinema_plate evidence wall + red yarn strings
  cctv_grid          four surveillance frames with clean timestamps
  dossier            open investigative spread on dark studio chamber
  cold_open          giant redacted hook + clean eyebrow (`captions: False`)

AVOID
  * white Polaroid sticker boxes over dark cinema scenes, cartoon illustrations, AI underlines (`~...~`),
    decorative lines above/below titles, `//` slashes, SaaS pills, chunky karaoke captions on intros
  * fast bouncy pops or cartoon whips (use `film_burn`, `smooth_zoom`, `iris_wipe`, `dip`, `luma_wipe`)

IMAGE PROMPTS (Nano Banana 3 35mm chiaroscuro lock)
  35mm anamorphic film still, low-key chiaroscuro from a single hard practical light source (desk lamp,
  interrogation bulb, headlights, sodium streetlamp), desaturated teal shadows, warm amber highlights,
  deep crushed blacks, volumetric haze, 35mm grain, zero cartoon or sticker artifacts.
"""

NAME = "noir"
LABEL = "Cinematic & Documentary / Crime"
ALIASES = ["crime", "suspense", "truecrime", "suspense_crime", "thriller",
           "cinematic_doc", "documentary_cinema", "investigative", "history_doc", "geopolitics", "mystery"]

PALETTE = {
    "canvas":  {"hex": "#0A0B0E", "use": "near-black cinema base (plus studio_glow / cork / blueprint surfaces)"},
    "ink":     {"hex": "#ECE8DE", "use": "warm off-white dossier type (16.1:1 contrast)"},
    "muted":   {"hex": "#9CA0AA", "use": "case-file steel grey (7.5:1 contrast)"},
    "accent1": {"hex": "#E63946", "use": "evidence blood-red: stamps, strings, one word in a title (4.7:1 WCAG AA)"},
    "accent2": {"hex": "#F2A541", "use": "amber: timestamps, reveals, practical light (9.6:1)"},
    "accent3": {"hex": "#78AAD2", "use": "cold cyan rim light and blueprint lines (8.0:1)"},
    "stamp":   {"hex": "#D62839", "use": "heavy ink red stamps (strict max 2 rubber stamps per video)"},
    "string":  {"hex": "#C41E2D", "use": "evidence yarn string"},
    "panel":   {"hex": "#0E1016", "alpha": 225, "use": "frosted dossier cards"},
    "rule":    "cold cyan shadows + warm amber highlights; blood-red ONLY on stamps, strings and one title word",
}

TYPE = {
    "title": "cinema_era", "label": "mono", "number": "display", "caption": "cine_clean",
    "max_words": {"title": 6, "label": 4, "keyword": 4},
    "boxes": ["evidence_tag", "glass_pill", "cctv", "label", "tape",
              "era_title", "glass_card", "breaking_ticker", "float_name", "timestamp", "torn"],
    "case": "upper",
}

MOTION = {
    "entrances": ["blur_focus", "punch_zoom", "fade", "rise", "slam", "wipe"],
    "camera": ["push_in", "drift", "still"],
    "transitions": ["dip", "film_burn", "iris", "iris_wipe", "fade", "smooth_zoom", "luma_wipe"],
    "never": ["whip", "bouncy pop", "sticker wobble"],
}

_NEG = ("no text, no letters, no captions, no watermark, no logo, no signature, no UI, "
        "no borders, no frames, no split screen, no collage, no cartoon, no sticker, no illustration, "
        "no neon colours")

STYLE = {
    "look": {
        "bg": (10, 11, 14),              # near-black cinema
        "bg_kind": "studio_glow",        # prestige dark investigative studio chamber
        "ink": (236, 232, 222),          # warm paper off-white
        "muted": (156, 160, 170),        # legible case-file grey (7.5:1)
        "accent": (230, 57, 70),         # evidence-tag blood red (4.7:1 WCAG AA)
        "accent2": (242, 165, 65),       # amber reveal / timestamp
        "accent3": (120, 170, 210),      # cold cyan rim light
        "panel": (14, 16, 22, 225),      # dossier card fill
        "stamp_color": (214, 40, 57),    # heavy ink red
        "string_color": (196, 30, 45),   # evidence string
        "caption": "movie_sub",          # light theatrical movie subtitles (warm off-white, zero loud karaoke!)
        "asset_frame": "clean",          # props sit on dark backdrop
        "photo_frame": "cinema_plate",   # sleek dark-velvet film frame (ZERO white sticker Polaroid boxes!)
        "match_bg": True,                # auto-harmonize foreground lighting & color temp with scene background
        "letterbox": 0.0,                # 100% full-bleed edge-to-edge 16:9 / 9:16 (ZERO top/bottom black gaps!)
        "grade": "eq=contrast=1.09:saturation=0.84:gamma=0.96",
        "grain": 4,                      # tactile 35mm cinema grain
        "vignette": True,
        "transition": "film_burn",
        "transitions": ["film_burn", "smooth_zoom", "iris_wipe", "dip", "luma_wipe"],
        "camera": "push_in",             # relentless investigator dolly push-in
        "kicker_prefix": "CASE FILE",
        "title_font": "cinema_era",
        # Crisp legible forensic & cinema dossier treatments (zero blank censor bars)
        "boxes": ["evidence_tag", "glass_pill", "cctv", "label", "tape",
                  "era_title", "glass_card", "breaking_ticker", "float_name", "timestamp", "torn"],
    },
    "prompt": {
        "lock": ("cinematic photoreal true-crime documentary still shot on 35mm anamorphic film, low-key chiaroscuro from a single hard "
                 "practical light source, desaturated teal shadows and warm amber highlights, authentic 35mm film grain, "
                 "deep crushed blacks, identical colour grade and lens character in every image"),
        "clarity": (
            "ONE dominant focal subject, deep pitch-black negative space on one side, "
            "a single hard practical light source (desk lamp / interrogation bulb / torch / headlights), "
            "cold teal shadows with warm amber highlights, one BLOOD-RED accent only, "
            "crushed shadows, heavy volumetric atmosphere, the headline area kept pitch dark"
        ),
        "medium": "cinematic photoreal true-crime documentary still, 35mm anamorphic film, realistic atmospheric depth",
        "lighting": "low-key chiaroscuro, SINGLE hard practical light source, deep crushed shadows, volumetric smoke and dust haze",
        "palette": "near-black shadows, desaturated teal-blue midtones, warm amber practical highlights, ONE accent of blood red",
        "camera": {"shot": "wide establishing shot", "lens": "35mm anamorphic", "angle": "slight low-angle, eye level",
                   "movement": "slow relentless dolly push-in"},
        "mood": "tense, ominous, investigative, suspenseful, dread-filled",
        "quality": "35mm film grain, deep tonal contrast, razor focus on the focal subject, natural anamorphic bokeh falloff",
        "negative": _NEG,
        "asset_medium": ("isolated photoreal forensic museum-archive evidence object photographed under crisp directional "
                         "table-lamp lighting on flat solid pure magenta, sharp surface detail, zero cartoon outlines, zero shadow"),
    },
}

CENTERED = {"era_card", "cold_open", "redacted_statement"}

# ---- Crime-only layouts (strict 16:9 and 9:16 slot parity, zero overlaps) ----
LAYOUTS_16_9 = {
    # Cork-pin board with 5 pinnable slots and a stamp/label zone
    "evidence_board": {
        "tag": (0.06, 0.08, 0.30, 0.04),
        "a": (0.04, 0.13, 0.26, 0.34),
        "b": (0.37, 0.10, 0.26, 0.34),
        "c": (0.70, 0.13, 0.26, 0.34),
        "d": (0.21, 0.49, 0.24, 0.26),
        "e": (0.55, 0.49, 0.24, 0.26),
        "stamp": (0.80, 0.55, 0.16, 0.14),
        "label": (0.04, 0.49, 0.15, 0.055),
    },
    # Centred commanding suspect cinema_plate flanked by sculpted 3D title & forensic evidence prop
    "interrogation": {
        "tag": (0.06, 0.08, 0.88, 0.045),
        "center": (0.30, 0.130, 0.40, 0.64),
        "l1": (0.04, 0.19, 0.24, 0.22),
        "l2": (0.04, 0.44, 0.24, 0.14),
        "r1": (0.72, 0.16, 0.24, 0.34),
        "r2": (0.72, 0.53, 0.24, 0.14),
        "stamp": (0.72, 0.68, 0.24, 0.09),
    },
    # 2x2 CCTV grid of time-stamped frames
    "cctv_grid": {
        "tag": (0.06, 0.08, 0.60, 0.04),
        "a": (0.05, 0.13, 0.43, 0.29),
        "b": (0.52, 0.13, 0.43, 0.29),
        "c": (0.05, 0.44, 0.43, 0.29),
        "d": (0.52, 0.44, 0.43, 0.29),
    },
    # Open dossier: documents left, photo stack right, stamp cleanly inside cinema frame
    "dossier": {
        "tag": (0.06, 0.08, 0.44, 0.04),
        "title": (0.06, 0.13, 0.44, 0.17),
        "list": (0.06, 0.32, 0.44, 0.42),
        "right": (0.54, 0.10, 0.42, 0.51),
        "stamp": (0.58, 0.63, 0.34, 0.11),
    },
    # Giant redacted title with case tag and stamp
    "cold_open": {
        "tag": (0.08, 0.14, 0.84, 0.05),
        "title": (0.08, 0.21, 0.84, 0.38),
        "label": (0.08, 0.61, 0.84, 0.05),
        "stamp": (0.72, 0.67, 0.22, 0.08),
    },
    # Full cinematic shot: edge-to-edge photography, single discreet timestamp or case tag
    "cinematic_full": {
        "tag": (0.06, 0.08, 0.45, 0.04),
        "stamp": (0.76, 0.08, 0.18, 0.10),
    },
    "redacted_statement": {
        "tag": (0.08, 0.20, 0.84, 0.05),
        "title": (0.08, 0.27, 0.84, 0.32),
        "label": (0.08, 0.62, 0.84, 0.06),
    },
    # Prestige box-free chapter / era opener over full-bleed cinema plate
    "era_card": {
        "tag": (0.10, 0.16, 0.80, 0.05),
        "title": (0.08, 0.24, 0.84, 0.26),
        "label": (0.14, 0.54, 0.72, 0.10),
    },
    # Optical frosted-glass dossier briefing + hero forensic cutout
    "intel_brief": {
        "tag": (0.06, 0.08, 0.46, 0.045),
        "title": (0.06, 0.14, 0.46, 0.18),
        "l1": (0.06, 0.34, 0.46, 0.14),
        "l2": (0.06, 0.50, 0.46, 0.12),
        "lower": (0.06, 0.64, 0.88, 0.09),
        "right": (0.56, 0.09, 0.38, 0.52),
    },
}

LAYOUTS_9_16 = {
    "era_card": {
        "tag": (0.08, 0.22, 0.84, 0.04),
        "title": (0.06, 0.28, 0.88, 0.22),
        "label": (0.10, 0.52, 0.80, 0.09),
    },
    "intel_brief": {
        "tag": (0.06, 0.07, 0.88, 0.035),
        "title": (0.06, 0.115, 0.88, 0.11),
        "right": (0.12, 0.235, 0.76, 0.25),
        "l1": (0.06, 0.50, 0.88, 0.075),
        "l2": (0.06, 0.585, 0.88, 0.065),
        "lower": (0.06, 0.658, 0.88, 0.034),
    },
    "dossier": {
        "tag": (0.07, 0.07, 0.86, 0.03),
        "title": (0.07, 0.105, 0.86, 0.095),
        "right": (0.10, 0.21, 0.80, 0.22),
        "list": (0.07, 0.44, 0.86, 0.17),
        "stamp": (0.26, 0.62, 0.48, 0.065),
    },
    "cctv_grid": {
        "tag": (0.07, 0.07, 0.86, 0.03),
        "a": (0.04, 0.11, 0.45, 0.27),
        "b": (0.51, 0.11, 0.45, 0.27),
        "c": (0.04, 0.40, 0.45, 0.27),
        "d": (0.51, 0.40, 0.45, 0.27),
    },
    "cinematic_full": {
        "tag": (0.07, 0.08, 0.86, 0.03),
        "stamp": (0.50, 0.60, 0.42, 0.08),
    },
    "redacted_statement": {
        "tag": (0.08, 0.24, 0.84, 0.04),
        "title": (0.08, 0.29, 0.84, 0.26),
        "label": (0.08, 0.58, 0.84, 0.06),
    },
    "evidence_board": {
        "tag": (0.07, 0.07, 0.86, 0.03),
        "a": (0.04, 0.105, 0.44, 0.175),
        "b": (0.52, 0.105, 0.44, 0.175),
        "c": (0.04, 0.295, 0.44, 0.175),
        "d": (0.52, 0.295, 0.44, 0.175),
        "e": (0.28, 0.48, 0.44, 0.125),
        "label": (0.04, 0.615, 0.42, 0.065),
        "stamp": (0.52, 0.615, 0.42, 0.065),
    },
    "interrogation": {
        "tag": (0.07, 0.07, 0.86, 0.03),
        "center": (0.14, 0.19, 0.72, 0.36),
        "l1": (0.04, 0.11, 0.42, 0.06),
        "r1": (0.54, 0.11, 0.42, 0.06),
        "l2": (0.04, 0.56, 0.42, 0.06),
        "r2": (0.54, 0.56, 0.42, 0.06),
        "stamp": (0.30, 0.63, 0.40, 0.062),
    },
    "cold_open": {
        "tag": (0.08, 0.26, 0.84, 0.04),
        "title": (0.08, 0.30, 0.84, 0.26),
        "label": (0.08, 0.57, 0.84, 0.05),
        "stamp": (0.30, 0.63, 0.40, 0.062),
    },
}

# Recipes are TEMPLATES: core/story_director.py & core/auto_edit.py fill every name / text / cue from the voiceover.
RECIPES = {
    # 1. Theatrical Netflix Intro / Chapter Opener — Sculpted metallic glow + light sweep + 35mm light leak + gold dust + ZERO captions!
    "era_opener": {
        "use_for": ["hook", "place"], "layout": "era_card", "bg": "SCENE_BG", "camera": "push_in",
        "transition": "film_burn", "fx": ["iris_spotlight", "light_leak"], "atmosphere": "gold_dust", "captions": False,
        "items": [
            {"type": "keyword", "text": "MUMBAI · NOVEMBER 1992", "box": "era_title", "slot": "title",
             "at": "WORD", "enter": "ae_glow_reveal", "light_sweep": True},
            {"type": "keyword", "text": "THE NIGHT THE VAULT OPENED", "box": "float_name", "slot": "label",
             "at": "WORD", "enter": "ae_slide_up", "glow": 0.35},
        ],
    },
    # 2. Pure Full-Bleed Animated 35mm Cinema Scene — ZERO typography clutter! (Primary storytelling spine)
    "cinematic_scene": {
        "use_for": ["place", "hook", "object", "person"], "layout": "cinematic_full", "bg": "SCENE_BG",
        "camera": "push_in", "transition": "film_burn",
        "items": [],
    },
    # 3. Found-Footage / Archive Camcorder Surveillance Beat — Pure full-bleed footage + live ticking viewfinder HUD!
    "camcorder_tape": {
        "use_for": ["place", "person"], "layout": "cinematic_full", "bg": "SCENE_BG", "camera": "push_in",
        "transition": "film_burn", "fx": "camcorder_hud",
        "items": [],
    },
    # 4. 2.5D Anamorphic Bokeh Multi-Layer Prop & Sculpted 3D Stat Highlight (alive glowing font + velvet sub-fact + color-matched prop!)
    "dossier_glass": {
        "use_for": ["object", "list", "number"], "layout": "intel_brief", "bg": "SCENE_BG", "camera": "drift",
        "transition": "smooth_zoom", "bg_blur": 9.5, "fx": ["iris_spotlight", "light_leak"], "atmosphere": "cinema_bokeh",
        "items": [
            {"type": "kicker", "text": "INVESTIGATIVE RECORD · VERIFIED", "slot": "tag", "design": "cinema_clean"},
            {"type": "title", "text": "*$4.2B* VANISHED", "font": "noir_serif", "slot": "title",
             "at": "WORD", "material": "silver-3d", "glow": 0.55, "glow_color": "#F2A541", "light_sweep": True},
            {"type": "keyword", "text": "OFFSHORE LEDGER WIPED BEFORE SUNRISE", "box": "glass_card", "slot": "l1",
             "at": "WORD", "enter": "ae_slide_up", "glow": 0.25},
            {"type": "asset", "name": "SRC_EXHIBIT", "slot": "right", "at": "WORD", "enter": "depth_focus", "match_bg": True},
        ],
    },
    # 5. Urgent Highlighted Stat Beat with Anamorphic Bokeh Shader + Color-Matched Evidence Cutout
    "breaking_intel": {
        "use_for": ["number", "reveal"], "layout": "intel_brief", "bg": "SCENE_BG", "camera": "push_in",
        "transition": "luma_wipe", "bg_blur": 9.5, "fx": ["iris_spotlight", "light_leak"], "atmosphere": "cinema_bokeh",
        "items": [
            {"type": "kicker", "text": "FINANCIAL AUDIT · EXHIBIT", "slot": "tag", "design": "cinema_clean"},
            {"type": "counter", "to": 4200, "prefix": "$", "suffix": "M", "slot": "title", "at": "WORD"},
            {"type": "asset", "name": "SRC_EVIDENCE", "slot": "right", "at": "WORD", "enter": "depth_focus", "match_bg": True},
        ],
    },
    # 6. Signature Multi-Layer Plot Twist / Subject Reveal — anamorphic bokeh + commanding dark cinema_plate + sculpted 3D title + forensic prop!
    "twist_reveal": {
        "use_for": ["reveal", "hook", "person"], "layout": "interrogation", "bg": "SCENE_BG", "camera": "push_in",
        "transition": "iris_wipe", "fx": ["iris_spotlight", "light_leak"], "bg_blur": 10.0, "atmosphere": "cinema_bokeh",
        "items": [
            {"type": "title", "text": "*THE* ARCHITECT", "font": "noir_serif", "slot": "l1",
             "at": "WORD", "material": "gold-3d", "glow": 0.52, "glow_color": "#F2A541", "light_sweep": True},
            {"type": "keyword", "text": "INSIDE ACCESS · ZERO FORCED ENTRY", "box": "glass_card", "slot": "l2",
             "at": "WORD", "enter": "ae_slide_up"},
            {"type": "photo", "src": "SRC_FACE", "slot": "center", "frame": "cinema_plate", "caption": "THE ARCHITECT",
             "at": "WORD", "enter": "depth_focus", "match_bg": True},
            {"type": "asset", "name": "SRC_EXHIBIT", "slot": "r1", "at": "WORD", "enter": "depth_focus", "match_bg": True},
        ],
    },
    # 7. Cold Open Redaction Hook (ZERO captions on cold open!)
    "cold_open": {
        "use_for": ["hook", "reveal"], "layout": "cold_open", "bg": "SCENE_BG", "camera": "push_in",
        "transition": "film_burn", "bg_blur": 12.0, "fx": ["iris_spotlight", "light_leak"], "captions": False,
        "items": [
            {"type": "kicker", "text": "CASE FILE · SEALED ARCHIVE", "slot": "tag", "design": "cinema_clean"},
            {"type": "redact", "text": "WHO ORDERED THE SILENCE?", "slot": "title", "reveal": "WORD"},
        ],
    },
    # 8. Prime Suspect Reveal — blurred backdrop + dark-velvet cinema_plate portrait (ZERO white Polaroid boxes!)
    "prime_suspect": {
        "use_for": ["person", "reveal"], "layout": "interrogation", "bg": "SCENE_BG", "camera": "push_in",
        "transition": "iris_wipe", "bg_blur": 14.0, "fx": "iris_spotlight",
        "items": [
            {"type": "kicker", "text": "KEY FIGURE · ARCHIVE", "slot": "tag", "design": "cinema_clean"},
            {"type": "photo", "src": "SRC_FACE", "frame": "cinema_plate", "slot": "center",
             "caption": "SUSPECT NAME", "enter": "depth_focus", "match_bg": True},
        ],
    },
    # 9. Witness Quote (italic prestige serif + lower third — ZERO captions so viewer never reads twice!)
    "witness_quote": {
        "use_for": ["quote"], "layout": "quote", "bg": "SCENE_BG", "camera": "still",
        "transition": "fade", "bg_blur": 14.0, "fx": "light_leak", "captions": False,
        "items": [
            {"type": "kicker", "text": "RECORDED TESTIMONY", "slot": "tag", "design": "cinema_clean"},
            {"type": "title", "text": "\"QUOTE *HERE*\"", "font": "noir_serif", "slot": "title",
             "material": "silver-3d", "glow": 0.40, "glow_color": "#F2A541"},
            {"type": "lower_third", "text": "WITNESS NAME", "sub": "role, date", "slot": "label"},
        ],
    },
    # 10. Two Sides Confrontation — dark-velvet cinema_plates over blurred background (ZERO white Polaroids!)
    "two_suspects": {
        "use_for": ["compare"], "layout": "duo", "bg": "SCENE_BG", "camera": "drift",
        "transition": "smooth_zoom", "bg_blur": 13.5, "fx": "light_leak",
        "items": [
            {"type": "title", "text": "*WHO* LIED?", "font": "noir_serif", "slot": "title",
             "at": "WORD", "material": "silver-3d", "glow": 0.42},
            {"type": "photo", "src": "SRC_A", "slot": "left", "frame": "cinema_plate", "caption": "SIDE A",
             "at": "WORD", "enter": "depth_focus", "match_bg": True},
            {"type": "photo", "src": "SRC_B", "slot": "right", "frame": "cinema_plate", "caption": "SIDE B",
             "at": "WORD", "enter": "depth_focus", "match_bg": True},
        ],
    },
    # 11. Evidence Board — dark-velvet cinema_plates + red strings (ZERO white Polaroids!)
    "evidence_board": {
        "use_for": ["list"], "layout": "evidence_board", "bg": "SCENE_BG", "camera": "drift",
        "transition": "dip", "bg_blur": 14.0,
        "items": [
            {"type": "kicker", "text": "CONNECTED EVIDENCE", "slot": "tag", "design": "cinema_clean"},
            {"type": "photo", "src": "SRC_A", "caption": "EXHIBIT A", "slot": "a", "frame": "cinema_plate", "match_bg": True},
            {"type": "photo", "src": "SRC_B", "caption": "EXHIBIT B", "slot": "b", "frame": "cinema_plate", "match_bg": True},
            {"type": "photo", "src": "SRC_C", "caption": "EXHIBIT C", "slot": "c", "frame": "cinema_plate", "match_bg": True},
            {"type": "photo", "src": "SRC_D", "caption": "EXHIBIT D", "slot": "d", "frame": "cinema_plate", "match_bg": True},
            {"type": "string", "from": "a", "to": "d", "at": "WORD_1"},
            {"type": "string", "from": "b", "to": "d", "at": "WORD_2"},
            {"type": "string", "from": "c", "to": "d", "at": "WORD_3"},
        ],
    },
    # 12. CCTV Grid: four surveillance frames of the same night
    "cctv_grid": {
        "use_for": ["list", "place"], "layout": "cctv_grid", "bg": "studio_glow", "camera": "still", "transition": "dip",
        "items": [
            {"type": "photo", "src": "SRC_A", "slot": "a", "frame": "cinema_plate", "at": "WORD", "match_bg": True},
            {"type": "photo", "src": "SRC_B", "slot": "b", "frame": "cinema_plate", "at": "WORD", "match_bg": True},
            {"type": "photo", "src": "SRC_C", "slot": "c", "frame": "cinema_plate", "at": "WORD", "match_bg": True},
            {"type": "photo", "src": "SRC_D", "slot": "d", "frame": "cinema_plate", "at": "WORD", "match_bg": True},
        ],
    },
    # 13. The Number That Matters: sculpted stat over blurred scene + dark cinema_plate
    "case_number": {
        "use_for": ["number"], "layout": "focus", "bg": "SCENE_BG", "camera": "push_in",
        "transition": "smooth_zoom", "bg_blur": 13.0, "fx": "light_leak",
        "items": [
            {"type": "counter", "to": 1992, "plain": True, "slot": "stamp", "at": "WORD"},
            {"type": "photo", "src": "SRC_DETAIL", "slot": "center", "frame": "cinema_plate",
             "at": "WORD", "enter": "depth_focus", "match_bg": True},
        ],
    },
    # 14. Verdict / Outro: redacted final statement resolving on the closing word (ZERO captions!)
    "verdict": {
        "use_for": ["outro", "reveal", "quote"], "layout": "redacted_statement", "bg": "SCENE_BG",
        "camera": "still", "transition": "dip", "bg_blur": 13.0, "fx": "iris_spotlight", "captions": False,
        "items": [
            {"type": "redact", "text": "THE FILE WAS NEVER CLOSED", "slot": "title", "reveal": "WORD"},
        ],
    },
}

EXAMPLES = [
    "theatrical intro: RECIPES['era_opener'] — sculpted era_title + light_sweep + light_leak + ZERO captions",
    "pure 35mm cinema: RECIPES['cinematic_scene'] — full-bleed animated 35mm footage + subtle movie_sub",
    "2.5D rack-focus prop: RECIPES['dossier_glass'] — bg_blur 13.0 + silver-3d glow + color-matched prop",
    "2.5D twist reveal: RECIPES['twist_reveal'] — bg_blur 14.0 + iris_spotlight + dark cinema_plate",
    "surveillance beat: RECIPES['camcorder_tape'] — pure full-bleed footage + live camcorder_hud",
    "theatrical verdict: RECIPES['verdict'] — redacted reveal + ZERO captions",
]

# ---- asset plan: Film-level 35mm cinema is 80% full-bleed scene-led with 2.5D rack-focus foreground exhibits
BEAT_S = 1.6
MIX = {"scene": 0.72, "asset": 0.24, "reuse": 0.02, "text": 0.02}
MENU = {
    "scene": ["wide establishing shot of the location at night", "medium shot of the key person in shadow",
              "extreme close-up of eyes / hands / a detail", "over-the-shoulder looking at evidence",
              "high-angle surveillance view", "low-angle looming figure", "silhouette against a light source",
              "empty room after the event", "reflection in glass / water / metal", "through a keyhole / doorway / window"],
    "asset": ["evidence photograph (polaroid portrait)", "weapon / tool", "document / letter / report page",
              "newspaper clipping", "map with a marked location", "key / lock / seal", "clock / calendar page",
              "personal item (watch, ring, shoe)", "recording device (tape, radio, camera)", "coin / money / jewel",
              "emblem / insignia / flag", "vehicle"],
}
ACCENTS = ["one BLOOD-RED accent", "one warm AMBER accent", "one cold CYAN accent"]

DESIGN = __doc__
