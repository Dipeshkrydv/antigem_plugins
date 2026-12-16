# -*- coding: utf-8 -*-
"""Suspense Noir / Crime Thriller — true-crime noir engine (V4.0).

IDENTITY
  A prestige true-crime documentary. Full-bleed cinematic chiaroscuro photography carries most beats; the case
  is assembled on top of it with legible evidence tags, frosted glass dossier pills, redaction reveals that slide
  away on the reveal word, polaroids pinned on a real tactile corkboard (`cork`), architectural crime-scene
  schematics (`blueprint`), and dark studio interrogation chambers (`studio_glow`). Slow, tense, investigative.

WHAT MAKES IT WORK
  * cinema-wide letterbox (7.5%) so every frame reads as "footage, not image"
  * tactile genre surfaces: `studio_glow` dark chambers, `cork` detective pinboard, `blueprint` crime-scene plans
  * cold cyan shadows + warm amber highlights, with WCAG-safe blood-red (#E63946) ONLY on stamps/strings/one title word
  * crisp, legible forensic boxes (`evidence_tag`, `glass_pill`, `cctv`, `label`, `tape`) — NEVER blank black boxes
  * redactions (`redact` item type) slide away on the reveal cue to uncover the hidden name
  * the rubber stamp SLAMS with a subtle settle — STRICTLY MAX 2x per video (the reveal, the verdict);
    other emphasis beats rotate across tabs, tape, seals, and scrawls (core/engine/variety.py enforces it)
  * every photo is a polaroid with hand-written caption and a red/amber pushpin on corkboard evidence spreads
  * CCTV-framed photos get a timestamp overlay like "03:14:22 // CAM 04"

ESSENTIAL ELEMENTS
  kicker        case-file tag: "CASE FILE #4092-A // EVIDENCE 03"
  title         bold claim with one *word* in blood-red
  redact        sliding reveal bar that uncovers hidden text on a named cue
  stamp         CLASSIFIED / COLD CASE / PRIME SUSPECT -- design rubber (max 2) | tab | tape | seal | scrawl
  photo         polaroid frame with handwritten caption (default)
  callout       forensic tag "EXHIBIT A -- 9mm shell" pointing to a detail
  string        red yarn connecting two board items (evidence connections)
  lower_third   witness statement with role under the name
  timeline      case chronology with timestamps

LAYOUTS unique to this style (100% 16:9 and 9:16 parity)
  evidence_board     cork-pin photos + central stamp + strings between slots
  interrogation      centred face, left/right call-outs
  cctv_grid          four CCTV photo panels with timestamps
  dossier            open folder spread: documents left, photo stack right, legible stamp zone
  cold_open          giant redacted title + case kicker + stamp
  cinematic_full     edge-to-edge photography + discreet CCTV tag
  redacted_statement full-screen reveal statement
  era_card           box-free chapter / era opener over cinema plate
  intel_brief        frosted optical-glass dossier briefing + hero forensic cutout

AVOID
  * stickers, cartoon illustrations, doodle accents, bright primary colours, speech bubbles, blank redaction boxes
  * clean/soft pastel caption plates (use `cinema_glow` with amber highlight)
  * fast whip transitions (dip-to-black, `film_burn`, `iris`, and slow fades sell the genre)

IMAGE PROMPTS (Nano Banana 3 chiaroscuro lock)
  Low-key chiaroscuro 35mm anamorphic cinema photography: single hard practical light source (desk lamp,
  interrogation bulb, headlights, torch), desaturated teal shadows, warm amber highlights, deep crushed blacks,
  volumetric haze, 35mm grain, zero cartoon or sticker artifacts.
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
        "letterbox": 0.075,              # cinema bars
        "grade": "eq=contrast=1.09:saturation=0.84:gamma=0.96",
        "grain": 4,                      # tactile 35mm cinema grain
        "vignette": True,
        "transition": "film_burn",
        "transitions": ["dip", "film_burn", "iris", "fade", "smooth_zoom", "luma_wipe"],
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
    # Centred suspect face with call-outs on either side
    "interrogation": {
        "tag": (0.06, 0.08, 0.88, 0.045),
        "center": (0.34, 0.135, 0.32, 0.60),
        "l1": (0.04, 0.20, 0.28, 0.12),
        "l2": (0.04, 0.42, 0.28, 0.12),
        "r1": (0.68, 0.20, 0.28, 0.12),
        "r2": (0.68, 0.42, 0.28, 0.12),
        "stamp": (0.68, 0.56, 0.28, 0.15),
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

# Recipes are TEMPLATES: core/auto_edit.py fills every name / text / cue from the voice line it is used for.
RECIPES = {
    # Cold open: giant redacted title + ticking case file + stamp (ZERO captions on cold open!)
    "cold_open": {
        "use_for": ["hook", "reveal"], "layout": "cold_open", "bg": "studio_glow", "camera": "push_in",
        "transition": "film_burn", "captions": False,
        "items": [
            {"type": "kicker", "text": "CASE FILE #NEP-1903 // SEALED", "slot": "tag"},
            {"type": "redact", "text": "WHO ORDERED THE MASSACRE?", "slot": "title", "reveal": "WORD"},
            {"type": "stamp", "text": "CLASSIFIED", "slot": "stamp", "at": "WORD"},
        ],
    },
    # Evidence board: real tactile corkboard + 4 polaroids + red strings + scrawl emphasis
    "evidence_board": {
        "use_for": ["list", "person"], "layout": "evidence_board", "bg": "cork", "camera": "drift",
        "transition": "dip",
        "items": [
            {"type": "kicker", "text": "EVIDENCE // SUSPECTS", "slot": "tag"},
            {"type": "photo", "src": "SRC_A", "caption": "SUSPECT A", "slot": "a", "frame": "polaroid"},
            {"type": "photo", "src": "SRC_B", "caption": "SUSPECT B", "slot": "b", "frame": "polaroid"},
            {"type": "photo", "src": "SRC_C", "caption": "SUSPECT C", "slot": "c", "frame": "polaroid"},
            {"type": "photo", "src": "SRC_D", "caption": "SUSPECT D", "slot": "d", "frame": "polaroid"},
            {"type": "string", "from": "a", "to": "d", "at": "WORD_1"},
            {"type": "string", "from": "b", "to": "d", "at": "WORD_2"},
            {"type": "string", "from": "c", "to": "d", "at": "WORD_3"},
            {"type": "stamp", "text": "CONSPIRACY", "slot": "stamp", "at": "WORD_LAST", "design": "scrawl"},
        ],
    },
    # Open case dossier on dark studio chamber (works seamlessly in both 16:9 and 9:16!)
    "crime_dossier": {
        "use_for": ["list", "object", "reveal"], "layout": "dossier", "bg": "studio_glow", "camera": "drift",
        "transition": "iris",
        "items": [
            {"type": "kicker", "text": "CASE DOSSIER // EXHIBIT B", "slot": "tag"},
            {"type": "title", "text": "THE *MISSING* EVIDENCE", "slot": "title", "at": "WORD"},
            {"type": "photo", "src": "SRC_DOSSIER", "slot": "right", "frame": "polaroid", "caption": "EXHIBIT B", "at": "WORD"},
            {"type": "list", "slot": "list", "items": [
                {"text": "01   SEALED ARCHIVE RECORD", "at": "WORD_1"},
                {"text": "02   UNEXPLAINED ALIBI GAP", "at": "WORD_2"},
                {"text": "03   KEY WITNESS SILENCED", "at": "WORD_3"},
            ]},
            {"type": "stamp", "text": "VERIFIED", "slot": "stamp", "at": "WORD", "design": "tape"},
        ],
    },
    # Crime-scene architectural schematic on blueprint surface
    "crime_blueprint": {
        "use_for": ["place", "object"], "layout": "intel_brief", "bg": "blueprint", "camera": "push_in",
        "transition": "iris",
        "items": [
            {"type": "kicker", "text": "CRIME SCENE // SCHEMATIC", "slot": "tag"},
            {"type": "title", "text": "POINT OF *ENTRY*", "slot": "title", "at": "WORD"},
            {"type": "keyword", "text": "NORTH CORRIDOR // 02:14 AM", "box": "evidence_tag", "slot": "l1", "at": "WORD"},
            {"type": "keyword", "text": "LOCK FORCED FROM INSIDE", "box": "glass_pill", "slot": "l2", "at": "WORD"},
            {"type": "asset", "name": "SRC_EXHIBIT", "slot": "right", "at": "WORD", "enter": "blur_focus"},
        ],
    },
    # Prime suspect face: centred portrait + forensic callouts + tab badge
    "prime_suspect": {
        "use_for": ["person", "reveal"], "layout": "interrogation", "bg": "studio_glow", "camera": "push_in",
        "transition": "dip",
        "items": [
            {"type": "kicker", "text": "PRIME SUSPECT", "slot": "tag"},
            {"type": "photo", "src": "SRC_FACE", "frame": "polaroid", "slot": "center", "caption": "SUSPECT NAME"},
            {"type": "callout", "text": "AGE 29", "point": [0.45, 0.30], "slot": "l1"},
            {"type": "callout", "text": "RANK: GENERAL", "point": [0.5, 0.40], "slot": "r1"},
            {"type": "callout", "text": "MOTIVE: POWER", "point": [0.45, 0.55], "slot": "l2"},
            {"type": "stamp", "text": "PRIME SUSPECT", "slot": "stamp", "at": "WORD", "design": "tab"},
        ],
    },
    # Witness quote (lower third slab + italic quote — ZERO captions so viewer never reads twice!)
    "witness_quote": {
        "use_for": ["quote"], "layout": "quote", "bg": "studio_glow", "camera": "still", "transition": "fade", "captions": False,
        "items": [
            {"type": "kicker", "text": "WITNESS STATEMENT // RECORDED", "slot": "tag"},
            {"type": "title", "text": "\"QUOTE *HERE*\"", "font": "serif", "slot": "title"},
            {"type": "lower_third", "text": "WITNESS NAME", "sub": "role, date", "slot": "label"},
        ],
    },
    # Full-bleed cinematic scene: the photograph carries the beat, one discreet CCTV tag
    "cinematic_scene": {
        "use_for": ["place", "hook", "object"], "layout": "cinematic_full", "bg": "SCENE_BG", "camera": "push_in",
        "transition": "film_burn",
        "items": [
            {"type": "keyword", "text": "LOCATION // CAM 04", "box": "cctv", "slot": "tag", "at": "WORD"},
        ],
    },
    # CCTV grid: four time-stamped frames of the same night
    "cctv_grid": {
        "use_for": ["list", "place"], "layout": "cctv_grid", "bg": "studio_glow", "camera": "still", "transition": "dip",
        "items": [
            {"type": "photo", "src": "SRC_A", "slot": "a", "frame": "card", "at": "WORD"},
            {"type": "photo", "src": "SRC_B", "slot": "b", "frame": "card", "at": "WORD"},
            {"type": "photo", "src": "SRC_C", "slot": "c", "frame": "card", "at": "WORD"},
            {"type": "photo", "src": "SRC_D", "slot": "d", "frame": "card", "at": "WORD"},
        ],
    },
    # Two sides of the case facing each other
    "two_suspects": {
        "use_for": ["compare"], "layout": "duo", "bg": "studio_glow", "camera": "drift", "transition": "dip",
        "items": [
            {"type": "title", "text": "*WHO* LIED?", "slot": "title", "at": "WORD"},
            {"type": "photo", "src": "SRC_A", "slot": "left", "frame": "polaroid", "caption": "A", "at": "WORD"},
            {"type": "photo", "src": "SRC_B", "slot": "right", "frame": "polaroid", "caption": "B", "at": "WORD"},
        ],
    },
    # The number that matters: a single counter over a dark studio scene
    "case_number": {
        "use_for": ["number"], "layout": "focus", "bg": "studio_glow", "camera": "push_in", "transition": "dip",
        "items": [
            {"type": "counter", "to": 1846, "plain": True, "slot": "stamp", "at": "WORD"},
            {"type": "photo", "src": "SRC_DETAIL", "slot": "center", "frame": "polaroid", "at": "WORD"},
        ],
    },
    # Verdict / outro: a redacted statement that resolves (ZERO captions on theatrical verdict!)
    "verdict": {
        "use_for": ["outro", "reveal", "quote"], "layout": "redacted_statement", "bg": "studio_glow",
        "camera": "still", "transition": "fade", "captions": False,
        "items": [
            {"type": "redact", "text": "THE CASE IS STILL OPEN", "slot": "title", "reveal": "WORD"},
        ],
    },
    # Prestige box-free Netflix chapter / era opener with iris spotlight & 35mm film burn (ZERO captions on intro!)
    "era_opener": {
        "use_for": ["hook", "place"], "layout": "era_card", "bg": "SCENE_BG", "camera": "push_in",
        "transition": "film_burn", "fx": "iris_spotlight", "captions": False,
        "items": [
            {"type": "keyword", "text": "MUMBAI · NOVEMBER 1992", "box": "era_title", "slot": "title", "at": "WORD", "enter": "cinema_track"},
            {"type": "keyword", "text": "THE NIGHT EVERYTHING CHANGED", "box": "float_name", "slot": "label", "at": "WORD", "enter": "mask_rise"},
        ],
    },
    # 2.5D Rack-Focus Motion Graphic Highlight: background blurs to creamy bokeh, color-matched prop floats in 3D parallax + ONE highlight!
    "dossier_glass": {
        "use_for": ["object", "list", "number"], "layout": "intel_brief", "bg": "SCENE_BG", "camera": "drift",
        "transition": "smooth_zoom", "bg_blur": True,
        "items": [
            {"type": "title", "text": "*$4.2B* MISSING", "font": "noir_serif", "slot": "title", "at": "WORD"},
            {"type": "asset", "name": "SRC_EXHIBIT", "slot": "right", "at": "WORD", "enter": "depth_focus", "match_bg": True},
        ],
    },
    # Found-footage / archive camcorder surveillance beat with live ticking timecode (pure image cinema!)
    "camcorder_tape": {
        "use_for": ["place", "person"], "layout": "cinematic_full", "bg": "SCENE_BG", "camera": "push_in",
        "transition": "film_burn", "fx": "camcorder_hud",
        "items": [],
    },
    # Urgent single highlighted stat beat with 2.5D rack-focus background bokeh
    "breaking_intel": {
        "use_for": ["number", "reveal"], "layout": "intel_brief", "bg": "SCENE_BG", "camera": "push_in",
        "transition": "luma_wipe", "bg_blur": True,
        "items": [
            {"type": "counter", "to": 4200, "prefix": "$", "suffix": "M", "slot": "title", "at": "WORD"},
            {"type": "asset", "name": "SRC_EVIDENCE", "slot": "right", "at": "WORD", "enter": "depth_focus", "match_bg": True},
        ],
    },
    # High-retention mid-video plot twist: rack-focus background bokeh + dark cinema_plate portrait floating in 2.5D parallax!
    "twist_reveal": {
        "use_for": ["reveal", "hook", "person"], "layout": "interrogation", "bg": "SCENE_BG", "camera": "push_in",
        "transition": "iris_wipe", "fx": "iris_spotlight", "bg_blur": True,
        "items": [
            {"type": "photo", "src": "SRC_FACE", "slot": "center", "frame": "cinema_plate", "caption": "THE ARCHITECT",
             "at": "WORD", "enter": "depth_focus", "match_bg": True},
        ],
    },
}

EXAMPLES = [
    "cold open: RECIPES['cold_open'] — redacted title + CLASSIFIED stamp",
    "corkboard evidence: RECIPES['evidence_board'] — tactile cork + polaroids + red strings",
    "case dossier: RECIPES['crime_dossier'] — open folder spread on studio_glow (16:9 & 9:16)",
    "crime schematic: RECIPES['crime_blueprint'] — blueprint surface + evidence_tag + glass_pill",
    "prime suspect reveal: RECIPES['prime_suspect']",
    "witness statement: RECIPES['witness_quote']",
]

# ---- asset plan: true-crime noir is cinema-led: atmospheric edge-to-edge shots with slow push-ins
BEAT_S = 1.2
MIX = {"scene": 0.50, "asset": 0.40, "reuse": 0.05, "text": 0.05}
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
