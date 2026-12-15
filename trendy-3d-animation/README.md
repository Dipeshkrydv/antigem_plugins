# Trendy 3D Animation (v1.3.0 — Mobile Eco-Friendly & Zero-Dependency Android + Desktop AntiGem Plugin)

A complete, universal **2.5D/3D Cinema Director Studio** built for **1,000,000+ creators across Android Phones (2–4 GB RAM Termux / AntiGem Mobile), Windows, macOS, and Linux** — with **~50% smaller download (~5.5 MB ZIP), `<55 MB` peak RAM, Battery/Thermal `--eco` mode (`h264_mediacodec` live HW probe + `os.nice(10)` + thermal pacing + auto scratch cleanup + `studio.py clean`), ZERO `numpy`, ZERO Chrome, ZERO Node.js, ZERO `npm install`, ZERO API keys required**, and **ZERO flat box style**. Automatically scales from **Tier 1 Desktop GPU WebGL2 + `WorldInkPass`** down to **Tier 2 Phone-First Pure-Python 2.5D/3D Cinema Engine (<55 MB RAM)** + a **5-Tier Offline-Safe Voiceover Waterfall**.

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
python3 studio.py doctor
python3 studio.py selftest
python3 studio.py styles
python3 studio.py watch reference.mp4 --out ref_study
python3 studio.py autopilot --project projects/demo --style toon_short_3d --aspect 9:16 --provider edge --fast
python3 studio.py autopilot --project projects/demo --style toon_short_3d --aspect 9:16 --eco --clean
python3 studio.py critique --project projects/demo --fix --strict
python3 studio.py clean --project projects/demo
```
