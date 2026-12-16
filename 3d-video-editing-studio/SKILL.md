---
name: 3d-video-editing-studio
description: Cinema Director & Hand-Inked 2.5D/3D Animated Short Studio (v4.0.0 — Zero Empty Space, Zero Roblox Bias) for Desktop & Android Termux. Directs story-driven animated shorts and ALL 16 Official 3D/2.5D Styles — led by Hand-Inked 2.5D/3D Story Shorts (`toon_short_3d`: expressive 2D bean-head actors inside cel-shaded, hand-painted 3D worlds with screen-space WorldInkPass, firing cannons, collapsing bridges, giant storm waves, comic explosions/splashes, 7-frame impact flip-kicks, and Hollywood film-director `camera.keys`), plus Body Anatomy X-Ray, Psychology Mind Chamber, Fern/Hoog Documentary Maps, Movie Explain Cinema Plaza, Live CodeFrames Painterly Anime, Mythology, Stickman, Puppet/Clay, Vinyl Sticker, Vox Pop-Up, Doodle, Noir, Arcade, Survival, and Roblox Blocky. Includes Still-to-Film `depthshot.js`, Reference Video Watcher (`studio.py watch`), 4 Unified Engines, and 13-Gate Critique QA.
version: 4.0.0
---

# 3D Video Editing Studio (v4.0.0 — Cinema Director & Hand-Inked 2.5D/3D Studio)

Direct **real story-driven animated short films** — NOT "a solo 3D character standing in the middle waving their hands" — across **16 official styles**, **8 character rigs**, **34 packed 360° 3D/anime worlds**, **62 animated props** (+ `.glb` loader), **9 in-world 3D cartoon action FX sprites**, **screen-space World Ink Outlines (`WorldInkPass`)**, **two-tone hand-painted cel shading**, **film-director `camera.keys` multi-beat glides**, **7-frame impact flip-kicks**, **15 crazy boom cameras**, **Still-to-Film `depthshot.js`**, and **1:1 reference video reverse-engineering (`studio.py watch`)**.

> **Progressive Disclosure References (read only when needed for the task):**
> - **Hand-Inked Story Short Style Bible:** [references/cinema_director/ANIMATED_SHORT_STYLE_BIBLE.md](references/cinema_director/ANIMATED_SHORT_STYLE_BIBLE.md)
> - **Hollywood Shot Director Grammar (22 moves & 6-layer shot specs):** [references/cinema_director/cheat-sheets.md](references/cinema_director/cheat-sheets.md), [moves.md](references/cinema_director/moves.md), [foundations.md](references/cinema_director/foundations.md)
> - **Still-to-Film 2.5D Depth-Parallax Finishing:** [references/cinema_director/still_to_film_finishing.md](references/cinema_director/still_to_film_finishing.md) + bundled `engine/js/depthshot.js`
> - **Competitor 3D Visual Standards:** [references/competitor_3d_bible.md](references/competitor_3d_bible.md)
> - **All 16 Style Contracts & Palettes:** [STYLES.md](STYLES.md)

## 1. Cinema Director Directing Rules (v4.0 — Never Ship Boring Turntable Demos!)
1. **Stage Real Physical Action:** Use multi-actor staging, story props (`cannon_3d` recoiling & firing hot-shot balls, `furnace_3d`, `cauldron_3d` pouring glowing oil, `giant_wave_3d`, `bridge_town` swaying & collapsing via `setOpts: { collapseAt }`, `heart_3d`, `synapse_3d`, `globe_3d`), and in-world 3D `worldFx` (`explosion`, `splash`, `fire`, `smoke`, `burst`, `creak`, `stars`, `notes`, `ring`).
2. **World Ink Outline Pass + Two-Tone Cel Worlds:** Set `"ink": true` (automatic on `toon_short_3d`, `pirate_ship`, `bridge_town`, `memory_alley`) with `"mood": "toon_day" | "toon_golden" | "toon_storm"` to get razor-sharp `#09070e` screen-space world outlines around cel-shaded, hand-painted 3D geometry while `NOINK` 2D bean-head actors pop cleanly in foreground.
3. **Film-Director `camera.keys` + Impact Flip-Kicks:** Choreograph multi-beat smootherstep camera glides (`camera.keys: [{at, pos, look, fov, roll, dur, cut}]`, `creep: 0.04`, `focus: 0.35`) OR 15 `boom-*` presets, and fire 7-frame alternating impact kicks (`fx: [{ "kick": 0.45, "at": 0.65 }]`) on explosions, snaps, and reveals.
4. **Watch & Reverse-Engineer Any Reference Video 1:1 (`studio.py watch`):** Pass any local MP4 or URL to `python3 studio.py watch <source> --out ref_study` to auto-detect scene cuts, measure pacing/LUFS, generate numbered `ref_sheet.jpg` + `ref_blueprint.json`, inspect visually, and build a 100% original `story.json` matching its pacing and cinematic energy.

## 2. The 4 Unified Production Engines (`--engine`)
1. **`code_3d` (Default — `$0` AI cost, 100% local code):** Three.js WebGL2 PBR + `WorldInkPass` Cel Shader + Hand-Painted HD Canvas2D Textures + Live Painterly Anime `scene.background` + Mobile Software 3D fallback.
2. **`ai_image` (Image-Only + Still-to-Film 2.5D):** Routes to `deepdoc` / `image-story-director` with 3D-converted prompts + bundled `engine/js/depthshot.js` WebGL2 depth-parallax renderer.
3. **`ai_video_flow` (Google Flow AI Video):** Routes to `extension_deepx-google-flow` / `video-project` (4s–6s scenes & `<=24` Agent batches).
4. **`hybrid_3d` (Blender / Sculta `.glb` + Three.js Stage):** Drop `.glb` models in `<proj>/assets/` and mount as `{"type": "glb", "path": "assets/hero.glb", "size": 3.6}`.

## 3. All 16 Official 3D/2.5D Styles (`STYLES.md`)
| # | Style ID | Label | Default Rig | Packed 360° Worlds | Signature Props & Action FX |
|---|---|---|---|---|---|
| 1 | `toon_short_3d` | **Hand-Inked 2.5D/3D Animated Story Short** | `toon2d` | `pirate_ship`, `bridge_town`, `memory_alley` | `cannon_3d`, `furnace_3d`, `cauldron_3d`, `giant_wave_3d`, `worldFx` (`explosion`, `splash`, `fire`, `smoke`, `creak`, `stars`), `WorldInkPass` |
| 2 | `anatomy_3d` | **3D Body & Medical Anatomy (X-Ray)** | `sculpted` (X-Ray) | `anatomy_tunnel`, `clinic` | `heart_3d`, `lungs_3d`, `brain_3d`, `dna_helix`, `pill_capsule_3d` |
| 3 | `psychology_3d` | **3D Psychology & Mind Explainer** | `sculpted` | `mind_chamber` | `synapse_3d`, `brain_3d`, `chess_king_3d`, `clock_3d` |
| 4 | `documentary_3d` | **3D Documentary, Maps & Engineering** | `sculpted` (Clay) | `fern_diorama`, `vox_diorama` | `globe_3d`, `bar_chart_3d`, `giant_numeral`, `glass_card_3d` |
| 5 | `movie_explain_3d` | **3D Movie Explain & Story Recap** | `sculpted` | `movie_set_3d`, `noir_loft` | `clapperboard_3d`, `clock_3d`, `chess_king_3d`, `evidence_board_3d` |
| 6 | `mythology_3d` | **3D Epic Mythology & Sacred Realms** | `chibi` (Smooth) | `mythology_temple`, `cosmic_realm` | `sacred_chakra`, `divine_lotus`, `diya_lamp` |
| 7 | `anime_3d` | **3D Painterly Anime World** *(CodeFrames)* | `stickman` / `toon2d` | `anime_hillside`, `anime_meadow`, `anime_forest`, `anime_sunset`, `anime_autumn`, `anime_twilight` | `anime_tree` (15 species), GPU shadow-catcher grass & drifting petals |
| 8 | `stickman_3d` | **3D Stickman Storytelling** | `stickman` | `stickman_cliff`, `street`, `city` | `signpost_3d`, `giant_numeral` |
| 9 | `puppet_3d` | **3D Puppet, Felt & Clay Studio** | `puppet` | `puppet_stage` | `giant_numeral`, `trophy`, `mic` |
| 10 | `sticker_3d` | **3D Pop-Art Vinyl Sticker** | `sticker` | `sticker_mat` | `comic_word_3d`, `bigphone`, `money` |
| 11 | `vox_3d` | **Vox 3D Pop-Up Paper Diorama** | `sticker` | `vox_diorama` | `giant_numeral`, `color_orb`, `bar_chart_3d` |
| 12 | `doodle_3d` | **3D Hand-Drawn Sketchbook & Crayon** | `stickman` | `sketchbook_3d` | `signpost_3d`, `giant_numeral` |
| 13 | `noir_3d` | **3D Suspense Noir & Crime** | `sculpted` | `noir_loft`, `movie_set_3d`, `office` | `evidence_board_3d`, `cctv`, `redact` |
| 14 | `arcade_3d` | **3D Retro Voxel & Synthwave Arcade** | `voxel` | `arcade_arena` | `voxel_coin`, `voxel_heart`, `rpg` |
| 15 | `survival_3d` | **3D Survival & Extreme Challenge** | `sculpted` | `survival_arena`, `street`, `city` | `alarm`, `box`, `car` |
| 16 | `blocky_story` | **3D Roblox / Blocky Storytime** | `blocky` | `city`, `plaza`, `street`, `court` | `bigphone`, `router`, `bus`, `poster` |

*(Retired: flat `box_3d` maps cleanly to `documentary_3d`. Universal Anime Backdrop Switch: ANY shot can set `"set": "anime_sunset"` or `"animeBg": "hillside"|"meadow"|"deep"|"sunset"|"autumn"|"twilight"`.)*

## 4. Fast Commands (`studio.py`)
```bash
STUDIO=/Users/toshbritech/extensions/3d-video-editing-studio/studio.py

# 1. Inspect styles & backends
python3 "$STUDIO" styles
python3 "$STUDIO" route backends

# 2. Watch & reverse-engineer ANY reference video (local MP4 or URL) into ref_sheet.jpg + ref_blueprint.json
python3 "$STUDIO" watch https://youtube.com/shorts/... --out ref_study --max-dur 60

# 3. One-command Autopilot (Hand-Inked Story Short or any of the 16 styles)
python3 "$STUDIO" autopilot --project projects/my_short --style toon_short_3d --engine code_3d --aspect 9:16 --provider edge --fast

# 4. Always visually inspect preview sheet & pass strict 13-Gate Critique (incl. Gate 13 Zero Empty Space!)
python3 "$STUDIO" preview --project projects/my_short --every 1.0 --cols 5
python3 "$STUDIO" critique --project projects/my_short --fix --strict

# 5. Full 8-gate system selftest
python3 "$STUDIO" selftest
```

## 5. Strict Quality & Zero-Empty-Space Gates
- **Visual Inspection Mandatory:** Always run `preview` and inspect `build/preview/sheet.jpg` before final HD render — verify zero bloom washout, zero camera-behind-wall clipping, and crisp world ink outlines.
- **Zero Empty Space ("Zero Khali Space"):** Every shot MUST have rich 360° scenery + physical story props + active motion, verified by Gate 13 (`13_zero_empty_space`: `empty_flat <= 28%`, `black_void <= 18%`).
- **Zero Roblox Bias & Zero API Key Leaks:** Use `toon2d` / `sculpted` / `chibi` / `stickman` / `puppet` / `sticker` / `voxel` per niche (`blocky` only for `blocky_story`). Never hardcode Cartesia or cloud keys; read `CARTESIA_API_KEY` or use free Edge TTS.

- **COMPULSORY Anti-Robot Humanized Voice & Silence Remover Law (NON-NEGOTIABLE):** NEVER ship flat, monotone, or robotic audio! Every voiceover MUST run through native **Cartesia Sonic 3.6** (`2026-08-14` `generation_config`, `--emotion auto` 3-act acting arc, 58 emotions, 31 Emotive/Hindi voices: `kyle`, `leo`, `maya`, `tessa`, `monica`, `gavin`, `anuj`, `dev`, `siya`, etc.) or free Edge Neural TTS with **compulsory dead-air silence removal, 12ms cosine fades, and `human-warm` `-14 LUFS` studio mastering** (0ms timing shift).
