---
name: deepdoc
description: Documentary, moral story, and commercial video production (v3.0.0 — Phone-First Cinema Parity & 5-Lock Consistency-Proof Studio) with 9 styles (including sunlit_2d_illustrated), pure-PIL palette-extract, Signature-Grouped <=5 Micro-Batches in Agent Mode, cinema_story zero-clutter mode, 14 bundled flat static-bold studio fonts (pixel-identical Hindi/English lookahead gold captions + optional CTA pill on Android Phone & Desktop), bundled BGM/SFX (+ pure-VO --no-bgm/--no-sfx), sub-pixel crop+lanczos motion engine with Android Anti-LMK OOM shield, 18-Gate Strict QA, and Lock-5 verify-output visual proof strip.
version: 3.0.0
---

# DeepDoc — Phone-First Cinema Parity & 5-Lock Consistency-Proof Video Studio (v3.0.0)

**DeepDoc** is a standalone AntiGem video-production skill and Python backend (`skills/deepdoc/engine.py`) engineered so **Android Phones (Termux / AntiGem Mobile / proot) AND Desktops produce 100% identical cinema-grade results** with zero custom render scripts.
- **Multi-Niche Documentaries, Moral Stories & Explainers (`45s` to `30 min`)**: Finance, Biography, History, Geopolitics, True Crime, Science/Tech, Business, and Moral/Rural Stories across **9 built-in styles** (`cinematic_2d`, `sunlit_2d_illustrated`, `painterly_2d`, `vox_collage`, `noir_dossier`, `minimal_editorial`, `pixel_8bit`, `photoreal_commercial`, `photoreal_cinematic`) plus custom reference-image styles extracted deterministically via `engine.py palette-extract` — supporting BOTH **`Image-Only` (5-Lock Consistency-Proof)** AND **`Image + Video` (Keyframe-First Start-Frame Locked)** pipelines.
- **Brand Commercials & Service/Product Ads (`30s–90s`)**: High-converting photorealistic or hybrid `9:16` + `16:9` dual-master ads (`COMMERCIAL_ADS.md`).

## Project Intake & Routing (Ask Once, Zero Double Questions)

Read `deepdoc/PROJECT_INTAKE.md` first. Ask ONLY missing items in one concise sequence and persist confirmed choices in `project_state.json`:
1. **Visual Style + Reference Image(s) + Generation Pipeline** (`Image-Only` vs `Image + Video`)
2. **Topic** (use `engine.py trends` for live ideas) or pasted **Script**
3. **Duration + Aspect Ratio (`9:16` / `16:9`) + Language**
4. **Voiceover Source** (`Google AI Studio` -> `engine.py aistudio-script` with separate Style field + `<short pause>`/`<breath>`/`<sigh>`, zero `[square brackets]`; OR Cartesia / ElevenLabs / Edge / custom audio)
5. **Google Flow Mode** (`Agent Mode` vs `Standard Mode` — asked ONCE per project, never re-asked!)
6. **Scene Gap (Image-Only)** — default **`3.0s` clause-synced (Recommended — ~20 crisp consistent scenes/min)**, or `1.5s`, `2.0s`, `2.5s`, `3.5s`, `4.0s`, `4.5s`, or `0.5s–1.2s` ONLY for rapid montage.

For dedicated image-model-only stories, ALSO read `image-story-director/SKILL.md` (v3.0.0) — both skills share the exact same **5-Lock Consistency-Proof Image-Only Pipeline** and `engine.py --generation-pipeline image_only` renderer!

## 5-Lock Consistency-Proof & Phone-First Cinema Architecture (v3.0.0)

0. **100% Standalone Android Phone (Termux / AntiGem Mobile / proot-Ubuntu) + Desktop Parity**:
   - Run `python3 engine.py doctor` first on any fresh phone or machine to verify FFmpeg, `libass` HarfBuzz, H.264 encoders, bundled fonts, mobile render profile, and audio in <1 second.
   - **14 Bundled FLAT Static-Bold Studio Fonts (`skills/deepdoc/fonts/`)**: `NotoSansDevanagari-Bold`, `Baloo2-Bold/ExtraBold`, `Manrope-Bold/SemiBold`, `Montserrat-Bold/ExtraBold`, `Khand-Bold`, `Kalam-Bold`, `PlayfairDisplay-Bold`, `Lora-Bold`, `SpaceMono-Bold` — stored FLAT (zero subdirectories so Android/Linux `libass` loads 100% of them with zero `Read failed, 21: Is a directory` errors, zero thin Variable-Font drift, and zero Hindi tofu boxes!). Captions render **pixel-identical on Android phones AND Macs** with beat-locked boundaries (zero caption bleed across scene cuts!), lookahead optical gold highlighting, Reels/Shorts safe zones (`76px`, `margin_v=325px` on 9:16), Hindi+English power words, and optional sky-zone CTA pill (`--cta "Subscribe @handle"`).
   - **Bundled Self-Contained Studio BGM & SFX Kit + Pure-VO Option (`--no-bgm --no-sfx`)**: 5 seamless niche BGM beds + 8 curated low-sound SFX built directly inside `deepdoc` so standalone Android installs ALWAYS render rich `-14.0 LUFS` soundtracks, OR cleanly disable BGM/SFX for pure storytelling voiceovers without custom scripts!
   - **Ultra-Fast Sub-Pixel `yuv444p` Crop+Lanczos Motion + Android Anti-LMK OOM Shield**: Replaced slow/jittery `zoompan` with sub-pixel quintic smootherstep `crop+lanczos` (~3x faster, ~60% less RAM, zero jitter!), supports exact palette preservation (`--preserve-palette` / `sunlit_2d_illustrated` / `cinema_story` — zero dark vignette mud!), auto-caps workers (`1` on <=4.5GB / `2` on 6GB+ phones), `oversample=1.35`, `xfade_chunk_max=5`, Whisper `base -> tiny`, and auto-retries on OOM!

1. **Zero Schema Errors on `extension_deepx-google-flow` MCP**:
   - NEVER pass illegal keys (`strict_reference_lock`, `auto_fallback_model`, `start_frame` on `deepx_generate`, or string `"4s"` duration) — `deepx_generate` enforces `additionalProperties: false`!
   - Always use exact verified tools: `flow_upload_media`, `flow_rename_media { media_id, title }`, `flow_generate_image { items }` (parallel!), `flow_generate_video { items }` (parallel with `start_frame`, NEVER combined with `references`!), `flow_agent_set_instructions`, `flow_agent_configure`, `deepx_generate` (Agent Mode with integer `duration`, `wait_seconds: 45`, `download_concurrency: 12`), and `deepx_job_status` / `flow_get_job`.
2. **Lock 1 — `palette-extract` + Single-Frame Hero Portraits + Palette-vs-Subject Separation**:
   - When the user shares reference images, run `python3 engine.py palette-extract --images references/*.jpg` to sample exact hex swatches deterministically (pure PIL, zero heavy ML deps!). Keep `PALETTE_REF` separate from topic-matched `STYLE_REF_01` when reference scenery differs from story setting (never let village references bleed into city scenes!).
   - Pass 1 generates **ONE clean full-bleed 3/4 medium-close hero portrait per `CHAR_XX`** (NEVER 4-panel split grids!) + empty `LOC_XX` plates **IN PARALLEL in ONE `flow_generate_image { items }` call (~25s total)**, then renames every asset (`STYLE_REF_01`, `CHAR_01`, `LOC_01`) and saves real `media_id`s in `plans/flow_references.json`.
3. **Lock 2 & Lock 3 — Wave-1 Pilot + Signature-Grouped `<= 5` Micro-Batches (Agent Mode) / Parallel `items[]` (Standard Mode)**:
   - **Wave 1 (Pilot Anchor — 3–4 representative shots)**: Generate Beat 1 + primary character shots -> visually inspect (`read_file`) -> promote verified hero shot as **`ANCHOR_SCENE_01`**.
   - **Wave 2 (Zero-Bleed Remaining Wave)**: Re-attach `[STYLE_REF_01, CHAR_XX, LOC_XX, ANCHOR_SCENE_01]` on every scene!
     - *Agent Mode*: **Strictly group scenes by exact `(STYLE_REF_01, CHAR_XX, LOC_XX)` reference signature in `<= 5`-shot micro-batches (`Batch A`, `Batch B`, `Batch C1/C2`...)** — ZERO character bleed, ZERO location bleed, ZERO Agent fatigue on Phone or Desktop!
     - *Standard Mode*: ONE parallel `flow_generate_image { items: [...] }` call (up to 24 scenes with exact per-item `references`).
4. **Lock 4 — Quantitative Consistency Proof (`verify-media`) + `cinema_story` Zero-Clutter Mode**:
   - `engine.py verify-media` scans BOTH `media/clips/` & `media/scenes/` (and `media/masters/`), runs pure-PIL/numpy Palette Coherence scoring (`0–100%`) + Split-Grid Artifact Detection, and produces native-aspect `plans/consistency_contact_sheet.jpg` + `plans/consistency_report.json`.
   - `--editorial-mode cinema_story` (auto-selected for `moral_story` / `sunlit_2d_illustrated` / custom-palette `image_only`) emits ZERO unwanted bubble/card spam and preserves 100% of custom reference color palettes, plus natively honors custom `plans/vo_beat_sync.json` cut points & Sparrow/Train camera choreography (`push_in`, `push_in_low`, `pull_out`, `pan_lr`, `pan_rl`, `tilt_up`, `tilt_down`)!
5. **Lock 5 — Style-Aware 18-Gate Strict QA (`G01–G18`) + Post-Render `verify-output` Proof Strip**:
   - Run `python3 engine.py qa --strict` (18/18 PASS) -> `python3 engine.py render` -> **`python3 engine.py verify-output`** (`ffprobe` stream + A/V sync delta + `-14 LUFS ebur128` + `blackdetect` + 6-frame native-aspect **`output/qa_frames_strip.jpg`** inspected via `read_file` before delivery!).

## Detail Guides (in `skills/deepdoc/`)

- `SKILL.md` — Complete operational playbook & verified CLI commands
- `PROJECT_INTAKE.md` — Shared 6-question intake, per-project state & visual reference contract
- `GOOGLE_FLOW_DEEPX_PIPELINE.md` — Exact schema-verified `extension_deepx-google-flow` MCP payloads & 2-Wave Parallel flow
- `PROMPT_ENGINE_AGENT.md` — Creative Director 4-Section Blueprint & VO-to-Visual Alignment rules
- `AGENT_RULES.md` — Polling (`45s`), batching, recovery, and speed discipline
- `STORY_ENGINE.md` — 7-Act documentary & short-form moral/viral story architecture
- `MULTI_DURATION_PACING.md` — `3s` / `4s` / `10s` / `15s` & Image-Only pacing matrix
- `AUTOPILOT_EDITOR_SPEC.md` — Smooth V-Zoom, `xfade` transitions, captions & audio mastering
- `QUALITY_CONTROL.md` — Strict 18-Gate QA (`G01–G18`) + Consistency Proof acceptance rules
- `COMMERCIAL_ADS.md` & `THUMBNAIL_ENGINE.md` — Ad production & High-CTR thumbnails
- `../image-story-director/SKILL.md` — Dedicated 5-Lock Consistency-Proof Image-Only director guide (v3.0.0)
