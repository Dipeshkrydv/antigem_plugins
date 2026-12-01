---
name: deepdoc
description: >-
  DeepDoc — Multi-Niche 2D/2.5D Documentary Autopilot & Brand Commercial Video
  Skill (v1.0.0). Main focus on 45s-30m animated documentaries (Finance,
  Biography, History, Geopolitics, True Crime, Tech/Science, Business) with
  Reference-Locked Character & Environment Continuity (CHAR_XX + LOC_XX +
  Scene-Chained Nano Banana Keyframes & Start-Frame Video Lock), 30fps Optical
  Frame-Blended Motion & Mixed xfade Scene Transitions, 18 Professional Upright
  Typography & Caption Animations, Pillow Die-Cut 2.5D Cutouts with Slow
  Slide-Up/Fade-In, Rotating Curated SFX Pools & 48kHz Sidechain BGM — plus
  9:16 & 16:9 Brand Commercials & Product/Service Ads (COMMERCIAL_ADS.md).
version: 1.1.0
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

# DeepDoc — Documentary & Brand Ad Production Skill (v1.0.0)

Standalone autonomous documentary and commercial video backend covering **7 universal documentary niches** *(primary focus)* (`finance`, `biography`, `history`, `geopolitics`, `crime`, `tech_science`, `business`), **4 documentary style presets** (`cinematic_2d`, `vox_collage`, `noir_dossier`, `minimal_editorial`), **18 upright caption & text animations** (`mixed`, `vox_highlight`, `doc_glass_pill`, `karaoke_glow`, `typewriter_dossier`, `kinetic_punch`, `viral_reel_pop`, `fade`, `type`, `smooth_popup`, `blur_in`, `bounce_left`, `bounce_right`, `wipe_right`, `wipe_left`, `slide_up`, `flicker`, `none`), plus **Commercial & Service Ad production (`COMMERCIAL_ADS.md`)** in `9:16` and `16:9`.

### Reference-Locked Consistency Law (CHAR_XX + LOC_XX + Keyframe-First — Killer Feature)
- **Never generate recurring character or environment beats without visual reference sheets attached**:
  - **Pass 1** generates & uploads BOTH `CHAR_01..N` turnaround sheets (`media/characters/CHAR_XX.png`) AND `LOC_01..N` master establishing environment plates (`media/environments/LOC_XX.png`) using `Nano Banana Pro`, registers reusable `@CHAR_XX` and `@LOC_XX` handles, and persists `plans/flow_references.json` (scoped cleanly per `project_id`).
  - **Pass 2 (Standard Mode — Two-Stage Scene-Anchor Chaining)**: generates Scene-Opening Anchors FIRST using `[CHAR_XX, LOC_XX]`, then generates follow-up same-scene beats attaching `[CHAR_XX, LOC_XX, sceneAnchorMediaId]` — rendering both `vzoom` stills (`media/clips/`) AND `hero_video` opening keyframes (`media/keyframes/`). Keeps `no_references: true` on abstract maps.
  - **Pass 3 (Standard Mode — Start-Frame Video Lock)**: by default (`keyframe_first: true`), animates every Hero Video directly from its locked `Nano Banana` keyframe (`start_frame`, `VIDEO_START`) so stills and videos share identical face geometry, wardrobe, and 2D linework.
  - **Pass 2 & 3 (Agent Mode)**: splits beats into **contiguous chronological runs** by `[CHAR_XX, LOC_XX]` signature, re-attaches reference chips before EVERY part, and embeds full Character/Environment Bibles in `custom_instructions`.

### Silky 30fps Optical Motion, Mixed Scene Transitions & Professional Typography
- **30fps Optical Smoothness & Frame-Exact Mixed `xfade` Transitions**: Uses `framerate=fps=30` optical linear frame-blending on 24fps->30fps video conversions + `1.85x` supersampled `zoompan=d=1` pushes (eliminating 2px crop steps and frozen tail frames), `2.8x` quintic smootherstep Smooth V-Zoom on stills, and chunked `xfade` transitions (`smoothleft`, `smoothright`, `fade`, `dissolve`, `wiperight`, `wipeleft`, `smoothup`, `hblur`, `fadeblack`, `zoomin`, `circleopen`, plus rhythmic `clean_cut` hits) quantized to integer frames so runtime stays locked to `0.00s` drift.
- **Professional Typography Only**: Upright editorial fonts (`Kohinoor Devanagari` / `Noto Sans Devanagari` + `Manrope` / `Montserrat`), accurate Devanagari grapheme/PIL pill sizing, zero tacky tilts or `//` slashes, and 11 title/overlay animations (`mixed`, `fade`, `type`, `smooth_popup`, `blur_in`, `bounce_left`, `bounce_right`, `wipe_right`, `wipe_left`, `slide_up`, `flicker`).
- **Die-Cut Cutout Cards & Evidence Asset Overlays**: Complete Pillow rendering (`polaroid_pin`, `redacted_dossier`, `metric_badge`, `newspaper_strip`, `evidence_asset`) with white die-cut contours, padded two-tier soft shadows, and **smooth slow slide-up / fade-in** (`slide_fade_up`, `slide_up_slow`, `fade_in`).
- **Rotating Curated SFX Pools + Cohesive BGM**: Uses contextual rotating SFX pools (`camera_shutter` on polaroids, UI pop on metric badges, paper sweeps on dossiers, soft air whooshes on transitions) + unified `48kHz` stereo `sidechaincompress` ducking (`-14 LUFS`).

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
