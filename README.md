# 🎬 Deepesh Autonomous Studios & AntiGem Plugins Repository

[![AntiGem Compatible](https://img.shields.io/badge/AntiGem-Plugins_Ready-brightgreen.svg)](https://github.com/Dipeshkrydv/2d-video-editing-skill)
[![Trendy 3D Animation](https://img.shields.io/badge/Trendy_3D_Animation-v1.3.0_(Mobile_Eco_%26_Zero--Dep)-ff4d6d.svg)](./trendy-3d-animation)
[![2D Engine](https://img.shields.io/badge/2D_Video_Studio-v3.6.0_(6_Styles_%26_Curated_SFX)-blue.svg)](./2d-video-editing-studio)
[![Facebook Engine](https://img.shields.io/badge/Facebook_Automation-v1.9.0-blue.svg)](./facebook-automation)
[![Meta Suite](https://img.shields.io/badge/Meta_Suite_Page_Management-v3.0.0-purple.svg)](./meta-suite-automation)
[![DeepX Flow](https://img.shields.io/badge/DeepX_Google_Flow_Studio-v1.3.0_(Dec_2026_Flow_UI)-orange.svg)](./deepx-google-flow)
[![DeepDoc Skill](https://img.shields.io/badge/DeepDoc_Skill-v3.1.1_(4--5_Min_Fast_Pipeline_%26_Android_Shield)-gold.svg)](./deepdoc)
[![YouTube Automation](https://img.shields.io/badge/YouTube_Automation-v3.2.1-red.svg)](./youtube-automation)
[![Instagram Automation](https://img.shields.io/badge/Instagram_Automation-v1.1.1_(Meta--Safe_%26_Pro_Reels_SEO)-E1306C.svg)](./instagram-automation)
[![Platform](https://img.shields.io/badge/Platform-Android_(Termux)_%7C_Linux_%7C_macOS_%7C_Windows-purple.svg)]()

> Official production-grade plugin suite for **AntiGem**, **Android (Termux)**, and **Desktop**. Includes **Trendy 3D Animation (`v1.3.0`: Mobile Eco-Friendly & Zero-Dependency Android Phone + Desktop 2.5D/3D Cinema Studio — ~50% smaller download, `<55 MB` RAM Eco Mode, `h264_mediacodec` HW probe, thermal pacing, auto scratch cleanup + `studio.py clean`, ZERO `numpy`/Chrome/API keys required, ZERO flat box style, 16 Pure Volumetric 3D/2.5D Styles & `WorldInkPass`)**, **DeepDoc (`v3.1.1`)**, **Instagram Automation, Cover & SEO Studio (v1.1.1)**, **YouTube Automation (v3.2.1)**, **2D Video Editing Studio (v3.6.0)**, **Facebook Automation & SEO Studio (v1.9.0)**, **Meta Suite Page Management (v3.0.0)**, and **DeepX Google Flow Studio (v1.3.0)**.

---

## 🚀 What's New in This Universal Update

### NEW. DeepDoc (`v3.1.1`) + Image Story Director (`v3.1.1`) — Super-Fast 4–5 Min Production, 1-Command `finalize` & Android Phone Anti-OOM Shield
- **5× Faster Google Flow & Post-Production (`core/deepx_bridge.py`, `engine.py`, `GOOGLE_FLOW_DEEPX_PIPELINE.md`, `deepdoc/README.md`)**:
  - Defaults Agent Wave-2 to a single `<=20`-shot session (`--agent-batch-size 20`, `character_names: []`, `download: false` + 1-shot `=s0` 2K harvester) eliminating the 180s `account_circle` modal hang and 9 sequential Agent roundtrips (keeps `<=5` via `--strict-micro-batch` opt-in).
  - Adds 1-command **`engine.py finalize`** (`stage --downloads-dir -> prompts -> verify-media -> timeline -> preview -> qa --strict -> render -> verify-output` in ~25s Desktop / ~90s Android).
- **Cartesia v2025 Cloned Voices, Fast Whisper DP, Gate `G18`/`G06` Lock & Night/Rain Awareness (`core/voice_director.py`, `core/prompt_architect.py`, `core/consistency_audit.py`)**:
  - Auto-resolves user-owned cloned Cartesia voices via `2025-04-16` `?is_owner=true&limit=100` & `?q=<name>` (`{"data":[...]}`), cuts CPU Whisper DP alignment 4× (`beam_size=1`, Desktop `base -> tiny -> small`, Android `tiny -> base`), preserves `(Unified) Palette [PALETTE_...]` + style lock + `@STYLE_REF_01` unconditionally on >2200-char prompts, and lowers consistency threshold to `54%` for motivated night/rain/flashback beats.
- **Turbo FFmpeg Rendering & Unbreakable Android Phone Shield (`core/render_pipeline.py`, `core/motion_graphics.py`, `core/platform_env.py`)**:
  - Pre-scales 2K/4K source stills ONCE via Pillow (`_prepare_cached_still_for_ffmpeg`), passes `-framerate {fps}` before `-loop 1`, live-probes HW encoders (`h264_videotoolbox` / `h264_nvenc` / `h264_mediacodec` at 256×256 to catch proot-Ubuntu MediaCodec JNI failures), and uses RAM-safe `yuv420p` + `fast_bilinear`/`bicubic` on Android (`DEEPDOC_MOBILE=1`) with exact 4 GB / 6 GB / 8 GB+ worker & oversample tiers.

### NEW. Trendy 3D Animation (`trendy-3d-animation v1.3.0`) — Mobile Eco-Friendly & Zero-Dependency Android Phone + Desktop 2.5D/3D Cinema Studio
- **Mobile Eco-Friendly Edition (~50% Smaller Download, `<55 MB` Peak RAM, Battery & Thermal Shield)**:
  - Compact audio kit cuts the entire plugin from `17 MB` → **`8.9 MB`** (`~5.5 MB` ZIP) with zero quality loss under narration.
  - True **`--eco` mode** (auto-selected on low-RAM `<=4.5 GB` or low-battery `<=25%` Android phones): live hardware encoder probe (`h264_mediacodec` on Android / `h264_videotoolbox` on macOS / `libx264 ultrafast -threads 1` fallback), `os.nice(10)` gentle CPU scheduling, 12ms thermal micro-pacing every 15 frames on Android, lazy 2-slot LRU background cache (`<55 MB` peak RAM), low-RAM `24 kHz` internal audio mix (mastered to 44.1 kHz `-14 LUFS`), `320 MB` WebGL V8 cap preserving `WorldInkPass` outlines, automatic temp cleanup (`mix_raw.wav`, `vo_cartesia.wav`, `vo_say.aiff`), and `studio.py clean`.
- **Works Smoothly Everywhere With ZERO Heavy Requirements**: Runs with **ZERO `numpy`**, **ZERO `scipy`**, **ZERO Chrome**, **ZERO Node.js**, **ZERO `npm install`**, and **ZERO API keys**! Includes embedded pure-Node RFC-6455 WebSocket (`MiniWS` w/ full `onopen`/`onmessage`/`onerror` handler parity), **5-Tier Offline-Safe Voiceover Waterfall**, and upgraded `studio.py doctor` (RAM, Battery %, Eco Profile, live HW Encoder & storage size).
- **100% Pure Volumetric 3D/2.5D Styles (ZERO Flat Box Style!)**: Completely removed `box_3d` & `box_studio`. Covers **16 Official Styles** (`toon_short_3d`, `anatomy_3d`, `psychology_3d`, `documentary_3d`, `movie_explain_3d`, `mythology_3d`, `anime_3d`, `stickman_3d`, `puppet_3d`, `sticker_3d`, `vox_3d`, `doodle_3d`, `noir_3d`, `arcade_3d`, `survival_3d`, `blocky_story`), 8 Rigs, 33 Packed 360° Worlds, 62 Props (+ `.glb`), 9 In-World Action FX, Still-to-Film `depthshot.js`, `studio.py watch`, 7 `trendy3d_*` MCP tools, and 9-Gate Release Verification (incl. live `IS_MOBILE=1`, `TRENDY3D_ECO=1`, blocked-`numpy` Android test!).

### PREV. DeepDoc (`v3.1.0`) + Image Story Director (`v3.1.0`) — Universal 14-Genre Cinema, Unbreakable Character Consistency, Viral Hook Scripting & Beat-Mapped SFX
- **Universal Crazy Cinema Across 14 Story Genres & 10 Visual Styles (`core/niches.py`, `core/script_agent.py`, `core/prompt_architect.py`)**:
  - Expands beyond documentaries to **14 complete genres** (`moral_story`, `drama_emotional`, `thriller_horror`, `mythology_epic`, `sci_fi_fantasy`, `psychology_mind`, `finance`, `crime`, `biography`, `history`, `geopolitics`, `tech_science`, `business`, `commercial`) and **10 visual styles** (adding `anime_cinema` alongside `sunlit_2d_illustrated`, `cinematic_2d`, `photoreal_cinematic`, `vox_collage`, `noir_dossier`, `minimal_editorial`, `watercolor_storybook`, `comic_noir`, `pixel_8bit`).
  - **Viral Hook & Retention `engine.py script-audit` (0–100 Score)**: Scores opening 3-second hook strength, bans cliché openers (*"Ek gaon mein..."*, *"Once upon a time..."*), enforces mid-story open-loop pivots, verifies spoken word-to-duration pacing (`1.8s–3.2s` visual cuts — zero 5s static slideshows!), and checks narration for SFX-triggerable action cues before a single image is generated.
  - **Immutable Character DNA Fingerprints & Zero-Manual 3-Tier Consistency Recovery (`core/deepx_bridge.py`, `core/prompt_architect.py`)**: Expands per-character lock text to 185-char immutable DNA fingerprints (face + skin + exact hair + exact wardrobe + signature accessory), enforces `STYLE_REF_01` + single-frame `CHAR_XX` + `LOC_XX` + `ANCHOR_SCENE_01` across **Tier 1 (`extension_deepx-google-flow` MCP)**, **Tier 2 (`deepx-flow` Chrome Bridge with exact verified tool schemas)**, and **Tier 3 (Reference-Locked `image-generator` auto-fallback passing `STYLE_REF_01` + `CHAR_XX` + `LOC_XX` + `ANCHOR_SCENE_01` to every shot)**. Automatically detects and recovers from Flow Bridge `standby`, `projectId: null`, and UI submit-stuck errors — strictly ZERO asking users to manually paste or click Enter.
- **Beat-Mapped Cinema SFX Engine — 28 Bundled Studio SFX + 8 Genre BGM Beds (`core/audio_director.py`, `assets_manifest.json`)**:
  - Ships **36 bundled studio audio tracks** (28 crisp 48kHz stereo SFX across `impact/`, `riser/`, `whoosh/`, `ui/`, `camera/`, `click/`, `pop/` + 8 genre BGM beds including `history_serious`, `action_drums`, `dark_synth`, `emotional_piano`, `crime_tension`, `documentary_pulse`, `corporate_modern`, `tech_electronic`).
  - New `--sfx-intensity auto|cinema|dynamic|subtle` maps **10 narrative SFX categories** (`intro_pulse`, `dramatic_hit`, `tension_riser`, `emotional_swell`, `clock_tick`, `story_foley`, `transition_whoosh` bridged `-0.10s` across `xfade` cuts, `cutout_highlight_soft`, `scene_change_soft`, `zoom_air_soft`) directly to English/Hindi/Hinglish narration keywords, explicit beat `sfx_cue`, story roles, and cut transitions with adaptive cooldown (`2.0s–2.6s` on Shorts/Reels -> 7–15 clear cinema hits, `4.5s–6.5s` on Long-Form).
- **Bulletproof Windows 11 + Android Termux + macOS/Linux Parity (`core/render_pipeline.py`, `core/voice_director.py`, `core/motion_graphics.py`, `tests/release_gate.py`)**:
  - Fixes Windows FFmpeg filter path escaping (`\` -> `/` before escaping `:`), POSIX `concat.txt` paths, `sys.executable -m edge_tts` fallback when `edge-tts.exe` is not on PATH, UTF-8 subprocess decoding (`encoding="utf-8", errors="replace"`), and `C:/Windows/Fonts` discovery — keeping all v3.0.0 Phone-First features (`14` flat static-bold fonts, sub-pixel `yuv444p` crop+lanczos motion, Android Anti-LMK OOM Shield, Lock-5 `verify-output`, `18-Gate Strict QA`) and upgrading `engine.py self-test` to an **8-check automated release gate**.

### PREV. DeepDoc (`v3.0.0`) + Image Story Director (`v3.0.0`) — Phone-First Cinema Parity & 5-Lock Consistency-Proof Studio
- **100% Android Phone (Termux / AntiGem Mobile / proot) & Desktop Cinema Parity (`core/platform_env.py`, `core/motion_graphics.py`, `core/captions.py`)**:
  - **Built-In Sparrow/Train Cinema Craft (`sunlit_2d_illustrated`, `--editorial-mode cinema_story`, `--preserve-palette`, `--beat-sync`)**: Eliminates auto-spammed bubbles/cards on illustrated moral stories, preserves exact sunlit/custom reference palettes (zero dark vignette mud!), natively reads `plans/vo_beat_sync.json` cut points + camera choreography (`push_in`, `push_in_low`, `pull_out`, `pan_lr`, `pan_rl`, `tilt_up`, `tilt_down`), and replaces slow/high-RAM `zoompan` with sub-pixel **`yuv444p + bilinear + quintic smootherstep dynamic crop + lanczos`** (~3x faster, ~60% less RAM, zero jitter!).
  - **14 Bundled FLAT Static-Bold Studio Fonts & Gold-Standard Subtitles**: Prioritizes static bold TTF (`NotoSansDevanagari-Bold`, `Manrope-Bold`, `Baloo2-Bold`, `Montserrat-Bold` — zero Android `libass` subdir errors, zero thin Variable Font drift, zero Devanagari tofu!), strictly locks captions to `beat_index` (zero cross-cut bleed!), scales cleanly to 9:16 mobile Reels/Shorts safe zones (`76px`, `margin_v=325px`), adds lookahead soft-visible golden highlighting + Hindi/English power words (`--power-words`), and supports optional sky-zone CTA pills (`--cta "Subscribe @handle"`).
  - **Bundled 13-Track BGM/SFX Kit + Clean Pure-VO Mode (`--no-bgm --no-sfx`) + Android Anti-LMK OOM Auto-Recovery**: Fixed the `asplit` filtergraph crash on pure-VO/no-BGM setups, fixed Gemini TTS reading UI instructions aloud, added pure-PIL fallback in `consistency_audit` (zero crash without `numpy`) & FFmpeg video-frame fallback without `cv2`, and added automatic low-RAM OOM retry (`-threads 1`, `oversample=1.22`) alongside adaptive mobile worker capping (`1` on `<=4.5GB`, `2` on `6GB+`, `xfade_chunk_max=5`, Whisper `base -> tiny`).
- **5-Lock Consistency-Proof Pipeline & Automated Pre-Release Self-Test (`core/deepx_bridge.py`, `core/render_pipeline.py`, `tests/release_gate.py`)**:
  - **Lock 1 (`engine.py palette-extract`) + Lock 2 (Wave-1 Pilot `ANCHOR_SCENE_01`) + Lock 3 (Signature-Grouped `<= 5` Micro-Batches)**: Samples exact hex swatches from reference images (pure PIL), feeds `--custom-palette` cleanly into `STYLE_REF_01`/`CHAR_XX`/`LOC_XX`, bans 4-panel split turnaround sheets everywhere, and groups Agent Mode Wave-2 prompts strictly by exact `(STYLE_REF_01, CHAR_XX, LOC_XX, ANCHOR_SCENE_01)` signature into `<= 5`-shot micro-batches (`Batch A`, `Batch B`, `Batch C1/C2`…) — eliminating character/location bleed!
  - **Lock 4 (`engine.py verify-media`) + Lock 5 (`engine.py verify-output`) + Automated Regression Gate (`engine.py self-test`)**: Scans `media/clips/`, `media/scenes/`, and `media/masters/`, passes Style-Aware **18-Gate Strict QA (`G01–G18`)**, runs post-render `ffprobe` + `-14 LUFS ebur128` + `blackdetect` + 6-frame `output/qa_frames_strip.jpg`, and ships a 6-check **`engine.py self-test`** verifying Android Mobile + Desktop CPU + pure-PIL + MCP schemas + real renders before every release!

### NEW. Instagram Automation, Cover/Thumbnail & Pro Reels SEO Studio (`instagram-automation v1.1.1`)
- **Fast, Human-Like Desktop & Phone Desktop Mode Publishing (`ig-web.js`, `ig-business-suite.js`, `worker.js`)**: Natural off-center pointer/touch taps (`pointerover → pointerdown → mousedown → focus → pointerup → mouseup → click`), Gaussian bell-curve pacing, `980px` Phone Desktop Mode collapsed icon-only sidebar support, top-docked scale-clamped Lock HUD (`Pause`/`Resume`/`⇅ Dock`/`Unlock`) that resets cleanly across consecutive uploads and never overlays login forms (`email`/`pass` detection), stale modal self-healing, auto-dismissal of `"Video posts are now shared as reels"` (`OK`) & cookie popups, detached Reel cover file-input upload, safe `save_draft: true` routing (never clicks live `Share`), and Proof Screenshots after every publish.
- **Pro 2026 Reels Video SEO & Multi-Source Trend Engine (`ig-seo-studio.js`, new `instagram-reels-video-seo` skill)**: 7-archetype Viral Hook Engine generating 5 ranked `<=125`-char A/B hooks in **English, Hinglish & Hindi**, **5-Surface Search Entity Map** (Spoken ASR cues, On-Screen OCR Hook, Caption Line 1, Accessibility Alt Text `<=100` chars, 3–5 Tiered Niche Hashtags), **0–40s Reel Retention Script Blueprint**, **6-Dimension Caption Audit Scorecard + 1-Click `auto_fixed_caption`**, Google + YouTube Video Suggest (`ds=yt`) Keyword Research, and multi-source keyword-aware Trend Radar (**Google Trends RSS + Google News RSS + Hacker News + X Trends**).
- **Native MP4/WebP Spec Inspector & DeepX Google Flow v1.3.0 (`ig_inspect_media`, `deepx_ig_generate_cover`, `deepx_ig_generate_design`, `deepx_ig_generate_reel`)**: Natively parses MP4 `tkhd`/rotation/`soun`/codec (reports resolution, `9:16` aspect, silent/horizontal warnings) and all WebP (`VP8`/`VP8L`/`VP8X`) formats, locks `9:16` Reel Covers inside the center `4:5`/`1:1` Profile Grid Safe Zone (preserving `#1` rankings), and runs on built-in DeepX v1.3.0 (Nano Banana 3 → 2.1 → Pro → 2 Lite + Omni Flash 1.2).
- **Ironclad Meta Account Safety Governor (`ig_safety_settings`)**: Strictly ZERO prohibited bots, hard daily ceilings (`<=5` Feed, `<=4` Reels, `<=10` Stories) with 4-week warm-up (`2→3→4→5`), upfront engagement-bait & banned-hashtag firewall on both `ig_publish*` and `ig_schedule`, 30-day SHA-256 anti-duplicate ledger, and instant Meta warning/checkpoint circuit breaker.

### NEW. YouTube Social Media Manager, Channel Setup & Natural Processing Engine (`youtube-automation v3.2.1`)
- **Fixed 7-Step Upload Rulebook & Plain-Language User Prompting (`skills/youtube-upload-rules.md`, `worker.js`, `yt-studio.js`)**: Enforces one explicit upload rulebook from Channel Gate to SD/Checks wait and proof, and turns every user-needed block (sign-in, channel creation/confirmation, phone verification, paused lock, missing/invalid file paths, `>2MB` thumbnails, daily quota/cooldown/duplicate guard, Studio Checks warning, missing video ID/update fields/batch timing/reply text) into clean structured `needs_user_input: true` + `user_message` prompts instead of harsh raw JS error stacks.
- **Channel Creation, Branding Media, Studio Setup & Fixed SEO Knowledge (`yt_setup_channel`, `yt_playlists`, `youtube-channel-setup-seo`)**: Creates new YouTube/Brand channels, audits & configures `/editing/profile` (Name, `@handle`, About Description 125-char hook, Contact Email, **Profile Picture `avatar_path`**, **Banner `banner_path`**, and **Video Watermark `watermark_path`**), reads **Feature Eligibility** (`Standard / Intermediate phone verification / Advanced`), configures **Settings → Channel Keywords (`8–12` focused terms) & Upload Defaults (Basic + Advanced Category/Language/Comments)**, and builds topical **Playlists**.
- **Video Elements, A/B Test & Compare Thumbnails & Calm UI Pacing (`yt_publish`, `yt_update_video`, `yt_publish_batch`)**: Supports `thumbnail_paths` (2–3 variants via Studio **"Test & compare"** with graceful fallback), Step 2 **Info Cards (`cards_video`)**, **End Screens**, **Subtitles**, and Shorts **Related Video (`related_video`)**, limits auto-generated tags to **5–10 high-signal search phrases (`<= 260` chars)** without loose filler words, paces `<ytcp-chip>` insertion cleanly, and waits through `Uploading 100%` → **SD Processing** → **Checks** cleanly (`wait_for_processing: true`, `wait_for_checks: true`).

### NEW. DeepX Google Flow (`v1.3.0`) + Standard Mode, Instant Paste & Smooth Character Lock (`2D Studio v3.6.0`, `Meta v3.0.0`, `FB v1.9.0`, `YT v2.0.4`)
- **Standard Mode & Instant Non-Agent Prompt Paste (`page-helpers.js v35`, `deepx-agent-page.js v20`, `flow-client.js`)**: Fixes `promptEl()` leaking into Agent panels, adds instant synchronous `execCommand('insertText')` first-pass paste without premature `blurAll()` disabling Send, fixes `tapPoint()` on collapsed 0-width `ProseMirror` composers, improves Agent slide-out isolation & `agentOff()`, and waits cleanly for controls after Video/Image mode toggles.
- **Smooth Character Generation & Auto-Select Reference Lock (`flow-workflows.js`, `flow-client.js`, `deepx-agent.js`, `deepx-core.js`)**: Fixes Character Studio `button[aria-label="Edit name"]` async mount before clicking `Done`, scans `Add (+) -> Characters` menus with `<mat-icon>` ligature stripping, resolves `@character` handles against library & native characters before local filesystem `stat`, supports `flow-character-chip` / `[data-type="mention"]` chips in `attachLibraryAssetBatch` & `validate()`, and forwards `character_names` + `hero_references` uniformly.

### PREV. DeepX Google Flow (`v1.2.8`) + DeepDoc (`v2.4.0`) + Suite Model & MCP Sync (`2D Studio v3.5.8`, `Meta v2.9.8`, `FB v1.8.8`, `YT v2.0.3`)
- **DeepX Google Flow Dec 2026 UI & 4-Model Quota Cascade (`page-helpers.js v34`, `deepx-agent-page.js v19`, `deepx-core.js`, `flow-client.js`, `deepx-bundle.js`)**:
  - Upgrades default image model to **`Nano Banana 3`** with automatic orderly quota cascade **`Nano Banana 3 -> Nano Banana 2.1 -> Nano Banana Pro -> Nano Banana 2 Lite`** (`auto_fallback_model: true`), active video models **`Omni Flash 1.2`** & **`Veo 3.1 - Lite`**, and `macaron_cookie` handling.
  - Fixes Dec 10 Flow UI selector collisions (`button[aria-label="Select model family"]` vs `Aspect ratio`, `[role="menuitemradio"]`, `settingsPane` exclusion in `menu()`, `flow-agent-panel`, `flow-creative-agent-prompt-box`, header `Agent settings`), plus `deepx_model_status`, `flow_report_quota_and_fallback`, `flow_get_ui_diagnostics`, and `flow_highlight_controls`.
  - Migrates `facebook-automation/mcp_server/deepx_meta_bridge.py` away from legacy port `8792` directly to AntiGem's built-in MCP endpoint (`127.0.0.1:8865/mcp?extension=facebook-automation`).
- **DeepDoc `v2.4.0` Intake, Real-Time Trends, Google AI Studio & Flexible Scene-Gap Engine (`deepdoc/skills/deepdoc/engine.py`)**:
  - Adds non-repeating **6-question intake** (`PROJECT_INTAKE.md`), real-time multi-source **Trends Engine** (`core/trends.py` — Google Trends RSS, Google News RSS, X Trends, Reddit RSS, Wikipedia via `engine.py trends`), **`pixel_8bit`** + `--custom-style` / `--custom-palette` / `--custom-bg`, **Google AI Studio expressive script formatter** (`engine.py aistudio-script` + automatic `silenceremove` audio ingest via `--input-audio`), and **Image-Only sequential mode** (`--generation-pipeline image_only --scene-gap <0.5|1.2..4.5|custom>`) with VO-matched emotion, pose, expression, location, and props across every prompt via `extension_deepx-google-flow` MCP.

### PREV. Android Phone Upload Engine + Dec 2026 Google Flow UI Update (`youtube-automation v2.0.2`, `meta-suite-automation v2.9.7`, `facebook-automation v1.8.7`, `deepx-google-flow v1.2.7`, `2d-video-editing-studio v3.5.7`)
- **Bulletproof Android Phone Uploads (YouTube Studio, Meta Business Suite & Facebook)**:
  - Added Tier 1 **CDP `DOM.setFileInputFiles`** with automatic `files[0].size > 0` verification for any video/thumbnail/SRT size (zero base64 RAM crash, no Android OS file picker popup).
  - Fixed YouTube Studio upload dialog scoping (`findUploadDialogScope()` checks open `ytcp-uploads-dialog` before open `tp-yt-paper-dialog`), removed silent fake-successes, added exact-target `composedPath()` touch verification (`ytArmTapProbe`), pill + blocker pass-through (`ytWithBlockerPass`), mobile `"Continue to Studio"` auto-dismissal, and `?d=ud` direct upload fallback.
  - Upgraded Meta Business Suite (`meta-bs.js`) and Facebook (`worker.js`) with Tier 1 CDP `DOM.setFileInputFiles`, Android-safe `1 MiB` IPC chunks / `18 MiB` mobile base64 ceiling, Shadow-DOM point-safe `chrome.antigem.uploadFiles` (`method: "auto"`), and expanded `/sdcard/Movies`, `DCIM/ScreenRecorder`, `Videos`, and `~/.antigem/uploads` discovery.
- **Dec 2026 Google Flow UI Fixes (`page-helpers.js v33`, `deepx-agent-page.js v18`, `flow-client.js`)**:
  - Supports Flow's 14-item Image Aspect Ratio dropdown (`button.aspect-ratio-menu-trigger`) + semantic aliases, separates `findModelButton()` from `findAspectButton()`, adds dynamic model menu fallback, `shownEditor()` (for 0-width compact `ProseMirror`), `clearStuckLoader()`, and instant `insufficientCredits` detection.
- **Upgraded YouTube Thumbnail Pipeline (`deepx_yt_generate_thumbnail` + `scripts/render_thumbnail.py`)**:
  - Automatic Standard → Agent Flow fallback + zero-stall `--video` sharpest-keyframe and `--gradient` studio fallbacks; bold scalable `.ttf` uppercase typography with thick dark stroke outline, drop shadow, directional scrim, and exact `1280x720` `<2MB` JPEG output.

### NEW. YouTube Automation (`v2.0.0`): Live Competitor SEO Engine + True Android Screen Lock
- **Real-Time YouTube Suggest + Live Competitor & Gap Analyzer (`yt_competitor_analysis`, `yt_seo_from_transcript`, `yt_seo_optimize`)**: Fetches live ranking YouTube competitors + optional public `@channel` comparisons (zero OAuth), identifies untapped Android/$0/Hindi content gaps, filters foreign regional tags, and ranks real-time Suggest queries strictly by relevance to your main topic.
- **Zero-Slop Viral Titles & Natural Keyword-Woven Descriptions**: Generates punchy mobile-safe (`<=60` chars) Browse/Search titles with non-overlapping thumbnail hooks, and weaves live search keywords cleanly inside natural prose, Resources, Watch-Next links, Chapters, and FAQ (`<=5,000` chars, zero comma-dump spam).
- **True Android Touch-Blocking Screen Lock + Desktop-Mode Smoothness (`ytInstallInPageShield`, `ytWithBlockerPass`, `ytTrustedTap`)**: Detects Android reliably even under spoofed Desktop Mode UAs via `getPlatformInfo` + touch capability, installs `#ag-yt-deep-lock-blocker` + scaled HUD (`MutationObserver` SPA guard) blocking accidental human taps while yielding transparently for programmatic taps/choosers, fixes `#ag-yt-deep-lock-dock`, skips slow `captureVisibleTab` on Android fractional taps, and preserves `<=40 MiB` copy-paste video upload.

### NEW. DeepDoc (`v1.1.0`): Standalone Documentary & Brand Ad Production Skill
- **Main Focus — Multi-Niche Documentary Production (`45s–30 min`)**: Finance, Biography, History, Geopolitics, True Crime, Tech/Science, and Business (`cinematic_2d`, `vox_collage`, `noir_dossier`, `minimal_editorial`) with `CHAR_XX` + `LOC_XX` Reference Locking, Scene-Chained `Nano Banana` Keyframes & Start-Frame Video Lock, `30fps` Optical Motion + `2.8x` Quintic Smooth V-Zoom, Mixed `xfade` Scene Transitions, `18` Upright Caption & Text Animations, Pillow Die-Cut 2.5D Cutouts, Rotating Curated SFX + `48kHz` Sidechain BGM, and 12-Gate Strict QA (`deepdoc/skills/deepdoc/engine.py`).
- **Additional Mode — Brand Commercials & Product/Service Ads (`30s–90s`)**: Full `9:16` + `16:9` dual-master ad blueprint (`COMMERCIAL_ADS.md`) combining real client footage/photos with photorealistic Google Flow clips (`Omni Flash 1.2`), contoured transparent logo bugs, Whisper-synced `Baloo 2 ExtraBold` frosted-glass karaoke pills (`\kf`), phone CTA pills, and clean End Cards.
- **Standalone Skill Design**: Works out of the box alongside `deepx-google-flow` MCP via `get_skills` / `get_skill { name: "deepdoc" }`.

### 000. DeepX Engine v1.2.5: Reliable Bidirectional Agent ↔ Standard Mode Switching (All 4 Plugins)
- **Fixes Agent Mode ↔ Standard Mode transitions** across **DeepX Google Flow Studio (v1.2.5)**, **2D Video Editing Studio (v3.5.6)**, **Facebook Automation (v1.8.5)**, and **Meta Suite Page Management (v2.9.5)**.
- **MAIN-world Agent controller (`deepx-agent-page.js` v11)**: Reliable expanded side-panel detection (`flow-agent-side-panel` / `.agent-panel-animation-container`), spark-switch / legacy pill deactivation, visible non-panel composer preference, Standard `button.settings-trigger-button` exclusion from Agent settings, and sub-editor guards.
- **Native Flow helper (`page-helpers.js` v24) + `FlowClient.ensureStandardMode`**: Closing Agent Mode automatically shuts expanded side panels, toggles spark switch/pill off, invalidates stale settings caches, waits cleanly for Standard `Settings trigger` + main composer readiness, and serializes `flow_agent_toggle` / `flow_agent_configure` / `flow_agent_set_instructions` calls (`deepx-agent.js`).
- **Skills & Playbooks synced** across all 4 plugins (`deepx-mcp`, `deepx-google-flow`, `2d_video_editing_studio`, `google_flow_rapid_dispatch`, `hindi-2d-spy-documentary`, `gemini-storyboard-director`, `matanyone-video-matting`, `retro-8bit-arcade-style`, `vox-doc`, `stickman-hybrid`, `xdeepfreevideogeneration`, `facebook-automation`, `facebook-seo`, `meta-suite-automation`, `meta-autopilot`).

### 00. 2D Video Editing Studio v3.5.5: Curated Zero-Duplicate SFX Library & `CATALOG.tsv`
- Replaced legacy SFX with **223 curated, deduplicated, single-hit Foley SFX** across 6 categories (`camera/`, `click/`, `pop/`, `riser/`, `ui/`, `whoosh/`), indexed with loudness offsets and peak timings in `2d-video-editing-studio/audio/CATALOG.tsv`.
- Upgraded `core/mix.py` (`auto_generate_cues`, `catalog()`, `ROLLING`) with style-aware SFX pools and strict anti-repeat rotation so consecutive cues never reuse the same sound.
- Updated `AGENT.md`, `AGENTS.md`, `CLAUDE.md`, `GEMINI.md`, `SKILL.md`, `README.md`, templates, and tests to enforce the new library.

### 0. Meta Suite v2.7.0: Meta's own scheduler (Business Suite Planner)
- **`fb_meta_connect`** (one-time, official Graph API): scheduled Page posts are created in Meta's own scheduler and **Meta publishes them**: they show in Business Suite > Planner, no browser automation runs at posting time, and the device can be off.
- **`fb_schedule_bulk {publish_first_now:true}`**: post #1 goes out immediately, the rest are scheduled by the Page Safety Governor (up to 30/day, warm-up, even spacing) and handed to Meta about 3 per minute, up to 28 days ahead (later ones are handed over automatically).
- Pause or any Meta warning **pulls future posts back from Meta**; cancel/reschedule also update Meta. Reels, stories, profiles and groups keep posting from the device.

### 0. Meta Suite v2.6.0: 30 Page posts/day, ban-safe
- **Pages: up to 30 posts/day**, spread evenly (about 30 min apart over 07:00-23:00), never back-to-back. A 4-week warm-up (6 → 14 → 22 → 30) raises volume gradually; raising the limit later warms up again from today's level.
- **Personal profiles: max 3 posts/day**, 2 h apart. High volume is for Pages only.
- **Step-down after a warning:** resuming after a Meta warning halves the daily volume and restarts the warm-up.

### 0. Meta Suite v2.5.0: Bulk Safe Scheduler + Page Safety Governor
- **`fb_schedule_bulk`** schedules 1-500 posts in one call (a week or a month of content) and spreads them out automatically: 100 posts at the default 3/day = about 34 days.
- **Page Safety Governor** (always on): default 3 posts/day, up to **15/day** for photo Pages with an automatic weekly warm-up (6 → 9 → 12 → 15), 2 reels/day, 3 stories/day, 2 h between posts (auto-fits at high volume, never under 45 min), posting only 08:00-22:00, random ±10 min timing, duplicate captions, repeated images (even renamed) and missing files rejected up front. Change it with `fb_safety_settings` (it can only be made stricter than the hard limits).
- **No catch-up bursts:** if AntiGem was closed, overdue posts move to the next safe slots instead of posting back-to-back. At most one post per scheduler tick.
- **Auto-pause on any Meta warning** (temporarily blocked, "we limit how often", checkpoint, community standards, restricted): the queue *and* manual posting stop until the user resumes with `fb_manage_queue {action:"resume"}`. 3 failures in a row pause for 6 h. Interrupted posts are never re-posted blindly.
- Fixed: `fb_schedule` with `schedule_time_iso` (the documented argument) saved an invalid time and never published.

### 0. Shared Flow tab fix: no more "Another extension is attached to this tab" (Flow Studio v1.2.1 · 2D Studio v3.5.2 · Facebook v1.8.2 · Meta Suite v2.5.0)
- The DeepX engine used to attach the browser debugger to the Google Flow tab and **never release it**, so whichever plugin reached Flow second failed. The debugger is now only held for the few seconds a file upload needs it and is always released afterwards.
- If another plugin or extension still holds the tab, uploads fall back to AntiGem's native `uploadFiles` (no debugger) and then to a private Flow tab of the same project. Generation itself never needs the debugger.
- Each plugin also releases debugger locks left by its older versions, and a tab-lock error is retried once automatically before anything is reported.
- Facebook Automation and Meta Suite lease the Facebook tab's debugger per operation the same way, so they no longer block each other.

### 0. DeepX engine now built into 2D Studio (v3.5.1) & Facebook Automation (v1.8.1)
- The old Google Flow paths (`flow-auto`, the 8792 DeepX Chrome bridge, external image tools) are replaced by the built-in **DeepX Google Flow engine**.
- **2D Video Editing Studio:** `studio_generate_assets` checks the Google login, asks the last question (*with Agent Mode or without*), then generates every ELEMENTS.tsv asset on autopilot into `elements/raw/<name>`.
- **Facebook Automation:** AI thumbnails, Reel covers and post designs through `deepx_generate` with the same login check, mode question and automatic Agent fallback.
- **Meta Suite Page Management (v2.4.1):** repaired. Its worker was a copy of the Facebook worker, so 8 tools had no code and every "page" post went to the personal profile. It now posts AS the managed Page (auto Page discovery + Page switch), has a working queue manager, viral SEO, algorithm audit and live trend radar, and generates designs, thumbnails and videos with the built-in DeepX engine.

### 00. Google Flow November 2026 update (all DeepX-powered plugins)
- **Agent spark switch**: Flow moved the Agent into a spark switch inside the prompt box, next to the generate button. The shared DeepX engine (Flow Studio v1.2.0, 2D Studio v3.5.1, Facebook v1.8.1, Meta Suite v2.4.1) now finds and flips it; the old Agent pill still works.
- **Quick answers above the prompt box**: when an approval or question waits in the compact reply, DeepX opens **Use side panel** once and keeps autopilot running. New tool `deepx_flow_agent_open_chat`.
- **Semantic project search**: new `deepx_search_assets` tool returns exact matches (name / prompt) first, then Flow's **Similar results** from the image or video content (color, subject, mood).
- Flow's faster Agent model and improved Tool Builder are documented in the skills; the 24-items-per-request split is unchanged.

### 0b. DeepX Google Flow Studio (v1.2.0)
- The DeepX Google Flow Chrome extension, rebuilt as an AntiGem plugin: every feature is an MCP tool and a skill, with no side panel, bridge or setup.
- **Mode question first:** before any generation the assistant asks *Agent Mode or Standard mode (without Agent)?*, then calls `deepx_generate` instantly.
- **Agent Mode 24-per-part queue:** 25 to 5000 prompts are split into parts of ≤24 and pasted back-to-back into Google Flow Agent, with auto-approvals and auto-answered Agent questions.
- **Unusual-activity fallback:** when Google blocks standard generation ("unusual activity", extension, captcha), the blocked prompts are re-sent through Agent Mode automatically.

### 1. Meta Suite Page Management (v2.1.0)
- 📌 **100% Focused on Facebook Page Management**: Dedicated to managed Facebook Pages via Meta Business Suite (`business.facebook.com`), keeping personal profile workflows strictly isolated in Facebook Automation.
- 📋 **Strict 6-Step Sequential Order Execution Rule**:
  1. *Step 1*: Meta Business Suite Login & Session Verification (`business.facebook.com`).
  2. *Step 2*: Managed Facebook Page Target Selection (`target_type="page"`, `target_id="me"` or explicit ID).
  3. *Step 3*: Content Preparation & Anti-Duplicate Check (Title, formatting, 3–6 hashtags, SHA-256).
  4. *Step 4*: In-Memory Asset & Custom Thumbnail / Cover Injection (DataTransfer RAM, Video/Reel panel).
  5. *Step 5*: Anti-Ad Organic Shield Verification ("Make this an ad post" strictly OFF).
  6. *Step 6*: Synthetic Paste & Final Publish or Schedule (<100ms clipboard paste).
- 🎨 **Official Brand Logo & Extension Icons**: Properly tracked brand icon and extension assets for crystal-clear visual identity in AntiGem.
- 🔒 **Zero Data Leakage**: Complete production privacy sanitization across all skills, rules, and scripts.

### 2. Facebook Automation & SEO Studio (v1.7.0)
- 🚫 **Anti-Comment Firewall**: Strict multi-attribute selector protection prevents accidental post caption injection into feed comments.
- 🎬 **Reel Auto-Wizard & Video Event Dispatch**: Dispatches native `input`/`change` events on `/reels/create` file inputs so React initiates upload processing immediately, keeping the wizard active and unblocking "Next" and "Publish" buttons.
- 🖼️ **Thumbnail & Cover Uploader**: Direct upload for custom Reel and Video thumbnails via Video Options / Cover panel with active click event delegation.
- 🏷️ **Viral SEO Engine**: Pre-trained viral hooks, micro-bullets, and retention-focused hashtags.

### 3. 2D Video Editing Studio (v3.4.0)
- 🎨 **NEW in v3.4.0: 6 Official, Fully-Specified Styles**: Vox/Box Paper Collage, Stickman Storytelling, Sticker Hybrid, Suspense Noir, Hand-Drawn Doodle (new engine) and Retro Arcade (16-bit, crisp pixel scaling). Each style defines its palette hex, fonts, motion, a prompt "style lock" added to every Flow image, and 9–12 scene recipes. Spec: [`STYLES.md`](./2d-video-editing-studio/STYLES.md) (generated by `studio.py styles --doc`, checked by `studio.py styles --lint`).
- 🎬 **NEW in v3.4.0: Recipe-Driven Autopilot Edit**: `auto_edit` picks a style recipe per voice line (hook / number / compare / list / person / place / quote / outro) and fills it only with that line's own images, words and numbers. No more fake `METRIC 24%` / `PART 01` filler.
- 🎯 **FIXED in v3.4.0: Assets match the voice-over**: shot `line` ids normalised (`1` = `"01"` = `"L01"`), every asset lands on its own cue word, dash/short-word cue bug fixed, Flow downloads mapped by stable index + freshness (no stale images from older projects), and a guard stops the sample template's dummy assets leaking into real videos.
- 🤖 **Google Flow Agent Mode & Batch Prompt Dispatch**: New batch prompt dispatcher (`core/flow_agent_dispatch.py`, `studio.py generate --agent`, `studio.py autopilot --agent`) and MCP tools (`flow_agent_dispatch`, `flow_agent_status`, `flow_agent_toggle`) to paste entire multi-scene storyboards in one shot.
- 🌐 **Multi-Domain Google Flow Bridge**: Native detection and resilience across both `flow.google.com` and `labs.google/fx/tools/flow`, with automatic project canvas creation when `project_id` is null (eliminating 30s timeouts).
- 📏 **Strict 15-Minute Timeline Scaling Laws**: Mathematically verified duration scaling (1,950–2,300 spoken words, 420–600+ visual assets for 15-min videos) with the "Never Use Less Assets" mandate.
- ⚡ **Zero-Latency CLI & Auto Project Detection**: Instant `studio.py --help` (0.02s) on Termux, and automatic project folder argument ingestion (`studio.py check templates/v2`, `studio.py render my_video --turbo`).
- 🛡️ **Anti-Offline Server Shield**: In-memory single-process FFmpeg direct streaming with 1 reserved CPU core and 5ms GIL heartbeats every 8 frames, guaranteeing WebSocket connections never drop during exports.
- 🏎️ **Hardcoded High-Speed Presets**:
  - `python studio.py render --fast` : **720p HD mobile default (20–30 FPS)**, 4x faster, thermal & battery safe.
  - `python studio.py render --turbo`: **540p ultrafast draft (45–55 FPS)**, 10x faster (5s of video in ~2.7s!).
  - `python studio.py render --1080p`: Full 1080p broadcast master quality.

---

## 🧩 Plugins in this Repository

| Order | Plugin Name | Directory | Version | Core Capabilities |
|:---:|---|---|:---:|---|
| **1** | **2D Video Editing Studio** | [`2d-video-editing-studio/`](./2d-video-editing-studio) | `3.5.5` | **Curated 223-SFX Zero-Duplicate Library + `CATALOG.tsv`**, **Anti-Offline Server Shield**, Direct In-Memory Streaming, High-Speed Render Presets (`--fast`, `--turbo`, `--1080p`), Vox Documentary, Stickman Storytelling, Die-Cut Pop-Art Stickers, Crime Noir, 8-Bit Arcade, 25 fonts, and Google Flow rapid parallel dispatch. |
| **2** | **Facebook Automation & SEO Studio** | [`facebook-automation/`](./facebook-automation) | `1.8.4` | Dedicated Feed Posts (Photo/Carousel/Video), Anti-Comment Firewall, Reels (`/reels/create` + mobile fallback + event dispatch), Stories, Real Thumbnail/Cover Uploader, and Multiline Formatted Captions. |
| **3** | **Meta Suite Page Management** | [`meta-suite-automation/`](./meta-suite-automation) | `2.9.4` | Enterprise Meta Business Suite Facebook Page management, 6-Step Sequential Order Execution Rule, dual-mode native & local queue scheduler, custom Reel covers & video thumbnails, DeepX Google Flow AI bridge, and anti-ad organic shield. |
| **4** | **DeepX Google Flow Studio** | [`deepx-google-flow/`](./deepx-google-flow) | `1.2.4` | The full DeepX Google Flow extension as an MCP plugin (no side panel): **Google Flow Nov 2026 ready** (Agent spark switch, quick answers + auto side panel, semantic asset search `deepx_search_assets`), **asks Agent Mode vs Standard mode before every generation**, Agent Mode **auto-splits >24 prompts into ≤24-item parts pasted back-to-back** with 100% autopilot approvals, Standard mode **auto-switches to Agent Mode on Google "unusual activity / extension" blocks**, Nano Banana 2.1/Pro, Omni Flash 1.2, Veo 3.1, storyboard analyzer, characters, references, scene chaining, upscale, 89 tools. |
| **5** | **YouTube Automation** | [`youtube-automation/`](./youtube-automation) | `3.2.1` | **Full Video Format Understanding** (`20+` containers, native binary MP4/MOV/WebM header + phone rotation probing, Shorts `60s`/`180s`), **Pro Human Editorial Thumbnail Design** (zero AI-slop), **Phone Deep AI Lock** (`Pause AI`/`Resume AI`/`Unlock`/`Top-Bottom Dock`), **Adaptive Schedule Engine**, Mobile Desktop Mode smoothness, `<ytcp-chip>` tags & Detailed Explainer SEO, Blocked-Channel Safety Firewall, Recommender SEO, local MeiGen prompt engine → DeepX Standard Mode, and `<2MB` auto-optimizer. |
| **6** | **Instagram Automation, Cover & SEO Studio** | [`instagram-automation/`](./instagram-automation) | `1.1.0` | **Meta-Safe Instagram Publishing** (Feed Photos, Carousels 1–10, Reels with Profile-Grid-Safe Custom Covers, Stories via Direct Instagram Web, Meta Business Suite native Planner 15m–29d, or Official Graph API), **Full 2025–2026 IG Search SEO** (`<=125`-char hooks, Accessibility Alt Text SEO, 3–5 niche hashtags, banned-hashtag & engagement-bait firewall), **Ironclad Account Safety Governor** (4-week warm-up, hard daily caps, `±12m` jitter, SHA-256 anti-duplicate, instant Meta warning circuit breaker, zero spam/follow/DM bots), **Phone Deep AI Lock HUD**, Proof Screenshots, and built-in **DeepX Google Flow v1.3.0**. |
| **7** | **DeepDoc · Universal Cinema & Story Video Studio** | [`deepdoc/`](./deepdoc) | `3.1.1` | **Super-Fast 4–5 Min Production (`engine.py finalize`, `--agent-batch-size 20`, Zero-Timeout Flow Fast-Path)**, **14 Universal Story Genres + 10 Visual Styles**, Cartesia v2025 cloned voices + fast `beam_size=1` Whisper, unconditional G18/G06 palette lock, motivated night/rain consistency, **Pillow 2K pre-scale + live 256×256 HW encoder probe + Android `yuv420p` RAM shield**, Beat-Mapped Cinema SFX (28 SFX + 8 BGM), 14 FLAT bold fonts, 18-Gate QA, Lock-5 `verify-output`, and 8-check `self-test`. |

---

## 📲 How to Install in AntiGem

1. Open **AntiGem**.
2. Go to **Settings → Custom AntiGem Plugins → Repositories**.
3. Add this repository URL:
   ```
   https://github.com/Dipeshkrydv/2d-video-editing-skill
   ```
   *(or `https://github.com/Dipeshkrydv/antigem_plugins`)*
4. Browse the repository plugins and click **Install** or **Update** on any or all plugins:
   - ✅ **2D Video Editing Studio (v3.5.5)**
   - ✅ **Facebook Automation & SEO Studio (v1.8.4)**
   - ✅ **Meta Suite Page Management (v2.9.4)**
   - ✅ **DeepX Google Flow Studio (v1.2.4)**
   - ✅ **YouTube Automation (v3.2.1)**
   - ✅ **Instagram Automation, Cover & SEO Studio (v1.1.1)**
   - ✅ **DeepDoc · Universal Cinema & Story Video Studio (v3.1.0)**
5. All skills, models, tools, and background workers will be registered instantly!
