---
name: image-story-director
description: Create universal crazy-quality stories, Reels, documentaries, and explainers on Windows, Android Phones (Termux/AntiGem Mobile), macOS, and Linux using ONLY AI still-image models (Tier-1 Flow, Tier-2 deepx-flow Chrome Bridge, or Tier-3 Reference-Locked image-generator auto-fallback — zero manual pasting!) with viral hook script-audit, pure-PIL palette-extract, immutable Character DNA Fingerprints + Single-Frame Master Anchors, Wave-1 Pilot + Signature-Grouped <=5 Micro-Batches, Quantitative Consistency Proof Audit, Beat-Mapped Cinema SFX (28 bundled SFX + 8 genre BGM beds), 14 bundled flat static-bold studio fonts, sub-pixel crop+lanczos motion, and Lock-5 verify-output visual proof.
version: 3.1.3
---

# Image Story Director (v3.1.0 — Universal Character Consistency, Viral Scripting & Cinema SFX)

Create a visual story that looks directed by ONE master studio from Scene 1 to the final frame — using **ONLY image generation models** (never call video-generation models). **NEVER bypass `engine.py` with a bespoke `build_reel.py` / `concat.txt` slideshow script, NEVER ask the user to manually paste prompts into Chrome, and NEVER dump 6+ scenes into one blind unreferenced `image-generator` call!** Smooth sub-pixel camera motion, mixed `xfade` transitions, voiceover sync, bold gold captions, Beat-Mapped Cinema SFX (28 bundled SFX), and sidechain BGM (`-14 LUFS`) are rendered deterministically via DeepDoc's `skills/deepdoc/engine.py --generation-pipeline image_only`.

Read [FAST_WORKFLOW.md](FAST_WORKFLOW.md), [STORY_ENGINE.md](../deepdoc/STORY_ENGINE.md), [GOOGLE_FLOW_DEEPX_PIPELINE.md](../deepdoc/GOOGLE_FLOW_DEEPX_PIPELINE.md), and [PROJECT_INTAKE.md](../deepdoc/PROJECT_INTAKE.md) before starting.

---

## 1. Brief, Viral Hook Scripting & Pacing (Anti-Slideshow Rule)

- Read `project_state.json` and supplied files first; ask ONLY missing items in one clean pass and save confirmed choices immediately.
- **Viral Hook & Script Audit Gate**: Draft every script using [STORY_ENGINE.md](../deepdoc/STORY_ENGINE.md)'s 5 scroll-stopper hooks, open-loop re-hooks every 8–12s, and concrete sensory/SFX verbs, then run **`python3 engine.py script-audit --script "<dir>/script.txt" --language <lang> --target-sec <sec>`** (`score >= 74`, ZERO cliché openers!).
- **Smart Image-Only Scene Pacing**:
  - **Short-Form Reels/Shorts (`30s–90s`)**: Default to **`2.2s–2.5s` crisp dynamic beats** (`12–26` visual scenes per reel — NEVER boring 5-second static slides!).
  - **Long-Form Stories/Documentaries (`2–30 min`)**: Default to **`3.0s` clause-synced beats** (`~18–22` scenes/min).
- **Voiceover Authority, Save-Once Private API Key Vault & Background Music Choice**:
  - ALWAYS check `python3 engine.py keys status` (or `doctor`) before asking for ANY voice API key — if already saved in `~/.deepdoc/credentials.json` or env, use it directly without re-asking! When a user provides a key for the first time, save it privately on their device via `python3 engine.py keys set --provider <provider> --key "<key>"` (strictly local `0600`, NEVER stored in `project_state.json`, plugin code, or git!).
  - Ask the user ONCE about **Background Music (BGM) & SFX**: Auto bundled genre BGM + Cinema SFX, their own custom BGM file (`--bgm-audio "<path>"`), SFX-only (`--no-bgm`), or Pure Voiceover (`--no-bgm --no-sfx`).
  - Ingest user audio read-only via `engine.py voice --input-audio <path> --align auto --max-pause-sec 0.32`, OR synthesize via Cartesia (`/tts/sse` native millisecond word timestamps!), ElevenLabs (`/with-timestamps`), Gemini, OpenAI, or `edge-tts` (WebVTT word-level DP — zero Whisper RAM needed on phones!). Internal pauses `>0.32s` tighten cleanly to natural ~0.16s breaths, `visual_storyboard.json` locks beats 1:1 to exact spoken words, and Gate `G19` guarantees zero inter-beat gaps, zero cross-cut caption bleed, and exact A/V frame lock (`av_delta <= 0.05s`).

---

## 2. 3-Tier Zero-Manual-Effort Image Execution (Exact Schemas + Reference-Locked Fallback!)

Execute using the first working tier (full exact payloads in [GOOGLE_FLOW_DEEPX_PIPELINE.md](../deepdoc/GOOGLE_FLOW_DEEPX_PIPELINE.md)):
- **Tier 1 (`extension_deepx-google-flow`)**: `Nano Banana 3` (auto-cascades `2.1 -> Pro -> 2 Lite`). Standard Mode: parallel `flow_generate_image { items: [...] }` up to 24/call; Agent Mode: Signature-Grouped `<= 5` Micro-Batches via `deepx_generate { generation_mode: "agent", media_type: "image" }`. **BANNED ILLEGAL KEYS**: NEVER pass `auto_fallback_model`, `strict_reference_lock`, `start_frame`, or `mode` to `deepx_generate`!
- **Tier 2 (`deepx-flow` Chrome Extension Bridge)**: Exact verified schemas: `deepx_status {}`, `deepx_open_new_project {}`, `deepx_upload_character { file_path, character_name }`, `deepx_generate_character { character_name, prompt }`, `deepx_attach_references_batch { asset_names }`, `deepx_generate_image { prompt, reference_assets }`, `deepx_flow_agent_dispatch { storyboard_text }` (`storyboard_text` REQUIRED!), `deepx_download_media { url, filename }` (BOTH `url` & `filename` REQUIRED!).
- **Tier 3 (Automatic Zero-Manual Fallback)**: If Google Flow UI fails twice with `"generation did not start"` or `"did not submit (still in prompt box)"`, DO NOT ask the user to manually paste prompts! Immediately invoke **`image-generator` (Nano Banana subagent) / `meigen` / `gemini-api`** using **STRICT 2-PASS LOCAL REFERENCE LOCKING**:
  1. Pass 1: Generate & save `STYLE_REF_01.jpg`, single-frame `CHAR_01..N.jpg`, and `LOC_01..N.jpg` FIRST -> inspect (`read_file`).
  2. Pass 2: Generate Wave-1 Pilot (3–4 shots) -> inspect -> save `ANCHOR_SCENE_01.jpg` -> generate Wave-2 in `<= 3–4` shot batches **passing exact local master file paths (`STYLE_REF_01.jpg`, `CHAR_XX.jpg`, `LOC_XX.jpg`, `ANCHOR_SCENE_01.jpg`) as visual reference attachments** + verbatim **`character_dna_fingerprint`** on EVERY prompt!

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

### Lock 3 — Wave-2 Zero-Bleed Generation (Fast `<= 20` Single-Session Flow Agent / `--strict-micro-batch` `<= 5` / Parallel `items[]` Standard Mode)
- Generate ALL remaining scenes re-anchoring to `ANCHOR_SCENE_01`:
  - **Agent Mode (Fast Default)**: Run **`engine.py deepx-plan --generation-mode agent --agent-batch-size 20`** inside the SAME Flow Agent chat session passing `"character_names": []` and `"auto_download": false` (eliminates 180s `account_circle` modal hang!) + 1-shot `=s0` 2K URL harvest. Pass `--strict-micro-batch` when you specifically need `<= 5` per-signature micro-batches.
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

## 4. End-to-End Video Assembly (Android Phone & Desktop), 19-Gate QA & Fast Render

Once `verify-media` passes and `consistency_contact_sheet.jpg` is visually approved, assemble the broadcast master directly with DeepDoc's native `image_only` engine (**ZERO bespoke `render_*.py` scripts needed!**). DeepDoc automatically detects Android phones (`python3 engine.py doctor`), loads its **14 bundled flat static-bold studio fonts** (`NotoSansDevanagari-Bold`, `Baloo2-Bold`, `Manrope-Bold`, `Montserrat-Bold`, `Khand-Bold`, `Kalam-Bold`, `PlayfairDisplay-Bold`, `Lora-Bold`, `SpaceMono-Bold`) + **bundled BGM/SFX kit** (or pure-VO `--no-bgm --no-sfx`), preserves exact sunlit/custom palettes (`--preserve-palette` / `cinema_story`), and uses ultra-fast sub-pixel `yuv444p` crop+lanczos motion with the **Android Anti-LMK OOM Shield** (`1–2` workers, `1.35x` oversample, `xfade_chunk_max=5`, OOM auto-retry) for pixel-identical 1080p Sparrow/Train quality on phones AND Macs:

```bash
# 0. Phone/Windows/Desktop readiness + deterministic reference palette extraction + Viral Script Audit
python3 engine.py doctor
python3 engine.py palette-extract --images "<dir>/references/"* --output "<dir>/plans/extracted_palette.json"
python3 engine.py script-audit --script "<dir>/script.txt" --language "<lang>" --target-sec 45

# 1. Script & Storyboard (14 universal genres + 10 visual styles + 2.2s–2.5s viral beat pacing!)
python3 engine.py script --project "<dir>" --script "<dir>/script.txt" \
  --niche auto --style sunlit_2d_illustrated --editorial-mode auto \
  --generation-pipeline image_only --scene-gap 2.5 --video-ratio 0.0 --preserve-palette \
  --custom-palette "<custom_palette_cli>" --language "<lang>" --aspect "<9:16|16:9>" \
  --vo-words "<dir>/plans/vo_words.json"

# 2. Author plans/visual_storyboard.json (with optional per-beat sfx_cue!) -> compile prompts & 2-Wave DeepX plan
python3 engine.py prompts --project "<dir>" --storyboard "<dir>/plans/visual_storyboard.json"
python3 engine.py deepx-plan --project "<dir>" --generation-mode "<agent|standard>" --agent-batch-size 20

# 3. After Lock 1–3 image generation (Tier 1 Flow / Tier 2 deepx-flow / Tier 3 Ref-Locked Fallback), run 1-COMMAND FINALIZE:
#    (Stages downloads -> prompts -> Lock-4 verify-media -> timeline -> preview -> 18-Gate strict QA -> render -> Lock-5 verify-output!)
python3 engine.py finalize --project "<dir>" --downloads-dir "<downloads_dir>" \
  --preset 1080p --caption-style cinema_clean --transition-mode mixed --sfx-intensity cinema --preserve-palette --cta "Subscribe @handle"
# -> Visually inspect plans/consistency_contact_sheet.jpg AND output/qa_frames_strip.jpg via read_file!
```

Report the exact Consistency Coherence Score (`plans/consistency_report.json`) AND Lock-5 Render Verification summary (`output/render_verification.json`) alongside the rendered video!
