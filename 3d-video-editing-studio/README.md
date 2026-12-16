# 3D Video Editing Studio (v4.0.0 — Cinema Director & Hand-Inked 2.5D/3D Animated Short Studio)

A complete, universal **2.5D/3D Cinema Video Editing Studio** for Desktop (macOS Apple Metal GPU, Linux, Windows) and Android Phones (Termux) covering **16 official styles**, **8 character rigs**, **34 packed 360° 3D & anime worlds**, **62 animated props** (+ `.glb`), **9 in-world 3D cartoon action FX sprites**, **screen-space World Ink Outlines**, **Hollywood film-director camera keyframes**, **Still-to-Film `depthshot.js`**, **Reference Video Reverse-Engineering (`studio.py watch`)**, **4 unified production engines**, and a **13-Gate Automated Critique QA Agent** (with Gate 13 Zero Empty Space verification).

## What's New in v4.0.0
- **Hand-Inked 2.5D/3D Animated Story Short Engine (`toon_short_3d` — Official Style #1):**
  - **`engine/js/ink-pass.js` (`WorldInkPass`):** Native Three.js screen-space silhouette + 35° normal-crease pure-black `#09070e` ink outline shader that excludes `NOINK` 2D actors/sky/FX while honoring foreground actor depth occlusion.
  - **`engine/js/paint-hd.js`:** Procedural hand-painted Canvas2D textures (`planksHD`, `brickHD`, `stoneHD`, `cobbleHD`, `roofHD`, `grassHD`, `facadeHD`, `waterHD`, `cloudHD`) + two-tone warm-sun vs. cool-indigo cel shader (`celMat`, `toon_day`/`toon_golden`/`toon_storm`).
  - **`engine/js/toon-cast.js` (`rig: "toon2d"`):** 600×1000 variable-width plum-ink 2D bean-head cartoon actors (15 costumes, 20 expressive auto-blinking faces, held props, multiply contact shadows) + **9 in-world 3D comic action FX** (`explosion`, `splash`, `fire`, `smoke`, `burst`, `creak`, `stars`, `notes`, `ring`).
  - **3 Action-Packed Hand-Painted Story Worlds & 4 Physical Action Props:** `pirate_ship` (galleon deck + storm mode), `bridge_town` (1831 European town + live bouncing/collapsing suspension bridge), `memory_alley` (twilight `"MEMORIES BOUGHT & SOLD"` pawnshop), `cannon_3d` (recoiling barrel + glowing hot-shot cannonball), `furnace_3d`, `cauldron_3d`, and `giant_wave_3d`.
  - **Hollywood Film-Director Choreography:** Direct multi-beat `camera.keys` smootherstep glides + anti-freeze `creep` + 7-frame alternating impact flip-kicks (`kick`).
- **Cinema Director & Still-to-Film Toolkit (`cinematic-skills`):** Bundled `engine/js/depthshot.js` WebGL2 depth-parallax renderer + 10 shot-directing reference guides in `references/cinema_director/`.
- **1:1 Reference Video Watcher (`studio.py watch` — `claude-video` + `rea-video`):** Analyzes any local video or URL into automatic scene-cut timestamps, pacing profile, LUFS telemetry, numbered `ref_sheet.jpg`, and `ref_blueprint.json`.

## Quick Start
```bash
python3 studio.py selftest
python3 studio.py styles
python3 studio.py watch reference.mp4 --out ref_study
python3 studio.py autopilot --project projects/demo --style toon_short_3d --aspect 9:16 --provider edge --fast
python3 studio.py critique --project projects/demo --fix --strict
```
