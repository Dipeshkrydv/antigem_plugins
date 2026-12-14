---
name: instagram-automation
description: "Meta-Safe Instagram Automation, Cover/Thumbnail & Pro Reels SEO Studio (v1.1.0): fast, human-like Desktop & Phone Desktop Mode (980px) publishing for Feed Photos, Carousels (1-10), Reels with Profile-Grid-Safe Custom Covers, and Stories via Direct Instagram Web, Meta Business Suite Planner (15m-29d, safe save_draft), or Official Instagram Graph API. Includes 1-round user approval, Pro 2026 5-Surface Reels SEO (5 A/B hooks in EN/Hinglish/HI, 0-40s blueprint, 6-dim audit + auto-fix, multi-source Trend Radar), native MP4/WebP inspector, Ironclad Safety Governor, top-docked Phone Lock HUD, Proof Screenshots, and built-in DeepX Google Flow v1.2.9."
version: 1.1.0
---

# Instagram Automation, Cover & SEO Studio (v1.1.0)

Manage and grow your own Instagram account smoothly on **Android Phone & Desktop inside AntiGem** — with **100% Meta Policy Safety**, **Profile-Grid-Safe Custom Covers**, **2025–2026 Instagram Search SEO**, and **Proof Screenshots after every publish**.

---

## 0. Hard Operational Rules

1. **START WITH `ig_status` (Always First)**:
   - Call `ig_status` immediately on any Instagram task. It checks Instagram Web + Meta Business Suite login, detects your `@username`, and reports your Safety Governor status.
   - If `logged_in: false`, tell the user ONCE in plain language to sign in to Instagram in the open AntiGem tab, and stop until they reply `"continue"`.
   - If `logged_in: true`, reply in **one crisp line** (e.g. `"@yourhandle is ready with Meta-safe guards active. What would you like to create, optimize, or schedule today?"`). Never dump raw JSON or ID tables.
2. **NEVER use raw `browser_*` tools to post on Instagram**: Always use this plugin's `ig_*` and `deepx_*` tools so Safety Governor limits, Screen Lock HUD, 3-tier zero-crash file upload, and Meta warning circuit breakers stay active.
3. **NEVER violate Meta rules**: This plugin strictly manages the user's OWN content, SEO, covers, scheduling, insights, and own-post comment replies. Never attempt mass-following, auto-liking feeds, cold DM automation, or scraping private profiles.
4. **ALWAYS show Proof Screenshots (`show_user`)**: Every published or scheduled post returns `proof` + `show_user`. Put the exact `show_user` markdown image line in your final reply so the user sees live visual confirmation.

---

## 1. Single-Round Approval Gate (Ask Everything Once Before Uploading)

Before any live upload (`dry_run` skips this), ask all missing decisions in **ONE** `ask_question` call:

| # | Question | Options |
|---|---|---|
| 1 | **Timing** | Publish now · Schedule exact date & time · Start time + safe gap (for batches) |
| 2 | **Reel Cover / Thumbnail** *(Reels only)* | Generate 9:16 Grid-Safe Cover with Google Flow (DeepX) · I'll provide the cover image · Use Instagram auto frame |
| 3 | **Caption & Alt Text SEO** *(show exact `show_user` text)* | Yes, publish with this · Edit it · Write a fresh caption · Post without caption |

The tools enforce this automatically via `needs_user_input: true` + `ask_user`. Pass `publish_now: true` (or `schedule_time_iso`), `cover_path` (or `cover_choice: "none"`), and `caption_approved: true` once confirmed.

---

## 2. Exact Tool Routing Matrix

| User Goal | Exact Tool Call |
|---|---|
| Check account & safety state | `ig_status` |
| Inspect local photo/video specs & watermark check | `ig_inspect_media { media_paths: [...] }` |
| Full SEO package (hook + caption + 3-5 tags + Alt Text + cover prompt) | `ig_seo_generate { topic, format, niche }` |
| Audit caption for SEO + banned hashtags + engagement bait | `ig_audit_caption { caption, alt_text, format }` |
| Craft 9:16 Grid-Safe Reel Cover or 4:5 Carousel Cover prompt | `ig_thumbnail_prompt` or `ig_thumbnail_ab_prompts` |
| Generate AI Cover / Carousel Slides / Reel Clip (DeepX v1.2.9) | `deepx_ig_generate_cover` / `deepx_ig_generate_design` / `deepx_ig_generate_reel` -> poll `deepx_job_status` |
| Publish Photo or Carousel (1–10 items) | `ig_publish { post_type, media_paths, caption, hashtags, alt_text, alt_texts, location, aspect_crop, publish_now, caption_approved }` |
| Publish Reel + Custom Cover | `ig_publish_reel { video_path, cover_path, caption, hashtags, alt_text, location, publish_now, caption_approved }` |
| Publish or Schedule Story | `ig_publish_story { media_path, publish_now \| schedule_time_iso }` *(routes via Meta Business Suite / Graph API)* |
| Publish or Safely Schedule Multiple Posts | `ig_publish_batch { items, timing }` -> poll `ig_publish_status` until `finished: true` |
| Safe Single or Bulk Scheduling (Warm-up + Jitter + Planner) | `ig_schedule` / `ig_schedule_bulk` / `ig_manage_queue` |
| Live Keyword Research, Trends, Carousel Plan & Content Calendar | `ig_keyword_research` / `ig_trend_search` / `ig_carousel_plan` / `ig_content_plan` |
| Profile Name & Bio SEO Audit | `ig_profile_seo_audit { inspect_live: true, niche }` |
| Manage Own Posts, Comments & Insights | `ig_list_posts` / `ig_edit_post` / `ig_delete_post` / `ig_comments` / `ig_insights` |
| Adjust Safety Governor Caps | `ig_safety_settings { action: "get" \| "set" \| "reset" }` |

---

## 3. Built-in DeepX Google Flow v1.2.9 Asset Flow

1. Call `deepx_ig_generate_cover`, `deepx_ig_generate_design`, or `deepx_ig_generate_reel`.
2. If it returns `LOGIN_REQUIRED`, tell the user to sign in to Google in the open Flow tab and wait.
3. If it returns `ASK_GENERATION_MODE`, ask **ONE** multiple-choice question: **"Agent Mode or Standard mode (without Agent)?"** — then call again with `generation_mode: "standard" | "agent"`.
4. Poll `deepx_job_status { job_id, wait_seconds: 30 }` until `done`, then pass `files[0].path` straight into `cover_path` or `media_paths`.
5. Nano Banana 3 -> 2.1 -> Pro -> 2 Lite fallback and Standard -> Agent unusual-activity fallback are handled automatically.

For detailed rules, read `instagram-reels-video-seo.md`, `instagram-upload-rules.md`, `instagram-seo.md`, `instagram-thumbnail-design.md`, and `instagram-meta-safety.md`.
