---
name: image-story-director
description: Universal crazy-quality image-model-only stories, Reels, documentaries, and explainers (v3.1.0 — Windows, Android Phone, macOS & Linux) across 14 genres & 10 styles. Enforces mandatory `engine.py` backend (NEVER bespoke `build_reel.py` slideshows!), viral hook `script-audit`, immutable Character DNA Fingerprints + 5-Lock Consistency across Tier-1 `extension_deepx-google-flow`, Tier-2 `deepx-flow` Chrome Bridge, AND Tier-3 Reference-Locked `image-generator` auto-fallback (zero manual pasting!), Beat-Mapped Cinema SFX (28 bundled SFX + 8 genre BGM beds), 14 flat static-bold fonts, sub-pixel crop+lanczos motion, 18-Gate QA & Lock-5 `verify-output`.
version: 3.1.0
---

# Image Story Director (v3.1.0 — Universal Character Consistency, Viral Hook Scripting & Cinema SFX Engine)

Read [the full skill](image-story-director/SKILL.md), [the fast workflow](image-story-director/FAST_WORKFLOW.md), [viral story engine](deepdoc/STORY_ENGINE.md), and [shared project intake](deepdoc/PROJECT_INTAKE.md) before starting. **NEVER write bespoke `build_reel.py` slideshows, NEVER ask the user to manually paste prompts, and NEVER dump 6+ unreferenced scenes into one blind `image-generator` call!**

Execute the **5-Lock Consistency-Proof Image-Only Pipeline** using **ONLY image models** (`Nano Banana 3` default -> `2.1 -> Pro -> 2 Lite`, or Tier-3 Reference-Locked `image-generator` auto-fallback if Flow UI submit sticks twice):
1. **Pre-Flight + Viral Script Gate**: Run `engine.py doctor`, `engine.py palette-extract` on user references (NEVER guess hexes!), and `engine.py script-audit` (`score >= 74`, ZERO cliché openers, `2.0s–2.8s` viral beat rhythm on Shorts — NEVER 5s static slides!).
2. **Lock 1 (Single-Frame Portraits + Character DNA Fingerprints)**: Define immutable `character_dna_fingerprint` for every `CHAR_XX` -> generate SINGLE full-bleed 3/4 hero portraits (NEVER 4-panel split grids!) + empty `LOC_XX` plates FIRST -> inspect (`read_file`) & save locally (`media/masters/`, `media/characters/`, `media/environments/`).
3. **Lock 2 (Wave-1 Pilot)**: Generate 3–4 representative beats attaching `[STYLE_REF_01, CHAR_XX, LOC_XX]` -> inspect (`read_file`) -> promote verified hero shot as **`ANCHOR_SCENE_01`**.
4. **Lock 3 (Wave-2 Zero-Bleed Batching)**: Attach `[STYLE_REF_01, CHAR_XX, LOC_XX, ANCHOR_SCENE_01]` via Signature-Grouped `<= 5` Micro-Batches (Flow Agent), Parallel `items[]` (Flow Standard), OR `<= 3–4` local-file-referenced batches (Tier-3 `image-generator` fallback).
5. **Lock 4 & Lock 5 (Verify + Cinema SFX Render)**: Run `engine.py verify-media` -> inspect `plans/consistency_contact_sheet.jpg` -> fix ONLY drifted beats -> render via `engine.py timeline --sfx-intensity cinema --transition-mode mixed --caption-style cinema_clean` + `engine.py qa --strict` + `engine.py render` + **`engine.py verify-output`** (inspect `output/qa_frames_strip.jpg` via `read_file` before delivering!).
