---
name: image-story-director
description: Create consistency-proof documentaries, moral stories, and short or long narratives on BOTH Android Phones (Termux/AntiGem Mobile) and Desktop using ONLY AI still-image models (Nano Banana 3 -> 2.1 -> Pro -> 2 Lite) with pure-PIL palette-extract, Single-Frame Master Anchors, Wave-1 Pilot + Signature-Grouped <=5 Micro-Batches (Agent) / Parallel items[] (Standard), Quantitative Consistency Proof Audit, cinema_story zero-clutter mode, 14 bundled flat static-bold studio fonts (beat-locked gold captions + CTA pill), sub-pixel crop+lanczos motion with Android Anti-LMK OOM Shield, and Lock-5 verify-output visual proof.
version: 3.0.0
---

# Image Story Director (v3.0.0 — Phone-First Cinema Parity & 5-Lock Consistency-Proof)

Create a visual story that looks shot by ONE artist / ONE camera lens from Scene 1 to the final frame — using **ONLY image generation models** (never call video-generation models). Smooth camera motion (sub-pixel V-Zoom, pans, mixed `xfade` transitions), voiceover sync, captions, and sound design are rendered deterministically in post via DeepDoc's `engine.py --generation-pipeline image_only` hardware-accelerated pipeline.

Read [FAST_WORKFLOW.md](FAST_WORKFLOW.md) and [PROJECT_INTAKE.md](../deepdoc/PROJECT_INTAKE.md) before starting. Optimize speed through **parallel batching, hardware rendering, and reusing accepted anchors** — NEVER by skipping reference locking or visual inspection!

---

## 1. Brief, Pacing & Source of Truth

- Read `project_state.json` and supplied files first; ask ONLY missing items in one clean pass and save confirmed choices immediately.
- **Smart Image-Only Scene Pacing (Anti-Drift & Anti-Flicker Rule)**:
  - Default to **`3.0s` clause-synced scenes** (`~18–22` consistent scenes per minute — crisp pacing where viewers absorb character emotion & artwork cleanly while keeping generation blazing fast).
  - Support `2.0s`, `2.5s`, `3.5s`, `4.0s`, `4.5s`, or `0.5s–1.5s` ONLY when the user explicitly requests a rapid-fire montage.
- **Voiceover Authority**: If user audio is supplied (read-only! never modify/move original files), align exact words via `engine.py voice --input-audio <path> --align match`. If Google AI Studio VO is requested, format via `engine.py aistudio-script` (separate `[Style instructions field]` + clean `[Script / Text field]` using ONLY `<short pause>`, `<breath>`, `<sigh>`, ZERO `[square brackets]`).

---

## 2. Schema-Exact Image-Only Google Flow Tools (Zero Validation Errors!)

Execute Google Flow calls via **`extension_deepx-google-flow` MCP** using ONLY verified schema parameters:
- **Default Model**: `Nano Banana 3` (Google Flow automatically cascades `Nano Banana 3 -> Nano Banana 2.1 -> Nano Banana Pro -> Nano Banana 2 Lite` on quota).
- **STRICTLY BANNED ILLEGAL KEYS**: NEVER pass `auto_fallback_model`, `strict_reference_lock`, `start_frame`, or `mode` to `deepx_generate` (schema enforces `"additionalProperties": false`!).
- **Recommended Mode for Maximum Image-Only Consistency + Crazy Speed**:
  - **Standard Mode (`flow_generate_image { items: [...] }`)**: Fastest AND tightest per-scene lock! Passes up to **24 scenes in ONE parallel call** where **EACH item** carries its OWN exact `references: [STYLE_REF_01_ID, CHAR_XX_ID, LOC_XX_ID, ANCHOR_SCENE_01_ID]`, finishing 15–24 scenes in ~30–45 seconds! Poll via `flow_get_job { job_ids: [...], wait_seconds: 45 }`.
  - **Agent Mode (`deepx_generate { generation_mode: "agent", media_type: "image" }`)**: Sync `flow_agent_set_instructions` + `flow_agent_configure` ONCE -> dispatch Wave-2 in **STRICT SIGNATURE-GROUPED `<= 5`-SHOT MICRO-BATCHES** (`Batch A`, `Batch B`, `Batch C1/C2`... generated automatically by `engine.py deepx-plan --generation-mode agent`) with `hero_references`, `references`, `character_names`, `download_concurrency: 12`, `wait_seconds: 45` (**ZERO character bleed, ZERO location bleed, ZERO Agent fatigue!**). Poll via `deepx_job_status { job_id, wait_seconds: 45 }`.
  - If Standard Mode ever hits Google `unusual activity` / `captcha`, automatically switch blocked items to Agent Mode while preserving ALL `references` and `hero_references`.

---

## 3. The 5-Lock Consistency-Proof Architecture (NEVER SKIP ANY LOCK!)

Why do ordinary image-only AI stories look inconsistent (changing faces, shifting clothes, drifting color palettes, unrelated scenery bleeding in, or leaking split-grids)? Because they rely on text descriptions alone, mix 15+ characters/locations into one giant batch, or pass 4-panel collages. Enforce ALL FIVE locks:

### Lock 1 — `palette-extract` + Single-Frame Master Anchors (`STYLE_REF_01`, `CHAR_XX`, `LOC_XX`, `PROP_XX`)
1. Run `python3 engine.py doctor` first on any fresh phone or machine. If the user supplies references, preserve them in `references/`, run **`python3 engine.py palette-extract --images references/*.jpg --output plans/extracted_palette.json`** (pure Pillow, works identically on Android phones & Macs!), and write `plans/reference_analysis.md`. Keep `PALETTE_REF` separate from topic-matched `STYLE_REF_01` when reference photos depict a DIFFERENT world (e.g., village references for a city train story) so unrelated scenery NEVER leaks!
2. Upload supplied reference images in ONE call (`flow_upload_media { file_paths: [...], project_id }`) and rename each with `flow_rename_media { media_id, title: "STYLE_REF_01" }`.
3. Generate ALL missing `CHAR_01..N`, `LOC_01..N`, and key `PROP_01..N` masters **IN PARALLEL in ONE `flow_generate_image { items: [...] }` call (~25s total)** referencing `STYLE_REF_01`:
   - **CRITICAL SINGLE-FRAME PORTRAIT LAW**: Every `CHAR_XX` master MUST be a **SINGLE clean full-bleed 3/4 medium-close hero portrait** showing clear face, hair, age, and exact wardrobe (`"STRICTLY single continuous portrait frame — NEVER 4-panel turnaround collage, NEVER split screen"`). Never generate multi-panel turnaround sheets — they leak grid seams into downstream scenes!
   - Every `LOC_XX` master is an empty establishing plate (`NO people`).
   - Every recurring hero object/animal/plant (`PROP_01`, e.g., terracotta matka, golden seed, antique watch) gets its own clean reference master if it appears in `>= 3` scenes.
4. Visually inspect every master (`read_file`), rename each in Flow (`flow_rename_media { media_id, title }`), save copies under `media/characters/` & `media/environments/`, and write ALL real `media_id`s into **`plans/flow_references.json`**.

### Lock 2 — Wave-1 Pilot Anchor Gate (3–4 Representative Shots First)
1. Before generating the whole film, generate **Wave 1 (3–4 representative shots)**:
   - Beat 1 (opening establishing world shot)
   - First close/medium shot of `CHAR_01`
   - Primary secondary location or `CHAR_02` / `PROP_01` shot
2. **Visually inspect ALL Wave-1 images (`read_file`)** side-by-side against `STYLE_REF_01` and `CHAR_01`:
   - Verify exact face, hair, age, wardrobe colors, art medium/photo lens, and color temperature match 100%.
   - If any Wave-1 shot drifts, fix its prompt/references immediately BEFORE spending time on Wave 2!
3. Promote the cleanest, sharpest verified Wave-1 hero shot (showing `CHAR_01` in-world) as **`ANCHOR_SCENE_01`** (`flow_rename_media { media_id, title: "ANCHOR_SCENE_01" }`) and record its ID in `plans/flow_references.json`!

### Lock 3 — Wave-2 Zero-Bleed Generation (`<= 5` Signature-Grouped Micro-Batches in Agent Mode / Parallel `items[]` in Standard Mode)
- Generate ALL remaining scenes re-anchoring to `ANCHOR_SCENE_01`:
  - **Agent Mode**: Use the exact **Signature-Grouped `<= 5`-shot Micro-Batches** (`Batch A`, `Batch B`, `Batch C1/C2`...) produced by `engine.py deepx-plan --generation-mode agent` so every Agent call shares ONE exact `(STYLE_REF_01, CHAR_XX, LOC_XX, ANCHOR_SCENE_01)` reference signature — eliminating character bleed, location bleed, and Agent context drift!
  - **Standard Mode**: Parallel `flow_generate_image { items: [...] }` up to 24/call with exact per-item `references`.
  - **Mandatory Per-Scene Reference Stack**: Attach **`[STYLE_REF_01, ...visible CHAR_XX, visible LOC_XX, ANCHOR_SCENE_01]`** (plus visible `PROP_XX`, up to 6 refs in Nano Banana 3). Never attach an unrelated character face to an object/landscape-only scene, and NEVER drop `STYLE_REF_01` or `ANCHOR_SCENE_01`!
  - **Frozen Single-Moment Still Prompt Contract**: Every still prompt describes **ONE frozen photographic/illustrated frame** (NOT a 0s->end multi-step video sequence!), front-loading:
    1. Exact zero-padded beat tag (`#004_scene_004`) + visible frozen moment, expression, gesture, and prop state (`state_in -> visible moment`),
    2. Compact repeated character identity & exact wardrobe anchor (`@CHAR_01 (exact face, white-grey mustache, faded off-white kurta, checkered gamcha...)`),
    3. Location & lighting continuity (`Setting @LOC_01... Match lighting, lens, and color palette of @STYLE_REF_01 and @ANCHOR_SCENE_01`),
    4. Exact lens, shot size, depth layers, and uncluttered caption-safe lower third,
    5. Style-appropriate negative guard (`STRICTLY NO text, NO watermarks, NEVER split screen, NEVER multi-panel collage` + anti-photorealism for 2D OR anti-cartoon/CGI for photorealistic styles!).

### Lock 4 — Quantitative Consistency Proof Audit (`verify-media` + Surgical Fix)
1. Stage all accepted stills into `media/clips/001_scene_001.png` (or `media/scenes/001_scene_001.jpg` — BOTH folders and `.png`/`.jpg`/`.webp` are natively supported!).
2. Run **`python3 engine.py verify-media --project "<project_dir>"`**:
   - Verifies zero missing, corrupt (`<2KB`), or accidentally duplicated files across `media/clips/` & `media/scenes/`.
   - Generates a **native-aspect (`9:16` vertical OR `16:9` widescreen — zero cropped faces!)** **`plans/consistency_contact_sheet.jpg`** showing Row 1 Masters directly above every beat with `OK 94%` / `DRIFT 58%` badges.
   - Writes **`plans/consistency_report.json`** with quantitative Palette/Luminance Coherence Score (`0–100%`, works with numpy OR pure-Pillow fallback on minimal Android phones!) and automatic **Split-Grid Collage Leak Detector**.
3. **Visually inspect `plans/consistency_contact_sheet.jpg` (`read_file`)** comparing Row 1 Masters against Beat 1, mid-story beats, and the final beat.
4. **Surgical Regeneration ONLY**: Regenerate ONLY beats that failed visual inspection or were flagged (`coherence < 62%` or `split_panel_collage_suspect`) using the exact same source masters (`STYLE_REF_01`, `CHAR_XX`, `LOC_XX`, `ANCHOR_SCENE_01`) with a targeted fix note. Stop after 2–3 retries on any stubborn beat and report transparently.

### Lock 5 — Post-Render Broadcast & Visual Proof (`verify-output`)
- Immediately after `engine.py render`, run **`python3 engine.py verify-output --project "<project_dir>" --frames 6`**.
- Verifies `ffprobe` codec/W×H/fps/A-V sync (`<= 0.40s`), `ebur128` loudness (`-14 LUFS`), `blackdetect`, and renders **`output/qa_frames_strip.jpg`** — inspect with `read_file` to confirm crisp bold Devanagari/English subtitles, zero bleed across scene cuts, Shorts safe zone, exact sunlit/custom palette, and optional CTA pill before delivering!

---

## 4. End-to-End Video Assembly (Android Phone & Desktop), 18-Gate QA & Fast Render

Once `verify-media` passes and `consistency_contact_sheet.jpg` is visually approved, assemble the broadcast master directly with DeepDoc's native `image_only` engine (**ZERO bespoke `render_*.py` scripts needed!**). DeepDoc automatically detects Android phones (`python3 engine.py doctor`), loads its **14 bundled flat static-bold studio fonts** (`NotoSansDevanagari-Bold`, `Baloo2-Bold`, `Manrope-Bold`, `Montserrat-Bold`, `Khand-Bold`, `Kalam-Bold`, `PlayfairDisplay-Bold`, `Lora-Bold`, `SpaceMono-Bold`) + **bundled BGM/SFX kit** (or pure-VO `--no-bgm --no-sfx`), preserves exact sunlit/custom palettes (`--preserve-palette` / `cinema_story`), and uses ultra-fast sub-pixel `yuv444p` crop+lanczos motion with the **Android Anti-LMK OOM Shield** (`1–2` workers, `1.35x` oversample, `xfade_chunk_max=5`, OOM auto-retry) for pixel-identical 1080p Sparrow/Train quality on phones AND Macs:

```bash
# 0. Phone/Desktop readiness + deterministic reference palette extraction
python3 engine.py doctor
python3 engine.py palette-extract --images "<dir>/references/"*.jpg --output "<dir>/plans/extracted_palette.json"

# 1. Script & Storyboard (image_only + cinema_story + sunlit_2d_illustrated + optional vo_beat_sync.json)
python3 engine.py script --project "<dir>" --script "<dir>/script.txt" \
  --niche moral_story --style sunlit_2d_illustrated --editorial-mode cinema_story \
  --generation-pipeline image_only --scene-gap 2.5 --video-ratio 0.0 --preserve-palette \
  --custom-palette "<custom_palette_cli>" --language "<lang>" --aspect "<9:16|16:9>" \
  --vo-words "<dir>/plans/vo_words.json"

# 2. Author plans/visual_storyboard.json -> compile prompts & 2-Wave Signature-Grouped DeepX plan
python3 engine.py prompts --project "<dir>" --storyboard "<dir>/plans/visual_storyboard.json"
python3 engine.py deepx-plan --project "<dir>" --generation-mode "<agent|standard>"

# 3. After Lock 1–3 image generation, run Lock 4 Consistency Proof Audit:
python3 engine.py verify-media --project "<dir>"

# 4. Build Master Timeline (sub-pixel crop+lanczos, mixed xfade, beat-locked bold gold captions, optional CTA & pure-VO flags)
python3 engine.py timeline --project "<dir>" --preset 1080p \
  --caption-style cinema_clean --transition-mode mixed --cta "Subscribe @handle"
python3 engine.py preview --project "<dir>"

# 5. Run Style-Aware 18-Gate Strict QA (18/18 PASS!)
python3 engine.py qa --project "<dir>" --strict

# 6. Hardware-Accelerated / Android-Shield Parallel 30fps Render
python3 engine.py render --project "<dir>" --backend ffmpeg

# 7. Lock 5 Post-Render Broadcast & Visual Proof (inspect output/qa_frames_strip.jpg via read_file!)
python3 engine.py verify-output --project "<dir>" --frames 6
```

Report the exact Consistency Coherence Score (`plans/consistency_report.json`) AND Lock-5 Render Verification summary (`output/render_verification.json`) alongside the rendered video!
