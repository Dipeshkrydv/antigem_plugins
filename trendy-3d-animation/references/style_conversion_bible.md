# Trendy 3D Animation — Style & Boom Choreography Bible

## 1. All 16 Official Volumetric 3D & 2.5D Styles (Zero Flat Box Style!)
Every style in **Trendy 3D Animation** uses real spatial depth, bespoke lighting, style-matched character rigs, and dynamic camera choreography (film-director `camera.keys` or 15 crazy `boom-*` presets):

| # | Style ID | Packed 360° 3D Worlds | Rig | Mood | Signature Visual Language |
|---|---|---|---|---|---|
| 1 | `toon_short_3d` | `pirate_ship`, `bridge_town`, `memory_alley` | `toon2d` | `toon_day` / `toon_golden` / `toon_storm` | Hand-inked 2D bean-head actors + screen-space `#09070e` `WorldInkPass` + two-tone hand-painted cel worlds + firing cannons, collapsing bridges, giant waves & comic explosions |
| 2 | `anatomy_3d` | `anatomy_tunnel`, `clinic` | `sculpted` | `studio_dark` | Glowing translucent X-Ray human revealing pulsing heart, lungs & ribcage inside 360° crimson arterial bloodstream vessel |
| 3 | `psychology_3d` | `mind_chamber` | `sculpted` | `studio_dark` | 360° neural cortex dome, 36 pulsing neurons, axon light bridges, floating memory frames, `synapse_3d`, `chess_king_3d`, `clock_3d` |
| 4 | `documentary_3d` | `fern_diorama`, `vox_diorama` | `sculpted` | `day` | Matte-clay topographic world map, miniature skyline, glowing trajectory arcs, spinning `globe_3d`, `bar_chart_3d` |
| 5 | `movie_explain_3d` | `movie_set_3d`, `noir_loft` | `sculpted` | `noir` | Rain-slick cinema plaza, glowing multi-story amber/cyan buildings, `"CINEMA"` marquee, volumetric spotlights, `clapperboard_3d` |
| 6 | `mythology_3d` | `mythology_temple`, `cosmic_realm` | `chibi` | `divine` | Carved golden sandstone temple, lotus pools, brass diya lamps, drifting golden fireflies, celestial mandala cosmos, `sacred_chakra` |
| 7 | `anime_3d` | `anime_hillside`, `anime_meadow`, `anime_forest`, `anime_sunset`, `anime_autumn`, `anime_twilight` | `stickman` / `toon2d` | `day` / `sunset` | Live GPU-native wind-swept painterly anime landscapes (`codeframes-anime-scenes`), drifting sunlit petals & shadow-catcher grass |
| 8 | `stickman_3d` | `stickman_cliff`, `street`, `city` | `stickman` | `day` / `sunset` | Thick-ink white-head comic stickmen in vibrant hoodies inside cinema-lit 3D cliffs & cities |
| 9 | `puppet_3d` | `puppet_stage` | `puppet` | `day` / `sunset` | Tactile plush felt/clay puppets with bulbous noses & stitched collars on velvet-curtain theater stage |
| 10 | `sticker_3d` | `sticker_mat` | `sticker` | `editorial` | Glossy white-rim vinyl die-cut characters & extruded 3D comic badges (`BOOM!`, `GOOD!`, `CRASH!`) |
| 11 | `vox_3d` | `vox_diorama` | `sticker` | `editorial` | Physical 3D pop-up paper cutouts casting shadows on graph-paper floor + giant 3D numerals & matte color orbs |
| 12 | `doodle_3d` | `sketchbook_3d` | `stickman` | `editorial` | Giant open 3D spiral-bound sketchbook on warm `#F8F6EF` paper with wax crayons & drawn-on callouts |
| 13 | `noir_3d` | `noir_loft`, `movie_set_3d`, `office` | `sculpted` | `noir` | Wet asphalt reflections, volumetric overhead spotlight cone, Venetian blinds, 3D red-string evidence board, CCTV & redactions |
| 14 | `arcade_3d` | `arcade_arena` | `voxel` | `neon` | Glowing synthwave grid floor, giant horizon neon ring, voxel hero with glowing visor, spinning 3D pixel coins & RPG boxes |
| 15 | `survival_3d` | `survival_arena`, `street`, `city` | `sculpted` | `sunset` / `night` | Volcanic island surrounded by glowing lava moat + pulsing hazard beacons |
| 16 | `blocky_story` | `city`, `plaza`, `street`, `court` | `blocky` | `day` / `sunset` | Glossy R6 blocky cast, stretchable legs, giant live scrolling phones, viral storytime overlays |

## 2. Cinema Director & Boom Camera Rules
1. **Story-First Action**: Stage multi-actor physical action (`cannon_3d`, `furnace_3d`, `cauldron_3d`, `giant_wave_3d`, collapsing `bridge_town`, `worldFx` explosions/splashes/fire/creaks) rather than a solo character waving in an empty room.
2. **Direct Keyframes + Boom Arc**: Use film-director `camera.keys` smootherstep glides + anti-freeze `creep` + 7-frame alternating impact `kick`, OR alternate `boom-*` presets across Act 1 Hook, Act 2 Escalation, and Act 3 Climax/Pullback (never repeat the same camera move back-to-back).
3. **Real Blender / Sculta `.glb` Models (`hybrid_3d`)**: Drop any `.glb` inside `<project>/assets/model.glb` and mount via:
```json
{ "type": "glb", "path": "assets/model.glb", "at": [0, 0, 0], "size": 3.8, "spin": 0.7, "float": true }
```
