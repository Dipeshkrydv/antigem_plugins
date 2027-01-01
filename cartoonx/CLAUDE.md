---
name: cartoonx
description: >-
  CartoonX v3.3.0 — Complete 3D Pixar / Clay / Miniature Storybook Cinema Studio & Textbook
  combining DeepDoc's entire standalone studio kit (14 flat static-bold fonts, 28 studio SFX,
  8 BGM beds, hook/intro/editing/font/thumbnail/commercial playbooks, 19-Gate Strict QA,
  Lock-5 verify-output, Android anti-LMK shield, Windows-safe paths, save-once API vault)
  with 100% Google Vids native generation (`vids_*` MCP tools ONLY — zero Google Flow),
  real forensic audits (Quack + Miniature Whale Rescue), Dual-Voice 48kHz native audio +
  per-act Lyria music stems, and pure-stdlib analyze-video / audit-consistency.
version: 3.3.0
plugin_id: cartoonx
---

# CartoonX `v3.3.0` — 3D Pixar, Clay & Miniature Storybook Cinema Studio (DeepDoc 3D Edition + Google Vids ONLY)

> **What's New in `v3.3.0`:** Full DeepDoc 2D → 3D conversion bundled directly inside [`skills/cartoonx/`](skills/cartoonx/SKILL.md) — **14 flat static-bold `.ttf` fonts**, **28 bundled studio SFX**, **8 genre BGM beds**, runnable **`engine.py`** (19-Gate Strict QA, viral hook `script-audit`, `finalize`, `verify-output`, `self-test` `8/8 PASS`), **10 3D visual styles** (`pixar_3d_cartoon` default, `clay_stop_motion_3d`, `miniature_storybook_3d`, `cinematic_3d_doc`, `painterly_3d_arcane`, `anime_3d_cel`, `noir_3d_thriller`, `diorama_editorial_3d`, `minimal_3d_clay_edu`, `photoreal_3d_commercial`), and **100% Google Vids (`vids_*` MCP tools ONLY — ZERO Google Flow)**!

---

## Core Entrypoints
1. **3D Studio Engine & Complete Hook / Intro / Editing / Font Strategy:** [`skills/cartoonx/SKILL.md`](skills/cartoonx/SKILL.md)
   - Run doctor: `python3 skills/cartoonx/engine.py doctor`
   - List 3D styles / 14 genres: `python3 skills/cartoonx/engine.py styles` / `niches`
   - Viral hook scorer: `python3 skills/cartoonx/engine.py script-audit --script <file> --language hindi --target-sec 45`
   - Dual-Lane Google Vids plan: `python3 skills/cartoonx/engine.py vids-plan --project <dir> --generation-mode dual_lane`
   - 1-Command final render + 19-Gate QA + Lock-5 visual proof: `python3 skills/cartoonx/engine.py finalize --project <dir> --downloads-dir <dl>`
   - Full regression self-test (`8/8 PASS`): `python3 skills/cartoonx/engine.py self-test`
2. **Pure-Stdlib Video Analyzer & Consistency Seam Auditor (`12/12 PASS`):**
   - `python3 scripts/cartoonx.py analyze-video <video.mp4> --out <dir>`
   - `python3 scripts/cartoonx.py audit-consistency <project_dir>`
   - `python3 scripts/cartoonx.py self-test`

## New in `v3.3.0` (Strictly Matched to Your 4 Real Reference Films!)
- **`engine.py deep-scene-pack --project <dir> --title "..." --char-names "CHAR_01=Polly,CHAR_02=Kulu"`** (`skills/cartoonx/core/deep_scene_compiler.py`) — compiles an **18-section, ~2,500-word (3–4 page) Director's Bible PER SCENE** (world continuity, 3-Slot Ingredients, verbatim DNA, 24 fps frame-by-frame expression table, eating/prop micro-physics, lighting/5-hex color script, 180° camera axis, typography, VO, Voice-2 `48 kHz` audio, spot SFX, ambience & `-32..-41 dB` silence drop, Lyria stem, MUST-FIX checklist, QA criteria) **plus** distilled ready-to-paste Google Vids `CREATE`/`ANIMATE`/`EDIT` prompts!
- [`CINEMA_TYPOGRAPHY_AND_NAME_CALLOUTS.md`](CINEMA_TYPOGRAPHY_AND_NAME_CALLOUTS.md) — clean sky title hook (`One Brave Trunk`, `Weightless Bear`), playful `"Polly"` / `"Kulu"` first-appearance name pops, rare 1–3 mid-story whisper accents, optional letterbox dialogue lines, minimal `"THE END"` outro!
- [`REAL_FILMS_REFERENCE_BIBLE.md`](REAL_FILMS_REFERENCE_BIBLE.md) — measured ground truth across *Quack*, *Le Mal-Aimé 2*, *One Brave Trunk*, *Grizzy & the Lemmings*, and *Miniature Whale Rescue*!
- Fixed multi-window cadence detector in `scripts/cartoonx.py` (`Grizzy` → `on_ones_smooth dup=2.7%`, `Le Mal-Aimé 2` → `on_ones_smooth dup=32.4%`).

- [`AUDIO_THREE_MODE_TURN_TAKING.md`](AUDIO_THREE_MODE_TURN_TAKING.md) — Official **3-Mode Audio & Zero-Collision Turn-Taking System**: `hybrid` (Save the Whale fixed: VO & character **never overlap**, `>= 0.25 s` breath handoff!), `ambient` (*Big Buck Bunny* `LRA 22.2 LU` / *Quack* / *One Brave Trunk* — zero VO, pure `48 kHz` environment + micro-sounds!), `dialogue` (*Unloved 2* — full character-spoken story inside Google Vids!). Verified via `engine.py validate-turns`.

- [`SOUND_DESIGN_AND_LYRIA_35_BIBLE.md`](SOUND_DESIGN_AND_LYRIA_35_BIBLE.md) — 4-Bus Cinema Sound Design & **8-Mood Lyria 3.5 (`vids_music_master`) Scoring Engine** (`wonder`, `comedy`, `action_fight`, `emotional`, `suspense`, `reunion_joy`, `silence_drop`, `warm_outro`), BPM/key/instruments, `-2.5 dB @ 1.8 kHz` vocal pocket EQ, J/L-cut smoothness, pre-impact vacuum, `LRA 12–18 LU` & exact `sound-plan` generator!
- [`VFX_SMOOTHNESS_AND_ENGAGEMENT_BIBLE.md`](VFX_SMOOTHNESS_AND_ENGAGEMENT_BIBLE.md) — Senior 3D VFX & Editing Smoothness (dust motes, god-rays, rain ripples, caustics, embers, cartoon puffs, `2–4f` hit-stop & smear frames) + Ethical **Kid-Psychology Anti-Scroll Retention** (0–3s curiosity magnet, pattern resets, ear-candy rewards, plant-and-payoff clues, safe wholesome resolution!).
- **`deep-scene-pack`** upgraded to **20 sections (~2,750 words / 3–4 pages per scene)** with automatic Lyria 3.5 mood stem, 3D VFX/hit-stop & kid-engagement card!

## Complete Library Index
### A. DeepDoc-Cloned 3D Production Engine & Strategy (`skills/cartoonx/`)
- [`skills/cartoonx/STORY_ENGINE.md`](skills/cartoonx/STORY_ENGINE.md) — 5 viral scroll-stopper hooks, banned clichés, 30–90s beat sheets, 7-Act long-form, 14-genre 3D guide
- [`skills/cartoonx/AUTOPILOT_EDITOR_SPEC.md`](skills/cartoonx/AUTOPILOT_EDITOR_SPEC.md) — Sub-pixel Smooth V-Zoom math, Act 0 intro sting, cuts, **exact bundled font rules**, sidechain ducking
- [`skills/cartoonx/MULTI_DURATION_PACING.md`](skills/cartoonx/MULTI_DURATION_PACING.md) — `3s | 4s | 10s | 15s` modes, sub-beats, hybrid 3D video + still cadence
- [`skills/cartoonx/PROMPT_ENGINE_AGENT.md`](skills/cartoonx/PROMPT_ENGINE_AGENT.md) — 4-section blueprint, `vo_visual_bridge`, 3D optical/material specificity, `G17` + `G18`
- [`skills/cartoonx/GOOGLE_VIDS_PIPELINE.md`](skills/cartoonx/GOOGLE_VIDS_PIPELINE.md) — `vids_*` MCP tools ONLY, 3-Slot Ingredients Lock, Dual-Lane Wave-2, per-act Lyria stems
- [`skills/cartoonx/PROJECT_INTAKE.md`](skills/cartoonx/PROJECT_INTAKE.md) — Smart-skip 6-question intake, save-once `~/.cartoonx/credentials.json` vault, BGM/SFX choice
- [`skills/cartoonx/QUALITY_CONTROL.md`](skills/cartoonx/QUALITY_CONTROL.md) — 19-Gate Strict QA (`G01–G19`), `G15` 3D Purity Lock, Lock-4 & Lock-5 proof
- [`skills/cartoonx/THUMBNAIL_ENGINE.md`](skills/cartoonx/THUMBNAIL_ENGINE.md) — High-CTR `16:9` 3D character-locked thumbnails & SEO chapters
- [`skills/cartoonx/COMMERCIAL_ADS.md`](skills/cartoonx/COMMERCIAL_ADS.md) — 7-beat 3D brand commercial playbook (`9:16` + `16:9`)
- [`skills/cartoonx/AGENT_RULES.md`](skills/cartoonx/AGENT_RULES.md) — Hard prohibitions, Android/Windows parity, zero key/path leaks

### B. 3D Cinema Craft Textbook & Real Forensic Audits (`cartoonx/`)
- [`CAMERA_MOVEMENT_AND_STAGING_BIBLE.md`](CAMERA_MOVEMENT_AND_STAGING_BIBLE.md) — 8 core camera moves, lenses, 180° axis blocking, 3-plane depth, `160×90` mobile check
- [`END_TO_END_HOW_TO_MAKE_GUIDE.md`](END_TO_END_HOW_TO_MAKE_GUIDE.md) — Step 0 → 6 dual-lane Google Vids manual & exact FFmpeg `48 kHz` conform/mix recipes
- [`CHARACTER_PSYCHOLOGY_BIBLE.md`](CHARACTER_PSYCHOLOGY_BIBLE.md) — 24 fps acting psychology (blink, consent pause, stunned hug lag, cheek dust state)
- [`AUDIO_DUAL_VOICE_STANDARD.md`](AUDIO_DUAL_VOICE_STANDARD.md) — Dual-Voice `48 kHz` native foley + narrator + `-32..-38 dB` stillness drop + per-act Lyria
- [`FRAME_BY_FRAME_ANALYZER.md`](FRAME_BY_FRAME_ANALYZER.md) — Cut detection, cadence check, EBU R128 + 15s RMS silence curve
- [`references/quack-analysis.md`](references/quack-analysis.md) — *Quack* (`JB3gUW9mS-c`) 60-shot benchmark
- [`references/whale-rescue-audit.md`](references/whale-rescue-audit.md) — *Miniature Whale Rescue* 16-shot real Google Vids audit & 6 drift fixes
