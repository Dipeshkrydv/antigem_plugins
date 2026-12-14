---
name: instagram-meta-safety
description: "Ironclad Meta & Instagram Account Safety, Anti-Ban & Policy Compliance Architecture (v1.1.0): zero prohibited automation, hard daily/hourly safety ceilings, 4-week gradual warm-up ramp, natural bell-curve human pacing & off-center touch/pointer taps, SHA-256 anti-duplicate ledger, banned-hashtag & engagement-bait firewall on both publish and schedule, safe save_draft guard, and instant Meta warning circuit breaker."
version: 1.1.0
---

# Meta Rules, Account Safety & Anti-Ban Shield (v1.1.0)

Protecting your Instagram account's long-term health, trust score, and reach is **non-negotiable**. Every tool in `instagram-automation` is engineered around Meta's Terms of Use, Community Standards, and Instagram's automated-behavior defenses.

---

## 1. Strict Prohibited-Action Boundary (Built In, Never Violated)

This plugin is strictly a **Creator Content Publishing, Cover/Thumbnail & SEO Assistant** for accounts **you own and sign into yourself**. It will **NEVER**:
- Mass-follow, auto-follow, or auto-unfollow accounts.
- Auto-like feeds, stories, or strangers' posts.
- Send cold, bulk, or unsolicited DMs.
- Auto-comment on other users' posts or run engagement pods.
- Scrape private accounts or harvest follower/following lists.
- Ask for, store, or transmit your Instagram password (you sign in once directly inside AntiGem's WebView).

---

## 2. Hard-Capped Instagram Account Safety Governor (`ig_safety_settings`)

Values beyond these hard ceilings are **clamped automatically** — users and agents can only make them stricter, never looser:

| Safety Guardrail | Safe Default | Hard Ceiling / Floor | Why Meta Cares |
|---|---:|---:|---|
| **Feed Posts / Carousels per day** | `2 / day` | `max 5 / day` | Exceeding 5 feed posts/day triggers spam suppression & follower fatigue. |
| **Reels per day** | `2 / day` | `max 4 / day` | Burst-uploading Reels signals bot/aggregator behavior. |
| **Stories per day** | `4 / day` | `max 10 / day` | Spaced naturally across the day (`>= 20–45 min` apart). |
| **Combined Feed + Reels per day** | `4 / day` | `max 10 / day` | Protected by **4-week automatic warm-up ramp (`2 → 3 → 4 → 5`)**. |
| **Gap Between Scheduled Posts** | `120 min` | `floor 60 min` | Never posts back-to-back on robotic intervals. |
| **Manual Publish Anti-Burst Gap** | `15 min` | `floor 15 min` | Stops accidental rapid-fire publishing. |
| **Own-Post Comment Replies** | human-spaced | `max 20 / hr`, `>= 45s` gap | Prevents Instagram's `"Try Again Later"` comment action block. |
| **Active Hours Window** | `08:00–22:00` | `>= 4h` local window | Keeps posting natural to human daylight waking hours. |
| **Randomized Human Jitter** | `±12 min` | `0–25 min` | Avoids robotic `:00:00` clock-tick posting patterns. |
| **Duplicate Media & Caption Guard** | `30 days` | SHA-256 file + caption | Stops reposting identical files (even renamed) or identical copy. |
| **Overdue Catch-Up Protection** | Re-slots safely | Max `1` post/tick | If AntiGem was closed, missed posts NEVER burst all at once. |

---

## 3. Safest Publishing Hierarchy (Prefer Official Meta Schedulers)

1. **Scheduled Posts (`15 min – 29 days` ahead)**: When your Professional (Creator/Business) Instagram account is linked to **Meta Business Suite (`business.facebook.com`)**, `ig_schedule` hands schedules directly to **Meta's own Planner**. Meta publishes from its own servers while your device is offline — **zero bot footprint**!
2. **Official Instagram Graph API (`ig_meta_connect`, optional)**: For Professional accounts with HTTPS media URLs, publishes through Meta's official `graph.facebook.com` Content Publishing API.
3. **Direct Instagram Web (`www.instagram.com`)**: Works for ALL account types (Personal, Creator, Business) inside your own logged-in AntiGem session with calm human micro-pauses (`380–1400ms`), clean debugger leasing, and Phone Deep AI Screen Lock HUD.

---

## 4. Instant Meta Warning / Checkpoint Circuit Breaker

Before and after every publish or comment action, the engine scans page dialogs, banners, and URLs for ANY Meta warning signal:
- `"Try Again Later"` / `"We restrict certain activity"` / `"Action Blocked"`
- `"We suspect automated behavior"` / `"We limit how often"`
- `"Confirm it's you"` / `"Help us confirm you own this account"` / `/challenge/`
- `"Community Guidelines"` / `"Temporarily locked"` / `"Suspended"`

**If ANY trigger appears:**
1. Immediately aborts (zero retries!).
2. Releases lock & debugger cleanly.
3. Auto-pauses the entire scheduler queue (`kind: "restriction"`) and blocks manual publishing.
4. Tells the user plainly to inspect **Instagram → Settings → Account Status** and rest the account **24–48 hours**.
5. When the user later resumes via `ig_manage_queue { action: "resume" }`, the governor **automatically halves daily volume and restarts the 4-week warm-up ramp** so the account stays completely safe!
