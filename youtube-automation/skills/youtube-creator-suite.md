---
name: youtube-creator-suite
description: "Creator Packaging, Y1-Y11 Title & Hook Formulas, AI-Slop Voice Scrubber, Community Tab Writer/Polls, Content Repurposer, Weekly Planner & Comment Audience Insights (adapted from sergebulaev/youtube-skills)."
---

# YouTube Creator Packaging, Repurposing & Growth Suite

> Adapted from **sergebulaev/youtube-skills** (MIT License). Pairs seamlessly with `youtube-seo`, `youtube-thumbnail-design`, and `youtube-automation`.

---

## 1. Y1–Y11 Packaging & Retention Formula Matrix

- **CTR Title Formulas (`Y1–Y6`, `Y11`)**:
  - `Y1` **Curiosity Gap** -> pairs with `Y7` *Restate-and-Raise (30s)*
  - `Y2` **Concrete Number / Effort Frame** -> pairs with `Y9` *Question-and-Contract (30s)*
  - `Y3` **How-I Outcome Proof** (incl. odd-precision stats) -> pairs with `Y8` *Cold-Open Payoff Tease*
  - `Y4` **Mistake / Loss Aversion** -> pairs with `Y7`
  - `Y5` **Transformation** (`I did X for N days...`) -> pairs with `Y8`
  - `Y6` **Versus / Fair Test** -> pairs with `Y9`
  - `Y11` **Third-Party Success Story** (`How [Person] Built [Result] From Zero`) -> pairs with `Y8`
  - **Shorts (`Y10`)**: Frame-one tension + loop ending (`<=45–60` chars title).
- **Title-Thumbnail Rule**: Build title and thumbnail as **one pair** that never repeats the same words.

---

## 2. Canonical Voice & Anti-AI-Slop Rules (`yt_audit_seo` + automatic scrubber)

- Strip cliché fillers (`"game-changer"`, `"deep dive"`, `"without further ado"`, `"in today's fast-paced world"`, `"smash that like button"`, performed sincerity `"not gonna lie"` / `"let me be honest"`).
- Avoid **AI vocabulary clusters** (`>= 3` words like `leverage`, `utilize`, `streamline`, `robust`, `seamless`, `ecosystem`, `paradigm` in one paragraph).
- Cap em-dashes (`—`) at **~1 per 100 words**; use `..` for spoken breath pauses in hook scripts.

---

## 3. MCP Tools Included

| Tool | Use Case |
|---|---|
| `yt_community_post` | Draft scrubbed text updates, 2–4 option polls, image-teaser captions, or audience questions, AND optionally publish directly to YouTube Studio (`publish: true`, optional `image_path` / `dry_run`). |
| `yt_comments` | List live published or held-for-review comments directly in Studio and reply, heart, approve, hide, or remove in channel voice. |
| `yt_analytics` | Read live YouTube Studio analytics (views, watch time, subscriber delta, top content, trends) across 7d–lifetime. |
| `yt_repurpose_to_youtube` | Strip off-platform artifacts (`link in bio`, `1/`, `@handles`) from blogs, X threads, LinkedIn posts, or newsletters into a native Video brief, Short script, or Community Post. |
| `yt_content_plan` | Build a sustainable 7-day YouTube plan pre-pairing Long-Form slots, Shorts funnel hooks, and off-day Community posts with CTR/Retention/Subscribes balance (pair with `yt_list_videos { include_schedule_slots: true }` to avoid schedule collisions). |
| `yt_audience_insights` | Cluster recurring questions (next-video ideas), find repeat Superfans, flag prompt-injection comment strings safely, and rank comments to reply/pin. |
