# Trendy 3D Animation (v1.0.0 — AntiGem Plugin)

A complete, universal **Cinema Director & Hand-Inked 2.5D/3D Animated Short Studio** plugin for **AntiGem** (Desktop macOS/Linux/Windows & Android Termux) covering **16 official 3D/2.5D styles**, **8 character rigs**, **34 packed 360° 3D & painterly anime worlds** (Zero Empty Space), **62 animated props** (+ `.glb` loader), **9 in-world 3D cartoon action FX sprites**, **screen-space World Ink Outlines**, **Hollywood film-director `camera.keys`**, **7-frame impact flip-kicks**, **Still-to-Film `depthshot.js`**, **1:1 Reference Video Watcher (`studio.py watch`)**, **4 unified production engines**, and a **13-Gate Automated Critique QA Agent**.

## Highlights
- **Hand-Inked 2.5D/3D Animated Story Short Engine (`toon_short_3d`):**
  - `engine/js/ink-pass.js` (`WorldInkPass`): Pure-black `#09070e` screen-space silhouette + 35° normal-crease outline shader excluding `NOINK` 2D actors/sky/FX while honoring foreground occlusion.
  - `engine/js/paint-hd.js`: Procedural hand-painted Canvas2D textures (`planksHD`, `brickHD`, `stoneHD`, `cobbleHD`, `roofHD`, `grassHD`, `facadeHD`, `waterHD`, `cloudHD`) + two-tone warm-sun vs. cool-indigo cel shading (`toon_day`, `toon_golden`, `toon_storm`).
  - `engine/js/toon-cast.js` (`rig: "toon2d"`): Expressive 600×1000 variable-width plum-ink 2D bean-head actors (15 story costumes, 20 auto-blinking faces, held props, multiply contact shadows) + 9 in-world 3D action FX (`explosion`, `splash`, `fire`, `smoke`, `burst`, `creak`, `stars`, `notes`, `ring`).
  - Action Worlds & Props: `pirate_ship` (+ storm mode), `bridge_town` (1831 European town + live bouncing/collapsing suspension bridge), `memory_alley` (`"MEMORIES BOUGHT & SOLD"` pawnshop), `cannon_3d`, `furnace_3d`, `cauldron_3d`, `giant_wave_3d`.
- **Competitor-Grade Universal 3D Worlds (Zero Roblox Bias, Zero Empty Space):**
  - `anatomy_3d` (X-Ray glowing organs & pulsing `heart_3d` inside `anatomy_tunnel`), `psychology_3d` (`mind_chamber` neural cortex dome), `documentary_3d` (`fern_diorama` topographic map & trajectories), `movie_explain_3d` (`movie_set_3d` rain-slick cinema plaza), `anime_3d` (live GPU-native `codeframes-anime-scenes`), `mythology_3d`, `stickman_3d`, `puppet_3d`, `sticker_3d`, `vox_3d`, `doodle_3d`, `noir_3d`, `arcade_3d`, `survival_3d`, `blocky_story`.
- **Cinema Director & Reference Reverse-Engineering:**
  - Bundled `engine/js/depthshot.js` (Still-to-Film WebGL2 2.5D parallax renderer) + 10 camera/finishing guides in `references/cinema_director/`.
  - `python3 studio.py watch <video_or_url> --out ref_study` extracts scene cuts, pacing profile, LUFS telemetry, numbered `ref_sheet.jpg`, and `ref_blueprint.json`.

## Quick Start
```bash
python3 studio.py selftest
python3 studio.py styles
python3 studio.py watch reference.mp4 --out ref_study
python3 studio.py autopilot --project projects/demo --style toon_short_3d --aspect 9:16 --provider edge --fast
python3 studio.py critique --project projects/demo --fix --strict
```
