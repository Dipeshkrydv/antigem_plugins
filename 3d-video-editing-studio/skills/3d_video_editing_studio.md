---
name: 3d-video-editing-studio
description: Master index for Universal Omni-Style 3D Video Editing Studio v2.0 (13 3D styles, 6 rigs, 22 worlds, 15 boom cameras, 4 unified engines, 12-Gate Critique QA).
version: 2.0.0
---

# 3D Video Editing Studio (v2.0.0)

Read `../SKILL.md`, `../STYLES.md`, and `../references/style_conversion_bible.md` before directing a project.

- **13 Styles:** `stickman_3d`, `vox_3d`, `box_3d`, `sticker_3d`, `puppet_3d`, `doodle_3d`, `noir_3d`, `arcade_3d`, `blocky_story`, `mythology_3d`, `kinetic_3d`, `clinic_explainer`, `survival_3d`.
- **4 Engines:** `code_3d` (Three.js + Mobile Software 3D), `ai_image` (`deepdoc`), `ai_video_flow` (`deepx-google-flow`), `hybrid_3d` (Blender/Sculta `.glb`).
- **Critique Loop:** Always run `python3 studio.py preview` + visually inspect `build/preview/sheet.jpg` + `python3 studio.py critique --fix` before final delivery.
