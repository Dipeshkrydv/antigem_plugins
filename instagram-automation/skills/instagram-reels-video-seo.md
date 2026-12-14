---
name: instagram-reels-video-seo
description: "Pro 2026 Instagram Reels Video Upload & Viral Search SEO Autopilot (v1.1.0): Trend-to-Reel workflow combining multi-source Trend Radar (Google Trends, Google News, Hacker News, X Trends), Google + YouTube Video Suggest keyword research, 7-archetype 5-variant A/B <=125-char Hooks (English/Hinglish/Hindi), 5-Surface Search Entity Map (Spoken ASR, On-Screen OCR, Caption Line 1, Alt Text, 3-5 Tiered Niche Hashtags), 0-40s Retention Script Blueprint, 6-Dimension Audit + 1-Click Auto-Fix, Native MP4/WebP Spec Inspection, 9:16 Profile-Grid-Safe Covers, and fast human-like Phone Desktop Mode uploading."
version: 1.1.0
---

# Instagram Reels Video Upload & Viral 2026 SEO Autopilot (v1.1.0)

Turn any local vertical `9:16` video (or trending idea) into a **high-retention, Search-ranked Instagram Reel** — engineered specifically for **fast, human-like, zero-error execution in Desktop & Android Phone Desktop Mode (`980px`)**.

---

## 1. End-to-End Video-to-Viral-Reel Pipeline

Follow this exact sequence whenever the user wants to upload a Reel or build a Reels SEO workflow:

1. **Step 1 — Account & Safety Ready (`ig_status`)**
   - Confirms active `@username`, Meta Business Suite link, and Safety Governor daily cap (`2`–`4` Reels/day).
   - Never installs the Lock HUD over Instagram's login screen (`email`/`pass` login forms are auto-detected).

2. **Step 2 — Trend & Live Video Keyword Discovery (`ig_trend_search` + `ig_keyword_research`)**
   - Find hot, keyword-matched topics via `ig_trend_search { keywords: "<niche>", sources: "all", limit: 6 }` (scans **Google Trends RSS**, **Google News RSS**, **Hacker News**, and **X Trends** — preserves 2-char tags like `ai`, `3d`, `ux` and returns a clean `cover_title_hook` + `ig_hook` + `suggested_hashtags`).
   - Run `ig_keyword_research { topic, niche, region }` to pull BOTH **Google Web Suggest** and **YouTube Video Suggest (`ds=yt`)** (`video_search_phrases`) plus clean 3–5 niche hashtags and a 64-char Profile Name SEO formula.

3. **Step 3 — Native MP4/MOV Video & Cover Spec Check (`ig_inspect_media`)**
   - Inspect the local Reel file (and optional custom cover image) before touching the browser:
     - Parses native MP4 `tkhd` dimensions, rotation, H.264/HEVC codec, audio track (`has_audio`), duration (`>= 3s`, sweet spot `15–60s`), and WebP/PNG/JPEG cover dimensions.
     - Automatically flags silent videos, horizontal `16:9` clips, `<3s` videos, `>8 MB` covers, and third-party TikTok/CapCut watermark filenames.

4. **Step 4 — Pro 5-Surface Reels SEO Package (`ig_seo_generate` + `ig_audit_caption`)**
   - Call `ig_seo_generate { topic, niche, format: "reel", language: "English" | "Hinglish" | "Hindi", live_keywords: true }`.
   - Align all **5 Instagram Search Surfaces**:
     1. **Spoken Audio (ASR)**: Say `primary_keyword` clearly in `0–3s` and echo semantic keywords mid-clip (`spoken_keyword_cues`).
     2. **On-Screen Text (OCR)**: Display `on_screen_text_hook` (2–4 giant words) inside the center `4:5` safe zone.
     3. **Above-the-Fold Hook (`<= 125` chars)**: Pick the strongest option from the 5 ranked `hook_variants[]` (`contrarian`, `mistake_cost`, `curiosity_gap`, `numbered_blueprint`, `insider_mechanism`, `transformation`, `story_open`).
     4. **Accessibility Alt Text (`<= 100` chars)**: Always pass `alt_text` describing the visual + primary keyword.
     5. **3–5 Tiered Niche Hashtags (`hashtag_tiers`)**: 1 Core Topic + 2 Mid-Volume Niche + 1–2 Discovery/Intent tags (zero banned/pod tags).
   - Run `ig_audit_caption { caption, alt_text, format: "reel", primary_keyword }` to verify the **6-Dimension Scorecard** (`hook_stop_power`, `search_index_strength`, `sends_and_saves_magnet`, `hashtag_precision`, `mobile_readability`, `meta_policy_safety`). If any penalty fires, apply `auto_fixed_caption`.

5. **Step 5 — Profile-Grid-Safe 9:16 Cover (`ig_thumbnail_prompt` → `deepx_ig_generate_cover`)**
   - Generate a `9:16` (`1080×1920`) cover with headline and focal subject locked strictly inside the center `4:5` / `1:1` band so nothing crops on the 3-column Instagram Profile Grid.
   - Or extract/optimize a crisp local frame with `scripts/render_cover.py --video <reel.mp4> --at 1.5 --aspect 9:16 --out ~/ig-covers/cover.jpg`.

6. **Step 6 — 1-Round Approval Gate & Fast Human-Like Upload (`ig_publish_reel`)**
   - Confirm timing (`publish_now` or `schedule_time_iso`), cover (`cover_path` or `cover_choice: "none"`), and exact caption/Alt Text (`caption_approved: true`) in **ONE** question.
   - Pass `aspect_crop: "original"` (preserves `9:16`), `cover_path`, `caption`, `hashtags`, `alt_text`, and optional `location` / `share_to_feed` / `hide_like_counts`.
   - Use `dry_run: true` anytime you want a live preview screenshot right before `Share`, or `save_draft: true` (safely routes to Meta Business Suite and never clicks live `Share` on Instagram Web).

7. **Step 7 — First-Hour Velocity Playbook**
   - Show the returned `show_user` Proof Screenshot to the user.
   - Share `first_comment_idea` (pin within 60s to spark authentic comments) and `story_reshare_copy` to boost initial watch-time and DM Sends per Reach.

---

## 2. Phone Desktop Mode (`980px`) & Non-Bot Smoothness Guarantees

- **Natural Human Pointer/Touch Events**: All taps dispatch realistic `pointerover → pointerdown → mousedown → focus → pointerup → mouseup → click` sequences with natural off-center coordinates (`pointerType: "touch"` on phone) — never synthetic `(0, 0)` bot clicks.
- **Collapsed Icon-Only Sidebar Ready**: Automatically targets `svg[aria-label="New post"]` / `Create` on narrow `980px` Phone Desktop Mode screens where sidebar text labels hide.
- **Self-Healing Modals & Popups**: Auto-dismisses `"Video posts are now shared as reels"` (`OK`), cookies, notifications, and stale leftover dialogs cleanly without timeouts.
- **Top-Docked Compact Lock HUD**: Docks cleanly at the top on Phone Desktop Mode (`Pause` / `⇅` / `Unlock`) so bottom Crop/Zoom controls stay clear, and resets cleanly between consecutive uploads.
