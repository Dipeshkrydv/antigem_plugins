---
name: trending-topic-research
description: Real-time trending topic search engine and deep article reader ($0, zero API keys). Finds live trending topics from Google Trends, Google News, Wikipedia Top Views, and Reddit, reads the real articles/facts/numbers behind the topic, and writes an Antigravity-ready `TOPIC_RESEARCH.md` + `TOPIC_RESEARCH.json` brief for simple, human, 11-15 age-friendly scripts (short or 10-20+ min). Use whenever the user asks to find trending topics, search viral video ideas, read a trending story, or load real facts into Antigravity before writing a script.
---

# Trending Topic Search & Deep Reader (For Antigravity)

Simple `$0` tool that **searches real-time trends**, **reads the real story & facts**, and **loads them straight into Antigravity** (`TOPIC_RESEARCH.md` + `TOPIC_RESEARCH.json`).

## How to Run

```bash
# 1. Search top live trends for a video style
python3 scripts/trends.py --style stickman --limit 5

# 2. Search AND deeply read the #1 (or #2) live trend -> saves TOPIC_RESEARCH.md + JSON
python3 scripts/trends.py --style finance --read --pick 1 --duration 600 --out-dir ./my_project

# 3. Read any specific topic or article URL directly
python3 scripts/trends.py "Why Roman concrete heals its own cracks" --read --style vox --out-dir ./my_project
python3 scripts/trends.py "https://en.wikipedia.org/wiki/Physarum_polycephalum" --read --out-dir ./my_project
```

Inside `2d-video-editing-studio`, you can also use the shortcut commands:
```bash
python3 studio.py trends --style <style> --read --project projects/<name>
python3 studio.py read-topic "<topic or URL>" --style <style> --project projects/<name>
```

## Rules for Antigravity After Reading `TOPIC_RESEARCH.md`
1. **Use real verified facts only** from `TOPIC_RESEARCH.md` (numbers, dates, real story beats) — never invent fake stats.
2. **Write for ages 11–15 in simple everyday human English** (or the user's chosen language): short sentences, clear curiosity hook, relatable real-life examples, zero textbook jargon.
3. **For 10–20 min videos:** Expand chapter-by-chapter (2–3 min per chapter, ~140–160 words/min) and lock Phase-1 `STYLE_REF + CHAR_XX + LOC_XX` anchors.
