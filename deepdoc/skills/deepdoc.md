---
name: deepdoc
description: Documentary, moral story, and commercial video production (v2.7.0 — Android Phone & Desktop Universal) with 14 bundled flat studio fonts (zero Devanagari tofu or Android libass errors), bundled studio BGM/SFX audio kit, Android Anti-LMK high-speed render shield, consistency-proof character & style locking, schema-exact parallel Google Flow execution (both Image-Only and Image+Video), official Google AI Studio TTS formatting, and hardware-accelerated FFmpeg editing. Companion image-story-director skill handles dedicated still-image-only storyboards & consistency proof.
version: 2.7.0
---

# DeepDoc — Android & Desktop Consistency-Proof Video Studio (v2.7.0)

**DeepDoc** is a standalone AntiGem video-production skill and Python backend (`skills/deepdoc/engine.py`).
- **Multi-Niche Documentaries, Moral Stories & Explainers (`45s` to `30 min`)**: Finance, Biography, History, Geopolitics, True Crime, Science/Tech, Business, and Moral/Rural Stories across `cinematic_2d`, `painterly_2d`, `vox_collage`, `noir_dossier`, `minimal_editorial`, `pixel_8bit`, `photoreal_commercial`, `photoreal_cinematic`, and custom reference-image styles — supporting BOTH **`Image-Only` (Consistency-Proof 2-Wave Pilot + Parallel)** AND **`Image + Video` (Keyframe-First Start-Frame Locked)** pipelines.
- **Brand Commercials & Service/Product Ads (`30s–90s`)**: High-converting photorealistic or hybrid `9:16` + `16:9` dual-master ads (`COMMERCIAL_ADS.md`).

## Project Intake & Routing (Ask Once, Zero Double Questions)

Read `deepdoc/PROJECT_INTAKE.md` first. Ask ONLY missing items in one concise sequence and persist confirmed choices in `project_state.json`:
1. **Visual Style + Reference Image(s) + Generation Pipeline** (`Image-Only` vs `Image + Video`)
2. **Topic** (use `engine.py trends` for live ideas) or pasted **Script**
3. **Duration + Aspect Ratio (`9:16` / `16:9`) + Language**
4. **Voiceover Source** (`Google AI Studio` -> `engine.py aistudio-script` with separate Style field + `<short pause>`/`<breath>`/`<sigh>`, zero `[square brackets]`; OR Cartesia / ElevenLabs / Edge / custom audio)
5. **Google Flow Mode** (`Agent Mode` vs `Standard Mode` — asked ONCE per project, never re-asked!)
6. **Scene Gap (Image-Only)** — default **`3.0s` clause-synced (Recommended — ~20 crisp consistent scenes/min)**, or `1.5s`, `2.0s`, `2.5s`, `3.5s`, `4.0s`, `4.5s`, or `0.5s–1.2s` ONLY for rapid montage.

For dedicated image-model-only stories, ALSO read `image-story-director/SKILL.md` (v2.0.0) — both skills share the exact same **4-Lock Consistency-Proof Image-Only Pipeline** and `engine.py --generation-pipeline image_only` renderer!

## Consistency-Proof, Android-Universal & Crazy-Speed Architecture (v2.7.0)

0. **100% Standalone Android Phone (Termux / AntiGem Mobile / proot-Ubuntu) + Desktop Parity**:
   - Run `python3 engine.py doctor` first on any fresh phone or machine to verify FFmpeg, `libass` HarfBuzz, H.264 encoders, bundled fonts, and audio in <1 second.
   - **14 Bundled FLAT Studio Fonts (`skills/deepdoc/fonts/`)**: `Baloo2-Bold/ExtraBold`, `NotoSansDevanagari-Bold/VF`, `NotoSerifDevanagari-VF`, `Khand-Bold`, `Kalam-Bold`, `Montserrat-Bold/ExtraBold`, `Manrope-Bold/SemiBold`, `PlayfairDisplay-Bold`, `Lora-Bold`, `SpaceMono-Bold` — stored FLAT (zero subdirectories so Android/Linux `libass` loads 100% of them with zero `Read failed, 21: Is a directory` errors and zero Hindi tofu boxes!). Captions, speech bubbles, and titles look **pixel-identical on Android phones AND Macs**.
   - **Bundled Self-Contained Studio BGM & SFX Kit (`skills/deepdoc/audio/`)**: 5 seamless niche BGM beds + 8 curated low-sound SFX built directly inside `deepdoc` so standalone Android installs (without `2d-video-editing-studio`) ALWAYS render rich `-14.0 LUFS` sidechain-ducked soundtracks!
   - **Android Anti-LMK Memory Shield & Crazy Mobile Speed**: Auto-detects Android/Termux/low-RAM (`is_android_mobile()`), caps concurrent FFmpeg workers to `2`, caps oversample to `1.55x`, probes `h264_mediacodec` HW -> ARM64 NEON `libx264 -preset veryfast` (`ultrafast` intermediates, `-threads 2`), and runs aggressive GC so Android phones never hit LMK `SIGKILL` (exit 137) while rendering crazy fast!

1. **Zero Schema Errors on `extension_deepx-google-flow` MCP**:
   - NEVER pass illegal keys (`strict_reference_lock`, `auto_fallback_model`, `start_frame` on `deepx_generate`, or string `"4s"` duration) — `deepx_generate` enforces `additionalProperties: false`!
   - Always use exact verified tools: `flow_upload_media`, `flow_rename_media { media_id, title }`, `flow_generate_image { items }` (parallel!), `flow_generate_video { items }` (parallel with `start_frame`, NEVER combined with `references`!), `flow_agent_set_instructions`, `flow_agent_configure`, `deepx_generate` (Agent Mode with integer `duration`, `wait_seconds: 45`, `download_concurrency: 12`), and `deepx_job_status` / `flow_get_job`.
2. **Single-Frame Hero Character Portraits (NO Split-Panel Turnaround Leaks!)**:
   - Pass 1 generates **ONE clean full-bleed 3/4 medium-close hero portrait per `CHAR_XX`** + empty `LOC_XX` plates **IN PARALLEL in ONE `flow_generate_image { items }` call (~25s total)**, then renames every asset (`STYLE_REF_01`, `CHAR_01`, `LOC_01`) and saves real `media_id`s in `plans/flow_references.json`. Never feed 4-panel turnaround grids into Flow!
3. **2-Wave Consistency-Proof Image Generation (BOTH Image-Only & Image+Video Keyframes!)**:
   - **Wave 1 (Pilot Anchor — 3–4 representative shots)**: Generate Beat 1 + primary character shots -> visually inspect (`read_file`) + run `engine.py contact-sheet` -> promote verified hero shot as **`ANCHOR_SCENE_01`**.
   - **Wave 2 (Full Parallel Remaining Wave)**: Re-attach `[STYLE_REF_01, CHAR_XX, LOC_XX, ANCHOR_SCENE_01]` on every scene!
     - *Standard Mode*: ONE parallel `flow_generate_image { items: [...] }` call (5x–10x faster than serial beat-by-beat calls!).
     - *Agent Mode*: Fast `<= 12` (Image-Only) or `<= 20` (Keyframes) batched `deepx_generate` calls with `hero_references` + `references` (NO 1-prompt fragmentation!).
4. **Start-Frame Locked All-At-Once Video Pass (`image_plus_video` ONLY)**:
   - *Agent Mode*: Attach ALL locked scene keyframes (`001_scene_001_KF` ..) in ONE `deepx_generate { generation_mode: "agent", media_type: "video", max_per_part: 24, duration: 4, resolution: "720p", wait_seconds: 45 }` batch -> generates 10+ consistent clips in ~90–120 seconds!
   - *Standard Mode*: ONE parallel `flow_generate_video { items: [...] }` call with per-item `start_frame` (no conflicting `references`).
5. **Quantitative Consistency Proof + Hardware-Accelerated Video Editing**:
   - `engine.py verify-media` produces a native-aspect (`9:16` or `16:9` — zero cropped faces!) `plans/consistency_contact_sheet.jpg` + `plans/consistency_report.json` with Palette Coherence Score (`0–100%`) and Split-Grid Artifact Detector so ONLY drifted scenes get regenerated.
   - Hardware-accelerated **`h264_videotoolbox`** (macOS) / fast multi-worker `libx264` rendering (`1.85x` sub-pixel V-Zoom, chunked `xfade`, harmonized gold optical blur-focus subtitles that never vanish on top pins, 9:16 + 16:9 auto-placed speech bubbles, `-14.0 LUFS` sidechain BGM) + **Style-Aware 18-Gate Strict QA (`G01–G18`)**.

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
- `../image-story-director/SKILL.md` — Dedicated Consistency-Proof Image-Only director guide (v2.0.0)
