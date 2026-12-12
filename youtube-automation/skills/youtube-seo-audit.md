---
name: youtube-seo-audit
description: "Channel Audit, Competitor Pattern Extraction, CV Thumbnail Scoring & -14 LUFS Audio Loudness Diagnostics (adapted from deeployCO/youtube-seo-skills): audit channels via YouTube Data API v3 or yt-dlp + YouTube Studio exports, compute topical authority & session chains, extract competitor hook patterns, measure thumbnail contrast/faces/CLIP SERP uniqueness, and audit -14 LUFS loudness."
---

# YouTube Channel Audit, Competitor Intel & Technical Diagnostics

> Adapted from **deeployCO/youtube-seo-skills** (`youtube-seo-audit`, `youtube-seo-competitor`, `youtube-seo-thumbnail`, `youtube-seo-video`). Uses **first-party sources only** (YouTube Data API v3, Studio CSV exports, `yt-dlp`, YouTube Suggest API, `ffmpeg`, OpenCV/CLIP) — never third-party scrapers like VidIQ or SocialBlade.

---

## 1. CLI Diagnostic Scripts (`~/extensions/youtube-automation/scripts/`)

| Script | Purpose | Command Example |
|---|---|---|
| `fetch_video.py` | Full video metadata + tags + transcript + maxres thumbnail (YouTube Data API v3 -> `yt-dlp` fallback) | `python3 ~/extensions/youtube-automation/scripts/fetch_video.py "https://youtube.com/watch?v=VIDEO_ID" --transcript` |
| `fetch_channel.py` | Channel details, topic IDs, recent uploads, top videos by views | `python3 ~/extensions/youtube-automation/scripts/fetch_channel.py "@handle" --recent 25 --top 25` |
| `analyze_thumbnail.py` | OpenCV dominant hex colors, luminance contrast stddev, Haar face count + area %, MSER text density, mobile 120×68 previews, CLIP SERP similarity | `python3 ~/extensions/youtube-automation/scripts/analyze_thumbnail.py "thumb.jpg" --serp-dir "./serp_grid"` |
| `audio_loudness.py` | FFmpeg `loudnorm` pass (`-14 LUFS` target, `<= -1 dBTP` true peak, `4-15 LU` range) on local renders OR YouTube URLs | `python3 ~/extensions/youtube-automation/scripts/audio_loudness.py "/path/to/video.mp4"` |

---

## 2. Weighted Channel Audit Framework (100-Point Health Score)

- **Retention & Watch Time (25% — Live Studio via `yt_analytics` or Studio CSV)**: APV median (`>=55%` excellent, `45-55%` good, `<35%` suppressed), `0:30` intro retention (`>=70%`), retention cliffs (`>10%` drop in `<5s`). Never guess Tier 1 numbers without reading live Studio data (`yt_analytics`) or a Studio Analytics CSV export.
- **Video Metadata Quality (18%)**: Browse vs Search surface titles (`<=70` chars), above-fold 150-char keyword hook, `8-15` Knowledge Graph entities, `0:00` Key Moments chapters (`>=3`), manual `.srt` captions, tags `<500` chars.
- **Thumbnails & CTR (15%)**: `120x68` mobile legibility hard gate, luminance contrast `stddev >= 40`, `<= 4` words complementary to title, CLIP SERP avg cosine `< 0.55` pattern-break.
- **Topical Authority (12%)**: Topic concentration across last 25 uploads (flag niche drift).
- **Content Strategy & Cadence (10%)**: Regular upload rhythm + `>=8 min` mid-roll eligibility + Shorts funnel.
- **Channel Setup & Playlists (8%)**: Session-chain playlists (`>=5` videos each in binge order), trailer + featured video.
- **Discoverability (7%)**: Translated metadata/captions for top audience countries, max 3 bottom hashtags.
- **Engagement (5%)**: Like-to-view ratio, first-60m comment velocity, pinned reply rate.

---

## 3. Competitor Pattern Extraction (Without Third-Party Tools)

1. Identify 3–5 niche competitors via `YOUTUBE_API_KEY` search or `yt-dlp "ytsearch20:<keyword>" --flat-playlist -J`.
2. Pull top 10 recent winners + bottom 10 performers (`scripts/fetch_channel.py`).
3. Extract **title formulas** (`How I [X] in [Time]`, `[Number] Mistakes...`), **hook speed** in first 15s (`scripts/fetch_video.py --transcript`), and **unoccupied thumbnail styles** (`scripts/analyze_thumbnail.py`).
4. Run `yt_keyword_research { seed }` to capture first-party Suggest demand proxies and cluster pillar/satellite topics.
