---
name: image-story-director
description: Consistency-proof & ultra-fast image-model-only documentaries, moral stories, and explainers (v3.0.0 — Phone-First Cinema Parity) using Nano Banana 3 -> 2.1 -> Pro -> 2 Lite, pure-PIL palette-extract, Single-Frame Master Portraits, Wave-1 Pilot + Signature-Grouped <=5 Micro-Batches (Agent) / Parallel items[] (Standard), Quantitative Consistency Proof Audit, cinema_story zero-clutter mode, 14 bundled static-bold flat fonts (beat-locked gold captions + CTA pill), sub-pixel crop+lanczos motion with Android Anti-LMK OOM Shield, and Lock-5 verify-output visual proof.
version: 3.0.0
---

# Image Story Director (v3.0.0 — Phone-First Cinema Parity & 5-Lock Consistency Engine)

Read [the full skill](image-story-director/SKILL.md), [the fast workflow](image-story-director/FAST_WORKFLOW.md), and [shared project intake](deepdoc/PROJECT_INTAKE.md) before starting. Reuse existing project answers in `project_state.json`.

Execute the **5-Lock Consistency-Proof Image-Only Pipeline** using **ONLY image models** (`Nano Banana 3` default; Flow auto-cascades `2.1 -> Pro -> 2 Lite` on quota — NEVER video models!):
1. **Lock 1 (`palette-extract` + Single-Frame Portraits)**: Run `engine.py doctor` + `engine.py palette-extract` on any user references (keeping `PALETTE_REF` separate from topic-matched `STYLE_REF_01` if scenery differs!). Generate single-frame full-bleed `CHAR_XX` hero portraits (NEVER 4-panel split grids!) + `LOC_XX` IN PARALLEL (`flow_generate_image { items }`), rename with `flow_rename_media { media_id, title }`, save to `plans/flow_references.json`.
2. **Lock 2 (Wave-1 Pilot)**: Generate 3–4 representative beats -> inspect (`read_file`) -> promote verified hero shot as **`ANCHOR_SCENE_01`**.
3. **Lock 3 (Wave-2 Zero-Bleed Batching)**: Attach `[STYLE_REF_01, CHAR_XX, LOC_XX, ANCHOR_SCENE_01]` via **Signature-Grouped `<= 5` Micro-Batches** in Agent Mode (`engine.py deepx-plan --generation-mode agent`) OR Parallel `flow_generate_image { items }` (up to 24/call) in Standard Mode.
4. **Lock 4 (Consistency Proof Audit)**: Run `engine.py verify-media` (scans `media/clips/` + `media/scenes/` + `media/masters/`, pure-PIL/numpy scoring) -> inspect native-aspect `plans/consistency_contact_sheet.jpg` -> surgically fix ONLY drifted scenes -> render via `engine.py --generation-pipeline image_only --editorial-mode cinema_story` (sub-pixel `yuv444p` crop+lanczos, palette-preserving sunlit motion, 14 bundled static-bold flat fonts, beat-locked gold captions + optional `--cta`, pure-VO `--no-bgm --no-sfx` or `-14 LUFS` BGM/SFX, Android Anti-LMK OOM Shield).
5. **Lock 5 (Post-Render Visual Proof)**: Run `engine.py verify-output` -> inspect `output/qa_frames_strip.jpg` (`read_file`) to confirm crisp bold Devanagari/English captions, A/V sync, `-14 LUFS`, and exact palette fidelity before delivery!
