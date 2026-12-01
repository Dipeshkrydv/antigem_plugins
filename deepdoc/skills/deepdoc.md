---
name: deepdoc
description: DeepDoc — Multi-Niche 2D/2.5D Documentary Autopilot & Brand Commercial Video Skill (v1.1.0). Primary focus on gripping 45s-30m documentaries (Finance, Biography, History, Geopolitics, Crime, Tech/Science, Business) with CHAR_XX + LOC_XX reference locking, scene-chained Nano Banana keyframes & start-frame video lock, 30fps optical Smooth V-Zoom + mixed xfade scene transitions, 18 upright animated caption styles (Baloo 2 Devanagari zero-spacing, circular frosted glass pills, \kf gold karaoke), Pillow die-cut 2.5D cutouts, and rotating curated SFX + 48kHz sidechain BGM — plus Brand Commercials & Product/Service Ads (9:16 + 16:9 dual masters, contoured transparent logo bugs, Whisper sync & low-SFX mix).
version: 1.1.0
---

# DeepDoc — Documentary Autopilot & Commercial Ad Video Skill (v1.1.0)

**DeepDoc** is a standalone AntiGem video-production skill and Python backend (`skills/deepdoc/engine.py`).
- **Primary Focus (~75%) — Multi-Niche Documentaries (`45s` to `30 min`)**: Finance, Biography, History, Geopolitics, True Crime, Science/Tech, and Business across `cinematic_2d`, `vox_collage`, `noir_dossier`, and `minimal_editorial` visual presets.
- **Additional Mode — Brand Commercials & Service/Product Ads (`30s–90s`)**: High-converting photorealistic or hybrid `9:16` + `16:9` dual-master ads combining client site/product footage with Google Flow scenes, contoured transparent logo bugs, Whisper-synced frosted glass karaoke captions (`Baloo 2 ExtraBold` / `Montserrat`), trust badges, clickable-style phone CTA bars, and clean End Cards (see `COMMERCIAL_ADS.md`).

## Mandatory Pre-Generation Gate (Check First)

1. **Google Flow Login Check**: Verify login first with `deepx_check_login` (from the `deepx-google-flow` MCP server). If it returns `LOGIN_REQUIRED`, tell the user to sign in once inside the AntiGem Google Flow browser tab and stop.
2. **Interactive Production Gate**: Confirm parameters with the user before generating media:
   - **Project Format**: `documentary` *(Primary Default — 7 niches)* OR `commercial_ad` *(Brand/Product/Service Ad)*
   - **Topic / Brief / Assets**: Documentary topic/script OR business name, logo, phone/CTA, service list & any client photos/clips
   - **Visual Style**: `cinematic_2d`, `vox_collage`, `noir_dossier`, `minimal_editorial` *(documentaries)* or `photoreal_commercial` *(ads)*
   - **Caption & Text Animation**: `mixed`, `doc_glass_pill`, `karaoke_glow`, `vox_highlight`, `typewriter_dossier`, `kinetic_punch`, `viral_reel_pop`, `fade`, `type`, `smooth_popup`, `blur_in`, `bounce_left`, `bounce_right`, `wipe_right`, `wipe_left`, `slide_up`, `flicker`, `none`
   - **Runtime & Clip Mode**: `45s`–`30 min` (`3s`, `4s`, `10s`, `15s` slices for documentaries; `30s`–`90s` beat-locked cuts for ads)
   - **Aspect Ratio**: `16:9` (YouTube), `9:16` (Shorts/Reels/TikTok), or `both`
   - **Language & Voice**: `hindi` / `hinglish` / `english` / `nepali` (`cartesia` / `gemini` / `elevenlabs` / `openai` / `edge` or client audio WAV)
3. **Agent vs. Standard Mode Choice**: Before calling `deepx_generate` (unless already chosen), always ask once: **With Google Flow Agent Mode** (`<=24` prompts/part back-to-back) or **Without Agent Mode (Standard Mode)** (per-beat reference locking + keyframe-first video lock + auto-fallback to Agent on Google blocks).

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
- `SKILL.md` — Complete operational playbook, 11-parameter gate & CLI pipeline
- `COMMERCIAL_ADS.md` — Dedicated high-converting Brand Commercials & Product/Service Ads playbook (`9:16` + `16:9`, logo contouring, Baloo 2 karaoke pills, Whisper sync, CTA end cards)
- `AGENT_RULES.md` — DeepX safety, `30s` polling, `#001_` zero-padded tagging & Anti-Offline memory shield
- `STORY_ENGINE.md` — 7-Act documentary narrative architecture & `CHAR_XX` / `LOC_XX` Bible rules
- `MULTI_DURATION_PACING.md` — `3s` / `4s` / `10s` / `15s` slicing & 12–30m anti-fatigue rules
- `GOOGLE_FLOW_DEEPX_PIPELINE.md` — Flow model table & 4-pass reference-locked `deepx_*` MCP workflow
- `AUTOPILOT_EDITOR_SPEC.md` — Smooth V-Zoom, mixed `xfade` transitions, captions & audio mastering specs
- `THUMBNAIL_ENGINE.md` — High-CTR `16:9` & `9:16` thumbnail formulas & Flow prompt rules
- `QUALITY_CONTROL.md` — 12-Gate strict pre-render & `ffprobe` QA acceptance rules
