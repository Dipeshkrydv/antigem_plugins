---
name: youtube-automation
description: "YouTube Social Media Manager & Studio Automation Engine (v3.2.0): Fixed 7-step YouTube Upload Rulebook (youtube-upload-rules), plain-language user_message prompting on every user-required action, complete Channel Creation & Branding/Customization (Name, Handle, Avatar, Banner, Watermark, About, Keywords, Upload Defaults Basic + Advanced Category/Language/Comments) + Playlists, A/B Test & Compare Thumbnails + Cards/End Screens/Related Short link, Channel Brain profiles, live Analytics & Comments, Community Post publishing, processing-lifecycle wait (Upload -> SD Processing -> Checks), calm paced entry without over-tagging, fast sibling .srt/script reuse & DeepX v1.2.9."
---

# YouTube Automation Studio (v3.2.0)

Automates end-to-end YouTube channel creation, branding, SEO management, and publishing inside **YouTube Studio (`studio.youtube.com`)** across AntiGem's **PC Chrome Extension** and **Android WebView**, protected by a calm **Studio Guard** (bottom-docked by default, subtle border, preserving native Studio transitions so dialogs and chip inputs settle cleanly without mistakes) and the **Safe Auto-Upload Safety Governor**.

## 0. Core Rules

0. **Fixed Upload Rulebook & Friendly User-Required Prompts**:
   - Read **`youtube-upload-rules`** before any upload! Every upload must follow the 7-step rulebook (Channel Gate -> Channel Readiness -> Media/Caption Inspection -> Natural `5–10` Tag SEO -> Format-Correct Thumbnail -> Single-Round Confirmation -> Calm Form Entry + Full Processing/Checks Wait).
   - Whenever any tool returns `needs_user_input: true`, **do not retry in a loop or display ugly raw errors** — simply tell the user clearly in plain language what is needed via `user_message` (and `ask_user` if included).

1. **Channel Onboarding, Creation & Fixed SEO Architecture (`yt_status`, `yt_setup_channel`, `yt_playlists`, `yt_channel_profile`)**:
   - Read **`youtube-channel-setup-seo`** before creating channels, updating branding/About descriptions, configuring Channel Keywords/Upload Defaults, or building Playlists.
   - Call `yt_status` first (`logged_in`, `channel_connected`, `channel_confirmed`, `channel_profile`). If `channel_confirmed === true`, proceed directly; switch channels with `yt_channels { switch_to: "..." }`.
   - Use **`yt_setup_channel`** to create a channel (`create_channel`), inspect live Customization + Branding media + **Feature Eligibility** (`inspect` — verify phone verification status for custom `16:9` thumbnails & `>15m` uploads), configure `/editing/profile` Name/`@handle`/About Description/Avatar (`avatar_path`)/Banner (`banner_path`)/Watermark (`watermark_path`) (`configure_customization`), or update Country / concise `8–12` Channel Keywords / Upload Defaults Basic + Advanced Category/Language/Comments (`configure_settings`). Use **`yt_playlists`** to create topical Series Playlists.
   - Store recurring channel brand defaults in `yt_channel_profile`.
2. **Never use `browser_*` MCP tools** for YouTube Studio; always use `yt_*` tools.
3. **Anti-Over-Tagging & Natural SEO (`5–10` Focused Tags, Human Copy)**:
   - `yt_inspect_media` and `scripts/analyze_video.py` automatically load sibling `*.srt`, `*.vtt`, `script.txt`, `aistudio_script.txt`, or `LINES.tsv` in `<1s` before falling back to Whisper (with Hindi Devanagari `small.pt` retry guard).
   - Keep video tags focused (**`5–10` high-signal tags, `<= 260` chars**, never 20–30 stuffed filler words). Write natural human descriptions without robotic mid-sentence bullet chopping on story videos or Shorts.
   - Render thumbnails ONLY via **DeepX Google Flow v1.2.9** (`standard` or `agent` mode) or local compositor `scripts/render_thumbnail.py` (`< 1.85 MB`); never call external MeiGen media generators.
4. **Natural Pacing & Mandatory Processing Wait (`yt_publish`, `yt_check_processing`)**:
   - **Calm, Mistake-Free Entry**: Studio forms pause naturally between inputs, verify full multi-line descriptions (head, middle, length), and insert `<ytcp-chip>` tags cleanly one-by-one without merging or duplicating chips (`replace_tags: true` clears noisy chips when updating).
   - **Wait for Video Processing (`wait_for_processing: true`, `wait_for_checks: true`)**: Never finish right at `Uploading 100%`. Wait cleanly through **SD Processing** (`"SD complete"`) and **Checks** (`"Checks complete / No issues found"`) up to `processing_timeout_sec` (`240s` default); do NOT force `"Publish anyway"` unless explicitly requested (`publish_while_processing: true`).
   - **YouTube Shorts**: Skip custom Web Studio thumbnails by default (`force_short_thumbnail: false`), omit chapters, and verify proofs on `/videos/short`.
5. **Full Channel Management (`yt_list_videos`, `yt_analytics`, `yt_comments`, `yt_community_post`)**:
   - Inspect combined `all` (Videos + Shorts) queue & `suggested_next_slots`, check live Analytics (`yt_analytics`), reply/moderate comments (`yt_comments`), and publish Community posts/polls (`yt_community_post { publish: true }`).
6. **Studio Guard, Safety Governor & Single-Round Confirmation**:
   - `default_visibility: "PRIVATE"`, `duplicate_guard: true`, `dry_run: true` preview support, `yt_recover_uploads` checkpoints, ONE `ask_question` card before `yt_publish`, and always show `show_user` proof screenshots cleanly.

---

## 1. End-to-End Autopilot Workflow

1. **Channel Gate (`yt_status`)**: Verify Studio login, active channel, load `channel_profile`, and confirm channel once if needed.
2. **Inspect & Reuse Captions (`yt_inspect_media`)**: Auto-loads adjacent `.srt` / `script.txt` / `LINES.tsv`; only run `scripts/analyze_video.py` when no transcript exists.
3. **Channel-Aware SEO (`yt_creative_autopilot` / `yt_seo_from_transcript`)**:
   - Fast `<2s` mode by default using Suggest + Channel Profile (`deep_research: true` adds live competitor search scraping).
   - Call `yt_audit_seo { title, description, tags, is_short, has_thumbnail, has_subtitles: !!srt_path }`.
4. **Thumbnail (Long-Form 16:9 / Optional 9:16) — DeepX v1.2.9 (Standard or Agent Mode)**:
   - Use `yt_thumbnail_prompt` / `yt_thumbnail_ab_prompts` for art direction (`clean_artwork` + `scripts/render_thumbnail.py` or `minimal_text`), render via `deepx_yt_generate_thumbnail` (`generation_mode: "standard" | "agent"`), never MeiGen media generation.
   - Skip custom thumbnails by default for YouTube Shorts on Web Studio.
5. **Upload, Processing & Proof (`yt_publish` / `yt_check_processing`)**:
   - Preview with `dry_run: true` if needed, present single-round preflight approval, then call `yt_publish` (supports single or 2–3 A/B `thumbnail_paths`, `add_cards`/`cards_video`, `import_end_screen`, Shorts `related_video`, `wait_for_checks`, `publish_while_processing`), poll `yt_publish_status`, and display `show_user` proof.
6. **Channel Ops (`yt_list_videos`, `yt_analytics`, `yt_comments`, `yt_community_post`)**:
   - Inspect combined `all` (Videos + Shorts) queue & `suggested_next_slots`, monitor analytics, reply/moderate comments, and publish Community posts directly.

---

## 2. Manage Existing Videos, Channels & Batch Uploads

- **List & Search Videos + Shorts**: `yt_list_videos { type: "all" | "videos" | "shorts", include_schedule_slots: true, privacy_status, query, max, offset, refresh }` scrapes your live Studio Videos & Shorts with views, comments, restrictions, processing state, and next open schedule slots.
- **Update & Check Processing**: `yt_update_video` edits any uploaded Video/Short in Studio without re-uploading; `yt_check_processing` polls SD/HD processing and copyright Checks.
- **Analytics, Comments, Community, Channels**: `yt_analytics` reads Studio metrics; `yt_comments` lists/replies/hearts/moderates viewer comments; `yt_community_post { publish: true }` posts updates/polls in Studio; `yt_channels { switch_to }` switches active channels; `yt_publish_batch` uploads/schedules multi-video queues cleanly.

