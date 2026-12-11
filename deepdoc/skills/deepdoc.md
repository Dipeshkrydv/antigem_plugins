---
name: deepdoc
description: Documentary and commercial video production with reference-locked visuals and a shared human-language project intake. Route image-model-only documentaries and short or long stories to the companion image-story-director skill.
version: 2.5.2
---

# DeepDoc — Documentary Autopilot & Commercial Ad Video Skill (v2.5.2)

**DeepDoc** is a standalone AntiGem video-production skill and Python backend (`skills/deepdoc/engine.py`).
- **Primary Focus — Multi-Niche Documentaries & Stories (`45s` to `30 min`)**: Finance, Biography, History, Geopolitics, True Crime, Science/Tech, and Business across `cinematic_2d`, `painterly_2d`, `vox_collage`, `noir_dossier`, `minimal_editorial`, `pixel_8bit`, `photoreal_commercial`, and custom reference styles, supporting BOTH `Image-Only` (`0.5s` recommended / `1.2s–4.5s` / Custom scene gaps) AND `Image + Video` pipelines.
- **Additional Mode — Brand Commercials & Service/Product Ads (`30s–90s`)**: High-converting photorealistic or hybrid `9:16` + `16:9` dual-master ads combining client site/product footage with Google Flow scenes, contoured transparent logo bugs, Whisper-synced frosted glass karaoke captions (`Baloo 2 ExtraBold` / `Montserrat`), trust badges, clickable-style phone CTA bars, and clean End Cards (see `COMMERCIAL_ADS.md`).

## Project intake and workflow routing

Read `deepdoc/PROJECT_INTAKE.md` first. Ask ONLY missing questions in one clean sequence (never double-ask, and persist all confirmed choices in `project_state.json`):
1. Style + Color Palette + Background + Optional Reference Image + Generation Pipeline (`Image-Only` vs `Image + Video`)
2. Topic (use real-time `engine.py trends` to search trending ideas or custom topics) or pasted Script
3. Duration + Aspect Ratio + Language
4. Voiceover Preference (`Google AI Studio` -> generate script with Audio Style Direction + inline expressive cues and recommend silence removal; OR Cartesia/Edge/ElevenLabs/custom audio)
5. Google Flow Execution Mode (`Agent Mode` recommended vs `Standard Mode`)
6. Scene Gap (`0.5s` recommended, `1.2s`, `1.5s`, `2.0s`, `2.5s`, `3.0s`, `3.5s`, `4.0s`, `4.5s`, or Custom)

For image-model-only documentaries and short/long stories, either follow `deepdoc/engine.py --generation-pipeline image_only --scene-gap <sec>` or route to `image-story-director` (`image-story-director/SKILL.md`). Always generate Google Flow assets through **`extension_deepx-google-flow` MCP tools** (`deepx_check_login`, `deepx_model_status`, `deepx_generate`, `deepx_job_status`) with orderly **`Nano Banana 3 -> Nano Banana 2.1 -> Nano Banana Pro -> Nano Banana 2 Lite`** quota fallback and `Omni Flash 1.2` / `Veo 3.1 - Lite`.

## Documentary Autopilot Architecture (Main Workflow)

- **Character, Environment & Keyframe-First Reference Locking**:
  - Pass 1 generates & registers recurring `STYLE_REF_01`, `CHAR_01..N` turnaround sheets (`Nano Banana 3` default -> `2.1` -> `Pro` -> `2 Lite` quota fallback) and `LOC_01..N` establishing location plates, saving `plans/flow_references.json`.
  - Pass 2 (Standard Mode) chains `[STYLE_REF_01, CHAR_XX, LOC_XX]` into VO-matched scene stills and `hero_video` opening keyframes (`media/keyframes/`), detailing exact character emotion, facial expression, pose, background location, and required props per voiceover beat.
  - Pass 3 animates every `hero_video` from its locked start frame (`VIDEO_START` via `Omni Flash 1.2` / `Veo 3.1 - Lite`) so live motion and stills never drift off-model. Agent Mode splits into contiguous reference-locked parts (`<=24` items).
- **Silky 30fps Optical Motion & Mixed `xfade` Scene Transitions**:
  - Quintic smootherstep Smooth V-Zoom (`2.8x` at 1080p) on stills, optical `framerate=fps=30` linear frame-blending + `1.85x` `zoompan` micro-push on video clips, and chunked `xfade` transitions (`smoothleft`, `smoothright`, `fade`, `dissolve`, `wiperight`, `wipeleft`, `smoothup`, `hblur`, `fadeblack`, `zoomin`, `circleopen` + crisp clean cuts) with `0.00s` A/V drift.
- **Professional Typography, 2.5D Cutouts & Low-SFX Sidechain Audio**:
  - 18 upright typography & caption presets (`core/captions.py`) with accurate Devanagari/Latin pill metrics (zero tilts, zero `//` clutter).
  - Die-cut 2.5D Pillow evidence cutouts (`polaroid_pin`, `redacted_dossier`, `metric_badge`, `newspaper_strip`) with smooth slow slide-up / fade-in (`slide_fade_up`), plus `image_only` scene-native transparent overlays (`core/scene_typography.py`: contrasting font-paired clean typography & golden size hierarchy (no AI underlines/brackets), transparent KPI count-up arcs, optical blur cards, inked speech/thought bubbles, librosa audio-reactive focus, and zero duplicate captions).
  - Rotating curated SFX pools + `48kHz` `sidechaincompress` BGM ducking normalized to `-14.0 LUFS / -1.0 dBTP`.

## Detail Guides (in `skills/deepdoc/`)

Read via `get_skill_file { name: "deepdoc", file: "<filename>" }` when needed:
- `SKILL.md` — Complete operational playbook, project intake routing & existing CLI pipeline
- `COMMERCIAL_ADS.md` — Dedicated high-converting Brand Commercials & Product/Service Ads playbook (`9:16` + `16:9`, logo contouring, Baloo 2 karaoke pills, Whisper sync, CTA end cards)
- `AGENT_RULES.md` — DeepX safety, `30s` polling, `#001_` zero-padded tagging & Anti-Offline memory shield
- `STORY_ENGINE.md` — 7-Act documentary narrative architecture & `CHAR_XX` / `LOC_XX` Bible rules
- `MULTI_DURATION_PACING.md` — `3s` / `4s` / `10s` / `15s` slicing & 12–30m anti-fatigue rules
- `GOOGLE_FLOW_DEEPX_PIPELINE.md` — Flow model table & 4-pass reference-locked `deepx_*` MCP workflow
- `AUTOPILOT_EDITOR_SPEC.md` — Smooth V-Zoom, mixed `xfade` transitions, captions & audio mastering specs
- `THUMBNAIL_ENGINE.md` — High-CTR `16:9` & `9:16` thumbnail formulas & Flow prompt rules
- `QUALITY_CONTROL.md` — 12-Gate strict pre-render & `ffprobe` QA acceptance rules

- `PROJECT_INTAKE.md` — Shared human intake, per-project memory, and deep visual-reference analysis
- `../image-story-director/SKILL.md` — Image-only documentary and short/long story production
