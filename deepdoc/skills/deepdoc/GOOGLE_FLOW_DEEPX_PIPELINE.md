# GOOGLE FLOW & DEEPX MCP PIPELINE (DEEPDOC WORKFLOW)

Every tool name, parameter key, model name, and execution rule below invokes **`extension_deepx-google-flow`** via `call_mcp_tool` (`deepx_*` / `flow_*` tools — use `flow_agent_set_instructions` & `flow_analyze_script` to stay within the 64-char MCP limit), OR falls back to **`deepx-flow`** (`deepx_status`, `deepx_generate_image`, `deepx_generate_video`, `deepx_batch_generate`, `flow_agent_dispatch`, `deepx_check_status`, `deepx_download_media`) when `extension_deepx-google-flow` is unmounted in `<mcp_servers>`. **Never guess or invent tool names, and never tell users to open Flow manually.**

---

## 1. Verified Google Flow Model Registry & Quota Fallback

| Category | Exact Verified Model Name | Duration / Resolution | Best DeepDoc Role |
| :--- | :--- | :--- | :--- |
| **Image Model (Default)** | `Nano Banana 3` | `16:9` / `9:16` / `1:1` / `4:3` / `3:4` | **Flagship default** for `STYLE_REF_01`, `CHAR_XX` / `LOC_XX` masters, `Image-Only` scenes, and Smooth V-Zoom keyframes |
| **Image Quota Fallback #1** | `Nano Banana 2.1` | `16:9` / `9:16` | Automatic first quota fallback if `Nano Banana 3` hits daily/rate quota |
| **Image Quota Fallback #2** | `Nano Banana Pro` | `16:9` / `9:16` | Automatic second quota fallback (`GEM_PIX_2`) |
| **Image Quota Fallback #3** | `Nano Banana 2 Lite` | `16:9` / `9:16` | Fast low-cost / final free quota fallback (`HARBOR_SEAL`) |
| **Video Model (Primary)** | `Omni Flash 1.2` | `3s`–`15s`, `360p` / `720p` / `1080p` | **Primary DeepDoc video engine** (ingredients, start/end frames, Omni Extend) |
| **Video Model (Low-Cost B-Roll)** | `Veo 3.1 - Lite` | `4s` / `6s` / `8s`, `720p` / `1080p` | Low-cost ambient motion B-roll |

**Orderly Automatic Quota Cascade**: `Nano Banana 3` -> `Nano Banana 2.1` -> `Nano Banana Pro` -> `Nano Banana 2 Lite` (pass `auto_fallback_model: true` and query `deepx_model_status` / `flow_report_quota_and_fallback`).

---

## 2. Exact Verified MCP Tool Mapping (`extension_deepx-google-flow`)

### Step A — Check Login & Model Status
```json
// Tool: deepx_check_login (extension_deepx-google-flow)
{}

// Tool: deepx_model_status (extension_deepx-google-flow)
{}
```
- If `logged_in: false` → stop immediately and tell the user to sign in once inside the AntiGem Google Flow browser tab.

### Step B — Lock Permanent Character & Location Bible (`CHAR_01..N`, `LOC_01..N`)
Use `deepx_auto_character_pipeline` / `deepx_generate` (`Nano Banana 3`) to generate all recurring character turnaround sheets and location plates and register them in the Google Flow project library:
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
  "image_model": "Nano Banana 3",
  "auto_fallback_model": true,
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
  - `deepx_flow_agent_configure` (`{ "autopilot": true, "media_type": "video", "video_model": "Omni Flash 1.2", "image_model": "Nano Banana 3", "aspect_ratio": "16:9", "quality": "720p" }`)
  - `deepx_flow_agent_batch_queue`

#### Option 2: Standard Mode (`generation_mode: "standard"`, Exact Per-Beat Control)
```json
// Tool: deepx_generate
{
  "generation_mode": "standard",
  "media_type": "image",
  "image_model": "Nano Banana 3",
  "auto_fallback_model": true,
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
- **`10s` mode**: Generate directly with `Omni Flash 1.2` (`duration: "10s"`).
- **`15s` mode**: Generate directly with `Omni Flash 1.2` (`duration: "15s"`), OR chain Segment A (`8s`) + Segment B (`8s`) cleanly:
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
  "model": "Omni Flash 1.2",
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
1. **Pass 1 — Style, Character & Location Anchors** (`4–10` images via `Nano Banana 3` -> `2.1` -> `Pro` -> `2 Lite` in Standard Mode).
2. **Pass 2 — V-Zoom Image Keyframes / Image-Only Scenes** (`Nano Banana 3` -> `2.1` -> `Pro` -> `2 Lite`, ref-locked to `[STYLE_REF_01, CHAR_XX, LOC_XX]`).
3. **Pass 3 — Hero Video Clips** (`Omni Flash 1.2` `3s–15s` / `Veo 3.1 - Lite` start-frame locked clips, zero-padded `#001_scene_001` tags preserve exact timeline order).
4. **Pass 4 — Thumbnails** (`3–5` `16:9` hero concepts via `Nano Banana 3` with locked `CHAR_01` reference).
