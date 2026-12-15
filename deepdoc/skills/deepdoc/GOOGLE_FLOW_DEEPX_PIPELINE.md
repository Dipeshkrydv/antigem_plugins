# GOOGLE FLOW & DEEPX MCP PIPELINE (DEEPDOC v3.0.0 — 5-LOCK SCHEMA-EXACT & ZERO-BLEED)

Every tool name, parameter key, model name, and execution rule below invokes **`extension_deepx-google-flow`** via `call_mcp_tool` (or **`deepx-flow`** fallback only if `extension_deepx-google-flow` is unmounted). **NEVER invent parameters — `deepx_generate` enforces `"additionalProperties": false` and rejects undocumented keys!**

> **BANNED ILLEGAL KEYS (NEVER PASS TO `deepx_generate`):**
> `strict_reference_lock`, `auto_fallback_model`, `start_frame`, `mode`, `fallback_prompt_no_real_names`, or string `duration: "4s"` (always pass **integer** `duration: 4`!).
>
> **BANNED RETIRED MODELS (RETIRED DEC 5, 2026):**
> Never request `Veo 3.1 - Fast`, `Veo 3.1 - Quality`, or `Omni 1.1 Flash`. Always use **`Omni Flash 1.2`** (primary video) or **`Veo 3.1 - Lite`** (budget video) and **`Nano Banana 3`** (default image — Flow auto-cascades `Nano Banana 3 -> Nano Banana 2.1 -> Nano Banana Pro -> Nano Banana 2 Lite` on quota!).

---

## 1. Verified Google Flow Model Registry (Dec 2026+)

| Category | Exact Verified Model Name | Duration / Resolution | Best DeepDoc Role |
| :--- | :--- | :--- | :--- |
| **Image Model (Default)** | `Nano Banana 3` | `16:9` / `9:16` / `1:1` / `4:3` / `3:4` | **Flagship default** for `STYLE_REF_01`, single-frame `CHAR_XX` portraits, `LOC_XX` plates, `Image-Only` scenes, and Keyframes |
| **Image Quota Fallback #1** | `Nano Banana 2.1` | `16:9` / `9:16` | Automatic first quota fallback if `Nano Banana 3` hits quota |
| **Image Quota Fallback #2** | `Nano Banana Pro` | `16:9` / `9:16` | Automatic second quota fallback |
| **Image Quota Fallback #3** | `Nano Banana 2 Lite` | `16:9` / `9:16` | Final low-cost quota fallback |
| **Video Model (Primary)** | `Omni Flash 1.2` | `3–15` (int sec), `360p` / `720p` / `1080p` | **Primary DeepDoc video engine** (start-frame locked animation & extensions) |
| **Video Model (Budget B-Roll)** | `Veo 3.1 - Lite` | `4` / `6` / `8` (int sec), `720p` / `1080p` | Low-cost ambient B-roll |

---

## 2. The 4-Pass Consistency-Proof & Crazy-Speed MCP Workflow

### Step A — Pre-Flight Login, Options & Clean Project
```json
// 1. deepx_check_login (extension_deepx-google-flow)
{}

// 2. deepx_model_status
{}

// 3. flow_create_project (keeps library handles 100% isolated per project)
{ "title": "<project_slug>" }
```
- If `logged_in: false` -> stop immediately and ask the user to sign in once inside the AntiGem Google Flow browser tab.

### Step B — Pass 1A & 1B: Lock Single-Frame Master References IN PARALLEL (~25s total!)
1. **If the user supplied reference images**: upload them ALL in ONE call, then rename each with `flow_rename_media { media_id, title }`:
```json
// Tool: flow_upload_media
{
  "project_id": "<flow_project_id>",
  "file_paths": ["/abs/path/references/STYLE_REF_01.jpg", "/abs/path/references/LOC_02.jpg"]
}

// Tool: flow_rename_media (uses `title`, NOT `name`!)
{ "media_id": "<id_1>", "title": "STYLE_REF_01" }
```
2. **Generate missing `CHAR_01..N` + `LOC_01..N` ALL AT ONCE IN ONE PARALLEL CALL** using **`flow_generate_image { items: [...] }`**:
   - **CRITICAL ANTI-CONTAMINATION RULE**: Every `CHAR_XX` prompt MUST request a **SINGLE clean full-bleed 3/4 medium-close hero portrait** — **NEVER a 4-panel split turnaround collage** (4-panel grids leak split-screens into generated scenes and videos!).
```json
// Tool: flow_generate_image (ALL masters generated simultaneously in ~25 seconds!)
{
  "project_id": "<flow_project_id>",
  "model": "Nano Banana 3",
  "aspect_ratio": "9:16",
  "count": 1,
  "wait_seconds": 45,
  "items": [
    {
      "prompt": "Master hero character portrait (single clean 3/4 medium-close chest-up frame, clear face, hair, and clothing) matching @STYLE_REF_01: ...",
      "references": ["<STYLE_REF_01_MEDIA_ID>"]
    },
    {
      "prompt": "LOC_01 master empty establishing location plate matching @STYLE_REF_01: ... NO people, STRICTLY NO text",
      "references": ["<STYLE_REF_01_MEDIA_ID>"]
    }
  ]
}
```
3. Visually inspect the downloaded master images (`read_file`), rename each in Flow (`flow_rename_media { media_id, title: "CHAR_01" }`), copy them to `media/characters/CHAR_01.jpg` & `media/environments/LOC_01.jpg`, and record ALL real IDs in **`plans/flow_references.json`**.

### Step C — Pass 2: 2-Wave Consistency-Proof Images (BOTH `image_only` scenes AND `image_plus_video` Keyframes!)

**NEVER skip Pass 2 keyframes in Agent Mode!** Generating consistent images first makes BOTH `Image-Only` AND `Image + Video` 100% consistency-proof.

#### Wave 1 — Pilot Consistency Anchor (3–4 Representative Shots)
Generate Beat 1 + 2–3 primary character/location beats first, visually inspect (`read_file`), and rename the sharpest verified hero beat to **`ANCHOR_SCENE_01`** via `flow_rename_media { media_id, title: "ANCHOR_SCENE_01" }`.

#### Wave 2 — Full Parallel Remaining Scenes (Attaching `ANCHOR_SCENE_01`!)

##### Option 1: Standard Mode — ONE Parallel `flow_generate_image { items: [...] }` Call (5x–10x Faster!)
```json
// Tool: flow_generate_image (up to 24 scenes generated IN PARALLEL in ONE call!)
{
  "project_id": "<flow_project_id>",
  "model": "Nano Banana 3",
  "aspect_ratio": "9:16",
  "count": 1,
  "wait_seconds": 45,
  "items": [
    {
      "prompt": "#002_scene_002 ... matching @STYLE_REF_01, @CHAR_01, @LOC_01 ...",
      "references": ["<STYLE_REF_01_ID>", "<CHAR_01_ID>", "<LOC_01_ID>", "<ANCHOR_SCENE_01_ID>"]
    },
    {
      "prompt": "#003_scene_003 ... matching @STYLE_REF_01, @LOC_02 ...",
      "references": ["<STYLE_REF_01_ID>", "<LOC_02_ID>", "<ANCHOR_SCENE_01_ID>"]
    }
  ]
}
```
- Poll unfinished batches with **`flow_get_job { job_ids: [...], wait_seconds: 45 }`** — NEVER call `flow_generate_image` one prompt at a time!

##### Option 2: Agent Mode — Sync Instructions ONCE, Then Signature-Grouped `<= 5` Micro-Batches (ZERO Character/Location Bleed!)
```json
// 1. Sync persistent character/style lock ONCE (flow_agent_set_instructions)
{
  "title": "DeepDoc Continuity Lock",
  "instructions_text": "DEEPDOC CONSISTENCY LOCK: Match @STYLE_REF_01, @CHAR_01, @LOC_01, @ANCHOR_SCENE_01. Exact identical face, age, hair, wardrobe, and color palette on every shot. Single full-bleed frame per prompt, ZERO text, ZERO split panels."
}

// 2. Configure Agent ONCE (flow_agent_configure)
{
  "autopilot": true,
  "media_type": "image",
  "image_model": "Nano Banana 3",
  "video_model": "Omni Flash 1.2",
  "aspect_ratio": "9:16",
  "quality": "720p"
}

// 3. Dispatch Wave 2 in STRICT SIGNATURE-GROUPED MICRO-BATCHES (<= 5 shots sharing exact [STYLE_REF_01, CHAR_XX, LOC_XX, ANCHOR_SCENE_01]!)
//    Generated automatically by `engine.py deepx-plan --generation-mode agent` (Batch A, Batch B, Batch C1/C2...)
//    Why <= 5 per signature? Prevents character bleed, location bleed, and Agent context fatigue on both Phone & Desktop!
{
  "generation_mode": "agent",
  "media_type": "image",
  "image_model": "Nano Banana 3",
  "aspect_ratio": "9:16",
  "max_per_part": 5,
  "autopilot": true,
  "download": true,
  "download_concurrency": 12,
  "project_id": "<flow_project_id>",
  "hero_references": ["<STYLE_REF_01_ID>", "<CHAR_01_ID>", "<ANCHOR_SCENE_01_ID>"],
  "references": ["<STYLE_REF_01_ID>", "<CHAR_01_ID>", "<LOC_01_ID>", "<ANCHOR_SCENE_01_ID>"],
  "character_names": ["STYLE_REF_01", "CHAR_01", "LOC_01", "ANCHOR_SCENE_01"],
  "style_lock": "...",
  "prompts": [
    "#002_scene_002 [REFS: @STYLE_REF_01, @CHAR_01, @LOC_01, @ANCHOR_SCENE_01] ...",
    "#004_scene_004 [REFS: @STYLE_REF_01, @CHAR_01, @LOC_01, @ANCHOR_SCENE_01] ..."
  ],
  "wait_seconds": 45
}
```
- Poll with **`deepx_job_status { job_id: "<job_id>", wait_seconds: 45 }`**.
- Stage all accepted stills into `media/clips/` (for `image_only` & still beats) and `media/keyframes/` (for `hero_video` opening keyframes), then run `python3 engine.py contact-sheet --project <dir>` and visually inspect `plans/consistency_contact_sheet.jpg`! Regenerate ONLY flagged outlier beats before Pass 3.

### Step D — Pass 3: Start-Frame Locked All-At-Once Video Clips (`image_plus_video` ONLY)

- **Agent Mode (Proven Ultra-Fast — 10+ clips in ~90–120s!)**:
  Rename/upload locked keyframes (`001_scene_001_KF` .. `0NN_scene_0NN_KF`) and dispatch **ALL hero videos AT ONCE (`max_per_part: 24`)**:
```json
// Tool: deepx_generate (100% VALID SCHEMA — integer duration!)
{
  "generation_mode": "agent",
  "media_type": "video",
  "video_model": "Omni Flash 1.2",
  "aspect_ratio": "9:16",
  "duration": 4,
  "resolution": "720p",
  "max_per_part": 24,
  "autopilot": true,
  "download": true,
  "download_concurrency": 12,
  "project_id": "<flow_project_id>",
  "references": ["<KF_001_ID>", "<KF_002_ID>", "<KF_003_ID>"],
  "custom_instructions": "For EVERY numbered prompt, use ONLY its named attached keyframe (@00X_scene_00X_KF) as the EXACT start frame. Animate subtle realistic physical motion without changing face, clothing, or lighting.",
  "prompts": [
    "#001_scene_001 Use attached @001_scene_001_KF as the exact start frame. Slow golden-dawn push-in...",
    "#002_scene_002 Use attached @002_scene_002_KF as the exact start frame. Water sparkles from tubewell pipe..."
  ],
  "wait_seconds": 45
}
```
- **Standard Mode (ONE Parallel `flow_generate_video { items: [...] }` Call!)**:
  **NEVER combine `references` with `start_frame` inside an item!** Pass ONLY `start_frame` per item:
```json
// Tool: flow_generate_video
{
  "project_id": "<flow_project_id>",
  "model": "Omni Flash 1.2",
  "aspect_ratio": "9:16",
  "duration": 4,
  "resolution": "720p",
  "count": 1,
  "wait_seconds": 45,
  "items": [
    { "prompt": "Slow golden-dawn push-in...", "start_frame": "/abs/path/media/keyframes/001_scene_001_kf.png" },
    { "prompt": "Water sparkles from tubewell pipe...", "start_frame": "/abs/path/media/keyframes/002_scene_002_kf.png" }
  ]
}
```

### Step E — Verification & Consistency Proof Gate
Run `python3 engine.py verify-media --project "<project_dir>"` -> verifies zero missing/corrupt/duplicate files, builds native-aspect `plans/consistency_contact_sheet.jpg` (`9:16` or `16:9` with zero cropped faces!), and writes quantitative `plans/consistency_report.json` (`overall_coherence_score`, `flagged_beats`). Inspect the contact sheet via `read_file` before rendering!
