# Fast Production & Selective Revisions (Image-Only v3.1.0 — Windows, Phone & Desktop)

Use one `project_state.json` per project alongside DeepDoc's `plans/extracted_palette.json`, `plans/flow_references.json`, `plans/consistency_report.json`, and `output/render_verification.json`. Never bypass `engine.py`, never ask the user to manually paste prompts, and never waste time re-running unchanged stages!

---

## 1. Crazy-Fast Speed Rules (Without Sacrificing 1% of Consistency)

1. **Parallel Pass 1B**: Extract exact palette hexes via `engine.py palette-extract` -> generate ALL `CHAR_XX` single-frame portraits and `LOC_XX` plates in **ONE parallel `flow_generate_image { items: [...] }` call** (~25 seconds total instead of 3–5 minutes!).
2. **2-Wave Zero-Bleed Scene Generation**:
   - **Wave 1 (Pilot — 3–4 shots)**: Generate Beat 1 + primary character/location beats in ONE call -> inspect (`read_file`) -> promote verified hero shot as **`ANCHOR_SCENE_01`**.
   - **Wave 2 (Fast Single-Session Remaining Wave)**:
     - *Agent Mode (Fast Default)*: **`engine.py deepx-plan --generation-mode agent --agent-batch-size 20`** runs up to 20 scenes in ONE Flow Agent chat call passing `"character_names": []` and `"auto_download": false` (zero 180s modal hangs!) + 1-shot `=s0` 2K URL harvest (or opt-in `--strict-micro-batch` for `<= 5` per-signature micro-batches).
     - *Standard Mode*: ONE parallel **`flow_generate_image { items: [...] }`** call per 24 scenes (each item attaching its exact `[STYLE_REF_01_ID, CHAR_XX_ID, LOC_XX_ID, ANCHOR_SCENE_01_ID]`) with `wait_seconds: 45`!
     - *Tier-3 Auto-Fallback (`image-generator`)*: If Flow UI submit fails twice, generate Pass-1 masters FIRST -> inspect -> pass exact local master file paths (`STYLE_REF_01.jpg`, `CHAR_XX.jpg`, `LOC_XX.jpg`, `ANCHOR_SCENE_01.jpg`) + verbatim `character_dna_fingerprint` in `<= 3–4` shot batches (NEVER 6+ scenes in one blind unreferenced call!).
   - **1-Command Finalize**: After downloading, run ONE command **`python3 engine.py finalize --project "<dir>" --downloads-dir "<dl_dir>" --preset 1080p --caption-style cinema_clean --transition-mode mixed --sfx-intensity cinema`** (~25s Desktop / ~90s Android) to run `stage -> prompts -> verify-media -> timeline -> preview -> qa --strict -> render -> verify-output`!
3. **Never Re-Analyze or Re-Generate Accepted Work**:
   - Keep Wave-1 accepted images as final scene assets (`media/clips/001_scene_001.png` or `media/scenes/001_scene_001.jpg`) — never treat Wave 1 as throwaway tests!
   - Re-use cached FFmpeg rendered segments (`--resume` is ON by default in `engine.py render`) with ultra-fast sub-pixel `yuv444p` crop+lanczos motion & hardware-accelerated **`h264_videotoolbox` / `h264_mediacodec` / ARM64 NEON `libx264`**!
   - Check existing `job_id` before retrying after any timeout so slow requests never create duplicate generations.

---

## 2. Separate Identity from Mutable Story State

- An entity's **`identity`** stores permanent traits (face structure, age, hair, base wardrobe) and its single-frame master `media_id` (`CHAR_01`).
- Its **`state_in` / `state_out`** per scene tracks mutable story events (wet clothes, held clay pot, seed sprouting, day -> dusk). Never mutate the base `CHAR_01` identity anchor for a temporary scene state!
- Always anchor every beat back to the **original source masters (`STYLE_REF_01`, `CHAR_XX`, `LOC_XX`) + verified `ANCHOR_SCENE_01`**, NOT blindly chaining beat N-1 -> beat N -> beat N+1 (which accumulates visual drift!).

---

## 3. Selective Revision Matrix (Regenerate ONLY What Changed!)

| What Changed | Work to Repeat |
| :--- | :--- |
| Captions, font/color, BGM, SFX, export bitrate | Re-run `engine.py timeline` + `engine.py render` ONLY (keep 100% of artwork!) |
| Voiceover audio or timing | Re-run `engine.py voice --input-audio ...` -> `timeline` -> `render` (retain matching stills) |
| One scene's pose, action, or consistency drift | Regenerate ONLY that scene with `[STYLE_REF_01, CHAR_XX, LOC_XX, ANCHOR_SCENE_01]`, overwrite its clip, re-run `verify-media` + `render` (FFmpeg segment cache reuses all untouched beats!) |
| Character identity / master portrait | Regenerate `CHAR_XX` master + ONLY scenes where `CHAR_XX` appears; leave other scenes intact |
| Global style or color palette | Re-lock `STYLE_REF_01` -> Wave-1 Pilot -> Wave-2 scenes |

---

## 4. Consistency Proof Checkpoints

1. **Checkpoint 1 (Pass 1B)**: Inspect `STYLE_REF_01`, `CHAR_XX` (confirm single full-bleed portrait, ZERO 4-panel grid!), and `LOC_XX` via `read_file`. Save real IDs in `plans/flow_references.json`.
2. **Checkpoint 2 (Wave 1 Pilot)**: Inspect all 3–4 pilot beats via `read_file` against Pass-1 masters. Rename best hero shot to `ANCHOR_SCENE_01`.
3. **Checkpoint 3 (Full Sequence Audit)**: Run `python3 engine.py verify-media --project "<dir>"` -> inspect native-aspect `plans/consistency_contact_sheet.jpg` (`read_file`) AND check `plans/consistency_report.json` (`overall_coherence_score >= 70%`, `flagged_count == 0`). Surgically regenerate ONLY flagged beats (max 2–3 retries per scene).
4. **Checkpoint 4 (Final Master — Lock 5)**: Run `engine.py qa --strict` (18/18 PASS) -> `engine.py render` -> **`python3 engine.py verify-output --project "<dir>" --frames 6`** -> inspect `output/qa_frames_strip.jpg` (`read_file`) to confirm bold Devanagari/English captions, A/V sync, `-14 LUFS`, and exact palette fidelity!
