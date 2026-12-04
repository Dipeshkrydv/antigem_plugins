# YouTube Automation (`youtube-automation` v1.9.3)

Production YouTube Studio (`studio.youtube.com`) automation: **Fast Copy-Paste Video Upload & Phone Desktop Mode Boost** (`upload_method: "auto" | "copy_paste"` via synthetic `ClipboardEvent("paste")` + native C++ `Uint8Array.fromBase64` staging up to `40 MiB` on Android WebView without launching the slow Android native picker, on-demand lazy CDP debugger, Polymer transition-killer CSS on mobile, active-dialog Shadow-DOM scoping, and soft-keyboard-free paste), **Trained Human Creator & Documentary Thumbnail System** (`clean_artwork` + `scripts/render_thumbnail.py` + `scripts/analyze_thumbnail.py`), **Full Video Format Understanding** (20+ containers, native binary MP4/MOV/WebM header + phone `90°`/`270°` rotation probing, `<=60s` & `<=180s` Shorts), **Phone Deep AI Lock & Mobile Control** (adaptive top/bottom touch dock with Pause AI / Resume AI / Unlock / `dock_position` + SPA persistence), **Adaptive Schedule Engine**, **Meta-Suite-Grade Title/Description/`<ytcp-chip>` Tag Injection**, **Detailed Explainer SEO Engine**, **Blocked-Channel Safety Firewall**, Zero-drop `yt_publish` + `yt_creative_autopilot`, **local MeiGen-style design prompt engine (prompting only)**, and synced **DeepX Google Flow (`v1.2.6`)** for **AntiGem**.

## Features

- **Dual PC Chrome Extension & Android WebView Engine + Phone Deep AI Lock (`yt_connection_status`, `yt_lock_tab`, `yt_safety_settings`, `yt_recover_uploads`)**
  - Detects PC `ChromeExtensionBrowser` (`LimitedSession`, `20 MiB` native chooser threshold, Shadow-DOM `{ fx, fy }` center-point clicks) vs Android `BrowserAPI`.
  - Acquires Multi-Tier Deep AI Lock (`chrome.antigem.automation`, serialized tab queue, persistent lock ledger, and a mobile-touch top/bottom dock with `Pause AI / Resume AI / Unlock` + `beforeunload` close guard; skipped on Google sign-in pages).
  - Enforces Safe Auto-Upload defaults (`PRIVATE` default visibility, daily quota + cooldown, duplicate fingerprint firewall, Step 3 Copyright Checks inspection, strict pre-submit DOM verification before `#done-button`, true zero-side-effect `dry_run`, and crash-recovery checkpoints).

- **Creator Packaging, Repurposing & Audience Insights (`yt_community_post`, `yt_repurpose_to_youtube`, `yt_content_plan`, `yt_audience_insights`, `scripts/url_parser.py`)**
  - Includes **Y1–Y11 title & opening hook formulas** (`Y7–Y10` beat-by-beat 30s/3s scripts), deterministic **AI-slop voice scrubber & em-dash cap**, Community Tab polls/text posts, off-platform repurposer (Blog/X/LinkedIn -> Video/Community), 7-day pre-paired content calendar, and viewer comment theme/superfan mining.
- **First-Party Recommender SEO & Diagnostics (`yt_keyword_research`, `yt_seo_optimize`, `yt_audit_seo`, `scripts/fetch_video.py`, `scripts/fetch_channel.py`, `scripts/analyze_thumbnail.py`, `scripts/audio_loudness.py`)**
  - Models YouTube's multi-surface Reinforce recommender (`Browse`, `Search`, `Suggested`, `Shorts`), expands keywords via YouTube Suggest API + `a..z` prefixes (zero third-party tools), generates surface-tagged titles, 15s hook scripts, `VideoObject` Key Moments JSON-LD, OpenCV thumbnail contrast/face/CLIP SERP scores, and FFmpeg `-14 LUFS` loudness checks.
- **Video Analysis & Transcript Generation (`scripts/analyze_video.py`, `yt_inspect_media`)**
  - Uses `ffprobe` + `ffmpeg` + local `whisper` (`base` model cached) to extract duration, resolution, aspect ratio (`16:9` vs `9:16` Shorts detection), keyframes (`hook`, `mid`, `climax`), timestamped transcript segments, `subtitles.srt` / `subtitles.vtt`, and auto-derived `00:00` YouTube chapters.
- **Transcript-to-Full-SEO Engine (`yt_seo_from_transcript`, `yt_trend_search`)**
  - Generates Browse/Search CTR title options, retention description with real `00:00` chapters, 500-char deduplicated tags, hashtags, pinned comment, 15s hook script, Key Moments schema, official category ID + name, A/B thumbnail blueprints, and niche benchmarks.
- **MeiGen Curated Prompt Dataset (1,309) + 100,000+ Combinatorial Design Prompt Library (`yt_meigen_library_search`, `yt_meigen_generate_library`, `scripts/generate_meigen_prompts.py`)**
  - Bundles all **1,309 open-source MeiGen trending prompts** (`data/meigen-trending-prompts.json`) for prompt lookup only by query/category/model/likes, PLUS a zero-collision bijective **5,184,000-combination MeiGen Blueprint prompt generator** (`data/meigen-blueprint-taxonomy.json`) supporting interactive MCP slicing (`offset`/`count`) or 1-second local export of **100,000+ prompts** (`--count 100000`, or `--chunk-size 1000` batches). **Prompting only** — never used to generate images or videos.
- **Trained Human Art-Direction Thumbnail Engine & Compositor (`yt_thumbnail_prompt`, `yt_thumbnail_ab_prompts`, `scripts/render_thumbnail.py`, `deepx_yt_generate_thumbnail`)**
  - **11 non-AI story archetypes** (`swiss_youtube_growth`, `split_before_after`, `dual_exposure_portrait`, `spatial_typography_3d`, `dark_pro_ui_showcase`, `isometric_tech_cutaway`, `tactile_workspace`, `classical_fusion`, `surreal_metaphor`, `kinetic_blueprint`, `minimalist_monolith`), 4 style modes (`realistic`, `documentary`, `anime`, `illustration`), zero auto promo pill badges or garbled monitor UI text, `1–3` word zero-overlap curiosity hooks, **`text_mode: "clean_artwork"`** + local Pillow **`scripts/render_thumbnail.py`** compositor (`DIN Condensed`/`Impact`/`Baloo 2`, `<1.85 MB`), and Google Flow Standard Mode generation.
- **Full YouTube Studio Upload, Update & Catalog (`yt_status`, `yt_channels`, `yt_list_videos`, `yt_publish`, `yt_update_video`, `yt_publish_batch`, `yt_publish_status`)**
  - Shadow-DOM piercing (`ytcp-*`, `tp-yt-*`), screen lock (`busy: true, locked: true`), deterministic duplicate-upload job keys, fail-fast file & `<2MB` thumbnail guards, large-video streaming (`chrome.antigem.uploadFiles`), custom thumbnails, playlists, audience (`made_for_kids`), Show More (`tags`, `altered_content`/`contains_synthetic_media`, `paid_promotion`, `language`, `category`/`category_id`), Video Elements (`.srt` subtitles, end screen import), Checks wait, Visibility (`PUBLIC`, `UNLISTED`, `PRIVATE`, `SCHEDULE`, `Premiere`, `Draft`), post-upload edits without re-uploading (`yt_update_video`), live video catalog search (`yt_list_videos`), and Proof Screenshots (`Page.captureScreenshot`).

## Usage

```sh
# Video analysis + Whisper transcript + .srt extraction
python3 youtube-automation/scripts/analyze_video.py "/path/to/video.mp4" --json

# Check -14 LUFS loudness (local render or public YouTube URL)
python3 youtube-automation/scripts/audio_loudness.py "/path/to/video.mp4"

# OpenCV thumbnail diagnostics (dimensions, <2MB, contrast, faces, mobile previews)
python3 youtube-automation/scripts/analyze_thumbnail.py "/path/to/thumb.jpg"

# Public YouTube video & channel telemetry (YouTube Data API v3 or yt-dlp fallback)
python3 youtube-automation/scripts/fetch_video.py "https://youtube.com/watch?v=VIDEO_ID" --transcript
python3 youtube-automation/scripts/fetch_channel.py "@handle" --recent 25 --top 25

# Export 100,000+ MeiGen Blueprint prompts locally (or repeating 1,000-item batches)
python3 youtube-automation/scripts/generate_meigen_prompts.py --count 100000
```
