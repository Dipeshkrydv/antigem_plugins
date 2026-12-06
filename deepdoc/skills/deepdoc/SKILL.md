---
name: deepdoc
description: >-
  DeepDoc — Multi-Niche 2D/2.5D Documentary Autopilot & Brand Commercial Video
  Skill (v2.2.0 — Zero-Forgotten-References + Unified Color Palette Lock + Creative Prompting Agent). Features a
  dedicated Creative Director Prompting Agent (`PROMPT_ENGINE_AGENT.md`)
  modeled on the 4-Section Shot-by-Shot Video Prompt Builder (Shot Timeline
  with VO-to-Visual Logic + Master Effects Inventory + Effects Density Map +
  Three-Act Energy Arc), 42+ EN/HI visual storytelling metaphors, separate
  Pass-2 Keyframe Still vs Pass-3 Full-Body 0s->mid->end Video choreography,
  Pass-1A STYLE_REF_01 + Pass-1B CHAR_XX & LOC_XX chaining, exact 3:1 Mixed
  Video / Natural 2.5D Animated Image cadence, Need-Based 30fps RGBA Apple UI /
  visionOS Frosted Glass Motion Graphics with live FFmpeg backdrop blur,
  Apple/Linear optical blur-focus captions, 18-Gate Strict QA (G18 Unified Color Palette + Zero Forgotten References) — plus 9:16 & 16:9
  Brand Commercials & Product/Service Ads (COMMERCIAL_ADS.md).
version: 2.2.0
plugin_id: deepdoc
allowed-tools:
  - deepx_generate
  - deepx_job_status
  - deepx_check_login
  - deepx_get_options
  - deepx_flow_agent_status
  - deepx_flow_agent_toggle
  - deepx_flow_agent_approve_all
  - deepx_auto_character_pipeline
  - deepx_attach_library_reference
  - deepx_auto_chain_scene
  - deepx_download_media
  - deepx_upscale_media
  - flow_extend_video
---

# DeepDoc — Documentary & Brand Ad Production Skill (v2.1.0)

Standalone autonomous documentary and commercial video backend covering **7 universal documentary niches** *(primary focus)* (`finance`, `biography`, `history`, `geopolitics`, `crime`, `tech_science`, `business`), **5 documentary style presets** (`cinematic_2d`, `painterly_2d`, `vox_collage`, `noir_dossier`, `minimal_editorial`), **2 editorial modes** (`anidoc_cinema` vs `editorial_25d`), **20 upright caption & text animations** (`apple_blur_focus`, `cinema_clean`, `vox_highlight`, `doc_glass_pill`, `karaoke_glow`, `typewriter_dossier`, `kinetic_punch`, `viral_reel_pop`, `fade`, `type`, `smooth_popup`, `blur_in`, `bounce_left`, `bounce_right`, `wipe_right`, `wipe_left`, `slide_up`, `flicker`, `mixed`, `none`), plus **Commercial & Service Ad production (`COMMERCIAL_ADS.md`)** in `9:16` and `16:9`.

### UNBREAKABLE v2.1.0 QUALITY LAWS (NEVER VIOLATE)
- **Law 1 — Creative Prompting Agent & 100% Voiceover-Matched Visual Blueprint (`PROMPT_ENGINE_AGENT.md`)**: NEVER generate media from generic guesses or recycled `"alternate angle #2"` filler. Read `PROMPT_ENGINE_AGENT.md` before authoring `plans/visual_storyboard.json` with REAL `CHAR_01..N` (`identity_anchors` + `parent_ref`), REAL `LOC_01..N` (`parent_ref`), explicit `vo_visual_bridge` (WHY the visual matches the voiceover), concrete `visual_action` (literal scene or sharp physical metaphor — zero hype words, zero Devanagari leaked into Flow prompts), `effect_stack`, alternating `HIGH`/`MEDIUM`/`LOW` `density`, exact `camera_behavior` (lens mm + angle/roll), `timing_arc` (speed % + 0s->mid->end choreography), `transition_exit`, and `is_signature_shot: true` hero beats. `engine.py prompts` exports **`plans/director_prompt_blueprint.md`** (4 mandatory sections) + `plans/prompt_pack.json`, enforced by QA Gates **G13** & **G17**!
- **Law 2 — STYLE_REF_01 Reference Lock, 3:1 Video/Image Cadence & Full-Body Animation**:
  - **Pass 1A (`STYLE_REF_01`) & Pass 1B (`CHAR_XX`, `LOC_XX`)**: Lock `STYLE_REF_01` in `Nano Banana Pro`, then generate all characters, locations, and `parent_ref` variants chained to `STYLE_REF_01`. NEVER proceed to Pass 2 if any required `media_id` is missing!
  - **Exact `3:1` Mixed Cadence (`V, V, V, I -> repeat`)**: Never render all-video or all-image documentaries (`--video-ratio 0.75`, Gate **G05**). Hero video beats choreograph real full-body character movement; image beats render with compound Steadicam dolly arc + optical focus settle + living 30fps cinema grain.
  - **Pass 2 (Keyframe-First) -> Pass 2.5 (`verify-media` Contact Sheet) -> Pass 3 (Start-Frame Locked Video)**: Generate 2D keyframes first with `[CHAR_XX, LOC_XX]` or `[STYLE_REF_01]`, inspect `plans/consistency_contact_sheet.jpg`, then animate Hero Videos strictly from their locked `start_frame` (ZERO unreferenced text-to-video, Gate **G16**!).
- **Law 3 — Need-Based Apple UI / visionOS Motion Graphics & Optical Blur-Focus Typography**:
  - **Restrained Need-Based Rule (NEVER Overuse)**: Trigger Apple UI motion graphics **ONLY when the narration genuinely calls for one** (real numbers, percentages, calculations, growth curves, explicit contrasts, dates/milestones, breaking alerts, or core takeaways — spaced `>= 3–4 beats` / `>= 9s+` apart). Never spam cards on ordinary narrative beats.
  - **True 30fps RGBA Apple UI Frosted Glass (`core/studio_motion_graphics.py` + FFmpeg live backdrop blur)**: Composites translucent squircle panels (`1px` top-lit specular glass rim, zero HUD stripes or corner L-brackets, measured `snapSettle` / `softLand` curves, cool alpha-composited shadows) with live FFmpeg `crop + gblur + alphamerge` background refraction across 8 templates (`number_counter`, `calculation_visual`, `particle_highlight`, `animated_growth_chart`, `animated_comparison`, `animated_timeline`, `apple_notification`, `apple_kpi_ring`).
  - **Optical Blur-Focus Subtitles (`cinema_clean` / `apple_blur_focus`) & Kinetic Overlays (`output/kinetic_overlays.ass`)**: 30/60fps `libass` optical Gaussian blur-in (`11–16px -> sharp`), word-by-word active accent flash settling to crisp white, subtle scale drift, and optical blur-out exits.
  - Enforces **18-Gate Strict QA (G18 Unified Color Palette + Zero Forgotten References)** (`qa --strict`: G01–G17, including G17 Creative Prompting Agent & VO-to-Visual Alignment).

---

## Mandatory Pre-Generation Interactive Gate (HARD STOP)

Before generating any media or invoking Google Flow, run `deepx_check_login` + `deepx_get_options` (plus `deepx_flow_agent_status`), then confirm or override these parameters with the user (for promotional ads, also read `COMMERCIAL_ADS.md`):

| # | Parameter | Default | Options |
| :--- | :--- | :--- | :--- |
| 0 | **Project Mode** | `documentary` *(Primary Focus)* | `documentary` (7 niches, 45s–30m) · `commercial_ad` (brand/service/product ads, `9:16` + `16:9`) |
| 1 | **Topic / Source Input** | *(Required)* | Topic title, PDF, book, notes, or raw script |
| 2 | **Target Niche** | `auto` *(auto-detected)* | *Documentary:* `finance` · `biography` · `history` · `geopolitics` · `crime` · `tech_science` · `business` \| *Ad:* `commercial` |
| 3 | **Visual Style Preset** | `cinematic_2d` | `cinematic_2d` · `vox_collage` · `noir_dossier` · `minimal_editorial` · `photoreal_commercial` |
| 4 | **Documentary Caption & Text Animation** | `mixed` or `vox_highlight` | `mixed` · `doc_glass_pill` · `karaoke_glow` · `vox_highlight` · `typewriter_dossier` · `kinetic_punch` · `viral_reel_pop` · `fade` · `type` · `smooth_popup` · `blur_in` · `bounce_left` · `bounce_right` · `wipe_right` · `wipe_left` · `slide_up` · `flicker` · `none` |
| 5 | **Target Total Runtime** | `15 min` | `1 / 3 / 5 / 10 / 12 / 15 / 20 / 25 / 30 min` (`>=12m` activates Anti-Fatigue Cadence; ads: `30s–90s`) |
| 6 | **Clip Duration Mode** | `4s` | `3s` (Fast) · `4s` (Balanced) · `10s` (3 sub-beats) · `15s` (4 sub-beats) |
| 7 | **Aspect Ratio** | `16:9` | `16:9` (YouTube Documentary) · `9:16` (Shorts / Reels) · `both` |
| 8 | **Character & Environment Lock** | `CHAR_01..N + LOC_01..N` | Pass-1 Turnaround & Environment Plates + `plans/flow_references.json` |
| 9 | **Script Language + TTS & Match Sync** | `hinglish` · `auto` | `hindi`/`hinglish`/`nepali`/`english` · `--provider` (`cartesia`/`gemini`/`elevenlabs`/`openai`/`edge`) · `--emotion` · `--align` (`auto`/`match`/`whisper`/`acoustic`) |
| 10 | **DeepX Mode & Edit Backend** | `Ask Agent vs Standard` · `ffmpeg` | Flow: `agent` (`<=24/part`, grouped ref-locked) vs `standard` (per-beat ref lock + auto-fallback); Edit: `ffmpeg` (`--transition-mode mixed`) or `clip-polish-mcp` |

---

## Autopilot Backend Execution Sequence

```bash
# 0. Inspect niches, visual styles, animated caption styles, and configured TTS providers
python3 engine.py niches
python3 engine.py styles
python3 engine.py caption-styles
python3 engine.py voice-providers

# 1. Setup project & DeepX blueprint
python3 engine.py setup --project projects/my_doc --aspect 16:9

# 1B. Synthesize neural voiceover + emotion + DP/acoustic word matching
GEMINI_API_KEY=... python3 engine.py voice --project projects/my_doc --script projects/my_doc/script.txt \
  --language hindi --provider gemini --voice Charon --emotion dramatic --align match

# 2. Multi-Niche Script Agent + Visual Style + Mixed Transitions + CHAR_XX / LOC_XX Bibles
python3 engine.py script --project projects/my_doc --script projects/my_doc/script.txt \
  --niche auto --style cinematic_2d --mode 4s --language hindi --aspect 16:9

# 3. Creative Cinema VIDEO/IMAGE Prompt Architect + Sanitizer
python3 engine.py prompts --project projects/my_doc

# 4. Generate 4-Pass DeepX Google Flow Batch Queue (Pass 1 CHAR_XX + LOC_XX -> Pass 2/3 -> Pass 4)
python3 engine.py deepx-plan --project projects/my_doc --generation-mode standard

# 5. (Via DeepX Google Flow MCP) Dispatch deepx_generate (or agent queue <=24/part) -> poll deepx_job_status (>=30s)
#    Download chronologically with deepx_download_media, then verify local files:
python3 engine.py verify-media --project projects/my_doc

# 6. Build Master Timeline (Slow Slide-Up Cutouts + Mixed Captions/Text + Mixed xfade + Rotating SFX/BGM)
python3 engine.py timeline --project projects/my_doc --preset 1080p \
  --caption-style mixed --text-anim mixed --cutout-anim slide_fade_up --transition-mode mixed
python3 engine.py preview --project projects/my_doc

# 7. Run Strict 12-Gate QA Audit
python3 engine.py qa --project projects/my_doc --strict

# 8A. Parallel 30fps FFmpeg Render (with chunked xfade mixed transitions + ASS caption burn)
python3 engine.py render --project projects/my_doc --backend ffmpeg --workers 4

# 8B. OR Export Forward-Compatible Clip Polish MCP v1 Job
python3 engine.py render --project projects/my_doc --backend clip-polish-mcp
```
