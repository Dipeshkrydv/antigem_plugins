---
name: youtube-seo
description: "YouTube Recommender SEO & High-CTR Packaging Guide (Reinforce Surface Model + Whisper/Sibling Captions): surface-specific Browse/Search/Shorts titles, Suggest keyword research, 15s hook scripts, retention descriptions with 0:00 chapters (long-form) & VideoObject Key Moments JSON-LD, focused 5-10 tags (<=260 chars), .srt subtitles, and -14 LUFS loudness targets."
---

# YouTube Recommender & Transcript-to-SEO Standards

> Enhanced with YouTube's **Reinforce** multi-surface ranking model from `deeployCO/youtube-seo-skills` (MIT License).

## 1. Multi-Surface Recommender Model (Optimize for the Right Surface)

| Surface | Primary Objective | Dominant Signals | Title & Hook Strategy |
|---|---|---|---|
| **Browse (Home)** | Session watch time + return rate | Browse CTR, persona match, freshness | Curiosity/emotion hook first; complementary `<=3`-word thumbnail |
| **Suggested** | Next-video watch time | Topical adjacency, co-view graph | Series continuity + playlist end-screen handoff |
| **Search** | Query satisfaction | Keyword/entity match + query APV | Primary keyword in **first 40 chars** (`<=70` chars total) |
| **Shorts** | Swipe-through rate + loops | `<1s` visual/audio hook, loop ending | `<=40–48` chars punchy hook + muted-readable captions |

### Retention & Engagement Benchmarks
- **0:30 Intro Retention**: target **`>= 70%`** still watching; no "Hey guys welcome back" or long intro bumpers.
- **Long-Form APV**: `>= 55%` excellent · `45–55%` good · `35–45%` needs work · `< 35%` suppressed.
- **Retention Cliffs**: Flag any `> 10%` drop within `5` seconds and map directly to transcript pacing.
- **Audio Loudness Target**: **`-14 LUFS`** integrated, true peak `<= -1 dBTP` (`~/extensions/youtube-automation/scripts/audio_loudness.py`). Under `-16 LUFS` feels quiet and hurts retention.

---

## 2. Titles, Descriptions, Entities & Key Moments Schema

- **Titles**: Use `yt_seo_optimize` (or `yt_seo_from_transcript`) to get **5 surface-tagged options** (`Browse`, `Search`, `Mixed`, `Shorts`) plus a **15-second hook script**. Keep under `70` chars (`~56` safe mobile threshold).
- **Description (1,500–4,000 chars target)**:
  - **Above the Fold (first 150 chars)**: Include primary keyword + clear payoff promise (never waste lines 1–2 on generic links).
  - **Semantic / Knowledge Graph Entities**: Mention `5–10` related entities naturally across description, chapters, and spoken script.
  - **Chapters & Google Key Moments (Long-Form Videos Only)**: First timestamp **`00:00`** (or `0:00`), **`>= 3` chapters**, each `>= 10s` apart, descriptive labels. Skip chapter blocks on Shorts (`duration < 60s` or vertical `<= 180s`). Pass `key_moments_json_ld` (`VideoObject` + `hasPart[].Clip` + `SeekToAction`) when embedding videos on web pages.
  - **Hashtags**: **`1–3` focused `#Hashtags`** at bottom (YouTube displays up to 3 above titles; `>15` invalidates all hashtags).

---

## 3. Keyword Research, Tags, Subtitles & Thumbnails

1. **Keyword Expansion (`yt_keyword_research`)**: Calls YouTube's official Suggest API (`suggestqueries.google.com`) + `a..z` expansions (zero API key needed), classifies intent (`Tutorial`, `Commercial / Review`, `Informational`, `News / Topical`), and groups **Topic Clusters**.
2. **Focused Tags (`5–10` tags, `<= 260` chars)**: Tag #1 = exact primary keyword/topic phrase, followed by clean multi-word search variations, format (`youtube shorts`), and channel name; avoid over-tagging (>12 tags) or single-word filler; never repeat any word >3 times.
3. **Subtitles & Loudness**: Upload Whisper-generated `subtitles.srt` in **Video Elements → Subtitles → Upload file (With timing)**; verify loudness (`scripts/audio_loudness.py`) pre-upload.
4. **Thumbnails & Audit (`yt_audit_seo`, `youtube-thumbnail-design`)**: `16:9` (`1280×720+`, `< 2 MB`), readable at **`120×68`** (`scripts/analyze_thumbnail.py`), empty bottom-right timestamp corner. Run `yt_audit_seo` with `target_surface`, `primary_keyword`, and optional `integrated_lufs` before publishing.
