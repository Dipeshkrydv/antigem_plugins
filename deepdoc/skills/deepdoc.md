---
name: deepdoc
description: Universal Cinema Story, Documentary & Commercial Video Studio (v3.1.0) across 14 genres & 10 visual styles (Android Phone, Windows, macOS, Linux). Enforces mandatory `engine.py` backend (NEVER bespoke `build_reel.py` slideshows!), viral hook & retention `script-audit`, immutable Character DNA Fingerprints + 5-Lock Consistency across `extension_deepx-google-flow`, `deepx-flow` Chrome Bridge, AND Reference-Locked `image-generator` automatic fallback (zero manual pasting!), 28 bundled studio SFX + 8 genre BGM beds with Beat-Mapped Cinema SFX (`--sfx-intensity cinema`), 14 bundled flat static-bold studio fonts, sub-pixel `yuv444p` crop+lanczos motion, 18-Gate Strict QA, Lock-5 `verify-output`, and 8-check `self-test`.
version: 3.1.3
---

# DeepDoc — Universal Cinema, Character Consistency, Viral Scripting & SFX Video Studio (v3.1.0)

**DeepDoc** is a standalone, cross-platform AntiGem video production studio (`skills/deepdoc/engine.py`) engineered so **Android Phones (Termux / AntiGem Mobile), Windows, macOS, and Linux** produce identical, agency-grade viral Reels/Shorts (`30s–90s`) and Long-Form Films/Documentaries (`2–30 min`) across **14 Universal Genres** and **10 Visual Styles**.

## 🚨 MANDATORY EXECUTION LAW (NEVER BYPASS `engine.py`!)
- **NEVER write disposable `build_reel.py`, `make_video.py`, or raw `ffmpeg -f concat` slideshow scripts!**
- **NEVER ask the user to manually paste prompts, click Enter, or download files from Chrome!**
- **NEVER generate unreferenced scenes or dump 6+ scenes into one blind `image-generator` call!**
- On Turn 1 (or `/plu:deepdoc install`), ALWAYS run `python3 skills/deepdoc/engine.py doctor` (`python` on Windows) — check `saved_voice_keys` so saved API keys (`~/.deepdoc/credentials.json`) are NEVER asked twice, ask the user once for their **Background Music (BGM)** choice (`auto bundled`, `--bgm-audio <custom>`, `--no-bgm`, or `--no-bgm --no-sfx`), and use the full `engine.py` pipeline (`doctor -> keys -> palette-extract -> script-audit -> voice -> script -> storyboard-template -> prompts -> deepx-plan --agent-batch-size 20 -> 5-Lock Generation -> finalize`).

## Core v3.1.0 Upgrades (Universal Crazy Quality)
1. **14 Universal Genres + 10 Visual Styles**: `drama_emotional`, `moral_story`, `thriller_horror`, `mythology_epic`, `sci_fi_fantasy`, `psychology_mind`, `crime`, `finance`, `biography`, `history`, `geopolitics`, `tech_science`, `business`, `commercial` across `sunlit_2d_illustrated`, `anime_cinema`, `cinematic_2d`, `painterly_2d`, `vox_collage`, `noir_dossier`, `minimal_editorial`, `pixel_8bit`, `photoreal_cinematic`, `photoreal_commercial` + custom reference palettes via pure-PIL `engine.py palette-extract`.
2. **Viral Hook & Crazy Story Scripting Engine (`STORY_ENGINE.md` + `engine.py script-audit`)**:
   - 5 scroll-stopping 0–3s hook formulas, zero cliché openers, open-loop re-hooks every 8–12s on Shorts (and 90–120s on Long-Form), `2.0s–3.0s` dynamic beat rhythm (`12–28` crisp scenes on Shorts — NEVER 5-second static slides!), and automated `engine.py script-audit` scoring (`>= 74/100` required before voiceover/art!).
3. **Unbreakable Character Consistency Across ALL 3 Backends (5-Lock + Character DNA Fingerprints)**:
   - Immutable **`character_dna_fingerprint`** (exact age, face, eyes, hair/facial hair, exact outfit colors + accessories) repeated verbatim in every beat prompt without truncation.
   - **3-Tier Zero-Manual Recovery**: Tier 1 `extension_deepx-google-flow` -> Tier 2 `deepx-flow` Chrome Bridge (exact verified schemas: `deepx_upload_character`, `deepx_generate_character`, `deepx_attach_references_batch`, `deepx_flow_agent_dispatch { storyboard_text }`, `deepx_download_media { url, filename }`) -> Tier 3 **Reference-Locked `image-generator` (Nano Banana) automatic fallback** (Pass 1 generates & saves `STYLE_REF_01`, single-frame `CHAR_XX`, `LOC_XX` -> Pass 2 attaches those EXACT local master image files to every Wave-1 & Wave-2 scene!).
4. **Beat-Mapped Cinematic SFX & Sound Design Engine (28 Bundled SFX + 8 Genre BGM Beds)**:
   - Default `--sfx-intensity cinema` automatically matches 10 narrative SFX categories (`intro_pulse`, `dramatic_hit`, `tension_riser`, `emotional_swell`, `clock_tick`, `story_foley`, `transition_whoosh` bridged across `xfade` cuts, `cutout_highlight_soft`, `scene_change_soft`, `zoom_air_soft`) directly to English/Hindi/Hinglish narration & transitions, mastered to `-14.0 LUFS` with smooth sidechain BGM ducking (or pure-VO via `--no-bgm --no-sfx`).
5. **Cross-Platform Parity (Windows + Android Phone + macOS + Linux)**:
   - Windows-safe FFmpeg filter & `concat.txt` path escaping, `python -m edge_tts` auto-fallback, UTF-8 subprocess safety, 14 bundled FLAT static-bold fonts (beat-locked gold captions + optional `--cta` pill), sub-pixel `yuv444p` crop+lanczos motion + Android Anti-LMK OOM Shield, 18-Gate Strict QA, and Lock-5 `verify-output`.

## Detail Guides (in `skills/deepdoc/`)
- `SKILL.md` — Complete operational playbook, Unbreakable Laws & verified CLI sequence
- `STORY_ENGINE.md` — Viral Hook Formulas, Crazy Short-Form & 7-Act Long-Form Scripting + SFX Writing Guide
- `GOOGLE_FLOW_DEEPX_PIPELINE.md` — Exact verified schemas for Tier 1 (`extension_deepx-google-flow`), Tier 2 (`deepx-flow` Chrome Bridge), & Tier 3 (Reference-Locked Fallback)
- `PROMPT_ENGINE_AGENT.md` — Creative Director 4-Section Blueprint & VO-to-Visual Alignment
- `PROJECT_INTAKE.md` — Shared 6-question intake, per-project state & visual reference contract
- `AGENT_RULES.md` — Zero-Manual Recovery, Batching, Android/Windows Safety & Speed Discipline
- `AUTOPILOT_EDITOR_SPEC.md`, `MULTI_DURATION_PACING.md`, `QUALITY_CONTROL.md`, `COMMERCIAL_ADS.md`, `THUMBNAIL_ENGINE.md`
- `../image-story-director/SKILL.md` — Dedicated 5-Lock Consistency-Proof Image-Only Director (v3.1.0)
