---
name: cutaway-3d-studio
description: "Universal 3D Cutaway One-Take Video Studio v1.1.0 (Desktop Blender 4.x + Android Phone / Mobile Web3D Three.js + Production QC/Sync/Publish Suite). Turn ANY topic, script, or explainer concept into a calm, silky-smooth, vertical 9:16 one-take 3D cutaway build-up video (underground shelters, submarines, castles, pyramids, dams, spacecraft, machines, caves, 'If you..., you have built...' shorts). Zero hardcoded scenes: driven 100% by `film.json` with pure-math 2D cutaway carving (zero Booleans), calm smootherstep camera choreography with exact Frame-0 loop-back, rigged 7-head 3D characters, 180° shutter motion blur, in-world 3D teaching outlines & arrows, 4 caption styles, frame-synced studio SFX (-14 LUFS), PLUS integrated Agent Video Toolkit QC (visual still/black/hook checks + 2-pass loudnorm --fix), contact-sheet critique, movement-to-SFX sync-check, WPM voice pace clamping, audio-anchored `cue:` binding, AI-slop copy-lint, SRT/VTT subtitles, 16:9/1:1 repurposing, and Publish Kit."
version: 1.1.0
---

# Cutaway 3D Studio (v1.1.0) — Universal 3D One-Take Cutaway & Production Studio

Make ANY **3D cutaway / cross-section one-take build video** — underground shelters, submarines, medieval castles, dams, pyramids, Mars bases, caves, volcanoes, machines, or viral `"If you..., you have built..."` shorts — from a single declarative `film.json` blueprint, running smoothly on **both Desktop and Android phones** with full broadcast QC, sync verification, and publishing automation.

## Core Design Principles (Non-Negotiable)
1. **Zero Hardcoding:** Every world, cutaway cavity, prop, character, animal, weather transition, 3D teaching outline, arrow, camera move, caption, and SFX is declared in `film.json`. Never hardcode geometry for a specific story.
2. **Calm, Silky, Mesmerizing Pacing (`calm_cinematic` default):**
   - Never frantic, jerky, or rushed.
   - Camera moves use `smootherstep` over **`48–72 frames` (`1.6–2.4s`)** with `0°` roll and **zero overshoot**, separated by **`1.8–3.2s` calm readable holds** with slow breathing drift (`1.5–2°/s`).
   - Build drops use smoothstep over **`14–18 frames`** with `1%` settle sink and **zero harsh bounce**.
   - Every film ends with a velvety **`54–60 frame` glide back to the exact Frame 0 camera** so it loops endlessly.
3. **Cross-Platform Desktop + Android Phone Dual Engine (Zero NumPy Required):**
   - **Tier 1 (`--engine blender`, Desktop / Android proot Blender):** `engine/blender_compiler.py` compiles `film.json` into a full Blender 4.x `.blend` with raytraced EEVEE Next (or Cycles), AgX tone mapping, real `180°` shutter motion blur, and MPFB 163-bone rigged characters (with automatic procedural 7-head fallback if MPFB is absent).
   - **Tier 2 (`--engine web3d`, Universal Android Phone / Mobile / Zero-Blender):** `engine/web3d_compiler.py` compiles the **exact same `film.json`** into a self-contained Three.js PBR WebGL HTML5 player (`player.html`) that runs live at `30–60 fps` right inside Android browsers and AntiGem chat (`html_app`), AND exposes `window.renderAt(t)` / `window.TOTAL` / `window.ready` for deterministic headless Chromium / `motlab video` MP4 export.
   - Auto-detection (`--engine auto`) checks `CUTAWAY3D_MOBILE=1`, `ANDROID_ROOT`, `TERMUX_VERSION`, and Blender availability automatically.
4. **Full Broadcast QC, Timing, Sync & Repurposing Suite (Zero NumPy):**
   - `cli.py doctor` — checks Blender, GPU, FFmpeg HW encoders, Pillow, `motlab`, `yt-dlp`, Android/Mobile tier.
   - `cli.py lint` — catches em-dashes, AI clichés, and brand avoid-phrases before rendering.
   - `cli.py pace` — measures spoken WPM and applies pitch-preserving FFmpeg `atempo` clamping (`--max-wpm 155`) for calm narration; `--captions-json` binds `"cue:<phrase>"` timestamps cleanly.
   - `cli.py qc` — checks Frame-0 cover density, black gaps, frozen stretches (`4×3` tile motion), opening 2s hook, and EBU R128 loudness (`-14 LUFS / <= -1.0 dBTP`) with `--fix` 2-pass linear loudnorm (`-c:v copy`).
   - `cli.py contact-sheet` — tiles color-cut or evenly spaced frames into one critique PNG.
   - `cli.py sync-check` — verifies SFX audio peak lands within `±120ms` of real visual movement (`peak` / `impact` / `onset`).
   - `cli.py repurpose` — exports `.srt` + `.vtt`, `16:9` / `1:1` cutdowns, copy-linted `DESCRIPTION.md`, thumbnail candidates, and `publish_kit.json`.

## Reference Detail Files
Read these before authoring a new `film.json` blueprint:
- `visual-spec.md` — Full 692-line measured visual, lighting, proportion, acting, texture, teaching-graphic, and caption specification (`3d-if-you`).
- `cinematic-blur.md` — Real film-camera `180°` shutter linear-light motion blur & lens DoF finishing rules (`cinematic-look`).
- `script-prompts.md` — Viral `"If you..., you have built..."` idea & 6–7 fail/fix cycle script templates.
- `agent-toolkit-workflows.md` — Full QC, contact-sheet, SFX sync-check, WPM pacing, audio-anchored cues, copy-lint, and repurposing workflows.
- `yt-dlp-reference.md` — Download reference videos/audio/subtitles via `yt-dlp` for study.

## Complete CLI Reference
Run `engine/cli.py` from the plugin/skill directory:
```bash
CLI="<plugin_dir>/engine/cli.py"

# 1. Inspect Desktop/Android environment & GPU encoders
python3 "$CLI" doctor

# 2. Validate blueprint schema, calm-pacing rules & copy-lint
python3 "$CLI" validate film.json --brand brands/default.json

# 3. Preview FIRST (generates Android-ready Web3D player.html + Blender QA stills)
python3 "$CLI" preview film.json --out out_dir

# 4. Render final MP4 + SRT/VTT + automatic QC & Publish Kit
python3 "$CLI" render film.json --out out_dir --qc --fix-loudness --publish-kit
# Android / Mobile safe mode:
CUTAWAY3D_MOBILE=1 python3 "$CLI" render film.json --out out_dir --mobile

# 5. Standalone QC, Contact Sheet, SFX Sync-Check, WPM Pace Clamp & Repurpose
python3 "$CLI" qc out_dir/video.mp4 --fix
python3 "$CLI" contact-sheet out_dir/video.mp4 -o out_dir/sheet.png --count 10 --cols 5
python3 "$CLI" sync-check --video out_dir/video.mp4 --sfx thud.wav --at 4.20 --kind impact
python3 "$CLI" pace vo.mp3 --text-file script.txt --clamp --max-wpm 155
python3 "$CLI" repurpose film.json --video out_dir/video.mp4 --out out_dir/publish --aspects 16:9,1:1

# 6. Verify 10-point automated release gate
python3 "$CLI" self-test
```

## Universal `film.json` Schema Summary
- `meta`: `title`, `slug`, `variant` (`"A"`/`"B"`), `pacing_profile` (`"calm_cinematic"`), `fps` (`30`), `total_frames`, `width` (`1080`), `height` (`1920`), `motion_blur`, `shutter` (`0.5`), `caption_style` (`"A_bold"` | `"A_thin"` | `"A_phrase"` | `"B_neon_wave"`).
- `materials` *(optional)*: custom overrides (`matte`|`metal`|`emissive`|`translucent`|`strata`|`brick`) merged over 40+ built-in world-space PBR materials.
- `world`: sky gradient, single screen-left sun, `section` (`x`, `z`, `cavity_depth`, `back_depth`, `has_back_wall`, `material`, `surface_material`, `topsoil_material`), `scenery` (`spruce_forest`, `bushes`, `pebbles`, `roots`, `coral_reef`, `kelp`, `ocean_surface`).
- `cavities`: arbitrary `[{id, x:[x0,x1], z:[z0,z1], open_frame, close_frame}]` carved via pure-math 2D interval subdivision (zero Booleans).
- `objects`: declarative 3D meshes & assemblies (`box`, `cylinder`, `sphere`, `plank_row`, `beam_row`, `ladder`, `water_volume`, `point_light`, `tube_outline`, `arrow_3d`, `particle_burst`, `composite`) with smoothstep `anim` (`drop`, `pop`, `extrude_z`, `extrude_x`, `hide_toggle`, `shrink_down`, `hinge_rotate`, `draw_outline`, `bob_wave`, `spin`, `wag_z`).
- `characters`: `0..N` rigged 7-head characters (`skin_mat`, `shirt_mat`, `pants_mat`, `boots_mat`, `headgear`, `actions` with `pose`, `tool`, `loc`, `loc_end`, `rot_z`, `cycle_frames`).
- `camera`: `fov_vertical_deg`, `use_dof`, `loop_to_frame0`, `stations` (`[{frame, loc, target, ease}]`).
- `weather_events`, `stat_labels`, `captions`, `sfx` (supports `"cue:<spoken phrase>"` audio-anchored timestamps).

## Compulsory Anti-Robot Humanized Voice & Silence Remover Standard
- **NEVER ship flat, monotone, or robotic voiceovers!** Always narrate with expressive 3-act pacing via Cartesia Sonic 3.6 (`2026-08-14` native `generation_config`, 31 Emotive/Hindi voices: `kyle`, `leo`, `maya`, `tessa`, `monica`, `gavin`, `anuj`, `dev`, `siya`) or warm human recordings, **compulsorily strip awkward dead air** (`remove-silence` / breath-aware trimming), and finish with warm **`human-warm` `-14 LUFS` studio mastering** before syncing `"cue:<spoken phrase>"` SFX and captions.
