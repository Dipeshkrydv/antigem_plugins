# Agent Mode details (Dec 15, 2026 Live UI — v1.3.0)

## Sequence per job
1. Open/find the Google Flow tab in the AntiGem browser, use the current project (or create one).
2. Turn Agent Mode on: flip **`flow-agent-mode-switch`** (`aria-label="Flow Agent"`, `spark_off` → `spark`) inside the prompt box next to `Start generation` (legacy canvases: the **Agent** pill).
3. Open **Agent settings** (`button[aria-label="Agent settings"]`, `settings_2` icon):
   - Set **Confirm before generating: Never** (100% autopilot, clicks `<label.radio-option>` rather than visually hidden `<input>`).
   - Open **Defaults → Image defaults**: model (`Nano Banana 3` / `2.1` / `2 Lite`), aspect ratio (all **14 options**), outputs (`x1`–`x4`), **Resolution** (`1k`/`2k`), and **Thinking level** (`Low`/`Medium`/`High`).
   - Open **Defaults → Video defaults**: model (`Omni 1.2 Flash` / `Veo 3.1 - Lite`), orientation (`16:9` / `9:16`), outputs (`x1`–`x4`).
4. Sync custom instructions via **Agent settings → Memory → Add new** (`Memory title`, `Memory description`, `Use memory` switch — automatically falls back from legacy `article_spark` panel). Default: *DeepX Master Autopilot Director* (no questions, every item now, zero style drift, `@handle` identity lock, faithful prompts). Override with `custom_instructions`.
5. Build parts of **≤24 items** (`max_per_part`, hard cap 24, Google Flow Agent's per-request limit):
   - prompt list → `[Image k/N] <prompt>` lines, 24 per part, with a header like `Generate all 24 images at once using Nano Banana 3 in 9:16 ratio (Part 2 of 5, items 25 to 48 of 100)`.
   - bulk text (`100 images of X`, `1 to 1000 …`, `total_count`, `range_start/range_end`) → numbered ranges per part.
6. For each part: close any Settings/Memory panel → instant verified paste → trusted Android touch on Send → center-coordinate DOM click → Enter → confirm the agent started → wait until idle. Meanwhile the watcher auto-clicks `"Always approve in project"` / `"Approve"`, picks matching multiple-choice options, and answers text questions such as `"I can only generate up to 24…"`.
7. As soon as a part is idle, its new images are matched to that part's prompts and **downloaded in parallel (8 at a time) while the next part is already generating** (1.2 s gap). Names are ordered and zero-padded: `001_scene_001.png` … `100_scene_100.png` in `~/flow-media/`.
8. After the last part it waits (≤90 s) for still-rendering images, fills empty slots in order, and returns `job.files` sorted.

## Polling
`deepx_job_status {job_id, wait_seconds:30}` → `status`, `stage`, `parts_done/total_parts`, `parts[]`, `items[]`, `files` (sorted), `approvals[]`, `media_ids`.
Per-part wait limit: 480 s for images, 900 s for videos (`part_timeout_sec`).

## Direct agent tools
- `deepx_flow_agent_dispatch {storyboard_text, media_type, ...}`
- `deepx_flow_agent_batch_queue {prompt_or_storyboard, range_start, range_end | total_count, media_type}` (1 to 5000 items)
- `deepx_flow_agent_configure {autopilot, media_type, image_model, video_model, aspect_ratio, image_resolution, thinking_level, quality}`
- `flow_agent_set_instructions`, `deepx_flow_agent_toggle`, `deepx_flow_agent_status`, `deepx_flow_agent_approve_all`, `deepx_flow_agent_open_chat` (every tool also has a `flow_agent_*` alias).

## Models in Agent settings (Dec 15, 2026)
- **Images**: `Nano Banana 3` (default; auto quota fallback → `Nano Banana 2.1` → `Nano Banana 2 Lite`; legacy alias `Nano Banana Pro` maps to `2.1`). Supports `1k`/`2k` resolution, `Thinking level` (`Low`/`Medium`/`High`), and 14 aspect ratios.
- **Videos**: `Omni 1.2 Flash` (alias `Omni Flash 1.2`, default, 3–15 s with audio, Omni Extend), `Veo 3.1 - Lite` (4/6/8 s).

## Dec 15, 2026 Agent UI Highlights (`deepx-agent-page.js` v22)
- **`flow-agent-mode-switch`**: `aria-label="Flow Agent"`, `spark` / `spark_off` icons.
- **Full side panel & Sessions**: prompt box header `Use side panel` (`right_panel_open`) opens `flow-agent-panel`; session history lives under `Open session history` (`forum`) -> **`Create new session`** (`button.session-item-button`).
- **Agent Memory**: replaced standalone `article_spark` instructions in Flow UI; DeepX automatically toggles `Use memory` ON and populates `Memory title` + `Memory description`.
- **Sub-view & Sidebar Protection**: detects `/character`, `/edit`, `/studio`, `/tools`, `/trash` sub-views and excludes left sidebar (`flow-project-nav-list`, `mat-sidenav`) and top header (`flow-navigation-header`, `flow-media-filter-bar`) from button scans.
