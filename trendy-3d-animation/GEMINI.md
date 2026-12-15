---
name: trendy-3d-animation
description: Trendy 3D Animation (v1.3.0 — Mobile Eco-Friendly & Zero-Dependency Android Phone + Desktop 2.5D/3D Cinema Studio). ~50% smaller download, <55 MB peak RAM, Battery/Thermal `--eco` mode (`h264_mediacodec` live HW probe + `os.nice(10)` + thermal pacing + auto scratch cleanup + `studio.py clean`), ZERO numpy, ZERO Chrome, ZERO Node.js, and ZERO API keys required. Directs viral story-driven animated shorts across 16 pure volumetric 3D/2.5D styles (NO flat box style!), led by Hand-Inked Story Shorts (`toon_short_3d` + WorldInkPass + firing cannons, collapsing bridges, storm waves, comic explosions, film-director `camera.keys` & 7-frame kicks), Body Anatomy X-Ray, Psychology Mind, Documentary Maps, Movie Explain, Live CodeFrames Painterly Anime, Mythology, Stickman, Puppet, Sticker, Vox, Doodle, Noir, Arcade, Survival & Roblox, plus Still-to-Film `depthshot.js`, 1:1 Reference Video Watcher (`studio.py watch`), `studio.py doctor` & 13-Gate Critique QA.
version: 1.3.0
---

# Trendy 3D Animation (v1.3.0 — Mobile Eco-Friendly AntiGem Skill Plugin)

**Direct real, crazy, story-driven 2.5D/3D animated shorts** on **Android Phones (2–4 GB RAM Termux / AntiGem Mobile), Windows, macOS, and Linux** with **~50% smaller footprint, <55 MB RAM Eco Mode, cool battery-friendly hardware encoding (`h264_mediacodec` / `h264_videotoolbox`), ZERO heavy dependencies, ZERO API keys, ZERO Chrome required, ZERO flat box style**, and **ZERO boring turntable demos**.

## Detail Files (read with `get_skill_file`, name `trendy-3d-animation`)
| File | When to read |
| --- | --- |
| `STYLES.md` | Full specs, hex palettes, camera recipes & visual locks for all 16 official 3D/2.5D styles |
| `MOBILE_GUIDE.md` | Android Termux / 2–4 GB phone `--eco` mode (`<55 MB` RAM, MediaCodec HW probe, thermal pacing, `studio.py clean`) |
| `cinema_director/ANIMATED_SHORT_STYLE_BIBLE.md` | Hand-inked 2.5D/3D story-short framing, ink rules, cel lighting & action staging |
| `cinema_director/cheat-sheets.md` | Fast 22-move Hollywood camera grammar & 6-layer shot-spec cheat sheet |
| `cinema_director/moves.md` | Detailed camera move choreography, lenses & blocking |
| `cinema_director/still_to_film_finishing.md` | 2.5D Still-to-Film depth-parallax finishing (`engine/js/depthshot.js`) |
| `competitor_3d_bible.md` | Anatomy X-Ray, Psychology Mind, Documentary Maps & Movie Explain standards |
| `style_conversion_bible.md` | Style-to-rig matrix, boom choreography & Blender/Sculta `.glb` mounting |
| `CREATIVE_DIRECTOR.md` | Creative variety budget (max 2 stamps), pacing contrast & visual hierarchy |
| `voice_and_audio_mix.md` | 5-tier offline/free voice waterfall, `-14 LUFS` mastering & sidechain music ducking |
| `cards/<style>_card.md` | Quick single-style reference card (e.g. `cards/toon_short_3d_card.md`, `cards/anatomy_3d_card.md`) |

## 1. Zero-Requirement Universal Runtime (Check First!)
Run `studio.py` from this plugin's directory (the parent folder of `skills/trendy-3d-animation.md`):
```bash
STUDIO="<plugin_dir>/studio.py"

# 1. Inspect OS/Android hardware tier, renderer mode & voice tiers
python3 "$STUDIO" doctor

# 2. Optional: reverse-engineer any reference video or URL 1:1 into ref_sheet.jpg + ref_blueprint.json
python3 "$STUDIO" watch https://youtube.com/shorts/... --out ref_study --max-dur 60

# 3. Direct & build a full 2.5D/3D short on autopilot (use --eco on Android phones for <55 MB RAM & cool SoC!)
python3 "$STUDIO" autopilot --project projects/my_short --style toon_short_3d --aspect 9:16 --fast
# On Android / low-battery phones:
python3 "$STUDIO" autopilot --project projects/my_short --style toon_short_3d --aspect 9:16 --eco --clean

# 4. Always visually inspect preview sheet & verify 13-Gate Critique QA (incl. Gate 13 Zero Empty Space!)
python3 "$STUDIO" preview --project projects/my_short --every 1.0 --cols 5
python3 "$STUDIO" critique --project projects/my_short --fix --strict

# 5. Reclaim phone storage after rendering (deletes heavy build/ WAV scratch, keeps out/*.mp4)
python3 "$STUDIO" clean --project projects/my_short
```

- **Tier 1 (Desktop / Chrome + Node):** Full Three.js WebGL2 PBR + screen-space `#09070e` `WorldInkPass` + two-tone hand-painted cel shading + live GPU `codeframes-anime-scenes` + zero-`npm` embedded RFC-6455 WebSocket (`MiniWS`) + `--eco` 480p 24fps 320 MB V8 cap.
- **Tier 2 (Android Phone / Zero-Chrome / Zero-`numpy`):** Automatic seamless fallback to pure-Python + PIL **Phone-First 2.5D/3D Cinema Engine** (`core/software_3d.py`, `<55 MB` RAM with lazy 2-slot LRU backgrounds, `h264_mediacodec` live HW probe, `os.nice(10)`, 12ms thermal pacing & auto scratch cleanup) rendering all 16 styles, hand-inked bean-head actors, X-Ray skeletons, firing cannons, collapsing bridges, storm waves, all 9 `worldFx`, `camera.keys`, 7-frame `kick`, AND `build/preview/sheet.jpg`.
- **5-Tier Offline-Safe Voiceover Waterfall:** `Cartesia` (if `CARTESIA_API_KEY` set) → Free `edge-tts` → Offline Native Phone/OS TTS (`espeak-ng` / `espeak` / macOS `say` / Windows SAPI) → Offline Beat-Timed Track (never crashes offline).

## 2. All 16 Official Volumetric 3D/2.5D Styles (ZERO Flat Box Style!)
1. `toon_short_3d` — **Hand-Inked 2.5D/3D Animated Story Short** (`toon2d` + `WorldInkPass` + `pirate_ship` / `bridge_town` / `memory_alley` + `cannon_3d`, `furnace_3d`, `cauldron_3d`, `giant_wave_3d`, 9 `worldFx`)
2. `anatomy_3d` — **3D Body & Medical Anatomy (X-Ray)** (`sculpted` X-Ray + `anatomy_tunnel` + `heart_3d`, `lungs_3d`, `dna_helix`, `pill_capsule_3d`)
3. `psychology_3d` — **3D Psychology & Mind Explainer** (`sculpted` + `mind_chamber` + `synapse_3d`, `brain_3d`, `chess_king_3d`, `clock_3d`)
4. `documentary_3d` — **3D Documentary, Maps & Engineering** (`sculpted` clay + `fern_diorama` + `globe_3d`, `bar_chart_3d`)
5. `movie_explain_3d` — **3D Movie Explain & Story Recap** (`sculpted` + `movie_set_3d` + `clapperboard_3d`, `evidence_board_3d`)
6. `mythology_3d` — **3D Epic Mythology & Sacred Realms** (`chibi` + `mythology_temple`, `cosmic_realm` + `sacred_chakra`, `divine_lotus`, `diya_lamp`)
7. `anime_3d` — **3D Painterly Anime World** *(CodeFrames live GPU backdrops: `anime_hillside`, `anime_meadow`, `anime_forest`, `anime_sunset`, `anime_autumn`, `anime_twilight`)*
8. `stickman_3d` — **3D Stickman Storytelling** (`stickman` + `stickman_cliff`, `street`, `city`)
9. `puppet_3d` — **3D Puppet, Felt & Clay Studio** (`puppet` + `puppet_stage`)
10. `sticker_3d` — **3D Pop-Art Vinyl Sticker** (`sticker` + `sticker_mat` + `comic_word_3d`)
11. `vox_3d` — **Vox 3D Pop-Up Paper Diorama** (`sticker` + `vox_diorama`)
12. `doodle_3d` — **3D Hand-Drawn Sketchbook & Crayon** (`stickman` + `sketchbook_3d`)
13. `noir_3d` — **3D Suspense Noir & Crime** (`sculpted` + `noir_loft` + CCTV & redaction overlays)
14. `arcade_3d` — **3D Retro Voxel & Synthwave Arcade** (`voxel` + `arcade_arena`)
15. `survival_3d` — **3D Survival & Extreme Challenge** (`sculpted` + `survival_arena`)
16. `blocky_story` — **3D Roblox / Blocky Storytime** (`blocky` + `city`, `plaza`, `street`, `court`)

## 3. MCP Tools (7) & 4 Unified Engines
- **MCP Tools:** `trendy3d_status`, `trendy3d_list_styles`, `trendy3d_plan_short`, `trendy3d_route_engine`, `trendy3d_validate_story`, `trendy3d_render_command`, `trendy3d_watch_reference`.
- **4 Engines (`--engine`):** `code_3d` (default `$0`), `ai_image` (`deepdoc` + `depthshot.js`), `ai_video_flow` (`deepx-google-flow`), `hybrid_3d` (Blender/Sculta `.glb`).

## 4. Non-Negotiable Director Laws
- **Stage Real Physical Story Action:** Multi-actor blocking, firing cannons, collapsing bridges, storm waves, `worldFx`, `camera.keys` smootherstep glides, and 7-frame alternating impact `kick` — NEVER a solo character standing idle waving.
- **Zero Empty Space ("Zero Khali Space"):** Visually inspect `build/preview/sheet.jpg` AND pass **Gate 13 (`13_zero_empty_space`)** in `studio.py critique --fix --strict`.
- **Zero Flat Box Style & Zero API Key Leaks:** Never use flat box style (`box_3d` is permanently removed) and never hardcode or log API keys.
