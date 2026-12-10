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

1. **Zero Guessing of Tool Names**: ALWAYS call **`extension_deepx-google-flow` MCP** (`call_mcp_tool` with `ServerName="extension_deepx-google-flow"`) using verified `deepx_*` and `flow_*` tool names (documented in `GOOGLE_FLOW_DEEPX_PIPELINE.md`). Always honor orderly image model quota fallback: **`Nano Banana 3 -> Nano Banana 2.1 -> Nano Banana Pro -> Nano Banana 2 Lite`**.
2. **Polling Discipline (`wait_seconds: 30`)**:
   - NEVER poll `deepx_job_status` faster than once every **30 seconds**.
   - Always pass `{"job_id": "<id>", "wait_seconds": 30}` so the worker handles server-side backoff cleanly without flooding the browser tab.
3. **Agent Mode Batch Cap (`max_per_part <= 24`)**:
   - Google Flow Agent degrades or drops items if a single message exceeds 24 prompts.
   - Always split batches cleanly (`max_per_part: 24`, e.g., a 15-minute `4s` documentary with 225 beats splits into 10 clean parts of ≤24 items).
   - Use `deepx_flow_agent_batch_queue` or `deepx_generate { generation_mode: "agent", max_per_part: 24, autopilot: true }`.
4. **Mandatory Zero-Padded Chronological Prompt Tagging**:
   - Every prompt sent to Google Flow MUST start with an exact zero-padded identifier matching its beat ledger index:
     - Format: `#001_scene_001` through `#600_scene_600` (3-digit zero-padding for 12–30 minute documentaries with >99 beats).
   - Never use unpadded `#1`, `#2`, `#10` because lexicographical sorting scrambles `#10` before `#2`.
5. **Character & Reference Attachment Order**:
   - Generate and upload ALL recurring `CHAR_01..N` turnarounds and `LOC_01..N` master frames **before** queuing scene beats.
   - Verify assets exist in the Flow project via `deepx_search_assets { query: "CHAR_01", project_id }` (uses Nov 2026 semantic search returning `exact[]` + `similar[]`).
   - Attach references via `deepx_attach_library_reference` or `deepx_generate { references: ["CHAR_01", "LOC_01"] }`.
   - For scenes without recurring characters, omit character references but retain the style anchor and any relevant location/prop references. Do not set `no_references: true` when a style reference is required.
6. **Automatic Retry & Rate-Limit Recovery**:
   - On `429 Too Many Requests` or transient generation failure: exponential backoff `30s -> 60s -> 120s`, max 3 retries per beat.
   - On Google block (`unusual activity`, `captcha`, `PUBLIC_ERROR_UNUSUAL`, `PERMISSION_DENIED`, HTTP `403`): immediately trigger `auto_fallback: true` → switches to Google Flow Agent Mode via `deepx_flow_agent_toggle { active: true }` for a 15-minute cooldown window.
   - On real-person name rejection by the safety filter: automatically swap the real name for the pre-authored `name_rejection_descriptor` from the Character Bible and retry once without interrupting the batch.
7. **Deterministic Chronological Download**:
   - Use `deepx_download_media` with `concurrency: 8`, `prefix: "scene_"`, `start_index: 1` so downloaded files land cleanly as `001_scene_001.mp4` / `002_scene_002.png` in the project media directory.

---

## 3. Anti-Offline Server Shield & Memory Discipline (12–30 Min Renders)

Inherited directly from `2d-video-editing-studio` v3.5.8 to prevent Termux, Android, and cloud container timeouts during long renders:

1. **Zero MoviePy Frame-Buffer Bloat**: Never load an entire 20–30 minute video into Python RAM via MoviePy/PIL composite arrays. `autopilot_editor.py` drives **native FFmpeg subprocesses** with chunked segment rendering (`segment_size = 30 beats` per chunk → concat demuxer) keeping peak RAM under **140 MB**.
2. **GIL Micro-Yielding**: Inside Python coordination loops (`sync_narration_ledger.py`, `build_timeline_plan.py`, `autopilot_editor.py`), yield every 10 iterations (`time.sleep(0.001)`) and run periodic `gc.collect()` so the MCP server heartbeat stays responsive.
3. **Render Preset Ladder**:
   - `--preset turbo`: `960x540` @ 24fps, `ultrafast` — rapid 60-second structural review.
   - `--preset fast`: `1280x720` @ 24fps, `veryfast` — fast mobile/preview master.
   - `--preset 1080p`: `1920x1080` @ 24fps, `medium`, CRF 18, `yuv420p`, `aac 192k` — **YouTube Documentary Master (Default)**.
   - `--preset 4k`: `3840x2160` @ 24fps, `slow`, CRF 17 — archival cinema master.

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
