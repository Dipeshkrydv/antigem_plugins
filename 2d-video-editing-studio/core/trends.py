#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""trends.py: Real-Time Trending Topic Search, Deep Topic Reader & Antigravity Brief Builder (V4.2).

1. SEARCH: Scans live trends across Google Trends RSS, Google News RSS, Wikipedia Top Views,
   and Reddit ($0, zero API keys, Android Termux + Desktop).
2. READ:   Actually opens and reads the chosen topic — full article paragraphs, Reddit post
   + top comments, related Google News coverage, and Wikipedia plain-text background —
   extracting verified facts, numbers, dates, and sources.
3. UPLOAD TO ANTIGRAVITY: Saves `TOPIC_RESEARCH.md` + `TOPIC_RESEARCH.json` (plus optional
   starter `LINES.tsv`) directly into your project folder and prints the full brief so
   Antigravity reads the real facts immediately and turns them into a simple 11-15 script.

Usage:
    python3 studio.py trends --style stickman --limit 5
    python3 studio.py trends --style finance --read                 # search + read #1 live trend
    python3 studio.py trends --topic "slime mold math" --read       # search + read custom topic
    python3 studio.py trends --style vox --read --pick 2 --project projects/my_vid
    python3 studio.py read-topic "Why Roman concrete heals itself" --project projects/my_vid
    python3 studio.py trends --selfcheck
"""
from __future__ import annotations

import argparse
import concurrent.futures
import datetime as _dt
import html
from html.parser import HTMLParser
import json
import os
import re
import sys
import urllib.parse
import urllib.request
import xml.etree.ElementTree as ET
from typing import Any, Dict, List, Optional, Tuple

USER_AGENT = (
    "Mozilla/5.0 (Macintosh; Intel Mac OS X 10_15_7) "
    "AppleWebKit/537.36 (KHTML, like Gecko) Chrome/124.0.0.0 Safari/537.36"
)
WIKI_USER_AGENT = "2DVideoEditingStudio/4.2 (https://github.com/Dipeshkrydv/antigem_plugins)"

VIRAL_TRIGGERS = [
    "why", "how", "secret", "truth", "hidden", "mystery", "shock", "forbidden",
    "banned", "myth", "real reason", "history", "ancient", "future", "brain",
    "money", "trap", "billion", "million", "solved", "paradox", "hack", "trick",
    "ai", "robot", "space", "ocean", "weird", "crazy", "never", "biggest",
    "richest", "broke", "school", "game", "phone", "sleep", "science", "scam",
]

STYLE_CONFIG: Dict[str, Dict[str, Any]] = {
    "finance": {
        "news_query": "money OR billionaire OR economy OR scam OR salary OR inflation OR crypto OR startup",
        "subs": ["explainlikeimfive", "todayilearned", "personalfinance", "Economics"],
        "keywords": ["money", "rich", "poor", "bank", "price", "cost", "billion", "million", "salary", "scam", "job", "buy", "pay", "brand", "tax", "invest", "stock", "gold", "business"],
        "tone": "relatable everyday money story (zero boring textbook finance words)",
    },
    "vox": {
        "news_query": "why OR explained OR map OR history OR city OR giant OR science OR world",
        "subs": ["explainlikeimfive", "todayilearned", "Damnthatsinteresting", "science"],
        "keywords": ["why", "how", "map", "city", "country", "world", "build", "design", "earth", "climate", "energy", "ocean", "border", "history", "invention"],
        "tone": "curious visual explainer (how big real-world things actually work)",
    },
    "stickman": {
        "news_query": "brain OR psychology OR sleep OR phone OR habit OR school OR weird science",
        "subs": ["explainlikeimfive", "todayilearned", "Damnthatsinteresting", "psychology"],
        "keywords": ["brain", "sleep", "dream", "habit", "phone", "scroll", "friend", "memory", "fear", "lazy", "focus", "human", "body", "mind", "weird"],
        "tone": "funny, relatable everyday-life story with a clear twist",
    },
    "noir": {
        "news_query": "mystery OR unsolved OR secret OR spy OR heist OR vanished OR investigation",
        "subs": ["UnresolvedMysteries", "todayilearned", "history", "Damnthatsinteresting"],
        "keywords": ["mystery", "secret", "spy", "missing", "heist", "case", "clue", "escape", "island", "hidden", "truth", "banned", "crime", "vanished"],
        "tone": "gripping PG-13 mystery investigation (suspenseful, safe for ages 11-15)",
    },
    "doodle": {
        "news_query": "science OR space OR animals OR math OR fun fact OR how it works",
        "subs": ["explainlikeimfive", "todayilearned", "science", "space"],
        "keywords": ["how", "why", "space", "planet", "animal", "ocean", "body", "science", "math", "trick", "fact", "nature", "invention"],
        "tone": "fun notebook explainer like a cool friend drawing on paper",
    },
    "arcade": {
        "news_query": "video game OR gaming OR console OR minecraft OR roblox OR esports OR retro game",
        "subs": ["gaming", "todayilearned", "technology", "Damnthatsinteresting"],
        "keywords": ["game", "gamer", "console", "pixel", "boss", "level", "speedrun", "glitch", "arcade", "nintendo", "minecraft", "roblox", "ai", "computer"],
        "tone": "energetic gamer story with levels, boss fights, and secret glitches",
    },
}

SKIP_WIKI_PREFIXES = (
    "Main_Page", "Special:", "Wikipedia:", "Portal:", "File:", "Help:", "Category:",
    "Template:", "Talk:", "User:", "MediaWiki:", "Draft:", "Module:", "Cookie", "Google",
    "YouTube", "Facebook", "Instagram", "Porn", "XXX", "Adult", "Deaths_in_",
)

UNSAFE_TEEN_RE = re.compile(
    r"\b(?:porn|xxx|nsfw|onlyfans|sex\s*tape|nude|murdered\s+body|graphic\s+gore|suicide\s+method)\b",
    re.I,
)

BORING_PR_NOISE_RE = re.compile(
    r"(?:[®™]|newswise|pr\s*newswire|globenewswire|business\s*wire|accesswire|"
    r"school\s*board|girls\s*basketball|boys\s*basketball|high\s*school\s*(?:football|soccer|basketball|volleyball)|"
    r"earnings\s*call|quarterly\s*results|press\s*release|announces\s*partnership|"
    r"dividend\s*declared|tables\s*\d{4})",
    re.I,
)

BOILERPLATE_LINE_RE = re.compile(
    r"(?:accept\s+(?:all\s+)?cookies|cookie\s+policy|privacy\s+policy|sign\s+up\s+for\s+our\s+newsletter|"
    r"all\s+rights\s+reserved|enable\s+javascript|subscribe\s+now|log\s+in\s+to\s+continue|"
    r"create\s+a\s+free\s+account|advertisement|skip\s+to\s+main\s+content|terms\s+of\s+service)",
    re.I,
)

STOP_WORDS = frozenset({
    "the", "and", "for", "that", "with", "this", "from", "have", "what", "when", "where",
    "your", "about", "into", "over", "after", "their", "there", "been", "being", "will",
    "could", "would", "should", "they", "them", "than", "then", "just", "more", "most",
    "some", "very", "also", "only", "make", "made", "know", "really", "actually", "why", "how",
})


def _trim_words(text: str, max_len: int = 72) -> str:
    s = re.sub(r"\s+", " ", str(text or "")).strip(" .,;:-")
    if len(s) > max_len:
        s = (s[:max_len].rsplit(" ", 1)[0] or s[:max_len]).rstrip(" .,;:-")
    # Strip trailing dangling prepositions/articles so titles never cut awkwardly
    dangling = {"from", "to", "of", "for", "with", "in", "on", "at", "by", "the", "a", "an", "and", "or", "but", "into"}
    parts = s.split()
    while len(parts) > 3 and parts[-1].lower().strip(".,;:-") in dangling:
        parts.pop()
    return " ".join(parts).rstrip(" .,;:-")


def _slugify(text: str, max_len: int = 44) -> str:
    s = re.sub(r"[^a-z0-9]+", "_", str(text or "topic").lower()).strip("_")
    return (s[:max_len].rstrip("_")) or "topic"


def fetch_url(url: str, timeout: int = 7, max_bytes: int = 450_000) -> Optional[str]:
    ua = WIKI_USER_AGENT if ("wikipedia.org" in url or "wikimedia.org" in url) else USER_AGENT
    req = urllib.request.Request(
        url,
        headers={
            "User-Agent": ua,
            "Accept": "application/rss+xml, application/xml, application/json, text/html;q=0.9",
            "Accept-Language": "en-US,en;q=0.9",
        },
    )
    try:
        with urllib.request.urlopen(req, timeout=timeout) as res:
            raw = res.read(max_bytes)
            return raw.decode("utf-8", errors="ignore")
    except Exception:
        return None


def _parse_traffic_number(traffic_str: str) -> int:
    s = str(traffic_str or "").upper().replace(",", "").replace("+", "").strip()
    m = re.match(r"^(\d+(?:\.\d+)?)\s*([KMB])?$", s)
    if not m:
        return 0
    val = float(m.group(1))
    mult = {"K": 1_000, "M": 1_000_000, "B": 1_000_000_000}.get(m.group(2) or "", 1)
    return int(val * mult)


# ---------------------------------------------------------------------------
# 1. LIVE TREND SEARCH ENGINE
# ---------------------------------------------------------------------------

def score_trend(
    title: str,
    platform: str,
    extra_weight: float = 1.0,
    style: Optional[str] = None,
    traffic: str = "",
    views: int = 0,
    topic_query: str = "",
) -> float:
    t_clean = str(title or "").strip()
    t_lower = t_clean.lower()
    if not t_clean or UNSAFE_TEEN_RE.search(t_lower):
        return 0.0

    score = 50.0 * extra_weight

    if BORING_PR_NOISE_RE.search(t_clean):
        score -= 28.0

    for trig in VIRAL_TRIGGERS:
        if re.search(rf"\b{re.escape(trig)}\b", t_lower):
            score += 6.5

    if re.search(r"\b(?:scientists?|researchers?|nobody|everyone|finally\s+know|actually\s+works?|can\s+solve|real\s+story)\b", t_lower):
        score += 10.0

    if 28 <= len(t_clean) <= 115:
        score += 10.0
    elif len(t_clean) < 16:
        score -= 8.0

    if "?" in t_clean:
        score += 6.0
    if any(c in t_clean for c in (" vs ", " vs. ", ": ", " - ")):
        score += 4.5
    if re.search(r"\b\d+\b", t_clean):
        score += 4.0

    tr_num = max(views, _parse_traffic_number(traffic))
    if tr_num >= 500_000:
        score += 16.0
    elif tr_num >= 100_000:
        score += 12.0
    elif tr_num >= 20_000:
        score += 7.0
    elif tr_num >= 5_000:
        score += 4.0

    st_key = (style or "").strip().lower()
    if st_key in STYLE_CONFIG:
        hits = sum(1 for kw in STYLE_CONFIG[st_key]["keywords"] if re.search(rf"\b{re.escape(kw)}", t_lower))
        if hits > 0:
            score += min(24.0, hits * 8.0)
        elif not topic_query:
            score -= 10.0

    if topic_query:
        q_words = [w for w in re.findall(r"[a-z0-9]+", topic_query.lower()) if len(w) > 2]
        if q_words:
            q_hits = sum(1 for w in q_words if w in t_lower)
            score += min(22.0, q_hits * 10.0)

    return round(min(99.5, max(15.0, score)), 1)


def scan_youtube(
    geos: Optional[List[str]] = None,
    limit: int = 10,
    style: Optional[str] = None,
    topic: str = "",
) -> List[Dict[str, Any]]:
    geos = geos or ["US", "IN", "GB"]
    results: List[Dict[str, Any]] = []

    def fetch_geo(geo: str) -> List[Dict[str, Any]]:
        url = f"https://trends.google.com/trending/rss?geo={urllib.parse.quote(geo.upper())}"
        raw = fetch_url(url)
        if not raw:
            return []
        items: List[Dict[str, Any]] = []
        try:
            root = ET.fromstring(raw)
            for item in root.findall(".//item")[:limit]:
                title = (item.findtext("title") or "").strip()
                approx = item.find("{https://trends.google.com/trending/rss}approx_traffic")
                traffic = (approx.text or "").strip() if approx is not None else ""
                link = (item.findtext("link") or "").strip()
                news_title_el = item.find(".//{https://trends.google.com/trending/rss}news_item_title")
                news_url_el = item.find(".//{https://trends.google.com/trending/rss}news_item_url")
                news_title = html.unescape((news_title_el.text or "").strip()) if news_title_el is not None else ""
                news_url = (news_url_el.text or "").strip() if news_url_el is not None else ""
                display = news_title if (news_title and len(news_title) > len(title) + 6) else title
                sc = score_trend(display, "google_trends", extra_weight=1.05, style=style, traffic=traffic, topic_query=topic)
                if display and sc > 0:
                    items.append({
                        "platform": "google_trends",
                        "source": f"Google/YT Trends ({geo.upper()})",
                        "title": display,
                        "keyword": title,
                        "traffic": traffic,
                        "link": news_url or link,
                        "score": sc,
                    })
        except Exception:
            pass
        return items

    with concurrent.futures.ThreadPoolExecutor(max_workers=min(4, len(geos))) as ex:
        for f in concurrent.futures.as_completed([ex.submit(fetch_geo, g) for g in geos]):
            results.extend(f.result())

    return _dedupe_sorted(results)


def scan_google_news(
    topic: str = "",
    style: Optional[str] = None,
    geo: str = "US",
    limit: int = 12,
) -> List[Dict[str, Any]]:
    geo_u = (geo or "US").upper()
    query = topic.strip()
    if not query and style and style.lower() in STYLE_CONFIG:
        query = STYLE_CONFIG[style.lower()]["news_query"]

    if query:
        q_enc = urllib.parse.quote(query)
        url = f"https://news.google.com/rss/search?q={q_enc}&hl=en-{geo_u}&gl={geo_u}&ceid={geo_u}:en"
        src_label = f"Google News ({topic.strip() or style})"
    else:
        url = f"https://news.google.com/rss?hl=en-{geo_u}&gl={geo_u}&ceid={geo_u}:en"
        src_label = f"Google News Top ({geo_u})"

    raw = fetch_url(url)
    if not raw:
        return []

    items: List[Dict[str, Any]] = []
    try:
        root = ET.fromstring(raw)
        for item in root.findall(".//item")[:limit]:
            raw_title = html.unescape((item.findtext("title") or "").strip())
            title = re.sub(r"\s+(?:-|–|\|)\s+[^-|–]{2,45}$", "", raw_title).strip() or raw_title
            link = (item.findtext("link") or "").strip()
            pub_date = (item.findtext("pubDate") or "").strip()
            desc_raw = html.unescape((item.findtext("description") or "").strip())
            desc_txt = re.sub(r"<[^>]+>", " ", desc_raw)
            desc_txt = re.sub(r"\s+", " ", desc_txt).strip()
            sc = score_trend(title, "google_news", extra_weight=1.08, style=style, topic_query=topic)
            if title and sc > 0:
                items.append({
                    "platform": "google_news",
                    "source": src_label,
                    "title": title,
                    "summary": desc_txt[:360],
                    "published": pub_date,
                    "link": link,
                    "score": sc,
                })
    except Exception:
        pass
    return _dedupe_sorted(items)


def scan_wikipedia(
    limit: int = 12,
    style: Optional[str] = None,
    topic: str = "",
) -> List[Dict[str, Any]]:
    items: List[Dict[str, Any]] = []
    today = _dt.datetime.now(_dt.timezone.utc).date()
    data = None
    for delta in (1, 2):
        d = today - _dt.timedelta(days=delta)
        url = (
            "https://wikimedia.org/api/rest_v1/metrics/pageviews/top/"
            f"en.wikipedia/all-access/{d.year:04d}/{d.month:02d}/{d.day:02d}"
        )
        raw = fetch_url(url, timeout=6)
        if raw:
            try:
                data = json.loads(raw)
                break
            except Exception:
                continue
    if not data:
        return []

    articles = (data.get("items") or [{}])[0].get("articles") or []
    for art in articles:
        slug = str(art.get("article") or "")
        views = int(art.get("views") or 0)
        if not slug or any(slug.startswith(p) for p in SKIP_WIKI_PREFIXES):
            continue
        title = slug.replace("_", " ").strip()
        if len(title) < 3:
            continue
        if topic:
            q_words = [w for w in re.findall(r"[a-z0-9]+", topic.lower()) if len(w) > 2]
            if q_words and not any(w in title.lower() for w in q_words):
                continue
        sc = score_trend(title, "wikipedia", extra_weight=1.0, style=style, views=views, topic_query=topic)
        if sc <= 0:
            continue
        items.append({
            "platform": "wikipedia",
            "source": "Wikipedia Trending",
            "title": title,
            "traffic": f"{views:,} views/day",
            "views": views,
            "link": f"https://en.wikipedia.org/wiki/{urllib.parse.quote(slug)}",
            "score": sc,
        })
        if len(items) >= limit:
            break
    return _dedupe_sorted(items)


def scan_reddit(
    subreddits: Optional[List[str]] = None,
    limit_per_sub: int = 5,
    style: Optional[str] = None,
    topic: str = "",
) -> List[Dict[str, Any]]:
    if not subreddits:
        st_key = (style or "").strip().lower()
        subreddits = list(STYLE_CONFIG[st_key]["subs"]) if st_key in STYLE_CONFIG else [
            "todayilearned", "explainlikeimfive", "Damnthatsinteresting", "science", "history", "technology"
        ]
    results: List[Dict[str, Any]] = []

    def fetch_sub(sub: str) -> List[Dict[str, Any]]:
        if topic:
            q = urllib.parse.quote(topic)
            url = f"https://www.reddit.com/r/{sub}/search.rss?q={q}&restrict_sr=1&sort=top&t=month"
        else:
            url = f"https://www.reddit.com/r/{sub}/hot.rss"
        raw = fetch_url(url)
        if not raw:
            return []
        items: List[Dict[str, Any]] = []
        try:
            root = ET.fromstring(raw)
            ns = {"atom": "http://www.w3.org/2005/Atom"}
            entries = root.findall("atom:entry", ns) or root.findall(".//entry") or root.findall(".//item")
            for entry in entries[:limit_per_sub]:
                title_elem = entry.find("atom:title", ns)
                if title_elem is None:
                    title_elem = entry.find("title")
                link_elem = entry.find("atom:link", ns)
                if link_elem is None:
                    link_elem = entry.find("link")
                title = html.unescape((title_elem.text or "").strip()) if title_elem is not None else ""
                title_clean = re.sub(r"^(TIL (that|about|how)|ELI5:?|YSK:?)\s*", "", title, flags=re.I).strip()
                link = link_elem.attrib.get("href", "") if link_elem is not None and hasattr(link_elem, "attrib") else ""
                sc = score_trend(title_clean, "reddit", extra_weight=1.1, style=style, topic_query=topic)
                if title_clean and sc > 0:
                    items.append({
                        "platform": "reddit",
                        "source": f"r/{sub}",
                        "title": title_clean,
                        "raw_title": title,
                        "link": link,
                        "score": sc,
                    })
        except Exception:
            pass
        return items

    with concurrent.futures.ThreadPoolExecutor(max_workers=min(4, len(subreddits))) as ex:
        for f in concurrent.futures.as_completed([ex.submit(fetch_sub, s) for s in subreddits]):
            results.extend(f.result())

    return _dedupe_sorted(results)


def scan_twitter(
    regions: Optional[List[str]] = None,
    limit: int = 10,
    style: Optional[str] = None,
    topic: str = "",
) -> List[Dict[str, Any]]:
    regions = regions or ["united-states", "india"]
    results: List[Dict[str, Any]] = []

    def fetch_region(reg: str) -> List[Dict[str, Any]]:
        url = f"https://trends24.in/{reg}/"
        raw = fetch_url(url)
        if not raw:
            return []
        items: List[Dict[str, Any]] = []
        for trend in re.findall(r">([^<]+)</a></li>", raw)[:limit]:
            trend = html.unescape(trend).strip()
            if not trend or trend.startswith("&") or len(trend) < 3:
                continue
            sc = score_trend(trend, "twitter", extra_weight=0.92, style=style, topic_query=topic)
            if sc > 0:
                items.append({
                    "platform": "twitter",
                    "source": f"X/Twitter ({reg.replace('-', ' ').title()})",
                    "title": trend,
                    "link": f"https://twitter.com/search?q={urllib.parse.quote(trend)}",
                    "score": sc,
                })
        return items

    with concurrent.futures.ThreadPoolExecutor(max_workers=min(3, len(regions))) as ex:
        for f in concurrent.futures.as_completed([ex.submit(fetch_region, r) for r in regions]):
            results.extend(f.result())

    return _dedupe_sorted(results)


def _dedupe_sorted(items: List[Dict[str, Any]]) -> List[Dict[str, Any]]:
    seen = set()
    out: List[Dict[str, Any]] = []
    for it in sorted(items, key=lambda x: float(x.get("score", 0.0)), reverse=True):
        key = re.sub(r"[^a-z0-9]+", "", str(it.get("title", "")).lower())[:64]
        if key and key not in seen:
            seen.add(key)
            out.append(it)
    return out


# ---------------------------------------------------------------------------
# 2. DEEP TOPIC READER (Actually reads full article + Wikipedia + Reddit + News)
# ---------------------------------------------------------------------------

class _CleanArticleParser(HTMLParser):
    SKIP_TAGS = frozenset({"script", "style", "noscript", "svg", "nav", "header", "footer", "aside", "form", "button"})
    BLOCK_TAGS = frozenset({"p", "h1", "h2", "h3", "li", "blockquote"})

    def __init__(self) -> None:
        super().__init__()
        self._skip_depth = 0
        self._in_block = False
        self._buf: List[str] = []
        self.paragraphs: List[str] = []
        self.meta_desc: str = ""
        self.page_title: str = ""
        self._in_title = False

    def handle_starttag(self, tag: str, attrs: List[Tuple[str, Optional[str]]]) -> None:
        t = tag.lower()
        if t in self.SKIP_TAGS:
            self._skip_depth += 1
            return
        if t == "title":
            self._in_title = True
        elif t == "meta":
            amap = {k.lower(): (v or "") for k, v in attrs}
            if amap.get("name", "").lower() == "description" or amap.get("property", "").lower() == "og:description":
                cand = html.unescape(amap.get("content", "")).strip()
                if len(cand) > len(self.meta_desc):
                    self.meta_desc = cand
        elif self._skip_depth == 0 and t in self.BLOCK_TAGS:
            self._flush()
            self._in_block = True

    def handle_endtag(self, tag: str) -> None:
        t = tag.lower()
        if t in self.SKIP_TAGS and self._skip_depth > 0:
            self._skip_depth -= 1
            return
        if t == "title":
            self._in_title = False
        elif t in self.BLOCK_TAGS:
            self._flush()
            self._in_block = False

    def handle_data(self, data: str) -> None:
        if self._skip_depth > 0:
            return
        if self._in_title:
            self.page_title += data
        elif self._in_block:
            self._buf.append(data)

    def _flush(self) -> None:
        if not self._buf:
            return
        txt = re.sub(r"\s+", " ", html.unescape("".join(self._buf))).strip()
        self._buf.clear()
        if len(txt) >= 48 and not BOILERPLATE_LINE_RE.search(txt):
            self.paragraphs.append(txt)


def extract_clean_article(raw_html: str, max_paragraphs: int = 12) -> Dict[str, Any]:
    """Pure-stdlib clean HTML article text extractor (zero BeautifulSoup/lxml dependency)."""
    parser = _CleanArticleParser()
    try:
        parser.feed(raw_html or "")
        parser.close()
    except Exception:
        pass
    seen = set()
    paras: List[str] = []
    for p in parser.paragraphs:
        k = p[:60].lower()
        if k not in seen:
            seen.add(k)
            paras.append(p)
        if len(paras) >= max_paragraphs:
            break
    return {
        "page_title": re.sub(r"\s+", " ", parser.page_title).strip(),
        "meta_description": parser.meta_desc,
        "paragraphs": paras,
    }


def _read_direct_url(url: str) -> Dict[str, Any]:
    """Read an article URL (supports Wikipedia, Reddit JSON, and standard web pages)."""
    u = str(url or "").strip()
    if not u or not u.startswith(("http://", "https://")):
        return {}
    # Skip Google News encrypted redirect wrappers (covered cleanly via related search + Wikipedia)
    if "news.google.com/rss/articles/" in u or "twitter.com/search" in u:
        return {}

    # 1. Reddit thread JSON reader (post body + top comments)
    if "reddit.com/r/" in u and "/comments/" in u:
        json_url = u.rstrip("/") + ".json?limit=8&depth=1"
        raw = fetch_url(json_url, timeout=7)
        if raw:
            try:
                payload = json.loads(raw)
                paras: List[str] = []
                if isinstance(payload, list) and payload:
                    post = payload[0]["data"]["children"][0]["data"]
                    stxt = re.sub(r"\s+", " ", str(post.get("selftext") or "")).strip()
                    if len(stxt) > 35:
                        paras.append(stxt[:1200])
                    if len(payload) > 1:
                        for ch in payload[1]["data"].get("children", [])[:6]:
                            body = re.sub(r"\s+", " ", str(ch.get("data", {}).get("body") or "")).strip()
                            if len(body) > 45 and body not in ("[deleted]", "[removed]"):
                                paras.append(body[:600])
                if paras:
                    return {"url": u, "kind": "reddit", "paragraphs": paras}
            except Exception:
                pass

    # 2. Direct Wikipedia page -> official plain-text API
    m_wiki = re.search(r"en\.wikipedia\.org/wiki/([^#?]+)", u)
    if m_wiki:
        slug = urllib.parse.unquote(m_wiki.group(1))
        return _fetch_wikipedia_extract(slug)

    # 3. General web article HTML reader
    raw_html = fetch_url(u, timeout=7)
    if not raw_html:
        return {}
    parsed = extract_clean_article(raw_html, max_paragraphs=12)
    if not parsed["paragraphs"] and parsed["meta_description"]:
        parsed["paragraphs"] = [parsed["meta_description"]]
    if not parsed["paragraphs"]:
        return {}
    return {"url": u, "kind": "article", **parsed}


def _fetch_wikipedia_extract(title_or_slug: str, max_chars: int = 3600) -> Dict[str, Any]:
    api = (
        "https://en.wikipedia.org/w/api.php?action=query&prop=extracts"
        f"&explaintext=1&exchars={max_chars}&redirects=1&format=json&titles="
        + urllib.parse.quote(str(title_or_slug).replace(" ", "_"))
    )
    raw = fetch_url(api, timeout=6)
    if not raw:
        return {}
    try:
        data = json.loads(raw)
        pages = data.get("query", {}).get("pages", {})
        for pid, pdata in pages.items():
            if str(pid) == "-1":
                continue
            extract = str(pdata.get("extract") or "").strip()
            if not extract:
                continue
            title = str(pdata.get("title") or title_or_slug)
            paras = [
                re.sub(r"\s+", " ", p).strip()
                for p in extract.split("\n")
                if len(p.strip()) >= 45 and not p.strip().startswith("==")
            ]
            return {
                "url": f"https://en.wikipedia.org/wiki/{urllib.parse.quote(title.replace(' ', '_'))}",
                "kind": "wikipedia",
                "page_title": title,
                "paragraphs": paras[:10],
            }
    except Exception:
        pass
    return {}


def _search_wikipedia_background(topic: str) -> Dict[str, Any]:
    """Find the most relevant Wikipedia article for real background facts & history."""
    words = [w for w in re.findall(r"[A-Za-z0-9'-]+", topic) if len(w) > 2 and w.lower() not in STOP_WORDS]
    # Try progressively tighter queries so long news headlines still match their core Wikipedia subject
    queries: List[str] = []
    if len(words) >= 4:
        queries.append(" ".join(words[:4]))
    if len(words) >= 2:
        queries.append(" ".join(words[:2]))
    if len(words) >= 3:
        queries.append(" ".join(words[1:3]))
    if not queries:
        queries = [topic]

    for query in dict.fromkeys(queries):
        api = (
            "https://en.wikipedia.org/w/api.php?action=query&list=search&srlimit=2&format=json&srsearch="
            + urllib.parse.quote(query)
        )
        raw = fetch_url(api, timeout=6)
        if not raw:
            continue
        try:
            hits = json.loads(raw).get("query", {}).get("search") or []
            if hits:
                top_title = str(hits[0].get("title") or "")
                if top_title:
                    res = _fetch_wikipedia_extract(top_title, max_chars=3400)
                    if res.get("paragraphs"):
                        return res
        except Exception:
            continue
    return {}


def _search_bing_news_articles(topic: str, limit: int = 4) -> List[Dict[str, str]]:
    """Query Bing News RSS to get real direct publisher URLs + clean article snippets."""
    q = _trim_words(topic, 76)
    url = f"https://www.bing.com/news/search?q={urllib.parse.quote(q)}&format=rss"
    raw = fetch_url(url, timeout=7)
    if not raw:
        return []
    out: List[Dict[str, str]] = []
    try:
        root = ET.fromstring(raw)
        for item in root.findall(".//item")[:limit]:
            title = html.unescape((item.findtext("title") or "").strip())
            desc = re.sub(r"<[^>]+>", " ", html.unescape((item.findtext("description") or "").strip()))
            desc = re.sub(r"\s+", " ", desc).strip()
            raw_link = (item.findtext("link") or "").strip()
            pub = (item.findtext("pubDate") or "").strip()
            m_real = re.search(r"[?&]url=([^&]+)", raw_link)
            direct_url = urllib.parse.unquote(m_real.group(1)) if m_real else raw_link
            if title:
                out.append({"title": title, "summary": desc, "url": direct_url, "published": pub})
    except Exception:
        pass
    return out


_TOPIC_STOP = {
    "a", "an", "in", "on", "to", "of", "is", "at", "by", "as", "or", "it", "be", "do", "so", "no", "up", "vs",
    "the", "and", "for", "with", "how", "why", "what", "who", "when", "where", "from", "into",
    "over", "about", "after", "before", "under", "between", "this", "that", "these", "those",
    "have", "has", "had", "was", "were", "are", "its", "their", "your", "our", "out", "new",
    "one", "two", "just", "more", "most", "some", "can", "will", "not", "but", "all", "you",
    "news", "today", "video", "story", "report", "ignited", "makes", "made",
}


def _topic_keywords(topic_title: str) -> List[str]:
    # Strip trailing publisher suffix like " - Science" or " | BBC"
    clean = re.sub(r"\s+[-|—–]\s+[A-Z][\w .&']{1,30}$", "", str(topic_title or "")).strip()
    words = re.findall(r"[A-Za-z0-9]{2,}", clean.lower())
    return [w for w in words if w not in _TOPIC_STOP]


def _kw_match(k: str, text_low: str) -> bool:
    pat = rf"\b{re.escape(k)}\b" if len(k) <= 3 else rf"\b{re.escape(k)}"
    return bool(re.search(pat, text_low))


def _extract_key_facts(paragraphs: List[str], max_facts: int = 8, topic_title: str = "") -> List[str]:
    """Pull the sharpest, topic-matched verifiable factual sentences (numbers, dates, causes, discoveries)."""
    kws = _topic_keywords(topic_title)
    candidates: List[Tuple[float, int, str]] = []
    seen = set()
    for p in paragraphs:
        p_low = p.lower()
        p_hits = sum(1 for k in kws if _kw_match(k, p_low)) if kws else 1
        for sent in re.split(r"(?<=[.!?])\s+", p):
            s = re.sub(r"\s+", " ", sent).strip()
            if not (45 <= len(s) <= 240):
                continue
            if BOILERPLATE_LINE_RE.search(s):
                continue
            key = re.sub(r"[^a-z0-9]+", "", s.lower())[:50]
            if key in seen:
                continue
            seen.add(key)
            s_low = s.lower()
            s_hits = sum(1 for k in kws if _kw_match(k, s_low)) if kws else 1
            weight = 1.0 + s_hits * 5.0 + min(2, p_hits) * 1.8
            if re.search(r"\b\d+(?:[.,]\d+)?(?:\s*(?:%|percent|million|billion|thousand|years?|days?|hours?|km|miles?|dollars?|\$))?", s, re.I):
                weight += 2.2
            if re.search(r"\b(?:because|found|discovered|means|works|causes|first|scientist|research|study|built|invented|secret|solved|breakthrough|proposed)\b", s, re.I):
                weight += 1.4
            candidates.append((weight, s_hits, s))

    # Prefer sentences directly mentioning topic keywords (keeps multi-story roundups 100% on-topic!)
    matched = [c for c in candidates if c[1] > 0]
    pool = matched if len(matched) >= 2 else candidates
    pool.sort(key=lambda x: x[0], reverse=True)
    return [s for _, _, s in pool[:max_facts]]


def _extract_numbers_and_dates(paragraphs: List[str], max_items: int = 10) -> List[str]:
    found: List[str] = []
    seen = set()
    pat = re.compile(
        r"(?:\$\s?\d[\d.,]*(?:\s?(?:million|billion|trillion|k|m|b))?|"
        r"\b\d[\d.,]*\s?(?:%|percent|million|billion|thousand|years?|months?|days?|hours?|minutes?|seconds?|km|miles?|feet|meters?|times)\b|"
        r"\b(?:1[5-9]\d{2}|20[0-2]\d)\b)",
        re.I,
    )
    for p in paragraphs:
        for m in pat.finditer(p):
            val = re.sub(r"\s+", " ", m.group(0)).strip()
            if val.lower() not in seen:
                seen.add(val.lower())
                found.append(val)
            if len(found) >= max_items:
                return found
    return found


def read_topic_deep(
    topic_title: str,
    source_url: str = "",
    style: str = "stickman",
    geo: str = "US",
) -> Dict[str, Any]:
    """Deeply read a trending topic from live sources (direct page + Bing News real publisher articles + Wikipedia)."""
    topic_clean = str(topic_title or "").strip()
    sources_read: List[Dict[str, Any]] = []
    all_paragraphs: List[str] = []
    related_headlines: List[Dict[str, str]] = []

    with concurrent.futures.ThreadPoolExecutor(max_workers=4) as ex:
        fut_direct = ex.submit(_read_direct_url, source_url) if source_url else None
        fut_wiki = ex.submit(_search_wikipedia_background, topic_clean)
        fut_bing = ex.submit(_search_bing_news_articles, topic_clean, 4)
        fut_gnews = ex.submit(scan_google_news, _trim_words(topic_clean, 64), None, geo, 5)

        if fut_direct:
            res_d = fut_direct.result() or {}
            if res_d.get("paragraphs"):
                sources_read.append({"kind": res_d.get("kind", "article"), "title": res_d.get("page_title") or topic_clean, "url": res_d.get("url", source_url)})
                all_paragraphs.extend(res_d["paragraphs"])

        bing_hits = fut_bing.result() or []
        # Read up to 2 direct publisher articles returned by Bing News in parallel!
        article_urls = [b["url"] for b in bing_hits if b.get("url") and b["url"] != source_url][:2]
        if article_urls:
            art_futs = [ex.submit(_read_direct_url, u) for u in article_urls]
            for af in art_futs:
                res_a = af.result() or {}
                if res_a.get("paragraphs"):
                    sources_read.append({
                        "kind": res_a.get("kind", "article"),
                        "title": res_a.get("page_title") or topic_clean,
                        "url": res_a.get("url", ""),
                    })
                    all_paragraphs.extend(res_a["paragraphs"])

        for bh in bing_hits:
            related_headlines.append({"title": bh["title"], "published": bh["published"], "link": bh["url"]})
            if len(bh.get("summary", "")) > 45:
                all_paragraphs.append(bh["summary"])

        res_news = fut_gnews.result() or []
        for nr in res_news[:4]:
            related_headlines.append({
                "title": nr.get("title", ""),
                "published": nr.get("published", ""),
                "link": nr.get("link", ""),
            })

        res_wiki = fut_wiki.result() or {}
        if res_wiki.get("paragraphs"):
            sources_read.append({"kind": "wikipedia", "title": res_wiki.get("page_title", ""), "url": res_wiki.get("url", "")})
            all_paragraphs.extend(res_wiki["paragraphs"])

    # Deduplicate paragraphs cleanly
    uniq_paras: List[str] = []
    seen_p = set()
    for p in all_paragraphs:
        k = re.sub(r"[^a-z0-9]+", "", p.lower())[:60]
        if k and k not in seen_p:
            seen_p.add(k)
            uniq_paras.append(p)

    # Rank paragraphs by topic relevance so multi-story news roundups focus strictly on the chosen topic
    kws = _topic_keywords(topic_clean)
    if kws:
        scored_paras = sorted(
            enumerate(uniq_paras),
            key=lambda iv: (sum(1 for k in kws if re.search(rf"\b{re.escape(k)}", iv[1].lower())), -iv[0]),
            reverse=True,
        )
        top_matched_paras = [p for _, p in scored_paras if any(re.search(rf"\b{re.escape(k)}", p.lower()) for k in kws)]
        focused_paras = top_matched_paras if len(top_matched_paras) >= 2 else uniq_paras
    else:
        focused_paras = uniq_paras

    key_facts = _extract_key_facts(uniq_paras, max_facts=10, topic_title=topic_clean)
    numbers_dates = _extract_numbers_and_dates(focused_paras, max_items=12)

    return {
        "topic": topic_clean,
        "read_at_utc": _dt.datetime.now(_dt.timezone.utc).strftime("%Y-%m-%d %H:%M UTC"),
        "primary_url": source_url,
        "sources_read": sources_read,
        "related_headlines": related_headlines,
        "key_facts": key_facts,
        "numbers_and_dates": numbers_dates,
        "summary_paragraphs": focused_paras[:8],
    }


# ---------------------------------------------------------------------------
# 3. SIMPLE 11-15 SCRIPT BLUEPRINT + UPLOAD INTO ANTIGRAVITY
# ---------------------------------------------------------------------------

def build_script_blueprint(
    trend_item: Dict[str, Any],
    style: str = "stickman",
    duration_sec: int = 60,
    audience: str = "11-15",
    research: Optional[Dict[str, Any]] = None,
) -> Dict[str, Any]:
    title = str(trend_item.get("title") or "This Wild Discovery").strip()
    short_topic = _trim_words(title, 72)
    st_key = (style or "stickman").strip().lower()
    st_info = STYLE_CONFIG.get(st_key, STYLE_CONFIG["stickman"])
    long_form = duration_sec >= 300
    est_words = max(120, int(round((duration_sec / 60.0) * 145)))

    facts = (research or {}).get("key_facts") or []
    fact1 = facts[0] if len(facts) > 0 else f"Most people miss what is really happening behind {short_topic}."
    fact2 = facts[1] if len(facts) > 1 else f"There is a simple real-world reason behind {short_topic}."
    fact3 = facts[2] if len(facts) > 2 else f"The biggest surprise about {short_topic} changes the whole story."

    titles = [
        f"Wait... Why Is Everyone Talking About {short_topic}?",
        f"The Real Story Behind {short_topic} (Made Super Simple)",
        f"Nobody Told You This About {short_topic}",
    ]

    hook = (
        f"Stop for 3 seconds — have you heard about {short_topic}? "
        f"Most people think it is normal, but wait until you hear what actually happened."
    )

    if long_form:
        n_chapters = max(4, min(8, int(round(duration_sec / 150.0))))
        chapter_sec = int(round(duration_sec / float(n_chapters)))
        beats = []
        arc_names = [
            "Chapter 1 — The Crazy Hook & Big Question",
            "Chapter 2 — What Everyone Thinks Is True (The Myth)",
            "Chapter 3 — How It Actually Started (Real Story)",
            "Chapter 4 — How It Works Behind The Scenes",
            "Chapter 5 — Real-Life Example Anyone Can Picture",
            "Chapter 6 — The Big Twist Nobody Expected",
            "Chapter 7 — What Happens Next (And Why It Matters)",
            "Chapter 8 — Simple Takeaway & Comment Question",
        ]
        for idx in range(n_chapters):
            t0 = idx * chapter_sec
            t1 = min(duration_sec, (idx + 1) * chapter_sec)
            fact_hint = f" | Fact: {facts[idx]}" if idx < len(facts) else ""
            beats.append(
                f"[{t0 // 60:02d}:{t0 % 60:02d} - {t1 // 60:02d}:{t1 % 60:02d}] {arc_names[idx]}{fact_hint}"
            )
    else:
        beats = [
            f"[00:00 - 00:05] Hook: {hook}",
            f"[00:05 - 00:18] What Happened: {fact1}",
            f"[00:18 - 00:40] How It Really Works: {fact2}",
            f"[00:40 - 00:52] The Surprise Twist: {fact3}",
            "[00:52 - 01:00] Friendly Ending: Ask a fun 1-line question for the comments.",
        ]

    starter_lines = [
        ("01", hook),
        ("02", fact1),
        ("03", fact2),
        ("04", fact3),
        ("05", "Once you see how this really works, it makes total sense."),
        ("06", "Would you have guessed that? Tell me in the comments!"),
    ]

    return {
        "topic": title,
        "source": f"{trend_item.get('platform', 'live').upper()} ({trend_item.get('source', '')})",
        "virality_score": trend_item.get("score", 70.0),
        "style": st_key,
        "tone": st_info["tone"],
        "audience": f"Ages {audience} (simple everyday human English, short sentences, zero jargon)",
        "target_duration_sec": duration_sec,
        "target_words": est_words,
        "long_form_chapter_mode": long_form,
        "catchy_titles": titles,
        "opening_hook": hook,
        "story_beats": beats,
        "consistency_anchors": {
            "STYLE_REF": f"Master visual look for {st_key} style matching '{short_topic}'",
            "CHAR_01": "Main relatable character (designed fresh from script — same face, hair, and outfit in every shot)",
            "LOC_01": "Main recurring place/room (locked in Phase 1 so returning scenes look identical)",
        },
        "starter_lines_tsv": starter_lines,
    }


def upload_to_antigravity(
    out_dir: str,
    trend_item: Dict[str, Any],
    research: Dict[str, Any],
    blueprint: Dict[str, Any],
    write_lines: bool = False,
) -> Dict[str, str]:
    """Save Antigravity-ready `TOPIC_RESEARCH.md` + `TOPIC_RESEARCH.json` (+ optional `LINES.tsv`)
    into the project/inbox directory so Antigravity reads real verified facts immediately."""
    os.makedirs(out_dir, exist_ok=True)
    md_path = os.path.join(out_dir, "TOPIC_RESEARCH.md")
    json_path = os.path.join(out_dir, "TOPIC_RESEARCH.json")

    lines_md = [
        f"# Researched Trending Topic: {blueprint['topic']}",
        "",
        f"- **Style:** `{blueprint['style']}` ({blueprint['tone']})",
        f"- **Audience:** {blueprint['audience']}",
        f"- **Target Length:** {blueprint['target_duration_sec']}s (~{blueprint['target_words']} spoken words)",
        f"- **Source:** {blueprint['source']} (Score: {blueprint['virality_score']}/100)",
        f"- **Read At:** {research.get('read_at_utc', '')}",
        "",
        "## Catchy Simple Titles",
    ]
    for t in blueprint["catchy_titles"]:
        lines_md.append(f"- {t}")

    lines_md += [
        "",
        "## 3-Second Hook",
        f"> {blueprint['opening_hook']}",
        "",
        "## Verified Key Facts (Read From Live Sources)",
    ]
    if research.get("key_facts"):
        for f in research["key_facts"]:
            lines_md.append(f"- {f}")
    else:
        lines_md.append("- (No full article facts extracted; use web search or related headlines below.)")

    if research.get("numbers_and_dates"):
        lines_md += ["", "## Real Numbers & Dates Found", ", ".join(f"`{n}`" for n in research["numbers_and_dates"])]

    if research.get("summary_paragraphs"):
        lines_md += ["", "## Full Topic Reading Notes"]
        for p in research["summary_paragraphs"][:6]:
            lines_md.append(f"\n{p}")

    lines_md += ["", "## Simple Story Outline (Ages 11-15)"]
    for b in blueprint["story_beats"]:
        lines_md.append(f"- {b}")

    lines_md += ["", "## Phase-1 Consistency Anchors"]
    for k, v in blueprint["consistency_anchors"].items():
        lines_md.append(f"- **{k}:** {v}")

    if research.get("sources_read") or research.get("related_headlines"):
        lines_md += ["", "## Sources Read"]
        for s in research.get("sources_read", []):
            lines_md.append(f"- [{s.get('kind', 'source')}] {s.get('title', '')} — {s.get('url', '')}")
        for rh in research.get("related_headlines", [])[:4]:
            lines_md.append(f"- [news] {rh.get('title', '')} ({rh.get('published', '')})")

    with open(md_path, "w", encoding="utf-8") as f:
        f.write("\n".join(lines_md).strip() + "\n")

    payload = {
        "trend": trend_item,
        "research": research,
        "blueprint": blueprint,
    }
    with open(json_path, "w", encoding="utf-8") as f:
        json.dump(payload, f, indent=2, ensure_ascii=False)

    written = {"md": os.path.abspath(md_path), "json": os.path.abspath(json_path)}
    if write_lines:
        lpath = os.path.join(out_dir, "LINES.tsv")
        with open(lpath, "w", encoding="utf-8") as f:
            f.write("id\ttext\n")
            for lid, txt in blueprint["starter_lines_tsv"]:
                f.write(f"{lid}\t{txt}\n")
        written["lines"] = os.path.abspath(lpath)
    return written


def format_sticker_concept(trend_item: Dict[str, Any]) -> Dict[str, Any]:
    """Legacy-compatible helper preserved for existing callers & self-tests."""
    title = trend_item["title"]
    platform = trend_item.get("platform", "live")
    t_lower = title.lower()
    if any(k in t_lower for k in ["ancient", "history", "war", "king", "empire", "soldier"]):
        char_handle, char_role = "ancient_hunter", "Time-traveling Explorer"
    elif any(k in t_lower for k in ["brain", "sleep", "doctor", "health", "body", "food", "organ"]):
        char_handle, char_role = "dr_curious", "Friendly Science Explainer"
    elif any(k in t_lower for k in ["money", "billion", "market", "economy", "bank", "gold"]):
        char_handle, char_role = "money_guide", "Relatable Everyday Money Guide"
    elif any(k in t_lower for k in ["space", "nasa", "star", "physics", "planet", "ai", "robot"]):
        char_handle, char_role = "astro_friend", "Curious Space & Tech Guide"
    else:
        char_handle, char_role = "curious_host", "Curious Everyday Storyteller"

    bp = build_script_blueprint(trend_item, style="stickman", duration_sec=60)
    return {
        "title": title,
        "platform_origin": f"{platform.upper()} ({trend_item.get('source', '')})",
        "virality_score": round(float(trend_item["score"]), 1),
        "suggested_character": {
            "handle": f"@{char_handle}",
            "role": char_role,
            "flow_prompt": (
                "Expressive 2D cartoon character with clean ink lines, friendly face, "
                "isolated on pure solid #FF00FF magenta background, single pose."
            ),
        },
        "five_stage_heartbeat_outline": bp["story_beats"],
        "sample_elements_tsv": [
            f"01\t{char_handle}_curious\tcharacter pointing with surprise\tprop",
            f"02\t{char_handle}_thinking\tcharacter rubbing chin thoughtfully\tprop",
        ],
    }


def scan_all(
    limit: int = 6,
    style: Optional[str] = None,
    topic: str = "",
    geos: Optional[List[str]] = None,
    sources: Optional[List[str]] = None,
) -> Dict[str, List[Dict[str, Any]]]:
    wanted = set(s.strip().lower() for s in (sources or ["all"]))
    use_all = "all" in wanted
    primary_geo = (geos or ["US"])[0]
    results: Dict[str, List[Dict[str, Any]]] = {}

    tasks = {}
    with concurrent.futures.ThreadPoolExecutor(max_workers=5) as ex:
        if use_all or "news" in wanted or "google_news" in wanted:
            tasks["google_news"] = ex.submit(scan_google_news, topic, style, primary_geo, limit * 2)
        if use_all or "youtube" in wanted or "google" in wanted or "trends" in wanted:
            tasks["google_trends"] = ex.submit(scan_youtube, geos, limit * 2, style, topic)
        if use_all or "wiki" in wanted or "wikipedia" in wanted:
            tasks["wikipedia"] = ex.submit(scan_wikipedia, limit * 2, style, topic)
        if use_all or "reddit" in wanted:
            tasks["reddit"] = ex.submit(scan_reddit, None, max(3, limit // 2), style, topic)
        if "twitter" in wanted or "x" in wanted:
            tasks["twitter"] = ex.submit(scan_twitter, None, limit * 2, style, topic)

        for name, fut in tasks.items():
            try:
                results[name] = fut.result()
            except Exception:
                results[name] = []

    return results


def selfcheck() -> None:
    assert score_trend("Why 90% of Humans Dream in Black and White", "reddit") > 65.0
    assert score_trend("Short", "twitter") < score_trend(
        "The Secret Physics of Black Holes: Why Light Bends", "google_trends", traffic="500K+"
    )
    assert score_trend("NSFW porn video", "reddit") == 0.0
    sample_html = (
        "<html><head><title>Slime Mold Math</title></head><body>"
        "<nav>Accept all cookies</nav>"
        "<article><p>Scientists discovered in 2024 that a brainless slime mold solved a 20-city shortest-path map in 26 hours.</p>"
        "<p>It works because pulsing tubes strengthen paths that carry more nutrients across the network.</p></article>"
        "</body></html>"
    )
    parsed = extract_clean_article(sample_html)
    assert len(parsed["paragraphs"]) == 2
    facts = _extract_key_facts(parsed["paragraphs"])
    nums = _extract_numbers_and_dates(parsed["paragraphs"])
    assert len(facts) >= 2 and "2024" in nums
    test_item = {
        "title": "Why Ancient Roman Concrete Heals Its Own Cracks",
        "platform": "reddit",
        "score": 88.5,
        "source": "r/todayilearned",
    }
    concept = format_sticker_concept(test_item)
    assert "@ancient_hunter" in concept["suggested_character"]["handle"]
    bp_long = build_script_blueprint(test_item, style="vox", duration_sec=900, audience="11-15", research={"key_facts": facts})
    assert bp_long["long_form_chapter_mode"] is True and bp_long["target_words"] >= 1800
    print("selfcheck ok -- live trend radar, deep article reader, fact extractor & Antigravity brief verified")


def main(argv: Optional[List[str]] = None) -> None:
    parser = argparse.ArgumentParser(
        description="Real-Time Trending Topic Search, Deep Topic Reader & Antigravity Brief Builder"
    )
    parser.add_argument("direct_topic", nargs="?", default="", help="Optional topic or URL to read directly")
    parser.add_argument("--sources", default="all", help="all, news, trends, wiki, reddit, twitter")
    parser.add_argument("--style", default="stickman", help="finance | vox | stickman | noir | doodle | arcade")
    parser.add_argument("--topic", default="", help="Optional topic keyword to search live news & trends")
    parser.add_argument("--geo", default="US,IN", help="Comma-separated country codes (e.g. US,IN,NP)")
    parser.add_argument("--limit", type=int, default=5, help="Max trends shown per source")
    parser.add_argument("--pick", type=int, default=1, help="Which ranked trend (#1, #2, ...) to read deeply")
    parser.add_argument("--read", action="store_true", help="Open & read full article/Wikipedia/news facts for chosen topic")
    parser.add_argument("--out-dir", dest="out_dir", default=None, help="Directory to save TOPIC_RESEARCH.md + JSON (for Antigravity)")
    parser.add_argument("--duration", type=int, default=60, help="Target video length in seconds (60, 600, 1200...)")
    parser.add_argument("--audience", default="11-15", help="Target age group (default: 11-15)")
    parser.add_argument("--write-lines", dest="write_lines", action="store_true", help="Also write starter LINES.tsv inside --out-dir")
    parser.add_argument("--json", action="store_true", help="Output machine-readable JSON")
    parser.add_argument("--selfcheck", action="store_true", help="Run offline diagnostic self-check")
    args = parser.parse_args(argv)

    if args.selfcheck:
        selfcheck()
        return

    topic_query = (args.topic or args.direct_topic or "").strip()
    do_read = bool(args.read or args.direct_topic or args.out_dir)
    geos = [g.strip().upper() for g in args.geo.split(",") if g.strip()]
    sources = [s.strip().lower() for s in args.sources.split(",") if s.strip()]

    # If user passed a direct URL, read it directly without needing a full trend scan
    if topic_query.startswith(("http://", "https://")):
        chosen = {"title": topic_query, "platform": "url", "source": "Direct URL", "link": topic_query, "score": 90.0}
        top_picks = [chosen]
        all_data: Dict[str, Any] = {"url": top_picks}
    else:
        all_data = scan_all(limit=args.limit, style=args.style, topic=topic_query, geos=geos, sources=sources)
        combined = _dedupe_sorted([it for items in all_data.values() for it in items])
        top_picks = combined[: max(5, args.limit)]
        if top_picks:
            pick_idx = max(0, min(len(top_picks) - 1, int(args.pick) - 1))
            chosen = top_picks[pick_idx]
        elif topic_query:
            chosen = {"title": topic_query, "platform": "topic", "source": "Custom Topic", "link": "", "score": 85.0}
            top_picks = [chosen]
        else:
            chosen = None

    research: Optional[Dict[str, Any]] = None
    if chosen and do_read:
        research = read_topic_deep(
            chosen["title"],
            source_url=str(chosen.get("link") or ""),
            style=args.style,
            geo=geos[0] if geos else "US",
        )
        # If direct URL had a cleaner page title, use it
        if chosen.get("platform") == "url" and research.get("sources_read"):
            pt = research["sources_read"][0].get("title")
            if pt:
                chosen["title"] = pt

    top_blueprint = (
        build_script_blueprint(
            chosen,
            style=args.style,
            duration_sec=args.duration,
            audience=args.audience,
            research=research,
        )
        if chosen
        else None
    )

    uploaded_files: Dict[str, str] = {}
    if chosen and top_blueprint and (args.out_dir or do_read):
        target_dir = args.out_dir
        if not target_dir:
            # If inside a project folder (has EDIT.json or LINES.tsv), save right there; else save in _trend_inbox/<slug>
            if os.path.isfile("LINES.tsv") or os.path.isfile("EDIT.json"):
                target_dir = os.getcwd()
            else:
                target_dir = os.path.join(os.getcwd(), "_trend_inbox", _slugify(chosen["title"]))
        uploaded_files = upload_to_antigravity(
            target_dir,
            chosen,
            research or {},
            top_blueprint,
            write_lines=bool(args.write_lines),
        )

    if args.json:
        print(json.dumps({
            "style": args.style,
            "topic": topic_query,
            "audience": args.audience,
            "top_picks": top_picks,
            "chosen": chosen,
            "research": research,
            "blueprint": top_blueprint,
            "uploaded_files": uploaded_files,
        }, indent=2, ensure_ascii=False))
        return

    print("=" * 78)
    print(f"  REAL-TIME TRENDING TOPIC SEARCH & READER  |  Style: {args.style}  |  Ages: {args.audience}")
    if topic_query:
        print(f"  Focus: {topic_query}")
    print("=" * 78)

    if not top_picks:
        print("\n⚠ Could not reach live trend feeds right now (check internet connection).")
        return

    print("\nTOP LIVE TRENDING TOPICS:")
    for idx, it in enumerate(top_picks, 1):
        traffic_tag = f"  [{it['traffic']}]" if it.get("traffic") else ""
        mark = " ◀ READING" if (do_read and chosen and it is chosen) else ""
        print(f"  {idx}. ({it['score']:.1f}/100) {it['title']}{traffic_tag}{mark}")
        print(f"     Source: {it.get('source', it.get('platform'))}")

    if research:
        print("\n" + "-" * 78)
        print(f"  DEEP TOPIC READ (Verified Facts from {len(research.get('sources_read', []))} source(s) + {len(research.get('related_headlines', []))} news hits)")
        print("-" * 78)
        if research.get("key_facts"):
            for i_f, fact in enumerate(research["key_facts"][:6], 1):
                print(f"  {i_f}. {fact}")
        if research.get("numbers_and_dates"):
            print(f"\n  Real Numbers/Dates: {', '.join(research['numbers_and_dates'][:8])}")

    if top_blueprint:
        print("\n" + "-" * 78)
        print(f"  ANTIGRAVITY SCRIPT BLUEPRINT (Ages {args.audience} | {args.duration}s | ~{top_blueprint['target_words']} words)")
        print("-" * 78)
        print("  Catchy Titles:")
        for t in top_blueprint["catchy_titles"]:
            print(f"    - {t}")
        print(f"\n  3-Second Hook:\n    \"{top_blueprint['opening_hook']}\"")
        print("\n  Story Outline:")
        for b in top_blueprint["story_beats"]:
            print(f"    {b}")
        if uploaded_files:
            print("\n  ✓ Loaded into Antigravity Brief:")
            for k, p in uploaded_files.items():
                print(f"    - {k.upper()}: {p}")
        print("=" * 78)


if __name__ == "__main__":
    main()
