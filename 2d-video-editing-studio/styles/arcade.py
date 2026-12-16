# -*- coding: utf-8 -*-
"""Hybrid Retro (16-Bit Arcade + VHS/CRT): the story told as a 16-bit console game with 80s/90s CRT flair (V4.0).

IDENTITY
  The topic becomes a 16-bit console adventure fused with crisp CRT/VHS broadcast energy: chapters are STAGES,
  people are PIXEL SPRITES, problems are BOSSES, numbers are SCORES and live draining HP/metric bars, decisions
  appear in double-bordered RPG dialogue windows, and flashbacks rewind on 80s/90s VHS tape. Authentic 16-bit
  pixel art with uniform integer pixel grids, hard edges, and dithered shading — zero blurry upscaling.

CANVAS
  Perspective 16-bit CRT synth horizon grid (`crt_grid`, default) over deep night-navy #10101C with faint scanlines,
  alternating with full-frame 16-bit pixel stages (side-scrolling levels, top-down world maps, boss arenas).

PALETTE (console-disciplined · WCAG AA/AAA verified on #10101C)
  navy #10101C base · HUD white #F5F5FA (17.4:1) · muted slate #9B9BBA (7.0:1) ·
  arcade gold #FFD700 (13.5:1 — titles, scores, coins) ·
  retro cyan #00E1FF (11.9:1 — UI frames, pixel HUD, player) ·
  arcade crimson #FF4D73 (5.9:1 — danger, boss HP, critical damage).

TYPOGRAPHY
  Monospaced HUD (`Space Mono` / `retro_hud`) and blocky display (`retro_bold`) in UPPERCASE:
  "STAGE 2", "HP", "SCORE 35000", "GAME OVER".
  Boxes: `pixel_hud`, `rpg`, `glitch_rgb`, `chrome_80s`, `vhs_hud`, `combo_pop`, `neon`, `label`, `comic_3d`.
  Dialogue max 6 words, titles 1 to 4 words.

IMAGE LANGUAGE (Nano Banana 3 pixel-art lock · `pixel: True` Nearest-Neighbor scaling)
  16-bit console pixel art with ONE consistent pixel size across the whole canvas, crisp integer pixel edges,
  strictly zero anti-aliasing, dithered shading.
  Scenes: side-scrolling level backdrops or 3/4 top-down maps of the story's setting.
  Cut-outs: one character sprite or item sprite (coin, chest, potion, sword, key, flag) on flat pure magenta (#FF00FF),
  scaled by the engine with Nearest-Neighbor (`pixel: True`) so every pixel stays razor-sharp.

COMPOSITION
  HUD discipline with strict phone-safe margins (y >= 0.07 in 9:16, y + h < 0.70 above captions):
  stage/status HUD at top, sprite in the middle stage, live draining `hp_bar` / `metric_bar` or `rpg` dialogue below.

MOTION
  Game feel: glitch snaps, pop with crisp settle, horizontal side-scroll slide, `pixel_dissolve`, `iris`,
  `vhs_glitch`, and `crt_power` transitions. Camera: horizontal drift/pan or still (never blurry zooms on sprites).

SIGNATURE MOVES
  title screen · stage card · boss HP drain (`hp_bar`) · power meter (`metric_bar`) · RPG dialogue (`rpg`) ·
  fighting-game VS arena · VHS cold open / rewind · loot compare · score counter · world map · game over

AVOID
  smooth digital painting, 3D CGI, photographs, blurry upscaled pixels, mixed pixel sizes, anti-aliased sprite edges,
  real trademarked video-game characters, logos, or UI clutter inside generated images.
"""

NAME = "arcade"
LABEL = "Hybrid Retro (16-Bit Arcade + VHS/CRT)"
ALIASES = ["8bit", "16bit", "retro", "pixel", "retro_arcade", "retro_8bit", "arcade_8bit",
           "vhs", "synthwave", "retro_hybrid", "crt"]

PALETTE = {
    "canvas":  {"hex": "#10101C", "use": "night-navy console base and CRT perspective horizon grid"},
    "ink":     {"hex": "#F5F5FA", "use": "crisp HUD text (17.4:1 contrast)"},
    "muted":   {"hex": "#9B9BBA", "use": "secondary HUD labels and stage tags (7.0:1 contrast)"},
    "accent1": {"hex": "#FFD700", "use": "arcade gold: titles, scores, coins (13.5:1)"},
    "accent2": {"hex": "#00E1FF", "use": "retro cyan: pixel HUD frames, player bars (11.9:1)"},
    "accent3": {"hex": "#FF4D73", "use": "arcade crimson: danger, boss HP, critical hits (5.9:1)"},
    "stamp":   {"hex": "#FF4D73", "use": "GAME OVER / BOSS stamps"},
    "string":  {"hex": "#FFD700", "use": "paths on the level map"},
    "panel":   {"hex": "#18142A", "alpha": 238, "use": "double-bordered RPG dialogue boxes"},
    "rule":    "three console HUD accents (gold, cyan, crimson); sprites keep their own crisp 16-bit palette",
}

TYPE = {
    "title": "retro_bold", "label": "retro_hud", "number": "retro_hud", "caption": "retro_hud",
    "max_words": {"title": 4, "label": 4, "keyword": 6},
    "boxes": ["pixel_hud", "rpg", "glitch_rgb", "chrome_80s", "vhs_hud", "combo_pop", "neon", "label", "comic_3d"],
    "case": "upper",
}

MOTION = {
    "entrances": ["glitch_snap", "punch_zoom", "pop", "slide", "snap", "drop"],
    "camera": ["drift", "pan_right", "still"],
    "transitions": ["pixel_dissolve", "vhs_glitch", "crt_power", "iris", "whip", "flash", "cut"],
    "never": ["smooth_zoom on sprites", "blur", "shake loops"],
}

_NEG = ("no photograph, no photorealism, no 3D render, no smooth digital painting, no soft brush strokes, "
        "no anti-aliased edges, no blur, no mixed pixel sizes, no drop shadow, no text, no letters, no numbers, "
        "no captions, no watermark, no logo, no trademarked game characters, no UI")

STYLE = {
    "look": {
        "bg": (16, 16, 28),
        "bg_kind": "crt_grid",              # 16-bit perspective synth horizon + subtle scanlines
        "ink": (245, 245, 250),
        "muted": (155, 155, 186),
        "accent": (255, 215, 0),
        "accent2": (0, 225, 255),
        "accent3": (255, 77, 115),
        "stamp_color": (255, 77, 115),
        "string_color": (255, 215, 0),
        "panel": (24, 20, 42, 238),
        "caption": "arcade_hud",
        "asset_frame": "clean",
        "photo_frame": "card",
        "pixel": True,                      # nearest-neighbour scaling for razor-sharp sprites
        "scanlines": True,
        "scanlines_strength": 0.13,
        "letterbox": 0.0,
        "grade": "eq=contrast=1.12:saturation=1.18",
        "grain": 1,
        "vignette": True,
        "transition": "pixel_dissolve",
        "transitions": ["pixel_dissolve", "vhs_glitch", "crt_power", "iris", "whip", "cut"],
        "camera": "drift",
        "kicker_prefix": "STAGE",
        "title_font": "retro_bold",
        "big_font": "retro_bold",
        "number_font": "retro_hud",
        "label_style": "pill",
        "boxes": ["pixel_hud", "rpg", "glitch_rgb", "chrome_80s", "vhs_hud", "combo_pop", "neon", "label", "comic_3d"],
    },
    "prompt": {
        "lock": ("authentic 16-bit console era pixel art with a uniform integer pixel grid across the entire canvas, "
                 "crisp stair-stepped hard pixel edges, zero anti-aliasing, classic ordered dither shading, limited "
                 "palette of deep navy (#10101C), arcade gold (#FFD700), retro cyan (#00E1FF), and crimson (#FF4D73) "
                 "plus the subject's natural colours, identical sprite proportions and pixel scale in every image"),
        "clarity": ("ONE bold readable console-game moment: a clear pixel sprite silhouette or side-scrolling level "
                    "backdrop turning the topic into a game stage, dark open sky area reserved for HUD text"),
        "medium": "16-bit retro console video game pixel art, crisp integer pixel grid, dithered shading",
        "lighting": "pixel-art cel banding with ordered dithering shadows and a crisp 1-pixel rim highlight on the sprite",
        "palette": "deep navy night sky, arcade gold, retro cyan and crimson accents, rich disciplined 16-bit console palette",
        "camera": {"shot": "side-scrolling level view", "lens": "orthographic 2D game camera", "angle": "straight side view",
                   "movement": "horizontal side-scroll"},
        "mood": "adventurous, energetic, nostalgic, high-stakes arcade challenge",
        "quality": "razor-sharp nearest-neighbour pixel grid, clean ordered dithering, consistent pixel scale, zero blur",
        "negative": _NEG,
        "asset_medium": ("isolated 16-bit pixel art sprite of a single character or item on flat solid pure magenta, "
                         "crisp 1-pixel dark ink outline, uniform integer pixel size, hard un-antialiased edges, "
                         "ordered dither shading, zero shadow, zero glow, ready for nearest-neighbour scaling"),
    },
}

CENTERED = {"title_screen", "game_over", "vhs_tape", "vs_arena"}

LAYOUTS_16_9 = {
    "boss_stage": {
        "tag": (0.06, 0.065, 0.44, 0.05),
        "title": (0.06, 0.135, 0.44, 0.28),
        "label": (0.06, 0.46, 0.42, 0.11),
        "center": (0.52, 0.09, 0.44, 0.65),
    },
    "rpg_dialogue": {
        "tag": (0.06, 0.065, 0.26, 0.045),
        "center": (0.28, 0.12, 0.44, 0.42),
        "label": (0.10, 0.56, 0.80, 0.19),
    },
    "loot_card": {
        "tag": (0.06, 0.065, 0.88, 0.05),
        "title": (0.06, 0.125, 0.88, 0.14),
        "a": (0.10, 0.29, 0.35, 0.45),
        "b": (0.55, 0.29, 0.35, 0.45),
    },
    # big centred title, PRESS START line under it
    "title_screen": {
        "tag": (0.20, 0.12, 0.60, 0.05),
        "title": (0.12, 0.20, 0.76, 0.30),
        "label": (0.30, 0.56, 0.40, 0.09),
    },
    # HUD: stage name top-left, big score top-right, sprite in the middle
    "hud_score": {
        "tag": (0.05, 0.06, 0.40, 0.05),
        "stamp": (0.62, 0.055, 0.33, 0.12),
        "center": (0.30, 0.20, 0.40, 0.54),
        "l1": (0.05, 0.40, 0.22, 0.11),
    },
    # level map: wide map with a path, stage label
    "level_map": {
        "tag": (0.05, 0.06, 0.44, 0.05),
        "center": (0.08, 0.13, 0.84, 0.61),
    },
    "game_over": {
        "title": (0.12, 0.22, 0.76, 0.28),
        "label": (0.25, 0.54, 0.50, 0.09),
    },
    # Classic fighting-game VS showdown with dual HP bars & central glitch VS badge
    "vs_arena": {
        "tag": (0.06, 0.055, 0.40, 0.09),
        "stamp": (0.54, 0.055, 0.40, 0.09),
        "a": (0.05, 0.165, 0.38, 0.49),
        "b": (0.57, 0.165, 0.38, 0.49),
        "title": (0.44, 0.30, 0.12, 0.20),
        "label": (0.16, 0.675, 0.68, 0.085),
    },
    # 80s/90s VHS tape cold-open / flashback with chrome title & VHS HUD strip
    "vhs_tape": {
        "tag": (0.08, 0.09, 0.84, 0.07),
        "title": (0.08, 0.19, 0.84, 0.26),
        "center": (0.24, 0.47, 0.52, 0.27),
    },
}

LAYOUTS_9_16 = {
    # P1-4 fix: label safely placed at y=0.07 (clears phone status bar!), zero overlaps, max y=0.675 < 0.70
    "vs_arena": {
        "label": (0.06, 0.07, 0.88, 0.045),
        "tag": (0.06, 0.125, 0.88, 0.055),
        "a": (0.10, 0.19, 0.80, 0.16),
        "title": (0.25, 0.36, 0.50, 0.065),
        "b": (0.10, 0.435, 0.80, 0.16),
        "stamp": (0.06, 0.61, 0.88, 0.065),
    },
    "vhs_tape": {
        "tag": (0.08, 0.11, 0.84, 0.06),
        "title": (0.06, 0.19, 0.88, 0.20),
        "center": (0.10, 0.41, 0.80, 0.26),
    },
    "boss_stage": {
        "tag": (0.08, 0.075, 0.84, 0.04),
        "title": (0.08, 0.125, 0.84, 0.115),
        "center": (0.10, 0.255, 0.80, 0.345),
        "label": (0.08, 0.615, 0.84, 0.065),
    },
    "rpg_dialogue": {
        "tag": (0.08, 0.075, 0.84, 0.04),
        "center": (0.15, 0.135, 0.70, 0.34),
        "label": (0.08, 0.495, 0.84, 0.18),
    },
    "loot_card": {
        "tag": (0.08, 0.075, 0.84, 0.04),
        "title": (0.08, 0.125, 0.84, 0.115),
        "a": (0.12, 0.255, 0.76, 0.20),
        "b": (0.12, 0.475, 0.76, 0.20),
    },
    "title_screen": {
        "tag": (0.10, 0.19, 0.80, 0.04),
        "title": (0.08, 0.245, 0.84, 0.22),
        "label": (0.18, 0.495, 0.64, 0.07),
    },
    "hud_score": {
        "tag": (0.07, 0.07, 0.86, 0.035),
        "stamp": (0.20, 0.115, 0.60, 0.07),
        "center": (0.12, 0.20, 0.76, 0.38),
        "l1": (0.07, 0.595, 0.86, 0.07),
    },
    "level_map": {
        "tag": (0.07, 0.07, 0.86, 0.035),
        "center": (0.05, 0.12, 0.90, 0.54),
    },
    "game_over": {
        "title": (0.08, 0.25, 0.84, 0.20),
        "label": (0.15, 0.49, 0.70, 0.08),
    },
}

# Recipes are TEMPLATES: core/auto_edit.py fills every name / text / cue from the voice line it is used for.
RECIPES = {
    "title_screen": {
        "use_for": ["hook"], "layout": "title_screen", "bg": "crt_grid", "camera": "still",
        "transition": "pixel_dissolve",
        "items": [
            {"type": "keyword", "text": "STAGE 01 // START", "box": "pixel_hud", "slot": "tag", "at": "WORD"},
            {"type": "title", "text": "THE *QUEST*", "slot": "title", "at": "WORD"},
            {"type": "keyword", "text": "PRESS START", "box": "neon", "slot": "label", "at": "WORD"},
        ],
    },
    "stage_card": {
        "use_for": ["place", "hook"], "layout": "boss_stage", "bg": "SCENE_BG", "transition": "pixel_dissolve",
        "items": [
            {"type": "keyword", "text": "WORLD 1-1", "box": "pixel_hud", "slot": "tag", "at": "WORD"},
            {"type": "title", "text": "STAGE *1*", "slot": "title", "at": "WORD"},
            {"type": "asset", "name": "SPRITE_HERO", "slot": "center", "at": "WORD", "enter": "slide"},
        ],
    },
    "boss_reveal": {
        "use_for": ["reveal", "person", "object"], "layout": "boss_stage", "bg": "crt_grid",
        "transition": "iris",
        "items": [
            {"type": "keyword", "text": "WARNING // BOSS", "box": "pixel_hud", "slot": "tag", "at": "WORD"},
            {"type": "title", "text": "*BOSS* FIGHT", "slot": "title", "at": "WORD"},
            {"type": "asset", "name": "SPRITE_BOSS", "slot": "center", "at": "WORD", "enter": "drop"},
            {"type": "hp_bar", "label": "BOSS HP", "from": 100, "to": 35, "max": 100, "slot": "label", "at": "WORD"},
        ],
    },
    "rpg_dialogue": {
        "use_for": ["quote", "person"], "layout": "rpg_dialogue", "bg": "SCENE_BG", "transition": "pixel_dissolve",
        "items": [
            {"type": "keyword", "text": "NPC DIALOGUE", "box": "pixel_hud", "slot": "tag", "at": "WORD"},
            {"type": "asset", "name": "SPRITE_SPEAKER", "slot": "center", "at": "WORD", "enter": "pop"},
            {"type": "keyword", "text": "WHO GOES THERE?", "box": "rpg", "slot": "label", "at": "WORD"},
        ],
    },
    "loot_compare": {
        "use_for": ["compare", "object"], "layout": "loot_card", "bg": "crt_grid", "transition": "pixel_dissolve",
        "items": [
            {"type": "title", "text": "CHOOSE *ONE*", "slot": "title", "at": "WORD"},
            {"type": "asset", "name": "ITEM_A", "slot": "a", "label": "ITEM A", "at": "WORD", "enter": "pop"},
            {"type": "asset", "name": "ITEM_B", "slot": "b", "label": "ITEM B", "at": "WORD", "enter": "pop"},
        ],
    },
    "score_counter": {
        "use_for": ["number"], "layout": "hud_score", "bg": "crt_grid", "transition": "pixel_dissolve",
        "items": [
            {"type": "keyword", "text": "HIGH SCORE", "box": "pixel_hud", "slot": "tag", "at": "WORD"},
            {"type": "counter", "to": 35000, "prefix": "SCORE ", "slot": "stamp", "at": "WORD"},
            {"type": "asset", "name": "SPRITE_HERO", "slot": "center", "at": "WORD", "enter": "pop"},
        ],
    },
    "level_map": {
        "use_for": ["place", "list"], "layout": "level_map", "bg": "crt_grid", "transition": "iris",
        "items": [
            {"type": "kicker", "text": "WORLD MAP", "slot": "tag"},
            {"type": "photo", "src": "MAP_SCENE", "slot": "center", "frame": "card", "at": "WORD"},
        ],
    },
    "power_up": {
        "use_for": ["object", "list"], "layout": "boss_stage", "bg": "crt_grid", "transition": "pixel_dissolve",
        "items": [
            {"type": "title", "text": "POWER *UP*", "slot": "title", "at": "WORD"},
            {"type": "asset", "name": "ITEM_POWER", "slot": "center", "at": "WORD", "enter": "pop"},
            {"type": "metric_bar", "label": "ENERGY BOOST", "value": 92, "from": 20, "to": 92, "max": 100,
             "suffix": "%", "color": "accent2", "slot": "label", "at": "WORD"},
        ],
    },
    "game_over": {
        "use_for": ["outro"], "layout": "game_over", "bg": "crt_grid", "camera": "still", "transition": "crt_power",
        "items": [
            {"type": "keyword", "text": "GAME OVER", "box": "glitch_rgb", "slot": "title", "at": "WORD", "enter": "glitch_snap"},
            {"type": "keyword", "text": "CONTINUE? 9...", "box": "rpg", "slot": "label", "at": "WORD", "enter": "pop"},
        ],
    },
    # 80s/90s VHS tape cold-open with live camcorder HUD & chrome synthwave headline
    "vhs_cold_open": {
        "use_for": ["hook", "place"], "layout": "vhs_tape", "bg": "SCENE_BG", "camera": "drift",
        "transition": "vhs_glitch", "fx": "vhs_cam",
        "items": [
            {"type": "keyword", "text": "PLAY >  SP 1989", "box": "vhs_hud", "slot": "tag", "at": "WORD", "enter": "glitch_snap"},
            {"type": "keyword", "text": "THE SECRET TAPE", "box": "chrome_80s", "slot": "title", "at": "WORD", "enter": "punch_zoom"},
        ],
    },
    # Boss HP bar draining live on the plot-twist word + RGB glitch alert
    "boss_hp_drain": {
        "use_for": ["reveal", "number", "person"], "layout": "boss_stage", "bg": "crt_grid",
        "transition": "vhs_glitch",
        "items": [
            {"type": "keyword", "text": "CRITICAL HIT!", "box": "combo_pop", "slot": "tag", "at": "WORD", "enter": "punch_zoom"},
            {"type": "keyword", "text": "SYSTEM CRASH", "box": "glitch_rgb", "slot": "title", "at": "WORD", "enter": "glitch_snap"},
            {"type": "asset", "name": "SPRITE_BOSS", "slot": "center", "at": "WORD", "enter": "drop"},
            {"type": "hp_bar", "label": "BOSS HP", "from": 100, "to": 14, "max": 100, "slot": "label", "at": "WORD"},
        ],
    },
    # Synthwave 80s chrome hero stat + combo multiplier burst
    "synthwave_stat": {
        "use_for": ["number", "reveal"], "layout": "hud_score", "bg": "crt_grid", "transition": "iris",
        "items": [
            {"type": "keyword", "text": "COMBO x10!", "box": "combo_pop", "slot": "tag", "at": "WORD", "enter": "punch_zoom"},
            {"type": "counter", "to": 99000, "prefix": "+", "slot": "stamp", "at": "WORD"},
            {"type": "asset", "name": "SPRITE_HERO", "slot": "center", "at": "WORD", "enter": "pop"},
            {"type": "keyword", "text": "NEW RECORD", "box": "chrome_80s", "slot": "l1", "at": "WORD", "enter": "glitch_snap"},
        ],
    },
    # 90s VHS rewind flashback frame with camcorder overlay & RGB glitch
    "vhs_rewind_flashback": {
        "use_for": ["place", "quote"], "layout": "vhs_tape", "bg": "SCENE_BG", "camera": "still",
        "transition": "vhs_glitch", "fx": "vhs_cam",
        "items": [
            {"type": "keyword", "text": "<< REW  OCT 1994", "box": "vhs_hud", "slot": "tag", "at": "WORD", "enter": "glitch_snap"},
            {"type": "photo", "src": "ARCHIVE_SCENE", "slot": "center", "frame": "card", "at": "WORD", "enter": "glitch_snap"},
        ],
    },
    # Classic fighting-game VS screen with dual sprites & dual animated HP bars
    "arcade_vs_screen": {
        "use_for": ["compare"], "layout": "vs_arena", "bg": "crt_grid", "transition": "pixel_dissolve",
        "items": [
            {"type": "hp_bar", "label": "P1 POWER", "from": 20, "to": 92, "max": 100, "slot": "tag", "at": "WORD"},
            {"type": "hp_bar", "label": "P2 POWER", "from": 95, "to": 30, "max": 100, "slot": "stamp", "at": "WORD"},
            {"type": "asset", "name": "SPRITE_A", "slot": "a", "at": "WORD", "enter": "slide_l"},
            {"type": "asset", "name": "SPRITE_B", "slot": "b", "at": "WORD", "enter": "slide"},
            {"type": "keyword", "text": "VS", "box": "glitch_rgb", "slot": "title", "at": "WORD", "enter": "punch_zoom"},
            {"type": "keyword", "text": "ROUND 1 // FIGHT!", "box": "rpg", "slot": "label", "at": "WORD", "enter": "pop"},
        ],
    },
}

EXAMPLES = [f"{k}: RECIPES['{k}'] ({', '.join(v['use_for'])})" for k, v in RECIPES.items()]

BEAT_S = 1.2
MIX = {"scene": 0.55, "asset": 0.35, "reuse": 0.05, "text": 0.05}
MENU = {
    "scene": ["side-scrolling level backdrop of the story's place", "top-down 3/4 world map with a path",
              "boss arena", "dungeon or cave level", "pixel city street level", "pixel interior room (throne room, lab, office)",
              "title-screen sky with a distant landmark"],
    "asset": ["hero sprite (the main person as a game character)", "boss sprite (the problem / rival)", "NPC sprite (a witness, a helper)",
              "item sprite: coin / chest / key / potion", "weapon or tool sprite", "vehicle sprite", "flag / emblem sprite"],
}
ACCENTS = ["arcade-gold accent", "retro-cyan accent", "arcade-crimson accent"]

DESIGN = __doc__
