---
name: deepdoc
description: >-
  DeepDoc v2.7.0 (Android Phone & Desktop Universal Consistency-Proof Edition) — Multi-Niche
  Documentary, Moral Story & Brand Commercial Video Studio. Ships with 14 bundled FLAT studio
  fonts (pixel-identical Hindi/Devanagari/Hinglish/English typography on Android Termux & macOS),
  bundled studio BGM & SFX kit (zero silent standalone renders), Android Anti-LMK Memory Shield
  (`h264_mediacodec` / ARM64 NEON `veryfast` + `h264_videotoolbox`), schema-exact parallel Google
  Flow execution (`Nano Banana 3 -> 2.1 -> Pro -> 2 Lite` + `Omni Flash 1.2` / `Veo 3.1 - Lite`),
  Single-Frame Hero Character Portraits (zero split-grid leaks), 2-Wave Pilot + Parallel
  Image-Only Consistency Proof with `ANCHOR_SCENE_01` reinjection, Keyframe-First Start-Frame
  Video Lock in BOTH Agent Mode and Standard Mode, official Google AI Studio Speech Playground
  formatting, native-aspect quantitative Consistency Contact Sheet Audit, and Style-Aware
  18-Gate Strict QA (G01–G18).
version: 2.7.0
plugin_id: deepdoc
allowed-tools:
  - deepx_check_login
  - deepx_model_status
  - deepx_get_options
  - flow_create_project
  - flow_upload_media
  - flow_rename_media
  - flow_generate_image
  - flow_generate_video
  - flow_get_job
  - flow_agent_set_instructions
  - flow_agent_configure
  - deepx_generate
  - deepx_job_status
  - deepx_flow_agent_status
  - deepx_flow_agent_toggle
  - deepx_flow_agent_approve_all
  - deepx_download_media
  - deepx_upscale_media
  - flow_extend_video
---

# DeepDoc — Android & Desktop Consistency-Proof Production Playbook (v2.7.0)

Standalone autonomous documentary, moral story, and commercial video backend covering **9 niches** (`finance`, `biography`, `history`, `geopolitics`, `crime`, `tech_science`, `business`, `commercial`, `moral_story`), **8 visual style presets** (`cinematic_2d`, `painterly_2d`, `vox_collage`, `noir_dossier`, `minimal_editorial`, `pixel_8bit`, `photoreal_commercial`, `photoreal_cinematic`) plus custom reference-image styles (`--custom-style` / `--custom-palette` / `--custom-bg`), **BOTH pipelines** (`image_only` AND `image_plus_video`), **20 upright caption animations**, and **Commercial Ads (`COMMERCIAL_ADS.md`)**.

---

## UNBREAKABLE v2.7.0 PRODUCTION LAWS (NEVER VIOLATE)

### Law 0 — Android Phone (Termux / AntiGem Mobile) & Desktop 100% Universal Parity
- **1-Second Environment Doctor**: On any new phone or machine, run `python3 engine.py doctor` to verify FFmpeg, `libass` HarfBuzz, H.264 encoders, 14 bundled flat fonts, and 13 bundled studio audio tracks.
- **Zero Font Fallback or Hindi Tofu on Android**: DeepDoc bundles **14 authentic static Bold/SemiBold `.ttf` fonts FLAT inside `skills/deepdoc/fonts/`** (`Baloo 2`, `Noto Sans Devanagari`, `Noto Serif Devanagari`, `Khand`, `Kalam`, `Montserrat`, `Manrope`, `Playfair Display`, `Lora`, `Space Mono`). `libass` ALWAYS receives this FLAT `:fontsdir` (never nested subdirectories!) so Android phones, Linux, Windows, and Macs render **100% pixel-identical broadcast captions, speech bubbles, and titles**.
- **Zero Silent Standalone Renders**: DeepDoc bundles 5 loopable studio BGM beds + 8 curated low-sound SFX inside `skills/deepdoc/audio/` (`resolve_audio_asset_file` auto-bridges `.wav -> .mp3` & mood fallbacks even when `2d-video-editing-studio` is not installed).
- **Android Anti-LMK Memory Shield**: Automatically detects Termux / AntiGem Mobile / proot-Ubuntu / `<= 6GB` RAM (`DEEPDOC_MOBILE=1` override), caps concurrent FFmpeg workers to `2` (`-threads 2`), caps oversample to `1.55x`, probes `h264_mediacodec` -> ARM64 NEON `libx264 -preset veryfast` (`ultrafast` intermediates), and runs frequent GC so phones never crash with LMK `SIGKILL` (exit 137) while rendering blazingly fast!

### Law 1 — 100% Schema-Exact & Crazy-Fast Google Flow MCP Execution (`GOOGLE_FLOW_DEEPX_PIPELINE.md`)
- **NEVER emit illegal schema keys**: `deepx_generate` enforces `additionalProperties: false`. NEVER pass `strict_reference_lock`, `auto_fallback_model`, `start_frame`, `mode`, or string `"4s"` to `deepx_generate` (always pass integer `duration: 4`, `wait_seconds: 45`, `download_concurrency: 12`).
- **NEVER generate assets serially one-by-one when parallel batching exists**:
  - **Pass 1B (`CHAR_01..N` + `LOC_01..N`)**: Generate ALL characters & locations **simultaneously in ONE `flow_generate_image { items: [...] }` call (~25s total)**, then rename each with `flow_rename_media { media_id, title }` and save real IDs to `plans/flow_references.json`.
  - **Standard Mode Images / Keyframes**: Call **`flow_generate_image { items: [...] }`** (parallel batch of up to 24 scenes in ONE call — 5x–10x faster than serial calls!), passing each scene's own exact `references: [style_id, char_id, loc_id, anchor_id]`.
  - **Standard Mode Videos**: Call **`flow_generate_video { items: [...] }`** (parallel batch of up to 24 clips in ONE call) passing per-item `"start_frame": "<keyframe_media_id_or_path>"` — **NEVER pass `references` alongside `start_frame`** (Flow API forbids combining them!).
  - **Agent Mode Images / Keyframes**: Sync `flow_agent_set_instructions` + `flow_agent_configure` ONCE -> dispatch **Wave 1 Pilot (3–4 shots)** -> verify -> dispatch **Wave 2 in fast `<=12` (Image-Only) or `<=20` (Keyframes) batches** with `hero_references`, `references`, `character_names`, `wait_seconds: 45` (**NEVER fragment into tiny 1–2 prompt calls!**).
  - **Agent Mode Videos**: Attach ALL locked scene keyframes (`001_scene_001_KF` .. `0NN_scene_0NN_KF`) in **ONE `deepx_generate { generation_mode: "agent", media_type: "video", video_model: "Omni Flash 1.2", duration: 4, resolution: "720p", max_per_part: 24, wait_seconds: 45 }` call** with per-prompt `"Use attached @00X_scene_00X_KF as the exact start frame..."` (generates 10+ consistent videos in ~90–120s!).
- **Orderly Active Models ONLY**:
  - Images: `Nano Banana 3` (default; Flow auto-cascades `Nano Banana 3 -> Nano Banana 2.1 -> Nano Banana Pro -> Nano Banana 2 Lite` on quota).
  - Videos: `Omni Flash 1.2` (primary, `3–15s`, `720p`) or `Veo 3.1 - Lite` (`4/6/8s`). **NEVER use retired `Veo 3.1 - Fast` or `Omni 1.1 Flash`!**

### Law 2 — 4-Lock Consistency-Proof Protocol (BOTH Image-Only AND Image+Video!)
1. **Lock 1 — Single-Frame Full-Bleed Hero Portraits (NO 4-Panel Turnaround Grids!)**:
   - Every `CHAR_XX` master reference MUST be a **single continuous 3/4 medium-close portrait** showing clear face, eyes, hair, age, and exact wardrobe. NEVER generate 4-panel split turnaround collages (they leak split-screen grid artifacts directly into generated scenes and videos!).
   - If the user supplies reference images, preserve them in `references/`, analyze them in `plans/reference_analysis.md`, upload via `flow_upload_media`, and rename to `STYLE_REF_01` (or `CHAR_01` / `LOC_01`). Their style & palette override generic niche defaults!
2. **Lock 2 — Wave-1 Pilot Anchor Gate (3–4 Representative Shots First)**:
   - Generate Beat 1 + primary recurring character/location beats first -> **visually inspect (`read_file`)** against `STYLE_REF_01` & `CHAR_01` -> promote the sharpest verified hero beat as **`ANCHOR_SCENE_01`** (`flow_rename_media { media_id, title: "ANCHOR_SCENE_01" }`).
3. **Lock 3 — Wave-2 Full Parallel Generation with `ANCHOR_SCENE_01` Reinjection**:
   - Every remaining beat attaches **`[STYLE_REF_01, CHAR_XX, LOC_XX, ANCHOR_SCENE_01]`** (in Standard `items[].references` or Agent `hero_references` + `references` + per-prompt `@handles`) AND repeats exact compact character clothing/face locks in the prompt text.
   - For **`image_plus_video`**, Keyframe-First applies in **BOTH Agent Mode AND Standard Mode** — never skip Pass 2 keyframes in Agent Mode!
4. **Lock 4 — Quantitative Consistency Proof Audit (`verify-media` + `contact-sheet`)**:
   - Run `python3 engine.py verify-media --project <dir>` BEFORE rendering. It checks all files (`.png/.jpg/.jpeg/.webp/.mp4/.mov`), builds a **native-aspect (`9:16` vertical OR `16:9` landscape — zero cropped faces!)** `plans/consistency_contact_sheet.jpg`, and writes `plans/consistency_report.json` with per-beat **Palette Coherence Score (`0–100%`)** + **Split-Grid Artifact Detection**.
   - Inspect `plans/consistency_contact_sheet.jpg` (`read_file`) AND regenerate ONLY any flagged outlier beat (`coherence < 62%`, wrong face/wardrobe, or split-grid leak) using the same source masters (max 2 retries per beat).

### Law 3 — Official Google AI Studio Speech Playground Format (`voice_director.py`)
- When the user chooses **Google AI Studio** voiceover, run `python3 engine.py aistudio-script --script <dir>/script.txt --tone <warm|deep> --language <lang> --output <dir>/plans/aistudio_script.txt`.
- **CRITICAL**: Style instructions ALWAYS go in the separate **`[Style instructions field]`** — NEVER inside the Script box! Inside the Script box, use **ONLY** official angle-bracket vocal cues (`<short pause>`, `<breath>`, `<sigh>`) and **NEVER `[square brackets]`** (Gemini TTS reads square-bracket text aloud or corrupts intonation).
- Always ingest the user's audio in read-only mode (`--input-audio /path/to/vo.wav` — never modify/move/delete original user files!) with automatic silence removal + multi-core `faster_whisper` DP alignment.

### Law 4 — Agency-Grade Video Editing, Restrained Overlays & Hardware-Accelerated Speed
- **Restrained Need-Based Overlays**: Place `editorial_frosted_callout`, `minimal_type_pin`, `speech_bubble`, `thought_bubble`, or Apple UI KPI cards ONLY when narration genuinely calls for them (3–5 beats per 60s max, spaced `>= 2–3 beats` apart). Never auto-blur hero opening/closing shots!
- **Readable 9:16 & 16:9 Typography + Non-Clashing Subtitles**:
  - `cinema_clean` / `apple_blur_focus` use warm cinema gold flash settling to crisp white (zero clashing neon pink), and top pins/callouts NEVER wipe out spoken bottom narration subtitles unless text overlaps `>= 50%`.
  - Speech/thought bubbles auto-detect open sky/space near the speaker on BOTH `16:9` AND `9:16`.
- **Visual Pre-Flight & Post-Render Proof**:
  - Hardware-accelerated **`h264_videotoolbox`** (macOS) / fast multi-worker `libx264` with `1.85x` sub-pixel V-Zoom renders 60s 1080p masters in ~15–30 seconds!
  - Always verify final `output/final_master.mp4` via `ffprobe` (duration, resolution, FPS), `ebur128` (`-14.0 LUFS ± 1.5 LU`, `TP <= -1.0 dBTP`), `blackdetect`, and a visual beat-grid inspection (`read_file`) before delivering to the user.

---

## Project Intake & Workflow Routing

Read [PROJECT_INTAKE.md](PROJECT_INTAKE.md) before asking questions. Reuse all supplied answers and save state in `project_state.json`. Never double-ask any resolved question.
- For **Image-Only** projects: pass `--generation-pipeline image_only --scene-gap 3.0 --video-ratio 0.0` (or user's chosen gap) and follow [Image Story Director](../image-story-director/SKILL.md) alongside this CLI.
- For **Image + Video** projects: pass `--generation-pipeline image_plus_video --video-ratio 0.75`.
- For **Photorealistic / Reference-Image** projects: pass `--style photoreal_cinematic` (or `photoreal_commercial`) + `--custom-style` / `--custom-palette` derived from `plans/reference_analysis.md`.

---

## Autopilot Backend Execution Sequence (v2.6.0)

```bash
# 0. Search real-time trends & inspect niches/styles
python3 engine.py trends --niche auto --geo IN
python3 engine.py trends --topic "<user topic>" --geo IN
python3 engine.py niches
python3 engine.py styles

# 1. Initialize project workspace & Flow checklist
python3 engine.py setup --project "<project_dir>" --aspect 9:16

# 1A. (If Google AI Studio VO) Generate Official Speech Playground script (separate Style + <angle> tags)
python3 engine.py aistudio-script --script "<project_dir>/script.txt" --tone warm --language hinglish \
  --output "<project_dir>/plans/aistudio_script.txt"

# 1B. Ingest user VO audio (read-only!) OR synthesize neural VO -> multi-core Whisper DP word sync
python3 engine.py voice --project "<project_dir>" --script "<project_dir>/script.txt" \
  --language hinglish --input-audio "/path/to/user_vo.wav" --align match

# 2. Build VO-synced Script Package + Character/Location Bible (Image-Only OR Image+Video)
#    Image-Only example:
python3 engine.py script --project "<project_dir>" --script "<project_dir>/script.txt" \
  --niche auto --style photoreal_cinematic --generation-pipeline image_only --scene-gap 3.0 \
  --language hinglish --aspect 9:16 --vo-words "<project_dir>/plans/vo_words.json"

#    Image+Video example:
python3 engine.py script --project "<project_dir>" --script "<project_dir>/script.txt" \
  --niche auto --style photoreal_cinematic --generation-pipeline image_plus_video --mode 4s \
  --video-ratio 0.75 --language hinglish --aspect 9:16 --vo-words "<project_dir>/plans/vo_words.json"

# 2B. Export storyboard template & author concrete VO-matched visual_storyboard.json (PROMPT_ENGINE_AGENT.md)
python3 engine.py storyboard-template --project "<project_dir>"
# -> Edit plans/visual_storyboard.json with real characters, locations, vo_visual_bridge, visual_action, motion_graphic

# 3. Compile Prompt Pack + 4-Section Director Blueprint + Style-Aware Sanitizer
python3 engine.py prompts --project "<project_dir>" --storyboard "<project_dir>/plans/visual_storyboard.json"

# 4. Build Schema-Exact 2-Wave Parallel DeepX Plan (agent OR standard)
python3 engine.py deepx-plan --project "<project_dir>" --generation-mode agent

# 5. Execute Pass 1A/1B -> Wave 1 Pilot (3-4 shots) -> inspect -> Wave 2 Parallel -> (Pass 3 Start-Frame Videos if Image+Video)
#    Verify local clips + quantitative Consistency Proof Contact Sheet:
python3 engine.py verify-media --project "<project_dir>"
# -> Visually inspect plans/consistency_contact_sheet.jpg + check plans/consistency_report.json!

# 6. Build Master Timeline (9:16/16:9 auto-scaled cutouts + warm gold optical captions + mixed xfade + -14 LUFS BGM/SFX)
python3 engine.py timeline --project "<project_dir>" --preset 1080p \
  --caption-style cinema_clean --cutout-anim slide_fade_up --transition-mode mixed
python3 engine.py preview --project "<project_dir>"

# 7. Run Style-Aware 18-Gate Strict QA Audit (G01–G18 — must pass 18/18!)
python3 engine.py qa --project "<project_dir>" --strict

# 8. Hardware-Accelerated Parallel 30fps FFmpeg Render (VideoToolbox on macOS / fast multi-worker x264)
python3 engine.py render --project "<project_dir>" --backend ffmpeg
```
