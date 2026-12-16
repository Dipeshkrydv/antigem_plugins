---
name: trendy-3d-animation
description: Trendy 3D Animation (v1.4.0 — Universal Cutaway 3D One-Take Engine, Precision Voice-to-Asset Sync & Zero-NumPy Broadcast QC/Publish Suite for Android + Desktop). Adds Official 17th Style `cutaway_3d` (calm, silky, zero-hardcoding `film.json` 3D cutaway engine, Desktop Blender 4.x EEVEE Next/Cycles + Android Phone Three.js Web3D) + Sample-Locked Per-Shot TTS & Monotonic DP Voice-to-Asset Sync (`studio.py sync --fix --lock-cues` with word-level `cue:`/`highlight` triggers, hyphen/Hindi Devanagari caption lock, stale-timing auto-refresh, 0ms SW==WebGL shot parity & multilingual semantic prop matching) + Zero-NumPy Broadcast QC (`studio.py qc --fix`), Contact Sheet (`studio.py sheet`), SFX Sync-Check (`studio.py sync-check`), Calm WPM Pace Clamp (`studio.py pace`), Copy-Lint (`studio.py copy-lint`), and SRT/VTT + 16:9/1:1 Publish Kit (`studio.py repurpose`). Retains <55 MB peak RAM `--eco` mode, ZERO numpy/Chrome/Node/API keys required, ALL 17 Pure Volumetric 3D/2.5D Styles, 15-Gate Critique QA & 11-Gate Release Verification.
version: 1.4.0
---

# Trendy 3D Animation (v1.4.0 — Cutaway 3D + Broadcast QC + Mobile Eco AntiGem Skill Plugin)

**Direct real, crazy, story-driven 2.5D/3D animated shorts AND calm, silky one-take 3D cutaway build films** on **Android Phones (2–4 GB RAM Termux / AntiGem Mobile), Windows, macOS, and Linux** with **<55 MB RAM Eco Mode, cool battery-friendly hardware encoding (`h264_mediacodec` / `h264_videotoolbox`), ZERO `numpy`, ZERO API keys, ZERO flat box style**, and full **Broadcast QC, SFX Sync-Check, Calm WPM Voice Pacing & Publish Kit**.

## Detail Files (read with `get_skill_file`, name `trendy-3d-animation`)
| File | When to read |
| --- | --- |
| `cutaway_3d_bible.md` | Full 692-line measured visual, lighting, camera, character, build-physics, 3D graphics & caption spec for `cutaway_3d` ("If you..." one-take cutaways) |
| `cinematic_blur.md` | Real film-camera `180°` shutter linear-light motion blur & lens DoF finishing chain |
| `cutaway_prompts.md` | Viral `"If you..., you have built..."` idea & 6–7 fail/fix script beat templates |
| `agent_toolkit_qc.md` | Broadcast QC (`qc --fix`), Contact-Sheet critique (`sheet`), SFX `sync-check`, Calm WPM `pace --clamp`, Audio-Anchored `cue:` binding, `copy-lint` & `repurpose` |
| `STYLES.md` | Full specs, hex palettes, camera recipes & visual locks for all 3D/2.5D styles |
| `MOBILE_GUIDE.md` | Android Termux / 2–4 GB phone `--eco` mode (`<55 MB` RAM, MediaCodec HW probe, thermal pacing, `studio.py clean`) |
| `cinema_director/ANIMATED_SHORT_STYLE_BIBLE.md` | Hand-inked 2.5D/3D story-short framing, ink rules, cel lighting & action staging |
| `cinema_director/cheat-sheets.md` | Fast 22-move Hollywood camera grammar & 6-layer shot-spec cheat sheet |
| `cinema_director/moves.md` | Detailed camera move choreography, lenses & blocking |
| `cinema_director/still_to_film_finishing.md` | 2.5D Still-to-Film depth-parallax finishing (`engine/js/depthshot.js`) |
| `competitor_3d_bible.md` | Anatomy X-Ray, Psychology Mind, Documentary Maps & Movie Explain standards |
| `style_conversion_bible.md` | Style-to-rig matrix, boom choreography & Blender/Sculta `.glb` mounting |
| `CREATIVE_DIRECTOR.md` | Creative variety budget (max 2 stamps), pacing contrast & visual hierarchy |
| `voice_and_audio_mix.md` | 5-tier offline/free voice waterfall, `-14 LUFS` mastering & sidechain music ducking |
| `cards/<style>_card.md` | Quick single-style reference card (e.g. `cards/cutaway_3d_card.md`, `cards/toon_short_3d_card.md`, `cards/anatomy_3d_card.md`) |

## 1. Universal Runtime Commands (`studio.py`)
Run `studio.py` from this plugin's directory (the parent folder of `skills/trendy-3d-animation.md`):
```bash
STUDIO="<plugin_dir>/studio.py"

# 1. Inspect OS/Android hardware tier, renderer mode & encoders
python3 "$STUDIO" doctor

# 2. Universal One-Take 3D Cutaway Engine (`cutaway_3d`, Desktop Blender 4.x + Android Three.js Web3D)
python3 "$STUDIO" cutaway validate film.json
python3 "$STUDIO" cutaway preview  film.json --out out_cutaway
python3 "$STUDIO" cutaway render   film.json --out out_cutaway --qc --fix-loudness --publish-kit
# Android Phone safe mode:
CUTAWAY3D_MOBILE=1 python3 "$STUDIO" cutaway render film.json --out out_cutaway --engine web3d --mobile

# 3. Direct & build any of the 17 2.5D/3D styles on autopilot (use --eco on Android phones!)
python3 "$STUDIO" autopilot --project projects/my_short --style toon_short_3d --aspect 9:16 --fast
python3 "$STUDIO" autopilot --project projects/my_short --style toon_short_3d --aspect 9:16 --eco --clean

# 4. Precision Voice-to-Asset Sync, Broadcast QC, Contact Sheet, SFX Sync-Check, WPM Pace, Copy-Lint & Repurpose
python3 "$STUDIO" sync --project projects/my_short --fix --lock-cues --strict
python3 "$STUDIO" qc out/video.mp4 --fix
python3 "$STUDIO" sheet out/video.mp4 -o out/contact_sheet.png --count 10 --cols 5
python3 "$STUDIO" sync-check --video out/video.mp4 --sfx thud.wav --at 4.20 --kind impact
python3 "$STUDIO" pace audio/vo.mp3 --text-file script.txt --clamp --max-wpm 155
python3 "$STUDIO" copy-lint film.json
python3 "$STUDIO" repurpose film.json --video out/video.mp4 --out out/publish --aspects 16:9,1:1

# 5. Reference Video Watcher, 15-Gate Critique QA, Clean & 11-Gate Release Self-Test
python3 "$STUDIO" watch https://youtube.com/shorts/... --out ref_study --max-dur 60
python3 "$STUDIO" critique --project projects/my_short --fix --strict
python3 "$STUDIO" clean --project projects/my_short
python3 "$STUDIO" selftest
```

## 2. All 17 Official Volumetric 3D/2.5D Styles (ZERO Flat Box Style!)
1. `toon_short_3d` — **Hand-Inked 2.5D/3D Animated Story Short** (`toon2d` + `WorldInkPass` + `pirate_ship` / `bridge_town` / `memory_alley` + 9 `worldFx`)
2. `cutaway_3d` — **3D One-Take Cross-Section Cutaway** *(Universal zero-hardcoding `film.json` engine: pure-math zero-Boolean 2D cutaway carver, 40+ PBR materials, calm `smootherstep` camera w/ exact Frame-0 loop-back, `180°` motion blur, rigged 7-head hero, live-drawing 3D cream tube outlines & block arrows — Desktop Blender 4.x + Android Three.js Web3D!)*
3. `anatomy_3d` — **3D Body & Medical Anatomy (X-Ray)**
4. `psychology_3d` — **3D Psychology & Mind Explainer**
5. `documentary_3d` — **3D Documentary, Maps & Engineering**
6. `movie_explain_3d` — **3D Movie Explain & Story Recap**
7. `mythology_3d` — **3D Epic Mythology & Sacred Realms**
8. `anime_3d` — **3D Painterly Anime World** *(CodeFrames live GPU backdrops)*
9. `stickman_3d` — **3D Stickman Storytelling**
10. `puppet_3d` — **3D Puppet, Felt & Clay Studio**
11. `sticker_3d` — **3D Pop-Art Vinyl Sticker**
12. `vox_3d` — **Vox 3D Pop-Up Paper Diorama**
13. `doodle_3d` — **3D Hand-Drawn Sketchbook & Crayon**
14. `noir_3d` — **3D Suspense Noir & Crime**
15. `arcade_3d` — **3D Retro Voxel & Synthwave Arcade**
16. `survival_3d` — **3D Survival & Extreme Challenge**
17. `blocky_story` — **3D Roblox / Blocky Storytime**

## 3. MCP Tools (10) & Unified Engines
- **MCP Tools:** `trendy3d_status`, `trendy3d_list_styles`, `trendy3d_plan_short`, `trendy3d_route_engine`, `trendy3d_validate_story`, `trendy3d_render_command`, `trendy3d_watch_reference`, `trendy3d_cutaway_command`, `trendy3d_qc_sync`, `trendy3d_repurpose`.
- **Engines:** `code_3d` (`$0`), `cutaway` (`Blender 4.x` on Desktop + `Three.js Web3D` on Android Phone), `ai_image` (`deepdoc` + `depthshot.js`), `ai_video_flow` (`deepx-google-flow`), `hybrid_3d` (Blender/Sculta `.glb`).

## 4. Non-Negotiable Director Laws
- **Precision Voice-to-Asset Lock:** Always synthesize per-shot (`studio.py voice`) or run `studio.py sync --fix --lock-cues --strict` before rendering; bind action triggers (`fireAt`, `collapseAt`, `fx.at`, `worldFx.start`) to `"cue:<word>"` or `"highlight"` so 3D assets hit the exact millisecond the word is spoken (0ms drift across Desktop WebGL & Android Software 3D).
- **Calm, Silky Cutaway Pacing (`cutaway_3d`):** Default `calm_cinematic` (`≥45f` `smootherstep` glides, `≥12f` smoothstep drops, zero frantic shake, exact Frame-0 loop-back, zero hardcoded scenes).
- **Stage Real Physical Story Action & Zero Empty Space:** Visually inspect `build/preview/sheet.jpg` / `studio.py sheet` AND pass **15-Gate Critique QA** + **`studio.py qc --fix`** before delivering.
- **Zero Flat Box Style & Zero API Key Leaks:** Never use flat box style (`box_3d` is permanently removed) and never hardcode or log API keys.
- **COMPULSORY Anti-Robot Humanized Voice & Silence Remover Law (NON-NEGOTIABLE):** NEVER ship flat, monotone, or robotic audio! Every voiceover MUST run through native **Cartesia Sonic 3.6** (`2026-08-14` `generation_config`, `--emotion auto` 3-act acting arc, 58 emotions, 31 Emotive/Hindi voices: `kyle`, `leo`, `maya`, `tessa`, `monica`, `gavin`, `anuj`, `dev`, `siya`, etc.) or free Edge Neural TTS with **compulsory per-shot dead-air silence trimming, 12ms cosine edge fades, and `human-warm` `-14 LUFS` studio mastering**.
