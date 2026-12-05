---
name: youtube-automation
description: "Production YouTube Automation & Master SEO Studio (v2.0.0): Real-Time YouTube Suggest + Live Competitor & Public Channel Gap Analyzer (yt_competitor_analysis), Zero-Slop Viral Browse/Search Titles (<=60 chars mobile-safe), Natural Keyword-Woven Descriptions (<=5000 chars, zero comma-dump spam, Resources + Watch-Next + Chapters + FAQ), True Android Touch-Blocking Screen Lock + Desktop-Mode Scaled HUD + SPA Observer + Fast Copy-Paste Video Upload (<=40 MiB), Trained Human Thumbnail System, Full Video Format Understanding, Adaptive Schedule Engine, Blocked-Channel Safety Firewall, and synced DeepX v1.2.6."
---

# YouTube Automation Studio (v2.0.0)

This plugin automates the full YouTube upload pipeline **inside YouTube Studio (`studio.youtube.com`)** across both **PC Chrome Extension (`ChromeExtensionBrowser`)** and **Android WebView (`BrowserAPI`)** in AntiGem's browser, protected by the **Multi-Tier Deep AI Lock** (`chrome.antigem.automation` lock + serialized tab queue + persistent ledger + mobile-touch in-page border & `Pause AI / Resume AI / Unlock` dock + `beforeunload` close guard; skipped on Google sign-in pages) and the **Safe Auto-Upload Safety Governor**.

## 0. Hard Rules

1. **Mandatory Step 1 Gate — `yt_status` (Detect Login → Check Channel Connected → Ask User)**:
   - Call `yt_status` FIRST on EVERY YouTube task before analyzing, generating thumbnails, or uploading.
   - **1A) Detect YouTube Login**: If `logged_in === false` (`LOGIN_REQUIRED`), tell the user (or use `ask_question` with `ask_user`) to sign in inside the open AntiGem browser tab and **STOP**.
   - **1B) Check Channel Connected**: If `logged_in === true` AND `channel_connected === false` (`CHANNEL_NOT_CONNECTED`), tell the user no active YouTube channel is connected to their Google account, ask them via `ask_question` (`ask_user`) to create/connect a channel or switch accounts, and **STOP**.
   - **1C) Ask User to Confirm Connected Channel**: When both `logged_in` and `channel_connected` are `true` (and `channel_confirmed === false`), present the detected channel **Name**, **Handle**, and **ID**, and **ASK the user via `ask_question`** (`ask_user`: continue with `<Channel Name>` vs switch to another YouTube channel) BEFORE continuing downstream steps. Once confirmed, call `yt_status { confirm_channel: true }` (or `yt_channels { refresh: true }` to switch).
2. **Never use `browser_*` MCP tools** to click around YouTube Studio; use this plugin's `yt_*` tools (`yt_creative_autopilot`, `yt_connection_status`, `yt_lock_tab`, `yt_safety_settings`, `yt_recover_uploads`, `yt_publish`, `yt_publish_batch`, `yt_studio_inspect`).
3. **Creative Quality & Video-Aware Details Law**:
   - Never upload a video with forgotten Title, Description, Tags, Thumbnail, AI disclosure (`altered_content`), Kids setting (`made_for_kids`), Category, or Language!
   - Always run `yt_creative_autopilot` (or `yt_inspect_media` + `yt_seo_from_transcript` + `yt_audit_seo`) first so title/description/tags (augmented with live YouTube Suggest keywords), zero-overlap MeiGen-Blueprint thumbnail prompts, Language, Category, Paid Promotion, Kids setting, and AI Altered-content inference are populated directly from the video context.
   - If `yt_creative_autopilot` returns `needs_visual_topic: true` (silent video with generic filename), inspect `keyframes[0].path` visually with `read_file` and re-run with `topic` set to the true visual subject!
   - `yt_publish` also auto-enriches missing metadata & infers permissions cleanly before the single-round `ask_user` confirmation (`auto_seo: true`), and Step 1 Studio verification blocks/retries if Title, Description, `<ytcp-chip>` Tags, Altered Content, Kids, or Thumbnail fail to stick in the DOM.
   - **MeiGen Policy**: MeiGen is used **STRICTLY as a local design-prompt style engine** (`yt_thumbnail_prompt`, `yt_thumbnail_ab_prompts`, `yt_meigen_*`) — **NEVER** call external `meigen` generation tools. Render thumbnails only through DeepX Google Flow (`deepx_yt_generate_thumbnail` / `deepx_generate`). Any `>2 MB` DeepX PNG is auto-compressed `<1.85 MB` JPEG cleanly before upload (`auto_optimize_thumbnail: true`).
4. **Deep AI Lock & PC/WebView Connection Rules**:
   - Call `yt_connection_status { probe_tab: true }` to inspect detected runtime (`pc_chrome_extension` vs `android_webview`), lazy on-demand `LimitedSession` debugger capabilities, fast copy-paste transfer threshold (`40 MiB` mobile / `20 MiB` PC before falling back to native `antigem.uploadFiles` chooser), active Studio tabs, and lock ledger.
   - Call `yt_lock_tab { action: "lock" | "unlock" | "pause" | "resume" | "dock" | "ensure" | "status", dock_position?: "top" | "bottom" }` to explicitly engage, reposition, pause, resume, or release the Deep AI Lock (native `chrome.antigem.automation` overlay + mobile-touch in-page border & `Pause AI / Resume AI / Unlock / ⇅` bar + `beforeunload` close guard). If the user clicks **Pause AI** on the tab, automation aborts cleanly with `USER_PAUSED_LOCK`.
   - Uploads verify channel drift at every Studio step (`CHANNEL_DRIFT`), verify Step 1 DOM retention (Title, Description, `<ytcp-chip>` Tags, Thumbnail preview, Kids radio), and verify Step 4 Visibility right before `#done-button`.
5. **Always analyze & transcribe before writing SEO** (when a local video file is given):
   - Helper Python CLI scripts live at `~/extensions/youtube-automation/scripts/`.
   - If you have shell access on the host, run:
     ```sh
     python3 ~/extensions/youtube-automation/scripts/analyze_video.py "<video_path>" --json
     ```
   - Or call `yt_creative_autopilot { video_path, analysis_json_path }` / `yt_inspect_media { video_path }`.
6. **Safe Auto-Upload Safety Governor (`yt_safety_settings`, `yt_recover_uploads`)**:
   - Safe defaults: `default_visibility: "PRIVATE"`, `duplicate_guard: true`, `max_uploads_per_day: 10`, `min_gap_minutes: 2`, `halt_on_checks_issue: true`, `strict_metadata_verify: true`, `require_channel_confirmation: true`.
   - Always test/preview with `yt_publish { ..., dry_run: true }` first (zero Studio side effects).
   - If interrupted by crash or worker reload, call `yt_recover_uploads` to inspect saved `video_id`/`video_url` checkpoints and resume edits via `yt_update_video`.
7. **Single-Round Permission Preflight**:
   Before uploading, present ALL missing choices together in **ONE** `ask_question` call:
   - **Timing / Visibility**: Private (Recommended Safe) · Unlisted · Publish now (`PUBLIC`) · Schedule date & time · Save as Draft
   - **Thumbnail**: Generate with DeepX (MeiGen-Blueprint prompt) · Provide image path · No custom thumbnail
   - **Disclosures according to video**: `altered_content` (AI / synthetic media Yes/No) · `made_for_kids` (Kids Yes/No) · `paid_promotion`
   - **SEO Approval**: Display the exact **Title**, **Tags**, **Category**, **Language**, **Description**, and **Subtitles (`.srt`)** for confirmation (`seo_approved: true`).
8. **Proof Screenshot**: After `yt_publish` or `yt_publish_batch` finishes, display `show_user` (`![YouTube Proof](...)`) in your reply.

---

## 1. End-to-End Autopilot Workflow

1. **Step 1 Gate (`yt_status`)**: Detect YouTube login (`logged_in`) → check channel connected (`channel_connected`) → ask the user via `ask_question` (`ask_user`) to sign in, connect a channel, or confirm/switch the connected channel (`confirm_channel: true`).
2. **Analyze + Transcribe**:
   - Run `python3 scripts/analyze_video.py "<video_path>" --json` (creates `~/yt-analysis/<stem>_<hash>/analysis.json`, `subtitles.srt`, `transcript.txt`, and `frame_*.jpg`).
3. **Transcript → Full SEO**:
   - Call `yt_competitor_analysis { query, geo, language, channel_handle? }` + `yt_seo_from_transcript { analysis_json_path: "<analysis.json>", whatsapp_url?, github_url?, related_videos?, channel_handle? }` for live real-time Search + Competitor gap analysis, mobile-safe `<=60`-char Browse/Search titles, natural keyword-woven descriptions, and `<500`-char real-time tags.
   - Call `yt_audit_seo { title, description, tags, is_short, has_thumbnail, has_subtitles: !!srt_path }`
4. **Preflight Question Round (1 call)**:
   - Call `yt_publish` (or check missing items directly) and present Timing + Thumbnail + exact SEO Preview in ONE `ask_question` call.
5. **Thumbnail (Human Art Direction -> Google Flow Standard Mode ONLY)**:
   - **MeiGen Prompt-Only Law**: Use `yt_thumbnail_prompt`, `yt_thumbnail_ab_prompts`, and `yt_meigen_*` strictly to craft/retrieve text prompts — **NEVER** call MeiGen media generation (`generate_image`, `generate_video`, `render_video_draft`).
   - Follow `youtube-thumbnail-design` for non-AI 35mm documentary/creator art direction (`swiss_youtube_growth`, `split_before_after`, `dual_exposure_portrait`, `dark_pro_ui_showcase`, `classical_fusion`, `surreal_metaphor`, `kinetic_blueprint`, etc.) across `realistic`, `documentary`, `illustration`, and `anime` modes — zero fake UI dashboards or promo pill badges.
   - **Gold Standard Clean-Text Workflow**: Pass `text_mode: "clean_artwork"` (`no_text: true`) to `deepx_yt_generate_thumbnail`, poll `deepx_job_status { job_id, wait_seconds: 30 }`, and composite razor-sharp display type (`DIN Condensed`/`Impact`/`Baloo 2`) + `< 1.85 MB` JPEG export via `python3 ~/extensions/youtube-automation/scripts/render_thumbnail.py --image "<flow_image_path>" --text "<1-3 WORD HOOK>" --aspect 16:9`, then verify legibility with `scripts/analyze_thumbnail.py`. Or use `text_mode: "minimal_text"` for direct 1–3 word single-pass generation. Google Flow runs strictly in Standard Mode (Agent Mode is disabled).
6. **Upload & Poll**:
   - Preview safely first with `yt_publish { ..., dry_run: true }` (zero Studio side effects).
   - Call `yt_publish` with `video_path`, `title`, `description`, `tags`, `thumbnail_path`, `srt_path`, `playlists`, `category`, `language`, `made_for_kids`, `altered_content`, `paid_promotion`, `import_end_screen`, `visibility` / `schedule_time_iso` / `save_draft`, `upload_method` (`"auto"` default prefers direct `copy_paste` clipboard/drop up to `40 MiB` on Android without heavy file-picker lag, or `"copy_paste"` / `"chooser"`), `seo_approved: true`, plus optional safety overrides (`confirm_channel`, `allow_duplicate`, `strict_safety`, `fallback_private_on_warning`).
   - While `finished === false`, keep polling `yt_publish_status { job_id, wait_seconds: 50 }`.
   - Report the video URL, status, and render `show_user` proof screenshot.

---

## 2. Manage Existing Videos, Channels & Batch Uploads

- **List & Search Channel Videos**: `yt_list_videos { query, privacy_status, type: "videos" | "shorts", max, offset, direction, refresh }` scrapes your live YouTube Studio channel catalog (5-minute cache, invalidated after uploads/updates).
- **Update Existing Videos Without Re-Uploading**: `yt_update_video { video_id, title, description, tags, thumbnail_path, srt_path, playlists, visibility/privacy_status, schedule_time_iso/publish_at, contains_synthetic_media/altered_content, made_for_kids, category }` edits any uploaded video on `studio.youtube.com/video/<id>/edit` and returns per-field status + proof screenshot.
- **Multi-Channel Discovery**: `yt_channels { refresh: true }` lists channels on the active Google account.
- **Batch Uploads**: For 2+ videos, analyze & generate SEO packages + thumbnails first, run ONE preflight approval round, then call `yt_publish_batch { items, timing }` and poll `yt_publish_status` until `finished: true`.

