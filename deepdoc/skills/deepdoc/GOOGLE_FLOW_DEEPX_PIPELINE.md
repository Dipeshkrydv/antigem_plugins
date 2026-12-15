# GOOGLE FLOW & 3-TIER ZERO-MANUAL MEDIA PIPELINE (DEEPDOC v3.1.0)

> **ZERO-MANUAL-EFFORT LAW**: **NEVER ask the user to manually paste prompts into Chrome, press Enter, or manually download files!** DeepDoc executes deterministically across a **3-Tier Automated Ladder** while enforcing the **EXACT SAME 5-Lock Character Consistency Protocol** on EVERY tier!

---

## Tier Priority Matrix (Pick First Available Working Tier)

| Tier | Backend MCP / Tool | When Used | Character Lock Method |
| :---: | :--- | :--- | :--- |
| **Tier 1 (Primary)** | **`extension_deepx-google-flow`** | Built-in AntiGem Google Flow engine mounted | `flow_upload_media` + `flow_rename_media { media_id, title }` + parallel `flow_generate_image { items }` / `deepx_generate` (Signature `<= 5` Micro-Batches) |
| **Tier 2 (Chrome Bridge)** | **`deepx-flow`** (`ws://127.0.0.1:8792`) | External DeepX Chrome Extension Bridge mounted (Windows/Desktop Chrome) | `deepx_upload_character` / `deepx_generate_character` + `deepx_attach_references_batch { asset_names }` + `deepx_generate_image` / `deepx_flow_agent_dispatch { storyboard_text }` |
| **Tier 3 (Auto-Fallback)** | **`image-generator` (Nano Banana) / `meigen` / `gemini-api`** | If BOTH Tier 1 & Tier 2 fail twice with `"generation did not start"` / `"did not submit"` or are unmounted | **2-Pass Local File Reference Lock**: Pass 1 generates & saves `STYLE_REF_01.jpg`, `CHAR_XX.jpg`, `LOC_XX.jpg` FIRST -> Pass 2 attaches those EXACT saved local image paths as visual reference inputs into every Wave-1 & Wave-2 scene batch (`<= 3–4` shots/call) + verbatim `character_dna_fingerprint`! |

> **BANNED ILLEGAL KEYS ON TIER-1 `deepx_generate` (`additionalProperties: false`):**
> `strict_reference_lock`, `auto_fallback_model`, `start_frame`, `mode`, `fallback_prompt_no_real_names`, or string `duration: "4s"` (ALWAYS pass **integer** `duration: 4`!).
>
> **BANNED RETIRED MODELS (RETIRED DEC 5, 2026):**
> Never request `Veo 3.1 - Fast`, `Veo 3.1 - Quality`, or `Omni 1.1 Flash`. Always use **`Omni Flash 1.2`** (primary video) or **`Veo 3.1 - Lite`** (budget video) and **`Nano Banana 3`** (default image — Flow auto-cascades `Nano Banana 3 -> Nano Banana 2.1 -> Nano Banana Pro -> Nano Banana 2 Lite` on quota!).

---

## 1. Tier-1 Workflow (`extension_deepx-google-flow` MCP)

### Step A — Pre-Flight Login, Models & Clean Project
```json
// 1. deepx_check_login (extension_deepx-google-flow)
{}
// 2. deepx_model_status
{}
// 3. flow_create_project (keeps library handles 100% isolated per project)
{ "title": "<project_slug>" }
```

### Step B — Pass 1A & 1B: Lock Single-Frame Master References IN PARALLEL (~25s)
1. Upload user reference images in ONE call (`flow_upload_media { file_paths: [...], project_id }`) and rename each (`flow_rename_media { media_id, title: "STYLE_REF_01" }`).
   - If reference photos depict a DIFFERENT setting than the new story (e.g., village photos for a city/family story), extract hexes via `python3 engine.py palette-extract` and generate a clean topic-matched `STYLE_REF_01` so unrelated scenery NEVER leaks!
2. Generate ALL `CHAR_01..N` (SINGLE full-bleed 3/4 medium-close hero portraits — **NEVER 4-panel split turnaround collages!**) + empty `LOC_01..N` plates **IN PARALLEL in ONE call**:
```json
// Tool: flow_generate_image (extension_deepx-google-flow)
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
3. Visually inspect every master (`read_file`), rename each in Flow (`flow_rename_media { media_id, title: "CHAR_01" }`), save copies under `media/masters/`, `media/characters/`, `media/environments/`, and write ALL real IDs to `plans/flow_references.json`.

### Step C — Pass 2: 2-Wave Consistency-Proof Images (`image_only` scenes & `image_plus_video` keyframes)
- **Wave 1 Pilot (3–4 shots)**: Generate Beat 1 + primary character/location beats -> visually inspect (`read_file`) -> rename sharpest hero beat to **`ANCHOR_SCENE_01`**.
- **Wave 2 Standard Mode**: ONE parallel `flow_generate_image { items: [...] }` call (up to 24 scenes) passing per-item `references: ["<STYLE_REF_01_ID>", "<CHAR_XX_ID>", "<LOC_XX_ID>", "<ANCHOR_SCENE_01_ID>"]`. Poll via `flow_get_job { job_ids: [...], wait_seconds: 45 }`.
- **Wave 2 Agent Mode**: Sync `flow_agent_set_instructions` + `flow_agent_configure` ONCE -> default **Fast Single-Session `<= 20` Wave-2 Batch** (`engine.py deepx-plan --generation-mode agent --agent-batch-size 20`) with `"character_names": []` and `"download": false` once Pass-1 Masters & Wave-1 Pilot live in Flow Agent memory (or opt-in `--strict-micro-batch` for `<= 5` signature-grouped batches). Harvest full-2K (`=s0`) URLs in 1 shot, download in parallel batches of 10, then run ONE `engine.py finalize`!

### Step D — Pass 3: Start-Frame Locked Videos (`image_plus_video` ONLY)
- **Agent Mode**: Attach ALL locked keyframes (`001_scene_001_KF`..) in ONE `deepx_generate { generation_mode: "agent", media_type: "video", video_model: "Omni Flash 1.2", duration: 4, resolution: "720p", max_per_part: 24, wait_seconds: 45 }`.
- **Standard Mode**: ONE parallel `flow_generate_video { items: [...] }` passing ONLY `start_frame` per item — **NEVER combine `references` with `start_frame`!**

---

## 2. Tier-2 Workflow (`deepx-flow` Chrome Extension Bridge — Exact Verified Schemas!)

When running on a user machine connected via **`deepx-flow`** (`ws://127.0.0.1:8792`), NEVER guess tool argument names (preventing `MCP error -32602`!):

1. **Check Bridge & Active Project**:
   - Call `deepx_status {}`.
   - If `connectionState == "standby"` (`isExtensionEnabled == false`): ask the user ONCE to click **Turn ON** in the DeepX popup (or immediately offer Tier-3 Reference-Locked fallback if they want zero clicks).
   - If `projectId == null`: call `deepx_open_new_project {}` -> wait 2s -> call `deepx_status {}` to confirm `projectId != null`.
2. **Lock Pass-1 Masters (`STYLE_REF_01`, `CHAR_01..N`, `LOC_01..N`)**:
   - Upload local style/character reference:
     ```json
     // Tool: deepx_upload_character (file_path & character_name REQUIRED!)
     { "file_path": "/abs/path/media/masters/STYLE_REF_01.jpg", "character_name": "STYLE_REF_01", "auto_attach": true }
     ```
   - Or generate character in Character Studio:
     ```json
     // Tool: deepx_generate_character (character_name & prompt REQUIRED!)
     { "character_name": "CHAR_01", "model": "🍌 Nano Banana 3", "prompt": "<single_frame_portrait_prompt>" }
     ```
3. **Generate Scenes With Attached References**:
   - **Standard Image**: Call `deepx_attach_references_batch { "asset_names": ["STYLE_REF_01", "CHAR_01", "LOC_01"] }` -> then `deepx_generate_image { "prompt": "...", "aspect_ratio": "9:16", "count": 1, "model": "🍌 Nano Banana 3", "reference_assets": ["STYLE_REF_01", "CHAR_01", "LOC_01"], "wait_for_render": true }`.
   - **Agent Micro-Batch (`<= 5` per ref signature)**:
     ```json
     // Tool: deepx_flow_agent_dispatch (storyboard_text is REQUIRED!)
     {
       "storyboard_text": "#001_scene_001 ... \n#002_scene_002 ...",
       "media_type": "image",
       "aspect_ratio": "9:16",
       "image_model": "🍌 Nano Banana 3",
       "character_names": ["STYLE_REF_01", "CHAR_01", "LOC_01"],
       "custom_instructions": "<DeepDoc continuity lock>",
       "autopilot": true,
       "auto_download": true,
       "download_folder": "deepx_renders"
     }
     ```
   - **Downloads**: ALWAYS pass BOTH required fields:
     ```json
     // Tool: deepx_download_media (BOTH url AND filename are REQUIRED!)
     { "url": "<direct_media_url>", "filename": "001_scene_001.png", "folder": "deepx_renders" }
     ```
4. **Automatic Recovery When `deepx-flow` UI Submit Sticks (`"generation did not start"` / `"did not submit"`)**:
   - Check `deepx_flow_agent_status {}` -> toggle via `deepx_flow_agent_toggle { "active": true }` -> retry ONCE via `deepx_flow_agent_dispatch { "storyboard_text": "..." }`.
   - **If it STILL fails to submit**: DO NOT stall in loops and **NEVER ask the user to manually paste prompts or click Enter in Chrome!** Immediately trigger **Tier-3 Reference-Locked Fallback** below!

---

## Zero-Timeout Fast-Path (Cuts Google Flow Time From ~12m -> ~2.5m)

1. **Always Open Clean Project URL**:
   - Open `https://flow.google.com` -> `deepx_open_new_project {}`.
   - If the tab lands on `/project/<id>/tools?tab=GALLERY`, navigate directly to `https://flow.google.com/project/<id>` and call `deepx_browser_tab_control { action: "activate", tab_id }`.
   - Call `deepx_flow_agent_configure { aspect_ratio, image_aspect_ratio, image_outputs: 1, image_model: "🍌 Nano Banana 3", confirm_before_generating: "never", autopilot: true }` + `deepx_flow_agent_set_instructions` ONCE.
2. **Prevent the 3-Minute Modal Hang**:
   - Generate Pass-1 Masters (`STYLE_REF_01`, `CHAR_XX`, `LOC_XX`) -> Wave-1 Pilot (4 shots) -> Wave-2 (`<= 20` shots in ONE batch via `--agent-batch-size 20`) in the **SAME Flow Agent chat session**.
   - ALWAYS pass `"character_names": []` and `"auto_download": false` on `deepx_flow_agent_dispatch` once Pass-1 Masters are in chat memory so `alwaysUseCharacterRefs` never clicks unrelated `account_circle` avatars or stalls `"Add to prompt"`.
   - If a dispatch call hits timeout, **NEVER re-submit blindly**: run `deepx_browser_read_page { mode: "interactive" }` first — if tiles show `11%..91%`, generation is already running!
3. **1-Shot Full-2K (`=s0`) URL Harvester**:
   - Start every beat prompt with `#001_scene_001` .. `#NNN_scene_NNN`.
   - Once complete, expand `"See all"` in the Agent side panel and extract all tagged full-resolution URLs in ONE `deepx_eval_script`:
     ```js
     const items = {};
     for (const img of document.querySelectorAll('img')) {
       const src = img.currentSrc || img.src || '';
       const m = (img.alt || '').match(/#(\d{3}_scene_\d{3})/);
       if (src.includes('/asb/') && m) items[m[1]] = src.replace(/=s\d+-rw$/, '=s0');
     }
     return { count: Object.keys(items).length, items };
     ```
   - Download in parallel batches of 10 via `deepx_download_media`, then run ONE single `engine.py finalize` command (`stage -> prompts -> verify-media -> timeline -> preview -> qa --strict -> render -> verify-output`).

---

## 3. Tier-3 Automatic Zero-Manual Fallback (Reference-Locked `image-generator` / Nano Banana)

If BOTH Tier 1 & Tier 2 Google Flow submit paths fail or are unmounted, execute the **EXACT SAME 5-Lock Character Consistency Protocol** through the built-in **`image-generator` (Nano Banana) subagent** (or `meigen` / `gemini-api`):

1. **NEVER dump 6+ scenes into ONE blind text-only `image-generator` call!** That destroys character consistency!
2. **Pass 1 (Lock Masters First)**:
   - Call `image-generator` to create **ONLY** `STYLE_REF_01.jpg` (anchored to `plans/extracted_palette.json`), `CHAR_01.jpg`..`CHAR_NN.jpg` (single full-bleed 3/4 hero portraits referencing `STYLE_REF_01.jpg`), and `LOC_01.jpg`..`LOC_NN.jpg` (empty location plates referencing `STYLE_REF_01.jpg`).
   - Copy them to `media/masters/STYLE_REF_01.jpg`, `media/characters/CHAR_XX.jpg`, `media/environments/LOC_XX.jpg` and visually inspect via `read_file`!
3. **Pass 2A (Wave-1 Pilot — 3–4 shots)**:
   - Invoke `image-generator` instructing it to **edit/condition directly on the exact local master files** (`STYLE_REF_01.jpg`, visible `CHAR_XX.jpg`, visible `LOC_XX.jpg`) + repeat every visible character's exact **`character_dna_fingerprint`** verbatim!
   - Inspect all 3–4 Wave-1 images (`read_file`) and copy the sharpest verified hero beat to `media/masters/ANCHOR_SCENE_01.jpg`.
4. **Pass 2B (Wave-2 Remaining Scenes in `<= 3–4` Micro-Batches)**:
   - Generate remaining scenes in small `<= 3–4` shot batches passing **`[STYLE_REF_01.jpg, visible CHAR_XX.jpg, visible LOC_XX.jpg, ANCHOR_SCENE_01.jpg]`** as visual reference files + verbatim `character_dna_fingerprint`!
5. **Stage & Verify (Lock 4)**:
   - Copy all accepted scenes into `media/clips/001_scene_001.jpg` .. `NNN_scene_NNN.jpg` -> run **`python3 engine.py verify-media --project "<project_dir>"`** -> visually inspect `plans/consistency_contact_sheet.jpg` (`read_file`) -> surgically regenerate ONLY any drifted beat -> finish with full **`engine.py timeline -> qa --strict -> render -> verify-output`**!
