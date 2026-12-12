---
name: youtube-channel-setup-seo
description: "Fixed YouTube Channel Creation, Brand Account Setup, Feature Verification & Channel-Level SEO Playbook: complete SOP for creating channels (yt_setup_channel), configuring Customization (/editing/profile), Studio Channel Keywords, Upload Defaults, Feature Eligibility (Intermediate phone verification for thumbnails/15m+ videos), Topical Playlists (yt_playlists), and clean 5-10 tag + processing-safe publishing discipline."
---

# YouTube Channel Creation, Branding & SEO Management Guide

> Authoritative SOP for setting up new YouTube channels and managing channel-level + upload-level SEO cleanly inside YouTube Studio (`yt_setup_channel`, `yt_playlists`, `yt_channel_profile`).

---

## 1. Channel Creation & Account Architecture (`yt_setup_channel { action: "create_channel" }`)

1. **Personal Channel vs. Brand Account**:
   - **Personal Channel**: Bound directly to a single Google account (`1:1`). Fine for a solo creator's main channel, harder to hand off permissions later.
   - **Brand Account Channel (Recommended for Business / Multi-Channel / Studio Delegation)**: Created via `youtube.com/channel_switcher` → **Create a channel**. Supports multiple managers/editors via Studio Permissions, keeps personal email private, and isolates niche/format experiments (e.g., separate Hindi Shorts channel vs. Long-Form English channel).
2. **Naming & `@handle` Rules**:
   - **Channel Name** (`<= 50` chars recommended): Memorable, readable at small mobile sizes, signals core topic/promise when helpful — never stuff comma-separated keywords into the Channel Name.
   - **Handle (`@handle`, 3–30 chars)**: Match or closely mirror the Channel Name (`@SachiSeekh`, lowercase/CamelCase without confusing underscores or random digits). Short handles improve comment replies, Shorts mentions, and brand search.

---

## 2. Feature Verification Gates (CRITICAL for New Channels)

Before uploading long videos or custom `16:9` thumbnails on a newly created channel, inspect **`Feature eligibility`** (`yt_setup_channel { action: "inspect" }`):

| Tier | How to Unlock | Unlocks Required for Automation |
|---|---|---|
| **1. Standard features** | Enabled automatically at channel creation | Upload standard videos, create playlists, add collaborators |
| **2. Intermediate features** | **Verify phone number** in `Studio → Settings → Channel → Feature eligibility` | **Custom thumbnails (`16:9`)**, **videos longer than 15 minutes**, live streaming |
| **3. Advanced features** | Video verification, valid ID, or ~2 months consistent channel history | **Clickable external links in video descriptions**, pinned comment links, higher daily upload quota, Content ID appeals |

- **Rule**: If a new channel still has **Intermediate features = Eligible (unverified)**, **custom thumbnail upload on long-form videos and `>15 min` uploads will fail in Studio** until phone verification is completed by the owner.

---

## 3. Channel-Level Customization & Branding (`/editing/profile`)

Configure cleanly using `yt_setup_channel { action: "configure_customization", ... }` (supports `channel_name`, `handle`, `description`, `contact_email`, `avatar_path`, `banner_path`, `watermark_path`):

1. **Channel About / Description (`<= 1,000` chars)**:
   - **First 100–125 characters (Search Snippet Hook)**: State clearly what viewers get + 2–3 natural topic phrases (e.g., who the channel is for, format, and core theme).
   - **Body**: Outline 2–3 core content pillars + posting cadence (e.g., Shorts Mon/Wed/Fri or Weekly Deep Dives). Keep natural prose — zero comma-separated keyword dumps.
   - **Contact & Links**: Business email in `#email-input` and verified community/website links cleanly organized.
2. **Visual Branding Specs**:
   - **Profile Picture**: **`800 × 800 px`** (PNG/JPG `<= 4 MB`), keep face/logo inside central circle safe area.
   - **Banner Image**: **`2560 × 1440 px`** (max `6 MB`); ALL critical text/logos MUST sit inside the universal center safe zone (**`1546 × 423 px`**) so mobile, desktop, and TV crops never slice typography.
   - **Video Watermark**: **`150 × 150 px`** square transparent PNG or clean icon shown bottom-right of horizontal players.
3. **Home Tab Layout (`/editing/sections`)**:
   - Use **`For you`** (YouTube-personalized shelf), **`Uploads`** / **`Shorts`**, and **2–4 curated Series Playlists** on top so binge sessions flow naturally.

---

## 4. Channel Keywords & Upload Defaults (`yt_setup_channel { action: "configure_settings" }`)

1. **Channel Keywords (`Settings → Channel → Basic info`)**:
   - Set **`Country of residence`** cleanly (helps regional/compliance signals, though audience language & topics drive recommendations).
   - Add **`8–12` focused, natural channel keywords (`<= 250` chars total)** covering: channel name variations, primary topic pillars, format (`hindi moral stories`, `youtube shorts`), and language.
   - **Never over-tag** with 30–50 loosely related buzzwords — YouTube treats keyword stuffing as low-trust spam.
2. **Upload Defaults (`Settings → Upload defaults`)**:
   - **Default Visibility**: **`PRIVATE`** (safe buffer while SD/HD processing & checks complete before publishing).
   - **Default Description**: Only shared channel links, social handles, or standard disclosure footer — never hardcode one video's title/topic in upload defaults.
   - **Default Tags**: Keep minimal (**`3–5` channel/niche identity tags only**, leaving room per video).
   - **Advanced Defaults**: Set default `Category` (`Entertainment`, `Education`, `Science & Technology`, etc.), `Video language`, `Title and description language`, and `Comments` (`Hold potentially inappropriate` recommended).
   - **Channel Audience Default**: Mark `"No, set this channel as not made for kids"` once in `Channel → Advanced settings` unless strictly targeting young children.

---

## 5. Playlists & Topical Authority Architecture (`yt_playlists`)

1. Group related Videos and Shorts into **topical Series Playlists (`>= 4–5` items each)** via `yt_playlists { action: "create", title, description, visibility: "PUBLIC" }`.
2. Write natural keyword-aware Playlist Titles (not just `"Series 1"`) and 1–2 sentence search-friendly Playlist Descriptions — Playlists rank independently in YouTube Search & feed **Suggested / End-Screen** binge sessions.

---

## 6. Video Publishing, Anti-Over-Tagging & Processing Discipline

- **5–10 Focused Tags Max per Video (`<= 260` chars)**: Use exact topic phrase + core variations + format (`youtube shorts` for Shorts) + channel name. Never stuff 20–30 single words or fragmented transcript tokens.
- **Natural Descriptions**: Write authentic 1–2 paragraph creator copy grounded in what the viewer actually watches. Never chop dialogue sentences arbitrarily into robotic bullet lists on story videos or Shorts.
- **Calm, Reliable UI Pacing**: Never race through Studio's `Details → Elements → Checks → Visibility` wizard or rush tag chips; verify text retention line-by-line and clean chip creation before clicking Next.
- **Wait for Processing (`wait_for_processing: true`)**: Always wait for `Uploading 100%` AND SD processing (`"SD complete"`) + copyright/suitability Checks (`"Checks complete / No issues found"`) before publishing live or capturing proof screenshots — never blindly force `"Publish anyway"` unless explicitly requested.
