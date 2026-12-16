# Trendy 3D Animation (v1.4.0 — Universal Cutaway 3D One-Take Engine, Zero-NumPy Broadcast QC Suite & Mobile Eco-Friendly Android + Desktop AntiGem Plugin)

A complete, universal **2.5D/3D Cinema Director & One-Take Cutaway Studio** built for **Android Phones (2–4 GB RAM Termux / AntiGem Mobile), Windows, macOS, and Linux** — featuring **17 Pure Volumetric 3D/2.5D Styles** (ZERO flat box style!), `<55 MB` peak RAM `--eco` mode (`h264_mediacodec` live HW probe + `os.nice(10)` + thermal pacing + auto scratch cleanup + `studio.py clean`), **ZERO `numpy`**, **ZERO Chrome**, **ZERO Node.js**, **ZERO `npm install`**, and **ZERO API keys required**.

## What's New in v1.4.0
- **Official 17th Style — Universal One-Take 3D Cutaway Engine (`cutaway_3d`, `core/cutaway/`):**
  - **Zero Hardcoding (`film.json`):** Build ANY calm, silky vertical 9:16 one-take cross-section build film (underground bunkers, submarines, castles, pyramids, dams, Mars bases, caves, `"If you..., you have built..."` shorts).
  - **Pure-Math 2D Interval Subdivision Cutaway Carver:** Zero Booleans, seamless world-space PBR materials (40+ presets), `calm_cinematic` default pacing (`≥45f` `smootherstep` camera glides, `≥12f` `smoothstep` build drops, zero frantic shake, exact Frame-0 loop-back).
  - **Desktop + Android Dual Engine:**
    - **Tier 1 (Desktop Blender 4.x):** Raytraced EEVEE Next / Cycles (Metal/CUDA/CPU), AgX tone map, `180°` shutter motion blur, MPFB 163-bone rigged characters (with procedural 7-head fallback), live-drawing 3D cream tube outlines & block arrows.
    - **Tier 2 (Android Phone / Mobile / Zero-Blender):** Compiles the exact same `film.json` into a self-contained Three.js WebGL PBR player (`player.html`, `30–60 fps` live on Android) + deterministic `window.renderAt(t)` headless MP4 export.
- **Precision Voice-to-Asset Sync & Semantic Match Engine (`core/sync_engine.py`, `studio.py sync --fix --lock-cues`):**
  - **Sample-Locked Per-Shot Voice Synthesis (`core/voice.py`):** Synthesizes per-shot across Edge-TTS (`WordBoundary` capture), Cartesia Sonic, and Offline Native TTS (`espeak-ng`/`say`/SAPI), trims excessive dead air cleanly, concatenates sample-accurately, and writes exact ground-truth `shots[]`, `lines[]`, and `words[]` timestamps (**0.000s cross-shot drift**).
  - **Monotonic DP Word Aligner + PCM Speech-Onset Trimming (`core/align.py`):** Zero cascading phase shift on hyphenated compounds (`red-hot`, `X-ray`, `seventy-four`), numbers (`1831`), and Hindi/Devanagari captions, with zero backward overlaps and automatic stale-timing freshness guards (`story_hash` + `audio_sig`).
  - **Word-Level `"cue:<phrase>"` & `"highlight"` Triggers in BOTH WebGL Three.js & Android Software 3D:** Resolves `fireAt`, `collapseAt`, `fx.at`, `worldFx.start`, `cast.do.at`, and `camera.keys.at` to the exact millisecond the trigger word is spoken, with **0ms shot-boundary parity** between Desktop WebGL and Android Software 3D!
  - **Multilingual (EN + Hindi + Hinglish) Semantic Asset Matching + 25+ Android Prop Renderers:** Ensures spoken concepts (`heart`/`dil`, `brain`/`dimag`, `cannon`/`tope`, `globe`/`duniya`, `money`/`paisa`, `clock`/`samay`, `dna`, `lungs`, `chart`, `phone`, `book`, `trophy`) always spawn and render their matching 3D prop instead of generic placeholders.
  - **Fresh Audio Duration Guard (`core/mix.py`, `core/router.py`, `core/cutaway/post_compositor.py`):** Eliminates stale `render.json` truncation, feeds real voice timings into AI Image/Flow router packs, resolves bundled SFX locally with zero hardcoded paths, and auto-holds the final frame if narration runs longer than cutaway video.
- **Zero-NumPy Broadcast QC, Timing, Sync & Repurpose Suite (`studio.py sync|qc|sheet|sync-check|pace|copy-lint|repurpose`):**
  - `studio.py sync --project <dir> --fix --lock-cues --strict` — Auto-refreshes stale timing, clamps/locks overflowing cues to `"cue:<word>"`, and repairs missing semantic props.
  - `studio.py qc video.mp4 --fix` — 4×3 tile still-stretch, black-gap, Frame-0 cover & opening 2s hook checks + true 2-pass `-14 LUFS / -1 dBTP` loudness repair.
  - `studio.py sheet video.mp4 -o sheet.png` — Evenly spaced or scene-cut director contact sheet.
  - `studio.py sync-check --video v.mp4 --sfx thud.wav --at 4.2` — Pure-Python `struct.unpack` SFX-to-movement `±120ms` verifier.
  - `studio.py pace vo.mp3 --text-file script.txt --clamp --max-wpm 155` — Calm WPM guard + pitch-preserving FFmpeg `atempo` + `"cue:<phrase>"` audio-anchored resolver.
  - `studio.py copy-lint film.json` — AI-slop, em-dash, cliché & brand avoid-phrase linter.
  - `studio.py repurpose film.json --video v.mp4 --out publish` — `.srt`/`.vtt`, `16:9`/`1:1` cutdowns, `DESCRIPTION.md`, thumbnail strip & `publish_kit.json`.
- **10 MCP Tools, 15-Gate Critique QA & 11-Gate Universal Release Verification (`studio.py selftest`):**
  - Added `trendy3d_cutaway_command`, `trendy3d_qc_sync`, `trendy3d_repurpose` alongside the 7 core tools, plus Gates 14–15 (`14_voice_timing_sync`, `15_voice_asset_match`) and Self-Test Gate 11.

## Core Studio Highlights
- **Hand-Inked 2.5D/3D Animated Story Short Engine (`toon_short_3d`):**
  - `engine/js/ink-pass.js` (`WorldInkPass`), `engine/js/paint-hd.js` hand-painted Canvas2D textures, `engine/js/toon-cast.js` (`rig: "toon2d"`), 9 in-world 3D action FX, `pirate_ship`, `bridge_town`, `memory_alley`, `cannon_3d`, `furnace_3d`, `cauldron_3d`, `giant_wave_3d`.
- **All 17 Pure Volumetric 3D/2.5D Styles (Zero Roblox Bias, Zero Empty Space, Zero Box Style):**
  - `toon_short_3d`, `cutaway_3d`, `anatomy_3d`, `psychology_3d`, `documentary_3d`, `movie_explain_3d`, `mythology_3d`, `anime_3d`, `stickman_3d`, `puppet_3d`, `sticker_3d`, `vox_3d`, `doodle_3d`, `noir_3d`, `arcade_3d`, `survival_3d`, `blocky_story`.
- **Cinema Director & Reference Reverse-Engineering:**
  - Bundled `engine/js/depthshot.js` (Still-to-Film WebGL2 2.5D parallax), 14 director reference bibles, and `studio.py watch <video_or_url> --out ref_study`.

## Quick Start
```bash
python3 studio.py doctor
python3 studio.py selftest
python3 studio.py styles

# Universal One-Take 3D Cutaway (`cutaway_3d` — Desktop Blender 4.x + Android Web3D)
python3 studio.py cutaway validate core/cutaway/presets/ocean_submarine.json
python3 studio.py cutaway preview  core/cutaway/presets/ocean_submarine.json --out out_sub
python3 studio.py cutaway render   core/cutaway/presets/ocean_submarine.json --out out_sub --qc --fix-loudness --publish-kit
CUTAWAY3D_MOBILE=1 python3 studio.py cutaway render core/cutaway/presets/ocean_submarine.json --out out_sub --engine web3d --mobile

# Story-Driven 2.5D/3D Autopilot + Precision Voice-to-Asset Sync + Broadcast QC & Publish Kit
python3 studio.py autopilot --project projects/demo --style toon_short_3d --aspect 9:16 --eco --clean
python3 studio.py sync --project projects/demo --fix --lock-cues --strict
python3 studio.py qc out/video.mp4 --fix
python3 studio.py sheet out/video.mp4 -o out/contact_sheet.png --count 10 --cols 5
python3 studio.py sync-check --video out/video.mp4 --sfx hit.wav --at 4.20 --kind impact
python3 studio.py pace audio/vo.mp3 --text-file script.txt --clamp --max-wpm 155
python3 studio.py copy-lint film.json
python3 studio.py repurpose film.json --video out/video.mp4 --out out/publish --aspects 16:9,1:1
```
