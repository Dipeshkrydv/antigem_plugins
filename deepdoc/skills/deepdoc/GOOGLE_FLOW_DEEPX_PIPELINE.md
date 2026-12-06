# GOOGLE FLOW & DEEPX MCP PIPELINE (DEEPDOC WORKFLOW)

Every tool name, parameter key, model name, and execution rule below uses the `deepx-google-flow` MCP (`deepx_*` / `flow_*` tools). **Never guess or invent tool names.**

---

## 1. Verified Google Flow Model Registry

| Category | Exact Verified Model Name | Duration / Resolution | Best DeepDoc Role |
| :--- | :--- | :--- | :--- |
| **Image Model (Default)** | `Nano Banana 2.1` | `16:9` / `9:16` | High-detail 2D/2.5D keyframes for Smooth V-Zoom beats, maps, documents, environment anchors |
| **Image Model (Hero/Thumb)** | `Nano Banana Pro` | `16:9` / `9:16` | Permanent Character Bible turnaround sheets (`CHAR_01..N`) & high-CTR YouTube thumbnails |
| **Image Model (Fast)** | `Nano Banana 2 Lite` | `16:9` / `9:16` | Rapid storyboard drafts & exploratory concept tests |
| **Video Model (Primary)** | `Omni Flash 1.2` | `3s` / `4s` / `10s` / `15s`, `360p` / `720p` | **Primary DeepDoc video engine** — fast, crisp, exact 3s–15s documentary scenes & photorealistic commercial ad clips (with Extend) |
| **Video Model (Low-Cost B-Roll)** | `Veo 3.1 - Lite` | `4s` / `6s` / `8s`, `720p` | Low-cost ambient motion B-roll (clouds, traffic, water, lights). *Note: Omni 1.1 Flash & Veo 3.1 Fast/Quality retire Dec 5 2026.* |

---

## 2. Exact Verified MCP Tool Mapping (End-to-End Stage Order)

### Step A — Check Login & Active Options
```json
// Tool: deepx_check_login
{}

// Tool: deepx_get_options
{}
```
- If `logged_in: false` → stop immediately and tell the user to sign in once inside the AntiGem Google Flow browser tab.

### Step B — Lock Permanent Character Bible (`CHAR_01..N`)
Use `deepx_auto_character_pipeline` to generate all recurring character turnaround sheets (`Nano Banana Pro`) and register them in the Google Flow project library:
```json
// Tool: deepx_auto_character_pipeline
{
  "project_id": "<flow_project_id>",
  "aspect_ratio": "16:9",
  "characters": [
    {
      "name": "CHAR_01",
      "prompt": "Character turnaround reference sheet (Front View, Three-Quarter View, Side Profile, Close-Up Portrait) in Portrait-Office 2D illustrated documentary style: 37-year-old Indian male stockbroker in Mumbai 1992, neat mustache, dark hair parted left, crisp white shirt, charcoal blazer, silk tie, soft rim lighting..."
    }
  ],
  "wait_seconds": 30,
  "wait_for_completion": true
}
```
Supporting character & asset tools (all verified):
- `deepx_generate_character` — generate single character sheet
- `deepx_upload_character` — upload local reference image as locked character
- `deepx_list_characters` — audit all registered character IDs
- `deepx_rename_character` — normalize asset tag to `CHAR_XX`
- `deepx_search_assets` — Nov 2026 semantic asset search returning `{ exact: [...], similar: [...] }`
- `deepx_attach_library_reference` — attach a single `CHAR_XX` / `LOC_XX` to prompt composer
- `deepx_attach_references_batch` — batch-attach multiple library assets

### Step C — Generate Hybrid Video Clips & Smooth V-Zoom Keyframes
After completing the Pre-Generation Gate (`deepx_check_login` + confirmed parameters + explicit Agent vs Standard Mode choice), invoke `deepx_generate`:

#### Option 1: Agent Mode (`generation_mode: "agent"`, Best for 12–30 Min Batches)
```json
// Tool: deepx_generate
{
  "generation_mode": "agent",
  "media_type": "video",
  "video_model": "Omni Flash 1.2",
  "image_model": "Nano Banana 2.1",
  "aspect_ratio": "16:9",
  "duration": "4s",
  "max_per_part": 24,
  "autopilot": true,
  "download": true,
  "project_id": "<flow_project_id>",
  "style_lock": "cinematic semi-realistic 2D illustrated documentary animation, detailed hand-drawn 2D artwork, 3-layer depth, dramatic lighting, NO baked-in text",
  "prompts": [
    "#001_scene_001 [VIDEO|4s|CHAR_01|LOC_01] Aerial wide establishing shot of Dalal Street Mumbai early 1992 morning mist...",
    "#002_scene_002 [VIDEO|4s|CHAR_01|LOC_01] Medium shot of CHAR_01 striding across crowded trading floor, natural breathing, mouth closed, NO lip movement..."
  ],
  "wait_seconds": 30,
  "download_concurrency": 8
}
```
- **Automatic Batch Splitting**: If `prompts.length > 24`, DeepX Agent Mode splits into parts of `<= 24` items, pastes them back-to-back into Google Flow Agent, auto-approves credit cards (`deepx_flow_agent_approve_all`), and downloads chronologically.
- Direct Agent Mode controls if manual tuning is needed:
  - `deepx_flow_agent_status`
  - `deepx_flow_agent_toggle` (`{ "active": true }`)
  - `deepx_flow_agent_configure` (`{ "autopilot": true, "media_type": "video", "video_model": "Omni 1.1 Flash", "image_model": "Nano Banana 2.1", "aspect_ratio": "16:9", "quality": "720p" }`)
  - `deepx_flow_agent_batch_queue`

#### Option 2: Standard Mode (`generation_mode: "standard"`, Exact Per-Beat Control)
```json
// Tool: deepx_generate
{
  "generation_mode": "standard",
  "media_type": "image",
  "image_model": "Nano Banana 2.1",
  "aspect_ratio": "16:9",
  "count": 1,
  "references": ["STYLE_REF_01", "CHAR_01", "LOC_01"],
  "strict_reference_lock": true,
  "auto_fallback": true,
  "download": true,
  "project_id": "<flow_project_id>",
  "prompt": "#003_scene_003 [IMAGE|VZOOM_IN|CHAR_01] Close-up Portrait-Office illustration of CHAR_01 staring at stamped bank receipt, warm tungsten desk lamp, cool window rain, NO text",
  "wait_seconds": 30
}
```
- **ZERO FORGOTTEN REFERENCES LAW (v2.2.0)**: NEVER emit `"no_references": true` on story beats. EVERY beat MUST attach `["STYLE_REF_01", ...CHAR_XX, LOC_XX]` with `"strict_reference_lock": true` (non-character maps/inserts still lock `["STYLE_REF_01"]` or `["STYLE_REF_01", "LOC_XX"]` so the color palette & ink weight NEVER drift). Always group Agent Mode batches into `<=6` items sharing the EXACT SAME `(STYLE_REF_01, CHAR_XX, LOC_XX)` reference signature — never mix disparate characters/locations into one Agent prompt batch.
- `auto_fallback: true` guarantees automatic switch to Agent Mode for 15 minutes if Google triggers `unusual activity`, `captcha`, `PUBLIC_ERROR_UNUSUAL`, `PERMISSION_DENIED`, or HTTP `403`.

### Step D — Seamless 10s / 15s Continuous Scene Chaining & Extension
When Clip Duration Mode is `10s` or `15s`:
- **`10s` mode**: Generate directly with `Omni 1.1 Flash` (`duration: "10s"`), OR generate an `8s` `Veo 3.1 - Fast` clip and trim/extend cleanly.
- **`15s` mode**: Generate Segment A (`8s`), extract the exact final frame, and chain Segment B (`8s`) seamlessly, then trim final combined clip to exact `15.0s`:
```json
// 1. Extract exact last frame and upload to Flow library
// Tool: deepx_extract_last_frame
{ "media_id": "<seg_a_id>", "upload": true, "project_id": "<flow_project_id>" }

// 2. Extend or chain seamlessly into Segment B
// Tool: flow_extend_video
{ "media_id": "<seg_a_id>", "prompt": "Continue smooth camera push-in as CHAR_01 opens the red ledger folder...", "wait_seconds": 30 }

// OR use deepx_auto_chain_scene for multi-angle chained takes
// Tool: deepx_auto_chain_scene
{
  "next_prompt": "#014_scene_014_part2 Close-up reaction of CHAR_02 realizing the missing 500 crore entry...",
  "aspect_ratio": "16:9",
  "duration": "8s",
  "model": "Omni 1.1 Flash",
  "reference_assets": ["CHAR_02"],
  "project_id": "<flow_project_id>"
}
```

### Step E — Poll, Upscale (Optional), & Chronological Download
```json
// Poll job status (STRICTLY >= 30 seconds between calls)
// Tool: deepx_job_status
{ "job_id": "<job_id>", "wait_seconds": 30 }

// Optional upscale for hero thumbnails or 4K archival frames
// Tool: deepx_upscale_media
{ "media_id": "<thumb_media_id>" }

// Parallel chronological download (saves 001_scene_001.mp4, 002_scene_002.png ...)
// Tool: deepx_download_media
{
  "media_ids": ["<id1>", "<id2>"],
  "folder": "projects/<slug>/media/clips",
  "prefix": "scene_",
  "start_index": 1,
  "concurrency": 8
}
```

---

## 3. Two-Pass Hybrid Batch Optimization (12–30 Min Documentaries)

For a 20-minute documentary in `4s` mode (`300` beats = `165` video beats + `135` V-Zoom image beats):
1. **Pass 1 — Character & Location Anchors** (`4–10` images via `Nano Banana Pro` in Standard Mode).
2. **Pass 2 — V-Zoom Image Keyframes** (`135` images via `Nano Banana 2.1` in Agent Mode → `6` parts of `<=24`, completes in ~8–12 min).
3. **Pass 3 — Hero Video Clips** (`165` clips via `Omni 1.1 Flash` `4s` in Agent Mode → `7` parts of `<=24`, zero-padded `#001_scene_001` tags preserve exact timeline order when merged back with Pass 2).
4. **Pass 4 — Thumbnails** (`3–5` `16:9` hero concepts via `Nano Banana Pro` with locked `CHAR_01` reference).
