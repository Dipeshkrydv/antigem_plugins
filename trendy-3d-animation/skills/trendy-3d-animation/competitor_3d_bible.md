# Competitor 3D Visual & Pacing Blueprint (v3.0.0)

This bible codifies the exact visual architecture, character geometry, camera language, and zero-empty-space standards extracted from top global 3D YouTube / Shorts / Reels creators — ensuring **3D Video Editing Studio v3.0.0** handles **EVERY kind of 3D video** with ZERO Roblox-only bias and ZERO blank/empty space ("khali space").

---

## 1. Competitor Archetypes Implemented in v3.0.0

| Competitor Benchmark | Genre / Niche | Studio Style ID | Smooth 3D Rig & Cast | Packed 360° World | Signature 3D Props & Visual Language |
|---|---|---|---|---|---|
| **Zack D. Films** | Human Body, Medical Mysteries, Biology & "What Happens If..." | `anatomy_3d` | `sculpted` (`anatomical` translucent X-ray shell with beating internal heart, lungs, ribs, spine & glowing brain; `doctor`) | `anatomy_tunnel` (360° glowing crimson blood vessel + pulsing rings + 32 animated RBCs + 14 oxygen spheres) | `heart_3d` (72 BPM double-beat), `lungs_3d` (breathing), `brain_3d`, `dna_helix`, `pill_capsule_3d`; `boom-portal-push` & `boom-orbit-360` |
| **PsychToons / Neuroscience 3D** | Dark Psychology, Habits, Dopamine Loops, Cognitive Biases | `psychology_3d` | `sculpted` (`psych_human` with glowing floating brain aura, `narrator_3d`) | `mind_chamber` (360° luminous indigo neural dome + 36 pulsing neurons + axon bridges + 8 floating memory screens) | `synapse_3d` (12 animated dopamine spheres firing across cleft), `brain_3d`, `chess_king_3d`, `clock_3d`; `boom-dolly-vertigo` |
| **Fern / Hoog / Neo / Simplicissimus** | Geopolitics, Investigations, Engineering, Economics & Maps | `documentary_3d` | `sculpted` (`fern_figure` matte clay minimalist human, `narrator_3d`) | `fern_diorama` (360° matte-clay terraced topographic continents + cerulean ocean + clay city skyline + 4 glowing trajectory arcs with moving pulses) | `globe_3d` (spinning Earth + beacons + orbital rings), `bar_chart_3d`, `giant_numeral`, `glass_card_3d`; `boom-crane-swoop` |
| **3D Movie Recaps & Cinematic Explainers** | Movie Explanations, Thriller/Sci-Fi Recaps, Dramatic Stories | `movie_explain_3d` | `sculpted` (`cinema_hero`, `detective`, `narrator_3d`) | `movie_set_3d` (360° twilight cinema plaza + lit amber/cyan multi-story buildings + glowing "CINEMA" marquee + volumetric lamps + animated rain) | `clapperboard_3d` (snapping slate), `clock_3d`, `chess_king_3d`, `evidence_board_3d`; anamorphic letterbox + `boom-low-hero` |
| **Studio Ghibli / Makoto Shinkai Painterly** | Anime Stories, Emotional Explainers, Scenic Backgrounds | `anime_3d` *(or `animeBg` on ANY style)* | Any (`stickman`, `chibi`, `sculpted`, `puppet`) | `anime_hillside`, `anime_meadow`, `anime_forest`, `anime_sunset`, `anime_autumn`, `anime_twilight` (live `codeframes-anime-scenes`) | 15 painterly tree species (`anime_tree`), thousands of swaying grass blades, shadow-catcher ground shadows, drifting sunlit motes |
| **3D Mythology & Devotional Epics** | Shri Krishna, Mahabharata, Ramayana, Ancient Epics | `mythology_3d` | Smooth curved `chibi` (`deity` with golden mukut + morpankh + glowing halo, `sage`, `warrior`, `devotee`) | `mythology_temple` (carved temple + Vrindavan trees + Himalayan peaks + marigold garlands + lotus pools + fireflies) & `cosmic_realm` (nebula dome + 8 golden pillars + planets) | `sacred_chakra`, `divine_lotus`, `diya_lamp`; `boom-god-reveal` |
| **3D Stickman / Puppet / Sticker / Vox / Doodle / Noir / Arcade / Survival / Roblox** | Storytelling, Satire, True Crime, Gaming, Roblox Storytime | `stickman_3d`, `puppet_3d`, `sticker_3d`, `vox_3d`, `doodle_3d`, `noir_3d`, `arcade_3d`, `survival_3d`, `blocky_story` | Dedicated per-genre rig (`stickman`, `puppet`, `sticker`, `sculpted`, `voxel`, `blocky`) | Densified 360° zero-void worlds (`stickman_cliff`, `puppet_stage`, `sticker_mat`, `vox_diorama`, `sketchbook_3d`, `noir_loft`, `arcade_arena`, `survival_arena`, `city`) | Voiceover-matched 3D props on EVERY shot; **Roblox blocky (`blocky_story`) is strictly 1 of 15 styles, never the default for other niches!** |

---

## 2. The Five Non-Negotiable v3.0 Director Laws

1. **ZERO Empty / Blank / Black Space ("Zero Khali Space")**:
   - Every 3D set MUST wrap 360° around the camera with layered background architecture/domes, midground storytelling props, foreground framing elements, and atmospheric depth.
   - Enforced mechanically by **Critique Gate 13 (`13_zero_empty_space`)**: PIL inspects `build/preview/sheet.jpg` across a 12×12 tile grid and FAILS if flat monotone empty tiles > 28% or pitch-black void tiles > 18%.
2. **100% Volumetric 3D Worlds (Zero Flat 2D Box Cards)**:
   - Every official style renders genuine volumetric 3D architecture, characters, props, and dynamic camera motion — flat 2D box cards are strictly banned.
3. **Zero Roblox-Only Visual Bias**:
   - Smooth sculpted `LatheGeometry` + sphere-joint human rigs (`rig: "sculpted"`) power `anatomy_3d`, `psychology_3d`, `documentary_3d`, `movie_explain_3d`, `noir_3d`, and `survival_3d`. Smooth curved `chibi` powers `mythology_3d`. Blocky Roblox characters exist ONLY in `blocky_story`.
4. **Voiceover-Driven Visual Action on Every Beat**:
   - Never leave a character standing idle in front of a blank wall while talking. Every spoken line spawns matching 3D props (`heart_3d`, `synapse_3d`, `globe_3d`, `clapperboard_3d`, `bar_chart_3d`, `sacred_chakra`, etc.) and expressive gestures synchronized to exact voiceover words.
5. **Crazy Boom-Type 3D Camera Choreography**:
   - ≥ 65% of shots use calibrated `boom-*` camera moves (`boom-portal-push`, `boom-crane-swoop`, `boom-orbit-360`, `boom-dolly-vertigo`, `boom-low-hero`, `boom-god-reveal`, `boom-slam-in`, `boom-rocket-pullback`), never repeating two consecutive moves, auto-synced to whoosh/impact/riser SFX.

---

## 3. Upgrading Any Scene with Real Blender / Sculta `.glb` Assets (`hybrid_3d`)

For ultra-bespoke hero objects (e.g., hyper-detailed sports car, realistic human skull, temple chariot, custom spaceship):
1. Generate the asset via **`blender-forge` MCP** (98 actions including Bharat Pack, characters, buildings, vehicles) or **`sculta` MCP** (pure-Rust watertight CAD/polyhedral `.glb`), or headless Blender (`~/Applications/Blender.app/Contents/MacOS/Blender`).
2. Save to `<project>/assets/<name>.glb`.
3. Mount directly in `story.json` with zero CDN:
   ```json
   { "type": "glb", "path": "assets/hero.glb", "at": [2.2, 0, 1.4], "size": 3.4, "spin": 0.6, "float": true }
   ```
