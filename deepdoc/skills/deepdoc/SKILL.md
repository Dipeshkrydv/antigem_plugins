---
name: deepdoc
description: >-
  DeepDoc v3.0.0 (Phone-First Cinema Parity & 5-Lock Consistency-Proof Studio) — Multi-Niche
  Documentary, Moral Story & Brand Commercial Video Studio engineered so Android Phones
  (Termux / AntiGem Mobile / proot) AND Desktops achieve identical Sparrow/Train cinema-grade
  consistency, bold static-font subtitles, and smooth motion with zero custom scripts. Ships
  with 9 built-in styles (including `sunlit_2d_illustrated`), pure-PIL `palette-extract`,
  14 bundled FLAT static-bold studio fonts (`NotoSansDevanagari-Bold`, `Baloo2-Bold`,
  `Manrope-Bold`, `Montserrat-Bold` — zero Android libass errors, zero tofu, beat-locked
  lookahead gold captions + optional sky-zone CTA pill), bundled BGM/SFX (+ pure-VO
  `--no-bgm/--no-sfx`), `cinema_story` zero-clutter mode, custom `vo_beat_sync` choreography,
  Signature-Grouped `<= 5` Micro-Batches in Agent Mode & parallel `items[]` in Standard Mode,
  ultra-fast sub-pixel `yuv444p` crop+lanczos motion with Android Anti-LMK OOM Shield,
  18-Gate Strict QA (G01–G18), and Lock-5 post-render `verify-output` visual proof strip.
version: 3.0.0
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

# DeepDoc — Phone-First Cinema Parity & 5-Lock Production Playbook (v3.0.0)

Standalone autonomous documentary, moral story, and commercial video backend covering **9 niches** (`finance`, `biography`, `history`, `geopolitics`, `crime`, `tech_science`, `business`, `commercial`, `moral_story`), **9 built-in visual style presets** (`cinematic_2d`, `sunlit_2d_illustrated`, `painterly_2d`, `vox_collage`, `noir_dossier`, `minimal_editorial`, `pixel_8bit`, `photoreal_commercial`, `photoreal_cinematic`) plus custom reference-image styles (`engine.py palette-extract` + `--custom-style` / `--custom-palette` / `--custom-bg`), **BOTH pipelines** (`image_only` AND `image_plus_video`), **3 editorial modes** (`cinema_story`, `anidoc_cinema`, `editorial_25d`), **20 upright caption animations** (with beat-locked lookahead gold highlight + optional CTA pill), and **Commercial Ads (`COMMERCIAL_ADS.md`)**.

---

## UNBREAKABLE v3.0.0 PRODUCTION LAWS (NEVER VIOLATE)

### Law 0 — Android Phone (Termux / AntiGem Mobile) & Desktop 100% Cinema Parity
- **1-Second Environment Doctor (Step 0)**: On any fresh phone or machine, run `python3 engine.py doctor` to verify FFmpeg, `libass` HarfBuzz, H.264 encoders, 14 bundled static-bold flat fonts, mobile render profile, and 13 bundled studio audio tracks.
- **Zero Font Fallback, Thin Variable Fonts, or Hindi Tofu on Android**: DeepDoc bundles **14 authentic static Bold/SemiBold `.ttf` fonts FLAT inside `skills/deepdoc/fonts/`** (`NotoSansDevanagari-Bold`, `Baloo2-Bold/ExtraBold`, `Manrope-Bold/SemiBold`, `Montserrat-Bold/ExtraBold`, `Khand-Bold`, `Kalam-Bold`, `PlayfairDisplay-Bold`, `Lora-Bold`, `SpaceMono-Bold`). `libass` ALWAYS receives this FLAT `:fontsdir` (never nested subdirectories!) with `Bold=-1` static TTF priority so Android phones, Linux, Windows, and Macs render **100% pixel-identical Sparrow/Train bold captions** (`76px`, `margin_v=325px` Reels/Shorts safe zone, beat-locked zero cross-cut bleed, lookahead soft-visible gold active word, Hindi+English power words, optional `--cta` sky-zone pill).
- **Zero Silent Standalone Renders + Pure-VO Mode**: DeepDoc bundles 5 loopable studio BGM beds + 8 curated low-sound SFX inside `skills/deepdoc/audio/` (`resolve_audio_asset_file` auto-bridges `.wav -> .mp3` & mood fallbacks), AND supports clean pure-VO storytelling via `--no-bgm --no-sfx` without breaking FFmpeg filtergraphs or requiring bespoke Python render scripts!
- **Sub-Pixel Crop+Lanczos Motion + Android Anti-LMK OOM Shield**: Replaced slow/jittery `zoompan` with proven `yuv444p + bilinear + quintic smootherstep dynamic crop + lanczos` (~3x faster, ~60% less RAM, zero jitter!). Automatically detects Termux / Android / proot / `<= 6GB` RAM (`DEEPDOC_MOBILE=1` override), adapts workers (`1` on <=4.5GB / `2` on 6GB+), caps `oversample=1.35` & `xfade_chunk_max=5`, caps Whisper to `base -> tiny` (`2` threads), probes `h264_mediacodec` -> ARM64 NEON `libx264`, and **auto-retries on OOM** (`-threads 1`, `oversample=1.22`) so Android phones never crash with LMK `SIGKILL` (exit 137)!

### Law 1 — 100% Schema-Exact & Crazy-Fast Google Flow MCP Execution (`GOOGLE_FLOW_DEEPX_PIPELINE.md`)
- **NEVER emit illegal schema keys**: `deepx_generate` enforces `additionalProperties: false`. NEVER pass `strict_reference_lock`, `auto_fallback_model`, `start_frame`, `mode`, or string `"4s"` to `deepx_generate` (always pass integer `duration: 4`, `wait_seconds: 45`, `download_concurrency: 12`).
- **NEVER generate assets serially one-by-one when parallel batching exists**:
  - **Pass 1B (`CHAR_01..N` + `LOC_01..N`)**: Generate ALL characters & locations **simultaneously in ONE `flow_generate_image { items: [...] }` call (~25s total)**, then rename each with `flow_rename_media { media_id, title }` and save real IDs to `plans/flow_references.json`.
  - **Standard Mode Images / Keyframes**: Call **`flow_generate_image { items: [...] }`** (parallel batch of up to 24 scenes in ONE call — 5x–10x faster than serial calls!), passing each scene's own exact `references: [style_id, char_id, loc_id, anchor_id]`.
  - **Standard Mode Videos**: Call **`flow_generate_video { items: [...] }`** (parallel batch of up to 24 clips in ONE call) passing per-item `"start_frame": "<keyframe_media_id_or_path>"` — **NEVER pass `references` alongside `start_frame`** (Flow API forbids combining them!).
  - **Agent Mode Images / Keyframes**: Sync `flow_agent_set_instructions` + `flow_agent_configure` ONCE -> dispatch **Wave 1 Pilot (3–4 shots)** -> verify -> dispatch **Wave 2 in STRICT SIGNATURE-GROUPED MICRO-BATCHES (`<= 5` shots per exact `(STYLE_REF_01, CHAR_XX, LOC_XX, ANCHOR_SCENE_01)` signature: Batch A, Batch B, Batch C1/C2...)** with `hero_references`, `references`, `character_names`, `wait_seconds: 45` (**ZERO character bleed, ZERO location bleed, ZERO Agent fatigue!**).
  - **Agent Mode Videos**: Attach ALL locked scene keyframes (`001_scene_001_KF` .. `0NN_scene_0NN_KF`) in **ONE `deepx_generate { generation_mode: "agent", media_type: "video", video_model: "Omni Flash 1.2", duration: 4, resolution: "720p", max_per_part: 24, wait_seconds: 45 }` call** with per-prompt `"Use attached @00X_scene_00X_KF as the exact start frame..."` (generates 10+ consistent videos in ~90–120s!).
- **Orderly Active Models ONLY**:
  - Images: `Nano Banana 3` (default; Flow auto-cascades `Nano Banana 3 -> Nano Banana 2.1 -> Nano Banana Pro -> Nano Banana 2 Lite` on quota).
  - Videos: `Omni Flash 1.2` (primary, `3–15s`, `720p`) or `Veo 3.1 - Lite` (`4/6/8s`). **NEVER use retired `Veo 3.1 - Fast` or `Omni 1.1 Flash`!**

### Law 2 — The 5-Lock Consistency-Proof Protocol (BOTH Image-Only AND Image+Video!)
1. **Lock 1 — `palette-extract` + Single-Frame Hero Portraits + Palette-vs-Subject Separation**:
   - When the user shares reference images, preserve them in `references/`, run **`python3 engine.py palette-extract --images references/*.jpg --output plans/extracted_palette.json`** (pure Pillow, works identically on Android phones & Macs!) to extract exact measured hex swatches (`shadow_hex`, `midtone_hex`, `surface_hex`, `key_highlight_hex`, `single_accent_hex`), and pass `--custom-palette` + `--preserve-palette`!
   - **Palette-Only vs Topic-Matched `STYLE_REF_01`**: If the user's reference photos show a DIFFERENT setting than the new story (e.g., village references for a city metro story), keep them strictly as color/medium palette guides (`PALETTE_REF`) and generate a clean topic-matched `STYLE_REF_01` first so village scenery NEVER leaks into city shots!
   - Every `CHAR_XX` master reference MUST be a **single continuous 3/4 medium-close portrait** showing clear face, eyes, hair, age, and exact wardrobe. NEVER generate 4-panel split turnaround collages (they leak split-screen grid artifacts into scenes and videos!).
2. **Lock 2 — Wave-1 Pilot Anchor Gate (3–4 Representative Shots First)**:
   - Generate Beat 1 + primary recurring character/location beats first -> **visually inspect (`read_file`)** against `STYLE_REF_01` & `CHAR_01` -> promote the sharpest verified hero beat as **`ANCHOR_SCENE_01`** (`flow_rename_media { media_id, title: "ANCHOR_SCENE_01" }`).
3. **Lock 3 — Wave-2 Zero-Bleed Generation (`<= 5` Signature-Grouped Micro-Batches in Agent Mode / Parallel `items[]` in Standard Mode)**:
   - Every remaining beat attaches **`[STYLE_REF_01, CHAR_XX, LOC_XX, ANCHOR_SCENE_01]`** AND repeats exact compact character clothing/face locks in the prompt text.
   - In **Agent Mode**, `engine.py deepx-plan --generation-mode agent` AUTOMATICALLY groups Wave-2 scenes by exact `(STYLE_REF_01, CHAR_XX, LOC_XX, ANCHOR_SCENE_01)` signature into **`<= 5`-shot micro-batches (`Batch A`, `Batch B`, `Batch C1/C2`...)** — NEVER mix unrelated characters or locations in one Agent prompt!
   - For **`image_plus_video`**, Keyframe-First applies in **BOTH Agent Mode AND Standard Mode** — never skip Pass 2 keyframes in Agent Mode!
4. **Lock 4 — Quantitative Consistency Proof Audit (`verify-media` + `contact-sheet`)**:
   - Run `python3 engine.py verify-media --project <dir>` BEFORE rendering. It scans BOTH `media/clips/` & `media/scenes/` (and `media/masters/`), runs pure-PIL/numpy Palette Coherence scoring (`0–100%`) + Split-Grid Artifact Detection, and writes native-aspect `plans/consistency_contact_sheet.jpg` + `plans/consistency_report.json`.
   - Visually inspect `plans/consistency_contact_sheet.jpg` (`read_file`) AND surgically regenerate ONLY any flagged outlier beat (`coherence < 62%`, wrong face/wardrobe, or split-grid leak) using the same source masters (max 2 retries per beat).
5. **Lock 5 — Post-Render Broadcast & Visual Proof (`verify-output`)**:
   - Run **`python3 engine.py verify-output --project <dir>`** AFTER rendering. It runs `ffprobe` (exact W×H, fps, A/V sync delta), `ebur128` (`-14.0 LUFS` target), `blackdetect`, and creates a 6-frame native-aspect **`output/qa_frames_strip.jpg`**. Visually inspect `output/qa_frames_strip.jpg` (`read_file`) before delivering to the user to confirm crisp bold Devanagari/English captions, Shorts safe zones, exact sunlit/custom palette, and zero visual glitches!

### Law 3 — Official Google AI Studio Speech Playground Format (`voice_director.py`)
- When the user chooses **Google AI Studio** voiceover, run `python3 engine.py aistudio-script --script <dir>/script.txt --tone <warm|deep> --language <lang> --output <dir>/plans/aistudio_script.txt`.
- **CRITICAL**: Style instructions ALWAYS go in the separate **`[Style instructions field]`** — NEVER inside the Script box! Inside the Script box, use **ONLY** official angle-bracket vocal cues (`<short pause>`, `<breath>`, `<sigh>`) and **NEVER `[square brackets]`** (Gemini TTS reads square-bracket text aloud or corrupts intonation).
- Always ingest the user's audio in read-only mode (`--input-audio /path/to/vo.wav` — never modify/move/delete original user files!) with automatic silence removal + multi-core `faster_whisper` DP alignment.

### Law 4 — Agency-Grade Video Editing, `cinema_story` Mode & Palette-Faithful Speed
- **Cinema Story Mode (`--editorial-mode cinema_story`)**: Auto-selected for `moral_story`, `sunlit_2d_illustrated`, and custom-palette `image_only` projects! Keeps full-bleed artwork 100% clean (zero auto-spammed speech bubbles, cards, or heavy `.mov` overlays unless explicitly authored in `visual_storyboard.json`), preserves exact custom/sunlit palettes (`--preserve-palette` disables dark vignette corners and color shifts!), and natively reads custom `plans/vo_beat_sync.json` cut points + Sparrow/Train camera choreography (`push_in`, `push_in_low`, `push_in_safe`, `pull_out`, `pan_lr`, `pan_rl`, `tilt_up`, `tilt_down`).
- **Restrained Documentary Overlays (`editorial_25d` / `anidoc_cinema`)**: Place `editorial_frosted_callout`, `minimal_type_pin`, `speech_bubble`, `thought_bubble`, or Apple UI KPI cards ONLY when narration genuinely calls for them (capped `<= 28%` of beats, spaced `>= 2–3 beats` apart). Never auto-blur hero opening/closing shots!
- **Readable 9:16 & 16:9 Beat-Locked Subtitles**:
  - `cinema_clean` / `apple_blur_focus` strictly partition words by `beat_index` (zero bleed across scene cuts!), use lookahead soft-visible optical gold highlight (`76px`, `margin_v=325px` Reels/Shorts safe zone on 9:16) with static bold TTF (`NotoSansDevanagari-Bold` / `Manrope-Bold`), Hindi+English power words, and optional sky-zone CTA pill (`--cta "Subscribe @handle"`).
- **Sub-Pixel Crop+Lanczos Speed & Lock-5 Visual Proof**:
  - Hardware-accelerated **`h264_videotoolbox`** (macOS) / **`h264_mediacodec`** / ARM64 NEON `libx264` with sub-pixel `yuv444p` crop+lanczos renders 19-scene 1080p Shorts in ~15–20 seconds even under `DEEPDOC_MOBILE=1`!
  - ALWAYS run `python3 engine.py verify-output --project <dir>` and visually inspect `output/qa_frames_strip.jpg` (`read_file`) before delivering!

---

## Project Intake & Workflow Routing

Read [PROJECT_INTAKE.md](PROJECT_INTAKE.md) before asking questions. Reuse all supplied answers and save state in `project_state.json`. Never double-ask any resolved question.
- For **Image-Only** projects: pass `--generation-pipeline image_only --scene-gap 3.0 --video-ratio 0.0` (or user's chosen gap) and follow [Image Story Director](../image-story-director/SKILL.md) alongside this CLI.
- For **Image + Video** projects: pass `--generation-pipeline image_plus_video --video-ratio 0.75`.
- For **Photorealistic / Reference-Image** projects: pass `--style photoreal_cinematic` (or `photoreal_commercial`) + `--custom-style` / `--custom-palette` derived from `plans/reference_analysis.md`.

---

## Autopilot Backend Execution Sequence (v3.0.0)

```bash
# 0. Verify Android Phone / Desktop readiness + extract exact palette from user references
python3 engine.py doctor
python3 engine.py palette-extract --images "<project_dir>/references/"*.jpg \
  --palette-id PALETTE_USER_REFERENCE --output "<project_dir>/plans/extracted_palette.json"
python3 engine.py trends --niche auto --geo IN
python3 engine.py styles

# 1. Initialize project workspace & Flow checklist
python3 engine.py setup --project "<project_dir>" --aspect 9:16

# 1A. (If Google AI Studio VO) Generate Official Speech Playground script (separate Style + <angle> tags)
python3 engine.py aistudio-script --script "<project_dir>/script.txt" --tone warm --language hindi \
  --output "<project_dir>/plans/aistudio_script.txt"

# 1B. Ingest user VO audio (read-only!) OR synthesize neural VO -> mobile-safe Whisper DP word sync
python3 engine.py voice --project "<project_dir>" --script "<project_dir>/script.txt" \
  --language hindi --input-audio "/path/to/user_vo.wav" --align match

# 2. Build VO-synced Script Package + Character/Location Bible (Image-Only OR Image+Video)
#    Moral Story / Sunlit 2D / Custom-Palette Image-Only example (Sparrow/Train parity!):
python3 engine.py script --project "<project_dir>" --script "<project_dir>/script.txt" \
  --niche moral_story --style sunlit_2d_illustrated --editorial-mode cinema_story \
  --generation-pipeline image_only --scene-gap 2.5 --preserve-palette \
  --custom-palette "<custom_palette_cli from extracted_palette.json>" \
  --language hindi --aspect 9:16 --vo-words "<project_dir>/plans/vo_words.json"

#    Image+Video Documentary example:
python3 engine.py script --project "<project_dir>" --script "<project_dir>/script.txt" \
  --niche auto --style cinematic_2d --generation-pipeline image_plus_video --mode 4s \
  --video-ratio 0.75 --language hinglish --aspect 9:16 --vo-words "<project_dir>/plans/vo_words.json"

# 2B. Export storyboard template & author concrete VO-matched visual_storyboard.json (PROMPT_ENGINE_AGENT.md)
python3 engine.py storyboard-template --project "<project_dir>"

# 3. Compile Prompt Pack + 4-Section Director Blueprint + Style-Aware Sanitizer
python3 engine.py prompts --project "<project_dir>" --storyboard "<project_dir>/plans/visual_storyboard.json"

# 4. Build Schema-Exact 2-Wave DeepX Plan (Agent Mode uses Signature-Grouped <=5 Micro-Batches!)
python3 engine.py deepx-plan --project "<project_dir>" --generation-mode agent

# 5. Execute Pass 1A/1B -> Wave 1 Pilot (3-4 shots) -> inspect -> Wave 2 Signature Micro-Batches -> (Pass 3 Videos if Image+Video)
#    Lock 4: Verify local clips/scenes + quantitative Consistency Proof Contact Sheet:
python3 engine.py verify-media --project "<project_dir>"
# -> Visually inspect plans/consistency_contact_sheet.jpg + check plans/consistency_report.json!

# 6. Build Master Timeline (beat-locked bold static captions + optional CTA pill + optional --no-bgm/--no-sfx + sub-pixel crop+lanczos)
python3 engine.py timeline --project "<project_dir>" --preset 1080p \
  --caption-style cinema_clean --transition-mode mixed --cta "Subscribe @handle"
python3 engine.py preview --project "<project_dir>"

# 7. Run Style-Aware 18-Gate Strict QA Audit (G01–G18 — must pass 18/18!)
python3 engine.py qa --project "<project_dir>" --strict

# 8. Hardware-Accelerated / Mobile-Shield Parallel 30fps FFmpeg Render
python3 engine.py render --project "<project_dir>" --backend ffmpeg

# 9. Lock 5: Post-Render Broadcast QA + 6-Frame Visual Proof Strip (inspect output/qa_frames_strip.jpg via read_file!)
python3 engine.py verify-output --project "<project_dir>" --frames 6
```
