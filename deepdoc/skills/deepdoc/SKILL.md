---
name: deepdoc
description: >-
  DeepDoc — Multi-Niche 2D/2.5D Documentary Autopilot & Brand Commercial Video
  Skill (v2.4.0 — 6-Question Intake + Trend Search + Google AI Studio Formatting + `Nano Banana 3 -> 2.1 -> Pro -> 2 Lite` via `extension_deepx-google-flow` MCP + `0.5s-4.5s`/Custom Image-Only & Mixed-Video Pipelines + 18-Gate Strict QA). Features a
  dedicated Creative Director Prompting Agent (`PROMPT_ENGINE_AGENT.md`)
  modeled on the 4-Section Shot-by-Shot Video Prompt Builder (Shot Timeline
  with VO-to-Visual Logic + Master Effects Inventory + Effects Density Map +
  Three-Act Energy Arc), 42+ EN/HI visual storytelling metaphors, separate
  Pass-2 Keyframe Still vs Pass-3 Full-Body 0s->mid->end Video choreography,
  Pass-1A STYLE_REF_01 + Pass-1B CHAR_XX & LOC_XX chaining, existing mixed-video 3:1 Mixed
  Video / Natural 2.5D Animated Image cadence, Need-Based 30fps RGBA Apple UI /
  visionOS Frosted Glass Motion Graphics with live FFmpeg backdrop blur,
  Apple/Linear optical blur-focus captions, 18-Gate Strict QA (G18 Unified Color Palette + Zero Forgotten References) — plus 9:16 & 16:9
  Brand Commercials & Product/Service Ads (COMMERCIAL_ADS.md). Routes still-image-only
  documentaries and stories to the companion image-story-director skill.
version: 2.4.0
plugin_id: deepdoc
allowed-tools:
  - deepx_generate
  - deepx_job_status
  - deepx_check_login
  - deepx_get_options
  - deepx_model_status
  - flow_report_quota_and_fallback
  - flow_get_ui_diagnostics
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

# DeepDoc — Documentary & Brand Ad Production Skill (v2.4.0)

For intake rules, style/pipeline selection, and real-time trend discovery, read the intake routing section below before running the CLI.

Standalone autonomous documentary and commercial video backend covering **8 universal niches** (`finance`, `biography`, `history`, `geopolitics`, `crime`, `tech_science`, `business`, `commercial`), **7 visual style presets** (`cinematic_2d`, `painterly_2d`, `vox_collage`, `noir_dossier`, `minimal_editorial`, `pixel_8bit`, `photoreal_commercial`) plus custom `--custom-style` / `--custom-palette` / `--custom-bg` overrides, **BOTH generation pipelines** (`image_only` with `0.5s` recommended / `1.2s–4.5s` / Custom scene gaps OR `image_plus_video` `3:1` cadence), **2 editorial modes** (`anidoc_cinema` vs `editorial_25d`), **20 upright caption & text animations**, plus **Commercial & Service Ad production (`COMMERCIAL_ADS.md`)** in `9:16` and `16:9`.

### UNBREAKABLE v2.1.0 QUALITY LAWS (NEVER VIOLATE)
- **Law 1 — Creative Prompting Agent & 100% Voiceover-Matched Visual Blueprint (`PROMPT_ENGINE_AGENT.md`)**: NEVER generate media from generic guesses or recycled `"alternate angle #2"` filler. Read `PROMPT_ENGINE_AGENT.md` before authoring `plans/visual_storyboard.json` with REAL `CHAR_01..N` (`identity_anchors` + `parent_ref`), REAL `LOC_01..N` (`parent_ref`), explicit `vo_visual_bridge` (WHY the visual matches the voiceover), concrete `visual_action` (literal scene or sharp physical metaphor — zero hype words, zero Devanagari leaked into Flow prompts), `effect_stack`, alternating `HIGH`/`MEDIUM`/`LOW` `density`, exact `camera_behavior` (lens mm + angle/roll), `timing_arc` (speed % + 0s->mid->end choreography), `transition_exit`, and `is_signature_shot: true` hero beats. `engine.py prompts` exports **`plans/director_prompt_blueprint.md`** (4 mandatory sections) + `plans/prompt_pack.json`, enforced by QA Gates **G13** & **G17**!
- **Law 2 — STYLE_REF_01 Reference Lock, Character Consistency & `extension_deepx-google-flow` MCP Routing**:
  - **Mandatory MCP Execution**: ALWAYS drive Google Flow via **`extension_deepx-google-flow`** MCP (`call_mcp_tool`), OR live **`deepx-flow`** MCP fallback (`deepx_status`, `deepx_generate_image`, `deepx_generate_video`, `deepx_batch_generate`, `flow_agent_dispatch`, `deepx_check_status`, `deepx_download_media`) when `extension_deepx-google-flow` is unmounted — never tell users to click Flow manually. Default image model is **`Nano Banana 3`** with automatic orderly quota fallback **`Nano Banana 3 -> Nano Banana 2.1 -> Nano Banana Pro -> Nano Banana 2 Lite`**; video models are **`Omni Flash 1.2`** / **`Veo 3.1 - Lite`**.
  - **Pass 1A (`STYLE_REF_01`) & Pass 1B (`CHAR_XX`, `LOC_XX`)**: Lock `STYLE_REF_01`, then generate/attach recurring character & location references on every scene. NEVER proceed to Pass 2 if any required `media_id` is missing!
  - **Image-Only OR Exact `3:1` Mixed Cadence**: When `image_only` is chosen, generate consistent sequential scenes every `--scene-gap` seconds (`0.5s` recommended or `1.2s..4.5s`/Custom) mapped tightly to each VO line's emotion, pose, location, and props. When `image_plus_video` is chosen, follow `3:1` (`V, V, V, I -> repeat`, `--video-ratio 0.75`) with Pass 2 Keyframes -> Pass 2.5 `verify-media` -> Pass 3 Start-Frame Locked Video (Gate **G16**).
- **Law 3 — Need-Based Apple UI / visionOS Motion Graphics & Optical Blur-Focus Typography**:
  - **Restrained Need-Based Rule (NEVER Overuse)**: Trigger Apple UI motion graphics **ONLY when the narration genuinely calls for one** (real numbers, percentages, calculations, growth curves, explicit contrasts, dates/milestones, breaking alerts, or core takeaways — spaced `>= 3–4 beats` / `>= 9s+` apart). Never spam cards on ordinary narrative beats.
  - **True 30fps RGBA Apple UI Frosted Glass (`core/studio_motion_graphics.py` + FFmpeg live backdrop blur)**: Composites translucent squircle panels (`1px` top-lit specular glass rim, zero HUD stripes or corner L-brackets, measured `snapSettle` / `softLand` curves, cool alpha-composited shadows) with live FFmpeg `crop + gblur + alphamerge` background refraction across 8 templates (`number_counter`, `calculation_visual`, `particle_highlight`, `animated_growth_chart`, `animated_comparison`, `animated_timeline`, `apple_notification`, `apple_kpi_ring`).
  - **Optical Blur-Focus Subtitles (`cinema_clean` / `apple_blur_focus`) & Kinetic Overlays (`output/kinetic_overlays.ass`)**: 30/60fps `libass` optical Gaussian blur-in (`11–16px -> sharp`), word-by-word active accent flash settling to crisp white, subtle scale drift, and optical blur-out exits.
  - Enforces **18-Gate Strict QA (G18 Unified Color Palette + Zero Forgotten References)** (`qa --strict`: G01–G17, including G17 Creative Prompting Agent & VO-to-Visual Alignment).

---

## Project intake and reference analysis

Read [PROJECT_INTAKE.md](PROJECT_INTAKE.md) before questions or prompt authoring. Read the active project's saved state and the user's guide first. Ask only missing essentials in one concise message, in this order: project/title, topic/focus, sources, visual references/style, captions, duration, aspect ratio, language/voice. Use ordinary language and save answers per project; never repeat a resolved question.

Analyze supplied reference images deeply and attach the actual files on every relevant generation. Their identity and style take precedence over generic niche presets. Keep references, palette, and intentional character/object state changes in the project's continuity bible.

For image-model-only documentaries (`image_only`), pass `--generation-pipeline image_only --scene-gap <sec> --video-ratio 0.0` (with `0.5s` recommended or `1.2s..4.5s`/Custom); `3:1` mixed video cadence applies when `image_plus_video` is selected (or route standalone still storybooks to [Image Story Director](../image-story-director/SKILL.md) if explicitly requested).

For the existing Flow workflow, check login and options before generation. Obtain Agent/Standard mode once if the user has not already chosen it for this project, then persist and reuse it; explain it in plain language. Never reopen the choice per scene or batch. Keep editing backend, niche detection, reference construction, and scene slicing as internal choices unless requested. Read `COMMERCIAL_ADS.md` for ad-specific requirements; its intake must also reuse existing answers.

---

## Autopilot Backend Execution Sequence

```bash
# 0. Search real-time trends & inspect styles / niches
python3 engine.py trends --niche auto --geo IN
python3 engine.py trends --topic "<user topic>" --geo IN
python3 engine.py niches
python3 engine.py styles
python3 engine.py caption-styles
python3 engine.py voice-providers

# 1. Setup project & DeepX blueprint
python3 engine.py setup --project projects/my_doc --aspect 16:9

# 1A. (If user chose Google AI Studio VO) Format deep expressive script + silence removal note
python3 engine.py aistudio-script --script projects/my_doc/script.txt --tone deep --language hinglish

# 1B. Synthesize neural voiceover OR ingest Google AI Studio MP3/WAV (auto silence trim by default)
python3 engine.py voice --project projects/my_doc --script projects/my_doc/script.txt \
  --language hindi --input-audio /path/to/aistudio_vo.mp3 --align match

# 2. Multi-Niche Script Agent (`image_only` w/ 0.5s gap OR `image_plus_video` w/ custom style/palette/bg)
python3 engine.py script --project projects/my_doc --script projects/my_doc/script.txt \
  --niche auto --style pixel_8bit --generation-pipeline image_only --scene-gap 0.5 \
  --custom-palette "..." --custom-bg "..." --language hindi --aspect 16:9 --vo-words projects/my_doc/plans/vo_words.json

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

# 7. Run Strict 18-Gate QA Audit (G01–G18)
python3 engine.py qa --project projects/my_doc --strict

# 8A. Parallel 30fps FFmpeg Render (with chunked xfade mixed transitions + ASS caption burn)
python3 engine.py render --project projects/my_doc --backend ffmpeg --workers 4

# 8B. OR Export Forward-Compatible Clip Polish MCP v1 Job
python3 engine.py render --project projects/my_doc --backend clip-polish-mcp
```
