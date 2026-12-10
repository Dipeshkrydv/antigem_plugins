---
name: deepdoc
description: Documentary and commercial video production with reference-locked visuals and a shared human-language project intake. Route image-model-only documentaries and short or long stories to the companion image-story-director skill.
version: 2.3.0
---

# DeepDoc — Documentary Autopilot & Commercial Ad Video Skill (v2.3.0)

**DeepDoc** is a standalone AntiGem video-production skill and Python backend (`skills/deepdoc/engine.py`).
- **Primary Focus (~75%) — Multi-Niche Documentaries (`45s` to `30 min`)**: Finance, Biography, History, Geopolitics, True Crime, Science/Tech, and Business across `cinematic_2d`, `vox_collage`, `noir_dossier`, and `minimal_editorial` visual presets.
- **Additional Mode — Brand Commercials & Service/Product Ads (`30s–90s`)**: High-converting photorealistic or hybrid `9:16` + `16:9` dual-master ads combining client site/product footage with Google Flow scenes, contoured transparent logo bugs, Whisper-synced frosted glass karaoke captions (`Baloo 2 ExtraBold` / `Montserrat`), trust badges, clickable-style phone CTA bars, and clean End Cards (see `COMMERCIAL_ADS.md`).

## Project intake and workflow routing

Read `deepdoc/PROJECT_INTAKE.md` first. Reuse the conversation, user guide, supplied files, and project's `project_state.json`. Confirm a complete brief through a short working summary and proceed. Ask only missing essentials once: project/title, topic, sources, reference images and visual style, caption style, duration, aspect ratio, language and voice. Use human language, never ask again for a choice already supplied for this project, and save changes without restarting intake.

Analyze reference style, colors, texture, lighting, framing, and identity deeply. Use the original image files as real generation references on every relevant scene; preserve their palette over generic presets. Read the shared guide for the continuity and attachment contract.

For documentaries, short stories, or long stories made using an image model only, use the separate `image-story-director` skill (`image-story-director/SKILL.md`). Its image-only workflow does not use the mixed-video pipeline below. For existing Flow productions, check login/options before generation and ask Agent versus Standard only once per project if unanswered. Reuse that decision across batches and restarts.

## Documentary Autopilot Architecture (Main Workflow)

- **Character, Environment & Keyframe-First Reference Locking**:
  - Pass 1 generates & registers recurring `CHAR_01..N` turnaround sheets (`Nano Banana Pro`) and `LOC_01..N` establishing location plates, saving `plans/flow_references.json`.
  - Pass 2 (Standard Mode) chains `[CHAR_XX, LOC_XX]` + `[sceneAnchorMediaId]` into both Smooth V-Zoom stills and `hero_video` opening keyframes (`media/keyframes/`).
  - Pass 3 animates every `hero_video` from its locked start frame (`VIDEO_START` via `Omni 1.2 Flash` / `Omni 1.1 Flash` / `Veo 3.1`) so live motion and stills never drift off-model. Agent Mode splits into contiguous reference-locked parts (`<=24` items).
- **Silky 30fps Optical Motion & Mixed `xfade` Scene Transitions**:
  - Quintic smootherstep Smooth V-Zoom (`2.8x` at 1080p) on stills, optical `framerate=fps=30` linear frame-blending + `1.85x` `zoompan` micro-push on video clips, and chunked `xfade` transitions (`smoothleft`, `smoothright`, `fade`, `dissolve`, `wiperight`, `wipeleft`, `smoothup`, `hblur`, `fadeblack`, `zoomin`, `circleopen` + crisp clean cuts) with `0.00s` A/V drift.
- **Professional Typography, 2.5D Cutouts & Low-SFX Sidechain Audio**:
  - 18 upright typography & caption presets (`core/captions.py`) with accurate Devanagari/Latin pill metrics (zero tilts, zero `//` clutter).
  - Die-cut 2.5D Pillow evidence cutouts (`polaroid_pin`, `redacted_dossier`, `metric_badge`, `newspaper_strip`) with smooth slow slide-up / fade-in (`slide_fade_up`).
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
