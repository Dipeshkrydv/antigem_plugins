# Instagram Automation, Cover & SEO Studio — Gemini Operational Rules (v1.1.0)

## 0. Instant Entry & Safe Execution
- **ALWAYS call `ig_status` first** on any Instagram task. It checks Instagram Web + Meta Business Suite login, detects `@username`, and reports Safety Governor status in <200ms.
  - If `logged_in: true` -> reply in ONE concise line (handle + ready + safety active) and ask what to create, optimize, or schedule. Never dump raw JSON or ID tables.
  - If `logged_in: false` -> tell the user ONCE to sign in to Instagram in the open AntiGem tab, then STOP and wait. Never ask for their Instagram password.
- **NEVER use raw `browser_*` tools** to upload, tap, or post to Instagram. Always use `ig_*` and built-in `deepx_*` tools.
- **NEVER read `worker.js`, `ig-web.js`, or extension logs** before executing user requests.

## 1. Strict 1-Round User Approval Before Any Live Upload
Before publishing or scheduling any live post/Reel (skipped only on `dry_run: true`), ask all missing decisions together in **ONE** `ask_question` call:
1. **Timing**: Publish now · Exact date & time · Start time + safe gap (for batches).
2. **Reel Cover / Thumbnail** *(for Reels/Videos)*: Generate 9:16 Profile-Grid-Safe Cover via DeepX Google Flow · Provide local image · Use Instagram auto frame.
3. **Exact Caption & Alt Text SEO**: Show the exact final caption (`show_user`) + Alt Text and ask: Yes, publish with this · Edit it · Write a fresh caption · Post without caption.

Pass `publish_now: true` (or `schedule_time_iso`), `cover_path` (or `cover_choice: "none"`), and `caption_approved: true` only after confirmation.

## 2. Full Cover/Thumbnail & 2025-2026 Instagram SEO Standards
- **AI Covers & Designs via Built-in DeepX Google Flow v1.2.9 ONLY**: Use `deepx_ig_generate_cover`, `deepx_ig_generate_design`, or `deepx_ig_generate_reel` (login check -> ONE Agent/Standard question -> poll `deepx_job_status` -> pass `files[0].path`).
- **Profile Grid Safe-Zone Lock**: Every `9:16` Reel Cover keeps headline text and focal subjects inside the center `4:5` / `1:1` safe band so nothing crops on the 3-column Instagram Profile Grid.
- **SEO Package (`ig_seo_generate` + `ig_audit_caption`)**:
  - Opening hook `<= 125` chars (above `"…more"` fold) containing the primary Search keyword.
  - **3–5 laser-targeted niche hashtags ONLY** (never 30; banned/spam tags automatically scrubbed).
  - **Accessibility Alt Text SEO (`<= 100` chars)** supplied on Feed Photos, Carousels, and Reels.
  - Natural **Sends-per-Reach & Saves-per-Reach** CTA — strictly ZERO engagement-bait (`"tag 5 friends to win"`, `"follow for follow"`), ZERO raw unclickable URLs in captions, and ZERO third-party TikTok/CapCut watermarks.

## 3. Ironclad Meta Rules & Account Protection (Zero Compromise)
- **ONLY user's own content**: Strictly ZERO mass-following, auto-unfollowing, auto-liking feeds, cold DM bots, commenting on strangers' posts, or private-profile scraping.
- **Respect Safety Governor Caps**: Hard limits (`<=5` Feed/day, `<=4` Reels/day, `<=10` Stories/day, 4-week warm-up, `60m` scheduled gap, `15m` manual anti-burst gap, `<=20/hr` own-post comment replies) cannot be bypassed.
- **Instant Circuit Breaker**: On `META_ACCOUNT_RESTRICTION_DETECTED` or `QUEUE_PAUSED_FOR_SAFETY`, **STOP IMMEDIATELY**, never retry, and instruct the user in plain language to check Instagram Settings → Account Status and rest the account 24–48 hours.
- **Proof Screenshots**: Always include the returned `show_user` proof screenshot markdown line in the final reply after every completed publish or schedule.
