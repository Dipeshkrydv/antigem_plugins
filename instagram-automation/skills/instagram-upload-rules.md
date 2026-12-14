---
name: instagram-upload-rules
description: "Fixed 7-Step Instagram Upload Rulebook & Plain-Language User Prompting Contract (v1.1.0): account verification, native MP4/WebP & watermark inspection, Pro 5-Surface IG SEO + Alt Text + 3-5 tiered niche hashtags, Profile-Grid-Safe Cover discipline, single-round user approval, fast human-like Desktop & Phone Desktop Mode (980px) upload with top-docked Lock HUD, safe save_draft routing, and friendly needs_user_input / user_message handling."
version: 1.1.0
---

# Fixed 7-Step Instagram Upload Rulebook (v1.1.0)

Follow these exact 7 steps on every Instagram Photo, Carousel, Reel, or Story upload. Never skip safety checks, never stuff 30 spam hashtags, and whenever user input is required, stop retrying and explain clearly in plain language.

---

## 1. The 7-Step Instagram Upload Rulebook

1. **Step 1 — Account & Safety Gate (`ig_status`)**
   - Verify `logged_in`, active `@username`, Business Suite status, and confirm Safety Governor is active (not paused from a Meta warning).
   - Never ask the user for their Instagram password — they sign in once directly in AntiGem's browser tab.

2. **Step 2 — Native Media & Watermark Inspection (`ig_inspect_media`)**
   - Inspect all local photos/videos first:
     - Feed Photos / Carousels: `4:5` (`1080×1350`) is optimal for mobile feed real estate; ensure all Carousel slides share the same aspect ratio so Slide 1 doesn't awkwardly crop Slides 2–10.
     - Reels: `9:16` (`1080×1920`), `3s–180s` (sweet spot `15–60s`), clean original export with **zero TikTok/CapCut watermarks**.
     - Covers: `< 8 MB` JPEG/PNG.

3. **Step 3 — 2025–2026 Instagram SEO Packaging (`ig_seo_generate` + `ig_audit_caption`)**
   - **Line 1 Hook (`<= 125` chars)**: Must land completely BEFORE Instagram's `"…more"` truncation AND carry the primary Instagram Search keyword naturally.
   - **3–5 Niche Hashtags ONLY**: Never stuff 20–30 tags. Run `ig_audit_caption` to verify zero banned/spam-pod hashtags, zero Meta engagement bait (`"tag 5 friends to win"`), and zero unclickable raw URLs.
   - **Accessibility Alt Text SEO (`<= 100` chars)**: Always supply clean, descriptive Alt Text (Instagram indexes it for Search & Explore!).

4. **Step 4 — Profile-Grid-Safe Cover / Thumbnail (`ig_thumbnail_prompt` -> `deepx_ig_generate_cover`)**
   - Every Reel benefits massively from a crisp custom `9:16` Cover where headline text and focal subjects stay strictly inside the **center `4:5` / `1:1` Profile Grid Safe Zone** so nothing crops awkwardly on the user's profile grid.
   - Generate AI covers via built-in **DeepX Google Flow v1.2.9** (`deepx_ig_generate_cover`).

5. **Step 5 — Single-Round User Approval Before Publishing**
   - Present timing, Reel cover choice (if not provided), and the exact final caption + hashtags + Alt Text (`show_user`) in **ONE** `ask_question` card.
   - Never publish without explicit `caption_approved: true` and timing (`publish_now: true` or `schedule_time_iso`).

6. **Step 6 — Calm Human-Paced Upload & Proof (`ig_publish`, `ig_publish_reel`, `ig_publish_story`)**
   - Keep `aspect_crop: "original"` (default) so vertical `4:5` posts and `9:16` Reels are never square-cropped.
   - For scheduled posts (`15m–29d`), prefer Meta Business Suite native Planner when linked so Meta publishes from its own servers with zero background device automation!
   - Always check the returned `proof` screenshot and include `show_user` in your final message.

7. **Step 7 — Respect Any Meta Warning Immediately (Zero Retry Loops)**
   - If `META_ACCOUNT_RESTRICTION_DETECTED` or `QUEUE_PAUSED_FOR_SAFETY` ever fires, **STOP IMMEDIATELY**. Do NOT retry or attempt workarounds. Tell the user clearly to check Instagram Settings → Account Status and wait 24–48h.

---

## 2. Plain-Language `needs_user_input: true` Contract

Whenever any tool returns `needs_user_input: true`, stop retrying and tell the user clearly using `user_message`:

| `action_required` | Friendly Plain-Language Action |
|---|---|
| `LOGIN_REQUIRED` | Ask the user to sign in once to Instagram in the open AntiGem tab, then reply `"continue"`. |
| `PREFLIGHT_APPROVAL_REQUIRED` | Show all questions in `ask_user` (including exact `show_user` caption preview) in ONE `ask_question` card. |
| `META_ACCOUNT_RESTRICTION_DETECTED` / `QUEUE_PAUSED_FOR_SAFETY` | Explain calmly that the Safety Shield paused automation because Instagram showed a restriction/check; tell them to verify Account Status manually and wait 24–48h before calling `ig_manage_queue { action: "resume" }`. |
| `META_POLICY_CAPTION_BLOCKED` | Explain which engagement-bait phrase triggered the Meta Policy guard and suggest a clean, natural question CTA instead. |
| `DUPLICATE_POST_BLOCKED` | Explain the file or caption matches a post from the last 30 days and offer to vary the caption or pick a fresh asset. |
| `DAILY_QUOTA_REACHED` / `COOLDOWN_ACTIVE` | State the exact daily safety cap or cooldown remaining and offer to schedule the post cleanly for the next safe slot with `ig_schedule`. |
| `USER_PAUSED_LOCK` / `USER_UNLOCKED_LOCK` | Let them know they tapped Pause or Unlock on screen and ask if they'd like to resume. |
| `BS_LOGIN_REQUIRED` / `IG_NOT_LINKED_IN_BUSINESS_SUITE` | Explain that Stories / native Meta Planner scheduling require a Professional IG account linked in Meta Business Suite (`business.facebook.com`). |
| `FILE_NOT_FOUND` / `MEDIA_PATH_REQUIRED` / `VIDEO_PATH_REQUIRED` | Tell them cleanly which photo/video path is missing and ask for the valid local file path. |
| `DELETE_CONFIRMATION_REQUIRED` | Confirm explicitly before permanently deleting any Instagram post. |
