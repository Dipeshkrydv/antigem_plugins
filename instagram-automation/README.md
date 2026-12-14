# Instagram Automation, Cover & SEO Studio (`instagram-automation` v1.1.0)

Meta-Safe Instagram Automation, Cover/Thumbnail & Pro Reels SEO Studio (`v1.1.0`) for **AntiGem** (Android Phone Desktop Mode & Desktop). Smoothly manages your own Instagram Feed Photos, Carousels (1–10 slides), Reels with **Profile-Grid-Safe Custom Covers**, and Stories through **Direct Instagram Web (`www.instagram.com`)**, **Meta Business Suite native Planner (`business.facebook.com`)**, or the **Official Instagram Graph API (`graph.facebook.com`)** — paired with a **Pro 2026 5-Surface Instagram Search & Reels SEO Studio**, **Multi-Source Trend Radar**, **Fast Human-Like Phone Desktop Mode Engine**, **Ironclad Account Safety Governor**, **Proof Screenshots**, and the built-in **DeepX Google Flow v1.2.9** AI media engine.

---

## Core Capabilities

### 1. Smooth Multi-Engine Instagram Publishing
- **Feed Photos & Carousels (1–10 slides)** (`ig_publish`): Preserves original aspect ratio (`Original`, `4:5`, `1:1`, `16:9` crop selector so vertical `4:5` posts never get accidentally square-cropped), injects formatted multiline captions (`\n\n` preserved), **Accessibility Alt Text SEO**, Geotag Location, and optional Advanced Settings (`hide_like_counts`, `turn_off_commenting`).
- **Instagram Reels + Custom Profile-Grid-Safe Cover** (`ig_publish_reel`): Uploads `9:16` MP4/MOV via 3-tier zero-crash upload (Tier 1 CDP `DOM.setFileInputFiles` -> Tier 2 AntiGem native `uploadFiles` -> Tier 3 1 MiB chunked `DataTransfer`), uploads your custom Cover directly into Instagram's Cover panel, and waits cleanly for confirmation + live profile proof screenshot.
- **Instagram Stories & Native Scheduling** (`ig_publish_story`, `ig_schedule`, `ig_schedule_bulk`): Uses **Meta Business Suite (`business.facebook.com`)** with strict **Instagram placement isolation** (automatically unchecks Facebook Page unless `crosspost_facebook: true`) so scheduled posts publish from Meta's own servers up to 29 days ahead — or falls back safely to the local Safety Governor queue when Business Suite isn't linked.
- **Optional Official Instagram Graph API** (`ig_meta_connect`, `ig_meta_status`, `ig_meta_disconnect`): 100% official Meta Content Publishing API + Insights for Professional Creator/Business accounts (credentials file auto-wiped after connecting).
- **Phone Deep AI Screen Lock HUD** (`ig_lock_tab`): Prevents accidental touch interruptions on Android phones while offering instant `Pause`, `⇅ Dock`, and `Unlock` buttons.

### 2. Full Instagram Cover / Thumbnail Studio + Built-in DeepX Google Flow v1.2.9
- **Profile-Grid Safe-Zone Lock** (`ig_thumbnail_prompt`, `ig_thumbnail_ab_prompts`, `deepx_ig_generate_cover`): Every `9:16` (`1080×1920`) Reel Cover locks headline text and faces strictly inside the center `4:5` / `3:4` / `1:1` safe band so nothing ever crops awkwardly on your Instagram Profile Grid.
- **Carousel Slide & Reel Clip Generation** (`deepx_ig_generate_design`, `deepx_ig_generate_reel`, `deepx_generate`): Built-in DeepX v1.2.9 with **Nano Banana 3 → Nano Banana 2.1 → Nano Banana Pro → Nano Banana 2 Lite** quota fallback and **Omni Flash 1.2 / Veo 3.1 Lite** video generation, reliable bidirectional Agent ↔ Standard switching, and automatic Agent fallback on unusual-activity blocks.
- **Native Media Spec Inspector** (`ig_inspect_media` + `scripts/analyze_media.py`): Checks resolution, aspect ratios, duration, `<8 MB` cover size, carousel aspect consistency, and flags third-party TikTok/CapCut watermark filenames before upload.

### 3. Full 2025–2026 Instagram SEO & Discovery Engine
- **Instagram Search & Reels SEO Packaging** (`ig_seo_generate`): Crafts `<=125`-char above-the-fold hooks (visible before `"…more"`), natural keyword-woven captions, **3–5 laser-targeted niche hashtags**, **Accessibility Alt Text SEO (`<=100` chars)**, and **Sends-per-Reach / Saves-per-Reach** CTAs.
- **Meta Policy & SEO Caption Audit** (`ig_audit_caption`): Scores 0–100, strips/flags **banned or spam-pod hashtags**, blocks **Meta-penalized engagement bait** (`"tag 5 friends to win"`, `"follow for follow"`), flags unclickable raw URLs, and verifies Alt Text & originality.
- **Live Keyword Research, Trend Radar, Carousel & Profile Audits** (`ig_keyword_research`, `ig_trend_search`, `ig_carousel_plan`, `ig_profile_seo_audit`, `ig_content_plan`).

### 4. Ironclad Meta Rules & Account Safety Governor (`ig_safety_settings`)
- **Zero Prohibited Automation**: Strictly NO follow/unfollow bots, NO auto-liking feeds, NO cold/mass DMs, NO commenting on strangers' accounts, NO scraping private profiles, and NO Instagram password collection.
- **Hard-Capped Account Safety Governor** (limits can only be tightened, never loosened):
  - Default `2` Feed posts/day (hard cap `5`), `2` Reels/day (hard cap `4`), `4` Stories/day (hard cap `10`), `4` total Feed+Reels/day (hard cap `10`) with **4-week automatic warm-up ramp (`2 → 3 → 4 → 5`)**.
  - Active posting window (`08:00–22:00` local time), randomized `±12 min` human jitter, minimum `60–120 min` scheduled gap (`15 min` anti-burst floor on manual posts), and **no catch-up bursts** after app restarts.
  - **30-day SHA-256 Anti-Duplicate Shield** on media contents (even renamed files!) and captions.
  - **Rate-Limited Own-Post Comment Replies** (`<=20/hour`, `>=45s` gap, duplicate-reply blocker).
  - **Instant Meta Warning / Checkpoint Circuit Breaker**: On any `"Try Again Later"`, `"We restrict certain activity"`, `"Action Blocked"`, or challenge screen, immediately aborts, pauses the entire queue, and halves daily caps + restarts warm-up upon user resume.

---

## Tool Overview (62 MCP Tools)

- **Core & Safety**: `ig_status`, `ig_login_status`, `ig_open_browser`, `ig_safety_settings`, `ig_lock_tab`, `ig_doctor`, `ig_resume_pending`
- **Publishing & Scheduling**: `ig_publish`, `ig_publish_reel`, `ig_publish_story`, `ig_publish_batch`, `ig_publish_status`, `ig_schedule`, `ig_schedule_bulk`, `ig_manage_queue`
- **Official Graph API (Optional)**: `ig_meta_connect`, `ig_meta_status`, `ig_meta_disconnect`
- **Account Management & Media**: `ig_list_posts`, `ig_edit_post`, `ig_delete_post`, `ig_comments`, `ig_insights`, `ig_inspect_media`
- **SEO, Covers & Planning**: `ig_seo_generate`, `ig_audit_caption`, `ig_thumbnail_prompt`, `ig_thumbnail_ab_prompts`, `ig_keyword_research`, `ig_trend_search`, `ig_carousel_plan`, `ig_profile_seo_audit`, `ig_content_plan`
- **Built-in DeepX Google Flow v1.2.9**: `deepx_ig_status`, `deepx_ig_generate_cover`, `deepx_ig_generate_design`, `deepx_ig_generate_reel`, plus all 22 core `deepx_*` / `flow_*` tools
- **Diagnostics & Proof**: `ig_web_inspect`, `ig_web_eval`, `ig_proof_test`
