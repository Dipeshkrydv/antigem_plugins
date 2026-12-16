# Style Conversion & Boom Choreography Bible (v2.0.0)

## 1. Complete 2D -> 3D Style Conversion Matrix
Every style from `2d-video-editing-studio` has been elevated into true 3D spatial staging, PBR lighting, articulated 3D character rigs, and boom camera grammar:

| 2D Source Style | Upgraded 3D Style ID | 3D World Set(s) | 3D Rig | Lighting Mood | Signature 3D Translation |
|---|---|---|---|---|---|
| `stickman_hybrid` | `stickman_3d` | `stickman_cliff`, `city`, `street` | `stickman` | `day` / `sunset` | Thick-ink BackSide-outlined white head & stick limbs in colorful hoodie inside richly lit misty 3D cliffs & streets |
| `vox_documentary` | `vox_3d` | `vox_diorama` | `sticker` | `editorial` | Physical 3D pop-up paper cutouts casting real directional shadows on graph-paper floor + giant 3D numerals & matte orbs |
| `box` | `box_3d` | `box_studio` | `blocky` | `studio_dark` | Reflective obsidian dot-grid studio + glowing indigo/gold architectural light ribs + floating smoked-glass 3D Bento cards |
| `sticker` | `sticker_3d` | `sticker_mat` | `sticker` | `editorial` | Thick extruded glossy white-rim vinyl die-cut characters & 3D comic word badges (`BOOM!`, `GOOD!`, `CRASH!`) on teal cutting mat |
| *(New Requested)* | `puppet_3d` | `puppet_stage` | `puppet` | `day` / `sunset` | Tactile plush felt/clay puppets with bulbous noses & stitched collars on miniature wooden velvet-curtain theater stage |
| `doodle` | `doodle_3d` | `sketchbook_3d` | `stickman` | `editorial` | Giant open 3D spiral-bound sketchbook on warm `#F8F6EF` paper with oversized red/yellow/blue wax crayons |
| `suspense_crime` | `noir_3d` | `noir_loft`, `street`, `office` | `blocky` | `noir` | Wet asphalt reflections, volumetric overhead spotlight cone, Venetian blinds, 3D red-string evidence board, CCTV & redactions |
| `arcade` | `arcade_3d` | `arcade_arena` | `voxel` | `neon` | Glowing synthwave grid floor, giant horizon neon ring, voxel hero with glowing visor, spinning 3D pixel coins & RPG boxes |
| *(Roblox Skill)* | `blocky_story` | `city`, `plaza`, `street`, `court` | `blocky` | `day` / `sunset` | Glossy R6 blocky cast, stretchable legs, giant live scrolling phones, router hats, 12 viral motion graphics |
| *(Mythology)* | `mythology_3d` | `mythology_temple`, `cosmic_realm` | `chibi` | `divine` | Carved golden sandstone temple, lotus pools, brass diya lamps, drifting golden fireflies, celestial mandala cosmos, `mukut` + halo + spinning `sacred_chakra` |
| `kinetic` | `kinetic_3d` | `box_studio` | `blocky` | `studio_dark` | Extruded giant 3D typographic slabs + rotating Blender/Sculta `.glb` hero objects with beat-synced slam booms |
| *(Science)* | `clinic_explainer` | `clinic`, `studio` | `blocky` | `day` | Clean clinical 3D space with animated `dna_helix` and neural `brain_3d` models |
| *(Survival)* | `survival_3d` | `survival_arena`, `street` | `blocky` | `sunset` / `night` | Volcanic island surrounded by glowing lava moat + pulsing hazard beacons |

## 2. Boom Camera Motivation Rules
1. **Act 1 Hook (0–20%)**: Open with `boom-crane-swoop`, `boom-god-reveal` (Mythology), or `boom-slam-in` + `speedLines`/`shockwave`.
2. **Act 2 Escalation (20–80%)**: Alternate camera vectors on EVERY cut (`boom-parallax-sweep` -> `boom-orbit-360` -> `boom-dutch-impact` -> `boom-pendulum` -> `boom-dolly-vertigo`). Never repeat the same camera move back-to-back!
3. **Act 3 Climax & Outro (80–100%)**: Hit the revelation with `boom-portal-push` or `boom-snap-zoom`, then finish with a majestic `boom-rocket-pullback`.

## 3. Integrating Real Blender / Sculta `.glb` 3D Models (`hybrid_3d`)
1. Generate a 3D model using `blender-forge` MCP, `sculta` MCP, or headless Blender (`~/Applications/Blender.app/Contents/MacOS/Blender`).
2. Save the `.glb` inside `<project>/assets/model.glb`.
3. Add it directly into any shot's `props` array in `story.json`:
```json
{ "type": "glb", "path": "assets/model.glb", "at": [0, 0, 0], "size": 3.8, "spin": 0.7, "float": true }
```
The zero-CDN offline `engine/js/glb-loader.js` loads PBR textures, skeletal animations, and auto-fits the model cleanly onto the 3D stage before frame 0 renders.
