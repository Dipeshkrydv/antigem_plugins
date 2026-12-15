---
name: image-story-director
description: Consistency-proof & ultra-fast image-model-only documentaries, moral stories, and explainers (v2.1.0 — Android Phone & Desktop Universal) using Nano Banana 3 -> 2.1 -> Pro -> 2 Lite, Single-Frame Master Portraits, 2-Wave Pilot + Parallel ANCHOR_SCENE_01 Reinjection, Quantitative Consistency Proof Contact Sheet Audit, 14 bundled flat studio fonts + BGM/SFX kit, and DeepDoc Android Anti-LMK / Hardware Smooth V-Zoom video assembly.
version: 2.1.0
---

# Image Story Director (v2.1.0 — Android & Desktop Consistency-Proof Engine)

Read [the full skill](image-story-director/SKILL.md), [the fast workflow](image-story-director/FAST_WORKFLOW.md), and [shared project intake](deepdoc/PROJECT_INTAKE.md) before starting. Reuse existing project answers in `project_state.json`.

Execute the **4-Lock Consistency-Proof Image-Only Pipeline** using **ONLY image models** (`Nano Banana 3` default; Flow auto-cascades `2.1 -> Pro -> 2 Lite` on quota — NEVER video models!):
1. **Lock 1**: Single-frame full-bleed `CHAR_XX` hero portraits (NEVER 4-panel split grids!) + `STYLE_REF_01` + `LOC_XX` generated IN PARALLEL (`flow_generate_image { items }`), renamed with `flow_rename_media { media_id, title }`, saved to `plans/flow_references.json`.
2. **Lock 2**: **Wave-1 Pilot (3–4 shots)** -> inspect (`read_file`) -> promote verified hero shot as **`ANCHOR_SCENE_01`**.
3. **Lock 3**: **Wave-2 Full Parallel Wave** attaching `[STYLE_REF_01, CHAR_XX, LOC_XX, ANCHOR_SCENE_01]` (`flow_generate_image { items }` up to 24/call in Standard Mode, or `<=12`/part in Agent Mode with `hero_references` + `references` + `wait_seconds: 45`).
4. **Lock 4**: Quantitative Consistency Proof (`engine.py verify-media` -> native-aspect `plans/consistency_contact_sheet.jpg` + `plans/consistency_report.json`) -> surgically fix ONLY drifted scenes -> assemble & render via `engine.py --generation-pipeline image_only` (14 bundled flat studio fonts + BGM/SFX kit, Smooth V-Zoom, mixed `xfade`, auto-placed overlays, warm gold captions, `-14 LUFS`, Android Anti-LMK Shield & VideoToolbox/MediaCodec/ARM64 NEON encoding).
