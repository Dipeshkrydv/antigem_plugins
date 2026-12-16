#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""sync_all_rules.py — Universal Skill Installer & Final Master Rule (V4.6) Synchronizer.

Powers `python3 studio.py install-skill` across macOS, Linux, Windows, and Android Termux.

Syncs ONE clean, up-to-date Final Master Rule (V4.6 / Plugin v4.6.0) across:
  1. Workspace rules & skill cards:
       AGENTS.md, AGENT.md, CLAUDE.md, GEMINI.md, SKILL.md, skills/2d_video_editing_studio.md
       (+ optional `studio.py styles --doc` refresh of STYLES.md and 6 style skill cards)
  2. Global AI agent skill harnesses (creating 2d-video-editing-studio/SKILL.md where parent exists):
       - ~/.gemini/config/skills/2d-video-editing-studio/SKILL.md  (AntiGem / Antigravity / Gemini)
       - ~/.gemini/config/rules/GEMINI.md                          (Global Gemini user rule)
       - ~/.agents/skills/2d-video-editing-studio/SKILL.md         (OpenAgents / Paradev)
       - ~/.claude/skills/2d-video-editing-studio/SKILL.md         (Claude Code)
       - Bundled sub-skills in skills/*/SKILL.md (strictly preserving any user symlinks!)
  3. Installed AntiGem extension copy (with `--sync-plugin`):
       - ~/extensions/2d-video-editing-studio (preserves `.antigem-source.json` & `projects/`)

Usage:
    python3 scripts/sync_all_rules.py                    # sync workspace + global skills + security audit
    python3 scripts/sync_all_rules.py --sync-plugin      # also mirror into ~/extensions/2d-video-editing-studio
    python3 scripts/sync_all_rules.py --check [--strict] # read-only version & drift check across all targets
    python3 scripts/sync_all_rules.py --local            # sync workspace files only (skip home dir)
"""
from __future__ import annotations

import argparse
import filecmp
import json
import os
import re
import shutil
import subprocess
import sys

PLUGIN_ID = "2d-video-editing-studio"
PLUGIN_VERSION = "4.6.0"

WORKSPACE_DIR = os.environ.get(
    "STUDIO_WORKSPACE_DIR",
    os.path.dirname(os.path.dirname(os.path.abspath(__file__))),
)

SKIP_MIRROR_DIRS = frozenset({
    ".git", "projects", "backups", "__pycache__", ".pytest_cache", "node_modules", "_stills",
})
SKIP_MIRROR_FILES = frozenset({
    ".antigem-source.json", ".DS_Store",
})

SKILL_FRONTMATTER = f"""---
name: 2d-video-editing-studio
description: Universal autonomous 2D & 2.5D/3D video studio (v{PLUGIN_VERSION}) built for 1M+ creators: 6 official styles (92 lint-verified recipes), Global Zero-Repetition Anti-Boring Engine (zero back-to-back transitions/camera moves/6 rotating 3D diorama trajectories/layouts/entrances + ANTI-REPETITION VIOLATION gate), Vox V4.6/V5.1 3-Mode Full-World 3D Diorama (ground_plane=auto, towering monuments, grounded auto_wheel vehicles + tire-contact shadows, Nano Banana 3 transparent portraits, vox_pill captions, VOX QUALITY VIOLATION gate), Noir V4.2 Image-First 35mm (letterbox=0.0, gentle bg_blur=7.5), Finance V4.4 cinema_blend, Universal 14-Archetype Multi-Character Designer (`studio.py character` — 10,000+ looks + custom prompts + CHAR_01..CHAR_04 casts), V4.6 Cutout Edge Scanner (BOXY_CHOPPED/MAGENTA_BLEED/JAGGED_HALO), Phase-1 STYLE_REF+CHAR_XX+LOC_XX lock, 5-20+ min engine, silky 30fps animations, 10-pack topic fonts, 0.0ms Whisper+2ms acoustic sync, `studio.py install-skill`, and resumable -14 LUFS rendering.
---
"""

QUICK_CARD_FRONTMATTER = f"""---
name: 2D Video Editing Studio
description: Universal autonomous 2D & 2.5D/3D video studio (v{PLUGIN_VERSION}): 6 official styles (92 recipes), Global Zero-Repetition Anti-Boring Law (6 rotating 3D diorama moves + ANTI-REPETITION gate), Vox V4.6/V5.1 3D Ground Plane + Auto-Wheel + Nano Banana 3 Portraits, Noir V4.2 Image-First 35mm, 14-Archetype Multi-Character Designer, V4.6 Cutout Edge Scanner, 30fps smooth animations, 0.0ms Whisper+acoustic sync, `studio.py install-skill`, and resumable 5-20+ min rendering.
version: {PLUGIN_VERSION}
---
"""

FINAL_MASTER_RULE = f"""# 2D Video Editing Studio — Final Master Rule (V4.6 / Plugin v{PLUGIN_VERSION})

> Works on **Android (Termux / AntiGem)** and **Desktop (macOS / Linux / Windows)**.
> Full style details: [`STYLES.md`](./STYLES.md) · Variety budgets: [`CREATIVE_DIRECTOR.md`](./CREATIVE_DIRECTOR.md).

---

## 1. Simple Human Language & 11–15 Audience Rule
- **Talk simple:** Keep chat replies short, clear, and friendly. Never dump giant walls of jargon.
- **Write for ages 11–15:** Every script must sound like a smart, friendly human talking to an 11 to 15 year old — short sentences, everyday words, fun real-life examples, strong hooks, and zero boring textbook or corporate words.

---

## 2. Smart Intake — Ask Only Missing Basics (Never Too Many Questions)
- **Interactive Chat (Mode A):** Skip anything the user already told you. Ask ONLY what is missing in **ONE short card**:
  1. **Style** (6 Official Trained Styles: `finance`, `vox`, `stickman`, `noir`, `doodle`, `arcade`)
  2. **Topic** *(or run live `studio.py trends --read` to search & read a hot real-time topic)*
  3. **Duration** (`45–60s` Short, `2–5 min`, or `10–20 min` Long Video)
  4. **Language** (English, Hindi, Hinglish, etc.) & **Aspect Ratio** (`16:9` or `9:16`)
  5. **BG Music?** (`Yes` / `No`) & **SFX (Sound Effects)?** (`Yes` / `No`)
  6. **Voiceover?** (`Free Edge TTS ($0)`, `Cartesia Sonic 3.6`, or `Your Own Audio File`)
  7. **Asset Generator?** (`DeepX Google Flow MCP ($0)`, `Anti-Gravity Agent Loop`, `Smart Hybrid (Flow + Loop)`, or `Paid Gemini API`)
- **Conditional Card 2 (ONLY if DeepX Google Flow MCP or Smart Hybrid is chosen):**
  - Run `deepx_check_login` first (if `LOGIN_REQUIRED`, tell them to sign in and wait).
  - Ask **once**: **Agent Mode (`<=24`/part)** or **Standard Mode (per-asset + auto Agent fallback)**.
  - *(If **Anti-Gravity Agent Loop** or **Paid Gemini API** is chosen, **skip Card 2** — zero extra questions!)*
- **Zero questions after that** — run the full pipeline and render the final video (`master.mp4`) on autopilot.
- **CLI / Headless (Mode B):** Ask zero questions. Read flags/files and run straight through.
- **No legacy tools:** Never call `kokoro_vo.py`, `whisper_align.py`, `flow-auto`, or `ws://127.0.0.1:8792`.

---

## 3. Real-Time Trending Topic Search & Deep Reader (`studio.py trends` / `read-topic`)
- When the user needs a topic or wants a researched viral script, run live search + deep read (`$0`, no API key):
  ```bash
  python3 studio.py trends --style <style> --read [--pick 1] [--duration 60|600|1200] [--project projects/<name>]
  python3 studio.py read-topic "<topic or article URL>" --style <style> [--project projects/<name>]
  ```
- Searches live **Google Trends, Google News, Wikipedia Top Views, and Reddit**, **reads the real article/Wikipedia/Reddit facts and numbers**, and saves `TOPIC_RESEARCH.md` + `TOPIC_RESEARCH.json` straight into the project so Antigravity writes a real, factual, 11–15 friendly script (never guessing from a headline).

---

## 4. Six Official Trained Styles (Pick 1 Per Video — 92 Verified Recipes, 100% Full-Feature Execution Law)
- **FULL-FEATURE COMPLETENESS MANDATE (NEVER SKIP A SINGLE FEATURE):** Whenever ANY user selects one of the 6 styles below, you MUST execute **100% of that style's dedicated director (`story_director.py`), visual FX, 3D/camera choreography, typography, caption gates, Phase-1 anchors (`STYLE_REF`+`CHAR_XX`+`LOC_XX`), 0.0ms Whisper+acoustic sync, `-14 LUFS` audio/SFX mix, and pre-flight QC/anti-repetition/cutout gates** — NEVER strip features, fall back to plain slides, or skip steps! Always read the chosen style's dedicated sub-skill (`skills/cinematic-documentary/SKILL.md`, `skills/retro-hybrid/SKILL.md`, `skills/vox-doc/SKILL.md`, `skills/stickman-hybrid/SKILL.md`, `skills/hand-drawn-doodle/SKILL.md`) before directing.
Lock ONE style per project (`studio.py styles` / `studio.py recipes <style>` — 6 official trained styles, 92 lint-verified recipes):
1. **`finance`** *(V4.4 Hybrid · 20 recipes)* — High-detail 2D cel-shaded cartoon storytelling (zero photorealism, zero goofy slapstick) + mixed 3D cinema data widgets (`odometer`, `spline_chart`, `bar_chart`, `calc_card`, `balance_scale`, `kpi_ring`, `clock`, `fly`), **seamless VFX `cinema_blend` optical compositing** (light-wrap + grounded floor shadows + `blur_focus` entrances — NEVER dummy cutout stickers!), bold underlined typography (zero tiny AI kickers), automatic Phase-1 `STYLE_REF`+`CHAR_01`+`LOC_XX` lock, and `--visual-mode auto | cartoon_only | explain_only`. Never hardcode a preset character — follow the user's script.
2. **`vox`** *(V4.6 / V5.1 3-Mode Full-World 3D Camera Diorama · 8 pure diorama recipes · aliases: `box`, `box_paper`, `documentary`)* — **IRON LAW:** EVERY 3–4s Vox/Box scene MUST be a full-bleed, smoothly animated multi-plane `diorama_3d` world (`vox_white`, `vox_mix`, `vox_dark`) with **psychological real-world scale & grounded 3D perspective land (`ground_plane: "auto"`)**: drifting clouds (`z: 0.22`) + seamless `tile_x: true` misted horizon (`z: 0.40`, `ground_fade: true`) + **perspective scrolling road/stone ground plane** (`z: 0.515`) + **towering monumental buildings/landmarks** (`z: 0.68`, `h: 0.82–0.86`, `y: 0.90`, `role: "monument"`, `ground_shadow: true`) + **real-scale grounded road vehicles** (`z: 0.96`, `h: 0.28–0.32`, `y: 0.92`, `role: "vehicle"`, `auto_wheel: true`, `move_x`, dual tire-contact occlusion shadows, smoky automotive window keying) + **flush uncropped Rule-of-Thirds portraits** (`z: 1.00`, `h: 0.58–0.62`, `y: 1.00`, `x: ±0.24`, `role: "character"`, `grade: "match_mode"`, seamless `cinema_blend` compositing — NEVER white sticker halos!) + swaying DoF foreground foliage (`z: 1.48`, `blur: 2.6`) + at most ONE auto-fit non-clipping Z-sandwiched gold year/date (`{{"type": "bigtext", "z_plane": "behind", "slot": "back", "color": "accent2"}}`) + `"captions": "vox_pill"` + `"cue_lead": 0.0` (voice-locked `stops[].at`).
   - **STRICTLY FORBIDDEN IN VOX/BOX (`VOX QUALITY VIOLATION` hard gate):** ZERO lone floating cutouts in empty white/black voids, ZERO toy-sized buildings dwarfed by giant floating cars, ZERO yellow/red `arch_orb` circles (`shape: "ring"`), ZERO `light_cone` dotted triangles (`shape: "cone"`), ZERO cropped `paper_fade` sky boxes, ZERO `torn` chin strips, ZERO white `"captions": "box"` plates on dark backgrounds, and ZERO pink/magenta unkeyed car windows.
   - **Copy-Ready V4.6 `diorama_3d` Scene Blueprint (rotate across all 6 diorama camera moves!):**
     ```json
     {{"id":"01","at":"@01","bg":"vox_sky_white","layout":"diorama_stage","look_preset":"vox_white","camera":"diorama_3d","transition":"cut",
      "diorama_3d":{{"enabled":true,"diorama":true,"mode":"white","ground_plane":"auto","move":"dolly_in","stops":[{{"t":0.0,"x":-0.14,"z":0.98,"yaw":-1.6}},{{"at":"KEYWORD","x":0.02,"z":1.06,"yaw":0.4,"hold":0.06}},{{"t":1.0,"x":0.14,"z":1.12,"yaw":1.6}}],
      "layers":[{{"src":"procedural_clouds","z":0.22,"drift_vx":0.022,"y":0.22,"h":0.30}},{{"src":"HORIZON_PLATE","z":0.40,"y":0.78,"h":0.60,"tile_x":true,"ground_fade":true,"grade":"match_mode"}},{{"src":"TOWERING_LANDMARK","z":0.68,"x":-0.04,"y":0.90,"h":0.84,"role":"monument","ground_shadow":true,"grade":"match_mode"}},{{"src":"ROAD_VEHICLE","z":0.96,"x":0.0,"y":0.92,"h":0.30,"role":"vehicle","auto_wheel":true,"move_x":[-0.18,0.16],"ground_shadow":true,"grade":"match_mode"}},{{"src":"NB3_PORTRAIT","z":1.00,"x":0.24,"y":1.00,"h":0.60,"role":"character","hero":true,"ground_shadow":true,"grade":"match_mode"}},{{"src":"FG_TREES","z":1.48,"x":0.46,"y":0.99,"h":0.62,"blur":2.6,"sway_deg":1.5,"grade":"match_mode"}}]}},
      "items":[{{"type":"bigtext","text":"1998","z_plane":"behind","slot":"back","color":"accent2"}}]}}
     ```
3. **`stickman`** *(V4.5 Hybrid · 16 recipes)* — Full-color 2D cartoon scenes, 14-archetype Universal Multi-Character cast (`CHAR_01..CHAR_04`), die-cut stickers, scene-palette-derived `stickman_card`s, living camera (`breath`/`dolly_drift`/`punch_react`), 10-pack topic-adaptive fonts, zero burnt-in captions.
4. **`noir`** *(V4.2 Pure Image-First 35mm Cinema · 14 recipes)* — **80–85% pure full-bleed animated 35mm imagery** (`items: []`, `letterbox: 0.0` — 100% edge-to-edge framing, zero black gaps), non-repeating 3D pinhole parallax (`depth25d`/`tilt_3d`) & directional slides (zero zoom-pumping cuts), typography ONLY at Start/Chapters, rare middle highlights (`>=5` scenes apart, gentle `bg_blur: 7.5`), and clean theatrical closing title (ZERO black redaction bars, ZERO white Polaroids, ZERO clutter boxes; PG-13 safe for ages 11–15).
5. **`doodle`** *(V5.1 Broadcast Sketchbook Cinema · 20 recipes)* — Full-bleed hand-drawn ink & marker/watercolor worlds + 4 tactile modes (`doodle_notebook`, `doodle_chalkboard`, `doodle_blueprint`, `doodle_kraft`), **prestige upright studio fonts (`InterDisplay-Black` / `InterDisplay-ExtraBold`)**, **Apple optical `blur_reveal` titles**, **silky 2-phase Ink-First → Color-Wash `sketch_draw`**, weightless 2.5D parallax `float`, **live self-drawing `doodle_circle` & `highlighter`**, mind-maps, `state_swap` flips, and animated charts.
6. **`arcade`** *(V4.6 Hybrid Retro · 14 recipes)* — Dedicated `story_director` retro engine: 16-bit pixel stages/sprites + live 80s/90s VHS camcorder viewfinder (`vhs_cam`, `vhs_hud`), metallic `chrome_80s` & `glitch_rgb` headlines, animated 16-bit `hp_bar`s, `combo_pop` badges, `rpg` dialogue boxes, `tilt_3d` sprites, `arcade_hud` captions (OFF on Intro/Outro), and `crt_power`/`vhs_glitch`/`pixel_dissolve` transitions.

---

## 5. Universal Multi-Character Designer (`studio.py character`) + Consistency Lock + V4.6 Cutout Quality Gate
- **ZERO DUMMY / PLACEHOLDER ART LAW:** NEVER draw cheap PIL circles, boxes, or fake programmatic stick-figures as hero art or demo visuals. EVERY scene, character, and prop MUST be generated by a real AI image engine (**Google Flow Nano Banana 3 MCP** default, **Anti-Gravity Agent Loop**, or **Paid Gemini API**).
- **NEVER USE ONE SINGLE HARDCODED STICKMAN OR CHARACTER (`core/character_designer.py`):**
  This is a **universal agent built for 1M–2M+ creators** — every creator's video MUST look original and follow the user's exact request, NEVER recycling one generic stickman every time:
  1. **User's Explicit Character ALWAYS Wins 100%:** Whenever the user describes a character (age, gender, hair, hoodie, glasses, outfit, vibe, or uploads a reference image), pass `--character "<description>"` to `studio.py character` or `studio.py direct` and build the Phase-1 master portrait directly from their instructions.
  2. **14 Universal Studio Character Archetypes × 12 Curated Accent Palettes (`10,000+` Unique Looks):** Auto-selected by topic & deterministically varied per project (`python3 studio.py character --list`):
     - `street_cap_creator` (cap + fitted tee + chinos + sneakers — creator/lifestyle/tutorials)
     - `hoodie_genz` (spiky hair/hood + oversized streetwear hoodie — psychology, mindset, self-improvement)
     - `raincoat_storyteller` (canary raincoat + umbrella + tousled hair — rainy-night atmospheric storytime)
     - `hustle_suit_tie` (crisp shirt + bold tie / shades — finance, money, corporate satire)
     - `ancient_era_scholar` (era-matched Roman/Greek/Mughal/Medieval tunic, cloak & sandals — history & empires)
     - `professor_scientist` (round glasses + white lab coat + clipboard — science, medicine, AI research)
     - `anime_shinobi_hero` (spiky anime hair + headband + layered action tunic — gaming, anime, strategy, epic)
     - `gym_fitness_hustler` (athletic tank top + dumbbells / comedic buff-arms flex — fitness, discipline, sports)
     - `indie_deadpan_storytime` (messy dark hair + dry deadpan eyes + dark tee — coding, tech rants, storytime)
     - `shadow_silhouette_noir` (solid jet-black ink silhouette + luminous white oval eyes — dark psychology, mystery, espionage)
     - `cozy_beret_narrator` (plaid beret/beanie + round glasses — books, culture, travel, warm essays)
     - `warm_editorial_round` (warm skin-toned round head + clean tunic — ages 11–15 human storytelling)
     - `teen_casual_shorts` (3-hair tuft + oversized tee + cuffed denim shorts + white sneakers — teen/student stories)
     - `minimal_sketch_classic` (crisp 2-hair minimalist ink pantomime — trivia, paradoxes, fast comedy)
  3. **Automatic Multi-Character Casts (`CHAR_01..CHAR_04`):** When a script features multiple roles (Protagonist + Boss, Scientist, Mentor, Friend, Ruler, Rival, Family), `character_designer.py` extracts names strictly from `script_text` and creates distinct Phase-1 2K single-pose portraits (`CHAR_01..CHAR_04`) with contrasting silhouettes & accent colors saved to `CAST.json`.
  4. **Quick Character Commands:**
     ```bash
     python3 studio.py character --list
     python3 studio.py character --project projects/<name> --style stickman
     python3 studio.py character --project projects/<name> --prompt "teen girl in teal hoodie with headphones"
     python3 studio.py character --project projects/<name> --archetype hoodie_genz --count 3
     ```
- **Universal Phase-1 → Phase-2 Consistency Lock (ALL 6 Styles — Automatically Enforced in `story_director.py`, `worker.js`, `shot_lint.py`):**
  - **Phase 1 (Lock Anchors First):** Generate `STYLE_REF` + every recurring character portrait (`CHAR_01..CHAR_04`) + every recurring place/room plate (`LOC_01..LOC_06`) before regular shots.
  - **Phase 2 (Attach Multi-Refs to Every Shot):** Put comma-separated refs (`STYLE_REF,CHAR_01[,CHAR_02],LOC_01`) in `ELEMENTS.tsv` (`ref` column) or `antigravity-loop-manifest.json`. `prune_unused_shots()` preserves full transitive anchor chains (NEVER strips `STYLE_REF`/`CHAR_*`/`LOC_*`). Keep immutable Character DNA + single-pose Anti-Lineup lock (never split turnaround grids).
  - **Generation Paths (Zero Manual Pasting):**
    - **Path A — Built-in DeepX Google Flow (`$0` default):** `Nano Banana 3 -> Pro -> 2.1 -> Anti-Gravity Loop` cascade via `studio_generate_assets` / `studio.py generate` (alias: `studio.py assets`). Keyed RGBA assets (`core/key.py`) composite via **`cinema_blend` VFX optical light-wrap + grounded floor shadows** on `finance`/`vox` (NEVER dummy white sticker cutout borders!).
    - **Path B — Anti-Gravity Bulk Loop (`scripts/antigravity-bulk-loop.py`):** Resumable parallel loop (`4–6` workers Android, `12–16` Desktop) with `style_anchor`, `character_refs`, `location_refs`, and `bulk-checkpoint.json`.
    - **Smart Hybrid (Best for Characters + Long Videos):** `studio.py loop-manifest --route hybrid` sends hero character/location scenes to Google Flow and cutouts/props to Anti-Gravity Loop in parallel.
    - **Path C (Optional):** Direct Gemini API (`GEMINI_API_KEY` + `gemini-nano-banana-3`, native RGBA).
- **Nano Banana 3 Transparent Portrait Law & V4.6 Cutout Edge Quality Gate (`studio.py consistency`):**
  - Run `python3 studio.py lint` AND `python3 studio.py consistency` before render.
  - **NEVER use Apple Silicon / Vision / `rembg` background removal on raw cropped web photos** (creates ugly chopped shoulders & boxy cutouts).
  - Automatically scans every `elements/cut/*.png` for **`BOXY_CHOPPED_CUTOUT`**, **`MAGENTA_BLEED`** (`>0.35%` pink/magenta fringe), and **`JAGGED_HALO_CUTOUT`** (staircase halos).
  - Regenerate any flagged portrait by passing the raw reference into **Google Flow Nano Banana 3** with a clean, full-torso, BOTH-shoulders-uncropped editorial portrait prompt on solid `#FF00FF` chroma magenta, then key with `core/key.py` (`--regen` any flagged shots!).

---

## 6. Long Videos (5 to 20+ Min Rule — Zero "Empty-Empty" Scenes!)
For any video **5 minutes or longer** (5m, 10m, 15m, 20m+):
1. **Chapter-by-Chapter Writing:** Build the script and storyboard in **2–3 min chapters** (~140–160 words/min), then combine into one master `LINES.tsv`, `SHOTS.json`, and `EDIT.json`. **NEVER summarize or starve later minutes.**
2. **Zero-Empty-Scene Visual Density + Smart Cast & Location Reuse:** Lock `1 STYLE_REF + 1–4 CHAR_XX + 4–6 LOC_XX` in Phase 1. Generate fresh unique scene plates on **>= 60% of scenes** (`idx % 2 == 0` + hooks/story/climax/act openers) and on alternating beats pair a locked `LOC_XX` plate or scene-derived `stickman_card` with a **bespoke script-matched hero cutout (`ct_sNN_...`) or animated data/number widget** (`>= 65%` visual asset coverage, visual beat every `1.5–3.0s`, **ZERO empty scenes**).
3. **Smart Hybrid + Checkpoints:** Use `--route hybrid` (or Anti-Gravity Loop) so hundreds of assets resume cleanly if interrupted.
4. **Voice for Long Videos:** Per-line `vo_parts/` cache avoids re-generating unchanged lines. If Cartesia free quota is low, use `$0` unlimited **Edge Neural TTS** (`--provider edge`).
5. **Music Arc (if BG Music = Yes):** Switch crossfaded music tracks every `3–4 min` (`bed_01..bed_05`) so 10–20 min videos stay fresh.
6. **Split & Lossless Single-Bed Join (Flat `<180 MB` RAM):**
   ```bash
   python3 studio.py split --project projects/<name> --part-sec 120 --render
   python3 studio.py join  --project projects/<name> --out master.mp4
   ```
   *(Auto-resumes already finished parts; pass `--force` only to re-render. Joins video-only 30fps CFR chunks with `-c:v copy` over ONE seamless `-14 LUFS` `mix.wav`.)*

---

## 7. Global Zero-Repetition Anti-Boring Law (ALL 6 Styles — Hard Gate)
Auto-enforced by `variety.py`, `story_director.py`, and `auto_edit.py` and gated by **`ANTI-REPETITION VIOLATION`** in `render.py` (`studio.py check` / `render`) — EVERY scene must feel fresh, surprising, and non-template across **all 6 official styles**:
1. **ZERO Back-to-Back Transitions (No A→A and No A→B→A Ping-Pong):** NEVER repeat the same transition on consecutive scenes or bounce A→B→A. Rotate cleanly across each style's optical transition pool (`whip_paper`, `smooth_zoom`, `smooth_glide`, `luma_wipe`, `film_burn`, `swish_wipe`, `iris_reveal`, `anamorphic_wipe`, `pixel_dissolve`, `dip`, `fade`).
2. **ZERO Back-to-Back Camera Moves or 3D Diorama Trajectories:** NEVER repeat consecutive 2D camera paths (`push_in`, `drift`, `dolly_drift`, `breath`, `punch_react`, `depth25d`, `tilt_3d` — zero zoom-pumping!). In `diorama_3d` (`vox`/`box`), rotate across all **6 distinct 3D camera moves**:
   - `dolly_in` · `yaw_orbit` · `road_pan` · `pull_reveal` · `low_sweep` · `horizon_drift`
3. **ZERO Back-to-Back Layouts, Hero Placement Sides, or Item Entrance Animations:** Never stack identical layouts consecutively; alternate hero placement sides (`hero_left` ↔ `hero_right` / `x: -0.24` ↔ `+0.24`); rotate item entrances (`rise`, `pop`, `drop`, `slide`, `snap`, `slide_l`, `fade`, `blur_focus`, `punch_zoom`, `glitch_snap`) so no two neighboring scenes share the same motion signature.
4. **Full Variety Matrix:** See [`CREATIVE_DIRECTOR.md`](./CREATIVE_DIRECTOR.md) for per-style transition/camera/entrance matrices and motif budgets (`rubber` max 2, gap >=3; `seal` 1; `tape`/`scrawl`/`tab` 3; `burst`/`circle`/`underline` 2).

---

## 8. Complete 30fps Smooth Animation Guide, 0.0ms Whisper Sync, Audio & Skill Installer
Every video defaults to **silky 30fps (`fps: 30`, `CAM_FPS: 30`)** with critically-damped easing (`Image.BICUBIC`, zero 12fps camera stutter, zero Nyquist jitter):
- **Visual & Camera Motion:** `breath`, `dolly_drift`, `punch_react`, `push_in`, `drift`, `diorama_3d` (`ground_plane: "auto"`, dual contact shadows, `auto_wheel`), `depth25d`, `bg_focus: true` rack-focus (`5.2px` blur + `16%` dim), `cuts`, `bg_events`.
- **Cutout Animation:** `squash_pop`, `crash_in`, `float`, Rule-of-Thirds `hero_right`/`hero_left`/`auto` face-safe placement, auto `match_scene_lighting`, dark-scene warm specular rims, `state_swap`.
- **Text Animation & 10-Pack Topic-Adaptive Fonts:** `ae_slide_up`, `ae_scale_blur`, `blur_reveal`, `word_pop`, `char_reveal`, `highlight_sweep`, `stickman_tag` + `resolve_topic_fonts()` (**never reuse one static font across different topics**; crisp upright Latin + Nepali/Hindi Devanagari via HarfBuzz `libass`). Scene-palette-derived dimensional cards (`derive_card_palette()`, never flat snow-white). Max 2 short text items/scene.
- **Number & Data Animation (30fps Smooth):** `odometer`, `counter` (smooth cubic-out roll + fade/glide entrance + `stickman_tag`), `spline_chart`, `bar_chart` / `bar_race`, `kpi_ring`, `calc_card`, `balance_scale`, `psychology_meter`.
- **Captions & Transitions:** 0.0ms phrase start + silky `0.09s` cubic fade-in & fade-out (`off` on `stickman`, auto-styled elsewhere) + optical `smooth_glide`, `smooth_zoom`, `whip_pan_blur`, `smooth_morph`, `swish_wipe`, `iris_reveal`, `whip_paper`, `anamorphic_wipe`.
- **0.0ms Whisper & 2ms Acoustic Onset Sync (`studio.py sync`):** `faster-whisper` (`vad_filter=True`, `beam_size=5`, auto-inferred script language, fallback to `openai-whisper`) + Monotonic Fuzzy Devanagari/English DP + pure-NumPy 2ms acoustic onset snapping + Edge-TTS MP3 priming-delay correction + `cue_lead: 0.0` frame-exact lock → **0.0ms visual == voice == SFX parity**.
- **COMPULSORY Anti-Robot Humanized Voice, Silence Remover & Studio Mastering Law (NON-NEGOTIABLE — EVERY VIDEO):** NEVER ship flat, monotone, or robotic audio! Every voiceover MUST run automatically through the full humanized stack (`core/voice.py` + `core/cartesia_tts.py`): **Cartesia Sonic 3.6** (`2026-08-14` native `generation_config`, `--emotion auto` 3-act acting arc, 58 emotions, **31 Emotive/Hindi voices**: `kyle`, `leo`, `maya`, `tessa`, `monica`, `gavin`, `jace`, `brandon`, `finn`, `ariana`, `anuj`, `dev`, `siya`, `rohan`, `kabir`) -> `$0` Edge Neural TTS (`--provider edge`) -> User Audio (`--input-audio VO.wav` + `studio.py sync`). **COMPULSORY on every take:** automatic breath-aware dead-air silence removal (`remove-silence` / PyDub / Librosa / zero-dep NumPy), per-line RMS continuity leveling, 12ms cosine edge fades, `-60 dBFS` studio room-tone air, **`human-warm` 2-pass `-14 LUFS` mastering**, and **Anti-Boring Expression Score Gate** (target `>= 65/100 HUMAN_EXPRESSIVE`; re-direct if `< 52`). Save `"audio": {{"bgm": true/false, "sfx": true/false}}` and/or `--no-bgm` / `--no-sfx`; velvety cinema VO bus + vocal-pocket EQ ducked BGM + deduped foley SFX master to **-14 LUFS / -1.5 dBTP**. Full toolbelt: `remove-silence`, `voice-polish`, `voice-director`, `sfx-spot`, `sfx-index`, `ref-audio`.
- **1-Command Skill & Plugin Installer (`studio.py install-skill`):**
  ```bash
  python3 studio.py install-skill --check            # check sync/drift across workspace, global skills & plugin
  python3 studio.py install-skill --sync-plugin      # install/sync all rules, global skills & installed AntiGem plugin
  ```
- **Quick Pipeline:**
  ```bash
  python3 studio.py doctor && python3 studio.py new projects/<name>
  python3 studio.py trends --style <style> --read --project projects/<name>
  python3 studio.py character --project projects/<name> --style <style> [--prompt "..."]
  python3 studio.py script-audit --project projects/<name>
  python3 studio.py voice --project projects/<name> --voice anuj --lang en
  python3 studio.py sync  --project projects/<name>
  python3 studio.py direct --project projects/<name> --style <style> --aspect 16:9
  python3 studio.py lint   --project projects/<name>
  python3 studio.py generate --project projects/<name> --mode agent   # or `assets` / `loop-manifest --route hybrid`
  python3 studio.py key --project projects/<name>
  python3 studio.py consistency --project projects/<name>
  python3 studio.py sync-audit --project projects/<name> && python3 studio.py pacing --project projects/<name> && python3 studio.py qc --project projects/<name>
  python3 studio.py mix --project projects/<name> [--no-bgm] [--no-sfx]
  python3 studio.py render --project projects/<name> --fast           # for >=5m use `split --part-sec 120 --render` + `join`
  ```
- **Show Final Output Inline (AntiGem Native Preview — never raw HTML video tags):**
  ```markdown
  ![Storyboard QC Sheet](/abs/path/to/project/_stills/sheet.jpg)
  ![Final Master](/abs/path/to/project/master.mp4)
  ```

---

## 9. Parallel Sub-Agent Acceleration (Mandatory for Faster Motion Graphics & Production)
Never do large motion-graphic builds, multi-chapter storyboards, or bulk asset/QA work slowly one-by-one when tasks can run in parallel. **Actively fan out multiple specialized sub-agents (`invoke_subagent` / `run_workflow`)** to cut total build time by 3–5×:
1. **Motion-Graphic Development & Engine Upgrades (Parallel Builders):**
   - Split independent motion-graphic tasks across parallel sub-agents with **disjoint file/module ownership** (e.g., Sub-Agent A builds new animated widgets/charts, Sub-Agent B builds custom transitions/camera FX, Sub-Agent C builds style recipes & prompt contracts, Sub-Agent D writes & runs visual QC + `selftest` verification).
2. **Parallel Chapter Writing & Storyboarding (Especially 5–20+ Min Videos):**
   - Fan out **3–6 chapter sub-agents in parallel** so each sub-agent writes its own 2–3 min chapter (`chapter_01..06`), shot list, and motion-graphic choreography concurrently — then the coordinator merges them cleanly into one master `LINES.tsv`, `SHOTS.json`, and `EDIT.json`.
3. **Parallel Voice + Asset Generation + Keying:**
   - Run **voiceover synthesis (`studio.py voice`)** in parallel with **Phase-1 anchor generation (`STYLE_REF`, `CHAR_01..`, `LOC_01..`)**.
   - Once Phase-1 anchors lock, fan out **Phase-2 asset generation across parallel workers/sub-agents** (`scripts/antigravity-bulk-loop.py` via `run_workflow`, 4–6 workers on Android / 12–16 on Desktop, or Smart Hybrid Flow + Loop running simultaneously).
4. **Parallel Audit, Pre-Flight QC & Chunk Verification:**
   - Run independent audits (`script-audit`, `consistency`, `sync-audit`, `pacing`, `qc`) and independent visual-still checks in parallel before final render/join.
5. **Zero-Conflict Coordination Rule:**
   - Give every sub-agent a clear, disjoint scope (specific chapter, scene range, or file set) so two sub-agents never overwrite the same file; the coordinator always merges final JSONs and runs the final `qc` + `render` + visual proof check.
6. **$0 Free-Plan Crazy-Quality Fast Stack (Zero Paid APIs Needed):**
   - **Voice (`$0` unlimited):** Free Edge Neural TTS (`--provider edge`) + `voice-polish` + `-14 LUFS` warm broadcast mastering (automatic fallback if Cartesia quota is empty).
   - **Visuals (`$0` unlimited):** DeepX Google Flow MCP (`Nano Banana 3 -> Pro -> 2.1 -> Anti-Gravity Loop` auto-cascade, Agent Mode `<=24`/part or `--route hybrid` parallel workers) + Phase-1 `STYLE_REF`/`CHAR_01`/`LOC_XX` lock + seamless VFX `cinema_blend` compositing (light-wrap + grounded floor shadows — zero dummy cutout borders!).
   - **Fast Smooth Render (`$0`):** Parallel chapter/asset preparation + `studio.py render --fast` (or `split --part-sec 120 --render` + lossless `-c:v copy` `join` for 5–20+ min videos at flat `<180 MB` RAM).
"""


def _norm(text: str) -> str:
    return text.strip() + "\n"


def write_text(path: str, content: str) -> bool:
    """Write normalized UTF-8 text if missing or changed. Returns True if written."""
    desired = _norm(content)
    os.makedirs(os.path.dirname(path), exist_ok=True)
    if os.path.isfile(path):
        try:
            with open(path, "r", encoding="utf-8") as f:
                if f.read() == desired:
                    print(f"  = up-to-date {path}")
                    return False
        except OSError:
            pass
    with open(path, "w", encoding="utf-8", newline="\n") as f:
        f.write(desired)
    print(f"  ✓ synced {path}")
    return True


def _detect_plugin_dir(explicit: str | None = None) -> str | None:
    if explicit:
        return os.path.abspath(os.path.expanduser(explicit))
    env_ext = os.environ.get("ANTIGEM_EXTENSIONS_DIR")
    candidates = []
    if env_ext:
        candidates.append(os.path.join(os.path.expanduser(env_ext), PLUGIN_ID))
    home = os.path.expanduser("~")
    candidates.append(os.path.join(home, "extensions", PLUGIN_ID))
    candidates.append(os.path.join("/sdcard/antiGem/extensions", PLUGIN_ID))
    for cand in candidates:
        if os.path.isdir(cand) and os.path.abspath(cand) != os.path.abspath(WORKSPACE_DIR):
            return cand
    return None


def _bundled_subskills() -> list[tuple[str, str]]:
    """Return list of `(name, abs_dir)` for bundled sub-skills containing `SKILL.md`."""
    skills_root = os.path.join(WORKSPACE_DIR, "skills")
    out: list[tuple[str, str]] = []
    if not os.path.isdir(skills_root):
        return out
    for entry in sorted(os.listdir(skills_root)):
        full = os.path.join(skills_root, entry)
        if os.path.isdir(full) and os.path.isfile(os.path.join(full, "SKILL.md")):
            out.append((entry, full))
    return out


def _sync_tree(src_dir: str, dst_dir: str, *, skip_dirs: frozenset[str] = SKIP_MIRROR_DIRS,
               skip_files: frozenset[str] = SKIP_MIRROR_FILES) -> tuple[int, int]:
    """Copy new/changed files from `src_dir` into `dst_dir` without deleting untracked user files.

    Returns `(copied_count, unchanged_count)`.
    """
    copied = 0
    unchanged = 0
    os.makedirs(dst_dir, exist_ok=True)
    for root, dirs, files in os.walk(src_dir):
        dirs[:] = [d for d in sorted(dirs) if d not in skip_dirs]
        rel_root = os.path.relpath(root, src_dir)
        target_root = dst_dir if rel_root == "." else os.path.join(dst_dir, rel_root)
        os.makedirs(target_root, exist_ok=True)
        for fn in sorted(files):
            if fn in skip_files or fn.endswith((".pyc", ".pyo")):
                continue
            sp = os.path.join(root, fn)
            dp = os.path.join(target_root, fn)
            if os.path.islink(sp):
                continue
            if os.path.isfile(dp) and not os.path.islink(dp):
                try:
                    if filecmp.cmp(sp, dp, shallow=False):
                        unchanged += 1
                        continue
                except OSError:
                    pass
            shutil.copy2(sp, dp)
            copied += 1
    return copied, unchanged


def _tree_drift_count(src_dir: str, dst_dir: str, *, skip_dirs: frozenset[str] = SKIP_MIRROR_DIRS,
                      skip_files: frozenset[str] = SKIP_MIRROR_FILES) -> tuple[int, int]:
    """Return `(missing_files, differing_files)` comparing `src_dir` against `dst_dir`."""
    missing = 0
    differing = 0
    for root, dirs, files in os.walk(src_dir):
        dirs[:] = [d for d in sorted(dirs) if d not in skip_dirs]
        rel_root = os.path.relpath(root, src_dir)
        target_root = dst_dir if rel_root == "." else os.path.join(dst_dir, rel_root)
        for fn in sorted(files):
            if fn in skip_files or fn.endswith((".pyc", ".pyo")):
                continue
            sp = os.path.join(root, fn)
            dp = os.path.join(target_root, fn)
            if os.path.islink(sp):
                continue
            if not os.path.isfile(dp):
                missing += 1
            else:
                try:
                    if not filecmp.cmp(sp, dp, shallow=False):
                        differing += 1
                except OSError:
                    differing += 1
    return missing, differing


def _read_json_version(path: str) -> str:
    if not os.path.isfile(path):
        return "MISSING"
    try:
        with open(path, "r", encoding="utf-8") as f:
            return str(json.load(f).get("version") or "unknown")
    except Exception:
        return "unreadable"


def _read_worker_version(path: str) -> str:
    if not os.path.isfile(path):
        return "MISSING"
    try:
        with open(path, "r", encoding="utf-8", errors="ignore") as f:
            head = f.read(1200)
        m = re.search(r'PLUGIN_VERSION\s*=\s*["\']([^"\']+)["\']', head)
        return m.group(1) if m else "unknown"
    except OSError:
        return "unreadable"


def refresh_style_docs() -> None:
    """Regenerate STYLES.md & 6 per-style skill cards via `studio.py styles --doc`."""
    studio_py = os.path.join(WORKSPACE_DIR, "studio.py")
    if not os.path.isfile(studio_py):
        return
    print("\n>>> Refreshing STYLES.md & 6 style skill cards (`studio.py styles --doc`)...")
    r = subprocess.run([sys.executable, studio_py, "styles", "--doc"], cwd=WORKSPACE_DIR)
    if r.returncode != 0:
        print(f"  ⚠ styles --doc exited with code {r.returncode}")


def sync_rules(
    include_global: bool = True,
    include_subskills: bool = True,
    all_subskills: bool = False,
    create_missing: bool = False,
    refresh_docs: bool = True,
    sync_plugin: bool = False,
    plugin_dir: str | None = None,
) -> None:
    print(f">>> Installing & Syncing 2D Video Editing Studio Skills & Rules (v{PLUGIN_VERSION})...")

    # 1. Workspace rule files
    for fname in ("AGENTS.md", "AGENT.md", "CLAUDE.md", "GEMINI.md"):
        write_text(os.path.join(WORKSPACE_DIR, fname), FINAL_MASTER_RULE)

    # 2. Workspace SKILL.md & plugin quick card
    skill_doc = SKILL_FRONTMATTER + "\n" + FINAL_MASTER_RULE
    write_text(os.path.join(WORKSPACE_DIR, "SKILL.md"), skill_doc)
    write_text(
        os.path.join(WORKSPACE_DIR, "skills", "2d_video_editing_studio.md"),
        QUICK_CARD_FRONTMATTER + "\n" + FINAL_MASTER_RULE,
    )

    # 3. Regenerate STYLES.md + 6 per-style skill cards from styles/*.py
    if refresh_docs:
        refresh_style_docs()

    # 4. Global AI agent skill harnesses & global rule
    if include_global:
        print("\n>>> Installing skills across detected global AI harnesses...")
        home = os.path.expanduser("~")
        harnesses = [
            ("Gemini / AntiGem", os.path.join(home, ".gemini", "config"), os.path.join(home, ".gemini", "config", "skills"), True),
            ("Agents / Paradev", os.path.join(home, ".agents"), os.path.join(home, ".agents", "skills"), False),
            ("Claude Code", os.path.join(home, ".claude"), os.path.join(home, ".claude", "skills"), False),
        ]
        subskills = _bundled_subskills() if include_subskills else []

        for label, parent_dir, skills_root, install_all_here in harnesses:
            if not (os.path.isdir(parent_dir) or create_missing):
                print(f"  - skipped {label} ({parent_dir} not present)")
                continue
            os.makedirs(skills_root, exist_ok=True)
            main_dst = os.path.join(skills_root, PLUGIN_ID, "SKILL.md")
            write_text(main_dst, skill_doc)

            if include_subskills and subskills:
                for sub_name, sub_src in subskills:
                    sub_dst = os.path.join(skills_root, sub_name)
                    if os.path.islink(sub_dst):
                        print(f"  ↪ preserved user symlink {sub_dst} -> {os.readlink(sub_dst)}")
                        continue
                    exists_already = os.path.isdir(sub_dst)
                    if not (exists_already or install_all_here or all_subskills):
                        continue
                    copied, _ = _sync_tree(sub_src, sub_dst)
                    if copied:
                        print(f"  ✓ synced sub-skill {sub_dst} ({copied} file(s) updated)")
                    else:
                        print(f"  = sub-skill up-to-date {sub_dst}")

        global_rule = os.path.join(home, ".gemini", "config", "rules", "GEMINI.md")
        if os.path.isdir(os.path.dirname(global_rule)) or (create_missing and os.path.isdir(os.path.join(home, ".gemini"))):
            write_text(global_rule, FINAL_MASTER_RULE)

    # 5. Mirror into installed AntiGem custom extension directory if requested
    if sync_plugin:
        target_ext = _detect_plugin_dir(plugin_dir)
        if not target_ext:
            print("\n⚠ No installed AntiGem extension found at ~/extensions/2d-video-editing-studio (skipped plugin sync).")
        else:
            print(f"\n>>> Mirroring latest v{PLUGIN_VERSION} studio files into AntiGem extension: {target_ext}")
            copied, unchanged = _sync_tree(WORKSPACE_DIR, target_ext)
            print(f"  ✓ extension sync complete: {copied} file(s) updated, {unchanged} unchanged (preserved .antigem-source.json & projects/).")
            print(f"  → Reload the live worker via AntiGem Plugins → Reload or `webview_extension_reload(\"{PLUGIN_ID}\")`.")


def check_status(strict: bool = False, plugin_dir: str | None = None) -> int:
    """Print read-only version & drift report across workspace, global skills & installed extension."""
    print("=" * 74)
    print(f"2D VIDEO EDITING STUDIO — SKILL & PLUGIN SYNC STATUS (target v{PLUGIN_VERSION})")
    print("=" * 74)
    drift = 0
    desired_rule = _norm(FINAL_MASTER_RULE)
    desired_skill = _norm(SKILL_FRONTMATTER + "\n" + FINAL_MASTER_RULE)
    desired_card = _norm(QUICK_CARD_FRONTMATTER + "\n" + FINAL_MASTER_RULE)

    def _cmp_text(label: str, path: str, expected: str) -> None:
        nonlocal drift
        if not os.path.isfile(path):
            print(f"  [MISS] {label:42s} : {path}")
            drift += 1
            return
        try:
            actual = open(path, "r", encoding="utf-8").read()
        except OSError:
            actual = ""
        if actual == expected:
            print(f"  [OK]   {label:42s} : synced (v{PLUGIN_VERSION})")
        else:
            print(f"  [OLD]  {label:42s} : out of sync ({path})")
            drift += 1

    # Workspace versions
    ws_pj = _read_json_version(os.path.join(WORKSPACE_DIR, "plugin.json"))
    ws_mf = _read_json_version(os.path.join(WORKSPACE_DIR, "manifest.json"))
    ws_wk = _read_worker_version(os.path.join(WORKSPACE_DIR, "worker.js"))
    ver_ok = (ws_pj == PLUGIN_VERSION and ws_mf == PLUGIN_VERSION and ws_wk == PLUGIN_VERSION)
    print(f"  [{'OK' if ver_ok else 'OLD':4s}] {'Workspace metadata versions':42s} : plugin={ws_pj}, manifest={ws_mf}, worker={ws_wk}")
    if not ver_ok:
        drift += 1

    for fname in ("AGENTS.md", "AGENT.md", "CLAUDE.md", "GEMINI.md"):
        _cmp_text(f"Workspace {fname}", os.path.join(WORKSPACE_DIR, fname), desired_rule)
    _cmp_text("Workspace SKILL.md", os.path.join(WORKSPACE_DIR, "SKILL.md"), desired_skill)
    _cmp_text("Workspace skills/2d_video_editing_studio.md", os.path.join(WORKSPACE_DIR, "skills", "2d_video_editing_studio.md"), desired_card)

    home = os.path.expanduser("~")
    global_targets = [
        ("Global ~/.gemini SKILL.md", os.path.join(home, ".gemini", "config", "skills", PLUGIN_ID, "SKILL.md"), desired_skill, os.path.join(home, ".gemini", "config")),
        ("Global ~/.gemini GEMINI.md rule", os.path.join(home, ".gemini", "config", "rules", "GEMINI.md"), desired_rule, os.path.join(home, ".gemini", "config")),
        ("Global ~/.agents SKILL.md", os.path.join(home, ".agents", "skills", PLUGIN_ID, "SKILL.md"), desired_skill, os.path.join(home, ".agents")),
        ("Global ~/.claude SKILL.md", os.path.join(home, ".claude", "skills", PLUGIN_ID, "SKILL.md"), desired_skill, os.path.join(home, ".claude")),
    ]
    for label, path, exp, parent in global_targets:
        if os.path.isdir(parent):
            _cmp_text(label, path, exp)

    # Installed AntiGem extension
    ext_dir = _detect_plugin_dir(plugin_dir)
    if ext_dir:
        ex_pj = _read_json_version(os.path.join(ext_dir, "plugin.json"))
        ex_mf = _read_json_version(os.path.join(ext_dir, "manifest.json"))
        ex_wk = _read_worker_version(os.path.join(ext_dir, "worker.js"))
        miss, diff = _tree_drift_count(WORKSPACE_DIR, ext_dir)
        ext_ok = (ex_pj == PLUGIN_VERSION and ex_mf == PLUGIN_VERSION and ex_wk == PLUGIN_VERSION and miss == 0 and diff == 0)
        print(
            f"  [{'OK' if ext_ok else 'OLD':4s}] {'Installed AntiGem Extension':42s} : "
            f"plugin={ex_pj}, manifest={ex_mf}, worker={ex_wk}, missing={miss}, diff={diff}"
        )
        if not ext_ok:
            drift += 1
    else:
        print(f"  [INFO] {'Installed AntiGem Extension':42s} : not found in ~/extensions/{PLUGIN_ID}")

    print("-" * 74)
    if drift == 0:
        print(f"✓ ALL SYNCED (v{PLUGIN_VERSION}): zero drift across workspace, global skills, and extension.")
    else:
        print(f"⚠ {drift} target(s) need sync. Run: python3 studio.py install-skill --sync-plugin")
    print("=" * 74)
    return 1 if (strict and drift > 0) else 0


def audit_security(target_dir: str) -> None:
    print("\n>>> Running API key security audit...")
    key_patterns = [
        re.compile(r"sk_car_[a-zA-Z0-9_\-]{18,}"),
        re.compile(r"AIzaSy[a-zA-Z0-9_\-]{30,}"),
        re.compile(r"cartesia_[a-zA-Z0-9_\-]{20,}"),
        re.compile(r'(?i)api[_-]?key\s*[:=]\s*["\'][a-zA-Z0-9_\-]{20,}["\']'),
    ]
    ignore_hints = ("fake", "dummy", "CARTESIA_API_KEY=", "your_key", "Create API Key", "api_key_here")
    violations = []
    for root, dirs, files in os.walk(target_dir):
        dirs[:] = [
            d for d in dirs
            if d not in (".git", "__pycache__", ".pytest_cache", "node_modules", "_stills", "elements", "backups")
        ]
        for fn in files:
            if not fn.endswith((".py", ".md", ".json", ".tsv", ".sh", ".txt", ".ass")):
                continue
            fp = os.path.join(root, fn)
            try:
                with open(fp, "r", encoding="utf-8", errors="ignore") as f:
                    for idx, line in enumerate(f, 1):
                        if any(h in line for h in ignore_hints):
                            continue
                        for pat in key_patterns:
                            if pat.search(line):
                                violations.append(f"{fp}:{idx}")
            except OSError:
                pass
    if violations:
        print("✗ SECURITY AUDIT FAILED! Potential API keys found:")
        for v in violations:
            print("  ", v)
        sys.exit(1)
    print("✓ Security audit passed: 0 API key leaks.")


def main() -> None:
    ap = argparse.ArgumentParser(
        description=f"Universal Skill Installer & Final Master Rule (v{PLUGIN_VERSION}) Synchronizer"
    )
    ap.add_argument("--local", action="store_true", help="Sync workspace files only (skip ~/.gemini, ~/.agents, ~/.claude)")
    ap.add_argument("--no-subskills", action="store_true", help="Skip syncing bundled sub-skills from skills/*/")
    ap.add_argument("--all-subskills", action="store_true", help="Install all bundled sub-skills into ~/.agents & ~/.claude too")
    ap.add_argument("--create-missing", action="store_true", help="Create global harness directories if absent")
    ap.add_argument("--no-style-docs", action="store_true", help="Skip regenerating STYLES.md & skills/*.md via styles --doc")
    ap.add_argument("--sync-plugin", action="store_true", help="Also mirror latest studio files into ~/extensions/2d-video-editing-studio")
    ap.add_argument("--plugin-dir", default=None, help="Explicit installed AntiGem extension folder path")
    ap.add_argument("--check", "--status", dest="check", action="store_true", help="Read-only sync/drift check across all targets")
    ap.add_argument("--strict", action="store_true", help="With --check, exit non-zero if any target is out of sync")
    a = ap.parse_args()

    if a.check:
        rc = check_status(strict=a.strict, plugin_dir=a.plugin_dir)
        sys.exit(rc)

    sync_rules(
        include_global=not a.local,
        include_subskills=not a.no_subskills,
        all_subskills=a.all_subskills,
        create_missing=a.create_missing,
        refresh_docs=not a.no_style_docs,
        sync_plugin=a.sync_plugin,
        plugin_dir=a.plugin_dir,
    )
    audit_security(WORKSPACE_DIR)
    print(f"\n✓ All skills & rules synchronized cleanly to v{PLUGIN_VERSION}.")


if __name__ == "__main__":
    main()
