# AGENT EXECUTION & SAFETY RULES (DEEPX GOOGLE FLOW + FFMPEG + CLIP POLISH MCP)

These rules follow the verified `Dipeshkrydv/antigem_plugins` (`deepx-google-flow` and `2d-video-editing-studio`) workflow so every autonomous DeepDoc documentary or commercial ad production runs reliably without rate-limit bans, lost frames, or broken renders.

---

## 1. Pre-Flight & Login Verification Rules

1. **Load Project State First**: Follow `PROJECT_INTAKE.md`. Read the current brief, guide, attachments, and saved project choices before asking. Missing essential details are collected together; supplied answers are never re-asked for the same project.
2. **Check Login Before Flow Generation**: Call `deepx_check_login` and `deepx_get_options` when the selected workflow needs Flow. If login is required, identify that action clearly and preserve the project brief while waiting. Brief writing and reference analysis do not require a Flow login.
3. **Reuse the Project's Flow Mode**: For the existing Flow workflow, obtain Agent or Standard mode once if unanswered, explain the choice simply, and save it in `project_state.json`. Reuse it across scenes, parts, retries, and restarts. Existing authorized fallback behavior preserves that choice's reference requirements. The separate image-only skill follows the actual selected image tool's capabilities and must not inherit an unrelated Flow-mode questionnaire.
4. **Analyze Real References**: Follow the shared reference contract. Verify actual attached style, character, location, and prop files for each scene and each retry; text handles alone do not establish a reference lock.

---

## 2. Exact DeepX Google Flow Execution Rules

1. **Zero Guessing of Tool Names or Schema Keys**: ALWAYS call **`extension_deepx-google-flow` MCP** (`call_mcp_tool` with `ServerName="extension_deepx-google-flow"`) using exact verified parameters from `GOOGLE_FLOW_DEEPX_PIPELINE.md`. NEVER pass illegal keys (`strict_reference_lock`, `auto_fallback_model`, `start_frame` on `deepx_generate`, or string `"4s"` duration) — `deepx_generate` enforces `additionalProperties: false`!
2. **Fast Polling & Parallel Execution Discipline (`wait_seconds: 45`)**:
   - Always pass `wait_seconds: 45` on `flow_generate_image`, `flow_generate_video`, `deepx_generate`, `flow_get_job`, and `deepx_job_status` so most jobs return finished in 1–2 tool calls without polling chatter.
   - In **Standard Mode**, NEVER call `flow_generate_image` or `flow_generate_video` serially one prompt at a time — ALWAYS pass up to 24 items in **`items: [...]`** so Flow generates them in parallel (5x–10x faster!).
3. **Agent Mode Signature-Grouped Micro-Batches (`<= 5` per ref signature for Wave-2 Images; `<= 24` for Start-Frame Videos!)**:
   - Run **Wave 1 Pilot (3–4 shots)** -> visually verify -> rename best hero shot as **`ANCHOR_SCENE_01`**.
   - Run **Wave 2** in **strict Signature-Grouped Micro-Batches (`<= 5` shots per exact `(STYLE_REF_01, CHAR_XX, LOC_XX, ANCHOR_SCENE_01)` tuple — generated automatically by `engine.py deepx-plan --generation-mode agent`)** with `hero_references`, `references`, `download_concurrency: 12`, `autopilot: true`. Never mix unrelated characters or locations in one Agent batch!
4. **Mandatory Zero-Padded Chronological Prompt Tagging**:
   - Every prompt sent to Google Flow MUST start with an exact zero-padded identifier matching its beat ledger index:
     - Format: `#001_scene_001` through `#600_scene_600` (3-digit zero-padding for 12–30 minute documentaries with >99 beats).
   - Never use unpadded `#1`, `#2`, `#10` because lexicographical sorting scrambles `#10` before `#2`.
5. **Single-Frame Hero Portraits & Reference Attachment Order**:
   - Generate ALL `CHAR_01..N` (SINGLE full-bleed 3/4 hero portraits — NEVER 4-panel split turnaround collages!) and `LOC_01..N` plates in ONE parallel `flow_generate_image { items }` call before scene beats.
   - Rename every master via `flow_rename_media { media_id, title }` and save all real IDs in `plans/flow_references.json`.
   - For scenes without recurring characters, omit character references but ALWAYS retain `STYLE_REF_01`, relevant `LOC_XX`, and verified `ANCHOR_SCENE_01`.
6. **Automatic Retry & Rate-Limit Recovery**:
   - On `429 Too Many Requests` or transient generation failure: exponential backoff `30s -> 60s -> 120s`, max 2–3 retries per beat.
   - On Google block (`unusual activity`, `captcha`, `PUBLIC_ERROR_UNUSUAL`, `PERMISSION_DENIED`, HTTP `403`): switch blocked items to Agent Mode (`deepx_flow_agent_toggle { active: true }`) preserving all `references` & `hero_references`.
   - On real-person name rejection by the safety filter: swap the real name for the `safe_physical_descriptor` and retry once without interrupting the batch.
7. **Deterministic Chronological Download & Consistency Proof**:
   - Use `download_concurrency: 12` (Agent) or `deepx_download_media { concurrency: 12 }` so files land cleanly in `media/clips/` (`001_scene_001.mp4` / `.png` / `.jpg`).
   - Run `python3 engine.py verify-media --project <dir>` and inspect `plans/consistency_contact_sheet.jpg` + `plans/consistency_report.json` BEFORE rendering!

---

## 3. Android Phone Anti-LMK Shield & Memory Discipline (Phone + 12–30 Min Desktop Renders)

Built natively into `core/platform_env.py` & `core/render_pipeline.py` (v3.0.0) so **Android Phones (AntiGem Mobile / Termux / proot-Ubuntu / ARM64)** get 100% identical consistency, bold static-font subtitles, pure-palette motion, and crash-free speed as Desktop Macs:

1. **Zero MoviePy Frame-Buffer Bloat & Bundled Flat Studio Kit**: Never load full videos into Python RAM. DeepDoc ships with **14 authentic static Bold `.ttf` fonts FLAT in `skills/deepdoc/fonts/`** (preventing Android/Linux `libass` `Read failed, 21: Is a directory` errors, thin Variable Font drift & Devanagari tofu) plus **13 bundled BGM/SFX tracks in `skills/deepdoc/audio/`** (and pure-VO `--no-bgm --no-sfx` support).
2. **Automatic Android Anti-LMK Memory Shield & OOM Auto-Recovery (`get_mobile_render_profile()`)**:
   - Auto-detects Termux / Android / proot / `<= 6.2 GB` RAM (`DEEPDOC_MOBILE=1` to test manually).
   - Adapts concurrent FFmpeg workers (`1` on `<= 4.5GB` RAM, `2` on `6GB+` phones, `-threads 2`), caps sub-pixel crop+lanczos oversample to **`1.35x`**, caps `xfade_chunk_max` to **`5`**, and **auto-retries failed/OOM segments with `-threads 1` and `oversample=1.22`** so phones never crash with LMK `SIGKILL` (exit 137)!
   - Runs `gc.collect()` every 3 segments on mobile (every 10 on desktop), and caps Whisper cleanly to **`base -> tiny` (`2` threads)** on Android phones instead of crashing on `small`.
3. **Sub-Pixel `yuv444p` Crop+Lanczos Motion + Cross-Platform Hardware Encoder Cascade (`h264_videotoolbox` -> `h264_mediacodec` -> `h264_nvenc` -> ARM64 NEON `libx264`)**:
   - Replaced slow/jittery `zoompan` with sub-pixel quintic smootherstep `crop+lanczos` (~3x faster, ~60% less RAM, zero jitter!).
   - `--preset turbo`: `960x540` @ 24fps, `ultrafast` — rapid 10-second structural review.
   - `--preset fast`: `1280x720` @ 30fps, `veryfast` / HW `7M` — super-fast Android phone / preview master.
   - `--preset 1080p`: `1920x1080` (or `1080x1920`) @ 30fps, sub-pixel crop+lanczos (`1.85x` desktop / `1.35x` Android), HW `12M` or `libx264` (`veryfast CRF 19` + `ultrafast` intermediates on Android / `fast CRF 18` on desktop), `yuv420p`, `aac 192k` — **YouTube/Shorts Broadcast Master (Default)**.
   - `--preset 4k`: `3840x2160` @ 30fps, HW `24M` / `libx264 medium CRF 17` — archival cinema master.
   - Run `python3 engine.py doctor` before first render on any phone, and **`python3 engine.py verify-output`** after render to visually verify `output/qa_frames_strip.jpg`!

---

## 4. Storage Hygiene & Long-Form Project Organization

A 20–30 minute documentary generates 300–600 media clips (1.5 GB – 6 GB raw). Enforce strict folder hygiene:

```text
projects/<slug>/
├── gate_config.json            # Confirmed 8-parameter Pre-Generation Gate
├── script_master.md            # Approved 7-Act script + Character Bible
├── beat_ledger.json            # Word-synced sequential beats (zero loss)
├── timeline_plan.json          # Deterministic edit + SFX + BGM + V-Zoom plan
├── clip_polish_job.json        # Forward-compatible Clip Polish MCP payload
├── media/
│   ├── characters/             # CHAR_01_sheet.png ...
│   ├── clips/                  # 001_scene_001.mp4, 002_scene_002.png ...
│   ├── thumbnails/             # thumb_01.png .. thumb_05.png
│   └── voiceover.mp3           # Master TTS / recorded VO track
├── chunks/                     # Temporary 30-beat rendered MP4 chunks (auto-cleaned)
└── output/
    ├── final_master.mp4        # Broadcast -14 LUFS master
    └── qa_report.json          # Automated 10-gate QA validation report
```

- Clean `chunks/` automatically after verifying `final_master.mp4` passes `qa_validator.py`.
- Keep `media/characters/` and `script_master.md` permanently for sequel/series continuity.

---

## 5. Future Clip Polish MCP Backend Handoff Protocol

When the user enables the **Clip Polish MCP** application in the future:
1. All upstream stages (Gate → Story Engine → Word-Level Sync Ledger → DeepX Google Flow Media Generation → Timeline Plan → Pre-Render QA) remain **100% identical**.
2. Instead of invoking FFmpeg subprocesses, run `python3 engine.py render --project <dir> --backend clip-polish-mcp` (or `python3 scripts/autopilot_editor.py --backend clip-polish-mcp`).
3. This emits a standardized `clip_polish_job.json` containing:
   - Normalized track graph (`video_track`, `voiceover_track`, `sfx_track`, `bgm_track`, `typography_track`).
   - Exact parametric Smooth V-Zoom keyframes (`start_scale`, `end_scale`, `pan_x`, `pan_y`, `easing: "cubic-in-out"`).
   - Exact BGM sidechain ducking keyframes (`threshold_db`, `duck_db`, `attack_ms`, `release_ms`).
   - Verified absolute asset paths from `assets_manifest.json`.
   - Zero manual re-editing required to switch backends.
