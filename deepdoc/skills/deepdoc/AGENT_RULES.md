# AGENT EXECUTION & SAFETY RULES (DEEPDOC v3.1.0 — ZERO AMATEUR SCRIPTS, ZERO MANUAL PASTING)

These rules govern every autonomous DeepDoc production across **Android Phones (Termux / AntiGem Mobile), Windows, macOS, and Linux** so zero dummy errors, zero broken renders, zero character drift, and zero manual-paste dead ends ever reach users.

---

## 1. Hard Prohibitions (NEVER DO THESE!)

1. **NEVER Write Disposable `build_reel.py` / `concat.txt` Slideshow Scripts**:
   - ALWAYS run the bundled DeepDoc backend **`<deepdoc_dir>/skills/deepdoc/engine.py`** (`python3` on macOS/Linux/Termux, `python` on Windows).
   - Never glue static images with raw `ffmpeg -f concat` without captions, mixed `xfade` transitions, sub-pixel `crop+lanczos` motion, Beat-Mapped Cinema SFX, `-14 LUFS` sidechain BGM, 18-Gate QA, and Lock-5 `verify-output`.
2. **NEVER Ask the User to Manually Paste Prompts, Click Enter, or Manually Download from Chrome**:
   - Follow the **3-Tier Automated Media Ladder** (`GOOGLE_FLOW_DEEPX_PIPELINE.md`): Tier 1 `extension_deepx-google-flow` -> Tier 2 `deepx-flow` Chrome Bridge (exact schemas!) -> Tier 3 **Reference-Locked `image-generator` (Nano Banana) automatic fallback**.
3. **NEVER Generate Unreferenced Scenes or Dump 6+ Scenes into One Blind `image-generator` Call**:
   - Whether on Flow OR Tier-3 fallback, ALWAYS lock Pass 1 (`STYLE_REF_01`, single-frame `CHAR_XX` portraits with verbatim `character_dna_fingerprint`, empty `LOC_XX`) -> Wave-1 Pilot (`ANCHOR_SCENE_01`) -> Wave-2 Reference-Locked Micro-Batches -> Lock-4 `verify-media` Contact Sheet!
4. **NEVER Guess Reference Colors Visually**:
   - When the user attaches reference images, ALWAYS copy them to `references/` and run `python3 engine.py palette-extract --images references/* --output plans/extracted_palette.json` (pure PIL).
5. **NEVER Skip `engine.py script-audit` or Deliver 5-Second Boring Slides**:
   - Short-Form Reels (`30s–90s`) use `2.0s–2.8s` beats (`11–36` crisp shots) with a scroll-stopping 0–3s hook (`script-audit score >= 74`, ZERO cliché openers!) and **Beat-Mapped Cinema SFX** (`--sfx-intensity cinema`).

---

## 2. Pre-Flight & Login Verification Rules

1. **Run `engine.py doctor` on Turn 1 (or `/plu:deepdoc install`)**: Confirms FFmpeg, `libass` HarfBuzz, H.264 encoders, 14 bundled flat static-bold fonts, 36 bundled studio audio tracks (28 SFX + 8 BGM), masked `saved_voice_keys` status, Pillow, and `edge_tts` in <1 second.
2. **Load Project State First & Never Re-Ask Saved API Keys (`PROJECT_INTAKE.md`)**: Read the brief, attachments, and `project_state.json`. Check `saved_voice_keys` (`engine.py keys status`) — NEVER ask again for an already-saved API key! When a user gives an API key once, save it immediately to their private local vault (`engine.py keys set --provider <p> --key "<k>"`, `~/.deepdoc/credentials.json`, `0600`) — NEVER store keys in `project_state.json`, plugin files, or git. Ask ONLY missing intake items once, including their **Background Music (BGM) preference** (auto bundled BGM, custom `--bgm-audio`, `--no-bgm`, or pure VO `--no-bgm --no-sfx`).
3. **Check Flow Login & Bridge State**:
   - Tier 1 (`extension_deepx-google-flow`): call `deepx_check_login` + `deepx_model_status` + `flow_create_project`.
   - Tier 2 (`deepx-flow` Chrome Bridge): call `deepx_status`; if `projectId == null`, call `deepx_open_new_project` and re-check; if `standby`, ask user once to Turn ON OR run Tier-3 Reference-Locked fallback automatically.
   - If Flow submit fails twice (`"generation did not start"` / `"did not submit"`), immediately route to Tier-3 Reference-Locked fallback with ZERO manual user effort!

---

## 3. Exact Schema, Batching & Recovery Rules

1. **Zero Schema Errors**:
   - Tier 1 `deepx_generate` enforces `additionalProperties: false` — NEVER pass `strict_reference_lock`, `auto_fallback_model`, `start_frame`, `mode`, or string `"4s"` duration (always integer `duration: 4`, `wait_seconds: 45`, `download_concurrency: 12`).
   - Tier 2 `deepx-flow` requires exact keys: `storyboard_text` on `deepx_flow_agent_dispatch`, `prompt_or_storyboard` on `deepx_flow_agent_batch_queue`, BOTH `url` + `filename` on `deepx_download_media`, `file_path` + `character_name` on `deepx_upload_character`, `asset_names` on `deepx_attach_references_batch`.
2. **Parallel Pass 1B + Signature-Grouped Wave-2 Micro-Batches**:
   - Pass 1B: Generate ALL single-frame `CHAR_01..N` hero portraits (NEVER 4-panel grids!) + empty `LOC_01..N` plates in ONE parallel `flow_generate_image { items }` call (~25s).
   - Wave 1 Pilot (3–4 shots) -> visually inspect (`read_file`) -> promote verified hero shot as `ANCHOR_SCENE_01`.
   - Wave 2: Agent Mode uses **Signature-Grouped `<= 5` Micro-Batches** (`engine.py deepx-plan --generation-mode agent`) sharing ONE exact `(STYLE_REF_01, CHAR_XX, LOC_XX, ANCHOR_SCENE_01)` signature; Standard Mode uses parallel `flow_generate_image { items }` (up to 24/call).
3. **Mandatory Zero-Padded Chronological Tagging**: `#001_scene_001` .. `#600_scene_600` (3-digit zero-padding prevents lexicographical scramble).
4. **Automatic Recovery**:
   - `429` / transient timeout -> backoff `30s -> 60s -> 120s` (max 2–3 retries).
   - Google `unusual activity` / `captcha` / `403` -> switch blocked items to Agent Mode (`deepx_flow_agent_toggle { active: true }`) preserving all references.
   - `generation did not start` / `did not submit` (2x) -> Tier-3 Reference-Locked `image-generator` automatic fallback!
   - Real-person name policy rejection -> swap to `safe_fallback_prompt` and retry once.

---

## 4. Cross-Platform Shield (Windows + Android Phone + macOS + Linux)

1. **Windows 100% Path & UTF-8 Safety**:
   - `core/render_pipeline.py` & `core/motion_graphics.py` convert `\` -> `/` before escaping `:` for FFmpeg `ass=` / `fontsdir=` / `drawtext` filters, write POSIX paths in `concat.txt`, and use `encoding="utf-8", errors="replace"` on all FFmpeg/ffprobe subprocesses.
   - `core/voice_director.py` automatically falls back to `python -m edge_tts` when `edge-tts.exe` is not on Windows PATH!
2. **Android Phone Anti-LMK OOM Shield (`core/platform_env.py`)**:
   - Auto-detects Termux / Android / proot / `<= 6.2GB` RAM (`DEEPDOC_MOBILE=1`), caps workers (`1`–`2`), `-threads 2`, `oversample=1.35`, `xfade_chunk_max=5`, Whisper `base -> tiny`, and auto-retries on OOM with `-threads 1` and `oversample=1.22`.
3. **Bundled Self-Contained Studio Assets**:
   - **14 FLAT Static-Bold Studio Fonts** (`skills/deepdoc/fonts/`) — zero Android `libass` directory errors, zero Devanagari tofu!
   - **28 Bundled Studio SFX + 8 Genre BGM Beds** (`skills/deepdoc/audio/`) — zero silent standalone renders!
4. **Hardware Encoder Cascade**: `h264_videotoolbox` (macOS) -> `h264_mediacodec` (Android) -> `h264_nvenc` (Windows/Linux NVIDIA) -> ARM64 NEON / x86_64 `libx264`.

---

## 5. Mandatory Lock-4 & Lock-5 Verification Before Delivery

- **Before Render (Lock 4)**: Run `python3 engine.py verify-media --project <dir>` and inspect `plans/consistency_contact_sheet.jpg` via `read_file`. Surgically fix any flagged beat (`coherence < 62%`, face/wardrobe drift, or split-grid leak).
- **Before Render (19-Gate QA)**: Run `python3 engine.py qa --project <dir> --strict` (must pass `19/19`, including Gate `G19` millisecond zero-gap sync!).
- **After Render (Lock 5)**: Run `python3 engine.py verify-output --project <dir> --frames 6` and inspect `output/qa_frames_strip.jpg` via `read_file` to verify crisp bold captions, A/V sync (`<= 0.40s`), `-14 LUFS`, and exact palette fidelity before showing the video to the user!
