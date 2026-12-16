---
name: deepdoc
description: >-
  DeepDoc v3.1.0 (Universal Crazy Cinema, Unbreakable Character Consistency, Viral Hook
  Scripting & Beat-Mapped SFX Studio) — Standalone multi-genre video backend across 14 genres
  and 10 visual styles for Android Phone (Termux/proot), Windows, macOS, and Linux. Enforces
  mandatory `engine.py` execution (ZERO bespoke `build_reel.py` slideshows!), viral hook
  `script-audit` (0-100 score), immutable Character DNA Fingerprints + 5-Lock Consistency
  across `extension_deepx-google-flow`, exact `deepx-flow` Chrome Bridge schemas, AND
  Reference-Locked `image-generator` zero-manual fallback, 28 bundled studio SFX + 8 genre
  BGM beds with Beat-Mapped Cinema SFX (`--sfx-intensity cinema`), 14 bundled FLAT static-bold
  fonts, Windows/Android-safe sub-pixel `yuv444p`/`yuv420p` crop+lanczos rendering, millisecond
  VO-to-asset zero-gap sync (Cartesia `/tts/sse` word_timestamps, `edge-tts` VTT word DP, cross-script
  Whisper Banded DP, acoustic pause-energy DP, `--max-pause-sec 0.32`), private save-once local API
  key vault (`~/.deepdoc/credentials.json` — never re-ask, zero repo leaks), explicit audience BGM
  choice (`--bgm-audio` custom BGM / bundled BGM / `--no-bgm`), 19-Gate Strict QA (`G01–G19`),
  Lock-5 `verify-output`, and 8-check `self-test`.
version: 3.1.3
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
  - deepx_status
  - deepx_open_new_project
  - deepx_upload_character
  - deepx_generate_character
  - deepx_attach_references_batch
  - deepx_generate_image
  - deepx_generate_video
  - deepx_flow_agent_dispatch
  - deepx_flow_agent_batch_queue
  - deepx_check_status
---

# DeepDoc — Universal Crazy Cinema, Character Consistency, Viral Scripting & SFX Playbook (v3.1.0)

Standalone autonomous studio for **ANY story, documentary, reel, anime/mythology saga, thriller, or brand commercial** across **14 universal genres** (`drama_emotional`, `moral_story`, `thriller_horror`, `mythology_epic`, `sci_fi_fantasy`, `psychology_mind`, `crime`, `finance`, `biography`, `history`, `geopolitics`, `tech_science`, `business`, `commercial`), **10 visual styles** (`sunlit_2d_illustrated`, `anime_cinema`, `cinematic_2d`, `painterly_2d`, `vox_collage`, `noir_dossier`, `minimal_editorial`, `pixel_8bit`, `photoreal_cinematic`, `photoreal_commercial`) + deterministic `palette-extract` custom reference styles, **BOTH pipelines** (`image_only` AND `image_plus_video`), **Beat-Mapped Cinema SFX (28 bundled SFX + 8 BGM beds)**, **14 bundled FLAT static-bold studio fonts**, and **18-Gate Strict QA + Lock-5 Visual Proof**.

---

## UNBREAKABLE v3.1.0 PRODUCTION LAWS (NEVER VIOLATE!)

### Law -1 — NEVER Write Amateur `build_reel.py` / `concat.txt` Slideshow Scripts! (MANDATORY `engine.py`)
- **HARD BAN**: NEVER bypass `skills/deepdoc/engine.py` by writing a custom `build_reel.py`, `make_video.py`, or raw FFmpeg image-concat script! Bespoke scripts drop captions, mixed `xfade` transitions, beat-mapped SFX, `-14 LUFS` sidechain BGM mastering, Character DNA locking, 18-Gate QA, and Lock-5 `verify-output`.
- **Locate `engine.py` First**: `engine.py` ALWAYS lives at `<deepdoc_plugin_dir>/skills/deepdoc/engine.py` (use `python3` on macOS/Linux/Termux, `python` on Windows).
- **On `/plu:deepdoc install` or Turn 1**: Immediately run `python3 <deepdoc_dir>/skills/deepdoc/engine.py doctor` (`python` on Windows) so the user gets verified readiness of FFmpeg, `libass`, H.264 encoders, 14 bundled flat fonts, 36 bundled studio audio tracks, and `edge_tts`/Pillow!

### Law 0 — 100% Parity Across Windows, Android Phone (Termux / AntiGem Mobile), macOS & Linux
- **Zero Windows Path/Encoding Bugs**: `engine.py` normalizes backslashes to forward slashes before escaping `:` for FFmpeg `ass=`/`fontsdir=`/`drawtext`, writes POSIX paths in `concat.txt`, uses UTF-8 subprocess pipes, and automatically runs `python -m edge_tts` whenever `edge-tts.exe` is not on PATH!
- **Zero Font Fallback or Hindi Tofu**: DeepDoc bundles **14 authentic static Bold/SemiBold `.ttf` fonts FLAT inside `skills/deepdoc/fonts/`** (`NotoSansDevanagari-Bold`, `Baloo2-Bold/ExtraBold`, `Manrope-Bold/SemiBold`, `Montserrat-Bold/ExtraBold`, `Khand-Bold`, `Kalam-Bold`, `PlayfairDisplay-Bold`, `Lora-Bold`, `SpaceMono-Bold`). Captions render pixel-identical (`76px`, `margin_v=325px` Reels/Shorts safe zone, beat-locked zero cross-cut bleed, lookahead soft-visible gold active word, Hindi+English power words, optional `--cta` pill).
- **Phone-First Millisecond VO-to-Asset Zero-Gap Sync (`G19`)**: Guarantees zero asset drift & zero silent dead-air gaps on 4–6 GB Android phones AND desktops: (1) Cartesia uses `POST /tts/sse` (`add_timestamps: true`) for native millisecond word timestamps and free `edge-tts` uses WebVTT word-level DP (zero Whisper RAM needed!), (2) custom/Gemini audio uses Urdu+Devanagari+Latin cross-script Whisper Banded DP (`base -> tiny` on Android, `base -> small -> tiny` on Desktop) with strict 4-quarter sync gates + Monotonic Acoustic Pause-Energy Clause DP fallback when Whisper is absent, (3) `--max-pause-sec 0.32` tightens internal dead-air silences down to crisp ~0.16s breaths and remaps timestamps cleanly, (4) `visual_storyboard.json` locks beats 1:1 to spoken narration (`lead_in <= 33ms`), (5) `execute_render()` strips un-applied xfade pads on mobile `xfade_chunk_max` splits and locks audio post-`loudnorm` via `atrim` to the probed master video duration (`av_delta ~ 0.006s`), verified by **19-Gate Strict QA (`G01–G19`)**!
- **Sub-Pixel Crop+Lanczos Motion + Pillow 2K Pre-Scale + Android Anti-LMK OOM Shield**: Replaces slow/jittery `zoompan` (~3x faster, ~60% less RAM, zero jitter!). Pre-scales large 2K/4K stills ONCE via Pillow + passes `-framerate` before `-loop 1` + live-probes HW encoders (`h264_videotoolbox` / `h264_nvenc` / `h264_mediacodec` at 256x256 so broken Android proot MediaCodec falls back cleanly to ARM64 NEON `libx264`). Auto-detects Termux/Android/proot/`<= 6GB` RAM (`DEEPDOC_MOBILE=1`), runs RAM-safe `yuv420p` + `fast_bilinear`/`bicubic` on phones (vs `yuv444p` + `lanczos` on Desktop), adapts workers (`1`–`2`), caps `oversample` (`1.22`–`1.35`), `xfade_chunk_max` (`4`–`5`), and auto-retries on OOM!

### Law 1 — Viral Hook, Crazy Story & Retention Scripting (`STORY_ENGINE.md` + `engine.py script-audit`)
- **NEVER write boring 6-sentence cliché scripts with 5-second static slides!** Read [STORY_ENGINE.md](STORY_ENGINE.md) before drafting ANY script.
- **0–3s Scroll-Stopper Hook Law**: Open directly inside crisis, contradiction, countdown, shock, or an unforgettable visual conflict — **ZERO `"Hello friends"`, `"Once upon a time"`, or `"Ek baar ki baat hai"` filler!**
- **Dynamic Beat Rhythm**:
  - `30s` Reel/Short: **10–14 visual beats** (`~2.2s–2.6s` per beat, ~80–100 spoken Hindi words / 70–85 English words) — NEVER 5-second static images!
  - `45–60s` Reel/Short: **18–26 visual beats** (`~2.2s–2.8s` per beat, ~140–195 Hindi words / 120–160 English words), with an **Open-Loop Re-Hook every 8–12 seconds**!
  - `2–30 min` Deep-Dive: 7-Act Psychological Architecture with mini-hook chapter resets every 2.5–3.5 minutes.
- **Mandatory Automated Script Audit Gate**: ALWAYS run `python3 engine.py script-audit --script <dir>/script.txt --language <lang> --target-sec <sec>` BEFORE generating voiceover or art. If `score < 74` or `passed == false`, rewrite and tighten until `score >= 82` (`A+ VIRAL CINEMA` / `B+ SOLID`)!

### Law 2 — 3-Tier Zero-Manual-Effort Media Engine (`GOOGLE_FLOW_DEEPX_PIPELINE.md`)
- **NEVER ask the user to manually paste prompts into Chrome, click Enter, or manually download images!**
- Follow the exact **3-Tier Execution & Recovery Ladder**:
  1. **Tier 1 (Primary)**: `extension_deepx-google-flow` MCP (`deepx_check_login`, `flow_create_project`, `flow_upload_media`, `flow_rename_media { media_id, title }`, `flow_generate_image { items }`, `flow_generate_video { items }`, `deepx_generate` with integer `duration`, `wait_seconds: 45`, `download_concurrency: 12`). **NEVER pass illegal keys (`strict_reference_lock`, `auto_fallback_model`, `start_frame`, `mode`) to `deepx_generate`!**
  2. **Tier 2 (`deepx-flow` Chrome Extension Bridge)**: When `extension_deepx-google-flow` is not mounted and `deepx-flow` is connected (`ws://127.0.0.1:8792`), use **EXACT verified schemas**:
     - `deepx_status {}` (verify `ready: true` AND `projectId != null`; if `projectId: null`, call `deepx_open_new_project {}` and re-verify).
     - Pass 1 Masters: `deepx_upload_character { file_path, character_name, auto_attach: true }` / `deepx_generate_character { character_name, prompt, model: "🍌 Nano Banana 3" }`.
     - Scene Generation: `deepx_attach_references_batch { asset_names: [...] }` -> `deepx_generate_image { prompt, aspect_ratio, count: 1, reference_assets: [...] }` OR Agent Mode via **`deepx_flow_agent_dispatch { storyboard_text: "...", media_type: "image", aspect_ratio: "9:16", character_names: [...], autopilot: true, auto_download: true }`** (`storyboard_text` is REQUIRED!) or `deepx_flow_agent_batch_queue { prompt_or_storyboard: "...", max_per_batch: 5 }`.
     - Downloads: **`deepx_download_media { url: "...", filename: "001_scene_001.png" }`** (BOTH `url` and `filename` are REQUIRED!).
  3. **Tier 3 (Automatic Zero-Manual Fallback)**: If Google Flow UI fails twice with `"generation did not start"` or `"did not submit (still in prompt box)"`, DO NOT stall or ask the user to paste manually — IMMEDIATELY switch to **`image-generator` (Nano Banana subagent) / `meigen` / `gemini-api`** while STRICTLY enforcing the **EXACT SAME 5-Lock Character Consistency Protocol** below!

### Law 3 — Unbreakable 5-Lock Character Consistency Protocol (ALL Backends — Flow AND Fallback!)
1. **Lock 1 — `palette-extract` + Single-Frame Master Portraits + Immutable `character_dna_fingerprint`**:
   - When the user shares reference images, NEVER hallucinate hex colors! Save them in `references/` and run **`python3 engine.py palette-extract --images references/* --output plans/extracted_palette.json`** (pure Pillow). Keep `PALETTE_REF` separate from topic-matched `STYLE_REF_01` when reference scenery differs from the story's world!
   - Define EVERY character (`CHAR_01..N`) with an immutable **`character_dna_fingerprint`** (exact age, ethnicity, face shape, eyes, hair/facial hair, exact outfit + color hex + distinguishing accessory) AND generate **ONE single continuous 3/4 medium-close portrait** per character (NEVER 4-panel split turnaround collages!) + empty `LOC_01..N` plates BEFORE any scene!
   - Save every master locally (`media/masters/STYLE_REF_01.jpg`, `media/characters/CHAR_01.jpg`, `media/environments/LOC_01.jpg`) AND inspect every master (`read_file`).
2. **Lock 2 — Wave-1 Pilot Anchor Gate (3–4 Representative Shots First)**:
   - Generate Beat 1 + primary character/location beats attaching `[STYLE_REF_01, visible CHAR_XX, visible LOC_XX]` -> visually inspect (`read_file`) -> promote the cleanest verified hero beat as **`ANCHOR_SCENE_01`** (renamed in Flow AND saved as `media/masters/ANCHOR_SCENE_01.jpg`)!
3. **Lock 3 — Wave-2 Zero-Bleed Generation (Fast `<= 20` Single-Session Flow Agent, Parallel Standard, OR Reference-Locked `image-generator`!)**:
   - **Flow Agent Mode**: Default **Fast Single-Session `<= 20` Wave-2 Batch** (`engine.py deepx-plan --generation-mode agent --agent-batch-size 20`) inside the SAME Flow Agent chat session passing `"character_names": []` and `"auto_download": false` (prevents 180s `account_circle` modal hang!) + 1-shot `=s0` 2K URL harvest. Use `--strict-micro-batch` (`<= 5` signature-grouped batches) when strict per-signature isolation is desired.
   - **Flow Standard Mode**: Parallel `flow_generate_image { items: [...] }` with exact per-item `references`.
   - **Tier-3 `image-generator` Fallback**: **STRICTLY FORBIDDEN** to dump 6+ scenes into ONE blind text-only subagent call! Pass exact saved local master image paths (`STYLE_REF_01.jpg`, `CHAR_XX.jpg`, `LOC_XX.jpg`, `ANCHOR_SCENE_01.jpg`) as visual reference attachments into small `<= 3–4` scene batches alongside the verbatim `character_dna_fingerprint` in EVERY scene prompt!
   - **Image + Video**: Keyframe-First applies in BOTH Agent & Standard Modes (`Omni Flash 1.2` / `Veo 3.1 - Lite`; NEVER retired `Veo 3.1 - Fast` or `Omni 1.1 Flash`).
4. **Lock 4 & Lock 5 — 1-Shot Post-Generation Autopilot (`engine.py finalize`)**:
   - Run **`python3 engine.py finalize --project "<project_dir>" --downloads-dir "<dl_dir>" --preset 1080p --caption-style cinema_clean --transition-mode mixed --sfx-intensity cinema`** (executes `stage -> prompts -> verify-media -> timeline -> preview -> qa --strict -> render -> verify-output` in ~25s on Desktop / ~90s on Android!).
   - Inspect BOTH `plans/consistency_contact_sheet.jpg` (motivated night/rain flashbacks use `54%` threshold instead of false-flagging at `62%`!) AND `output/qa_frames_strip.jpg` (`read_file`) to confirm crisp bold captions, safe zones, palette fidelity, `-14 LUFS`, and A/V sync before delivering!

- **Private Save-Once Local API Key Vault (`engine.py keys`) — NEVER Re-Ask & NEVER Leak!**:
  - ALWAYS check `saved_voice_keys` in `engine.py doctor` (or run `python3 engine.py keys status`) BEFORE asking any user for a Cartesia/ElevenLabs/Gemini/OpenAI API key.
  - When a user provides an API key once, IMMEDIATELY save it privately on THEIR device via `python3 engine.py keys set --provider <provider> --key "<key>"` (stored ONLY in `~/.deepdoc/credentials.json` with `0600` owner-only permissions — NEVER stored in `project_state.json`, plugin files, scripts, or git, and NEVER printed unmasked!). Future runs auto-load it silently so the audience is NEVER asked repeatedly.
- **Explicit Audience Background Music Choice (`--bgm-audio` / Bundled BGM / `--no-bgm`)**:
  - Always ask the user ONCE during intake (`PROJECT_INTAKE.md Q6`) whether they want **(1) Auto Genre-Matched Bundled BGM + Cinema SFX**, **(2) Their Own Custom Background Music file (`--bgm-audio <path>`)**, **(3) SFX Only (`--no-bgm`)**, or **(4) Pure Voiceover (`--no-bgm --no-sfx`)** — never silently force BGM against their preference!
- **Beat-Mapped Cinematic SFX Sound Design & Agency Editing (NO Boring Silent Slideshows!)**:
- **Beat-Mapped Cinema SFX (Default `--sfx-intensity cinema`)**:
  - DeepDoc bundles **28 studio SFX + 8 genre BGM beds** inside `skills/deepdoc/audio/` (100% standalone!).
  - Automatically syncs **10 narrative SFX categories** directly to English/Hindi/Hinglish narration, emotion, foley, and `xfade` visual transitions: `intro_pulse` (hook sub-bass), `dramatic_hit` (shatter/crash/shock/anger/twist), `tension_riser` (secret/midnight/diary/countdown), `emotional_swell` (tears/hug/moral/forgiveness), `clock_tick` (seconds/watch/deadline), `story_foley` (phone ping/typing/camera flash/chime), `transition_whoosh` (whip/fast whoosh bridged `-0.10s` across scene cuts!), `cutout_highlight_soft`, `scene_change_soft`, and `zoom_air_soft`!
  - Adaptive spacing delivers **8–15 punchy, clear cinematic SFX hits on 30–60s Reels** and balanced non-fatiguing hits on long-form documentaries, mixed under `-14.0 LUFS` voiceover with smooth sidechain BGM ducking. (Pass `--no-bgm --no-sfx` ONLY when the user explicitly requests raw pure-VO.)
- **Story-Matched Visual Editing**:
  - `cinema_story` (auto for `moral_story`, `drama_emotional`, `mythology_epic`, `thriller_horror`, `sci_fi_fantasy`, `sunlit_2d_illustrated`, `anime_cinema`, and custom palettes): clean full-bleed artwork, zero card clutter, palette-faithful motion (`--preserve-palette`), dynamic mixed `xfade` cuts, and bold beat-locked gold captions (`cinema_clean` / `apple_blur_focus`).
  - `editorial_25d` / `anidoc_cinema` (documentaries, psychology, finance, tech, business, crime): restrained Apple UI / visionOS glass motion graphics (`<= 28%` of beats) + optical blur typography.

### Law 5 — Official Google AI Studio Speech Playground Format (`voice_director.py`)
- Run `python3 engine.py aistudio-script --script <dir>/script.txt --tone <warm|deep> --language <lang> --output <dir>/plans/aistudio_script.txt`.
- Style instructions ALWAYS go in the separate **`[Style instructions field]`**; Script box uses ONLY `<short pause>`, `<breath>`, `<sigh>` — NEVER `[square brackets]`.
- Always ingest user audio read-only (`--input-audio /path/to/vo.wav` — never modify/move/delete original files!) OR synthesize via Cartesia / ElevenLabs / Gemini / OpenAI / `edge-tts` (`python -m edge_tts` auto-supported on Windows!).

---

## Complete Autopilot Backend Execution Sequence (v3.1.0)

```bash
# 0. Verify Phone/Windows/Desktop readiness + extract exact palette from user references (NEVER guess hexes!)
python3 engine.py doctor
python3 engine.py palette-extract --images "<project_dir>/references/"* \
  --palette-id PALETTE_USER_REFERENCE --output "<project_dir>/plans/extracted_palette.json"
python3 engine.py trends --niche auto --geo IN

# 1. Initialize workspace & Audit Script Viral Hook / Pacing / SFX Readiness (MUST score >= 74!)
python3 engine.py setup --project "<project_dir>" --aspect 9:16
python3 engine.py script-audit --script "<project_dir>/script.txt" --language hindi --target-sec 45

# 1B. Voiceover (ingest user audio read-only OR synthesize Cartesia / Gemini / ElevenLabs / OpenAI / Edge-TTS)
python3 engine.py voice --project "<project_dir>" --script "<project_dir>/script.txt" \
  --language hindi --provider auto --align match

# 2. Build 14-Genre VO-Synced Script Package + Character DNA Bible (2.0s–3.0s dynamic beats!)
python3 engine.py script --project "<project_dir>" --script "<project_dir>/script.txt" \
  --niche auto --style sunlit_2d_illustrated --editorial-mode auto \
  --generation-pipeline image_only --scene-gap 2.5 --preserve-palette \
  --custom-palette "<custom_palette_cli from extracted_palette.json>" \
  --language hindi --aspect 9:16 --vo-words "<project_dir>/plans/vo_words.json"

# 2B. Export storyboard template & author concrete VO-matched visual_storyboard.json (with optional per-beat sfx_cue!)
python3 engine.py storyboard-template --project "<project_dir>"

# 3. Compile Prompt Pack + 4-Section Director Blueprint + Character DNA Lock
python3 engine.py prompts --project "<project_dir>" --storyboard "<project_dir>/plans/visual_storyboard.json"

# 4. Build Schema-Exact 2-Wave DeepX Plan (Fast <=20 Single-Session Wave-2 default; --strict-micro-batch opt-in!)
python3 engine.py deepx-plan --project "<project_dir>" --generation-mode agent --agent-batch-size 20

# 5. Execute Lock 1 (Masters) -> Lock 2 (Wave-1 Pilot + ANCHOR_SCENE_01) -> Lock 3 (Wave-2 Batch with character_names=[], auto_download=false + 1-shot =s0 2K harvest)

# 6. ONE-COMMAND FINALIZE (Stages Downloads -> Re-compiles Prompts -> Lock-4 verify-media -> Timeline -> Preview -> 18-Gate Strict QA -> Parallel Render -> Lock-5 verify-output!)
python3 engine.py finalize --project "<project_dir>" --downloads-dir "<downloads_dir>" \
  --preset 1080p --caption-style cinema_clean --transition-mode mixed --sfx-intensity cinema --preserve-palette
# -> Visually inspect plans/consistency_contact_sheet.jpg AND output/qa_frames_strip.jpg via read_file!
```

## Compulsory Anti-Robot Humanized Voice, Silence Remover & Studio Mastering Law
- **NEVER ship flat, monotone, or robotic voiceovers!** Every narration runs automatically through **Cartesia Sonic 3.6** (`2026-08-14` native `generation_config`, 58 emotions, 28 Emotive/Hindi voices including `kyle`, `leo`, `maya`, `tessa`, `monica`, `gavin`, `anuj`, `dev`, `siya`), ElevenLabs, Gemini Expressive TTS, or Edge Neural TTS with **compulsory leading/trailing dead-air trimming + internal pause tightening (`--max-pause-sec`) + `human-warm` anti-robot `-14 LUFS` studio mastering** (zero numpy, pure FFmpeg, 0ms timing shift).
